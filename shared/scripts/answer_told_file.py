"""요청에서 교사가 말한 값과 만든 파일 견주기 (r51 바130, make_answer.py가 부름). 표준 라이브러리만 쓰고 파일을 고치지 않는다.

수행평가: 요청에 "3개 영역", "30점 만점"처럼 그 항목의 표지가 든 조각이 있으면(answer_parts.told_items, 바129 항목 규칙: 부정·대략·지난 일·불확실한 말이
함께 있으면 받지 않음) 만든 채점기준표의 평가 영역 수(요소라고 했으면 평가 요소 수)와 총점(평가 영역 만점의 합)을 견준다. 다르면 막는다:
교사가 준 값을 AI가 바꾸지 않게 (r50 새 요청 3 r2에서 "3개 영역"을 영역 1개, 요소 3개로 바꿈).
파일의 값은 표에서 "평가 영역"·"평가 요소" 머리 칸과 같은 열의 아래 칸으로 읽는다. 그런 머리 칸이 든 표가 하나가 아닌 파일(학교 양식에 머리 칸이 없거나,
과제가 여럿)은 짐작하지 않고 견주지 않는다."""

from __future__ import annotations

import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree

from answer_file_values import Cell, cells_of as _cells, local_name as _local
from answer_notes import say
from answer_parts import N, told_items

PLACE = ("rubric", 2)
NUMBERS = {"한": 1, "두": 2, "세": 3, "네": 4, "다섯": 5, "여섯": 6, "일곱": 7, "여덟": 8, "아홉": 9, "열": 10, "스무": 20, "서른": 30}
COUNT = re.compile(rf"({N})\s?(?:개\s?)?(영역|요소|항목)|(영역|요소|항목)\s?(?:은|는|이)?\s?({N})\s?개")
TOTAL = re.compile(rf"(?:총점|만점|합계)\s?(?:은|는|이)?\s?({N})|총\s?({N})\s?점|({N})\s?점\s?(?:이\s?)?만점")
POINTS = re.compile(r"(?:(?<=\()\s*|(?=(?:\d{3}|\d{1,2}\.\d+)점$))(\d+(?:\.\d+)?)\s?점\s*\)?\s*$")          # "(30점)". 좁은 칸에서는 괄호 없이 "100점" (make_rubric_form._points)
HEADS = {"평가영역": "영역", "평가요소": "요소"}
NOT_AREA = re.compile(r"^\s*\(.*\)\s*$|합\s?계|총\s?계|소\s?계|^\s*계\s*$|총\s?점|기본\s?점수|^\s*배\s?점\s*$")          # 합계 줄, 머리 둘째 줄의 "(배점)"은 영역이 아니다
PER = re.compile(r"(?:각|마다|별|당)\s?(?:평가\s?)?(?:영역|요소|항목)?[^,.\n]{0,8}$")          # "각 영역에 요소 2개씩"은 전체 수가 아니다
MAX_PART = 20_000_000


def _number(word: str) -> int:
    word = re.sub(r"\s", "", word)
    return int(word) if word.isdigit() else NUMBERS.get(word, -1)


def _columns(cells: list[Cell]) -> dict[str, list[Cell]]:
    """머리 칸("평가 영역", "평가 요소")마다 그 아래 같은 열·같은 너비의 칸. 머리 칸이 없으면 빈 사전."""
    found = {}
    for head in cells:
        kind = HEADS.get(re.sub(r"\s", "", head.text))
        if kind and kind not in found:
            found[kind] = [cell for cell in cells if cell.column == head.column and cell.row > head.row and cell.span == head.span and cell.text and not NOT_AREA.search(cell.text)]
            if head.span != 1 or not found[kind]:
                return {}          # 머리 칸이 여러 열에 걸치거나 아래 칸이 없으면 읽을 자리가 정해지지 않는다: 짐작하지 않는다
    return found


def read_rubric(path: Path) -> dict[str, list[Cell]] | None:
    """채점기준표의 평가 영역·요소 칸. 견줄 표가 하나로 정해지지 않으면 None."""
    if path.suffix.lower() != ".hwpx" or not path.is_file():
        return None
    tables = []
    try:
        with zipfile.ZipFile(path) as archive:
            for name in sorted(name for name in archive.namelist() if re.fullmatch(r"Contents/section\d+\.xml", name)):
                if archive.getinfo(name).file_size > MAX_PART:
                    return None
                root = ElementTree.fromstring(archive.read(name))
                tables += [found for table in root.iter() if _local(table.tag) == "tbl" and "영역" in (found := _columns(_cells(table)))]
    except (zipfile.BadZipFile, ElementTree.ParseError, OSError, ValueError):
        return None          # 열지 못하는 파일은 다른 검사(answer_files)가 알린다
    return tables[0] if len(tables) == 1 else None


def _counts(text: str) -> set[tuple[str, int]]:
    """요청 전체의 (단위, 수). 영역마다의 수("2개씩", "각 영역에 2개")는 뺀다."""
    found = set()
    for match in COUNT.finditer(text):
        per = re.match(r"\s?씩", text[match.end():]) or PER.search(text[max(0, match.start() - 14):match.start()])
        found |= set() if per else {(match[2] or match[3], _number(match[1] or match[4]))}
    return found


def _told(said: str) -> tuple[tuple[str, int, str] | None, tuple[int, str] | None]:
    """요청이 말한 (단위, 수, 인용)과 (총점, 인용). 표지가 든 조각이 없거나, 요청에 다른 값이 함께 있으면(고쳐 말함, 과제 여럿) None."""
    told, text = told_items(said, PLACE), re.sub(r"\s+", " ", said)
    count = total = None
    match = COUNT.search(told["평가 영역 수"][1]) if "평가 영역 수" in told else None
    if match and not re.match(r"\s?씩", told["평가 영역 수"][1][match.end():]) and not PER.search(told["평가 영역 수"][1][:match.start()]):
        value = (match[2] or match[3], _number(match[1] or match[4]))
        same_unit = {found for found in _counts(text) if found[0] == value[0]}
        count = (*value, told["평가 영역 수"][1]) if same_unit == {value} else None
    match = TOTAL.search(told["총점"][1]) if "총점" in told else None
    if match:
        values = {_number(next(group for group in found.groups() if group)) for found in TOTAL.finditer(text)}
        total = (values.pop(), told["총점"][1]) if len(values) == 1 else None
    return count, total


def _fmt(value: float) -> str:
    return str(int(value)) if value == int(value) else str(value)


def told_file_problems(skill: str, said: str, paths: list[Path]) -> list[str]:
    """요청에서 말한 평가 영역 수·총점과 다른 채점기준표마다의 알림."""
    if skill != PLACE[0] or not said.strip() or not paths:
        return []
    count, total = _told(said)
    if not count and not total:
        return []
    tables = [(path, table) for path in paths if (table := read_rubric(path))]
    if len(tables) != 1:
        return []          # 채점기준표가 여럿이면 어느 것이 요청의 값인지 정해지지 않는다
    problems = []
    for path, table in tables:
        areas, elements = table.get("영역", []), table.get("요소", [])
        if count and (count[0] != "요소" or elements):          # 요소를 말했는데 요소 열이 없는 양식은 견주지 않는다
            unit, want, quote = count
            counts = {"영역": len(areas), "요소": len(elements)}
            fits = want in counts.values() if unit == "항목" else counts[unit] == want
            if not fits:
                what = "평가 요소 수" if unit == "요소" else "평가 영역 수"
                problems.append(say("told_file_count", file=path.name, what=what, quote=quote, found=counts["요소" if unit == "요소" else "영역"], want=want))
        points = [POINTS.search(cell.text) for cell in areas]
        if total and areas and all(points):
            found = sum(float(match[1]) for match in points)
            if found != total[0]:
                problems.append(say("told_file_total", file=path.name, quote=total[1], found=_fmt(found), want=total[0]))
    return problems

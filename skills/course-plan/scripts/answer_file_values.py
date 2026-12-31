"""만든 파일에서 도구가 읽는 값 (r56, answer_document.file_facts가 부름). 표준 라이브러리만 쓰고 파일을 고치지 않는다.

답변에 "도구가 파일에서 확인한 값" 줄을 붙이고, 본문의 수를 이 값과 견주는 데 쓴다. 읽는 값이 틀리면 더 큰 문제가 되므로
도구가 정해진 꼴로 쓰는 자리만 읽고, 값이 두 꼴로 읽히거나 두 파일이 서로 맞지 않으면 그 값을 내지 않는다 (짐작하지 않는다).
- 문항 출제: 정답및채점기준(make_exam.py의 점수표 "과목 만점"과 선택형 정답표 "문항 | 배점 | 정답")과 학생용 문제지(도구가 쓰는
  "문항배점: 선택형 12문항, 서답형 3문항(100점)" 줄, "1. …", "서답형 1. …" 문두). 문항 미리보기도 이 두 파일로 만든다.
- 수업안: 같은 줄 왼쪽 칸이 "차시"인 글이 "2/4"꼴일 때. 단원 설계서: "단원 차시" 칸 다음 글이 "8차시"꼴일 때 (그 표는 이름표가 줄 전체라 칸 이름표로 읽지 못한다).
- 진도계획: "시수/누계" 열의 칸이 모두 "4/7"꼴이고 누계가 모든 줄에서 시수의 합과 맞을 때만 마지막 누계를 쓴다.
- 채점기준표: answer_told_file.read_rubric의 평가 영역 수와, 모든 영역에 만점이 적혔을 때의 총점.
학습지는 틀이 많고 문항 번호를 AI가 주어 작은 물음 번호와 섞이므로 읽지 않는다. 수업 PPT는 answer_reading.slide_count."""

from __future__ import annotations

import importlib
import re
import zipfile
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree

from answer_draft import Fact, FileFacts
from answer_reading import read_units
from written_notice import NOTICE_END, UNNUMBERED, written_notice

MAX_PART = 20_000_000
MARKS = "①②③④⑤"
KEY_HEAD = ["문항", "배점", "정답"]
NUMBER = r"\d+(?:\.\d+)?"
COUNTS = rf"(?:선택형 (\d+)문항)?(?:, | · )?(?:서답형 (\d+)문항)?"
COUNT_LINES = (re.compile(rf"문항배점\s?:\s?{COUNTS}\(({NUMBER})점\)(?:\s-\s|$)"),          # fill_exam_title._count_texts
               re.compile(rf"^{COUNTS} \(총 ({NUMBER})점\)$"),                                 # make_exam_plain._summary
               re.compile(rf"(?:문항배점\s?:\s?|^)선택형 (\d+)문항\({NUMBER}점\)(?:, | · )서답형 (\d+)문항\({NUMBER}점\)(?:, | · )총점 ({NUMBER})점(?:\s-\s|$)"))          # 두 종류가 함께 있을 때 (위 둘 모두)
START = re.compile(r"^(?:서답형 ?(\d+)\.|\[서답형 (\d+)\]|(\d+)\.)\s+(\S.*)")
WRITTEN_START = re.compile(r"^(?:\[\s*(서답형|서술형|논술형)\s*(\d{1,3})\s*\]|(서답형|서술형|논술형)\s*(\d{1,3})\s*\.)\s*\S")
WRITTEN_COUNT = re.compile(r"(?:서답형|서술형|논술형)\s*\(?\s*([1-9]\d?)\s*(?:문항|문제)")          # "서답형 2문항(100점)", "서답형(1문항)"
WRITTEN_NAMED = re.compile(r"(?:서답형|서술형|논술형)\s*[1-9]|^\W*(?:서답형|서술형|논술형)(?:\s*(?:문항|문제|만점))?\W*$")          # 읽지 못한 꼴의 번호나 소제목. 유의사항 글("서답형은 답안지에…")은 아니다
POINTS_END = re.compile(rf"\s?\[{NUMBER}점\]\s*$")
STEM_WIDTH = 60
LESSON = re.compile(r"^(\d{1,2})\s?/\s?(\d{1,2})(?:\s?\(.*\))?$")
UNIT_HOURS = re.compile(r"^(\d{1,2})\s?차시$")
HOURS = re.compile(r"^\s*(\d{1,3})\s*/\s*(\d{1,3})\s*$")


@dataclass(frozen=True)
class Cell:
    column: int
    row: int
    span: int
    text: str


def local_name(tag: object) -> str:
    return str(tag).rsplit("}", 1)[-1]


def _children(node: ElementTree.Element, name: str) -> list[ElementTree.Element]:
    return [child for child in node if local_name(child.tag) == name]


def cells_of(table: ElementTree.Element) -> list[Cell]:
    """표 바로 아래 줄·칸만 (표 안의 표는 그 칸의 글로만 본다: 칸 주소를 안쪽 표에서 읽지 않는다)."""
    cells = []
    for tc in (tc for tr in _children(table, "tr") for tc in _children(tr, "tc")):
        where = next((node.attrib for node in _children(tc, "cellAddr")), {})
        span = next((node.attrib for node in _children(tc, "cellSpan")), {})
        text = "".join(node.text or "" for node in tc.iter() if local_name(node.tag) == "t")
        if "colAddr" in where and "rowAddr" in where:
            cells.append(Cell(int(where["colAddr"]), int(where["rowAddr"]), int(span.get("colSpan", 1)), text.strip()))
    return cells


def hwpx_tables(path: Path) -> list[list[Cell]]:
    """hwpx의 표마다 칸. 열지 못하면 빈 목록 (열지 못하는 파일은 answer_files가 알린다)."""
    if path.suffix.lower() != ".hwpx" or not path.is_file():
        return []
    found = []
    try:
        with zipfile.ZipFile(path) as archive:
            for name in sorted(name for name in archive.namelist() if re.fullmatch(r"Contents/section\d+\.xml", name)):
                if archive.getinfo(name).file_size > MAX_PART:
                    return []
                root = ElementTree.fromstring(archive.read(name))
                found += [cells_of(table) for table in root.iter() if local_name(table.tag) == "tbl"]
    except (zipfile.BadZipFile, ElementTree.ParseError, OSError, ValueError):
        return []
    return found


def _texts(path: Path) -> list[str]:
    try:
        return [text for _, text in read_units(path)]
    except Exception:          # answer_reading의 FileError, 깨진 zip: 읽지 못하면 값을 내지 않는다
        return []


def _plain(text: str) -> str:
    return re.sub(r"\s", "", text)


def _fmt(value: float) -> str:
    return f"{value:g}"


# ── 문항 출제 ──
def _answer_rows(cells: list[Cell], columns: list[int]) -> list[tuple[str, str, str]]:
    """선택형 정답표의 (번호, 배점, 정답) 묶음들. 번호 칸이 빈 묶음은 뺀다."""
    grid = {(cell.row, cell.column): cell.text.strip() for cell in cells}
    return [found for row in sorted({cell.row for cell in cells if cell.row > 0}) for first in range(0, len(columns), 3)
            if (found := tuple(grid.get((row, columns[first + step]), "") for step in range(3)))[0]]


def _key(path: Path) -> tuple[float | None, dict[int, tuple[str, str]]]:
    """정답및채점기준의 (과목 만점, 선택형 번호 -> (배점, 정답)). 번호가 겹치거나 숫자가 아니면 빈 사전, 점수표가 둘이면 총점 None."""
    totals, rows = [], []
    for cells in hwpx_tables(path):
        heads = sorted((cell for cell in cells if cell.row == 0), key=lambda cell: cell.column)
        names = [_plain(cell.text) for cell in heads]
        if names and names[-1] == "과목만점":
            below = next((cell.text for cell in cells if cell.row == 1 and cell.column == heads[-1].column), "")
            totals.append(float(match[1]) if (match := re.fullmatch(rf"({NUMBER})점", below.strip())) else None)
        elif names and len(names) % 3 == 0 and names == KEY_HEAD * (len(names) // 3):
            rows += _answer_rows(cells, [cell.column for cell in heads])
    numbers = [number for number, _, _ in rows]
    if any(not re.fullmatch(r"[0-9]{1,3}", number) for number in numbers) or len(set(numbers)) != len(numbers):
        return None, {}          # "①", "1²"처럼 숫자가 아닌 번호나 겹친 번호: 짐작하지 않는다
    total = totals[0] if len(totals) == 1 else None
    return total, {int(number): (points, mark) for number, points, mark in rows}


def _paper(path: Path) -> tuple[tuple[int, int, float] | None, list[tuple[str, int, str]]]:
    """학생용 문제지의 (선택형 수, 서답형 수, 총점)과 문두 (종류, 번호, 글). 문항배점 줄이 하나로 정해지지 않으면 None."""
    texts = _texts(path)
    counts = {(int(match[1] or 0), int(match[2] or 0), float(match[3])) for text in texts for pattern in COUNT_LINES
              if (match := pattern.search(text.strip())) and (match[1] or match[2])}
    starts = [("서답형", int(match[1] or match[2]), match[4]) if (match[1] or match[2]) else ("선택형", int(match[3]), match[4])
              for text in texts if (match := START.match(text.strip()))]
    return (counts.pop() if len(counts) == 1 else None), starts


def _short(text: str) -> str:
    text = POINTS_END.sub("", text).replace("|", "/").strip()
    return text if len(text) <= STEM_WIDTH else text[:STEM_WIDTH - 1].rstrip() + "…"


def _preview(starts: list[tuple[str, int, str]], answers: dict[int, tuple[str, str]], counts: tuple[int, int, float]) -> str:
    """시험지 순서의 문항 미리보기 표. 문두 번호가 1부터 빠짐없이 이어지지 않으면 빈 글."""
    chosen = [(number, text) for kind, number, text in starts if kind == "선택형"]
    written = [(number, text) for kind, number, text in starts if kind == "서답형"]
    if [number for number, _ in chosen] != list(range(1, counts[0] + 1)) or [number for number, _ in written] != list(range(1, counts[1] + 1)):
        return ""
    if any(not mark for _, mark in answers.values()):
        return ""          # 정답 칸이 빈 문항이 있으면 미리보기를 내지 않는다
    rows = [f"| {number} | {_short(text)} | {answers[number][1]} |" for number, text in chosen]
    rows += [f"| 서답형 {number} | {_short(text)} | 정답및채점기준 참고 |" for number, text in written]
    return "\n".join(["| 문항 | 문두 (앞부분) | 정답 |", "|---|---|---|", *rows])


ORDER_TITLE = "선지 순서 기준"                                         # make_exam.py가 정답및채점기준에 넣는 제목 (fill_exam_arrange.ORDER_TITLE)
ORDER_PREVIEW_TITLE = "**선지 순서 기준** (도구가 정함, 정답및채점기준과 같음)"
ORDER_LINE = re.compile(r"(\d{1,3})번: \S")


def _order_lines(path: Path, chosen: int) -> list[str]:
    """정답및채점기준의 "N번: …" 줄들. 번호가 1부터 선택형 수까지 빠짐없이 차례대로일 때만 (시험지 순서와 같다는 뜻)."""
    texts = [text.strip() for text in _texts(path)]
    if ORDER_TITLE not in texts:
        return []
    lines = []
    for text in texts[texts.index(ORDER_TITLE) + 1:]:
        if not ORDER_LINE.match(text):
            break
        lines.append(text)
    return lines if [int(ORDER_LINE.match(line)[1]) for line in lines] == list(range(1, chosen + 1)) else []


def _with_order(preview: str, lines: list[str]) -> str:
    """미리보기 표 뒤에 선지 순서 기준 (바147). 표가 없으면 붙이지 않는다: 같은 두 파일에서 읽은 값만 함께 보인다."""
    return f"{preview}\n\n{ORDER_PREVIEW_TITLE}\n" + "\n".join(f"- {line}" for line in lines) if preview and lines else preview


def _exam(paths: list[Path]) -> tuple[tuple[FileFacts, ...], str]:
    keys = [path for path in paths if re.search(r"정답및(?:채점기준|해설)", path.stem) and path.suffix.lower() == ".hwpx"]          # make_exam.py, make_exam_plain.py
    papers = [path for path in paths if path.stem.endswith("학생용") and path.suffix.lower() == ".hwpx"]
    if len(keys) != 1 or len(papers) != 1:
        return (), ""          # 시험이 여럿이거나 한쪽이 없으면 어느 값끼리 견줄지 정해지지 않는다
    total, answers = _key(keys[0])
    counts, starts = _paper(papers[0])
    if not counts or not answers or sorted(answers) != list(range(1, counts[0] + 1)) or (total is not None and total != counts[2]):
        return (), ""
    chosen, written, points = counts
    marks = [mark for _, mark in answers.values()]
    spread = tuple((mark, marks.count(mark)) for mark in MARKS if marks.count(mark)) if all(mark in MARKS and len(mark) == 1 for mark in marks) else ()
    kinds = ", ".join(f"{name} {count}" for name, count in (("선택형", chosen), ("서답형", written)) if count)
    shown = f"{chosen + written}문항({kinds}), 총점 {_fmt(points)}점"
    shown += (", 선택형 정답 " + " ".join(f"{mark} {count}개" for mark, count in spread)) if spread else ""
    facts = (Fact(f"{chosen + written}문항", "문항", chosen + written), Fact(f"{_fmt(points)}점", "점", points),
             Fact(f"선택형 {chosen}문항", "문항", chosen, "선택형"), Fact(f"서답형 {written}문항", "문항", written, "서답형"))
    return (FileFacts(keys[0].name, shown, facts, spread),), _with_order(_preview(starts, answers, counts), _order_lines(keys[0], chosen))


# ── 차시·시수·채점기준표 ──
def _after(path: Path, label: str, shape: re.Pattern) -> re.Match | None:
    """label 칸 바로 다음 글 가운데 shape에 맞는 것. 맞는 값이 하나로 정해지지 않으면 None."""
    texts = _texts(path)
    found = {texts[index + 1].strip() for index in range(len(texts) - 1) if _plain(texts[index]) == label and shape.match(texts[index + 1].strip())}
    return shape.match(found.pop()) if len(found) == 1 else None


def _labelled(path: Path, label: str, shape: re.Pattern) -> re.Match | None:
    """같은 줄 왼쪽 칸이 label인 글 가운데 shape에 맞는 것 (머리 줄 아래의 날짜 "5/12"를 차시로 읽지 않게). 하나로 정해지지 않으면 None."""
    try:
        units = read_units(path)
    except Exception:
        return None
    found = {text.strip() for name, text in units if _plain(name) == label and shape.match(text.strip())}
    return shape.match(found.pop()) if len(found) == 1 else None


def _hours(path: Path) -> int | None:
    """진도계획의 시수 누계. 표 하나에 "시수/누계" 열이 있고 누계가 모든 줄에서 맞을 때만."""
    columns = [(cells, head) for cells in hwpx_tables(path) for head in cells if _plain(head.text) == "시수/누계"]
    if len(columns) != 1:
        return None
    cells, head = columns[0]
    column = [cell.text for cell in sorted(cells, key=lambda cell: cell.row) if cell.column == head.column and cell.row > head.row and cell.text.strip()]
    if any(not HOURS.match(text) for text in column):
        return None          # "○/○", "3/68(예비)"처럼 읽지 못하는 칸이 있으면 끝 줄을 건너뛴 누계가 나올 수 있다
    pairs = [(int(match[1]), int(match[2])) for text in column if (match := HOURS.match(text))]
    sums = [sum(hours for hours, _ in pairs[:index + 1]) for index in range(len(pairs))]
    return pairs[-1][1] if pairs and sums == [total for _, total in pairs] else None


def _one(path: Path, skill: str) -> FileFacts | None:
    if skill == "lesson-plan" and (match := _labelled(path, "차시", LESSON)):
        return FileFacts(path.name, f"차시 {match[1]}/{match[2]}", (Fact(f"{match[2]}차시", "차시", int(match[2])),))
    if skill == "unit-design" and (match := _after(path, "단원차시", UNIT_HOURS)):
        return FileFacts(path.name, f"단원 {match[1]}차시", (Fact(f"{match[1]}차시", "차시", int(match[1])),))
    if skill == "course-plan" and (hours := _hours(path)):
        return FileFacts(path.name, f"시수 누계 {hours}시간", (Fact(f"{hours}시간", "시간", hours),))
    if skill == "rubric":
        told = importlib.import_module("answer_told_file")          # 채점기준표 묶음에만 든 모듈
        table = told.read_rubric(path)
        if not table:
            return None
        areas = table.get("영역", [])
        points = [told.POINTS.search(cell.text) for cell in areas]
        total = sum(float(match[1]) for match in points) if areas and all(points) else None
        shown = f"평가 영역 {len(areas)}개" + (f", 총점 {_fmt(total)}점" if total is not None else "")
        return FileFacts(path.name, shown, (Fact(f"{_fmt(total)}점", "점", total),) if total is not None else ())
    return None


def file_checks(skill: str, paths: list[Path]) -> list[str]:
    """답변에 붙일 서답형 확인 안내. 정답·채점 기준 파일에 도구가 넣은 문장을 옮기고, 없으면(문제지만 만들었거나 make_hwpx.py로 직접 짬) 문제지의 서답형 번호로 만든다.

    번호를 다 읽지 못했으면 번호 없는 문장을 낸다. 서답형이 있다는 표시가 파일에 하나도 없으면 빈 목록이다 (선택형만 있는 시험과 가를 수 없다)."""
    if skill != "assessment-items":
        return []
    texts = [text.strip() for path in paths for text in _texts(path)]
    if told := list(dict.fromkeys(text for text in texts if text.endswith(NOTICE_END))):
        return told
    found = [(match[1] or match[3], int(match[2] or match[4])) for text in texts if (match := WRITTEN_START.match(text))]
    declared = max((int(match[1]) for text in texts for match in WRITTEN_COUNT.finditer(text)), default=0)
    if len(set(found)) < declared or (not found and any(WRITTEN_NAMED.search(text) for text in texts)):
        return [UNNUMBERED]
    return [written_notice(sorted({number for name, number in found if name == kind}), kind) for kind in dict.fromkeys(name for name, _ in found)]


def file_facts(skill: str, paths: list[Path]) -> tuple[tuple[FileFacts, ...], str]:
    """(파일마다 읽은 값, 문항 미리보기). 읽지 못한 파일은 빠진다."""
    if skill == "assessment-items":
        return _exam(paths)
    return tuple(found for path in paths if path.suffix.lower() == ".hwpx" and (found := _one(path, skill))), ""

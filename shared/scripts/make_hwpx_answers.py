"""정답·해설 파일의 정답 번호가 서로 맞는지, 같은 폴더의 원안지 지시와도 맞는지 본다 (Codex 호환 시험, 2026-12-15).

make_hwpx.py와 fill_exam.py의 명령줄이 부른다. 표준 라이브러리만 쓴다. 고치지는 않는다. 한 문서 안에서 다르면 만들지 않고(check_key),
옆의 원안지 지시와 다르면 알리기만 한다(key_notes, exam_notes).
보는 자리: 정답표·문항정보표의 '문항'·'정답' 열, "1번 정답 ③" 같은 해설 제목, 해설 속 "⑤ 정답:"·"정답 ⑤." 표시, 원안지 지시의 answer.
"""

from __future__ import annotations

import importlib
import itertools
import json
import re
from pathlib import Path

CIRCLED = "①②③④⑤"
MARK = re.compile(f"[{CIRCLED}]")
NUMBER_CELL = re.compile(r"^\s*(\d{1,2})\s*번?\s*$")
TITLE = re.compile(r"^[\s\[【(<]*(?:(?:선택형|문항|문제)\s*(\d{1,2})(?!\d|\s*(?:문항|개|점|지))\s*번?|(\d{1,2})\s*(?:번|\.(?!\d)))[\]】)>]*\s*(.*)$", re.S)
ONLY_MARK = re.compile(rf"^[\s(\[:：]*([{CIRCLED}])[\s)\].]*$")           # "1번 (②)"
CHOICE_WORD, WRITTEN_WORD = re.compile("선택형"), re.compile(r"서답|서술|단답|논술|완성형|채점|(?:예시|모범)\s*답안")
NUMBER_HEADS, ANSWER_HEADS = ("문항", "번호", "문항번호"), ("정답", "답", "정답번호")
REASON_HEAD = re.compile("해설|까닭|풀이|설명")
TITLE_ANSWER = re.compile(rf"정답\s*(?:은|:|：)?\s*([{CIRCLED}](?:\s*[,·]\s*[{CIRCLED}])*)")
CHOICE_ANSWER = re.compile(TITLE_ANSWER.pattern + r"(?=\s*(?:[.)\]]|$))")      # "정답 ②."은 선택형, "정답: ① 이산화 탄소"는 빈칸 답
BODY_ANSWER = re.compile(rf"([{CIRCLED}])\s*(?:\(\s*)?정답(?=\s*(?:[:：.,)]|$))")
LEAD_ANSWER = re.compile(rf"^\s*정답\s*(?:은|:|：)?\s*([{CIRCLED}](?:\s*[,·]\s*[{CIRCLED}])*)", re.M)     # "정답 ③. 까닭…"으로 시작하는 문단
PASSAGE = "passage"
MAX_FILES, MAX_BYTES = 40, 1_000_000
Found = dict[int, dict[str, frozenset]]


def _text(value) -> str:
    if isinstance(value, dict):
        value = value.get("text", "")
    return "" if value is None else str(value).replace("**", "")


def _add(found: Found, number: int, place: str, marks) -> None:
    marks = frozenset(marks)
    if marks:
        places = found.setdefault(number, {})
        places[place] = places.get(place, frozenset()) | marks


def _read_table(block: dict, found: Found) -> None:
    rows = [row for row in [block.get("header") or [], *(block.get("rows") or [])] if isinstance(row, list)]
    if not rows:
        return
    head = [re.sub(r"\s", "", _text(cell)) for cell in rows[0]]
    for column, name in enumerate(head):
        numbers = [at for at in range(column) if head[at] in NUMBER_HEADS]
        if name not in ANSWER_HEADS or not numbers:
            continue
        for row in rows[1:]:
            number = NUMBER_CELL.match(_text(row[numbers[-1]])) if len(row) > column else None
            if number:
                _add(found, int(number[1]), "정답표", MARK.findall(_text(row[column])))


def _title(text: str) -> tuple[int, str] | None:
    """("선택형 1번 정답 ②" 같은 글의 번호, 나머지). "1. 선택형 정답"은 문항이 아니라 차례 번호라 보지 않는다."""
    title = TITLE.match(text)
    if not title or title[2] and CHOICE_WORD.search(title[3].split("\n")[0]):
        return None
    return int(title[1] or title[2]), title[3]


def _lines(spec: dict):
    """(블록, 글) 차례로. 표는 글이 None. 서답형 채점 기준 아래는 뺀다: 빈칸 답 ①②를 선지 번호로 잘못 읽는다 (검토, 2026-12-15)."""
    written = 0                                   # 서답형 제목의 수준 (0이면 서답형 아래가 아님)
    for block in spec.get("blocks") or []:
        if not isinstance(block, dict):
            continue
        if block.get("type") == "table":
            if not written:
                yield block, None
            continue
        for text in map(_text, block.get("items") if isinstance(block.get("items"), list) else [block.get("text")]):
            level = int(block.get("level") or 1) if block.get("type") == "heading" else 0
            title = _title(text)
            if title and CHOICE_ANSWER.search(title[1].split("\n")[0]) or CHOICE_WORD.search(text) and (level or title):
                written = 0
            elif level and WRITTEN_WORD.search(text):
                written = level
            elif level and level <= written:
                written = 0
            if not written and not WRITTEN_WORD.search(text.split("\n")[0]):
                yield block, text


def key_answers(spec: dict) -> Found:
    """정답·해설 명세에서 {선택형 문항 번호: {자리: 정답 번호들}}."""
    found: Found = {}
    current = None
    for block, text in _lines(spec):
        if text is None:
            _read_table(block, found)
            continue
        title = _title(text)
        named = (TITLE_ANSWER.search(title[1]) or ONLY_MARK.match(title[1])) if title else None
        if named or block.get("type") == "heading":
            current = title[0] if title else None
        if named:
            _add(found, current, "해설 제목", MARK.findall(named[1]))
        if current is not None:
            _add(found, current, "해설 속 표시", BODY_ANSWER.findall(text) + MARK.findall(" ".join(LEAD_ANSWER.findall(text))))
    return found


def _arrange():
    """시험지 순서로 옮기는 모듈. 문항 스킬에만 있다 (다른 스킬의 묶음에는 시험지 도구가 없다)."""
    try:
        return importlib.import_module("fill_exam_arrange")
    except ImportError:
        return None


def with_exam_blocks(spec, folder: Path):
    """시험지 지시에서 정답표와 해설을 만드는 블록을 보통 블록으로 바꾼다 (fill_exam_arrange.py 상단 설명)."""
    blocks = spec.get("blocks") if isinstance(spec, dict) else None
    if not isinstance(blocks, list) or not any(
            isinstance(block, dict) and (block.get("type") in ("exam_table", "exam_explain") or "exam" in block) for block in blocks):
        return spec
    module = _arrange()
    if module is None:
        raise ValueError("exam_table, exam_explain, exam은 문항 출제 스킬에서만 쓸 수 있습니다")
    return module.expand_blocks(spec, folder)


def _reason_numbers(block: dict) -> set[int]:
    """해설 칸에 선지 번호(①~⑤)를 쓴 표의 문항 번호."""
    rows = [row for row in [block.get("header") or [], *(block.get("rows") or [])] if isinstance(row, list)]
    head = [re.sub(r"\s", "", _text(cell)) for cell in rows[0]] if rows else []
    at = [column for column, name in enumerate(head) if name in NUMBER_HEADS]
    reasons = [column for column, name in enumerate(head) if REASON_HEAD.search(name)]
    numbers = [(NUMBER_CELL.match(_text(row[at[0]])), row) for row in rows[1:] if at and len(row) == len(head)]
    return {int(number[1]) for number, row in numbers if number and any(MARK.search(_text(row[column])) for column in reasons)}


def explained_by_hand(spec: dict, numbers: set[int]) -> list[int]:
    """손으로 쓴 해설이 있는 선택형 번호: "1번…" 글이나 그 아래 문단, 표의 해설 칸에 선지 번호(①~⑤)가 있다. 정답표는 세지 않는다."""
    found, current = set(), None
    for block, text in _lines(spec):
        if text is None:
            found |= _reason_numbers(block)
            continue
        title = _title(text)
        if title or block.get("type") == "heading":
            current = title[0] if title else None
        if current is not None and MARK.search(text):
            found.add(current)
    return sorted(found & numbers)


def _raw_answers(spec: dict) -> dict[int, str]:
    """지시에 적힌 그대로의 {문항 번호: 정답} (도구가 선지를 옮기기 전)."""
    items = [item for item in spec.get("items") or [] if isinstance(item, dict) and item.get("type") != PASSAGE]
    return {number: CIRCLED[item["answer"] - 1] for number, item in enumerate(items, 1)
            if isinstance(item.get("answer"), int) and not isinstance(item["answer"], bool) and 1 <= item["answer"] <= len(CIRCLED)}


def _key_of(found: Found, spec: dict) -> bool:
    """정답이 모두 이 지시와 같은가 (옮기기 전 번호여도). 가형·나형처럼 문항 수만 같은 다른 시험의 해설로 바꾸라고 하지 않는다."""
    return _is_fill_spec(spec) and _same_exam(found, exam_answers(spec)) and any(
        all(frozenset(answers[number]) in places.values() for number, places in found.items()) for answers in (exam_answers(spec), _raw_answers(spec)))


def _named_exam(spec: dict, folder: Path) -> tuple[str, dict] | None:
    """문서가 exam으로 가리킨 지시."""
    names = [block["exam"] for block in spec.get("blocks") or [] if isinstance(block, dict) and isinstance(block.get("exam"), str)]
    try:
        return (names[0], json.loads((folder / names[0]).read_text(encoding="utf-8-sig"))) if names else None
    except (OSError, ValueError):
        return None                               # 까닭은 with_exam_blocks가 알린다


def key_document(spec, source: Path):
    """정답·해설 명세의 자동 블록을 채운다. 옆의 지시로 만들 수 있는 선택형 해설을 손으로 썼으면 막는다.

    도구가 선지를 옮기면 손으로 쓴 해설은 옛 순서로 남는데, 정답 번호만 보아서는 어긋난 줄 모른다 (호환 시험 문제 17, 2026-12-15)."""
    module = _arrange()
    if module and isinstance(spec, dict):
        found = key_answers(spec)
        other = _named_exam(spec, source.parent) or (_newest(source.parent, source, lambda one: _key_of(found, one)) if found else None)
        by_hand = explained_by_hand(spec, module.explainable(other[1])) if other else []
        if by_hand:
            raise ValueError(f"선택형 {', '.join(map(str, by_hand))}번 해설을 손으로 적었음. 시험지와 선지 번호가 어긋날 수 있으니 지우고 "
                             f'{{"type": "exam_explain", "exam": "{other[0]}"}} 블록으로 바꿔 주세요. 까닭은 지시의 verdicts에 적습니다')
    return with_exam_blocks(spec, source.parent)


def exam_answers(spec: dict) -> dict[int, str]:
    """원안지 지시의 {문항 번호: 정답}. 도구가 선지를 옮긴 뒤의 번호다. 공통 지문은 번호가 없다."""
    module = _arrange()
    return _raw_answers(module.arranged_spec(spec) if module else spec)


def _compare(found: Found, exam: dict[int, str], exam_name: str) -> list[str]:
    notes = []
    for number in sorted(found):
        places = dict(found[number])
        if number in exam:
            places[f"원안지 지시({exam_name})"] = frozenset(exam[number])
        if len(set(places.values())) > 1:
            shown = ", ".join(f"{place} {'·'.join(sorted(marks))}" for place, marks in places.items())
            notes.append(f"확인 필요: {number}번 정답이 서로 다릅니다 ({shown}). 문항을 다시 풀어 하나로 맞추세요. 선지 순서를 바꿨다면 해설의 선지별 설명(①~⑤) 번호도 지금 순서로 모두 고친 뒤 파일을 다시 만드세요")
    return notes


def _newest(folder: Path, skip: Path, wanted) -> tuple[str, dict] | None:
    """folder의 JSON 가운데 wanted에 맞는 가장 새 파일. 읽지 못하는 파일은 이 점검과 무관한 것으로 보고 지나간다."""
    files = []
    for path in folder.glob("*.json"):
        try:
            if path.resolve() != skip.resolve() and path.stat().st_size <= MAX_BYTES:
                files.append((path.stat().st_mtime, path))
        except OSError:
            continue
    for _, path in sorted(files, key=lambda pair: pair[0], reverse=True)[:MAX_FILES]:
        try:
            spec = with_exam_blocks(json.loads(path.read_text(encoding="utf-8-sig")), folder)
        except (OSError, ValueError, KeyError, TypeError, RecursionError):
            continue
        if isinstance(spec, dict) and wanted(spec):
            return path.name, spec
    return None


def _same_exam(found: Found, exam: dict[int, str]) -> bool:
    """정답표의 선택형 번호와 원안지 선택형 번호가 같아야 같은 시험으로 본다."""
    return bool(exam) and {number for number, places in found.items() if places} == set(exam)


def _is_fill_spec(spec: dict) -> bool:
    items = spec.get("items")
    return isinstance(items, list) and bool(items) and all(isinstance(item, dict) and "type" in item for item in items)


LISTED_SUMS = re.compile(r"점수\s?조합[^\n]*?더[^\n(]*\((\d+(?:\.\d+)?\s*점?(?:\s*,\s*\d+(?:\.\d+)?\s*점?){3,})\)")          # "더한다(9, 7, 5, 4, 3, 2, 0점)"
POINT_CELL = re.compile(r"\s*(\d+(?:\.\d+)?)\s*점?\s*")
POINT_LINE = re.compile(r"(?:^|\n)\s*(\d+(?:\.\d+)?)\s*점\s*[:：]")


def _levels(table: dict) -> list[set[float]]:
    """채점 요소마다 줄 수 있는 점수들. 점수가 다시 커지는 줄부터 새 요소다. 읽지 못하는 표는 빈 목록."""
    if "배점" not in "".join(map(_text, table.get("header") or [])):
        return []
    parts, last = [], None
    for row in table.get("rows") or []:
        cells = [_text(cell) for cell in row] if isinstance(row, list) else []
        inside = {float(one) for cell in cells for one in POINT_LINE.findall(cell)}          # 한 칸에 "5점: …", "3점: …"
        point = next((float(found[1]) for cell in cells if (found := POINT_CELL.fullmatch(cell))), None)
        if len(inside) > 1:
            parts, last = [*parts, inside], None
        elif point is None:
            return []
        else:
            parts = [*parts, {point}] if last is None or point >= last else [*parts[:-1], parts[-1] | {point}]
            last = point
    return parts if all(len(part) > 1 for part in parts) else []


def _sum_notes(spec: dict) -> list[str]:
    """부분 점수 조합에 늘어놓은 합이 배점표로 나올 수 있는 합과 다르면 알린다 (r66 문항 1 r8: 5·3·0점과 4·2·0점에 6점)."""
    notes, parts = [], []
    for block in spec.get("blocks") or []:
        if not isinstance(block, dict):
            continue
        parts = _levels(block) if block.get("type") == "table" else [] if block.get("type") == "heading" else parts
        listed = LISTED_SUMS.search(_text(block)) if parts else None
        said = {float(one) for one in re.findall(r"\d+(?:\.\d+)?", listed[1])} if listed else set()
        can = {sum(one) for one in itertools.product(*parts)} if listed else set()
        if said != can:
            notes.append(f"- 부분 점수 조합 '{listed[1]}'이 채점표와 다름. 나올 수 있는 합: {', '.join(f'{one:g}' for one in sorted(can, reverse=True))}점. "
                         "합을 늘어놓지 말고 \"채점 요소마다 따로 채점하여 더한다\"로 적어도 됨")
    return notes


def check_key(spec: dict) -> None:
    """정답표·해설 제목·해설 속 정답 번호가 한 문서 안에서 다르면 만들지 않는다. 맞는 문서에서는 다를 수 없는 값이고,
    알리기만 하면 AI가 지나치는 일이 있다 (호환 시험 문제 12, 2026-12-15). 옆 파일과의 차이는 key_notes가 알리기만 한다."""
    notes = _compare(key_answers(spec), {}, "") if isinstance(spec, dict) else []
    if notes:
        raise ValueError("정답 번호가 문서 안에서 서로 달라 파일을 만들지 않았습니다\n" + "\n".join(note.replace("확인 필요: ", "- ", 1) for note in notes))
    if sums := _sum_notes(spec) if isinstance(spec, dict) else []:
        raise ValueError("채점 기준의 점수가 서로 달라 파일을 만들지 않았습니다\n" + "\n".join(sums))


def key_notes(spec: dict, source: Path) -> list[str]:
    """정답·해설 명세(source)를 만들기 전에: 문서 안에서 다르면 멈추고(ValueError), 같은 폴더의 원안지 지시와 다르면 알린다."""
    check_key(spec)
    found = key_answers(spec) if isinstance(spec, dict) else {}
    if not found:
        return []
    other = _newest(source.parent, source, lambda one: _is_fill_spec(one) and _same_exam(found, exam_answers(one)))
    return _compare(found, exam_answers(other[1]), other[0]) if other else _compare(found, {}, "")


def exam_notes(spec: dict, source: Path) -> list[str]:
    """원안지 지시(source)로 만들 때: 같은 폴더에 이미 있는 정답·해설 명세와 견준다."""
    exam = exam_answers(spec)
    other = _newest(source.parent, source, lambda one: _same_exam(key_answers(one), exam)) if exam else None
    if not other:
        return []
    return [note.replace("확인 필요: ", "", 1) + f" (정답·해설 명세: {other[0]})" for note in _compare(key_answers(other[1]), exam, source.name)]

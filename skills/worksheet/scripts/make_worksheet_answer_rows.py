"""교사용 정답지 줄 뽑기.

학습지 내용(make_worksheet.py 입력 JSON) → 정답지 줄 목록. 줄 뽑기는 이 파일 한 곳뿐이다
(make_worksheet_answers.py 가 이 결과를 표로 그린다).

줄 하나 = {no, kind, group, answer, explain, point, paths, show}
  no     번호 글. 활동지 "활동번호-차례"(1-1, 1-2 …: 빈칸·답 칸), 문항(question 부품·형성평가)은 그 문항 번호,
         개념 정리 빈칸 "개념 1"…, 용어·연표 칸의 빈칸 "용어 1"…, 도전 과제 "도전"(둘 넘으면 "도전 1", "도전 2"),
         활동 전체에 붙은 예시 답안·채점 포인트·지도 메모 줄은 "활동 N"
  kind   blank(글 속 [[빈칸]]) | slot(답 칸의 answer) | question(문항) | challenge(도전 과제) | activity(활동 전체 칸)
  group  줄이 속한 묶음 이름(정답지 표에서 묶음이 바뀔 때 띠 한 줄)
  answer · explain · point   입력에 적힌 그대로의 글. 없으면 ""
  paths  그 값이 나온 입력 자리(점 경로). 빈칸은 "<글 자리>#<차례>". 정답 검토(references/answer-review.md)가 이 자리를 쓴다
  show   정답지에 보일 글: [[ ]]·서식 꼬리표를 걷고, 선택형은 "③ 보기 글", 인정 답안·지도 메모·예상 시간을 붙인 것
         (답 글 끝의 "채점: …" 줄은 채점 기준이 비었을 때 show.point 로 옮겨 보인다)

차례는 학습지에 나오는 차례(활동/주제 → 부품 안 글·칸 차례, 두 단은 왼쪽 단 다음 오른쪽 단 → 활동 전체 줄).
답이 없는 쓰기 칸은 줄을 만들지 않는다. 문항·도전 과제는 답이 없어도 줄을 만든다.
머리(학습 목표·핵심 질문)와 마무리(스스로 평가)의 글은 보지 않는다.

명령 줄: python make_worksheet_answer_rows.py 입력.json   → 줄 목록 JSON 을 표준 출력
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

CIRCLE = ("①", "②", "③", "④", "⑤", "⑥", "⑦", "⑧")
BLANK = re.compile(r"\[\[([^\n]+?)\]\]")
TAG = re.compile(r"\{\[[^\]\n]*\]\}|\{\[/\]\}")        # 서식 꼬리표 {[…]} … {[/]}
SCORE_MARK = "\n채점: "
NOTE_MORE = {"accept": "인정 답안", "tip": "지도 메모", "time": "예상 시간"}
ACTIVITY_KEYS = ("model", "accept", "point", "tip", "time", "explain")
FNV_OFFSET, FNV_PRIME, UINT32 = 2166136261, 16777619, 0xFFFFFFFF
BASE36 = "0123456789abcdefghijklmnopqrstuvwxyz"


def _is_obj(value) -> bool:
    return isinstance(value, dict)


def _items(value) -> list:
    return value if isinstance(value, list) else []


def _number_text(value) -> str:
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def text_of(value) -> str:
    """입력 값의 글. 목록은 ", "로 잇고, 참·거짓·없음·객체는 빈 글."""
    if value is None or isinstance(value, bool):
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, (int, float)):
        return _number_text(value)
    if isinstance(value, list):
        return ", ".join(part for part in (text_of(item) for item in value) if part != "")
    return ""


def filled(value) -> bool:
    return text_of(value).strip() != ""


def clean(value) -> str:
    """보일 글: 서식 꼬리표와 [[ ]] 표기를 걷는다."""
    return BLANK.sub(r"\1", TAG.sub("", text_of(value))).strip()


def _join_lines(parts: list[str]) -> str:
    return "\n".join(part for part in parts if part != "")


def blanks_of(text: str) -> list[str]:
    return BLANK.findall(text)


def _base36(number: int) -> str:
    if number == 0:
        return "0"
    digits = []
    while number:
        number, rest = divmod(number, 36)
        digits.append(BASE36[rest])
    return "".join(reversed(digits))


def _utf16_units(text: str) -> list[int]:
    raw = text.encode("utf-16-le", "surrogatepass")
    return [int.from_bytes(raw[i:i + 2], "little") for i in range(0, len(raw), 2)]


def note_hash(text: str) -> str:
    """빈칸 해설 열쇠의 해시(FNV-1a 32비트, UTF-16 단위). 편집기 자료의 열쇠와 같은 값이 나온다."""
    value = FNV_OFFSET
    for unit in _utf16_units(text):
        value = ((value ^ unit) * FNV_PRIME) & UINT32
    return _base36(value)


def note_key(answer: str, seen: dict) -> str:
    """빈칸 해설·채점 기준 열쇠: "a"+해시. 같은 부품에 같은 답이 또 있으면 "_2", "_3" …"""
    key = "a" + note_hash(str(answer).strip())
    seen[key] = seen.get(key, 0) + 1
    return f"{key}_{seen[key]}" if seen[key] > 1 else key


def _note_of(notes, key: str, index: int) -> dict | None:
    if isinstance(notes, dict):
        if key in notes:
            return notes[key] if _is_obj(notes[key]) else None
        old = notes.get(str(index))
        return old if _is_obj(old) else None
    if isinstance(notes, list) and index < len(notes):       # 옛 자료: 순번 배열
        return notes[index] if _is_obj(notes[index]) else None
    return None


class _Rows:
    """줄 목록과 지금 묶음 이름."""

    def __init__(self) -> None:
        self.items: list[dict] = []
        self.group = ""

    def add(self, kind: str, no: str, answer, explain, point, paths, show: dict | None = None,
            more: dict | None = None) -> None:
        row = {"no": no, "kind": kind, "group": self.group,
               "answer": text_of(answer), "explain": text_of(explain), "point": text_of(point),
               "paths": {"answer": paths[0] or None, "explain": paths[1] or None, "point": paths[2] or None},
               "show": {"answer": show["answer"] if show else clean(answer),
                        "explain": show["explain"] if show and show.get("explain") is not None else clean(explain),
                        "point": clean(point)}}
        # 틀 변환(convert_frame.py)은 채점 포인트를 답 글 끝 "채점: …" 줄로 붙인다. 정답지에서는 채점 기준 칸으로 옮겨 보인다
        if not show and not row["show"]["point"] and SCORE_MARK in row["show"]["answer"]:
            at = row["show"]["answer"].index(SCORE_MARK)
            row["show"]["point"] = row["show"]["answer"][at + len(SCORE_MARK):].strip()
            row["show"]["answer"] = row["show"]["answer"][:at].strip()
        if more:
            row["more"] = more
        self.items.append(row)


class _Owner:
    """부품(또는 주제) 하나의 빈칸 세기: 빈칸 해설·채점 기준 자리(blank_notes)의 차례."""

    def __init__(self, path: str | None, obj) -> None:
        self.path = path
        self.obj = obj if _is_obj(obj) else {}
        self.count = 0
        self.seen: dict = {}


def _blank_rows(out: _Rows, text, text_path: str, owner: _Owner, number) -> None:
    if not isinstance(text, str):
        return
    for index, answer in enumerate(blanks_of(text)):
        order = owner.count
        owner.count += 1
        key = note_key(answer, owner.seen)
        notes = (_note_of(owner.obj.get("blank_notes"), key, order) if owner.path is not None else None) or {}
        base = f"{owner.path}.blank_notes.{key}" if owner.path is not None else None
        out.add("blank", number(), answer.strip(), notes.get("explain"), notes.get("point"),
                [f"{text_path}#{index}", base and f"{base}.explain", base and f"{base}.point"])


def _slot_row(out: _Rows, path: str, obj, number) -> None:
    """답 칸 객체(answer 키를 가진 부품·칸·단계): 답·해설·채점 기준 중 하나라도 있으면 줄."""
    if not _is_obj(obj) or not any(filled(obj.get(key)) for key in ("answer", "explain", "point")):
        return
    out.add("slot", number(), obj.get("answer"), obj.get("explain"), obj.get("point"),
            [f"{path}.answer", f"{path}.explain", f"{path}.point"])


def _whole_number(value) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value) if value.is_integer() else None
    if isinstance(value, str) and re.fullmatch(r"\s*-?\d+\s*", value):
        return int(value)
    return None


def choice_text(question) -> str:
    """문항 정답의 보일 글: 선택형은 "③ 보기 글", O·X 는 대문자."""
    question = question if _is_obj(question) else {}
    answer = question.get("answer")
    options = question.get("options")
    if isinstance(options, list):
        number = _whole_number(answer)
        if number is not None and 1 <= number <= len(options):
            mark = CIRCLE[number - 1] if number <= len(CIRCLE) else f"{number}."
            return f"{mark} {clean(options[number - 1])}"
        return clean(answer)
    if question.get("kind") == "O·X":
        return clean(answer).upper()
    return clean(answer)


def _question_row(out: _Rows, path: str, question, number: str) -> None:
    question = question if _is_obj(question) else {}
    out.add("question", number, question.get("answer"), question.get("explain"), question.get("point"),
            [f"{path}.answer", f"{path}.explain", f"{path}.point"], {"answer": choice_text(question)})


def _cell(out: _Rows, path: str, cell, owner: _Owner, number, head: bool = False) -> None:
    """표 칸: 글이면 빈칸, answer 를 가진 객체는 답 칸, 합쳐 가려진 칸(m)은 건너뜀."""
    if isinstance(cell, str):
        _blank_rows(out, cell, path, owner, number)
        return
    if not _is_obj(cell) or cell.get("m"):
        return
    if "text" in cell:
        _blank_rows(out, cell["text"], f"{path}.text", owner, number)
        return
    if not head:
        _slot_row(out, path, cell, number)


def _columns(out: _Rows, path: str, part: dict, number) -> None:
    for col_index, col in enumerate(_items(part.get("cols"))):
        for index, child in enumerate(_items(col)):
            if not _is_obj(child) or child.get("kind") != "columns":
                _part(out, f"{path}.cols.{col_index}.{index}", child, number)


def _listed(out: _Rows, path: str, part: dict, owner: _Owner, number, plain_text: bool) -> None:
    """items 를 가진 부품(steps·pictures): 글 항목은 빈칸만, 객체 항목은 글의 빈칸과 답 칸."""
    for index, item in enumerate(_items(part.get("items"))):
        if isinstance(item, str) and plain_text:
            _blank_rows(out, item, f"{path}.items.{index}", owner, number)
        elif _is_obj(item):
            _blank_rows(out, item.get("text"), f"{path}.items.{index}.text", owner, number)
            _slot_row(out, f"{path}.items.{index}", item, number)


def _table_part(out: _Rows, path: str, part: dict, owner: _Owner, number) -> None:
    if part.get("kind") == "labels":
        for index, row in enumerate(_items(part.get("rows"))):
            if isinstance(row, list) and row:
                _blank_rows(out, row[0], f"{path}.rows.{index}.0", owner, number)
                _cell(out, f"{path}.rows.{index}.1", row[1] if len(row) > 1 else None, owner, number)
        return
    for index, cell in enumerate(_items(part.get("header"))):
        _cell(out, f"{path}.header.{index}", cell, owner, number, head=True)
    for row_index, row in enumerate(_items(part.get("rows"))):
        for index, cell in enumerate(_items(row)):
            _cell(out, f"{path}.rows.{row_index}.{index}", cell, owner, number)


def _part(out: _Rows, path: str, part, number) -> None:
    """활동 부품 하나. 학습지에 나오는 차례로 줄을 만든다."""
    if not _is_obj(part):
        return
    kind = part.get("kind")
    owner = _Owner(path, part)

    def text(key: str) -> None:
        _blank_rows(out, part.get(key), f"{path}.{key}", owner, number)

    if kind == "columns":
        _columns(out, path, part, number)
    elif kind == "question":
        _question_row(out, f"{path}.item", part.get("item"), text_of(part.get("number", 1)) or "1")
    elif kind == "challenge":
        text("text")
        out.add("challenge", "도전", part.get("answer"), part.get("explain"), part.get("point"),
                [f"{path}.answer", f"{path}.explain", f"{path}.point"])
    elif kind in ("text", "stars"):
        text("text")
    elif kind in ("card", "source", "hint"):
        text("text")
        text("note")
    elif kind in ("lines", "space"):
        _slot_row(out, path, part, number)
    elif kind == "frame":
        text("text" if part.get("text") is not None else "starter")
        _slot_row(out, path, part, number)
    elif kind == "choices":
        for index, item in enumerate(_items(part.get("items"))):
            _blank_rows(out, item, f"{path}.items.{index}", owner, number)
        _slot_row(out, path, part, number)
    elif kind in ("steps", "pictures"):
        _listed(out, path, part, owner, number, plain_text=kind == "steps")
    elif kind in ("labels", "grid"):
        _table_part(out, path, part, owner, number)
    elif kind == "check":
        if isinstance(part.get("items"), list):
            for index, item in enumerate(part["items"]):
                _blank_rows(out, item, f"{path}.items.{index}", owner, number)
        else:
            text("text")


def _counter(template: str):
    count = 0

    def number() -> str:
        nonlocal count
        count += 1
        return template.format(count)
    return number


def _activity_rows(out: _Rows, doc: dict) -> None:
    for index, activity in enumerate(_items(doc.get("activities"))):
        if not _is_obj(activity):
            continue
        order, path = index + 1, f"activities.{index}"
        title = clean(activity.get("title"))
        out.group = f"활동 {order}" + (f" · {title}" if title else "")
        number = _counter(f"{order}-{{}}")
        for part_index, part in enumerate(_items(activity.get("parts"))):
            _part(out, f"{path}.parts.{part_index}", part, number)
        if not any(filled(activity.get(key)) for key in ACTIVITY_KEYS):
            continue
        more = {"answer": [], "explain": []}
        if filled(activity.get("accept")):
            more["answer"].append({"label": NOTE_MORE["accept"], "text": text_of(activity["accept"]),
                                   "path": f"{path}.accept"})
        for key in ("tip", "time"):
            if filled(activity.get(key)):
                more["explain"].append({"label": NOTE_MORE[key], "text": text_of(activity[key]), "path": f"{path}.{key}"})

        def tail(notes: list[dict]) -> list[str]:
            return [f"{note['label']}: {clean(note['text'])}" for note in notes]

        out.add("activity", f"활동 {order}", activity.get("model"), activity.get("explain"), activity.get("point"),
                [f"{path}.model", f"{path}.explain", f"{path}.point"],
                {"answer": _join_lines([clean(activity.get("model")), *tail(more["answer"])]),
                 "explain": _join_lines([clean(activity.get("explain")), *tail(more["explain"])])}, more)


def _pair_rows(out: _Rows, rows, base: str, number) -> None:
    """[이름, 풀이] 쌍 목록(용어 풀이, 한눈에 보기)의 빈칸. 해설을 달 자리는 없다."""
    nobody = _Owner(None, None)
    for index, row in enumerate(_items(rows)):
        if isinstance(row, list):
            for side in (0, 1):
                _blank_rows(out, row[side] if len(row) > side else None, f"{base}.{index}.{side}", nobody, number)


def _concept_rows(out: _Rows, doc: dict) -> None:
    concept, term = _counter("개념 {}"), _counter("용어 {}")
    out.group = "개념 정리"
    for index, topic in enumerate(_items(doc.get("topics"))):
        if not _is_obj(topic):
            continue
        owner = _Owner(f"topics.{index}", topic)
        for row_index, row in enumerate(_items(topic.get("rows"))):
            if not _is_obj(row):
                continue
            base = f"topics.{index}.rows.{row_index}.lines"
            if isinstance(row.get("lines"), str):
                _blank_rows(out, row["lines"], base, owner, concept)
            for line_index, line in enumerate(_items(row.get("lines"))):
                _blank_rows(out, line, f"{base}.{line_index}", owner, concept)
    out.group = "용어 풀이"
    _pair_rows(out, doc.get("terms"), "terms", term)
    side = doc.get("side")
    if _is_obj(side):
        out.group = clean(side.get("title")) or "한눈에 보는 연표"
        _pair_rows(out, side.get("items"), "side.items", term)
    out.group = "형성평가"
    for index, question in enumerate(_items(doc.get("questions"))):
        _question_row(out, f"questions.{index}", question, str(index + 1))
    challenge = doc.get("challenge")
    if challenge is not None and challenge != "":
        out.group = "도전 과제"
        if _is_obj(challenge):
            out.add("challenge", "도전", challenge.get("answer"), challenge.get("explain"), challenge.get("point"),
                    ["challenge.answer", "challenge.explain", "challenge.point"])
        else:
            out.add("challenge", "도전", "", "", "", [None, None, None])


def rows(doc) -> list[dict]:
    """정답지 줄 목록."""
    doc = doc if _is_obj(doc) else {}
    out = _Rows()
    if isinstance(doc.get("topics"), list):
        _concept_rows(out, doc)
    else:
        _activity_rows(out, doc)
    challenges = [row for row in out.items if row["kind"] == "challenge"]
    if len(challenges) > 1:
        for index, row in enumerate(challenges, 1):
            row["no"] = f"도전 {index}"
    return out.items


def read(doc, path: str):
    """paths 의 자리에서 값을 읽는다. "…#2" 는 그 글의 셋째 [[ ]] 안. 없으면 None."""
    found = re.fullmatch(r"(.*)#(\d+)", str(path))
    if found:
        text = read(doc, found.group(1))
        blanks = blanks_of(text) if isinstance(text, str) else []
        return blanks[int(found.group(2))] if int(found.group(2)) < len(blanks) else None
    value = doc
    for key in str(path).split("."):
        if isinstance(value, dict):
            value = value.get(key)
        elif isinstance(value, list) and key.isdigit() and int(key) < len(value):
            value = value[int(key)]
        else:
            return None
    return value


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        sys.stderr.write("사용법: python make_worksheet_answer_rows.py 입력.json\n")
        return 2
    try:
        doc = json.loads(Path(args[0]).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as error:
        sys.stderr.write(f"정답지 줄을 만들지 못함: {error}\n")
        return 1
    sys.stdout.buffer.write(json.dumps(rows(doc), ensure_ascii=False).encode("utf-8"))
    return 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):      # 윈도 기본 출력(cp949)이면 도구가 한글 알림을 읽지 못한다
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    raise SystemExit(main())

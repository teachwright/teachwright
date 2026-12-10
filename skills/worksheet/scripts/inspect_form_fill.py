"""용도가 정해진 자리에 학습지 내용을 넣을 지시(fill_hwpx 지시)를 만들고, 양식으로 남길 때 비울 자리를 정한다.

학생용은 빈칸 [[답]] 을 ( ) 로 바꾸고 정답을 넣지 않는다. 교사용은 ( 답 ) 과 [정답] 줄을 넣는다.
"""

from __future__ import annotations

import re
from typing import Any, Callable

import fill_hwpx as fh
from fill_hwpx import Form
from inspect_form_regions import INFO_RE, KEEP_RE, PERSONAL_RE, Region, clip, is_name_cell

CHARS_PER_LINE = 40
TEXT_EXTRA = 120
TEXT_MIN = 60
ANSWER_MAX = 800
TITLE_MAX = 40
INFO_MAX = 40
BLANK_MIN, BLANK_MAX = 8, 24
BLANK_RE = re.compile(r"\[\[([^\[\]]{1,200})\]\]")
BROKEN_BLANK_RE = re.compile(r"\[\[[^\]]*(\]\])?")
ANY_BLANK_RE = re.compile(r"\[\[.*?\]\]", re.S)       # 학생용: 안에 무엇이 들었든 짝이 맞는 빈칸 전체
OPEN_BLANK_RE = re.compile(r"\[\[[^\n]*")              # 학생용: 짝 없이 열린 빈칸은 그 줄 끝까지 정답으로 본다
SENTENCE_END = ".!?。！？"
CLOSERS = SENTENCE_END + "\"'”’)"

Fill = dict[str, Any]


def clip_text(value: object, limit: int) -> str:
    """칸 글: 빈칸 '(        )' 의 공백을 살리려고 공백은 합치지 않는다(탭만 공백으로)."""
    text = "" if value is None else str(value)
    return text.replace("\r\n", "\n").replace("\r", "\n").replace("\t", " ").strip()[:limit]


def cut_blank(text: str) -> str:
    """길이로 자르다 짝 없이 남은 [[ · {{ 를 지운다. 학생용에 정답 글자가 새지 않게."""
    for opener, closer in (("[[", "]]"), ("{{", "}}")):
        at = text.rfind(opener)
        if at >= 0 and text.find(closer, at + 2) < 0:
            text = text[:at]
    return re.sub(r"[\[{]+$", "", text).rstrip()


def _plain_end(text: str, end: int, lines: float) -> int:
    seen = 1
    for index, letter in enumerate(text[:end]):
        if letter == "\n":
            seen += 1
            if seen > lines:
                return index
    return end


def _is_stop(text: str, index: int) -> bool:
    letter, after = text[index], text[index + 1:index + 2]
    before = text[index - 1] if index else ""
    if letter in SENTENCE_END and not (letter == "." and before.isdigit() and after.isdigit()):
        return not after or after in CLOSERS or after.isspace()
    return letter in "다요" and (not after or after.isspace() or after in SENTENCE_END)


def fit_text(value: object, chars: int, lines: float = float("inf")) -> str:
    """글자·줄 한도를 넘으면 마지막 온전한 문장까지만 남긴다. 빈칸·수식 안은 문장 끝이 아니다."""
    text = clip_text(value, 10 ** 9)
    end = _plain_end(text, max(0, chars), lines)
    if len(text) <= end:
        return cut_blank(text)
    last, index = 0, 0
    while index < len(text):
        opener = text[index:index + 2]
        if opener in ("[[", "{{"):
            close = text.find("]]" if opener == "[[" else "}}", index + 2)
            if close < 0:
                break
            index = close + 2
            continue
        if not _is_stop(text, index):
            index += 1
            continue
        index += 1
        while index < len(text) and text[index] in CLOSERS:
            index += 1
        if index <= end:
            last = index
    return cut_blank(text[:last])


def text_max(region: Region) -> int:
    return max(TEXT_MIN, region["lines"] * CHARS_PER_LINE + TEXT_EXTRA)


def _blank_box(answer: str) -> str:
    return "(" + " " * max(BLANK_MIN, min(BLANK_MAX, len(answer) * 2 + 4)) + ")"


def text_for(entry: dict[str, str], who: str) -> str:
    """학생용·교사용 글. 학생용에는 정답(answer)과 빈칸 속 글을 넣지 않는다."""
    if who != "teacher":
        body = ANY_BLANK_RE.sub(lambda m: _blank_box(m.group(0)[2:-2]), entry["text"])
        return OPEN_BLANK_RE.sub(_blank_box(""), body)
    body = BLANK_RE.sub(lambda m: f"( {m.group(1).strip()} )", entry["text"])
    body = BROKEN_BLANK_RE.sub(lambda m: re.sub(r"^\[\[|\]\]$", "", m.group(0)), body)
    return f"{body}\n[정답] {entry['answer']}" if entry["answer"] else body


def _entry(content: dict, region: Region) -> dict[str, str] | None:
    raw = (content.get("regions") or {}).get(str(region["id"]))
    if raw is None:
        return None
    source = raw if isinstance(raw, dict) else {"text": raw}
    text = fit_text(str(source.get("text") or "").replace("**", ""), text_max(region))
    if not text:
        return None
    return {"text": text, "answer": clip_text(str(source.get("answer") or "").replace("**", ""), ANSWER_MAX)}


# ---------------------------------------------------------------- 문단 지시

def para_find(form: Form, number: int, where: str) -> Fill:
    """문단 번호 -> 그 문단 글 전체를 찾는 find 지시(같은 글이 앞에 있으면 nth)."""
    target = next((p for p in form.paragraphs if p.cell is None and p.number == number), None)
    if target is None:
        raise fh.FillError(f"{where}: 문단 {number} 없음")
    text = target.text
    if not text.strip() or fh.OBJECT in text:
        raise fh.FillError(f"{where}: 문단 {number}에는 바꿀 글이 없음")
    before = 0
    for paragraph in form.paragraphs:
        if paragraph is target:
            break
        if paragraph.kind != fh.MEMO:
            before += paragraph.text.count(text)
    return {"find": text, "nth": before + 1}


class FillBuilder:
    """같은 칸·같은 문단은 한 번만 채운다(겹치면 fill_hwpx 가 파일을 만들지 않는다)."""

    def __init__(self, form: Form) -> None:
        self.form = form
        self.fills: list[Fill] = []
        self._seen: set[tuple] = set()

    def cell(self, table: int, row: int, col: int, text: str) -> None:
        key = ("c", table, row, col)
        if key not in self._seen:
            self._seen.add(key)
            self.fills.append({"table": table, "row": row, "col": col, "text": text})

    def para(self, number: int, text: str, prefix: str = "") -> None:
        key = ("p", number)
        if key not in self._seen:
            self._seen.add(key)
            self.fills.append({**para_find(self.form, number, f"문단 {number}"), "replace": prefix + text})

    def put(self, target: dict, text: str) -> None:
        kind = target["kind"]
        if kind == "para":
            self.para(target["para"], text)
        elif kind == "line":
            self.para(target["para"], text, target["prefix"])
        elif kind == "cell":
            self.cell(target["table"], target["row"], target["col"], text)
        elif kind == "group" and target["cells"]:
            self.cell(target["table"], target["cells"][0]["row"], target["cells"][0]["col"], text)


# ---------------------------------------------------------------- 내용 채우기

def _put_info(builder: FillBuilder, region: Region, content: dict) -> None:
    info = content.get("info") if isinstance(content.get("info"), dict) else {}
    for cell in region["target"]["cells"]:
        value = clip(info.get(cell["key"]), INFO_MAX)
        if value:
            builder.cell(region["target"]["table"], cell["row"], cell["col"], value)


def _overflow_note(region: Region, text: str) -> str | None:
    lines = sum(max(1, -(-len(part) // CHARS_PER_LINE)) for part in text.split("\n"))
    if lines > region["lines"] + 1:
        return (f"확인: {region['id']}번 '{region['label']}'의 글(약 {lines}줄)이 칸({region['lines']}줄)보다 길어 "
                "칸이 늘어날 수 있어요.")
    return None


def build_fills(form: Form, regions: list[Region], content: dict, who: str) -> tuple[list[Fill], list[str]]:
    """자리와 용도, 학습지 내용 -> fill_hwpx 지시의 fills 와 알림. 내용이 없는 자리는 양식 그대로 둔다."""
    builder, notes = FillBuilder(form), []
    for region in regions:
        use = region["use"]
        if use == "keep":
            continue
        if use == "info":
            _put_info(builder, region, content)
            continue
        if use == "title":
            text = clip(content.get("title"), TITLE_MAX)
        else:
            entry = _entry(content, region)
            text = text_for(entry, who) if entry else ""
        if not text:
            notes.append(f"{region['id']}번 '{region['label']}'({use}): 넣을 내용이 없어 양식 그대로 둡니다.")
            continue
        builder.put(region["target"], text)
        warning = _overflow_note(region, text)
        notes.extend([warning] if warning else [])
    return builder.fills, notes


# ---------------------------------------------------------------- 양식으로 남기기: 비울 자리

def _student_group_cells(region: Region) -> list[dict]:
    target = region["target"]
    return target["cells"] if target["kind"] == "group" else []


def _blank_region(builder: FillBuilder, region: Region) -> None:
    """새로 채울 용도의 자리를 비운다. 칸 이름·표 머리 줄은 자리가 아니므로 그대로 남는다."""
    target = region["target"]
    if target["kind"] == "info":
        for cell in target["cells"]:
            builder.cell(target["table"], cell["row"], cell["col"], "")
    elif target["kind"] == "line":
        builder.para(target["para"], "", target["prefix"])
    else:
        builder.put(target, "")


def _blank_students(builder: FillBuilder, region: Region) -> None:
    """학생이 쓰는 칸(성찰·소감 등)에 남은 학생 글을 비운다."""
    target = region["target"]
    for cell in _student_group_cells(region):
        builder.cell(target["table"], cell["row"], cell["col"], "")
    if target["kind"] in ("cell", "line") and KEEP_RE.search(region["label"]):
        _blank_region(builder, region)


def _is_name_only(box: dict) -> bool:
    """칸 이름만 든 칸. 숫자가 섞인 글("3학년")은 값이다."""
    return is_name_cell(box) and not any(letter.isdigit() for letter in box["text"])


def _blank_personal(builder: FillBuilder, tables: list[dict]) -> None:
    """이름·번호·학년 반 같은 개인 정보 칸의 값 칸을 비운다. 3줄 넘는 표의 맨 윗줄은 표 머리로 보고 건드리지 않는다.

    값 칸은 오른쪽 칸, 오른쪽이 또 다른 칸 이름이면(이름 | 번호 처럼 이름이 한 줄에 늘어선 표) 바로 아래 칸이다.
    칸 이름 칸은 비우지 않는다. 숫자가 든 글("3학년")은 값으로 보고 칸 이름으로 치지 않는다.
    """
    for table in tables:
        at = {(c["r"], c["c"]): c for c in table["cells"]}
        for label in table["cells"]:
            text = clip(label["text"], 99)
            if label["obj"] or not text or len(text) > 14 or any(letter.isdigit() for letter in text):
                continue
            if not (INFO_RE.search(text) or PERSONAL_RE.search(text)):
                continue
            if label["r"] == 0 and table["rows"] >= 3:
                continue
            box = at.get((label["r"], label["c"] + label["cs"]))
            if box is None or _is_name_only(box):
                box = at.get((label["r"] + label["rs"], label["c"]))
            if box and not box["obj"] and clip(box["text"], 99) and not _is_name_only(box):
                builder.cell(table["n"], box["r"] + 1, box["c"] + 1, "")


def blank_fills(form: Form, regions: list[Region], tables: list[dict]) -> list[Fill]:
    """고친 학습지를 다음에 쓸 양식으로 남길 때 비울 자리의 지시.

    비우는 것: 제목·학습 목표·활동·문제 등 새로 채울 자리(학생 답, 교사용 정답·값), 단원·차시·교과,
    학생이 쓰는 칸의 글, 이름·번호 같은 개인 정보 값 칸. 남기는 것: 칸 이름, 표 머리 줄, 표 구조, 서식, '그대로 두기' 자리.
    """
    builder = FillBuilder(form)
    for region in regions:
        if region["use"] != "keep":
            _blank_region(builder, region)
        else:
            _blank_students(builder, region)
    _blank_personal(builder, tables)
    return [fill for fill in builder.fills if _has_text_to_blank(form, fill)]


def _has_text_to_blank(form: Form, fill: Fill) -> bool:
    """이미 빈 자리는 지시에서 뺀다(지시가 없을 때 fill_hwpx 가 거부하지 않게)."""
    if "find" in fill:
        return fill["find"].strip() != fill["replace"].strip()
    table = next((t for t in form.tables if t.number == fill["table"]), None)
    cells = table.cells if table else ()
    cell = next((c for c in cells if (c.row, c.col) == (fill["row"] - 1, fill["col"] - 1)), None)
    return cell is not None and bool(cell.text.replace(fh.OBJECT, "").strip())


__all__ = ["blank_fills", "build_fills", "fit_text", "text_for"]

"""문항정보표의 줄을 시험지의 문항과 번호로 맞춰 본다. 표준 라이브러리만 쓴다."""

from __future__ import annotations

import json
import re
import unicodedata
from typing import NamedTuple

from make_hwpx_answers import ANSWER_HEADS, NUMBER_HEADS, WRITTEN_WORD

CODE_HEAD, POINT_HEAD = "성취기준", re.compile(r"배점\(?점?\)?")
TOTAL = re.compile(r"(?:총)?(?:합계|소계|총계|계|전체)(?:\(.*\))?")          # "합계(2문항)"은 문항 줄이 아니다
RANGE = re.compile(r"(\D*)(\d+)번?[~-](\d+)번?")
CHOSEN_WORD = re.compile("선택|객관")
MOST = 100
KIND = re.compile(r"(?:선택|선다|연결|진위|서답|서술|단답|논술|서논술|약술|구술|완성)(?:형\S*)?|객관식|주관식")          # 유형 칸에 적는 말. "서술문", "단어"는 유형이 아니다
KIND_HEAD = re.compile(r"유형|형식|형태|종류|구분")          # 문항 칸 옆에 있으면 유형을 적는 칸이다
RATE = re.compile(r"정답률|정답비율")          # 답이 아니라 예상 비율이다


def _bare(cell: object) -> str:
    """칸의 글에서 빈칸만 뺀 것. "1~3"의 물결표를 남긴다."""
    text = cell if isinstance(cell, str) else str(cell.get("text", "")) if isinstance(cell, dict) else str(cell)
    return re.sub(r"[*_\s]", "", text)


def words(cell: object) -> str:
    """칸의 글에서 꾸밈과 빈칸을 뺀 것."""
    return _bare(cell).replace("~", "")


def cell_at(row: list, at: int, column: str, number: int) -> object:
    """줄의 칸. 줄이 짧으면 어느 줄에 무엇이 빠졌는지 알린다."""
    if not isinstance(row, list) or len(row) <= at:
        raise ValueError(f"문항정보표 {number}번째 줄에 {column} 칸이 없음. header의 칸 수만큼 적어 주세요. 적을 것이 없으면 \"\"로 둡니다")
    return row[at]


def unread_answer_head(header: object) -> str:
    """정답 칸으로 보이는데 도구가 채우지 못하는 칸 이름."""
    names = [(words(cell), cell) for cell in header or []]
    return next((str(cell.get("text", "") if isinstance(cell, dict) else cell) for name, cell in names
                 if "정답" in name and name not in ANSWER_HEADS and not RATE.search(name)), "")


class Line(NamedTuple):
    """문항정보표의 한 줄."""

    name: str          # 문항 칸의 글
    lead: str          # 번호 앞의 말
    kind: str          # 번호 앞의 말과 옆의 유형 칸
    number: int | None          # 읽지 못하면 None
    part: str          # "1(2)"의 "(2)"
    written: bool
    bare: bool          # 문항 칸에 번호만 있음
    code: object


def number_column(header: list[str]) -> int:
    """문항 번호 칸의 자리. 정답 칸을 찾을 때와 같은 이름을 받는다. 없으면 -1."""
    return next((at for at, name in enumerate(header) if name in NUMBER_HEADS), -1)


def _spread(row: list, header: list[str]) -> list[list]:
    """"1~3" 한 줄을 문항마다의 줄로 편다. 범위 안의 성취기준도 문항마다 맞춰 본다."""
    at = number_column(header)
    found = RANGE.fullmatch(unicodedata.normalize("NFKC", _bare(row[at])).replace("∼", "~")) if isinstance(row, list) and len(row) > at else None
    if not found or not int(found[2]) < int(found[3]) <= int(found[2]) + MOST:
        return [row]
    return [[*row[:at], f"{found[1]}{number}", *row[at + 1:]] for number in range(int(found[2]), int(found[3]) + 1)]


def _line(row: list, header: list[str], order: int, column: str = CODE_HEAD) -> Line | None:
    """번호가 없는 줄(합계)은 None."""
    number, at = number_column(header), header.index(column)
    cell = cell_at(row, number, header[number], order)
    many = re.search(r"\d\s*번?\s*[~∼～,·]\s*\d", str(cell.get("text", "") if isinstance(cell, dict) else cell))          # "1~3"은 한 문항이 아니다
    name = unicodedata.normalize("NFKC", words(cell))
    if not re.search(r"\d", name) or TOTAL.fullmatch(name):
        return None
    found = re.fullmatch(r"(\D*)(\d+)번?([(\[]?\d+[)\]]|-\(?\d+\)?)?", name) if not many else None
    beside = words(row[number + 1]) if number + 1 < min(len(row), len(header)) and KIND_HEAD.search(header[number + 1]) else ""
    beside = beside if KIND.fullmatch(re.sub(r"[·ㆍ‧・/,]", "", beside)) else ""
    lead = found[1] if found else ""
    kind = lead if CHOSEN_WORD.search(lead) else lead + " " + beside
    return Line(name, lead, kind, int(found[2]) if found else None, found[3] or "" if found else "",
                bool(WRITTEN_WORD.search(kind)), not lead, cell_at(row, at, column, order))


def _places(lines: list[Line], written: list[int], count: int) -> list[int | None]:
    """줄마다 가리키는 문항의 자리(0부터). 읽지 못한 줄은 None. 서답형을 따로 센 표, 이어서 센 표, 종류마다 1번부터 센 표를 가른다."""
    bare = [(line.number, line.part) for line in lines if line.bare and line.number]
    whole = len(bare) == len(set(bare))          # 번호만 적은 줄이 겹치지 않으면 끝까지 이어서 센 것이다
    apart = [line for line in lines if line.number and line.written and not (line.bare and whole)]
    # 단답형 1과 서술형 1은 다른 문항이고, 서답형 1(1)과 1(2)는 유형 칸이 달라도 한 문항이다. 유형 칸은 앞의 말이 같은 줄에서 번호가 겹칠 때만 본다
    marks = [(line.lead, line.number, line.part) for line in apart]
    twice = {mark[0] for mark in marks if marks.count(mark) > 1}

    def label(line: Line) -> tuple:
        return line.lead, line.number, line.kind if line.lead in twice else ""
    labels = list(dict.fromkeys(map(label, apart)))
    many = len(labels) > len({line.number for line in apart})
    places: list[int | None] = []
    for line in lines:
        if line.number is None:
            places.append(None)
            continue
        own = line in apart
        order = labels.index(label(line)) if own and many else line.number - 1
        places.append(written[order] if own and 0 <= order < len(written) else order if not own and 0 <= order < count else -1)
    return places


def check_codes(blocks: list[dict], codes: list[str], written: list[int]) -> None:
    """문항정보표의 성취기준이 문항의 base와 같은가. codes는 문항 차례, written은 서답형의 자리다. 번호가 없는 줄(합계)은 보지 않는다."""
    lines: list[Line] = []
    tables = 0
    for block in blocks:
        header = [words(cell) for cell in block.get("header") or []]
        if CODE_HEAD in header and number_column(header) >= 0:
            tables += 1
            lines += [line for order, row in enumerate(block.get("rows") or [], 1) for one in _spread(row, header) if (line := _line(one, header, order))]
    if not tables:
        return
    named = [f"서답형 {written.index(at) + 1}번" if at in written else f"선택형 {at + 1}번" for at in range(len(codes))]
    placed = list(zip(_places(lines, written, len(codes)), lines))
    if none := [line.name for place, line in placed if place == -1]:
        raise ValueError(f"문항정보표에 시험지에 없는 번호가 있음: {', '.join(none)}. 문항 칸을 시험지의 번호로 적어 주세요")
    if crossed := [f"{line.name}({named[place]})" for place, line in placed if place is not None and place in written and CHOSEN_WORD.search(line.kind) and not line.written]:
        raise ValueError(f"문항정보표에 서답형 문항을 선택형으로 적은 줄이 있음: {', '.join(crossed)}. 유형을 시험지와 맞춰 주세요")
    keys = [(place, line.part) for place, line in placed if place is not None]
    if twice := [place for place, part in keys if keys.count((place, part)) > 1]:
        raise ValueError(f"문항정보표에 {named[twice[0]]} 줄이 두 번 나옴. 한 문항은 한 줄로 적어 주세요")
    if wrong := [f"{named[place]}({codes[place]})" for place, line in placed if place is not None and codes[place] not in json.dumps(line.code, ensure_ascii=False)]:
        raise ValueError(f"문항정보표의 성취기준이 문항의 base와 다름: {', '.join(dict.fromkeys(wrong))}")
    seen = {place for place, _ in placed}
    unread = [line.name for place, line in placed if place is None]
    if missing := [name for at, name in enumerate(named) if at not in seen]:
        raise ValueError(f"문항정보표에 {', '.join(missing)} 줄이 없음. 문항마다 한 줄씩 적어 주세요" + (f". 번호를 읽지 못한 줄: {', '.join(unread)}" if unread else ""))


def check_points(blocks: list[dict], points: list[float | None], written: list[int]) -> None:
    """문항정보표의 배점이 시험지의 배점과 같은가. 합계만 같고 문항마다 다르면 채점이 달라진다. 소문항으로 나눈 줄은 더해서 본다."""
    lines: list[tuple[int, Line]] = []          # (표의 줄, 문항). "1~3" 한 줄은 문항마다 편다
    for block in blocks:
        header = [words(cell) for cell in block.get("header") or []]
        column = next((name for name in header if POINT_HEAD.fullmatch(name)), "")
        if column and number_column(header) >= 0:
            start = len(lines)
            lines += [(start + order, line) for order, row in enumerate(block.get("rows") or [], 1)
                      for one in _spread(row, header) if (line := _line(one, header, order, column))]
    told: dict[int, float] = {}
    rows: dict[int, list[tuple[int, float]]] = {}
    for place, (row, line) in zip(_places([line for _, line in lines], written, len(points)), lines):
        value = re.fullmatch(r"(\d+(?:\.\d+)?)점?", words(line.code))
        if place is not None and place >= 0 and value:
            rows.setdefault(row, []).append((place, float(value[1])))
    for found in rows.values():
        real = [points[place] for place, _ in found]
        if len(found) > 1 and None not in real and abs(sum(real) - found[0][1]) < 1e-6:
            continue          # 묶은 줄에 합계를 적은 표
        for place, value in found:
            told[place] = told.get(place, 0) + value
    wrong = [f"{'서답형 ' + str(written.index(place) + 1) if place in written else '선택형 ' + str(place + 1)}번(시험지 {points[place]:g}점, 정보표 {given:g}점)"
             for place, given in sorted(told.items()) if points[place] is not None and abs(points[place] - given) > 1e-6]
    if wrong:
        raise ValueError(f"문항정보표의 배점이 시험지와 다름: {', '.join(wrong)}")

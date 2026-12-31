"""수행평가 세부 계획(채점 기준표) 한글(hwpx) 만들기. 표준 라이브러리만 쓴다.

기본 양식 assets/rubric_form.hwpx(학교 수행평가 세부 계획 양식)의 칸을 그대로 복제해 평가 영역·요소·수준 수에 맞게
행을 늘리고 줄인다. 칸의 테두리·글자 모양·문단 모양·열 너비는 양식 그대로이고 글만 바뀐다.

입력 JSON:
{
  "title": "1. 생활 속 명제 발표하기",                       # 표 위 제목 (번호까지 그대로 씀)
  "standards": ["[10공수2-02-04] 명제와 조건의 뜻을 …", "~", "[10공수2-02-05] …"],
                                                            # 한 줄씩. "~"만 쓴 줄은 가운데 정렬
  "methods": ["구술·발표"],                                  # ■로 칠할 평가 방법. 양식의 7가지
                                                            #  (서술·논술, 구술·발표, 토의·토론, 프로젝트, 실험·실습,
                                                            #  포트폴리오, 기타) 가운데에서. "기타(관찰)"처럼 쓰면 기타 칸에 괄호가 붙음
  "timing": "5월 3주",                                       # 평가 시기. 교사가 말했을 때만. 주면 평가 방법 아래에 행이 생기고 없으면 행이 없음
  "areas": [                                                # 평가 영역(만점은 요소 만점의 합)
    {"name": "생활 속 명제 발표",
     "elements": [                                          # 평가 요소(만점은 수준 점수의 가장 큰 값)
       {"name": "명제 판별", "levels": [["기준 문장", 8], ["기준 문장", 6], ["기준 문장", 4]],
        "feedback": "가장 낮은 단계 학생에게 줄 다음 행동"}  # 선택. 있으면 표 아래 "피드백 계획" 칸에 요소마다 한 줄
     ]}
  ],
  "base": [["수행과정 미참여 또는 미제출 …(기본점수)", "○점 [확인 필요]"],   # 기본점수·예외 행 [글, 점수]. 없으면 행을 뺌
           ["장기 미인정 결시로 수행과정에 참여하지 않음(기본점수의 -1)", "○점 [확인 필요]"]],   # 점수는 교사가 준 학교 규정 값만. 모르면 이렇게 둔다
  "notes": ["수행평가 과정에서 …"],                          # 학생 유의사항 줄. 없으면 양식의 AI 활용 유의사항 4줄
  # 점수를 쓰지 않는 초등은 점수 자리에 단계 이름을 쓴다: "levels": [["기준 문장", "잘함"], …]. 점수·만점 글이 모두 빠진다
  "scale": [30, 29, 28]                                     # 학교가 정한 평가 척도가 있을 때만. 없으면 나올 수 있는 합을 모두 적음
}
"tasks": [위 객체, …] 로 주면 과제마다 제목과 표를 이어 붙인다.

사용법:
    python make_rubric_form.py 입력.json 출력.hwpx
"""

from __future__ import annotations

import json
import math
import re
import sys
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

SCRIPTS = Path(__file__).resolve().parent
for folder in (SCRIPTS, SCRIPTS.parents[2] / "shared" / "scripts"):      # 스킬 묶음 안, 저장소 안
    if (folder / "make_hwpx_save.py").exists():
        sys.path.insert(0, str(folder))
        break
from make_hwpx_check import validate_package  # noqa: E402
from make_hwpx_save import file_error_message, hwpx_check, input_error, save_atomically, write_zip  # noqa: E402
from make_hwpx_text import _clean, real_newlines  # noqa: E402

FORM = SCRIPTS.parent / "assets" / "rubric_form.hwpx"
SECTION = "Contents/section0.xml"
HEADER = "Contents/header.xml"
METHODS = ("서술·논술", "구술·발표", "토의·토론", "프로젝트", "실험·실습", "포트폴리오", "기타")
DEFAULT_NOTES = (
    "수행평가 과정에서 AI, 전자기기, 인터넷 사용은 교사가 허용한 범위 내에서만 활용해야 하며, 그 외의 경우 적발 시 부정행위로 간주함",
    "AI 입력창에 본인이나 타인의 학번, 이름, 학교명 등 개인정보를 입력해서는 안됨",
    "AI 활용 시에는 수행평가 과제 활동지의 서식에 맞게 활용 과정을 표기해야 함",
    "AI 생성물을 출처 표기없이 그대로 제출하거나, 결과물의 내용을 묻는 교사의 질의에 적절한 답변을 하지 못하는 경우, "
    "해당 내용은 채점에서 제외될 수 있음",
)
LINE_PITCH = 1600                  # 10pt 글자 한 줄 높이 어림 (HWPUNIT, 줄 간격 160%)
CELL_PAD = 1020                    # 칸 왼쪽·오른쪽 안쪽 여백 합
MIN_ROW = 1848                     # 양식의 한 줄 행 높이
TABLE_RE = re.compile(r"<hp:tbl .*?</hp:tbl>", re.S)
CELL_RE = re.compile(r"<hp:tc .*?</hp:tc>", re.S)
PARA_RE = re.compile(r"<hp:p .*?</hp:p>", re.S)
BORDER_RE = re.compile(r'borderFillIDRef="(\d+)"')
FILL_RE = re.compile(r'<hh:borderFill id="(\d+)".*?</hh:borderFill>', re.S)
BOTTOM_RE = re.compile(r'<hh:bottomBorder type="\w+" width="[^"]+"')
ADDR_RE = re.compile(r'(<hp:cellAddr colAddr="\d+" rowAddr=")\d+')


class FormError(ValueError):
    """입력이나 양식이 맞지 않음 (한국어 알림)."""


def _xml(text: str) -> str:
    """XML에 넣을 수 없는 제어 문자를 지우고(한글이 파일을 열지 못함) 특수 문자를 바꾼다."""
    return escape(_clean(text))


# ---------------------------------------------------------------- 칸

def _cells(table: str) -> dict[tuple[int, int], str]:
    found = {}
    for tc in CELL_RE.findall(table):
        col, row = re.search(r'<hp:cellAddr colAddr="(\d+)" rowAddr="(\d+)"', tc).groups()
        found[(int(col), int(row))] = tc
    return found


def _para(template: str, inner_xml: str) -> str:
    """template 문단의 문단 모양과 첫 글자 모양으로 새 문단. 줄 배치(linesegarray)는 한글이 다시 잡게 뺀다."""
    opening = re.match(r"<hp:p [^>]*>", template).group(0)
    char = re.search(r'<hp:run charPrIDRef="(\d+)"', template).group(1)
    return f'{opening}<hp:run charPrIDRef="{char}"><hp:t>{inner_xml}</hp:t></hp:run></hp:p>'


def _texts(tc: str, lines: list[str], styles: list[str] | None = None) -> list[str]:
    """줄마다 문단. styles가 있으면 그 문단 모양, 없으면 양식 칸의 같은 순서 문단(모자라면 마지막) 모양."""
    templates = PARA_RE.findall(tc)
    return [_para(styles[i] if styles else templates[min(i, len(templates) - 1)], _xml(line))
            for i, line in enumerate(lines)]


def _cell(tc: str, row: int, height: int, paragraphs: list[str], rowspan: int = 1) -> str:
    body = re.search(r"(<hp:subList [^>]*>).*(</hp:subList>)", tc, re.S)
    tc = tc[:body.start()] + body.group(1) + "".join(paragraphs) + body.group(2) + tc[body.end():]
    tc = ADDR_RE.sub(rf"\g<1>{row}", tc, count=1)
    tc = re.sub(r'(<hp:cellSpan colSpan="\d+" rowSpan=")\d+', rf"\g<1>{rowspan}", tc, count=1)
    return re.sub(r'(<hp:cellSz width="\d+" height=")\d+', rf"\g<1>{height}", tc, count=1)


def _width(tc: str) -> int:
    return int(re.search(r'<hp:cellSz width="(\d+)"', tc).group(1))


def _lines(text: str, width: int) -> int:
    """칸 너비에 글이 몇 줄로 들어갈지 어림 (10pt: 한글 1자 1000, 그 밖 520)."""
    units = sum(1000 if ord(char) > 0x2E7F else 520 for char in text)
    return max(1, math.ceil(units / max(1000, width - CELL_PAD)))


def _row_height(text: str, width: int) -> int:
    return max(MIN_ROW, _lines(text, width) * LINE_PITCH + 400)


# ---------------------------------------------------------------- 입력 검사

def _need_text(value, where: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise FormError(f"{where}: 글이 필요함 (받은 값: {value!r})")
    return value.strip()


def _score(value, where: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
        raise FormError(f"{where}: 점수는 0 이상의 수여야 함 (받은 값: {value!r})")
    return value


def _fmt(value: float) -> str:
    return str(int(value)) if float(value).is_integer() else f"{value:g}"


def _level_mark(value, where: str) -> float | str:
    """수준의 점수(수)나 단계 이름(글)."""
    return _need_text(value, where) if isinstance(value, str) else _score(value, where)


def _check_levels(levels, place: str) -> list[tuple[str, float | str]]:
    if not isinstance(levels, list) or not levels:
        raise FormError(f"{place}: 'levels'([기준 문장, 점수] 목록)가 필요함")
    clean = []
    for index, level in enumerate(levels, 1):
        if not isinstance(level, (list, tuple)) or len(level) != 2:
            raise FormError(f"{place} 수준 {index}: [기준 문장, 점수] 꼴이어야 함")
        clean.append((_need_text(level[0], f"{place} 수준 {index}"), _level_mark(level[1], f"{place} 수준 {index}")))
    return clean


def _check_areas(areas, where: str) -> list[dict]:
    if not isinstance(areas, list) or not areas:
        raise FormError(f"{where}: 'areas'(평가 영역 목록)가 필요함")
    clean = []
    for a_index, area in enumerate(areas, 1):
        spot = f"{where} 영역 {a_index}"
        elements = area.get("elements") if isinstance(area, dict) else None
        if not isinstance(elements, list) or not elements:
            raise FormError(f"{spot}: 'elements'(평가 요소 목록)가 필요함")
        clean.append({"name": _need_text(area.get("name"), f"{spot} 이름"), "elements": [
            {"name": _need_text(element.get("name") if isinstance(element, dict) else None, f"{spot} 요소 {e} 이름"),
             "levels": _check_levels(element.get("levels"), f"{spot} 요소 {e}"),
             "feedback": _check_feedback(element.get("feedback"), f"{spot} 요소 {e} 피드백")}
            for e, element in enumerate(elements, 1)]})
    return clean


def _check_feedback(value, where: str) -> str | None:
    """요소의 피드백(가장 낮은 단계 학생에게 줄 다음 행동). 선택 항목이라 없으면 None."""
    return None if value is None else _need_text(value, where)


def _uses_stages(areas: list[dict], where: str) -> bool:
    """점수 대신 단계 이름을 쓰는 과제인지. 한 과제 안에서 섞으면 오류."""
    kinds = {isinstance(mark, str) for area in areas for element in area["elements"] for _, mark in element["levels"]}
    if len(kinds) > 1:
        raise FormError(f"{where}: 단계 이름과 점수를 섞어 쓸 수 없음. 모든 수준을 단계 이름이나 점수 한 가지로 적어 주세요")
    return kinds == {True}


def _check_task(task, where: str) -> dict:
    if not isinstance(task, dict):
        raise FormError(f"{where}: 과제는 객체여야 함")
    methods = task.get("methods") or []
    if not isinstance(methods, list):
        raise FormError(f"{where}: 'methods'는 목록이어야 함")
    for method in methods:
        if re.sub(r"\(.*\)$", "", str(method)).strip() not in METHODS:
            raise FormError(f"{where}: 평가 방법 '{method}'는 양식에 없음. 쓸 수 있는 것: {', '.join(METHODS)}")
    standards = task.get("standards") or []
    if not isinstance(standards, list) or not all(isinstance(line, str) for line in standards):
        raise FormError(f"{where}: 'standards'는 글 목록이어야 함")
    base = task.get("base") or []
    if not isinstance(base, list) or any(not isinstance(row, (list, tuple)) or len(row) != 2 for row in base):
        raise FormError(f"{where}: 'base'는 [글, 점수] 목록이어야 함")
    notes = task.get("notes")
    if notes is not None and (not isinstance(notes, list) or not all(isinstance(n, str) for n in notes)):
        raise FormError(f"{where}: 'notes'는 글 목록이어야 함")
    timing = task.get("timing")
    if timing is not None and not isinstance(timing, str):
        raise FormError(f"{where}: 'timing'(평가 시기)은 글이어야 함")
    areas = _check_areas(task.get("areas"), where)
    return {"title": _need_text(task.get("title"), f"{where} 제목"), "standards": standards, "methods": methods, "timing": (timing or "").strip(),
            "areas": areas, "stages": _uses_stages(areas, where), "base": [(str(t), str(s)) for t, s in base],
            "notes": list(DEFAULT_NOTES) if notes is None else notes, "scale": task.get("scale")}


ABSENT = re.compile("미참여|미제출|불참|참여하지")
SCALE_SUMS = 400       # 합의 가짓수가 이보다 많으면 칸에 다 적을 수 없다고 알린다 (소수 점수가 뒤섞인 경우)
SCALE_PER_LINE = 4     # 척도 칸이 넘칠 때 한 줄에 적는 점수의 최대 개수


def _sums(task: dict) -> list[float]:
    """요소마다 수준 하나씩 고를 때 나올 수 있는 합 (큰 것부터)."""
    totals = {0}
    for area in task["areas"]:
        for element in area["elements"]:
            totals = {round(total + score, 4) for total in totals for _, score in element["levels"]}
            if len(totals) > SCALE_SUMS:
                raise FormError("나올 수 있는 점수 합이 너무 많아 평가 척도를 셀 수 없음. 수준 점수의 소수를 줄이거나 'scale'로 직접 적어 주세요")
    return sorted(totals, reverse=True)


def _scale(task: dict) -> list[str]:
    """평가 척도. 학교가 정한 'scale'이 있으면 준 대로, 없으면 실제로 나올 수 있는 합을 큰 것부터 빠짐없이 적는다.

    나올 수 없는 점수는 넣지 않고 "30~25" 같은 구간으로 묶지도 않는다 (2026-12-26 사용자 결정)."""
    if task["scale"] is not None:
        if not isinstance(task["scale"], list) or not task["scale"]:
            raise FormError("'scale'은 점수 목록이어야 함")
        return [value if isinstance(value, str) else _fmt(_score(value, "scale")) for value in task["scale"]]
    if task.get("stages"):
        return list(dict.fromkeys(mark for area in task["areas"] for element in area["elements"]
                                  for _, mark in element["levels"]))
    return list(dict.fromkeys(_fmt(value) for value in _sums(task)))


def _impossible(task: dict) -> list[str]:
    """학교가 준 척도 가운데 요소 점수를 더해 나올 수 없는 점수. "9~6" 같은 글은 양 끝 수를 본다."""
    if task["scale"] is None or task["stages"]:
        return []
    possible = {_fmt(value) for value in _sums(task)}
    numbers = [number for value in _scale(task) for number in re.findall(r"[0-9]+(?:\.[0-9]+)?", value)]
    return [number for number in dict.fromkeys(_fmt(float(number)) for number in numbers) if number not in possible]


def _left_out(task: dict) -> list[str]:
    """나올 수 있는데 학교가 준 척도에 없는 점수. 척도에 구간("9~6")이 있으면 보지 않는다."""
    if task["scale"] is None or task["stages"] or any(not re.fullmatch(r"\s*[0-9.]+\s*점?\s*", value) for value in _scale(task)):
        return []
    given = {_fmt(float(re.search(r"[0-9]+(?:\.[0-9]+)?", value)[0])) for value in _scale(task)}
    return [score for score in map(_fmt, _sums(task)) if score not in given]


def _too_high_base(task: dict) -> list[str]:
    """가장 낮은 합보다 높은 미참여·미제출 점수. 참여한 학생보다 높은 점수를 받게 된다."""
    low = sum(min(score for _, score in element["levels"]) for area in task["areas"] for element in area["elements"])
    found = [(text, re.match(r"\s*([0-9]+(?:\.[0-9]+)?)", score)) for text, score in task["base"] if ABSENT.search(text)]
    return [f"{number[1]}점(가장 낮은 합 {_fmt(low)}점)" for _, number in found if number and float(number[1]) > low]


def _scale_lines(task: dict, width: int, height: int) -> list[str]:
    """척도 칸의 줄. 한 줄에 하나씩 적고, 칸 높이를 넘치면 칸 너비에 들어가는 만큼 한 줄에 여러 점수를 적는다."""
    lines = values = _scale(task)
    if task["stages"]:
        return lines
    room = max(1, (height - 400) // LINE_PITCH)
    for count in range(2, SCALE_PER_LINE + 1):
        packed = [", ".join(values[i:i + count]) for i in range(0, len(values), count)]
        if len(lines) <= room or any(_lines(line, width) > 1 for line in packed):
            break
        lines = packed
    return lines


def _top(task: dict) -> float:
    """만점: 요소마다 가장 높은 점수의 합."""
    return sum(max(score for _, score in element["levels"]) for area in task["areas"] for element in area["elements"])


def _notices(tasks: list[dict]) -> list[str]:
    """만든 뒤 교사에게 확인받을 점: 만점, 나올 수 없는 척도 점수."""
    lines = []
    for task in tasks:
        if task["stages"]:
            continue
        lines.append(f"'{task['title']}' 만점: {_fmt(_top(task))}점. 선생님이 만점을 말하지 않았으면 이 만점이 맞는지 답변에서 묻는다")
        if high := _too_high_base(task):
            lines.append(f"'{task['title']}' 미참여·미제출 점수가 참여한 학생의 가장 낮은 합보다 높음: {', '.join(high)}. 어느 값이 맞는지 답변에서 묻는다")
        try:
            wrong, left = _impossible(task), _left_out(task)
        except FormError:          # 학교가 척도를 주었으면 합을 다 세지 못해도 파일은 만든다
            lines.append(f"'{task['title']}' 나올 수 있는 합이 너무 많아, 주신 평가 척도에 나올 수 없는 점수가 있는지 확인하지 못함. 답변에서 알린다")
            continue
        if left:
            lines.append(f"'{task['title']}' 나올 수 있는데 평가 척도에 없는 점수가 있음: {', '.join(left)}. 학교가 정한 척도면 그대로 두고 답변에서 알린다")
        if wrong:
            lines.append(f"'{task['title']}' 평가 척도에 요소 점수를 더해 나올 수 없는 점수가 있음: {', '.join(wrong)}. "
                         "학교가 정한 척도면 그대로 두고 답변에서 알리고, 아니면 'scale'을 빼고 다시 만든다")
    return lines


# ---------------------------------------------------------------- 표

def _methods_line(methods: list[str]) -> str:
    chosen = {re.sub(r"\(.*\)$", "", m).strip(): m for m in methods}
    return "  ".join(("■" if name in chosen else "□") + chosen.get(name, name) for name in METHODS)


def _head_rows(get, task: dict) -> tuple[list[str], list[int]]:
    """성취기준, 평가 방법, (주었으면) 평가 시기 행과 머리행의 높이."""
    std_tc = get((2, 0))
    templates = PARA_RE.findall(std_tc)
    lines = task["standards"] or ["[확인 필요]"]
    styles = [templates[1] if line.strip() in ("~", "∼") and len(templates) > 1 else templates[0] for line in lines]
    std_h = max(MIN_ROW, sum(_lines(line, _width(std_tc)) for line in lines) * LINE_PITCH + 400)
    rows = [_cell(get((0, 0)), 0, std_h, _texts(get((0, 0)), ["성취기준"])) + _cell(std_tc, 0, std_h, _texts(std_tc, lines, styles)),
            _cell(get((0, 1)), 1, MIN_ROW, _texts(get((0, 1)), ["평가 방법"]))
            + _cell(get((2, 1)), 1, MIN_ROW, _texts(get((2, 1)), [_methods_line(task["methods"])]))]
    heights = [std_h, MIN_ROW]
    if task["timing"]:
        heights.append(_row_height(task["timing"], _width(get((2, 1)))))
        rows.append(_cell(get((0, 1)), 2, heights[2], _texts(get((0, 1)), ["평가 시기"]))
                    + _cell(get((2, 1)), 2, heights[2], _texts(get((2, 1)), [task["timing"]])))
    header_h = int(re.search(r'height="(\d+)"', re.search(r"<hp:cellSz [^>]*>", get((2, 2))).group(0)).group(1))
    return rows, [*heights, header_h]


def _points(elements: list[dict], stages: bool, width: int) -> list[str]:
    """이름 아래 줄의 만점 "(9점)". 단계 이름만 쓰면 없다. "(100점)"처럼 칸보다 길어 "점)"만 넘어가면 괄호를 뺀다."""
    if stages:
        return []
    points = f"{_fmt(sum(max(score for _, score in e['levels']) for e in elements))}점"
    return [points if _lines(f"({points})", width) > 1 else f"({points})"]


def _bordered(tc: str, other: str) -> str:
    """tc 칸의 테두리만 other 칸의 것으로."""
    return tc.replace(BORDER_RE.search(tc).group(0), BORDER_RE.search(other).group(0), 1)


def _body_rows(get, task: dict, start: int) -> tuple[list[str], list[int]]:
    """평가 영역·요소·수준 행. 첫 행은 양식 3행(위 굵은 선), 요소 첫 행은 7행, 나머지는 4행 칸을 본뜬다.
    양식에는 영역이 하나라 영역 칸(0, 3)의 위쪽이 머리행과 맞닿는 두 줄이다. 둘째 영역부터는 같은 열에서 위쪽이 한 줄인
    기본점수 칸(0, 19)의 테두리를 쓴다."""
    plan = []
    for a_index, area in enumerate(task["areas"]):
        for e_index, element in enumerate(area["elements"]):
            for l_index, (text, score) in enumerate(element["levels"]):
                kind = 3 if not plan else (7 if l_index == 0 else 4)
                plan.append((area, a_index, element, e_index, l_index, text, score, kind))
    stages = task["stages"]
    marks = [mark if stages else _fmt(mark) for *_, mark, _ in plan]
    heights = [max(_row_height(text, _width(get((2, kind)))), _row_height(shown, _width(get((3, kind)))))
               for (*_, text, _, kind), shown in zip(plan, marks)]
    scale_width = _width(get((4, 3)))
    scale = _scale_lines(task, scale_width, sum(heights))
    lacking = len(scale) * LINE_PITCH + 400 - sum(heights)
    if lacking > 0 and not stages:          # 그래도 넘치면 모든 행을 고르게 늘린다 (한글은 마지막 행만 늘린다)
        heights = [height + math.ceil(lacking / len(heights)) for height in heights]
    later_area = _bordered(get((0, 3)), get((0, 19)))
    rows = []
    for position, (area, a_index, element, e_index, l_index, text, _, kind) in enumerate(plan):
        row_no = start + position
        cells = ""
        if e_index == 0 and l_index == 0:
            span = sum(len(e["levels"]) for e in area["elements"])
            source = get((0, 3)) if position == 0 else later_area
            cells += _cell(source, row_no, sum(heights[position:position + span]),
                           _texts(source, [area["name"], *_points(area["elements"], stages, _width(source))]), span)
        if l_index == 0:
            span = len(element["levels"])
            source = get((1, 3)) if kind == 3 else get((1, 7))
            cells += _cell(source, row_no, sum(heights[position:position + span]),
                           _texts(source, [element["name"], *_points([element], stages, _width(source))]), span)
        cells += _cell(get((2, kind)), row_no, heights[position], _texts(get((2, kind)), [text]))
        cells += _cell(get((3, kind)), row_no, heights[position], _texts(get((3, kind)), [marks[position]]))
        if position == 0:
            cells += _cell(get((4, 3)), row_no, sum(heights), _texts(get((4, 3)), scale), len(plan))
        rows.append(cells)
    return rows, heights


def _list_block(get, heading: str, lines: list[str], row_no: int) -> tuple[list[str], list[int]]:
    """양식의 "학생 유의사항" 머리 칸(21행)과 목록 칸(22행)을 본뜬 두 행: 머리 글, ‣ 줄 목록."""
    list_tc = get((0, 22))
    template = PARA_RE.findall(list_tc)[0]
    height = sum(_lines("‣ " + line, _width(list_tc)) for line in lines) * LINE_PITCH + 600
    return ([_cell(get((0, 21)), row_no, 1282, _texts(get((0, 21)), [heading])),
             _cell(list_tc, row_no + 1, height, [_para(template, "‣<hp:fwSpace/>" + _xml(line)) for line in lines])],
            [1282, height])


def _tail_rows(get, task: dict, start: int) -> tuple[list[str], list[int]]:
    """기본점수·예외 행, 피드백 계획(요소에 feedback이 있을 때만), 학생 유의사항."""
    rows, heights, row_no = [], [], start
    for index, (text, score) in enumerate(task["base"]):
        source = 19 if index == 0 else 20
        height = _row_height(text, _width(get((0, source))))
        rows.append(_cell(get((0, source)), row_no, height, _texts(get((0, source)), [text]))
                    + _cell(get((4, source)), row_no, height, _texts(get((4, source)), [score])))
        heights.append(height)
        row_no += 1
    feedback = [f"{element['name']}: {element['feedback']}"
                for area in task["areas"] for element in area["elements"] if element["feedback"]]
    for heading, lines in (("피드백 계획", feedback), ("학생 유의사항", task["notes"])):
        if lines:
            block, block_h = _list_block(get, heading, lines, row_no)
            rows += block
            heights += block_h
            row_no += 2
    return rows, heights


def _table(base_table: str, task: dict, table_id: int) -> str:
    get = _cells(base_table).__getitem__
    head, head_h = _head_rows(get, task)
    header = re.findall(r"<hp:tr>(.*?)</hp:tr>", base_table, re.S)[2]
    if task["stages"]:
        header = header.replace("채점 기준 및 배점", "채점 기준")
    body, body_h = _body_rows(get, task, len(head_h))
    tail, tail_h = _tail_rows(get, task, len(head_h) + len(body))
    rows = [*head, ADDR_RE.sub(rf"\g<1>{len(head)}", header), *body, *tail]
    heights = head_h + body_h + tail_h
    opening = re.match(r"<hp:tbl [^>]*>", base_table).group(0)
    opening = re.sub(r'rowCnt="\d+"', f'rowCnt="{len(rows)}"', opening)
    opening = re.sub(r'<hp:tbl id="\d+"', f'<hp:tbl id="{table_id}"', opening)
    sizes = re.search(r"<hp:sz [^>]*/>.*?<hp:inMargin [^>]*/>", base_table, re.S).group(0)
    sizes = re.sub(r'(<hp:sz width="\d+" widthRelTo="\w+" height=")\d+', rf"\g<1>{sum(heights)}", sizes, count=1)
    return opening + sizes + "".join(f"<hp:tr>{row}</hp:tr>" for row in rows) + "</hp:tbl>"


# ---------------------------------------------------------------- 문서

def _section(section: str, tasks: list[dict]) -> str:
    base_table = TABLE_RE.search(section).group(0)
    table_at = section.index("<hp:tbl ")
    title_match = None
    for found in re.finditer(r"<hp:t>([^<]+)</hp:t>", section[:table_at]):
        title_match = found
    if title_match is None:
        raise FormError("양식의 제목 문단을 찾지 못함")
    title_start = section.rfind("<hp:p ", 0, title_match.start())
    holder_start = section.rfind("<hp:p ", 0, table_at)
    holder_end = section.index("</hp:p>", section.index("</hp:tbl>")) + len("</hp:p>")
    title_para, holder = section[title_start:holder_start], section[holder_start:holder_end]
    strip = lambda xml: re.sub(r"<hp:linesegarray>.*?</hp:linesegarray>", "", xml, flags=re.S)   # noqa: E731
    pieces = []
    for index, task in enumerate(tasks):
        title = title_para.replace(title_match.group(0), f"<hp:t>{_xml(task['title'])}</hp:t>", 1)
        if index:          # 둘째 과제부터: 구역 정의를 빼고, 앞 표와 한 줄 띄운다
            title = re.sub(r'<hp:run charPrIDRef="\d+"><hp:secPr.*?</hp:ctrl></hp:run>', "", title, flags=re.S)
            pieces.append(re.sub(r"<hp:t>[^<]*</hp:t>", "<hp:t/>", strip(title), count=1))
        pieces.append(strip(title) + strip(holder.replace(base_table, _table(base_table, task, 1238186782 + index))))
    return section[:title_start] + "".join(pieces) + section[holder_end:]


def _close_tables(section: str, header: str) -> tuple[str, str]:
    """표마다 맨 아래 선을 바깥 선(0.4 mm)으로. 유의사항 행이 없으면 기본점수나 채점 기준 행이 마지막이라 아래만 가늘다.
    양식에 그런 테두리가 없으면 머리 정보에 하나 더한다."""
    fills = {found.group(1): found.group(0) for found in FILL_RE.finditer(header)}
    added: dict[str, str] = {}

    def closed(fill_id: str) -> str:
        fill = BOTTOM_RE.sub('<hh:bottomBorder type="SOLID" width="0.4 mm"', fills[fill_id], count=1)
        if fill == fills[fill_id]:
            return fill_id
        if fill_id not in added:
            new_id = str(max(map(int, fills)) + len(added) + 1)
            added[fill_id] = new_id
            extra.append(fill.replace(f'id="{fill_id}"', f'id="{new_id}"', 1))
        return added[fill_id]

    def close(table: re.Match) -> str:
        rows = int(re.search(r'rowCnt="(\d+)"', table.group(0)).group(1))
        return CELL_RE.sub(lambda tc: _closed_cell(tc.group(0), rows, closed), table.group(0))

    extra: list[str] = []
    section = TABLE_RE.sub(close, section)
    if extra:
        count = len(fills) + len(extra)
        header = re.sub(r'(<hh:borderFills itemCnt=")\d+', rf"\g<1>{count}", header, count=1)
        header = header.replace("</hh:borderFills>", "".join(extra) + "</hh:borderFills>", 1)
    return section, header


def _closed_cell(tc: str, rows: int, closed) -> str:
    row = int(re.search(r'rowAddr="(\d+)"', tc).group(1)) + int(re.search(r'rowSpan="(\d+)"', tc).group(1))
    if row != rows:
        return tc
    return BORDER_RE.sub(lambda found: f'borderFillIDRef="{closed(found.group(1))}"', tc, count=1)


def _tasks(spec) -> list[dict]:
    raw = spec.get("tasks") if isinstance(spec, dict) and "tasks" in spec else [spec]
    if not isinstance(raw, list) or not raw:
        raise FormError("'tasks'는 과제 목록이어야 함")
    return [_check_task(task, f"과제 {index}") for index, task in enumerate(raw, 1)]


def build(spec: dict, out_path: Path, form: Path = FORM) -> list[str]:
    """파일을 만들고, 교사에게 확인받을 점을 돌려준다."""
    tasks = _tasks(spec)
    out_path = Path(out_path)
    if out_path.exists():
        raise FormError(f"이미 있는 파일이라 덮어쓰지 않음: {out_path.name}. 다른 이름을 적어 주세요")
    if not out_path.parent.is_dir():
        raise FormError(f"결과를 저장할 폴더가 없음: {out_path.parent}")
    with zipfile.ZipFile(form) as source:
        infos = source.infolist()
        entries = {info.filename: source.read(info.filename) for info in infos}
    section, header = _close_tables(_section(entries[SECTION].decode("utf-8"), tasks), entries[HEADER].decode("utf-8"))
    entries[SECTION], entries[HEADER] = section.encode("utf-8"), header.encode("utf-8")
    if "Preview/PrvText.txt" in entries:
        entries["Preview/PrvText.txt"] = "\r\n".join(_clean(task["title"]) for task in tasks).encode("utf-8")
    # 같은 폴더의 임시 파일에 쓰고 hwpx 검사를 통과해야 결과 파일로 옮긴다 (깨진 파일이 남지 않게)
    save_atomically(out_path, lambda path: write_zip(path, infos, entries),
                    hwpx_check(FormError, "만든 hwpx 검사 실패:", (), validate_package))
    return _notices(tasks)


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    for stream in (sys.stdout, sys.stderr):      # 윈도 기본 출력(cp949)이면 도구가 한글 알림을 읽지 못한다
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    if len(args) != 2:
        print("사용법: python make_rubric_form.py 입력.json 출력.hwpx")
        return 2
    try:
        notices = build(real_newlines(json.loads(Path(args[0]).read_text(encoding="utf-8-sig"))), Path(args[1]))
    except (FormError, ValueError) as error:      # JSON·글자 인코딩 오류도 ValueError
        print(input_error(error))
        return 1
    except OSError as error:
        print(f"만들지 못함: {file_error_message(error)}")
        return 1
    print(f"완료: {args[1]}. 한글에서 열어 쪽이 넘어가는 자리를 확인해 주세요")
    for notice in notices:
        print(f"확인: {notice}")
    # 만들었다는 말로 답을 열어 책임 안내가 맨 위에 오지 않았다 (2026-12-16 전체 평가 4회차)
    print("최종 답변의 첫 줄은 책임 안내(> AI가 만드는 것은 초안입니다.)이고, 만들고 검사한 일은 '만든 파일' 항목에 쓴다")
    return 0


if __name__ == "__main__":
    sys.exit(main())

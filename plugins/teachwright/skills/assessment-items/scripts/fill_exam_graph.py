"""fill_exam.py의 그래프 자료(graph): 막대, 꺾은선, 산점도. 표준 라이브러리만 쓴다.

한글 도형(선, 네모, 원, 글상자)을 하나로 묶어 그린다. 그림 파일도 글꼴 파일도 필요 없고, 교사가 한글에서 고칠 수 있다.
원안지와 학생용에만 들어간다.

    "graph": {"kind": "막대",
              "x": {"name": "학급", "items": ["1반", "2반", "3반"]},
              "y": {"name": "읽은 책 수", "unit": "권", "min": 0, "max": 40, "step": 10},
              "series": [{"name": "1학기", "values": [24, 30, 15]}, {"name": "2학기", "values": [32, 18, 36]}],
              "width_mm": 84, "caption": "<그림> 학급별 읽은 책 수"}
    "graph": {"kind": "산점도", "x": {"name": "운동 시간", "unit": "분"}, "y": {"name": "수면 시간", "unit": "시간"},
              "series": [{"name": "1학년", "points": [[5, 5.2], [20, 6.6]]}]}

- 막대와 꺾은선은 x의 items(항목 이름)와 series의 values(항목마다 수 하나)로 적는다. 산점도는 points([가로값, 세로값])로 적는다.
  가로 간격이 고르지 않은 꺾은선도 points로 적는다.
- 수를 적는 축에는 unit(단위)이 꼭 있어야 한다. 단위가 없는 값이면 ""로 적는다.
- min, max, step(눈금 간격)은 셋을 함께 적거나 모두 지운다. 지우면 도구가 정한다. 막대의 세로축에는 0이 들어가야 한다.
- 계열은 넷까지다. 막대는 빗금·회색·흰색·가로줄, 선과 점은 ●○■□와 실선·점선으로 갈라 흑백으로 인쇄해도 구별된다.
- 값이 빠졌거나, 축을 벗어나거나, 개수가 다르거나, 글이 들어갈 자리가 없으면 까닭을 알리고 만들지 않는다.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from fill_exam_media import MM
from fill_exam_parse import _text_width
from fill_hwpx import FillError
from make_hwpx_save import unknown_keys
from make_hwpx_text import _clean, _xml_text

BARS, LINES, DOTS = "막대", "꺾은선", "산점도"
KINDS = (BARS, LINES, DOTS)
GRAPH_KEYS = {"kind", "x", "y", "series", "width_mm", "caption"}
ITEM_AXIS_KEYS = {"name", "unit", "items"}
NUMBER_AXIS_KEYS = {"name", "unit", "min", "max", "step"}
RANGE_KEYS = ("min", "max", "step")
SERIES_KEYS = {"name", "values", "points"}
MAX_SERIES = 4
MAX_STEPS = 10                          # 눈금 칸 수 상한
MAX_VALUE, MAX_DIGITS = 10 ** 12, 12    # 이보다 크거나 자릿수가 많은 수는 눈금에 적을 수 없고 계산도 어긋난다
AUTO_STEPS = 5                          # 도구가 눈금을 정할 때 바라는 칸 수
FROM_ZERO = Decimal("0.7")              # 가장 작은 값이 가장 큰 값의 70%를 넘으면 0부터 그리지 않는다 (막대는 늘 0부터)
MIN_WIDTH_MM, MAX_WIDTH_MM = 40, 180

HOLDER = "묶음 그림이 놓일 빈자리"      # 자리를 잡는 투명 네모에 적는 설명
HOLDER_WIDTH = round(MM)
EM = 800                                # 그래프 글자 8pt
SLACK = 1.15                            # 글 폭 어림의 여유. 글상자보다 긴 글은 한글에서 잘린다
MIN_TEXT = round(5.1 * MM)               # 이보다 좁은 글상자는 한글이 글을 옆으로 밀어 자른다 (한글 2024 실측 약 5mm)
LINE = round(EM * 1.3)                  # 글 한 줄의 높이
GAP = round(1 * MM)
DEFAULT_WIDTH = round(84 * MM)
PLOT_HEIGHT = round(38 * MM)
MIN_PLOT = round(25 * MM)               # 그림판이 이보다 좁으면 읽을 수 없다
MIN_BAR = round(1.5 * MM)
SLOT_SHARE = 0.72                       # 항목 한 칸에서 막대들이 차지하는 몫
LABEL_LINES = 3                         # 항목 이름이 나뉠 수 있는 줄 수
LONG_WORD = 6                           # 이 글자 수부터는 낱말 가운데서도 줄을 바꾼다
SIDE_LEGEND = 0.3                       # 범례가 너비의 이 몫을 넘으면 아래로 내린다
KEY_WIDTH = round(6 * MM)               # 범례 기호 자리
DOT = round(1.8 * MM)
AXIS_LINE, GRID_LINE, DATA_LINE, THIN_LINE = (round(mm * MM) for mm in (0.3, 0.1, 0.35, 0.2))
BLACK, WHITE, GRAY, GRID_COLOR = "#000000", "#FFFFFF", "#808080", "#888888"
BAR_LOOKS = ((WHITE, "BACK_SLASH"), (GRAY, ""), (WHITE, ""), (WHITE, "HORIZONTAL"))              # (바탕, 무늬)
DOT_LOOKS = (("ellipse", BLACK, "SOLID"), ("ellipse", WHITE, "DASH"), ("rect", BLACK, "DASH_DOT"), ("rect", WHITE, "SOLID"))     # (모양, 속, 선)
CYCLES = {"월": 12, "시": 24}           # 12월 다음은 1월, 23시 다음은 0시
MAX_TOLD = 5                            # 알림에 적는 겹친 자리 수
CHAR_LIST = re.compile(r'(<hh:charProperties\b[^>]*?\bitemCnt=")(\d+)')


@dataclass(frozen=True)
class Mark:
    """그림의 한 조각. kind는 line, rect, ellipse. frame은 (왼쪽, 위, 너비, 높이), 단위는 HWPUNIT."""
    kind: str
    frame: tuple[int, int, int, int]
    role: str                           # 축, 눈금, 자료, 범례, 틀
    line: int = 0                       # 선 굵기 (0이면 선 없음)
    color: str = BLACK
    style: str = "SOLID"
    fill: str = ""
    hatch: str = ""
    text: str = ""
    align: str = "CENTER"
    rising: bool = False                # 오른쪽 위로 올라가는 선인가

    @property
    def look(self) -> tuple[str, str, str]:
        return self.kind, self.fill, self.hatch


@dataclass(frozen=True)
class Drawing:
    width: int
    height: int
    marks: tuple[Mark, ...]


@dataclass(frozen=True)
class Scale:
    low: Decimal
    high: Decimal
    step: Decimal

    @property
    def ticks(self) -> list[Decimal]:
        return [self.low + self.step * at for at in range(int((self.high - self.low) / self.step) + 1)]

    def share(self, value: object) -> float:
        """축에서 값이 놓이는 자리 (0은 시작, 1은 끝)."""
        return float((_decimal(value) - self.low) / (self.high - self.low))


# ---------------------------------------------------------------- 지시 검사

def _decimal(value: object) -> Decimal:
    return Decimal(str(value))


def _shown(value: object) -> str:
    if _decimal(value) == 0:
        return "0"
    text = format(_decimal(value), "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


def _is_numeric(value: object) -> bool:
    """수인가 (크기는 보지 않는다). NaN은 저 자신과도 같지 않다."""
    return isinstance(value, (int, float)) and not isinstance(value, bool) and value == value


def _is_number(value: object) -> bool:
    return _is_numeric(value) and abs(value) <= MAX_VALUE


def _word(value: object, where: str, label: str, needed: bool = True) -> str:
    """한 줄짜리 이름. 수로 적은 이름(2024)도 받는다."""
    readable = isinstance(value, str) or _is_number(value)
    text = str(value).strip() if readable else ""
    if not text and needed:
        raise FillError(f"{where}: graph의 {label}에 이름을 적어 주세요")
    if not readable and value is not None:
        raise FillError(f'{where}: graph의 {label}에는 글을 적어 주세요. 적을 것이 없으면 ""로 둡니다')
    if "\n" in text or "{{" in text:
        raise FillError(f"{where}: graph의 {label}에는 줄바꿈과 {{{{ }}}} 수식을 쓸 수 없습니다. 한 줄 글로 적어 주세요 ({text!r})")
    if "**" in text or "__" in text:
        raise FillError(f"{where}: graph의 {label}에는 ** 와 __ 꾸밈을 쓸 수 없습니다. 기호를 빼고 적어 주세요 ({text!r})")
    if _clean(text) != text:
        raise FillError(f"{where}: graph의 {label}에 쓸 수 없는 글자(제어 문자나 깨진 글자)가 있습니다. 그 글자를 지우고 다시 적어 주세요 ({text!a})")
    return text


def _number(value: object, where: str, place: str) -> None:
    if value is None:
        raise FillError(f"{where}: graph의 {place} 값이 빠졌습니다. 값을 모르면 그 항목을 모든 계열에서 함께 빼 주세요")
    if _is_numeric(value) and not _is_number(value):
        raise FillError(f"{where}: graph의 {place} 값이 너무 큽니다. 단위를 키워(예: 원 → 억 원) 숫자를 줄여 주세요")
    if not _is_number(value):
        raise FillError(f"{where}: graph의 {place} 값은 따옴표 없는 수여야 합니다 (받은 값: {value!r})")
    _, digits, exponent = _decimal(value).normalize().as_tuple()
    if len(digits) > MAX_DIGITS or exponent < -MAX_DIGITS:
        raise FillError(f"{where}: graph의 {place} 값 {value}은 자릿수가 너무 많습니다. 반올림해 {MAX_DIGITS}자리 안으로 적어 주세요")


def check_graph(value: object, where: str) -> None:
    """graph의 꼴과 값을 본다. 글이 들어갈 자리가 있는지는 그릴 때 draw가 본다."""
    if not isinstance(value, dict):
        raise FillError(f'{where}: graph는 {{"kind", "x", "y", "series"}} 꼴이어야 함. 쓰는 법은 fill_exam_graph.py 상단 설명')
    if extra := set(value) - GRAPH_KEYS:
        raise FillError(unknown_keys(f"{where}: graph의 ", extra, GRAPH_KEYS))
    if value.get("kind") not in KINDS:
        raise FillError(f"{where}: graph의 kind는 {', '.join(KINDS)} 가운데 하나여야 함")
    width = value.get("width_mm")
    if width is not None and not (_is_number(width) and MIN_WIDTH_MM <= width <= MAX_WIDTH_MM):
        raise FillError(f"{where}: graph의 width_mm는 {MIN_WIDTH_MM}~{MAX_WIDTH_MM} 사이의 수여야 함")
    if "caption" in value and not (isinstance(value["caption"], str) and value["caption"].strip()):
        raise FillError(f"{where}: graph의 caption은 글이어야 함")
    for axis in ("x", "y"):
        if not isinstance(value.get(axis), dict):
            raise FillError(f'{where}: graph의 {axis}에 축을 {{"name": "이름", "unit": "단위"}} 꼴로 적어 주세요')
    by_points = _check_series(value, where)
    if by_points:
        _check_number_axis(value["x"], where, "x")
    else:
        _check_items(value, where)
    _check_number_axis(value["y"], where, "y")
    _check_values(value, where)


def _by_points(graph: dict) -> bool:
    return any("points" in one for one in graph["series"])


def _check_series(graph: dict, where: str) -> bool:
    """계열의 꼴과 이름. points로 적은 그래프면 참."""
    series = graph.get("series")
    if not isinstance(series, list) or not series or not all(isinstance(one, dict) for one in series):
        raise FillError(f'{where}: graph의 series는 [{{"name": "이름", "values": [수, …]}}] 꼴의 목록이어야 함')
    if len(series) > MAX_SERIES:
        raise FillError(f"{where}: graph의 계열(series)은 {MAX_SERIES}개까지입니다. 더 많으면 흑백 인쇄에서 구별되지 않습니다. 그래프를 나누거나 table로 넣어 주세요")
    by_points = graph["kind"] == DOTS or _by_points(graph)
    wanted = "points" if by_points and graph["kind"] != BARS else "values"
    for one in series:
        if extra := set(one) - SERIES_KEYS:
            raise FillError(unknown_keys(f"{where}: graph의 series의 ", extra, SERIES_KEYS))
        data = one.get(wanted)
        if set(one) & {"values", "points"} != {wanted} or not isinstance(data, list) or not data:
            shape = "[[가로값, 세로값], …]" if wanted == "points" else "[수, …]"
            raise FillError(f'{where}: 이 그래프({graph["kind"]})의 series는 모두 "{wanted}": {shape}로 적어 주세요')
    names = [_word(one.get("name"), where, "series의 name", needed=len(series) > 1) for one in series]
    if twice := next((name for name in names if names.count(name) > 1), None):
        raise FillError(f'{where}: graph의 series에 이름이 같은 계열이 있음: "{twice}"')
    return wanted == "points"


def _check_items(graph: dict, where: str) -> None:
    axis = graph["x"]
    if extra := set(axis) - ITEM_AXIS_KEYS:
        raise FillError(unknown_keys(f"{where}: graph의 x의 ", extra, ITEM_AXIS_KEYS))
    _word(axis.get("name"), where, "x의 name")
    _word(axis.get("unit"), where, "x의 unit", needed=False)
    if not isinstance(axis.get("items"), list) or not axis["items"]:
        raise FillError(f'{where}: graph의 x의 items에 항목 이름을 목록으로 적어 주세요 (예: ["1반", "2반"])')
    items = [_word(one, where, "x의 items") for one in axis["items"]]
    if twice := next((name for name in items if items.count(name) > 1), None):
        raise FillError(f'{where}: graph의 x의 items에 "{twice}"가 두 번 있음')
    if graph["kind"] == LINES:
        _check_even(items, where)


def _gaps(numbers: list, cycle: int = 0) -> set:
    """이웃한 수의 차이들. cycle이 있으면 한 바퀴 돈 것(12월 → 1월)도 이어진 것으로 본다."""
    return {((b - a) % cycle + cycle) % cycle if cycle else b - a for a, b in zip(numbers, numbers[1:])}


def _check_even(items: list[str], where: str) -> None:
    """꺾은선의 항목이 수인데 간격이 다르면 기울기가 사실과 달라진다. "1,000"과 "제2회"도 수로 읽는다."""
    if len(items) < 2:
        raise FillError(f"{where}: 꺾은선에는 항목이 둘 이상 있어야 함")
    plain = [re.sub(r"(?<=\d),(?=\d{3})", "", text).replace("\u2212", "-") for text in items]
    found = [re.fullmatch(r"(\D*?)(-?\d+(?:\.\d+)?)\s*(\D*)", text) for text in plain]
    if not all(found) or len({(one[1], one[3]) for one in found}) > 1:
        return
    if len(_gaps([Decimal(one[2]) for one in found], CYCLES.get(found[0][3], 0))) > 1:
        raise FillError(f'{where}: 꺾은선의 가로 항목({", ".join(items)})이 간격이 고르지 않은 수입니다. 같은 간격으로 그리면 기울기가 사실과 달라집니다. '
                        'x에서 items를 빼고 series를 "points": [[가로값, 세로값], …]로 적어 주세요')


def _uneven_dates(graph: dict, where: str) -> list[str]:
    """꺾은선의 항목이 "3월 1일" 꼴의 날짜인데 간격이 고르지 않으면 알린다. 달마다 같은 날이면 고른 것으로 본다."""
    if graph["kind"] != LINES or _by_points(graph):
        return []
    found = [re.fullmatch(r"(\d{1,2})월\s*(\d{1,2})일", str(one).strip()) for one in graph["x"]["items"]]
    try:
        days = [date(2001, int(one[1]), int(one[2])) for one in found if one]
    except ValueError:                                                          # 2월 30일처럼 없는 날짜
        return []
    if len(days) < len(found) or len(_gaps([one.toordinal() for one in days], 365)) == 1:
        return []
    if len({one.day for one in days}) == 1 and len(_gaps([one.month for one in days], 12)) == 1:
        return []
    return [f"{where}: 꺾은선의 가로 항목인 날짜의 간격이 고르지 않은데 같은 간격으로 그렸습니다. 기울기를 견주는 문항이면 x를 지난 날수로 바꾸고 series를 points로 적어 주세요"]


def _check_number_axis(axis: dict, where: str, name: str) -> None:
    if extra := set(axis) - NUMBER_AXIS_KEYS:
        raise FillError(unknown_keys(f"{where}: graph의 {name}의 ", extra, NUMBER_AXIS_KEYS))
    _word(axis.get("name"), where, f"{name}의 name")
    if "unit" not in axis:
        raise FillError(f'{where}: graph의 {name}에 단위 unit을 적어 주세요. 단위가 없는 값이면 "unit": ""로 적습니다')
    _word(axis["unit"], where, f"{name}의 unit", needed=False)
    given = [key for key in RANGE_KEYS if key in axis]
    if not given:
        return
    if len(given) < len(RANGE_KEYS) or not all(_is_numeric(axis[key]) for key in RANGE_KEYS):
        raise FillError(f"{where}: graph의 {name}에는 min, max, step을 셋 다 수로 적거나 모두 지워 주세요. 지우면 도구가 눈금을 정합니다")
    for key in RANGE_KEYS:
        _number(axis[key], where, f"{name}의 {key}")
    low, high, step = (_decimal(axis[key]) for key in RANGE_KEYS)
    if high <= low:
        raise FillError(f"{where}: graph의 {name}의 max는 min보다 커야 함 (min {_shown(low)}, max {_shown(high)})")
    if step <= 0:
        raise FillError(f"{where}: graph의 {name}의 step(눈금 간격)은 0보다 커야 함")
    if (high - low) / step > MAX_STEPS:
        raise FillError(f"{where}: graph의 {name}의 눈금이 너무 촘촘합니다. step을 키워 {MAX_STEPS}칸 이하로 만들어 주세요")
    if (high - low) % step:
        raise FillError(f"{where}: graph의 {name}에서 max - min({_shown(high - low)})이 step({_shown(step)})으로 나누어떨어지지 않아 마지막 눈금이 축 끝에 오지 않습니다")


def _pairs(graph: dict, series: dict) -> list[tuple[str, object, object]]:
    """(자리 이름, 가로값 또는 None, 세로값)."""
    if "points" in series:
        return [(f"{at}번째 점", x, y) for at, (x, y) in enumerate(series["points"], 1)]
    return [(str(item), None, value) for item, value in zip(graph["x"]["items"], series["values"])]


def _check_values(graph: dict, where: str) -> None:
    for number, one in enumerate(graph["series"], 1):
        name = f'"{one["name"]}" 계열' if one.get("name") else f"{number}번째 계열"
        if "points" in one:
            wrong = next((at for at, point in enumerate(one["points"], 1) if not isinstance(point, list) or len(point) != 2), None)
            if wrong:
                raise FillError(f"{where}: graph의 {name} {wrong}번째 점은 [가로값, 세로값] 둘이어야 함")
        elif len(one["values"]) != len(graph["x"]["items"]):
            raise FillError(f"{where}: graph의 {name}은 값이 {len(one['values'])}개인데 x의 items는 {len(graph['x']['items'])}개입니다. 항목마다 값을 하나씩 적어 주세요")
        pairs = _pairs(graph, one)
        for place, x, y in pairs:
            for value in (y,) if "values" in one else (x, y):
                _number(value, where, f"{name} {place}")
        if graph["kind"] == LINES and "points" in one:
            across = [x for _, x, _ in pairs]
            if len(across) < 2 or any(b <= a for a, b in zip(across, across[1:])):
                raise FillError(f"{where}: 꺾은선의 {name}은 점을 둘 이상, 가로값이 커지는 차례로 적어 주세요")
        _check_inside(graph, name, pairs, where)
    low = graph["y"].get("min")
    if graph["kind"] == BARS and low is not None and 0 not in _scale(graph, "y").ticks:
        raise FillError(f"{where}: 막대그래프의 세로축 눈금에는 0이 있어야 합니다. 0에서 시작하지 않으면 막대 길이가 값에 비례하지 않습니다")


def _check_inside(graph: dict, name: str, pairs: list[tuple[str, object, object]], where: str) -> None:
    for axis, at in (("x", 1), ("y", 2)):
        if "min" not in graph[axis]:
            continue
        for pair in pairs:
            if not _decimal(graph[axis]["min"]) <= _decimal(pair[at]) <= _decimal(graph[axis]["max"]):
                raise FillError(f"{where}: graph의 {name} {pair[0]} 값 {_shown(pair[at])}이 {axis}축 범위({_shown(graph[axis]['min'])}~{_shown(graph[axis]['max'])})를 벗어납니다. "
                                "값이나 min, max를 고쳐 주세요")


# ---------------------------------------------------------------- 눈금

def _nice_step(span: Decimal, steps: int) -> Decimal:
    """1, 2, 5의 10배수 가운데 span을 steps칸 안팎으로 나누는 눈금 간격."""
    rough = span / steps
    unit = Decimal(10) ** rough.adjusted()
    return next(unit * one for one in (1, 2, 5, 10) if unit * one >= rough)


def _scale(graph: dict, axis: str, steps: int = AUTO_STEPS) -> Scale:
    if "min" in graph[axis]:
        return Scale(*(_decimal(graph[axis][key]) for key in RANGE_KEYS))
    values = [_decimal(x if axis == "x" else y) for one in graph["series"] for _, x, y in _pairs(graph, one)]
    low, high = min(values), max(values)
    bars = graph["kind"] == BARS
    if low >= 0 and (bars or low <= high * FROM_ZERO):
        low = Decimal(0)
    elif high <= 0 and (bars or high >= low * FROM_ZERO):
        high = Decimal(0)
    if low == high:
        low, high = min(low, Decimal(0)), max(high, Decimal(0)) or Decimal(low == 0)          # 값이 모두 같으면 0부터 그 값까지
    step = _nice_step(high - low, steps)
    return Scale((low / step).to_integral_value("ROUND_FLOOR") * step, (high / step).to_integral_value("ROUND_CEILING") * step, step)


# ---------------------------------------------------------------- 배치

def text_room(text: str) -> int:
    """글이 한 줄로 들어가는 데 필요한 너비 어림."""
    return math.ceil(_text_width(text, EM) * SLACK)


def _wrap(text: str, room: int) -> list[str] | None:
    """항목 이름을 room 너비로 나눈 줄들. 낱말 사이에서 나누고, 긴 낱말은 가운데서도 나눈다. 들어가지 않으면 None."""
    lines = [""]
    for word in text.split():
        joined = f"{lines[-1]} {word}".strip()
        if text_room(joined) <= room:
            lines[-1] = joined
            continue
        if text_room(word) > room and len(word) < LONG_WORD:
            return None
        lines += [""] if lines[-1] else []
        for char in word:
            if text_room(lines[-1] + char) > room and lines[-1]:
                lines.append("")
            lines[-1] += char
    return lines if len(lines) <= LABEL_LINES and all(text_room(line) <= room for line in lines) else None


def titled(axis: dict) -> str:
    name, unit = str(axis["name"]).strip(), str(axis.get("unit") or "").strip()
    return f"{name}({unit})" if unit else name


def _text(text: str, x: float, y: float, role: str, align: str = "CENTER") -> Mark:
    """x는 LEFT면 왼쪽 끝, CENTER면 가운데, RIGHT면 오른쪽 끝. 짧은 글의 상자도 MIN_TEXT보다 좁지 않게 한다."""
    width = max(MIN_TEXT, text_room(text))
    left = x - {"LEFT": 0, "CENTER": width / 2, "RIGHT": width}[align]
    return Mark("rect", (round(left), round(y), width, LINE), role, text=text, align=align)


@dataclass(frozen=True)
class _Plan:
    """그림판의 자리. 가로축 글은 (글 줄들, 가운데 자리) 목록이다."""
    width: int
    left: int
    right: int
    labels: tuple[tuple[tuple[str, ...], float], ...]
    y: Scale
    x: Scale | None
    side: bool                          # 범례가 오른쪽인가

    top = LINE * 3 // 2 + GAP // 2       # 세로축 이름 한 줄과 맨 위 눈금 숫자의 반
    bottom = top + PLOT_HEIGHT

    def across(self, share: float) -> float:
        return self.left + (self.right - self.left) * share

    def down(self, value: object) -> float:
        return self.bottom - PLOT_HEIGHT * self.y.share(value)


def _legend_names(graph: dict) -> list[str]:
    names = [str(one.get("name") or "").strip() for one in graph["series"]]
    return names if any(names) else []


def _plan(graph: dict, width: int, side: bool, last: bool, where: str) -> _Plan | None:
    """width 너비에 놓을 자리. 항목 이름이나 눈금 글이 들어가지 않으면 None (last면 까닭을 알리고 거절)."""
    y_scale = _scale(graph, "y")
    names = _legend_names(graph)
    legend = KEY_WIDTH + GAP + max(MIN_TEXT, *map(text_room, names)) if names else 0
    if side and legend > width * SIDE_LEGEND:
        return None
    left = max(MIN_TEXT, *(text_room(_shown(tick)) for tick in y_scale.ticks)) + GAP
    right = width - (legend + 2 * GAP if side else MIN_TEXT // 2)
    if right - left < MIN_PLOT:
        if last:
            raise FillError(f"{where}: 세로축 눈금의 숫자나 범례가 길어 그래프를 그릴 자리가 모자랍니다. 단위를 키워(예: 원 → 만 원) 숫자를 줄이거나 이름을 줄여 주세요")
        return None
    if _by_points(graph):
        found = _number_labels(graph, left, right)
    else:
        found = _item_labels(graph, left, right)
    if found is not None:
        labels, start, end, x_scale = found
        return _Plan(width, start, end, labels, y_scale, x_scale, side)
    if last:
        raise FillError(f"{where}: " + ("가로축 눈금의 숫자가 서로 겹칩니다. step을 키우거나 단위를 키워 숫자를 줄여 주세요" if _by_points(graph) else
                        f"가로축 항목({len(graph['x']['items'])}개)의 이름이나 막대가 들어갈 자리가 없습니다. 이름을 줄이거나, 항목 수나 계열 수를 줄이거나, table로 넣어 주세요"))
    return None


def _item_labels(graph: dict, left: int, right: int):
    items = [str(one).strip() for one in graph["x"]["items"]]
    slot = (right - left) / len(items)
    lines = [_wrap(one, int(slot)) for one in items]
    if None in lines or graph["kind"] == BARS and slot * SLOT_SHARE / len(graph["series"]) < MIN_BAR:
        return None
    return tuple((tuple(one), left + slot * (at + 0.5)) for at, one in enumerate(lines)), left, right, None


def _number_labels(graph: dict, left: int, right: int):
    """눈금을 도구가 정하면 숫자가 겹치지 않을 때까지 칸 수를 줄인다."""
    for steps in (AUTO_STEPS,) if "min" in graph["x"] else range(AUTO_STEPS, 0, -1):
        scale = _scale(graph, "x", steps)
        texts = [_shown(tick) for tick in scale.ticks]
        end = right - max(0, text_room(texts[-1]) // 2 - GAP)                    # 마지막 숫자의 반이 그림판 밖으로 나간다
        start = max(left, math.ceil(text_room(texts[0]) / 2))                    # 첫 숫자의 반은 왼쪽으로 나간다
        slot = (end - start) / (len(texts) - 1)
        if end - start >= MIN_PLOT and all((text_room(a) + text_room(b)) / 2 + GAP / 2 <= slot for a, b in zip(texts, texts[1:])):
            return tuple(((text,), start + slot * at) for at, text in enumerate(texts)), start, end, scale
    return None


def draw(graph: dict, room: int, where: str) -> Drawing:
    """room(단 너비) 안에 그린다. 글이 들어가지 않으면 범례를 아래로 내려 보고, 너비를 안 적었으면 단 너비까지 넓혀 본다."""
    given = graph.get("width_mm")
    widths = [min(round(given * MM), room)] if given else sorted({min(DEFAULT_WIDTH, room), room})
    tries = [(width, side) for width in widths for side in ((True, False) if _legend_names(graph) else (False,))]
    plan = next(found for one in tries if (found := _plan(graph, *one, one == tries[-1], where)))
    for axis in ("x", "y"):
        if text_room(titled(graph[axis])) > plan.width:
            raise FillError(f'{where}: graph의 {axis}축 이름 "{titled(graph[axis])}"이 그래프 너비보다 깁니다. 이름을 줄여 주세요')
    marks = [*_axis_marks(graph, plan), *(_bar_marks(graph, plan) if graph["kind"] == BARS else _dot_marks(graph, plan))]
    lines = max(len(texts) for texts, _ in plan.labels)
    title_top = plan.bottom + LINE // 2 + lines * LINE + GAP // 2
    title = max(MIN_TEXT, text_room(titled(graph["x"])))
    middle = (plan.left + plan.right) / 2
    marks.append(_text(titled(graph["x"]), min(max(title / 2, middle), plan.width - title / 2), title_top, "축"))
    legend, height = _legend_marks(graph, plan, title_top + LINE, where)
    frame = Mark("rect", (0, 0, plan.width, height), "틀")                        # 한글은 묶음을 속 도형의 바깥 테두리에 맞춰 늘린다
    return Drawing(plan.width, height, (frame, *marks, *legend))


def _axis_marks(graph: dict, plan: _Plan) -> list[Mark]:
    span = plan.right - plan.left
    marks = [_text(titled(graph["y"]), 0, 0, "축", "LEFT")]
    for tick in plan.y.ticks:
        y = round(plan.down(tick))
        if tick != plan.y.low:
            zero = tick == 0
            marks.append(Mark("line", (plan.left, y, span, 0), "눈금", AXIS_LINE if zero else GRID_LINE, BLACK if zero else GRID_COLOR))
        marks.append(_text(_shown(tick), plan.left - GAP, y - LINE / 2, "눈금", "RIGHT"))
    marks += [Mark("line", (plan.left, plan.bottom, span, 0), "축", AXIS_LINE if plan.y.low == 0 or graph["kind"] != BARS else GRID_LINE),
              Mark("line", (plan.left, plan.top, 0, PLOT_HEIGHT), "축", AXIS_LINE)]
    for texts, center in plan.labels:
        for at, text in enumerate(texts):
            marks.append(_text(text, center, plan.bottom + LINE // 2 + at * LINE, "눈금"))
        if plan.x and round(center) > plan.left:
            marks.append(Mark("line", (round(center), plan.bottom - GAP, 0, GAP), "눈금", THIN_LINE))
    return marks


def _bar(frame: tuple[int, int, int, int], number: int, role: str) -> Mark:
    fill, hatch = BAR_LOOKS[number]
    return Mark("rect", frame, role, THIN_LINE, fill=fill, hatch=hatch)


def _dot(x: float, y: float, number: int, role: str) -> Mark:
    kind, fill, _ = DOT_LOOKS[number]
    return Mark(kind, (round(x - DOT / 2), round(y - DOT / 2), DOT, DOT), role, THIN_LINE, fill=fill)


def _joint(a: tuple[float, float], b: tuple[float, float], number: int, role: str) -> Mark:
    (ax, ay), (bx, by) = ((round(x), round(y)) for x, y in (a, b))
    return Mark("line", (ax, min(ay, by), bx - ax, abs(ay - by)), role, DATA_LINE, style=DOT_LOOKS[number][2], rising=by < ay)


def _bar_marks(graph: dict, plan: _Plan) -> list[Mark]:
    count = len(graph["series"])
    slot = (plan.right - plan.left) / len(plan.labels)
    wide = round(min(slot * SLOT_SHARE / count, 8 * MM))
    zero = round(plan.down(0))
    marks = []
    for number, one in enumerate(graph["series"]):
        for (_, center), value in zip(plan.labels, one["values"]):
            y = round(plan.down(value))
            if y != zero:
                marks.append(_bar((round(center - wide * count / 2) + wide * number, min(y, zero), wide, abs(y - zero)), number, "자료"))
    return marks


def _dot_marks(graph: dict, plan: _Plan) -> list[Mark]:
    """선을 모두 먼저 놓고 그 위에 점을 놓는다."""
    joints, dots = [], []
    for number, one in enumerate(graph["series"]):
        if plan.x:
            places = [(plan.across(plan.x.share(x)), plan.down(y)) for x, y in one["points"]]
        else:
            places = [(center, plan.down(value)) for (_, center), value in zip(plan.labels, one["values"])]
        if graph["kind"] == LINES:
            joints += [_joint(a, b, number, "자료") for a, b in zip(places, places[1:])]
        dots += [_dot(x, y, number, "자료") for x, y in places]
    return joints + dots


def _legend_marks(graph: dict, plan: _Plan, below: int, where: str) -> tuple[list[Mark], int]:
    """(범례, 그림 전체 높이). 오른쪽에 세우거나, 이름이 길면 아래에 줄지어 놓는다."""
    names = _legend_names(graph)
    if not names:
        return [], below
    marks, x, y = [], 0, below + GAP
    for number, name in enumerate(names):
        wide = KEY_WIDTH + GAP + max(MIN_TEXT, text_room(name))
        if plan.side:
            x, y = plan.width - wide if len(names) == 1 else plan.right + 2 * GAP, plan.top + number * round(LINE * 1.3)
        elif wide > plan.width:
            raise FillError(f'{where}: graph의 계열 이름 "{name}"이 그래프 너비보다 깁니다. 이름을 줄여 주세요')
        elif x + wide > plan.width:
            x, y = 0, y + LINE
        marks += [*_legend_key(graph["kind"], x, y + LINE // 2, number), _text(name, x + KEY_WIDTH + GAP, y, "범례", "LEFT")]
        x += wide + 2 * GAP
    return marks, max(below, y + LINE)


def _legend_key(kind: str, x: int, middle: int, number: int) -> list[Mark]:
    if kind == BARS:
        return [_bar((x + KEY_WIDTH // 4, middle - LINE // 3, KEY_WIDTH * 3 // 4, LINE * 2 // 3), number, "범례")]
    dot = _dot(x + KEY_WIDTH / 2, middle, number, "범례")
    return [_joint((x, middle), (x + KEY_WIDTH, middle), number, "범례"), dot] if kind == LINES else [dot]


# ---------------------------------------------------------------- 한글 도형

def _moved(tag: str, x: int = 0, y: int = 0) -> str:
    return f'<hc:{tag} e1="1" e2="0" e3="{x}" e4="0" e5="1" e6="{y}"/>'


def _head(tag: str, attributes: str, frame: tuple[int, int, int, int]) -> str:
    """도형의 머리. 묶음 속 도형은 크기·회전 행렬을 두 벌(도형 것, 묶음 것) 적는다. 한 벌이면 한글이 개체 풀기에서 오류로 멈춘다."""
    x, y, width, height = frame
    turns = (_moved("scaMatrix") + _moved("rotMatrix")) * (2 if 'groupLevel="1"' in attributes else 1)
    return (f'<hp:{tag} {attributes}><hp:offset x="{x}" y="{y}"/><hp:orgSz width="{width}" height="{height}"/>'
            f'<hp:curSz width="{width}" height="{height}"/><hp:flip horizontal="0" vertical="0"/>'
            f'<hp:rotationInfo angle="0" centerX="{width // 2}" centerY="{height // 2}" rotateimage="1"/>'
            f'<hp:renderingInfo>{_moved("transMatrix", x, y)}{turns}</hp:renderingInfo>')


def _line_shape(mark: Mark) -> str:
    return (f'<hp:lineShape color="{mark.color}" width="{mark.line}" style="{mark.style if mark.line else "NONE"}" endCap="FLAT" '
            'headStyle="NORMAL" tailStyle="NORMAL" headfill="1" tailfill="1" headSz="MEDIUM_MEDIUM" tailSz="MEDIUM_MEDIUM" '
            'outlineStyle="NORMAL" alpha="0"/>')


def _corners(mark: Mark, width: int, height: int) -> str:
    if mark.kind == "line":
        start, end = (height, 0) if mark.rising else (0, height)
        return f'<hc:startPt x="0" y="{start}"/><hc:endPt x="{width}" y="{end}"/>'
    if mark.kind == "ellipse":
        cx, cy = width // 2, height // 2
        ends = "".join(f'<hc:{name} x="0" y="0"/>' for name in ("start1", "end1", "start2", "end2"))
        return f'<hc:center x="{cx}" y="{cy}"/><hc:ax1 x="{width}" y="{cy}"/><hc:ax2 x="{cx}" y="{height}"/>{ends}'
    return "".join(f'<hc:pt{at} x="{x}" y="{y}"/>' for at, (x, y) in enumerate(((0, 0), (width, 0), (width, height), (0, height))))


def _piece(mark: Mark, number: int, paragraph: str) -> str:
    """묶음 속 도형 하나. paragraph는 글상자의 글 문단."""
    x, y, width, height = mark.frame
    if mark.kind != "line":
        width, height = max(1, width), max(1, height)
    own = {"line": 'isReverseHV="0"', "rect": 'ratio="0"', "ellipse": 'intervalDirty="0" hasArcPr="0" arcType="NORMAL"'}[mark.kind]
    attributes = ('id="0" zOrder="0" numberingType="NONE" textWrap="SQUARE" textFlow="BOTH_SIDES" lock="0" dropcapstyle="None" '
                  f'href="" groupLevel="1" instid="{number}" {own}')
    hatch = f' hatchStyle="{mark.hatch}"' if mark.hatch else ""
    fill = f'<hc:fillBrush><hc:winBrush faceColor="{mark.fill}" hatchColor="{BLACK}"{hatch} alpha="0"/></hc:fillBrush>' if mark.fill else ""
    text = (f'<hp:drawText lastWidth="{width}" name="" editable="0"><hp:subList id="" textDirection="HORIZONTAL" lineWrap="BREAK" '
            'vertAlign="CENTER" linkListIDRef="0" linkListNextIDRef="0" textWidth="0" textHeight="0" hasTextRef="0" hasNumRef="0">'
            f'{paragraph}</hp:subList><hp:textMargin left="0" right="0" top="0" bottom="0"/></hp:drawText>') if paragraph else ""
    shadow = '<hp:shadow type="NONE" color="#B2B2B2" offsetX="0" offsetY="0" alpha="0"/>'
    return f'{_head(mark.kind, attributes, (x, y, width, height))}{_line_shape(mark)}{fill}{shadow}{text}{_corners(mark, width, height)}</hp:{mark.kind}>'


def _small_char(header_xml: str, base: str) -> tuple[str, str]:
    """양식의 글자 모양 base를 그래프 글자 크기로 바꾼 글자 모양을 header에 더한다. (번호, 고친 header)"""
    found = re.search(rf'<hh:charPr id="{base}".*?</hh:charPr>', header_xml, re.S)
    if not found or "</hh:charProperties>" not in header_xml:
        raise FillError("양식 header.xml에서 글자 모양을 읽지 못해 그래프를 만들지 못함")
    number = str(max(int(one) for one in re.findall(r'<hh:charPr id="(\d+)"', header_xml)) + 1)
    made = re.sub(r'\bheight="\d+"', f'height="{EM}"', found[0].replace(f'id="{base}"', f'id="{number}"', 1), count=1)
    header_xml = header_xml.replace("</hh:charProperties>", f"{made}</hh:charProperties>", 1)
    return number, CHAR_LIST.sub(lambda m: f"{m[1]}{int(m[2]) + 1}", header_xml, count=1)


def group_run(writer, char: str, size: tuple[int, int], pieces: str, at: tuple[int, int] = (0, 0), align: str = "CENTER",
              held: int | None = None) -> str:
    """도형 묶음 하나가 든 글 조각. align은 이 조각이 놓일 문단의 맞춤, at은 문단에서 묶음까지의 (가로, 세로), held는 잡아 둘 높이(안 적으면 묶음 높이)다.

    묶음을 글자처럼 놓으면 한글에서 풀 때 조각이 줄지어 흩어진다. 그래서 묶음은 글 앞에 띄우고, 뒤의 글이 올라오지 않게
    높이가 같은 투명한 네모를 글자처럼 넣어 자리를 잡아 둔다. 둘은 한 문단에 있어 글과 함께 움직인다. 네모가 넓으면
    칸을 꽉 채우는 그림에서 둘째 줄로 밀려 자리가 한 줄 길어지므로 좁게 둔다.
    """
    room = held or size[1]

    def body(kind: str, wrap: str, size: tuple[int, int], inline: int, own: str = "", at: tuple[int, int] = (0, 0)) -> tuple[str, str]:
        (width, height), number = size, next(writer.ids)
        attributes = (f'id="{number}" zOrder="{next(writer.orders)}" numberingType="{"PICTURE" if kind == "container" else "NONE"}" textWrap="{wrap}" '
                      f'textFlow="BOTH_SIDES" lock="0" dropcapstyle="None" href="" groupLevel="0" instid="{number}"{own}')
        place = (f'<hp:sz width="{width}" widthRelTo="ABSOLUTE" height="{height}" heightRelTo="ABSOLUTE" protect="0"/>'
                 f'<hp:pos treatAsChar="{inline}" affectLSpacing="0" flowWithText="1" allowOverlap="{1 - inline}" holdAnchorAndSO="0" vertRelTo="PARA" '
                 f'horzRelTo="PARA" vertAlign="TOP" horzAlign="{"LEFT" if inline else align}" vertOffset="{at[1]}" horzOffset="{at[0]}"/>'
                 '<hp:outMargin left="0" right="0" top="0" bottom="0"/>')
        return _head(kind, attributes, (0, 0, width, height)), place

    group, floating = body("container", "IN_FRONT_OF_TEXT", size, 0, at=at)
    blank, inline = body("rect", "TOP_AND_BOTTOM", (HOLDER_WIDTH, room), 1, ' ratio="0"')
    bare = Mark("rect", (0, 0, HOLDER_WIDTH, room), "틀")
    return (f'<hp:run charPrIDRef="{char}">{group}{pieces}{floating}</hp:container>'
            f'{blank}{_line_shape(bare)}{_corners(bare, HOLDER_WIDTH, room)}{inline}<hp:shapeComment>{HOLDER}</hp:shapeComment></hp:rect><hp:t/></hp:run>')


def graph_parts(media, graph: dict, stem, where: str, notes: list[str]) -> list[str]:
    """그래프 문단(과 설명 문단). media는 fill_exam_media.Media다."""
    writer = media.writer
    template, char = media._base(stem)
    drawing = draw(graph, media._width(), where)
    small = media.add_fill(lambda header: _small_char(header, char))
    pieces = []
    for mark in drawing.marks:
        paragraph = media._paragraph(template, mark.align, f'<hp:run charPrIDRef="{small}"><hp:t>{_xml_text(mark.text)}</hp:t></hp:run>') if mark.text else ""
        pieces.append(_piece(mark, next(writer.ids), paragraph))
    group = group_run(writer, char, (drawing.width, drawing.height), "".join(pieces))
    parts = [media._paragraph(template, "CENTER", group)]
    if graph.get("caption"):
        parts.append(media._paragraph(template, "CENTER", writer.runs(graph["caption"].strip(), char)))
    notes += [*_hidden(graph, drawing, where), *_flat_bars(graph, where), *_uneven_dates(graph, where)]
    return parts


def _ends(mark: Mark) -> tuple[int, int, int, int]:
    """선의 두 끝. 점이면 네모 자리의 두 모서리."""
    x, y, width, height = mark.frame
    return (x, y + height, x + width, y) if mark.rising else (x, y, x + width, y + height)


def _flat_bars(graph: dict, where: str) -> list[str]:
    """0이 아닌데 높이가 없어 0과 똑같이 그려진 막대."""
    if graph["kind"] != BARS:
        return []
    scale = _scale(graph, "y")
    flat = [f"{item} {_shown(value)}" for one in graph["series"] for item, value in zip(graph["x"]["items"], one["values"])
            if value and abs(scale.share(value) - scale.share(0)) * PLOT_HEIGHT < THIN_LINE]
    if not flat:
        return []
    shown = ", ".join(flat[:MAX_TOLD]) + (f" 밖에 {len(flat) - MAX_TOLD}곳" if len(flat) > MAX_TOLD else "")
    return [f"{where}: 막대가 너무 낮아 0과 구별되지 않습니다: {shown}. 이 값을 읽어야 풀리는 문항이면 table로 넣거나 값을 자료에 적어 주세요"]


def _hidden(graph: dict, drawing: Drawing, where: str) -> list[str]:
    """뒤에 그린 자료에 가려진 산점도의 점과 꺾은선의 선. 꺾은선이 한 점에서 만나는 것은 흔한 일이라 알리지 않는다."""
    if graph["kind"] == BARS:
        return []
    lines = graph["kind"] == LINES
    names = []                                                                  # drawing의 자료와 같은 차례
    for number, one in enumerate(graph["series"]):
        pairs = _pairs(graph, one)
        names += [(number, f'"{one.get("name") or number + 1}" {a[0]}~{b[0]}') for a, b in zip(pairs, pairs[1:])] if lines else [
            (number, f"({_shown(x)}, {_shown(y)})") for _, x, y in pairs]
    ends = [_ends(one) for one in drawing.marks if one.role == "자료" and (one.kind == "line") == lines]
    hidden = [name for at, (number, name) in enumerate(names)
              if any((not lines or names[other][0] != number) and all(abs(a - b) < DOT / 3 for a, b in zip(ends[at], ends[other]))
                     for other in range(at + 1, len(ends)))]
    if not hidden:
        return []
    shown = ", ".join(hidden[:MAX_TOLD]) + (f" 밖에 {len(hidden) - MAX_TOLD}곳" if len(hidden) > MAX_TOLD else "")
    what = "꺾은선에서 두 계열의 선이" if lines else "산점도에서 점이"
    return [f"{where}: {what} 같은 자리에 겹쳐 하나가 가려집니다: {shown}. 값을 조금 다르게 하거나 그래프를 나누어 주세요"]


# ---------------------------------------------------------------- 자료 읽기

def read_table(item: dict) -> dict:
    """문항의 표와 그래프를 하나의 표({"head", "rows"})로 읽는다. 순서와 단서를 보는 도구가 그래프의 이름도 자료로 보게 한다."""
    table = item.get("table") if isinstance(item.get("table"), dict) else {}
    graph = item.get("graph")
    if not isinstance(graph, dict):
        return table
    names = _legend_names(graph)
    rows = [] if _by_points(graph) else [
        [str(one), *(_shown(series["values"][at]) for series in graph["series"])] for at, one in enumerate(graph["x"]["items"])]
    return {"head": [*(table.get("head") or [titled(graph["x"])]), *names], "rows": [*table.get("rows", []), *rows]}


def graph_words(graph: dict) -> list[str]:
    """그래프에 찍히는 글과 값. 다른 문항의 답을 알려 주는 단서를 볼 때 쓴다."""
    table = read_table({"graph": graph})
    points = [_shown(value) for one in graph["series"] for _, *pair in _pairs(graph, one) for value in pair] if _by_points(graph) else []
    return [*table["head"], titled(graph["y"]), *(cell for row in table["rows"] for cell in row), *points, str(graph.get("caption") or "")]

"""fill_exam.py의 값으로 그리는 그림(figure의 draw): 좌표평면, 도형, 벤 다이어그램, 순서도, 쌓기, 짧은 악보. 표준 라이브러리만 쓴다.

값을 적으면 SVG 글로 바꾸고, 그 뒤는 fill_exam_figure.py가 한글 도형으로 만든다. 검산.py는 같은 값을 읽는다.
적은 길이·각도·박자가 그려진 그림과 다르면 만들지 않는다.

    "figure": {"draw": {"kind": "좌표", "x": [-1, 4], "y": [-2, 4], "ticks_x": [1, 3], "curves": [{"f": "x**2-2*x", "from": -1, "to": 3.2, "name": "y=f(x)", "at": [3.2, 3.4]}],
                        "points": [{"at": [1, -1], "name": "A", "place": "아래"}], "guides": [[3, 3]], "lines": [[[0, 0], [3, 3]]], "fill": [{"f": "x", "g": "x**2-2*x", "from": 0, "to": 3}]}}
      f는 x의 식이다: + - * / **, sqrt abs exp log sin cos tan pi. 점은 "open": true면 빈 점이다. "texts": [[x, y, "글"]], "circles": [[가운데 x, y, 반지름]],
      "origin": "오른쪽 아래"(O를 적을 자리. 점의 "place"처럼 안 적으면 선과 겹치지 않는 쪽을 고른다), "names": ["t", "v"](축 이름), 눈금 이름을 바꾸려면 [값, "글"], 가로와 세로의 한 칸을 다르게 하려면 "free": true
    "figure": {"draw": {"kind": "도형", "points": {"A": [0, 0], "B": [4, 0], "C": [0, 3]}, "lines": ["AB", "BC", "CA"], "dashed": [], "circles": [["O", 5]], "arcs": [["O", "A", "B"]],
                        "fill": ["ABC"], "lengths": {"AB": "4"}, "angles": {"ABC": "60°"}, "right": ["BAC"], "hide": ["O"], "place": {"A": "왼쪽 아래"}}}
      길이와 각은 그림의 좌표와 맞아야 한다. 일부러 다르게 그리면 "free": true로 적고 문두에 그렇다고 밝힌다. 호는 가운데, 시작, 끝 점(반시계)
    "figure": {"draw": {"kind": "벤", "sets": ["A", "B"], "regions": {"A": "2", "AB": "3", "B": "5", "": "1"}, "whole": "U"}}
    "figure": {"draw": {"kind": "순서도", "steps": [["a", "끝", "시작"], ["b", "처리", "n ← 1"], ["c", "판단", "n > 5"], ["d", "입출력", "n 출력"]], "links": [["a", "b"], ["b", "c"], ["c", "d", "예"], ["c", "b", "아니요"]]}}
      위에서 아래로 놓는다. 바로 아래가 아닌 곳으로 가는 화살표는 옆으로 돌아간다
    "figure": {"draw": {"kind": "쌓기", "heights": [[2, 1], [1, 0]], "views": ["입체", "평면도", "정면도", "우측면도"]}}          줄은 뒤에서 앞으로, 칸은 왼쪽에서 오른쪽으로
    "figure": {"draw": {"kind": "악보", "time": "3/4", "notes": ["G4 4", "A4 8", "B4 8", "C5 4", "|", "r 4", "D5 2"], "names": {"0": "㉠"}}}
      네 마디까지. 음은 이름과 옥타브, 길이는 1 2 4 8(점은 4.), 쉼표는 r. 올림표와 내림표는 F#4, Bb4
"""

from __future__ import annotations

import ast
import math
import re
from functools import lru_cache
from html import escape

from fill_hwpx import FillError

FONT = 11
TEXT_DOWN = 0.36                       # 글자 가운데에서 기준선까지 (글자 크기에 견줌)
PLANE = (230, 190)                     # 좌표평면이 차지할 가장 큰 너비와 높이
SHAPE = (210, 170)
STEPS = 240                            # 곡선을 재는 칸 수
HALVES = 40                             # 끊긴 자리를 찾을 때 반으로 좁히는 횟수
SETTLED = 64                            # 차이가 이만큼 나눈 값보다 줄면 이어진 것으로 본다
FLAT_TOP, TINY = 0.01, 1e-9             # 좁힌 구간의 높이 차이가 솟은 높이의 이만큼보다 작으면 꼭대기다. TINY는 셈의 어림
BENT = 3                                # 옆 칸들보다 이만큼 곱절 넘게 꺾이면 그 안에서 솟는지 본다
SUDDEN = 4                              # 옆 칸보다 이만큼 곱절 넘게 뛰면 끊겼는지 본다
JUMP = 0.02                             # 이웃한 두 점의 높이가 그림 높이의 이만큼 넘게 다르면 끊겼는지 본다
FLAT = 0.12                            # 이만큼 안 벗어나면 곧은 선으로 본다
NEAR = 0.02                            # 적은 길이와 그린 길이의 비가 이만큼 다르면 막는다
NEAR_ANGLE = 1.0
MAX_BARS = 4
CALLS = {"sqrt": math.sqrt, "abs": abs, "exp": math.exp, "log": math.log, "sin": math.sin, "cos": math.cos, "tan": math.tan}
SIDES = {"위": (0, -1), "아래": (0, 1), "왼쪽": (-1, 0), "오른쪽": (1, 0), "왼쪽 위": (-1, -1), "오른쪽 위": (1, -1), "왼쪽 아래": (-1, 1), "오른쪽 아래": (1, 1)}
KEYS = {
    "좌표": {"x", "y", "ticks_x", "ticks_y", "curves", "points", "guides", "lines", "dashed", "fill", "texts", "free", "names", "circles", "origin"},
    "도형": {"points", "lines", "dashed", "circles", "arcs", "fill", "lengths", "angles", "right", "hide", "place", "free", "texts"},
    "벤": {"sets", "regions", "whole"}, "순서도": {"steps", "links"}, "쌓기": {"heights", "views"}, "악보": {"time", "notes", "names", "end"},
}


# ---------------------------------------------------------------- 식과 SVG 조각

@lru_cache(maxsize=64)
def _parsed(expression: str) -> ast.Expression:
    """식을 읽은 것. 곡선 하나를 재는 동안 같은 식을 수백 번 셈한다."""
    return ast.parse(expression, mode="eval")


def value_of(expression: object, x: float = 0.0) -> float:
    """x의 식을 셈한다. 정해진 셈만 받는다."""
    def go(node) -> float:
        if isinstance(node, ast.Expression):
            return go(node.body)
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return node.value
        if isinstance(node, ast.Name) and node.id in ("x", "pi"):
            return x if node.id == "x" else math.pi
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
            return -go(node.operand) if isinstance(node.op, ast.USub) else go(node.operand)
        if isinstance(node, ast.BinOp):
            left, right = go(node.left), go(node.right)
            for kind, work in ((ast.Add, lambda: left + right), (ast.Sub, lambda: left - right), (ast.Mult, lambda: left * right), (ast.Div, lambda: left / right), (ast.Pow, lambda: left ** right)):
                if isinstance(node.op, kind):
                    return work()
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in CALLS and len(node.args) == 1 and not node.keywords:
            return CALLS[node.func.id](go(node.args[0]))
        raise FillError(f"그림의 식에 쓸 수 없는 것이 있음: {expression}")
    try:
        found = go(_parsed(str(expression)))
    except SyntaxError:
        raise FillError(f"그림의 식을 읽지 못함: {expression}") from None
    if isinstance(found, complex):
        raise ValueError("실수가 아님")
    return found


def _n(value: float) -> str:
    return f"{value:.2f}".rstrip("0").rstrip(".")


def _line(a, b, width: float = 1, dash: bool = False, arrow: bool = False) -> str:
    return (f'<line x1="{_n(a[0])}" y1="{_n(a[1])}" x2="{_n(b[0])}" y2="{_n(b[1])}" stroke="#000" stroke-width="{width}"'
            f'{" stroke-dasharray=%s3 2%s" % (chr(34), chr(34)) if dash else ""}{" marker-end=%surl(#a)%s" % (chr(34), chr(34)) if arrow else ""}/>')


def _path(points: list, fill: str = "none", width: float = 1.2, closed: bool = False, dash: bool = False) -> str:
    dots = "L".join(f"{_n(x)} {_n(y)}" for x, y in points)
    return (f'<path d="M{dots}{"Z" if closed else ""}" fill="{fill}" stroke="{"#000" if width else "none"}" stroke-width="{width or 1}"'
            f'{" stroke-dasharray=%s3 2%s" % (chr(34), chr(34)) if dash else ""}/>')


def _dot(at, radius: float = 2.2, fill: str = "#000") -> str:
    return f'<circle cx="{_n(at[0])}" cy="{_n(at[1])}" r="{radius}" fill="{fill}" stroke="#000" stroke-width="1"/>'


def _text(at, words: object, anchor: str = "middle", size: float = FONT, bold: bool = False) -> str:
    return (f'<text x="{_n(at[0])}" y="{_n(at[1] + size * TEXT_DOWN)}" font-size="{size}" text-anchor="{anchor}"'
            f'{" font-weight=%sbold%s" % (chr(34), chr(34)) if bold else ""}>{escape(str(words))}</text>')


def _clear(text: str) -> str:
    """글 뒤에 흰 바탕을 깔아 선이 글자를 지나가지 않게 한다."""
    x, y, size, anchor, words = re.search(r'x="(\S+)" y="(\S+)" font-size="(\S+)" text-anchor="(\w+)"[^>]*>(.*)</text>', text).groups()
    x, y, size, wide = float(x), float(y), float(size), _wide(words)
    left = x - {"start": 0, "middle": wide / 2, "end": wide}[anchor]
    return f'<rect x="{_n(left)}" y="{_n(y - size * 0.82)}" width="{_n(wide)}" height="{_n(size)}" fill="#fff" stroke="none"/>{text}'


def _beside(at, words: object, way: tuple, gap: float = 5) -> str:
    """점에서 way 쪽으로 떨어뜨려 적은 글."""
    x, y = way
    anchor = "start" if x > 0.35 else "end" if x < -0.35 else "middle"
    return _text((at[0] + x * gap, at[1] + y * (gap + FONT * 0.4)), words, anchor)


def _free_side(at, lines: list[list], first: str, gap: float = 5) -> tuple:
    """이름을 적을 쪽. first부터 보고, 선과 겹치지 않는 첫 쪽을 고른다. 모두 겹치면 가장 먼 쪽이다."""
    def room(side: str) -> float:
        x, y = SIDES[side]
        middle = (at[0] + x * (gap + FONT * 0.35), at[1] + y * (gap + FONT * 0.4))
        return min((_apart(middle, a, b) for line in lines for a, b in zip(line, line[1:])), default=99.0)

    order = [first, *(side for side in ("오른쪽 위", "왼쪽 위", "오른쪽 아래", "왼쪽 아래", "위", "아래", "오른쪽", "왼쪽") if side != first)]
    return SIDES[next((side for side in order if room(side) >= FONT * 0.55), max(order, key=room))]


def _apart(p, a, b) -> float:
    """점과 선분 사이의 거리."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    along = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy or 1)))
    return math.hypot(p[0] - a[0] - along * dx, p[1] - a[1] - along * dy)


def _svg(width: float, height: float, parts: list[str]) -> str:
    return f'<svg viewBox="0 0 {_n(width)} {_n(height)}">{"".join(parts)}</svg>'


def _wide(words: str) -> float:
    return sum(1.0 if ord(char) > 0x2000 else 0.6 for char in words) * FONT


# ---------------------------------------------------------------- 좌표평면

def _thin(points: list) -> list:
    """곧은 곳의 점을 줄인다 (더글러스-포이커)."""
    if len(points) < 3:
        return points
    (x1, y1), (x2, y2) = points[0], points[-1]
    long = math.hypot(x2 - x1, y2 - y1)
    away = [abs((x2 - x1) * (y1 - y) - (x1 - x) * (y2 - y1)) / long if long else math.hypot(x - x1, y - y1) for x, y in points[1:-1]]
    top = max(away)
    if top <= FLAT:
        return [points[0], points[-1]]
    at = away.index(top) + 1
    return _thin(points[:at + 1])[:-1] + _thin(points[at:])


def _value(curve: dict, x: float) -> float | None:
    try:
        return value_of(curve["f"], x)
    except (ZeroDivisionError, ValueError, OverflowError):
        return None


def _break_at(curve: dict, a: tuple[float, float], b: tuple[float, float]) -> tuple[float, float] | None:
    """a와 b 사이에서 곡선이 끊긴 자리의 (왼쪽 x, 오른쪽 x). 반씩 좁혀도 높이 차이가 줄지 않으면 끊긴 것이다. 가파르기만 한 곳은 좁힐수록 차이가 준다."""
    most = gap = abs(b[1] - a[1])
    for _ in range(HALVES):
        x = (a[0] + b[0]) / 2
        if x in (a[0], b[0]):
            break
        y = _value(curve, x)
        if y is None:
            return x, x
        a, b = max((a, (x, y)), ((x, y), b), key=lambda pair: abs(pair[1][1] - pair[0][1]))
        gap = abs(b[1] - a[1])
        most = max(most, gap)
        if gap <= most / SETTLED:
            return None
    return (a[0], b[0]) if gap > most / 2 else None


def _soars_at(curve: dict, a: tuple[float, float], b: tuple[float, float], ways: list[int]) -> tuple[float, float] | None:
    """a와 b 사이에서 양쪽이 같은 쪽으로 끝없이 솟는 자리(1/x² 꼴)의 (왼쪽 x, 오른쪽 x). ways(위 1, 아래 -1)마다 가장 높은 점을 놓지 않고 둘레를 반씩 좁힌다.
    꼭대기가 있으면 둘레의 높이가 거의 같아지고, 끝없이 솟으면 아무리 좁혀도 높이가 벌어져 있다."""
    for way in ways:
        foot, tiny = min(way * a[1], way * b[1]), TINY * max(1, abs(a[1]), abs(b[1]))
        spots, half = [(a[0], way * a[1]), (b[0], way * b[1])], 0.0
        for look in range(HALVES):
            xs = [(one[0] + other[0]) / 2 for one, other in zip(spots, spots[1:])] if look else [a[0] + (b[0] - a[0]) * part / 8 for part in range(1, 8)]
            tall = [_value(curve, x) for x in xs]
            if None in tall:
                found = xs[tall.index(None)]
                return found, found
            spots = sorted({*spots, *((x, way * y) for x, y in zip(xs, tall))})
            top = max(range(len(spots)), key=lambda at: spots[at][1])
            spots = spots[max(top - 1, 0):top + 2]
            highs = [height for _, height in spots]
            if max(highs) - min(highs) <= max(tiny, FLAT_TOP * (max(highs) - foot)):
                break
            half = max(highs) - foot if look == HALVES // 2 else half
        else:
            if max(highs) - foot > 1.5 * half:          # 끝없이 솟으면 뒤의 절반에도 앞의 절반만큼 자란다. 뾰족한 끝은 멎는다
                return spots[0][0], spots[-1][0]
    return None


def _suspect(values: list[float | None], at: int, tall: float) -> tuple[bool, list[int]]:
    """at과 그다음 점 사이를 더 볼 것인가: (끊겼는지 볼 것인가, 솟는지 볼 방향들). 많이 뛰거나, 옆과 견주어 갑자기 뛰거나, 오르내림이 바뀌는 곳만 본다."""
    before, one, other, after = (values[spot] if 0 <= spot < len(values) else None for spot in range(at - 1, at + 3))
    if one is None or other is None:
        return False, []
    rise = other - one
    left, right = one - before if before is not None else None, after - other if after is not None else None
    sides = [step for step in (left, right) if step is not None]
    jumps = abs(rise) > tall * JUMP or any(rise * step < 0 for step in sides) or bool(rise) and abs(rise) > SUDDEN * max(map(abs, sides), default=0)
    # 양쪽에서 이 칸으로 올라오는(내려오는) 방향
    ways = [way for way in (1, -1) if left is not None and right is not None and way * left >= 0 >= way * right and (left or right)]
    if left is None or right is None:          # 맨 끝 칸은 견줄 옆이 하나뿐이라 두 쪽을 다 본다
        return jumps, [1, -1]
    if not ways:          # 비탈에 얹힌 솟음은 오르내림이 아니라 꺾임으로 보인다
        steps = [None if None in pair else pair[1] - pair[0] for pair in zip(values[max(at - 4, 0):at + 5], values[max(at - 4, 0) + 1:at + 6])]
        middle, bend = at - max(at - 4, 0), left - right
        far = [steps[spot] - steps[spot + 2] for spot in (middle - 4, middle + 2) if 0 <= spot < len(steps) - 2 and None not in (steps[spot], steps[spot + 2])]
        ways = [1 if bend > 0 else -1] if abs(bend) > max(BENT * max(map(abs, far), default=0), TINY * tall) else []
    return jumps, ways


def _samples(curve: dict, low: float, high: float) -> list[tuple[float, float | None]]:
    """곡선을 잰 점들. 셈할 수 없거나 끊긴 자리는 높이가 None이고, 그 양쪽은 그림 밖으로 나갈 때까지 다가가며 더 잰다."""
    start, end = value_of(curve["from"]), value_of(curve["to"])
    xs = [start + (end - start) * step / STEPS for step in range(STEPS + 1)]
    values = [_value(curve, x) for x in xs]
    made = [(xs[0], values[0])]
    for at, (x, after) in enumerate(zip(xs, xs[1:])):
        one, other = values[at], values[at + 1]
        gap = (x, x) if one is None else (after, after) if other is None else None
        jumps, ways = _suspect(values, at, high - low)
        gap = _break_at(curve, (x, one), (after, other)) if jumps else gap
        gap = _soars_at(curve, (x, one), (after, other), ways) if ways and gap is None else gap
        if gap is not None:
            made += _toward(curve, x, gap[0], low, high) if one is not None else []
            made.append((gap[0], None))
            made += reversed(_toward(curve, after, gap[1], low, high)) if other is not None else []
        made.append((after, other))
    return made


def _toward(curve: dict, x: float, gap: float, low: float, high: float) -> list[tuple[float, float]]:
    """x에서 끊긴 자리로 반씩 다가가며 잰 점들. 그림 밖으로 나가면 멈춘다."""
    made = []
    for _ in range(HALVES):
        x = (x + gap) / 2
        y = _value(curve, x)
        if y is None or x == gap:
            break
        made.append((x, y))
        if not low <= y <= high:
            break
    return made


def _clipped(a: tuple[float, float], b: tuple[float, float], low: float, high: float) -> list[tuple[float, float]]:
    """두 점을 이은 선에서 그림 안에 드는 부분의 두 끝. 없으면 빈 목록."""
    if max(a[1], b[1]) < low or min(a[1], b[1]) > high:
        return []

    def kept(one: tuple[float, float], other: tuple[float, float]) -> tuple[float, float]:
        edge = min(max(one[1], low), high)
        return one if edge == one[1] else (one[0] + (other[0] - one[0]) * (edge - one[1]) / (other[1] - one[1]), edge)
    return [kept(a, b), kept(b, a)]


def curve_runs(curve: dict, low: float, high: float) -> list[list[tuple[float, float]]]:
    """곡선을 이어진 조각으로 잰다. 그림 가장자리와 셈할 수 없는 곳에서 끊는다."""
    runs, last = [[]], None
    for x, y in _samples(curve, low, high):
        now = (x, y) if y is not None else None
        piece = _clipped(last, now, low, high) if last and now else []
        if piece and runs[-1] and runs[-1][-1] == piece[0]:
            runs[-1].append(piece[1])
        elif piece:
            runs.append(piece)
        if now is None:
            runs.append([])
        last = now
    return [run for run in runs if len(run) > 1 and run[0] != run[-1] or len(run) > 2]


def _plane(draw: dict, where: str) -> str:
    (left, right), (low, high) = ([value_of(one) for one in draw[name]] for name in ("x", "y"))
    if not (left < right and low < high and left <= 0 <= right and low <= 0 <= high):
        raise FillError(f"{where}: 좌표의 x와 y는 [작은 값, 큰 값]이고 0이 그 사이에 있어야 함")
    sx, sy = PLANE[0] / (right - left), PLANE[1] / (high - low)
    if not draw.get("free"):
        sx = sy = min(sx, sy)          # 가로와 세로의 한 칸이 같다
    pad = 16

    def at(x, y) -> tuple[float, float]:
        return pad + (value_of(x) - left) * sx, pad + (high - value_of(y)) * sy

    parts, labels = [], []
    for zone in draw.get("fill", []):
        start, end = value_of(zone["from"]), value_of(zone["to"])
        xs = [start + (end - start) * step / 40 for step in range(41)]
        parts.append(_path([at(x, value_of(zone["f"], x)) for x in xs] + [at(x, value_of(zone["g"], x)) for x in reversed(xs)], "#d0d0d0", 0, True))
    names = draw.get("names", ["x", "y"])
    parts += [_line(at(left, 0), (at(right, 0)[0] + 7, at(right, 0)[1]), arrow=True), _line(at(0, low), (at(0, high)[0], at(0, high)[1] - 7), arrow=True),
              _text((at(right, 0)[0] + 6, at(right, 0)[1] + 11), names[0]), _text((at(0, high)[0] - 9, at(0, high)[1] - 5), names[1])]
    drawn = [[at(left, 0), at(right, 0)], [at(0, low), at(0, high)]] + [[at(*a), at(*b)] for name in ("lines", "dashed") for a, b in draw.get(name, [])]
    drawn += [[at(*spot) for spot in run] for curve in draw.get("curves", []) for run in curve_runs(curve, low, high)]
    drawn += [[at(x + value_of(r) * math.cos(t / 20), y + value_of(r) * math.sin(t / 20)) for t in range(127)] for x, y, r in draw.get("circles", [])]
    labels.append(_beside(at(0, 0), "O", SIDES[draw["origin"]] if "origin" in draw else _free_side(at(0, 0), drawn[2:], "왼쪽 아래", 3), 3))
    for one in draw.get("ticks_x", []):
        value, name = one if isinstance(one, list) else (one, one)
        spot = at(value, 0)
        parts.append(_line((spot[0], spot[1] - 2), (spot[0], spot[1] + 2)))
        labels.append(_text((spot[0], spot[1] + 10), str(name).replace("-", "−")))
    for one in draw.get("ticks_y", []):
        value, name = one if isinstance(one, list) else (one, one)
        spot = at(0, value)
        parts.append(_line((spot[0] - 2, spot[1]), (spot[0] + 2, spot[1])))
        labels.append(_text((spot[0] - 5, spot[1]), str(name).replace("-", "−"), "end"))
    for x, y in draw.get("guides", []):
        parts += [_line(at(x, y), at(x, 0), 0.7, True), _line(at(x, y), at(0, y), 0.7, True)]
    for name, dash in (("lines", False), ("dashed", True)):
        parts += [_line(at(*a), at(*b), 0.8 if dash else 1.1, dash) for a, b in draw.get(name, [])]
    for x, y, radius in draw.get("circles", []):
        if draw.get("free"):
            raise FillError(f"{where}: 원이 있으면 free를 쓰지 않음 (원이 찌그러짐)")
        parts.append(f'<circle cx="{_n(at(x, y)[0])}" cy="{_n(at(x, y)[1])}" r="{_n(value_of(radius) * sx)}" fill="none" stroke="#000" stroke-width="1.2"/>')
    for curve in draw.get("curves", []):
        runs = curve_runs(curve, low, high)
        if not runs:
            raise FillError(f"{where}: 곡선 {curve['f']}이(가) 그림 안에 보이지 않음")
        parts += [_path(_thin([at(*spot) for spot in run]), width=1.4, dash=bool(curve.get("dash"))) for run in runs]
        if curve.get("name"):
            parts.append(_text(at(*curve["at"]), curve["name"], curve.get("anchor", "middle")))
    for point in draw.get("points", []):
        parts.append(_dot(at(*point["at"]), fill="#fff" if point.get("open") else "#000"))
        if point.get("name"):
            labels.append(_beside(at(*point["at"]), point["name"], SIDES[point["place"]] if "place" in point else _free_side(at(*point["at"]), drawn, "오른쪽 위")))
    parts += [_clear(label) for label in labels]
    parts += [_text(at(x, y), words) for x, y, words in draw.get("texts", [])]
    return _svg((right - left) * sx + 2 * pad, (high - low) * sy + 2 * pad, parts)


# ---------------------------------------------------------------- 도형

IN_MM = {"mm": 1, "cm": 10, "m": 1000, "km": 1_000_000}

def _names(joined: str, points: dict) -> list[str]:
    """"AB"나 "A'B"를 점 이름으로 나눈다."""
    found = re.findall(r"[A-Za-z가-힣]['′]?\d?", joined)
    if "".join(found) != joined or set(found) - set(points):
        raise FillError(f"그림의 도형에 없는 점임: {joined}")
    return found


def _written(words: str) -> tuple[float, str] | None:
    """길이로 적은 글의 (값, 단위). "4", "2√3", "3 cm", "√5". 문자이면 None."""
    match = re.fullmatch(r"(\d+(?:\.\d+)?)?(?:√(\d+))?\s*(cm|m|km|mm)?", words.strip())
    return (float(match[1] or 1) * math.sqrt(float(match[2] or 1)), match[3] or "") if match and (match[1] or match[2]) else None


def _written_lengths(lengths: dict) -> dict[str, float]:
    """적은 길이들을 한 단위로. 단위가 한 가지면 안 적은 것도 그 단위로 본다. 여럿이면 안 적은 것은 무엇인지 알 수 없어 막는다."""
    read = {joined: found for joined, words in lengths.items() if (found := _written(str(words)))}
    units = {unit for _, unit in read.values() if unit}
    if len(units) < 2:
        return {joined: value for joined, (value, _) in read.items()}
    if bare := [joined for joined, (_, unit) in read.items() if not unit]:
        raise FillError(f"그림의 길이에 단위가 섞여 있음. 선분 {', '.join(bare)}에도 단위를 적어 주세요")
    return {joined: value * IN_MM[unit] for joined, (value, unit) in read.items()}


def angle_at(points: dict, joined: str) -> float:
    """∠ABC의 크기(도)."""
    a, b, c = ([value_of(one) for one in points[name]] for name in _names(joined, points))
    way = [math.atan2(one[1] - b[1], one[0] - b[0]) for one in (a, c)]
    turn = abs(math.degrees(way[0] - way[1])) % 360
    return min(turn, 360 - turn)


def shape_problems(draw: dict) -> list[str]:
    """적은 길이와 각이 그린 좌표와 다른 곳."""
    points, wrong = {name: [value_of(one) for one in spot] for name, spot in draw["points"].items()}, []
    ratios = {}
    for joined, value in _written_lengths(draw.get("lengths", {})).items():
        a, b = _names(joined, points)
        long = math.dist(points[a], points[b])
        if value and long:
            ratios[joined] = value / long
        elif value or long:          # 길이가 있는 선분에 0을 적었거나, 겹친 두 점에 길이를 적음
            wrong.append(f"선분 {joined}")
    base = next(iter(ratios.values()), 1)
    wrong += [f"선분 {joined}" for joined, ratio in ratios.items() if abs(ratio / base - 1) > NEAR]
    for joined, words in draw.get("angles", {}).items():
        match = re.fullmatch(r"(\d+(?:\.\d+)?)°", str(words).strip())
        if match and abs(float(match[1]) - angle_at(points, joined)) > NEAR_ANGLE:
            wrong.append(f"각 {joined}")
    return wrong + [f"직각 {joined}" for joined in draw.get("right", []) if abs(angle_at(points, joined) - 90) > NEAR_ANGLE]


def _shape(draw: dict, where: str) -> str:
    raw = {name: tuple(value_of(one) for one in spot) for name, spot in draw["points"].items()}
    if not draw.get("free") and (wrong := shape_problems(draw)):
        raise FillError(f"{where}: 적은 크기가 그린 그림과 다름: {', '.join(wrong)}. 좌표나 적은 값을 고쳐 주세요. 일부러 다르게 그리면 free를 true로 적고 문두에 밝힙니다")
    circles = [(raw[name], value_of(radius)) for name, radius in draw.get("circles", [])]
    xs = [x for x, _ in raw.values()] + [c[0] + way * r for c, r in circles for way in (-1, 1)]
    ys = [y for _, y in raw.values()] + [c[1] + way * r for c, r in circles for way in (-1, 1)]
    scale = min(SHAPE[0] / max(1e-9, max(xs) - min(xs)), SHAPE[1] / max(1e-9, max(ys) - min(ys)))
    pad = 22

    def at(spot) -> tuple[float, float]:
        return pad + (spot[0] - min(xs)) * scale, pad + (max(ys) - spot[1]) * scale

    points = {name: at(spot) for name, spot in raw.items()}
    middle = (sum(x for x, _ in points.values()) / len(points), sum(y for _, y in points.values()) / len(points))
    parts = [_path([points[name] for name in _names(joined, points)], "#dcdcdc", 0, True) for joined in draw.get("fill", [])]
    parts += [f'<circle cx="{_n(at(c)[0])}" cy="{_n(at(c)[1])}" r="{_n(r * scale)}" fill="none" stroke="#000" stroke-width="1.2"/>' for c, r in circles]
    for center, first, last in draw.get("arcs", []):
        c, a, b = raw[center], raw[first], raw[last]
        start, end = (math.atan2(one[1] - c[1], one[0] - c[0]) for one in (a, b))
        end += 2 * math.pi if end <= start else 0
        radius = math.dist(c, a)
        parts.append(_path([at((c[0] + radius * math.cos(start + (end - start) * i / 40), c[1] + radius * math.sin(start + (end - start) * i / 40))) for i in range(41)]))
    for name, dash in (("lines", False), ("dashed", True)):
        for joined in draw.get(name, []):
            chain = [points[one] for one in _names(joined, points)]
            parts += [_line(a, b, 0.8 if dash else 1.2, dash) for a, b in zip(chain, chain[1:])]
    for joined in draw.get("right", []):
        a, b, c = (points[one] for one in _names(joined, points))
        ways = [((p[0] - b[0]) / math.dist(p, b) * 7, (p[1] - b[1]) / math.dist(p, b) * 7) for p in (a, c)]
        parts.append(_path([(b[0] + ways[0][0], b[1] + ways[0][1]), (b[0] + ways[0][0] + ways[1][0], b[1] + ways[0][1] + ways[1][1]), (b[0] + ways[1][0], b[1] + ways[1][1])], width=0.8))
    for joined, words in draw.get("angles", {}).items():
        a, b, c = (points[one] for one in _names(joined, points))
        start, end = (math.atan2(p[1] - b[1], p[0] - b[0]) for p in (a, c))
        turn = (end - start + math.pi) % (2 * math.pi) - math.pi
        parts.append(_path([(b[0] + 13 * math.cos(start + turn * i / 12), b[1] + 13 * math.sin(start + turn * i / 12)) for i in range(13)], width=0.8))
        parts.append(_text((b[0] + 27 * math.cos(start + turn / 2), b[1] + 24 * math.sin(start + turn / 2)), words))
    for joined, words in draw.get("lengths", {}).items():
        a, b = (points[one] for one in _names(joined, points))
        half, long = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), math.dist(a, b)
        out = ((b[1] - a[1]) / long, (a[0] - b[0]) / long)
        if (half[0] - middle[0]) * out[0] + (half[1] - middle[1]) * out[1] < 0:
            out = (-out[0], -out[1])
        parts.append(_beside(half, words, out, 5))
    hidden = set(draw.get("hide", []))
    for name, spot in points.items():
        if name in hidden:
            continue
        long = math.dist(spot, middle) or 1
        way = SIDES[draw["place"][name]] if name in draw.get("place", {}) else ((spot[0] - middle[0]) / long, (spot[1] - middle[1]) / long)
        parts.append(_beside(spot, name, way, 5))
        if any(spot == at(c) for c, _ in circles):
            parts.append(_dot(spot, 1.6))
    parts += [_text(at((value_of(x), value_of(y))), words) for x, y, words in draw.get("texts", [])]
    return _svg((max(xs) - min(xs)) * scale + 2 * pad, (max(ys) - min(ys)) * scale + 2 * pad, parts)


# ---------------------------------------------------------------- 벤 다이어그램, 순서도, 쌓기

def _venn(draw: dict, where: str) -> str:
    sets, regions = draw["sets"], {"".join(sorted(name)): words for name, words in draw.get("regions", {}).items()}
    centers = {1: [(110, 72)], 2: [(84, 72), (136, 72)], 3: [(84, 62), (136, 62), (110, 106)]}.get(len(sets))
    if not centers or any(len(name) != 1 for name in sets):
        raise FillError(f"{where}: 벤의 sets는 한 글자 이름 1~3개여야 함")
    tall, radius = (168 if len(sets) == 3 else 144), 44
    spots = {1: {(0,): (110, 72)}, 2: {(0,): (64, 72), (0, 1): (110, 72), (1,): (156, 72)},
             3: {(0,): (62, 50), (1,): (158, 50), (2,): (110, 132), (0, 1): (110, 46), (0, 2): (82, 90), (1, 2): (138, 90), (0, 1, 2): (110, 78)}}[len(sets)]
    known = {"".join(sorted(sets[i] for i in key)): spot for key, spot in spots.items()} | {"": (204, tall - 14)}
    if set(regions) - set(known):
        raise FillError(f"{where}: 벤의 regions에 없는 자리가 있음: {', '.join(set(regions) - set(known))}")
    parts = [f'<rect x="2" y="2" width="216" height="{tall - 4}" fill="none" stroke="#000"/>'] if draw.get("whole") else []
    parts += [f'<circle cx="{x}" cy="{y}" r="{radius}" fill="none" stroke="#000" stroke-width="1.2"/>' for x, y in centers]
    names = {1: [(72, 34)], 2: [(48, 32), (172, 32)], 3: [(44, 22), (176, 22), (64, 142)]}[len(sets)]
    parts += [_text(spot, name) for spot, name in zip(names, sets)] + ([_text((14, 14), draw["whole"])] if draw.get("whole") else [])
    return _svg(220, tall, parts + [_text(known[name], words) for name, words in regions.items()])


def _flow(draw: dict, where: str) -> str:
    steps, high, gap = draw["steps"], 24, 18
    order = [one[0] for one in steps]
    if len(set(order)) != len(order) or any(one[1] not in ("시작", "끝", "처리", "판단", "입출력") for one in steps) or any({a, b} - set(order) for a, b, *_ in draw["links"]):
        raise FillError(f"{where}: 순서도의 steps는 [이름, 시작|처리|판단|입출력|끝, 글], links는 [이름, 이름, 글]이어야 함")
    widths = {one[0]: max(70, _wide(one[2]) + (54 if one[1] == "판단" else 26 if one[1] == "입출력" else 18)) for one in steps}
    highs = {one[0]: high + (14 if one[1] == "판단" else 0) for one in steps}
    aside = [link for link in draw["links"] if order.index(link[1]) != order.index(link[0]) + 1]
    side = 14 + 16 * max((sum(order.index(a) > order.index(b) for a, b, *_ in aside), sum(order.index(a) < order.index(b) for a, b, *_ in aside), 1))
    middle, y, tops = side + 16 + max(widths.values()) / 2, 4.0, {}
    parts = []
    for name, shape, words in steps:
        w, h = widths[name], highs[name]
        tops[name], x = y, middle - w / 2
        if shape in ("시작", "끝"):
            parts.append(f'<rect x="{_n(x)}" y="{_n(y)}" width="{_n(w)}" height="{h}" rx="{h / 2}" fill="#fff" stroke="#000"/>')
        elif shape == "처리":
            parts.append(f'<rect x="{_n(x)}" y="{_n(y)}" width="{_n(w)}" height="{h}" fill="#fff" stroke="#000"/>')
        elif shape == "판단":
            parts.append(_path([(middle, y), (x + w, y + h / 2), (middle, y + h), (x, y + h / 2)], "#fff", 1, True))
        else:
            parts.append(_path([(x + 10, y), (x + w, y), (x + w - 10, y + h), (x, y + h)], "#fff", 1, True))
        parts.append(_text((middle, y + h / 2), words, size=10))
        y += h + gap
    lanes = {-1: 0, 1: 0}
    for a, b, *said in draw["links"]:
        first, second = order.index(a), order.index(b)
        if second == first + 1:
            parts.append(_line((middle, tops[a] + highs[a]), (middle, tops[b] - 1), arrow=True))
            parts += [_text((middle + 5, tops[a] + highs[a] + gap / 2 - 1), said[0], "start", 10)] if said else []
            continue
        way = 1 if second > first else -1          # 앞으로 건너뛰면 오른쪽, 되돌아가면 왼쪽
        lanes[way] += 1
        lane = middle + way * (max(widths.values()) / 2 + 2 + 14 * lanes[way])
        start, end = (middle + way * widths[a] / 2, tops[a] + highs[a] / 2), (middle + way * widths[b] / 2 + way, tops[b] + highs[b] / 2)
        parts += [_line(start, (lane, start[1])), _line((lane, start[1]), (lane, end[1])), _line((lane, end[1]), end, arrow=True)]
        parts += [_text((start[0] + way * 4, start[1] - 7 * way), said[0], "start" if way > 0 else "end", 10)] if said else []
    return _svg(2 * middle, y - gap + 4, parts)


def views_of(heights: list[list[int]]) -> dict[str, list[list[int]]]:
    """쌓은 모양의 앞·옆·위 모습. 1은 보이는 칸이고 첫 줄이 맨 위(평면도는 맨 뒤)다."""
    top = max(max(row) for row in heights)

    def tower(line: list[int]) -> list[list[int]]:
        return [[int(one >= level) for one in line] for level in range(top, 0, -1)]

    return {"평면도": [[int(one > 0) for one in row] for row in heights], "정면도": tower([max(column) for column in zip(*heights)]),
            "우측면도": tower([max(row) for row in reversed(heights)])}


def _blocks(draw: dict, where: str) -> str:
    heights, views = draw["heights"], draw.get("views", ["입체"])
    if not heights or len({len(row) for row in heights}) != 1 or not all(type(one) is int and 0 <= one <= 5 for row in heights for one in row) or not any(map(any, heights)):
        raise FillError(f"{where}: 쌓기의 heights는 칸 수가 같은 줄들이고 칸마다 0~5여야 함")
    flat, parts, left, bottom, cell = views_of(heights), [], 6.0, 0.0, 15
    if set(views) - {"입체", *flat}:
        raise FillError(f"{where}: 쌓기의 views는 입체, 평면도, 정면도, 우측면도 가운데서 고름")
    deep, wide, top = len(heights), len(heights[0]), max(map(max, heights))
    tall = max([(deep + wide) * 8 + top * 16 if "입체" in views else 0] + [len(flat[one]) * cell for one in views if one in flat]) + 6
    if set(views) == set(flat):                  # 세 방향 그림만 있으면 제3각법 자리: 평면도는 정면도 위, 우측면도는 정면도 오른쪽
        return _three_views(flat, cell)
    for view in views:
        if view == "입체":
            middle, floor = left + deep * 14, tall - (deep + wide) * 8

            def spot(x, y, z, middle=middle, floor=floor) -> tuple[float, float]:
                return middle + (x - y) * 14, floor + (x + y) * 8 - z * 16

            for y, row in enumerate(heights):
                for x, count in enumerate(row):
                    for z in range(count):
                        faces = (([(x, y, z + 1), (x + 1, y, z + 1), (x + 1, y + 1, z + 1), (x, y + 1, z + 1)], "#ffffff"),
                                 ([(x, y + 1, z + 1), (x + 1, y + 1, z + 1), (x + 1, y + 1, z), (x, y + 1, z)], "#d8d8d8"),
                                 ([(x + 1, y, z + 1), (x + 1, y + 1, z + 1), (x + 1, y + 1, z), (x + 1, y, z)], "#aaaaaa"))
                        parts += [_path([spot(*one) for one in corners], shade, 0.9, True) for corners, shade in faces]
            width = (deep + wide) * 14
            parts.append(_text((spot(wide / 2, deep, 0)[0] - 14, tall - 2), "앞"))
        else:
            grid, width = flat[view], len(flat[view][0]) * cell
            for r, row in enumerate(grid):
                parts += [f'<rect x="{_n(left + c * cell)}" y="{_n(tall - (len(grid) - r) * cell)}" width="{cell}" height="{cell}" fill="#fff" stroke="#000"/>' for c, one in enumerate(row) if one]
        if len(views) > 1:
            parts.append(_text((left + max(width, 0) / 2, tall + 14), view))
        left, bottom = left + max(width, 44) + 22, tall + (24 if len(views) > 1 else 8)
    return _svg(left - 16, bottom, parts)


def _three_views(flat: dict, cell: int) -> str:
    column = max(len(flat["정면도"][0]) * cell, 44)
    upper = 6 + len(flat["평면도"]) * cell
    lower = upper + 26 + len(flat["정면도"]) * cell
    parts = []
    for view, left, room, floor in (("평면도", 6, column, upper), ("정면도", 6, column, lower), ("우측면도", column + 32, max(len(flat["우측면도"][0]) * cell, 48), lower)):
        grid = flat[view]
        start = left + (room - len(grid[0]) * cell) / 2
        parts += [f'<rect x="{_n(start + c * cell)}" y="{_n(floor - (len(grid) - r) * cell)}" width="{cell}" height="{cell}" fill="#fff" stroke="#000"/>'
                  for r, row in enumerate(grid) for c, one in enumerate(row) if one]
        parts.append(_text((left + room / 2, floor + 12), view))
    return _svg(column + 32 + max(len(flat["우측면도"][0]) * cell, 48) + 6, lower + 22, parts)


# ---------------------------------------------------------------- 짧은 악보

LETTERS = "CDEFGAB"
CLEF = ("M4.2 13.6C2.2 13.6 1.6 11 3.4 10C5 9.2 6.4 10.6 5.9 12.2C5.2 14.6 1.2 14.4 .3 11.2C-.6 7.6 2.6 5 4.8 2.6C7 .2 7.6 -2.4 6.8 -5.2C6.4 -6.6 5.4 -6.4 4.8 -5C3.8 -2.6 4.4 .4 5 3.4"
        "L7.2 15.6C7.8 18.8 5.8 20.2 4 19.6C2.4 19 2.4 17 3.8 16.8")


def beats(length: str) -> float:
    """음표 길이를 온음표에 견준 몫. 점이 붙으면 반을 더한다."""
    return 1 / int(length.rstrip(".")) * (1.5 if length.endswith(".") else 1)


def _score(draw: dict, where: str) -> str:
    match = re.fullmatch(r"([2-9])/([248])", str(draw.get("time", "")))
    bars = [[one.split() for one in bar.split(";") if one.strip()] for bar in ";".join(draw["notes"]).split("|")]
    if not match or not 1 <= len(bars) <= MAX_BARS:
        raise FillError(f"{where}: 악보는 박자(3/4 꼴)와 {MAX_BARS}마디까지의 음을 적음. 긴 악보는 그리지 못하니 교사가 준 악보 그림을 picture로 넣어 주세요")
    parts, x, top, gap, count = [], 43.0, 30.0, 6.0, 0
    for number, bar in enumerate(bars, 1):
        if any(len(one) != 2 or not re.fullmatch(r"r|[A-G][#b]?[3-6]", one[0]) or not re.fullmatch(r"[1248]\.?", one[1]) for one in bar):
            raise FillError(f"{where}: 악보의 음은 \"G4 4\", \"r 4\" 꼴이어야 함 ({number}째 마디)")
        if abs(sum(beats(one[1]) for one in bar) - int(match[1]) / int(match[2])) > 1e-9:
            raise FillError(f"{where}: 악보 {number}째 마디의 길이가 {draw['time']}와 다름")
    names = {int(key): value for key, value in draw.get("names", {}).items()}
    bottom = top + 4 * gap
    for number, bar in enumerate(bars, 1):
        for pitch, length in bar:
            x += 11
            if pitch == "r":
                parts += _rest(x, top, gap, length.rstrip("."))
                level = top
            else:
                place = LETTERS.index(pitch[0]) + 7 * int(pitch[-1]) - (LETTERS.index("E") + 28)          # 맨 아랫줄(E4)에서 몇 칸 위인가
                level = bottom - place * gap / 2
                parts += [_line((x - 7, bottom + i * gap), (x + 7, bottom + i * gap), 0.8) for i in range(1, -place // 2 + 1)]
                parts += [_line((x - 7, top - i * gap), (x + 7, top - i * gap), 0.8) for i in range(1, (place - 8) // 2 + 1)]
                full = length.rstrip(".") in ("4", "8")
                parts.append(f'<ellipse cx="{_n(x)}" cy="{_n(level)}" rx="3.8" ry="2.7" fill="{"#000" if full else "#fff"}" stroke="#000" stroke-width="1.2"/>')
                if not length.startswith("1"):
                    up = place < 4
                    stem, end = (x + 3.6 if up else x - 3.6), level + (-20 if up else 20)
                    parts.append(_line((stem, level), (stem, end), 1.1))
                    if length.startswith("8"):
                        parts.append(_path([(stem, end), (stem + 2, end + (5 if up else -5)), (stem + 6, end + (9 if up else -9)), (stem + 5, end + (14 if up else -14))], width=1.6))
                parts += _sign(x - 9, level, pitch[1]) if pitch[1] in "#b" else []
            if length.endswith("."):
                parts.append(_dot((x + 7.5, level - 2), 1))
            if count in names:
                parts.append(_text((x, bottom + 28), names[count]))
            count += 1
            x += 5 + 17 * beats(length) ** 0.5          # 촘촘해야 같은 너비에서 오선이 크게 찍힌다
        x += 3
        parts.append(_line((x, top), (x, bottom), 1))
        x += 3
    if draw.get("end", True):
        parts.append(_line((x, top), (x, bottom), 2.4))
    staff = [_line((4, top + i * gap), (x, top + i * gap), 0.6) for i in range(5)]
    clef = f'<g transform="translate(8 {top}) scale(1.35)"><path d="{CLEF}" fill="none" stroke="#000" stroke-width="1.3"/></g>'
    time = [_text((34, top + gap), match[1], size=13, bold=True), _text((34, top + 3 * gap), match[2], size=13, bold=True)]
    return _svg(x + 6, bottom + (38 if names else 24), staff + [clef] + time + parts)


def _rest(x: float, top: float, gap: float, length: str) -> list[str]:
    if length in ("1", "2"):
        level = top + gap if length == "1" else top + 2 * gap - 3
        return [f'<rect x="{_n(x - 4)}" y="{_n(level)}" width="8" height="3" fill="#000" stroke="none"/>']
    if length == "4":
        return [_path([(x - 2, top + 3), (x + 3, top + 9), (x - 1.5, top + 13), (x + 3, top + 18)], width=2), _path([(x + 3, top + 18), (x - 2, top + 17), (x + 1, top + 22)], width=1.3)]
    return [_dot((x - 2, top + 8), 1.5), _path([(x - 2, top + 9.5), (x + 3, top + 8), (x - 1, top + 19)], width=1.2)]


def _sign(x: float, y: float, sign: str) -> list[str]:
    if sign == "#":
        return [_line((x - 1.4, y - 6), (x - 1.4, y + 6), 0.8), _line((x + 1.4, y - 7), (x + 1.4, y + 5), 0.8), _line((x - 3, y - 1.4), (x + 3, y - 3), 1.6), _line((x - 3, y + 3), (x + 3, y + 1.4), 1.6)]
    return [_line((x - 2, y - 9), (x - 2, y + 4), 0.9), f'<path d="M{_n(x - 2)} {_n(y - 1)}Q{_n(x + 4)} {_n(y - 4)} {_n(x + 2)} {_n(y)}L{_n(x - 2)} {_n(y + 4)}" fill="none" stroke="#000" stroke-width="1.2"/>']


MAKERS = {"좌표": _plane, "도형": _shape, "벤": _venn, "순서도": _flow, "쌓기": _blocks, "악보": _score}


def draw_svg(draw: object, where: str) -> str:
    """draw 지시를 SVG 글로 바꾼다."""
    kind = draw.get("kind") if isinstance(draw, dict) else None
    if kind not in MAKERS:
        raise FillError(f"{where}: figure의 draw는 kind가 {', '.join(MAKERS)} 가운데 하나여야 함")
    if unknown := set(draw) - KEYS[kind] - {"kind"}:
        raise FillError(f"{where}: {kind} 그림에 모르는 칸: {', '.join(sorted(unknown))}. 쓸 수 있는 칸: {', '.join(sorted(KEYS[kind]))}")
    try:
        return MAKERS[kind](draw, where)
    except FillError as error:
        raise FillError(str(error) if str(error).startswith(where) else f"{where}: {error}") from None
    except (KeyError, TypeError, ValueError, IndexError, ZeroDivisionError, AttributeError) as error:
        raise FillError(f"{where}: {kind} 그림의 값을 읽지 못함 ({error.__class__.__name__}: {error}). 꼴은 fill_exam_draw.py 위쪽에 있음") from None

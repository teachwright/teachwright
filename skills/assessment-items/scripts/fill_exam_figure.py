"""fill_exam.py의 직접 그린 그림(figure): 실험 장치, 모식도, 연표, 지도. 표준 라이브러리만 쓴다.

SVG로 적은 그림을 읽어 한글 도형(선, 다각형, 원, 글상자)의 묶음으로 바꾼다. 그림 파일이 아니라서 교사가 한글에서 글자와 선을 고칠 수 있다.

    "figure": {"svg": "장치.svg", "width_mm": 80, "caption": "(가)"}          파일 (상대 경로는 지시 파일의 폴더부터 찾는다)
    "figure": {"svg": "<svg viewBox=\\"0 0 300 140\\">…</svg>"}                지시에 바로 적기
    "figure": {"draw": {"kind": "좌표", …}}                                   값으로 그리기: 좌표평면, 도형, 벤, 순서도, 쌓기, 악보 (fill_exam_draw.py)
    "figure": [{…}, {…}]                                                      나란히 두 개

- 쓸 수 있는 것: g, line, polyline, polygon, path, rect, circle, ellipse, text. transform은 translate, scale, rotate, matrix.
- 칠과 선: fill, stroke, stroke-width, stroke-dasharray, marker-start와 marker-end(화살표). 색은 같은 밝기의 회색이 된다.
- 글: text 하나가 한 줄이다. font-size, font-weight, text-anchor를 읽는다. 기울인 글은 넣지 못한다.
- 모르는 것이나 숨긴 것(display, visibility, opacity, 흰 글)이 있으면 빼고 그리지 않고 까닭을 알린다.
"""

from __future__ import annotations

import math
import re
import unicodedata
import xml.etree.ElementTree as ET
from dataclasses import dataclass, replace
from pathlib import Path

from fill_exam_draw import draw_svg
from fill_exam_graph import CHAR_LIST, MIN_TEXT, SLACK, _head, group_run
from fill_exam_media import CELL_MARGIN, MM, TABLE_SIDE
from fill_exam_parse import CIRCLED, _text_width
from fill_hwpx import FillError
from make_hwpx_text import _xml_text

FIGURE_KEYS = {"svg", "draw", "width_mm", "caption"}
DRAW_UNIT = 0.273                      # 값으로 그린 그림에서 그림 단위 하나의 너비 (mm). 글이 8pt쯤 된다
NUMBER = r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?"
TOKEN = re.compile(rf"([MmLlHhVvCcSsQqTtAaZz])|({NUMBER})")
ARGS = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "S": 4, "Q": 4, "T": 2, "A": 7, "Z": 0}
TRANSFORM = re.compile(r"(\w+)\s*\(([^)]*)\)")
SKIPPED = {"defs", "title", "desc", "metadata", "marker"}
UNSEEN = {"display": ("none",), "visibility": ("hidden", "collapse")}          # 숨기는 칸과 값. 한글 도형에는 숨김이 없다
CUT_AWAY = ("clip-path", "mask", "filter")                                    # 일부를 가리거나 흐리게 한다
SEE_THROUGH = ("opacity", "fill-opacity", "stroke-opacity")
PALE_TEXT = 0xE0                        # 이보다 밝은 글은 안 보이게 적은 글로 본다. 글은 늘 검게 찍힌다
TINY_TEXT, TINY_SHARE = 1, 0.4          # 이보다 작은 글은 보이지 않는다. 첨자는 둘레 글의 절반쯤이다
INHERITED = ("fill", "stroke", "stroke-width", "stroke-dasharray", "font-size", "font-weight", "text-anchor")
NAMED = {"black": "#000000", "white": "#FFFFFF", "gray": "#808080", "grey": "#808080", "lightgray": "#D3D3D3", "lightgrey": "#D3D3D3"}
CURVE_STEPS = 14                       # 곡선 하나를 나누는 선분 수
ARROW = (2.6, 7.0)                     # 화살촉의 반 너비와 길이 (그림 단위)
MIN_FONT = 700                         # 이보다 작은 글(7pt)은 인쇄하면 읽기 어렵다
SYMBOL_MORE = 0.65                     # _text_width가 0.35em으로 세는 기호에 더할 몫
THIN_SIGNS = {" ": 0.25, **dict.fromkeys("<>=+*/%&#@~^_|{}[]", 0.35)}          # _text_width가 실제보다 좁게 세는 글자에 더할 몫
MIN_LINE = 20                          # 가장 가는 선 (HWPUNIT)
BOLD_WIDE = 1.08                       # 굵은 글이 더 차지하는 너비
SPILL = 1                              # 선 굵기 때문에 그림 밖으로 나가도 되는 몫 (mm)
OVERLAP = 100                          # 글 둘이 이만큼(1pt) 넘게 겹치면 막는다
MAX_FIGURES = 3
MIN_WIDTH_MM, MAX_WIDTH_MM = 15, 180
MIN_ROW = 1000
ALIGNS = {"start": "LEFT", "middle": "CENTER", "end": "RIGHT"}
IDENTITY = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)


@dataclass(frozen=True)
class Stroke:
    fill: str = "#000000"
    line: str = ""
    width: float = 1.0
    dash: bool = False


@dataclass(frozen=True)
class Part:
    kind: str                          # poly, ellipse, text
    points: tuple = ()                 # poly의 점, ellipse의 네모 두 모서리, text의 기준점
    closed: bool = False
    look: Stroke = Stroke()
    text: str = ""
    size: float = 10.0
    bold: bool = False
    anchor: str = "start"


def _gray(value: str, where: str) -> str:
    value = NAMED.get(value.strip().lower(), value.strip())
    if value.lower() in ("none", "transparent"):
        return ""
    if re.fullmatch(r"#[0-9A-Fa-f]{3}", value):
        value = "#" + "".join(one * 2 for one in value[1:])
    if not re.fullmatch(r"#[0-9A-Fa-f]{6}", value):
        raise FillError(f"{where}: 그림의 색은 #RRGGBB, black, white, gray, none으로 적음: {value}")
    red, green, blue = (int(value[at:at + 2], 16) for at in (1, 3, 5))
    return "#" + f"{round(0.299 * red + 0.587 * green + 0.114 * blue):02X}" * 3


def _refuse_unseen(own: dict, where: str) -> None:
    """숨긴 것과 비치는 것. 그대로 그리면 숨긴 글이 학생용에 찍히므로 막는다."""
    if hidden := next((name for name, values in UNSEEN.items() if own.get(name, "").lower() in values), None):
        raise FillError(f"{where}: 그림에 숨긴 것({hidden})이 있음. 한글에서는 숨기지 못하고 그대로 찍히니 그림에서 지워 주세요")
    if cut := next((name for name in CUT_AWAY if own.get(name, "none").lower() != "none"), None):
        raise FillError(f"{where}: 그림에 가려서 안 보이는 것({cut})이 있음. 한글에서는 가려지지 않고 그대로 찍히니 {cut}을 빼고 보일 것만 그려 주세요")
    for name in SEE_THROUGH:
        if name in own and not re.fullmatch(r"\+?(?:1(?:\.0*)?|100(?:\.0*)?%)", own[name]):
            raise FillError(f"{where}: 그림에 비치는 것이나 안 보이는 것({name})이 있음. 한글에서는 비치지 않고 그대로 찍히니 지우거나 색을 회색으로 적어 주세요")


def _refuse_pale(words: str, fill: str, where: str) -> None:
    if not fill or int(fill[1:3], 16) >= PALE_TEXT:
        raise FillError(f"{where}: 그림에 안 보이는 글이 있음: {words}. 글은 늘 검게 찍히니, 보일 글이면 바탕을 밝게 하고 fill을 검은색으로 적고, 아니면 지워 주세요")


def _own(node) -> dict:
    """요소에 적은 칸. style에 적은 것이 앞선다."""
    own = {**node.attrib, **dict(one.split(":", 1) for one in node.get("style", "").split(";") if ":" in one)}
    return {key.strip(): value.strip() for key, value in own.items()}


def _refuse_tiny(size: str, words: str, where: str, base: float = 0) -> None:
    """읽을 수 없게 작은 글은 숨긴 글이다. 조각은 한 글로 합치며 크게 찍히므로 둘레 글과도 견준다."""
    found = re.match(rf"\s*({NUMBER})\s*(em|%)?", size)
    if not found or not words.strip():
        return
    value = float(found[1]) * ({"em": base, "%": base / 100}.get(found[2], 1) if base else 1)
    if value < max(TINY_TEXT, base * TINY_SHARE):
        raise FillError(f"{where}: 그림에 안 보이게 작은 글이 있음: {words.strip()}. 글 크기를 살려 찍지 못하니 보일 글이면 키우고, 아니면 지워 주세요")


def _check_pieces(text, where: str, size: float) -> None:
    """글 안의 조각(tspan). 한 글로 합치므로 숨긴 조각이 섞이지 않게 하나씩 본다."""
    for piece in list(text.iter())[1:]:
        tag = piece.tag.rsplit("}", 1)[-1] if isinstance(piece.tag, str) else "주석"
        if tag != "tspan":
            raise FillError(f"{where}: 그림의 글 안에 쓸 수 없는 것임: <{tag}>")
        own = _own(piece)
        _refuse_unseen(own, where)
        _refuse_tiny(own.get("font-size", ""), "".join(piece.itertext()), where, size)
        if "fill" in own:
            _refuse_pale("".join(piece.itertext()), _gray(own["fill"], where), where)


def _joined(outer: tuple, inner: tuple) -> tuple:
    a, b, c, d, e, f = outer
    g, h, i, j, k, m = inner
    return (a * g + c * h, b * g + d * h, a * i + c * j, b * i + d * j, a * k + c * m + e, b * k + d * m + f)


def _matrix(text: str, where: str) -> tuple:
    made = IDENTITY
    for name, body in TRANSFORM.findall(text):
        n = [float(one) for one in re.findall(NUMBER, body)]
        if name == "translate":
            one = (1, 0, 0, 1, n[0], n[1] if len(n) > 1 else 0)
        elif name == "scale":
            one = (n[0], 0, 0, n[1] if len(n) > 1 else n[0], 0, 0)
        elif name == "rotate":
            c, s = math.cos(math.radians(n[0])), math.sin(math.radians(n[0]))
            x, y = (n[1], n[2]) if len(n) > 2 else (0, 0)
            one = (c, s, -s, c, x - c * x + s * y, y - s * x - c * y)
        elif name == "matrix":
            one = tuple(n)
        else:
            raise FillError(f"{where}: 그림에서 쓸 수 없는 transform임: {name}")
        made = _joined(made, one)
    return made


def _at(matrix: tuple, x: float, y: float) -> tuple[float, float]:
    a, b, c, d, e, f = matrix
    return a * x + c * y + e, b * x + d * y + f


def _arc(start, rx, ry, turn, large, sweep, end) -> list:
    """SVG 원호를 점으로 (SVG 1.1 부록 F.6)."""
    (x1, y1), (x2, y2) = start, end
    if not rx or not ry or start == end:
        return [end]
    rx, ry, phi = abs(rx), abs(ry), math.radians(turn)
    c, s = math.cos(phi), math.sin(phi)
    dx, dy = (x1 - x2) / 2, (y1 - y2) / 2
    px, py = c * dx + s * dy, -s * dx + c * dy
    grow = px * px / rx ** 2 + py * py / ry ** 2
    if grow > 1:
        rx, ry = rx * math.sqrt(grow), ry * math.sqrt(grow)
    under = rx ** 2 * py ** 2 + ry ** 2 * px ** 2
    k = math.sqrt(max(0.0, (rx ** 2 * ry ** 2 - under) / under)) * (-1 if bool(large) == bool(sweep) else 1)
    qx, qy = k * rx * py / ry, -k * ry * px / rx
    cx, cy = c * qx - s * qy + (x1 + x2) / 2, s * qx + c * qy + (y1 + y2) / 2
    first = math.atan2((py - qy) / ry, (px - qx) / rx)
    span = math.atan2((-py - qy) / ry, (-px - qx) / rx) - first
    if sweep and span < 0:
        span += 2 * math.pi
    if not sweep and span > 0:
        span -= 2 * math.pi
    steps = max(4, math.ceil(abs(span) / (math.pi / CURVE_STEPS)))
    made = [(cx + rx * math.cos(first + span * i / steps) * c - ry * math.sin(first + span * i / steps) * s,
             cy + rx * math.cos(first + span * i / steps) * s + ry * math.sin(first + span * i / steps) * c) for i in range(1, steps + 1)]
    return [*made[:-1], end]


def _bezier(points: list) -> list:
    made = []
    for i in range(1, CURVE_STEPS + 1):
        t, row = i / CURVE_STEPS, points
        while len(row) > 1:
            row = [((1 - t) * a[0] + t * b[0], (1 - t) * a[1] + t * b[1]) for a, b in zip(row, row[1:])]
        made.append(row[0])
    return made


def _path(text: str, where: str) -> list[tuple[list, bool]]:
    """path의 d를 (점들, 닫힘)의 목록으로."""
    if TOKEN.sub("", text).replace(",", "").strip():
        raise FillError(f"{where}: 그림의 path를 읽지 못함: {text[:40]}")
    tokens = [m[1] or float(m[2]) for m in TOKEN.finditer(text)]
    shapes, points, at, command, before, control = [], [], 0, "", "", None
    here = start = (0.0, 0.0)
    while at < len(tokens):
        if isinstance(tokens[at], str):
            command, at = tokens[at], at + 1
        kind, relative = command.upper(), command.islower()
        need = ARGS.get(kind)
        n = tokens[at:at + need] if need is not None else []
        if need is None or len(n) < need or any(isinstance(one, str) for one in n):
            raise FillError(f"{where}: 그림의 path에 수가 모자람: {text[:40]}")
        at += need
        ox, oy = here if relative else (0.0, 0.0)
        if kind == "Z":
            shapes.append((points, True))
            points, here = [], start
        elif kind == "M":
            if len(points) > 1:
                shapes.append((points, False))
            here = start = (n[0] + ox, n[1] + oy)
            points, command = [here], "l" if relative else "L"
        else:
            points = points or [here]
            if kind == "H":
                new = [(n[0] + ox, here[1])]
            elif kind == "V":
                new = [(here[0], n[0] + oy)]
            elif kind == "A":
                new = _arc(here, n[0], n[1], n[2], n[3], n[4], (n[5] + ox, n[6] + oy))
            elif kind == "L":
                new = [(n[0] + ox, n[1] + oy)]
            else:
                pairs = [(n[i] + ox, n[i + 1] + oy) for i in range(0, need, 2)]
                if kind in "ST":
                    smooth = control and before in ("CS" if kind == "S" else "QT")
                    pairs = [(2 * here[0] - control[0], 2 * here[1] - control[1]) if smooth else here, *pairs]
                control, new = pairs[-2], _bezier([here, *pairs])
            points, here = [*points, *new], new[-1]
        before = kind
    if len(points) > 1:
        shapes.append((points, False))
    return shapes


def _arrow(tip: tuple, back: tuple, look: Stroke, scale: float) -> Part:
    length = math.dist(tip, back) or 1
    ux, uy = (tip[0] - back[0]) / length, (tip[1] - back[1]) / length
    half, long = (one * scale * max(1.0, look.width ** 0.5) for one in ARROW)
    foot = (tip[0] - ux * long, tip[1] - uy * long)
    return Part("poly", (tip, (foot[0] - uy * half, foot[1] + ux * half), (foot[0] + uy * half, foot[1] - ux * half)), True, Stroke(look.line))


def _shapes(node, tag: str, get, where: str) -> list[tuple[list, bool]]:
    v = lambda name: float(re.match(NUMBER, get(name, "0"))[0])          # noqa: E731
    if tag == "line":
        return [([(v("x1"), v("y1")), (v("x2"), v("y2"))], False)]
    if tag in ("polyline", "polygon"):
        n = [float(one) for one in re.findall(NUMBER, get("points", ""))]
        return [(list(zip(n[::2], n[1::2])), tag == "polygon")]
    if tag == "path":
        return _path(get("d", ""), where)
    x, y, w, h = v("x"), v("y"), v("width"), v("height")
    r = min(v("rx") or v("ry"), w / 2, h / 2)
    if not r:
        return [([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], True)]
    return _path(f"M{x + r} {y}H{x + w - r}A{r} {r} 0 0 1 {x + w} {y + r}V{y + h - r}A{r} {r} 0 0 1 {x + w - r} {y + h}"
                 f"H{x + r}A{r} {r} 0 0 1 {x} {y + h - r}V{y + r}A{r} {r} 0 0 1 {x + r} {y}Z", where)


def _walk(node, matrix: tuple, style: dict, where: str, out: list[Part]) -> None:
    tag = node.tag.rsplit("}", 1)[-1] if isinstance(node.tag, str) else "title"
    if tag in SKIPPED:
        return
    own = _own(node)
    _refuse_unseen(own, where)
    style = {**style, **{key: own[key] for key in INHERITED if key in own}}
    matrix = _joined(matrix, _matrix(own.get("transform", ""), where))
    if tag in ("svg", "g"):
        for child in node:
            _walk(child, matrix, style, where, out)
        return
    if tag not in ("line", "polyline", "polygon", "path", "rect", "circle", "ellipse", "text"):
        raise FillError(f"{where}: 그림에서 쓸 수 없는 것임: <{tag}>")
    scale = math.sqrt(abs(matrix[0] * matrix[3] - matrix[1] * matrix[2]))
    look = Stroke(_gray(style.get("fill", "#000000"), where), _gray(style.get("stroke", "none"), where),
                  float(re.match(NUMBER, style.get("stroke-width", "1"))[0]) * scale, style.get("stroke-dasharray", "none") != "none")
    if tag == "text":
        words = " ".join("".join(node.itertext()).split())
        _refuse_tiny(style.get("font-size", "10"), words, where)
        _check_pieces(node, where, float(re.match(NUMBER, style.get("font-size", "10"))[0]))
        if abs(matrix[1]) > 1e-6 or abs(matrix[2]) > 1e-6:
            raise FillError(f"{where}: 기울인 글은 그림에 넣지 못함: {words}")
        size = float(re.match(NUMBER, style.get("font-size", "10"))[0]) * scale
        spot = _at(matrix, float(own.get("x", 0)), float(own.get("y", 0)))
        if words:
            _refuse_pale(words, look.fill, where)
            out.append(Part("text", (spot,), text=words, size=size, bold=style.get("font-weight", "") in ("bold", "600", "700", "800", "900"),
                            anchor=style.get("text-anchor", "start")))
        return
    if tag in ("circle", "ellipse"):
        cx, cy, rx, ry = (float(own.get(name, 0)) for name in ("cx", "cy", "r" if tag == "circle" else "rx", "r" if tag == "circle" else "ry"))
        if abs(matrix[1]) < 1e-6 and abs(matrix[2]) < 1e-6:
            out.append(Part("ellipse", (_at(matrix, cx - rx, cy - ry), _at(matrix, cx + rx, cy + ry)), True, look))
            return
        shapes = _path(f"M{cx - rx} {cy}A{rx} {ry} 0 1 1 {cx + rx} {cy}A{rx} {ry} 0 1 1 {cx - rx} {cy}Z", where)
    else:
        shapes = _shapes(node, tag, own.get, where)
    for points, closed in shapes:
        if len(points) < 2:
            continue
        spots = tuple(_at(matrix, x, y) for x, y in points)
        out.append(Part("poly", spots, closed, look if tag != "line" else replace(look, fill="")))
        if look.line and own.get("marker-end", "none") != "none":
            out.append(_arrow(spots[-1], spots[-2], look, scale))
        if look.line and own.get("marker-start", "none") != "none":
            out.append(_arrow(spots[0], spots[1], look, scale))


def read_svg(text: str, where: str) -> tuple[float, float, list[Part]]:
    """SVG 글을 (너비, 높이, 조각들)로. 왼쪽 위가 (0, 0)이다."""
    if "<!DOCTYPE" in text or "<!ENTITY" in text:
        raise FillError(f"{where}: 그림에 DOCTYPE이나 ENTITY를 쓰지 않음")
    try:
        root = ET.fromstring(text)
    except ET.ParseError as error:
        raise FillError(f"{where}: 그림의 SVG를 읽지 못함: {error}") from None
    box = [float(one) for one in re.findall(NUMBER, root.get("viewBox", ""))]
    if root.tag.rsplit("}", 1)[-1] != "svg" or len(box) != 4 or box[2] <= 0 or box[3] <= 0:
        raise FillError(f'{where}: 그림은 <svg viewBox="0 0 너비 높이">로 시작함')
    out: list[Part] = []
    _walk(root, (1, 0, 0, 1, -box[0], -box[1]), {}, where, out)
    return box[2], box[3], out


# ---------------------------------------------------------------- 한글 도형

def _char(base: str, size: int, bold: bool):
    """글자 모양 base를 이 크기로 바꾼 글자 모양을 header에 더하는 일."""
    def add(header_xml: str) -> tuple[str, str]:
        found = re.search(rf'<hh:charPr id="{base}".*?</hh:charPr>', header_xml, re.S)
        if not found:
            raise FillError("양식 header.xml에서 글자 모양을 읽지 못해 그림을 만들지 못함")
        number = str(max(int(one) for one in re.findall(r'<hh:charPr id="(\d+)"', header_xml)) + 1)
        made = re.sub(r'\bheight="\d+"', f'height="{size}"', found[0].replace(f'id="{base}"', f'id="{number}"', 1), count=1)
        if bold and "<hh:bold/>" not in made:
            made = re.sub(r"(<hh:offset\b[^>]*/>)", r"\1<hh:bold/>", made, count=1)
        header_xml = header_xml.replace("</hh:charProperties>", f"{made}</hh:charProperties>", 1)
        return number, CHAR_LIST.sub(lambda m: f"{m[1]}{int(m[2]) + 1}", header_xml, count=1)
    return add


OWN = {"ellipse": ' intervalDirty="0" hasArcPr="0" arcType="NORMAL"', "line": ' isReverseHV="0"', "rect": ' ratio="0"', "polygon": ""}


def _start(kind: str, number: int, frame: tuple[int, int, int, int]) -> str:
    return _head(kind, 'id="0" zOrder="0" numberingType="NONE" textWrap="SQUARE" textFlow="BOTH_SIDES" lock="0" dropcapstyle="None" '
                 f'href="" groupLevel="1" instid="{number}"{OWN[kind]}', frame)


def _look(look: Stroke, unit: float) -> str:
    style = "NONE" if not look.line else "DASH" if look.dash else "SOLID"
    width = max(MIN_LINE, round(look.width * unit)) if look.line else 0
    fill = f'<hc:fillBrush><hc:winBrush faceColor="{look.fill}" hatchColor="#000000" alpha="0"/></hc:fillBrush>' if look.fill else ""
    return (f'<hp:lineShape color="{look.line or "#000000"}" width="{width}" style="{style}" endCap="FLAT" '
            'headStyle="NORMAL" tailStyle="NORMAL" headfill="1" tailfill="1" headSz="MEDIUM_MEDIUM" tailSz="MEDIUM_MEDIUM" '
            f'outlineStyle="NORMAL" alpha="0"/>{fill}<hp:shadow type="NONE" color="#B2B2B2" offsetX="0" offsetY="0" alpha="0"/>')


def _drawn(part: Part, unit: float, ids) -> str:
    """선, 다각형, 원 하나. 한글의 다각형은 늘 닫히므로 칠이 없는 열린 선은 선분으로 나눈다."""
    spots = [(round(x * unit), round(y * unit)) for x, y in part.points]
    if part.kind == "poly" and not part.closed and len(spots) > 2:
        pieces = _drawn(replace(part, closed=True, look=replace(part.look, line="")), unit, ids) if part.look.fill else ""
        bare = replace(part, look=replace(part.look, fill=""))
        return pieces + "".join(_drawn(replace(bare, points=pair), unit, ids) for pair in zip(part.points, part.points[1:]))
    left, top = min(x for x, _ in spots), min(y for _, y in spots)
    width, height = max(x for x, _ in spots) - left, max(y for _, y in spots) - top
    if part.kind == "ellipse":
        width, height = max(1, width), max(1, height)
        cx, cy = width // 2, height // 2
        ends = "".join(f'<hc:{name} x="0" y="0"/>' for name in ("start1", "end1", "start2", "end2"))
        return (f'{_start("ellipse", next(ids), (left, top, width, height))}{_look(part.look, unit)}<hc:center x="{cx}" y="{cy}"/>'
                f'<hc:ax1 x="{width}" y="{cy}"/><hc:ax2 x="{cx}" y="{height}"/>{ends}</hp:ellipse>')
    if len(spots) == 2:
        (x1, y1), (x2, y2) = spots
        return (f'{_start("line", next(ids), (left, top, width, height))}{_look(replace(part.look, fill=""), unit)}'
                f'<hc:startPt x="{x1 - left}" y="{y1 - top}"/><hc:endPt x="{x2 - left}" y="{y2 - top}"/></hp:line>')
    ring = spots if spots[0] == spots[-1] else [*spots, spots[0]]
    dots = "".join(f'<hc:pt x="{x - left}" y="{y - top}"/>' for x, y in ring)
    return f'{_start("polygon", next(ids), (left, top, max(1, width), max(1, height)))}{_look(part.look, unit)}{dots}</hp:polygon>'


def _wide(text: str, size: int) -> float:
    """글 너비 어림. ○, ℃, →처럼 한 글자 폭을 다 쓰는 기호를 좁게 세면 글상자가 좁아 글자가 사라진다."""
    symbols = sum(1 for char in text if "\u2010" <= char <= "\u2e7f" and unicodedata.category(char)[0] == "S" and char not in CIRCLED)
    return _text_width(text, size) + symbols * SYMBOL_MORE * size


def _thin_room(text: str) -> float:
    """"i <= n"처럼 빈칸과 부호가 많은 글은 상자가 좁아 마지막 낱말이 다음 줄로 밀려 사라진다. 상자에만 더할 몫(글자 수)."""
    return sum(THIN_SIGNS.get(char, 0) for char in text)


def _text_frame(part: Part, unit: float) -> tuple[int, int, int, int]:
    """글상자의 자리. 글보다 좁은 글상자는 한글에서 글이 잘리므로 여유를 둔다."""
    size = part.size * unit
    width = max(MIN_TEXT, math.ceil((_wide(part.text, round(size)) + _thin_room(part.text) * size) * SLACK * (BOLD_WIDE if part.bold else 1)))
    height = round(size * 1.3)
    x, y = part.points[0]
    left = round(x * unit) - {"start": 0, "middle": width // 2, "end": width}[part.anchor]
    return left, round(y * unit - size * 0.36 - height / 2), width, height


def _written(part: Part, unit: float, number: int, paragraph: str) -> str:
    left, top, width, height = _text_frame(part, unit)
    corners = "".join(f'<hc:pt{at} x="{a}" y="{b}"/>' for at, (a, b) in enumerate(((0, 0), (width, 0), (width, height), (0, height))))
    return (f'{_start("rect", number, (left, top, width, height))}{_look(Stroke(""), unit)}'
            f'<hp:drawText lastWidth="{width}" name="" editable="0"><hp:subList id="" textDirection="HORIZONTAL" lineWrap="BREAK" vertAlign="CENTER" '
            'linkListIDRef="0" linkListNextIDRef="0" textWidth="0" textHeight="0" hasTextRef="0" hasNumRef="0">'
            f'{paragraph}</hp:subList><hp:textMargin left="0" right="0" top="0" bottom="0"/></hp:drawText>{corners}</hp:rect>')


def _bounds(part: Part, unit: float) -> tuple[float, float, float, float]:
    if part.kind == "text":
        left, top, width, height = _text_frame(part, unit)
        return left, top, left + width, top + height
    xs, ys = [x * unit for x, _ in part.points], [y * unit for _, y in part.points]
    return min(xs), min(ys), max(xs), max(ys)


def _check_drawn(parts: list[Part], unit: float, size: tuple[int, int], where: str) -> None:
    """그림 밖으로 나간 것, 작은 글, 겹친 글을 막는다."""
    room = SPILL * MM
    texts = [part for part in parts if part.kind == "text"]
    for part in parts:
        left, top, right, bottom = _bounds(part, unit)
        # 글상자에는 여유가 들어 있어 글은 기준점만 본다
        if part.kind != "text" and (left < -room or top < -room or right > size[0] + room or bottom > size[1] + room):
            raise FillError(f"{where}: 그림의 선이 viewBox 밖으로 나감. viewBox를 넓혀 주세요")
        if part.kind == "text" and (right - left) / SLACK > size[0]:
            raise FillError(f"{where}: 그림의 글이 그림보다 긺: {part.text}")
    for part in texts:
        if part.size * unit < MIN_FONT:
            raise FillError(f"{where}: 그림의 글 '{part.text}'이 {part.size * unit / 100:.1f}pt라 작음. {MIN_FONT / 100:.0f}pt 이상이 되게 "
                            "font-size나 width_mm를 키워 주세요")
    for at, one in enumerate(texts):
        for other in texts[at + 1:]:
            a, b = _ink(one, unit), _ink(other, unit)
            if min(a[2], b[2]) - max(a[0], b[0]) > OVERLAP and min(a[3], b[3]) - max(a[1], b[1]) > OVERLAP:
                raise FillError(f"{where}: 그림의 글이 겹침: '{one.text}'과 '{other.text}'")


def _ink(part: Part, unit: float) -> tuple[float, float, float, float]:
    """글자가 실제로 차지하는 자리 어림."""
    size = part.size * unit
    width, (x, y) = _wide(part.text, round(size)), part.points[0]
    left = x * unit - {"start": 0, "middle": width / 2, "end": width}[part.anchor]
    return left, y * unit - size * 0.8, left + width, y * unit + size * 0.1


# ---------------------------------------------------------------- 문항에 넣기

def figures_of(value: object) -> list[dict]:
    return value if isinstance(value, list) else [value]


def _drawn_text(one: dict, where: str) -> str:
    """그림 하나의 SVG 글이나 파일 이름."""
    return draw_svg(one["draw"], where) if "draw" in one else one["svg"]


def check_figure(value: object, where: str) -> None:
    figures = figures_of(value)
    if not 1 <= len(figures) <= MAX_FIGURES:
        raise FillError(f"{where}: figure는 하나이거나 {MAX_FIGURES}개까지의 목록이어야 함")
    for one in figures:
        if not isinstance(one, dict) or set(one) - FIGURE_KEYS or ("draw" in one) == ("svg" in one) or not ("draw" in one or isinstance(one["svg"], str) and one["svg"].strip()):
            raise FillError(f'{where}: figure는 {{"svg": "그림.svg", "width_mm": 80, "caption": "(가)"}} 꼴이거나 svg 자리에 draw를 적어야 함')
        width = one.get("width_mm", 80)
        if isinstance(width, bool) or not isinstance(width, (int, float)) or not MIN_WIDTH_MM <= width <= MAX_WIDTH_MM:
            raise FillError(f"{where}: figure의 width_mm는 {MIN_WIDTH_MM}~{MAX_WIDTH_MM} 사이의 수여야 함")
        if "caption" in one and not (isinstance(one["caption"], str) and one["caption"].strip()):
            raise FillError(f"{where}: figure의 caption은 글이어야 함. 없으면 지워 주세요")
        if (text := _drawn_text(one, where)).lstrip().startswith("<"):
            read_svg(text, where)


def load_svg(media, value: str, where: str) -> str:
    if value.lstrip().startswith("<"):
        return value
    path = media.resolve(Path(value))
    if path.suffix.lower() != ".svg":
        raise FillError(f"{where}: figure의 svg는 .svg 파일이거나 <svg로 시작하는 글이어야 함: {path.name}")
    try:
        return path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as error:
        raise FillError(f"{where}: 그림 파일을 읽지 못함: {path.name} ({error.__class__.__name__})") from None


def _group(media, one: dict, room: int, template, char: str, where: str, align: str) -> str:
    writer = media.writer
    wide, tall, parts = read_svg(load_svg(media, _drawn_text(one, where), where), where)
    if not parts:
        raise FillError(f"{where}: 그림에 그릴 것이 없음")
    asked = one.get("width_mm", wide * DRAW_UNIT if "draw" in one else None)
    width = min(room, round(asked * MM)) if asked else room
    unit = width / wide
    height = round(tall * unit)
    if height > media.max_height:
        raise FillError(f"{where}: 그림이 한 쪽보다 큼. width_mm를 줄여 주세요")
    _check_drawn(parts, unit, (width, height), where)
    pieces = []
    for part in parts:
        if part.kind != "text":
            pieces.append(_drawn(part, unit, writer.ids))
            continue
        key = (char, round(part.size * unit / 10) * 10, part.bold)
        if key not in media.figure_chars:
            media.figure_chars[key] = media.add_fill(_char(*key))
        run = f'<hp:run charPrIDRef="{media.figure_chars[key]}"><hp:t>{_xml_text(part.text)}</hp:t></hp:run>'
        pieces.append(_written(part, unit, next(writer.ids), media._paragraph(template, ALIGNS[part.anchor], run)))
    # 한글은 묶음의 크기를 속 도형들에 맞춘다. 투명한 네모를 맨 뒤에 깔아 viewBox 크기를 지킨다
    base = _drawn(Part("poly", ((0, 0), (wide, 0), (wide, tall), (0, tall)), True, Stroke("")), unit, writer.ids)
    return group_run(writer, char, (width, height), base + "".join(pieces), align=align)


def figure_parts(media, value: object, stem, where: str) -> list[str]:
    """그림 문단(과 설명 문단). 둘이면 테두리 없는 표에 나란히 놓는다. media는 fill_exam_media.Media다."""
    figures = figures_of(value)
    template, char = media._base(stem)

    def cell(one: dict, room: int, align: str = "CENTER") -> list[str]:
        made = [media._paragraph(template, align, _group(media, one, room, template, char, where, align))]
        return made + ([media._paragraph(template, "CENTER", media.writer.runs(one["caption"].strip(), char))] if one.get("caption") else [])

    if len(figures) == 1:
        inside = media.room is not None or bool({"width_mm", "draw"} & set(figures[0]))
        # 너비를 안 적은 그림은 자료 표처럼 기준선부터 단 끝까지 채운다
        return cell(figures[0], media._width()) if inside else cell(figures[0], media._width() + TABLE_SIDE - media._em(char), "RIGHT")
    each = media._width() // len(figures)
    row = [("".join(cell(one, each - 2 * CELL_MARGIN)), "BOTTOM") for one in figures]
    return [media._table([row], [each] * len(figures), [MIN_ROW], template, char)]


def drawn_words(item: object, folder: Path) -> list[str]:
    """문항 어디에든 파일로 넣은 그림 속의 글. 읽지 못하는 그림은 만들 때 까닭을 알리므로 여기서는 넘어간다."""
    if isinstance(item, list):
        return [word for one in item for word in drawn_words(one, folder)]
    if not isinstance(item, dict):
        return []
    words = [word for one in item.values() for word in drawn_words(one, folder)]
    name = item.get("svg")
    if isinstance(name, str) and name.strip() and not name.lstrip().startswith("<"):
        try:
            words += [part.text for part in read_svg((folder / name).read_text(encoding="utf-8-sig"), "figure")[2] if part.kind == "text"]
        except (OSError, ValueError):
            pass
    return words


def figure_words(value: object) -> list[str]:
    """그림에 적힌 글. 다른 문항의 답을 알려 주는 단서를 볼 때 쓴다. 파일로 준 그림은 설명 글만 본다."""
    words = []
    for one in figures_of(value):
        if (text := _drawn_text(one, "figure")).lstrip().startswith("<"):
            words += [part.text for part in read_svg(text, "figure")[2] if part.kind == "text"]
        words.append(str(one.get("caption") or ""))
    return [word for word in words if word]

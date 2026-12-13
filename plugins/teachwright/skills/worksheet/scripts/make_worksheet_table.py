"""학습지 편집기의 표(grid) 확장(계약 3절)을 생성기 표 명세로 낮춘다. 표준 라이브러리만 쓴다.

자료(앱 표기)                      → 생성기 표기
- 셀 cs · rs                       → colspan · rowspan,  가려진 자리 {"m": 1} 는 뺀다(HTML 표처럼)
- 셀 bg · bd · al · va · b         → 칸 바탕 · 변마다 테두리 · 정렬 · 세로 정렬 · 굵게
- head_rows(0~2) · row_lines        → 머리 행(쪽이 넘어가면 반복) · 줄마다 높이
- table.follow(기본 true)           → false 면 디자인 표 꾸밈을 끄고 기본 선만
- widths                            → 그대로

디자인 꾸밈(make_worksheet_design3·4, 테마)은 표를 다 만든 뒤에도 칸을 다시 칠한다. 그래서 셀 꾸밈은 칸의
`ws_cell` 에 적어 두고, 한글 파일을 쓰기 바로 전(finalize)에 디자인 꾸밈 위에 덮는다(우선순위: 셀 꾸밈 > 디자인).
맞닿은 선 규칙: 두 셀이 함께 가진 선은 한쪽만 있으면 그 값, 둘 다 있으면 아래쪽·오른쪽 셀 값이 이긴다.
새 키가 없는 grid 는 이 모듈을 거치지 않는다(옛 기록 회귀 0).

편집기 2차(다-표):
- 셀 bd.d1(왼쪽 위에서 오른쪽 아래로) · bd.d2(오른쪽 위에서 왼쪽 아래로) → 셀 borderFill 의 backSlash · slash(CENTER)와
  diagonal 선 모양. 한글은 셀 하나에 대각선 모양이 하나라 둘 다 켜고 모양이 다르면 d1 모양을 쓴다
- 셀 img {src, w} → 칸 글 앞 그림 표지(make_worksheet_image.cell_mark) → 칸 안 글자처럼 취급한 그림(BinData)
- box: true(테두리 상자) → 한 칸 표(표 키만, 따로 하는 일 없음)
"""

from __future__ import annotations

import re
from contextlib import ExitStack

import make_worksheet_image as images

CELL_KEYS = ("text", "cs", "rs", "m", "bg", "bd", "al", "va", "b", "img")
TABLE_KEYS = ("head_rows", "row_lines", "table", "box")
DIAGONALS = {"d1": "backSlash", "d2": "slash"}     # 한글: backSlash = 왼쪽 위에서 오른쪽 아래, slash = 오른쪽 위에서 왼쪽 아래
BODY_PX, CELL_PAD_PX = 680, 14                       # 본문 폭 어림 px(make_worksheet_image.BODY_PX 와 같음) · 칸 좌우 여백 합
LINE_KINDS = ("SOLID", "DOT", "DASH", "DOUBLE_SLIM", "NONE")
LINE_WIDTHS = (0.12, 0.15, 0.2, 0.25, 0.3, 0.4, 0.5, 0.6, 0.7, 1.0)
SIDES = {"t": "top", "r": "right", "b": "bottom", "l": "left"}
OPPOSITE = {"top": "bottom", "bottom": "top", "left": "right", "right": "left"}
VALIGN = {"top": "top", "middle": "center", "bottom": "bottom"}
ALIGN = ("left", "center", "right")
COLOR_RE = re.compile(r"#[0-9A-Fa-f]{6}")
INK, WHITE = "#1F2433", "#FFFFFF"
PLAIN_LINE = ["SOLID", 0.3, INK]        # table.follow false 의 기본 선(흐리지 않게 0.3mm)
MAX_SPAN = 50
NAMED_EDGES = {     # make_hwpx_design.EDGES 와 같은 이름: 왼 오른 위 아래 (선 종류, 굵기 mm)
    "all": (("SOLID", .12),) * 4, "none": (("NONE", .12),) * 4,
    "bottom": (("NONE", .12),) * 3 + (("SOLID", .12),), "bottom_dot": (("NONE", .12),) * 3 + (("DOT", .12),),
    "bottom_thick": (("NONE", .12),) * 3 + (("SOLID", .5),),
    "top_bottom": (("NONE", .12),) * 2 + (("SOLID", .12),) * 2, "all_dot": (("DOT", .12),) * 4,
}
EDGE_ORDER = ("left", "right", "top", "bottom")


def is_rich(part: dict) -> bool:
    """새 표 키가 하나라도 있는가."""
    if any(key in part for key in TABLE_KEYS):
        return True
    cells = [*(part.get("header") or []), *(cell for row in part.get("rows") or [] if isinstance(row, list) for cell in row)]
    return any(isinstance(cell, dict) and any(key in cell for key in CELL_KEYS) for cell in cells)


def _color(value) -> str | None:
    return value.upper() if isinstance(value, str) and COLOR_RE.fullmatch(value) else None


def _line(value) -> list | None:
    """[종류, 굵기mm, 색] → 맞는 값(굵기는 한글 단계로 맞춤), 'NONE' 이면 ["NONE"], 틀리면 None."""
    if not isinstance(value, (list, tuple)) or not value or value[0] not in LINE_KINDS:
        return None
    if value[0] == "NONE":
        return ["NONE"]
    try:
        width = float(value[1])
    except (TypeError, ValueError, IndexError):
        return None
    color = _color(value[2] if len(value) > 2 else None) or INK
    return [value[0], min(LINE_WIDTHS, key=lambda step: abs(step - width)), color]


def _luminance(color: str) -> float:
    def channel(hex2):
        value = int(hex2, 16) / 255
        return value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4
    r, g, b = (channel(color[i:i + 2]) for i in (1, 3, 5))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def is_dark(color: str) -> bool:
    """진한 채움인가: 검정 글자와의 대비가 4.5:1 보다 낮으면 흰 글자로 그린다."""
    return (_luminance(color) + 0.05) / 0.05 < 4.5


def _span(value) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value % 1:
        return 1
    return max(1, min(MAX_SPAN, int(value)))


def _merges(rows: list[list]) -> dict | None:
    """합친 셀 자리를 살핀다. {(줄, 칸): (rs, cs)} 또는 규칙에 어긋나면 None(합치기 없이 그린다)."""
    width = len(rows[0]) if rows else 0
    spans, covered = {}, set()
    for r, row in enumerate(rows):
        if len(row) != width:
            return None
        for c, cell in enumerate(row):
            if not isinstance(cell, dict) or cell.get("m"):
                continue
            rs, cs = _span(cell.get("rs", 1)), _span(cell.get("cs", 1))
            if rs == cs == 1:
                continue
            area = {(r + dr, c + dc) for dr in range(rs) for dc in range(cs)} - {(r, c)}
            if r + rs > len(rows) or c + cs > width or area & covered or any(
                    not (isinstance(rows[y][x], dict) and rows[y][x].get("m")) for y, x in area):
                return None
            covered |= area
            spans[(r, c)] = (rs, cs)
    hidden = {(r, c) for r, row in enumerate(rows) for c, cell in enumerate(row) if isinstance(cell, dict) and cell.get("m")}
    return spans if hidden == covered else None


def _own_lines(cell) -> dict:
    """셀 bd → {변: 선} (변 이름은 top/right/bottom/left)."""
    raw = cell.get("bd") if isinstance(cell, dict) else None
    if not isinstance(raw, dict):
        return {}
    return {SIDES[key]: line for key, value in raw.items() if key in SIDES and (line := _line(value))}


def resolve_lines(rows: list[list], spans: dict) -> dict:
    """맞닿은 선 규칙으로 셀마다 네 변의 선을 정한다. {(줄, 칸): {변: 선}} (셀 기준 자리는 합친 셀의 왼쪽 위)."""
    owner = {}
    for r, row in enumerate(rows):
        for c, cell in enumerate(row):
            if isinstance(cell, dict) and cell.get("m"):
                continue
            rs, cs = spans.get((r, c), (1, 1))
            for dr in range(rs):
                for dc in range(cs):
                    owner[(r + dr, c + dc)] = (r, c)
    own = {anchor: _own_lines(rows[anchor[0]][anchor[1]]) for anchor in set(owner.values())}
    final = {anchor: dict(lines) for anchor, lines in own.items()}
    pairs = []
    for (r, c), first in sorted(owner.items()):
        for second, side in ((owner.get((r, c + 1)), "right"), (owner.get((r + 1, c)), "bottom")):
            if second and second != first and (first, second, side) not in pairs:
                pairs.append((first, second, side))
    for first, second, side in pairs:       # 앞 셀 → 뒤 셀 차례라 뒤에 오는 셀이 이긴다
        value = own[second].get(OPPOSITE[side]) or own[first].get(side)
        if value:
            final[first][side] = value
            final[second][OPPOSITE[side]] = value
    return final


def _text_of(cell) -> str:
    if isinstance(cell, dict):
        return "" if cell.get("text") is None else str(cell.get("text"))
    return "" if cell is None else str(cell)


def _decor(cell, lines: dict, head: int) -> dict:
    """셀의 꾸밈 덮개(ws_cell)."""
    over = {"head": head}
    src = cell if isinstance(cell, dict) else {}
    bg = _color(src.get("bg"))
    if bg:
        over["bg"] = bg
    if lines:
        over["edges"] = lines
    if src.get("al") in ALIGN:
        over["al"] = src["al"]
    if src.get("va") in VALIGN:
        over["va"] = VALIGN[src["va"]]
    if src.get("b") is True:
        over["b"] = True
    raw = src.get("bd") if isinstance(src.get("bd"), dict) else {}
    diag = {name: line for key, name in DIAGONALS.items() if (line := _line(raw.get(key))) and line != ["NONE"]}
    if diag:
        over["diag"] = diag
    return over


def _cell_px(widths, c: int, cs: int, columns: int) -> float:
    """칸 안쪽 폭 어림 px(셀 그림 높이 어림용)."""
    ok = isinstance(widths, list) and len(widths) == columns and all(
        isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0 for v in widths)
    share = sum(widths[c:c + cs]) / sum(widths) if ok else cs / max(1, columns)
    return max(20.0, BODY_PX * share - CELL_PAD_PX)


def rich_grid(part: dict, look, head_look: dict, box, grid_cell, slot_height) -> dict:
    """새 키가 든 grid 부품 → 생성기 표 명세. box·grid_cell 은 make_worksheet.py 의 칸 만들기 함수."""
    header = list(part.get("header") or [])
    body = [list(row) for row in part.get("rows") or [] if isinstance(row, list)]
    head_rows = part.get("head_rows")
    head_rows = (1 if header else 0) if head_rows not in (0, 1, 2) else head_rows
    grid = ([header] if header else []) + body
    spans = _merges(grid) or {}
    lines = resolve_lines(grid, spans) if grid else {}
    row_lines = part.get("row_lines") if isinstance(part.get("row_lines"), list) else []
    base_lines = part.get("lines", 1)
    rows = []
    columns = len(grid[0]) if grid else 0
    for r, row in enumerate(grid):
        body_index = r - (1 if header else 0)
        head = r + 1 if r < head_rows else 0
        extra = row_lines[body_index] if 0 <= body_index < len(row_lines) else None
        extra = extra if isinstance(extra, int) and not isinstance(extra, bool) and 1 <= extra <= 10 else None
        out = []
        for c, cell in enumerate(row):
            if isinstance(cell, dict) and cell.get("m") and spans:
                continue
            rs, cs = spans.get((r, c), (1, 1))
            mark, picture_px = _picture(cell, _cell_px(part.get("widths"), c, cs, columns))
            made = _cell(cell, head, head_look, box, grid_cell, extra or base_lines, look, mark)
            if picture_px:
                text_px = 20 * (1 + _text_of(cell).count("\n")) if _text_of(cell) else 0
                need = min(1200.0, picture_px + text_px + 8)
                if not isinstance(made.get("height_px"), (int, float)) or made["height_px"] < need:
                    made = {**made, "height_px": need}
            if rs > 1:
                made["rowspan"] = rs
            if cs > 1:
                made["colspan"] = cs
            if extra and rs == 1:
                made = {**made, **slot_height(extra, look)}
            made["ws_cell"] = _decor(cell, lines.get((r, c), {}), head)
            out.append(made)
        rows.append(out)
    widths = part.get("widths")
    table = part.get("table") if isinstance(part.get("table"), dict) else {}
    block = {"type": "table", "widths": widths, "rows": rows,
             "ws_table": {"follow": table.get("follow") is not False, "head_rows": head_rows}}
    if head_rows:
        block["header_rows"] = head_rows
    return block


def _picture(cell, cell_px: float) -> tuple[str, float]:
    """글 칸의 셀 그림 → (그림 표지, 어림 높이 px). 그림이 없거나 답 칸이면 ("", 0)."""
    if not isinstance(cell, dict) or "text" not in cell or not isinstance(cell.get("img"), dict):
        return "", 0
    return images.cell_mark(cell["img"], cell_px)


def _with_picture(text: str, mark: str) -> str:
    return mark + ("\n" + text if text else "") if mark else text


def _cell(cell, head: int, head_look: dict, box, grid_cell, lines: int, look, mark: str = "") -> dict:
    if head:
        made = box(_with_picture(_text_of(cell), mark), **head_look, bold=True, align="center", valign="center", look=look)
        return {**made, "header": True, "shade": False}
    if isinstance(cell, dict) and "text" not in cell and not cell.get("m"):
        return grid_cell({k: v for k, v in cell.items() if k in ("answer", "lines")}, lines, look)
    if isinstance(cell, dict):
        return grid_cell(_with_picture(_text_of(cell), mark), lines, look)
    return grid_cell(cell, lines, look)


# ---------------------------------------------------------------- 쓰기 바로 전: 디자인 꾸밈 위에 셀 꾸밈 덮기

def _side_map(cell: dict) -> dict:
    """칸의 지금 테두리(이름 또는 변마다 값) → {변: [종류, 굵기, 색]} (선 없는 변은 뺌)."""
    edges, color = cell.get("edges"), cell.get("edge_color") or "#000000"
    if isinstance(edges, dict):
        return {side: list(value) for side, value in edges.items() if value and value[0] != "NONE"}
    named = NAMED_EDGES.get(edges if isinstance(edges, str) else "all", NAMED_EDGES["all"])
    return {side: [kind, width, color] for side, (kind, width) in zip(EDGE_ORDER, named) if kind != "NONE"}


def _reference(rows: list, wanted) -> dict | None:
    return next((cell for row in rows for cell in row if isinstance(cell, dict) and wanted(cell.get("ws_cell") or {})), None)


def _apply(cell: dict, over: dict, plain: bool) -> dict:
    cell = dict(cell)
    if plain:       # table.follow false: 디자인 표 꾸밈을 끄고 기본 선만
        for key in ("fill", "fill_to", "style2_grid", "blank_fill"):
            cell.pop(key, None)
        cell["edges"] = {side: list(PLAIN_LINE) for side in EDGE_ORDER}
        cell["color"] = INK
    if over.get("bg"):
        cell.pop("fill_to", None)
        cell.pop("style2_grid", None)
        cell["fill"] = over["bg"]
        if is_dark(over["bg"]):
            cell["color"] = WHITE
        elif not _color(cell.get("color")) or not is_dark(_color(cell.get("color"))):
            cell["color"] = INK         # 옅은 바탕 위 흰 글자(디자인 머리 칸 등)는 진한 글자로, 진한 디자인 글자색은 그대로
    if over.get("edges"):
        sides = _side_map(cell)
        for side, value in over["edges"].items():
            if value == ["NONE"]:
                sides.pop(side, None)
            else:
                sides[side] = list(value)
        cell["edges"] = sides
    if over.get("al"):
        cell["align"] = over["al"]
    if over.get("va"):
        cell["valign"] = over["va"]
    if over.get("b"):
        cell["bold"] = True
    if over.get("diag"):
        sides = cell["edges"] if isinstance(cell.get("edges"), dict) else _side_map(cell)
        cell["edges"] = {**{side: value for side, value in sides.items() if side != DIAG_KEY}, DIAG_KEY: over["diag"]}
    return cell


def _copy_look(cell: dict, ref: dict | None) -> dict:
    """머리 행 2줄째·머리 없는 첫 줄이 디자인 규칙과 어긋날 때 이웃 칸 모양을 빌려 온다."""
    cell = dict(cell)
    for key in ("fill", "fill_to", "color", "bold"):
        cell.pop(key, None)
        if ref and key in ref:
            cell[key] = ref[key]
    return cell


def _finish_table(block: dict) -> dict:
    meta = block.get("ws_table") or {}
    rows = [list(row) for row in block.get("rows") or []]
    first_head = _reference(rows, lambda over: over.get("head") == 1)
    body = _reference(rows[1:], lambda over: over.get("head") == 0 and "bg" not in over)
    out = []
    for r, row in enumerate(rows):
        made = []
        for cell in row:
            over = cell.get("ws_cell") if isinstance(cell, dict) else None
            if over is None:
                made.append(cell)
                continue
            cell = {key: value for key, value in cell.items() if key != "ws_cell"}
            if meta.get("follow", True):
                if over.get("head") == 2:
                    cell = _copy_look(cell, first_head)
                elif over.get("head") == 0 and r == 0 and meta.get("head_rows") == 0:
                    cell = _copy_look(cell, body)
            made.append(_apply(cell, over, not meta.get("follow", True)))
        out.append(made)
    return {key: value for key, value in block.items() if key != "ws_table"} | {"rows": out}


def finalize(node):
    """명세 전체에서 ws_table 표를 찾아 셀 꾸밈을 덮는다(새 값을 돌려줌)."""
    if isinstance(node, list):
        return [finalize(item) for item in node]
    if not isinstance(node, dict):
        return node
    node = {key: finalize(value) for key, value in node.items()}
    return _finish_table(node) if node.get("ws_table") and node.get("type") == "table" else node


# ---------------------------------------------------------------- 셀 대각선: 생성하는 동안만 바꿔 끼우기
DIAG_KEY = "ws_diag"


def install_diagonals(stack: ExitStack, renderer, design) -> None:
    """칸 edges 의 ws_diag 값을 테두리 열쇠에 실어 borderFill 의 slash · backSlash 로 쓴다(make_hwpx_rich 가 부름).

    make_hwpx_design._edges 는 변 이름만 받으므로 ws_diag 를 떼어 읽고, 돌려준 네 변 뒤에 대각선 값을 덧붙인다.
    열쇠가 달라지니 대각선 셀은 따로 borderFill 번호를 받는다. 대각선이 없으면 열쇠 · XML 이 지금과 같다."""
    original_edges, original_xml = design._edges, renderer.border_fill_xml
    stack.callback(lambda: (setattr(design, "_edges", original_edges), setattr(renderer, "border_fill_xml", original_xml)))

    def edges(value, name):
        if isinstance(value, dict) and DIAG_KEY in value:
            diag = value[DIAG_KEY] if isinstance(value[DIAG_KEY], dict) else {}
            sides = original_edges({key: item for key, item in value.items() if key != DIAG_KEY}, name)
            picked = next((diag[key] for key in ("backSlash", "slash") if key in diag), None)
            if not picked:
                return sides
            return (*sides, ("WSDIAG", "backSlash" in diag, "slash" in diag, picked[0],
                             design.width_text(picked[1]), picked[2]))
        return original_edges(value, name)

    def border_xml(fill_id, key):
        xml = original_xml(fill_id, key)
        extra = key[1][4] if isinstance(key[1], tuple) and len(key[1]) > 4 and key[1][4][0] == "WSDIAG" else None
        if not extra:
            return xml
        _, back, slash, kind, width, color = extra
        xml = xml.replace('<hh:slash type="NONE"', f'<hh:slash type="{"CENTER" if slash else "NONE"}"', 1)
        xml = xml.replace('<hh:backSlash type="NONE"', f'<hh:backSlash type="{"CENTER" if back else "NONE"}"', 1)
        return re.sub(r'<hh:diagonal type="[A-Z_]+" width="[^"]*" color="#[0-9A-Fa-f]{6}"/>',
                      f'<hh:diagonal type="{kind}" width="{width}" color="{color}"/>', xml, count=1)

    design._edges, renderer.border_fill_xml = edges, border_xml


def has_rich(node) -> bool:
    if isinstance(node, list):
        return any(has_rich(item) for item in node)
    if isinstance(node, dict):
        return "ws_table" in node or any(has_rich(value) for value in node.values())
    return False

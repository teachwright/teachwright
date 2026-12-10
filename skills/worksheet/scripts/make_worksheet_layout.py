"""활동 부품을 편집 가능한 한글 표의 좌우 두 칸에 배치한다."""

from __future__ import annotations

import math
from copy import deepcopy

from make_worksheet_base import activity_row_heights, activity_flow, ACTIVITY_CAPACITY


def aligned(block, align):
    if align not in (None, "left", "center"):
        raise ValueError("align은 left 또는 center여야 함")
    if align is None:
        return block
    block = deepcopy(block)
    if block["type"] == "table":
        for row in block["rows"]:
            for cell in row:
                cell["align"] = align
    elif block["type"] == "paragraph":
        block["align"] = align
    return block


def _as_table(block):
    if block["type"] == "page_break":
        raise ValueError("columns 안에는 page_break를 넣을 수 없음 — 두 단 바깥에서 쪽을 나누세요")
    if block.get("fill_to_page"):
        raise ValueError("columns 안의 fill은 지원하지 않음 — 두 단 바깥에 쓰기 칸을 놓으세요")
    if block["type"] == "table":
        return block
    return {"type": "table", "widths": [100],
            "rows": [[{key: value for key, value in block.items() if key not in ("type", "keep_with_next")}]]}


def _rectangles(block, x, y, width, scale, compact=False):
    """표의 합친 칸을 사각형 좌표로 바꾼다. 최종 표에서도 원래 칸 속성을 유지한다."""
    from make_hwpx_cells import layout_table
    table = _as_table(block)
    outer_width = width
    width = min(width, table.get("width_px", width))
    heights = activity_row_heights(table, width, scale, accurate=compact)
    cells, columns = layout_table(table["rows"], 0)
    ratios = table.get("widths") or [1] * columns
    xs, ys = [x], [y]
    for ratio in ratios:
        xs.append(xs[-1] + width * ratio / sum(ratios))
    for height in heights:
        ys.append(ys[-1] + height)
    raw = [cell for row in table["rows"] for cell in row]
    result = []
    for cell, original in zip(cells, raw):
        spec = deepcopy(original)
        spec.pop("rowspan", None)
        spec.pop("colspan", None)
        spec.setdefault("edges", "none")
        spec.setdefault("valign", "top")
        result.append((xs[cell.col], xs[cell.col + cell.colspan], ys[cell.row], ys[cell.row + cell.rowspan], spec))
    if width < outer_width:
        result.append((x + width, x + outer_width, y, ys[-1], {"text": "", "edges": "none"}))
    return result, ys[-1]


def _with_blanks(blocks, x, width, scale, compact=False):
    bottom = 0.0
    result = []
    for block in blocks:
        if bottom:
            gap = 4 if compact else 8
            result.append((x, x + width, bottom, bottom + gap, {"text": "", "edges": "none"}))
            bottom += gap
        cells, bottom = _rectangles(block, x, bottom, width, scale, compact)
        result.extend(cells)
    return result, bottom


def _grid(rectangles, total_height, gap):
    xs = sorted({round(v, 3) for cell in rectangles for v in cell[:2]} | {round(v, 3) for v in gap})
    ys = sorted({0.0, round(total_height, 3), *(round(v, 3) for cell in rectangles for v in cell[2:4])})
    if len(xs) > 31 or len(ys) > 501:
        raise ValueError("columns의 칸이 너무 많음 — 표를 단순하게 하거나 두 단을 나누세요")
    # 모든 행에 실제 높이의 빈 간격 칸을 둔다. 합친 칸만 있는 행이 기본 높이로 부풀지 않게 한다.
    rectangles += [(gap[0], gap[1], top, bottom,
                    {"text": "", "edges": "none", "size": 1, "spacing": 100, "pad_px": [0, 0, 0, 0]})
                   for top, bottom in zip(ys, ys[1:])]
    rows = [[] for _ in ys[:-1]]
    for x1, x2, y1, y2, spec in sorted(rectangles, key=lambda cell: (round(cell[2], 3), round(cell[0], 3))):
        left, right = xs.index(round(x1, 3)), xs.index(round(x2, 3))
        top, bottom = ys.index(round(y1, 3)), ys.index(round(y2, 3))
        if left == right or top == bottom:
            continue
        if bottom - top > 50:
            raise ValueError("columns의 합친 칸이 너무 김 — 두 단을 나누거나 줄 수를 줄이세요")
        spec.update(rowspan=bottom - top, colspan=right - left, height_px=max(1, min(1200, y2 - y1)))
        rows[top].append(spec)
    # 앞 칸에서 합쳐 가려진 행도 남겨 두어 한글 rowspan을 유지한다.
    return {"type": "table", "widths": [b - a for a, b in zip(xs, xs[1:])], "rows": rows,
            "border": "none", "keep_together": True}


def columns(part, make_parts, scale=1, compact=False):
    cols = part.get("cols")
    widths = part.get("widths", [50, 50])
    if not isinstance(cols, list) or len(cols) != 2 or not all(isinstance(col, list) for col in cols):
        raise ValueError("columns.cols는 왼쪽·오른쪽 부품 목록 두 개여야 함")
    if not isinstance(widths, list) or len(widths) != 2 or any(
            isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v <= 0 for v in widths):
        raise ValueError("columns.widths는 두 양수의 목록이어야 함")
    if not math.isfinite(sum(widths)):
        raise ValueError("columns.widths의 합은 유한한 양수여야 함")
    gap, total = 12, 698
    left = (total - gap) * (widths[0] / sum(widths))
    spans = [(0, left), (left + gap, total - left - gap)]
    sides = [_with_blanks(make_parts(col, width), x, width, scale, compact) for col, (x, width) in zip(cols, spans)]
    height = max(24, *(bottom for _, bottom in sides))
    rectangles = []
    for (cells, bottom), (x, width) in zip(sides, spans):
        rectangles.extend(cells)
        if bottom + 0.001 < height:
            rectangles.append((x, x + width, bottom, height, {"text": "", "edges": "none"}))
    return _grid(rectangles, height, (left, left + gap))


def fit_question(block, width):
    """좁은 단에서도 문항 번호·종류·답 꼬리표의 실제 너비는 보존한다."""
    if width is None:
        return block
    ratios = block["widths"]
    fixed = {0: 34}
    for index, cell in enumerate(block["rows"][0]):
        shapes = [piece for piece in cell.get("content", []) if isinstance(piece, dict) and "shape" in piece]
        if shapes:
            fixed[index] = max(fixed.get(index, 0), max(piece["w"] for piece in shapes) + 8)
    if sum(fixed.values()) + 24 >= width:
        raise ValueError("columns의 문항 단이 너무 좁음 — widths에서 문항 쪽 너비를 넓히세요")
    rest = width - sum(fixed.values())
    total = sum(value for index, value in enumerate(ratios) if index not in fixed)
    block["widths"] = [fixed[index] if index in fixed else value / total * rest
                       for index, value in enumerate(ratios)]
    return block


def fill_pages(blocks, compact=True):
    """명시적 쪽 끝의 쓰기 칸만 남는 높이로 늘린다. 어림 여유를 남긴다."""
    for index, block in enumerate(blocks):
        if block["type"] == "page_break":
            continue
        kind = block.pop("fill_to_page", None)
        if kind:
            if index + 1 < len(blocks) and blocks[index + 1]["type"] != "page_break":
                raise ValueError("fill은 쪽의 마지막 lines/space 부품에만 쓸 수 있음(closing도 none으로 지정)")
            # 누적 높이의 나머지 대신, 행·통째 이동·자동 넘김을 모두 반영한다.
            _, used = activity_flow(blocks[:index + 1], compact=compact)
            extra = max(0, ACTIVITY_CAPACITY - used - max(48, used * 0.08))
            cell = block["rows"][-1][-1]
            if kind == "lines":
                pitch = max(24, cell.get("height_px", 32))
                for _ in range(min(int(extra // pitch), 500 - len(block["rows"]))):
                    blank = {**cell, "text": "", "lines": 0, "height_px": pitch}
                    block["rows"].append([blank])
            else:
                cell["height_px"] = max(cell.get("height_px", 0), cell.get("lines", 0) * 32) + extra
                cell["lines"] = 0
    return blocks

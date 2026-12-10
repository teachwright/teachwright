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
                if not cell.get("align_fixed"):     # 학교급 칸(③): 칸 공책·그림 칸·O·X 네모는 가운데 그대로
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
    for (cells, bottom), (x, width), col in zip(sides, spans, cols):
        # 카드 짝(stretch): 짧은 쪽 카드가 쓰기 칸으로 끝나면 그 칸을 짝 높이까지 늘린다(화면 ws-level.css 의 .wb-pair 와 같은 모양)
        if part.get("stretch") and bottom + 0.001 < height and col and col[-1].get("kind") in ("lines", "space"):
            cells, bottom = [(c[0], c[1], c[2], height, c[4]) if abs(c[3] - bottom) < 0.01 else c for c in cells], height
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


def fill_pages(blocks, compact=True, capacity=ACTIVITY_CAPACITY, side=4252):
    """명시적 쪽 끝의 쓰기 칸만 남는 높이로 늘린다. 어림 여유를 남긴다(make_worksheet_pages.fill_writing 흐름).
    capacity: 한 쪽 본문 높이(px). 새 디자인은 장면 여백만큼 작다(make_worksheet_design3.page_capacity).
    side: 옆 여백(HWPUNIT)."""
    from make_worksheet_pages import fill_writing

    def grow(block, kind, extra):
        cell = block["rows"][-1][-1]
        if kind == "lines":
            pitch = max(24, cell.get("height_px", 32))
            for _ in range(min(int(extra // pitch), 500 - len(block["rows"]))):
                blank = {**cell, "text": "", "lines": 0, "height_px": pitch}
                block["rows"].append([blank])
        else:
            cell["height_px"] = max(cell.get("height_px", 0), cell.get("lines", 0) * 32) + extra
            cell["lines"] = 0
    return fill_writing(blocks, capacity, side, False, grow, compact)


# ---------- 카드 격자 배치 (doc.layout == "cards", 2026-12-04 사용자 승인, 구성 f22·f23·f24) ----------
# 같은 쪽에서 이어지는 '카드가 되는 칸' 둘을 두 단 표 한 줄(짝 표, 쪽에서 나뉘지 않음)로 나란히 둔다. 화면 public/js/ws-render.js 의 layPairs 와 같은 규칙.
# 문항만 있는 칸을 두 단으로 나누는 것은 넣지 않는다(2026-12-04 실측: 초등 일치율 77.6 → 73.0, 한글에서 큰 합친 표가 되어 고치기 불편).
CARD_KINDS = {"text", "card", "source", "lines", "labels", "grid", "frame", "steps", "space", "hint",
              "choices", "pictures", "notebook", "check", "stars"}


def card_head(block: dict, width) -> dict:
    """카드 머리(sechead): 소제목 표에서 제목 칸(가장 넓은 칸) 말고 번호·꼬리 칸은 한 줄 폭(698px)일 때와 같은 실제 폭으로 둔다.
    비율 그대로 반 폭에 넣으면 번호 칸이 좁아져 높이가 두 줄로 잡힌다(2026-12-04 실측 60px → 36px)."""
    widths = block.get("widths")
    if not width or block.get("type") != "table" or not isinstance(widths, list) or len(widths) < 2:
        return block
    total, wide = sum(widths), widths.index(max(widths))
    fixed = [w / total * 698 / width * 100 for w in widths]
    rest = 100 - sum(v for i, v in enumerate(fixed) if i != wide)
    if rest < 40:
        return block
    return {**block, "widths": [rest if i == wide else v for i, v in enumerate(fixed)]}


def card_ok(activity: dict) -> bool:
    parts = activity.get("parts") or []
    return bool(activity.get("title")) and bool(parts) and all(
        isinstance(p, dict) and p.get("kind") in CARD_KINDS and not p.get("fill") for p in parts)


def cards(doc: dict) -> list:
    """활동마다 원래 번호 _n(소제목 번호)을 붙인 새 목록. doc.layout 이 "cards" 면 이웃한 카드 둘을
    짝 활동({card_pair, _n, parts: [두 단 표]}) 하나로 묶는다. 카드 머리는 sechead 부품(원래 소제목 모양)."""
    acts = doc.get("activities") or []
    if doc.get("layout") != "cards":
        return [{**a, "_n": i + 1} for i, a in enumerate(acts)]
    out, i = [], 0
    while i < len(acts):
        a, b = acts[i], acts[i + 1] if i + 1 < len(acts) else None
        if card_ok(a) and b is not None and card_ok(b) and not b.get("page_break_before"):
            cols = [[{"kind": "sechead", "n": i + 1, "title": a["title"]}, *a["parts"]],
                    [{"kind": "sechead", "n": i + 2, "title": b["title"]}, *b["parts"]]]
            pair = {"title": "", "card_pair": True, "_n": i + 1,
                    "parts": [{"kind": "columns", "widths": [50, 50], "cols": cols, "stretch": True}]}
            if a.get("page_break_before"):
                pair["page_break_before"] = True
            out.append(pair)
            i += 2
            continue
        out.append({**a, "_n": i + 1})
        i += 1
    return out

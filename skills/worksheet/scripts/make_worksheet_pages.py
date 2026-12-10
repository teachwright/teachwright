# -*- coding: utf-8 -*-
"""한글 쪽 수 어림과 2쪽 맞춤(2026-12-04 2쪽 맞추기)

scripts/ws-hwpx-pages.py(예상 쪽 수 도구)와 생성기(make_worksheet._finish · 쪽 끝 쓰기 칸 채우기)가 같은 셈을 쓴다.
- 쪽 여백: 새 디자인(design3)은 장면 안전 여백, 부품 조합(gen 4)은 make_worksheet_design4.margins4 를 HWPUNIT 여백으로 옮겨 쪽 용량을 줄인다
- 부품 조합은 옆 여백이 넓어진 만큼 본문 폭을 줄여 줄바꿈을 다시 어림한다
- 둥근 글상자(design3_round)는 생성기가 그리는 높이(표 행 높이 × 1.25 + 안쪽 여백)로 센다
- 두 단 표(make_worksheet_layout.columns)의 문항 사이 빈 틈 칸: 생성기 셈은 4px 이지만 한글은 기본 글자 한 줄(약 17px) 아래로
  줄이지 않는다(실측). 그만큼 더해 센다(gap_extra)
- 부품 조합 두 단 표는 합친 칸의 모자란 높이를 마지막 행에만 더한다(table_rows4, 2026-12-04 쪽 수 어림 고침)
- 두 단 표의 보기 칸(① ~ ⑩ 으로 시작하는 한글 한 줄 글)은 글자 폭과 어절 줄바꿈으로 줄 수를 센다(choice_lines)
2쪽 맞춤: 위 셈으로 쪽 한도(쪽 나눔 수 + 1, 적어도 2쪽)를 넘을 학습지만 바꾼다. 넘치지 않는 학습지는 예전과 같다.
- 쪽 끝 쓰기 칸 채우기(fill_writing): 늘린 줄이 쪽을 더 만들면 남는 자리까지만 늘리거나 줄인다
- squeeze: 두 단 표의 빈 틈 칸을 간격 열 칸과 같은 작은 칸(1pt · 여백 0)으로, 그래도 넘치면 그 쪽 끝 빈 쓰기 칸을 낮춘다
"""
from contextlib import contextmanager

from make_worksheet_base import (ACTIVITY_CAPACITY, PX_PER_PT, activity_height, activity_row_heights, activity_units,
                                 wrapped_lines, _without_fonts)

MM, PX = 283.465, 75
PAGE_W, PAGE_H = 59528, 84186          # A4 HWPUNIT
BASE_TB, BASE_SIDE = 1984, 4252         # 생성기 기본 위·아래 여백, 옆 여백
MIN_TB = 2834                           # 새 디자인 위·아래 여백 최소(make_worksheet_design3.py)
TABLE_OUT = 283                         # make_hwpx.TABLE_OUT_MARGIN
ROUND_LIMIT = 120 * MM                  # 이보다 큰 상자는 생성기가 표로 둔다
GAP_MIN = 17                            # 글자 크기 없는 빈 칸이 든 행: 한글이 그리는 가장 작은 높이(약 17px, 2026-12-04 실측)
TIGHT_GAP = {"size": 1, "spacing": 100, "pad_px": [0, 0, 0, 0]}   # make_worksheet_layout._grid 의 간격 열 칸과 같음
# 보기 칸 줄 수(choice_lines). 부품 조합 본문 글꼴(맑은 고딕·함초롬돋움·함초롬바탕)의 글꼴 파일 글자 폭 가운데 큰 값:
# 한글·①~⑩ 1.0em, 빈칸 0.3516em(맑은 고딕). 장평 92% 글자를 한글은 그 폭의 92%로 그린다
# (2026-12-04 실측: 보기 칸 264종을 같은 꾸밈·폭의 홑칸 표로 재 보니 90% 이상이면 모자란 칸 0, 실제 표 14,899개에서도 0)
CHOICE_MARKS = "①②③④⑤⑥⑦⑧⑨⑩"
CHOICE_HANGUL_EM, CHOICE_SPACE_EM, CHOICE_RATIO, CHOICE_FIT = 1.0, 0.3516, 0.92, 0.92


def margins(design: dict) -> tuple[float, int]:
    """새 디자인(design3) 쪽 용량(px)과 옆 여백(HWPUNIT). 디자인이 없으면 기본"""
    if not design:
        return ACTIVITY_CAPACITY, BASE_SIDE
    safe = (design.get("scene") or {}).get("safe") or {}
    top = max(MIN_TB, round(safe.get("top", 0) * PAGE_H / 1123))
    bottom = max(MIN_TB, round(safe.get("bottom", 0) * PAGE_H / 1123))
    side = max(BASE_SIDE, round(max(safe.get("left", 0), safe.get("right", 0)) * PAGE_W / 794))
    return ACTIVITY_CAPACITY - ((top - BASE_TB) + (bottom - BASE_TB)) * 1123 / PAGE_H, side


def margins4(design: dict, deco: dict) -> tuple[float, int]:
    import make_worksheet_design4 as d4
    top, bottom, side = d4.margins4(design, deco or {})
    return ACTIVITY_CAPACITY - ((top - BASE_TB) + (bottom - BASE_TB)) * 1123 / PAGE_H, side


def page_frame(theme: dict) -> tuple[float, int, bool]:
    """생성기 입력 theme → (쪽 용량 px, 옆 여백, 부품 조합인지)"""
    theme = theme or {}
    design = theme.get("design") or {}
    gen4 = isinstance(design, dict) and design.get("gen") == 4
    capacity, side = margins4(design, theme.get("deco")) if gen4 else margins(design)
    return capacity, side, gen4


def body_width(side: int) -> float:
    return 698 * (PAGE_W - 2 * side) / (PAGE_W - 2 * BASE_SIDE)


def bare_gap(spec: dict) -> bool:
    return spec.get("text") == "" and "size" not in spec and not spec.get("content")


def table_px(width: float) -> float:
    """본문 폭 width(px) 표를 한글이 그리는 폭(px): 본문 698px 일 때 50458HWPUNIT(672.8px), 표 바깥 여백만큼 좁다"""
    return (width * 51024 / 698 - 566) / PX


def choice_lines(item, usable: float, pt: float) -> int:
    """보기 칸(① ~ ⑩ 으로 시작하는 한글·빈칸만의 한 줄 글, 장평 92% 글자)의 줄 수를 어절 단위로 센다.
    다른 칸이면 0(셈하지 않음)"""
    text = item.text if isinstance(item.text, str) else ""
    if not text or text[0] not in CHOICE_MARKS or any(not (ch == " " or ch in CHOICE_MARKS or "가" <= ch <= "힣")
                                                       for ch in text):
        return 0
    runs = [piece for piece in item.content if isinstance(piece, dict) and "run" in piece]
    if not runs or any(piece.get("ratio") != round(CHOICE_RATIO * 100) for piece in runs):
        return 0
    em = pt * PX_PER_PT * CHOICE_RATIO * CHOICE_FIT
    space = CHOICE_SPACE_EM * em
    lines, line = 1, 0.0
    for word in text.split(" "):
        size = len(word) * CHOICE_HANGUL_EM * em
        if line and line + space + size > usable:
            lines, line = lines + 1, 0.0
        line = line + space + size if line else size
        while line > usable > 0:
            lines, line = lines + 1, line - usable
    return lines


def _cell_need(item, ratios: list, width: float) -> float:
    """칸 하나에 필요한 높이(px). make_worksheet_base.activity_row_heights(accurate=True)의 칸 셈과 같다"""
    from make_hwpx_design import size_height
    design = item.design
    pt = size_height(design.size if design and design.size else "normal") / 100
    pt = max([pt, *(size_height(piece.get("size", "normal")) / 100 for piece in item.content
                    if isinstance(piece, dict) and "run" in piece)])
    pad = design.pad if design and design.pad else (6.8, 6.8, 1.88, 1.88)
    usable = width * sum(ratios[item.col:item.col + item.colspan]) / sum(ratios) - sum(pad[:2])
    pitch = pt * PX_PER_PT * (design.spacing if design and design.spacing else 130) / 100
    lines = wrapped_lines(item.text, usable, pt) if item.text else 0
    choice = choice_lines(item, table_px(width) * sum(ratios[item.col:item.col + item.colspan]) / sum(ratios)
                          - sum(pad[:2]), pt)
    text_height = min(lines, choice or lines) * pitch + sum(pad[2:]) if item.text else 0
    height = max(item.lines * 32, text_height, design.height_px if design and design.height_px else 0)
    for piece in item.content:
        if isinstance(piece, dict) and "shape" in piece:
            height = max(height, piece.get("h", 0) + 8)
    return height


def table_rows4(block: dict, width: float) -> list:
    """부품 조합 표의 행 높이(px). 두 단 표(keep_together)는 합친 칸이 짧은 것부터 보고, 모자란 높이를 그 칸의
    마지막 행에만 더한다. 고르게 나누면 짧은 칸과 긴 칸이 엇갈리는 두 단 표에서 같은 높이를 두 번 센다
    (2026-12-04 실측 840문서·표 14,899개: 두 단 표 16개가 낮아지고 실측보다 작아진 표 0). 다른 표는 예전 셈"""
    if not block.get("keep_together"):
        return activity_row_heights(block, width, accurate=True)
    from make_hwpx_cells import layout_table
    activity_row_heights(block, width, accurate=True)            # widths 검사(잘못된 표는 예전과 같은 오류)
    cells, columns = layout_table(_without_fonts(block["rows"]), 0)
    ratios = block.get("widths") or [1] * columns
    explicit = {}
    for item in cells:
        if item.rowspan == 1 and item.design and item.design.height_px:
            explicit[item.row] = max(explicit.get(item.row, 0), item.design.height_px)
    heights = [explicit.get(row, 24.0) for row in range(len(block["rows"]))]
    for item in sorted(cells, key=lambda cell: cell.rowspan):
        start, end = item.row, item.row + item.rowspan
        heights[end - 1] += max(0, _cell_need(item, ratios, width) - sum(heights[start:end]))
    return heights


def units_at(block: dict, width: float) -> list:
    """make_worksheet_base.activity_units 와 같은 셈을 본문 폭 width(px)로"""
    height = activity_height(block, width)
    if block["type"] != "table":
        return [height]
    if block.get("keep_together"):
        gap = block.get("gap_px", [6, 6])
        return [sum(table_rows4(block, width)) + (sum(gap) if isinstance(gap, (list, tuple)) else gap * 2) + 1.34]
    rows = activity_row_heights(block, width, accurate=True)
    if len(rows) == 1 or sum(rows) <= 200:
        return [height]
    from make_hwpx_cells import layout_table
    cells, _ = layout_table(_without_fonts(block["rows"]), 0)
    units, start, end = [], 0, 1
    while start < len(rows):
        for index in range(start, end):
            end = max([end, *(cell.row + cell.rowspan for cell in cells if cell.row == index)])
        while any(cell.row < end < cell.row + cell.rowspan for cell in cells):
            end = max(cell.row + cell.rowspan for cell in cells if cell.row < end)
        units.append(sum(rows[start:end]))
        start, end = end, end + 1
    units[0] += height - sum(rows)
    return units


def gap_extra(block: dict, width: float = 698, gen4: bool = False) -> float:
    """두 단 표의 빈 틈 칸 행이 한글에서 늘어나는 만큼(px). gen4: 부품 조합 표 행 높이 셈(table_rows4)"""
    if block["type"] != "table" or not block.get("keep_together"):
        return 0.0
    from make_hwpx_cells import layout_table
    rows = table_rows4(block, width) if gen4 else activity_row_heights(block, width, accurate=True)
    cells, _ = layout_table(_without_fonts(block["rows"]), 0)
    raw = [c for r in block["rows"] for c in r]
    bare = {cell.row for cell, spec in zip(cells, raw) if cell.rowspan == 1 and bare_gap(spec)}
    return sum(max(0.0, GAP_MIN - rows[r]) for r in bare)


def block_units(block: dict, side: int, gen4: bool) -> list:
    """한 부품이 한글 쪽에서 차지하는 높이 단위(px, 단위 사이에서만 쪽이 나뉜다)"""
    if block.get("design3_round") and not any(c.get("rowspan", 1) > 1 for row in block["rows"] for c in row):
        inner = (PAGE_W - 2 * side) - 2 * TABLE_OUT - 600 - 2 * round(4 * MM) - 400
        est = sum(activity_row_heights(block, inner / PX, accurate=True)) * PX * 1.25 + 2 * round(4 * MM) + 600
        if est <= ROUND_LIMIT:
            return [est / PX + 6 + 1.34]
    width = body_width(side) if gen4 else 698
    u = units_at(block, width) if gen4 else activity_units(block)
    return [u[0] + gap_extra(block, width, gen4), *u[1:]] if len(u) == 1 else u


# 한글 실측 보정(2026-12-10, 1쪽 끝에 줄 칸을 한 줄씩 더해 넘어가는 자리를 잰 27벌):
# 옛 변주·컬러 디자인은 어림이 쪽 높이의 0.995~1.0배에서 실제로 넘어가 그대로 둔다.
# 부품 조합(gen 4)은 잰 4벌 모두 어림 1.005~1.045배까지 한 쪽에 들어가(어림이 실제보다 크다) 1% 만 풀어 준다
GEN4_SLACK = 1.01


def flow(blocks: list, capacity: float, side: int, gen4: bool = False) -> tuple[int, float]:
    """(쪽 수, 마지막 쪽 사용 높이 px). make_worksheet_base.activity_flow 와 같은 넘김 규칙"""
    count, used = 1, 0.0
    if gen4:
        capacity *= GEN4_SLACK
    for i, block in enumerate(blocks):
        if block["type"] == "page_break":
            count, used = count + 1, 0.0
            continue
        u = block_units(block, side, gen4)
        reserve = 0
        if block.get("keep_with_next") and i + 1 < len(blocks) and blocks[i + 1]["type"] != "page_break":
            reserve = block_units(blocks[i + 1], side, gen4)[0]
        if used and sum(u) + reserve <= capacity and used + sum(u) + reserve > capacity:
            count, used = count + 1, 0.0
        for h in u:
            if used and used + h > capacity:
                count, used = count + 1, 0.0
            while h > capacity:
                count += 1
                h -= capacity
            used += h
    return count, used


_TARGET: list = [None]                  # 입력이 정한 쪽 수(doc.pages). target_pages() 안에서만 값이 있다


@contextmanager
def target_pages(pages):
    """입력이 쪽 수를 정했으면(틀의 1쪽·2쪽) 그 쪽 수를 넘는 것을 넘침으로 본다. 정하지 않았으면 예전과 같다."""
    previous = _TARGET[0]
    _TARGET[0] = pages if isinstance(pages, int) and not isinstance(pages, bool) and pages >= 1 else None
    try:
        yield
    finally:
        _TARGET[0] = previous


def page_limit(blocks: list) -> int:
    """넘쳤다고 볼 쪽 수 한도: 쪽 나눔 수 + 1, 적어도 입력이 정한 쪽 수(정하지 않았으면 2쪽 — 예전처럼)"""
    return max(_TARGET[0] or 2, 1 + sum(1 for b in blocks if b["type"] == "page_break"))


def overflows(blocks: list, capacity: float, side: int, gen4: bool) -> bool:
    return flow(blocks, capacity, side, gen4)[0] > page_limit(blocks)


def writing_room(blocks: list, index: int, capacity: float, side: int, gen4: bool) -> float:
    """쪽 끝 쓰기 칸(blocks[index]) 앞까지 쓴 뒤 그 쪽에 남는 높이(px, 어림 여유를 뺌). 앞 내용이 이미 넘쳤으면 0"""
    page = 1 + sum(1 for b in blocks[:index] if b["type"] == "page_break")
    count, used = flow(blocks[:index], capacity, side, gen4)
    if count > page:
        return 0.0
    return max(0.0, capacity - used - max(48, used * 0.08))


def fit_writing(block: dict, kind: str, room: float, side: int, gen4: bool) -> None:
    """쪽 끝 쓰기 칸이 남는 높이(room)보다 크면 줄(lines)을 끝에서부터 빼거나 칸(space) 높이를 줄인다.
    줄은 글이 든 머리 행들과 쓰기 줄 하나까지 남긴다"""
    if kind == "lines":
        writing = [all(c.get("text", "") == "" and not c.get("content") for c in row if not c.get("d4_plain")) for row in block["rows"]]
        keep = writing.index(True) + 1 if True in writing else len(block["rows"])
        while len(block["rows"]) > keep and sum(block_units(block, side, gen4)) > room:
            block["rows"].pop()
        return
    over = sum(block_units(block, side, gen4)) - room
    cell = block["rows"][-1][-1]
    if over > 0 and cell.get("height_px"):
        cell["height_px"] = max(40, cell["height_px"] - over)


def fill_writing(blocks: list, capacity: float, side: int, gen4: bool, grow, compact: bool = True) -> list:
    """쪽 끝 쓰기 칸(fill_to_page)을 남는 높이만큼 늘리는 공통 흐름. grow(block, kind, extra)가 칸을 늘린다.
    예전 셈(activity_flow)대로 늘린 뒤, 한글 어림으로 쪽 한도를 넘을 때만 되돌려 다시 맞춘다(2026-12-04 3쪽 넘김 고침):
    남는 자리에 안 들어가면 줄(lines)·칸(space)을 줄이고, 예전 셈으로 다음 쪽에 밀리면 늘리지 않고, 늘려도 한글 어림의 남는 자리까지만"""
    from copy import deepcopy
    from make_worksheet_base import activity_flow
    for index, block in enumerate(blocks):
        if block["type"] == "page_break":
            continue
        kind = block.pop("fill_to_page", None)
        if not kind:
            continue
        if index + 1 < len(blocks) and blocks[index + 1]["type"] != "page_break":
            raise ValueError("fill은 쪽의 마지막 lines/space 부품에만 쓸 수 있음(closing도 none으로 지정)")
        before, _ = activity_flow(blocks[:index], capacity=capacity, compact=compact)
        count, used = activity_flow(blocks[:index + 1], capacity=capacity, compact=compact)
        # 누적 높이의 나머지 대신, 행·통째 이동·자동 넘김을 모두 반영한다.
        extra = max(0, capacity - used - max(48, used * 0.08))
        original = deepcopy(block)
        grow(block, kind, extra)
        if not overflows(blocks, capacity, side, gen4):
            continue
        blocks[index] = block = original
        room = writing_room(blocks, index, capacity, side, gen4)
        base = sum(block_units(block, side, gen4))
        if base > room:
            fit_writing(block, kind, room, side, gen4)
        elif count == before:
            grow(block, kind, min(extra, room - base))
    return blocks


WRITING_MIN = 80                        # 줄여도 남길 쓰기 칸 높이(px)


def _writing_cell(block: dict):
    """쪽 끝 빈 쓰기 칸(글 없는 높은 칸, 머리말 '내 생각' 같은 짧은 꾸밈 글은 있어도 됨)이면 그 칸, 아니면 None"""
    if block["type"] != "table" or not block.get("rows"):
        return None
    cells = [c for c in block["rows"][-1] if not c.get("d4_plain")]
    cell = cells[0] if len(cells) == 1 else None
    if cell and cell.get("text", "") == "" and (cell.get("height_px") or 0) > WRITING_MIN:
        return cell
    return None


def squeeze(blocks: list, capacity: float, side: int, gen4: bool) -> int:
    """쪽 한도(page_limit)를 넘을 학습지만 넘치는 쪽을 맞춘다(글자 크기는 그대로). 넘치는 쪽마다 차례로
    ① 두 단 표의 빈 틈 칸을 작은 칸으로(한글 약 17px → 4px) ② 그래도 넘치면 그 쪽 끝의 빈 쓰기 칸을 넘친 만큼과 어림 여유만큼 낮춘다(80px 까지).
    바꾼 칸 수를 돌려준다(넘치지 않으면 0, 아무것도 바꾸지 않음)"""
    if not overflows(blocks, capacity, side, gen4):
        return 0
    pages, page = [], []
    for block in blocks:
        if block["type"] == "page_break":
            pages.append(page)
            page = []
        else:
            page.append(block)
    pages.append(page)
    changed = 0
    for page in pages:
        if not page or flow(page, capacity, side, gen4)[0] <= 1:
            continue
        for block in page:
            if block["type"] == "table" and block.get("keep_together"):
                for row in block["rows"]:
                    for cell in row:
                        if bare_gap(cell) and cell.get("edges") == "none":
                            cell.update(TIGHT_GAP)
                            changed += 1
        cell = _writing_cell(page[-1])
        if cell is None or flow(page, capacity, side, gen4)[0] <= 1:
            continue
        total = sum(sum(block_units(b, side, gen4)) for b in page)
        need = total - capacity + max(48, total * 0.08)     # 쪽 끝 쓰기 칸 채우기와 같은 어림 여유
        if need > 0:
            cell["height_px"] = max(WRITING_MIN, cell["height_px"] - need)
            changed += 1
    return changed

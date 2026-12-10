"""얇은 다음 쪽 머리·자료 붙임 상자·모눈: 모두 편집 가능한 표로 만든다."""

import math


def thin_header(part, look):
    title = part.get("title", part.get("text"))
    if not isinstance(title, str) or not title.strip():
        raise ValueError("thin_header에는 title이 필요함")
    return {"type": "table", "widths": [72, 28], "keep_with_next": True, "gap_px": [0, 4],
            "rows": [[{"text": title, "bold": True, "color": look.dark, "edges": "bottom_thick",
                       "edge_color": look.dark, "align": "left"},
                      {"text": part.get("name", "이름: (             )"), "edges": "bottom",
                       "edge_color": look.line, "align": "right"}]]}


def paste_box(part, look):
    lines = part.get("lines", 5)
    if isinstance(lines, bool) or not isinstance(lines, int) or not 1 <= lines <= 30:
        raise ValueError("paste_box.lines는 1~30 정수여야 함")
    return {"type": "table", "widths": [100], "rows": [[{
        "text": part.get("text", "자료를 붙이세요."), "lines": lines,
        "edges": {side: ["DASH", 0.25, look.line] for side in ("left", "right", "top", "bottom")},
        "align": "center", "valign": "center"}]]}


def graph_paper(part, look):
    cols, rows, pitch = part.get("cols", 24), part.get("rows", 8), part.get("cell_px", 24)
    for name, value, limit in (("cols", cols, 30), ("rows", rows, 100)):
        if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= limit:
            raise ValueError(f"graph_paper.{name}는 1~{limit} 정수여야 함")
    if isinstance(pitch, bool) or not isinstance(pitch, (int, float)) or not math.isfinite(pitch) or not 8 <= pitch <= 40:
        raise ValueError("graph_paper.cell_px는 8~40 숫자여야 함")
    if cols * pitch > (look.column_width or 672):
        raise ValueError("모눈 너비가 본문보다 넓음 — cols 또는 cell_px를 줄이세요")
    return {"type": "table", "widths": [1] * cols, "width_px": cols * pitch, "gap_px": [3, 3],
            "rows": [[{"text": "", "size": 1, "spacing": 100, "height_px": pitch,
                       "pad_px": [0, 0, 0, 0], "edges": "all", "edge_color": look.line}
                      for _ in range(cols)] for _ in range(rows)]}


# ---------------------------------------------------------------- 학교급 기본 학습지 부품 (③ 2026-12-03)
# 초등 저학년(f23)의 칸 공책 따라 쓰기와 그림 붙이는 칸. 모두 한글에서 고칠 수 있는 표 칸이다(그림·글상자 없음).

NB_SQUARE_PX = 44           # 공책 한 칸(정사각형) 크기
NB_LABEL_PX = 96            # 왼쪽 안내 글 칸
NB_GAP_PX = 14              # 낱말 사이 빈 열
NB_SAMPLE_COLOR = "#5F6B7A"  # 흐린 견본 글자(대비 4.5:1 이상)
ANSWER_BLUE = "#1D4ED8"      # 교사용 답 색(make_worksheet_concept.ANS 와 같음)
PICTURE_PX = 104            # 그림 붙이는 칸 높이
NB_MAX_LETTERS = 12


def _nb_edges(look, top, bottom, left, right):
    """공책 작은 칸의 네 변: 바깥은 실선, 가운데 안내선은 점선."""
    solid, dot = ["SOLID", 0.4, look.dark], ["DOT", 0.25, look.line]
    return {"top": solid if top else dot, "bottom": solid if bottom else dot,
            "left": solid if left else dot, "right": solid if right else dot}


def notebook(part, look):
    """낱말 따라 쓰기: 낱말마다 위 줄은 흐린 견본 글자 칸, 아래 줄은 같은 수의 빈 칸(2×2 점선 안내선).
    입력 {"kind": "notebook", "label": "낱말을 따라 써요.", "words": ["씨앗", "떡잎"]}"""
    words = part.get("words")
    if not isinstance(words, list) or not words or not all(isinstance(w, str) and w.strip() for w in words):
        raise ValueError("notebook.words는 낱말 글 목록이어야 함")
    letters = sum(len(w.strip()) for w in words)
    if letters > NB_MAX_LETTERS:
        raise ValueError(f"notebook 낱말 글자 수는 모두 합쳐 {NB_MAX_LETTERS}자 이하여야 함")
    half = NB_SQUARE_PX / 2
    widths, top, upper, lower = [NB_LABEL_PX], [], [], []
    label = {"text": part.get("label", "낱말을 따라 써요."), "rowspan": 3, "edges": "none", "valign": "center",
             "align": "left", "pad_px": [0, 8, 0, 0]}
    top.append(label)
    for index, word in enumerate(w.strip() for w in words):
        if index:
            widths.append(NB_GAP_PX)
            top.append({"text": "", "rowspan": 3, "edges": "none"})
        for char in word:
            widths += [half, half]
            top.append({"text": char, "colspan": 2, "height_px": NB_SQUARE_PX, "edges": _nb_edges(look, 1, 1, 1, 1),
                        "color": NB_SAMPLE_COLOR, "size": 20, "align": "center", "align_fixed": True, "valign": "center",
                        "pad_px": [0, 0, 0, 0], "spacing": 100})
            for row, is_top in ((upper, True), (lower, False)):
                for is_left in (True, False):
                    row.append({"text": "", "height_px": half, "pad_px": [0, 0, 0, 0], "size": 1, "spacing": 100,
                                "edges": _nb_edges(look, is_top, not is_top, is_left, not is_left)})
    total = sum(widths)
    width = min(total, look.column_width or 698)
    return {"type": "table", "widths": widths, "width_px": width, "gap_px": [3, 3],
            "rows": [top, upper, lower]}


def pictures(part, look):
    """그림 붙이는 칸 줄 + 아래 ( ) 답 칸. 칸마다 AI가 쓴 그림 설명 글이 있고 그림은 교사가 넣는다.
    입력 {"kind": "pictures", "items": [{"text": "꽃이 핀 강낭콩", "answer": "3"}, ...]}"""
    items = part.get("items")
    if not isinstance(items, list) or not 2 <= len(items) <= 5:
        raise ValueError("pictures.items는 2~5개여야 함")
    dash = {side: ["DASH", 0.25, look.dark] for side in ("left", "right", "top", "bottom")}
    pics, marks = [], []
    for item in items:
        item = {"text": item} if isinstance(item, str) else item
        if not isinstance(item, dict) or not str(item.get("text", "")).strip():
            raise ValueError("pictures.items마다 그림 설명 text가 필요함")
        pics.append({"text": f"그림 붙이는 곳\n**{item['text']}**", "height_px": PICTURE_PX, "edges": dash,
                     "align": "center", "align_fixed": True, "valign": "center", "size": 9, "mark_color": look.dark})
        answer = item.get("answer")
        shown = f"(  **{answer}**  )" if look.teacher and answer not in (None, "") else "(          )"
        marks.append({"text": shown, "edges": "all", "edge_color": look.line, "align": "center", "align_fixed": True, "valign": "center",
                      "height_px": 34, **({"mark_color": ANSWER_BLUE} if look.teacher else {})})
    return {"type": "table", "widths": [1] * len(items), "rows": [pics, marks]}

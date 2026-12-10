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

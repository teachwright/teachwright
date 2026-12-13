"""교사용에 답이 비는 칸 세기 (make_worksheet.unanswered 가 쓴다)."""

from __future__ import annotations

from make_worksheet_base import BLANK_MARK, TYPED_BLANK, has_answer


def open_cells(part: dict) -> int:
    """답이 적히지 않은 칸 수. 인쇄된 글이나 [[답]]이 있는 칸은 세지 않는다."""
    kind = part.get("kind")
    if kind == "columns":
        return sum(open_cells(child) for col in part["cols"] for child in col)
    if kind == "question":
        return int(not has_answer(part.get("item", {}).get("answer")))
    if kind in ("lines", "space", "challenge"):
        return 0 if has_answer(part.get("answer")) else 1
    if kind == "frame":
        return 0 if has_answer(part.get("answer")) or BLANK_MARK.search(part.get("text", "")) else 1
    if kind == "text":
        return len(TYPED_BLANK.findall(part["text"]))
    if kind == "labels":
        return sum(_is_open(value) or isinstance(value, int) for _, value in part["rows"])
    if kind == "grid":
        return sum(_is_open(value) for row in part["rows"] for value in row)
    if kind == "pictures":
        return sum(isinstance(item, dict) and not has_answer(item.get("answer")) for item in part["items"])
    if kind == "steps":
        return sum(isinstance(item, dict) and "lines" in item and not has_answer(item.get("answer"))
                   for item in part["items"])
    return 0


def _is_open(value) -> bool:
    return value == "" or (isinstance(value, dict) and "text" not in value and not value.get("m")   # 글 칸·가려진 자리는 답 칸이 아님
                           and not has_answer(value.get("answer")))

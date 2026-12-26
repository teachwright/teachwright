"""fill_exam.py의 자료 틀(panel): 신문 기사, 누리집 화면, 탐구 카드. 표준 라이브러리만 쓴다.

머리 띠가 있는 칸 하나에 사진·그림·글을 함께 담는다. 한글 표라서 교사가 글을 고칠 수 있다.

    "panel": {"kind": "신문", "title": "○○신문", "side": "19○○년 ○월 ○일", "headline": "굵은 기사 제목", "lines": ["기사 글"]}
    "panel": {"kind": "누리집", "title": "역사 누리집 > 자료실", "picture": {"file": "사진.jpg", "width_mm": 60, "caption": "사진 설명", "credit": "…"}, "lines": ["○ …"]}
    "panel": {"kind": "카드", "title": "탐구 카드", "figure": {"svg": "그림.svg"}, "lines": ["○ …"]}

- title은 꼭 적는다. lines, picture, figure 가운데 하나는 있어야 한다. side(날짜 등)와 headline은 없어도 된다.
- 순서는 headline, picture, figure, lines이다. 틀을 그리는 일은 fill_exam_grid.py의 panel_part가 한다.
"""

from __future__ import annotations

from fill_exam_figure import check_figure, figure_words
from fill_hwpx import FillError, is_text

KINDS = ("신문", "누리집", "카드")
PANEL_KEYS = {"kind", "title", "side", "headline", "picture", "figure", "lines"}


def check_panel(value: object, where: str, check_pictures) -> None:
    if not isinstance(value, dict) or set(value) - PANEL_KEYS or value.get("kind") not in KINDS:
        raise FillError(f'{where}: panel은 {{"kind": "{"/".join(KINDS)}", "title": "이름", "lines": ["글"]}} 꼴이어야 함')
    for name in ("title", "side", "headline"):
        if (name == "title" or name in value) and not (is_text(value.get(name)) and str(value[name]).strip()):
            raise FillError(f"{where}: panel의 {name}에 글을 적어 주세요")
    if not {"lines", "picture", "figure"} & set(value):
        raise FillError(f"{where}: panel에 lines, picture, figure 가운데 하나는 있어야 함")
    lines = value.get("lines", ["글"])
    if not isinstance(lines, list) or not lines or not all(is_text(line) and str(line).strip() for line in lines):
        raise FillError(f"{where}: panel의 lines는 글 목록이어야 함")
    if "picture" in value:
        check_pictures(value["picture"], where)
    if "figure" in value:
        check_figure(value["figure"], where)


def panel_words(panel: dict) -> list[str]:
    """자료 틀에 찍히는 글. 출처(credit)는 찍히지 않아 뺀다."""
    pictures = panel.get("picture") or []
    pictures = pictures if isinstance(pictures, list) else [pictures]
    return [str(panel[name]) for name in ("title", "side", "headline") if panel.get(name)] + [
        *map(str, panel.get("lines", [])), *(str(one["caption"]) for one in pictures if isinstance(one, dict) and one.get("caption")),
        *(figure_words(panel["figure"]) if panel.get("figure") else [])]

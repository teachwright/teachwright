"""교사용 정답지 (2026-12-04 교사용 정답지 분리).

사용자: "교사용은 기존 학습지에 연결하지말고 별도로 1쪽 짜리 학습지면 2페이지부터, 2쪽 짜리면 3페이지부터
이렇게 새쪽으로 시작해서 정답-해설-채점 기준을 달아"

교사용 파일 = 학습지 쪽(학생용과 같은 칸 + 답 칸·빈칸 안의 정답) + 새 쪽에서 시작하는 '정답과 해설' 쪽.
- 정답지 줄은 make_worksheet_answer_rows.py 한 곳에서 뽑는다. 입력에 teacher_sheet(줄 목록)가 있으면 그것을 쓰고,
  없으면 입력에서 바로 뽑는다. 여기에는 줄 뽑기 코드를 두지 않는다(그리기만).
- 끼운 답 때문에 학습지 쪽의 예상 쪽 수(make_worksheet_pages.flow)가 학생용보다 늘면 학습지 쪽은 학생용 칸 그대로 둔다
  (답은 정답지에만). 쪽 수 같음이 먼저다.
- 정답지: 쪽 나눔 → 제목 줄('정답과 해설' | 학습지 제목) → 교육과정·성취기준 표(있을 때) → 표 하나
  (번호 | 정답 | 해설 | 채점 기준, 머리 줄은 쪽마다 되풀이, 묶음이 바뀌면 띠 한 줄). 그 디자인의 주색·글꼴,
  굵은 바깥선·진한 머리 채움·닫힌 테두리(tpl/DESIGN-POWER.md). 글과 표만이라 한글에서 그대로 고칠 수 있다.
"""

from __future__ import annotations

import make_worksheet_answer_rows

SHEET_KEY = "teacher_sheet"
ROWS_MAX = 400                      # 정답지 줄 상한(지나치게 큰 입력 막기)
TEXT_MAX = 2000                     # 칸 글 상한(자)
WHITE, BLACK = "#FFFFFF", "#000000"
ANSWER_BLUE = "#1D4ED8"            # 교사용 답 색(make_worksheet_base.ANS, house-style.md)
WIDTHS = [11, 33, 34, 22]           # 번호 | 정답 | 해설 | 채점 기준 (%)
HEAD = ("번호", "정답", "해설", "채점 기준")
PAD = [7, 7, 4, 4]
OUTER_MM, INNER_MM, HEAD_RULE_MM = 0.8, 0.3, 0.7
BODY_PT, TITLE_PT = 10, 17


# ---------------------------------------------------------------- 줄 가져오기

def _clip(value) -> str:
    text = value if isinstance(value, str) else "" if value is None else str(value)
    return text[:TEXT_MAX]


def sheet_rows(doc: dict) -> list[dict]:
    """정답지 줄: 입력의 teacher_sheet 또는 입력에서 뽑은 줄. 모양을 검사해 그릴 값만 남긴다."""
    raw = doc.get(SHEET_KEY)
    if raw is None:
        raw = make_worksheet_answer_rows.rows({key: value for key, value in doc.items() if key != SHEET_KEY})
    if not isinstance(raw, list):
        raise ValueError("teacher_sheet 는 정답지 줄의 목록이어야 함")
    rows = []
    for item in raw[:ROWS_MAX]:
        if not isinstance(item, dict):
            raise ValueError("teacher_sheet 의 줄은 { } 모양이어야 함")
        show = item.get("show") if isinstance(item.get("show"), dict) else {}
        rows.append({"no": _clip(item.get("no")), "group": _clip(item.get("group")),
                     **{key: _clip(show.get(key, item.get(key))) for key in ("answer", "explain", "point")}})
    return rows


# ---------------------------------------------------------------- 색

def _rgb(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    return int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)


def _hex(rgb) -> str:
    return "#" + "".join(f"{max(0, min(255, round(c))):02X}" for c in rgb)


def mix(color: str, other: str, share: float) -> str:
    """color 를 share 만큼, other 를 나머지만큼 섞는다."""
    a, b = _rgb(color), _rgb(other)
    return _hex(share * x + (1 - share) * y for x, y in zip(a, b))


def _luminance(color: str) -> float:
    def channel(c):
        c /= 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (channel(c) for c in _rgb(color))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: str, b: str) -> float:
    hi, lo = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def strong(color: str) -> str:
    """흰 글이 또렷한(대비 4.5 이상) 진한 주색. 옅은 주색은 검정을 섞어 진하게 한다."""
    share = 1.0
    while contrast(color if share == 1.0 else mix(color, BLACK, share), WHITE) < 4.5 and share > 0.3:
        share -= 0.1
    return color if share == 1.0 else mix(color, BLACK, share)


# ---------------------------------------------------------------- 모양(디자인의 주색·글꼴)

def sheet_style(doc: dict, spec: dict) -> dict:
    """정답지 색·글꼴: 그 학습지 디자인의 주색과 글꼴을 따른다. 개념 정리는 개념 정리 남색·명조 제목."""
    from make_worksheet_base import INK, NAVY, SERIF, SKY, TINT
    fonts = {"title": None, "body": None}
    if "topics" in doc or not doc.get("theme"):
        # 테마가 없는 학습지는 고정 하우스 스타일 색 그대로(house-style.md): 진한 파랑 머리, 옅은 하늘색 띠
        if "topics" in doc:
            fonts["title"] = SERIF
        return {"dark": NAVY, "tint": SKY, "band": TINT, "ink": INK, "fonts": fonts}
    else:
        from make_worksheet_theme import FACES, Look
        look = Look.from_theme(doc.get("theme"), True)
        main, ink = look.dark, look.ink or BLACK
        if spec.get("design4"):
            fonts = {"title": "d4_title", "body": "d4_body"}
        elif spec.get("design3"):
            fonts = {"title": "d3_title", "body": "d3_body"}
        elif look.themed and not look.styles:
            fonts = {"title": FACES.get(look.title_font or look.body_font or ""),
                     "body": FACES.get(look.body_font or "")}
    dark = strong(main if isinstance(main, str) and main.startswith("#") and len(main) == 7 else NAVY)
    return {"dark": dark, "tint": mix(dark, WHITE, 0.18), "band": mix(dark, WHITE, 0.30),
            "ink": ink if contrast(ink, WHITE) >= 4.5 else BLACK, "fonts": fonts}


def _edges(style: dict, top: float, bottom: float, left: float, right: float) -> dict:
    return {side: ["SOLID", width, style["dark"]] for side, width in
            (("top", top), ("bottom", bottom), ("left", left), ("right", right))}


def _cell(text: str, style: dict, *, role: str = "body", **options) -> dict:
    cell = {"text": text, "size": TITLE_PT if role == "title" else BODY_PT, "pad_px": list(PAD), "valign": "center",
            "color": style["ink"], **options}
    font = style["fonts"]["title" if role == "title" else "body"]
    if font:
        cell["font"] = font
    return cell


# ---------------------------------------------------------------- 정답지 블록

def _title_table(title: str, style: dict) -> dict:
    sides = _edges(style, OUTER_MM, OUTER_MM, OUTER_MM, OUTER_MM)
    row = [_cell("정답과 해설", style, role="title", fill=style["dark"], color=WHITE, bold=True, align="center",
                 edges={**sides, "right": ["SOLID", INNER_MM, style["dark"]]}),
           _cell(title, style, role="title", fill=style["tint"], color=style["dark"], bold=True,
                 edges={**sides, "left": ["SOLID", INNER_MM, style["dark"]]})]
    return {"type": "table", "widths": [26, 74], "keep_with_next": True, "gap_px": [0, 6], "rows": [row],
            "ws_answer_sheet": "title"}


def _info_table(doc: dict, style: dict) -> dict | None:
    from make_worksheet_base import text_list
    pairs = []
    if doc.get("curriculum"):
        pairs.append(("교육과정", str(doc["curriculum"])))
    standards = text_list(doc.get("standards"), "standards")
    if standards:
        pairs.append(("성취기준", "\n".join(standards)))
    if not pairs:
        return None
    rows = []
    for index, (label, text) in enumerate(pairs):
        top = OUTER_MM if index == 0 else INNER_MM
        bottom = OUTER_MM if index == len(pairs) - 1 else INNER_MM
        rows.append([_cell(label, style, fill=style["tint"], color=style["dark"], bold=True, align="center",
                           edges=_edges(style, top, bottom, OUTER_MM, INNER_MM)),
                     _cell(text, style, edges=_edges(style, top, bottom, INNER_MM, OUTER_MM))])
    return {"type": "table", "widths": [16, 84], "gap_px": [0, 6], "rows": rows, "ws_answer_sheet": "info"}


def _answer_table(rows: list[dict], style: dict) -> dict:
    last_col = len(HEAD) - 1

    def sides(col: int, top: float, bottom: float) -> dict:
        return _edges(style, top, bottom, OUTER_MM if col == 0 else INNER_MM, OUTER_MM if col == last_col else INNER_MM)

    head = [_cell(text, style, fill=style["dark"], color=WHITE, bold=True, align="center", header=True, shade=False,
                  edges=sides(col, OUTER_MM, HEAD_RULE_MM)) for col, text in enumerate(HEAD)]
    body, group = [], None
    for row in rows:
        if row["group"] and row["group"] != group:
            group = row["group"]
            body.append([_cell(group, style, fill=style["band"], color=style["dark"], bold=True, colspan=len(HEAD),
                               edges=_edges(style, INNER_MM, INNER_MM, OUTER_MM, OUTER_MM))])
        body.append([
            _cell(row["no"], style, fill=style["tint"], color=style["dark"], bold=True, align="center", edges=sides(0, INNER_MM, INNER_MM)),
            _cell(row["answer"], style, color=ANSWER_BLUE if contrast(ANSWER_BLUE, WHITE) >= 4.5 else style["ink"], bold=True,
                  edges=sides(1, INNER_MM, INNER_MM)),
            _cell(row["explain"], style, edges=sides(2, INNER_MM, INNER_MM)),
            _cell(row["point"], style, edges=sides(3, INNER_MM, INNER_MM))])
    if not body:
        body.append([_cell("정답을 단 칸이 없습니다.", style, colspan=len(HEAD), align="center",
                           edges=_edges(style, INNER_MM, OUTER_MM, OUTER_MM, OUTER_MM))])
    for cell in body[-1]:           # 표 아래 끝도 굵은 바깥선으로 닫는다
        cell["edges"] = {**cell["edges"], "bottom": ["SOLID", OUTER_MM, style["dark"]]}
    return {"type": "table", "widths": list(WIDTHS), "split_rows": True, "gap_px": [0, 0], "rows": [head, *body],
            "ws_answer_sheet": "answers"}


def sheet_blocks(doc: dict, rows: list[dict], style: dict) -> list[dict]:
    """쪽 나눔 + 정답지 블록들. 쪽 나눔은 한글 문단의 쪽 나눔이 된다(다음 블록 문단에 pageBreak)."""
    from make_worksheet_base import plain_blank
    title = plain_blank(str(doc.get("title") or ""), True)
    info = _info_table(doc, style)
    return [{"type": "page_break", "ws_answer_sheet": "break"}, _title_table(title, style),
            *([info] if info else []), _answer_table(rows, style)]


# ---------------------------------------------------------------- 교사용 명세

def worksheet_pages(spec: dict, doc: dict) -> int | None:
    """학습지 쪽의 예상 쪽 수(make_worksheet_pages.flow). 셀 수 없는 모양이면 None"""
    from make_worksheet_pages import flow, page_frame
    blocks = [b for b in spec["blocks"] if not b.get("ws_answer_sheet")]
    try:
        capacity, side, gen4 = page_frame(doc.get("theme") or {})
        return flow(blocks, capacity, side, gen4)[0]
    except (KeyError, TypeError, ValueError, AttributeError, IndexError):
        return None


def _overflow_notes(spec: dict) -> int:
    return sum(1 for note in spec.get("notes", []) if "넘침" in str(note))


def teacher_spec(doc: dict, build) -> dict:
    """교사용 명세. build(doc, teacher) 는 학습지 쪽 명세를 만드는 함수(make_worksheet 의 한 벌 만들기)."""
    rows = sheet_rows(doc)
    base = {key: value for key, value in doc.items() if key != SHEET_KEY}
    sheet = build(base, True)
    student = build(base, False)
    t_pages, s_pages = worksheet_pages(sheet, base), worksheet_pages(student, base)
    longer = t_pages is not None and s_pages is not None and t_pages > s_pages
    if longer or _overflow_notes(sheet) > _overflow_notes(student):
        # 답을 끼우면 쪽이 늘어나는 학습지: 학습지 쪽은 학생용 칸 그대로, 답은 정답지에만
        sheet = {**student, "notes": [*student.get("notes", []),
                                      "참고: 답을 칸에 넣으면 쪽이 늘어나 교사용 학습지 쪽은 학생용과 같게 두고 답은 정답지에만 넣음"]}
    style = sheet_style(base, sheet)
    return {**sheet, "blocks": [*sheet["blocks"], *sheet_blocks(base, rows, style)]}

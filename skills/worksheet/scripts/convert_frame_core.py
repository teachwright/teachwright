"""틀(layout) + 내용(규격 JSON) (+ 변주) → make_worksheet.py 활동지 입력 JSON 으로 바꾸는 규칙.

칸 종류마다 가장 가까운 부품으로 옮기고, 옮기지 못한 모양은 losses 목록으로 남긴다.
명령 줄과 틀·변주 자료 읽기는 convert_frame.py 가 맡는다. 이 파일은 바꾸는 규칙만 담는다.
"""
from __future__ import annotations

import re
from collections import deque

PX_PER_LINE = 30                      # HTML 쓰기 줄 간격(blocks.writing: rows*30)
OPEN_BLANK = "(            )"         # 생성기 활동지 빈칸과 같은 너비. 답이 없으면 [[ ]] 대신 그대로 둔다
NL = "\n"                            # 교사용 칸 안 줄바꿈
BLANK_MARK = "( )"                    # 내용 JSON 의 빈칸 표시. 정답이 있으면 [[정답]] 으로 바꾼다(학생용은 같은 너비 괄호)
LETTERS = "가나다라마바사아자차"
SQUARE = "□"
CUT_LINE = "- " * 18
ASIDE_WIDTHS = [62, 38]               # HTML .columns.aside (넓은 칸 + 좁은 풀이 칸)
EVEN_WIDTHS = [50, 50]

# ---- 변주 → theme (server/ws-templates.js variantTheme 과 같은 표) ----
HEAD = {"rule": "band", "double": "underline2", "bar": "left_bar", "box": "round_box", "split": "info_box",
        "open": "big_title", "official": "official_table", "notebook": "notebook", "plain": "simple"}
SECTION = {"band": "band", "rule": "underline", "underline": "underline", "tag": "tag", "index": "number01"}
TABLE_HEAD = {"dark": "dark", "tint": "tint", "line": "lines"}
NUMBER = {"box": "box_outline", "bold": "bold_dot", "fill": "box_filled", "big": "big01", "paren": "paren"}
BASE_LINE_PX = 30
BASE_LINE_MM = 0.12
PX_TO_MM = 25.4 / 96
LARGE_SCALE = 1.2


def _px(value) -> float | None:
    try:
        return float(str(value).replace("px", ""))
    except (TypeError, ValueError):
        return None


def variant_theme(variant: dict) -> dict:
    """앱 서버 variantTheme() 과 같은 값. 생성기는 같은 값의 중첩 구조도 받지만 평탄한 값이 우선한다."""
    c, f, s, sp = (variant.get(k, {}) for k in ("colors", "fonts", "shape", "special"))
    line_px, line_w = _px(sp.get("rule_gap")), _px(sp.get("rule_width"))
    keys = ("title_fx", "head_style", "sec_style", "table_style", "num_style", "tag_style", "callout",
            "goal_style", "answer_fill", "write_line", "write_grid", "bullet", "bullet_color")
    styles = {key: sp[key] for key in keys if key in sp}
    theme = {
        "id": variant.get("id"), "name": variant.get("name"),
        "main": c.get("main"), "sub": c.get("sub"), "tint": c.get("tint"), "line": c.get("line"),
        "accent": c.get("accent"),
        "font_title": f.get("title") or "맑은 고딕", "font_body": f.get("body") or "맑은 고딕",
        "head": s["head"] if s.get("head") in ("h_card", "h_frame", "h_center", "h_block") else HEAD.get(s.get("head"), "band"),
        "section": s["sec"] if s.get("sec") in ("s_fill", "s_tag", "s_lines") else SECTION.get(s.get("sec"), "band"),
        "table_head": "t_custom" if s.get("table") == "t_custom" else TABLE_HEAD.get(s.get("table"), "dark"),
        "number": "n_custom" if s.get("num") == "n_custom" else NUMBER.get(s.get("num"), "box_outline"),
        "scale": LARGE_SCALE if sp.get("size") == "large" else 1.0,
        "line_px": line_px or BASE_LINE_PX,
        "line_width": round(line_w * PX_TO_MM, 2) if line_w else BASE_LINE_MM,
        "margin_line": sp.get("notebook_margin"),
    }
    if styles:
        theme["styles"] = styles
    return theme


# ---------------------------------------------------------------- 작은 도우미

def answer_text(value) -> str | None:
    """교사용 정답 글 하나를 정리한다. 비었거나 글이 아니면 None. [[ ]]·줄바꿈은 생성기 표기와 겹치므로 없앤다."""
    if value is None or isinstance(value, (bool, dict, list)):
        return None
    cleaned = re.sub(r"\s+", " ", str(value).replace("[[", "").replace("]]", "")).strip()
    return cleaned or None


def answer_queue(values) -> deque:
    """'( )' 빈칸에 차례로 넣을 정답 줄. 빈 정답은 건너뛰지 않고 빈칸 그대로 둔다(자리를 맞추려고 None)."""
    return deque(answer_text(x) for x in values) if isinstance(values, list) else deque()


def pick(values, index: int) -> str | None:
    """이름 붙은 짝 목록(answers 등)에서 index 번째 정답. 없으면 None."""
    return answer_text(values[index]) if isinstance(values, list) and index < len(values) else None


def pick_cell(rows, r: int, c: int) -> str | None:
    """2차원 정답표(answers)에서 r행 c열의 정답."""
    row = rows[r] if isinstance(rows, list) and r < len(rows) else None
    return pick(row, c)


def blank(text, answers: deque | None = None) -> str:
    """내용의 '( )' 빈칸을 생성기 빈칸으로 바꾼다. answers 가 있으면 글에 나오는 순서대로 [[정답]] 으로(교사용에만 답이 보인다)."""
    def one(_match) -> str:
        found = answers.popleft() if answers else None
        return f"[[{found}]]" if found else OPEN_BLANK
    return re.sub(re.escape(BLANK_MARK), one, str(text))


def px_lines(px: int | None, default: int) -> int:
    return max(1, round(px / PX_PER_LINE)) if px else default


def open_cell(lines: int = 1, answer: str | None = None) -> dict:
    """쓰는 칸. 정답이 있으면 교사용에만 보인다."""
    return {"answer": answer, "lines": lines}


def bold(text: str) -> dict:
    return {"kind": "text", "text": f"**{text}**"}


def prompt(data: dict) -> list[dict]:
    return [{"kind": "text", "text": blank(data["text"])}] if data.get("text") else []


def squares(items) -> str:
    return "    ".join(f"{SQUARE} {x}" for x in items)


def option_cols(options: list[str], narrow: bool) -> int:
    """보기 글 길이로 한 줄에 놓을 보기 수. 두 단 안(narrow)은 폭이 반이다."""
    longest = max((len(x) for x in options), default=0)
    if narrow:
        return len(options) if longest <= 6 else 2 if longest <= 12 else 1
    return len(options) if longest <= 8 else 3 if longest <= 14 else 1


# ---------------------------------------------------------------- 칸 종류별 옮기기
# 모두 (data, setting, narrow) → (부품 목록, 손실 목록). narrow 는 두 단 안이라는 뜻.

def outline(d, s, n):
    parts = []
    for i, group in enumerate(d.get("groups", []), 1):
        found = answer_queue(group.get("answers"))
        parts.append({"kind": "text", "text": f"**{i}. {blank(group['label'], found)}**"})
        parts += [{"kind": "text", "text": f"{LETTERS[j]}. {blank(x, found)}"} for j, x in enumerate(group.get("items", []))]
    return parts, ["outline: 번호 네모 대신 굵은 '1.' 글자"]


def terms(d, s, n):
    items = list(d["items"])
    given = d.get("answers")
    rows = []
    for i in range(0, len(items), 2):
        left = [items[i], open_cell(1, pick(given, i))]
        right = [items[i + 1], open_cell(1, pick(given, i + 1))] if i + 1 < len(items) else [open_cell(), open_cell()]
        rows.append(left + right)
    return [{"kind": "grid", "header": ["핵심어", "뜻 쓰기", "핵심어", "뜻 쓰기"], "widths": [16, 34, 16, 34],
             "rows": rows}], []


def band(d, s, n):
    """가로 흐름 띠 → 머리행이 단계 이름인 한 줄 표. 설명이 없는 칸은 쓰는 칸."""
    items = d["items"]
    found = answer_queue(d.get("answers"))
    row = [blank(x["text"], found) if x.get("text") else open_cell(1, answer_text(x.get("answer"))) for x in items]
    losses = ["band: 칸 사이 화살표·지금 단계 강조 없음(머리행 표로 대신)"]
    return [{"kind": "grid", "header": [x["label"] for x in items], "rows": [row]}], losses


def side(d, s, n):
    found = answer_queue(d.get("answers"))
    text = "\n".join(blank(x, found) for x in d["items"])
    if n:       # 두 단의 좁은 칸: 왼쪽 이름 칸이 없는 '이름 줄 + 글 상자'
        return [{"kind": "source", "label": "정리", "text": text}], []
    return [{"kind": "card", "label": "정리", "text": text}], []


def wordbox(d, s, n):
    return [{"kind": "choices", "label": "보기", "items": list(d["items"])}], []


def blanks(d, s, n):
    found = answer_queue(d.get("answers"))
    return [{"kind": "text", "text": f"{i}. {blank(x, found)}"} for i, x in enumerate(d["items"], 1)], []


def choice(d, s, n):
    parts = []
    for i, q in enumerate(d["items"], s.get("start", 1)):
        options = [blank(x) for x in q.get("options") or []] or [" "] * 5
        item = {"kind": "선택형", "text": blank(q["text"]), "options": options,
                "cols": (min(s["cols"], 3) if n else s["cols"]) if s.get("cols") else option_cols(options, n)}
        if q.get("view"):        # 〈보기〉 상자(ㄱ·ㄴ·ㄷ) — 생성기가 표 칸으로 그린다
            item["view"] = [blank(x) for x in q["view"]]
        if s.get("pictures"):    # 그림 보고 고르기: 보기마다 그림 붙이는 칸(설명 글)
            item["pictures"] = True
        right = q.get("answer")
        if right is not None:      # 틀린 번호도 그대로 넘겨 생성기가 막게 한다. 버리면 답이 빠진 정답지가 나온다(check_worksheet_choice)
            item["answer"] = right
        if q.get("answer_text"):
            item["answer_text"] = q["answer_text"]
        if answer_text(q.get("explain")):
            item["explain"] = answer_text(q["explain"])
        parts.append({"kind": "question", "number": i, "item": item})
    return parts, []


def short(d, s, n):
    if s.get("compact") and not n:
        # 좁은 확인 문제(HTML compact: 문제 오른쪽에 답 칸) → 문제 | 답 표 하나
        rows = [[f"{i}. {blank(q if isinstance(q, str) else q['text'])}", open_cell(1, pick(d.get("answers"), k))]
                for k, (i, q) in enumerate(enumerate(d["items"], s.get("start", 1)))]
        return [{"kind": "grid", "header": ["문제", "답"], "widths": [64, 36], "rows": rows}], []
    parts, rows = [], s.get("rows", 1)
    for k, (i, q) in enumerate(enumerate(d["items"], s.get("start", 1))):
        text = blank(q if isinstance(q, str) else q["text"])
        item = {"kind": "서술형", "text": text, "lines": rows} if rows > 1 else {"kind": "단답형", "text": text}
        if s.get("cells") and rows <= 1:     # 초등 저학년: 칸 공책 답 칸
            item["cells"] = s["cells"]
        extra = {"answer": pick(d.get("answers"), k), "explain": pick(d.get("explains"), k),
                 "point": pick(d.get("points"), k) if rows > 1 else None}
        item.update({key: value for key, value in extra.items() if value})
        parts.append({"kind": "question", "number": i, "item": item})
    return parts, []


def ox(d, s, n):
    parts = []
    for k, (i, q) in enumerate(enumerate(d["items"], s.get("start", 1))):
        item = {"kind": "O·X", "text": blank(q)}
        if s.get("big"):         # 초등 저학년: 큰 O · X 네모 칸
            item["boxes"] = True
        right = pick(d.get("answers"), k)
        if right:
            item["answer"] = right.upper()
        if pick(d.get("explains"), k):
            item["explain"] = pick(d.get("explains"), k)
        parts.append({"kind": "question", "number": i, "item": item})
    return parts, []


def model_answer(d: dict) -> str | None:
    """예시 답(model)과 채점 포인트(point)를 교사용 쓰기 칸에 들어갈 글 하나로 묶는다(줄바꿈으로 나뉜다).
    활동 뒤 교사용 칸(point)을 쓰면 쪽 끝 fill 쓰기 칸이 마지막 부품이 아니게 되므로 쓰기 칸 안에 함께 둔다."""
    model, point = answer_text(d.get("model")), answer_text(d.get("point"))
    return NL.join(x for x in (model, f"채점: {point}" if point else None) if x) or None


def writing_lines(count: int, d: dict) -> dict:
    """쓰기 줄. 예시 답·채점 포인트가 있으면 교사용에 줄마다 나뉘어 들어간다."""
    part = {"kind": "lines", "count": count}
    if model_answer(d):
        part["answer"] = model_answer(d)
    return part


def essay(d, s, n):
    count = px_lines(s.get("height"), s.get("rows", 3))
    return prompt(d) + [writing_lines(count, d)], []


def solve(d, s, n):
    count = px_lines(s.get("height"), s.get("rows", 5))
    losses = ["solve(grid): 모눈 무늬 없음, 빈 상자로 대신"] if s.get("mode") == "grid" else []
    if d.get("items"):
        each = max(2, count // len(d["items"])) if s.get("height") else count
        # 문항 머리(번호 + 문제)와 풀이 칸을 한 표로: 글 문단 + 빈 상자 두 덩이보다 줄 사이가 좁다
        parts = [{"kind": "challenge", "label": f"{i}", "text": blank(q), "lines": each}
                 for i, q in enumerate(d["items"], s.get("start", 1))]
        for k, part in enumerate(parts):
            found = pick(d.get("answers"), k)
            if k == len(parts) - 1 and answer_text(d.get("point")):
                found = NL.join(x for x in (found, f"채점: {answer_text(d['point'])}") if x)
            if found:
                part["answer"] = found
        return parts, losses
    space = {"kind": "space", "lines": count}
    if model_answer(d):
        space["answer"] = model_answer(d)
    return prompt(d) + [space], losses


def source(d, s, n):
    if d.get("text"):
        return [{"kind": "source", "label": "자료", "text": blank(d["text"], answer_queue(d.get("answers")))}], []
    caption = d.get("caption", "자료를 붙이거나 교사가 넣는 곳")
    return ([{"kind": "space", "label": f"{d['placeholder']}\n({caption})", "lines": px_lines(s.get("height"), 5)}],
            ["source: 점선 자리 상자 대신 '이름 칸 + 빈 상자' 한 표(점선·가운데 회색 설명 없음)"])


def table(d, s, n, lines: int = 1):
    headers = d["headers"]
    raw = d.get("rows") or [[""] * len(headers) for _ in range(s.get("count", 3))]
    given = d.get("answers")
    rows = [[blank(c) if c else open_cell(lines, pick_cell(given, r, k)) for k, c in enumerate(row)]
            for r, row in enumerate(raw)]
    return [{"kind": "grid", "header": headers, "rows": rows}], []


def discuss(d, s, n):
    return table(d, s, n, lines=2)


def mind(d, s, n):
    if s.get("mode", "nine") == "nine":
        return _nine(d)
    rows = [[f"**{b['label']}**", blank(b.get("text", "")) or open_cell(2), open_cell(2)] for b in d["branches"]]
    rows.append([f"**{d.get('new_label', '새 가지')}**", open_cell(2), open_cell(2)])
    return ([{"kind": "card", "label": "가운데", "text": d["center"]},
             {"kind": "grid", "header": ["가지", "내용", "덧붙여 쓰기"], "widths": [22, 39, 39], "rows": rows}],
            ["mind(가지 그물): 가운데에서 뻗는 그물 모양 없음, '가운데 카드 + 가지 표'로 대신"])


def _nine(d):
    labels = [b["label"] for b in d.get("branches", [])] + [""] * 8
    center = f"**{d['center']}**"
    rows = [[open_cell(1)] * 3,
            [f"**{labels[3]}**", center, f"**{labels[4]}**"], [open_cell(1), " ", open_cell(1)],
            [f"**{labels[5]}**", f"**{labels[6]}**", f"**{labels[7]}**"], [open_cell(1)] * 3]
    return ([{"kind": "grid", "header": labels[0:3], "widths": [33, 34, 33], "rows": rows}],
            ["mind(3×3): 가운데 칸 진한 바탕·칸마다 이름+쓰기 한 칸 묶음 없음, 이름 줄과 쓰기 줄을 번갈아 둔 표"])


def task(d, s, n):
    count = px_lines(s.get("height"), s.get("rows", 3))
    return ([{"kind": "card", "label": d["label"], "text": f"{d.get('number', 1)}. {blank(d['text'])}"},
             writing_lines(count, d)],
            ["task: 꼬리표 그림(문서 아이콘) 없음, card 로 대신"])


def check(d, s, n):
    return [{"kind": "check", "items": [blank(x) for x in d["items"]]}], []


def stars(d, s, n):
    text = f"{d['label']} · {d['text']}" if d.get("label") else d["text"]
    return [{"kind": "stars", "text": text}], ["stars: 별 그림 대신 '☆' 글자"]


def worked(d, s, n):
    found = answer_queue(d.get("answers"))
    problem = blank(d["problem"], found)
    return ([{"kind": "card", "label": "문제", "text": problem},
             {"kind": "steps", "items": [{"name": f"{i}단계", "text": blank(x, found)} for i, x in enumerate(d["steps"], 1)]}],
            [])


def passage(d, s, n):
    text = "\n".join(f"{i}    {x}" for i, x in enumerate(d["paragraphs"], 1))
    return [{"kind": "source", "label": "지문", "text": blank(text, answer_queue(d.get("answers")))}], ["passage: 줄 번호 칸 없이 글 앞 번호"]


def compare(d, s, n):
    head = {"kind": "labels", "widths": [18, 82], "rows": [[x["label"], blank(x["text"])] for x in d["targets"]]}
    return [head] + table(d, s, n)[0], ["compare: 두 대상 안내를 나란한 상자 대신 이름표 두 줄로"]


def safety(d, s, n):
    return check(d, s, n)[0], ["safety: 테두리 상자 대신 체크 칸 표"]


def steps_num(d, s, n):
    found = answer_queue(d.get("answers"))
    return [{"kind": "steps", "items": [{"name": f"{i}", "text": blank(x, found)} for i, x in enumerate(d["items"], 1)]}], []


def card(d, s, n):
    """점선 개념 카드 → 왼쪽·오른쪽 두 단에 '이름표 표' 카드를 번갈아 쌓는다(편집 가능한 표)."""
    lines = 3 if s.get("grow") else 1      # grow: 남는 자리를 카드 쓰기 칸 높이로 나눠 씀
    cols: list[list[dict]] = [[], []]
    for i, x in enumerate(d["items"]):
        rows = [[f"**{x['term']}**", x["definition"]]] + [[label, lines] for label in d["fields"]]
        cols[i % 2].append({"kind": "labels", "widths": [32, 68], "rows": rows})
    return ([{"kind": "columns", "widths": EVEN_WIDTHS, "cols": cols}],
            ["card: 오려 쓰는 점선 테두리 없음(실선 표 카드)"])


def cutline(d, s, n):
    return [{"kind": "text", "text": f"{CUT_LINE} {d['text']} {CUT_LINE}", "align": "center"}], []


def exit_card(d, s, n):
    fields = d["fields"]
    rows = [[d["name_label"], ""]] + [[label, 2] for label in fields[:-1]]
    rows += [[d["scale_label"], squares(d["items"])], [fields[-1], 2]]
    return [{"kind": "labels", "widths": [26, 74], "rows": rows}], ["exit-card: 카드 테두리 묶음 대신 이름표 표"]


def peer_problem(d, s, n):
    parts, rows = [], s.get("rows", 2)
    for i in range(s.get("count", 1)):
        parts += [bold(f"{s.get('start', 1) + i}. {d['label']}"),
                  {"kind": "grid", "header": list(d["fields"]), "rows": [[open_cell(rows)] * len(d["fields"])]},
                  {"kind": "labels", "widths": [24, 76], "rows": [
                      [d["peer_label"], ""], [d["response_label"], 2], [d["check_label"], squares(d["checks"])]]}]
    return parts, []


# ---------------------------------------------------------------- 학교급 기본 학습지(f23~f25) 칸 (③ 2026-12-03)

def read(d, s, n):
    return [{"kind": "text", "text": blank(x)} for x in d["items"]], []


def trace(d, s, n):
    """낱말 따라 쓰기 → 칸 공책 부품(흐린 견본 칸 + 같은 길이 빈 칸, 칸마다 2×2 점선 안내선)."""
    return [{"kind": "notebook", "label": d.get("label", "낱말을 따라 써요."), "words": list(d["words"])}], []


def pictures(d, s, n):
    """그림 보고 차례 맞히기 → 그림 붙이는 칸(설명 글) + 아래 ( ) 답 칸. 그림은 교사가 넣는다."""
    given = d.get("answers")
    items = [{"text": x, **({"answer": pick(given, k)} if pick(given, k) else {})} for k, x in enumerate(d["items"])]
    return prompt(d) + [{"kind": "pictures", "items": items}], []


def think(d, s, n):
    return [{"kind": "text", "text": blank(d["text"])}, {"kind": "lines", "count": 2}], []


def observe(d, s, n):
    heads = list(d["headers"])
    rows = [["(    )월 (    )일"] + [open_cell(1) for _ in heads[1:]] for _ in range(s.get("count", 4))]
    parts = prompt(d) + [{"kind": "grid", "header": heads, "rows": rows}]
    if d.get("note"):
        parts.append({"kind": "text", "text": d["note"]})
    return parts, []


def twobox(d, s, n):
    rows = s.get("rows", 3)
    return [{"kind": "grid", "header": list(d["items"]), "rows": [[open_cell(rows) for _ in d["items"]]]}], []


def fillin(d, s, n):
    found = answer_queue(d.get("answers"))
    parts = [{"kind": "text", "text": f"{LETTERS[i]}. {blank(x, found)}"} for i, x in enumerate(d["items"])]
    if d.get("words"):
        parts.append({"kind": "choices", "label": d.get("words_label", "핵심 낱말"), "items": list(d["words"])})
    return parts, []


def concepts(d, s, n):
    found = answer_queue(d.get("answers"))
    rows = [[f"**{a}**", blank(b, found)] for a, b in d["rows"]]
    return [{"kind": "grid", "header": list(d.get("headers") or ["개념", "정리"]), "widths": [24, 76], "rows": rows}], []


def datatable(d, s, n):
    rows = [[str(x) for x in row] for row in d["rows"]]
    count = len(rows[0]) - 1
    widths = [30] + [round(70 / count, 1)] * count if count else [100]
    parts = [bold(d["name"])] if d.get("name") else []
    parts += prompt(d)
    parts.append({"kind": "grid", "header": rows[0], "widths": widths, "rows": rows[1:]})
    if d.get("note"):
        parts.append({"kind": "text", "text": d["note"]})
    return parts, []


def scale_check(d, s, n):
    """스스로 점검을 '할 수 있어요 | 잘했어요 | 조금 더 | 다시 해요' 네모 표로."""
    scale = list(s["scale"])
    side = max(10, round(36 / len(scale)))
    return [{"kind": "grid", "header": [s.get("head", "할 수 있어요")] + scale,
             "widths": [100 - side * len(scale)] + [side] * len(scale),
             "rows": [[blank(x)] + [SQUARE] * len(scale) for x in d["items"]]}], []


def check_or_scale(d, s, n):
    return scale_check(d, s, n) if s.get("scale") else check(d, s, n)


MAKERS = {"outline": outline, "terms": terms, "band": band, "side": side, "wordbox": wordbox, "blanks": blanks,
          "choice": choice, "short": short, "ox": ox, "essay": essay, "lines": essay, "solve": solve,
          "box": solve, "source": source, "table": table, "mind": mind, "task": task, "discuss": discuss,
          "rubric": table, "check": check, "stars": stars, "worked": worked, "passage": passage,
          "compare": compare, "safety": safety, "steps-num": steps_num, "card": card, "cutline": cutline,
          "exit-card": exit_card, "week": table, "peer-problem": peer_problem,
          "read": read, "trace": trace, "pictures": pictures, "think": think, "observe": observe,
          "twobox": twobox, "fillin": fillin, "concepts": concepts, "datatable": datatable}
MAKERS["check"] = check_or_scale
FILLABLE = {"lines", "space"}
QUESTION_KINDS = {"choice", "short", "ox"}   # 문항마다 유형 꼬리표(선택형·단답형·O·X)가 붙는 칸
QUESTION_TITLE = "이해 확인"


def merge_texts(parts: list[dict], split_headings: bool = True) -> list[dict]:
    """붙어 있는 글 부품을 줄바꿈으로 이은 하나로. 테마 문서는 글 부품마다 한 칸 표가 되어 줄 사이가 넓어진다.
    split_headings 이면 굵은 머리 글(**…)에서는 새 덩이를 시작해 묶음 사이 간격을 남긴다(두 단 안은 모두 잇는다)."""
    merged: list[dict] = []
    for part in parts:
        if part.get("kind") == "columns":
            part = {**part, "cols": [merge_texts(col, False) for col in part["cols"]]}
        prev = merged[-1] if merged else None
        heading = split_headings and part.get("kind") == "text" and part["text"].startswith("**")
        if (prev and part.get("kind") == "text" and prev.get("kind") == "text" and not heading
                and prev.get("align") == part.get("align")):
            merged[-1] = {**prev, "text": prev["text"] + "\n" + part["text"]}
        else:
            merged.append(part)
    return merged


# ---------------------------------------------------------------- 평가 문제 띠(A안)

def is_question_node(node: dict) -> bool:
    """선택형·단답형·O·X 만 든 노드(두 단 포함)인가."""
    if "columns" in node:
        settings = [s for col in node["columns"] for s in col]
        return bool(settings) and all(s.get("kind") in QUESTION_KINDS for s in settings)
    return node.get("kind") in QUESTION_KINDS


def renumber_questions(parts: list[dict]) -> int:
    """읽는 순서(왼쪽 단 → 오른쪽 단)로 문항 번호를 1부터 다시 매긴다. 마지막 번호를 돌려준다."""
    counter = 0
    for part in parts:
        if part.get("kind") == "columns":
            for col in part["cols"]:
                counter = _renumber_into(col, counter)
        elif part.get("kind") == "question":
            counter += 1
            part["number"] = counter
    return counter


def _renumber_into(col: list[dict], counter: int) -> int:
    for part in col:
        if part.get("kind") == "question":
            counter += 1
            part["number"] = counter
    return counter


def essay_question(setting: dict, data: dict, number: int) -> dict:
    """서술형 칸 → '이해 확인' 띠 안의 서술형 문항. 모범 답안·채점 포인트가 있으면 같이 담는다."""
    lines = max(1, min(8, px_lines(setting.get("height"), setting.get("rows", 3))))
    item = {"kind": "서술형", "text": blank(data.get("text", "")), "lines": lines}
    if setting.get("tag"):
        item["tag"] = setting["tag"]
    if answer_text(data.get("model")):
        item["answer"] = answer_text(data["model"])
    if answer_text(data.get("point")):
        item["point"] = answer_text(data["point"])
    return {"kind": "question", "number": number, "item": item}


# ---------------------------------------------------------------- 틀 전체

class Builder:
    """쪽·단을 따라 활동(소제목 단위)을 쌓는다."""

    def __init__(self, losses: list[str]):
        self.activities: list[dict] = []
        self.losses = losses
        self.page_started = False      # 새 쪽의 첫 칸을 기다리는 중

    def _new(self, title: str) -> dict:
        activity = {"title": title, "parts": []}
        if self.page_started:
            activity["page_break_before"] = True
            self.page_started = False
        self.activities.append(activity)
        return activity

    def _attach(self) -> dict:
        if not self.activities:
            return self._new("")
        if self.page_started:
            self.activities[-1]["parts"].append({"kind": "page_break"})
            self.page_started = False
        return self.activities[-1]

    def add(self, setting: dict, data: dict) -> None:
        parts, more = MAKERS[setting["kind"]](data, setting, False)
        self.losses.extend(more)
        title = data.get("title") or (data.get("label") if setting["kind"] == "exit-card" else "")
        if title and (setting.get("title_level", 1) == 1 or not self.activities or self.page_started):
            self._new(title)["parts"].extend(parts)
        else:
            self._attach()["parts"].extend(([bold(title)] if title else []) + parts)

    def add_question_band(self, band: list[dict], essay: dict | None, blocks: dict, title: str = QUESTION_TITLE) -> None:
        """A안: 이어진 문제 노드(선택형·단답형·O·X, 두 단이든 한 단이든)를 '이해 확인' 띠 하나로 모은다.
        바로 뒤 서술형 칸(essay)은 같은 띠 안의 서술형 문항으로 넣는다. 번호는 띠 안에서 1부터 이어진다."""
        parts: list[dict] = []
        for node in band:
            if "columns" in node:
                cols = [self._made(col, blocks) for col in node["columns"]]
                parts.append({"kind": "columns", "widths": ASIDE_WIDTHS if node.get("aside") else EVEN_WIDTHS,
                              "cols": cols})
            else:
                parts += self._made([node], blocks, narrow=False)
        count = renumber_questions(parts)
        if essay:
            parts.append(essay_question(essay, blocks[essay["data"]], count + 1))
        if parts:
            self._new(band[0].get("band") or title)["parts"].extend(parts)

    def add_band_columns(self, node: dict, blocks: dict, title: str) -> None:
        """학교급 두 단 띠(③): 띠 하나 아래 두 단. 문항(서술형 포함)은 읽는 순서로 1부터 번호를 이어 가고,
        그 밖의 칸(자료 표·풀이 기록·채점 기준)은 칸 제목을 굵은 글로 붙여 그대로 둔다."""
        cols = []
        for col in node["columns"]:
            parts = []
            for setting in col:
                data = blocks.get(setting["data"])
                if not data:
                    continue
                if setting["kind"] == "essay":
                    parts.append(essay_question(setting, data, 0))
                    continue
                made, more = MAKERS[setting["kind"]](data, setting, True)
                self.losses.extend(more)
                if data.get("title") and setting["kind"] not in QUESTION_KINDS:
                    parts.append(bold(data["title"]))
                parts += made
            cols.append(parts)
        part = {"kind": "columns", "widths": ASIDE_WIDTHS if node.get("aside") else EVEN_WIDTHS, "cols": cols}
        renumber_questions([part])
        self._new(node.get("band") if isinstance(node.get("band"), str) else title)["parts"].append(part)

    def _made(self, settings: list[dict], blocks: dict, narrow: bool = True) -> list[dict]:
        made_all: list[dict] = []
        for setting in settings:
            data = blocks.get(setting["data"])
            if data:
                made, more = MAKERS[setting["kind"]](data, setting, narrow)
                self.losses.extend(more)
                made_all += made
        return made_all

    def add_columns(self, node: dict, blocks: dict) -> None:
        # 문제만 있는 두 단(선택형·단답형·O·X)은 문항마다 유형 꼬리표가 붙으므로 칸 제목은 '이해 확인' 하나로 두고
        # 유형별 소제목은 넣지 않는다(2026-12-03 사용자: "선택형 … **단답형** 이렇게 나오는게 규칙성이 없어")
        only_questions = all(s.get("kind") in QUESTION_KINDS for col in node["columns"] for s in col)
        cols = []
        title = node.get("title") or (QUESTION_TITLE if only_questions else "")
        for col in node["columns"]:
            parts = []
            for setting in col:
                data = blocks.get(setting["data"])
                if not data:
                    continue
                made, more = MAKERS[setting["kind"]](data, setting, True)
                self.losses.extend(more)
                if only_questions:
                    pass
                elif data.get("title") and not title:
                    title = data["title"]
                elif data.get("title"):
                    parts.append(bold(data["title"]))
                parts += made
            cols.append(parts)
        widths = ASIDE_WIDTHS if node.get("aside") else EVEN_WIDTHS
        part = {"kind": "columns", "widths": widths, "cols": cols}
        (self._new(title) if title else self._attach())["parts"].append(part)

    def end_page(self, grow_last: bool) -> None:
        """쪽의 마지막 칸이 grow 이고 쓰기 칸으로 끝나면 남는 자리까지 늘린다(fill)."""
        if grow_last and self.activities and self.activities[-1]["parts"]:
            last = self.activities[-1]["parts"][-1]
            if last.get("kind") in FILLABLE:
                last["fill"] = True
        self.page_started = True


def _head(frame: dict, content: dict, pages: int) -> dict:
    goals = content.get("goals") or []
    subject = " · ".join(x for x in [content.get("subject"), content.get("grade")] if x)
    doc = {"subject": subject, "unit": content.get("unit") or content["title"], "title": content["title"],
           "frame_name": frame["name"], "align": "left", "date": True, "pages": pages, "closing": "none"}
    if goals:
        doc["goal"] = [f"{i}. {g}" for i, g in enumerate(goals, 1)] if len(goals) > 1 else goals[0]
    if content.get("core_question"):
        doc["question"] = content["core_question"]
    if content.get("info"):
        doc["info"] = dict(content["info"])
    if content.get("score"):
        doc["score"] = True
    return doc


def _last_grow(nodes: list[dict], blocks: dict) -> bool:
    for node in reversed(nodes):
        if "columns" in node:
            return False
        if blocks.get(node["data"]):
            return bool(node.get("grow"))
    return False


def convert(frame: dict, content: dict, variant: dict | None = None) -> tuple[dict, list[str]]:
    losses: list[str] = ["2쪽 얇은 머리(위 한 줄 + 이름 칸) 없음 — 생성기는 첫 쪽에만 머리"] if len(frame["pages"]) > 1 else []
    blocks = content["blocks"]
    doc = _head(frame, content, len(frame["pages"]))
    builder = Builder(losses)
    for nodes in frame["pages"]:
        skip_until = 0
        for index, node in enumerate(nodes):
            if index < skip_until:
                continue
            if "columns" in node and node.get("band"):
                builder.add_band_columns(node, blocks, frame.get("question_title") or QUESTION_TITLE)
                continue
            if is_question_node(node):
                end = index
                while end < len(nodes) and is_question_node(nodes[end]):
                    end += 1
                essay = nodes[end] if end < len(nodes) and nodes[end].get("kind") == "essay" \
                    and blocks.get(nodes[end]["data"]) else None
                builder.add_question_band(nodes[index:end], essay, blocks, frame.get("question_title") or QUESTION_TITLE)
                skip_until = end + (1 if essay else 0)
                continue
            if "columns" in node:
                builder.add_columns(node, blocks)
            elif blocks.get(node["data"]):
                if node["kind"] not in MAKERS:
                    losses.append(f"{node['kind']}: 옮길 부품 없음 — 빠짐")
                    continue
                builder.add(node, blocks[node["data"]])
        builder.end_page(_last_grow(nodes, blocks))
    grows = [n for nodes in frame["pages"] for n in nodes if n.get("grow")]
    filled = sum(1 for a in builder.activities for p in a["parts"] if p.get("fill"))
    if len(grows) > filled:
        losses.append(f"grow {len(grows)}곳 중 {filled}곳만 fill(쪽 끝 쓰기 칸만 늘릴 수 있음)")
    doc["activities"] = [{**a, "parts": merge_texts(a["parts"])} for a in builder.activities]
    if variant:
        doc["theme"] = variant_theme(variant)
    return doc, list(dict.fromkeys(losses))


def without_fill(doc: dict) -> dict:
    """fill 을 뺀 새 입력. 생성기의 높이 어림이 쪽을 넘기는 문서에서 fill 이 빈 쪽을 더 만들 때 쓴다."""
    return {**doc, "activities": [{**a, "parts": [{k: v for k, v in p.items() if k != "fill"} for p in a["parts"]]}
                                  for a in doc["activities"]]}

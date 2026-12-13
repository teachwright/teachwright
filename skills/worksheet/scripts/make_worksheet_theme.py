"""활동지의 선택 테마와 글꼴. 테마가 없는 문서는 기존 명세를 그대로 쓴다."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from threading import RLock

from make_worksheet_base import NAVY, TINT, SKY_LINE, BLUE, ANS, WHITE, SKY, PALE, ROW_LINE, HAIR, INK
from make_worksheet_design3 import keep_cells, light_fill
from make_worksheet_fonts import FACES, _font_installed, _used_faces, collect_fonts  # noqa: F401  (FACES 는 다른 모듈·시험도 여기서 가져다 씀)

SHAPES = {"head": ("band", "underline2", "left_bar", "round_box", "info_box", "big_title",
                   "official_table", "notebook", "simple", "rule", "h_card", "h_frame", "h_center", "h_block"),
          "section": ("legacy", "band", "underline", "tag", "number01", "dark_band", "s_fill", "s_tag", "s_lines"),
          "table_head": ("dark", "tint", "lines", "t_custom"),
          "number": ("legacy", "box_outline", "bold_dot", "box_filled", "big01", "paren", "n_custom")}
STYLE_KEYS = ("title_fx", "head_style", "sec_style", "table_style", "num_style", "tag_style", "callout",
              "goal_style", "answer_fill", "write_line", "write_grid", "bullet", "bullet_color")
ALIASES = {"head": {"double": "underline2", "bar": "left_bar", "round": "round_box", "info": "info_box",
                    "big": "big_title", "official": "official_table", "box": "round_box",
                    "split": "info_box", "open": "big_title", "plain": "simple"},
           "section": {"rule": "underline", "number": "number01", "dark": "dark_band", "index": "number01"},
           "table_head": {"line": "lines"},
           "number": {"box": "box_outline", "bold": "bold_dot", "fill": "box_filled", "big": "big01"}}
RENDER_LOCK = RLock()


def _choice(value, key):
    if not isinstance(value, str):
        raise ValueError(f"theme.{key}은 모양 이름인 글이어야 함")
    value = ALIASES.get(key, {}).get(value, value)
    if value not in SHAPES[key]:
        raise ValueError(f"theme.{key}은 {'/'.join(SHAPES[key])} 중에서 골라야 함")
    return value


def _positive(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
        raise ValueError(f"theme.{name}은 0보다 큰 유한한 숫자여야 함")
    return value


def _theme_values(theme):
    if theme is None:
        return {}
    if not isinstance(theme, dict):
        raise ValueError("theme은 { } 모양의 객체여야 함")
    values = {}
    for group in ("colors", "fonts", "shape", "special"):
        if not isinstance(theme.get(group, {}), dict):
            raise ValueError(f"theme.{group}은 객체여야 함")
    values.update(theme.get("colors", {}))
    values.update({f"{key}_font": value for key, value in theme.get("fonts", {}).items()})
    shape_keys = {"sec": "section", "table": "table_head", "num": "number"}
    values.update({shape_keys.get(key, key): value for key, value in theme.get("shape", {}).items()})
    special = theme.get("special", {})
    if any(key in special for key in STYLE_KEYS):
        values["styles"] = {key: special[key] for key in STYLE_KEYS if key in special}
    values.update({key: special[key] for key in ("scale", "line_px", "line_width") if key in special})
    if special.get("notebook_margin"):
        values["margin_line"] = special["notebook_margin"]
    if special.get("rule_gap"):
        values["line_px"] = _pixels(special["rule_gap"], "rule_gap")
    if special.get("rule_width"):
        values["line_width"] = _pixels(special["rule_width"], "rule_width") * 25.4 / 96
    if special.get("size") == "large":
        values.setdefault("scale", 1.2)
    values.update(theme)
    for target, alias in (("title_font", "font_title"), ("body_font", "font_body")):
        if alias in theme and target not in theme:
            values[target] = theme[alias]
    return values


def _pixels(value, name):
    if isinstance(value, str) and value.endswith("px"):
        try:
            value = float(value[:-2])
        except ValueError:
            raise ValueError(f"theme.special.{name}은 px 숫자여야 함") from None
    return _positive(value, name)


@dataclass(frozen=True)
class Look:
    dark: str = NAVY
    tint: str = TINT
    teacher: bool = False
    sub: str = BLUE
    line: str = SKY_LINE
    accent: str = BLUE
    ink: str = "#000000"
    title_font: str | None = None
    body_font: str | None = None
    head: str = "band"
    section: str = "legacy"
    table_head: str = "dark"
    number: str = "legacy"
    scale: float = 1.0
    line_px: float | None = None
    line_width: float = 0.12
    margin_line: str | None = None
    themed: bool = False
    align: str | None = None
    column_width: float | None = None
    styles: dict = field(default_factory=dict)
    design: dict = field(default_factory=dict)
    deco: dict = field(default_factory=dict)

    @property
    def mark(self):
        return {"mark_color": ANS} if self.teacher else {}

    @classmethod
    def from_theme(cls, theme=None, teacher=False):
        values = _theme_values(theme)
        if values.get("design"):
            if isinstance(values["design"], dict) and values["design"].get("gen") == 4:
                from make_worksheet_design4 import design4_look     # 부품 조합 디자인 g0001~
                return design4_look(cls, values, teacher)
            from make_worksheet_design3 import design_look
            return design_look(cls, values, teacher)
        options = {"teacher": teacher, "themed": bool(theme)}
        if "styles" in values:
            options["styles"] = _style_values(values["styles"])
        colors = {"main": "dark", "sub": "sub", "tint": "tint", "line": "line",
                  "accent": "accent", "ink": "ink", "margin_line": "margin_line"}
        for key, target in colors.items():
            if values.get(key) is not None:
                value = values[key]
                if not isinstance(value, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
                    raise ValueError(f"theme.{key}은 색 코드 6자리여야 함")
                options[target] = value.upper()
        for key in SHAPES:
            if key in values:
                options[key] = _choice(values[key], key)
        for key in ("title_font", "body_font"):
            if key in values:
                if not isinstance(values[key], str) or values[key] not in FACES:
                    raise ValueError(f"theme.{key}은 {'/'.join(FACES)} 중에서 골라야 함")
                options[key] = values[key]
        for key in ("scale", "line_px", "line_width"):
            if key in values:
                options[key] = _positive(values[key], key)
        return cls(**options)


def section(number, title, look):
    """번호 모양과 소제목 바탕을 별도로 고른다."""
    if look.design:
        if look.design.get("gen") == 4:
            from make_worksheet_design4 import section_head4
            return section_head4(number, title, look)
        from make_worksheet_design3 import section_band
        return section_band(number, title, look)
    if look.section.startswith("s_"):
        return _custom_section(number, title, look)
    dark, mode = look.dark, look.section
    label = {"big01": f"{number:02}", "paren": f"({number})", "bold_dot": f"{number}."}.get(
        look.number, str(number))
    if mode == "number01":
        label = f"{number:02}"
    first = {"text": label, "fill": dark, "color": WHITE, "bold": True, "size": "large",
             "align": "center", "valign": "center", "edges": "none"}
    last = {"text": title, "color": dark, "bold": True, "size": "large", "valign": "center",
            "edges": "bottom_thick", "edge_color": dark}
    if look.number in ("box_outline", "bold_dot", "big01", "paren"):
        first.update(fill=WHITE, color=dark, edges="all" if look.number == "box_outline" else "none",
                     edge_color=dark)
    if mode in ("band", "dark_band"):
        last.update(fill=dark, color=WHITE, edges="none")
    elif mode == "tag":
        first.update(fill=look.accent, color=dark)
        last.update(edges="none", fill=look.tint)
    elif mode in ("underline", "number01"):
        first.update(fill=WHITE, color=dark, edges="bottom_thick", edge_color=dark)
    return {"type": "table", "widths": [6, 94], "keep_with_next": True, "rows": [[first, last]]}


def question_number(block, number, look):
    if look.design:
        first = block["rows"][0][0]
        first.pop("content", None)
        first.update(text=str(number), fill=look.dark, color=WHITE, bold=True, align="center",
                     design3_number_cell=True)
        return block
    if look.number == "n_custom":
        first = block["rows"][0][0]
        first.pop("content", None)
        first.update(text=str(number), **_box_style(look.styles.get("num_style", {})),
                     bold=True, align="center", valign="center", pad_px=[2, 2, 2, 2])
        first["style2_role"] = "number"
        return block
    if look.number == "legacy":
        return block
    first = block["rows"][0][0]
    text = {"bold_dot": f"{number}.", "paren": f"({number})", "big01": f"{number:02}"}.get(look.number, str(number))
    if look.number in ("bold_dot", "paren", "big01"):
        first["content"] = [{"run": text, "size": 12, "bold": True, "color": look.dark}]
    else:
        first["content"] = [{"shape": "rect", "w": 24, "h": 24, "text": text, "size": 10.5,
                             "bold": True, "fill": look.dark if look.number == "box_filled" else WHITE,
                             "line": look.dark, "color": WHITE if look.number == "box_filled" else look.dark}]
    return block


def recolor_question(node, look):
    """기존 문항 모듈의 기본 팔레트만 테마로 바꾸고 교사용 정답 파랑은 보존한다."""
    if not look.themed:
        return node
    if isinstance(node, list):
        return [recolor_question(value, look) for value in node]
    if not isinstance(node, dict):
        return node
    result = {key: recolor_question(value, look) for key, value in node.items()}
    colors = {NAVY: look.dark, TINT: look.tint, SKY: look.tint, PALE: look.tint, SKY_LINE: look.line,
              BLUE: look.sub, ROW_LINE: look.line, HAIR: look.line, INK: look.ink}
    for key in ("fill", "color", "edge_color", "line"):
        if result.get(key) in colors:
            result[key] = colors[result[key]]
    if isinstance(result.get("edges"), dict):
        result["edges"] = {key: [v[0], v[1], colors.get(v[2], v[2])] for key, v in result["edges"].items()}
    if look.styles and isinstance(result.get("content"), list):
        for piece in result["content"]:
            if isinstance(piece, dict) and "shape" in piece:
                label = piece.get("text", "")
                if not label.isdigit():
                    # 좁은 단의 배치 계산까지는 원래 꼬리표 너비를 보존한다.
                    result.update(text=label, **_box_style(look.styles.get("tag_style", {})),
                                  size=9, align="center", valign="center", pad_px=[3, 3, 2, 2],
                                  style2_role="tag")
                    break
    if look.styles and result.get("type") == "table":
        row = result.get("rows", [[]])[0]
        if row and any(isinstance(p, dict) and p.get("shape") and str(p.get("text", "")).isdigit()
                       for p in row[0].get("content", [])):
            for cell in row[1:]:
                cell.setdefault("style2_role", "prompt")
    return result


def head_style(block, doc, look):
    """기본 머리 표를 선택한 머리 모양으로 바꾼다."""
    if look.design:
        return {**block, "design3_role": "head", "design3_subject": doc.get("subject", ""),
                "design3_lesson": doc.get("lesson", "")}
    if look.head.startswith("h_"):
        return _custom_head(block, doc, look)
    if look.head == "band" and not look.themed:     # 테마 없는 기본 학습지: 남색 띠 머리 그대로
        return block
    rows = [[dict(cell) for cell in row] for row in block["rows"]]
    for row in rows:
        row[0].update(fill=WHITE, color=look.dark)
    title = rows[1][0]
    mode = look.head
    if mode == "band":
        # v1(원본 tpl 변주 head "rule" = 제목 3px 밑줄, 편집기 [data-head="band"] 와 같음): 남색 띠 대신 0.7mm 밑줄(2026-12-04 v1 머리 통일)
        title.update(edges={"bottom": ["SOLID", 0.7, look.dark]})
    elif mode in ("rule", "simple"):
        # simple(v9): 화면의 제목 굵은 밑줄(4px)처럼 본문 표와 같은 폭(표 전체)으로 1.0mm 선을 긋는다(2026-12-04 머리 선 맞춤)
        title.update(edges={"bottom": ["SOLID", 1.0, look.dark]})
    elif mode == "underline2":
        for row in rows:
            row[0].update(edges="bottom", edge_color=look.dark)
        title["edges"] = "bottom_thick"
    elif mode == "left_bar":
        for row in rows:
            row[0].update(edges={"left": ["SOLID", 1.0, look.sub]}, pad_px=[12, 0, 4, 4])
    elif mode == "round_box":
        # 편집 가능한 표 칸으로 표현한다. 글상자를 만들지 않는다.
        title.update(fill=look.tint, edges="all", edge_color=look.line)
    elif mode == "info_box":
        # v5: 제목 칸 밑줄 + 오른쪽 정보 상자를 화면처럼 주색 0.4mm 로 → 머리 선이 본문 표 오른쪽 끝까지 닿아 보인다(2026-12-04 머리 선 맞춤)
        line = ["SOLID", 0.4, look.dark]
        title.update(edges={"bottom": line})
        rows = [[{**rows[0][0], "colspan": 2}],
                [title, {"text": doc.get("frame_name", doc.get("lesson", "")), "fill": look.tint,
                         "color": look.dark, "edges": {side: line for side in ("left", "right", "top", "bottom")}}]]
        return {**block, "widths": [75, 25], "rows": rows}
    elif mode == "big_title":
        title["size"] = 28
    elif mode == "official_table":
        for row in rows:
            row[0].update(edges="all", edge_color=look.dark)
        title["fill"] = look.tint
    elif mode == "notebook":
        for row in rows:
            row[0].update(edges={"bottom": ["SOLID", look.line_width, look.line],
                                 "left": ["SOLID", 0.25, look.margin_line or look.accent]})
    return {**block, "rows": rows}


def _style_values(styles):
    """임의 XML을 받지 않고 약속한 색·선·글꼴 값만 허용한다."""
    from make_hwpx_design import _color, _custom_edges
    if not isinstance(styles, dict):
        raise ValueError("theme.styles는 객체여야 함")
    def validate(value, key):
        if value is None:
            return
        if isinstance(value, dict):
            for name, child in value.items():
                validate(child, name)
        elif isinstance(value, list):
            if key == "rotate":
                for color in value:
                    _color(color, "theme.styles.rotate")
            else:
                _custom_edges({"bottom": value}, "theme.styles." + key)
        elif key == "font":
            if value not in FACES:
                raise ValueError("theme.styles.font에 등록된 글꼴 이름이 필요함")
        elif isinstance(value, str) and key != "bullet":
            _color(value, "theme.styles." + key)
        elif key == "bullet":
            if value not in ("★", "✓", "◆", "▸", "■", "□", "-", "※"):
                raise ValueError("theme.styles.bullet에 동그라미가 아닌 글머리 기호가 필요함")
    for key, value in styles.items():
        if key not in STYLE_KEYS:
            raise ValueError("알 수 없는 theme.styles 값: " + key)
        if isinstance(value, dict):
            for name, child in value.items():
                if name == "align":
                    if child not in ("left", "center", "right"):
                        raise ValueError("theme.styles.align은 left/center/right 중 하나여야 함")
                else:
                    validate(child, name)
        else:
            validate(value, key)
    return styles


def _box_style(style):
    edges = {side: style[side] for side in ("left", "right", "top", "bottom") if style.get(side)}
    if style.get("border"):
        edges = {side: style["border"] for side in ("left", "right", "top", "bottom")}
    result = {"edges": edges, "fill": style.get("fill")}
    for key in ("color", "fill_to"):
        if style.get(key):
            result[key] = style[key]
    if style.get("font"):
        result["font"] = FACES[style["font"]]
    return result


def _custom_section(number, title, look):
    s = look.styles.get("sec_style", {})
    rotate = s.get("rotate") or [s.get("fill")]
    fill = rotate[(number - 1) % len(rotate)]
    base = {**_box_style(s), "fill": fill, "color": s.get("color", look.dark), "bold": True,
            "size": 12, "valign": "center", "align": s.get("align", "left"), "pad_px": [10, 10, 6, 6],
            "style2_role": "section"}
    prefix = []
    if s.get("number"):
        prefix.append({"run": f"{number:02} ", "bold": True, "size": 12,
                       "color": s.get("number_color", s.get("color", look.dark))})
    elif look.styles.get("bullet"):
        prefix.append({"run": look.styles["bullet"] + " ", "size": 12,
                       "color": look.styles.get("bullet_color", look.dark)})
    content = prefix + [{"run": title, "bold": True, "size": 12, "color": s.get("color", look.dark)}]
    for piece in content:
        piece["font"] = FACES[s.get("font") or look.title_font or look.body_font or "맑은 고딕"]
    if look.section == "s_tag" or s.get("tag"):
        width = max(22, min(65, (len(title) + 3) * 2.7))
        base["edges"] = {side: s["tag_border"] for side in ("left", "right", "top", "bottom")} if s.get("tag_border") else {}
        rows = [[{**base, "content": content}, {"text": "", "edges": {"bottom": s["rest_bottom"]}
                  if s.get("rest_bottom") else {}, "style2_role": "section", "size": 1, "pad_px": [0, 0, 0, 0]}]]
        widths = [width, 100 - width]
    else:
        rows, widths = [[{**base, "content": content}]], [100]
    return {"type": "table", "widths": widths, "keep_with_next": True, "rows": rows, "style2_role": "section"}


def _title(text, look):
    fx = look.styles.get("title_fx", {})
    return {"text": text, "edges": {}, "fill": None, "valign": "center", "align": "left",
            "pad_px": [14, 14, 8, 8], "style2_role": "head", "content": [
                {"run": text, "size": 23, "bold": True, "font": FACES[look.title_font or "맑은 고딕"],
                 "color": fx.get("color", look.dark), **{k: fx[k] for k in ("shadow", "wavy") if fx.get(k)}}]}


def _name_table(look, doc=None):
    h = look.styles.get("head_style", {})
    edge = h.get("name_outer") or ["SOLID", 0.4, look.line]
    labels = [("날짜", "    월    일"), ("학년·반·번호", "    학년    반    번"), ("이름", "                    ")]
    if doc and isinstance(doc.get("date"), str):
        labels[0] = ("날짜", doc["date"])
    if doc and doc.get("score"):
        labels.append(("점수", doc["score"] if isinstance(doc["score"], str) else "       점"))
    cells, widths = [], []
    for label, value in labels:
        widths.extend([11, 100 / len(labels) - 11])
        for label_cell, text in ((True, label), (False, value)):
            style = {"bottom": h["name_line"]} if h.get("name_line") else {side: edge for side in ("left", "right", "top", "bottom")}
            cells.append({"text": text, "fill": h.get("name_label_fill") if label_cell else None,
                          "color": look.dark, "bold": label_cell, "align": "center", "valign": "center",
                          "edges": style, "pad_px": [4, 4, 5, 5], "size": 9, "style2_role": "identity"})
    # 전체 비율이 100이 되도록 값 칸을 균등하게 둔다.
    widths = [v * 100 / sum(widths) for v in widths]
    if doc and doc.get("cellmap"):       # 이름표 칸 꾸밈: 화면 이름·날짜·점수 칸을 뜻으로 찾아 입힌다
        from make_worksheet_cellfmt import apply_who_names
        apply_who_names(doc, [cells], {label: (0, 2 * i + 1) for i, (label, _) in enumerate(labels)})
    return {"type": "table", "widths": widths, "rows": [cells], "style2_role": "identity"}


def _custom_head(block, doc, look):
    h = look.styles.get("head_style", {})
    meta = {"text": block["rows"][0][0].get("text", ""), "color": look.dark, "size": 9,
            "edges": {}, "pad_px": [0, 0, 3, 3], "style2_role": "head"}
    title = {**_title(doc["title"], look), **_box_style(h)}
    if look.head == "h_center":
        title["align"] = meta["align"] = "center"
        rows = [[meta], [title]]
        if h.get("rule_fill"):
            rows.append([{"text": "", "fill": h["rule_fill"], "fill_to": h.get("rule_fill_to"),
                          "size": 1, "spacing": 100, "height_px": 4, "pad_px": [0, 0, 0, 0],
                          "edges": {}, "style2_role": "head"}])
        return {**block, "rows": rows, "style2_role": "head", "style2_doc": doc}
    if look.head == "h_block":
        # 제목만 진한 바탕, 오른쪽 교과·단원은 독립된 정보 칸이다.
        info = {**meta, "text": "\n".join(filter(None, (doc.get("subject"), doc.get("unit"), doc.get("lesson")))),
                "color": h.get("info_color", look.dark), "valign": "center", "pad_px": [12, 8, 6, 6],
                "edges": {"bottom": h["bottom"]} if h.get("bottom") else {}}
        return {**block, "widths": [72, 28], "rows": [[title, info]], "style2_role": "head", "style2_doc": doc}
    if h.get("side_tag"):
        side = h["side_tag"]
        return {**block, "widths": [78, 22], "rows": [[{**meta, "colspan": 2}], [title,
                {"text": " · ".join(filter(None, (str(doc.get("grade", "")), doc.get("subject")))),
                 **_box_style({**side, **{k: h[k] for k in ("top", "bottom", "right") if h.get(k)}}),
                 "bold": True, "align": "center", "valign": "center", "style2_role": "head"}]],
                "style2_role": "head", "style2_doc": doc}
    # 카드·액자 머리의 오른쪽 이름 표는 실제 표 칸을 합쳐 같은 표에 배치한다.
    frame = h.get("frame") if look.head == "h_frame" else None
    names = [("이름", "                    "), ("학년·반·번호", "    학년    반    번")]
    if doc.get("date"):
        names.append(("날짜", doc["date"] if isinstance(doc["date"], str) else "    월    일"))
    if doc.get("score"):
        names.append(("점수", doc["score"] if isinstance(doc["score"], str) else "       점"))
    span = len(names)
    title.update(rowspan=span)
    title["content"] = [{"run": meta["text"] + "\n", "size": 9, "color": look.dark}, *title["content"]]
    rows = [[title, {"text": "", "rowspan": span, "edges": {}, "style2_role": "head"}],
            *[[] for _ in names[1:]]]
    for index, (label, value) in enumerate(names):
        edge = h.get("name_outer") or ["SOLID", 0.4, look.line]
        for is_label, text in ((True, label), (False, value)):
            rows[index].append({"text": text, "fill": h.get("name_label_fill") if is_label else WHITE,   # 이름 적는 칸은 흰 바탕
                                "edges": {side: edge for side in ("left", "right", "top", "bottom")},
                                "align": "center", "valign": "center", "size": 9, "bold": is_label,
                                "pad_px": [4, 4, 6, 6], "style2_role": "head"})
    if doc.get("cellmap"):
        from make_worksheet_cellfmt import apply_who_names
        apply_who_names(doc, rows, {label: (index, len(rows[index]) - 1) for index, (label, _) in enumerate(names)})
    result = {**block, "widths": [57, 3, 14, 26], "rows": rows, "style2_role": "head",
              "style2_skip_identity": True}
    if frame:
        # 바깥 틀은 한 표의 바깥쪽 칸 선으로 둘러싼다.
        for r, row in enumerate(rows):
            for c, cell in enumerate(row):
                cell["fill"] = cell.get("fill") or h.get("fill")
                edges = dict(cell.get("edges", {}))
                if r == 0:
                    edges["top"] = frame
                if r == span - 1 or cell.get("rowspan") == span:
                    edges["bottom"] = frame
                if r == 0 and c == 0:
                    edges["left"] = frame
                if c == len(row) - 1:
                    edges["right"] = frame
                cell["edges"] = edges
    return result


def _cell_text(cell):
    if cell.get("content"):
        return "".join(str(p.get("run", p.get("text", ""))) if isinstance(p, dict) else p for p in cell["content"])
    return str(cell.get("text") or "")


def _bordered(cell):
    edges = cell.get("edges", "all")
    return bool(edges) and edges != "none" and not cell.get("style2_role")


def _content_regions(block, look):
    """두 단을 합친 표에서도 붙어 있는 내용 칸의 경계를 찾아 각각 꾸민다."""
    from make_hwpx_cells import layout_table
    # 이 단계에서는 글꼴 별칭이 아직 공용 생성기에 연결되지 않았다.
    rows = [[{k: v for k, v in c.items() if k != "font"} for c in row] for row in block["rows"]]
    layout, _ = layout_table(rows, 0)
    raw = [c for row in block["rows"] for c in row]
    keep = keep_cells(block["rows"])   # 칸 공책·단답 글자 칸은 예전 채움·격자 그대로(2026-12-04 사용자 결정)
    cells = [(item, c) for item, c in zip(layout, raw) if _bordered(c)]
    groups = []
    pending = list(cells)
    while pending:
        group = [pending.pop(0)]
        for item, _ in group:
            for pair in list(pending):
                other = pair[0]
                x_touch = (item.col + item.colspan == other.col or other.col + other.colspan == item.col)
                y_overlap = item.row < other.row + other.rowspan and other.row < item.row + item.rowspan
                y_touch = (item.row + item.rowspan == other.row or other.row + other.rowspan == item.row)
                x_overlap = item.col < other.col + other.colspan and other.col < item.col + item.colspan
                if x_touch and y_overlap or y_touch and x_overlap:
                    pending.remove(pair)
                    group.append(pair)
        groups.append(group)
    t = look.styles.get("table_style", {})
    for group in groups:
        left = min(p.col for p, _ in group)
        right = max(p.col + p.colspan for p, _ in group)
        top = min(p.row for p, _ in group)
        bottom = max(p.row + p.rowspan for p, _ in group)
        row_numbers = sorted({p.row for p, _ in group})
        first_row = [c for p, c in group if p.row == top]
        head_rows = {top} if first_row and all(c.get("bold") and c.get("fill") in (look.dark, look.tint)
                                             for c in first_row) else set()
        # 이름 표와 소제목 이외의 한 칸 설명 상자는 지시 상자로 꾸민다.
        only = group[0][1]
        callout = (len(group) == 1 and bool(_cell_text(only).strip()) and not _cell_text(only).startswith("□")
                   and not only.get("lines") and only.get("color") != ANS)
        for pos, cell in group:
            old_edges = cell.get("edges")
            text = _cell_text(cell).strip()
            head = pos.row in head_rows
            empty = not text and (cell.get("height_px", 0) >= 18 or cell.get("lines", 0) > 0)
            writing = empty or (cell.get("color") == ANS and not head)
            cell["blank_fill"] = look.styles.get("answer_fill", look.tint) if keep else WHITE   # 흰 본문(2026-12-04)
            cell["valign"] = "center"
            cell["pad_px"] = [max(11.34, v) for v in cell.get("pad_px", [0, 0, 0, 0])[:2]] + [5.67, 5.67]
            if callout:
                cell.update(_box_style(look.styles.get("callout", {})))
                if light_fill(cell.get("fill")):   # 지시 상자도 흰 바탕, 테는 그대로
                    cell.update(fill=None, fill_to=None)
                cell["style2_role"] = "callout"
                continue
            edges = {}
            for side, outer in (("left", pos.col == left), ("right", pos.col + pos.colspan == right),
                                ("top", pos.row == top), ("bottom", pos.row + pos.rowspan == bottom)):
                if outer:
                    line = t.get("outer_" + side, t.get("outer"))
                    if t.get("no_sides") and side in ("left", "right"):
                        line = None
                else:
                    line = t.get("inner")
                    if t.get("no_vertical") and side in ("left", "right"):
                        line = None
                if line:
                    edges[side] = line
            if head and t.get("head_bottom"):
                edges["bottom"] = t["head_bottom"]
            if not head and any(p.row + p.rowspan == pos.row and p.row in head_rows for p, _ in group) and t.get("head_bottom"):
                edges["top"] = t["head_bottom"]
            cell["edges"] = edges
            if head:
                cell.update(fill=t.get("head_fill"), fill_to=t.get("head_fill_to"), color=t.get("head_color", look.dark),
                            align="center", bold=True)
            else:
                stripe = keep and t.get("stripe") and row_numbers.index(pos.row) % 2 == 1   # 본문 칸 흰 바탕(줄무늬 없음)
                cell["fill"] = t["stripe"] if stripe else None
                if pos.col == left and t.get("first_col") and (keep or text and not writing):   # 글 든 머리 열만
                    cell["fill"] = t["first_col"]   # 표 머리 열은 색 유지
                if writing:   # 쓰는 칸은 흰 바탕·가로줄만(격자 없음). 칸 공책·글자 칸(keep)은 예전 채움·격자
                    rule = look.styles.get("write_line") or (None if keep else look.styles.get("write_grid"))
                    if keep:
                        cell.update(fill=look.styles.get("answer_fill", cell.get("fill")), style2_grid=look.styles.get("write_grid"))
                    if not cell.get("style2_grid") and rule and pos.row + pos.rowspan < bottom:
                        edges["bottom"] = rule
            # 원래 아래 선만 있던 쓰기 줄에도 선택한 선 종류를 적용한다.
            if writing and isinstance(old_edges, dict) and set(old_edges) <= {"bottom", "left"}:
                if look.styles.get("write_line"):
                    edges["bottom"] = look.styles["write_line"]
            cell["style2_role"] = "answer" if writing else "table"
            for piece in cell.get("content", []):
                if isinstance(piece, dict) and "run" in piece and head:
                    piece.update(color=cell["color"], bold=True)
    for cell in [] if keep else [c for c in raw if not c.get("style2_role") and light_fill(c.get("fill"))]:
        cell.update(fill=None, fill_to=None)   # 테 없는 칸(카드 글 등)의 옅은 채움도 흰 바탕(2026-12-04)


def _writing_grid(block):
    """빈 쓰기 칸을 작은 표 칸으로 나눈다. 그림·중첩 표·떠 있는 개체를 만들지 않는다."""
    from make_hwpx_cells import layout_table
    from make_worksheet_base import activity_row_heights
    rows = [[{k: v for k, v in c.items() if k != "font"} for c in row] for row in block["rows"]]
    layout, columns = layout_table(rows, 0)
    raw = [c for row in block["rows"] for c in row]
    if not any(c.get("style2_grid") for c in raw):
        return block
    widths = block.get("widths") or [1] * columns
    total_width = block.get("width_px", 698)
    xs, ys = [0.0], [0.0]
    for width in widths:
        xs.append(xs[-1] + width / sum(widths) * total_width)
    measured = {**block, "rows": rows}
    for height in activity_row_heights(measured, total_width, accurate=True):
        ys.append(ys[-1] + height)
    rects = []
    # 원래 열 경계를 보존하면서 최대 30열까지 고르게 나눈다.
    counts = [1] * columns
    while sum(counts) < 30:
        i = max(range(columns), key=lambda n: (xs[n + 1] - xs[n]) / counts[n])
        if (xs[i + 1] - xs[i]) / counts[i] <= 24:
            break
        counts[i] += 1
    gx = sorted({round(xs[i] + (xs[i + 1] - xs[i]) * j / counts[i], 4)
                 for i in range(columns) for j in range(counts[i] + 1)})
    for pos, cell in zip(layout, raw):
        x1, x2 = round(xs[pos.col], 4), round(xs[pos.col + pos.colspan], 4)
        y1, y2 = round(ys[pos.row], 4), round(ys[pos.row + pos.rowspan], 4)
        if not cell.get("style2_grid"):
            rects.append((x1, x2, y1, y2, cell))
            continue
        xx = [x for x in gx if x1 <= x <= x2]
        count = max(1, math.ceil((y2 - y1) / 20))
        yy = [round(y1 + (y2 - y1) * n / count, 4) for n in range(count + 1)]
        # 교사용 답은 첫 모눈 행을 합쳐 보존한다.
        has_text = bool(_cell_text(cell).strip())
        for r, (a, b) in enumerate(zip(yy, yy[1:])):
            intervals = [(x1, x2)] if has_text and r == 0 else list(zip(xx, xx[1:]))
            for l, rr in intervals:
                edges = {side: cell.get("edges", {}).get(side) if outside else cell["style2_grid"]
                         for side, outside in (("left", l == x1), ("right", rr == x2), ("top", a == y1), ("bottom", b == y2))}
                item = {**cell, "text": _cell_text(cell) if has_text and r == 0 else "", "lines": 0,
                        "edges": {s: v for s, v in edges.items() if v}, "pad_px": [0, 0, 0, 0],
                        "size": cell.get("size", 10) if has_text and r == 0 else 1, "spacing": 100}
                item.pop("content", None)
                rects.append((l, rr, a, b, item))
    gx = sorted({x for rect in rects for x in rect[:2]})
    gy = sorted({y for rect in rects for y in rect[2:4]})
    if len(gy) > 501:
        raise ValueError("쓰기 모눈이 500행을 넘음 — 쓰기 칸을 나누세요")
    result = [[] for _ in gy[:-1]]
    for l, rr, a, b, cell in sorted(rects, key=lambda r: (r[2], r[0])):
        first, last = gy.index(a), gy.index(b)
        if last - first > 50:
            raise ValueError("모눈 옆 칸이 50행을 넘음 — 쓰기 칸을 나누세요")
        result[first].append({**cell, "colspan": gx.index(rr) - gx.index(l), "rowspan": last - first,
                              "height_px": max(1, b - a)})
    return {**block, "rows": result, "widths": [b - a for a, b in zip(gx, gx[1:])]}


def _custom_document(spec, look):
    from copy import deepcopy
    result = deepcopy(spec)
    blocks, skip_identity, name_doc = [], False, None
    for index, block in enumerate(result["blocks"]):
        role = block.get("style2_role")
        if role == "head":
            skip_identity = block.get("style2_skip_identity", False)
            name_doc = block.pop("style2_doc", None)
        elif index == 1 and (skip_identity or name_doc is not None):
            if skip_identity:
                continue
            block = _name_table(look, name_doc)
        if block["type"] == "table" and not block.get("style2_role"):
            for row in block["rows"]:
                for cell in row:
                    if cell.get("style2_role") == "tag":
                        cell.pop("content", None)
            goal = any(_cell_text(c) == "학습 목표" for row in block["rows"] for c in row)
            if goal:
                for row in block["rows"]:
                    style = look.styles.get("goal_style" if _cell_text(row[0]) == "학습 목표" else "callout", {})
                    for col, cell in enumerate(row):
                        cell.update(_box_style(style), valign="center", pad_px=[11.34, 11.34, 5.67, 5.67])
                        if style.get("left") and col:
                            cell["edges"].pop("left", None)
                        if col and light_fill(cell.get("fill")):   # 학습 목표 글 칸은 흰 바탕
                            cell.update(fill=None, fill_to=None)
                        if col == 0 and style.get("label_fill"):
                            cell["fill"] = style["label_fill"]
                        cell["style2_role"] = "goal"
            else:
                _content_regions(block, look)
        blocks.append(block)
    def blanks(node):
        if isinstance(node, list):
            return [blanks(item) for item in node]
        if not isinstance(node, dict):
            return node
        node = {key: blanks(value) for key, value in node.items()}
        for key in ("text", "run"):
            if isinstance(node.get(key), str):
                value = re.sub(r"\(\s{4,}\)", "~~            ~~", node[key])
                value = re.sub(r"\( \*\*(.*?)\*\* \)", r"~~\1~~", value)
                if "~~" in value:
                    node.update(blank=True, blank_fill=WHITE)
                node[key] = value
        return node
    result["blocks"] = blanks(blocks)
    result["style2"] = True
    return result


def _styled(node, look):
    if isinstance(node, list):
        return [_styled(item, look) for item in node]
    if not isinstance(node, dict):
        return node
    result = {key: _styled(value, look) for key, value in node.items()}
    if any(key in result for key in ("text", "run", "content")) and result.get("type") != "table":
        size = result.get("size")
        title = size in ("title", "large") or isinstance(size, (int, float)) and size >= 18
        face = (look.title_font if title else look.body_font) or look.body_font
        if face and not (look.styles and result.get("font")):
            result["font"] = FACES[face]
        # 빈 틈 칸(text "" · 크기 없음)은 키우지 않는다: 12pt 가 붙으면 한글이 4px 틈 줄을 약 20px 로 늘려 큰 글씨(v9) f25 가 3쪽이 됐다(2026-12-04)
        blank = result.get("text") == "" and "size" not in node and "run" not in result and not result.get("content")
        if look.scale != 1 and not blank:
            from make_hwpx_design import size_height
            result["size"] = size_height(result.get("size", "normal")) / 100 * look.scale
        if "color" not in result:
            result["color"] = look.ink
        if result.get("type") != "paragraph" and "run" not in result and "shape" not in result:
            result.setdefault("pad_px", [6, 6, 2, 2])
    if look.scale != 1 and "h" in result:
        result["h"] *= look.scale
    return result


def apply_theme(spec, look):
    if look.design:
        if look.design.get("gen") == 4:
            from make_worksheet_design4_skeleton import apply_design4
            return apply_design4(spec, look)
        from make_worksheet_design3 import apply_design
        return apply_design(spec, look)
    if not look.themed:
        return spec
    if look.styles:
        spec = _custom_document(spec, look)
    fonts, notes = collect_fonts(look, _font_installed)     # 설치 확인 함수는 이 모듈의 이름으로 넘긴다(시험이 바꿔 끼움)
    blocks = []
    for block in spec["blocks"]:
        block = _styled(block, look)
        if block["type"] == "table":
            block.setdefault("gap_px", [3, 3])
        blocks.append(block)
    fonts = {**_used_faces(blocks), **fonts}
    result = {**spec, "blocks": blocks, "worksheet_theme": True}
    if fonts:
        result["font_faces"] = fonts
    if notes:
        result["notes"] = [*spec.get("notes", []), *notes]
    return result


def render_hwpx(spec, path):
    """선택 글꼴은 생성 중에만 연결하여 다음 기본 문서의 글꼴 번호를 보존한다."""
    import make_hwpx
    import make_hwpx_design as design
    from make_worksheet_render import worksheet_renderer, editable_content
    if spec.get("style2"):
        spec = {**spec, "blocks": [_writing_grid(block) if block["type"] == "table" else block
                                  for block in spec["blocks"]]}
    if spec.get("worksheet_theme"):
        spec = editable_content(spec)
    with RENDER_LOCK:
        faces, allowed = make_hwpx.EXTRA_FACES, design.FONTS
        try:
            selected = spec.get("font_faces", {})
            make_hwpx.EXTRA_FACES = {**faces, **selected}
            design.FONTS = tuple(dict.fromkeys([*allowed, *selected]))
            from make_worksheet_design3 import design_renderer
            if spec.get("design4"):
                from make_worksheet_design4_render import design_renderer4 as design_renderer
            with worksheet_renderer(make_hwpx, design, spec), design_renderer(make_hwpx, spec):
                return make_hwpx.build_hwpx(spec, path)
        finally:
            make_hwpx.EXTRA_FACES, design.FONTS = faces, allowed

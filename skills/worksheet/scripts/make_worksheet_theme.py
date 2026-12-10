"""활동지의 선택 테마와 글꼴. 테마가 없는 문서는 기존 명세를 그대로 쓴다."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from threading import RLock

from make_worksheet_base import NAVY, TINT, SKY_LINE, BLUE, ANS, WHITE, SKY, PALE, ROW_LINE, HAIR, INK

FACES = {"맑은 고딕": "malgun", "함초롬돋움": "hcr_dotum", "함초롬바탕": "serif",
         "나눔고딕": "nanum_gothic", "나눔명조": "nanum_myeongjo", "바탕": "batang", "돋움": "dotum"}
SHAPES = {"head": ("band", "underline2", "left_bar", "round_box", "info_box", "big_title",
                   "official_table", "notebook", "simple", "rule"),
          "section": ("legacy", "band", "underline", "tag", "number01", "dark_band"),
          "table_head": ("dark", "tint", "lines"),
          "number": ("legacy", "box_outline", "bold_dot", "box_filled", "big01", "paren")}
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

    @property
    def mark(self):
        return {"mark_color": ANS} if self.teacher else {}

    @classmethod
    def from_theme(cls, theme=None, teacher=False):
        values = _theme_values(theme)
        options = {"teacher": teacher, "themed": bool(theme)}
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
    return result


def head_style(block, doc, look):
    """기본 머리 표를 선택한 머리 모양으로 바꾼다."""
    if look.head == "band":
        return block
    rows = [[dict(cell) for cell in row] for row in block["rows"]]
    for row in rows:
        row[0].update(fill=WHITE, color=look.dark)
    title = rows[1][0]
    mode = look.head
    if mode == "rule":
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
        rows = [[{**rows[0][0], "colspan": 2}],
                [title, {"text": doc.get("frame_name", doc.get("lesson", "")), "fill": look.tint,
                         "color": look.dark, "edges": "all", "edge_color": look.line}]]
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


def _font_installed(face):
    """Windows의 시스템·사용자 글꼴 등록에서 이름을 확인한다."""
    try:
        import winreg
    except ImportError:
        return False
    for hive in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
        try:
            with winreg.OpenKey(hive, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Fonts") as key:
                for index in range(winreg.QueryInfoKey(key)[1]):
                    if face.replace(" ", "").lower() in winreg.EnumValue(key, index)[0].replace(" ", "").lower():
                        return True
        except OSError:
            continue
    return False


def _fonts(look):
    faces, notes = {}, []
    for face in (look.title_font, look.body_font):
        if not face:
            continue
        chosen = face
        if face.startswith("나눔") and not _font_installed(face):
            chosen = "맑은 고딕"
            message = f"확인: 글꼴 '{face}'이 없어 맑은 고딕으로 대체함"
            if message not in notes:
                notes.append(message)
        faces[FACES[face]] = chosen
    return faces, notes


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
        if face:
            result["font"] = FACES[face]
        if look.scale != 1:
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
    if not look.themed:
        return spec
    fonts, notes = _fonts(look)
    blocks = []
    for block in spec["blocks"]:
        block = _styled(block, look)
        if block["type"] == "table":
            block.setdefault("gap_px", [3, 3])
        blocks.append(block)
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
    if spec.get("worksheet_theme"):
        spec = editable_content(spec)
    with RENDER_LOCK:
        faces, allowed = make_hwpx.EXTRA_FACES, design.FONTS
        try:
            selected = spec.get("font_faces", {})
            make_hwpx.EXTRA_FACES = {**faces, **selected}
            design.FONTS = tuple(dict.fromkeys([*allowed, *selected]))
            with worksheet_renderer(make_hwpx, design, spec):
                return make_hwpx.build_hwpx(spec, path)
        finally:
            make_hwpx.EXTRA_FACES, design.FONTS = faces, allowed

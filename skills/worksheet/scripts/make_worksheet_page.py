"""학습지 쪽 설정(편집기 2차, 2026-12-04 가-쪽): 쪽 여백 · 머리말 · 꼬리말을 한글 파일로.

자료 `page` = { page_no?: bool, margin?: "narrow"|"wide", header?: "한 줄", footer?: "한 줄" } (모두 선택 사항).
- margin: 디자인의 기본 여백을 '보통'으로 보고 mm 를 더하고 뺀다(좁게 옆 −5 · 위아래 −2, 넓게 옆 +5 · 위아래 +5).
  장면(쪽 그림)이 켜진 새 디자인은 안전 여백이 정해져 있어 무시한다(편집기도 고를 수 없게 막는다).
- header: 한글 머리말(모든 쪽, 왼쪽 한 줄, 고칠 수 있는 글). 머리말 칸을 6mm 로 넓히고 그만큼 위 여백을 줄여 본문 시작 자리는 그대로.
- footer: 한글 꼬리말(모든 쪽, 가운데 한 줄). 쪽 번호가 켜져 있으면 같은 줄에 '꼬리말    1 / 2' 로 놓아 겹치지 않게.
  개념 정리형(꼬리말 표가 따로 있음)은 그 표의 글 자리(foot)에 넣는다.
값은 public/js/ws-render-page.js(화면) · server/ws-page-check.js(서버 정리)와 같다.

make_hwpx.build_section 을 한 번 감싸 둔다(install). 명세에 ws_page 가 없으면 원래 함수를 그대로 부른다 → 옛 기록 회귀 0.
"""

from __future__ import annotations

import re
from dataclasses import replace

MM = 283.465                    # 1mm = HWPUNIT
PX_PER_MM = 1123 / 297          # 화면 쪽 높이(px) / A4 높이(mm): 쪽 끝 쓰기 줄 채우기(fill) 자리 계산용
MARGIN = {"narrow": (-5, -2), "wide": (5, 5)}     # (옆, 위아래) mm
TEXT_MAX = 40                   # 한 줄(본문 너비 안에 10pt 로 들어가는 글자 수)
MIN_SIDE, MIN_Y = round(8 * MM), round(4 * MM)    # 좁게를 해도 이보다 좁히지 않음(인쇄 가능 자리)
HEADER_MIN = round(6 * MM)      # 머리말 글(9~10pt 한 줄)이 들어갈 머리말 칸 높이
FOOT_GAP = "    "
HEADER_ID = "2"                 # 꼬리말 ctrl 은 make_hwpx 가 id="1" 로 쓴다
MARKS = re.compile(r"\{\[[^\]\n]*\]\}|\{\[/\]\}|\[\[|\]\]|\{\{|\}\}|\*\*|(?<!_)__(?!_)")


def one_line(value) -> str:
    """머리말·꼬리말 글: 꼬리표·빈칸·수식·굵게 표기와 줄바꿈을 떼고 한 줄 40자까지."""
    if not isinstance(value, str):
        return ""
    return re.sub(r"\s+", " ", re.sub(r"[\r\n\t]+", " ", MARKS.sub("", value))).strip()[:TEXT_MAX]


def locked(doc: dict) -> bool:
    """여백을 고를 수 없는 디자인인지: 새 디자인(theme.design.id)이고 쪽 장면(꾸밈)이 켜져 있으면."""
    theme = doc.get("theme") if isinstance(doc.get("theme"), dict) else {}
    design, deco = theme.get("design"), theme.get("deco")
    return isinstance(design, dict) and bool(design.get("id")) and not (isinstance(deco, dict) and deco.get("scene") is False)


def page_options(doc) -> dict:
    """자료의 쪽 설정 → { margin, header, footer, page_no }. 하나도 없으면 빈 dict."""
    page = doc.get("page") if isinstance(doc, dict) and isinstance(doc.get("page"), dict) else {}
    margin = page.get("margin") if page.get("margin") in MARGIN and not locked(doc) else ""
    found = {"margin": margin, "header": one_line(page.get("header")), "footer": one_line(page.get("footer"))}
    found = {key: value for key, value in found.items() if value}
    if found:
        found["page_no"] = page.get("page_no") is not False
    return found


def page_doc(doc, options: dict):
    """개념 정리형은 꼬리말 표의 글 자리(foot)에 꼬리말을 넣는다(쪽 번호 칩은 그 표가 그대로 둔다)."""
    if options.get("footer") and isinstance(doc, dict) and "topics" in doc:
        return {**doc, "foot": options["footer"]}
    return doc


def with_page(spec: dict, doc, options: dict) -> dict:
    """명세에 ws_page 를 붙인다(build_section 감싼 함수가 읽음). 설정이 없으면 받은 명세 그대로."""
    from make_worksheet_deco_pages import with_page_bg
    spec = with_page_bg(spec, doc)      # 옛 변주 + 내 그림: theme.page_bg → 명세 page_bg(없으면 그대로, 2026-12-05)
    if not options:
        return spec
    found = dict(options)
    if isinstance(doc, dict) and "topics" in doc:
        found.pop("footer", None)       # 개념 정리형 꼬리말은 page_doc 이 이미 넣음
    return {**spec, "ws_page": found}


def fill_shrink_px(options: dict) -> int:
    """여백 단계 때문에 줄거나(+) 늘어난(−) 본문 높이(px). 쪽 끝 쓰기 줄 채우기 자리에서 뺀다.
    좁게 + 머리말이면 위 여백이 최소값(4mm)에 걸려 덜 줄 수 있으므로 위쪽 변화는 0 으로 친다(쓰기 줄이 쪽을 넘지 않게)."""
    _, dy = MARGIN.get(options.get("margin") or "", (0, 0))
    top = 0 if dy < 0 and options.get("header") else dy
    return round((top + dy) * PX_PER_MM)     # 여백 단계가 없으면 0(정수): 옛 기록의 쪽 채우기 계산이 그대로


# ---------------------------------------------------------------- 한글 파일로 쓸 때

def _margins(xml: str, options: dict) -> str:
    """<hp:margin …/> 의 위·아래·머리말 값을 여백 단계와 머리말에 맞춘다(옆은 layout 이 이미 바꿈)."""
    found = re.search(r"<hp:margin ([^>]*?)/>", xml)
    if not found:
        return xml
    attrs = dict(re.findall(r'(\w+)="(\d+)"', found.group(1)))
    if not all(key in attrs for key in ("header", "top", "bottom")):
        return xml
    top, bottom, header = int(attrs["top"]), int(attrs["bottom"]), int(attrs["header"])
    _, dy = MARGIN.get(options.get("margin") or "", (0, 0))
    if dy:
        top, bottom = max(MIN_Y, top + round(dy * MM)), max(MIN_Y, bottom + round(dy * MM))
    if options.get("header") and header < HEADER_MIN:
        top, header = max(MIN_Y, top + header - HEADER_MIN), HEADER_MIN
    tag = found.group(0)
    for key, value in (("top", top), ("bottom", bottom), ("header", header)):
        tag = re.sub(rf'\b{key}="\d+"', f'{key}="{value}"', tag, count=1)
    return xml[:found.start()] + tag + xml[found.end():]


def _header_run(writer, text: str, width: int, height: int) -> str:
    content = writer.paragraph(writer.runs(text, "body"), "cell", in_cell=True)
    return (f'<hp:run charPrIDRef="{writer.styles.char["body"]}"><hp:ctrl>'
            f'<hp:header id="{HEADER_ID}" applyPageType="BOTH"><hp:subList id="" textDirection="HORIZONTAL" '
            'lineWrap="BREAK" vertAlign="TOP" linkListIDRef="0" linkListNextIDRef="0" '
            f'textWidth="{width}" textHeight="{height}" hasTextRef="0" hasNumRef="0">'
            f'{content}</hp:subList></hp:header></hp:ctrl></hp:run>')


def _writer_class(base, options: dict):
    header, footer, numbers = options.get("header", ""), options.get("footer", ""), options.get("page_no", True)

    class PageWriter(base):
        _ws_foot = False

        def page_number_footer(self, position, text_width, footer_blocks=None):
            head = _header_run(self, header, text_width, HEADER_MIN) if header else ""
            if footer_blocks:                            # 개념 정리형 꼬리말 표
                return head + super().page_number_footer(position, text_width, footer_blocks)
            if not footer:
                return head + (super().page_number_footer(position, text_width, None) if numbers else "")
            self._ws_foot = True
            try:
                return head + super().page_number_footer(position, text_width, None)
            finally:
                self._ws_foot = False

        def _page_number_runs(self, char: str = "body") -> str:
            if not self._ws_foot:
                return super()._page_number_runs(char)
            return self.runs(footer + (FOOT_GAP if numbers else ""), char) + (super()._page_number_runs(char) if numbers else "")

    return PageWriter


def _wrap(original, renderer):
    def build_section(spec, styles, skeleton_section, warnings=None):
        options = spec.get("ws_page") if isinstance(spec, dict) else None
        if not options:
            return original(spec, styles, skeleton_section, warnings)
        saved = renderer._layout_options, renderer._section_run, renderer.SectionWriter
        dx, _ = MARGIN.get(options.get("margin") or "", (0, 0))
        need_footer = bool(options.get("header") or options.get("footer"))

        def layout(document):
            found = saved[0](document)
            if dx:
                found = replace(found, margin=max(MIN_SIDE, found.margin + round(dx * MM)))
            if need_footer and not found.page_numbers:     # 머리말·꼬리말 ctrl 을 놓을 자리(쪽 번호 끔이면 번호는 빼고 씀)
                found = replace(found, page_numbers="center")
            return found

        def section_run(*args, **kwargs):
            return _margins(saved[1](*args, **kwargs), options)

        renderer._layout_options, renderer._section_run = layout, section_run
        renderer.SectionWriter = _writer_class(saved[2], options)
        try:
            return original(spec, styles, skeleton_section, warnings)
        finally:
            renderer._layout_options, renderer._section_run, renderer.SectionWriter = saved
    build_section.ws_page_wrapped = True
    build_section.__wrapped__ = original
    return build_section


def install() -> None:
    """make_hwpx.build_section 을 한 번만 감싼다. 명세에 ws_page 가 없으면 아무것도 바꾸지 않는다."""
    import make_hwpx
    if not getattr(make_hwpx.build_section, "ws_page_wrapped", False):
        make_hwpx.build_section = _wrap(make_hwpx.build_section, make_hwpx)

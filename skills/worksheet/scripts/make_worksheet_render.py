"""공용 생성기를 고치지 않고 활동지의 문단·굵기만 생성 중에 연결한다."""

from contextlib import contextmanager


def editable_content(node):
    """문항 번호·종류 이름표를 글 조각으로 바꿔 글상자를 만들지 않는다."""
    if isinstance(node, list):
        return [editable_content(item) for item in node]
    if not isinstance(node, dict):
        return node
    if "shape" in node:
        return {"run": node.get("text", ""), **{key: value for key, value in node.items()
                if key in ("size", "color", "bold", "font", "ratio", "font_space")}}
    return {key: editable_content(value) for key, value in node.items()}


@contextmanager
def worksheet_renderer(renderer, design, spec):
    if not spec.get("worksheet_theme"):
        yield
        return
    original = {name: getattr(renderer, name) for name in
                ("SectionWriter", "collect_designs", "BOLD_OF", "UNDERLINE_OF", "PARA_STYLES")}

    def variants(key, bold=False, underline=False):
        look = design.char_look(key)
        return design.look_key(look.height / 100, look.color, bold or look.bold,
                               font=look.font, underline=underline or look.underline,
                               shade=look.shade, ratio=look.ratio, spacing=look.spacing,
                               font_space=look.font_space)

    def collect(document):
        borders, chars, spacings = original["collect_designs"](document)
        for block in document.get("blocks", []):
            if block["type"] == "paragraph":
                chars.append(design.item_look_key(block, 10))
        chars.extend(design.marked_style(key) for key in list(chars) if design.marked_style(key))
        # 새 글자 모양에도 굵게·밑줄 대응표와 실제 글자 모양을 함께 등록한다.
        for key in list(chars):
            bold, underline = variants(key, bold=True), variants(key, bold=True, underline=True)
            chars.extend((bold, underline))
            renderer.BOLD_OF[key] = bold
            renderer.UNDERLINE_OF[key] = underline
        return borders, list(dict.fromkeys(chars)), spacings

    class WorksheetWriter(original["SectionWriter"]):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            # 표 문단의 줄 간격을 없애고 지정한 바깥 간격만 사용한다.
            self.app = True

        def _paragraph_block(self, block):
            align = block.get("align", "left")
            para = f"worksheet_{align}" + ("_keep" if block.get("keep_with_next") else "")
            return self.text_paragraph(block["text"], para, design.item_look_key(block, 10))

    try:
        renderer.BOLD_OF = dict(original["BOLD_OF"])
        renderer.UNDERLINE_OF = dict(original["UNDERLINE_OF"])
        renderer.PARA_STYLES = dict(original["PARA_STYLES"])
        for align in ("left", "center", "right", "justify"):
            for keep in (False, True):
                renderer.PARA_STYLES[f"worksheet_{align}" + ("_keep" if keep else "")] = (
                    align.upper(), 145, 0, 75, 0, keep)
        renderer.collect_designs = collect
        renderer.SectionWriter = WorksheetWriter
        yield
    finally:
        for name, value in original.items():
            setattr(renderer, name, value)

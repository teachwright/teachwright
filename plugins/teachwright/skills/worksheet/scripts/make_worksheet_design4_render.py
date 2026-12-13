"""gen 4 디자인을 한글 파일로 쓰는 부분: 쪽 여백·쪽 배경 그림 1장·머리/띠 그림(글자처럼 취급)·글자 음영·빗금 칸.
옛 디자인(make_worksheet_design3.design_renderer)과 같은 자리에서 같은 방식으로 생성기를 잠시 넓힌다."""
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path
import re

from make_worksheet_design3 import MM, PX, SIDES, picture_xml, png_bytes
from make_hwpx_design import width_text  # 정수 굵기를 "1.0 mm" 로(한글은 "1 mm" 을 모르고 가장 가는 선으로 그림)
from make_worksheet_design4 import ART_NAME, color, line, margins4, pv
from make_worksheet_deco_pages import answer_section, extra_fills


def art_path(design, name):
    directory = design.get('art_dir')
    if not directory or not isinstance(name, str) or not ART_NAME.fullmatch(name):
        return None
    try:
        directory = Path(directory).resolve()
        path = (directory / f'{name}.png').resolve()
        return path if path.parent == directory and path.is_file() else None
    except OSError:
        return None


def page_background4(header, section, design, deco, add_image):
    """쪽 배경: 꾸밈 켬 + 그림 있음 → 그림 1장(쪽 전체), 그림 없음 → A 부품의 대체 쪽 테두리·바탕, 꾸밈 끔 → 없음"""
    if not deco.get('scene', True) and not design.get('bg_force'):   # bg_force: 꾸밈 끔 + 내 그림만(흰 바탕에 합친 그림)
        return header, section
    path = Path(design['bg_file']) if isinstance(design.get('bg_file'), str) and design['bg_file'] else None
    no_edges = ''.join(f'<hh:{s}Border type="NONE" width="0.1 mm" color="#000000"/>' for s in SIDES)
    diagonal = '<hh:diagonal type="SOLID" width="0.1 mm" color="#000000"/>'
    binary = None
    if path and path.suffix.lower() == '.png' and path.is_file():
        try:
            binary = add_image(path, 'page')
        except (OSError, ValueError):
            binary = None       # 손상된 그림도 대체 테두리로 낮춘다
    fallback = pv(design, 'A').get('fallback') or {}
    border = line(design, fallback.get('page_border')) if not binary or design.get('bg_edge') else None
    edges = (''.join(f'<hh:{s}Border type="{border[0]}" width="{width_text(border[1])}" color="{border[2]}"/>' for s in SIDES)
             if border else no_edges)
    if binary:
        # bg_edge: 쪽 테 디자인 + 내 그림(바탕색 종이에 합친 그림). 쪽 테두리 선·띄움은 대체 쪽 테 그대로 둔다
        body = (edges + diagonal + '<hc:fillBrush><hc:imgBrush mode="TOTAL">'
                f'<hc:img binaryItemIDRef="{binary}" bright="0" contrast="0" effect="REAL_PIC" alpha="0"/>'
                '</hc:imgBrush></hc:fillBrush>')
        off = round(7 * MM) if border else 0
    else:
        fill = fallback.get('page_fill')
        if not border and not fill:
            return header, section
        body = edges + diagonal
        if fill:
            body += f'<hc:fillBrush><hc:winBrush faceColor="{color(design, fill)}" hatchColor="#999999" alpha="0"/></hc:fillBrush>'
        off = round(7 * MM)
    fid = max(map(int, re.findall(r'<hh:borderFill id="(\d+)"', header))) + 1
    item = (f'<hh:borderFill id="{fid}" threeD="0" shadow="0" centerLine="NONE" breakCellSeparateLine="0">'
            '<hh:slash type="NONE" Crooked="0" isCounter="0"/><hh:backSlash type="NONE" Crooked="0" isCounter="0"/>'
            f'{body}</hh:borderFill>')
    header = re.sub(r'(<hh:borderFills itemCnt=")(\d+)"', lambda m: m[1] + str(int(m[2]) + 1) + '"', header, count=1)
    header = header.replace('</hh:borderFills>', item + '</hh:borderFills>', 1)
    section = re.sub(r'<hp:pageBorderFill type="(BOTH|EVEN|ODD)"[^>]*><hp:offset [^/]*/>',
        lambda m: f'<hp:pageBorderFill type="{m[1]}" borderFillIDRef="{fid}" textBorder="PAPER" headerInside="0" footerInside="0" fillArea="PAPER">'
                  f'<hp:offset left="{off}" right="{off}" top="{off}" bottom="{off}"/>', section)
    return header, section


def hatch_header(header, design):
    """빗금 칸 표지 색(#0D4A01~)을 진짜 바탕색 + 무늬로 바꾼다(make_worksheet_design4.hatch_fill)"""
    for sentinel, (face, hatch, style) in (design.get('_hatch') or {}).items():
        header = header.replace(f'<hc:winBrush faceColor="{sentinel}" hatchColor="#999999" alpha="0"/>',
                                f'<hc:winBrush faceColor="{face}" hatchColor="{hatch}" hatchStyle="{style}" alpha="0"/>')
    return header


@contextmanager
def char_effects(renderer, design):
    """글 조각의 shade(형광펜 음영)를 글자 모양 이름에 싣는다. 외곽선 글자는 쓰지 않는다(속이 빈 흐린 글자)"""
    original_item, original_renderer_item = design.item_look_key, renderer.item_look_key
    original_char = renderer._design_char_pr

    def item_key(item, default_size=9):
        key = original_item(item, default_size)
        if item.get('shade') and '|shade=' not in key:
            key += f'|shade={design._color(item["shade"], "글자 음영")}'
        return key

    def char_xml(char_id, key, font_ids):
        return original_char(char_id, key, font_ids)
    try:
        design.item_look_key = renderer.item_look_key = item_key
        renderer._design_char_pr = char_xml
        yield
    finally:
        design.item_look_key, renderer.item_look_key = original_item, original_renderer_item
        renderer._design_char_pr = original_char


@contextmanager
def design_renderer4(renderer, spec):
    if not spec.get('design4'):
        yield
        return
    import make_hwpx_design as cell_design
    from make_hwpx_shapes import shape_xml
    from make_worksheet_base import activity_row_heights
    d, deco = spec['design4'], spec.get('design4_deco') or {}
    images = {}

    def add_image(path, role):
        data, dimensions = png_bytes(path)
        key = (role, str(path.resolve()))
        if key not in images:
            images[key] = (f'design4_{role}_{len(images) + 1}', data, dimensions)
        return images[key][0]
    original_writer, original_write = renderer.SectionWriter, renderer._write_package
    original_layout, original_section = renderer._layout_options, renderer._section_run
    top, bottom, side = margins4(d, deco)

    def layout(document):
        return replace(original_layout(document), margin=side)

    def section_run(*args, **kwargs):
        xml = original_section(*args, **kwargs)
        return re.sub(r'(<hp:margin [^>]*?)top="\d+" bottom="\d+"',
                      lambda m: m[1] + f'top="{top}" bottom="{bottom}"', xml, count=1)

    class DesignWriter(original_writer):
        def _content_run(self, item, char, shade):
            if isinstance(item, dict) and item.get('design4_image'):
                path = art_path(d, item['design4_image']) if deco.get('mascot', True) else None
                if not path:
                    return self.runs('', char)
                binary = add_image(path, 'art')
                _, dimensions = png_bytes(path)
                height = round(min(14, max(1, item.get('height_mm', 12))) * MM)
                width = round(height * dimensions[0] / dimensions[1])
                if self._room and width > self._room:
                    height = round(height * self._room / width)
                    width = self._room
                xml = picture_xml(binary, next(self._table_ids), width, height, dimensions)
                return f'<hp:run charPrIDRef="{self.styles.char["spacer"]}">{xml}<hp:t/></hp:run>'
            return super()._content_run(item, char, shade)

        def _table_block(self, block):
            if not block.get('design3_round'):
                return super()._table_block(block)
            # 둥근 글상자(글자처럼 취급)는 한 쪽의 절반보다 작은 상자만. 긴 글·합친 칸은 표로 둔다(옛 디자인과 같은 규칙)
            width = self.table_width - 600
            margin = round(4 * MM)
            inner = width - 2 * margin - 400
            estimated = sum(activity_row_heights(block, inner / PX, accurate=True)) * PX * 1.25 + 2 * margin + 600
            if estimated > 120 * MM or any(c.get('rowspan', 1) > 1 for row in block['rows'] for c in row):
                return super()._table_block(block)
            pending = self._page_break_pending
            old_width = self.table_width
            self.table_width = inner
            self._page_break_pending = False
            try:
                inside = super()._table_block({**block, 'width_px': inner / PX, 'keep_together': True})
            finally:
                self.table_width = old_width
                self._page_break_pending = pending
            spec_round = block.get('d4_round') or {}
            border = line(d, spec_round.get('border')) or ['SOLID', 0.7, color(d, 'main')]
            radius = float(spec_round.get('radius_mm', 4)) * MM
            shape = {'shape': 'round', 'w': width / PX, 'h': estimated / PX,
                     'corner': min(50, round(100 * radius / min(width, estimated))),
                     'fill': color(d, 'tint'), 'line': border[2], 'line_px': border[1] * MM / 30}
            xml = shape_xml(shape, next(self._table_ids), inside)
            xml = xml.replace('vertAlign="CENTER" linkListIDRef', 'vertAlign="TOP" linkListIDRef', 1)
            xml = re.sub(r'<hp:textMargin [^/]*/>', f'<hp:textMargin left="{margin}" right="{margin}" top="{margin}" bottom="{margin}"/>', xml)
            return self.paragraph(f'<hp:run charPrIDRef="{self.styles.char["spacer"]}">{xml}<hp:t/></hp:run>',
                                  'anchor_keep' if block.get('keep_with_next') else 'anchor')

    def write(path, order, entries):
        order, entries = list(order), dict(entries)
        header, section = page_background4(entries['Contents/header.xml'].decode('utf-8'),
                                           entries['Contents/section0.xml'].decode('utf-8'), d, deco, add_image)
        header, section, plain = extra_fills(header, section, d, add_image, 'page')   # 짝수 쪽·정답지 배경(조각 편집 때만)
        entries['Contents/header.xml'] = hatch_header(header, d).encode('utf-8')
        entries['Contents/section0.xml'] = section.encode('utf-8')
        answer_section(entries, order, plain)
        manifest = entries['Contents/content.hpf'].decode('utf-8')
        for binary, data, _ in images.values():
            name = f'BinData/{binary}.png'
            entries[name] = data
            order.append(name)
            manifest = manifest.replace('</opf:manifest>',
                f'<opf:item id="{binary}" href="{name}" media-type="image/png" isEmbeded="1"/></opf:manifest>', 1)
        entries['Contents/content.hpf'] = manifest.encode('utf-8')
        original_write(path, order, entries)
    try:
        renderer.SectionWriter = DesignWriter
        renderer._write_package = write
        renderer._layout_options, renderer._section_run = layout, section_run
        with char_effects(renderer, cell_design):
            yield
    finally:
        renderer.SectionWriter, renderer._write_package = original_writer, original_write
        renderer._layout_options, renderer._section_run = original_layout, original_section

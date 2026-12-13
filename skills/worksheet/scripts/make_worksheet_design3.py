"""theme.design 전용 한글 낮춤. 옛 변주의 명세·XML·패키지에는 관여하지 않는다."""
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import replace
import json
import re
import struct
from pathlib import Path

MM = 283.465
PX = 75
SIDES = ('left', 'right', 'top', 'bottom')
SHADOW_GAP_PX = 10   # 2mm 그림자 선(약 7.6px)이 아래 글에 닿지 않게 상자 아래에 둘 최소 간격


def color(design, value, default='ink'):
    value = value or default
    value = design['tokens'].get(value, value)
    if not isinstance(value, str) or not re.fullmatch(r'#[0-9a-fA-F]{6}', value):
        raise ValueError(f'새 디자인 색이 올바르지 않음: {value}')
    return value.upper()


def part(design, name):
    return design.get('part_values', {}).get(name, {}).get('hwp', {})


def edge(design, value, default=('SOLID', 0.7, 'ink')):
    kind, width, ink = value or default
    return [kind, width, color(design, ink)]


def design_look(cls, values, teacher):
    d = deepcopy(values['design'])
    # 새 디자인 글꼴은 웹 글꼴명이 아니라 hwp 짝을 그대로 등록한다.
    title = d['fonts']['title']['hwp']
    body = d['fonts']['body']['hwp']
    if not all(isinstance(f, str) and f.strip() for f in (title, body)):
        raise ValueError('새 디자인의 fonts.hwp가 필요함')
    return cls(teacher=teacher, themed=True, design=d, deco=values.get('deco', {}),
               dark=color(d, 'main'), sub=color(d, 'main2'), tint=color(d, 'tint'),
               line=color(d, 'line'), accent=color(d, 'accent'), ink=color(d, 'ink'),
               scale=float(values.get('scale', 1)), line_px=values.get('line_px'), line_width=0.3)


def band_color(look, number):
    rotate = look.design.get('band_rotate') or ['main']
    return color(look.design, rotate[(number - 1) % len(rotate)])


def light_fill(fill):
    """옅은 채움(본문 바탕색)인가. 번호 칸·꼬리표 같은 진한 채움과 빗금 표지 색은 아니다"""
    if not isinstance(fill, str) or not re.fullmatch(r'#[0-9a-fA-F]{6}', fill):
        return False
    r, g, b = (int(fill[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return 0.299 * r + 0.587 * g + 0.114 * b >= 0.6


def keep_cells(rows):
    """칸 공책(낱말 따라 쓰기)·단답 글자 칸 표인가. 2026-12-04 사용자 결정: 이 둘은 흰 본문·격자 끄기에서 빼고 예전 채움 그대로"""
    from make_worksheet_parts import NB_SAMPLE_COLOR
    from make_worksheet_quiz import ANSWER_CELL_PX
    cells = [c for row in rows for c in row if isinstance(c, dict)]
    if any(c.get('color') == NB_SAMPLE_COLOR for c in cells):
        return True
    return len(rows) == 1 and len(cells) > 2 and all(c.get('height_px') == ANSWER_CELL_PX for c in cells)


def _lined(edges):
    if isinstance(edges, dict):
        return any(isinstance(v, (list, tuple)) and v and v[0] != 'NONE' for v in edges.values())
    return edges != 'none'


def white_boxes(node):
    """테가 있는 상자의 채움 없는 칸 → 흰색(2026-12-04). 채움이 없으면 한글은 쪽 배경(장면 종이 무늬)이 칸 안에 비친다.
    테 없는 칸(틈·짜임 칸)과 맨 위 제목 머리·소제목 띠는 그대로 둔다"""
    if isinstance(node, list):
        for value in node:
            white_boxes(value)
        return node
    if not isinstance(node, dict) or node.get('design3_role') in ('head', 'section'):
        return node
    if node.get('type') == 'table':
        for row in node.get('rows') or []:
            for cell in row:
                if isinstance(cell, dict) and not cell.get('fill') and _lined(cell.get('edges', 'all')):
                    cell['fill'] = '#FFFFFF'
    for value in node.values():
        if isinstance(value, (list, dict)):
            white_boxes(value)
    return node


def readable(ink):
    rgb = [int(ink[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    luminance = sum(w * (v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4)
                    for w, v in zip((.2126, .7152, .0722), rgb))
    return '#FFFFFF' if luminance < .179 else '#111111'


def section_band(number, title, look):
    fill = band_color(look, number)
    common = dict(fill=fill, color=readable(fill), bold=True, size=14,
                  edges='none', pad_px=[8, 8, 6, 6], valign='center')
    return {'type': 'table', 'design3_role': 'section', 'design3_number': number,
            'widths': [7, 93], 'keep_with_next': True, 'gap_px': [6, 3],
            'rows': [[dict(common, text=str(number), align='center'), dict(common, text=title)]]}


def style_table(block, look, kind='table'):
    from make_hwpx_cells import layout_table
    from make_worksheet_base import _without_fonts
    if block.get('design3_styled') or kind == 'columns':
        block['design3_styled'] = True
        return block
    d = look.design
    rows = block.get('rows', [])
    if not rows:
        return block
    # 기존 문항 번호 도형도 글 조각으로 낮춰 편집 가능한 글을 보존한다.
    from make_worksheet_render import editable_content
    rows = block['rows'] = editable_content(rows)
    layout, cols = layout_table(_without_fonts(rows), 0)
    table = part(d, 'table')
    box = part(d, 'box')
    answer = part(d, 'answer')
    is_box = kind in ('card', 'source', 'hint', 'choices')
    if is_box and box.get('kind') == 'tab_table' and len(rows) == 1 and cols == 2:
        label, body = rows[0]
        block['rows'] = rows = [[{**label, 'colspan': 2}], [{**body, 'colspan': 2}]]
        layout, cols = layout_table(_without_fonts(rows), 0)
    outer = edge(d, box.get('border') if is_box else table.get('outer'), ('SOLID', 1.0, 'ink'))
    inner = edge(d, table.get('inner'), ('SOLID', 0.3, 'line'))
    head_bottom = edge(d, table.get('head_bottom'))
    head = kind == 'grid' or bool(block.get('header_rows'))
    if head:
        block.setdefault('header_rows', 1)
    book = table.get('kind') == 'book' and not is_box
    first_col = table.get('first_col')
    # 사전 1판은 첫 열을 html에만 명시했다. 한글의 누락값도 같은 토큰으로 낮춘다.
    html = d.get('part_values', {}).get('table', {}).get('html', {})
    first_col = first_col or html.get('first_col')
    stripe = table.get('stripe', table.get('stripe_fill')) or html.get('stripe')
    keep = keep_cells(rows)   # 칸 공책·단답 글자 칸은 예전 채움 그대로
    raw = [cell for row in rows for cell in row]
    for cell, pos in zip(raw, layout):
        edges = {s: list(inner) for s in SIDES}
        for s, boundary in (('left', pos.col == 0), ('right', pos.col + pos.colspan == cols),
                            ('top', pos.row == 0), ('bottom', pos.row + pos.rowspan == len(rows))):
            if boundary:
                edges[s] = list(outer)
        if book:
            edges = {s: v for s, v in edges.items() if s in ('top', 'bottom')}
        if head and pos.row == 0:
            edges['bottom'] = list(head_bottom)
        elif head and pos.row == 1:
            edges['top'] = list(head_bottom)
        if is_box and box.get('shadow') == 'right_bottom_2mm':
            if pos.col + pos.colspan == cols:
                edges['right'] = ['SOLID', 2.0, color(d, 'ink')]
            if pos.row + pos.rowspan == len(rows):
                edges['bottom'] = ['SOLID', 2.0, color(d, 'ink')]
        cell.update(edges=edges, pad_px=cell.get('pad_px', [7, 7, 4, 4]))
        if head and pos.row == 0:
            fill = color(d, table.get('head_fill', 'main').replace('band', 'main'))
            cell.update(fill=fill, color=color(d, table.get('head_text', '#FFFFFF')), bold=True)
        elif first_col and pos.col == 0 and cols > 1:
            cell.update(fill=color(d, first_col), color=color(d, 'ink'), bold=True)
        elif keep and stripe and pos.row % 2:
            cell['fill'] = color(d, stripe if isinstance(stripe, str) else 'tint2')
        elif keep and is_box:
            cell['fill'] = color(d, 'tint')
        elif light_fill(cell.get('fill')) and not keep:
            cell.pop('fill', None)   # 2026-12-04 흰 본문: 상자·줄무늬·옅은 채움은 흰 바탕(머리 행·머리 열·이름표·번호 칸은 색 유지)
        if cell.get('design3_answer') or cell.get('lines') or not cell.get('text', '').strip() and not cell.get('content'):
            if keep:
                cell['fill'] = color(d, answer.get('fill', 'tint'))
            else:
                cell.pop('fill', None)   # 쓰는 칸은 흰 바탕
            # 표 바깥과 공유선은 끊지 않는다. 한 칸 답 상자에는 답 부품의 선을 쓴다.
            if len(raw) == 1:
                border = edge(d, answer.get('border'))
                cell['edges'] = {'bottom': border} if answer.get('kind') == 'line' else {s: border for s in SIDES}
            cell['blank_fill'] = color(d, 'tint') if keep else '#FFFFFF'
        if is_box and pos.col == 0 and cols > 1 and (pos.colspan < cols or box.get('kind') == 'tab_table' and pos.row == 0) and box.get('band') in ('fill', 'tab', 'bar'):
            cell.update(fill=color(d, 'main'), color=readable(color(d, 'main')), bold=True)
        if cell.get('design3_number_cell'):
            cell.update(fill=color(d, 'main'), color=readable(color(d, 'main')), bold=True)
    block['design3_styled'] = True
    if is_box and box.get('shadow') == 'right_bottom_2mm':
        gap = block.get('gap_px', [3, 3])
        above, below = (gap, gap) if isinstance(gap, (int, float)) else gap
        block['gap_px'] = [above, max(below, SHADOW_GAP_PX)]
    if is_box and box.get('kind') == 'round_box' and d.get('mood') in ('cute', 'pop') and d.get('hwp', {}).get('round_box', True):
        block['design3_round'] = True
    return block


def style_part(blocks, kind, look):
    for block in blocks if isinstance(blocks, list) else [blocks]:
        if block.get('type') == 'table':
            style_table(block, look, kind)
    return blocks


def title_table(block, look):
    d = look.design
    p = part(d, 'title')
    title = block['rows'][1][0]['text']
    meta = block['rows'][0][0]['text']
    common = dict(edges={s: edge(d, p.get('border')) for s in SIDES}, pad_px=[12, 12, 9, 9])
    fill = color(d, p.get('fill', 'tint2'))
    text = color(d, p.get('text', 'main'))
    run = dict(run=title, size=p.get('size_pt', 26), color=text, bold=True, font='d3_title')
    if p.get('shadow_text'):
        run['shadow'] = color(d, p['shadow_text'])
    title_cell = dict(common, content=[run], fill=fill, color=text, bold=True)
    top = dict(common, text=meta, fill=color(d, 'main'), color=readable(color(d, 'main')), bold=True)
    mode = p.get('kind')
    if mode == 'plank':
        title_cell['edges'].update(left=['SOLID', 2.0, color(d, p.get('side', 'ink'))],
                                   right=['SOLID', 2.0, color(d, p.get('side', 'ink'))])
    if mode in ('side_block', 'big_number'):
        label = block.get('design3_subject', '') if mode == 'side_block' else block.get('design3_lesson') or '01'
        side = dict(common, text=str(label), fill=color(d, p.get('block', 'main')),
                    color=readable(color(d, p.get('block', 'main'))), size=18, bold=True, align='center')
        top['colspan'] = 2
        block.update(widths=[20, 80], rows=[[top], [side, title_cell]])
    else:
        block.update(widths=[100], rows=[[top], [title_cell]])
    if mode == 'big_number':
        rule = edge(d, p.get('rule'))
        for cell in block['rows'][-1]:
            cell['edges']['bottom'] = rule
    return block


def page_margins(design, deco):
    """장면 안전 여백(794x1123 화면 기준) → 쪽 위·아래·옆 여백(HWPUNIT). render 의 layout·section_run 과 같은 식"""
    safe = design.get('scene', {}).get('safe', {}) if deco.get('scene', True) else {}
    side = max(4252, round(max(safe.get('left', 0), safe.get('right', 0)) * 59528 / 794))
    top = max(2834, round(safe.get('top', 0) * 84186 / 1123))
    bottom = max(2834, round(safe.get('bottom', 0) * 84186 / 1123))
    return top, bottom, side


def page_capacity(design, deco):
    """새 디자인 쪽의 본문 높이(px): 기본 쪽(위·아래 1984)보다 장면 여백만큼 작다. 쪽 끝 쓰기 칸 채우기(fill)에 쓴다"""
    from make_worksheet_base import ACTIVITY_CAPACITY
    top, bottom, _ = page_margins(design, deco)
    return ACTIVITY_CAPACITY - ((top - 1984) + (bottom - 1984)) * 1123 / 84186


def apply_design(spec, look):
    result = deepcopy(spec)
    d = look.design
    result.update(worksheet_theme=True, style2=True, design3=d, design3_deco=deepcopy(look.deco),
                  font_faces={'d3_title': d['fonts']['title']['hwp'], 'd3_body': d['fonts']['body']['hwp']})
    bands = [b for b in result['blocks'] if b.get('design3_role') == 'section']
    mascots = d.get('mascots', [])
    if look.deco.get('mascot', True) and part(d, 'mascot').get('kind') == 'band_right':
        for index, art in ((0, mascots[0] if mascots else None), (-1, mascots[1] if len(mascots) > 1 else None)):
            if bands and art and not (index == -1 and len(bands) == 1):   # 활동이 하나면 첫·끝 띠가 같아 두 번 붙이지 않는다
                band = bands[index]
                band['widths'] = [7, 80, 13]
                fill = band['rows'][0][0]['fill']
                band['rows'][0].append({'text': '', 'fill': fill, 'edges': 'none', 'align': 'right',
                    'height_px': 58, 'pad_px': [2, 2, 2, 2], 'content': [
                        {'run': '', 'design3_image': art, 'height_mm': part(d, 'mascot').get('height_mm', 12)}]})
    for block in result['blocks']:
        role = block.get('design3_role')
        if role == 'head':
            title_table(block, look)
        elif block['type'] == 'table' and role != 'section':
            style_table(block, look)
        block.setdefault('gap_px', [3, 3])
    def fonts(node):
        if isinstance(node, list):
            return [fonts(v) for v in node]
        if not isinstance(node, dict):
            return node
        node = {k: fonts(v) for k, v in node.items()}
        if any(k in node for k in ('text', 'run', 'content')) and node.get('type') != 'table':
            node.setdefault('color', color(d, 'ink'))
            node['font'] = 'd3_title' if node.get('font') == 'd3_title' or node.get('size') in ('title', 'large') else 'd3_body'
            if look.scale != 1 and node['font'] == 'd3_body':
                from make_hwpx_design import size_height
                node['size'] = size_height(node.get('size', 'normal')) / 100 * look.scale
        return node
    result['blocks'] = white_boxes(fonts(result['blocks']))
    return result


def png_bytes(path):
    data = path.read_bytes()
    if len(data) < 24 or data[:8] != b'\x89PNG\r\n\x1a\n':
        raise ValueError(f'PNG 그림이 아님: {path.name}')
    return data, struct.unpack('>II', data[16:24])


def registered_art(design, art_id):
    directory = design.get('art_dir')
    if not directory:
        return None
    directory = Path(directory).resolve()
    try:
        registry = directory / 'pack.json'
        if not registry.is_file():
            registry = Path(__file__).resolve().parent.parent / 'assets' / 'templates' / 'art' / 'pack.json'
        pack = json.loads(registry.read_text(encoding='utf-8-sig'))
        item = next((p for p in pack['items'] if p['id'] == art_id and p.get('kind') == 'mascot'), None)
        if not item:
            return None
        path = (directory / item['file']).resolve()
        if path.parent != directory or path.suffix.lower() != '.png' or not path.is_file():
            return None
        return path
    except (OSError, ValueError, KeyError):
        return None


def picture_xml(binary_id, object_id, width, height, original):
    from make_hwpx_shapes import _matrix, _position, NO_LINE, _points
    ow, oh = width, height
    return (f'<hp:pic id="{object_id}" zOrder="0" numberingType="PICTURE" textWrap="TOP_AND_BOTTOM" '
            f'textFlow="BOTH_SIDES" lock="0" dropcapstyle="None" href="" groupLevel="0" instid="{object_id}" reverse="0">'
            '<hp:offset x="0" y="0"/>'
            f'<hp:orgSz width="{width}" height="{height}"/><hp:curSz width="{width}" height="{height}"/>'
            '<hp:flip horizontal="0" vertical="0"/>'
            f'<hp:rotationInfo angle="0" centerX="{width // 2}" centerY="{height // 2}" rotateimage="1"/>'
            f'<hp:renderingInfo>{_matrix("transMatrix")}{_matrix("scaMatrix")}{_matrix("rotMatrix")}</hp:renderingInfo>'
            f'{NO_LINE}<hp:imgRect>{_points("rect", width, height)}</hp:imgRect>'
            f'<hp:imgClip left="0" right="{ow}" top="0" bottom="{oh}"/>'
            '<hp:inMargin left="0" right="0" top="0" bottom="0"/>'
            f'<hc:img binaryItemIDRef="{binary_id}" bright="0" contrast="0" effect="REAL_PIC" alpha="0"/>'
            f'<hp:imgDim dimwidth="{ow}" dimheight="{oh}"/>'
            '<hp:effects/>'
            f'<hp:sz width="{width}" widthRelTo="ABSOLUTE" height="{height}" heightRelTo="ABSOLUTE" protect="0"/>'
            f'{_position(None)}<hp:outMargin left="0" right="0" top="0" bottom="0"/></hp:pic>')


def page_background(header, section, design, deco, add_image):
    # 0단계 patch_hwpx.py의 imgBrush와 pageBorderFill XML을 그대로 사용한다.
    if not deco.get('scene', True) and not design.get('bg_force'):   # bg_force: 꾸밈 끔 + 내 그림만
        return header, section
    scene = design.get('scene', {})
    path = Path(scene['png_file']) if scene.get('png_file') else None
    no_edges = ''.join(f'<hh:{s}Border type="NONE" width="0.1 mm" color="#000000"/>' for s in SIDES)
    diagonal = '<hh:diagonal type="SOLID" width="0.1 mm" color="#000000"/>'
    binary = None
    if path and path.is_file():
        try:
            binary = add_image(path, 'scene')
        except (OSError, ValueError):
            pass  # 손상되거나 읽을 수 없는 장면도 테두리·바탕으로 낮춘다.
    fallback = scene.get('fallback', {})
    if binary:
        # bg_edge: 장면 그림 없이 내 그림만 바탕색 종이에 합친 그림. 대체 쪽 테두리 선·띄움은 그대로 둔다
        border = fallback.get('page_border') if design.get('bg_edge') else None
        edges = (''.join(f'<hh:{s}Border type="THICK_SLIM" width="2.0 mm" color="{color(design, border[2])}"/>' for s in SIDES)
                 if border else no_edges)
        body = (edges + diagonal + '<hc:fillBrush><hc:imgBrush mode="TOTAL">'
                f'<hc:img binaryItemIDRef="{binary}" bright="0" contrast="0" effect="REAL_PIC" alpha="0"/>'
                '</hc:imgBrush></hc:fillBrush>')
        off = round(7 * MM) if border else 0
    else:
        border = fallback.get('page_border')
        fill = fallback.get('page_fill')
        if not border and not fill:
            return header, section
        ink = color(design, border[2] if border else 'ink')
        body = ''.join(f'<hh:{s}Border type="THICK_SLIM" width="2.0 mm" color="{ink}"/>' for s in SIDES) + diagonal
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


@contextmanager
def design_renderer(renderer, spec):
    if not spec.get('design3'):
        from make_worksheet_deco_pages import plain_renderer   # 옛 변주 + 내 그림(page_bg)만 쪽 배경. 없으면 아무것도 안 함
        with plain_renderer(renderer, spec):
            yield
        return
    from make_hwpx_shapes import shape_xml
    from make_worksheet_base import activity_row_heights
    d, deco = spec['design3'], spec['design3_deco']
    images = {}
    def add_image(path, role):
        data, dimensions = png_bytes(path)
        key = (role, str(path.resolve()))
        if key not in images:
            images[key] = (f'design3_{role}_{len(images) + 1}', data, dimensions)
        return images[key][0]
    original_writer, original_write = renderer.SectionWriter, renderer._write_package
    original_layout, original_section = renderer._layout_options, renderer._section_run
    # safe는 794x1123 화면 기준. 실제 용지 비율로 HWPUNIT에 옮긴다(page_margins).
    top, bottom, side = page_margins(d, deco)
    def layout(document):
        return replace(original_layout(document), margin=side)
    def section_run(*args, **kwargs):
        xml = original_section(*args, **kwargs)
        return re.sub(r'(<hp:margin [^>]*?)top="\d+" bottom="\d+"',
                      lambda m: m[1] + f'top="{top}" bottom="{bottom}"', xml, count=1)
    class DesignWriter(original_writer):
        def _content_run(self, item, char, shade):
            if isinstance(item, dict) and item.get('design3_image'):
                path = registered_art(d, item['design3_image']) if deco.get('mascot', True) else None
                if not path:
                    return self.runs('', char)
                binary = add_image(path, 'mascot')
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
            # 한 쪽의 절반보다 작은 상자만 허용. 긴 글·합친 칸은 보수적으로 표로 둔다.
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
            p = part(d, 'box')
            border = edge(d, p.get('border'))
            radius = p.get('radius_mm', 4) * MM
            shape = {'shape': 'round', 'w': width / PX, 'h': estimated / PX, 'corner': min(50, round(100 * radius / min(width, estimated))),
                     'fill': color(d, 'tint'), 'line': border[2], 'line_px': border[1] * MM / 30}
            xml = shape_xml(shape, next(self._table_ids), inside)
            xml = xml.replace('vertAlign="CENTER" linkListIDRef', 'vertAlign="TOP" linkListIDRef', 1)
            xml = re.sub(r'<hp:textMargin [^/]*/>', f'<hp:textMargin left="{margin}" right="{margin}" top="{margin}" bottom="{margin}"/>', xml)
            return self.paragraph(f'<hp:run charPrIDRef="{self.styles.char["spacer"]}">{xml}<hp:t/></hp:run>',
                                  'anchor_keep' if block.get('keep_with_next') else 'anchor')

    def write(path, order, entries):
        order, entries = list(order), dict(entries)
        header, section = page_background(entries['Contents/header.xml'].decode('utf-8'),
            entries['Contents/section0.xml'].decode('utf-8'), d, deco, add_image)
        from make_worksheet_deco_pages import answer_section, extra_fills   # 짝수 쪽·정답지 배경(조각 편집 때만)
        header, section, plain = extra_fills(header, section, d, add_image, 'scene')
        entries['Contents/header.xml'] = header.encode('utf-8')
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
        yield
    finally:
        renderer.SectionWriter, renderer._write_package = original_writer, original_write
        renderer._layout_options, renderer._section_run = original_layout, original_section

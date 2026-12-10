"""gen 4 디자인: 블록 차례에 부품을 입힌다(B 제목 · D·E·F 표 · G 뼈대 · H 머리·띠 그림 · I 글꼴).
설계서 tpl/DESIGN4-INTEGRATION.md 4-2 의 G 표: 날개·줄기는 칸마다 열을 더하고(표 안의 표 없음), 머리 짜임은 표를 옮기거나 합친다."""
from copy import deepcopy

from make_worksheet_design3 import readable
from make_worksheet_design4 import (ART_NAME, add_column, color, label_text, line, pv, style_table4,
                                    tiny_cell, title_block4)

NAME_LINES = '(    )학년  (    )반  (    )번\n이름:'
NAME_PARTS = ('(    )학년', '(    )반', '(    )번')
PT_MM = 25.4 / 72
HU_MM = 283.465                 # 1mm = HWPUNIT
PX_HU = 75                      # 칸 여백 1px = 75 HWPUNIT
PAGE_W = 59528                  # A4 너비(HWPUNIT)


def text_mm(text, size):
    """한 줄 글 폭 어림(mm): 한글·전각 1em, 나머지(빈칸·괄호·영숫자) 0.5em.
    한글 2024 PDF 에서 잰 폭보다 조금 넉넉하다(g0431 '(    )학년  (    )반  (    ' 잰 값 42.0mm, 어림 43.9mm)"""
    return sum(1 if ord(c) > 0x2E7F else 0.5 for c in text) * size * PT_MM


def name_lines(width_mm, size):
    """이름 칸 폭에 맞춰 학년·반·번을 줄로 나눈다(글자 크기는 그대로). 한 줄에 다 들어가면 NAME_LINES 와 같다"""
    lines = []
    for part in NAME_PARTS:
        joined = f'{lines[-1]}  {part}' if lines else part
        if lines and text_mm(joined, size) <= width_mm:
            lines[-1] = joined
        else:
            lines.append(part)
    return '\n'.join(lines + ['이름:'])


def split_wide(text, width_mm, size):
    """칸보다 넓은 '이름표: 값' 줄(예: '날짜: (    월    일)')은 이름표 뒤에서 나눈다"""
    out = []
    for line in text.split('\n'):
        if text_mm(line, size) > width_mm and ': ' in line:
            head, rest = line.split(': ', 1)
            out += [head + ':', rest]
        else:
            out.append(line)
    return '\n'.join(out)


def name_cells4(blocks, look):
    """머리 옆 이름 칸(G02)·왼쪽 기둥(G04): 칸이 좁아 '( )학년 ( )반 ( )번' 줄이 한글에서 꺾이면 줄을 나눈다.
    이름 칸 열 폭(머리 그림 열까지 더한 뒤)·쪽 여백·칸 여백·글자 크기(fonts4 뒤)로 셈한다(2026-12-05 g0431 한글 확인)"""
    from make_hwpx_cells import layout_table
    from make_worksheet_base import _without_fonts
    from make_worksheet_design4 import margins4
    _, _, side = margins4(look.design, look.deco)
    width = (PAGE_W - 2 * side) / HU_MM
    for block in blocks:
        if not isinstance(block, dict) or block.get('design3_role') != 'head' or not block.get('widths'):
            continue
        layout, _ = layout_table(_without_fonts(block['rows']), 0)
        total = sum(block['widths']) or 1
        for cell, pos in zip([c for row in block['rows'] for c in row], layout):
            if not isinstance(cell, dict) or not cell.pop('d4_name', False):
                continue
            share = sum(block['widths'][pos.col:pos.col + pos.colspan]) / total
            pad = sum((cell.get('pad_px') or [0, 0])[:2]) * PX_HU / HU_MM
            size = cell.get('size', 10) if isinstance(cell.get('size'), (int, float)) else 10
            inner = width * share - pad
            cell['text'] = split_wide(cell['text'].replace(NAME_LINES, name_lines(inner, size), 1), inner, size)
    return blocks


def _identity_texts(block):
    texts = [str(c.get('text', '')).strip() for row in block.get('rows', []) for c in row]
    return [NAME_LINES] + [t for t in texts[1:] if t]


def _toc_titles(blocks):
    return [(b['d4_number'], b['d4_title']) for b in blocks if b.get('design3_role') == 'section' and 'd4_title' in b]


def _toc_table(look, toc, spec, name_cell=None):
    d = look.design
    fill = color(d, spec.get('fill', 'tint'))
    border = line(d, spec.get('border')) or ['SOLID', 0.7, color(d, 'main')]
    edges = {s: list(border) for s in ('left', 'right', 'top', 'bottom')}
    cells = [{'text': f'{n}. {t}', 'fill': fill, 'color': color(d, spec.get('text', 'ink')), 'bold': True, 'size': 9.5,
              'align': 'center', 'valign': 'center', 'edges': dict(edges), 'pad_px': [4, 4, 3, 3]} for n, t in toc[:8]]
    rows = [cells]
    if name_cell:
        rows.append([{**name_cell, 'colspan': len(cells)}])
    return {'type': 'table', 'widths': [100 / len(cells)] * len(cells), 'rows': rows, 'gap_px': [3, 3],
            'design4_styled': True, 'd4_toc': True}


def _head_side(blocks, hi, look, G, pillar):
    """G02 머리 옆 이름 칸 / G04 왼쪽 기둥 머리: 이름 표를 머리 표의 옆 열로 옮긴다"""
    d = look.design
    head = blocks[hi]
    ident = blocks[hi + 1] if hi + 1 < len(blocks) and blocks[hi + 1].get('d4_identity') else None
    texts = _identity_texts(ident) if ident else [NAME_LINES]
    pct = G.get('side_pct', 26)
    n = len(head['rows'])
    if pillar:
        spec = G.get('pillar') or {}
        fill = color(d, spec.get('fill', 'main'))
        text = '\n'.join([head.get('design3_subject', '')] + texts).strip()
        cell = {'text': text, 'fill': fill, 'color': color(d, spec['text']) if spec.get('text') else readable(fill),
                'bold': True, 'size': 10, 'valign': 'center', 'align': 'center', 'rowspan': n, 'pad_px': [6, 6, 6, 6],
                'edges': {}, 'd4_name': True}
        side = 'left'
    else:
        border = line(d, G.get('border')) or ['SOLID', 0.7, color(d, 'ink')]
        cell = {'text': '\n'.join(texts), 'size': 10, 'valign': 'center', 'align': 'left', 'rowspan': n,
                'pad_px': [8, 8, 6, 6], 'edges': {s: list(border) for s in ('left', 'right', 'top', 'bottom')},
                'd4_name': True}
        side = 'right'
    add_column(head, side, pct, lambda r, count: cell if r == 0 else None)
    head['rows'] = [[c for c in row if c is not None] for row in head['rows']]
    if ident:
        del blocks[hi + 1]


def _wing_cell(look, r, n, text, side, border):
    d = look.design
    C = pv(d, 'C')
    wing = C.get('wing') or {'fill': 'main'}
    fill = color(d, wing.get('fill', 'main'))
    edges = {side: list(border)}
    if r == 0:
        edges['top'] = list(border)
    if r == n - 1:
        edges['bottom'] = list(border)
    if text:
        return {'text': text, 'fill': fill, 'color': color(d, wing['text']) if wing.get('text') else readable(fill),
                'bold': True, 'size': 11, 'align': 'center', 'valign': 'top', 'pad_px': [4, 4, 6, 6],
                'edges': edges, 'font': 'd4_title'}
    return tiny_cell(fill, edges, 2)


def _wings(blocks, look, G, kind):
    """G06·G07·G10 날개 / G08 번호 줄기: 활동마다 그 활동의 표에 옆 열을 더한다"""
    d = look.design
    pct = G.get('side_pct', 14)
    border = line(d, pv(d, 'C').get('border')) or ['SOLID', 0.7, color(d, 'ink')]
    out, section, carry = [], None, None
    for block in blocks:
        if block.get('design3_role') == 'section' and 'd4_number' in block:
            number = block['d4_number']
            section = number
            label = label_text((pv(d, 'C').get('num') or {}).get('label'), number)
            carry = f'{label}\n{block["d4_title"]}'
            side = {'wing_left': 'left', 'wing_right': 'right', 'stem': 'left'}.get(kind, 'left' if number % 2 else 'right')
            block['d4_side'] = side
            out.append(block)
            continue
        if block.get('design4_closing') or block.get('d4_toc'):
            section = None
        if section is None or block.get('type') != 'table' or block.get('paper') or block.get('width_px'):
            if block.get('type') != 'table':
                carry = None            # 글 문단이 먼저 오면 소제목 띠를 그대로 둔다
            out.append(block)
            continue
        band = next((b for b in reversed(out) if b.get('design3_role') == 'section'), None)
        side = band.get('d4_side', 'left') if band else 'left'
        if kind == 'stem':
            # 번호는 소제목 띠 번호 칸에만(화면처럼 한 번, 2026-12-04). 줄기 칸은 선만 — 예전엔 첫 표 줄기 칸에 번호를 또 적었다.
            # 띠 바로 아래 첫 표의 첫 행은 예전 번호 칸과 같은 글 크기·여백의 빈 칸으로 둬 행 높이(=아래 칸 자리)를 그대로 지킨다
            rule = line(d, G.get('line')) or ['SOLID', 1.5, color(d, 'main')]
            def make(r, n, keep=bool(carry)):
                if r == 0 and keep:
                    return {'text': '', 'size': 13, 'valign': 'top', 'edges': {'right': list(rule)}, 'pad_px': [2, 2, 4, 4]}
                return tiny_cell(None, {'right': list(rule)}, 2)
            add_column(block, 'left', G.get('side_pct', 7), make)
            carry = None
        else:
            text = carry
            if carry and band is out[-1]:
                out.pop()               # 소제목 띠는 날개 칸으로 옮긴다
                block['keep_with_next'] = block.get('keep_with_next', False)
            elif carry:
                text = None
            add_column(block, side, pct, lambda r, n, text=text: _wing_cell(look, r, n, text if r == 0 else None, side, border))
            carry = None
        out.append(block)
    return out


def skeleton4(blocks, look):
    d = look.design
    G = pv(d, 'G')
    kind = G.get('kind', 'stack')
    hi = next((i for i, b in enumerate(blocks) if b.get('design3_role') == 'head'), None)
    if hi is None:
        return blocks
    if hi + 1 < len(blocks) and blocks[hi + 1].get('type') == 'table':
        blocks[hi + 1]['d4_identity'] = True
    toc = _toc_titles(blocks)
    has_ident = hi + 1 < len(blocks) and blocks[hi + 1].get('d4_identity')
    if kind == 'name_first' and has_ident:
        blocks[hi], blocks[hi + 1] = blocks[hi + 1], blocks[hi]
    elif kind in ('head_side', 'pillar_head'):
        _head_side(blocks, hi, look, G, kind == 'pillar_head')
    elif kind == 'big_head' and toc:
        box = G.get('box') or {}
        ident = blocks[hi + 1] if has_ident else None
        name = {'text': '  '.join(_identity_texts(ident)).replace('\n', '  '), 'size': 10, 'pad_px': [8, 8, 5, 5],
                'edges': {}, 'valign': 'center'}
        table = _toc_table(look, toc, {**(G.get('toc') or {}), 'border': box.get('border')}, name)
        outer = line(d, box.get('border'))   # 2026-12-04 흰 본문: 이름 칸 줄은 흰 바탕(상자 채움 box.fill 은 쓰지 않음), 테는 그대로
        last = len(table['rows']) - 1
        for r, row in enumerate(table['rows']):
            for c, cell in enumerate(row):
                if r == last:
                    cell['edges'] = {s: list(outer) for s in ('left', 'right', 'bottom')} if outer else {}
        blocks[hi]['gap_px'] = [3, 0]
        table['gap_px'] = [0, 3]
        if ident:
            blocks[hi + 1] = table
        else:
            blocks.insert(hi + 1, table)
    elif kind == 'toc_band' and toc:
        at = hi + 2 if has_ident else hi + 1
        blocks.insert(at, _toc_table(look, toc, G.get('toc') or {}))
    elif kind in ('wing_left', 'wing_right', 'wing_alt', 'stem'):
        blocks = _wings(blocks, look, G, kind)
    return blocks


def _art_cell(look, art, height_mm):
    return {'text': '', 'edges': {}, 'align': 'center', 'valign': 'center', 'pad_px': [2, 2, 2, 2],
            'content': [{'run': '', 'design4_image': art, 'height_mm': height_mm}]}


def pictures4(blocks, look):
    """H 머리·띠 그림(글자처럼 취급). 마스코트를 끄거나 그림 폴더가 없으면 칸도 만들지 않는다"""
    d = look.design
    H = pv(d, 'H')
    art = H.get('art')
    if H.get('kind') not in ('head_img', 'band_img') or not look.deco.get('mascot', True) or not d.get('art_dir'):
        return blocks
    if not isinstance(art, str) or not ART_NAME.fullmatch(art):
        return blocks
    height = min(14, max(6, float(H.get('height_mm', 12))))
    scale = d.get('mascot_scale')   # 편집기에서 크기만 바꾼 마스코트(0.3~3배, 칸 그림은 14mm 를 넘지 않음)
    if isinstance(scale, (int, float)) and not isinstance(scale, bool) and 0.3 <= scale <= 3:
        height = min(14, max(2, height * scale))
    if H['kind'] == 'head_img':
        head = next((b for b in blocks if b.get('design3_role') == 'head'), None)
        if head:
            n = len(head['rows'])
            add_column(head, 'right', 13, lambda r, count: _art_cell(look, art, height) if r == 0 else None)
            head['rows'][0][-1]['rowspan'] = n
            head['rows'] = [[c for c in row if c is not None] for row in head['rows']]
        return blocks
    bands = [b for b in blocks if b.get('design3_role') == 'section' and len(b['rows']) == 1]
    for band in bands[:1] + bands[-1:] if len(bands) > 1 else bands:
        add_column(band, 'right', 13, lambda r, count: _art_cell(look, art, height))
    return blocks


def fonts4(node, look):
    d = look.design
    if isinstance(node, list):
        return [fonts4(v, look) for v in node]
    if not isinstance(node, dict):
        return node
    node = {k: fonts4(v, look) for k, v in node.items()}
    if any(k in node for k in ('text', 'run', 'content')) and node.get('type') != 'table':
        node.setdefault('color', color(d, 'ink'))
        node['font'] = 'd4_title' if node.get('font') == 'd4_title' or node.get('size') in ('title', 'large') else 'd4_body'
        if look.scale != 1 and node['font'] == 'd4_body' and not node.get('d4_plain'):
            from make_hwpx_design import size_height
            node['size'] = max(9.5, size_height(node.get('size', 'normal')) / 100 * look.scale)
    return node


def apply_design4(spec, look):
    result = deepcopy(spec)
    d = look.design
    result.update(worksheet_theme=True, style2=True, design4=d, design4_deco=deepcopy(look.deco),
                  font_faces=dict(d['_faces']))
    blocks = result['blocks']
    for block in blocks:
        role = block.get('design3_role')
        if role == 'head':
            title_block4(block, look)
        elif block['type'] == 'table' and role != 'section':
            style_table4(block, look)
        block.setdefault('gap_px', [3, 3])
    blocks = skeleton4(blocks, look)
    blocks = pictures4(blocks, look)
    from make_worksheet_design3 import white_boxes
    blocks = name_cells4(fonts4(blocks, look), look)       # 좁은 이름 칸은 학년·반·번 줄을 나눈다(글자 크기 그대로)
    result['blocks'] = white_boxes(blocks)   # 테 있는 칸은 흰 바탕(쪽 배경이 비치지 않게)
    return result

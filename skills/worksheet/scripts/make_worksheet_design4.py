"""theme.design.gen == 4 (부품 조합 디자인 g0001~) 한글 낮춤. 옛 변주·옛 디자인(d001~)에는 관여하지 않는다.

입력(서버가 풀어 넘김, tpl/DESIGN4-INTEGRATION.md 1-5·4-2, gen4/D4-CONTRACT.md 5절):
  theme.design = { gen: 4, id, mood, tokens{8}, parts{A..I: id}, safe{top,right,bottom,left}, fit,
                   part_values{A..I: 부품 한글 값}, bg_file?, art_dir?, hwp_variant? }
부품 한글 값의 모양은 tpl/gen4/parts/HWP-KINDS.md. 생성기는 사전 파일을 읽지 않는다.
낮춤 원칙(4-1): 글·표·답 칸은 모두 글자와 표, 떠 있는 개체·잠금 없음, 그림은 쪽 배경 1장과 글자처럼 취급한
작은 그림뿐, 꾸밈을 끄면 그림 0. 본문 글자는 바꾸지 않는다(9.5pt 아래로 내려가지 않음).
한글 파일로 쓰는 부분(쪽 배경·그림·글자 효과·빗금)은 make_worksheet_design4_render.py.
"""
from copy import deepcopy
import re

from make_worksheet_design3 import MM, PX, SIDES, keep_cells, light_fill, readable

TOKENS = ('ink', 'main', 'main2', 'accent', 'tint', 'tint2', 'page', 'line')
LINE_KINDS = ('SOLID', 'DASH', 'DOT', 'DASH_DOT', 'LONG_DASH', 'DOUBLE_SLIM', 'THICK_SLIM',
              'SLIM_THICK', 'SLIM_THICK_SLIM', 'WAVE', 'DOUBLE_WAVE')
# 한글에 함께 깔리는 글꼴(한컴오피스·Windows). 이 밖의 이름은 hwp_fallback 으로 바꾼다
SAFE_FACES = ('맑은 고딕', '함초롬돋움', '함초롬바탕', '나눔고딕', '나눔명조', '바탕', '돋움', '굴림',
              '한컴 말랑말랑 Bold', '한컴 말랑말랑 Regular', '휴먼둥근헤드라인', '휴먼아미체', '휴먼엑스포',
              'HY엽서M', 'HY헤드라인M', 'HY견명조', 'HY견고딕', 'HY그래픽M', 'HY중고딕', '한컴 고딕')
LABELS = {'n': '{n}', '0n': '{n:02}', '활동 n': '활동 {n}', '단계 n': '단계 {n}'}
BOX_KINDS = ('card', 'source', 'hint', 'choices')
WRITE_ROWS = ('rows', 'dotted', 'pair_rows', 'num_rows', 'hatch_cell')   # hatch_cell(F09)도 2026-12-04부터 가로줄 칸
HATCHES = ('HORIZONTAL', 'VERTICAL', 'BACK_SLASH', 'SLASH', 'CROSS', 'CROSS_DIAGONAL')
HATCH_BASE = 0x0D4A00            # 빗금 칸을 header 에서 찾는 표지 색(#0D4A01~). 그릴 때 진짜 색·무늬로 바뀐다
ART_NAME = re.compile(r'[a-z0-9][a-z0-9-]{0,40}')
NOTE_GAP = [6, 3]


def is_gen4(design):
    return isinstance(design, dict) and design.get('gen') == 4


# ---------------------------------------------------------------- 값 읽기
def color(d, value, default='ink'):
    value = value or default
    value = d['tokens'].get(value, value) if value in TOKENS else value
    if not isinstance(value, str) or not re.fullmatch(r'#[0-9a-fA-F]{6}', value):
        raise ValueError(f'디자인 색이 올바르지 않음: {value}')
    return value.upper()


def line(d, value):
    """[종류, 굵기 mm, 색 토큰] → [종류, 굵기, #색]. 없으면 None"""
    if not value:
        return None
    if not isinstance(value, (list, tuple)) or len(value) != 3 or value[0] not in LINE_KINDS:
        raise ValueError(f'디자인 선 값이 올바르지 않음: {value}')
    width = float(value[1])
    if not 0.1 <= width <= 5:
        raise ValueError(f'디자인 선 굵기가 올바르지 않음: {value}')
    return [value[0], width, color(d, value[2])]


def pv(d, axis):
    """부품 한글 값. 서버는 값 그대로 넘기지만 {hwp: …} 로 싸 온 것도 받는다"""
    value = (d.get('part_values') or {}).get(axis) or {}
    if isinstance(value, dict) and isinstance(value.get('hwp'), dict):
        value = value['hwp']
    return value if isinstance(value, dict) else {}


def face(value):
    value = value or {}
    chosen = value.get('hwp')
    if isinstance(chosen, str) and chosen in SAFE_FACES:
        return chosen
    fallback = value.get('hwp_fallback')
    return fallback if isinstance(fallback, str) and fallback in SAFE_FACES else '함초롬돋움'


def hatch_fill(look, face_tok, hatch_tok, style):
    """빗금 칸: 표지 색을 칸 바탕에 두고, 그릴 때 header 의 칠하기를 진짜 바탕색 + 무늬로 바꾼다"""
    if style not in HATCHES:
        return color(look.design, face_tok)
    key = (color(look.design, face_tok), color(look.design, hatch_tok), style)
    table = look.design.setdefault('_hatch', {})
    for sentinel, value in table.items():
        if tuple(value) == key:
            return sentinel
    sentinel = f'#{HATCH_BASE + len(table) + 1:06X}'
    table[sentinel] = list(key)
    return sentinel


# ---------------------------------------------------------------- 보기(Look)
def design4_look(cls, values, teacher):
    d = deepcopy(values['design'])
    if not isinstance(d.get('tokens'), dict):
        raise ValueError('새 디자인의 tokens 가 필요함')
    for name in TOKENS:
        color(d, name)
    fonts = pv(d, 'I')
    d['_faces'] = {'d4_title': face(fonts.get('title')), 'd4_body': face(fonts.get('body'))}
    d['_title_bold'] = bool((fonts.get('title') or {}).get('bold', True))
    deco = values.get('deco') if isinstance(values.get('deco'), dict) else {}
    return cls(teacher=teacher, themed=True, design=d, deco=deco,
               dark=color(d, 'main'), sub=color(d, 'main2'), tint=color(d, 'tint'),
               line=color(d, 'line'), accent=color(d, 'accent'), ink=color(d, 'ink'),
               scale=float(values.get('scale', 1)), line_px=values.get('line_px'), line_width=0.3)


def margins4(d, deco):
    """쪽 위·아래·옆 여백(HWPUNIT). safe(794×1123 화면 기준, 서버가 H 쪽 소품 여백을 이미 더함)를 옮긴다.
    꾸밈을 끄면 기본 여백"""
    safe = d.get('safe') if deco.get('scene', True) and isinstance(d.get('safe'), dict) else {}
    def px(key):
        value = safe.get(key, 0)
        return value if isinstance(value, (int, float)) and 0 <= value <= 200 else 0
    side = max(4252, round(max(px('left'), px('right')) * 59528 / 794))
    top = max(2834, round(px('top') * 84186 / 1123))
    bottom = max(2834, round(px('bottom') * 84186 / 1123))
    return top, bottom, side


def page_capacity4(d, deco):
    from make_worksheet_base import ACTIVITY_CAPACITY
    top, bottom, _ = margins4(d, deco)
    return ACTIVITY_CAPACITY - ((top - 1984) + (bottom - 1984)) * 1123 / 84186


# ---------------------------------------------------------------- 칸 도우미
def edges_all(value):
    return {s: list(value) for s in SIDES} if value else {}


def tiny_cell(fill, edges, height_px, **extra):
    """띠·여백 칸: 글자 1pt, 줄 간격 100%, 여백 0 (높이를 height_px 로만 정함)"""
    cell = {'text': '', 'edges': edges, 'pad_px': [0, 0, 0, 0], 'size': 1, 'spacing': 100,
            'height_px': max(2, height_px), 'd4_plain': True, **extra}
    if fill:
        cell['fill'] = fill
    return cell


def mm_px(mm):
    return mm * MM / PX


def label_text(value, number):
    return LABELS.get(value or 'n', '{n}').format(n=number)


def run(text, d, size, tok, bold=True, font='d4_body', **fx):
    piece = {'run': text, 'size': size, 'color': color(d, tok), 'bold': bold, 'font': font}
    piece.update({k: v for k, v in fx.items() if v})
    return piece


def title_run(text, d, t):
    size = float(t.get('size_pt', 24))
    length = len(text.strip())
    if length > 14:                     # 제목 글자 수 등급(화면 data-tlen 과 같은 문턱)
        size -= 8
    elif length > 8:
        size -= 4
    size = max(16, size)
    quote = t.get('quote') if isinstance(t.get('quote'), list) and len(t['quote']) == 2 else None
    # 글자 외곽선은 쓰지 않는다: 한글에서 속이 빈 흐린 글자가 된다(2026-12-03 한글 확인). 진한 채운 글자 + 그림자로
    fx = {'shadow': color(d, t['shadow']) if t.get('shadow') else None,
          'shade': color(d, t['shade']) if t.get('shade') else None}
    pieces = [run(text, d, size, t.get('text', 'ink'), d.get('_title_bold', True), 'd4_title', **fx)]
    if quote:
        mark = dict(size=size * 1.2, tok='main', bold=False, font='d4_title')
        pieces = [run(quote[0], d, mark['size'], 'main', False, 'd4_title'), *pieces,
                  run(quote[1], d, mark['size'], 'main', False, 'd4_title')]
    return pieces


def scaled(widths, cols, share):
    """기존 열 비율을 share(0~1) 안에 줄인다"""
    widths = list(widths or [1] * cols)
    total = sum(widths) or 1
    return [w / total * 100 * share for w in widths]


# ---------------------------------------------------------------- B 제목
def title_block4(block, look):
    d = look.design
    p = pv(d, 'B')
    kind = p.get('kind', 'fill_cell')
    meta = block['rows'][0][0].get('text', '')
    title = block['rows'][1][0].get('text', '')
    subject = block.get('design3_subject', '')
    lesson = block.get('design3_lesson', '')
    t = p.get('title') or {}
    border = line(d, p.get('border'))
    meta_style = p.get('meta')
    rows, widths = [], [100]

    def meta_cell(colspan=1):
        m = meta_style or {}
        cell = {'text': meta, 'color': color(d, m.get('text', 'ink')), 'bold': True, 'colspan': colspan,
                'pad_px': [10, 10, 4, 4], 'edges': edges_all(border) if m.get('fill') and border else {}}
        if m.get('fill'):
            cell['fill'] = color(d, m['fill'])
        return cell

    def title_cell(colspan=1, edges=None):
        cell = {'text': '', 'content': title_run(title, d, t), 'colspan': colspan, 'pad_px': [12, 12, 8, 8],
                'align': t.get('align', 'center'), 'valign': 'center',
                'edges': edges if edges is not None else edges_all(border)}
        if t.get('fill'):
            cell['fill'] = color(d, t['fill'])
        return cell

    def role_cell(spec):
        role = spec.get('role', 'blank')
        text = {'subject': subject, 'lesson': lesson or '', 'date': '날짜:\n확인:'}.get(role, '')
        if role == 'title':
            cell = title_cell(edges=None if spec.get('edges') is None else {})
        else:
            cell = {'text': text, 'bold': True, 'align': 'center', 'valign': 'center', 'pad_px': [6, 6, 4, 4],
                    'color': color(d, spec.get('text') or ('#FFFFFF' if spec.get('fill') else 'main'))}
            cell['color'] = readable(color(d, spec['fill'])) if spec.get('fill') and not spec.get('text') else cell['color']
            cell['size'] = 9.5 if role == 'date' else 13
            cell['edges'] = edges_all(border)
        if spec.get('fill'):
            cell['fill'] = color(d, spec['fill'])
        if spec.get('edges') is not None:
            cell['edges'] = {s: line(d, v) for s, v in spec['edges'].items() if line(d, v)}
        return cell

    if kind == 'tile_row':
        chars = [c for c in title.strip()]
        plain = 0 < len(chars) <= int(p.get('max_chars', 12)) and all(
            '가' <= c <= '힣' or c == ' ' for c in chars)
        if not plain:            # 영문·숫자가 섞이거나 길면 채움 칸 제목으로
            kind = 'fill_cell'
            t = {**t, 'fill': (p.get('fills') or ['tint'])[0]}
        else:
            fills = p.get('fills') or ['tint', '#FFFFFF']
            widths = [100 / len(chars)] * len(chars)
            rows.append([meta_cell(len(chars))])
            tiles = []
            for i, ch in enumerate(chars):
                tile = title_cell(edges=edges_all(border))
                tile['content'] = title_run(ch, d, t)
                tile['fill'] = color(d, fills[i % len(fills)])
                tile['pad_px'] = [2, 2, 6, 6]
                tiles.append(tile)
            rows.append(tiles)
    if kind == 'fill_cell':
        rows = [[meta_cell()], [title_cell()]]
        for side, value in (p.get('sides') or {}).items():
            rows[1][0]['edges'][side] = line(d, value)
    elif kind == 'split_cells':
        cells = p.get('cells') or [{'role': 'title', 'w': 100}]
        widths = [c.get('w', 1) for c in cells]
        row = [role_cell(c) for c in cells]
        for i, c in enumerate(cells):
            if c.get('role') == 'title' and c.get('fill') is None and t.get('fill'):
                row[i]['fill'] = color(d, t['fill'])
        for side in ('top', 'bottom'):
            if line(d, p.get(side)):
                for cell in row:
                    cell['edges'][side] = line(d, p[side])
        rows = [[meta_cell(len(cells))], row]
    elif kind == 'stack_rows':
        top = p.get('top')
        indent = (p.get('indent') or {}).get('w', 0)
        if top:
            cells = top.get('cells') or []
            parts = [s.strip() for s in meta.split('|') if s.strip()]
            top_row, ws = [], []
            for spec in cells:
                role = spec.get('role')
                text = meta if role == 'meta' else (parts.pop(0) if role == 'meta_part' and parts else '')
                cell = {'text': text, 'bold': True, 'size': 10, 'pad_px': [8, 8, 3, 3], 'valign': 'center',
                        'color': color(d, spec.get('text', 'ink')), 'height_px': mm_px(top.get('h_mm', 7))}
                if spec.get('fill') and role != 'blank':
                    cell['fill'] = color(d, spec['fill'])
                cell['edges'] = edges_all(border) if role != 'blank' else {}
                if line(d, top.get('bottom')):
                    cell['edges']['bottom'] = line(d, top['bottom'])
                top_row.append(cell)
                ws.append(spec.get('w', 1))
            widths = ws
            rows.append(top_row)
            span = len(ws)
        else:
            rows.append([meta_cell()])
            span = 1
        bar = p.get('bar')
        if bar:
            rows.append([tiny_cell(color(d, bar.get('fill', 'main2')), edges_all(border), mm_px(bar.get('h_mm', 4)), colspan=span)])
        edges = {s: line(d, v) for s, v in (p.get('title_edges') or {}).items() if line(d, v)} or edges_all(border)
        if indent and span > 1:
            first = ws[0]
            # 계단: 첫 열 아래는 빈 칸, 제목은 나머지 열을 덮는다
            rows.append([{'text': '', 'edges': {}, 'pad_px': [0, 0, 0, 0]}, title_cell(span - 1, edges)])
            widths = [first] + ws[1:]
        else:
            rows.append([title_cell(span, edges)])
        if bar:
            rows.append([tiny_cell(color(d, bar.get('fill', 'main2')), edges_all(border), mm_px(bar.get('h_mm', 4)), colspan=span)])
    elif kind == 'rule_para':
        rule = {s: line(d, p.get(s)) for s in ('top', 'bottom', 'left') if line(d, p.get(s))}
        head = meta_cell()
        head['edges'] = {}
        if line(d, p.get('top')):
            head['edges']['top'] = rule.pop('top')
        rows = [[head], [title_cell(edges=rule)]]
        if 'left' in rule:
            head['edges']['left'] = rule['left']
    elif kind == 'nested_cell':
        outer = p.get('outer') or {}
        inner = p.get('inner') or {}
        gap = mm_px(p.get('gap_mm', 2.4))
        ofill = color(d, outer.get('fill', 'tint'))
        oline = line(d, outer.get('border'))
        iline = line(d, inner.get('border'))
        cells = p.get('cells') or [{'role': 'title', 'w': 100}]
        inner_cells = []
        for spec in cells:
            cell = title_cell(edges=edges_all(iline)) if spec.get('role') == 'title' else role_cell(spec)
            cell['edges'] = edges_all(iline)
            if inner.get('fill'):
                cell['fill'] = color(d, inner['fill'])
            inner_cells.append(cell)
        ws = [c.get('w', 1) for c in cells]
        widths = [3] + scaled(ws, len(ws), 0.94) + [3]
        span = len(ws) + 2
        def ring(names, colspan=1):
            return tiny_cell(ofill, {s: list(oline) for s in names} if oline else {}, gap, colspan=colspan)
        rows = [[meta_cell(span)],
                [ring(('left', 'top', 'right'), span)],
                [ring(('left',)), *inner_cells, ring(('right',))],
                [ring(('left', 'bottom', 'right'), span)]]
    if not rows:
        rows = [[meta_cell()], [title_cell()]]
    block.update(widths=widths, rows=rows, design4_styled=True, keep_with_next=False)
    block.pop('border', None)
    return block


# ---------------------------------------------------------------- C 소제목 머리
def section_head4(number, title, look):
    d = look.design
    p = pv(d, 'C')
    kind = p.get('kind', 'band_row')
    n, t = p.get('num') or {}, p.get('title') or {}
    border = line(d, p.get('border'))
    label = label_text(n.get('label'), number)

    def num_cell(edges=None):
        cell = {'text': label, 'bold': True, 'size': float(n.get('size_pt', 14)), 'align': 'center', 'valign': 'center',
                'color': color(d, n.get('text', 'main')), 'pad_px': [6, 6, 5, 5],
                'edges': edges if edges is not None else (edges_all(line(d, n.get('border'))) or edges_all(border))}
        if n.get('fill'):
            cell['fill'] = color(d, n['fill'])
            if not n.get('text'):
                cell['color'] = readable(cell['fill'])
        return cell

    def title_cell(edges=None, colspan=1):
        q = t.get('quote') if isinstance(t.get('quote'), list) and len(t['quote']) == 2 else None
        text = f'{q[0]}{title}{q[1]}' if q else title
        cell = {'text': text, 'bold': True, 'size': float(t.get('size_pt', 14)), 'valign': 'center', 'colspan': colspan,
                'color': color(d, t.get('text', 'ink')), 'pad_px': [8, 8, 5, 5],
                'edges': edges if edges is not None else edges_all(border)}
        if t.get('fill'):
            cell['fill'] = color(d, t['fill'])
        return cell

    widths, rows = [9, 91], None
    if kind in ('band_row', 'side_cell'):
        widths = list(p.get('widths') or [9, 91])
        order = p.get('order') or ['num', 'title', 'tail'][:len(widths)]
        tail = p.get('tail') or {}
        row = []
        for role in order:
            if role == 'num':
                row.append(num_cell())
            elif role == 'title':
                row.append(title_cell())
                if p.get('center'):
                    row[-1]['align'] = 'center'
                    row[-1]['text'] = f'{label}  {row[-1]["text"]}'
            else:
                cell = {'text': '', 'edges': {s: line(d, v) for s, v in (tail.get('edges') or {}).items() if line(d, v)}
                        or edges_all(border), 'pad_px': [4, 4, 4, 4]}
                if tail.get('fill'):
                    cell['fill'] = color(d, tail['fill'])
                row.append(cell)
        for side in ('top', 'bottom'):
            if line(d, p.get(side)):
                for cell in row:
                    cell['edges'][side] = line(d, p[side])
        rows = [row]
    elif kind == 'para_rule':
        rule = {s: line(d, p.get(s)) for s in ('top', 'bottom') if line(d, p.get(s))}
        first = num_cell(edges=dict(rule))
        if line(d, n.get('border')):
            first['edges'] = edges_all(line(d, n['border']))
        if line(d, p.get('left')):
            first['edges']['left'] = line(d, p['left'])
        rows = [[first, title_cell(edges=dict(rule))]]
        if p.get('fill'):
            for cell in rows[0]:
                cell.setdefault('fill', color(d, p['fill']))
    elif kind == 'num_cell':
        bottom = line(d, p.get('bottom'))
        first = num_cell(edges={k: v for k, v in (('bottom', line(d, p.get('num_bottom')) or bottom),
                                                  ('top', line(d, p.get('top'))), ('left', line(d, p.get('left')))) if v})
        second = title_cell(edges={k: v for k, v in (('bottom', bottom), ('top', line(d, p.get('top')))) if v})
        rows = [[first, second]]
        widths = [11, 89]
    elif kind == 'tab_row':
        tab_w = p.get('tab_w', 20)
        rule = line(d, p.get('line'))
        tab = num_cell(edges=edges_all(line(d, n.get('border'))) or {})
        tab['size'] = float(n.get('size_pt', 11))
        rest = {'text': '', 'edges': {'bottom': rule} if rule else {}, 'pad_px': [0, 0, 0, 0]}
        body = title_cell(edges={'bottom': rule} if rule else {}, colspan=2)
        if line(d, p.get('left')):
            for cell in (tab, body):
                cell['edges']['left'] = line(d, p['left'])
        rows = [[tab, rest], [body]]
        widths = [tab_w, 100 - tab_w]
    if rows is None:
        rows = [[num_cell(), title_cell()]]
    return {'type': 'table', 'design3_role': 'section', 'design4_styled': True, 'd4_number': number, 'd4_title': title,
            'widths': widths, 'keep_with_next': True, 'gap_px': list(NOTE_GAP), 'rows': rows}


# ---------------------------------------------------------------- D·E·F 표
def _write_cell(cell):
    text = cell.get('text', '')
    return bool(cell.get('design3_answer') or cell.get('lines')
                or (not str(text).strip() and not cell.get('content') and not cell.get('d4_plain')))


def style_table4(block, look, kind='table'):
    from make_hwpx_cells import layout_table
    from make_worksheet_base import _without_fonts
    from make_worksheet_render import editable_content
    if block.get('design4_styled') or kind == 'columns' or not block.get('rows'):
        block['design4_styled'] = True
        return block
    d = look.design
    E, D, F = pv(d, 'E'), pv(d, 'D'), pv(d, 'F')
    rows = block['rows'] = editable_content(block['rows'])
    layout, cols = layout_table(_without_fonts(rows), 0)
    is_box = kind in BOX_KINDS
    if is_box and D.get('kind') == 'tab_table' and len(rows) == 1 and cols == 2:
        label, body = rows[0]
        block['rows'] = rows = [[{**label, 'colspan': 2}], [{**body, 'colspan': 2}]]
        layout, cols = layout_table(_without_fonts(rows), 0)
    ekind = E.get('kind', 'grid')
    if is_box:
        outer = line(d, D.get('border')) or ['SOLID', 0.7, color(d, 'ink')]
        inner = outer
    else:
        outer = line(d, E.get('outer')) or ['SOLID', 1.0, color(d, 'ink')]
        if ekind == 'double_out':
            outer = ['DOUBLE_SLIM', max(outer[1], 1.0), outer[2]]
        inner = line(d, E.get('inner')) or ['SOLID', 0.4, color(d, 'line')]
    inner_h = None if is_box else line(d, E.get('inner_h'))
    inner_v = None if is_box else line(d, E.get('inner_v'))
    if not is_box and ekind == 'thick_cols' and not inner_v:
        inner_v = ['SOLID', 0.7, color(d, 'main')]
    head_spec = E.get('head') or {}
    head = not is_box and (kind == 'grid' or bool(block.get('header_rows')))
    if head:
        block.setdefault('header_rows', 1)
    head_bottom = line(d, head_spec.get('bottom')) or list(outer)
    book = ekind == 'book' and not is_box
    first_col = E.get('first_col') if ekind == 'first_col' else None
    stripe = E.get('stripe') if ekind == 'stripe' else None
    keep = keep_cells(rows)   # 칸 공책·단답 글자 칸은 예전 채움·빗금 그대로(2026-12-04 사용자 결정)
    raw = [cell for row in rows for cell in row]
    f_kind = F.get('kind', 'cell')
    sides_over = {s: line(d, v) for s, v in (D.get('sides') or {}).items() if line(d, v)} if is_box else {}
    # 2026-12-04 2쪽 지키기: 같은 줄에 글 칸이 있는 빈 칸(〈보기〉 왼쪽 들여쓰기 칸 등)은 쓰기 칸이 아니다.
    # 칸 공책(grid_cells)이 이런 칸까지 모눈으로 쪼개면 옆 글 칸과 행이 얽혀 한글에서 표가 늘어나 3·4쪽이 됐다(f25 × F02 5개)
    def _texty(c):
        return bool(str(c.get('text', '')).strip() or c.get('content'))
    beside = [any(_texty(o) and o is not c and op.row < p.row + p.rowspan and p.row < op.row + op.rowspan
                  for o, op in zip(raw, layout)) for c, p in zip(raw, layout)]
    for (cell, pos), near_text in zip(zip(raw, layout), beside):
        edges = {}
        for s, boundary in (('left', pos.col == 0), ('right', pos.col + pos.colspan == cols),
                            ('top', pos.row == 0), ('bottom', pos.row + pos.rowspan == len(rows))):
            if boundary:
                edges[s] = list(sides_over.get(s) or outer)
            else:
                edges[s] = list((inner_v if s in ('left', 'right') else inner_h) or inner)
        if is_box and D.get('kind') == 'table_bar' and not D.get('border'):
            edges = {s: v for s, v in edges.items() if s in sides_over}
        if book:
            edges = {s: v for s, v in edges.items() if s in ('top', 'bottom')}
        if head and pos.row == 0:
            edges['bottom'] = list(head_bottom)
        elif head and pos.row == 1:
            edges['top'] = list(head_bottom)
        if is_box and D.get('kind') == 'table_shadow':
            shadow = D.get('shadow') or {}
            heavy = ['SOLID', float(shadow.get('mm', 1.5)), color(d, shadow.get('color', 'ink'))]
            if pos.col + pos.colspan == cols:
                edges['right'] = heavy
            if pos.row + pos.rowspan == len(rows):
                edges['bottom'] = list(heavy)
        cell.update(edges=edges, pad_px=cell.get('pad_px', [7, 7, 4, 4]))
        if head and pos.row == 0:
            if head_spec.get('fill'):
                cell['fill'] = color(d, head_spec['fill'])
            else:
                cell.pop('fill', None)
            cell.update(color=color(d, head_spec.get('text', '#FFFFFF')), bold=True)
        elif first_col and pos.col == 0 and cols > 1:
            cell.update(fill=color(d, first_col.get('fill', 'tint')), color=color(d, first_col.get('text', 'ink')), bold=True)
        elif keep and stripe and pos.row % 2 == 0 and pos.row > 0:
            cell['fill'] = color(d, stripe)
        elif keep and is_box and D.get('fill'):
            cell['fill'] = color(d, D['fill'])
        elif light_fill(cell.get('fill')) and not keep:
            # 2026-12-04 흰 본문: 상자(D.fill)·줄무늬(E stripe)·앞 단계의 옅은 채움은 모두 흰 바탕.
            # 진한 채움(번호 칸·꼬리표)과 표 머리 행·머리 열, 아래 상자 이름표는 색을 둔다
            cell.pop('fill', None)
        if _write_cell(cell):
            _answer_cell(cell, look, F, 'cell' if f_kind == 'grid_cells' and near_text else f_kind, len(raw) == 1, keep)
        if is_box and pos.col == 0 and cols > 1 and (pos.colspan < cols or D.get('kind') == 'tab_table' and pos.row == 0):
            lab = D.get('label') or {'fill': 'main'}
            fill = color(d, lab.get('fill', 'main'))
            cell.update(fill=fill, color=color(d, lab['text']) if lab.get('text') else readable(fill), bold=True)
        if cell.get('design3_number_cell'):
            cell.update(fill=color(d, 'main'), color=readable(color(d, 'main')), bold=True)
    block['design4_styled'] = True
    # 일치율(2026-12-04): '붙이는 곳' 이름표 칸이 18% 라 굵은 글이 6~7줄로 꺾였다 → 24%. 편집기 '한글 모양'(css/ws-edit.css .wv-hl .w-space)도 같은 값
    if kind == 'space' and cols == 2:
        block['widths'] = [24, 76]
    # 문항 보기 줄 22px 는 10.5pt·145% 글(약 20px)과 칸 여백(위아래 4px)보다 낮아 글이 선 위로 넘쳤다 → 26px · 가운데
    if kind == 'question':
        for cell in raw:
            if cell.get('height_px') == 22:
                cell.update(height_px=26, valign='center')
    if kind == 'lines' or f_kind in WRITE_ROWS:
        _line_rows(block, look, F, kind == 'lines')
    if is_box:
        _box_shape(block, look, D)
    return block


def _answer_cell(cell, look, F, f_kind, single, keep=False):
    # 2026-12-04 흰 본문: 쓰는 칸은 늘 흰 바탕(F.fill 무시), 칸 안 격자·빗금 없음(F09 모눈 칸은 줄 칸으로 나눈다).
    # keep(칸 공책·단답 글자 칸)은 예전대로 F.fill·빗금·빈칸 색
    d = look.design
    empty = not str(cell.get('text', '')).strip() and not cell.get('content')
    if keep:
        if F.get('fill'):
            cell['fill'] = color(d, F['fill'])
        if f_kind == 'hatch_cell' and empty:
            cell['fill'] = hatch_fill(look, F.get('fill') or 'tint', 'line', F.get('hatch', 'CROSS'))
    else:
        cell.pop('fill', None)
    border = line(d, F.get('border'))
    if single and border:
        cell['edges'] = edges_all(border)
    if not keep and not any(cell.get('edges', {}).values()):
        cell['edges'] = edges_all(['SOLID', 0.4, color(d, 'main')])   # 테 없이 뜨는 흰 칸에 주 색 가는 테
    cell['blank_fill'] = color(d, 'tint') if keep else '#FFFFFF'
    tall = cell.get('lines', 0) > 0 or cell.get('height_px', 0) >= 40
    if f_kind == 'label_cell' and empty and tall:
        lab = F.get('label') or {}
        tok = lab.get('color', 'main')
        tok = lab.get('fill', 'main') if color(d, tok) == '#FFFFFF' else tok   # 흰 칸 위 흰 글자는 안 보임 → 꼬리표 색 글자
        cell['content'] = [run(lab.get('text', '내 생각'), d, 9.5, tok, True), '  ']
        cell['valign'] = 'top'


def _line_rows(block, look, F, lines_part):
    """쓰기 칸(빈 칸, 2줄 이상)을 한 줄씩의 행으로 나눠 줄 공책 선을 긋는다. 다른 칸은 나눈 행을 덮게 합친다"""
    from make_hwpx_cells import layout_table
    from make_worksheet_base import _without_fonts
    d = look.design
    kind = F.get('kind', 'rows')
    strong = line(d, F.get('line')) or ['SOLID', 0.4, color(d, 'line')]
    faint = line(d, F.get('faint')) or ['SOLID', 0.12, color(d, 'line')]
    rows = block['rows']
    layout, cols = layout_table(_without_fonts(rows), 0)
    raw = [cell for row in rows for cell in row]
    if lines_part:
        for i, cell in enumerate(raw):
            if 'bottom' in cell.get('edges', {}) and len(cell['edges']) <= 2:
                cell['edges']['bottom'] = list(faint if kind == 'pair_rows' and i % 2 == 0 else strong)
        return
    split = {}
    for cell, pos in zip(raw, layout):
        if (pos.rowspan == 1 and _write_cell(cell) and not str(cell.get('text', '')).strip()
                and not cell.get('content') and int(cell.get('lines', 0)) >= 2):
            split[pos.row] = max(split.get(pos.row, 1), min(int(cell['lines']), 12))
    if not split:
        return
    start, at = [], 0
    for r in range(len(rows) + 1):
        start.append(at)
        at += split.get(r, 1)
    placed = []
    for cell, pos in zip(raw, layout):
        k = split.get(pos.row, 1)
        first = start[pos.row]
        if k > 1 and pos.rowspan == 1 and _write_cell(cell) and not str(cell.get('text', '')).strip() and not cell.get('content'):
            edges = cell.get('edges', {})
            for i in range(k):
                piece = {**cell, 'lines': 1, 'rowspan': 1, 'edges': {s: list(v) for s, v in edges.items() if s in ('left', 'right')}}
                if i == 0 and 'top' in edges:
                    piece['edges']['top'] = list(edges['top'])
                if i < k - 1:
                    piece['edges']['bottom'] = list(faint if kind == 'pair_rows' and i % 2 == 0 else strong)
                    if kind == 'dotted':
                        piece['edges']['bottom'] = ['DOT', max(0.4, strong[1]), strong[2]]
                elif 'bottom' in edges:
                    piece['edges']['bottom'] = list(edges['bottom'])
                if kind == 'num_rows':
                    num = F.get('num') or {}
                    piece['content'] = [run(f'{i + 1}', d, 9.5, num.get('color', 'main'), True), '   ']
                    piece['valign'] = 'center'
                placed.append((first + i, pos.col, piece))
        else:
            span = start[pos.row + pos.rowspan] - first
            placed.append((first, pos.col, {**cell, 'rowspan': span} if span > 1 else cell))
    new_rows = [[] for _ in range(start[-1])]     # start[-1] = 나눈 뒤 행 수(at 은 끝 표시까지 하나 더 센 값이라 쓰지 않는다)
    for r, _, cell in sorted(placed, key=lambda x: (x[0], x[1])):
        new_rows[r].append(cell)
    block['rows'] = new_rows
    if any(not row for row in block['rows']):
        raise ValueError('쓰기 줄을 나누다 빈 행이 생김')


def _box_shape(block, look, D):
    d = look.design
    kind = D.get('kind', 'table')
    if kind == 'nested':
        outer = D.get('outer') or {}
        fill = (hatch_fill(look, outer.get('fill', 'tint'), 'main', outer['hatch']) if outer.get('hatch')
                else color(d, outer.get('fill', 'tint')))
        ring(block, fill, line(d, outer.get('border')), mm_px(D.get('gap_mm', 2.4)))
    elif kind == 'table_bar' and D.get('strip'):
        strip = D['strip']
        add_column(block, 'left', 2.2, lambda r, n: tiny_cell(
            color(d, strip.get('fill', 'tint')),
            {k: v for k, v in (('right', line(d, strip.get('line'))), ('left', line(d, D.get('border'))),
                               ('top', line(d, D.get('border')) if r == 0 else None),
                               ('bottom', line(d, D.get('border')) if r == n - 1 else None)) if v}, 4))
    elif kind == 'round_box':
        # 서버가 round_box 를 넘기면 그대로, 없으면 넉넉 등급(fit 없음)일 때만. 빽빽한 구성은 둥근 글상자가 쪽을 넘긴다
        allowed = d['round_box'] if isinstance(d.get('round_box'), bool) else not d.get('fit')
        if d.get('mood') in (D.get('moods') or ['cute', 'pop']) and allowed:
            block['design3_round'] = True
            block['d4_round'] = {'radius_mm': D.get('radius_mm', 4), 'border': D.get('border')}
    block['keep_together'] = block.get('keep_together', False)


def add_column(block, side, pct, make):
    """모든 행의 왼쪽(오른쪽)에 칸 하나를 더한다. make(행 번호, 행 수) → 칸"""
    from make_hwpx_cells import layout_table
    from make_worksheet_base import _without_fonts
    rows = block['rows']
    _, cols = layout_table(_without_fonts(rows), 0)
    share = 1 - pct / 100
    widths = scaled(block.get('widths'), cols, share)
    block['widths'] = [pct] + widths if side == 'left' else widths + [pct]
    n = len(rows)
    block['rows'] = [([make(r, n)] + row) if side == 'left' else (row + [make(r, n)]) for r, row in enumerate(rows)]


def ring(block, fill, border, gap):
    """띄운 겹 테: 바깥 채움 고리 칸(위·아래 행, 양옆 열)을 둘러 표 안의 표 없이 낮춘다"""
    from make_hwpx_cells import layout_table
    from make_worksheet_base import _without_fonts
    _, cols = layout_table(_without_fonts(block['rows']), 0)
    side_pct = 2.4
    add_column(block, 'left', side_pct, lambda r, n: tiny_cell(fill, {'left': border} if border else {}, 4))
    add_column(block, 'right', side_pct * 100 / (100 - side_pct), lambda r, n: tiny_cell(fill, {'right': border} if border else {}, 4))
    span = cols + 2
    edge = lambda *names: {s: list(border) for s in names} if border else {}
    block['rows'] = ([[tiny_cell(fill, edge('left', 'right', 'top'), gap, colspan=span)]] + block['rows']
                     + [[tiny_cell(fill, edge('left', 'right', 'bottom'), gap, colspan=span)]])


def style_part4(blocks, kind, look):
    for block in blocks if isinstance(blocks, list) else [blocks]:
        if block.get('type') == 'table':
            style_table4(block, look, kind)
    return blocks


def fill_pages4(blocks, capacity, side=4252):
    """쪽 끝 쓰기 칸을 남는 높이만큼 늘린다(make_worksheet_pages.fill_writing 흐름, side: 옆 여백 HWPUNIT).
    날개·고리 열이 더해진 표도 깨지지 않게 줄을 더할 때 마지막 행을 통째로(글은 비우고) 복사한다"""
    from make_worksheet_pages import fill_writing

    def grow(block, kind, extra):
        last = block['rows'][-1]
        writing = [c for c in last if not c.get('d4_plain')]
        if not writing:
            return
        cell = writing[-1]
        if kind == 'lines':
            pitch = max(24, cell.get('height_px', 32))
            for _ in range(min(int(extra // pitch), 500 - len(block['rows']))):
                row = []
                for c in last:
                    copy = {k: v for k, v in c.items() if k not in ('content', 'rowspan')}
                    copy.update(text='', lines=0, height_px=pitch if not c.get('d4_plain') else c.get('height_px', 2))
                    row.append(copy)
                block['rows'].append(row)
        else:
            cell['height_px'] = max(cell.get('height_px', 0), cell.get('lines', 0) * 32) + extra
            cell['lines'] = 0
    return fill_writing(blocks, capacity, side, True, grow)

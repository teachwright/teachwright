# -*- coding: utf-8 -*-
"""쪽마다 다른 쪽 배경(장면 조각 편집, 2026-12-04 설계 6-5절). 3·4세대 쪽 배경 함수가 그림 한 장을 넣은 뒤에 부른다.

- design.bg_file_even: 짝수 쪽 배경. pageBorderFill 의 EVEN 만 이 그림으로(BOTH·ODD 는 홀수 쪽 그림).
  한글 2024 실물 확인: BOTH·ODD = A, EVEN = B 이면 1쪽 A · 2쪽 B 로 그린다.
- design.bg_file_plain: 쪽을 가진 그림(내 그림·떼어 낸 마스코트)을 뺀 배경. 교사용 정답지를 새 구역(section1)으로 시작하고
  그 구역의 쪽 배경을 이 그림으로 한다(정답지 쪽에는 내 그림을 넣지 않는다). 한글 실물 확인: 쪽 번호·꼬리말이 이어지고 다시 열어 고칠 수 있다.
- 두 값이 없으면 아무것도 바꾸지 않는다(지금 출력과 한 글자도 같음). 그림은 여전히 쪽 배경뿐이라 떠 있는 개체 0.
- 옛 변주(v1~v17, 2026-12-05): theme.design 이 없고 서버가 theme.page_bg { bg_file, bg_file_even?, bg_file_plain? } 를 넘기면
  명세 page_bg 로 옮기고(with_page_bg), 쓸 때 지금 쪽 테두리(borderFill)를 복사해 바탕만 그 그림으로 바꾼다(plain_renderer). 테 선·띄움은 그대로.
"""
import re
from contextlib import contextmanager
from pathlib import Path

ANSWER_TITLE = '정답과 해설'
COL_PR = ('<hp:ctrl><hp:colPr id="" type="NEWSPAPER" layout="LEFT" colCount="1" sameSz="1" sameGap="0"/></hp:ctrl>')


def _png(value):
    path = Path(value) if isinstance(value, str) and value else None
    return path if path and path.suffix.lower() == '.png' and path.is_file() else None


def _copy_fill(header, fid, binary):
    """borderFill fid 를 그림만 바꿔 하나 더 만든다 → (header, 새 id)"""
    m = re.search(rf'<hh:borderFill id="{fid}" .*?</hh:borderFill>', header, re.S)
    if not m or 'binaryItemIDRef="' not in m[0]:
        return header, None
    nid = max(map(int, re.findall(r'<hh:borderFill id="(\d+)"', header))) + 1
    item = re.sub(r'binaryItemIDRef="[^"]*"', f'binaryItemIDRef="{binary}"', m[0].replace(f'id="{fid}"', f'id="{nid}"', 1), count=1)
    header = re.sub(r'(<hh:borderFills itemCnt=")(\d+)"', lambda k: k[1] + str(int(k[2]) + 1) + '"', header, count=1)
    return header.replace('</hh:borderFills>', item + '</hh:borderFills>', 1), nid


def extra_fills(header, section, design, add_image, role):
    """짝수 쪽·정답지 배경을 더한다 → (header, section, 정답지 borderFill id 또는 None)"""
    even, plain = _png(design.get('bg_file_even')), _png(design.get('bg_file_plain'))
    if not even and not plain:
        return header, section, None
    m = re.search(r'<hp:pageBorderFill type="BOTH" borderFillIDRef="(\d+)"', section)
    if not m:
        return header, section, None
    fid = m[1]
    if even:
        try:
            header, eid = _copy_fill(header, fid, add_image(even, role + 'even'))
        except (OSError, ValueError):
            eid = None
        if eid:
            section = re.sub(r'(<hp:pageBorderFill type="EVEN" borderFillIDRef=")\d+', rf'\g<1>{eid}', section, count=1)
    pid = None
    if plain and _answer_start(section) is not None:   # 정답지가 있는 교사용 파일에만(학생용에 쓰지 않는 그림을 넣지 않음)
        try:
            header, pid = _copy_fill(header, fid, add_image(plain, role + 'plain'))
        except (OSError, ValueError):
            pid = None
    return header, section, pid


def _answer_start(section):
    """교사용 정답지가 시작하는 문단(쪽 나눔 + '정답과 해설' 제목 표)의 자리. 없으면 None"""
    starts = [m.start() for m in re.finditer(r'<hp:p id="\d+" [^>]*pageBreak="1"', section)]
    for at in reversed(starts):
        end = section.find('</hp:p>', at)
        if end > 0 and f'<hp:t>{ANSWER_TITLE}</hp:t>' in section[at:end]:
            return at
    return None


def answer_section(entries, order, plain_fid):
    """정답지를 새 구역(section1.xml)으로 나눈다. 새 구역의 쪽 배경은 plain_fid. 정답지가 없으면 그대로"""
    if not plain_fid or 'Contents/section1.xml' in entries:
        return
    section = entries['Contents/section0.xml'].decode('utf-8')
    cut = _answer_start(section)
    sec = re.search(r'<hp:secPr .*?</hp:secPr>', section, re.S)
    close = section.rfind('</hs:sec>')
    if cut is None or not sec or close < cut:
        return
    head_end = section.find('>', section.find('<hs:sec')) + 1
    sec1 = re.sub(r'(<hp:pageBorderFill type="\w+" borderFillIDRef=")\d+', rf'\g<1>{plain_fid}', sec[0])
    body = section[cut:close]
    first = body.find('>') + 1
    # 쪽 나눔 대신 구역 시작이 새 쪽을 연다. 구역 정의는 첫 문단의 첫 run(쪽 번호는 secPr 의 startNum page="0" 으로 이어짐)
    body = (body[:first].replace('pageBreak="1"', 'pageBreak="0"', 1) + '<hp:run charPrIDRef="0">' + sec1 + COL_PR
            + '</hp:run>' + body[first:])
    entries['Contents/section0.xml'] = (section[:cut] + '</hs:sec>').encode('utf-8')
    entries['Contents/section1.xml'] = (section[:head_end] + body + '</hs:sec>').encode('utf-8')
    if 'Contents/section1.xml' not in order:
        at = order.index('Contents/section0.xml') + 1 if 'Contents/section0.xml' in order else len(order)
        order.insert(at, 'Contents/section1.xml')
    hpf = entries['Contents/content.hpf'].decode('utf-8')
    hpf = hpf.replace('<opf:item id="section0" href="Contents/section0.xml" media-type="application/xml"/>',
                      '<opf:item id="section0" href="Contents/section0.xml" media-type="application/xml"/>'
                      '<opf:item id="section1" href="Contents/section1.xml" media-type="application/xml"/>', 1)
    hpf = hpf.replace('<opf:itemref idref="section0" linear="yes"/>',
                      '<opf:itemref idref="section0" linear="yes"/><opf:itemref idref="section1" linear="yes"/>', 1)
    entries['Contents/content.hpf'] = hpf.encode('utf-8')
    header = entries['Contents/header.xml'].decode('utf-8')
    entries['Contents/header.xml'] = re.sub(r'secCnt="\d+"', 'secCnt="2"', header, count=1).encode('utf-8')


# ---------------------------------------------------------------- 옛 변주 + 내 그림 (theme.page_bg)
PLAIN_KEYS = ('bg_file', 'bg_file_even', 'bg_file_plain')


def with_page_bg(spec, doc):
    """옛 변주(theme.design 없음)의 theme.page_bg → 명세 page_bg. 그림 파일이 없으면 받은 명세 그대로"""
    theme = doc.get('theme') if isinstance(doc, dict) else None
    bg = theme.get('page_bg') if isinstance(theme, dict) and not theme.get('design') else None
    if not isinstance(bg, dict) or not _png(bg.get('bg_file')):
        return spec
    return {**spec, 'page_bg': {key: bg[key] for key in PLAIN_KEYS if _png(bg.get(key))}}


def _image_fill(header, section, binary):
    """쪽 테두리(BOTH 의 borderFill)를 복사해 바탕만 그림으로 바꾸고 모든 쪽(BOTH·EVEN·ODD)이 그것을 쓰게 한다"""
    m = re.search(r'<hp:pageBorderFill type="BOTH" borderFillIDRef="(\d+)"', section)
    fill = m and re.search(rf'<hh:borderFill id="{m[1]}" .*?</hh:borderFill>', header, re.S)
    if not fill:
        return header, section
    nid = max(map(int, re.findall(r'<hh:borderFill id="(\d+)"', header))) + 1
    brush = ('<hc:fillBrush><hc:imgBrush mode="TOTAL">'
             f'<hc:img binaryItemIDRef="{binary}" bright="0" contrast="0" effect="REAL_PIC" alpha="0"/></hc:imgBrush></hc:fillBrush>')
    item = re.sub(r'<hc:fillBrush>.*?</hc:fillBrush>', '', fill[0].replace(f'id="{m[1]}"', f'id="{nid}"', 1), flags=re.S)
    item = item.replace('</hh:borderFill>', brush + '</hh:borderFill>')
    header = re.sub(r'(<hh:borderFills itemCnt=")(\d+)"', lambda k: k[1] + str(int(k[2]) + 1) + '"', header, count=1)
    header = header.replace('</hh:borderFills>', item + '</hh:borderFills>', 1)
    section = re.sub(r'(<hp:pageBorderFill type="(?:BOTH|EVEN|ODD)" borderFillIDRef=")\d+', rf'\g<1>{nid}', section)
    return header, section


@contextmanager
def plain_renderer(renderer, spec):
    """옛 변주 + 내 그림: 쪽 배경 그림(홀수·짝수·정답지 쪽)을 넣는다. page_bg 가 없으면 아무것도 바꾸지 않는다"""
    bg = spec.get('page_bg')
    if not isinstance(bg, dict) or not _png(bg.get('bg_file')):
        yield
        return
    from make_worksheet_design3 import png_bytes
    images = {}

    def add_image(path, role):
        data, _ = png_bytes(Path(path))
        key = (role, str(Path(path).resolve()))
        if key not in images:
            images[key] = (f'pagebg_{role}_{len(images) + 1}', data)
        return images[key][0]
    original = renderer._write_package

    def write(path, order, entries):
        order, entries = list(order), dict(entries)
        header, section = entries['Contents/header.xml'].decode('utf-8'), entries['Contents/section0.xml'].decode('utf-8')
        try:
            header, section = _image_fill(header, section, add_image(bg['bg_file'], 'page'))
            header, section, plain = extra_fills(header, section, bg, add_image, 'page')
        except (OSError, ValueError):
            images.clear()      # 그림을 못 읽으면 쪽 배경 없이(지금 옛 변주 그대로) 만든다
            return original(path, order, entries)
        entries['Contents/header.xml'], entries['Contents/section0.xml'] = header.encode('utf-8'), section.encode('utf-8')
        answer_section(entries, order, plain)
        manifest = entries['Contents/content.hpf'].decode('utf-8')
        for binary, data in images.values():
            name = f'BinData/{binary}.png'
            entries[name] = data
            order.append(name)
            manifest = manifest.replace('</opf:manifest>',
                f'<opf:item id="{binary}" href="{name}" media-type="image/png" isEmbeded="1"/></opf:manifest>', 1)
        entries['Contents/content.hpf'] = manifest.encode('utf-8')
        return original(path, order, entries)
    try:
        renderer._write_package = write
        yield
    finally:
        renderer._write_package = original

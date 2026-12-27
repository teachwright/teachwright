"""대화 장면(fill_exam_talk)·출제 틀(fill_exam_sheet)·장면(fill_exam_scene)이 함께 쓰는 한글 표와 도형. 표준 라이브러리만 쓴다.

- 글이 든 자리는 표 칸이다. 한글 글상자는 글이 늘어도 커지지 않지만 칸은 커지므로, 교사가 글을 고치면 틀이 함께 늘고 준다.
- 인물·꼬리·이름표·집게 같은 그림 조각은 개체 묶음(group)이다. 한글에서 풀면 조각마다 따로 고칠 수 있다.
  표는 묶음에 들어가지 못한다. 그래서 글이 든 틀은 묶음 밖의 표이고, 표 하나라서 통째로 옮길 수 있다.
- 글은 왼쪽에 맞춘다. 양쪽 정렬은 좁은 칸에서 낱말 사이를 줄마다 다르게 벌린다. 줄 간격은 양식의 문두와 같고, 표지(•, 1., ㄱ. 등)로
  시작하면 둘째 줄부터 표지 뒤에 맞춘다. 선과 글 사이의 위아래 여백은 같게 둔다 (test_fill_exam_align.py가 잰다).
- 단위는 HWPUNIT이다. 글 안의 [[(가)]]는 테두리를 두른 빈칸 상자가 된다.
"""

from __future__ import annotations

import re
import struct
import zlib
from pathlib import Path
from typing import Callable, NamedTuple

from fill_exam_figure import Stroke, _char, _look
from fill_exam_graph import _head, _moved, group_run
from fill_exam_media import FALLBACK_WIDTH, MM, PICTURE_MAX_SHARE, picture_xml, wrapped_lines
from fill_exam_parse import _text_width
from fill_exam_people import packed
from fill_exam_text import glue_marker, marker_width
from fill_hwpx import FillError
from make_hwpx_equation import equation_script, equation_width, split_equations
from make_hwpx_lint import MARKS, wide_words

LINE = "#333333"
LINE_WIDTH = 0.12                           # mm
CORNER = round(1.6 * MM)                    # 둥근 모서리 칸
LEAST_WIDTH = 10000                         # 이보다 좁은 단에는 틀과 말풍선이 들어가지 않는다
CORNER_PX = 96
BLANK_BOX = re.compile(r"\[\[(.+?)\]\]")
MAX_TOLD = 3
LIST_MARKS = ((re.compile(r"[•·]\s"), 840), (re.compile(r"\d{1,2}[.)]\s"), 1300))        # 표지와 10pt 기준 폭
LEAST_HEIGHT = 300                          # 글이 든 칸에 적는 높이
CONTENT = ("<hp:t>", "<hp:tbl", "<hp:container", "<hp:pic", "<hp:equation")
HANGUL = re.compile("[가-힣]")              # 한글은 글자마다 줄이 나뉘어 넘치지 않는다
DECORATED = re.compile(rf"{MARKS.pattern}|_{{3,}}")          # 꾸밈 표시와 빈칸은 바탕 크기의 글자 모양에만 짝이 있다
IN_GROUP = ('id="0" zOrder="0" numberingType="NONE" textWrap="SQUARE" textFlow="BOTH_SIDES" lock="0" dropcapstyle="None" '
            'href="" groupLevel="1"')
REVERSE, SQUARE = ' isReverseHV="0"', ' ratio="{}"'          # 선과 네모에만 적는 속성


def mm(value: float) -> int:
    return round(value * MM)


class Block(NamedTuple):
    """칸에 넣을 문단들과 높이 어림. 한글이 열 때 글에 맞춰 높이를 다시 잡는다."""
    xml: str
    height: int


class Piece(NamedTuple):
    """묶음 속 도형 하나. frame은 (왼쪽, 위, 너비, 높이), make(x, y)가 그 자리의 도형을 쓴다. role은 겹침을 볼 때 쓴다."""
    frame: tuple[int, int, int, int]
    make: Callable[[int, int], str]
    role: str = ""


class Part(NamedTuple):
    """둥근 상자의 한 칸. pad는 글 아래, top은 글 위의 여백이다."""
    block: Block
    face: str = "#FFFFFF"
    valign: str = "CENTER"
    pad: int = 0
    top: int = 0


# ---------------------------------------------------------------- 글

def unboxed(text: str) -> str:
    """[[(가)]] → (가). 단서와 검산을 보는 도구가 읽을 글."""
    return BLANK_BOX.sub(r"\1", text)


def spaced(text: str) -> str:
    """너비를 어림할 글. 빈칸 상자는 양옆에 전각 빈칸이 붙는다."""
    return BLANK_BOX.sub("\u3000\\1\u3000", text)


def flat(text: str, em: int) -> str:
    """너비를 어림할 글. 꾸밈 표시는 빼고 수식은 너비가 비슷한 글자로 바꾼다."""
    pieces = split_equations(MARKS.sub("", spaced(text)))
    return "".join("가" * max(1, round(equation_width(equation_script(piece), em) / em)) if is_equation else piece
                   for piece, is_equation in pieces)


def kept(text: str) -> str:
    """표지 뒤의 빈칸을 묶음 빈칸으로. 둘째 줄과 어긋나지 않는다."""
    return re.sub(r"^([•·]|\d{1,2}[.)])\s", "\\1\u00a0", glue_marker(text), count=1)


def hanging(text: str) -> int:
    """둘째 줄부터 들여쓸 표지의 폭 (10pt 기준). 표지로 시작하지 않으면 0."""
    return next((width for mark, width in LIST_MARKS if mark.match(text)), None) or marker_width(text) or 0


def widest_equation(text: str, em: int) -> int:
    pieces = split_equations(MARKS.sub("", text))
    return max((round(equation_width(equation_script(piece), em)) for piece, is_equation in pieces if is_equation), default=0)


# ---------------------------------------------------------------- 그려 넣는 작은 그림

def gray_png(rows: list[bytes]) -> bytes:
    """회색 한 채널 PNG."""
    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    head = struct.pack(">IIBBBBB", len(rows[0]), len(rows), 8, 0, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", head) + chunk(b"IDAT", zlib.compress(b"".join(b"\0" + row for row in rows), 9)) + chunk(b"IEND", b"")


def _shade(color: str) -> int:
    return int(color[1:3], 16)


def corner_png(number: int, face: str, back: str, line: str, thick: float) -> bytes:
    """둥근 모서리 (0 왼위, 1 오른위, 2 왼아래, 3 오른아래). thick은 모서리 칸 너비에 대한 선 굵기."""
    size, border = CORNER_PX, max(1.0, thick * CORNER_PX)
    inside, outside, edge = _shade(face), _shade(back), _shade(line)

    def value(x: int, y: int) -> int:
        away = ((size - x - 0.5) ** 2 + (size - y - 0.5) ** 2) ** 0.5
        paper, core = (min(1.0, max(0.0, radius - away + 0.5)) for radius in (size, size - border))
        return round(outside + (edge - outside) * paper + (inside - edge) * core)
    rows = [bytes(value(x, y) for x in range(size)) for y in range(size)]
    rows = [row[::-1] for row in rows] if number % 2 else rows
    return gray_png(rows[::-1] if number > 1 else rows)


# ---------------------------------------------------------------- 표와 도형

class Kit:
    """문항 하나의 틀이나 장면을 쓴다. 칸·글자·문단 모양은 media에 모아 파일 안에서 한 번씩만 더한다."""

    def __init__(self, media, stem, where: str, notes: list[str] | None = None) -> None:
        self.media, self.writer, self.where, self.stem = media, media.writer, where, stem
        self.notes = [] if notes is None else notes
        self.template, self.char = media._base(stem)
        self.em = media._em(self.char)
        self.total = media.room or (self.writer.column_width or FALLBACK_WIDTH) - self.em
        if self.total < LEAST_WIDTH:
            raise FillError(f"{where}: 단이 너무 좁아 틀이나 대화 장면을 넣지 못함. 자료 상자(box)에 글로 적어 주세요")
        self.leading = media._spacing(self.template)        # 글줄 간격(%). 양식의 문두와 같다

    # 모양
    def _once(self, key: tuple, make: Callable[[], str]) -> str:
        if key not in self.media.talk_shapes:
            self.media.talk_shapes[key] = make()
        return self.media.talk_shapes[key]

    def _fill(self, sides: str = "", face: str = "#FFFFFF", image: str = "", line: str = LINE, width: float = LINE_WIDTH) -> str:
        """sides(LRTB)에 선을 그은 칸 모양 번호. image는 칸을 채울 묶음 안 그림."""
        def make() -> str:
            item = self.media._picture(packed(image), self.where)[0].item_id if image else ""
            return self.media.add_fill(lambda header: border(header, sides, face, item, line, width))
        return self._once(("fill", sides, face, image, line, width), make)

    def _bend(self, number: int, face: str, back: str, line: str, thick: float, side: int) -> str:
        """둥근 모서리 칸 모양. 그림은 그 자리에서 만들어 넣는다."""
        def make() -> str:
            name = f"corner_{number}_{face[1:]}_{back[1:]}_{line[1:]}_{thick}_{side}.png"
            item = self.media.keep_picture(Path(name), corner_png(number, face, back, line, thick * MM / side), self.where).item_id
            return self.media.add_fill(lambda header: border(header, "", "", item))
        return self._once(("bend", number, face, back, line, thick, side), make)

    def _size(self, size: int, bold: bool = False, boxed: bool = False) -> str:
        if (size, bold, boxed) == (self.em, False, False):
            return self.char
        rule = self._fill("LRTB", "", line="#000000") if boxed else ""

        def make(header: str) -> tuple[str, str]:
            number, header = _char(self.char, size, bold)(header)
            if rule:
                header = re.sub(rf'(<hh:charPr id="{number}"[^>]*?\bborderFillIDRef=")\d+', rf"\g<1>{rule}", header, count=1)
            return number, header
        return self._once(("char", self.char, size, bold, boxed), lambda: self.media.add_fill(make))

    def _para(self, runs: str, align: str = "CENTER", spacing: int = 100, indent: int = 0) -> str:
        base = self.media._aligned(self.template, align)

        def make() -> str:
            new = str(next(self.writer.next_shape))
            shape = re.sub(r'(<hh:paraPr\b[^>]*?\bid=")\d+', rf"\g<1>{new}", self.writer.para_shapes[base], count=1)
            shape = re.sub(r'(<hh:lineSpacing type=")\w+(" value=")\d+', rf"\g<1>PERCENT\g<2>{spacing}", shape)
            shape = re.sub(r'(<hc:intent value=")-?\d+', rf"\g<1>{indent}", shape) if indent else shape
            self.writer.new_shapes.append(shape)
            self.writer.para_shapes[new] = shape
            return new
        number = self._once(("para", base, spacing, indent), make)
        opening = re.sub(r'(\bparaPrIDRef=")\d+(")', rf"\g<1>{number}\g<2>", self.writer._open(self.template), count=1)
        return f"{opening}{runs}</hp:p>"

    def _tiny(self) -> str:
        return self._para(self.writer.runs("", self._size(100)))

    def _runs(self, text: str, size: int | None = None, bold: bool = False) -> str:
        """글 조각. [[(가)]]는 테두리를 두른 글자로 쓴다."""
        size, made = size or self.em, []
        if any(len(MARKS.findall(piece)) % 2 or piece.count("{{") != piece.count("}}") for piece in BLANK_BOX.split(text)[::2]) and BLANK_BOX.search(text):
            raise FillError(f"{self.where}: [[ ]] 빈칸 상자를 굵게·밑줄·수식 표시 안에 넣지 못함. 표시 밖으로 빼 주세요: {text[:30]}")
        for at, piece in enumerate(BLANK_BOX.split(text)):
            if at % 2:
                made.append(self.writer.runs(f"\u3000{piece}\u3000", self._size(size, bold, True)))
            elif piece:
                # 바탕 크기의 굵은 글은 양식에 있는 굵은 모양을 먼저 쓴다. 그래야 글 안의 꾸밈 표시도 짝을 찾는다
                char = (self.writer.shapes.variant(self.char, True, False) or self._size(size, True)) if bold and size == self.em else self._size(size, bold)
                made.append(self.writer.runs(piece, char))
        return "".join(made) or self.writer.runs("", self._size(size, bold))

    def lines(self, texts: str | list[str], width: int, size: float = 1.0, align: str = "LEFT", bold: bool = False,
              spacing: int = 0, indent: bool = False) -> Block:
        """글 문단들과 높이 어림. spacing을 안 적으면 양식 문두의 줄 간격이다. 칸보다 넓어 끊기지 않는 낱말과 수식은 알린다."""
        texts = [str(text) for text in (texts if isinstance(texts, list) else [texts])]
        if any(DECORATED.search(text) for text in texts):
            size, bold = 1.0, False
        em, made, rows, spacing = round(self.em * size), [], 0, spacing or self.leading
        for text in texts:
            self._told_wide(text, width, em)
            hang = round(hanging(text) * em / 1000) if align == "LEFT" else 0
            shift = -hang if hang else em if indent else 0
            rows += wrapped_lines(("\u3000" if shift > 0 else "") + spaced(text), width - hang, em)
            made.append(self._para(self._runs(kept(text) if hang else text, em, bold), align, spacing, shift))
        return Block("".join(made), rows * em * spacing // 100)

    def _told_wide(self, text: str, width: int, em: int) -> None:
        wide = [word for word in wide_words(unboxed(text), width, em) if not HANGUL.search(word)]
        if widest_equation(text, em) > width:
            wide.append("수식")
        if wide:
            self.note(f"칸보다 넓어 글이 넘치거나 낱말 중간에서 끊깁니다: {', '.join(wide[:MAX_TOLD])}. 글을 줄이거나 넓은 틀로 바꿔 주세요")

    def note(self, text: str) -> None:
        line = f"{self.where}: {text}"
        if line not in self.notes:
            self.notes.append(line)

    # 표
    def _table(self, rows: list[list[str]], cols: int, width: int, height: int) -> str:
        body = "".join(f"<hp:tr>{''.join(row)}</hp:tr>" for row in rows)
        table = (f'<hp:tbl id="{next(self.writer.ids)}" zOrder="{next(self.writer.orders)}" numberingType="TABLE" textWrap="TOP_AND_BOTTOM" '
                 'textFlow="BOTH_SIDES" lock="0" dropcapstyle="None" pageBreak="NONE" repeatHeader="0" '
                 f'rowCnt="{len(rows)}" colCnt="{cols}" cellSpacing="0" borderFillIDRef="{self._fill("", "")}" noAdjust="0">'
                 f'<hp:sz width="{width}" widthRelTo="ABSOLUTE" height="{height}" heightRelTo="ABSOLUTE" protect="0"/>'
                 '<hp:pos treatAsChar="1" affectLSpacing="0" flowWithText="1" allowOverlap="0" holdAnchorAndSO="0" vertRelTo="PARA" '
                 'horzRelTo="PARA" vertAlign="TOP" horzAlign="LEFT" vertOffset="0" horzOffset="0"/>'
                 '<hp:outMargin left="0" right="0" top="0" bottom="0"/><hp:inMargin left="0" right="0" top="0" bottom="0"/>'
                 f"{body}</hp:tbl>")
        return f'<hp:run charPrIDRef="{self._size(100)}">{table}<hp:t/></hp:run>'

    def stacked(self, rows: list[list[str]], cols: int, width: int, height: int, align: str = "CENTER", grow: bool = True) -> Block:
        """표 하나. grow면 글이 든 줄의 높이를 낮게 적어 한글이 글만큼 키우게 한다. 어림이 커도 빈자리가 남지 않는다."""
        rows = [[lowered(one) for one in row] if any(map(_holds, row)) else row for row in rows] if grow else rows
        return Block(self._para(self._table(rows, cols, width, height), align), height)

    def plain(self, col: int, row: int, width: int, height: int, fill: str = "", span: tuple[int, int] = (1, 1)) -> str:
        """글이 없는 칸."""
        return cell(col, row, width, height, self._tiny(), fill or self._fill("", ""), span=span)

    def rounded(self, boxes: list[tuple[int, list[Part]]], gap: int = 0, radius: int = CORNER, line: str = LINE, thick: float = LINE_WIDTH,
                back: str = "#FFFFFF", align: str = "CENTER") -> Block:
        """모서리가 둥근 상자들. 한 표라서 글이 늘어도 상자들의 높이가 나란하다. boxes는 (너비, 위에서부터의 칸들)이고 칸 수가 같아야 한다."""
        count = len(boxes[0][1])
        heights = [radius, *(max(parts[at].block.height + parts[at].pad + parts[at].top for _, parts in boxes) for at in range(count)), radius]
        rows: list[list[str]] = [[] for _ in heights]
        col = 0
        for place, (width, parts) in enumerate(boxes):
            if place:
                for number, cells in enumerate(rows):
                    cells.append(self.plain(col, number, gap, heights[number]))
                col += 1
            inner = width - 2 * radius
            for number, face, side, first in ((0, parts[0].face, "T", 0), (count + 1, parts[-1].face, "B", 2)):
                rows[number] += [self.plain(col, number, radius, radius, self._bend(first, face, back, line, thick, radius)),
                                 self.plain(col + 1, number, inner, radius, self._fill(side, face, line=line, width=thick)),
                                 self.plain(col + 2, number, radius, radius, self._bend(first + 1, face, back, line, thick, radius))]
            for number, part in enumerate(parts, 1):
                left, middle, right = (self._fill(side, part.face, line=line, width=thick) for side in ("L", "", "R"))
                rows[number] += [self.plain(col, number, radius, heights[number], left),
                                 cell(col + 1, number, inner, heights[number], part.block.xml, middle, part.valign, pad=(0, 0, part.top, part.pad)),
                                 self.plain(col + 2, number, radius, heights[number], right)]
            col += 3
        return self.stacked(rows, col, sum(width for width, _ in boxes) + gap * (len(boxes) - 1), sum(heights), align)

    # 묶음 속 도형
    def _inside(self, own: str = "") -> str:
        return f'{IN_GROUP} instid="{next(self.writer.ids)}"{own}'

    def rect(self, frame: tuple[int, int, int, int], line: str = LINE, width: float = LINE_WIDTH, face: str = "", text: str = "",
             ratio: int = 0, role: str = "") -> Piece:
        """네모. ratio(0~50)는 모서리가 둥근 정도, text는 네모 안에 놓을 문단들."""
        wide, tall = frame[2:]
        spots = ((0, 0), (wide, 0), (wide, tall), (0, tall))

        def make(x: int, y: int) -> str:
            corners = "".join(f'<hc:pt{number} x="{a}" y="{b}"/>' for number, (a, b) in enumerate(spots))
            words = (f'<hp:drawText lastWidth="{wide}" name="" editable="0"><hp:subList id="" textDirection="HORIZONTAL" lineWrap="BREAK" '
                     'vertAlign="CENTER" linkListIDRef="0" linkListNextIDRef="0" textWidth="0" textHeight="0" hasTextRef="0" hasNumRef="0">'
                     f'{text}</hp:subList><hp:textMargin left="0" right="0" top="0" bottom="0"/></hp:drawText>') if text else ""
            return (f'{_head("rect", self._inside(SQUARE.format(ratio)), (x, y, wide, tall))}'
                    f'{_look(Stroke(line=line, fill=face, width=width * MM), 1)}{words}{corners}</hp:rect>')
        return Piece(frame, make, role)

    def polygon(self, spots: list[tuple[int, int]], face: str, line: str = "", width: float = LINE_WIDTH, role: str = "") -> Piece:
        left, top = min(x for x, _ in spots), min(y for _, y in spots)
        frame = (left, top, max(x for x, _ in spots) - left, max(y for _, y in spots) - top)

        def make(x: int, y: int) -> str:
            dots = "".join(f'<hc:pt x="{a - left}" y="{b - top}"/>' for a, b in (*spots, spots[0]))
            return (f'{_head("polygon", self._inside(), (x, y, *frame[2:]))}{_look(Stroke(line=line, fill=face, width=width * MM), 1)}'
                    f"{dots}</hp:polygon>")
        return Piece(frame, make, role)

    def stroke(self, start: tuple[int, int], end: tuple[int, int], width: float = LINE_WIDTH, line: str = LINE) -> Piece:
        left, top = min(start[0], end[0]), min(start[1], end[1])
        wide, tall = max(1, abs(start[0] - end[0])), max(1, abs(start[1] - end[1]))

        def make(x: int, y: int) -> str:
            return (f'{_head("line", self._inside(REVERSE), (x, y, wide, tall))}'
                    f"{_look(Stroke(line=line, fill='', width=width * MM), 1)}"
                    f'<hc:startPt x="{start[0] - left}" y="{start[1] - top}"/><hc:endPt x="{end[0] - left}" y="{end[1] - top}"/></hp:line>')
        return Piece((left, top, wide, tall), make)

    def picture(self, path: Path, frame: tuple[int, int, int, int], role: str = "") -> Piece:
        """묶음 속 그림. 묶음 속 도형은 자리 행렬 뒤에 크기·회전 행렬을 두 벌 적는다(_head와 같은 까닭)."""
        wide, tall = frame[2:]
        item = self.media._picture(path, self.where)[0].item_id

        def make(x: int, y: int) -> str:
            xml = picture_xml(next(self.writer.ids), 0, item, wide, tall).replace('groupLevel="0"', 'groupLevel="1"', 1)
            xml = xml.replace('<hp:offset x="0" y="0"/>', f'<hp:offset x="{x}" y="{y}"/>', 1)
            turns = (_moved("scaMatrix") + _moved("rotMatrix")) * 2
            xml = re.sub(r"<hp:renderingInfo>.*?</hp:renderingInfo>",
                         f'<hp:renderingInfo>{_moved("transMatrix", x, y)}{turns}</hp:renderingInfo>', xml, count=1, flags=re.S)
            return re.sub(r"<hp:sz .*?<hp:outMargin [^>]*/>", "", xml, count=1, flags=re.S)
        return Piece(frame, make, role)

    def group(self, pieces: list[Piece], height: int) -> Block:
        """조각들을 개체 묶음 하나로. 조각의 자리는 이 문단의 왼쪽 위에서 잰다. height만큼 자리를 잡아 둔다."""
        return Block(self._para(group_run(self.writer, self._size(100), *bound(pieces), "LEFT", height)), height)

    # 살펴보기
    def check_height(self, height: int, what: str) -> None:
        """단보다 길면 나뉘지 않는 표라서 아래가 잘린다."""
        column = round(self.media.max_height / PICTURE_MAX_SHARE)
        if height > column:
            raise FillError(f"{self.where}: {what}이 한 단보다 길어 아래가 잘림. 글을 줄이거나 문항을 나눠 주세요")
        if height > self.media.max_height:
            self.note(f"{what}이 단 높이의 {round(100 * height / column)}%를 차지합니다. 글을 줄일 수 있는지 봐 주세요")

    def check_overlaps(self, pieces: list[Piece], width: int) -> None:
        """인물·이름표·꼬리 끝이 서로 가리거나 단 밖으로 나가면 알린다."""
        found = clashes(pieces, width)
        if found:
            self.note(f"그림이 겹칩니다: {', '.join(found[:MAX_TOLD])}. 사람 수를 줄이거나 다른 그림을 골라 주세요")


def _crossed(a: tuple[int, int, int, int], b: tuple[int, int, int, int], slack: int) -> bool:
    return (min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0]) > slack
            and min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1]) > slack)


def clashes(pieces: list[Piece], width: int) -> list[str]:
    """role이 있는 조각끼리 겹친 곳. 꼬리 끝은 "꼬리 갑"처럼 적고, 제가 가리키는 사람과는 견주지 않는다."""
    named, slack = [one for one in pieces if one.role], mm(0.5)
    found = [f"{a.role}와 {b.role}" for at, a in enumerate(named) for b in named[at + 1:]
             if _crossed(a.frame, b.frame, slack) and a.role.split(" ", 1)[-1] != b.role.split(" ", 1)[-1]]
    return found + [f"{one.role}이(가) 단 밖" for one in named if one.frame[0] < -slack or one.frame[0] + one.frame[2] > width + slack]


def bound(pieces: list[Piece]) -> tuple[tuple[int, int], str, tuple[int, int]]:
    """묶음의 (크기, 속 도형, 칸에서의 자리). 한글은 묶음 크기를 속 도형에 맞추므로 조각들의 바깥 네모를 쓴다."""
    left, top = min(one.frame[0] for one in pieces), min(one.frame[1] for one in pieces)
    right, low = max(one.frame[0] + one.frame[2] for one in pieces), max(one.frame[1] + one.frame[3] for one in pieces)
    return (right - left, low - top), "".join(one.make(one.frame[0] - left, one.frame[1] - top) for one in pieces), (left, top)


def _holds(one: str) -> bool:
    """글이나 그림이 들어 한글이 높이를 정할 칸인가. 여러 줄에 걸친 칸은 줄 높이를 정하지 않는다."""
    return any(mark in one for mark in CONTENT) and ' rowSpan="1"/>' in one[one.rfind("<hp:cellSpan"):]


def lowered(one: str) -> str:
    """칸의 높이를 낮게 적는다. 한글이 글만큼 키운다."""
    before, mark, after = one.rpartition("<hp:cellSz ")
    return f"{before}{mark}" + re.sub(r'height="\d+"', f'height="{LEAST_HEIGHT}"', after, count=1)


def cell(col: int, row: int, width: int, height: int, body: str, fill: str, valign: str = "CENTER",
         span: tuple[int, int] = (1, 1), pad: tuple[int, int, int, int] = (0, 0, 0, 0)) -> str:
    left, right, top, bottom = pad
    return (f'<hp:tc name="" header="0" hasMargin="1" protect="0" editable="0" dirty="0" borderFillIDRef="{fill}">'
            f'<hp:subList id="" textDirection="HORIZONTAL" lineWrap="BREAK" vertAlign="{valign}" linkListIDRef="0" '
            f'linkListNextIDRef="0" textWidth="0" textHeight="0" hasTextRef="0" hasNumRef="0">{body}</hp:subList>'
            f'<hp:cellAddr colAddr="{col}" rowAddr="{row}"/><hp:cellSpan colSpan="{span[0]}" rowSpan="{span[1]}"/>'
            f'<hp:cellSz width="{width}" height="{height}"/>'
            f'<hp:cellMargin left="{left}" right="{right}" top="{top}" bottom="{bottom}"/></hp:tc>')


def border(header: str, sides: str, face: str, item: str, line: str = LINE, width: float = LINE_WIDTH) -> tuple[str, str]:
    """sides에 선을 긋고 face 색이나 그림 item으로 채운 칸 모양을 header에 더한다. (번호, 고친 header)"""
    if "</hh:borderFills>" not in header:
        raise FillError("양식 header.xml에 칸 모양 목록이 없어 틀이나 대화 장면을 만들지 못함")
    number = str(max((int(one) for one in re.findall(r'<hh:borderFill id="(\d+)"', header)), default=0) + 1)
    lines = "".join(f'<hh:{name}Border type="{"SOLID" if name[0].upper() in sides else "NONE"}" width="{width} mm" color="{line}"/>'
                    for name in ("left", "right", "top", "bottom"))
    brush = f'<hc:winBrush faceColor="{face}" hatchColor="#999999" alpha="0"/>' if face else ""
    if item:
        brush = (f'<hc:imgBrush mode="TOTAL"><hc:img binaryItemIDRef="{item}" bright="0" contrast="0" effect="REAL_PIC" alpha="0"/>'
                 "</hc:imgBrush>")
    filled = f"<hc:fillBrush>{brush}</hc:fillBrush>" if brush else ""
    made = (f'<hh:borderFill id="{number}" threeD="0" shadow="0" centerLine="NONE" breakCellSeparateLine="0">'
            '<hh:slash type="NONE" Crooked="0" isCounter="0"/><hh:backSlash type="NONE" Crooked="0" isCounter="0"/>'
            f'{lines}<hh:diagonal type="SOLID" width="0.1 mm" color="#000000"/>{filled}</hh:borderFill>')
    header = header.replace("</hh:borderFills>", f"{made}</hh:borderFills>", 1)
    return number, re.sub(r'(<hh:borderFills\b[^>]*?\bitemCnt=")(\d+)', lambda m: f"{m[1]}{int(m[2]) + 1}", header, count=1)


def text_width(text: str, em: int) -> int:
    """꾸밈 표시와 수식까지 본 글의 너비 (여러 줄이면 가장 긴 줄)."""
    return max(_text_width(line, em) for line in flat(text, em).split("\n"))

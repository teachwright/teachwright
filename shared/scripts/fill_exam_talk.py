"""fill_exam.py의 대화 장면(dialogue). 표준 라이브러리만 쓴다.

말이 짧으면 가로(말풍선을 나란히 두고 그 아래에 인물), 길면 세로(사람마다 왼쪽에 인물, 오른쪽에 말풍선)로 놓는다.
- 말풍선은 모서리를 둥글게 꾸민 표다. 한글 글상자는 글이 늘어도 커지지 않지만 표 칸은 커지므로, 교사가 글을 고치면
  말풍선이 글에 맞춰 늘고 줄고 아래 인물이 함께 밀린다. 가로 배치에서는 말풍선 높이가 늘 나란하다.
- 가로 배치의 꼬리·인물·이름표는 개체 묶음 하나다. 한글에서 개체 풀기를 하면 조각마다 따로 고칠 수 있다.
  표는 묶음에 들어가지 못하므로 말풍선은 묶음 밖에 둔다. 세로 배치에서는 겹치는 것이 없어 묶지 않는다.
단위는 HWPUNIT이고, 꼬리 끝은 묶음 목록에 적힌 머리 자리에 맞춘다.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from pathlib import Path

from fill_exam_figure import Stroke, _char, _look
from fill_exam_graph import _head, _moved, group_run
from fill_exam_media import FALLBACK_WIDTH, MEDIA_TYPES, MM, picture_xml, wrapped_lines
from fill_exam_parse import _text_width
from fill_exam_people import PACK_NAME, cast, figures, is_person, pack_path, packed
from fill_hwpx import FillError
from make_hwpx_equation import equation_script, equation_width, split_equations
from make_hwpx_lint import MARKS

LINE = "#333333"
LINE_WIDTH = 0.12                           # mm
CORNER = round(1.6 * MM)                    # 말풍선의 둥근 모서리 칸
PAD = round(1.7 * MM)                       # 줄 너비를 셀 때의 말풍선 안 여백
HALF = round(1.2 * MM)                      # 꼬리 뿌리 너비의 반
SEAM = round(0.35 * MM)                     # 꼬리 뿌리와 말풍선 아래 선이 만나게 좁히는 너비
CLEAR = round(1.6 * MM)                     # 꼬리 끝과 머리 사이
TAIL_LEAST = round(2 * MM)
GAP = round(1.6 * MM)                       # 말풍선 사이
SPACING = 135                               # 말풍선 글의 줄 간격 (%)
ROW_MAX_LINES = 6                           # 가로 배치 말풍선이 이 줄 수를 넘으면 세로 배치
HEIGHTS = {1: 34, 2: 34, 3: 29, 4: 24}      # 사람 수마다 인물 높이 (mm)
TALL_MORE = 1.3                             # 온몸이 나온 좁은 그림은 이만큼 더 크게
TALL_RATIO = 0.55                           # 가로/세로가 이보다 작으면 온몸 그림
SLOT_SHARE = 0.94                           # 인물이 제 자리 너비에서 쓰는 몫
COLUMN_PERSON = round(23 * MM)              # 세로 배치의 인물 칸
COLUMN_HEIGHT = 22                          # 세로 배치의 인물 높이 (mm)
COLUMN_TAIL = round(3 * MM)
NAME_GAP = 300                              # 세로 배치에서 그림과 이름 사이
LEAST_WIDTH = 10000                         # 이보다 좁은 단에는 말풍선이 들어가지 않는다
CLOSING = frozenset(".,?!)]}%’”』」")
PIECES = re.compile(r"[A-Za-z0-9.,%~()\[\]₀-₉]+|\s|.")
IN_GROUP = ('id="0" zOrder="0" numberingType="NONE" textWrap="SQUARE" textFlow="BOTH_SIDES" lock="0" dropcapstyle="None" '
            'href="" groupLevel="1"')

REVERSE, SQUARE = ' isReverseHV="0"', ' ratio="0"'          # 선과 네모에만 적는 속성


@dataclass(frozen=True)
class Figure:
    """놓을 인물 그림 하나. head는 (가로 가운데, 머리 끝)의 비율이다."""
    path: Path
    ratio: float
    head: tuple[float, float]


# ---------------------------------------------------------------- 줄 고르기

def flat(text: str, em: int) -> str:
    """너비를 어림할 글. 꾸밈 표시는 빼고 수식은 너비가 비슷한 글자로 바꾼다."""
    pieces = split_equations(MARKS.sub("", text))
    return "".join("가" * max(1, round(equation_width(equation_script(piece), em) / em)) if is_equation else piece
                   for piece, is_equation in pieces)


def widest_equation(text: str, em: int) -> int:
    pieces = split_equations(MARKS.sub("", text))
    return max((round(equation_width(equation_script(piece), em)) for piece, is_equation in pieces if is_equation), default=0)


def lines_of(text: str, room: int, em: int) -> list[tuple[str, int]]:
    """한글이 줄을 나누는 법의 어림: 한글은 글자마다, 영문·숫자는 낱말째, 닫는 부호는 줄 앞에 못 온다. (줄, 너비)."""
    joined: list[str] = []
    for one in PIECES.findall(text):
        sticks = joined and ((one[0] in CLOSING and not joined[-1].isspace())
                             or (joined[-1][-1] in "([" and not one.isspace()))
        if sticks:
            joined[-1] += one
        else:
            joined.append(one)
    lines, line = [], ""
    for one in joined:
        if line and _text_width((line + one).rstrip(), em) > room:
            lines.append(line.rstrip())
            line = "" if one.isspace() else one
        else:
            line += one
    return [(line, _text_width(line.rstrip(), em)) for line in [*lines, line] if line.strip()]


def roughness(text: str, room: int, em: int) -> float:
    """읽기 나쁜 정도: 양쪽 정렬로 벌어지는 낱말 사이, 낱말 가운데서 끊긴 줄, 짧은 마지막 줄, 줄 수."""
    lines, score = lines_of(text, room, em), 0.0
    for (line, wide), (after, _) in zip(lines, lines[1:]):
        gap = (room - wide) / em / max(1, line.count(" "))
        whole = re.search(re.escape(line) + r"\s+" + re.escape(after[:2]), text)
        score += gap * gap * 9 + (0 if whole else 0.5)
    short = 3 if len(lines) > 1 and len(lines[-1][0]) < 4 else 0
    return score + short + len(lines) * 0.45


def _fit(text: str, slot: int, em: int) -> tuple[int, float, int]:
    """자리 안에서 줄이 가장 고르게 나뉘는 말풍선 너비. 한 줄에 다 들면 글 너비에 맞춘다. (너비, 거친 정도, 줄 수)."""
    def rough(width: int) -> float:
        # 글자 폭 어림이 조금 틀려도 줄이 무너지지 않는 너비를 고른다
        return max(roughness(text, round((width - 2 * PAD) * share), em) for share in (1, 0.965, 0.945)) + 3 * (slot - width) / slot
    line = round(_text_width(text, em) * 1.1) + 2 * PAD + em
    width = line if line < slot and "\n" not in text else min(range(round(slot * 0.82), slot + 1, 90), key=rough)
    return width, rough(width), len(lines_of(text, round((width - 2 * PAD) * 0.965), em))


def spread(texts: list[str], total: int, em: int) -> list[tuple[int, int]]:
    """가로 배치 말풍선의 (왼쪽, 너비). 글이 길수록 넓게 나누고, 말하는 사람 쪽에 놓는다."""
    count = len(texts)
    free = total - GAP * (count - 1)
    least = round(free / count * 0.72)
    weights = [math.sqrt(max(1, _text_width(text, em))) for text in texts]
    slots = [max(least, round(free * weight / sum(weights))) for weight in weights]
    slots = [slot * free // sum(slots) for slot in slots]
    if count == 2:
        firsts = [round(slots[0] * share / 100) for share in range(80, 126, 5)]
        choices = [slots, *([first, free - first] for first in firsts if min(first, free - first) >= least)]

        def score(choice: list[int]) -> float:
            tried = [_fit(text, slot, em) for text, slot in zip(texts, choice)]
            rows = [lines for *_, lines in tried]
            return sum(rough for _, rough, _ in tried) + 4 * (max(rows) - min(rows)) + 2 * max(rows)
        slots = min(choices, key=score)
    spans, left = [], 0
    for place, (text, slot) in enumerate(zip(texts, slots)):
        width = _fit(text, slot, em)[0]
        middle = round(total * (place + 0.5) / count)
        spans.append((min(max(middle - width // 2, left), left + slot - width), width))
        left += slot + GAP
    return spans


# ---------------------------------------------------------------- 장면

def figure_of(media, value: str, where: str) -> Figure:
    """묶음의 인물 이름이나 교사가 준 그림 파일."""
    if is_person(value):
        one = figures()[value]
        return Figure(packed(value), one["size"][0] / one["size"][1], tuple(one["head"]))
    path = Path(value)
    if path.suffix.lower() not in MEDIA_TYPES:
        raise FillError(f"{where}: figure는 그림 묶음의 인물 이름(fill_exam_people.py가 보여 줌)이나 그림 파일 경로여야 함 (받은 값: {value})")
    path = media.resolve(path)
    width, height = media._picture(path, where)[1]
    return Figure(path, width / max(height, 1), (0.5, 0.0))


class Talk:
    """대화 장면 하나를 쓴다. 칸 모양·글자 모양은 media에 모아 파일 안에서 한 번씩만 더한다."""

    def __init__(self, media, stem, where: str) -> None:
        self.media, self.writer, self.where = media, media.writer, where
        self.template, self.char = media._base(stem)
        self.em = media._em(self.char)
        width = media.room or (self.writer.column_width or FALLBACK_WIDTH) - self.em
        if width < LEAST_WIDTH:
            raise FillError(f"{where}: 단이 너무 좁아 대화 장면을 넣지 못함. 자료 상자(box)에 글로 적어 주세요")
        self.total = width

    # 모양
    def _once(self, key: tuple, make) -> str:
        if key not in self.media.talk_shapes:
            self.media.talk_shapes[key] = make()
        return self.media.talk_shapes[key]

    def _fill(self, sides: str, face: str = "#FFFFFF", image: str = "") -> str:
        """sides(LRTB)에 선을 그은 칸 모양 번호. image는 칸을 채울 묶음 안 그림."""
        def make() -> str:
            item = self.media._picture(packed(image), self.where)[0].item_id if image else ""
            return self.media.add_fill(lambda header: _border(header, sides, face, item))
        return self._once(("fill", sides, face, image), make)

    def _size(self, size: int) -> str:
        return self._once(("char", self.char, size), lambda: self.media.add_fill(_char(self.char, size, False)))

    def _para(self, runs: str, align: str = "CENTER", spacing: int = 100) -> str:
        base = self.media._aligned(self.template, align)

        def make() -> str:
            new = str(next(self.writer.next_shape))
            shape = re.sub(r'(<hh:paraPr\b[^>]*?\bid=")\d+', rf"\g<1>{new}", self.writer.para_shapes[base], count=1)
            shape = re.sub(r'(<hh:lineSpacing type=")\w+(" value=")\d+', rf"\g<1>PERCENT\g<2>{spacing}", shape)
            self.writer.new_shapes.append(shape)
            self.writer.para_shapes[new] = shape
            return new
        number = self._once(("para", base, spacing), make)
        opening = re.sub(r'(\bparaPrIDRef=")\d+(")', rf"\g<1>{number}\g<2>", self.writer._open(self.template), count=1)
        return f"{opening}{runs}</hp:p>"

    def _tiny(self) -> str:
        return self._para(self.writer.runs("", self._size(100)))

    def _words(self, person: dict) -> str:
        return self._para(self.writer.runs(str(person["text"]), self.char), "JUSTIFY", SPACING)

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

    def _corner(self, number: int) -> str:
        return self._fill("", "", f"bubble/corner{number}")

    def _tall(self, text: str, width: int) -> int:
        """말풍선 가운데 칸의 높이 어림. 한글이 열 때 글에 맞춰 다시 잡는다."""
        return wrapped_lines(text, width - 2 * CORNER, self.em) * self.em * SPACING // 100

    # 가로 배치
    def spans(self, people: list[dict]) -> list[tuple[int, int]]:
        return spread([flat(str(one["text"]), self.em) for one in people], self.total, self.em)

    def fits_row(self, people: list[dict], spans: list[tuple[int, int]]) -> bool:
        """말풍선이 ROW_MAX_LINES줄 안이고, 줄이 나뉘지 않는 수식이 말풍선보다 넓지 않은가."""
        texts = [(str(one["text"]), width - 2 * CORNER) for one, (_, width) in zip(people, spans)]
        return all(wrapped_lines(text, room, self.em) <= ROW_MAX_LINES and widest_equation(text, self.em) <= room for text, room in texts)

    def row(self, people: list[dict], spans: list[tuple[int, int]]) -> str:
        high = self._high(people)
        pieces, tips = self._people(people, high)
        tall = max(self._tall(str(one["text"]), width) for one, (_, width) in zip(people, spans))
        rows: list[list[str]] = [[], [], []]
        col = at = 0
        for person, (left, width), tip in zip(people, spans, tips):
            col, at = self._space(rows, col, left - at), left
            inner = width - 2 * CORNER
            root = min(max(tip[0] - left - HALF - CORNER, 100), inner - 2 * HALF - 100)
            self._bubble(rows, col, inner, root, self._words(person))
            pieces += self._tail(left + CORNER + root, tip)
            col, at = col + 5, left + width
        col = self._space(rows, col, self.total - at)
        names, low = self._names(people, high + round(0.8 * MM))
        below = self._para(group_run(self.writer, self._size(100), *_bound([*pieces, *names]), "LEFT", low))
        rows.append([_cell(0, 3, self.total, low, below, self._fill("", ""), "TOP", (col, 1))])
        return self._para(self._table(rows, col, self.total, tall + 2 * CORNER + low))

    def _space(self, rows: list[list[str]], col: int, width: int) -> int:
        """말풍선 사이의 빈 칸. 다음 칸 번호를 돌려준다."""
        if width <= 0:
            return col
        for number, cells in enumerate(rows):
            cells.append(_cell(col, number, width, self.em if number == 1 else CORNER, self._tiny(), self._fill("", "")))
        return col + 1

    def _bubble(self, rows: list[list[str]], col: int, inner: int, root: int, words: str) -> None:
        """둥근 말풍선 다섯 칸. 꼬리가 나오는 자리(root)의 아래 선은 비운다. 가운데 줄은 한 줄 높이로 적어 두면 한글이 글만큼 키운다."""
        tiny, line, mouth = self._tiny(), self.em, 2 * HALF - SEAM
        rows[0] += [_cell(col, 0, CORNER, CORNER, tiny, self._corner(0)),
                    _cell(col + 1, 0, inner, CORNER, tiny, self._fill("T"), span=(3, 1)),
                    _cell(col + 4, 0, CORNER, CORNER, tiny, self._corner(1))]
        rows[1] += [_cell(col, 1, CORNER, line, tiny, self._fill("L")),
                    _cell(col + 1, 1, inner, line, words, self._fill(""), span=(3, 1)),
                    _cell(col + 4, 1, CORNER, line, tiny, self._fill("R"))]
        rows[2] += [_cell(col, 2, CORNER, CORNER, tiny, self._corner(2)),
                    _cell(col + 1, 2, root, CORNER, tiny, self._fill("B")),
                    _cell(col + 2, 2, mouth, CORNER, tiny, self._fill("")),
                    _cell(col + 3, 2, inner - root - mouth, CORNER, tiny, self._fill("B")),
                    _cell(col + 4, 2, CORNER, CORNER, tiny, self._corner(3))]

    def _sizes(self, people: list[dict]) -> list[tuple[Figure, int, int]]:
        """인물마다 (그림, 너비, 높이). 제 자리보다 넓으면 줄인다."""
        slot, made = round(self.total / len(people) * SLOT_SHARE), []
        for person in people:
            figure = figure_of(self.media, str(person["figure"]), self.where)
            height = HEIGHTS[len(people)] * MM * (TALL_MORE if figure.ratio < TALL_RATIO else 1)
            width = min(slot, round(height * figure.ratio))
            made.append((figure, width, round(width / figure.ratio)))
        return made

    def _high(self, people: list[dict]) -> int:
        """말풍선 아래 끝에서 인물 발치까지: 가장 큰 인물 위에 꼬리 자리를 둔다."""
        return max(height for *_, height in self._sizes(people)) + TAIL_LEAST + CLEAR

    def _people(self, people: list[dict], base: int) -> tuple[list[tuple], list[tuple[int, int]]]:
        """(인물 그림 조각들, 꼬리 끝 자리들). 머리가 제 자리 가운데에 오되 그림이 자리를 벗어나지 않게 한다."""
        pieces, tips, slot = [], [], self.total / len(people)
        for place, (figure, width, height) in enumerate(self._sizes(people)):
            low, top = round(place * slot), base - height
            left = min(max(round(low + slot / 2 - figure.head[0] * width), low), round(low + slot) - width)
            pieces.append(self._piece(figure, (left, top, width, height)))
            tips.append((left + round(figure.head[0] * width), max(TAIL_LEAST, top + round(figure.head[1] * height) - CLEAR)))
        return pieces, tips

    def _piece(self, figure: Figure, frame: tuple[int, int, int, int]) -> tuple:
        """묶음 속 그림. 묶음 속 도형은 자리 행렬 뒤에 크기·회전 행렬을 두 벌 적는다(_head와 같은 까닭)."""
        left, top, width, height = frame
        item = self.media._picture(figure.path, self.where)[0].item_id

        def make(x: int, y: int) -> str:
            xml = picture_xml(next(self.writer.ids), 0, item, width, height).replace('groupLevel="0"', 'groupLevel="1"', 1)
            xml = xml.replace('<hp:offset x="0" y="0"/>', f'<hp:offset x="{x}" y="{y}"/>', 1)
            turns = (_moved("scaMatrix") + _moved("rotMatrix")) * 2
            xml = re.sub(r"<hp:renderingInfo>.*?</hp:renderingInfo>",
                         f'<hp:renderingInfo>{_moved("transMatrix", x, y)}{turns}</hp:renderingInfo>', xml, count=1, flags=re.S)
            return re.sub(r"<hp:sz .*?<hp:outMargin [^>]*/>", "", xml, count=1, flags=re.S)
        return frame, make

    def _tail(self, foot: int, tip: tuple[int, int]) -> list[tuple]:
        """흰 세모와 두 선. 세모가 말풍선 밑의 틈을 메우고 선이 아래 끝에서 이어진다."""
        x, y = tip
        spots = ((foot, 0), (x, y), (foot + 2 * HALF, 0))
        left, right = min(one for one, _ in spots), max(one for one, _ in spots)

        def shape(dx: int, dy: int) -> str:
            dots = "".join(f'<hc:pt x="{a - left}" y="{b}"/>' for a, b in (*spots, spots[0]))
            return (f'{_head("polygon", self._inside(), (dx, dy, right - left, y))}{_look(Stroke(line="", fill="#FFFFFF"), 1)}'
                    f"{dots}</hp:polygon>")
        return [((left, 0, right - left, y), shape), *(self._stroke((edge, 0), tip) for edge in (foot, foot + 2 * HALF))]

    def _stroke(self, start: tuple[int, int], end: tuple[int, int]) -> tuple:
        left, top = min(start[0], end[0]), min(start[1], end[1])
        width, height = max(1, abs(start[0] - end[0])), max(1, abs(start[1] - end[1]))

        def make(x: int, y: int) -> str:
            return (f'{_head("line", self._inside(REVERSE), (x, y, width, height))}'
                    f"{_look(Stroke(line=LINE, fill='', width=LINE_WIDTH * MM), 1)}"
                    f'<hc:startPt x="{start[0] - left}" y="{start[1] - top}"/><hc:endPt x="{end[0] - left}" y="{end[1] - top}"/></hp:line>')
        return (left, top, width, height), make

    def _inside(self, own: str = "") -> str:
        return f'{IN_GROUP} instid="{next(self.writer.ids)}"{own}'

    def _names(self, people: list[dict], top: int) -> tuple[list[tuple], int]:
        """인물 아래 이름표. (조각들, 아래 끝). 글이 도형 안에 있어 한글에서 고칠 수 있다."""
        slot, names, made = self.total // len(people), [str(person["who"]).strip() for person in people], []
        longest = [max(_text_width(line, self.em) for line in flat(who, self.em).split("\n")) for who in names]
        widths = [min(slot - 100, max(round(self.em * 3.8), round(wide * 1.15) + self.em)) for wide in longest]
        # 도형 안의 글은 넘쳐도 도형이 커지지 않으므로, 가장 긴 이름의 줄 수에 맞춰 높이를 함께 정한다
        lines = max(wrapped_lines(who, width, self.em) for who, width in zip(names, widths))
        height = round(self.em * (lines + 0.45))
        for place, (who, width) in enumerate(zip(names, widths)):
            frame = (place * slot + (slot - width) // 2, top, width, height)
            made.append((frame, self._plate(who, width, height)))
        return made, top + height + LINE_ROOM

    def _plate(self, who: str, width: int, height: int):
        def make(x: int, y: int) -> str:
            words = self._para(self.writer.runs(who, self.char))
            corners = "".join(f'<hc:pt{number} x="{a}" y="{b}"/>'
                              for number, (a, b) in enumerate(((0, 0), (width, 0), (width, height), (0, height))))
            return (f'{_head("rect", self._inside(SQUARE), (x, y, width, height))}'
                    f'{_look(Stroke(line=LINE, fill="#FFFFFF", width=LINE_WIDTH * MM), 1)}'
                    f'<hp:drawText lastWidth="{width}" name="" editable="0"><hp:subList id="" textDirection="HORIZONTAL" lineWrap="BREAK" '
                    'vertAlign="CENTER" linkListIDRef="0" linkListNextIDRef="0" textWidth="0" textHeight="0" hasTextRef="0" hasNumRef="0">'
                    f'{words}</hp:subList><hp:textMargin left="0" right="0" top="0" bottom="0"/></hp:drawText>{corners}</hp:rect>')
        return make

    # 세로 배치
    def column(self, people: list[dict]) -> str:
        """사람마다 한 줄: 왼쪽에 인물과 이름, 오른쪽에 옆 꼬리가 달린 말풍선."""
        none, right = self._fill("", ""), self.total - COLUMN_PERSON
        rows, height, gap = [], 0, round(0.7 * MM)
        for number, person in enumerate(people):
            figure = figure_of(self.media, str(person["figure"]), self.where)
            width = min(COLUMN_PERSON - 2 * gap, round(COLUMN_HEIGHT * MM * figure.ratio))
            left = (self._para(self.media._picture_run(figure.path, width, self._size(100), self.where))
                    + self._para(self.writer.runs("", self._size(NAME_GAP))) + self._para(self.writer.runs(str(person["who"]), self.char)))
            bubble, tall = self._side_bubble(person, right)
            tall = max(tall, round(width / figure.ratio) + NAME_GAP + self.em) + 2 * gap
            rows.append([_cell(0, number, COLUMN_PERSON, tall, left, none, pad=(gap, gap, gap, gap)),
                         _cell(1, number, right, tall, self._para(bubble), none, pad=(0, 0, gap, gap))])
            height += tall
        return self._para(self._table(rows, 2, self.total, height))

    def _side_bubble(self, person: dict, width: int) -> tuple[str, int]:
        """왼쪽에 꼬리 칸이 붙은 말풍선 표와 그 높이. 꼬리 줄은 높이가 정해져 있고 글이 늘면 그 아래 줄이 는다."""
        tiny, none, mouth = self._tiny(), self._fill("", ""), 2 * HALF
        inner = width - COLUMN_TAIL - 2 * CORNER
        rest = max(100, self._tall(str(person["text"]), width - COLUMN_TAIL) - mouth)
        rows = [[_cell(0, 0, COLUMN_TAIL, CORNER, tiny, none), _cell(1, 0, CORNER, CORNER, tiny, self._corner(0)),
                 _cell(2, 0, inner, CORNER, tiny, self._fill("T")), _cell(3, 0, CORNER, CORNER, tiny, self._corner(1))],
                [_cell(0, 1, COLUMN_TAIL, mouth, tiny, self._fill("", "", "bubble/tail")), _cell(1, 1, CORNER, mouth, tiny, self._fill("")),
                 _cell(2, 1, inner, mouth + 100, self._words(person), self._fill(""), span=(1, 2)),
                 _cell(3, 1, CORNER, mouth + 100, tiny, self._fill("R"), span=(1, 2))],
                [_cell(0, 2, COLUMN_TAIL, 100, tiny, none), _cell(1, 2, CORNER, 100, tiny, self._fill("L"))],
                [_cell(0, 3, COLUMN_TAIL, CORNER, tiny, none), _cell(1, 3, CORNER, CORNER, tiny, self._corner(2)),
                 _cell(2, 3, inner, CORNER, tiny, self._fill("B")), _cell(3, 3, CORNER, CORNER, tiny, self._corner(3))]]
        height = 2 * CORNER + mouth + rest
        return self._table(rows, 4, width, height), height


LINE_ROOM = round(0.3 * MM)                 # 이름표 아래 선이 칸 밖으로 나가지 않게


def _cell(col: int, row: int, width: int, height: int, body: str, fill: str, valign: str = "CENTER",
          span: tuple[int, int] = (1, 1), pad: tuple[int, int, int, int] = (0, 0, 0, 0)) -> str:
    left, right, top, bottom = pad
    return (f'<hp:tc name="" header="0" hasMargin="1" protect="0" editable="0" dirty="0" borderFillIDRef="{fill}">'
            f'<hp:subList id="" textDirection="HORIZONTAL" lineWrap="BREAK" vertAlign="{valign}" linkListIDRef="0" '
            f'linkListNextIDRef="0" textWidth="0" textHeight="0" hasTextRef="0" hasNumRef="0">{body}</hp:subList>'
            f'<hp:cellAddr colAddr="{col}" rowAddr="{row}"/><hp:cellSpan colSpan="{span[0]}" rowSpan="{span[1]}"/>'
            f'<hp:cellSz width="{width}" height="{height}"/>'
            f'<hp:cellMargin left="{left}" right="{right}" top="{top}" bottom="{bottom}"/></hp:tc>')


def _border(header: str, sides: str, face: str, item: str) -> tuple[str, str]:
    """sides에 선을 긋고 face 색이나 그림 item으로 채운 칸 모양을 header에 더한다. (번호, 고친 header)"""
    if "</hh:borderFills>" not in header:
        raise FillError("양식 header.xml에 칸 모양 목록이 없어 대화 장면을 만들지 못함")
    number = str(max((int(one) for one in re.findall(r'<hh:borderFill id="(\d+)"', header)), default=0) + 1)
    lines = "".join(f'<hh:{name}Border type="{"SOLID" if name[0].upper() in sides else "NONE"}" width="{LINE_WIDTH} mm" color="{LINE}"/>'
                    for name in ("left", "right", "top", "bottom"))
    brush = f'<hc:winBrush faceColor="{face}" hatchColor="#999999" alpha="0"/>' if face else ""
    if item:
        brush = (f'<hc:imgBrush mode="TOTAL"><hc:img binaryItemIDRef="{item}" bright="0" contrast="0" effect="REAL_PIC" alpha="0"/>'
                 "</hc:imgBrush>")
    made = (f'<hh:borderFill id="{number}" threeD="0" shadow="0" centerLine="NONE" breakCellSeparateLine="0">'
            '<hh:slash type="NONE" Crooked="0" isCounter="0"/><hh:backSlash type="NONE" Crooked="0" isCounter="0"/>'
            f'{lines}<hh:diagonal type="SOLID" width="0.1 mm" color="#000000"/>'
            f'{f"<hc:fillBrush>{brush}</hc:fillBrush>" if brush else ""}</hh:borderFill>')
    header = header.replace("</hh:borderFills>", f"{made}</hh:borderFills>", 1)
    return number, re.sub(r'(<hh:borderFills\b[^>]*?\bitemCnt=")(\d+)', lambda m: f"{m[1]}{int(m[2]) + 1}", header, count=1)


def _bound(pieces: list[tuple]) -> tuple[tuple[int, int], str, tuple[int, int]]:
    """묶음의 (크기, 속 도형, 칸에서의 자리). 한글은 묶음 크기를 속 도형에 맞추므로 조각들의 바깥 네모를 쓴다."""
    left, top = min(frame[0] for frame, _ in pieces), min(frame[1] for frame, _ in pieces)
    right, low = max(frame[0] + frame[2] for frame, _ in pieces), max(frame[1] + frame[3] for frame, _ in pieces)
    return (right - left, low - top), "".join(make(frame[0] - left, frame[1] - top) for frame, make in pieces), (left, top)


def dialogue_part(media, people: list[dict], stem, where: str, layout: str | None = None) -> str:
    """대화 장면 문단. layout을 안 적으면 가로 배치의 말풍선이 ROW_MAX_LINES줄을 넘을 때 세로로 놓는다."""
    if pack_path() is None:
        raise FillError(f"{where}: 이 스킬에는 대화 장면에 쓰는 그림 묶음 {PACK_NAME}이 없음. 자료 상자(box)에 글로 적어 주세요")
    talk, people = Talk(media, stem, where), cast(people)
    # 가로 배치에 들 수 없게 긴 글은 너비를 고르지 않고 바로 세로로 놓는다
    whole = max(_text_width(flat(str(one["text"]), talk.em), talk.em) for one in people)
    if layout == "column" or (layout is None and whole > ROW_MAX_LINES * talk.total):
        return talk.column(people)
    spans = talk.spans(people)
    return talk.row(people, spans) if layout == "row" or talk.fits_row(people, spans) else talk.column(people)

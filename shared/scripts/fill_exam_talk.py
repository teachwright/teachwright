"""fill_exam.py의 대화 장면(dialogue). 표준 라이브러리만 쓴다.

말이 짧으면 가로(말풍선을 나란히 두고 그 아래에 인물), 길면 세로(사람마다 왼쪽에 인물, 오른쪽에 말풍선)로 놓는다.
- 말풍선은 모서리를 둥글게 꾸민 표다. 한글 글상자는 글이 늘어도 커지지 않지만 표 칸은 커지므로, 교사가 글을 고치면
  말풍선이 글에 맞춰 늘고 줄고 아래 인물이 함께 밀린다. 가로 배치에서는 말풍선 높이가 늘 나란하다.
- 가로 배치의 꼬리·인물·이름표·배경은 개체 묶음 하나다. 한글에서 개체 풀기를 하면 조각마다 따로 고칠 수 있다.
  표는 묶음에 들어가지 못하므로 말풍선은 묶음 밖에 둔다. 세로 배치에서는 겹치는 것이 없어 묶지 않는다.
- 가로 배치 위에 틀(칠판 등)이나 스크린을 얹은 것이 토의 장면이다 (Stage, fill_exam_scene.py).
꼬리 끝은 묶음 목록에 적힌 머리 자리에 맞춘다.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from math import hypot
from pathlib import Path

from fill_exam_kit import CORNER, LINE, Block, Kit, Piece, cell, flat, lowered, mm, text_width, widest_equation
from fill_exam_media import MEDIA_TYPES, MM, wrapped_lines
from fill_exam_parse import _text_width
from fill_exam_people import PACK_NAME, cast, figures, is_person, pack_path, packed
from fill_exam_repeat import talk_layout
from fill_hwpx import FillError

PAD = mm(1.7)                               # 줄 너비를 셀 때의 말풍선 안 여백
HALF = mm(1.2)                              # 꼬리 뿌리 너비의 반
SEAM = mm(0.35)                             # 꼬리 뿌리와 말풍선 아래 선이 만나게 좁히는 너비
CLEAR = mm(1.6)                             # 꼬리 끝과 머리 사이
TAIL_MOST = mm(5)                           # 꼬리 길이의 끝. 머리가 멀면 그쪽을 가리키기만 한다
TAIL_LEAST = mm(2)
GAP = mm(1.6)                               # 말풍선 사이
ROW_MAX_LINES = 6                           # 가로 배치 말풍선이 이 줄 수를 넘으면 세로 배치
HEIGHTS = {1: 34, 2: 34, 3: 29, 4: 24}      # 사람 수마다 인물 높이 (mm)
TALL_MORE = 1.3                             # 온몸이 나온 좁은 그림은 이만큼 더 크게
TALL_RATIO = 0.55                           # 가로/세로가 이보다 작으면 온몸 그림
SLOT_SHARE = 0.94                           # 인물이 제 자리 너비에서 쓰는 몫
SMALL = mm(14)                              # 인물이 이보다 작으면 얼굴을 알아보기 어렵다
COLUMN_PERSON = mm(23)                      # 세로 배치의 인물 칸
COLUMN_HEIGHT = 22                          # 세로 배치의 인물 높이 (mm)
COLUMN_TAIL = mm(3)
NAME_GAP = 300                              # 세로 배치에서 그림과 이름 사이
NAME_LINES = 2                              # 이름표가 이 줄 수를 넘으면 알린다
LINE_ROOM = mm(0.3)                         # 이름표 아래 선이 칸 밖으로 나가지 않게
BAR = mm(1)                                 # 스크린 테두리
SCREEN = "#3C3C3C"
SCREEN_SHARE = 0.45                         # 스크린이 인물 높이의 이만큼까지 내려온다
DESK_BACK, DESK_FRONT, DESK_EDGE = mm(3), mm(2.6), mm(1.6)         # 앉은 사람 앞 탁자: 손 뒤쪽, 손 앞쪽, 앞판
BACKS = {"village": 7, "classroom": 3}      # 배경 그림 → 바닥에서 띄우는 높이 (mm)
CLOSING = frozenset(".,?!)]}%’”』」")
PIECES = re.compile(r"\u3000[^\u3000]+\u3000|[A-Za-z0-9.,%~()\[\]₀-₉]+|\s|.")


@dataclass(frozen=True)
class Figure:
    """놓을 인물 그림 하나. head는 (가로 가운데, 머리 끝)의 비율이다."""
    path: Path
    ratio: float
    head: tuple[float, float]


@dataclass(frozen=True)
class Stage:
    """가로 배치에 더하는 것. title은 말풍선 뒤에 세우는 스크린의 제목, above는 말풍선 위에 놓을 틀, back은 배경 그림,
    together는 여럿이 한 그림에 앉은 장면(discuss_a 등), names는 이름표를 보일지다."""
    title: str = ""
    above: Block | None = None
    back: str = ""
    together: str = ""
    names: bool = True


# ---------------------------------------------------------------- 줄 고르기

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


def scene_picture(name: str) -> tuple[Path, float]:
    """배경이나 여럿이 앉은 그림의 (경로, 가로/세로)."""
    wide, tall = figures()[name]["size"]
    return packed(name), wide / tall


class Talk(Kit):
    """대화 장면 하나를 쓴다."""

    def _words(self, person: dict) -> str:
        return self._para(self._runs(str(person["text"])), "LEFT", self.leading)

    def _corner(self, number: int) -> str:
        return self._fill("", "", f"bubble/corner{number}")

    def _tall(self, text: str, width: int) -> int:
        """말풍선 가운데 칸의 높이 어림. 한글이 열 때 글에 맞춰 다시 잡는다."""
        self._told_wide(text, width - 2 * CORNER, self.em)
        return wrapped_lines(flat(text, self.em), width - 2 * CORNER, self.em) * self.em * self.leading // 100

    # 가로 배치
    def spans(self, people: list[dict], total: int | None = None) -> list[tuple[int, int]]:
        return spread([flat(str(one["text"]), self.em) for one in people], total or self.total, self.em)

    def fits_row(self, people: list[dict], spans: list[tuple[int, int]]) -> bool:
        """말풍선이 ROW_MAX_LINES줄 안이고, 줄이 나뉘지 않는 수식이 말풍선보다 넓지 않은가."""
        texts = [(str(one["text"]), width - 2 * CORNER) for one, (_, width) in zip(people, spans)]
        return all(wrapped_lines(flat(text, self.em), room, self.em) <= ROW_MAX_LINES and widest_equation(text, self.em) <= room
                   for text, room in texts)

    @staticmethod
    def _inset(stage: Stage) -> int:
        """스크린 테두리와 그 안쪽 여백."""
        return BAR + mm(1) if stage.title else 0

    def inside(self, stage: Stage) -> int:
        """말풍선을 놓을 수 있는 너비."""
        return self.total - 2 * self._inset(stage)

    def row(self, people: list[dict], spans: list[tuple[int, int]], stage: Stage = Stage()) -> Block:
        """위에서부터 틀이나 스크린 제목, 말풍선, 인물 묶음. spans는 스크린 안쪽에서 잰 말풍선 자리다."""
        side, inset = BAR if stage.title else 0, self._inset(stage)
        spans = [(left + inset, width) for left, width in spans]
        figures_, tips, high = self._people(people, stage)
        tall = max(self._tall(str(one["text"]), width) for one, (_, width) in zip(people, spans))
        rows: list[list[str]] = [[], [], []]
        col = at = 0
        if side:
            col, at = self._bars(rows, 0), side
        tails: list[Piece] = []
        for person, (left, width), tip in zip(people, spans, tips):
            col, at = self._space(rows, col, left - at), left
            inner = width - 2 * CORNER
            root = min(max(tip[0] - left - HALF - CORNER, 100), inner - 2 * HALF - 100)
            self._bubble(rows, col, inner, root, self._words(person))
            tails += self._tail(left + CORNER + root, tip, str(person["who"]))
            col, at = col + 5, left + width
        col = self._space(rows, col, self.total - side - at)
        if side:
            col = self._bars(rows, col)
        names, low = self._names(people, [x for x, _ in tips] if stage.together else [], high + mm(0.8)) if stage.names else ([], high)
        pieces = [*self._behind(stage, high), *figures_, *tails, *names]
        self.check_overlaps(pieces, self.total)
        head, above = self._above(stage, col)
        rows = [*head, *rows, [cell(0, 3, self.total, low, self.group(pieces, low).xml, self._fill("", ""), "TOP", (col, 1))]]
        rows = _renumbered(rows, len(head))
        return self.stacked(rows, col, self.total, above + tall + 2 * CORNER + low, grow=False)

    def _above(self, stage: Stage, cols: int) -> tuple[list[list[str]], int]:
        """말풍선 위에 놓을 줄들과 그 높이."""
        if stage.title:
            title = self.lines(stage.title, self.total - 2 * BAR - mm(4), align="CENTER")
            dark, tall = self._fill("", SCREEN), title.height - self.em * (self.leading - 100) // 100 + self.em
            return [[self.plain(0, 0, self.total, BAR, dark, (cols, 1))],
                    [self.plain(0, 1, BAR, tall, dark), cell(1, 1, self.total - 2 * BAR, tall, title.xml, self._fill("", ""), span=(cols - 2, 1),
                                                               pad=(0, 0, self.em // 2, self.em // 2)),
                     self.plain(cols - 1, 1, BAR, tall, dark)]], BAR + tall
        if stage.above is not None:
            tall = stage.above.height + mm(1.8)
            return [[lowered(cell(0, 0, self.total, tall, stage.above.xml, self._fill("", ""), "TOP", (cols, 1), (0, 0, 0, mm(1.8))))]], tall
        return [], 0

    def _behind(self, stage: Stage, high: int) -> list[Piece]:
        """인물 뒤에 깔리는 것: 배경 그림, 스크린의 아랫부분."""
        made = []
        if stage.back:
            path, ratio = scene_picture(stage.back)
            tall = round(self.total / ratio)
            made.append(self.picture(path, (0, high - mm(BACKS[stage.back]) - tall, self.total, tall)))
        if stage.title:
            low = round(high * SCREEN_SHARE)
            made += [self.rect((x, 0, BAR, low), "", face=SCREEN) for x in (0, self.total - BAR)]
            made += [self.rect((0, low, self.total, mm(1.2)), SCREEN, 0.15, "#AAAAAA")]
        return made

    def _bars(self, rows: list[list[str]], col: int) -> int:
        """스크린 옆 테두리."""
        for number, cells in enumerate(rows):
            cells.append(self.plain(col, number, BAR, self.em if number == 1 else CORNER, self._fill("", SCREEN)))
        return col + 1

    def _space(self, rows: list[list[str]], col: int, width: int) -> int:
        """말풍선 사이의 빈 칸. 다음 칸 번호를 돌려준다."""
        if width <= 0:
            return col
        for number, cells in enumerate(rows):
            cells.append(self.plain(col, number, width, self.em if number == 1 else CORNER))
        return col + 1

    def _bubble(self, rows: list[list[str]], col: int, inner: int, root: int, words: str) -> None:
        """둥근 말풍선 다섯 칸. 꼬리가 나오는 자리(root)의 아래 선은 비운다. 가운데 줄은 한 줄 높이로 적어 두면 한글이 글만큼 키운다."""
        line, mouth = self.em, 2 * HALF - SEAM
        rows[0] += [self.plain(col, 0, CORNER, CORNER, self._corner(0)),
                    self.plain(col + 1, 0, inner, CORNER, self._fill("T"), (3, 1)),
                    self.plain(col + 4, 0, CORNER, CORNER, self._corner(1))]
        rows[1] += [self.plain(col, 1, CORNER, line, self._fill("L")),
                    cell(col + 1, 1, inner, line, words, self._fill(""), span=(3, 1)),
                    self.plain(col + 4, 1, CORNER, line, self._fill("R"))]
        rows[2] += [self.plain(col, 2, CORNER, CORNER, self._corner(2)),
                    self.plain(col + 1, 2, root, CORNER, self._fill("B")),
                    self.plain(col + 2, 2, mouth, CORNER, self._fill("")),
                    self.plain(col + 3, 2, inner - root - mouth, CORNER, self._fill("B")),
                    self.plain(col + 4, 2, CORNER, CORNER, self._corner(3))]

    def _sizes(self, people: list[dict]) -> list[tuple[Figure, int, int]]:
        """인물마다 (그림, 너비, 높이). 제 자리보다 넓으면 줄인다."""
        slot, made = round(self.total / len(people) * SLOT_SHARE), []
        for person in people:
            figure = figure_of(self.media, str(person["figure"]), self.where)
            height = HEIGHTS[len(people)] * MM * (TALL_MORE if figure.ratio < TALL_RATIO else 1)
            width = max(1, min(slot, round(height * figure.ratio)))
            made.append((figure, width, max(1, round(width / figure.ratio))))
            if made[-1][2] < SMALL:
                self.note(f"{person['who']}의 그림이 너무 작게 들어갑니다. 세로로 긴 인물 그림을 골라 주세요")
        return made

    def _people(self, people: list[dict], stage: Stage) -> tuple[list[Piece], list[tuple[int, int]], int]:
        """(인물 그림 조각들, 꼬리 끝 자리들, 발치까지의 높이). 가장 큰 인물 위에 꼬리 자리를 둔다."""
        if stage.together:
            return self._together(stage.together)
        sizes, slot = self._sizes(people), self.total / len(people)
        base = max(height for *_, height in sizes) + TAIL_LEAST + CLEAR
        seated = all(str(one["figure"]).endswith("_sit") for one in people)
        pieces, tips = self._desk(base) if seated else [], []
        for place, (person, (figure, width, height)) in enumerate(zip(people, sizes)):
            low, top = round(place * slot), base - height
            # 머리가 제 자리 가운데에 오되 그림이 자리를 벗어나지 않게 한다
            left = min(max(round(low + slot / 2 - figure.head[0] * width), low), round(low + slot) - width)
            pieces.append(self.picture(figure.path, (left, top, width, height), f"그림 {person['who']}"))
            tips.append((left + round(figure.head[0] * width), max(TAIL_LEAST, top + round(figure.head[1] * height) - CLEAR)))
        return pieces, tips, base + (DESK_FRONT + DESK_EDGE if seated else 0)

    def _together(self, name: str) -> tuple[list[Piece], list[tuple[int, int]], int]:
        path, ratio = scene_picture(name)
        width = self.total - 2 * BAR
        height, top = round(width / ratio), TAIL_LEAST + CLEAR
        tips = [(BAR + round(x * width), max(TAIL_LEAST, top + round(y * height) - CLEAR)) for x, y in figures()[name]["heads"]]
        return [self.picture(path, (BAR, top, width, height))], tips, top + height

    def _desk(self, base: int) -> list[Piece]:
        """앉은 사람들 앞의 탁자. 손이 탁자 위에 놓이게 base를 상판 가운데에 둔다."""
        back, front, inset = base - DESK_BACK, base + DESK_FRONT, mm(4)
        return [self.polygon([(inset, back), (self.total - inset, back), (self.total, front), (0, front)], "#F2F2F2", LINE),
                self.rect((0, front, self.total, DESK_EDGE), LINE, face="#D0D0D0")]

    def _tail(self, foot: int, tip: tuple[int, int], who: str = "") -> list[Piece]:
        """흰 세모와 두 선. 세모가 말풍선 밑의 틈을 메우고 선이 아래 끝에서 이어진다."""
        tip = pointed((foot + HALF, 0), tip)
        x, y = tip
        white = self.polygon([(foot, 0), (x, y), (foot + 2 * HALF, 0)], "#FFFFFF", role=f"꼬리 {who}" if who else "")
        return [white, *(self.stroke((edge, 0), tip) for edge in (foot, foot + 2 * HALF))]

    def _name_height(self, who: str, width: int) -> int:
        """이름표의 높이. 도형 안의 글은 넘쳐도 도형이 커지지 않으므로 줄 수에 맞춘다."""
        lines = wrapped_lines(who, width, self.em)
        if lines > NAME_LINES:
            self.note(f"이름표가 {lines}줄이 됩니다: {who}. 이름을 줄여 주세요")
        return round(self.em * (lines + 0.45))

    def _names(self, people: list[dict], middles: list[int], top: int) -> tuple[list[Piece], int]:
        """인물 아래 이름표. (조각들, 아래 끝). 글이 도형 안에 있어 한글에서 고칠 수 있다. middles는 이름표를 놓을 가운데 자리들."""
        slot, names, made = self.total // len(people), [str(person["who"]).strip() for person in people], []
        middles = middles or [place * slot + slot // 2 for place in range(len(people))]
        widths = [min(slot - 100, max(round(self.em * 3.8), round(text_width(who, self.em) * 1.15) + self.em)) for who in names]
        height = max(self._name_height(who, width) for who, width in zip(names, widths))
        for who, width, middle in zip(names, widths, middles):
            left = min(max(middle - width // 2, 0), self.total - width)
            frame = (left, top, width, height)
            made.append(self.rect(frame, LINE, face="#FFFFFF", text=self._para(self.writer.runs(who, self.char)), role=f"이름표 {who}"))
        return made, top + height + LINE_ROOM

    # 세로 배치
    def column(self, people: list[dict]) -> Block:
        """사람마다 한 줄: 왼쪽에 인물과 이름, 오른쪽에 옆 꼬리가 달린 말풍선."""
        none, right = self._fill("", ""), self.total - COLUMN_PERSON
        rows, height, gap = [], 0, mm(0.7)
        for number, person in enumerate(people):
            figure = figure_of(self.media, str(person["figure"]), self.where)
            width = min(COLUMN_PERSON - 2 * gap, round(COLUMN_HEIGHT * MM * figure.ratio))
            left = (self._para(self.media._picture_run(figure.path, width, self._size(100), self.where))
                    + self._para(self.writer.runs("", self._size(NAME_GAP))) + self._para(self.writer.runs(str(person["who"]), self.char)))
            bubble, tall = self._side_bubble(person, right)
            tall = max(tall, round(width / figure.ratio) + NAME_GAP + self.em) + 2 * gap
            rows.append([cell(0, number, COLUMN_PERSON, tall, left, none, pad=(gap, gap, gap, gap)),
                         cell(1, number, right, tall, self._para(bubble), none, pad=(0, 0, gap, gap))])
            height += tall
        return self.stacked(rows, 2, self.total, height)

    def _side_bubble(self, person: dict, width: int) -> tuple[str, int]:
        """왼쪽에 꼬리 칸이 붙은 말풍선 표와 그 높이. 꼬리 줄은 높이가 정해져 있고 글이 늘면 그 아래 줄이 는다."""
        none, mouth = self._fill("", ""), 2 * HALF
        inner = width - COLUMN_TAIL - 2 * CORNER
        rest = max(100, self._tall(str(person["text"]), width - COLUMN_TAIL) - mouth)
        rows = [[self.plain(0, 0, COLUMN_TAIL, CORNER, none), self.plain(1, 0, CORNER, CORNER, self._corner(0)),
                 self.plain(2, 0, inner, CORNER, self._fill("T")), self.plain(3, 0, CORNER, CORNER, self._corner(1))],
                [self.plain(0, 1, COLUMN_TAIL, mouth, self._fill("", "", "bubble/tail")), self.plain(1, 1, CORNER, mouth, self._fill("")),
                 cell(2, 1, inner, mouth + 100, self._words(person), self._fill(""), span=(1, 2)),
                 self.plain(3, 1, CORNER, mouth + 100, self._fill("R"), (1, 2))],
                [self.plain(0, 2, COLUMN_TAIL, 100, none), self.plain(1, 2, CORNER, 100, self._fill("L"))],
                [self.plain(0, 3, COLUMN_TAIL, CORNER, none), self.plain(1, 3, CORNER, CORNER, self._corner(2)),
                 self.plain(2, 3, inner, CORNER, self._fill("B")), self.plain(3, 3, CORNER, CORNER, self._corner(3))]]
        height = 2 * CORNER + mouth + rest
        return self._table(rows, 4, width, height), height


def _renumbered(rows: list[list[str]], head: int) -> list[list[str]]:
    """말풍선 줄들의 줄 번호를 위에 얹은 줄 수만큼 민다."""
    def moved(one: str) -> str:
        before, mark, after = one.rpartition('" rowAddr="')
        number, rest = after.split('"', 1)
        return f'{before}{mark}{int(number) + head}"{rest}'
    return [*rows[:head], *([moved(one) for one in row] for row in rows[head:])] if head else rows


def pointed(root: tuple[int, int], target: tuple[int, int]) -> tuple[int, int]:
    """꼬리 끝. root에서 target 쪽으로 가되 TAIL_MOST보다 멀리 가지 않는다."""
    across, down = target[0] - root[0], target[1] - root[1]
    if 0 < down < abs(across) / 2:                       # 머리가 옆으로 멀어도 꼬리가 납작해지지 않게 한다
        across = 2 * down if across > 0 else -2 * down
    share = min(1.0, TAIL_MOST / max(1.0, hypot(across, down)))
    return root[0] + round(across * share), root[1] + round(down * share)


def needs_pack(where: str) -> None:
    if pack_path() is None:
        raise FillError(f"{where}: 이 스킬에는 대화 장면에 쓰는 그림 묶음 {PACK_NAME}이 없음. 자료 상자(box)에 글로 적어 주세요")


def dialogue_part(media, people: list[dict], stem, where: str, layout: str | None = None, notes: list[str] | None = None) -> str:
    """대화 장면 문단. layout을 안 적으면 가로 배치의 말풍선이 ROW_MAX_LINES줄을 넘을 때 세로로 놓는다."""
    needs_pack(where)
    talk, people = Talk(media, stem, where, notes), cast(people)
    # 가로 배치에 들 수 없게 긴 글은 너비를 고르지 않고 바로 세로로 놓는다
    whole = max(_text_width(flat(str(one["text"]), talk.em), talk.em) for one in people)
    if layout == "column" or (layout is None and whole > ROW_MAX_LINES * talk.total):
        wide = False
    else:
        spans = talk.spans(people)
        wide = layout == "row" or talk.fits_row(people, spans)
    made = talk.row(people, spans) if wide else talk.column(people)
    media.layouts.append((where, talk_layout(people, not wide)))
    talk.check_height(made.height, "대화 장면")
    return made.xml

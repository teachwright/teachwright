"""fill_exam.py의 장면(scene) 그리기: 자료 틀 옆에서 설명하는 사람, 토의하는 사람들, 강연하는 사람. 표준 라이브러리만 쓴다.

말풍선과 자료 틀은 표라서 글을 고치면 커지고, 인물·꼬리·연단·탁자·배경·이름표는 개체 묶음 하나라서 한글에서 풀어 따로 고칠 수 있다.
사람, 자료 틀, 배경은 저마다 바꿔 끼운다. 칸의 뜻은 fill_exam_panel.py 위쪽에 있다.
"""

from __future__ import annotations

from fill_exam_kit import CORNER, LINE, Block, Piece, cell, mm, text_width
from fill_exam_people import cast, figures, is_person
from fill_exam_sheet import Sheet
from fill_exam_talk import CLEAR, HALF, ROW_MAX_LINES, TAIL_LEAST, Stage, Talk, figure_of, needs_pack, scene_picture

SEATS = {2: ("boyA_sit", "girlB_sit"), 3: ("boyA_sit", "girlA_sit", "boyB_sit"), 4: ("boyA_sit", "girlA_sit", "boyB_sit", "girlB_sit")}
TABLE_FOR = 3                               # 이 수의 사람이 그림을 안 적으면 한 탁자에 앉은 그림을 쓴다
STAND_HEIGHT = mm(41)                       # 자료 틀 옆에 선 사람
STAND_SHARE = 0.36                          # 그 사람이 쓰는 너비의 몫
LECTURE_HEIGHT = mm(36)
LECTURE_SHARE = 0.36
SIDE_TAIL = mm(5)
MOUTH_DOWN = mm(7)                          # 옆 꼬리가 말풍선 위에서 내려온 자리
PODIUM_DOWN, PODIUM_LOW = 0.58, 1.18       # 연단의 윗면과 바닥 (사람 그림 높이의 몫)
MIC_HEIGHT = 0.3


class Scene(Talk):
    """장면 하나를 쓴다."""

    def board(self, panel: dict, width: int) -> Block:
        return Sheet(self.media, self.stem, self.where, self.notes, width).draw(panel, "CENTER")

    def _person(self, person: dict, width: int, height: int) -> tuple:
        """(그림, 너비, 높이, 왼쪽을 보는가). 정면이면 왼쪽을 보는 것으로 친다."""
        figure = figure_of(self.media, str(person["figure"]), self.where)
        wide = min(width, round(height * figure.ratio))
        left = not is_person(str(person["figure"])) or figures()[str(person["figure"])]["look"] != "right"
        return figure, wide, round(wide / figure.ratio), left

    # 설명
    def explain(self, scene: dict) -> Block:
        """위에 말풍선, 아래에 자료 틀과 사람. 사람은 자료 틀 쪽을 보게 놓는다."""
        person = scene["say"][0]
        room = round(self.total * STAND_SHARE)
        figure, wide, tall, left = self._person(person, room, STAND_HEIGHT)
        gap = mm(1.4)
        side = wide + gap
        width = self.total - side
        board = self.board(scene["board"], width)
        start = width + gap if left else 0
        top = TAIL_LEAST + CLEAR + mm(1)
        tip = (start + round(figure.head[0] * wide), top + round(figure.head[1] * tall) - CLEAR)
        inner = self.total - 2 * CORNER
        root = min(max(tip[0] - HALF - CORNER - mm(4) * (1 if left else -1), 100), inner - 2 * HALF - 100)
        words = self._tall(str(person["text"]), self.total)
        rows: list[list[str]] = [[], [], []]
        self._bubble(rows, 0, inner, root, self._words(person))
        bubble = self.stacked(rows, 5, self.total, words + 2 * CORNER)
        # 꼬리와 사람은 사람 칸의 왼쪽 위에서 잰다
        shift = width if left else 0
        pieces = [self.picture(figure.path, (start - shift, top, wide, tall), f"그림 {person['who']}"),
                  *self._tail(CORNER + root - shift, (tip[0] - shift, tip[1]), str(person["who"]))]
        low = top + tall
        if scene.get("names"):
            tags, low = self._tag(str(person["who"]), start - shift + wide // 2, low + mm(0.8), side)
            pieces += tags
        height, none = max(low, board.height + mm(3)), self._fill("", "")
        boxes = [cell(0 if left else 1, 1, width, height, board.xml, none, pad=(0, 0, mm(3), 0)),
                 cell(1 if left else 0, 1, side, height, self.group(pieces, low).xml, none, "TOP")]
        self.check_overlaps([one for one in pieces if not one.role.startswith("꼬리")], side)
        whole = [[cell(0, 0, self.total, bubble.height, bubble.xml, none, span=(2, 1))], boxes if left else boxes[::-1]]
        return self.stacked(whole, 2, self.total, bubble.height + height)

    def _tag(self, who: str, middle: int, top: int, room: int) -> tuple[list[Piece], int]:
        """한 사람의 이름표."""
        wide = min(room, max(round(self.em * 3.8), round(text_width(who, self.em) * 1.15) + self.em))
        tall = self._name_height(who, wide)
        frame = (min(max(middle - wide // 2, 0), room - wide), top, wide, tall)
        return [self.rect(frame, LINE, face="#FFFFFF", text=self._para(self.writer.runs(who, self.char)), role=f"이름표 {who}")], top + tall + mm(0.3)

    # 강연
    def lecture(self, scene: dict) -> Block:
        """큰 말풍선과 그 옆의 강연자. 꼬리와 사람과 연단이 한 묶음이다."""
        person = scene["say"][0]
        room = round(self.total * LECTURE_SHARE)
        figure, wide, tall, left = self._person(person, room, LECTURE_HEIGHT)
        side = wide + SIDE_TAIL
        width = self.total - side
        start = SIDE_TAIL if left else 0
        head = (start + round(figure.head[0] * wide), round(figure.head[1] * tall) + round(tall * 0.14))
        top = max(0, MOUTH_DOWN + HALF - head[1])
        reach = round(wide * 0.17)
        tip = (head[0] - reach - CLEAR, head[1] + top) if left else (head[0] + reach + CLEAR, head[1] + top)
        edge = 0 if left else side
        pieces = [self.picture(figure.path, (start, top, wide, tall), f"그림 {person['who']}")]
        low = top + tall
        if scene.get("podium", True):
            low = top + round(tall * PODIUM_LOW)
            pieces += self._podium(start + round(figure.head[0] * wide), top + round(tall * PODIUM_DOWN), low, tall, left)
        mouth = [(edge, MOUTH_DOWN), tip, (edge, MOUTH_DOWN + 2 * HALF)]
        pieces += [self.polygon(mouth, "#FFFFFF"), self.stroke(mouth[0], tip), self.stroke(mouth[2], tip)]
        if scene.get("names"):
            tags, low = self._tag(str(person["who"]), start + wide // 2, low + mm(0.8), side)
            pieces += tags
        bubble = self._open_bubble(person, width, left)
        height, none = max(bubble.height, low), self._fill("", "")
        boxes = [cell(0 if left else 1, 0, width, height, bubble.xml, none, "TOP"),
                 cell(1 if left else 0, 0, side, height, self.group(pieces, low).xml, none, "TOP")]
        self.check_overlaps([one for one in pieces if one.role], side)
        return self.stacked([boxes if left else boxes[::-1]], 2, self.total, height)

    def _podium(self, middle: int, top: int, low: int, tall: int, left: bool) -> list[Piece]:
        """연단과 그 위의 마이크. 마이크는 보는 쪽에 둔다."""
        path, ratio = scene_picture("podium")
        width, (stand, thin) = round((low - top) * ratio), scene_picture("mic_desk")
        high = round(tall * MIC_HEIGHT)
        spot = middle + round(width * (-0.42 if left else 0.42)) - round(high * thin / 2)
        return [self.picture(path, (middle - width // 2, top, width, low - top)),
                self.picture(stand, (spot, top + round(high * 0.08) - high, round(high * thin), high))]

    def _open_bubble(self, person: dict, width: int, right: bool) -> Block:
        """꼬리가 나오는 쪽의 선을 비운 말풍선. 비운 자리 아래가 늘어나므로 글이 길어져도 꼬리와 어긋나지 않는다."""
        inner, mouth, upper = width - 2 * CORNER, 2 * HALF, MOUTH_DOWN - CORNER
        words = self._tall(str(person["text"]), width)
        heights = [upper, mouth, 100]                       # 마지막 줄은 한글이 글만큼 키운다
        near, far = ("R", "L") if right else ("L", "R")
        text = cell(1, 1, inner, sum(heights), self._words(person), self._fill(""), span=(1, 3))
        blank = self.plain(0 if right else 2, 1, CORNER, sum(heights), self._fill(far), (1, 3))
        rows = [[self.plain(0, 0, CORNER, CORNER, self._corner(0)), self.plain(1, 0, inner, CORNER, self._fill("T")),
                 self.plain(2, 0, CORNER, CORNER, self._corner(1))]]
        for at, (tall, line) in enumerate(zip(heights, (near, "", near)), 1):
            edge = self.plain(2 if right else 0, at, CORNER, tall, self._fill(line))
            rows.append(([blank, text, edge] if right else [edge, text, blank]) if at == 1 else [edge])
        rows.append([self.plain(0, 4, CORNER, CORNER, self._corner(2)), self.plain(1, 4, inner, CORNER, self._fill("B")),
                     self.plain(2, 4, CORNER, CORNER, self._corner(3))])
        return self.stacked(rows, 3, width, max(words, sum(heights)) + 2 * CORNER, grow=False)

    # 토의
    def discuss(self, scene: dict) -> Block:
        """말풍선을 나란히 두고 그 아래에 사람들. 위에 자료 틀, 뒤에 스크린이나 배경을 둘 수 있다."""
        people = scene["say"]
        bare = not any(one.get("figure") for one in people)
        together = scene.get("together") or ("discuss_b" if bare and len(people) == TABLE_FOR and "back" not in scene else "")
        if bare and not together and "back" not in scene and len(people) in SEATS:
            people = [{**one, "figure": name} for one, name in zip(people, SEATS[len(people)])]
        people = cast(people)
        above = self.board(scene["board"], self.total) if "board" in scene else None
        stage = Stage(str(scene.get("title", "")), above, scene.get("back", ""), together, scene.get("names", True))
        spans = self.spans(people, self.inside(stage))
        if not self.fits_row(people, spans):
            self.note(f"말풍선 글이 {ROW_MAX_LINES}줄을 넘거나 수식이 말풍선보다 넓습니다. 말을 줄이거나 사람 수를 줄여 주세요")
        return self.row(people, spans, stage)


def scene_part(media, scene: dict, stem, where: str, notes: list[str]) -> str:
    """장면 문단."""
    needs_pack(where)
    drawn = Scene(media, stem, where, notes)
    made = {"설명": drawn.explain, "강연": drawn.lecture, "토의": drawn.discuss}[scene["kind"]](
        scene if scene["kind"] == "토의" else {**scene, "say": cast(scene["say"])})
    drawn.check_height(made.height, f"장면({scene['kind']})")
    return made.xml

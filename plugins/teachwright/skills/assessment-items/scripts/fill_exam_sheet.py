"""fill_exam.py의 자료 틀(panel) 그리기: 칠판, 전자칠판, 스크린, 신문, 포스터, 편지, 안내장, 보고서, 검색, 휴대폰, 게시판, 카드, 책.

글이 든 자리는 모두 표 칸이라 교사가 글을 고치면 틀이 함께 늘고 준다. 분필 받침, 화면 단추, 집게, 압정, 접힌 모서리, 돋보기 같은
꾸밈은 개체 묶음이다. 신문·포스터·안내장·카드·책은 꾸밈까지 칸의 선과 바탕이라 묶음이 없다.
칸의 뜻과 쓰는 법은 fill_exam_panel.py 위쪽에 있다. 표준 라이브러리만 쓴다.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import NamedTuple

from fill_exam_figure import figure_parts
from fill_exam_grid import column_widths, panel_part, picture_parts
from fill_exam_kit import LINE, Block, Kit, Part, border, cell, gray_png, mm, text_width
from fill_exam_panel import is_new, many
from fill_hwpx import FillError

DARK, BAND, PALE, FRAME = "#505050", "#D9D9D9", "#FAFAFA", "#8A8A8A"
RULE = "#BBBBBB"
TITLE = 1.1                                 # 틀 제목 (바탕 글자 크기 대비)
RULED_LINES = 8                             # 편지지 무늬 한 장에 넣는 줄 수. 한 줄만 넣으면 한글이 간격을 넓혀 글과 어긋난다
SMALL = 0.9                                 # 날짜·이름처럼 작은 글 (바탕 글자 크기 대비)
PAD = mm(2.4)
CELL_PAD = mm(1)
ROOM = mm(1.4)                              # 선과 글 사이의 위아래 여백
GRID_PAD = mm(0.8)                          # 표 칸의 위아래 여백
HEAD_LINE = 1.5                             # 칠판·스크린 테두리 (mm, 한글에 있는 선 굵기)
PHONE_WIDTH = 64                            # 휴대 전화 화면의 가장 넓은 너비 (mm)
BUBBLE_SHARE = 0.8                          # 휴대 전화 말풍선이 화면 너비에서 쓰는 가장 큰 몫
PIXEL = 75                                  # 화소 하나의 HWPUNIT (96dpi)
COLUMNS_FROM = mm(70)                       # 이보다 넓은 신문은 두 단으로 나눈다
LEAST_PICTURE = 0.18                        # 그 그림을 줄이는 한도
PIN_ROOM = mm(2.2)                          # 쪽지에서 압정이 쓰는 높이. 글 아래도 이만큼 비운다
PICTURE_SHARE = 0.36                        # 책의 글 옆 그림이 쓰는 몫
HEIGHT = re.compile(r'<hp:sz [^>]*?\bheight="(\d+)"')


class Row(NamedTuple):
    """한 칸짜리 줄. pad는 (왼쪽, 오른쪽, 위, 아래)."""
    block: Block
    sides: str = ""
    face: str = ""
    pad: tuple[int, int, int, int] = (0, 0, 0, 0)
    width: float = 0.12
    valign: str = "CENTER"


def joined(blocks: list[Block]) -> Block:
    return Block("".join(one.xml for one in blocks), sum(one.height for one in blocks))


class Sheet(Kit):
    """자료 틀 하나를 쓴다. width를 주면 그 너비로 그린다 (장면 안에 놓을 때)."""

    def __init__(self, media, stem, where: str, notes: list[str] | None = None, width: int | None = None) -> None:
        super().__init__(media, stem, where, notes)
        self.total = width or self.total

    def draw(self, panel: dict, align: str = "RIGHT") -> Block:
        makers = {"칠판": self._chalk, "전자칠판": self._smart, "스크린": self._screen, "신문": self._paper, "포스터": self._poster,
                  "편지": self._letter, "안내장": self._notice, "보고서": self._report, "검색": self._search, "휴대폰": self._phone,
                  "게시판": self._pins, "카드": self._cards, "책": self._book}
        return makers[panel["kind"]](panel, align)

    # 함께 쓰는 것
    def stack(self, rows: list[Row], width: int, align: str = "CENTER") -> Block:
        """한 칸짜리 줄들을 쌓은 표."""
        heights = [row.block.height + row.pad[2] + row.pad[3] for row in rows]
        cells = [[cell(0, at, width, height, row.block.xml, self._fill(row.sides, row.face, width=row.width), row.valign, pad=row.pad)]
                 for at, (row, height) in enumerate(zip(rows, heights))]
        return self.stacked(cells, 1, width, sum(heights), align)

    def space(self, height: int) -> Block:
        """빈 줄 하나로 띄우는 높이."""
        return Block(self._para(self.writer.runs("", self._size(max(100, height)))), max(100, height))

    def _apart(self) -> Block:
        """표로 끝난 앞 토막과 다음 토막 사이. 글줄 사이의 빈 높이와 같다."""
        return self.space(self.em * (self.leading - 100) // 100)

    def _title(self, panel: dict, width: int, alone: bool = False) -> list[Block]:
        """틀 제목. 바로 아래에 표가 오면(alone) 칸에 따로 담는다. 문단으로 두면 줄 간격이 덧붙어 아래만 넓어진다."""
        if not panel.get("title"):
            return []
        made = self.lines(panel["title"], width, TITLE, "CENTER", True)
        return [self.stack([Row(made)], width) if alone else made]

    def _placed(self, parts: list[str]) -> Block:
        """그림이나 그래프 문단들. 높이는 문단에 든 가장 큰 개체로 어림한다."""
        tall = sum(max([*map(int, HEIGHT.findall(part)), round(self.em * 1.6)]) for part in parts)
        return Block("".join(parts), tall)

    def _media_parts(self, panel: dict, width: int) -> list[Block]:
        """picture와 figure. 너비를 틀 안쪽에 맞춘다."""
        kept, self.media.room = self.media.room, width
        try:
            made = [self._placed(picture_parts(self.media, panel["picture"], self.stem, self.where))] if "picture" in panel else []
            made += [self._placed(figure_parts(self.media, panel["figure"], self.stem, self.where))] if "figure" in panel else []
        finally:
            self.media.room = kept
        return made

    def _grid(self, table: dict, width: int) -> Block:
        """틀 안의 표. 칸에 figure가 있으면 첫 칸들도 머리 칸으로 쓴다."""
        drawn = any(isinstance(one, dict) for row in table["rows"] for one in row)
        texts = [[("가" * 6 if isinstance(one, dict) else str(one)) for one in row] for row in [table["head"], *table["rows"]]]
        widths, plain, shaded = column_widths(table, texts, width), self._fill("LRTB"), self._fill("LRTB", "#E6E6E6")
        if min(widths) < 2 * CELL_PAD + self.em:
            raise FillError(f"{self.where}: 틀 안의 표에 글자 하나도 들지 않는 좁은 칸이 있음. table의 widths를 고치거나 칸 수를 줄여 주세요")
        aligns = [name.upper() for name in table.get("align", ["center"] * len(widths))]
        rows, total = [], 0
        for number, row in enumerate([table["head"], *table["rows"]]):
            blocks = []
            for col, one in enumerate(row):
                inner, head = widths[col] - 2 * CELL_PAD, number == 0 or (drawn and col == 0)
                blocks.append((self._media_parts({"figure": one}, inner)[0] if isinstance(one, dict)
                               else self.lines(str(one), inner, 1.0, "CENTER" if head else aligns[col], head), head))
            height = max(block.height for block, _ in blocks) + 2 * GRID_PAD
            rows.append([cell(col, number, widths[col], height, block.xml, shaded if head else plain,
                              pad=(CELL_PAD, CELL_PAD, GRID_PAD, GRID_PAD)) for col, (block, head) in enumerate(blocks)])
            total += height
        return self.stacked(rows, len(widths), width, total)

    def _content(self, panel: dict, width: int, rule: bool = False) -> Block:
        """칠판 꼴의 안: 제목, 글, 그림, 표, 각주."""
        above_table = "table" in panel and not panel.get("lines") and not {"picture", "figure"} & set(panel)
        made = self._title(panel, width, above_table and not rule)
        if rule and made and len(panel) > 2:
            made = [self.stack([Row(made[0], "B", pad=(0, 0, 0, ROOM))], width), self.space(ROOM)]
        made += [self.lines(panel["lines"], width)] if panel.get("lines") else []
        made += self._media_parts(panel, width)
        if "table" in panel:
            made += [*([self.space(ROOM)] if made and not rule else []), self._grid(panel["table"], width)]
        made += [self.space(ROOM), self.lines(many(panel["foot"]), width, SMALL, "RIGHT")] if panel.get("foot") else []
        return joined(made)

    # 칠판, 전자칠판, 스크린
    def _chalk(self, panel: dict, align: str) -> Block:
        body = self._content(panel, self.total - 2 * PAD)
        inset, tall, top = mm(1.4), mm(1.2), mm(HEAD_LINE / 2)          # 테두리의 반은 아래 칸 위로 나온다
        tray = [self.rect((inset, top, self.total - 2 * inset, tall), LINE, 0.1, "#C4C4C4"),
                self.rect((round(self.total * 0.8), top + round(tall * 0.2), mm(4.5), round(tall * 0.55)), DARK, 0.1, "#FFFFFF", ratio=50)]
        return self.stack([Row(body, "LRTB", "#FFFFFF", (PAD, PAD, mm(1.8), mm(1.8)), HEAD_LINE), Row(self.group(tray, top + tall), valign="TOP")],
                          self.total, align)

    def _smart(self, panel: dict, align: str) -> Block:
        radius = mm(1.6)
        inner = self.total - 2 * radius
        body = self.stack([Row(self._content(panel, inner - 2 * PAD, True), "", "#FFFFFF", (PAD, PAD, ROOM, ROOM))], inner)
        dot, gap = mm(1.1), mm(2.6)
        dots = [self.rect((inner // 2 - dot // 2 + gap * at, mm(0.7), dot, dot), "", face="#D0D0D0", ratio=50) for at in (-1, 0, 1)]
        return self.rounded([(self.total, [Part(body, DARK), Part(self.group(dots, mm(1.8)), DARK, "TOP")])], radius=radius, line=DARK, align=align)

    def _screen(self, panel: dict, align: str) -> Block:
        inset, bar = mm(1.6), mm(1.8)
        inner, middle = self.total - 2 * inset, self.total // 2
        body = self._content(panel, inner - 2 * PAD)
        top = [self.rect((0, 0, self.total, bar), LINE, 0.1, FRAME, ratio=30),
               self.rect((mm(2), round(bar * 0.25), self.total - mm(4), round(bar * 0.2)), "", face="#C4C4C4", ratio=50)]
        stand = [self.rect((middle - mm(0.4), 0, mm(0.8), mm(3)), LINE, 0.1, BAND),
                 self.rect((middle - mm(6), mm(3), mm(12), mm(0.8)), LINE, 0.1, BAND)]
        none = self._fill("", "")
        tall, low = body.height + 2 * mm(1.8), mm(4)
        rows = [[cell(0, 0, self.total, bar, self.group(top, bar).xml, none, "TOP", (3, 1))],
                [self.plain(0, 1, inset, tall, none), cell(1, 1, inner, tall, body.xml, self._fill("LRB", width=0.7), pad=(PAD, PAD, mm(1.8), mm(1.8))),
                 self.plain(2, 1, inset, tall, none)],
                [cell(0, 2, self.total, low, self.group(stand, low).xml, none, "TOP", (3, 1))]]
        return self.stacked(rows, 3, self.total, bar + tall + low, align)

    # 신문, 포스터, 편지, 안내장, 보고서
    def _paper(self, panel: dict, align: str) -> Block:
        inner = self.total - 2 * PAD
        rows = [Row(self.lines(panel["title"], inner, 1.55, "CENTER", True), "B", width=0.7, pad=(0, 0, 0, ROOM))]
        rows += [Row(self.lines(panel["side"], inner, SMALL, "RIGHT"), "B", pad=(0, 0, mm(0.6), mm(0.6)))] if panel.get("side") else []
        rows += [Row(self.lines(panel["headline"], inner, 1.2, "LEFT", True), pad=(0, 0, mm(0.8), mm(1.2)))] if panel.get("headline") else []
        rows += [Row(one, pad=(0, 0, mm(0.8), 0)) for one in self._media_parts(panel, inner)]
        rows += [Row(self._columns(panel["lines"], inner), pad=(0, 0, mm(0.5), 0))] if panel.get("lines") else []
        first = 2 if panel.get("side") else 1               # 가로줄 바로 아래의 줄
        rows = [row._replace(pad=(0, 0, ROOM, row.pad[3] if at < len(rows) - 1 else 0)) if at == first else row for at, row in enumerate(rows)]
        return self.stack([Row(self.stack(rows, inner), "LRTB", PALE, (PAD, PAD, ROOM, ROOM))], self.total, align)

    def _columns(self, lines: list[str], width: int) -> Block:
        """기사 글. 문단이 둘 이상이고 넓으면 두 단으로 나누되, 두 단의 길이가 가장 비슷한 곳에서 자른다."""
        if len(lines) < 2 or width < COLUMNS_FROM:
            return self.lines(lines, width, indent=True)
        gap = mm(1.6)
        each = (width - 2 * gap) // 2
        cuts = [(self.lines(lines[:at], each, indent=True), self.lines(lines[at:], each, indent=True)) for at in range(1, len(lines))]
        left, right = min(cuts, key=lambda pair: abs(pair[0].height - pair[1].height))
        tall, none, rule = max(left.height, right.height), self._fill("", ""), self._fill("L", "", line=FRAME)
        return self.stacked([[cell(0, 0, each, tall, left.xml, none, "TOP"), self.plain(1, 0, gap, tall, none),
                              self.plain(2, 0, gap, tall, rule), cell(3, 0, each, tall, right.xml, none, "TOP")]], 4, 2 * (each + gap), tall)

    def _poster(self, panel: dict, align: str) -> Block:
        gap = mm(0.9)
        inside = self.total - 2 * gap
        inner = inside - 2 * mm(1.4)
        rows = [Row(self.lines(panel["title"], inner - 2 * CELL_PAD, 1.4, "CENTER", True), "", BAND, (CELL_PAD, CELL_PAD, mm(1.4), mm(1.4)))]
        rows += [Row(self.lines(panel["lines"], inner, 1.0, "CENTER"), pad=(0, 0, ROOM, ROOM if len(panel) > 3 else 0))] if panel.get("lines") else []
        rows += [Row(one, pad=(0, 0, mm(0.8), mm(0.8))) for one in self._media_parts(panel, inner)]
        if panel.get("foot"):
            narrow = round(inner * 0.88)
            foot = self.stack([Row(self.lines(many(panel["foot"]), narrow - 2 * CELL_PAD, align="CENTER"), "LRTB", "#EFEFEF",
                                   (CELL_PAD, CELL_PAD, mm(0.8), mm(0.8)))], narrow)
            rows.append(Row(foot, pad=(0, 0, 0 if len(rows) > 1 else ROOM, 0)))
        body = self.stack([Row(self.stack(rows, inner), "LRTB", "#FFFFFF", (ROOM, ROOM, ROOM, ROOM))], inside)
        return self.stack([Row(body, "LRTB", "#FFFFFF", (gap, gap, gap, gap), 0.5)], self.total, align)

    def _ruled(self, pitch: int) -> str:
        """줄 친 편지지 칸. 줄 여덟 개만큼의 무늬를 되풀이해, 글이 늘면 줄도 는다."""
        def make() -> str:
            rows = [bytes([250]) * 8] * (pitch - 1) + [bytes([int(RULE[1:3], 16)]) * 8]
            rows *= RULED_LINES
            item = self.media.keep_picture(Path(f"ruled_{pitch}.png"), gray_png(rows), self.where).item_id

            def add(header: str) -> tuple[str, str]:
                number, header = border(header, "", "", item)
                return number, header.replace(f'mode="TOTAL"><hc:img binaryItemIDRef="{item}"', f'mode="TILE"><hc:img binaryItemIDRef="{item}"')
            return self.media.add_fill(add)
        return self._once(("ruled", pitch), make)

    def _letter(self, panel: dict, align: str) -> Block:
        fold, side = mm(4), mm(4)
        pitch = round(self.em * 1.65 / PIXEL)
        spacing = round(100 * pitch * PIXEL / self.em)
        inner = self.total - 2 * side
        blocks = [self.lines(panel["to"], inner, align="LEFT", spacing=spacing)] if panel.get("to") else []
        blocks += [self.lines(panel["lines"], inner, spacing=spacing)]
        blocks += [self.lines(panel["from"], inner, align="RIGHT", spacing=spacing)] if panel.get("from") else []
        body, half = joined(blocks), (pitch * PIXEL - self.em) // 2        # 글줄이 두 줄 사이 가운데에 온다
        words = self.stacked([[cell(0, 0, inner, body.height, body.xml, self._ruled(pitch), "TOP", pad=(0, 0, half, half))]], 1, inner, body.height)
        corner = [self.polygon([(0, 0), (fold, fold), (0, fold)], BAND), self.stroke((0, 0), (fold, fold)), self.stroke((0, 0), (0, fold)), self.stroke((0, fold), (fold, fold))]
        paper = self._fill("LT", PALE), self._fill("LRB", PALE)
        tall = body.height + fold
        rows = [[self.plain(0, 0, self.total - fold, fold, paper[0]), cell(1, 0, fold, fold, self.group(corner, fold).xml, self._fill("", ""), "TOP")],
                [cell(0, 1, self.total, tall, words.xml, paper[1], "TOP", (2, 1), (side, side, 0, fold))]]
        return self.stacked(rows, 2, self.total, fold + tall, align)

    def _notice(self, panel: dict, align: str) -> Block:
        radius = mm(1.2)
        inner = self.total - 2 * radius
        head = self.lines(panel["title"], inner, TITLE, "CENTER", True)
        blocks = [self.space(radius)]
        blocks += [self.lines(panel["lines"], inner)] if panel.get("lines") else []
        blocks += [self._named(panel["parts"], inner)] if panel.get("parts") else []
        blocks += [self._apart(), self.lines(many(panel["foot"]), inner, align="CENTER")] if panel.get("foot") else []
        return self.rounded([(self.total, [Part(head, BAND, pad=radius), Part(joined(blocks))])], radius=radius, align=align)

    def _named(self, parts: list[list[str]], width: int) -> Block:
        """이름과 내용 두 칸."""
        names = [f"• {name}" for name, _ in parts]
        first = min(width // 3, round(max(text_width(name, self.em) for name in names) * 1.15) + self.em)
        rows, none, total = [], self._fill("", ""), 0
        for at, (name, (_, text)) in enumerate(zip(names, parts)):
            left, right = self.lines(name, first, align="LEFT", bold=True), self.lines(text, width - first)
            tall, pad = max(left.height, right.height) + mm(2), (0, 0, 0, mm(2) if at < len(parts) - 1 else 0)
            rows.append([cell(0, at, first, tall, left.xml, none, "TOP", pad=pad), cell(1, at, width - first, tall, right.xml, none, "TOP", pad=pad)])
            total += tall
        return self.stacked(rows, 2, width, total)

    def _sections(self, parts: list[list[str]], width: int, inset: int = 0) -> list[Block]:
        """굵은 머리와 글의 묶음들."""
        made = []
        for head, text in parts:
            body = self.lines(text, width - inset)
            shifted = self.stack([Row(body, pad=(inset, 0, 0, 0))], width) if inset else body
            made.append(joined([self.lines(head, width, align="LEFT", bold=True), shifted]))
        return made

    def _report(self, panel: dict, align: str) -> Block:
        shade, clip = mm(0.9), mm(2)
        paper = self.total - shade
        inner = paper - 2 * PAD
        blocks = [self.stack([Row(self._title(panel, inner)[0], "B", pad=(0, 0, ROOM, ROOM), width=0.3)], inner), self.space(ROOM)]
        blocks += [one for part in self._sections(panel.get("parts", []), inner, self.em) for one in (part, self._apart())]
        blocks = blocks[:-1] if panel.get("parts") and not {"lines", "table", "figure", "picture"} & set(panel) else blocks
        rest = {key: value for key, value in panel.items() if key in ("lines", "table", "figure", "picture")}
        body = joined([*blocks, *([self._content(rest, inner)] if rest else [])])
        wide = mm(11)
        clamp = [self.rect((paper // 2 - wide // 2, 0, wide, clip), LINE, 0.12, "#A0A0A0", ratio=20),
                 self.rect((paper // 2 - wide // 5, round(clip * 0.3), 2 * wide // 5, round(clip * 0.35)), LINE, 0.1, "#E0E0E0", ratio=50)]
        tall, none, back = body.height + ROOM, self._fill("", ""), self._fill("RB", BAND, line=FRAME)
        rows = [[cell(0, 0, paper, clip, self.group(clamp, clip).xml, self._fill("LRT"), "TOP"), self.plain(1, 0, shade, clip, none)],
                [cell(0, 1, paper, tall, body.xml, self._fill("LRB"), "TOP", pad=(PAD, PAD, 0, ROOM)), self.plain(1, 1, shade, tall, self._fill("R", BAND, line=FRAME))],
                [self.plain(0, 2, paper, shade, self._fill("LB", BAND, line=FRAME)), self.plain(1, 2, shade, shade, back)]]
        return self.stacked(rows, 2, self.total, clip + tall + shade, align)

    # 검색, 휴대폰
    def _search(self, panel: dict, align: str) -> Block:
        radius = mm(1.4)
        inner = self.total - 2 * radius
        dots = [self.rect((mm(0.4) + mm(2.2) * at, 0, mm(1.1), mm(1.1)), "", face=FRAME, ratio=50) for at in range(3)]
        body = joined([self.space(ROOM), self._query(panel["title"], inner), *self._found(panel["parts"], inner)])
        return self.rounded([(self.total, [Part(self.group(dots, mm(1.3)), BAND, "TOP"), Part(body)])], radius=radius, align=align)

    def _query(self, text: str, width: int) -> Block:
        """검색 칸: 검색어와 돋보기."""
        radius, lens = mm(1.5), mm(3.4)
        inner = width - 2 * radius
        words = self.lines(text, inner - lens, align="LEFT")
        ring = mm(2.1)
        glass = [self.stroke((round(ring * 0.85), round(ring * 0.85)), (mm(2.9), mm(2.9)), 0.4),
                 self.rect((0, 0, ring, ring), LINE, 0.3, "#FFFFFF", ratio=50)]
        tall, none = max(words.height, mm(3)), self._fill("", "")
        row = self.stacked([[cell(0, 0, inner - lens, tall, words.xml, none), cell(1, 0, lens, tall, self.group(glass, mm(3)).xml, none)]], 2, inner, tall)
        return self.rounded([(width, [Part(row)])], radius=radius)

    def _found(self, parts: list[list[str]], width: int) -> list[Block]:
        sections = self._sections(parts, width)
        rows = [Row(one, "B" if at < len(sections) - 1 else "", pad=(0, 0, ROOM, ROOM if at < len(sections) - 1 else 0)) for at, one in enumerate(sections)]
        return [self.stack(rows, width)]

    def _phone(self, panel: dict, align: str) -> Block:
        radius, back = mm(2.2), "#EFEFEF"
        width = min(self.total, mm(PHONE_WIDTH))
        screen = width - 2 * radius
        inner = screen - 2 * CELL_PAD
        mine, blocks, before = str(panel.get("me", "나")), [], None
        for who, text in panel["talk"]:
            own = str(who) == mine
            blocks.append(self.space(mm(0.9)))
            if not own and who != before:
                blocks.append(self.lines(str(who), inner, SMALL, "LEFT"))
            blocks.append(self._message(str(text), inner, own, back))
            before = who
        send = mm(2.6)
        entry = [self.rect((0, 0, inner, mm(3.6)), FRAME, face="#FFFFFF", ratio=50),
                 self.rect((inner - send - mm(0.6), mm(0.5), send, send), "", face="#B0B0B0", ratio=50)]
        blocks += [self.space(mm(1)), self.group(entry, mm(3.6))]
        head = self.lines(panel["title"], inner, align="CENTER", bold=True)
        pad = (CELL_PAD, CELL_PAD, mm(0.8), mm(0.8))
        body = self.stack([Row(head, "", "#C8C8C8", pad), Row(joined(blocks), "", back, (CELL_PAD, CELL_PAD, 0, mm(1)))], screen)
        slot = [self.rect((screen // 2 - mm(3.5), 0, mm(7), mm(0.6)), "", face="#C0C0C0", ratio=50),
                self.rect((screen // 2 + mm(4.5), 0, mm(0.6), mm(0.6)), "", face="#C0C0C0", ratio=50)]
        return self.rounded([(width, [Part(self.group(slot, mm(1.4)), DARK, "TOP"), Part(body, DARK)])], radius=radius, line=LINE,
                            align="CENTER" if width < self.total else align)

    def _message(self, text: str, width: int, own: bool, back: str) -> Block:
        """말풍선 하나. 한 줄에 들면 글 너비에 맞춘다."""
        radius = mm(1.2)
        most = round(width * BUBBLE_SHARE)
        wide = min(most, round(text_width(text, self.em) * 1.12) + self.em + 2 * radius)
        words = self.lines(text, wide - 2 * radius)
        return self.rounded([(wide, [Part(words, BAND if own else "#FFFFFF")])], radius=radius, line=FRAME, back=back, align="RIGHT" if own else "LEFT")

    # 게시판, 카드, 책
    def _pins(self, panel: dict, align: str) -> Block:
        """압정으로 꽂은 쪽지들. 두 장씩 한 줄에 놓고 같은 줄은 높이가 같다."""
        edge = mm(1.6)
        inner = self.total - 2 * edge - 2 * mm(1)
        gap = mm(1.8)
        blocks = self._title(panel, inner, True)
        parts = panel["parts"]
        for at in range(0, len(parts), 2):
            pair = parts[at:at + 2]
            each = (inner - gap * (len(pair) - 1)) // len(pair)
            notes = [self._note(head, text, each) for head, text in pair]
            tall, pins = max(one.height for one in notes) + ROOM, [self._pin(each - 2 * CELL_PAD) for _ in pair]
            rows = [[cell(2 * col, 0, each, pin.height, pin.xml, self._fill("LRT"), "TOP", pad=(CELL_PAD, CELL_PAD, 0, 0)) for col, pin in enumerate(pins)],
                    [cell(2 * col, 1, each, tall, one.xml, self._fill("LRB"), pad=(CELL_PAD, CELL_PAD, 0, PIN_ROOM)) for col, one in enumerate(notes)]]
            if len(pair) == 2:
                rows = [[row[0], self.plain(1, number, gap, high), row[1]] for number, (row, high) in enumerate(zip(rows, (pins[0].height, tall)))]
            blocks += [*([self.space(ROOM)] if blocks else []),
                       self.stacked(rows, 2 * len(pair) - 1, each * len(pair) + gap * (len(pair) - 1), pins[0].height + tall)]
        board = self.stack([Row(joined(blocks), "LRTB", "#E9E9E9", (mm(1), mm(1), ROOM, ROOM))], self.total - 2 * edge)
        return self.stack([Row(board, "LRTB", FRAME, (edge, edge, edge, edge))], self.total, align)

    def _note(self, head: str, text: str, width: int) -> Block:
        inner = width - 2 * CELL_PAD
        return joined([self.lines(head, inner, align="CENTER", bold=True), self.lines(text, inner)])

    def _pin(self, width: int) -> Block:
        """쪽지 위쪽 가운데의 압정."""
        pin, middle = mm(1.4), width // 2
        shapes = [self.rect((middle - pin // 2, mm(0.3), pin, pin), LINE, 0.1, "#707070", ratio=50),
                  self.rect((middle - pin // 5, mm(0.55), pin // 3, pin // 3), "", face="#E0E0E0", ratio=50)]
        return self.group(shapes, PIN_ROOM)

    def _cards(self, panel: dict, align: str) -> Block:
        """나란한 카드. 넷이면 두 장씩 두 줄로 놓는다."""
        parts, gap, radius = panel["parts"], mm(1.4), mm(1.1)
        count = 2 if len(parts) == 4 else len(parts)
        made = []
        for at in range(0, len(parts), count):
            each = (self.total - gap * (count - 1)) // count
            inner = each - 2 * radius
            boxes = [(each, [Part(self.lines(head, inner, align="CENTER", bold=True), BAND, pad=radius),
                             Part(self.lines(text, inner), top=radius)]) for head, text in parts[at:at + count]]
            made += ([self.space(gap)] if made else []) + [self.rounded(boxes, gap, radius, align=align)]
        return joined(made)

    def _book(self, panel: dict, align: str) -> Block:
        """펼친 책의 한쪽: 왼쪽 책등, 오른쪽과 아래에 겹친 쪽. 그림이 있으면 마지막 문단 옆에 놓는다."""
        spine, edge = mm(2.4), mm(0.8)
        page = self.total - spine - 2 * edge
        inner = page - 2 * PAD
        blocks = [self.lines(panel["side"], inner, SMALL, "RIGHT")] if panel.get("side") else []
        blocks += [*self._title(panel, inner), self.space(mm(0.8))] if panel.get("title") else []
        lines = panel["lines"]
        blocks += [self.lines(lines[:-1], inner, indent=True)] if "picture" in panel and len(lines) > 1 else []
        blocks += [self._beside(lines[-1], panel["picture"], inner)] if "picture" in panel else [self.lines(lines, inner, indent=True)]
        body = joined(blocks)
        tall, none = body.height + 2 * mm(1.4), self._fill("RTB", PALE, line=FRAME)
        rows = [[self.plain(0, 0, spine, tall, self._fill("LRTB", "#C4C4C4", width=0.2)),
                 cell(1, 0, page, tall, body.xml, self._fill("RTB", width=0.2), "TOP", pad=(PAD, PAD, mm(1.4), mm(1.4))),
                 self.plain(2, 0, edge, tall, none), self.plain(3, 0, edge, tall, none)],
                [self.plain(0, 1, self.total, edge, self._fill("LRB", PALE, width=0.2), (4, 1))]]
        return self.stacked(rows, 4, self.total, tall + edge, align)

    def _beside(self, text: str, picture: object, width: int) -> Block:
        """글과 그 오른쪽의 그림."""
        one = {"file": picture} if isinstance(picture, str) else dict(picture)
        gap, side = mm(1.6), min(width // 2, mm(float(one["width_mm"])) if "width_mm" in one else round(width * PICTURE_SHARE))
        left, right = self._pair(text, one, width - gap, side)
        while "width_mm" not in one and right.height > left.height and side > width * LEAST_PICTURE:
            side = round(side * 0.93)                       # 그림이 글보다 길면 글 길이에 맞춰 줄인다
            left, right = self._pair(text, one, width - gap, side)
        if right.height > left.height * 1.5:
            self.note("책 틀의 그림이 옆 글보다 많이 깁니다. picture의 width_mm를 줄이거나 마지막 문단을 늘려 주세요")
        tall, none = max(left.height, right.height), self._fill("", "")
        return self.stacked([[cell(0, 0, width - side - gap, tall, left.xml, none, "TOP"), self.plain(1, 0, gap, tall, none),
                              cell(2, 0, side, tall, right.xml, none)]], 3, width, tall)

    def _pair(self, text: str, picture: dict, width: int, side: int) -> tuple[Block, Block]:
        return (self.lines(text, width - side, indent=True),
                self._media_parts({"picture": {**picture, "width_mm": side / mm(1)}}, side)[0])


def drawn_panel(writer, panel: dict, stem, where: str, notes: list[str]) -> str:
    """자료 틀 문단. 너비와 자리는 자료 표와 같다. 누리집과 한 장짜리 카드는 fill_exam_grid.py가 그린다."""
    if not is_new(panel):
        return panel_part(writer, panel, stem, where)
    sheet = Sheet(writer.media, stem, where, notes)
    made = sheet.draw(panel)
    sheet.check_height(made.height, f"자료 틀({panel['kind']})")
    return made.xml

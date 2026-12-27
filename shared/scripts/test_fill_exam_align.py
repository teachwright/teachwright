"""틀과 장면의 글이 위아래 가운데에 있고 줄 간격·들여쓰기가 한 규칙인지 보는 시험.

글이 든 칸에서 위쪽 선(바탕이 바뀌는 곳도 선으로 본다)까지와 아래쪽 선까지의 빈 높이를 잰다. 한글은 문단 마지막 줄 아래의 줄 간격을
칸 높이에 넣지 않으므로(한글에서 확인), 칸의 여백과 빈 줄의 높이만 견주면 된다.
"""
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field

import pytest

from fill_exam_kit import LEAST_HEIGHT, mm
from fill_exam_sheet import PIXEL
from test_fill_exam_media import FORM, item
from test_fill_exam_scene import BOARD, EXPLAIN, LECTURE, PANELS, SAY, made, panel

pytestmark = pytest.mark.skipif(not FORM.exists(), reason="기본 원안지 양식이 없음")
HP, HH = "{http://www.hancom.co.kr/hwpml/2011/paragraph}", "{http://www.hancom.co.kr/hwpml/2011/head}"
SLACK = mm(0.35)                            # 눈에 띄지 않는 차이
SCENES = {"설명": EXPLAIN, "강연": LECTURE, "토의": {"kind": "토의", "say": SAY}, "스크린 토의": {"kind": "토의", "title": "주제 : [[(가)]]", "say": SAY},
          "틀 토의": {"kind": "토의", "board": BOARD, "say": SAY[:2]}}


LONG = "글이 늘어나도 위와 아래의 여백은 그대로 같아야 하고 낱말 사이도 고르게 남아야 한다. " * 3


def worded(kind: str, text: str) -> dict:
    """글만 든 틀. 글이 한 줄일 때와 여러 줄일 때를 본다."""
    parts = [["첫째", text], ["둘째", text]]
    named = {"title": "제목"}
    return {"kind": kind, **{"안내장": {**named, "parts": parts}, "보고서": {**named, "parts": parts}, "검색": {**named, "parts": parts},
                             "게시판": {**named, "parts": parts}, "카드": {"parts": parts}, "편지": {"to": "친구에게", "lines": [text], "from": "친구가"},
                             "휴대폰": {**named, "me": "나", "talk": [["수아", text], ["나", text]]}}.get(kind, {**named, "lines": [text]})}


@dataclass
class Cell:
    """표 칸 하나. up은 이 표를 담은 칸이고, first·last는 그 칸에서 맨 앞·맨 뒤의 것인가."""
    node: ET.Element
    look: tuple
    up: "Cell | None"
    first: bool
    last: bool
    table: list = field(default_factory=list)

    def at(self, tag: str, name: str) -> int:
        return int(self.node.find(f"{HP}{tag}").get(name))

    @property
    def rows(self) -> tuple[int, int]:
        return self.at("cellAddr", "rowAddr"), self.at("cellAddr", "rowAddr") + self.at("cellSpan", "rowSpan")

    def covers(self, col: int) -> bool:
        return self.at("cellAddr", "colAddr") <= col < self.at("cellAddr", "colAddr") + self.at("cellSpan", "colSpan")

    @property
    def empty(self) -> bool:
        return not any((one.text or "").strip() for one in self.node.iter(f"{HP}t")) and self.node.find(f".//{HP}container") is None


def looks(header: str) -> dict[str, tuple]:
    """칸 모양 번호 → (위 선, 아래 선, 바탕)."""
    made_ = {}
    for one in ET.fromstring(header).iter(f"{HH}borderFill"):
        lines = [one.find(f"{HH}{side}Border").get("type") != "NONE" for side in ("top", "bottom")]
        brush = next((part for part in one.iter() if part.tag.endswith("winBrush") or part.tag.endswith("}img")), None)
        face = "" if brush is None else brush.get("faceColor") or brush.get("binaryItemIDRef")
        made_[one.get("id")] = (*lines, face)
    return made_


def cells_of(node: ET.Element, shapes: dict, up: Cell | None = None):
    """node 바로 아래의 표들에 든 칸을 안쪽까지."""
    paragraphs = node.findall(f"{HP}subList/{HP}p") if up else node.findall(f"{HP}p")
    for number, paragraph in enumerate(paragraphs):
        for table in paragraph.findall(f"{HP}run/{HP}tbl"):
            cells = [Cell(one, shapes[one.get("borderFillIDRef")], up, number == 0, number == len(paragraphs) - 1) for one in table.iter(f"{HP}tc")
                     if one in [cell for row in table.findall(f"{HP}tr") for cell in row]]
            for one in cells:
                one.table = cells
                yield one
                yield from cells_of(one.node, shapes, one)


def gap(cell: Cell, down: bool) -> int | None:
    """글에서 선까지의 빈 높이. 다른 글이나 그림에 닿으면 None."""
    start = cell.at("cellAddr", "colAddr")
    found = [_gap(cell, down, col) for col in range(start, start + cell.at("cellSpan", "colSpan"))]
    return None if None in found else min(found)


def _gap(cell: Cell, down: bool, col: int) -> int | None:
    total, line = cell.at("cellMargin", "bottom" if down else "top"), 1 if down else 0
    while True:
        if cell.look[line]:
            return total
        edge = cell.rows[1] if down else cell.rows[0] - 1
        near = next((one for one in cell.table if one.covers(col) and one.rows[0] <= edge < one.rows[1]), None)
        if near is None:
            if cell.up is None:
                return total
            if not (cell.last if down else cell.first):
                return None
            if (cell.look[2] or cell.up.look[2]) != cell.up.look[2]:
                return total                    # 안쪽 표의 바탕이 끝나는 곳
            cell, col = cell.up, cell.up.at("cellAddr", "colAddr")
            total += cell.at("cellMargin", "bottom" if down else "top")
            continue
        if near.look[1 - line] or (near.look[2] or "#FFFFFF") != (cell.look[2] or "#FFFFFF"):
            return total
        if near.node.find(f".//{HP}container") is not None:
            return total or max(int(one.get("height")) for one in near.node.iter(f"{HP}sz"))     # 집게·받침은 그 끝까지, 압정은 그 칸까지 빈 높이로 본다
        if not near.empty:
            return None
        total, cell = total + near.at("cellSz", "height"), near


def words(cell: Cell) -> list[str]:
    return ["".join(one.text or "" for one in paragraph.findall(f"{HP}run/{HP}t")).strip() for paragraph in cell.node.findall(f"{HP}subList/{HP}p")]


def uneven(xml: str, header: str) -> tuple[list[str], int]:
    """(위아래 여백이 다른 칸의 글, 견준 칸 수). 양식의 표는 보지 않는다."""
    found, seen, waiting = [], 0, []
    for cell in cells_of(ET.fromstring(xml), looks(header)):
        said = words(cell)
        if cell.node.get("editable") != "0" or cell.at("cellSz", "height") > 60000 or not said or not said[0] or not said[-1] or not ours(cell):
            continue
        above, below = gap(cell, False), gap(cell, True)
        if above is not None and below is None:
            waiting.append((above, said[0]))        # 여러 칸으로 이어지는 글의 첫 칸
        if below is None or (above is None and not waiting):
            continue
        above, first = (above, said[0]) if above is not None else waiting.pop()
        seen += 1
        if abs(above - below) > SLACK:
            found.append(f"{first[:12]}: 위 {above / mm(1):.1f} 아래 {below / mm(1):.1f}mm")
    return found, seen


def ours(cell: Cell) -> bool:
    return cell.node.get("hasMargin") == "1" and any(one.at("cellSz", "height") <= LEAST_HEIGHT or one.at("cellSz", "height") == 1000 for one in cell.table)


@pytest.mark.parametrize("text", ["짧은 글이다.", LONG], ids=["한 줄", "여러 줄"])
@pytest.mark.parametrize("kind", PANELS)
def test_words_in_a_frame_stand_in_the_middle(tmp_path, kind, text):
    xml, header = made(tmp_path, item(panel=worded(kind, text)))[:2]
    found, seen = uneven(xml, header)
    assert seen and not found, found


@pytest.mark.parametrize("kind", PANELS)
def test_frames_with_tables_and_pictures_are_even(tmp_path, kind):
    xml, header = made(tmp_path, item(panel=panel(kind)))[:2]
    assert not uneven(xml, header)[0]


@pytest.mark.parametrize("name", SCENES)
def test_words_in_a_scene_stand_in_the_middle(tmp_path, name):
    xml, header = made(tmp_path, item(scene=SCENES[name]))[:2]
    found, seen = uneven(xml, header)
    assert seen and not found, found


def test_letter_lines_keep_step_with_the_rules(tmp_path):
    """글줄 간격이 줄 무늬 간격과 같고, 첫 글줄이 두 줄 사이 가운데에서 시작한다."""
    xml, header, *_ = made(tmp_path, item(panel=worded("편지", LONG)))
    ruled = next(cell for cell in cells_of(ET.fromstring(xml), looks(header)) if words(cell)[0] == "친구에게")
    shape = ruled.node.find(f"{HP}subList/{HP}p").get("paraPrIDRef")
    spacing = int(re.search(rf'<hh:paraPr id="{shape}".*?lineSpacing type="PERCENT" value="(\d+)"', header, re.S)[1])
    assert spacing * 10 % PIXEL == 0
    assert ruled.at("cellMargin", "top") == ruled.at("cellMargin", "bottom") == (spacing * 10 - 1000) // 2


def test_words_in_frames_and_bubbles_are_never_stretched(tmp_path):
    """좁은 칸의 양쪽 정렬은 낱말 사이를 줄마다 다르게 벌린다. 줄 간격은 양식의 문두와 같다."""
    items = [item(panel=worded(kind, LONG)) for kind in PANELS if kind != "편지"] + [item(scene=one) for one in SCENES.values()]
    for number, one in enumerate(items):
        folder = tmp_path / str(number)
        folder.mkdir()
        xml, header = made(folder, one)[:2]
        for cell in cells_of(ET.fromstring(xml), looks(header)):
            for paragraph in cell.node.findall(f"{HP}subList/{HP}p") if cell.node.get("editable") == "0" and ours(cell) else []:
                if not any((part.text or "").strip() for part in paragraph.findall(f"{HP}run/{HP}t")):
                    continue
                shape = re.search(rf'<hh:paraPr id="{paragraph.get("paraPrIDRef")}".*?</hh:paraPr>', header, re.S)[0]
                assert 'horizontal="JUSTIFY"' not in shape
                assert 'type="PERCENT" value="160"' in shape

"""fill_exam의 그래프(graph) 시험. 만든 hwpx의 눈금 숫자 자리로 막대와 점을 값으로 되돌려 견준다. 자료는 모두 가상이다."""
import copy
import itertools
import re
import zipfile
from html import unescape
from pathlib import Path
from types import SimpleNamespace

import pytest

from fill_exam import fill_exam
from fill_exam_checks import letter_case_notes
from fill_exam_clues import _shown_text
from fill_exam_graph import _flat_bars, MM, check_graph, draw, read_table, text_room
from fill_exam_key import basis_of
from fill_exam_pairs import _digest
from fill_exam_reason import direction_notes
from fill_hwpx import FillError
from make_hwpx_check import validate_package

FORM = Path(__file__).resolve().parents[2] / "skills" / "assessment-items" / "assets" / "exam_form.hwpx"
pytestmark = pytest.mark.skipif(not FORM.exists(), reason="기본 원안지 양식이 없음")
ROOM = round(110 * MM)
OLD_CODE = "6CF"          # 그래프 칸이 생기기 전에 센 값. 바뀌면 옛 지시에 적은 판단을 모두 다시 적어야 한다
OLD_NOTE_CODES = ["B267", "B2B5"]
NEAR = 0.006                      # 축 길이에 견준 어긋남. 자리는 1/7200인치로 반올림된다

BAR = {"kind": "막대", "x": {"name": "학급", "items": ["1반", "2반", "3반"]}, "y": {"name": "읽은 책 수", "unit": "권"},
       "series": [{"name": "1학기", "values": [24, 30, 15]}, {"name": "2학기", "values": [32, 18, 36]}]}
LINE = {"kind": "꺾은선", "x": {"name": "시간", "unit": "분", "items": ["0", "2", "4", "6"]}, "y": {"name": "물의 온도", "unit": "℃"},
        "series": [{"name": "컵 A", "values": [80, 62, 50, 42]}, {"name": "컵 B", "values": [80, 72, 65, 59]}]}
DOTS = {"kind": "산점도", "x": {"name": "운동 시간", "unit": "분"}, "y": {"name": "수면 시간", "unit": "시간"},
        "series": [{"name": "1학년", "points": [[5, 5.2], [20, 6.6], [55, 8]]}, {"name": "2학년", "points": [[8, 7.4], [52, 6.7]]}]}


def changed(graph: dict, **parts) -> dict:
    """graph의 한 겹 안쪽까지 바꾼 새 지시. x={"min": 0}은 x에 더한다."""
    made = copy.deepcopy(graph)
    for key, value in parts.items():
        made[key] = {**made[key], **value} if isinstance(value, dict) else value
    return made


def item(**extra) -> dict:
    return {"type": "combo_table", "layout": "5x1", "stem": "다음 자료에 대한 설명으로 옳은 것은?", "points": 3,
            "choices": ["가", "나나", "다다다", "라라라라", "마마마마마"], "order_by": "길이", "answer": 3, **extra}


def section(path: Path) -> str:
    with zipfile.ZipFile(path) as archive:
        return archive.read("Contents/section0.xml").decode("utf-8")


def shapes(xml: str) -> list[SimpleNamespace]:
    """묶음 속 도형들. 자리와 크기는 묶음 왼쪽 위 기준이다."""
    group = re.search(r"<hp:container .*?</hp:container>", xml, re.S).group(0)
    found = []
    for tag, body in re.findall(r"<hp:(line|rect|ellipse) (.*?)</hp:\1>", group, re.S):
        x, y = map(int, re.search(r'<hp:offset x="(-?\d+)" y="(-?\d+)"', body).groups())
        w, h = map(int, re.search(r'<hp:orgSz width="(\d+)" height="(\d+)"', body).groups())
        text = re.search(r"<hp:t>(.*?)</hp:t>", body)
        look = re.search(r'faceColor="(#\w+)"(?: hatchColor="#\w+" hatchStyle="(\w+)")?', body)
        style = re.search(r'<hp:lineShape color="(#\w+)" width="(\d+)" style="(\w+)"', body).groups()
        found.append(SimpleNamespace(tag=tag, x=x, y=y, w=w, h=h, text=unescape(text[1]) if text else None, look=look.groups() if look else None,
                                     line=style, ends=re.findall(r'<hc:(?:startPt|endPt) x="(\d+)" y="(\d+)"', body)))
    return found


def made(tmp_path: Path, graph: dict, **extra) -> tuple[list[SimpleNamespace], str]:
    out = tmp_path / "out.hwpx"
    fill_exam(FORM, {"items": [item(graph=graph, **extra)]}, out)
    assert validate_package(out) == []
    xml = section(out)
    return shapes(xml), xml


def loose_shapes(xml: str) -> list[str]:
    """한글에서 개체 풀기를 하면 멈추는 도형. 묶음 속 도형은 크기와 회전 행렬이 두 벌(도형 것, 묶음 것)이어야 풀린다."""
    inside = re.findall(r'<hp:\w+ [^>]*groupLevel="1".*?</hp:renderingInfo>', xml, re.S)
    assert inside
    return [one for one in inside if re.findall(r"<hc:(\w+Matrix) ", one) != ["transMatrix", *["scaMatrix", "rotMatrix"] * 2]]


@pytest.mark.parametrize("graph", [BAR, LINE, DOTS])
def test_the_graph_can_be_ungrouped_in_hangul(tmp_path, graph):
    _, xml = made(tmp_path, graph)
    assert loose_shapes(xml) == [] and loose_places(xml) == []


def loose_places(xml: str) -> list[str]:
    """글 앞에 띄운 묶음(풀어도 조각이 제자리) 바로 뒤에, 높이가 같은 네모가 글자처럼 놓여 자리를 잡고 있는지 본다. 어긋난 묶음을 돌려준다."""
    groups = re.findall(r'<hp:container (.*?)</hp:container>(<hp:rect .*?</hp:rect>)?', xml, re.S)
    assert groups

    def height(part: str) -> str:
        return re.findall(r'<hp:sz [^>]*?height="(\d+)"', part)[-1]
    return [group for group, holder in groups if not (
        'textWrap="IN_FRONT_OF_TEXT"' in group and re.findall(r'treatAsChar="(\d)"', group)[-1] == "0"
        and holder and 'treatAsChar="1"' in holder and 'style="NONE"' in holder and height(group) == height(holder))]


def is_number(text: str | None) -> bool:
    return bool(re.fullmatch(r"-?\d+(?:\.\d+)?", text or ""))


def scale(texts: list[SimpleNamespace], upright: bool):
    """눈금 숫자의 가운데 자리로 (자리 → 값) 함수를 만든다. 눈금 사이가 고른지도 본다."""
    at = sorted((one.y + one.h / 2, float(one.text)) if upright else (one.x + one.w / 2, float(one.text)) for one in texts)
    slopes = [(b[1] - a[1]) / (b[0] - a[0]) for a, b in zip(at, at[1:])]
    assert slopes and max(slopes) - min(slopes) < abs(slopes[0]) * 0.01
    slope = (at[-1][1] - at[0][1]) / (at[-1][0] - at[0][0])
    return (lambda place: at[0][1] + (place - at[0][0]) * slope), abs(at[-1][1] - at[0][1])


def value_scale(found: list[SimpleNamespace]):
    """세로축 숫자: 오른쪽 끝을 맞춘 숫자들."""
    numbers = [one for one in found if is_number(one.text)]
    right = min(one.x + one.w for one in numbers)
    return scale([one for one in numbers if one.x + one.w == right], True)


def bars(found: list[SimpleNamespace]) -> list[SimpleNamespace]:
    """범례의 네모를 뺀 막대들. 범례는 글 바로 왼쪽에 있다."""
    names = [one for one in found if one.text]
    return [one for one in found if one.tag == "rect" and one.look and one.text is None and not any(
        0 <= name.x - (one.x + one.w) < 3 * MM and name.y <= one.y and one.y + one.h <= name.y + name.h for name in names)]


# ---------------------------------------------------------------- 값과 자리

@pytest.mark.parametrize("values", [
    [[24, 30, 15], [32, 18, 36]],
    [[-5, 3, 12], [8, -11, 0.5]],
    [[-3, -8, -1.5], [-2, -6, -4]],
    [[0.12, 0.35, 0.07], [0.2, 0.31, 0.4]],
    [[12000, 34500, 8000], [5000, 21000, 40000]],
])
def test_bar_height_matches_the_value(tmp_path, values):
    graph = changed(BAR, series=[{"name": "1학기", "values": values[0]}, {"name": "2학기", "values": values[1]}])
    found, _ = made(tmp_path, graph)
    value_at, span = value_scale(found)
    drawn = sorted(bars(found), key=lambda one: one.x)
    wanted = [value for pair in zip(*values) for value in pair]
    assert len(drawn) == 6
    for bar, value in zip(drawn, wanted):
        top, bottom = value_at(bar.y), value_at(bar.y + bar.h)
        assert max(top, 0) == pytest.approx(max(value, 0), abs=span * NEAR)
        assert min(bottom, 0) == pytest.approx(min(value, 0), abs=span * NEAR)
        assert (bottom if value > 0 else top) == pytest.approx(0, abs=span * NEAR)        # 막대는 0에서 시작한다


def test_line_points_sit_on_their_values_above_their_labels(tmp_path):
    found, _ = made(tmp_path, LINE)
    value_at, span = value_scale(found)
    labels = {one.text: one.x + one.w / 2 for one in found if one.text in ("2", "4", "6")}
    filled = [one for one in found if one.tag == "ellipse" and one.look[0] == "#000000"]
    points = sorted((one.x + one.w / 2, value_at(one.y + one.h / 2)) for one in filled)
    points = [point for point in points if point[0] <= max(labels.values()) + 10]                    # 범례의 점은 뺀다
    assert [value for _, value in points] == pytest.approx([80, 62, 50, 42], abs=span * NEAR)
    assert [x for x, _ in points][1:] == pytest.approx([labels["2"], labels["4"], labels["6"]], abs=3)


def test_line_segments_join_the_points(tmp_path):
    found, _ = made(tmp_path, changed(LINE, series=[{"name": "컵 A", "values": [80, 20, 60, 10]}]))
    value_at, span = value_scale(found)
    joined = []
    for one in (one for one in found if one.tag == "line" and one.w > 5 and one.h > 5):
        joined.append([value_at(one.y + int(y)) for _, y in sorted(one.ends, key=lambda end: int(end[0]))])
    assert sorted(joined) == [pytest.approx(pair, abs=span * NEAR) for pair in sorted([[80, 20], [20, 60], [60, 10]])]


@pytest.mark.parametrize("points", [[[5, 5.2], [20, 6.6], [55, 8]], [[-4, 0.25], [0, -0.5], [6, 1.75]]])
@pytest.mark.parametrize("kind", ["산점도", "꺾은선"])
def test_points_sit_on_both_values(tmp_path, kind, points):
    found, _ = made(tmp_path, changed(DOTS, kind=kind, series=[{"name": "", "points": points}]))
    value_at, span = value_scale(found)
    numbers = [one for one in found if is_number(one.text)]
    bottom = max(one.y for one in numbers)
    across, wide = scale([one for one in numbers if one.y == bottom], False)
    drawn = sorted((across(one.x + one.w / 2), value_at(one.y + one.h / 2)) for one in found if one.tag == "ellipse")
    assert [x for x, _ in drawn] == pytest.approx([x for x, _ in points], abs=wide * NEAR)
    assert [y for _, y in drawn] == pytest.approx([y for _, y in points], abs=span * NEAR)


def test_grid_lines_run_through_the_tick_numbers(tmp_path):
    found, _ = made(tmp_path, changed(BAR, y={"min": 0, "max": 40, "step": 10}))
    ticks = {one.text: one.y + one.h / 2 for one in found if is_number(one.text)}
    assert set(ticks) == {"0", "10", "20", "30", "40"}
    level = [one.y for one in found if one.tag == "line" and one.h <= 1 and one.w > 30 * MM]
    for place in ticks.values():
        assert min(abs(place - y) for y in level) <= 2


def test_drawing_fills_its_group_so_hancom_does_not_stretch_it(tmp_path):
    found, xml = made(tmp_path, BAR)
    width, height = map(int, re.search(r'<hp:container .*?<hp:orgSz width="(\d+)" height="(\d+)"', xml, re.S).groups())
    assert min(one.x for one in found) == 0 and min(one.y for one in found) == 0
    assert max(one.x + one.w for one in found) == width and max(one.y + one.h for one in found) == height


# ---------------------------------------------------------------- 겹침과 너비

LONG = [f"{name} 이용 학생" for name in ("도보", "자전거", "시내버스", "지하철", "승용차")]
CROWDED = {
    "기본": BAR, "꺾은선": LINE, "산점도": DOTS,
    "항목 열둘": changed(BAR, x={"items": [f"{n}월" for n in range(1, 13)]}, series=[{"name": "강수량", "values": [20 + 9 * n for n in range(12)]}]),
    "긴 항목 이름": changed(BAR, x={"items": LONG}, series=[{"name": "남", "values": [3, 8, 5, 9, 2]}, {"name": "여", "values": [4, 6, 7, 3, 1]}]),
    "긴 범례": changed(LINE, series=[{"name": f"{n}번째 실험에서 뚜껑을 덮지 않은 컵", "values": [n, 8, 5, 9]} for n in range(1, 5)]),
    "음수와 소수": changed(BAR, y={"name": "기온 변화", "unit": "℃"}, series=[{"name": "가", "values": [-1.25, 0.5, 2.75]}]),
    "큰 수": changed(DOTS, x={"min": 0, "max": 50000, "step": 10000}, series=[{"name": "", "points": [[12000, 1234567], [48000, 7654321]]}]),
    "한 글자": changed(BAR, x={"items": list("가나다라마")}, y={"min": 0, "max": 5, "step": 1}, series=[{"name": "갑", "values": [1, 2, 3, 4, 5]}, {"name": "을", "values": [2, 1, 4, 3, 5]}]),
    "계열 넷": changed(BAR, series=[{"name": f"{n}학년", "values": [n, 2 * n, 9 - n]} for n in range(1, 5)]),
}


def ink(mark) -> tuple[int, int, int, int]:
    """글상자에서 글이 실제로 차지하는 자리. 짧은 글의 상자는 글보다 넓고, 상자끼리는 투명해서 겹쳐도 된다."""
    x, y, width, height = mark.frame
    if not mark.text:
        return mark.frame
    used = min(width, text_room(mark.text))
    return round(x + (width - used) * {"LEFT": 0, "CENTER": 0.5, "RIGHT": 1}[mark.align]), y, used, height


@pytest.mark.parametrize("name", CROWDED)
@pytest.mark.parametrize("room", [round(95 * MM), ROOM])
def test_words_never_touch_each_other_or_leave_the_drawing(name, room):
    check_graph(CROWDED[name], "문항 1")
    drawing = draw(CROWDED[name], room, "문항 1")
    assert drawing.width <= room
    for one in drawing.marks:
        x, y, w, h = one.frame
        assert x >= 0 and y >= 0 and x + w <= drawing.width + 1 and y + h <= drawing.height + 1
    words = [one for one in drawing.marks if one.text]
    for one in words:
        assert text_room(one.text) <= one.frame[2] + 1, one.text                # 칸보다 긴 글은 한글에서 잘린다
        assert one.frame[2] >= 5 * MM, one.text                                 # 5mm보다 좁은 글상자는 한글이 글을 옆으로 밀어 자른다 (실측)
    for a, b in itertools.combinations(words, 2):
        (ax, ay, aw, ah), (bx, by, bw, bh) = ink(a), ink(b)
        assert ax + aw <= bx + 1 or bx + bw <= ax + 1 or ay + ah <= by + 1 or by + bh <= ay + 1, (a.text, b.text)
    data = [one for one in drawing.marks if one.role == "자료"]
    for mark, word in itertools.product(data, words):
        (ax, ay, aw, ah), (bx, by, bw, bh) = mark.frame, ink(word)
        assert ax + aw <= bx + 1 or bx + bw <= ax + 1 or ay + ah <= by + 1 or by + bh <= ay + 1, word.text


def test_a_narrow_column_keeps_the_drawing_inside():
    assert draw(changed(BAR, width_mm=180), ROOM, "문항 1").width <= ROOM
    assert draw(changed(BAR, width_mm=70), ROOM, "문항 1").width == round(70 * MM)


@pytest.mark.parametrize("graph, told", [
    (changed(BAR, x={"items": [f"{n}번 관측 지점" for n in range(20)]}, series=[{"name": "", "values": list(range(20))}]), "항목"),
    (changed(BAR, y={"name": "아주 긴 이름 " * 12}), "이름"),
    (changed(LINE, series=[{"name": "아주 긴 계열 이름 " * 12, "values": [1, 2, 3, 4]}]), "계열"),
    (changed(DOTS, x={"min": 0, "max": 100000, "step": 10000}, width_mm=60), "눈금"),
])
def test_what_cannot_fit_is_refused_with_the_reason(graph, told):
    check_graph(graph, "문항 1")
    with pytest.raises(FillError, match=told):
        draw(graph, ROOM, "문항 1")


# ---------------------------------------------------------------- 흑백

@pytest.mark.parametrize("count", [2, 3, 4])
def test_series_differ_without_color(count):
    values = {"막대": BAR, "꺾은선": LINE}
    for kind, base in values.items():
        size = len(base["x"]["items"])
        drawing = draw(changed(base, series=[{"name": f"{n}번", "values": [n + 1] * size} for n in range(count)]), ROOM, "문항 1")
        for one in drawing.marks:
            for color in filter(None, (one.color, one.fill)):
                assert color[1:3] == color[3:5] == color[5:7]
        styles = [one.style for one in drawing.marks if one.role == "범례" and one.kind == "line"]
        assert len(set(styles)) == min(len(styles), 3)
        looks = {one.look for one in drawing.marks if one.role == "자료" and one.kind in ("rect", "ellipse")}
        assert len(looks) == count, kind
        assert looks == {one.look for one in drawing.marks if one.role == "범례" and one.kind in ("rect", "ellipse") and not one.text}


def test_a_named_single_series_gets_a_legend_and_an_unnamed_one_does_not():
    named = draw(changed(BAR, series=[{"name": "1학기", "values": [1, 2, 3]}]), ROOM, "문항 1")
    bare = draw(changed(BAR, series=[{"values": [1, 2, 3]}]), ROOM, "문항 1")
    assert [one.text for one in named.marks if one.role == "범례" and one.text] == ["1학기"]
    assert not [one for one in bare.marks if one.role == "범례"]


# ---------------------------------------------------------------- 거절

@pytest.mark.parametrize("graph, told", [
    ("그래프", "꼴"),
    (changed(BAR, kind="원"), "막대"),
    (changed(BAR, color="red"), "color"),
    ({key: value for key, value in BAR.items() if key != "y"}, "y"),
    (changed(BAR, y={"name": " "}), "이름"),
    ({**BAR, "y": {"name": "책 수"}}, "unit"),
    (changed(BAR, x={"items": []}), "items"),
    (changed(BAR, x={"items": ["1반", "1반", "3반"]}), "두 번"),
    (changed(BAR, x={"min": 0}), "min"),
    (changed(BAR, series=[]), "series"),
    (changed(BAR, series=[{"name": "가", "values": [1, 2]}]), "2개.*3개"),
    (changed(BAR, series=[{"name": "가", "values": [1, None, 3]}]), "가.*2반.*빠"),
    (changed(BAR, series=[{"name": "가", "values": [1, "2", 3]}]), "수"),
    (changed(BAR, series=[{"name": "가", "values": [1, True, 3]}]), "수"),
    (changed(BAR, series=[{"name": "가", "values": [1, float("nan"), 3]}]), "수"),
    (changed(BAR, series=[{"name": "가", "points": [[1, 2]]}]), "values"),
    (changed(BAR, series=[{"name": "가", "values": [1, 2, 3]}, {"name": "가", "values": [1, 2, 3]}]), "가"),
    (changed(BAR, series=[{"name": "가", "values": [1, 2, 3]}, {"values": [1, 2, 3]}]), "name"),
    (changed(BAR, series=[{"name": str(n), "values": [1, 2, 3]} for n in range(5)]), "4개"),
    (changed(BAR, y={"min": 0, "max": 30, "step": 10}), "2학기.*1반.*32"),
    (changed(BAR, y={"min": 10, "max": 40, "step": 10}), "0"),
    (changed(BAR, y={"min": -5, "max": 45, "step": 10}), "0"),
    (changed(BAR, y={"max": 40}), "min, max, step"),
    (changed(BAR, y={"min": 0, "max": 40, "step": 15}), "나누어"),
    (changed(BAR, y={"min": 0, "max": 40, "step": 0}), "step"),
    (changed(BAR, y={"min": 40, "max": 0, "step": 10}), "max"),
    (changed(BAR, y={"min": 0, "max": 40, "step": 1}), "눈금"),
    (changed(DOTS, series=[{"name": "가", "points": []}]), "points"),
    (changed(DOTS, series=[{"name": "가", "points": [[1, 2], [3]]}]), "2번째"),
    (changed(DOTS, series=[{"name": "가", "points": [[1, 2], [3, None]]}]), "2번째.*빠"),
    (changed(DOTS, x={"min": 0, "max": 50, "step": 10}), "55"),
    (changed(DOTS, series=[{"name": "가", "values": [1, 2]}]), "points"),
    (changed(DOTS, kind="꺾은선", series=[{"name": "가", "points": [[5, 1], [3, 2]]}]), "차례"),
    (changed(LINE, x={"items": ["0", "2", "4", "10"]}), "간격"),
    (changed(LINE, series=[{"name": "가", "values": [1]}], x={"items": ["0"]}), "둘"),
    (changed(BAR, width_mm=10), "width_mm"),
    (changed(BAR, caption=3.5j), "caption"),
    (changed(BAR, y={"name": "{{x}}"}), "수식"),
    (changed(BAR, y={"name": "**책** 수"}), "꾸밈"),
    (changed(BAR, x={"items": ["1\x01반", "2반", "3반"]}), "x의 items.*쓸 수 없는 글자"),
    (changed(BAR, x={"items": ["1\ud800반", "2반", "3반"]}), "x의 items.*쓸 수 없는 글자"),
    (changed(BAR, y={"unit": ["권"]}), "unit.*글"),
    (changed(BAR, series=[{"name": "가", "values": [1, 10 ** 400, 3]}]), "단위"),
    (changed(DOTS, series=[{"name": "가", "points": [[1, 1e30], [2, 1e30]]}]), "단위"),
    (changed(DOTS, series=[{"name": "가", "points": [[1, 1.23456789012345], [2, 3]]}]), "자리"),
    (changed(BAR, y={"min": 0, "max": 10 ** 400, "step": 10 ** 399}), "단위"),
    (changed(BAR, x={"items": [10 ** 400, 2, 3]}), "items"),
    (changed(BAR, width_mm=10 ** 400), "width_mm"),
    (changed(BAR, y={"min": 0, "max": 44, "step": 4}), "눈금"),
    (changed(LINE, x={"items": ["0", "1,000", "10,000", "20,000"]}), "간격"),
    (changed(LINE, x={"items": ["제1회", "제2회", "제10회", "제20회"]}), "간격"),
    (changed(LINE, x={"items": ["−10", "0", "5", "40"]}), "간격"),
])
def test_wrong_graphs_are_refused_with_the_reason(tmp_path, graph, told):
    with pytest.raises(FillError, match=told) as caught:
        fill_exam(FORM, {"items": [item(graph=graph)]}, tmp_path / "out.hwpx")
    assert "문항 1" in str(caught.value) and not (tmp_path / "out.hwpx").exists()


@pytest.mark.parametrize("kind", [{"type": "written", "stem": "까닭을 쓰시오.", "points": 5}])
def test_written_items_do_not_take_a_graph(tmp_path, kind):
    with pytest.raises(FillError, match="graph"):
        fill_exam(FORM, {"items": [item(), {**kind, "graph": BAR}]}, tmp_path / "out.hwpx")


# ---------------------------------------------------------------- 시험지 속 자리

def test_graph_goes_between_the_stem_and_the_box_with_its_caption(tmp_path):
    _, xml = made(tmp_path, {**BAR, "caption": "<그림> 학급별 읽은 책 수"}, box=["자료 상자 글"])
    places = [xml.index(text) for text in ("다음 자료에 대한", "<hp:container ", "학급별 읽은 책 수</hp:t>", "자료 상자 글", "마마마마마")]
    assert places == sorted(places)


def test_two_graphs_have_their_own_ids(tmp_path):
    out = tmp_path / "out.hwpx"
    fill_exam(FORM, {"items": [item(graph=BAR), item(stem="다음에서 옳은 것은?", graph=DOTS)]}, out, True)
    ids = re.findall(r'<hp:(?:container|rect|line|ellipse|tbl|pic) id="[^"]+"[^>]*? instid="(\d+)"', section(out))
    assert section(out).count("<hp:container ") == 2 and len(ids) == len(set(ids))


def test_points_hidden_under_another_series_are_told(tmp_path):
    graph = changed(DOTS, series=[{"name": "가", "points": [[1, 2], [3, 4]]}, {"name": "나", "points": [[3, 4], [5, 6]]}])
    result = fill_exam(FORM, {"items": [item(graph=graph)]}, tmp_path / "out.hwpx")
    assert any("(3, 4)" in note and "겹" in note for note in result.notes)


# ---------------------------------------------------------------- 자료 이름 읽기와 옛 지시

def test_choices_follow_the_order_of_the_graph():
    one = item(graph=BAR, choices=["3반", "1반", "2반"], answer=1)
    one.pop("order_by")
    with_table = {**one, "table": {"head": ["학급", "1학기", "2학기"], "rows": [["1반", "24", "32"], ["2반", "30", "18"], ["3반", "15", "36"]]}}
    with_table.pop("graph")
    assert basis_of(one).keys == basis_of(with_table).keys


def test_read_table_joins_the_table_and_the_graph():
    table = {"head": ["구분", "값"], "rows": [["가", "1"]]}
    assert read_table({"table": table}) is table and read_table({}) == {} and read_table({"table": "글"}) == {}
    assert read_table({"graph": BAR})["rows"][0] == ["1반", "24", "32"]
    assert read_table({"graph": DOTS})["head"][1:] == ["1학년", "2학년"]
    both = read_table({"table": table, "graph": BAR})
    assert both["rows"][0] == ["가", "1"] and ["3반", "15", "36"] in both["rows"]


def test_the_code_of_an_item_changes_with_the_graph_only():
    assert _digest(item(graph=BAR)) != _digest(item(graph=changed(BAR, series=[{"name": "1학기", "values": [1, 2, 3]}])))
    assert "읽은 책 수" in _shown_text(item(graph=BAR))
    assert _digest(item()) == OLD_CODE


def test_judged_codes_of_items_without_a_graph_stay_the_same():
    """알림의 표시는 문항 글로 만든다. 그래프 칸 때문에 바뀌면 옛 지시에 적어 둔 판단이 모두 무효가 된다."""
    turned = item(choices=["왼쪽으로 이동한다.", "두 극을 바꾸면 처음과 반대 방향으로 이동한다.", "이동하지 않는다."], box=["전기장을 걸어 주면 보라색이 (+)극 쪽으로 이동한다."])
    twins = item(choices=["mg", "Mg", "MG"], box=["원소 이름을 규칙에 따라 기호로 나타낸다."])
    codes = [note.code for note in direction_notes([("문항 1", turned)]) + letter_case_notes([("문항 1", twins)])]
    assert codes == OLD_NOTE_CODES


def test_an_item_without_a_graph_gets_no_drawing(tmp_path):
    out = tmp_path / "out.hwpx"
    result = fill_exam(FORM, {"items": [item()]}, out)
    assert "<hp:container" not in section(out)
    assert not any("그래프" in note for note in result.notes)


# ---------------------------------------------------------------- 검토에서 나온 것 (2026-12-27)

@pytest.mark.parametrize("graph", [
    changed(DOTS, x={"min": 1100000, "max": 1500000, "step": 200000}, series=[{"name": "", "points": [[1200000, 2], [1400000, 4]]}]),
    changed(DOTS, x={"min": -50000000, "max": 50000000, "step": 50000000}, series=[{"name": "", "points": [[-20000000, 2], [1, 4]]}]),
])
def test_a_long_first_number_stays_inside_the_drawing(graph):
    assert min(one.frame[0] for one in draw(graph, ROOM, "문항 1").marks) >= 0


@pytest.mark.parametrize("graph, told", [
    (changed(DOTS, series=[{"name": "", "points": [[1, 2], [3, 4], [1, 2]]}]), "(1, 2)"),
    (changed(DOTS, x={"min": 0, "max": 100, "step": 20}, series=[{"name": "가", "points": [[3, 4]]}, {"name": "나", "points": [[3.01, 4]]}]), "(3, 4)"),
    (changed(LINE, series=[{"name": "컵 A", "values": [80, 62, 50, 42]}, {"name": "컵 B", "values": [80, 62, 50, 42]}]), "컵 A"),
])
def test_data_hidden_under_other_data_is_told(tmp_path, graph, told):
    notes = fill_exam(FORM, {"items": [item(graph=graph)]}, tmp_path / "out.hwpx").notes
    assert any("겹" in note and told in note for note in notes)


def test_lines_that_only_meet_are_not_told(tmp_path):
    assert not any("겹" in note for note in fill_exam(FORM, {"items": [item(graph=LINE)]}, tmp_path / "out.hwpx").notes)


@pytest.mark.parametrize("items, told", [(["3월 1일", "3월 2일", "3월 10일", "4월 30일"], True), (["3월 1일", "4월 1일", "5월 1일", "6월 1일"], False)])
def test_dates_with_uneven_gaps_are_told(tmp_path, items, told):
    notes = fill_exam(FORM, {"items": [item(graph=changed(LINE, x={"items": items}))]}, tmp_path / "out.hwpx").notes
    assert any("간격" in note for note in notes) == told


def test_months_over_the_new_year_are_not_uneven():
    check_graph(changed(LINE, x={"items": ["11월", "12월", "1월", "2월"]}), "문항 1")


def test_dots_are_drawn_over_the_lines():
    marks = [one for one in draw(LINE, ROOM, "문항 1").marks if one.role == "자료"]
    kinds = [one.kind == "line" for one in marks]
    assert kinds == sorted(kinds, reverse=True)


@pytest.mark.parametrize("values, low, high", [
    ([36.2, 36.8, 37.1, 36.5], 36.2, 37.2), ([10, 20, 30, 40], 0, 40), ([-10, -20, -30, -40], -40, 0), ([1234] * 4, 0, 1500), ([0.003] * 4, 0, 0.003), ([0] * 4, 0, 1),
])
def test_the_range_the_tool_chooses(values, low, high):
    texts = [one.text for one in draw(changed(LINE, series=[{"name": "", "values": values}]), ROOM, "문항 1").marks if one.align == "RIGHT"]
    ticks = [float(text) for text in texts]
    assert (min(ticks), max(ticks)) == (low, high) and 3 <= len(ticks) <= 11


def test_ten_steps_are_allowed():
    check_graph(changed(BAR, y={"min": 0, "max": 40, "step": 4}), "문항 1")


def test_names_are_printed_as_written_in_small_letters(tmp_path):
    out = tmp_path / "out.hwpx"
    fill_exam(FORM, {"items": [item(graph=changed(BAR, x={"items": ["A & B", "<가>", "C"]}))]}, out)
    group = re.search(r"<hp:container .*?</hp:container>", section(out), re.S).group(0)
    assert "A &amp; B" in group and "&lt;가&gt;" in group
    with zipfile.ZipFile(out) as archive:
        header = archive.read("Contents/header.xml").decode("utf-8")
    number = re.search(r'charPrIDRef="(\d+)"', group).group(1)
    assert re.search(rf'<hh:charPr id="{number}" height="800"', header)
    listed = int(re.search(r'<hh:charProperties itemCnt="(\d+)"', header).group(1))
    assert listed == len(re.findall("<hh:charPr ", header))


def test_the_name_and_values_of_the_graph_count_as_material():
    one = item(graph=BAR, order_by="대상", targets=["1반", "읽은 책 수"], choices=["1반이 더 많다.", "읽은 책 수가 같다.", "1반이 더 적다."], answer=1)
    assert basis_of(one)
    assert "24" in _shown_text(item(graph=BAR))


@pytest.mark.parametrize("values, told", [([1, 100000], "가 1"), ([-1, 100000], "가 -1"), ([0, 100000], ""), ([0.1, 0.2], ""), ([-5, 5], ""), ([1, 100], "")])
def test_a_bar_too_low_to_see_is_told(values, told):
    """값 1과 0의 파일이 똑같았는데 아무 말도 하지 않았다 (Codex 검토, 2026-12-30)."""
    graph = {"kind": "막대", "x": {"name": "반", "items": ["가", "나"]}, "y": {"name": "수", "unit": ""}, "series": [{"values": values}]}
    notes = _flat_bars(graph, "문항 1")
    assert (told in notes[0]) if told else notes == []

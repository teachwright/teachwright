"""값으로 그리는 그림(fill_exam_draw)의 시험."""

import math
import re

import pytest

from fill_exam_draw import MAKERS, angle_at, curve_runs, draw_svg, shape_problems, value_of, views_of
from fill_exam_figure import check_figure, figure_words, read_svg
from fill_hwpx import FillError

SAMPLES = {
    "좌표": {"kind": "좌표", "x": [-2, 4], "y": [-2, 4], "ticks_x": [1, [3, "a"]], "ticks_y": [-1], "curves": [{"f": "x**2-2*x", "from": -2, "to": 4}],
           "points": [{"at": [1, -1], "name": "A"}, {"at": [3, 3], "open": True}], "guides": [[3, 3]], "fill": [{"f": "x", "g": "x**2-2*x", "from": 0, "to": 3}], "circles": [[0, 0, 1]]},
    "도형": {"kind": "도형", "points": {"A": [0, 3], "B": [0, 0], "C": [4, 0]}, "lines": ["AB", "BC", "CA"], "lengths": {"AB": "3", "CA": "5"}, "right": ["ABC"], "fill": ["ABC"]},
    "벤": {"kind": "벤", "sets": ["A", "B"], "regions": {"A": "2", "BA": "3", "": "1"}, "whole": "U"},
    "순서도": {"kind": "순서도", "steps": [["a", "시작", "시작"], ["b", "처리", "n ← 1"], ["c", "판단", "n > 5"], ["d", "끝", "끝"]],
            "links": [["a", "b"], ["b", "c"], ["c", "d", "예"], ["c", "b", "아니요"]]},
    "쌓기": {"kind": "쌓기", "heights": [[2, 1], [1, 0]], "views": ["입체", "평면도", "정면도", "우측면도"]},
    "악보": {"kind": "악보", "time": "3/4", "notes": ["G4 4", "A4 8", "B4 8", "r 4", "|", "D5 2."], "names": {"0": "㉠"}},
}


@pytest.mark.parametrize("kind", MAKERS)
def test_every_kind_becomes_shapes_the_figure_reader_takes(kind):
    draw = SAMPLES[kind]
    wide, tall, parts = read_svg(draw_svg(draw, "문항 1"), "문항 1")
    assert parts and all(-2 <= x <= wide + 2 and -2 <= y <= tall + 2 for part in parts for x, y in part.points if part.kind != "text")
    check_figure({"draw": draw}, "문항 1")


def test_the_formula_takes_only_plain_arithmetic():
    assert value_of("sqrt(x+2)+1", 2) == 3 and value_of("-x**2", 3) == -9
    for bad in ("__import__('os')", "x.real", "open('a')", "x if x else 1", "lambda: 1"):
        with pytest.raises(FillError):
            value_of(bad, 1)


def test_a_curve_breaks_at_the_asymptote_and_at_the_edge():
    runs = curve_runs({"f": "2/(x-1)+1", "from": -4, "to": 5}, -4, 5)
    assert len(runs) == 2 and all(-4 <= y <= 5 for run in runs for _, y in run)
    assert max(x for x, _ in runs[0]) < 1 < min(x for x, _ in runs[1])


def test_written_sizes_must_match_the_drawing():
    wrong = {**SAMPLES["도형"], "lengths": {"AB": "3", "CA": "6"}, "angles": {"BAC": "30°"}, "right": ["BCA"]}
    assert shape_problems(wrong) == ["선분 CA", "각 BAC", "직각 BCA"]
    with pytest.raises(FillError, match="그린 그림과 다름"):
        draw_svg(wrong, "문항 1")
    draw_svg({**wrong, "free": True}, "문항 1")
    assert math.isclose(angle_at(SAMPLES["도형"]["points"], "BAC"), math.degrees(math.atan2(4, 3)))


def test_views_come_from_the_heights():
    assert views_of([[2, 1], [1, 0]]) == {"평면도": [[1, 1], [1, 0]], "정면도": [[1, 0], [1, 1]], "우측면도": [[0, 1], [1, 1]]}


def test_a_bar_must_add_up_to_the_time_and_long_scores_are_refused():
    with pytest.raises(FillError, match="2째 마디의 길이"):
        draw_svg({**SAMPLES["악보"], "notes": ["G4 2.", "|", "G4 2"]}, "문항 1")
    with pytest.raises(FillError, match="긴 악보"):
        draw_svg({**SAMPLES["악보"], "notes": "G4 2. | G4 2. | G4 2. | G4 2. | G4 2.".replace(" | ", ";|;").split(";")}, "문항 1")


def test_unknown_names_and_wrong_shapes_are_told_in_korean():
    for draw, words in (({"kind": "지도"}, "가운데 하나"), ({**SAMPLES["벤"], "color": 1}, "모르는 칸: color"), ({"kind": "좌표", "x": [1, 2], "y": [0, 1]}, "0이 그 사이"),
                        ({"kind": "도형", "points": {"A": [0, 0]}, "lines": ["AB"]}, "없는 점"), ({"kind": "좌표"}, "값을 읽지 못함")):
        with pytest.raises(FillError, match=words):
            draw_svg(draw, "문항 1")
    with pytest.raises(FillError, match="draw를 적어야"):
        check_figure({"svg": "<svg/>", "draw": SAMPLES["벤"]}, "문항 1")


def test_a_name_goes_where_no_line_passes():
    svg = draw_svg({"kind": "좌표", "x": [-2, 2], "y": [-2, 2], "lines": [[[0, 0], [2, 2]]], "points": [{"at": [1, 1], "name": "P"}]}, "문항 1")
    x, y = map(float, re.search(r'<text x="(\S+)" y="(\S+)"[^>]*>P<', svg).groups())
    dot = tuple(map(float, re.findall(r'<circle cx="(\S+)" cy="(\S+)"', svg)[-1]))
    assert (x - dot[0]) * (y - dot[1]) > 0          # 오른쪽 위로 가는 선을 피해 왼쪽 위나 오른쪽 아래


def test_words_in_a_drawing_are_seen_as_clues():
    assert "n > 5" in figure_words({"draw": SAMPLES["순서도"]})


def test_the_word_on_a_line_going_back_stands_clear_of_the_line():
    _, _, parts = read_svg(draw_svg(SAMPLES["순서도"], "문항 1"), "문항 1")
    height = {part.text: part.points[0][1] for part in parts if part.kind == "text"}
    assert height["아니요"] >= height["n > 5"] + 6           # 판단 칸 한가운데에서 나가는 선보다 아래


def test_a_key_signature_is_refused_because_it_is_not_drawn():
    with pytest.raises(FillError):
        draw_svg({**SAMPLES["악보"], "key": "G"}, "문항 1")


def test_three_views_stand_in_third_angle_places():
    _, _, parts = read_svg(draw_svg({"kind": "쌓기", "heights": [[0, 2, 3], [1, 1, 1]], "views": ["평면도", "정면도", "우측면도"]}, "문항 1"), "문항 1")
    at = {part.text: part.points[0] for part in parts if part.kind == "text"}
    assert at["평면도"][0] == at["정면도"][0] < at["우측면도"][0]
    assert at["평면도"][1] < at["정면도"][1] == at["우측면도"][1]


CORNER = {"kind": "도형", "points": {"A": [0, 0], "B": [0, 1], "C": [1, 1]}, "lines": ["AB", "BC"]}


@pytest.mark.parametrize("lengths, wrong", [
    ({"AB": "1 m", "BC": "1 cm"}, ["선분 BC"]),
    ({"AB": "1 m", "BC": "100 cm"}, []),
    ({"AB": "10 mm", "BC": "1 cm"}, []),
    ({"AB": "1 km", "BC": "1000 m"}, []),
    ({"AB": "3 cm", "BC": "3 cm"}, []),
    ({"AB": "3", "BC": "3 cm"}, []),                      # 단위가 하나뿐이면 안 적은 것도 같은 단위로 본다
    ({"AB": "0"}, ["선분 AB"]),
    ({"AB": "0", "BC": "2"}, ["선분 AB"]),
    ({"AB": "x", "BC": "2"}, []),
])
def test_units_and_zero_are_compared_with_the_drawing(lengths, wrong):
    """단위를 떼고 견주어 1 m와 1 cm를 같은 길이로 그리고, 길이 0은 읽지 못한 글로 보고 지나갔다."""
    assert shape_problems({**CORNER, "lengths": lengths}) == wrong


@pytest.mark.parametrize("f, start, end, count", [
    ("1/x", -1, 6, 2), ("1/x", 1, 6, 1), ("1/(x-1/3)", -1, 2, 2), ("1/x**2", -1, 6, 2),
    ("1000*x", -1, 1, 1), ("1/(x**2+1)", -3, 3, 1), ("x**3", -5, 5, 1)])
def test_a_curve_is_cut_only_where_it_breaks(f, start, end, count):
    """이웃한 두 점이 점근선 양쪽에 있으면 곧은 선으로 이어 그렸다 (Codex 검토, 2026-12-30)."""
    runs = curve_runs({"f": f, "from": start, "to": end}, -200, 200)
    assert len(runs) == count and all(-200.001 <= y <= 200.001 for run in runs for _, y in run)
    if count == 2:
        assert max(y for _, y in runs[0]) - min(y for _, y in runs[0]) > 190          # 가지가 그림 끝까지 간다


@pytest.mark.parametrize("f, start, end, high, count", [
    ("1/x", -1, 6, 10000, 2), ("abs(x)/x", -1, 6, 100, 2), ("tan(x)", 0, 3, 10000, 2), ("1/(x-0.01)**2", -1, 6, 10000, 2),
    ("sin(8*x)", -1, 1, 1, 1), ("cos(x)", -3, 3, 1, 1), ("2", -1, 1, 5, 1), ("abs(x-0.001)", -1, 1, 1, 1), ("1000*x", -1, 1, 1, 1)])
def test_breaks_are_found_however_tall_the_drawing_is(f, start, end, high, count):
    assert len(curve_runs({"f": f, "from": start, "to": end}, -high, high)) == count


def test_a_branch_reaches_the_edge_when_the_end_is_the_asymptote():
    for start, end in ((0, 1), (-1, 0)):
        run = curve_runs({"f": "abs(1/x)", "from": start, "to": end}, 0, 1000)
        assert len(run) == 1 and max(y for _, y in run[0]) == pytest.approx(1000)


def test_a_smooth_curve_is_not_measured_too_often(monkeypatch):
    calls = []
    monkeypatch.setattr("fill_exam_draw.value_of", lambda *given: calls.append(1) or value_of(*given))
    curve_runs({"f": "sin(8*x)", "from": -1, "to": 1}, -1, 1)
    assert len(calls) < 2500          # 끊긴 곳을 칸마다 끝까지 찾으면 5,843번이다


@pytest.mark.parametrize("spot", [0, 0.1, 1 / 3, -0.77])
def test_a_step_has_no_upright_line(spot):
    """끊긴 자리로 다가가다 건너편 높이까지 재어 세로선이 찍혔다 (Codex 3차 검토)."""
    runs = curve_runs({"f": f"abs(x-({spot}))/(x-({spot}))", "from": -1, "to": 1}, -1, 1)
    assert [{round(y, 6) for _, y in run} for run in runs] == [{-1.0}, {1.0}]
    assert runs[0][-1][0] == pytest.approx(spot, abs=1e-6) and runs[1][0][0] == pytest.approx(spot, abs=1e-6)


@pytest.mark.parametrize("f, start, end, high", [("1/(x-1)**2-2", 0, 500, 3), ("1/(x-1)**2", 0.9, 60, 200), ("1/(x-59.9)**2", 0, 60, 200)])
def test_an_asymptote_in_the_first_or_last_step_is_found(f, start, end, high):
    runs = curve_runs({"f": f, "from": start, "to": end}, 0, high)
    assert len(runs) == 2 and all(max(y for _, y in run) == pytest.approx(high) for run in runs)


@pytest.mark.parametrize("shape, pieces", [("1/(x-({p}))", 2), ("1/(x-({p}))**2", 2), ("-1/(x-({p}))**2", 2), ("1/(x-({p}))**2-2", 2), ("abs(x-({p}))/(x-({p}))", 2),
                                           ("abs(x-({p}))", 1), ("(x-({p}))**2", 1), ("1/((x-({p}))**2+1)", 1), ("sin(x-({p}))", 1),
                                           ("1/sqrt(abs(x-({p})))-7", 2), ("7-1/sqrt(abs(x-({p})))", 2), ("exp(-(x-({p}))**2)", 1),
                                           ("x+1/(x-({p}))**2", 2), ("-30*x+1/(x-({p}))**2", 2), ("30*x-1/(x-({p}))**2", 2), ("x**2-30*x", 1), ("abs(x-({p}))**(1/8)", 1), ("-log(abs(x-({p})))", 2)])
@pytest.mark.parametrize("start, end", [(-120, 120), (-3, 3), (0, 7), (-1, 60)])
def test_breaks_are_found_wherever_they_fall(shape, pieces, start, end):
    """끊긴 자리가 칸의 어디에 놓여도 같아야 한다. 자리 하나만 보고 고치다 다른 자리를 놓쳤다 (Codex 5차 검토)."""
    for part in (0.004, 0.021, 0.2, 0.3337, 0.5, 0.5004, 0.77, 0.9979):
        spot = round(start + (end - start) * part, 4)
        runs = curve_runs({"f": shape.format(p=spot), "from": start, "to": end}, -20000, 20000)
        assert len(runs) == pieces, (spot, len(runs))
        if pieces == 2:
            assert runs[0][-1][0] <= spot + 1e-6 and runs[1][0][0] >= spot - 1e-6, spot

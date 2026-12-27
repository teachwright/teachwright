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

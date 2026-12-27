"""시험지 한 벌에서 같은 인물 그림, 장면, 출제 틀을 되풀이하지 않는지."""
import json
import re

import pytest

from fill_exam import _run_fill, fill_exam
from fill_exam_people import person_of
from fill_exam_repeat import MARK, varied
from fill_exam_talk import TAIL_MOST, pointed
from fill_hwpx import FillError
from test_fill_exam_media import FORM, item, package

HEAD = {"school": "○○고등학교", "year": 2026, "exam": "1학기 기말고사", "grade": 1, "subject": "윤리"}
TWO = [{"who": "갑", "text": "낮에는 바다에서 바람이 불어."}, {"who": "을", "text": "밤에는 반대로 불어."}]
TALK = {"kind": "강연", "say": [{"who": "강연자", "figure": "speakerC_talk", "text": "도덕의 범위를 넓혀야 합니다. " * 6}]}


def repeats(tmp_path, *items) -> list[str]:
    out = tmp_path / f"{len(list(tmp_path.iterdir()))}.hwpx"
    return [note for note in fill_exam(FORM, {"items": list(items)}, out).notes if note.startswith(MARK)]


def named(*items) -> list[tuple[str, dict]]:
    return [(f"items[{at}]", one) for at, one in enumerate(items)]


def test_people_without_a_picture_differ_through_the_whole_paper():
    drawn = varied(named(*(item(dialogue=TWO) for _ in range(4))))
    used = [one["figure"] for _, one_item in drawn for one in one_item["dialogue"]]
    assert len(set(used)) == 8 and len({person_of(name) for name in used}) == 8


def test_a_given_picture_is_kept_and_not_handed_out_again():
    given = [{**TWO[0], "figure": "boy_right"}, TWO[1]]
    first, second = (one["dialogue"] for _, one in varied(named(item(dialogue=TWO), item(dialogue=given))))
    assert second[0]["figure"] == "boy_right" and "boy_right" not in [one["figure"] for one in first]


def test_three_people_at_a_table_change_pictures():
    three = {"kind": "토의", "say": [{"who": who, "text": "글"} for who in "갑을병"]}
    first, second, third = (one["scene"] for _, one in varied(named(*(item(scene=three) for _ in range(3)))))
    assert first["together"] == "discuss_b" and "together" not in second and "together" not in third


def test_the_same_figure_frame_and_scene_are_told_with_their_numbers(tmp_path):
    board = {"kind": "칠판", "lines": ["글"]}
    three = [*TWO, {"who": "병", "text": "그렇구나.", "figure": "boyA_raise"}]
    told = repeats(tmp_path, item(panel=board), item(dialogue=[{**TWO[0], "figure": "boyA_raise"}, TWO[1]]),
                   item(scene={"kind": "설명", "board": board, "say": [{"who": "교사", "figure": "teacherL_explain", "text": "글"}]}),
                   item(dialogue=three))
    assert len(told) == 2 and "2번, 4번: 같은 그림 boyA_raise(학생 가 · 손들기)" in told[0]
    assert "1번, 3번: 같은 출제 틀 칠판" in told[1] and "전자칠판" in told[1]
    other = {**TALK, "say": [{**TALK["say"][0], "figure": "speakerA_talk"}]}
    assert ["1번, 2번: 같은 장면" in one for one in repeats(tmp_path, item(scene=TALK), item(scene=other))] == [True]
    assert not repeats(tmp_path, item(scene=TALK), item(scene={**other, "podium": False}))


def test_a_second_talk_of_three_is_drawn_another_way(tmp_path):
    three = {"kind": "토의", "say": [{"who": who, "text": "글"} for who in "갑을병"]}
    assert not repeats(tmp_path, item(scene=three), item(scene=three))
    assert "한 탁자" in "".join(repeats(tmp_path, *(item(scene={**three, "together": name}) for name in ("discuss_a", "discuss_b"))))


def test_a_seated_talk_is_the_same_as_a_seated_scene(tmp_path):
    seated = [{**TWO[0], "figure": "boyB_sit"}, {**TWO[1], "figure": "girlA_sit"}]
    assert "책상" in "".join(repeats(tmp_path, item(dialogue=seated), item(scene={"kind": "토의", "say": TWO})))
    assert not repeats(tmp_path, item(dialogue=seated), item(dialogue=TWO))


def test_one_item_does_not_use_a_frame_twice(tmp_path):
    board = {"kind": "칠판", "lines": ["글"]}
    teacher = {"kind": "설명", "board": board, "say": [{"who": "교사", "figure": "teacherL_explain", "text": "글"}]}
    assert "1번: 같은 출제 틀 칠판" in "".join(repeats(tmp_path, item(panel=board, scene=teacher)))


def test_two_talks_need_another_layout(tmp_path):
    assert "두 사람의 대화(나란히)" in "".join(repeats(tmp_path, item(dialogue=TWO), item(dialogue=TWO)))
    assert not repeats(tmp_path, item(dialogue=TWO), item(dialogue=TWO, dialogue_layout="column"),
                       item(scene={"kind": "토의", "say": TWO}))


def test_tables_graphs_boxes_and_tools_may_repeat(tmp_path):
    table = {"head": ["가", "나"], "rows": [["1", "2"]]}
    graph = {"kind": "막대", "x": {"name": "학급", "items": ["1반", "2반"]}, "y": {"name": "책", "unit": "권"}, "series": [{"values": [24, 30]}]}
    same = item(table=table, graph=graph, box="자료", picture={"file": "beaker"})
    assert not repeats(tmp_path, same, same)


def test_the_paper_is_not_made_while_something_repeats(tmp_path):
    spec = tmp_path / "지시.json"
    spec.write_text(json.dumps({"head": HEAD, "items": [item(scene=TALK), item(scene=TALK)]}, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(FillError, match=re.escape(MARK) + " 1번, 2번"):
        _run_fill(str(FORM), str(spec), str(tmp_path / "원안지.hwpx"), True)
    assert not (tmp_path / "원안지.hwpx").exists()


def test_a_tail_points_but_never_runs_long():
    assert pointed((0, 0), (300, 400)) == (300, 400)
    x, y = pointed((0, 0), (-9000, 700))
    assert y * 2 >= -x - 2 and x < 0
    x, y = pointed((0, 0), (30000, 40000))
    assert abs((x * x + y * y) ** 0.5 - TAIL_MOST) < 2 and abs(x / y - 0.75) < 0.01


@pytest.mark.parametrize("scene", [TALK, {**TALK, "say": [{**TALK["say"][0], "text": "긴 글을 적습니다. " * 30}]},
                                   {**TALK, "podium": False, "say": [{**TALK["say"][0], "figure": "speakerB_talk"}]},
                                   {"kind": "토의", "say": [{**TWO[0], "figure": "joseon_late_king_stand"}, {**TWO[1], "figure": "boyA_sit"}]}])
def test_no_drawn_tail_is_long(tmp_path, scene):
    out = tmp_path / "꼬리.hwpx"
    fill_exam(FORM, {"items": [item(scene=scene)]}, out)
    lines = re.findall(r"<hp:line .*?<hp:orgSz width=\"(\d+)\" height=\"(\d+)\"", package(out)[0], re.S)
    assert lines and all((int(w) ** 2 + int(h) ** 2) ** 0.5 < TAIL_MOST * 1.2 for w, h in lines)

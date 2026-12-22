"""자료의 수를 옮기거나 견주기만 한 답이 점수를 받는 채점표 (r76 문항 1의 서답형 3). 소재는 시험 문제와 다르다."""
import pytest

from fill_exam_copied import copied_answer, copied_cell, reading_fault
from fill_exam_parse import WRITTEN
from fill_exam_trial import open_trials

ITEM = {"type": WRITTEN, "stem": "다음은 얼음을 가열하기 전과 후의 자료이다. 물음에 답하시오.", "points": 4,
        "box": ["○ 가열 전: 얼음 30 g, 물 5 g", "○ 가열 후: 얼음 18 g, 물 17 g", "<물음>", "(1) 얼음의 질량이 얼마나 늘었는지 줄었는지 쓰시오. (4점)"]}
LEVELS = (("4점", "얼음이 12 g 줄었다고 씀"), ("2점", "얼음이라고 썼으나 질량을 쓰지 않거나 틀리게 씀"), ("0점", "쓰지 않음"))
NONE = "없음: 이 요소는 까닭을 묻지 않아 그런 답이 없음"
READING = "없음: [4수04-02] '꺾은선그래프로 나타내고 해석할 수 있다'"


def faults(levels, record, item=ITEM):
    key = [{"type": "heading", "text": "서답형 1 채점 기준"}, {"type": "table", "rows": [["질량", points, text] for points, text in levels]}]
    return open_trials([("1번", item)], None if record is None else {"1": [record]}, key)


def record(full="얼음이 12 g 줄었다.", copied=("얼음이 30 g에서 18 g이 되었다.", 0, "쓰지 않음"), **rows):
    return {"시킨 것만": [full, 4, "12 g 줄었다고 씀", "얼마나 늘었는지 줄었는지"], "답만": NONE, "까닭만": NONE, "자료만": list(copied) if isinstance(copied, tuple) else copied, "다른 까닭": NONE, **rows}


def test_a_full_score_for_a_difference_of_two_given_numbers_is_told():
    told = faults(LEVELS, record())
    assert any("4점 칸" in line for line in told) and any("시킨 것만: 자료의 수" in line for line in told)


def test_a_partial_score_for_copying_is_told():
    assert any("자료만" in line and "2점임" in line for line in faults(LEVELS, record(copied=("얼음이 30 g에서 18 g이 되었다.", 2, "얼음이라고 썼으나"))))


def test_an_element_without_partial_points_is_checked_too():
    levels = (LEVELS[0], LEVELS[2])
    assert any("4점 칸" in line for line in faults(levels, None)) and any("4점 칸" in line for line in faults(levels, {}))
    assert faults(levels, {"자료만": READING}) == []


def test_reading_the_data_as_the_goal_needs_the_standard():
    assert faults(LEVELS, record(copied=READING)) == []
    for reason in ("자료 읽기가 성취기준임", "[4수04-02] 자료를 읽음", "[4수04-02] '표를 보고 값을 비교할 수 있다'", "[9과08-01] '물질의 특성의 의미를 알고'"):
        assert reading_fault(reason)


@pytest.mark.parametrize("cell, told", [
    ("얼음이 12 g 줄었다고 씀", True),
    ("가열 전 30 g, 가열 후 18 g이라고 씀", True),
    ("까닭을 쓰지 않고 12 g 줄었다고만 씀", True),
    ("물의 질량이 더 많다고 씀", True),
    ("열을 얻어 얼음이 녹았기 때문에 12 g 줄었다고 씀", False),
    ("얼음이 11 g 줄었다고 씀", False),
    ("얼음이라고 썼으나 질량을 쓰지 않거나 틀리게 씀", False),
    ("물의 질량이 얼음보다 많아 녹는 중이라고 씀", False),
    ("녹는점에서 상태가 변함을 씀", False),
    ("얼음의 질량이 물의 양을 정함을 밝히고 18 g과 17 g을 씀", False),
    ("㉠을 고르고 12 g 줄었음을 밝힘", False),
])
def test_a_cell_filled_by_the_data_alone(cell, told):
    assert copied_cell(cell, ITEM) is told


@pytest.mark.parametrize("answer, is_reason, told", [
    ("얼음이 12 g 줄었기 때문이다.", True, True),
    ("얼음이 12 g 줄었다.", False, True),
    ("얼음 12 g이 융해하였다.", False, False),
    ("열을 받으면 녹으므로 12 g 줄었다.", False, False),
    ("얼음이 줄었다.", False, False),
])
def test_an_answer_made_of_the_data_alone(answer, is_reason, told):
    assert copied_answer(answer, ITEM, is_reason) is told


def test_a_worked_problem_is_left_alone():
    item = {**ITEM, "box": ["큰 수 30, 작은 수 18"], "stem": "두 수의 차를 구하고 풀이 과정을 쓰시오."}
    assert faults((("4점", "12라고 씀"), ("0점", "오답")), None, item) == []


@pytest.mark.parametrize("cell", ["얼음이 12 g 줄었음을 설명함", "얼음이 12 g 줄었다는 것을 씀", "얼음이 12 g 줄어드는 것과 물이 12 g 늘어나는 것을 모두 씀", "얼음이 12 g 줄었다고 자료를 근거로 씀", "얼음과 물의 질량을 견주어 얼음이 물보다 18 g과 17 g으로 많다고 씀"])
def test_words_that_only_say_it_was_written_do_not_hide_a_copied_cell(cell):
    assert copied_cell(cell, ITEM)


def test_a_number_written_in_korean_is_read():
    item = {**ITEM, "box": ["처음 구슬 5개", "나중 구슬 3개"]}
    assert copied_cell("구슬 두 개가 줄었다고 씀", item) and not copied_cell("구슬 네 개가 줄었다고 씀", item)


@pytest.mark.parametrize("stem, box", [("화학식을 쓰고 몇 g 줄었는지 쓰시오.", ITEM["box"]), ("줄어든 방식을 쓰시오.", ITEM["box"]), (ITEM["stem"], [*ITEM["box"], "{{H_2 O}}"])])
def test_a_formula_or_a_way_is_not_a_worked_problem(stem, box):
    assert any("4점 칸" in line for line in faults(LEVELS, None, {**ITEM, "stem": stem, "box": box}))


def test_an_equation_is_a_worked_problem():
    assert faults((LEVELS[0], LEVELS[2]), None, {**ITEM, "box": ["{{x=30-18}}"]}) == []


def test_the_standard_must_be_one_of_this_exam():
    levels, told = (LEVELS[0], LEVELS[2]), {"자료만": READING}
    key = [{"type": "heading", "text": "서답형 1 채점 기준"}, {"type": "table", "rows": [["질량", points, text] for points, text in levels]}]

    def found(code):
        spec = {"key": key, "trials": {"1": [told]}, "info": {"rows": [["1", code]]}}
        return open_trials([("1번", ITEM)], spec["trials"], key, spec)
    assert found("[4수04-02]") == [] and found("[9과08-01]")


@pytest.mark.parametrize("cell, box", [
    ("3·1 운동이라고 씀", ["1919년 3월 1일에 시작되었다."]),
    ("2CO₂라고 씀", ["탄소 원자 1개와 산소 원자 2개"]),
    ("하루 30분씩 걷자는 주장을 씀", ["하루 30분 운동한 사람과 10분 운동한 사람"]),
    ("30 g에서 18 g으로 달라졌음을 근거로 옳지 않다고 결론지음", ITEM["box"]),
])
def test_a_cell_with_words_outside_the_data_is_left_alone(cell, box):
    assert not copied_cell(cell, {**ITEM, "box": box})


HEAT = {**ITEM, "stem": "그릇 ㉮의 온도가 어떻게 변할지 쓰고, 그렇게 판단한 까닭을 쓰시오.", "box": ["○ ㉮가 얻은 열의 합: 80", "○ ㉮가 잃은 열의 합: 50"]}


@pytest.mark.parametrize("cell, told", [
    ("얻은 열의 합이 더 크다고 썼으나 온도의 변화를 쓰지 않음", True),
    ("얻은 열의 합이 더 크다는 것은 썼으나 온도의 변화를 쓰지 않음", True),
    ("얻은 열의 합이 더 큼을 밝혔으나 온도의 변화를 쓰지 않음", True),
    ("온도가 올라간다고 쓰고 까닭이 부족함, 또는 얻은 열의 합이 더 크다고 썼으나 온도의 변화를 쓰지 않음", True),
    ("분자의 움직임이 활발해진다고 썼으나 온도의 변화를 쓰지 않음", False),
    ("열을 얻으면 온도가 올라간다는 것은 썼으나 ㉮에 적용하지 않음", False),
    ("(+)열이 (−)열보다 많다고 썼으나 온도의 변화를 쓰지 않음", False),
])
def test_what_a_partial_cell_does_hold_is_read_apart_from_what_it_lacks(cell, told):
    """r78 문항 1: 판단을 빠뜨리고 자료의 두 값을 견준 말만 남은 답이 3점이었다."""
    assert copied_cell(cell, HEAT) is told


@pytest.mark.parametrize("box", [["얼음 30 g이 있다. 이 얼음에서 12 g이 녹아 줄었다."], ["얼음 1개가 물 1컵에 들어 있다."]])
def test_a_comparison_that_the_data_does_not_give_is_left_alone(box):
    assert not copied_cell("남은 얼음이 물보다 많다고 썼으나 까닭을 쓰지 않음", {**ITEM, "box": box})


@pytest.mark.parametrize("cell, stem, box", [
    ("부력이 중력보다 크다고 썼으나 물체가 뜨는지 쓰지 않음", "부력과 중력을 견주어 물체가 뜨는지 쓰시오.", ["부피: 50", "질량: 30"]),
    ("농민의 부담이 늘었다고 썼으나 결과를 쓰지 않음", "농민의 부담이 어떻게 변했는지 쓰시오.", ["1894년 농민의 요구", "1910년 농민의 기록"]),
    ("얼음이 물보다 많다고 쓰고 까닭을 밝히지 않았으나 녹는 중이라고 씀", ITEM["stem"], ITEM["box"]),
    ("얼음이 물보다 많다고 쓰고 학생의 말이 옳지 않다고 씀", ITEM["stem"], ITEM["box"]),
    ("얼음이 물보다 많다고 쓰고 얼음이 빠르게 녹는다고 씀", ITEM["stem"], ITEM["box"]),
    ("물체에 힘이 작용한다고 썼으나 운동 방향을 쓰지 않음", "운동 방향을 쓰시오.", ["물체의 무게: 5", "물체를 당기는 힘: 8"]),
    ("얼음이 40% 줄었다고 썼으나 까닭을 쓰지 않음", ITEM["stem"], ITEM["box"]),
    ("㉮의 열이 더 많음 또는 ㉯의 열이 더 적음을 근거로 ㉮가 뜨겁다고 씀", "뜨거운 것을 쓰시오.", ["㉮의 열: 80", "㉯의 열: 50"]),
])
def test_a_judgement_that_only_the_question_names_is_not_copied(cell, stem, box):
    """sub 검토(r80): 묻는 말에만 나온 낱말은 자료에서 이끌어 내야 하는 판단이다."""
    assert not copied_cell(cell, {**ITEM, "stem": stem, "box": box})


@pytest.mark.parametrize("cell", [
    "얻은 열의 합이 더 크다고만 쓰고 온도의 변화를 쓰지 않음",
    "얻은 열의 합이 더 크다고 썼지만 온도의 변화를 쓰지 않음",
    "얻은 열의 합이 더 크다고 썼으나, 온도의 변화를 쓰지 않음",
    "얻은 열의 합이 더 크다고 답했으나 온도의 변화가 없음",
    "얻은 열의 합이 더 크다고 옳게 썼으나 온도의 변화를 쓰지 않음",
    "얻은 열의 합이 더 크다는 것만 씀",
    "얻은 열의 합이 더 크다고 쓰고 까닭을 밝히지 않았으나 온도가 내려간다고 잘못 씀",
])
def test_other_ways_to_say_what_a_partial_cell_holds_are_read(cell):
    assert copied_cell(cell, HEAT)

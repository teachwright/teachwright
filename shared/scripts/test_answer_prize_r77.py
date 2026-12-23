"""r76 창체 19 r5·r10: 발표회 장면을 쓰고 시상 여부를 묻지 않은 답변 (바178)."""

import pytest

from answer_record_build import _prize_problems

ACTIVITY, BEHAVIOR = "activity-record", "behavior-record"
ASKED = ["발표회에 시상이 있었나요? 시상 계획이 있으면 이 장면을 빼야 합니다."]


@pytest.mark.parametrize("text", [
    "동아리 발표회에서 화단을 조사한 결과를 설명함.", "학교 축제에서 부스 안내를 맡음.", "학교 축제를 준비하며 현수막을 제작함.",
    "학급 합창에서 반주를 맡음.", "체육대회에서 응원 동작을 만듦.", "운동회에서 기록지를 정리함.", "학예회에서 대본을 씀.",
    "동아리 발표회 자료를 제작함.", "학교 축제 자료집을 편집함.",
    "학교 축제를 준비하며 관객 수를 조사함.", "축제를 앞두고 학생 의견을 조사하여 부스를 정함.",
])
@pytest.mark.parametrize("skill", [ACTIVITY, BEHAVIOR])
def test_an_event_scene_needs_the_prize_question(skill, text):
    assert len(_prize_problems(skill, [text], ["어떤 결과를 설명했나요?"], "")) == 1
    assert _prize_problems(skill, [text], ASKED, "") == []


@pytest.mark.parametrize("text", [
    "모둠에서 조사한 결과를 발표함.", "합창부에서 악보를 정리함.", "합창 동아리에서 악보를 정리함.",
    "지역 축제를 주제로 자료를 조사함.", "마을 축제에 대해 탐구한 내용을 설명함.", "발표 자료를 표로 만듦.",
    "지역 축제 자료를 조사하여 표로 정리함.", "축제의 유래를 조사함.", "축제 자료를 수집하여 표로 정리함.", "세계 여러 나라의 축제를 비교하여 설명함.", "우리 고장 축제를 알리는 포스터를 만듦.",
])
def test_other_scenes_do_not(text):
    assert _prize_problems(ACTIVITY, [text], [], "") == []


@pytest.mark.parametrize("memo", ["발표회에는 시상이 없었어.", "시상 없는 발표회", "시상은 하지 않음", "시상 계획 없음", "시상식 없음", "시상은 따로 없었어"])
def test_the_memo_already_said_no_prize(memo):
    assert _prize_problems(ACTIVITY, ["동아리 발표회에서 결과를 설명함."], [], memo) == []


@pytest.mark.parametrize("memo", ["시상이 있었어.", "발표회에서 설명했어. 실수가 없었어.", "시상이 없었는지 모르겠어", "시상이 없지는 않았어",
                                  "발표회는 시상이 없었고 체육대회는 시상이 있었어"])
def test_other_memos_still_need_the_question(memo):
    assert _prize_problems(ACTIVITY, ["동아리 발표회에서 결과를 설명함."], [], memo)


@pytest.mark.parametrize("check", ["수상 여부를 알려 주세요.", "발표회에서 상을 주었나요?", "상을 주는 행사였나요?", "수상한 학생이 있나요?", "상이 있었나요?"])
def test_the_question_in_other_words(check):
    assert _prize_problems(ACTIVITY, ["동아리 발표회에서 결과를 설명함."], [check], "") == []


def test_only_the_two_skills_with_the_rule():
    assert _prize_problems("subject-record", ["발표회에서 시를 낭송함."], [], "") == []


def test_an_impression_is_not_a_prize():
    assert _prize_problems(ACTIVITY, ["동아리 발표회에서 결과를 설명함."], ["가장 인상을 받은 장면은 무엇인가요?"], "")


@pytest.mark.parametrize("skill", [ACTIVITY, BEHAVIOR])
def test_a_renamed_sports_day_still_needs_the_question(skill):
    text = "교내 행사에서 응원 동작을 만들어 친구들에게 알려 줌."
    assert "체육대회" in _prize_problems(skill, [text], [], "학생A: 체육대회 응원 동작을 만들어 알려 줌")[0]
    assert _prize_problems(skill, [text], [], "학생A: 학교 행사에서 응원 동작을 만들어 알려 줌") == []

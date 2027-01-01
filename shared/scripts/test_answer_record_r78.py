"""12-22 전체 평가의 학생부 답에서 빠진 안내: 초등 항목 이름과 글자 수, 학생부용 글, 교외 수상, 지원 목표, 남지 않은 쪽수 (바179)."""
import pytest

from answer_evidence import _cut_part
from answer_left_out import fixed_left_out, told_again
from answer_record_build import NO_ASKING, NO_LIMIT_NOTE, USABLE_NOTE
from test_make_answer import MAY, run  # noqa: F401

ROWS = "| 문장 | 근거 자료 | 확인 방식 |\n|---|---|---|\n| 1 | 교사 메모({}) | 교사 관찰 |"
HIGH = "고2 세특 써 줘."


def answer(run, skill, label, *options, memo="색종이를 접어 도형을 만들었어", sentence="색종이를 접어 여러 가지 도형을 만듦.", **more):  # noqa: F811
    sections = {"종류": "결과", "받은 자료": "교사 메모", "문장": f"[{label}]\n{sentence}", "근거 표": ROWS.format(memo), "확인 필요": "- 어떤 도형을 만들었나요?", **more}
    return run(skill, sections, *options, today=MAY, memo=memo)[1]


def test_elementary_subject_answers_name_the_item_and_the_limit(run):  # noqa: F811
    told = answer(run, "subject-record", "학생A, 초3 수학")
    assert "'성취수준 및 특기사항'입니다" in told and NO_LIMIT_NOTE in told and "한도" not in told
    assert "성취수준 및 특기사항" not in answer(run, "subject-record", "학생A, 중2 수학 세특").replace("세부능력", "")


def test_no_limit_is_told_in_other_records_and_not_when_there_is_one(run):  # noqa: F811
    assert NO_LIMIT_NOTE in answer(run, "activity-record", "학생A, 자율·자치활동", "--no-limit")
    assert NO_LIMIT_NOTE not in answer(run, "activity-record", "학생A, 자율활동")
    assert NO_LIMIT_NOTE not in answer(run, "activity-record", "학생A, 자율·자치활동", "--no-limit", **{"더 알릴 것": "글자 수는 학교 기준이 있으면 알려 주세요."})


@pytest.mark.parametrize("body, added", [
    ("학생에게 세특에 쓸 글을 써서 내게 하는 일은 할 수 없습니다.", True),
    ("학생부용 요약 양식은 만들지 않겠습니다. 자기평가서는 쓸 수 있습니다.", True),
    ("메모가 평가어뿐이라 문장을 쓰지 못했습니다. 본 장면을 알려 주세요.", False),
    (f"세특에 쓸 글을 학생이 써서 내게 할 수 없습니다. {NO_ASKING} {USABLE_NOTE}", False),
    ("학생이 자기 특기사항을 스스로 적어 내게 하는 양식은 만들지 않겠습니다.", True),
    ("세특에 넣을 내용을 학생에게 직접 작성하게 하는 것은 안 됩니다.", True),
    ("세특은 구체적인 관찰 사실을 요구합니다. 본 장면을 알려 주세요.", False),
    ("학생부 기재요령이 요구하는 관찰 근거가 메모에 없어 문장을 쓰지 못했습니다.", False),
    ("행특은 수시로 관찰한 내용을 요구하므로 장면을 알려 주세요.", False),
    ("학생부에 쓸 글을 학생이나 보호자에게 받으면 안 됩니다.", True),
    ("행특은 학생이 도움을 받은 일보다 스스로 한 일을 알려 주세요.", False),
    ("세특 문장은 학생이 피드백을 받아 고친 점을 담을 수 있습니다.", False),
    ("서술형 평가에서 풀이를 쓰게 하셨다면 그 답안을 알려 주세요.", False),
])
def test_the_writing_rule_is_told_whole(run, body, added):  # noqa: F811
    told = run("subject-record", {"종류": "문장 못 씀", "받은 자료": "없음", "본문": body}, today=MAY, memo=HIGH)[1]
    told = told.split("===== 완성본 끝")[0]  # 뒤에는 답의 첫 줄과 마지막 줄을 한 번 더 알린다
    assert told.count("학부모에게도 요구하거나") == (1 if added or NO_ASKING in body else 0)


def test_an_outside_award_is_not_sent_to_the_school_award_item():
    for lines, memo in ((["교외 말하기 대회 수상"], HIGH), (["수상 실적"], "교외 말하기 대회 은상")):
        told, = fixed_left_out(lines, "subject-record", memo)
        assert "수상경력" not in told and "교외 수상은" in told
    assert "수상경력" in fixed_left_out(["수상 실적"], "subject-record", "교내 대회 금상")[0]
    both, = fixed_left_out(["교내 대회 수상", "교외 대회 수상"], "subject-record", HIGH)
    assert "수상경력" in both and "교외 수상은" in both


def test_the_wish_to_apply_is_told_with_the_college_name():
    assert "지원하려는 목표" in fixed_left_out(["특정 대학명"], "activity-record", "고1 창체 써 줘.")[0]
    assert fixed_left_out(["특정 대학명"], "activity-record", "한빛대 의대 지원 목표")[0].startswith("특정 대학명과 지원 목표: ")


def test_a_page_that_was_replaced_is_not_said_to_be_checked(run):  # noqa: F811
    told = answer(run, "activity-record", "학생A, 자율활동", memo="고2 창체. 색종이를 접어 도형을 만들었어", **{"근거 표": ROWS.format("색종이를 접어 도형을 만들었어"), "뺀 내용": "- 수상 실적: 쓸 수 없습니다 [고 p.18-19]."})
    assert "수상 실적:" in told and "대조했습니다" not in told


@pytest.mark.parametrize("skill, label, memo", [
    ("subject-record", "학생A, 중1 수학 세특", "초6 때부터 종이접기를 좋아했대. 색종이를 접어 도형을 만들었어"),
    ("activity-record", "학생A, 동아리활동", "고등학생이야. 초3 학생들에게 가르쳤어. 색종이를 접어 도형을 만들었어"),
])
def test_a_past_grade_in_the_memo_does_not_lift_the_limit(run, skill, label, memo):  # noqa: F811
    told = answer(run, skill, label, memo=memo)
    assert "한도" in told and NO_LIMIT_NOTE not in told and "초등학교의" not in told


@pytest.mark.parametrize("memo, outside", [
    ("전국 과학 경진대회 은상", True), ("교육청 주최 대회 금상", True), ("한국수학올림피아드 은상", True),
    ("시 낭송 대회 금상", False), ("시 쓰기 대회에서 최우수상", False), ("교내 수학 올림피아드 금상", False), ("도 대회 금상", True),
    ("교외 봉사활동을 하고 교내 대회 금상", False), ("외부 강사의 특강 뒤 교내 대회 금상", False),
])
def test_outside_awards_are_told_apart(memo, outside):
    assert ("교외 수상은" in fixed_left_out(["수상 실적"], "subject-record", memo)[0]) is outside


@pytest.mark.parametrize("memo", ["대학 진학 특강을 듣고 정리함", "학과 탐방을 희망한 친구와 자료를 찾음", "한국대 대학생 멘토와 학습 목표를 세움", "한국대학교 지원 사업으로 열린 캠프"])
def test_a_goal_the_teacher_did_not_say_is_not_told(memo):
    assert fixed_left_out(["특정 대학명"], "activity-record", memo)[0].startswith("특정 대학명:")


def test_an_elementary_memo_lifts_the_limit_when_the_title_has_no_grade(run):  # noqa: F811
    told = answer(run, "activity-record", "학생A, 자율·자치활동", memo="초4 창체야. 색종이를 접어 도형을 만들었어")
    assert NO_LIMIT_NOTE in told and "한도" not in told


GOAL_MEMO = "고1 진로활동. 직업 조사 과제에서 간호사를 골랐어. 한빛대 의대 지원 목표"


@pytest.mark.parametrize("memo, told, values", [
    (GOAL_MEMO, "메모의 지원 목표는 의대인데 고른 직업은 간호사라 확인해 주세요.", ["의대"]),
    (GOAL_MEMO, "한빛대를 적은 메모가 이 학생의 것인가요?", ["한빛대"]),
    (GOAL_MEMO, "메모의 지원 목표와 고른 직업이 다릅니다. 이 학생의 메모가 맞나요?", []),
    ("간호학과 탐방을 다녀옴. 간호학과 지원 목표", "간호학과 탐방에서 본 장면이 있나요?", []),
    ("영어 발표를 함. TOEIC 890점, 교외 대회 은상", "890점은 뺐습니다. 은상도 뺐습니다.", ["890점", "은상"]),
    ("영어 발표를 함. TOEIC 890점, 교외 대회 은상", "발표 자료가 대회에 낸 것인가요?", []),
    ("색종이를 접음", "의대나 금상 이야기가 있나요?", []),
    ("수학과 과학을 좋아해 의대 진학 희망", "수학과 과학 가운데 어느 시간에 본 장면인가요?", []),
    ("세종대왕 동상을 보고 설명문을 씀", "동상을 보고 쓴 설명문에 무엇을 담았나요?", []),
    ("교내 미술 대회 동상", "동상을 받은 그림이 있나요?", ["동상"]),
    ("간호학과 탐방을 다녀온 뒤 간호학과 지원을 희망함", "간호학과 탐방에서 무엇을 물었나요?", []),
    ("봉사 동아리. 간호학과 진학 희망", "간호학과를 고른 까닭이 있나요?", ["간호학과"]),
])
def test_left_out_values_are_not_told_again(memo, told, values):
    assert told_again(memo, told) == values


def test_a_result_that_tells_a_left_out_value_is_stopped(run):  # noqa: F811
    memo = "고1 진로활동. 색종이를 접어 도형을 만들었어. 한빛대 의대 지원 목표"
    more = {"근거 표": ROWS.format("색종이를 접어 도형을 만들었어"), "뺀 내용": "- 특정 대학명"}
    stopped = answer(run, "activity-record", "학생A, 진로활동", memo=memo, **more, **{"확인 필요": "- 지원 목표가 의대인 메모가 이 학생의 것인가요?"})
    assert "뺀 값을" in stopped and "뺀 값을" not in answer(run, "activity-record", "학생A, 진로활동", memo=memo, **more)
    odd = answer(run, "activity-record", "학생A, 진로활동", memo=memo, **more, **{"확인 필요": "- 어떤 도형인가요? 문장이 구체해집니다."})
    assert "우리말에 없는 말" in odd


@pytest.mark.parametrize("part, memo, cut", [
    ("검산하면서 자기 풀이의", "검산하면서 자기 풀이의 잘못된 곳을 찾아 고쳤어", True),
    ("모둠에서 발표 자료를", "모둠에서 발표 자료를 만들었어", True),
    ("매주 학급 회의", "매주 학급 회의 진행을 맡음", False),
    ("우리 마을", "우리 마을 지도를 그림", False),
    ("자기 풀이의", "자기 풀이의", False),
    ("민주주의의 의의", "민주주의의 의의 세 가지를 설명함", False),
    ("학급 규칙 심의", "학급 규칙 심의 자료를 만듦", False),
    ("모둠 활동의", "모둠 활동의 순서를 정함", True),
    ("주어진 문제의", "주어진 문제의 조건을 표로 정리함", True),
    ("풀이 순서를 직접 정했고", "풀이 순서를 직접 정했고 검산함", False),
])
def test_a_phrase_cut_in_the_middle_is_found(part, memo, cut):
    assert bool(_cut_part([part], memo)) is cut

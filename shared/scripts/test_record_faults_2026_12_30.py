"""보고서에 적은 도구의 잘못 네 가지와, 문체 기준이 권하는 말을 메모 대조가 막던 일 (2026-12-30)."""

from __future__ import annotations

import pytest

from answer_evidence import Entry, evidence_problems
from answer_left_out import fixed_left_out
from answer_memo_lines import missed
from record_check import unsupported_words
from record_lint import lint

HIGH = "고등학교 2학년"
MEMO = "학생A: 다리 모형에 책을 올림. 가운데만 휘는 이유를 물어봄. 종이를 삼각형으로 접어 덧댐. 힘의 방향을 화살표로 그림"
TEXT = "다리 모형에 책을 올리는 실험을 진행함. 가운데만 휘는 이유를 질문함. 종이를 삼각형으로 접어 덧대는 구조를 제안함."
QUOTES = ("다리 모형에 책을 올림", "가운데만 휘는 이유를 물어봄", "종이를 삼각형으로 접어 덧댐")


def table(quotes):
    lines = [f"| {number} | 교사 메모({quote}) | 교사 관찰 |" for number, quote in enumerate(quotes, 1)]
    return "\n".join(["| 문장 | 근거 자료 | 확인 방식 |", "|---|---|---|", *lines])


@pytest.mark.parametrize("text", [
    "역사교육의 방향을 주제로 토론함.", "사교육 문제를 주제로 찬반 토론을 진행함.",
    "오답노트에 풀이 과정을 정리함.", "같은 자료를 두 번 다시 찾아 수치를 확인함."])
def test_ordinary_words_are_not_blocked(text):
    assert lint(text) == []


@pytest.mark.parametrize("text", ["사교육을 받으며 수학을 공부함.", "오답을 찾아 풀이를 고침.", "두 번 다시 늦지 않겠다고 말함."])
def test_real_violations_stay_blocked(text):
    assert lint(text)


def test_business_name_is_kept_beside_college_name():
    told = "\n".join(fixed_left_out(["특정 상호명, 대학명"], "activity-record", HIGH))
    assert "상호명" in told and "대학명" in told


def test_unknown_kind_is_kept_but_values_are_not():
    lines = fixed_left_out(["작품명(푸른 바다), 대학명: 쓸 수 없는 내용"], "activity-record", HIGH)
    assert "작품명" in lines and "푸른 바다" not in "\n".join(lines)


def test_other_students_shortcoming_is_not_told_as_this_students():
    told = "\n".join(fixed_left_out(["다른 학생의 부족을 짐작하게 하는 표현"], "activity-record", HIGH))
    assert "다른 학생" in told and "이전의 부족" not in told


def test_rows_in_place_pass_and_shifted_rows_are_told():
    entries = [Entry("학생A", True, TEXT)]
    assert evidence_problems(table(QUOTES), entries, MEMO, {}) == []
    told = " ".join(evidence_problems(table((*QUOTES[1:], QUOTES[0])), entries, MEMO, {}))
    assert "밀렸는지" in told


@pytest.mark.parametrize("memo, text", [
    ("두 주장을 하나씩 따지고 표에 적음", "두 주장을 분석하여 표에 적음."), ("주장을 끝까지 따짐", "주장을 검토함."),
    ("문헌을 뒤짐", "문헌을 조사함."), ("왜 그런지 궁금해함", "원리에 관심을 가지고 질문함."), ("결과를 표로 첨부함", "결과를 표로 정리함.")])
def test_words_the_style_guide_recommends_pass(memo, text):
    assert unsupported_words(text, f"학생A: {memo}") == []


@pytest.mark.parametrize("text", [
    "분리수거 그림표가 헷갈린다는 말을 듣고 통 세 곳을 확인함.",
    "두 식물이 헷갈린다는 친구의 말을 듣고 꽃받침을 뒤집어 확인함.",
    "안내판이 헷갈린다는 의견에 화살표를 크게 그려 붙임."])
def test_reason_heard_from_others_is_kept(text):
    """남에게서 들은 말은 학생이 나선 까닭이다. 막으면 '그림표에 관한 말을 듣고'처럼 흐려진다 (새 학생 4, 6)."""
    assert lint(text) == []


@pytest.mark.parametrize("text", [
    "단위가 헷갈린다는 말을 자주 함.", "공식이 헷갈려 다시 확인함.", "부호가 헷갈린다고 질문함."])
def test_own_confusion_stays_blocked(text):
    assert lint(text)


def test_users_confused_by_a_product_are_the_reason():
    """친구들이 써 보다가 헷갈려한 규칙은 만든 것을 고친 까닭이다 (첫 바퀴 13). 자기 헷갈림과 친구의 학습 부족은 그대로 막는다."""
    assert lint("친구들이 자주 헷갈려하는 규칙에 그림을 추가함.") == []
    assert lint("이용자가 헷갈리는 표시를 화살표로 바꿈.") == []
    assert lint("자신이 헷갈리는 규칙을 다시 정리함.")
    assert lint("친구가 헷갈려하는 문제를 설명함.")


def test_college_course_is_not_told_as_a_college_name():
    told = "\n".join(fixed_left_out(["대학 공개 강좌 수강"], "activity-record", HIGH))
    assert "대학명" not in told and "지원하려는" not in told and "학교교육계획" in told
    assert "대학명" in "\n".join(fixed_left_out(["특정 대학명"], "activity-record", HIGH))


def test_staying_behind_alone_to_help_is_kept():
    assert lint("청소가 끝난 뒤에도 혼자 남아 칠판을 닦음.") == []
    assert lint("쉬는 시간에 혼자 지냄.")


def test_major_as_a_goal_is_told():
    """지원 목표는 활동에서 관찰한 사실이 아니다. 뺀 내용에는 그렇게 알리면서 문장에는 통과했다 (둘째 바퀴 27)."""
    assert lint("교통공학과 진학을 목표로 교통량 자료를 찾음.")
    assert lint("기계공학과에 지원하기를 희망함.")
    assert lint("교통공학에 관심을 가지고 교통량 자료를 찾음.") == []
    assert lint("간호학과 탐방에서 실습 과정을 질문함.") == []


@pytest.mark.parametrize("text, ok", [
    ("틀린 이유를 계산, 개념 이해, 풀이 전략으로 나누어 표시함.", True), ("같은 유형을 세 번 틀리면 그 단원을 다시 정리함.", True),
    ("검산 과정에서 틀린 부분을 찾아 다시 풀이함.", False), ("틀린 이유를 계산 실수와 개념 혼동으로 나누어 표시함.", True)])
def test_sorting_why_an_answer_was_wrong_is_a_study_method(text, ok):
    """까닭을 나누어 본 공부 방법은 오답 노트와 같은 일이다. "다시 볼 부분"으로 바꾸게 해 뜻이 흐려졌다 (새 학생 36)."""
    assert (not lint(text)) == ok


MEMO_31 = """- 기포가 너무 적게 나와 측정 간격을 줄임
- 기포를 세는 대신 거름종이 원판이 떠오르는 시간을 재자고 제안"""
TEXT_31 = "기포를 세는 대신 거름종이 원판이 떠오르는 시간을 재자고 제안함."


def test_a_reason_that_vanished_is_told():
    """옆 낱말을 물어도, 부정적으로 보여도 까닭이 빠졌으면 알린다 (새 학생 31)."""
    asked = "측정 간격을 줄인 것은 이 학생의 판단이었나요?"
    found = missed(MEMO_31, [("학생A", TEXT_31)], asked, True)
    assert [(one.phrase, one.is_why) for one in found] == [("기포가 너무 적게 나와", True)]
    assert missed(MEMO_31, [("학생A", "기포가 적게 나오자 측정 간격을 줄이고, " + TEXT_31)], "", True) == []


@pytest.mark.parametrize("line", ["보고서 결론은 아직 못 봄", "질문 3회", "세특 — 고2 생명과학 (500자, 1,500바이트까지)", "교외 수학 경시대회에서 은상을 받았다고 자랑함"])
def test_lines_that_need_no_answer_are_not_told(line):
    assert missed(line, [("학생A", TEXT_31)], "", True) == []


def test_another_students_line_is_not_told():
    memo = "학생A: 거름종이 원판이 떠오르는 시간을 재자고 제안\n학생B: 시약 농도를 세 단계로 나누어 표를 만듦"
    assert missed(memo, [("학생A", TEXT_31)], "", False) == []


@pytest.mark.parametrize(("sentence", "passes"), [
    ("껍데기가 거의 녹지 않자 식초의 농도를 세 가지로 나눔.", True),
    ("자동차가 곧게 가지 않자 축을 바꾸자고 제안함.", True),
    ("싹이 거의 트지 않자 씨앗을 물에 불린 뒤 심자고 제안함.", True),
    ("친구들이 과제를 내지 않자 대신 정리함.", False),
    ("모둠원이 발표하지 않자 앞으로 나섬.", False),
    ("답을 보기 전에 두 번은 혼자 풀어 본다는 규칙을 정함.", True),
    ("쉬는 시간에 혼자 지냄.", False),
    ("틀린 문제의 풀이 과정을 매주 정리함.", True),
    ("틀린 부분을 찾아 고침.", False),
    ("이 방식을 적용하여 평균 청소 시간이 22분에서 14분으로 줄었고 다른 반에 방법을 알려 줌.", True),
    ("지각이 6회에서 1회로 줄었음.", False),
    ("관찰 시간을 48시간으로 늘림.", True),
    ("활동 범위를 늘림.", False),
])
def test_situation_is_reason_not_lack(sentence: str, passes: bool) -> None:
    """활동이 뜻대로 되지 않은 상황과 걸린 시간의 변화는 쓰고, 사람의 부족은 막는다 (새 학생 36, 41, 46)."""
    assert (lint(sentence) == []) is passes


def test_a_reason_only_asked_about_is_told():
    """물음에만 있고 문장에 없는 까닭, 짧게 적힌 뜻대로 되지 않은 결과를 알린다 (새 학생 31, 41)."""
    asked = "기포가 너무 적게 나왔을 때 측정 간격을 줄이자고 한 사람은 누구였나요?"
    assert [one.phrase for one in missed(MEMO_31, [("학생A", TEXT_31)], "", True, asked=asked)] == ["기포가 너무 적게 나와"]
    memo = "- 24시간 두기. 다음 날 봐도 거의 안 녹음"
    assert [one.phrase for one in missed(memo, [("학생A", "식초를 24시간 둠.")], "", True)] == ["거의 안 녹음"]
    assert missed(memo, [("학생A", "24시간 둔 껍데기가 거의 녹지 않자 농도를 나눔.")], "", True) == []


def test_a_noticed_cause_is_told():
    memo = "- 표를 보고 물을 너무 자주 준 것을 알아채고 주 2회로 줄임"
    assert missed(memo, [("학생A", "표를 살펴 물 주는 횟수를 주 2회로 조절함.")], "", True)[0].is_why


def test_going_together_is_a_plain_act():
    assert lint("후배의 손을 잡고 보건실까지 함께 감.") == []
    assert lint("탐구를 이어 감.") == []          # 자연스러운 우리말이다


def test_quiet_may_be_reworded_as_calm():
    """행특 세부가 '조용함 → 차분함'으로 바꾸라고 하므로 그 근거가 있으면 받는다 (새 학생 68)."""
    assert unsupported_words("차분하게 물품을 챙김.", "말은 적지만 필요한 순간 먼저 움직임. 물품을 챙김") == []
    assert unsupported_words("차분하게 물품을 챙김.", "물품을 챙김") == ["차분"]


def test_a_smaller_count_than_planned_is_told():
    """열 개를 준비해 여섯 개만 물은 일이 빠지면 다 물은 것처럼 읽힌다 (새 학생 65)."""
    memo = "- 질문지는 열 개 준비, 실제 인터뷰에서는 여섯 개만 함"
    assert [one.phrase for one in missed(memo, [("학생A", "질문 열 개를 준비하여 인터뷰함.")], "", True)] == ["여섯 개만"]
    assert missed(memo, [("학생A", "준비한 질문 열 개 가운데 여섯 개를 물음.")], "", True) == []


@pytest.mark.parametrize(("memo", "text", "passes"), [
    ("자료를 표로 정리함.", "자료를 표로 정리하고 학급 앞에서 발표함.", False),
    ("자료를 표로 정리해 친구들 앞에서 설명함.", "자료를 표로 정리하고 학급 앞에서 발표함.", True),
    ("카메라가 빛을 감지하지 않자 센서의 위치를 옮김.", "카메라가 빛을 감지하지 않자 센서의 위치를 옮김.", True),
    ("친구들이 과제를 내지 않자 알림판을 만듦.", "친구들이 과제를 내지 않자 알림판을 만듦.", False),
    ("조용한 도서관에서 책을 반납함.", "도서관에서 차분하게 책을 반납함.", False),
    ("조용히 순서를 기다림.", "차분하게 순서를 기다림.", True),
    ("사교육의 영향을 조사함.", "사교육의 영향을 조사함.", True),
    ("사교육을 받으며 공부함.", "사교육을 받으며 공부함.", False),
    ("촬영 시간을 20초로 늘림.", "촬영 시간을 20초로 늘림.", True),
])
def test_what_the_code_review_found(memo, text, passes):
    """Codex 코드 리뷰 (2026-12-30). 막을 것과 지나갈 것을 짝으로 둔다."""
    from record_check import check_entry
    assert check_entry(text, memo, 500, None, "학생A")["ok"] is passes


@pytest.mark.parametrize(("text", "passes"), [
    ("문구를 바꾼 뒤 포스터를 읽는 학생이 늘어남.", True), ("문구를 바꾼 뒤 포스터를 읽고 가는 학생이 많음.", True),
    ("캠페인 참여 인원이 늘어남.", True), ("떠드는 학생이 늘어남.", False), ("지각이 늘어남.", False),
    ("지나가는 학생의 반응이 적자 문구를 바꿈.", True),
])
def test_more_people_taking_part_is_a_result(text, passes):
    from record_lint import lint
    assert (not lint(text)) is passes

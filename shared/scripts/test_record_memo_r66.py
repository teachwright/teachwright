"""sub 검토 (2026-12-22 r66): 교사가 실제로 쓰는 여러 모양의 메모."""
import pytest

from fill_exam_key import _says_other
from fill_exam_pairs import ADMITS, _written_answers
from record_check import unsupported_words
from record_memo import has_result, memo_of

DRAFT = "실험 결과를 표로 정리하고 원인을 분석함."


@pytest.mark.parametrize("memo", [
    "채점 기준표를 보며 실험 결과를 표로 정리하고 원인을 분석하는 모습",
    "평가 기준: 자료를 분석할 수 있다. 실험 결과를 표로 정리한다. 원인을 분석한다.",
    "평가 기준\n- 자료를 분석한다\n관찰 내용\n- 실험 결과를 표로 정리함\n- 원인을 분석함",
])
def test_deeds_near_a_criterion_are_kept(memo):
    assert unsupported_words(DRAFT, memo) == []


@pytest.mark.parametrize("memo", ["학생A:\n- 결과를 표로 정리함\n학생B:\n- 포스터를 만듦", "학생A\n결과를 표로 정리함\n학생B\n포스터를 만듦", "1. 학생A - 결과를 표로 정리함\n2. 학생B - 포스터를 만듦"])
def test_another_students_lines_are_not_proof(memo):
    assert unsupported_words("포스터를 제작함.", memo_of(memo, "학생A"))
    assert unsupported_words("포스터를 제작함.", memo_of(memo, "학생B")) == []


def test_common_lines_stay_with_every_student():
    memo = "학생A:\n- 표로 정리함\n학생B:\n- 포스터를 만듦\n\n둘 다 자료를 발표함\n평가 기준: 자료를 분석한다"
    assert "발표함" in memo_of(memo, "학생A") and "평가 기준" in memo_of(memo, "학생A")


def test_lines_done_together_stay():
    memo = "학생A:\n- 표로 정리함\n학생B:\n- 포스터를 학생A와 만듦\n- 노래를 부름"
    assert "포스터" in memo_of(memo, "학생A") and "노래" not in memo_of(memo, "학생A")


def test_a_criterion_named_after_it():
    assert unsupported_words("원리를 설명함.", "- 원리를 설명할 수 있다(평가 기준)\n- 학생A는 풀이 순서를 정했어")


@pytest.mark.parametrize("said, given", [("평가 결과는 상이야", True), ("기준을 다 채웠어", True), ("수행평가 A 받음", True), ("평가 기준을 모두 만족함", True),
                                         ("결승점에 도달한 순서를 적음", False), ("목표 달성 계획표를 씀", False), ("상 단계의 문제를 골라 풂", False)])
def test_what_is_a_result(said, given):
    assert has_result("평가 기준은 '원리를 설명할 수 있다'야. " + said) is given


@pytest.mark.parametrize("memo, draft", [("책 스무 권을 읽음", "책 20권을 읽음."), ("열두 명 앞에서 말함", "12명 앞에서 말함."), ("일 년 동안 도서부", "1년간 도서부 활동을 함."),
                                         ("3월부터 12월까지 물을 줌", "꾸준히 물을 줌."), ("악기를 배움", "연주법을 습득함."), ("친구들이 쉽게 찾게 색 띠를 붙임", "친구들이 쉽게 찾을 수 있도록 색 띠를 붙임.")])
def test_the_same_fact_in_other_words(memo, draft):
    assert unsupported_words(draft, memo) == []


@pytest.mark.parametrize("memo, draft", [("2학기 3반에서 발표함", "주 3회 발표함."), ("이 문제를 풂", "2개를 풂."), ("안전을 위해 장갑을 끼고 결과를 표로 적음", "결과를 한눈에 볼 수 있도록 표로 적음.")])
def test_a_different_fact_is_told(memo, draft):
    assert unsupported_words(draft, memo)


def test_a_target_inside_another_word_is_not_said():
    assert not _says_other("철은 금속이다.", "철", ["철", "금"]) and _says_other("구리는 철과 다르다.", "구리", ["철", "구리"]) == (0, 0)


@pytest.mark.parametrize("title, line", [("[서답형 1]", "예시 답안: 먹이"), ("서답형 1 채점 기준", "예시 답안 (1): 먹이"), ("서답형 1", "정답: 먹이")])
def test_written_answers_in_other_shapes(title, line):
    assert _written_answers([{"type": "heading", "text": title}, {"type": "text", "text": line}]) == {1: "먹이"}


def test_reasons_that_admit_or_deny():
    assert ADMITS.search("오답 하나를 지울 수 있지만 둠") and not ADMITS.search("약한 단서도 없음")


def test_a_line_ending_with_names_is_not_a_label():
    memo = "학생A: 표로 정리함\n학생B: 노래를 부름\n조원: 학생A, 학생B\n포스터를 만듦"
    assert "포스터" in memo_of(memo, "학생A") and "노래" not in memo_of(memo, "학생A")

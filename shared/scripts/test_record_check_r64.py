"""바163·바164: 학생의 속마음을 짐작한 말과, 평가 기준을 학생이 한 일처럼 옮긴 말 (r63 행특 18 r8, 세특 1 r2)."""
import pytest

from record_check import check_entry, unsupported_words

MEMO = "학생B: 도서관 봉사를 맡아 매주 책장을 정리했어. 책이 섞이면 번호를 다시 붙였어."
GRADED = "학생C는 지도 그리기 수행평가에서 축척을 직접 정했고, 거리를 다시 재면서 틀린 곳을 고쳤어. 평가 기준은 '축척의 뜻을 설명하고 거리를 측정할 수 있다'야."


@pytest.mark.parametrize("text", [
    "정해 둔 차례를 중시하며 책장을 정리함.", "이용하는 사람의 편의를 중요시함.", "함께 쓰는 공간을 우선시함.", "질서에 가치를 두고 봉사함.",
    "봉사에 보람을 느끼며 책장을 정리함.", "맡은 일에 자부심을 갖고 참여함.", "책을 아끼는 마음을 지니고 정리함.", "주인 의식을 가지고 책장을 정리함.",
    "번호를 붙이는 일에 신경을 쓰는 모습을 보임.", "이용자를 염두에 두고 책장을 정리함.", "기꺼이 봉사를 맡음.",
])
def test_guessed_mind_is_blocked(text):
    assert unsupported_words(text, MEMO)


@pytest.mark.parametrize("text, memo", [
    ("차례를 중시하며 책장을 정리함.", MEMO + " 차례를 늘 중요하게 생각하더라."), ("봉사에 보람을 느낌.", MEMO + " 보람 있었다고 말했어."),
    ("여러 사람의 뜻을 모아 책장의 차례를 정함.", MEMO), ("책 '보람을 느끼는 하루'를 소개함.", MEMO + " 책 '보람을 느끼는 하루'를 소개했어."),
    ("매주 책장을 정리하고 섞인 책에 번호를 다시 붙임.", MEMO),
])
def test_words_with_proof_pass(text, memo):
    assert not unsupported_words(text, memo)


@pytest.mark.parametrize("text", ["축척의 뜻을 설명하고 거리를 측정하는 수행평가에서 축척을 직접 정함.", "축척의 뜻을 설명함."])
def test_criterion_is_not_what_the_student_did(text):
    assert any("평가 기준" in word for word in unsupported_words(text, GRADED))


@pytest.mark.parametrize("text, memo", [
    ("지도 그리기 수행평가에서 축척을 직접 정함.", GRADED),
    ("축척의 뜻을 설명함.", GRADED + " 친구들 앞에서 축척을 설명했어."),
    ("축척의 뜻을 설명함.", "학생C가 축척을 설명했어. 평가 기준은 '축척의 뜻을 설명할 수 있다'야."),
])
def test_deeds_in_the_memo_pass(text, memo):
    assert not unsupported_words(text, memo)


@pytest.mark.parametrize("result", ["이 학생은 A 수준이야.", "평가 기준에 모두 도달했어.", "18점 받았어.", "채점 결과는 '상' 등급이야."])
def test_criterion_words_are_fine_when_the_teacher_gave_the_result(result):
    """교사가 평가 결과를 주면 그 수준의 말은 평가 기준에서 옮긴다 (세부 지침의 "수행 수준" 칸)."""
    assert not unsupported_words("축척의 뜻을 설명함.", GRADED + " " + result)


# ---- sub 검토 (2026-12-22 r64)
@pytest.mark.parametrize("text, memo", [
    ("주의를 집중시키며 발표함.", "발표할 때 친구들이 집중하게 했어."),
    ("실험을 설계하고 결과를 발표함.", "성취기준 [9과12-01]에 맞춰 실험을 설계하고 결과를 발표했어."),
    ("축척의 뜻을 설명함.", "평가 기준은 축척 설명이고 학생은 축척을 설명하고 거리까지 쟀어."),
    ("축척의 뜻을 설명함.", GRADED + " 모두 해냈어."), ("축척의 뜻을 설명함.", GRADED + " 만점이야."), ("축척의 뜻을 설명함.", GRADED + " 잘했어."),
])
def test_right_sentences_the_first_draft_blocked(text, memo):
    assert not unsupported_words(text, memo)


@pytest.mark.parametrize("more", [" 실험 중 단계마다 기록했어.", " 10점 만점 수행평가야."])
def test_words_that_are_not_a_result_keep_the_check_on(more):
    assert unsupported_words("축척의 뜻을 설명함.", GRADED + more)


# ---- 독립 검토 (2026-12-22 r65): 평가 기준이 목록·두 문장이어도 읽고, 한 일이 이어지면 거기서 끊는다
DIV = "학생A: 수학 수행평가에서 나눗셈 문제를 풀었어. "


@pytest.mark.parametrize("text, more", [
    ("나눗셈 원리를 설명하고 검산함.", "학습 목표는 '나눗셈 원리를 설명하고 검산할 수 있다'야."),
    ("나눗셈 원리를 설명하고 검산함.", "채점표: 나눗셈 원리를 설명하고 검산할 수 있다"),
    ("나눗셈 원리를 설명하고 검산함.", "\n평가 기준\n- 나눗셈 원리를 설명할 수 있다\n- 검산할 수 있다"),
    ("원리를 설명함.", "평가 기준: 나눗셈 문제를 풀 수 있다. 원리를 설명하고 검산할 수 있다."),
    ("나눗셈 원리를 설명함.", "평가 기준: 학생이 나눗셈 원리를 설명할 수 있다"),
    ("나눗셈 문제를 풀고 검산함.", "평가 기준은 '원리를 설명할 수 있다', '검산할 수 있다'야."),
    ("나눗셈 원리 설명과 검산 과제를 수행함.", "평가 기준은 '나눗셈 원리를 설명하고 검산할 수 있다'야."),
    ("나눗셈 원리에 대한 설명을 함.", "평가 기준은 '나눗셈 원리를 설명할 수 있다'야."),
    ("나눗셈 원리를 설명함.", "모둠에서 역할 나누기는 잘했어. 평가 기준은 '나눗셈 원리를 설명할 수 있다'야."),
    ("나눗셈 원리를 설명함.", "10점짜리 수행평가야. 평가 기준은 '나눗셈 원리를 설명할 수 있다'야."),
    ("나눗셈 원리를 설명함.", "교사의 설명을 들은 뒤 풀었어. 평가 기준은 '나눗셈 원리를 설명할 수 있다'야."),
    ("리듬에 맞게 노래를 부르고 문제를 풂.", "평가 기준은 '리듬에 맞게 노래를 부를 수 있다'야."),
])
def test_criterion_is_read_in_every_shape(text, more):
    assert any("평가 기준에만" in word for word in unsupported_words(text, DIV + more))


@pytest.mark.parametrize("text, memo", [
    ("축척의 뜻을 설명함.", "평가 기준은 축척 설명이고 민지는 축척을 설명하고 거리까지 쟀어."),
    ("축척의 뜻을 설명함.", "평가 기준은 축척 설명인데 실제로 축척을 설명하고 거리까지 쟀어."),
    ("실험을 설계함.", "평가 기준대로, 가설을 세우고 실험을 설계하는 것까지 직접 했어."),
    ("실험을 설계하고 결과를 발표함.", "성취기준 [9과12-01] 수업에서 실험을 설계하고 결과를 발표했어."),
    ("축척을 직접 정하고 거리를 다시 측정함.", GRADED), ("키를 측정하여 기록함.", "친구들의 키를 재면서 기록했어."),
    ("필요한 자료를 찾아 정리함.", "자료를 찾아 정리했어. 평가 기준은 '자료가 필요하고 충분한지 판단한다'야."),
    ("뜀틀을 뛰어넘는 동작을 연습함.", "뜀틀 넘기를 연습했어."), ("동아리 부원만으로 연습 일정을 정함.", "동아리 부원끼리 연습 일정을 정했어."),
    ("체육대회 입장 순서를 안내함.", "체육대회 때 반 들어가는 순서를 안내했어."), ("실험을 3회 반복함.", "실험을 세 번 반복했어."),
    ("환경 오염에 대한 우려 사항을 발표함.", "환경 오염 걱정거리를 발표했어."), ("읽은 책을 한 줄로 간추려 소개함.", "읽은 책을 한 줄로 소개했어."),
    ("매주 꾸준히 책장을 정리함.", MEMO), ("투표로 함께 정하는 절차를 거침.", "투표로 정함."), ("2학년 때 줄넘기를 연습함.", "2학년 3반 학생A: 줄넘기를 연습했어."),
    ("누구나 책을 쉽게 찾을 수 있도록 책장을 정리함.", MEMO + " 다들 쉽게 찾게 하려고 그랬대."),
])
def test_right_sentences_from_the_review_pass(text, memo):
    assert not unsupported_words(text, memo)


@pytest.mark.parametrize("text", [
    "함께 정한 절차에 따라 책장을 정리함.", "함께 쓰는 공간의 소중함을 알고 책장을 정리함.", "차례의 중요성을 인식하고 책장을 정리함.", "봉사에 의욕을 보이며 책장을 정리함.",
    "이용자를 돕고 싶은 마음으로 책장을 정리함.", "책을 아끼며 책장을 정리함.", "이용자의 편의를 목표로 책장을 정리함.", "이용자를 위한 책장 정리를 맡음.",
    "책의 자리를 알아보고자 번호를 다시 붙임.", "차례를 지키려 번호를 다시 붙임.", "책이 자주 섞이기에 번호를 다시 붙임.", "책장을 정리하여 도서관 이용에 기여함.", "집중력을 발휘하여 책장을 정리함.",
])
def test_more_made_up_words_are_blocked(text):
    assert unsupported_words(text, MEMO)


@pytest.mark.parametrize("more", [" 별명을 책벌레라고 지었어.", " 사서 선생님이 한번 해 보게 했어.", " 1학년을 위한 책이 많았어.", " 발표를 잘하려고 대본을 외웠어."])
def test_an_unrelated_purpose_is_no_proof(more):
    assert unsupported_words("누구나 쉽게 찾을 수 있도록 책장을 정리함.", MEMO + more)


@pytest.mark.parametrize("text, memo", [
    ("조장을 맡아 주도적으로 조를 이끎.", "제주도 수학여행에서 조장을 맡았어."), ("잎을 관찰하는 태도가 바름.", "잎의 모양과 형태도 그렸어."),
    ("인내를 갖고 관찰함.", "관찰 일지 확인 내용을 적었어."), ("주 3회 줄넘기를 연습함.", "2학년 3반 학생A: 줄넘기를 연습했어."),
])
def test_a_piece_of_another_word_is_no_proof(text, memo):
    assert unsupported_words(text, memo)


def test_only_the_students_own_memo_is_proof():
    memo = "청소와 급식 당번 활동이야.\n학생A: 책임감 있게 청소 당번을 했어. 실험을 설계했어.\n학생B: 급식 당번을 했어.\n모두 2026학년도 1학기 활동이야."
    text = "책임감 있게 급식 당번을 맡고 실험을 설계함."
    assert set(check_entry(text, memo, 500, None, "학생B, 국어 세특")["unsupported"]) >= {"책임감"}
    assert check_entry("1학기에 급식 당번을 맡음.", memo, 500, None, "학생B, 국어 세특")["unsupported"] == []
    assert check_entry("책임감 있게 청소 당번을 하고 실험을 설계함.", memo, 500, None, "학생 A")["unsupported"] == []
    assert check_entry(text, memo, 500, None)["unsupported"] == []


@pytest.mark.parametrize("other, passes", [
    ("학생B: 토론 자료를 표로 정리함 (학생A도 참여)", True), ("학생B: 학생 A와 같이 토론 자료를 표로 정리함", True),
    ("학생B: 모둠원 모두 토론 자료를 표로 정리함", True), ("학생B: 학생C와 함께 토론 자료를 표로 정리함", False),
    ("학생B: 토론 자료를 표로 정리함", False), ("학생B: 학생A와 달리 토론 자료를 표로 정리함", False)])
def test_another_students_line_counts_only_when_done_together(other, passes):
    found = check_entry("토론 자료를 표로 정리함.", f"학생A: 질문을 적어 발표함.\n{other}", None, None, "학생A, 국어 세특")["unsupported"]
    assert (found == []) is passes, found


@pytest.mark.parametrize("draft, memo, passes", [
    ("고르게 살피고 절차에 따라 학급의 뜻을 모음.", "의견을 투표로 정함.", False), ("투표로 정하는 절차에 따라 회의를 이끎.", "의견을 투표로 정함.", True),
    ("실험 절차에 따라 용액을 섞음.", "실험 순서대로 용액을 섞음.", True),
    ("투표 절차에 따라 결정함.", "의견을 투표로 정함.", True), ("투표로 정하는 회의 절차에 따라 결정함.", "의견을 투표로 정함.", True), ("투표로 정하며, 이러한 절차에 따라 회의를 이끎.", "의견을 투표로 정함.", True),
    ("실험 절차에 따라 용액을 섞음.", "실험 설명서대로 용액을 섞음.", True), ("토론 절차에 따라 발언함.", "입론, 반론, 최종 발언 순으로 말함.", True), ("안전 절차에 따라 실험함.", "안전 수칙을 지키며 실험함.", True),
    ("회의 절차에 따라 의견을 모음.", "의견을 투표로 정함.", False), ("민주적 절차에 따라 의견을 모음.", "의견을 투표로 정함.", False)])
def test_an_unnamed_procedure_needs_proof(draft, memo, passes):
    """r68 행특 18 r1."""
    assert ("절차에 따라" not in unsupported_words(draft, memo)) is passes

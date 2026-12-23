"""바151 (r57 11사례×10, 세특 17 r5): 메모 "변인 통제표를 스스로 고쳐 발표했어"에 없는 "조작 변인과 통제 변인을 구분하여 정리하는",
"실험 설계를 발표"가 붙었는데 메모 대조가 막지 않았다.

원인: 메모 대조(unsupported_words)는 평가어·역량어 목록과 숫자·날짜만 보았다. 활동과 교과 내용 낱말은 보지 않았다.
고침: 활동 낱말(설계·제작·조사 등)과 탐구 용어(조작 변인·가설 등)가 문장에 있으면 메모에 같은 뜻의 말이 있어야 한다.
메모의 말을 바꿔 쓴 것("만들었어" → 제작, "그렸어" → 포스터를 제작)과 꾸미는 말("실험 설계의 변인 통제표")은 지난다."""
import pytest

from record_check import unsupported_words

MEMO = "중2 과학 세특 써 줘. 민준(가명)은 광합성 실험에서 변인 통제표를 스스로 고쳐 발표했어."


def test_r5_added_inquiry_terms_and_design_activity_are_blocked():
    draft = "광합성 실험에서 조작 변인과 통제 변인을 구분하여 정리하는 변인 통제표를 스스로 수정하고, 수정한 변인 통제표를 바탕으로 실험 설계를 발표함."
    found = unsupported_words(draft, MEMO)
    assert {"조작 변인", "통제 변인", "설계를"} <= set(found)


@pytest.mark.parametrize("draft", [
    "광합성 실험 활동에서 실험 설계의 변인 통제표를 스스로 수정하고 수정한 내용을 발표함.",          # 지난 통과 답변: 꾸미는 말
    "광합성 실험에서 변인 통제표를 스스로 고쳐 발표함.",
])
def test_memo_facts_reworded_pass(draft):
    assert unsupported_words(draft, MEMO) == []


@pytest.mark.parametrize("memo, draft", [
    ("학생L은 '복도 안전' 캠페인 포스터를 그렸어.", "복도 안전 캠페인에서 포스터를 제작함."),
    ("모둠이 탐구 계획을 짜고 실험했어.", "모둠원과 실험을 설계하고 수행함."),
    ("지역 문제를 찾아보고 신문을 만들었어.", "지역 문제를 조사하여 신문을 제작함."),
    ("대조군을 두고 가설을 세워 실험함.", "가설을 세우고 대조군을 두어 실험함."),
])
def test_activity_words_with_memo_proof_pass(memo, draft):
    assert unsupported_words(draft, memo) == []


@pytest.mark.parametrize("memo, draft, word", [
    ("광합성 실험 결과를 표로 정리했어.", "광합성 실험 결과를 표로 정리하고 보고서를 작성함.", "보고서"),
    ("책을 읽고 소감을 말했어.", "책을 읽고 저자와 면담을 진행함.", "면담"),
    ("실험 결과를 정리했어.", "실험 결과를 정리하고 가설을 검증함.", "가설"),
    ("모둠 토의에서 의견을 정리했어.", "모둠 토의 결과를 바탕으로 캠페인을 기획함.", "캠페인"),
])
def test_activity_words_without_memo_proof_are_blocked(memo, draft, word):
    assert word in unsupported_words(draft, memo)

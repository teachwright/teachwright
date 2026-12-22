"""바148 (r56 11사례×10, 세특 1 r8): 고칠 대상을 가리키는 말.

"검산하면서 자기 풀이에서 고칠 곳을 스스로 찾아 수정하여 풀이를 완성함."이 통과했다. 바140은 잘못을 가리키는 말(잘못, 틀린, 오류)과
"풀이를 수정함"만 막아, "고칠 곳"처럼 고칠 대상을 가리키는 말과 "풀이에서 … 수정"이 빠졌다.
main 결정 (2026-12-20): 학생 자신의 풀이·답·계산·과제를 대상으로 한 고침·수정·보완과, "고칠 곳"·"틀린 곳"·"잘못된 부분"·
"맞지 않는 부분"처럼 고칠 대상을 가리키는 말을 같은 종류로 막는다. 글·자료를 의견에 따라 다듬은 "수정함"은 둔다.
"""
from record_lint import lint

PRIOR = "고치기 전의 잘못"


def prior(text: str) -> bool:
    return any(issue.get("kind") == PRIOR for issue in lint(text))


def test_r8_sentence_is_blocked():
    assert prior("검산하면서 자기 풀이에서 고칠 곳을 스스로 찾아 수정하여 풀이를 완성함.")


def test_words_that_point_at_what_to_fix_are_blocked():
    for text in ("자기 풀이에서 고칠 곳을 찾아 다시 풀이함.", "고쳐야 할 부분을 표시하며 검산함.", "계산에서 맞지 않는 부분을 찾아 다시 계산함.",
                 "수정할 곳을 스스로 찾아 풀이를 완성함.", "보완할 점을 찾아 과제를 다시 제출함.", "검산하여 맞지 않는 곳을 확인함."):
        assert prior(text), text


def test_fixing_own_solution_answer_calculation_or_task_is_blocked():
    for text in ("검산하면서 자기 풀이에서 단계를 수정하여 완성함.", "계산 과정에서 값을 보완하여 답을 구함.", "자신의 과제를 다시 살펴 수정하여 제출함."):
        assert prior(text), text


def test_drafting_and_feedback_on_others_still_pass():
    for text in ("동료 의견을 받아 글의 결론을 수정함.", "피드백을 반영하여 보고서를 수정하고 보완함.", "광합성 실험에서 변인 통제표를 스스로 수정하여 발표함.",
                 "친구의 보고서에서 보완할 점을 찾아 제안함.", "다른 모둠의 발표를 듣고 보완할 점을 질문함.", "검산 과정에서 풀이 단계를 점검하여 나눗셈 결과를 확인함.",
                 "모둠 과제를 해결하는 방법을 정리함.", "기사 속 맞지 않는 부분을 찾아 출처와 비교함."):
        assert not prior(text), text

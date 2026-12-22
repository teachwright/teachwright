"""메모에 없는 성취기준 코드를 적으면 맞는지 묻는다 (r62 세특 13 r4·r8·r10, sub 검토)."""

import pytest

from answer_named import code_check

lookup = lambda code: "문장" if code in ("[10통사1-01-02]", "[10통사2-01-02]") else None
STATED = "- 성취기준: 2022 개정 통합사회1의 코드는 [10통사1-01-02]입니다. 주신 코드에는 과목 번호 1이 빠져 있습니다."


def test_a_code_the_teacher_did_not_give_needs_a_question():
    note, problems = code_check(lookup, STATED, "학생L: 자료 두 개를 비교함")
    assert note == "" and "[10통사1-01-02]" in problems[0] and "묻" in problems[0]


@pytest.mark.parametrize("asked", [
    "1. 이 수행평가의 성취기준이 [10통사1-01-02]가 맞나요?", "1. 이 과제의 성취기준 코드와 역량 이름을 알려 주세요.",
    "- 이 성취기준이 맞는지는 [확인 필요]입니다.", "1. 성취기준이 [10통사1-01-02]가 맞는지 평가계획에서 확인해 주세요.",
])
def test_asking_is_enough(asked):
    note, problems = code_check(lookup, f"{STATED}\n{asked}", "학생L: 자료 두 개를 비교함")
    assert problems == [] and "대조했습니다" in note


def test_a_code_used_only_for_reference_is_not_asked():
    assert code_check(lookup, "- 성취기준 [10통사1-01-02]를 과제 이해에 참고함", "학생L: 자료를 비교함")[1] == []


def test_the_teachers_own_code_is_not_asked_again():
    assert code_check(lookup, STATED, "성취기준 [10통사1-01-02]")[1] == []


@pytest.mark.parametrize("memo", ["성취기준은 10통사1-01-02야", "[10통사1 - 01 - 02]"])
def test_the_teachers_code_in_another_shape(memo):
    assert code_check(lookup, STATED, memo)[1] == []

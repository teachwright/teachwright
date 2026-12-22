"""시험지 답변이 문항 간 단서를 남긴 채 낸다고 적으면 막는다 (r62 문항 1 r5)."""

import pytest

from answer_rules import check_answer
from answer_sources import load_source

CLUE = "단서를 남긴 채"


def found(text, skill="assessment-items"):
    return any(CLUE in one for one in check_answer(text, load_source(skill)))


@pytest.mark.parametrize("line", [
    "정답을 바로 알려 주는 곳은 없지만, 5번에 약한 단서가 남아 있습니다(아래 확인 필요).",
    "- [확인 필요] 5번의 약한 단서: 서답형 3은 전자 수가 변해 이온이 되는 상황이라 5번의 전자 선지를 지우는 데 도움이 될 수 있습니다",
    "- 3번과 9번 사이의 단서는 그대로 두었습니다.",
])
def test_answer_that_leaves_a_clue_is_sent_back(line):
    assert found(line)


@pytest.mark.parametrize("line", [
    "- 고친 뒤 다시 검토하여 남은 단서가 없음을 확인했습니다.",
    "- 문항 간 단서는 모든 문항 쌍을 대조했고, 남은 단서는 없습니다.",
    "| 6번 | 원소마다 양성자 수만 다르게 보여 5번의 약한 단서가 됨 | 표에 전자 수를 함께 넣음 |",
    "- [확인 필요] 서술형(서답형 4)은 단서를 없애려고 '설계된 실험의 결과 예상과 해석'으로 냈습니다.",
    "- 단서가 남아 있지 않은지 두 번 검토했습니다.",
])
def test_answer_that_removed_clues_passes(line):
    assert not found(line)


def test_other_skills_are_not_checked():
    assert not found("약한 단서가 남아 있습니다.", "worksheet")


@pytest.mark.parametrize("line", [
    "- 단서가 남아 있는지 모든 쌍을 다시 대조했고, 없었습니다.", "- 단서가 남았는지 두 번 확인했습니다.",
    "- 처음에는 5번에 단서가 남아 있어 표를 바꿨습니다.", "- 단서를 그대로 두지 않고 자료를 바꿨습니다.", "- [확인 필요] 문항 간 단서: 없음",
])
def test_words_about_removed_clues_pass(line):
    """sub 검토: 단서를 없앤 바른 답도 막았다."""
    assert not found(line)


@pytest.mark.parametrize("line", ["- 5번에 약한 단서가 있습니다.", "- 약한 단서가 하나 남아 있습니다.", "- 단서를 완전히 없애지 못했습니다."])
def test_other_ways_to_leave_a_clue(line):
    assert found(line)

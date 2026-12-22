"""인정 범위의 본보기 답, "그대로", 앞 물음에서 구한 값, 매겨 보지 않은 칸 (r83 문항 1). 소재는 시험 문제와 다르다."""
import pytest

from fill_exam_copied import accepted_copies, copied_cell
from fill_exam_parse import WRITTEN
from fill_exam_trial import open_trials
from test_fill_exam_reason_r82 import ITEM, LOCK, LOCK_LEVELS, lock_faults
from test_fill_exam_trial_r76 import GOOD, LEVELS, changed, faults

TWO = {"type": WRITTEN, "stem": "두 자물쇠가 같은 종류라는 말이 옳지 않은 까닭을, 종류를 정하는 것이 무엇인지 밝혀 설명하시오.",
       "box": ["자물쇠 가: 홈 4개, 구멍 6개", "자물쇠 나: 홈 5개, 구멍 6개"]}


@pytest.mark.parametrize("told, count", [
    ("인정 범위: '홈의 수가 4개와 5개로 다르므로 서로 다른 종류이다'처럼 쓴 답은 만점으로 인정한다.", 1),
    ("인정 범위: '홈의 수가 다르기 때문이다'처럼 홈을 짚은 답은 만점을 준다.", 1),
    ("인정 범위: '홈의 수가 달라서 다른 종류이다'라고 쓴 답은 2점을 준다.", 1),
    ("'홈의 수가 다르기 때문이다'라고만 쓴 답은 인정하지 않는다.", 0),
    ("'홈의 수가 다르기 때문이다'라고만 쓴 답은 0점으로 한다.", 0),
    ("'홈의 수가 다르면 다른 종류이다'도 인정한다.", 0),
    ("'홈의 수가 종류를 정한다'처럼 뜻이 같으면 인정한다.", 0),
    ("'홈의 수가 달라야 다른 종류이다'도 만점으로 인정한다.", 0),
    ("'같은 홈' 대신 '같은 파임'이라고 쓴 답도 인정한다.", 0),
    ("'홈의 수가 다르다'도 인정한다.", 0),
    ("'홈의 수가 다르기 때문이다'라고만 쓴 답은 만점을 주지 않는다.", 0),
    ("'홈의 수가 다르기 때문이다'라고만 쓴 답은 만점으로 보지 않는다.", 0),
    ("'홈의 수가 다르기 때문이다'라고만 쓴 답은 만점에서 제외한다.", 0),
    ("'홈의 수가 다르기 때문이다'라고만 쓴 답은 4점을 받을 수 없다.", 0),
    ("'홈의 수가 다르기 때문이다'라고 쓴 답은 감점하지 않는다.", 1),
    ("'홈의 수가 종류를 정한다'고 쓰고 '홈의 수가 다르므로 다른 종류이다'라고 이어 쓴 답은 만점으로 인정한다.", 0),
    ("'다른 종류이다. 홈의 수가 다르기 때문이다.'라고 쓴 답은 만점으로 한다.", 1),
    ("'홈의 수가 4개와 5개로 달라 다른 종류이다'라고 쓴 답은 만점으로 한다.", 1),
    ("'같은 홈이므로 자물쇠 가처럼 열린다'처럼 이어 쓴 답은 관계를 밝힌 것으로 본다.", 0),
    ("'홈이 같지 않으므로 다른 종류이다'처럼 쓴 답은 까닭을 밝힌 것으로 본다.", 1),
    ("'(+)홈을 가진 자물쇠가 다르다'라고 쓴 답은 만점으로 한다.", 0),
    ("'열쇠가 돌아가지 않으므로 다른 종류이다'도 인정한다.", 0),
])
def test_an_accepted_answer_that_only_compares_the_data_is_told(told, count):
    assert len(accepted_copies(told, TWO)) == count


def test_equal_values_are_also_compared():
    item = {"type": WRITTEN, "stem": "자물쇠 다가 어떻게 될지 예상하고 까닭을 쓰시오.", "box": ["자물쇠 가(홈 4개): 작동했다.", "자물쇠 다(홈 4개): 아직 시험하지 않았다."]}
    assert accepted_copies("'같은 홈이므로 자물쇠 가처럼 작동할 것이다'와 같이 이어 쓴 답은 관계를 밝힌 것으로 본다.", item)


def test_the_accepted_range_is_checked_with_the_record():
    key = [{"type": "heading", "text": "서답형 1 채점 기준"}, {"type": "table", "rows": [["자물쇠", *row] for row in LOCK_LEVELS]},
           {"type": "paragraph", "text": "인정 범위: '홈의 수가 4개로 같으므로 자물쇠 가이다'도 만점으로 인정한다."}]
    assert any("인정 범위" in line and "홈의 수가 4개로" in line for line in open_trials([("1번", ITEM)], {"1": [LOCK]}, key))


@pytest.mark.parametrize("cell, told", [
    ("홈의 수가 그대로임을 썼으나 어떤 자물쇠인지 쓰지 않음", True),
    ("홈의 수가 그대로라고 썼으나 어떤 자물쇠인지 쓰지 않음", True),
    ("홈의 수가 변하지 않았음을 썼으나 어떤 자물쇠인지 쓰지 않음", True),
    ("종류는 홈의 수로 정해지는데 홈의 수가 그대로임을 썼으나 어떤 자물쇠인지 쓰지 않음", False),
])
def test_a_value_that_stays_is_a_comparison(cell, told):
    item = {"type": WRITTEN, "stem": "바꾼 자물쇠가 어떤 자물쇠인지 판단하시오.", "box": ["처음: 홈 4개, 구멍 6개", "바꾼 방법: 구멍을 1개 더 뚫었다."]}
    assert copied_cell(cell, item) is told


def test_the_copied_answer_can_say_a_value_stays():
    assert lock_faults("자물쇠 가이다. 홈이 4개 그대로이다.") == []


SOLVED = {"type": WRITTEN, "stem": "물음에 답하시오.\n(1) 넣은 추의 수를 구하고 과정을 쓰시오.\n(2) 기우는 쪽을 쓰고 추와 구슬의 수를 비교하여 까닭을 쓰시오.",
          "box": ["처음에는 양쪽이 수평이었다.", "구슬 2개를 뺐더니 구슬은 10개이다."]}


def test_a_value_from_an_earlier_question_is_given():
    cell = "추의 수가 구슬의 수보다 많다고 썼으나 기우는 쪽을 빠뜨림"
    assert copied_cell(cell, SOLVED)
    assert not copied_cell(cell, {**SOLVED, "stem": "기우는 쪽을 쓰고 추와 구슬의 수를 비교하여 까닭을 쓰시오."})


THREE = (LEVELS[0], ("3점", "가까이 놓인 용수철끼리 비슷하게 늘어난다고 썼으나 늘어난 길이를 밝히지 않음"), *LEVELS[1:])


def rest(*rows):
    return {**GOOD, "다른 칸": [list(row) for row in rows]}


def test_every_partial_cell_is_tried():
    assert any("다른 칸" in line and "가까이 놓인" in line for line in faults(GOOD, THREE))
    row = ("㉠이다. 가까이 놓인 용수철끼리 비슷하게 늘어난다.", 3, "가까이 놓인 용수철끼리")
    assert faults(rest((*row, "맞는 까닭을 일부만 씀")), THREE) == []
    assert any("틀린 말" in line and "0점" in line for line in faults(rest((*row, "틀린 말이 있음")), THREE))
    assert faults(rest((*row, "까닭은 맞고 어법, 분량, 형식만 어긋남")), THREE) == []
    assert any("자료를 견준 말뿐" in line and "0점" in line for line in faults(rest((*row, "자료를 견준 말뿐")), THREE))
    assert any("넷째 자리" in line for line in faults(rest(row), THREE))
    assert any("칸의 말" in line for line in faults(rest((row[0], 3, "없는 칸의 말임", "맞는 까닭을 일부만 씀")), THREE))


@pytest.mark.parametrize("told", ["글", [["답", 3]], {"답": 3}, [None], 3])
def test_a_broken_rest_is_told_without_an_error(told):
    assert any("다른 칸" in line for line in faults({**GOOD, "다른 칸": told}, THREE))


def test_both_sides_of_or_are_tried():
    levels = (LEVELS[0], ("2점", "늘어난 길이는 견주었으나 고른 것을 쓰지 않거나, 까닭으로 굵기만 씀. 또는 두 용수철의 색을 함께 씀"), LEVELS[2])
    record = changed(다른_까닭=["㉠이다. 더 가늘기 때문이다.", 2, "까닭으로 굵기만 씀"])
    assert any("색을 함께" in line for line in faults(record, levels))

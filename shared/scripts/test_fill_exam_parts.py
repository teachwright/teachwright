"""바184: 한 서답형 안의 물음끼리 단서를 대조한 기록 (r84 문항 1 r4 서답형 1). 소재는 시험 문제와 다르게 한다."""
import pytest

from fill_exam_judge import FillError
from fill_exam_pairs import check_clues, open_pairs, teacher_notes
from fill_exam_parts import questions
from test_fill_exam_pairs import ITEMS, code_of, named

LEAK = {"type": "written", "stem": "다음은 두 자물쇠의 자료이다. (1) 갑의 말이 옳은지 판단하고, 그 까닭을 쓰시오. (2) 자물쇠 B가 자물쇠 A보다 늦게 열리는 까닭을 설명하시오."}
NEAR = {"fact": "자물쇠는 톱니의 수로 여는 데 걸리는 시간이 정해진다", "near": {"1": "지도의 선 이름만 묻고 자물쇠는 나오지 않음"}}
FULL = {"1": "(2)의 \"자물쇠 A보다 늦게 열리는\"은 시간만 말하고 갑의 말과 다른 내용임", "2": "(1)의 \"갑의 말이 옳은지 판단하고\"는 여는 시간의 원리를 말하지 않음"}


def told(parts, item=LEAK):
    items = [ITEMS[0], item]
    first = {"fact": "높이가 같은 곳을 이은 선은 등고선이다", "near": {"2": "자물쇠를 묻고 지도의 선은 나오지 않음"}}
    record = NEAR if parts is None else {**NEAR, "parts": parts}
    return "\n".join(open_pairs(named(items), {"code": code_of(items), "items": {"1": first, "2": record}}))


def test_questions_of_one_item_must_be_compared():
    line = told(None)
    assert "물음이 2개" in line and '"parts"' in line


def test_the_words_before_the_reason_are_quoted():
    assert "자물쇠 B가 자물쇠 A보다 늦게 열리는 까닭" in told(None)


def test_a_full_record_passes():
    assert told(FULL) == ""


@pytest.mark.parametrize("reason", ["", "문제없음", "두 물음은 서로 다른 내용을 물어서 답이 드러나지 않음", "(2)의 \"늦게 열리는 까닭\"이 답을 조금 알려 주지만 점수에는 들지 않음"])
def test_a_poor_reason_is_blocked(reason):
    assert "(1):" in told({**FULL, "1": reason})


def test_quoting_its_own_words_is_not_a_comparison():
    assert "(1):" in told({**FULL, "1": "\"갑의 말이 옳은지 판단하고\"만 묻고 있어 답이 드러나지 않음"})


def test_an_unknown_question_is_told():
    assert "없는 물음: 3" in told({**FULL, "3": "(1)의 \"갑의 말이 옳은지\"만 말함"})


def test_first_notice_also_asks_for_the_questions():
    assert "물음이 2개" in "\n".join(open_pairs(named([ITEMS[0], LEAK]), None))


def test_the_teachers_word_is_kept_and_told():
    parts = {**FULL, "1": "교사가 정함: 두 물음을 그대로 두라고 함"}
    assert told(parts) == ""
    assert "물음 (1)" in teacher_notes({"items": {"2": {**NEAR, "parts": parts}}})[0]


def test_parts_must_be_written_as_texts():
    with pytest.raises(FillError):
        check_clues({"items": {"1": {"parts": {"1": 3}}}})


@pytest.mark.parametrize("stem, count", [
    ("용수철의 길이를 쓰시오.", 0),
    ("용수철의 길이를 쓰고, 그 까닭을 설명하시오.", 0),
    ("용수철을 고르시오. (단, 까닭도 쓰시오.)", 0),
    ("(1) 길이를 쓰고, (2) 까닭을 설명하시오.", 2),
    ("(1) 길이를 쓰고(5점), (2) 까닭을 설명하시오(5점).", 2),
    ("물음에 답하시오. (1) 이 용수철의 길이를 쓰시오. (2) (1)에서 구한 길이로 무게를 구하시오.", 2),
    ("용수철의 길이를 쓰시오. 또 무게를 구하시오.", 2),
    ("(1) 길이를 평가하고, (2) 까닭을 서술하시오.", 2),
    ("(1) 길이는 얼마인가? (2) 까닭은 무엇인가?", 2),
    ("(1) 길이를 쓰세요. (2) 까닭을 쓰세요.", 2),
    ("(1) 계획의 잘못을 쓰시오. (2) (1)처럼 고쳐 계획을 다시 쓰시오.", 2),
    ("용수철의 길이를 쓰시오. 그 까닭을 한 문장으로 쓰시오.", 2),
    ("용수철의 길이를 쓰시오. (답만 쓰시오.)", 0),
    ("용수철의 길이를 쓰시오. 2문장 이내로 쓰시오.", 0),
    ("용수철의 길이를 쓰시오. 단, 영어로 쓰시오.", 0),
    ("다음 물음에 답하시오. 용수철의 길이를 쓰시오.", 0),
    ("(1) 용수철을 고르고 길이를 잰다. (2) 추를 고르고 무게를 잰다. 결과를 쓰시오.", 0),
])
def test_questions_are_counted(stem, count):
    assert len(questions({"type": "written", "stem": stem})) == count


def test_steps_of_an_experiment_are_not_questions():
    item = {"type": "written", "stem": "용수철의 길이를 쓰시오.", "box": ["(1) 용수철을 매단다.", "(2) 추를 건다."]}
    assert questions(item) == {}


def test_questions_in_the_box_are_found():
    item = {"type": "written", "stem": "물음에 답하시오.", "box": ["<물음>", "(1) 길이를 쓰시오.", "(2) 까닭을 쓰시오."]}
    assert set(questions(item)) == {"1", "2"}


def test_choice_items_are_not_asked():
    assert questions({"type": "choice", "stem": "(1) 쓰시오. (2) 쓰시오."}) == {}


def test_conditions_in_the_box_are_not_questions():
    assert questions({"type": "written", "stem": "길이를 쓰시오.", "box": ["<조건>", "(1) 단위를 쓰시오.", "(2) 식을 쓰시오."]}) == {}


THREE = {"type": "written", "stem": "(1) 갑의 말이 옳은지 판단하시오. (2) 자물쇠의 톱니 수를 쓰시오. (3) 자물쇠 B가 자물쇠 A보다 늦게 열리는 까닭을 쓰시오."}


def test_the_question_that_tells_a_fact_must_be_the_one_quoted():
    rest = {"2": "(3)의 \"자물쇠 A보다 늦게 열리는\"은 톱니의 수를 말하지 않음", "3": "(1)의 \"갑의 말이 옳은지\"는 여는 시간을 말하지 않음"}
    assert "(3)의 말을" in told({**rest, "1": "(2)의 \"자물쇠의 톱니 수\"는 갑의 말을 다루지 않아 답이 드러나지 않음"}, THREE)
    assert told({**rest, "1": "(3)의 \"자물쇠 A보다 늦게 열리는\"은 갑의 말과 다른 내용임"}, THREE) == ""


def test_the_reason_for_ones_own_answer_tells_no_fact():
    item = {"type": "written", "stem": "(1) 길이를 쓰시오. (2) 무게를 쓰고, 그렇게 판단한 까닭을 쓰시오."}
    assert "사실로 알려 줍니다" not in told(None, item)


def test_a_paper_with_one_item_is_asked_too():
    assert "물음이 2개" in "\n".join(open_pairs(named([LEAK]), None))
    assert open_pairs(named([LEAK]), {"items": {"1": {**NEAR, "parts": FULL}}}) == []


def test_questions_after_a_condition_are_found():
    item = {"type": "written", "stem": "물음에 답하시오.", "box": ["<조건>", "한 문장으로 쓸 것", "(1) 길이를 쓰시오.", "(2) 까닭을 쓰시오."]}
    assert set(questions(item)) == {"1", "2"}


def test_leaving_it_to_the_teacher_needs_a_reason():
    assert open_pairs(named([LEAK]), {"items": {"1": {**NEAR, "parts": {**FULL, "1": "교사가 정함:"}}}})
    assert open_pairs(named([LEAK]), {"items": {"1": {**NEAR, "parts": {**FULL, "1": "교사가 정함: 뜨는지는 앞 시간에 이미 실험으로 본 내용임"}}}}) == []

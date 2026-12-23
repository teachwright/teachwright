"""수 선지 순서: 한글 수식 분수·대분수·음수를 값으로 읽어 작은 수부터 놓는지 본다 (바147부터 fill_exam_key가 늘 정렬한다)."""
import pytest

from fill_exam_key import BasisError, arranged_order, basis_of


def order(choices: list[str], **extra) -> list[int]:
    return arranged_order({"type": "combo_table", "stem": "가", "points": 3, "choices": choices, "answer": 1, **extra})


@pytest.mark.parametrize("choices", [
    ["{{1/4}}", "{{1/3}}", "{{1/2}}", "{{2/3}}", "{{3/4}}"],
    ["{{1 1/4}}", "{{1 7/12}}", "{{2 1/3}}", "{{2 1/2}}", "{{3}}"],
    ["{{-2/3}}", "{{-1/2}}", "{{-1/4}}", "{{1/4}}", "{{1/2}}"],
    ["-1", "{{-1/2}}", "0", "0.75", "{{4/3}}"],
    ["{{1/2}}", "0.6", "{{2/3}}", "0.75", "1"],
])
def test_ordered_fraction_choices_stay(choices):
    assert order(choices) == [0, 1, 2, 3, 4]


@pytest.mark.parametrize("choices, expected", [
    (["{{3/4}}", "{{1/3}}", "{{1/2}}", "{{2/3}}", "{{1/4}}"], [4, 1, 2, 3, 0]),
    (["{{1 7/12}}", "{{1 1/4}}", "{{2}}", "{{3}}", "{{4}}"], [1, 0, 2, 3, 4]),
    (["{{-1/4}}", "{{-2/3}}", "{{1/4}}", "{{1/2}}", "{{3/4}}"], [1, 0, 2, 3, 4]),
    (["0.8", "{{1/2}}", "{{2/3}}", "{{3/4}}", "1"], [1, 2, 3, 0, 4]),
])
def test_unordered_fraction_choices_are_moved_to_value_order(choices, expected):
    assert order(choices) == expected


def test_units_of_one_kind_are_compared_as_values():
    """앞머리 수만 보면 1 km가 10 m 앞에 온다 (r56 r8 11번)."""
    assert order(["1 km", "1 m", "100 m", "10 km", "10 m"]) == [1, 4, 2, 0, 3]


def test_unreadable_math_asks_for_order_by_and_takes_the_steps():
    with pytest.raises(BasisError, match="order_by"):
        basis_of({"type": "combo_table", "stem": "가", "choices": ["{{sqrt 2}}", "{{sqrt 3}}", "{{pi}}", "{{sqrt 5}}", "{{sqrt 7}}"], "answer": 1})
    assert order(["{{sqrt 3}}", "{{sqrt 2}}", "{{pi}}", "{{sqrt 5}}", "{{sqrt 7}}"], order_by="값", steps=[2, 1, 4, 3, 5]) == [1, 0, 3, 2, 4]

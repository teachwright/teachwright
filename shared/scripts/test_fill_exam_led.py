"""맞는 답에 자료의 값이나 이름표를 견준 말만 붙인 답의 점수 (r85 문항 1). 소재는 시험 문제와 다르다."""
import pytest

from fill_exam_copied import accepted_copies, copied_cell
from fill_exam_led import answers_with_data, led_by_compare, led_faults, shares_label, swapped_for_counts
from fill_exam_parse import WRITTEN

SCALE = {"type": WRITTEN, "stem": "양쪽의 추의 수와 구슬의 수를 각각 구하여 쓰고, 저울이 기우는 쪽과 그 까닭을 두 수를 비교하여 쓰시오.",
         "box": ["처음에는 추와 구슬이 8개씩 있었다.", "구슬 2개를 더 얹었다."]}
GIVEN = {"type": WRITTEN, "stem": "저울이 기우는 쪽과 그 까닭을 쓰시오.", "box": ["추 8개, 구슬 10개"]}
WOOD = {"type": WRITTEN, "stem": "나무 라와 성질이 비슷한 나무를 고르고, 등급과 성질이 어떤 관계인지 밝혀 까닭을 쓰시오.",
        "box": ["나무 가: 2등급, 물에 뜬다.", "나무 나: 3등급", "나무 라: 2등급"]}


@pytest.mark.parametrize("item", [SCALE, GIVEN])
@pytest.mark.parametrize("cell, told", [
    ("오른쪽이라고 쓰고, 구슬의 수가 추의 수보다 많기 때문이라고 씀", True),
    ("오른쪽이라고 쓰고, 구슬 10개가 추 8개보다 많음을 까닭으로 씀", True),
    ("구슬의 수가 추의 수보다 많아서 오른쪽이라고 씀", True),
    ("구슬의 수가 추의 수보다 많아서 평형을 이루지 못한다고 씀", False),
    ("오른쪽을 쓰고, 구슬이 더 많기 때문이라고 씀", True),
    ("오른쪽이라고 쓰고, 무게의 합이 큰 쪽으로 기운다는 원리를 씀", False),
    ("오른쪽이라고 쓰고, 수가 많을수록 무거워 기운다고 씀", False),
    ("오른쪽이라고 쓰고, 구슬이 추보다 많다는 것을 쓰지 않음", False),
    ("오른쪽이라고 쓰고 구슬이 추보다 많다고 썼으나, 기우는 까닭을 쓰지 않음", True),
    ("오른쪽이라고 쓰고 물체의 수를 맞게 구하였으나 무게와 관련짓지 않음", True),
    ("오른쪽이라고 쓰고 추와 구슬의 수만 견줌", True),
    ("오른쪽이라고 쓰고 물체의 수를 맞게 구하였으나 단위를 쓰지 않음", False),
    ("오른쪽이라고 쓰고, 추와 구슬의 수를 모두 구함", False),
    ("오른쪽이라고 쓰고 추 8개, 구슬 10개를 썼으나 무게와 관련짓지 않음", True),
    ("오른쪽이라고 쓰고 밀도의 값을 구하였으나 기우는 것과 관련짓지 않음", False),
    ("오른쪽이라고 쓰고 지구가 당기는 힘을 밝히고 수를 구하였으나 무게와 관련짓지 않음", False),
    ("오른쪽이라고 쓰고 무거운 쪽으로 기운다는 원리를 썼으나 수를 구하지 않음", False),
])
def test_an_answer_with_only_a_comparison(item, cell, told):
    assert led_by_compare(cell, item) is told


def test_a_number_worked_out_first_is_given():
    cell = "구슬의 수가 추의 수보다 많다고 썼으나 기우는 쪽을 쓰지 않음"
    assert copied_cell(cell, SCALE)
    assert not copied_cell("추 8개와 구슬 10개를 모두 구함", SCALE)


def test_the_accepted_range_does_not_bring_back_the_comparison():
    line = "인정 범위: '구슬 10개, 추 8개로 구슬이 더 많다'처럼 구한 수로 비교한 답도 인정한다."
    assert accepted_copies(line, SCALE) == ["구슬 10개, 추 8개로 구슬이 더 많다"]
    assert accepted_copies("인정 범위: '아래로'도 인정한다. " + line, SCALE) == ["구슬 10개, 추 8개로 구슬이 더 많다"]
    assert accepted_copies("인정 범위: '구슬은 10개이다'도 인정한다.", SCALE) == []


@pytest.mark.parametrize("cell, told", [
    ("가를 고르고 같은 등급이기 때문이라고 썼으나 등급과 성질이 어떤 관계인지 밝히지 않음", True),
    ("가를 고르고 라와 같은 2등급이라고 씀", True),
    ("등급이 같다는 점만 씀", True),
    ("같은 등급의 나무는 성질이 비슷하다는 관계를 썼으나 고른 나무를 쓰지 않음", False),
    ("가를 골랐으나 같은 등급임을 쓰지 않음", False),
    ("같은 등급이 아닌 다른 까닭을 씀", False),
    ("가와 라가 모두 2등급이라고 씀", True),
    ("가를 고르고 라와 동일한 등급임을 씀", True),
    ("같은 등급이며 속에 빈틈이 많아 가벼운 나무라고 씀", False),
])
def test_a_shared_label_is_data(cell, told):
    assert shares_label(cell, WOOD) is told


def test_a_label_no_two_things_share_is_not_data():
    assert not shares_label("가를 고르고 같은 등급이라고 씀", {**WOOD, "box": ["나무 가: 2등급", "나무 라: 물에 뜬다."]})


def test_only_cells_with_points_are_told():
    cell = "가를 고르고 라와 같은 등급이라고 씀"
    assert len(led_faults([(4, "등급과 성질의 관계를 씀"), (2, cell), (0, cell)], WOOD)) == 1
    assert led_faults([(0, cell)], WOOD) == []


@pytest.mark.parametrize("box, cell", [
    (["밭 가: 3종류를 심음", "밭 나: 3종류를 심음"], "같은 종이라고 판단하고 자손을 낳을 수 있음을 씀"),
    (["물통 가: 3반복 측정", "물통 나: 3반복 측정"], "같은 반응이 일어났음을 씀"),
])
def test_a_word_that_only_starts_like_a_label(box, cell):
    assert not shares_label(cell, {**WOOD, "box": box})


def test_reading_the_data_has_a_way_out():
    told = led_faults([(2, "가를 고르고 라와 같은 등급이라고 씀")], WOOD)[0]
    assert "성취기준" in told and "없음:" in told


def test_a_question_that_asks_to_work_the_numbers_out_then_explain():
    stem = "저울이 기우는 쪽을 쓰고, 그 까닭을 추의 수와 구슬의 수를 모두 구하여 무게와 관련지어 설명하시오."
    item = {"type": WRITTEN, "stem": stem, "box": "추가 8개 놓여 있다. 구슬은 추만큼 있었는데 2개를 더 얹었다."}
    assert led_by_compare("오른쪽이라고 쓰고 물체의 수를 맞게 구하였으나 무게와 관련짓지 않음", item)
    assert led_by_compare("오른쪽이라고 쓰고, 구슬의 수가 추의 수보다 많기 때문이라고 씀", item)
    assert not led_by_compare("오른쪽이라고 쓰고 무게와 관련지어 설명하였으나 물체의 수를 구하지 않음", item)


@pytest.mark.parametrize("answer, told", [
    ("오른쪽이다. 추는 8개이고 구슬은 10개이다.", True),
    ("오른쪽이다. 구슬 10개가 추 8개보다 많다.", True),
    ("오른쪽이다. 추 8개보다 구슬 10개가 더 무거워 아래로 당겨진다.", False),
    ("오른쪽이다. 무거운 쪽으로 기울기 때문이다.", False),
    ("추는 8개이고 구슬은 10개이다.", False),
])
def test_a_right_answer_followed_by_numbers(answer, told):
    assert answers_with_data(answer, SCALE) is told


@pytest.mark.parametrize("line, told", [
    ("무게를 추의 수와 구슬의 수로 비교해도 인정한다.", True),
    ("무게를 추의 수와 구슬의 수로 바꾸어 견준 답도 뜻이 맞으면 같은 점수를 준다.", True),
    ("무게 대신 추의 수와 구슬의 수로 설명해도 인정한다.", True),
    ("무게를 추의 수와 구슬의 수로 비교하고 수가 많을수록 무겁다는 것을 함께 쓰면 인정한다.", False),
    ("무게를 추의 수와 구슬의 수로만 비교한 답은 인정하지 않는다.", False),
    ("추의 수와 구슬의 수로 나누어 적은 표도 인정한다.", False),
    ("무게를 추와 구슬의 수로 비교해도 만점을 준다.", True),
    ("무게를 추와 구슬의 개수로 비교해도 정답으로 처리한다.", True),
    ("진하기를 분수와 소수로 나타내도 인정한다.", False),
    ("무게를 추의 수와 구슬의 수로 비교하고 한 개의 무게가 같다는 까닭을 쓰면 인정한다.", False),
    ("무게를 추의 수와 구슬의 수로 비교하고 무거운 쪽으로 기운다는 원리를 쓴 답만 인정한다.", False),
])
def test_counts_taken_for_what_was_asked(line, told):
    item = {**GIVEN, "box": "추가 8개인 접시에 구슬 2개를 더 얹었다."}
    assert bool(swapped_for_counts("인정 범위: '아래로'도 인정한다. " + line, item)) is told


CHANGED = {"type": WRITTEN, "stem": "저울이 기우는 쪽을 쓰고, 그 까닭을 추의 수와 구슬의 수를 비교하여 설명하시오.", "box": "평형인 저울에서 구슬 2개를 덜어 냈다."}


def test_counts_after_a_change_are_data():
    assert swapped_for_counts("무게를 추의 수와 구슬의 수로 비교해도 인정한다.", CHANGED)


@pytest.mark.parametrize("cell, told", [
    ("왼쪽이라고 쓰고 추의 수가 구슬의 수보다 많음까지 밝혔으나 무게와 관련짓지 않음", True),
    ("왼쪽이라고 쓰고, 추의 수와 구슬의 수의 많고 적음을 비교하여 까닭을 씀", True),
    ("왼쪽이라고 쓰고, 추의 수가 구슬의 수보다 많아 무거운 쪽으로 기운다는 원리를 씀", False),
    ("왼쪽이라고 쓰고 추가 구슬보다 많음을 씀", True),
    ("왼쪽을 고르고 추의 수가 구슬의 수보다 많고 한 개의 무게가 같음을 까닭으로 씀", False),
    ("왼쪽이라고 쓰고 추는 양전하를 띠며 추의 수가 구슬의 수보다 많음을 씀", False),
    ("왼쪽이라고 쓰고, 추의 무게의 양이 구슬의 무게의 양보다 많음을 씀", False),
    ("왼쪽이라고 쓰고, 추의 수와 구슬의 수를 비교하여 무게와 관련지어 씀", False),
    ("왼쪽이라고 쓰고 무게와 관련지었으나 추의 수와 구슬의 수를 비교하지 않음", False),
])
def test_an_answer_with_counts_after_a_change(cell, told):
    assert bool(led_faults([(5, cell)], CHANGED)) is told


@pytest.mark.parametrize("cell, told", [
    ("왼쪽이라고 쓰고, 처음에는 추와 구슬의 수가 같지만 구슬을 덜어 낸 상태가 되면 추가 구슬보다 많음을 씀", True),
    ("추의 수가 구슬의 수보다 많음을 썼으나 기우는 쪽을 쓰지 않음", True),
    ("추 쪽이 무거워 내려간다는 원리를 썼으나 기우는 쪽을 쓰지 않음", False),
    ("왼쪽이라고 쓰고, 추의 수가 많으면 더 무거워 내려감을 씀", False),
])
def test_counts_told_as_before_and_after(cell, told):
    assert bool(led_faults([(5, cell)], CHANGED)) is told


@pytest.mark.parametrize("line, told", [
    ("인정 범위: 무게를 추의 수와 구슬의 수로 바꾸어 '추의 수가 구슬의 수보다 많아진다'고 설명한 답도 인정한다.", 1),
    ("'추의 수가 구슬의 수보다 많다'고만 쓴 답은 0점이다.", 0),
    ("'추의 수가 구슬의 수보다 많다'고 쓰고 한 개의 무게가 같다는 까닭을 쓰면 인정한다.", 0),
    ("'추의 수가 구슬의 수보다 많다'고만 쓰면 오답으로 처리하고 기우는 쪽만 인정한다.", 0),
    ("'추의 수가 구슬의 수보다 많아 그쪽의 무게가 이어진다'고 쓴 답도 인정한다.", 0),
])
def test_a_quoted_comparison_in_the_accepted_answers(line, told):
    assert len(swapped_for_counts(line, CHANGED)) == told


SPLIT = {"type": WRITTEN, "stem": "학생의 말이 옳지 않은 까닭을 혼합물의 뜻을 밝혀 설명하시오.",
         "box": ["흙탕물을 거름종이로 걸렀더니 모래와 물로 나뉘었다.", "학생: 흙탕물은 순물질이야."]}


@pytest.mark.parametrize("cell, told", [
    ("흙탕물이 모래와 물로 분리되어 순물질이 아니라고 썼으나 순물질의 뜻을 밝히지 않음", True),
    ("흙탕물이 모래와 물로 나누어져 순물질이 아니라고 썼으나 순물질의 뜻을 밝히지 않음", True),
    ("흙탕물이 여러 성분으로 이루어졌음을 썼으나 순물질의 뜻을 밝히지 않음", False),
    ("흙탕물이 모래와 물로 나뉘었음을 근거로 순물질이 아니라고 판단함", True),
    ("순물질의 뜻에 비추어 흙탕물이 모래와 물로 나뉘었음을 근거로 순물질이 아니라고 판단함", False),
    ("흙탕물이 혼합물이라고 썼으나 순물질의 뜻을 밝히지 않음", False),
    ("흙탕물이 두 가지 성분으로 이루어졌음을 근거로 순물질이 아니라고 판단함", False),
    ("순물질의 뜻을 썼으나 실험 결과와 관련짓지 않음", False),
    ("흙탕물이 모래와 물로 나누어짐을 썼으나 물의 양을 쓰지 않음", False),
])
def test_a_retold_result_is_not_a_reason(cell, told):
    assert bool(led_faults([(4, cell)], SPLIT)) is told


def test_a_relation_that_is_the_answer():
    asked = {"type": WRITTEN, "stem": "두 인물의 관계를 설명하시오.", "box": "두 사람은 날마다 편지를 보냈다."}
    assert not led_faults([(4, "두 사람이 날마다 편지를 보냈음을 근거로 가까운 사이라고 판단함")], asked)


def test_a_question_that_asks_only_for_the_result():
    asked = {**SPLIT, "stem": "흙탕물이 순물질인지 실험 결과를 근거로 판단하시오."}
    assert not led_faults([(4, "흙탕물이 모래와 물로 나뉘었음을 근거로 순물질이 아니라고 판단함")], asked)

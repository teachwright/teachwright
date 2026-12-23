"""바165: 폭이 같은 선지는 자료에 나온 순서로 놓는다 (r63 문항 1 r2 2번). 소재는 시험 문제와 다르게 한다."""
import pytest

from fill_exam_key import arranged_order, basis_of


def printed(choices, **item):
    whole = {"type": "choice", "stem": "이에 대한 설명으로 옳은 것은?", "choices": choices, "answer": 1, **item}
    return [choices[at] for at in arranged_order(whole, basis_of(whole))]


@pytest.mark.parametrize("flip", [False, True])
def test_symbols_in_the_material_give_the_order(flip):
    pair = ["황 원자는 모두 4개이다.", "인 원자는 모두 3개이다."]
    got = printed([*(pair[::-1] if flip else pair), "이 물질은 고체이다."], box=["P₄S₃"], order_by="길이")
    assert got.index(pair[1]) < got.index(pair[0])


@pytest.mark.parametrize("flip", [False, True])
@pytest.mark.parametrize("first, second, item", [
    ("온도를 낮추면 X는 굳는다.", "온도를 낮추면 Y는 굳는다.", {"box": ["액체 X와 Y를 준비했다."]}),
    ("가장 무거운 것은 구리이다.", "가장 무거운 것은 나무이다.", {"table": {"head": ["물체", "무게"], "rows": [["구리", "3"], ["나무", "1"]]}}),
    ("가장 무거운 것은 나무이다.", "가장 무거운 것은 구리이다.", {"box": ["나무와 구리의 무게를 쟀다."]}),
])
def test_equal_width_choices_follow_the_material(first, second, item, flip):
    got = printed([*((second, first) if flip else (first, second)), "모두 같다고 볼 수 있는 결과가 나온다."], order_by="길이", **item)
    assert got.index(first) < got.index(second)


def test_labels_with_the_same_width_after_other_words():
    choices = ["X는 단단하다.", "Y는 물에 뜬다.", "온도를 낮추면 Y는 굳는다.", "온도를 낮추면 X는 굳는다."]
    got = printed(choices, box=["물질 X와 Y를 준비했다."])
    assert got.index(choices[3]) < got.index(choices[2])


@pytest.mark.parametrize("topic", ["빗물에는", "빗물도", "빗물만", "빗물에서는"])
def test_other_particles_still_name_the_object(topic):
    choices = [f"{topic} 색이 있다.", "X는 색이 있다.", "Y는 냄새가 난다."]
    assert printed(choices, table={"head": ["액체", "색"], "rows": [["빗물", "없음"], ["X", "있음"], ["Y", "있음"]]})[0] == choices[0]


def test_labels_out_of_order_in_the_table_keep_the_unlabelled_object_first():
    choices = ["Y는 색이 있다.", "X는 냄새가 난다.", "빗물에는 색이 있다."]
    assert printed(choices, table={"head": ["액체", "색"], "rows": [["빗물", "없음"], ["Y", "있음"], ["X", "있음"]]}) == [choices[2], choices[1], choices[0]]


def test_no_material_leaves_ties_free():
    item = {"type": "choice", "stem": "옳은 것은?", "choices": ["산은 높다.", "강은 깊다."], "answer": 1, "order_by": "길이"}
    keys = basis_of(item).keys
    assert keys[0] == keys[1]


def test_a_name_that_holds_a_particle_letter_is_kept():
    """sub 검토: "포도 주스는"을 "포는 주스는"으로 읽어 맨 뒤로 보냈다."""
    choices = ["X는 색이 있다.", "포도 주스는 색이 있다.", "Y는 냄새가 난다."]
    assert printed(choices, table={"head": ["액체", "색"], "rows": [["포도 주스", "있음"], ["X", "있음"], ["Y", "없음"]]})[0] == choices[1]


def test_a_choice_on_one_target_comes_before_one_that_compares():
    """r65 문항 1 r8 4번: B만 말하는 선지가 "B는 A보다"보다 뒤에 놓였다."""
    choices = ["A는 물에 녹는다.", "B는 A보다 무겁다.", "B는 물에 잘 녹지 않고 뜬다."]
    assert printed(choices, box=["A: 흰 가루이다.", "B: 노란 가루이다."]) == [choices[0], choices[2], choices[1]]


def test_compared_targets_go_in_material_order():
    """r66 문항 1 r5·r7: 앞머리가 같은 선지에서 견주는 대상이 자료 순서와 뒤집혔다."""
    box = ["P는 흰 가루이다.", "Q는 노란 가루이다.", "P와 Q를 섞으면 R이 된다."]
    choices = ["R은 Q처럼 노랗다.", "R은 P처럼 흰 가루이다.", "R은 P와도 Q와도 다르다."]
    assert printed(choices, box=box, order_by="길이") == [choices[1], choices[0], choices[2]]


def test_compared_table_names_go_in_table_order_and_another_head_goes_last():
    table = {"head": ["나무", "소나무", "은행나무", "단풍나무"], "rows": [["높이(m)", "9", "7", "5"]]}
    choices = ["잣나무의 높이는 단풍나무보다 낮다.", "잣나무의 높이는 은행나무의 두 배이다.", "잣나무의 높이는 소나무의 세 배쯤 된다.", "모두 높이가 같다."]
    assert printed(choices, table=table, order_by="길이") == [choices[2], choices[1], choices[0], choices[3]]


def test_plain_choices_with_one_head_still_go_by_width():
    choices = ["씨는 물이 있어야 싹튼다.", "씨는 빛이 없으면 죽는다고 한다.", "씨는 자란다."]
    assert printed(choices, box=["씨를 심었다."], order_by="길이") == [choices[2], choices[0], choices[1]]


# ---- sub 검토 (2026-12-22 r67)
def test_results_and_places_are_not_compared_targets():
    """"꽃이 지고 (라)가 된다", "이 새는 (나)에서"는 견주는 선지가 아니어서 길이로 놓는다."""
    choices = ["꽃이 그대로 굳어 단단한 씨 (나)가 된다.", "꽃이 지고 꼬투리가 생겨 (라)가 된다.", "꽃이 땅에 떨어져 (다)가 된다.", "꽃이 시든다."]
    assert printed(choices, box=["(가) 꽃", "(나) 씨", "(다) 싹", "(라) 꼬투리"], order_by="길이") == choices[::-1]


def test_property_names_in_the_table_head_are_not_compared_targets():
    choices = ["이 물질은 색이 있고 만지면 매끄러운 가루이다.", "이 물질은 냄새가 난다.", "이 물질은 단단하고 무겁다."]
    assert printed(choices, table={"head": ["물질", "색", "냄새"], "rows": [["가루", "흰색", "없음"]]}, order_by="길이") == [choices[1], choices[2], choices[0]]


def test_the_same_sentence_with_another_target_goes_in_material_order():
    choices = ["이 가루는 식용유에 녹는다.", "이 가루는 물에 녹는다.", "이 가루는 흰색이다."]
    assert printed(choices, table={"head": ["액체", "온도"], "rows": [["식용유", "20"], ["물", "20"]]}, order_by="길이") == [choices[2], choices[0], choices[1]]


def test_a_name_inside_another_name_is_another_target():
    table = {"head": ["액체", "무게"], "rows": [["물", "1"], ["소금물", "2"], ["식용유", "3"]]}
    choices = ["물은 투명하다.", "소금물은 물보다 무겁다.", "소금물은 투명하고 짠맛이 나는 액체이다."]
    assert printed(choices, table=table) == [choices[0], choices[2], choices[1]]


def test_a_longer_name_counts_once():
    table = {"head": ["물질", "색"], "rows": [["구리", "붉은색"], ["산화 구리", "검은색"], ["산소", "없음"]]}
    choices = ["구리는 붉다.", "산소는 구리와 산화 구리보다 가볍다.", "산소는 산화 구리보다 가볍고 색이 없다."]
    assert printed(choices, table=table) == [choices[0], choices[2], choices[1]]


def test_targets_written_by_the_model_follow_the_same_rule():
    choices = ["파란색은 밝다.", "보라색은 파란색보다 어둡다.", "보라색은 어둡고 진하며 차갑게 보인다."]
    assert printed(choices, stem="파란색과 보라색 빛을 견준 설명으로 옳은 것은?", order_by="대상", targets=["파란색", "보라색"]) == [choices[0], choices[2], choices[1]]

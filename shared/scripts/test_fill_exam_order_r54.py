"""바142 (r53 11사례×10, 문항 1): 표지(A~G)와 표 순서를 따르지 않은 선지. 바147에서 새 규칙(앞머리 대상 하나 → 둘 → 대상 없음)으로 고침.

AI가 바르게 쓴 순서를 도구가 흐트러뜨렸다: F·G를 표지로 읽지 못하고, 표지 없는 선지를 제자리에 두어 같은 표지 선지가 갈라졌다.
표의 행 순서(증류수 → 설탕, 칼슘 → 구리)로 시작하는 선지는 점검하지 않았다. 옛 도구는 표 순서를 알리고 판단을 물었다. 이제 옮긴다.
"""
from fill_exam_arrange import arrange_choices
from fill_exam_key import BasisError, arranged_order

import pytest

PERIODIC_F = {"head": ["주기＼족", "1", "2", "…", "16", "17", "18"], "rows": [["1", "A", "", "", "", "", ""], ["2", "B", "", "", "C", "", ""], ["3", "", "D", "", "E", "", "F"]]}


def item(choices: list[str], stem: str = "표는 주기율표의 일부이다. 원소 A~F에 대한 설명으로 옳은 것은?", **extra) -> dict:
    return {"type": "combo_table", "points": 6, "stem": stem, "choices": choices, "answer": 1, **extra}


def arranged(one: dict) -> list[str]:
    return arrange_choices([("문항 8", one)])[0][0][1]["choices"]


SINGLES_FIRST = ["C는 3주기 원소이다.", "E는 17족 원소이다.", "F는 2족 원소이다.", "A와 B는 같은 주기에 속한다.", "D와 E는 같은 주기에 속한다."]


def test_r10_pairs_go_after_the_single_choices():
    r10 = ["A와 B는 같은 주기에 속한다.", "C는 3주기 원소이다.", "D와 E는 같은 주기에 속한다.", "E는 17족 원소이다.", "F는 2족 원소이다."]
    assert arranged(item(r10, table=PERIODIC_F)) == SINGLES_FIRST


def test_r5_and_r2_read_f_and_g_as_labels():
    r5 = ["A와 B는 같은 족에 속한다.", "A와 D는 같은 족에 속한다.", "C와 G는 같은 주기에 속한다.", "D와 G는 서로 다른 주기에 속한다.", "E와 F는 같은 족에 속한다."]
    assert arranged(item(r5, stem="표는 주기율표의 일부이다. 옳은 것은? (단, A~G는 임의의 원소 기호이다.)")) == r5
    r2 = ["A와 B는 같은 족이다.", "A와 C는 같은 족이다.", "C와 D는 같은 족이다.", "D는 3주기 원소이다.", "E와 F는 서로 다른 주기에 있다."]
    assert arranged(item(r2, stem="표는 주기율표의 일부에 원소 A~F의 위치를 나타낸 것이다. 옳은 것은?")) == [r2[3], *r2[:3], r2[4]]


def test_out_of_order_labels_go_to_label_order_first():
    shuffled = ["C는 3주기 원소이다.", "E는 17족 원소이다.", "A와 B는 같은 주기에 속한다.", "D와 E는 같은 주기에 속한다.", "F는 2족 원소이다."]
    assert arranged(item(shuffled, table=PERIODIC_F)) == SINGLES_FIRST


def test_single_then_pair_order_is_still_taken():
    for good in (["A는 크다.", "B는 작다.", "C는 같다.", "A와 B는 같다.", "B와 C는 다르다."], ["㉠은 길다.", "㉡은 짧다.", "㉠과 ㉡은 같다."]):
        assert arranged(item(good, stem="옳은 것은?")) == good


def test_r8_plain_choice_does_not_split_the_same_label():
    r8 = ["A는 전자이다.", "C는 양성자이다.", "C는 전하를 띠지 않는다.", "원자핵은 (-)전하를 띤다.", "B는 원자핵 속에서 움직인다."]
    moved = arranged(item(r8, stem="다음은 원자를 이루는 입자 A~C의 특징이다. 옳은 것은?"))
    assert moved == ["A는 전자이다.", "B는 원자핵 속에서 움직인다.", "C는 양성자이다.", "C는 전하를 띠지 않는다.", "원자핵은 (-)전하를 띤다."], moved
    split = ["A는 전자이다.", "B는 원자핵 속에서 움직인다.", "C는 양성자이다.", "원자핵은 (-)전하를 띤다.", "C는 전하를 띠지 않는다."]
    assert arranged(item(split, stem="입자 A~C. 옳은 것은?"))[2:4] == ["C는 양성자이다.", "C는 전하를 띠지 않는다."]


def test_element_symbol_choices_are_not_read_as_labels_without_a_declared_range():
    """O·H·N은 밝힌 범위 없이는 표지가 아니다. 짐작하지 않고 기준을 묻는다."""
    with pytest.raises(BasisError, match="order_by"):
        arranged_order(item(["O는 산소이다.", "H는 수소이다.", "N은 질소이다."], stem="원소 기호를 옳게 쓴 것은?"))


WATER = {"head": ["액체", "전류"], "rows": [["증류수", "흐르지 않음"], ["설탕 수용액", "흐르지 않음"], ["탄산 나트륨 수용액", "흐름"]]}
NAMES = {"head": ["원소 이름", "기호를 만든 이름"], "rows": [["칼슘", "Calcium"], ["구리", "Cuprum"], ["마그네슘", "Magnesium"]]}
WATER_GOOD = ["증류수에는 전하를 띠는 입자가 많다.", "증류수에 설탕을 녹이면 전류가 흐르게 된다.", "설탕은 물에 녹으면 이온이 된다.",
              "탄산 나트륨 수용액에는 이온이 있다.", "물질이 물에 녹기만 하면 전류가 흐른다."]


def test_r5_choices_against_the_table_rows_are_moved_to_the_table_order():
    """옛 도구는 "증류수 → 설탕 수용액 → 탄산 나트륨 수용액" 순서를 알리고 판단을 물었다. 표 이름으로 시작하면 도구가 옮긴다.
    "증류수에 설탕을 녹이면"은 증류수의 선지다(앞머리만 본다). 같은 대상 안은 폭 순서."""
    r5 = ["설탕은 물에 녹으면 이온이 된다.", "탄산 나트륨 수용액에는 이온이 있다.", "증류수에는 전하를 띠는 입자가 많다.",
          "물질이 물에 녹기만 하면 전류가 흐른다.", "증류수에 설탕을 녹이면 전류가 흐르게 된다."]
    stem = "표는 세 가지 액체에 전류가 흐르는지 알아본 결과이다. 옳은 것은?"
    assert arranged(item(r5, stem=stem, table=WATER)) == WATER_GOOD
    [(_, moved)], notes = arrange_choices([("문항 11", item(r5, stem=stem, table=WATER))])
    assert any("선지 순서 기준은 대상 순서 (증류수 → 설탕 수용액 → 탄산 나트륨 수용액)" in note for note in notes)


def test_r2_pair_choices_follow_the_table_rows():
    r2 = ["구리: cu", "구리: CU", "칼슘: CA", "마그네슘: mg", "마그네슘: Mg"]
    assert arranged(item(r2, stem="원소 기호를 옳게 쓴 것은?", table=NAMES)) == ["칼슘: CA", "구리: cu", "구리: CU", "마그네슘: Mg", "마그네슘: mg"]


def test_choices_in_table_order_pass():
    assert arranged(item(WATER_GOOD, stem="표는 세 가지 액체의 결과이다. 옳은 것은?", table=WATER)) == WATER_GOOD


def test_a_force_letter_beside_a_declared_range_is_not_a_label():
    """코드 검토: 지점 A~E를 밝힌 물리 문항의 힘 F는 표지가 아니다."""
    from fill_exam_order import declared_letters
    assert "F" not in declared_letters("그림은 지점 A~E를 지나는 물체에 힘 F가 작용하는 모습이다. A B C D E F")
    assert "F" in declared_letters("원소 A B C D E F의 위치")

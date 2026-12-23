"""선지 순서 기준(fill_exam_key)과 지시 검사: r53~r56 실제 문항, 넣는 순서와 상관없는 결과, 막는 지시 (바147, 2026-12-20).

main 결정: 문항마다 기준 하나(교사 지정 → 표 선지 → 조합 개수 → 값 → 대상 → 차례 → 인쇄 폭). 도구가 그 기준의 열쇠로 늘 정렬한다.
"""
from itertools import permutations
from pathlib import Path

import pytest

from fill_exam_key import ORDER_RULE_TEXT, BasisError, arranged_order, basis_line, basis_of, order_problem
from fill_exam_parse import _text_width
from fill_exam_spec import _validate
from fill_hwpx import FillError


def item(choices: list[str], stem: str = "옳은 것은?", **extra) -> dict:
    return {"type": "combo_table", "stem": stem, "points": 3, "choices": choices, "answer": 1, **extra}


def printed(one: dict) -> list[str]:
    return [one["choices"][at] for at in arranged_order(one)]


def by_width(choices: list[str]) -> list[str]:
    return sorted(choices, key=lambda text: (round(_text_width(text, 1), 1), text))


R8_4 = item(["B는 원자핵 주위를 움직인다.", "C는 원자핵 안에 있다.", "A는 C보다 질량이 작다.", "원자 질량의 대부분은 C가 차지한다.", "원자 질량의 대부분은 원자핵에 있다."],
            "표는 원자를 이루는 입자 A~C의 위치와 상대적 질량을 나타낸 것이다. 이에 대한 설명으로 옳은 것은?",
            table={"head": ["입자", "위치", "상대적 질량"], "rows": [["A", "원자핵 안", "1"], ["B", "원자핵 안", "1"], ["C", "원자핵 주위", "약 0.0005"]]})
R3_4 = item(["전자 1개의 질량은 양성자 1개의 질량보다 크다.", "양성자 1개와 중성자 1개의 질량은 거의 같다.", "원자 A의 질량은 대부분 전자가 차지한다.",
             "원자 A의 원자핵 질량은 전자 전체 질량보다 작다.", "중성자 1개의 질량은 전자 1개 질량의 약 1840분의 1이다."],
            "다음은 원자를 이루는 입자의 상대적인 질량과 원자 A의 구성을 나타낸 것이다. 이에 대한 설명으로 옳은 것은?",
            box=["원자 A: 원자핵은 양성자 2개와 중성자 2개로 이루어져 있고, 원자핵 주위에 전자 2개가 있다."],
            table={"head": ["입자", "양성자", "중성자", "전자"], "rows": [["상대적인 질량", "1", "1", "약 1840분의 1"]]})
R6_11 = item(["파란색을 띠는 입자는 (−)전하를 띤다.", "보라색을 띠는 입자는 (−)전하를 띤다.", "파란색 입자와 보라색 입자는 같은 전하를 띤다.",
              "전류를 흘려 주지 않아도 두 색은 서로 반대쪽으로 이동한다.", "질산 칼륨 수용액 대신 증류수를 쓰면 색이 더 빨리 이동한다."],
             "다음은 어떤 실험의 과정과 결과이다. 이에 대한 설명으로 옳은 것은?",
             box=["(2) 거름종이 가운데에 파란색 황산 구리(Ⅱ) 수용액과 보라색 과망가니즈산 칼륨 수용액을 섞은 용액을 떨어뜨린다.",
                  "[결과]", "파란색은 (−)극 쪽으로, 보라색은 (+)극 쪽으로 이동하였다."])
# 바154 (r58): "파란색을 띠는 입자는"은 앞머리 이름에 목적격 조사가 붙어도 도구가 대상으로 읽는다 (r68 문항 1 r8에서 바꿈. 앞에는 AI가 targets로 적었다)
R1_7 = item(["원자의 질량은 대부분 전자가 차지한다.", "원자 질량의 대부분은 원자핵이 차지한다.", "원자핵 속 두 입자는 질량 차이가 매우 크다.",
             "원자핵의 질량은 전자 1개의 질량보다 작다.", "원자핵 밖 입자가 원자 질량의 절반을 차지한다."], order_by="길이")
R9_2 = item(["분자가 1개 있다.", "질소 원자가 1개 있다.", "수소 원자가 6개 있다.", "원자가 모두 12개 있다.", "구성 원소는 4종류이다."], order_by="길이")
R7_7 = item(["물과 격렬하게 반응한다.", "다른 물질과 거의 반응하지 않는다.", "공기 중의 산소와 쉽게 결합하여 녹슨다.",
             "실온에서 단단한 고체 상태로 존재한다.", "전기가 잘 통하는 은백색 금속 원소이다."], order_by="길이")
R54_IONS = item(["X는 전자를 잃어 X′이 된다.", "X′은 양이온이다.", "Y는 전자 2개를 잃어 Y′이 된다.", "Y′은 (−)전하를 띤다.", "X′과 Y′이 띠는 전하의 크기는 같다."],
                "표는 원자 X, Y가 각각 이온 X′, Y′이 될 때의 전자 수이다. 옳은 것은? (단, X, Y는 임의의 원소 기호이다.)")
R53_10 = item(["A와 B는 같은 주기에 속한다.", "C는 3주기 원소이다.", "D와 E는 같은 주기에 속한다.", "E는 17족 원소이다.", "F는 2족 원소이다."],
              "표는 주기율표의 일부이다. 원소 A~F에 대한 설명으로 옳은 것은?")
R53_8 = item(["A는 전자이다.", "C는 양성자이다.", "C는 전하를 띠지 않는다.", "원자핵은 (-)전하를 띤다.", "B는 원자핵 속에서 움직인다."],
             "다음은 원자를 이루는 입자 A~C의 특징이다. 옳은 것은?")
GLUED = item(["원자 지름은 원자핵 지름의 약 1000배이다.", "원자핵은 원자만큼 크다.", "원자 속의 대부분은 빈 공간이다.",
              "원자 지름은 원자핵 지름의 약 100배이다.", "원자핵이 원자보다 무겁다."], order_by="길이")

ALL = [R8_4, R3_4, R6_11, R1_7, R9_2, R7_7, R54_IONS, R53_10, R53_8, GLUED]


def test_r56_r8_4_a_comparison_led_by_a_goes_with_a():
    """"A는 C보다 질량이 작다"는 A의 선지라 맨 앞. 대상으로 시작하지 않는 두 선지는 맨 뒤 폭 순서."""
    choices = R8_4["choices"]
    assert basis_of(R8_4).name == "대상" and printed(R8_4) == [choices[2], choices[0], choices[1], *by_width(choices[3:])]


def test_r54_r8_12_primed_labels_are_unchanged():
    assert printed(R54_IONS) == R54_IONS["choices"]


def test_r53_r10_8_singles_then_pairs():
    assert printed(R53_10) == ["C는 3주기 원소이다.", "E는 17족 원소이다.", "F는 2족 원소이다.", "A와 B는 같은 주기에 속한다.", "D와 E는 같은 주기에 속한다."]


def test_r53_r8_5_plain_choice_goes_last():
    assert printed(R53_8)[-1] == "원자핵은 (-)전하를 띤다." and printed(R53_8)[1] == "B는 원자핵 속에서 움직인다."


@pytest.mark.parametrize("one", [R1_7, R9_2, R7_7])
def test_r56_length_items_go_by_printed_width(one):
    assert printed(one) == by_width(one["choices"])
    widths = [float(width) for width in basis_line(1, one).split("인쇄 폭 ")[1].rstrip(")").split(" → ")]
    assert widths == sorted(widths)


def test_r56_same_frame_numbers_are_glued_in_value_order():
    """"약 100배"와 "약 1000배"는 수만 다른 같은 꼴이라 붙여 놓고 값 순서 (r56 r5 5번의 꼴)."""
    found = printed(GLUED)
    at = found.index("원자 지름은 원자핵 지름의 약 100배이다.")
    assert found[at + 1] == "원자 지름은 원자핵 지름의 약 1000배이다."


def test_r56_r3_4_table_names_read_with_their_particles():
    """표 머리(양성자 → 중성자 → 전자). "중성자 1개의", "전자 1개의"처럼 조사가 붙어도 대상이다. 앞머리에 둘인 선지는 그 뒤."""
    choices = R3_4["choices"]
    assert printed(R3_4) == [choices[4], choices[0], choices[1], *by_width(choices[2:4])]


def test_r56_r6_11_targets_order():
    choices = R6_11["choices"]
    assert printed(R6_11) == [choices[0], choices[1], choices[2], *by_width(choices[3:])]


@pytest.mark.parametrize("one", ALL, ids=lambda one: one["choices"][0][:8])
def test_every_input_order_gives_the_same_paper(one):
    """선지를 어떻게 섞어 넣어도 같은 순서 (바147 4번 재기의 목표: 전 문항)."""
    wanted = printed(one)
    for shuffled in permutations(one["choices"]):
        assert printed({**one, "choices": list(shuffled)}) == wanted


@pytest.mark.parametrize("one", ALL, ids=lambda one: one["choices"][0][:8])
def test_arranging_again_keeps_the_order(one):
    once = {**one, "choices": printed(one)}
    assert printed(once) == once["choices"]


def spec_error(one: dict) -> str:
    with pytest.raises(FillError) as found:
        _validate({"items": [one]})
    return str(found.value)


def test_missing_basis_is_blocked():
    assert "order_by를 적어" in spec_error(item(["물에 잘 녹는다.", "공기보다 가볍다.", "전류가 잘 흐른다."]))


def test_targets_not_in_the_data_are_blocked():
    free = item(["뜨거운 쪽이 먼저 녹는다.", "차가운 쪽이 먼저 언다.", "둘 다 변하지 않는다."], box=["뜨거운 물과 얼음을 견준다."], order_by="대상")
    assert "문두·자료·표에 없습니다" in spec_error({**free, "targets": ["뜨거운 물", "초록색"]})


def test_length_on_label_choices_is_blocked():
    assert "지워 주세요" in spec_error({**R53_10, "order_by": "길이"})


def test_steps_are_for_numbers_the_tool_cannot_read():
    """앞머리 수가 있는 선지는 도구가 값으로 정하니 steps를 지우게 한다. "5천 원 / 1만 원", "2³ / 3²"처럼 앞머리 수가 속이는 선지만
    steps를 적고, 그때는 앞머리 수와 견주지 않는다(견주면 맞는 차례가 막혔다)."""
    assert "지워 주세요" in spec_error(item(["1단계: 가열한다.", "2단계: 식힌다.", "3단계: 무게를 잰다."], order_by="차례", steps=[2, 1, 3]))
    for choices in (["5천 원", "1만 원", "2만 원"], ["2³", "3²", "2⁴"]):
        _validate({"items": [item(choices, order_by="값", steps=[1, 2, 3])]})
    assert "steps" in spec_error(item(["5천 원", "1만 원", "2만 원"], order_by="값", steps=[1, 4, 2]))          # 같은 차례(값이 같은 선지)는 되고, 범위 밖은 막는다


def test_order_crossing_keys_is_blocked():
    assert "자리를 바꿉니다" in spec_error({**R9_2, "order": "⑤④③②①"})


def test_order_among_equal_keys_is_taken():
    same = item(["가나다", "라마바", "사아자"], order_by="길이", order="③①②")
    assert printed(same) == ["사아자", "가나다", "라마바"]


ROOT = Path(__file__).resolve().parents[2]
RULE_DOCS = [ROOT / "skills/assessment-items/references/item-writing-rules.md", ROOT / "shared/checklists/item-quality.md"]


@pytest.mark.parametrize("doc", RULE_DOCS, ids=lambda doc: doc.name)
def test_documents_carry_the_tools_rule_text_word_for_word(doc):
    """출제 규칙 문서, 점검표, 도구가 같은 규칙 글을 쓴다 (바147 3번). 하나만 고치면 이 시험이 막는다."""
    assert ORDER_RULE_TEXT in doc.read_text(encoding="utf-8")


@pytest.mark.parametrize("old", ["위에서부터 먼저 맞는", "\"A는 B보다 가볍다\"도 견주는 선지다", "어느 쪽이 앞이어도 된다", "공백·숫자·문장 부호 0.5"])
def test_old_rule_words_are_gone(old):
    for doc in RULE_DOCS:
        assert old not in doc.read_text(encoding="utf-8"), doc.name


def _rows_printed(item):
    return [item["rows"][at] for at in arranged_order(item)]


def test_number_cells_go_by_value_not_by_text():
    """지난 문항: 수 칸을 글자 순서로 놓아 ['6', '11']이 ['6', '9']보다 앞에, 앞 칸 '6'을 자료의 '16' 안에서 찾아 묶음 순서로 썼다."""
    rows = [["6", "11", "17"], ["8", "11", "17"], ["6", "9", "15"], ["6", "9", "17"], ["8", "11", "19"]]
    item = {"type": "grid_table", "stem": "원자 번호가 16인 원소와 8인 원소의 (가)~(다)로 옳은 것은?", "head": ["(가)", "(나)", "(다)"], "rows": rows, "answer": 1}
    want = [["6", "9", "15"], ["6", "9", "17"], ["6", "11", "17"], ["8", "11", "17"], ["8", "11", "19"]]
    assert _rows_printed(item) == want
    for order in permutations(range(5)):
        assert _rows_printed({**item, "rows": [rows[at] for at in order]}) == want


def test_signed_number_cells_go_from_small_to_large():
    rows = [["+11", "−11", "0"], ["+5", "−5", "0"], ["−5", "+5", "0"], ["+5", "−6", "−1"]]
    item = {"type": "grid_table", "stem": "입자의 전하로 옳은 것은?", "head": ["양성자", "전자", "합"], "rows": rows, "answer": 2}
    assert _rows_printed(item) == [["−5", "+5", "0"], ["+5", "−6", "−1"], ["+5", "−5", "0"], ["+11", "−11", "0"]]


def test_pair_numbers_go_by_value():
    item = {"type": "paragraphs", "stem": "X의 양성자 수와 중성자 수로 옳은 것은?", "choices": ["16, 14", "16, 18", "10, 14", "10, 18", "12, 17"], "answer": 1}
    assert [item["choices"][at] for at in arranged_order(item)] == ["10, 14", "10, 18", "12, 17", "16, 14", "16, 18"]


def test_label_cells_go_in_label_order_not_where_the_data_first_shows_them():
    """지난 문항: 문두 "(가)~(다)"의 (다)가 먼저 나와 (가) → (다) → (나) 묶음으로 놓았다. 표지는 표지 순서다 (규칙 5)."""
    rows = [["(가)", "(나)", "(다)"], ["(나)", "(가)", "(다)"], ["(다)", "(가)", "(나)"], ["(가)", "(다)", "(나)"], ["(나)", "(다)", "(가)"]]
    item = {"type": "grid_table", "stem": "(가)~(다)를 빠른 것부터 늘어놓은 것으로 옳은 것은?", "head": ["첫째", "둘째", "셋째"], "rows": rows, "answer": 1}
    want = [["(가)", "(나)", "(다)"], ["(가)", "(다)", "(나)"], ["(나)", "(가)", "(다)"], ["(나)", "(다)", "(가)"], ["(다)", "(가)", "(나)"]]
    for order in permutations(range(5)):
        assert _rows_printed({**item, "rows": [rows[at] for at in order]}) == want


def test_circled_label_pairs_go_in_label_order():
    item = {"type": "paragraphs", "stem": "글의 ㉠~㉣ 가운데 고쳐 쓸 곳과 고친 말로 옳은 것은?",
            "choices": ["㉣ - 그러나", "㉠ - 따라서", "㉡ - 그리고", "㉠ - 그래서", "㉢ - 또한"], "answer": 1}
    printed = [item["choices"][at] for at in arranged_order(item)]
    assert [one[0] for one in printed] == ["㉠", "㉠", "㉡", "㉢", "㉣"]


def test_suggested_order_on_a_moved_item_is_taken():
    """검토 1: 도구가 옮긴 문항에 시험지 순서로 적은 order(같은 폭 선지끼리만 바꿈)가 막혔다. 넣은 순서가 아니라 기준 순서와 견준다."""
    item = {"type": "paragraphs", "stem": "가", "choices": ["가나다라마", "가", "가나다", "나다라", "가나다라"], "answer": 3, "order_by": "길이"}
    basis = basis_of(item)
    assert arranged_order(item, basis) == [1, 2, 3, 4, 0]
    swapped = {**item, "order": "②④③⑤①"}
    assert order_problem(swapped, basis) is None
    assert arranged_order(swapped, basis) == [1, 3, 2, 4, 0]
    assert order_problem({**item, "order": "①②③④⑤"}, basis)          # 폭이 다른 선지를 넘는 순서는 여전히 막는다


def test_ion_pairs_with_shared_first_ions_go_by_charge():
    """검토 2: 앞 이온이 겹치면 짝 선지로 잡혀 X⁺가 X⁻보다, Y²⁺가 Y⁺보다 앞에 놓였다."""
    texts = ["X²⁻, Y⁺", "X²⁻, Y²⁺", "X⁻, Y⁺", "X⁻, Y²⁺", "X⁺, Y⁻"]
    item = {"type": "paragraphs", "stem": "원자 X와 Y가 만드는 이온으로 옳은 것은?", "choices": texts, "answer": 1}
    assert basis_of(item).name == "값"
    for order in permutations(range(5)):
        shuffled = {**item, "choices": [texts[at] for at in order]}
        assert [shuffled["choices"][at] for at in arranged_order(shuffled)] == ["X²⁻, Y⁺", "X²⁻, Y²⁺", "X⁻, Y⁺", "X⁻, Y²⁺", "X⁺, Y⁻"]


def test_two_of_the_listed_names_count_as_a_combination():
    """검토 4: 자료 항목 둘씩 고르는 선지가 짝 선지로 잡혀 규칙 (3)의 자료 순서 조합과 달랐다."""
    item = {"type": "paragraphs", "stem": "자료의 수소, 산소, 질소, 탄소 가운데 둘을 고른 것은?",
            "choices": ["질소, 탄소", "수소, 산소", "질소, 산소", "수소, 탄소", "산소, 탄소"], "answer": 1}
    assert basis_of(item).name == "조합"
    assert [item["choices"][at] for at in arranged_order(item)] == ["수소, 산소", "수소, 탄소", "질소, 산소", "산소, 탄소", "질소, 탄소"]      # 자료 순서(수소, 산소, 질소, 탄소)로 본 조합의 사전 순


def test_two_target_choices_go_in_label_order_and_the_basis_line_says_so():
    """검토 3: "A와 C는 …"이 "B와 C는 같다."보다 앞(표지 순서)인데 근거 줄은 "같은 무리 안에서는 폭 순서"라 시험지와 근거가 달랐다.
    지난 규칙(A → B → C → A와 B → B와 C)과 시험대로 표지 순서를 두고, 규칙 글과 근거 줄에 적는다."""
    item = {"type": "paragraphs", "stem": "A~C에 대한 설명으로 옳은 것은?", "answer": 1,
            "choices": ["A는 금속이다.", "B는 기체이다.", "A와 C는 같은 족에 속하는 원소이다.", "B와 C는 같다.", "C는 액체이다."]}
    printed = [item["choices"][at] for at in arranged_order(item)]
    assert printed[3:] == ["A와 C는 같은 족에 속하는 원소이다.", "B와 C는 같다."]
    assert "둘 이상인 선지는 각각 표지(자료) 순서" in basis_line(1, item)
    assert "둘 이상을 함께 쓴 선지(\"A와 B는\")를 표지 순서로" in ORDER_RULE_TEXT


def test_ordered_name_pairs_are_not_a_combination():
    """재기에서 찾음: "(가), (나)에 넣는 물질" 짝("네온, 붕소"와 "붕소, 네온")을 고르는 조합으로 읽었다. 조합은 항목을 자료 순서대로 쓴다."""
    item = {"type": "paragraphs", "stem": "표의 붕소, 탄소, 네온, 플루오린 가운데 (가)와 (나)에 알맞은 원소를 차례로 고른 것은?",
            "choices": ["붕소, 플루오린", "네온, 붕소", "붕소, 네온", "탄소, 플루오린", "탄소, 네온"], "answer": 1}
    assert basis_of(item).name == "짝 선지"
    printed = [item["choices"][at] for at in arranged_order(item)]
    assert printed[:2] == ["붕소, 네온", "붕소, 플루오린"] and printed[-1] == "네온, 붕소"

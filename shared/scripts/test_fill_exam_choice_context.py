"""선지 순서: 자료의 대상·표지·표 이름·값 가운데 기준 하나로 늘 정렬하는지 본다 (바147, 2026-12-20).

옛 시험(문항 1 재평가 2026-12-15 ~ 바144)의 실제 사례를 그대로 쓴다. 기대값이 바뀐 곳에는 까닭을 적었다.
옛 도구는 상자 글의 낱말을 대상으로 어림하고 문장 안의 견줌까지 읽어 순서를 알렸다. 새 도구는 앞머리만 보고, 글자로 알 수 없는
대상은 AI가 targets로 적게 한다(option-order.md 2.2·2.3). 바154 (r58): 앞머리가 자료에 나란히 나온 대상 이름이면 도구가 정한다(fill_exam_material.py).
"""
import pytest

from fill_exam_arrange import arrange_choices
from fill_exam_key import BasisError, arranged_order, basis_line, basis_of
from fill_exam_order import choice_order_notes
from fill_exam_parse import _text_width
from fill_hwpx import FillError

BOX = ["(나) 거름종이 가운데에 파란색 용액과 보라색 용액을 한 방울씩 떨어뜨린다.", "파란색은 (−)극 쪽으로, 보라색은 (+)극 쪽으로 이동하였다."]
COLORS = {"box": BOX}          # 바154 (r58): 자료 상자에 나온 이름으로 시작하면 도구가 대상 순서로 정한다. AI는 targets를 적지 않는다
STEM_ONLY = "파란색 용액과 보라색 용액을 떨어뜨린 실험에 대한 설명으로 옳은 것은?"          # 발문에만 나온 이름은 자료가 아니라 AI가 targets로 적는다


def item(choices: list[str], **extra) -> dict:
    return {"type": "paragraphs", "stem": "이 실험에 대한 설명으로 옳은 것은?", "points": 3, "choices": choices, "answer": 1, **extra}


def printed(choices: list[str], **extra) -> list[str]:
    return [choices[at] for at in arranged_order(item(choices, **extra))]


def by_width(choices: list[str]) -> list[str]:
    return sorted(choices, key=lambda text: (round(_text_width(text, 1), 1), text))


def asks_for_order_by(choices: list[str], **extra) -> bool:
    with pytest.raises(BasisError) as found:
        basis_of(item(choices, **extra))
    return "order_by" in str(found.value)


def test_box_names_at_the_head_are_targets():
    """자료 상자에 나온 이름으로 시작하는 선지는 도구가 대상 순서로 놓고, AI가 다른 기준을 적으면 막는다 (바154 r58.
    바147에서는 AI가 targets로 적게 했으나, AI가 "길이"를 골라 자료 순서가 흩어졌다). 발문에만 나온 이름은 지금처럼 AI가 적는다."""
    choices = ["파란색 이온은 전하를 띠지 않는 입자이다.", "보라색 이온은 (+)전하를 띤다.", "파란색과 보라색은 같은 전하를 띤다."]
    assert printed(choices, box=BOX) == choices
    with pytest.raises(BasisError, match="도구가 글자로 기준을 정합니다"):
        basis_of(item(choices, box=BOX, order_by="길이"))
    assert asks_for_order_by(choices, stem=STEM_ONLY)
    assert printed(choices, stem=STEM_ONLY, order_by="대상", targets=["파란색", "보라색"]) == choices


def test_choices_against_the_data_order_are_moved():
    choices = ["보라색 이온은 전하를 띤다.", "파란색 이온은 전하를 띠지 않는다.", "두 이온은 모두 같은 종류의 전하를 띤다."]
    assert printed(choices, **COLORS) == [choices[1], choices[0], choices[2]]
    assert printed(["파란색과 보라색은 같다.", "파란색 이온은 움직이지 않는다.", "보라색 이온은 전하를 띠지 않는다."], **COLORS)[0] == "파란색 이온은 움직이지 않는다."


def test_targets_must_follow_the_data_and_lead_the_choices():
    choices = ["보라색 이온은 전하를 띤다.", "파란색 이온은 전하를 띠지 않는다.", "두 이온은 모두 같은 전하를 띤다."]
    with pytest.raises(BasisError, match="자료에 나온 순서"):
        basis_of(item(choices, stem=STEM_ONLY, order_by="대상", targets=["보라색", "파란색"]))
    with pytest.raises(BasisError, match="문두·자료·표에 없습니다"):
        basis_of(item(choices, stem=STEM_ONLY, order_by="대상", targets=["파란색", "초록색"]))
    shared = ["중심에 흰 구슬만, 주위에 나머지 구슬을 놓는다.", "중심에 빨간 구슬만, 주위에 나머지 구슬을 놓는다.", "중심에 빨간 구슬과 흰 구슬을 놓는다."]
    with pytest.raises(BasisError, match="시작하는 선지가 둘 이상"):          # 앞머리만 본다: "중심에"로 시작하면 대상 선지가 아니다
        basis_of(item(shared, box=["빨간 구슬은 양성자, 흰 구슬은 중성자"], order_by="대상", targets=["빨간 구슬", "흰 구슬"]))


def test_prose_without_data_names_asks_for_order_by_and_length_sorts_by_width():
    long_first = ["온도가 높아지면 부피가 아주 크게 늘어난다.", "압력이 커진다.", "질량이 줄어든다."]
    assert asks_for_order_by(long_first) and asks_for_order_by(long_first, box=BOX)
    assert printed(long_first, order_by="길이") == by_width(long_first)
    assert asks_for_order_by(["산소는 물에 조금 녹는 기체이다.", "수소는 가볍다.", "질소는 무겁다."], box=["이산화수소산소계"])


def test_ion_choices_follow_charge_value():
    assert printed(["X²⁻", "X⁻", "X⁺", "X²⁺"]) == ["X²⁻", "X⁻", "X⁺", "X²⁺"]
    assert printed(["X²⁻", "X⁻", "X", "X⁺", "X²⁺"]) == ["X²⁻", "X⁻", "X", "X⁺", "X²⁺"]
    assert printed(["X⁺", "X²⁺", "X⁻", "X²⁻"]) == ["X²⁻", "X⁻", "X⁺", "X²⁺"]         # 옛 도구는 부호끼리 묶은 순서도 받았다. 값 하나로 정한다
    assert printed(["X₂", "X⁻", "X⁺", "X²⁺", "X²⁻"]) == ["X²⁻", "X⁻", "X₂", "X⁺", "X²⁺"]
    assert printed(["K⁺", "F⁻", "Na⁺", "Mg²⁺", "Al³⁺"]) == ["F⁻", "K⁺", "Na⁺", "Mg²⁺", "Al³⁺"]     # 실제 원소가 여럿이어도 전하 값


def test_grid_rows_with_same_first_cell_stay_together():
    def grid(rows):
        one = {"type": "grid_table", "stem": "가", "points": 3, "head": ["(가)", "(나)"], "rows": rows, "answer": 1}
        return [rows[at] for at in arranged_order(one)]
    assert grid([["분자", "원자"], ["분자", "이온"], ["원자", "분자"]]) == [["분자", "원자"], ["분자", "이온"], ["원자", "분자"]]
    assert grid([["분자", "원자"], ["원자", "이온"], ["분자", "이온"]]) == [["분자", "원자"], ["분자", "이온"], ["원자", "이온"]]


def test_object_particles_are_read_at_the_head():
    """"파란색을 띠는 입자는"처럼 을·를이 붙은 대상도 앞머리 대상이다 (문항 1 재평가, 2026-12-15)."""
    stem = "보라색 용액과 파란색 용액을 떨어뜨리고 전류를 흘렸다. 옳은 것은?"
    choices = ["파란색을 띠는 입자는 (+)전하를 띤다.", "보라색을 띠는 입자는 (+)전하를 띤다.", "파란색을 띠는 입자는 전하를 띠지 않는다."]
    assert printed(choices, stem=stem, order_by="대상", targets=["보라색", "파란색"])[0] == choices[1]


def test_comma_pairs_are_grouped_by_the_first_word():
    """짝 선지는 앞 칸이 같은 것끼리 붙인다. 묶음 순서는 자료에 나온 자리, 없으면 글 순서라 넣는 순서와 상관없다 (바147)."""
    pairs = ["엽록체, 산소", "엽록체, 이산화 탄소", "미토콘드리아, 산소", "미토콘드리아, 이산화 탄소", "핵, 이산화 탄소"]
    assert printed(pairs) == [pairs[2], pairs[3], pairs[0], pairs[1], pairs[4]]
    assert printed(pairs, stem="엽록체와 미토콘드리아, 핵에서 일어나는 일은?") == pairs
    assert printed(["엽록체, 산소", "핵, 이산화 탄소", "엽록체, 이산화 탄소"]) == ["엽록체, 산소", "엽록체, 이산화 탄소", "핵, 이산화 탄소"]


def test_labelled_choices_follow_label_order():
    choices = ["A와 B는 같은 족 원소이다.", "A와 E는 같은 족 원소이다.", "B와 D는 같은 족 원소이다.", "A와 C는 같은 주기 원소이다.", "D와 E는 같은 주기 원소이다."]
    assert printed(choices) == [choices[0], choices[3], choices[1], choices[2], choices[4]]
    for good in (["A와 B는 같다.", "A와 C는 다르다고 할 수 있다.", "A와 E는 같다.", "B와 D는 같다."], ["A, C", "B, D", "C, D", "A, B, D", "B, C, D"],
                 ["㉠은 길고 긴 설명이다.", "㉡은 짧다.", "㉠과 ㉡은 같다."], ["(가)는 크다.", "(나)는 작다.", "(가)와 (나)는 같다."],
                 ["갑은 크다고 말한다.", "을은 작다.", "갑과 을은 모두 옳다."], ["A", "B", "C", "D", "E"]):
        assert printed(good) == good, good
    assert printed(["㉡은 짧다.", "㉠은 길다.", "㉠과 ㉡은 같다."]) == ["㉠은 길다.", "㉡은 짧다.", "㉠과 ㉡은 같다."]
    assert printed(["A와 B는 같다.", "A는 크다.", "B는 작다."]) == ["A는 크다.", "B는 작다.", "A와 B는 같다."]      # 앞머리 하나가 먼저


def test_ions_named_in_the_table_follow_targets():
    """표의 이온 순서(Mg²⁺, K⁺, Na⁺, F⁻)는 표 칸에 있어 도구가 정한다 (바154 r58. 바147에서는 AI가 targets로 적었다. 전체 평가 2회차 문항 1의 11번)."""
    table = {"head": ["원소", "입자"], "rows": [["마그네슘", "Mg²⁺"], ["칼륨", "K⁺"], ["나트륨", "Na⁺"], ["플루오린", "F⁻"]]}
    choices = ["F⁻은 (+)전하를 띤다.", "K⁺은 전하를 띠지 않는다.", "Na⁺은 (-)전하를 띠는 입자이다.", "Mg²⁺의 전하량은 K⁺의 2배이다.",
               "Na⁺과 F⁻은 같은 종류의 전하를 띤다."]
    assert printed(choices, table=table) == [choices[3], choices[1], choices[2], choices[0], choices[4]]


def test_counting_words_are_not_targets():
    box = ["두 이온과 파란색 이온, 보라색 이온을 떨어뜨렸다."]
    choices = ["파란색 이온은 (+)전하를 띤다.", "보라색 이온은 (-)전하를 띤다.", "두 이온은 같은 전하를 띤다."]
    assert printed(choices, box=box) == choices


def test_people_labels_follow_their_own_order():
    """갑·을·병은 가나다순이 아니라 갑 → 을 → 병 순이다."""
    assert printed(["병", "갑, 을", "갑, 병", "을, 병", "갑, 을, 병"]) == ["병", "갑, 을", "갑, 병", "을, 병", "갑, 을, 병"]
    assert printed(["갑", "을", "병", "갑, 을", "을, 병"]) == ["갑", "을", "병", "갑, 을", "을, 병"]
    assert printed(["병은 옳다.", "을은 옳다.", "갑은 옳다."]) == ["갑은 옳다.", "을은 옳다.", "병은 옳다."]


CASES = [
    ["ㄱ", "ㄴ", "ㄱ, ㄷ", "ㄴ, ㄷ", "ㄱ, ㄴ"],
    ["D와 E는 같다.", "A와 B는 같다.", "C는 크다.", "B는 작다.", "A와 C는 같다."],
    ["30", "10", "20", "50", "40"],
    ["엽록체, 산소", "핵, 산소", "엽록체, 질소", "핵, 질소", "액포, 산소"],
    ["X²⁺", "X⁻", "X⁺", "X²⁻", "X"],
]


@pytest.mark.parametrize("choices", CASES)
def test_moved_choices_keep_the_answer_and_stay_when_arranged_again(choices):
    """도구가 선지와 정답을 함께 옮기고, 옮긴 것을 다시 넣어도 그대로다 (문제 13, 바147 두 번 돌리기)."""
    for answer in range(1, 6):
        one = {"type": "combo_table", "stem": "옳은 것은?", "points": 3, "choices": choices, "answer": answer}
        [(_, moved)], notes = arrange_choices([("문항 1", one)])
        assert moved["choices"][moved["answer"] - 1] == choices[answer - 1] and sorted(moved["choices"]) == sorted(choices)
        assert any("옮겼습니다" in note for note in notes)
        assert arrange_choices([("문항 1", moved)]) == ([("문항 1", moved)], [])


def test_answer_number_notes_ask_to_solve_again():
    one = {"type": "combo_table", "stem": "가", "points": 3, "choices": ["가", "나나", "다다다", "라라라라", "마마마마마"], "answer": 3}
    found = choice_order_notes([(f"문항 {n}", one) for n in range(1, 6)])
    assert "맞는 답이 하나뿐인지" in found[-1]


def test_label_ranges_come_after_single_labels():
    """"(가)~(라) 중 양이온은"은 모두를 묶는 선지라 하나·둘을 말하는 선지 뒤다."""
    good = ["(가)는 음이온이다.", "(나)는 (+)전하를 띤다.", "(다)는 음이온이다.", "(라)의 전하는 +2이다.", "(가)~(라) 중 양이온은 3가지이다."]
    assert printed(good) == good
    assert printed(["A~C는 모두 같다.", "A는 크다.", "B는 작다.", "A와 B는 같다."]) == ["A는 크다.", "B는 작다.", "A와 B는 같다.", "A~C는 모두 같다."]


def test_whole_and_plain_choices_follow_the_single_ones():
    """종합·단독·종합·비교·단독으로 섞인 채 나온 문항 (재평가 r2-fix8). 앞머리 대상 → 묶음("세 이온이") → 대상으로 시작하지 않는 선지.
    "이온 1개가 띠는 전하의 양은 Ca²⁺이 K⁺의 2배이다"는 앞머리가 대상이 아니라 맨 뒤 무리다 (옛 도구는 문장 안을 읽어 견줌으로 보았다)."""
    choices = ["함량이 많은 이온일수록 이온 1개가 띠는 전하의 양이 많다.", "K⁺은 전기적으로 중성이다.", "세 이온이 띠는 전하의 종류는 모두 같다.",
               "이온 1개가 띠는 전하의 양은 Ca²⁺이 K⁺의 2배이다.", "F⁻은 (+)전하를 띠는 이온이다."]
    found = printed(choices, box=["표는 이온의 함량이다. Ca²⁺ K⁺ F⁻ 20.0 1.5 0.2"], )
    assert found[:3] == [choices[1], choices[4], choices[2]] and found[3:] == by_width([choices[0], choices[3]])


def test_listed_names_follow_count_then_the_data():
    box = ["잘못 분류한 것은? 원소 O₂, Fe, HCl 화합물 NH₃, N₂, CH₄"]
    choices = ["N₂", "HCl", "O₂, N₂", "N₂, HCl", "NH₃, HCl"]
    assert printed(choices, box=box) == [choices[at] for at in (1, 0, 2, 4, 3)]
    assert asks_for_order_by(["N₂", "Ne", "O₂, N₂", "N₂, Ne", "NH₃, Ne"], box=box)      # Ne는 자료에 없다: 옛 도구는 길이로 옮겼다


def test_a_comparison_inside_the_sentence_belongs_to_its_head():
    """"A는 C와 성질이 같다"는 A의 선지다(앞머리만 본다, 바147). 바144는 견주는 선지로 보고 뒤로 보냈다. 세 회차의 채점이 앞머리 규칙과 맞다."""
    choices = ["A는 원소이다.", "A는 C와 성질이 같다.", "B는 화합물이다.", "C는 원소이다.", "B와 C는 같은 물질이다."]
    assert printed(choices) == choices
    assert printed([choices[at] for at in (0, 2, 3, 1, 4)]) == choices
    assert printed(["A는 C와 성질이 같다.", "B는 A보다 크다.", "A는 금속이다.", "C는 기체이다."]) == ["A는 금속이다.", "A는 C와 성질이 같다.", "B는 A보다 크다.", "C는 기체이다."]
    assert printed(["A는 물을 녹인다.", "B는 CaCl₂로 고친다.", "C는 C₄H로 고친다."]) == ["A는 물을 녹인다.", "B는 CaCl₂로 고친다.", "C는 C₄H로 고친다."]
    assert printed(["㉠ 산소, ㉡ 구리", "㉠ 산소, ㉡ 칼륨", "㉠ 질소, ㉡ 구리"]) == ["㉠ 산소, ㉡ 구리", "㉠ 산소, ㉡ 칼륨", "㉠ 질소, ㉡ 구리"]


def test_names_from_the_data_follow_the_data():
    """표의 원소 이름이 글자 폭 순으로 놓였다 (재평가 r2-fix10). 이름이 모두 자료에 있으면 자료 순서다."""
    box = ["원소 양성자 수 수소 1 산소 8 플루오린 9 네온 10 칼륨 19"]
    assert printed(["수소", "산소", "네온", "칼륨", "플루오린"], box=box) == ["수소", "산소", "플루오린", "네온", "칼륨"]
    assert asks_for_order_by(["이산화 탄소", "산소", "물"], box=["산소가 나온다."])                  # 하나만 나오면 근거가 아니다


def test_formulas_follow_coefficient_and_atom_counts():
    assert printed(["CH₄", "CH₈", "C₄H", "C₂H₄", "C₂H₈"]) == ["CH₄", "CH₈", "C₂H₄", "C₂H₈", "C₄H"]
    assert printed(["2CH₄", "C₂H₈", "CH₄"]) == ["CH₄", "C₂H₈", "2CH₄"]
    assert printed(["H₂O₂", "CO", "NH₃"]) == ["CO", "H₂O₂", "NH₃"]        # 원소가 달라도 원자 수(값). 옛 도구는 폭으로 놓았다. 같은 수는 글 순서


def test_same_frame_choices_follow_their_numbers():
    assert printed(["2주기 17족", "1주기 18족", "2주기 2족"]) == ["1주기 18족", "2주기 2족", "2주기 17족"]
    assert printed(["x=2, y=3", "x=1, y=4", "x=10, y=0"]) == ["x=1, y=4", "x=2, y=3", "x=10, y=0"]
    assert printed(["2 : 1", "1 : 2", "1 : 1"]) == ["1 : 1", "1 : 2", "2 : 1"]
    assert printed(["+9", "0", "−4", "+4"]) == ["−4", "0", "+4", "+9"]
    assert printed(["1/2", "1/3", "2"]) == ["1/3", "1/2", "2"]


def test_choices_of_one_label_go_by_width():
    """같은 표지 안에서는 폭이 좁은 것부터, 폭이 같으면 글 순서 (바147). 옛 시험(r2-fix13)은 넣은 순서를 그대로 두었다."""
    good = ["(가)는 전자로만 이루어져 있다.", "(가)는 양성자로 이루어져 있다.", "(나)는 질량이 크다.", "(나)는 (가)의 안쪽에 모여 있다.", "(가)와 (나) 사이는 비어 있다."]
    assert printed(good) == [*by_width(good[:2]), good[2], good[3], good[4]]
    other = ["㉠은 중성자이다.", "㉠의 수가 11개인 원자는 (다)와 같은 원소이다.", "㉡은 양성자이다.", "㉡의 수로 원소의 종류를 구별한다.", "㉡의 수가 12개인 원자는 (다)와 같은 원소이다."]
    assert printed(other) == other                       # "(다)와"는 앞머리가 아니다
    mixed = ["A는 (가)보다 (나)에 많다.", "B는 (가)에만 있다.", "A는 B와 성질이 같다."]
    assert printed(mixed) == [mixed[2], mixed[0], mixed[1]]          # 하나(B)와 견주는 선지 → 둘((가), (나))을 말하는 선지 (r66)


def test_plain_choices_go_last_and_labels_keep_their_order():
    good = ["A는 중성자이다.", "B는 전자이다.", "B는 원자핵 바깥에 있다.", "C는 원자핵 주위에서 움직인다.", "원자핵은 A와 C로 이루어져 있다."]
    assert printed(good) == good and printed([good[1], good[0], *good[2:]]) == good
    assert printed(["X는 원소이다.", "Y는 화합물이다.", "Z는 원소이다.", "X와 Y는 같은 물질이다.", "Y와 Z는 모두 화합물이다."]) == \
        ["X는 원소이다.", "Y는 화합물이다.", "Z는 원소이다.", "X와 Y는 같은 물질이다.", "Y와 Z는 모두 화합물이다."]
    assert asks_for_order_by(["A는 물이다.", "산소는 물보다 무겁다고 할 수 있다.", "물은 얼음이다.", "공기는 여러 기체가 섞인 것이다."])     # 표지 하나는 대상 순서가 아니다


def test_basis_line_names_the_rule_the_tool_used():
    formula = {"type": "paragraphs", "stem": "화학식으로 옳은 것은?", "points": 3, "choices": ["NH₃", "N₂H₆", "2NH", "2NH₃", "2N₃H"], "answer": 1}
    assert basis_line(3, formula) == "3번: 값 순서 (화학식의 계수, 원자 수 순서)"
    kept = {**formula, "keep_order": "선생님이 정해 줌"}
    assert arranged_order(kept) == [0, 1, 2, 3, 4] and basis_line(3, kept) == "3번: 교사가 정한 순서 그대로 (선생님이 정해 줌)"
    longest = item(["짧다.", "조금 더 길다.", "이 가운데 가장 길다."], order_by="길이")
    assert basis_line(1, longest).startswith("1번: 짧은 것부터 (AI가 정함) (인쇄 폭 ")


def test_ions_of_made_up_elements_follow_their_labels():
    """표의 이온 A~E를 이온식으로 쓴 선지는 표지 순서, 같은 표지 안에서는 전하 순서다 (전체 평가 6회차 문항 1의 11번)."""
    table = {"head": ["이온", "A", "B", "C", "D", "E"], "rows": [["양성자 수", "3", "8", "9", "13", "20"]]}
    assert printed(["A⁻", "B²⁺", "C²⁻", "D⁺", "E²⁺"], table=table) == ["A⁻", "B²⁺", "C²⁻", "D⁺", "E²⁺"]
    assert printed(["A", "A⁺", "B²⁻", "B⁻", "C⁺"], table=table) == ["A", "A⁺", "B²⁻", "B⁻", "C⁺"]
    assert printed(["A⁻", "D⁺", "B²⁺", "C²⁻", "E²⁺"], table=table) == ["A⁻", "B²⁺", "C²⁻", "D⁺", "E²⁺"]


WATER = {"head": ["이온", "칼슘 이온", "칼륨 이온", "플루오린화 이온"], "rows": [["화학식", "Ca²⁺", "K⁺", "F⁻"]]}
SINGLES = ["칼륨 이온은 음이온이다.", "플루오린화 이온은 (+)전하를 띤다."]
CA_K, CA_F, K_F = ("칼슘 이온과 칼륨 이온은 전하의 종류가 같다.", "칼슘 이온과 플루오린화 이온은 전하의 크기가 같다.",
                   "칼륨 이온과 플루오린화 이온은 전하의 종류가 같다.")


def test_two_names_at_the_head_follow_the_table_too():
    """앞머리에 둘을 쓴 선지끼리도 표 순서(칼슘·칼륨 → 칼슘·플루오린 → 칼륨·플루오린)다 (재평가 r2-fix23 문항 1의 11번)."""
    assert printed([*SINGLES, CA_K, CA_F, K_F], table=WATER) == [*SINGLES, CA_K, CA_F, K_F]
    assert printed([*SINGLES, CA_K, K_F, CA_F], table=WATER) == [*SINGLES, CA_K, CA_F, K_F]


def test_same_table_name_with_another_particle_stays_together():
    """"양성자 수가"와 "양성자 수의"는 같은 대상이다 (재평가 r2-fix23 문항 1의 6번)."""
    table = {"head": ["원자", "(가)", "(나)", "(다)"], "rows": [["양성자 수(개)", "5", "6", "8"], ["중성자 수(개)", "6", "6", "8"]]}
    same = ["양성자 수가 다르므로 옳지 않다.", "양성자 수의 차이가 1개뿐이므로 옳다.", "중성자 수가 같으므로 옳다.",
            "중성자 수가 세 원자 모두 같으므로 옳지 않다.", "양성자와 중성자의 총수가 다르므로 옳지 않다."]
    wanted = [*by_width(same[:2]), *by_width(same[2:4]), same[4]]
    assert printed(same, table=table) == wanted and printed([same[0], same[2], same[3], same[4], same[1]], table=table) == wanted


def test_a_head_rule_reads_pairs_at_the_head_only():
    """"A는 B와 C가 섞인 혼합물이다"와 "B는 A와 같은 종류의 물질이다"는 앞머리 대상이 하나다 (r2-fix25, 바147)."""
    split = ["A는 원소이다.", "A는 B와 C가 섞인 혼합물이다.", "C는 화합물이다.", "B는 A와 같은 종류의 물질이다.", "B와 C는 모두 원소이다."]
    wanted = [split[at] for at in (0, 1, 3, 2, 4)]
    assert printed(split) == wanted and printed([split[at] for at in (0, 2, 1, 3, 4)]) == wanted
    noun = ["A 수용액에는 이온이 많이 들어 있다.", "A는 물에 녹아도 이온으로 나누어지지 않는다.", "B 수용액에는 전하를 띤 입자가 들어 있지 않다.",
            "B 수용액에서 전류가 흐른 것은 증류수 때문이다.", "A 수용액과 B 수용액에는 모두 이온이 들어 있다."]
    assert printed(noun) == [*by_width(noun[:2]), *by_width(noun[2:4]), noun[4]]        # "A 수용액과 B"는 앞머리에 둘


def test_unknown_shapes_and_lookalike_openings_ask_for_order_by():
    """도구가 모르는 꼴은 어림하지 않고 기준을 묻는다. 옛 도구는 기호 차례나 닮은 앞말로 짐작했다 (2026-12-17)."""
    assert asks_for_order_by(["A₂B₃로 이루어진 물질", "B₂ 분자", "C와 결합한 이온 물질", "D₂"])
    lookalike = ["원자핵은 원자보다 크다.", "원자 안은 대부분 빈 공간이다.", "원자의 지름은 원자핵 지름의 100배이다.",
                 "원자 안은 원자핵으로 빈틈없이 채워져 있다.", "원자핵의 지름이 두 배가 되면 원자 안이 가득 찬다."]
    assert asks_for_order_by(lookalike) and printed(lookalike, order_by="길이") == by_width(lookalike)
    assert asks_for_order_by(["광합성에 필요한 물질은 물이다.", "광합성은 잎의 세포에서 주로 일어난다."], box=["광합성은 빛에너지를 쓴다."])


def test_order_needing_a_basis_stops_the_exam_until_it_is_written():
    """기준을 적지 않으면 만들지 않는다. 적으면 도구가 옮기고 알린다 (옛 도구는 알리기만 하고 판단을 물었다)."""
    choices = ["보라색 이온은 전하를 띤다.", "파란색 이온은 전하를 띠지 않는다.", "두 이온은 모두 같은 종류의 전하를 띤다."]
    with pytest.raises(FillError, match="order_by"):
        arrange_choices([("문항 1", item(choices, stem=STEM_ONLY))])          # 발문에만 나온 이름: 자료 상자에 있으면 도구가 정한다 (바154)
    [(_, moved)], told = arrange_choices([("문항 1", item(choices, **COLORS))])
    assert moved["choices"] == [choices[1], choices[0], choices[2]] and any("②①③ 순서로 옮겼습니다" in note for note in told)

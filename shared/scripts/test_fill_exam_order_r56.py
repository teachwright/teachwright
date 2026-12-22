"""바144 (r54 세 사례×10, 문항 1)를 바147 규칙(앞머리만 본다)으로 고침.

바144는 문장 안의 견줌("A는 B보다")까지 읽어 놓을 순서를 물었다. 바147(main 결정 2026-12-20): 앞머리 대상이 하나인 선지 →
앞머리 대상이 둘 이상인 선지 → 대상으로 시작하지 않는 선지. 같은 무리 안은 대상 순서, 같은 대상 안은 인쇄 폭. 도구가 늘 옮긴다.

- r8 12번: X′을 X로 읽어 "X′과 Y′" 선지를 X′ 뒤에 끼웠다.
- r9 6번: "B와 C는"이 단독 선지 A, C 사이에 있었다. "A는 B보다"는 A의 선지다.
- r9 5번: 대상 없는 "두 물질은 …" 선지 둘이 앞에 있었다. 대상(물, 과산화 수소)은 AI가 targets로 적는다.
"""
import pytest

from fill_exam_arrange import arrange_choices
from fill_exam_key import BasisError, basis_of

IONS = ["X는 전자를 잃어 X′이 된다.", "X′은 양이온이다.", "Y는 전자 2개를 잃어 Y′이 된다.", "Y′은 (−)전하를 띤다.", "X′과 Y′이 띠는 전하의 크기는 같다."]
PARTICLES = ["A는 양성자이다.", "A는 B보다 가볍다.", "B와 C는 질량이 크게 다르다.", "C는 전자이다.", "원자핵 속에 있는 입자는 A와 B이다."]
TWO = ["두 물질은 성질이 같다.", "두 물질은 구성 원소가 같다.", "물의 화학식은 H₂O₂로 나타낸다.", "과산화 수소의 화학식은 HO이다.",
       "과산화 수소 분자 1개는 원자 3개로 이루어진다."]


def item(choices: list[str], stem: str = "옳은 것은?", **extra) -> dict:
    return {"type": "combo_table", "points": 4, "stem": stem, "choices": choices, "answer": 1,
            "verdicts": [f"해설 {index}" for index in range(len(choices))], **extra}


def arranged(one: dict) -> list[str]:
    return arrange_choices([("문항 1", one)])[0][0][1]["choices"]


def test_r8_primed_labels_follow_their_letter_and_the_pair_goes_last():
    stem = "표는 원자 X, Y가 각각 이온 X′, Y′이 될 때의 전자 수이다. 옳은 것은? (단, X, Y는 임의의 원소 기호이다.)"
    assert arranged(item(IONS, stem)) == IONS
    tool_r8 = [IONS[index] for index in (0, 1, 4, 2, 3)]          # r54 도구가 만든 순서
    assert arranged(item(tool_r8, stem)) == IONS


def test_r9_a_comparison_belongs_to_its_head_and_pairs_go_after_singles():
    """"A는 B보다 가볍다"는 A의 선지라 A 바로 뒤. "B와 C는"은 앞머리에 둘이라 단독 선지 C 뒤 (바144는 A 뒤를 묻기만 했다)."""
    stem = "표는 원자를 이루는 입자 A~C의 위치와 상대적 질량이다. 옳은 것은?"
    wanted = [PARTICLES[index] for index in (0, 1, 3, 2, 4)]
    assert arranged(item(PARTICLES, stem)) == wanted
    assert arranged(item([PARTICLES[index] for index in (0, 3, 1, 2, 4)], stem)) == wanted       # 바144가 바르다고 본 순서도 같은 결과로


def test_r9_group_choices_need_targets_and_then_go_last():
    box = ["물과 과산화 수소를 비교한 표"]
    with pytest.raises(BasisError, match="지워 주세요"):          # 바154 (r58): 자료의 이름(물, 과산화 수소)으로 시작하면 도구가 정한다
        basis_of(item(TWO, box=box, order_by="대상", targets=["물", "과산화 수소"]))
    assert arranged(item(TWO, box=box)) == [*TWO[2:], *TWO[:2]]


def test_plain_property_sentences_ask_for_a_basis():
    """"공기보다 가볍다", "물에 잘 녹는다"는 성질이라 대상이 없다. 견줌으로 어림하지 않고 기준을 묻는다 (지난 문항 807개 대조)."""
    for plain in (["물에 잘 녹는다.", "공기보다 가볍다.", "전류가 잘 흐른다.", "다른 물질과 거의 반응하지 않는다."],
                  ["두 화분에 모두 날마다 물을 준다.", "화분 (나)를 어두운 곳으로 옮긴다.", "화분 (가)의 강낭콩을 옥수수로 바꾼다."]):
        with pytest.raises(BasisError, match="order_by"):
            basis_of(item(plain))


def test_pair_choices_keep_label_order_among_themselves():
    shuffled = ["A는 크다.", "B는 작다.", "B와 C는 다르다.", "A와 B는 같다."]
    assert arranged(item(shuffled)) == ["A는 크다.", "B는 작다.", "A와 B는 같다.", "B와 C는 다르다."]

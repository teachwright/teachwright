"""바154 (r58 문항 1): 선지 앞머리가 자료(표 칸, 자료 상자, 대화)의 대상 이름이면 도구가 "대상"으로 정하고,
짝 선지·표 선지의 앞 칸도 같은 자료 순서(표에 있으면 표에 적힌 순서)로 놓는다."""
import pytest

from fill_exam_key import BasisError, arranged_order, basis_of

PERIODIC = {"type": "short_table", "stem": "표는 주기율표의 일부를 나타낸 것이다. 이에 대한 설명으로 옳은 것은?",
            "table": {"head": ["주기＼족", "1족", "2족", "13족", "14족", "15족"],
                      "rows": [["2주기", "Li", "Be", "B", "C", "N"], ["3주기", "Na", "Mg", "Al", "Si", "P"]]},
            "choices": ["Mg는 3주기 2족 원소이다.", "N은 2주기 5족 원소이다.", "Li과 Be은 같은 족에 있다.",
                        "주기율표의 세로줄을 주기라고 한다.", "Al은 Si보다 오른쪽에 있다."], "answer": 1}
NOBLE = {"type": "short_table", "stem": "다음은 18족에 속하는 기체 X에 대한 실험 결과이다. X의 이용으로 가장 적절한 것은?",
         "box": ["○ X를 산소와 섞어 가열해도 새로운 물질이 생기지 않았다.", "○ X를 수소와 섞고 전기 불꽃을 튀겨도 새로운 물질이 생기지 않았다.",
                 "○ 가열한 금속을 X 속에 넣어도 금속의 표면이 변하지 않았다."],
         "choices": ["연료로 태워서 열을 얻는 데 쓴다.", "수소와 반응시켜 새로운 기체를 만드는 데 쓴다.", "금속과 반응시켜 새로운 화합물을 만드는 데 쓴다.",
                     "산소와 반응시켜 새로운 물질을 만드는 데 쓴다.", "전구 속을 채우는 데 쓴다."], "answer": 5}
WATER = {"type": "short_table", "stem": "다음은 물을 분해하는 실험이다. 이에 대한 설명으로 옳은 것은?",
         "box": ["(1) 수산화 나트륨을 조금 녹인 물을 전기 분해 장치에 넣고 전류를 흘려 준다.",
                 "(2) (−)극에 모인 기체 A와 (+)극에 모인 기체 B를 각각 시험관에 모은다.", "○ 기체 B에 꺼져 가는 불씨를 넣으면 불씨가 다시 살아난다."],
         "choices": ["물은 원소이다.", "기체 A는 산소이다.", "기체 A는 화합물이다.", "기체 B는 원소이다.", "물은 한 종류의 물질로만 분해된다."], "answer": 4}
SYMBOL_RULE = ["○ 원소 이름의 첫 글자를 대문자로 쓴다.", "※ 표의 원소 가운데 탄소의 기호가 가장 먼저 정해졌다."]
PAIRS = {"type": "short_table", "stem": "규칙에 맞게 원소 기호를 쓴 것은?", "box": SYMBOL_RULE,
         "table": {"head": ["원소", "이름"], "rows": [["염소", "Chlorine"], ["탄소", "Carbonium"], ["칼슘", "Calcium"], ["구리", "Cuprum"], ["코발트", "Cobaltum"]]},
         "choices": ["탄소 - c", "칼슘 - CA", "염소 - Cl", "구리 - cU", "코발트 - CO"], "answer": 3}
COLON = {"type": "short_table", "stem": "규칙에 따라 원소 기호를 옳게 나타낸 것은?",
         "table": {"head": ["원소", "이름"], "rows": [["칼슘", "Calcium"], ["코발트", "Cobalt"], ["아연", "Zinc"], ["철", "Ferrum"], ["구리", "Cuprum"]]},
         "choices": ["칼슘: CA", "코발트: co", "구리: Cu", "아연: ZN", "철: fe"], "answer": 3}
SHORT = {"type": "short_table", "stem": "원소 이름과 원소 기호를 옳게 짝 지은 것은?",
         "table": {"head": ["원소 이름", "라틴어 이름"], "rows": [["나트륨", "Natrium"], ["칼륨", "Kalium"], ["철", "Ferrum"], ["금", "Aurum"]]},
         "choices": ["나트륨: Nt", "칼륨: Ka", "칼륨: Ca", "철: Fe", "금: Ag"], "answer": 4}


@pytest.mark.parametrize("item, order", [
    (PERIODIC, [1, 0, 4, 2, 3]),          # 표에 적힌 순서 N → Mg → Al, 둘을 함께 쓴 선지, 대상 없는 선지
    (NOBLE, [3, 1, 2, 4, 0]),             # 자료에 나온 순서 산소 → 수소 → 금속, 대상 없는 선지는 좁은 것부터
    (WATER, [0, 4, 1, 2, 3]),             # 물 → 기체 A → 기체 B ("기체 A"를 "기체"로 줄여 읽지 않는다)
    (PAIRS, [2, 0, 1, 3, 4]),             # 짝 선지 앞 칸: 자료 상자에 먼저 나온 탄소가 아니라 표 순서
    (COLON, [0, 1, 3, 4, 2]),             # 한 글자 이름(철)도 표의 대상
])
def test_names_from_the_material_set_the_order(item, order):
    assert basis_of(item).name in ("대상", "짝 선지")
    assert arranged_order(item) == order


def test_one_syllable_names_keep_the_table_order():
    order = arranged_order(SHORT)
    assert order[0] == 0 and order.index(3) < order.index(4)


@pytest.mark.parametrize("item", [PERIODIC, NOBLE, WATER])
@pytest.mark.parametrize("asked", [{"order_by": "길이"}, {"order_by": "차례", "steps": [1, 2, 3, 4, 5]}])
def test_ai_cannot_choose_another_basis_when_the_names_decide(item, asked):
    with pytest.raises(BasisError, match="도구가 글자로 기준을 정합니다"):
        basis_of({**item, **asked})


def test_names_only_in_the_stem_are_not_targets():
    item = {"type": "short_table", "stem": "물과 소금물을 비교한 설명으로 옳은 것은?",
            "choices": ["물은 순물질이다.", "소금물은 혼합물이다.", "둘 다 끓는점이 같다."], "answer": 1}
    with pytest.raises(BasisError, match="order_by를 적어"):
        basis_of(item)


def test_a_word_inside_a_longer_word_is_not_a_target():
    item = {**NOBLE, "box": ["○ 물질의 상태를 관찰하였다.", "○ 산소와 섞었다."],
            "choices": ["물은 액체이다.", "산소와 반응한다.", "질소와 반응한다."]}
    with pytest.raises(BasisError, match="order_by를 적어"):          # "물"은 "물질" 안에만 있어 대상 하나뿐
        basis_of(item)

"""여러 교과의 바른 선지 순서를 도구가 흩트리지 않는지 본다 (2026-12-17 검토 사례, 바147에서 새 규칙으로 고침).

새 도구는 글자로 기준을 알 수 있으면(값·표지·자료 순서) 그 기준으로 정렬하고, 알 수 없으면 짐작하지 않고 order_by를 묻는다.
그래서 뜻 있는 순서(시대·단계·달 이름)를 길이로 흩트리는 일은 없고, AI가 "차례"와 steps를 적으면 그 순서 그대로다.
"""

import pytest
from fill_exam_arrange import arrange_choices
from fill_exam_key import BasisError, Unreadable, arranged_order, basis_of


def item(choices, answer=1, **more):
    return {"type": "combo_table", "stem": "옳은 것은?", "points": 2, "choices": choices, "answer": answer, **more}


def printed(choices, **more):
    return arrange_choices([("문항 1", item(choices, **more))])[0][0][1]["choices"]


def split(joined: str) -> list[str]:
    return [text.replace("／", "/") for text in joined.split("/")]


KEPT_BY_THE_TOOL = [                         # 도구가 글자로 기준을 알아 그대로 둔다
    "1876년 강화도 조약이 맺어졌다./1882년 임오군란이 났다./1884년 갑신정변이 일어났다.",
    "기원전 2333년/기원전 194년/기원전 108년",                                   # 기원전은 큰 수가 먼저 (바147에서 넣음)
    "1연에서는 화자의 마음이 드러난다./2연에서는 계절이 바뀐다./3연은 짧다.",
    "첫째 문단은 문제를 자세히 밝힌다./둘째 문단은 원인을 쓴다./셋째 문단은 해결책이다.",
    "[A]에는 화자의 마음이 드러난다./[B]에는 계절이 나온다./[C]는 짧다.",
    "ㄱ은 주어를 꾸며 주는 말이다./ㄴ은 서술어이다./ㄷ은 목적어이다.",
    "pH 2.5/pH 7/pH 12", "약 1.25배/약 2배/약 10배", "10% 미만/10% 이상 20% 미만/20% 이상",
    "500,000/1,000,000/1,500,000", "100 mg/1 g/10 g/1 kg", "30분/45분/1시간",
    "㉠ 결과 ㉡이 생긴다./㉡은 기체이다./㉢은 고체이다.", "(가)이고, (나)가 아니다./(나)이다./(다)이다.",
]


@pytest.mark.parametrize("joined", KEPT_BY_THE_TOOL)
def test_order_the_tool_can_read_is_kept(joined):
    choices = split(joined)
    assert printed(choices) == choices


ASKED = [                                    # 글자로 기준을 알 수 없다: 짐작하지 않고 묻는다. 차례를 적으면 그대로
    "S는 한 가지 원소로 이루어져 있다./T는 화합물이다./S와 T는 섞인다.",                 # S·T는 원소 기호일 수 있어 밝힌 범위 없이는 표지가 아니다
    "가마우지/고니/두루미/제비/참새", "네덜란드/독일/미국/이탈리아/프랑스",
    "고조선/삼국 시대/고려/조선/대한 제국", "세포/조직/기관/기관계/개체", "대류권/성층권/중간권/열권",
    "January/February/March/April/May", "always/usually/often/sometimes/never",
    "무의미하다./정의는 옳음을 따른다./병이 낫는 데 오래 걸린다.", "병 밖이 차다./무 조각이 뜬다./병 안의 온도가 높다.",
    "간기/전기/중기/후기/말기", "태조/태종/세종/세조/성종", "A₂ 분자/B₂ 분자/C₂ 분자/D₂ 분자",
]


@pytest.mark.parametrize("joined", ASKED)
def test_order_the_tool_cannot_read_is_asked_and_kept_by_steps(joined):
    choices = split(joined)
    with pytest.raises(BasisError, match="order_by"):
        basis_of(item(choices))
    assert printed(choices, order_by="차례", steps=list(range(1, len(choices) + 1))) == choices


UNREADABLE = ["15세기 후반/16세기/17세기 전반/18세기/19세기", "1.25 g／cm³/2 g／cm³/10 g／cm³", "5천 원/1만 원/2만 원",
              "2³/3²/2⁴/5²", "4√2/3√5/5√3", "2／3배/1배/3／2배"]


@pytest.mark.parametrize("joined", UNREADABLE)
def test_numbers_the_tool_cannot_compare_ask_for_value_steps(joined):
    """앞머리 수만 보면 "5천 원"이 "1만 원" 뒤로, "2³"이 "3²" 앞으로 간다. 값의 차례는 AI가 steps로 적는다."""
    choices = split(joined)
    with pytest.raises(Unreadable):
        basis_of(item(choices))
    assert printed(choices, order_by="값", steps=list(range(1, len(choices) + 1))) == choices


def test_values_go_one_way_small_first():
    """옛 도구는 큰 것부터 쓴 순서도 받았다. 기준 하나로 정하므로 작은 것부터로 옮긴다 (바147 1번 "늘 정렬")."""
    assert printed(["-1", "-2", "-3", "-4", "-5"]) == ["-5", "-4", "-3", "-2", "-1"]
    assert printed(["1/2", "1/3", "1/4"]) == ["1/4", "1/3", "1/2"]
    assert printed(["{{1/2}}", "{{1/3}}", "{{1/4}}"]) == ["{{1/4}}", "{{1/3}}", "{{1/2}}"]


@pytest.mark.parametrize("joined", ["간기/전기/중기/후기/말기", "태조/태종/세종/세조/성종", "A₂ 분자/B₂ 분자/C₂ 분자/D₂ 분자"])
def test_answers_are_not_spread_by_swapping_ordered_names(joined):
    choices = joined.split("/")
    named = [(f"문항 {number}", item(choices, order_by="차례", steps=list(range(1, len(choices) + 1)))) for number in (1, 2, 3, 4)]
    assert all(one["choices"] == choices for _, one in arrange_choices(named)[0])


@pytest.mark.parametrize("joined", ["첫째 문단/둘째 문단/셋째 문단", "y = 2x/y = 3x/y = 4x", "ㄱ은 주어이다./ㄴ은 주어이다./ㄷ은 주어이다."])
def test_answers_are_not_spread_when_the_tool_reads_the_order(joined):
    choices = joined.split("/")
    named = [(f"문항 {number}", item(choices)) for number in (1, 2, 3, 4)]
    assert all(one["choices"] == choices for _, one in arrange_choices(named)[0])


def test_plain_numbers_still_move():
    for wrong, right in ((["10 g", "2 g", "5 g"], ["2 g", "5 g", "10 g"]), (["1,500,000", "500,000", "1,000,000"], ["500,000", "1,000,000", "1,500,000"]),
                         (["-1", "-3", "-2"], ["-3", "-2", "-1"])):
        assert printed(wrong) == right


def test_listed_names_follow_the_count_then_the_data():
    """옛 도구는 자료 순서를 알리기만 했다. 이름이 모두 자료에 있으면 도구가 자료 순서로 옮긴다 (바147)."""
    box = ["신라 → 고려 → 조선"]
    assert printed(["고려, 조선", "신라", "고려"], box=box) == ["신라", "고려", "고려, 조선"]
    assert printed(["고려", "신라", "조선"], box=box) == ["신라", "고려", "조선"]


def test_people_follow_the_head_rule():
    """"을은 병과 같은 나이이다"는 을의 선지다(앞머리만 본다). 옛 도구(바144)는 견주는 선지로 보고 "을과 병은"으로 고치라 했다."""
    people = ["갑은 학생이다.", "병은 교사이다.", "을은 병과 같은 나이이다."]
    assert [people[at] for at in arranged_order(item(people))] == ["갑은 학생이다.", "을은 병과 같은 나이이다.", "병은 교사이다."]
    reacts = ["A는 고체이다.", "B는 C와 반응하여 다른 물질이 된다.", "C는 기체이다."]
    assert printed(reacts) == reacts

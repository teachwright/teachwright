"""바157 (r59b 11사례×10, 문항 1 r1 12번): "파란색을 띠는 입자와 보라색을 띠는 입자는"(대상 둘)이 보라색 하나인 선지 앞에 놓였다.

원인: 앞머리를 첫 "는"에서 끊어 "띠는"의 어미를 주제 조사로 읽었다. 그래서 둘째 대상을 못 보고 파란색 하나인 선지로 셌다."""
import pytest

from fill_exam_key import BasisError, basis_of

BLUE, BOTH, PURPLE = ("파란색을 띠는 입자는 (+)전하를 띤다.", "파란색을 띠는 입자와 보라색을 띠는 입자는 같은 종류의 전하를 띤다.",
                      "보라색을 띠는 입자는 (+)전하를 띤다.")
SWAP, IDLE = "두 전극을 바꾸어 연결하면 파란색은 (+)극 쪽으로 이동한다.", "전원 장치를 연결하지 않아도 파란색은 한쪽 끝으로 이동한다."
STEM = "다음은 수용액 속 입자의 이동을 알아보는 실험이다. 이에 대한 설명으로 옳은 것은?"
BOX = ["거름종이 가운데에 파란색 수용액과 보라색 수용액을 섞은 방울을 떨어뜨린다.", "잠시 뒤 파란색은 (−)극 쪽으로, 보라색은 (+)극 쪽으로 이동하였다."]


def ordered(choices, targets, box=BOX, stem=STEM):
    item = {"type": "choice", "stem": stem, "box": box, "choices": choices, "order_by": "대상", "targets": targets}
    try:
        keys = basis_of(item).keys
    except BasisError as error:          # 자료 상자의 이름으로 도구가 스스로 정하는 문항에는 기준을 적지 않는다
        assert "지워 주세요" in str(error)
        return by_tool(choices, box)
    return [choices[at] for at in sorted(range(len(choices)), key=lambda at: keys[at])]


def test_two_objects_come_after_every_single_object():
    assert ordered([BLUE, BOTH, PURPLE, SWAP, IDLE], ["파란색", "보라색"])[:3] == [BLUE, PURPLE, BOTH]


@pytest.mark.parametrize("both", [
    "파란색을 띠는 입자와 보라색을 띠는 입자는 전하의 종류가 다르다.",
    "파란색이 있는 쪽과 보라색이 있는 쪽은 서로 반대이다.",
    "파란색을 나타내는 입자, 보라색을 나타내는 입자는 모두 이온이다.",
    "파란색 입자와 보라색 입자는 같은 전하를 띤다.",
])
def test_other_forms_of_two_objects(both):
    assert ordered([both, PURPLE, BLUE], ["파란색", "보라색"]) == [BLUE, PURPLE, both]


def test_comparison_after_the_subject_is_still_one_object():
    """문장 안에서 다른 대상과 견주어도 앞머리 대상이 하나면 하나인 선지다 (규칙 5)."""
    one = "파란색을 띠는 입자는 보라색을 띠는 입자보다 빠르게 이동한다."
    assert ordered([BOTH, PURPLE, one], ["파란색", "보라색"]) == [one, PURPLE, BOTH]


def test_all_after_one_object_does_not_make_it_a_group():
    """"메테인을 이루는 원소는 모두 세 종류이다"의 "모두"는 원소를 센 말이다. 대상은 메테인 하나다 (지난 문항 견주기에서 찾음)."""
    methane, ammonia = "메테인을 이루는 원소는 모두 두 종류이다.", "암모니아를 이루는 입자 1개에는 수소 원자가 3개 있다."
    group = "두 물질은 모두 화합물이다."
    assert ordered([group, ammonia, methane], ["메테인", "암모니아"], ["메테인과 암모니아의 화학식이다."], "이에 대한 설명으로 옳은 것은?") == [methane, ammonia, group]


def by_tool(choices, box=()):
    item = {"type": "choice", "stem": "이에 대한 설명으로 옳은 것은?", "box": list(box), "choices": choices}
    keys = basis_of(item).keys
    return [choices[at] for at in sorted(range(len(choices)), key=lambda at: keys[at])]


@pytest.mark.parametrize("one, both, two, box", [
    ("A는 작다.", "A가 있는 곳과 B가 있는 곳은 다르다.", "B는 크다.", ["A와 B를 나타낸 그림이다."]),
    ("(가)는 소설이다.", "(가)를 읽은 사람과 (나)를 읽은 사람은 다르다.", "(나)는 시이다.", ["(가)와 (나)를 읽은 기록이다."]),
    ("파란색은 이동한다.", "파란색이 있는 쪽과 보라색이 있는 쪽은 반대이다.", "보라색은 이동한다.", ["파란색과 보라색을 섞은 방울을 떨어뜨린다."]),
])
def test_two_objects_come_last_in_every_way_the_tool_reads_them(one, both, two, box):
    """코드 검토: 고침이 targets 길에만 들어가 표지와 자료 상자로 정하는 문항은 그대로였다."""
    assert by_tool([one, both, two], box) == [one, two, both]


@pytest.mark.parametrize("both", [
    "산소가 발생하는 전극과 수소가 발생하는 전극은 다르다.", "산소가 나타나는 쪽과 수소가 나타나는 쪽은 반대이다.",
    "산소가 녹은 물과 수소가 녹은 물은 투명하다.", "산소가 만든 막과 수소가 만든 막은 다르다.", "산소와 반응하는 물질과 수소와 반응하는 물질은 같다.",
    "산소에 닿는 금속과 수소에 닿는 금속은 다르다.", "산소를 가장 많이 돕는 물질과 수소를 가장 많이 돕는 물질은 다르다.",
])
def test_modifiers_between_two_objects(both):
    one, two = "산소는 무색이다.", "수소는 가볍다."
    assert ordered([one, both, two], ["산소", "수소"], ["산소와 수소를 모은다."], "이에 대한 설명으로 옳은 것은?") == [one, two, both]


@pytest.mark.parametrize("one, two, names", [
    ("산소를 모을 때는 수소와 달리 집기병이 필요하다.", "수소는 가볍다.", ["산소", "수소"]),
    ("가을 기온은 봄과 달리 변화가 크다.", "봄은 따뜻하다.", ["가을", "봄"]),
    ("가을 하늘은 봄의 하늘과 색이 다르다.", "봄은 따뜻하다.", ["가을", "봄"]),
    ("민주주의를 로크는 사회주의와 달리 옹호하였다.", "사회주의는 평등을 앞세운다.", ["민주주의", "사회주의"]),
])
def test_a_real_topic_ends_the_head(one, two, names):
    assert ordered([two, one], names, [f"{names[0]}, {names[1]}에 대한 글이다."], "이에 대한 설명으로 옳은 것은?") == [one, two]


def test_choice_that_binds_all_stays_last():
    one, two, group = "산소는 무색이다.", "수소는 가볍다.", "산소와 질소는 모두 기체이다."
    assert ordered([one, group, two], ["산소", "수소"], ["산소와 수소, 질소를 모은다."], "이에 대한 설명으로 옳은 것은?") == [one, two, group]


@pytest.mark.parametrize("comma", ["A는, B와 달리 크다.", "A의 경우, B보다 크다.", "A에 비해, B는 크다.", "A를 가열할 때, B가 생긴다.", "A를 넣은 뒤, B를 넣는다."])
def test_comma_after_a_topic_does_not_join_objects(comma):
    """sub 검토 1: 주제 뒤 쉼표를 "A, B"로 읽어 둘 이상 선지로 보냈다."""
    assert by_tool(["B는 크다.", comma, "A는 작다."], ["A와 B를 나타낸 그림이다."])[-1] == "B는 크다."


WATER = {"type": "choice", "stem": "표는 증류수와 고체 X, Y를 증류수에 각각 녹인 수용액에 전구를 연결한 결과이다. 이에 대한 해석으로 옳은 것은?",
         "table": {"head": ["액체", "증류수", "X 수용액", "Y 수용액"], "rows": [["전구", "켜지지 않음", "켜짐", "켜지지 않음"]]}}


@pytest.mark.parametrize("water", ["증류수에는 이온이 매우 많이 들어 있다.", "증류수는 전기가 잘 통하는 액체이다."])
def test_named_object_beside_letters_keeps_its_place(water):
    """r60 문항 1 r8 12번: 표의 증류수 → X → Y에서 표지만 보아 증류수 선지가 맨 뒤로 갔다."""
    choices = ["X는 물에 녹아 이온으로 나누어진다.", "Y는 물에 녹아 이온으로 나누어진다.", "Y는 물에 녹아 (+)전하를 띤 입자만 남긴다.", water]
    keys = basis_of({**WATER, "choices": choices}).keys
    assert [choices[at] for at in sorted(range(4), key=lambda at: keys[at])] == [water, *choices[:3]]


def test_letters_stay_when_a_choice_has_no_object():
    choices = ["물에는 이온이 없다.", "X는 물에 녹는다.", "Y는 물에 녹는다."]
    keys = basis_of({**WATER, "choices": choices}).keys
    assert min(range(3), key=lambda at: keys[at]) == 1


def ordered_by_table(choices, head):
    keys = basis_of({**WATER, "table": {"head": ["액체", *head], "rows": [["전구", "꺼짐", "켜짐", "꺼짐"]]}, "choices": choices}).keys
    return [choices[at] for at in sorted(range(len(choices)), key=lambda at: keys[at])]


def test_one_choice_without_an_object_does_not_send_water_back():
    """sub 검토: 대상 없는 선지 하나만 섞여도 증류수가 맨 뒤로 갔다."""
    x, y, water, none = "X는 전해질이다.", "Y는 이온이 있다.", "증류수는 전류가 흐르지 않는다.", "전압을 높이면 밝아진다."
    assert ordered_by_table([x, y, water, none], ["증류수", "X 수용액", "Y 수용액"]) == [water, x, y, none]


def test_width_is_measured_on_the_written_choice():
    """sub 검토: "X에서는"을 "X는"으로 줄인 글로 폭을 재어 순서가 뒤바뀌었다."""
    long, short, water = "X에서는 빛이 난다.", "X는 빛이 잘 난다.", "증류수는 전류가 흐르지 않는다."
    assert ordered_by_table([long, "Y는 이온이 있다.", short, water], ["증류수", "X 수용액", "Y 수용액"]) == [water, short, long, "Y는 이온이 있다."]


def test_letters_keep_their_own_order_when_the_table_turns_them():
    x, y, water = "X는 전해질이다.", "Y는 이온이 있다.", "증류수는 전류가 흐르지 않는다."
    got = ordered_by_table([y, x, water], ["증류수", "Y 수용액", "X 수용액"])
    assert got.index(x) < got.index(y)


def test_one_object_comes_before_a_choice_that_binds_all():
    """r62 문항 1 r2 3번: "일산화 탄소"로 시작하는 선지 둘이 "두 물질은" 뒤에 놓였다. 규칙 (5)는 대상으로 시작하는 선지가 둘 이상이면 그것부터다."""
    none, both1, both2 = "결합한 원자의 수가 다르면 다른 물질이 된다.", "두 물질은 같은 원소로 이루어져 성질이 같다.", "두 물질을 이루는 원소의 종류는 서로 다르다."
    one1, one2 = "일산화 탄소 입자 1개는 원자 3개로 이루어진다.", "일산화 탄소 입자 2개에 든 산소 원자는 4개이다."
    choices = [none, both1, both2, one1, one2]
    item = {"type": "choice", "stem": "다음은 두 물질을 비교한 표이다. 이 자료에 대한 설명으로 옳은 것은?", "choices": choices,
            "table": {"head": ["구분", "일산화 탄소", "이산화 탄소"], "rows": [["입자 1개의 탄소 원자 수", "1", "1"], ["입자 1개의 산소 원자 수", "1", "2"]]}}
    keys = basis_of(item).keys
    assert [choices[at] for at in sorted(range(5), key=lambda at: keys[at])][:2] == [one1, one2]


def test_equal_width_choices_without_a_leading_object_follow_the_material():
    """r62 문항 1 r1 11번: 폭이 같은 두 선지가 보라색 → 파란색으로 놓였다. 자료는 파란색 → 보라색이다."""
    blue, purple = "전극을 서로 바꾸어 연결하면 파란색은 왼쪽으로 이동한다.", "전극을 서로 바꾸어 연결하면 보라색은 왼쪽으로 이동한다."
    first, second = "파란색을 띠는 입자는 (−)전하를 띤다.", "보라색을 띠는 입자는 (+)전하를 띤다."
    got = ordered([first, second, purple, blue], ["파란색", "보라색"], ["파란색 수용액과 보라색 수용액을 떨어뜨린다."], "이에 대한 설명으로 옳은 것은?")
    assert got == [first, second, blue, purple]


def test_counting_times_does_not_bind_objects():
    """sub 검토: "두 번 저으면"을 묶는 선지로 읽어 AI가 적은 길이 기준을 막았다."""
    item = {"type": "choice", "stem": "이에 대한 설명으로 옳은 것은?", "order_by": "길이", "table": {"head": ["물질", "맛"], "rows": [["소금", "짜다"], ["설탕", "달다"]]},
            "choices": ["소금은 물에 잘 녹는다.", "소금은 흰색이다.", "두 번 저으면 빨리 녹는다."]}
    assert basis_of(item).name == "길이"


def test_equal_width_names_that_share_the_first_word():
    a, b = "온도를 높이면 기체 A는 커진다.", "온도를 높이면 기체 B는 커진다."
    first, second = "기체 A는 무겁다.", "기체 B는 가볍다."
    item = {"type": "choice", "stem": "이에 대한 설명으로 옳은 것은?", "choices": [first, second, b, a],
            "table": {"head": ["물질", "무게"], "rows": [["기체 A", "3"], ["기체 B", "1"]]}}
    keys = basis_of(item).keys
    assert keys[3] < keys[2]

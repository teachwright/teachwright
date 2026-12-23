"""r68 문항 1에서 선지가 자료 순서와 어긋난 네 꼴 (r1 7번, r2 12번, r8 5번, r9 2번). 소재는 바꿔 적었다."""
from __future__ import annotations

from fill_exam_key import arranged_order


def ordered(choices: list[str], **item) -> list[str]:
    one = {"stem": "이에 대한 설명으로 옳은 것은?", "choices": choices, **item}
    return [choices[at] for at in arranged_order(one)]


def test_scattered_letters_named_in_the_stem_are_labels():
    wanted = ["B와 G는 같은 모둠이다.", "B와 K는 같은 모둠이다.", "G와 H는 같은 모둠이다.", "G와 K는 같은 모둠이다.", "K와 M은 같은 모둠이다."]
    stem = "그림은 자리표의 일부이다. 옳은 것은? (단, B, G, H, K, M은 임의의 기호이다.)"
    assert ordered(wanted[::-1], stem=stem) == wanted


def test_signs_follow_the_material_when_widths_are_equal():
    choices = ["막대는 (−)전하를 띠고 있다.", "막대는 (+)전하를 띠고 있다."]
    assert ordered(choices, box=["(+)극과 (−)극을 잇는다."], order_by="길이") == choices[::-1]
    assert ordered(choices[::-1], box=["(−)극과 (+)극을 잇는다."], order_by="길이") == choices


def test_choices_that_act_on_a_target_follow_the_material():
    wanted = ["큰 화분만 창가에 남기고 나머지는 모두 안으로 옮긴다.", "큰 화분과 긴 화분의 자리를 바꾼다.", "큰 화분과 둥근 화분을 안으로 옮긴다.",
              "긴 화분과 둥근 화분의 자리를 바꾼다.", "세 가지 화분을 모두 안으로 옮긴다."]
    box = ["큰 화분은 장미, 긴 화분은 난초, 둥근 화분은 국화를 심었다."]
    assert ordered(wanted[::-1], box=box) == wanted


def test_a_two_word_name_ending_with_another_target_is_a_target():
    wanted = ["황화 철은 한 종류의 원소이다.", "황화 철은 두 종류의 원소로 이루어진다.", "철은 황화 철과 황이 결합한 물질이다.", "황은 철과 황화 철로 나누어진다."]
    box = ["황화 철 가루를 나누었다.", "철과 황은 더 나누어지지 않았다."]
    assert ordered(wanted[::-1], box=box) == wanted


def test_two_labels_followed_by_all_keep_label_order():
    wanted = ["(가)는 고체이다.", "(나)는 액체이다.", "(다)는 기체이다.", "(가)와 (나)는 모두 온도가 매우 높은 상태에 있다.", "(가)와 (다)는 모두 차갑다."]
    assert ordered(wanted[::-1], stem="그림은 (가)~(다)를 나타낸 것이다.") == wanted


def test_listed_label_sequences_follow_the_labels():
    wanted = ["(가) → (나) → (다)", "(나) → (가) → (다)", "(나) → (다) → (가)", "(다) → (나) → (가)"]
    assert ordered(wanted[::-1], stem="일어난 순서는?", box=["(가) 끓는다.", "(나) 녹는다.", "(다) 언다."]) == wanted


def test_a_name_in_the_predicate_is_not_joined_to_the_head():
    wanted = ["은행나무 모형에서 잎 1개를 빼면 소나무 모형이 된다.", "소나무 모형에 잎 1개를 더하면 은행나무 모형이 된다.", "은행나무와 소나무는 잎이 같다."]
    table = {"head": ["나무", "잎", "가지"], "rows": [["은행나무", "5", "6"], ["소나무", "6", "6"]]}
    assert ordered(wanted[::-1], table=table) == wanted


def test_a_target_with_its_property_is_the_target():
    wanted = ["거미는 물속에 산다.", "거미 다리는 나비 다리보다 많다.", "나비는 날개가 없다.", "모두 겨울에 잔다."]
    assert ordered(wanted[::-1], box=["거미 3마리와 나비 2마리가 있다."]) == wanted


def test_a_whole_compared_with_its_part_is_a_target():
    wanted = ["원자 속은 거의 비어 있다.", "원자의 지름은 원자핵 지름의 두 배이다.", "원자핵은 원자보다 크다.", "원자핵이 원자 부피를 거의 다 차지한다.", "원자와 원자핵은 크기가 같다."]
    box = ["원자를 호수만큼 키우면 원자핵은 호수 가운데 뜬 콩알만 하다."]
    assert sorted(ordered(wanted[::-1], box=box)[:2]) == sorted(wanted[:2])
    assert ordered(wanted[::-1], box=box)[-1] == wanted[-1]
    inside = ["원자의 속은 콩알로 가득 차 있다.", "원자 내부의 대부분은 빈 공간이다.", "원자핵은 원자보다 크다."]
    assert ordered(inside[::-1], box=box)[-1] == inside[-1]


def test_labelled_objects_and_seed_names_are_targets():
    wanted = ["화분 A만 그늘로 옮긴다.", "화분 B를 햇빛으로 옮긴다.", "두 화분을 모두 버린다."]
    table = {"head": ["구분", "화분 A", "화분 B"], "rows": [["물", "준다", "안 준다"]]}
    assert ordered(wanted[::-1], table=table) == wanted
    seeds = ["강낭콩씨는 호박씨보다 길다.", "봉숭아씨가 가장 작다.", "호박씨는 둥글다.", "네 씨는 색이 같다."]
    table = {"head": ["씨", "길이"], "rows": [["강낭콩", "15"], ["봉숭아", "2"], ["호박", "13"]]}
    assert ordered(seeds[::-1], table=table) == seeds


def test_all_the_targets_listed_one_by_one_come_last():
    wanted = ["(가)는 고체이다.", "(나)와 (다)는 액체이다.", "(가), (나), (다)는 모두 물질이다."]
    assert ordered(wanted[::-1], stem="그림은 (가)~(다)를 나타낸 것이다.") == wanted
    wanted = ["은행나무는 잎이 진다.", "소나무와 잣나무는 늘 푸르다.", "은행나무, 소나무, 잣나무는 모두 나무이다."]
    table = {"head": ["나무", "잎"], "rows": [["은행나무", "1"], ["소나무", "2"], ["잣나무", "5"]]}
    assert ordered(wanted[::-1], table=table) == wanted


def test_some_of_the_targets_followed_by_all_keep_label_order():
    wanted = ["A는 고체이다.", "A, B, C는 모두 단단하다.", "B와 D는 색이 같다."]
    assert ordered(wanted[::-1], stem="그림은 A~D를 나타낸 것이다.") == wanted


def test_names_joined_by_and_are_joined():
    wanted = ["은행나무는 잎이 진다.", "소나무는 늘 푸르다.", "잣나무는 씨가 크다.", "은행나무 및 소나무는 산에 산다."]
    table = {"head": ["나무", "잎"], "rows": [["은행나무", "1"], ["소나무", "2"], ["잣나무", "5"]]}
    assert ordered(wanted[::-1], table=table) == wanted


def test_names_joined_with_a_stressed_particle_are_joined():
    wanted = ["소금의 맛을 지닌다.", "설탕의 맛을 지닌다.", "소금과도 설탕과도 맛이 다르다.", "소금과 설탕을 섞은 맛이 그대로 난다."]
    table = {"head": ["가루", "맛"], "rows": [["소금", "짜다"], ["설탕", "달다"], ["가루 W", "쓰다"]]}
    assert ordered(wanted[::-1], table=table) == wanted


def test_names_with_amounts_in_a_cell_are_targets():
    wanted = ["딸기의 수가 서로 다르다.", "사과의 수가 다르다.", "과일의 종류가 다르다."]
    table = {"head": ["접시", "담은 것"], "rows": [["첫째", "딸기 2개, 사과 1개"], ["둘째", "딸기 2개, 사과 2개"]]}
    assert ordered(wanted[::-1], table=table) == wanted


def test_names_explained_with_a_colon_are_targets():
    wanted = ["흰 깃발과 빨간 깃발을 문 앞에 나란히 세운다.", "흰 깃발과 노란 깃발을 바꾼다.", "빨간 깃발과 노란 깃발을 뗀다."]
    box = ["<뜻> 흰 깃발: 출발, 빨간 깃발: 멈춤, 노란 깃발: 천천히"]
    assert ordered(wanted[::-1], box=box) == wanted


def test_a_number_without_a_unit_is_part_of_the_name():
    wanted = ["실험 1은 실패했다.", "실험 2는 성공했다.", "온도가 낮다.", "실험 시간이 짧다."]
    table = {"head": ["구분", "온도"], "rows": [["실험 1", "20 ℃"], ["실험 2", "30 ℃"]]}
    assert ordered(wanted[::-1], table=table) == wanted
    wanted = ["버스 12는 빠르다.", "버스 14는 느리다.", "기차 14는 길다.", "버스는 바퀴가 있다."]
    table = {"head": ["탈것", "자리"], "rows": [["버스 12", "6"], ["버스 14", "8"], ["기차 14", "7"]]}
    assert ordered(wanted[::-1], table=table) == wanted

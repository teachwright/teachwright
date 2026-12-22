"""바166: 모든 문항 쌍의 단서 대조 기록이 없으면 시험지를 내지 않는다 (r58·r62·r63 문항 1). 소재는 시험 문제와 다르게 한다."""
import copy

import pytest

from fill_exam_arrange import arrange_choices
from fill_exam_judge import FillError
from fill_exam_parts import questions
from fill_exam_pairs import check_clues, open_pairs, teacher_notes
from fill_exam_spec import PASSAGE, _validate


def with_clues(spec):
    """다른 기능을 보는 시험의 지시에 대조 기록을 채운다. 지시가 바르지 않거나 문항이 하나면 그대로."""
    try:
        whole = arrange_choices(_validate(spec)[1])[0]
        told = "\n".join(open_pairs(whole, None, spec.get("key")))
    except (FillError, TypeError, KeyError, AttributeError):
        return spec
    if not told:
        return spec
    items = [item for _, item in whole if item["type"] != PASSAGE]
    keys = [str(at) for at in range(1, len(items) + 1)] + [f"지문{at}" for at in range(1, len(whole) - len(items) + 1)]
    records = {at: {"fact": f"{at}번 문항의 사실: {item['stem']}", "near": {to: f"견준 자리 {at} 대 {to}: 이 시험에서 보지 않는 까닭" for to in keys if to != at},
                    "parts": {one: f"교사가 정함: 이 시험에서 보지 않는 물음 {at}의 {one}" for one in questions(item)}} for at, item in zip(keys, items)}
    return {**spec, "clues": {"code": told.split('"code": "')[1].split('"')[0], "items": records}}


def choice(stem, choices, answer=1, **more):
    verdicts = [("정답: 자료의 내용과 맞음" if at == answer - 1 else "오답: 자료의 내용과 다름") for at in range(len(choices))]
    return {"type": "choice", "stem": stem, "choices": choices, "answer": answer, "verdicts": verdicts, **more}


ITEMS = [choice("지도에서 높이가 같은 곳을 이은 선은?", ["등고선", "해안선", "국경선"]),
         choice("강의 상류에서 볼 수 있는 지형은?", ["좁은 골짜기", "넓은 삼각주", "모래 언덕"]),
         {"type": "written", "stem": "사막에 사는 동물의 특징을 쓰시오."}]
FULL = {"1": {"fact": "높이가 같은 곳을 이은 선은 등고선이다", "near": {"2": "상류의 지형만 묻고 지도의 선은 나오지 않음"}},
        "2": {"fact": "상류는 물살이 빨라 좁은 골짜기가 생긴다", "near": {"1": "지도의 선 이름만 묻고 강은 나오지 않음"}},
        "3": {"fact": "사막 동물은 물을 적게 쓰고 귀가 크다", "near": {"2": "강의 지형을 묻고 동물은 나오지 않음"}}}


def named(items):
    return [(f"문항 {at}", item) for at, item in enumerate(items, 1)]


def code_of(items):
    text = "\n".join(open_pairs(named(items), None))
    return text.split('"code": "')[1].split('"')[0]


def asked(items, records):
    return open_pairs(named(items), {"code": code_of(items), "items": records})


def test_nothing_recorded_is_blocked_and_the_shape_is_shown():
    told = "\n".join(open_pairs(named(ITEMS), None))
    assert '"clues"' in told and '"fact"' in told and '"near"' in told


def test_a_full_record_passes():
    assert asked(ITEMS, FULL) == []


def test_one_item_has_no_pairs():
    assert open_pairs(named(ITEMS[:1]), None) == []


@pytest.mark.parametrize("change", [lambda r: r.pop("3"), lambda r: r["1"].update(fact="선"), lambda r: r["1"].update(near={}),
                                    lambda r: r["1"].update(near={"2": "없음"}), lambda r: r["1"].update(near={"1": "제 문항을 가리키는 까닭을 적음"}),
                                    lambda r: r["1"].update(near={"9": "없는 문항을 가리키는 까닭을 적음"})])
def test_a_missing_part_is_asked(change):
    records = copy.deepcopy(FULL)
    change(records)
    assert asked(ITEMS, records)


@pytest.mark.parametrize("reason", ["약한 단서지만 그대로 두어도 괜찮음", "답을 직접 알려 주지는 않으므로 괜찮음", "답을 직접 밝히지 않아서 그대로 둠"])
def test_a_reason_that_admits_a_clue_is_not_a_reason(reason):
    assert asked(ITEMS, {**FULL, "1": {**FULL["1"], "near": {"2": reason}}})


def test_a_changed_item_must_be_compared_again():
    code = code_of(ITEMS)
    changed = [ITEMS[0], {**ITEMS[1], "stem": "강의 하류에서 볼 수 있는 지형은?"}, ITEMS[2]]
    told = "\n".join(open_pairs(named(changed), {"code": code, "items": FULL}))
    assert "바뀐 문항: 2번" in told and "1번" not in told.split("바뀐 문항:")[1].split(".")[0]


def test_layout_changes_do_not_ask_again():
    code = code_of(ITEMS)
    assert open_pairs(named([{**ITEMS[0], "layout": "5x1", "points": 4}, *ITEMS[1:]]), {"code": code, "items": FULL}) == []


def test_words_of_the_fact_found_in_another_item_need_a_reason():
    items = [*ITEMS, choice("표는 하천 지형을 정리한 것이다. 옳은 것은?", ["하류의 삼각주는 넓다.", "바다는 얕다.", "산은 낮다."], box=["물살이 빨라 골짜기가 좁다."])]
    records = {**FULL, "4": {"fact": "하류는 물살이 느려 모래가 쌓인다", "near": {"3": "동물의 특징만 묻고 하천은 나오지 않음"}}}
    told = "\n".join(asked(items, records))
    assert "2번" in told and "4번" in told and "골짜기" in told
    records["2"] = {**FULL["2"], "near": {"4": "상류라는 말이 없어 어디의 모습인지 알 수 없음"}}
    assert not any("2번" in line and "골짜기" in line for line in asked(items, records))


def test_symbols_and_names_are_one_thing():
    items = [choice("기체 (가)의 이름은?", ["아르곤", "헬륨", "수소"], box=["전구 속에 넣는 기체"]), choice("원소 기호로 옳은 것은?", ["Ca", "Cd", "Cr"], box=["전구에 Ar을 넣는다."]), ITEMS[2]]
    records = {"1": {"fact": "전구 속에 넣는 기체는 아르곤이다", "near": {"3": "사막 동물만 묻고 기체는 나오지 않음"}},
               "2": {"fact": "칼슘의 원소 기호는 Ca이다", "near": {"3": "사막 동물만 묻고 기호는 나오지 않음"}}, "3": FULL["3"]}
    assert any("1번" in line and "2번" in line for line in asked(items, records))


COUNTED = [choice("이산화 황 분자 3개를 화학식으로 나타낸 것은?", ["3SO₂", "SO₂", "S₃O₆"]), choice("이 카드에 대한 설명으로 옳은 것은?", ["분자는 4개이다.", "원자는 4개이다.", "원소는 4가지이다."], box=["4H₂S"]), ITEMS[2]]


def test_a_count_before_a_formula_shown_elsewhere_must_be_fixed():
    records = {"1": {"fact": "분자의 수는 화학식 앞에 쓴다", "near": {"2": "물질이 달라서 답이 좁혀지지 않는다고 봄"}},
               "2": {"fact": "앞의 수는 분자의 수를 나타낸다", "near": {"1": "물질이 달라서 답이 좁혀지지 않는다고 봄"}}, "3": FULL["3"]}
    told = "\n".join(asked(COUNTED, records))
    assert "4H₂S" in told and "고쳐" in told
    records["1"]["near"]["2"] = "교사가 정함: 두 문항을 그대로 써 달라고 하심"
    assert asked(COUNTED, records) == []


def test_formulas_without_a_count_are_fine():
    items = [COUNTED[0], {**COUNTED[1], "box": ["H₂S"]}, ITEMS[2]]
    assert not any("고쳐" in line and "H₂S" in line for line in open_pairs(named(items), None))


@pytest.mark.parametrize("bad", [[], {"items": []}, {"code": 3, "items": {}}, {"code": "A", "items": {"1": "글"}}, {"code": "A", "items": {"1": {"fact": "글", "near": []}}}, {"code": "A", "items": {}, "더": 1}])
def test_a_wrong_shape_is_told(bad):
    with pytest.raises(FillError):
        check_clues(bad)


def test_table_cells_and_ions_are_not_counted_formulas():
    """표의 칸을 이어 읽은 "18 1 A", "6 X"와 이온식 오답 "2Mg⁺"은 분자 수를 붙인 화학식이 아니다 (지난 시험지 194벌에서 나온 헛알림)."""
    table = {"head": ["주기", "1족", "18족"], "rows": [["2", "B", "C"], ["3", "X", "Y"]]}
    items = [COUNTED[0], choice("이온식으로 옳은 것은?", ["K⁺", "2K⁺", "K₂⁺"], table=table), ITEMS[2]]
    assert not any("고쳐 주세요" in line for line in open_pairs(named(items), None))


def test_labels_bare_numbers_and_plain_verbs_are_not_shared_words():
    items = [choice("옳은 것은?", ["B는 모두 12 이상이다.", "C는 가장 다른 것이다.", "D이다."]), choice("바르게 짝 지은 것은?", ["B가 다른 것은 모두 12", "나", "다"]), ITEMS[2]]
    assert not any("도구가 찾은 겹치는 쌍" in line for line in open_pairs(named(items), None))


def test_numbers_with_a_unit_are_shared_words():
    items = [choice("이 상자의 부피는?", ["250 mL", "300 mL", "350 mL"]), choice("옳은 것은?", ["무겁다.", "가볍다.", "같다."], box=["상자에 물 250 mL를 부으면 부피가 꼭 맞는다."]), ITEMS[2]]
    records = {"1": {"fact": "상자의 부피는 세 변을 곱한 250 mL이다", "near": {"3": "사막 동물만 묻고 상자는 나오지 않음"}}, "2": FULL["2"], "3": FULL["3"]}
    assert any("250 mL" in line for line in asked(items, records))


# ---- sub 검토 (2026-12-22 r64)
def test_the_same_words_everywhere_are_not_a_record():
    records = {str(at): {"fact": "정답을 알게 하는 사실입니다", "near": {str(at % 3 + 1): "서로 다른 내용이라 좁혀지지 않음"}} for at in (1, 2, 3)}
    assert any("같은 말" in line for line in asked(ITEMS, records))


def test_a_whole_answer_shown_elsewhere_is_asked():
    items = [choice("물이 끓는 온도는?", ["100 ℃", "50 ℃", "0 ℃"]), ITEMS[0], choice("옳은 것은?", ["물은 100 ℃에서 끓는다.", "물은 가볍다.", "물은 달다."])]
    assert any("1번 정답과 3번 글" in line for line in open_pairs(named(items), None))


@pytest.mark.parametrize("reason", ["단서가 될 수 있지만 물질이 달라 괜찮음", "답을 지우는 데 도움이 될 수 있음을 알지만 둠", "답을 조금 좁히지만 하나로 정해지지는 않음", "힌트가 되지만 그대로 두어도 됨"])
def test_more_ways_to_admit_a_clue(reason):
    assert asked(ITEMS, {**FULL, "1": {**FULL["1"], "near": {"2": reason}}})


@pytest.mark.parametrize("reason", ["약간의 산을 넣는 실험만 묻고 지도는 나오지 않음", "싹이 어느 정도 자랐는지만 묻고 지도는 나오지 않음", "지도의 이름이 없어 무엇인지 직접 말하지 않음", "부피에 큰 영향을 준다는 내용이라 지도와 다름"])
def test_plain_reasons_with_those_words_pass(reason):
    assert asked(ITEMS, {**FULL, "1": {**FULL["1"], "near": {"2": reason}}}) == []


def test_item_names_other_than_numbers_are_told():
    with pytest.raises(FillError, match="차례의 번호"):
        check_clues({"code": "A", "items": {"서답형 1": FULL["3"]}})


PASSAGE_ITEM = {"type": "passage", "count": 1, "lead": "다음 글을 읽고 물음에 답하시오.", "paragraphs": ["높이가 같은 곳을 이은 선은 등고선이다."]}


def test_a_passage_is_compared_with_items_outside_it():
    """지문에 딸린 문항은 지문을 보고 푸는 것이 맞고, 딸리지 않은 문항에는 단서가 된다."""
    outside = [(None, PASSAGE_ITEM), (None, ITEMS[1]), (None, ITEMS[0]), (None, ITEMS[2])]
    told = "\n".join(open_pairs(outside, None))
    assert "2번 정답과 지문1 글" in told and "1번 정답과 지문1" not in told
    code = told.split('"code": "')[1].split('"')[0]
    records = {"1": FULL["2"], "2": {**FULL["1"], "near": {"1": "상류의 지형만 묻고 지도의 선은 나오지 않음"}}, "3": {**FULL["3"], "near": {"1": "강의 지형을 묻고 동물은 나오지 않음"}}}
    records["1"] = {**FULL["2"], "near": {"2": FULL["2"]["near"]["1"]}}
    assert any("지문1" in line for line in open_pairs(outside, {"code": code, "items": records}))
    records["2"]["near"]["지문 1"] = "이 시험에서는 지문의 문장이 바뀌었다고 보고 적은 까닭"
    assert open_pairs(outside, {"code": code, "items": records}) == []


def test_a_pair_left_by_the_teacher_is_told_in_the_notes():
    clues = {"code": "A", "items": {"1": {"fact": "분자의 수는 앞에 쓴다", "near": {"2": "교사가 정함: 그대로 써 달라고 하심"}}}}
    assert any("1번" in note and "2번" in note and "확인 필요" in note for note in teacher_notes(clues))
    assert teacher_notes({"code": "A", "items": FULL}) == [] == teacher_notes(None)


# ---- r64 문항 1 r2·r7·r8: 정답이 아니라 오답 하나를 지우게 하거나 <보기>의 한 진술을 알려 주는 단서
def test_a_sentence_that_removes_a_wrong_choice_is_asked():
    first = choice("다음 동물을 옳게 분류한 것은?", ["개구리는 양서류이다.", "고래는 어류이다.", "뱀은 조류이다."], box=["피부로 숨을 쉬는 동물이 있다."])
    first["verdicts"] = ["정답: 피부로 숨을 쉰다", "오답: 새끼를 낳는 포유류이다", "오답: 비늘이 있는 파충류이다"]
    other = choice("㉠에 들어갈 말은?", ["젖", "알", "씨"], box=["바다에 사는 포유류에는 고래와 물개가 있다."])
    told = "\n".join(open_pairs(named([first, other, ITEMS[2]]), None))
    assert "1번 ②" in told and "고래와 물개" in told
    records = {"1": {"fact": "개구리는 피부로 숨을 쉬는 양서류이다", "near": {"3": "사막 동물의 특징만 묻고 분류는 나오지 않음"}},
               "2": {"fact": "새끼를 기르는 데 먹이는 것은 젖이다", "near": {"3": "사막 동물만 묻고 새끼는 나오지 않음"}}, "3": FULL["3"]}
    assert any("1번" in line and "2번" in line for line in asked([first, other, ITEMS[2]], records))


def test_a_sentence_that_proves_a_statement_is_asked():
    first = {"type": "combo_table", "stem": "옳은 것만을 있는 대로 고른 것은?", "bogi": ["ㄱ. 화강암은 땅속에서 천천히 식는다.", "ㄴ. 현무암은 밝다."], "choices": ["ㄱ", "ㄴ", "ㄱ, ㄴ"], "answer": 1,
             "verdicts": {"ㄱ": "맞음: 알갱이가 크다", "ㄴ": "틀림: 어둡다"}}
    other = choice("이 돌의 쓰임은?", ["비석", "연필", "숯"], box=["땅속 깊은 곳의 마그마가 식으면 화강암이 된다."])
    assert "1번 ㄱ" in "\n".join(open_pairs(named([first, other, ITEMS[2]]), None))


def symbol_item(**more):
    return choice("표에서 가장 무거운 원소의 기호는?", ["K", "Ka", "P", "Fe"], box=["칼륨과 철의 무게를 쟀다."], **more)


def test_a_symbol_named_elsewhere_must_be_fixed():
    other = choice("물질의 화학식으로 옳은 것은?", ["PH₃", "P₃H", "PH"], box=["인 1개와 수소 3개로 이루어진 물질"])
    told = "\n".join(open_pairs(named([symbol_item(), other, ITEMS[2]]), None))
    assert "인(P)" in told and "고쳐" in told


@pytest.mark.parametrize("box", ["인 1개와 수소 3개로 이루어진 물질", "PH₃의 무게를 쟀다."])
def test_only_a_name_or_only_a_symbol_is_fine(box):
    other = choice("옳은 것은?", ["무겁다.", "가볍다.", "같다."], box=[box])
    assert "인(P)" not in "\n".join(open_pairs(named([symbol_item(), other, ITEMS[2]]), None))


def test_a_label_letter_is_not_a_symbol():
    other = choice("옳은 것은?", ["P는 무겁다.", "Q는 가볍다.", "같다."], box=["물질 P와 Q에 인을 넣었다."])
    assert "인(P)" not in "\n".join(open_pairs(named([symbol_item(), other, ITEMS[2]]), None))


def test_choices_that_are_only_labels_are_not_symbols():
    labels = choice("표에서 1족에 있는 것은?", ["A", "B", "C", "D"], box=["주기율표의 일부이다."])
    other = choice("화학식으로 옳은 것은?", ["CH₄", "C₄H", "CH"], box=["탄소 1개와 수소 4개로 이루어진 물질"])
    assert "탄소(C)" not in "\n".join(open_pairs(named([labels, other, ITEMS[2]]), None))


def test_a_brief_statement_is_asked_even_with_common_words():
    first = choice("옳게 분류한 것은?", ["개구리는 양서류이다.", "고래는 어류이다.", "뱀은 조류이다."])
    first["verdicts"] = ["정답: 피부로 숨을 쉼", "오답: 새끼를 낳으므로 포유류임", "오답: 비늘이 있는 파충류임"]
    many = [choice(f"{n}번째 바다에 대한 설명으로 옳은 것은?", ["깊다.", "얕다.", "맑다."], box=["고래는 포유류이다."]) for n in ("첫", "둘", "셋", "넷")]
    assert "1번 ②" in "\n".join(open_pairs(named([first, *many]), None))


def test_a_written_answer_told_by_another_item_is_asked():
    """서답형의 답은 지시에 없으므로 fact에 적은 핵심과 견준다."""
    written = {"type": "written", "stem": "이 새가 먼 거리를 옮겨 다니는 까닭을 서술하시오.", "points": 5}
    other = choice("㉠에 들어갈 말은?", ["제비", "참새", "까치"], box=["가을에 먹이가 부족해지면 따뜻한 남쪽으로 떠난다."])
    records = {"1": {"fact": "늦가을에 떠나는 새는 제비이다", "near": {"2": "사막에 사는 동물만 묻고 새는 나오지 않음"}},
               "2": FULL["3"], "3": {"fact": "먹이가 줄어 남쪽으로 옮긴다", "near": {"2": "사막에 사는 동물만 묻고 옮겨 다니는 새는 나오지 않음"}}}
    assert any("3번" in line and "1번" in line and "먹이" in line for line in asked([other, ITEMS[2], written], records))


# ---- sub 검토 (2026-12-22 r65)
@pytest.mark.parametrize("box", ["DNA에는 질소가 들어 있다.", "ATP에는 인이 들어 있다.", "철수는 Fe₂O₃의 무게를 쟀다."])
def test_other_words_are_not_symbols(box):
    asks = choice("표의 원소를 기호로 옳게 나타낸 것은?", ["N, Mg", "P, Na", "Fe, K"])
    other = choice("옳은 것은?", ["무겁다.", "가볍다.", "같다."], box=[box])
    assert "이름과 함께 나와" not in "\n".join(open_pairs(named([asks, other, ITEMS[2]]), None))


def test_a_place_question_is_not_about_symbols():
    asks = choice("그림에서 가장 오른쪽에 있는 것은?", ["Na", "Mg", "N"])
    other = choice("옳은 것은?", ["PH₃", "NH₃", "N₃H"], box=["질소 1개와 수소 3개"])
    assert "이름과 함께 나와" not in "\n".join(open_pairs(named([asks, other, ITEMS[2]]), None))


@pytest.mark.parametrize("asks", [
    choice("옳게 짝 지은 것은?", ["인 - P", "인 - Pi", "인 - In"]),
    {"type": "written", "stem": "인의 원소 기호를 쓰시오.", "points": 3},
])
def test_pairs_of_name_and_symbol_and_written_symbols_are_seen(asks):
    other = choice("화학식으로 옳은 것은?", ["PH₃", "P₃H", "PH"], box=["인 1개와 수소 3개로 이루어진 물질"])
    assert "인(P)" in "\n".join(open_pairs(named([other, ITEMS[2], asks]), None))


def test_a_changed_item_is_asked_again():
    first = choice("다음 동물을 옳게 분류한 것은?", ["개구리는 양서류이다.", "고래는 어류이다.", "뱀은 조류이다."])
    first["verdicts"] = ["정답: 피부로 숨을 쉰다", "오답: 새끼를 낳는 포유류이다", "오답: 비늘이 있는 파충류이다"]
    before = choice("㉠에 들어갈 말은?", ["젖", "알", "씨"], box=["새끼에게 ㉠을 먹인다."])
    after = {**before, "box": ["바다에 사는 포유류에는 고래와 물개가 있다."]}
    code = open_pairs(named([first, before, ITEMS[2]]), None)[-1].split('"code": "')[1].split('"')[0]
    records = {"1": {"fact": "개구리는 피부로 숨을 쉬는 양서류이다", "near": {"2": "새끼에게 먹이는 것만 묻고 동물의 무리는 없음"}},
               "2": {"fact": "새끼에게 먹이는 것은 젖이다", "near": {"3": "사막 동물만 묻고 새끼는 나오지 않음"}}, "3": FULL["3"]}
    assert any("고래와 물개" in line for line in open_pairs(named([first, after, ITEMS[2]]), {"code": code, "items": records}))


def test_the_same_reason_with_only_numbers_changed_is_told():
    records = {**FULL, "1": {**FULL["1"], "near": {"2": "2번은 다른 내용을 물어 좁혀지지 않음", "3": "3번은 다른 내용을 물어 좁혀지지 않음"}}}
    assert any("같은 말" in line for line in asked(ITEMS, records))


# ---- 독립 검토 (2026-12-22 r65)
@pytest.mark.parametrize("first, other", [
    (choice("그림에서 PQ의 길이는?", ["2AB", "AB", "3AB"]), "삼각형 ABC에서 BC = 2AD이다."),
    (choice("가장 큰 용량은?", ["8GB", "512MB", "1TB"]), "4GB 파일을 옮겼다."),
    (choice("㉠에 들어갈 것은?", ["2SO₃", "SO₃", "S₂O₃"], box=["2SO₂ + O₂ → ㉠"]), "2CO + O₂ → 2CO₂"),
])
def test_other_subjects_and_equations_are_not_blocked(first, other):
    items = [first, choice("옳은 것은?", ["길다.", "짧다.", "같다."], box=[other]), ITEMS[2]]
    assert "분자의 수를 화학식" not in "\n".join(open_pairs(named(items), None))


def test_single_letter_symbols_are_seen_when_the_item_names_the_element():
    asks = choice("산소의 원소 기호로 옳은 것은?", ["O", "P", "C"])
    other = choice("화학식으로 옳은 것은?", ["PH₃", "P₃H", "PH"], box=["인 1개와 수소 3개로 이루어진 물질"])
    assert "인(P)" in "\n".join(open_pairs(named([asks, other, ITEMS[2]]), None))


@pytest.mark.parametrize("reason", ["2번 자료는 지형을 다루어 1번을 푸는 데 도움이 되지 않는다", "강의 이름만 있어 1번을 가리는 힌트가 되지 않는다", "지형만 다루어 1번 정답을 조금도 알려 주지 않는다"])
def test_denials_are_not_admissions(reason):
    assert asked(ITEMS, {**FULL, "1": {**FULL["1"], "near": {"2": reason}}}) == []


def test_numbers_not_in_the_paper_and_doubles_are_told():
    assert any("없는 번호" in line for line in asked(ITEMS, {**FULL, "9": FULL["3"]}))
    with pytest.raises(FillError, match="두 번"):
        check_clues({"code": "A", "items": {"1": FULL["1"], "1번": FULL["1"]}})


def test_an_equation_answer_shown_elsewhere_is_asked():
    items = [choice("해는?", ["x = 2", "x = 3", "x = 5"]), choice("옳은 풀이는?", ["가", "나", "다"], box=["2x = 4이므로 x = 2이다."]), ITEMS[2]]
    assert any("1번 정답과 2번 글" in line for line in open_pairs(named(items), None))


def test_the_written_answer_in_the_key_is_compared_and_marks_the_item():
    written = {"type": "written", "stem": "이 새가 먼 거리를 옮겨 다니는 까닭을 서술하시오.", "points": 5}
    items = [choice("㉠에 들어갈 말은?", ["제비", "참새", "까치"], box=["가을에 먹이가 부족해지면 따뜻한 남쪽으로 떠난다."]), written, ITEMS[0]]
    key = lambda text: [{"type": "heading", "level": 2, "text": "서답형 1 채점 기준"}, {"type": "paragraph", "text": f"예시 답안: {text}"}]
    told = open_pairs(named(items), None, key("겨울에 먹이가 부족해져 남쪽으로 이동하기 때문이다."))[-1]
    assert "2번 정답과 1번 글" in told
    assert told.split('"code": "')[1][:9] != open_pairs(named(items), None, key("다른 답이다."))[-1].split('"code": "')[1][:9]


@pytest.mark.parametrize("answer, said", [(1, "①이"), (2, "②가"), (3, "③이")])
def test_the_last_line_of_statements_reads_right(answer, said):
    from fill_exam_checks import statement_lines
    item = {"choices": ["ㄱ", "ㄴ", "ㄱ, ㄴ"], "answer": answer, "verdicts": {"ㄱ": "맞음: 가", "ㄴ": "맞음: 나"}}
    assert statement_lines(item)[-1].endswith(f"고른 {said} 정답이다.")

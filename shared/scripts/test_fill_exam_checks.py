"""<보기> 판정, 변인 문항, 정답 쏠림을 글로 고치지 않기 (Codex 호환 시험 10차 문제 25~27, 2026-12-15)."""
import re
import pytest

from fill_exam_arrange import _explained, arrange_choices
from fill_exam_checks import TWO_WAYS, reading_notes, shape_notes
from fill_exam_judge import settle
from fill_exam_order import choice_order_notes
from fill_exam_spec import _validate, verdict_notes
from fill_hwpx import FillError

BOGI = {"type": "combo_table", "stem": "옳은 것만을 <보기>에서 있는 대로 고른 것은?", "points": 3, "bogi": ["양분은 생장에 쓰인다.", "호흡은 낮에만 한다.", "호흡은 에너지를 얻는다."],
        "choices": ["ㄱ", "ㄴ", "ㄱ, ㄴ", "ㄱ, ㄷ", "ㄴ, ㄷ"], "answer": 4,
        "verdicts": {"ㄱ": "맞음: 양분은 생장에 쓰인다", "ㄴ": "틀림: 밤에도 한다", "ㄷ": "맞음: 양분을 분해한다"}}
KEEP = {"change": "빛의 세기", "keep": ["온도", "물의 양"], "measure": "기포 수"}
VARIABLE = {"type": "combo_table", "stem": "빛의 세기가 광합성에 미치는 영향을 알아볼 때 같게 해야 하는 조건은?", "points": 3, "variables": KEEP,
            "choices": ["물의 양", "빛의 세기", "기포의 수", "관찰한 사람", "기록한 종이"], "order_by": "길이", "answer": 1}


def check(base, **change):
    item = {key: value for key, value in {**base, **change}.items() if value is not None}
    return _validate({"items": [item]})[1]


# ---------------------------------------------------------------- <보기>

def test_statement_verdicts_make_the_explanation():
    moved, _ = arrange_choices(check(BOGI))
    texts = [block["text"] for block in _explained(3, moved[0][1], 3)]
    assert texts == ["3번 정답 ④", "ㄱ 맞음: 양분은 생장에 쓰인다", "ㄴ 틀림: 밤에도 한다", "ㄷ 맞음: 양분을 분해한다", "따라서 ㄱ, ㄷ을 고른 ④가 정답이다."]
    assert verdict_notes(moved) == []


@pytest.mark.parametrize("change, message", [
    ({"answer": 3}, "정답은 4번인데 answer는 3번"),
    ({"verdicts": {**BOGI["verdicts"], "ㄴ": "맞음: 낮에 한다"}}, "ㄱ, ㄴ, ㄷ을 고른 선지가 없음"),
    ({"verdicts": {"ㄱ": "맞음: 가", "ㄴ": "틀림: 나"}}, "ㄱ, ㄴ, ㄷ마다"),
    ({"verdicts": {**BOGI["verdicts"], "ㄴ": "틀림"}}, "까닭"),
    ({"verdicts": ["오답: 가", "오답: 나", "오답: 다", "정답: 라", "오답: 마"]}, "ㄱ, ㄴ, ㄷ마다")])
def test_statement_verdicts_must_fit_the_choices(change, message):
    with pytest.raises(FillError, match=message):
        check(BOGI, **change)


def test_wrong_statements_can_be_asked():
    stem = "옳지 않은 것만을 <보기>에서 있는 대로 고른 것은?"
    check(BOGI, stem=stem, answer=2)
    with pytest.raises(FillError):
        check(BOGI, stem=stem, answer=1)


def test_people_sets_can_use_statement_verdicts():
    item = {**BOGI, "bogi": None, "choices": ["갑", "을", "갑, 병", "을, 병", "갑, 을, 병"], "answer": 3,
            "verdicts": {"갑": "맞음: 가", "을": "틀림: 나", "병": "맞음: 다"}}
    assert check(item)


def test_moving_choices_keeps_statement_verdicts():
    moved, notes = arrange_choices(check(BOGI, choices=["ㄴ, ㄷ", "ㄱ, ㄷ", "ㄱ", "ㄴ", "ㄱ, ㄴ"], answer=2))
    assert moved[0][1]["answer"] == 4 and moved[0][1]["verdicts"] == BOGI["verdicts"] and notes


# ---------------------------------------------------------------- 변인

def test_variable_item_needs_its_plan():
    assert check(VARIABLE)
    with pytest.raises(FillError, match="variables"):
        check(VARIABLE, variables=None)
    for bad in ("빛", {"change": "빛"}, {**KEEP, "keep": []}, {**KEEP, "more": "가"}):
        with pytest.raises(FillError, match="variables"):
            check(VARIABLE, variables=bad)


def test_answer_must_agree_with_the_plan():
    """"같게 해야 하는 조건"의 정답이 알아보려는 "빛의 세기"였다 (10차 1번째 2번)."""
    with pytest.raises(FillError, match="바꾸는 것"):
        check(VARIABLE, answer=2)
    with pytest.raises(FillError, match="같게 하는 것에 없음"):
        check(VARIABLE, answer=4)
    with pytest.raises(FillError, match="3번도"):
        check(VARIABLE, choices=["물의 양", "빛의 세기", "온도", "관찰한 사람", "기록한 종이"])
    check(VARIABLE, choices=["빛의 세기를 제외한 온도와 물의 양", "빛의 세기", "기포의 수", "사람", "종이"])


def test_changed_condition_is_the_answer_when_asked():
    stem = "다르게 해야 하는 조건은?"
    check(VARIABLE, stem=stem, answer=2)
    with pytest.raises(FillError, match="바꾸는 것"):
        check(VARIABLE, stem=stem, answer=1)


def test_other_stems_are_left_alone():
    check(VARIABLE, stem="빛의 세기만 다르게 한 실험의 결과로 옳은 것은?", variables=None, answer=3)
    check(VARIABLE, stem="온도를 같게 하는 까닭은?", answer=4)
    check(VARIABLE, stem="같게 해야 하는 조건이 아닌 것은?", answer=2)


def test_plan_is_written_in_the_explanation():
    verdicts = ["정답: 결과에 영향을 준다", *[f"오답: 까닭 {n}" for n in range(4)]]
    texts = [block["text"] for block in _explained(1, check(VARIABLE, verdicts=verdicts)[0][1], 3)]
    assert texts[1] == "바꾸는 것: 빛의 세기 / 같게 하는 것: 온도, 물의 양 / 재는 것: 기포 수"


# ---------------------------------------------------------------- 정답 쏠림

def sentence(number, choices, answer):
    return f"문항 {number}", {"type": "combo_table", "stem": "옳은 것은?", "points": 2, "layout": "5x1", "choices": choices, "order_by": "길이", "answer": answer}


STEPS = ["가", "가나", "가나다", "가나다라", "가나다라마"]


def test_short_exam_is_not_told_to_rewrite_choices():
    """쏠림을 고치라는 알림에 색 변화를 묻는 문항의 선지에서 색을 지웠다 (10차 3번째 2번)."""
    notes = " ".join(choice_order_notes([sentence(n, STEPS, 3) for n in (1, 2, 3)]))
    assert "③3" in notes and "선지 글은 고치지 말고" in notes and "새로 써서" not in notes and "길이를 비슷하게" not in notes


def test_longer_exam_is_told_once_and_content_comes_first():
    notes = " ".join(choice_order_notes([sentence(n, STEPS, answer) for n, answer in enumerate((3, 3, 3, 1, 5, 5), 1)]))
    assert "한 번만" in notes and "답변에 밝히" in notes and "묻는 것" in notes


def test_swaps_that_spread_answers_are_only_suggested():
    """정답 쏠림을 풀 맞바꿈은 순서 기준이 같은 선지(폭이 같은 선지)끼리만 권하고, 바꾸는 것은 AI가 order에 적을 때다 (2026-12-17, 바147)."""
    same = ["잎은 초록색이다.", "꽃은 노란색이다.", "흙은 축축해진다.", "씨는 동그래진다.", "물은 투명해진다."]
    named = [sentence(1, same, 1), sentence(2, same, 1), sentence(3, STEPS, 1)]
    moved, notes = arrange_choices(named)
    assert [one["choices"] for _, one in moved][:2] == [sorted(same)] * 2          # 폭이 같으면 글 순서 (넣는 순서와 상관없이 같다)
    [note] = [one for one in notes if "폭이 같은 선지" in one]
    assert "order를 적어" in note and "문항 3" not in note
    orders = dict(re.findall(r'(문항 \d) "order": "([①-⑤]+)"', note))
    followed, _ = arrange_choices([(where, {**one, "order": orders[where]} if where in orders else one) for where, one in named])
    assert len({one["answer"] for _, one in followed}) == 3
    for (_, old), (_, new) in zip(named, followed):
        assert old["choices"][old["answer"] - 1] == new["choices"][new["answer"] - 1]
    assert arrange_choices(followed)[0] == followed


def test_only_the_answer_in_a_different_shape_is_noted():
    """"엽록체 / 핵과 액포 / 세포벽과 세포막…"처럼 정답만 하나짜리 (10차 3번째 1번)."""
    choices = ["엽록체", "핵과 액포", "세포벽과 세포막", "핵과 미토콘드리아", "미토콘드리아와 리보솜"]
    assert "정답만" in shape_notes([sentence(1, choices, 1)])[0]
    assert not shape_notes([sentence(1, choices, 2), sentence(2, STEPS, 1)])


# ---------------------------------------------------------------- 두 가지로 읽히는 부정, 답안 칸 (11차, 2026-12-16)

@pytest.mark.parametrize("text", ["세포벽은 식물 세포에서만 관찰되지 않는다.", "두 잎은 모두 색이 변하지 않는다.", "기체는 항상 흡수되는 것이 아니다."])
def test_negation_with_two_readings_is_noted(text):
    note, = reading_notes([sentence(1, [text, *STEPS[1:]], 2)])
    assert "두 가지로" in note and text in note


@pytest.mark.parametrize("text", ["세포벽은 식물 세포에서만 관찰된다.", "양은 같지만 색은 변하지 않는다.", "낮에만 광합성을 하고 밤에는 하지 않는다.", "엽록체는 관찰되지 않는다."])
def test_clear_sentences_are_left_alone(text):
    assert not TWO_WAYS.search(text)


def test_answer_heading_in_a_written_box_is_noted():
    item = {"type": "written", "stem": "서술하시오.", "points": 5, "box": ["[서술형 답안]", "어떻게 저장되는지 설명하시오."]}
    assert "자료를 넣는 곳" in reading_notes([("문항 1", item)])[0]
    assert not reading_notes([("문항 1", {**item, "box": ["<자료>", "잎을 가렸다."]})])


# ---------------------------------------------------------------- 핵심 보기 (key)

# 정답 ㄱ, ㄷ: ㄴ과 ㄷ만 풀어도 ㄱ, ㄷ만 남지만(ㄱ은 건너뛸 수 있다), ㄱ과 ㄴ만 풀면 ㄱ과 ㄱ, ㄷ이 남는다(ㄷ은 풀어야 한다)
def key_notes_of(**change):
    return [note for note in verdict_notes(check(BOGI, **change)) if "핵심 보기" in note]


def test_a_key_statement_that_can_be_skipped_is_asked():
    [note] = key_notes_of(key=["ㄱ"])
    assert "ㄱ을 판단하지 않아도" in note and '"ㄷ"' in note          # 이 선지가 있으면 ㄱ을 판단해야 한다
    assert re.fullmatch("[0-9A-F]{4}", note.code) and note.kinds
    plain, waiting = settle([note], {note.code: f"{note.kinds[0]}: 교사가 선지까지 정해 준 문항이라 바꾸지 않음"})
    assert plain and not waiting and settle([note], None)[1]


def test_a_key_statement_that_must_be_judged_is_quiet():
    assert key_notes_of(key=["ㄷ"]) == []
    assert key_notes_of(key=["ㄱ"], choices=["ㄱ", "ㄷ", "ㄱ, ㄴ", "ㄱ, ㄷ", "ㄴ, ㄷ"]) == []


def test_an_item_gets_one_note_with_every_key_that_can_be_skipped():
    [note] = key_notes_of(key=["ㄱ", "ㄷ"])
    assert "ㄱ을 판단하지" in note and "ㄷ을 판단하지" not in note
    [note] = key_notes_of(key=["ㄱ", "ㄴ"])
    assert '"ㄷ"' in note and '"ㄱ, ㄴ, ㄷ"' in note


def test_a_key_that_is_the_only_right_statement_needs_another_fix():
    """핵심 보기만 옳으면 그것을 뺀 선지("없음")를 만들 수 없으니, 선지가 아니라 보기를 고치게 한다."""
    [note] = key_notes_of(key=["ㄴ"], answer=2, verdicts={"ㄱ": "틀림: 가", "ㄴ": "맞음: 나", "ㄷ": "틀림: 다"})
    assert "다른 보기" in note and '""' not in note


def test_key_works_for_what_is_not_right():
    stem = "옳지 않은 것만을 <보기>에서 있는 대로 고른 것은?"
    assert key_notes_of(key=["ㄷ"], stem=stem, answer=2) == []
    assert len(key_notes_of(key=["ㄴ"], stem=stem, answer=2)) == 1


def test_when_every_choice_picks_two_the_stem_must_change_too():
    """고르는 개수가 모두 같은 문항은 선지만 바꾸면 "있는 대로"가 없다는 알림에 다시 걸린다."""
    pairs = {"stem": "옳은 것 두 가지를 <보기>에서 고른 것은?", "bogi": [*BOGI["bogi"], "호흡은 밤에도 한다."], "answer": 2, "verdicts": None,
             "choices": ["ㄱ, ㄴ", "ㄱ, ㄷ", "ㄱ, ㄹ", "ㄴ, ㄷ", "ㄷ, ㄹ"]}
    assert "있는 대로" in key_notes_of(key=["ㄱ"], **pairs)[0]
    assert "있는 대로" not in key_notes_of(key=["ㄱ"])[0]


def test_changing_the_item_changes_the_code_of_a_key_note():
    codes = {key_notes_of(key=["ㄱ"], bogi=[*BOGI["bogi"][:2], text])[0].code for text in ("호흡은 에너지를 얻는다.", "호흡은 물을 만든다.")}
    assert len(codes) == 2


@pytest.mark.parametrize("change, message", [
    ({"key": ["ㄹ"]}, "ㄹ"), ({"key": ["ㄱ "]}, '"ㄱ "'), ({"key": "ㄱ"}, "목록"), ({"key": []}, "목록"), ({"key": [1]}, "목록"), ({"key": ["ㄱ", "ㄱ"]}, "한 번"),
    ({"key": ["ㄱ"], "bogi": None}, "조합 문항"),
    ({"key": ["ㄱ"], "choices": ["ㄱ", "ㄴ", "ㄷ"], "answer": 1, "verdicts": None}, "조합 문항"),
    ({"key": ["ㄱ"], "choices": ["가", "나", "다", "라", "마"], "verdicts": None, "order_by": "길이"}, "조합 문항")])
def test_a_key_that_does_not_fit_is_refused(change, message):
    with pytest.raises(FillError, match=message):
        check(BOGI, **change)


def test_a_table_of_choices_cannot_take_a_key():
    with pytest.raises(FillError, match="key"):
        _validate({"items": [{"type": "grid_table", "stem": "문제", "head": ["ⓐ", "ⓑ"], "rows": [["가", "나"], ["가", "다"]], "answer": 1, "key": ["ㄱ"]}]})


def test_an_item_without_a_key_is_as_before():
    assert key_notes_of() == [] and verdict_notes(check(BOGI)) == []

"""r72 문항 1에서 나온 <보기> 기호 겹침과 "있는 대로"가 빠진 문두."""
import pytest

from fill_exam_checks import all_that_apply_notes, bogi_lines

SETS = ["ㄱ", "ㄷ", "ㄱ, ㄴ", "ㄴ, ㄷ", "ㄱ, ㄴ, ㄷ"]


@pytest.mark.parametrize("written", ["물이 끓는다.", "ㄱ 물이 끓는다.", "ㄱ. 물이 끓는다.", "ㄱ) 물이 끓는다.", "ㄱ: 물이 끓는다.", " ㄱ  물이 끓는다."])
def test_the_mark_is_printed_once(written):
    assert bogi_lines([written, "ㄴ 얼음이 녹는다."])[0].strip() == "ㄱ. 물이 끓는다."


@pytest.mark.parametrize("written", ["ㄱ 자 모양의 관이 있다.", "ㄱ자 모양의 관이 있다.", "ㄱ과 ㄴ은 닮은꼴이다.", "ㄴ 자 모양의 관이 있다."])
def test_a_consonant_that_is_part_of_the_sentence_stays(written):
    assert bogi_lines([written, "ㄴ 얼음이 녹는다."])[0] == f"ㄱ. {written}"


@pytest.mark.parametrize("stem", ["옳은 것만을 <보기>에서 고른 것은?", "옳게 말한 학생만을 고른 것은?"])
def test_sets_of_different_sizes_need_all_that_apply(stem):
    assert len(all_that_apply_notes([("1번", {"stem": stem, "choices": SETS})])) == 1


@pytest.mark.parametrize("choices", [["갑", "을", "갑, 을", "을, 병", "갑, 을, 병"], ["(가)", "(나)", "(가), (다)", "(나), (다)"], ["㉠", "㉡", "㉠, ㉢"]])
def test_other_labels_are_sets_too(choices):
    assert all_that_apply_notes([("1번", {"stem": "옳은 것을 고른 것은?", "choices": choices})])


@pytest.mark.parametrize("stem, choices", [
    ("옳은 것만을 <보기>에서 있는 대로 고른 것은?", SETS),
    ("옳은 것을 <보기>에서 모두 고른 것은?", SETS),
    ("옳은 것만을 <보기>에서 고른 것은?", ["ㄱ, ㄴ", "ㄱ, ㄷ", "ㄴ, ㄷ", "ㄴ, ㄹ", "ㄷ, ㄹ"]),
    ("원소가 놓이는 칸은?", ["㉠", "㉡", "㉢"]),
    ("옳은 것은?", ["물", "물, 소금", "모래"]),
])
def test_clear_stems_are_not_told(stem, choices):
    assert not all_that_apply_notes([("1번", {"stem": stem, "choices": choices})])


def test_a_consonant_that_begins_only_one_statement_stays():
    statements = ["된소리로 바뀐다.", "ㄴ 첨가가 일어난다.", "ㄷ 불규칙 활용을 한다."]
    assert bogi_lines(statements) == ["ㄱ. 된소리로 바뀐다.", "ㄴ. ㄴ 첨가가 일어난다.", "ㄷ. ㄷ 불규칙 활용을 한다."]


def test_a_stem_that_does_not_ask_to_pick_can_be_judged():
    sets = ["(가)", "(나)", "(다)", "(가), (나)"]
    assert "일부만 든 선지는 틀림" in all_that_apply_notes([("1번", {"stem": "가장 빠른 구간은?", "choices": sets})])[0].kinds
    assert all_that_apply_notes([("1번", {"stem": "옳은 것만을 고른 것은?", "choices": sets})])[0].kinds == ("교사가 준 문두",)
    assert all_that_apply_notes([("1번", {"stem": "옳게 말한 학생만을 고른 것은?", "choices": ["A", "B", "A, C"]})])
    assert not all_that_apply_notes([("1번", {"stem": "옳은 것을 빠짐없이 고른 것은?", "choices": sets})])

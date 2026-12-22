"""r74 문항 1에서 나온, 채점표의 칸끼리 또는 칸과 인정 범위가 어긋난 꼴. 소재는 시험 문제와 다르다."""
import pytest

from fill_exam_checks import letter_case_notes
from fill_exam_parse import WRITTEN
from fill_exam_scoring import scoring_notes

STEM = "관찰 결과를 근거로 들어 잎 ㉠이 겹잎인지 홑잎인지 구분하고 그 까닭을 쓰시오."


def notes(*levels, accepted="", stem=STEM):
    key = [{"type": "heading", "text": "서답형 1 채점 기준"}, {"type": "table", "rows": [["잎", points, text] for points, text in levels]}, {"type": "paragraph", "text": accepted}]
    return scoring_notes([("1번", {"type": WRITTEN, "stem": stem})], key)


def test_a_wrong_answer_that_scores_above_a_right_one_is_told():
    note, = notes(("5점", "작은 잎이 여러 장인 결과를 근거로 겹잎으로 구분함"), ("3점", "근거는 썼으나 구분이 틀리거나 없음"), ("0점", "근거 없이 구분만 쓰거나 쓰지 않음"))
    assert "0점입니다" in note
    assert not notes(("5점", "결과를 근거로 겹잎으로 구분함"), ("2점", "겹잎으로 구분했으나 까닭이 없음"), ("0점", "구분이 틀리거나 쓰지 않음"))


def test_levels_of_another_element_are_not_mixed():
    assert not notes(("3점", "근거를 씀"), ("1점", "근거는 썼으나 구분이 틀림"), ("0점", "쓰지 않음"), ("4점", "까닭을 씀"), ("0점", "까닭 없이 구분만 씀"))


@pytest.mark.parametrize("part, told", [
    ("성질이 비슷하다고만 쓰고, 같은 무리라는 것을 들지 않음", 1),
    ("성질이 비슷하다고만 쓰거나, 같은 무리라고만 씀", 0),
    ("같은 무리라고만 쓰고 성질이 비슷함을 쓰지 않음", 0),
])
def test_the_side_without_a_level_is_told(part, told):
    assert len(notes(("6점", "두 동물이 같은 무리이므로 성질이 비슷하다고 씀"), ("3점", part), ("0점", "쓰지 않음"), stem="두 동물의 무리와 관련지어 까닭을 쓰시오.")) == told


def test_a_definition_accepted_without_the_evidence_is_told():
    levels = (("5점", "결과를 근거로 겹잎으로 구분함"), ("0점", "쓰지 않음"))
    note, = notes(*levels, accepted="인정 범위: '겹잎은 작은 잎이 여러 장 붙은 잎이다'라고 쓴 답도 만점으로 인정한다.")
    assert "근거 없이" in note
    assert not notes(*levels, accepted="인정 범위: '겹잎은 작은 잎이 여러 장 붙은 잎이다'라고 쓴 답도 관찰 결과와 이어 썼으면 만점으로 인정한다.")
    assert not notes(*levels, accepted="인정 범위: '겹잎' 대신 '복엽'이라고 쓴 답도 만점으로 인정한다.")


def test_the_same_answer_with_two_scores_is_told():
    levels = (("6점", "기준을 밝히고 길이로 설명함"), ("2점", "기준을 밝히지 않고 길이만 비교함"), ("0점", "쓰지 않음"))
    note, = notes(*levels, accepted="인정 범위: ㉠의 길이만 들어 설명했으면 만점으로 인정한다.")
    assert "두 점수" in note


@pytest.mark.parametrize("box, told", [(["이름의 첫 글자를 쓰는 방법이다."], 1), (["첫 글자를 대문자로 쓰는 방법이다."], 0), (["이름표이다."], 0)])
def test_choices_that_differ_only_in_case_need_a_case_rule(box, told):
    assert len(letter_case_notes([("1번", {"stem": "옳은 것은?", "box": box, "choices": ["Kg", "kg", "g"]})])) == told


FULL = ("5점", "결과를 근거로 겹잎으로 구분함")


@pytest.mark.parametrize("part, zero", [
    ("결과만 쓰고 구분을 빠뜨렸거나 틀리게 구분함", "까닭 없이 구분만 썼거나 쓰지 않음"),
    ("결과는 썼으나 구분이 없거나 틀림", "구분만 쓴 답"),
    ("근거는 옳으나 판단이 옳지 않음", "판단만 씀"),
])
def test_other_words_for_a_wrong_answer_are_read(part, zero):
    note, = notes(FULL, ("3점", part), ("0점", zero))
    assert "0점으로 두고" in note


def test_judging_what_someone_else_said_is_not_a_wrong_answer():
    assert not notes(FULL, ("3점", "학생의 판단이 틀렸다고 썼으나 까닭이 모자람"), ("0점", "판단만 씀"))


def test_the_front_side_alone_is_not_the_back_side():
    full = ("6점", "같은 무리는 성질이 비슷하므로 (나)가 (가)와 비슷하게 자란다고 씀")
    assert not notes(full, ("3점", "같은 무리의 성질이 비슷하다고만 쓰고 (나)를 고르지 않음"), ("0점", "쓰지 않음"))
    assert notes(("6점", "(나)가 (가)와 같은 무리이므로 성질이 비슷하다고 씀"), ("3점", "(가)와 비슷하다고만 쓰고 같은 무리임을 들지 않음"), ("0점", "쓰지 않음"))


def test_accepted_answers_that_tell_what_was_seen_are_kept():
    assert not notes(FULL, accepted="인정 범위: '작은 잎이 일곱 장 붙어 있었으므로 겹잎이다'라고 쓴 답도 만점으로 인정한다.")
    assert notes(FULL, stem="표의 값을 근거로 들어 구분하시오.", accepted="인정 범위: '겹잎은 작은 잎이 여러 장 붙은 잎이다'라고 쓴 답도 정답으로 인정한다.")


def test_the_same_words_in_the_full_level_are_not_two_scores():
    assert not notes(("6점", "길이만 들어 구분함"), ("0점", "쓰지 않음"), accepted="인정 범위: 길이만 들어 구분해도 만점으로 인정한다.")
    assert not notes(FULL, ("2점", "특징을 하나만 쓰고 까닭이 없음"), accepted="인정 범위: 예는 하나만 들어도 만점으로 인정한다.")


def test_a_named_element_is_not_a_level():
    rows = [["잎 (5점)", "겹잎 구분하기 (5점)", "5점", FULL[1]], ["3점", "근거는 썼으나 구분이 틀림"], ["0점", "근거 없이 구분만 씀"]]
    key = [{"type": "heading", "text": "서답형 1 채점 기준"}, {"type": "table", "rows": rows}]
    assert len(scoring_notes([("1번", {"type": WRITTEN, "stem": STEM})], key)) == 1


@pytest.mark.parametrize("item", [
    {"stem": "어법에 맞게 고쳐 쓰는 방법으로 알맞은 것은?", "choices": ["monday", "Monday"]},
    {"stem": "유전자형을 나타내는 방법으로 옳은 것은?", "choices": ["AA", "Aa", "aa"]},
    {"stem": "표에서 찾은 규칙에 따른 기호는?", "table": [["이름", "기호", "규칙"], ["Calcium", "Ca", "?"]], "choices": ["Kg", "KG"]},
])
def test_case_choices_outside_a_naming_rule_are_not_told(item):
    assert not letter_case_notes([("1번", item)])

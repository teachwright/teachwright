"""r73 문항 1에서 나온 채점 기준(문두에 없는 것으로 깎음)과, 입자 이름과 전하를 함께 적은 단서."""
import pytest

from fill_exam_clues import charge_name_notes
from fill_exam_judge import settle
from fill_exam_parse import WRITTEN
from fill_exam_rubric import rubric_notes

STEM = "추를 매단 용수철이 늘어난 까닭을 추의 개수를 이용하여 설명하시오."
CUT = "추의 개수가 늘었다는 것만 쓰고 무게의 크기와 관련짓지 않음"


def key(*levels, number=1):
    rows = [["힘과 변형", "까닭", points, text] for points, text in levels]
    return [{"type": "heading", "text": f"서답형 {number} 채점 기준"}, {"type": "table", "rows": rows}]


def notes(stem, *levels, box=None):
    return rubric_notes([("1번", {"type": WRITTEN, "stem": stem, "box": box or []})], key(*levels))


def test_a_cut_for_what_the_stem_does_not_ask_is_told():
    note, = notes(STEM, ("5점", "무게가 커졌다고 이어 설명함"), ("3점", CUT))
    assert "무게의 크기" in note and note.kinds == ("문두에 있음",)


def test_levels_written_in_one_cell_are_read():
    assert notes(STEM, ("5점", f"5점: 무게가 커졌다고 이어 설명함 / 3점: {CUT} / 0점: 쓰지 않음"))


@pytest.mark.parametrize("stem, box", [
    ("추를 매단 용수철이 늘어난 까닭을 무게의 크기를 들어 설명하시오.", None),
    (STEM, ["추 3개를 매달았다.", "<조건>", "○ 무게의 크기를 비교할 것"]),
    ("다음을 읽고 <물음>에 답하시오.", ["추 3개를 매달았다.", "<물음>", "(1) 늘어난 까닭을 무게의 크기를 들어 쓰시오."]),
])
def test_what_the_stem_or_the_conditions_ask_is_not_told(stem, box):
    assert not notes(stem, ("3점", CUT), box=box)


def test_zero_points_and_plain_levels_are_not_told():
    assert not notes(STEM, ("0점", "까닭만 쓰고 무게의 크기와 잇지 않음"), ("5점", "무게의 크기를 이어 설명함"))
    assert not rubric_notes([("1번", {"stem": "옳은 것은?", "choices": ["가", "나"]})], None)


def test_the_answer_must_quote_the_stem():
    note, = notes(STEM, ("3점", CUT))
    plain, still_open = settle([note], {note.code: '문두에 있음: 문두가 "늘어난 까닭을 추의 개수를 이용하여"라고 물음'})
    assert plain and not still_open
    for told in ("문두에 있음: 까닭을 물으면 무게까지 쓰는 것이 당연함", '문두에 있음: 문두가 "무게의 크기를 들어"라고 물음'):
        assert "문두" in settle([note], {note.code: told})[1][0]


ASKS = {"type": WRITTEN, "stem": "변화가 끝난 뒤 입자가 띠는 전하의 종류와 그 까닭을 쓰시오.", "box": ["전자 12개 → 전자 10개"]}


@pytest.mark.parametrize("text", ["㉡은 전자로, (−)전하를 띠는 입자이다.", "양성자는 (+)전하를 띤다.", "(−)전하를 띠는 전자가 있다.", "양성자는 양전하를 띤다."])
def test_a_particle_named_with_its_charge_is_told(text):
    note, = charge_name_notes([("1번", {"stem": "옳은 것은?", "choices": [text, "㉠은 입자이다."]}), ("2번", ASKS)])
    assert note.startswith("2번") and "1번" in note


def test_what_the_written_item_already_shows_or_a_label_is_not_told():
    shown = {**ASKS, "box": ["전자는 (−)전하를 띤다."]}
    told = {"stem": "옳은 것은?", "choices": ["양성자는 (+)전하를 띤다.", "㉠은 입자이다."]}
    assert not charge_name_notes([("1번", told), ("2번", shown)])
    assert not charge_name_notes([("1번", {"stem": "옳은 것은?", "choices": ["㉡은 (−)전하를 띤다."]}), ("2번", ASKS)])
    assert not charge_name_notes([("1번", told), ("2번", {"type": WRITTEN, "stem": "원소의 종류를 정하는 것을 쓰시오."})])


@pytest.mark.parametrize("stem, cut", [
    ("추를 몇 개 더 매달았는지 쓰고 그 까닭을 설명하시오.", "추를 더 매달았다고만 쓰고 개수가 없거나 틀림"),
    ("학생의 말이 옳은지 판단하고 그 까닭을 쓰시오.", "길이가 다르다고 썼으나 결론을 쓰지 않았거나 틀림"),
    ("까닭을 두 가지 쓰시오.", "한 가지만 쓰고 나머지 이유를 쓰지 않음"),
])
def test_the_same_request_in_other_words_is_not_told(stem, cut):
    assert not notes(stem, ("3점", cut))


def test_rows_say_which_item_they_grade():
    named = [("1번", {"type": WRITTEN, "stem": "자란 길이를 쓰시오."}), ("2번", {"type": WRITTEN, "stem": STEM})]
    rows = [["서답형 1", "길이", "5점", "없음"], ["서답형 2", "까닭", "5점", "무게가 커졌다고 씀"], ["", "", "3점", CUT]]
    for title in ("서답형 1~2 채점 기준", "서술형 채점 기준"):
        note, = rubric_notes(named, [{"type": "heading", "text": title}, {"type": "table", "rows": rows}])
        assert note.startswith("서답형 2")
    later = [{"type": "heading", "text": "서답형 2"}, {"type": "heading", "text": "유사 답안 처리 기준"}, {"type": "table", "rows": [["1", "3점", CUT]]}]
    assert not rubric_notes(named, later)


def test_points_written_last_and_levels_side_by_side_are_read():
    assert not notes(STEM, ("5점", f"이어 설명함 5점 / {CUT} 0점"))
    side = [{"type": "heading", "text": "서답형 1"}, {"type": "table", "rows": [["까닭", "5점: 이어 설명함", f"3점: {CUT}", "0점: 쓰지 않음"]]}]
    assert rubric_notes([("1번", {"type": WRITTEN, "stem": STEM})], side)


def test_a_quote_with_quotes_inside_is_read_and_an_empty_request_is_not():
    note, = notes("밑줄 친 '이 힘'의 크기를 견주고 물음에 답하시오.", ("3점", CUT))
    assert not settle([note], {note.code: "문두에 있음: 문두가 “밑줄 친 ‘이 힘’의 크기”를 물음"})[1]
    assert settle([note], {note.code: '문두에 있음: 문두가 "물음에 답하시오"라고 물음'})[1]

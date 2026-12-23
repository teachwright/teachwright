"""낱말만 바꾸고 조사를 그대로 둔 말 (r87 문항 1의 보기 "입자은"). 소재는 시험 문제와 다르다."""
import pytest

from fill_exam_judge import Question
from fill_exam_particle import particle_notes


def _notes(*texts):
    return particle_notes({"items": [{"stem": text} for text in texts]})


@pytest.mark.parametrize("wrong, right", [
    ("막대은 길다.", "막대를 잰다."),
    ("막대과 추를 단다.", "막대와 추를 단다."),
    ("막대을 단다.", "막대를 단다."),
    ("막대이 기운다.", "막대를 단다."),
    ("막대은 길다.", "막대의 길이를 잰다."),
    ("막대은 길다.", "막대가 기운다."),
    ("막대으로 누른다.", "막대는 길다."),
    ("막대과의 거리", "막대는 길다."),
    ("받침는 넓다.", "받침의 넓이를 잰다."),
    ("받침를 옮긴다.", "받침과 추를 옮긴다."),
    ("받침와 추를 옮긴다.", "받침과 추를 옮긴다."),
])
def test_a_particle_that_does_not_fit(wrong, right):
    notes = _notes(wrong, right)
    assert len(notes) == 1 and isinstance(notes[0], Question) and wrong[:3] in notes[0]          # "막대과의"는 "막대과"로 알린다


@pytest.mark.parametrize("text", [
    "막대는 길다. 막대를 잰다. 막대와 추를 단다. 막대가 기운다.",
    "이것은 막대이다. 막대를 잰다. 긴 막대이고 가볍다.",
    "이어받는 사람이 이어받은 일을 이어받을 때",
    "관련지은 것과 관련지어 쓴 것",
    "실험 결과를 쓰고 효과와 견준다. 결과는 같다. 효과가 크다.",
    "음악의 뜻과 음악가의 삶. 연못의 물과 연못가의 꽃",
    "사회과 교사와 국어과 교사가 사회를 읽고 국어를 쓴다. 국어의 뜻",
    "가을을 그린다. 마을과 노을을 그린다. 아이와 아이가 논다.",
])
def test_words_that_are_right(text):
    assert _notes(text) == []


def test_the_answer_sheet_is_read_and_records_are_not():
    spec = {"items": [{"stem": "막대를 잰다."}], "key": [{"text": "막대은 길다."}], "trials": {"1": "막대과 추"}}
    assert len(particle_notes(spec)) == 1


def test_one_note_for_one_word():
    assert len(_notes("막대은 길다. 막대은 무겁다.", "막대를 잰다.")) == 1

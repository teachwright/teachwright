"""서답형 본보기 답을 매겨 본 기록(trials). r75 문항 1의 채점표에서 나온 꼴이다. 소재는 시험 문제와 다르다."""
import pytest

from fill_exam_parse import WRITTEN
from fill_exam_trial import open_trials

STEM = "용수철 ㉠과 ㉡ 가운데 더 잘 늘어나는 것을 고르고, 그 까닭을 늘어난 길이를 견주어 설명하시오."
LEVELS = (("4점", "㉠을 고르고 같은 추에 더 많이 늘어났음을 견주어 설명함"),
          ("2점", "늘어난 길이는 견주었으나 고른 것을 쓰지 않거나, 까닭으로 굵기만 듦"),
          ("0점", "까닭 없이 ㉠만 쓰거나, ㉡을 고르거나, 쓰지 않음"))
GOOD = {"시킨 것만": ["㉠이다. ㉠은 6 cm, ㉡은 3 cm 늘어났기 때문이다.", 4, "더 많이 늘어났음을 견주어", "늘어난 길이를 견주어"],
        "답만": ["㉠이다.", 0, "까닭 없이 ㉠만 쓰거나"],
        "까닭만": ["6 cm가 3 cm보다 길기 때문이다.", 2, "고른 것을 쓰지 않거나"],
        "자료만": ["㉡이다. 추를 매달았다.", 0, "㉡을 고르거나"],
        "다른 까닭": ["㉠이다. 더 가늘기 때문이다.", 2, "까닭으로 굵기만 듦"]}


def faults(record, levels=LEVELS, accepted="", stem=STEM):
    key = [{"type": "heading", "text": "서답형 1 채점 기준"}, {"type": "table", "rows": [["용수철", points, text] for points, text in levels]},
           {"type": "paragraph", "text": "예시 답안: ㉠이다. 굵기가 다르다고 본 답이다."}, {"type": "paragraph", "text": accepted}]
    trials = None if record is None else {"1": record if isinstance(record, list) else [record]}
    return open_trials([("1번", {"type": WRITTEN, "stem": stem})], trials, key)


def changed(**rows):
    return {**GOOD, **{kind.replace("_", " "): row for kind, row in rows.items()}}


def test_a_full_record_passes():
    assert faults(GOOD) == []


def test_a_missing_record_is_asked_with_the_shape():
    line, = faults(None)
    assert '"trials"' in line and "시킨 것만" in line


def test_a_rubric_without_partial_points_needs_no_record():
    assert faults(None, levels=(("4점", "㉠을 고름"), ("0점", "쓰지 않음"))) == []
    assert open_trials([("1번", {"type": WRITTEN, "stem": STEM})], None, None) == []


@pytest.mark.parametrize("rows, told", [
    ({"시킨_것만": ["㉠이다. 6 cm와 3 cm이다.", 2, "까닭으로 굵기만 듦", "늘어난 길이를 견주어"]}, "시킨 것을 다 쓴 답인데"),
    ({"시킨_것만": ["㉠이다. 6 cm와 3 cm이다.", 4, "더 많이 늘어났음을 견주어"]}, "넷째 자리"),
    ({"시킨_것만": ["㉠이다. 6 cm와 3 cm이다.", 4, "더 많이 늘어났음을 견주어", "탄성력의 크기를 들어"]}, "문두에 없거나"),
    ({"시킨_것만": ["㉠이다. 6 cm와 3 cm이다.", 4, "더 많이 늘어났음을 견주어", "설명하시오."]}, "문두에 없거나"),
    ({"까닭만": ["6 cm가 3 cm보다 길다.", 2, "고른 용수철이 빠짐"]}, "들어갈 칸이 없으면"),
    ({"까닭만": ["6 cm가 3 cm보다 길다.", 2, "까닭 없이 ㉠만 쓰거나"]}, "0점 칸의 말"),
    ({"까닭만": ["6 cm가 3 cm보다 길다.", 3, "고른 것을 쓰지 않거나"]}, "3점 칸이"),
    ({"자료만": ["추를 매달았다.", 2, "늘어난 길이는 견주었으나"]}, "견주기만 해도 2점"),
    ({"자료만": ["추를 매달았다.", 4, "더 많이 늘어났음을 견주어"]}, "견주기만 해도 4점"),
    ({"자료만": [GOOD["시킨 것만"][0], 0, "㉡을 고르거나"]}, "같은 글"),
    ({"다른_까닭": "없음"}, "다른 까닭"),
    ({"다른_까닭": "없음: 몰라"}, "다른 까닭"),
    ({"시킨_것만": "없음: 그런 답은 있을 수 없는 요소임"}, "시킨 것만"),
])
def test_a_wrong_record_is_told(rows, told):
    assert any(told in line for line in faults(changed(**rows)))


def test_a_bare_answer_among_two_gets_nothing():
    levels = (LEVELS[0], ("2점", "㉠만 쓰거나, 고른 것을 쓰지 않거나, 까닭으로 굵기만 듦"), ("0점", "㉡을 고르거나 쓰지 않음"))
    row = ["㉠이다.", 2, "㉠만 쓰거나"]
    assert any("고를 수 있는 답" in line for line in faults(changed(답만=row), levels))
    assert any("둘 중" in line for line in faults(changed(답만=[*row, ["㉠", "㉡"]]), levels))
    assert faults(changed(답만=[*row, ["㉠", "㉡", "같음"]]), levels) == []


def test_the_accepted_range_can_hold_the_cell_but_the_sample_answer_cannot():
    row = ["㉠이다. 더 가늘다.", 2, "굵기가 다르다고 본 답"]
    assert faults(changed(다른_까닭=row))
    assert faults(changed(다른_까닭=row), accepted="채점 시 유의점: 굵기가 다르다고 본 답은 2점으로 한다.") == []


def test_every_element_with_partial_points_is_needed():
    levels = (*LEVELS, ("3점", "단위를 씀"), ("0점", "쓰지 않음"))
    assert "채점 요소가 2개" in faults(GOOD, levels)[0]
    assert faults([GOOD, {}], levels) == []


@pytest.mark.parametrize("record", ["글", [["답", 4]], [{"모르는 칸": "글"}], [None]])
def test_a_broken_record_is_told_without_an_error(record):
    assert faults(record if isinstance(record, list) else [record])


NOT_ASKED = "없음: 이 요소는 까닭을 묻지 않아 그런 답이 없음"
SUM_STEM = "두 수의 합이 10이고 차가 4일 때 큰 수를 구하고 풀이 과정을 쓰시오."
SUM_LEVELS = (("5점", "식을 세우고 답을 바르게 구함"), ("3점", "식은 맞으나 계산이 틀림"), ("1점", "답만 씀"), ("0점", "오답"))
SUM = {"시킨 것만": ["x+y=10, x-y=4이므로 7이다.", 5, "식을 세우고", "풀이 과정을"], "답만": ["7", 1, "답만 씀", "스스로 구함"],
       "까닭만": ["x+y=10, x-y=4이므로 6이다.", 3, "계산이 틀림"], "자료만": ["10과 4", 0, "오답"], "다른 까닭": NOT_ASKED}


def test_a_worked_problem_with_short_cells_can_be_recorded():
    assert faults(SUM, SUM_LEVELS, stem=SUM_STEM) == []
    half = (("2.5점", SUM_LEVELS[0][1]), ("1.5점", SUM_LEVELS[1][1]), ("0.5점", "답만 씀"), ("0점", "오답"))
    scores = {"시킨 것만": 2.5, "답만": 0.5, "까닭만": 1.5, "자료만": 0}
    assert faults({kind: [row[0], scores[kind], *row[2:]] if kind in scores else row for kind, row in SUM.items()}, half, stem=SUM_STEM) == []


def test_a_choice_cannot_be_called_self_made_or_padded():
    levels = (LEVELS[0], ("2점", "㉠만 쓰거나, 고른 것을 쓰지 않거나, 까닭으로 굵기만 듦"), ("0점", "㉡을 고르거나 쓰지 않음"))
    assert any("목록으로" in line for line in faults(changed(답만=["㉠이다.", 2, "㉠만 쓰거나", "스스로 구함"]), levels))
    assert any("둘 중" in line for line in faults(changed(답만=["㉠이다.", 2, "㉠만 쓰거나", ["㉠", "㉡", "모름"]]), levels))


def test_words_around_the_table_must_give_that_score():
    row = ["㉠이다. 더 가늘다.", 2, "요소마다 따로 채점하여"]
    assert faults(changed(다른_까닭=row), accepted="부분 점수는 채점 요소마다 따로 채점하여 더한다.")
    full = [GOOD["시킨 것만"][0], 4, "두 배로 늘어났다", "늘어난 길이를 견주어"]
    assert faults(changed(시킨_것만=full), accepted="인정 범위: '두 배로 늘어났다'도 인정한다.") == []
    assert faults(changed(시킨_것만=full), accepted="'두 배로 늘어났다'는 인정하지 않는다.")


@pytest.mark.parametrize("rows, told", [
    ({"답만": NOT_ASKED}, "칸이 있음"),
    ({"자료만": NOT_ASKED}, "어느 문항에나"),
    ({"다른_까닭": GOOD["까닭만"]}, "같은 글"),
])
def test_an_answer_that_exists_cannot_be_skipped(rows, told):
    assert any(told in line for line in faults(changed(**rows)))


def test_reading_the_data_can_be_the_goal():
    assert faults(changed(자료만="없음: [4수04-02] '꺾은선그래프로 나타내고 해석할 수 있다'")) == []
    assert any("원문" in line for line in faults(changed(자료만="없음: 자료 읽기가 성취기준임")))


def test_elements_are_named_and_rising_levels_are_told():
    levels = (*LEVELS, ("3점", "단위를 씀"), ("0점", "쓰지 않음"))
    assert "단위를 씀" in faults(None, levels)[0] and "단위를 씀" in faults(GOOD, levels)[0]
    assert any("높은 점수부터" in line for line in faults(None, LEVELS[::-1]))


def test_named_grades_in_one_cell_are_read_as_scores():
    text = "능숙(4점): 견주어 설명함 / 보통(2점): 고른 것을 쓰지 않음 / 도움 필요(0점): 쓰지 않음"
    assert "시킨 것만" in faults(None, (("4점", text),))[0]

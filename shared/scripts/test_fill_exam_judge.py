"""판단이 필요한 알림과 judged 칸 (2026-12-17).

옛 시험은 선지 순서 알림으로 판단 칸을 시험했다. 바147부터 선지 순서는 판단을 묻지 않으므로(도구가 기준대로 정렬),
판단 칸이 남아 있는 다른 알림(정답만 낱말 수가 다른 선지)으로 같은 성질을 시험한다.
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from fill_exam_checks import shape_notes
from fill_exam_judge import Question, ask, require_judged, settle
from fill_exam_order import choice_order_notes
from fill_hwpx import FillError

ITEM = {"type": "combo_table", "layout": "5x1", "stem": "광합성이 일어나는 곳은?", "answer": 1, "order_by": "길이",
        "choices": ["엽록체", "핵과 액포", "핵과 세포벽", "액포와 세포막", "세포막과 세포벽"]}
REASON = "눈에 띄지 않음: 두 가지를 묶은 오답은 세포 안 구조를 함께 묻는 꼴이라 정답이 좁혀지지 않음"


def question(item: dict) -> Question:
    return next(note for note in shape_notes([("문항 4", item)]) if isinstance(note, Question))


def test_open_question_stops_the_file():
    with pytest.raises(FillError, match="판단 [0-9A-F]{4}"):
        require_judged([question(ITEM)], None)


def test_judged_question_passes_with_kind_and_reason():
    asked = question(ITEM)
    plain = require_judged([asked], {asked.code: REASON})
    assert len(plain) == 1 and plain[0].startswith(f"판단함 [{asked.code}]")


@pytest.mark.parametrize("told", ["단계 순서: 이온이 있는 것부터 없는 것으로 말함", "그대로 둠", "눈에 띄지 않음: 맞음"])
def test_wrong_kind_or_short_reason_is_refused(told):
    asked = question(ITEM)
    assert settle([asked], {asked.code: told})[1]


def test_changed_choices_make_the_old_judgement_void():
    old = question(ITEM)
    changed = {**ITEM, "choices": [*ITEM["choices"][:4], "핵과 세포막"]}
    plain, waiting = settle([question(changed)], {old.code: REASON})
    assert len(waiting) == 1 and any(old.code in note for note in plain)


def test_choice_order_asks_no_judgement_any_more():
    """바147: 순서는 도구가 기준대로 정렬하고 근거를 정답및채점기준에 적는다. 순서 판단(Question)은 나오지 않는다."""
    prose = {**ITEM, "choices": ["소금물 속에는 이온이 있다.", "설탕물 속에는 이온이 있다.", "설탕물은 색이 있다."]}
    assert not [note for note in choice_order_notes([("문항 4", prose)]) if isinstance(note, Question)]


def test_plain_notes_pass_through():
    assert require_judged(["쪽 수를 확인하세요"], None) == ["쪽 수를 확인하세요"]


def test_code_follows_content_not_position():
    assert ask("문항 1: 가", ("가",), "선지").code == ask("문항 9: 가", ("가",), "선지").code

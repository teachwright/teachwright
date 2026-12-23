"""바149 A·C (r57 11사례×10, 문항 1 r9): 요청 "15문항 … 5지선다 12개, 서술형 3개"에서 도구가 "서답형 ○문항을 묻지 않음"으로 막았다.

A: 받은 note의 유형별 수를 더한 값이 총 문항 수와 같으면, 말하지 않은 유형은 0으로 읽는다. "5지선다"의 5는 수가 아니다.
   수를 읽지 못하는 인용이 하나라도 있으면 지금처럼 묻는다.
C: 수행평가에서 "M개 영역"과 "각 영역 N점"을 둘 다 받으면 총점은 M×N으로 정해진다."""
import shlex

import pytest

from answer_parts import rubric_total, zero_types
from test_make_answer import DECEMBER, answer, run  # noqa: F401  (run은 pytest 도구)

SAID = "중2 과학 '물질의 구성' 단원평가 15문항 만들어 줘. 5지선다 12개, 서술형 3개. 문항정보표도 같이."
R9_NOTES = [("총 문항 수", "15문항"), ("선택형 문항 수", "5지선다 12개"), ("서술형 문항 수", "서술형 3개")]


def test_r9_unsaid_type_is_zero_when_the_counts_add_up():
    assert zero_types(SAID, R9_NOTES) == {"서답형"}


@pytest.mark.parametrize("said, notes", [
    ("중2 과학 15문항. 5지선다 10개, 서술형 3개", [("총 문항 수", "15문항"), ("선택형 문항 수", "5지선다 10개"), ("서술형 문항 수", "서술형 3개")]),          # 합이 다르다
    ("중2 과학 15문항. 5지선다 12개 정도, 서술형 3개", [("총 문항 수", "15문항"), ("선택형 문항 수", "5지선다 12개 정도"), ("서술형 문항 수", "서술형 3개")]),          # 받지 않는 인용
    ("중2 과학 15문항. 5지선다 12개, 서술형 3개", [("선택형 문항 수", "5지선다 12개"), ("서술형 문항 수", "서술형 3개")]),          # 총 문항 수 note가 없다
    ("중2 과학 15문항. 객관식 위주, 서술형 3개", [("총 문항 수", "15문항"), ("서술형 문항 수", "서술형 3개")]),          # 3 ≠ 15
])
def test_no_zero_without_a_readable_sum(said, notes):
    assert zero_types(said, notes) == set()


@pytest.mark.parametrize("said, notes, total", [
    ("중2 국어 발표 채점기준표. 3개 영역, 각 영역 10점", [("평가 영역 수", "3개 영역"), ("영역별 점수", "각 영역 10점")], 30),
    ("중2 국어 발표 채점기준표. 영역은 4개, 영역별 5점", [("평가 영역 수", "영역은 4개"), ("영역별 점수", "영역별 5점")], 20),
    ("중2 국어 발표 채점기준표. 3개 영역", [("평가 영역 수", "3개 영역")], None),
    ("중2 국어 발표 채점기준표. 3개 영역, 각 영역 10점 정도", [("평가 영역 수", "3개 영역"), ("영역별 점수", "각 영역 10점 정도")], None),
])
def test_rubric_total_is_areas_times_points(said, notes, total):
    assert rubric_total(said, notes) == total


def _say(run, skill, said, command):  # noqa: F811
    return run(skill, None, "--said", said, *shlex.split(command), "--year", "ask", today=DECEMBER)


EXAM = "중2 과학 '물질의 구성' 기말고사 15문항 만들어 줘. 5지선다 12개, 서술형 3개."
R9_COMMAND = ' --said-note "총 문항 수: 15문항" --said-note "선택형 문항 수: 5지선다 12개" --said-note "서술형 문항 수: 서술형 3개"'


def test_exam_question_with_the_r9_notes_passes(run):  # noqa: F811
    code, out = _say(run, "assessment-items", EXAM, '--ask "1: 출제 범위" "2: 배점 또는 총점" 3 --use 정기시험' + R9_COMMAND)
    assert code == 0 and "서답형" not in out.split("RESULT")[0], out


def test_the_told_hint_does_not_ask_the_zero_type(run):  # noqa: F811
    code, out = _say(run, "assessment-items", EXAM, '--ask "1: 출제 범위" 2 3 --use 정기시험')
    line = next((line for line in out.splitlines() if "이미 말한 것 같음(막지 않음)" in line), "")
    assert code == 0 and "--said-note" in line and "서답형" not in line.split("로 고치고")[0], out


def test_rubric_total_is_not_asked_when_areas_and_points_are_said(run):  # noqa: F811
    said = "중2 국어 발표 수행평가 채점기준표. 3개 영역, 각 영역 10점"
    command = ('--ask "1: 과제, 성취기준" "2: 수행평가에 참여하지 않은 학생의 점수" 3 --use 채점기준표'
               ' --said-note "평가 영역 수: 3개 영역" --said-note "영역별 점수: 각 영역 10점"')
    code, out = _say(run, "rubric", said, command)
    assert code == 0, out


# ── 바149 B: 형성평가·단원평가는 묻지 않고 초안부터 (같은 요청이 실행마다 "묻기"와 "만들기"로 갈리지 않게) ──
FORM_SAID = "중2 과학 '물질의 구성' 단원평가 15문항 만들어 줘. 5지선다 12개, 서술형 3개."


@pytest.mark.parametrize("use", ["단원평가", "형성평가"])
@pytest.mark.parametrize("asked", ['"2: 배점 또는 총점" 3', "2", "3"])
def test_quiz_questions_without_item_1_are_sent_to_the_draft(run, use, asked):  # noqa: F811
    code, out = _say(run, "assessment-items", FORM_SAID, f"--ask {asked} --use {use}")
    assert code == 1 and "초안을 먼저 만들고" in out, out


def test_r9_first_command_is_sent_to_the_draft(run):  # noqa: F811
    code, out = _say(run, "assessment-items", SAID, '--ask "2: 배점" "3" --use 단원평가')
    assert code == 1 and "초안을 먼저 만들고" in out, out


@pytest.mark.parametrize("said, command", [
    ("중3 과학 형성평가 10문항 5지선다", '--ask "1: 출제 범위" --use 형성평가'),          # 범위를 모른다
    ("중3 과학 형성평가 10문항 5지선다", '--ask "1: 출제 범위" "2: 배점 또는 총점" --use 형성평가'),
    ("중3 과학 시험 문제 좀", '--ask "1: 용도(형성평가·단원평가·정기시험), 출제 범위" 2,3 --use 모름'),          # 용도를 모른다
    ("고2 물리학 기말고사 20문항", '--ask "1: 출제 범위" "2: 선택형 ○문항(○지선다) + 서답형 ○문항 + 서술형 ○문항, 배점 또는 총점" 3 --use 정기시험'),          # 정기시험
])
def test_other_questions_still_pass(run, said, command):  # noqa: F811
    code, out = _say(run, "assessment-items", said, command)
    assert "초안을 먼저 만들고" not in out, out


def test_stop_answer_is_not_touched(run):  # noqa: F811
    code, out = run("assessment-items", None, "--stop", "학생 이름", "--where", "파일 이름")
    assert "초안을 먼저 만들고" not in out, out

"""12-22 전체 평가에서 빠진 안내: 한 학기의 절반을 넘는 단원 차시, 채점기준표의 반영비율과 평가 시기 (바180)."""
import pytest

from answer_document import plan_values
from answer_questions import hours_question
from test_make_answer import hwpx, run  # noqa: F401

UNIT = "고2 물리학 '힘과 운동' 단원 설계해 줘. "


@pytest.mark.parametrize("said, told", [
    ("단원은 20차시이고, 이 과목은 한 학기 32차시야.", "절반을 넘습니다"),
    ("한 학기 32차시 중 40차시로 해 줘.", "한 학기 기준(32차시)을 넘습니다"),
    ("단원은 16차시이고, 한 학기 32차시야.", ""),
    ("단원은 20차시로 해 줘.", ""),
    ("1학기 32차시 중 20차시로.", "절반을 넘습니다"),
    ("한 학기는 17주 34차시, 단원은 20차시야.", "절반을 넘습니다"),
    ("한 학기 34시간, 단원 20시간이야.", "절반을 넘습니다"),
    ("한 학기 32차시야. 지난 단원은 18차시였어.", ""),
    ("1학기에 할 단원은 12차시야. 8차시까지만 짜 줘.", ""),
    ("2학기에 할 단원 20차시, 전체 34차시야.", ""),
    ("많은 건 알아. 그대로 20차시로 해 줘. 한 학기 32차시야.", ""),
    ("단원은 20차시인데 3차시만 짜 줘. 한 학기 32차시야.", ""),
])
def test_a_unit_over_half_of_the_term_is_asked_about(said, told):
    asked = hours_question(UNIT + said)
    assert (told in asked) if told else asked == ""


def test_the_hours_question_is_added_once(run):  # noqa: F811
    said = UNIT + "단원은 20차시이고, 이 과목은 한 학기 32차시야."
    notes = ("--said-note", "단원 차시 수: 20차시이고", "--said-note", "한 학기 차시 기준: 학기 32차시야")
    code, out = run("unit-design", None, "--said", said, "--ask", "3", *notes)
    assert code == 0 and out.count("그대로 진행할까요?") == 1, out
    code, out = run("unit-design", None, "--said", said, "--ask", "3", "더: 단원 20차시가 한 학기 32차시의 절반을 넘는데 그대로 갈까요?", *notes)
    assert code == 0 and "그대로 진행할까요?" not in out, out


@pytest.mark.parametrize("text, scored, missing", [
    ("총점: 20점", True, ["학기 반영비율", "평가 시기"]),
    ("총점: 30점 (학기 반영 ○% [확인 필요]), 시기 [확인 필요]", True, []),
    ("총점: 30점 / 2학기 3주", True, ["학기 반영비율"]),
    ("시기 [확인 필요]", False, []),
    ("잘함 / 보통", False, ["평가 시기"]),
    ("제출 시기는 수업이 끝날 때, 2026년 5월 기준", False, ["평가 시기"]),
    ("반영비율은 20%, 평가 시기는 9월 2주야", True, []),
])
def test_unset_plan_values_are_found(text, scored, missing):
    assert plan_values(text, scored) == missing


def test_a_rubric_tells_the_values_it_left_out(run, tmp_path):  # noqa: F811
    made = hwpx(tmp_path / "채점기준표.hwpx", "총점 20점")
    sections = {"종류": "결과", "용도": "채점기준표", "본문": "총점: 20점\n\n**만든 파일**\n- `채점기준표.hwpx`"}
    code, out = run("rubric", {**sections, "요청": "오늘은 2026년 5월 12일이야. 채점기준표 만들어 줘."}, "--files", made)
    assert code == 0 and "[확인 필요] 학기 반영비율, 평가 시기" in out, out


@pytest.mark.parametrize("day, told", [
    ("2026학년도 (말씀하신 날짜 2026년 5월 12일 기준)", True),
    ("2026학년도 (2026년 5월 12일에 말씀하심)", True),
    ("평가 날짜: 2026년 6월 3일", False),
    ("5월 12일에 말씀하신 내용으로 만들었습니다", True),
])
def test_todays_date_is_not_the_time_of_the_assessment(run, tmp_path, day, told):  # noqa: F811
    """r79: 답변에 다시 적은 오늘 날짜를 평가 시기로 읽어 안내가 빠졌다."""
    made = hwpx(tmp_path / "채점기준표.hwpx", "총점 20점")
    sections = {"종류": "결과", "용도": "채점기준표", "기본값": f"- 학년도: {day}", "본문": "총점: 20점\n\n**만든 파일**\n- `채점기준표.hwpx`"}
    code, out = run("rubric", {**sections, "요청": "오늘은 2026년 5월 12일이야. 채점기준표 만들어 줘."}, "--files", made)
    assert code == 0 and ("학기 반영비율, 평가 시기" in out) is told, out

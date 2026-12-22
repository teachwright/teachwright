"""r52 새 요청 평가에서 나온 처리표 바138·바139 (2026-12-20).

바138: 문항 종류 낱말과 수 사이에 "문제·문항"이 끼면("서술형 문제 5개") note를 받지 않아 서술형 수를 다시 물었다.
바139: "중간고사는 4월 말이고 기말은 아직 몰라"에서 기말에 걸린 "아직"이 중간고사 날짜까지 무르고, 기말을 말했다는 것만으로 날짜를 채우지 않았다.
"""

import pytest

import answer_parts
from test_make_answer import answer, run  # noqa: F401  (run은 pytest 도구)

EARTH = "고2 지구과학 기말고사 서술형 문제 5개, 배점 각 4점"
LEFT_2 = "2: 문항 구성: 총 ○문항 = 선택형 ○문항(○지선다) + 서답형 ○문항"
POINTS_NOTE = "배점 또는 총점: 배점 각 4점"


def items(run, said, second, *notes):  # noqa: F811
    note_options = [part for note in notes for part in ("--said-note", note)]
    return run("assessment-items", None, "--said", said, "--ask", "1: 출제 범위", second, "3", "--use", "정기시험", *note_options)


# ── 바138 ──

def test_r52_note_on_type_with_word_between_is_taken(run):  # noqa: F811
    """r52 평가 문항 1: AI가 쓴 note와 고친 꼴이 그대로 지난다 (3번 모두 note가 거절되어 서술형 ○문항을 다시 물었다)."""
    code, out = items(run, EARTH, LEFT_2, "서술형 문항 수: 서술형 문제 5개", POINTS_NOTE)
    assert code == 0, out
    assert "서술형 ○문항" not in answer(out)


def test_r52_fix_guidance_names_the_type_note(run):  # noqa: F811
    """2번을 빠뜨리면 고친 꼴 안내가 서술형 note를 함께 준다."""
    code, out = run("assessment-items", None, "--said", EARTH, "--ask", "1: 출제 범위", "3", "--use", "정기시험")
    assert code == 1 and '--said-note "서술형 문항 수: 서술형 문제 5개"' in out, out


@pytest.mark.parametrize("said, quote, kind", [
    (EARTH, "서술형 문제 5개", "서술형"), ("중2 과학 기말 선택형 문제 20개, 서술형 문제 3개", "선택형 문제 20개", "선택형"),
    ("중2 과학 기말 객관식 문제 15개, 주관식 문제 5개", "객관식 문제 15개", "선택형"), ("중2 과학 기말 객관식 문제 15개, 주관식 문제 5개", "주관식 문제 5개", "서답형"),
    ("중2 과학 기말 서술형 문항 5개", "서술형 문항 5개", "서술형"), ("중2 과학 기말 서술형 문제는 4개", "서술형 문제는 4개", "서술형")])
def test_type_count_with_word_between_is_read(said, quote, kind):
    assert answer_parts._marked(said, quote, answer_parts._type_count(answer_parts.TYPE_WORDS[kind]))


@pytest.mark.parametrize("said, kind", [("중2 과학 기말 서술형 말고 문제 5개", "서술형"), ("중2 과학 기말 서술형 문제 5개 정도", "서술형"),
                                        ("중2 과학 기말 객관식 문제 15개 서술형", "서술형"), ("중2 과학 기말 객관식 문제는 15개 서술형", "서술형"),
                                        ("중2 과학 기말 서술형 문제마다 5점", "서술형"), ("작년엔 서술형 문제 5개였어", "서술형")])
def test_count_of_another_type_or_taken_back_is_not_read(said, kind):
    """다른 유형의 수, 무르는 말("말고"·"정도"·"작년")과 함께인 수는 그 유형의 수가 아니다."""
    mark = answer_parts._type_count(answer_parts.TYPE_WORDS[kind])
    assert not mark(answer_parts.normal(said), 0, len(answer_parts.normal(said)))


def test_type_taken_out_is_read_as_none_not_as_the_other_count():
    """"서술형 문제는 빼고 5개": 서술형은 0개라는 말이고, 5는 서술형의 수가 아니다."""
    said = "중2 과학 기말 서술형 문제는 빼고 5개"
    assert answer_parts._marked(said, "서술형 문제는 빼고", answer_parts._type_count(answer_parts.TYPE_WORDS["서술형"]))
    assert not answer_parts._marked(said, "빼고 5개", answer_parts._type_count(answer_parts.TYPE_WORDS["서술형"]))


# ── 바139 ──

R52_PLAN = "고3 확률과 통계 1학기 진도계획, 중간고사는 4월 말이고 기말은 아직 몰라"


def test_r52_said_midterm_date_is_filled_though_final_is_unknown(run):  # noqa: F811
    """r52 평가 진도계획: AI 명령 그대로 5번이 중간고사 날짜를 채운다 (3번 모두 "정기시험 날짜와 범위 (정했으면)")."""
    code, out = run("course-plan", None, "--said", R52_PLAN, "--ask", "1: 맡은 학급, 학점", "2", "3", "4", "5", "6", "7")
    assert code == 0, out
    assert "정기시험 날짜와 범위: 중간고사 4월 말, 기말고사 날짜, 범위" in answer(out)


@pytest.mark.parametrize("said, filled", [
    (R52_PLAN, "중간고사 4월 말, 기말고사 날짜"), ("중간고사는 4월 말이고 기말은 미정", "중간고사 4월 말, 기말고사 날짜"),
    ("기말은 아직 몰라 중간고사는 4월 말", "중간고사 4월 말, 기말고사 날짜"), ("중간고사 4월 중순, 기말고사는 정해지면 알려줄게", "중간고사 4월 중순, 기말고사 날짜"),
    ("중간고사는 4월 초", "중간고사 4월 초, 기말고사 날짜"), ("중간고사는 4월 넷째 주. 기말은 미정", "중간고사 4월 넷째 주, 기말고사 날짜"),
    ("기말고사는 7월 초이고 중간은 아직 몰라", "기말고사 7월 초, 중간고사 날짜")])
def test_unsure_word_is_kept_to_its_own_exam(said, filled):
    assert answer_parts.one_exam_date(said) == filled


@pytest.mark.parametrize("said", ["중간고사는 4월 말쯤", "중간고사가 4월 말이었나", "중간고사는 4월 말쯤이고 기말은 아직 몰라", "중간고사는 4월 말이었나, 기말은 아직 몰라",
                                  "중간고사는 4월 말인데 아직 몰라", "중간고사 4월 중순, 아직 확실하지 않아", "중간고사는 4월 말이고 기말은 없어",
                                  "기말은 아직 모르고 중간고사는 4월 말쯤", "작년엔 중간고사가 4월 말이었고 기말은 아직 몰라", "중간고사는 4월 말, 기말은 7월 초"])
def test_taken_back_date_or_other_exam_said_is_not_filled(said):
    """무른 날짜, 다른 시험이 없다는 말, 두 날짜를 다 말한 요청(항목이 덮임)은 채우지 않는다."""
    assert answer_parts.one_exam_date(said) == ""


# ── 독립 검토(r53): 무르는 말의 범위, 짐작, 범위 날짜, 시험 말 줄임, 학기 섞임 ──

@pytest.mark.parametrize("said", [
    "중간고사 4월 말 기말 미정, 중간은 아직 확정 아님", "중간고사 4월 말인데 기말은 미정, 중간도 아직 확정은 아님", "중간고사는 4월 말이고 기말은 아직 몰라 중간은 바뀔 수도",
    "중간 기말 다 미정인데 중간은 4월 말", "중간고사는 4월 말인 것 같고 기말은 아직", "중간고사는 4월 말인 듯, 기말은 아직", "중간고사는 4월 말일 거예요, 기말은 미정",
    "중간고사는 4월 말일걸요 기말은 미정", "중간고사는 4월 말로 바뀔 수도 있고 기말은 미정", "중간고사는 4월 말이면 좋겠고 기말은 미정",
    "중간고사 4월 말이나 5월 초, 기말은 미정", "중간고사 4월 말~5월 초, 기말은 미정", "중간고사 4월 말에서 5월 초 사이, 기말은 미정", "중간고사 4월 말, 5월 초 중에, 기말은 미정",
    "중간고사 4월 말? 기말은 아직", "1학기 중간 4월 말, 2학기 중간 10월 초", "2학기 중간 10월 초, 1학기 기말은 아직", "중간고사 4월 말 기말은 몰라 2차 지필은 7월", "기말은 안 봐요, 중간고사 4월 말"])
def test_review_taken_back_or_unclear_date_is_not_filled(said):
    assert answer_parts.one_exam_date(said) == ""


@pytest.mark.parametrize("said", ["중간 기말 둘 다 아직인데 중간은 4월 말, 기말은 7월 초", "중간은 4월 말인 것 같고 기말은 7월 초", "중간은 4월 말 같고 기말은 7월 초",
                                  "중간은 4월 말 기말은 7월 초 둘 다 예상이에요", "아직 확정은 아닌데, 중간고사 4월 말, 기말고사 7월 초", "확정 아님. 중간고사 4월 말, 기말고사 7월 초"])
def test_review_two_dates_taken_back_are_not_both_said(said):
    """두 날짜를 무른 요청은 정기시험 날짜를 말한 것으로 보지 않는다 (note를 제안하지도 받지도 않는다)."""
    text = answer_parts.normal(said)
    assert not answer_parts._exam_dates(text, 0, len(text))


@pytest.mark.parametrize("said, filled", [("1차 지필 4월 말이고 2차는 미정", "1차 시험 4월 말, 2차 시험 날짜"), ("1차 고사 4월 말이고 2차는 미정", "1차 시험 4월 말, 2차 시험 날짜"),
                                          ("중간고사 4월 말 예정, 기말은 미정", "중간고사 4월 말, 기말고사 날짜")])
def test_review_short_exam_word_and_planned_date_are_filled(said, filled):
    assert answer_parts.one_exam_date(said) == filled


@pytest.mark.parametrize("said", ["중간고사는 4월 말, 기말은 7월 초", "중간고사는 4월 넷째 주, 기말고사는 7월 첫째 주"])
def test_two_plain_dates_are_said(said):
    text = answer_parts.normal(said)
    assert answer_parts._exam_dates(text, 0, len(text))


@pytest.mark.parametrize("said", ["고2 지구과학 기말고사 문제 20개 서술형 위주로", "총 20문항 서술형 포함", "20문항 서술형 위주", "문제 20개 서술형 비중 높게",
                                  "객관식으로 15개 서술형도 넣어줘", "객관식 위주로 15개 서술형 섞어서", "선택형 문항으로 15개 서술형 몇 개",
                                  "서술형 문제 1개당 5점", "서술형 문제 한 개당 5점", "서술형 문제 4, 5개", "서술형 문제 5개 낼까 해요", "서술형 문제 5개 낼지",
                                  "서술형 문제 5개 가능할지", "서술형 문제 5개 생각 중", "서술형 문제 5개 이렇게?", "서술형 문제 5개 안팎", "서술형 문제 5개가량",
                                  "서술형 문제 5개 넘게", "서술형 문제 5개 아닌 3개로", "서술형 문제 4개나 5개", "서술형 문제 5개 또는 6개", "서술형 문제 5개 내지 6개",
                                  "서술형 문제 5개에서 2개로", "서술형 문제 5개 중에서 3개 골라 쓰기"])
def test_review_count_that_is_not_the_type_count_is_not_read(said):
    """전체 수에 유형을 덧붙인 말, 배점 단위(당), 범위·둘 중 하나, 망설임·대략·바꿈은 서술형 수가 아니다."""
    text = answer_parts.normal(said)
    assert not answer_parts._type_count(answer_parts.TYPE_WORDS["서술형"])(text, 0, len(text))


@pytest.mark.parametrize("said", ["서술형은 문제 5개", "서술형 문제를 5개", "서술형 5문항으로 만들어 줘", "객관식 문제 15개 서술형 5개"])
def test_review_type_count_in_other_orders_is_read(said):
    text = answer_parts.normal(said)
    assert answer_parts._type_count(answer_parts.TYPE_WORDS["서술형"])(text, 0, len(text))

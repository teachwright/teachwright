"""2026-12-18 넷째 새 검토(r48 넷째)의 첫 질문. 시험 이름의 A 번호는 reports/r48-all-issues.md의 바90~바104다.

막힌 것만 보지 않고, 알림의 고친 꼴을 그대로 따랐을 때 끝나는지도 본다."""

import re
import shlex

import pytest

import make_answer

from test_make_answer import DECEMBER, answer, run  # noqa: F401  (run은 pytest 도구)

SHEET, ITEM, RUBRIC, PLAN, UNIT, SLIDES, COURSE = "worksheet", "assessment-items", "rubric", "lesson-plan", "unit-design", "class-slides", "course-plan"


def ask(run, skill, said, *options, **when):  # noqa: F811
    return run(skill, None, "--said", said, *options, **when)


def notice(out: str) -> str:
    """완성본 밖의 알림."""
    return out.split("=====")[0]


def hint(out: str, number: int) -> str:
    """B1의 막지 않는 알림 (여러 항목 번호에서 교사가 이미 말한 것 같은 항목). 완성본에는 들어가지 않는다."""
    lines = [line for line in out.splitlines() if line.startswith("알림") and f"{number}번의 " in line and "이미 말한 것 같음(막지 않음)" in line]
    assert len(lines) == 1 and (make_answer.BEGIN not in out or lines[0] not in answer(out)), out          # FIX에도 나온다
    return lines[0]


# A1: "단원 2차시"의 "단원 2"는 다른 책의 쪽이 아니다
@pytest.mark.parametrize("skill, said, asks, told", [
    (SLIDES, "중2 과학 광합성 단원 3차시 PPT 20장으로 만들어 줘", ("2", "3", "4"), "슬라이드 수"),
    (SHEET, "중2 과학 광합성 단원 2차시 활동지 2쪽 만들어줘", ("2,3",), "쪽수")])
def test_a1_unit_and_lesson_do_not_hide_the_amount(run, skill, said, asks, told):  # noqa: F811
    code, out = ask(run, skill, said, "--ask", *asks)
    assert code == 1 and "이미 말함" in out and told in out, out


# A2: 교과서를 올렸는데 범위를 묻지 않으면 막지 않고 알린다 (해당 쪽만 올렸는지는 글로 가릴 수 없다)
def test_a2_book_without_range_is_told(run):  # noqa: F811
    said = "중2 과학 '광합성' 학습지, 교과서 PDF 올렸어요"
    code, out = ask(run, SHEET, said, "--ask", "1: 차시, 교과서 쪽 PDF 받음", "2", "3")
    assert code == 0 and "범위를 묻지 않음" in notice(out), out
    code, out = ask(run, SHEET, said, "--ask", "범위", "1: 차시, 교과서 쪽 PDF 받음", "2", "3")
    assert code == 0 and "범위를 묻지 않음" not in out, out
    code, out = ask(run, SHEET, "중2 과학 학습지, 교과서 45~52쪽 올렸어요", "--ask", "1: 차시, 교과서 쪽 PDF 받음", "2", "3")
    assert code == 0 and "범위를 묻지 않음" not in out, out


# A3: 1번 괄호에서도 올렸다고 한 파일은 다시 달라고 하지 않는다
@pytest.mark.parametrize("skill, said, rest, fixed", [
    (SHEET, "중2 과학 '광합성' 학습지 만들어줘. 학교 학습지 양식 올렸어요", ("2", "3"), "1: 차시, 학교 학습지 양식 받음"),
    (SLIDES, "중2 과학 '광합성' 2차시 PPT, 학교 PPT 템플릿 첨부했어요", ("2", "3", "4"), "1: 차시, PPT 템플릿 받음")])
def test_a3_first_item_does_not_ask_for_a_sent_file(run, skill, said, rest, fixed):  # noqa: F811
    code, out = ask(run, skill, said, "--ask", "1: 차시", *rest)
    assert code == 1 and f'--ask "{fixed}"' in out, out
    code, out = ask(run, skill, said, "--ask", fixed, *rest)
    assert code == 0 and "템플릿이 있으면" not in answer(out) and "학습지 양식이 있으면" not in answer(out), out


# A4: 교과서만 말했으면 3번의 학교 양식은 남긴다
@pytest.mark.parametrize("skill, said, asks, fixed", [
    (PLAN, "중2 수학 '일차함수' 단원 지도안, 교과서 올려요", ("범위", "2"), "3: 교과서 받음"),
    (UNIT, "중2 수학 '일차함수' 단원 설계, 교과서 PDF 첨부했어요", ("범위", "2"), "3: 교과서 받음"),
    (PLAN, "중2 수학 '일차함수' 단원 지도안, 교과서는 없어요", ("2",), "3")])
def test_a4_form_is_kept_when_only_the_book_is_told(run, skill, said, asks, fixed):  # noqa: F811
    code, out = ask(run, skill, said, "--ask", *asks)
    assert code == 1 and "양식: 요청에 없는데 묻지 않음" in out and f'--ask "{fixed}"' in out, out
    code, out = ask(run, skill, said, "--ask", *asks, fixed)
    assert code == 0 and "양식(hwpx)" in answer(out), out


# A5: 용도 알림은 하나로, 한 번에 끝난다
@pytest.mark.parametrize("use", ["모름", "형성평가"])
def test_a5_use_notes_agree_and_end_at_once(run, use):  # noqa: F811
    said = "중3 수학 기말고사 25문항, 서술형 5개 포함"
    code, out = ask(run, ITEM, said, "--ask", "1: 출제 범위", "2: 배점 또는 총점", "--use", use)
    assert code == 1 and "용도를 물어야 함" not in out, out
    assert '고친 질문 전체: --ask "1: 출제 범위" "2" "3"' in out and "--use 정기시험" in out, out          # B1: 일부만 물은 2번은 통째로 묻는다
    assert ask(run, ITEM, said, "--ask", "1: 출제 범위", "2", "3", "--use", "정기시험")[0] == 0
    code, again = ask(run, ITEM, said, "--ask", "1: 출제 범위", "2: 배점 또는 총점", "3", "--use", "정기시험", "--said-note", "문항 구성: 25문항, 서술형 5개 포함")
    assert code == 1 and '"문항 구성: …"를 받지 않음' in again, again          # r50: 번호 이름의 note는 받지 않고, 쓸 명령(항목마다의 note와 남은 항목)을 따르면 끝난다
    follow = shlex.split(re.search(r"이미 말했으면 쓸 명령: (--ask .+?) \(다른 옵션은", again)[1])
    assert ask(run, ITEM, said, *follow, "--use", "정기시험")[0] == 0


# A6: 수행평가도 분명히 말한 용도와 다르면 알린다
@pytest.mark.parametrize("said, wrong, right", [
    ("중2 국어 발표 수행평가 채점기준표", "평가계획", "채점기준표"), ("중2 국어 발표 수행평가 평가계획 만들어 줘", "채점기준표", "평가계획")])
def test_a6_rubric_use_follows_the_request(run, said, wrong, right):  # noqa: F811
    code, out = ask(run, RUBRIC, said, "--ask", "1: 성취기준", "2", "3", "--use", wrong)
    assert code == 1 and f"고친 꼴: --use {right}" in out, out
    assert ask(run, RUBRIC, said, "--ask", "1: 성취기준", "2", "3", "--use", right)[0] == 0
    assert ask(run, RUBRIC, "중2 국어 발표 수행평가 평가계획이랑 채점기준표", "--ask", "1: 성취기준", "2", "3", "--use", wrong)[0] == 0


# A7: 단원 이름 바로 뒤의 "3/8차시"도 차시를 말한 것이다
@pytest.mark.parametrize("said", ["중2 수학 '일차함수' 3/8차시 지도안", "중2 수학 일차함수 3/8차시 지도안"])
def test_a7_lesson_after_a_unit_name_is_read(run, said):  # noqa: F811
    code, out = ask(run, PLAN, said, "--ask", "2", "3")
    assert code == 1 and "이미 말함(차시)" in out, out


# A8: "학기"가 있어도 단원 차시 수를 읽고, 한 학기 차시 기준도 따로 읽는다.
# B1 (2026-12-18): 여러 항목 번호는 막지 않고 알린다. 알림은 어느 항목인지, 요청의 어느 글자인지 정확히 말한다
@pytest.mark.parametrize("said, asks, told, quote", [          # r50: 항목마다 인용과 note를 따로 준다
    ("중2 수학 2학기 '일차함수' 단원 12차시 단원 설계", ("2", "3"), "2번의 단원 차시 수은(는)", ("단원 차시 수: 단원 12차시",)),          # r50 검토: "2학기"가 든 마디에서는 "단원 12차시"처럼 단원 낱말이 붙어야 받는다          # "2학기 12차시"는 한 학기 기준이 아니다 (r49 B1 둘째 검토)
    ("중2 수학 '일차함수' 단원 12차시, 한 학기 68차시 기준으로 단원 설계", ("2", "3"), "2번의 단원 차시 수, 한 학기 차시 기준은(는)", ("단원 차시 수: 12차시", "한 학기 차시 기준: 학기 68차시")),
    ("중2 수학 '일차함수' 단원 12차시, 한 학기 68차시 기준으로 단원 설계", ("2: 이 교과의 한 학기 차시 기준", "3"), "2번의 단원 차시 수, 한 학기 차시 기준은(는)", ("단원 차시 수: 12차시", "한 학기 차시 기준: 학기 68차시")),
    ("중2 수학 '일차함수' 단원 설계, 한 학기 68차시예요", ("2", "3"), "2번의 한 학기 차시 기준은(는)", ("한 학기 차시 기준: 학기 68차시예요",))])
def test_a8_unit_hours_and_term_hours_are_read_apart(run, said, asks, told, quote):  # noqa: F811
    code, out = ask(run, UNIT, said, "--ask", *asks)
    line = hint(out, 2)
    assert told in line and all(f'--said-note "{note}"' in line and f'"{note.split(": ")[1]}"' in line for note in quote), line


def test_a8_term_hours_leave_the_unit_hours(run):  # noqa: F811
    said = "중2 수학 '일차함수' 단원 설계, 한 학기 68차시예요"
    code, out = ask(run, UNIT, said, "--ask", "2", "3")
    assert code == 0 and '--ask "2: 단원 차시 수"로 고치고' in hint(out, 2), out
    note = "한 학기 차시 기준: 학기 68차시"          # r50: 항목 이름의 note
    assert ask(run, UNIT, said, "--ask", "2: 단원 차시 수", "3", "--said-note", note)[0] == 0          # 알림대로 하면 끝난다


# A9: 확실한 꼴로 말한 항목은 다시 묻지 않는다 (여러 항목 번호는 B1부터 막지 않고 알린다)
@pytest.mark.parametrize("skill, said, options, told", [
    (SHEET, "중2 과학 광합성 단원 2차시 학습지, 기초·기본·심화로 나눠서", ("--ask", "2,3"), "학생 수준 차이"),
    (SLIDES, "중1 사회 '지도 읽기' 단원 2차시 수업 PPT 15장, 유튜브 영상도 추천해 줘", ("--ask", "3,4"), "인터넷 자료 제안")])
def test_a9_clearly_told_items_are_not_asked(run, skill, said, options, told):  # noqa: F811
    code, out = ask(run, skill, said, *options)
    assert code == 1 and told in out, out


@pytest.mark.parametrize("skill, said, options, told, quote", [
    (RUBRIC, "중2 국어 발표 수행평가 채점기준표, 총점 20점이고 3개 영역", ("--ask", "1: 성취기준", "2", "3", "--use", "채점기준표"), "2번의 총점, 평가 영역 수은(는)", ("총점 20점이고", "3개 영역")),
    (ITEM, "중3 과학 '전기와 자기' 형성평가 10문항, 전부 5지선다 객관식, 각 10점", ("--ask", "2", "--use", "형성평가"), "물을 것이 남지 않으니 도구를 다시 돌리지 않고 질문 없이 바로 만듦", ("10문항", "전부 5지선다 객관식", "각 10점"))])          # r50: 항목마다 인용
def test_a9_told_items_of_a_many_part_number_are_hinted(run, skill, said, options, told, quote):  # noqa: F811
    code, out = ask(run, skill, said, *options)
    line = hint(out, 2)
    blocked = skill == ITEM and "초안을 먼저 만들고" in out          # 바149 B (r57): 형성평가는 묻지 않고 초안부터. 알림은 함께 나가 같은 쪽을 가리킨다
    assert (code == 0 or blocked) and told in line and all(f'"{one}"' in line for one in quote), line


def test_a9_told_area_count_leaves_the_area_points(run):  # noqa: F811
    said = "중2 국어 발표 수행평가 채점기준표, 총점 20점이고 3개 영역"
    code, out = ask(run, RUBRIC, said, "--ask", "1: 성취기준", "2", "3", "--use", "채점기준표")
    line = hint(out, 2)
    assert code == 0 and '--ask "2: 점수: 영역별 점수, 수행평가에 참여하지 않은 학생의 점수' in line, line
    fixed = re.search(r'--ask "(2: [^"]+)"로 고치고 --said-note "([^"]+)"', line)
    assert ask(run, RUBRIC, said, "--ask", "1: 성취기준", fixed[1], "3", "--use", "채점기준표", "--said-note", fixed[2])[0] == 0


# A10: 학년도를 말하는 여러 꼴
@pytest.mark.parametrize("year", ["27학년도", "2027년", "새 학년도", "내년에 쓸"])
def test_a10_more_ways_to_say_the_year(run, year):  # noqa: F811
    said = f"{year} 중2 과학 '광합성' 2차시 형성평가 1쪽"
    code, out = ask(run, SHEET, said, "--ask", "3", "--year", "ask", today=DECEMBER)
    assert code == 1 and "학년도를 이미 말함" in out, out
    assert ask(run, SHEET, said, "--ask", "3", "--year", f"교사가 말함: {year}", today=DECEMBER)[0] == 0


def test_a10_next_year_in_january_is_not_sure(run):  # noqa: F811
    code, out = ask(run, SHEET, "내년에 쓸 중2 과학 '광합성' 2차시 형성평가 1쪽", "--ask", "3", "--year", "ask", today="2027-01-10")
    assert "학년도를 이미 말함" not in out, out


# A11·A12: 값 항목의 까닭은 요청의 "수+단위"여야 하고, 그것이면 짧아도 읽는다
def test_a11_short_value_reason_is_read(run):  # noqa: F811
    code, out = ask(run, SLIDES, "중2 과학 '광합성' 2차시 PPT 15장 A4 OX퀴즈", "--ask", "2", "3", "4", "--said-note", "슬라이드 수: 15장")
    assert "읽지 못한 줄" not in out and code == 0, out


@pytest.mark.parametrize("skill, said, asks, note", [
    (SHEET, "중2 과학 '광합성' 2차시 개념 정리 학습지", ("3",), "쪽수: 광합성"),
    (PLAN, "중2 수학 '일차함수' 지도안", ("3",), "차시: 일차함수"),
    (SLIDES, "중2 과학 '광합성' PPT", ("3", "4"), "슬라이드 수: 광합성")])
def test_a12_unit_name_is_not_a_reason_for_a_value(run, skill, said, asks, note):  # noqa: F811
    code, out = ask(run, skill, said, "--ask", *asks, "--said-note", note)
    assert code == 1 and "요청에 없는데 묻지 않음" in out, out


# A13: 학점만 뺄 때 묻지 않은 학교급을 "이미 말한 것"으로 짚지 않고, 까닭 하나로 학점이 되살아나지 않는다
def test_a13_credit_note_names_the_credit(run):  # noqa: F811
    asks = ("1: 학기, 학점, 맡은 학급", "2", "3", "4", "5", "6", "7")
    code, out = ask(run, COURSE, "중1 수학 진도표 만들어 주세요", "--ask", *asks)
    assert code == 1 and "학점은 고등학교에만 있어" in out and "있음(학교급)" not in out, out
    code, out = ask(run, COURSE, "중1 수학 진도표 만들어 주세요", "--ask", *asks, "--said-note", "학점: 중1 수학")
    assert code == 1 and "학점은 고등학교에만 있어" in out, out


# A14: "공개수업 아니에요"도 답한 것이다
def test_a14_no_open_class_is_an_answer(run):  # noqa: F811
    code, out = ask(run, PLAN, "중2 수학 '일차함수' 단원 3/8차시 지도안, 공개수업 아니에요", "--ask", "3")
    assert code == 1 and "이미 말한 것이 있음(공개수업)" in out, out


# A15: 따옴표 단원은 출제 범위도 가리키고, 올림 말은 모르는 말이 아니다
def test_a15_quoted_unit_tells_the_range(run):  # noqa: F811
    code, out = ask(run, ITEM, "중3 과학 '전기와 자기' 2학기 중간고사 문제, 시험지 양식 올렸어요", "--ask", "2", "--use", "정기시험")
    assert code == 0 and "가리지 못함" not in out, out


# 측정에서 찾음: 유형마다 문항 수를 적으면 ("선택형 10, 단답형 5") 총 문항 수도 말한 것이다
@pytest.mark.parametrize("said", ["중1 과학 '여러 가지 힘' 단원평가 선택형 10, 단답형 5, 서술형 2",
                                  "중2 수학 단원평가, 객관식 15개 서술형 3개"])
def test_type_counts_tell_the_total(run, said):  # noqa: F811
    code, out = ask(run, ITEM, said, "--ask", "2: 배점 또는 총점", "--use", "단원평가")
    assert "총 ○문항: 요청에 없는데" not in out, out


def test_type_alone_still_asks_the_total(run):  # noqa: F811
    code, out = ask(run, ITEM, "중1 과학 단원평가, 선택형 위주로", "--ask", "2: 배점 또는 총점", "--use", "단원평가")
    assert code == 1 and "2번의 총 ○문항" in out and "묻지 않음" in out, out

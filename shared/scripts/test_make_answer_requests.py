"""교사의 요청 문장과 첫 질문을 견주는 규칙. 시험 이름의 번호는 reports/r48-all-issues.md의 번호다 (2026-12-18).

막힌 것만 보지 않고, 알림에 적힌 고친 꼴과 완성본의 글을 함께 본다."""

import datetime
import re
import shlex
import time

import pytest

from answer_said import _all_plain
from answer_sources import load_source
from test_make_answer import DECEMBER, answer, run  # noqa: F401  (run은 pytest 도구)

SHEET, ITEM, RUBRIC, PLAN, UNIT, SLIDES, COURSE = "worksheet", "assessment-items", "rubric", "lesson-plan", "unit-design", "class-slides", "course-plan"
MARK = "파일을 올렸다는 말이 없는데"


def ask(run, skill, said, *options):  # noqa: F811
    return run(skill, None, "--said", said, *options)


# ── 나1 ──

def test_na1_received_needs_an_upload_in_the_request(run):  # noqa: F811
    said = "중2 수학 일차함수 단원 학습지 만들어 줘"
    code, out = ask(run, SHEET, said, "--ask", "1: 차시, 교과서 받음", "2,3")
    assert code == 1 and MARK in out and '--ask "1: 차시"' in out, out
    assert "교과서 쪽 PDF" in answer(ask(run, SHEET, said, "--ask", "1: 차시", "2,3")[1])


@pytest.mark.parametrize("said, more", [("중2 수학 일차함수 단원 학습지 만들어 줘. 교과서 쪽 첨부했어", ()), ("중2 수학 일차함수 단원 학습지 만들어 줘", ("--said-note", "받은 파일: 교과서.pdf"))])
def test_na1_received_passes_when_it_is_told(run, said, more):  # noqa: F811
    code, out = ask(run, SHEET, said, "--ask", "1: 차시, 교과서 받음", "2,3", *more)
    assert code == 0 and "교과서 쪽 PDF" not in answer(out), out


# ── 나2, 나3 ──

@pytest.mark.parametrize("said", ["중2 수학 '일차함수' 단원 지도안 만들어 줘"])
def test_na2_told_unit_is_not_asked_again(run, said):  # noqa: F811
    code, out = ask(run, PLAN, said, "--ask", "1: 단원 또는 주제", "2", "3")
    assert code == 1 and "이미 말함(단원 또는 주제)" in out, out
    assert ask(run, PLAN, said, "--ask", "2", "3")[0] == 0
    assert ask(run, PLAN, said, "--ask", "1: 단원 또는 주제", "2", "3", "--said-note", "단원: 지난 단원을 말함")[0] == 0


def test_na3_unit_that_is_not_in_the_request_is_asked(run):  # noqa: F811
    said = "중2 수학 지도안 만들어 줘"
    code, out = ask(run, PLAN, said, "--ask", "2", "3")
    assert code == 1 and "요청에 없는데 묻지 않음" in out and '"1: 단원 또는 주제" "2" "3"' in out, out
    assert "\n1. 단원 또는 주제" in answer(ask(run, PLAN, said, "--ask", "1: 단원 또는 주제", "2", "3")[1])


def test_na3_a_reason_needs_words_of_the_request(run):  # noqa: F811
    """까닭만 적고 지나갈 수 없다. 요청의 어느 말이 단원인지 적어야 한다."""
    said = "중2 수학 학습지 만들어 줘, 개념 정리 2쪽"
    assert ask(run, SHEET, said, "--ask", "1: 차시", "3", "--said-note", "단원: 이미 정해진 것임")[0] == 1
    assert ask(run, SHEET, said, "--ask", "1: 차시", "3", "--said-note", "단원: 개념 정리를 말함")[0] == 0


# ── 나4, 바1 ──

BODY, TOLD = {"종류": "결과", "본문": "초안입니다."}, "중2 과학 단원평가 문제 만들어 줘"


def test_na4_questions_of_a_draft_are_compared_with_the_request(run):  # noqa: F811
    code, out = run(ITEM, {**BODY, "질문": "1: 학년, 출제 범위", "요청": TOLD})
    assert code == 1 and "이미 말한 것이 있음(학년)" in out, out
    assert run(ITEM, {**BODY, "질문": "1: 출제 범위", "요청": TOLD})[0] == 0


def test_ba1_request_goes_with_a_draft_by_option_or_by_section(run):  # noqa: F811
    """글 파일과 --said를 함께 써도, "요청" 칸으로 적어도 같은 답변이 나온다."""
    by_section = run(ITEM, {**BODY, "질문": "1: 출제 범위", "요청": TOLD})
    by_option = run(ITEM, {**BODY, "질문": "1: 출제 범위"}, "--said", TOLD)
    assert by_section[0] == by_option[0] == 0, by_option[1]
    assert answer(by_section[1]) == answer(by_option[1]) and TOLD not in answer(by_section[1])


def test_ba1_request_section_without_questions_is_accepted(run):  # noqa: F811
    code, out = run(PLAN, {**BODY, "요청": "중2 수학 일차함수 지도안 만들어 줘"})
    assert code == 0 and "일차함수 지도안 만들어" not in answer(out), out


# ── 나5 ──

@pytest.mark.parametrize("skill, said, asks, told", [
    (COURSE, "수학 진도계획. 중3", ("1: 학년", "2"), "학년"), (COURSE, "내년 1학기 중3 수학 진도계획", ("1: 학기", "2"), "학기"),
    (COURSE, "중3 수학 1학기 진도계획, 3개 반", ("1: 맡은 학급", "2"), "맡은 학급")])
def test_na5_clear_words_of_the_request_are_read(run, skill, said, asks, told):  # noqa: F811
    code, out = ask(run, skill, said, "--ask", *asks)
    assert code == 1 and f"({told})" in out and "이미 말" in out, out


def test_na5_told_part_of_a_many_part_number_is_hinted(run):  # noqa: F811
    """B1 (2026-12-18): 여러 항목 번호(단원 설계 2번)는 막지 않고, 어느 항목을 요청의 어느 글자로 짐작했는지 알린다."""
    said = "중2 수학 일차함수 10차시 단원 설계해 줘"
    code, out = ask(run, UNIT, said, "--ask", "2: 단원 차시 수", "3")
    assert code == 1 and '2번의 단원 차시 수은(는) 요청의 "10차시"로 보아' in out and '맞으면 --ask "2: 이 교과의 한 학기 차시 기준"로 고치고' in out, out          # 묻지 않은 한 학기 기준 때문에 막히고, 알림도 남은 항목을 묻게 한다 (r49 B1 검토 높음 1)
    assert ask(run, UNIT, said, "--ask", "2: 이 교과의 한 학기 차시 기준", "3", "--said-note", "단원 차시 수: 10차시")[0] == 0          # 알림대로 하면 끝난다 (r50: 항목 이름의 note)


@pytest.mark.parametrize("said, asks", [("수학 진도계획. 3학년", ("1: 학교급, 학년, 학기, 학점, 맡은 학급", "2", "3", "4", "5", "6", "7")), ("중3 수학 진도계획, 3개 반 중 하나만", ("1: 학기, 맡은 학급", "2", "3", "4", "5", "6", "7")), ("중3 수학 진도계획 1학기일지 2학기일지 미정", ("1: 학기, 맡은 학급", "2", "3", "4", "5", "6", "7"))])
def test_na5_unclear_words_do_not_block_the_question(run, said, asks):  # noqa: F811
    code, out = ask(run, COURSE, said, "--ask", *asks)
    assert code == 0, out


# ── 나6 ──

@pytest.mark.parametrize("said, asked, line", [
    ("중2 수학 일차함수 1차시 형성평가 학습지 만들어 줘", "2: 분량: 몇 쪽", "유형과 분량: 형성평가, 몇 쪽 (기본: 1~2쪽)"),
    ("중2 수학 일차함수 1차시 학습지 2쪽으로 만들어 줘", "2: 유형", "유형과 분량: 개념 정리 / 활동지 / 형성평가 / 복습 (기본: 개념 정리)")])
def test_na6_natural_short_forms_are_completed_from_the_request(run, said, asked, line):  # noqa: F811
    """뜻이 하나면 되돌려 보내지 않는다. r47에서 학습지 2는 열 번 가운데 여덟아홉 번이 여기서 되돌아갔다."""
    code, out = ask(run, SHEET, said, "--ask", asked, "3")
    assert code == 0 and line in answer(out), out


def test_na6_short_form_never_hides_what_was_not_told(run):  # noqa: F811
    """유형을 말하지 않았으면 "분량: 몇 쪽"이라고 줄여도 유형을 함께 묻는다."""
    code, out = ask(run, SHEET, "중2 수학 일차함수 1차시 학습지 만들어 줘", "--ask", "2: 분량: 몇 쪽", "3")
    assert code == 0 and "개념 정리 / 활동지 / 형성평가 / 복습, 몇 쪽" in answer(out), out


# ── 나7, 나8, 나9, 바2 ──

def test_na7_unknown_word_in_if_any_gives_the_whole_line(run):  # noqa: F811
    code, out = ask(run, PLAN, "중2 수학 일차함수 지도안 만들어 줘", "--ask", "2", "--if-any", "세안 여부, 교무실 위치")
    assert code == 1 and '--if-any "세안 여부(기본은 약안), 공개수업 여부, 학습 환경"' in out, out


def test_na8_files_for_students_is_the_whole_fourth_item(run):  # noqa: F811
    code, out = ask(run, SLIDES, "중2 과학 광합성 1차시 PPT 만들어 줘", "--ask", "2", "3", "4: 학생에게 나눠 줄 파일")
    assert code == 0 and "학생에게 나눠 줄 파일인가요? (그렇다면" in answer(out), out


@pytest.mark.parametrize("asked", ["2: 총 문항", "2: 유형별 문항 수와 배점"])
def test_na9_ba2_item_structure_comes_back_whole(run, asked):  # noqa: F811
    """문항 구성을 달리 적으면 배점만 남기지 않고 2번 전체를 권한다."""
    said = "중2 과학 광합성 기말고사 25문항 만들어 줘"          # 단원평가·형성평가는 1번 없이 묻지 않아 정기시험으로 본다 (바149 B, r57)
    code, out = ask(run, ITEM, said, "--use", "정기시험", "--ask", asked, "3")
    assert code == 1 and '고친 질문 전체: --ask "2" "3"' in out and "배점 또는 총점\" (교사가" not in out, out
    final = answer(ask(run, ITEM, said, "--use", "정기시험", "--ask", "2: 선택형 ○문항(○지선다) + 서답형 ○문항 + 서술형 ○문항, 배점 또는 총점", "3")[1])
    assert "25문항" in said and all(word in final for word in ("선택형 ○문항", "서답형 ○문항", "서술형 ○문항", "배점 또는 총점"))


def test_month_without_the_year_question(run):  # noqa: F811
    """시험의 기준일은 학년도를 묻지 않는 달이다. 달이 바뀌면 위 시험의 번호가 달라진다."""
    code, out = run(PLAN, None, "--said", "중2 수학 일차함수 지도안 만들어 줘", "--ask", "2", "3", today=datetime.date(2026, 5, 12).isoformat())
    assert code == 0 and "\n1. 차시" in answer(out), out


# ── 2026-12-18 새 검토: 사연 한마디를 교사의 값으로 읽어 물을 항목이 사라졌다 ──

ALL_COURSE = ("2", "3", "4", "5", "6", "7")


@pytest.mark.parametrize("skill, said, asks, options", [
    (PLAN, "정보 '자료와 정보' 단원 중1 지도안 만들어 줘", ("2", "3"), ()), (SLIDES, "초3 사회 '우리 학교' PPT 만들어 줘", ("1: 차시", "2", "3", "4"), ()), (SHEET, "초1 '학교' 단원 학습지 만들어 줘", ("1: 교과, 차시", "2", "3"), ()),
    (PLAN, "중1 정보 자료와 정보 단원 지도안 만들어 줘", ("2", "3"), ()),
    (RUBRIC, "중2 국어 발표 채점기준표. 내용 20점 만점, 태도 10점 만점으로", ("1: 성취기준", "2", "3"), ("--use", "채점기준표")), (RUBRIC, "중2 국어 발표 채점기준표. 세 영역 모두 10점 만점", ("1: 성취기준", "2", "3"), ("--use", "채점기준표")),
    (RUBRIC, "중2 국어 발표 채점기준표. 한 항목에 5점 만점", ("1: 성취기준", "2", "3"), ("--use", "채점기준표")), (RUBRIC, "중2 국어 발표 채점기준표, 5점 만점 척도로", ("1: 성취기준", "2", "3"), ("--use", "채점기준표")),
    (RUBRIC, "중2 국어 발표 채점기준표. 조별 점수 10점 만점이랑 개인 점수", ("1: 성취기준", "2", "3"), ("--use", "채점기준표")),
    (UNIT, "중2 과학 전기와 자기 단원 설계해 줘. 5차시는 실험으로 하고 싶어", ("2", "3"), ()), (UNIT, "중2 과학 전기와 자기 단원 설계해 줘. 수행평가에 4차시 쓰려고 해", ("2", "3"), ()),
    (UNIT, "중2 과학 전기와 자기 단원 설계해 줘. 마지막 6차시는 발표회로", ("2", "3"), ()), (UNIT, "중2 과학 전기와 자기 단원 설계해 줘. 매주 4차시 수업이에요", ("2", "3"), ()), (UNIT, "중2 과학 전기와 자기 단원 설계해 줘. 프로젝트에 6차시, 나머지는 강의로", ("2", "3"), ()),
    (PLAN, "중2 국어 시 쓰기 지도안 만들어 줘. 3/8차시는 이미 했어요", ("2", "3"), ()), (PLAN, "중2 국어 시 쓰기 지도안 만들어 줘. 4차시 중 1차시는 이미 만들었어", ("2", "3"), ()),
    (COURSE, "중2 과학 1학기 진도계획. 전체 8개 반인데 저는 홀수 반만 해요", ("1: 맡은 학급", *ALL_COURSE), ()), (COURSE, "중2 영어 1학기 진도계획. 옆 반 선생님은 3개 반 맡으세요", ("1: 맡은 학급", *ALL_COURSE), ()),
    (COURSE, "중3 영어 2학기 진도계획, 우리 학교는 한 학년이 6개 반이에요", ("1: 맡은 학급", *ALL_COURSE), ()), (COURSE, "중2 과학 진도계획. 1학기는 다른 선생님이 하셨어요", ("1: 학기, 맡은 학급", *ALL_COURSE), ()),
    (COURSE, "고2 화학 1학기 진도계획. 1학점 줄어서 빠듯해요", ("1: 학점, 맡은 학급", *ALL_COURSE), ()), (COURSE, "중1 수학 1학기 진도계획, 주당 1시간은 수준별 이동수업", ("1: 맡은 학급", *ALL_COURSE), ()),
    (SLIDES, "중2 과학 '힘' 단원 PPT, 한 주제당 5장 정도로", ("1: 차시", "2", "3", "4"), ()), (SLIDES, "고1 통합과학 6장으로 PPT 만들어 줘", ("1: 단원·차시", "2", "3", "4"), ()),
    (SLIDES, "중2 과학 PPT 12장으로. 학생들에게 나눠 줄 건 따로 있어요", ("1: 단원·차시", "3", "4"), ()), (SLIDES, "중2 과학 PPT 12장으로. 학생들에게 나눠 줄 간식 사진도 넣어 줘", ("1: 단원·차시", "3", "4"), ()),
    (ITEM, "중2 과학 3단원 기말고사 문제 만들어 줘. 어제 만든 10문항이랑 안 겹치게", ("2", "3"), ("--use", "정기시험")),          # 바149 B: 형성평가는 1번 없이 묻지 않는다 (ITEM, "중2 과학 형성평가 문제 만들어 줘. 한 단원에서 8문항 정도", ("1: 출제 범위", "2"), ("--use", "형성평가")),
    (SHEET, "중2 과학 개념 정리 학습지 만들어 줘. 1쪽으로 안 되면 2쪽으로", ("1: 단원·차시", "2: 유형과 분량: 개념 정리, 몇 쪽", "3"), ()),
    (UNIT, "중2 과학 '힘' 단원 설계해 줘. 프로젝트 수업은 안 해요", ("2", "3"), ()), (PLAN, "중2 과학 '힘' 단원 지도안, 지난번 공개수업 때처럼", ("2", "3"), ())])
def test_story_in_a_request_does_not_drop_a_question(run, skill, said, asks, options):  # noqa: F811
    """일부의 값, 남의 값, 지난 값이 든 요청에서 바른 질문은 그대로 통과한다."""
    code, out = ask(run, skill, said, "--ask", *asks, *options)
    assert code == 0, out


@pytest.mark.parametrize("word", ["지금", "현재", "직전", "처음", "최근", "요즘", "학기말", "앞부분", "뒷부분", "보충", "선행", "종합", "연습", "비상", "천재", "자석", "일차함수"])
def test_word_before_the_unit_is_left_to_judge(run, word):  # noqa: F811
    """앞말이 단원 이름인지는 글자로 모른다. 단원을 빼게 하지 않고, 두 길을 함께 알린다. 이름이 아니라고 적으면 그대로 묻는다."""
    said, asks = f"중2 과학 {word} 단원 지도안 만들어 줘", ("--ask", "1: 단원 또는 주제", "2", "3")
    code, out = ask(run, PLAN, said, *asks)
    assert code == 1 and "1번을 뺌" not in out and "고친 질문 전체" not in out and f'요청의 "{word}"' in out, out
    code, out = ask(run, PLAN, said, *asks, "--said-note", "단원: 이름이 아님")
    assert code == 0 and "1. 단원 또는 주제" in out, out
    assert ask(run, PLAN, said, "--ask", "2", "3")[0] == 0


@pytest.mark.parametrize("word", ["거꾸로 교실", "하브루타", "비주얼씽킹", "미래엔", "방탈출", "디지털 교과서 활용", "물질의 구성"])
def test_quoted_word_after_the_subject_is_left_to_judge(run, word):  # noqa: F811
    code, out = ask(run, PLAN, f"중2 과학 '{word}' 지도안 만들어 줘", "--ask", "1: 단원 또는 주제", "2", "3")
    assert (code == 0 or f'요청의 "{word}"' in out) and "1번을 뺌" not in out, out


@pytest.mark.parametrize("skill, said, options", [
    (ITEM, "중간고사 문제 만들어 줘", ("--use", "정기시험")), (RUBRIC, "채점기준표 만들어 줘", ("--use", "채점기준표")), (COURSE, "중2 국어 진도계획 만들어 줘", ()), (PLAN, "중2 과학 수업 지도안 짜 줘", ()),
    (PLAN, "내일 쓸 중2 과학 지도안 만들어 줘", ()), (PLAN, "중2 과학 지도안 하나 만들어 주실 수 있을까요?", ()), (SHEET, "초등 4학년 국어 학습지 만들어 줘", ()), (UNIT, "초6 수학 단원 설계해 줘", ()), (SLIDES, "고1 한국사 PPT 만들어 줘", ())])
def test_number_left_out_is_told(run, skill, said, options):  # noqa: F811
    """요청에 없는 것이 확실한 번호를 하나라도 빼면 알리고, 고친 질문 전체를 따르면 그 번호가 돌아온다."""
    count = len(load_source(skill).ask.items)
    for gone in range(1, count + 1):
        if skill == COURSE and gone == 2 and "일정" in said:
            continue
        code, out = ask(run, skill, said, "--ask", *(str(number) for number in range(1, count + 1) if number != gone), *options)
        assert code == 1 and f"- {gone}번의 " in out, f"{gone}\n{out}"
        code, out = ask(run, skill, said, "--ask", *shlex.split(re.search(r"고친 질문 전체: --ask (.+?) \(다른", out)[1]), *options)
        assert code == 0, out


def test_elementary_course_plan_may_leave_out_the_exam(run):  # noqa: F811
    """B1: 도구는 초등을 짐작하지 않는다. 4번을 빼면 막히고, 요청의 초등 표시를 옮긴 note로 지난다."""
    assert ask(run, COURSE, "초5 수학 진도계획 만들어 줘", "--ask", "1: 학기, 맡은 학급", "2", "3", "5", "6", "7")[0] == 1
    assert ask(run, COURSE, "초5 수학 진도계획 만들어 줘", "--ask", "1: 학기, 맡은 학급", "2", "3", "5", "6", "7", "--said-note", "정기시험 날짜와 범위: 초5 수학")[0] == 0


@pytest.mark.parametrize("said, use, told", [
    ("고2 세계사 시험 문제 내야 하는데 도와주세요", "모름", True), ("중1 수학 문제 만들어 줘", "모름", True), ("중1 수학 단원평가 문제 만들어 줘", "단원평가", False),
    ("초등 2학년 국어 낱말 문제 10문항 만들어줘", "모름", False), ("중간 기말 다 끝났고 학년말에 가볍게 풀 문제가 필요해요. 중1 과학 전 범위", "모름", False)])
def test_exam_form_is_told_unless_there_is_no_exam(run, said, use, told):  # noqa: F811
    out = ask(run, ITEM, said, "--ask", "1", "2", "--use", use)[1]
    assert ("- 3번의 " in out) == told, out


def test_told_item_and_missing_item_make_one_form(run):  # noqa: F811
    code, out = ask(run, COURSE, "중2 국어 진도계획 만들어 줘", "--ask", "1: 학년", *ALL_COURSE)
    assert code == 1 and '고친 질문 전체: --ask "1: 학기, 맡은 학급"' in out and "1번을 뺌" not in out, out


@pytest.mark.parametrize("said, notes", [("지도안 만들어 줘", ("학년: 만들어", "교과: 만들어", "단원: 만들어")), ("고1 한국사 지도안 만들어 줘", ("단원: 한국사",))])
def test_reason_of_any_word_is_not_enough(run, said, notes):  # noqa: F811
    code, out = ask(run, PLAN, said, "--ask", "2", "3", "--said-note", *notes)
    assert code == 1 and "묻지 않음" in out, out


@pytest.mark.parametrize("said, year, text", [("2026학년도 말고 2027학년도 중1 과학 학습지", "ask", "교사가 말함: 2027학년도"), ("2022 개정 교육과정으로 중1 과학 학습지", "교사가 말함: 2022 개정", "--year ask로 씀")])
def test_year_is_the_one_the_teacher_wants(run, said, year, text):  # noqa: F811
    code, out = run(SHEET, None, "--said", said, "--ask", "1: 단원·차시", "2", "3", "--year", year, today=DECEMBER)
    assert code == 1 and text in out and "2026학년도\"" not in out, out


@pytest.mark.parametrize("said, use", [("중2 역사 기말고사 문제 만들어 줘. 쉬운 개념 확인 문제도 섞어서", "형성평가"), ("고1 통합과학 중간고사 문제 출제해 줘. 범위는 1단원 전체", "단원평가")])
def test_clear_use_is_not_changed(run, said, use):  # noqa: F811
    code, out = ask(run, ITEM, said, "--ask", "1: 출제 범위", "2", "--use", use)
    assert code == 1 and "고친 꼴: --use 정기시험" in out, out


def test_long_repeated_words_end_at_once():
    start = time.time()
    _all_plain("학습지" * 130 + "뷁"), _all_plain("활동지 " + "1" * 300 + "가나다라마"), _all_plain("만들" * 190 + "뷁")
    assert time.time() - start < 1


@pytest.mark.parametrize("skill, said, asks", [(SHEET, "고2 문학 관동별곡 형평지 만들어줘", ("1: 차시", "2: 유형과 분량: 형성평가, 몇 쪽", "3")), (COURSE, "진도계획 짜 줘 중1 과학 1학기 4개반", ALL_COURSE), (COURSE, "초등학교 5학년 연간 진도표 만들어줘", ("1: 과목, 맡은 학급", "2,3,5,6,7", "--said-note", "정기시험 날짜와 범위: 초등학교 5학년")), (COURSE, "6학년 담임인데 1학기 수학 진도표 필요해요. 주당 4차시예요", ("2,5,6,7", "--said-note", "정기시험 날짜와 범위: 6학년 담임인데"))])
def test_short_words_of_a_teacher_are_read(run, skill, said, asks):  # noqa: F811
    assert ask(run, skill, said, "--ask", *asks)[0] == 0


def test_middle_school_form_never_asks_the_credit(run):  # noqa: F811
    out = ask(run, COURSE, "중1 과학 1학기 진도계획 만들어 줘", "--ask", *ALL_COURSE)[1]
    assert '"1: 맡은 학급"' in out and "학점" not in out.split("옵션과")[0], out


@pytest.mark.parametrize("skill, said, asks, options, code", [
    (RUBRIC, "중2 국어 토론 평가계획 만들어 줘. 양식은 나중에 드릴게요", ("1: 성취기준", "2"), ("--use", "평가계획, 양식 받음"), 1), (PLAN, "중2 과학 '힘' 단원 지도안 만들어 줘. 천재 교과서 써요", ("2", "3: 교과서 받음"), (), 1),
    (RUBRIC, "중2 국어 토론 평가계획 만들어 줘. 양식 올렸어요", ("1: 성취기준", "2"), ("--use", "평가계획, 양식 받음"), 0), (PLAN, "중2 과학 '힘' 단원 지도안 만들어 줘. 교과서 첨부했어요", ("2", "3: 교과서 받음"), (), 0)])
def test_name_of_a_file_is_not_an_upload(run, skill, said, asks, options, code):  # noqa: F811
    got, out = ask(run, skill, said, "--ask", *asks, *options)
    assert got == code and (MARK in out) == bool(code), out


def test_same_word_many_times_ends_soon(run):  # noqa: F811
    start = time.time()
    ask(run, PLAN, "중2 과학 지도안 만들어 줘", "--ask", "1: " + ", ".join(["학년"] * 300), "2", "3")
    assert time.time() - start < 2



# ── 2026-12-18 새 검토(r48 둘째)의 첫 질문 ──

@pytest.mark.parametrize("skill, said, asks", [
    (SLIDES, "중2 과학 PPT, 처음 5슬라이드는 복습으로 해줘", ("1: 단원·차시", "2", "3", "4")), (SLIDES, "중2 과학 PPT 슬라이드 5장은 퀴즈로 넣어줘", ("1: 단원·차시", "2", "3", "4")),
    (SLIDES, "중2 과학 PPT 마지막 10슬라이드에 퀴즈", ("1: 단원·차시", "2", "3", "4")), (SLIDES, "중2 과학 PPT 퀴즈 슬라이드 5장 포함", ("1: 단원·차시", "2", "3", "4")),
    (SHEET, "중2 과학 개념 정리 학습지, 그중 형성평가 부분은 1쪽으로", ("1: 단원·차시", "2", "3")), (SHEET, "중2 과학 학습지 만들어 줘. 뒤에 1쪽짜리 활동지 붙여서", ("1: 단원·차시", "2", "3"))])
def test_count_of_a_part_is_not_the_whole(run, skill, said, asks):  # noqa: F811
    code, out = ask(run, skill, said, "--ask", *asks)
    assert code == 0, out


def test_whole_count_is_still_told(run):  # noqa: F811
    assert ask(run, SLIDES, "중2 과학 PPT 20장으로 만들어 줘", "--ask", "1: 단원·차시", "2", "3", "4")[0] == 1


def test_original_with_its_guide_after_the_dash_passes(run):  # noqa: F811
    item = load_source(COURSE).ask.items[4]
    code, out = ask(run, COURSE, "고2 물리학 1학기 3학점 4개 반 진도계획", "--ask", "2~4", f"5: {item}", "6~7")
    assert code == 0, out


@pytest.mark.parametrize("said", ["중2 과학 학습지 만들어줘 지도안 업로드함", "중2 과학 학습지 만들어줘 45쪽 사진 찍어서 보냄", "중2 과학 학습지 만들어줘 캡처본 넣음"])
def test_more_words_of_uploading(run, said):  # noqa: F811
    assert ask(run, SHEET, said, "--ask", "1: 단원·차시, 지도안 받음", "2", "3")[0] == 0


@pytest.mark.parametrize("skill, said, asks, options, missed", [
    (ITEM, "고1 수학 형성평가 문제 만들어 줘", ("1: 출제 범위", "2: 배점 또는 총점"), ("--use", "형성평가"), "선택형"),
    (RUBRIC, "중2 국어 논설문 쓰기 수행평가 채점기준표", ("1: 성취기준", "2: 총점", "3"), ("--use", "채점기준표"), "평가 영역 수"),
    (UNIT, "중3 과학 '전기와 자기' 단원 설계해줘", ("2: 단원 차시 수", "3"), (), "한 학기 차시 기준"),
    (RUBRIC, "중1 과학 수행평가 채점기준표", ("1: 학년", "2", "3"), ("--use", "채점기준표"), "성취기준"),
    (COURSE, "고2 물리학 진도계획 짜줘", ("1: 학교급·학년, 과목", "2~7"), (), "학점")])
def test_part_left_out_of_a_number_is_told(run, skill, said, asks, options, missed):  # noqa: F811
    code, out = ask(run, skill, said, "--ask", *asks, *options)
    assert code == 1 and missed in out and ("요청에 없는데" in out or "묻지 않음" in out), out          # 여러 항목 번호는 said_part (B1)


@pytest.mark.parametrize("skill, said, asks, options", [
    (ITEM, "중3 국어 기말 문제 좀 뽑아 주세요. 객관식 15개 서술형 3개", ("1: 출제 범위", "2: 배점 또는 총점", "3"), ("--use", "정기시험")),
    (RUBRIC, "중2 한문 한자 카드 만들기 채점기준표, 총점 20, 안 낸 애들은 4점", ("1: 성취기준", "2: 평가 영역 수와 영역별 점수", "3"), ("--use", "채점기준표"))])
def test_part_said_in_other_words_is_not_asked(run, skill, said, asks, options):  # noqa: F811
    """B1: 다른 말로 한 항목은 도구가 짐작하지 않는다. r50: 쓸 명령이 표지가 든 항목만 note로 싣고 남은 항목은 물어, 따르면 지나간다."""
    code, out = ask(run, skill, said, "--ask", *asks, *options)
    assert code == 1 and "묻지 않음" in out, out
    follow = shlex.split(re.search(r"이미 말했으면 쓸 명령: (--ask .+?) \(다른 옵션은", out)[1])
    assert any(note.startswith(("선택형 문항 수: 객관식 15개", "총점: 총점 20")) for note in follow), follow
    code, out = ask(run, skill, said, *follow, *options)
    assert code == 0, out


@pytest.mark.parametrize("skill, said, asks", [
    (PLAN, "중1 과학 '생물의 구성' 단원 3/8차시 지도안", ("3: 교과서 해당 쪽 PDF",)), (PLAN, "중1 과학 '생물의 구성' 단원 3/8차시 지도안", ("3: 양식",)),
    (COURSE, "고2 물리학 1학기 3학점 4개 반 진도계획", ("2~6", "7: 작년 계획"))])
def test_one_of_two_files_is_not_a_received_file(run, skill, said, asks):  # noqa: F811
    code, out = ask(run, skill, said, "--ask", *asks)
    assert code == 1 and MARK in out, out
    code, out = ask(run, skill, said + ". 학교 양식 올렸어요", "--ask", *asks)
    if skill == PLAN:          # 올린 양식을 다시 물으면 알린다 (r48 셋째 검토)
        assert (code == 0) == (asks[0] != "3: 양식") and (code == 0 or "올렸다고 한 파일(양식)" in out), out


def test_whole_line_says_when_other_options_change(run):  # noqa: F811
    out = ask(run, ITEM, "중2 과학 기말 대비 문제 만들어줘", "--ask", "1: 출제 범위", "2", "--use", "형성평가")[1]
    assert '"2" "3" (다른 옵션은 위 알림대로 함께 고침)' in out, out
    out = ask(run, ITEM, "중2 과학 시험 문제 내줘", "--ask", "1: 용도(형성평가·단원평가·정기시험), 출제 범위", "2", "3", "--use", "정기시험")[1]
    assert "고친 질문 전체" not in out, out          # 처음 명령과 같은 줄은 내지 않는다


@pytest.mark.parametrize("skill, said", [(SHEET, "중2 과학 교과서 pdf 올렸어요. 45~52쪽으로 학습지 만들어 주세요"), (PLAN, "중2 과학 교과서 올렸어요. 112~115쪽 내용이에요. 지도안")])
def test_told_pages_are_not_asked_again(run, skill, said):  # noqa: F811
    code, out = ask(run, skill, said, "--ask", "범위", "2", "3")
    assert code == 1 and '"범위"를 뺌' in out, out


def test_range_without_a_textbook_gives_the_whole_line(run):  # noqa: F811
    out = ask(run, SHEET, "중2 과학 학습지 만들어줘", "--ask", "범위", "2", "3")[1]
    assert '고친 질문 전체: --ask "1" "2" "3"' in out, out


def test_wide_comma_is_read(run):  # noqa: F811
    assert ask(run, SHEET, "중2 과학 학습지 만들어줘", "--ask", "1：단원·차시，2，3")[0] == 0


def test_long_shortened_line_ends_soon(run):  # noqa: F811
    start = time.time()
    ask(run, RUBRIC, "중2 국어 채점기준표", "--ask", "1", "2: " + "총점 평가 영역 수 영역별 점수 " * 100, "3", "--use", "채점기준표")
    assert time.time() - start < 2


def test_same_number_twice_is_read_together(run):  # noqa: F811
    out = ask(run, SHEET, "중2 과학 학습지 만들어줘", "--ask", "1: 단원", "1: 차시", "2", "3")[1]
    assert "두 번 씀" in out and "요청에 없는데" not in out, out


def test_year_note_names_the_option(run):  # noqa: F811
    out = run(SHEET, None, "--said", "중2 과학 학습지 만들어줘", "--ask", "1: 단원·차시", "2", "3", today=DECEMBER)[1]
    assert "--year ask" in out, out


# ── 2026-12-18 셋째 새 검토(r48 셋째)의 첫 질문 ──

@pytest.mark.parametrize("skill, said, options", [
    (SHEET, "중2 과학 학습지 2~3쪽으로, 교과서 올렸어요", ("--said-note", "쪽수: 학습지 2~3쪽으로", "--ask", "범위", "1: 단원·차시, 교과서 쪽 PDF 받음", "2", "3")),
    (SLIDES, "중2 과학 수업 PPT 15장 교사용", ("--said-note", "나눠 줄 파일: 교사용", "--ask", "1: 단원·차시", "3")),
    (SLIDES, "중2 과학 수업 PPT 15장, 제가 수업할 때만 써요", ("--ask", "1: 단원·차시", "3")),
    (COURSE, "중1 과학 1학기 진도계획, 자유학기예요", ("--ask", "1: 맡은 학급", "2", "3", "5", "6", "7", "--said-note", "정기시험 날짜와 범위: 자유학기예요")),          # 자유학기는 뜻이 갈려(“자유학기가 아닌”) 옮긴 note로 지난다 (B1 둘째 검토)
    (SHEET, "중2 과학 학습지, 한 가지로 통일해서", ("--ask", "1: 단원·차시", "2")),
    (SHEET, "중1 수학 일차방정식 형성평가지 만들어줘", ("--ask", "1: 차시", "2: 몇 쪽", "3")),
    (SHEET, "중2 과학 학습지 2장이요", ("--ask", "1: 단원·차시", "2: 유형", "3")),
    (SHEET, "중2 과학 학습지 A4 한 장", ("--ask", "1: 단원·차시", "2: 유형", "3")),
    (SHEET, "교과서 올렸어요. 중2 과학 학습지 1~2장", ("--ask", "1: 단원·차시, 교과서 쪽 PDF 받음", "2: 유형", "3")),
    (SHEET, "중2 담임인데 과학 학습지", ("--ask", "1: 학년, 단원·차시", "2", "3")),
    (SHEET, "중2 과학 다음주 단원 학습지", ("--ask", "1: 단원·차시", "2", "3")),
    (SHEET, "중2 과학 요번 단원 학습지", ("--ask", "1: 단원·차시", "2", "3")),
    (COURSE, "중2 과학 진도계획", ("--ask", "1: 학기, 반 수", "2~7")),
    (RUBRIC, "중2 과학 수행평가 채점기준표", ("--ask", "1: 과제, 성취기준", "2: 영역별 배점, 불참 학생 처리", "3", "--use", "채점기준표"))])
def test_third_review_right_questions_pass(run, skill, said, options):  # noqa: F811
    """H1, H2, H3, L2, L3, L4: 교사의 말에 맞게 줄인 질문은 지나간다."""
    code, out = ask(run, skill, said, *options)
    assert code == 0, out


def test_third_review_type_told_in_a_note_is_kept(run):  # noqa: F811
    """M1: 까닭에 적은 유형 하나만 묻는다."""
    code, out = ask(run, SHEET, "중2 과학 활동지 만들어줘", "--said-note", "유형: 활동지", "--ask", "1: 단원·차시", "2: 몇 쪽", "3")
    assert code == 0 and "유형과 분량: 활동지, 몇 쪽" in answer(out), out


@pytest.mark.parametrize("said, asks", [("중2 과학 진도계획", ("1: 학교급·학년, 학점", "2~7")), ("초5 사회 진도계획", ("1: 학기, 학점, 맡은 학급", "2,3,5,6,7", "--said-note", "정기시험 날짜와 범위: 초5 사회"))])
def test_third_review_no_credit_in_middle_or_elementary(run, said, asks):  # noqa: F811
    """M2: 초·중학교는 학점을 묻지 않고, 고친 꼴을 따르면 끝난다."""
    code, out = ask(run, COURSE, said, "--ask", *asks)
    form = re.search(r'고친 꼴: --ask "([^"]+)"', out)
    assert code == 1 and form and "학점" not in form[1], out
    assert ask(run, COURSE, said, "--ask", form[1], *asks[1:])[0] == 0


@pytest.mark.parametrize("skill, said, asks, today", [
    (COURSE, "중2 과학 2학기 진도계획 주 3시간", ("1: 맡은 학급", "2", "3", "4", "5", "6", "7"), "2026-05-12"),
    (COURSE, "중2 과학 2학기 진도계획 일주일에 3시간", ("1: 맡은 학급", "2", "3", "4", "5", "6", "7"), "2026-05-12"),
    (COURSE, "중2 과학 2학기 진도계획 3개 반 들어가요", ("1: 맡은 학급", "2~7"), "2026-05-12"),
    (PLAN, "중2 과학 지도안 3/8차시 것", ("1: 단원 또는 주제", "2", "3"), "2026-05-12"),
    (COURSE, "2027년 1학기 중2 과학 진도계획", ("1: 맡은 학급", "2~7", "--year", "ask"), "2026-12-18"),
    (SHEET, "중2 과학 학습지, 교과서 올렸어요 p.45-52", ("범위", "1: 단원·차시, 교과서 쪽 PDF 받음", "2", "3"), "2026-05-12")])
def test_third_review_values_the_teacher_gave_are_not_asked_again(run, skill, said, asks, today):  # noqa: F811
    """M3: 교사가 준 값을 다시 물으면 막는다."""
    code, out = run(skill, None, "--said", said, "--ask", *asks, today=today)
    assert code == 1 and ("이미 말" in out or "범위가 있음" in out), out


@pytest.mark.parametrize("said", ["중2 과학 수행평가 채점기준표 총점 30점", "총점 30점 중2 과학 채점기준표"])
def test_third_review_total_given_is_hinted(run, said):  # noqa: F811
    """B1: 수행평가 2번(여러 항목)의 총점은 막지 않고 알린다. 알림대로 고치면 끝난다."""
    code, out = ask(run, RUBRIC, said, "--ask", "1: 과제, 성취기준", "2", "3", "--use", "채점기준표")
    line = next(line for line in out.splitlines() if "이미 말한 것 같음(막지 않음)" in line)
    assert code == 0 and "2번의 총점은(는)" in line and '요청의 "총점 30점"' in line, out
    fixed = re.search(r'--ask "(2: [^"]+)"로 고치고 --said-note "([^"]+)"', line)
    assert ask(run, RUBRIC, said, "--ask", "1: 과제, 성취기준", fixed[1], "3", "--use", "채점기준표", "--said-note", fixed[2])[0] == 0


def test_third_review_points_out_of_a_total_are_not_the_total(run):  # noqa: F811
    code, out = ask(run, RUBRIC, "중2 과학 채점기준표, 30점 중 10점은 태도", "--ask", "1: 과제, 성취기준", "2", "3", "--use", "채점기준표")
    assert "총점)" not in out, out


@pytest.mark.parametrize("skill, said, asks", [
    (SHEET, "중2 과학 학습지 만들어줘 애들이 집중을 못해서", ("2", "3")),
    (PLAN, "중2 과학 지도안 만들어줘 내일 장학사님 오셔서 급해요", ("2", "3")),
    (SLIDES, "중2 과학 수업 PPT 만들어줘 방과후 수업용", ("2", "3", "4"))])
def test_third_review_unsure_first_item_is_told_not_blocked(run, skill, said, asks):  # noqa: F811
    """M4: 모르는 낱말이 있어 1번을 말했는지 가리지 못하면 막지 않고 알린다."""
    code, out = ask(run, skill, said, "--ask", *asks)
    assert code == 0 and "가리지 못함" in out.split("=====")[0], out


def test_third_review_unsure_note_is_not_shown_when_the_unit_is_asked(run):  # noqa: F811
    code, out = ask(run, SHEET, "중2 과학 학습지 만들어줘 애들이 집중을 못해서", "--ask", "1: 단원·차시", "2", "3")
    assert code == 0 and "가리지 못함" not in out, out


@pytest.mark.parametrize("skill, said, asks, fixed", [
    (PLAN, "중2 과학 지도안 양식 첨부했어요", ("1: 단원 또는 주제", "2", "3"), "3: 양식 받음"),
    (RUBRIC, "중2 과학 수행평가 채점기준표, 학교 양식 올렸어요", ("1: 과제, 성취기준", "2", "3", "--use", "채점기준표"), "3: 양식 받음")])
def test_third_review_sent_file_is_not_asked_again(run, skill, said, asks, fixed):  # noqa: F811
    """M5: 교사가 올렸다고 한 파일을 다시 물으면 알리고, 고친 꼴을 따르면 끝난다."""
    code, out = ask(run, skill, said, "--ask", *asks)
    assert code == 1 and f'--ask "{fixed}"' in out, out
    rest = [fixed if value == "3" else value for value in asks]
    assert ask(run, skill, said, "--ask", *rest)[0] == 0


def test_third_review_file_to_come_is_not_received(run):  # noqa: F811
    """L5: "줄게"는 아직 올리지 않은 것이다."""
    code, out = ask(run, PLAN, "중2 과학 지도안. 양식이랑 지도안 줄게", "--ask", "1: 단원 또는 주제", "2", "3: 양식 받음")
    assert code == 1 and MARK in out, out


def test_third_review_use_notes_give_one_first_form(run):  # noqa: F811
    """M6: 용도를 물으라는 알림과 말한 것을 빼라는 알림이 같은 1번 꼴을 내고, 따르면 끝난다."""
    code, out = ask(run, ITEM, "중2 과학 문제", "--use", "모름", "--ask", "1: 학년, 교과, 출제 범위", "2", "3")
    forms = set(re.findall(r'고친 꼴: --ask "(1[^"]*)"', out))
    assert code == 1 and forms == {"1: 용도, 출제 범위"}, out
    assert ask(run, ITEM, "중2 과학 문제", "--use", "모름", "--ask", "1: 용도, 출제 범위", "2", "3")[0] == 0
    out = ask(run, ITEM, "중2 과학 기말고사 문제", "--use", "모름", "--ask", "1: 용도, 출제 범위", "2", "3")[1]
    assert "함께 고침: --use 정기시험" in out, out


def test_third_review_unit_note_names_the_whole_unit(run):  # noqa: F811
    """L1: "물질의 구성 단원"은 이름 전체를 짚는다."""
    out = ask(run, SHEET, "중2 과학 물질의 구성 단원 학습지", "--ask", "1: 단원·차시", "2", "3")[1]
    assert '요청의 "물질의 구성"' in out, out


def test_third_review_examples_say_when_the_year_is_asked():
    """L6: SKILL.md 예시의 --year ask는 3~10월이면 뺀다고 적는다."""
    from pathlib import Path
    root = Path(__file__).resolve().parents[2] / "skills"
    missing = [path.parent.name for path in root.glob("*/SKILL.md") if "--year ask" in path.read_text(encoding="utf-8") and "예시에서도 뺀다" not in path.read_text(encoding="utf-8")]
    assert missing == []


# ── 2026-12-18 문구 결정(라2, 라3, 바5) ──

def test_rubric_result_asks_what_to_change_not_first():
    """바5: 채점기준표를 다 만든 답변의 질문 첫 줄은 "바꿀 값이 있으면 알려 주세요"다. 첫 질문은 그대로다."""
    source = load_source(RUBRIC)
    assert source.ask.first == "수행평가 자료를 만들기 위해 아래만 먼저 알려 주세요."


def test_rubric_result_first_line(run):  # noqa: F811
    code, out = run(RUBRIC, {"종류": "결과", "용도": "채점기준표", "본문": "내용", "질문": "2"})
    text = answer(out)
    assert code == 0 and "**바꿀 값이 있으면 알려 주세요**\n1. 점수:" in text and "아래만 먼저 알려 주세요" not in text, out
    code, out = ask(run, RUBRIC, "중2 과학 수행평가 채점기준표", "--ask", "1: 과제, 성취기준", "2", "3", "--use", "채점기준표")
    assert code == 0 and "수행평가 자료를 만들기 위해 아래만 먼저 알려 주세요." in answer(out), out


def test_points_alone_drop_the_label(run):  # noqa: F811
    """라2: 배점만 물으면 "문항 구성:" 이름표를 떼고, 문항 구성도 물으면 이름표를 둔다."""
    said = "중2 과학 단원평가 문제, 객관식 15개 서술형 3개, 서답형 없음"          # r50: 문항 수는 항목마다 옮긴다 (세 유형이 정해지면 총 문항 수도 정해진다)
    notes = ["--said-note", "선택형 문항 수: 객관식 15개", "서술형 문항 수: 서술형 3개", "서답형 문항 수: 서답형 없음"]
    out = answer(ask(run, ITEM, said, "--ask", "1: 출제 범위", "2: 배점 또는 총점", "3", "--use", "단원평가", *notes)[1])
    assert "\n2. 배점 또는 총점" in out and "문항 구성: 배점" not in out, out
    out = answer(ask(run, ITEM, "중2 과학 단원평가 문제", "--ask", "1: 출제 범위", "2", "3", "--use", "단원평가")[1])
    assert "\n2. 문항 구성: 총 ○문항" in out, out


@pytest.mark.parametrize("said, kind", [("중2 과학 활동지 만들어줘", "활동지"), ("중2 과학 형성평가 학습지", "형성평가"), ("중2 과학 복습 학습지", "복습")])
def test_told_type_is_filled_under_the_fixed_label(run, said, kind):  # noqa: F811
    """라3: 이름표는 늘 "유형과 분량"이고, 교사가 말한 유형은 채워서 보인다."""
    code, out = ask(run, SHEET, said, "--ask", "1: 단원·차시", "2: 몇 쪽", "3")
    assert code == 0 and f"\n2. 유형과 분량: {kind}, 몇 쪽" in answer(out), out

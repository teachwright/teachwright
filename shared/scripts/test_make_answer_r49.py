"""2026-12-18 r48 확인에서 나온 것(r49). 시험 이름의 번호는 reports/r48-all-issues.md의 바125~바127이다.

막힌 것만 보지 않고, 알림의 고친 꼴을 그대로 따랐을 때 끝나는지도 본다."""

import re
import shlex

import pytest

from test_make_answer import answer, run  # noqa: F401  (run은 pytest 도구)

ITEM, RUBRIC, UNIT, COURSE = "assessment-items", "rubric", "unit-design", "course-plan"


def ask(run, skill, said, *options):  # noqa: F811
    return run(skill, None, "--said", said, *options)


def fixed_command(out: str) -> list[str]:
    """알림의 "고친 질문 전체" 꼴."""
    line = re.search(r"고친 질문 전체: --ask (.+?) \(다른 옵션은", out)
    assert line, out
    return re.findall(r'"([^"]*)"', line[1])


SLOT = "요청에서 글자 그대로 옮긴 말"


def quote_command(out: str, quote: str = "") -> list[str]:
    """알림의 "이미 말했으면 쓸 명령". r50(바129)에서 뜻을 바꿈: 도구가 요청에서 항목의 표지가 든 조각을 골라 항목마다 note로 싣고 남은 항목은 묻는다.
    요청에 표지가 든 항목이 없으면 그 줄이 없으므로 고친 질문 전체를 따른다. quote(r49의 자리 채우기 값)는 더 쓰지 않는다."""
    line = re.search(r"이미 말했으면 쓸 명령: (--ask .+?) \(다른 옵션은", out)
    return shlex.split(line[1]) if line else ["--ask", *fixed_command(out)]


def part_missed(out: str, number: int, name: str) -> bool:
    """said_part 알림에 그 번호의 그 항목이 있는가."""
    return any(name in line for line in re.findall(rf"(?m)^- {number}번의 (.+?)을\(를\) 묻지 않음", out))


# 바125: 번호의 항목 하나만 말하고 번호를 통째로 빼면 나머지 항목을 아무도 묻지 않는다
@pytest.mark.parametrize("skill, said, asks, use, missed", [
    (ITEM, "중3 과학 수업 끝나고 볼 쪽지시험 10문제 정도 만들어 줘", ("1: 출제 범위",), "형성평가", "배점 또는 총점"),
    (ITEM, "중2 국어 기말고사 25문항 만들어 줘", ("1: 출제 범위", "3"), "정기시험", "선택형"),
    (ITEM, "중1 수학 형성평가 10문항, 정수와 유리수 단원", ("1: 출제 범위",), "형성평가", "서술형"),
    (RUBRIC, "중1 과학 실험 보고서 수행평가 채점기준표, 총점 20점", ("1: 성취기준", "3"), "채점기준표", "평가 영역 수"),
    (UNIT, "중2 수학 '일차함수' 단원 14차시짜리 단원 설계해 줘", ("3",), None, "한 학기 차시 기준"),
    (COURSE, "고1 공통수학1 1학기 4학점 3개 반 진도표. 중간고사 범위는 2단원까지", ("2", "3", "5", "6", "7"), None, "4번의 날짜"),
    (COURSE, "고1 공통수학1 1학기 4학점 3개 반 진도표. 수행평가는 보고서", ("2", "3", "4", "5", "7"), None, "6번의 시기"),
    (COURSE, "고1 공통수학1 1학기 4학점 3개 반 진도표. 안전교육은 5월에 해요", ("2", "3", "4", "6", "7"), None, "5번의 시간")])
def test_b125_one_part_does_not_answer_the_whole_number(run, skill, said, asks, use, missed):  # noqa: F811
    use_option = ("--use", use) if use else ()
    code, out = ask(run, skill, said, "--ask", *asks, *use_option)
    number, name = re.match(r"(?:(\d)번의 )?(.+)", missed).groups()
    assert code == 1 and part_missed(out, int(number or 2), name), out
    code, again = ask(run, skill, said, "--ask", *fixed_command(out), *use_option)
    assert code == 0, again
    code, again = ask(run, skill, said, *quote_command(out, said), *use_option)          # 교사가 말한 것이라고 요청 전체를 옮기면 지나간다
    assert code == 0, again


# 번호의 항목을 모두 말했거나 그 일이 없다고 했어도, 번호를 빼려면 그 말을 글자 그대로 옮겨야 한다 (B1. 도구는 낱말로 짐작하지 않는다)
@pytest.mark.parametrize("skill, said, asks, use", [
    (ITEM, "중3 과학 형성평가 10문항, 선택형 8개 서술형 2개, 문항당 10점, 물질의 구성 단원", ("1: 출제 범위",), "형성평가"),
    (UNIT, "중2 수학 '일차함수' 단원 14차시짜리, 이 과목은 주당 4시간이에요", ("3",), None),
    (COURSE, "고1 공통수학1 1학기 4학점 3개 반 진도표. 수행평가는 없어요", ("2", "3", "4", "5", "7"), None),
    (COURSE, "고1 공통수학1 1학기 4학점 3개 반 진도표. 배정된 교육은 없어요", ("2", "3", "4", "6", "7"), None),
    (COURSE, "고1 공통수학1 1학기 4학점 3개 반 진도표. 중간고사는 4월 넷째 주, 범위는 2단원까지", ("2", "3", "5", "6", "7"), None),
    (COURSE, "고1 공통수학1 1학기 4학점 3개 반 교과평가계획. 기말고사는 7월, 3단원은 시험 범위에 없어요", ("2", "3", "5", "6", "7"), None)])
def test_b125_whole_number_told_may_be_left_out(run, skill, said, asks, use):  # noqa: F811
    use_option = ("--use", use) if use else ()
    code, out = ask(run, skill, said, "--ask", *asks, *use_option)
    assert code == 1 and "묻지 않음" in out, out
    told = said.split(". ", 1)[-1].split(", ", 1)[-1] if skill == COURSE else said
    code, again = ask(run, skill, said, *quote_command(out, told), *use_option)
    assert code == 0, again


# 바125: 고친 꼴은 번호를 통째로 묻는다. 말한 항목을 빼려면 요청을 옮긴다 (B1, 한 번 고치면 끝난다)
@pytest.mark.parametrize("said, asks, number, quote", [
    ("중3 음악 2학기 진도 계획, 2개 반. 수행평가는 가창이랑 기악", ("2", "3", "4", "5", "7"), "6", "수행평가는 가창이랑 기악"),
    ("고1 공통수학1 1학기 4학점 3개 반 진도표. 중간고사 범위는 2단원까지", ("2", "3", "5", "6", "7"), "4", "중간고사 범위는 2단원까지")])
def test_b125_fixed_form_drops_only_what_was_said(run, said, asks, number, quote):  # noqa: F811
    code, out = ask(run, COURSE, said, "--ask", *asks)
    assert code == 1 and f'고친 꼴: --ask "{number}"' in out, out
    code, again = ask(run, COURSE, said, "--ask", *fixed_command(out))
    assert code == 0, again
    code, again = ask(run, COURSE, said, *quote_command(out, quote))
    assert code == 0, again


def test_b125_high_school_credits_tell_the_term_hours(run):  # noqa: F811
    said = "고2 문학 고전 소설 단원 설계. 4학점이고 단원은 9차시"
    code, out = ask(run, UNIT, said, "--ask", "3")
    assert code == 1 and part_missed(out, 2, "단원 차시 수"), out
    code, out = ask(run, UNIT, said, *quote_command(out, "4학점이고 단원은 9차시"))
    assert code == 0, out


# 바127: 점수 없이 단계 이름만 쓰는 초등 표에는 배점 안내를 붙이지 않는다
LINE = "배점과 기본점수는 학교 학업성적관리규정과 교과협의회 결정에 맞는지 확인해 주세요."
STAGE_TABLE = "| 요소 | 잘함 | 보통 | 노력 요함 |\n|---|---|---|---|\n| 줄넘기 | 30번 넘음 | 20번 넘음 | 10번 넘음 |"
SCORE_TABLE = "| 요소 | 상(10점) | 중(7점) | 하(4점) |\n|---|---|---|---|\n| 줄넘기 | 30번 넘음 | 20번 넘음 | 10번 넘음 |"


@pytest.mark.parametrize("body, defaults, shown", [
    (STAGE_TABLE, "- 단계: 잘함 / 보통 / 노력 요함, 점수 없음", False),
    (STAGE_TABLE, "- 총점: 점수 없음, 단계 이름으로 기록\n- 평가 요소: 3개", False),
    (STAGE_TABLE, "- 단계 이름: 잘함 / 보통 / 노력 요함", True),          # 점수가 없다고 밝히지 않았으면 붙인다 (r49 셋째 검토)
    (STAGE_TABLE, "- 잘함은 3, 보통은 2, 노력 요함은 1로 셉니다", True),
    (STAGE_TABLE, "- 3: 잘함, 2: 보통, 1: 노력 요함", True),
    (SCORE_TABLE, "- 총점 10점", True),
    (STAGE_TABLE, "- 총점 20점", True),
    ("표", "", True)])
def test_b127_rubric_line_only_with_scores(run, body, defaults, shown):  # noqa: F811
    sections = {"종류": "결과", "본문": body, "용도": "채점기준표", "확인 필요": "- 날짜", **({"기본값": defaults} if defaults else {})}
    code, out = run(RUBRIC, sections)
    assert code == 0 and (LINE in answer(out)) == shown, out


# 바125 새 검토(r49): 단서가 넓어 새 검사가 일하지 못하던 꼴. 고친 꼴은 빠진 항목만 묻는다
B = "고1 공통수학1 1학기 4학점 3개 반"


@pytest.mark.parametrize("skill, said, asks, use, missed", [
    (COURSE, f"{B} 진도 계획. 기말고사는 7월 첫째 주", ("2", "3", "5", "6", "7"), None, "4번의 날짜, 범위"),
    (COURSE, f"{B} 진도표. 수행평가는 5월에 해요", ("2", "3", "4", "5", "7"), None, "6번의 과제"),
    (COURSE, f"{B} 진도표. 수행평가는 2번 봐요", ("2", "3", "4", "5", "7"), None, "6번의 과제"),
    (COURSE, f"{B} 진도표. 중간고사 없이 기말만 봐요", ("2", "3", "5", "6", "7"), None, "4번의 날짜"),
    (COURSE, f"{B} 진도표. 3월부터 주 4시간. 성교육도 배정됐어요", ("2", "4", "6", "7"), None, "5번의"),
    (RUBRIC, "중1 과학 실험 보고서 수행평가 채점기준표, 총점 20점, 영역 3개, 영역별 배점 같게. 학생 안내용으로도 쓸게요", ("1: 성취기준", "3"), "채점기준표", "참여하지 않은 학생")])
def test_b125_review_narrow_hints(run, skill, said, asks, use, missed):  # noqa: F811
    use_option = ("--use", use) if use else ()
    code, out = ask(run, skill, said, "--ask", *asks, *use_option)
    assert code == 1 and (missed is None or missed in out), out
    code, out = ask(run, skill, said, "--ask", *fixed_command(out), *use_option)
    assert code == 0, out


@pytest.mark.parametrize("said, quote", [
    ("중3 과학 수업 끝나고 볼 쪽지시험 10문제 정도 만들어 줘", "쪽지시험 10문제 정도"),
    ("중3 과학 쪽지시험 10문제, 100점 만점", "10문제, 100점 만점"),
    ("중3 과학 쪽지시험 10문제 내 주세요. 배점은 교과협의회에서 정해요", "배점은 교과협의회에서 정해요")])
def test_b125_review_fixed_form_asks_only_what_is_missing(run, said, quote):  # noqa: F811
    """B1: 고친 꼴은 번호 전체를 묻는다 (낱말로 "말한 항목"을 짐작해 지우지 않는다). 말한 항목이 있으면 요청을 옮긴다."""
    code, out = ask(run, ITEM, said, "--ask", "1: 출제 범위", "--use", "형성평가")
    fixed = fixed_command(out)
    assert code == 1 and "2" in fixed, out
    code, again = ask(run, ITEM, said, "--ask", *fixed, "--use", "형성평가")
    assert code == 0, again
    code, again = ask(run, ITEM, said, *quote_command(out, quote), "--use", "형성평가")
    assert code == 0, again


def test_b127_review_bare_number_scores_keep_the_line(run):  # noqa: F811
    body = "| 요소 | 매우 잘함(5) | 잘함(4) | 노력 요함(2) |\n|---|---|---|---|\n| 실험 | 가 | 나 | 다 |"
    code, out = run(RUBRIC, {"종류": "결과", "본문": body, "용도": "채점기준표", "확인 필요": "- 날짜", "기본값": "- 영역별 최고 5, 4개 영역 합 20"})
    assert code == 0 and LINE in answer(out), out


# r49 둘째 검토: 단서는 그 일과 같은 마디에 있을 때만 말한 것으로 본다. 못 찾으면 막되 --said-note 길을 늘 보인다
NO6, NO4, NO5 = ("2", "3", "4", "5", "7"), ("2", "3", "5", "6", "7"), ("2", "3", "4", "6", "7")


@pytest.mark.parametrize("said, asks", [
    ("수행평가는 5월 둘째 주에 해요", NO6), ("수행평가는 5월에 볼게요", NO6), ("수행평가는 중간고사 뒤에 봐요", NO6),
    ("수행평가는 방학 전에 해요", NO6), ("수행평가는 넣어 주세요", NO6),
    ("안전교육은 없고 성교육만 배정됐어요", NO5), ("논술형 수행평가는 없고 발표 수행평가만 해요", NO6),
    ("3월부터 시작해요. 기말고사는 7월 첫째 주", NO4), ("3월 2일 개학이에요. 중간고사 범위는 2단원까지", NO4)])
def test_r49_second_review_far_words_do_not_answer(run, said, asks):  # noqa: F811
    code, out = ask(run, COURSE, f"{B} 진도표. {said}", "--ask", *asks)
    assert code == 1 and "--said-note" in out, out
    code, out = ask(run, COURSE, f"{B} 진도표. {said}", "--ask", *fixed_command(out))
    assert code == 0, out


def test_r49_second_review_subject_number_is_not_a_time(run):  # noqa: F811
    code, out = ask(run, COURSE, "고1 공통수학1 주당 4시간 1학기 4학점 3개 반 진도표. 수행평가는 보고서", "--ask", "2", "4", "5", "7")
    assert code == 1 and part_missed(out, 6, "시기"), out


@pytest.mark.parametrize("said, asks", [
    ("수행평가는 없습니다", NO6), ("배정된 교육은 없습니다", NO5), ("정기시험은 없습니다", NO4), ("수행평가는 하지 않아요", NO6),
    ("수행평가는 UCC 제작이고 6월 2주에 해요", NO6), ("독서 감상문 수행평가는 5월에 해요", NO6)])
def test_r49_second_review_said_forms_pass(run, said, asks):  # noqa: F811
    """B1: 확실히 말한 꼴도 낱말로 받지 않고, 요청을 옮긴 --said-note로 지나간다."""
    code, out = ask(run, COURSE, f"{B} 진도표. {said}", "--ask", *asks)
    assert code == 1, out
    code, out = ask(run, COURSE, f"{B} 진도표. {said}", *quote_command(out, said))
    assert code == 0, out


def test_r49_second_review_file_word_is_not_a_time(run):  # noqa: F811
    code, out = ask(run, COURSE, f"{B} 진도표. 수행평가는 보고서", "--ask", "2", "3", "4", "5", "6: 수행평가 과제 이름", "7")
    assert code == 1 and "시기" in out, out


@pytest.mark.parametrize("skill, said, asks, use", [
    (UNIT, "중2 수학 '일차함수' 단원 설계해 줘. 주당 4시간이에요", ("3",), None),
    (ITEM, "중2 과학 2개 단원 형성평가, 객관식으로, 각 5점", ("1: 출제 범위",), "형성평가"),
    (ITEM, "고2 생명과학 선택과목 형성평가 10문항, 각 10점", ("1: 출제 범위",), "형성평가")])
def test_r49_second_review_old_broad_hints(run, skill, said, asks, use):  # noqa: F811
    use_option = ("--use", use) if use else ()
    code, out = ask(run, skill, said, "--ask", *asks, *use_option)
    assert code == 1 and "2번의" in out, out


@pytest.mark.parametrize("body, defaults", [
    (STAGE_TABLE + "\n| 점수 | 5 | 3 | 1 |", "- 단계 이름"),
    (STAGE_TABLE, "- 단계별 점수: 잘함 3, 보통 2, 노력 요함 1"),
    ("| 요소 | 잘함 3 | 보통 2 | 노력 요함 1 |\n|---|---|---|---|\n| 줄넘기 | 가 | 나 | 다 |", "- 단계 이름"),
    (STAGE_TABLE, "- 등급 환산: 잘함 100, 보통 90, 노력 요함 80")])
def test_r49_second_review_scores_without_jeom_keep_the_line(run, body, defaults):  # noqa: F811
    code, out = run(RUBRIC, {"종류": "결과", "본문": body, "용도": "채점기준표", "확인 필요": "- 날짜", "기본값": defaults})
    assert code == 0 and LINE in answer(out), out


# r49 셋째 검토: 확실한 꼴만 "말함"으로 보고, 못 찾으면 막는다 (r50: 번호 이름 --said-note로는 지나지 못한다)
def test_r49_third_review_partial_number_can_pass_with_the_number_note(run):  # noqa: F811
    said = f"{B} 진도표. 기말고사는 종강 직전 주예요"
    asks = ("2", "3", "4: 정기시험 범위 (정했으면)", "5", "6", "7")
    code, out = ask(run, COURSE, said, "--ask", *asks)
    assert code == 1 and "4번의 날짜" in out, out
    # r50(바129)에서 뜻을 바꿈: "종강 직전 주"는 한 시험의 때뿐이라 날짜 표지(두 시험의 월·일·주)가 없다. 번호 이름의 note는 받지 않고, 날짜를 묻는다
    code, again = ask(run, COURSE, said, "--ask", *asks, "--said-note", "정기시험 날짜와 범위: 기말고사는 종강 직전 주예요")
    assert code == 1 and '"정기시험 날짜와 범위: …"를 받지 않음' in again, again
    assert ask(run, COURSE, said, "--ask", *fixed_command(out))[0] == 0


@pytest.mark.parametrize("said, asks", [
    ("수행평가는 없다가 올해 생겼어요", NO6), ("수행평가는 안 하면 안 돼서 6월에 해요", NO6), ("수행평가 안 하는 주는 없어요", NO6),
    ("수행평가는 교과협의회에서 정해요", NO6), ("수행평가는 반드시 넣어주세요", NO6), ("수행평가는 자주 봐요", NO6), ("수행평가는 유월에 해요", NO6),
    ("3월 2일 개학이고 중간고사 범위는 2단원까지", NO4), ("3월부터 주 4시간이고 성교육도 배정됐어요", NO5),
    ("수행평가도 넣어서 만들어 주세요", NO6), ("수행평가는 넣어야 해요", NO6)])
def test_r49_third_review_unsure_words_ask(run, said, asks):  # noqa: F811
    code, out = ask(run, COURSE, f"{B} 진도표. {said}", "--ask", *asks)
    assert code == 1 and "--said-note" in out, out


@pytest.mark.parametrize("said, asks", [
    ("고1 공통수학1 1학기 4학점 3개 반, 수행평가는 없어요, 진도표 만들어 주세요", NO6),
    ("고1 공통수학1 1학기 4학점 3개 반, 배정된 교육은 없어요, 진도표 만들어 주세요", NO5),
    ("고1 공통수학1 1학기 4학점 3개 반, 정기고사는 없습니다, 진도표 만들어 주세요", NO4)])
def test_r49_third_review_none_before_a_request_passes(run, said, asks):  # noqa: F811
    code, out = ask(run, COURSE, said, "--ask", *asks)
    assert code == 1, out
    code, out = ask(run, COURSE, said, *quote_command(out, said.split(", ")[1]))
    assert code == 0, out


@pytest.mark.parametrize("skill, said, asks, use", [
    (UNIT, "중2 수학 '일차함수' 단원 설계해 줘. 주당 시수는 4시간이에요", ("3",), None),
    (UNIT, "중2 수학 '일차함수' 단원 설계해 줘. 한 학기 68시간이에요", ("3",), None),
    (ITEM, "고3 진로선택 물리학Ⅱ 형성평가 10문항, 각 10점", ("1: 출제 범위",), "형성평가"),
    (ITEM, "중3 국어 논술 수업 형성평가 10문항, 각 10점", ("1: 출제 범위",), "형성평가"),
    (ITEM, "중2 과학 2개 대단원 형성평가, 객관식으로, 각 5점", ("1: 출제 범위",), "형성평가")])
def test_r49_third_review_neighbour_hints_ask(run, skill, said, asks, use):  # noqa: F811
    use_option = ("--use", use) if use else ()
    code, out = ask(run, skill, said, "--ask", *asks, *use_option)
    assert code == 1 and "2번의" in out, out

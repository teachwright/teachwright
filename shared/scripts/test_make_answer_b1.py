"""r49 B1 (main 결정 2026-12-18): 여러 항목 번호는 요청의 낱말로 "교사가 말함"을 짐작해 막지도 풀지도 않는다.

- 묻지 않은 항목이 있으면 늘 막는다 (said_part). 지나는 길은 둘뿐이다: 번호를 다 묻거나, 요청을 글자 그대로 옮긴 --said-note.
- 도구는 --said-note의 까닭이 요청(--said)에 글자 그대로 있는지 본다 (said_quote). 지어낸 인용은 막는다.
- 이미 말한 것 같은 항목은 막지 않고 알린다 (said_told_hint). 알림은 도구 출력에만 나오고 완성본에는 들어가지 않는다.

이름과 요청은 모두 지어낸 것이다."""

import itertools
import re
import shlex

import pytest

from answer_items import PAREN, shape_of
from answer_parts import ITEMS
from answer_said import _PART_HINT
from answer_sources import load_source
from test_make_answer import answer, run  # noqa: F401  (run은 pytest 도구)

ITEM, RUBRIC, UNIT, COURSE = "assessment-items", "rubric", "unit-design", "course-plan"
B = "고1 공통수학1 1학기 4학점 3개 반"
SLOT = "요청에서 글자 그대로 옮긴 말"
MADE_UP = "교사가 이미 정했어요"
AGREED = "나머지는 교과협의회 안대로 해 주세요"          # 요청에서 옮길 수 있는 말
BASE = {   # 스킬: (요청, 다른 번호의 질문, 옵션, 요청에서 옮길 수 있는 말)
    ITEM: (f"중3 과학 형성평가 문제 만들어 줘. {AGREED}", ["1: 출제 범위"], ["--use", "형성평가"], "교과협의회 안대로"),
    RUBRIC: (f"중1 과학 실험 보고서 수행평가 채점기준표. {AGREED}", ["1: 성취기준", "3"], ["--use", "채점기준표"], "교과협의회 안대로"),
    UNIT: (f"중2 수학 '일차함수' 단원 설계해 줘. {AGREED}", ["3"], [], "교과협의회 안대로"),
    COURSE: (f"{B} 진도표. {AGREED}", ["2", "3", "4", "5", "6", "7"], [], "교과협의회 안대로")}
IMPLIED = [   # AI의 질문 한 항목이 다른 항목을 함께 묻는 꼴: (스킬, 물은 항목들, 함께 물은 항목들)
    (ITEM, {"선택형 ○문항(○지선다)", "서답형 ○문항", "서술형 ○문항"}, {"총 ○문항"}),          # 세 유형의 수를 더하면 총 문항 수
    (RUBRIC, {"영역별 점수"}, {"총점", "평가 영역 수"})]          # 영역별 점수를 정하면 그 합과 영역 수도 정해진다


def covered(skill: str, kept: tuple[str, ...]) -> set[str]:
    have = set(kept)
    for place, asked, more in IMPLIED:
        have |= more if place == skill and asked <= have else set()
    return have


def ask(run, skill, said, *options):  # noqa: F811
    return run(skill, None, "--said", said, *options)


def bare(part: str) -> str:
    return PAREN.sub("", part).strip()


def fixed_command(out: str) -> list[str]:
    line = re.search(r"고친 질문 전체: --ask (.+?) \(다른 옵션은", out)
    assert line, out
    return re.findall(r'"([^"]*)"', line[1])


def quote_command(out: str, quote: str) -> list[str]:
    line = re.search(r"이미 말했으면 쓸 명령: (.+?) \(자리에는", out)
    assert line, out
    return [part.replace(SLOT, quote) for part in shlex.split(line[1])]


def combos():
    """여러 항목 번호마다, 묻는 항목의 모든 부분 조합 (번호를 통째로 뺀 것 포함, 다 물은 것 제외)."""
    for skill, number in _PART_HINT:
        names = [part.strip() for part in shape_of(load_source(skill).ask.items[number - 1]).parts[::2]]
        for size in range(len(names)):
            for kept in itertools.combinations(names, size):
                yield skill, number, kept


def asks_with(skill: str, number: int, kept: tuple[str, ...]) -> list[str]:
    """그 번호만 kept 항목으로 묻고 나머지 번호는 통째로 묻는 --ask 값."""
    shape = shape_of(load_source(skill).ask.items[number - 1])
    mine = [f"{number}: {shape.shared}{', '.join(bare(part) for part in kept)}"] if kept else []
    rest = [line for line in BASE[skill][1] if re.match(r"\d+", line)[0] != str(number)]
    return sorted([*rest, *mine], key=lambda line: int(re.match(r"\d+", line)[0]))


@pytest.mark.parametrize("skill, number, kept", list(combos()))
def test_every_way_to_leave_a_part_out_is_blocked_and_both_ways_out_end_it(run, skill, number, kept):  # noqa: F811
    said, _, options, quote = BASE[skill]
    names = [part.strip() for part in shape_of(load_source(skill).ask.items[number - 1]).parts[::2]]
    code, out = ask(run, skill, said, "--ask", *asks_with(skill, number, kept), *options)
    if covered(skill, kept) >= set(names):          # 함께 물은 꼴이면 지나간다
        assert code == 0, out
        return
    assert code == 1 and re.search(rf"(?m)^- {number}번의 .+을\(를\) 묻지 않음", out), out
    # 길 1: 고친 질문 전체를 따르면 끝나고, 그 번호의 항목이 하나도 빠지지 않는다
    code, done = ask(run, skill, said, "--ask", *fixed_command(out), *options)
    assert code == 0 and [name for name in map(bare, names) if name not in answer(done)] == [], done
    # 길 2 (r50 바129에서 뜻을 바꿈): 요청의 "교과협의회 안대로"에는 항목의 표지가 없으므로 쓸 명령이 없고, 번호 이름으로 옮긴 note는 받지 않는다
    assert "이미 말했으면 쓸 명령" not in out, out
    whole = re.split(r"[:(—]", load_source(skill).ask.items[number - 1])[0].strip().rstrip("?")
    code, wrong = ask(run, skill, said, "--ask", *asks_with(skill, number, kept), *options, "--said-note", f"{whole}: {quote}")
    assert code == 1 and f'"{whole}: …"를 받지 않음' in wrong, wrong


@pytest.mark.parametrize("skill", list(BASE))
def test_too_short_a_quote_is_not_proof(run, skill):  # noqa: F811
    """r50: 항목 이름의 note도 네 글자가 안 되면 받지 않는다."""
    said, _, options, _ = BASE[skill]
    number = next(number for place, number in _PART_HINT if place == skill)
    name = ITEMS[(skill, number)][0][0]
    code, out = ask(run, skill, said, "--ask", *asks_with(skill, number, ()), *options, "--said-note", f"{name}: {said[:3]}")
    assert code == 1 and f'"{name}: …"를 받지 않음: 요청을 글자 그대로 옮긴 말이 아님' in out, out


# 넷째 검토(r49)의 높음 4·중간 5: 낱말이 우연히 맞아 잘못 통과하던 꼴. B1에서는 모두 막힌다
FOURTH = [
    ("높음1", COURSE, f"{B} 진도표. 1학기 중간고사 범위는 2단원까지", ("2", "3", "5", "6", "7"), (), 4),
    ("높음1 학기말", COURSE, f"{B} 진도표. 학기말고사 범위는 3단원까지", ("2", "3", "5", "6", "7"), (), 4),
    ("높음2", UNIT, "중2 수학 2학기 '일차함수' 단원 14차시짜리 단원 설계해 줘", ("3",), (), 2),
    ("높음3", ITEM, "고1 공통수학1 문제 만들어 줘. 다항식 단원, 객관식으로, 100점 만점", ("1: 용도", "3"), ("--use", "모름"), 2),
    ("높음4 가", COURSE, f"{B} 진도표. 논술형 수행평가는 없어요. 발표 수행평가만 해요", ("2", "3", "4", "5", "7"), (), 6),
    ("높음4 나", COURSE, f"{B} 진도표. 1차 지필고사는 안 봐요. 2차 지필고사만 봐요", ("2", "3", "5", "6", "7"), (), 4),
    ("높음4 다", COURSE, f"{B} 진도표. 5월 시험은 없어요. 기말고사만 봐요", ("2", "3", "5", "6", "7"), (), 4),
    ("중간1", COURSE, f"{B} 진도표. 기말고사는 7월 1~3일이에요", ("2", "3", "5", "6", "7"), (), 4),
    ("중간2 가", COURSE, f"{B} 진도표. 수행평가는 보고서, 중간고사는 4월 넷째 주 범위는 2단원까지", ("2", "3", "5", "7"), (), 6),
    ("중간2 나", COURSE, f"{B} 진도표. 안전교육은 5월에 하고 수업은 주당 4시간이에요", ("2", "4", "6", "7"), (), 5),
    ("중간3", COURSE, "고2 영어 발표와 토론 1학기 4학점 2개 반 진도표. 영어 발표와 토론 수행평가는 5월에 해요", ("2", "3", "4", "5", "7"), (), 6),
    ("중간4", RUBRIC, "중1 수학 '수와 연산' 영역 실험 보고서 수행평가 채점기준표, 총점 20점, 미제출은 0점", ("1: 성취기준", "3"), ("--use", "채점기준표"), 2),
    ("중간5", UNIT, "중2 수학 '일차함수' 단원 설계해 줘. 1차시는 도입 활동으로, 주당 4시간이에요", ("3",), (), 2)]


@pytest.mark.parametrize("name, skill, said, asks, options, number", FOURTH, ids=[case[0] for case in FOURTH])
def test_fourth_review_lucky_words_are_all_blocked(run, name, skill, said, asks, options, number):  # noqa: F811
    code, out = ask(run, skill, said, "--ask", *asks, *options)
    assert code == 1 and re.search(rf"(?m)^- {number}번의 .+을\(를\) 묻지 않음", out), out
    code, out = ask(run, skill, said, "--ask", *fixed_command(out), *options)
    assert code == 0, out


# 막지 않는 알림 (B1 조건 2): PASS와 FIX 모두 도구 출력에 나오고 완성본에는 들어가지 않는다
TOTAL = "중2 국어 발표 수행평가 채점기준표, 총점 20점이고 3개 영역"


def hint_lines(out: str) -> list[str]:
    return [line for line in out.splitlines() if "이미 말한 것 같음(막지 않음)" in line]


def test_hint_is_in_the_pass_output_but_not_in_the_answer(run):  # noqa: F811
    code, out = ask(run, RUBRIC, TOTAL, "--ask", "1: 성취기준", "2", "3", "--use", "채점기준표")
    lines = hint_lines(out)
    assert code == 0 and len(lines) == 1 and lines[0].startswith("알림 (답변에는 넣지 않음): "), out
    assert "이미 말한 것 같음" not in answer(out) and "--said-note" not in answer(out), answer(out)
    assert out.index(lines[0]) < out.index("===== 완성본 시작 =====")


def test_hint_is_in_the_fix_output_too(run):  # noqa: F811
    code, out = ask(run, RUBRIC, TOTAL, "--ask", "1: 성취기준", "2", "3", "--use", "평가계획")
    assert code == 1 and len(hint_lines(out)) == 1 and "완성본 시작" not in out, out


def test_hint_names_the_number_the_parts_the_words_and_the_way_out(run):  # noqa: F811
    code, out = ask(run, RUBRIC, TOTAL, "--ask", "1: 성취기준", "2", "3", "--use", "채점기준표")
    line = hint_lines(out)[0]
    assert "2번의 총점, 평가 영역 수은(는) 요청의 " in line and "로 보아 교사가 이미 말한 것 같음(막지 않음)" in line, line          # r50: 항목마다의 note
    assert '맞으면 --ask "2: 점수: 영역별 점수' in line and '--said-note "총점: ' in line and '--said-note "평가 영역 수: ' in line and "아니면 그대로 둠" in line, line


def test_hint_comes_from_a_question_draft_too(run):  # noqa: F811
    sections = {"종류": "질문", "질문": "1: 성취기준\n2\n3", "용도": "채점기준표", "요청": TOTAL}
    code, out = run(RUBRIC, sections)
    assert len(hint_lines(out)) == 1 and (code == 1 or "이미 말한 것 같음" not in answer(out)), out


def test_hint_is_not_given_for_a_number_that_is_not_many_parts(run):  # noqa: F811
    """여러 항목이 아닌 번호는 B1 전처럼 막는다 (said_again)."""
    code, out = ask(run, "class-slides", "중1 사회 '지도 읽기' 2차시 수업 PPT 15장", "--ask", "2", "3", "4")
    assert code == 1 and "이미 말함" in out and hint_lines(out) == [], out


# B1 측정에서 나온 빠뜨림: 한 가지만 맡긴 말, 파일·다른 자료를 말한 요청에서도 여러 항목 번호는 본다
@pytest.mark.parametrize("skill, said, asks, options, number", [
    (RUBRIC, "중1 국어 책 소개하기 수행 100점 만점 채점기준표, 영역은 알아서", ("1: 과제, 성취기준", "3"), ("--use", "채점기준표"), 2),
    (RUBRIC, "고1 한국사 역사 신문 만들기 수행평가 기준 좀 짜 줘", ("1: 과제, 성취기준", "3"), ("--use", "채점기준표"), 2),
    (ITEM, "고3 생윤 수능 스타일 문제 5개만", ("1: 교과, 용도, 출제 범위", "3"), ("--use", "모름"), 2),
    (UNIT, "고2 물리학 역학과 에너지 이해중심교육과정 단원 설계", ("1: 단원명", "3"), (), 2),
    (COURSE, "1학기 진도표 만들어 줘. 중2 수학이고 학사일정은 올렸어", ("1: 과목, 맡은 학급", "2: 학사일정 받음", "3", "5", "6", "7"), (), 4)])
def test_other_words_do_not_hide_a_left_out_number(run, skill, said, asks, options, number):  # noqa: F811
    code, out = ask(run, skill, said, "--ask", *asks, *options)
    assert code == 1 and re.search(rf"(?m)^- {number}번의 .+을\(를\) 묻지 않음", out), out


@pytest.mark.parametrize("said", ["중1 국어 책 소개 채점기준표. 나머지는 알아서", "중1 국어 책 소개 채점기준표. 나머지는 알아서 해 주세요", "중1 국어 책 소개 채점기준표. 질문 없이", "중1 국어 책 소개 채점기준표. 전부 알아서 해 줘"])
def test_everything_handed_over_needs_no_question(run, said):  # noqa: F811
    """통째로 맡긴 말도 짐작하지 않는다 (넷째 검토: "배점은 꼭 확인 부탁드려요. 나머지는 알아서", "글꼴은 신경 안 써요. 전부 알아서"가 새었다).
    r50(바129)에서 뜻을 바꿈: 맡긴 말에는 항목의 표지가 없으므로 note로도 지나지 못하고, 고친 질문 전체를 따라 묻는다."""
    code, out = ask(run, RUBRIC, said, "--ask", "1: 과제, 성취기준", "3", "--use", "채점기준표")
    assert code == 1 and "2번의" in out, out
    quote = said.split(". ", 1)[1]
    code, again = ask(run, RUBRIC, said, "--ask", "1: 과제, 성취기준", "3", "--use", "채점기준표", "--said-note", f"점수: {quote}")
    assert code == 1 and '"점수: …"를 받지 않음' in again, again
    assert ask(run, RUBRIC, said, "--ask", *fixed_command(out), "--use", "채점기준표")[0] == 0


@pytest.mark.parametrize("said, quote", [("중1 국어 책 소개 채점기준표, 알아서 해 줘", "알아서 해 줘"), ("중1 국어 책 소개 채점기준표, 질문 없이", "채점기준표, 질문 없이"), ("중1 국어 책 소개 채점기준표, 나머지는 알아서 해 주세요", "나머지는 알아서 해 주세요"), ("영역이랑 배점, 알아서 해 주세요. 중1 국어 책 소개 채점기준표", "영역이랑 배점, 알아서 해 주세요")])
def test_handing_over_with_no_clear_scope_needs_the_quote(run, said, quote):  # noqa: F811
    """"알아서 해 줘"만으로는 무엇을 맡겼는지 글자로 알 수 없다 ("영역이랑 배점, 알아서"와 같은 꼴). 막는다 (r49 B1 둘째 검토).
    r50(바129)에서 뜻을 바꿈: 표지가 없는 인용은 받지 않고, 고친 질문 전체를 따라 묻는다."""
    code, out = ask(run, RUBRIC, said, "--ask", "1: 과제, 성취기준", "3", "--use", "채점기준표")
    assert code == 1 and "2번의" in out, out
    assert ask(run, RUBRIC, said, "--ask", "1: 과제, 성취기준", "3", "--use", "채점기준표", "--said-note", f"점수: {quote}")[0] == 1
    assert ask(run, RUBRIC, said, "--ask", *fixed_command(out), "--use", "채점기준표")[0] == 0


# B1 독립 검토(r49)에서 나온 것
REPORT = "중2 과학 수행평가 채점기준표. 과제는 실험 보고서. 총점 100점"


def test_review_high1_hint_for_a_part_asks_what_is_left(run):  # noqa: F811
    """일부만 물은 번호의 알림은 "번호를 빼라"가 아니라 남은 항목을 묻는 꼴을 권하고, 따르면 남은 항목이 다 나간다."""
    code, out = ask(run, RUBRIC, REPORT, "--ask", "1: 성취기준", "2: 총점", "3", "--use", "채점기준표")
    line = hint_lines(out)[0]
    assert code == 1 and "번을 빼고" not in line, line
    fixed, note = re.search(r'--ask "(2: [^"]+)"로 고치고 --said-note "([^"]+)"', line).groups()
    code, done = ask(run, RUBRIC, REPORT, "--ask", "1: 성취기준", fixed, "3", "--use", "채점기준표", "--said-note", note)
    assert code == 0 and all(name in answer(done) for name in ("평가 영역 수", "영역별 점수", "참여하지 않은 학생")), done


@pytest.mark.parametrize("words", ["배점을 알아서 해 주세요", "영역은 적당히 알아서 해 주세요", "영역만 알아서 해 주세요", "영역 이름은 아무거나 괜찮아요",
                                   "양식은 상관없어요", "성취기준은 기본값으로 해 주세요", "성취기준은 묻지 마세요", "학생들이 알아서 주제를 정하는 과제예요"])
def test_review_high2_one_thing_handed_over_is_not_everything(run, words):  # noqa: F811
    code, out = ask(run, RUBRIC, f"중2 과학 수행평가 채점기준표. 과제는 실험 보고서. {words}", "--ask", "1: 성취기준", "3", "--use", "채점기준표")
    assert code == 1 and "2번의" in out, out


@pytest.mark.parametrize("said", [f"고1 담임인데 공통수학1 1학기 4학점 3개 반 진도표 만들어 주세요", "2026학년도 고1 공통수학1 1학기 4학점 3개 반 진도표 만들어 주세요"])
def test_review_mid1_high_school_words_are_not_elementary(run, said):  # noqa: F811
    code, out = ask(run, COURSE, said, "--ask", "2", "3", "5", "6", "7")
    assert code == 1 and "4번의 날짜, 범위" in out, out


def test_review_mid3_names_are_quoted_one_by_one(run):  # noqa: F811
    said = f"{B} 진도표. 중간고사 범위는 2단원까지"
    note = "정기시험 날짜와 범위, 학교에서 이 과목에 배정해 안내한 교육, 수행평가 과제 이름과 시기: 중간고사 범위는 2단원까지"
    code, out = ask(run, COURSE, said, "--ask", "2", "3", "7", "--said-note", note)
    assert code == 1 and "이름 여럿을 쉼표로 묶음" in out and all(f"{number}번의" in out for number in (4, 5, 6)), out


def test_review_low1_nothing_left_to_ask_is_said(run):  # noqa: F811
    said = "중2 과학 '물질의 구성' 단원 형성평가 10문항, 전부 5지선다 객관식, 각 10점으로 만들어 주세요"
    code, out = ask(run, ITEM, said, "--ask", "2", "--use", "형성평가")
    # 바149 B (r57): 형성평가는 묻지 않고 초안부터라 막는다. 막아도 "물을 것이 남지 않으니 바로 만듦" 알림은 함께 나가 같은 쪽을 가리킨다
    assert code == 1 and "초안을 먼저 만들고" in out and "다른 알림이 더하라는 번호나 학년도 질문은 남김. 그래서 --ask가 비면 물을 것이 남지 않으니 도구를 다시 돌리지 않고 질문 없이 바로 만듦. 아니면" in hint_lines(out)[0], out


def test_review_low2_a_note_without_the_number_words_is_told_why(run):  # noqa: F811
    code, out = ask(run, COURSE, f"{B} 진도표. 중간고사 범위는 2단원까지", "--ask", "2", "3", "5", "6", "7", "--said-note", "정기시험 날짜와 범위: 고1 공통수학1")
    assert code == 1 and '--said-note "정기시험 날짜와 범위: …"를 받지 않음' in out, out


def test_review_low3_quotes_in_the_request_still_give_a_note_to_paste(run):  # noqa: F811
    said = '중2 과학 "물질의 구성" 단원 설계서 10차시로 만들어 주세요'
    code, out = ask(run, UNIT, said, "--ask", "2", "3")
    fixed, note = re.search(r'--ask "(2: [^"]+)"로 고치고 --said-note "([^"]+)"', hint_lines(out)[0]).groups()
    assert '"' not in note and ask(run, UNIT, said, "--ask", fixed, "3", "--said-note", note)[0] == 0, out


# B1 둘째 독립 검토(r49): 여러 항목 번호를 낱말 짐작으로 건너뛰지 않는다
@pytest.mark.parametrize("words", ["알아서 정하지 말고 꼭 물어보고 만들어 주세요", "질문 없이 만들지 말고 필요한 건 물어봐 주세요", "기본값 말고 저희 학교 기준으로 해 주세요",
                                   "학생들이 주제를 정해요. 알아서 조사해 오는 과제예요", "주제는 자유예요. 아무거나 골라도 되는 과제예요", "묻지 않으면 학생들이 안 내요",
                                   "다 알아서 하는 반이에요", "더 알아서 하는 학생에게 가산점을 줘요", "성취기준 코드는 몰라요. 알아서 찾아 주세요",
                                   "영역 이름 있잖아요. 그건 알아서 해 주세요", "영역이랑 배점, 알아서 해 주세요", "모둠 구성은 학생들이, 알아서 하게 둬요", "양식은 없어요. 상관없죠?"])
def test_second_review_high_words_that_only_look_handed_over_are_blocked(run, words):  # noqa: F811
    code, out = ask(run, RUBRIC, f"중2 과학 수행평가 채점기준표. 과제는 실험 보고서. {words}", "--ask", "1: 성취기준", "3", "--use", "채점기준표")
    assert code == 1 and "2번의" in out, out


@pytest.mark.parametrize("said", ["고1 공통수학1 1학기 4학점 3개 반 진도표 만들어 주세요. 3월 초 2주는 진단평가와 오리엔테이션이에요",
                                  "고1 공통수학1 1학기 4학점 3개 반 진도표. 4월 초 1회고사 전까지 2단원", "여고 2학년 담임이고 문학 1학기 4학점 3개 반 진도표 만들어 주세요",
                                  "일반고 3학년 담임 화학 1학기 4학점 2개 반 진도표", "1학년 담임인데 공통수학1 1학기 4학점 3개 반 진도표 만들어 주세요",
                                  "중1 수학 1학기 3개 반 진도표 만들어 주세요. 초등 과정 복습을 2주 넣어 주세요",
                                  "중2 수학 2학기 3개 반 진도표 만들어 주세요. 자유학기는 1학년 때 끝났어요", "중1 수학 2학기 3개 반 진도표 만들어 주세요. 자유학기제가 아닌 학기예요",
                                  "중1 수학 2학기 3개 반 진도표 만들어 주세요. 1학기가 자유학기였어요"])
def test_second_review_mid_exam_number_is_skipped_only_for_a_sure_elementary_school(run, said):  # noqa: F811
    code, out = ask(run, COURSE, said, "--ask", "2", "3", "5", "6", "7")
    assert code == 1 and "4번의 날짜, 범위" in out, out


@pytest.mark.parametrize("said, mark", [("초5 실과 1학기 진도표 만들어 주세요", "초5 실과"), ("초등학교 4학년 사회 1학기 진도표", "초등학교 4학년"), ("6학년 담임인데 1학기 수학 진도표 필요해요", "6학년 담임인데")])
def test_elementary_school_leaves_out_the_exam_with_the_quoted_mark(run, said, mark):  # noqa: F811
    """B1 다섯째 검토 뒤: 초등도 짐작하지 않는다("초6 복습", "초5 딸을 둔 교사"가 새었다). 막히고, 요청의 초등 표시를 옮긴 note로 지난다."""
    assert "4번의" in ask(run, COURSE, said, "--ask", "2", "3", "5", "6", "7")[1]
    assert "4번의" not in ask(run, COURSE, said, "--ask", "2", "3", "5", "6", "7", "--said-note", f"정기시험 날짜와 범위: {mark}")[1]


def test_second_review_mid_nothing_left_never_gives_a_command_that_cannot_run(run):  # noqa: F811
    said = "중2 수학 '일차함수' 단원 설계해 줘. 학교 양식이랑 교과서는 따로 안 써요"
    code, out = ask(run, UNIT, said, "--ask", "1")
    assert code == 1 and "이미 말했으면 쓸 명령" not in out, out          # r50: 요청에 항목의 표지가 없으면 쓸 명령을 내지 않는다(묻는 길뿐)
    assert ask(run, UNIT, said, "--ask", *fixed_command(out))[0] == 0


def test_second_review_low_long_request_gives_a_quote_that_passes(run):  # noqa: F811
    lines = ["중2 과학 실험 보고서 수행평가 채점기준표 만들어 주세요", "과제는 물질의 상태 변화 실험을 하고 모둠별로 보고서를 쓰는 것입니다",
             "학생들은 한 반에 스물여덟 명이고 네 모둠으로 나누어 두 시간 동안 실험을 합니다", "실험 뒤에는 각자 결과를 정리하고 모둠 토의를 거쳐 결론을 씁니다",
             "보고서는 그다음 주 월요일까지 내게 하고 늦게 낸 학생은 감점합니다", "실험 태도와 안전 수칙 지키기도 함께 봅니다", "평가 영역은 3개 영역으로 해 주세요"]
    said = "\n".join(lines)
    code, out = ask(run, RUBRIC, said, "--ask", "1: 성취기준", "2", "3", "--use", "채점기준표")
    fixed, note = re.search(r'--ask "(2: [^"]+)"로 고치고 --said-note "([^"]+)"', hint_lines(out)[0]).groups()
    assert len(note) < 60 and ask(run, RUBRIC, said, "--ask", "1: 성취기준", fixed, "3", "--use", "채점기준표", "--said-note", note)[0] == 0, out


@pytest.mark.parametrize("said, told, not_told", [("중2 수학 2학기 12차시 '일차함수' 단원 설계해 줘", "", "차시"),          # r50 검토: "N학기 M차시", "N학년 M차시"는 뜻이 갈려 어느 항목도 말했다고 보지 않는다(묻는다)
                                                  ("중1 수학 1학년 8차시 '소인수분해' 단원 설계해 줘", "", "차시"),
                                                  ("중2 수학 '일차함수' 단원 설계 일주일에 4차시", "", "단원 차시 수")])
def test_second_review_low_unit_hint_reads_the_term_and_the_week_apart(run, said, told, not_told):  # noqa: F811
    code, out = ask(run, UNIT, said, "--ask", "2", "3")
    claims = " ".join(line.partition("로 보아")[0] for line in hint_lines(out))          # 고친 꼴에는 남은 항목 이름이 나오므로 "이미 말한 것 같다"는 앞부분만 본다
    assert told in claims and not_told not in claims, out


def test_second_review_low_many_part_number_is_told_in_the_first_round(run):  # noqa: F811
    """파일 알림이나 요청 꼴 알림이 먼저 나와도 여러 항목 번호를 같은 회에 알린다 (관문이 닫혀도 본다)."""
    for said in ("중2 과학 실험 보고서 수행평가 채점기준표", "중2 과학 실험 보고서 수행평가 채점기준표. 연락처는 010-1234-5678"):
        code, out = ask(run, RUBRIC, said, "--ask", "1: 성취기준", "3: 양식 받음", "--use", "채점기준표")
        assert code == 1 and "2번의" in out, out


# B1 셋째 독립 검토(r49): 남은 두 예외(통째 맡김, 확실한 초등)도 글자로 확실한 꼴만
@pytest.mark.parametrize("said", ["1학년 수학 1학기 3개 반 진도표 짜 줘. 6학년 때 배운 비례식 복습을 넣어 줘", "1학년 수학 1학기 3개 반 진도표 짜 줘. 초등 과정 복습 주간을 넣어 줘",
                                  "과학고 1학년 물리학 1학기 2개 반 진도표. 초등 영재원 출신이 많아요", "2학년 영어 1학기 3개 반 진도표. 학기 초2주는 진단 활동"])
def test_third_review_elementary_words_that_are_not_the_class_ask_the_exam(run, said):  # noqa: F811
    code, out = ask(run, COURSE, said, "--ask", "1: 학교급", "2", "3", "5", "6", "7")
    assert code == 1 and "4번의 날짜, 범위" in out, out


@pytest.mark.parametrize("words", ["글꼴이나 표 모양은, 전부 알아서 해 주세요", "배점만 물어봐 주시고, 나머지는 알아서 해 주세요", "배점만 물어봐 주세요. 나머지는 알아서 해 주세요"])
def test_third_review_handing_over_with_a_scope_before_a_comma_asks(run, words):  # noqa: F811
    code, out = ask(run, ITEM, f"중3 과학 형성평가 문제 만들어 줘. {words}", "--ask", "1: 출제 범위", "--use", "형성평가")
    assert code == 1 and "2번의" in out, out


@pytest.mark.parametrize("skill, said, asks", [(RUBRIC, "중1 과학 실험 보고서 수행평가 채점기준표. 우리 반 애들은 모둠 활동을 시키면, 다 알아서 해요", ("1: 성취기준", "3", "--use", "채점기준표")),
                                               (UNIT, "중2 수학 '일차함수' 단원 설계해 줘. 질문 없이 만들어 줘, 라고 하면 안 되겠죠", ("3",))])
def test_third_review_sentences_that_only_mention_handing_over_ask(run, skill, said, asks):  # noqa: F811
    code, out = ask(run, skill, said, "--ask", *asks)
    assert code == 1 and "2번의" in out, out


def test_third_review_hint_keeps_the_numbers_other_notes_add(run):  # noqa: F811
    """알림이 "물을 것이 남지 않음"이라고 단정하지 않는다: 같은 회에 더하라는 번호(3번)나 학년도 질문은 남긴다."""
    code, out = ask(run, UNIT, "중2 수학 '일차함수' 단원 12차시 설계해 줘. 한 학기 68차시 기준", "--ask", "2")
    assert code == 1 and "3번의" in out and "다른 알림이 더하라는 번호나 학년도 질문은 남김" in hint_lines(out)[0], out


@pytest.mark.parametrize("skill, said, asks", [(COURSE, f"{B} 진도표. 나머지는 교과협의회 안대로 해 주세요", ("2,3,7",)),
                                               (RUBRIC, "중2 과학 수행평가 채점기준표. 나머지는 교과협의회 안대로 해 주세요", ("1: 성취기준, 2: 총점, 3", "--use", "채점기준표"))])
def test_third_review_numbers_in_one_quote_give_a_command_that_ends(run, skill, said, asks):  # noqa: F811
    code, out = ask(run, skill, said, "--ask", *asks)
    assert "이미 말했으면 쓸 명령" not in out, out          # r50: "교과협의회 안대로"에는 표지가 없어 묻는 길뿐이다. 한 따옴표의 번호는 고친 질문 전체에 남는다
    code, out = ask(run, skill, said, "--ask", *fixed_command(out), *asks[1:])          # --use는 그대로 둔다
    assert code == 0, out


def test_third_review_long_hint_is_not_cut(run):  # noqa: F811
    said = ("중2 수학 일차함수 단원 12차시로 설계해 주세요 " + "학생들이 그래프를 그리고 기울기의 뜻을 스스로 찾아보도록 활동 중심으로 짜 주시면 좋겠습니다 " * 4 + "이 교과는 한 학기 68차시입니다")
    code, out = ask(run, UNIT, said[:395], "--ask", "2", "3")
    for line in hint_lines(out):
        fixed = re.search(r'--ask "(2: [^"]+)"로 고치고', line)
        notes = re.findall(r'--said-note "([^"]+)"', line)          # r50: 항목마다 한 줄
        assert notes and all("…" not in note for note in notes), line
        follow = ["--ask", fixed[1], "3"] if fixed else ["--ask", "3"]
        assert ask(run, UNIT, said[:395], *follow, *[part for note in notes for part in ("--said-note", note)])[0] == 0, line


def test_third_review_quote_command_carries_the_use_fix(run):  # noqa: F811
    said = "중3 과학 형성평가 문제 10문항 만들어 줘. 나머지는 교과협의회 안대로"
    code, out = ask(run, ITEM, said, "--ask", "1", "2: 총 ○문항", "--use", "모름")
    line = next(line for line in out.splitlines() if line.startswith("교사가 요청에서 이미 말했으면 쓸 명령: "))
    assert "다른 옵션은 위 알림대로 함께 고침: --use 형성평가" in line, out


# B1 넷째 독립 검토(r49): 통째 맡김도 짐작하지 않고, 확실한 초등은 학년 표시가 하나뿐일 때만
@pytest.mark.parametrize("words", ["배점은 꼭 확인 부탁드려요. 나머지는 알아서 해 주세요", "배점은 저한테 질문 해 주세요. 나머지는 알아서 해 주세요", "배점은 저랑 상의해요. 나머지는 알아서 해 주세요",
                                   "미제출 점수는 제가 알려 드릴게요. 나머지는 알아서 해 주세요", "표 디자인은요? 다 알아서 해 주세요", "평가 영역 이름 있잖아요. 다 알아서 해 주세요",
                                   "주제 선정은 학생 몫이에요. 전부 알아서 해 주세요", "나머지는 알아서 해 주세요? 그건 싫어요"])
def test_fourth_review_handing_over_is_never_guessed(run, words):  # noqa: F811
    said = f"중2 과학 수행평가 채점기준표. 과제는 실험 보고서. {words}"
    code, out = ask(run, RUBRIC, said, "--ask", "1: 성취기준", "3", "--use", "채점기준표")
    assert code == 1 and "2번의" in out, out


def test_fourth_review_handing_over_in_a_course_plan_asks_every_number(run):  # noqa: F811
    code, out = ask(run, COURSE, f"{B} 진도표. 시험 범위는 저한테 질문 주세요. 나머지는 알아서 해 주세요", "--ask", "2", "3", "7")
    assert code == 1 and all(f"{number}번의" in out for number in (4, 5, 6)), out


@pytest.mark.parametrize("said", ["1학년 수학 2학기 4개 반 진도표. 기말 전까지 3단원, 6학년 복습", "1학년 수학 1학기 3개 반 진도표 짜 줘. 첫 주는 6학년 복습으로 잡아 줘",
                                  "1학년 사회 1학기 4개 반 진도표. 4학년 지역 단원이랑 겹치는 부분은 줄여 줘", "1학년 수학 1학기 3개 반 진도표. 6학년 교육과정과 이어지게",
                                  "1학년 영어 1학기 3개 반 진도표, 초6 어휘 복습 포함", "1학년 과학 1학기 3개 반 진도표 만들어 줘. 초등 과학 진도 이어서 시작할게요",
                                  "중등 수학 1학년 1학기 3개 반 진도표. 6학년 복습 2주 포함", "1학년 수학 2학기 4개 반 진도표. 2차고사 전까지 3단원, 6학년 복습"])
def test_fourth_review_a_second_grade_word_is_not_the_class(run, said):  # noqa: F811
    code, out = ask(run, COURSE, said, "--ask", "2", "3", "5", "6", "7")
    assert code == 1 and "4번의 날짜, 범위" in out, out


def test_fourth_review_school_level_is_not_read_from_a_second_grade_word(run):  # noqa: F811
    code, out = ask(run, COURSE, "1학년 수학 1학기 3개 반 진도표 짜 줘. 첫 주는 6학년 복습으로 잡아 줘", "--ask", "1: 학교급", "2", "3", "5", "6", "7")
    assert "1번은 교사가 이미 말함(학교급)" not in out and "4번의" in out, out


def test_fourth_review_an_example_in_parentheses_is_not_a_part_asked(run):  # noqa: F811
    code, out = ask(run, UNIT, "중2 수학 '일차함수' 단원 설계해 줘", "--ask", "2: 단원 차시 수 (예: 수학은 4학점이라 한 학기 64차시입니다)", "3")
    assert code == 1 and "한 학기 차시 기준을(를) 묻지 않음" in out, out


def test_fourth_review_hint_quote_is_never_masked(run):  # noqa: F811
    said = "중2 국어 발표 수행평가 채점기준표, 총점 20점(문의:02-123-4567)"
    code, out = ask(run, RUBRIC, said, "--ask", "1: 성취기준", "2", "3", "--use", "채점기준표")
    fixed, note = re.search(r'--ask "(2: [^"]+)"로 고치고 --said-note "([^"]+)"', hint_lines(out)[0]).groups()
    assert "가림" not in note and ask(run, RUBRIC, said, "--ask", "1: 성취기준", fixed, "3", "--use", "채점기준표", "--said-note", note)[0] == 0, out


EXAM_NOTE = "정기시험 날짜와 범위"
LEAKED = [   # 다섯째 검토 높음 1·중간 1: 초등을 짐작하던 때 4번이 말없이 빠지던 요청
    ("수학 1학기 3개 반 진도표 만들어 줘. 초6 복습 2주 포함", "1: 학교급·학년, 과목, 맡은 학급"), ("초6을 마친 신입생 대상 1학기 수학 진도표 만들어 주세요", "1: 학교급·학년, 맡은 학급"),
    ("초5 딸을 둔 교사입니다. 과학 2학기 진도표 만들어 주세요", "1: 학교급·학년, 과목, 맡은 학급"), ("교생 실습 나온 사범대 4학년입니다. 과학 진도표 만들어 주세요", "1: 학교급·학년, 학기, 맡은 학급"),
    ("초5 수학 1학기 진도표. 시험 날짜도 표에 넣어 주세요", "1: 맡은 학급"), ("초5 수학 진도표. 우리 학교는 1차 평가와 2차 평가를 봅니다", "1: 학기, 맡은 학급")]


@pytest.mark.parametrize("said, first", LEAKED)
def test_fifth_review_the_exam_number_is_never_skipped_by_a_guess(run, said, first):  # noqa: F811
    """초등도 짐작하지 않는다. 4번을 빼면 늘 막힌다."""
    code, out = ask(run, COURSE, said, "--ask", first, "2", "3", "5", "6", "7")
    assert code == 1 and "4번의 날짜, 범위" in out, out


@pytest.mark.parametrize("said", ["수학 1학기 3개 반 진도표 만들어 줘. 초6 복습 2주 포함", "초5 딸을 둔 교사입니다. 과학 2학기 진도표 만들어 주세요", "교생 실습 나온 사범대 4학년입니다. 과학 진도표 만들어 주세요"])
def test_fifth_review_a_grade_that_is_not_the_class_is_not_told(run, said):  # noqa: F811
    """"초6 복습", "초5 딸", "사범대 4학년"은 만들 것의 학년이 아니므로 1번의 학교급·학년을 말한 것으로 보지 않는다."""
    out = ask(run, COURSE, said, "--ask", "1", "2", "3", "4", "5", "6", "7")[1]
    assert "학교급, 학년" not in out and "(학교급" not in out, out


@pytest.mark.parametrize("said, quote", [("중2 과학 진도표. 자유학기라 시험 없어요", "자유학기"), ("초5 수학 진도표 만들고 싶어요", "초5 수학")])
def test_fifth_review_the_word_the_note_shows_is_taken(run, said, quote):  # noqa: F811
    """알림이 예로 든 "자유학기", "초5"를 그대로 옮겨도 받는다 (낮음 1·2)."""
    assert ask(run, COURSE, said, "--ask", "1: 학기, 맡은 학급", "2", "3", "5", "6", "7", "--said-note", f"{EXAM_NOTE}: {quote}")[0] == 0


def test_fifth_review_hint_keeps_the_numbers_in_one_quote(run):  # noqa: F811
    """낮음 3: 한 따옴표에 번호를 묶었으면 막지 않는 알림의 고친 꼴에도 나머지 번호가 있다."""
    said = "중2 과학 실험 보고서 수행평가 채점기준표. 총점 20점. 나머지는 알아서 해 주세요"
    out = ask(run, RUBRIC, said, "--use", "채점기준표", "--ask", "1: 성취기준, 2, 3")[1]
    fixed = re.search(r'맞으면 --ask "([^"]+)"', hint_lines(out)[0])[1]
    assert fixed.startswith("1: 성취기준") and re.search(r"(^|, )3$", fixed), out


def test_fifth_review_the_free_question_stays_in_both_commands(run):  # noqa: F811
    """낮음 4: 고친 질문 전체와 쓸 명령에 AI가 적은 "더:" 줄이 남는다."""
    free = "더: 받은 차시가 한 학기 기준에 맞는지 확인해 주세요"
    out = ask(run, UNIT, "중2 과학 '물질의 구성' 단원 12차시로 설계서 만들어 주세요", "--ask", "3", free)[1]          # r50: 쓸 명령은 요청에 항목의 표지가 있을 때만 나온다
    assert f'고친 질문 전체: --ask "2" "3" "{free}"' in out and f'쓸 명령: --ask "2: 이 교과의 한 학기 차시 기준" "3" "{free}" --said-note' in out, out


def test_fifth_review_quote_command_leaves_out_a_number_only_for_exams(run):  # noqa: F811
    """낮음 5: 정기시험이 아니면 3번만 남는 "쓸 명령"은 돌지 않으므로, 물을 것이 남지 않는다고 적는다."""
    out = ask(run, ITEM, "중2 과학 '물질의 구성' 형성평가 10문항, 전부 5지선다 객관식, 각 10점", "--use", "형성평가", "--ask", "3")[1]
    assert "쓸 명령: 없음. 물을 것이 남지 않으니" in out, out


@pytest.mark.parametrize("said", ["고1 통합과학 기말고사 시험지 양식 올렸어요. 문항 수는 고민 중", "고1 공통수학1 진도표. 학사일정이랑 작년 계획서 파일 올렸어요"])
def test_fifth_review_file_and_other_numbers_come_in_one_round(run, said):  # noqa: F811
    """중간 2: 파일 알림과 다른 번호의 알림이 한 회에 함께 나와, 고친 질문 전체를 따르면 두 번째에 끝난다."""
    skill, options = (ITEM, ["--use", "정기시험"]) if "시험지" in said else (COURSE, [])
    out = ask(run, skill, said, *options, "--ask", "1", "2", "3", *(["4", "5", "6", "7"] if skill == COURSE else []))[1]
    whole = shlex.split(re.search(r"고친 질문 전체: --ask (.+?) \(", out)[1])
    code, again = ask(run, skill, said, *options, "--ask", *whole)          # r50: 번호 이름의 note는 받지 않으므로 고친 질문 전체만 따른다
    assert code == 0, again

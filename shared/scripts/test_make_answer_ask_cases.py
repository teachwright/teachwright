"""교사가 일부만 말한 상황마다 --ask가 낼 질문: 말한 것을 다시 묻지 않고(gone), 물을 것이 빠지지 않는다(there).

코드 검토 3차의 상황들이다. 안내문의 예시 명령도 여기에 적힌 기대와 맞아야 한다. 이름과 내용은 모두 지어낸 것이다 (2026-12-17)."""

import re
import shlex
from pathlib import Path

import pytest

import make_answer
from answer_sources import SKILLS
from test_make_answer import DECEMBER, MAY, answer, run  # noqa: F401  (run은 pytest 도구)
from test_make_answer_ask import ask

ROOT = Path(make_answer.__file__).resolve().parents[2]
YEAR = "이번 학년도("
SECURITY, RATIO, TABLE, FORM = "정기시험 문항은 학교 평가 보안", "서·논술형 비율이", "| 학교급 |", "학교 평가계획서 양식 파일을"
LEVELS = "적용: 2022 개정, 중2, 2026학년도 기준"
ITEM, SHEET, PLAN, UNIT, SLIDES, COURSE = "assessment-items", "worksheet", "lesson-plan", "unit-design", "class-slides", "course-plan"
EXAM = ("--use", "정기시험")

# (상황, 스킬, 명령, 있어야 하는 글, 없어야 하는 글)
CASES = [
    ("중간고사, 학년·교과·구성 말함", ITEM, ("1: 출제 범위", "3", *EXAM), ["1. 출제 범위", "2. 난이도: ", "3. 학교 시험지", SECURITY, RATIO], ["용도", "학년", TABLE]),
    ("용도 모름", ITEM, ("1: 용도", "2,3", "--use", "모름"), ["1. 용도", "3. 정기시험이면", TABLE], [SECURITY, RATIO]),
    ("시험만 말함", ITEM, ("1,2,3", *EXAM), ["1. 학년, 교과, 출제 범위 (교과서", "2번은 아래 예시"], ["용도"]),
    ("형성평가, 범위만 모름", ITEM, ("1: 출제 범위", "2,3", "--use", "형성평가"), ["1. 출제 범위", "2. 문항 구성", TABLE], ["시험지 양식", SECURITY]),
    ("교과서 올림, 단원평가", ITEM, ("범위", "2", "--use", "단원평가"), ["1. 교과서 몇 쪽부터", "2. 문항 구성"], ["용도"]),
    ("배점만 모름, 비율 말함", ITEM, ("2: 배점", "3", "--use", "정기시험, 비율 말함"), ["1. 배점 또는 총점\n", "2. 난이도: ", "3. 학교 시험지"], [RATIO, TABLE]),
    ("총 문항 수만 말함", ITEM, ("2: 선택형 ○문항(○지선다) + 서답형 ○문항 + 서술형 ○문항, 배점 또는 총점", *EXAM), ["1. 문항 구성: 선택형", "1번은 아래 예시", TABLE], ["총 ○문항"]),
    ("선택형 수 말함", ITEM, ("2: 서답형 ○문항, 서술형 ○문항, 배점", *EXAM), ["1. 문항 구성: 서답형", TABLE], ["선택형 ○"]),
    ("문항 범위를 줄인 글에 씀", ITEM, ("1: 학년, 범위", "2", "--use", "형성평가"), ["1. 학년, 출제 범위 (교과서 쪽 PDF나 수업 자료가 있으면 함께)\n2. 문항 구성"], ["교과서 몇 쪽부터"]),
    ("과제 모름", "rubric", ("1: 과제, 성취기준", "2,3", "--use", "채점기준표"), ["1. 과제, 성취기준", "2. 점수"], ["학년, 교과"]),
    ("총점 말함", "rubric", ("2: 평가 영역 수, 영역별 점수, 수행평가에 참여하지 않은 학생의 점수", "--use", "채점기준표"), ["1. 점수: 평가 영역 수와 영역별 점수, 수행평가에"], ["총점"]),
    ("평가 영역 수만 모름", "rubric", ("2: 평가 영역 수", "--use", "채점기준표"), ["1. 점수: 평가 영역 수\n"], ["영역별"]),
    ("평가계획, 양식만", "rubric", ("3", "--use", "평가계획"), [FORM], ["알려 주세요.\n1."]),
    ("평가계획, 양식 받음", "rubric", ("1: 성취기준 (모르시면 찾아 드립니다)", "2", "--use", "평가계획, 양식 받음"), ["1. 성취기준", "2. 점수"], [FORM, "교과, 과제"]),
    ("고2 물리학 4학점", COURSE, ("1: 학기, 맡은 학급", "2,3,4,5,6,7"), ["1. 학기, 맡은 학급", "7. "], ["학점"]),
    ("시험 날짜 말함", COURSE, ("4: 정기시험 범위", "5"), ["1. 정기시험 범위"], ["날짜와"]),
    ("시험 범위 말함", COURSE, ("4: 정기시험 날짜", "5"), ["1. 정기시험 날짜 (정했으면)\n"], ["범위"]),
    ("날짜와 범위를 쉼표로", COURSE, ("4: 날짜, 범위",), ["1. 정기시험 날짜와 범위 (정했으면)"], ["교과서 몇 쪽"]),
    ("과제 시기 말함", COURSE, ("6: 수행평가 과제 이름", "7: 작년 계획"), ["1. 수행평가 과제 이름 (정했으면, 채점기준표나 단원 설계서가 있으면 파일로)\n2. 작년 계획 (주시면"], ["시기"]),
    ("과제 이름 말함", COURSE, ("6: 수행평가 시기",), ["1. 수행평가 시기 (정했으면,"], []),
    ("중1 과학만", PLAN, ("1: 단원 또는 주제", "2,3"), ["1. 단원 또는 주제", "3. 쓰시는 학교"], ["학년"]),
    ("중1 과학, 단원만 모름", PLAN, ("1: 단원", "2,3"), ["1. 단원 또는 주제\n"], ["학년"]),
    ("양식 올림, 후보 고르기", PLAN, ("2", "3: 양식 받음", "--standards", LEVELS, "[9과01-01]", "[9과01-02]"), ["2. 교과서 해당 쪽 PDF", "3. 아래 성취기준 후보", "- [9과01-02] "], ["쓰시는 학교 양식"]),
    ("교과서 올림, 공개수업 말함", PLAN, ("범위", "2", "3: 교과서 받음", "--if-any", "세안 여부(기본은 약안), 학습 환경"), ["1. 교과서 몇 쪽부터", "3. 쓰시는 학교 양식(hwpx) (주시면 그 파일에", "있으면 알려 주세요: 세안"], ["공개수업", "교과서 해당"]),
    ("모두 말해 후보만 고름", PLAN, ("--standards", LEVELS, "[9과01-01]", "[9과01-02]"), ["1. 아래 성취기준 후보 중"], ["\n2. "]),
    ("단원 모름, 학기 기준 말함", UNIT, ("1: 단원명", "2: 단원 차시 수", "3"), ["1. 단원명\n2. 단원 차시 수\n"], ["한 학기 차시 기준"]),
    ("차시 수 말함", UNIT, ("2: 이 교과의 한 학기 차시 기준", "3: 교과서 단원 PDF"), ["1. 이 교과의 한 학기", "2. 교과서 단원 PDF"], ["단원 차시 수", "양식"]),
    ("교과서 받음", UNIT, ("범위", "2", "3: 교과서 받음"), ["3. 쓰시는 학교 단원 설계 양식(hwpx) ("], ["교과서 단원 PDF", "교과서는"]),
    ("양식 받음", UNIT, ("2", "3: 양식 받음"), ["2. 교과서 단원 PDF ("], ["쓰시는", "양식"]),
    ("단원 말함, 후보를 보임", UNIT, ("2,3", "--standards", LEVELS, "[9과01-01]"), ["**성취기준 후보**", "출처: "], ["있으면 알려 주세요", "중 이번 차시에"]),
    ("지도안 올림", SLIDES, ("1: 차시, 지도안 받음", "2,3,4"), ["1. 차시 (교과서"], ["지도안"]),
    ("교과서·템플릿 올림", SLIDES, ("1: 차시, 교과서와 템플릿 받음", "2,3,4"), ["1. 차시 (지도안이 있으면"], ["템플릿이"]),
    ("10장, 학생용 말함", SLIDES, ("1: 차시", "3"), ["1. 차시 (지도안, 교과서 쪽 PDF, PPT 템플릿이 있으면 함께 올려 주세요)\n2. 인터넷"], ["슬라이드 수", "나눠 줄"]),
    ("광합성, 차시만", SHEET, ("1: 차시", "2,3"), ["1. 차시 (지도안, 교과서 쪽 PDF, 학교 학습지 양식이 있으면 함께 올려 주세요)\n2. 유형"], ["단원"]),
    ("유형 말함", SHEET, ("2: 유형과 분량: 복습, 몇 쪽 (기본: 1~2쪽)", "3"), ["1. 유형과 분량: 복습, 몇 쪽 (기본: 1~2쪽)"], ["개념 정리"]),
    ("쪽 말함", SHEET, ("2: 개념 정리 / 활동지 / 형성평가 / 복습", "3"), ["1. 유형과 분량: 개념 정리 / 활동지 / 형성평가 / 복습 (기본: 개념 정리)\n"], ["몇 쪽"]),
    ("이어 쓴 번호", SHEET, ("1~3",), ["\n3. 학생 수준"], []),
    ("동아리라고 말함", "activity-record", ("자료, 영역 말함",), ["⚠ 올리기 전에", "**학생마다 1~3줄"], ["어떤 영역인지"]),
    ("창체 학교급 모름", "activity-record", ("자료, 학교급",), ["\n\n- 학교급과 학년\n"], ["300자"]),
    ("중2 국어라고 말함", "subject-record", ("자료, 학년과 과목 말함",), ["⚠ 올리기 전에", "1. 수업 활동이나", "2. 평가 기준"], ["학년과 과목", "\n3. "]),
    ("과목만 말함", "subject-record", ("자료, 과목 말함",), ["1. 학년\n2. 수업"], ["과목\n"]),
    ("반 전체에 물을 것을 모두 말함", "subject-record", ("자료, 학년과 과목 말함, 수업 활동 말함, 평가 기준 말함",), ["⚠ 올리기 전에", "**학생마다"], ["**반 전체", "평가 기준"]),
]


@pytest.mark.parametrize("skill,args,there,gone", [case[1:] for case in CASES], ids=[case[0] for case in CASES])
def test_partly_told_request(run, skill, args, there, gone):  # noqa: F811
    args = args if args[0].startswith("--") else ("--ask", *args)
    code, out = run(skill, None, *args)
    assert code == 0, out
    text = answer(out)
    assert [part for part in there if part not in text + "\n"] == [] and [part for part in gone if part in text] == [], text


# ── 안내문의 예시 명령 ── 옆에 적은 상황에 맞는 질문이 나오는가

EXAMPLES = {
    f'{SHEET} --ask "1,2,3"': (["학년, 교과"], []),
    f'{SHEET} --ask "1: 학년, 차시 (지도안': (["2. 학년, 차시 (지도안, 교과서 쪽 PDF", "3. 유형과 분량: 형성평가, 몇 쪽 (기본: 1~2쪽)", "4. 학생 수준 차이: "], ["교과,", "단원", "개념 정리"]),
    f'{ITEM} --ask "1,2,3" --use 정기시험': (["2. 학년, 교과, 출제 범위 (", "3. 문항 구성", "4. 난이도: ", "5. 학교 시험지", SECURITY, RATIO, TABLE], ["용도"]),
    f'{ITEM} --ask "1: 출제 범위 (교과서': (["2. 출제 범위 (교과서 쪽 PDF나", "3. 문항 구성", SECURITY, RATIO, TABLE], ["학년, 교과", "용도"]),
    f'{ITEM} --ask "1: 용도': (["2. 용도(형성평가", "출제 범위 (", "4. 정기시험이면", TABLE], ["학년, 교과", SECURITY]),
    'rubric --ask "1,2,3"': (["2. 학년, 교과", "4. 학교 채점기준표"], [FORM]),
    'rubric --ask "1: 과제': (["2. 과제, 성취기준 (모르시면", "3. 점수", FORM], ["학년, 교과", "\n4. "]),
    f'{COURSE} --ask "1,2,3,4,5,6,7"': (["학점", "8. "], []),
    f'{COURSE} --ask "1: 학교급·학년, 과목, 학기, 맡은 학급" "2,3,4': (["정기시험 날짜", "8. "], ["학점"]),
    f'{COURSE} --ask "1: 학교급·학년, 과목, 학기, 맡은 학급" "2,3,5': (["7. "], ["학점", "정기시험 날짜"]),
    f'{PLAN} --ask "1,2,3"': (["2. 학년, 교과", "4. 쓰시는"], []),
    f'{PLAN} --ask "범위"': (["2. 교과서 몇 쪽부터", "3. 차시", "4. 쓰시는 학교 양식", "아래 성취기준 후보", "**성취기준 후보**"], ["학년, 교과", "교과서 해당"]),
    f'{UNIT} --ask "1,2,3"': (["2. 학년, 교과"], []),
    f'{UNIT} --ask "2,3" --year ask --standards': (["2. 단원 차시 수", "3. 쓰시는", "**성취기준 후보**"], ["단원명", "있으면 알려"]),
    f'{SLIDES} --ask "1,2,3,4"': (["2. 학년, 교과"], []),
    f'{SLIDES} --ask "1: 차시 (': (["2. 차시 (지도안, 교과서", "5. 학생에게"], ["학년, 교과"]),
    **{f'{skill} --ask "자료"': (["⚠ 올리기 전에"], ["- 전년도"]) for skill in SKILLS[-3:]},
    **{f'{skill} --ask "자료, 여러 학생"': (["- 전년도나"], []) for skill in SKILLS[-3:]},
    'subject-record --ask "자료, 학년과 과목 말함"': (["1. 수업 활동"], ["학년과 과목"]),
    'activity-record --ask "자료, 영역 말함, 학교급"': (["\n\n- 학교급과 학년"], ["어떤 영역"]),
    'behavior-record --ask "자료, 학교급"': (["- 학교급과 학년 (중·고 300자"], []),
}
COMMANDS = [(skill, command) for skill in SKILLS
            for command in re.findall(r"(?m)^python scripts/make_answer\.py --skill (\S+ --ask .+?)(?:\s{2,}#.*)?$", (ROOT / f"skills/{skill}/SKILL.md").read_text(encoding="utf-8"))]


@pytest.mark.parametrize("skill,command", COMMANDS, ids=[command[:60] for _, command in COMMANDS])
def test_example_command_asks_what_is_missing_and_nothing_told(run, skill, command):  # noqa: F811
    found = [value for start, value in EXAMPLES.items() if command.startswith(start)]
    assert len(found) == 1, f"이 예시가 낼 질문을 EXAMPLES에 적는다: {command}"
    code, out = ask(run, *shlex.split(command), today=DECEMBER)
    assert code == 0, out
    there, gone = found[0]
    assert [part for part in there if part not in answer(out)] == [] and [part for part in gone if part in answer(out)] == [], answer(out)


# ── 보안 안내 (검토 3차 중간 2) ──

def test_security_notice_comes_once_the_exam_is_known(run):  # noqa: F811
    """첫 질문에서는 용도를 몰랐고 교사가 중간고사라고 답한 때. 책임 안내는 이미 냈지만 보안 안내는 아직이다."""
    first = answer(ask(run, ITEM, "--ask", "1: 용도", "--use", "모름")[1])
    second = answer(ask(run, ITEM, "--ask", "2,3", *EXAM, "--later")[1])
    assert SECURITY not in first and SECURITY in second and "AI가 만드는 것은" not in second
    result = {"종류": "결과", "본문": "구성", "책임 안내": "이미 냄", "용도": "정기시험"}
    assert SECURITY in answer(run(ITEM, result)[1])


def test_security_notice_is_left_out_only_when_said(run):  # noqa: F811
    for use in ("정기시험, 보안 안내함", "정기시험, 비율 말함, 보안 안내함", "정기시험, 보안 안내함, 비율 말함"):
        text = answer(ask(run, ITEM, "--ask", "2", "--use", use, "--later")[1])
        assert SECURITY not in text and (RATIO in text) == ("비율" not in use)
        assert SECURITY not in answer(run(ITEM, {"종류": "결과", "본문": "구성", "책임 안내": "이미 냄", "용도": use})[1])


# ── 끊긴 줄임, 뺄 수 없는 것, 알림 ──

@pytest.mark.parametrize("skill,text", [(UNIT, "2: 단원 차시 수와"), ("rubric", "2: 평가 영역 수와"), (COURSE, "4: 정기시험 날짜와"), (PLAN, "1: 단원 또는"),
                                        (PLAN, "3: 쓰시는 학교 양식(hwpx)과"), (ITEM, "1: 학년, 교과와")])
def test_cut_off_shortening_is_told(run, skill, text):  # noqa: F811
    use = {ITEM: ("--use", "단원평가"), "rubric": ("--use", "채점기준표")}.get(skill, ())
    code, out = run(skill, None, "--ask", text, *use)
    assert code == 1 and "끊김" in out


@pytest.mark.parametrize("skill,text", [("rubric", "1: 학년, 교과"), (SHEET, "1: 교과"), (PLAN, "1: 학년, 교과")])
def test_words_that_only_look_cut_pass(run, skill, text):  # noqa: F811
    assert run(skill, None, "--ask", text, *(("--use", "채점기준표") if skill == "rubric" else ()))[0] == 0


@pytest.mark.parametrize("skill", SKILLS[-3:])
def test_privacy_notice_cannot_be_dropped(run, skill):  # noqa: F811
    for name in ("개인정보 말함", "개인정보", "메모 말함"):
        code, out = run(skill, None, "--ask", f"자료, {name}")
        assert code == 1 and "쓸 수 있는 이름" in out


def test_notices_name_the_real_reason(run):  # noqa: F811
    for skill, args, told in (("rubric", ("--ask", "범위", "--use", "채점기준표"), "교과서 범위를 묻지 않"), (SHEET, ("--ask", "2", "--standards", LEVELS, "[9과01-01]"), "성취기준 후보를 내지 않"),
                              (ITEM, ("--ask", "3", "--use", "형성평가"), "물을 항목이 없음")):
        code, out = run(skill, None, *args)
        assert code == 1 and told in out and "찾지 못함" not in out, out


# ── r41 검토 (2026-12-18) ──

@pytest.mark.parametrize("skill,args,there", [
    (PLAN, ("2, 3: 교과서 받음, 범위",), "1. 교과서 몇 쪽부터 몇 쪽까지 지도안에 담을까요?\n2. 차시 (예: 3/8)\n3. 쓰시는 학교 양식(hwpx) ("),
    (SHEET, ("1: 차시, 교과서 받음, 범위, 2",), "1. 교과서 몇 쪽부터 몇 쪽까지 학습지로 만들까요?\n2. 차시 (지도안, 학교 학습지 양식이 있으면 함께 올려 주세요)\n3. 유형과 분량"),
    (SHEET, ("1：차시",), "\n1. 차시"), (SHEET, ("1：차시", "2 ： 복습, 몇 쪽"), "\n1. 차시 (지도안, 교과서 쪽 PDF, 학교 학습지 양식이 있으면 함께 올려 주세요)\n2. 유형과 분량: 복습, 몇 쪽 (기본: 1~2쪽)")])
def test_range_and_wide_colon_are_read(run, skill, args, there):  # noqa: F811
    code, out = run(skill, None, "--ask", *args)
    assert code == 0 and there in answer(out), out
    if "：" in args[0]:
        assert there in answer(run(skill, {"종류": "질문", "질문": "\n".join(args)})[1])


@pytest.mark.parametrize("args", [("2,3",), ("1: 출제 범위", "2,3"), ("1: 학년, 교과, 출제 범위",)])
def test_unknown_use_must_be_asked(run, args):  # noqa: F811
    code, out = run(ITEM, None, "--ask", *args, "--use", "모름")
    assert code == 1 and "용도를 물어야 함" in out
    assert run(ITEM, None, "--ask", "1: 용도", "2,3", "--use", "모름")[0] == 0
    assert run(ITEM, {"종류": "질문", "질문": "1\n2", "용도": "모름"})[0] == 0


@pytest.mark.parametrize("value", ["3-1", "", " ", "1-999999", ",", "0-2"])
def test_unreadable_number_is_never_dropped(run, value):  # noqa: F811
    for year in ((), ("--year", "ask")):
        code, out = run(SHEET, None, "--ask", value, *year, today=DECEMBER if year else MAY)
        assert code == 1 and "완성본 시작" not in out, out


@pytest.mark.parametrize("text", ["총 ○문항, 배점", "총 ○문항", "문항 구성"])
def test_table_stays_when_any_count_is_asked(run, text):  # noqa: F811
    assert "1번은 아래 예시" in answer(run(ITEM, None, "--ask", f"2: {text}", *EXAM)[1])


def test_single_candidate_with_nothing_to_ask(run):  # noqa: F811
    for skill, codes in ((PLAN, ["[9과01-01]"]), (UNIT, ["[9과01-01]", "[9과01-02]"])):
        code, out = run(skill, None, "--standards", LEVELS, *codes)
        assert code == 1 and "고를 성취기준 후보가 없으면 묻지 않고 만듦" in out

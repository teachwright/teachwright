"""교사의 요청 문장(--said)과 질문을 견준다. 처음 보는 요청 10가지(2026-12-18)와 그 변형으로 본다.

말한 것을 다시 묻거나, 물을 것을 빠뜨리거나, 말하지 않은 것을 지어내면 막는다. 낱말만으로 확실하지 않으면 막지 않는다. 요청은 모두 지어낸 것이다."""

import re
import shlex

import pytest

from answer_notes import NOTES
from answer_questions import ask_lines
from answer_said import NOT_PROOF, VALUE_NAMES, VALUE_TOKEN
from answer_sources import SKILLS, load_source
from test_make_answer import DECEMBER, answer, run  # noqa: F401  (run은 pytest 도구)
from test_make_answer_ask import ask

W, I, R, L, U, P, C = "worksheet", "assessment-items", "rubric", "lesson-plan", "unit-design", "class-slides", "course-plan"
SHEET1 = '"1: 단원·차시"'
ITEM1, USE1 = '"1: 출제 범위"', '"1: 용도(형성평가·단원평가·정기시험), 출제 범위"'
PARTS = '"2: 선택형 ○문항(○지선다) + 서답형 ○문항 + 서술형 ○문항, 배점 또는 총점"'
TYPES = '"2: 유형과 분량: 개념 정리 / 활동지 / 형성평가 / 복습 (기본: 개념 정리)"'


def say(run, skill, said, command):  # noqa: F811
    return run(skill, None, "--said", said, *shlex.split(command), "--year", "ask", today=DECEMBER)


def told(out):
    """나온 알림의 이름들."""
    heads = {key: text.split("{")[0] for key, text in NOTES.items() if key.startswith("said_")}
    marks = {"said_quote": "를 받지 않음: 까닭이", "said_item_note": "…\"를 받지 않음: ", "said_part": "을(를) 묻지 않음. 고친 꼴", "said_told_hint": "이미 말한 것 같음(막지 않음)", "said_again": "이미 말한 것이 있음(", "said_all": "번은 교사가 이미 말함(", "said_missed": "요청에 없는데 묻지 않음", "said_type": "요청에 없는 유형", "said_use": "짐작하지 않고 용도를", "said_if_any": '"있으면" 줄에'}
    return {key for key, head in heads.items() if marks.get(key, head) and marks.get(key, head) in out}


# ── 처음 보는 요청 10가지의 바른 질문 ──
RIGHT = [
    (W, "중1 수학 활동지 만들어 줘", f'--ask {SHEET1} "2: 유형과 분량: 활동지, 몇 쪽 (기본: 1~2쪽)" 3'), (W, "고1 통합사회 형성평가 2쪽짜리", f"--ask {SHEET1} 3"), (W, "초5 국어 독서 감상 학습지", f"--ask {SHEET1} 2 3"),
    (I, "중3 영어 시험 문제 좀", f"--ask {USE1} 2,3 --use 모름"), (I, "고2 물리학 기말고사 20문항", f"--ask {ITEM1} {PARTS} 3 --use 정기시험"),
    (R, "중2 국어 수행평가 채점기준표, 총점 20점", '--ask "1: 과제, 성취기준" "2: 평가 영역 수와 영역별 점수, 수행평가에 참여하지 않은 학생의 점수" 3 --use 채점기준표'),
    (L, "중1 과학 지도안, 공개수업이야", '--ask "1: 단원 또는 주제" 2 3 --if-any "세안 여부(기본은 약안), 학습 환경"'), (U, "초6 수학 단원 설계해 줘", '--ask "1: 단원명" 2 3'), (P, "고1 한국사 PPT 15장으로", '--ask "1: 차시" 3,4')]
# 낱말만으로 확실하지 않아 막지 않는 것, 교사가 뒤에 한 말을 이어 적은 것
FINE = [
    (W, "지난번 활동지 파일 참고해서 중1 국어 학습지 만들어 줘", f"--ask {SHEET1} 2 3"), (W, "교과서 30쪽부터 35쪽까지로 중1 국어 학습지 만들어 줘", f"--ask {SHEET1} 2 3"), (W, "형성평가 말고 복습용으로 중2 과학 학습지 만들어 줘", f"--ask {SHEET1} 2 3"),
    (W, "초5 국어 독서 감상 학습지 2쪽으로", f"--ask {SHEET1} {TYPES} 3"), (W, "중1 수학 학습지. 나머지는 알아서 해 줘", f"--ask {SHEET1}"), (W, "중1 수학 학습지 만들어 줘. 활동지로 짧게", f"--ask {SHEET1} 3"), (W, "학습지 만들어 줘", "--ask 1,2,3"),
    (I, "기말고사 대비 중2 수학 문제 만들어 줘", f"--ask {USE1} 2,3 --use 모름"), (I, "중3 영어 시험 문제 좀. 기말고사야", f"--ask {ITEM1} 2,3 --use 정기시험"), (I, "고1 수학 기말고사, 서술형 3문항 포함", f"--ask {ITEM1} 2,3 --use 정기시험"),
    (I, "2025학년도 시험지 참고해서 중간고사 문제 내 줘", "--ask 1,2,3 --use 정기시험"), (L, "중2 과학 세안제 만들기 지도안", '--ask "1: 단원 또는 주제" 2 3'), (L, "중1 과학 지도안, 공개수업은 아니야. 약안으로", '--ask "1: 단원 또는 주제" 2 3 --if-any "학습 환경"'),
    (P, "중1 과학 3장 물질의 구성 PPT", '--ask "1: 차시" 2,3,4'), (C, "작년 계획 참고해서 고1 한국사 진도계획, 3학점", '--ask "1: 학기, 맡은 학급" 2,3,4,5,6,7'), (U, "중2 과학 [9과01-01] 단원 설계", '--ask "1: 단원명" 2 3 --if-any "수행과제 아이디어"')]


def _form(out):
    return re.findall(r'--ask "(2[^"]*)"', re.split("고친 질문 전체|옵션과 칸", out)[0])


@pytest.mark.parametrize("said,right", [("중2 과학 활동지 한 장 만들어 줘", None), ("두 장짜리로 활동지 만들어 줘", None), ("활동지 1~2쪽 만들어 줘", None), ("활동지 2쪽 이내로 만들어 줘", None), ("활동지 만들어 줘", "2: 유형과 분량: 활동지, 몇 쪽 (기본: 1~2쪽)"),
                                        ("2쪽짜리 글 읽고 푸는 활동지 만들어 줘", "2: 유형과 분량: 활동지, 몇 쪽 (기본: 1~2쪽)"), ("한 장짜리 시로 활동지 만들어 줘", "2: 유형과 분량: 활동지, 몇 쪽 (기본: 1~2쪽)")])
def test_type_and_pages_said_together(run, said, right):  # noqa: F811
    """"활동지 한 장"에서 쪽수만 읽고 유형 넷을 다시 묻게 했다. "2쪽짜리 글"은 학습지의 쪽수가 아니다 (r47의 둘째 검토)."""
    code, out = ask(run, "worksheet", "--said", said, "--ask", "1", "2: 유형과 분량: 활동지, 몇 쪽 (기본: 1~2쪽)", "3")
    assert (code == 0) == bool(right) and (right or "2번을 뺌" in out), out
    code, out = ask(run, "worksheet", "--said", said, "--ask", "1", "2", "3")
    assert right is None and "2번을 뺌" in out or _form(out) == [right], out


@pytest.mark.parametrize("said,blocked", [("3학년 수학 학습지 만들어 줘", False), ("5학년 수학 학습지 만들어 줘", True), ("중3 수학 학습지 만들어 줘", True), ("중학교 3학년 수학 학습지 만들어 줘", True), ("중학교 수학 3학년 학습지 만들어 줘", True)])
def test_a_grade_without_the_school_may_be_asked(run, said, blocked):  # noqa: F811
    code, out = ask(run, "worksheet", "--said", said, "--ask", "1: 학년, 단원·차시", "2", "3")
    assert (code == 1) == blocked, out
    assert ask(run, "worksheet", "--said", said, "--ask", "1: 단원·차시", "2", "3")[0] == 0


@pytest.mark.parametrize("skill,said,command", RIGHT + FINE)
def test_right_questions_pass(run, skill, said, command):  # noqa: F811
    code, out = say(run, skill, said, command)
    assert code == 0, out
    assert said not in answer(out)


WRONG = [   # (요청, 명령, 알림, 고친 꼴)
    (W, "중1 수학 활동지 만들어 줘", f"--ask {SHEET1} 2 3", "said_again", "2: 유형과 분량: 활동지, 몇 쪽 (기본: 1~2쪽)"),
    (W, "중1 수학 활동지 만들어 줘", f"--ask {SHEET1} 3", "said_missed", "2: 유형과 분량: 활동지, 몇 쪽 (기본: 1~2쪽)"), (W, "고1 통합사회 형성평가 2쪽짜리", f'--ask {SHEET1} "2: 유형과 분량: 형성평가, 몇 쪽" 3', "said_all", ""),
    (W, "초5 국어 독서 감상 학습지", f'--ask {SHEET1} "2: 유형과 분량: 활동지, 몇 쪽" 3', "said_type", "2"), (W, "초5 국어 독서 감상 학습지", f"--ask {SHEET1} 3", "said_missed", "2"), (W, "초5 국어 독서 감상 학습지 2쪽으로", f"--ask {SHEET1} 2 3", "said_again", TYPES.strip('"')),
    (W, "중1 수학 학습지 만들어 줘", "--ask 1,2,3", "said_again", SHEET1.strip('"')), (I, "중3 영어 시험 문제 좀", f"--ask {ITEM1} 2,3 --use 정기시험", "said_use", USE1.strip('"')), (I, "중3 영어 시험 문제 좀", f"--ask {ITEM1} 2,3 --use 형성평가", "said_use", USE1.strip('"')),
    (I, "고2 물리학 기말고사 20문항", "--ask 1,2,3 --use 모름", "said_use_told", ITEM1.strip('"')),
    (L, "중1 과학 지도안, 공개수업이야", '--ask "1: 단원 또는 주제" 2 3', "said_if_any", "세안 여부(기본은 약안), 학습 환경"),
    (L, "고1 사회 지도안, 세안으로. 공개수업이고 학습 환경은 태블릿", '--ask "1: 단원 또는 주제" 2 3', "said_if_any", "없음"), (P, "고1 한국사 PPT 15장으로", '--ask "1: 차시" 2,3,4', "said_all", ""), (P, "고1 한국사 PPT", '--ask "1: 차시" 3,4', "said_missed", "2"), (W, "중2 1학기 수학 부등식 학습지", '--ask "1: 교과, 차시" 2,3', "said_again", "1: 차시"), (L, "3/8차시 중2 과학 광합성 지도안", "--ask 2,3", "said_all", ""), (P, "학생들에게 나눠 줄 고1 수학 PPT", '--ask "1: 차시" 2,3,4', "said_all", ""),
    (R, "[9국01-03] 성취기준으로 중2 국어 발표 채점기준표", '--ask "1: 과제, 성취기준 (모르시면 찾아 드립니다)" 2,3 --use 채점기준표', "said_again", "1: 과제"),
    (I, "중2 과학 3단원 시험 문제 내 줘", "--ask 2,3 --use 정기시험", "said_use", "1: 용도(형성평가·단원평가·정기시험)"), (C, "6학년 담임인데 1학기 수학 진도표 필요해요", "--ask 1,2,3,5,6,7", "said_again", "1: 맡은 학급"), (C, "초5 실과 진도계획 주당 2시간", '--ask "1: 학기, 맡은 학급" 2,3,5,6,7', "said_all", ""), (C, "중2 과학 2학기 진도계획", "--ask 1,2,3,4,5,6,7", "said_again", "1: 맡은 학급")]


# B1 (2026-12-18): 여러 항목 번호(문항 2번, 수행평가 2번)에서 이미 말한 항목은 막지 않고 알린다. 알림의 고친 꼴과 --said-note를 따르면 끝난다
HINTED = [(I, "고2 물리학 기말고사 20문항", f"--ask {ITEM1} 2 3 --use 정기시험", f"--ask {ITEM1} {{}} 3 --use 정기시험", "2: 문항 구성" + PARTS.strip('"')[1:]),
          (R, "중2 국어 수행평가 채점기준표, 총점 20점", '--ask "1: 과제, 성취기준" 2 3 --use 채점기준표', '--ask "1: 과제, 성취기준" {} 3 --use 채점기준표', "2: 점수: 평가 영역 수와 영역별 점수"),
          (I, "고2 생명과학 기말고사 25문항 100점 만점으로", "--ask 2 3 --use 정기시험", "--ask {} 3 --use 정기시험", "2: 문항 구성: 선택형 ○문항(○지선다) + 서답형 ○문항 + 서술형 ○문항")]


@pytest.mark.parametrize("skill,said,command,after,form", HINTED)
def test_told_part_of_a_many_part_number_is_hinted_and_the_hint_ends_it(run, skill, said, command, after, form):  # noqa: F811
    code, out = say(run, skill, said, command)
    line = next((line for line in out.splitlines() if "이미 말한 것 같음(막지 않음)" in line), "")
    assert code == 0 and f'--ask "{form}' in line and "--said-note" in line and line not in answer(out), out
    fixed, notes = re.search(r'--ask "(2: [^"]+)"로 고치고', line)[1], re.findall(r'--said-note "([^"]+)"', line)          # r50: 항목마다 한 줄
    code, out = say(run, skill, said, after.format(shlex.quote(fixed)) + "".join(" --said-note " + shlex.quote(note) for note in notes))
    assert code == 0 and "이미 말한 것 같음" not in out, out


@pytest.mark.parametrize("skill,said,command,note,form", WRONG)
def test_wrong_questions_are_sent_back_and_the_told_form_passes(run, skill, said, command, note, form):  # noqa: F811
    """알림의 고친 꼴을 그대로 넣으면 통과한다."""
    code, out = say(run, skill, said, command)
    assert code == 1 and note in told(out) and form in out, out
    args = shlex.split(command)
    for _ in range(2):
        args = follow(args, out)
        code, out = say(run, skill, said, shlex.join(args))
        if code == 0:
            return
    pytest.fail(out)


def _numbers_in(value):
    return [re.match(r"\d+", line)[0] for line in ask_lines([value])]


def follow(args, out):
    """알림대로 고친 옵션들. 1번처럼 번호가 있는 꼴은 그 번호의 자리에 넣는다."""
    place = args.index("--ask")
    end = next((index for index in range(place + 1, len(args)) if args[index].startswith("--")), len(args))
    values = list(args[place + 1:end])
    for form in re.findall(r'--ask "(\d[^"]*)"', re.split("고친 질문 전체|옵션과 칸", out)[0]):          # 그 번호가 든 값 하나를 고친 꼴로 바꾼다
        number = re.match(r"\d+", form)[0]
        index = next((index for index, value in enumerate(values) if number in _numbers_in(value)), None)
        values = [*values, form] if index is None else [*values[:index], form, *values[index + 1:]]
    for gone in re.findall(r"--ask에서 (\d+)번을 뺌", out):
        values = [line for value in values for line in ask_lines([value]) if re.match(r"\d+", line)[0] != gone]
    rest = args[:place] + args[end:]
    use = re.search(r'--use "?(모름|정기시험|형성평가|단원평가)(?:"를|으로| --ask)', out)
    if use:
        rest[rest.index("--use") + 1] = use[1]
    if_any = re.search(r'--if-any "([^"]+)"를 더함', out)
    return ["--ask", *values, *rest, *(["--if-any", if_any[1]] if if_any else [])]


# ── 요청 문장 칸 ──

@pytest.mark.parametrize("skill", SKILLS[:7])
@pytest.mark.parametrize("said", [None, "", "교사의 요청 문장", "..."])
def test_request_is_needed_in_every_document_skill(run, skill, said):  # noqa: F811
    sections = {"종류": "질문", "질문": "2", "요청": said or ""}
    code, out = run(skill, sections)
    assert code == 1 and "--said" in out, out


def test_request_is_not_taken_for_records(run):  # noqa: F811
    """학생 정보가 명령에 들어가지 않게 한다. 알림도 받은 글을 되풀이하지 않는다."""
    for skill in SKILLS[7:]:
        code, out = run(skill, None, "--ask", "자료", "--said", "학생A 세특 써 줘")
        assert code == 1 and "학생A" not in out and "쓰지 않음" in out


def test_private_text_in_the_request_is_not_repeated(run):  # noqa: F811
    code, out = run(R, None, "--said", "채점기준표 만들어 줘 010-1234-5678", "--ask", "3", "--use", "채점기준표")
    assert code == 1 and "1234" not in out


# ── 검토(2026-12-18)에서 바른 질문을 막은 요청. 낱말은 있지만 그 항목을 말한 것이 아니다 ──
U23, MODEL = "--ask 2,3", f"--ask {USE1} 2,3 --use 모름"
NOT_TOLD = [
    (U, "중2 수학 1학기 일차함수 단원 설계해 줘", U23), (U, "고2 물리학 핵분열과 핵융합 단원 설계해 줘", U23), (U, "고2 영어 강조 구문 단원 설계", U23), (U, "다섯 단원 중 3단원 설계해 줘 수학", '--ask "1: 학년" 2,3'),
    (U, "수행과제 아이디어가 없어서 추천받고 싶어. 중3 국어 단원 설계", '--ask "1: 단원명" 2,3'), (L, "6학년 실과 올바른 세안 방법 지도안", U23), (L, "3학년 체육대회 준비 지도안", '--ask "1: 교과" 2,3'),
    *[(W, said, f'--ask {first} "2: 유형과 분량: 개념 정리 / 형성평가, 몇 쪽 (기본: 개념 정리, 1~2쪽)" 3') for said, first in (("개념 정리랑 형성평가 만들어 줘. 중1 과학 힘의 작용이야", ""), ("고1 통합과학 개념 정리와 형성평가 만들어 줘", SHEET1))],
    (W, "활동지 만들었는데 이번에는 형성평가도 하나 만들어 줘", '--ask 1 "2: 유형과 분량: 형성평가, 몇 쪽 (기본: 1~2쪽)" 3'), (W, "중2 과학 활동지 필요 없고 개념 정리만 있으면 돼", '--ask "2: 유형과 분량: 개념 정리, 몇 쪽 (기본: 1~2쪽)" 3'),
    *[(W, said, U23) for said in ("수학 교과서 45쪽으로 학습지 만들어 줘", "교과서 3장 학습지 만들어 줘", "중3 학습지 만들어 줘, 교과서는 78쪽에서 81쪽", "본문 12쪽 분량을 읽기 학습지로")],
    *[(W, said, '--ask "2: 유형과 분량: 활동지, 몇 쪽 (기본: 1~2쪽)" 3') for said in ("6학년 수학익힘 34, 35쪽 활동지 만들어 줘", "사진 2장으로 시작하는 활동지 만들어 줘", "10쪽 정도 되는 소설을 읽고 하는 활동지 만들어 줘")],
    *[(W, said, '--ask "1: 학년, 단원·차시" 3') for said in ("수학 활동지 한 장만 부탁해요", "수학 활동지 딱 한 장, 쉽게", "수학 활동지 한 장이면 돼")],
    *[(W, said, "--ask 3") for said in ("중2 과학 광합성 활동지 한 장", "조선 후기 학습지 빈칸 뚫어서 1장으로 만들어 줘")],
    (W, "중2 과학 빈칸 채우기 학습지 하나 필요해", '--ask "2: 유형과 분량: 개념 정리, 몇 쪽 (기본: 1~2쪽)" 3'), (W, "중1 때 배운 일차방정식 복습 학습지 만들어 줘", '--ask "1: 학년, 단원·차시" "2: 유형과 분량: 복습, 몇 쪽 (기본: 1~2쪽)" 3'),
    *[(U, f"수행과제는 {said}. 중2 과학 단원 설계", '--ask "1: 단원명" 2,3') for said in ("아직 못 정했어요", "고민 중이에요", "뭐가 좋을까요", "미정입니다", "같이 정하고 싶어요")],
    *[(P, said, '--ask "1: 차시" 2,3,4') for said in ("학생들한테 나눠 줄 활동지랑 중2 과학 수업 PPT 만들어 줘", "10장짜리 PPT가 있는데 마음에 안 들어서 새로 만들고 싶어")],
    *[(C, f"중2 과학 2학기 진도계획. {said}", '--ask "1: 맡은 학급" 2,3,4,5,6,7') for said in ("첫째 주 2시간은 오리엔테이션으로 빼 주세요", "매주 1시간은 실험실 수업이야")],
    (R, "과제 두 개고 하나당 20점 만점이야. 채점기준표", "--ask 1,2,3 --use 채점기준표"),
    (W, "과학 교과서 여섯 단원 중 2단원 학습지 만들어 줘", '--ask "1: 학년" 2,3'), (W, "국어 8차시 중 5번째 시간에 쓸 학습지", '--ask "1: 학년" 2,3'), (W, "중2 영어 활동지 2p짜리로", f"--ask {SHEET1} 3"), *[(W, said, "--ask 3") for said in ("중2 영어 개념 정리 한 면짜리로 만들어 줘",)],
    *[(P, said, '--ask "1: 차시" 2,3,4') for said in ("사진 5장 정도 넣어서 초4 사회 PPT 만들어 줘", "교과서 2장으로 고1 통합사회 PPT 만들어 줘", "기존 PPT 20장인데 줄여서 중2 사회 수업용으로", "학습지 2장으로 정리한 내용을 고1 한국사 PPT로")],
    *[(P, said, f'--ask {SHEET1} 3,4') for said in ("중3 역사 PPT 스무 장으로 만들어 줘", "중3 역사 수업 PPT 열다섯 장 정도", "중3 역사 수업 PPT 20p로")],
    *[(I, said, MODEL) for said in ("지난 중간고사에서 많이 틀린 유형으로 중3 영어 문제 만들어 줘", "중간고사 이후에 배운 내용으로 고1 문제 만들어 줘", "기말고사 보기 전에 풀릴 중2 과학 문제 만들어 줘", "기말고사 수준으로 중2 수학 문제 만들어 줘")],
    (I, "어려운 문제 3문항 포함해서 고1 수학 중간고사 출제해 줘", f"--ask {ITEM1} 2,3 --use 정기시험"), (I, "2027학년도 수능 기출처럼 고2 문학 단원평가 만들어 줘", f"--ask {ITEM1} 2 --use 단원평가"),
    (C, "3학년 사회 진도표 만들어 주세요", '--ask "1: 학교급, 학기, 학점, 맡은 학급" 2,3,4,5,6,7'), (C, "고등학교 화학 진도계획. 학기 중 5월에 수학여행이 있어", '--ask "1: 학교급·학년, 학기, 학점, 맡은 학급" 2,3,4,5,6,7'),
    *[(R, said, '--ask "1: 성취기준 (모르시면 찾아 드립니다)" 2,3 --use 채점기준표') for said in ("평가 영역마다 10점 만점으로 중2 국어 토론 채점기준표", "지필 60점 만점, 수행은 아직 안 정했어. 과학 실험 채점기준표", "작년에 총점 20점이었는데 올해는 바뀔 것 같아. 채점기준표")]]


@pytest.mark.parametrize("skill,said,command", NOT_TOLD)
def test_a_word_alone_does_not_block_a_right_question(run, skill, said, command):  # noqa: F811
    code, out = say(run, skill, said, command)
    assert code == 0, out


def test_wrongly_read_request_has_a_way_through(run):  # noqa: F811
    """잘못 읽어 막아도 까닭을 적으면 지나간다. 까닭은 답변에 나가지 않고, 다른 항목과 짐작한 용도는 그대로 막는다."""
    said, command = "중1 수학 활동지 만들어 줘. 2쪽으로", f'--ask {SHEET1} "2: 유형과 분량: 활동지, 몇 쪽 (기본: 1~2쪽)" 3'
    assert "쪽수: 까닭" in say(run, W, said, command)[1]
    code, out = say(run, W, said, command + ' --said-note "쪽수: 자료의 두 번째 쪽을 말함"')
    assert code == 0 and "두 번째" not in answer(out)
    assert say(run, W, said, command + ' --said-note "학년: 자료의 학년을 말함"')[0] == 1
    assert say(run, I, "중3 영어 시험 문제 좀", f'--ask {ITEM1} 2,3 --use 정기시험 --said-note "용도: 시험이라고 말함"')[0] == 1
    assert run("subject-record", None, "--ask", "자료", "--said-note", "학년: 중학교")[0] == 1


# ── 알림대로 하면 풀린다 ("복습: 까닭"을 적으라고 하고 "유형"만 읽던 일, 2026-12-18) ──
EVERY = sorted({(skill, said) for skill, said, *_ in RIGHT + FINE + WRONG + NOT_TOLD} | {(W, "중3 사회 수업에서 쓸 복습 학습지 만들어 줘")})


def numbers(skill):
    return [str(number) for number in range(1, len(load_source(skill).ask.items) + 1)]


def notes_of(out):
    """(알림의 종류와 번호, 알림 글). 같은 알림이 남았는지 볼 때 쓴다."""
    marks = ("교사가 이미 말한 것이 있음", "교사가 이미 말함", "요청에 없는데 묻지 않음", "요청에 없는 유형", "짐작하지 않고", "용도를 이미", "학년도를 이미", '"있으면" 줄에')
    lines = [line for line in out.splitlines() if line.startswith("- ")]
    return {(mark, (re.match(r"- (\d*)", line) or [""])[1]): line for line in lines for mark in marks if mark in line}


@pytest.mark.parametrize("skill,said", EVERY)
def test_following_a_note_makes_that_note_go_away(run, skill, said):  # noqa: F811
    """모두 묻는 명령과 하나씩 뺀 명령에서 나온 알림마다, 적힌 이름과 고친 꼴을 그대로 꺼내 다시 돌린다."""
    every, uses = numbers(skill), {I: ("모름", "정기시험", "형성평가"), R: ("채점기준표",)}.get(skill, ("",))
    for use in uses:
        for asks in [every, *([number for number in every if number != gone] for gone in every)]:
            command = f"--ask {' '.join(asks)}" + (f" --use {use}" if use else "")
            for mark, line in notes_of(say(run, skill, said, command)[1]).items():
                names = re.findall(r'"([^":]+): 까닭"', line)
                if names:
                    vague = " --said-note " + " ".join(f'"{name}: 다른 것을 말함"' for name in names)
                    if mark[0] == "요청에 없는데 묻지 않음":          # 요청의 말을 대지 않은 까닭으로는 묻지 않고 넘어갈 수 없다
                        assert mark in notes_of(say(run, skill, said, command + vague)[1]), line
                        if all(map(NOT_PROOF.match, said.rstrip(".").split())):
                            continue          # 학년, 교과, 부탁하는 말은 단원을 말한 증거가 아니다
                        if set(names) <= VALUE_NAMES and not VALUE_TOKEN.search(said):
                            continue          # 값 항목은 요청의 수와 단위만 까닭이 된다 (r48 넷째 검토 A12)
                        vague = " --said-note " + " ".join(f'"{name}: {said}"' for name in names)
                    again = say(run, skill, said, command + vague)[1]
                    left = re.findall(r'"([^":]+): 까닭"', notes_of(again).get(mark, ""))
                    proven = {name for name in names if name not in VALUE_NAMES or VALUE_TOKEN.search(said)}          # 값 항목은 수와 단위가 있어야 풀린다
                    assert (mark not in notes_of(again) or mark[0] == "요청에 없는데 묻지 않음" and not proven & set(left)) and "읽지 못한 줄" not in again, f"{line}\n{again}"
                    told_items = re.search(r"(?:있음|말함)\(([^)]*)\)", line)
                    assert not told_items or len(told_items[1].split(", ")) == len(names), line          # 알린 항목마다 적을 이름이 있다
                if "--ask" in line or "--use" in line or "--if-any" in line:
                    fixed = follow(shlex.split(command), line)
                    again = say(run, skill, said, shlex.join(fixed))[1]
                    assert mark not in notes_of(again), f"{line}\n{fixed}\n{again}"


@pytest.mark.parametrize("name,ok", [("유형", True), ("복습", True), ("복습지", False)])
def test_names_in_the_note_are_read_or_told(run, name, ok):  # noqa: F811
    code, out = say(run, W, "중3 사회 수업에서 쓸 복습 학습지 만들어 줘", f'--ask {SHEET1} 2,3 --said-note "{name}: 지난 시간 이야기임"')
    assert (code == 0) == ok and (ok or "쓸 수 있는 이름" in out), out


# ── 학년도 ──

@pytest.mark.parametrize("said,year,note", [
    ("중간고사 문제 내 줘", "ask", ""), ("다음 주 중간고사 문제 내 줘", "교사가 말함: 다음 주 시험", "said_year_new"), ("오늘은 2026년 12월 3일이야. 중간고사 문제", "교사가 말함: 2026년", "said_year_new"),
    ("2027학년도 중간고사 문제", "ask", "said_year_told"), ("내년 학년도 중간고사 문제", "ask", "said_year_told"), ("다음 학년도 중간고사 문제", "ask", "said_year_told"), ("내년에 쓸 중간고사 문제", "교사가 말함: 내년", ""), ("2027학년도 중간고사 문제", "교사가 말함: 2027학년도", "")])
def test_school_year(run, said, year, note):  # noqa: F811
    code, out = run(I, None, "--said", said, "--ask", "1,2,3", "--use", "정기시험", "--year", year, today=DECEMBER)
    assert (code, told(out)) == ((1, {note}) if note else (0, set())), out


@pytest.mark.parametrize("skill,use", [(R, "채점기준표"), (I, "단원평가")])
@pytest.mark.parametrize("today,asks,year,ok", [(DECEMBER, "3" , "기본값", False), (DECEMBER, "", "기본값", True), (DECEMBER, "2", "묻기", True), (DECEMBER, "2", "교사가 말함: 내년", True), ("2026-05-12", "2", "기본값", True)])
def test_draft_with_questions_does_not_settle_the_year(run, skill, use, today, asks, year, ok):  # noqa: F811
    """수행평가 초안 두 번 모두 12월에 학년도를 묻지 않은 글이 통과했다 (2026-12-18)."""
    sections = {"종류": "결과", "용도": use, "학년도": year, "기본값": "- 학년도: 2026학년도", "본문": "구성"}
    code, out = run(skill, {**sections, "질문": asks} if asks else sections, today=today)
    assert (code == 0) == ok, out
    assert ok or '"묻기"' in out

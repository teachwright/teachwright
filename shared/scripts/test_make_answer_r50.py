"""r50 (main 결정 2026-12-18, 바129): 여러 항목 번호에서 인용이 지나게 하는 단위를 "번호"에서 "항목"으로 바꾼다.

- --said-note는 항목 이름마다 한 줄이다. 도구는 인용이 요청에 그대로 있는지와, 인용 안에 그 항목의 확실한 표지가 있는지를 글자로 본다.
- 인용으로 덮지 못한 항목은 반드시 묻는다. "쓸 명령"도 덮은 항목은 note로, 남은 항목은 --ask로 보인다.
- 범위처럼 표지가 없는 항목은 note로 지나지 못한다. 번호가 아예 필요 없다는 말만 번호 이름의 note로 지난다.

r49에서는 이 파일의 시험이 실패한다(인용 하나로 번호 전체가 지나갔다). 이름과 요청은 모두 지어낸 것이다."""

import itertools
import re
import shlex

import pytest

from answer_items import PAREN, shape_of
from answer_parts import ITEMS, told_items
from answer_sources import load_source
from test_make_answer import answer, run  # noqa: F401  (run은 pytest 도구)

ITEM, RUBRIC, UNIT, COURSE = "assessment-items", "rubric", "unit-design", "course-plan"
# 번호마다: (요청 머리, 다른 번호의 질문, 옵션, 항목마다 표지가 든 말 — 범위처럼 표지가 없는 항목은 없음)
PLACES = {
    (ITEM, 2): ("고2 수학 기말고사 문제 만들어 줘", ["1: 출제 범위", "3"], ["--use", "정기시험"],
                {"총 문항 수": "총 25문항", "선택형 문항 수": "선택형 18문항", "서답형 문항 수": "서답형 4문항", "서술형 문항 수": "서술형 3문항", "배점 또는 총점": "문항마다 4점"}),
    (RUBRIC, 2): ("중1 미술 수행평가 채점기준표 만들어 줘", ["1: 과제, 성취기준", "3"], ["--use", "채점기준표"],
                  {"총점": "총점 30점", "평가 영역 수": "3개 영역", "영역별 점수": "영역별 10점씩", "참여하지 않은 학생의 점수": "미제출은 6점"}),
    (UNIT, 2): ("중2 수학 '일차함수' 단원 설계해 줘", ["3"], [], {"단원 차시 수": "단원 12차시", "한 학기 차시 기준": "한 학기 68차시"}),
    (COURSE, 4): ("고2 화학1 1학기 4학점 3개 반 진도표", ["2", "3", "5", "6", "7"], [], {"정기시험 날짜": "중간고사 4월 27일 기말고사 7월 1일"}),
    (COURSE, 5): ("고2 화학1 1학기 4학점 3개 반 진도표", ["2", "3", "4", "6", "7"], [], {"배정 교육": "안전교육", "교육 시기": "안전교육은 5월 둘째 주", "교육 시간": "안전교육은 2시간"}),
    (COURSE, 6): ("고2 화학1 1학기 4학점 3개 반 진도표", ["2", "3", "4", "5", "7"], [], {"수행평가 과제 이름": "수행평가는 실험 보고서", "수행평가 시기": "수행평가는 6월 첫째 주"})}
MADE_UP = "교사가 이미 정했어요"


def ask(run, skill, said, *options):  # noqa: F811
    return run(skill, None, "--said", said, *options)


def bare(part: str) -> str:
    return PAREN.sub("", part).strip()


def names_of(place: tuple[str, int]) -> list[str]:
    return [part.strip() for part in shape_of(load_source(place[0]).ask.items[place[1] - 1]).parts[::2]]


def heads(place: tuple[str, int]) -> dict[str, str]:
    """note 이름 -> 원본 항목 이름."""
    names = names_of(place)
    return {name: next(part for part in names if part.startswith(key)) for name, key, _ in ITEMS[place]}


def asks_with(place: tuple[str, int], kept: tuple[str, ...]) -> list[str]:
    skill, number = place
    shape = shape_of(load_source(skill).ask.items[number - 1])
    mine = [f"{number}: {shape.shared}{', '.join(bare(part) for part in kept)}"] if kept else []
    rest = [line for line in PLACES[place][1] if re.match(r"\d+", line)[0] != str(number)]
    return sorted([*rest, *mine], key=lambda line: int(re.match(r"\d+", line)[0]))


def command(out: str, label: str) -> list[str] | None:
    line = re.search(rf"{label}: (--ask .+?) \(다른 옵션은", out)
    return shlex.split(line[1]) if line else None


def said_of(place: tuple[str, int], told: tuple[str, ...]) -> str:
    head, _, _, marks = PLACES[place]
    return ". ".join([head, *(marks[name] for name in told)])


def cases():
    """번호마다, 요청이 말한 항목(표지가 든 말)의 모든 부분 조합 x AI가 물은 항목의 모든 부분 조합 (다 물은 것 제외)."""
    for place, (_, _, _, marks) in PLACES.items():
        names = names_of(place)
        for told_size in range(len(marks) + 1):
            for told in itertools.combinations(marks, told_size):
                for size in range(len(names)):
                    for kept in itertools.combinations(names, size):
                        yield place, told, kept


IMPLIED = {(ITEM, 2): (("선택형", "서답형", "서술형"), ("총 ○문항",))}          # 앞 항목이 다 정해지면 뒤 항목도 정해진다


def lost(place: tuple[str, int], told: tuple[str, ...], done: str) -> list[str]:
    """교사가 말하지 않았는데 완성본에 없는 항목."""
    said = said_of(place, told)          # 다른 항목의 말에 든 값도 말한 것이다 ("안전교육은 5월 둘째 주"의 "안전교육")
    have = {heads(place)[name] for name, value in PLACES[place][3].items() if value in said} | {name for name in names_of(place) if bare(name) in answer(done)}
    given, implied = IMPLIED.get(place, ((), ()))
    have |= set(implied) if all(any(name.startswith(word) for name in have) for word in given) and given else set()
    asked_points = place == (RUBRIC, 2) and "영역별 점수" in answer(done)          # 영역별 점수를 물으면 그 답에 총점과 영역 수가 든다 (answer_items.asked_part). 인용("영역별 10점씩")으로는 아니다
    have |= {"총점", "평가 영역 수"} if asked_points else set()
    have |= {heads(place)["총점"]} if place == (RUBRIC, 2) and {"평가 영역 수", "영역별 점수"} <= set(told) else set()          # 영역 수 × 영역별 점수로 총점이 정해진다 (바149 C, r57)
    return [bare(name) for name in names_of(place) if name not in have]


@pytest.mark.parametrize("place, told, kept", list(cases()))
def test_following_either_command_never_drops_an_item_the_teacher_did_not_say(run, place, told, kept):  # noqa: F811
    """모든 조합: 막히면, 고친 질문 전체와 쓸 명령 어느 쪽을 따라도 끝나고, 교사가 말하지 않은 항목은 하나도 빠지지 않는다."""
    skill, number = place
    said, options = said_of(place, told), PLACES[place][2]
    code, out = ask(run, skill, said, "--ask", *asks_with(place, kept), *options)
    if code == 0:
        assert not lost(place, told, out), out
        return
    assert re.search(rf"(?m)^- {number}번의 .+을\(를\) 묻지 않음", out), out
    for label in ("고친 질문 전체", "교사가 요청에서 이미 말했으면 쓸 명령"):
        follow = command(out, label)
        if follow is None:
            assert label != "고친 질문 전체", out
            continue
        code, done = ask(run, skill, said, *follow, *options)
        assert code == 0 and not lost(place, told, done), (label, follow, done)


@pytest.mark.parametrize("place", list(PLACES))
def test_quote_command_notes_with_made_up_words_are_refused(run, place):  # noqa: F811
    """쓸 명령의 인용을 지어낸 말로 바꾸면 받지 않는다."""
    skill, number = place
    said, options = said_of(place, tuple(PLACES[place][3])), PLACES[place][2]
    out = ask(run, skill, said, "--ask", *asks_with(place, ()), *options)[1]
    follow = command(out, "교사가 요청에서 이미 말했으면 쓸 명령")
    assert follow, out
    made_up = [re.sub(r":.*", f": {MADE_UP}", part) if index and follow[index - 1] == "--said-note" else part for index, part in enumerate(follow)]
    code, wrong = ask(run, skill, said, *made_up, *options)
    assert code == 1 and "를 받지 않음: 요청을 글자 그대로 옮긴 말이 아님" in wrong, wrong


PARTIAL = [   # 일부 항목만 담긴 인용으로 번호 전체를 지나려는 꼴: (번호, 요청, 다른 번호, 옵션, 번호 이름의 인용, 빠지면 안 되는 항목)
    ((ITEM, 2), "고2 수학 기말고사 25문항 만들어 줘", ["1: 출제 범위", "3"], ["--use", "정기시험"], "기말고사 25문항", ["선택형", "배점 또는 총점"]),
    ((RUBRIC, 2), "중1 미술 수행평가 채점기준표, 3개 영역으로 나눠서 30점 만점", ["1: 과제, 성취기준", "3"], ["--use", "채점기준표"], "3개 영역으로 나눠서 30점 만점", ["영역별 점수", "참여하지 않은"]),
    ((UNIT, 2), "중2 수학 '일차함수' 단원 12차시로 설계해 줘", ["3"], [], "단원 12차시로", ["한 학기 차시 기준"]),
    ((COURSE, 4), "고2 화학1 1학기 진도표, 중간고사는 4월 넷째 주야", ["1: 학점, 맡은 학급", "2", "3", "5", "6", "7"], [], "중간고사는 4월 넷째 주야", ["범위"]),
    ((COURSE, 5), "고2 화학1 1학기 진도표, 안전교육 넣어 줘", ["1: 학점, 맡은 학급", "2", "3", "4", "6", "7"], [], "안전교육 넣어 줘", ["시기", "시간"]),
    ((COURSE, 6), "고2 화학1 1학기 진도표, 수행평가는 실험 보고서야", ["1: 학점, 맡은 학급", "2", "3", "4", "5", "7"], [], "수행평가는 실험 보고서야", ["시기"])]


@pytest.mark.parametrize("place, said, asks, options, quote, kept", PARTIAL, ids=[f"{skill}-{number}" for (skill, number), *_ in PARTIAL])
def test_a_quote_with_some_items_never_passes_the_whole_number(run, place, said, asks, options, quote, kept):  # noqa: F811
    """번호 이름의 note도, 말하지 않은 항목 이름에 붙인 note도 받지 않는다. 쓸 명령을 따르면 말하지 않은 항목은 남는다."""
    skill, number = place
    whole = re.split(r"[:(—]", load_source(skill).ask.items[number - 1])[0].strip().rstrip("?")
    code, out = ask(run, skill, said, "--ask", *asks, *options, "--said-note", f"{whole}: {quote}")
    assert code == 1 and f'"{whole}: …"를 받지 않음' in out, out
    unsaid = next(name for name, key, _ in ITEMS[place] if any(word in name or name.startswith(word) for word in kept))
    code, out = ask(run, skill, said, "--ask", *asks, *options, "--said-note", f"{unsaid}: {quote}")
    assert code == 1 and f'"{unsaid}: …"를 받지 않음' in out, out
    follow = command(out, "교사가 요청에서 이미 말했으면 쓸 명령") or command(out, "고친 질문 전체")
    code, done = ask(run, skill, said, *follow, *options)
    assert code == 0 and all(word in answer(done) for word in kept), done


MAIN_CASES = [   # main이 r49에서 재현한 세 경우 (모두 PASS였고 괄호 안 항목이 빠졌다)
    (ITEM, "고2 수학 기말고사 25문항 만들어 줘", ["--use", "정기시험", "--ask", "1: 출제 범위", "3", "--said-note", "문항 구성: 기말고사 25문항"], ["선택형", "배점 또는 총점"]),
    (RUBRIC, "중1 미술 수행평가 채점기준표, 3개 영역으로 나눠서 30점 만점", ["--use", "채점기준표", "--ask", "1: 과제, 성취기준", "3", "--said-note", "점수: 3개 영역으로 나눠서 30점 만점"], ["영역별 점수", "참여하지 않은"]),
    (COURSE, "고2 화학1 1학기 진도표, 중간고사는 4월 넷째 주야", ["--ask", "1: 학점, 맡은 학급", "2,3,5,6,7", "--said-note", "정기시험 날짜와 범위: 중간고사는 4월 넷째 주야"], ["범위"])]


@pytest.mark.parametrize("skill, said, options, kept", MAIN_CASES, ids=[case[0] for case in MAIN_CASES])
def test_main_r49_cases_are_blocked_and_the_commands_keep_the_items(run, skill, said, options, kept):  # noqa: F811
    code, out = ask(run, skill, said, *options)
    assert code == 1, out
    use = options[options.index("--use"):options.index("--use") + 2] if "--use" in options else []
    for label in ("고친 질문 전체", "교사가 요청에서 이미 말했으면 쓸 명령"):
        follow = command(out, label)
        if follow:
            code, done = ask(run, skill, said, *follow, *use)
            assert code == 0 and all(word in answer(done) for word in kept), (label, done)


@pytest.mark.parametrize("said", ["중2 과학 진도표. 자유학기라 시험 없어요", "초5 수학 1학기 진도표", "중3 과학 1학기 진도표. 이번 학기는 지필 없어요"])
def test_a_number_that_is_not_needed_passes_with_the_number_note(run, said):  # noqa: F811
    """번호가 아예 필요 없다는 말은 번호 이름의 note 한 줄로 지난다. 그 말이 없는 인용은 받지 않는다."""
    quote = re.search(r"자유학기라 시험 없어요|초5 수학|지필 없어요", said)[0]
    base = ["--ask", "1: 맡은 학급", "2", "3", "5", "6", "7"]
    assert ask(run, COURSE, said, *base, "--said-note", f"정기시험 날짜와 범위: {quote}")[0] == 0
    code, out = ask(run, COURSE, said, *base, "--said-note", "정기시험 날짜와 범위: 1학기 진도표")
    assert code == 1, out


def test_the_range_has_no_sign_and_is_always_asked(run):  # noqa: F811
    said = "고2 화학1 1학기 진도표, 중간고사 범위는 2단원까지, 기말은 4단원까지"
    code, out = ask(run, COURSE, said, "--ask", "1: 학점, 맡은 학급", "2,3,5,6,7", "--said-note", "정기시험 범위: 중간고사 범위는 2단원까지")
    assert code == 1 and "표지를 정할 수 없어 늘 묻는 항목" in out, out


def test_hint_uses_item_notes_and_following_it_passes(run):  # noqa: F811
    """막지 않는 알림도 항목마다의 note를 주고, 그대로 따르면 지나며 말하지 않은 항목은 남는다."""
    said = "중1 미술 수행평가 채점기준표, 3개 영역으로 나눠서 30점 만점"
    out = ask(run, RUBRIC, said, "--use", "채점기준표", "--ask", "1: 과제, 성취기준", "2", "3")[1]
    hint = next(line for line in out.splitlines() if "이미 말한 것 같음" in line)
    fixed = re.search(r'맞으면 --ask "([^"]+)"', hint)[1]
    notes = re.findall(r'--said-note "([^"]+)"', hint)
    assert sorted(note.split(":")[0] for note in notes) == ["총점", "평가 영역 수"], hint
    code, done = ask(run, RUBRIC, said, "--use", "채점기준표", "--ask", "1: 과제, 성취기준", fixed, "3", *[part for note in notes for part in ("--said-note", note)])
    assert code == 0 and "영역별 점수" in answer(done) and "참여하지 않은" in answer(done), done
    assert "이미 말한 것 같음" not in done, done          # 이미 note로 받은 항목은 다시 알리지 않는다


@pytest.mark.parametrize("said, number, quote", [
    ("고2 화학1 1학기 진도표. 5월 시험은 없어요. 기말고사만 봐요", 4, "시험은 없어요"),
    ("고2 화학1 1학기 진도표. 1차 지필고사는 안 봐요. 2차 지필고사만 봐요", 4, "지필고사는 안 봐요"),
    ("중1 수학 1학기 진도표. 초6 복습 2주 포함", 4, "초6"),
    ("고2 화학1 1학기 진도표. 수행평가는 없다가 올해 생겼어요", 6, "수행평가는 없다가"),
    ("고2 화학1 1학기 진도표. 수행평가 안 하는 주는 없어요", 6, "수행평가 안 하는 주는 없어요")])
def test_words_around_a_none_quote_take_it_back(run, said, number, quote):  # noqa: F811
    """한 시험만 없거나 만들 학년이 아닌 초등을 말한 글은 번호가 필요 없다는 말이 아니다: 번호 이름의 note를 받지 않는다."""
    names = {4: "정기시험 날짜와 범위", 6: "수행평가 과제 이름과 시기"}
    base = ["--ask", "1: 맡은 학급", *[str(other) for other in (2, 3, 4, 5, 6, 7) if other != number]]
    code, out = ask(run, COURSE, said, *base, "--said-note", f"{names[number]}: {quote}")
    assert code == 1 and f'"{names[number]}: …"를 받지 않음' in out, out


@pytest.mark.parametrize("said, told", [
    ("중2 수학 2학기 '일차함수' 단원 12차시 단원 설계", ["단원 차시 수"]),          # "2학기"를 잘라 "학기"로 읽지 않는다
    ("중2 수학 '일차함수' 단원 설계, 한 학기 68차시예요", ["한 학기 차시 기준"]),
    ("고2 문학 단원 설계, 주당 4시간, 단원 9차시", ["단원 차시 수", "한 학기 차시 기준"])])
def test_unit_hours_read_the_word_before_the_cut(said, told):
    assert sorted(told_items(said, (UNIT, 2))) == sorted(told)


C4, C5, C6 = (COURSE, 4), (COURSE, 5), (COURSE, 6)
TYPES3 = ("선택형 문항 수", "서답형 문항 수", "서술형 문항 수")
# r50 독립 검토(2026-12-18): 표지가 그 항목의 말과 묶이지 않아, 말하지 않은 항목이나 번호 전체가 쓸 명령·알림으로 지나가던 요청. (번호, 요청, 말했다고 보면 안 되는 항목. "*"는 번호 전체)
NOT_TOLD = [
    ("H1", (ITEM, 2), "고2 수학 기말고사 주관식 만들어 줘", TYPES3 + ("총 문항 수",)), ("H1", (ITEM, 2), "고2 수학 기말고사, 난이도 다양하게 서술형 포함", TYPES3),
    ("H1", (ITEM, 2), "고2 수학 기말고사, 다만 객관식도 조금", TYPES3),
    ("H2", C4, "중2 과학 1학기 진도표, 학기 초 2주는 오리엔테이션", ("*",)), ("H2", C4, "중1 수학 1학기 진도표. 초등 연계 단원 먼저", ("*",)),
    ("H2", C4, "중1 수학 1학기 진도표. 6학년 2학기 내용 복습 2주 포함", ("*",)), ("H2", C4, "중1 과학 1학기 진도표. 올해는 자유학기가 2학기라서 1학기는 시험 봐요", ("*",)),
    ("H2", C4, "고2 화학1 1학기 진도표, 시험 부담 없이 여유 있게", ("*",)), ("H2", C4, "고2 화학1 1학기 진도표, 2학기엔 시험 없어요", ("*",)),
    ("H2", C4, "고2 화학1 1학기 진도표. 5월엔 시험 없어요. 7월에 한 번 봐요", ("*",)), ("H2", C4, "고2 화학1 1학기 진도표 급해요, 이번 주는 시험 없어요", ("*",)),
    ("H2", C4, "고2 화학1 1학기 진도표, 중간고사가 끝나면 이후로 시험 없어요", ("*",)),
    ("H3", C5, "고2 화학1 1학기 진도표. 안전교육은 없어요. 성교육만 넣어 줘", ("*", "교육 시기", "교육 시간")), ("H3", C5, "고2 화학1 1학기 진도표, 3단원은 교육과정에 없어서 빼 줘", ("*", "배정 교육")),
    ("H3", C6, "고2 화학1 1학기 진도표. 중간 전 수행은 없어요. 기말 전에만 해요", ("*",)), ("H3", C6, "고2 화학1 1학기 진도표, 수행평가 걱정 없이 진도 위주로", ("*",)),
    ("H4", (UNIT, 2), "중2 수학 '일차함수' 단원 설계해 줘. 1학기 68차시예요", ("단원 차시 수",)), ("H4", (UNIT, 2), "중2 수학 단원 설계, 2학기는 68차시", ("단원 차시 수",)),
    ("H4", (UNIT, 2), "중2 수학 단원 설계, 연간 136시간이에요", ("단원 차시 수",)), ("H4", (UNIT, 2), "중2 수학 단원 설계, 블록수업이라 한 번에 2차시씩", ("단원 차시 수",)),
    ("H5", C4, "고2 화학1 1학기 진도표, 중간고사는 4월 넷째 주 기말은 미정", ("정기시험 날짜",)), ("H5", C4, "고2 화학1 1학기 진도표, 중간고사 4월 27일, 기말은 아직 몰라", ("정기시험 날짜",)),
    ("H5", C4, "고2 화학1 1학기 17주 진도표, 7월 방학 전까지", ("정기시험 날짜",)),
    ("M1", (ITEM, 2), "고2 화학1 문제 만들어 줘, 기말고사용", ("총 문항 수",)), ("M1", (ITEM, 2), "고2 화학1 기말고사 문제. 지난번 평균이 45점이라 쉽게", ("배점 또는 총점",)),
    ("M1", (ITEM, 2), "고2 화학1 기말고사 문제. 객관식은 20문항", ("총 문항 수",)), ("M1", (ITEM, 2), "고2 화학1 기말고사 마지막 두 문제는 서술형으로", ("총 문항 수",)),
    ("M1", (ITEM, 2), "고2 화학1 기말고사 단원마다 한 문제씩은 고난도로", ("총 문항 수",)), ("M1", (ITEM, 2), "고2 화학1 기말고사. 객관식 4지선다로", ("선택형 문항 수",)),
    ("M2", (RUBRIC, 2), "중2 미술 수행평가 채점기준표. 총 3차시 프로젝트야", ("총점",)), ("M2", (RUBRIC, 2), "중2 미술 수행평가 채점기준표 만들어 줘. 총 3개 영역으로", ("총점",)),
    ("M2", (RUBRIC, 2), "중2 기준으로 미술 수행평가 채점기준표 만들어 줘", ("평가 영역 수",)), ("M2", (RUBRIC, 2), "중2 미술 채점기준표. 상중하 단계마다 2점씩 차이 나게", ("영역별 점수",)),
    ("M2", (RUBRIC, 2), "중2 미술 채점기준표. 수준은 최저 1점부터 최고 5점", ("참여하지 않은 학생의 점수",)),
    ("M3", C6, "고2 화학1 1학기 진도표, 방학 전에 실험 많이 넣어 줘", ("수행평가 과제 이름", "수행평가 시기")),
    ("M3", C5, "고2 화학1 1학기 주 4시간 진도표, 도교육청 학사일정 기준", ("배정 교육", "교육 시간")),
    ("M3", C5, "고2 화학1 1학기 진도표, 중간고사 4월 27일, 기말은 아직 몰라", ("교육 시기",)), ("M3", C6, "고2 화학1 1학기 진도표, 학기 초 2주는 오리엔테이션", ("수행평가 시기",)),
    ("M4", (UNIT, 2), "중2 수학 일차함수 단원 설계, 2학기 12차시로", ("한 학기 차시 기준", "단원 차시 수")),
    ("L1", (ITEM, 2), "고2 화학 기말 작년엔 총 25문항이었는데 올해는 줄이고 싶어요", ("총 문항 수",)),
    ("둘째", (ITEM, 2), "중2 과학 단원평가 문제, 객관식 15개 서술형 3개", ())]


@pytest.mark.parametrize("finding, place, said, wrong", NOT_TOLD, ids=[f"{case[0]}-{index}" for index, case in enumerate(NOT_TOLD)])
def test_review_requests_do_not_tell_items_they_do_not_say(finding, place, said, wrong):
    told = told_items(said, place)
    assert not set(wrong) & set(told), (finding, told)


def test_review_two_types_are_read_apart_and_the_command_passes(run):  # noqa: F811
    """"객관식 15개 서술형 3개"의 15를 서술형으로 읽지 않고, 세 유형의 수·없음을 옮기면 총 문항 수는 묻지 않아도 된다."""
    said = "중2 과학 단원평가 문제, 객관식 15개 서술형 3개, 서답형 없음"
    assert told_items(said, (ITEM, 2))["서술형 문항 수"][1] == "서술형 3개"
    out = ask(run, ITEM, said, "--ask", "1: 출제 범위", "3", "--use", "단원평가")[1]
    follow = command(out, "교사가 요청에서 이미 말했으면 쓸 명령")
    assert follow and "총 ○문항" not in " ".join(follow), out
    code, done = ask(run, ITEM, said, *follow, "--use", "단원평가")
    assert code == 0 and "배점" in answer(done), done


def test_review_only_one_type_does_not_give_the_total(run):  # noqa: F811
    """"객관식으로만"은 다른 유형이 0이라는 말이지 문항 수가 아니다: 총 문항 수는 묻는다."""
    said = "중2 과학 단원평가 문제 객관식으로만 내 주세요"
    notes = [part for name in TYPES3 for part in ("--said-note", f"{name}: 객관식으로만")]
    code, out = ask(run, ITEM, said, "--ask", "1: 출제 범위", "2: 문항 구성: 배점 또는 총점", "--use", "단원평가", *notes)
    assert code == 1 and "총 ○문항" in out, out


def test_review_a_hint_never_asks_for_a_form_that_changes_nothing(run):  # noqa: F811
    """낮음 3: 일부만 뺀 꼴이 없는 번호(진도계획 5번)는 "--ask "5"로 고치고"라고 하지 않는다."""
    said = "고2 화학1 1학기 진도표. 안전교육은 5월 둘째 주에 해요"
    out = ask(run, COURSE, said, "--ask", "1: 학점, 맡은 학급", "2", "3", "4", "5", "6", "7")[1]
    assert '--ask "5"로 고치고' not in out, out


@pytest.mark.parametrize("said, place, told", [
    ("중1 과학 단원평가 선택형 10, 단답형 5, 서술형 2", (ITEM, 2), TYPES3),          # 단위 없는 수도 쉼표·끝 앞이면 받는다 (측정에서 찾음, 바121의 꼴)
    ("초5 2학기 수학 교과진도평가계획", C4, ("*",))])          # "초5 2학기"는 학년과 학기다 (측정에서 찾음)
def test_measured_requests_still_pass_by_the_quote(said, place, told):
    assert set(told) <= set(told_items(said, place)), told_items(said, place)


# r50 둘째 독립 검토: 값이 든 마디의 부정·거절·대략·지난 일·전해 들음·불확실을 보지 않아 지나가던 요청 (공통 원인: answer_parts.HEDGE)
U2, R2, I2 = (UNIT, 2), (RUBRIC, 2), (ITEM, 2)
NOT_TOLD_2 = [
    ("H-A", I2, "고2 수학 기말고사, 객관식만 내지 말고 서술형도 섞어 주세요", TYPES3), ("H-A", I2, "고2 수학 기말고사, 전부 객관식은 아니고 섞어서", TYPES3),
    ("H-A", I2, "고2 수학 기말고사, 학생들이 모두 서술형을 어려워해요", TYPES3),
    ("H-B", I2, "고2 수학 기말고사, 서술형은 빼지 말고 넣어 주세요", ("서술형 문항 수",)), ("H-B", I2, "고2 수학 기말고사, 서술형 안 넣으면 안 돼요", ("서술형 문항 수",)),
    ("H-B", I2, "고2 수학 기말고사, 서답형 제외하면 안 돼요", ("서답형 문항 수",)), ("H-B", I2, "고2 수학 기말고사, 서술형은 없어서는 안 돼요", ("서술형 문항 수",)),
    ("H-C", C4, "고2 화학1 1학기 진도표, 서술형 시험은 없어요", ("*",)), ("H-C", C4, "고2 화학1 1학기 진도표, 모의고사는 없어요", ("*",)),
    ("H-C", C4, "고2 화학1 1학기 진도표, 쪽지시험 없어요", ("*",)), ("H-C", C4, "고2 화학1 1학기 진도표, 듣기평가 시험 없음", ("*",)),
    ("H-C", C4, "고2 화학1 1학기 진도표, 수행평가 시험 없어요", ("*",)),
    ("H-D", C4, "고2 화학1 1학기 진도표, 시험 보지 않을 수 없어요", ("*",)), ("H-D", C4, "고2 화학1 1학기 진도표, 시험 안 봐도 된다고 들었는데 아니래요", ("*",)),
    ("H-D", C4, "고2 화학1 1학기 진도표, 시험 없다고 들었는데 아직 몰라요", ("*",)), ("H-D", C6, "고2 화학1 1학기 진도표, 수행평가 하지 않을 수 없어요", ("*",)),
    ("H-E", C4, "고2 화학1 1학기 진도표, 1차시는 3월 3일, 2차시는 3월 5일", ("정기시험 날짜",)),
    ("H-E", C4, "고2 화학1 1학기 진도표, 첫 번째 단원은 3월 둘째 주까지, 두 번째 단원은 4월 말까지", ("정기시험 날짜",)),
    ("H-E", C4, "고2 화학1 1학기 진도표, 1차 수행평가 4월 3일, 2차 수행평가 6월 5일", ("정기시험 날짜",)),
    ("H-F", R2, "중2 미술 채점기준표, 요소 3개 각 2점씩 차이, 미제출은 0점 아니고 기본점수 줘요, 만점 3명 넘지 않게", ("총점", "영역별 점수", "참여하지 않은 학생의 점수")),
    ("H-F", I2, "고2 수학 기말고사, 만점 2명 이하로 어렵게", ("배점 또는 총점",)), ("H-F", R2, "중2 미술 채점기준표, 숙제 안 한 날은 1점 감점", ("참여하지 않은 학생의 점수",)),
    ("H-G", C5, "고2 화학1 1학기 진도표, 작년엔 안전교육 5월 둘째 주 2시간이었어요", ("배정 교육", "교육 시기", "교육 시간")),
    ("H-G", C5, "고2 화학1 1학기 진도표, 안전교육 3시간 하고 수행평가 5월 둘째 주", ("교육 시기",)),
    ("H-G", C5, "고2 화학1 1학기 진도표, 안전교육 시기는 아직 몰라요 5월쯤 2시간", ("교육 시기", "교육 시간")),
    ("H-G", C6, "고2 화학1 1학기 진도표, 작년 수행평가는 보고서였어요", ("수행평가 과제 이름",)), ("H-G", C6, "고2 화학1 1학기 진도표, 작년엔 수행평가 5월 둘째 주였어요", ("수행평가 시기",)),
    ("M-1", I2, "고2 수학 기말고사, 총 20문항은 너무 많아요", ("총 문항 수",)), ("M-1", I2, "고2 수학 기말고사, 객관식 20문항 말고 15문항으로", ("선택형 문항 수",)),
    ("M-1", U2, "중2 수학 단원 설계, 12차시는 너무 길어요", ("단원 차시 수",)), ("M-1", U2, "중2 수학 단원 설계, 교과서는 12차시인데 줄여 주세요", ("단원 차시 수",)),
    ("M-1", R2, "중2 미술 채점기준표, 10점 만점은 너무 많아요", ("총점",)), ("M-1", R2, "중2 미술 채점기준표, 영역 3개는 너무 적어요", ("평가 영역 수",)),
    ("M-2", I2, "고2 수학 기말고사, 서술형 3개 이하로", ("서술형 문항 수",)), ("M-2", I2, "고2 수학 기말고사, 문항 수는 20개 정도? 아직 고민 중", ("총 문항 수",)),
    ("M-2", I2, "고2 수학 기말고사, 총 20문항 중 10문항만 먼저 만들어 줘", ("총 문항 수",)), ("M-2", I2, "고2 수학 기말고사, 1번부터 5번까지 5문항만 먼저", ("총 문항 수",)),
    ("M-2", I2, "고2 수학 기말고사, 서술형 3문항 더 추가", ("서술형 문항 수",)),
    ("M-3", I2, "고2 수학 기말고사, 서술형 2문항은 각 10점", ("배점 또는 총점",)), ("M-3", I2, "고2 수학 기말고사, 서술형 총 20점", ("배점 또는 총점",)),
    ("M-4", U2, "중2 과학 단원 설계, 실험 2시간 포함", ("단원 차시 수",)), ("M-4", U2, "중2 과학 단원 설계, 평가 1차시 포함해서", ("단원 차시 수",)),
    ("M-4", U2, "중2 과학 단원 설계, 방과후 2시간도", ("단원 차시 수",)), ("M-4", U2, "중2 과학 단원 설계, 2차시 연속 블록으로", ("단원 차시 수",)),
    ("M-5", U2, "중2 과학 단원 설계, 다음 학기는 68차시", ("한 학기 차시 기준",)), ("M-5", U2, "중2 과학 단원 설계, 한 학기에 2차시 정도 프로젝트", ("한 학기 차시 기준",)),
    ("M-5", U2, "중2 과학 단원 설계, 매주 1차시는 활동", ("한 학기 차시 기준",)),
    ("M-6", C4, "화학 1학기 진도표, 초등 교사 출신이라 처음이에요", ("*",)), ("M-6", C4, "화학 1학기 진도표, 대학 4학년 교생이 같이 봐요", ("*",)),
    ("M-7", C5, "고2 화학1 1학기 진도표, 우리 반에 특수교육 대상 학생이 3월 둘째 주부터 와요", ("배정 교육", "교육 시기")),
    ("M-7", C5, "고2 화학1 1학기 진도표, 사교육 없이 따라올 수 있게", ("배정 교육",)), ("M-7", C5, "고2 화학1 1학기 진도표, 체육교육과 출신이에요", ("배정 교육",)),
    ("M-7", C5, "고2 화학1 1학기 진도표, 주 4시간 1학기 68시간 중 안전교육도 넣어 줘", ("교육 시간",)),
    ("M-8", C6, "고2 화학1 1학기 진도표, 수행평가는 보고서 말고 다른 걸로", ("수행평가 과제 이름",)), ("M-8", C6, "고2 화학1 1학기 진도표, 수행평가 시기 미정 5월이나 6월", ("수행평가 시기",)),
    ("M-8", C6, "고2 화학1 1학기 진도표, 수행평가 안내는 3월 둘째 주", ("수행평가 시기",)),
    ("L-1", R2, "중2 미술 채점기준표, 핵심역량 6개 요소 중 2개만 골라서", ("평가 영역 수",)), ("L-2", R2, "중2 미술 채점기준표, 지각은 총 2점까지 감점", ("총점",))]


@pytest.mark.parametrize("finding, place, said, wrong", NOT_TOLD_2, ids=[f"{case[0]}-{index}" for index, case in enumerate(NOT_TOLD_2)])
def test_second_review_requests_do_not_tell_items_they_do_not_say(finding, place, said, wrong):
    told = told_items(said, place)
    assert not set(wrong) & set(told), (finding, told)

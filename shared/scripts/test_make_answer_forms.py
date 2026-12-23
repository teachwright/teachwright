"""알림의 고친 꼴을 끝까지 따라갔을 때 물으려던 항목이 완성본에 모두 남는지 본다 (r48, 2026-12-18).

"통과했다"가 아니라 완성본의 글을 본다. r47까지는 알림대로 고치면 단원, 영역별 점수, 2~7번이 사라진 채 통과했다.
"""

import datetime
import itertools
import re
import shlex

import pytest

import answer_questions
from answer_items import PAREN
from answer_notes import FORM, NOTES, say
from answer_questions import ask_lines, ask_sections, checked
from answer_sources import SKILLS, load_source
from test_make_answer import MAY, answer, run  # noqa: F401  (run은 pytest 도구)

SHEET, ITEM, RUBRIC, PLAN, UNIT, SLIDES, COURSE = "worksheet", "assessment-items", "rubric", "lesson-plan", "unit-design", "class-slides", "course-plan"
BARE = {SHEET: "학습지 만들어 줘", ITEM: "문제 만들어 줘", RUBRIC: "채점기준표 만들어 줘", PLAN: "지도안 만들어 줘", UNIT: "단원 설계해 줘", SLIDES: "PPT 만들어 줘", COURSE: "진도계획 만들어 줘"}
USE = {ITEM: ("--use", "모름"), RUBRIC: ("--use", "채점기준표")}
TURNS = 6


def numbers_in(value):
    return [re.match(r"\d+", line)[0] for line in ask_lines([value]) if line[:1].isdigit()]


def following(run, skill, said, asks, *options):  # noqa: F811
    """알림에 적힌 첫 고친 꼴로 그 번호가 든 값을 바꿔 가며 통과할 때까지 돌린다. (완성본, 돌린 횟수)."""
    asks, options = list(asks), [*options]
    for turn in range(TURNS):
        code, out = run(skill, None, "--said", said, "--ask", *asks, *options, today=MAY)
        if code == 0:
            return answer(out), turn
        before = list(asks)
        for line in [line for line in out.splitlines() if line.startswith("- ")]:
            form = re.search(r'--ask "(\d[^"]*)"', line)
            if form:
                number = re.match(r"\d+", form[1])[0]
                at = next((at for at, value in enumerate(asks) if number in numbers_in(value)), len(asks))
                asks[at:at + 1] = [form[1]]
            for gone in re.findall(r"--ask에서 (\d+)번을 뺌", line):
                asks = [one for value in asks for one in ask_lines([value]) if re.match(r"\d+", one)[0] != gone]
        assert asks != before, f"고친 꼴이 없음\n{out}"
    pytest.fail(f"끝나지 않음: {asks}")


# ── 직접 재현했던 세 경우. 알림대로 하면 단원, 영역별 점수, 2~7번이 사라졌다 ──

def test_unit_design_keeps_the_unit(run):  # noqa: F811
    text, _ = following(run, UNIT, BARE[UNIT], ["1: 학년, 교과, 단원", "2", "3"])
    assert "\n1. 학년, 교과, 단원명\n2. " in text


def test_rubric_keeps_the_points_of_each_area(run):  # noqa: F811
    text, _ = following(run, RUBRIC, BARE[RUBRIC], ["1", "2: 총점, 영역별 배점", "3"], *USE[RUBRIC])
    assert "영역별 점수" in text.split("\n2. 점수: ")[1].split("\n")[0]          # 영역 수와 미참여 점수도 요청에 없어 2번 전체를 묻는다


def test_course_plan_keeps_the_numbers_after_the_comma(run):  # noqa: F811
    text, _ = following(run, COURSE, BARE[COURSE], ["1: 과목, 학기, 맡은 학급, 2~7"])
    assert re.findall(r"(?m)^(\d)\. ", text) == list("1234567") and "\n1. 학교급·학년, 과목, 학기, 학점, 맡은 학급\n" in text


# ── 열 스킬: 항목을 섞어 적고 알림대로 끝까지 고친 완성본 ──

# 원본에 있는 낱말 -> 다르게 적은 말
OTHER = {"교과": "과목", "과목": "교과", "단원": "주제", "단원명": "단원", "단원 또는 주제": "단원", "맡은 학급": "담당 반", "영역별 점수": "영역별 배점", "출제 범위": "시험 범위", "과제": "과제명"}
STRANGE, GOT = "좋아하는 색", "교과서 받음"
REST = {1: "2~3", 2: "3"}


def names_of(skill, number):
    """목록으로 묻는 항목의 이름들."""
    original = re.sub(r"^점수: ", "", PAREN.sub("", load_source(skill).ask.items[number - 1]).strip())
    return [name for name in re.split(r", |·", original.replace("평가 영역 수와 영역별 점수", "평가 영역 수, 영역별 점수")) if name != "용도"]


LISTS = [(SHEET, 1), (ITEM, 1), (RUBRIC, 1), (RUBRIC, 2), (PLAN, 1), (UNIT, 1), (SLIDES, 1), (COURSE, 1)]


@pytest.mark.parametrize("skill,number", LISTS)
@pytest.mark.parametrize("mixed", ["", STRANGE, GOT, "번호"])
def test_following_the_notes_never_loses_an_item(run, skill, number, mixed):  # noqa: F811
    source, every = load_source(skill), names_of(skill, number)
    if mixed == GOT and "교과서" not in source.ask.items[number - 1]:
        pytest.skip("교과서를 받는 자리가 아님")
    total = len(source.ask.items)
    said = BARE[skill] + (". 교과서 올렸어" if mixed == GOT else "")
    for size in range(1, len(every) + 1):
        for kept in itertools.combinations(every, size):
            for words in {kept, tuple(OTHER.get(name, name) for name in kept)}:
                rest = [str(other) for other in range(1, total + 1) if other != number]
                line = f"{number}: " + ", ".join([*words, *([mixed] if mixed in (STRANGE, GOT) else [])])
                asks = [*(["1"] if number == 2 else []), f"{line}, {number + 1}~{total}"] if mixed == "번호" else [line, *rest]
                text, _ = following(run, skill, said, asks, *USE.get(skill, ()))
                body = re.search(rf"(?m)^{number}\. (.+)$", text)[1]
                assert [name for name in kept if name not in body] == [], f"{asks}\n{text}"
                assert re.findall(r"(?m)^(\d)\. ", text) == [str(one) for one in range(1, total + 1)], f"{asks}\n{text}"


@pytest.mark.parametrize("skill", SKILLS[7:])
def test_record_request_keeps_every_name(run, skill):  # noqa: F811
    """학생부는 자료 요청에 적은 이름이 고친 꼴에 모두 남는지 본다."""
    names = [name for name in load_source(skill).record_names if name != "자료"]
    for size in range(len(names) + 1):
        for kept in itertools.combinations(names, size):
            right = run(skill, None, "--ask", ", ".join(["자료", *kept]), today=MAY)
            code, out = run(skill, None, "--ask", ", ".join([*kept, "좋아하는 색"]), today=MAY)
            assert code == 1
            form = re.search(r'--ask "([^"]+)"', out)
            assert form and set(form[1].split(", ")) == {"자료", *kept}, out
            assert run(skill, None, "--ask", form[1], today=MAY) == right


# ── 고친 꼴은 스스로 확인한 뒤에만 나온다. 새 알림이 덜 묻는 꼴을 내도 여기서 걸린다 ──

WITH_FORM = [key for key, text in NOTES.items() if FORM.search(text)]
LESS = {"ask": "1: 차시", "if-any": "없음"}


def test_every_fixed_form_is_marked_for_the_check():
    """알림에 고친 꼴을 {자리} 없이 글로 적거나 다른 옵션 꼴로 적으면 확인을 지나지 않는다."""
    allowed = {"ask_type", "ask_files", "ask_all"}          # 예로 보이는 꼴과, 확인을 마친 꼴을 모은 줄
    written = {key for key, text in NOTES.items() if re.search(r'--(?:ask|if-any) "(?!\{)', text) or "고친" in text and "--ask" in text and not FORM.search(text)}
    assert written - allowed == set()


@pytest.mark.parametrize("key", WITH_FORM)
def test_a_form_that_asks_less_is_replaced(key):
    """모든 알림에 일부러 덜 묻는 고친 꼴을 넣어 본다. 낸 글에 그 꼴이 남으면 떨어진다."""
    if key == "ask_record":
        source = load_source("subject-record")
        sections = ask_sections(source, ["자료, 여러 학생, 좋아하는 색"], {})
        note = say(key, **{name: "자료" if name == "fixed" else "가" for name in re.findall(r"\{(\w+)\}", NOTES[key])})
        assert '"자료, 여러 학생"' in "\n".join(checked(source, sections, [note]))
        return
    skill = ITEM if key == "use_unasked" else PLAN if "if-any" in dict(FORM.findall(NOTES[key])) else SHEET
    source = load_source(skill)
    line = "1: 학년, 교과, 출제 범위" if skill == ITEM else "1: 학년, 교과, 단원 또는 주제" if skill == PLAN else "1: 학년, 교과, 단원·차시"
    sections = ask_sections(source, [line, "2", "3"], {"요청": BARE[skill], **({"용도": "모름"} if skill == ITEM else {})})
    fields = dict.fromkeys(re.findall(r"\{(\w+)\}", NOTES[key]), "가") | {"number": 1}
    fields |= {name: "1: 용도" if skill == ITEM else LESS[option] for option, name in FORM.findall(NOTES[key])}
    text = "\n".join(checked(source, sections, [say(key, **fields)]))
    assert not re.search(r'"1: (?:차시|용도)"|--if-any "없음"', text), text


def test_the_check_is_what_stops_it(monkeypatch):
    """확인을 끄면 위의 시험이 정말 떨어지는지."""
    monkeypatch.setattr(answer_questions, "_safe_form", lambda source, sections, form, *rest: form)
    with pytest.raises(AssertionError):
        test_a_form_that_asks_less_is_replaced("ask_which")


def test_every_note_of_the_command_goes_through_the_check(run, monkeypatch):  # noqa: F811
    """답변을 짓는 길이 확인을 건너뛰면 떨어진다."""
    import answer_build
    seen = []
    monkeypatch.setattr(answer_build, "checked", lambda source, sections, notes: seen.append(list(notes)) or checked(source, sections, notes))
    for skill, ask in ((SHEET, "1: 좋아하는 색"), ("subject-record", "좋아하는 색")):
        assert run(skill, None, "--ask", ask, today=MAY)[0] == 1
    assert len(seen) == 2 and all(seen)


# ── 2026-12-18 앞 검토의 확인을 다시 돌려 찾은 것 ──

@pytest.mark.parametrize("skill, asked, line", [
    ("lesson-plan", "1: 교과와 단원", "교과, 단원 또는 주제"), ("lesson-plan", "1: 학년, 교과와 단원", "학년, 교과, 단원 또는 주제"),
    ("course-plan", "6: 과제와 시기", "수행평가 과제 이름과 시기")])
def test_items_joined_by_and_are_read_as_items(run, skill, asked, line):  # noqa: F811
    """"교과와 단원"은 두 항목이다. 뜻이 하나면 되돌리지 않고 원본의 글로 낸다."""
    code, out = run(skill, {"종류": "질문", "질문": asked})
    assert "무엇을 묻는지" not in out, out
    assert code or line in out


def test_whole_line_asks_the_first_item_when_no_textbook_came(run):  # noqa: F811
    """올린 교과서가 없는데 범위를 물었으면, 고친 질문 전체에 범위 대신 1번이 들어간다."""
    code, out = run("lesson-plan", None, "--ask", "범위", "2", "3: 교과서 받음", "--said", "지도안 만들어 줘")
    whole = out.partition("고친 질문 전체: ")[2].splitlines()[0]
    assert code == 1 and '"1"' in whole and "범위" not in whole, out


@pytest.mark.parametrize("word", ["10차시", "2주짜리", "핵심", "탐구", "모둠", "아무", "어떤", "가르칠", "학생 중심", "개념 기반", "에듀테크 활용", "이번 학기", "1학기 첫", "통합", "중간", "방학", "수업용", "남은", "하나의"])
def test_word_about_the_kind_of_unit_is_not_its_name(run, word):  # noqa: F811
    """"10차시 단원"은 단원 이름이 아니다. 이름으로 읽으면 단원을 묻지 못하게 된다."""
    code, out = run(UNIT, None, "--ask", "1", "2", "3", "--said", f"중2 수학 {word} 단원 설계해 줘")
    assert "단원명)" not in out and "단원명: 까닭" not in out, out
    assert code or "단원명" in out


@pytest.mark.parametrize("word", ["'일차함수'", "'힘과 운동'", "'삼국 시대'"])
def test_named_unit_is_not_asked_again(run, word):  # noqa: F811
    code, out = run(UNIT, None, "--ask", "1: 단원명", "2", "3", "--said", f"중2 {word} 단원 설계해 줘")
    assert code == 1 and "이미 말함(단원명)" in out, out

"""줄인 질문의 이름표, 유형과 분량의 꼴, 알림의 고친 꼴 (학습지 2의 떨어짐과 되돌림, 2026-12-18)."""

import itertools
import re
import shlex
import time

import pytest

from answer_items import LABEL_OFF_WHEN_LAST_ALONE, JOINTS, LAST_PAREN, PAREN, fixed_form, label_of, shape_of, types_of
from answer_questions import FREE  # noqa: F401  (질문 코드가 함께 읽히는지 본다)
from answer_sources import SKILLS, load_source
from test_make_answer import TOLD_ALL, DECEMBER, answer, handed_notes, run  # noqa: F401  (run은 pytest 도구)
from test_make_answer_ask import ask

SHEET, ITEM, RUBRIC = "worksheet", "assessment-items", "rubric"
USE = {ITEM: ("--use", "정기시험"), RUBRIC: ("--use", "채점기준표")}          # 단원평가·형성평가는 1번 없이 묻지 않는다 (바149 B, r57)
PAREN_TEXT = "(지도안, 교과서 쪽 PDF, 학교 학습지 양식이 있으면 함께 올려 주세요)"
LEVEL_ITEM = "학생 수준 차이: 같은 쪽 도전 과제 / 기초·기본·심화 따로 (기본: 같은 쪽 도전 과제)"
ABSENT = "수행평가에 참여하지 않은 학생의 점수 (학교 학업성적관리규정의 해당 문장을 붙여 주시면 그대로 맞춥니다)"
TYPES = "개념 정리 / 활동지 / 형성평가 / 복습"


def test_labels_are_read_from_the_approved_questions():
    found = {(skill, number): label_of(item) for skill in SKILLS[:7] for number, item in enumerate(load_source(skill).ask.items, 1) if label_of(item)}
    assert found == {(SHEET, 2): "유형과 분량", (SHEET, 3): "학생 수준 차이", (ITEM, 2): "문항 구성", (RUBRIC, 2): "점수"}


@pytest.mark.parametrize("skill,args,line", [
    (SHEET, "2: 복습, 몇 쪽", "유형과 분량: 복습, 몇 쪽 (기본: 1~2쪽)"), (SHEET, "2: 분량: 복습, 몇 쪽 (기본: 1~2쪽)", "유형과 분량: 복습, 몇 쪽 (기본: 1~2쪽)"),
    (SHEET, "2: 유형: 복습, 몇 쪽", "유형과 분량: 복습, 몇 쪽 (기본: 1~2쪽)"), (SHEET, "2: 유형과 분량 복습, 몇 쪽", "유형과 분량: 복습, 몇 쪽 (기본: 1~2쪽)"),
    (SHEET, "2: 유형과, 활동지 / 복습, 몇 쪽", "유형과 분량: 활동지 / 복습, 몇 쪽 (기본: 1~2쪽)"), (SHEET, "2: 유형과 분량: 복습, 몇 쪽 (기본: 개념 정리, 1~2쪽)", "유형과 분량: 복습, 몇 쪽 (기본: 1~2쪽)"),
    (SHEET, f"2: 유형: {TYPES} (기본: 개념 정리, 1~2쪽)", f"유형과 분량: {TYPES} (기본: 개념 정리)"), (SHEET, f"2: 유형과 분량: {TYPES}, 몇 쪽 (기본: 개념 정리, 1~2쪽)", f"유형과 분량: {TYPES}, 몇 쪽 (기본: 개념 정리, 1~2쪽)"),
    (SHEET, "3: 같은 쪽 도전 과제 / 기초·기본·심화 따로", LEVEL_ITEM), (SHEET, "3: 수준 차이", LEVEL_ITEM), (SHEET, "3: 수준: 같은 쪽 도전 과제", LEVEL_ITEM),
    (ITEM, "2: 배점 또는 총점", "배점 또는 총점"), (ITEM, "2: 구성: 총 ○문항", "문항 구성: 총 ○문항"), (ITEM, "2: 문항 구성", "문항 구성: 총 ○문항 = 선택형 ○문항(○지선다) + 서답형 ○문항 + 서술형 ○문항, 배점 또는 총점"),
    (RUBRIC, "2: 수행평가에 참여하지 않은 학생의 점수", f"점수: {ABSENT}"), (RUBRIC, "2: 영역별 점수", "점수: 영역별 점수"), (RUBRIC, "2: 점수", f"점수: 총점, 평가 영역 수와 영역별 점수, {ABSENT}")])
def test_the_tool_puts_the_label_back(run, skill, args, line):  # noqa: F811
    code, out = ask(run, skill, "--ask", args, *USE.get(skill, ()))
    assert code == 0 and f"\n1. {line}\n" in answer(out) + "\n", out
    assert f"\n1. {line}\n" in answer(ask(run, skill, "--ask", f"{args[0]}: {line}", *USE.get(skill, ()))[1]) + "\n", "다시 넣으면 달라짐"


@pytest.mark.parametrize("text", ["몇 쪽", "분량: 몇 쪽 (기본: 1~2쪽)", "유형과 분량: 몇 쪽 (기본: 개념 정리, 1~2쪽)", "유형과, 몇 쪽", "유형과 분량", "복습", "유형: 복습 (기본: 1~2쪽)", "보고서, 몇 쪽", "복습 범위, 몇 쪽"])
def test_type_must_be_seen_and_every_shown_form_passes(run, text):  # noqa: F811
    code, out = ask(run, SHEET, "--ask", f"2: {text}")
    if code == 0:          # 요청과 합쳐 뜻이 하나면 되돌리지 않는다. 유형이 빠지거나 바뀌지 않았는지 글로 본다
        kinds = "복습" if "복습" in text else TYPES
        assert f"\n1. 유형과 분량: {kinds}, 몇 쪽 (기본: {'' if kinds == '복습' else '개념 정리, '}1~2쪽)" in answer(out), out
        return
    assert code == 1 and "2: 유형과 분량: 형성평가, 몇 쪽 (기본: 1~2쪽)" in out and "바꾸지 않고 교사가 고르게" in out, out
    forms = re.findall(r'"(2(?:: [^"]+)?)"', out.split("2번은 유형을 읽지 못함")[1].split("\n")[0])
    assert forms[0] == "2"
    assert len(forms) == 3
    for form in forms:
        assert ask(run, SHEET, "--ask", form)[0] == 0, form


# r42 짧은 확인에서 AI가 처음에 낸 1번 열 가지
TRIED = [f"차시나 복습 범위 {PAREN_TEXT}", f"복습할 범위: 단원 전체인지 일부 차시인지 {PAREN_TEXT}", f"차시 범위 (단원 전체인지 일부인지. {PAREN_TEXT[1:]}", f"복습할 차시·범위 (기본: 단원 전체. {PAREN_TEXT[1:]}",
         f"복습할 차시 범위 {PAREN_TEXT}", f"차시 범위 {PAREN_TEXT}", f"복습할 범위·차시 {PAREN_TEXT}", f"복습할 범위 {PAREN_TEXT}", "복습할 범위", "복습할 범위 (단원 전체인지 일부인지. 교과서 쪽 PDF, 학교 학습지 양식이 있으면 함께 올려 주세요)"]


@pytest.mark.parametrize("text", TRIED)
def test_words_with_one_meaning_are_not_sent_back(run, text):  # noqa: F811
    """뜻이 하나로 정해지는 말은 되돌리지 않고 바로 원본의 글로 낸다 (실제 시험에서 되돌림이 가장 잦던 자리)."""
    code, out = ask(run, SHEET, "--ask", f"1: {text}", "2: 유형과 분량: 복습, 몇 쪽 (기본: 1~2쪽)", "3", "--year", "ask", today=DECEMBER)
    asked = "차시" if text in (TRIED[4], TRIED[5]) else "단원·차시"          # "차시 범위"만 차시이고, 단원 전체인지 묻는 말은 단원도 묻는다
    if code:          # 괄호에 적은 파일이 원본과 다르면 되돌린다. 고친 꼴대로 하면 같은 글이 나온다
        assert "빠진 파일이 있음(지도안)" in out, out
        code, out = ask(run, SHEET, "--ask", re.search(r'--ask "(1: [^"]+)"', out)[1], "2: 유형과 분량: 복습, 몇 쪽 (기본: 1~2쪽)", "3", "--year", "ask", today=DECEMBER)
    assert code == 0 and f"\n2. {asked} {PAREN_TEXT}\n3. 유형과 분량: 복습, 몇 쪽 (기본: 1~2쪽)\n4. 학생 수준 차이: " in answer(out)


def same_as_the_form(run, skill, number, text, form):
    """줄인 글을 바로 받았으면 그 글이 고친 꼴의 글과 같고, 되돌렸으면 그 꼴을 권한다."""
    code, out = ask(run, skill, "--ask", f"{number}: {text}", *USE.get(skill, ()))
    right = ask(run, skill, "--ask", form, *USE.get(skill, ()))
    assert right[0] == 0
    if code == 0:
        assert answer(out) == answer(right[1]), out
    else:
        assert re.findall(r'--ask "([^"]+)"', re.split("고친 질문 전체|옵션과 칸", out)[0]) == [form], out


@pytest.mark.parametrize("skill,number,text,form", [
    (ITEM, 1, "시험 범위", "1: 출제 범위"), (ITEM, 1, "학년, 좋아하는 교과", "1"), (RUBRIC, 1, "과제와 평가하고 싶은 역량", "1"), ("course-plan", 1, "담당 반", "1: 맡은 학급"),
    ("course-plan", 5, "배정된 교육", "5: 교육"), ("lesson-plan", 1, "단원 또는", "1: 단원 또는 주제"), ("unit-design", 1, "단원 이름", "1: 단원명"), ("class-slides", 1, "몇 차시", "1: 차시"), ("class-slides", 2, "몇 장", "2")])
def test_fixed_form_for_every_skill(run, skill, number, text, form):  # noqa: F811
    assert fixed_form(number, text, load_source(skill).ask.items[number - 1]) == form
    same_as_the_form(run, skill, number, text, form)


# ── 명령으로 옮기기 전 안내문(89bc98a, r39 묶음)의 "일부만 말했을 때" 규칙. 하나도 사라지지 않았는지 본다 ──
W, EXAM = "--year ask", "--use 정기시험"
LEVELS = '--standards "적용: 2022 개정, 중2, 2026학년도 기준" "[9과01-01]" "[9과01-02]"'
OLD_RULES = [   # (옛 규칙, 스킬, 명령, 있어야 하는 글, 없어야 하는 글)
    ("차시를 안 말했으면 1번에 차시만", SHEET, f'--ask "1: 차시 {PAREN_TEXT}" "2,3"', [f"1. 차시 {PAREN_TEXT}"], ["학년", "단원"]),
    ("유형만 말했으면 유형과 분량: 복습, 몇 쪽", SHEET, '--ask "2: 유형과 분량: 복습, 몇 쪽"', ["1. 유형과 분량: 복습, 몇 쪽 (기본: 1~2쪽)"], ["활동지"]),
    ("다 빠진 항목은 지우고 번호를 다시", SHEET, '--ask "1: 차시" "3"', ["1. 차시 (지도안", "\n2. 학생 수준 차이: "], ["유형"]),
    ("학년도 질문은 목록 맨 앞", SHEET, f'--ask "3" {W}', ["1. 이번 학년도(", "2. 학생 수준"], []),
    ("hwp 양식이면 저장해 다시 올리라고", SHEET, '--ask "1: 차시" --extra hwp', ["한글에서 hwpx로 저장해 다시 올려 주세요"], []),
    ("학년도 질문을 다른 번호에 붙이지 않음", ITEM, f'--ask "1,2,3" {EXAM} {W}', ["1. 이번 학년도(", "2. 학년, 교과", "4. 난이도: ", "5. 학교 시험지"], []),
    ("정기시험이면 보안 안내, 비율 한 줄, 예시 표", ITEM, f'--ask "1,2,3" {EXAM}', ["정기시험 문항은 학교 평가 보안", "서·논술형 비율이", "| 학교급 |"], []),
    ("용도를 알 수 없으면 용도를 물음", ITEM, '--ask "1,2,3" --use 모름', ["용도(형성평가·단원평가·정기시험)", "3. 정기시험이면"], []),
    ("말한 학년·교과는 빼고 과제·성취기준만", RUBRIC, '--ask "1: 과제, 성취기준 (모르시면 찾아 드립니다)" "2,3" --use 채점기준표', ["1. 과제, 성취기준 (모르시면"], ["학년, 교과"]),
    ("1번을 모두 알면 1번을 뺌", RUBRIC, '--ask "2,3" --use 채점기준표', ["1. 점수: 총점", "2. 학교 채점기준표"], ["과제, 성취기준"]),
    ("평가계획은 양식부터 요청하고 3번을 뺌", RUBRIC, '--ask "1,2,3" --use 평가계획', ["학교 평가계획서 양식 파일을 올려 주세요", "2. 점수"], ["\n3. "]),
    ("초등학교면 학점과 정기시험을 뺌", "course-plan", '--ask "1: 학교급·학년, 과목, 학기, 맡은 학급" "2,3,5,6,7"', ["4. 학교에서 이 과목에 배정해"], ["학점", "정기시험 날짜"]),
    ("중학교면 학점을 뺌", "course-plan", '--ask "1: 학교급·학년, 과목, 학기, 맡은 학급" "2,3,4,5,6,7"', ["4. 정기시험 날짜"], ["학점"]),
    ("교과서를 받았을 때의 3번", "lesson-plan", '--ask "범위" "2" "3: 교과서 받음"', ["쓰시는 학교 양식(hwpx) (주시면 그 파일에"], ["교과서 해당"]),
    ("양식을 받았을 때의 3번", "lesson-plan", '--ask "2" "3: 양식 받음"', ["2. 교과서 해당 쪽 PDF (주시면 내용과"], ["학교 양식(hwpx)"]),
    ("둘 다 받았으면 3번을 뺌", "lesson-plan", '--ask "2"', ["1. 차시"], ["\n2. "]),
    ("교과서 범위는 학년도 질문 다음", "lesson-plan", f'--ask "범위" "2" {W}', ["1. 이번 학년도(", "2. 교과서 몇 쪽부터", "3. 차시"], []),
    ("단원을 말했으면 후보를 함께 보이고 고르게", "lesson-plan", f'--ask "2" {LEVELS}', ["**성취기준 후보**", "아래 성취기준 후보 중"], []),
    ("후보를 보이면 있으면 줄을 뺌", "unit-design", f'--ask "2,3" {LEVELS}', ["**성취기준 후보**", "출처: "], ["있으면 알려 주세요"]),
    ("고등학교 학점 어림", "unit-design", '--ask "2: 단원 차시 수와 이 교과의 한 학기 차시 기준 (예: 한국사1은 3학점이라 한 학기 48차시입니다)"', ["48차시입니다)"], []),
    ("교과서 범위는 학년도 질문 다음(단원)", "unit-design", f'--ask "범위" "2" {W}', ["1. 이번 학년도(", "2. 교과서 몇 쪽부터", "3. 단원 차시 수"], []),
    ("받은 자료는 괄호에서 뺌", "class-slides", '--ask "1: 차시, 교과서, 템플릿 받음"', ["1. 차시 (지도안이 있으면"], ["템플릿"]),
    ("셋 다 받았으면 괄호를 뺌", "class-slides", '--ask "1: 차시, 지도안, 교과서, 템플릿 받음"', ["1. 차시\n"], ["지도안"]),
    ("말한 슬라이드 수, 자료, 나눠 줄 파일은 뺌", "class-slides", '--ask "1: 차시" "3"', ["2. 인터넷 자료"], ["슬라이드 수", "나눠 줄"]),
    ("빠진 것만 물음", "subject-record", '--ask "자료, 학년과 과목 말함"', ["1. 수업 활동"], ["학년과 과목"]),
    ("여러 학생이면 덧붙여 물음", "subject-record", '--ask "자료, 여러 학생"', ["- 같은 과제를 쓰는 학생 수", "- 전년도나 다른 반"], []),
    ("여러 학생이면 덧붙여 물음(창체)", "activity-record", '--ask "자료, 여러 학생"', ["- 같은 활동을 쓰는 학생 수"], []),
    ("학교급과 학년을 모르면 한 줄로", "behavior-record", '--ask "자료, 학교급"', ["- 학교급과 학년 (중·고 300자"], []),
]


@pytest.mark.parametrize("skill,command,there,gone", [case[1:] for case in OLD_RULES], ids=[case[0] for case in OLD_RULES])
def test_rule_from_before_the_command_is_still_kept(run, skill, command, there, gone):  # noqa: F811
    code, out = ask(run, skill, *shlex.split(command), today=DECEMBER if W in command else "2026-05-12")
    assert code == 0, out
    text = answer(out) + "\n"
    assert [part for part in there if part not in text] == [] and [part for part in gone if part in text] == [], text


# ── 같은 항목을 남기면 어떻게 줄여 적어도 같은 글이 나간다 (문항 5, 단원 설계 9, 수행평가 6. 2026-12-18) ──

def outside(text):
    return PAREN.sub("", text)


def names_of(original):
    """원본의 목록 항목들 (딸린 안내 포함)과 이름표. 목록이 아니면 빈 목록."""
    label = label_of(original)
    head, paren = LAST_PAREN.match(original[len(label) + 2:] if label else original).groups()
    parts = JOINTS.split(head)[::2] if "," in outside(original).split(" — ")[0] else []
    if parts and paren and "있으면" not in paren:
        parts[-1] += f" {paren}"
    return parts, label


def ways(kept, label, paren):
    """같은 항목을 남긴 여러 줄임 방식."""
    bare = [outside(part) for part in kept]
    lines = [", ".join(kept), ", ".join(bare), "·".join(bare), " / ".join(bare), ",".join(bare), ", ".join(reversed(bare))]
    lines += [f"{line} {paren}" for line in lines[:3]] if paren else []
    return lines + ([f"{label}: {line}" for line in lines[:3]] + [f"{label.split()[-1]}: {lines[1]}"] if label else [])


LISTS = [(skill, number, item) for skill in SKILLS[:7] for number, item in enumerate(load_source(skill).ask.items, 1) if names_of(item)[0] and (skill, number) != (SHEET, 2)]


@pytest.mark.parametrize("skill,number,item", LISTS, ids=[f"{skill}-{number}" for skill, number, _ in LISTS])
def test_every_way_to_shorten_gives_the_same_text(run, skill, number, item):  # noqa: F811
    parts, label = names_of(item)
    paren = LAST_PAREN.match(item)[2] if "있으면" in (LAST_PAREN.match(item)[2] or "") else ""
    use = ("--use", "모름") if skill == ITEM else USE.get(skill, ())
    ask_use = [] if skill != ITEM or number == 1 else ["1"]           # 용도를 모르면 1번도 물어야 한다
    for size in range(1, len(parts) + 1):
        for kept in itertools.combinations(parts, size):
            if skill == ITEM and number == 1 and not any(part.startswith("용도") for part in kept):
                continue
            found = {}
            for line in ways(kept, label, paren):
                code, out = ask(run, skill, "--ask", *ask_use, f"{number}: {line}", *use)
                assert code == 0, f"{line}\n{out}"
                found.setdefault(re.search(rf"(?m)^{len(ask_use) + 1}\. (.+)$", answer(out))[1], line)
            assert len(found) == 1, found
            text = next(iter(found))
            assert [part for part in kept if part not in text] == [] and (not paren or text.endswith(paren)) and (text.startswith(label) or label in LABEL_OFF_WHEN_LAST_ALONE and tuple(kept) == tuple(parts[-1:])), text          # 라2: "배점 또는 총점"만이면 이름표를 뗀다
            rest = outside(text)
            for part in kept:
                rest = rest.replace(outside(part), "", 1)
            assert re.fullmatch(r"[\s,·=+:와]*", rest.replace(label, "", 1) if label else rest), text          # 남기지 않은 항목은 없다


@pytest.mark.parametrize("kept", [kept for size in range(1, 5) for kept in itertools.combinations(TYPES.split(" / "), size)])
def test_every_way_to_shorten_the_type_gives_the_same_text(run, kept):  # noqa: F811
    assert types_of(load_source(SHEET).ask.items[1]) == TYPES.split(" / ")
    for pages in (True, False)[:1 if len(kept) == 1 else 2]:
        body = [joint.join(kept) + (", 몇 쪽" if pages else "") for joint in (" / ", ", ", "·")]
        lines = [f"{label}{line}{paren}" for line in body for label in ("", "유형과 분량: ", "유형: ") for paren in ("", " (기본: 개념 정리, 1~2쪽)")]
        found = {re.search(r"(?m)^1\. (.+)$", answer(ask(run, SHEET, "--ask", f"2: {line}")[1]))[1] for line in lines}
        assert len(found) == 1 and ("1~2쪽" in next(iter(found))) == pages, found


@pytest.mark.parametrize("skill", ["lesson-plan", "unit-design"])
def test_every_way_to_shorten_the_if_any_line_gives_the_same_text(run, skill):  # noqa: F811
    line = next(line for line in load_source(skill).ask.tail if line.startswith("있으면"))
    parts = re.split(r", (?![^()]*\))", line.removeprefix("있으면 알려 주세요: "))
    assert len(parts) == 3
    for size in range(1, 4):
        for kept in itertools.combinations(parts, size):
            bare = [outside(part) for part in kept]
            found = {re.search(r"(?m)^있으면 알려 주세요: (.+)$", answer(ask(run, skill, "--ask", "2", "--if-any", text)[1]))[1]
                     for text in (", ".join(kept), ", ".join(bare), "·".join(bare), "있으면 알려 주세요: " + ", ".join(bare))}
            assert found == {", ".join(kept)}


MIXED = [(skill, number, item) for skill in SKILLS[:7] for number, item in enumerate(load_source(skill).ask.items, 1) if not names_of(item)[0] and shape_of(item)]


@pytest.mark.parametrize("skill,number,item", MIXED, ids=[f"{skill}-{number}" for skill, number, _ in MIXED])
def test_every_way_to_shorten_a_mixed_item_gives_the_same_text(run, skill, number, item):  # noqa: F811
    """"단원 차시 수와 …"처럼 이음말로 이은 항목. 양식과 교과서를 함께 묻는 항목은 하나만 남기면 정한 문구로 바뀐다."""
    shape = shape_of(item)
    names = shape.parts[::2]
    for size in range(1, len(names) + 1):
        for kept in itertools.combinations(names, size):
            bare = [outside(part) for part in kept]
            lines = [", ".join(kept), ", ".join(bare), "·".join(bare), shape.shared + ", ".join(bare), ", ".join(bare) + " (정했으면)" * ("정했으면" in item)]
            found = {re.search(r"(?m)^1\. (.+)$", answer(ask(run, skill, "--ask", f"{number}: {line}")[1]))[1] for line in lines}
            assert len(found) == 1, found
            text = next(iter(found))
            assert text.startswith(shape.shared) and ("3" in str(number) or all(part in text for part in kept) and text.endswith(shape.end)), text
            assert [part for part in names if part not in kept and outside(part) in outside(text)] == [], text


def test_mixed_items_are_the_known_ones():
    assert [(skill, number) for skill, number, _ in MIXED] == [("course-plan", 4), ("course-plan", 5), ("course-plan", 6), ("course-plan", 7), ("lesson-plan", 3), ("unit-design", 2), ("unit-design", 3)]


SINGLE = [   # 한 가지만 묻는 항목은 원본 그대로, 낱말이 섞인 항목은 남긴 낱말과 원본의 안내
    ("lesson-plan", "2: 차시", "차시 (예: 3/8)"), ("class-slides", "2: 슬라이드 수", "슬라이드 수 (기본: 12장 안팎)"), ("class-slides", "4: 나눠 줄 파일인가요?", "학생에게 나눠 줄 파일인가요? (그렇다면 정답과 노트를 뺀 학생용 사본을 함께 만듭니다)"),
    (ITEM, "3: 학교 시험지 양식 파일", "학교 시험지 양식 파일"), ("course-plan", "2: 학교 학사일정 파일", "학교 학사일정 파일을 넣어 주세요 — 주별 기간, 공제일수, 시수와 시수 누계를 계산해 드립니다."),
    ("course-plan", "3: 주당 수업 시수", "이 과목의 주당 수업 시수 (여러 반을 맡아도 한 반 기준)"), ("course-plan", "4: 정기시험 날짜", "정기시험 날짜 (정했으면)"), ("course-plan", "4: 정기시험 범위", "정기시험 범위 (정했으면)"),
    ("course-plan", "4: 정기시험 날짜, 범위", "정기시험 날짜와 범위 (정했으면)"), ("course-plan", "5: 시기·시간", "학교에서 이 과목에 배정해 안내한 시기·시간 — 진도표 비고 칸에 넣습니다."), ("course-plan", "7: 작년 계획", "작년 계획 (주시면 그 형식에 맞춥니다)"),
    ("course-plan", "6: 수행평가 과제 이름, 채점기준표 받음", "수행평가 과제 이름 (정했으면, 단원 설계서가 있으면 파일로)"), ("course-plan", "6: 시기, 채점기준표, 단원 설계서 받음", "수행평가 시기 (정했으면)"),
    ("unit-design", "2: 단원 차시 수", "단원 차시 수"), ("unit-design", "2: 이 교과의 한 학기 차시 기준", "이 교과의 한 학기 차시 기준"), ("unit-design", "3: 학교 단원 설계 양식", "쓰시는 학교 단원 설계 양식(hwpx) (주시면 더 잘 만들어 드립니다. hwp 파일이면 한글에서 hwpx로 저장해 주세요)"),
    ("lesson-plan", "3: 교과서 PDF", "교과서 해당 쪽 PDF (주시면 내용과 쪽수를 맞춥니다)"), (RUBRIC, "3: 채점기준표 양식 파일", "학교 채점기준표·평가계획 양식 파일 (평가계획이라면 꼭 올려 주세요. hwp 파일이면 한글에서 hwpx로 저장해 주세요)")]


@pytest.mark.parametrize("skill,args,line", SINGLE)
def test_notes_of_a_single_item_come_back(run, skill, args, line):  # noqa: F811
    use = ("--use", "정기시험") if skill == ITEM else USE.get(skill, ())
    code, out = ask(run, skill, "--ask", args, *use)
    first = 2 if skill == ITEM else 1          # 정기시험 양식 앞에는 도구가 넣은 난이도가 온다
    assert code == 0 and f"\n{first}. {line}\n" in answer(out) + "\n", out


# ── 이미 올린 파일 ──

@pytest.mark.parametrize("args,line", [
    (["1: 차시, 교과서 받음"], "차시 (지도안, 학교 학습지 양식이 있으면 함께 올려 주세요)"), (["1: 차시, 양식 받음"], "차시 (지도안, 교과서 쪽 PDF가 있으면 함께 올려 주세요)"), (["1: 차시 (교과서와 지도안 받음)"], "차시 (학교 학습지 양식이 있으면 함께 올려 주세요)"),
    (["1: 차시, 교과서 쪽 PDF를 받았음"], "차시 (지도안, 학교 학습지 양식이 있으면 함께 올려 주세요)"), (["1: 지도안 받음"], "학년, 교과, 단원·차시 (교과서 쪽 PDF, 학교 학습지 양식이 있으면 함께 올려 주세요)"), (["1: 차시, 지도안, 교과서, 양식 받음"], "차시"),
    (["1: 차시", "--extra", "hwp"], "차시 (지도안, 교과서 쪽 PDF가 있으면 함께 올려 주세요)"), (["1: 차시 (지도안, 교과서 쪽 PDF가 있으면 함께 올려 주세요), 양식 받음"], "차시 (지도안, 교과서 쪽 PDF가 있으면 함께 올려 주세요)")])
def test_received_file_is_left_out_only_when_told(run, args, line):  # noqa: F811
    code, out = ask(run, SHEET, "--ask", *args)
    assert code == 0 and f"\n1. {line}\n" in answer(out) + "\n", out


@pytest.mark.parametrize("skill,args,gone", [(SHEET, ["범위", "1"], "교과서 쪽 PDF"), (SHEET, ["범위", "1: 차시"], "교과서 쪽 PDF"), ("class-slides", ["범위", "1: 차시"], "교과서 쪽 PDF"), ("lesson-plan", ["범위", "3"], "교과서 해당 쪽"), ("unit-design", ["범위", "3"], "교과서 단원 PDF")])
def test_asking_the_range_means_the_textbook_is_here(run, skill, args, gone):  # noqa: F811
    code, out = ask(run, skill, "--ask", *args)
    assert code == 0 and "교과서 몇 쪽부터" in out and gone not in answer(out), out


def test_file_left_out_without_a_word_is_told_with_forms_that_pass(run):  # noqa: F811
    code, out = ask(run, SHEET, "--ask", "1: 차시 (지도안이 있으면 함께 올려 주세요)")
    assert code == 1 and "교과서 쪽 PDF, 학교 학습지 양식" in out
    forms = re.findall(r'--ask "(1: [^"]+)"', re.split("고친 질문 전체|옵션과 칸", out)[0])
    assert forms == ["1: 차시", "1: 차시, 교과서 쪽 PDF 받음, 학교 학습지 양식 받음"]
    assert [PAREN_TEXT in answer(ask(run, SHEET, "--ask", forms[0])[1]), "1. 차시 (지도안이 있으면 함께" in answer(ask(run, SHEET, "--ask", forms[1])[1])] == [True, True]


@pytest.mark.parametrize("skill,text,note", [(SHEET, "1: 차시, 사진 받음", "쓸 수 있는 이름: 지도안"), (SHEET, "3: 교과서 받음", "없음"), (SHEET, "1: 지도안", "무엇을 묻는지 알 수 없음"), (RUBRIC, "2: 점수: 총점, 점수", "무엇을 묻는지 알 수 없음")])
def test_unclear_words_are_told(run, skill, text, note):  # noqa: F811
    code, out = ask(run, skill, "--ask", text, *USE.get(skill, ()))
    assert code == 1 and note in out, out


# ── 코드 검토에서 나온 것 (r47, 2026-12-18): 조용히 빠지거나 더해지는 항목, 다시 막히는 고친 꼴 ──

BOTH = ("교과서와 양식 받음", "교과서·양식 받음", "양식과 교과서 받음")
REVIEWED = [   # (스킬, 명령, 나가야 하는 글, 없어야 하는 글)
    (SHEET, '"1: 차시, 교과서 쪽 PDF 파일 받음"', ["1. 차시 (지도안, 학교 학습지 양식이"], ["교과서"]), (SHEET, '"1: 차시·교과서 받음"', ["1. 차시 (지도안, 학교 학습지 양식이"], ["교과서"]),
    ("lesson-plan", '"3: 교과서 PDF 받음"', ["1. 쓰시는 학교 양식(hwpx) ("], ["교과서 해당"]), ("lesson-plan", '"3: 학교 양식 파일 받음"', ["1. 교과서 해당 쪽 PDF ("], ["쓰시는"]), ("unit-design", '"3: 단원 설계 양식 받음"', ["1. 교과서 단원 PDF ("], ["쓰시는"]),
    ("lesson-plan", '"3: 양식, 교과서 받음"', ["1. 쓰시는 학교 양식(hwpx) ("], ["교과서 해당"]), ("lesson-plan", '"3: 양식 (교과서 받음)"', ["1. 쓰시는 학교 양식(hwpx) ("], ["교과서 해당"]),
    *[(skill, f'"2" "3: {text}"', ["1. "], ["\n2. "]) for skill in ("lesson-plan", "unit-design") for text in BOTH],
    (RUBRIC, '"2" "3: 양식 받음" --use 채점기준표', ["1. 점수: "], ["\n2. "]), (ITEM, '"2" "3: 양식 받음" --use 정기시험', ["1. 문항 구성", "2. 난이도: "], ["\n3. "]), ("course-plan", '"7: 양식 받음"', ["1. 작년 계획 (주시면"], ["양식(hwpx)"]),
    *[(ITEM, f'"1: 출제 범위" "2: {text}" --use 단원평가', ["2. 문항 구성: 총 ○문항 = 선택형", "배점 또는 총점", "| 학교급 |"], []) for text in ("문항 구성과 배점", "문항 구성, 배점", "구성과 배점", "문항 구성 총점")],
    (SHEET, '"2: 개념 / 활동지, 몇 쪽"', ["1. 유형과 분량: 개념 정리 / 활동지, 몇 쪽 (기본: 개념 정리, 1~2쪽)"], ["복습"]),
    (RUBRIC, '"1: 과제 (성취기준은 모르시면 찾아 드립니다)" --use 채점기준표', ["1. 과제, 성취기준 (모르시면 찾아 드립니다)"], []), (RUBRIC, '"1: 과제(성취기준)" --use 채점기준표', ["1. 과제, 성취기준 (모르시면"], []), (SHEET, '"1: 단원(차시)"', [f"1. 단원·차시 {PAREN_TEXT}"], []),
    (SHEET, '"1: 학년 교과 단원 차시"', [f"1. 학년, 교과, 단원·차시 {PAREN_TEXT}"], [])]


@pytest.mark.parametrize("skill,command,there,gone", REVIEWED)
def test_reviewed_ways_keep_every_item(run, skill, command, there, gone):  # noqa: F811
    code, out = ask(run, skill, "--ask", *shlex.split(command))
    assert code == 0, out
    assert [part for part in there if part not in answer(out)] == [] and [part for part in gone if part in answer(out)] == [], answer(out)


UPLOADED = "중2 과학 '힘과 운동' 학습지 만들어 줘. 교과서 파일 올렸어"
FORMS = [   # (스킬, 요청, 명령, 고친 꼴들, 마지막 꼴로 나가는 글)
    (SHEET, UPLOADED, '"1: 차시 범위, 교과서 받음"', ["1: 차시, 교과서 쪽 PDF 받음"], "1. 차시 (지도안, 학교 학습지 양식이 있으면"), (SHEET, UPLOADED, '"1: 차시와, 교과서 받음"', ["1: 차시, 교과서 쪽 PDF 받음"], "1. 차시 (지도안, 학교 학습지 양식이 있으면"),
    (SHEET, UPLOADED, '"1: 차시, 교과서 파일"', ["1: 차시, 교과서 쪽 PDF 받음"], "1. 차시 (지도안, 학교 학습지 양식이 있으면"),          # 올렸다고 한 교과서를 1번 괄호에서 다시 달라고 하지 않는다 (r48 넷째 검토 A3) (SHEET, UPLOADED, '"1: 차시, 교과서 받음 (지도안이 있으면 함께 올려 주세요)"', ["1: 차시, 교과서 쪽 PDF 받음", "1: 차시, 교과서 쪽 PDF 받음, 학교 학습지 양식 받음"], "1. 차시 (지도안이 있으면"),
    (SHEET, UPLOADED, '"1: 학년, 차시, 교과서 받음"', ["1: 차시, 교과서 쪽 PDF 받음"], "1. 차시 (지도안, 학교 학습지 양식이"), (SHEET, "중2 과학 학습지 만들어 줘", '"1: 단원, 범위"', ["1: 단원·차시"], "1. 단원·차시 (지도안, 교과서"),
    (ITEM, "문제 만들어 줘. 교과서도 올렸어", '"1: 출제 범위, 교과서 받음" --use 정기시험', ["1: 학년, 용도(형성평가·단원평가·정기시험), 출제 범위, 교과서 쪽 PDF 받음"], "1. 학년, 용도(형성평가·단원평가·정기시험), 출제 범위 (수업 자료가 있으면 함께)"),          # 학년: 교사가 말하지 않았다 (r48 넷째 검토)
    ("course-plan", "진도계획 만들어 줘. 파일 올렸어. 나머지는 알아서", '"6: 시기 (단원 설계서가 있으면 파일로)"', ["6: 시기", "6: 시기, 채점기준표 받음"], "1. 수행평가 시기 (정했으면, 단원 설계서가 있으면 파일로)")]


@pytest.mark.parametrize("skill,said,command,forms,line", FORMS)
def test_told_form_keeps_the_items_and_the_received_files(run, skill, said, command, forms, line):  # noqa: F811
    extra = ["2", "3"] if skill == SHEET else []
    notes = ["--said-note", *handed_notes(skill)] if "나머지는 알아서" in said and handed_notes(skill) else []          # B1: 맡김도 요청을 옮긴 note로 (6번은 이 시험이 묻는다)
    said = f"{said}. {TOLD_ALL[skill][0]}" if notes else said          # r50: 맡긴 말로는 지나지 못하므로 항목마다 표지가 든 말을 요청에 더한다
    code, out = ask(run, skill, "--said", said, "--ask", *shlex.split(command), *([] if "--use" in command else extra), *notes)
    told = list(dict.fromkeys(re.findall(r'--ask "(\d: [^"]+)"', re.split("고친 질문 전체|옵션과 칸", out)[0])))
    if code == 0:          # 뜻이 하나인 말은 되돌리지 않는다
        assert line in answer(out), answer(out)
        return
    assert code == 1 and told == forms, out
    use = ("--use", "모름") if skill == ITEM else ()
    more = ["2", "3"] if skill == ITEM else extra          # 문항도 빠진 2·3번을 함께 묻는다 (r48 넷째 검토: 교과서를 올렸다는 말이 빠짐 검사를 막지 않는다)
    for form in forms:
        code, out = ask(run, skill, "--said", said, "--ask", form, *more, *use, *notes)
        assert code == 0, out
    assert line in answer(out), answer(out)


def test_a_long_line_without_commas_ends_at_once(run):  # noqa: F811
    """이음표 없이 길게 이으면 걸리는 시간이 낱말마다 세 배로 늘어 1분이 넘었다."""
    started = time.perf_counter()
    for text in ("학년 교과 단원 차시 지도안 교과서 쪽 PDF 학교 학습지 양식이 있으면 함께 올려 주세요", "학년 교과 " * 40, "단원과 차시와 " * 40):
        assert ask(run, SHEET, "--ask", f"1: {text}")[0] in (0, 1)
    assert time.perf_counter() - started < 10


# ── 고친 꼴은 AI가 적은 것보다 덜 묻지 않는다 (r47의 둘째 검토, 2026-12-18) ──

PERIODS = "1: 단원·차시"
KEPT = [   # (스킬, 번호, 줄인 글, 고친 꼴)
    (RUBRIC, 2, "총점, 영역별 배점", "2: 총점, 영역별 점수"), (RUBRIC, 2, "총점, 평가 영역 수, 영역별 점수, 미참여 학생 점수", "2"), (RUBRIC, 2, "영역별 점수, 미참여 학생 점수", "2: 영역별 점수, 수행평가에 참여하지 않은 학생의 점수"), (RUBRIC, 2, "총점, 반영 비율", "2"),
    (RUBRIC, 1, "학년, 과목, 과제", "1: 학년, 교과, 과제"), ("unit-design", 1, "학년, 교과, 단원", "1"), ("unit-design", 1, "학년, 단원", "1: 학년, 단원명"), (ITEM, 2, "문항 수, 배점", "2"), (ITEM, 1, "학년, 교과, 단원", "1"),
    (SHEET, 1, "학년, 과목, 단원", "1: 학년, 교과, 단원"), ("class-slides", 1, "학년, 과목, 단원", "1: 학년, 교과, 단원"), ("lesson-plan", 1, "학년, 과목, 단원", "1"), ("course-plan", 1, "학년, 교과, 학기", "1: 학년, 과목, 학기"), ("course-plan", 1, "학기, 반", "1: 학기, 맡은 학급"),
    ("class-slides", 1, "학년, 주제", "1: 학년, 단원"), (SHEET, 1, "차시, 학생 특성", "1"), (SHEET, 1, "복습할 범위", PERIODS), (SHEET, 1, "대상", "1"), (SHEET, 1, "차시 (어디까지 할지)", "1"), (SHEET, 1, "차시 (과목)", "1: 교과, 차시")]


@pytest.mark.parametrize("skill,number,text,form", KEPT)
def test_fixed_form_never_asks_less(run, skill, number, text, form):  # noqa: F811
    same_as_the_form(run, skill, number, text, form)


# 다른 말 -> 묻는 원본 항목의 낱말들. None은 무엇을 묻는지 확실하지 않은 말 (번호 전체를 권해야 한다)
OTHER_WORDS = {SHEET: {"과목": ["교과"], "주제": ["단원"], "범위": ["단원", "차시"], "대상 학년": ["학년"], "복습할 차시": ["차시"], "반": None, "배점": None, "문항 수": None, "학생 수준": None},
               "class-slides": {"과목": ["교과"], "주제": ["단원"], "차시 범위": ["차시"], "반": None, "수업 목표": None}, ITEM: {"과목": ["교과"], "시험 범위": ["출제 범위"], "단원": None, "문항 수": None, "반": None},
               RUBRIC: {"과목": ["교과"], "과제명": ["과제"], "단원": None, "배점": None, "주제": None}, "lesson-plan": {"과목": ["교과"], "단원": ["단원 또는 주제"], "주제": ["단원 또는 주제"], "차시 수": None},
               "unit-design": {"과목": ["교과"], "단원": ["단원명"], "주제": ["단원명"], "반": None}, "course-plan": {"교과": ["과목"], "반": ["맡은 학급"], "담당 반": ["맡은 학급"], "단원": None, "시수": None}}
MARKS = ("", "교과서 올림", "교과서 받음", "교과서 있음", "지도안, 교과서 받음")


def _follow(run, skill, text):
    """알림의 고친 꼴을 끝까지 따라간 완성본의 1번. "있음"은 올린 것으로 따른다."""
    form, use = f"1: {text}", ("--use", "정기시험") if skill == ITEM else USE.get(skill, ())
    for _ in range(4):
        code, out = ask(run, skill, "--ask", form, *use)
        if code == 0:
            return re.search(r"\n1\. (.+)", answer(out))[1]
        form = re.findall(r'--ask "(1[^"]*)"', out)[0]
    raise AssertionError((skill, text, out))


@pytest.mark.parametrize("skill", sorted(OTHER_WORDS))
def test_following_the_forms_keeps_every_item_for_mixed_words(run, skill):  # noqa: F811
    original = load_source(skill).ask.items[0]
    original = original.replace("용도(형성평가·단원평가·정기시험), ", "")
    names = [PAREN.sub("", name) for name in shape_of(original).parts[::2]]
    takes_files = "교과서" in original
    for size in (0, 1, 2):
        for kept in itertools.combinations(names, size):
            for word, means in OTHER_WORDS[skill].items():
                for place, mark in itertools.product((0, len(kept)), MARKS if takes_files else ("",)):
                    text = ", ".join([*kept[:place], word, *kept[place:], *([mark] if mark else [])])
                    if skill == ITEM and "지도안" in text:
                        continue
                    line = _follow(run, skill, text)
                    head, _, files = line.partition(" (")
                    wanted = {*kept, *means} if means else set(names)
                    assert {name for name in names if name in re.split(r", |·", head)} == wanted, (text, line)
                    assert not takes_files or ("교과서" in files) == (not mark), (text, line)


@pytest.mark.parametrize("said,text,gone", [("중2 과학 학습지 만들어 줘", "학년, 과목, 주제", {"학년", "교과"}), ("3학년 수학 학습지 만들어 줘", "학년, 과목, 차시", {"교과", "더함:단원"}), ("학습지 만들어 줘", "학년, 과목, 차시", {"더함:단원"}),
                                            ("중2 수학 '일차함수' 단원 복습 학습지 만들어 줘", "복습할 범위: 단원 전체인지 일부 차시인지", {"학년", "교과", "단원"}), ("중2 수학 '일차함수' 단원 복습 학습지 만들어 줘", "복습할 범위", {"단원"}), ("중2 수학 단원 정리 학습지 만들어 줘", "학년, 과목, 주제", {"학년", "교과", "차시"})])
def test_only_what_the_teacher_said_is_dropped(run, said, text, gone):  # noqa: F811
    """고친 꼴이 처음보다 적게 묻는 것은 교사가 이미 말한 항목을 뺀 때뿐이다. 요청에 단원이 없는데 빠뜨렸으면 더한다."""
    meant = {"학년, 과목, 주제": {"학년", "교과", "단원", "차시"}, "학년, 과목, 차시": {"학년", "교과", "차시"}, "복습할 범위": {"단원", "차시"}}.get(text, {"학년", "교과", "단원", "차시"})
    form = f"1: {text}"
    for _ in range(4):
        code, out = ask(run, SHEET, "--said", said, "--ask", form, "2: 복습, 몇 쪽" if "복습" in said else "2", "3")
        if code == 0:
            break
        form = re.findall(r'--ask "(1[^"]*)"', out)[0]
    assert code == 0 and set(re.split(r", |·", re.search(r"\n1\. (.+?) \(", answer(out))[1])) == (meant - gone | {"단원"} if "더함:단원" in gone else meant - gone), out


@pytest.mark.parametrize("text,line", [("단원·차시 (지도안, 교과서 받음)", "단원·차시 (학교 학습지 양식이 있으면"), ("단원·차시 (지도안이 있으면 함께, 교과서 받음)", "단원·차시 (지도안, 학교 학습지 양식이"), ("차시 (교과서·지도안 받음)", "차시 (학교 학습지 양식이"),
                                       ("차시, 교과서 올림", "차시 (지도안, 학교 학습지 양식이"), ("차시, 교과서 쪽 PDF 첨부함", "차시 (지도안, 학교 학습지 양식이"), ("차시, 지도안과 교과서 올렸음", "차시 (학교 학습지 양식이")])
def test_received_files_in_other_words(run, text, line):  # noqa: F811
    code, out = ask(run, SHEET, "--ask", f"1: {text}")
    assert code == 0 and f"\n1. {line}" in answer(out), out


def test_a_paren_that_is_not_about_files_is_not_lost(run):  # noqa: F811
    code, out = ask(run, SHEET, "--ask", "1: 차시 (교과서 받음, 학생 특성)")
    assert code == 1 and '"특성"' in out and '--ask "1: 교과서 쪽 PDF 받음"' in out, out


@pytest.mark.parametrize("value,count", [(["2,4~7"], 5), (["1: 맡은 학급, 2~7"], 7), (["1: 맡은 학급", "2,4~5,7"], 5), (["3~1"], None), (["7,3,1"], 3)])
def test_number_ranges_in_every_place(run, value, count):  # noqa: F811
    code, out = ask(run, "course-plan", "--ask", *value)
    assert (code == 0) == (count is not None), out
    assert count is None or len(re.findall(r"^\d\. ", answer(out), re.M)) == count
    items = [item[:6] for item in load_source("course-plan").ask.items]
    places = [answer(out).find(item) for item in items if item in answer(out)] if count else []
    assert places == sorted(places)                           # 적은 차례와 상관없이 원본의 차례


def test_the_use_is_not_asked_for_twice(run):  # noqa: F811
    code, out = ask(run, ITEM, "--use", "모름", "--ask", "1: 용도, 출제 범위, 학생 특성", "2")
    assert code == 1 and "1번에서 용도를 물어야" not in out, out


def test_thousands_of_spaces_end_at_once(run):  # noqa: F811
    started = time.perf_counter()
    ask(run, SHEET, "--ask", f"1: 차시{' ' * 20000}(지도안{' ' * 20000}", "2")
    run(SHEET, {"종류": "질문", "요청": "학습지 만들어 줘", "질문": f"1: 차시{' ' * 20000}(지도안"})
    assert time.perf_counter() - started < 5


# ── 공개된 새 요청 열 가지 (r46, 2026-12-18): AI가 실제로 쓴 명령 -> 나가야 하는 글 ──
USE_LINE, EXAM_FILES = "용도(형성평가·단원평가·정기시험), 출제 범위", "(교과서 쪽 PDF나 수업 자료가 있으면 함께)"
SLIDE_FILES = "(지도안, 교과서 쪽 PDF, PPT 템플릿이 있으면 함께 올려 주세요)"
OPENED = [
    (SHEET, "중3 사회 복습 학습지 3쪽으로 부탁해", '--ask "1: 단원, 차시" "3" --year ask', [f"2. 단원·차시 {PAREN_TEXT}", f"3. {LEVEL_ITEM}"]),
    (SHEET, "초3 과학 자석 단원 관찰 기록지 만들어 줄래", '--ask "1: 차시" "2" "3" --year ask', [f"2. 차시 {PAREN_TEXT}", f"3. 유형과 분량: {TYPES}, 몇 쪽 (기본: 개념 정리, 1~2쪽)"]),
    (ITEM, "고1 수학 쪽지 시험 낼 건데 도와줘", '--ask "1: 출제 범위" "2,3" --use 형성평가 --year ask', [f"2. 출제 범위 {EXAM_FILES}", "3. 문항 구성: 총 ○문항 = "]),
    (ITEM, "중2 역사 지필평가 문제 부탁해", '--ask "1: 출제 범위" "2,3" --use 정기시험 --year ask', [f"2. 출제 범위 {EXAM_FILES}", "4. 난이도: ", "5. 학교 시험지 양식 파일", "정기시험 문항은 학교 평가 보안"]),
    (ITEM, "초6 국어 평가 문제 만들어 줘", '--ask "1: 용도, 출제 범위 (교과서 쪽 PDF나 수업 자료가 있으면 함께)" "2,3" --use 모름 --year ask', [f"2. {USE_LINE} {EXAM_FILES}", "4. 정기시험이면 학교"]),
    (ITEM, "초6 국어 평가 문제 만들어 줘", '--ask "1: 용도·출제 범위,2,3" --use 모름 --year ask', [f"2. {USE_LINE} {EXAM_FILES}"]),
    (RUBRIC, "고1 영어 말하기 수행평가 계획 세우고 싶어", '--ask "1: 과제·성취기준" "2" --use 평가계획 --year ask', ["2. 과제, 성취기준 (모르시면 찾아 드립니다)", "학교 평가계획서 양식 파일을"]),
    ("lesson-plan", "초4 음악 세안으로 지도안 하나", '--ask "1: 단원" "2" "3" --year ask --if-any "공개수업, 학습 환경"', ["2. 단원 또는 주제", "3. 차시 (예: 3/8)", "있으면 알려 주세요: 공개수업 여부, 학습 환경"]),
    ("lesson-plan", "내년에 쓸 중2 체육 지도안", '--ask "1: 단원 또는 주제" "2" "3" --year "교사가 말함: 내년(2027학년도)"', ["1. 단원 또는 주제", "있으면 알려 주세요: 세안 여부(기본은 약안), 공개수업 여부, 학습 환경"]),
    ("unit-design", "중3 도덕 단원 설계, 프로젝트 수업으로", '--ask "1: 단원명,2,3" --year ask --if-any "성취기준, 수행과제 아이디어"', ["2. 단원명", "있으면 알려 주세요: 성취기준(모르시면 찾아 드립니다), 수행과제 아이디어"]),
    ("class-slides", "중1 기술·가정 수업 자료 피피티, 애들한테 나눠 줄 거야", '--ask "1: 단원, 차시" "2,3" --year ask', [f"2. 단원·차시 {SLIDE_FILES}", "3. 슬라이드 수 (기본: 12장 안팎)"])]


@pytest.mark.parametrize("skill,said,command,there", OPENED)
def test_opened_requests_get_every_note(run, skill, said, command, there):  # noqa: F811
    code, out = ask(run, skill, "--said", said, *shlex.split(command), today=DECEMBER)
    assert code == 0, out
    assert [part for part in there if part not in answer(out)] == [], answer(out)


@pytest.mark.parametrize("text", ["단원이나 주제, 차시", "단원(주제), 차시"])
def test_slides_ask_the_unit_the_teacher_did_not_say(run, text):  # noqa: F811
    """승인 문구에 단원이 없어 AI가 물으려다 막히고 차시만 물었다. 문구에 단원을 넣었다 (사용자 결정, 2026-12-18)."""
    said = ("--said", "중1 기술·가정 수업 자료 피피티, 애들한테 나눠 줄 거야")
    code, out = ask(run, "class-slides", *said, "--ask", f"1: {text} {SLIDE_FILES}", "2,3")
    assert code == 0 or '고친 꼴: --ask "1: 단원·차시"' in out, out
    assert f"\n1. 단원·차시 {SLIDE_FILES}\n2. 슬라이드 수" in answer(ask(run, "class-slides", *said, "--ask", "1: 단원·차시", "2,3")[1])
    code, out = ask(run, "class-slides", "--said", "중3 과학 '화학 반응의 규칙' 단원 PPT 만들어 줘", "--ask", "1: 차시", "2,3,4")
    assert code == 0 and f"\n1. 차시 {SLIDE_FILES}\n" in answer(out), out


# ── 예시가 평가 사례의 정답을 담지 않는가 (main의 판정, 2026-12-18) ──

def test_worksheet_example_is_not_the_answer_to_an_eval_case():
    """예시를 그대로 베껴도 통과하면 평가가 아무것도 알려 주지 않는다. 학습지 2의 답은 "1: 차시", "2: …복습"이다."""
    source = load_source(SHEET)
    for text in (source.read("SKILL.md"), source.read("references/ask-text.md"), *ask_notice()):
        assert "분량: 복습, 몇 쪽" not in text and not re.search(r'--ask "1: 차시(?:"| \(지도안, )', text)


def ask_notice():
    from answer_items import type_forms
    return [type_forms(2, load_source(SHEET).ask.items[1])["told"]]

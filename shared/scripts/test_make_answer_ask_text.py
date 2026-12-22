"""references/ask-text.md: Python 실행이 거절됐을 때 이 문서만 보고 써도 --ask가 내는 질문과 글자까지 같아야 한다.

r40 짧은 확인에서 직접 쓴 질문은 학년도가 4번으로 가고, 예시 표 앞 문장이 빠지거나 지어낸 글로 바뀌었다 (2026-12-17).
문서의 "완성된 모양"을 그 명령의 출력과 그대로 견주므로, 문구를 바꾸고 한쪽만 고치면 실패한다."""

import datetime
import re
import shlex
from pathlib import Path

import pytest

import make_answer
from answer_sources import SKILLS, load_source
from test_make_answer import DECEMBER, MAY, answer, run  # noqa: F401  (run은 pytest 도구)
from test_make_answer_ask import DOCUMENTS, RECORDS, ask

ROOT = Path(make_answer.__file__).resolve().parents[2]
SHAPE = re.compile(r"^### ([^\n]+)\n\n`(--ask [^\n]+)`\n\n```\n(.*?)\n```$", re.M | re.S)
NOTHING, SOME, WINTER = "아무것도 말하지 않았을 때", "일부만 말했을 때", "11~2월"


def document(skill):
    return (ROOT / f"skills/{skill}/references/ask-text.md").read_text(encoding="utf-8")


SHAPES = [(skill, *shape) for skill in SKILLS for shape in SHAPE.findall(document(skill))]


@pytest.mark.parametrize("skill,title,options,written", SHAPES, ids=[f"{skill}-{title}" for skill, title, *_ in SHAPES])
def test_written_shape_is_exactly_what_the_command_gives(run, skill, title, options, written):  # noqa: F811
    today = DECEMBER if "--year ask" in options else MAY
    code, out = ask(run, skill, *shlex.split(options), today=today)
    assert code == 0, out
    year = load_source(skill).year_question(datetime.date.fromisoformat(today))
    expected = answer(out).replace(year, re.sub(r"\d{4}", "○○○○", year))
    assert written == expected, f"문서를 아래 글로 바꾼다\n{expected}"


@pytest.mark.parametrize("skill", SKILLS)
def test_each_skill_shows_the_usual_combinations(skill):
    titles = [title for name, title, *_ in SHAPES if name == skill]
    assert any(NOTHING in title for title in titles)
    needed = (SOME, WINTER) if skill in DOCUMENTS else ("여러 학생",)
    assert [word for word in needed if not any(word in title for title in titles)] == []
    assert document(skill).count("\n### ") == len(titles), "명령이나 글 묶음이 빠진 모양이 있음"


@pytest.mark.parametrize("skill", SKILLS)
def test_rules_for_writing_by_hand_are_in_the_document(skill):
    text = document(skill)
    for rule in ("## 직접 쓸 때", "차례", "거절됐다는 말", *(("빼는 법", "1번", "3~10월") if skill in DOCUMENTS else ())):
        assert rule in text, rule


# ── 바른 줄임은 막지 않는다 ──

@pytest.mark.parametrize("skill,number,text,line", [
    ("worksheet", 1, "차시(지도안, 교과서 쪽 PDF, 학교 학습지 양식이 있으면 함께)", "차시 (지도안, 교과서 쪽 PDF, 학교 학습지 양식이 있으면"), ("worksheet", 1, "단원과 차시", "단원·차시 (지도안, 교과서 쪽 PDF, 학교 학습지 양식이 있으면"), ("worksheet", 2, "유형과 분량: 활동지, 몇 쪽 (기본: 1~2 쪽)", "유형과 분량: 활동지, 몇 쪽 (기본: 1~2쪽)"),
    ("worksheet", 1, "차시와 단원", "단원·차시 (지도안, 교과서 쪽 PDF, 학교 학습지 양식이 있으면"), ("worksheet", 2, "유형과 분량은 복습, 몇 쪽", "유형과 분량: 복습, 몇 쪽 (기본: 1~2쪽)"), ("lesson-plan", 1, "단원이나 주제", "단원 또는 주제")])
def test_dropping_words_may_change_the_particle(run, skill, number, text, line):  # noqa: F811
    use = ("--use", "단원평가") if skill == "assessment-items" else ()
    code, out = ask(run, skill, "--ask", f"{number}: {text}", *use)
    assert code == 0 and f"\n1. {line}" in answer(out), out


@pytest.mark.parametrize("args", [["1. 차시", "2. 복습, 몇 쪽", "3"], ["1：차시", "2：복습, 몇 쪽", "3"], ["1: 차시; 2: 복습, 몇 쪽; 3"], ["1: 차시 2: 복습, 몇 쪽", "3"], ['1: "차시"', "2: '복습, 몇 쪽'", "3"], ["1: 차시\n2: 복습, 몇 쪽\n3"]])
def test_other_ways_to_mark_the_number(run, args):  # noqa: F811
    code, out = ask(run, "worksheet", "--ask", *args)
    assert code == 0, out
    assert "\n1. 차시 (지도안, 교과서 쪽 PDF, 학교 학습지 양식이 있으면 함께 올려 주세요)\n2. 유형과 분량: 복습, 몇 쪽 (기본: 1~2쪽)\n3. 학생 수준 차이" in answer(out)


@pytest.mark.parametrize("text,told", [("단원과 좋아하는 색", '"좋아하는", "색"'), ("좋아하는 교과", '"좋아하는"')])
def test_the_notice_names_what_is_wrong(run, text, told):  # noqa: F811
    code, out = ask(run, "worksheet", "--ask", f"1: {text}")
    assert code == 1 and told in out


# ── 본보기를 규칙대로 고쳐 쓴 글도 도구의 출력과 같다 (r41 검토) ──

def shape(skill, title):
    return next(written for name, found, _, written in SHAPES if name == skill and found.startswith(title))


def test_shapes_cover_candidates_textbook_and_hwp():
    for skill in ("lesson-plan", "unit-design"):
        assert "**성취기준 후보**" in shape(skill, SOME) and "출처: 2022 개정" in shape(skill, SOME)
    assert "교과서 몇 쪽부터" in shape("lesson-plan", SOME) and "있으면 알려 주세요" not in shape("unit-design", SOME)
    for skill in ("worksheet", "assessment-items"):
        assert "한글에서 hwpx로 저장해 다시 올려 주세요." in shape(skill, "hwp 양식")


@pytest.mark.parametrize("skill,options,written", [(s, o, w) for s, _, o, w in SHAPES if "--year ask" in o], ids=[s for s, _, o, _ in SHAPES if "--year ask" in o])
def test_winter_shape_is_the_same_in_january(run, skill, options, written):  # noqa: F811
    text = answer(ask(run, skill, *shlex.split(options), today="2027-01-10")[1])
    assert "이번 학년도(2026학년도)" in text and "다음 학년도(2027학년도)" in text
    assert re.sub(r"(학년도\()\d{4}", r"\1○○○○", text) == written


LEVELS = ["적용: 2022 개정, 중2, 2026학년도 기준", "[9과01-01]", "[9과01-02]"]
YEAR = ("이번 학년도(○○○○학년도) 자료인가요, 다음 학년도(○○○○학년도)", "이번 학년도(2026학년도) 자료인가요, 다음 학년도(2027학년도)")
FORM, SHEET_FORM = "한글에서 hwpx로 저장해 다시 올려 주세요.", "(지도안, 교과서 쪽 PDF, 학교 학습지 양식이"
LIST = "2. 학년, 출제 범위 (교과서 쪽 PDF나 수업 자료가 있으면 함께)"
HAND = [        # (상황, 스킬, 본보기, 고친 곳, 명령, 날짜)
    ("1월, 교과서 올린 정기시험", "assessment-items", WINTER, [YEAR, (LIST, "2. 교과서 몇 쪽부터 몇 쪽까지 출제할까요?")], ["범위", "2,3", "--use", "정기시험", "--year", "ask"], "2027-01-10"),
    ("정기시험, hwp 양식", "assessment-items", SOME + " (정기시험", [("\n3. 학교 시험지 양식 파일", ""), ("$", "\n\n" + FORM)],
     ["1: 출제 범위 (교과서 쪽 PDF나 수업 자료가 있으면 함께)", "2", "--use", "정기시험", "--extra", "hwp"], MAY),
    ("hwp 양식과 교과서", "worksheet", NOTHING, [("1. 학년, 교과, 단원·차시 " + SHEET_FORM, "1. 교과서 몇 쪽부터 몇 쪽까지 학습지로 만들까요?\n2. 차시 (지도안이"), ("\n3. 학생", "\n4. 학생"), ("\n2. 유형", "\n3. 유형"), ("$", "\n\n" + FORM)],
     ["범위", "1: 차시 (지도안이 있으면 함께 올려 주세요)", "2,3", "--extra", "hwp"], MAY),
    ("평가계획, 양식만 남음", "rubric", SOME + " (평가계획", [("\n\n수행평가 자료를 만들기 위해.*$", "")], ["3", "--use", "평가계획"], MAY),
    ("교과서 안 올림, 후보 있음", "lesson-plan", SOME, [("1. 교과서 몇 쪽부터 몇 쪽까지 지도안에 담을까요?\n2. 차시", "1. 차시"), ("3. 쓰시는 학교 양식(hwpx) (주시면 그 파일에 내용을 채웁니다.", "2. 쓰시는 학교 양식(hwpx)과 교과서 해당 쪽 PDF (주시면 더 잘 만들어 드립니다. 양식은 그 파일에 내용을 채우고, 교과서는 내용과 쪽수를 맞춥니다."), ("4. 아래", "3. 아래")],
     ["2,3", "--standards", *LEVELS], MAY),
    ("후보 하나", "lesson-plan", SOME, [("\n4. 아래 성취기준 후보 중 이번 차시에 쓸 것", ""), (r"\n- \[9과01-02\][^\n]*", "")], ["범위", "2", "3: 교과서 받음", "--standards", *LEVELS[:2]], MAY),
    ("고른 까닭을 적은 후보", "unit-design", SOME, [("\n\n출처: ", "\n\n단원에 든 것을 모두 담았습니다.\n\n출처: ")], ["2,3", "--standards", *LEVELS, "까닭: 단원에 든 것을 모두 담았습니다."], MAY),
    ("고등학교 학점 예", "unit-design", NOTHING, [("학기 차시 기준", "학기 차시 기준 (예: 한국사1은 3학점이라 한 학기 48차시입니다)")], ["1", "2: 단원 차시 수와 이 교과의 한 학기 차시 기준 (예: 한국사1은 3학점이라 한 학기 48차시입니다)", "3"], MAY),
    ("셋 다 말함", "subject-record", NOTHING, [(r"\*\*반 전체에.*?(?=\*\*학생마다)", "")], ["자료, 학년과 과목 말함, 수업 활동 말함, 평가 기준 말함"], MAY),
]


@pytest.mark.parametrize("skill,title,changes,options,today", [case[1:] for case in HAND], ids=[case[0] for case in HAND])
def test_shape_changed_by_the_rules_equals_the_command(run, skill, title, changes, options, today):  # noqa: F811
    written = shape(skill, title)
    for old, new in changes:
        is_pattern = old == "$" or ".*" in old or "[^" in old
        written, count = re.subn(old if is_pattern else re.escape(old), lambda _, new=new: new, written, count=1, flags=re.S)
        assert count == 1, old
    options = options if options[0].startswith("--") else ["--ask", *options]
    code, out = ask(run, skill, *options, today=today)
    assert code == 0, out
    assert written == answer(out)

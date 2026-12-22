"""make_answer.py: 적은 글을 말없이 버리거나 틀리게 읽지 않는지, 바른 답변을 막지 않는지 (main의 전수 확인, 2026-12-17)."""

import re
import zipfile

import pytest

from answer_files import find_places
from answer_rules import check_answer
from answer_sources import load_source
from test_make_answer import MEMO, answer, record, run  # noqa: F401  (run은 pytest 도구)

APPLIED = "적용: 2022 개정, 고2 물리학, 2026학년도 기준"
REASON = "고시문에는 '힘과 운동' 영역이 없어 힘을 다루는 것을 담았습니다. [12물리01-04]~[12물리01-06]은 일과 에너지를 다루어 뺐습니다."
CRISIS = "위기 내용이 함께 있습니다. 학교폭력, 아동학대, 자해와 관련된 일은 학교의 공식 절차에 따라 먼저 처리해 주세요."


@pytest.fixture
def result(run, tmp_path):  # noqa: F811
    """만든 파일 하나를 알리는 결과 답변."""
    (tmp_path / "학습지.html").write_text("<p>1. 광합성의 뜻을 쓰세요.</p>", encoding="utf-8")

    def call(skill="worksheet", extra="", **sections):
        body = "**만든 파일**\n- `학습지.html`: 학습지" + extra
        return run(skill, {"종류": "결과", "본문": body, **{key.replace("_", " "): text for key, text in sections.items()}},
                   "--files", tmp_path / "학습지.html")
    return call


def ask(run, skill="unit-design", **sections):  # noqa: F811
    return run(skill, {"종류": "질문", "질문": "2", **{key.replace("_", " "): text for key, text in sections.items()}})


# ── 성취기준 후보 ──

def test_codes_in_the_reason_are_not_candidates(run):  # noqa: F811
    code, out = ask(run, 성취기준_후보=f"{APPLIED}\n[12물리01-01]\n- [12물리01-02]\n까닭: {REASON}")
    assert code == 0, out
    text = answer(out)
    assert re.findall(r"^- \[(.+?)\]", text, re.M) == ["12물리01-01", "12물리01-02"]
    assert REASON in text and text.index(REASON) < text.index("출처: 2022")


@pytest.mark.parametrize("line", ["[12물리01-04]~[12물리01-06]은 뺐습니다", "[12물리01-04]~[12물리01-06]", "힘을 다루는 것을 골랐습니다",
                                  "[12물리01-04] 지어낸 문장", "적용: 2015 개정"])
def test_other_lines_among_candidates_are_told(run, line):  # noqa: F811
    code, out = ask(run, 성취기준_후보=f"{APPLIED}\n[12물리01-01]\n{line}")
    assert code == 1 and "성취기준 후보" in out


def test_code_with_its_official_sentence_is_accepted(run):  # noqa: F811
    sentence = load_source("unit-design").standard_sentence("[12물리01-01]")
    code, out = ask(run, 성취기준_후보=f"{APPLIED}\n- [12물리01-01] {sentence}\n[12물리01-02], [12물리01-03]")
    assert code == 0 and len(re.findall(r"^- \[", answer(out), re.M)) == 3


def test_lesson_plan_candidates_have_no_reason(run):  # noqa: F811
    code, out = ask(run, "lesson-plan", 성취기준_후보=f"{APPLIED}\n[12물리01-01]\n까닭: {REASON}")
    assert code == 1 and "까닭" in out


def test_unknown_code_in_the_reason_is_told(run):  # noqa: F811
    code, out = ask(run, 성취기준_후보=f"{APPLIED}\n[12물리01-01]\n까닭: [12물리01-99]는 뺐습니다")
    assert code == 1 and "[12물리01-99]" in out


# ── 적은 글을 말없이 버리지 않는다 ──

def test_text_beside_the_range_question_is_told(run):  # noqa: F811
    code, out = run("worksheet", {"종류": "질문", "질문": "범위: 3단원만 할까요?"})
    assert code == 1 and "3단원만 할까요?" in out


def test_empty_free_question_is_told(run):  # noqa: F811
    assert ask(run, 질문="2\n더:")[0] == 1


def test_if_any_line_is_kept_or_told(run):  # noqa: F811
    line = next(line for line in load_source("unit-design").ask.tail if line.startswith("있으면"))
    code, out = ask(run, 있으면=line, 성취기준_후보=f"{APPLIED}\n[12물리01-01]")
    assert code == 0 and line in answer(out)
    skill = next(skill for skill in ("worksheet", "course-plan", "rubric", "lesson-plan", "class-slides", "assessment-items")
                 if not any(line.startswith("있으면 알려 주세요") for line in load_source(skill).ask.tail))
    assert ask(run, skill, 있으면="수업 자료")[0] == 1


@pytest.mark.parametrize("told", ["", "없음", "학생B가 오래 결석함"])
def test_absence_section_is_a_switch(run, told):  # noqa: F811
    assert run("subject-record", record(**{"장기결석 안내": told}), memo=MEMO)[0] == 1
    code, out = run("subject-record", record(**{"장기결석 안내": "넣음"}), memo=MEMO)
    assert code == 0 and load_source("subject-record").absence in answer(out)


def test_notice_section_takes_known_words_only(run):  # noqa: F811
    assert run("rubric", {"종류": "질문", "질문": "2", "책임 안내": "짧게 씀"})[0] == 1
    assert run("rubric", {"종류": "질문", "질문": "2", "책임 안내": "이미 냄"})[0] == 0


def test_options_that_do_nothing_are_told(run, tmp_path):  # noqa: F811
    (tmp_path / "학습지.html").write_text("<p>글</p>", encoding="utf-8")
    question = {"종류": "질문", "질문": "2"}
    assert "--files" in run("worksheet", question, "--files", tmp_path / "학습지.html")[1]
    assert "--memo" in run("worksheet", question, memo="메모")[1]
    assert "--limit" in run("worksheet", question, "--limit", "300")[1]


def test_place_numbers_anywhere_in_an_item_are_read(run, tmp_path):  # noqa: F811
    (tmp_path / "표.html").write_text("<p>총 ○면</p><p>○월 ○일</p><p>○○중학교</p>", encoding="utf-8")
    body = {"종류": "결과", "본문": "- `표.html`", "확인 필요": "- 쪽과 날짜 (자리 1) (자리 2)\n  - 학교 이름(자리 3)은 바꿔 주세요"}
    code, out = run("worksheet", body, "--files", tmp_path / "표.html")
    assert code == 0, out
    assert "자리" not in answer(out)


# ── 바른 답변을 막지 않는다 ──

@pytest.mark.parametrize("indent", ["  ", "\t", "    "])
def test_nested_checks_need_no_mark(result, indent):
    code, out = result(확인_필요=f"- 사실 두 가지\n{indent}- 1번: 용어\n{indent}- 2번: 수치")
    assert code == 0, out
    assert answer(out).endswith("- [확인 필요] 사실 두 가지\n  - 1번: 용어\n  - 2번: 수치")


def test_unmarked_parent_is_still_found():
    text = "**만든 파일**\n- 가\n\n**확인 필요**\n- 사실\n  - 용어\n- [확인 필요] 수치"
    assert any("1개 항목" in problem for problem in check_answer(text, load_source("worksheet")))


@pytest.mark.parametrize("line", ["읽기 글의 주소 minho@example.com은 지어낸 것입니다.", "문의: help@example.go.kr", "문의: info@moe.go.kr",
                                  "홍길동(가명)은 이야기 속 인물입니다."])
def test_made_up_names_and_public_contacts_pass_in_documents(result, line):
    assert result(extra="\n\n" + line)[0] == 0


@pytest.mark.parametrize("line", ["학생 메일: minho07@naver.com", "담임 kim.ms@sen.go.kr", "전화 010-0000-0000", "2학년 3반 홍길동(가명)",
                                  "홍길동(가명), 12번"])
def test_personal_contacts_are_still_blocked_in_documents(result, line):
    code, out = result(extra="\n\n" + line)
    assert code == 1 and "naver" not in out and "kim.ms" not in out and "0000" not in out


@pytest.mark.parametrize("line", ["minho@example.com", "홍길동(가명)"])
def test_records_stay_strict(run, line):  # noqa: F811
    assert run("subject-record", record(**{"더 알릴 것": line}), memo=MEMO)[0] == 1


def test_blocked_title_tells_how_to_rename(result):
    code, out = result("lesson-plan", "\n\n**확인할 것**\n- 형성평가에서 볼 점")
    assert code == 1 and "제목을 구체적으로" in out


# ── 파일의 자리 묶기 ──

def table(tmp_path, *rows):
    cell = "<hp:tc><hp:p><hp:t>{}</hp:t></hp:p></hp:tc>"
    body = "".join("<hp:tr>" + "".join(map(cell.format, row)) + "</hp:tr>" for row in rows)
    path = tmp_path / "표.hwpx"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("Contents/section0.xml", f'<s xmlns:hp="p"><hp:p><hp:tbl>{body}</hp:tbl></hp:p></s>')
    return find_places([path])


def test_same_blank_in_every_week_is_one_place(tmp_path):
    places = table(tmp_path, ("1주", "① [확인 필요] 삼각비의 활용"), ("2주", "② [확인 필요] 삼각비의 활용"), ("3주", "[확인 필요] (내용: 삼각비의 활용)"),
                   ("4주", "[확인 필요] 삼각비의 활용 (2015 개정 성취기준)"), ("정리", "①~③ [확인 필요]"), ("시험", "④, ⑤ [확인 필요]"))
    assert len(places) == 2 and places[0].spots == 4 and "같은 표시 4곳" in places[0].line()


def test_different_blanks_stay_apart(tmp_path):
    places = table(tmp_path, ("질병 결시", "[확인 필요]"), ("미인정 결시", "[확인 필요]"), ("기본점수", "○점"), ("만점", "○점"),
                   ("가 영역", "[확인 필요] 80%"), ("나 영역", "[확인 필요] 80%"), ("인정점", "[확인 필요] 결시 (질병)"), ("인정점", "[확인 필요] 결시 (생리통)"))
    assert len(places) == 8


# ── 멈춤 ──

def test_crisis_sentence_is_the_approved_one(run):  # noqa: F811
    assert f'"{CRISIS}"' in load_source("subject-record").read("references/privacy.md")
    for skill in ("subject-record", "activity-record", "behavior-record"):
        for kind in ("학교폭력 정보", "위기 내용"):
            assert CRISIS in answer(run(skill, None, "--stop", f"학생 이름, {kind}", "--where", "대화 글")[1]).splitlines()


def test_stop_answer_asking_for_more_is_told():
    text = "메모에 실명이 있어 작업을 멈췄습니다.\n\n1. 어떤 활동에서 도왔나요?\n\n```\n학생A\n- 체육 시간:\n```"
    assert any("내용을 더 묻" in problem for problem in check_answer(text, load_source("behavior-record")))


# ── 근거 표 ──

ROW = "| {} | 교사 메모({}) | 교사 관찰 |"
TWO = "[학생M, 국어 세특]\n토론에서 찬반 근거를 나누어 정리함.\n[학생M, 사회 세특]\n자료의 출처를 하나씩 확인하여 표로 정리함."
TWO_MEMO = "학생M 국어: 토론에서 찬반 근거를 나누어 정리함. 사회: 자료의 출처를 하나씩 확인하여 표로 정리함."
HEAD = "| 문장 | 근거 자료 | 확인 방식 |\n|---|---|---|\n"


def test_two_subjects_of_one_student_need_their_own_rows(run):  # noqa: F811
    one = HEAD + ROW.format("학생M 1", "찬반 근거를 나누어 정리함")
    code, out = run("subject-record", record(문장=TWO, **{"근거 표": one}), memo=TWO_MEMO)
    assert code == 1 and "사회" in out
    both = HEAD + ROW.format("국어 1", "찬반 근거를 나누어 정리함") + "\n" + ROW.format("학생M 사회 1", "출처를 하나씩 확인하여")
    code, out = run("subject-record", record(문장=TWO, **{"근거 표": both}), memo=TWO_MEMO)
    assert code == 0, out


def test_three_students_may_join_the_comparison_table(run):  # noqa: F811
    texts = {"A": "토론에서 찬반 근거를 나누어 정리함", "B": "자료의 출처를 하나씩 확인하여 표로 정리함", "C": "발표 순서를 정하고 질문에 답함"}
    table_text = "| 학생 | 맡은 일 | 문장에 쓴 사실 | 근거 자료 | 확인 방식 |\n|---|---|---|---|---|\n" + "\n".join(
        f"| 학생{name} | 일 | 사실 | 교사 메모({text}) | 교사 관찰 |" for name, text in texts.items())
    sections = record(문장="\n".join(f"[학생{name}, 국어 세특]\n{text}." for name, text in texts.items()), **{"근거 표": table_text})
    memo = "\n".join(f"학생{name}: {text}" for name, text in texts.items())
    code, out = run("subject-record", sections, memo=memo)
    assert code == 0, out
    assert run("subject-record", {**sections, "근거 표": table_text.rsplit("\n", 1)[0]}, memo=memo)[0] == 1

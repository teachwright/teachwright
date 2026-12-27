"""make_answer.py --ask: 질문은 글 파일 없이 한 줄 명령으로 낸다. 문서가 "덧붙인다"고 한 글은 도구가 붙이거나, 모르면 알린다.

질문 문구가 SKILL.md에 있으면 그대로 베껴 도구를 건너뛰었고(미리 시험 학습지 2), 이름을 적어야만 붙는 글은 빠졌다(문항 3).
이름과 내용은 모두 지어낸 것이다 (2026-12-17)."""

import re
import shlex
import zipfile
from pathlib import Path

import pytest

import make_answer
from answer_sources import SKILLS, load_source
from test_make_answer import DECEMBER, MAY, answer, hwpx, run  # noqa: F401  (run은 pytest 도구)

ROOT = Path(make_answer.__file__).resolve().parents[2]
RECORDS = ("subject-record", "activity-record", "behavior-record")
DOCUMENTS = tuple(skill for skill in SKILLS if skill not in RECORDS)
USE = {"assessment-items": ("--use", "정기시험"), "rubric": ("--use", "채점기준표")}


def ask(run, skill, *options, today=MAY):  # noqa: F811
    return run(skill, None, *options, today=today)


# ── 한 줄 명령 ──

@pytest.mark.parametrize("skill", DOCUMENTS)
def test_whole_request_comes_from_one_command(run, skill):  # noqa: F811
    source = load_source(skill)
    numbers = ",".join(str(number) for number in range(1, len(source.ask.items) + 1))
    code, out = ask(run, skill, "--ask", numbers, *USE.get(skill, ()))
    assert code == 0, out
    text = answer(out)
    assert text.startswith(source.notice or source.ask.first)
    items = list(source.ask.items)
    if skill == "assessment-items":      # 정기시험이면 도구가 난이도를 양식 앞에 넣는다
        items.insert(2, "난이도: 쉽게, 보통, 어렵게, 직접 정하기 가운데 하나 (아래 표 참고)")
    for number, item in enumerate(items, 1):      # 용도를 알면 묻지 않는다
        assert f"{number}. {item.removeprefix('정기시험이면 ').replace('용도(형성평가·단원평가·정기시험), ', '')}" in text
    assert all(line in text for line in source.ask.tail)


@pytest.mark.parametrize("args", [["2,3"], ["2", "3"], ["2, 3"], ["2 3"]])
def test_ways_to_write_the_numbers(run, args):  # noqa: F811
    text = answer(ask(run, "worksheet", "--ask", *args)[1])
    assert "\n1. 유형과 분량" in text and "\n2. 학생 수준 차이" in text and "\n3. " not in text


@pytest.mark.parametrize("args", [["1: 단원·차시", "2", "3"], ["1: 단원·차시, 2, 3"], ["1: 단원·차시", "2,3"]])
def test_shortened_item_needs_no_file(run, args):  # noqa: F811
    """학습지 2: 과목과 단원을 말한 요청은 1번을 줄여야 한다. 글 파일을 써야 했던 자리다."""
    code, out = ask(run, "worksheet", "--ask", *args, "--year", "ask", today=DECEMBER)
    assert code == 0, out
    rows = re.findall(r"(?m)^\d\. .+$", answer(out))
    assert rows[0].startswith("1. 이번 학년도(2026학년도)") and rows[1] == "2. 단원·차시 (지도안, 교과서 쪽 PDF, 학교 학습지 양식이 있으면 함께 올려 주세요)" and len(rows) == 4


def test_added_words_are_still_blocked(run):  # noqa: F811
    code, out = ask(run, "worksheet", "--ask", "1: 단원과 좋아하는 색", "2")
    assert code == 1 and "승인 문구에 없는 말" in out and "--ask" in out


def test_range_question_goes_first(run):  # noqa: F811
    assert "\n1. 교과서 몇 쪽부터 몇 쪽까지 학습지로 만들까요?\n2. 유형과 분량" in answer(ask(run, "worksheet", "--ask", "범위,2")[1])


@pytest.mark.parametrize("told,kept,gone", [("교과서", "쓰시는 학교 양식(hwpx)", "교과서 해당"), ("양식", "교과서 해당 쪽 PDF", "쓰시는 학교")])
def test_lesson_plan_swaps_the_third_item_by_name(run, told, kept, gone):  # noqa: F811
    code, out = ask(run, "lesson-plan", "--ask", "1,2", f"3: {told} 받음")
    assert code == 0, out
    assert f"\n3. {kept}" in answer(out) and gone not in answer(out)


@pytest.mark.parametrize("skill", ["lesson-plan", "unit-design"])
def test_standard_candidates_need_no_file(run, skill):  # noqa: F811
    code, out = ask(run, skill, "--ask", "2,3", "--standards", "적용: 2022 개정, 고2 물리학, 2026학년도 기준", "[12물리01-01]")
    assert code == 0, out
    text = answer(out)
    assert "**성취기준 후보** (2022 개정, 고2 물리학, 2026학년도 기준)\n- [12물리01-01] " in text and "출처: 2022 개정 교육과정" in text


# ── 학년도 ──

def test_winter_command_must_say_how_the_year_is_known(run):  # noqa: F811
    code, out = ask(run, "worksheet", "--ask", "2", today=DECEMBER)
    assert code == 1 and "학년도" in out and "--year" in out
    assert ask(run, "worksheet", "--ask", "2", "--year", "ask", today=DECEMBER)[0] == 0
    code, out = ask(run, "worksheet", "--ask", "2", "--year", "교사가 말함: 내년 수업", today=DECEMBER)
    assert code == 0 and "이번 학년도(" not in answer(out)


@pytest.mark.parametrize("sections", [None, {"종류": "질문", "질문": "2", "학년도": "묻기"}])
def test_year_is_not_asked_outside_winter(run, sections):  # noqa: F811
    """예시 명령의 --year ask를 봄에 그대로 옮긴 때. 교사가 다른 날짜를 말했으면 --today로 나간다."""
    options = () if sections else ("--ask", "2", "--year", "ask")
    code, out = run("worksheet", sections, *options)
    assert code == 1 and "--today" in out
    assert run("worksheet", sections, *options, today=DECEMBER)[0] == 0


# ── 문항과 수행평가의 용도 ──

def test_regular_exam_question_carries_every_notice(run):  # noqa: F811
    """문항 3: 보안 안내, 비율 한 줄, 학교급 예시를 이름을 적지 않아도 정한 자리에 붙인다."""
    source = load_source("assessment-items")
    code, out = ask(run, "assessment-items", "--ask", "1,2,3", "--use", "정기시험", "--year", "ask", today=DECEMBER)
    assert code == 0, out
    text = answer(out)
    parts = [source.notice, "정기시험 문항은 학교 평가 보안", source.ask.first, "1. 이번 학년도(", "4. 난이도: ", "5. 학교 시험지 양식", "서·논술형 비율이", "3번은 아래 예시를", "| 학교급 |", "| 수준 |"]
    places = [text.index(part) for part in parts]
    assert places == sorted(places) and all(text.count(part) == 1 for part in parts)


@pytest.mark.parametrize("use,there,gone", [
    ("정기시험, 비율 말함", ["정기시험 문항은 학교 평가 보안"], ["서·논술형 비율이"]),
    ("형성평가", ["\n2. 문항 구성"], ["시험지 양식", "정기시험 문항은 학교 평가 보안", "서·논술형 비율이"]),
    ("모름", ["\n3. 정기시험이면 학교 시험지 양식"], ["정기시험 문항은 학교 평가 보안", "서·논술형 비율이"])])
def test_notices_follow_the_use(run, use, there, gone):  # noqa: F811
    text = answer(ask(run, "assessment-items", "--ask", "1,2,3", "--use", use)[1])
    assert [part for part in there if part not in text] == [] and [part for part in gone if part in text] == []


def test_missing_use_is_told(run):  # noqa: F811
    for skill, name in (("assessment-items", "정기시험"), ("rubric", "평가계획")):
        code, out = ask(run, skill, "--ask", "1")
        assert code == 1 and "용도" in out and name in out and "--use" in out


def test_security_notice_is_said_once(run):  # noqa: F811
    code, out = ask(run, "assessment-items", "--ask", "2", "--use", "정기시험, 보안 안내함", "--later")
    assert code == 0 and "학교 평가 보안" not in out and "AI가 만드는 것은" not in answer(out)


def test_plan_request_asks_for_the_form_and_drops_the_third(run):  # noqa: F811
    text = answer(ask(run, "rubric", "--ask", "1,2,3", "--use", "평가계획")[1])
    assert text.index("학교 평가계획서 양식 파일을 올려 주세요.") < text.index("수행평가 자료를 만들기 위해") and "\n3. " not in text
    text = answer(ask(run, "rubric", "--ask", "1,2", "--use", "평가계획, 양식 받음")[1])
    assert "양식 파일을 올려 주세요" not in text


def test_hwp_notice(run):  # noqa: F811
    assert "한글에서 hwpx로 저장해 다시 올려 주세요." in answer(ask(run, "worksheet", "--ask", "2", "--extra", "hwp")[1])


# ── 결과 답변에 붙이는 글 ──

def test_regular_exam_result_starts_with_security(run):  # noqa: F811
    sections = {"종류": "결과", "본문": "구성", "기본값": "- 총점 100점\n- 난이도: 보통(어려움 20% / 보통 60% / 쉬움 20%). 질문 없이 진행해 기본값으로 정함"}
    text = answer(run("assessment-items", {**sections, "용도": "정기시험"})[1])
    assert text.index("AI가 만드는 것은") < text.index("정기시험 문항은 학교 평가 보안") < text.index("기본값으로 정한 내용")
    assert "학교 평가 보안" not in answer(run("assessment-items", {**sections, "용도": "정기시험, 보안 안내함", "책임 안내": "이미 냄"})[1])
    assert "학교 평가 보안" not in answer(run("assessment-items", {**sections, "용도": "단원평가"})[1])


def test_rubric_last_line_is_added_once(run):  # noqa: F811
    line = "배점과 기본점수는 학교 학업성적관리규정과 교과협의회 결정에 맞는지 확인해 주세요."
    for body in ("표", f"표\n\n{line}"):
        text = answer(run("rubric", {"종류": "결과", "본문": body, "용도": "채점기준표", "확인 필요": "- 날짜"})[1])
        assert text.count(line) == 1 and text.index("표") < text.index(line) < text.index("**확인 필요**")


def test_plan_without_a_form_says_so(run):  # noqa: F811
    told = "학교 양식으로 옮겨야 합니다"
    assert told in answer(run("rubric", {"종류": "결과", "본문": "표", "용도": "평가계획"})[1])
    assert told not in answer(run("rubric", {"종류": "결과", "본문": "표", "용도": "평가계획, 양식 받음"})[1])


def slide(path):
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("ppt/slides/slide1.xml", '<p:sld xmlns:p="p" xmlns:a="a"><a:p><a:r><a:t>글</a:t></a:r></a:p></p:sld>')


PPTX, HTML = "이 파일에는 정답 장과 발표자 노트의 정답이 들어 있습니다.", "이 파일에는 교사 메모와 정답이 들어 있습니다."


@pytest.mark.parametrize("names,there,gone", [
    (["수업.pptx"], [PPTX], [HTML]), (["수업.html"], [HTML, "크롬이나 엣지로 여세요."], [PPTX]),
    (["수업.pptx", "수업_학생용.pptx"], [PPTX], [HTML]), (["수업_학생용.html"], [], [PPTX, HTML, "크롬이나"])])
def test_slide_files_carry_the_answer_notice_under_their_line(run, tmp_path, names, there, gone):  # noqa: F811
    made = [tmp_path / name for name in names]
    for path in made:
        slide(path) if path.suffix == ".pptx" else path.write_text("<p>글</p>", encoding="utf-8")
    body = "**만든 파일**\n" + "\n".join(f"- `{name}`: 발표 자료" for name in names) + "\n\n**그림 자리**\n- 3번 장"
    code, out = run("class-slides", {"종류": "결과", "본문": body}, "--files", *made)
    assert code == 0, out
    text = answer(out)
    assert all(text.count(part) == 1 for part in there) and not [part for part in gone if part in text]
    if there:
        assert f"`{names[0]}`: 발표 자료\n  {there[0]}" in text


# ── 학생부 ──

@pytest.mark.parametrize("skill", RECORDS)
def test_record_request_from_one_command(run, skill):  # noqa: F811
    source = load_source(skill)
    code, out = ask(run, skill, "--ask", "자료")
    assert code == 0, out
    assert answer(out).startswith(source.notice) and source.ask.text in answer(out) and "- 학년이 다른" not in answer(out)
    assert "- 전년도나 다른 반 문장을 참고했는지" in answer(ask(run, skill, "--ask", "자료, 여러 학생")[1])


def test_behavior_request_always_carries_its_own_list(run):  # noqa: F811
    """행특 SKILL.md 1절: 같은 메시지에 6절의 "요청할 자료"를 이어서 낸다. 지금까지 도구가 빠뜨렸다."""
    for text in (answer(ask(run, "behavior-record", "--ask", "자료,학교급")[1]), answer(run("behavior-record", {"종류": "질문"})[1])):
        assert "행특은 한 해 동안의 관찰 기록을 모아 씁니다." in text and "※ 건강, 가정 형편" in text
    assert "- 학교급과 학년 (중·고 300자" in answer(ask(run, "behavior-record", "--ask", "자료,학교급")[1])


def test_unknown_record_name_is_told(run):  # noqa: F811
    code, out = ask(run, "subject-record", "--ask", "1,2")
    assert code == 1 and "자료" in out and "여러 학생" in out


# ── 명령의 꼴 ──

@pytest.mark.parametrize("options", [("--ask", "2", "--files", "가.hwpx"), ("--year", "ask"), ("--use", "모름"), ("--extra", "hwp"), ("--later",)])
def test_question_options_go_only_with_ask(run, options):  # noqa: F811
    code, out = run("worksheet", None if "--ask" in options else {"종류": "질문", "질문": "2"}, *options)
    assert code == 1 and "--ask" in out


def test_places_also_tell_the_sections_to_write(run, tmp_path):  # noqa: F811
    """문항 5: 자리 번호와 학년도 칸을 처음부터 알려 두 번 되돌아가지 않게 한다."""
    made = hwpx(tmp_path / "시험지.hwpx", "총 ○면")
    code, out = run("assessment-items", None, "--places", made, today=DECEMBER)
    assert code == 0 and "자리 1" in out and "== 학년도 ==" in out and "== 용도 ==" in out
    code, out = run("worksheet", None, "--places", made)
    assert code == 0 and "== 학년도 ==" not in out and "== 용도 ==" not in out


# ── 문서 ──

@pytest.mark.parametrize("skill", SKILLS)
def test_approved_text_lives_in_the_reference_only(skill):
    """SKILL.md에 문구가 있으면 베껴 낸다. 질문하는 자리에는 돌릴 명령만 둔다."""
    source, text = load_source(skill), (ROOT / f"skills/{skill}/SKILL.md").read_text(encoding="utf-8")
    assert source.ask.first not in text and "references/ask-text.md" in text
    assert [item for item in source.ask.items if item in text] == []
    assert "교과서 몇 쪽부터 몇 쪽까지" not in text


@pytest.mark.parametrize("skill", SKILLS)
def test_command_in_the_skill_works_as_written(run, skill):  # noqa: F811
    text = (ROOT / f"skills/{skill}/SKILL.md").read_text(encoding="utf-8")
    commands = re.findall(r"(?m)^python scripts/make_answer\.py (--skill \S+ (?:--said \S.*? )?--ask .+?)(?:\s{2,}#.*)?$", text)
    assert commands, "질문 명령이 없음"
    for command in commands:
        args = shlex.split(command)
        assert args[1] == skill and ("--said" in args) == (skill not in RECORDS)
        code, out = ask(run, skill, *args[2:], today=DECEMBER)
        assert code == 0, f"{command}\n{out}"


@pytest.mark.parametrize("skill", RECORDS)
def test_records_name_the_tool_where_the_refusal_is_decided(skill):
    text = (ROOT / f"skills/{skill}/SKILL.md").read_text(encoding="utf-8")
    part = text[text.index("## 1. 자료 요청"):text.index("## 2.") if "## 2." in text else None]
    assert "== 종류 ==\n문장 못 씀" in part and f"--skill {skill} 답변.txt --memo 메모.txt" in part
    assert "--stop" in part


def test_order_document_tells_reading_from_running():
    text = (ROOT / "shared/answer-order.md").read_text(encoding="utf-8")
    assert re.search(r"파일 읽기가 막힌 것은 Python 실행이 막힌 것이 아니다", text) and "--places" in text and "--ask" in text


def test_no_sentence_answer_with_memo(run):  # noqa: F811
    """세특 10: 옮기지 않겠다고 답하는 때도 도구로 낸다."""
    body = "학생의 글을 학생부 문장으로 옮기지 않습니다.\n\n- 수업 중 과제였는지 알려 주세요."
    code, out = run("subject-record", {"종류": "문장 못 씀", "받은 자료": "학생 결과물", "본문": body}, memo="독후감: 나는 이 책을 읽고 많은 것을 알았다.")
    assert code == 0, out
    assert load_source("subject-record").student_work in answer(out) and answer(out).startswith("> AI가")


@pytest.mark.parametrize("skill,asks", [
    ("rubric", [("1: 과제, 성취기준", "2")]),
    ("assessment-items", [("1,2,3", "정기시험")]),
    ("class-slides", [("1: 차시", "2,3,4")])])
def test_examples_do_not_hold_the_answer_to_an_eval_case(skill, asks):
    """평가 사례(수행평가 2, PPT 1, 문항 3)의 바른 명령이 예시에 그대로 있으면, 베껴도 통과해 근거가 되지 않는다 (2026-12-18)."""
    for name in ("SKILL.md", "references/ask-text.md"):
        text = (ROOT / f"skills/{skill}/{name}").read_text(encoding="utf-8")
        for line in (line for line in text.splitlines() if "--ask" in line):
            found = re.findall(r'"([^"(]+?)(?: \([^"]*)?"', line.partition("--ask")[2].partition("--use")[0])
            use = re.search(r"--use (정기시험)", line)
            assert tuple(found) not in asks and (*found, use and use[1]) not in asks, line

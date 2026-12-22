"""make_answer.py: 답변 조립과 검사. 예시는 가명과 지어낸 내용만 쓴다."""

import datetime
import re
import sys
import zipfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import make_answer
from answer_files import find_places
from answer_rules import check_answer, is_shortened
from answer_parts import PART_HINT
from answer_sources import SKILLS, load_source

MAY, DECEMBER = "2026-05-12", "2026-12-16"
SENTENCE = "일차함수 그래프 발표에서 기울기와 절편의 뜻을 표로 정리하여 설명함. 모둠 활동에서 자료의 단위를 하나씩 확인함."
MEMO = "학생A: 일차함수 그래프 발표에서 기울기와 절편의 뜻을 표로 정리해 설명함. 모둠 활동에서 자료의 단위를 하나씩 확인함."
TABLE = """| 문장 | 근거 자료 | 확인 방식 |
|---|---|---|
| 1 | 교사 메모(기울기와 절편의 뜻을 표로 정리해 설명함) | 교사 관찰 |
| 2 | 교사 메모(자료의 단위를 하나씩 확인함) | 교사 관찰 |"""


def hwpx(path: Path, *paragraphs: str) -> Path:
    body = "".join(f"<hp:p><hp:run><hp:t>{text}</hp:t></hp:run></hp:p>" for text in paragraphs)
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("Contents/section0.xml", f'<hs:sec xmlns:hs="s" xmlns:hp="p">{body}</hs:sec>')
    return path


def with_use(skill: str, sections: dict) -> dict:
    """문항과 수행평가에 꼭 있어야 하는 용도 칸. 빠진 때의 알림은 test_make_answer_notes.py가 본다."""
    use = {"assessment-items": "단원평가", "rubric": "채점기준표"}.get(skill)
    use = "정기시험" if skill == "assessment-items" and sections.get("종류") == "질문" else use          # 단원평가·형성평가는 1번 없이 묻지 않는다 (바149 B, r57)
    return {**sections, "용도": use} if use and "용도" not in sections and sections.get("종류") in ("질문", "결과") else sections

# 문서 스킬의 첫 질문에 꼭 있어야 하는 요청 문장. 다른 것을 보는 시험에서 걸리지 않게 여러 말을 두루 담았다 (견주기는 test_make_answer_said.py가 본다)
ANY_REQUEST = "올해 쓸 자료야. 파일도 올렸어. 개념 정리나 활동이나 형성평가나 복습이나 단원평가나 중간고사 가운데서 골라 줘. 나머지는 알아서"
# 여러 항목 번호는 "나머지는 알아서"로 지나지 못한다 (r50 바129): 두루 맞는 요청에 항목마다 표지가 든 말을 더하고, 그 말을 항목마다 옮긴 --said-note를 준다
TOLD_ALL = {"assessment-items": ("총 20문항, 선택형 15문항, 서답형 3문항, 서술형 2문항, 문항마다 5점", ["총 문항 수: 총 20문항", "선택형 문항 수: 선택형 15문항", "서답형 문항 수: 서답형 3문항",
                                                                         "서술형 문항 수: 서술형 2문항", "배점 또는 총점: 문항마다 5점"]),
            "rubric": ("총점 30점, 3개 영역, 영역별 10점씩, 미제출은 6점", ["총점: 총점 30점", "평가 영역 수: 3개 영역", "영역별 점수: 영역별 10점씩", "참여하지 않은 학생의 점수: 미제출은 6점"]),
            "unit-design": ("단원 12차시, 한 학기 68차시", ["단원 차시 수: 단원 12차시", "한 학기 차시 기준: 한 학기 68차시"]),
            "course-plan": ("정기시험 없음, 배정 교육 없음, 수행평가 없음", ["정기시험 날짜와 범위: 정기시험 없음", "학교에서 이 과목에 배정해 안내한 교육: 배정 교육 없음", "수행평가 과제 이름과 시기: 수행평가 없음"])}


def handed_notes(skill: str) -> list[str]:
    """두루 맞는 요청에서 여러 항목 번호의 항목마다 옮긴 --said-note."""
    return TOLD_ALL.get(skill, ("", []))[1]


def any_request(skill: str) -> str:
    """진도계획은 "정기시험 없음"과 어긋나는 "중간고사"를 뺀 요청 (r50: 요청 어디에 시험 이야기가 있으면 필요 없다는 말을 받지 않는다)."""
    base = ANY_REQUEST.replace("단원평가나 중간고사", "단원평가") if skill == "course-plan" else ANY_REQUEST
    return f"{base}. {TOLD_ALL[skill][0]}" if skill in TOLD_ALL else base


def with_said(skill: str, sections: dict | None, options: tuple) -> tuple[dict | None, tuple]:
    """첫 질문인데 요청 문장이 없으면 두루 맞는 문장을 더한 (칸, 옵션)."""
    if skill not in SKILLS[:7] or "--said" in options or "--check" in options or "--places" in options:
        return sections, options
    if sections is not None:
        if (sections.get("종류") == "질문" or sections.get("질문")) and "요청" not in sections:
            return {**sections, "요청": any_request(skill), **({"요청 풀이": "\n".join(handed_notes(skill))} if handed_notes(skill) and "요청 풀이" not in sections else {})}, options
        return sections, options
    if "--ask" not in options and "--standards" not in options:
        return sections, options
    notes = [] if "--said-note" in options or not handed_notes(skill) else ["--said-note", *handed_notes(skill)]
    return sections, (*options, "--said", any_request(skill), *notes)


@pytest.fixture
def run(tmp_path, capsys):
    """칸을 글 파일로 써서 돌리고 (종료 코드, 출력)을 돌려준다."""
    def call(skill, sections=None, *options, today=MAY, memo=None):
        sections, options = with_said(skill, sections, options)
        args = ["--skill", skill, "--today", today]
        if sections is not None:
            draft = tmp_path / "답변.txt"
            draft.write_text("\n".join(f"== {name} ==\n{text}" for name, text in with_use(skill, sections).items()), encoding="utf-8")
            args.append(str(draft))
        if memo is not None:
            (tmp_path / "메모.txt").write_text(memo, encoding="utf-8")
            args += ["--memo", str(tmp_path / "메모.txt")]
        code = make_answer.main([*args, *map(str, options)])
        return code, capsys.readouterr().out
    return call


def answer(output: str) -> str:
    return output.split(make_answer.BEGIN + "\n", 1)[1].split("\n" + make_answer.END, 1)[0]


def record(**changes) -> dict:
    sections = {"종류": "결과", "받은 자료": "교사 메모", "문장": f"[학생A, 수학 세특]\n{SENTENCE}", "근거 표": TABLE,
                "확인 필요": "- 발표한 날짜를 알려 주시면 넣겠습니다."}
    return {**sections, **changes}


# ── 파일을 만드는 스킬 ──

def test_result_puts_notice_defaults_body_checks_in_order(run, tmp_path):
    made = hwpx(tmp_path / "채점기준표.hwpx", "기본점수: [확인 필요]")
    code, out = run("rubric", {"종류": "결과", "기본값": "- 총점 100점 (학기 반영비율과 평가 시기는 받은 양식 그대로)", "본문": "**만든 파일**\n- `채점기준표.hwpx`",
                               "확인 필요": "- 기본점수: 학교 규정의 값으로 바꿔 주세요 (자리 1)"}, "--files", made)
    assert code == 0, out
    text = answer(out)
    assert text.startswith("> AI가 만드는 것은 초안입니다.")
    places = [text.index(part) for part in ("**기본값으로 정한 내용**", "**만든 파일**", "**확인 필요**", "- [확인 필요] 기본점수")]
    assert places == sorted(places)
    assert "(자리" not in text and text.endswith("바꿔 주세요")


def test_place_missing_from_checks_is_blocked_without_answer(run, tmp_path):
    made = hwpx(tmp_path / "시험지.hwpx", "총 ○면", "감독 교사 [확인 필요]")
    code, out = run("rubric", {"종류": "결과", "본문": "- `시험지.hwpx`", "확인 필요": "- 감독 교사 (자리 2)"}, "--files", made)
    assert code == 1 and make_answer.BEGIN not in out
    assert "총 ○면" in out and "(자리 1)" in out


def test_unknown_place_number_is_blocked(run, tmp_path):
    made = hwpx(tmp_path / "시험지.hwpx", "총 ○면")
    code, out = run("rubric", {"종류": "결과", "본문": "- `시험지.hwpx`", "확인 필요": "- 면수 (자리 1-3)"}, "--files", made)
    assert code == 1 and "없는 자리 번호: 3" in out


def test_place_can_be_excused_only_with_reason(run, tmp_path):
    made = hwpx(tmp_path / "학습지.hwpx", "카드를 뒤집어 ○점을 적는 놀이")
    body = {"종류": "결과", "본문": "- `학습지.hwpx`"}
    assert run("worksheet", {**body, "자리 아님": "1: 아님"}, "--files", made)[0] == 1
    assert run("worksheet", {**body, "자리 아님": "1: 학생이 놀이 점수를 적는 빈칸입니다"}, "--files", made)[0] == 0


def test_files_and_body_must_match(run, tmp_path):
    made = hwpx(tmp_path / "학습지.hwpx", "본문")
    code, out = run("worksheet", {"종류": "결과", "본문": "- `학습지_학생용.hwpx`"}, "--files", made)
    assert code == 1 and "본문에 적은 학습지_학생용.hwpx" in out and "만든 파일 학습지.hwpx" in out


@pytest.mark.parametrize("first", ["점검을 마쳤습니다.", "학습지를 만들었습니다. 아래를 봐 주세요."])
def test_body_starting_with_process_note_is_blocked(run, first):
    code, out = run("worksheet", {"종류": "결과", "본문": first + "\n내용"})
    assert code == 1 and "작업 설명" in out


def test_renamed_heading_in_body_is_blocked(run):
    code, out = run("worksheet", {"종류": "결과", "본문": "**확인할 것**\n- 교과서 쪽수"})
    assert code == 1 and "확인할 것" in out


def test_result_question_only_where_draft_comes_first(run):
    assert run("worksheet", {"종류": "결과", "본문": "내용", "질문": "2"})[0] == 1
    code, out = run("assessment-items", {"종류": "결과", "본문": "내용", "질문": "더: 문항 수를 바꿀까요?\n더: 배점을 바꿀까요?"})
    assert code == 0 and "**바꿀 값이 있으면 알려 주세요**\n1. 문항 수를" in answer(out)


# ── 질문 ──

@pytest.mark.parametrize("skill", [name for name in SKILLS if not load_source(name).is_record])
def test_question_answer_uses_approved_text(run, skill):
    source = load_source(skill)
    code, out = run(skill, {"종류": "질문", "질문": "\n".join(str(number) for number in range(1, len(source.ask.items) + 1))})
    assert code == 0, out
    text = answer(out)
    assert text.startswith(source.notice or source.ask.first)
    assert f"2. {source.ask.items[1]}" in text


def test_remaining_questions_are_renumbered(run):
    code, out = run("worksheet", {"종류": "질문", "질문": "2\n3"})
    assert code == 0 and "\n1. 유형과 분량" in answer(out) and "\n2. 학생 수준" in answer(out)


def test_question_may_only_drop_words(run):
    assert run("rubric", {"종류": "질문", "질문": "1: 과제, 성취기준"})[0] == 0
    code, out = run("rubric", {"종류": "질문", "질문": "1: 과제와 평가하고 싶은 역량"})
    assert code == 1 and "원본의 낱말만" in out


def test_year_must_be_settled_in_winter(run):
    code, out = run("assessment-items", {"종류": "질문", "질문": "2"}, today=DECEMBER)
    assert code == 1 and "학년도" in out
    code, out = run("assessment-items", {"종류": "질문", "질문": "2", "학년도": "묻기"}, today=DECEMBER)
    assert code == 0 and "\n1. 이번 학년도(2026학년도) 자료인가요, 다음 학년도(2027학년도) 자료인가요?" in answer(out)
    assert run("assessment-items", {"종류": "질문", "질문": "2", "학년도": "교사가 말함: 2026학년도 2학기"}, today=DECEMBER)[0] == 0


def test_standards_come_from_data_not_from_draft(run):
    body = "적용: 2022 개정, 중2, 2026학년도 기준\n[9수02-01]\n[9수02-02]"
    code, out = run("lesson-plan", {"종류": "질문", "질문": "2", "성취기준 후보": body})
    assert code == 0, out
    assert f"- [9수02-01] {load_source('lesson-plan').standard_sentence('[9수02-01]')}" in out and "출처: 2022 개정 교육과정" in out
    code, out = run("lesson-plan", {"종류": "질문", "질문": "2", "성취기준 후보": "적용: 중2\n[9수99-99]"})
    assert code == 1 and "자료에 없는 코드" in out


def test_unit_credit_guess_must_be_right(run):
    line = "2: 단원 차시 수와 이 교과의 한 학기 차시 기준 (예: 물리학은 {}학점이라 한 학기 {}차시입니다)"
    assert run("unit-design", {"종류": "질문", "질문": line.format(4, 64)})[0] == 0
    assert run("unit-design", {"종류": "질문", "질문": line.format(4, 68)})[0] == 1


# ── 입력 꼴 ──

def test_unknown_or_repeated_section_is_blocked(run, tmp_path, capsys):
    assert "쓰지 않는 칸" in run("worksheet", {"종류": "안내", "본문": "내용", "메모": "x"})[1]
    (tmp_path / "겹침.txt").write_text("== 종류 ==\n안내\n== 종류 ==\n안내", encoding="utf-8")
    assert make_answer.main(["--skill", "worksheet", str(tmp_path / "겹침.txt")]) == 1
    assert "두 번" in capsys.readouterr().out


def test_guide_cannot_hide_a_question_or_result(run):
    first = load_source("worksheet").ask.first
    assert run("worksheet", {"종류": "안내", "본문": f"{first}\n1. 학년"})[0] == 1
    assert run("worksheet", {"종류": "안내", "본문": "- `학습지.hwpx`"})[0] == 1


def test_missing_file_is_read_error(run):
    assert run("worksheet", {"종류": "결과", "본문": "- `없음.hwpx`"}, "--files", "없음.hwpx")[0] == 2


# ── 개인정보 ──

def test_stop_answer_tells_kind_and_place_only(run):
    code, out = run("subject-record", None, "--stop", "학생 이름, 연락처", "--where", "파일 이름")
    assert code == 0
    text = answer(out)
    assert text.startswith("> 학생 개인정보가 들어 있어 작업을 멈췄습니다.")
    assert "학생 이름, 연락처 (자리: 파일 이름)" in text and "- **파일 이름:**" in text and "- **연락처:**" in text
    assert "- **엑셀:**" not in text and "AI가 만드는 것은" not in text
    assert check_answer(text, load_source("subject-record")) == []


def test_stop_with_crisis_content_adds_the_official_procedure(run):
    assert "학교의 공식 절차에 따라" in answer(run("activity-record", None, "--stop", "학생 이름, 위기 내용", "--where", "대화 글")[1])
    assert "공식 절차" not in answer(run("activity-record", None, "--stop", "학생 이름", "--where", "대화 글")[1])


def test_stop_refuses_values_without_repeating_them(run):
    code, out = run("subject-record", None, "--stop", "가나다라", "--where", "파일 이름")
    assert code == 1 and "가나다라" not in out


def test_private_value_in_memo_is_not_repeated(run):
    code, out = run("subject-record", record(), memo=MEMO + " 010-0000-0000")
    assert code == 1 and "전화번호" in out and "0000" not in out


# ── 학생부 ──

def test_record_answer_is_complete(run):
    source = load_source("subject-record")
    code, out = run("subject-record", record(), memo=MEMO)
    assert code == 0, out
    text = answer(out)
    assert text.startswith(source.notice) and text.endswith(source.end_notice)
    assert SENTENCE in text and "한도 500자 / 1500바이트" in text and "**확인 필요**\n1. 발표한" in text and "그 외 통과" in text
    assert check_answer(text, source, datetime.date(2026, 12, 16)) == []


def test_evidence_must_be_in_memo_word_for_word(run):
    code, out = run("subject-record", record(**{"근거 표": TABLE.replace("자료의 단위를 하나씩 확인함", "자료를 꼼꼼히 살핌")}), memo=MEMO)
    assert code == 1 and "자료를 꼼꼼히 살핌" in out


def test_every_sentence_needs_an_evidence_row(run):
    code, out = run("subject-record", record(**{"근거 표": TABLE.rsplit("\n", 1)[0]}), memo=MEMO)
    assert code == 1 and "2번째 문장" in out


def test_student_work_notice_is_added_and_required(run):
    work = {"근거 표": TABLE.replace("교사 메모(자료", "활동지(자료")}
    assert run("subject-record", record(**work), memo=MEMO)[0] == 1
    code, out = run("subject-record", record(**work, **{"받은 자료": "교사 메모, 학생 결과물"}), memo=MEMO)
    assert code == 0 and load_source("subject-record").student_work in answer(out)


def test_pseudonym_must_be_replaced(run):
    memo = MEMO.replace("학생A", "민준(가명)")
    assert "바꾼 이름" in run("subject-record", record(), memo=memo)[1]
    code, out = run("subject-record", record(**{"바꾼 이름": "민준 = 학생A"}), memo=memo)
    assert code == 0 and "받은 가명은 학생A로 적었습니다" in answer(out) and "민준" not in out
    code, out = run("subject-record", record(**{"바꾼 이름": "민준 = 학생A", "더 알릴 것": "민준이 맡은 역할을 알려 주세요."}), memo=memo)
    assert code == 1 and "남아 있음" in out


def test_behavior_award_is_named_generically(run):
    memo = "학급 회의에서 친구들의 의견을 차례로 정리해 공유함. 교내 대회 수상."
    table = "| 문장 | 근거 자료 | 확인 방식 |\n|---|---|---|\n| 1 | 교사 메모(의견을 차례로 정리해 공유함) | 교사 관찰 |"
    sections = record(**{"문장": "[학생A, 행특]\n학급 회의에서 친구들의 의견을 차례로 정리하여 공유함.", "근거 표": table,
                         "뺀 내용": "- 교내 대회 수상: 학생부에 쓸 수 없습니다"})
    # 바152 (r57): 뺀 내용의 종류 이름과 까닭은 도구가 정한 말로 바꿔 적는다. 예전에는 "교내 대회 수상"을 막고 고쳐 쓰게 했다
    fixed = "수상 실적: 행특에 쓸 수 없는 내용입니다. 교내 수상은 '수상경력' 항목에만 입력합니다."
    for left_out in ("- 교내 대회 수상: 학생부에 쓸 수 없습니다", "- 수상 실적: 학생부에 쓸 수 없습니다"):
        code, out = run("behavior-record", {**sections, "뺀 내용": left_out}, memo=memo)
        assert code == 0 and fixed in answer(out) and "학생부에 쓸 수 없습니다" not in answer(out), out
    sections["더 알릴 것"] = "교내 토론대회 은상은 수상경력에 입력하세요."          # 문장 밖 다른 칸의 대회·상 이름은 그대로 막는다
    assert run("behavior-record", sections, memo=memo)[0] == 1


def test_over_limit_and_missing_memo_are_blocked(run):
    assert "바이트를 줄여야" in run("subject-record", record(), "--limit", "20", memo=MEMO)[1]
    assert "--memo" in run("subject-record", record())[1]


# ── 저장된 답변 검사 ──

def test_check_finds_process_note_above_notice():
    source = load_source("behavior-record")
    problems = check_answer("점검을 통과한 초안입니다.\n\n" + source.notice, source)
    assert any("책임 안내가 맨 위가 아님" in problem for problem in problems)


def test_check_allows_mark_explained_in_question():
    source = load_source("rubric")
    assert check_answer(f"{source.notice}\n\n{source.ask.text}\n\n모르는 값은 `[확인 필요]`로 둡니다.", source) == []


def test_shortened_keeps_word_order():
    assert is_shortened("과제, 성취기준", "학년, 교과, 과제, 성취기준")
    assert not is_shortened("성취기준, 과제", "학년, 교과, 과제, 성취기준")


# ── 파일의 자리 ──

def test_places_count_values_not_quiz_marks(tmp_path):
    made = hwpx(tmp_path / "시험지.hwpx", "맞으면 ○, 틀리면 × 하시오.", "○ 보기", "○ 점을 찍고 잇는다", "○○ 마을의 인구", "○월 ○일 ○교시",
                "○○중학교", "저작권은 ○○중학교에 있습니다")
    assert [place.text for place in find_places([made])] == ["○월 ○일 ○교시", "학교 이름 ○○중학교"]


def test_same_place_in_two_files_is_one(tmp_path):
    files = [hwpx(tmp_path / name, "기본점수 [확인 필요]") for name in ("가.hwpx", "나.hwpx")]
    places = find_places(files)
    assert len(places) == 1 and places[0].files == ("가.hwpx", "나.hwpx")


def test_named_mark_is_one_place_in_every_row(tmp_path):
    cell = "<hp:tc><hp:p><hp:t>{}</hp:t></hp:p></hp:tc>"
    rows = "".join(f"<hp:tr>{cell.format(week)}{cell.format('[확인 필요] 삼각비의 활용')}</hp:tr>" for week in ("1주", "2주"))
    path = tmp_path / "진도표.hwpx"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("Contents/section0.xml", f'<s xmlns:hp="p"><hp:p><hp:tbl>{rows}</hp:tbl></hp:p></s>')
    assert [place.text for place in find_places([path])] == ["[확인 필요] 삼각비의 활용"]

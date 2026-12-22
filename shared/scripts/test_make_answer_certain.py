"""make_answer.py: 코드 검토 2차(2026-12-17). 확실한 것만 막고, 알림대로 고친 완성본의 내용도 옳아야 한다.

이름, 번호, 내용은 모두 지어낸 것이다."""

import pytest

import make_answer
from test_make_answer import MEMO, TABLE, answer, hwpx, record, run  # noqa: F401  (run은 pytest 도구)

HEAD = "| 문장 | 근거 자료 | 확인 방식 |\n|---|---|---|\n"
WORK = "설문 응답을 표로 정리함"
TASK = "학급 물품함을 매주 정리함"


def two(run, memo, skill="activity-record"):  # noqa: F811
    """두 학생이 같은 구절을 근거로 쓴 답변."""
    rows = HEAD + "\n".join(f"| 학생{name} 1 | 교사 메모({WORK}) | 교사 관찰 |" for name in "AB")
    return run(skill, record(문장=f"[학생A, 자율활동]\n{WORK}.\n[학생B, 자율활동]\n설문 응답을 표로 나타냄.", **{"근거 표": rows}), memo=memo)


def one(run, memo, part, text=WORK + ".", source="교사 메모", skill="subject-record", **sections):  # noqa: F811
    table = HEAD + f"| 1 | {source}({part}) | 교사 관찰 |"
    return run(skill, record(문장=f"[학생A]\n{text}", **{"근거 표": table}, **{key.replace("_", " "): value for key, value in sections.items()}), memo=memo)


# ── 높음 1: 공통 메모 ──

@pytest.mark.parametrize("memo", [
    f"학생A~C: {WORK}", f"학생A, B: {WORK}", f"학생A와 B: {WORK}", f"학생A/B: {WORK}", f"학생A, 학생B: {WORK}", f"공통: {WORK}", f"학생A, 학생B:\n  - {WORK}",
    f"[학생A, 학생B]\n{WORK}", f"학생A: 발표함\n학생B: 질문함\n모두 {WORK}", f"학생A 발표함\n학생B 질문함\n두 학생 모두 {WORK}",
    f"[학생B]\n질문함\n\n{WORK}", f"학생B: 모두 함께 {WORK}", f"학생B: 학생A와 {WORK}", f"학생A: {WORK}\n학생B: {WORK}", f"민준, 서연: {WORK}", WORK])
def test_shared_memo_is_not_another_students(run, memo):  # noqa: F811
    code, out = two(run, memo)
    assert code == 0, out
    assert WORK in answer(out)


def test_phrase_only_in_one_other_students_line_is_blocked_and_named(run):  # noqa: F811
    code, out = one(run, f"학생A: 발표 순서를 정함.\n학생B: {WORK}.", f"발표 순서를 정함, {WORK}", "발표 순서를 정함.")
    assert code == 1 and f"다른 학생의 메모에 있는 구절: {WORK}." in out, out
    assert "발표 순서를 정함" not in out, "맞는 구절까지 빼게 하지 않는다"


# ── 높음 2: 문장 못 씀의 까닭, 점검의 인용 ──

REASONS = ['**학생A**\n메모가 "성실함"뿐이라 쓸 수 있는 장면이 없음', "**학생A**: 평가어만 있고 구체 장면이 없음\n**학생B**: 활동 기록이 없음",
           "- **학생A, 국어 세특**: 메모가 평가어뿐임", "[학생A] 관찰한 장면이 부족함", "**학생A**\n쓸 수 있는 장면이 없습니다."]


@pytest.mark.parametrize("body", REASONS)
def test_reason_for_no_sentence_is_not_a_new_sentence(run, body):  # noqa: F811
    code, out = run("subject-record", {"종류": "문장 못 씀", "받은 자료": "교사 메모", "본문": body}, memo="학생A: 성실함")
    assert code == 0, out
    assert body in answer(out)


def test_new_sentence_in_no_sentence_is_blocked_without_changing_the_kind(run):  # noqa: F811
    code, out = run("subject-record", {"종류": "문장 못 씀", "받은 자료": "교사 메모", "본문": f"[학생A]\n자료를 모아 {WORK}."}, memo=f"학생A: {WORK}")
    assert code == 1 and '"결과"' not in out, out


@pytest.mark.parametrize("text", ["메모가 성실함뿐이라 쓸 수 있는 장면이 없음.", "메모에 활동이 없음.", "쓸 장면이 부족하여 자료가 필요함."])
def test_talk_about_the_memo_is_not_a_record_sentence(run, text):  # noqa: F811
    memo = f"학생A: 수업에 성실함. {text}"
    code, out = one(run, memo, "수업에 성실함", text)
    assert code == 1 and '"문장 못 씀"' in out, out


@pytest.mark.parametrize("text", ["실험 결과를 메모지에 적고 표로 정리함.", "설문에 쓸 내용을 골라 표로 정리함.", "자료에 없는 조건을 찾아 표로 정리함."])
def test_ordinary_sentence_with_the_same_words_passes(run, text):  # noqa: F811
    code, out = one(run, "학생A: " + text, text.rstrip("."), text)
    assert code == 0, out


@pytest.mark.parametrize("body", ["**학생A, 국어 세특**\n고칠 곳 없음", "**학생A**\n원문: 성실하고 배려심이 많음\n문제: 평가어만 있음", '**학생A**\n"성실하고 배려심이 많음"',
                                  "**학생A, 국어 세특**\n수정안: 토론에서 근거를 표로 정리함"])
def test_review_of_the_teachers_sentence_is_a_guide(run, body):  # noqa: F811
    code, out = run("subject-record", {"종류": "안내", "본문": body})
    assert code == 0, out


# ── 중간 3: 바코드 ──

@pytest.mark.parametrize("text", ["바코드 8801234567893의 검사 숫자", "세포 수 201231 5000000", "세계 인구 8010111234567"])
def test_long_numbers_pass_in_documents_only(run, text):  # noqa: F811
    assert run("worksheet", {"종류": "안내", "본문": text})[0] == 0
    assert run("subject-record", record(**{"더 알릴 것": text}), memo=MEMO)[0] == 1, "학생부는 넓게 막는다"


@pytest.mark.parametrize("text", ["080101-3123456", "주민등록번호 0801013123456", "주민번호: 080101 3123456"])
def test_resident_number_is_still_blocked_in_documents(run, text):  # noqa: F811
    assert run("worksheet", {"종류": "안내", "본문": text})[0] == 1


# ── 중간 4: 가린 자리 ──

def places(capsys, *paths):
    assert make_answer.main(["--places", *map(str, paths)]) == 0
    return [line for line in capsys.readouterr().out.splitlines() if line.startswith("자리")]


def test_hidden_places_are_not_merged(tmp_path, capsys):
    found = places(capsys, hwpx(tmp_path / "가.hwpx", "담임 010-1234-5678 제출일 ○월 ○일"), hwpx(tmp_path / "나.hwpx", "담임 010-1234-5678 기본점수 ○점"))
    assert len(found) == 2 and "제출일 ○월 ○일" in found[0] and "기본점수 ○점" in found[1] and "5678" not in "".join(found)


def test_public_number_near_a_blank_does_not_hide_it(tmp_path, capsys):
    found = places(capsys, hwpx(tmp_path / "안내문.hwpx", "문의 02-123-4567", "제출일 ○월 ○일", "바코드 8801234567893 문제", "담당 [확인 필요]"))
    assert len(found) == 2 and "제출일 ○월 ○일" in found[0] and "담당 [확인 필요]" in found[1] and "가" not in found[0].partition("제출일")[0].replace("자리", "")


# ── 중간 5: 행사 이름과 상 이름 ──

def behavior(run, name, text):  # noqa: F811
    return one(run, f"학생A: {TASK}", TASK, TASK + ".", skill="behavior-record", **{name: text})


@pytest.mark.parametrize("text", ["- 체육대회에서 맡은 역할", "- 교내 체육대회에서 맡은 역할", "- 합창대회 연습 때 맡은 일", "- 운동장의 동상 앞에서 맡은 일", "- 축구대회 응원에서 맡은 일"])
def test_school_event_is_not_an_award(run, text):  # noqa: F811
    code, out = behavior(run, "확인_필요", text)
    assert code == 0, out
    assert text[2:] in answer(out)


@pytest.mark.parametrize("text", ["- 체육대회 1위", "- 합창대회 은상", "- 교내 글짓기 대회 동상", "- 수학경시대회에서 맡은 일", "- 장려상을 받은 일", "- 체육대회 우승"])
def test_award_is_still_blocked(run, text):  # noqa: F811
    """확인 필요 칸의 대회·상은 막는다. 뺀 내용 칸은 바152 (r57)부터 도구가 "수상 실적"·"대회 참가" 줄로 바꿔 적어, 상 이름과 등수가 남지 않는다."""
    assert behavior(run, "확인_필요", text)[0] == 1
    code, out = behavior(run, "뺀_내용", text)
    assert code == 0 and text[2:] not in answer(out), out


def test_event_name_in_the_sentence_is_still_blocked(run):  # noqa: F811
    """문장 칸의 '대회' 금지는 채점 기준이다."""
    text = "체육대회에서 줄다리기 순서를 정함."
    assert one(run, "학생A: " + text, text.rstrip("."), text, skill="behavior-record")[0] == 1


# ── 중간 6: 받은 파일 ──

@pytest.mark.parametrize("told", ["- `우리 학교 양식.hwpx`: 학교 학습지 양식", "우리 학교 양식.hwpx, 교과서.pdf", "* `우리 학교 양식.hwpx`", "- 우리 학교 양식.hwpx: 2쪽, 표 양식\n- 사진.jpg"])
def test_received_files_may_have_notes_and_commas(run, tmp_path, told):  # noqa: F811
    made = hwpx(tmp_path / "학습지.hwpx", "광합성의 뜻을 쓰시오.")
    body = "- `학습지.hwpx`: 학습지\n\n올려 주신 `우리 학교 양식.hwpx`에 채웠습니다."
    code, out = run("worksheet", {"종류": "결과", "본문": body, "받은 파일": told}, "--files", made)
    assert code == 0, out


def test_example_file_name_is_not_a_made_file(run):  # noqa: F811
    assert run("worksheet", {"종류": "안내", "본문": "파일 이름은 `1학년_학습지.hwpx`처럼 바꾸셔도 됩니다."})[0] == 0


# ── 낮음과 훑어서 찾은 것 ──

@pytest.mark.parametrize("memo, part, source", [
    ("학생A: 토론 사회. 경청함. 질문 3회.", "경청함", "교사 메모"), (f"학생A: {WORK}. 채점 기록: 상", f"{WORK}), 채점 기록(상", "교사 메모"),
    (f"학생A: 3/5 {WORK}", f"{WORK}) (3/5", "교사 메모"), (f"학생A: 1) {WORK} 2) 발표함", f"1) {WORK}", "교사 메모")])
def test_short_or_numbered_memo_phrase_is_evidence(run, memo, part, source):  # noqa: F811
    code, out = one(run, memo, part, "토론 사회를 맡음." if "토론" in memo else WORK + ".", source)
    assert code == 0, out


@pytest.mark.parametrize("part", ["함", "…", "정리", "표로"])
def test_fragment_is_still_not_evidence(run, part):  # noqa: F811
    assert one(run, f"학생A: {WORK}", part)[0] == 1


def test_teachers_record_about_student_work_is_not_student_work(run):  # noqa: F811
    code, out = one(run, f"학생A: {WORK}", WORK, source="활동지 확인 메모")
    assert code == 0 and "길게 옮기지 않습니다" not in out, out
    assert one(run, f"학생A: {WORK}", WORK, source="활동지")[0] == 1


def test_backticks_in_the_judgement_and_rules_between_students(run):  # noqa: F811
    text = "병원 놀이의 대본을 작성함."
    code, out = one(run, "학생A: " + text, text.rstrip("."), text + "\n---", 판단="- `병원`: 역할놀이의 배경이라 그대로 둡니다")
    assert code == 0, out


def test_own_closing_notice_is_told_plainly(run):  # noqa: F811
    from answer_sources import load_source
    notice = load_source("subject-record").end_notice
    code, out = run("subject-record", {"종류": "안내", "본문": "고칠 곳 없음\n\n" + notice})
    assert code == 1 and "초안 안내" in out and "새로 쓴" not in out


def test_page_drawn_by_script_is_told_not_an_error(run, tmp_path):  # noqa: F811
    for name, body in (("앱.html", "<div id=a></div><script>draw('학습지')</script>"), ("앱2.html", "<p>학습지</p><script>draw('날짜 [확인 필요]')</script>")):
        (tmp_path / name).write_text(body, encoding="utf-8")
        code, out = run("worksheet", {"종류": "결과", "본문": f"- `{name}`"}, "--files", tmp_path / name)
        assert code == 0 and "스크립트" in out.partition(make_answer.BEGIN)[0], out


def test_example_first_cell_covers_both_students(run):  # noqa: F811
    rows = HEAD + f"| 하나 1 | 교사 메모({WORK}) | 교사 관찰 |\n| 학생B 1 | 교사 메모({WORK}) | 교사 관찰 |"
    code, out = run("activity-record", record(문장=f"[학생A]\n{WORK}.\n[학생B]\n{WORK}.", **{"근거 표": rows}), memo=WORK)
    assert code == 1 and "학생A 1" in out and "학생B 1" in out


# ── 미리 시험(r39)에서 떨어진 문항 3 ──

@pytest.mark.parametrize("use", ["모름", "단원평가", "정기시험"])
def test_school_level_examples_always_follow_the_composition_question(run, use):  # noqa: F811
    """SKILL.md 1절: 질문 아래에 학교급 기본값을 예시로 덧붙인다. 이름을 적어야만 붙어서 빠진 일이 있다."""
    code, out = run("assessment-items", {"종류": "질문", "질문": "1\n2\n3", "용도": use})
    assert code == 0, out
    text = answer(out)
    assert text.count("| 학교급 | 선택형 |") == 1 and text.index("문항 구성:") < text.index("2번은 아래 예시를") < text.index("| 학교급 |")
    assert use != "정기시험" or text.index("서·논술형 비율") < text.index("| 학교급 |")


def test_no_examples_when_the_composition_is_known(run):  # noqa: F811
    assert "| 학교급 |" not in answer(run("assessment-items", {"종류": "질문", "질문": "1"})[1])

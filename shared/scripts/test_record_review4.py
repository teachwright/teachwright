"""넷째 검토(2026-12-18)에서 찾은 학생부 세 스킬의 문제. 예시는 가명(학생A·B·C)과 지어낸 값만 쓴다."""

import string
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import make_answer
from answer_files import find_places
from answer_notes import say
from answer_private import private_kinds
from record_check import unsupported_words
from record_lint import lint
from test_make_answer import MEMO, SENTENCE, TABLE, record, run  # noqa: F401

SUBJECT, BEHAVIOR, ACTIVITY = "subject-record", "behavior-record", "activity-record"
GUIDE_HEAD = "> AI가 만드는 것은 초안입니다."


def codes(text: str) -> set[str]:
    return {issue["code"] for issue in lint(text)}


def kinds(text: str) -> set[str]:
    return {issue.get("kind", "") for issue in lint(text)}


# H1: 학생A의 문장에 다른 학생의 이름표를 쓰면 막는다
@pytest.mark.parametrize("sentence", ["일차함수 그래프 발표에서 학생B가 확인한 자료의 단위를 바탕으로 기울기와 절편의 뜻을 표로 정리하여 설명함.",
                                      "일차함수 그래프 발표에서 학생B와 학생C의 질문에 답하며 기울기와 절편의 뜻을 표로 정리하여 설명함.",
                                      "일차함수 그래프 발표에서 학생A는 기울기와 절편의 뜻을 표로 정리하여 설명함."])
def test_h1_label_inside_a_sentence_is_blocked(run, sentence):  # noqa: F811
    memo = MEMO + "\n학생B: 모둠 활동에서 자료의 단위를 하나씩 확인함."
    table = "| 문장 | 근거 자료 | 확인 방식 |\n|---|---|---|\n| 1 | 교사 메모(기울기와 절편의 뜻을 표로 정리해 설명함) | 교사 관찰 |"
    code, out = run(SUBJECT, record(문장=f"[학생A, 수학 세특]\n{sentence}", **{"근거 표": table}), memo=memo)
    assert code == 1 and "학생 이름표" in out, out


# H2: "안내"에 적은 수정안과 말머리 뒤의 굵은 문장도 문장 점검을 받는다
@pytest.mark.parametrize("body", ["| 원문 | 문제 | 수정안 |\n|---|---|---|\n| 과학 행사에서 상을 받음. | 수상 | 전국 과학 대회에서 수상한 경험을 바탕으로 친구에게 문제 풀이를 지도함. |",
                                  "이렇게 고치면 됩니다: **전국 과학 대회에서 수상한 경험을 바탕으로 친구 20명에게 문제 풀이를 지도함.**"])
def test_h2_suggested_sentence_in_a_guide_is_checked(run, body):  # noqa: F811
    code, out = run(SUBJECT, {"종류": "안내", "본문": body}, memo=MEMO)
    assert code == 1 and ("대회·수상" in out or "새로 쓴 학생부 문장" in out), out


def test_h2_clean_suggestion_in_a_guide_passes(run):  # noqa: F811
    body = "| 원문 | 문제 | 수정안 |\n|---|---|---|\n| 발표를 잘함. | 평가어 | 기울기와 절편의 뜻을 표로 정리하여 설명함. |"
    code, out = run(SUBJECT, {"종류": "안내", "본문": body}, memo=MEMO)
    assert code == 0, out


# H3: 수상·표창을 뜻하는 말도 대회·수상으로 알린다
@pytest.mark.parametrize("text", ["학급 합창 연습에서 우승하여 학교장 표창을 받고 활동함.", "교내 과학 탐구 발표에서 1위를 차지하여 결과를 설명함.",
                                  "교육감 표창을 받아 발표함.", "금상을 받음.", "메달을 획득함.", "상장을 받음.", "경진에서 입상함.",
                                  "수학 올림피아드에 참가하여 풀이를 정리함.", "해커톤에 참가하여 앱을 만듦.", "장려상을 받음."])
def test_h3_award_words_are_flagged(text):
    assert "대회·수상" in kinds(text), lint(text)


@pytest.mark.parametrize("text", ["상장 기업의 재무제표를 비교하여 정리함.", "세종대왕 동상의 위치와 의미를 조사함.", "원을 3등분하여 넓이를 구함.",
                                  "국내 1위 기업의 성장 과정을 조사하여 발표함.", "우승열패의 뜻을 사회 진화론과 견주어 설명함."])
def test_h3_words_that_only_look_like_awards_pass(text):
    assert "대회·수상" not in kinds(text), lint(text)


# M1: 숫자는 메모의 숫자 한 덩어리와 같아야 근거다
@pytest.mark.parametrize("memo, draft", [("모둠원 12명에게 설명함.", "모둠원 2명에게 설명함."),
                                         ("모둠원 12명에게 설명함.", "모둠원 1명에게 설명함."),
                                         ("발표에서 설명함(2026.05.12.).", "모둠원 5명에게 설명함(2026.05.12.)."),
                                         ("발표에서 설명함(2026.05.12.).", "20분 동안 설명함(2026.05.12.).")])
def test_m1_part_of_a_number_is_not_a_source(memo, draft):
    assert unsupported_words(draft, memo), draft


@pytest.mark.parametrize("memo, draft", [("모둠원 12명에게 설명함.", "모둠원 12명에게 설명함."), ("모둠원 12 명에게 설명함.", "모둠원 12명에게 설명함."),
                                         ("자료 1,200개를 정리함.", "자료 1,200개를 정리함."), ("3~4명이 함께 정리함.", "4명이 함께 정리함.")])
def test_m1_whole_numbers_still_pass(memo, draft):
    assert not unsupported_words(draft, memo), draft


# M2: 학년도의 1~2월은 다음 해다
@pytest.mark.parametrize("memo, draft, ok", [("1/15 발표에서 설명함. 2026학년도", "설명함(2027.01.15.).", True),
                                             ("1/15 발표에서 설명함. 2026학년도", "설명함(2026.01.15.).", False),
                                             ("2/3 발표에서 설명함. 2025학년도", "설명함(2026.02.03.).", True),
                                             ("6/5 발표에서 설명함. 2026학년도", "설명함(2026.06.05.).", True),
                                             ("6/5 발표에서 설명함. 2026학년도", "설명함(2027.06.05.).", False),
                                             ("1/15 발표에서 설명함. 2026년", "설명함(2026.01.15.).", True)])
def test_m2_january_belongs_to_the_next_year_of_the_school_year(memo, draft, ok):
    assert (not unsupported_words(draft, memo)) == ok, unsupported_words(draft, memo)


# M3: 이전의 부족이나 변화를 짐작하게 하는 꼴
@pytest.mark.parametrize("text", ["처음 발표에서는 떨었으나 끝까지 마무리하여 표로 정리해 설명함.", "소극적인 모습에서 벗어나 모둠 활동에서 표로 정리해 설명함.",
                                  "낯을 가리는 편이었으나 모둠 활동에서 설명함.", "결석이 잦았으나 과제를 제출함.", "학습 부진을 보였으나 과제를 제출함.",
                                  "발표 태도가 개선되어 설명함.", "점차 자신감이 생겨 발표함.", "발표 능력이 나아짐.", "달라진 모습으로 모둠을 이끔.",
                                  "기초가 부족한 상태에서 문제를 풀이함.", "뒤처지는 친구를 도와 줌.", "발표가 서툴렀지만 끝까지 설명함."])
def test_m3_change_and_lack_are_flagged(text):
    assert "negative" in codes(text), lint(text)


@pytest.mark.parametrize("text", ["학교 앞 횡단보도의 안전 개선 방안을 제안함.", "고정관념에서 벗어나는 방법을 주제로 토론을 이끔.",
                                  "자료를 정리하여 모둠에 설명함.", "계절에 따라 달라지는 그림자의 길이를 측정함."])
def test_m3_plain_sentences_pass(text):
    assert "negative" not in codes(text), lint(text)


# M4: 학교 밖 활동, 건강·상담, 가정, 학교폭력, 성적 쪽의 말
@pytest.mark.parametrize("text, kind", [("과외로 배운 풀이를 친구에게 설명함.", "학교 밖 활동"), ("사교육 없이 스스로 공부함.", "학교 밖 활동"),
                                        ("교환학생으로 다녀와 풀이를 설명함.", "학교 밖 활동"),
                                        ("정신과 진료를 받는 중에도 학급 회의에서 사회를 봄.", "건강·상담(창체 진로 상담은 예외)"),
                                        ("우울감을 이겨 내고 학급 회의에서 사회를 봄.", "건강·상담(창체 진로 상담은 예외)"),
                                        ("느린학습자로서 과제를 끝까지 제출함.", "건강·상담(창체 진로 상담은 예외)"),
                                        ("기초생활수급 가정의 학생으로 학급 회의에서 사회를 봄.", "가정·부모"),
                                        ("따돌림을 당한 경험을 학급 회의에서 발표함.", "학교폭력"),
                                        ("기초학력 미달에서 벗어나 과제를 제출함.", "성적·등급")])
def test_m4_more_prohibited_words(text, kind):
    assert kind in kinds(text), lint(text)


@pytest.mark.parametrize("text", ["시에 나타난 우울한 분위기를 색채어로 분석함.", "감염성 질병의 예방 방법을 정리함."])
def test_m4_subject_content_passes(text):
    assert not {"건강·상담(창체 진로 상담은 예외)", "학교 밖 활동"} & kinds(text), lint(text)


# M5: 두 학생에게 같은 문장을 쓰면 막는다
def test_m5_same_sentence_for_two_students_is_blocked(run):  # noqa: F811
    memo = MEMO + "\n학생B: 일차함수 그래프 발표에서 기울기와 절편의 뜻을 표로 정리해 설명함. 모둠 활동에서 자료의 단위를 하나씩 확인함."
    text = f"[학생A, 수학 세특]\n{SENTENCE}\n\n[학생B, 수학 세특]\n{SENTENCE}"
    rows = "| 문장 | 근거 자료 | 확인 방식 |\n|---|---|---|\n" + "\n".join(f"| 학생{who} {n} | 교사 메모({part}) | 교사 관찰 |" for who in "AB" for n, part in
                                                                       ((1, "기울기와 절편의 뜻을 표로 정리해 설명함"), (2, "자료의 단위를 하나씩 확인함")))
    code, out = run(SUBJECT, record(문장=text, **{"근거 표": rows}), memo=memo)
    assert code == 1 and "같은 문장" in out, out


# M6: 40명, 학생당 메모 60줄도 5초 안에 본다
def test_m6_forty_students_are_checked_quickly(tmp_path, capsys):
    labels = list(string.ascii_uppercase) + [f"{letter}1" for letter in string.ascii_uppercase[:14]]
    memo, entries = [], []
    rows = ["| 학생 | 문장에 쓴 사실 | 근거 자료 | 확인 방식 |", "|---|---|---|---|"]
    for label in labels:
        memo += [f"학생{label}: 활동{i}에서 자료{i}{label}를 정리하여 모둠에 설명함." for i in range(60)]
        entries.append(f"[학생{label}, 수학 세특]\n" + " ".join(f"활동{i}에서 자료{i}{label}를 정리하여 모둠에 설명함." for i in range(3)))
        rows += [f"| 학생{label} | 활동 | 교사 메모(활동{i}에서 자료{i}{label}를 정리하여 모둠에 설명함) | 교사 관찰 |" for i in range(3)]
    sections = {"종류": "결과", "받은 자료": "교사 메모", "문장": "\n\n".join(entries), "근거 표": "\n".join(rows), "확인 필요": "- 날짜"}
    (tmp_path / "답변.txt").write_text("\n".join(f"== {name} ==\n{text}" for name, text in sections.items()), encoding="utf-8")
    (tmp_path / "메모.txt").write_text("\n".join(memo), encoding="utf-8")
    start = time.perf_counter()
    code = make_answer.main(["--skill", SUBJECT, "--today", "2026-05-12", str(tmp_path / "답변.txt"), "--memo", str(tmp_path / "메모.txt")])
    took = time.perf_counter() - start
    out = capsys.readouterr().out
    assert "RESULT:" in out and took < 5, (code, took)


# M7: 메모 줄의 출석번호와 "학생A(실명)"은 꼴이 분명한 개인정보다
@pytest.mark.parametrize("line", ["3반 12번: 발표에서 설명함.", "12번 학생: 발표에서 설명함.", "학생A(김민준): 발표에서 설명함.", "출석번호 12: 발표에서 설명함."])
def test_m7_seat_numbers_and_names_in_memo_lines_are_private(line):
    assert private_kinds(line, strict=True), line


@pytest.mark.parametrize("line", ["학생A(반장): 발표에서 설명함.", "학생A(모둠장): 발표에서 설명함.", "학생A(가명): 발표에서 설명함.", "1번 문제를 풀이함.", "3반 학생들이 함께 정리함."])
def test_m7_roles_and_problem_numbers_are_not_private(line):
    assert not private_kinds(line, strict=True), line


def test_m7_seat_numbers_stay_in_documents():
    assert not private_kinds("12번 학생이 고른 수를 적으시오.", strict=False)


# L1: 알림의 조사
def test_l1_particle_follows_the_word():
    assert "학번으로 보이는" in say("private_record", kind="학번", where="메모 1번째 줄")
    assert "전화번호로 보이는" in say("private_record", kind="전화번호", where="메모 1번째 줄")
    assert "수면" not in say("private_record", kind="학번", where="메모 1번째 줄")


# L2: 형식 알림은 부호마다 바꿀 말을 알리고, 한 문장의 같은 부호는 한 번만 알린다
@pytest.mark.parametrize("text, hint", [("농도를 20% 늘려 측정함.", "퍼센트"), ("1:1 짝 활동에서 설명함.", "대"),
                                        ("『환경 이야기』를 읽고 정리함.", "제목만"), ('"작은 실천"이라는 주제로 발표함.', "따옴표")])
def test_l2_format_issue_says_how_to_fix(text, hint):
    found = [issue for issue in lint(text) if issue["code"] == "format"]
    assert len(found) == 1 and hint in found[0]["message"], found


# L3: 이름표의 쉼표 뒤가 사람 이름으로 보일 때 알림이 동아리 이름의 길을 알린다
def test_l3_name_label_note_tells_the_club_way():
    assert "동아리" in say("entry_name")


# L4: "힘씀", "애씀"은 어색한 말이 아니다
@pytest.mark.parametrize("text", ["청소 도구를 정리하는 데 힘씀.", "모둠원이 편하게 활동하도록 애씀."])
def test_l4_effort_words_pass(text):
    assert "style" not in codes(text), lint(text)


def test_l4_other_ssum_is_still_flagged():
    assert "style" in codes("보고서를 씀.")


# L5: 저장한 결과 답변을 --check로 보면 문장과 글자 수도 다시 본다
def test_l5_saved_result_is_checked_again(run, tmp_path):  # noqa: F811
    code, out = run(SUBJECT, record(), memo=MEMO)
    assert code == 0, out
    saved = out.split(make_answer.BEGIN + "\n", 1)[1].split("\n" + make_answer.END, 1)[0]
    for changed in (saved.replace("모둠 활동에서", "교내 대회 수상 후 모둠 활동에서"), saved.replace(SENTENCE, SENTENCE + " 가나다라마바사아자차" * 80)):
        (tmp_path / "저장.txt").write_text(changed, encoding="utf-8")
        code, out = run(SUBJECT, None, "--check", tmp_path / "저장.txt", "--later")
        assert code == 1, out


def test_l5_saved_clean_result_passes(run, tmp_path):  # noqa: F811
    code, out = run(SUBJECT, record(), memo=MEMO)
    saved = out.split(make_answer.BEGIN + "\n", 1)[1].split("\n" + make_answer.END, 1)[0]
    (tmp_path / "저장.txt").write_text(saved, encoding="utf-8")
    code, out = run(SUBJECT, None, "--check", tmp_path / "저장.txt", "--later")
    assert code == 0, out


# L6: 전각 퍼센트도 자리 단위다
def test_l6_full_width_percent_is_a_place(tmp_path):
    from test_make_answer import hwpx
    made = hwpx(tmp_path / "기준표.hwpx", "비율 ○％")
    assert find_places([made])


def test_m5_same_sentence_asked_in_checks_passes(run):  # noqa: F811
    memo = MEMO + "\n학생B: 일차함수 그래프 발표에서 기울기와 절편의 뜻을 표로 정리해 설명함. 모둠 활동에서 자료의 단위를 하나씩 확인함."
    text = f"[학생A, 수학 세특]\n{SENTENCE}\n\n[학생B, 수학 세특]\n{SENTENCE}"
    rows = "| 문장 | 근거 자료 | 확인 방식 |\n|---|---|---|\n" + "\n".join(f"| 학생{who} {n} | 교사 메모({part}) | 교사 관찰 |" for who in "AB" for n, part in
                                                                       ((1, "기울기와 절편의 뜻을 표로 정리해 설명함"), (2, "자료의 단위를 하나씩 확인함")))
    code, out = run(SUBJECT, record(문장=text, **{"근거 표": rows, "확인 필요": "- 학생A·B의 문장이 같습니다. 학생마다 다른 장면을 알려 주세요."}), memo=memo)
    assert code == 0, out


@pytest.mark.parametrize("line", ["**학생K (영어)**", "학생A(국어): 발표에서 설명함.", "학생A(한국사): 발표에서 설명함."])
def test_m7_subjects_in_parentheses_are_not_names(line):
    assert not private_kinds(line, strict=True), line


def test_l5_check_note_in_backticks_is_not_a_mark(run, tmp_path):  # noqa: F811
    code, out = run(SUBJECT, record(), memo=MEMO)
    saved = out.split(make_answer.BEGIN + "\n", 1)[1].split("\n" + make_answer.END, 1)[0].replace("하나씩 확인함.", "하나씩 확인함. `[확인 필요]`")
    (tmp_path / "저장.txt").write_text(saved, encoding="utf-8")
    code, out = run(SUBJECT, None, "--check", tmp_path / "저장.txt", "--later")
    assert "(형식)" not in out, out


def test_l5_code_fence_around_a_sentence_is_not_a_mark():
    from answer_saved import saved_problems
    text = "**학생A** (10자 / 30바이트, 한도 500자 / 1500바이트)\n\n```\n자료를 정리함.\n```\n\n**근거 표**"
    assert saved_problems(text) == []

"""make_answer.py: 코드 검토 1차(2026-12-17)에서 찾은 31가지. 번호는 보고서의 번호다. 이름, 번호, 내용은 모두 지어낸 것이다.

알림의 글이 아니라 종료 코드와 완성본을 본다. 알림마다의 시험은 test_make_answer_notes.py에 있다."""

import subprocess
import sys
import time
import zipfile
from pathlib import Path

import pytest

import make_answer
from answer_sources import load_source
from test_make_answer import MEMO, SENTENCE, TABLE, answer, hwpx, record, run  # noqa: F401  (run은 pytest 도구)

HEAD = "| 문장 | 근거 자료 | 확인 방식 |\n|---|---|---|\n"
A, B = "기울기와 절편의 뜻을 표로 정리해 설명함", "자료의 단위를 하나씩 확인함"
S1, S2 = "일차함수 그래프 발표에서 기울기와 절편의 뜻을 표로 정리하여 설명함.", "모둠 활동에서 자료의 단위를 하나씩 확인함."
CHECK_TABLE = "글자 수: 487자 / 1453바이트\n\n| 원문 | 문제 | 수정안 |\n|---|---|---|\n| 성실함 | 평가어만 있음 | 관찰한 행동으로 바꿈 |"


def rows(*pairs):
    return HEAD + "\n".join(f"| {first} | 교사 메모({part}) | 교사 관찰 |" for first, part in pairs)


@pytest.fixture
def files(run, tmp_path):  # noqa: F811
    """만든 파일을 모두 본문에 알리는 결과 답변."""
    def call(*paths, body="", **sections):
        told = "\n".join(f"- `{Path(path).name}`" for path in paths)
        return run("worksheet", {"종류": "결과", "본문": told + body, **{key.replace("_", " "): text for key, text in sections.items()}}, "--files", *paths)
    return call


def page(tmp_path, body, name="학습지.html", encoding="utf-8"):
    path = tmp_path / name
    path.write_bytes(body.encode(encoding))
    return path


# ── 1~5: 종류를 글로 짐작하지 않는다 ──

def test_01_sentence_review_is_a_guide(run):  # noqa: F811
    code, out = run("subject-record", {"종류": "안내", "본문": CHECK_TABLE})
    assert code == 0, out
    assert load_source("subject-record").end_notice not in out


def test_02_guide_may_have_checks(run):  # noqa: F811
    for skill, shown in (("worksheet", "- [확인 필요] 시행일"), ("subject-record", "1. 시행일")):
        code, out = run(skill, {"종류": "안내", "본문": "시행일은 `[확인 필요]`입니다.", "확인 필요": "- 시행일"})
        assert code == 0 and answer(out).endswith(shown), out


PAIRS = [("subject-record", "학생A, 물리학Ⅰ 세특", "학생A, 물리학Ⅱ 세특", "물리학Ⅰ 1", "물리학Ⅱ 1"), ("subject-record", "학생A, 수학", "학생A, 수학 심화", "수학 1", "수학 심화 1"),
         ("activity-record", "학생A, 자율활동", "학생A, 자율활동 회장", "학생A, 자율활동 1", "학생A, 자율활동 회장 1"),
         ("subject-record", "학생A, 영어I 세특", "학생A, 영어II 세특", "영어I 1", "영어II 1"), ("subject-record", "학생A, 공통국어1 세특", "학생A, 공통국어2 세특", "공통국어1 1", "공통국어2 1번째")]


@pytest.mark.parametrize("skill, one, other, first, second", PAIRS)
def test_03_04_rows_belong_to_the_exact_subject(run, skill, one, other, first, second):  # noqa: F811
    text = f"[{one}]\n{S1}\n[{other}]\n{S2}"
    code, out = run(skill, record(문장=text, **{"근거 표": rows((first, A), (second, B))}), memo=MEMO)
    assert code == 0, out
    for row in ((first, A), (second, B)):
        assert run(skill, record(문장=text, **{"근거 표": rows(row)}), memo=MEMO)[0] == 1


@pytest.mark.parametrize("skill", ["rubric", "worksheet", "subject-record"])
def test_05_stopped_work_in_a_text_is_not_a_privacy_stop(run, skill):  # noqa: F811
    code, out = run(skill, {"종류": "안내", "본문": "1811년 노동자들이 작업을 멈췄던 사건을 다룹니다."})
    assert code == 0, out


# ── 6: 빈 근거 ──

@pytest.mark.parametrize("part", ["함", ".", "…", "정리", "지어낸 실험을 (표로 정리해 설명함) 하고 우승함"])
def test_06_empty_evidence_is_blocked(run, part):  # noqa: F811
    assert run("subject-record", record(**{"근거 표": rows(("1", part), ("2", B))}), memo=MEMO)[0] == 1


@pytest.mark.parametrize("pointed", ["9번 장면을 묶은 특성", "2번 장면을 묶은 특성", "1, 3번 장면을 묶은 특성"])
def test_06_reference_needs_a_real_row(run, pointed):  # noqa: F811
    table = rows(("1", A)) + f"\n| 2 | {pointed} | 교사 관찰 |"
    assert run("subject-record", record(**{"근거 표": table}), memo=MEMO)[0] == 1


@pytest.mark.parametrize("memo, code", [
    (f"학생A: {A}.\n학생B: {B}.", 1), (f"[학생A]\n{A}.\n\n[학생B]\n{B}.", 1), (f"학생A: {A}.\n학생B: 발표함\n  {B}.", 1),
    (f"학생A: {A}.\n학생B: 학생A와 함께 {B}.", 0), (f"학생A: {A}.\n학생B: 발표함.\n\n공통: {B}.", 0), (f"학생A: {A}.\n{B}.", 0),
    (f"학생A는 {A}. 학생B는 {B}.", 1)])
def test_06_evidence_of_another_student_is_blocked(run, memo, code):  # noqa: F811
    """누구의 것인지 분명한 줄만 가른다. 한 줄에 두 학생이 섞이면 "학생B는" 뒤의 말은 학생B의 것이다.
    메모 첫머리에 문장의 "일차함수 그래프"를 둔다: 바151부터 메모에 없는 활동 낱말(그래프)은 메모 대조가 막는다."""
    memo = memo.replace(A, "일차함수 그래프 발표에서 " + A, 1)
    assert run("subject-record", record(**{"근거 표": rows(("1", A), ("2", B))}), memo=memo)[0] == code


def test_06_memo_phrase_with_its_own_brackets_passes(run):  # noqa: F811
    memo = MEMO.replace("확인함", '확인함 (2026. 6. 5.)라고 "정확하게" 적음')
    code, out = run("subject-record", record(**{"근거 표": rows(("1", A), ("2", B + ' (2026. 6. 5.)라고 "정확하게" 적음'))}), memo=memo)
    assert code == 0, out


# ── 7: 놓친 자리 ──

@pytest.mark.parametrize("text", [
    "총 ○면<hp:lineBreak/>감독 교사", "30분 [확인 필요: 시간 표기 없음]", "시험일 [확인필요]", "일시 2026. ○. ○.", "오전 ○시", "○시 ○분", "[확인&#160;필요]",
    "기본점수 ◯점", "기본점수 〇점", "2026년 ○월 ○일"])
def test_07_blank_in_hwpx_is_found(files, tmp_path, text):
    made = hwpx(tmp_path / "학습지.hwpx", text)
    assert files(made)[0] == 1
    code, out = files(made, 확인_필요="- 빈칸 (자리 1)")
    assert code == 0, out


@pytest.mark.parametrize("body, encoding", [("<p>총 <b>○</b>면</p>", "utf-8"), ("<p>[<b>확인 필요</b>]</p>", "utf-8"), ("<input placeholder='[확인 필요]'>", "utf-8"),
                                            ("<p>총 ○면 [확인 필요]</p>", "cp949"), ("<p>시험일 [확인 필요]</p>", "utf-16")])
def test_07_blank_in_html_is_found(files, tmp_path, body, encoding):
    assert files(page(tmp_path, body, encoding=encoding))[0] == 1


def test_07_two_blanks_in_one_paragraph_are_both_told(files, tmp_path):
    for text in ("총 ○면, 감독 교사 [확인 필요]", "시험일 [확인 필요], 감독 교사 [확인 필요]"):
        made = hwpx(tmp_path / "학습지.hwpx", text)
        assert files(made, 확인_필요="- 감독 교사 (자리 2)")[0] == 1
        code, out = files(made, 확인_필요="- 앞의 값 (자리 1)\n- 감독 교사 (자리 2)")
        assert code == 0, out


@pytest.mark.parametrize("text", ["맞으면 ○, 틀리면 × 하시오.", "○○ 마을의 인구", "○○시 교육청", "2026. 5. 12.", "○ 점을 찍고 잇는다", "확인이 필요한 값"])
def test_07_ordinary_text_is_not_a_blank(files, tmp_path, text):
    code, out = files(hwpx(tmp_path / "학습지.hwpx", text))
    assert code == 0, out


# ── 8, 10: 읽지 못하면 오류(2) ──

def packed(path, name="Contents/section0.xml", data=b"<a><p><t>1</t></p></a>", method=zipfile.ZIP_DEFLATED):
    with zipfile.ZipFile(path, "w", method) as archive:
        archive.writestr(name, data)
    return path


def broken(path, change):
    packed(path, data=b"<a>" + b"".join(b"<p><t>%d</t></p>" % (number * 7919) for number in range(3000)) + b"</a>")
    data = bytearray(path.read_bytes())
    change(data, data.find(b"PK\x01\x02"))
    path.write_bytes(bytes(data))
    return path


def garble(data, _):
    data[60:90] = b"\xff" * 30


def encrypt(data, center):
    data[6] |= 1
    data[center + 8] |= 1


def unknown_method(data, center):
    data[8] = data[center + 10] = 99


UNREADABLE = {
    "본문 없음": lambda path: packed(path, "x.txt", b"a"), "다른 파일": lambda path: packed(path, "ppt/slides/slide1.xml"), "글 없음": lambda path: packed(path, data=b"<a/>"),
    "압축 아님": lambda path: path.write_bytes(b"not zip"), "빈 파일": lambda path: path.write_bytes(b""),
    "깨진 압축": lambda path: broken(path, garble), "암호": lambda path: broken(path, encrypt), "모르는 압축": lambda path: broken(path, unknown_method),
    "cp949 xml": lambda path: packed(path, data="<?xml version='1.0' encoding='cp949'?><a>가</a>".encode("cp949")),
    "모르는 글자": lambda path: packed(path, data=b"<?xml version='1.0' encoding='zzz'?><a/>"), "깊은 xml": lambda path: packed(path, data=b"<a>" * 3000 + b"</a>" * 3000)}


@pytest.mark.parametrize("name", list(UNREADABLE))
def test_08_10_unreadable_file_is_an_error(files, tmp_path, name):
    path = tmp_path / "학습지.hwpx"
    UNREADABLE[name](path)
    code, out = files(path)
    assert code == 2 and out.startswith("RESULT: ERROR")


@pytest.mark.parametrize("sections", [{"확인_필요": "- 면수 (자리 1-99999999999)"}, {"자리_아님": "1-9999999999: 학생이 채우는 빈칸입니다"}])
def test_10_huge_place_range_ends(files, tmp_path, sections):
    started = time.monotonic()
    assert files(hwpx(tmp_path / "학습지.hwpx", "총 ○면"), **sections)[0] == 1
    assert time.monotonic() - started < 5


# ── 9: 알림이 개인정보를 되풀이하지 않는다 ──

def command(*args):
    done = subprocess.run([sys.executable, "-X", "utf8", "-B", make_answer.__file__, *map(str, args)], capture_output=True, timeout=30)
    return done.returncode, done.stdout.decode("utf-8") + done.stderr.decode("utf-8")


def test_09_private_text_is_never_repeated(tmp_path):
    secret = ("홍길동", "1234", "5678")
    path = hwpx(tmp_path / "가.hwpx", "홍길동 010-1234-5678 점수 ○점", "다음 [확인 필요]")
    named = hwpx(tmp_path / "3반_홍길동_010-1234-5678.hwpx", "총 ○면")
    draft = page(tmp_path, "== 종류 ==\n안내\n== 본문 ==\n내용\n== 010-1234-5678 ==\nx", "답변.txt")
    fine = page(tmp_path, "== 종류 ==\n결과\n== 본문 ==\n- `가.hwpx`", "결과.txt")
    base = ("--skill", "worksheet", "--today", "2026-05-12")
    for args in (("--places", path), ("--places", named), (*base, fine, "--files", path), (*base, fine, "--files", named), (*base, draft),
                 ("--skill", "subject-record", tmp_path / "3반_홍길동_010-1234-5678.txt"), ("--skill", "subject-record", "--stop", "홍길동", "전화"),
                 ("--skill", "subject-record", "--stop", "학생 이름", "--where", "파일 이름", "홍길동", "010-1234-5678"),
                 ("--skill", "subject-record", draft, "--limit", "010-1234-5678"), ("--skill", "홍길동", draft)):
        out = command(*args)[1]
        assert out and not [word for word in secret if word in out], (args, out)


def test_09_phone_inside_a_made_file_is_told_not_blocked(files, tmp_path):
    code, out = files(page(tmp_path, "<p>문의 010-1234-5678</p>"))
    assert code == 0 and "전화번호" in out.partition(make_answer.BEGIN)[0] and "전화번호" not in answer(out)


# ── 11~14: 날짜와 판단 칸 ──

@pytest.mark.parametrize("told", ["2026년 6월 5일", "2026. 6. 5.", "2026-06-05", "2026.06.05.", "6월 5일 (2026학년도)", "2026학년도 6/5"])
def test_11_date_of_the_memo_may_take_the_standard_form(run, told):  # noqa: F811
    text = S1.replace("발표에서", "발표(2026.06.05.)에서")
    code, out = run("subject-record", record(문장=f"[학생A, 수학 세특]\n{text} {S2}"), memo=f"{MEMO} 발표일은 {told}.")
    assert code == 0, out


@pytest.mark.parametrize("written, told", [("(2026.06.06.)", "2026년 6월 5일"), ("(2026.06.05.)", "6월 5일"), (" 2026년 6월 5일", "2026년 6월 5일"), (" 6월 5일", "2026년 6월 5일")])
def test_11_other_dates_and_forms_are_blocked(run, written, told):  # noqa: F811
    text = S1.replace("발표에서", f"발표{written}에서")
    assert run("subject-record", record(문장=f"[학생A, 수학 세특]\n{text} {S2}"), memo=f"{MEMO} 발표일은 {told}.")[0] == 1


def test_unknown_end_date_may_stay_as_a_mark(run):  # noqa: F811
    """공통 규칙 7장이 시키는 '[재임 종료일 확인 필요]'를 문장 점검이 막았다."""
    text = "학급 부회장([재임 종료일 확인 필요])으로 자료의 단위를 하나씩 확인함."
    code, out = run("subject-record", record(문장=f"[학생A, 수학 세특]\n{S1} {text}", **{"근거 표": TABLE}), memo=MEMO + " 학급 부회장.")
    assert code == 0, out


def judged(run, text, reason):  # noqa: F811
    table = rows(("1", text.rstrip(".")))
    return run("subject-record", record(문장=f"[학생A, 국어 세특]\n{text}", 판단=reason, **{"근거 표": table}), memo=f"학생A: {text}")


def test_12_judgement_cannot_add_words_missing_from_the_memo(run):  # noqa: F811
    sections = record(문장=f"[학생A, 수학 세특]\n{S1} 갈등을 줄이며 자료의 단위를 하나씩 확인함.", 판단="갈등: 소설의 구성 요소를 가리키는 말입니다")
    assert run("subject-record", sections, memo=MEMO)[0] == 1


def test_13_judgement_is_for_the_whole_word_only(run):  # noqa: F811
    text = "교내 대회에서 수상함."
    assert judged(run, text, "상: 교과 내용이라 그대로 둡니다\n대회: 교과 내용이라 그대로 둡니다")[0] == 1
    assert judged(run, "병원 놀이와 병원 조사를 발표함.", "병원 놀이: 역할놀이의 배경이라 그대로 둡니다")[0] == 1
    assert judged(run, "병원 놀이의 대본을 작성함.", "병원 놀이: 역할놀이의 배경이라 그대로 둡니다")[0] == 0


def test_14_checking_by_worksheet_is_not_student_work(run):  # noqa: F811
    code, out = run("subject-record", record(**{"근거 표": TABLE.replace("| 교사 관찰 |", "| 활동지 확인 |")}), memo=MEMO)
    assert code == 0 and load_source("subject-record").student_work not in out, out


# ── 15, 16: 파일 이름 ──

def test_15_overlapping_file_names_are_told_apart(run, tmp_path):  # noqa: F811
    paths = [page(tmp_path, "<p>글</p>", name) for name in ("학습지.html", "교사용 학습지.html")]
    for body in ("- `교사용 학습지.html`", "- 교사용 학습지.html", "- `학습지.html`"):
        assert run("worksheet", {"종류": "결과", "본문": body}, "--files", *paths)[0] == 1, body
    assert run("worksheet", {"종류": "결과", "본문": "- 교사용 학습지.html\n- 학습지.html"}, "--files", *paths)[0] == 0


@pytest.mark.parametrize("name", ["학습지_학생용.hwpx", "`학습지_학생용.pdf`", "학습지_학생용.pdf"])
def test_15_file_without_the_option_is_told(run, name):  # noqa: F811
    assert run("worksheet", {"종류": "결과", "본문": f"**만든 파일**\n- {name}: 학생용"})[0] == 1


def test_15_pdf_can_be_given_and_is_told_unread(files, tmp_path):
    path = tmp_path / "학습지.pdf"
    path.write_bytes(b"%PDF-1.7")
    code, out = files(path)
    assert code == 0 and "학습지.pdf" in out.partition(make_answer.BEGIN)[0], out


def test_16_teachers_file_may_be_named(files, run, tmp_path):  # noqa: F811
    code, out = files(page(tmp_path, "<p>글</p>"), body="\n올려 주신 `우리학교양식.hwpx`에 채웠습니다.", 받은_파일="- `우리학교양식.hwpx`")
    assert code == 0, out
    assert run("worksheet", {"종류": "안내", "본문": "자세한 것은 https://www.moe.go.kr/index.html 에 있습니다."})[0] == 0


# ── 17: 빈 확인 항목, 표시 묶기 ──

def test_17_result_with_questions_still_needs_the_list(run):  # noqa: F811
    assert run("rubric", {"종류": "결과", "본문": "- 기본점수 `[확인 필요]`", "질문": "2"})[0] == 1
    assert run("rubric", {"종류": "결과", "본문": "- 기본점수 `[확인 필요]`", "질문": "2", "확인 필요": "- 기본점수"})[0] == 0


def test_17_same_mark_under_different_text_is_two_places(files, tmp_path):
    made = hwpx(tmp_path / "학습지.hwpx", "시험 날짜", "[확인 필요]", "담당 교사", "[확인 필요]")
    assert files(made, 확인_필요="- 시험 날짜 (자리 1)")[0] == 1
    assert files(made, 확인_필요="- 시험 날짜 (자리 1)\n- 담당 교사 (자리 2)")[0] == 0


# ── 18, 19: 이름, 수상, 종류 바꾸기 ──

def test_18_given_names_are_not_shown(run):  # noqa: F811
    for label in ("학생A 홍길동, 수학 세특", "학생A 수학 세특"):
        code, out = run("subject-record", record(문장=f"[{label}]\n{SENTENCE}"), memo=MEMO)
        assert code == 1 and "이름표는 [학생A]나" in out
        assert "근거 표" not in out, "이름표를 고치기 전에는 맞는 표까지 틀렸다고 알리지 않는다"
    for kind in ({}, {"종류": "문장 못 씀", "본문": "활동이 없어 쓰지 못했습니다.", "문장": None, "근거 표": None}):
        sections = {key: text for key, text in record(**{"바꾼 이름": "홍길동 = 학생A"}, **kind).items() if text is not None}
        code, out = run("subject-record", sections, memo=MEMO)
        assert code == 0 and "홍길동" not in out and "받은 가명은 학생A로" in out, out


@pytest.mark.parametrize("told", ["- 수상 실적: 수학경시대회 은상은 뺐습니다", "- 수상 실적: 행특에 쓸 수 없습니다", "- 수상 실적: 교내 대회와 교외 대회는 행특에 쓰지 않습니다"])
def test_18_award_name_is_not_shown_anywhere_in_the_item(run, told):  # noqa: F811
    """바152 (r57)부터 뺀 내용의 수상 줄은 도구가 정한 말로 바꿔 적어 상 이름이 답변에 남지 않는다. 예전에는 상 이름을 막고 고쳐 쓰게 했다."""
    sections = record(문장=f"[학생A, 행특]\n{S2}", **{"근거 표": rows(("1", B)), "뺀 내용": told, "쓰지 않은 메모": "- 일차함수 그래프 발표에서 기울기와 절편의 뜻을 표로 정리해 설명함: 다른 장면"})
    code, out = run("behavior-record", sections, memo=MEMO)
    assert code == 0 and "은상" not in answer(out) and "수상 실적: 행특에 쓸 수 없는 내용입니다." in answer(out), out


@pytest.mark.parametrize("body", [
    "[학생A, 국어 세특]\n교내 수학경시대회에서 금상을 받은 최고의 학생임.", "**학생A, 국어 세특**\n\n친구를 도움.", "[학생A] 자료를 표로 정리함.", "> [학생A, 행특]\n> 자료를 표로 정리함."])
@pytest.mark.parametrize("kind", ["안내", "문장 못 씀"])
def test_19_new_sentences_cannot_hide_in_another_kind(run, kind, body):  # noqa: F811
    more = {} if kind == "안내" else {"받은 자료": "교사 메모"}
    assert run("subject-record", {"종류": kind, "본문": body, **more}, memo=None if kind == "안내" else MEMO)[0] == 1


def test_19_review_by_student_is_still_a_guide(run):  # noqa: F811
    code, out = run("subject-record", {"종류": "안내", "본문": "[학생A, 국어 세특]\n" + CHECK_TABLE + "\n\n[학생B, 국어 세특]\n- 문제 없음"})
    assert code == 0, out


# ── 20: 전화번호와 주민등록번호 ──

@pytest.mark.parametrize("value", ["010–1234–5678", "+82-10-1234-5678", "+82 10 1234 5678", "０１０-１２３４-５６７８", "(010) 1234-5678", "01012345678", "02-123-4567", "031) 123-4567",
                                   "080101 - 3123456", "0801013123456", "080101－3123456"])
def test_20_private_numbers_are_found(run, value):  # noqa: F811
    code, out = run("subject-record", record(**{"더 알릴 것": "참고 " + value}), memo=MEMO)
    assert code == 1 and value not in out


@pytest.mark.parametrize("text", ["2진수 0110101010을 10진수로 바꾸는 문항", "그림 파일 logo@2x.png", "학교 전화 02-123-4567", "ISBN 9788936434120", "2026-05-12 10:30"])
def test_20_ordinary_numbers_pass_in_documents(run, text):  # noqa: F811
    code, out = run("worksheet", {"종류": "안내", "본문": text})
    assert code == 0, out


# ── 21~31: 낮음 ──

def test_22_options_beside_stop_are_told(tmp_path):
    draft = page(tmp_path, "== 종류 ==\n안내\n== 본문 ==\n가", "답변.txt")
    assert make_answer.main(["--skill", "subject-record", str(draft), "--stop", "학생 이름", "--where", "대화 글"]) == 1


def test_24_two_years_in_a_guide_are_not_a_question(run):  # noqa: F811
    body = "고3은 이번 학년도(2026학년도)에 2015 개정, 다음 학년도(2027학년도)에 2022 개정을 적용합니다."
    for kind in ("안내", "결과"):
        code, out = run("course-plan", {"종류": kind, "본문": body})
        assert code == 0, out


@pytest.mark.parametrize("encoding", ["utf-8-sig", "utf-16", "cp949"])
def test_28_notepad_encodings_are_read(tmp_path, encoding):
    draft = page(tmp_path, "== 종류 ==\n안내\n== 본문 ==\n적용 교육과정은 2022 개정입니다.", "답변.txt", encoding)
    assert make_answer.main(["--skill", "worksheet", str(draft)]) == 0


@pytest.mark.parametrize("text", ["가" * 60_000, "①" + " " * 20_000 + "x", "<" * 60_000, "a." * 30_000, "○" * 60_000], ids=["한글", "빈칸", "꺾쇠", "점", "동그라미"])
def test_29_long_text_is_quick(files, tmp_path, text):
    started = time.monotonic()
    files(page(tmp_path, f"<p>{text}</p>"), body="\n" + text)
    files(page(tmp_path, text, "긴 글.txt"))
    assert time.monotonic() - started < 10


@pytest.mark.parametrize("cell", ["1," * 15_000, "1와 " * 10_000, "1~" * 15_000], ids=["쉼표", "와", "물결"])
def test_29_long_table_cell_is_quick_and_the_note_is_short(run, cell):  # noqa: F811
    started = time.monotonic()
    code, out = run("subject-record", record(**{"근거 표": HEAD + f"| {cell} | {cell} | 교사 관찰 |"}), memo=MEMO)
    assert code == 1 and len(out) < 2_000
    assert time.monotonic() - started < 3


def test_30_mark_in_a_text_box_is_counted_once(files, tmp_path):
    box = "안내 </hp:t><hp:rect><hp:p><hp:run><hp:t>[확인 필요]</hp:t></hp:run></hp:p></hp:rect><hp:t>"
    code, out = files(hwpx(tmp_path / "학습지.hwpx", box))
    assert code == 1 and "자리 1:" in out and "자리 2:" not in out


def test_31_range_in_the_first_cell_covers_every_sentence(run):  # noqa: F811
    text = f"[학생A, 수학 세특]\n{S1} {S2} 절편의 뜻을 표로 정리하여 설명함."
    code, out = run("subject-record", record(문장=text, **{"근거 표": rows(("1~3", A))}), memo=MEMO)
    assert code == 0, out

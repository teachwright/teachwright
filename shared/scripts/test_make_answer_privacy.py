"""make_answer.py: 개인정보, 이름표, 근거 구절, 저장된 답변 점검 (2026-12-18). 이름, 번호, 주소는 모두 지어낸 것이다.

막는 글과 막지 않는 글을 함께 둔다. 막지 않는 쪽은 저장된 답변과 사례에서 본 꼴이다."""

import time

import pytest

from answer_private import private_kinds
from answer_record import has_new_sentences, has_plain_sentences
from test_make_answer import MEMO, SENTENCE, TABLE, answer, record, run  # noqa: F401  (run은 pytest 도구)

HEAD = "| 문장 | 근거 자료 | 확인 방식 |\n|---|---|---|\n"
WORK = "토론 자료를 표로 정리함"


@pytest.mark.parametrize("text, kind", [
    ("학번 20315", "학번"), ("학번: 2026010203", "학번"), ("학번은 30512", "학번"),
    ("생년월일 2010.03.05", "생년월일"), ("생년월일: 100305", "생년월일"), ("생일은 2011년 4월 7일", "생년월일"), ("2010. 3. 5.생", "생년월일"),
    ("주소: ○○시 △△구 가나로 12", "주소"), ("집은 다라마길 34", "주소"), ("거주지: 가나동 123", "주소"), ("가나아파트 103동 1204호", "주소")])
def test_labelled_private_data_is_found_in_records(text, kind):
    assert private_kinds(text, True) == [kind]


@pytest.mark.parametrize("text", [
    "2026.06.05. 교내 과학 행사에 참여함", "2026년 6월 5일 ○○박물관 체험학습", "행사 장소: 가나로 12", "학교 주소: 가나로 12", "박물관 주소: 가나로 12", "학생 생일잔치를 2026.06.05. 준비함",
    "학번 자리 5자리를 적음", "학번 5자리", "집중: 활동 동안 2차시", "**자료집:** 가로 2차시 전에 나눔", "[9생일05-01] 생식", "[9생일05-01] 2024.05.01.", "이메일 주소를 적는 칸", "2010학년도 자료", "집은 걸어서 10분", "대동 3명이 함께", "학급 3동 12명"])
@pytest.mark.parametrize("strict", [True, False])
def test_activity_dates_and_places_are_not_private(text, strict):
    assert private_kinds(text, strict) == []


@pytest.mark.parametrize("text", ["세종대왕 생년월일 1397.5.15", "생일: 1879년 3월 14일", "주소: 가나로 12"])
def test_documents_may_have_people_of_history_and_addresses(text):
    assert private_kinds(text, False) == []


def test_private_memo_stops_the_record_and_is_not_repeated(run):  # noqa: F811
    code, out = run("subject-record", record(), memo=MEMO + "\n학번: 20315")
    assert code == 1 and "학번" in out and "--stop" in out and "20315" not in out


def test_number_that_looks_like_a_phone_has_a_way_on(run):  # noqa: F811
    """관측값이 전화번호 꼴이면 막지만, 지나갈 길(그 수만 뺌)을 알린다."""
    code, out = run("subject-record", record(), memo=MEMO + "\n측정값 010-1234-5678")
    assert code == 1 and "그 수만 빼고" in out and "1234" not in out


# ── 이름표의 이름 ──

@pytest.mark.parametrize("label, ok", [("학생A, 홍길동", False), ("학생B, 김가나", False), ("학생A, 수학 세특", True), ("학생A, 한국사", True), ("학생A, 정보과", True), ("학생A, 진로활동", True), ("학생A, 조사반", True)])
def test_name_after_the_comma_is_blocked(run, label, ok):  # noqa: F811
    code, out = run("subject-record", record(문장=f"[{label}]\n{SENTENCE}"), memo=MEMO)
    assert (code == 0) == ok or "이름으로 보임" not in out and ok, out
    assert ok or "이름으로 보임" in out


# ── 근거 구절 ──

def side(memo):
    """근거 구절만 보는 시험이라, 쓰지 않은 메모 줄은 모두 까닭을 적어 둔다."""
    phrases = [phrase for phrase in ("줄넘기를 오래 연습함", "질문을 적어 발표함", "학생A가 만든 질문으로 시작함", "학생B의 발표를 듣고") if phrase in memo]
    return "\n".join(f"- {phrase}: 다른 장면" for phrase in phrases)


def one(run, memo, part, text):  # noqa: F811
    return run("subject-record", record(문장=f"[학생A]\n{text}", **{"근거 표": HEAD + f"| 1 | 교사 메모({part}) | 교사 관찰 |", "쓰지 않은 메모": side(memo)}), memo=memo)


def test_phrase_without_any_word_of_the_sentence_is_blocked(run):  # noqa: F811
    memo = f"학생A: {WORK}\n학생A: 줄넘기를 오래 연습함"
    assert one(run, memo, "줄넘기를 오래 연습함", f"{WORK}.")[0] == 1
    assert one(run, memo, WORK, f"{WORK}.")[0] == 0


def test_other_ending_or_the_rest_of_the_line_is_enough(run):  # noqa: F811
    """조사와 어미가 달라도, 구절이 든 메모 줄에 낱말이 있어도 바른 근거다."""
    assert one(run, "학생A: 토론 자료를 표로 정리했음. 그래서 발표도 잘함", "그래서 발표도 잘함", f"{WORK}.")[0] == 0


@pytest.mark.parametrize("memo, code", [
    (f"학생A는 질문을 적음. 학생B는 {WORK}.", 1), (f"학생A: 질문을 적음 / 학생B: {WORK}", 1), (f"학생A는 {WORK}. 학생B는 질문을 적음.", 0),
    (f"학생A와 학생B는 {WORK}.", 0), (f"학생A, 학생B는 {WORK}.", 0), (f"학생A는 질문을 적고 학생B는 학생A와 {WORK}.", 0), (f"모두 {WORK}. 학생B는 질문을 적음.", 0)])
def test_line_with_two_students_is_split_by_its_subject(run, memo, code):  # noqa: F811
    got, out = one(run, memo, WORK, f"{WORK}.")
    assert got == code and (not code or "줄을 나누고" in out), out


# ── 안내에 적은 새 문장 ──

@pytest.mark.parametrize("text, found", [
    (SENTENCE, True), ("자료를 보고 썼습니다.\n\n" + SENTENCE, True), ("수정안:\n" + SENTENCE, False),
    (f"`{SENTENCE}`", False), (f"> {SENTENCE}", False), (f"원문: \n{SENTENCE}", False), (f"예시:\n{SENTENCE}", False), ("이 문장은 관찰한 행동이 없고 평가어만 있어 기재 요령에 맞지 않음.", False),
    ("해당 활동의 날짜가 자료에 나타나 있지 않음.", False), ("- 발표 자료를 표로 정리하여 친구들에게 설명함.", True), ("메모에서 쓸 수 있는 장면\n- 발표 자료를 표로 정리하여 친구들에게 설명함.", False)])
def test_new_sentence_without_a_label_in_a_guide(text, found):
    assert has_plain_sentences(text) is found


def test_guide_with_a_new_sentence_is_blocked(run):  # noqa: F811
    assert run("subject-record", {"종류": "안내", "본문": SENTENCE}, memo=MEMO)[0] == 1


# ── 이름표 없는 학생 글 ──

def test_unlabelled_student_words_are_asked_not_blocked(run):  # noqa: F811
    """"나는"도 이름표도 없으면 교사의 말일 수 있다. 막지 않고 판단 칸에 까닭을 적게 한다."""
    memo = "학생A: 토론에서 발표함. 작은 실천이 마을 전체를 바꿀 수 있다는 것을 알게 되었다."
    code, out = one(run, memo, "작은 실천이 마을 전체를 바꿀 수 있다", "토론에서 작은 실천이 마을 전체를 바꿀 수 있음을 발표함.")
    assert code == 1 and "비슷한 말이 있음" in out and "그대로 옮긴" not in out, out


# ── 저장된 답변 점검 ──

def saved(run, text, *options):  # noqa: F811
    return run("subject-record", None, "--check", text, *options)


def test_later_answer_can_be_checked(tmp_path, run):  # noqa: F811
    path = tmp_path / "저장.txt"
    made = answer(run("subject-record", record(), memo=MEMO)[1])
    path.write_text(made.split("\n\n", 1)[1], encoding="utf-8")
    code, out = saved(run, str(path))
    assert code == 1 and "--later" in out
    assert saved(run, str(path), "--later")[0] == 0


def test_sentence_review_can_be_checked_as_a_guide(tmp_path, run):  # noqa: F811
    path = tmp_path / "저장.txt"
    made = answer(run("subject-record", {"종류": "안내", "본문": "글자 수: 487자 / 1453바이트\n\n원문의 성실함은 평가어만 있습니다."}, memo=MEMO)[1])
    path.write_text(made, encoding="utf-8")
    assert saved(run, str(path), "--kind", "안내")[0] == 0


# ── 2026-12-18 새 검토에서 찾은 것 ──

@pytest.mark.parametrize("line", [
    "연구소 주소: 가나로 3", "병원 주소: 다라로 7", "견학지 주소: 가나시 다라로 9", "기업 주소: 가나로 15", "농장 주소: 가나로 31", "사무소 주소: 다라로 50", "주소: 가나로 12 (행사장)",
    "장소: 가나박물관 / 주소: 가나로 12", "집은 학교와 멀어 통학로 3km를 걸어 다님", "변수의 주소는 메모리 100번지임을 그림으로 설명함", "학번 2026학년도 입학생 모임을 기획함"])
def test_address_of_a_place_is_not_private(line):
    assert private_kinds(f"학생A: {WORK}\n{line}", True) == []


@pytest.mark.parametrize("line", ["집 주소: 가나로 12", "학생A 주소: 가나로 12", "보호자 주소는 다라길 5", "거주지: 가나시 다라로 9", "집은 다라마길 34", "사는 곳: 가나동 123번지"])
def test_home_address_is_private(line):
    assert private_kinds(line, True) == ["주소"]


@pytest.mark.parametrize("line, kinds", [("철수네 집은 가나로 12번지에 있었습니다.", []), ("101동 1204호에 택배를 배달합니다.", []), ("집 주소: 가나로 12", ["주소"]), ("거주지: 가나로 12", ["주소"])])
def test_story_in_a_document_may_have_a_house(line, kinds):
    assert private_kinds(line, False) == kinds


@pytest.mark.parametrize("label, ok", [
    ("배구단", True), ("백일장", True), ("한국어", True), ("문화재", True), ("노래패", True), ("한마음", True), ("서예단", True), ("한국사 세특", True), ("고전반 활동", True),
    ("홍길동 세특", False), ("홍 길동", False), ("홍길동입니다", False), ("홍길동 수학 세특", False)])
def test_more_names_and_clubs_after_the_comma(run, label, ok):  # noqa: F811
    out = run("subject-record", record(문장=f"[학생A, {label}]\n{SENTENCE}"), memo=MEMO)[1]
    assert ("이름으로 보임" not in out) == ok, out


@pytest.mark.parametrize("memo, code", [
    (f"학생A 및 학생B는 {WORK}.", 0), (f"학생A 및\n학생B는 {WORK}.", 0), (f"학생A, 그리고 학생B는 {WORK}.", 0), (f"학생A는 질문을 적음. 학생B는 색칠함. 두 학생이 {WORK}.", 0), (f"학생A가 만든 질문으로 시작함. {WORK}", 0),
    (f"| 학생 | 관찰 |\n|---|---|\n| 학생A | 질문을 적음 |\n| 학생B | {WORK} |", 1), (f"| 학생 | 관찰 |\n|---|---|\n| 학생A | {WORK} |\n| 학생B | 질문을 적음 |", 0),
    (f"학생A\t질문을 적음\n학생B\t{WORK}", 1), (f"A: 질문을 적음\nB: {WORK}", 1), (f"A: {WORK}\nB: 질문을 적음", 0),
    (f"5/12 학생A 질문을 적음\n5/12 학생B {WORK}", 1), (f"5/12 학생B 질문을 적음\n5/12 학생A {WORK}", 0), (f"학생A가 질문을 적음\n학생B가 {WORK}", 1), (f"학생A는 질문을 적음\n학생B(5/12)는 {WORK}", 1),
    (f"학생A는 질문을 적음. 학생B도 {WORK}.", 1), (f"학생A 관찰 기록\nA: 질문을 적음\nB: {WORK}", 0), (f"학생B의 발표를 듣고 {WORK}", 0)])
def test_other_shapes_of_a_memo(run, memo, code):  # noqa: F811
    """표, 탭, 날짜가 앞에 오는 줄도 주인이 분명하면 가른다. 함께 한 일과 주인이 분명하지 않은 줄은 막지 않는다."""
    got, out = one(run, memo, WORK, f"{WORK}.")
    assert got == code, out


def test_request_for_material_passes_its_own_check(tmp_path, run):  # noqa: F811
    """도구가 만든 자료 요청을 저장해 다시 보면 통과한다. "활동지"라는 말이 들어 있어도 학생 결과물을 받은 답변은 아니다."""
    for number, skill in enumerate(("subject-record", "activity-record", "behavior-record")):
        path = tmp_path / f"{number}.txt"
        path.write_text(answer(run(skill, None, "--ask", "자료")[1]), encoding="utf-8")
        for options in ((), ("--kind", "질문")):
            code, out = run(skill, None, "--check", str(path), *options)
            assert code == 0, out


@pytest.mark.parametrize("text, found", [
    ("교외 대회 내용은 학생부에 쓸 수 없어서 이 부분은 빼야 함.", False), ("'열심히'는 평가어이므로 관찰한 행동으로 바꿔야 함.", False), ("활동한 날짜와 맡은 역할을 선생님이 더 알려 주는 것이 필요함.", False),
    (f"- 학생A: {SENTENCE}", True), (f"1. 학생A: {SENTENCE}", True), (f"1. [학생A] {SENTENCE}", True), (f"| 학생 | 문장 |\n|---|---|\n| 학생A | {SENTENCE} |", True),
    (f"| 학생 | 원문 | 수정안 |\n|---|---|---|\n| 학생A | 성실함 | {SENTENCE} |", False), ("- 학생A: 활동한 날짜가 자료에 나타나 있지 않음.", False)])
def test_new_sentences_in_lists_and_tables_of_a_guide(text, found):
    assert (has_plain_sentences(text) or has_new_sentences(text)) is found


# ── 2026-12-18 새 검토(r48 둘째) ──

@pytest.mark.parametrize("line, kind", [
    ("집주소: 가나로 12", "주소"), ("현주소: 가나로 12", "주소"), ("자택주소: 가나로 12", "주소"), ("학생A네 주소: 가나로 12", "주소"), ("주소 가나로 12", "주소"), ("주소 - 가나로 12", "주소"),
    ("학생A 집 주소: 가나로 12 (박물관 근처)", "주소"), ("학생A 주소: 가나로 12, 체험학습 신청서에 적음", "주소"), ("가나아파트 12동 304호", "주소"), ("가나아파트 103-1204", "주소"),
    ("학번 20315 개인 탐구 보고서 제출", "학번"), ("학번(20315)", "학번"), ("학번 - 20315", "학번"), ("학번=20315", "학번"), ("학생학번 20315", "학번"),
    ("생년월일(2010.03.05)", "생년월일"), ("생년월일 - 2010.03.05", "생년월일"), ("출생: 2010.03.05", "생년월일"), ("2010.03.05 출생", "생년월일"), ("생일: 3월 5일", "생년월일"),
    ("0212345678", "전화번호"), ("010/1234/5678", "전화번호"), ("010_1234_5678", "전화번호")])
def test_more_shapes_of_private_data_in_records(line, kind):
    assert private_kinds(line, True) == [kind]


@pytest.mark.parametrize("line", ["5/12 과학관 견학\n- 주소: 가나로 12", "견학 장소\n주소: 가나로 12", "학번 4자리를 적음", "3동 201호 교실", "커밋 6114cd0212345678abc"])
def test_place_in_the_line_before_and_other_numbers_are_not_private(line):
    assert private_kinds(f"학생A: {WORK}\n{line}", True) == []


@pytest.mark.parametrize("line, kinds", [("철수의 생일은 3월 5일이다", []), ("세종대왕 생년월일 1397.05.15", [])])
def test_birthday_in_a_story_is_not_private(line, kinds):
    assert private_kinds(line, False) == kinds


@pytest.mark.parametrize("other", [
    f"학생B:\n{WORK}", f"학생B - {WORK}", f"(학생B) {WORK}", f"## 학생B\n{WORK}", f"학생B의 활동: {WORK}", f"학생B → {WORK}", f"[학생B] {WORK}", f"학생B {WORK}", f"▶ 학생B: {WORK}"])
def test_more_shapes_of_another_students_line(run, other):  # noqa: F811
    got, out = one(run, f"학생A: 질문을 적어 발표함.\n{other}", WORK, f"{WORK}.")
    assert got == 1 and "다른 학생" in out, out


@pytest.mark.parametrize("text, found", [
    ("메모를 바탕으로 쓴 문장입니다.\n\n1. 발표 자료를 표로 정리하여 친구들에게 설명함.", True), ("발표 자료를 표로 정리하여 친구들에게 설명함. 수학적 탐구 능력이 뛰어남.", True),
    ("시를 읽고 비유 표현을 찾아 그 효과를 친구들에게 설명함.", True), ("| 번호 | 문장 |\n|---|---|\n| 1 | 발표 자료를 표로 정리하여 친구들에게 설명함. |", True),
    ("- 체육 시간: 친구에게 (어떤 도움)을 자주 줌", False), ("어색한 표현을 바꿈.", False)])
def test_more_new_sentences_in_a_guide(text, found):
    assert has_plain_sentences(text) is found


@pytest.mark.parametrize("label, ok", [
    ("수학 세특, 홍길동", False), ("수학 세특 홍길동", False), ("하은지", False), ("진서연", False), ("남궁민수", False),
    ("진로활동", True), ("자율활동", True), ("정보 세특", True), ("방송반 동아리", True), ("수학 세특 2학기 몫", True)])
def test_names_after_the_record_word_and_more_family_names(run, label, ok):  # noqa: F811
    out = run("subject-record", record(문장=f"[학생A, {label}]\n{SENTENCE}"), memo=MEMO)[1]
    assert ("이름으로 보임" not in out) == ok, out


def test_big_memo_ends_soon(run):  # noqa: F811
    memo = MEMO + "".join(f"\n학생{chr(66 + number % 20)}: {number}번째 날 발표 자료를 정리하고 모둠 친구들에게 설명하며 질문에 답함." for number in range(3000))
    start = time.time()
    run("subject-record", record(), memo=memo)
    assert time.time() - start < 10



# ── 2026-12-18 셋째 학생부·개인정보 검토 ──

@pytest.mark.parametrize("text", [
    "설문 결과를 집계하여 그래프로 3가지 유형을 정리함.", "집중하여 실험 활동 3회를 반복함.", "집필한 소설의 줄거리를 그림으로 4컷 만화로 표현함.",
    "집에서 기른 강낭콩을 관찰일지로 3주 동안 기록함.", "집에서도 탐구 활동 3가지를 더 해 봄.", "자택 학습 기간에 온라인으로 5편의 글을 읽음.",
    "집 근처 공원에서 봉사 활동 2회 참여함.", "아파트 3동 높이를 삼각비로 구함.", "세종대왕 생일 5월 15일을 스승의 날과 연결지어 발표함."])
def test_words_that_start_like_home_or_a_birthday_of_a_person_in_history_are_not_private(text):
    assert private_kinds(text, True) == []


@pytest.mark.parametrize("text, kind", [
    ("010ㅡ1234ㅡ5678", "전화번호"), ("010·1234·5678", "전화번호"), ("생년월일 2010 03 05", "생년월일"), ("태어난 날 2010.03.05", "생년월일"),
    ("2010년 3월 5일에 태어남", "생년월일"), ("생일 03.05", "생년월일"), ("생일은 3/5", "생년월일"), ("학생A 생일: 3월 5일", "생년월일"),
    ("학생A 거주: 가나로 12", "주소"), ("학생A의 집 주소는 서울특별시 가나구 다라로 12", "주소"), ("집은 가나시 다라로 12번지", "주소")])
def test_more_labelled_private_data(text, kind):
    assert private_kinds(text, True) == [kind]


def test_private_note_names_the_place_but_not_the_value(run):  # noqa: F811
    out = run("subject-record", record(), memo=MEMO + "\n학생A 보호자 연락처 010-1234-5678")[1]
    assert "메모 2째 줄" in out and "1234" not in out, out


@pytest.mark.parametrize("memo", [f"학생A: 질문을 적어 발표함.\n학생B: {WORK} (학생A도 참여)", f"학생A: 질문을 적어 발표함.\n학생B: {WORK}, 학생A도 도움"])
def test_work_done_together_with_this_student_passes(run, memo):  # noqa: F811
    code, out = one(run, memo, WORK, f"{WORK}.")
    assert code == 0, out


@pytest.mark.parametrize("other", [f"B 학생: {WORK}", f"B학생은 {WORK}", f"학생B, {WORK}", f"학생B의 경우 {WORK}", f"학생B: 학생C와 두 명이 {WORK}", f"학생B: 모두 앞에서 {WORK}"])
def test_still_more_shapes_of_another_students_line(run, other):  # noqa: F811
    code, out = one(run, f"학생A: 질문을 적어 발표함.\n{other}", WORK, f"{WORK}.")
    assert code == 1 and "다른 학생" in out, out


def test_table_with_a_number_column_names_the_student(run):  # noqa: F811
    memo = f"| 번호 | 학생 | 관찰 |\n|---|---|---|\n| 1 | 학생A | 질문을 적어 발표함 |\n| 2 | 학생B | {WORK} |"
    assert one(run, memo, WORK, f"{WORK}.")[0] == 1


def test_one_row_for_three_students_must_be_split(run):  # noqa: F811
    memo = f"학생A: 실험 결과를 그래프로 그려 발표함.\n학생B: {WORK}.\n학생C: 질문을 적어 모둠에 나눔."
    text = f"[학생A, 과학 세특]\n{WORK}.\n\n[학생B, 과학 세특]\n실험 결과를 그래프로 그려 발표함.\n\n[학생C, 과학 세특]\n질문을 적어 모둠에 나눔."
    table = f"| 학생 | 문장 | 근거 자료 | 확인 방식 |\n|---|---|---|---|\n| 학생A, 학생B, 학생C | 1 | 교사 메모({WORK}, 실험 결과를 그래프로 그려 발표함, 질문을 적어 모둠에 나눔) | 교사 관찰 |"
    code, out = run("subject-record", record(문장=text, **{"근거 표": table}), memo=memo)
    assert code == 1 and "학생마다 한 줄로" in out, out


def test_work_of_another_student_with_one_shared_word_is_blocked(run):  # noqa: F811
    memo = "학생A: 토론에서 질문을 적어 발표함.\n학생B: 토론 자료를 표로 정리하고 반박 근거를 세 가지 찾음."
    code, out = one(run, memo, "토론에서 질문을 적어 발표함", "토론 자료를 표로 정리하고 반박 근거를 찾음.")
    assert code == 1 and "다른 학생의 메모에만" in out, out


def test_sentence_without_material_is_asked_in_the_checks(run):  # noqa: F811
    table = TABLE + "\n| 3 | (자료 없음) | [확인 필요] |"
    text = f"[학생A, 수학 세특]\n{SENTENCE} 지역 하천의 수질을 조사하여 보고서를 작성함."
    assert run("subject-record", record(문장=text, **{"근거 표": table}), memo=MEMO)[0] == 1
    code, out = run("subject-record", record(문장=text, **{"근거 표": table, "확인 필요": "- 3번째 문장의 근거 자료를 알려 주세요."}), memo=MEMO)
    assert "자료가 없는 문장" not in out, out


@pytest.mark.parametrize("text", [
    "시를 읽고 문장 구조를 분석하여 비유 표현의 효과를 친구들에게 설명함.", "학급 규정을 만드는 회의에서 의견을 정리하여 발표함.", "한글 글자의 짜임을 탐구하여 모둠원에게 설명함.",
    "발표 자료를 표로 정리하여\n친구들에게 설명함.", "**발표 자료를 표로 정리하여 친구들에게 설명함.**", "(발표 자료를 표로 정리하여 친구들에게 설명함.)",
    "가. 발표 자료를 표로 정리하여 친구들에게 설명함.", "발표 자료를 표로 정리하여 친구들에게 설명함. 수업에 늘 관심이 있음."])
def test_still_more_new_sentences_in_a_guide(text):
    assert has_plain_sentences(text)


@pytest.mark.parametrize("text", ["- 문장 끝을 '함'으로 맞춤.", "두 번째 문장을 짧게 줄임.", "기재 규정에 맞게 고칠 곳 없음.", "- 글자 수를 줄여 500자 안으로 맞춤."])
def test_notes_about_checking_are_not_new_sentences(text):
    assert not has_plain_sentences(text)


@pytest.mark.parametrize("body", [f"[학생A]\n메모에 적힌 대로 {SENTENCE}", SENTENCE])
def test_new_sentences_under_cannot_write_are_blocked(run, body):  # noqa: F811
    assert run("subject-record", {"종류": "문장 못 씀", "받은 자료": "교사 메모", "본문": body}, memo=MEMO)[0] == 1


def test_reason_for_cannot_write_passes(run):  # noqa: F811
    code, out = run("subject-record", {"종류": "문장 못 씀", "받은 자료": "교사 메모", "본문": "[학생A]\n메모에 쓸 수 있는 장면이 하나뿐임."}, memo=MEMO)
    assert code == 0, out


@pytest.mark.parametrize("told", ["6. 5.", "26.6.5"])
def test_short_dates_of_the_memo_are_read(run, told):  # noqa: F811
    memo = f"2026학년도\n학생A: {told} 과학관 견학에서 전시 해설을 메모하여 발표함"
    text = "2026.06.05. 과학관 견학에서 전시 해설을 메모하여 발표함."
    code, out = one(run, memo, "과학관 견학에서 전시 해설을 메모하여 발표함", text)
    assert code == 0, out


@pytest.mark.parametrize("label", ["손글씨", "송곳니"])
def test_common_words_are_not_names(run, label):  # noqa: F811
    out = run("subject-record", record(문장=f"[학생A, {label}]\n{SENTENCE}"), memo=MEMO)[1]
    assert "이름으로 보임" not in out, out


# ── 바72: 행특 뺀 내용의 수상 표기는 수상·입상·상 이름·등수가 있을 때만 본다 (main 결정 2026-12-18) ──

@pytest.mark.parametrize("item, blocked", [
    ("- 대회 참가: 대회 참가 내용은 행특에 쓸 수 없어 뺐습니다.", False), ("- 대회 참가 사실: 쓸 수 없음", False), ("- 수상 실적: 쓸 수 없음", False),
    ("- 교내 대회 수상: 쓸 수 없음", True), ("- 과학 경시대회 금상: 쓸 수 없음", True), ("- 대회 2등: 쓸 수 없음", True), ("- 토론대회 입상: 쓸 수 없음", True)])
def test_award_rule_needs_an_award_word(item, blocked):
    from answer_rules import _award_detail
    assert _award_detail(["**뺀 내용**", item]) == blocked

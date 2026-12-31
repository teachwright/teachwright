"""뼈대 칸 (answer_scene.py). 메모와 문장은 시험용으로 지었거나 새 학생 71, 74, 78의 가상 메모다."""
from __future__ import annotations

import pytest

from answer_evidence import Entry
from answer_scene import Cell, fits_kind, health_reason, lost_reason, read_lines, scene_problems, shown_lines
from record_lint import lint

pytestmark = pytest.mark.scene_required
DICE = """- 학생이 "나열하면 자꾸 빠져요. 몇 개를 빠뜨렸는지도 모르겠어요"라고 함.
- 처음엔 36가지를 표로 다 써 보라고 권함. 12분쯤 걸렸고 두 번 틀림.
- 학생이 스스로 "7보다 작은 경우를 빼면 되지 않나요?" 하고 꺼냄.
- 같은 유형 4문제 중 3문제 맞힘.
- 중간고사 81점."""
GOOD = "경우를 나열하면 빠지는 것이 생긴다고 질문함. 교사의 안내에 따라 36가지를 표로 써 본 뒤 7보다 작은 경우를 빼면 되는지 스스로 질문함. 같은 유형 4문제 중 3문제를 해결함."
ROWS = ["막힘 | 나열하면 자꾸 빠져요 | 학생 | 1", "판단 | 7보다 작은 경우를 빼면 되지 않나요? | 학생 | 2",
        "한 일 | 36가지를 표로 다 써 보라고 권함 | 교사 | 2", "결과 | 같은 유형 4문제 중 3문제 맞힘 | 학생 | 3"]


def told(rows, text=GOOD, memo=DICE, checks=("없음",), dropped=()):
    body = "| 칸 | 메모 구절 | 누가 | 쓴 곳 |\n|---|---|---|---|\n" + "\n".join(f"| {row} |" for row in rows)
    return "\n".join(scene_problems(body, [Entry("학생A", False, text)], memo, list(checks), list(dropped), {}))


def test_filled_cells_that_are_written_pass():
    assert told(ROWS) == ""


def test_the_section_is_required():
    assert "뼈대" in scene_problems("", [Entry("학생A", False, GOOD)], DICE, [], [], {})[0]


def test_a_filled_cell_missing_from_its_sentence_is_blocked():
    assert "1번째 문장에 없음" in told(ROWS, GOOD.replace("경우를 나열하면 빠지는 것이 생긴다고", "확률을 구하는 방법을"))


@pytest.mark.parametrize(("place", "passes"), [("뺌: 부족한 모습", False), ("뺌: 학생에게 해가 되는 내용", False), ("뺌: 성적", False)])
def test_a_reason_cannot_be_dropped_by_calling_it_a_lack(place, passes):
    assert (told([f"막힘 | 나열하면 자꾸 빠져요 | 학생 | {place}", *ROWS[1:]]) == "") is passes


def test_what_may_not_be_recorded_can_be_dropped():
    assert told([*ROWS, "결과 | 중간고사 81점 | 학생 | 뺌: 성적"]) == ""


def test_a_phrase_must_come_from_the_memo_and_blanks_may_stay():
    assert "메모에 없음" in told([*ROWS, "결과 | 자신감이 붙음 | 학생 | 3"])
    memo = "- 학급 화분에 물을 주고 물 준 날을 표에 적음."
    assert told(["막힘 | 없음 | | ", "한 일 | 물 준 날을 표에 적음 | 학생 | 1"], "학급 화분에 물을 주고 물 준 날을 표에 기록함.", memo) == ""


def test_an_obstacle_in_the_memo_cannot_be_called_none():
    assert "막히거나 궁금했던 대목" in told(["막힘 | 없음 | | ", *ROWS[1:]])


def test_what_the_teacher_said_is_not_the_students_deed():
    """'~했더니'의 임자는 메모를 쓴 교사다 (새 학생 78)."""
    memo = '- 발표 전 연습에서 "네가 먼저 해 볼래?" 했더니 망설이다가 하겠다고 함. 끝까지 해냄.'
    wrong = "발표 전 연습에서는 친구에게 먼저 해 보겠느냐고 물어 친구가 연습을 끝까지 마침."
    assert "교사가 한 말" in told(["한 일 | 네가 먼저 해 볼래? | 학생 | 1"], wrong, memo)
    assert "스스로 한 일처럼" in told(["한 일 | 발표 전 연습에서 | 학생 | 1"], wrong, memo)
    right = "발표 전 연습에서 먼저 해 보라는 교사의 권유에 연습을 끝까지 마침."
    assert told(["한 일 | 발표 전 연습에서 | 학생 | 1", "결과 | 끝까지 해냄 | 학생 | 1"], right, memo) == ""


def test_teachers_suggestion_is_marked():
    assert "스스로 한 일처럼" in told(ROWS, GOOD.replace("교사의 안내에 따라 ", ""))


def test_unknown_doer_is_asked_not_written():
    memo = "- 아침마다 교문에서 인사함. 친구들과 이야기하다 인사 문구를 새로 정함."
    text = "아침마다 교문에서 인사함."
    rows = ["한 일 | 아침마다 교문에서 인사함 | 학생 | 1"]
    ask = ["인사 문구는 누가 정했나요?"]
    assert told([*rows, "판단 | 인사 문구를 새로 정함 | 모름 | 물음 1, 문장 1"], text, memo, ask) == ""
    assert "모르므로" in told([*rows, "판단 | 인사 문구를 새로 정함 | 모름 | 1"], "인사 문구를 새로 정하고 " + text, memo)


@pytest.mark.parametrize(("ask", "rows", "problem"), [
    ("이 밖에 다른 자리에서 본 장면이 있나요?", [], "다른 장면"),
    ("답한 문제는 어떤 내용이었나요?", [], "어느 빈칸"),
    ("표를 몇 줄로 나누었나요?", ["한 일 | 없음 | | 물음 1, 문장 2"], ""),
    ("표를 몇 줄로 나누었나요?", ["한 일 | 없음 | | 물음 1, 문장 9"], "맞는 물음이나 문장이 없음"),
    ("이 활동을 수업에서 했는지 확인해 주세요.", [], ""),
])
def test_questions_come_only_from_blanks(ask, rows, problem):
    found = told([*ROWS, *rows], checks=[ask])
    assert problem in found if problem else found == ""


def test_students_are_read_by_their_label():
    body = "[학생B]\n| 한 일 | 물 준 날을 표에 적음 | 학생 | 1 |\n[학생A]\n| 한 일 | 책장을 번호순으로 정리함 | 학생 | 1 |"
    entries = [Entry("학생A", False, "책장을 번호순으로 정리함."), Entry("학생B", False, "물 준 날을 표에 기록함.")]
    assert scene_problems(body, entries, "학생A: 책장을 번호순으로 정리함\n학생B: 물 준 날을 표에 적음", ["없음"], [], {}) == []


@pytest.mark.parametrize(("phrase", "kind", "fits"), [
    ("교구 보관함 열쇠가 안 보여서 교무실에서 찾음", "다른 장면", True),
    ("세 번 봐도 원인을 못 찾음", "다른 장면", False),
    ("세 번 봐도 원인을 못 찾음", "문장에 풀어 씀", False),
    ("짝이 숙제를 못 해 와서", "다른 학생의 사정", True),
    ("1학기 지각 6회", "학생에게 해가 되는 내용", True),
    ("공책 글씨가 엉망임", "학생에게 해가 되는 내용", True),
    ("전압 설명 대신", "교사의 일", True),
    ("값이 자꾸 튀어서", "학생에게 해가 되는 내용", False),
    ("줄 길이를 줄임", "부족한 모습", False),
    ("책갈피 색을 학년마다 달리하자고 제안함", "문장에 풀어 씀", False),
    ("식이 틀린 까닭을 찾아 부호를 고침", "학생에게 해가 되는 내용", False),
    ("친구에게 풀이 순서를 그림으로 설명함", "다른 학생의 사정", False),
    ("말이 느린 친구 차례를 먼저 챙겨 줌", "다른 학생의 사정", True),
    ("짝수와 홀수로 나누어 셈", "다른 학생의 사정", False),
    ("시험관에 물을 넣음", "성적", False),
    ("약을 조사해 표로 정리함", "개인 사정", False),
    ("욕조 모형을 만듦", "학생에게 해가 되는 내용", False),
    ("안내문을 만들어 붙임", "교사의 일", False),
    ("선생님이 독후감 양식 나눠 주심", "교사의 일", True),
])
def test_kinds_must_match_the_phrase(phrase, kind, fits):
    assert fits_kind(phrase, kind, "버튼을 눌러도 숫자가 바뀌지 않는 원인을 추적함.") is fits


def test_only_a_few_side_lines_are_shown():
    memo = "\n".join(f"곁가지 {number}번째 일" for number in range(5)) + "\n짝이 아파서 대신 발표함"
    rows, wrong = read_lines([*(f"곁가지 {number}번째 일: 다른 장면" for number in range(5)), "짝이 아파서 대신 발표함: 다른 학생의 사정", "메모에 없는 말: 다른 장면"], memo, [(memo, "")])
    assert wrong == ["메모에 없는 말"]
    assert len(shown_lines(rows)) == 3 and "짝" not in "".join(shown_lines(rows))


def test_a_blurred_obstacle_is_still_missing():
    """낱말만 남기고 무엇이 막혔는지는 지운 글 (되짚기 71)."""
    assert "1번째 문장에 없음" in told(ROWS, GOOD.replace("경우를 나열하면 빠지는 것이 생긴다고", "경우를 나열하는 방법에 대해"))


def test_unknown_deed_is_not_confused_with_a_shared_noun():
    memo = "- 짝과 같이 버튼 이벤트를 하나씩 보며 디버깅함.\n- 값이 어디서 바뀌는지 보면 되겠다고 말함."
    rows = ["판단 | 값이 어디서 바뀌는지 보면 되겠다고 말함 | 학생 | 1", "한 일 | 버튼 이벤트를 하나씩 보며 디버깅함 | 모름 | 물음 1, 문장 1"]
    assert told(rows, "버튼을 누를 때 값이 어디서 바뀌는지 보면 되겠다고 말함.", memo, ["이벤트를 하나씩 확인한 것은 누구인가요?"]) == ""


def test_feeling_is_a_kind_of_its_own():
    assert fits_kind("처음부터 다시 짤 뻔했어요라고 웃으며 말함", "소감이나 다짐")
    assert not fits_kind("값이 어디서 바뀌는지 보면 되겠다", "소감이나 다짐")
    assert "다른 장면" in told(ROWS, checks=["그 말을 들은 뒤 학생이 한 일이 있었나요?"])


@pytest.mark.parametrize(("memo", "text", "blocked"), [
    ("- 36가지를 표로 써 보라고 권하니 학생이 12분 걸려 표를 완성함.", "36가지를 표로 써 보기로 하고 12분 걸려 표를 완성함.", True),
    ("- 모둠원에게 역할을 나누어 맡자고 권함.", "모둠원에게 역할을 나누어 맡자고 권함.", False),
    ('- 학생이 짝에게 "같이 재 볼래?" 물었더니 짝이 좋다고 함.', "짝에게 길이를 같이 재자고 제안함.", False),
])
def test_who_suggested_is_read_from_the_memo(memo, text, blocked):
    phrase = memo[2:].rstrip(".").split(" 물었더니")[0].replace('"', "")
    assert ("교사가 권하거나" in told([f"한 일 | {phrase} | 학생 | 1"], text, memo)) is blocked


def test_rows_under_an_unknown_student_are_told():
    body = "| 한 일 | 책장을 번호순으로 정리함 | 학생 | 1 |\n[학생C]\n| 판단 | 큰 글씨로 바꿈 | 학생 | 1 |\n설명 글"
    found = "".join(scene_problems(body, [Entry("학생A", False, "책장을 번호순으로 정리함.")], "- 책장을 번호순으로 정리함\n- 큰 글씨로 바꿈", ["없음"], [], {}))
    assert "[학생C]; 설명 글" in found


@pytest.mark.parametrize("shape", ["**[학생{}]**", "[학생{}]:", "### 학생{}"])
def test_other_shapes_of_the_head_are_read(shape):
    entries = [Entry("학생A", False, "책장을 번호순으로 정리함."), Entry("학생B", False, "물 준 날을 표에 기록함.")]
    body = f"{shape.format('A')}\n| 한 일 | 책장을 번호순으로 정리함 | 학생 | 1 |\n{shape.format('B')}\n| 한 일 | 물 준 날을 표에 적음 | 학생 | 1 |"
    assert scene_problems(body, entries, "학생A: 책장을 번호순으로 정리함\n학생B: 물 준 날을 표에 적음", ["없음"], [], {}) == []


def test_a_side_line_is_compared_with_its_own_student():
    own = "온도 센서가 자꾸 꺼져서 건전지를 교체함"
    students = [(own, "잎의 수를 표에 기록함."), ("센서 값을 비교함", "온도 센서의 값을 비교함.")]
    assert read_lines([f"{own}: 다른 장면"], own, students)[1] == []


@pytest.mark.parametrize(("phrase", "text", "lost"), [
    ("시간이 모자라서 게시판 한 칸으로 줄임", "꾸미려던 계획을 시간에 맞추어 게시판 한 칸으로 줄임.", "시간이 모자라서"),
    ("시간이 모자라서 게시판 한 칸으로 줄임", "시간이 모자라자 꾸미려던 곳을 게시판 한 칸으로 줄임.", ""),
    ("뒤에서 안 보인다고 해서 글씨를 키움", "뒤에서 보이지 않는다는 말을 듣고 글씨를 키움.", ""),
    ("값이 튀어서 세 번씩 잼", "값이 고르지 않아 세 번씩 측정함.", ""),
    ("팔 아파서 25개씩으로 나눔", "25개씩 나누어 던짐.", ""),
    ("표를 다시 정리하자고 함", "표를 다시 정리하자고 제안함.", ""),
])
def test_a_reason_is_not_smoothed_over(phrase, text, lost):
    assert lost_reason(phrase, text) == lost


UNSURE = "- 연습 기록표를 만들어 날마다 적음.\n- 기록표 정리는 누가 했는지 잘 모르겠다고 함."


def test_what_the_teacher_does_not_know_is_not_asked_again():
    rows = ["한 일 | 연습 기록표를 만들어 날마다 적음 | 학생 | 1"]
    text = "연습 기록표를 만들어 날마다 기록함."
    assert told(rows, text, UNSURE) == ""
    assert "되묻지 않고" in told([*rows, "한 일 | 기록표 정리는 누가 했는지 | 모름 | 물음 1, 문장 1"], text, UNSURE, ["기록표는 누가 정리했나요?"])
    assert "모른다고 교사가 적은 일인데" in told(rows, text + " 기록표를 정리함.", UNSURE)


def test_a_line_without_a_subject_is_this_students():
    memo = "- 카드에 없는 직업 두 개를 찾아 추가함."
    assert "'학생'으로 적고" in told(["한 일 | 카드에 없는 직업 두 개를 찾아 추가함 | 모름 | 물음 1, 문장 1"], "직업 카드를 분류함.", memo, ["직업은 누가 추가했나요?"])
    after = "- 선생님이 양식을 나눠 주심. 이번에는 질문 칸을 추가함."
    assert "'학생'으로 적고" not in told(["한 일 | 이번에는 질문 칸을 추가함 | 모름 | 물음 1, 문장 1"], "독후감을 씀.", after, ["질문 칸은 누가 추가했나요?"])


def test_the_stock_phrase_is_used_once():
    text = "교사의 안내에 따라 표를 만듦. 교사의 권유에 따라 영상을 찍음."
    assert "2번 나옴" in told(["한 일 | 표를 만듦 | 학생 | 1"], text, "- 표를 만듦")


def test_a_health_reason_is_told_without_the_detail():
    assert "건강에 관한" in health_reason([("팔 아파서", "개인 사정")], [])[0]
    assert health_reason([], [[Cell("막힘", "손목을 다쳐서 왼손으로 그림", "학생", "1")]])
    assert health_reason([("병원 견학 안내문을 읽음", "다른 장면")], []) == []


@pytest.mark.parametrize(("text", "blocked"), [
    ("학부모 공개수업에서 만든 지도를 설명함.", False), ("상담 주간 안내문을 게시판에 붙임.", False), ("학부모 상담 날짜를 친구들에게 알림.", False),
    ("상담에서 말한 대로 계획표를 만듦.", True), ("학부모의 직업을 조사함.", True), ("부모의 권유로 책을 읽음.", True),
])
def test_school_notices_are_not_private(text, blocked):
    assert any(issue["code"] == "prohibited" for issue in lint(text)) is blocked


def test_private_side_lines_are_not_shown_whatever_kind_was_chosen():
    """'다른 장면'으로 적은 친구의 전학이 뺀 내용에 그대로 실렸다 (Codex 코드 리뷰, 2026-12-30)."""
    assert shown_lines([("친구가 전학을 준비함", "다른 장면"), ("책장을 정리함", "다른 장면")]) == ['메모의 "책장을 정리함": 중심 장면과 이어지지 않아 뺌']


@pytest.mark.parametrize(("memo", "row", "text", "problem"), [
    ("- 학생이 요청해서 교사가 자료를 표로 정리하라고 권함.", "한 일 | 자료를 표로 정리하라고 권함 | 학생 | 1", "자료를 표로 정리하는 방법을 스스로 제안함.", "교사가 권하거나"),
    ("- 친구가 발표를 권하자 자료를 정리해 발표함.", "한 일 | 자료를 정리해 발표함 | 학생 | 1", "친구가 발표를 권하자 자료를 정리해 발표함.", ""),
    ("- 모둠이 자료를 표로 정리함.", "한 일 | 모둠이 자료를 표로 정리함 | 모둠 | 1", "자료를 스스로 표로 정리함.", "모둠이 함께"),
    ("- 모둠이 자료를 표로 정리함.", "한 일 | 모둠이 자료를 표로 정리함 | 모둠 | 1", "모둠에서 자료를 표로 정리함.", ""),
])
def test_who_did_it_is_kept(memo, row, text, problem):
    found = told([row], text, memo)
    assert problem in found if problem else found == ""


SANDWICH = "- 만든 것은 두부 샌드위치. 고른 근거는 달걀보다 칼로리가 낮은 점\n- 달걀이 모자라서 두부로 바꿈. 두부 쓰자고 한 사람이 기록에 없음"
WHY_TOFU = ["판단 | 달걀보다 칼로리가 낮은 점 | 학생 | 1"]


@pytest.mark.parametrize(("text", "checks", "problem"), [
    ("달걀이 모자라 두부로 바꾸고 달걀보다 칼로리가 낮은 점을 근거로 듦.", ["없음"], "누가 했는지 모른다고"),
    ("달걀이 모자라 두부를 쓴 샌드위치 실습에서 두부가 달걀보다 칼로리가 낮은 점을 근거로 듦.", ["없음"], ""),
    ("두부 샌드위치를 만들고 두부가 달걀보다 칼로리가 낮은 점을 근거로 듦.", ["두부로 바꾸자고 한 사람이 이 학생인가요?"], "되묻지 않고"),
])
def test_what_the_teacher_does_not_know_is_neither_written_nor_asked(text, checks, problem):
    """"기록에 없음"이라고 적은 일을 이 학생의 결정으로 쓰고 다시 물었다 (새 학생 93)."""
    found = told(WHY_TOFU, text, SANDWICH, checks)
    assert problem in found if problem else "모른다고" not in found


def test_an_illness_is_named_nowhere():
    """독감을 건강 낱말로 알아보지 못해 뺀 내용에 그대로 실렸다 (새 학생 98)."""
    line = "독감 때문에 이틀 빠졌다가 돌아와서, 몸이 나을 때까지 발표 순서를 뒤로 미뤘음"
    good, wrong = read_lines([f"{line}: 개인 사정"], f"- {line}", [(f"- {line}", "발표를 준비함.")])
    assert not wrong and shown_lines(good) == [] and shown_lines([(line, "다른 장면")]) == []
    assert "독감" not in "".join(health_reason(good, []))


def test_a_cold_reaction_stays_as_the_reason():
    """"반응이 싸늘했음"이 "반응을 살피고"로 흐려졌다 (새 학생 94)."""
    memo = '- 식당 앞에서 지나가는 학생 반응이 싸늘했음\n- 포스터 문구를 새로 바꿈'
    row = ["막힘 | 지나가는 학생 반응이 싸늘했음 | 학생 | 1"]
    assert "1번째 문장에 없음" in told(row, "지나가는 학생의 반응을 살피고 포스터 문구를 새로 바꿈.", memo)
    assert told(row, "지나가는 학생의 반응이 적자 포스터 문구를 새로 바꿈.", memo) == ""


def test_a_line_the_teacher_left_open_needs_no_kind_and_is_not_listed():
    """'칠판 정리는 누가 했는지 메모에 없음'이 갈래 때문에 막히고 뺀 내용에 실렸다 (새 학생 98)."""
    line = "칠판 정리는 누가 했는지 메모에 없음"
    good, wrong = read_lines([f"{line}: 다른 장면", f"{line}: 다른 학생의 사정"], f"- {line}", [(f"- {line}", "질문함.")])
    assert not wrong and shown_lines(good) == []

"""파일의 빈칸을 "자리 아님"으로 빼는 까닭 (2026-12-18). 학생이 채우는 칸은 뺄 수 있고, 아직 정하지 않은 칸은 뺄 수 없다."""

import pytest

from test_make_answer import run  # noqa: F401  (run은 pytest 도구)

PAGE = "<p>모둠 점수: ○점</p>"


def excused(run, tmp_path, reason, page=PAGE):  # noqa: F811
    (tmp_path / "학습지.html").write_text(page, encoding="utf-8")
    return run("worksheet", {"종류": "결과", "본문": "- `학습지.html`: 학습지", "자리 아님": f"1: {reason}"}, "--files", tmp_path / "학습지.html")


@pytest.mark.parametrize("reason", [
    "학생이 물음에 답을 적는 빈칸입니다", "친구에게 질문한 결과를 적는 빈칸입니다", "친구에게 물어 보고 적는 빈칸입니다", "교사가 채우는 칸이 아니라 학생이 직접 적는 빈칸입니다",
    "활동을 마친 나중에 점수를 적는 빈칸입니다", "학생이 자기 학교 이름을 적는 빈칸입니다", "학생이 놀이 점수를 적는 빈칸입니다", "맞으면 ○를 표시하는 보기 글입니다"])
def test_blank_for_students_may_be_left_out(run, tmp_path, reason):  # noqa: F811
    code, out = excused(run, tmp_path, reason)
    assert code == 0, out


@pytest.mark.parametrize("reason", ["위 점수 질문에서 물음", "아직 정하지 않아 나중에 정함", "교사가 나중에 정할 점수입니다", "학교 규정을 몰라 미정입니다", "선생님이 확인해 주실 값입니다"])
def test_blank_that_is_not_settled_stays_in_the_list(run, tmp_path, reason):  # noqa: F811
    code, out = excused(run, tmp_path, reason)
    assert code == 1 and "채울 칸" in out, out


def test_marked_cell_is_never_left_out(run, tmp_path):  # noqa: F811
    code, out = excused(run, tmp_path, "학생이 물음에 답을 적는 빈칸입니다", "<table><tr><td>미제출</td><td>[확인 필요]</td></tr></table>")
    assert code == 1 and "자리 1" in out, out


@pytest.mark.parametrize("cell", ["총점 ○점", "미참여 학생 기본점수 ○점", "장기결석 학생 ○점", "제출일 ○월 ○일", "학교 이름 ○○중학교"])
def test_value_of_the_teacher_is_never_an_example(run, tmp_path, cell):  # noqa: F811
    code, out = excused(run, tmp_path, "양식에 원래 있는 글자입니다", f"<p>{cell}</p>")
    assert code == 1 and "교사가 정할 값" in out, out
    code, out = excused(run, tmp_path, "예시로 둔 빈 동그라미", f"<p>{cell}</p>")
    assert code == 1 and "교사가 정할 값" in out, out


def test_two_values_in_one_paragraph_are_two_places(run, tmp_path):  # noqa: F811
    (tmp_path / "학습지.html").write_text("<p>평가 안내: 총점 ○점, 제출 기한 ○월 ○일</p>", encoding="utf-8")
    code, out = run("worksheet", {"종류": "결과", "본문": "- `학습지.html`: 학습지", "확인 필요": "- 총점 (자리 1)"}, "--files", tmp_path / "학습지.html")
    assert code == 1 and "자리 2: 제출 기한" in out, out


@pytest.mark.parametrize("page", ["<p>담당: ○○○ 선생님</p>", "<p>○○ 선생님께 제출</p>"])
def test_name_of_the_teacher_is_a_place(run, tmp_path, page):  # noqa: F811
    (tmp_path / "학습지.html").write_text(page, encoding="utf-8")
    code, out = run("worksheet", {"종류": "결과", "본문": "- `학습지.html`: 학습지"}, "--files", tmp_path / "학습지.html")
    assert code == 1 and "교사 이름" in out, out


def test_range_for_students_does_not_hide_a_value(run, tmp_path):  # noqa: F811
    page = "<p>이름: ○○○ 학생 ○점</p><p>모둠 ○점</p><p>총점 ○점</p>"
    code, out = excused(run, tmp_path, "학생이 씀", page)
    (tmp_path / "학습지.html").write_text(page, encoding="utf-8")
    code, out = run("worksheet", {"종류": "결과", "본문": "- `학습지.html`: 학습지", "자리 아님": "1-3: 학생이 적는 칸"}, "--files", tmp_path / "학습지.html")
    assert code == 1 and "교사가 정할 값" in out, out



# ── 2026-12-18 셋째 검토 ──

PLACES_PAGE = "<p>총점 ○점</p><p>제출 기한: ○월 ○일</p><p>학교 이름 ○○중학교</p><p>기본점수: [확인 필요]</p>"


@pytest.mark.parametrize("reason", ["보기로 보여 주는 점수 칸이라 채우지 않습니다", "정답 칸과 무관한 양식 글자입니다"])
def test_example_word_does_not_excuse_a_value(run, tmp_path, reason):  # noqa: F811
    code, out = excused(run, tmp_path, reason, PLACES_PAGE)
    assert code == 1 and "교사가 정할 값" in out, out


@pytest.mark.parametrize("item", ["- 파일의 빈칸을 채워 주세요 (자리 1-4)", "- 빈칸 (자리 1, 2, 3, 4)"])
def test_one_vague_item_cannot_cover_every_value(run, tmp_path, item):  # noqa: F811
    (tmp_path / "학습지.html").write_text(PLACES_PAGE, encoding="utf-8")
    code, out = run("worksheet", {"종류": "결과", "본문": "- `학습지.html`: 학습지", "확인 필요": item}, "--files", tmp_path / "학습지.html")
    assert code == 1 and "한 항목으로 묶였는데" in out, out


@pytest.mark.parametrize("text, shown", [
    ("총점: ○○", "총점: ○○"), ("만점 ○", "만점 ○"), ("담당: ○○○", "담당: ○○○"), ("교사: ○○○", "교사: ○○○"), ("○○초", "학교 이름 ○○초"),
    ("○○고", "학교 이름 ○○고"), ("제출 기한: ○/○", "제출 기한: ○/○"), ("시간: ○○:○○", "시간: ○○:○○")])
def test_more_shapes_of_blank_values(run, tmp_path, text, shown):  # noqa: F811
    (tmp_path / "학습지.html").write_text(f"<p>{text}</p>", encoding="utf-8")
    out = run("worksheet", None, "--places", tmp_path / "학습지.html")[1]
    assert f"자리 1: {shown}" in out, out

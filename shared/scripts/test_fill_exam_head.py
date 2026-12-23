"""원안지 머리·꼬리 점검: 종류별 문항 수·점수, 남은 자리 표시, 다른 학교급 (Codex 호환 시험, 2026-12-15)."""
import pytest

from fill_exam_head import count_notes, given_value_notes, odd_value_notes, placeholder_notes, sample_notes

CHOICE, WRITTEN = {"type": "short_table", "points": 2}, {"type": "written", "points": 4}
MIXED = [CHOICE, CHOICE, CHOICE, WRITTEN]


@pytest.mark.parametrize("text", [
    "문항 배점: 선택형 3문항(6점), 서술형 1문항(4점) - 총 1쪽", "선택형 3문항, 서답형 1문항(10점)", "총 4문항(10점)",
    "선택형(3문항)", "서답형(1문항)", "선택형 3문항 6점, 서답형 1문항 4점"])
def test_matching_heads_are_quiet(text):
    assert count_notes([text], MIXED) == []


def test_written_kinds_are_added_up():
    items = [CHOICE, WRITTEN, WRITTEN]
    assert count_notes(["선택형 1문항(2점), 단답형 1문항(4점), 서술형 1문항(4점)"], items) == []


@pytest.mark.parametrize("text, words", [
    ("선택형 26문항(100점) - 총 7면", ["선택형 26문항", "100점"]), ("선택형 3문항(6점), 서술형 2문항(8점)", ["서술형 2문항", "8점"]),
    ("총 5문항(12점)", ["5문항", "12점"])])
def test_wrong_heads_are_noted(text, words):
    notes = count_notes([text, text], MIXED)
    assert len(notes) == len(words) and all(word in note for word, note in zip(words, notes))


def test_points_are_not_compared_when_missing():
    assert count_notes(["선택형 1문항(100점)"], [{"type": "short_table"}]) == []


def test_other_school_level_is_named():
    copyright_line = "이 시험문제의 저작권은 ○○고등학교에 있습니다."
    for head, level in (("중학교 2026학년도 2학기 과학 형성평가", "중학교"), ("중1 과학 형성평가", "중학교"), ("초5 과학", "초등학교")):
        notes = placeholder_notes([head, copyright_line])
        assert len(notes) == 1 and "학교급이 다릅니다" in notes[0] and level in notes[0]
    assert placeholder_notes(["공통수학1 정기시험", copyright_line]) == []      # 고등학교면 ○○로 두어도 된다
    assert placeholder_notes(["○○중학교 정기시험", "집중 3회"]) == []


def test_untouched_placeholders_are_noted_but_not_teacher_cells():
    notes = placeholder_notes(["2026학년도 0학기 제0회 정기시험", "000", "000 (인)", "선행 출제 여부 검토: 000 (인)", "00고등학교 <000>"])
    assert len(notes) == 1
    assert all(word in notes[0] for word in ("0학기", "제0회", "000", "00고등학교"))
    assert placeholder_notes(["000 (인)", "2026학년도 1학기", "2026년 10월 20일 (월)", "1000"]) == []


def test_given_values_are_shown_for_checking():
    """받지 않은 시험 날짜·코드번호를 지어 넣은 일이 있어, 적은 값을 되짚게 한다 (호환 시험 문제 10)."""
    fills = [{"find": "00월 00일", "replace": "12월 15일", "all": True}, {"find": "(0)", "replace": "(화)", "all": True},
             {"table": 1, "row": 4, "col": 3, "text": "4"}, {"find": "0학기", "replace": "2학기"}]
    (note,) = given_value_notes(fills)
    assert all(word in note for word in ("12월 15일", "(화)", "'4'", "지어내지", "2학기"))
    assert given_value_notes([{"find": "00월 00일", "replace": "○월 ○일"}, {"find": "(0)", "replace": "(○)"},
                              {"table": 1, "row": 3, "col": 3, "text": "과학"}]) == []
    assert "[9과12]" in given_value_notes([{"table": 1, "row": 4, "col": 3, "text": "[9과12]"}])[0]


def test_left_weekday_is_explained():
    (note,) = placeholder_notes(["2026년 ○월 ○일 (0) 3교시"])
    assert "(0)" in note and "요일" in note


def test_untouched_form_samples_are_passed_on_to_the_teacher():
    texts = ["2026년 ○월 ○일 (○) 3교시", "출제 교사\n 인쇄매수 : 35*11=385매"]
    (note,) = sample_notes(texts, [])
    assert "35*11=385매" in note and "3교시" in note
    assert "3교시" not in sample_notes(texts, [{"find": "(0) 3교시", "replace": "(화) 3교시"}])[0]
    assert sample_notes(["2026년 ○월 ○일 13교시"], []) == []


def test_odd_head_values_are_reported():
    """코드번호 칸의 "광합성", "인쇄매수: 매", "형성평가 정기시험" (Codex 호환 시험 5차)."""
    from pathlib import Path
    from fill_hwpx import read_form
    tables = read_form(Path(__file__).resolve().parents[2] / "skills/assessment-items/assets/exam_form.hwpx").tables
    number = tables[0].number
    code = {"table": number, "row": 4, "col": 3, "text": "광합성"}
    fills = [code, {"find": "35*11=385매", "replace": "인쇄매수:        매"}]
    found = " ".join(odd_value_notes(fills, ["2026학년도 형성평가 정기시험"], tables))
    assert "번호가 아닙니다: '광합성'" in found and "인쇄매수에 수가 없습니다" in found and "겹쳤습니다" in found
    fine = [{**code, "text": "○○"}, {**code, "text": "07"}, {**code, "row": 3, "text": "과학"}, {"find": "35*11=385매", "replace": "○매"}]
    assert not odd_value_notes(fine, ["2026학년도 ○학기 형성평가", "2026학년도 1학기 제1회 정기시험"], tables)


@pytest.mark.parametrize("key", ["school", "exam", "subject"])
def test_check_mark_is_not_printed_in_the_head(key):
    """학교 이름에 "[확인 필요]"를 넣어 꼬리말이 "[확인 필요]중학교"로 인쇄됐다 (호환 시험 문제 32, 2026-12-16)."""
    from fill_exam_title import check_head
    from fill_hwpx import FillError
    with pytest.raises(FillError, match="○○중학교"):
        check_head({"school": "○○중학교", "exam": "형성평가", "grade": 1, "subject": "과학", key: "[확인필요]중학교"})

"""문항마다 적는 성취기준과 근거(base) 시험."""
import pytest

from exam_standards import CODE, UNKNOWN, base_blocks, base_notes, check_bases, needs_bases, standards_on_paper
from test_make_exam import BASE, INFO, KEY, WRITTEN, ITEM, exam, write

TEXT = "자연과 인류의 역사에 큰 변화를 가져온 광합성, 화석 연료 사용, 철의 제련 등에서 공통점을 찾아 산화와 환원을 이해하고, 생활 주변의 다양한 변화를 산화와 환원의 특징과 규칙성으로 분석할 수 있다."
GOOD = {"code": "[10통과2-01-03]", "text": TEXT, "does": "분석", "source": "교과서 45쪽"}


def one(**change):
    return [{"base": {**GOOD, **change}}]


def test_a_right_base_passes_without_notes():
    check_bases(one())
    assert base_notes(one()) == []


@pytest.mark.parametrize("change", [{"code": "[10통과2-01-99]"}, {"code": "10통과2-01-03"}, {"text": "산화와 환원을 이해한다."}, {"source": "교과서"}, {"does": ""}, {"source": ""}])
def test_wrong_code_sentence_or_page_is_refused(change):
    with pytest.raises(ValueError, match="문항 1"):
        check_bases(one(**change))


def test_a_missing_base_is_refused():
    with pytest.raises(ValueError, match="문항 1"):
        check_bases([{}])


def test_an_item_outside_the_given_material_is_refused():
    with pytest.raises(ValueError, match="문항 2.*받은 자료의 범위"):
        check_bases(one() + one(source="받은 자료 없음"))
    check_bases(one(source="받은 자료 없음") * 2)


@pytest.mark.parametrize("name, needed", [("정기고사", True), ("1학기 중간고사", True), ("광합성 형성평가", False), ("2단원 단원 평가", False)])
def test_only_exams_must_have_bases(name, needed):
    assert needs_bases({"exam": name}, [{}]) is needed
    assert needs_bases({"exam": name}, [{}, {"base": GOOD}])
    assert base_notes([{}]) == [] and base_blocks(["1"], [{}]) == []


def test_the_standard_never_goes_on_the_paper():
    clean = {"stem": "옳은 것은?", "box": ["[1~2] 다음 글"], "base": GOOD, "verdicts": ["정답: [10통과2-01-03]"]}
    assert standards_on_paper([clean]) == []
    assert standards_on_paper([{**clean, "stem": "[10통과2-01-03] 옳은 것은?"}, {**clean, "box": [TEXT]}]) == ["1", "2"]


def test_a_gap_and_a_different_task_are_told_to_the_teacher():
    notes = base_notes(one(gap="교과서에는 철의 제련이 없습니다", does="암기"))
    assert any("[확인 필요] 1번" in note and "철의 제련이 없습니다" in note for note in notes) and any("암기" in note for note in notes)


def test_a_standard_outside_the_data_must_be_marked_unknown():
    check_bases(one(code="[10없는과목-01-01]", text=UNKNOWN))
    assert "[확인 필요]" in base_notes(one(code="[10없는과목-01-01]", text=UNKNOWN))[0]


@pytest.mark.parametrize("code", ["[9과12-01]", "[10통과2-01-03]", "[10한사2-02-04]", "[12물리01-02]"])
def test_codes_with_a_number_in_the_subject_name_are_read(code):
    assert CODE.fullmatch(code)


def test_the_answer_file_shows_code_sentence_task_and_page():
    rows = base_blocks(["1번"], one())[1]["rows"]
    assert rows[0][1] == f"[10통과2-01-03] {TEXT}" and rows[0][2]["text"] == "분석" and rows[0][3]["text"] == "교과서 45쪽"


def test_a_table_code_different_from_the_base_makes_no_file(tmp_path, monkeypatch, capsys):
    import make_exam
    info = {**INFO, "rows": [[*INFO["rows"][0][:3], "[9과12-02]", *INFO["rows"][0][4:]], INFO["rows"][1]]}
    path = write(tmp_path, exam(items=[{**ITEM, "base": BASE}, {**WRITTEN, "base": BASE}], key=KEY, info=info))
    monkeypatch.setattr("sys.argv", ["make_exam.py", path, str(tmp_path / "결과")])
    assert make_exam.main() != 0
    assert "성취기준" in "".join(capsys.readouterr()) and not (tmp_path / "결과").exists()


def test_a_science_exam_without_any_drawing_is_told():
    from exam_standards import drawing_notes
    plain = [{"type": "combo_table", "table": {}}] * 4
    assert "그림이나 그래프로 묻는 문항이 하나도 없습니다" in drawing_notes(plain, "통합과학2")[0]
    assert not drawing_notes(plain, "국어") and not drawing_notes(plain[:2], "과학")
    assert not drawing_notes([*plain, {"figure": {}}], "과학") and not drawing_notes([*plain, {"panel": {"kind": "카드", "figure": {}}}], "과학")


def test_the_check_reads_the_values_of_a_drawing():
    from exam_verify import SEEN
    assert {"figure", "panel"} <= set(SEEN) and "answer" not in SEEN and "verdicts" not in SEEN

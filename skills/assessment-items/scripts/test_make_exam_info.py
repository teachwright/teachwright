"""문항정보표가 시험지와 어긋난 채 나가지 않게 하기, 문제지에 찍히는 성취기준 찾기 (Codex 검토, 2026-12-30)."""
import pytest

import make_exam
from exam_info import check_codes, check_points
from test_make_exam import BASE, HEAD, ITEM, WRITTEN, exam, words, write

OFFICIAL = {**HEAD, "exam": "1학기 중간고사"}
CODE, OTHER = "[9과12-01]", "[9과99-99]"
CODED = '<svg viewBox="0 0 200 100"><text x="20" y="30" font-size="11">[9과12-01] 탐구</text></svg>'


def run(tmp_path, capsys, **change):
    code = make_exam.main([write(tmp_path, exam(**change)), str(tmp_path / "결과")])
    return code, capsys.readouterr().out


def table(*rows, header=("문항", "성취기준")):
    return {"header": list(header), "rows": [list(row) for row in rows]}


@pytest.mark.parametrize("name", ["정답(번호)", "정답 번호(선택형)", "모범 정답"])
def test_an_answer_column_with_another_name_is_not_left_as_written(tmp_path, capsys, name):
    """선지를 옮겨 정답이 ④가 되었는데 정보표에는 손으로 적은 2가 남았다."""
    code, said = run(tmp_path, capsys, info=table(["1", "2"], ["서답형 1", "별첨"], header=("문항", name)))
    assert code == 1 and name in said and '"정답"' in said


def test_the_rate_of_right_answers_is_not_an_answer_column(tmp_path, capsys):
    assert run(tmp_path, capsys, info=table(["1", "60%"], ["서답형 1", "40%"], header=("문항", "예상 정답률")))[0] == 0


@pytest.mark.parametrize("rows, told", [
    ([["1", OTHER], ["서답형 1", CODE], ["합계", ""]], "1번"),
    ([["1", CODE], ["서답형 1", OTHER], ["합계", ""]], "서답형 1"),
    ([["서답형 1", CODE], ["1", OTHER]], "1번"),
    ([["1", CODE], ["합계", ""]], "서답형 1"),
    ([["1", CODE], ["1", CODE], ["서답형 1", CODE]], "두 번"),
    ([["1"], ["서답형 1", CODE]], "성취기준 칸이 없"),
    ([["1", CODE], ["1번", CODE], ["서답형 1", CODE]], "두 번"),
    ([["7", OTHER], ["서답형 1", CODE]], "없는 번호"),
])
def test_codes_are_compared_by_number(tmp_path, capsys, rows, told):
    code, said = run(tmp_path, capsys, head=OFFICIAL, level="보통", info=table(*rows))
    assert code == 1 and told in said and "문항정보표" in said


@pytest.mark.parametrize("rows", [
    [["1", CODE], ["서답형 1", CODE], ["합계", ""]],
    [["1번", CODE], ["2", CODE]],                          # 서답형도 이어서 센 표
    [["선택형 1", CODE], ["서술형 1", CODE]],
    [["1", CODE], ["서답형 1(1)", CODE], ["서답형 1(2)", CODE]],          # 물음마다 한 줄
    [["1~2", CODE]],
    [["１", CODE], ["서답형 1", CODE]],
])
def test_right_codes_pass_in_the_usual_shapes(tmp_path, capsys, rows):
    code, said = run(tmp_path, capsys, head=OFFICIAL, level="보통", info=table(*rows))
    assert code == 0, said


@pytest.mark.parametrize("number, code, passed", [("1", CODE, 0), ("2", CODE, 0), ("1", OTHER, 1), ("2", OTHER, 1)])
def test_a_written_row_is_known_by_its_kind(tmp_path, capsys, number, code, passed):
    """서답형을 1번부터 따로 센 표와 이어서 센 표를 모두 읽는다."""
    rows = table(["1", "선택형", CODE], [number, "서술형", code], header=("문항", "유형", "성취기준"))
    result, said = run(tmp_path, capsys, head=OFFICIAL, level="보통", info=rows)
    assert result == passed and (f"서답형 1번({CODE})" in said) == bool(passed)


@pytest.mark.parametrize("names", [("단답형 1", "서술형 1"), ("서답형 1", "서답형 2"), ("2", "3")])
def test_written_rows_are_read_in_every_way_of_counting(names):
    """단답형 1, 서술형 1처럼 종류마다 1번부터 센 표도 읽는다."""
    def check(*codes):
        rows = table(["1", CODE], *([name, code] for name, code in zip(names, codes)), ["합계", ""])
        check_codes([rows], [CODE, CODE, OTHER], [1, 2])
    check(CODE, OTHER)
    with pytest.raises(ValueError, match="서답형 1번.*서답형 2번"):
        check(OTHER, CODE)


@pytest.mark.parametrize("beside", [("관찰", "해석"), ("서술형", "단답형")])
def test_parts_of_one_item_are_not_other_items(beside):
    rows = [["서답형 1(1)", beside[0], CODE], ["서답형 1(2)", beside[1], CODE]]
    check_codes([table(*rows, header=("문항", "내용 영역", "성취기준"))], [CODE], [0])


def test_parts_under_kinds_counted_apart():
    names = ("1", "단답형 1", "서술형 1(1)", "서술형 1(2)")
    check_codes([table(*([name, code] for name, code in zip(names, (CODE, CODE, OTHER, OTHER))))], [CODE, CODE, OTHER], [1, 2])


def test_kinds_in_their_own_column_are_told_apart():
    rows = [["1", "선택형", CODE], ["서답형 1", "단답형", CODE], ["서답형 1", "서술형", OTHER]]
    check_codes([table(*rows, header=("문항", "유형", "성취기준"))], [CODE, CODE, OTHER], [1, 2])


def test_only_a_kind_column_tells_the_kind():
    rows = [["선택형 1", "결과 서술", CODE], ["서답형 1", "자료 해석", OTHER]]
    check_codes([table(*rows, header=("문항", "평가 요소", "성취기준"))], [CODE, OTHER], [1])


@pytest.mark.parametrize("head, rows", [
    ("응답 형식", [["1", "번호", CODE], ["단답형 1", "단어", CODE], ["서술형 1(1)", "문장", OTHER], ["서술형 1(2)", "단어", OTHER]]),
    ("유형", [["1", "선택형", CODE], ["단답형 1", "단답형", CODE], ["서술형 1(1)", "서술형", OTHER], ["서술형 1(2)", "단답형", OTHER]]),
    ("유형", [["1", "선택형", CODE], ["1", "서·논술형", CODE], ["2", "서·논술형", OTHER]]),
    ("자료 유형", [["객관식 1", "서술문", CODE], ["서답형 1", "도표", CODE], ["서답형 2", "서술문", OTHER]]),
])
def test_other_words_in_a_kind_column_are_not_kinds(head, rows):
    check_codes([table(*rows, header=("문항", head, "성취기준"))], [CODE, CODE, OTHER], [1, 2])


def test_a_kind_may_be_written_short():
    check_codes([table(["1", "선택형", CODE], ["1", "서술", OTHER], header=("문항", "유형", "성취기준"))], [CODE, OTHER], [1])


def test_a_table_without_any_item_is_told():
    with pytest.raises(ValueError, match="선택형 1번 줄이 없음"):
        check_codes([table(["합계", ""])], [CODE], [])


def test_a_short_row_is_told_by_the_level_check_too(tmp_path, capsys):
    code, said = run(tmp_path, capsys, level="보통", info=table(["1"], ["서답형 1", "보통"], header=("문항", "난이도")))
    assert code == 1 and "난이도 칸이 없" in said


def test_a_code_inside_a_drawing_file_is_found(tmp_path, capsys):
    (tmp_path / "그림.svg").write_text(CODED, encoding="utf-8")
    code, said = run(tmp_path, capsys, head=OFFICIAL, level="보통", items=[{**ITEM, "figure": {"svg": "그림.svg"}}, WRITTEN])
    assert code == 1 and "문제지에 성취기준이" in said


def test_a_code_in_a_credit_is_not_on_the_paper(tmp_path, capsys):
    """출처는 정답및채점기준에만 찍힌다."""
    code, said = run(tmp_path, capsys, head=OFFICIAL, no_info="필요 없다고 함", level="보통", items=[{**ITEM, "picture": {"file": "beaker", "credit": f"자료 {CODE}"}}, WRITTEN])
    assert code == 0, said
    assert CODE not in words(tmp_path / "결과" / make_exam.STUDENT) and BASE["code"] == CODE


def test_the_word_before_the_number_and_the_kind_column_are_read_together():
    rows = [["단답형 1", "단답형", CODE], ["서답형 1", "서술형", CODE], ["서답형 1", "논술형", OTHER]]
    check_codes([table(*rows, header=("문항", "유형", "성취기준"))], [CODE, CODE, OTHER], [0, 1, 2])


def test_kinds_counted_apart_may_have_parts():
    rows = [["서답형 1", "단답형", CODE], ["서답형 2", "단답형", CODE], ["서답형 1(1)", "서술형", OTHER], ["서답형 1(2)", "서술형", OTHER], ["서답형 2", "서술형", OTHER]]
    check_codes([table(*rows, header=("문항", "유형", "성취기준"))], [CODE, CODE, OTHER, OTHER], [0, 1, 2, 3])


THREE = [CODE, "[9과12-02]"]


def info(*rows, header=("문항", "성취기준")):
    return [table(*rows, header=header)]


@pytest.mark.parametrize("blocks, told", [
    (info(["1~2", OTHER]), "base와 다름"),
    (info(["1~2", CODE]), "서답형 1번"),                          # 둘째 문항의 코드는 다르다
    (info(["1", CODE], ["합계(2문항)", "-"]), "줄이 없음"),
    (info(["1", CODE], ["2와 3", "-"]), "읽지 못한 줄: 2와3"),
    (info(["1", OTHER], ["2", THREE[1]], header=("번호", "성취기준")), "base와 다름"),
    (info(["1", OTHER], ["2", THREE[1]], header=("문항번호", "성취기준")), "base와 다름"),
    (info(["선택형 1", CODE], ["선택형 2", THREE[1]]), "선택형으로 적은"),
])
def test_ranges_totals_and_kinds_do_not_switch_the_check_off(blocks, told):
    """해석하지 못한 줄 하나가 나머지 줄의 검사까지 껐다 (Codex 코드 리뷰, 2026-12-30)."""
    with pytest.raises(ValueError, match=told):
        check_codes(blocks, THREE, [1])


@pytest.mark.parametrize("blocks", [
    info(["1~2", f"{CODE}, {THREE[1]}"]), info(["1", CODE], ["2", THREE[1]], ["합계(2문항)", "-"]),
    info(["선택형 1", CODE], ["서답형 1", THREE[1]]), info(["1", CODE], ["2", THREE[1]], header=("번호", "성취기준")),
])
def test_right_tables_in_those_shapes_pass(blocks):
    check_codes(blocks, THREE, [1])


def test_a_second_answer_column_is_not_left_by_hand(tmp_path, capsys):
    code, said = run(tmp_path, capsys, info=table(["1", "", "2"], ["서답형 1", "별첨", ""], header=("문항", "정답", "모범 정답")))
    assert code == 1 and "모범 정답" in said


@pytest.mark.parametrize("rows, wrong", [([["1", "90"], ["2", "10"]], True), ([["1", "60점"], ["2", "40"], ["합계", "100"]], False),
                                         ([["1", "60"], ["서답형 1(1)", "15"], ["서답형 1(2)", "25"]], False)])
def test_points_are_compared_item_by_item(rows, wrong):
    """합계가 같아 90·10점이 60·40점 시험지와 함께 나갔다 (Codex, 2026-12-30)."""
    blocks = info(*rows, header=("문항", "배점"))
    if not wrong:
        return check_points(blocks, [60, 40], [1])
    with pytest.raises(ValueError, match="시험지 60점, 정보표 90점"):
        check_points(blocks, [60, 40], [1])


def test_a_key_with_only_a_heading_is_refused(tmp_path, capsys):
    code, said = run(tmp_path, capsys, key=[{"type": "heading", "level": 2, "text": "서답형 1 채점 기준"}])
    assert code == 1 and "제목만" in said


def test_a_unit_test_without_the_table_is_told(tmp_path, capsys):
    assert "문항정보표를 만들지 않음" in run(tmp_path, capsys, head={**HEAD, "exam": "광합성 단원평가"})[1]
    assert "문항정보표를 만들지 않음" not in run(tmp_path, capsys, head={**HEAD, "exam": "광합성 형성평가"})[1]


def test_an_official_exam_needs_the_table_unless_the_teacher_said_no(tmp_path, capsys):
    code, said = run(tmp_path, capsys, head=OFFICIAL)
    assert code == 1 and "문항정보표(info)가 없습니다" in said and not list(tmp_path.rglob("*.hwpx"))
    code, said = run(tmp_path, capsys, head=OFFICIAL, no_info="정보표는 필요 없어요")
    assert code == 0 and "선생님이 필요 없다고 함" in said
    assert not list(tmp_path.rglob("문항정보표.hwpx")) and list(tmp_path.rglob("정답및채점기준.hwpx"))
    assert run(tmp_path, capsys, head=OFFICIAL, no_info=" ")[0] == 1


@pytest.mark.parametrize("head, rows, points, wrong", [
    ("배점(점)", [["1", "90"], ["2", "10"]], [60, 40], True), ("배점(점)", [["1", "60"], ["2", "40"]], [60, 40], False),
    ("배점", [["1~2", "8점"]], [5, 5], True), ("배점", [["1~2", "5"]], [5, 5], False), ("배점", [["1~2", "10"]], [5, 5], False)])
def test_points_with_a_unit_or_a_range(head, rows, points, wrong):
    if not wrong:
        return check_points(info(*rows, header=("문항", head)), points, [])
    with pytest.raises(ValueError, match="배점이 시험지와 다름"):
        check_points(info(*rows, header=("문항", head)), points, [])


@pytest.mark.parametrize("empty", [{"type": "paragraph", "text": " "}, {"type": "table", "header": ["요소", "배점"], "rows": [["", " "]]}])
def test_a_blank_block_does_not_fill_the_key(tmp_path, capsys, empty):
    code, said = run(tmp_path, capsys, key=[{"type": "heading", "level": 2, "text": "서답형 1 채점 기준"}, empty])
    assert code == 1 and "제목만" in said


@pytest.mark.parametrize("said, taken", [("정보표는 빼 주세요", True), ("문항정보표 없이 만들어 줘", True), ("필요하지 않아요", True),
                                         ("문항정보표도 꼭 만들어 주세요", False), ("정보표는 빼지 말아 주세요", False)])
def test_only_a_no_from_the_teacher_drops_the_table(said, taken):
    spec = {"head": OFFICIAL, "no_info": said}
    if taken:
        assert "선생님이 필요 없다고 함" in make_exam._info_notes(spec)[0]
        return
    with pytest.raises(ValueError, match="알 수 없습니다"):
        make_exam._info_notes(spec)


@pytest.mark.parametrize("name", ["광합성 퀴즈", "광합성 쪽지시험", "광합성 형성평가"])
def test_a_short_class_test_needs_no_table(name):
    assert make_exam._info_notes({"head": {**HEAD, "exam": name}}) == []

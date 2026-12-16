"""선지를 도구가 옮기고 해설·정답표를 같은 순서로 만들기, 이름 있는 머리 칸 (Codex 호환 시험 7차 문제 16~18, 2026-12-15)."""
import datetime
import json
import re
import zipfile
from pathlib import Path

import pytest

import fill_exam
import make_hwpx
import make_hwpx_answers
from fill_exam_arrange import arrange_choices, expand_blocks
from fill_exam_spec import _validate, verdict_notes
from fill_exam_title import check_head, head_value_notes, today_notes
from fill_hwpx import FillError

FORM = Path(__file__).resolve().parents[2] / "skills/assessment-items/assets/exam_form.hwpx"
ITEM = {"type": "combo_table", "stem": "옳은 것은?", "points": 50, "answer": 2, "layout": "5x1",
        "choices": ["빛의 세기가 4에서 5로 커지면 기포 수가 늘어난다.", "빛이 4 이상이면 속도가 일정하다.", "빛이 없다.", "빛이 1이면 속도가 0이다.", "기포가 준다."],
        "verdicts": ["오답: 6으로 같다", "정답: 4와 5에서 6으로 같다", "오답: 빛을 비췄다", "오답: 기포가 났다", "오답: 늘어났다"]}
WRITTEN = {"type": "written", "stem": "까닭을 쓰시오.", "points": 50}
HEAD = {"school": "○○중학교", "year": 2026, "exam": "광합성 형성평가", "grade": "중학교 1학년", "subject": "과학"}


def arranged(*items):
    named, notes = arrange_choices(_validate({"items": list(items)})[1])
    return [item for _, item in named], notes


def words(path: Path, marks: bool = False) -> str:
    xml = zipfile.ZipFile(path).read("Contents/section0.xml").decode("utf-8")
    return "".join(re.findall(r"<hp:t>(.*?)</hp:t>", xml, re.S))


def save(folder, name, spec):
    (folder / name).write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    return str(folder / name)


def test_choices_verdicts_and_answer_move_together():
    [item], notes = arranged(ITEM)
    reasons = dict(zip(ITEM["choices"], ITEM["verdicts"]))
    assert [reasons[choice] for choice in item["choices"]] == item["verdicts"] and item["choices"] != ITEM["choices"]
    assert item["verdicts"][item["answer"] - 1].startswith("정답") and "③⑤④②① 순서로 옮겼습니다" in notes[0] and "정답 ④" in notes[0]
    assert ITEM["answer"] == 2 and arranged(item)[1] == []


@pytest.mark.parametrize("change", [
    {"stem": "①의 까닭은?"}, {"choices": [*ITEM["choices"][:4], "②와 ③"]},
    {"choices": [*ITEM["choices"][:4], "모두 옳다."]}, {"verdicts": [*ITEM["verdicts"][:4], "오답: ②와 다르다"]}])
def test_choices_that_are_pointed_at_stay(change):
    [item], notes = arranged({**ITEM, **change})
    assert item["choices"] == {**ITEM, **change}["choices"] and notes == []


def test_another_item_naming_the_choice_number_keeps_it():
    items, notes = arranged(ITEM, {**WRITTEN, "stem": "1번의 ②를 고른 까닭을 쓰시오."})
    assert items[0]["choices"] == ITEM["choices"] and notes == []


def test_grid_rows_move_with_their_answer():
    grid = {"type": "grid_table", "stem": "가", "points": 3, "head": ["가", "나"], "answer": 3,
            "rows": [["물", "빛"], ["흙", "빛"], ["물", "열"], ["흙", "열"], ["공기", "열"]]}
    [item], _ = arranged(grid)
    assert item["rows"][item["answer"] - 1] == ["물", "열"] and [row[0] for row in item["rows"]] == ["물", "물", "흙", "흙", "공기"]


def test_exam_and_key_files_show_the_same_order(tmp_path, capsys):
    """시험지는 옮긴 순서인데 해설의 ②와 ③이 서로 바뀐 채 나온 일 (7차 2번째)."""
    exam = save(tmp_path, "지시.json", {"head": HEAD, "items": [ITEM, WRITTEN]})
    key = save(tmp_path, "정답.json", {"blocks": [
        {"type": "exam_table", "exam": "지시.json"}, {"type": "exam_explain", "exam": "지시.json"},
        {"type": "table", "exam": "지시.json", "header": ["문항", "유형", "정답"], "rows": [["1", "선택형", "②"], ["서답형 1", "서술형", "별첨"]]}]})
    assert fill_exam.main([str(FORM), exam, str(tmp_path / "원안지.hwpx")]) == 0
    assert make_hwpx.main([key, str(tmp_path / "정답.hwpx")]) == 0
    out = capsys.readouterr().out
    assert "서로 다릅니다" not in out and "계단식" in out and "제0학년" not in words(tmp_path / "원안지.hwpx")
    paper, text = words(tmp_path / "원안지.hwpx"), words(tmp_path / "정답.hwpx")
    places = [paper.index(choice) for choice in arranged(ITEM)[0][0]["choices"]]
    assert places == sorted(places)
    assert "1번 정답 ④" in text and "④ 정답: 4와 5에서 6으로 같다" in text and "⑤ 오답: 6으로 같다" in text and "별첨" in text and "②" in text


def test_hand_written_key_is_compared_with_the_moved_answer(tmp_path):
    save(tmp_path, "지시.json", {"items": [ITEM, WRITTEN]})
    spec = {"blocks": [{"type": "table", "header": ["문항", "정답"], "rows": [["1", "②"]]}]}
    assert "원안지 지시(지시.json) ④" in make_hwpx_answers.key_notes(spec, tmp_path / "정답.json")[0]


@pytest.mark.parametrize("items, block, message", [
    ([ITEM], {"type": "exam_explain", "exam": "없음.json"}, "지시 파일이 없음"), ([ITEM], {"type": "exam_table"}, "파일 이름을 적어"),
    ([WRITTEN, ITEM], {"type": "exam_table", "exam": "지시.json"}, "앞에 있어"), ([WRITTEN], {"type": "exam_table", "exam": "지시.json"}, "선택형 문항이 없음"),
    ([{**ITEM, "verdicts": ["정답" if "정답" in one else one for one in ITEM["verdicts"]]}], {"type": "exam_explain", "exam": "지시.json"}, "까닭이 없음"),
    ([{key: value for key, value in ITEM.items() if key != "verdicts"}], {"type": "exam_explain", "exam": "지시.json"}, "verdicts가 없어"),
    ([ITEM], {"type": "exam_table", "exam": "지시.json", "widths": [1]}, "모르는 항목 widths"),
    ([ITEM], {"type": "table", "exam": "지시.json", "header": ["가"], "rows": []}, "칸이 있어야")])
def test_key_blocks_explain_what_is_missing(tmp_path, items, block, message):
    save(tmp_path, "지시.json", {"items": items})
    with pytest.raises(ValueError, match=message):
        expand_blocks({"blocks": [block]}, tmp_path)


def test_other_skills_say_that_the_key_blocks_are_missing(monkeypatch, tmp_path):
    monkeypatch.setattr(make_hwpx_answers, "_arrange", lambda: None)
    with pytest.raises(ValueError, match="문항 출제 스킬에서만"):
        make_hwpx_answers.with_exam_blocks({"blocks": [{"type": "exam_table", "exam": "지시.json"}]}, tmp_path)
    assert make_hwpx_answers.with_exam_blocks({"blocks": [{"type": "paragraph"}]}, tmp_path) == {"blocks": [{"type": "paragraph"}]}


def test_wide_answer_table_puts_groups_side_by_side(tmp_path):
    save(tmp_path, "지시.json", {"items": [{**ITEM, "points": 10}] * 7})
    [table] = expand_blocks({"blocks": [{"type": "exam_table", "exam": "지시.json"}]}, tmp_path)["blocks"]
    assert table["header"] == ["문항", "배점", "정답"] * 2 and len(table["rows"]) == 4 and table["rows"][0][3] == {"text": "5", "align": "center"} and table["rows"][3][3]["text"] == ""


def test_named_head_fills_every_place_and_leaves_circles(tmp_path, capsys):
    out = tmp_path / "원안지.hwpx"
    assert fill_exam.main([str(FORM), save(tmp_path, "지시.json", {"head": HEAD, "items": [ITEM, WRITTEN]}), str(out)]) == 0
    text, said = words(out), capsys.readouterr().out
    assert text.count("2026학년도 ○학기 광합성 형성평가") == 2 and "2026년 ○월 ○일 (○) ○교시" in text and "○매" in text
    assert text.count("제1학년") == 2 and "과학" in text and text.count("○○중학교") == 2 and "선택형 1문항, 서답형 1문항(100점) - 총 ○면" in text
    assert not re.search(r"고등학교|제0|00월|35\*11|26문항", text)
    assert "○로 둔 자리: 학기, 시험 날짜, 교시, 코드번호." in said and "2곳에 있음" not in said and "배점 합계" not in said


def test_teacher_fills_win_over_the_head(tmp_path, capsys):
    fills = [{"table": 1, "row": 1, "col": 1, "text": "우리 반 쪽지 시험"}]
    out = tmp_path / "원안지.hwpx"
    assert fill_exam.main([str(FORM), save(tmp_path, "지시.json", {"head": {**HEAD, "term": 2}, "fills": fills, "items": [{**ITEM, "points": 20}]}), str(out)]) == 0
    said = capsys.readouterr().out
    assert "우리 반 쪽지 시험" in words(out) and "2026학년도 2학기 광합성 형성평가" in words(out) and "배점 합계가 20점" in said


@pytest.mark.parametrize("head, message", [({"학교": "가"}, "모르는 항목 학교"), ({"grade": "중등"}, "학년 숫자"), ({"exam": ["가"]}, "글이나 수"), ("가", "꼴이어야")])
def test_head_mistakes_are_explained(head, message):
    with pytest.raises(FillError, match=message):
        check_head(head)


def test_head_values_are_read_from_loose_writing():
    assert check_head({"year": "2026학년도", "term": "1학기", "grade": "중학교 3학년", "period": None, "date": " "}) == {"year": "2026", "term": "1", "grade": "3"}


def test_today_is_questioned():
    today = datetime.date(2026, 3, 5)
    assert today_notes([{"find": "가", "replace": "2026년 03월 05일"}], today) and not today_notes([{"text": "3월 6일"}], today)


def test_reasons_that_only_say_unsaid_are_noted():
    """7차 5번째: 맞는 절차를 "필요하지만 … 먼저 처리한다"고 오답 처리했다."""
    def noted(reason, choice="엽록소를 없앤다."):
        item = {**ITEM, "choices": [choice, *ITEM["choices"][1:]], "verdicts": [f"오답: {reason}", *ITEM["verdicts"][1:]]}
        return [note for note in verdict_notes([("문항 1", item)]) if "틀린 사실이 아닙니다" in note]
    assert noted("처리 과정이 생략되어 있다") and noted("엽록소 제거는 필요하지만 먼저 처리한다") and noted("항상 그렇지는 않다")
    assert not noted("항상 그렇지는 않다", "식물은 항상 산소를 낸다.") and not noted("물은 원료이지만 산소는 생성물이다") and not noted("빛이 부족하다")


def test_keep_order_needs_the_teachers_words():
    """8차에서 AI가 15문항 모두에 true를 켜서 순서를 한 번도 맞추지 못했다 (문제 19)."""
    with pytest.raises(FillError, match="keep_order를 지워"):
        arranged({**ITEM, "keep_order": True})
    [item], notes = arranged({**ITEM, "keep_order": "교사: 이 순서 그대로"})
    assert item["choices"] == ITEM["choices"] and len(notes) == 1 and "옮기지 않았습니다" in notes[0]
    assert arranged({**ITEM, "keep_order": False})[0][0]["choices"] != ITEM["choices"]


def test_find_fills_do_not_take_places_from_the_head(tmp_path, capsys):
    """fills가 "정기시험"만 먼저 바꿔 "0학기 제0회"가 남은 일 (8차 4번째, 문제 20)."""
    fills = [{"find": "정기시험", "replace": "광합성 형성평가", "all": True}, {"find": "선택형(26문항)", "replace": "형성평가"},
             {"find": "정확히 마킹하시오", "replace": "쓰시오"}]
    out = tmp_path / "원안지.hwpx"
    assert fill_exam.main([str(FORM), save(tmp_path, "지시.json", {"head": HEAD, "fills": fills, "items": [ITEM, WRITTEN]}), str(out)]) == 0
    text, said = words(out), capsys.readouterr().out
    assert text.count("2026학년도 ○학기 광합성 형성평가") == 2 and "제0회" not in text and "0학기" not in text and "쓰시오" in text
    assert "'정기시험'은 head나" in said and "'정확히" not in said
    wrong = {"head": HEAD, "fills": [{"find": "없는 글", "replace": "가"}], "items": [ITEM]}
    assert fill_exam.main([str(FORM), save(tmp_path, "틀림.json", wrong), str(tmp_path / "틀림_원안지.hwpx")]) == 1


@pytest.mark.parametrize("school, count, noted", [("○○중학교", 3, True), ("○○고등학교", 4, True), ("○○중학교", 5, False), ("○○초등학교", 4, False)])
def test_fewer_choices_are_noted_for_secondary_schools(school, count, noted):
    items = [{**ITEM, "choices": ITEM["choices"][:count]}, WRITTEN]
    assert any("지선다 문항이 있습니다" in note for note in head_value_notes({"school": school}, set(), items)) == noted


def test_bogi_combinations_may_say_but_also_true():
    item = {**ITEM, "choices": ["ㄱ", "ㄴ", "ㄱ, ㄴ", "ㄱ, ㄷ", "ㄴ, ㄷ"], "bogi": ["가", "나", "다"], "answer": 4,
            "verdicts": ["오답: ㄱ은 옳지만 ㄷ도 옳다", "오답: 틀리다", "오답: ㄴ이 틀리다", "정답: 둘 다 옳다", "오답: ㄴ이 틀리다"]}
    assert not verdict_notes([("문항 1", item)])

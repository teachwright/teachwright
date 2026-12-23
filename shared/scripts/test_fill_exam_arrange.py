"""선지를 도구가 옮기고 해설·정답표를 같은 순서로 만들기, 이름 있는 머리 칸 (Codex 호환 시험 7차 문제 16~18, 2026-12-15).

바147(2026-12-20): 도구가 기준 하나로 늘 정렬한다. 글자로 기준을 알 수 없는 문장 선지는 AI가 order_by를 적는다(여기서는 "길이")."""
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
from fill_exam_judge import Question, require_judged
from test_fill_exam_pairs import with_clues
from fill_exam_order import choice_order_notes
from fill_exam_spec import _validate, verdict_notes
from fill_exam_title import check_head, head_value_notes, today_notes
from fill_hwpx import FillError

FORM = Path(__file__).resolve().parents[2] / "skills/assessment-items/assets/exam_form.hwpx"
ITEM = {"type": "combo_table", "stem": "옳은 것은?", "points": 50, "answer": 2, "layout": "5x1",
        "choices": ["빛의 세기가 4에서 5로 커지면 기포 수가 늘어난다.", "빛이 4 이상이면 속도가 일정하다.", "빛이 없다.", "빛이 1이면 속도가 0이다.", "기포가 준다."],
        "verdicts": ["오답: 6으로 같다", "정답: 4와 5에서 6으로 같다", "오답: 빛을 비췄다", "오답: 기포가 났다", "오답: 늘어났다"], "order_by": "길이"}
ASKED = ITEM          # 바147: AI가 "길이"를 적으면 도구가 폭 순서(③⑤④②①)로 옮긴다. 옛 시험은 order를 적어야 옮겼다
WRITTEN = {"type": "written", "stem": "까닭을 쓰시오.", "points": 50}
HEAD = {"school": "○○중학교", "year": 2026, "exam": "광합성 형성평가", "grade": "중학교 1학년", "subject": "과학"}


def arranged(*items):
    named, notes = arrange_choices(_validate({"items": list(items)})[1])
    return [item for _, item in named], notes


def words(path: Path, marks: bool = False) -> str:
    xml = zipfile.ZipFile(path).read("Contents/section0.xml").decode("utf-8")
    return "".join(re.findall(r"<hp:t>(.*?)</hp:t>", xml, re.S))


def save(folder, name, spec):
    (folder / name).write_text(json.dumps(with_clues(spec), ensure_ascii=False), encoding="utf-8")
    return str(folder / name)


def test_choices_verdicts_and_answer_move_together():
    [item], notes = arranged(ASKED)
    reasons = dict(zip(ASKED["choices"], ASKED["verdicts"]))
    assert [reasons[choice] for choice in item["choices"]] == item["verdicts"] and item["choices"] != ASKED["choices"]
    assert item["verdicts"][item["answer"] - 1].startswith("정답") and "③⑤④②① 순서로 옮겼습니다" in notes[0] and "정답 ④" in notes[0]
    assert ASKED["answer"] == 2 and arranged(item)[1] == []


@pytest.mark.parametrize("change", [
    {"stem": "①의 까닭은?"}, {"choices": [*ITEM["choices"][:4], "②와 ③"]}, {"verdicts": [*ITEM["verdicts"][:4], "오답: ②와 다르다"]}])
def test_choices_that_are_pointed_at_and_out_of_order_are_refused(change):
    """옛 도구는 옮기지 않고 알렸다. 바147: 기준과 다른 순서를 그대로 찍지 않는다. 번호 대신 내용을 적거나 기준 순서로 다시 적게 한다."""
    with pytest.raises(FillError, match="선지 번호"):
        arranged({**ASKED, **change})
    places = (2, 4, 3, 1, 0)
    one = {**ASKED, **change}
    in_order = {**one, "answer": 4, **{key: [one[key][index] for index in places] for key in ("choices", "verdicts")}}
    if "choices" in change:                                       # "②와 ③"은 선지 안에서 번호를 가리킨다: 문두로 옮겨 본다
        in_order = {**in_order, "choices": [ITEM["choices"][index] for index in places], "stem": "①의 까닭은?"}
    [item], notes = arranged(in_order)
    in_order = in_order["choices"]
    assert item["choices"] == in_order and notes == []


def test_whole_choice_goes_last_and_the_rest_move():
    """"모두 옳다"는 번호를 가리키지 않는다. 맨 뒤에 두고 나머지를 옮긴다 (바147)."""
    [item], _ = arranged({**ASKED, "choices": [*ITEM["choices"][:4], "모두 옳다."]})
    assert item["choices"][-1] == "모두 옳다." and item["choices"][:4] == [ITEM["choices"][index] for index in (2, 3, 1, 0)]


def test_another_item_naming_the_choice_number_refuses_the_move():
    with pytest.raises(FillError, match="선지 번호"):
        arranged(ASKED, {**WRITTEN, "stem": "1번의 ②를 고른 까닭을 쓰시오."})


def test_grid_rows_move_with_their_answer():
    grid = {"type": "grid_table", "stem": "가", "points": 3, "head": ["가", "나"], "answer": 3,
            "rows": [["물", "빛"], ["흙", "빛"], ["물", "열"], ["흙", "열"], ["공기", "열"]]}
    [item], _ = arranged(grid)
    assert item["rows"][item["answer"] - 1] == ["물", "열"] and [row[0] for row in item["rows"]] == ["공기", "물", "물", "흙", "흙"]     # 자료에 없는 앞 칸은 글 순서


def test_exam_and_key_files_show_the_same_order(tmp_path, capsys):
    """시험지는 옮긴 순서인데 해설의 ②와 ③이 서로 바뀐 채 나온 일 (7차 2번째)."""
    exam = save(tmp_path, "지시.json", {"head": HEAD, "items": [ASKED, WRITTEN]})
    key = save(tmp_path, "정답.json", {"blocks": [
        {"type": "exam_table", "exam": "지시.json"}, {"type": "exam_explain", "exam": "지시.json"},
        {"type": "table", "exam": "지시.json", "header": ["문항", "유형", "정답"], "rows": [["1", "선택형", "②"], ["서답형 1", "서술형", "별첨"]]}]})
    assert fill_exam.main([str(FORM), exam, str(tmp_path / "원안지.hwpx")]) == 0
    assert make_hwpx.main([key, str(tmp_path / "정답.hwpx")]) == 0
    out = capsys.readouterr().out
    assert "서로 다릅니다" not in out and "③⑤④②① 순서로 옮겼습니다" in out and "제0학년" not in words(tmp_path / "원안지.hwpx")
    paper, text = words(tmp_path / "원안지.hwpx"), words(tmp_path / "정답.hwpx")
    places = [paper.index(choice) for choice in arranged(ASKED)[0][0]["choices"]]
    assert places == sorted(places)
    assert "1번 정답 ④" in text and "④ 정답: 4와 5에서 6으로 같다" in text and "⑤ 오답: 6으로 같다" in text and "별첨" in text and "②" in text


def test_hand_written_key_is_compared_with_the_moved_answer(tmp_path):
    save(tmp_path, "지시.json", {"items": [ASKED, WRITTEN]})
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
    assert fill_exam.main([str(FORM), save(tmp_path, "지시.json", {"head": HEAD, "items": [ASKED, WRITTEN]}), str(out)]) == 0
    text, said = words(out), capsys.readouterr().out
    assert text.count("2026학년도 ○학기 광합성 형성평가") == 2 and "2026년 ○월 ○일 (○) ○교시" in text and "○매" in text
    assert text.count("제1학년") == 2 and "과학" in text and text.count("○○중학교") == 2 and "선택형 1문항, 서답형 1문항(100점) - 총 ○면" in text
    assert not re.search(r"고등학교|제0|00월|35\*11|26문항", text)
    assert "- [확인 필요] 학기, 시험 날짜, 교시, 코드번호: " in said and "2곳에 있음" not in said and "배점 합계" not in said


def test_circled_places_come_as_marked_lines_for_the_check_list():
    """답변의 확인 필요 목록에 표시가 없고 '총 ○면'이 빠졌다 (7회차 문항 5, 2026-12-17). 옮겨 적을 줄을 도구가 내준다."""
    [note] = [note for note in head_value_notes({"school": "○○초등학교", "exam": "단원평가"}, {"exam", "school", "date", "code", "pages", "copies"}, []) if "확인 필요" in note]
    marked = [line for line in note.splitlines() if line.startswith("- [확인 필요] ")]
    assert [line.split("] ")[1].split(":")[0] for line in marked] == ["학교 이름", "학년도, 학기, 시험 날짜, 교시, 코드번호", "쪽 수", "인쇄매수"]
    assert "총 ○면" in marked[2] and "그대로" in note.splitlines()[0]


def test_known_places_are_not_asked_again():
    """학교 이름을 받았고 쪽 수·인쇄매수 자리가 없는 양식이면 그 줄을 내지 않는다."""
    given = {"school": "가나중학교", "year": "2026", "term": "1", "exam": "기말고사"}
    assert not any("확인 필요" in note for note in head_value_notes(given, {"school", "exam"}, []))


def test_teacher_fills_win_over_the_head(tmp_path, capsys):
    fills = [{"table": 1, "row": 1, "col": 1, "text": "우리 반 쪽지 시험"}]
    out = tmp_path / "원안지.hwpx"
    assert fill_exam.main([str(FORM), save(tmp_path, "지시.json", {"head": {**HEAD, "term": 2}, "fills": fills, "items": [{**ASKED, "points": 20}]}), str(out)]) == 0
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
        arranged({**ASKED, "keep_order": True})
    [item], notes = arranged({**ASKED, "keep_order": "교사: 이 순서 그대로"})
    assert item["choices"] == ASKED["choices"] and notes == []                # 기준은 정답및채점기준의 "교사가 정한 순서 그대로"에 적힌다
    assert arranged({**ASKED, "keep_order": False})[0][0]["choices"] != ASKED["choices"]


def test_find_fills_do_not_take_places_from_the_head(tmp_path, capsys):
    """fills가 "정기시험"만 먼저 바꿔 "0학기 제0회"가 남은 일 (8차 4번째, 문제 20)."""
    fills = [{"find": "정기시험", "replace": "광합성 형성평가", "all": True}, {"find": "선택형(26문항)", "replace": "형성평가"},
             {"find": "정확히 마킹하시오", "replace": "쓰시오"}]
    out = tmp_path / "원안지.hwpx"
    assert fill_exam.main([str(FORM), save(tmp_path, "지시.json", {"head": HEAD, "fills": fills, "items": [ASKED, WRITTEN]}), str(out)]) == 0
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
    item = {**ITEM, "stem": "옳은 것만을 <보기>에서 있는 대로 고른 것은?", "choices": ["ㄱ", "ㄴ", "ㄱ, ㄴ", "ㄱ, ㄷ", "ㄴ, ㄷ"], "bogi": ["가", "나", "다"], "answer": 4,
            "verdicts": ["오답: ㄱ은 옳지만 ㄷ도 옳다", "오답: 틀리다", "오답: ㄴ이 틀리다", "정답: 둘 다 옳다", "오답: ㄴ이 틀리다"]}
    assert not verdict_notes([("문항 1", item)])


def test_prose_needs_a_basis_and_length_moves_by_width():
    """옛 도구는 문장 선지를 길이로 옮기지 않고 order를 물었다. 바147: 기준(order_by)이 없으면 만들지 않고, "길이"면 도구가 폭 순서로 옮긴다."""
    plain = {key: value for key, value in ITEM.items() if key != "order_by"}
    with pytest.raises(FillError, match="order_by"):
        arranged(plain)
    [item], notes = arranged(ITEM)
    assert item["choices"] == [ITEM["choices"][index] for index in (2, 4, 3, 1, 0)] and "③⑤④②① 순서로 옮겼습니다" in notes[0]
    assert "선지 순서 기준은 짧은 것부터 (AI가 정함) (인쇄 폭" in notes[0]
    assert choice_order_notes(arrange_choices([("문항 1", ITEM)])[0]) == []          # 옮긴 뒤 순서 알림은 없다


def test_order_may_not_undo_a_sure_order():
    """order는 기준이 같은 선지끼리만 바꾼다. 옛 도구는 조용히 무시했다. 이제 어떤 선지가 어긋나는지 알린다."""
    numbers = {**ITEM, "choices": ["1 g", "2 g", "3 g", "4 g", "5 g"], "order": "②①③④⑤"}
    with pytest.raises(FillError, match="①과 ②"):
        arranged({key: value for key, value in numbers.items() if key != "order_by"})


@pytest.mark.parametrize("order", ["②①", "①①②③④", "21345", True, ""])
def test_order_must_name_every_choice_once(order):
    with pytest.raises(FillError, match="order에는"):
        arranged({**ITEM, "order": order})


def test_order_of_another_item_is_not_a_choice_number():
    """다른 문항에 order를 적었다고 1번을 옮기지 못했다 (2026-12-17 검토)."""
    grams = {**ITEM, "choices": ["5 g", "1 g", "2 g", "3 g", "4 g"]}
    items, _ = arranged({key: value for key, value in grams.items() if key != "order_by"}, {**ITEM, "stem": "1번의 자료를 보고 고르시오."})
    assert items[0]["choices"] == ["1 g", "2 g", "3 g", "4 g", "5 g"]


@pytest.mark.parametrize("choices", [["12월", "1월", "2월"], ["11시", "12시", "1시"], ["30일", "31일", "1일"], ["12월 25일", "1월 1일", "1월 6일"]])
def test_months_and_hours_go_around(choices):
    """12월 → 1월 → 2월을 수의 크기로 옮겼다. 돌아오는 차례는 도구가 알 수 없어 "차례"와 steps를 적게 한다 (2026-12-17 검토, 바147)."""
    item = {key: value for key, value in ITEM.items() if key != "order_by"} | {"choices": choices, "answer": 1, "verdicts": ["정답: 가", "오답: 나", "오답: 다"]}
    with pytest.raises(FillError, match="12월 → 1월"):
        arranged(item)
    kept = {**item, "order_by": "차례", "steps": [1, 2, 3]}
    assert arranged(kept)[0][0]["choices"] == choices


COLUMNS = {"type": "combo_table", "layout": "5x1", "points": 50, "answer": 2, "stem": "표는 붕소 원자와 탄소 원자를 이루는 입자 가운데 두 가지의 수를 나타낸 것이다. 서로 다른 원소인 까닭으로 옳은 것은?",
           "table": {"head": ["원자", "양성자 수(개)", "중성자 수(개)"], "rows": [["붕소", "5", "6"], ["탄소", "6", "6"]]},
           "choices": ["중성자 수가 서로 같다.", "양성자 수가 서로 다르다.", "전자 1개의 크기가 서로 다르다.", "양성자 수와 중성자 수의 합이 서로 다르다.", "탄소 원자에서만 양성자 수와 중성자 수가 서로 같다."],
           "verdicts": ["오답: 가", "정답: 나", "오답: 다", "오답: 라", "오답: 마"]}


def test_choices_led_by_table_columns_follow_the_columns():
    """알리기만 했더니 AI가 그대로 두었다 (전체 평가 9회차 문항 1의 6번, 2026-12-17). 앞머리에 둘을 쓴 ④는 하나만 쓴 선지 뒤 (바147)."""
    [item], notes = arranged(COLUMNS)
    assert item["choices"] == [COLUMNS["choices"][index] for index in (1, 0, 3, 2, 4)] and item["answer"] == 1
    assert item["verdicts"][0] == "정답: 나" and "양성자 수 → 중성자 수" in notes[0] and "②①④③⑤ 순서로 옮겼습니다" in notes[0]
    assert arranged(item)[1] == []


@pytest.mark.parametrize("change, wanted", [
    ({"table": {"head": ["원자", "중성자 수(개)", "양성자 수(개)"], "rows": [["붕소", "6", "5"]]}}, (0, 1, 3, 2, 4)),     # 열 순서가 기준
    ({"stem": "중성자 수와 양성자 수를 나타낸 표이다. 옳은 것은?"}, (1, 0, 3, 2, 4)),          # 옛 도구는 발문 순서도 받았다. 표가 있으면 표 순서 하나로
    ({"choices": ["중성자 수가 먼저 늘어난다.", "전자 수가 서로 다르다.", *COLUMNS["choices"][2:]]}, (0, 3, 1, 2, 4))])
def test_choices_follow_the_table_columns_whatever_else_is_written(change, wanted):
    one = {**COLUMNS, **change}
    [item], _ = arranged(one)
    assert item["choices"] == [one["choices"][index] for index in wanted]


def test_choices_led_by_columns_stay_when_the_teacher_fixed_them():
    [item], notes = arranged({**COLUMNS, "keep_order": "교사가 정한 순서"})
    assert item["choices"] == COLUMNS["choices"] and notes == []


def test_names_in_the_stem_alone_ask_for_targets():
    """표가 없으면 발문의 이름을 대상으로 어림하지 않는다. AI가 targets로 적으면 그 순서 (9회차, 바147)."""
    item = {key: value for key, value in COLUMNS.items() if key != "table"} | {"stem": "붕소와 탄소의 양성자 수와 중성자 수이다. 옳은 것은?"}
    with pytest.raises(FillError, match="order_by"):
        arranged(item)
    [moved], _ = arranged({**item, "order_by": "대상", "targets": ["양성자 수", "중성자 수"]})
    assert moved["choices"] == [COLUMNS["choices"][index] for index in (1, 0, 3, 2, 4)]


def test_order_notes_are_gone_after_arranging():
    item = {**COLUMNS, "choices": [COLUMNS["choices"][index] for index in (1, 0, 3, 2, 4)], "answer": 1}
    assert not any("순서" in note and "정답 번호" not in note for note in choice_order_notes([("문항 1", item)]))


@pytest.mark.parametrize("last", ["위와 달리 두 원자의 전자 수가 서로 같다.", "앞의 두 설명이 모두 까닭이 된다.", "그다음에는 전자 수를 견주어야 한다."])
def test_choices_that_lean_on_an_earlier_choice_are_not_moved(last):
    """"위와 달리"는 앞 선지를 이어받는다. 자리를 바꾸면 뜻이 달라지니 옮기지 않고, 기준과 다르면 막는다 (2026-12-17 검토, 바147)."""
    with pytest.raises(FillError, match="이어받아"):
        arranged({**COLUMNS, "choices": [*COLUMNS["choices"][:4], last]})
    in_order = [COLUMNS["choices"][index] for index in (1, 0, 3, 2)] + [last]
    verdicts = [COLUMNS["verdicts"][index] for index in (1, 0, 3, 2, 4)]
    assert arranged({**COLUMNS, "choices": in_order, "verdicts": verdicts, "answer": 1})[0][0]["choices"] == in_order


def test_table_choice_items_count_in_the_answer_spread():
    """표 선지 문항을 빼고 세어, 고른 분포를 8·9회차 모두 "고르지 않음"으로 알렸다 (2026-12-17)."""
    grid = {"type": "grid_table", "stem": "가", "points": 5, "head": ["가", "나"], "rows": [[str(one), "나"] for one in range(5)]}
    short = {"type": "combo_table", "stem": "옳은 것은?", "points": 5, "choices": ["1", "2", "3", "4", "5"]}
    def noted(answers):
        items = [{**(grid if at % 2 else short), "answer": answer} for at, answer in enumerate(answers)]
        return " ".join(choice_order_notes([(f"문항 {at + 1}", item) for at, item in enumerate(items)]))
    assert "정답 번호 분포" not in noted([3, 1, 5, 4, 2, 3, 4, 1, 5, 2])
    assert "정답 번호 분포" in noted([3, 1, 5, 1, 2, 1, 4, 1, 5, 2])


def test_which_comes_first_is_a_comparison():
    """초등 시험지의 "줄기가 뿌리보다 먼저"를 하나만 말하는 선지로 읽어, 처음 일어난 일을 맨 뒤로 보내라고 했다 (9회차 문항 5)."""
    item = {"type": "combo_table", "stem": "이 기록으로 알 수 있는 것은?", "points": 10, "answer": 3,
            "box": ["○ 2일째: 씨가 크게 부풀었다.", "○ 4일째: 씨에서 뿌리가 나왔다.", "○ 6일째: 씨의 껍질이 벗겨졌다.", "○ 8일째: 굽은 줄기가 올라왔다."],
            "choices": ["씨의 크기는 변하지 않는다.", "줄기가 뿌리보다 먼저 나온다.", "뿌리가 줄기보다 먼저 나온다.", "껍질이 벗겨진 뒤 뿌리가 나온다."]}
    assert not choice_order_notes([("문항 1", item)])


def test_no_comparison_means_no_comparison_note():
    item = {"type": "combo_table", "stem": "봉숭아씨를 심은 화분의 관찰 일지이다. 싹이 튼 까닭은?", "points": 10, "answer": 1,
            "box": ["○ 3월 2일: 화분을 춥고 어두운 창고에 두었다.", "○ 3월 16일: 창고에 난로를 피웠다."],
            "choices": ["온도가 알맞아져서", "화분이 더 커져서", "새 흙으로 바꾸어서", "창고가 환해져서"]}
    assert not choice_order_notes([("문항 1", item)])
    with pytest.raises(FillError, match="order_by"):          # 온도·새 흙은 자료에 없고, 화분·창고는 자료에 나란히 든 대상이 아니다. 어림하지 않고 기준을 묻는다
        arranged({**item, "points": 100})

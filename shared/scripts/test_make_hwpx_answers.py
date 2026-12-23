"""정답표·해설 제목·해설 속 표시·원안지 지시의 정답 번호 대조 (Codex 호환 시험 문제 6, 2026-12-15)."""
import json

import pytest

import make_hwpx
from make_hwpx_answers import exam_notes, key_answers, key_notes

EXAM = {"items": [{"type": "combo_table", "stem": "가", "points": 20, "choices": ["a"] * 5, "answer": 5},
                  {"type": "passage", "count": 1}, {"type": "combo_table", "stem": "나", "points": 20, "choices": ["a"] * 5, "answer": 4},
                  {"type": "written", "stem": "다", "points": 40}]}


def key(first="③", second="④", body="① 오답: 아니다. ⑤ 정답: 맞다.", table=("⑤", "④")):
    return {"blocks": [
        {"type": "table", "header": ["문항", "배점", "정답"], "rows": [["1", "20점", table[0]], ["2", "20점", table[1]]]},
        {"type": "heading", "level": 3, "text": f"1번 정답 {first}"}, {"type": "paragraph", "text": body},
        {"type": "heading", "level": 3, "text": f"2번 정답 {second}"}, {"type": "paragraph", "text": "④ 정답: 맞다."},
        {"type": "heading", "level": 3, "text": "3번 예시 답안"}, {"type": "paragraph", "text": "빛이 필요하다."}]}


def save(folder, name, spec):
    (folder / name).write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    return folder / name


def test_title_left_with_old_number_is_noted(tmp_path):
    with pytest.raises(ValueError, match="1번.*정답표 ⑤.*해설 제목 ③"):
        key_notes(key(), save(tmp_path, "정답.json", key()))


def test_matching_key_is_quiet(tmp_path):
    save(tmp_path, "지시.json", EXAM)
    assert key_notes(key(first="⑤"), tmp_path / "정답.json") == []


def test_exam_sheet_is_compared_both_ways(tmp_path):
    wrong = key(first="②", body="② 정답: 맞다.", table=("②", "④"))        # 문서 안에서는 맞고 원안지와만 다르다
    source, sheet = save(tmp_path, "정답.json", wrong), save(tmp_path, "지시.json", EXAM)
    assert "원안지 지시(지시.json) ⑤" in key_notes(wrong, source)[0]
    assert "정답.json" in exam_notes(EXAM, sheet)[0]


def test_other_exam_in_the_folder_is_not_compared(tmp_path):
    save(tmp_path, "다른시험.json", {"items": EXAM["items"][:1]})
    (tmp_path / "깨짐.json").write_text("{", encoding="utf-8")
    assert key_notes(key(first="⑤"), tmp_path / "정답.json") == []


@pytest.mark.parametrize("block, expected", [
    ({"type": "paragraph", "text": "**3.** 정답 ②. 까닭은 …"}, {3: {"해설 제목": frozenset("②")}}),
    ({"type": "paragraph", "text": "서답형 1. 정답 ②"}, {}),
    ({"type": "heading", "text": "1. 선택형 정답표"}, {}),
    ({"type": "table", "header": ["문항", "정답", "문항", "정답"], "rows": [["1", "①", "2", "②, ③"]]},
     {1: {"정답표": frozenset("①")}, 2: {"정답표": frozenset("②③")}})])
def test_places(block, expected):
    assert key_answers({"blocks": [block]}) == expected


def test_command_line_refuses_a_key_that_disagrees_with_itself(tmp_path, capsys):
    """알리기만 하면 AI가 지나칠 수 있어 파일을 만들지 않는다 (호환 시험 문제 12)."""
    source, out = save(tmp_path, "정답.json", key()), tmp_path / "정답.hwpx"
    assert make_hwpx.main([str(source), str(out)]) == 1 and not out.exists()
    assert "1번 정답이 서로 다릅니다" in capsys.readouterr().out


def test_command_line_only_notes_a_different_exam_sheet(tmp_path, capsys):
    """옆의 원안지 지시는 옛 판일 수 있어 막지 않고 알린다."""
    save(tmp_path, "지시.json", EXAM)
    source, out = save(tmp_path, "정답.json", key(first="②", body="② 정답: 맞다.", table=("②", "④"))), tmp_path / "정답.hwpx"
    assert make_hwpx.main([str(source), str(out)]) == 0 and out.exists()
    assert "원안지 지시(지시.json) ⑤" in capsys.readouterr().out


def test_answer_at_the_start_of_the_explanation_is_read(tmp_path):
    """제목은 "1번"뿐이고 문단이 "정답 ③."으로 시작하는 꼴 (호환 시험 문제 9, 2026-12-15)."""
    spec = {"blocks": [{"type": "table", "header": ["문항", "정답"], "rows": [["1", "⑤"], ["2", "②"]]},
                       {"type": "heading", "text": "1번"}, {"type": "paragraph", "text": "정답 ③. 빛이 세어도 기포 수가 같다. ① 아니다. ⑤ 일부는 판단할 수 있다."},
                       {"type": "heading", "text": "2번"}, {"type": "paragraph", "text": "**정답: ②** 호흡도 일어난다."}]}
    with pytest.raises(ValueError, match="1번.*해설 속 표시 ③.*선지별 설명") as caught:
        key_notes(spec, save(tmp_path, "정답.json", spec))
    assert "2번" not in str(caught.value)


def _rubric(line, rows=None):
    rows = rows or [["분류", "가의 까닭", "5점", "둘 다"], ["3점", "하나만"], ["0점", "없음"], ["분류", "나의 까닭", "4점", "둘 다"], ["2점", "하나만"], ["0점", "없음"]]
    return {"blocks": [{"type": "heading", "level": 2, "text": "서답형 1 채점 기준"},
                       {"type": "table", "header": ["평가 요소", "채점 요소", "배점", "수행 수준"], "rows": rows}, {"type": "paragraph", "text": line}]}


def test_listed_sums_that_cannot_happen_are_told():
    """r66 문항 1 r8: 5·3·0점과 4·2·0점의 합에 6점이 있었다."""
    from make_hwpx_answers import check_key
    with pytest.raises(ValueError, match="9, 7, 5, 4, 3, 2, 0점"):
        check_key(_rubric("부분 점수 조합: 두 채점 요소의 점수를 더한다(9, 7, 6, 5, 4, 3, 2, 0점)."))


@pytest.mark.parametrize("line, rows", [
    ("부분 점수 조합: 두 채점 요소의 점수를 더한다(9, 7, 5, 4, 3, 2, 0점).", None), ("부분 점수 조합: 요소마다 따로 채점하여 더한다.", None),
    ("부분 점수 조합: 세 채점 요소의 점수를 더한다(예: 2점 + 3점 = 5점).", None),
    ("부분 점수 조합: 더한다(10, 8, 6, 5, 3, 0점).", [["가", "나", "5점", "5점: 둘 다\n3점: 하나\n0점: 없음"]] * 2),
    ("부분 점수 조합: 더한다(8점, 6점, 4점, 2점, 0점).", [["가", "①", "4점", "능숙: 둘 다, 기본: 하나"], ["가", "②", "4점", "능숙: 둘 다, 기본: 하나"]])])
def test_right_sums_and_unreadable_tables_pass(line, rows):
    from make_hwpx_answers import check_key
    check_key(_rubric(line, rows))

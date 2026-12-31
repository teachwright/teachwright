"""평가 문항 JSON → 일반 2단 문제지·정답 해설 시험: 머리 띠, 문항 블록, 서답형, 정답표 묶음, 입력 검사, 명령줄."""

import json
import re
import tempfile
import zipfile
from pathlib import Path

import pytest

from make_exam_plain import LIMITS, ExamError, answer_lines, answer_text_gate, answer_warnings, answers_spec, exam_spec, main, read_exam, spec_of

ITEM = {"stem": "옳은 것은?", "points": 4, "choices": ["가", "나", "다", "라", "마"], "answer": 3}


def exam(items=None, **extra):
    return {"title": "1학기 중간고사", "subject": "수학", "items": [ITEM] if items is None else items, **extra}


def test_regular_head_is_one_column_and_items_two_columns():
    spec = spec_of(exam([ITEM, {"stem": "증명하시오.", "points": 6}], grade="2학년", period="제3교시"))
    assert (spec["page"], spec["columns"], spec["column_line"], spec["page_numbers"]) == ("sheet", 2, True, "center")
    assert spec["header_blocks"] == 3
    head, identity, notes = spec["blocks"][:3]
    assert [cell["text"] for cell in head["rows"][0]] == ["제3교시", "1학기 중간고사", "2학년"]
    assert head["rows"][1][0] == {"text": "수학", "align": "center", "colspan": 3, "bold": True}
    assert head["rows"][2][0]["text"] == "선택형 1문항(4점) · 서답형 1문항(6점) · 총점 10점"
    assert [cell["text"] for cell in identity["rows"][0][::2]] == ["학년", "반", "번호", "성명", "감독 확인"]
    assert "서답형은" in notes["rows"][0][0]
    assert spec["doc_title"] == "수학 1학기 중간고사"


def test_regular_without_written_items_drops_written_note_and_fills_defaults():
    spec = spec_of(exam())
    head, _, notes = spec["blocks"][:3]
    assert [cell["text"] for cell in head["rows"][0]] == ["제○교시", "1학기 중간고사", "○학년"]
    assert head["rows"][2][0]["text"] == "선택형 1문항 (총 4점)"
    assert "서답형" not in notes["rows"][0][0]


def test_quiz_has_light_head_and_no_notes_unless_given():
    spec = spec_of(exam(kind="quiz", unit="집합과 명제", title="Ⅱ단원 형성평가"))
    assert spec["header_blocks"] == 2
    row = spec["blocks"][0]["rows"][0]
    assert [cell["text"] for cell in row] == ["수학 · 집합과 명제", "Ⅱ단원 형성평가", "1문항 / 4점"]
    assert row[1]["bold"] is True
    assert [cell["text"] for cell in spec["blocks"][1]["rows"][0][::2]] == ["학년", "반", "번호", "성명"]
    given = spec_of(exam(kind="quiz", notes=["계산기 사용 금지"]))
    assert given["header_blocks"] == 3 and given["blocks"][2]["rows"][0][0] == "• 계산기 사용 금지"
    assert spec_of(exam(kind="quiz"))["blocks"][0]["rows"][0][0]["text"] == "수학"


def test_choice_item_blocks_in_order_with_box_and_bogi():
    item = {**ITEM, "box": "자료 글", "box_label": "<자료>", "bogi": ["ㄱ. 참", "ㄴ. 거짓"], "layout": "5x1"}
    blocks = exam_spec(read_exam(exam([item])))["blocks"][3:]
    assert [block["type"] for block in blocks] == ["stem", "box", "box", "choices"]
    assert blocks[0] == {"type": "stem", "number": 1, "text": "옳은 것은?", "points": 4}
    assert blocks[1] == {"type": "box", "label": "<자료>", "paragraphs": ["자료 글"]}
    assert blocks[2]["label"] == "<보 기>"
    assert blocks[3]["layout"] == "5x1"


def test_written_items_follow_choice_items_with_answer_box():
    written = {"stem": "쓰시오.", "points": 5.5, "lines": 6}
    blocks = exam_spec(read_exam(exam([written, ITEM])))["blocks"][3:]
    assert blocks[0]["number"] == 1                      # 선택형이 먼저, 번호는 유형마다
    assert blocks[2] == {"type": "heading", "text": "서답형", "level": 2}
    assert blocks[3] == {"type": "stem", "text": "**[서답형 1]** 쓰시오.", "points": 5.5}
    assert blocks[4] == {"type": "answer_box", "lines": 6}


def test_answers_have_score_table_bundled_key_written_answers_and_explanations():
    items = [{**ITEM, "answer": index % 5 + 1, "explanation": f"해설 {index}" if index % 2 else ""} for index in range(11)]
    items.append({"stem": "쓰시오.", "points": 8, "answer": "모범 답안", "explanation": "부분 점수 4점"})
    spec = answers_spec(read_exam(exam(items)))
    assert (spec["page"], spec["title"], spec.get("columns")) == ("sheet", "정답 및 해설", None)
    assert spec["doc_title"] == "수학 1학기 중간고사 정답 및 해설"
    blocks = spec["blocks"]
    assert blocks[1]["text"] == "서답형 1번은 자료에 답이 드러나지 않는지 선생님이 확인해 주세요."
    assert blocks[2]["header"] == ["선택형", "서답형", "합계"]
    assert [cell["text"] for cell in blocks[2]["rows"][0]] == ["44점", "8점", "52점"]
    key = blocks[4]
    assert key["header"] == ["문항", "배점", "정답"] * 3      # 11문항 → 5문항마다 한 묶음, 3묶음 (4행)
    assert len(key["rows"]) == 4
    assert [cell["text"] for cell in key["rows"][0][:3]] == ["1", "4", "①"]
    assert key["rows"][3][6:] == ["", "", ""]                # 빈 칸으로 맞춤
    assert blocks[6]["rows"][0][1] == "모범 답안"
    texts = [block["text"] for block in blocks if block["type"] == "paragraph"][2:]
    assert texts[0] == "**2.** 정답 ②. 해설 1"
    assert texts[-1] == "**서답형 1.** 부분 점수 4점"


def test_answers_cap_bundles_and_skip_empty_sections():
    key = answers_spec(read_exam(exam([ITEM] * 25)))["blocks"][3]
    assert len(key["header"]) == 12 and len(key["rows"]) == 7   # 4묶음까지
    only_written = answers_spec(read_exam(exam([{"stem": "쓰시오.", "points": 10}])))
    assert only_written["blocks"][2]["header"] == ["서답형", "합계"]
    assert all(block.get("text") != "문항별 해설" for block in only_written["blocks"])


def test_totals_with_decimal_points_are_exact():
    items = [{**ITEM, "points": 3.3}] * 3
    assert spec_of(exam(items))["blocks"][0]["rows"][2][0]["text"] == "선택형 3문항 (총 9.9점)"


@pytest.mark.parametrize(("raw", "message"), [
    ([], "{title, subject, items}"),
    (exam(subject=""), "subject이(가) 필요함"),
    (exam([]), "items에 문항이 하나 이상"),
    (exam([ITEM] * (LIMITS["items"] + 1)), f"{LIMITS['items']}개까지"),
    (exam(kind="final"), "kind는"),
    (exam(["문항"]), "{stem, points, …}"),
    (exam([{**ITEM, "points": 3.25}]), "소수 첫째 자리까지"),
    (exam([{**ITEM, "points": True}]), "0.1 이상"),
    (exam([{**ITEM, "points": 0}]), "0.1 이상"),
    (exam([{**ITEM, "points": 1e-12}]), "0.1 이상"),
    (exam([{**ITEM, "choices": ["", "나"]}]), "빈 선지"),
    (exam([{**ITEM, "choices": [" \u3000", "나"]}]), "빈 선지"),
    (exam([{**ITEM, "stem": "{" * 152}]), "수식 150개까지"),
    (exam([{**ITEM, "stem": " **a" * 101}]), "굵게 50곳까지"),
    (exam([{**ITEM, "box_label": "가" * 1000}] * 12, title="가" * 1000), "12000자까지"),
    (exam([{**ITEM, "answer": 6}]), "answer는 1~5"),
    (exam([{**ITEM, "choices": ["하나"]}]), "choices는 2~5개"),
    (exam([{**ITEM, "choices": ["가"] * 6}]), "5개까지"),
    (exam([{**ITEM, "choices": "가나"}]), "choices는 2~5개"),
    (exam([{**ITEM, "choices": {"a": 1}}]), "글 목록이어야"),
    (exam([{**ITEM, "layout": "3x2"}]), "layout은"),
    (exam([{"stem": "쓰시오.", "points": 5, "lines": 0}]), "lines는 1~15"),
    (exam([{**ITEM, "stem": ["가"]}]), "글자여야"),
    (exam([{**ITEM, "stem": "가" * 1001}]), "1000자까지"),
    (exam([{**ITEM, "stem": "가" * 600}] * 25), f"{LIMITS['total_chars']}자까지"),
])
def test_bad_input_is_readable(raw, message):
    with pytest.raises(ExamError, match=re.escape(message)):
        read_exam(raw)


def test_stray_characters_are_removed_so_python_and_js_agree():
    parsed = read_exam(exam([{**ITEM, "stem": "\ufeff문제\x85 [4점]\x00", "choices": ["\ufeff가", "나"], "answer": 1}]))
    assert parsed["items"][0]["stem"] == "문제 [4점]"
    assert parsed["items"][0]["choices"][0] == "가"


def test_number_fields_become_text_and_none_lines_default():
    parsed = read_exam(exam([{"stem": 12, "points": 5, "lines": None, "answer": 3.5}], grade=2))
    assert parsed["grade"] == "2" and parsed["items"][0]["stem"] == "12"
    assert parsed["items"][0]["lines"] == 4 and parsed["items"][0]["answer"] == "3.5"


def test_command_line_builds_exam_and_answers(tmp_path, capsys):
    source = tmp_path / "문항.json"
    source.write_text(json.dumps(exam([{**ITEM, "answer_text": "다", "explanation": "다가 맞다"}]), ensure_ascii=False), encoding="utf-8")
    assert main([str(source), str(tmp_path / "문제지.hwpx")]) == 0
    assert main([str(source), str(tmp_path / "정답.hwpx"), "--answers"]) == 0
    with zipfile.ZipFile(tmp_path / "문제지.hwpx") as archive:
        assert "다가 맞다" not in archive.read("Contents/section0.xml").decode()
    with zipfile.ZipFile(tmp_path / "정답.hwpx") as archive:
        assert "다가 맞다" in archive.read("Contents/section0.xml").decode()
    assert "만들었습니다" in capsys.readouterr().out


def test_command_line_reports_errors_and_usage(capsys):
    with tempfile.TemporaryDirectory() as tmp:
        bad = Path(tmp) / "bad.json"
        bad.write_text(json.dumps(exam([{**ITEM, "stem": "옳은 것은? [3점]"}])), encoding="utf-8")
        assert main([str(bad), str(Path(tmp) / "a.hwpx")]) == 1      # 문두 배점과 points 가 다름
        assert main([str(Path(tmp) / "없음.json"), str(Path(tmp) / "b.hwpx")]) == 1
    assert main([]) == 2
    out = capsys.readouterr().out
    assert "오류" in out and "--answers" in out


CASES = json.loads((Path(__file__).resolve().parents[2] / "packages/mcp-remote/tests/fixtures/hwpx-exam-warnings.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("case", CASES, ids=[case["name"] for case in CASES])
def test_answer_number_is_compared_with_explanation(case):
    """정답 번호가 해설과 어긋나면 알린다 (Gemini 웹 호환 시험, 2026-12-15). 같은 자료로 JS 도 본다."""
    written = {"stem": "쓰시오.", "points": 5, "answer": "모범 답안", "explanation": "해설"}
    assert answer_warnings(read_exam(exam([written, {"stem": "고르시오.", "points": 4, **case["item"]}]))) == case["warnings"]


def test_command_line_shows_answer_warning(tmp_path, capsys):
    item = {"stem": "고르시오.", "points": 4, **CASES[0]["item"], "answer_text": "미토콘드리아"}
    (tmp_path / "a.json").write_text(json.dumps(exam([item]), ensure_ascii=False), encoding="utf-8")
    assert main([str(tmp_path / "a.json"), str(tmp_path / "a.hwpx"), "--answers"]) == 0
    assert "확인 필요: 1번: 정답은 ②인데" in capsys.readouterr().out


ENVIRONMENT = {"stem": "환경 요인에 해당하지 않는 것은?", "points": 4, "choices": ["빛의 세기", "이산화탄소 농도", "온도", "토양의 산성도"]}
TEXT_CASES = json.loads((Path(__file__).resolve().parents[2] / "packages/mcp-remote/tests/fixtures/hwpx-exam-answer-text.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("case", TEXT_CASES, ids=[case["name"] for case in TEXT_CASES])
def test_answer_number_is_compared_with_choice_text(case):
    """선지 번호 자리에 문항 번호를 적은 정답지가 나왔다 (Gemini 웹 호환 시험 문제 35, 2026-12-17). 같은 자료로 JS 도 본다."""
    raw = exam([{**ENVIRONMENT, **case["item"]}])
    if "error" in case:
        with pytest.raises(ExamError, match=re.escape(case["error"])):
            read_exam(raw)
        return
    parsed = read_exam(raw)
    assert parsed["items"][0]["answer"] == case["answer"]
    if case.get("missing"):
        with pytest.raises(ExamError, match="answer_text"):
            answer_text_gate(parsed)
    else:
        answer_text_gate(parsed)


def test_all_wrong_answers_are_told_at_once():
    with pytest.raises(ExamError) as error:
        read_exam(exam([{**ENVIRONMENT, "answer": 1, "answer_text": "온도"}, {**ENVIRONMENT, "answer": 2, "answer_text": "온도"}]))
    assert "1번째 문항" in str(error.value) and "2번째 문항" in str(error.value)


def test_answers_need_choice_text_but_student_paper_does_not(tmp_path, capsys):
    source = tmp_path / "문항.json"
    source.write_text(json.dumps(exam([{**ENVIRONMENT, "answer": 4}]), ensure_ascii=False), encoding="utf-8")
    assert main([str(source), str(tmp_path / "학생.hwpx")]) == 0
    assert main([str(source), str(tmp_path / "정답.hwpx"), "--answers"]) == 1
    assert "answer_text" in capsys.readouterr().out
    assert not (tmp_path / "정답.hwpx").exists()


def test_answers_are_told_back_with_choice_text(tmp_path, capsys):
    items = [{"stem": "쓰시오.", "points": 5, "answer": "모범"}, {**ENVIRONMENT, "answer": 4, "answer_text": "토양의 산성도"},
             {**ENVIRONMENT, "choices": ["가" * 60, "나"], "answer": 1, "answer_text": "가" * 60}]
    assert answer_lines(read_exam(exam(items))) == ["1번 ④ 토양의 산성도", f"2번 ① {'가' * 40}…"]
    source = tmp_path / "문항.json"
    source.write_text(json.dumps(exam(items), ensure_ascii=False), encoding="utf-8")
    assert main([str(source), str(tmp_path / "정답.hwpx"), "--answers"]) == 0
    assert "1번 ④ 토양의 산성도" in capsys.readouterr().out

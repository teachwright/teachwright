"""Teachpod 에서 옮긴 생성기 기능 시험: 정답지 줄, 글 서식 꼬리표, 쪽 설정, 표 칸 꾸밈, 그림, 학교급 부품."""

import json
import struct
import zipfile
import zlib
from xml.etree import ElementTree

import pytest

import make_worksheet
import make_worksheet_answer_rows as answer_rows
import make_worksheet_fmt
from test_make_worksheet import BLUE, DOC, FULL, answer_rows as sheet_rows, answer_sheet, strings, worksheet_blocks

HP = "{http://www.hancom.co.kr/hwpml/2011/paragraph}"
PRIVATE_PLANE = 0xF0000        # 생성기 안쪽 서식 표지 글자가 쓰는 영역. 파일에 남으면 안 된다


def document(parts, **fields):
    return {"subject": "과학", "unit": "식물", "title": "광합성", "goal": "목표", "closing": "none",
            "activities": [{"title": "활동 하나", "parts": parts}], **fields}


def tiny_png(path, width=40, height=20):
    def chunk(kind, data):
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)
    raw = b"".join(b"\x00" + b"\x2e\x6d\xb4" * width for _ in range(height))
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))
    return path


def build(tmp_path, doc, teacher=False):
    """(종료 코드, {zip 안 이름: 글}). 구역·머리 XML 이 파싱되는지도 본다."""
    source, out = tmp_path / "in.json", tmp_path / ("t.hwpx" if teacher else "s.hwpx")
    source.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    code = make_worksheet.main([str(source), str(out)] + (["--teacher"] if teacher else ["--allow-visible-answers"]))
    if code:
        return code, {}
    with zipfile.ZipFile(out) as package:
        entries = {name: package.read(name) for name in package.namelist()}
    for name in ("Contents/section0.xml", "Contents/header.xml"):
        ElementTree.fromstring(entries[name])
    return code, entries


def section(entries):
    return entries["Contents/section0.xml"].decode("utf-8")


# ---------------------------------------------------------------- 정답지 줄

ACTIVITY = document([
    {"kind": "text", "text": "식물은 [[광합성]]을 한다."},
    {"kind": "grid", "header": ["구분", "답"], "rows": [["가", {"answer": "표답", "explain": "표해설"}]]},
    {"kind": "columns", "widths": [50, 50], "cols": [
        [{"kind": "question", "number": 1, "item": {"kind": "O·X", "text": "맞나요?", "answer": "o"}}],
        [{"kind": "question", "number": 2, "item": {"kind": "선택형", "text": "고르기", "options": ["가", "나", "다"],
                                                   "answer": 3, "point": "기준"}}]]},
    {"kind": "lines", "count": 2},
    {"kind": "challenge", "text": "도전", "answer": "도전답\n채점: 두 가지를 쓰면 만점"},
])
ACTIVITY["activities"][0].update(model="예시", accept="인정", tip="지도", time="10분", point="채점")


def test_activity_rows_follow_the_sheet_order_and_numbering():
    rows = answer_rows.rows(ACTIVITY)
    assert [(row["no"], row["kind"]) for row in rows] == [
        ("1-1", "blank"), ("1-2", "slot"), ("1", "question"), ("2", "question"), ("도전", "challenge"),
        ("활동 1", "activity")]
    assert {row["group"] for row in rows} == {"활동 1 · 활동 하나"}


def test_rows_show_choice_text_upper_ox_and_split_scoring_line():
    shown = {row["no"]: row["show"] for row in answer_rows.rows(ACTIVITY)}
    assert shown["1"]["answer"] == "O"
    assert shown["2"] == {"answer": "③ 다", "explain": "", "point": "기준"}
    assert shown["도전"] == {"answer": "도전답", "explain": "", "point": "두 가지를 쓰면 만점"}
    assert shown["활동 1"]["answer"] == "예시\n인정 답안: 인정"
    assert shown["활동 1"]["explain"] == "지도 메모: 지도\n예상 시간: 10분"


def test_rows_carry_the_input_place_of_every_value():
    rows = {row["no"]: row for row in answer_rows.rows(ACTIVITY)}
    assert rows["1-1"]["paths"]["answer"] == "activities.0.parts.0.text#0"
    assert rows["1-2"]["paths"]["answer"] == "activities.0.parts.1.rows.0.1.answer"
    assert rows["2"]["paths"]["answer"] == "activities.0.parts.2.cols.1.0.item.answer"
    for row in rows.values():
        assert answer_rows.read(ACTIVITY, row["paths"]["answer"]) is not None


def test_blank_note_key_matches_the_editor_hash():
    assert answer_rows.note_hash("광합성") == "1533fiy"        # 편집기(ws-answers.js)와 같은 FNV-1a 값
    doc = document([{"kind": "text", "text": "[[광합성]]과 [[광합성]]",
                     "blank_notes": {"a1533fiy": {"explain": "첫 해설"}, "a1533fiy_2": {"point": "둘째 기준"}}}])
    first, second = answer_rows.rows(doc)
    assert (first["explain"], second["point"]) == ("첫 해설", "둘째 기준")


def test_concept_rows_number_blanks_terms_and_questions():
    doc = {"topics": [{"title": "주제", "rows": [{"label": "뜻", "lines": ["[[가]]와 [[나]]", "글"]}]}],
           "terms": [["[[용어]]", "풀이"]], "questions": [{"kind": "단답형", "text": "문항", "answer": "답"}],
           "challenge": {"text": "과제", "answer": "예시"}}
    rows = answer_rows.rows(doc)
    assert [row["no"] for row in rows] == ["개념 1", "개념 2", "용어 1", "1", "도전"]
    assert [row["group"] for row in rows] == ["개념 정리", "개념 정리", "용어 풀이", "형성평가", "도전 과제"]


def test_empty_writing_cells_make_no_row_but_questions_always_do():
    doc = document([{"kind": "lines", "count": 2}, {"kind": "question", "item": {"kind": "단답형", "text": "문항"}}])
    assert [row["kind"] for row in answer_rows.rows(doc)] == ["question"]


def test_rows_cli_prints_json(tmp_path, capsysbinary):
    source = tmp_path / "in.json"
    source.write_text(json.dumps(ACTIVITY, ensure_ascii=False), encoding="utf-8")
    assert answer_rows.main([str(source)]) == 0
    assert json.loads(capsysbinary.readouterr().out.decode("utf-8")) == answer_rows.rows(ACTIVITY)
    assert answer_rows.main([]) == 2


# ---------------------------------------------------------------- 교사용 정답지 파일

def test_answer_sheet_appears_only_in_teacher_version_and_starts_on_a_new_page():
    sheet = answer_sheet(make_worksheet.build_spec(FULL, teacher=True))
    assert [block["ws_answer_sheet"] for block in sheet] == ["break", "title", "info", "answers"]
    assert sheet[0]["type"] == "page_break"
    assert answer_sheet(make_worksheet.build_spec(FULL)) == []


def test_answer_sheet_uses_house_style_colors_without_a_theme():
    sheet = answer_sheet(make_worksheet.build_spec(FULL, teacher=True))
    used = {text.upper() for text in strings(sheet) if text.startswith("#") and len(text) == 7}
    assert used <= {make_worksheet.NAVY, make_worksheet.SKY, make_worksheet.TINT, "#FFFFFF", "#14213D", BLUE}


def test_long_answer_goes_to_the_activity_row_of_the_answer_sheet():
    doc = {**DOC, "activities": [{"title": "활동", "model": "길게 쓴 예시", "parts": [{"kind": "space"}]},
                                 {"title": "다음", "parts": [{"kind": "lines", "count": 1}]}]}
    spec = make_worksheet.build_spec(doc, teacher=True)
    assert sheet_rows(spec)["활동 1"][0] == "길게 쓴 예시"        # 예시 답안은 학습지 쪽이 아니라 정답지 줄에 든다
    (table,) = answer_sheet(spec, "answers")
    answer = next(row[1] for row in table["rows"] if row[0]["text"] == "활동 1")
    assert answer["color"] == BLUE and answer["bold"] is True
    assert "길게 쓴 예시" not in "\n".join(strings(worksheet_blocks(spec)))


def test_answer_sheet_head_has_curriculum_and_standards():
    doc = {**DOC, "curriculum": "2022 개정", "standards": ["[9수01-01] 문장", "[9수01-02] 문장"]}
    (head,) = answer_sheet(make_worksheet.build_spec(doc, teacher=True), "info")      # 정답지 머리로 옮겼다
    assert [row[0]["text"] for row in head["rows"]] == ["교육과정", "성취기준"]
    assert [row[1]["text"] for row in head["rows"]] == ["2022 개정", "[9수01-01] 문장\n[9수01-02] 문장"]


def test_teacher_file_has_the_answer_sheet_and_student_file_does_not(tmp_path):
    _, student = build(tmp_path, ACTIVITY)
    _, teacher = build(tmp_path, ACTIVITY, teacher=True)
    assert "정답과 해설" in section(teacher) and "정답과 해설" not in section(student)
    for secret in ("표답", "표해설", "도전답", "예시", "지도"):
        assert secret in section(teacher) and secret not in section(student)
    assert 'pageBreak="1"' in section(teacher)


def test_teacher_sheet_rows_given_in_the_input_are_used_as_is():
    doc = {**ACTIVITY, "teacher_sheet": [{"no": "가", "group": "묶음", "show": {"answer": "넣은 답"}}]}
    spec = make_worksheet.build_spec(doc, teacher=True)
    table = next(block for block in spec["blocks"] if block.get("ws_answer_sheet") == "answers")
    assert [cell["text"] for cell in table["rows"][2]] == ["가", "넣은 답", "", ""]
    assert "teacher_sheet" not in json.dumps(make_worksheet.build_spec(doc), ensure_ascii=False)


# ---------------------------------------------------------------- 글 서식 꼬리표와 쪽 설정

def test_format_tags_become_character_shapes_and_leave_no_marks(tmp_path):
    doc = document([{"kind": "text", "text": "식물은 {[c=#C62828;u]}빛{[/]}을 쓴다.", "fmt": {"al": "left", "lh": 180}}])
    code, entries = build(tmp_path, doc)
    text = section(entries)
    assert code == 0 and "빛" in text and "{[" not in text
    assert not [char for char in text if ord(char) >= PRIVATE_PLANE]
    assert 'textColor="#C62828"' in entries["Contents/header.xml"].decode("utf-8")


def test_documents_without_new_keys_are_not_touched_by_the_format_layer():
    doc = document([{"kind": "text", "text": "보통 글"}])
    changed, found = make_worksheet_fmt.apply_fmt(doc)
    assert changed == doc and not found


def test_font_table_keeps_hancom_fonts_and_substitutes():
    table = make_worksheet_fmt.font_table()
    assert table["함초롬바탕"] == {"face": "함초롬바탕", "sub": "바탕", "group": "hwp"}
    assert all(table.get(info["sub"], {"group": "hwp"})["group"] == "hwp" for info in table.values())   # 대체 글꼴은 한글에 늘 있는 글꼴


def test_page_header_and_footer_are_written_as_editable_text(tmp_path):
    doc = document([{"kind": "text", "text": "글"}], page={"header": "머리말 글", "footer": "꼬리말 글", "margin": "narrow"})
    _, entries = build(tmp_path, doc)
    assert "머리말 글" in section(entries) and "꼬리말 글" in section(entries)
    _, plain = build(tmp_path, document([{"kind": "text", "text": "글"}]))
    assert "머리말 글" not in section(plain)


# ---------------------------------------------------------------- 표 칸 꾸밈, 그림

def test_grid_cells_can_merge_and_take_a_fill(tmp_path):
    grid = {"kind": "grid", "header": ["구분", "답"], "head_rows": 1, "widths": [30, 70],
            "rows": [[{"text": "가", "bg": "#DCE9F7", "rs": 2}, {"answer": "표답"}], [{"m": 1}, "글"]]}
    spec = make_worksheet.build_spec(document([grid]))
    table = spec["blocks"][-1]
    assert table["rows"][1][0]["rowspan"] == 2 and len(table["rows"][2]) == 1       # 가려진 자리는 칸을 만들지 않는다
    _, entries = build(tmp_path, document([grid]))
    assert 'faceColor="#DCE9F7"' in entries["Contents/header.xml"].decode("utf-8")


def test_image_part_is_embedded_as_bindata(tmp_path):
    picture = tiny_png(tmp_path / "pic.png")
    part = {"kind": "image", "src": "pic.png", "src_file": str(picture), "w": 40, "al": "center", "credit": "출처 글"}
    _, entries = build(tmp_path, document([part]))
    assert [name for name in entries if name.startswith("BinData/")] == ["BinData/wsimg1.png"]
    assert "출처 글" in section(entries) and f"{HP}pic" in {e.tag for e in ElementTree.fromstring(section(entries)).iter()}


def test_missing_image_becomes_a_note_instead_of_failing(tmp_path, capsys):
    part = {"kind": "image", "src": "none.png", "src_file": str(tmp_path / "none.png"), "w": 40}
    code, entries = build(tmp_path, document([part]))
    assert code == 0 and "그림을 찾지 못했어요" in section(entries)
    assert "확인" in capsys.readouterr().err
    assert not [name for name in entries if name.startswith("BinData/")]


# ---------------------------------------------------------------- 학교급 부품

def test_notebook_has_sample_letters_over_empty_squares():
    spec = make_worksheet.build_spec(document([{"kind": "notebook", "words": ["씨앗", "떡잎"]}]))
    top, upper, lower = spec["blocks"][-1]["rows"]
    assert [cell["text"] for cell in top if cell.get("colspan") == 2] == list("씨앗떡잎")
    assert len(upper) == len(lower) == 8 and all(cell["text"] == "" for cell in upper + lower)


def test_notebook_refuses_too_many_letters():
    with pytest.raises(ValueError, match="notebook"):
        make_worksheet.build_spec(document([{"kind": "notebook", "words": ["가" * 13]}]))


@pytest.mark.parametrize("teacher", [False, True])
def test_pictures_show_the_answer_only_for_the_teacher(teacher):
    part = {"kind": "pictures", "items": [{"text": "꽃", "answer": "비밀번호"}, {"text": "잎"}]}
    spec = make_worksheet.build_spec(document([part]), teacher=teacher)
    sheet = [block for block in spec["blocks"] if not block.get("ws_answer_sheet")]
    assert ("비밀번호" in json.dumps(sheet, ensure_ascii=False)) is teacher
    assert "그림 붙이는 곳" in json.dumps(sheet, ensure_ascii=False)


@pytest.mark.parametrize("item", [
    {"kind": "O·X", "text": "맞나요?", "answer": "O", "boxes": True},
    {"kind": "단답형", "text": "낱말?", "answer": "잎", "cells": 3},
    {"kind": "선택형", "text": "고르기", "view": ["ㄱ. 가", "ㄴ. 나"], "options": ["ㄱ", "ㄴ"], "answer": 1},
    {"kind": "선택형", "text": "그림 고르기", "pictures": True, "options": ["꽃", "잎"], "answer": 2},
])
def test_school_level_question_shapes_write_valid_files(item, tmp_path):
    doc = document([{"kind": "question", "number": 1, "item": item}])
    for teacher in (False, True):
        code, entries = build(tmp_path, doc, teacher)
        assert code == 0 and item["text"] in section(entries)


def test_view_box_is_printed_with_its_label():
    item = {"kind": "선택형", "text": "고르기", "view": ["ㄱ. 가", "ㄴ. 나"], "options": ["ㄱ", "ㄴ"], "answer": 1}
    text = json.dumps(make_worksheet.build_spec(document([{"kind": "question", "item": item}])), ensure_ascii=False)
    assert "〈보기〉" in text and "ㄱ. 가" in text

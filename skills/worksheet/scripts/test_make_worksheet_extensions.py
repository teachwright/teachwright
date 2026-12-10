"""활동지 확장 시험: 기존 출력 보존, 두 단의 합친 칸, 답 보호, 테마와 쪽 수 경고."""

import hashlib
import json
import re
import zipfile
from copy import deepcopy
from pathlib import Path

import pytest

import make_worksheet as worksheet
import make_worksheet_theme as theme
from make_hwpx_cells import layout_table


def document(parts, **fields):
    return {"subject": "과학", "unit": "물질", "title": "확장 시험", "goal": "목표", "closing": "none",
            "activities": [{"title": "활동", "parts": parts}], **fields}


def cells(spec):
    return [cell for block in spec["blocks"] if block["type"] == "table" for row in block["rows"] for cell in row]


def text(spec):
    return json.dumps(spec, ensure_ascii=False)


def package(spec, tmp_path, name="result.hwpx"):
    path = tmp_path / name
    worksheet.render_hwpx(spec, path)
    with zipfile.ZipFile(path) as archive:
        return {name: archive.read(name) for name in archive.namelist()}


SNAPSHOTS = json.loads(Path(__file__).with_name("worksheet_legacy_snapshot.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("case", SNAPSHOTS, ids=[f"{c['이름']}-{c['교사용']}" for c in SNAPSHOTS])
def test_legacy_spec_and_package_are_unchanged(case, tmp_path):
    spec = worksheet.build_spec(case["입력"], case["교사용"])
    assert spec == case["명세"]
    entries = package(spec, tmp_path)
    for name, expected in case["묶음해시"].items():
        assert hashlib.sha256(entries[name]).hexdigest() == expected, name
    metadata = entries["Contents/content.hpf"].decode("utf-8")
    normalized = re.sub(r'(<opf:meta name="(?:CreatedDate|ModifiedDate|date)" content="text">).*?(</opf:meta>)',
                        r'\1[시각]\2', metadata)
    assert hashlib.sha256(normalized.encode("utf-8")).hexdigest() == case["메타데이터해시"]


@pytest.mark.parametrize("align", ["left", "center"])
def test_document_alignment_applies_to_text_and_all_activity_cells(align):
    parts = [{"kind": "text", "text": "문장 [[답]]"}, {"kind": "card", "label": "개념", "text": "내용"},
             {"kind": "grid", "header": ["가", "나"], "rows": [["값", ""]]},
             {"kind": "lines", "count": 2}, {"kind": "space", "lines": 2},
             {"kind": "frame", "starter": "시작", "lines": 2},
             {"kind": "source", "text": "자료"}, {"kind": "labels", "rows": [["이름", "글"]]}]
    spec = worksheet.build_spec(document(parts, align=align))
    assert all(cell["align"] == align for cell in cells(spec))


def test_part_alignment_overrides_document_and_survives_blank_conversion():
    spec = worksheet.build_spec(document([
        {"kind": "text", "text": "문장 [[답]]", "align": "center"},
        {"kind": "lines", "count": 1, "align": "center"}], align="left"))
    assert all(cell["align"] == "center" for block in spec["blocks"][-2:] for row in block["rows"] for cell in row)


@pytest.mark.parametrize("value", ["right", "왼쪽", 1])
def test_bad_alignment_is_rejected(value):
    with pytest.raises(ValueError, match="align"):
        worksheet.build_spec(document([], align=value))


def test_page_break_part_and_activity_boundary_keep_their_position(tmp_path):
    doc = document([{"kind": "text", "text": "앞"}, {"kind": "page_break"}, {"kind": "text", "text": "뒤"}])
    doc["activities"].append({"title": "다음", "page_break_before": True})
    spec = worksheet.build_spec(doc)
    positions = [i for i, block in enumerate(spec["blocks"]) if block["type"] == "page_break"]
    assert len(positions) == 2
    assert spec["blocks"][positions[0] - 1]["text"] == "앞"
    assert spec["blocks"][positions[0] + 1]["text"] == "뒤"
    assert all(spec["blocks"][i] == {"type": "page_break"} for i in positions)
    assert package(spec, tmp_path)["Contents/section0.xml"].count(b'pageBreak="1"') == 2


def test_columns_keep_both_sides_as_editable_cells_and_align_overrides(tmp_path):
    part = {"kind": "columns", "widths": [62, 38], "cols": [
        [{"kind": "card", "label": "왼쪽", "text": "자료 [[비밀]]"},
         {"kind": "grid", "header": ["이름", "값"], "rows": [["가", {"answer": "숨은답", "lines": 2}]]}],
        [{"kind": "text", "text": "오른쪽", "align": "center"}, {"kind": "lines", "count": 5}]]}
    original = deepcopy(part)
    spec = worksheet.build_spec(document([part], align="left"))
    block = spec["blocks"][-1]
    parsed, columns = layout_table(block["rows"], 0)
    assert columns >= 5
    assert any(cell.rowspan > 1 for cell in parsed)
    right = next(cell for row in block["rows"] for cell in row if cell.get("text") == "오른쪽")
    assert right["align"] == "center"
    assert "비밀" not in text(spec) and "숨은답" not in text(spec)
    assert "비밀" in text(worksheet.build_spec(document([part]), teacher=True))
    assert part == original
    package(spec, tmp_path)


@pytest.mark.parametrize("cols", [[[], []], [[{"kind": "text", "text": "왼쪽"}], []],
                                 [[], [{"kind": "lines", "count": 2}]]])
def test_columns_allow_empty_sides(cols, tmp_path):
    spec = worksheet.build_spec(document([{"kind": "columns", "cols": cols}]))
    layout_table(spec["blocks"][-1]["rows"], 0)
    package(spec, tmp_path)


def test_columns_preserve_short_intervals_in_actual_hwpx_row_heights():
    from make_hwpx_cells import _row_heights
    part = {"kind": "columns", "cols": [[{"kind": "text", "text": "짧은 문장"},
            {"kind": "lines", "count": 1}], [{"kind": "lines", "count": 3}]]}
    spec = worksheet.build_spec(document([part]))
    block = spec["blocks"][-1]
    parsed, _ = layout_table(block["rows"], 0)
    height = sum(_row_heights(parsed, len(block["rows"]), 1800)) / 75
    assert 95 <= height <= 98


def test_columns_inherit_parent_alignment_and_preserve_child_override():
    part = {"kind": "columns", "align": "left", "cols": [[{"kind": "text", "text": "왼쪽"}],
              [{"kind": "text", "text": "가운데", "align": "center"}]]}
    found = {cell.get("text"): cell.get("align") for cell in cells(worksheet.build_spec(document([part])))}
    assert found["왼쪽"] == "left" and found["가운데"] == "center"


@pytest.mark.parametrize("part", [
    {"kind": "columns", "cols": [[]]}, {"kind": "columns", "cols": [[], []], "widths": [0, 1]},
    {"kind": "columns", "cols": [[{"kind": "page_break"}], []]},
    {"kind": "columns", "cols": [[{"kind": "lines", "count": 1, "fill": True}], []]}])
def test_invalid_columns_are_rejected(part):
    with pytest.raises(ValueError, match="columns"):
        worksheet.build_spec(document([part]))


@pytest.mark.parametrize("kind", ["선택형", "단답형", "O·X", "서술형"])
def test_questions_reuse_quiz_layout_and_hide_answers(kind, tmp_path):
    item = {"kind": kind, "text": "물음 [[비밀빈칸]]", "options": ["첫째", "둘째"],
            "answer": 2 if kind == "선택형" else "비밀답", "explain": "비밀해설", "lines": 2}
    doc = document([{"kind": "question", "number": 3, "item": item}])
    student, teacher = worksheet.build_spec(doc), worksheet.build_spec(doc, True)
    assert all(secret not in text(student) for secret in ("비밀빈칸", "비밀답", "비밀해설"))
    assert "비밀해설" in text(teacher)
    assert "비밀빈칸" in text(teacher)
    if kind == "선택형":
        assert '"underline": true' in text(teacher)
    if kind in ("서술형", "단답형"):
        assert "비밀답" in text(teacher)
    package(student, tmp_path)
    package(teacher, tmp_path, "teacher.hwpx")


def test_question_inside_columns_keeps_options_and_teacher_answer(tmp_path):
    parts = [{"kind": "columns", "cols": [[{"kind": "question", "number": 1,
              "item": {"kind": "선택형", "text": "옳은 것은?", "options": ["가", "나"], "answer": 1}}],
              [{"kind": "question", "number": 2, "item": {"kind": "단답형", "text": "쓰세요", "answer": "정답"}}]]}]
    spec = worksheet.build_spec(document(parts, align="left"), True)
    assert "정답" in text(spec)
    assert "① 가" in text(spec)
    assert not worksheet.unanswered(document(parts))
    package(spec, tmp_path)


def test_question_shapes_fit_their_cells_in_narrow_columns():
    part = {"kind": "columns", "widths": [62, 38], "cols": [[], [{"kind": "question", "item": {
        "kind": "단답형", "text": "쓰세요", "answer": "정답"}}]]}
    block = worksheet.build_spec(document([part]))["blocks"][-1]
    parsed, _ = layout_table(block["rows"], 0)
    for item in parsed:
        width = sum(block["widths"][item.col:item.col + item.colspan])
        for piece in item.content:
            if isinstance(piece, dict) and "shape" in piece:
                assert piece["w"] <= width + 0.01


@pytest.mark.parametrize("goal", [None, "", []])
def test_goal_is_optional_and_does_not_leave_a_row(goal):
    doc = document([], goal=goal)
    if goal is None:
        del doc["goal"]
    spec = worksheet.build_spec(doc)
    assert "학습 목표" not in text(spec)
    assert len(spec["blocks"]) == 3


def test_header_date_info_score_and_frame_name():
    spec = worksheet.build_spec(document([], goal=None, date=True, score=True,
                                         info={"교과서": "110~113쪽", "모둠": ["가", "나"]}, frame_name="탐구형"))
    shown = text(spec)
    assert all(value in shown for value in ("날짜:", "월", "점수", "110~113쪽", "교과서", "모둠", "탐구형"))
    assert "학습 목표" not in shown


@pytest.mark.parametrize("extra", [{"info": []}, {"date": 42}, {"score": {}}])
def test_invalid_header_fields_are_rejected(extra):
    with pytest.raises(ValueError):
        worksheet.build_spec(document([], **extra))


def test_inline_check_and_stars_stay_in_body_order():
    spec = worksheet.build_spec(document([{"kind": "check", "items": ["첫 확인", "둘째 확인"]},
                {"kind": "stars", "text": "별 평가"}, {"kind": "text", "text": "마지막"}]))
    shown = text(spec)
    assert shown.index("□  첫 확인") < shown.index("별 평가") < shown.index("마지막")
    assert worksheet.STARS in shown
    assert "도달 점검" not in shown


@pytest.mark.parametrize("mode", theme.SHAPES["head"])
def test_all_nine_header_shapes_generate_hwpx(mode, tmp_path):
    spec = worksheet.build_spec(document([], theme={"head": mode, "title_font": "함초롬바탕"}))
    package(spec, tmp_path)


@pytest.mark.parametrize("mode", theme.SHAPES["section"])
def test_section_modes_generate_distinct_editable_headers(mode, tmp_path):
    look = theme.Look.from_theme({"section": mode, "main": "#234567", "accent": "#F0C000"})
    block = worksheet._section(1, "소제목", look)
    if mode.startswith("s_"):       # 꾸밈 소제목: 번호 칸 없이 제목 칸 하나(글 조각)
        assert [piece["run"] for piece in block["rows"][0][0]["content"]] == ["소제목"]
    else:
        assert block["rows"][0][1]["text"] == "소제목"
    if mode in ("band", "dark_band"):
        assert block["rows"][0][1]["fill"] == look.dark
    if mode == "tag":
        assert block["rows"][0][0]["fill"] == look.accent
    if mode == "number01":
        assert block["rows"][0][0]["text"] == "01"
    package(worksheet.build_spec(document([], theme={"section": mode})), tmp_path)


@pytest.mark.parametrize("mode", theme.SHAPES["number"])
def test_number_modes_apply_to_section_and_question(mode, tmp_path):
    spec = worksheet.build_spec(document([{"kind": "question", "number": 2,
                 "item": {"kind": "단답형", "text": "물음"}}], theme={"number": mode}))
    package(spec, tmp_path)
    if mode == "paren":
        assert "(1)" in text(spec) and "(2)" in text(spec)
    if mode == "big01":
        assert "01" in text(spec) and "02" in text(spec)
    if mode in ("box_outline", "box_filled"):
        number = spec["blocks"][4]["rows"][0][0]["content"][0]
        assert number["shape"] == "rect"


@pytest.mark.parametrize("mode", ["dark", "tint", "lines"])
def test_table_head_modes(mode, tmp_path):
    spec = worksheet.build_spec(document([{"kind": "grid", "header": ["가", "나"], "rows": [["", ""]]}],
                                          theme={"main": "#234567", "tint": "#EEF0FF", "table_head": mode}))
    head = spec["blocks"][-1]["rows"][0][0]
    if mode == "dark":
        assert head["fill"] == "#234567" and head["color"] == "#FFFFFF"
    elif mode == "tint":
        assert head["fill"] == "#EEF0FF"
    else:
        assert "fill" not in head and set(head["edges"]) == {"bottom"}
    package(spec, tmp_path)


def test_scale_and_line_height_are_independent_and_notebook_edges_are_colored():
    spec = worksheet.build_spec(document([{"kind": "text", "text": "설명"}, {"kind": "lines", "count": 2}],
                theme={"scale": 1.35, "line_px": 34, "line": "#AABBCC", "margin_line": "#DD9999"}))
    line = spec["blocks"][-1]["rows"][0][0]
    assert "size" not in line           # 빈 쓰기 줄은 글자 크기를 키우지 않는다(키우면 한글이 줄을 늘려 쪽이 넘친다)
    assert spec["blocks"][-2]["size"] == 13.5       # 글이 있는 곳만 scale 만큼 커진다
    assert line["lines"] == 0 and line["height_px"] == 34
    assert line["edges"]["bottom"][2] == "#AABBCC"
    assert line["edges"]["left"][2] == "#DD9999"


def test_theme_colors_are_not_remapped_when_they_match_a_different_default_color():
    # 주색을 기본 보조색(BLUE)으로, 옅은 색을 기본 주색(NAVY)으로 줘도 한 번만 바뀐다
    spec = worksheet.build_spec(document([{"kind": "lines", "count": 1}], theme={
        "main": worksheet.ACCENT, "tint": worksheet.NAVY, "line": "#123456"}))
    assert spec["blocks"][0]["rows"][1][0]["edges"]["bottom"][2] == worksheet.ACCENT      # 테마 머리: 주색 밑줄
    assert spec["blocks"][2]["rows"][0][0]["fill"] == worksheet.NAVY
    assert spec["blocks"][-1]["rows"][0][0]["edge_color"] == "#123456"


def test_big_title_uses_title_font_and_question_uses_requested_ink():
    parts = [{"kind": "question", "item": {"kind": "단답형", "text": "물음"}}]
    spec = worksheet.build_spec(document(parts, theme={"head": "big_title", "title_font": "바탕",
                    "body_font": "돋움", "ink": "#112233"}))
    assert spec["blocks"][0]["rows"][1][0]["font"] == "batang"
    assert spec["blocks"][4]["rows"][0][1]["color"] == "#112233"


@pytest.mark.parametrize("face", list(theme.FACES))
def test_requested_fonts_are_written_and_renderer_restores_global_defaults(face, tmp_path, monkeypatch):
    monkeypatch.setattr(theme, "_font_installed", lambda value: True)
    before = dict(worksheet.make_hwpx.EXTRA_FACES)
    spec = worksheet.build_spec(document([{"kind": "text", "text": "본문"}],
                                         theme={"title_font": face, "body_font": face}))
    header = package(spec, tmp_path)["Contents/header.xml"].decode("utf-8")
    assert f'face="{face}"' in header
    assert worksheet.make_hwpx.EXTRA_FACES == before


def test_missing_nanum_font_warns_and_falls_back(monkeypatch, tmp_path):
    monkeypatch.setattr(theme, "_font_installed", lambda face: False)
    spec = worksheet.build_spec(document([], theme={"font_title": "나눔고딕", "font_body": "나눔고딕"}))
    assert len(spec["notes"]) == 1
    assert spec["notes"][0].startswith("확인:") and "맑은 고딕" in spec["notes"][0]
    assert spec["font_faces"]["nanum_gothic"] == "맑은 고딕"
    assert 'face="나눔고딕"' not in package(spec, tmp_path)["Contents/header.xml"].decode("utf-8")


def test_legacy_package_still_matches_after_rendering_custom_fonts(tmp_path):
    package(worksheet.build_spec(document([], theme={"body_font": "돋움"})), tmp_path, "theme.hwpx")
    case = SNAPSHOTS[0]
    entries = package(worksheet.build_spec(case["입력"]), tmp_path)
    assert all(hashlib.sha256(entries[name]).hexdigest() == value for name, value in case["묶음해시"].items())


def test_renderer_restores_fonts_after_failure(tmp_path, monkeypatch):
    import make_hwpx_design
    faces, allowed = worksheet.make_hwpx.EXTRA_FACES, make_hwpx_design.FONTS
    def fail(spec, path):
        raise OSError("시험용 저장 실패")
    monkeypatch.setattr(worksheet.make_hwpx, "build_hwpx", fail)
    with pytest.raises(OSError, match="시험용"):
        package(worksheet.build_spec(document([], theme={"body_font": "돋움"})), tmp_path)
    assert worksheet.make_hwpx.EXTRA_FACES is faces
    assert make_hwpx_design.FONTS is allowed


@pytest.mark.parametrize("empty_theme", [None, {}])
def test_empty_theme_keeps_legacy_spec(empty_theme):
    case = SNAPSHOTS[0]
    assert worksheet.build_spec({**case["입력"], "theme": empty_theme}) == case["명세"]


@pytest.mark.parametrize("value", [[], {"main": "blue"}, {"scale": 0}, {"scale": True}, {"line_px": -1},
                                   {"body_font": "없는글꼴"}, {"head": "알수없음"}, {"fonts": []}])
def test_bad_themes_are_rejected(value):
    with pytest.raises(ValueError, match="theme"):
        worksheet.build_spec(document([], theme=value))


@pytest.mark.parametrize("head,section", [("rule", "band"), ("double", "rule"), ("bar", "tag"),
     ("box", "tag"), ("split", "index"), ("open", "underline"), ("official", "underline"),
     ("notebook", "tag"), ("plain", "band")])
def test_nested_variant_shapes_are_supported(head, section, tmp_path):
    spec = worksheet.build_spec(document([], theme={"colors": {"main": "#234567"},
                "fonts": {"title": "바탕", "body": "돋움"}, "shape": {"head": head, "sec": section,
                "table": "line", "num": "box"}}))
    package(spec, tmp_path)


def test_overflow_warns_only_when_pages_upper_bound_is_exceeded():
    large = document([{"kind": "lines", "count": 40}, {"kind": "lines", "count": 40}], pages=1)
    assert any(note.startswith("확인:") and "상한 1쪽" in note for note in worksheet.build_spec(large)["notes"])
    assert "notes" not in worksheet.build_spec(document([], pages=1))
    del large["pages"]
    assert "notes" not in worksheet.build_spec(large)


def test_explicit_page_break_counts_toward_pages_limit():
    parts = [{"kind": "page_break"}, {"kind": "text", "text": "둘째 쪽"}]
    assert "notes" in worksheet.build_spec(document(parts, pages=1))
    assert "notes" not in worksheet.build_spec(document(parts, pages=2))


@pytest.mark.parametrize("pages", [0, -1, True, 1.5, "2"])
def test_invalid_page_limit_is_rejected(pages):
    with pytest.raises(ValueError, match="pages"):
        worksheet.build_spec(document([], pages=pages))


@pytest.mark.parametrize("kind", ["lines", "space"])
def test_fill_extends_last_writing_area_without_leaking_answer(kind, tmp_path):
    part = {"kind": kind, "count": 2, "lines": 2, "answer": "비밀답", "fill": True}
    spec = worksheet.build_spec(document([part]))
    last = spec["blocks"][-1]
    assert "fill_to_page" not in text(spec)
    assert "비밀답" not in text(spec)
    assert len(last["rows"]) > 2 if kind == "lines" else last["rows"][-1][0]["height_px"] > 64
    package(spec, tmp_path)


def test_fill_must_be_at_page_end():
    with pytest.raises(ValueError, match="fill"):
        worksheet.build_spec(document([{"kind": "space", "lines": 2, "fill": True},
                                        {"kind": "text", "text": "뒷글"}]))


def test_main_reports_font_and_page_warnings(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(theme, "_font_installed", lambda face: False)
    doc = document([{"kind": "page_break"}], pages=1, theme={"body_font": "나눔명조"})
    source = tmp_path / "input.json"
    source.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    assert worksheet.main([str(source), str(tmp_path / "output.hwpx")]) == 0
    stderr = capsys.readouterr().err
    assert "확인:" in stderr and "나눔명조" in stderr and "상한 1쪽" in stderr

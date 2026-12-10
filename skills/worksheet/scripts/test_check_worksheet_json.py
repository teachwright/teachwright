"""check_worksheet_json.py 시험: 규칙마다 하나 이상. 예시 글은 모두 지어낸 것이다."""

import copy
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_worksheet_json as chk  # noqa: E402
import make_worksheet  # noqa: E402


def doc_with(*parts, **extra):
    return {"subject": "과학", "unit": "단원", "title": "시험", "activities": [{"title": "활동", "parts": list(parts)}], **extra}


def text_of(result):
    return result["activities"][0]["parts"][0]["text"]


def grid_of(result):
    return result["activities"][0]["parts"][0]


# ---------- 깨끗한 입력 · 입력 보존 ----------

def test_깨끗한_입력은_알림_없이_같은_값():
    doc = doc_with({"kind": "text", "text": "식물은 {[c=#C62828;u]}빛{[/]}을 쓴다."},
                   {"kind": "grid", "header": ["가", "나"], "rows": [["a", "b"]]},
                   page={"margin": "narrow", "header": "머리말"})
    result, notes = chk.clean(doc)
    assert notes == []
    assert result == doc


def test_입력_객체를_바꾸지_않는다():
    doc = doc_with({"kind": "text", "text": "{[z=99]}글{[/]}", "fmt": {"text": {"lh": 999}}}, page={"margin": "x"})
    before = copy.deepcopy(doc)
    result, notes = chk.clean(doc, "초1-2")
    assert doc == before
    assert notes and result != doc


# ---------- 꼬리표 ----------

def test_틀린_꼬리표_값은_버린다():
    result, notes = chk.clean(doc_with({"kind": "text", "text": "{[c=빨강;z=11;f=없는글씨체;i]}글{[/]}"}))
    assert text_of(result) == "{[z=11;i]}글{[/]}"
    assert notes[0].startswith("고침:")


def test_흐린_글자색과_범위_밖_크기는_버리고_값이_없으면_꼬리표를_지운다():
    result, _ = chk.clean(doc_with({"kind": "text", "text": "{[c=#EEEEEE;z=99]}글{[/]}"}))
    assert text_of(result) == "글"


def test_크기는_반_단위로_맞춘다():
    result, _ = chk.clean(doc_with({"kind": "text", "text": "{[z=11.3]}글{[/]}"}))
    assert text_of(result) == "{[z=11.5]}글{[/]}"


def test_짝_없는_표기와_겹침을_정리한다():
    result, _ = chk.clean(doc_with({"kind": "text", "text": "{[i]}앞 {[u]}뒤{[/]} 끝 {[/]}"}))
    assert text_of(result) == "{[i]}앞 {[/]}{[u]}뒤{[/]} 끝 "
    result, _ = chk.clean(doc_with({"kind": "text", "text": "열기만 {[i]}있음"}))
    assert text_of(result) == "열기만 있음"


def test_줄을_넘는_꼬리표는_줄마다_따로_이웃한_같은_꼬리표는_합친다():
    result, _ = chk.clean(doc_with({"kind": "text", "text": "{[i]}가\n나{[/]}"}))
    assert text_of(result) == "{[i]}가{[/]}\n{[i]}나{[/]}"
    result, _ = chk.clean(doc_with({"kind": "text", "text": "{[i]}가{[/]}{[i]}나{[/]}"}))
    assert text_of(result) == "{[i]}가나{[/]}"


def test_꼬리표처럼_안_생긴_글은_그대로():
    result, notes = chk.clean(doc_with({"kind": "text", "text": "좌표 {[1,2]} 와 {[/]} 없음"}))
    assert text_of(result) == "좌표 {[1,2]} 와  없음"
    assert notes


def test_위_아래_첨자는_함께_못_쓴다():
    result, _ = chk.clean(doc_with({"kind": "text", "text": "{[sup;sub;k=5]}2{[/]}"}))
    assert text_of(result) == "{[sup;k=5]}2{[/]}"


# ---------- fmt ----------

def test_fmt_범위_밖_숫자는_고치거나_버린다():
    fmt = {"text": {"al": "middle", "lh": 148, "ml": 20, "z": 3, "f": "없는체", "c": "#FFFF00", "sb": 12.3}}
    result, notes = chk.clean(doc_with({"kind": "text", "text": "글", "fmt": fmt}))
    assert grid_of(result)["fmt"] == {"text": {"lh": 150, "sb": 12.5}}
    assert any("fmt" in n for n in notes)


def test_fmt_통째로_틀리면_키를_지운다():
    result, _ = chk.clean(doc_with({"kind": "text", "text": "글", "fmt": {"text": {"al": "x"}, "잘못 경로": {"al": "left"}}}))
    assert "fmt" not in grid_of(result)


def test_모르는_글씨체_버리기와_아는_글씨체_남기기():
    fmt = {"text": {"f": "맑은 고딕"}, "title": {"f": "없는 글씨체"}}
    result, _ = chk.clean(doc_with({"kind": "text", "text": "글", "fmt": fmt}))
    assert grid_of(result)["fmt"] == {"text": {"f": "맑은 고딕"}}


# ---------- 표 ----------

def test_표_칸_합치기가_표_밖으로_나가면_줄인다():
    grid = {"kind": "grid", "header": ["가", "나"], "rows": [[{"text": "x", "cs": 5}, {"text": "y"}]], "head_rows": 1}
    result, notes = chk.clean(doc_with(grid))
    cell = grid_of(result)["rows"][0][0]
    assert cell["cs"] == 2 and "rs" not in cell
    assert grid_of(result)["rows"][0][1] == {"m": 1}
    assert any("표" in n for n in notes)


def test_합친_칸이_겹치면_뒤_칸을_줄인다():
    grid = {"kind": "grid", "rows": [[{"text": "a", "cs": 2}, {"text": "b", "cs": 2}, "c"], ["d", "e", "f"]]}
    rows = grid_of(chk.clean(doc_with(grid))[0])["rows"]
    assert rows[0][0]["cs"] == 2 and rows[0][1] == {"m": 1} and rows[0][2] == "c"


def test_주인_없는_가려진_칸은_빈_글_칸이_된다():
    grid = {"kind": "grid", "rows": [[{"m": 1}, "b"]], "head_rows": 0}
    assert grid_of(chk.clean(doc_with(grid))[0])["rows"][0][0] == {"text": ""}


def test_표_값_정리_head_rows_row_lines_widths_선():
    grid = {"kind": "grid", "header": ["가", "나"], "head_rows": 7, "row_lines": [0, 99, "x", 3], "widths": [1, 3],
            "rows": [[{"text": "a", "bg": "빨강", "al": "x", "b": False, "bd": {"t": ["SOLID", 0.33, "#112233"], "r": ["곡선", 1, "#000000"]}}, "b"],
                     ["c", "d"]]}
    out = grid_of(chk.clean(doc_with(grid))[0])
    assert "head_rows" not in out
    assert out["row_lines"] == [1, 10]
    assert out["widths"] == [25.0, 75.0]
    cell = out["rows"][0][0]
    assert "bg" not in cell and "al" not in cell and "b" not in cell
    assert cell["bd"] == {"t": ["SOLID", 0.3, "#112233"]}


def test_맞닿은_선은_뒤_칸의_값으로_맞춘다():
    line = ["SOLID", 0.5, "#112233"]
    grid = {"kind": "grid", "rows": [[{"text": "a", "bd": {"r": line}}, "b"]], "head_rows": 0}
    out = grid_of(chk.clean(doc_with(grid))[0])["rows"][0]
    assert out[1]["bd"]["l"] == line


def test_옛_표는_건드리지_않는다():
    grid = {"kind": "grid", "header": ["가"], "rows": [["a", "b", "c"]], "widths": [1, 2, 3]}
    result, notes = chk.clean(doc_with(grid))
    assert result["activities"][0]["parts"][0] == grid and notes == []


def test_표_칸_그림은_너비를_고치고_경로가_없으면_지운다():
    grid = {"kind": "grid", "rows": [[{"text": "a", "img": {"src_file": "a.png", "w": 500}}, {"text": "b", "img": {"w": 5}}]], "head_rows": 0}
    row = grid_of(chk.clean(doc_with(grid))[0])["rows"][0]
    assert row[0]["img"] == {"src_file": "a.png", "w": 100}
    assert "img" not in row[1]


# ---------- 그림 · page ----------

def test_그림_값_고치기():
    img = {"kind": "image", "src_file": "그림.png", "w": 3, "al": "위", "alt": "가" * 300}
    out = chk.clean(doc_with(img))[0]["activities"][0]["parts"][0]
    assert out["w"] == 10 and "al" not in out and len(out["alt"]) == 200 and out["src_file"] == "그림.png"


def test_page_값_정리():
    page = {"margin": "normal", "header": "  {[b]}머리{[/]}\n말  ", "footer": "", "page_no": "아니오"}
    result, notes = chk.clean(doc_with({"kind": "text", "text": "글"}, page=page))
    assert result["page"] == {"header": "머리 말"}
    assert any("page" in n for n in notes)
    result, _ = chk.clean(doc_with({"kind": "text", "text": "글"}, page={"margin": "wide", "page_no": False, "header": "가" * 60}))
    assert result["page"] == {"page_no": False, "margin": "wide", "header": "가" * 40}


def test_page가_객체가_아니면_지운다():
    assert "page" not in chk.clean(doc_with({"kind": "text", "text": "글"}, page="narrow"))[0]


# ---------- 학교급 ----------

NOTEBOOK = {"kind": "notebook", "label": "낱말을 따라 써요.", "words": ["씨앗", "떡잎"]}
SHORT = {"kind": "단답형", "text": "낱말을 쓰세요.", "answer": "씨앗", "cells": 2}


def test_학교급_없으면_칸_공책을_안_건드린다():
    result, notes = chk.clean(doc_with(NOTEBOOK, subject="사회"))
    assert result["activities"][0]["parts"][0] == NOTEBOOK and notes == []


def test_초1_2에서는_짧은_낱말_따라_쓰기_칸_공책을_둔다():
    result, notes = chk.clean(doc_with(NOTEBOOK, SHORT), "초1-2")
    assert result["activities"][0]["parts"] == [NOTEBOOK, SHORT] and notes == []


def test_초5_6_과학에서는_칸_공책을_줄_칸으로_바꾸고_글자_칸을_뺀다():
    doc = doc_with(NOTEBOOK, {"kind": "question", "number": 1, "item": SHORT})
    result, notes = chk.clean(doc, "초5-6")
    parts = result["activities"][0]["parts"]
    assert parts[0] == {"kind": "text", "text": "낱말을 따라 써요."} and parts[1] == {"kind": "lines", "count": 2}
    assert "cells" not in parts[2]["item"]
    assert len(notes) == 2 and all(n.startswith("고침:") for n in notes)


def test_국어는_높은_학교급에서도_받아쓰기_칸_공책을_둔다():
    result, notes = chk.clean(doc_with(NOTEBOOK, subject="국어"), "초3-4")
    assert result["activities"][0]["parts"][0] == NOTEBOOK and notes == []


def test_낱말이_길면_초1_2에서도_줄_칸으로_바꾼다():
    long_nb = {"kind": "notebook", "label": "낱말을 따라 써요.", "words": ["가나다라마바"]}
    result, _ = chk.clean(doc_with(long_nb), "초1-2")
    assert result["activities"][0]["parts"][1]["kind"] == "lines"


def test_단답형_글자_칸이_답보다_작으면_뺀다():
    short = dict(SHORT, cells=1)
    result, _ = chk.clean(doc_with({"kind": "question", "number": 1, "item": short}), "초1-2")
    assert "cells" not in result["activities"][0]["parts"][0]["item"]


def test_큰_OX_칸은_초1_2만():
    item = {"kind": "O·X", "text": "맞나요?", "answer": "O", "boxes": True}
    part = {"kind": "question", "number": 1, "item": item}
    assert chk.clean(doc_with(part), "초1-2")[0]["activities"][0]["parts"][0]["item"]["boxes"] is True
    assert "boxes" not in chk.clean(doc_with(part), "중")[0]["activities"][0]["parts"][0]["item"]


def test_모르는_학교급은_오류():
    with pytest.raises(ValueError):
        chk.clean(doc_with(NOTEBOOK), "대학")


# ---------- 생성기와 이어 보기 ----------

def test_정리한_결과로_build_spec이_오류_없이_돈다():
    doc = doc_with(
        {"kind": "text", "text": "{[c=빨강;z=99;i]}글{[/]} 짝없음 {[u]}", "fmt": {"text": {"lh": 148, "al": "x"}}},
        {"kind": "grid", "header": ["가", "나"], "head_rows": 9, "rows": [[{"text": "x", "cs": 9, "bg": "나쁨"}, "y"]]},
        NOTEBOOK,
        page={"margin": "huge", "header": "머리말"})
    result, notes = chk.clean(doc, "초5-6")
    assert notes
    spec = make_worksheet.build_spec(result)
    assert isinstance(spec, dict) and spec


# ---------- 명령 줄 ----------

def run_cli(tmp_path, content, *extra):
    path = tmp_path / "in.json"
    path.write_text(content, encoding="utf-8")
    return chk.main([str(path), *extra])


def test_명령_줄_고칠_것이_있어도_종료_코드는_0이고_알림은_표준_오류(tmp_path, capsys):
    code = run_cli(tmp_path, json.dumps(doc_with({"kind": "text", "text": "{[z=99;i]}글{[/]}"}), ensure_ascii=False))
    captured = capsys.readouterr()
    assert code == 0 and "고침:" in captured.err and captured.out == ""


def test_명령_줄_out을_주면_정리한_파일을_쓴다(tmp_path):
    out = tmp_path / "out.json"
    code = run_cli(tmp_path, json.dumps(doc_with({"kind": "text", "text": "{[z=99;i]}글{[/]}"}), ensure_ascii=False), "--out", str(out))
    assert code == 0
    assert json.loads(out.read_text(encoding="utf-8"))["activities"][0]["parts"][0]["text"] == "{[i]}글{[/]}"


def test_명령_줄_out이_없으면_파일을_만들지_않는다(tmp_path):
    run_cli(tmp_path, json.dumps(doc_with({"kind": "text", "text": "{[z=99;i]}글{[/]}"}), ensure_ascii=False))
    assert [p.name for p in tmp_path.iterdir()] == ["in.json"]


def test_명령_줄_JSON을_못_읽으면_1(tmp_path):
    assert run_cli(tmp_path, "{깨진") == 1
    assert chk.main([str(tmp_path / "없는파일.json")]) == 1
    assert run_cli(tmp_path, "[1, 2]") == 1


def test_명령_줄_사용법_오류는_2(tmp_path):
    with pytest.raises(SystemExit) as error:
        chk.main([])
    assert error.value.code == 2
    with pytest.raises(SystemExit) as error:
        run_cli(tmp_path, "{}", "--level", "대학")
    assert error.value.code == 2


def test_명령_줄_학교급을_주면_적용한다(tmp_path, capsys):
    content = json.dumps(doc_with(NOTEBOOK, subject="사회"), ensure_ascii=False)
    assert run_cli(tmp_path, content, "--level", "중") == 0
    assert "칸 공책" in capsys.readouterr().err


def _notebook_doc(words):
    return {"subject": "국어", "unit": "낱말 쓰기", "title": "낱말", "activities": [{"title": "쓰기", "parts": [
        {"kind": "notebook", "label": "낱말을 따라 써요.", "words": words}]}]}


def test_notebook_over_generator_limit_is_fixed_without_level():
    import make_worksheet
    long_words = ["무궁화꽃", "개나리꽃", "진달래꽃", "민들레"]
    with pytest.raises(ValueError):
        make_worksheet.build_spec(_notebook_doc(long_words))
    fixed, notes = chk.clean(_notebook_doc(long_words))
    part = fixed["activities"][0]["parts"][0]
    assert part["words"] == ["무궁화꽃", "개나리꽃", "진달래꽃"] and "칸 공책" in notes[0]
    assert make_worksheet.build_spec(fixed)["blocks"]
    lines, notes = chk.clean(_notebook_doc(["가" * 13, 3, ""]))
    kinds = [p["kind"] for p in lines["activities"][0]["parts"]]
    assert kinds == ["text", "lines"] and "줄 칸" in notes[0]
    assert make_worksheet.build_spec(lines)["blocks"]


def test_notebook_within_limit_is_untouched():
    doc = _notebook_doc(["씨앗", "떡잎"])
    fixed, notes = chk.clean(doc)
    assert fixed == doc and notes == []


def test_grid_column_count_skips_rows_that_are_not_lists():
    grid = {"kind": "grid", "rows": ["x", [{"cs": 5, "text": "a"}, "b"]]}
    fixed, notes = chk.clean({"subject": "국어", "activities": [{"parts": [grid]}]})
    assert fixed["activities"][0]["parts"][0]["rows"][1][0] == {"text": "a", "cs": 2} and notes

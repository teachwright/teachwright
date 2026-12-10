"""변환 2판 회귀: 실제 입력, 편집 가능한 본문, 글자 모양, 자동 넘김과 fill."""

import json
import hashlib
import os
import xml.etree.ElementTree as ET
from copy import deepcopy
from pathlib import Path

import pytest

import make_worksheet as worksheet
import make_worksheet_theme as theme
from make_worksheet_base import activity_flow, activity_height, ACTIVITY_CAPACITY
from make_worksheet_layout import fill_pages
from test_make_worksheet_extensions import document, package

FIXTURES = Path(__file__).with_name("fixtures") / "convert2"
NS = {"hp": "http://www.hancom.co.kr/hwpml/2011/paragraph",
      "hh": "http://www.hancom.co.kr/hwpml/2011/head"}
CASES = {"f04-v1": 1, "f10-v1": 1, "f09-v1": 2, "f13-v1": 1}


@pytest.mark.parametrize("case,expected", CASES.items())
def test_converter_fixture_estimate_matches_target(case, expected, tmp_path):
    doc = json.loads((FIXTURES / f"{case}.json").read_text(encoding="utf-8"))
    spec = worksheet.build_spec(doc)
    assert activity_flow(spec["blocks"])[0] == expected
    assert not any("예상" in note for note in spec.get("notes", []))
    package(spec, tmp_path)


@pytest.mark.parametrize("teacher", [False, True])
def test_themed_body_is_a_real_paragraph_with_bold_underline_and_equation(teacher, tmp_path):
    doc = document([{"kind": "text", "text": "보통 **강조** __밑줄__ [[비밀답]] {{2/3}}"}],
                   theme={"body_font": "돋움", "ink": "#123456", "scale": 1.2})
    spec = worksheet.build_spec(doc, teacher)
    body_blocks = [block for block in spec["blocks"] if not block.get("ws_answer_sheet")]     # 교사용은 뒤에 정답지가 붙는다
    assert body_blocks[-1]["type"] == "paragraph"
    entries = package(spec, tmp_path)
    root = ET.fromstring(entries["Contents/section0.xml"])
    header = ET.fromstring(entries["Contents/header.xml"])
    styles = {style.get("id"): style for style in header.findall(".//hh:charPr", NS)}
    body = next(p for p in root.findall("hp:p", NS) if "보통" in "".join(p.itertext()))
    for word in ("강조", "밑줄"):
        run = next(r for r in body.findall("hp:run", NS) if word in "".join(r.itertext()))
        style = styles[run.get("charPrIDRef")]
        assert style.find("hh:bold", NS) is not None
        assert style.get("height") == "1200"
        assert style.get("textColor") == (worksheet.ANSWER_COLOR if teacher and word == "강조" else "#123456")
        if word == "밑줄":
            assert style.find("hh:underline", NS).get("type") == "BOTTOM"
    assert root.find(".//hp:equation", NS) is not None
    assert ("비밀답" in "".join(root.itertext())) is teacher


def test_bold_in_themed_cells_preserves_font_color_and_size(tmp_path):
    spec = worksheet.build_spec(document([{"kind": "card", "label": "개념", "text": "보통 **강조**"}],
                theme={"body_font": "바탕", "ink": "#123456", "scale": 1.2}))
    entries = package(spec, tmp_path)
    root, header = (ET.fromstring(entries[name]) for name in ("Contents/section0.xml", "Contents/header.xml"))
    run = next(r for r in root.findall(".//hp:run", NS) if "".join(r.itertext()) == "강조")
    style = next(s for s in header.findall(".//hh:charPr", NS) if s.get("id") == run.get("charPrIDRef"))
    assert style.find("hh:bold", NS) is not None
    assert style.get("height") == "1200" and style.get("textColor") == "#123456"


@pytest.mark.parametrize("head", theme.SHAPES["head"])
def test_themed_output_contains_only_editable_text_tables_and_equations(head, tmp_path):
    spec = worksheet.build_spec(document([{"kind": "question", "item": {
        "kind": "단답형", "text": "{{x/2}}의 값을 쓰세요."}}], theme={"head": head, "number": "box_filled"}))
    entries = package(spec, tmp_path)
    root = ET.fromstring(entries["Contents/section0.xml"])
    assert not any(name.startswith("BinData/") for name in entries)
    assert not any(root.findall(f".//hp:{tag}", NS) for tag in ("pic", "ole", "rect", "ellipse", "container"))
    assert all(e.get("lock") != "1" and e.get("protect") != "1" for e in root.iter())


def test_rule_header_and_large_default_are_distinct_and_overridable():
    look = theme.Look.from_theme({"shape": {"head": "rule"}, "special": {"size": "large"}})
    assert look.head == "rule" and look.scale == 1.2
    spec = worksheet.build_spec(document([], theme={"head": "rule"}))
    assert spec["blocks"][0]["rows"][1][0]["edges"]["bottom"][1] == 1.0
    assert theme.Look.from_theme({"special": {"size": "large", "scale": 1.1}}).scale == 1.1
    assert theme.Look.from_theme({"special": {"size": "large"}, "scale": 1.3}).scale == 1.3


@pytest.mark.parametrize("kind", ["lines", "space"])
def test_fill_tracks_natural_overflow_without_creating_an_extra_page(kind):
    blocks = [{"type": "table", "rows": [[{"text": "", "height_px": 700}]], "widths": [100]},
              {"type": "table", "rows": [[{"text": "", "height_px": 450}]], "widths": [100]}]
    tail = {"type": "table", "widths": [100], "rows": [[{"text": "", "lines": 2}]], "fill_to_page": kind}
    before = deepcopy(blocks + [tail])
    expected = activity_flow(before)[0]
    result = fill_pages(blocks + [tail])
    count, used = activity_flow(result)
    assert count == expected == 2
    assert used <= ACTIVITY_CAPACITY - 40
    assert activity_height(result[-1]) > activity_height(before[-1])


def test_long_table_is_counted_by_rows_instead_of_counting_its_height_twice():
    block = {"type": "table", "rows": [[{"text": "", "height_px": 60}] for _ in range(25)]}
    assert activity_flow([block])[0] == 2


def test_columns_ignore_padding_that_rounds_to_zero_height():
    from make_worksheet_layout import _grid
    from make_hwpx_cells import layout_table
    rectangles = [(0, 330, 0, 100, {"text": "왼쪽"}),
                  (342, 672, 0, 100, {"text": "오른쪽"}),
                  (0, 330, 99.999999999, 100, {"text": ""})]
    block = _grid(rectangles, 100, (330, 342))
    cells, _ = layout_table(block["rows"], 0)
    assert len(cells) == 3
    assert all(cell.rowspan == 1 for cell in cells)


def test_new_parts_are_editable_tables_with_square_cells_and_dashed_edges(tmp_path):
    parts = [{"kind": "page_break"}, {"kind": "thin_header", "title": "둘째 쪽"},
             {"kind": "paste_box", "lines": 3}, {"kind": "graph_paper", "cols": 12, "rows": 6, "cell_px": 24}]
    spec = worksheet.build_spec(document(parts, theme={"head": "rule"}))
    paper = spec["blocks"][-1]
    assert len(paper["rows"]) == 6 and len(paper["rows"][0]) == 12
    assert paper["width_px"] / 12 == paper["rows"][0][0]["height_px"] == 24
    assert all(edge[0] == "DASH" for edge in spec["blocks"][-2]["rows"][0][0]["edges"].values())
    package(spec, tmp_path)


@pytest.mark.parametrize("part", [{"kind": "graph_paper", "cols": 31}, {"kind": "graph_paper", "rows": False},
    {"kind": "graph_paper", "cell_px": float("nan")}, {"kind": "graph_paper", "cols": 30, "cell_px": 40},
    {"kind": "paste_box", "lines": 0}, {"kind": "thin_header", "title": ""}])
def test_invalid_new_parts_are_rejected(part):
    with pytest.raises(ValueError):
        worksheet.build_spec(document([part]))


def test_renderer_restores_all_overrides_after_failure(monkeypatch, tmp_path):
    renderer = worksheet.make_hwpx
    names = ("BOLD_OF", "UNDERLINE_OF", "collect_designs", "SectionWriter", "PARA_STYLES")
    originals = {name: getattr(renderer, name) for name in names}
    def fail(*args):
        raise OSError("시험용 실패")
    monkeypatch.setattr(renderer, "build_hwpx", fail)
    with pytest.raises(OSError):
        worksheet.render_hwpx(worksheet.build_spec(document([], theme={"head": "rule"})), tmp_path / "실패.hwpx")
    assert all(getattr(renderer, name) is value for name, value in originals.items())


def test_estimates_against_current_hwp_page_counts():
    result = os.environ.get("WORKSHEET_HWP_RESULT")
    if not result:
        pytest.skip("한글 실측은 verify_worksheet_hwp.ps1 실행 후 WORKSHEET_HWP_RESULT로 연결")
    measured = json.loads(Path(result).read_text(encoding="utf-8-sig"))
    assert measured["보안모듈"] is True
    for case, expected in CASES.items():
        row = measured["결과"][case]
        doc = json.loads((FIXTURES / f"{case}.json").read_text(encoding="utf-8"))
        digest = hashlib.sha256(json.dumps(worksheet.build_spec(doc), ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()
        assert row["명세해시"] == digest, "현재 명세와 다른 이전 실측 결과임"
        assert row["쪽수"] == expected == row["예상쪽수"]
        assert row["PDF저장"] is True and row["재열기쪽수"] == expected
    for kind in ("lines", "space"):
        assert measured["결과"][f"자동넘김-{kind}"]["쪽수"] == measured["결과"][f"자동넘김-{kind}-fill"]["쪽수"]

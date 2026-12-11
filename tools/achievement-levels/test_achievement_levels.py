"""성취수준 변환기(convert.py, hwpx_blocks.py)와 저장된 levels.json 의 시험.

원 자료(hwp)는 저장소에 없으므로, 변환기는 작은 합성 HWPX 로 시험하고
저장된 데이터는 standards.json·subjects.json 과의 정합성만 본다.
"""
from __future__ import annotations

import importlib.util
import json
import sys
import zipfile
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = ROOT / "data" / "kr" / "2022"
LEVELS = DATA / "achievement-levels" / "levels.json"


def _load(name: str, file: str):
    spec = importlib.util.spec_from_file_location(name, HERE / file)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


conv = _load("achievement_levels_convert", "convert.py")
blocks_mod = _load("achievement_levels_hwpx_blocks", "hwpx_blocks.py")

NS = 'xmlns:hp="http://www.hancom.co.kr/hwpml/2011/paragraph" xmlns:hs="http://www.hancom.co.kr/hwpml/2011/section"'


# ------------------------------------------------------------ 합성 HWPX 만들기

def t(text: str) -> str:
    return f"<hp:run><hp:t>{text}</hp:t></hp:run>"


def para(*runs: str) -> str:
    return "<hp:p>" + "".join(runs) + "</hp:p>"


def cell(row: int, col: int, *paras: str, rs: int = 1, cs: int = 1) -> tuple:
    body = "".join(paras)
    xml = (
        f'<hp:tc><hp:subList>{body}</hp:subList><hp:cellAddr colAddr="{col}" rowAddr="{row}"/>'
        f'<hp:cellSpan colSpan="{cs}" rowSpan="{rs}"/></hp:tc>'
    )
    return row, xml


def table(rows: int, cols: int, *cells: tuple) -> str:
    by_row: dict = {}
    for row, xml in cells:
        by_row.setdefault(row, []).append(xml)
    trs = "".join("<hp:tr>" + "".join(by_row[r]) + "</hp:tr>" for r in sorted(by_row))
    return f'<hp:p><hp:run><hp:tbl rowCnt="{rows}" colCnt="{cols}">{trs}</hp:tbl></hp:run></hp:p>'


def sec(num: str, label: str) -> str:
    return table(1, 2, cell(0, 0, para(t(num))), cell(0, 1, para(t(label))))


def standard_table(code: str, text: str, statements: list[str], letters: str = "ABCDE") -> str:
    n = len(statements)
    cells = [cell(0, 0, para(t("성취기준"))), cell(0, 1, para(t("성취기준별 성취수준")), cs=2)]
    cells.append(cell(1, 0, para(t(f"[{code}] ")), para(t(text)), rs=n))
    for i, s in enumerate(statements):
        cells.append(cell(1 + i, 1, para(t(letters[i] + " "))))
        cells.append(cell(1 + i, 2, para(t(s))))
    return table(1 + n, 3, *cells)


def write_hwpx(path: Path, body: str) -> Path:
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("mimetype", "application/hwp+zip")
        z.writestr("Contents/section0.xml", f'<?xml version="1.0" encoding="UTF-8"?><hs:sec {NS}>{body}</hs:sec>')
    return path


FIVE = ["가 A", "가 B", "가 C", "가 D", "가 E"]


def sample_body() -> str:
    """한국사1 꼴: 성취기준별 표 2개, 2열 영역별 표, 4열 범주 영역별 표(국어 꼴), 예시 평가 도구."""
    eq = '<hp:run><hp:equation><hp:script>y= {k} over {x}</hp:script></hp:equation><hp:t>의 그래프</hp:t></hp:run>'
    area_cat = [cell(0, 0, para(t("영역"))), cell(0, 1, para(t("영역별 성취수준")), cs=3),
                cell(1, 0, para(t("시험사1 둘째 영역")), rs=6)]
    for i, letter in enumerate("ABC"):
        area_cat.append(cell(1 + 2 * i, 1, para(t(letter)), rs=2))
        area_cat.append(cell(1 + 2 * i, 2, para(t("지식･이해"))))
        area_cat.append(cell(1 + 2 * i, 3, para(t(f"{letter} 지식"))))
        area_cat.append(cell(2 + 2 * i, 2, para(t("과정ㆍ기능"))))
        area_cat.append(cell(2 + 2 * i, 3, para(t(f"{letter} 기능"))))
    return "".join([
        para(t("Ⅰ성취수준 개발의 이해")),
        sec("3", "성취기준별 성취수준 개발"),
        standard_table("10시사1-01-01", "무시되어야 함", FIVE),
        para(t("Ⅲ시험사1 성취수준")),
        sec("1", "성취기준별 성취수준"),
        para(t("(1) 첫째 영역")),
        standard_table("10시사1-01-01", "첫째 성취기준", FIVE),
        table(4, 3,
              cell(0, 0, para(t("성취기준"))),
              cell(1, 0, para(t("[10시사1-02-01]둘째"), "<hp:run><hp:t>성취<hp:tab/>기준</hp:t></hp:run>"), rs=3),
              cell(1, 1, para(t("A"))), cell(1, 2, para(eq)),
              cell(2, 1, para(t("B"))), cell(2, 2, para(t("나 B"))),
              cell(3, 1, para(t("C"))), cell(3, 2, para(t("나 C")))),
        sec("2", "영역별 성취수준"),
        para(t("(1) 첫째 영역")),
        table(6, 2, cell(0, 1, para(t("영역별 성취수준"))),
              *[c for i, s in enumerate(FIVE) for c in (cell(1 + i, 0, para(t("ABCDE"[i]))), cell(1 + i, 1, para(t(s))))]),
        table(7, 4, *area_cat),
        sec("3", "예시 평가 도구"),
        table(2, 2, cell(0, 0, para(t("A"))), cell(0, 1, para(t("평가 문항, 무시")))),
    ])


@pytest.fixture()
def ref_dir(tmp_path: Path) -> Path:
    d = tmp_path / "data"
    d.mkdir()
    base = {"subjectId": "high:사회:시험사1", "explanation": None}
    standards = [
        {**base, "code": "[10시사1-01-01]", "statement": "첫째 성취기준", "area": "첫째 영역"},
        {**base, "code": "[10시사1-02-01]", "statement": "둘째 성취 기준", "area": "둘째 영역"},
    ]
    (d / "standards.json").write_text(json.dumps({"items": standards}, ensure_ascii=False), encoding="utf-8")
    (d / "subjects.json").write_text(json.dumps({"items": [{"id": "high:사회:시험사1"}]}, ensure_ascii=False), encoding="utf-8")
    return d


@pytest.fixture()
def manifest_path(tmp_path: Path) -> Path:
    manifest = {
        "board": "https://ncic.re.kr/bbs/standard/list.do",
        "publisher": "한국교육과정평가원",
        "distributor": "국가교육과정정보센터(NCIC)",
        "sources": [{
            "id": "ncic-1", "post": 1, "title": "시험", "document": "시험 성취수준", "attachment": "a.hwp",
            "fileName": "111.hwp", "sha256": "0" * 64, "postedDate": "2024-09-05", "year": 2024,
        }],
    }
    p = tmp_path / "sources.json"
    p.write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
    return p


@pytest.fixture()
def input_dir(tmp_path: Path) -> Path:
    d = tmp_path / "hwpx"
    d.mkdir()
    write_hwpx(d / "1_111.hwpx", sample_body())
    return d


# ------------------------------------------------------------ hwpx_blocks

def test_read_blocks_reads_paragraphs_tables_equations_and_tabs(tmp_path: Path) -> None:
    path = write_hwpx(tmp_path / "x.hwpx", sample_body())
    blocks = blocks_mod.read_blocks(str(path))
    texts = [b.text for b in blocks if isinstance(b, blocks_mod.Paragraph)]
    assert "Ⅲ시험사1 성취수준" in texts
    tables = [b for b in blocks if isinstance(b, blocks_mod.Table)]
    second = tables[4]
    assert second.at(2, 0).text == "[10시사1-02-01]둘째성취 기준"
    assert second.at(1, 2).text == "⟪y= {k} over {x}⟫의 그래프"
    assert second.at(9, 9) is None
    assert [c.text for c in second.row(1)][:2] == ["[10시사1-02-01]둘째성취 기준", "A"]


def test_read_blocks_rejects_missing_or_huge_sections(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    empty = tmp_path / "empty.hwpx"
    with zipfile.ZipFile(empty, "w") as z:
        z.writestr("mimetype", "application/hwp+zip")
    with pytest.raises(ValueError, match="본문"):
        blocks_mod.read_blocks(str(empty))
    big = write_hwpx(tmp_path / "big.hwpx", para(t("가")))
    monkeypatch.setattr(blocks_mod, "MAX_SECTION_BYTES", 10)
    with pytest.raises(ValueError, match="너무 큽니다"):
        blocks_mod.read_blocks(str(big))


def test_cell_without_sublist_has_no_text() -> None:
    from xml.etree import ElementTree as ET
    xml = f'<hp:tbl {NS} rowCnt="1" colCnt="1"><hp:tr><hp:tc><hp:cellAddr colAddr="0" rowAddr="0"/></hp:tc></hp:tr></hp:tbl>'
    tbl = blocks_mod._table(ET.fromstring(xml))
    assert tbl.cells[0].text == "" and tbl.cells[0].row_span == 1


# ------------------------------------------------------------ convert

def test_category_and_label_helpers() -> None:
    assert conv.category_of("지식･이해") == "지식·이해"
    assert conv.category_of("과정ㆍ기능") == "과정·기능"
    assert conv.category_of("가치 · 태도") == "가치·태도"
    assert conv.category_of("A") is None
    assert conv._strip_chapter("공통영어2 이해", "공통영어2", {"이해"}) == "이해"
    assert conv._strip_chapter("화학 평형", "화학", {"화학 평형"}) == "화학 평형"
    assert conv._strip_chapter(None, "화학", set()) is None
    assert conv._clean_area_label(None, "x") is None
    assert conv._clean_area_label("x", "x") == "x"
    assert conv._clean_area_label("(1) 컴퓨팅 시스템", "정보") == "컴퓨팅 시스템"


def test_convert_sample(input_dir: Path, manifest_path: Path, ref_dir: Path) -> None:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    items, report = conv.convert(input_dir, manifest, conv.load_reference(ref_dir))
    assert report["errors"] == []
    by_id = {i["id"]: i for i in items}
    first = by_id["al:[10시사1-01-01]"]
    assert first["levelScale"] == "ABCDE"
    assert [lv["level"] for lv in first["levels"]] == list("ABCDE")
    assert first["levels"][0] == {"level": "A", "statement": "가 A"}
    assert first["sourceSubject"] == "시험사1"
    assert first["source"]["url"] == "https://ncic.re.kr/bbs/standard/view/1.do"
    assert first["origin"] == "official" and first["reviewed"] is False
    second = by_id["al:[10시사1-02-01]"]
    assert second["levelScale"] == "ABC"
    assert second["levels"][0]["statement"] == "⟪y= {k} over {x}⟫의 그래프"
    area1 = by_id["al:area:10시사1-01"]
    assert area1["area"] == "첫째 영역" and area1["standardCodes"] == ["[10시사1-01-01]"]
    assert all(lv["category"] is None for lv in area1["levels"])
    area2 = by_id["al:area:10시사1-02"]
    assert area2["area"] == "시험사1 둘째 영역".replace("시험사1 ", "")
    assert area2["levels"][1] == {"level": "A", "category": "과정·기능", "statement": "A 기능"}
    assert area2["levelScale"] == "ABC" and len(area2["levels"]) == 6
    assert len(items) == 4
    assert report["missing"] == []
    # 원문 성취기준 문장은 공백만 다르면 같은 것으로 본다
    assert report["standardTextDiffs"] == []
    assert report["areaNameDiffs"] == []


def test_main_writes_checks_and_reports(input_dir: Path, manifest_path: Path, ref_dir: Path, tmp_path: Path) -> None:
    out = tmp_path / "out" / "levels.json"
    report = tmp_path / "report.json"
    args = ["--input", str(input_dir), "--manifest", str(manifest_path), "--data", str(ref_dir), "--out", str(out)]
    assert conv.main(args + ["--report", str(report)]) == 0
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["kind"] == "achievementLevels" and data["count"] == 4
    assert data["counts"] == {"standardLevels": 2, "areaLevels": 2, "statements": 19, "subjects": 1}
    assert data["sources"][0]["sha256"] == "0" * 64
    assert json.loads(report.read_text(encoding="utf-8"))["errors"] == []
    assert conv.main(args + ["--check"]) == 0
    out.write_text("{}", encoding="utf-8")
    assert conv.main(args + ["--check"]) == 1


def test_main_refuses_to_write_on_errors(manifest_path: Path, ref_dir: Path, tmp_path: Path) -> None:
    empty = tmp_path / "none"
    empty.mkdir()
    out = tmp_path / "levels.json"
    code = conv.main(["--input", str(empty), "--manifest", str(manifest_path), "--data", str(ref_dir), "--out", str(out)])
    assert code == 1 and not out.exists()


def test_problems_are_reported(tmp_path: Path, manifest_path: Path, ref_dir: Path) -> None:
    """모르는 코드, 이상한 수준 차례, 코드 없는 칸, 잇지 못한 영역, 다른 문장·영역 이름."""
    body = "".join([
        para(t("Ⅲ시험사1 성취수준")),
        sec("1", "성취기준별 성취수준"),
        standard_table("10없음1-01-01", "모르는 코드", FIVE),
        standard_table("10시사1-01-01", "다른 문장", ["가 A", "가 B", "가 D"], letters="ABD"),
        table(2, 2, cell(0, 0, para(t("코드 없음"))), cell(0, 1, para(t("A")))),
        table(1, 1, cell(0, 0, para(t("A")))),
        sec("2", "영역별 성취수준"),
        para(t("(1) 다른 영역 이름")),
        table(3, 2, cell(0, 0, para(t("A"))), cell(0, 1, para(t("가"))), cell(1, 0, para(t("C"))), cell(1, 1, para(t("다")))),
        para(t("(2) 이을 성취기준 없음")),
        table(2, 2, cell(0, 0, para(t("A"))), cell(0, 1, para(t("가")))),
        table(2, 3, cell(0, 0, para(t("A"))), cell(0, 1, para(t("가"))), cell(0, 2, para(t("나")))),
    ])
    d = tmp_path / "in"
    d.mkdir()
    write_hwpx(d / "1_111.hwpx", body)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    items, report = conv.convert(d, manifest, conv.load_reference(ref_dir))
    errors = "\n".join(report["errors"])
    assert "[10없음1-01-01]: standards.json 에 0개" in errors
    assert "수준 차례가 이상함 (ABD)" in errors
    assert "(1): 수준 차례가 이상함 (AC)" in errors
    assert "잇지 못함" in errors
    assert any("코드 없는" in p for p in report["problems"])
    assert report["standardTextDiffs"][0]["code"] == "[10시사1-01-01]"
    assert report["areaNameDiffs"][0]["source"] == "다른 영역 이름"
    assert report["missing"] == ["[10시사1-02-01]"]
    assert "오류" in conv.summary(items, report)


def test_duplicate_ids_and_unknown_subjects_are_errors(input_dir: Path, manifest_path: Path, ref_dir: Path) -> None:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["sources"].append(dict(manifest["sources"][0], id="ncic-2"))
    ref = conv.load_reference(ref_dir)
    ref = conv.Reference(ref.standards, frozenset())
    _, report = conv.convert(input_dir, manifest, ref)
    errors = "\n".join(report["errors"])
    assert "id 가 겹침: al:[10시사1-01-01]" in errors
    assert "subjects.json 에 없는 과목" in errors


# ------------------------------------------------------------ 저장된 데이터

@pytest.fixture(scope="module")
def stored() -> dict:
    return json.loads(LEVELS.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def reference():
    return conv.load_reference(DATA)


def test_area_levels_cover_every_standard_except_known_missing(stored: dict) -> None:
    """영역별 표가 있는 과목에서 어느 영역 표에도 들지 않는 성취기준은 원문에 그 영역 표가 없다고 적어 둔 것뿐."""
    manifest = json.loads((HERE / "sources.json").read_text(encoding="utf-8"))
    areas = [i for i in stored["items"] if i["type"] == "areaLevels"]
    covered = {(a["subjectId"], code) for a in areas for code in a["standardCodes"]}
    with_areas = {a["subjectId"] for a in areas}
    standards = json.loads((DATA / "standards.json").read_text(encoding="utf-8"))["items"]
    uncovered = sorted(s["id"] for s in standards if s["subjectId"] in with_areas and (s["subjectId"], s["code"]) not in covered)
    assert uncovered == sorted(manifest["knownMissingAreaLevels"]["ids"])


def test_stored_codes_and_subjects_exist(stored: dict, reference) -> None:
    for item in stored["items"]:
        assert item["subjectId"] in reference.subject_ids, item["id"]
        codes = [item["standardCode"]] if item["type"] == "standardLevels" else item["standardCodes"]
        for code in codes:
            subjects = {s["subjectId"] for s in reference.standards.get(code, [])}
            assert item["subjectId"] in subjects, (item["id"], code)


def test_stored_levels_follow_scale(stored: dict) -> None:
    for item in stored["items"]:
        letters = [lv["level"] for lv in item["levels"]]
        assert "".join(dict.fromkeys(letters)) == item["levelScale"], item["id"]
        if item["type"] == "standardLevels":
            assert "".join(letters) == item["levelScale"], item["id"]
        assert all(lv["statement"].strip() for lv in item["levels"]), item["id"]
        assert item["origin"] == "official" and item["reviewed"] is False


def test_stored_counts_ids_and_sources(stored: dict) -> None:
    items = stored["items"]
    assert stored["count"] == len(items)
    assert stored["counts"] == conv.counts(items)
    assert len({i["id"] for i in items}) == len(items)
    source_ids = {s["id"] for s in stored["sources"]}
    assert {i["source"]["id"] for i in items} == source_ids
    manifest = json.loads((HERE / "sources.json").read_text(encoding="utf-8"))
    assert [s["sha256"] for s in stored["sources"]] == [s["sha256"] for s in manifest["sources"]]


def test_stored_korean_history_is_complete(stored: dict, reference) -> None:
    """한국사1·2 는 성취기준 26개 모두 5수준, 영역 6개."""
    history = [i for i in stored["items"] if i["subjectId"] in ("high:사회:한국사1", "high:사회:한국사2")]
    have = {i["standardCode"] for i in history if i["type"] == "standardLevels"}
    want = {c for c, rows in reference.standards.items() if rows[0]["subjectId"] in ("high:사회:한국사1", "high:사회:한국사2")}
    assert have == want and len(want) == 26
    assert sum(i["type"] == "areaLevels" for i in history) == 6
    first = next(i for i in history if i["id"] == "al:[10한사1-01-01]")
    assert first["levels"][0]["statement"] == "고대 국가의 형성과 성장 과정을 역사적 맥락에서 종합적으로 파악할 수 있다."


def test_every_subject_has_levels(stored: dict, reference) -> None:
    """subjects.json 의 모든 과목에 성취수준이 있다 (장 하나를 통째로 놓치면 여기서 걸린다)."""
    assert conv.find_subjects_without_levels(stored["items"], reference) == []


def test_standard_table_before_section_marker_is_read(tmp_path: Path, manifest_path: Path, ref_dir: Path) -> None:
    """성취기준 표가 '1 성취기준별 성취수준' 머리표보다 앞에 놓인 장도 읽는다 (국어 선택 독서와 작문)."""
    d = tmp_path / "early"
    d.mkdir()
    write_hwpx(d / "1_111.hwpx", "".join([
        para(t("Ⅳ시험사1 성취수준")),
        standard_table("10시사1-01-01", "첫째 성취기준", FIVE),
        sec("1", "성취기준별 성취수준"),
        sec("2", "예시 평가 도구"),
        standard_table("10시사1-02-01", "평가 도구 안 표가 아님, 머리 줄이 같아도 장마다 한 번", FIVE),
    ]))
    items, report = conv.convert(d, json.loads(manifest_path.read_text(encoding="utf-8")), conv.load_reference(ref_dir))
    assert report["errors"] == []
    assert [i["id"] for i in items if i["type"] == "standardLevels"] == ["al:[10시사1-01-01]"]


def test_no_missing_standards_for_covered_subjects(stored: dict, reference) -> None:
    """빠진 것은 원문에 없다고 sources.json 에 적어 둔 것뿐."""
    manifest = json.loads((HERE / "sources.json").read_text(encoding="utf-8"))
    assert conv.find_missing(stored["items"], reference) == manifest["knownMissing"]["ids"]


# ------------------------------------------------------------ 선택과목 문서 꼴


def _elective_ref(tmp_path: Path) -> Path:
    d = tmp_path / "eref"
    d.mkdir()
    rows = [
        {"code": "[12시학Ⅱ01-01]", "subjectId": "high:사회:시험학", "subject": "시험학", "statement": "시험 하나", "area": "첫 영역"},
        {"code": "[12시론01-01]", "subjectId": "high:도덕:시험론", "subject": "시험론", "statement": "시험 둘", "area": "가"},
        {"id": "[12공통01-01]|공유 갑", "code": "[12공통01-01]", "subjectId": "high:체육:공유 갑", "subject": "공유 갑", "statement": "갑", "area": "갑 영역"},
        {"id": "[12공통01-01]|공유 을", "code": "[12공통01-01]", "subjectId": "high:외국어:공유 을", "subject": "공유 을", "statement": "을", "area": "을 영역"},
    ]
    subjects = [{"id": r["subjectId"]} for r in rows]
    (d / "standards.json").write_text(json.dumps({"items": rows}, ensure_ascii=False), encoding="utf-8")
    (d / "subjects.json").write_text(json.dumps({"items": subjects}, ensure_ascii=False), encoding="utf-8")
    return d


def _elective_body() -> str:
    p_area = table(4, 4, cell(0, 0, para(t("영역"))), cell(0, 1, para(t("영역별 성취수준")), cs=3),
                   cell(1, 0, para(t("(1) 첫 영역")), rs=3), cell(1, 1, para(t("P")), rs=3),
                   cell(1, 2, para(t("지식･이해"))), cell(1, 3, para(t("P 지식"))),
                   cell(2, 2, para(t("과정･기능"))), cell(2, 3, para(t("P 기능"))),
                   cell(3, 2, para(t("가치･태도"))), cell(3, 3, para(t("P 태도"))))
    return "".join([
        para(t("2022 개정 교육과정에 따른 고등학교 시험과 선택과목 성취수준Ⅲ시험학 성취수준")),
        sec("1", "성취기준별 성취수준"),
        standard_table("12시학II01-01", "시험 하나", ["하 A", "하 B"], letters="AB"),
        table(4, 2, cell(0, 0, para(t("C"))), cell(0, 1, para(t("하 C"))), cell(1, 0, para(t("D"))), cell(1, 1, para(t("하 D"))),
              cell(2, 0, para(t("E"))), cell(2, 1, para(t("하 E")))),
        sec("2", "영역별 성취수준"),
        p_area,
        para(t("ⅩⅠ시험론")),
        sec("1", "성취기준별 성취수준"),
        standard_table("12시론01-01", "시험 둘 (오타)", ["둘 A", "둘 B", "둘 C"], letters="ABC"),
        para(t("XI공유 갑 성취수준")),
        sec("1", "성취기준별 성취수준"),
        standard_table("12공통01-01", "갑", ["갑 A", "갑 B", "갑 C"], letters="ABC"),
        sec("2", "영역별 성취수준"),
        para(t("XI공유 갑 성취수준 (1) 갑 영역")),
        table(4, 2, *[c for i, s in enumerate("ABC") for c in (cell(i, 0, para(t(s))), cell(i, 1, para(t(f"갑 영역 {s}"))))]),
    ])


def test_elective_document_shapes(tmp_path: Path, manifest_path: Path) -> None:
    d = tmp_path / "ein"
    d.mkdir()
    write_hwpx(d / "1_111.hwpx", _elective_body())
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["sources"][0]["textFixes"] = [{"from": "시험 둘 (오타)", "to": "시험 둘", "reason": "시험"}]
    items, report = conv.convert(d, manifest, conv.load_reference(_elective_ref(tmp_path)))
    assert report["errors"] == [] and report["missing"] == []
    by_id = {i["id"]: i for i in items}
    first = by_id["al:[12시학Ⅱ01-01]"]
    assert first["sourceSubject"] == "시험학" and first["levelScale"] == "ABCDE"
    assert [lv["statement"] for lv in first["levels"]][2:] == ["하 C", "하 D", "하 E"]
    assert [f["fixed"] for f in report["codeFixes"]] == ["[12시학Ⅱ01-01]"]
    area = by_id["al:area:12시학Ⅱ-01"]
    assert area["levelScale"] == "P" and area["area"] == "첫 영역" and [lv["category"] for lv in area["levels"]] == ["지식·이해", "과정·기능", "가치·태도"]
    assert by_id["al:[12시론01-01]"]["sourceSubject"] == "시험론"
    assert report["textFixes"][0]["applied"] == 1 and report["standardTextDiffs"] == []
    shared = by_id["al:[12공통01-01]|공유 갑"]
    assert shared["subjectId"] == "high:체육:공유 갑"
    shared_area = by_id["al:area:12공통-01|공유 갑"]
    assert shared_area["standardCodes"] == ["[12공통01-01]"] and shared_area["area"] == "갑 영역"


def test_unused_text_fix_is_an_error(input_dir: Path, manifest_path: Path, ref_dir: Path) -> None:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["sources"][0]["textFixes"] = [{"from": "없는 글", "to": "x", "reason": "시험"}]
    _, report = conv.convert(input_dir, manifest, conv.load_reference(ref_dir))
    assert any("원문 고침이 쓰이지 않음" in e for e in report["errors"])
    assert report["textFixes"][0]["applied"] == 0


def test_level_fix_replaces_wrongly_copied_cells(input_dir: Path, manifest_path: Path, ref_dir: Path) -> None:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    wrong = ["가 A", "가 B", "가 C", "가 D", "가 E"]
    right = ["바른 A", "바른 B", "바른 C", "바른 D", "바른 E"]
    manifest["sources"][0]["levelFixes"] = [{"id": "al:[10시사1-01-01]", "where": "예시 평가 도구", "reason": "시험", "from": wrong, "to": right}]
    items, report = conv.convert(input_dir, manifest, conv.load_reference(ref_dir))
    assert report["errors"] == []
    first = next(i for i in items if i["id"] == "al:[10시사1-01-01]")
    assert [lv["statement"] for lv in first["levels"]] == right and [lv["level"] for lv in first["levels"]] == list("ABCDE")
    assert report["levelFixes"] == [{"source": "ncic-1", "id": "al:[10시사1-01-01]", "where": "예시 평가 도구", "reason": "시험", "applied": True}]


@pytest.mark.parametrize("fix", [
    {"id": "al:[10시사1-01-01]", "from": ["다른 글"] * 5, "to": ["x"] * 5},
    {"id": "al:[10시사1-01-01]", "from": ["가 A", "가 B", "가 C", "가 D", "가 E"], "to": ["x"]},
    {"id": "al:[없음99-99]", "from": [], "to": []},
])
def test_level_fix_that_does_not_match_is_an_error(input_dir: Path, manifest_path: Path, ref_dir: Path, fix: dict) -> None:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["sources"][0]["levelFixes"] = [{**fix, "where": "w", "reason": "r"}]
    items, report = conv.convert(input_dir, manifest, conv.load_reference(ref_dir))
    assert any("성취수준 고침이 맞지 않음" in e for e in report["errors"])
    assert report["levelFixes"][0]["applied"] is False
    assert next(i for i in items if i["id"] == "al:[10시사1-01-01]")["levels"][0]["statement"] == "가 A"


def test_stored_standard_levels_are_not_copies_of_other_areas(stored: dict) -> None:
    """성취기준별 진술이 그 성취기준을 담지 않은 영역의 영역별 진술과 글자까지 같으면 원 자료 칸 오기다 ([12인경04-01] 같은 곳)."""
    area_text: dict[str, list[dict]] = {}
    for area in (i for i in stored["items"] if i["type"] == "areaLevels"):
        for lv in area["levels"]:
            area_text.setdefault(lv["statement"], []).append(area)
    wrong = sorted({
        item["id"]
        for item in stored["items"] if item["type"] == "standardLevels"
        for lv in item["levels"]
        for area in area_text.get(lv["statement"], [])
        if area["subjectId"] == item["subjectId"] and item["standardCode"] not in area["standardCodes"]
    })
    assert wrong == []
    fixed = next(i for i in stored["items"] if i["id"] == "al:[12인경04-01]")
    assert fixed["levels"][0]["statement"].startswith("4차 산업 혁명의 특징과")


def test_match_standard_and_fix_code() -> None:
    raw = conv.RawStandard("[12공통01-01]", "을", "모르는 과목")
    rows = [{"subject": "갑", "statement": "갑"}, {"subject": "을", "statement": "을"}]
    assert conv.match_standard(raw, rows) == rows[1]
    assert conv.match_standard(conv.RawStandard("[x]", "병", "병"), rows) is None
    assert conv.match_standard(raw, []) is None
    assert conv.fix_code("12영II-01-01") == "12영Ⅱ-01-01"
    assert conv.fix_code("10한사1-01-01") == "10한사1-01-01"


# ------------------------------------------------------------ 초등학교·중학교 문서 꼴


def _lower_ref(tmp_path: Path) -> Path:
    d = tmp_path / "lref"
    d.mkdir()
    rows = [
        {"code": "[2시국01-01]", "subjectId": "elementary:국어:시험국", "subject": "시험국", "statement": "국 하나", "area": "듣기"},
        {"code": "[2시수01-01]", "subjectId": "elementary:수학:시험수", "subject": "시험수", "statement": "수 하나", "area": "수"},
        {"code": "[9시험01-01]", "subjectId": "middle:시험:시험", "subject": "시험", "statement": "중 하나", "area": "첫 영역"},
    ]
    (d / "standards.json").write_text(json.dumps({"items": rows}, ensure_ascii=False), encoding="utf-8")
    (d / "subjects.json").write_text(json.dumps({"items": [{"id": r["subjectId"]} for r in rows]}, ensure_ascii=False), encoding="utf-8")
    return d


def _elementary_body() -> str:
    """초등 꼴: 'Ⅲ교과별 성취수준' 뒤 '1 | 교과' 표로 교과가 바뀌고, '가.'·'나.' 문단으로 절이 바뀌며 '…평가 도구' 문단에서 끝난다."""
    return "".join([
        para(t("2022 개정 교육과정에 따른초등학교 1~2학년군 성취수준")),
        sec("3", "성취기준별 성취수준 개발"),
        para(t("Ⅲ교과별 성취수준")),
        sec("1", "시험국"),
        para(t("가. 성취기준별 성취수준")),
        standard_table("2시국01-01", "국 하나", ["국 A", "국 B", "국 C"], letters="ABC"),
        para(t("나. 영역별 성취수준")),
        para(t("(1) 듣기")),
        table(3, 2, *[c for i, s in enumerate("ABC") for c in (cell(i, 0, para(t(s))), cell(i, 1, para(t(f"듣기 {s}"))))]),
        para(t("다. 수행평가 예시 평가 도구")),
        table(2, 2, cell(0, 0, para(t("A"))), cell(0, 1, para(t("평가 도구 칸, 무시")))),
        sec("2", "시험수"),
        para(t("가. 성취기준별 성취수준")),
        standard_table("2시수01-01", "수 하나", ["수 A", "수 B", "수 C"], letters="ABC"),
    ])


def _middle_body() -> str:
    """중학교 꼴: 'Ⅲ성취수준' 뒤 고등과 같은 절 표. 수준 칸 'A B'·'D E' 는 두 수준을 묶은 칸, 영역별 표에 빈 진술문 칸이 하나 있다."""
    std = table(4, 3,
                cell(0, 0, para(t("성취기준"))), cell(0, 1, para(t("성취기준별 성취수준")), cs=2),
                cell(1, 0, para(t("[9시험01-01] ")), para(t("중 하나")), rs=3),
                cell(1, 1, para(t("A B"))), cell(1, 2, para(t("중 위"))),
                cell(2, 1, para(t("C"))), cell(2, 2, para(t("중 가운데"))),
                cell(3, 1, para(t("D E"))), cell(3, 2, para(t("중 아래"))))
    area = [cell(0, 0, para(t("영역"))), cell(0, 1, para(t("영역별 성취수준")), cs=3), cell(1, 0, para(t("첫 영역")), rs=10)]
    for i, letter in enumerate("ABCDE"):
        area.append(cell(1 + 2 * i, 1, para(t(letter)), rs=2))
        area.append(cell(1 + 2 * i, 2, para(t("지식･이해"))))
        area.append(cell(1 + 2 * i, 3, para(t(f"{letter} 지식"))))
        area.append(cell(2 + 2 * i, 2, para(t("가치･태도"))))
        area.append(cell(2 + 2 * i, 3, para(t("" if letter == "E" else f"{letter} 태도"))))
    return "".join([
        para(t("2022 개정 교육과정에 따른중학교 시험 성취수준")),
        para(t("Ⅲ성취수준")),
        sec("1", "성취기준별 성취수준"),
        std,
        sec("2", "영역별 성취수준"),
        table(11, 4, *area),
    ])


def test_elementary_and_middle_document_shapes(tmp_path: Path, manifest_path: Path) -> None:
    d = tmp_path / "lin"
    d.mkdir()
    write_hwpx(d / "1_111.hwpx", _elementary_body())
    write_hwpx(d / "2_222.hwpx", _middle_body())
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["sources"].append({**manifest["sources"][0], "id": "ncic-2-m", "post": 2, "fileName": "222.hwp"})
    items, report = conv.convert(d, manifest, conv.load_reference(_lower_ref(tmp_path)))
    assert report["errors"] == [] and report["missing"] == []
    by_id = {i["id"]: i for i in items}
    korean = by_id["al:[2시국01-01]"]
    assert korean["subjectId"] == "elementary:국어:시험국" and korean["sourceSubject"] == "시험국" and korean["levelScale"] == "ABC"
    assert by_id["al:[2시수01-01]"]["sourceSubject"] == "시험수"
    listening = by_id["al:area:2시국-01"]
    assert [lv["statement"] for lv in listening["levels"]] == ["듣기 A", "듣기 B", "듣기 C"]   # 평가 도구 표는 읽지 않는다
    middle = by_id["al:[9시험01-01]"]
    assert middle["source"]["id"] == "ncic-2-m" and middle["levelScale"] == "ABCDE"
    assert [(lv["level"], lv["statement"]) for lv in middle["levels"]] == [
        ("A", "중 위"), ("B", "중 위"), ("C", "중 가운데"), ("D", "중 아래"), ("E", "중 아래")]
    area = by_id["al:area:9시험-01"]
    assert area["levelScale"] == "ABCDE" and len(area["levels"]) == 9
    assert [lv["category"] for lv in area["levels"] if lv["level"] == "E"] == ["지식·이해"]
    assert any("빈 영역별 진술문 칸" in p for p in report["problems"])


def test_level_letters() -> None:
    assert conv.level_letters("A") == ["A"]
    assert conv.level_letters(" P ") == ["P"]
    assert conv.level_letters("A B") == ["A", "B"]
    assert conv.level_letters("C, D") == ["C", "D"]
    assert conv.level_letters("AB") == []
    assert conv.level_letters("A 학생") == []
    assert conv.level_letters("") == []


def test_resolve_code_matches_hyphenated_curriculum_code() -> None:
    """외국어 계열 원문은 [12독회Ⅰ-01-01], 성취수준 문서는 [12독회Ⅰ01-01]. 하이픈 꼴이 데이터에 있을 때만 맞춘다."""
    ref = conv.Reference({"[12독회Ⅰ-01-01]": [{}], "[12국경01-01]": [{}]}, frozenset())
    assert conv.resolve_code("[12독회Ⅰ01-01]", ref) == "[12독회Ⅰ-01-01]"
    assert conv.resolve_code("[12국경01-01]", ref) == "[12국경01-01]"
    assert conv.resolve_code("[12없음01-01]", ref) == "[12없음01-01]"
    assert conv.resolve_code("[10한사1-01-01]", ref) == "[10한사1-01-01]"


def test_hyphenated_code_is_stored_as_the_curriculum_code(tmp_path: Path, manifest_path: Path) -> None:
    d = tmp_path / "data"
    d.mkdir()
    base = {"subjectId": "high:외국어계열전문:시험어 회화Ⅰ", "explanation": None, "area": None}
    standards = [{**base, "id": "[12시회Ⅰ-01-01]", "code": "[12시회Ⅰ-01-01]", "statement": "첫째 성취기준"}]
    (d / "standards.json").write_text(json.dumps({"items": standards}, ensure_ascii=False), encoding="utf-8")
    (d / "subjects.json").write_text(json.dumps({"items": [{"id": base["subjectId"]}]}, ensure_ascii=False), encoding="utf-8")
    hwpx = tmp_path / "hwpx"
    hwpx.mkdir()
    write_hwpx(hwpx / "1_111.hwpx", para(t("Ⅲ시험어 회화Ⅰ 성취수준")) + sec("1", "성취기준별 성취수준")
               + standard_table("12시회Ⅰ01-01", "첫째 성취기준", FIVE))
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    items, report = conv.convert(hwpx, manifest, conv.load_reference(d))
    assert report["errors"] == []
    assert [(i["id"], i["standardCode"]) for i in items] == [("al:[12시회Ⅰ-01-01]", "[12시회Ⅰ-01-01]")]
    assert report["codeAliases"] == [{"source": "ncic-1", "document": "[12시회Ⅰ01-01]", "standards.json": "[12시회Ⅰ-01-01]"}]


def test_stored_foreign_intl_track_is_complete(stored: dict, reference) -> None:
    """외국어·국제 계열 59과목(성취수준 문서 10개)의 성취기준 716개가 모두 성취기준별 성취수준을 가진다."""
    groups = ("high:외국어계열전문:", "high:국제계열전문:")
    want = {row["id"] for rows in reference.standards.values() for row in rows if row["subjectId"].startswith(groups)}
    have = {i["id"][3:] for i in stored["items"] if i["type"] == "standardLevels" and i["subjectId"].startswith(groups)}
    assert have == want and len(want) == 716
    sources = {i["source"]["id"] for i in stored["items"] if i["subjectId"].startswith(groups)}
    assert sources == {f"ncic-{post}" for post in range(1847, 1857)}

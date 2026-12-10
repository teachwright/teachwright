"""inspect_form.py 시험: 자리 찾기, 낱말 규칙, 틀린 용도 되돌리기, 지시 만들기와 실제 채우기, 양식으로 남기기."""
import json
import re
import sys
import zipfile
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "shared" / "scripts"))
sys.path.insert(0, str(HERE))

import fill_hwpx as fh  # noqa: E402
import inspect_form as inf  # noqa: E402
from inspect_form_fill import fit_text  # noqa: E402
from inspect_form_regions import find_regions, rule_use, with_rules  # noqa: E402
from make_hwpx import build_hwpx, validate_package  # noqa: E402

SECTION = "Contents/section0.xml"
LINESEG = ('<hp:linesegarray><hp:lineseg textpos="0" vertpos="0" vertsize="1000" textheight="1000" '
           'baseline="850" spacing="600" horzpos="0" horzsize="42520" flags="393216"/></hp:linesegarray>')
OPEN_P = '<hp:p id="0" paraPrIDRef="0" styleIDRef="0" pageBreak="0" columnBreak="0" merged="0">'


def para(value: str = "") -> str:
    inner = f"<hp:t>{value}</hp:t>" if value else ""
    return f'{OPEN_P}<hp:run charPrIDRef="0">{inner}</hp:run>{LINESEG}</hp:p>'


def cell(row: int, col: int, value: str = "", row_span: int = 1) -> str:
    return ('<hp:tc name="" header="0" hasMargin="0" protect="0" editable="0" dirty="0" borderFillIDRef="1">'
            f'<hp:subList id="" textDirection="HORIZONTAL" lineWrap="BREAK" vertAlign="CENTER">{para(value)}'
            f'</hp:subList><hp:cellAddr colAddr="{col}" rowAddr="{row}"/>'
            f'<hp:cellSpan colSpan="1" rowSpan="{row_span}"/><hp:cellSz width="1000" height="2400"/>'
            '<hp:cellMargin left="510" right="510" top="141" bottom="141"/></hp:tc>')


def table(rows: list[list[str]]) -> str:
    """rows: 칸 글 목록의 목록. 글이 빈 문자열이면 빈 칸."""
    body = "".join(f'<hp:tr>{"".join(cell(r, c, v) for c, v in enumerate(row))}</hp:tr>' for r, row in enumerate(rows))
    return (f'<hp:tbl id="7" zOrder="0" numberingType="TABLE" rowCnt="{len(rows)}" colCnt="{len(rows[0])}" '
            f'cellSpacing="0" borderFillIDRef="1"><hp:sz width="{1000 * len(rows[0])}" widthRelTo="ABSOLUTE" '
            f'height="{2400 * len(rows)}" heightRelTo="ABSOLUTE" protect="0"/>{body}</hp:tbl>')


def make_form(folder: Path, *body: str, name: str = "양식.hwpx") -> Path:
    base = folder / "base.hwpx"
    build_hwpx({"blocks": [{"type": "paragraph", "text": "첫 문단"}]}, base)
    source = folder / name
    with zipfile.ZipFile(base) as archive, zipfile.ZipFile(source, "w") as out:
        original = archive.read(SECTION).decode("utf-8")
        for info in archive.infolist():
            data = archive.read(info.filename)
            if info.filename == SECTION:
                data = original.replace("</hs:sec>", "".join(body) + "</hs:sec>").encode("utf-8")
            out.writestr(info, data, compress_type=info.compress_type)
    assert validate_package(source) == []
    return source


INFO_TABLE = [["이름", "", "번호", ""], ["단원", "", "차시", ""]]
MAIN_TABLE = [["단계", "활동 내용"], ["학습 목표", ""], ["도입", ""], ["활동 1", ""], ["정리", ""], ["평가", ""],
              ["돌아보기 소감", ""], ["그냥 칸", ""]]


@pytest.fixture
def table_form(tmp_path: Path) -> Path:
    return make_form(tmp_path, para("○○ 학습지"), table(INFO_TABLE), table(MAIN_TABLE))


@pytest.fixture
def line_form(tmp_path: Path) -> Path:
    return make_form(tmp_path, para("분수 공책"), para("학습 목표 : 옛 목표입니다."), para("활동 : 옛 활동입니다."),
                     para("메모 모양이 아닌 그냥 글"))


def regions_of(path: Path) -> list[dict]:
    return with_rules(find_regions(fh.read_form(path)))


def by_label(regions: list[dict]) -> dict[str, dict]:
    return {r["label"]: r for r in regions}


def section_text(path: Path) -> str:
    with zipfile.ZipFile(path) as archive:
        return archive.read(SECTION).decode("utf-8")


# ---------------------------------------------------------------- 자리 찾기

def test_table_form_finds_title_info_and_value_cells(table_form):
    found = by_label(regions_of(table_form))
    assert found["제목"]["id"] == 1 and found["제목"]["use"] == "title"
    info = found["학생 정보"]
    assert info["use"] == "info"
    assert [c["key"] for c in info["target"]["cells"]] == ["unit", "lesson"]
    assert "이름" not in found and "번호" not in found      # 이름·번호는 채울 자리가 아니다
    assert found["학습 목표"]["target"] == {"kind": "cell", "table": 2, "row": 2, "col": 2}
    assert "단계" not in found                               # 표 머리 줄은 자리가 아니다


def test_table_form_rule_uses(table_form):
    found = by_label(regions_of(table_form))
    expected = {"학습 목표": "goal", "도입": "intro", "활동 1": "activity", "정리": "concept", "평가": "check",
                "돌아보기 소감": "keep"}
    assert {k: found[k]["use"] for k in expected} == expected
    assert found["그냥 칸"]["use"] == "keep" and found["그냥 칸"]["sure"] is False


def test_paragraph_form_finds_label_lines(line_form):
    found = by_label(regions_of(line_form))
    assert found["제목"]["use"] == "title"
    assert found["학습 목표"]["use"] == "goal" and found["학습 목표"]["target"]["kind"] == "line"
    assert found["활동"]["use"] == "activity"
    assert len(found) == 3         # 콜론이 없거나 낱말 규칙에 맞지 않는 글은 자리가 아니다


def test_date_label_is_student_info_and_kept(tmp_path):
    path = make_form(tmp_path, para("활동지"), table([["날짜", ""]]))
    info = by_label(regions_of(path))["학생 정보"]
    assert info["use"] == "keep"


@pytest.mark.parametrize("label,use", [
    ("학습 목표", "goal"), ("도입", "intro"), ("생각 열기", "intro"), ("개념 정리", "concept"),
    ("확인 문제", "check"), ("평가", "check"), ("탐구 활동", "activity"), ("자기 평가", "keep"),
    ("성찰", "keep"), ("모르는 칸", "keep")])
def test_rule_use_words(label, use):
    region = {"label": label, "small": "", "target": {"kind": "cell"}}
    assert rule_use(region)["use"] == use


# ---------------------------------------------------------------- AI 가 준 용도 거르기

def test_wrong_uses_return_to_rule(table_form):
    regions = regions_of(table_form)
    ids = {r["label"]: r["id"] for r in regions}
    plan = {"regions": [
        {"id": ids["학습 목표"], "use": "마음대로"},            # 용도 목록에 없는 값
        {"id": ids["도입"], "use": "info"},                      # 이 자리에는 허용되지 않는 용도
        {"id": ids["제목"], "use": 7},                           # 글이 아님
        {"id": 999, "use": "goal"},                              # 없는 자리
        {"id": ids["그냥 칸"], "use": "activity", "why": "표 머리로 보아 활동"},
    ]}
    notes: list[str] = []
    merged = by_label(inf.merge_plan(regions, plan, notes))
    assert merged["학습 목표"]["use"] == "goal" and merged["학습 목표"]["by"] == "rule"
    assert merged["도입"]["use"] == "intro"
    assert merged["제목"]["use"] == "title"
    assert merged["그냥 칸"]["use"] == "activity" and merged["그냥 칸"]["by"] == "ai"
    assert len(regions) == len(merged)                      # 자리를 더하거나 빼지 않는다
    assert any("999" in n for n in notes) and sum("되돌림" in n for n in notes) == 3


# ---------------------------------------------------------------- 지시 만들기 · 실제 채우기

CONTENT = {
    "title": "식물의 양분 학습지", "info": {"unit": "식물의 양분", "lesson": "2/5", "subject": "과학"},
    "regions": {},
}


def write_plan_and_content(folder: Path, source: Path) -> tuple[Path, Path, dict[str, int]]:
    ids = {r["label"]: r["id"] for r in regions_of(source)}
    content = {**CONTENT, "regions": {
        str(ids["학습 목표"]): "1. 식물이 [[빛]]을 받아 양분을 만드는 과정을 설명할 수 있다.",
        str(ids["정리"]): {"text": "식물은 [[광합성]]으로 양분을 만든다.", "answer": "비밀정답"},
    }}
    plan_path, content_path = folder / "자리.json", folder / "내용.json"
    assert inf.main([str(source), "--out", str(plan_path)]) == 0
    content_path.write_text(json.dumps(content, ensure_ascii=False), encoding="utf-8")
    return plan_path, content_path, ids


def test_inspect_cli_writes_regions_with_candidates(table_form, tmp_path):
    plan_path, _, _ = write_plan_and_content(tmp_path, table_form)
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    row = next(r for r in plan["regions"] if r["label"] == "학습 목표")
    assert row["use"] == "goal" and "goal" in row["candidates"] and "info" not in row["candidates"]
    assert row["where"].startswith("표 2")
    assert inf.main([str(table_form), "--out", str(plan_path)]) == 1      # 있는 파일은 덮어쓰지 않는다


def test_plan_makes_spec_that_fill_hwpx_applies(table_form, tmp_path):
    plan_path, content_path, _ = write_plan_and_content(tmp_path, table_form)
    spec_path = tmp_path / "지시.json"
    assert inf.main([str(table_form), "--plan", str(plan_path), "--content", str(content_path),
                     "--out", str(spec_path)]) == 0
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    result = tmp_path / "결과.hwpx"
    count = fh.fill_form(table_form, spec, result)
    assert count == len(spec["fills"]) >= 5
    assert validate_package(result) == []
    assert zipfile.ZipFile(result).testzip() is None
    xml = section_text(result)
    for expected in ("식물의 양분 학습지", "식물의 양분", "2/5", "식물이 (", "학습 목표"):
        assert expected in xml
    assert "○○ 학습지" not in xml
    assert "이름" in xml                                     # 칸 이름은 그대로


def test_student_spec_never_carries_answers(table_form, tmp_path):
    plan_path, content_path, _ = write_plan_and_content(tmp_path, table_form)
    student, teacher = tmp_path / "학생.json", tmp_path / "교사.json"
    args = [str(table_form), "--plan", str(plan_path), "--content", str(content_path)]
    assert inf.main(args + ["--out", str(student)]) == 0
    assert inf.main(args + ["--out", str(teacher), "--who", "teacher"]) == 0
    raw = student.read_text(encoding="utf-8")
    for secret in ("비밀정답", "광합성", "[정답]"):
        assert secret not in raw
    assert "(" in raw
    filled = tmp_path / "학생.hwpx"
    fh.fill_form(table_form, json.loads(raw), filled)
    assert "비밀정답" not in section_text(filled) and "광합성</hp:t>" not in section_text(filled)
    teacher_raw = teacher.read_text(encoding="utf-8")
    assert "( 광합성 )" in teacher_raw and "[정답] 비밀정답" in teacher_raw


def test_line_form_replaces_text_after_label(line_form, tmp_path):
    ids = {r["label"]: r["id"] for r in regions_of(line_form)}
    plan_path = tmp_path / "자리.json"
    inf.main([str(line_form), "--out", str(plan_path)])
    content = tmp_path / "내용.json"
    content.write_text(json.dumps({"title": "분수 공책", "regions": {str(ids["학습 목표"]): "분수를 비교할 수 있다."}},
                                  ensure_ascii=False), encoding="utf-8")
    spec_path = tmp_path / "지시.json"
    assert inf.main([str(line_form), "--plan", str(plan_path), "--content", str(content), "--out", str(spec_path)]) == 0
    result = tmp_path / "결과.hwpx"
    fh.fill_form(line_form, json.loads(spec_path.read_text(encoding="utf-8")), result)
    xml = section_text(result)
    assert "학습 목표 : 분수를 비교할 수 있다." in xml and "옛 목표입니다" not in xml
    assert "옛 활동입니다" in xml                            # 내용이 없는 자리는 양식 그대로


def test_empty_content_is_refused(table_form, tmp_path):
    plan_path, _, _ = write_plan_and_content(tmp_path, table_form)
    empty = tmp_path / "빈.json"
    empty.write_text("{}", encoding="utf-8")
    assert inf.main([str(table_form), "--plan", str(plan_path), "--content", str(empty),
                     "--out", str(tmp_path / "지시.json")]) == 1


def test_usage_errors_exit_two(table_form):
    assert inf.main([]) == 2
    assert inf.main([str(table_form), "--plan", "자리.json"]) == 2
    assert inf.main([str(table_form), "--who", "누구"]) == 2


# ---------------------------------------------------------------- 양식으로 남기기

def test_blank_clears_content_but_keeps_labels(tmp_path):
    filled_table = [["이름", "비밀이름", "번호", "7"], ["단원", "옛 단원", "차시", "3/5"]]
    main_rows = [["단계", "활동 내용"], ["학습 목표", "옛 목표 글"], ["활동 1", "옛 활동 글"],
                 ["돌아보기 소감", "학생이 쓴 소감"], ["그냥 칸", "그대로 둘 글"]]
    source = make_form(tmp_path, para("식물의 양분 학습지"), table(filled_table), table(main_rows))
    out = tmp_path / "틀.hwpx"
    assert inf.main([str(source), "--blank", "--out", str(out)]) == 0
    xml = section_text(out)
    for gone in ("식물의 양분 학습지", "비밀이름", "옛 단원", "3/5", "옛 목표 글", "옛 활동 글", "학생이 쓴 소감"):
        assert gone not in xml
    for kept in ("이름", "단원", "학습 목표", "활동 내용", "돌아보기 소감", "그대로 둘 글"):
        assert kept in xml                                   # 칸 이름·표 머리·'그대로 두기' 자리는 남는다
    assert validate_package(out) == []
    assert source.exists() and "식물의 양분 학습지" in section_text(source)      # 원본은 그대로


def test_blank_refuses_when_everything_is_kept(table_form, tmp_path):
    plan = {"regions": [{"id": r["id"], "use": "keep"} for r in regions_of(table_form)]}
    plan_path = tmp_path / "모두그대로.json"
    plan_path.write_text(json.dumps(plan), encoding="utf-8")
    assert inf.main([str(table_form), "--plan", str(plan_path), "--blank", "--out", str(tmp_path / "틀.hwpx")]) == 1


# ---------------------------------------------------------------- 글 다듬기

def test_fit_text_cuts_at_sentence_and_never_leaves_half_blank():
    assert fit_text("첫째 문장이다. 둘째는 [[답", 12) == "첫째 문장이다."
    assert "[[" not in fit_text("가나다 [[라마", 100)
    assert fit_text("가" * 50, 10) == ""                    # 한 문장도 못 담으면 비운다


def test_no_hwp_binary_accepted(tmp_path):
    fake = tmp_path / "양식.hwpx"
    fake.write_bytes(b"\xd0\xcf\x11\xe0" + b"0" * 20)
    assert inf.main([str(fake)]) == 1
    assert re.search(r"hwpx", fh.HWP_GUIDE)


@pytest.mark.parametrize("text", ["답은 [[a]b]] 이다.", "답은 [[" + "가" * 300 + "]] 이다.", "답은 [[열린 정답", "[[줄\n넘김]] 뒤"])
def test_student_text_never_leaks_odd_blanks(text):
    from inspect_form_fill import text_for
    student = text_for({"text": text, "answer": "교사만"}, "student")
    for leaked in ("a", "b", "가가", "열린", "정답", "넘김", "교사만", "[[", "]]"):
        assert leaked not in student
    assert "(" in student


def test_blank_keeps_label_row_and_clears_values_below(tmp_path):
    rows = [["이름", "번호"], ["비밀이름", "7"]]
    grade = [["학년", "3학년", "반", "2반"], ["확인", "남길 글", "비고", "남길 글 둘"]]
    source = make_form(tmp_path, para("○○ 학습지"), table(rows), table(grade))
    out = tmp_path / "틀.hwpx"
    assert inf.main([str(source), "--blank", "--out", str(out)]) == 0
    xml = section_text(out)
    for gone in ("비밀이름", "<hp:t>7</hp:t>", "3학년", "2반"):
        assert gone not in xml
    for kept in ("이름", "번호", "학년", "<hp:t>반</hp:t>", "남길 글", "남길 글 둘"):
        assert kept in xml


def test_runs_from_the_repo_scripts_folder_without_shared_on_path(tmp_path):
    import subprocess
    script = Path(inf.__file__)
    done = subprocess.run([sys.executable, str(script), str(tmp_path / "없음.hwpx")], capture_output=True, cwd=tmp_path)
    assert done.returncode == 1 and b"ModuleNotFoundError" not in done.stderr

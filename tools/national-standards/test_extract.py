"""tools/national-standards/extract.py 시험: 합성 문단으로 읽는 규칙을, 저장된 standards.json 으로 결과를 확인한다."""
from __future__ import annotations

import importlib.util
import json
import re
import sys
from collections import Counter
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


ext = _load("national_standards_extract", HERE / "extract.py")
from hwpx_blocks import Cell, Paragraph, Table  # noqa: E402

MANIFEST = json.loads((HERE / "sources.json").read_text(encoding="utf-8"))
SAVED = json.loads((HERE / "standards.json").read_text(encoding="utf-8"))
DATA = json.loads((ROOT / "data" / "kr" / "2022" / "standards.json").read_text(encoding="utf-8"))["items"]


def box(*paragraphs: str) -> Table:
    """성취기준을 담은 1×1 표."""
    return Table(1, 1, (Cell(0, 0, 1, 1, tuple(paragraphs)),))


def read(*blocks, equations=None, fixes=None):
    tool = ext.Extractor(equations or {}, fixes or [])
    standards, areas, log = ext.read_book("book99", [Paragraph(b) if isinstance(b, str) else b for b in blocks], tool)
    return {s.code: s for s in standards}, areas, tool.problems, log


HEAD = ("선택 중심 교육과정 – 일반 선택 과목 -", "시험 과목", "1. 성격 및 목표", "[12시과01-01] 성격 글의 코드는 읽지 않는다.", "나. 성취기준", "(1) 첫 영역")


# ---------------------------------------------------------------- 코드 표기

@pytest.mark.parametrize("marker, codes", [
    ("9체02-01", ["9체02-01"]),
    ("9체02-01, 04, 07", ["9체02-01", "9체02-04", "9체02-07"]),
    ("9생일05-01/02/04", ["9생일05-01", "9생일05-02", "9생일05-04"]),
    ("12고생03-01∼04", ["12고생03-01", "12고생03-02", "12고생03-03", "12고생03-04"]),
    ("10통과1-02-01, 10통과1-02-02", ["10통과1-02-01", "10통과1-02-02"]),
])
def test_expand_grouped_codes(marker, codes):
    assert ext.expand(marker) == codes


@pytest.mark.parametrize("text, codes, rest", [
    ("[4사02-01]은 가정에서 배운다.", ["4사02-01"], "[4사02-01]은 가정에서 배운다."),
    ("[4과01-01] 무거운 물체를 민다.", ["4과01-01"], "무거운 물체를 민다."),
    ("[12로봇02-01]~[12로봇02-03] 이 성취기준은 만든다.", ["12로봇02-01", "12로봇02-02", "12로봇02-03"], "이 성취기준은 만든다."),
    ("[12무기02-02]와 [12무기02-01]은 동작이다.", ["12무기02-02", "12무기02-01"], "[12무기02-02]와 [12무기02-01]은 동작이다."),
    ("[9보02-01] [9보01-04]에서 학습한 기술을 쓴다.", ["9보02-01"], "[9보01-04]에서 학습한 기술을 쓴다."),
    ("코드 없는 글", [], "코드 없는 글"),
])
def test_leading_codes(text, codes, rest):
    assert ext.leading_codes(text) == (codes, rest)


# ---------------------------------------------------------------- 문단 읽기

def test_reads_statements_explanations_and_considerations():
    found, areas, problems, _ = read(
        *HEAD, box("[12시과01-01] 소리를 듣는다.", "[12시과01-02] 낱말을 쓴다."),
        "(가) 성취기준 해설", "[12시과01-01, 02] 함께 설명한다.", "이어지는 문단이다.", "이 영역은 전체를 다룬다.",
        "(나) 성취기준 적용 시 고려 사항", "고려할 점이다.", "3. 교수⋅학습 및 평가", "[12시과09-09] 읽지 않는다.")
    assert problems == []
    assert list(found) == ["12시과01-01", "12시과01-02"]
    assert found["12시과01-02"].explanation == ["함께 설명한다.", "이어지는 문단이다."]
    assert (areas[0].name, areas[0].number, areas[0].category) == ("첫 영역", 1, "일반선택")
    assert areas[0].notes == ["이 영역은 전체를 다룬다."] and areas[0].considerations == ["고려할 점이다."]


def test_subheadings_and_activities_are_not_statements():
    found, _, _, _ = read(*HEAD, box("\U000f02b1 묶음 제목", "[12시과01-01] 수를 센다.", "묶음 제목", "[12시과01-02] 셈을", "한다.", "<탐구 활동>", "• 관찰하기"))
    assert found["12시과01-01"].statement == "수를 센다."
    assert found["12시과01-02"].statement == "셈을 한다."


def test_subject_without_area_paragraph_has_no_area():
    found, _, _, _ = read(*HEAD[:-1], box("[12시과01-01] 소리를 듣는다."))
    assert found["12시과01-01"].area is None


def test_unknown_equation_is_a_problem_and_known_one_is_replaced():
    assert "수식" in read(*HEAD, box("[12시과01-01] ⟪x over y⟫ 를 안다."))[2][0]
    found, _, problems, _ = read(*HEAD, box("[12시과01-01] ⟪2 `TIMES 2⟫ 행렬을 안다."), equations={"2TIMES2": "2×2"})
    assert problems == [] and found["12시과01-01"].statement == "2×2 행렬을 안다."


def test_repeated_code_and_foreign_area_explanation_are_problems():
    assert any("두 번" in p for p in read(*HEAD, box("[12시과01-01] 가.", "[12시과01-01] 나."))[2])
    problems = read(*HEAD, box("[12시과01-01] 가."), "(2) 둘째 영역", box("[12시과02-01] 나."), "(가) 성취기준 해설", "[12시과01-01] 잘못 적힌 코드")[2]
    assert any("다른 영역" in p for p in problems)
    assert any("성취기준에 없음" in p for p in read(*HEAD, box("[12시과01-01] 가."), "(가) 성취기준 해설", "[12시과01-09] 없는 코드")[2])


@pytest.mark.parametrize("blocks, message", [
    ((box("[12시과O1-01] 가.", "[12시과01-02] 나."),), "코드를 읽을 수 없음"),
    ((box("[12시과01-01] 가.", "[12시과 01-0] 나."),), "코드를 읽을 수 없음"),
    ((box("[12시과01-01, 02] 가."),), "코드를 읽을 수 없음"),
    ((box("[12시과01-01] 가.", "<탐구 활동>", "∙ 해 보기", "[12시과01-02] 나."),), "탐구 활동 뒤에"),
    ((box("[12시과01-01] 가."), "(가) 성취기준 해설", "[12시과01-0] 풀이."), "해설의 코드를 읽을 수 없음"),
    ((box("[12시과01-01] 가."), "(2) 빈 영역", "(가) 성취기준 해설"), "성취기준이 없는 영역"),
    ((box("[12시과01-01] 도형 \U000f0040 을 안다."),), "한글 전용 글자"),
])
def test_unreadable_source_is_a_problem_not_a_silent_skip(blocks, message):
    problems = read(*HEAD, *blocks)[2]
    assert any(message in problem for problem in problems), problems


def test_subject_table_is_checked_against_the_source():
    subject = {"book": "book99", "prefix": "12시과", "title": "시험 과목", "category": "일반선택"}
    area = read(*HEAD, box("[12시과01-01] 가."))[1][0]
    document = {"document": "[별책99] 시험 교육과정"}
    assert ext.check_subject(subject, area, document) == []
    assert "원문 제목" in ext.check_subject({**subject, "title": "다른 과목"}, area, document)[0]
    assert "원문의 구분은 일반선택" in ext.check_subject({**subject, "category": "진로선택"}, area, document)[0]


def test_subject_of_uses_the_longest_prefix():
    subjects = [{"prefix": "12음"}, {"prefix": "12음미"}, {"prefix": "10통과1-"}]
    assert ext.subject_of("12음미01-01", subjects)["prefix"] == "12음미"
    assert ext.subject_of("12음01-01", subjects)["prefix"] == "12음"
    assert ext.subject_of("10통과2-01-01", subjects) is None


# ---------------------------------------------------------------- 저장된 결과

def test_saved_counts():
    assert SAVED["count"] == len(SAVED["rows"]) == 4451
    assert len({row["code"] for row in SAVED["rows"]}) == 4440
    assert sum(1 for row in SAVED["rows"] if row["explanation"]) == 2670
    assert len(SAVED["areas"]) == 956
    assert not [row["code"] for row in SAVED["rows"] if "⟪" in row["content"] + (row["explanation"] or "")]


def test_saved_rows_match_the_shipped_data():
    fields = (("code", "code"), ("content", "statement"), ("explanation", "explanation"), ("area", "area"), ("curriculum_category", "category"))
    shipped = {(i["code"], i["subjectGroup"], i["subject"]): i for i in DATA}
    for row in SAVED["rows"]:
        item = shipped[row["code"], row["subject_group"], row["subject"]]
        assert [row[a] for a, _ in fields] == [item[b] for _, b in fields], row["code"]
        assert item["source"] == {"book": row["source_book"], "document": row["source_doc"]}


def test_every_fix_has_a_reason_and_changes_nothing_but_its_target():
    for fix in MANIFEST["fixes"]:
        assert fix["reason"] and fix["from"] != fix["to"]
    assert Counter(fix["from"] for fix in MANIFEST["fixes"]).most_common(1)[0][1] == 1


def test_documents_are_the_official_notice_with_full_hashes():
    assert [d["book"] for d in SAVED["sources"]] == ["별책2", *(f"별책{n}" for n in range(5, 23) if n != 15)]  # 별책15(통합교과)의 성취기준은 별책2 에서 읽는다
    for document in SAVED["sources"]:
        assert document["notice"] == "교육부 고시 제2022-33호"
        assert re.fullmatch(r"[0-9a-f]{64}", document["sha256"])


def test_missing_input_is_reported(tmp_path, capsys):
    assert ext.main(["--input", str(tmp_path)]) == 1
    assert "원문 파일이 없습니다" in capsys.readouterr().err

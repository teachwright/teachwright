"""tools/foreign-intl/convert.py 시험: 합성 HWPX 로 읽는 규칙을, 저장된 standards.json 으로 결과를 확인한다."""
from __future__ import annotations

import importlib.util
import json
import sys
import zipfile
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


conv = _load("foreign_intl_convert", HERE / "convert.py")

NS = 'xmlns:hp="http://www.hancom.co.kr/hwpml/2011/paragraph" xmlns:hs="http://www.hancom.co.kr/hwpml/2011/section"'


def para(text: str) -> str:
    return f"<hp:p><hp:run><hp:t>{text}</hp:t></hp:run></hp:p>"


def box(text: str) -> str:
    """성취기준을 담은 1×1 표 (원문이 성취기준을 상자에 넣는 꼴)."""
    cell = (f'<hp:tc><hp:subList>{para(text)}</hp:subList><hp:cellAddr colAddr="0" rowAddr="0"/>'
            '<hp:cellSpan colSpan="1" rowSpan="1"/></hp:tc>')
    return f'<hp:p><hp:run><hp:tbl rowCnt="1" colCnt="1"><hp:tr>{cell}</hp:tr></hp:tbl></hp:run></hp:p>'


def write_hwpx(path: Path, body: str) -> Path:
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("mimetype", "application/hwp+zip")
        z.writestr("Contents/section0.xml", f'<?xml version="1.0" encoding="UTF-8"?><hs:sec {NS}>{body}</hs:sec>')
    return path


def sample_body() -> str:
    """목차, 영역이 있는 과목, 영역 없는 과목(코드 오기), 들여오지 않는 과목."""
    return "".join([
        para("시험 기초"), para("시험 회화Ⅱ"),  # 목차: 다음 문단이 '1. 성격'이 아니므로 과목 절이 아니다
        para("시험 기초"), para("1. 성격"), para("[12시기-01-01] 성격 글 속 코드는 읽지 않는다."),
        para("나. 성취기준"),
        para("(1) 듣기"), para("영역 설명 문단은 버린다."),
        box("[12시기-01-01] 소리를 듣는다. [12시기 -01-02] 낱말을\n듣는다."),
        para("(2) 말하기"),
        box("[12시기-02-01] 말한다."),
        para("3. 교수･학습 및 평가"), para("[12시기-09-09] 교수 학습 절의 코드는 읽지 않는다."),
        para("시험 회화Ⅱ"), para("1. 목표"), para("나. 성취기준"),
        box("[12시회Ⅰ-01-01] 대화한다. [12시회Ⅰ-01-02] 묻고 답한다."),
        para("4. 교수･학습 및 평가의 방향"),
        para("시험 문화"), para("1. 목표"), para("나. 성취기준"), box("[12시문-01-01] 문화를 안다."),
    ])


def manifest(fixes: list[dict] | None = None) -> dict:
    return {
        "description": "시험", "basis": {"notice": "고시", "text": "근거", "where": "곳"}, "category": "진로선택",
        "documents": [{
            "id": "doc-1", "attNo": "1", "ncicPath": "경로", "fileName": "a.hwp", "sha256": "0" * 64,
            "notice": "교육부 고시 제2015-74호", "noticeDate": "2015-09-23", "book": "별책23(2015-74호)",
            "document": "[별책23] 시험 교육과정", "subjectGroup": "외국어 계열",
            "subjects": ["시험 기초", "시험 회화Ⅱ"], "excludedSubjects": ["시험 문화"],
            "codeFixes": fixes if fixes is not None else [{"subject": "시험 회화Ⅱ", "from": "12시회Ⅰ-", "to": "12시회Ⅱ-", "reason": "오기"}],
        }],
    }


@pytest.fixture()
def input_dir(tmp_path: Path) -> Path:
    d = tmp_path / "in"
    d.mkdir()
    write_hwpx(d / "1.hwpx", sample_body())
    return d


def test_reads_subjects_areas_and_statements(input_dir: Path) -> None:
    rows, report = conv.convert(input_dir, manifest())
    assert report["errors"] == []
    assert [(r["code"], r["subject"], r["area"], r["content"]) for r in rows] == [
        ("[12시기-01-01]", "시험 기초", "듣기", "소리를 듣는다."),
        ("[12시기-01-02]", "시험 기초", "듣기", "낱말을 듣는다."),
        ("[12시기-02-01]", "시험 기초", "말하기", "말한다."),
        ("[12시회Ⅱ-01-01]", "시험 회화Ⅱ", None, "대화한다."),
        ("[12시회Ⅱ-01-02]", "시험 회화Ⅱ", None, "묻고 답한다."),
    ]
    first = rows[0]
    assert (first["school_level"], first["grade_group"], first["curriculum_category"], first["explanation"]) == ("고등학교", "고등학교 선택 과목", "진로선택", None)
    assert (first["subject_group"], first["source_book"]) == ("외국어 계열", "별책23(2015-74호)")
    assert report["excludedStandards"] == 1
    assert report["codeFixes"][0]["applied"] == 2


def test_mixed_code_prefix_in_a_subject_is_an_error(input_dir: Path) -> None:
    """원문 오기(다른 과목 코드)를 고침 없이 두면 과목 안의 코드 앞자리가 둘이 되어 걸린다."""
    write_hwpx(input_dir / "1.hwpx", sample_body().replace("[12시기-02-01]", "[12시문-02-01]"))
    _, report = conv.convert(input_dir, manifest())
    assert any("시험 기초: 코드 앞자리가 하나가 아님" in e for e in report["errors"]), report["errors"]


def test_unused_fix_missing_subject_and_bad_hash_are_errors(input_dir: Path) -> None:
    m = manifest(fixes=[{"subject": "시험 기초", "from": "12없음-", "to": "12시기-", "reason": "x"}])
    m["documents"][0]["subjects"].append("없는 과목")
    (input_dir / "1.hwp").write_bytes(b"not the original")
    _, report = conv.convert(input_dir, m)
    errors = "\n".join(report["errors"])
    assert "쓰이지 않은 코드 고침" in errors
    assert "과목 절 '없는 과목'을 0번 찾음" in errors
    assert "1.hwp: sha256 이 sources.json 과 다름" in errors


def test_main_writes_checks_and_refuses_errors(input_dir: Path, tmp_path: Path) -> None:
    path = tmp_path / "sources.json"
    path.write_text(json.dumps(manifest(), ensure_ascii=False), encoding="utf-8")
    out = tmp_path / "standards.json"
    args = ["--input", str(input_dir), "--manifest", str(path), "--out", str(out)]
    assert conv.main(args) == 0
    saved = json.loads(out.read_text(encoding="utf-8"))
    assert saved["kind"] == "extraStandards" and saved["count"] == len(saved["rows"]) == 5
    assert saved["sources"][0]["notice"] == "교육부 고시 제2015-74호"
    assert conv.main([*args, "--check"]) == 0
    out.write_text("{}", encoding="utf-8")
    assert conv.main([*args, "--check"]) == 1
    (input_dir / "1.hwpx").unlink()
    assert conv.main(args) == 1
    assert out.read_text(encoding="utf-8") == "{}"


# ------------------------------------------------------------ 저장된 결과

@pytest.fixture(scope="module")
def stored() -> dict:
    return json.loads((HERE / "standards.json").read_text(encoding="utf-8"))


def test_stored_file_covers_the_59_subjects_of_table_6(stored: dict) -> None:
    sources = json.loads((HERE / "sources.json").read_text(encoding="utf-8"))
    wanted = [name for doc in sources["documents"] for name in doc["subjects"]]
    rows = stored["rows"]
    assert stored["count"] == len(rows) == 716
    assert len(wanted) == 59 and {r["subject"] for r in rows} == set(wanted)
    assert len({r["code"] for r in rows}) == 716
    assert all(r["content"] and r["code"].startswith("[12") for r in rows)
    assert [s["sha256"] for s in stored["sources"]] == [d["sha256"] for d in sources["documents"]]


def test_stored_file_is_merged_into_the_curriculum_data(stored: dict) -> None:
    data = json.loads((ROOT / "data" / "kr" / "2022" / "standards.json").read_text(encoding="utf-8"))
    books = ("별책23(2015-74호)", "별책24(2024-1호)")
    merged = {(i["code"], i["subject"], i["statement"]) for i in data["items"] if i["source"]["book"] in books}
    # 합칠 때 tools/standards_audit.py 의 글자 바로잡기(가운뎃점 ⋅ 하나로 등)를 거친다
    sys.path.insert(0, str(ROOT / "tools"))
    from standards_audit import fix_text
    assert merged == {(r["code"], r["subject"], fix_text(r["content"])) for r in stored["rows"]}

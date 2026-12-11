"""evidence_chain 조회 자료 시험: --lookup(MCP 결과) → 저장소 JSON → 스킬 묶음 마크다운 → 없음(코드만).

마크다운은 저장소의 shared/curriculum/2022 (스킬 묶음의 references/curriculum/2022 와 같은 파일)로 시험한다.
"""

import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from evidence_chain import check_chain, main
from evidence_chain_report import report_spec
from evidence_chain_scan import DataError, load_catalog
from evidence_chain_sources import empty_catalog, load_lookup, load_markdown, resolve_catalog

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "kr" / "2022"
MARKDOWN = ROOT / "shared" / "curriculum" / "2022"
SCRIPTS = ROOT / "shared" / "scripts"
JSON_CATALOG = load_catalog(DATA)
MD_CATALOG = load_markdown(MARKDOWN)

DESIGN = "[9과05-01] 힘의 평형\n[9과05-02] 여러 가지 힘\n"
RECORD = "학생A는 마찰력과 부력의 방향을 비교하고 중력과 탄성력의 크기를 설명함."
LOOKUP = {  # MCP get_standard 결과 꼴 (가져온 그대로 저장한 것)
    "count": 1,
    "standards": [{"id": "[9과05-01]", "code": "[9과05-01]",
                   "statement": "물체에 작용하는 힘을 화살표를 이용하여 나타내고, 힘의 평형을 이루는 조건을 설명할 수 있다.",
                   "schoolLevel": "중학교", "subject": "과학", "sourceDocument": "[별책9] 과학과 교육과정"}],
}


def stages(**texts: str) -> dict[str, list[str]]:
    return {key: text.splitlines() for key, text in texts.items()}


class MarkdownCatalogTest(unittest.TestCase):
    def test_markdown_matches_json_for_every_code(self):
        self.assertEqual(set(MD_CATALOG.standards), set(JSON_CATALOG.standards))
        for key, items in JSON_CATALOG.standards.items():
            with self.subTest(code=items[0]["code"]):
                md_items = MD_CATALOG.standards[key]
                self.assertEqual(sorted(i["statement"] for i in md_items), sorted(i["statement"] for i in items))
                self.assertEqual({i["schoolLevel"] for i in md_items}, {i["schoolLevel"] for i in items})

    def test_markdown_chain_result_matches_json(self):
        texts = stages(design=DESIGN + "[4과01-01] 초등\n[9과99-01] 없음\n", record=RECORD)
        by_json = check_chain(texts, JSON_CATALOG, "middle")
        by_md = check_chain(texts, MD_CATALOG, "middle")
        self.assertEqual([(f["kind"], f["code"]) for f in by_md["findings"]],
                         [(f["kind"], f["code"]) for f in by_json["findings"]])
        self.assertEqual([r["statement"] for r in by_md["rows"]], [r["statement"] for r in by_json["rows"]])
        self.assertEqual([r["school_level"] for r in by_md["rows"]], [r["school_level"] for r in by_json["rows"]])

    def test_markdown_catalog_names_its_origin_and_notices(self):
        self.assertTrue(MD_CATALOG.complete)
        self.assertIn("references/curriculum/2022", MD_CATALOG.origin)
        self.assertIn("교육부 고시 제2022-33호", MD_CATALOG.notices)
        self.assertIn("국가교육위원회 고시 제2024-3호", MD_CATALOG.notices)

    def test_missing_markdown_folder_is_a_data_error(self):
        with self.assertRaises(DataError):
            load_markdown(Path(tempfile.gettempdir()) / "없는폴더-evidence-chain")


class LookupCatalogTest(unittest.TestCase):
    def write_lookup(self, data: object) -> Path:
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        path = folder / "lookup.json"
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return path

    def test_reads_get_standard_results_and_level_labels(self):
        catalog = load_lookup(self.write_lookup([LOOKUP]))
        items = catalog.standards["9과05-01"]
        self.assertEqual(items[0]["schoolLevel"], "middle")
        self.assertEqual(items[0]["source"]["document"], "[별책9] 과학과 교육과정")
        self.assertFalse(catalog.complete)
        self.assertIn("lookup.json", catalog.origin)

    def test_codes_missing_from_lookup_need_checking_not_unknown(self):
        catalog = load_lookup(self.write_lookup(LOOKUP))
        result = check_chain(stages(design=DESIGN, items="[9과05-01]\n[9과05-02]"), catalog, "middle")
        kinds = [(f["kind"], f["code"]) for f in result["findings"]]
        self.assertNotIn("unknown_code", [kind for kind, _ in kinds])
        self.assertIn(("unchecked_code", None), kinds)
        row = result["rows"][1]
        self.assertIsNone(row["verified"])
        self.assertIn("확인 필요", json.dumps(report_spec(result, {}), ensure_ascii=False))

    def test_bad_lookup_is_a_data_error(self):
        for content in ({"nothing": 1}, [{"code": 3}]):
            with self.subTest(content=content), self.assertRaises(DataError):
                load_lookup(self.write_lookup(content))


class NoDataTest(unittest.TestCase):
    def test_codes_only_marks_every_code_unchecked(self):
        result = check_chain(stages(design=DESIGN + "[9과99-01]\n", items="[9과05-01]"), empty_catalog(), "middle")
        kinds = {f["kind"] for f in result["findings"]}
        self.assertIn("broken_chain", kinds)
        self.assertIn("unchecked_code", kinds)
        self.assertNotIn("unknown_code", kinds)
        self.assertEqual({row["verified"] for row in result["rows"]}, {None})
        self.assertEqual(result["data_origin"], empty_catalog().origin)

    def test_codes_only_still_flags_mixed_school_level_by_grade(self):
        result = check_chain(stages(design=DESIGN + "[4과01-01]\n"), empty_catalog(), "middle")
        self.assertIn("school_level_mix", {f["kind"] for f in result["findings"]})


class ResolveTest(unittest.TestCase):
    def test_priority_lookup_then_data_then_markdown_then_none(self):
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        lookup = folder / "lookup.json"
        lookup.write_text(json.dumps(LOOKUP, ensure_ascii=False), encoding="utf-8")
        missing = folder / "없음"
        self.assertFalse(resolve_catalog(lookup, None, [DATA], [MARKDOWN]).complete)
        self.assertIn("data/kr/2022", resolve_catalog(None, None, [missing, DATA], [MARKDOWN]).origin)
        self.assertIn("references", resolve_catalog(None, None, [missing], [MARKDOWN]).origin)
        self.assertEqual(resolve_catalog(None, None, [missing], [missing]).origin, empty_catalog().origin)

    def test_explicit_data_folder_must_exist(self):
        with self.assertRaises(DataError):
            resolve_catalog(None, Path(tempfile.gettempdir()) / "없는폴더-evidence-chain", [DATA], [MARKDOWN])

    def test_command_reports_which_source_was_used(self):
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        design = folder / "설계.txt"
        design.write_text(DESIGN, encoding="utf-8")
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            code = main(["--design", str(design), "--data", str(DATA), "-o", str(folder / "r.hwpx")])
        self.assertEqual(code, 0, buffer.getvalue())
        self.assertIn("점검 자료: 저장소 데이터", buffer.getvalue())


def fake_skill(folder: Path, with_references: bool) -> Path:
    """스킬 묶음 구조를 흉내 낸다: <스킬>/scripts/(공용 스크립트), <스킬>/references/curriculum/2022."""
    skill = folder / "rubric"
    shutil.copytree(SCRIPTS, skill / "scripts", ignore=shutil.ignore_patterns("test_*", "__pycache__", "*.png"))
    if with_references:
        shutil.copytree(MARKDOWN, skill / "references" / "curriculum" / "2022")
    return skill


class BundleTest(unittest.TestCase):
    """저장소 데이터 없이 스킬 묶음 안에서 돈다 (별도 파이썬 프로세스, -E·-s 로 환경 변수·사용자 패키지를 막음)."""

    def run_bundle(self, with_references: bool) -> tuple[int, str]:
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        skill = fake_skill(folder, with_references)
        (folder / "설계.txt").write_text(DESIGN + "[9과99-01]\n", encoding="utf-8")
        (folder / "문항.txt").write_text("[9과05-01]\n", encoding="utf-8")
        env = {key: value for key, value in os.environ.items() if key != "TEACHWRIGHT_DATA"}
        done = subprocess.run(
            [sys.executable, "-E", "-s", str(skill / "scripts" / "evidence_chain.py"), "--design", "설계.txt",
             "--items", "문항.txt", "-o", "보고서.hwpx"],
            cwd=folder, env=env, capture_output=True, encoding="utf-8", timeout=120, check=False)
        if done.returncode == 0:
            self.assertTrue((folder / "보고서.hwpx").is_file())
        return done.returncode, done.stdout + done.stderr

    def test_runs_from_bundle_markdown(self):
        code, printed = self.run_bundle(with_references=True)
        self.assertEqual(code, 0, printed)
        self.assertIn("점검 자료: 스킬 묶음", printed)
        self.assertIn("[9과99-01] 2022 데이터에 없는 코드", printed)

    def test_runs_without_any_curriculum_data(self):
        code, printed = self.run_bundle(with_references=False)
        self.assertEqual(code, 0, printed)
        self.assertIn("확인 필요", printed)
        self.assertNotIn("2022 데이터에 없는 코드", printed)


if __name__ == "__main__":
    unittest.main()

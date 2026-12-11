"""근거 사슬 보고서(shared/scripts/evidence_chain*.py)를 스킬에 연결한 것을 본다 (2026-12-11, b10).

- 루브릭·문항·세특·단원 설계 SKILL.md 는 안내 한 줄만 두고, 실행 방법과 조회 순서는 shared/evidence-chain.md 한 곳에 쓴다.
- build 는 그 문서가 언급한 scripts/evidence_chain.py 를 따라 import 하는 스크립트까지 네 스킬 묶음에 싣는다.
- 묶음을 풀어 저장소 데이터 없이 돌리면 묶음 안 성취기준 원문(references/curriculum/2022)으로 점검한다.
- Gemini 웹 가벼운 판은 hwpx 를 만들 수 없어 근거 사슬 파일을 늘 뺀다 (파일 99개 한도의 여유도 지킨다).
"""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from build import MAX_SKILL_FILES, check
from gemini_lite import make_lite

ROOT = Path(__file__).resolve().parent.parent
WIRED = ("rubric", "assessment-items", "subject-record", "unit-design")
GUIDE = "references/evidence-chain.md"
SCRIPTS = tuple(f"scripts/evidence_chain{part}.py" for part in ("", "_report", "_scan", "_sources", "_words"))
BUNDLE_ORIGIN = "점검 자료: 스킬 묶음 성취기준 원문"
DESIGN = "○○중학교 단원 설계\n[9과05-01] 물질의 구성\n[9과05-02] 원소와 원자\n"
RUBRIC = "평가 요소 [9과05-01] 모형으로 나타내기\n"
RUN_TIMEOUT = 120


class SkillGuideTest(unittest.TestCase):
    def test_each_wired_skill_has_one_guide_line(self):
        for name in WIRED:
            text = (ROOT / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
            with self.subTest(skill=name):
                self.assertEqual(text.count(GUIDE), 1)
                line = next(line for line in text.splitlines() if GUIDE in line)
                self.assertIn("교사가 원하면", line)

    def test_details_live_in_one_shared_document(self):
        text = (ROOT / "shared" / "evidence-chain.md").read_text(encoding="utf-8")
        for words in ("scripts/evidence_chain.py", "--lookup", "점검 자료", "확인 필요"):
            with self.subTest(words=words):
                self.assertIn(words, text)


class BundleTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifests, errors = check(ROOT)
        assert not errors, errors

    def test_scripts_and_guide_are_bundled(self):
        for name in WIRED:
            files = self.manifests[name]
            with self.subTest(skill=name):
                for path in (GUIDE, *SCRIPTS):
                    self.assertIn(path, files)
                self.assertLessEqual(len(files), MAX_SKILL_FILES)

    def test_other_skills_do_not_carry_it(self):
        for name, files in self.manifests.items():
            if name not in WIRED:
                with self.subTest(skill=name):
                    self.assertNotIn(SCRIPTS[0], files)

    def test_gemini_lite_drops_it(self):
        for name in WIRED:
            lite = make_lite(self.manifests[name])
            with self.subTest(skill=name):
                self.assertFalse([p for p in lite.files if "evidence" in p and "chain" in p])

    def test_gemini_lite_drops_hwpx_writer_companions(self):
        # 근거 사슬이 import 해 세특에도 make_hwpx 가 실린다. 가벼운 판에서 생성기가 빠지면 짝 파일도 쓸 곳이 없다
        for name in WIRED:
            lite = make_lite(self.manifests[name])
            with self.subTest(skill=name):
                self.assertNotIn("scripts/make_hwpx.py", lite.files)
                self.assertFalse([p for p in lite.files if p.startswith("scripts/make_hwpx_")])

    def test_bundle_runs_without_repository_data(self):
        for name in WIRED:
            with self.subTest(skill=name), tempfile.TemporaryDirectory() as tmp:
                output = self._run_in_bundle(name, Path(tmp))
                self.assertIn(BUNDLE_ORIGIN, output)
                self.assertTrue((Path(tmp) / "work" / "보고서.hwpx").is_file())

    def _run_in_bundle(self, name: str, tmp: Path) -> str:
        skill = tmp / name
        for path, source in self.manifests[name].items():
            target = skill / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(source.read_bytes())
        work = tmp / "work"
        work.mkdir()
        (work / "design.txt").write_text(DESIGN, encoding="utf-8")
        (work / "rubric.txt").write_text(RUBRIC, encoding="utf-8")
        env = {k: v for k, v in os.environ.items() if k != "TEACHWRIGHT_DATA"}
        result = subprocess.run(
            [sys.executable, "-E", "-s", str(skill / SCRIPTS[0]), "--design", "design.txt",
             "--rubric", "rubric.txt", "-o", "보고서.hwpx"],
            cwd=work, env=env, capture_output=True, text=True, encoding="utf-8", timeout=RUN_TIMEOUT)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout


if __name__ == "__main__":
    unittest.main()

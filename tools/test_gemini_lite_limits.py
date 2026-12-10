"""실제 스킬마다 Gemini 웹 가벼운 판이 파일 수·용량 한도 안에 드는지 본다.

빌드(tools/build.py)까지 가지 않아도, 스킬에 파일을 더해 가벼운 판이 한도를 넘으면 이 시험에서 먼저 잡힌다.
넘치면 tools/gemini_lite.py 의 LITE_TIERS 에 쓸모가 낮은 파일 단계를 더한다.
"""

import unittest
from pathlib import Path

from build import check
from gemini_lite import GEMINI_MAX_BYTES, LITE_MAX_FILES, SKILL_MD, lite_errors, make_lite

ROOT = Path(__file__).resolve().parent.parent


class GeminiLiteLimitTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        manifests, errors = check(ROOT)
        assert not errors, errors
        cls.lites = {name: make_lite(files) for name, files in manifests.items()}

    def test_every_skill_has_a_lite_version(self):
        skills = {p.parent.name for p in (ROOT / "skills").glob("*/SKILL.md")}
        self.assertEqual(set(self.lites), skills)

    def test_file_count_within_limit(self):
        for name, lite in self.lites.items():
            with self.subTest(skill=name):
                self.assertLessEqual(len(lite.files), LITE_MAX_FILES,
                                     f"{name}: {len(lite.files)}개. LITE_TIERS 에 줄일 단계를 더해야 함")

    def test_total_size_within_limit(self):
        for name, lite in self.lites.items():
            with self.subTest(skill=name):
                size = sum(p.stat().st_size for p in lite.files.values())
                self.assertLess(size, GEMINI_MAX_BYTES)

    def test_build_check_reports_no_errors(self):
        for name, lite in self.lites.items():
            with self.subTest(skill=name):
                self.assertEqual(lite_errors(name, lite), [])

    def test_skill_md_is_kept(self):
        for name, lite in self.lites.items():
            with self.subTest(skill=name):
                self.assertIn(SKILL_MD, lite.files)


if __name__ == "__main__":
    unittest.main()

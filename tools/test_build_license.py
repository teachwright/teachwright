"""빌드한 스킬의 LICENSE 끝에 NOTICE.md 전문을 붙이는지 본다 (test_build.py 가 800줄 상한에 닿아 나눔)."""
import tempfile
import unittest
import zipfile
from pathlib import Path

from build import MAX_SKILL_FILES, NOTICE_HEADER, build, check, license_with_notice
from test_build import VALID_SKILL, write, write_plugin_meta


class NoticeInLicenseTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        write_plugin_meta(self.root)
        write(self.root / "skills/sample-skill/SKILL.md", VALID_SKILL)
        write(self.root / "skills/sample-skill/references/a.md", "A")
        write(self.root / "skills/sample-skill/scripts/tool.py", "print('tool')")

    def tearDown(self):
        self.tmp.cleanup()

    def test_notice_is_appended_to_license_without_adding_a_file(self):
        # LICENSE 가 "NOTICE.md를 보세요"라고 하는데 스킬 폴더에 NOTICE.md 가 없었다.
        # 파일을 따로 넣으면 class-slides 가 201개가 되므로, LICENSE 끝에 붙인다.
        write(self.root / "LICENSE", "MIT 라이선스 전문. NOTICE.md를 보세요.")
        self.assertEqual(build(self.root), [])
        with zipfile.ZipFile(self.root / "dist/claude-ai/sample-skill.zip") as archive:
            count_without_notice = len(archive.namelist())
        write(self.root / "NOTICE.md", "# 제3자 고지\n교육과정 데이터 출처")
        self.assertEqual(build(self.root), [])
        with zipfile.ZipFile(self.root / "dist/claude-ai/sample-skill.zip") as archive:
            names = archive.namelist()
            text = archive.read("sample-skill/LICENSE").decode("utf-8")
        self.assertEqual(len(names), count_without_notice)
        self.assertNotIn("sample-skill/NOTICE.md", names)
        self.assertTrue(text.startswith("MIT 라이선스 전문."))
        self.assertIn("교육과정 데이터 출처", text)
        for folder in ("dist/claude-plugin/kit", "dist/claude-plugin/kit/skills/sample-skill"):
            self.assertIn("교육과정 데이터 출처", (self.root / folder / "LICENSE").read_text(encoding="utf-8"))
            self.assertFalse((self.root / folder / "NOTICE.md").exists())

    def test_license_with_notice_keeps_license_text_first(self):
        self.assertEqual(license_with_notice("MIT\n", None), "MIT\n")
        combined = license_with_notice("MIT\n\n", "고지\n")
        self.assertTrue(combined.startswith("MIT" + NOTICE_HEADER))
        self.assertTrue(combined.endswith("고지\n"))


class RealRepoLicenseTest(unittest.TestCase):
    """실제 저장소: 스킬마다 NOTICE 를 붙인 LICENSE 가 들어가고, 그래도 200개 상한 안이다."""

    def test_every_real_skill_stays_within_file_limit_with_notice_in_license(self):
        repo = Path(__file__).resolve().parent.parent
        notice = (repo / "NOTICE.md").read_text(encoding="utf-8")
        manifests, errors = check(repo)
        self.assertEqual(errors, [])
        self.assertEqual(len(manifests), 10)
        for name, files in manifests.items():
            self.assertLessEqual(len(files), MAX_SKILL_FILES, name)
            self.assertNotIn("NOTICE.md", files, name)
            self.assertIn(notice.strip(), files["LICENSE"].read_text(encoding="utf-8"), name)


if __name__ == "__main__":
    unittest.main()

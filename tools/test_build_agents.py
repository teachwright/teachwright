"""Gemini 웹·Antigravity·ChatGPT 출력 시험 (tools/build_agents.py)."""

import tempfile
import unittest
import zipfile
from pathlib import Path

from build import build
from test_build import VALID_SKILL, write, write_plugin_meta


class AgentOutputsTest(unittest.TestCase):
    def make_root(self, tmp: str, extra_files: dict[str, str] | None = None) -> Path:
        root = Path(tmp)
        write_plugin_meta(root)
        write(root / "skills/sample-skill/SKILL.md", VALID_SKILL)
        write(root / "shared/scripts/tool.py", "print(1)\n")
        write(root / "shared/a.md", "참고")
        for relative, text in (extra_files or {}).items():
            write(root / relative, text)
        return root

    def test_antigravity_plugin_project_and_chatgpt_zip_are_built(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.make_root(tmp)
            self.assertEqual(build(root), [])
            dist = root / "dist"
            self.assertTrue((dist / "antigravity/kit/plugin.json").is_file())
            self.assertTrue((dist / "antigravity/kit/mcp_config.json").is_file())
            self.assertTrue((dist / "antigravity/kit/skills/sample-skill/SKILL.md").is_file())
            self.assertTrue((dist / "antigravity/project/.agents/mcp_config.json").is_file())
            self.assertTrue((dist / "antigravity/project/.agents/skills/sample-skill/SKILL.md").is_file())
            with zipfile.ZipFile(dist / "chatgpt/kit-plugin.zip") as archive:
                names = set(archive.namelist())
            self.assertIn("kit/mcp.json", names)
            self.assertIn("kit/.codex-plugin/plugin.json", names)
            self.assertIn("kit/skills/sample-skill/SKILL.md", names)

    def test_gemini_web_zip_renames_license(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.make_root(tmp, {"LICENSE": "MIT"})
            self.assertEqual(build(root), [])
            with zipfile.ZipFile(root / "dist/gemini-web/sample-skill.zip") as archive:
                names = set(archive.namelist())
            self.assertIn("sample-skill/SKILL.md", names)
            self.assertIn("sample-skill/LICENSE.txt", names)
            self.assertNotIn("sample-skill/LICENSE", names)

    def test_gemini_web_skips_skill_with_archive_file_and_says_why(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.make_root(tmp, {"skills/sample-skill/assets/form.hwpx": "zip"})
            self.assertEqual(build(root), [])
            gemini = root / "dist/gemini-web"
            self.assertFalse((gemini / "sample-skill.zip").exists())
            guide = (gemini / "README.md").read_text(encoding="utf-8")
            self.assertIn("`sample-skill`", guide)
            self.assertIn("form.hwpx", guide)

    def test_blockers_report_file_count_and_unsupported_types(self):
        from build_agents import GEMINI_MAX_FILES, gemini_web_blockers
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "a.md"
            source.write_text("x", encoding="utf-8")
            many = {f"f{i}.md": source for i in range(GEMINI_MAX_FILES + 1)}
            self.assertTrue(any("파일" in reason for reason in gemini_web_blockers(many)))
            self.assertTrue(any("형식" in reason for reason in gemini_web_blockers({"x.woff2": source})))
            self.assertEqual(gemini_web_blockers({"SKILL.md": source}), [])


if __name__ == "__main__":
    unittest.main()

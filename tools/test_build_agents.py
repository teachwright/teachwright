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

    def test_gemini_web_zip_has_skill_md_on_top_with_note_and_renamed_license(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.make_root(tmp, {"LICENSE": "MIT"})
            self.assertEqual(build(root), [])
            with zipfile.ZipFile(root / "dist/gemini-web/sample-skill.zip") as archive:
                names = set(archive.namelist())
                skill = archive.read("SKILL.md").decode("utf-8")
            self.assertIn("SKILL.md", names)          # 폴더 없이 맨 위에
            self.assertIn("LICENSE.txt", names)
            self.assertNotIn("LICENSE", names)
            self.assertTrue(skill.startswith("---\nname: sample-skill\n"))
            self.assertIn("한글(hwpx) 파일을 만들 수 없다", skill)
            self.assertIn("스크립트가 들어 있지 않다", skill)
            self.assertIn("메모에 없는 성품·태도 낱말", skill)   # 2026-12-12 Gemini 웹 학생부 3개가 모두 이 말을 붙였다
            # 2026-12-31 웹 시험: 초안의 칭찬을 모두 빼고, 체육대회를 다른 행사 이름으로 바꾸었다
            self.assertIn("초안의 칭찬은", skill)
            self.assertIn("행사 이름은 초안 그대로", skill)
            self.assertIn("그대로 맨 위에 쓴다", skill)          # 진도표가 책임 안내를 빠뜨렸다
            original = (root / "skills/sample-skill/SKILL.md").read_text(encoding="utf-8")
            self.assertNotIn("한글(hwpx)", original)   # 원본 SKILL.md 는 그대로
            self.assertTrue(skill.endswith(original.split("---\n", 2)[2]))   # 본문 끝은 원본 그대로

    def test_gemini_web_lite_drops_archive_and_scripts_that_need_it_and_says_why(self):
        script = "from pathlib import Path\nPath('assets/form.hwpx').read_bytes()\n"
        with tempfile.TemporaryDirectory() as tmp:
            root = self.make_root(tmp, {"skills/sample-skill/assets/form.hwpx": "zip",
                                        "skills/sample-skill/scripts/make_form.py": script,
                                        "skills/sample-skill/scripts/keep.py": "print(1)\n"})
            self.assertEqual(build(root), [])
            gemini = root / "dist/gemini-web"
            with zipfile.ZipFile(gemini / "sample-skill.zip") as archive:
                names = set(archive.namelist())
            self.assertNotIn("assets/form.hwpx", names)
            self.assertNotIn("scripts/make_form.py", names)
            self.assertNotIn("scripts/keep.py", names)   # Gemini 채팅은 스크립트가 든 스킬을 못 불러와 모두 뺀다
            guide = (gemini / "README.md").read_text(encoding="utf-8")
            self.assertIn("`sample-skill`", guide)
            self.assertIn("assets/form.hwpx", guide)
            self.assertIn("scripts/make_form.py", guide)

    def test_lite_trims_to_under_100_files_by_tier_and_keeps_original_when_small(self):
        from gemini_lite import LITE_MAX_FILES, make_lite
        CORE_IDEAS_TIER = "교육과정 보조 자료(핵심 아이디어·내용 요소·교수학습 및 평가 원문)"
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "a.md"
            source.write_text("x", encoding="utf-8")
            files = {"SKILL.md": source, **{f"references/r{i}.md": source for i in range(60)},
                     **{f"references/curriculum/core-ideas/c{i}.md": source for i in range(60)}}
            lite = make_lite(files)
            self.assertLessEqual(len(lite.files), LITE_MAX_FILES)
            self.assertIn("SKILL.md", lite.files)
            self.assertEqual(len(lite.removed[CORE_IDEAS_TIER]), 60)
            small = make_lite({"SKILL.md": source, "references/curriculum/core-ideas/a.md": source})
            self.assertIn("references/curriculum/core-ideas/a.md", small.files)   # 한도 안이면 더 빼지 않는다

    def test_lite_reports_error_when_it_cannot_fit(self):
        from gemini_lite import lite_errors, make_lite
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "a.md"
            source.write_text("x", encoding="utf-8")
            lite = make_lite({"SKILL.md": source, **{f"references/r{i}.md": source for i in range(150)}})
            self.assertTrue(any("한도" in e for e in lite_errors("big", lite)))

    def test_lite_drops_raw_images_fonts_and_big_files(self):
        from gemini_lite import LITE_MAX_FILE_BYTES, make_lite
        with tempfile.TemporaryDirectory() as tmp:
            small = Path(tmp) / "a.md"
            small.write_text("x", encoding="utf-8")
            big = Path(tmp) / "big.json"
            big.write_bytes(b"0" * LITE_MAX_FILE_BYTES)
            lite = make_lite({"SKILL.md": small, "a.png": small, "f.woff2": small, "big.json": big, "k.json": small})
            self.assertEqual(set(lite.files), {"SKILL.md", "k.json"})

    def test_chatgpt_zip_drops_plugin_only_files_but_codex_plugin_keeps_them(self):
        from unittest import mock
        import build
        extra = ("assets/packs/art.pack", "extras/pack.zip")
        with tempfile.TemporaryDirectory() as tmp:
            root = self.make_root(tmp, {"extras/pack.zip": "big"})
            with mock.patch.dict(build.PLUGIN_ONLY_FILES, {"sample-skill": (extra,)}):
                self.assertEqual(build.build(root), [])
            with zipfile.ZipFile(root / "dist/chatgpt/kit-plugin.zip") as archive:
                names = set(archive.namelist())
            readme = (root / "dist/chatgpt/README.md").read_text(encoding="utf-8")
            self.assertIn("kit/skills/sample-skill/SKILL.md", names)
            self.assertNotIn("kit/skills/sample-skill/assets/packs/art.pack", names)
            self.assertIn("skills/sample-skill/assets/packs/art.pack", readme)
            self.assertTrue((root / "dist/codex-plugin/kit/skills/sample-skill/assets/packs/art.pack").is_file())


if __name__ == "__main__":
    unittest.main()

"""릴리스 첨부 파일 시험: release.yml 이 새 출력물(ChatGPT·Gemini 웹·Antigravity)을 릴리스에 올리고, 안내 문서가 그에 맞는가."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RELEASE = ROOT / ".github" / "workflows" / "release.yml"
INSTALL = ROOT / "docs" / "guide" / "install.md"
CHATGPT_ZIP_LIMIT_MB = 30   # ChatGPT 업로드 한도는 문서에 없다. 목표치


def _bundle_lines(text: str) -> str:
    """'릴리스 파일 묶기' 단계의 명령."""
    return text.split("릴리스 파일 묶기", 1)[1].split("cat > release-notes.md", 1)[0]


class ReleaseAssetsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.text = RELEASE.read_text(encoding="utf-8")
        self.bundle = _bundle_lines(self.text)

    def test_new_outputs_are_bundled_with_teachwright_prefixed_names(self) -> None:
        self.assertIn("release/teachwright-antigravity.zip dist/antigravity/teachwright", self.bundle)
        self.assertIn("cp dist/chatgpt/teachwright-plugin.zip release/teachwright-chatgpt-plugin.zip", self.bundle)
        self.assertIn("release/teachwright-gemini-web.zip dist/gemini-web", self.bundle)

    def test_bundle_names_do_not_collide_with_claude_ai_skill_zips(self) -> None:
        # claude-ai/<스킬>.zip 은 이름을 그대로 올린다. 새 묶음은 모두 teachwright- 로 시작해 겹치지 않는다
        names = re.findall(r"release/([\w.-]+\.zip)", self.bundle)
        self.assertTrue(names)
        self.assertEqual(len(names), len(set(names)))
        self.assertTrue(all(name.startswith("teachwright-") for name in names), names)

    def test_release_notes_and_upload_comment_mention_new_assets(self) -> None:
        for asset in ("teachwright-antigravity.zip", "teachwright-chatgpt-plugin.zip", "teachwright-gemini-web.zip"):
            self.assertGreaterEqual(self.text.count(asset), 2, asset)   # 묶기 + 릴리스 노트
        self.assertIn("release/*.zip", self.text)   # 올리는 곳은 release/ 안의 모든 zip 이라 새 묶음도 자동으로 올라간다

    def test_release_notes_include_this_version_of_the_changelog(self) -> None:
        self.assertIn('release_check.py notes "$VERSION" > changes.md', self.bundle)   # 글을 쓰기 전에 꺼낸다
        notes = self.text.split("cat > release-notes.md <<EOF", 1)[1].split("\n          EOF", 1)[0]
        self.assertLess(notes.index("$(cat changes.md)"), notes.index("claude.ai"))   # 바뀐 점이 설치 안내보다 앞

    def test_release_notes_ask_teachers_to_check_and_skip_unpublished_npm_package(self) -> None:
        notes = self.text.split("cat > release-notes.md <<EOF", 1)[1].split("\n          EOF", 1)[0]
        self.assertLess(notes.index("선생님이 꼭 확인해 주세요"), notes.index("$(cat changes.md)"))   # 바뀐 점보다 먼저 보인다
        self.assertIn("https://mcp.teachwright.dev/mcp", notes)
        self.assertNotIn("npx", notes)   # teachwright-mcp 는 npm 에 아직 없다

    def test_install_guide_no_longer_says_assets_are_missing_from_release(self) -> None:
        guide = INSTALL.read_text(encoding="utf-8")
        for section in ("## 7. Antigravity", "## 8. Gemini 웹 앱", "## 9. ChatGPT"):
            body = guide.split(section, 1)[1].split("\n## ", 1)[0]
            self.assertNotIn("릴리스 파일에는 아직 들어 있지 않습니다", body, section)
            self.assertIn("teachwright-", body, section)   # 릴리스 파일 이름을 안내한다
        self.assertIn("agy plugin install", guide)
        self.assertIn("풀", guide.split("## 7. Antigravity", 1)[1])   # zip 째로는 설치되지 않아 풀어서 쓴다


if __name__ == "__main__":
    unittest.main()

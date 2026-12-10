"""배포 설정 시험: 마켓플레이스 파일, plugin.json(Claude·Codex), 릴리스 자동화가 서로 맞는지 본다."""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MARKETPLACE = ROOT / "plugins" / "claude" / ".claude-plugin" / "marketplace.json"
PLUGIN = ROOT / "plugins" / "claude" / ".claude-plugin" / "plugin.json"
CODEX_PLUGIN = ROOT / "plugins" / "codex" / "plugin.json"
CODEX_FALLBACK = ROOT / "plugins" / "codex" / ".codex-plugin" / "plugin.json"
CODEX_MARKETPLACE = ROOT / "plugins" / "codex" / "marketplace.json"
RELEASE = ROOT / ".github" / "workflows" / "release.yml"
NAME_RULE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
KEBAB = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
REPO_URL = "https://github.com/teachwright/teachwright"
PROJECT_EMAIL = "contact@teachwright.dev"
CODEX_INSTALL_POLICIES = {"AVAILABLE", "INSTALLED_BY_DEFAULT", "NOT_AVAILABLE"}


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


class MarketplaceTest(unittest.TestCase):
    def setUp(self) -> None:
        self.market = load(MARKETPLACE)
        self.plugin = load(PLUGIN)

    def test_required_fields_and_name_rules(self) -> None:
        self.assertTrue(NAME_RULE.match(self.market["name"]))
        self.assertTrue(self.market["owner"]["name"])
        self.assertTrue(self.market.get("description"))
        self.assertEqual(len(self.market["plugins"]), 1)

    def test_entry_name_matches_plugin_manifest(self) -> None:
        # 이름이 다르면 설치할 때 "not found in marketplace"가 난다
        self.assertEqual(self.market["plugins"][0]["name"], self.plugin["name"])

    def test_source_points_at_the_built_plugin_branch(self) -> None:
        source = self.market["plugins"][0]["source"]
        self.assertEqual(source["source"], "github")
        self.assertEqual(source["ref"], "plugin")
        self.assertTrue(self.plugin["repository"].endswith("/" + source["repo"]))

    def test_entry_does_not_override_plugin_version(self) -> None:
        # 버전은 plugin.json 한 곳에만 둔다 (둘 다 있으면 plugin.json이 이기고 검사가 경고한다)
        self.assertNotIn("version", self.market["plugins"][0])
        self.assertRegex(self.plugin["version"], r"^\d+\.\d+\.\d+$")


class PublicMetadataTest(unittest.TestCase):
    """공개 저장소에 개인 연락처가 남지 않고, 라이선스가 MIT로 맞는지 본다."""

    def test_manifests_have_only_project_email_and_use_mit(self) -> None:
        # 개인 이메일은 싣지 않는다. 프로젝트 공식 주소(contact@teachwright.dev)만 허용한다.
        for path in (PLUGIN, CODEX_PLUGIN, CODEX_FALLBACK, MARKETPLACE, CODEX_MARKETPLACE):
            text = path.read_text(encoding="utf-8")
            emails = set(re.findall(r"[\w.+-]+@[\w-]+\.[\w.]+", text))
            self.assertLessEqual(emails, {PROJECT_EMAIL}, path)
        for path in (PLUGIN, CODEX_PLUGIN, CODEX_FALLBACK):
            meta = load(path)
            self.assertEqual(meta["license"], "MIT", path)
            self.assertEqual(meta["repository"], REPO_URL, path)


class CodexPluginTest(unittest.TestCase):
    def setUp(self) -> None:
        self.claude = load(PLUGIN)
        self.codex = load(CODEX_PLUGIN)
        self.fallback = load(CODEX_FALLBACK)
        self.market = load(CODEX_MARKETPLACE)

    def test_identity_matches_claude_plugin(self) -> None:
        for meta in (self.codex, self.fallback):
            self.assertTrue(KEBAB.match(meta["name"]))
            self.assertEqual((meta["name"], meta["version"]), (self.claude["name"], self.claude["version"]))
            self.assertTrue(meta["description"])

    def test_portable_manifest_keeps_openai_settings_under_extension(self) -> None:
        # 공개 형식: 이름·버전·설명은 맨 위, OpenAI 전용 설정은 extensions["com.openai"] 아래
        self.assertIn("agent-plugins.org", self.codex["$schema"])
        interface = self.codex["extensions"]["com.openai"]["interface"]
        self.assertTrue(interface["displayName"])
        self.assertNotIn("interface", self.codex)
        self.assertEqual(self.fallback["skills"], "./skills/")

    def test_marketplace_entry_has_required_policy_and_category(self) -> None:
        self.assertTrue(NAME_RULE.match(self.market["name"]))
        entry = self.market["plugins"][0]
        self.assertEqual(entry["name"], self.codex["name"])
        self.assertIn(entry["policy"]["installation"], CODEX_INSTALL_POLICIES)
        self.assertTrue(entry["policy"]["authentication"])
        self.assertTrue(entry["category"])
        source = entry["source"]
        self.assertTrue(source["path"].startswith("./"))
        self.assertTrue(source["url"].startswith(REPO_URL))


@unittest.skipUnless(RELEASE.exists(), "release.yml은 아직 만들지 않았다 (만들면 이 시험이 켜진다)")
class ReleaseWorkflowTest(unittest.TestCase):
    def test_release_checks_version_and_publishes_both_outputs(self) -> None:
        text = RELEASE.read_text(encoding="utf-8")
        self.assertIn("plugin.json", text)
        self.assertIn("python -m pytest", text)
        self.assertIn("dist/claude-ai/*.zip", text)
        self.assertIn("push origin plugin", text)
        self.assertNotRegex(text, r"push\s+(-f|--force)")   # plugin 가지 기록을 지우지 않는다


if __name__ == "__main__":
    unittest.main()

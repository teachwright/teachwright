"""플러그인을 설치하면 원격 교육과정 MCP가 함께 연결되는지 본다.

Claude Code 플러그인은 플러그인 바탕 폴더의 .mcp.json 을 읽고,
Codex 플러그인은 맨 위 plugin.json(이식형)이 있으면 맨 위 mcp.json 만 읽고, 없을 때만 .codex-plugin/plugin.json 의
mcpServers 가 가리키는 파일을 읽는다. 0.1.1 은 plugin.json 만 있고 mcp.json 이 없어 교육과정 도구가 하나도 실리지 않았다.
"""

import json
import tempfile
import unittest
import zipfile
from pathlib import Path

import build
import build_agents

ROOT = Path(__file__).resolve().parent.parent
REMOTE_URL = "https://mcp.teachwright.dev/mcp"
PLUGIN_DIRS = ("plugins/claude", "plugins/codex")
PORTABLE_SCHEMA = "https://agent-plugins.org/schemas/1.0.0/mcp.schema.json"


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


class PluginMcpTest(unittest.TestCase):
    def test_each_plugin_points_to_remote_server(self):
        for plugin_dir in PLUGIN_DIRS:
            config = read_json(ROOT / plugin_dir / ".mcp.json")
            server = config["mcpServers"]["teachwright"]
            self.assertEqual(server, {"type": "http", "url": REMOTE_URL}, plugin_dir)

    def test_codex_manifest_references_mcp_file_inside_plugin(self):
        manifest = read_json(ROOT / "plugins/codex/.codex-plugin/plugin.json")
        self.assertEqual(manifest["mcpServers"], "./.mcp.json")

    def test_build_ships_mcp_file_in_both_plugins(self):
        # 빌드가 플러그인 설정 폴더를 통째로 옮기는 단계(_plugin_shell)에서 .mcp.json 이 함께 가는지 본다
        with tempfile.TemporaryDirectory() as tmp:
            for config_dir in (build.CLAUDE_PLUGIN_DIR, build.CODEX_PLUGIN_DIR):
                out = Path(tmp) / config_dir.replace("/", "-")
                build._plugin_shell(ROOT, config_dir, out)
                shipped = out / ".mcp.json"
                self.assertTrue(shipped.is_file(), shipped)
                self.assertEqual(read_json(shipped)["mcpServers"]["teachwright"]["url"], REMOTE_URL)

    def test_built_codex_plugin_has_the_mcp_file_codex_reads(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "codex"
            build._plugin_shell(ROOT, build.CODEX_PLUGIN_DIR, out)
            if not (out / "plugin.json").is_file():     # 이식형을 버리면 .mcp.json 을 읽는다 (위 시험이 본다)
                return
            config = read_json(out / "mcp.json")
        self.assertEqual(config["$schema"], PORTABLE_SCHEMA)
        # 서버에 extensions(com.openai 인증 묶음)를 넣으면 Codex 0.175.0 이 그 서버를 싣지 않는다 (2026-12-26 확인)
        self.assertEqual(config["mcpServers"], {"teachwright": {"type": "streamable-http", "url": REMOTE_URL}})

    def test_chatgpt_zip_keeps_both_manifests_and_its_own_mcp_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            build._plugin_shell(ROOT, build.CODEX_PLUGIN_DIR, target / build.OUT_CODEX_PLUGIN / "teachwright")
            build_agents.write_agent_outputs(ROOT, {}, target, "teachwright")
            with zipfile.ZipFile(target / "chatgpt/teachwright-plugin.zip") as archive:
                names = archive.namelist()
                config = json.loads(archive.read("teachwright/mcp.json"))
        for name in ("plugin.json", ".codex-plugin/plugin.json", ".mcp.json", "mcp.json"):
            self.assertEqual(names.count(f"teachwright/{name}"), 1, name)
        self.assertEqual(config, read_json(ROOT / "plugins/chatgpt/mcp.json"))   # Codex 것으로 덮이지 않는다
        self.assertEqual(config["mcpServers"]["teachwright"]["extensions"]["com.openai"]["auth"]["type"], "none")


if __name__ == "__main__":
    unittest.main()

"""플러그인을 설치하면 원격 교육과정 MCP가 함께 연결되는지 본다.

Claude Code 플러그인은 플러그인 바탕 폴더의 .mcp.json 을 읽고,
Codex 플러그인은 .codex-plugin/plugin.json 의 mcpServers 가 가리키는 파일을 읽는다.
"""

import json
import tempfile
import unittest
from pathlib import Path

import build

ROOT = Path(__file__).resolve().parent.parent
REMOTE_URL = "https://mcp.teachwright.dev/mcp"
PLUGIN_DIRS = ("plugins/claude", "plugins/codex")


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

if __name__ == "__main__":
    unittest.main()

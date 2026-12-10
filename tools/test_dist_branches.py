"""dist_branches.py 시험: 임시 git 저장소에서 배포 가지 커밋을 실제로 만든다 (push 없음)."""

from __future__ import annotations

import contextlib
import io
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from dist_branches import CLAUDE_BRANCH, CODEX_BRANCH, commit_snapshot, main

REPO = Path(__file__).resolve().parent.parent
GIT_ENV = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid"}


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                          encoding="utf-8", check=True).stdout.strip()


@unittest.skipUnless(shutil.which("git"), "git 이 없다")
class DistBranchesTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        base = Path(self.temp.name)
        self.repo = base / "repo"
        self.repo.mkdir()
        git(self.repo, "init", "-q", "-b", "main")
        for key, value in GIT_ENV.items():
            git(self.repo, "config", "user.name" if key.endswith("NAME") else "user.email", value)
        (self.repo / ".gitignore").write_text("*.json\nLICENSE\n", encoding="utf-8")  # 무시 규칙이 스냅숏을 막지 않아야 한다
        (self.repo / "main.txt").write_text("main", encoding="utf-8")
        git(self.repo, "add", ".")
        git(self.repo, "commit", "-q", "-m", "main")
        self.main_head = git(self.repo, "rev-parse", "HEAD")
        self.root = base / "src"
        manifest = self.root / "plugins/claude/.claude-plugin/plugin.json"
        manifest.parent.mkdir(parents=True)
        manifest.write_text(json.dumps({"name": "teachwright", "version": "0.1.0"}), encoding="utf-8")
        self.dist = base / "dist"
        for kind, marker in (("claude-plugin", ".claude-plugin/plugin.json"), ("codex-plugin", ".codex-plugin/plugin.json")):
            plugin = self.dist / kind / "teachwright"
            (plugin / marker).parent.mkdir(parents=True)
            (plugin / marker).write_text("{}", encoding="utf-8")
            (plugin / "LICENSE").write_text("MIT", encoding="utf-8")
            (plugin / "skills/lesson-plan").mkdir(parents=True)
            (plugin / "skills/lesson-plan/SKILL.md").write_text("한글 스킬", encoding="utf-8")

    def tearDown(self) -> None:
        self.temp.cleanup()

    def run_main(self, version: str) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = main(["--version", version, "--dist", str(self.dist), "--repo", str(self.repo)], root=self.root)
        return code, out.getvalue()

    def files(self, branch: str) -> list[str]:
        return git(self.repo, "ls-tree", "-r", "--name-only", branch).splitlines()

    def test_layout_matches_marketplace_sources(self) -> None:
        code, out = self.run_main("0.1.0")
        self.assertEqual(code, 0, out)
        # Claude: source github ref "plugin" → 플러그인 루트가 가지 루트
        self.assertEqual(self.files(CLAUDE_BRANCH), [".claude-plugin/plugin.json", "LICENSE", "skills/lesson-plan/SKILL.md"])
        # Codex: git-subdir path "./plugins/teachwright"
        self.assertEqual(self.files(CODEX_BRANCH), ["plugins/teachwright/.codex-plugin/plugin.json",
                                                    "plugins/teachwright/LICENSE",
                                                    "plugins/teachwright/skills/lesson-plan/SKILL.md"])
        self.assertEqual(git(self.repo, "show", f"{CLAUDE_BRANCH}:skills/lesson-plan/SKILL.md"), "한글 스킬")

    def test_one_commit_per_release_without_main_history_or_worktree_changes(self) -> None:
        self.run_main("0.1.0")
        first = git(self.repo, "rev-parse", CLAUDE_BRANCH)
        self.assertEqual(git(self.repo, "rev-list", "--count", CLAUDE_BRANCH), "1")  # main 기록을 끌어오지 않는다
        self.assertIn("0.1.0", git(self.repo, "log", "-1", "--format=%s", CLAUDE_BRANCH))

        code, out = self.run_main("0.1.1")  # 내용이 같으면 새 커밋 없음
        self.assertIn("바뀐 것 없음", out)
        self.assertEqual(git(self.repo, "rev-parse", CLAUDE_BRANCH), first)

        (self.dist / "claude-plugin/teachwright/skills/lesson-plan/SKILL.md").write_text("고친 스킬", encoding="utf-8")
        self.run_main("0.2.0")
        self.assertEqual(git(self.repo, "rev-list", "--count", CLAUDE_BRANCH), "2")
        self.assertEqual(git(self.repo, "rev-parse", f"{CLAUDE_BRANCH}~1"), first)  # fast-forward: 강제 push 불필요
        self.assertEqual(git(self.repo, "rev-list", "--count", CODEX_BRANCH), "1")
        # main 과 작업 폴더·index 는 그대로
        self.assertEqual(git(self.repo, "rev-parse", "HEAD"), self.main_head)
        self.assertEqual(git(self.repo, "status", "--porcelain"), "")

    def test_parent_prefers_fetched_remote_branch(self) -> None:
        self.run_main("0.1.0")
        remote_tip = git(self.repo, "rev-parse", CLAUDE_BRANCH)
        git(self.repo, "update-ref", f"refs/remotes/origin/{CLAUDE_BRANCH}", remote_tip)
        git(self.repo, "update-ref", f"refs/heads/{CLAUDE_BRANCH}", self.main_head)  # 로컬 가지가 엉뚱한 곳을 가리켜도
        sha, created = commit_snapshot(self.repo, CLAUDE_BRANCH, self.dist / "claude-plugin/teachwright", "", "m")
        self.assertEqual((sha, created), (remote_tip, False))

    def test_missing_dist_fails_cleanly(self) -> None:
        shutil.rmtree(self.dist / "codex-plugin")
        code, out = self.run_main("0.1.0")
        self.assertEqual(code, 1)
        self.assertIn("빌드 결과 폴더가 없음", out)


if __name__ == "__main__":
    unittest.main()

"""빌드한 플러그인을 배포 가지(plugin, codex-plugin)의 새 커밋으로 만든다 (release.yml 이 부른다).

    python tools/dist_branches.py --version 0.1.0 [--dist dist] [--repo .]

    plugin        ← dist/claude-plugin/<이름>/ 를 가지 맨 위에
                    (.claude-plugin/marketplace.json 의 source: github, ref "plugin" → 플러그인 루트 = 가지 루트)
    codex-plugin  ← dist/codex-plugin/<이름>/ 를 plugins/<이름>/ 에
                    (.agents/plugins/marketplace.json 의 source: git-subdir, path "./plugins/teachwright")

방식: 가지마다 "이전 배포 커밋 하나를 부모로 둔, 빌드 결과 스냅숏 커밋"을 git commit-tree 로 만든다.
- main 기록을 끌어오지 않는다. 가지에는 릴리스마다 커밋 하나만 쌓이고, 내용이 같으면 커밋을 만들지 않는다.
- 강제 push 를 하지 않는다. 이미 설치한 사용자의 플러그인 업데이트(fast-forward)가 깨지지 않고,
  예전 판도 커밋으로 남아 되돌릴 수 있다. 바뀌지 않은 파일은 git 이 같은 blob 을 다시 쓰므로 저장소는 바뀐 만큼만 자란다.
- 작업 폴더와 index 를 건드리지 않는다 (임시 index 파일 사용). 로컬 refs/heads/<가지> 만 옮긴다. push 는 하지 않는다.

부모는 refs/remotes/origin/<가지>(워크플로가 git fetch 로 받아 둔 것), 없으면 refs/heads/<가지>, 둘 다 없으면 첫 커밋이다.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from build import OUT_CLAUDE_PLUGIN, OUT_CODEX_PLUGIN, PLUGIN_MANIFESTS

CLAUDE_BRANCH = "plugin"
CODEX_BRANCH = "codex-plugin"
CODEX_PREFIX = "plugins"  # 가지 안 경로: plugins/<플러그인 이름>/


def _git(repo: Path, *args: str, env: dict[str, str] | None = None, check: bool = True) -> str:
    result = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                            encoding="utf-8", env={**os.environ, **(env or {})})
    if check and result.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} 실패: {result.stderr.strip()}")
    return result.stdout.strip() if result.returncode == 0 else ""


def _ref_commit(repo: Path, branch: str) -> str:
    """이전 배포 커밋: origin 쪽을 먼저, 없으면 로컬 가지. 없으면 ''."""
    for ref in (f"refs/remotes/origin/{branch}", f"refs/heads/{branch}"):
        sha = _git(repo, "rev-parse", "-q", "--verify", f"{ref}^{{commit}}", check=False)
        if sha:
            return sha
    return ""


def snapshot_tree(repo: Path, source: Path, prefix: str = "") -> str:
    """source 폴더 내용을 (prefix 아래에 놓은) git tree 로 만들고 그 id 를 돌려준다."""
    if not source.is_dir():
        raise FileNotFoundError(f"빌드 결과 폴더가 없음: {source}")
    with tempfile.TemporaryDirectory() as temp:
        staging = Path(temp) / "tree"
        shutil.copytree(source, staging / prefix if prefix else staging)
        env = {"GIT_INDEX_FILE": str(Path(temp) / "index")}
        # --work-tree 를 임시 폴더로 바꿔 저장소의 작업 폴더·index 와 섞이지 않게 한다. .gitignore 는 임시 폴더 기준이다
        _git(repo, f"--work-tree={staging}", "add", "--all", "--force", ".", env=env)
        return _git(repo, "write-tree", env=env)


def commit_snapshot(repo: Path, branch: str, source: Path, prefix: str, message: str) -> tuple[str, bool]:
    """(가지 끝 커밋, 새로 만들었는지). 내용이 이전 배포와 같으면 커밋을 만들지 않는다."""
    tree = snapshot_tree(repo, source, prefix)
    parent = _ref_commit(repo, branch)
    if parent and _git(repo, "rev-parse", f"{parent}^{{tree}}") == tree:
        _git(repo, "update-ref", f"refs/heads/{branch}", parent)
        return parent, False
    sha = _git(repo, "commit-tree", tree, *(["-p", parent] if parent else []), "-m", message)
    _git(repo, "update-ref", f"refs/heads/{branch}", sha)
    return sha, True


def update_branches(repo: Path, dist: Path, plugin_name: str, version: str) -> dict[str, tuple[str, bool]]:
    """두 배포 가지를 갱신하고 {가지: (커밋, 새로 만들었는지)}를 돌려준다."""
    message = f"release: Teachwright {version} 빌드 결과"
    return {
        CLAUDE_BRANCH: commit_snapshot(repo, CLAUDE_BRANCH, dist / OUT_CLAUDE_PLUGIN / plugin_name, "",
                                       f"{message} (Claude Code 플러그인)"),
        CODEX_BRANCH: commit_snapshot(repo, CODEX_BRANCH, dist / OUT_CODEX_PLUGIN / plugin_name,
                                      f"{CODEX_PREFIX}/{plugin_name}", f"{message} (Codex 플러그인)"),
    }


def main(argv: list[str] | None = None, root: Path | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="배포 가지(plugin, codex-plugin) 커밋 만들기 (push 는 하지 않음)")
    parser.add_argument("--version", required=True, help="커밋 메시지에 적을 버전 (예: 0.1.0)")
    parser.add_argument("--dist", help="빌드 결과 폴더 (기본: 저장소/dist)")
    parser.add_argument("--repo", help="git 저장소 (기본: 이 파일의 저장소)")
    args = parser.parse_args(argv)
    root = root or Path(__file__).resolve().parent.parent
    repo = Path(args.repo) if args.repo else root
    dist = Path(args.dist) if args.dist else root / "dist"
    try:
        plugin_name = json.loads((root / PLUGIN_MANIFESTS[0]).read_text(encoding="utf-8-sig"))["name"]
        results = update_branches(repo, dist, plugin_name, args.version)
    except (OSError, ValueError, KeyError, RuntimeError) as error:
        sys.stdout.write(f"가지 갱신 실패: {type(error).__name__}: {error}\n")
        return 1
    for branch, (sha, created) in results.items():
        sys.stdout.write(f"{branch}: {sha[:12]} ({'새 커밋' if created else '바뀐 것 없음'})\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

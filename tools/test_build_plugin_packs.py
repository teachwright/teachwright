"""빌드 두 갈래: 플러그인·agent-skills 출력에만 넣는 큰 그림 묶음(PLUGIN_ONLY_FILES) 시험."""
from __future__ import annotations

import contextlib
import io
import tempfile
import zipfile
from pathlib import Path
from unittest import mock

import build as builder
from test_build import HardeningBuildTest, write

EXTRA = {"sample-skill": (("assets/packs/big.pack", "extras/sample-packs/big.pack"),)}
REPO = Path(__file__).resolve().parent.parent


def _root(tmp: str) -> Path:
    root = HardeningBuildTest().make_root(Path(tmp))
    write(root / "extras/sample-packs/big.pack", "big pack")
    return root


def _main(root: Path) -> tuple[int, str]:
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
        code = builder.main([], root)
    return code, out.getvalue()


def test_plugin_only_file_goes_to_plugins_and_agent_skills_but_not_the_claude_ai_zip():
    with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(builder.PLUGIN_ONLY_FILES, EXTRA, clear=True):
        root = _root(tmp)
        code, out = _main(root)
        assert code == 0 and "플러그인·agent-skills 출력에는 파일 1개 더" in out
        with zipfile.ZipFile(root / "dist/claude-ai/sample-skill.zip") as archive:
            assert not any(name.endswith("big.pack") for name in archive.namelist())
        assert (root / "dist/agent-skills/sample-skill/assets/packs/big.pack").read_text(encoding="utf-8") == "big pack"
        for kind in ("claude-plugin", "codex-plugin"):
            assert (root / f"dist/{kind}/kit/skills/sample-skill/assets/packs/big.pack").is_file()


def test_missing_plugin_only_file_and_one_that_collides_with_a_skill_file_are_errors():
    with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(builder.PLUGIN_ONLY_FILES, EXTRA, clear=True):
        root = _root(tmp)
        (root / "extras/sample-packs/big.pack").unlink()
        assert any("플러그인용 파일" in error and "없거나" in error for error in builder.check(root)[1])
        write(root / "extras/sample-packs/big.pack", "big pack")
        write(root / "skills/sample-skill/assets/packs/big.pack", "small")
        assert any("겹침" in error for error in builder.check(root)[1])


def test_output_check_notices_a_plugin_only_file_that_was_not_copied():
    with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(builder.PLUGIN_ONLY_FILES, EXTRA, clear=True):
        root = _root(tmp)
        assert _main(root)[0] == 0
        manifests, _ = builder.check(root)
        (root / "dist/agent-skills/sample-skill/assets/packs/big.pack").unlink()
        assert any("빠짐" in error for error in builder.output_errors(root / "dist", manifests, "kit", root))
        assert builder.output_errors(root / "dist", manifests, "kit") == []


def test_worksheet_keeps_core_packs_in_the_skill_and_big_packs_for_plugins_only():
    manifests, errors = builder.check(REPO)
    assert errors == []
    files = manifests["worksheet"]
    assert {"assets/packs/d4.pack", "assets/packs/scenes.pack", "assets/packs/mascot.pack"} <= set(files)
    extra, extra_errors = builder.plugin_only_files(REPO, "worksheet")
    assert extra_errors == [] and set(extra) == {"assets/packs/art.pack", "assets/packs/d4-thumbs.pack"}
    assert not set(extra) & set(files)
    assert len(files) <= builder.MAX_SKILL_FILES and builder.skill_bytes(files) < builder.MAX_SKILL_BYTES


def test_zip_file_inside_a_skill_is_an_error_because_claude_ai_rejects_it():
    for name in ("inner.zip", "INNER.ZIP"):
        with tempfile.TemporaryDirectory() as tmp:
            root = _root(tmp)
            assert not any("zip 안에" in error for error in builder.check(root)[1])
            write(root / "skills/sample-skill/assets" / name, "zip")
            assert any(f"assets/{name}" in error and "zip 안에" in error for error in builder.check(root)[1])


def test_zip_file_among_plugin_only_files_is_an_error_too():
    extra = {"sample-skill": (("assets/packs/big.zip", "extras/sample-packs/big.pack"),)}
    with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(builder.PLUGIN_ONLY_FILES, extra, clear=True):
        assert any("assets/packs/big.zip" in error and "zip 안에" in error for error in builder.check(_root(tmp))[1])

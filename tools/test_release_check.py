"""release_check.py 시험: 태그·매니페스트·패키지 버전 맞춤, npm 배포 준비, 성취수준 데이터 멈춤."""

from __future__ import annotations

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from build import PLUGIN_MANIFESTS
from release_check import (
    REPO_URL,
    main,
    npm_metadata_errors,
    pack_entries,
    restricted_files,
    tag_version,
    version_errors,
)

REPO = Path(__file__).resolve().parent.parent


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def make_repo(root: Path, version: str = "1.2.3", **overrides: str) -> None:
    """플러그인 매니페스트 3개와 패키지 2개(b 가 a 에 의존)를 가진 가짜 저장소."""
    for relative in PLUGIN_MANIFESTS:
        write_json(root / relative, {"name": "teachwright", "version": overrides.get(relative, version)})
    write_json(root / "packages/a/package.json", {"name": "@x/a", "version": overrides.get("a", version)})
    write_json(root / "packages/b/package.json", {
        "name": "b", "version": overrides.get("b", version),
        "dependencies": {"@x/a": overrides.get("b-dep", f"^{version}"), "left-pad": "^1.0.0"},
    })


def run(argv: list[str], root: Path) -> tuple[int, str]:
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = main(argv, root=root)
    return code, out.getvalue()


class TagVersionTest(unittest.TestCase):
    def test_accepts_v_tags_and_full_refs(self) -> None:
        self.assertEqual(tag_version("v0.1.0"), "0.1.0")
        self.assertEqual(tag_version("refs/tags/v1.2.3-rc.1"), "1.2.3-rc.1")

    def test_rejects_other_shapes(self) -> None:
        for tag in ("0.1.0", "v0.1", "release-1", "v1.2.3/../x", ""):
            with self.subTest(tag=tag), self.assertRaises(ValueError):
                tag_version(tag)


class VersionErrorsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_all_matching_passes_with_and_without_tag(self) -> None:
        make_repo(self.root)
        self.assertEqual(version_errors(self.root, "1.2.3"), ("1.2.3", []))
        self.assertEqual(version_errors(self.root), ("1.2.3", []))

    def test_tag_mismatch_names_every_file(self) -> None:
        make_repo(self.root)
        _, errors = version_errors(self.root, "1.2.4")
        self.assertEqual(len(errors), len(PLUGIN_MANIFESTS) + 2 + 1)  # 파일 5개 + 의존 범위 1개
        self.assertTrue(any("packages/b/package.json" in e for e in errors))

    def test_single_manifest_or_package_out_of_step(self) -> None:
        for key in (PLUGIN_MANIFESTS[2], "a"):
            with self.subTest(key=key), tempfile.TemporaryDirectory() as temp:
                make_repo(Path(temp), **{key: "1.2.2"})
                _, errors = version_errors(Path(temp), "1.2.3")
                self.assertEqual(len(errors), 1, errors)

    def test_internal_dependency_range_must_follow_version(self) -> None:
        make_repo(self.root, **{"b-dep": "^1.2.2"})
        _, errors = version_errors(self.root, "1.2.3")
        self.assertEqual(len(errors), 1)
        self.assertIn("dependencies.@x/a", errors[0])

    def test_baseline_must_be_semver(self) -> None:
        make_repo(self.root, version="next")
        _, errors = version_errors(self.root)
        self.assertIn("형식", errors[0])

    def test_cli_prints_version_or_errors(self) -> None:
        make_repo(self.root)
        self.assertEqual(run(["versions", "--tag", "v1.2.3"], self.root), (0, "1.2.3\n"))
        code, out = run(["versions", "--tag", "v2.0.0"], self.root)
        self.assertEqual(code, 1)
        self.assertIn("버전이 맞지 않음", out)
        code, out = run(["versions", "--tag", "2.0.0"], self.root)
        self.assertEqual(code, 1)
        self.assertIn("v1.2.3 형식", out)

    def test_real_repository_versions_agree(self) -> None:
        version, errors = version_errors(REPO)
        self.assertEqual(errors, [])
        self.assertRegex(version, r"^\d+\.\d+\.\d+")


class NpmMetadataTest(unittest.TestCase):
    def check(self, meta: dict) -> list[str]:
        with tempfile.TemporaryDirectory() as temp:
            write_json(Path(temp) / "package.json", meta)
            return npm_metadata_errors(Path(temp))

    def test_public_package_with_this_repository_passes(self) -> None:
        for url in (f"git+{REPO_URL}.git", REPO_URL, f"{REPO_URL}/", "git://github.com/teachwright/teachwright.git"):
            with self.subTest(url=url):
                self.assertEqual(self.check({"name": "p", "repository": {"type": "git", "url": url}}), [])
        self.assertEqual(self.check({"name": "p", "repository": REPO_URL}), [])

    def test_private_or_missing_repository_fails(self) -> None:
        self.assertEqual(len(self.check({"name": "p", "private": True, "repository": REPO_URL})), 1)
        errors = self.check({"name": "p"})
        self.assertIn("provenance", errors[0])
        self.assertNotIn(":/", errors[0].split("directory")[1])  # 안내 예시에 절대 경로를 넣지 않는다
        self.assertEqual(len(self.check({"name": "p", "repository": "https://github.com/other/repo"})), 1)

    def test_cli_reports_all_packages(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            write_json(root / "ok/package.json", {"name": "ok", "repository": REPO_URL})
            write_json(root / "bad/package.json", {"name": "bad"})
            self.assertEqual(run(["npm-metadata", "ok"], root)[0], 0)
            code, out = run(["npm-metadata", "ok", "bad", "missing"], root)
            self.assertEqual(code, 1)
            self.assertIn("bad:", out)
            self.assertIn("missing:", out)

    def test_slides_package_is_ready_for_provenance(self) -> None:
        self.assertEqual(npm_metadata_errors(REPO / "packages" / "slides"), [])


PACK = [{"name": "@teachwright/curriculum", "files": [
    {"path": "dist/index.js"},
    {"path": "data/kr/2022/standards.json"},
    {"path": "data/kr/2022/achievement-levels/levels.json"},
    {"path": "data/kr/2022/achievement-levels/README.md"},
]}]


class LicensedDataTest(unittest.TestCase):
    def test_finds_only_files_inside_achievement_levels_folder(self) -> None:
        _, paths = pack_entries(json.dumps(PACK))[0]
        self.assertEqual(restricted_files(paths), paths[2:])
        self.assertEqual(restricted_files(["docs/achievement-levels-note.md", "a\\achievement-levels\\x.json"]),
                         ["a\\achievement-levels\\x.json"])

    def test_pack_entries_accepts_every_npm_shape(self) -> None:
        self.assertEqual(pack_entries(json.dumps({"name": "x", "files": []})), [("x", [])])
        # npm 12 + --workspace: {"패키지 이름": {...}}. 예전에는 이 모양에서 파일을 못 보고 통과했다
        keyed = {PACK[0]["name"]: PACK[0]}
        self.assertEqual(pack_entries(json.dumps(keyed)), pack_entries(json.dumps(PACK)))
        self.assertEqual(self.run_gate(keyed)[0], 1)

    def test_pack_entries_rejects_shapes_without_file_list(self) -> None:
        for data in ([], {}, {"x": {"name": "x"}}, [{"name": "x"}], "text", 3):
            with self.subTest(data=data), self.assertRaises(ValueError):
                pack_entries(json.dumps(data))

    def run_gate(self, data: object, *extra: str) -> tuple[int, str]:
        with tempfile.TemporaryDirectory() as temp:
            pack = Path(temp) / "pack.json"
            pack.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
            return run(["licensed-data", str(pack), *extra], Path(temp))

    def test_blocks_by_default_and_passes_when_allowed(self) -> None:
        code, out = self.run_gate(PACK)
        self.assertEqual(code, 1)
        self.assertIn("ALLOW_ACHIEVEMENT_LEVELS", out)
        code, out = self.run_gate(PACK, "--allow")
        self.assertEqual(code, 0)
        self.assertIn("경고", out)

    def test_clean_package_passes_and_bad_json_fails(self) -> None:
        self.assertEqual(self.run_gate([{"name": "x", "files": [{"path": "dist/a.js"}]}])[0], 0)
        self.assertEqual(self.run_gate("npm 이 찍은 다른 글 [")[0], 1)
        self.assertEqual(self.run_gate({"@x/a": {"name": "@x/a"}})[0], 1)  # 파일 목록이 없으면 통과시키지 않는다


if __name__ == "__main__":
    unittest.main()

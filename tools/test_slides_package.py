"""슬라이드 엔진(packages/slides)을 class-slides 스킬에 넣는 빌드 시험.

- 빌드 단위: SKILL_PACKAGES 로 패키지 파일이 스킬 안 폴더에 들어가고, 문서가 그 경로를 언급해도 오류가 아니다
- 실제 저장소: class-slides 에 실행 파일만 들어가고(examples·test 제외) 파일 수·용량 상한 안이다
- 빌드된 스킬 폴더와 claude.ai zip 을 푼 폴더 안에서 엔진이 validate·render 로 실제로 돈다 (Node 18 이상이 있을 때)
- SKILL.md 가 HTML 경로의 순서(Node 확인 → schema → validate → render)와 PPTX 대안을 적었다
"""

from __future__ import annotations

import contextlib
import functools
import io
import json
import re
import shutil
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

import build
from build import (
    MAX_SKILL_BYTES,
    MAX_SKILL_FILES,
    SKILL_PACKAGES,
    SLIDES_RUNTIME,
    check,
    collect_dependencies,
    main,
    package_files,
)

REPO = Path(__file__).resolve().parent.parent
SLIDES = REPO / "packages" / "slides"
SKILL = REPO / "skills" / "class-slides" / "SKILL.md"
CLI = "scripts/slides/bin/teachwright-slides.js"
MIN_NODE_MAJOR = 18
NODE_TIMEOUT = 180  # 글꼴을 넣는 render 가 느린 PC를 생각한 초

SKILL_TEXT = """---
name: sample-skill
description: 예시 스킬. "예시"라고 할 때 사용.
---

# 예시

- `scripts/pkg/bin/run.js`를 실행한다. 형식은 `scripts/pkg/docs/`를 본다.
"""


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def node_major() -> int | None:
    """PATH 의 node 주 버전. 없거나 읽지 못하면 None."""
    node = shutil.which("node")
    if not node:
        return None
    try:
        out = subprocess.run([node, "--version"], capture_output=True, text=True, timeout=30).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    found = re.match(r"v(\d+)\.", out.strip())
    return int(found.group(1)) if found else None


@functools.lru_cache(maxsize=1)
def class_slides_manifest() -> dict[str, Path]:
    manifests, _ = check(REPO)  # 다른 스킬의 오류와 상관없이 class-slides 목록만 본다
    return manifests["class-slides"]


class PackageBuildTest(unittest.TestCase):
    """임시 저장소에서 SKILL_PACKAGES 동작을 본다."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        for relative in build.PLUGIN_MANIFESTS:
            write(self.root / relative, '{"name": "kit", "version": "1.0.0"}')
        write(self.root / build.CLAUDE_AI_DESCRIPTIONS, '{"sample-skill": "짧은 예시 설명."}')
        for relative in ("plugins/gemini-web/README.md", "plugins/antigravity/mcp_config.json", "plugins/chatgpt/mcp.json"):
            write(self.root / relative, "{}")
        write(self.root / "skills/sample-skill/SKILL.md", SKILL_TEXT)
        write(self.root / "packages/pkg/package.json", '{"type": "module"}')
        write(self.root / "packages/pkg/bin/run.js", "console.log(1)")
        write(self.root / "packages/pkg/docs/schema.md", "형식")
        write(self.root / "packages/pkg/examples/deck.json", "{}")
        write(self.root / "packages/pkg/test/a.test.js", "")
        self.rules = mock.patch.dict(SKILL_PACKAGES, {
            "sample-skill": (("scripts/pkg", "packages/pkg", ("package.json", "bin", "docs")),)})
        self.rules.start()

    def tearDown(self):
        self.rules.stop()
        self.tmp.cleanup()

    def test_package_items_go_under_the_skill_folder_without_examples_or_tests(self):
        files, errors = package_files(self.root, "sample-skill")
        self.assertEqual(errors, [])
        self.assertEqual(set(files), {"scripts/pkg/package.json", "scripts/pkg/bin/run.js", "scripts/pkg/docs/schema.md"})

    def test_document_mentions_of_packaged_paths_are_not_missing_files(self):
        manifests, errors = check(self.root)
        self.assertEqual(errors, [])
        self.assertIn("scripts/pkg/bin/run.js", manifests["sample-skill"])
        self.assertNotIn("scripts/pkg/examples/deck.json", manifests["sample-skill"])

    def test_typo_inside_packaged_folder_is_still_an_error(self):
        write(self.root / "skills/sample-skill/SKILL.md", SKILL_TEXT + "\n`scripts/pkg/bin/rnu.js`\n")
        _, errors = check(self.root)
        self.assertTrue(any("rnu.js" in e for e in errors), errors)

    def test_without_provided_paths_the_mention_is_missing(self):
        _, errors = collect_dependencies(self.root, self.root / "skills/sample-skill")
        self.assertTrue(any("scripts/pkg/bin/run.js" in e for e in errors), errors)

    def test_missing_package_item_is_reported(self):
        shutil.rmtree(self.root / "packages/pkg/docs")
        _, errors = check(self.root)
        self.assertTrue(any("packages/pkg/docs" in e for e in errors), errors)

    def test_built_outputs_hold_package_files(self):
        self.assertEqual(build.build(self.root), [])
        self.assertTrue((self.root / "dist/agent-skills/sample-skill/scripts/pkg/bin/run.js").is_file())
        self.assertTrue((self.root / "dist/codex-plugin/kit/skills/sample-skill/scripts/pkg/package.json").is_file())
        with zipfile.ZipFile(self.root / "dist/claude-ai/sample-skill.zip") as archive:
            self.assertIn("sample-skill/scripts/pkg/docs/schema.md", archive.namelist())

    def test_too_large_skill_stops_build(self):
        with mock.patch.object(build, "MAX_SKILL_BYTES", 10):
            errors = build.build(self.root)
        self.assertTrue(any("MB" in e and "sample-skill" in e for e in errors), errors)
        self.assertFalse((self.root / "dist").exists())

    def test_main_prints_size_per_skill(self):
        out = io.StringIO()
        out.reconfigure = lambda **kwargs: None
        with contextlib.redirect_stdout(out):
            self.assertEqual(main(["--check"], root=self.root), 0)
        self.assertRegex(out.getvalue(), r"sample-skill: 파일 \d+개, 압축 전 \d+\.\dMB")


class ClassSlidesManifestTest(unittest.TestCase):
    """실제 저장소의 class-slides 에 들어가는 엔진 파일."""

    @classmethod
    def setUpClass(cls):
        cls.files = class_slides_manifest()

    def test_runtime_items_are_the_engine_minimum(self):
        self.assertEqual(SKILL_PACKAGES["class-slides"], (("scripts/slides", "packages/slides", SLIDES_RUNTIME),))
        for item in ("bin", "src", "engine", "fonts", "docs", "LICENSE", "THIRD-PARTY-NOTICES.md", "package.json"):
            self.assertIn(item, SLIDES_RUNTIME)

    def test_every_engine_runtime_file_is_shipped_and_nothing_else(self):
        shipped = {k for k in self.files if k.startswith("scripts/slides/")}
        self.assertIn(f"{CLI}", shipped)
        self.assertIn("scripts/slides/package.json", shipped)
        self.assertIn("scripts/slides/fonts/fonts.json", shipped)
        for folder in ("examples/", "test/", "scripts/", "README.md"):
            self.assertFalse(any(k.startswith(f"scripts/slides/{folder}") for k in shipped), folder)
        expected = {f"scripts/slides/{p.relative_to(SLIDES).as_posix()}" for item in SLIDES_RUNTIME
                    for p in ([SLIDES / item] if (SLIDES / item).is_file() else (SLIDES / item).rglob("*"))
                    if p.is_file() and p.name not in ("LICENSE.txt", "LICENSE")}
        self.assertEqual(shipped, expected)

    def test_same_license_is_shipped_once(self):
        """PPT 엔진의 LICENSE는 저장소 LICENSE와 같은 글이라 스킬의 LICENSE 하나만 넣는다. 글이 달라지면 둘 다 넣는다."""
        self.assertEqual((SLIDES / "LICENSE").read_bytes(), (REPO / "LICENSE").read_bytes())
        self.assertNotIn("scripts/slides/LICENSE", self.files)
        self.assertIn((SLIDES / "LICENSE").read_text(encoding="utf-8").strip(), self.files["LICENSE"].read_text(encoding="utf-8"))

    def test_merged_font_licenses_hold_every_text(self):
        merged = self.files["scripts/slides/fonts/LICENSES.txt"].read_text(encoding="utf-8")
        texts = sorted((SLIDES / "fonts").glob("*/LICENSE.txt"))
        self.assertGreater(len(texts), 10)
        for path in texts:
            with self.subTest(font=path.parent.name):
                self.assertIn(f"===== fonts/{path.parent.name} =====\n\n{path.read_text(encoding='utf-8').rstrip()}\n", merged)

    def test_package_json_declares_es_modules_for_node_18(self):
        meta = json.loads(self.files["scripts/slides/package.json"].read_text(encoding="utf-8"))
        self.assertEqual(meta["type"], "module")
        self.assertEqual(meta["engines"]["node"], ">=18")

    def test_class_slides_fits_the_upload_limits(self):
        self.assertLessEqual(len(self.files), MAX_SKILL_FILES)
        self.assertLess(build.skill_bytes(self.files), MAX_SKILL_BYTES)


class SkillDocumentTest(unittest.TestCase):
    """SKILL.md 가 HTML 경로를 앱에 묶이지 않게, 순서대로 적었는가."""

    @classmethod
    def setUpClass(cls):
        # SKILL.md 본문 상한(test_skill_body_limit.py) 때문에 엔진 절차는 references/app-slides.md 8절로 옮겼다.
        engine_doc = SKILL.parent / "references" / "app-slides.md"
        cls.text = SKILL.read_text(encoding="utf-8") + "\n\n" + engine_doc.read_text(encoding="utf-8")
        doc = engine_doc.read_text(encoding="utf-8")
        start = doc.index("### HTML 발표 자료 (teachwright-slides)")
        cls.section = doc[start:]

    def test_steps_are_in_order(self):
        order = ["node --version", "schema --all", "validate deck.json", "render deck.json"]
        positions = [self.section.index(step) for step in order]
        self.assertEqual(positions, sorted(positions))

    def test_node_missing_falls_back_to_pptx(self):
        self.assertIn("Node.js 18 이상이 없으면", self.text)
        self.assertRegex(self.section, r"18보다 낮으면 HTML 경로를 쓰지 않는다")
        self.assertIn("PPTX 경로로 만든다", self.section)

    def test_standards_are_copied_not_invented(self):
        self.assertIn("한 글자도 바꾸지 않고", self.section)
        self.assertIn("`standard`", self.section)
        self.assertIn("지어내거나", self.section)

    def test_student_copy_and_validate_until_zero(self):
        self.assertIn("--student", self.section)
        self.assertIn("0이 될 때까지", self.section)
        self.assertIn("`--force`로 검사를 건너뛰지 않는다", self.section)

    def test_every_mentioned_engine_path_ships(self):
        files = class_slides_manifest()
        for target in set(re.findall(r"scripts/slides/[A-Za-z0-9_\-./]*[A-Za-z0-9_]", self.text)):
            self.assertTrue(target in files or any(k.startswith(target + "/") for k in files), target)

    def test_html_section_names_no_app_specific_tool(self):
        for word in ("Bash", "PowerShell", "Claude Code", "Codex", "claude.ai"):
            self.assertNotIn(word, self.section)


@unittest.skipUnless((node_major() or 0) >= MIN_NODE_MAJOR, "Node.js 18 이상이 없어 엔진 실행 시험을 건너뜀")
class BuiltSkillRunsEngineTest(unittest.TestCase):
    """빌드한 class-slides 폴더(agent-skills 와 claude.ai zip) 안에서 엔진을 실제로 돌린다."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        base = Path(cls.tmp.name)
        files = class_slides_manifest()
        cls.agent_skill = base / build.OUT_AGENT_SKILLS / "class-slides"
        build._copy_files(cls.agent_skill, files)  # build 가 dist/agent-skills/<name>/ 에 쓰는 것과 같은 함수
        zip_path = base / "class-slides.zip"
        build._write_zip(zip_path, "class-slides", files)
        with zipfile.ZipFile(zip_path) as archive:
            archive.extractall(base / "unzipped")
        cls.unzipped_skill = base / "unzipped" / "class-slides"
        cls.work = base / "work"  # 스킬 밖 작업 폴더 (덱과 결과물)
        shutil.copytree(SLIDES / "examples", cls.work)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def run_cli(self, skill_dir: Path, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(["node", str(skill_dir / CLI), *args], cwd=self.work, capture_output=True,
                              text=True, encoding="utf-8", timeout=NODE_TIMEOUT)

    def test_schema_validate_render_in_agent_skills_folder(self):
        schema = self.run_cli(self.agent_skill, "schema", "--all")
        self.assertEqual(schema.returncode, 0, schema.stderr)
        self.assertIn("goals", schema.stdout)
        check_run = self.run_cli(self.agent_skill, "validate", "lesson-basic.json")
        self.assertEqual(check_run.returncode, 0, check_run.stdout + check_run.stderr)
        render = self.run_cli(self.agent_skill, "render", "lesson-basic.json", "-o", "lesson.html", "--design", "classroom")
        self.assertEqual(render.returncode, 0, render.stdout + render.stderr)
        html = (self.work / "lesson.html").read_text(encoding="utf-8")
        self.assertIn("@font-face", html)  # 스킬 안 fonts/ 에서 글꼴을 찾아 넣었다
        self.assertIn('id="deck-data"', html)

    def test_student_copy_and_designs_in_unzipped_claude_ai_skill(self):
        render = self.run_cli(self.unzipped_skill, "render", "lesson-scenes.json", "-o", "student.html",
                              "--student", "--fonts", "none")
        self.assertEqual(render.returncode, 0, render.stdout + render.stderr)
        self.assertTrue((self.work / "student.html").stat().st_size > 0)
        designs = self.run_cli(self.unzipped_skill, "designs")
        self.assertEqual(designs.returncode, 0, designs.stderr)
        self.assertIn("classroom", designs.stdout)

    def test_invalid_deck_exits_1_with_korean_message(self):
        write(self.work / "bad.json", '{"title": "x", "slides": [{"type": "quiz"}]}')
        result = self.run_cli(self.agent_skill, "validate", "bad.json")
        self.assertEqual(result.returncode, 1)
        self.assertRegex(result.stdout + result.stderr, r"[가-힣]")

    def test_repository_dist_skill_runs_when_built(self):
        built = REPO / "dist" / build.OUT_AGENT_SKILLS / "class-slides"
        if not (built / CLI).is_file():
            self.skipTest("dist/agent-skills/class-slides 가 아직 엔진을 넣어 빌드되지 않음 (python tools/build.py)")
        result = self.run_cli(built, "validate", "talk-briefing.json")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()

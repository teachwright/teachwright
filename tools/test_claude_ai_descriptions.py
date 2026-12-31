"""claude.ai용 짧은 설명 시험.

claude.ai 스킬 업로드는 description을 200자까지만 받는다(support.claude.com/en/articles/12512198).
build.py는 claude.ai zip의 SKILL.md만 plugins/claude-ai/descriptions.json의 짧은 설명으로 바꾸고,
frontmatter는 허용 키(name, description, dependencies)만 남긴다. 다른 출력물은 긴 설명 그대로다.
"""

from __future__ import annotations

import json
import tempfile
import unittest
import zipfile
from pathlib import Path

import build as _build
from build import CLAUDE_AI_DESCRIPTIONS, build, check, parse_frontmatter, plain_value_errors
from skill_rules import ALL_SKILLS, APP_NAMES, RECORD_SKILLS
from skill_rules import ROOT as REPO_ROOT
from test_build import SAMPLE_SHORT, VALID_SKILL, write, write_plugin_meta


def make_root(base: Path) -> Path:
    root = base / "proj"
    write_plugin_meta(root)
    write(root / "shared/a.md", "A")
    write(root / "skills/sample-skill/SKILL.md", VALID_SKILL.replace("scripts/tool.py", "references/a.md"))
    return root
def yaml_frontmatter(text: str) -> dict[str, str]:
    """평범한 값과 작은따옴표 값만 받는 엄격한 YAML frontmatter 해석기. 어긋나면 AssertionError."""
    lines = text.splitlines()
    assert lines[0] == "---", "frontmatter가 ---로 시작하지 않음"
    end = lines.index("---", 1)
    meta = {}
    for line in lines[1:end]:
        key, sep, value = line.partition(": ")
        assert sep and key and key == key.strip(), f"key: value 줄이 아님: {line!r}"
        if value.startswith("'"):
            assert len(value) >= 2 and value.endswith("'"), f"작은따옴표가 닫히지 않음: {line!r}"
            inner = value[1:-1]
            assert "'" not in inner.replace("''", ""), f"따옴표 값 뒤에 글이 더 있음: {line!r}"
            value = inner.replace("''", "'")
        else:
            assert ": " not in value and " #" not in value and not value.startswith(('"', "|", ">")), line
        meta[key] = value
    return meta


def body_of(text: str) -> str:
    lines = text.lstrip("﻿").splitlines(keepends=True)
    end = next(i for i, line in enumerate(lines[1:], 1) if line.strip() == "---")
    return "".join(lines[end:])


class ClaudeAiDescriptionTest(unittest.TestCase):
    def setUp(self):
        self.real, self.errors = _build.load_claude_ai_descriptions(REPO_ROOT, sorted(ALL_SKILLS))

    def test_every_skill_has_short_description_within_200_chars(self):
        self.assertEqual(self.errors, [])
        self.assertEqual(set(self.real), set(ALL_SKILLS))
        for name, text in self.real.items():
            with self.subTest(skill=name):
                self.assertLessEqual(len(text), 200)
                self.assertTrue(all(ord(c) <= 0xFFFF for c in text))  # UTF-16 글자 수와 같게

    def test_short_descriptions_stay_app_neutral(self):
        for name, text in self.real.items():
            with self.subTest(skill=name):
                self.assertEqual([app for app in APP_NAMES if app in text], [])

    def test_record_skills_name_their_own_item(self):
        own = {"subject-record": "교과 세부능력 및 특기사항", "activity-record": "창의적 체험활동",
               "behavior-record": "행동특성 및 종합의견"}
        for name in RECORD_SKILLS:
            with self.subTest(skill=name):
                self.assertIn(own[name], self.real[name])
                others = [phrase for other, phrase in own.items() if other != name]
                self.assertEqual([p for p in others if p in self.real[name]], [])

    def test_record_skills_are_called_for_a_draft_to_fix(self):
        """2026-12-31 웹 시험: 설명에 고치기가 없어 "초안 문장을 고쳐 줘"에 스킬이 불리지 않았다."""
        for name in RECORD_SKILLS:
            long = parse_frontmatter((REPO_ROOT / "skills" / name / "SKILL.md").read_text(encoding="utf-8"))["description"]
            for text in (self.real[name], long):
                with self.subTest(skill=name, length=len(text)):
                    self.assertIn("초안을 고치", text)
                    self.assertIn("고쳐 줘", text)

    def test_rewritten_skill_md_is_valid_yaml_with_short_description_and_same_body(self):
        for name in ALL_SKILLS:
            with self.subTest(skill=name):
                original = (REPO_ROOT / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
                rewritten = _build.claude_ai_skill_md(original, self.real[name])
                meta = yaml_frontmatter(rewritten)
                self.assertEqual(meta, {"name": name, "description": self.real[name]})
                self.assertEqual(plain_value_errors(rewritten), [])
                self.assertEqual(parse_frontmatter(rewritten)["description"], self.real[name])
                self.assertEqual(body_of(rewritten), body_of(original))

    def test_only_allowed_keys_are_kept(self):
        text = ("---\nname: a\ndescription: 긴 설명\nlicense: MIT\nmetadata: x\n"
                "dependencies: python>=3.10\n---\n본문\n")
        meta = yaml_frontmatter(_build.claude_ai_skill_md(text, "짧은 설명"))
        self.assertEqual(meta, {"name": "a", "description": "짧은 설명", "dependencies": "python>=3.10"})

    def check_file(self, content: str, names=("sample-skill",)) -> list[str]:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            if content is not None:
                write(root / CLAUDE_AI_DESCRIPTIONS, content)
            return _build.load_claude_ai_descriptions(root, list(names))[1]

    def test_bad_description_files_are_errors(self):
        cases = {
            "없는 파일": None,
            "깨진 JSON": "{",
            "목록": "[]",
            "빠진 스킬": "{}",
            "모르는 스킬": json.dumps({"sample-skill": "설명", "ghost": "설명"}),
            "201자": json.dumps({"sample-skill": "가" * 201}),
            "빈 설명": json.dumps({"sample-skill": " "}),
            "글이 아님": json.dumps({"sample-skill": 3}),
            "꺾쇠": json.dumps({"sample-skill": "<b>굵게</b>"}),
            "줄바꿈": json.dumps({"sample-skill": "한 줄\n두 줄"}),
            "이모지": json.dumps({"sample-skill": "설명 \U0001F600"}),
        }
        for label, content in cases.items():
            with self.subTest(case=label):
                self.assertTrue(self.check_file(content))
        self.assertEqual(self.check_file(json.dumps({"sample-skill": "가" * 200})), [])

    def test_missing_short_description_stops_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_root(Path(tmp))
            write(root / CLAUDE_AI_DESCRIPTIONS, "{}")
            errors = build(root)
            self.assertTrue(any("짧은 설명이 없음" in e for e in errors))
            self.assertFalse((root / "dist").exists())

    def test_write_outputs_refuses_without_short_descriptions(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_root(Path(tmp))
            manifests, _ = check(root)
            write(root / CLAUDE_AI_DESCRIPTIONS, "{}")
            with self.assertRaises(ValueError):
                _build._write_outputs(root, manifests, root / "out")

    def test_only_claude_ai_zip_gets_short_description(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_root(Path(tmp))
            self.assertEqual(build(root), [])
            original = (root / "skills/sample-skill/SKILL.md").read_text(encoding="utf-8")
            with zipfile.ZipFile(root / "dist/claude-ai/sample-skill.zip") as archive:
                zipped = archive.read("sample-skill/SKILL.md").decode("utf-8")
            self.assertEqual(yaml_frontmatter(zipped), {"name": "sample-skill", "description": SAMPLE_SHORT})
            self.assertEqual(plain_value_errors(zipped), [])
            self.assertEqual(body_of(zipped), body_of(original))
            for base in ("dist/agent-skills", "dist/claude-plugin/kit/skills", "dist/codex-plugin/kit/skills"):
                with self.subTest(output=base):
                    self.assertEqual((root / base / "sample-skill/SKILL.md").read_text(encoding="utf-8"), original)

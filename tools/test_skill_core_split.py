"""SKILL.md 핵심 규칙과 참고 문서 나누기 시험 (2026-12-11, 로드맵 P3 + Codex 호환 발견 2·3·4).

- SKILL.md 는 스킬을 부를 때마다 통째로 맥락에 들어간다. 핵심 규칙만 두고 12KB 이하로 지킨다.
  예시·긴 표·세부 양식은 references/ 문서로 옮기고, SKILL.md 는 언제 그 문서를 읽는지만 적는다.
- 발견 2: 에이전트가 SKILL.md 를 UTF-8 이 아닌 기본 인코딩으로 읽어 한글이 깨지면 규칙을 놓쳤다.
  그래서 frontmatter 바로 다음 첫 줄에 ASCII 로만 된 UTF-8 읽기 안내를 둔다(깨져도 읽힌다).
- 발견 3: 교육과정 도구 이름이 에이전트마다 앞에 말이 붙어 보여 도구를 부르지 않았다.
- 발견 4: 파일을 만드는 스킬이 파일 없이 채팅 글로만 답했다.
"""

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_rules import ALL_SKILLS, FILE_SKILLS, OPENING_LINES, ROOT, has_rule, opening, read, skill  # noqa: E402

MAX_SKILL_BYTES = 12 * 1024  # SKILL.md 파일 전체(frontmatter 포함)의 UTF-8 바이트

# 12KB 안으로 줄이지 못한 스킬: {이름: (상한, 이유)}. 줄이고 나면 이 표에서 뺀다(상한은 지금 크기보다 늘리지 않는다).
# 2026-12-11 1차 나누기(b3) 뒤의 값이다. 남은 것은 핵심 규칙과, 기존 시험이 skill()로 SKILL.md 본문에서만 찾는
# 문장·승인 문구·절 경계다. 더 줄이려면 그 시험을 skill_full()로 바꾸고 skill_rules.MOVED_DETAIL_DOCS 에
# 새 참고 문서를 더해야 한다(기존 시험 수정이라 b1 작업 뒤로 미뤘다).
_TESTS_PIN = "핵심 규칙과, 기존 시험이 skill()로 SKILL.md 본문에서만 찾는 문장·승인 문구·절 경계가 남음"
_RECORD_PIN = "첫 12줄 규칙, 자료 요청·개인정보 승인 문구, RECORD_RULES 가 SKILL.md 본문에서 찾는 규칙이 남음"
OVER_LIMIT: dict[str, tuple[int, str]] = {
    "worksheet": (17_500, _TESTS_PIN),
    "unit-design": (15_500, _TESTS_PIN),
    "lesson-plan": (19_000, _TESTS_PIN),
    "class-slides": (20_000, _TESTS_PIN),
    "rubric": (18_000, _TESTS_PIN),
    "assessment-items": (18_500, _TESTS_PIN),
    "course-plan": (15_500, _TESTS_PIN),
    "subject-record": (20_000, _RECORD_PIN),
    "activity-record": (21_500, _RECORD_PIN),
    "behavior-record": (19_500, _RECORD_PIN),
}

ENCODING_WORDS = ("UTF-8", "references/", "Get-Content -Encoding UTF8")
FILE_FIRST_WORDS = ("결과 파일을 실제로 만든 뒤에 답한다", "채팅 글로만 답하지 않는다", "글만 원한다고 말한 경우는 예외")
TOOL_NAMES = ("`search_curriculum`", "`teachwright.search_curriculum`", "`mcp__teachwright__search_curriculum`")
REFERENCE_PATH = re.compile(r"`references/([A-Za-z0-9_\-./]+)`")


def first_body_line(name: str) -> str:
    lines = skill(name).splitlines()
    end = lines.index("---", 1)
    return lines[end + 1]


def reference_exists(name: str, rel: str) -> bool:
    rel = rel.rstrip("/")
    return any((base / rel).exists() for base in (ROOT / "skills" / name / "references", ROOT / "shared"))


class SkillSizeTest(unittest.TestCase):
    def test_every_skill_md_fits_the_core_limit(self):
        for name in ALL_SKILLS:
            limit = OVER_LIMIT.get(name, (MAX_SKILL_BYTES, ""))[0]
            size = len(skill(name).encode("utf-8"))
            with self.subTest(skill=name):
                self.assertLessEqual(size, limit, f"{name}: SKILL.md {size}바이트. 세부는 references/ 로 옮긴다")

    def test_exceptions_name_real_skills_with_a_reason(self):
        for name, (limit, reason) in OVER_LIMIT.items():
            with self.subTest(skill=name):
                self.assertIn(name, ALL_SKILLS)
                self.assertGreater(limit, MAX_SKILL_BYTES)
                self.assertTrue(reason.strip())


class EncodingNoticeTest(unittest.TestCase):
    def test_first_line_is_an_ascii_utf8_notice(self):
        for name in ALL_SKILLS:
            line = first_body_line(name)
            with self.subTest(skill=name):
                self.assertTrue(line.isascii(), line)
                for word in ENCODING_WORDS:
                    self.assertIn(word, line)

    def test_reference_list_repeats_the_encoding_notice(self):
        for name in ALL_SKILLS:
            lines = skill(name).splitlines()
            with self.subTest(skill=name):
                start = lines.index("## 참고 자료")
                block = "\n".join(lines[start + 1:start + 4])
                self.assertIn("UTF-8", block)


class FileFirstRuleTest(unittest.TestCase):
    def test_file_skills_answer_after_making_the_file(self):
        for name in ALL_SKILLS:
            with self.subTest(skill=name):
                self.assertEqual(has_rule(opening(name, OPENING_LINES), *FILE_FIRST_WORDS), name in FILE_SKILLS)


class CurriculumToolNameTest(unittest.TestCase):
    def test_lookup_guide_names_every_tool_spelling(self):
        guide = read("shared/curriculum-lookup.md")
        self.assertTrue(has_rule(guide, *TOOL_NAMES, "이름 끝이 같으면 같은 도구", "번들 자료보다 먼저"))

    def test_skills_using_the_lookup_say_the_tool_comes_first(self):
        users = [name for name in ALL_SKILLS if "references/curriculum-lookup.md" in skill(name)]
        self.assertGreaterEqual(len(users), 7)
        for name in users:
            with self.subTest(skill=name):
                self.assertTrue(has_rule(skill(name), *TOOL_NAMES, "번들 자료보다 먼저"))


class ReferenceLinkTest(unittest.TestCase):
    def test_every_referenced_document_exists(self):
        for name in ALL_SKILLS:
            for rel in sorted(set(REFERENCE_PATH.findall(skill(name)))):
                with self.subTest(skill=name, path=rel):
                    self.assertTrue(reference_exists(name, rel), f"{name}: references/{rel} 없음")

    def test_every_own_reference_document_is_pointed_to(self):
        for name in ALL_SKILLS:
            folder = ROOT / "skills" / name / "references"
            docs = sorted(folder.glob("*.md"))
            for doc in docs:
                others = skill(name) + "".join(p.read_text(encoding="utf-8") for p in docs if p != doc)
                with self.subTest(skill=name, doc=doc.name):
                    self.assertIn(doc.name, others, f"{name}: references/{doc.name} 를 가리키는 곳이 없음")


if __name__ == "__main__":
    unittest.main()

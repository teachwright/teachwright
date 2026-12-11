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
# 2026-12-11 2차 나누기(b3) 뒤의 값이다. 내용 규칙 시험은 skill_full()(SKILL.md 와 그 스킬이 가리키는 스킬 폴더
# 참고 문서)로 바꾸었고, 참고 자료 목록·기본값 표·세부 절을 참고 문서로 옮겼다. 남은 것은 아래 이유의 것들이다.
_TEACHING_CORE = ("frontmatter 설명(1.1~1.5KB), 첫 12줄 규칙, 승인된 첫 요청 문구와 그 처리 규칙, 출처·저작권·지어내지 않기·"
                  "책임 안내 규칙, 본문 구조 시험(1절 학년도 질문, 출력 절, 수식 안내 위치)이 SKILL.md 에 남음")
_RECORD_CORE = ("frontmatter 설명(1.4~1.5KB), 첫 12줄 규칙(지어내지 않기·책임 안내·바이트 셈), 승인된 자료 요청·개인정보 문구, "
                "개인정보 멈춤 절차, 바이트 세기 절, 초안 안내·장기결석 승인 문구가 SKILL.md 에 남음")
# 2026-12-11: 모든 스킬의 첫 줄에 깨진 글자로 읽혀도 남는 ASCII 핵심 규칙을 더해(Codex 시험, EncodingNoticeTest)
# 상한을 그만큼(0.5~1.3KB) 올렸다. 다른 내용은 늘리지 않았다
OVER_LIMIT: dict[str, tuple[int, str]] = {
    "worksheet": (15_000, _TEACHING_CORE),
    "unit-design": (14_400, _TEACHING_CORE + " (만든 뒤 --check 단계 포함)"),
    "lesson-plan": (16_700, _TEACHING_CORE + " (만든 뒤 --check 단계 포함)"),
    "class-slides": (17_000, _TEACHING_CORE),
    "rubric": (16_300, _TEACHING_CORE + " (수행평가 점수 네 가지 확인 규칙, 만든 뒤 --check 단계 포함)"),
    "assessment-items": (17_400, _TEACHING_CORE + " (정기시험 보안 안내, 만든 뒤 --check 단계 포함)"),
    "course-plan": (15_200, _TEACHING_CORE + " (만든 뒤 --check 단계 포함)"),
    "subject-record": (19_200, _RECORD_CORE),
    "activity-record": (19_400, _RECORD_CORE),
    "behavior-record": (18_000, _RECORD_CORE),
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

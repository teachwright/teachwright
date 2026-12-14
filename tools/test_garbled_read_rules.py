"""SKILL.md를 깨진 글자로 읽어도 핵심 규칙이 남는지 보는 시험 (2026-12-11 Codex 플러그인 시험).

Windows PowerShell 5.1의 Get-Content는 인코딩을 주지 않으면 BOM 없는 UTF-8을 CP949로 읽어 한글이 모두 깨진다.
BOM은 Codex가 스킬을 못 찾게 하므로 쓰지 않는다. 그래서
- frontmatter description(에이전트가 직접 읽어 깨지지 않음) 맨 앞에 ASCII UTF-8 안내를 두고,
- 본문 첫 줄(앞뒤가 줄바꿈이라 CP949로 읽어도 그대로 남음)을 ASCII 핵심 규칙으로 하고,
- 학생부 규칙(바이트 셈, 안내 문구, 메모 대조, 한자 섞임)은 scripts/record_check.py 가 직접 검사·출력한다.
"""

from __future__ import annotations

import re
import sys
import unittest

from skill_rules import (ALL_SKILLS, APP_NAMES, APPROVED, FILE_SKILLS, RECORD_SKILLS, ROOT, description, has_rule,
                         read, skill)

sys.path.insert(0, str(ROOT / "shared" / "scripts"))
import record_check  # noqa: E402

RECORD_ITEMS = {"subject-record": ("subject", "세특", 500), "activity-record": ("activity", "창체", 500),
                "behavior-record": ("behavior", "행특", 300)}
ASCII_UTF8 = "Read SKILL.md and references/ as UTF-8 (Get-Content -Encoding UTF8)."
COMMON_ASCII = ("if the Korean text looks broken, re-read it that way", "Rules that hold even if it stays broken",
                "answer in Korean")
RECORD_ASCII = ("never add facts, traits, praise or numbers the teacher's memo does not contain",
                "never count bytes yourself", "copy the notice lines it prints into the answer unchanged",
                # 2026-12-11 재시험: Codex가 행특을 시키지 않은 hwpx로 압축 명령을 써 손수 만들었다
                "give the sentences as answer text and never build document files (hwpx, zip) by hand")
FILE_ASCII = ("answer only after", "if a script fails, report its error and stop",
              "never invent achievement standard codes")


def first_body_line(name: str) -> str:
    lines = skill(name).splitlines()
    return lines[lines.index("---", 1) + 1]


def cp949_view(text: str) -> str:
    """Get-Content 가 인코딩 없이 읽은 모습: UTF-8 바이트를 CP949로 푼다."""
    return text.encode("utf-8").decode("cp949", errors="replace")


class AsciiCoreRulesTest(unittest.TestCase):
    def test_every_first_line_is_ascii_and_keeps_core_rules(self):
        for name in ALL_SKILLS:
            line = first_body_line(name)
            with self.subTest(skill=name):
                self.assertTrue(line.isascii())
                for words in COMMON_ASCII:
                    self.assertIn(words, line)
                self.assertEqual([app for app in APP_NAMES if app in line], [])

    def test_record_lines_name_the_check_command_with_their_item(self):
        for name in RECORD_SKILLS:
            ascii_item = RECORD_ITEMS[name][0]
            line = first_body_line(name)
            with self.subTest(skill=name):
                self.assertIn(f"`python scripts/record_check.py --item {ascii_item} --memo memo.txt draft.txt`", line)
                for words in RECORD_ASCII:
                    self.assertIn(words, line)

    def test_file_skill_lines_say_the_file_is_the_answer(self):
        for name in FILE_SKILLS:
            line = first_body_line(name)
            with self.subTest(skill=name):
                for words in FILE_ASCII:
                    self.assertIn(words, line)
                self.assertIn("never chat text only" if name == "assessment-items" else "not chat text", line)

    def test_assessment_line_names_the_scripts_and_the_check(self):
        line = first_body_line("assessment-items")
        for words in ("`python scripts/fill_exam.py`", "`python scripts/make_hwpx.py`",
                      "`python scripts/make_hwpx.py --check FILE.hwpx` on every file", "all files exist and pass"):
            self.assertIn(words, line)

    def test_first_line_survives_a_cp949_read(self):
        for name in ALL_SKILLS:
            text = skill(name)
            line = first_body_line(name)
            with self.subTest(skill=name):
                self.assertIn(line, cp949_view(text))


class DescriptionNoticeTest(unittest.TestCase):
    def test_description_starts_with_the_ascii_notice(self):
        for name in ALL_SKILLS:
            with self.subTest(skill=name):
                self.assertTrue(description(name).startswith(ASCII_UTF8))
                self.assertNotIn("SKILL.md부터 UTF-8로 읽는다", description(name))

    def test_assessment_description_puts_the_file_rule_first(self):
        text = description("assessment-items")[len(ASCII_UTF8):].lstrip()
        self.assertTrue(text.startswith("결과는 채팅 글이 아니라 한글(hwpx) 파일로 만들어 낸다."))


class RecordCheckWiringTest(unittest.TestCase):
    def test_section_4_runs_record_check_with_the_right_item(self):
        for name, (_, item, limit) in RECORD_ITEMS.items():
            text = skill(name)
            with self.subTest(skill=name):
                self.assertRegex(text, rf"python scripts/record_check\.py --item {item} --split --memo 메모\.txt \S+\.txt")
                self.assertIn(f"python scripts/neis_bytes.py --limit {limit} --split", text)
                self.assertEqual(record_check.ITEMS[item], limit)
                self.assertTrue(has_rule(text, "`RESULT: FIX`", "`RESULT: PASS`인 글만 낸다"))
                self.assertNotIn("실행할 수 있으면 그 전에 저장한 초안으로", text)

    def test_opening_rule_points_to_record_check(self):
        for name in RECORD_SKILLS:
            with self.subTest(skill=name):
                self.assertTrue(has_rule(skill(name), "반드시 `scripts/neis_bytes.py`로 센다", "`scripts/record_check.py`",
                                         "안내 문구를 그대로 쓴다"))

    def test_printed_notices_match_the_skills_word_for_word(self):
        top_lines = record_check.NOTICE_TOP.splitlines()
        self.assertEqual(top_lines[0], "> " + APPROVED["책임 안내"])
        self.assertTrue(record_check.NOTICE_END.startswith(APPROVED["초안 안내"]))
        for name in RECORD_SKILLS:
            text = skill(name)
            with self.subTest(skill=name):
                for line in top_lines:
                    self.assertIn(line + "\n", text)
                self.assertIn(f'"{record_check.NOTICE_END}"', text)

    def test_check_scripts_doc_and_common_rules_mention_it(self):
        doc = read("shared/record-check-scripts.md")
        self.assertIn("## 0. 한 번에 점검: `scripts/record_check.py`", doc)
        self.assertIn("| 한자·외국 문자 |", doc)
        common = read("shared/record-common-rules.md")
        self.assertTrue(has_rule(common, "**한글로 쓴다.**", "중국어 간체", "`scripts/record_lint.py`"))
        self.assertTrue(has_rule(common, "`scripts/record_check.py`", "한자 섞임", "메모에 없는 말"))

    def test_build_ships_record_check_with_its_imports(self):
        sys.path.insert(0, str(ROOT / "tools"))
        import build
        manifests, _ = build.check(ROOT)
        for name in RECORD_SKILLS:
            with self.subTest(skill=name):
                for script in ("record_check.py", "record_lint.py", "neis_bytes.py"):
                    self.assertIn(f"scripts/{script}", manifests[name])


class CheckAfterMakingTest(unittest.TestCase):
    """점검(2026-12-11)에서 문항·루브릭 스킬에 만든 hwpx를 검사하는 단계가 없었다."""

    def test_hwpx_skills_check_each_file_before_answering(self):
        for name, target in (("assessment-items", "파일.hwpx"), ("rubric", "채점기준표.hwpx"),
                             ("lesson-plan", "지도안.hwpx"), ("unit-design", "단원설계.hwpx"),
                             ("course-plan", "교과진도.hwpx")):
            with self.subTest(skill=name):
                self.assertTrue(has_rule(skill(name), "**만든 뒤 확인(반드시).**",
                                         f"`python scripts/make_hwpx.py --check {target}`", "통과"))

    def test_check_step_comes_before_the_next_section(self):
        for name, head in (("lesson-plan", "## 10. 출력 순서"), ("unit-design", "## 8. 다음 단계"),
                           ("course-plan", "## 9. 출력 순서")):
            text = skill(name)
            with self.subTest(skill=name):
                self.assertLess(text.index("**만든 뒤 확인(반드시).**"), text.index(head))
                self.assertGreater(text.index("**만든 뒤 확인(반드시).**"), text.index("파일 만들기"))

    def test_shared_docs_fixed_in_the_audit(self):
        self.assertIn("(수행평가, 문항, 교과진도, 학생부 세 스킬)", read("shared/answer-order.md"))
        self.assertIn("worksheet 스킬의 `app-worksheet-example.md`", read("shared/house-style.md"))
        self.assertIn("`--force`로 검사를 건너뛰지 않는다", read("packages/slides/docs/schema.md"))
        self.assertNotIn("(초·중학교 등)", read("shared/curriculum-lookup.md"))

    def test_leftovers_of_the_skill_audit_are_fixed(self):
        """2026-12-11 스킬 점검에서 남았던 문서 문제(다른 스킬 파일 언급, 저장소 전용 경로 등)."""
        form_fill = read("shared/form-fill.md")
        self.assertNotIn("exam-form-fill.md", form_fill)
        self.assertNotIn("`rubric` 1절", form_fill)
        self.assertIn("그 도구가 있는 스킬", read("shared/writing-style.md"))
        self.assertNotIn("교육과정 데이터가 든 스킬의 2022/INDEX.md", read("shared/teacher-profile.md"))
        self.assertIn("스킬 묶음에는 없으므로 찾거나 실행하지 않는다", read("shared/curriculum/README.md"))
        self.assertIn("`make_course_plan.py`가 불러 씀", read("skills/course-plan/SKILL.md"))
        self.assertIn("기본 양식(`make_lesson_form.py`)의 분리형에는 학습 형태·평가 칸이 없다",
                      read("skills/lesson-plan/references/lesson-plan-details.md"))
        self.assertIn("주기 **초 1~2개, 중 2개, 고 2~3개**", read("skills/class-slides/SKILL.md"))
        self.assertIn("둘 다 없으면 그림으로 확인하지 못했다고", read("skills/class-slides/references/app-slides.md"))
        self.assertIn("과목별 문두 정렬(수학·영어는 왼쪽 정렬", read("shared/exam-paper-plain.md"))

    def test_lookup_guide_states_each_tool_text_limit(self):
        guide = read("shared/curriculum-lookup.md")
        self.assertTrue(has_rule(guide, "`check_document`는 글을 6만 자", "`check_alignment`는 2만 자"))
        self.assertNotIn("원격 도구는 글을 2만 자까지", guide)


if __name__ == "__main__":
    unittest.main()

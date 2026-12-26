"""실제 스킬마다 Gemini 웹 가벼운 판이 파일 수·용량 한도 안에 드는지 본다.

빌드(tools/build.py)까지 가지 않아도, 스킬에 파일을 더해 가벼운 판이 한도를 넘으면 이 시험에서 먼저 잡힌다.
넘치면 tools/gemini_lite.py 의 LITE_TIERS 에 쓸모가 낮은 파일 단계를 더한다.
"""

import unittest
from pathlib import Path

from build import check
from gemini_lite import GEMINI_MAX_BYTES, LITE_HWPX_TOOLS, LITE_MAX_FILES, SKILL_MD, lite_errors, lite_note, lite_skill_md, make_lite

ROOT = Path(__file__).resolve().parent.parent


class GeminiLiteLimitTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        manifests, errors = check(ROOT)
        assert not errors, errors
        cls.lites = {name: make_lite(files) for name, files in manifests.items()}

    def test_every_skill_has_a_lite_version(self):
        skills = {p.parent.name for p in (ROOT / "skills").glob("*/SKILL.md")}
        self.assertEqual(set(self.lites), skills)

    def test_file_count_within_limit(self):
        for name, lite in self.lites.items():
            with self.subTest(skill=name):
                self.assertLessEqual(len(lite.files), LITE_MAX_FILES,
                                     f"{name}: {len(lite.files)}개. LITE_TIERS 에 줄일 단계를 더해야 함")

    def test_total_size_within_limit(self):
        for name, lite in self.lites.items():
            with self.subTest(skill=name):
                size = sum(p.stat().st_size for p in lite.files.values())
                self.assertLess(size, GEMINI_MAX_BYTES)

    def test_build_check_reports_no_errors(self):
        for name, lite in self.lites.items():
            with self.subTest(skill=name):
                self.assertEqual(lite_errors(name, lite), [])

    def test_no_scripts_so_gemini_chat_can_load_the_skill(self):
        # 2026-12-12 Gemini 웹 시험: 스크립트가 든 스킬은 채팅에서 "실행 코드가 포함되어 있어 직접 실행할 수 없다"며
        # 불러오지 못했고(세특·행특), 스크립트가 없는 스킬(채점기준표·지도안·문항)은 불러왔다.
        # privacy_map.py 는 업로드 때 보안 검사도 통과하지 못했다
        for name, lite in self.lites.items():
            with self.subTest(skill=name):
                self.assertEqual([p for p in lite.files if p.startswith("scripts/")], [])

    def test_no_worksheet_generator_data_without_its_generator(self):
        # 생성기 스크립트가 빠지면 쓸 곳이 없다. 남긴 학습지(99개)는 Gemini 웹이 저장하지 않았다 (2026-12-12)
        for name, lite in self.lites.items():
            with self.subTest(skill=name):
                self.assertEqual([p for p in lite.files if p.startswith("assets/templates/")], [])

    def test_skill_md_is_kept(self):
        for name, lite in self.lites.items():
            with self.subTest(skill=name):
                self.assertIn(SKILL_MD, lite.files)

    def test_file_skills_call_the_remote_hwpx_tool_and_others_do_not(self):
        source = "".join(p.read_text(encoding="utf-8") for p in (ROOT / "packages/mcp-remote/src/hwpx").glob("*.ts"))
        self.assertEqual(set(LITE_HWPX_TOOLS), {"worksheet", "rubric", "lesson-plan", "assessment-items"})
        for name in self.lites:
            with self.subTest(skill=name):
                note = lite_note(name)
                self.assertTrue(note.startswith("> **") and note.endswith("\n\n"))
                if name in LITE_HWPX_TOOLS:
                    tool = LITE_HWPX_TOOLS[name][0]
                    self.assertIn(f"'{tool}'", source)
                    self.assertIn(f"`{tool}`", note)
                    self.assertNotIn("만들 수 없다", note)
                else:
                    self.assertNotIn("_hwpx", note)
                    self.assertIn("한글(hwpx) 파일을 만들 수 없다", note)

    def test_file_skills_do_not_keep_script_only_rules(self):
        # 2026-12-26 Gemini 웹 시험: "스크립트가 안 되면 멈춘다"가 남은 채점 기준표 스킬은 도구를 부르지 않고
        # 표로만 답했고, 성취기준 원문도 기억으로 바꿔 썼다
        for name in LITE_HWPX_TOOLS:
            with self.subTest(skill=name):
                text = lite_skill_md(name, self.lites[name].files[SKILL_MD].read_text(encoding="utf-8"))
                self.assertNotIn("made with the scripts under scripts/", text)
                self.assertNotIn("스크립트가 실행되지 않거나 실패하면 다른 방법으로", text)
                self.assertIn("@Teach", text)
                self.assertIn("hwpx를 직접 만들지 않는다", text)
                self.assertIn("기억으로 쓰거나", text)

    def test_exam_skill_describes_the_two_tool_calls_not_the_script_files(self):
        text = lite_skill_md("assessment-items", self.lites["assessment-items"].files[SKILL_MD].read_text(encoding="utf-8"))
        section = text.split("## 6. 파일 만들기")[1].split("## 7. ")[0]
        for word in ("`exam`", "`answers`", "`answer_text`", "`stem`", "두 번 차례로"):
            self.assertIn(word, section)
        self.assertNotIn("make_exam.py", text)
        self.assertNotIn("지시.json", text)

    def test_rubric_skill_asks_about_the_thirty_point_default(self):
        note = lite_note("rubric")
        self.assertIn("30점이 맞나요?", note)
        self.assertIn("실제로 나올 수 있는 합", note)
        self.assertNotIn("30점이 맞나요?", lite_note("worksheet"))


if __name__ == "__main__":
    unittest.main()

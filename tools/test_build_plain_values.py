"""빌드 검사: 머리말(frontmatter) 값이 따옴표 없이도 YAML 로 안전한지 보는 시험. test_build.py 가 800줄을 넘어 나눴다."""

import unittest
from pathlib import Path

from build import plain_value_errors


class PlainValueTest(unittest.TestCase):
    @staticmethod
    def front(description: str) -> str:
        return "\n".join(["---", "name: x", f"description: {description}", "---", ""])

    def test_unquoted_colon_space_is_an_error(self):
        errors = plain_value_errors(self.front("기본 양식(세부 계획: 성취기준)"))
        self.assertEqual(len(errors), 1)
        self.assertIn("작은따옴표", errors[0])

    def test_quoted_value_and_plain_value_pass(self):
        self.assertEqual(plain_value_errors(self.front("'세부 계획: 성취기준'")), [])
        self.assertEqual(plain_value_errors(self.front("콜론 없는 설명. 시각 9:30")), [])

    def test_text_after_closing_quote_is_an_error(self):
        errors = plain_value_errors(self.front("'루브릭을 만든다.' 덧붙인 문장."))
        self.assertEqual(len(errors), 1)
        self.assertIn("같은 따옴표로 끝나지", errors[0])

    def test_every_skill_frontmatter_is_plain_safe(self):
        root = Path(__file__).resolve().parent.parent / "skills"
        for skill_md in sorted(root.glob("*/SKILL.md")):
            with self.subTest(skill=skill_md.parent.name):
                self.assertEqual(plain_value_errors(skill_md.read_text(encoding="utf-8")), [])


if __name__ == "__main__":
    unittest.main()

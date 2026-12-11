"""record_lint 한자·외국 문자 검사 시험 (2026-12-11 Codex 시험에서 행특에 "积极"이 섞인 일). 예문은 모두 지어낸 문장이다."""

import unittest

from record_lint import NON_KOREAN_HAN, foreign_kind, lint


def foreign(text: str) -> list[tuple[str, str]]:
    return [(issue["word"], issue["kind"]) for issue in lint(text) if issue["code"] == "foreign"]


class ForeignKindTest(unittest.TestCase):
    def test_simplified_chinese_is_told_apart_from_korean_hanja(self):
        self.assertEqual(foreign_kind("积"), NON_KOREAN_HAN)
        self.assertEqual(foreign_kind("极"), NON_KOREAN_HAN)
        self.assertEqual(foreign_kind("積"), "한자")
        self.assertEqual(foreign_kind("極"), "한자")

    def test_kana_and_other_letters(self):
        self.assertEqual(foreign_kind("ひ"), "일본 문자")
        self.assertEqual(foreign_kind("カ"), "일본 문자")
        self.assertEqual(foreign_kind("Ж"), "외국 문자")

    def test_hangul_ascii_digits_and_marks_are_fine(self):
        for ch in "가힣ㄱㅏAz09 .,()-·":
            with self.subTest(ch=ch):
                self.assertIsNone(foreign_kind(ch))


class ForeignIssueTest(unittest.TestCase):
    def test_codex_case_is_caught_as_one_issue(self):
        self.assertEqual(foreign("학급 회의에 积极 참여함."), [("积极", NON_KOREAN_HAN)])

    def test_mixed_run_reports_simplified_first(self):
        self.assertEqual(foreign("학급 회의에 積极 참여함."), [("積极", NON_KOREAN_HAN)])

    def test_korean_hanja_and_kana_are_reported(self):
        self.assertEqual(foreign("積極的인 태도로 발표함. ひらがな를 연습함."),
                         [("積極的", "한자"), ("ひらがな", "일본 문자")])

    def test_plain_korean_and_english_terms_pass(self):
        self.assertEqual(foreign("DNA 구조 모형을 만들어 발표함(2026.05.10.)."), [])

    def test_issue_carries_label_and_message(self):
        issue = next(issue for issue in lint("적극적으로 积极 참여함.") if issue["code"] == "foreign")
        self.assertEqual(issue["label"], "한자·외국 문자")
        self.assertIn("한글로", issue["message"])
        self.assertEqual(issue["sentence"], 1)


if __name__ == "__main__":
    unittest.main()

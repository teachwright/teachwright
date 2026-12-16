"""record_check 시험. 메모와 초안은 모두 지어낸 글이고 학생은 가명(학생A)이다."""

import argparse
import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from record_check import (ITEMS, NOTICE_END, NOTICE_TOP, check_entry, main, normalize_item,
                          unsupported_words)

MEMO = "학급 토론에서 학생A는 양측 의견을 정리해 발표함. 급식 당번을 3주 동안 맡음.\n"
GOOD = "학급 토론에서 양측 의견을 정리하여 발표함. 급식 당번을 3주 동안 맡아 수행함."
# 2026-12-11 Codex 시험의 행특 문제를 본뜬 초안: 간체, 메모에 없는 평가어, 메모와 다른 숫자
BAD = "학급 토론에서 양측 의견을 정리하여 발표하며 积极 참여함. 양쪽 입장을 차분히 듣고 원만한 관계 회복에 기여함. 급식 당번을 5주 동안 수행함."


class UnsupportedWordsTest(unittest.TestCase):
    def test_words_missing_from_the_memo_are_listed_once(self):
        self.assertEqual(unsupported_words(BAD + " 차분히 정리함.", MEMO), ["입장", "차분", "원만", "회복", "5"])

    def test_words_in_the_memo_pass_even_with_other_spacing(self):
        memo = "자기 주도적으로 실험을 설계함. 의사 소통이 원활함."
        self.assertEqual(unsupported_words("자기주도적으로 실험을 설계하며 의사소통함.", memo), [])

    def test_codex_subject_record_phrase_is_caught(self):
        draft = "자료 분석과 과학적 의사소통 역량을 보임."
        self.assertEqual(unsupported_words(draft, "광합성 실험 결과를 표로 정리해 발표함."),
                         ["과학적", "의사소통", "역량"])

    def test_dates_must_come_from_the_memo(self):
        memo = "학급 부회장(2026.03.01.-2027.02.28.)"
        self.assertEqual(unsupported_words("학급 부회장(2026.03.01.-2027.02.28.)으로 활동함.", memo), [])
        self.assertEqual(unsupported_words("학급 부회장(2026.03.02.-2027.02.28.)으로 활동함.", memo), ["2026.03.02"])


class CheckEntryTest(unittest.TestCase):
    def test_good_draft_passes(self):
        result = check_entry(GOOD, MEMO, ITEMS["행특"], None)
        self.assertTrue(result["ok"])
        self.assertEqual(result["bytes"]["limit_bytes"], 900)

    def test_bad_draft_fails_on_lint_and_memo(self):
        result = check_entry(BAD, MEMO, ITEMS["행특"], None)
        self.assertFalse(result["ok"])
        self.assertIn("foreign", {issue["code"] for issue in result["lint"]})
        self.assertIn("원만", result["unsupported"])

    def test_over_limit_fails(self):
        result = check_entry(GOOD * 20, MEMO * 20, ITEMS["행특"], None)
        self.assertFalse(result["bytes"]["ok"])
        self.assertFalse(result["ok"])

    def test_without_memo_only_lint_and_bytes_count(self):
        result = check_entry(GOOD, None, None, None)
        self.assertIsNone(result["unsupported"])
        self.assertTrue(result["ok"])


class ItemTest(unittest.TestCase):
    def test_item_names_and_aliases(self):
        self.assertEqual(normalize_item("behavior"), "행특")
        self.assertEqual(normalize_item("Subject"), "세특")
        self.assertEqual(normalize_item(" 창체 "), "창체")
        with self.assertRaises(argparse.ArgumentTypeError):
            normalize_item("독서")


class CommandLineTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)

    def write(self, name: str, text: str) -> str:
        path = Path(self.folder.name) / name
        path.write_text(text, encoding="utf-8")
        return str(path)

    def run_main(self, *args: str) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = main(list(args))
        return code, out.getvalue()

    def test_pass_prints_result_and_both_notices(self):
        code, out = self.run_main("--item", "행특", "--memo", self.write("m.txt", MEMO), self.write("d.txt", GOOD))
        self.assertEqual(code, 0)
        self.assertIn("RESULT: PASS (1/1)", out)
        self.assertIn(NOTICE_TOP, out)
        self.assertIn(NOTICE_END, out)

    def test_pass_output_ends_with_the_answer_frame(self):
        # 전체 평가 4회차: "점검을 마쳐 정리해 드립니다"로 답을 열었다. 쓰지 말라는 안내만으로는 줄지 않아 틀을 준다
        _, out = self.run_main("--item", "행특", "--memo", self.write("m.txt", MEMO), self.write("d.txt", GOOD))
        frame = out.split("== 답변 틀", 1)[1]
        order = [frame.index(word) for word in (NOTICE_TOP, "통과한 문장", "그 외 통과", NOTICE_END, "틀 끝")]
        self.assertEqual(order, sorted(order))
        self.assertIn("첫 줄", frame.split("틀 끝", 1)[1])
        self.assertIn("개인정보로 멈춘 답변", frame)
        self.assertIn("항목 이름(초등 교과는 '성취수준 및 특기사항')", frame)   # 세특 2: 틀에 자리가 없어 빠졌다

    def test_fix_output_has_no_answer_frame_yet(self):
        _, out = self.run_main("--item", "행특", "--memo", self.write("m.txt", MEMO), self.write("d.txt", BAD))
        self.assertNotIn("== 답변 틀", out)
        self.assertIn(NOTICE_TOP, out)
        self.assertIn(NOTICE_END, out)

    def test_fail_reports_each_student(self):
        draft = self.write("d.txt", f"{GOOD}\n---\n{BAD}\n")
        code, out = self.run_main("--item", "behavior", "--split", "--memo", self.write("m.txt", MEMO), draft)
        self.assertEqual(code, 1)
        self.assertIn("RESULT: FIX (1/2)", out)
        self.assertIn("'积极'", out)
        self.assertIn("메모에 없는 말", out)
        self.assertIn(NOTICE_TOP, out)

    def test_no_memo_and_no_limit(self):
        code, out = self.run_main("--item", "세특", "--no-memo", "--no-limit", self.write("d.txt", GOOD * 30))
        self.assertEqual(code, 0)
        self.assertIn("메모 대조: 건너뜀", out)
        self.assertIn("--memo 메모.txt", out)
        self.assertNotIn("한도", out.split("RESULT")[0])

    def test_limit_options(self):
        memo, draft = self.write("m.txt", MEMO), self.write("d.txt", GOOD)
        self.assertIn("한도 150바이트", self.run_main("--item", "창체", "--limit", "50", "--memo", memo, draft)[1])
        self.assertIn("한도 90바이트", self.run_main("--item", "창체", "--limit-bytes", "90", "--memo", memo, draft)[1])

    def test_memo_is_required(self):
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            main(["--item", "행특", self.write("d.txt", GOOD)])

    def test_read_errors_exit_two(self):
        memo = self.write("m.txt", MEMO)
        missing = str(Path(self.folder.name) / "없음.txt")
        self.assertEqual(self.run_main("--item", "행특", "--memo", memo, missing)[0], 2)
        self.assertEqual(self.run_main("--item", "행특", "--memo", self.write("e.txt", "  "),
                                       self.write("d.txt", GOOD))[0], 2)
        self.assertEqual(self.run_main("--item", "행특", "--memo", memo, self.write("b.txt", "\n\n"))[0], 2)


if __name__ == "__main__":
    unittest.main()

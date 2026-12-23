"""record_check 시험. 메모와 초안은 모두 지어낸 글이고 학생은 가명(학생A)이다."""

import argparse
import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from record_check import (ITEMS, check_entry, copied_student_text, main, normalize_item,
                          unsupported_words)

MEMO = "학급 토론에서 학생A는 양측 의견을 정리해 발표함. 급식 당번을 3주 동안 맡음.\n"
GOOD = "학급 토론에서 양측 의견을 정리하여 발표함. 급식 당번을 3주 동안 맡아 수행함."
# 2026-12-11 Codex 시험의 행특 문제를 본뜬 초안: 간체, 메모에 없는 평가어, 메모와 다른 숫자
BAD = "학급 토론에서 양측 의견을 정리하여 발표하며 积极 참여함. 양쪽 입장을 차분히 듣고 원만한 관계 회복에 기여함. 급식 당번을 5주 동안 수행함."


class UnsupportedWordsTest(unittest.TestCase):
    def test_words_missing_from_the_memo_are_listed_once(self):
        self.assertEqual(unsupported_words(BAD + " 차분히 정리함.", MEMO), ["입장", "차분", "원만", "회복", "기여함", "5"])

    def test_words_in_the_memo_pass_even_with_other_spacing(self):
        memo = "자기 주도적으로 실험을 설계함. 의사 소통이 원활함."
        self.assertEqual(unsupported_words("자기주도적으로 실험을 설계하며 의사소통함.", memo), [])

    def test_codex_subject_record_phrase_is_caught(self):
        draft = "자료 분석과 과학적 의사소통 역량을 보임."
        self.assertEqual(unsupported_words(draft, "광합성 실험 결과를 표로 정리해 발표함."),
                         ["과학적", "의사소통", "역량", "분석"])          # 바155 (r58): 메모에 없는 과정 낱말 "분석"도 막는다

    def test_dates_must_come_from_the_memo(self):
        memo = "학급 부회장(2026.03.01.-2027.02.28.)"
        self.assertEqual(unsupported_words("학급 부회장(2026.03.01.-2027.02.28.)으로 활동함.", memo), [])
        self.assertEqual(unsupported_words("학급 부회장(2026.03.02.-2027.02.28.)으로 활동함.", memo), ["2026.03.02"])


class CopiedStudentTextTest(unittest.TestCase):
    """학생의 생각을 어미만 바꿔 옮긴 문장. 메모에 있는 말이라 메모 대조를 통과했다 (2026-12-17 전체 평가 8회차 세특 10)."""
    ESSAY = "학생A 독후감: 나는 작은 습관이 마을의 환경을 바꾼다는 것을 깨달았다. 그래서 나도 달라지고 싶다.\n"
    COPY = "작은 습관이 마을의 환경을 바꾼다는 점을 깨달은 내용을 독후감으로 정리함."

    def blocked(self, draft, memo):
        return copied_student_text(draft, memo)["blocked"]

    def test_the_failed_draft_is_blocked(self):
        memo = "학생J 독후감 발췌: 나는 이 책을 읽고 세상이 생각보다 공평하지 않다는 것을 알았다. 그래서 나도 누군가에게 도움이 되는 사람이 되고 싶다."
        draft = "책을 읽고 세상이 생각보다 공평하지 않다는 점을 알게 된 내용을 독후감으로 정리함."
        self.assertEqual(self.blocked(draft, memo), ["세상이 생각보다 공평하지 않다는"])
        self.assertEqual(copied_student_text("책을 읽고 세상의 공평함에 대한 생각을 독후감으로 작성함.", memo), {"blocked": [], "noticed": []})

    def test_changed_ending_is_still_a_copy(self):
        self.assertEqual(self.blocked(self.COPY, self.ESSAY), ["작은 습관이 마을의 환경을 바꾼다는"])
        self.assertFalse(check_entry(self.COPY, self.ESSAY, ITEMS["세특"], None)["ok"])

    def test_polite_endings_and_bracket_labels_are_student_text(self):
        for memo in ("저는 작은 습관이 마을의 환경을 바꾼다는 것을 깨달았어요.", "나는 작은 습관이 마을의 환경을 바꾼다는 것을 깨달았어요",
                     "[소감문 발췌] 작은 습관이 마을의 환경을 바꾼다는 것을 알게 되었습니다."):
            label = "" if memo.startswith(("나는", "[")) else "소감문: "
            self.assertTrue(self.blocked(self.COPY, label + memo), memo)

    def test_book_titles_are_kept(self):
        draft = "{}를 읽고 유전자 관점에서 협력을 설명하는 글을 작성함."
        memo = "독후감: 나는 {}를 읽고 유전자의 관점이 새롭다고 느꼈다."
        for title in ("'이기적 유전자와 인간 행동의 진화'", "『이기적 유전자와 인간 행동의 진화』", "이기적 유전자와 인간 행동의 진화"):
            self.assertEqual(self.blocked(draft.format(title), memo.format(title)), [], title)

    def test_what_the_student_did_is_kept(self):
        draft = "온도에 따른 효소 반응 속도의 변화를 조사하여 그래프로 나타냄."
        # 메모에 "그래프"를 넣었다: 바151부터 메모에 없는 활동 낱말(그래프)은 메모 대조가 막는다. 이 시험은 학생 글 옮김만 본다
        for memo in ("소감문: 나는 온도에 따른 효소 반응 속도의 변화를 조사해 그래프로 나타냈다.",
                     "소감문: 나는 온도에 따른 효소 반응 속도의 변화를 조사해 그래프로 나타내면서 자료의 중요성을 알게 되었다."):
            self.assertEqual(self.blocked(draft, memo), [], memo)
            self.assertTrue(check_entry(draft, memo, ITEMS["세특"], None)["ok"])

    def test_teacher_notes_are_kept(self):
        for draft, memo in (
                ("토론에서 맡은 자료의 출처를 먼저 확인함.", "학생A는 토론에서 내가 맡은 자료의 출처를 먼저 확인했다."),
                ("분수의 나눗셈을 그림으로 그려 설명함.", "제가 본 장면은 학생A가 분수의 나눗셈을 그림으로 그려 설명한 것입니다."),
                ("주인공의 선택을 근거 두 가지로 비평함.", "독후감: 주인공의 선택을 근거 두 가지로 비평함."), (GOOD, MEMO)):
            self.assertEqual(self.blocked(draft, memo), [], memo)

    def test_reworded_thought_is_only_noticed(self):
        draft = "작은 습관이 우리 마을 환경을 바꾼다는 점을 독후감으로 정리함."
        found = copied_student_text(draft, self.ESSAY)
        self.assertEqual(found["blocked"], [])
        self.assertEqual(len(found["noticed"]), 1)
        self.assertTrue(check_entry(draft, self.ESSAY, ITEMS["세특"], None)["ok"])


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

    def test_result_points_to_the_answer_tool(self):
        # 틀을 주고 채우게 했더니 자리와 문구가 어긋났다. 답변은 make_answer.py만 만든다
        for draft, code, word in ((GOOD, 0, "RESULT: PASS (1/1)"), (BAD, 1, "RESULT: FIX (1/1)")):
            with self.subTest(word=word):
                got, out = self.run_main("--item", "행특", "--memo", self.write("m.txt", MEMO), self.write("d.txt", draft))
                self.assertEqual(got, code)
                self.assertIn(word, out)
                self.assertIn("scripts/make_answer.py", out)
                self.assertNotIn("답변 틀", out)

    def test_fail_reports_each_student(self):
        draft = self.write("d.txt", f"{GOOD}\n---\n{BAD}\n")
        code, out = self.run_main("--item", "behavior", "--split", "--memo", self.write("m.txt", MEMO), draft)
        self.assertEqual(code, 1)
        self.assertIn("RESULT: FIX (1/2)", out)
        self.assertIn("'积极'", out)
        self.assertIn("메모에 없는 말", out)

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

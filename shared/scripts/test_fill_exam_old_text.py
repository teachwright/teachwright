"""옛 문항 글 검사가 교사가 양식과 같은 문장(표준 지시문 등)을 쓴 경우를 막지 않는지 본다.

2026-12-11 점검: 기본 원안지에 문서가 권하는 지시문 "다음 글을 읽고 물음에 답하시오."를 쓴 지문 2문항과
양식 3번과 같은 발문을 넣자, 도구가 붙인 "[1~2]"·"3."·"[4점]" 때문에 옛 글로 오판해 파일을 만들지 않았다."""

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

import fill_exam
from fill_exam import _without_numbering
from test_fill_exam_pairs import with_clues

FORM = Path(__file__).resolve().parents[2] / "skills" / "assessment-items" / "assets" / "exam_form.hwpx"
SPEC = {"head": {"school": "○○중학교", "exam": "시험", "grade": 1, "subject": "과학"}, "items": [
    {"type": "passage", "count": 2, "lead": "다음 글을 읽고 물음에 답하시오.",
     "paragraphs": [{"label": "(가)", "text": "식물은 잎에서 빛에너지로 양분을 만든다."}]},
    {"type": "combo_table", "layout": "5x1", "stem": "광합성이 일어나는 세포 소기관은?", "points": 3,
     "choices": ["핵", "엽록체", "세포막", "리보솜", "미토콘드리아"], "answer": 2, "order_by": "길이"},      # 낱말 선지는 기준을 적는다 (바147)
    {"type": "short_table", "stem": "3 + 4 는?", "points": 3, "choices": ["5", "6", "7", "8", "9"], "answer": 3},
    {"type": "combo_table", "stem": "<보기>에서 옳은 것만을 있는 대로 고른 것은?", "points": 4,
     "bogi": ["식물은 빛에너지를 쓴다.", "광합성 결과 산소가 생긴다.", "광합성은 밤에만 일어난다."],
     "choices": ["ㄱ", "ㄴ", "ㄱ, ㄴ", "ㄴ, ㄷ", "ㄱ, ㄴ, ㄷ"], "answer": 3},
    {"type": "written", "stem": "광합성에 필요한 물질 두 가지를 쓰시오.", "points": 5}]}


class WithoutNumberingTest(unittest.TestCase):
    def test_tool_numbering_and_points_are_removed(self):
        self.assertEqual(_without_numbering("[1~2]다음글을읽고물음에답하시오."), "다음글을읽고물음에답하시오.")
        self.assertEqual(_without_numbering("3.<보기>에서옳은것만을있는대로고른것은?[4점]"), "<보기>에서옳은것만을있는대로고른것은?")
        self.assertEqual(_without_numbering("서답형1.물질을쓰시오.[5.5점]"), "물질을쓰시오.")

    def test_other_text_is_kept(self):
        self.assertEqual(_without_numbering("옛문제하나의문장[2점]뒤에붙은글"), "옛문제하나의문장[2점]뒤에붙은글")


class DefaultFormTest(unittest.TestCase):
    def test_standard_lead_and_same_stem_still_make_both_papers(self):
        with tempfile.TemporaryDirectory() as folder:
            spec = Path(folder) / "지시.json"
            spec.write_text(json.dumps(with_clues(SPEC), ensure_ascii=False), encoding="utf-8")
            for name, extra in (("원안지.hwpx", []), ("학생용.hwpx", ["--student"])):
                out = Path(folder) / name
                with self.subTest(paper=name), contextlib.redirect_stdout(io.StringIO()) as printed:
                    code = fill_exam.main([str(FORM), str(spec), str(out), *extra])
                    self.assertEqual(code, 0, printed.getvalue())
                    self.assertTrue(out.is_file())
                    self.assertNotIn("옛 문항 글", printed.getvalue())


if __name__ == "__main__":
    unittest.main()

"""record_lint 시험. 예문은 모두 지어낸 문장이다."""

import contextlib
import io
import json
import unittest
from unittest import mock

from record_lint import lint, main


def codes(text: str) -> set[str]:
    return {issue["code"] for issue in lint(text)}


class InnerEndingTest(unittest.TestCase):
    """속마음으로 맺는 문장 (2026-12-09 사용자 지시)."""

    def test_inner_endings_are_caught(self):
        for sentence in ("모둠 활동에서 협력의 중요성을 느낌.", "토론 뒤 공정함에 대해 생각함.", "자신의 역할을 생각해 봄.",
                         "끝까지 하겠다고 다짐함.", "나눔의 가치를 배움.", "자료 해석 방법을 알게 됨.", "광합성 원리를 이해함."):
            with self.subTest(sentence=sentence):
                self.assertIn("inner", codes(sentence))

    def test_same_words_inside_a_sentence_are_fine(self):
        for sentence in ("변화의 느낌을 살려 색을 배치함.", "배움에 관한 단문을 읽고 뜻을 설명함.",
                         "이해한 내용을 표로 정리함."):
            with self.subTest(sentence=sentence):
                self.assertNotIn("inner", codes(sentence))


class ProhibitedTest(unittest.TestCase):
    def test_prohibited_topics_report_their_kind(self):
        cases = {"교외 대회에서 수상함.": "대회·수상", "TOEIC 점수를 정리함.": "어학·인증시험·자격증",
                 "부모의 직업을 소개함.": "가정·부모", "방과후 수업에서 발표함.": "학교 밖 활동",
                 "모의고사 등급을 분석함.": "성적·등급", "소논문을 작성함.": "논문·출판·특허"}
        for sentence, kind in cases.items():
            with self.subTest(sentence=sentence):
                kinds = {issue.get("kind") for issue in lint(sentence) if issue["code"] == "prohibited"}
                self.assertIn(kind, kinds)

    def test_look_alike_words_are_not_prohibited(self):
        for sentence in ("설문 결과를 정성적으로 분석함.", "장애물 달리기 코스를 설계함."):
            with self.subTest(sentence=sentence):
                self.assertNotIn("prohibited", codes(sentence))


class NegativeAndStyleTest(unittest.TestCase):
    def test_teachpod_negative_words_are_caught(self):
        for sentence in ("수업 중 산만한 모습이 있음.", "지각 없이 등교함.", "혼자 있는 친구에게 말을 건넴.",
                         "말수가 적은 편이나 발표함.", "지적받은 뒤 자리를 정리함.", "기초가 부족한 부분을 복습함."):
            with self.subTest(sentence=sentence):
                self.assertIn("negative", codes(sentence))

    def test_correcting_own_solution_reveals_the_earlier_mistake(self):
        """"풀이를 점검하고 수정함"도 풀이가 틀렸었다는 뜻이다 (전체 평가 6회차 세특 1)."""
        for sentence in ("검산하는 과정에서 자신의 풀이를 스스로 점검하고 수정함.", "검산 결과를 보고 풀이 과정을 수정하여 제출함.",
                         "계산 과정을 다시 살펴 수정함.", "수정한 풀이를 모둠에서 설명함."):
            with self.subTest(sentence=sentence):
                self.assertIn("negative", codes(sentence))
        for sentence in ("검산 과정에서 풀이 단계를 점검하여 나눗셈 결과를 확인함.", "동료 의견을 받아 글의 결론을 수정함.",
                         "풀이 순서를 정하여 설명함. 발표 자료의 그래프를 수정함.", "계산 프로그램의 화면 구성을 수정함."):
            with self.subTest(sentence=sentence):
                self.assertNotIn("negative", codes(sentence))

    def test_style_and_middle_dot(self):
        self.assertNotIn("style", codes("맡은 몫을 해냄."))
        self.assertIn("style", codes("결과를 끝까지 따짐."))
        self.assertIn("style", codes("실험·관찰 결과를 정리함."))
        self.assertNotIn("format", codes("실험·관찰 결과를 정리함."))

    def test_wish_superlative_and_evaluations(self):
        self.assertIn("wish", codes("모둠 발표를 이끎. 앞으로의 성장이 기대됨."))
        self.assertIn("superlative", codes("탁월한 문제 해결력을 보임."))
        self.assertIn("evaluations", codes("성실하고 친절하며 책임감이 강함."))
        self.assertIn("trait_start", codes("성실하고 학급 일을 꼼꼼히 정리함."))

    def test_time_words_need_a_new_role(self):
        self.assertIn("time", codes("2학기에는 기한에 맞추어 제출함."))
        self.assertNotIn("time", codes("2학기에는 모둠의 발표 순서를 정하는 역할까지 맡음."))


class FormatTest(unittest.TestCase):
    def test_special_marks_newlines_and_numbering(self):
        self.assertIn("format", codes("발표함!"))
        self.assertIn("format", codes("발표함.\n정리함."))
        self.assertIn("format", codes("1. 자료를 정리함."))

    def test_dates_and_plain_sentences_pass(self):
        text = "학급 부회장(2026.03.01.-2027.02.28.)으로 회의 안건을 정리하여 발표함. 급식 잔반 기록표를 요일별로 정리함."
        self.assertEqual(lint(text), [])

    def test_issue_reports_sentence_number_and_position(self):
        text = "회의 안건을 정리함. 협력의 중요성을 느낌."
        issue = next(i for i in lint(text) if i["code"] == "inner")
        self.assertEqual(issue["sentence"], 2)
        self.assertEqual(text[issue["start"]:issue["end"]], "느낌")


class CommandLineTest(unittest.TestCase):
    def run_main(self, data: str, *args: str) -> tuple[int, str]:
        out = io.StringIO()
        stdin = mock.Mock(buffer=io.BytesIO(data.encode("utf-8")))
        with mock.patch("sys.stdin", stdin), contextlib.redirect_stdout(out):
            code = main(list(args))
        return code, out.getvalue()

    def test_split_and_json(self):
        code, out = self.run_main("안건을 정리함.\n---\n협력의 가치를 배움.", "--split", "--json")
        self.assertEqual(code, 1)
        data = json.loads(out)
        self.assertEqual([entry["issues"] == [] for entry in data], [True, False])

    def test_clean_text_exits_zero_and_empty_exits_two(self):
        self.assertEqual(self.run_main("안건을 정리하여 발표함.")[0], 0)
        self.assertEqual(self.run_main("   ")[0], 2)


if __name__ == "__main__":
    unittest.main()


def test_fixing_one_s_own_solution_is_told_from_other_fixes():
    """2026-12-17 검토: "수정해", "수정된"을 놓치고, 발표 자료나 영상 자막을 고친 일까지 막았다."""
    import re
    from record_lint import SOLUTION_FIX
    for text in ("풀이를 수정해 제출함.", "수정된 풀이를 제출함.", "풀이를 스스로 점검하고 수정함."):
        assert re.search(SOLUTION_FIX, text), text
    for text in ("풀이 과정을 발표하고 안내 자료의 글씨 크기를 수정함.", "문제 풀이 영상의 자막을 수정함.", "풀이를 발표함\n포스터의 문구를 수정함"):
        assert not re.search(SOLUTION_FIX, text), text


def test_only_the_object_right_before_the_fix_counts():
    import re
    from record_lint import SOLUTION_FIX
    for text in ("계산 결과를 그래프로 나타내고 축의 간격을 수정함.", "낱말 뜻풀이를 쉬운 말로 수정하여 우리말 사전을 완성함.", "계산 결과에 따라 다리 모형의 설계를 수정함.",
                 "수학 문제 풀이를 친구에게 설명하고 보고서의 표현을 수정함.", "풀이 과정을 정리한 보고서를 동료의 의견을 반영하여 수정함.", "풀이를 발표하고 발표 자료를 보완함."):
        assert not re.search(SOLUTION_FIX, text), text
    for text in ("풀이를 스스로 점검하고 보완함.", "검산한 뒤 풀이 과정을 수정함.", "계산 과정을 다시 확인하고 수정하여 제출함."):
        assert re.search(SOLUTION_FIX, text), text

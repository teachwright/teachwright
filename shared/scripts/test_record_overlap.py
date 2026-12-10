"""record_overlap 시험. 예문은 모두 지어낸 문장이다."""

import contextlib
import io
import json
import unittest
from unittest import mock

from record_overlap import MIN_RUN, NEAR, NEAR_MIN, dice, main, overlap, _bigrams


def kinds(result: dict) -> list[str]:
    return [group["kind"] for group in result["groups"]]


class ThresholdTest(unittest.TestCase):
    def test_numbers_match_teachpod(self):
        self.assertEqual((MIN_RUN, NEAR, NEAR_MIN), (7, 0.72, 20))


class OverlapTest(unittest.TestCase):
    def test_same_sentence(self):
        result = overlap(["모둠 발표 자료를 표로 정리함.", "모둠 발표 자료를 표로 정리함."])
        self.assertIn("same", kinds(result))
        self.assertEqual(result["summary"]["same"], 1)

    def test_seven_words_in_a_row(self):
        a = "급식 잔반 기록을 요일별 표로 꼼꼼하게 나누어 정리하고 발표함."
        b = "학급 회의에서 급식 잔반 기록을 요일별 표로 꼼꼼하게 나누어 정리한 뒤 제안함."
        groups = [g for g in overlap([a, b], near_copy=False)["groups"] if g["kind"] == "similar"]
        self.assertEqual(len(groups), 1)
        self.assertEqual(len(groups[0]["phrase"].split()), 7)
        item = groups[0]["items"][0]
        self.assertEqual(a[item["start"]:item["end"]], groups[0]["phrase"])

    def test_six_words_are_not_enough(self):
        a = "급식 잔반 기록을 요일별 표로 정리하여 발표함."
        b = "도서관 대출 기록을 요일별 표로 정리하여 공유함."
        self.assertNotIn("similar", kinds(overlap([a, b], near_copy=False)))

    def test_near_copy_with_a_few_words_changed(self):
        a = "실험 결과를 그래프로 나타내고 변인 사이의 관계를 설명함."
        b = "실험 결과를 도표로 나타내고 변인 사이의 관계를 설명함."
        self.assertGreaterEqual(dice(_bigrams(a), _bigrams(b)), NEAR)
        self.assertIn("similar", kinds(overlap([a, b])))
        self.assertNotIn("similar", kinds(overlap([a, b], near_copy=False)))

    def test_ending_three_words(self):
        result = overlap(["안건을 모아 정리함. 친구들의 의견을 끝까지 경청하는 태도를 보임.",
                          "역할을 나누어 맡음. 발표 순서를 조율하며 경청하는 태도를 보임."], near_copy=False)
        self.assertIn("ending", kinds(result))

    def test_ignored_activity_name_and_dates_do_not_count(self):
        name = "우리 학교 급식 잔반 줄이기 캠페인 기획 회의"
        a = f"{name}(2026.06.05.)에서 홍보 문구를 만들어 게시함."
        b = f"{name}(2026.06.05.)에서 참여 학생 수를 세어 기록함."
        self.assertIn("similar", kinds(overlap([a, b], near_copy=False)))
        self.assertEqual(overlap([a, b], ignore=[name], near_copy=False)["groups"], [])

    def test_same_student_is_not_compared_with_itself(self):
        text = "모둠 발표 자료를 표로 정리함. 모둠 발표 자료를 표로 정리함."
        self.assertEqual(overlap([text, "다른 글을 씀."])["groups"], [])


class CommandLineTest(unittest.TestCase):
    def run_main(self, data: str, *args: str) -> tuple[int, str]:
        out = io.StringIO()
        stdin = mock.Mock(buffer=io.BytesIO(data.encode("utf-8")))
        with mock.patch("sys.stdin", stdin), contextlib.redirect_stdout(out):
            code = main(list(args))
        return code, out.getvalue()

    def test_split_text_input(self):
        code, out = self.run_main("안건을 표로 정리함.\n---\n안건을 표로 정리함.")
        self.assertEqual(code, 1)
        self.assertIn("글 1", out)
        self.assertIn("글 2", out)

    def test_json_input_with_ignore(self):
        payload = json.dumps({"texts": ["발표함.", "정리함."], "ignore": ["학급 회의"]}, ensure_ascii=False)
        code, out = self.run_main(payload, "--json")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["groups"], [])

    def test_needs_two_texts(self):
        self.assertEqual(self.run_main("하나뿐인 글.")[0], 2)


if __name__ == "__main__":
    unittest.main()

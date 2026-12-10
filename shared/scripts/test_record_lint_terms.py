"""record_lint 시험: 교과 내용 낱말 오탐 예외와, 예외가 금칙 탐지를 약하게 하지 않는지. 예문은 지어낸 문장이다."""

import time
import unittest

from record_lint import lint


def found(text: str) -> list[str]:
    return [f"{issue['code']}:{issue['word']}" for issue in lint(text) if issue["code"] in ("prohibited", "negative")]


class SubjectTermTest(unittest.TestCase):
    def test_subject_terms_are_not_flagged(self):
        for sentence in ("지각 변동으로 생긴 습곡을 조사함.", "별의 겉보기 등급과 절대 등급을 비교함.",
                         "질병과 병원체 단원에서 감염 경로를 정리함.", "시장 실패 사례를 분석함.",
                         "소설의 갈등 구조를 분석함.", "대학원 진학 경로를 탐색함.", "혼자서 실험을 설계함.",
                         "지각의 구성 성분을 표로 정리함.", "감염성 질병의 예방 방법을 발표함.", "병원균의 특징을 조사함.",
                         "정부 실패와 시장 실패를 비교함.", "인물 사이의 갈등 양상을 분석함.", "혼자서 자료를 분석함."):
            with self.subTest(sentence=sentence):
                self.assertEqual(found(sentence), [])

    def test_real_problems_are_still_flagged(self):
        for sentence, expected in (("지각을 자주 하던 습관을 고침.", "negative:지각"),
                                   ("모의고사 등급이 오름.", "prohibited:등급"),
                                   ("병원에 다녀와 결석함.", "prohibited:병원"),
                                   ("질병으로 결석이 잦았음.", "prohibited:질병"),
                                   ("첫 시도에서 실패를 겪음.", "negative:실패"),
                                   ("친구와 갈등을 겪은 뒤 화해함.", "negative:갈등"),
                                   ("학원에서 배운 풀이를 소개함.", "prohibited:학원"),
                                   ("쉬는 시간에 혼자 지냄.", "negative:혼자"),
                                   ("혼자서만 지내던 모습.", "negative:혼자")):
            with self.subTest(sentence=sentence):
                self.assertIn(expected, found(sentence))


class SpeedTest(unittest.TestCase):
    def test_many_sentences_with_issues_stay_fast(self):
        text = "부모님과 상의함. " * 8000
        start = time.perf_counter()
        issues = lint(text)
        self.assertLess(time.perf_counter() - start, 1.0)
        self.assertEqual(issues[-1]["sentence"], 8000)
        self.assertEqual([issue["sentence"] for issue in issues if issue["code"] == "prohibited"][:3], [1, 2, 3])


if __name__ == "__main__":
    unittest.main()

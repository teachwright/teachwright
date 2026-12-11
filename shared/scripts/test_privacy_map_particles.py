"""privacy_map 시험: 짧은 조사와 줄임말 조사의 낱말 경계 (2026-12-11, privacy-accuracy.md 개선 제안 1·2).

한 글자 조사(나·다·도·만·야·아)는 뒤가 한글이 아니거나 또 다른 조사일 때만 조사로 본다(하늘다람쥐는 낱말).
흔한 낱말 이름 뒤의 '같이'는 한 낱말(한결같이·하나같이)일 수 있어 바꾸지 않고 알린다.
줄임말 인(이는)·일(이를)은 받침 있는 이름 뒤에서, 다음 글자가 한글이 아닐 때만 조사로 본다.
이름은 모두 지어낸 이름이다."""

import unittest

from privacy_map import WJ, pseudonymize, restore, scan


def kinds(text: str, roster) -> list[str]:
    return [hit["type"] for hit in scan(text, roster)]


class ShortParticleTest(unittest.TestCase):
    ROSTER = [("김하늘", "학생A"), ("김철수", "학생B"), ("이한결", "학생C")]

    def test_short_particle_inside_a_word_is_not_replaced_but_flagged(self):
        for text in ("하늘다람쥐를 찾음.", "하늘도서관에 감.", "하늘나라 이야기", "하늘만큼 넓다", "하늘아래 첫 동네"):
            with self.subTest(text=text):
                self.assertEqual(pseudonymize(text, self.ROSTER), text)
                self.assertIn("unsure", kinds(text, self.ROSTER))

    def test_short_particle_before_space_or_another_particle_is_replaced(self):
        for text in ("철수나 영희가 발표함.", "철수도 왔다.", "철수만 남음.", "철수야, 이리 와.", "철수아!",
                     "철수다.", "철수만은 알았다.", "철수도", "하늘도 함께함."):
            with self.subTest(text=text):
                hidden = pseudonymize(text, self.ROSTER)
                self.assertNotIn("철수", hidden)
                self.assertNotIn("하늘", hidden)
                self.assertEqual(restore(hidden, self.ROSTER), text)

    def test_gachi_after_common_word_name_is_flagged_not_replaced(self):
        for text in ("한결같이 노력하는 모습이 좋다.", "한결같이"):
            with self.subTest(text=text):
                self.assertEqual(pseudonymize(text, self.ROSTER), text)
                self.assertIn("unsure", kinds(text, self.ROSTER))

    def test_gachi_after_ordinary_name_is_still_replaced(self):
        for text in ("철수같이 웃었다.", "철수같이"):
            with self.subTest(text=text):
                self.assertEqual(pseudonymize(text, self.ROSTER), text.replace("철수", f"학생B{WJ}"))


class ContractedParticleTest(unittest.TestCase):
    ROSTER = [("김하늘", "학생A"), ("박서윤", "학생B"), ("김철수", "학생C")]

    def test_in_and_il_after_final_consonant_are_replaced(self):
        for text, expected in (("하늘인 발표를 먼저 했다.", f"학생A{WJ}인 발표를 먼저 했다."),
                               ("서윤일 도와 주었다.", f"학생B{WJ}일 도와 주었다."),
                               ("하늘인, 서윤일.", f"학생A{WJ}인, 학생B{WJ}일.")):
            with self.subTest(text=text):
                hidden = pseudonymize(text, self.ROSTER)
                self.assertEqual(hidden, expected)
                self.assertEqual(restore(hidden, self.ROSTER), text)

    def test_in_and_il_followed_by_hangul_stay_and_are_flagged(self):
        for text in ("하늘일정을 정함.", "하늘인사를 나눔.", "서윤일기를 읽음."):
            with self.subTest(text=text):
                self.assertEqual(pseudonymize(text, self.ROSTER), text)
                self.assertIn("unsure", kinds(text, self.ROSTER))

    def test_in_and_il_after_open_syllable_are_not_contractions(self):
        # 받침 없는 이름 뒤의 '인'·'일'은 '이는'·'이를'의 줄임이 아니다 (철수는·철수를). 바꾸지 않고 알린다
        for text in ("철수인 사람", "철수일 수도"):
            with self.subTest(text=text):
                self.assertEqual(pseudonymize(text, self.ROSTER), text)
                self.assertIn("unsure", kinds(text, self.ROSTER))


if __name__ == "__main__":
    unittest.main()

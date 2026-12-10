"""privacy_map 시험: 두 글자 성, 부르는 이름, 낱말 경계, 되돌린 결과 알림, 큰 입력 속도. 이름은 모두 지어낸 이름이다."""

import time
import unittest

from privacy_map import (WJ, RosterError, load_roster, pseudonymize, restore, restore_counts, scan)


def kinds(text: str, roster) -> list[str]:
    return [hit["type"] for hit in scan(text, roster)]


class CompoundSurnameTest(unittest.TestCase):
    def test_two_letter_surnames_leave_the_given_name(self):
        for name, given in (("남궁민수", "민수"), ("제갈공명", "공명"), ("선우재덕", "재덕"), ("황보경진", "경진"),
                            ("독고영재", "영재"), ("사공정민", "정민"), ("서문탁준", "탁준"), ("동방지우", "지우")):
            roster = [(name, "학생B")]
            with self.subTest(name=name):
                hidden = pseudonymize(f"{given}가 발표함.", roster)
                self.assertEqual(hidden, f"학생B{WJ}가 발표함.")
                self.assertEqual(restore(hidden, roster), f"{given}가 발표함.")

    def test_three_letter_names_keep_one_letter_surname(self):
        roster = [("선우진", "학생C")]
        self.assertEqual(pseudonymize("우진이 발표함.", roster), f"학생C{WJ}이 발표함.")

    def test_called_name_column(self):
        roster = load_roster("이름,가명,부르는 이름\n독고준,학생A,준이\n김하늘,학생B\n")
        self.assertEqual(roster, [("독고준", "학생A", "준이"), ("김하늘", "학생B")])
        hidden = pseudonymize("준이가 정리하고 하늘이가 발표함. 독고준과 김하늘.", roster)
        self.assertEqual(hidden, f"학생A{WJ}가 정리하고 학생B{WJ}이가 발표함. 학생A과 학생B.")
        self.assertEqual(restore(hidden, roster), "준이가 정리하고 하늘이가 발표함. 독고준과 김하늘.")

    def test_called_name_must_be_two_letters(self):
        with self.assertRaises(RosterError) as caught:
            load_roster("독고준,학생A,준")
        self.assertNotIn("준", str(caught.exception))


class BoundaryTest(unittest.TestCase):
    ROSTER = [("김하늘", "학생A"), ("이보람", "학생C"), ("김전진", "학생D"), ("이수", "학생E")]

    def test_name_inside_a_longer_word_is_not_replaced(self):
        for text in ("하늘색 물감을 고름.", "전진함.", "학점을 이수함.", "앞으로 전진하는 모습."):
            with self.subTest(text=text):
                self.assertEqual(pseudonymize(text, self.ROSTER), text)

    def test_name_before_a_particle_or_mark_is_replaced(self):
        hidden = pseudonymize("하늘이는 발표함. 하늘에게 물음. 하늘, 이수가 정리함. 김하늘님.", self.ROSTER)
        self.assertEqual(hidden, f"학생A{WJ}이는 발표함. 학생A{WJ}에게 물음. 학생A{WJ}, 학생E가 정리함. 학생A님.")

    def test_check_flags_words_that_look_like_names(self):
        self.assertEqual(kinds("하늘색 물감을 고름.", self.ROSTER), ["unsure"])
        self.assertEqual(kinds("학점을 이수함.", self.ROSTER), ["unsure"])
        self.assertEqual(kinds("보람을 느낌.", self.ROSTER), ["common"])
        self.assertEqual(kinds("밤하늘을 관찰함.", self.ROSTER), [])

    def test_same_name_error_explains_what_to_do(self):
        with self.assertRaises(RosterError) as caught:
            load_roster("이보람,학생A\n이보람,학생B")
        self.assertIn("동명이인", str(caught.exception))
        self.assertNotIn("보람", str(caught.exception))


class RestoreCountTest(unittest.TestCase):
    ROSTER = [("김하늘", "학생A"), ("이보람", "학생B")]

    def test_counts_marked_unmarked_and_malformed(self):
        text = f"학생A가 발표함. 학생B{WJ}이가 정리함. 학생 A와 학생a, 학생Ｂ도 함께함. 학생C는 명단에 없음."
        self.assertEqual(restore_counts(text, self.ROSTER), {"marked": 1, "unmarked": 1, "malformed": 3})


class SpeedTest(unittest.TestCase):
    def test_long_runs_of_spaces_after_numbers_stay_fast(self):
        roster = [("김하늘", "학생A")]
        for text in ("123456" + " " * 20000 + "x", "010" + " " * 20000):
            start = time.perf_counter()
            scan(text, roster)
            self.assertLess(time.perf_counter() - start, 0.2)

    def test_rrn_with_spaces_is_still_masked(self):
        for number in ("080101-3123456", "080101 - 3123456", "0801013123456"):
            with self.subTest(number=number):
                self.assertEqual(kinds(f"주민번호 {number}", [("김하늘", "학생A")]), ["rrn"])


if __name__ == "__main__":
    unittest.main()

"""privacy_map 시험. 명단의 이름은 모두 지어낸 이름이다."""

import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from privacy_map import (AMBIGUOUS, WJ, RosterError, load_roster, main, pseudonymize, restore, scan)

ROSTER_TEXT = "이름,가명\n이보람,학생A\n김하늘,학생B\n"
ROSTER = [("이보람", "학생A"), ("김하늘", "학생B")]


class RosterTest(unittest.TestCase):
    def test_reads_header_comma_and_tab(self):
        self.assertEqual(load_roster(ROSTER_TEXT), ROSTER)
        self.assertEqual(load_roster("# 메모\n이보람\t학생A"), [("이보람", "학생A")])

    def test_errors_do_not_echo_names(self):
        for text in ("이보람,보람이", "이보람,학생A\n이보람,학생B", "이보람", ""):
            with self.subTest(text=text), self.assertRaises(RosterError) as caught:
                load_roster(text)
            self.assertNotIn("보람", str(caught.exception))


class PseudonymizeTest(unittest.TestCase):
    def test_full_and_short_names(self):
        hidden = pseudonymize("이보람이 발표함. 하늘이는 표를 정리함.", ROSTER)
        self.assertEqual(hidden, f"학생A이 발표함. 학생B{WJ}이는 표를 정리함.")
        self.assertNotIn("보람", hidden)
        self.assertNotIn("하늘", hidden)

    def test_short_name_inside_a_word_is_kept(self):
        self.assertEqual(pseudonymize("밤하늘을 관찰함.", ROSTER), "밤하늘을 관찰함.")

    def test_round_trip_keeps_a_short_name_short(self):
        text = "이보람이 발표함. 보람을 느낌. 김하늘과 함께 정리함."
        hidden = pseudonymize(text, ROSTER)
        self.assertEqual(restore(hidden, ROSTER), text)

    def test_shared_short_name_is_masked(self):
        roster = [("이보람", "학생A"), ("박보람", "학생B")]
        hidden = pseudonymize("보람이 발표함. 이보람과 박보람이 정리함.", roster)
        self.assertEqual(hidden, f"{AMBIGUOUS}이 발표함. 학생A과 학생B이 정리함.")

    def test_numbers_are_masked(self):
        hidden = pseudonymize("연락처 010-1234-5678, 학번 30215, 주민번호 080101-3123456", ROSTER)
        for mask in ("[전화번호 가림]", "[학번 가림]", "[주민번호 가림]"):
            self.assertIn(mask, hidden)
        self.assertEqual(scan(hidden, ROSTER), [])

    def test_plain_numbers_without_context_stay(self):
        self.assertEqual(pseudonymize("측정값 12345를 기록함.", ROSTER), "측정값 12345를 기록함.")

    def test_unknown_pseudonym_is_left_alone(self):
        self.assertEqual(restore("학생C와 학생AB가 발표함.", ROSTER), "학생C와 학생AB가 발표함.")


class CommandLineTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.dir = Path(self.folder.name)
        self.roster = self.dir / "명단.csv"
        self.roster.write_text(ROSTER_TEXT, encoding="utf-8")
        self.source = self.dir / "글.txt"
        self.source.write_text("이보람이 발표함.\n하늘이가 정리함.", encoding="utf-8")

    def tearDown(self):
        self.folder.cleanup()

    def run_main(self, *args: str) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = main(list(args))
        return code, out.getvalue()

    def test_check_reports_kinds_and_places_only(self):
        code, out = self.run_main("check", "--roster", str(self.roster), str(self.source))
        self.assertEqual(code, 1)
        self.assertIn("1줄 1칸", out)
        self.assertIn("2줄 1칸", out)
        self.assertNotIn("보람", out)
        self.assertNotIn("하늘", out)

    def test_hide_then_restore_through_files(self):
        hidden, back = self.dir / "가명.txt", self.dir / "되돌림.txt"
        code, out = self.run_main("hide", "--roster", str(self.roster), str(self.source), "-o", str(hidden))
        self.assertEqual(code, 0)
        self.assertNotIn("보람", out + hidden.read_text(encoding="utf-8"))
        code, out = self.run_main("restore", "--roster", str(self.roster), str(hidden), "-o", str(back))
        self.assertEqual(code, 0)
        self.assertNotIn("보람", out)
        self.assertEqual(back.read_text(encoding="utf-8"), self.source.read_text(encoding="utf-8"))

    def test_hide_to_screen_refuses_when_unsure_names_remain(self):
        self.source.write_text("이보람이 발표함.\n밤하늘색 하늘색 물감을 고름.", encoding="utf-8")
        code, out = self.run_main("hide", "--roster", str(self.roster), str(self.source))
        self.assertEqual(code, 1)
        self.assertNotIn("물감", out)
        self.assertNotIn("하늘", out)
        self.assertIn("-o", out)

    def test_hide_to_screen_prints_when_nothing_is_unsure(self):
        code, out = self.run_main("hide", "--roster", str(self.roster), str(self.source))
        self.assertEqual(code, 0)
        self.assertIn("발표함", out)
        self.assertNotIn("보람", out)

    def test_restore_refuses_to_print_names(self):
        code, out = self.run_main("restore", "--roster", str(self.roster), str(self.source))
        self.assertEqual(code, 2)
        self.assertNotIn("보람", out)

    def test_output_must_not_overwrite_inputs(self):
        code, _ = self.run_main("hide", "--roster", str(self.roster), str(self.source), "-o", str(self.roster))
        self.assertEqual(code, 2)
        self.assertEqual(self.roster.read_text(encoding="utf-8"), ROSTER_TEXT)

    def test_bad_roster_exits_two(self):
        self.roster.write_text("이보람,보람", encoding="utf-8")
        code, out = self.run_main("check", "--roster", str(self.roster), str(self.source))
        self.assertEqual(code, 2)
        self.assertNotIn("보람", out)


if __name__ == "__main__":
    unittest.main()

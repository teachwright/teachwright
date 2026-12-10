import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import import_curriculum as ic
from import_curriculum import (build_outputs, differences, file_name, group_standards, main, render_core_ideas,
                               render_standards, render_subject, write_outputs)


def standard(code, subject="과학", group="과학", level="middle", area="과학과 사회", explanation=None, **extra):
    return {"id": code, "type": "standard", "code": code, "statement": f"{code} 문장", "explanation": explanation,
            "schoolLevel": level, "gradeGroup": "중1-3", "subjectGroup": group, "subject": subject,
            "category": "공통", "area": area, **extra}


ITEMS = [
    standard("[9과01-01]", explanation="해설 문장"),
    standard("[9과02-01]", area="물질의 구성"),
    standard("[10공국1-01-01]", subject="공통국어1, 공통국어2", group="국어", level="high", area="듣기⋅말하기",
             gradeGroup="고공통"),
]


def idea(number, title, domain=None, page=None, book="별책9", slug="science"):
    return {"id": f"ci:{slug}:{number:03d}", "type": "coreIdea", "statement": f"문장 {number}", "subjectTitle": title,
            "domain": domain, "subjectIds": [], "curriculumVersion": "2022",
            "source": {"book": book, "document": None, "page": page, "file": f"core-ideas/{slug}.md"},
            "origin": "official", "reviewed": False}


HEADERS = {"science": ["# 2022 개정 핵심 아이디어 / 과학과 교육과정", "", "- 출처: 교육부 고시 제2022-33호 [별책 9] 과학."]}


def write_data(folder: Path, items=ITEMS, ideas=None, headers=None) -> Path:
    (folder / "markdown").mkdir(parents=True, exist_ok=True)
    (folder / "standards.json").write_text(json.dumps({"kind": "standards", "items": items}), encoding="utf-8")
    ideas = [idea(1, "과학 (공통 교육과정)", "물질")] if ideas is None else ideas
    (folder / "core-ideas.json").write_text(json.dumps({"kind": "coreIdeas", "items": ideas}), encoding="utf-8")
    (folder / "markdown/core-ideas-headers.json").write_text(json.dumps(HEADERS if headers is None else headers),
                                                             encoding="utf-8")
    return folder


class StandardsMarkdownTest(unittest.TestCase):
    def test_file_name_is_ascii_number(self):
        # claude.ai 스킬 업로드가 한글·괄호·+ 가 든 경로를 "invalid characters"로 거부했다
        self.assertEqual(file_name("elementary", 1), "e001.md")
        self.assertEqual(file_name("high", 226), "h226.md")

    def test_subject_page_groups_by_area_and_keeps_text_verbatim(self):
        page = render_subject("middle", "과학", "과학", group_standards(ITEMS)[("middle", "과학", "과학")])
        self.assertIn("## 과학과 사회", page)
        self.assertIn("| [9과01-01] | [9과01-01] 문장 |", page)
        self.assertIn("- **[9과01-01]** 해설 문장", page)
        self.assertLess(page.index("## 과학과 사회"), page.index("## 물질의 구성"))

    def test_missing_area_is_labelled(self):
        page = render_subject("middle", "과학", "과학", [standard("[9과01-01]", area=None)])
        self.assertIn("## 영역 없음", page)

    def test_index_lists_files_per_level(self):
        index = render_standards(ITEMS)["2022/INDEX.md"]
        self.assertIn("| 과학 | 과학 | middle/m001.md | 2 |", index)
        self.assertIn("| 국어 | 공통국어1, 공통국어2 | high/h001.md | 1 |", index)

    def _four_subjects(self) -> dict[str, str]:
        rows = [standard(f"[10x{i}]", subject=name, group="국어", level="high") for i, name in enumerate("가나다")]
        rows.append(standard("[10y]", subject="라", group="수학", level="high"))
        return render_standards(rows)

    def test_same_group_subjects_share_a_file_up_to_the_size_limit(self):
        # claude.ai 스킬은 파일 200개까지만 받는다. 교과군 안의 과목을 크기 상한까지 한 파일에 담는다
        outputs = self._four_subjects()
        self.assertEqual(sorted(outputs), ["2022/INDEX.md", "2022/high/h001.md", "2022/high/h002.md"])
        for subject in "가나다":
            self.assertIn(f"# 2022 개정 / 고등학교 / 국어 / {subject}", outputs["2022/high/h001.md"])
        self.assertIn("| 수학 | 라 | high/h002.md | 1 |", outputs["2022/INDEX.md"])  # 교과군이 다르면 새 파일

    def test_a_full_file_starts_a_new_one(self):
        with mock.patch("import_curriculum.MAX_FILE_BYTES", 10):
            outputs = self._four_subjects()
        self.assertEqual(len(outputs), 5)  # 한 과목은 상한보다 커도 쪼개지 않는다
        self.assertIn("| 국어 | 다 | high/h003.md | 1 |", outputs["2022/INDEX.md"])

    def test_pipes_and_newlines_in_cells_do_not_break_tables(self):
        row = {**standard("[9과01-01]", subject="과|학"), "statement": "가 | 나\n다음 줄"}
        outputs = render_standards([row])
        self.assertIn("| [9과01-01] | 가 \\| 나 다음 줄 |", outputs["2022/middle/m001.md"])
        self.assertIn("| 과학 | 과\\|학 | middle/m001.md | 1 |", outputs["2022/INDEX.md"])

    def test_all_paths_are_ascii(self):
        outputs = render_standards([standard("[9과01-01]", group="..", subject="기술·가정(중학교_공통)")])
        self.assertTrue(all(path.isascii() for path in outputs), list(outputs))

    def test_bad_items_are_rejected(self):
        for key, value in (("statement", None), ("subject", 3), ("explanation", 5), ("schoolLevel", "직업")):
            with self.assertRaises(ValueError, msg=key):
                render_standards([{**ITEMS[0], key: value}])
        with self.assertRaises(ValueError):
            render_standards([])


class CoreIdeasMarkdownTest(unittest.TestCase):
    def render(self, ideas):
        return render_core_ideas(ideas, HEADERS)["core-ideas/science.md"]

    def test_domains_get_page_and_blank_lines(self):
        text = self.render([idea(1, "과학 (공통 교육과정)", "운동", 6), idea(2, "과학 (공통 교육과정)", "운동", 6),
                            idea(3, "과학 (공통 교육과정)", "물질")])
        self.assertEqual(text, "\n".join([*HEADERS["science"], "", "## 과학 (공통 교육과정)", "",
                                          "### 운동 (원문 6쪽)", "", "- 문장 1", "- 문장 2", "",
                                          "### 물질", "", "- 문장 3", ""]))

    def test_subject_without_domains_gets_page_and_book_line(self):
        text = self.render([idea(1, "통합과학1", page=76), idea(2, "물리학 실험", page=139, book="별책20"),
                            idea(3, "과학과제", book="별책20")])
        self.assertIn("## 통합과학1\n\n(원문 76쪽)\n\n- 문장 1\n", text)
        self.assertIn("## 물리학 실험\n\n(원문 139쪽, 별책 20)\n\n- 문장 2\n", text)
        self.assertIn("## 과학과제\n\n(별책 20)\n\n- 문장 3\n", text)

    def test_other_book_with_domains_puts_book_under_subject(self):
        text = self.render([idea(1, "정보과학", "프로그래밍", 127, book="별책20")])
        self.assertIn("## 정보과학\n\n(별책 20)\n\n### 프로그래밍 (원문 127쪽)\n\n- 문장 1\n", text)

    def test_headers_and_files_must_match(self):
        with self.assertRaises(ValueError):
            render_core_ideas([idea(1, "과학", slug="math")], HEADERS)
        with self.assertRaises(ValueError):
            render_core_ideas([idea(1, "과학")], {"science": ["# 제목", "- 출처: 별책 번호 없음"]})
        with self.assertRaises(ValueError):
            render_core_ideas([{**idea(1, "과학"), "source": {"file": "../x.md"}}], HEADERS)


class RepositoryTest(unittest.TestCase):
    def test_markdown_in_repo_matches_json_source(self):
        # data/kr/2022 JSON 이 유일한 원천이다. md 를 손으로 고쳤거나 JSON 만 고치고 다시 만들지 않으면 실패한다
        outputs = build_outputs()
        self.assertEqual(differences(outputs, ic.DEFAULT_ROOT), [],
                         "JSON 원천과 md 가 다릅니다. `python tools/import_curriculum.py` 로 다시 만드세요.")
        self.assertEqual(sum(path.startswith("2022/") and path != "2022/INDEX.md" for path in outputs), 66)
        self.assertEqual(sum(path.startswith("core-ideas/") for path in outputs), 17)


class WriteAndMainTest(unittest.TestCase):
    def call_main(self, args):
        out = io.StringIO()
        out.reconfigure = lambda **kwargs: None
        with contextlib.redirect_stdout(out):
            code = main(args)
        return code, out.getvalue()

    def test_write_then_check_and_detect_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            data, root = write_data(Path(tmp) / "data"), Path(tmp) / "curriculum"
            (root / "2022/middle").mkdir(parents=True)
            (root / "2022/middle/m012.md").write_text("지난번 결과", encoding="utf-8")
            (root / "2022/middle/notes.txt").write_text("손으로 쓴 메모", encoding="utf-8")
            code, out = self.call_main(["--data", str(data), "--root", str(root)])
            self.assertEqual((code, "완료" in out), (0, True))
            self.assertFalse((root / "2022/middle/m012.md").exists())
            self.assertTrue((root / "2022/middle/notes.txt").exists())
            self.assertNotIn(b"\r\n", (root / "core-ideas/science.md").read_bytes())
            self.assertEqual(self.call_main(["--data", str(data), "--root", str(root), "--check"])[0], 0)

            (root / "2022/middle/m001.md").write_text("손으로 고침", encoding="utf-8")
            (root / "core-ideas/old.md").write_text("옛 파일", encoding="utf-8")
            code, out = self.call_main(["--data", str(data), "--root", str(root), "--check"])
            self.assertEqual(code, 1)
            self.assertIn("2022/middle/m001.md", out)
            self.assertIn("core-ideas/old.md (남은 옛 파일)", out)

    def test_input_errors_are_reported_in_korean(self):
        with tempfile.TemporaryDirectory() as tmp:
            cases = {"없는 폴더": Path(tmp) / "none",
                     "나쁜 항목": write_data(Path(tmp) / "a", items=[{**ITEMS[0], "statement": None}]),
                     "나쁜 머리말": write_data(Path(tmp) / "b", headers=["목록"])}
            (Path(tmp) / "c").mkdir()
            cases["나쁜 모음"] = write_data(Path(tmp) / "c")
            (cases["나쁜 모음"] / "standards.json").write_text('{"kind": "subjects", "items": []}', encoding="utf-8")
            for name, data in cases.items():
                code, out = self.call_main(["--data", str(data), "--root", str(Path(tmp) / "out")])
                self.assertEqual(code, 1, name)
                self.assertIn("입력 오류", out, name)

    def test_items_must_be_objects(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = write_data(Path(tmp), items=["문자열"])
            self.assertEqual(self.call_main(["--data", str(data), "--check"])[0], 1)

    def test_unknown_option_returns_usage_code(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(self.call_main(["--없는옵션"])[0], 2)

    def test_write_outputs_creates_folders(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_outputs({"2022/high/h001.md": "가\n"}, Path(tmp))
            self.assertEqual((Path(tmp) / "2022/high/h001.md").read_bytes(), "가\n".encode("utf-8"))


if __name__ == "__main__":
    unittest.main()

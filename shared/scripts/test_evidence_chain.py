"""evidence_chain 시험: 한 단원 문서 묶음의 성취기준 코드 사슬 점검과 A4 한 장 보고서(hwpx).

예시 문서는 모두 가명(○○중학교, 학생A)이고 성취기준 문장만 2022 개정 데이터에서 온다.
"""

import io
import json
import tempfile
import unittest
import zipfile
from contextlib import redirect_stdout
from pathlib import Path
from xml.etree import ElementTree

from evidence_chain import STAGES, check_chain, main
from evidence_chain_report import MAX_ROWS, report_spec, write_report
from evidence_chain_scan import DataError, find_codes, load_catalog, read_lines
from make_hwpx import build_hwpx, validate_package

DATA = Path(__file__).resolve().parents[2] / "data" / "kr" / "2022"
CATALOG = load_catalog(DATA)

DESIGN = """○○중학교 2학년 과학 단원 설계 (힘의 작용)
[9과05-01] 힘을 화살표로 나타내고 힘의 평형 조건을 설명한다.
[9과05-02] 중력, 탄성력, 마찰력, 부력의 특징을 설명한다.
"""
RUBRIC = """채점 기준표
[9과05-01] 상: 힘의 평형 조건을 정확히 설명함
[9과05-02] 상: 네 힘의 크기와 방향을 설명함
"""
ITEMS = """문항정보표
1번 [9과05-01] 힘의 평형
2번 [9과05-02] 마찰력
"""
RECORD = "학생A는 마찰력과 부력의 방향을 실험으로 비교하고 중력과 탄성력의 크기 차이를 설명함. 힘의 평형을 화살표로 나타내어 발표함."


def write(folder: Path, name: str, text: str) -> Path:
    path = folder / name
    path.write_text(text, encoding="utf-8")
    return path


def hwpx_from_lines(folder: Path, name: str, lines: list[str], table: list[list[str]] | None = None) -> Path:
    blocks: list[dict] = [{"type": "paragraph", "text": line} for line in lines if line]
    if table:
        blocks.append({"type": "table", "header": table[0], "rows": table[1:]})
    path = folder / name
    build_hwpx({"blocks": blocks}, path)
    return path


class FindCodesTest(unittest.TestCase):
    """code-scan.ts 와 같은 규칙인지 본다 (두 벌이 어긋나지 않게 같은 예를 쓴다)."""

    def codes(self, text: str) -> list[str]:
        return [hit.code for hit in find_codes(text.splitlines(), CATALOG)]

    def test_square_bracket_with_inner_spaces_and_full_width(self):
        self.assertEqual(self.codes("[ 9과 05-01 ] 그리고 ［９과０５－０２］"), ["[9과05-01]", "[9과05-02]"])

    def test_bare_code_in_data_is_found(self):
        self.assertEqual(self.codes("성취기준 9과05-03 을 다룸"), ["[9과05-03]"])

    def test_schedule_and_page_numbers_are_not_codes(self):
        self.assertEqual(self.codes("기간(12월 01-05), (2쪽 01-02), 10과01-02쪽"), [])

    def test_unknown_square_bracket_code_is_kept_as_unknown(self):
        hits = find_codes(["[9과99-01] 없는 성취기준"], CATALOG)
        self.assertEqual([(hit.code, hit.known) for hit in hits], [("[9과99-01]", False)])

    def test_line_numbers_start_at_one(self):
        hits = find_codes(["제목", "", "[9과05-01]"], CATALOG)
        self.assertEqual(hits[0].line, 3)

    def test_only_ascii_digits_make_codes(self):
        # JS 의 \d 는 0-9 만이다. 아랍 숫자 등은 코드로 보지 않는다
        self.assertEqual(self.codes("[٩과05-01]"), [])
        self.assertEqual(self.codes("[9과05-01٣]"), ["[9과05-01]"])

    def test_bare_2015_prefix_is_kept_but_spaced_unknown_is_not(self):
        self.assertEqual(self.codes("9독01-01 그리고 9독 01-02"), ["[9독01-01]"])


class ReadLinesTest(unittest.TestCase):
    def test_reads_hwpx_paragraphs_and_table_cells_once(self):
        with tempfile.TemporaryDirectory() as folder:
            path = hwpx_from_lines(Path(folder), "설계.hwpx", ["단원 설계"],
                                   [["코드", "내용"], ["[9과05-01]", "힘의 평형"]])
            lines = read_lines(path)
        self.assertIn("단원 설계", lines)
        self.assertEqual(sum("[9과05-01]" in line for line in lines), 1)

    def test_tab_and_line_break_in_hwpx_paragraph_do_not_glue_codes(self):
        with tempfile.TemporaryDirectory() as folder:
            path = hwpx_from_lines(Path(folder), "설계.hwpx", ["힘의 평형\n9과05-02 마찰력"])
            lines = read_lines(path)
        self.assertEqual([hit.code for hit in find_codes(lines, CATALOG)], ["[9과05-02]"])

    def test_hwpx_tab_element_becomes_space(self):
        from evidence_chain_scan import _paragraph_text
        xml = ('<hp:p xmlns:hp="urn:hp"><hp:run><hp:t>성취기준<hp:tab/>9과05-01'
               '<hp:lineBreak/>문항 1<hp:tab/>9과05-03</hp:t></hp:run></hp:p>')
        text = _paragraph_text(ElementTree.fromstring(xml))
        self.assertEqual([hit.code for hit in find_codes([text], CATALOG)], ["[9과05-01]", "[9과05-03]"])

    def test_text_lines_split_only_on_newlines(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "a.txt"
            path.write_bytes("첫\x0c줄\r\n둘째\r셋째".encode("utf-8"))
            self.assertEqual(read_lines(path), ["첫\x0c줄", "둘째", "셋째"])

    def test_bad_xml_encoding_is_a_data_error(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "x.hwpx"
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("mimetype", "application/hwp+zip")
                archive.writestr("Contents/section0.xml", '<?xml version="1.0" encoding="bogus"?><a/>')
            with self.assertRaises(DataError):
                read_lines(path)

    def test_reads_text_with_bom(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "세특.txt"
            path.write_bytes("﻿첫 줄\n둘째 줄".encode("utf-8"))
            self.assertEqual(read_lines(path), ["첫 줄", "둘째 줄"])

    def test_refuses_unknown_extension(self):
        with tempfile.TemporaryDirectory() as folder:
            path = write(Path(folder), "표.xlsx", "x")
            with self.assertRaises(DataError):
                read_lines(path)

    def test_refuses_broken_hwpx(self):
        with tempfile.TemporaryDirectory() as folder:
            path = write(Path(folder), "깨진.hwpx", "zip 아님")
            with self.assertRaises(DataError):
                read_lines(path)


def stages(**texts: str) -> dict[str, list[str]]:
    return {key: text.splitlines() for key, text in texts.items()}


def kinds(result: dict) -> list[tuple[str, str | None]]:
    return [(finding["kind"], finding.get("code")) for finding in result["findings"]]


class CheckChainTest(unittest.TestCase):
    def test_complete_chain_links_record_by_words(self):
        result = check_chain(stages(design=DESIGN, rubric=RUBRIC, items=ITEMS, record=RECORD), CATALOG, "middle")
        rows = {row["code"]: row for row in result["rows"]}
        self.assertEqual(list(rows), ["[9과05-01]", "[9과05-02]"])
        self.assertEqual(rows["[9과05-01]"]["cells"]["design"]["status"], "code")
        self.assertEqual(rows["[9과05-01]"]["cells"]["design"]["lines"], [2])
        record = rows["[9과05-02]"]["cells"]["record"]
        self.assertEqual(record["status"], "words")
        self.assertTrue({"중력", "마찰력"} <= set(record["words"]))
        self.assertEqual(kinds(result), [("record_without_code", None)])
        self.assertEqual(result["summary"]["errors"], 0)

    def test_broken_chain_names_the_stage(self):
        items = "문항정보표\n1번 [9과05-01] 힘의 평형\n"
        result = check_chain(stages(design=DESIGN, rubric=RUBRIC, items=items), CATALOG, "middle")
        broken = [f for f in result["findings"] if f["kind"] == "broken_chain"]
        self.assertEqual([(f["code"], f["stage"]) for f in broken], [("[9과05-02]", "items")])
        self.assertEqual(broken[0]["severity"], "error")
        self.assertIn("문항", broken[0]["message"])
        self.assertEqual(result["rows"][1]["cells"]["items"]["status"], "missing")

    def test_unknown_code_has_no_source_and_line(self):
        rubric = RUBRIC + "[9과99-01] 상: 없는 기준\n"
        result = check_chain(stages(design=DESIGN, rubric=rubric), CATALOG, "middle")
        unknown = [f for f in result["findings"] if f["kind"] == "unknown_code"]
        self.assertEqual(len(unknown), 1)
        self.assertEqual(unknown[0]["code"], "[9과99-01]")
        self.assertEqual(unknown[0]["severity"], "error")
        self.assertIn("루브릭 4줄", unknown[0]["message"])
        row = next(row for row in result["rows"] if row["code"] == "[9과99-01]")
        self.assertIsNone(row["source"])
        # 없는 코드는 끊김·덧붙은 코드로 두 번 세지 않는다
        self.assertEqual([kind for kind, code in kinds(result) if code == "[9과99-01]"], ["unknown_code"])

    def test_unknown_code_with_2015_prefix_says_so(self):
        result = check_chain(stages(design="[9독01-01] 옛 코드\n" + DESIGN), CATALOG, None)
        unknown = next(f for f in result["findings"] if f["kind"] == "unknown_code")
        self.assertIn("2015", unknown["message"])

    def test_extra_code_only_in_later_stage(self):
        items = ITEMS + "3번 [9과05-03] 알짜힘\n"
        result = check_chain(stages(design=DESIGN, items=items), CATALOG, "middle")
        self.assertIn(("extra_code", "[9과05-03]"), kinds(result))
        row = next(row for row in result["rows"] if row["code"] == "[9과05-03]")
        self.assertEqual(row["cells"]["design"]["status"], "missing")

    def test_school_level_mix_against_given_level(self):
        design = DESIGN + "[4과01-01] 초등 코드\n"
        result = check_chain(stages(design=design), CATALOG, "middle")
        mixed = [f for f in result["findings"] if f["kind"] == "school_level_mix"]
        self.assertEqual([f["code"] for f in mixed], ["[4과01-01]"])
        self.assertIn("초등학교", mixed[0]["message"])
        self.assertIn("중학교", mixed[0]["message"])

    def test_school_level_mix_against_majority_when_not_given(self):
        design = DESIGN + "[10통과1-01-01] 고등 코드\n"
        result = check_chain(stages(design=design), CATALOG, None)
        mixed = [f["code"] for f in result["findings"] if f["kind"] == "school_level_mix"]
        self.assertEqual(mixed, ["[10통과1-01-01]"])

    def test_record_without_code_or_words_is_broken(self):
        record = "학생A는 모둠 활동에 성실히 참여함."
        result = check_chain(stages(design=DESIGN, record=record), CATALOG, "middle")
        broken = {(f["code"], f["stage"]) for f in result["findings"] if f["kind"] == "broken_chain"}
        self.assertEqual(broken, {("[9과05-01]", "record"), ("[9과05-02]", "record")})
        self.assertIn(("record_without_code", None), kinds(result))

    def test_record_with_code_is_a_code_link(self):
        record = "[9과05-01] 학생A는 힘의 평형을 설명함.\n[9과05-02] 마찰력을 조사함."
        result = check_chain(stages(design=DESIGN, record=record), CATALOG, "middle")
        statuses = [row["cells"]["record"]["status"] for row in result["rows"]]
        self.assertEqual(statuses, ["code", "code"])
        self.assertNotIn(("record_without_code", None), kinds(result))

    def test_stage_not_given_is_marked_absent(self):
        result = check_chain(stages(design=DESIGN), CATALOG, "middle")
        self.assertEqual(result["rows"][0]["cells"]["rubric"]["status"], "absent")
        self.assertEqual(result["stages"], ["design"])

    def test_base_is_first_given_stage(self):
        result = check_chain(stages(rubric=RUBRIC, items="1번 [9과05-01]\n"), CATALOG, "middle")
        self.assertEqual(result["base"], "rubric")
        self.assertIn(("broken_chain", "[9과05-02]"), kinds(result))

    def test_sources_cite_the_notice_and_book(self):
        result = check_chain(stages(design=DESIGN), CATALOG, "middle")
        self.assertEqual(result["rows"][0]["source"], "[별책9] 과학과 교육과정")
        self.assertTrue(any("2022-33" in notice for notice in result["notices"]))

    def test_high_school_code_gets_level_source(self):
        result = check_chain(stages(design="[10한사1-01-01] 고대 국가\n"), CATALOG, "high")
        self.assertIn("성취수준", result["rows"][0]["level_source"])

    def test_findings_are_sorted_errors_first_and_deterministic(self):
        design = DESIGN + "[4과01-01] 초등\n[9과99-01] 없음\n"
        texts = stages(design=design, items="1번 [9과05-01]\n", record="모둠 활동 참여")
        first = check_chain(texts, CATALOG, "middle")
        second = check_chain(texts, CATALOG, "middle")
        self.assertEqual(first, second)
        order = {"error": 0, "warn": 1, "info": 2}
        severities = [order[f["severity"]] for f in first["findings"]]
        self.assertEqual(severities, sorted(severities))

    def test_no_code_in_base_stage_is_an_error_not_a_pass(self):
        result = check_chain(stages(design="단원 설계: 힘의 작용", rubric="채점 기준표", record="모둠 활동 참여"),
                             CATALOG, "middle")
        self.assertEqual(kinds(result), [("no_base_codes", None)])
        self.assertEqual(result["summary"]["errors"], 1)
        spec = json.dumps(report_spec(result, {}), ensure_ascii=False)
        self.assertNotIn("끊긴 곳이 없습니다", spec)

    def test_same_unknown_code_in_two_spellings_is_one_row(self):
        result = check_chain(stages(design="[9과05-01]\n[9과99-01]", rubric="[9과05-01]\n[9과99–01]"), CATALOG, None)
        self.assertEqual(len(result["rows"]), 2)
        self.assertEqual(kinds(result), [("unknown_code", "[9과99-01]")])

    def test_code_shared_by_two_subjects_cites_both(self):
        result = check_chain(stages(design="[12심독01-01]"), CATALOG, "high")
        row = result["rows"][0]
        self.assertIn("별책14", row["source"])
        self.assertIn("별책16", row["source"])

    def test_reference_level_comes_from_base_stage(self):
        result = check_chain(stages(design="[9과05-01]", items="[4과01-01]\n[4과01-02]\n[9과05-01]"), CATALOG, None)
        self.assertEqual(result["school_level"], "middle")
        mixed = [f["code"] for f in result["findings"] if f["kind"] == "school_level_mix"]
        self.assertEqual(mixed, ["[4과01-01]", "[4과01-02]"])

    def test_reference_level_ignores_unknown_codes(self):
        result = check_chain(stages(design="[9과05-01]\n[4과99-01]\n[4과99-02]"), CATALOG, None)
        self.assertEqual(result["school_level"], "middle")

    def test_common_words_alone_do_not_link_record(self):
        record = "모둠 활동 과정에서 자신의 역할에 따라 문제를 해결하는 방법을 찾고 성실히 참여함."
        result = check_chain(stages(design="[9과01-01]", record=record), CATALOG, "middle")
        self.assertEqual(result["rows"][0]["cells"]["record"]["status"], "missing")

    def test_record_links_by_noun_and_verb_stem(self):
        result = check_chain(stages(design="[9과05-03]", record="알짜힘이 0이 아닌 경우를 조사하여 분류함."),
                             CATALOG, "middle")
        cell = result["rows"][0]["cells"]["record"]
        self.assertEqual(cell["status"], "words")
        self.assertIn("알짜힘", cell["words"])

    def test_two_syllable_words_keep_their_last_syllable(self):
        from evidence_chain import statement_words
        self.assertEqual(statement_words("온도와 국가 평가 진로"), ["온도", "국가", "평가", "진로"])

    def test_needs_at_least_one_stage(self):
        with self.assertRaises(ValueError):
            check_chain({}, CATALOG, None)


def section_root(path: Path) -> ElementTree.Element:
    with zipfile.ZipFile(path) as archive:
        return ElementTree.fromstring(archive.read("Contents/section0.xml"))


class ReportTest(unittest.TestCase):
    def build(self, result: dict) -> Path:
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        path = folder / "근거사슬.hwpx"
        write_report(result, path, {key: f"{key}.hwpx" for key in result["stages"]})
        return path

    def test_report_is_an_openable_hwpx_package(self):
        result = check_chain(stages(design=DESIGN, rubric=RUBRIC, items="1번 [9과05-01]\n", record=RECORD),
                             CATALOG, "middle")
        path = self.build(result)
        with zipfile.ZipFile(path) as archive:
            first = archive.infolist()[0]
            self.assertEqual(first.filename, "mimetype")
            self.assertEqual(first.compress_type, zipfile.ZIP_STORED)
            self.assertEqual(archive.read("mimetype"), b"application/hwp+zip")
        self.assertEqual(validate_package(path), [])
        text = "".join(section_root(path).itertext())
        for expected in ("[9과05-01]", "단원 설계", "루브릭", "문항", "세특", "●", "✕", "△", "별책9", "교사"):
            self.assertIn(expected, text)

    def test_report_has_one_code_table_and_no_page_break(self):
        result = check_chain(stages(design=DESIGN, rubric=RUBRIC), CATALOG, "middle")
        spec = report_spec(result, {})
        tables = [block for block in spec["blocks"] if block["type"] == "table"]
        self.assertEqual(len(tables), 1)
        self.assertNotIn("page_break", [block["type"] for block in spec["blocks"]])
        self.assertEqual(spec.get("orientation", "portrait"), "portrait")

    def test_many_codes_are_cut_to_fit_one_page(self):
        design = "\n".join(f"[9과{area:02d}-0{number}]" for area in range(1, 6) for number in range(1, 4))
        result = check_chain(stages(design=design), CATALOG, None)
        self.assertGreater(len(result["rows"]), MAX_ROWS)
        spec = report_spec(result, {})
        table = next(block for block in spec["blocks"] if block["type"] == "table")
        self.assertEqual(len(table["rows"]), MAX_ROWS)
        self.assertIn(f"외 {len(result['rows']) - MAX_ROWS}개", json.dumps(spec, ensure_ascii=False))

    def crowded(self) -> dict:
        codes = [f"[9과{area:02d}-0{number}]" for area in range(1, 6) for number in range(1, 4)]
        design = "\n".join(codes + ["[4과01-01] 초등", "[9과99-01] 없음"])
        return check_chain(stages(design=design, rubric=codes[0], record="모둠 활동 참여"), CATALOG, "middle")

    def test_crowded_report_keeps_every_kind_of_finding(self):
        spec = json.dumps(report_spec(self.crowded(), {}), ensure_ascii=False)
        for expected in ("[경고] [4과01-01] 학교급이 섞임", "[오류] [9과99-01]", "[정보] 세특에 코드가 없어"):
            self.assertIn(expected, spec)

    def test_crowded_table_keeps_problem_codes(self):
        table = next(b for b in report_spec(self.crowded(), {})["blocks"] if b["type"] == "table")
        shown = [row[0]["text"] for row in table["rows"]]
        self.assertEqual(len(shown), MAX_ROWS)
        self.assertIn("[4과01-01]", shown)
        self.assertIn("[9과99-01]", shown)
        self.assertEqual(shown[0], "[9과01-01]")

    def test_broken_stages_of_one_code_are_one_line(self):
        result = check_chain(stages(design=DESIGN, rubric="[9과05-01]", record="모둠 활동 참여"), CATALOG, "middle")
        spec = json.dumps(report_spec(result, {}), ensure_ascii=False)
        self.assertIn("[9과05-02] 단원 설계에 있으나 루브릭·세특에서 끊김", spec)

    def test_notice_number_is_not_warned_as_a_date(self):
        result = check_chain(stages(design=DESIGN), CATALOG, "middle")
        self.assertTrue(any("2024-3" in notice for notice in result["notices"]))
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.assertEqual(write_report(result, folder / "r.hwpx", {}), [])

    def test_report_does_not_copy_record_sentences(self):
        result = check_chain(stages(design=DESIGN, record=RECORD), CATALOG, "middle")
        text = "".join(section_root(self.build(result)).itertext())
        self.assertNotIn("실험으로 비교하고", text)


class MainTest(unittest.TestCase):
    def run_main(self, args: list[str]) -> tuple[int, str]:
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            code = main(args)
        return code, buffer.getvalue()

    def test_command_writes_report_and_json(self):
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            design = hwpx_from_lines(folder, "설계.hwpx", DESIGN.splitlines())
            items = write(folder, "문항.txt", "1번 [9과05-01]\n")
            record = write(folder, "세특.txt", RECORD)
            out, data = folder / "보고서.hwpx", folder / "결과.json"
            code, printed = self.run_main(["--design", str(design), "--items", str(items), "--record", str(record),
                                           "--school-level", "middle", "--data", str(DATA),
                                           "-o", str(out), "--json", str(data)])
            self.assertEqual(code, 0, printed)
            self.assertEqual(validate_package(out), [])
            saved = json.loads(data.read_text(encoding="utf-8"))
        self.assertIn("완료", printed)
        self.assertIn("[오류] [9과05-02] 단원 설계에 있으나 문항에서 끊김", printed)
        self.assertNotIn("주의: 날짜", printed)
        self.assertEqual(saved["base"], "design")

    def test_printed_broken_stages_of_one_code_are_one_line(self):
        with tempfile.TemporaryDirectory() as name:
            design = write(Path(name), "설계.txt", DESIGN)
            rubric = write(Path(name), "루브릭.txt", "[9과05-01]")
            items = write(Path(name), "문항.txt", "[9과05-01]")
            code, printed = self.run_main(["--design", str(design), "--rubric", str(rubric), "--items", str(items),
                                           "--data", str(DATA), "-o", str(Path(name) / "x.hwpx")])
        self.assertEqual(code, 0, printed)
        self.assertIn("[9과05-02] 단원 설계에 있으나 루브릭·문항에서 끊김", printed)
        self.assertIn("오류 1 · 경고 0 · 정보 0", printed)

    def test_output_may_not_overwrite_an_input(self):
        with tempfile.TemporaryDirectory() as name:
            design = write(Path(name), "설계.txt", DESIGN)
            for option in ("-o", "--json"):
                args = ["--design", str(design), "--data", str(DATA), "-o", str(Path(name) / "r.hwpx")]
                args += [option, str(design)]
                code, printed = self.run_main(args)
                self.assertEqual(code, 1, option)
                self.assertIn("입력", printed)
            self.assertEqual(design.read_text(encoding="utf-8"), DESIGN)

    def test_malformed_data_is_a_clear_error(self):
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            record = write(folder, "세특.txt", RECORD)
            for content in ('{"items":[{"statement":"x"}]}', "[1,2]", '{"items":null}'):
                (folder / "standards.json").write_text(content, encoding="utf-8")
                code, printed = self.run_main(["--record", str(record), "--data", str(folder),
                                               "-o", str(folder / "x.hwpx")])
                self.assertEqual(code, 1, content)
                self.assertIn("형식", printed)

    def test_no_stage_is_a_usage_error(self):
        code, printed = self.run_main(["-o", "x.hwpx", "--data", str(DATA)])
        self.assertEqual(code, 2)
        self.assertIn("--design", printed)

    def test_missing_data_folder_explains_how_to_fix(self):
        with tempfile.TemporaryDirectory() as name:
            record = write(Path(name), "세특.txt", RECORD)
            code, printed = self.run_main(["--record", str(record), "-o", str(Path(name) / "x.hwpx"),
                                           "--data", str(Path(name) / "없음")])
        self.assertEqual(code, 1)
        self.assertIn("standards.json", printed)

    def test_missing_input_file_is_reported(self):
        with tempfile.TemporaryDirectory() as name:
            code, printed = self.run_main(["--design", str(Path(name) / "없음.hwpx"), "-o", str(Path(name) / "x.hwpx"),
                                           "--data", str(DATA)])
        self.assertEqual(code, 1)
        self.assertIn("없음.hwpx", printed)

    def test_stage_keys_match_options(self):
        self.assertEqual(list(STAGES), ["design", "rubric", "items", "record"])


if __name__ == "__main__":
    unittest.main()

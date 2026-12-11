import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

import convert_teaching_assessment as cta
import import_curriculum as ic

HEADER = ["# 2022 개정 과학과 교수⋅학습 및 평가", "", "- 출처: 교육부 고시 제2022-33호 [별책 9]. 고치지 않고 옮겼다.", "- 표는 그대로 옮겼다."]
SCIENCE = [
    "## 과학 (초·중학교 공통 교육과정)", "",
    "### 영역별 성취기준 적용 시 고려 사항", "",
    "#### (1) 힘과 우리 생활 [4과01-01]~[4과01-02]", "", "초등 고려 사항 첫 줄", "[표 1]", "가 | 나", "[중학교]", "",
    "#### (1) 과학과 사회 [9과01-01]~[9과01-02]", "", "중학교 고려 사항", "",
    "### 교수⋅학습 및 평가", "",
    "가. 교수⋅학습", "(1) 교수⋅학습의 방향", "(가) 방향 문장", "(2) 교수⋅학습 방법", "(가) 방법 문장",
    "나. 평가", "(1) 평가의 방향 한 줄에 이어진 글", "(2) 평가의 방법", "(가) 평가 방법 문장", "",
]
ENGLISH = [
    "## 영어 I", "",
    "### 영역별 성취기준 적용 시 고려 사항", "",
    "#### 영역 [12영Ⅰ-01-01]~[12영Ⅰ-01-02]", "", "영어 고려 사항", "",
    "### 교수⋅학습 및 평가", "",
    "가. 교수･학습", "과목 전체에 대한 글", "(2) 교수･학습 방법", "(가) 방법", "(3) 그 밖의 소제목", "글",
    "나. 평가", "(1) 평가 방향", "(가) 방향", "(2) 평가 방법", "(가) 방법", "가. 내용 체계", "(1) 듣기", "딸려 온 줄", "",
    "## 세계 문화와 영어", "",
    "### 교수⋅학습 및 평가", "",
    "가. 교수⋅학습", "(1) 교수⋅학습의 방향", "글", "나. 평가", "(1) 평가의 방향", "글", "",
    "## 데이터에 없는 과목", "",
    "### 교수⋅학습 및 평가", "",
    "가. 교수⋅학습", "글", "나. 평가", "글",
]


def subject(subject_id, name):
    level, group, _ = subject_id.split(":")
    return {"id": subject_id, "type": "subject", "name": name, "schoolLevel": level, "subjectGroup": group}


def standard(code, subject_id):
    return {"id": code, "type": "standard", "code": code, "subjectId": subject_id}


SUBJECTS = [subject("elementary:과학:과학", "과학"), subject("middle:과학:과학", "과학"), subject("high:과학:통합과학1", "통합과학1"),
            subject("high:영어:영어Ⅰ", "영어Ⅰ"), subject("high:영어:세계 문화와 영어", "세계 문화와 영어")]
STANDARDS = [standard("[4과01-01]", "elementary:과학:과학"), standard("[4과01-02]", "elementary:과학:과학"),
             standard("[9과01-01]", "middle:과학:과학"), standard("[9과01-02]", "middle:과학:과학"),
             standard("[12영Ⅰ-01-01]", "high:영어:영어Ⅰ"), standard("[12영Ⅰ-01-02]", "high:영어:영어Ⅰ")]


def write_inputs(tmp: Path, science=SCIENCE, english=ENGLISH, newline="\n") -> tuple[Path, Path]:
    md, data = tmp / "md", tmp / "data"
    md.mkdir(parents=True, exist_ok=True)
    data.mkdir(parents=True, exist_ok=True)
    english_header = [HEADER[0], "", "- 출처: 교육부 고시 제2022-33호 [별책 14].", HEADER[3]]
    for name, lines in (("science", [*HEADER, "", *science]), ("english", [*english_header, "", *english, ""])):
        (md / f"{name}.md").write_bytes(newline.join(lines).encode("utf-8"))
    (data / "subjects.json").write_text(json.dumps({"kind": "subjects", "items": SUBJECTS}), encoding="utf-8")
    (data / "standards.json").write_text(json.dumps({"kind": "standards", "items": STANDARDS}), encoding="utf-8")
    return md, data


def call_main(args):
    out = io.StringIO()
    out.reconfigure = lambda **kwargs: None
    with contextlib.redirect_stdout(out):
        code = cta.main(args)
    return code, out.getvalue()


class ConvertTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.md, self.data = write_inputs(Path(self.tmp.name))

    def items(self):
        return {item["subjectTitle"]: item for item in cta.convert(self.md, self.data)[0]}

    def test_subject_is_split_into_areas_groups_and_sections(self):
        science = self.items()["과학 (초·중학교 공통 교육과정)"]
        self.assertEqual(science["id"], "ta:science:001")
        self.assertEqual(science["source"], {"book": "별책9", "document": None, "file": "teaching-assessment/science.md"})
        self.assertEqual((science["origin"], science["reviewed"]), ("official", False))
        first = science["considerations"][0]
        self.assertEqual((first["number"], first["area"], first["firstCode"], first["lastCode"]),
                         (1, "힘과 우리 생활", "[4과01-01]", "[4과01-02]"))
        self.assertEqual(first["paragraphs"], ["초등 고려 사항 첫 줄", "[표 1]", "가 | 나", "[중학교]"])  # 표와 학교급 줄도 그대로
        self.assertEqual([section["kind"] for section in science["teachingLearning"]["sections"]], ["direction", "method"])
        self.assertEqual(science["assessment"]["sections"][0],
                         {"kind": "direction", "heading": "(1) 평가의 방향 한 줄에 이어진 글", "paragraphs": []})
        self.assertEqual(science["trailing"], [])

    def test_irregular_subjects_keep_every_line(self):
        english = self.items()["영어 I"]
        self.assertEqual((english["considerations"][0]["number"], english["considerations"][0]["area"]), (None, "영역"))
        self.assertEqual(english["teachingLearning"]["paragraphs"], ["과목 전체에 대한 글"])  # 소제목 앞의 글
        self.assertEqual([section["kind"] for section in english["teachingLearning"]["sections"]], ["method", "other"])
        self.assertEqual(english["trailing"], ["가. 내용 체계", "(1) 듣기", "딸려 온 줄"])  # 평가 뒤에 딸려 온 다른 절
        self.assertEqual(self.items()["세계 문화와 영어"]["considerations"], [])

    def test_subjects_are_linked_by_name_and_codes(self):
        items = self.items()
        links = {title: (item["subjectIds"], item["subjectLink"]) for title, item in items.items()}
        self.assertEqual(links["과학 (초·중학교 공통 교육과정)"], (["elementary:과학:과학", "middle:과학:과학"], "name+codes"))
        self.assertEqual(links["영어 I"], (["high:영어:영어Ⅰ"], "codes"))  # 이름이 달라도(I 와 Ⅰ) 영역 코드가 모두 그 과목 것
        self.assertEqual(links["세계 문화와 영어"], (["high:영어:세계 문화와 영어"], "name"))
        self.assertEqual(links["데이터에 없는 과목"], ([], "none"))
        report = "\n".join(cta.link_report(list(items.values()), SUBJECTS))
        self.assertIn("name+codes 1, codes 1, name 1, none 1", report)
        self.assertIn("- 잇지 못함: ta:english:003 데이터에 없는 과목", report)
        self.assertIn("이어지지 않은 과목 1개 (전체 5개): high:과학:통합과학1", report)

    def test_title_qualifier_narrows_school_level(self):
        self.assertEqual(cta._title_levels("초·중학교 공통 교육과정"), {"elementary", "middle"})
        self.assertEqual(cta._title_levels("중학교"), {"middle"})
        self.assertIsNone(cta._title_levels("선택"))
        self.assertEqual(cta._name_parts("공통영어1·2, 사회(4학년)"), {"공통영어1", "공통영어2", "사회(4학년)", "사회"})

    def test_a_code_shared_by_two_subjects_stays_with_its_own_subject(self):
        subjects = [subject("high:영어:심화 영어", "심화 영어"), subject("high:제2외국어:심화 독일어", "심화 독일어")]
        by_code = {"[12심독01-01]": {subject_["id"] for subject_ in subjects}}
        area = {"firstCode": "[12심독01-01]", "lastCode": "[12심독01-01]"}
        parsed = [{"subjectTitle": "심화 영어", "considerations": [area]}, {"subjectTitle": "심화 독일어", "considerations": [area]}]
        self.assertEqual(cta.link_subjects(parsed, subjects, by_code),
                         [(["high:영어:심화 영어"], "name+codes"), (["high:제2외국어:심화 독일어"], "name+codes")])

    def test_round_trip_is_byte_identical_and_main_writes_then_checks(self):
        code, out = call_main(["--md", str(self.md), "--data", str(self.data)])
        self.assertEqual((code, "왕복이 바이트까지 같습니다" in out), (0, True), out)
        saved = (self.data / ic.TEACHING_FILE).read_text(encoding="utf-8")
        self.assertEqual(saved.count("\n"), 4 + 2)  # 머리 한 줄, 항목마다 한 줄, 닫는 줄
        self.assertEqual(json.loads(saved)["count"], 4)
        headers = json.loads((self.data / ic.TEACHING_HEADERS_FILE).read_text(encoding="utf-8"))
        self.assertEqual(headers["science"], HEADER)
        rendered = ic.render_teaching_assessment(json.loads(saved)["items"], headers)
        for name in ("science", "english"):
            self.assertEqual(rendered[f"teaching-assessment/{name}.md"].encode("utf-8"), (self.md / f"{name}.md").read_bytes())
        self.assertEqual(call_main(["--md", str(self.md), "--data", str(self.data), "--check"])[0], 0)
        (self.data / ic.TEACHING_FILE).write_text("{}", encoding="utf-8")
        code, out = call_main(["--md", str(self.md), "--data", str(self.data), "--check"])
        self.assertEqual((code, "다름: teaching-assessment.json" in out), (1, True), out)

    def test_crlf_working_copy_is_read_as_lf(self):
        md, data = write_inputs(Path(self.tmp.name) / "crlf", newline="\r\n")
        self.assertEqual(json.dumps(cta.convert(md, data)[0]), json.dumps(cta.convert(self.md, self.data)[0]))

    def test_unreadable_markdown_is_reported(self):
        broken = {
            "빈 줄이 든 본문": [*SCIENCE[:7], "", "둘째 문단", *SCIENCE[7:]],
            "영역 제목": [line.replace("~[4과01-02]", "") for line in SCIENCE],
            "영역 앞의 글": [*SCIENCE[:4], "제목 없는 글", "", *SCIENCE[4:]],
            "가. 앞의 글": [*SCIENCE[:17], "먼저 온 글", *SCIENCE[17:]],
            "나. 없음": [line for line in SCIENCE if line != "나. 평가"],
            "절 구성": [*SCIENCE[:2], "### 모르는 절", "", "글", "", *SCIENCE[2:]],
            "과목 없음": ["과목 제목이 없는 글"],
        }
        for name, lines in broken.items():
            md, data = write_inputs(Path(self.tmp.name) / name, science=lines)
            code, out = call_main(["--md", str(md), "--data", str(data)])
            self.assertEqual((code, "입력 오류" in out), (1, True), f"{name}: {out}")
            self.assertFalse((data / ic.TEACHING_FILE).exists(), name)

    def test_empty_folder_and_bad_option(self):
        empty = Path(self.tmp.name) / "empty"
        empty.mkdir()
        self.assertEqual(call_main(["--md", str(empty), "--data", str(self.data)])[0], 1)
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(call_main(["--없는옵션"])[0], 2)

    def test_round_trip_mismatch_is_not_written(self):
        original = cta.render_teaching_assessment
        cta.render_teaching_assessment = lambda items, headers: {}
        self.addCleanup(setattr, cta, "render_teaching_assessment", original)
        code, out = call_main(["--md", str(self.md), "--data", str(self.data)])
        self.assertEqual((code, "왕복" in out and "science.md" in out), (1, True), out)
        self.assertFalse((self.data / ic.TEACHING_FILE).exists())


class RepositoryTest(unittest.TestCase):
    def test_saved_json_still_matches_the_markdown(self):
        # 저장된 md(생성물)를 다시 변환하면 저장된 JSON 과 글자까지 같다: md → JSON → md 왕복이 닫혀 있다
        code, out = call_main(["--check"])
        self.assertEqual(code, 0, out)
        self.assertIn("과목 249개: name+codes 245, codes 3, name 1, none 0", out)
        # 외국어·국제 계열 선택 과목 59개는 2015 개정 별책 원문이라 교수⋅학습 및 평가를 아직 옮기지 않았다
        self.assertIn("이어지지 않은 과목 59개 (전체 323개)", out)
        unlinked = out.split("이어지지 않은 과목 59개 (전체 323개): ")[1].split("\n")[0].split(", ")
        self.assertEqual(len(unlinked), 59)
        self.assertTrue(all(s.startswith(("high:외국어계열전문:", "high:국제계열전문:")) for s in unlinked), unlinked)


if __name__ == "__main__":
    unittest.main()

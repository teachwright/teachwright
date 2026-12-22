"""학생부 예문 품질 시험: 세 스킬과 학생부 자료의 예문에 부정 서술·어색한 말·속마음 맺음이 없는지 본다.

금지 목록은 shared/scripts/record_lint.py 한 곳에 둔다 (교사가 실행하는 점검기와 같은 목록).
tools/test_skill_wiring.py의 NEGATIVE는 그 일부여야 한다.
정상 내용("잔반 줄이기", "청년 인구가 줄어든 지역")은 걸리지 않게 낱말을 골랐다.
"""

import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "shared" / "scripts")]

from record_lint import ALWAYS_PRIOR, ERROR_WORDS, OUTSIDE_FIX, INNER, NEGATIVE, STYLE, lint  # noqa: E402
from skill_rules import skill, skill_full  # noqa: E402
from test_skill_wiring import NEGATIVE as WIRING_NEGATIVE, RECORD_SKILLS  # noqa: E402

RECORD_BANNED = re.compile(f"{NEGATIVE}|{STYLE}|{ERROR_WORDS.pattern}|{ALWAYS_PRIOR.pattern}|{OUTSIDE_FIX.pattern}")      # 바로잡은 '고치기 전의 잘못'으로 옮겼다 (바140)
EXAMPLE_CODES = ("negative", "style", "inner", "time")   # 예문 검사에 쓰는 점검기 항목

# 예문 줄: `> ` 인용, `- 고친 예:/쓸 말:/쌓은 문장:`, 수준별 예문(`- 상:/중:/하:/노력형:`), 권장 동사 목록
EXAMPLE_LINE = re.compile(r"\s*(?:> |- (?:고친 예|쓸 말|쌓은 문장|상|중|하|노력형|동사): |"
                          r"\*\*자주 쓰는 동사·표현\*\*: )(.*)")
SKILL_EXAMPLE = re.compile(r"(?:쓸 말|쌓은 문장): `([^`]+)`")
META_LINE = re.compile(r"^\*\*|근거와 한계|기재요령|이 파일|예시는|예문의 학생|KICE|학교급 구분")


def shared_examples(text: str) -> list[tuple[int, str]]:
    """학생부 자료의 예문 줄: `> ` 인용 예문과 `- 고친 예:/쓸 말:/쌓은 문장:` 줄. 머리 설명 줄은 뺀다."""
    found = []
    for number, line in enumerate(text.splitlines(), 1):
        match = EXAMPLE_LINE.match(line)
        if match and not META_LINE.search(match[1]):
            found.append((number, match[1]))
    return found


def skill_examples(text: str) -> list[str]:
    return SKILL_EXAMPLE.findall(text)


def problems(sentence: str) -> list[str]:
    """예문 하나에서 찾은 금지 유형 (record_lint 의 부정 서술, 어색한 말, 속마음 맺음, 시점 표현)."""
    found = []
    for issue in lint(sentence):
        if issue["code"] in EXAMPLE_CODES:
            found.append(issue["word"] if issue["code"] != "time" else f"시점: {issue['word']}")
    return found


def record_sources() -> dict[str, str]:
    """검사할 글: 세 스킬(SKILL.md 와 그 스킬이 가리키는 스킬 폴더 참고 문서, skill_full)과 shared/record-*.md."""
    sources = {f"skills/{name}/SKILL.md": skill_full(name) for name in RECORD_SKILLS}
    for path in sorted((ROOT / "shared").glob("record-*.md")):
        sources[f"shared/{path.name}"] = path.read_text(encoding="utf-8")
    return sources


def scan(sources: dict[str, str]) -> list[str]:
    """금지 유형이 든 예문을 '파일:줄 낱말' 꼴로 모은다. 이전 판 점검에도 쓴다."""
    hits = []
    for name, text in sources.items():
        if name.startswith("skills/"):
            examples = [(0, sentence) for sentence in skill_examples(text)]
        else:
            examples = shared_examples(text)
        for number, sentence in examples:
            for word in problems(sentence):
                hits.append(f"{name}:{number} {word}")
    return hits


class BannedPatternTest(unittest.TestCase):
    """확장 목록이 잡을 것은 잡고, 정상 내용은 놓아준다."""

    def test_catches_the_reported_types(self):
        for sentence in ("어림하는 감각이 좋아짐.", "표기가 정확해짐.", "전학 온 친구에게 학교를 안내함.",
                         "결과를 연결해 해석하려 함.", "맡은 몫을 해냄.", "방법을 익혀 감.", "방법을 다듬어 감.",
                         "결과 해석을 씀.", "첫 실험에서 시행 횟수가 적어 결과가 한쪽으로 치우친 것을 발견함.",
                         "일을 빠뜨리지 않음.", "친구 사이의 갈등을 조정함.", "풀이가 막힌 친구를 도움.", "물이 모이지 않자 두 번 다시 만듦.",
                         "점검표를 만들어 2학기에는 기한에 맞추어 제출함.", "6월부터 과제를 끝까지 마침.",
                         "요약을 맡은 뒤 발표하기 시작하여 2학기에는 의견을 먼저 냄."):
            with self.subTest(sentence=sentence):
                self.assertTrue(problems(sentence))

    def test_leaves_normal_content_alone(self):
        for sentence in ("학급 회의에서 잔반 줄이기 방안을 제안함.", "청년 인구가 줄어든 지역을 고름.",
                         "2학기에는 모둠의 발표 순서를 정하는 역할까지 맡음.", "기록을 빠짐없이 정리함.",
                         "결과를 근거로 보고서를 작성함.", "학습률을 바꾸어 가며 손실 값을 계산함.",
                         "1학기에 소음을 측정하고, 2학기에는 개선 방법을 조사하여 발표함.",
                         "주간 점검표를 만들어 과제 기한을 스스로 관리하는 습관을 들임."):
            with self.subTest(sentence=sentence):
                self.assertEqual(problems(sentence), [])


    def test_wiring_list_is_part_of_the_lint_list(self):
        for word in WIRING_NEGATIVE.split("|"):
            with self.subTest(word=word):
                self.assertTrue(RECORD_BANNED.search(word.replace("\\", "")))

    def test_inner_endings_are_banned_in_examples(self):
        for sentence in ("협력의 중요성을 느낌.", "끝까지 하겠다고 다짐함.", "자료 해석 방법을 알게 됨."):
            with self.subTest(sentence=sentence):
                self.assertTrue(problems(sentence))
        self.assertFalse(INNER.search("변화의 느낌을 살려 색을 배치함."))


class RecordExampleQualityTest(unittest.TestCase):
    """세 스킬의 '쓸 말·쌓은 문장'과 학생부 자료의 예문에 금지 유형이 없다."""

    def test_examples_are_found(self):
        sources = record_sources()
        for name in RECORD_SKILLS:
            self.assertTrue(skill_examples(sources[f"skills/{name}/SKILL.md"]), name)
        self.assertGreaterEqual(len(shared_examples(sources["shared/record-examples.md"])), 40)

    def test_no_banned_types_in_examples(self):
        self.assertEqual(scan(record_sources()), [])


class RecordRuleConsistencyTest(unittest.TestCase):
    """규칙끼리 부딪치지 않고, 기재요령 원문과 맞는다."""

    def setUp(self):
        self.sources = record_sources()
        self.skills = {name: self.sources[f"skills/{name}/SKILL.md"] for name in RECORD_SKILLS}

    def test_club_header_is_left_to_the_system(self):
        activity = self.skills["activity-record"]
        self.assertIn("머리말", activity)
        self.assertIn("바이트에 세지 않는다", activity)
        for name in ("shared/record-examples.md", "shared/record-behavior-activity.md"):
            for number, sentence in shared_examples(self.sources[name]):
                with self.subTest(file=name, line=number):
                    self.assertNotRegex(sentence, r"^\([^)]+\)(?:\(\d+시간\))? ")

    def test_student_number_alone_stops_the_work(self):
        privacy = (ROOT / "shared" / "privacy.md").read_text(encoding="utf-8")
        self.assertNotIn("학번+이름", privacy)
        self.assertIn("학번만 있어도", privacy)
        for name, text in self.skills.items():
            self.assertIn("학번만 있어도", text, name)

    def test_no_unsourced_claims_about_universities(self):
        self.assertNotIn("대학은 이런 결과도 과정 중심의 탐구로 읽는다", self.skills["activity-record"])
        self.assertNotIn("부산대 기준", self.sources["shared/record-behavior-activity.md"])

    def test_behavior_skill_has_one_section_for_each_step(self):
        text = self.skills["behavior-record"]
        self.assertEqual(text.count("여러 학생을 한꺼번에"), 1)
        self.assertEqual(text.count("python scripts/neis_bytes.py"), 1)

    def test_rules_are_split_into_short_items(self):
        for name, text in self.skills.items():
            for line in text.splitlines():
                with self.subTest(skill=name, start=line[:20]):
                    self.assertLess(len(line), 700)

    def test_unrelated_privacy_requests_skip_the_record_form(self):
        text = skill("subject-record")      # 순서는 SKILL.md 본문 안에서 본다
        branch = text.index("references/privacy-tasks.md` 절차")
        self.assertLess(branch, text.index('--ask "자료"'))

    def test_rubric_is_not_said_to_make_a_score_sheet(self):
        for text in (self.skills["subject-record"], self.sources["shared/record-guide.md"]):
            self.assertNotIn("스킬의 채점 기록표", text)


if __name__ == "__main__":
    unittest.main()

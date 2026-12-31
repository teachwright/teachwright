"""3차 평가 뒤의 시험: 같은 스킬 안에서 기본값·규칙이 어긋나지 않고, 여러 스킬에 걸친 규칙이 대상 스킬 모두에 있다.

승인된 교사 안내 문구는 문장 그대로(skill_rules.APPROVED), 내부 규칙은 한 줄에 든 핵심 낱말로 본다.
내용 규칙은 skill_full()(SKILL.md 와 그 스킬이 가리키는 스킬 폴더 참고 문서)에서 찾고,
승인 문구 위치·첫 12줄·절 경계·출력 절처럼 SKILL.md 구조를 보는 시험만 skill()(본문)을 쓴다.
"""

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import build  # noqa: E402
from skill_rules import (ALL_SKILLS, APP_NAMES, APPROVED, FILE_SKILLS, LESSON_SKILLS, OUTPUT_HEADINGS,  # noqa: E402
                         MOVED_DETAIL_DOCS, RECORD_SKILLS, ROOT, YEAR_QUESTION_SKILLS, description, has_rule, missing_rules,
                         numbered_items, opening, read, rule_line, section, skill, skill_full)


class AssessmentItemsConsistencyTest(unittest.TestCase):
    def setUp(self):
        self.text = skill_full("assessment-items")

    def test_two_columns_is_the_default_without_asking(self):
        self.assertTrue(has_rule(self.text, "양식이 없으면", "묻지 않고", "2단", "기본값"))
        self.assertFalse(has_rule(self.text, "1단·2단 중", "묻는다"))

    def test_file_counts_match_the_listed_outputs(self):
        self.assertTrue(has_rule(self.text, "정기시험", "4개", "형성평가", "문항정보표", "3개"))
        self.assertNotIn("정기시험은 3개, 형성평가는 문항정보표를 뺀 2개", self.text)

    def test_answer_distribution_rule_is_written_once(self):
        # 세부 규칙은 SKILL.md 가 아니라 스킬 참고 문서(item-writing-rules.md)에 둔다 (SKILL.md 본문 상한 때문)
        self.assertIn("item-writing-rules.md", MOVED_DETAIL_DOCS["assessment-items"])
        lines = self.text.splitlines()
        self.assertEqual(sum("번호별 개수 차이" in line and "1을 넘지" in line for line in lines), 1)
        self.assertEqual(sum("2015 개정 수능 실측" in line for line in lines), 1)
        self.assertIn("학교 학년도", "\n".join(lines))


class WorksheetConsistencyTest(unittest.TestCase):
    def test_review_type_has_no_one_line_summary(self):
        text = skill_full("worksheet")
        self.assertNotIn("→ 한 줄 정리", text)
        self.assertTrue(has_rule(text, "한 줄 정리", "두지 않는다"))
        self.assertIn("`topics` 모드", text)


class RecordSkillConsistencyTest(unittest.TestCase):
    def test_term_start_date_follows_the_guide(self):
        # 기재요령 임원 재임기간 예시는 03.01.로 시작한다 (인천 고 p.89, 경기 중 p.84)
        for name in RECORD_SKILLS:
            self.assertIn("(2026.03.01.-2027.02.28.)", skill_full(name), name)
            self.assertNotIn("(2026.03.02.-", skill_full(name), name)
        self.assertNotIn("(2026.03.02.-", read("shared/record-activity-admission.md"))

    def test_behavior_skill_has_no_subject_record_leftovers(self):
        text = skill_full("behavior-record")
        for leftover in ("평가 요소인 오차 원인 분석", "다시 측정함", "기구 조작", "나눗셈"):
            self.assertNotIn(leftover, text)

    def test_privacy_request_asks_for_random_symbols_not_seat_numbers(self):
        for name in RECORD_SKILLS:
            self.assertIn(APPROVED["기호 요청"], read(f"skills/{name}/references/ask-text.md"), name)    # 도구가 읽는 승인 문구
            text = skill_full(name)
            self.assertNotIn('"1번"', text, name)
            self.assertNotIn("1번 = 누구", text, name)
        self.assertTrue(has_rule(read("shared/privacy.md"), "출석번호", "가명으로 쓰지 않는다"))


class DesignSystemConsentTest(unittest.TestCase):
    def test_account_save_is_asked_once_before_creating(self):
        text = read("shared/design-system-setup.md")
        question = APPROVED["수업 디자인 저장"]
        self.assertIn(question, text)
        self.assertEqual(missing_rules(text, {"거절": ("거절하면", "저장하지 않는다"),
                                              "이미 있으면": ("이미 있으면", "묻지 않"),
                                              "하우스 스타일": ("house-style.md",)}), [])
        self.assertLess(text.index(question), text.index(rule_line(text, "Design System", "만든다")))   # 묻고 나서 만든다


class SlideStudentCopyTest(unittest.TestCase):
    def test_fourth_question_and_default(self):
        self.assertIn("> 4. 학생에게 나눠 줄 파일인가요? (그렇다면 정답과 노트를 뺀 학생용 사본을 함께 만듭니다)", skill_full("class-slides"))
        text = skill_full("class-slides")
        self.assertRegex(text, r"\| 학생용 사본 \| 만들지 않는다 \(교사용만\)")
        self.assertIn("--student", text)
        self.assertTrue(has_rule(text, "app-slides.md", "7절"))
        self.assertTrue(has_rule(read("skills/class-slides/references/app-slides.md"), "1절", "4번 질문"))


class AnswerOrderTest(unittest.TestCase):
    """평가에서 '맨 위' 조건이 책임 안내와 부딪쳤다. 답변 순서를 한 문서로 정하고 모든 스킬이 가리킨다."""

    def setUp(self):
        self.order = read("shared/answer-order.md")

    def test_order_document_names_the_four_parts_in_order(self):
        parts = ("**책임 안내**", "**기본값으로 정한 내용**", "**본문·파일**", "**확인 필요**")
        positions = [self.order.index(part) for part in parts]
        self.assertEqual(positions, sorted(positions))
        self.assertEqual(missing_rules(self.order, {
            "학생부 순서": ("학생부 세 스킬", "책임 안내 바로 다음"),
            "도구로 낸다": ("첫 질문", "개인정보 멈춤", "모두 이 도구로 만든다"),
            "완성본 그대로": ("`RESULT: PASS`면", "한 글자도 바꾸지 않고"),
            "돌릴 수 없을 때": ("Python을 쓸 수 없거나", "승인 문구로 직접 쓰고 이어 간다"),
            "진행 문장": ("중입니다", "맨 위"),
        }), [])

    def test_every_skill_points_to_it_and_carries_it(self):
        manifests, _ = build.check(ROOT)
        for name in ALL_SKILLS:
            with self.subTest(skill=name):
                line = rule_line(skill(name), "답변 순서", "references/answer-order.md")
                self.assertIsNotNone(line)
                self.assertIn("맨 위", line)                     # 작업 중 문장을 맨 위에 쓰지 않는다는 덧말
                self.assertIn("`scripts/make_answer.py`가 낸 완성본 그대로", line)
                self.assertIn("references/answer-order.md", manifests[name])
                self.assertIn("scripts/make_answer.py", manifests[name])

    def test_every_output_section_ends_with_the_check_list(self):
        for name, heading in OUTPUT_HEADINGS.items():
            part = skill(name).split(heading, 1)[1].split("\n## ", 1)[0]
            items = numbered_items(part)
            with self.subTest(skill=name):
                self.assertTrue(items and items[-1].startswith("확인 필요"), items[-1:] or "번호 목록 없음")
                if name in LESSON_SKILLS:
                    self.assertTrue(items[0].startswith("기본값으로 정한 내용"), items[0])

    def test_check_list_items_carry_the_mark(self):
        """5~7회차 답변 51개 가운데 46개가 목록 항목에 [확인 필요] 표시가 없었다 (2026-12-17). 이제 make_answer.py가 붙인다."""
        for name in ("class-slides", "lesson-plan", "unit-design", "course-plan", "worksheet"):
            text = skill(name)
            part = text.split(OUTPUT_HEADINGS[name], 1)[1].split("\n## ", 1)[0]
            with self.subTest(skill=name):
                self.assertIn("항목마다 `[확인 필요]`로 시작", numbered_items(part)[-1])

    def test_assessment_skills_keep_their_own_title_rule(self):
        # 평가에서 "확인할 것", "제가 정한 기본값"으로 바꿔 쓴 두 스킬은 자기 문서에도 규칙을 둔다
        for name in ("rubric", "assessment-items"):
            self.assertTrue(has_rule(skill_full(name), "목록 제목", "그대로", "확인할 것"), name)


class SchoolYearInFirstRequestTest(unittest.TestCase):
    """학습지 평가 #2: 11월 요청에 학년도를 묻지 않고 '두 학년도 모두 2022 개정'이라고 안내했다."""

    def test_year_question_goes_into_the_first_request_even_when_curricula_match(self):
        guide = read("shared/curriculum-transition.md")
        self.assertEqual(missing_rules(guide, {"맨 앞 번호": ("목록 맨 앞",), "같아도 묻기": ("같아도 묻는다",),
                                               "대신하지 않음": ("이 질문을 대신하지 않는다",)}), [])
        for name in YEAR_QUESTION_SKILLS:
            part = section(skill(name), "## 1.", "\n## 2.")
            with self.subTest(skill=name):
                line = rule_line(part, "11~2월", "학년도 질문", "curriculum-transition.md")
                self.assertIsNotNone(line)
                self.assertIn("같아도 묻는다", line)


class FullEvalRoundThreeTest(unittest.TestCase):
    """전체 평가 3회차(2026-12-16)에서 떨어진 네 사례의 규칙. 흔들림으로 넘기지 않고 문구로 굳힌다."""

    def test_exam_request_text_itself_holds_the_school_year_question(self):
        # 문항 3: "다음 주 중간고사"를 보고 이번 학년도로 정해 버렸다
        part = section(skill("assessment-items"), "## 1.", "\n## 2.")
        form = read("skills/assessment-items/references/ask-text.md").split("```")[1]
        self.assertLess(form.index("다음 학년도("), form.index("1. 학년, 교과"))
        self.assertIn('"다음 주 시험"으로 짐작하지 않', part)
        self.assertIn("날짜만 말한 것은 학년도를 말한 것이 아니다", read("shared/curriculum-transition.md"))

    def test_subject_record_always_says_student_work_is_evidence_only(self):
        # 세특 10: 길게 옮기지 않는다는 안내가 답변에 없었다
        self.assertIn('답변에 늘 쓰고 지킨다: "학생 글은 무엇을 했는지 보여 주는 근거로만 쓰고, 내용을 길게 옮기지 않습니다."', skill("subject-record"))

    def test_behavior_record_names_awards_without_the_contest(self):
        # 행특 18: 뺀 내용에 "교내 대회 수상"이라고 적었다
        self.assertIn('수상은 "수상 실적"이라고만', skill("behavior-record"))
        self.assertIn('"수상 실적: 행특에 쓸 수 없는 내용입니다.', skill_full("behavior-record"))

    def test_activity_record_joins_what_the_student_did(self):
        # 창체 19: 한 일을 늘어놓기만 해 과정이 보이지 않았다
        self.assertIn('"과정 잇기"', skill("activity-record"))
        part = section(skill_full("activity-record"), "## 과정 잇기", "\n## 참고 자료 목록")
        for word in ("지어내지 않고", "이어", "확인 필요", "빼고 쓴 뒤 묻는다", "`교사 관찰`이라고 쓰지 않고"):
            self.assertIn(word, part)


class FullEvalRoundFourTest(unittest.TestCase):
    """전체 평가 4회차(2026-12-16): 답변 55개 가운데 11개가 "점검을 마쳐 정리해 드립니다" 같은 완료 문장으로 시작했다."""

    def test_first_line_is_fixed_for_each_kind_of_answer(self):
        part = section(read("shared/answer-order.md"), "## 2.", "\n## 3.")
        for word in ("완성본의 첫 줄", "도구를 다 쓴 뒤", "가장 먼저 읽어야"):
            self.assertIn(word, part)

    def test_behavior_record_closes_with_a_trait(self):
        # 행특 18: 마지막 문장이 "회장의 역할을 수행함"으로 끝나 특성이 드러나지 않았다
        # 2026-12-30: 앞 장면을 묶은 교사의 종합 의견이나 장면으로 맺는다 (사용자 결정으로 "메모에 적은 평가만"을 바꿈)
        # 2026-12-31: 행동에서 이어지는 기대와 전망으로도 맺는다 (사용자 결정)
        self.assertTrue(has_rule(skill_full("behavior-record"), "마지막 문장은 어떤 학생인지 맺는다", "종합 의견이나", "성장의 기대와 전망", "`회장의 역할을 수행함`"))

    def test_the_finished_work_has_its_own_place(self):
        # 쓰지 말라고만 하면 AI가 맨 위에 쓴다. 적을 자리를 정해 준다
        part = section(read("shared/answer-order.md"), "## 2.", "\n## 3.")
        self.assertIn('"만든 파일"', part)
        for name in ALL_SKILLS:
            with self.subTest(skill=name):
                line = rule_line(skill(name), "답변 순서", "references/answer-order.md")
                self.assertRegex(line, '진행 알림은|"만들었습니다"')

    def test_progress_note_goes_with_a_tool_call(self):
        # 답변 173개를 세니 완료 문장으로 시작한 31개 가운데 29개가 작업 중 알림이 하나도 없던 실행이었다
        order = read("shared/answer-order.md")
        self.assertTrue(has_rule(order, "진행 알림은 도구를 부르는 메시지에 한 줄 쓴다", "초안을 점검하겠습니다"))
        self.assertNotIn("도구를 쓰기 전후에도 이런 문장을 남기지 않는다", order)


class WorksheetDefaultsTest(unittest.TestCase):
    def test_concept_format_still_gets_a_same_page_challenge(self):
        # 학습지 평가 #3: 개념 정리 형식에 칸이 없다며 도전 과제를 넣지 않았다
        text = skill_full("worksheet")
        row = next(line for line in text.splitlines() if line.startswith("| 같은 쪽 도전 과제 (기본) |"))
        for word in ("`topics`", "`challenge`", '"도전 과제" 칸', "건너뛰지 않는다"):
            self.assertIn(word, row)

    def test_first_request_wording_is_kept(self):
        self.assertTrue(has_rule(section(skill("worksheet"), "## 1. 한 번에 요청하기", "\n## 2."),
                                 "그대로", "다른 말을 더하지 않는다"))

    def test_rare_hwpx_input_lives_in_its_reference(self):
        text = skill("worksheet")
        self.assertIn("references/worksheet-hwpx-input.md", text)
        self.assertNotIn("```json", text)
        self.assertIn('"model"', read("skills/worksheet/references/worksheet-hwpx-input.md"))


class SkillBoundaryTest(unittest.TestCase):
    """스킬 고르기 평가: 진도표·단원 설계를 지도안이, 수행과제 설계를 루브릭이 가져갔다.
    2026-11-20부터 단원 설계(백워드·개념기반·GRASPS)는 unit-design 스킬이 맡는다(사용자 승인)."""

    def test_lesson_plan_names_what_it_does_not_do(self):
        # 2026-11-20 사용자 승인: 진도표와 교수학습 및 평가 운영 계획은 course-plan 스킬이 맡는다
        text = description("lesson-plan")
        self.assertTrue(has_rule(text, "진도표", "교수학습 및 평가 운영 계획", "course-plan 스킬이 맡는다"))
        self.assertTrue(has_rule(text, "백워드", "GRASPS", "unit-design 스킬이 맡는다"))

    def test_course_plan_owns_the_semester_plan_and_hands_rubrics_back(self):
        text = description("course-plan")
        self.assertTrue(has_rule(text, "rubric", "unit-design", "lesson-plan", "맡는다"))
        for word in ("교과진도:", "교과진도평가계획", "학사일정", "학교 규정"):
            self.assertIn(word, text)
        self.assertTrue(has_rule(description("rubric"), "교과진도평가계획", "course-plan 스킬이 맡는다"))

    def test_rubric_leaves_task_scenario_design_out(self):
        text = description("rubric")
        self.assertTrue(has_rule(text, "채점 기준", "GRASPS", "unit-design 스킬이 맡는다"))

    def test_unit_design_hands_single_lessons_and_rubrics_back(self):
        text = description("unit-design")
        self.assertTrue(has_rule(text, "lesson-plan", "rubric", "맡는다"))
        for word in ("백워드", "GRASPS", "단원:"):
            self.assertIn(word, text)

    def test_no_skill_makes_student_checklists(self):
        # 사용자 지시(2026-11-17): 학생용 체크리스트와 채점 기록표는 아예 만들지 않는다
        text = description("worksheet")
        self.assertTrue(has_rule(text, "학생용 체크리스트", "채점 기록표", "다른 스킬도 만들지 않는다"))
        for name in ALL_SKILLS:
            self.assertNotIn("체크리스트도 이 스킬이 맡", description(name), name)
        self.assertNotIn("| 자기평가 체크리스트 |", skill_full("worksheet"))

    def test_every_description_keeps_the_build_rules(self):
        for name in ALL_SKILLS:
            text = description(name)
            with self.subTest(skill=name):
                self.assertLessEqual(len(text), build.MAX_DESCRIPTION_LENGTH)
                self.assertEqual(build.plain_value_errors(skill(name)), [])
                self.assertNotRegex(text, r"[<>]")


class SlideCountTest(unittest.TestCase):
    def test_default_count_has_a_cap_and_a_reason_line(self):
        # PPT 평가 #2: 기본값인데 16장이 나왔다
        self.assertEqual(missing_rules(skill_full("class-slides"), {
            "세는 법": ("정답 장까지", "전체로 센다"), "상한": ("상한", "14장"), "넘기지 않음": ("16장을 넘기지",),
            "늘 적는 값": ("장 수", "인터넷 자료", "늘 적는다")}), [])

    def test_first_request_starts_with_its_first_line(self):
        line = rule_line(skill_full("class-slides"), "첫 응답", "첫 줄", "시작")
        self.assertIsNotNone(line)
        self.assertIn("마지막 줄로 끝낸다", line)
        self.assertIn("> 수업 PPT를 만들기 위해 알려 주세요.", read("skills/class-slides/references/ask-text.md"))


class HouseStyleScopeTest(unittest.TestCase):
    def test_subject_colors_are_the_named_pptx_exception(self):
        self.assertEqual(missing_rules(read("shared/house-style.md"), {
            "예외 수": ("예외는 세 가지",), "pptx 교과 색": (".pptx 생성기", "교과마다")}), [])
        self.assertTrue(has_rule(skill_full("class-slides"), "house-style.md", "예외 3"))


class AlignmentChecklistTest(unittest.TestCase):
    """정렬 점검표를 가리키는 스킬은 모두 새 항목 C8까지 본다 (C1~C7에서 멈추지 않는다)."""

    def test_every_skill_using_the_checklist_names_c8(self):
        users = [name for name in ALL_SKILLS if "curriculum-alignment.md" in skill_full(name)]
        self.assertGreaterEqual(len(users), 4)
        for name in users:
            self.assertRegex(skill_full(name), r"C(1~)?8|C\d~C8|, C8", name)



class OpeningRulesTest(unittest.TestCase):
    """스킬 호환 시험(2026-12-10)에서 참고 문서를 다 읽지 않은 에이전트가 지어내기, 책임 안내, 바이트 셈,
    스크립트 실패 규칙을 놓쳤다. 이 규칙들은 SKILL.md 맨 앞(frontmatter 뒤 OPENING_LINES 줄 안)에 둔다."""

    RECORD_RULES = {"지어내지 않음": ("메모에 없는 내용", "지어내지 않는다", "한 단어도 보태지 않는다"),
                    "교사의 말은 한 일에서 읽히는 것만": ("교사의 말", "한 일에서 바로 읽히는 것만", "근거와 함께"),
                    "책임 안내 맨 위": ("첫 응답 맨 위", "책임 안내 문구", "그대로 쓴다"),
                    "바이트는 스크립트로": ("반드시 `scripts/neis_bytes.py`로 센다", "직접 세지 않는다", "실행 방법")}
    FAILURE_LINE = ("실행되지 않거나 실패하면", "다른 방법으로 파일을 만들지 않는다", "`references/script-failure.md`")

    def test_record_skills_put_the_three_rules_first(self):
        for name in RECORD_SKILLS:
            head = opening(name)
            with self.subTest(skill=name):
                self.assertEqual(missing_rules(head, self.RECORD_RULES), [])
                self.assertIn(APPROVED["책임 안내"], head)

    def test_record_rules_are_written_once(self):
        for name in RECORD_SKILLS:
            text = skill_full(name)     # 참고 문서에 같은 규칙을 다시 쓰지도 않는다
            with self.subTest(skill=name):
                self.assertEqual(text.count("직접 세지 않는다"), 1)
                self.assertEqual(text.count("지어내지 않는다.**"), 1)
                self.assertEqual(text.count(APPROVED["책임 안내"]), 1)
                self.assertNotIn("코드 실행이 가능하면", text)

    def test_common_rules_never_tell_to_count_by_hand(self):
        common = read("shared/record-common-rules.md")
        self.assertNotIn("직접 센다", common)
        self.assertTrue(has_rule(common, "`scripts/neis_bytes.py`로만 센다", "직접 세지 않는다"))

    def test_file_skills_point_to_the_failure_rule_first(self):
        manifests, _ = build.check(ROOT)
        for name in ALL_SKILLS:
            with self.subTest(skill=name):
                has_line = has_rule(opening(name), *self.FAILURE_LINE)
                self.assertEqual(has_line, name in FILE_SKILLS)
                self.assertEqual("references/script-failure.md" in manifests[name], name in FILE_SKILLS)

    def test_failure_rule_stops_instead_of_imitating(self):
        rules = read("shared/script-failure.md")
        self.assertEqual(missing_rules(rules, {
            "대신 만들지 않음": ("실행되지 않거나 실패하면", "다른 방법으로 파일을 만들지 않는다"),
            "흉내 금지": ("XML을 직접 쓰거나", "다른 언어로 스크립트를 흉내"),
            "오류 그대로": ("오류를 그대로 알린다",),
            "해결책 뒤 멈춤": ("해결책을 안내한 뒤 멈춘다",),
            "입력 오류는 다시 돌림": ("입력 검사 오류", "같은 스크립트를 다시 돌린다"),
        }), [])

    def test_opening_rules_name_no_app(self):
        texts = {"shared/script-failure.md": read("shared/script-failure.md")}
        texts.update({name: opening(name) for name in ALL_SKILLS})
        for where, text in texts.items():
            for word in APP_NAMES:
                with self.subTest(where=where, word=word):
                    self.assertNotIn(word, text)


if __name__ == "__main__":
    unittest.main()

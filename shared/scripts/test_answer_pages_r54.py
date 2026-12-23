"""바141 (r53 11사례×10, 세특 13): 학생부 답변의 기재요령 쪽수 표시.

고1 학생 답변에 중학교판 쪽수 [중 p.88]이 함께 나가고(4번), "[개정-고 슬라이드52]"처럼 정한 꼴이 아닌 표시가 나갔다(1번).
채점자는 표시한 쪽수가 record-guide.md에 있는지 답변으로 확인할 수 없다고 했다(2번)."""
from answer_pages import guide_pages, page_check, student_level
from answer_sources import load_source
from test_make_answer import TABLE, answer, record, run  # noqa: F401  (run은 pytest 도구)

GUIDE = load_source("subject-record").read("references/record-guide.md")
MEMO = "학생A: 고1 통합사회. 일차함수 그래프 발표에서 기울기와 절편의 뜻을 표로 정리해 설명함. 모둠 활동에서 자료의 단위를 하나씩 확인함."


def test_guide_pages_are_read_per_school_level():
    pages = guide_pages(GUIDE)
    assert {"95", "19", "208", "117", "18-19", "18"} <= pages["고"]
    assert {"88", "162"} <= pages["중"] and "88" not in pages["고"]
    assert "52" not in pages["고"]                    # 슬라이드 번호는 쪽수가 아니다


def test_student_level_comes_from_grade_words():
    assert student_level("학생L: 고1 통합사회", "") == "고"
    assert student_level("학생A: 중2 과학", "") == "중"
    assert student_level("학생L: 사회 현상 탐구", "고1 세특은 고등학교 기재요령을 따르므로") == "고"
    assert student_level("학생L: 사회 현상 탐구", "중학교판 쪽수는 달지 않았습니다") is None


def problems(text: str, memo: str = MEMO) -> list[str]:
    return page_check(GUIDE, memo, text)[1]


def test_r53_middle_school_pages_on_a_high_school_answer_are_blocked():
    text = "- 기재요령 쪽수: 세특 작성 원칙 [고 p.95], 글자 수 [고 p.208]. 참고로 중학교판은 [중 p.88], [중 p.162]입니다."
    found = problems(text)
    assert found and any("중 p.88" in problem and "고등학교" in problem for problem in found)


def test_mixed_levels_are_blocked_even_when_the_grade_is_unknown():
    text = "- 기재요령 쪽수: [고 p.95], [중 p.88]"
    assert problems(text, memo="학생L: 사회 현상 탐구 수행평가에서 자료 두 개를 비교함.")


def test_only_the_set_form_is_taken():
    for text in ("- 근거: [개정-고 슬라이드52]", "- 근거: 고 p.95", "- 근거: [초·중·고 p.19]", "- 근거: [고 p.19, p.80]", "- 근거: 고등학교판 95쪽"):
        found = problems(text)
        assert found and any("[고 p." in problem for problem in found), text


def test_pages_not_in_the_guide_are_blocked():
    found = problems("- 근거: [고 p.999]")
    assert found and any("record-guide.md" in problem and "999" in problem for problem in found)


def test_good_pages_pass_and_get_a_tool_checked_line():
    note, found = page_check(GUIDE, MEMO, "- 근거: [고 p.95], [고 p.18-19]. 고1이라 중학교판 쪽수는 달지 않았습니다.")
    assert not found
    assert note and "[고 p.95]" in note and "record-guide.md" in note and "대조" in note
    assert page_check(GUIDE, MEMO, "- 쪽수 없는 답변") == ("", [])


def test_record_answer_blocks_middle_school_page_and_shows_the_checked_line(run):
    bad = record(**{"더 알릴 것": "- 기재요령 쪽수: [고 p.95]. 참고로 중학교판은 [중 p.88]입니다."})
    code, out = run("subject-record", bad, memo=MEMO)
    assert code == 1 and "중 p.88" in out
    good = record(**{"더 알릴 것": "- 기재요령 쪽수: 세특 작성 원칙 [고 p.95]. 고1이라 중학교판 쪽수는 달지 않았습니다."})
    code, out = run("subject-record", good, memo=MEMO.replace("고1 통합사회. ", "고1 수학. "))
    assert code == 0, out
    assert "record-guide.md" in answer(out) and "[고 p.95]" in answer(out)


def test_pages_from_the_skill_reference_files_are_known():
    """[고 p.85]는 record-common-rules.md·record-examples.md에 있고 요약에는 없다. 스킬이 싣는 참고 파일을 그대로 옮긴 쪽수를 막으면 헛막음이다."""
    from answer_record_build import page_sources
    for skill in ("subject-record", "activity-record", "behavior-record"):
        texts = page_sources(load_source(skill))
        assert "85" in guide_pages(texts)["고"], skill
        assert not page_check(texts, MEMO, "- 근거: [고 p.85]")[1], skill
        assert page_check(texts, MEMO, "- 근거: [고 p.999]")[1], skill


def test_pages_of_another_source_are_not_taken_as_guide_pages():
    """"[제주대 2026 평가지침 p.35]"는 기재요령 쪽수가 아니다 (record-behavior-activity.md 12줄)."""
    assert page_check(GUIDE, MEMO, "- 참고: 평가 관점은 [제주대 2026 평가지침 p.35]를 따랐습니다.") == ("", [])
    assert problems("- 근거: [기재요령 고등학교 p.95]")
    assert problems("- 근거: [개정 고 p.95]")


def test_review_cases_r54():
    """코드 검토: '4명 중 1명'은 학년이 아니고, '교과서 p.45'는 기재요령 쪽수가 아니며, '[고 95쪽]'·'[고 P.95]'는 꼴을 벗어난 표시다."""
    assert student_level("학생L: 사회 탐구", "모둠원 4명 중 1명이 발표함.") is None
    assert not page_check(GUIDE, "학생L: 사회 탐구", "모둠원 4명 중 1명이 발표함. 근거: [고 p.95]")[1]
    assert page_check(GUIDE, MEMO, "- 교과서 p.45의 그래프를 활용했습니다.") == ("", [])
    for text in ("- 근거: [고 95쪽]", "- 근거: [고 P.95]"):
        assert problems(text), text

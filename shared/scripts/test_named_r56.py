"""바145 (r54 세특 13 r7): 학생부 답변이 말한 역량 이름과 성취기준 코드를 도구가 대조한다.

답변이 "교과 역량(창의적 사고력, …)은 확인했다"고 썼는데, 채점자는 그 이름이 subject-competencies 표에 있는지 확인할 수 없었다.
쪽수(바141)처럼 도구가 표와 대조해, 표에 없는 이름은 막고 맞으면 대조했다는 줄을 붙인다. 성취기준 코드도 같은 구멍이 있었다
(학생부 답변의 코드는 아무도 대조하지 않았다). [확인 필요]를 단 줄은 확인하지 못했다고 밝힌 것이라 막지 않는다.
"""
from pathlib import Path

from answer_named import code_check, competency_check, known_names

TABLE = (Path(__file__).resolve().parents[1] / "subject-competencies.md").read_text(encoding="utf-8")
R7 = ("- 역량 이름: 2022 개정 고시문에서 공통 교육과정 사회의 교과 역량(창의적 사고력, 비판적 사고력, 문제 해결력 및 의사 결정력, "
      "의사소통 및 협업 능력, 정보 활용 능력)은 확인했지만, 고등 통합사회의 역량 이름은 확인하지 못했습니다 [확인 필요].")


def test_known_names_come_from_the_subject_table_and_the_core_list():
    names = known_names(TABLE)
    assert {"창의적 사고력", "정보 활용 능력", "비판적·창의적 사고 역량", "추론", "영어 의사소통 역량", "공동체 역량"} <= names
    assert "[확인 필요]" not in names and not any("별책" in name for name in names)


def test_r7_names_in_the_table_get_the_tool_line():
    note, problems = competency_check(TABLE, R7)
    assert problems == []
    assert note.startswith("역량 이름 창의적 사고력, 비판적 사고력, 문제 해결력 및 의사 결정력, 의사소통 및 협업 능력, 정보 활용 능력은 도구가")
    assert "subject-competencies.md" in note


def test_a_name_not_in_the_table_is_blocked_unless_marked_unchecked():
    made_up = "- 역량 이름: 교과 역량(창의적 사고력, 사회적 탐구 역량)을 확인했습니다."
    note, problems = competency_check(TABLE, made_up)
    assert note == "" and len(problems) == 1 and "사회적 탐구 역량" in problems[0] and "창의적 사고력" not in problems[0]
    marked = "- 역량 이름: 통합사회의 역량(사회적 탐구 역량)은 표에 없어 확인하지 못했습니다 [확인 필요]."
    assert competency_check(TABLE, marked) == ("", [])


def test_spelling_variants_of_the_same_name_pass():
    for text in ("- 교과 역량: 비판적·창의적 사고 역량, 의사소통 역량", "- 역량 이름: 문제해결 역량, 추론 역량",
                 "- 교과 역량: 비판적⋅창의적 사고 역량"):
        note, problems = competency_check(TABLE, text)
        assert problems == [] and note, text


def test_ordinary_sentences_are_not_read_as_competency_lists():
    for text in ("자료를 비교해 원인을 분석하는 능력을 보임.", "- 역량 이름을 문장에 붙이지 않았습니다.",
                 "- 메모에 역량을 받치는 말이 없어 역량 이름은 쓰지 않았습니다(자료 두 개, 원인 두 가지)."):
        assert competency_check(TABLE, text) == ("", []), text


def test_without_the_table_any_named_competency_is_blocked():
    note, problems = competency_check("", "- 교과 역량: 창의적 사고력")
    assert note == "" and len(problems) == 1


def test_standard_codes_are_checked_against_the_curriculum_files():
    lookup = {"[9과01-01]": "물체의 운동을 관찰한다."}.get
    assert code_check(lookup, "- 성취기준 [9과01-01]을 과제 이해에 참고했습니다.") == (
        "성취기준 코드 [9과01-01]은 도구가 2022 개정 고시문 자료(references/curriculum)와 대조했습니다.", [])
    note, problems = code_check(lookup, "- 성취기준 [10통사01-02]를 참고했습니다.")
    assert note == "" and len(problems) == 1 and "[10통사01-02]" in problems[0]
    assert code_check(lookup, "- 성취기준 [10통사01-02]: 2015 개정 코드라 2022 개정 자료에 없습니다 [확인 필요].") == ("", [])
    assert code_check(lookup, "- 성취기준은 쓰지 않았습니다.") == ("", [])

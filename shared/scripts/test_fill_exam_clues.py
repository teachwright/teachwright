"""한 문항의 이온식이 이온식을 묻는 다른 문항의 본보기가 되는지 본다 (재평가 r2-fix25 문항 1의 10·12번, 2026-12-17)."""
from fill_exam_clues import clue_notes, ion_change_notes, ion_notation_notes

TABLE = {"type": "combo_table", "stem": "전자의 수가 같은 것끼리 짝지은 것은?", "choices": ["㉠, ㉡", "㉠, ㉢"],
         "table": {"head": ["이온", "㉠", "㉡"], "rows": [["이온식", "Cl⁻", "O²⁻"]]}}
CHOOSE = {"type": "paragraphs", "stem": "이때 생긴 이온의 이온식으로 옳은 것은?", "box": ["황 원자(S) 1개가 전자 2개를 얻었다."],
          "choices": ["S²⁻", "S⁻", "S₂⁻", "S⁺", "S²⁺"]}
WRITE = {"type": "written", "stem": "(3) 칼슘 이온의 이온식을 쓰시오.", "box": ["○ 칼슘 이온에는 전자가 18개 있다."]}
PLAIN = {"type": "paragraphs", "stem": "A~C에 대한 설명으로 옳은 것은?", "choices": ["A는 양성자이다.", "B는 전자이다."]}


def test_ion_notation_elsewhere_is_a_clue():
    found = ion_notation_notes([("문항 10", TABLE), ("문항 12", CHOOSE)])
    assert len(found) == 1 and "문항 12" in found[0] and "문항 10(Cl⁻, O²⁻)" in found[0]


def test_two_items_asking_for_notation_show_each_other():
    found = ion_notation_notes([("문항 12", CHOOSE), ("서답형 3", WRITE)])
    assert len(found) == 1 and "서답형 3" in found[0] and "문항 12(" in found[0]


def test_choices_in_one_form_are_not_narrowed():
    """선지가 모두 같은 꼴이면 쓰는 꼴이 단서가 되지 않는다. 지난 시험지의 알림 8건 중 7건이 이런 헛알림이었다."""
    same_form = {**CHOOSE, "choices": ["X²⁻", "X⁻", "X⁺", "X²⁺", "X³⁺"]}
    assert not ion_notation_notes([("문항 10", TABLE), ("문항 11", same_form)])
    letters = {**PLAIN, "choices": ["X²⁺은 양이온이다.", "Y⁻은 음이온이다."]}
    assert not ion_notation_notes([("문항 11", same_form), ("문항 12", letters)])            # 문항마다 X는 다른 원소다


def test_the_same_real_element_elsewhere_is_a_clue():
    sulfur = {**CHOOSE, "choices": ["S²⁻", "S⁻", "S⁺", "S²⁺"]}
    found = ion_notation_notes([("문항 10", {**PLAIN, "box": ["S²⁻과 Na⁺이 들어 있다."]}), ("문항 12", sulfur)])
    assert len(found) == 1 and "문항 10(S²⁻)" in found[0]


def test_no_note_without_both_sides():
    assert not ion_notation_notes([("문항 10", TABLE), ("문항 5", PLAIN)])                 # 이온식을 묻는 문항이 없다
    assert not ion_notation_notes([("문항 12", CHOOSE), ("문항 5", PLAIN)])                # 다른 문항에 이온식이 없다
    assert not ion_notation_notes([("서답형 3", {**WRITE, "box": ["Na⁺"]})])              # 제 자료는 제 단서가 아니다


def test_grid_cells_and_markup_are_read():
    grid = {"type": "grid_table", "stem": "옳게 짝지은 것은?", "rows": [["나트륨", "Na⁺"], ["염소", "Cl⁻"]]}
    assert "문항 3(Na⁺, Cl⁻)" in ion_notation_notes([("문항 3", grid), ("문항 12", CHOOSE)])[0]


def test_bogi_statements_are_read():
    found = ion_notation_notes([("문항 9", {**PLAIN, "bogi": ["Na⁺은 양이온이다."]}), ("문항 12", CHOOSE)])
    assert len(found) == 1 and "문항 9(Na⁺)" in found[0]


# 전체 평가 8회차 문항 1의 11·12번 (2026-12-17): 12번 표의 양성자 16, 전자 18이 11번 갑·을·병의 답을 알려 준다
CHANGE = {"type": "combo_table", "stem": "교사의 질문에 옳게 답한 학생만을 있는 대로 고른 것은?", "choices": ["갑", "병", "갑, 병"],
          "box": ["교사: 칼슘 원자가 칼슘 이온으로 될 때 달라지는 것은?", "갑: 전자의 수가 달라집니다.", "을: 양성자의 수가 달라집니다."]}
COUNTS = {"type": "short_table", "stem": "표는 황(S) 원자가 이온으로 된 입자 X의 양성자 수와 전자 수를 나타낸 것이다. X의 이온식은?",
          "table": {"head": ["입자", "양성자 수", "전자 수"], "rows": [["X", "16", "18"]]}, "choices": ["S²⁻", "S⁻", "S⁺"]}


def test_particle_counts_of_an_ion_give_away_what_changes():
    found = ion_change_notes([("문항 11", CHANGE), ("문항 12", COUNTS)])
    assert len(found) == 1 and "문항 11" in found[0] and "문항 12" in found[0]
    assert found[0] in clue_notes([("문항 11", CHANGE), ("문항 12", COUNTS)])


def test_counts_of_atoms_only_are_not_a_clue():
    atoms = {**COUNTS, "stem": "표는 원자 (가)와 (나)의 양성자 수와 전자 수를 나타낸 것이다. ㉠과 ㉡의 합은?", "choices": ["20", "21"]}
    assert not ion_change_notes([("문항 11", CHANGE), ("문항 6", atoms)])
    assert not ion_change_notes([("문항 5", PLAIN), ("문항 12", COUNTS)])                 # 달라지는 것을 묻는 문항이 없다
    assert not ion_change_notes([("문항 11", {**CHANGE, "table": COUNTS["table"]})])      # 제 자료는 제 단서가 아니다


def test_known_false_alarms_stay_quiet():
    """지난 시험지에서 나온 헛알림 두 벌. 제 자료가 이미 밝혔거나, 어느 원자에서 온 이온인지 알 수 없는 자료다."""
    written = {"type": "written", "stem": "원자 X가 이온이 되는 과정에 대한 설명이 옳지 않은 까닭을 쓰시오.", "box": ["○ X는 전자 1개를 얻어 이온이 되었다."]}
    assert not ion_change_notes([("서답형 3", written), ("문항 12", COUNTS)])
    either = {"type": "written", "stem": "다음은 원자 또는 이온인 (가)와 (나)를 이루는 입자의 수이다.", "box": ["(가) 양성자 11개, 전자 10개"]}
    assert not ion_change_notes([("문항 11", CHANGE), ("서답형 1", either)])


def test_written_item_on_the_change_counts_too():
    written = {"type": "written", "stem": "칼슘 원자가 칼슘 이온이 되는 과정을 전자의 이동으로 설명하시오."}
    assert "서답형 3" in ion_change_notes([("서답형 3", written), ("문항 12", COUNTS)])[0]

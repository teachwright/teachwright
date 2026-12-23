"""r68 문항 1에서 나온 문항 사이 단서와 이름 섞임."""
from fill_exam_clues import element_name_notes, ion_charge_notes
from fill_exam_key import arranged_order
from fill_exam_pairs import _asks_count, _must_fix, _sources
from fill_exam_parse import GRID_TABLE, WRITTEN


def test_a_written_charge_item_is_compared_with_an_item_on_the_same_principle():
    table = {"head": ["입자", "양성자 수", "전자 수"], "rows": [["E", "19", "18"], ["G", "9", "10"]]}
    chosen = {"stem": "표에 대한 설명으로 옳은 것은?", "table": table, "choices": ["E는 양이온이다.", "G는 양이온이다."], "answer": 1}
    written = {"type": WRITTEN, "stem": "이온이 띠는 전하의 종류와 그 까닭을 쓰시오.", "box": ["양성자는 20개이다.", "전자는 18개이다."]}
    notes = ion_charge_notes([("1번", chosen), ("2번", written)])
    assert len(notes) == 1 and notes[0].startswith("2번") and "1번" in notes[0]
    assert not ion_charge_notes([("1번", {"stem": "주기율표의 가로줄은?", "choices": ["족", "주기"]}), ("2번", written)])


def test_two_systems_of_element_names_are_told():
    assert element_name_notes([("1번", {"stem": "소듐을 물에 넣었다."}), ("2번", {"box": ["질산 칼륨 수용액"]})])
    assert not element_name_notes([("1번", {"stem": "나트륨을 물에 넣었다."}), ("2번", {"box": ["질산 칼륨 수용액"]})])
    assert not element_name_notes([("1번", {"stem": "소듐(나트륨)과 나트륨"})])


def test_a_formula_said_to_be_one_particle_tells_where_the_number_goes():
    asked = {"stem": "모형을 나타낸 것은?", "choices": ["CH₄", "CH₈", "2CH₄", "2C₂H₈"], "answer": 3}
    assert _asks_count(asked)
    told = {"stem": "표는 물질의 분자 1개를 화학식으로 나타낸 것이다. 옳은 것은?", "choices": ["XY₂", "X₂Y"], "answer": 1}
    items, sources, _ = _sources([("1번", asked), ("2번", told)])
    assert _must_fix(items, {}, sources)
    items, sources, _ = _sources([("1번", asked), ("2번", {**told, "stem": "표는 물질의 화학식이다. 옳은 것은?"})])
    assert not _must_fix(items, {}, sources)


def test_atom_is_not_found_inside_nucleus():
    rows = [["분자", "이온"], ["원자", "분자"], ["분자", "원자"], ["이온", "분자"]]
    item = {"type": GRID_TABLE, "stem": "입자의 종류를 옳게 짝 지은 것은?", "box": ["(라) 원자핵이 하나뿐이다.", "(마) 단맛이 난다."], "head": ["(라)", "(마)"], "rows": rows, "answer": 2}
    assert [rows[at][0] for at in arranged_order(item)] == ["분자", "분자", "원자", "이온"]


def test_an_atom_model_choice_item_is_not_a_charge_comparison():
    written = {"type": WRITTEN, "stem": "이온이 띠는 전하의 종류와 그 까닭을 쓰시오.", "box": ["양성자는 20개이다.", "전자는 18개이다."]}
    model = {"stem": "원자 모형의 가운데가 띠는 전하는?", "box": ["양성자 구슬 4개", "전자 구슬 4개"], "choices": ["(+)전하", "(−)전하"]}
    assert not ion_charge_notes([("1번", model), ("2번", written)])


def test_two_names_shown_side_by_side_are_not_mixed():
    assert not element_name_notes([("1번", {"stem": "소듐(Na, 나트륨)과 나트륨[소듐]"}), ("2번", {"box": ["질산 칼륨 수용액"]})])


def test_what_the_item_already_shows_is_not_told_by_another():
    told = {"stem": "표는 물질의 분자 1개를 화학식으로 나타낸 것이다. 옳은 것은?", "choices": ["XY₂", "X₂Y"], "answer": 1}
    asked = {"stem": "분자 1개를 화학식으로 나타내면 CH₄이다. 모형을 나타낸 것은?", "choices": ["CH₄", "CH₈", "2CH₄", "2C₂H₈"], "answer": 3}
    items, sources, _ = _sources([("1번", asked), ("2번", told)])
    assert not _must_fix(items, {}, sources)
    weight = {"stem": "분자 1개의 화학식량으로 옳은 것은?", "choices": ["16", "18"], "answer": 1}
    items, sources, _ = _sources([("1번", {**asked, "stem": "모형을 나타낸 것은?"}), ("2번", weight)])
    assert not _must_fix(items, {}, sources)


def test_ion_choices_with_a_number_in_front_are_values():
    choices = ["O₂⁻", "O²⁺", "2O⁻", "O²⁻", "O⁻"]
    order = [choices[at] for at in arranged_order({"stem": "이온을 기호로 나타낸 것은?", "choices": choices, "answer": 4})]
    assert order[-1] == "2O⁻" and order.index("O²⁻") < order.index("O²⁺")
    plain = [one for one in choices if one != "2O⁻"]
    assert order[:-1] == [plain[at] for at in arranged_order({"stem": "이온을 기호로 나타낸 것은?", "choices": plain, "answer": 4})]

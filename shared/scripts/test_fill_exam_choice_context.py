"""선지 순서 점검: 지문에 나온 순서와 이온 전하 순서를 길이(계단식)보다 먼저 보는지 본다 (문항 1 재평가, 2026-12-15)."""
import re

import pytest

from fill_exam_order import choice_order_notes, order_basis_note

BOX = ["(나) 거름종이 가운데에 파란색 용액과 보라색 용액을 한 방울씩 떨어뜨린다.", "파란색은 (−)극 쪽으로, 보라색은 (+)극 쪽으로 이동하였다."]


def notes(choices: list[str], **extra) -> list[str]:
    item = {"type": "paragraphs", "stem": "이 실험에 대한 설명으로 옳은 것은?", "points": 3, "choices": choices, "answer": 1, **extra}
    return choice_order_notes([("문항 1", item)])


def test_passage_order_wins_over_length():
    assert not notes(["파란색 이온은 전하를 띠지 않는 입자이다.", "보라색 이온은 (+)전하를 띤다.",
                      "파란색과 보라색은 같은 전하를 띤다."], box=BOX)


def test_choices_against_passage_order_are_reported():
    found = notes(["보라색 이온은 전하를 띤다.", "파란색 이온은 전하를 띠지 않는다.", "두 이온은 모두 같은 종류의 전하를 띤다."], box=BOX)
    assert len(found) == 1 and "파란색 → 보라색" in found[0] and "계단식" not in found[0]


def test_comparison_goes_after_single_subjects():
    found = notes(["파란색과 보라색은 같다.", "파란색 이온은 움직이지 않는다.", "보라색 이온은 전하를 띠지 않는다."], box=BOX)
    assert len(found) == 1 and "견주는" in found[0]


def test_length_is_still_checked_without_passage_subjects():
    long_first = ["온도가 높아지면 부피가 아주 크게 늘어난다.", "압력이 커진다.", "질량이 줄어든다."]
    assert any("계단식" in note for note in notes(long_first))
    assert any("계단식" in note for note in notes(long_first, box=BOX))


def test_number_subject_in_a_longer_word_is_not_a_passage_subject():
    assert any("계단식" in note for note in notes(["산소는 물에 조금 녹는 기체이다.", "수소는 가볍다.", "질소는 무겁다."],
                                                box=["이산화수소산소계"]))


def test_ion_choices_follow_charge():
    for good in (["X²⁻", "X⁻", "X⁺", "X²⁺"], ["X⁺", "X²⁺", "X⁻", "X²⁻"], ["X²⁻", "X⁻", "X", "X⁺", "X²⁺"]):
        assert not notes(good), good
    found = notes(["X₂", "X⁻", "X⁺", "X²⁺", "X²⁻"])
    assert len(found) == 1 and "전하" in found[0]


def test_grid_rows_with_same_first_cell_stay_together():
    def grid(rows):
        return choice_order_notes([("문항 1", {"type": "grid_table", "stem": "가", "points": 3, "head": ["(가)", "(나)"], "rows": rows, "answer": 1})])
    assert not grid([["분자", "원자"], ["분자", "이온"], ["원자", "분자"]])
    assert any("앞 칸" in note for note in grid([["분자", "원자"], ["원자", "이온"], ["분자", "이온"]]))


def test_unrelated_first_words_are_not_forced_into_passage_order():
    """대상이 나란하지 않은 선지까지 지문 순서로 놓으라고 하지 않는다 (호환 시험 재현 입력에서 확인)."""
    box = ["빛의 세기(lux): 0 / 1000", "기포 수(개): 0 / 2"]
    assert not notes(["기포 수는 변한다.", "빛의 세기가 커지면 늘어난다.", "빛이 없을 때에는 광합성이 일어나지 않는다."], box=box)


def test_subjects_with_object_particles_are_read():
    """"파란색을 띠는 입자는"처럼 을·를이 붙은 대상도 지문 순서를 본다 (문항 1 재평가, 2026-12-15)."""
    stem = "보라색 용액과 파란색 용액을 떨어뜨리고 전류를 흘렸다. 옳은 것은?"
    found = notes(["파란색을 띠는 입자는 (+)전하를 띤다.", "보라색을 띠는 입자는 (+)전하를 띤다.", "파란색을 띠는 입자는 전하를 띠지 않는다."], stem=stem)
    assert len(found) == 1 and "보라색 → 파란색" in found[0]


def test_comma_pairs_are_grouped_by_the_first_word():
    """"엽록체, 산소"처럼 묶은 짝은 길이가 아니라 앞 낱말끼리 붙었는지 본다 (호환 시험 r4)."""
    assert not notes(["엽록체, 산소", "엽록체, 이산화 탄소", "미토콘드리아, 산소", "미토콘드리아, 이산화 탄소", "핵, 이산화 탄소"])
    assert any("앞 칸" in note for note in notes(["엽록체, 산소", "핵, 이산화 탄소", "엽록체, 이산화 탄소"]))


def test_labelled_choices_follow_label_order():
    """표지가 있다고 점검을 건너뛰지 않고 표지 순서를 본다 (전체 평가 2회차 문항 1의 6번)."""
    found = notes(["A와 B는 같은 족 원소이다.", "A와 E는 같은 족 원소이다.", "B와 D는 같은 족 원소이다.", "A와 C는 같은 주기 원소이다.", "D와 E는 같은 주기 원소이다."])
    assert len(found) == 1 and "표지 순서" in found[0]
    for good in (["A와 B는 같다.", "A와 C는 다르다고 할 수 있다.", "A와 E는 같다.", "B와 D는 같다."], ["A, C", "B, D", "C, D", "A, B, D", "B, C, D"],
                 ["㉠은 길고 긴 설명이다.", "㉡은 짧다.", "㉠과 ㉡은 같다."], ["(가)는 크다.", "(나)는 작다.", "(가)와 (나)는 같다."],
                 ["갑은 크다고 말한다.", "을은 작다.", "갑과 을은 모두 옳다."], ["A", "B", "C", "D", "E"]):
        assert not notes(good), good
    assert any("표지 순서" in note for note in notes(["㉡은 짧다.", "㉠은 길다.", "㉠과 ㉡은 같다."]))
    assert any("표지 순서" in note for note in notes(["A와 B는 같다.", "A는 크다.", "B는 작다."]))      # 단독이 먼저


def test_ions_of_different_elements_follow_the_table():
    """표의 이온 순서(Mg²⁺, K⁺, Na⁺, F⁻)를 따른다 (전체 평가 2회차 문항 1의 11번)."""
    table = {"head": ["원소", "입자"], "rows": [["마그네슘", "Mg²⁺"], ["칼륨", "K⁺"], ["나트륨", "Na⁺"], ["플루오린", "F⁻"]]}
    found = notes(["F⁻은 (+)전하를 띤다.", "K⁺은 전하를 띠지 않는다.", "Na⁺은 (-)전하를 띠는 입자이다.", "Mg²⁺의 전하량은 K⁺의 2배이다.",
                   "Na⁺과 F⁻은 같은 종류의 전하를 띤다."], table=table)
    assert len(found) == 1 and "Mg²⁺ → K⁺ → Na⁺ → F⁻" in found[0]


def test_shared_opening_words_are_skipped_before_reading_the_subject():
    """"중심에 흰 구슬만, …"처럼 앞말이 같은 선지도 그 뒤의 대상으로 지문 순서를 본다 (문항 1 재평가, 2026-12-15)."""
    box = ["구슬의 뜻: 빨간 구슬은 양성자, 흰 구슬은 중성자, 파란 구슬은 전자를 나타낸다."]
    white, red = "중심에 흰 구슬만, 주위에 나머지 구슬을 놓는다.", "중심에 빨간 구슬만, 주위에 나머지 구슬을 놓는다."
    both = "중심에 빨간 구슬과 흰 구슬, 주위에 파란 구슬을 놓는다."
    assert any("빨간 → 흰" in note for note in notes([white, red, both], box=box))
    assert not notes([red, white, both], box=box)
    assert any("견주는" in note for note in notes([both, red, white], box=box))


def test_counting_words_are_not_subjects():
    box = ["두 이온과 파란색 이온, 보라색 이온을 떨어뜨렸다."]
    assert not notes(["파란색 이온은 (+)전하를 띤다.", "보라색 이온은 (-)전하를 띤다.", "두 이온은 같은 전하를 띤다."], box=box)


def test_people_labels_follow_their_own_order():
    """갑·을·병은 가나다순이 아니라 갑 → 을 → 병 순이다."""
    assert not notes(["병", "갑, 을", "갑, 병", "을, 병", "갑, 을, 병"]) and not notes(["갑", "을", "병", "갑, 을", "을, 병"])
    assert any("표지 순서" in note for note in notes(["병은 옳다.", "을은 옳다.", "갑은 옳다."]))


def _moved(choices, answer, found):
    """알림이 말한 순서대로 옮긴 선지와 정답."""
    order = ["①②③④⑤".index(mark) for mark in re.search(r"지금 번호로 ([①-⑤]+) 순서", found)[1]]
    return [choices[index] for index in order], order.index(answer - 1) + 1


CASES = [
    ["녹말은 잎의 초록색 부분에서만 만들어진다.", "녹말은 잎에서 만들어진다.", "녹말은 뿌리에서 만들어져 잎으로 옮겨 간다.", "잎은 녹말을 쓴다.", "잎은 희다."],
    ["ㄱ", "ㄴ", "ㄱ, ㄷ", "ㄴ, ㄷ", "ㄱ, ㄴ"],
    ["D와 E는 같다.", "A와 B는 같다.", "C는 크다.", "B는 작다.", "A와 C는 같다."],
    ["30", "10", "20", "50", "40"],
    ["엽록체, 산소", "핵, 산소", "엽록체, 질소", "핵, 질소", "액포, 산소"],
    ["X²⁺", "X⁻", "X⁺", "X²⁻", "X"],
]


@pytest.mark.parametrize("choices", CASES)
def test_order_note_gives_the_exact_move_and_new_answer(choices):
    """문제 13: 글을 고치라고 하지 않고 옮길 순서와 새 정답 번호를 준다. 그대로 따르면 알림이 사라진다."""
    for answer in range(1, 6):
        item = {"type": "combo_table", "stem": "옳은 것은?", "points": 3, "choices": choices, "answer": answer}
        found = choice_order_notes([("문항 1", item)])
        assert len(found) == 1 and "한 글자도 고치지 말고" in found[0] and "오답 길이" not in found[0]
        moved, new = _moved(choices, answer, found[0])
        assert moved[new - 1] == choices[answer - 1] and sorted(moved) == sorted(choices)
        assert f"정답 번호: {'①②③④⑤'[answer - 1]} → {'①②③④⑤'[new - 1]}." in found[0]
        assert not choice_order_notes([("문항 1", {**item, "choices": moved, "answer": new})])


def test_same_word_with_another_particle_is_one_subject():
    """문제 14: "광합성은"과 "광합성에"를 다른 대상으로 보지 않는다."""
    found = notes(["광합성에 필요한 물질은 물이다.", "광합성은 잎의 세포에서 주로 일어난다.", "광합성에 쓰이는 에너지는 빛에너지이며 잎이 받는다."],
                  box=["광합성은 빛에너지를 쓴다."])
    assert not any("지문에" in note for note in found)


def test_answer_number_notes_ask_to_solve_again():
    item = {"type": "combo_table", "stem": "가", "points": 3, "choices": ["가", "나나", "다다다", "라라라라", "마마마마마"], "answer": 3}
    found = choice_order_notes([(f"문항 {n}", item) for n in range(1, 6)])
    assert "맞는 답이 하나뿐인지" in found[-1]


def test_label_ranges_come_after_single_labels():
    """"(가)~(라) 중 양이온은"은 모두를 묶는 선지라 맨 뒤다."""
    assert not notes(["(가)는 음이온이다.", "(나)는 (+)전하를 띤다.", "(다)는 음이온이다.", "(라)의 전하는 +2이다.", "(가)~(라) 중 양이온은 3가지이다."])
    assert any("표지 순서" in note for note in notes(["A~C는 모두 같다.", "A는 크다.", "B는 작다.", "A와 B는 같다."]))


def test_whole_and_comparing_choices_follow_the_single_ones():
    """종합·단독·종합·비교·단독으로 섞인 채 나온 문항 (재평가 r2-fix8, 2026-12-15)."""
    from fill_exam_order import _wanted_order
    choices = ["함량이 많은 이온일수록 이온 1개가 띠는 전하의 양이 많다.", "K⁺은 전기적으로 중성이다.", "세 이온이 띠는 전하의 종류는 모두 같다.",
               "이온 1개가 띠는 전하의 양은 Ca²⁺이 K⁺의 2배이다.", "F⁻은 (+)전하를 띠는 이온이다."]
    assert _wanted_order(choices, "표는 이온의 함량이다. Ca²⁺ K⁺ F⁻ 20.0 1.5 0.2")[1] == [1, 4, 3, 2, 0]


def test_listed_names_follow_count_then_the_table():
    from fill_exam_order import _wanted_order
    context = "잘못 분류한 것은? 원소 O₂, Fe, HCl 화합물 NH₃, N₂, CH₄"
    assert _wanted_order(["N₂", "HCl", "O₂, N₂", "N₂, HCl", "NH₃, HCl"], context)[1] == [1, 0, 2, 4, 3]
    assert "계단식" in _wanted_order(["N₂", "Ne", "O₂, N₂", "N₂, Ne", "NH₃, Ne"], context)[0]


def test_a_single_label_that_compares_goes_after_the_single_ones():
    """"A는 C와 성질이 같다"를 A만 말하는 선지로 세어 B, C보다 앞에 두었다 (재평가 r2-fix9, 2026-12-15)."""
    from fill_exam_order import _wanted_order
    choices = ["A는 원소이다.", "A는 C와 성질이 같다.", "B는 화합물이다.", "C는 원소이다.", "B와 C는 같은 물질이다."]
    assert _wanted_order(choices, "")[1] == [0, 2, 3, 1, 4]
    assert not notes(["A는 물을 녹인다.", "B는 CaCl₂로 고친다.", "C는 C₄H로 고친다."])       # 낱말 속 글자는 표지가 아니다
    assert not notes(["㉠ 산소, ㉡ 구리", "㉠ 산소, ㉡ 칼륨", "㉠ 질소, ㉡ 구리"])


def ordered(choices, context=""):
    from fill_exam_order import _wanted_order
    return [choices[index] for index in _wanted_order(choices, context)[1]]


def test_names_from_the_passage_follow_the_passage():
    """표의 원소 이름이 글자 폭 순으로 놓였다 (재평가 r2-fix10, 2026-12-15)."""
    table = "원소 양성자 수 수소 1 산소 8 플루오린 9 네온 10 칼륨 19"
    assert ordered(["수소", "산소", "네온", "칼륨", "플루오린"], table) == ["수소", "산소", "플루오린", "네온", "칼륨"]
    assert ordered(["이산화 탄소", "산소", "물"], "산소가 나온다.") == ["물", "산소", "이산화 탄소"]          # 하나만 나오면 근거가 아니다


def test_formulas_of_the_same_elements_follow_their_counts():
    assert ordered(["CH₄", "CH₈", "C₄H", "C₂H₄", "C₂H₈"]) == ["CH₄", "CH₈", "C₂H₄", "C₂H₈", "C₄H"]
    assert ordered(["2CH₄", "C₂H₈", "CH₄"]) == ["CH₄", "C₂H₈", "2CH₄"]
    assert ordered(["H₂O₂", "CO", "NH₃"]) == ["CO", "NH₃", "H₂O₂"]                                # 원소가 다르면 폭


def test_same_frame_choices_follow_their_numbers():
    assert ordered(["2주기 17족", "1주기 18족", "2주기 2족"]) == ["1주기 18족", "2주기 2족", "2주기 17족"]
    assert ordered(["x=2, y=3", "x=1, y=4", "x=10, y=0"]) == ["x=1, y=4", "x=2, y=3", "x=10, y=0"]
    assert ordered(["2 : 1", "1 : 2", "1 : 1"]) == ["1 : 1", "1 : 2", "2 : 1"]
    assert ordered(["+9", "0", "−4", "+4"]) == ["−4", "0", "+4", "+9"]
    assert ordered(["1/2", "1/3", "2"]) == ["1/3", "1/2", "2"]


def test_label_named_without_comparing_does_not_move_the_choice():
    """바른 순서로 쓴 선지를 도구가 (가)와 (나) 뒤로 옮겼다 (재평가 r2-fix13, 2026-12-16)."""
    good = ["(가)는 전자로만 이루어져 있다.", "(가)는 양성자로 이루어져 있다.", "(나)는 질량이 크다.", "(나)는 (가)의 안쪽에 모여 있다.", "(가)와 (나) 사이는 비어 있다."]
    assert ordered(good) == good
    assert ordered(["A는 C와 성질이 같다.", "B는 A보다 크다.", "A는 금속이다.", "C는 기체이다."]) == ["A는 금속이다.", "C는 기체이다.", "A는 C와 성질이 같다.", "B는 A보다 크다."]


def test_label_of_another_kind_is_not_a_comparison():
    """"㉠의 수가 11개인 원자는 (다)와 같은 원소이다"는 ㉠만 말한다. 바른 순서를 도구가 섞었다 (전체 평가 3회차, 2026-12-16)."""
    good = ["㉠은 중성자이다.", "㉠의 수가 11개인 원자는 (다)와 같은 원소이다.", "㉡은 양성자이다.", "㉡의 수로 원소의 종류를 구별한다.", "㉡의 수가 12개인 원자는 (다)와 같은 원소이다."]
    assert ordered(good) == good
    assert ordered(["A는 (가)보다 (나)에 많다.", "B는 (가)에만 있다.", "A는 B와 성질이 같다."]) == ["A는 (가)보다 (나)에 많다.", "B는 (가)에만 있다.", "A는 B와 성질이 같다."]


def test_labels_are_kept_in_order_when_one_choice_has_no_label():
    """표지 없는 선지 하나 때문에 표지 순서를 길이 순으로 섞었다 (재평가 r2-fix15, 2026-12-16)."""
    good = ["A는 중성자이다.", "B는 전자이다.", "B는 원자핵 바깥에 있다.", "C는 원자핵 주위에서 움직인다.", "원자핵은 A와 C로 이루어져 있다."]
    assert ordered(good) == good
    assert ordered([good[1], good[0], *good[2:]]) == good


def test_x_y_z_are_labels_too():
    """X·Y·Z를 표지로 몰라 Z, X, Y 순서로 섞었다 (재평가 r2-fix15, 2026-12-16)."""
    good = ["X는 원소이다.", "Y는 화합물이다.", "Z는 원소이다.", "X와 Y는 같은 물질이다.", "Y와 Z는 모두 화합물이다."]
    assert ordered(good) == good


def test_one_label_among_plain_choices_is_not_a_label_order():
    plain = ["A는 물이다.", "산소는 물보다 무겁다고 할 수 있다.", "물은 얼음이다.", "공기는 여러 기체가 섞인 것이다."]
    assert ordered(plain) == sorted(plain, key=len)


def basis(choices: list[str], **extra) -> list[str]:
    item = {"type": "paragraphs", "stem": "화학식으로 옳은 것은?", "points": 3, "choices": choices, "answer": 1, **extra}
    return order_basis_note([("문항 3", item)])


def test_formula_order_that_is_not_by_length_is_explained():
    choices = ["NH₃", "N₂H₆", "2NH", "2NH₃", "2N₃H"]
    found = basis(choices)
    assert not notes(choices) and len(found) == 1
    assert "문항 3(화학식의 계수, 원자 수 순서)" in found[0] and "고칠 것은 없습니다" in found[0]


def test_order_that_is_plain_to_see_is_not_explained():
    assert not basis(["짧다.", "조금 더 길다.", "이 가운데 가장 길다."])
    assert not basis(["CH₄", "C₂H₄", "2C₂H₄"])                       # 짧은 것부터와 같다
    assert not basis(["ㄱ", "ㄴ", "ㄱ, ㄴ"]) and not basis(["10", "9", "8"])
    assert not basis(["NH₃", "N₂H₆", "2NH", "2NH₃"], keep_order="선생님이 정해 줌")

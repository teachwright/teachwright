"""과목별 견본 시험(2026-12-27)을 만들며 고친 곳의 시험: 선지 순서, 수식 폭, 선지 배치."""

from fill_exam_key import basis_line, basis_of
from fill_exam_text import auto_layout
from make_hwpx_equation import equation_width


def _item(choices, **more):
    return {"type": "combo_table", "stem": "옳은 것은?", "choices": choices, "answer": 1, **more}


def test_a_range_of_names_does_not_set_the_order():
    choices = ["Ⅰ에서 처음 만들어졌다.", "Ⅱ에서 처음 만들어졌다.", "Ⅲ에서 처음 만들어졌다."]
    item = _item(choices, stem="Ⅰ~Ⅲ에 대한 설명으로 옳은 것은?", order_by="대상", targets=["Ⅱ", "Ⅰ", "Ⅲ"], box=["Ⅱ는 강가에 있다.", "Ⅰ은 산에 있다.", "Ⅲ은 섬이다."])
    assert "Ⅱ → Ⅰ → Ⅲ" in basis_line(1, item)


def test_a_root_is_not_read_as_the_number_before_it():
    item = _item(["4 m", "6 m", "4{{sqrt 3}} m", "{{6 sqrt 3}} m", "12 m"], order_by="값", steps=[1, 2, 3, 4, 5])
    assert basis_of(item).name == "값" and basis_of(item).by_ai


def test_underlined_words_are_in_the_order_of_the_passage():
    item = _item(["late", "sleepy", "easy", "faster", "fresh"], box=["I slept ① __late__. I was ② __sleepy__. It was ③ __easy__. It got ④ __faster__. I feel ⑤ __fresh__."])
    assert basis_line(4, item) == "4번: 자료에 나온 순서"


def test_underlined_words_in_kana_and_kanji_are_in_the_order_of_the_passage():
    item = _item(["友達と", "映画館へ", "映画館で", "公園で", "学校を"], box=["① __友達と__ ② __映画館へ__ 行きました。③ __映画館で__ 見ました。④ __公園で__ 話しました。⑤ __学校を__ 行きました。"])
    assert basis_line(4, item) == "4번: 자료에 나온 순서"


def test_wide_equations_take_a_wider_layout():
    assert auto_layout(_item(["{{sqrt 2}}"] * 5)) == "1x5"
    assert auto_layout(_item(["{{12 sqrt 3 + 10 sqrt 5}} m"] * 5)) != "1x5"


def test_a_two_letter_sign_is_one_sign():
    assert abs(equation_width("x >= -2") - equation_width("x ge -2")) < 200
    assert equation_width("vec AB") < equation_width("AB") + 300


def test_signs_and_spaces_get_a_wider_text_box():
    from fill_exam_figure import Part, _text_frame, _wide
    for words in ("i <= n", "i ← i + 1", "s ← s + i * i"):
        size = 1000
        width = _text_frame(Part("text", ((0, 0),), text=words, size=10.0), 100.0)[2]
        assert width > _wide(words, size) * 1.25          # 좁으면 마지막 낱말이 다음 줄로 밀려 보이지 않는다

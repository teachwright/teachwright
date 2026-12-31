"""정답 번호 점검 (Codex 호환 시험 문제 30, 2026-12-16: 정답은 ② 엽록체인데 교사용에 "① 핵"이 나오고 알림이 없었다)."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import apply_answer_review
import check_worksheet_answers as answers
import check_worksheet_choice as check
import check_worksheet_json
import convert_frame
import make_worksheet

ORGANELLES = {"kind": "선택형", "text": "광합성이 주로 일어나는 세포의 구조는?", "options": ["핵", "엽록체", "세포막", "액포"],
              "explain": "엽록체에는 광합성 색소가 있어 광합성이 주로 일어난다."}


def concept(*questions, lines=("식물은 빛을 이용한다.",)):
    return {"subject": "과학", "unit": "식물과 에너지", "title": "양분을 만드는 과정", "goal": ["과정을 설명할 수 있다."],
            "topics": [{"title": "과정", "rows": [{"label": "핵심", "lines": list(lines)}]}], "questions": list(questions)}


def activity(*parts):
    return {"subject": "과학", "unit": "식물", "title": "활동", "activities": [{"title": "확인", "parts": list(parts)}]}


def saved(tmp_path, doc):
    path = tmp_path / "in.json"
    path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    return path


# ---------- 막는 것 ----------

@pytest.mark.parametrize("doc", [
    concept({**ORGANELLES, "answer": 1}),
    activity({"kind": "question", "number": 1, "item": {**ORGANELLES, "answer": 1}}),
    activity({"kind": "columns", "cols": [[{"kind": "text", "text": "글"}],
                                          [{"kind": "question", "number": 1, "item": {**ORGANELLES, "answer": 1}}]]}),
])
@pytest.mark.parametrize("flags", [[], ["--teacher"]])
def test_answer_counted_from_zero_makes_no_file(tmp_path, capsys, doc, flags):
    target = tmp_path / "학습지.hwpx"
    assert make_worksheet.main([str(saved(tmp_path, doc)), str(target), *flags]) == 1
    told = capsys.readouterr().err
    assert not target.exists()
    assert "① 핵" in told and "② 엽록체" in told and "첫 보기가 1" in told


@pytest.mark.parametrize("answer", [0, 5, -1, "엽록체", "②", "2", True, 1.5, [2], float("nan"), float("inf")])
def test_answer_that_is_not_an_option_number_is_blocked(answer):
    problems = check.answer_problems(concept({**ORGANELLES, "answer": answer}))
    assert len(problems) == 1 and "1~4" in problems[0] and "questions[1]" in problems[0]


@pytest.mark.parametrize("item", [
    {"options": ["가열", "냉각"], "answer": 1, "explain": "그래서 정답은 ②이다."},                  # 해설이 다른 번호를 말함
    {"options": ["물관", "핵", "체관"], "answer": 1, "explain": "핵에는 유전 물질이 들어 있다."},        # 한 글자 보기
    {"options": ["가열", "냉각"], "answer": 1, "explain": "정답은 2번이다."},
    {"options": [12, 24], "answer": 1, "explain": "정답은 ②이다."},                               # 숫자로 적은 보기
    {"options": ["120 g", "12 g"], "answer": 1, "explain": "밀도와 부피를 곱하면 12 g이다."},
    {"options": ["이산화 탄소", "산소"], "answer": 2, "explain": "광합성에는 이산화 탄소가 필요하다."},
    {"options": ["**탄소**", "산소"], "answer": 1, "explain": "호흡에 쓰이는 기체는 **산소**이다."},
    {"kind": "O·X", "answer": "맞음"},
    {"kind": "O·X", "answer": 1},
])
def test_other_wrong_answers_are_blocked(item):
    assert len(check.answer_problems(concept({"kind": "선택형", "text": "문항", **item}))) == 1


def test_two_answers_are_told_to_become_one():
    assert "답이 둘" in check.answer_problems(concept({**ORGANELLES, "answer": "②, ④"}))[0]


@pytest.mark.parametrize("doc", [{"topics": 5}, {"activities": "글"}, {"topics": [None]}, {"questions": [{"options": [None, 1], "answer": 1, "explain": 3}]}])
def test_odd_shapes_do_not_crash(doc):
    assert check.answer_problems(doc) == [] and check.empty_leads(doc) == []


def test_word_box_answer_must_be_a_word_not_a_number():
    box = {"kind": "choices", "items": ["핵", "엽록체"]}
    assert check.answer_problems(activity({**box, "answer": 1}))
    assert check.answer_problems(activity({**box, "answer": ["핵", 2]}))
    assert check.answer_problems(activity({**box, "answer": "엽록체"})) == []
    assert check.answer_problems(activity({"kind": "choices", "items": [1, 2], "answer": 2})) == []


# ---------- 정답 보기의 글 (문제 35) ----------

@pytest.mark.parametrize("text", ["핵", "미토콘드리아"])
def test_answer_text_that_differs_from_the_number_is_blocked(text):
    found = check.answer_problems(concept({**ORGANELLES, "answer": 2, "answer_text": text}))
    assert len(found) == 1 and "answer_text" in found[0] and "② 엽록체" in found[0]


def test_options_that_differ_only_in_spacing_are_told_apart():
    item = {"kind": "선택형", "text": "띄어쓰기가 바른 것은?", "options": ["할수 있다", "할 수 있다"], "answer_text": "할 수 있다"}
    assert len(check.answer_problems(concept({**item, "answer": 1}))) == 1
    assert check.answer_problems(concept({**item, "answer": 2})) == []


@pytest.mark.parametrize("options, answer, text, sound", [
    (["할수 있다", "할 수 있다", "할수있다"], 1, "② 할 수 있다", False),
    (["13번 염색체", "21번 염색체"], 1, "21번염색체", False),
    (["13번 염색체", "21번 염색체"], 2, "21번염색체", True),
    (["1번", "2번", "3번"], 1, "③ 3번", False),
    (["핵", "엽록체"], 1, "② 핵", False),
    (["O₂", "CO₂"], 2, "CO2", True),
    (["20℃", "25℃"], 2, "25°C", True),
    (["It is", "It’s"], 2, "It's", True),
    (["핵", "엽록체"], 2, "엽록체 [확인 필요]", True),
])
def test_answer_text_forms(options, answer, text, sound):
    item = {"kind": "선택형", "text": "문항", "options": options, "answer": answer, "answer_text": text}
    assert (check.answer_problems(concept(item)) == []) is sound


def test_answers_left_doubtful_by_review_do_not_block():
    """answer-review.md 대로 "확인 필요"로 넘긴 답이 파일을 막으면 표시를 지우게 된다."""
    assert check.answer_problems(concept({"kind": "O·X", "text": "문항", "answer": "O [확인 필요]"})) == []


def test_other_tools_know_answer_text():
    """답 노출 점검은 교사용 글로 보고, 검토 도구는 번호와 함께 고칠 수 있고, 틀 변환은 버리지 않는다."""
    doc = concept({**ORGANELLES, "answer": 2, "answer_text": "24 cm", "options": ["12 cm", "24 cm"], "explain": ""})
    assert answers.answer_leaks(doc) == []
    assert any(path.endswith("answer_text") for path in apply_answer_review.answer_paths(doc))
    parts, _ = convert_frame.convert_frame_core.choice({"items": [{"text": "문항", "options": ["가열", "냉각"], "answer": 1, "answer_text": "냉각"}]}, {}, False)
    assert len(check.answer_problems(activity(*parts))) == 1


@pytest.mark.parametrize("text", ["엽록체", "② 엽록체", "**엽록체**.", "2번 엽록체", "", None])
def test_answer_text_that_matches_or_is_missing_passes(text):
    assert check.answer_problems(concept({**ORGANELLES, "answer": 2, "answer_text": text})) == []


def test_teacher_run_tells_answers_back_with_option_text(tmp_path, capsys):
    source = str(saved(tmp_path, concept({**ORGANELLES, "answer": 2, "answer_text": "엽록체"})))
    assert make_worksheet.main([source, str(tmp_path / "학생용.hwpx")]) == 0
    assert "엽록체" not in capsys.readouterr().err
    assert make_worksheet.main([source, str(tmp_path / "교사용.hwpx"), "--teacher"]) == 0
    assert "정답 확인" in (told := capsys.readouterr().err) and "② 엽록체" in told


# ---------- 막지 않는 것 ----------

@pytest.mark.parametrize("item", [
    {"answer": 2},
    {"answer": None},                                                                     # 답이 빠진 것은 "주의"로 따로 알린다
    {"answer": ""},
    {"answer": 1, "explain": "핵에는 유전 물질이 있고, 엽록체에서는 광합성이 일어난다."},           # 정답도 말함
    {"answer": 1, "explain": "세포막과 액포에는 없다. 엽록체에도 없다."},                        # 다른 보기를 둘 넘게 말함
    {"answer": 1, "explain": "유전 물질이 들어 있는 곳이다."},                                  # 보기를 말하지 않음
    {"answer": 1, "explain": ""},
    {"options": ["6", "24"], "answer": 2, "explain": "6에 4를 곱한다."},                       # 한 글자 수는 식 어디에나 나온다
    {"options": ["12 cm²", "24 cm²"], "answer": 2, "explain": "12 cm²의 2배이므로 24이다."},       # 정답의 수를 말함
    {"options": ["ㄱ, ㄴ", "ㄴ, ㄷ"], "answer": 1, "explain": "ㄴ, ㄷ 가운데 ㄷ은 틀리다."},          # 기호뿐인 보기
    {"answer": 2, "explain": "엽록체에서 광합성이 일어난다. 오답 ①은 유전 물질이 든 곳이다."},
    {"answer": 2, "explain": "정답은 ②이다. 오답은 ①, ③이다. 엽록체에 색소가 있다."},
    {"answer": 2, "explain": "정답은 ①이 아니라 ②이다. 엽록체이다."},
    {"options": ["12", "24"], "answer": 1, "explain": "나눗셈의 답이 2번 모두 12로 같다."},
    {"options": ["빛이 필요하다.", "밤에만 일어난다."], "answer": 2, "explain": "빛이 필요하다. 밤에만 일어난다는 설명은 옳지 않다."},
    {"options": ["He is", "She is"], "answer": 2, "explain": "주어가 여자이므로 she is를 쓴다. He is는 남자에게 쓴다."},
    {"options": ["수", "당", "송", "원"], "answer": 2, "explain": "3성 6부가 완성된 나라임을 알 수 있다. 다른 나라로 볼 수는 없다."},
])
def test_sound_items_pass(item):
    assert check.answer_problems(concept({**ORGANELLES, **item})) == []


def test_number_may_be_a_whole_float_and_ox_may_be_lower_case():
    assert check.answer_problems(concept({**ORGANELLES, "answer": 2.0}, {"kind": "O·X", "text": "문항", "answer": "x"})) == []


def test_missing_answer_still_makes_the_student_file(tmp_path):
    item = {key: value for key, value in ORGANELLES.items() if key != "explain"}
    target = tmp_path / "학생용.hwpx"
    assert make_worksheet.main([str(saved(tmp_path, concept(item))), str(target)]) == 0
    assert target.exists()


# ---------- 다른 도구와 앱 디자인 학습지 ----------

def test_check_commands_report_the_wrong_number(tmp_path, capsys):
    source = str(saved(tmp_path, concept({**ORGANELLES, "answer": 1})))
    assert answers.main([source]) == 1
    assert "② 엽록체" in capsys.readouterr().out
    assert check_worksheet_json.main([source]) == 0
    told = capsys.readouterr().err
    assert "확인 필요" in told and "② 엽록체" in told and "고칠 곳이 없어요" not in told


@pytest.mark.parametrize("block, value", [("choice", 4), ("ox", "맞음")])
def test_frame_conversion_does_not_drop_a_wrong_answer(block, value):
    """틀 변환이 범위를 벗어난 번호를 말없이 버려, 교사용에 답이 빠진 채 나왔다."""
    data = {"items": [{"text": "문항", "options": ["가열", "냉각", "압축"], "answer": value}]} if block == "choice" \
        else {"items": ["물은 100 ℃에서 끓는다."], "answers": [value]}
    parts, _ = getattr(convert_frame.convert_frame_core, block)(data, {}, False)
    assert check.answer_problems(activity(*parts))


# ---------- "다음과 같다"만 남은 글 (문제 31) ----------

LEAD = "물질의 관계를 화살표로 나타내면 다음과 같다."


@pytest.mark.parametrize("doc, count", [
    (concept(lines=["빛이 필요하다.", LEAD]), 1),
    (concept(lines=[LEAD, "물 → [[포도당]]"]), 0),
    (activity({"kind": "text", "text": "관계는 아래와 같습니다."}), 1),
    (activity({"kind": "text", "text": LEAD}, {"kind": "lines", "count": 2}), 0),
])
def test_lead_sentence_with_nothing_after_it(doc, count):
    assert len(check.empty_leads(doc)) == count


def test_empty_lead_is_told_but_not_blocked(tmp_path, capsys):
    source = saved(tmp_path, concept(lines=[LEAD]))
    for flags in ([], ["--teacher"]):
        assert make_worksheet.main([str(source), str(tmp_path / "o.hwpx"), *flags]) == 0
        assert "확인 필요" in (told := capsys.readouterr().err) and "다음과 같다" in told


@pytest.mark.parametrize("explain", ["빛에너지로 양분을 만드는 곳이다. 미토콘드리아에서는 호흡이 일어난다.", "엽록체이다. 정답이 ④라고 생각하기 쉽다."])
def test_matching_answer_text_turns_the_explanation_guess_into_a_note(explain):
    """정답의 글이 번호와 맞으면 해설만 보고 막지 않는다 (2026-12-17 검토)."""
    item = {**ORGANELLES, "options": ["핵", "엽록체", "세포벽", "미토콘드리아"], "answer": 2, "explain": explain}
    assert check.answer_problems(concept(item))
    stated = concept({**item, "answer_text": "엽록체"})
    assert not check.answer_problems(stated) and len(check.answer_notes(stated)) == 1 and "④" in check.answer_notes(stated)[0]


def test_two_options_with_the_right_answer_are_refused():
    """9시 20분이 ①과 ②에 모두 있었다 (Codex, 2026-12-30)."""
    item = {"kind": "선택형", "text": "9시 12분에서 8분 뒤는?", "options": ["9시 20분", "9시  20분", "9시 21분"], "answer": 1}
    assert any("둘 이상" in line for line in check.answer_problems(concept(item)))
    assert not check.answer_problems(concept({**item, "options": ["9시 20분", "9시 22분", "9시 21분"]}))


def test_set_braces_make_options_different():
    item = {"kind": "선택형", "text": "1과 2를 원소로 갖는 집합의 표기는?", "options": ["{1, 2}", "1, 2", "(1, 2)"], "answer": 1}
    assert not check.answer_problems(concept(item))
    assert check.answer_problems(concept({**item, "options": ["{{x=1}}", "x=1", "x=2"]}))

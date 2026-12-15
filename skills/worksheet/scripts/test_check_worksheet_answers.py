"""학생용 답 노출 점검 (2026-12-15 품질 평가 학습지 3건: 이름표·제목·예시로 답이 보이던 것)."""
import json

import pytest

import check_worksheet_answers as check
import make_worksheet


def activity_doc(title="식물의 양분 만들기", second="엽록체에는 초록색 색소가 있다.", standards=None):
    return {"subject": "과학", "unit": "식물과 에너지", "title": title, "goal": "양분을 만드는 과정을 설명할 수 있다.",
            "standards": standards or [], "activities": [{"title": "빈칸에 알맞은 말을 쓰세요.", "parts": [
                {"kind": "text", "text": "식물이 빛에너지로 양분을 만드는 과정을 [[광합성]]이라고 한다."},
                {"kind": "text", "text": second}]}]}


def concept_doc(label="첫째", example="{{x+y=8}}, {{x-y=2}} → {{x=5}}, {{y=3}}"):
    return {"subject": "사회", "unit": "민주주의", "title": "민주주의의 기본 정신", "goal": ["기본 정신을 말할 수 있다."],
            "topics": [{"title": "기본 정신", "rows": [
                {"label": label, "lines": ["성별·재산 때문에 차별받지 않음 → [[평등]]"]},
                {"label": "예", "lines": [example]}]}],
            "questions": [{"kind": "선택형", "text": "사례와 관계 깊은 정신을 고르세요.", "options": ["평등", "자유"],
                           "answer": 1},
                          {"kind": "단답형", "text": "{{x+y=5}}, {{x-y=1}}을 푸시오.", "answer": "x=3, y=2"}]}


@pytest.mark.parametrize("doc, word", [
    (activity_doc(title="광합성 형성평가"), "광합성"),                                  # 제목 (평가 worksheet #5)
    (activity_doc(second="광합성은 엽록체에서 일어난다."), "광합성"),                       # 다른 문장 (평가 worksheet #5)
    (concept_doc(label="평등"), "평등"),                                                # 이름표 (평가 worksheet #3)
])
def test_blank_answer_visible_elsewhere_is_reported(doc, word):
    leaks = check.answer_leaks(doc)
    assert any(f"'{word}'" in leak for leak in leaks)


def test_worked_example_that_solves_a_question_is_reported():
    """개념 예시가 문항을 그대로 풀어 답이 보이면 알린다 (평가 worksheet #4)."""
    leaks = check.answer_leaks(concept_doc(example="{{x+y=5}}, {{x-y=1}} → {{x=3}}, {{y=2}}"))
    assert any("'x=3y=2'" in leak for leak in leaks)


def test_clean_sheet_passes_and_choices_and_standards_do_not_count():
    """보기(선택지)와 학생용에 나오지 않는 성취기준에 답 낱말이 있어도 드러난 것이 아니다."""
    assert check.answer_leaks(concept_doc()) == []
    assert check.answer_leaks(activity_doc(standards=["[9과12-01] 광합성 과정을 이해한다."])) == []


def test_one_letter_and_teacher_only_answers_are_ignored():
    doc = {"title": "해 찾기", "activities": [{"title": "t", "parts": [
        {"kind": "text", "text": "방정식을 참이 되게 하는 값을 [[해]]라고 한다.", "explain": "해의 뜻"}]}]}
    assert check.answer_leaks(doc) == []


def build(tmp_path, doc, name="s.hwpx"):
    source = tmp_path / "in.json"
    source.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    out = tmp_path / name
    assert make_worksheet.main([str(source), str(out)]) == 0
    return source, out


@pytest.mark.parametrize("doc, leaked", [
    (activity_doc(title="광합성 형성평가"), True),
    (concept_doc(label="평등"), True),
    (concept_doc(example="{{x+y=5}}, {{x-y=1}} → {{x=3}}, {{y=2}}"), True),
    (activity_doc(), False),
    (concept_doc(), False),
])
def test_built_student_file_fails_when_an_answer_remains(tmp_path, capsys, doc, leaked):
    """만든 학생용 hwpx 에서도 찾고, 명령은 답이 보이면 FIX·종료 코드 1이다."""
    source, out = build(tmp_path, doc)
    made = capsys.readouterr().err
    assert bool(check.hwpx_leaks(doc, out)) is leaked
    assert ("확인 필요: 학생용에" in made) is leaked          # make_worksheet.py 도 학생용을 만들 때 알린다
    code = check.main([str(source), str(out)])
    printed = capsys.readouterr().out
    assert code == (1 if leaked else 0)
    assert printed.strip().endswith("RESULT: FIX" if leaked else "RESULT: PASS")


def test_teacher_file_is_not_checked_for_leaks(tmp_path, capsys):
    source = tmp_path / "in.json"
    source.write_text(json.dumps(activity_doc(title="광합성 형성평가"), ensure_ascii=False), encoding="utf-8")
    assert make_worksheet.main([str(source), str(tmp_path / "t.hwpx"), "--teacher"]) == 0
    assert "학생용에" not in capsys.readouterr().err


def test_usage_and_unreadable_file(tmp_path):
    assert check.main([]) == 2
    bad = tmp_path / "bad.json"
    bad.write_text("{", encoding="utf-8")
    assert check.main([str(bad)]) == 2


def test_choice_answer_shown_in_a_later_hint_is_reported():
    """선택형 정답 보기를 뒤 문항 풀이 첫머리가 보이면 알린다 (2026-12-15 재평가 worksheet #4)."""
    doc = {"title": "연립방정식", "questions": [
        {"kind": "선택형", "text": "알맞은 식을 고르세요.", "options": ["2x+(x+1)=7", "2x-(x+1)=7"], "answer": 1},
        {"kind": "단답형", "text": "풀어 보세요.", "starter": "2x+(x+1)=7 에서 시작", "answer": "x=2"}]}
    assert any("'2x+(x+1)=7'" in leak for leak in check.answer_leaks(doc))
    doc["questions"][1]["starter"] = "괄호를 먼저 푼다"
    assert check.answer_leaks(doc) == []

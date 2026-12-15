"""교사용 정답과 채점 기준·해설의 값 견주기 (2026-12-15 재평가 worksheet #4: 정답 a=3, b=2 / 채점 기준 a=2, b=3)."""
import json

import pytest

import check_worksheet_answers as command
import check_worksheet_criteria as check
import make_worksheet

SWAPPED = {"text": "연립방정식 ax+by=7, bx+ay=8의 해가 x=1, y=2일 때, 상수 a, b의 값을 구하세요.",
           "answer": "해를 넣으면 a+2b=7, b+2a=8. 첫째 식×2−둘째 식: 3b=6, b=2, a=3.",
           "point": "a, b에 대한 연립방정식을 세우면 부분 점수, a=2, b=3을 구하면 만점."}


def sheet(**item):
    return {"title": "연립방정식", "questions": [{"kind": "서술형", "text": "풀어 보세요.", **item}]}


def test_swapped_values_in_point_are_reported():
    messages = check.criteria_conflicts({"title": "연립방정식", "challenge": SWAPPED})
    assert len(messages) == 2
    assert "challenge" in messages[0] and "채점 기준" in messages[0]
    assert any("a=2" in m and "a=3" in m for m in messages)


@pytest.mark.parametrize("item", [
    {"answer": "x=3, y=2", "explain": "3(2y−1)−y=7, 5y=10, y=3. x=2"},                         # 해설의 값이 다름
    {"options": ["x=1, y=5", "x=3, y=3"], "answer": 2, "explain": "x=1, y=5를 넣으면 맞다."},       # 고른 보기와 해설
    {"options": ["가", "나", "다"], "answer": 2, "explain": "그래서 정답은 ③이다."},                 # 선택형 번호
    {"answer": "{{x=-2}}", "point": "{{x=2}}를 구하면 정답"},                                      # 부호
    {"answer": "O", "explain": "두 식이 모두 참이 아니므로 정답은 X이다."},
])
def test_other_mismatches_are_reported(item):
    assert check.criteria_conflicts(sheet(**item))


@pytest.mark.parametrize("item", [
    {"answer": "x=2, y=3×2−2=4", "point": "해 x=2, y=4를 쓰면 2점"},                              # 이어 쓴 계산
    {"answer": "㉠−㉡: 3y=6, y=2. x−2=2, x=4", "point": "3y=6을 쓰면 부분 점수. 해 x=4, y=2까지 쓰면 만점"},
    {"answer": "x=5−2y에서 −5y=−10, y=2, x=1", "point": "해 x=1, y=2"},
    {"answer": "x=0.5", "point": "x=1/2을 구하면 정답"},                                          # 같은 값의 다른 꼴
    {"answer": "{{x = 1 over 2}}", "point": "x=0.5"},
    {"answer": "x=1, y=4를 넣으면 −2≠4로 틀렸다. x=3, y=2", "point": "바른 해 x=3, y=2"},
    {"answer": "0.5x+0.3y=2", "point": "y=3이면 x=2.2"},                                          # 답에 문자 값이 없음
    {"answer": "47", "point": "두 식을 바르게 세우고 47을 구하면 정답. 식만 맞으면 2점"},
    {"options": ["가", "나", "다"], "answer": 3, "explain": "①은 원인, ②는 결과이다. 정답은 ③"},
    {"answer": "y=x−3", "point": "y=x+3으로 쓰면 오답"},
])
def test_matching_answers_pass(item):
    assert check.criteria_conflicts(sheet(**item)) == []


def test_activity_model_and_point_are_compared():
    doc = {"activities": [{"title": "t", "model": "a=3", "point": "a=2를 구하면 인정", "parts": []}]}
    assert check.criteria_conflicts(doc)


def test_command_and_teacher_build_report_the_conflict(tmp_path, capsys):
    doc = {"subject": "수학", "unit": "연립방정식", "title": "해 구하기", "goal": ["해를 구할 수 있다."],
           "topics": [{"title": "푸는 법", "rows": [{"label": "방법", "lines": ["두 식을 더하거나 뺀다."]}]}],
           "questions": [{"kind": "서술형", "lines": 3, **SWAPPED}]}
    source = tmp_path / "in.json"
    source.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    assert command.main([str(source)]) == 1
    assert "채점 기준" in capsys.readouterr().out
    assert make_worksheet.main([str(source), str(tmp_path / "t.hwpx"), "--teacher"]) == 0
    assert "확인 필요: 정답과 채점 기준" in capsys.readouterr().err

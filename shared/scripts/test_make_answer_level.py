"""정기시험은 난이도를 반드시 묻는다 (사용자 결정 2026-12-27). 형성평가·단원평가는 묻지 않는다."""
import pytest

from answer_rules import level_said
from test_make_answer import answer, run  # noqa: F401  (run은 pytest 도구)
from test_make_answer_ask import ask

ITEM, QUESTION, TABLE = "assessment-items", "난이도: 쉽게, 보통, 어렵게, 직접 정하기 가운데 하나", "| 수준 | 어려움 / 보통 / 쉬움 |"
LINE = "난이도: 보통(어려움 20% / 보통 60% / 쉬움 20%). 질문 없이 진행해 기본값으로 정함"


@pytest.mark.parametrize("said", ["고2 화학 중간고사 문제 내 줘", "고2 화학 기말고사 지필평가 문제", "고2 화학 정기고사 출제해 줘", "고2 화학 중간고사 쉬운 개념 확인 문제도 넣어 줘", "고2 화학 중간고사, 난이도 다양하게"])
def test_one_line_exam_request_always_asks_the_level(run, said):  # noqa: F811
    code, out = ask(run, ITEM, "--said", said, "--ask", "1: 출제 범위", "2,3", "--use", "정기시험")
    text = answer(out)
    assert code == 0 and QUESTION in text and TABLE in text, out
    assert "3. 난이도" in text and "4. 학교 시험지 양식" in text and text.index("| 학교급 |") < text.index(TABLE)


@pytest.mark.parametrize("numbers,line", [(("2",), "2. 난이도"), (("3",), "1. 난이도"), (("1: 출제 범위", "3"), "2. 난이도")])
def test_level_comes_before_the_form_whatever_is_left(run, numbers, line):  # noqa: F811
    text = answer(ask(run, ITEM, "--ask", *numbers, "--use", "정기시험")[1])
    assert line in text and ("3" not in numbers or text.index("난이도:") < text.index("학교 시험지 양식"))


@pytest.mark.parametrize("words", ["어렵게 내 줘", "쉽게 내 줘", "난이도는 보통으로", "평균 60점쯤 나오게", "1등급을 가를 문항 2개 넣어 줘", "너무 어렵지 않게", "어려운 문제 위주로", "난이도 2:6:2", "상 4문항, 중 12문항, 하 4문항"])
def test_told_level_is_not_asked_again(run, words):  # noqa: F811
    code, out = ask(run, ITEM, "--said", f"고2 화학 중간고사 문제, {words}", "--ask", "1: 출제 범위", "2,3", "--use", "정기시험")
    assert code == 0 and QUESTION not in answer(out) and TABLE not in answer(out), out


@pytest.mark.parametrize("words", ["쉽게 설명해 줘", "난이도 상관없어", "쉬운 개념 문제도", "어려운 낱말은 빼 줘", "난이도 다양하게 20문항", "난이도 상, 중, 하 표시해 줘", "4등급 학생이 많아", "중2 역사 기말고사 문제", "중 3 국어", "난이도 알아서 중간고사", ""])
def test_words_that_are_not_the_level(words):
    assert not level_said(words)


def test_told_mark_without_the_words_is_refused(run):  # noqa: F811
    code, out = ask(run, ITEM, "--said", "고2 화학 중간고사 문제 내 줘", "--ask", "1: 출제 범위", "2,3", "--use", "정기시험, 난이도 말함")
    assert code == 1 and "난이도를 알 수 있는 말이 없음" in out
    code, out = ask(run, ITEM, "--said", "고2 화학 중간고사 문제 내 줘. 킬러 문항도 넣어", "--ask", "1: 출제 범위", "2,3", "--use", "정기시험, 난이도 말함")
    assert code == 0 and QUESTION not in answer(out), out


@pytest.mark.parametrize("use", ["형성평가", "단원평가", "모름"])
def test_small_tests_are_not_asked(run, use):  # noqa: F811
    code, out = ask(run, ITEM, "--ask", "1", "2", "--use", use)
    assert code == 0 and "난이도" not in answer(out), out


def test_result_without_questions_says_the_level_was_set(run):  # noqa: F811
    draft = {"종류": "결과", "본문": "구성", "용도": "정기시험", "요청": "고2 화학 중간고사, 질문하지 말고 알아서 만들어 줘"}
    code, out = run(ITEM, {**draft, "기본값": "- 시험지 편집: 2단"})
    assert code == 1 and LINE in out
    code, out = run(ITEM, {**draft, "기본값": f"- {LINE}\n- 시험지 편집: 2단"})
    assert code == 0 and LINE in answer(out), out
    assert run(ITEM, {**draft, "요청": "고2 화학 중간고사 어렵게, 질문하지 말고", "기본값": "- 시험지 편집: 2단"})[0] == 0
    assert run(ITEM, {**draft, "용도": "형성평가", "기본값": "- 시험지 편집: 2단"})[0] == 0

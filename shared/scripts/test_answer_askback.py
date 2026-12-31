"""되묻기(answer_askback.py)의 시험. 이름과 내용은 모두 지어낸 것이다."""
import re

import pytest

import make_answer
from answer_askback import CHANGE, LINK, PEER, ask_problems, link_question, sentence_questions
from answer_evidence import Entry
from record_context import changes, peer_places, without_changes
from record_lint import lint

LABEL = "학생A, 과학 세특"


def reply(out):
    """도구가 되물은 짝과 친구를 모두 맞다고 답한 칸."""
    answers = {"같음": re.findall(r"되묻기 (\d{4}) · [^\n]*: 교사의 말", out), "그 자리": re.findall(r'되묻기 (\d{4}) · [^\n]*누구인지 좁혀지나', out)}
    return "== 되묻기 답 ==\n" + "\n".join(f"- {code}: {said}" for said, codes in answers.items() for code in codes) + "\n"


def run_twice(argv, draft, capsys):
    """되물으면 답하고 다시 돌린다. (첫 결과, 마지막 코드, 마지막 결과)"""
    make_answer.main(argv)
    first = capsys.readouterr().out
    draft.write_text(draft.read_text(encoding="utf-8").rstrip("\n") + "\n" + reply(first), encoding="utf-8")
    code = make_answer.main(argv)
    return first, code, capsys.readouterr().out


def ask(text):
    return sentence_questions(Entry(LABEL, False, text), [(0, len(text))])


def told(text, answer):
    question = next(one for one in ask(text) if one.kind == CHANGE)
    return ask_problems(f"- {question.code}: {answer}", [question])


@pytest.mark.parametrize("text, word", [
    ("교실 뒤 의자 수가 줄고 통로가 넓어짐.", "줄고"),
    ("준비물을 두고 오는 날이 줄어 활동에 바로 참여함.", "줄어"),
    ("딴 곳을 보는 때가 줄어들며 기록이 촘촘해짐.", "줄어들며"),
    ("줄어든 미완성 도면 수를 적음.", "줄어든"),
    ("말다툼이 사라지고 순서를 지킴.", "사라지고"),
    ("검산을 빼먹는 실수를 줄여 답을 적음.", "줄여"),
    ("준비 운동 뒤의 맥박이 높았으나 쉬자 달라짐.", "높았으나"),
    ("청소를 빠지는 날이 드물어 맡은 자리를 지킴.", "드물어"),
    ("숙제를 미뤘고 요즘은 제때 냄.", "요즘은"),
    ("벌의 수가 늘어 열매가 많아진 해를 찾음.", "늘어"),
])
def test_a_change_is_asked_in_any_form(text, word):
    assert word in [text[at:end].split()[0] for _, at, end in changes(text)]


@pytest.mark.parametrize("text", ["줄기의 길이를 줄자로 잼.", "의자를 늘어놓고 줄지어 섬.", "용액의 온도가 줄어들어 색이 옅어짐.", "글을 두 줄로 줄 맞추어 씀.", "늘 하던 순서를 적음."])
def test_other_words_and_plain_values_are_not_asked(text):
    assert changes(text) == []


@pytest.mark.parametrize("text, owner, passes", [
    ("교실 뒤 의자 수가 줄고 통로가 넓어짐.", "의자 수", True),
    ("준비물을 두고 오는 날이 줄어 활동에 바로 참여함.", "준비물", False),
    ("준비물을 두고 오는 날이 줄어 활동에 바로 참여함.", "학생A", False),
    ("쪽마다 건너뛰는 칸의 횟수가 줄고 답이 길어짐.", "횟수", False),
    ("1분 동안 물풀에서 나오는 거품 수가 늘어남을 표로 적음.", "거품 수", True),
    ("전국 중학생의 결석하는 날이 줄어든 까닭을 자료에서 찾음.", "전국 중학생", True),
    ("교실 뒤 의자 수가 줄고 통로가 넓어짐.", "자료", False),
    ("교실 뒤 의자 수가 줄고 통로가 넓어짐.", "통로", False),
    ("전국 중학생의 결석률이 줄고 지역 차이가 벌어짐.", "전국 중학생의 결석률", True),
    ("시간대별로 늘고 있는 것은 외곽 노선의 운행 횟수라고 설명함.", "외곽 노선의 운행 횟수", True),
    ("낮과 밤의 길이를 비교하니 낮이 줄고 밤이 길어짐.", "낮", True),
])
def test_the_owner_of_a_change_is_checked(text, owner, passes):
    assert (told(text, owner) == []) == passes


@pytest.mark.parametrize("text", [
    "수영부에서 훈련을 하다 우리 반으로 온 친구에게 동작을 보여 줌.",
    "손목 수술을 받고 온 친구의 필기를 도움.",
    "친구가 병원에 다녀온 뒤 빠진 필기를 보여 줌.",
    "늘 책상에 엎드려 있던 뒷줄 급우와 첫 문항을 풀어 봄.",
    "짝은 우리 학교에서 하나뿐인 아침 방송 진행자임.",
    "친구가 시 합창단의 막내 단원이라 연습 날의 자료를 건넴.",
    "우산이 없는 친구에게 학급 우산을 빌려줌.",
])
def test_words_about_another_student_are_asked(text):
    assert [one.kind for one in ask(text)] == [PEER]


@pytest.mark.parametrize("text", ["질문한 친구에게 답함.", "친구의 말을 듣고 순서를 고침.", "어디까지 풀었는지 묻곤 하며 친구의 풀이를 봄.", "모둠원과 역할을 나눔."])
def test_plain_words_for_a_friend_are_not_asked(text):
    assert peer_places(text) == []


def test_that_friend_is_asked_with_the_sentence_before():
    text = "짝이 새벽마다 라디오를 진행함. 그 친구에게 대본을 건넴."
    cut = text.index(" 그 친구") + 1
    asked = sentence_questions(Entry(LABEL, False, text), [(0, cut), (cut, len(text))])
    assert any("라디오" in one.words and "대본" in one.words for one in asked)


def test_a_link_needs_an_answer_and_a_new_link_is_asked_again():
    first, other = (link_question(LABEL, "줄무늬의 결을 살핌", {"결을": clue}) for clue in ("나무판의 줄무늬", "나무판의 무게"))
    assert first.kind == LINK and first.code != other.code
    assert ask_problems("", [first]) and ask_problems(f"- {first.code}: 다름", [first])
    assert ask_problems(f"- {first.code}: 같음", [first]) == []
    assert ask_problems(f"- {first.code}: 같음", [other])


def test_a_saved_answer_keeps_only_the_sure_change():
    def left(text):
        return [issue["word"] for issue in without_changes(text, lint(text), sure=True)]
    assert left("준비물을 두고 오는 날이 줄었음.") == ["줄었"] and left("교실 뒤 의자 수가 줄었음.") == []


def test_a_long_sentence_is_quick():
    text = "줄어든 친구 " * 3000
    assert ask(text) is not None

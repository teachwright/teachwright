"""걸린 말이 배우는 내용인가, 학생의 사정인가. 문장은 모두 새로 지은 것이다."""
import pytest

from answer_askback import BODY, LESSON, MEANING, ask_problems, sentence_questions
from answer_evidence import Entry
from answer_revise import _lint_problems, Pair
from record_about import body_asked, future_spots, gloss_spots, meaning_asked
from record_check import check_entry
from record_context import changes, peer_places
from record_lint import lint, sentence_spans


def codes(text):
    return {issue["code"] for issue in lint(text)}


def kinds(text):
    return {question.kind for question in sentence_questions(Entry("학생A", False, text), sentence_spans(text))}


@pytest.mark.parametrize("text", [
    "층간 소음이 건강에 주는 해를 표로 간추림.",
    "장애인식개선교육에서 안내견을 만났을 때의 예절을 익힘.",
    "학교 밖 교육(대학)을 통해 목공 기초 과정을 이수함.",
    "질병 등 열두 낱말의 말뿌리를 조사하여 발표함.",
    "멈춘 선풍기의 날개를 돌려 보며 고장 난 자리를 진단함.",
])
def test_lessons_are_kept(text):
    assert "prohibited" not in codes(text) and not body_asked(text)


@pytest.mark.parametrize("text", [
    "건강 문제로 결석이 잦은 짝의 필기를 도움.",
    "환자의 이야기를 읽고 지난달 천식 진단을 받은 일을 발표함.",
    "건강 수업에서 내 당뇨 수첩의 혈당 기록을 발표함.",
    "질병 지도를 만들며 우리 집 식구의 병명을 적어 넣음.",
    "장애로 이동이 불편한 친구의 우산을 들어 줌.",
])
def test_a_real_condition_is_stopped(text):
    assert {"prohibited", "negative"} & codes(text)


@pytest.mark.parametrize("text", ["무릎 수술 뒤 계단 오르는 법을 발표함.", "본인의 뇌전증 발작 때 필요한 도움을 설명함.", "질병 이름의 뜻을 옛 신문에서 찾아 소개함."])
def test_a_doubtful_condition_is_asked(text):
    assert BODY in kinds(text)
    question = next(one for one in sentence_questions(Entry("학생A", False, text), sentence_spans(text)) if one.kind == BODY)
    assert ask_problems("", [question]) and ask_problems(f"- {question.code}: {LESSON}", [question]) == []


def test_recycling_is_not_rehabilitation():
    assert not body_asked("우유갑을 재활용한 필통을 접음.")


@pytest.mark.parametrize("text", [
    "최상위 제목부터 차례로 안내서의 목차를 짬.",
    "잘못된 비밀번호를 넣으면 다시 묻도록 프로그램을 짬.",
    "후배가 낸 오답의 이유를 쪽지에 적어 설명함.",
    "부리가 길어지게 되었음을 화석 사진으로 설명함.",
    "혼자 사는 노인을 위한 안부 알림판을 설계함.",
])
def test_study_words_are_not_the_students_lack(text):
    assert not {"negative", "superlative"} & codes(text)


@pytest.mark.parametrize("text", [
    "발표에 실패한 뒤 원고를 새로 씀.",
    "반복해서 오답을 낸 문항을 퀴즈 시간에 다시 읽음.",
    "늘 혼자 앉아 있던 친구에게 말을 걸어 봄.",
    "계산을 잘못한 곳을 찾아 다시 풂.",
    "최상위권 성적을 유지함.",
])
def test_the_students_lack_is_stopped(text):
    assert {"negative", "superlative", "prohibited"} & codes(text)


@pytest.mark.parametrize("text", ["색지가 필요한 친구에게 남은 종이를 나누어 줌.", "낭독극에서는 친구와 차례로 대사를 읽음.", "준비하는 친구의 자료를 함께 묶음."])
def test_a_plain_friend_is_not_asked(text):
    assert peer_places(text) == []


@pytest.mark.parametrize("text", ["등교할 때마다 간호사를 기다리는 친구에게 자리를 알려 줌.", "합창단에서 독창을 맡고 있는 반 친구와 연습함."])
def test_a_friend_narrowed_down_is_asked(text):
    assert peer_places(text)


@pytest.mark.parametrize("text", ["안내판의 글자 수를 줄이고 읽는 시간을 재는 방안을 제안함.", "겨울 철새가 줄어드는 시기를 연도별로 비교함.", "가로등이 늘면서 별자리를 찾기 어려워진다고 설명함."])
def test_change_in_what_is_studied_is_not_asked(text):
    assert changes(text) == []


@pytest.mark.parametrize("text", ["준비물을 두고 오는 날이 줄었다고 발표함.", "말수가 늘어난 모습을 보임.", "교재를 찾느라 허비한 시간이 짧아졌다고 설명함.", "자신의 지각이 줄어들었다는 의견을 밝힘."])
def test_change_in_the_student_is_asked(text):
    assert changes(text)


@pytest.mark.parametrize("text", ["앞으로 지역 사회를 이끌 인재가 될 것임.", "훌륭한 요리사로 성장할 잠재력이 큼.", "꾸준함을 바탕으로 넓은 무대에 설 것으로 기대됨."])
def test_guessing_the_future_is_told(text):
    assert future_spots(text) and "wish" in codes(text)


@pytest.mark.parametrize("text", ["저지대가 물에 잠길 가능성이 큼.", "약속한 시각을 어기지 않는 책임감을 지닌 학생임.", "나무의 이름을 가려낼 줄 아는 학생임.", "전시대가 될 상자의 너비를 잼."])
def test_a_fact_is_not_a_wish(text):
    assert not future_spots(text) and "wish" not in codes(text)


def test_explaining_the_meaning_is_told_or_asked():
    assert gloss_spots("이 그림책은 건축 분야와도 닿아 있음.")
    assert meaning_asked("정원은 계절을 담는 그릇이라는 점에서 원예 작가의 마음을 비춤.")
    assert MEANING in kinds("도자기는 흙을 읽는 일이라 재료 공학을 바라는 진로에 뜻깊음.")
    assert not meaning_asked("화학 분야의 직업을 조사하여 하는 일을 표로 정리함.")
    assert not meaning_asked("목공 쪽으로 품은 꿈을 가꾸어 감.")


def test_an_answer_must_be_copied_from_the_sentence():
    text = "옛 지도에 관심이 많고 눈썰미가 좋은 학생임."
    question, = [one for one in sentence_questions(Entry("학생A", False, text), sentence_spans(text)) if one.kind == MEANING]
    assert ask_problems(f"- {question.code}: 옛 지도에 관심", [question]) == []
    assert ask_problems(f"- {question.code}: 늘 노력함", [question])


def revised_problems(old, new):
    pair = Pair(Entry("학생A", False, old), Entry("학생A", False, new), "")
    return _lint_problems(pair, check_entry(new, old, None, None, "학생A"), {})[0]


def test_paragraphs_and_words_of_the_draft_may_stay():
    old = "성실하게 화단을 가꿈.\n발표회에서 악보를 넘겨 줌을 짚어 말함."
    assert revised_problems(old, "성실하게 화단을 돌봄.\n발표회에서 악보를 넘겨 주는 일을 짚어 말함.") == []
    assert revised_problems("화단을 가꿈. 악보를 넘겨 줌.", "화단을 가꿈.\n악보를 정리함.")


def test_natural_endings_are_not_stiff():
    for text in ("탐구를 한 학기 동안 이어 감.", "맡은 몫을 해냄.", "규칙을 쉬운 말로 풀어냄.", "읽는 폭을 넓혀 감."):
        assert "style" not in codes(text)


def test_a_long_text_is_quick():
    for text in ("친구를 돕는 " * 400 + "친구에게 말함.", "건강한 친구의 병을 " * 300, "꿈을 가진 " * 700 + "임."):
        lint(text), sentence_questions(Entry("학생A", False, text), sentence_spans(text))

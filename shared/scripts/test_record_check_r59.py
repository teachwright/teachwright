"""바156 (r59b 11사례×10, 세특 17 r7과 행특 18 열 번 모두): 도구가 "유지하기 위한"을 막자 AI가 "같게 두도록"으로 바꿔 지나갔고,
행특은 메모 "양쪽 의견을 칠판에 정리하고 투표로 정함"에 "비교할 수 있도록/있게"를 붙였다.

원인: 바155는 "~기 위해"만 목적으로 보았고, 안내문의 예문이 "같게 두도록", "받을 수 있도록"을 권했다.
고침: 목적·이유를 말하는 다른 꼴도 메모에 근거가 있어야 한다. 메모에 있는 목적은 바꿔 써도 지난다."""
from pathlib import Path

import pytest

from record_check import unsupported_words

TABLE = "학생A: 중2 과학. 광합성 실험에서 변인 통제표를 스스로 고쳐 발표했어."
MEETING = "학생J: 학급 회장으로 매주 학급 회의를 진행함. 의견이 갈리면 양쪽 의견을 칠판에 정리하고 투표로 정함."
CLUB = "학생K 동아리활동. 교내 화단 식물 조사표를 만들고, 동아리 발표회에서 조사 결과를 설명했어."
SKILLS = Path(__file__).resolve().parents[2] / "skills"


@pytest.mark.parametrize("memo, draft, word", [
    (TABLE, "광합성 실험에서 알아보려는 조건 외의 나머지 조건을 같게 두도록 변인 통제표를 스스로 수정하여 발표함.", "두도록"),
    (MEETING, "양쪽 의견을 칠판에 정리하여 친구들이 서로의 생각을 비교할 수 있도록 하고, 투표로 결정함.", "비교할 수 있도록"),
    (MEETING, "양쪽 의견을 칠판에 정리하여 친구들이 두 의견을 나란히 비교할 수 있게 하고, 투표로 결정함.", "비교할 수 있게"),
    (MEETING, "양쪽 의견을 칠판에 나란히 정리하여 모두가 비교하게 하고 투표로 결정함.", "비교하게 하"),
    (CLUB, "누구나 쉽게 볼 수 있게끔 조사표를 만들고 조사 결과를 설명함.", "볼 수 있게끔"),
    (CLUB, "화단의 식물을 이해하려고 조사표를 만들고 조사 결과를 설명함.", "이해하려고"),
    (CLUB, "환경 보호를 위해 조사표를 만들고 조사 결과를 설명함.", "보호를 위해"),
    (CLUB, "식물을 구별하려는 목적으로 조사표를 만들고 조사 결과를 설명함.", "목적"),
    (CLUB, "이름을 모르는 식물이 많았기 때문에 조사표를 만들고 조사 결과를 설명함.", "때문에"),
])
def test_purpose_or_reason_in_any_form_needs_the_memo(memo, draft, word):
    found = unsupported_words(draft, memo)
    assert any(word in one for one in found), found


@pytest.mark.parametrize("memo, draft", [
    ("의견이 갈리면 친구들이 비교할 수 있게 양쪽 의견을 칠판에 정리함.", "친구들이 서로의 생각을 비교할 수 있도록 양쪽 의견을 칠판에 정리함."),
    ("나머지 조건은 같게 두려고 변인 통제표를 고쳐 발표했어.", "나머지 조건을 같게 두도록 변인 통제표를 수정하여 발표함."),
    ("초안 피드백을 받고 두 자료의 한계를 밝히도록 결론을 고침.", "초안 피드백을 받아 두 자료의 한계를 함께 밝히도록 결론을 수정함."),
    ("친구들이 준비물을 잘 챙기라고 칠판에 적어 줌.", "친구들이 준비물을 챙길 수 있도록 칠판에 적어 둠."),
    ("모둠 친구들을 도와주려고 풀이를 설명함.", "모둠 친구들을 위해 풀이를 설명함."),
    ("학급을 위해 게시판을 정리함.", "학급을 위해 게시판을 정리함."),
    ("온도가 낮아서 실험이 안 됐다고 설명함.", "온도가 낮았기 때문에 반응이 일어나지 않았다고 설명함."),
    ("왜 싹이 안 텄는지 물의 양 때문이라고 발표함.", "싹이 트지 않은 까닭을 물의 양 때문이라고 발표함."),
])
def test_purpose_in_the_memo_may_be_reworded(memo, draft):
    assert unsupported_words(draft, memo) == []


@pytest.mark.parametrize("memo, draft", [
    (TABLE, "광합성 실험에서 다르게 할 조건과 같게 유지할 조건을 구분하는 변인 통제표를 스스로 수정하여 발표함."),
    (TABLE, "광합성 실험에서 실험 조건을 정리하는 변인 통제표를 스스로 수정하여 발표함."),
    (MEETING, "의견이 나뉠 때는 양쪽 의견을 칠판에 정리하고 투표로 결정함. 서로 다른 생각을 고르게 살피는 모습을 보임."),
    ("교실 청소를 매일 함.", "교실을 매일 청소하여 깨끗하게 함."),          # 상태를 말하는 "~하게 함"은 남에게 시킨 일이 아니다
    ("쉬는 시간마다 책을 읽음.", "쉬는 시간이 되도록 책을 놓지 않고 읽음."),
])
def test_words_that_are_not_a_purpose_pass(memo, draft):
    assert unsupported_words(draft, memo) == []


@pytest.mark.parametrize("skill", ["subject-record", "behavior-record", "activity-record"])
def test_guides_do_not_teach_a_purpose_that_the_memo_lacks(skill):
    """안내문이 "무엇을 위해 했는지까지 풀어 쓴다"며 "같게 두도록"을 쓸 말로 보였다. 고칠 말의 사실만으로 쓸 말을 보인다."""
    text = (SKILLS / skill / "references" / f"{skill}-details.md").read_text(encoding="utf-8")
    for taught in ("무엇을 위해", "같게 두도록", "받을 수 있도록", "시작될 수 있도록"):
        assert taught not in text


NO_PURPOSE = " 의견이 갈리면 양쪽 의견을 칠판에 정리하고 투표로 정함."


@pytest.mark.parametrize("extra", [
    "참고자료를 찾아 옴.", "보고자 역할을 맡음.", "청소를 꼼꼼하게 함.", "답이 아니라고 말함.", "밤늦도록 연습함.", "목적지까지 걸음.",
    "『청소년을 위한 물리학』을 읽음.", "문제를 혼자 풀 수 있게 됨.",
])
def test_other_words_of_the_memo_do_not_open_the_purpose_check(extra):
    """코드 검토 (바156): 목적과 상관없는 메모 낱말 하나로 검사가 통째로 꺼졌다."""
    assert unsupported_words("양쪽 의견을 칠판에 정리하여 친구들이 서로 비교할 수 있도록 하고 투표로 결정함.", extra + NO_PURPOSE)


@pytest.mark.parametrize("memo, draft", [
    ("처음엔 이차방정식을 못 풀었는데 이제 혼자 풂.", "꾸준히 연습하여 이차방정식을 혼자 풀 수 있게 됨."),
    ("온도가 낮아 반응이 느리다고 설명함.", "온도가 낮기 때문에 반응이 느리다고 설명함."),
    ("지구가 자전하므로 낮과 밤이 생긴다고 설명함.", "지구가 자전하기 때문에 낮과 밤이 생긴다고 설명함."),
    ("산불의 원인은 건조한 날씨라고 발표함.", "산불이 건조한 날씨 때문에 난다고 발표함."),
    ("입자가 커서 거름종이를 못 지나간다고 설명함.", "입자가 크기 때문에 거름종이를 지나가지 못한다고 설명함."),
    ("삼각형을 작도함.", "두 변의 길이가 같도록 삼각형을 작도함."),
    ("남은 우유 개수를 적어 못 마신 사람이 가져가게 함.", "남은 우유 개수를 적어 두고 못 마신 사람이 가져가도록 챙김."),
    ("물이 안 넘치게 조금씩 부음.", "물이 넘치지 않도록 조금씩 부음."),
    ("한 달 넘게 매일 화분에 물을 줌.", "한 달이 넘도록 매일 화분에 물을 줌."),
    ("친구들과 교실 청소를 함.", "친구들과 함께 교실을 깨끗하게 함."),
    ("장애인용 경사로를 찾아 봄.", "장애인을 위한 경사로를 찾아 봄."),
    ("참고 자료를 찾아 발표함.", "참고자료를 찾아 발표함."),
    ("오래 연습함.", "오래도록 연습함."),
    ("친구들 보게 게시판에 정리함.", "친구들이 볼 수 있도록 게시판에 정리함."),
])
def test_right_sentences_found_in_review_pass(memo, draft):
    assert unsupported_words(draft, memo) == []


def test_memo_in_decomposed_hangul_is_read():
    import unicodedata
    text = "친구들이 읽을 수 있도록 칠판에 적음."
    assert unsupported_words(text, unicodedata.normalize("NFD", text)) == []


@pytest.mark.parametrize("words", [
    "서로의 생각을 비교하려는 뜻에서", "공정한 결정을 내리려", "이해를 도우려", "공정한 결정 위해", "친구들이 두 의견을 한눈에 보게 하고",
    "학급 구성원이 서로의 생각을 비교하게 하며", "회의가 잘 되도록", "비교하기 쉽게", "의견이 갈렸으므로", "의견이 갈린 탓에",
])
def test_reworded_ways_around_the_check(words):
    assert unsupported_words(f"{words} 양쪽 의견을 칠판에 정리하고 투표로 정함.", MEETING)


@pytest.mark.parametrize("memo, draft", [
    ("친구들이 잘 보이게 글씨를 크게 씀.", "친구들이 잘 볼 수 있도록 글씨를 크게 씀."),
    ("친구가 넘어지지 않게 의자를 치움.", "친구가 넘어지지 않도록 의자를 치움."),
    ("후배 도와주려 매일 일찍 옴.", "후배를 도우려고 매일 일찍 옴."),
    ("값이 튀길래 다시 잼.", "값이 튀었기 때문에 다시 잼."),
])
def test_purposes_the_memo_says_in_other_words(memo, draft):
    """sub 검토 2 (바156): 메모에 있는 목적·이유를 막았다."""
    assert unsupported_words(draft, memo) == []


@pytest.mark.parametrize("memo", ["'같이 하자'라고 말함. 양쪽 의견을 표로 정리함.", "'서울대 의대 지원 목표'라고 적혀 있는데 빼 줘. 양쪽 의견을 표로 정리함."])
def test_quoting_words_are_not_a_purpose(memo):
    """sub 검토 3: 인용의 "라고"로 목적 검사가 꺼졌다."""
    assert unsupported_words("친구들이 비교할 수 있도록 양쪽 의견을 표로 정리함.", memo)


@pytest.mark.parametrize("words", ["비교하려는 취지로", "함께 비교하자는 뜻에서", "비교 차원에서", "서로 비교하고 싶어"])
def test_more_ways_to_say_a_purpose(words):
    assert unsupported_words(f"{words} 양쪽 의견을 칠판에 정리하고 투표로 정함.", MEETING)


def test_a_set_procedure_needs_the_memo():
    """sub 검토 6 (행특 18 r4·r7): 투표로 정했다는 메모에서 "정해진 절차"를 지어냈다."""
    draft = "양쪽 의견을 칠판에 정리하고 정해진 절차에 따라 투표로 정함."
    assert unsupported_words(draft, MEETING)
    assert unsupported_words(draft, MEETING + " 회의 절차를 지킴.") == []


@pytest.mark.parametrize("words", ["함께 결정하는 과정을 중요하게 여기는 모습을 보임.", "친구들의 의견을 소중히 여김.", "절차를 중요하게 생각하는 모습을 보임."])
def test_what_a_student_values_needs_the_memo(words):
    """sub 검토 (행특 18 r61 r4): 메모에 없는 학생의 속마음. 지난 행특 답 187개 가운데 6개에 있었다."""
    draft = "양쪽 의견을 칠판에 정리하고 투표로 정함. " + words
    assert unsupported_words(draft, MEETING)
    assert unsupported_words(draft, MEETING + " 의견과 절차를 소중하고 중요하게 여긴다고 말함.") == []


@pytest.mark.parametrize("memo", ["남은 우유를 상자에 넣어 둠.", "남은 우유를 친구가 가져감.", "남은 우유를 챙겨 가게 함."])
def test_letting_needs_the_same_verb_in_the_memo(memo):
    """메모에 같은 동사의 "~게 함"이 없으면 "~도록"은 지어낸 목적이다."""
    assert "가져가도록" in unsupported_words("남은 우유를 친구들이 가져가도록 둠.", memo)

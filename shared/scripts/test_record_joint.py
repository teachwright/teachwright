"""공동교육과정 내용은 고치지 않고 알리기만 한다. 과목 이름과 문장은 모두 새로 지은 것이다."""
import pytest

from record_joint import joint_blocks, joint_numbers, kept_numbers, unsure_numbers
from test_answer_revise import revise
from test_make_answer_notes import play  # noqa: F401

COURSE = "공동교육과정, 도자 공예 입문(17시간)을 이수함."
WISH = "앞으로 훌륭한 도예가로 성장할 것으로 기대됨."
BLOCK = f"{COURSE} 유약의 농도를 바꾸어 색을 견주는 능력이 매우 향상됨. {WISH}"
CAMP = "진로 캠프에서 전시 기획의 순서를 정리하는 활동을 진행함."
ROW = "| 정리하는 활동을 진행함 | 정리함 | 말만 다듬음 |"
SHORT_CAMP = CAMP.replace("정리하는 활동을 진행함", "정리함")
WHO = {"skill": "activity-record", "label": "학생A, 진로활동"}


@pytest.mark.parametrize("text, expected", [
    (f"{BLOCK}\n{CAMP}", [[1, 2, 3]]),
    (f"{BLOCK} {CAMP}", [[1, 2, 3]]),
    (f"{CAMP}\n{BLOCK}", [[2, 3, 4]]),
    (f"{BLOCK} 학교 간 공동 교육과정으로 고전 천문학을 이수함. 별의 고도를 잼.", [[1, 2, 3], [4, 5]]),
    (f"{COURSE}\n마지막 프로젝트에서 찻잔을 빚음.\n{CAMP}", [[1, 2]]),
    (f"{COURSE} 물레를 돌림.\n시의 운율을 조사함.", [[1, 2]]),
    (f"{COURSE} 물레를 돌림. 우리말 엽서 만들기(2031.04.02.)에서 글씨를 씀.", [[1, 2]]),
    ("교육과정 박람회에서 과목 안내문을 읽음.", []),
    ("학교 밖 교육(대학)에서 지도 읽기를 이수함. 두 지도의 축척을 비교함. 별도의 진로 독서에서 책을 고름.", [[1, 2]]),
    ("학교 밖 교육(대학)에서 기록학을 이수함. 한편 같은 수업에서 봉투, 엽서를 분류함.", [[1, 2]]),
    # 2026-12-31 웹 시험: 뒤따르는 특강 문장까지 묶어 고치지 못하게 막았다
    (f"{COURSE} 물레를 돌림. 직업인 특강에서 도예가에게 가마의 온도를 질문함.", [[1, 2]]),
    (f"{COURSE} 물레를 돌림. 진로 시간에 흙의 종류를 견줌.", [[1, 2]]),
    # 그 과정 안의 일일 수도 있으면 그대로 두고 묻는다
    (f"{COURSE} 물레를 돌림. 진로 조사 발표에서 흙의 종류를 견줌.", [[1, 2, 3]]),
    (f"{COURSE} 물레를 돌림. 졸업생 초청 강연에서 전시 순서를 물음.", [[1, 2, 3]]),
    (f"{COURSE} 이 수업을 진로 탐색의 계기로 삼아 선배와의 대화 내용을 적음.", [[1, 2]]),
    (f"{COURSE} 특강에서 배운 유약을 발라 봄. 마지막 발표에서 찻잔을 소개함.", [[1, 2, 3]]),
    ("학교 밖 교육의 이수 요건을 진로 시간에 조사함. 여러 안내서를 읽음.", []),
])
def test_the_block_runs_to_the_next_activity(text, expected):
    assert joint_numbers(text) == expected


@pytest.mark.parametrize("changed", [
    BLOCK.replace("견주는 능력이 매우 향상됨", "견줌"),
    BLOCK.replace(f" {WISH}", ""),
    BLOCK.replace("공예 입문", "공예입문"),
    f"흙에 관심을 두고 {BLOCK}",
    BLOCK.replace("이수함. ", "이수함. 흙을 빚음. "),
    BLOCK.replace("(17시간)", ""),
])
def test_any_change_is_found(changed):
    assert kept_numbers(joint_blocks(BLOCK), changed)[1] == [BLOCK]


def test_two_courses_may_not_trade_places():
    other = "공동교육과정, 고전 천문학(12시간)을 이수함."
    assert kept_numbers(joint_blocks(f"{BLOCK} {other}"), f"{other} {BLOCK}")[1]
    assert kept_numbers(joint_blocks(f"{BLOCK} {other}"), f"{BLOCK}\n{other}")[1] == []


def test_kept_block_passes_and_the_teacher_is_told(play):
    code, out, lines = play(revise(f"{BLOCK}\n{SHORT_CAMP}", f"{BLOCK}\n{CAMP}", ROW, **WHO))
    assert code == 0, lines
    assert BLOCK in out and SHORT_CAMP in out
    assert "공동교육과정 내용은 초안 그대로 두었습니다" in out
    assert "문장 3" in out and "앞날을 짐작한 말" in out


def test_changed_block_is_stopped_even_with_a_reason(play):
    code, _, lines = play(revise(f"{BLOCK.replace(' ' + WISH, '')}\n{SHORT_CAMP}", f"{BLOCK}\n{CAMP}", f"{ROW}\n| {WISH} | 뺌 | 앞날을 짐작한 말이라 뺌 |", **WHO))
    assert code != 0 and any("공동교육과정" in line for line in lines)


def test_other_sentences_are_still_checked(play):
    code, _, _ = play(revise(f"{BLOCK}\n{CAMP} {WISH}", f"{BLOCK}\n{CAMP} {WISH}", None, **WHO))
    assert code != 0


def test_prohibited_words_are_told_without_repeating_them(play):
    text = f"{COURSE} 토익 900점을 받음."
    code, out, lines = play(revise(text, text, None, **WHO))
    assert code == 0, lines
    assert "문장 2: 기재할 수 없는 내용일 수 있습니다" in out


def test_shortening_does_not_touch_it(play):
    assert play(revise(BLOCK, BLOCK, None, said="줄여 줘", **WHO))[0] == 0


def test_a_memo_that_disagrees_is_told_not_forced(play):
    text = f"{COURSE} 가마에 그릇을 넣음."
    code, out, lines = play(revise(text, text, None, "학생A: 가마에는 교사가 그릇을 넣었음. 학생은 그릇을 넣지 않았음", **WHO))
    assert code == 0, lines
    assert "메모와 다르게 적힌 곳" in out


def test_draft_without_it_says_nothing(play):
    code, out, lines = play(revise(SHORT_CAMP, CAMP, ROW, **WHO))
    assert code == 0, lines
    assert "공동교육과정" not in out


@pytest.mark.parametrize("text, expected", [
    (f"{COURSE} 물레를 돌림. 졸업생 초청 강연에서 전시 순서를 물음.", [3]),
    (f"{COURSE} 물레를 돌림. 마을 전시회에서 찻잔을 소개함. 관람객의 물음을 적음.", [3]),
    (f"{COURSE} 이 수업에서 물레를 돌림. 모형 제작 실습에서 흙을 빚음.", []),
    (BLOCK, []),
    (f"{BLOCK} 직업인 특강에서 가마의 온도를 질문함.", []),
    ("졸업생 초청 강연에서 전시 순서를 물음.", []),
])
def test_an_unclear_sentence_is_named(text, expected):
    assert unsure_numbers(text) == expected


def test_an_unclear_sentence_is_kept_and_asked(play):
    talk = "졸업생 초청 강연에서 전시 순서를 정리하는 활동을 진행함."
    code, out, lines = play(revise(f"{COURSE} {talk}", f"{COURSE} {talk}", None, **WHO))
    assert code == 0, lines
    assert "문장 2" in out and "공동교육과정에서 한 일인가요, 다른 활동인가요?" in out
    code, _, lines = play(revise(f"{COURSE} {talk.replace('정리하는 활동을 진행함', '정리함')}", f"{COURSE} {talk}", ROW, **WHO))
    assert code != 0 and any("공동교육과정" in line for line in lines)


def test_the_next_activity_may_be_mended_right_after_the_course(play):
    talk = "직업인 특강에서 전시 순서를 정리하는 활동을 진행함."
    code, out, lines = play(revise(f"{COURSE} {talk.replace('정리하는 활동을 진행함', '정리함')}", f"{COURSE} {talk}", ROW, **WHO))
    assert code == 0, lines
    assert COURSE in out and "다른 활동인가요?" not in out

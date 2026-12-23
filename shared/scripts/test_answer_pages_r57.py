"""바150 (r57 11사례×10, 세특 13 r7): 대괄호 없는 학교급 쪽수 "고등학교판 p.95(중학교판 p.88)"가 근거 줄에 나갔다.

옛 검사는 "중 p.88"과 "…판 …쪽"만 잡고, 학교급 이름 바로 뒤의 "p.N"(고등학교판 p.95, 중학교 p.88, 중판 p.88)은 놓쳤다.
학생부 문장 밖의 줄(근거, 확인 필요)도 page_check가 답변 전체를 보므로 함께 막는다."""
import pytest

from answer_pages import page_check
from test_answer_pages_r54 import GUIDE, MEMO

R7 = ("- 기재요령 쪽수: 고1 학생은 고등학교판을 봐야 합니다. 세특을 수시·상시 기록 중심으로 쓰는 규정은 고등학교판 p.95(중학교판 p.88), "
      "생성형 AI 글 그대로 입력 금지는 고등학교판 p.19(중학교판도 p.19), 글자 수 한도는 고등학교판 p.208(중학교판 p.162)입니다.")


def test_r7_bare_school_level_pages_are_blocked():
    found = page_check(GUIDE, MEMO, R7)[1]
    assert any("[고 p." in problem for problem in found)                       # 꼴: 대괄호 [고 p.N]만 받는다
    assert any("중학교판 p.88" in problem and "고등학교" in problem for problem in found)          # 학년과 다른 학교급


@pytest.mark.parametrize("mention", ["중학교판 p.88", "중학교 p.88", "중판 p.88", "중학교판 88쪽", "중 p.88", "중학교 판 p. 88", "중학교판 p.88-89", "중학교판도 p.88", "중학교판에서는 p.88"])
def test_every_bare_middle_school_form_is_blocked_on_a_high_school_answer(mention):
    found = page_check(GUIDE, MEMO, f"- 확인 필요: 참고로 {mention}에도 같은 말이 있습니다.")[1]
    assert any(mention.replace("  ", " ") in problem and "고등학교" in problem for problem in found), found


def test_same_level_bare_form_is_still_asked_to_use_the_set_form():
    found = page_check(GUIDE, MEMO, "- 근거: 고등학교판 p.95")[1]
    assert found and any("[고 p." in problem for problem in found)


def test_textbook_and_other_pages_are_not_school_level_pages():
    assert page_check(GUIDE, MEMO, "- 교과서 p.45의 그래프와 중학교 교과서 3단원을 이었습니다.") == ("", [])
    assert page_check(GUIDE, MEMO, "- 근거: [고 p.95]. 중학교 때 배운 p.12 내용은 넣지 않았습니다.")[1] == []

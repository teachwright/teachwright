"""행발 마무리, 낮춘 칭찬, 뒤바뀐 때를 완성 도구로 돌려 본다. 예문은 모두 새로 지은 것이다."""
import pytest

from test_answer_flow import ACT, CUT, END, WHO
from test_answer_revise import revise
from test_make_answer_notes import play  # noqa: F401


@pytest.mark.parametrize("new, code", [
    (f"{CUT} {END}", 0),
    (f"{CUT} 앞으로가 기대됨.", 1),
    (f"{CUT} 남은 사람까지 살피는 학생이라 앞으로 세 차례 진행한 전국 행사의 경험을 살려 성장할 것으로 기대됨.", 1),
])
def test_a_closing_for_a_revised_behavior_record(play, new, code):
    assert play(revise(new, CUT, "| 살핌. | " + new.removeprefix(CUT[:-3]) + " | 마무리를 더함 |", **WHO))[0] == code


def test_the_outlook_is_still_a_wish_in_other_records(play):
    assert play(revise(f"{CUT} {END}", CUT, f"| 살핌. | 살핌. {END} | 마무리를 더함 |", **ACT))[0] == 1


def test_lowered_praise_passes_but_a_new_one_does_not(play):
    old = "상자를 나르는 책임감이 훌륭함."
    assert play(revise(old.replace("훌륭함", "돋보임"), old, "| 훌륭함 | 돋보임 | 말만 다듬음 |", **ACT))[0] == 0
    assert play(revise("상자를 나르는 협상 솜씨가 돋보임.", old, "| 책임감이 훌륭함 | 협상 솜씨가 돋보임 | 말만 다듬음 |", **ACT))[0] == 1


def test_months_may_not_trade_places(play):
    old, new = "3월에는 당번을 맡음. 9월에는 공책을 정리함.", "9월에는 당번을 맡음. 3월에는 공책을 정리함."
    assert play(revise(new, old, f"| {old} | {new} | 말만 다듬음 |", **ACT))[0] == 1

"""이름을 가린 입자의 전하 부호 (r87 문항 1), 셈을 말로만 적은 해설."""
import pytest

from fill_exam_clues import particle_sign_notes
from fill_exam_parse import WRITTEN
from fill_exam_reason import value_reason_notes

ASKS = {"type": WRITTEN, "stem": "다음 이온이 띠는 전하의 종류를 쓰고 까닭을 설명하시오.", "box": "전자 3개를 잃었다."}


@pytest.mark.parametrize("item, told", [
    ({"stem": "입자 가~다는 전자, 양성자, 중성자 중 하나이다.", "table": [["가", "(+)"], ["나", "없음"], ["다", "(-)"]]}, 1),
    ({"stem": "입자 가~다는 전자, 양성자, 중성자 중 하나이다.", "table": [["가", "있음"], ["나", "없음"], ["다", "있음"]]}, 0),
    ({"stem": "입자 가~다는 전자, 양성자, 중성자 중 하나이다.", "table": [["가", "+1"], ["나", "0"], ["다", "−1"]]}, 1),
    ({"stem": "입자 가~다는 전자, 양성자, 중성자 중 하나이다.", "table": [["가", "양전하"], ["나", "없음"]]}, 1),
    ({"stem": "입자 가~다는 전자, 양성자, 중성자 중 하나이다.", "table": [["가", "(＋)"], ["나", "없음"]]}, 1),
    ({"stem": "전자가 이동하는 방향은?", "box": ["(+)단자에 도선을 잇고 (-)로 대전된 막대를 댄다."]}, 0),
    ({"stem": "털가죽과 막대를 문질렀다. 전자의 이동은?", "table": [["털가죽", "(+)전하"]]}, 0),
    ({"stem": "전류를 흘렸을 때 전자가 움직이는 쪽은?", "box": ["왼쪽에 (+)극을 연결한다."]}, 0),
    ({"stem": "이온의 이동 실험이다.", "box": ["전자를 잃은 이온은 (+)전하를 띤다."]}, 0),
])
def test_signs_of_hidden_particles(item, told):
    assert len(particle_sign_notes([("1번", item), ("2번", ASKS)])) == told


def test_no_charge_is_asked():
    item = {"stem": "전자, 양성자, 중성자", "table": [["가", "(+)"]]}
    assert not particle_sign_notes([("1번", item), ("2번", {"type": WRITTEN, "stem": "원소의 종류를 정하는 것을 쓰시오."})])


@pytest.mark.parametrize("reason, told", [
    ("오답: 첫째 줄에도 일곱 자리가 있다고 보고 구한 값임", 1),
    ("오답: 첫째 줄에도 7자리가 있다고 보고 구한 값임(7+7+4=18)", 0),
    ("오답: ㉠만 구한 값임", 0),
    ("오답: 자료에서 구한 값이 아니라 줄의 번호임", 0),
])
def test_a_value_worked_out_only_in_words(reason, told):
    item = {"choices": ["12", "18"], "verdicts": ["정답: 5+7=12임", reason]}
    assert len(value_reason_notes([("1번", item)])) == told

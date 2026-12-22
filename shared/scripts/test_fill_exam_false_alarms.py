"""선지 순서: 지난 시험지에서 바른 순서를 두고 알린 헛알림 (2026-12-17, 바147에서 새 규칙으로 고침).

옛 도구는 "보이는 순서"를 어림해 알렸다. 새 도구는 기준 하나로 정렬하므로, 바른 순서는 그대로 두고 흩어진 순서는 같은 결과로 옮긴다.
글자로 기준을 알 수 없는 선지는 헛알림 대신 order_by를 묻는다.
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from fill_exam_key import BasisError, arranged_order, basis_of


def item(choices: list[str], **extra) -> dict:
    return {"type": "combo_table", "stem": "옳은 것은?", "points": 2, "choices": choices, "answer": 1, **extra}


def printed(choices: list[str], **extra) -> list[str]:
    return [choices[at] for at in arranged_order(item(choices, **extra))]


FORMULAS = ["N₂", "H₂O", "H₂O₂", "NH₃", "CH₄"]          # 원자 수 2, 3, 4, 4, 5. 같은 수는 글 순서 (옛 순서 H₂O₂ ↔ NH₃는 어느 쪽도 받았다)
ION_PAIRS = ["X²⁻, Y²⁺", "X⁻, Y⁺", "X⁺, Y⁻", "X²⁺, Y²⁻", "X³⁴⁺, Y²⁰⁺"]                # 앞 이온의 전하 순서


@pytest.mark.parametrize("good, scattered", [
    (FORMULAS, ["CH₄", "N₂", "H₂O₂", "H₂O", "NH₃"]),
    (ION_PAIRS, ["X²⁺, Y²⁻", "X⁻, Y⁺", "X³⁴⁺, Y²⁰⁺", "X²⁻, Y²⁺", "X⁺, Y⁻"]),
])
def test_visible_order_is_kept_and_scattered_order_is_moved(good, scattered):
    assert printed(good) == good and printed(scattered) == good


def test_swaps_named_in_the_choice_ask_for_a_basis():
    """"Cu와 CH₄의 자리를 맞바꾼다"는 앞머리가 표지·값이 아니다. 옛 도구는 같은 꼴의 앞 낱말끼리 묶었다고 어림했다. 이제는 묻는다."""
    swaps = ["Cu와 CH₄의 자리를 맞바꾼다.", "Cu와 N₂의 자리를 맞바꾼다.", "He와 N₂의 자리를 맞바꾼다.", "CO와 CH₄의 자리를 맞바꾼다.", "CO와 N₂의 자리를 맞바꾼다."]
    with pytest.raises(BasisError, match="order_by"):
        basis_of(item(swaps))
    assert printed(swaps, order_by="차례", steps=[1, 2, 3, 4, 5]) == swaps


def test_choice_about_both_may_come_last():
    box = ["푸른색 입자는 (−)극 쪽, 보라색 입자는 (+)극 쪽으로 이동하였다."]
    choices = ["푸른색 입자는 (+)전하를 띤다.", "푸른색 입자는 전하를 띠지 않는다.", "보라색 입자는 (+)전하를 띤다.",
               "두 입자가 띠는 전하의 종류는 서로 같다.", "전극을 서로 바꾸어 연결하면 두 입자는 처음과 같은 방향으로 이동한다."]
    assert printed(choices, box=box) == choices

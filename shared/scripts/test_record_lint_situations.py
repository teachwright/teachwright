"""문제 상황과 물건의 수, 기간은 학생의 부족이 아니다 (2026-12-30 전후 비교)."""

from __future__ import annotations

import pytest

from record_check import unsupported_words
from record_lint import lint


@pytest.mark.parametrize("text", [
    "남는 우유가 하루 8개쯤에서 2개쯤으로 줄었음을 확인함.", "버티는 책이 4권에서 11권으로 늘어난 것을 확인함.",
    "3월부터 12월까지 식물에 물을 줌.", "잰 값이 고르지 않은 점에 주목하여 재는 자리를 정하자고 제안함."])
def test_situations_pass(text):
    assert lint(text) == []


@pytest.mark.parametrize("text", [
    "지각이 5회에서 1회로 줄었음.", "점수가 60점에서 80점으로 늘어남.", "과제를 내지 않는 일이 줄어듦.", "6월부터 과제를 끝까지 마침."])
def test_shortcomings_stay_blocked(text):
    assert lint(text)


def test_purpose_quoted_in_the_memo_is_not_invented():
    memo = '학생A: 인물의 거짓말을 두고 "친구를 지키려고 한 말"이라며 본문 두 군데를 근거로 듦'
    assert unsupported_words("친구를 지키려고 한 말이라고 설명하며 본문 두 군데를 근거로 듦.", memo) == []
    assert unsupported_words("친구를 도우려고 표를 만듦.", memo)

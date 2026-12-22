"""해설의 셈, 방향의 기준, 틀린 까닭의 점수, 값만 견주어 고른 답 (r80 문항 1). 소재는 시험 문제와 다르다."""
import pytest

from fill_exam_copied import copied_cell
from fill_exam_parse import WRITTEN
from fill_exam_reason import direction_notes, value_reason_notes
from fill_exam_trial import WRONG_REASON, open_trials
from test_fill_exam_trial_r76 import LEVELS, changed, faults


@pytest.mark.parametrize("choice, reason, told", [
    ("19", "오답: 빈칸에 두 수를 더한 값을 넣은 것임", 1),
    ("19", "오답: 빈칸에 두 수를 더한 값을 넣은 것임(3+19)", 1),
    ("19", "오답: 두 수를 더한 값임(10+9=19)", 0),
    ("23", "오답: 앞의 수 11과 뒤의 수 12를 더한 값임", 0),
    ("40", "오답: 6과 2를 더한 뒤 묶음 수 5를 곱한 값임((6+2)×5)", 0),
    ("17", "정답: 3×3=9개와 4×2=8개를 더한 값임", 0),
    ("2", "오답: 두 수를 더한 값임(-3+5=2)", 0),
    ("-8", "오답: 두 수를 더한 값임((-3)+(-5)=-8)", 0),
    ("24", "오답: 세제곱에 3을 곱한 값임(2³×3=24)", 0),
    ("13", "오답: 더하지 않고 곱한 값임(4×3=12)", 1),
    ("12", "오답: 더하지 않고 곱한 값임(4×3=12)", 0),
    ("25%", "오답: 전체로 나눈 값임(5÷20)", 0),
    ("20", "오답: 두 수의 합임(10+9)", 1),
    ("1948", "오답: 남북을 나눈 선거가 있던 해임", 0),
    ("2000", "오답: 두 수를 더한 값임(900+1000=1900)", 1),
    ("1900", "오답: 두 수를 더한 값임(900+1000=1900)", 0),
    ("9", "오답: 곱한 값임(" + "9" * 400 + "×2.5)", 1),
    ("56", "오답: {{12^2}}에서 뺀 값임", 0),
    ("13", "오답: 빈칸 하나를 잘못 본 값임(6+7 또는 5+8)", 0),
    ("12개", "오답: 곱하지 않고 센 수임", 0),
    ("8개", "오답: 묶음마다 4개씩 12개를 쓰고 20-12=8(개)가 남음", 0),
    ("3.3", "오답: 10÷3으로 구한 값임", 0),
    ("9", "오답: 앞 칸의 번호임", 0),
    ("14", "오답: (4+3)×2로 구한 값임", 0),
])
def test_the_working_in_a_reason_gives_the_choice(choice, reason, told):
    item = {"choices": [choice, "100"], "verdicts": [reason, "정답: 표에 적힌 수임"]}
    assert len(value_reason_notes([("1번", item)])) == told


def test_only_a_choice_of_values_is_worked_out():
    assert not value_reason_notes([("1번", {"choices": ["물을 더한다", "소금"], "verdicts": ["오답: 더한 것임", "정답: 맞음"]})])
    assert not value_reason_notes([("1번", {"choices": ["1", "2"], "verdicts": {"ㄱ": "맞음: 더한 값"}})])


@pytest.mark.parametrize("text, box, told", [
    ("두 자석을 서로 바꾸어 놓아도 쇠구슬은 처음과 같은 쪽으로 구른다.", "쇠구슬이 N극 쪽으로 굴렀다.", 1),
    ("두 자석을 서로 바꾸면 쇠구슬은 반대 방향으로 구른다.", "쇠구슬이 N극 쪽으로 굴렀다.", 1),
    ("두 자석을 서로 바꾸면 쇠구슬은 왼쪽으로 구른다.", "쇠구슬이 N극 쪽으로 굴렀다.", 0),
    ("두 자석을 서로 바꾸면 쇠구슬은 반대쪽으로 구른다.", "쇠구슬이 오른쪽으로 굴렀다.", 0),
    ("두 자석을 서로 바꾸면 쇠구슬은 반대쪽으로 구른다.", "오른쪽 그림에서 쇠구슬이 (+)극으로 이동했다.", 1),
    ("벽에 부딪힌 뒤 쇠구슬의 운동 방향이 바뀌었다.", "쇠구슬이 벽 쪽으로 굴렀다.", 0),
    ("쇠구슬과 나무 구슬은 같은 쪽으로 구른다.", "쇠구슬이 N극 쪽으로 굴렀다.", 0),
])
def test_a_direction_needs_something_that_stays(text, box, told):
    assert len(direction_notes([("1번", {"stem": "옳은 것은?", "box": [box], "choices": [text, "나무 구슬은 구르지 않는다."]})])) == told
    assert len(direction_notes([("1번", {"stem": "옳은 것은?", "box": [box], "bogi": [text], "choices": ["ㄱ"]})])) == told


def test_a_wrong_reason_does_not_beat_a_bare_answer():
    levels = (LEVELS[0], ("2점", "㉠을 골랐으나 까닭을 다른 까닭(색, 굵기)으로 씀. 또는 고른 것을 쓰지 않음"), LEVELS[2])
    record = changed(까닭만=["6 cm가 3 cm보다 길기 때문이다.", 2, "고른 것을 쓰지 않음"], 다른_까닭=["㉠이다. 더 가늘기 때문이다.", 2, "다른 까닭(색, 굵기)으로 씀"])
    assert any("틀린 까닭을 대면" in line for line in faults(record, levels))
    even = (LEVELS[0], ("2점", "㉠을 골랐으나 까닭이 없거나 다른 까닭을 씀. 또는 고른 것을 쓰지 않음"), ("0점", "㉡을 고르거나 쓰지 않음"))
    record = changed(답만=["㉠이다.", 2, "까닭이 없거나 다른 까닭을 씀", ["㉠", "㉡", "같음"]], 까닭만=["6 cm가 3 cm보다 길기 때문이다.", 2, "고른 것을 쓰지 않음"],
                     다른_까닭=["㉠이다. 더 가늘기 때문이다.", 2, "까닭이 없거나 다른 까닭을 씀"])
    assert not any("틀린 까닭을 대면" in line for line in faults(record, even))


@pytest.mark.parametrize("cell, told", [
    ("㉠을 골랐으나 까닭을 다른 까닭(색, 굵기)으로 씀", True),
    ("㉠을 골랐으나 관계없는 근거를 씀", True),
    ("근거 하나만 쓰고 다른 근거는 쓰지 않음", False),
    ("글에서 잘못된 근거를 찾았으나 바르게 고치지 않음", False),
    ("맞는 까닭을 썼으나 관계없는 근거를 함께 씀", False),
])
def test_only_a_wrong_reason_given_as_the_answer_is_told(cell, told):
    assert (WRONG_REASON.search(cell) is not None) is told


ITEM = {"type": WRITTEN, "stem": "열쇠 ㉠이 어느 자물쇠의 것인지 고르고 까닭을 쓰시오.",
        "box": ["<열쇠 ㉠> 홈 4개, 구멍 5개", "<자물쇠 가> 홈 4개, 구멍 5개", "<자물쇠 나> 홈 5개, 구멍 6개"]}


@pytest.mark.parametrize("cell, told", [
    ("자물쇠 가를 고르고 홈 수만을 근거로 들었으나 홈과 자물쇠의 관계를 밝히지 않음", True),
    ("관계는 썼으나 다른 것을 고름. 또는 자물쇠 가를 고르고 홈의 수가 같다는 것만 씀", True),
    ("자물쇠 가를 고르고 홈의 수가 같다고 썼으나 종류를 정하는 것을 밝히지 않음", True),
    ("맞는 열쇠라고 쓰고 홈의 수가 구멍의 수보다 적다는 까닭을 들었으나, 홈과 구멍이 하는 일을 쓰지 않음", True),
    ("자물쇠 가를 고르고 홈의 수가 4개로 같다고 썼으나 종류를 정하는 것을 밝히지 않음", True),
    ("홈과 종류의 관계를 쓰고 홈의 수가 같다고 썼으나 고른 것을 쓰지 않음", False),
    ("자물쇠 가를 고르고 회사가 같다고 썼으나 관계를 밝히지 않음", False),
    ("자물쇠 가를 고르고 홈의 수가 종류를 정한다는 관계를 밝혀 설명함", False),
    ("홈의 수가 종류를 정한다는 것은 썼으나 고른 것을 쓰지 않음", False),
    ("자물쇠 가를 고르고 홈이 종류를 정하므로 홈의 수가 같다는 것만 쓰고 식을 쓰지 않음", False),
    ("자물쇠 가를 고르고 두께의 양만 근거로 듦", False),
    ("자물쇠 가를 고르고 같은 회사의 것이라는 것만 까닭으로 씀", False),
])
def test_a_pick_with_only_equal_numbers_is_copied(cell, told):
    assert copied_cell(cell, ITEM) is told


LOCK_LEVELS = (("4점", "자물쇠 가를 고르고 홈의 수가 종류를 정함을 밝혀 설명함"), ("2점", "홈의 수가 종류를 정함은 썼으나 고른 것을 쓰지 않음"),
               ("0점", "까닭 없이 고르기만 하거나, 자료의 값만 옮기거나 견줌"))
LOCK = {"시킨 것만": ["자물쇠 가이다. 홈의 수가 종류를 정하는데 홈의 수가 같다.", 4, "종류를 정함을 밝혀 설명함", "까닭을 쓰시오"],
        "답만": ["자물쇠 가이다.", 0, "까닭 없이 고르기만"], "까닭만": ["열쇠의 종류는 홈의 수로 정해진다.", 2, "고른 것을 쓰지 않음"],
        "다른 까닭": ["자물쇠 가이다. 색이 같기 때문이다.", 0, "까닭 없이 고르기만"]}


def lock_faults(copied, item=ITEM, bare=0):
    levels = LOCK_LEVELS if not bare else (*LOCK_LEVELS[:2], ("1점", "까닭 없이 고르기만 함"), ("0점", "자료의 값만 옮기거나 견줌"))
    key = [{"type": "heading", "text": "서답형 1 채점 기준"}, {"type": "table", "rows": [["자물쇠", points, text] for points, text in levels]}]
    told = {**LOCK, "답만": [LOCK["답만"][0], bare, "까닭 없이 고르기만", ["가", "나", "다"]], "자료만": [copied, 0, "자료의 값만"]}
    return [line for line in open_trials([("1번", item)], {"1": [told]}, key) if "맞는 답을 앞에" in line]


@pytest.mark.parametrize("copied, told", [
    ("열쇠 ㉠은 홈이 4개이고 자물쇠 가도 홈이 4개로 같다.", True),
    ("자물쇠 가이다. 열쇠 ㉠은 홈 4개, 자물쇠 가는 홈 4개이다.", True),
    ("자물쇠 가이다. 열쇠 ㉠과 자물쇠 가는 홈이 4개로 같다.", False),
    ("자물쇠 가이고 홈이 4개로 같다", False),
    ("자물쇠 가이다. The key has the same number of notches.", False),
    ("자물쇠 가이다. 홈의 길이를 쟀다.", True),
])
def test_the_copied_answer_starts_with_the_right_answer_and_compares(copied, told):
    assert bool(lock_faults(copied)) is told


def test_the_copied_answer_may_leave_out_an_answer_that_already_scores():
    assert lock_faults("홈이 4개로 같다.", bare=1) == []


def test_the_copied_answer_needs_no_comparison_without_numbers():
    assert lock_faults("열쇠와 자물쇠가 있다.", item={"type": WRITTEN, "stem": ITEM["stem"]}) == []


def test_a_blank_filled_in_is_not_copied():
    item = {**ITEM, "box": ["<열쇠 ㉠> 홈 ( )개, 구멍 5개", "<자물쇠 가> 홈 4개, 구멍 5개"]}
    assert not copied_cell("자물쇠 가를 고르고 홈의 수가 같다고 썼으나 종류를 정하는 것을 밝히지 않음", item)


def test_line_numbers_are_not_values_to_compare():
    item = {"type": WRITTEN, "stem": "말하는 이가 바뀌는 곳을 고르시오.", "box": ["1연 새가 운다", "2연 내가 운다"]}
    assert lock_faults("자물쇠 가이다. 새가 운다.", item=item) == []

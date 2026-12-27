"""교사가 정한 난이도와 문항정보표의 분포를 견주는 확인 (사용자 결정 2026-12-27)."""
import pytest

import make_exam
from exam_level import LEVELS, check_level
from test_make_exam import HEAD, INFO, exam, write

EXAM_HEAD = {**HEAD, "exam": "1학기 중간고사"}


def table(hard, middle, easy, names=("어려움", "보통", "쉬움")):
    levels = [names[0]] * hard + [names[1]] * middle + [names[2]] * easy
    return [{"header": ["문항", "난이도"], "rows": [[str(n), one] for n, one in enumerate(levels, 1)] + [["합계", ""]]}]


@pytest.mark.parametrize("level,counts", [("쉽게", (2, 10, 8)), ("보통", (4, 12, 4)), ("어렵게", (6, 11, 3)), ("보통", (5, 11, 4)),
                                          ({"어려움": 40, "보통": 40, "쉬움": 20, "말": "평균 60점쯤"}, (8, 8, 4))])
def test_answer_and_table_agree(level, counts):
    assert check_level(level, table(*counts), True) == []


@pytest.mark.parametrize("level,counts", [("어렵게", (4, 12, 4)), ("쉽게", (4, 12, 4)), ("보통", (6, 11, 3)), ({"어려움": 40, "보통": 40, "쉬움": 20}, (4, 12, 4))])
def test_more_than_one_item_apart_stops(level, counts):
    with pytest.raises(ValueError, match="교사가 정한 난이도와 다름"):
        check_level(level, table(*counts), True)


def test_school_words_are_read_and_unknown_ones_are_told():
    assert check_level("보통", table(4, 12, 4, ("상", "중", "하")), True) == []
    with pytest.raises(ValueError, match="읽지 못함"):
        check_level("보통", table(4, 12, 4, ("킬러", "중", "하")), True)


@pytest.mark.parametrize("level", ["아주 어렵게", {"어려움": 50, "보통": 60, "쉬움": 20}, {"어려움": 100}, 3])
def test_unknown_level_is_refused(level):
    with pytest.raises(ValueError, match="level은"):
        check_level(level, table(4, 12, 4), True)


def test_every_choice_adds_up_to_a_hundred():
    assert [sum(shares) for shares in LEVELS.values()] == [100, 100, 100]


def test_regular_exam_needs_the_level_and_small_tests_do_not(tmp_path, capsys):
    small, big = write(tmp_path, exam(info=INFO), "작은.json"), write(tmp_path, exam(head=EXAM_HEAD, info=INFO), "큰.json")
    assert make_exam.main([small, str(tmp_path / "가")]) == 0
    capsys.readouterr()
    assert make_exam.main([big, str(tmp_path / "나")]) == 1
    said = capsys.readouterr()
    assert '지시의 "level"에 적어야' in said.out + said.err and not (tmp_path / "나").exists()


def test_regular_exam_with_the_level_is_made(tmp_path):
    assert make_exam.main([write(tmp_path, exam(head=EXAM_HEAD, info=INFO, level="보통")), str(tmp_path / "다")]) == 0

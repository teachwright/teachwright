"""성취기준이 시험 단원과 맞는지 알리기 (Codex 호환 시험 11차 문제 29, 2026-12-16)."""
import pytest

from exam_standards import standard_notes


@pytest.fixture
def data(tmp_path):
    (tmp_path / "middle").mkdir()
    (tmp_path / "middle" / "m001.md").write_text(
        "| 코드 | 성취기준 |\n|---|---|\n| [9과02-01] | 세포의 구조와 기능을 추론한다. |\n"
        "| [9과12-01] | 광합성 과정을 이해한다. |\n| [9사01-01] | 광합성과 상관없는 과목이다. |\n", encoding="utf-8")
    return tmp_path


def test_standard_of_another_unit_is_noted(data):
    note, = standard_notes("성취기준 [9과02-01] 세포", "광합성 형성평가", "과학", data)
    assert "[9과02-01]" in note and "[9과12-01] 광합성 과정을" in note and "[9사01-01]" not in note


@pytest.mark.parametrize("written, exam", [
    ("[9과12-01]", "광합성 형성평가"),                      # 맞음
    ("[9과02-01], [9과12-01]", "광합성 형성평가"),          # 하나라도 맞으면 함께 쓴 것
    ("[9과02-01]", "1학기 중간고사"),                       # 핵심어가 없음
    ("[9과02-01]", "전자기 유도 단원평가"),                 # 견줄 것이 없음
    ("[9과99-01]", "광합성 형성평가"),                      # 자료에 없는 코드
    ("코드 없음", "광합성 형성평가")])
def test_nothing_is_said_when_it_cannot_be_judged(written, exam, data):
    assert standard_notes(written, exam, "과학", data) == []


def test_missing_data_is_not_an_error(tmp_path):
    assert standard_notes("[9과02-01]", "광합성 형성평가", "과학", tmp_path / "없음") == []

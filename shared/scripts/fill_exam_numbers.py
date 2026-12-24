"""시험지에 찍는 문항 번호와, 그 번호로 적는 서답형 확인 안내. 표준 라이브러리만 쓴다."""

from __future__ import annotations

import re
from collections import Counter
from pathlib import Path

from fill_exam_parse import WRITTEN, ExamForm, read_exam
from fill_exam_spec import PASSAGE, _validate
from fill_hwpx import read_form
from written_notice import written_notice


def _written_prefix(exam: ExamForm) -> str:
    """양식이 서답형을 "서답형 1"처럼 따로 셀 때 번호 앞의 말. 선택형에 이어 세면 빈 글."""
    written = exam.frame_of(WRITTEN)
    return written.prefix if written is not None else ""


def assign_numbers(exam: ExamForm, named: list[tuple[str, dict]]) -> dict[int, int]:
    """선택형은 1부터 잇고, 양식의 서답형이 "서답형 1"처럼 따로 세면 서답형도 1부터 잇는다."""
    apart = bool(_written_prefix(exam))
    counts: Counter = Counter()
    numbers = {}
    for position, (_, item) in enumerate(named):
        if item["type"] == PASSAGE:
            continue
        group = "written" if apart and item["type"] == WRITTEN else "choice"
        counts[group] += 1
        numbers[position] = counts[group]
    return numbers


def exam_written_notice(form: Path, spec: dict) -> str:
    """이 양식으로 만든 시험지의 서답형 번호를 적은 확인 안내. 서답형이 없으면 빈 글."""
    named = _validate(spec)[1]
    if not any(item["type"] == WRITTEN for _, item in named):
        return ""
    exam = read_exam(read_form(Path(form)))
    numbers = assign_numbers(exam, named)
    name = re.sub(r"\W", "", _written_prefix(exam))          # "[서답형 1]" 꼴이면 앞말에 여는 괄호가 함께 있다
    return written_notice([numbers[at] for at, (_, item) in enumerate(named) if item["type"] == WRITTEN], name)

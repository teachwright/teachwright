"""정답지·문항정보표에 적은 성취기준이 시험 단원과 다른 영역의 것이면 알린다. 표준 라이브러리만 쓴다.

광합성 형성평가에 세포 단원의 [9과02-01]을 적은 일이 있다 (Codex 호환 시험 11차 문제 29, 2026-12-16). 막지는 않는다.
"""

from __future__ import annotations

import re
from pathlib import Path

CODE = re.compile(r"\[(\d+[가-힣A-Za-z]+)(\d+-\d+)\]")
ROW = re.compile(r"^\|\s*(\[\d+[가-힣A-Za-z]+\d+-\d+\])\s*\|\s*(.+?)\s*\|", re.M)
COMMON_WORD = re.compile(r"평가|고사|시험|학기|학년|단원|모의|문항|문제|연습|대단원|중단원|^\d")
DATA = Path(__file__).resolve().parent.parent / "references" / "curriculum" / "2022"
MAX_SHOWN = 3


def _standards(prefix: str, folder: Path) -> dict[str, str]:
    """{코드: 원문}. prefix는 "9과"처럼 학교급과 과목. 같은 코드가 여러 과목에 있으면 글을 이어 붙인다."""
    found: dict[str, str] = {}
    for path in sorted(folder.rglob("*.md")):
        for code, text in ROW.findall(path.read_text(encoding="utf-8")):
            if CODE.fullmatch(code)[1] == prefix:
                found[code] = f"{found[code]} / {text}" if code in found else text
    return found


def _topics(exam: str, subject: str) -> list[str]:
    """시험 이름의 단원 핵심어("광합성 형성평가" → 광합성)."""
    return [word for word in re.findall(r"[가-힣A-Za-z0-9]{2,}", exam) if word != subject and not COMMON_WORD.search(word)]


def standard_notes(written: str, exam: str, subject: str = "", folder: Path = DATA) -> list[str]:
    """written에 적힌 코드의 원문에 핵심어가 하나도 없는데, 같은 과목에 핵심어가 든 성취기준이 있으면 알린다."""
    cited = {found.group(0): found[1] for found in CODE.finditer(written)}
    topics = _topics(exam, subject)
    if not cited or not topics or not folder.is_dir():
        return []
    known: dict[str, str] = {}
    for prefix in sorted(set(cited.values())):
        known.update(_standards(prefix, folder))
    used = [code for code in cited if code in known]
    if not used or any(topic in known[code] for code in used for topic in topics):
        return []
    better = [f"{code} {text.rstrip('.')}" for code, text in known.items() if any(topic in text for topic in topics)]
    if not better:
        return []
    return [f"적은 성취기준({', '.join(used)})의 원문에 이 시험의 핵심어({', '.join(topics)})가 없습니다. 핵심어가 든 성취기준: "
            f"{' / '.join(better[:MAX_SHOWN])}. 이 가운데 문항이 묻는 것을 쓰고, 다른 영역의 성취기준을 일부러 썼으면 답변에 까닭을 밝히세요"]

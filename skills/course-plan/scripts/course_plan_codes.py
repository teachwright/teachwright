"""적은 성취기준 코드가 실제로 있는지 본다. 자료는 스킬에 함께 실린 Teachwright Curriculum Atlas(2022 개정)다."""

from __future__ import annotations

import re
from pathlib import Path

HERE = Path(__file__).resolve()
FOLDERS = (HERE.parents[1] / "references" / "curriculum" / "2022",          # 묶은 스킬
           HERE.parents[3] / "shared" / "curriculum" / "2022")              # 저장소
LISTED = re.compile(r"^\|\s*\[([^\]\s]+)\]\s*\|", re.M)                       # 표의 "| [코드] | 문장 |" 줄
MAX_SHOWN = 8


def real_codes(folders: tuple[Path, ...] = FOLDERS) -> set[str]:
    """실린 자료의 코드. 자료를 찾지 못하거나 읽지 못하면 빈 집합."""
    folder = next((folder for folder in folders if folder.is_dir()), None)
    if folder is None:
        return set()
    try:
        return {code for path in folder.glob("*/*.md") for code in LISTED.findall(path.read_text(encoding="utf-8"))}
    except (OSError, UnicodeError):
        return set()


def unknown_code_warnings(info: dict, codes: set[str], folders: tuple[Path, ...] = FOLDERS) -> list[str]:
    """자료에 없는 코드. 다른 교육과정이거나 자료가 없으면 확인하지 못했다고 알린다."""
    if not codes:
        return []
    if info["curriculum"] and "2022" not in info["curriculum"]:
        return [f"성취기준 코드가 실제로 있는지 확인하지 못함: 실린 자료는 2022 개정인데 이 계획은 {info['curriculum']}임. 고시 원문과 견주기"]
    known = real_codes(folders)
    if not known:
        return ["성취기준 코드가 실제로 있는지 확인하지 못함: 스킬에 실린 성취기준 자료를 읽지 못함"]
    wrong = sorted(codes - known)
    if not wrong:
        return []
    more = f" 외 {len(wrong) - MAX_SHOWN}개" if len(wrong) > MAX_SHOWN else ""
    return [f"2022 개정 성취기준에 없는 코드 {len(wrong)}개: {', '.join(wrong[:MAX_SHOWN])}{more}. 코드를 자료에서 다시 찾아 고치기"]

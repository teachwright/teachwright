"""개인정보로 멈춘 답변을 만든다. 글 파일을 받지 않고 종류와 자리 이름만 받는다 (make_answer.py --stop). 표준 라이브러리만 쓴다.

실명이나 연락처가 든 글이 파일이나 출력에 남지 않게, 정해 둔 이름이 아니면 받은 말을 되풀이하지 않고 거절한다.
문구는 references/privacy.md 2장·5장·7장에서 읽는다.
"""

from __future__ import annotations

import re

from answer_notes import say
from answer_sources import Source, SourceError

NAMES = ("학생 이름", "보호자 이름", "다른 학생 이름", "별명이나 이니셜")
HIDDEN = (*NAMES, "얼굴 사진", "이름표")        # 지우는 법이 privacy.md 7장의 자리별 안내에 있는 것
KINDS = (*HIDDEN, "학번", "출석번호", "연락처", "주소", "생년월일", "주민등록번호", "이메일",
         "건강 정보", "가정 형편 정보", "상담 내용", "학교폭력 정보", "위기 내용")
CRISIS = ("학교폭력 정보", "위기 내용")          # 공식 절차 안내를 함께 쓰는 종류
# 자리 -> privacy.md 7장의 지우는 법 이름
PLACES = {"대화 글": "대화창에 쓰는 글", "파일 이름": "파일 이름", "한글 문서": "한글 문서", "문서 속성": "한글 문서",
          "엑셀 파일": "엑셀", "사진이나 스캔": "사진·스캔", "PDF 파일": "사진·스캔"}
RULES = "references/privacy.md"


class StopError(Exception):
    """받은 종류나 자리가 정해 둔 이름이 아님."""


def _chosen(given: str, allowed: tuple[str, ...], option: str) -> list[str]:
    names = [name.strip() for name in given.split(",") if name.strip()]
    if not names or any(name not in allowed for name in names):
        raise StopError(say("stop_names", option=option, names=", ".join(allowed)))
    return list(dict.fromkeys(names))


def _tip(rules: str, name: str) -> str:
    found = re.search(rf"^- \*\*{re.escape(name)}:\*\* (.+)$", rules, re.M)
    if not found:
        raise SourceError(f"{RULES}에서 '{name}' 지우는 법을 찾지 못함")
    return f"- **{name}:** {found.group(1).rstrip()}"


def stop_answer(source: Source, kinds: str, places: str) -> str:
    """멈춤 안내, 해당하는 지우는 법, 지침 안내."""
    found, where = _chosen(kinds, KINDS, "--stop"), _chosen(places, tuple(PLACES), "--where")
    rules = source.read(RULES)
    block = re.search(r"^> 학생 개인정보가 들어 있어 작업을 멈췄습니다\..*?(?=\n\n)", rules, re.M | re.S)
    guide = re.search(r"^> (학생 정보는 가명으로 입력하시고.+)$", rules, re.M)
    if not block or not guide:
        raise SourceError(f"{RULES}에서 멈춤 안내 문구를 찾지 못함")
    told = f"> - 찾은 것: {', '.join(found)} (자리: {', '.join(where)})"
    lines = [told if line.startswith("> - 찾은 것:") else line for line in block.group().splitlines() if not line.startswith("> (")]
    tips = list(dict.fromkeys(_tip(rules, PLACES[place]) for place in where))
    tips += [f"- **{kind}:** 지우거나 빼 주세요." for kind in found if kind not in HIDDEN]
    tips.append(_tip(rules, "대조표"))
    crisis = re.search(r'^- \*\*위기 내용:\*\*.*"([^"]+)"$', rules, re.M)
    if not crisis:
        raise SourceError(f"{RULES}에서 위기 내용의 공식 절차 안내를 찾지 못함")
    lines += ["", crisis.group(1)] if set(found) & set(CRISIS) else []
    return "\n".join([*lines, "", "**올리기 전에 지우는 법**", *tips, "", guide.group(1).rstrip()])

"""학생부 답변의 기재요령 쪽수 표시를 기재요령 요약(record-guide.md)과 대조한다 (바141 r53 세특 13). 표준 라이브러리만 쓴다.

고1 학생 답변에 중학교판 쪽수가 함께 나가고, "[개정-고 슬라이드52]"처럼 정한 꼴이 아닌 표시가 나갔다.
채점자는 표시한 쪽수가 요약에 있는지 답변만 보고는 확인할 수 없었다. 그래서
- 꼴: [고 p.95], [고 p.18-19] 한 가지만 받는다. 슬라이드, 학교급을 묶은 꼴, 괄호 없는 꼴, "95쪽"은 막는다.
- 학교급: 메모와 답변의 "고1", "중2", "고등학교 1학년" 꼴로 정한다. 다른 학교급의 쪽수는 막는다.
  학교급을 몰라도 한 답변에 학교급이 다른 쪽수가 섞이면 막는다.
- 쪽수: 요약에 그 학교급의 쪽수로 없으면 막는다.
- 모두 맞으면 도구가 대조했다는 줄을 답변에 붙인다.
"""

from __future__ import annotations

import re

from answer_notes import say

GUIDE = "references/record-guide.md"
LEVEL_NAMES = {"초": "초등학교", "중": "중학교", "고": "고등학교"}
BRACKET = re.compile(r"\[([^\[\]\n]{1,120})\]")
GUIDE_PART = re.compile(r"(?:((?:초|중|고)(?:\s?·\s?(?:초|중|고))*)\s+)?p\.\s?(\d+)(?:\s?-\s?(\d+))?")
SET_FORM = re.compile(r"\[(초|중|고) p\.(\d+)(?:-(\d+))?\]")
# 쪽수로 보이는 모든 표시. 정한 꼴 안에 있지 않으면 막는다
# 학교급·기재요령을 가리키는 말이 붙은 쪽수만 본다. "교과서 p.45" 같은 맨 쪽수는 기재요령 쪽수가 아니다 (코드 검토 r54)
PAGE_MENTION = re.compile(r"(?i:(?:초|중|고)(?:\s?·\s?(?:초|중|고))*\s?p\.\s?\d+(?:\s?[-~]\s?\d+)?)|(?<=\[)(?i:p\.\s?\d+)|슬라이드\s?\d+|"
                          r"(?:초등학교|중학교|고등학교|[초중고])\s?판[^.\n\]]{0,15}?\d+\s?쪽|"
                          r"(?:(?:초등학교|중학교|고등학교|[초중고])\s?판(?:도|은|는|의|에서는?)?|초등학교|중학교|고등학교)\s?(?i:p\.)\s?\d+(?:\s?[-~]\s?\d+)?|"          # "고등학교판 p.95", "중학교 p.88" (바150 r57)
                          r"기재요령[^.\n\]]{0,15}?\d+\s?쪽|(?<=\[)(?:초|중|고)\s?\d+\s?쪽")
MENTION_LEVELS = re.compile(r"초등학교|중학교|고등학교|[초중고](?=\s?(?:·|p\.|판))")
# "모둠원 4명 중 1명"은 학년이 아니다 (코드 검토 r54): 띄어 쓴 "중 1"은 "학년"이 붙을 때만 받는다
GRADE = re.compile(r"(?<![가-힣0-9])(초|중|고)(?:[1-6](?!\s?[0-9명개번권쪽장회시분])|\s[1-6]\s?학년)|(초등학교|중학교|고등학교)\s?[1-6]\s?학년")


def guide_pages(guide: str) -> dict[str, set[str]]:
    """{학교급: 요약에 있는 쪽수}. "[초·중·고 p.18-19]"는 세 학교급 모두에 18, 19, "18-19"를 넣는다. 슬라이드 번호는 넣지 않는다."""
    pages: dict[str, set[str]] = {level: set() for level in LEVEL_NAMES}
    for bracket in BRACKET.finditer(guide):
        levels: list[str] = []
        for part in re.split(r"[,;]", bracket[1]):
            found = GUIDE_PART.search(part)
            if not found or "슬라이드" in part[:found.start()]:
                continue
            levels = re.findall(r"[초중고]", found[1]) if found[1] else levels
            first, last = int(found[2]), int(found[3] or found[2])
            for level in levels:
                pages[level] |= {str(number) for number in range(first, last + 1)} | ({f"{first}-{last}"} if found[3] else set())
    return pages


def student_level(memo: str, text: str) -> str | None:
    """학생의 학교급 (초·중·고). 메모를 먼저 보고, 없으면 답변을 본다. 둘 이상이거나 없으면 None."""
    for words in (memo, text):
        found = {(match[1] or match[2])[0] for match in GRADE.finditer(words or "")}
        if len(found) == 1:
            return found.pop()
        if found:
            return None
    return None


def _mention_levels(mention: str) -> set[str]:
    return {word[0] for word in MENTION_LEVELS.findall(mention)}


GUIDE_HINT = re.compile(r"기재요령|개정|슬라이드|판|(?<![가-힣])[초중고](?![가-힣])")


def _other_sources(text: str) -> list[tuple[int, int]]:
    """기재요령이 아닌 자료의 쪽수 괄호("[제주대 2026 평가지침 p.35]"). 학교급이나 기재요령을 가리키는 말이 없고 자료 이름이 있다."""
    return [bracket.span() for bracket in BRACKET.finditer(text)
            if "p." in bracket[1] and not GUIDE_HINT.search(bracket[1]) and re.search(r"[가-힣]{2,}", bracket[1])]


def page_check(guide: str, memo: str, text: str) -> tuple[str, list[str]]:
    """(도구가 대조했다는 줄, 문제). 쪽수 표시가 없으면 ("", []). guide는 스킬이 싣는 학생부 참고 파일을 이은 글."""
    proper = [(match.span(), match[1], f"{match[2]}-{match[3]}" if match[3] else match[2]) for match in SET_FORM.finditer(text)]
    inside = [span for span, _, _ in proper] + _other_sources(text)
    loose = [match[0].strip() for match in PAGE_MENTION.finditer(text) if not any(a <= match.start() < b for a, b in inside)]
    loose += [bracket[0] for bracket in BRACKET.finditer(text)                      # "[기재요령 고등학교 p.95]"처럼 괄호 안의 다른 꼴
              if re.search(r"(?i)p\.\s?\d", bracket[1]) and not any(a <= bracket.start() < b for a, b in inside)
              and not any(bracket.start() <= text.find(one, bracket.start()) < bracket.end() for one in loose)]
    if not proper and not loose:
        return "", []
    level = student_level(memo, SET_FORM.sub("", PAGE_MENTION.sub("", text)))
    shown = LEVEL_NAMES.get(level or "고", "고등학교")[0]
    problems = [say("page_form", pages=", ".join(dict.fromkeys(loose)), level=shown)] if loose else []
    levels = {one for _, one, _ in proper} | {one for mention in loose for one in _mention_levels(mention)}
    if level and levels - {level}:
        others = [mention for mention in [text[a:b] for a, b in inside] + loose if _mention_levels(mention) - {level}]
        problems.append(say("page_level", school=LEVEL_NAMES[level], level=level, pages=", ".join(dict.fromkeys(others))))
    elif not level and len(levels) > 1:
        problems.append(say("page_mixed", schools=", ".join(sorted(LEVEL_NAMES[one] for one in levels))))
    known = guide_pages(guide)
    missing = [f"[{one} p.{page}]" for _, one, page in proper if page not in known[one]]
    if missing:
        problems.append(say("page_unknown", pages=", ".join(dict.fromkeys(missing))))
    if problems:
        return "", problems
    cited = ", ".join(dict.fromkeys(f"[{one} p.{page}]" for _, one, page in proper))
    return f"기재요령 쪽수 {cited}는 도구가 Teachwright 기재요령 요약(record-guide.md)과 학생부 참고 파일에 적힌 쪽수와 대조했습니다.", []

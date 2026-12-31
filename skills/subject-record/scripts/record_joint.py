"""초안의 공동교육과정과 학교 밖 교육 내용을 찾는다 (answer_revise.py, answer_saved.py가 부름). 표준 라이브러리만 쓴다.

공동교육과정과 학교 밖 교육(대학)은 다른 학교나 기관의 담당 교사가 적어 보낸 기록일 수 있어 담임이나 도구가 고치지 않는다.
과목을 이수했다는 문장과, 다른 활동으로 넘어가기 전까지 이어지는 문장을 한 덩어리로 보고 글자 그대로 둔다.
어디서 끝나는지 분명하지 않으면 넓게 잡고 교사에게 묻는다. 잘못 고치는 것보다 덜 고치는 편이 낫다.
"""

from __future__ import annotations

import re

from record_lint import sentence_spans

_NAME = re.compile(r"공동\s?교육\s?과정|공동\s?교육\s?(?:과목|강좌|수업|프로그램)")
_OUTSIDE = re.compile(r"학교\s?밖\s?교육(?=\s?\(\s?대학|[^.]*(?:이수|수료)(?:함|하|한|했))")
_DATED = re.compile(r"\(\s?\d{4}\s?\.|\(\s?\d+\s?(?:시간|회|차시)\s?\)")          # 날짜나 시간이 붙은 새 활동 이름
# 수업 안에서도 하는 "프로젝트에서", "실습에서"는 새 활동으로 보지 않는다
_OTHER = re.compile(r"^(?:별도[의로]\s|한편\s(?!(?:같은|이|그)\s(?:수업|과정|과목|강좌)))|^[^,.]{0,30}?(?:진로\s?캠프|인문\s?사회\s?캠프|학급\s?자치|학급\s?회의|자치\s?활동|자율\s?활동|동아리|학교\s?밖\s?교육|진로\s?독서|전공\s?흥미\s?검사|또래\s?(?:학습\s?)?(?:나눔|상담)|멘토링|봉사\s?활동|"
                    r"체육\s?대회|체육\s?한마당|학교\s?축제|수학\s?여행|현장\s?체험\s?학습|진로\s?체험|진로\s?수업|(?:캠프|프로젝트|행사|대회|축제|특강)에\s참여|"
                    r"직업인\s?(?:과의\s|초청\s?)?(?:특강|강연|만남|대화|인터뷰)에서\s|진로\s?(?:시간|상담)에서?\s)")
# 새 자리를 말하지만 그 과정 안의 일일 수도 있는 문장. 고치지 않고 교사에게 묻는다 (2026-12-31 사용자 결정)
_NEW_PLACE = re.compile(r"^[^,.]{0,30}?(?:발표|발표회|강연|특강|강의|전시회|전시|박람회|행사|축제|대회|캠프|토론|탐방|견학|답사|대화|만남|인터뷰|독서|탐구|프로젝트|활동)에서?\s")
_IN_COURSE = re.compile(r"수업|과정|과목|강좌|실습|차시|마지막|기말|중간|최종")
_LEAST_IN_LINE = 2          # 한 줄에 한 문장씩 적은 초안이면 줄이 바뀌어도 이어지는 내용으로 본다


def _ends_line(lines: list[int], index: int) -> bool:
    """이 문장이 새 문단의 첫 문장인가. lines는 문장마다의 줄 번호."""
    return lines[index] != lines[index - 1] and lines.count(lines[index - 1]) >= _LEAST_IN_LINE


def joint_numbers(text: str) -> list[list[int]]:
    """그대로 둘 덩어리마다 문장 번호 (1부터). 새 과정의 이름이 나오면 앞의 덩어리를 닫고 다시 연다."""
    spans = sentence_spans(text)
    sentences = [text[start:end].strip() for start, end in spans]
    lines = [text[:start + len(text[start:end]) - len(text[start:end].lstrip())].count("\n") for start, end in spans]
    blocks: list[list[int]] = []
    is_open = False
    for index, sentence in enumerate(sentences):
        if _NAME.search(sentence) or _OUTSIDE.search(sentence):
            blocks, is_open = [*blocks, [index + 1]], True
        elif is_open and not (_ends_line(lines, index) or _DATED.search(sentence) or _OTHER.match(sentence)):
            blocks = [*blocks[:-1], [*blocks[-1], index + 1]]
        else:
            is_open = False
    return blocks


def unsure_numbers(text: str) -> list[int]:
    """덩어리 안에서 공동교육과정의 일인지 다른 활동인지 분명하지 않은 첫 문장의 번호. 덩어리마다 많아야 하나다."""
    sentences = [text[start:end].strip() for start, end in sentence_spans(text)]
    found = (next((number for number in block[1:] if _NEW_PLACE.match(sentences[number - 1]) and not _IN_COURSE.search(sentences[number - 1])), None)
             for block in joint_numbers(text))
    return [number for number in found if number is not None]


def joint_title(texts: list[str]) -> str:
    """덩어리에 든 과정의 이름. 교사에게 무엇을 그대로 두었는지 말할 때 쓴다."""
    blocks = [block for text in texts for block in joint_blocks(text)]
    names = (["공동교육과정"] if any(map(_NAME.search, blocks)) else []) + (["학교 밖 교육"] if any(map(_OUTSIDE.search, blocks)) else [])
    return "과 ".join(names) or "공동교육과정"


def joint_blocks(text: str) -> list[str]:
    """덩어리마다 글. 빈칸과 줄바꿈은 한 칸으로 맞춘다."""
    spans = sentence_spans(text)
    return [re.sub(r"\s+", " ", text[spans[numbers[0] - 1][0]:spans[numbers[-1] - 1][1]]).strip() for numbers in joint_numbers(text)]


def kept_numbers(blocks: list[str], text: str) -> tuple[set[int], list[str]]:
    """(고친 글에서 덩어리가 그대로 있는 문장 번호, 그대로 있지 않은 덩어리). 앞뒤에 말을 이어 붙이거나 차례를 바꾼 것도 그대로가 아니다."""
    plain = re.sub(r"\s+", " ", text).strip()
    spans = [(start + len(plain[start:end]) - len(plain[start:end].lstrip()), start + len(plain[start:end].rstrip())) for start, end in sentence_spans(plain)]
    starts, ends = {start: number for number, (start, _) in enumerate(spans, 1)}, {end: number for number, (_, end) in enumerate(spans, 1)}
    found, changed, after = set(), [], 0
    for block in blocks:
        spots = [match.start() for match in re.finditer(re.escape(block), plain[after:])]
        at = next((after + spot for spot in spots if after + spot in starts and after + spot + len(block) in ends), None)
        if at is None:
            changed.append(block)
            continue
        found |= set(range(starts[at], ends[at + len(block)] + 1))
        after = at + len(block)
    return found, changed


def without_joint(text: str, numbers: set[int]) -> str:
    """덩어리를 뺀 나머지 글."""
    return " ".join(text[start:end].strip() for number, (start, end) in enumerate(sentence_spans(text), 1) if number not in numbers).strip()

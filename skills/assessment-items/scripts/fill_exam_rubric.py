"""서답형 채점 기준이 문두에서 묻지 않은 것 때문에 점수를 깎는지 본다. 표준 라이브러리만 쓴다.

"두 입자의 수를 이용하여 설명하시오"라고 묻고 "수만 견주고 전하의 양과 관련짓지 않음"을 5점 중 3점으로 두었다 (r73 문항 1).
안내 글로는 되풀이되어, 깎는 칸이 말하는 "빠진 것"이 문두에 없으면 문두의 어느 말이 그것을 묻는지 그대로 옮겨 적게 한다.
"""

from __future__ import annotations

import re

from fill_exam_judge import Question, ask
from fill_exam_parse import WRITTEN

WRITTEN_TITLE = re.compile(r"(?:서답형|서술형|논술형)\s*(\d+)(?!\s*[~∼～,·-]\s*\d)")     # "서답형 1~3"은 한 문항이 아니라 행의 번호를 본다
AFTER_RUBRIC = re.compile(r"유사 답안|피드백|교육과정|성취기준|출처|해설|정답표")
END_POINTS = re.compile(r"[\s(:：]+(\d+(?:\.\d+)?)\s*점\s*[).]*\s*$")
POINTS = re.compile(r"^\s*(?:(?:능숙|우수|보통|기초|노력 필요|도움 필요|잘함)\s*[(（]\s*)?(\d+(?:\.\d+)?)\s*점\s*[)）]?\s*[:：]?\s*")
SENTENCE_END = re.compile(r"\s/\s|\n|(?<=[음함임됨짐])[.,]\s*(?:또는\s+)?")
ONLY = re.compile(r"(?:만|까지만)\s+(?:[가-힣]+(?:하|쓰|들|적|옮기|견주|비교)[가-힣]*|쓰고|써서?|써|씀|듦|들어)[,\s]*|(?:썼|했|하였|들었|나누었|판단했|설명했)으나[,\s]*")
MISSING = re.compile(r"(?:않음|않고|없음|없거나|빠짐|빠지)")
PARTICLE = re.compile(r"(?:으로|에서|에게|까지|부터|이라는|라는|이라고|라고|과의|와의|들을|들이|이나|[을를이가은는과와의에도로])$")
COMMON = {"내용", "설명", "이어", "쓰지", "않음", "없음", "답이", "또는", "가운데", "하나", "둘을", "틀리게", "틀림", "관련짓지", "관련", "연결", "빠짐", "밝히지", "잇지", "드러나지", "그것", "까닭", "이유", "근거",
          "나머지", "가지", "다른", "대한", "관한", "이상", "구체적인", "구한", "고친", "바른", "올바른", "개인"}
SAME = {"개수": r"몇|수를", "결론": r"판단|옳은지|맞는지|구분|분류", "풀이": r"과정"}     # 문두가 다른 말로 묻는 것
OF = re.compile(r"[가-힣]{2,}의\s[가-힣]+")
CONDITION = re.compile(r"<\s*(?:조건|물음)\s*>|^\s*조건\s*[:：]?|^\s*\(1\)")
VERB_END = re.compile(r"(?:지|게|고|서|며|다는|임을|함을|음을|한다|된다|하여|따라|거나|으나|지만)$")


def _tight(text: str) -> str:
    return re.sub(r"\s", "", text)


def _asked(item: dict) -> str:
    """문두와, 자료 상자에 따로 적은 조건·물음."""
    box = item.get("box") or []
    lines = [str(line) for line in (box if isinstance(box, list) else [box])]
    start = next((at for at, line in enumerate(lines) if CONDITION.search(line)), len(lines))
    return "\n".join([str(item.get("stem")), *lines[start:]])


def rubric_levels(key: object) -> dict[int, list[tuple[float, str]]]:
    """서답형 번호마다, 채점표에 적힌 차례대로 (점수, 수행 수준의 글)."""
    found: dict[int, list[tuple[float, str]]] = {}
    number = 0
    for block in key if isinstance(key, list) else []:
        if not isinstance(block, dict):
            continue
        title = WRITTEN_TITLE.search(str(block.get("text", ""))) if block.get("type") == "heading" else None
        if title or (block.get("type") == "heading" and re.search(r"\d\s*[~∼～]\s*\d|단답형|서술형|논술형|" + AFTER_RUBRIC.pattern, str(block.get("text")))):
            number = int(title.group(1)) if title else 0
        if block.get("type") == "table":
            for at, points, level in _row_levels(block.get("rows"), number):
                found.setdefault(at, []).append((points, level))
    return found


def _row_levels(rows: object, number: int) -> list[tuple[int, float, str]]:
    """(서답형 번호, 점수, 수행 수준의 글). 첫 칸에 "서답형 2"가 있으면 그 행부터는 그 번호다."""
    parts = []
    for row in rows if isinstance(rows, list) else []:
        cells = [str(cell.get("text", "") if isinstance(cell, dict) else cell) for cell in row] if isinstance(row, list) else []
        title = WRITTEN_TITLE.match(cells[0].strip()) if cells else None
        number = int(title.group(1)) if title else number
        for at, cell in enumerate(cells):
            before = cells[at - 1] if at else ""                      # "이온의 형성 (10점)" 같은 요소 이름 뒤의 칸은 수행 수준이 아니다
            for text in re.split(r"\n|\s/\s", cell) if number else []:
                points = POINTS.match(text) or END_POINTS.search(text) or POINTS.match(before)
                level = END_POINTS.sub("", POINTS.sub("", text)).strip()
                if points and re.search(r"[가-힣]{2}", level):
                    parts.append((number, float(points.group(1)), level))
    return parts


def _missing_words(level: str) -> list[str]:
    """ "수만 쓰고 전하의 양과 관련짓지 않음"에서 빠졌다고 한 것의 낱말(전하, 양)."""
    words = []
    for sentence in SENTENCE_END.split(level):
        cut = ONLY.search(sentence)
        if cut is None or not MISSING.search(sentence[cut.end():]):
            continue
        clause = sentence[cut.end():MISSING.search(sentence, cut.end()).start()]
        for phrase in OF.findall(clause):                                  # "전하의 양"은 한 덩어리로 본다. "전하"만 문두에 있어도 양은 묻지 않은 것이다
            words.append(PARTICLE.sub("", phrase))
        for word in re.findall(r"[가-힣A-Za-z]+", OF.sub(" ", clause)):
            stem = PARTICLE.sub("", word) if len(word) > 1 else word
            if len(stem) > 1 and stem not in COMMON and word not in COMMON and not VERB_END.search(word):
                words.append(stem)
    return words


def _is_asked(word: str, asked: str) -> bool:
    return _tight(word) in _tight(asked) or (word in SAME and re.search(SAME[word], asked) is not None)


def rubric_notes(named: list[tuple[str, dict]], key: object) -> list[str]:
    """깎는 칸이 빠졌다고 말하는 것이 문두와 조건에 없으면 알린다."""
    levels = {number: [text for points, text in found if points > 0 and MISSING.search(text)] for number, found in rubric_levels(key).items()}
    notes = []
    written = [(where, item) for where, item in named if item.get("type") == WRITTEN]
    for number, (where, item) in enumerate(written, 1):
        asked = _asked(item)
        unasked = [level for level in levels.get(number, []) if any(not _is_asked(word, asked) for word in _missing_words(level))]
        if unasked:
            notes.append(_question(f"서답형 {number}", asked, unasked))
    return notes


def _question(where: str, asked: str, unasked: list[str]) -> Question:
    told = " / ".join(f'"{level}"' for level in unasked)
    note = ask(f"{where}: 채점 기준에서 점수를 깎는 칸 {told}의 빠진 내용을 문두와 조건이 묻지 않습니다. 시킨 것을 다 쓴 답이 깎이지 않게, "
               "문두에 그 내용을 묻는 말을 더하거나 그 답을 만점으로 올려 주세요. 이미 묻고 있으면 문두의 그 말을 따옴표로 그대로 옮겨 적습니다. "
               "빠진 내용이 문두가 묻는 답이면 그 답을 문두에 적지 말고, 그 답을 묻는 말(예: ‘기준을 들어’)을 옮겨 적습니다", ("문두에 있음",), asked, unasked)
    note.source = asked
    return note

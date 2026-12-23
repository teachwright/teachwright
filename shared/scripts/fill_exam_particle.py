"""앞말과 맞지 않는 조사("입자은", "입자과")를 찾는다. 표준 라이브러리만 쓴다.

다른 문항의 단서를 없애려고 "이온"을 "입자"로 한꺼번에 바꾸면서 조사를 그대로 둔 보기가 학생용에 남았다 (r87 문항 1).
"관련지은"이나 "이어받는"을 막지 않으려고, 같은 시험지에서 바른 조사로도 쓰인 이름만 본다.
"""

from __future__ import annotations

import re
from collections.abc import Iterator

from fill_exam_judge import ask

READ = ("head", "items", "key", "info")
ENDS = r"(?![가-힣])"
# 받침이 없는 이름에 붙는 조사와 붙지 않는 조사, 받침이 있는 이름에 붙는 조사와 붙지 않는 조사.
# 낱말을 한꺼번에 바꾼 글에는 "입자를"이 없을 수 있어 "의", "는", "가"도 이름임을 알려 주는 것으로 본다.
# 받침 뒤의 "가"는 "음악가", "연못가"와 가를 수 없어 보지 않는다
OPEN_RIGHT, OPEN_WRONG = re.compile(rf"([가-힣]{{2,}})[를와의는가]{ENDS}"), re.compile(rf"([가-힣]{{2,}})(은|을|과|이|으로)(?:의|는|도)?{ENDS}")
CLOSED_RIGHT, CLOSED_WRONG = re.compile(rf"([가-힣]{{2,}})[과의]{ENDS}"), re.compile(rf"([가-힣]{{2,}})(는|를|와)(?:의|도)?{ENDS}")
FITS = {"은": "는", "을": "를", "과": "와", "이": "가", "으로": "로", "는": "은", "를": "을", "와": "과"}
SUBJECT = re.compile(r"(?:사회|국어|영어|한국사|세계사|한국어|독일어|중국어|일본어|제2외국어)과")      # 교과 이름의 "과"는 조사가 아니다
KINDS = ("낱말의 일부임", "일부러 틀리게 쓴 말임")


def _closed(word: str) -> bool:
    return (ord(word[-1]) - ord("가")) % 28 > 0


def _texts(value: object) -> Iterator[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for part in value.values():
            yield from _texts(part)
    elif isinstance(value, (list, tuple)):
        for part in value:
            yield from _texts(part)


def particle_notes(spec: dict) -> list[str]:
    """맞지 않는 조사가 붙은 말마다 알림 하나."""
    text = "\n".join(_texts([spec.get(name) for name in READ]))
    known = ({word for word in OPEN_RIGHT.findall(text) if not _closed(word)}
             | {word for word in CLOSED_RIGHT.findall(text) if _closed(word)})
    wrong = ([found for found in OPEN_WRONG.findall(text) if not _closed(found[0])]
             + [found for found in CLOSED_WRONG.findall(text) if _closed(found[0])])
    return [ask(f'"{word}{particle}"은 조사가 앞말과 맞지 않습니다. "{word}{FITS[particle]}"로 고쳐 주세요. 낱말을 한꺼번에 바꾸었으면 그 낱말이 든 문장을 모두 다시 읽습니다',
                KINDS, word, particle)
            for word, particle in dict.fromkeys(wrong) if word in known and not SUBJECT.fullmatch(word + particle)]

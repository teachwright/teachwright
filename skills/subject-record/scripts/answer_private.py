"""개인정보로 보이는 글을 찾고 가린다. 표준 라이브러리만 쓴다.

글자 꼴만으로 확실한 것만 본다: 전화번호, 주민등록번호, 이메일과, 이름표가 붙었거나 꼴이 분명한 학번, 생년월일, 집 주소.
활동 날짜와 행사 장소는 막지 않는다. 이름표 없는 학번과 이름은 꼴만으로 알 수 없어 안내문(privacy.md)의 확인 절차가 맡는다.
"""

from __future__ import annotations

import re

# 전각 글자(０-９ ＋ － ＠ 등)와 여러 줄표, 특수 빈칸을 같은 길이의 기본 글자로 바꾸어 찾는다
_SAME = {code: code - 0xFEE0 for code in range(0xFF01, 0xFF5F)}
_SAME |= dict.fromkeys(map(ord, "‐‑‒–—―−﹣－~～ㅡ"), "-") | dict.fromkeys(map(ord, "\u00a0\u2002\u2003\u2007\u2009\u202f\u3000"), " ")
_GAP = r"[-. )/_·]{0,3}"
_DATE = r"(?:(?:19|20)?\d{2}\s?[.\-/년]\s?\d{1,2}\s?[.\-/월]\s?\d{1,2}|(?:19|20)\d{6}|\d{6})(?!\d)"
_IS = r"\s*(?:[:|은는이(=\-]\s*)?"
_DAY = r"\d{1,2}\s?월\s?\d{1,2}\s?일|\d{1,2}[./]\d{1,2}(?![\d./])"          # 해 없는 날: "3월 5일", "03.05", "3/5"
_ADMIN = r"(?:[가-힣○△□◇●*]{1,8}(?:특별자치시|특별자치도|특별시|광역시|시|도|군|구|읍|면)\s?){0,3}"          # 주소 앞의 시·도·구 이름만 건너뛴다
_COUNT = r"차시|교시|명|분|시간|번째|학년|반|단원|km|m(?![a-z])|미터|킬로|걸음|번\s|번지임|회|가지|주|컷|편|개|권|장|쪽|년|월|일|차|위|등|점|살|세"          # 주소 뒤에 오지 않는 셈 단위
PRIVATE = {
    "전화번호": re.compile(rf"(?<![\d.])(?:\+?82[- (]{{0,3}}0?|0)1[016789]{_GAP}\d{{3,4}}{_GAP}\d{{4}}(?!\d)"),
    "주민등록번호": re.compile(r"(?<!\d)(?:\d{6}-[1-4]\d{6}|\d\d(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01]) {0,2}-? {0,2}[1-8]\d{6})(?!\d)"),
    "이메일": re.compile(r"(?<![A-Za-z0-9._+-])[A-Za-z0-9._+-]{1,64}@(?!\d+x\.)[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+"),
    "학번": re.compile(rf"(?:(?<![가-힣])|(?<=학생))학번{_IS}\d{{4,10}}(?!\d|\s?학?년|\s?(?:자리|개|가지)(?![가-힣]))"),
    "생년월일": re.compile(rf"(?:생년월일|(?<![가-힣\d])(?:생일|출생일?|태어난\s?날)){_IS}(?:{_DATE}|(?:19|20)\d{{2}}\s\d{{1,2}}\s\d{{1,2}}(?!\d)|{_DAY})|(?<!\d)(?:199\d|20[0-2]\d)\s?[.\-/년]\s?\d{{1,2}}\s?[.\-/월]\s?\d{{1,2}}\s?[.일]?\s?(?:에\s?)?(?:출?생(?![가-힣])|태어남|태어났)"),
    "주소": re.compile(rf"(?<![가-힣])(?:(?:(?:집|자택|현|실)\s?)?주소|거주지?|사는\s?곳|자택|집)(?=[\s:|=\-]|[은는이](?![가-힣])|$)\s*(?:[:|은는이\-=]\s*)?{_ADMIN}[가-힣\d]{{1,8}}(?:로|길|동|리)\s?\d+(?!\d|\s?(?:{_COUNT}))"
                     r"|(?<!\d)\d{3,4}동\s?\d{3,4}호|(?:아파트|빌라|맨션|타운|하이츠)\s?(?:\d{1,4}동\s?\d{2,4}호|\d{2,4}-\d{3,4}(?!\d))"),
}
# 학생부 세 스킬에서만: 출석번호("3반 12번", "12번 학생", "출석번호 12")와 이름표 뒤 괄호의 실명("학생A(김민준)") (넷째 검토 M7)
# 문서 스킬의 "12번 학생이 고른 수"는 문제다. 괄호 속 역할("반장", "모둠장", "가명")은 이름이 아니다
_NAME_SURNAME = "김이박최정강조윤장임한오서신권황안송류전홍고문양손배백허유남심노하진구주우나민원천방현함변염여추도소석선설길연위표명왕금옥육맹탁편용봉"          # answer_rules._SURNAME과 같다
# 괄호 속 이름은 흔한 성으로 시작하는 세 글자만 본다. "(영어)", "(반장)", "(모둠장)", "(가명)", "(한국사)"는 이름이 아니다 (2026-12-18 385개 확인)
_NAME_IN_PARENS = rf"(?:남궁|황보|선우|제갈|독고|[{_NAME_SURNAME}])[가-힣]{{2}}(?<![론학사과부반단팀패회극장어법관실술교육업작원들자님])"
SEAT = re.compile(rf"(?<![\d가-힣])\d{{1,2}}\s?반\s?\d{{1,2}}\s?번(?![가-힣])|(?<![\d가-힣])\d{{1,2}}\s?번\s?학생|출석\s?번호{_IS}\d{{1,2}}(?!\d)"
                  rf"|학생\s?[A-Z]+\d*\s?\({_NAME_IN_PARENS}\)")
# 유선 전화는 기관 번호가 많아 학생부 세 스킬에서만 막는다
# 13자리 수는 바코드나 관측값일 수 있다. 문서 스킬에서는 줄표가 있거나 바로 앞에 "주민"이 있을 때만 주민등록번호로 본다
RESIDENT_WORD = re.compile(r"주민[^\d\n]{0,12}$")
# "주소" 바로 앞의 말이 사람의 것일 때만 집 주소로 본다: "집 주소", "학생A 주소", 앞말이 없는 "주소: …". "연구소 주소", "변수의 주소"는 아니다
OWN_ADDRESS = re.compile(r"(?:^|[\n,.;|:：()\[\]-]|(?<![가-힣])(?:집|자택|본인|가정|현|실제|학생|보호자|부모님?|어머니|아버지|연락처와?|학생\s?[A-Z]\d*)(?:의|네)?)\s*$")
PLACE_LINE = re.compile(r"장소|행사|견학|체험|방문|기관|누리집|홈페이지|센터|공원|청(?![가-힣])|대학|연구소|수련원|캠프|(?:과학|박물|도서|미술|기념|체육|문화|전시|천문|수련)관")          # 그 줄이나 앞줄이 장소를 적은 것이면 앞말 없는 "주소:"는 장소의 주소다
HOME_WORD = re.compile(r"(?:집|자택|현|실|거주)\s?(?:주소|지)|사는\s?곳|학생\s?[A-Z]?|보호자|부모|어머니|아버지|가정")
HOME_LABEL = re.compile(r"^(?:거주지?|자택|집|사는\s?곳)\s*[:：]")
OWN_DAY = re.compile(r"(?:^|[\n:：,.;(\[|]|(?<![가-힣])(?:학생\s?[A-Z]\d*|본인|나|내|저|제|자기)(?:의|는|은)?)\s*$")          # 해 없는 생일은 그 사람이 학생일 때만: "세종대왕 생일 5월 15일"은 둔다
LANDLINE = re.compile(r"(?<![\w.])0(?:2|3[1-3]|4[1-4]|5[1-5]|6[1-4]|70)(?:[-. )/]{1,3}\d{3,4}[-. /]{1,3}\d{4}|\d{7,8})(?![\w.])")
# 문서 스킬에서는 실제 사람의 것이 아닌 주소를 둔다: 예시용으로 비워 둔 도메인과, 기관의 공용 주소. 학생부 세 스킬은 모두 막는다
MADE_UP_MAIL = re.compile(r"@(?:[\w-]+\.)*example(?:\.[a-z]+)+$", re.I)
PUBLIC_MAIL = re.compile(r"^(?:help|info|contact|support|webmaster|admin|privacy|office)@", re.I)


def _plain(text: str) -> str:
    """찾기 쉽게 바꾼 글. 길이와 자리는 그대로다."""
    return text.translate(_SAME)


def _is_private(kind: str, value: str, strict: bool, before: str = "", line: str = "") -> bool:
    if kind == "주민등록번호" and not strict:
        return "-" in value or bool(RESIDENT_WORD.search(before))
    if kind == "주소" and re.match(r"(?:집|자택|현|실)\s?주소", value):
        return strict or bool(re.match(r"(?:집|자택|현|실)\s?주소\s*[:：]", value))
    if kind == "주소" and value.startswith("주소"):          # 학교, 체험 장소, 누리집의 주소는 개인의 것이 아니다. 사람의 것이라고 밝힌 주소는 장소 낱말이 있어도 막는다
        own = bool(HOME_WORD.search(before[-8:]))
        return (strict or bool(re.search(r"집\s*$", before))) and bool(OWN_ADDRESS.search(before)) and (own or not PLACE_LINE.search(line))
    if kind == "주소" and not strict:          # 이야기와 문제에는 "철수네 집은 가나로 12번지"나 "101동 1204호"가 나온다
        return bool(HOME_LABEL.search(value))
    if kind == "생년월일" and re.match(r"생일", value) and not re.search(r"(?:19|20)\d\d|\d{6}", value) and not OWN_DAY.search(before):
        return False
    if kind == "생년월일" and not strict:          # 문서에는 역사 속 인물의 생년월일이 나온다
        return not re.search(r"(?<!\d)1[0-8]\d\d|(?<!\d)19[0-8]\d", value) and not re.search(r"(?<!\d)\d{1,2}\s?월\s?\d{1,2}\s?일$", value)          # 이야기 속 "생일은 3월 5일"
    if kind == "전화번호" and set(value) <= {"0", "1"}:         # 2진수 0110101010
        return False
    return strict or kind != "이메일" or not (MADE_UP_MAIL.search(value) or PUBLIC_MAIL.search(value))


def _line_at(text: str, place: int) -> str:
    """그 줄. 앞말 없는 이름표 줄("- 주소: …")이면 앞줄도 함께 본다."""
    start = text.rfind("\n", 0, place) + 1
    line = text[start:].partition("\n")[0]
    if re.match(r"\s*(?:[-*•·]|\d+\.)?\s*주소", line) and start:
        return text[text.rfind("\n", 0, start - 1) + 1:start] + line
    return line


def _spans(text: str, strict: bool) -> list[tuple[str, int, int]]:
    patterns = [*PRIVATE.items(), *([("전화번호", LANDLINE), ("출석번호나 이름", SEAT)] if strict else [])]
    return [(kind, found.start(), found.end()) for kind, pattern in patterns for found in pattern.finditer(_plain(text))
            if _is_private(kind, found.group(), strict, text[max(0, found.start() - 20):found.start()], _line_at(text, found.start()))]


def private_kinds(text: str, strict: bool = True) -> list[str]:
    """글에 든 개인정보의 종류. 값은 돌려주지 않는다. strict가 아니면(문서 스킬) 지어낸 주소, 기관 공용 주소, 유선 전화는 둔다."""
    return list(dict.fromkeys(kind for kind, _, _ in _spans(text, strict)))


def private_lines(text: str, strict: bool = True) -> list[tuple[str, int]]:
    """(개인정보의 종류, 몇째 줄). 값은 돌려주지 않는다."""
    return list(dict.fromkeys((kind, text.count("\n", 0, start) + 1) for kind, start, _ in sorted(_spans(text, strict), key=lambda span: span[1])))


def hide_private(text: str) -> str:
    """화면에 낼 글에서 개인정보를 가린다. 빈칸 없이 이어진 글(파일 이름 속 이름)도 함께 가린다."""
    hidden, last = [], 0
    spans = [span for span in _spans(text, strict=True) if span[0] != "이메일" or _is_private(span[0], _plain(text[span[1]:span[2]]), strict=False)]      # 안내 속 예시 주소는 둔다
    for kind, start, end in sorted(spans, key=lambda span: span[1]):
        while start > last and not text[start - 1].isspace():
            start -= 1
        while end < len(text) and not text[end].isspace():
            end += 1
        if start >= last:
            hidden += [text[last:start], f"({kind} 가림)"]
        last = max(last, end)
    return "".join(hidden) + text[last:]

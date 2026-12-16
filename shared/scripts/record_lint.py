"""학생부 문장 점검기: 기재 금지 소재, 부정 서술, 속마음 맺음, 어색한 말, 형식 문제, 한자·외국 문자를 찾는다.

글을 고치지 않고 문제 목록만 낸다. 찾은 낱말은 '확인할 곳'이다. 내용 단원(예: 물 부족 문제)처럼
문맥상 괜찮은 경우도 걸릴 수 있으므로 마지막 판단은 교사와 `record-common-rules.md`가 한다.
규칙의 근거: `record-common-rules.md` 3장(부정 서술)·7장(문체), `record-guide.md` 1장(기재 금지),
`record-korean-style.md`(어색한 말). 학생 이름은 다루지 않는다(가명 글만 넣는다).

사용법:
    python record_lint.py 기록.txt
    python record_lint.py --split 여러명.txt          # '---' 줄로 학생 구분
    python record_lint.py --json < 기록.txt           # 문제 목록을 JSON으로
종료 코드: 0 문제 없음, 1 문제 있음, 2 읽기 실패·기록 없음.
"""

from __future__ import annotations

import argparse
import bisect
import json
import re
import sys
import unicodedata

from neis_bytes import decode_text, read_text, split_entries

# ── 기재 금지이거나 쓰지 않는 소재 (record-guide.md 1장, record-common-rules.md 2장·5장) ──
# (종류, 정규식). 종류만 알리고 구체 값은 되풀이하지 않는다는 규칙(공통 규칙 4장)에 맞춰 종류 이름을 함께 낸다
PROHIBITED_KINDS = (
    ("대회·수상", r"수상|대회|공모전"),
    ("학교 밖 활동", r"방과후|(?<!대)학원|교외|학교\s*밖|K-?MOOC|KOCW"),
    ("가정·부모", r"가정\s*(?:형편|사정)|가정사|부모|아버지|어머니|가족"),
    # 교과 내용 낱말은 뺀다: 질병과 병원체, 감염성 질병, 질병의 예방, 병원체·병원균
    ("건강·상담(창체 진로 상담은 예외)", r"건강|(?<!감염성 )질병(?!\s*[과와]\s*병원체|의\s*(?:원인|예방|종류|전파|감염)|\s*예방)|"
                                       r"진단|장애(?!물)|병원(?![체균])|상담|면담"),
    # 별의 겉보기 등급·절대 등급은 지구과학 내용이다
    ("성적·등급", r"(?<!정)성적|(?<!겉보기 )(?<!겉보기)(?<!절대 )(?<!절대)등급|석차|모의고사|전국연합"),
    ("봉사활동", r"봉사활동"),
    ("영재교육 기관", r"영재교육"),
    ("학교폭력", r"학교폭력|학폭"),
    ("장학금", r"장학금|장학생"),
    ("어학·인증시험·자격증", r"공인어학|(?i:TOEIC|TOEFL|TEPS|HSK|JLPT|DELF|DALF|DELE)|한자능력|인증시험|자격증"),
    ("논문·출판·특허", r"논문|학회|출간|특허|실용신안"),
    ("해외 활동", r"어학연수|해외\s*(?:봉사|연수|활동)"),
)

# ── 부정 서술: 이전의 부족, 실패, 사건, 다른 학생의 부족을 짐작하게 하는 말 (공통 규칙 3장) ──
# 성격 단정, 부족한 모습. '혼자서 실험을 설계함'처럼 혼자 해낸 활동은 뺀다
SOLO_WORK = r"(?:실험|탐구|조사|설계|해결|분석|제작|정리|완성|작성|연구|풀|만들|읽|공부)"
CHARACTER_WORDS = (r"산만|이기적|부족(?:함|했|하여|해서|한\s*(?:모습|점|부분|편))|말수가\s*적|"
                   r"혼자(?!서\s+(?:[가-힣]+[을를]\s+)?" + SOLO_WORK + ")")
# 앞의 사건을 떠올리게 하는 말. 지구과학의 지각(변동·구조 등)은 뺀다
INCIDENT_WORDS = (r"지각(?!\s*(?:변동|운동|판|구조|평형|열류|과\s*맨틀|의\s*(?:구성|변동|구조|운동|두께|성분)|을\s*이루))|"
                  r"지적받|사과하|사과함|사과를\s*(?:받|전)")
REVERSAL_WORDS = (r"늘어남|늘어난|늘자|줄었|줄어듦|다툼|다투|바로잡|했으나|했지만|지키지 않|지키지 못|어색해하|"
                  r"어려워하|헷갈려|저조|아쉬운|활동임\.|대부분의 과제|썼음|아직 말이|실수 후")
CHANGE_WORDS = r"좋아짐|좋아졌|정확해짐|정확해졌|향상됨|향상되었|향상시|신장됨|늘어 ?감|늘려 감|줄어들었|줄어 ?감"
FAILURE_WORDS = (r"처음에는|처음엔|처음 설계한|첫 실험에서|예상과 달|(?<!시장 )(?<!시장)(?<!정부 )(?<!정부)실패|서툴|서툰|치우친 것을 발견|"
                 r"달라지는 점을 발견|지 않자|두 번 다시|도움을 받|질문을 받은 뒤|하게 됨|게 되었")
NEGATIVE_FORM = r"빠뜨리지 않|한 번도|미루지 않|넘기지 않|늦지 않|거르지 않|어기지 않"   # 부정문으로 쓴 성실함
EVENT_WORDS = r"갈등(?!\s*(?:구조|양상|관계))|전학 온|화해|막힌 친구|소외된|이 낮은 (?:팀원|친구|모둠원)"          # 사건, 다른 학생의 단서
NEGATIVE = "|".join((CHARACTER_WORDS, INCIDENT_WORDS, REVERSAL_WORDS, CHANGE_WORDS, FAILURE_WORDS,
                     NEGATIVE_FORM, EVENT_WORDS))

# ── 어색한 말 (공통 규칙 7장, record-korean-style.md): 교사 기록 928문장에 드문 말, 의도로 맺는 말 ──
AWKWARD_WORDS = r"까닭|짚|이어 감|이어 가며|넓혀|나누어 맡|고쳐|고침|고친|찾아 읽|따져|되짚"
INTENT_WORDS = (r"해냄|해내[는고며면]|해 냄|따짐|[가-힣] 감[.,]|[가-힣] 가는 학생|씀[.,]|씀$|"
                r"하려 함|하려고 함|려고 함\.|려 함\.")
UNSUPPORTED_WORDS = (r"신뢰를 얻|읽어 ?내|풀어 ?내|다듬|해 나가|해 가며|나가며|늘림|높임|떠받치|완성도를 높|"
                     r"보완해|빠진 핵심|·")                                    # 가운뎃점은 바이트 확인이 안 된다
STYLE = "|".join((AWKWARD_WORDS, INTENT_WORDS, UNSUPPORTED_WORDS))

# ── 속마음으로 맺는 문장 (2026-12-09 사용자 지시, 세 학생부 항목 모두) ──
INNER = re.compile(r"(?:느낌|생각함|생각해\s*봄|다짐함|배움|알게\s*됨|이해함)(?=\s*(?:[.!?]|$))")
# ── 끝 문장의 덕담, 근거 없는 평가어, 최상급, 성격으로 여는 문장 ──
WISH = re.compile(r"기대됨|발전이\s*기대|기대되는|앞으로가\s*기대|바람직한\s*성장이")
EVALUATION = re.compile(r"성실|착함|친절|배려심|책임감|모범|원만|우수|협동심|적극적")
ACTION = re.compile(r"정리|설명|제안|발표|만들|나누|점검|맡아|맡음|수행|안내|기록|배정|실천|질문|연습|경청")
MAX_BARE_EVALUATIONS = 2   # 행동 없이 평가어가 이보다 많으면 알린다
TRAIT_START = re.compile(r"^(?:매우\s*|항상\s*)?(?:성실|착한|친절|책임감|모범적|원만|적극적|배려심|밝고|차분한|"
                         r"성격이|품성이|인성이|모든\s*면에서)")
SUPERLATIVE = re.compile(r"탁월|독보적|최고|최상|누구보다|신망이\s*두터")
# ── 시점 표현: 새로 맡은 역할이나 넓힌 활동에만 쓴다 (공통 규칙 3장) ──
TIME_WORD = re.compile(r"(?:[12]학기|학기 (?:말|후반)|활동 후반|\d+월)(?:에는|부터)")
NEW_ROLE = re.compile(r"맡|까지 확장|범위를 확대|새로")
# ── 형식: 줄바꿈, 특수문자, 번호 매기기 (공통 규칙 7장·8장) ──
ALLOWED_MARKS = set(" .,()-·")   # 가운뎃점은 STYLE이 따로 알린다
NUMBERING = re.compile(r"(?:^|\s)\d+[.)]\s")
# ── 한자·외국 문자 (2026-12-11 Codex 시험: 행특에 중국어 간체 "积极"이 섞임) ──
# 학생부 문장은 한글로 쓴다. 한국 한자(KS X 1001, CP949에 있음)와 그 밖의 한자(중국어 간체 등)를 나누어 알린다
HAN_RANGES = ((0x2E80, 0x2FDF), (0x3400, 0x4DBF), (0x4E00, 0x9FFF), (0xF900, 0xFAFF), (0x20000, 0x3134F))
HANGUL_LETTER_RANGES = ((0x1100, 0x11FF), (0x3130, 0x318F), (0xA960, 0xA97F), (0xAC00, 0xD7A3), (0xD7B0, 0xD7FF))
KANA_RANGES = ((0x3040, 0x30FF), (0x31F0, 0x31FF), (0xFF66, 0xFF9F))
NON_KOREAN_HAN = "중국어 간체 등 한국 한자가 아닌 글자"
SENTENCE_BREAK = re.compile(r"(?<=[.!?])\s+")

MESSAGES = {
    "prohibited": "기재 금지이거나 쓰지 않는 소재일 수 있습니다. 종류를 확인하고 빼 주세요.",
    "negative": "부정적 서술이나 이전의 부족, 사건을 짐작하게 하는 말입니다. 학생이 한 일과 지금의 모습으로 써 주세요.",
    "style": "학생부에서 어색한 말이나 의도로 맺는 말입니다. 한자어 동사 + '함'으로 바꿔 주세요.",
    "inner": "'느낌, 생각함, 다짐함, 배움, 알게 됨, 이해함' 같은 속마음 끝맺음 대신 학생이 한 행동으로 맺어 주세요.",
    "wish": "끝 문장의 덕담을 장면에서 드러난 특성으로 바꿔 주세요.",
    "evaluations": "평가어 나열 대신 관찰한 구체 장면을 써 주세요.",
    "trait_start": "성격 단정으로 시작합니다. 관찰 근거로 여는지 확인해 주세요.",
    "superlative": "최상급 표현을 관찰한 행동과 기간으로 바꿔 주세요.",
    "time": "시점 표현이 그 전의 부족을 짐작하게 합니다. 새로 맡은 역할이나 넓힌 활동일 때만 써 주세요.",
    "format": "줄바꿈, 특수문자, 번호 매기기를 빼고 한 문단으로 써 주세요.",
    "foreign": "한자나 외국 글자가 섞였습니다. 학생부 문장은 한글로 써 주세요(이름·용어도 한글로).",
}
LABELS = {"prohibited": "기재 금지 소재", "negative": "부정 서술", "style": "어색한 말", "inner": "속마음 맺음",
          "wish": "덕담 맺음", "evaluations": "평가어 나열", "trait_start": "성격으로 시작", "superlative": "최상급",
          "time": "시점 표현", "format": "형식", "foreign": "한자·외국 문자"}

_PROHIBITED = tuple((kind, re.compile(pattern)) for kind, pattern in PROHIBITED_KINDS)
_NEGATIVE = re.compile(NEGATIVE)
_STYLE = re.compile(STYLE)


class Spans(list):
    """문장 자리 목록과, 문장 번호를 이분 탐색으로 찾기 위한 시작 자리 목록."""

    def __init__(self, spans: list[tuple[int, int]]) -> None:
        super().__init__(spans)
        self.starts = [a for a, _ in spans]


def sentence_spans(text: str) -> Spans:
    """문장마다 (시작, 끝) 자리. 마침표 뒤에 띄어쓰기가 있어야 나누므로 날짜 (2026.03.01.)는 나뉘지 않는다."""
    spans, start = [], 0
    for match in SENTENCE_BREAK.finditer(text):
        spans.append((start, match.start()))
        start = match.end()
    if start < len(text):
        spans.append((start, len(text)))
    return Spans(spans)


def _sentence_number(start: int, spans: list[tuple[int, int]]) -> int:
    """start 가 든 문장의 번호 (1부터). 문장 사이 빈칸이면 마지막 문장 번호. 문장마다 훑지 않고 이분 탐색한다."""
    starts = spans.starts if isinstance(spans, Spans) else [a for a, _ in spans]
    index = bisect.bisect_right(starts, start) - 1
    if index >= 0:
        a, b = spans[index]
        if start < max(b, a + 1):
            return index + 1
    return len(spans)


def _issue(code: str, text: str, start: int, end: int, spans: list[tuple[int, int]], kind: str = "") -> dict:
    sentence = _sentence_number(start, spans)
    issue = {"code": code, "label": LABELS[code], "word": text[start:end], "sentence": sentence,
             "start": start, "end": end, "message": MESSAGES[code]}
    if kind:
        issue["kind"] = kind
    return issue


def _word_issues(text: str, spans: list[tuple[int, int]]) -> list[dict]:
    issues = []
    for kind, pattern in _PROHIBITED:
        issues += [_issue("prohibited", text, m.start(), m.end(), spans, kind) for m in pattern.finditer(text)]
    for code, pattern in (("negative", _NEGATIVE), ("style", _STYLE), ("inner", INNER), ("superlative", SUPERLATIVE)):
        issues += [_issue(code, text, m.start(), m.end(), spans) for m in pattern.finditer(text)]
    return issues


def _sentence_issues(text: str, spans: list[tuple[int, int]]) -> list[dict]:
    issues = []
    for start, end in spans:
        part = text[start:end]
        time = TIME_WORD.search(part)
        if time and not NEW_ROLE.search(part[time.end():]) and "1학기에" not in part:
            issues.append(_issue("time", text, start + time.start(), start + time.end(), spans))
    if spans:
        start, end = spans[-1]
        wish = WISH.search(text, start, end)
        if wish:
            issues.append(_issue("wish", text, wish.start(), wish.end(), spans))
    return issues


def _in(code: int, ranges: tuple[tuple[int, int], ...]) -> bool:
    return any(low <= code <= high for low, high in ranges)


def foreign_kind(ch: str) -> str | None:
    """한글·영문 밖의 글자 종류. 한글, 영문(ASCII), 숫자, 기호면 None."""
    code = ord(ch)
    if code < 0x80 or _in(code, HANGUL_LETTER_RANGES):
        return None
    if _in(code, HAN_RANGES):
        try:
            ch.encode("cp949")      # 한국 한자(KS X 1001)는 CP949에 있고, 중국어 간체·일본 신자체는 대개 없다
        except UnicodeEncodeError:
            return NON_KOREAN_HAN
        return "한자"
    if _in(code, KANA_RANGES):
        return "일본 문자"
    if unicodedata.category(ch)[0] == "L":
        return "외국 문자"
    return None


def _foreign_issues(text: str, spans: list[tuple[int, int]]) -> list[dict]:
    """이어진 한자·외국 글자를 한 덩어리로 알린다 (예: '积极' 한 건)."""
    kinds = [foreign_kind(ch) for ch in text]
    issues, index = [], 0
    while index < len(text):
        if kinds[index] is None:
            index += 1
            continue
        end = index
        while end < len(text) and kinds[end] is not None:
            end += 1
        run = kinds[index:end]
        kind = NON_KOREAN_HAN if NON_KOREAN_HAN in run else run[0]   # 간체가 하나라도 있으면 간체로 알린다
        issues.append(_issue("foreign", text, index, end, spans, kind))
        index = end
    return issues


def _whole_issues(text: str, spans: list[tuple[int, int]]) -> list[dict]:
    issues = []
    evaluations = list(EVALUATION.finditer(text))
    if len(evaluations) > MAX_BARE_EVALUATIONS and not ACTION.search(text):
        issues.append(_issue("evaluations", text, evaluations[0].start(), evaluations[-1].end(), spans))
    trait = TRAIT_START.search(text)
    if trait:
        issues.append(_issue("trait_start", text, trait.start(), trait.end(), spans))
    for index, ch in enumerate(text):
        if ch in ALLOWED_MARKS or unicodedata.category(ch)[0] in "LM" or unicodedata.category(ch) == "Nd":
            continue
        issues.append(_issue("format", text, index, index + 1, spans))
    issues += [_issue("format", text, m.start(), m.end(), spans) for m in NUMBERING.finditer(text)]
    return issues


def lint(text: str) -> list[dict]:
    """학생 한 명의 글에서 찾은 문제 목록 (자리 순). 글은 앞뒤 공백을 지우고 완성형으로 맞춘 뒤 본다."""
    text = unicodedata.normalize("NFC", text.replace("\r\n", "\n")).strip()
    spans = sentence_spans(text)
    issues = (_word_issues(text, spans) + _sentence_issues(text, spans) + _whole_issues(text, spans)
              + _foreign_issues(text, spans))
    return sorted(issues, key=lambda issue: (issue["start"], issue["code"]))


def _shown(word: str) -> str:
    return "".join(ch if ch.isprintable() and not ch.isspace() or ch == " " else f"U+{ord(ch):04X}" for ch in word)


def format_report(results: list[list[dict]]) -> str:
    lines = []
    for number, issues in enumerate(results, 1):
        if not issues:
            lines.append(f"[{number}] 문제 없음")
            continue
        lines.append(f"[{number}] 확인할 곳 {len(issues)}개")
        for issue in issues:
            kind = f"({issue['kind']}) " if "kind" in issue else ""
            lines.append(f"  - {issue['sentence']}번째 문장 '{_shown(issue['word'])}' {issue['label']}: "
                         f"{kind}{issue['message']}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="학생부 문장 점검 (금지 소재, 부정 서술, 속마음 맺음, 형식)")
    parser.add_argument("file", nargs="?", help="텍스트 파일 (없으면 표준입력)")
    parser.add_argument("--split", action="store_true", help="'---' 줄로 여러 학생의 글 구분")
    parser.add_argument("--json", action="store_true", help="문제 목록을 JSON으로 출력")
    args = parser.parse_args(argv)

    for stream in (sys.stdout, sys.stderr):      # 윈도 기본 출력(cp949)이면 도구가 한글 알림을 읽지 못한다
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    try:
        text = read_text(args.file) if args.file else decode_text(sys.stdin.buffer.read())
    except (OSError, UnicodeDecodeError) as error:
        sys.stdout.write(f"파일을 읽을 수 없음: {error}\n")
        return 2
    entries = split_entries(text) if args.split else ([text] if text.strip() else [])
    if not entries:
        sys.stdout.write("확인할 기록이 없음\n")
        return 2
    results = [lint(entry) for entry in entries]
    if args.json:
        payload = [{"entry": number, "issues": issues} for number, issues in enumerate(results, 1)]
        sys.stdout.write(json.dumps(payload, ensure_ascii=False, indent=1) + "\n")
    else:
        sys.stdout.write(format_report(results) + "\n")
    return 1 if any(results) else 0


if __name__ == "__main__":
    sys.exit(main())

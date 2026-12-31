"""막지 않는 알림: 읽기 어려운 문장과 되풀이된 말, 빠진 칭찬, 많이 짧아진 글 (answer_record_build.py가 부름). 표준 라이브러리만 쓴다.

글자로는 후보만 찾는다. 고칠지는 글을 쓴 쪽이 다시 읽고 정하므로 완성본을 막지 않는다 (2026-12-31, Codex와 함께 정한 기준).
초안을 고칠 때는 초안에 그대로 있던 문장은 보지 않고 새로 생긴 것만 센다. 공동교육과정과 학교 밖 교육 내용은 보지 않는다.
"""

from __future__ import annotations

import re
from collections import defaultdict

from answer_evidence import Entry
from answer_memo_lines import WORD, _stems
from answer_notes import say
from neis_bytes import check
from record_closing import has_conclusion, is_behavior, last_sentence, restated
from record_joint import joint_numbers
from record_lint import sentence_spans

QUOTED = re.compile(r"'[^']*'|\"[^\"]*\"|‘[^’]*’|“[^”]*”|\([^)]*\)")
# 서술어를 잇는 말. "학생하고", "~라고 말함", "~고 있는", "~하고자"는 아니다
JOINT_END = re.compile(r"[가-힣]+(?:(?<![라다자냐])고|며)(?=,?\s(?!있|싶|나서|난\s))")
NOT_JOINED = re.compile(r"(?:그리고|최고|사고|광고|보고|신고|창고|참고|재고|권고|충고)$")
PLACE = re.compile(r"(?:학기|\d월|캠프|행사|활동|수업|시간|회의|자치|프로젝트|박람회|축제|부스|토의|토론|특강|설명회)(?:에서는|에서|에는|에)(?=\s)")
MANY_JOINED, JOINED_LONG, TWO_PLACES_LONG = 2, 35, 60
SHORT, SHORT_RUN = 22, 3
# 말을 토막 낸 쉼표. 이름을 늘어놓는 쉼표는 이름씨 뒤에 온다
CUT = re.compile(r"[가-힣]+(?:을|를|은|는|에서|에게|으로),\s")
PAUSE = re.compile(r"[가-힣]+(?:하고|하며|하여|[가-힣]고|[가-힣]며|뒤|후),\s")
LISTED = re.compile(r"[가-힣]+(?:\s[가-힣]+)?(?<![에서게로은는]),")          # 바로 뒤에도 쉼표가 있으면 "노을, 안개, 이슬"처럼 늘어놓은 이름이다
MANY_PAUSES = 2
# 되풀이되면 읽기 어려운 말: (알릴 이름, 꼴, 한 학생에게서 알릴 횟수)
STOCK = (("~하는 모습을 보임", re.compile(r"는\s모습[을이]\s(?:보임|보여\s?줌)(?!으로)"), 2),
         ("모습을 보여 주는 모습을 보임", re.compile(r"모습을\s보여\s?주는\s모습"), 1),
         ("~에 대한 ~을 진행함", re.compile(r"에\s대한\s[가-힣]+[을를]\s(?:진행|수행|실시)(?:함|하)"), 2),
         ("역량을 발휘함, 능력을 보여 줌", re.compile(r"(?:역량|능력)[을를]\s(?:발휘|보여\s?[주줌]|보임)"), 2),
         ("이를 통해", re.compile(r"(?:이를|이러한\s[가-힣]+[을를])\s(?:통해|바탕으로)"), 2),
         ("~을 통해, ~을 바탕으로", re.compile(r"[을를]\s(?:통해(?!\s(?:들어|나온|나오|모인|지나|흐르))|통하여|바탕으로|토대로)"), 3),
         ("매우 대단히", re.compile(r"(?:매우|정말|아주|대단히|굉장히)\s(?:매우|정말|아주|대단히|굉장히)"), 1))
VIEW_WORDS = re.compile(r"(?:돋보임|인상적임|장점임|기대됨|훌륭함|뛰어남|우수함|탁월함)$")
SAME_PEOPLE = 4
# 교사가 준 칭찬. 정도를 낮춘 말로 바꾸면 남은 것으로 본다
PRAISE = re.compile(r"(?:[가-힣]{2,}(?:함|심|성|력|감)|[가-힣]+\s마음|태도|자세|면모|끈기|열정|열의|안목|통찰력|배려|정성|용기|솔선|리더십|경청)(?=[이가을를도은는과와의]?\s)")
PRAISED = re.compile(r"돋보|인상적|훌륭|뛰어나|뛰어남|우수|탁월|장점|드러|엿보|남다|대단|깊음|[을를이가도]\s(?:보임|보여\s?줌|지님|갖춤|있음|큼|발휘함)|학생임")
MILD, STRONG = re.compile(r"돋보|인상적"), re.compile(r"훌륭|뛰어|우수|탁월|최고|매우|가장|대단|완벽|남다|두드러")
NOT_PRAISE = re.compile(r"(?:필요|중요|가능|다양|유용|위험|관련|상관|특|안전|습|연관|타당)성|[가-힣]*(?:압력|전력|중력|동력|출력|노력|질감|독감)")
PLAIN = re.compile(r"(?:자세|태도|모습|면모|점|매우|특히|더욱)(?:이|가|도|은|는|를|을)?")          # 이것만으로는 무엇을 칭찬했는지 알 수 없는 말
AS_MUCH = re.compile(r"만큼\s[가-힣]+(?:함|음|큼|깊음)\.?$")
DEED_WORDS = 3          # 칭찬 말고 이만큼은 있어야 행동을 적은 문장이다
SHRUNK, SHRUNK_BYTES = 0.25, 90
NARROW = re.compile(r"만\s?(?:(?:좀|다시|한\s?번)\s?)*(?:고쳐|고치|다듬|바꿔|바꾸|손봐|남겨|빼|봐|확인|점검)|(?:문장|맺음|마무리|내용|말)[^.\n]{0,12}(?:넣|추가하|더하|붙이|쓰)지\s?(?:는\s?)?(?:말|마)")          # 부탁한 것만 한다
SHORTER = re.compile(r"줄여|줄이|짧게|넘(?:어|쳐|침)")


def _sentences(text: str) -> list[str]:
    return [text[start:end].strip() for start, end in sentence_spans(text) if text[start:end].strip()]


def _own(text: str) -> list[tuple[int, str]]:
    """(번호, 문장). 그대로 두어야 하는 덩어리는 뺀다."""
    kept = {number for block in joint_numbers(text) for number in block}
    return [(number, sentence) for number, sentence in enumerate(_sentences(text), 1) if number not in kept]


def _bare(sentence: str) -> str:
    """따옴표와 괄호 안을 가린 문장."""
    return QUOTED.sub("이름", sentence)


def is_joined(sentence: str) -> bool:
    """서로 다른 일을 이어 붙였을 수 있는 문장인가."""
    bare = _bare(sentence)
    joints = [match for match in JOINT_END.finditer(bare) if not NOT_JOINED.search(match[0])]
    return len(joints) >= MANY_JOINED and len(bare) >= JOINED_LONG or bool(joints) and len(sentence) >= TWO_PLACES_LONG and len(PLACE.findall(bare)) >= 2


def choppy_runs(sentences: list[tuple[int, str]]) -> list[int]:
    """짧은 문장이 셋 넘게 이어지는 첫 자리."""
    found, run = [], []
    for number, sentence in sentences:
        run = [*run, number] if len(sentence) <= SHORT and (not run or run[-1] == number - 1) else [number] if len(sentence) <= SHORT else []
        found += [run[0]] if len(run) == SHORT_RUN else []
    return found


def _cut_commas(sentences: list[str]) -> list[str]:
    found = [match[0].strip() for sentence in sentences for match in CUT.finditer(_bare(sentence)) if not LISTED.match(_bare(sentence), match.end())]
    pauses = [match[0].strip() for sentence in sentences for match in PAUSE.finditer(_bare(sentence))]
    return found + (pauses if len(pauses) >= MANY_PAUSES else [])


def _reading_notes(entry: Entry, before: str) -> list[str]:
    """문장 하나하나를 읽을 때 걸리는 곳."""
    known = set(_sentences(before))
    own = _own(entry.text)
    fresh = [(number, sentence) for number, sentence in own if sentence not in known]
    joined = [str(number) for number, sentence in fresh if is_joined(sentence)]
    notes = [say("flow_joined", label=entry.label, sentences=", ".join(joined))] if joined else []
    runs = [str(number) for number in choppy_runs(own) if any(number <= new < number + SHORT_RUN for new, _ in fresh)]
    notes += [say("flow_choppy", label=entry.label, sentences=", ".join(runs))] if runs else []
    old = _cut_commas(list(known))
    commas = [word for word in _cut_commas([sentence for _, sentence in fresh]) if word not in old]
    notes += [say("flow_comma", label=entry.label, words=", ".join(f'"{word}"' for word in commas))] if commas else []
    new, was = " ".join(_bare(sentence) for _, sentence in own), _bare(before)
    stock = [name for name, shape, least in STOCK if len(shape.findall(new)) >= least and len(shape.findall(new)) > len(shape.findall(was))]
    return notes + ([say("flow_stock", label=entry.label, words=", ".join(stock))] if stock else [])


def _ending_notes(entries: list[Entry], before: dict[str, str]) -> list[str]:
    """여러 학생의 글이 같은 말로 끝나는가. 사람 수를 세어 알린다."""
    tails, wholes, views = defaultdict(list), defaultdict(list), defaultdict(list)
    for entry in entries:
        own = _own(entry.text)
        if not own:
            continue
        last = own[-1][1].rstrip(". ")
        if own[-1][0] == last_sentence(entry.text)[0]:
            wholes[last].append(entry.label)
            tails[" ".join(last.split()[-2:])].append(entry.label)
        for view in {match[0] for _, sentence in own for match in [VIEW_WORDS.search(sentence.rstrip(". "))] if match}:
            views[view].append(entry.label)
    same = {f"{last[:40]}": names for last, names in wholes.items() if len(names) > 1}
    same |= {tail: names for tail, names in tails.items() if len(names) >= SAME_PEOPLE and (VIEW_WORDS.search(tail) or PRAISED.search(tail))}
    same |= {view: names for view, names in views.items() if len(names) >= SAME_PEOPLE and len(names) * 2 > len(entries) and not any(tail.endswith(view) for tail in same)}
    return [say("flow_endings", found=", ".join(f'"{words}" {len(names)}명' for words, names in same.items()), total=len(entries))] if same else []


def lost_praise(before: str, after: str) -> list[str]:
    """초안에서 행동과 함께 적힌 칭찬 가운데 고친 글에 남지 않은 것."""
    now, lost = _sentences(after), []
    for _, sentence in _own(before):
        if sentence in now or not PRAISED.search(sentence):
            continue
        deed = _stems(PRAISED.sub(" ", PRAISE.sub(" ", sentence)))
        close = [new for new in now if len(deed & _stems(new)) >= 2]
        words = [match[0] for match in PRAISE.finditer(f"{sentence} ") if not NOT_PRAISE.fullmatch(match[0])]
        gone = [word for word in dict.fromkeys(words) if (word.split()[-1] if word.endswith("력") else word.split()[-1][:2]) not in after]          # "탐구 발표"는 "탐구력"을 살린 말이 아니다
        gone = [word for word in gone if not (close and PLAIN.fullmatch(word))]
        if gone and len(deed) >= 2 and not any(AS_MUCH.search(new) or PRAISED.search(new) and PRAISE.search(f"{new} ") for new in close):
            lost += gone
    return list(dict.fromkeys(lost))


def _same_trait(sentence: str, known: str) -> bool:
    """"돋보임" 바로 앞에서 칭찬한 것이 초안의 그 문장에도 있던 말인가."""
    praised = sentence[:MILD.search(sentence).start()].split()[-2:]
    return all(word[:2] in known or PLAIN.match(word) for word in praised)


def lowered_sentences(before: str, after: str) -> list[str]:
    """초안의 칭찬을 같은 정도나 더 낮은 말로 옮긴 문장. 다른 행동에 붙이거나 새 장점을 더한 문장은 아니다."""
    old, found = [sentence for sentence in _sentences(before) if PRAISED.search(sentence)], []
    for sentence in _sentences(after):
        deed, traits = _stems(PRAISED.sub(" ", sentence)), [match[0] for match in PRAISE.finditer(f"{sentence} ")]
        close = [one for one in old if len(deed & _stems(one)) >= 2 and all(trait.split()[-1][:2] in one for trait in traits)]
        if MILD.search(sentence) and any(_same_trait(sentence, one) and set(STRONG.findall(sentence)) <= set(STRONG.findall(one)) for one in close):
            found.append(sentence)
    return found


def backed_praise(before: str, after: str) -> list[str]:
    """초안에서 글자 그대로 둔 문장 가운데 행동을 두고 칭찬한 것. "매우 훌륭한 학생임"처럼 행동이 없는 말은 아니다."""
    known = _sentences(before)
    return [sentence for sentence in _sentences(after)
            if sentence in known and PRAISE.search(f"{sentence} ") and len(_stems(PRAISED.sub(" ", PRAISE.sub(" ", sentence)))) >= DEED_WORDS]


def _revised_notes(entry: Entry, before: str, request: str) -> list[str]:
    lost = lost_praise(before, entry.text)
    notes = [say("flow_praise", label=entry.label, words=", ".join(lost))] if lost else []
    old, new = (check(" ".join(sentence for _, sentence in _own(text)), None)["bytes"] for text in (before, entry.text))
    if old - new >= SHRUNK_BYTES and old - new >= old * SHRUNK and not SHORTER.search(request):
        notes.append(say("flow_short", label=entry.label, before=old, after=new, percent=round((old - new) * 100 / old)))
    return notes


def flow_notes(entries: list[Entry], skill: str, old: list[Entry] | None = None, request: str = "") -> list[str]:
    """완성본 밖에 보일 알림. old는 고치기 전 초안이다."""
    before = {entry.label: entry.text for entry in old or []}
    notes = []
    for entry in entries:
        notes += _reading_notes(entry, before.get(entry.label, ""))
        if is_behavior(entry.label, skill) and WORD.search(entry.text) and not has_conclusion(entry.text):
            notes.append(say("flow_closing", label=entry.label))
        elif is_behavior(entry.label, skill) and entry.label not in before and (again := restated(entry.text)):
            notes.append(say("flow_repeat", label=entry.label, words=", ".join(again)))
        notes += _revised_notes(entry, before[entry.label], request) if entry.label in before else []
    return notes + (_ending_notes(entries, before) if len(entries) > 1 else [])

"""교사가 이미 쓴 학생부 초안을 고친 답변("고침")을 짠다 (answer_record_build.py가 부름). 표준 라이브러리만 쓴다.

근거는 초안과 메모뿐이다. 초안에 없던 사실이 들어가면 막고, 초안의 사실이 말없이 사라지거나 문장이 말없이 바뀌면 알린다.
잘 쓴 문장은 그대로 두는 것이 옳으므로, 그대로 둔 문장의 말투는 막지 않는다 (2026-12-30, 초안 8편을 새로 쓰기로 고친 결과).
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, replace

from answer_draft import Draft
from answer_evidence import Entry, table_rows
from answer_flow import NARROW, SHORTER, backed_praise, lost_praise, lowered_sentences
from answer_left_out import _kinds
from answer_memo_lines import COMMON, TAIL, WORD, _is_banned, _own_memo, _stem, _stems, missed
from answer_new_words import NUMBER, TEACHER_SELF, changed_counts, new_words
from answer_notes import say
from answer_askback import ANSWERS, Question, ask_problems, sentence_questions
from answer_reading_word import ALLOWED_IN_WORD, REPEATED, REWORDED, SECTION as WORDS, Readings, allowed, closing_doubts, closing_problems, doubt_notes, link_questions, read_words, reworded_problems, untold_problems, without, whole_closing, without_closing, word_notes, word_problems
from answer_record import entry_text, parse_entries, sentence_problems
from answer_revise_diff import Row, in_group_scene, lost_causes, untold_edits
from answer_revise_facts import count_owners, counts, lost_key_words, needless_asks, sound, stiff_words, teacher_deeds
from answer_scene import TOLD_TEACHER, _meaning, _teacher_problems
from neis_bytes import check
from record_check import _JUDGEMENT, _was_done, check_entry
from record_closing import allow_outlook, closing_sentence, has_conclusion, is_behavior, is_settled, made_up_future, restated, without_outlook
from record_context import peer_hidden, peer_spots, without_changes
from record_joint import joint_blocks, joint_title, kept_numbers, unsure_numbers, without_joint
from record_lint import AWKWARD_WORDS, PRIOR_KIND, lint, sentence_spans

SURE = ("prohibited", "negative", "inner", "wish", "gloss", "superlative", "foreign")          # 그대로 둔 문장에서도 고쳐야 하는 것
JOINT_TITLE = "**{name}**"
JOINT_TOLD = "{name} 내용은 초안 그대로 두었습니다."
JOINT_LOOK = "아래 곳은 고치지 않고 알려만 드립니다. 어떻게 할지 선생님이 정해 주세요."
JOINT_SAYS = {"prohibited": "기재할 수 없는 내용일 수 있습니다", "negative": "이전의 부족이나 잘못을 떠올리게 할 수 있습니다", "inner": "속마음을 짐작한 말로 보입니다", "wish": "앞날을 짐작한 말로 보입니다",
              "gloss": "활동의 뜻을 풀이한 말로 보입니다", "superlative": "등급을 매긴 말로 보입니다", "foreign": "외국어 표기를 확인해 주세요"}
REMOVED = re.compile(r"^뺌\.?$")
REASON_LEAST = 4
ONLY_WORDS = "말만"
FOUND_WHY = "말만 다듬음"          # 도구가 찾아 더한 줄의 까닭. 낱말이 달라진 줄은 아래 말로 적는다
WHY_HIDDEN = "기재할 수 없는 내용을 뺌"
MOVED, GONE = "(다른 자리로 옮김)", "(빠짐)"
FOUND_ADDED = "도구가 찾은 곳임. 더한 글이 맞는지 보아 주세요"
FOUND_GONE = "도구가 찾은 곳임. 빼도 되는지 보아 주세요"
FOUND_CHECK = "도구가 찾은 곳임. 뜻이 같은지 보아 주세요"
MAX_NEW = 3                    # 한 문장에 초안에 없던 낱말이 이보다 많으면 다듬은 것이 아니라 새로 쓴 것이다
LOST_WORDS = 2
ADDED_WORDS = 2                # 메모에서 가져온 문장이라도 새 낱말이 이만큼이면 표에 보인다
# 정도와 횟수, 스스로 했는지를 바꾸는 말. 초안이나 메모에 없으면 바꾼 곳에 적어도 쓰지 않는다
STRONGER = re.compile(r"(?<![가-힣])(?:스스로|자발적|자진|주도적|적극적|항상|언제나|늘(?=\s)|매일|매번|매주|모두|모든|누구나|전체|완벽|완전히|크게|매우|깊이|깊은|끝까지|꾸준|끊임없|반복(?=하|해|적)|수차례|여러\s?(?:번|차례)|가장|탁월|능숙|유창)")
# 초안에 없던 결과, 마음, 까닭과 이음을 만드는 말. 뜻이 같은 말로 바꾼 것일 수 없다
MADE_UP = re.compile(r"(?<![가-힣])(?:높아[졌지짐]|늘어[났나남]|줄어[들듦]|향상|개선|증가|감소|성공|해결|호응|채택|이끌|기여|깨달|깨닫|느끼|느낌|관심|흥미|자신감|보람|찬성|반대|계기로|토대로|바탕으로|덕분|영향)")
WANTED = re.compile(r"희망|진학|꿈")          # 어느 학과에 가고 싶다는 말은 쓸 수 없어 분야에 대한 관심으로 바꾼다
# 앞일 때문에 뒷일이 생겼다는 말. "모아서 정리함"처럼 차례만 잇는 말은 뺀다
CAUSE = re.compile(r"므로|때문|탓에|니까|[가-힣](?:아|어|여|해|워|와|려|져|켜|라)서\s[^.]*(?:짐|졌음|됨|되었음|생김|나타남)(?=[.\s]|$)")
REASON_GIVEN = re.compile(r"므로|때문|탓|니까|까닭|이유|덕분|(?:아|어|여|해|워|와|려|져|켜|라)서(?![가-힣])|다며|라며|다고|라고")
NEGATED = re.compile(r"([가-힣]+)지(?:는|도|를)?\s?(?:않|못)|(?<![가-힣])(?:안|못)\s([가-힣]{2,})")
NO_NEED = re.compile(r"([가-힣]{2,})\s필요(?:가|는|도)?\s?없")
NOT_DONE_AFTER = re.compile(r"^(?:지|기\s?(?:어려|힘들))")
FILLER = re.compile(r"(?:활동|모습|과정|학생|참여|보임|보여|가짐|하는|이루어)[가-힣]{0,4}")
CLOSING_SCENES = 3
CLOSING_KEY = "마무리"          # "판단" 칸에 이 말로 까닭을 적으면 맺음이 없어도 둔다
KEPT_PRIOR = "초안의 {words}은(는) 그대로 두었습니다. 부족했던 일로 읽힐 수 있으니 그대로 둘지 보아 주세요."
OWNS_TRAIT = re.compile(r"(?:지닌|갖춘)\s학생임(?=\.|\s*$)")          # 맺음의 틀이다. 무엇을 지녔는지는 따로 확인한다
LOWERED = ("돋보", "인상")          # 칭찬을 낮출 때 쓰는 말
CANNOT = "기재할 수 없는 대목"
PEER_HIDDEN = "(다른 학생을 설명한 말)"
QUOTE_MARKS = "'\"‘’“”"
CLAUSE_END = re.compile(r"(?<=[가-힣]\.)\s+|(?<=,)\s+|(?<=[가-힣]고)\s|(?<=[가-힣]며)\s|(?<=하여)\s|(?<=[은한] 뒤)\s")
SENTENCE_PLACE = re.compile(r"(?:문장\s?\d|\d\s?(?:번|번째)\s?문장|[\"“'‘][^\"”'’]{2,}[\"”'’])")
TOLD_LENGTH = re.compile(r"(\d{2,4})\s?자(?!리)")
SAME_TEXT = "고칠 곳이 없습니다. 초안을 그대로 두었습니다."
SAME_ASK = "지금 있는 사실로는 고칠 곳이 없습니다. 아래 물음에 답해 주시면 그 문장을 다시 고치겠습니다."
CONCRETE = re.compile(r"구체|자세|생생")
CONCRETE_NOTE = "초안에 더할 사실이 없어 말만 고쳤습니다. 아래 물음에 답해 주시면 더 구체적으로 고치겠습니다."
OWN_WORD = re.compile(AWKWARD_WORDS)          # 교사가 초안에 쓴 우리말. 번역투가 아니므로 문장을 고쳐도 두어도 된다
HEARSAY = re.compile(r"전함|전해|(?:다고|라고|라는\s말을)\s?(?:함|들음|들었)|에\s?따르면")
ANSWERED = re.compile(r"^\s*교사\s?답\s*[:：]")
ALIKE = {"가장": "제일", "매일": "날마다", "모두": "다 "}


@dataclass(frozen=True)
class Change:
    """바꾼 곳 한 줄. new가 빈 글이면 뺀 것이다."""
    old: str
    new: str
    why: str


@dataclass(frozen=True)
class Pair:
    """학생 한 명의 초안과 고친 글. memo는 이 학생의 메모."""
    old: Entry
    new: Entry
    memo: str

    @property
    def evidence(self) -> str:
        return f"{self.old.text}\n{self.memo}"

    @property
    def joint(self) -> tuple[set[int], list[str]]:
        """(고친 글에서 공동교육과정과 학교 밖 교육 문장의 번호, 초안 그대로가 아닌 덩어리)."""
        return kept_numbers(joint_blocks(self.old.text), _plain(self.new.text))

    @property
    def rest(self) -> "Pair":
        """그대로 둔 공동교육과정 내용을 뺀 짝. 메모와 견주어 고치라고 하지 않으려고 쓴다."""
        numbers, _ = self.joint
        if not numbers:
            return self
        new, old, sentences = _plain(self.new.text), _plain(self.old.text), _sentences(self.new.text)
        kept = {sentences[number - 1] for number in numbers}
        before = {number for number, sentence in enumerate(_sentences(old), 1) if sentence in kept}
        return replace(self, old=replace(self.old, text=without_joint(old, before)), new=replace(self.new, text=without_joint(new, numbers)))


def _plain(text: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", text)).strip()


def _sentences(text: str) -> list[str]:
    plain = _plain(text)
    return [plain[start:end].strip() for start, end in sentence_spans(plain) if plain[start:end].strip()]


def _pieces(cell: str) -> list[str]:
    """'…'로 줄여 적은 구절은 토막마다 본다."""
    return [piece for piece in (part.strip(" \"'“”‘’") for part in re.split(r"…|\.{3}", _plain(cell))) if piece]


def _is_in(cell: str, text: str) -> bool:
    pieces = _pieces(cell)
    return bool(pieces) and all(piece in _plain(text) for piece in pieces)


def read_old(text: str, entries: list[Entry]) -> tuple[list[Entry], list[str]]:
    """초안 파일. 한 명이면 이름표 없이 적어도 된다."""
    if len(entries) == 1 and not re.search(r"^\[학생", text, re.M):
        return [Entry(entries[0].label, False, text.strip())], []
    old, problems = parse_entries(text)
    labels = [entry.label for entry in entries]
    same = [entry.label for entry in old] == labels
    return old, problems + ([] if same else [say("revise_labels", labels=", ".join(labels))])


def read_changes(body: str, pairs: list[Pair]) -> tuple[list[Change], list[str]]:
    rows = [row for row in table_rows(body) if row[0] != "초안"]
    if any(len(row) != 3 for row in rows):
        return [], [say("revise_table")]
    changes = [Change(_plain(old), "" if REMOVED.match(new) else _plain(new), why) for old, new, why in rows]
    before, after = "\n".join(pair.old.text for pair in pairs), "\n".join(pair.new.text for pair in pairs)
    problems = [say("revise_old_phrase", phrase=change.old) for change in changes if not _is_in(change.old, before)]
    problems += [say("revise_new_phrase", phrase=change.new) for change in changes if change.new and not _is_in(change.new, after)]
    problems += [say("revise_why", phrase=change.old) for change in changes if len(change.why) < REASON_LEAST]
    return changes, problems


def _is_done(verb: str, text: str) -> bool:
    """그 일을 했다고 적었는가. "붙이지 않음", "붙이기 어려움"은 한 일이 아니다."""
    if len(verb) == 1:
        return bool(re.search(rf"(?<![가-힣]){verb}(?:음|은|고|어|아|며|었|았)", text))
    denied = {match.start(2) for match in NEGATED.finditer(text) if match[2]}
    return any(sound(match[0]) == sound(verb) and match.start() not in denied and not re.search(r"지(?:는|도|를)?$", match[0])
               and not NOT_DONE_AFTER.match(text[match.start() + 2:]) for match in WORD.finditer(text))


def _denied(text: str) -> dict[str, str]:
    """하지 않았다고 적은 일: 견줄 소리 → 적힌 말."""
    found = {sound(first or second): first or second for first, second in NEGATED.findall(text)}
    return {**{sound(word): word for word in NO_NEED.findall(text)}, **found}          # "만질 필요가 없었음"은 만지지 않았다는 말이다


def _turned_problems(pair: Pair) -> list[str]:
    """한 일과 하지 않은 일이 뒤집힌 것. 낱말은 그대로라서 새 낱말로는 찾지 못한다."""
    label, new, evidence = pair.new.label, _plain(pair.new.text), _plain(pair.evidence)
    before, after, memo = _denied(_plain(pair.old.text)), _denied(new), _denied(_plain(pair.memo))
    lost = [f"{word}지 않" for sound, word in before.items() if sound not in after and _is_done(word, new) and not _is_done(word, _plain(pair.memo))]
    added = [f"{word}지 않" for sound, word in after.items() if sound not in {**before, **memo} and _is_done(word, evidence)]
    # 교사가 했다고 적은 줄은 학생이 했다는 근거가 아니다
    own = " ".join(sentence for sentence in _sentences(pair.memo) if not TEACHER_SELF.search(sentence))
    against = [f"{word}지 않" for sound, word in memo.items() if sound not in after and _is_done(word, new) and not _is_done(word, own)
               and not any(sound in _denied(sentence) and TEACHER_SELF.search(sentence) for sentence in _sentences(pair.memo))]
    problems = [say("revise_negation", label=label, words=", ".join([*lost, *added]))] if lost or added else []
    return problems + ([say("revise_against_memo", label=label, words=", ".join(against))] if against and not lost else [])


def _is_grown(change: Change, evidence: str) -> bool:
    """초안 구절을 그대로 두고 뒤나 앞에 없던 말을 붙인 줄. 바꾼 것이 아니라 보탠 것이다."""
    old = {sound(word) for word in WORD.findall(change.old) if not COMMON.fullmatch(word)}
    return bool(change.new and old) and old <= {sound(word) for word in WORD.findall(change.new)} and bool(new_words(change.new, evidence))


def _bare(text: str, phrases: list[str]) -> str:
    """교사의 말을 뺀 글. 말에 든 정도, 수, 결과는 남겨 새 사실을 숨기지 못하게 한다."""
    kept = [found for phrase in phrases if phrase in text for pattern in (STRONGER, MADE_UP) for found in pattern.findall(phrase) if found not in ALLOWED_IN_WORD]
    kept += [phrase[count.start:count.end] for phrase in phrases if phrase in text for count in counts(phrase)]
    return " ".join([without(text, phrases).strip(), *kept])


def _added_problems(pair: Pair, changes: list[Change], request: str, phrases: list[str], skill: str = "") -> tuple[list[str], list[str]]:
    """(문제, 바꾼 곳에 적고 쓴 새 낱말). 근거를 댄 교사의 말은 새 사실로 보지 않는다."""
    future = made_up_future(pair.new.text, _plain(pair.evidence)) if is_behavior(pair.new.label, skill) else []
    if is_behavior(pair.new.label, skill):          # 행발 마무리에서 앞날을 말한 부분은 한 일이 아니다
        done = without_outlook(pair.new.text)
        ahead = _plain(pair.new.text).removeprefix(_plain(done)).strip(" .")
        changes = [replace(change, new=_plain(change.new).replace(ahead, "").strip(" .")) if ahead else change for change in changes]
        pair = replace(pair, new=replace(pair.new, text=done))
    if phrases:          # 교사의 말을 먼저 빼면 전망 앞에 학생을 말한 것이 없어 보인다
        pair = replace(pair, new=replace(pair.new, text=_bare(pair.new.text, phrases)))
        changes = [replace(change, new=without(change.new, phrases).strip(" .,")) for change in changes]
    if is_behavior(pair.new.label, skill):          # 교사의 말에 든 "지닌 학생임"을 먼저 찾아 뺀 뒤에 남은 틀만 지운다
        pair = replace(pair, new=replace(pair.new, text=OWNS_TRAIT.sub("학생임", pair.new.text)))
    label, evidence = pair.new.label, _plain(pair.evidence)
    stronger = [word for word in dict.fromkeys(STRONGER.findall(pair.new.text)) if word[:2] not in evidence and not (word == "꾸준" and REPEATED.search(evidence))]
    problems = [say("revise_stronger", label=label, words=", ".join(stronger))] if stronger else []
    made = [word for word in dict.fromkeys([*MADE_UP.findall(pair.new.text), *future]) if word in future or word[:2] not in evidence]
    made = [word for word in made if not (word in ("찬성", "반대") and "찬반" in evidence or word == "관심" and WANTED.search(evidence))]
    made += dict.fromkeys(changed_counts(_plain(pair.new.text), evidence))
    made += [match[0] for match in CAUSE.finditer(_plain(pair.new.text)) if not REASON_GIVEN.search(evidence)]
    grown = [change.new for change in changes if _is_grown(change, evidence)]
    problems += [say("revise_made_up", label=label, words=", ".join([*made, *grown]))] if made or grown else []
    told, shown = " ".join(change.new for change in changes), []
    for number, sentence in enumerate(_sentences(pair.new.text), 1):
        words = [word for word in new_words(sentence, f"{evidence}\n{request}") if not word.startswith(tuple(stronger))]          # 교사의 말에 나온 활동 이름은 새 사실이 아니다
        silent = [word for word in words if word not in told]
        if len(words) > MAX_NEW:
            problems.append(say("revise_new_many", label=label, sentence=number, words=", ".join(words)))
        elif silent:
            problems.append(say("revise_new", label=label, sentence=number, words=", ".join(silent)))
        shown += words
    return problems, shown


def _cannot_write(text: str, left_out: bool) -> bool:
    """뺀 내용에 종류를 알렸고, 정말 기재할 수 없는 대목인가."""
    return left_out and (_is_banned(text) or bool(_kinds(text)))


def _values(text: str) -> set[str]:
    """글에 든 기재할 수 없는 값의 종류. 다른 학생이나 이전의 부족을 말한 것은 값이 아니라 장면이므로 표에서 가리지 않는다."""
    return {name for name, _ in _kinds(text) if not name.startswith(("다른 학생", "이전의 부족"))} | ({CANNOT} if _is_banned(text) and not _kinds(text) else set())


def _lost_problems(pair: Pair, changes: list[Change], left_out: bool) -> list[str]:
    """초안에 있었는데 고친 글에도 바꾼 곳에도 없는 사실."""
    told = " ".join(change.old for change in changes)
    used, sounds = _stems(f"{pair.new.text}\n{told}"), {sound(word) for word in WORD.findall(f"{pair.new.text}\n{told}")}
    lost = []
    for clause in filter(None, CLAUSE_END.split(_plain(pair.old.text))):
        words = [word for word in WORD.findall(clause) if not COMMON.fullmatch(word) and not FILLER.fullmatch(word) and len(TAIL.sub("", word)) > 1]
        unused = [word for word in words if _stem(word) not in used and sound(word) not in sounds]
        numbers = set(NUMBER.findall(clause)) - set(NUMBER.findall(f"{pair.new.text} {told}"))
        if (len(unused) >= LOST_WORDS or numbers) and not _cannot_write(clause, left_out):
            lost.append(clause.strip(" ,."))
    return [say("revise_lost", label=pair.new.label, phrases="; ".join(f'"{clause}"' for clause in lost))] if lost else []


def _silent_problems(pair: Pair, changes: list[Change], left_out: bool, phrases: list[str]) -> list[str]:
    """바뀐 문장마다 바꾼 곳 표에 줄이 있는가."""
    kept, silent, old = set(_sentences(pair.new.text)), [], _plain(pair.old.text)
    told = [(match.start(), match.end()) for change in changes for piece in _pieces(change.old) for match in re.finditer(re.escape(piece), old)]
    for number, (start, end) in enumerate(((start, end) for start, end in sentence_spans(old) if old[start:end].strip()), 1):
        sentence = old[start:end].strip()
        if sentence in kept or _cannot_write(sentence, left_out):
            continue
        if not any(first < end and start < last for first, last in told):          # 한 줄이 두 문장에 걸쳐도 된다
            silent.append(str(number))
    new, before = _plain(pair.new.text), _plain(pair.old.text)
    shown = [(match.start(), match.end()) for change in changes for piece in _pieces(change.new) for match in re.finditer(re.escape(piece), new)]
    added = [new[start:end].strip() for start, end in sentence_spans(new) if not any(first < end and start < last for first, last in shown)]
    closing = closing_sentence(new) if any(phrase in closing_sentence(new) for phrase in phrases) else ""          # 맺음은 "교사의 말과 근거"에 보인다
    added = [sentence for sentence in added if sentence and sentence not in before and sentence != closing and len(new_words(without(sentence, phrases), before)) >= ADDED_WORDS]          # 교사의 말은 근거와 함께 따로 보인다
    problems = [say("revise_silent", label=pair.new.label, sentences=", ".join(silent))] if silent else []
    return problems + ([say("revise_added", label=pair.new.label, sentences="; ".join(f'"{sentence}"' for sentence in added))] if added else [])


def _fact_problems(pair: Pair, changes: list[Change], left_out: bool, request: str, phrases: list[str]) -> tuple[list[str], list[str]]:
    """(문제, 임자를 가릴 수 없는 두 수)."""
    label, kept = pair.new.label, set(_sentences(pair.new.text))
    swapped, unsure = count_owners(_plain(pair.old.text), _plain(pair.new.text), pair.memo)
    changed = [sentence for sentence in _sentences(pair.old.text) if sentence not in kept and not _cannot_write(sentence, left_out)]
    lost = lost_key_words(changed, _plain(pair.new.text), " ".join(change.old for change in changes if not change.why.startswith(ONLY_WORDS)))
    causes = lost_causes(changed, _plain(pair.new.text), [piece for change in changes if not change.why.startswith(ONLY_WORDS) for piece in _pieces(change.old)])
    causes = [cause for cause in causes if not any(issue["code"] in SURE and not in_group_scene(f"{cause} ", issue["start"], f"{cause} ") for issue in lint(cause))]          # 쓸 수 없는 장면은 되살리라고 하지 않는다
    stiff = stiff_words(_plain(pair.old.text), without(_plain(pair.new.text), phrases), request)
    deeds = teacher_deeds(_plain(pair.new.text), pair.memo)
    problems = [say("revise_teacher_deed", label=label, words="; ".join(f'"{deed}"' for deed in deeds))] if deeds else []
    problems += [say("revise_swapped", label=label, words="; ".join(swapped))] if swapped else []
    problems += [say("revise_lost_word", label=label, words=", ".join(lost))] if lost else []
    problems += [say("revise_lost_cause", label=label, phrases="; ".join(f'"{cause}"' for cause in causes))] if causes else []
    return problems + ([say("revise_stiff", label=label, words=", ".join(f'"{word}"' for word in stiff))] if stiff else []), unsure


def _memo_problems(pair: Pair, checks: list[str], phrases: list[str]) -> list[str]:
    """메모와 초안이 함께 있을 때, 초안에만 있는 평가어와 정도를 말없이 남긴 것."""
    memo = "\n".join(line for line in pair.memo.splitlines() if not ANSWERED.match(line))
    if not memo.strip():          # 물음의 답만 있으면 견줄 메모가 아니다
        return []
    new = without(pair.new.text, phrases)
    said = [*_JUDGEMENT.findall(new), *STRONGER.findall(new), *NUMBER.findall(new)]
    only = [word for word in said if word[:2] not in pair.memo and ALIKE.get(word, word) not in pair.memo]
    asked = " ".join(checks)
    left = [word for word in dict.fromkeys(only) if word[:2] not in asked]
    return [say("revise_not_in_memo", label=pair.new.label, words=", ".join(left))] if left else []


def _is_half_told(phrase: str, text: str) -> bool:
    """풀어 쓰면 낱말이 바뀌므로 절반이 있으면 쓴 것으로 본다."""
    words, sounds = set(_meaning(phrase)), {sound(word) for word in WORD.findall(text)}
    told = [word for word in words if sound(word) in sounds or word[:2] in text]
    return len(told) * 2 >= len(words)


def _reason_lost(pair: Pair, checks: list[str], unused: str) -> list[str]:
    """메모에 있는 까닭이 초안에도 고친 글에도 없는 것. 초안을 살리는 가장 좋은 재료라 말없이 넘기지 않는다."""
    if not pair.memo.strip():
        return []
    found = missed(pair.memo, [(pair.new.label, pair.new.text)], unused, True, {}, "\n".join(checks))
    reasons = [one.phrase for one in found if one.is_why and not _is_half_told(one.phrase, pair.new.text)]
    return [say("revise_reason", label=pair.new.label, phrases="; ".join(f'"{phrase}"' for phrase in reasons))] if reasons else []


def _teacher_lost(pair: Pair, checks: list[str]) -> list[str]:
    """교사가 권한 일이라는 말이 사라지면 학생이 스스로 한 일이 되고, 전해 들은 말이라는 표시가 사라지면 본 일이 된다."""
    sentences = _sentences(pair.new.text)
    found = _teacher_problems(pair.memo, sentences, {"label": pair.new.label}) if pair.memo.strip() else []
    for old in _sentences(pair.old.text):
        close = [new for new in sentences if len(_stems(old) & _stems(new)) >= LOST_WORDS]
        if TOLD_TEACHER.search(old) and close and not any(map(TOLD_TEACHER.search, sentences)):
            found.append(say("revise_teacher", label=pair.new.label, sentence=old))
        if HEARSAY.search(old) and close and not any(map(HEARSAY.search, [*sentences, *checks])) and not re.search(r"직접|보신|보셨|들으", " ".join(checks)):
            found.append(say("revise_hearsay", label=pair.new.label, sentence=old))
    return found


def _lint_problems(pair: Pair, result: dict, judged: dict[str, str]) -> tuple[list[str], set[str]]:
    """바꾼 문장은 새로 쓴 문장처럼 보고, 그대로 둔 문장은 반드시 고쳐야 할 것만 본다."""
    kept, new = set(_sentences(pair.old.text)), _sentences(pair.new.text)
    issues = [issue for issue in without_changes(pair.new.text, result["lint"]) if issue["code"] in SURE or issue["sentence"] > len(new) or new[issue["sentence"] - 1] not in kept and not (issue["code"] in ("style", "trait_start") and issue["word"].strip() in pair.old.text)
              and not (issue["code"] == "time" and same_time(pair.old.text, new[issue["sentence"] - 1], issue["word"].strip()))
              and not (issue["code"] == "style" and HEARSAY.search(issue["word"]) and HEARSAY.search(pair.old.text))          # 전해 들은 말이라는 표시는 남겨야 한다
              and not (issue["code"] == "format" and issue["word"] in pair.old.text)]
    issues = [issue for issue in issues if not (issue["code"] == "negative" and in_group_scene(pair.new.text, issue["start"], _plain(pair.old.text)))]
    own = [issue for issue in issues if _is_own_prior(pair, issue)]
    words = {issue["word"].strip() for issue in own}
    problems, used = sentence_problems(pair.new, {**result, "lint": [issue for issue in issues if issue not in own]}, judged, pair.evidence)
    return problems + [say("revise_prior", label=pair.new.label, word=word) for word in sorted(words) if not any(word in key for key in judged)], used | {key for key in judged if any(word in key for word in words)}          # "틀렸는지: 까닭"도 "틀렸"의 까닭이다


def _is_own_prior(pair: Pair, issue: dict) -> bool:
    """잘못을 드러낸다고 걸린 말이 교사의 초안에 있던 말인가. 바꾸면 뜻이 달라질 수 있어 까닭을 받고 두며 교사에게 알린다 (2026-12-31 네 앱 시험)."""
    return issue.get("kind", "") == PRIOR_KIND and issue["word"].strip() in _plain(pair.old.text)


def same_time(before: str, sentence: str, word: str) -> bool:
    """그 때에 한 일이 초안에서도 같은 때에 한 일인가. 다음 때를 말하기 전까지를 견준다."""
    def told(text: str) -> set[str]:
        return _stems(re.split(r"\d+월|\d학기|(?<=[.])\s", text)[0])
    here = told(sentence.partition(word)[2])
    return any(here & told(before[spot.end():]) for spot in re.finditer(re.escape(word), before))


def _praise_kept(pair: Pair, result: dict) -> dict:
    """초안의 칭찬을 낮춰 적은 말("훌륭함" → "돋보임")은 초안에 없는 말이 아니다. 낮춘 문장 밖에도 그 말이 있으면 그대로 막는다."""
    lowered = lowered_sentences(pair.old.text, pair.new.text)
    rest = " ".join(sentence for sentence in _sentences(pair.new.text) if sentence not in lowered)
    return {**result, "unsupported": [word for word in result["unsupported"] if word[:2] not in LOWERED or word in rest]}


def _joint_result(pair: Pair, result: dict) -> tuple[dict, list[str]]:
    """(공동교육과정 문장에 걸린 것을 뺀 점검 결과, 교사에게 알릴 줄). 고치지 않으므로 막지 않고 알리기만 한다."""
    numbers, _ = pair.joint
    if not numbers:
        return result, []
    told = {}
    for issue in result["lint"]:
        if issue["sentence"] in numbers and issue["code"] in SURE:
            told.setdefault((issue["sentence"], issue["code"]), issue["word"].strip())
    lines = [f"- 문장 {number}: " + ("" if code in ("prohibited", "negative") else f"'{word}'은(는) ") + f"{JOINT_SAYS[code]}." for (number, code), word in told.items()]
    if len(_turned_problems(pair)) > len(_turned_problems(pair.rest)):
        lines.append(f"- 문장 {min(numbers)}부터: 메모와 다르게 적힌 곳이 있습니다. 어느 쪽이 맞는지 보아 주세요.")
    copied = {name: [word for word in words if word not in _plain(pair.old.text)] for name, words in result["copied"].items()}
    size = result["bytes"]
    if size["ok"] is False and not pair.rest.new.text:          # 줄일 수 있는 다른 문장이 없다
        lines.append(f"- 글자 수 한도를 {-size['remaining_bytes']}바이트 넘습니다.")
        size = {**size, "ok": None}
    return {**result, "lint": [issue for issue in result["lint"] if issue["sentence"] not in numbers], "copied": copied, "bytes": size}, lines


def _joint_note(pairs: list[Pair], told: dict[str, list[str]]) -> list[str]:
    """그대로 두었다는 말과, 교사가 정할 곳."""
    if not any(pair.joint[0] for pair in pairs):
        return []
    many = len(pairs) > 1
    lines = [line.replace("- ", f"- {label} ", 1) if many else line for label, found in told.items() for line in found]
    name = joint_title([pair.old.text for pair in pairs])
    return ["\n".join([f"{JOINT_TITLE}\n\n{JOINT_TOLD}".format(name=name) + (f" {JOINT_LOOK}\n" if lines else ""), *lines])]


def _asked_problems(request: str, pairs: list[Pair]) -> list[str]:
    """줄여 달라는 부탁. 교사가 말한 글자 수는 바이트가 아니라 글자로 본다."""
    if not SHORTER.search(request):
        return []
    told = TOLD_LENGTH.search(request)
    problems = []
    for pair in pairs:
        if not pair.rest.new.text:          # 모두 공동교육과정 내용이면 줄이지 않는다
            continue
        before, after = check(pair.old.text, None)["chars"], check(pair.new.text, None)["chars"]
        if told and after > int(told[1]):
            problems.append(say("revise_long", label=pair.new.label, chars=after, limit=told[1]))
        elif after >= before and not (told and before <= int(told[1])):
            problems.append(say("revise_not_short", label=pair.new.label, before=before, after=after))
    return problems


def _size_line(pair: Pair) -> str:
    old, new = check(pair.old.text, None), check(pair.new.text, None)
    kept = sum(sentence in set(_sentences(pair.new.text)) for sentence in _sentences(pair.old.text))
    sizes = f"고치기 전 {old['chars']}자({old['bytes']:,}바이트) → 고친 뒤 {new['chars']}자({new['bytes']:,}바이트)"
    return f"{sizes}." + (f" 초안 {len(_sentences(pair.old.text))}문장 가운데 {kept}문장은 그대로 두었습니다." if kept else "")


def _told_spots(text: str, cells: list[str]) -> list[tuple[int, int]]:
    """표에 옮겨 적은 구절이 글에서 차지한 자리."""
    return [(match.start(), match.end()) for cell in cells for piece in _pieces(cell) for match in re.finditer(re.escape(piece), text)]


def _whole_trait(old: str, at: tuple[int, int]) -> str:
    """다른 학생의 단서에 걸친 자리는 단서 전체를 넣는다. 잘린 단서는 가리지 못한다."""
    spots = [(start, end) for start, end in peer_spots(old) if start < at[1] and at[0] < end]
    return old[min([at[0], *(start for start, _ in spots)]):max([at[1], *(end for _, end in spots)])]


def _found_changes(pair: Pair, changes: list[Change]) -> list[Change]:
    """표에 적지 않은 고침을 도구가 찾은 줄. 기재할 수 없는 값이 든 문장은 초안 쪽을 가린다. 잘린 구절만으로는 값인지 알아보지 못한다."""
    old, new = _plain(pair.old.text), _plain(pair.new.text)
    own = [change for change in changes if _is_in(change.old, old) and (not change.new or _is_in(change.new, new))]
    banned, hidden = ([(start, end) for start, end in sentence_spans(text) if _values(text[start:end])] for text in (old, new))
    rows = [Row(_told_spots(old, [change.old]), _told_spots(new, [change.new]) if change.new else []) for change in own]
    found = []
    for edit in untold_edits(old, new, rows):
        if any(start < edit.new_at[1] and edit.new_at[0] < end for start, end in hidden):          # 고친 글 쪽으로도 값이 새지 않게 한다
            continue
        if any(start < edit.old_at[1] and edit.old_at[0] < end for start, end in banned):
            found += [Change(CANNOT, edit.new, FOUND_WHY)] if edit.new else []
            continue
        before = _whole_trait(old, edit.old_at) if edit.old else ""
        is_same = not new_words(before, new) and not new_words(edit.new, pair.evidence)
        came = edit.new.strip(" .") or (MOVED if is_same else GONE)
        why = FOUND_ADDED if not before else FOUND_GONE if came == GONE else FOUND_WHY if is_same else FOUND_CHECK
        found.append(Change(before.strip(" .") or "(없음)", came, why))
    return found


def _table(changes: list[Change]) -> str:
    """고친 곳은 말만 다듬은 것까지 모두 보인다. 수만 알리면 교사가 초안과 하나씩 견주어야 한다 (2027-01-01)."""
    rows = [f"| {CANNOT if _values(change.old) else peer_hidden(change.old, PEER_HIDDEN)} | {CANNOT if _values(change.new) else change.new or '뺌'} | {WHY_HIDDEN if _values(change.why) else peer_hidden(change.why, PEER_HIDDEN)} |" for change in changes]
    return "\n".join(["**바꾼 곳**\n", "| 초안 | 고친 글 | 까닭 |", "|---|---|---|", *rows]) if rows else ""


def _dropped_problems(pair: Pair, judged: dict[str, str], request: str, phrases: list[str], skill: str) -> tuple[list[str], set[str]]:
    """고치다 사라진 칭찬과 행발의 맺음. 알리기만 하면 지나치므로 되돌리고, 까닭이 있으면 "판단" 칸으로 둔다 (2026-12-31 Codex 시험)."""
    if SHORTER.search(request) or NARROW.search(request) or not pair.rest.new.text or _plain(pair.old.text) == _plain(pair.new.text):
        return [], set()
    lost = [] if phrases else lost_praise(pair.rest.old.text, pair.rest.new.text)
    problems = [say("revise_praise", label=pair.new.label, word=word) for word in lost if word not in judged]
    used = {word for word in lost if word in judged}
    if is_behavior(pair.new.label, skill) and is_settled(pair.old.text) and is_settled(pair.new.text) and not has_conclusion(pair.new.text):
        return problems, used          # 선생님이 맺은 말이 남아 있다. 알리기만 한다 (flow_closing)
    if is_behavior(pair.new.label, skill) and not has_conclusion(pair.new.text):
        excused = {CLOSING_KEY} & set(judged) if len(_sentences(pair.rest.new.text)) < CLOSING_SCENES else set()          # 장면이 여럿이면 맺을 근거가 있다
        used |= {CLOSING_KEY} & set(judged)
        problems += [] if excused else [say("revise_closing", label=pair.new.label)]
    elif is_behavior(pair.new.label, skill) and (again := restated(pair.rest.new.text, pair.rest.old.text)):
        problems.append(say("revise_repeat", label=pair.new.label, words=", ".join(again)))
    return problems, used


def _loose_closing(pair: Pair, phrases: list[str], problems: list[str], skill: str) -> list[str]:
    """근거를 대지 않은 새 맺음. 낱말마다 걸린 줄 대신 할 일 하나로 알린다 (2026-12-31 Codex가 여섯 줄을 받고 도구를 포기했다)."""
    closing = closing_sentence(pair.new.text) if is_behavior(pair.new.label, skill) else ""
    last = f" {len(_sentences(pair.new.text))}번째 문장"
    loose = [problem for problem in problems if getattr(problem, "key", "") in ("revise_new", "revise_new_many") and f"{pair.new.label}{last}" in problem]
    if not closing or not loose or any(closing.startswith(phrase) for phrase in phrases):
        return problems
    return [say("revise_closing_proof", label=pair.new.label, student=pair.new.student, quote=closing.rstrip(".")), *(problem for problem in problems if problem not in loose)]


def _pair_problems(pair: Pair, changes: list[Change], checks: list[str], left_out: bool, judged: dict[str, str], request: str, phrases: list[str], result: dict, skill: str) -> tuple[list[str], set[str], list[str], list[str]]:
    changes = [change for change in changes if _is_in(change.old, pair.old.text) and (not change.new or _is_in(change.new, pair.new.text))]          # 다른 학생의 줄은 보지 않는다
    problems, used = _lint_problems(pair, result, judged)
    dropped, excused = _dropped_problems(pair, judged, request, phrases, skill)
    problems, used = problems + dropped, used | excused
    added, words = _added_problems(pair, changes, request, phrases, skill)
    problems += added + _lost_problems(pair, changes, left_out) + _silent_problems(pair, changes, left_out, phrases) + _turned_problems(pair.rest)
    problems += [say("revise_joint", label=pair.new.label, name=joint_title([block]), quote=block) for block in pair.joint[1]]
    found, unsure = _fact_problems(pair.rest, changes, left_out, request, phrases)
    return problems + found + _memo_problems(pair.rest, checks, phrases) + _teacher_lost(pair, checks), used, words, _owner_asks(pair, unsure, checks)


def _shared_problems(changes: list[Change], pairs: list[Pair]) -> list[str]:
    """여러 학생의 초안에 똑같이 있던 구절을 뺐으면 학생마다 한 줄이 있어야 한다. 한 줄이 다른 학생의 빠진 문장까지 가리지 않게 한다."""
    problems = []
    for old in dict.fromkeys(change.old for change in changes if not change.new):
        gone = [pair.new.label for pair in pairs if _is_in(old, pair.old.text) and not _is_in(old, pair.new.text)]
        if len(gone) > sum(change.old == old and not change.new for change in changes):
            problems.append(say("revise_shared", labels=", ".join(gone)))
    return problems


def _owner_asks(pair: Pair, unsure: list[str], checks: list[str]) -> list[str]:
    """두 수가 각각 무엇의 수인지 가릴 수 없을 때 도구가 더하는 물음. 이미 물었으면 더하지 않는다."""
    asks = []
    for words in unsure:
        numbers = NUMBER.findall(words)
        if any(set(numbers) <= {*NUMBER.findall(item), *(count.number for count in counts(item))} for item in checks):
            continue
        place = next((number for number, sentence in enumerate(_sentences(pair.new.text), 1) if {count.number for count in counts(sentence)} & set(numbers)), 1)
        asks.append(f"{pair.new.label} 문장 {place}: 두 수({words})는 각각 무엇의 수인가요? 메모와 초안만으로는 짝을 가릴 수 없습니다.")
    return asks


def _joint_asks(pair: Pair) -> list[str]:
    """공동교육과정이 어디까지인지 분명하지 않아 그대로 둔 문장을 묻는다. 번호는 고친 글에서 센다."""
    old, new = _sentences(pair.old.text), _sentences(pair.new.text)
    name = joint_title([pair.old.text])
    return [f"{pair.new.label} 문장 {new.index(old[number - 1]) + 1}: 이 문장은 {name}에서 한 일인가요, 다른 활동인가요? 분명하지 않아 초안 그대로 두었습니다. 다른 활동이면 고쳐 드리겠습니다."
            for number in unsure_numbers(pair.old.text) if old[number - 1] in new]


def _word_problems(pairs: list[Pair], readings: Readings, reworded: str, skill: str = "") -> list[str]:
    """교사의 말. 초안에 이미 있는 알맞은 말은 근거를 다시 대지 않아도 된다."""
    entries = [pair.new for pair in pairs]
    evidence, memo = {pair.new.label: pair.evidence for pair in pairs}, {pair.new.label: "\n".join([pair.memo, *backed_praise(pair.old.text, pair.new.text)]) for pair in pairs}
    return word_problems(readings, entries, evidence, memo, reworded) + reworded_problems(reworded, without_closing(readings, entries, skill), evidence) + closing_problems(readings, entries, evidence, reworded, skill) + untold_problems(entries, readings, {pair.new.label: "\n".join([pair.evidence, *lowered_sentences(pair.old.text, pair.new.text)]) for pair in pairs})


def _questions(pairs: list[Pair], readings: Readings, reworded: str, skill: str = "") -> list[Question]:
    """고친 글에서 되물을 말. 그대로 둔 문장에 남은 예전 부족과 다른 학생의 단서도 묻는다."""
    asked = [(pair, replace(pair.new, text=without_outlook(pair.new.text)) if is_behavior(pair.new.label, skill) else pair.new) for pair in pairs]
    found = [question for pair, entry in asked for question in sentence_questions(entry, sentence_spans(entry.text)) if question.source.strip() not in {_sentences(pair.new.text)[number - 1] for number in pair.joint[0]}]
    return found + link_questions(reworded, readings, {pair.new.label: pair.evidence for pair in pairs})


def revised(draft: Draft, entries: list[Entry], lists: dict[str, list[str]], judged: dict[str, str], limits: tuple, names: dict[str, str], skill: str = "") -> tuple[list[str], list[str], list[str]]:
    """(답변의 글 묶음, 문제, 도구가 더하는 물음). 앞뒤의 책임 안내와 마지막 줄은 부르는 쪽이 붙인다."""
    if not (draft.old or "").strip():
        return [], [say("revise_no_old")], []
    old, problems = read_old(draft.old, entries)
    if problems:
        return [], problems, []
    pairs = [Pair(before, after, _own_memo(draft.memo or "", after.label, names)) for before, after in zip(old, entries)]
    changes, problems = read_changes(draft.get("바꾼 곳"), pairs)
    checks, left_out = lists["확인 필요"], lists["뺀 내용"]
    readings, unread = read_words(draft.get(WORDS), entries, f"{draft.old}\n{draft.memo or ''}")
    readings = whole_closing(readings, entries, skill)
    problems += unread + _word_problems(pairs, readings, draft.get(REWORDED), skill)
    problems += ask_problems(draft.get(ANSWERS), _questions(pairs, readings, draft.get(REWORDED), skill))
    blocks, used, words, asks, request, told = [], set(), [], [], draft.get("요청"), {}
    for pair in pairs:
        phrases = readings.of(pair.new.label)
        result, told[pair.new.label] = _joint_result(pair, allowed(check_entry(pair.new.text, pair.evidence, *limits, pair.new.label), pair.new, phrases, skill))
        result = _praise_kept(pair, allow_outlook(result, pair.new.text) if is_behavior(pair.new.label, skill) else result)
        found, kept, new, more_asks = _pair_problems(pair, changes, checks, bool(left_out), judged, request, phrases, result, skill)
        asks += [*more_asks, *_joint_asks(pair)]
        same = _plain(pair.old.text) == _plain(pair.new.text)
        blocks.append("\n\n".join([entry_text(pair.new, result), (SAME_ASK if more_asks or checks not in ([], ["없음"]) else SAME_TEXT) if same else _size_line(pair)]))
        found = _loose_closing(pair, phrases, found, skill)
        problems, used, words = problems + found + _reason_lost(pair, checks, draft.get("쓰지 않은 메모")), used | kept, words + new
    problems += _asked_problems(request, pairs)
    removed = [change.old for change in changes if not change.new]
    problems += [say("revise_ask_needless", item=item) for item in needless_asks(checks, removed, " ".join(pair.new.text for pair in pairs), request)]
    hidden = {name for change in changes for name in _values(change.old) - _values(change.new)}
    problems += [say("revise_left_out", kinds=", ".join(sorted(hidden)))] if hidden and not left_out else []
    problems += _shared_problems(changes, pairs)
    blocked = " ".join(str(problem) for problem in problems if getattr(problem, "key", "") == "lint")
    problems += [say("judged_refused" if f"'{word}'" in blocked else "judged_unused", word=word) for word in judged if word not in used]
    problems += [say("revise_ask_place", number=number) for number, item in enumerate(checks, 1) if re.search(r"[?？]", item) and not SENTENCE_PLACE.search(item)]
    note = [f"초안에 없던 낱말: {', '.join(dict.fromkeys(words))}. 뜻이 같은 말로 바꾼 것인지 보아 주세요."] if words else []
    own = sorted({issue["word"].strip() for pair in pairs for issue in lint(pair.new.text) if _is_own_prior(pair, issue)})
    note += [KEPT_PRIOR.format(words=", ".join(f'"{word}"' for word in own))] if own else []
    more = [CONCRETE_NOTE] if CONCRETE.search(draft.get("요청")) and checks not in ([], ["없음"]) and len(_plain(" ".join(pair.new.text for pair in pairs))) <= len(_plain(draft.old)) else []
    return ["\n\n---\n\n".join(blocks), *more, _table([*changes, *(found for pair in pairs for found in _found_changes(pair, changes))]), *word_notes(readings), *doubt_notes([pair.new for pair in pairs], without_closing(readings, [pair.new for pair in pairs], skill), {pair.new.label: pair.evidence for pair in pairs}, draft.get(REWORDED)), *closing_doubts(readings, entries, {pair.new.label: pair.evidence for pair in pairs}, draft.get(REWORDED), skill), *note, *_joint_note(pairs, told)], problems, asks


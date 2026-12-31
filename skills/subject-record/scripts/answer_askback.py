"""되묻기: 글자로 가릴 수 없는 말을 글을 쓴 쪽에게 번호로 되묻고 답을 받는다 (answer_record_build.py, answer_revise.py가 부름).

낱말 목록으로 가리면 한쪽을 막을 때 다른 쪽을 놓쳤다 (2026-12-30). 도구는 살필 자리를 넓게 찾기만 하고, 뜻은 글을 쓴 쪽이 다시 읽고 정한다.
번호는 물은 글에서 나오므로 글을 고치면 다시 묻고, 묻기 전에 미리 답할 수 없다. 교사의 답변에는 싣지 않는다. 표준 라이브러리만 쓴다."""
from __future__ import annotations

import re
from dataclasses import dataclass
from hashlib import sha256

from answer_evidence import Entry, letters
from answer_notes import say
from record_about import body_asked, meaning_asked
from record_context import changes, is_student_change, other_owner, peer_places, points_back

ANSWERS = "되묻기 답"
SAME = "같음"
SCENE = "그 자리"
LESSON = "배운 내용"
LEAST_DEED = 3          # "정리함"처럼 한 일을 옮긴 말의 가장 짧은 길이
CHANGE, PEER, LINK, MEANING, BODY = "change", "peer", "link", "meaning", "body"
TOLD = {CHANGE: "ask_change", PEER: "ask_peer", LINK: "ask_link", MEANING: "ask_meaning", BODY: "ask_body"}
_ANSWER = re.compile(r"^(?:-\s*)?(\d{4})\s*[:：]\s*(.+)$")
_COUNTER = re.compile(r"(?:그\s)?(?:일|적|경우|횟수|빈도|버릇|날|때|시간|습관|양|비율|정도|수)")          # 무엇의 횟수인지 밝히지 않은 답
_THIS_STUDENT = re.compile(r"(?:이\s|그\s)?학생(?:\s?[A-Z]\d*)?(?:의|이|은)?(?:\s.*)?|본인.*|자신.*|스스로.*")


@dataclass(frozen=True)
class Question:
    """되물을 말 하나. source는 답이 맞는지 볼 문장이다."""
    kind: str
    label: str
    words: str
    clue: str = ""
    source: str = ""
    spot: tuple[int, int] = (0, 0)

    @property
    def code(self) -> str:
        told = "|".join((self.kind, self.label, self.words, self.clue))
        return str(1000 + int(sha256(told.encode("utf-8")).hexdigest(), 16) % 9000)


def sentence_questions(entry: Entry, spans: list[tuple[int, int]]) -> list[Question]:
    """문장에서 되물을 말: 무엇이 줄거나 늘었는가, 다른 학생을 꾸민 말이 그 자리의 일인가."""
    found, before = [], ""
    for start, end in spans:
        sentence = entry.text[start:end]
        found += [Question(CHANGE, entry.label, sentence[first:last], source=sentence, spot=(at, last)) for first, at, last in changes(sentence)]
        found += [Question(PEER, entry.label, words, source=sentence) for words in peer_places(sentence)]
        if before and points_back(sentence):
            found.append(Question(PEER, entry.label, f"{before} {sentence.strip()}", source=sentence))
        if meaning_asked(sentence):
            found.append(Question(MEANING, entry.label, sentence.strip(), source=sentence))
        if body_asked(sentence) and not peer_places(sentence):          # 친구의 사정은 친구를 묻는 되묻기가 맡는다
            found.append(Question(BODY, entry.label, sentence.strip(), source=sentence))
        before = sentence.strip()
    return found


def link_question(label: str, phrase: str, clues: dict[str, str]) -> Question:
    """교사의 말이 메모에 없는 일을 있었던 것처럼 말하는가. 낱말마다 묻지 않고 말 하나에 한 번 묻는다."""
    return Question(LINK, label, phrase, ", ".join(f'"{word}" ← "{clue}"' for word, clue in clues.items()))


def _change_problem(question: Question, answer: str) -> str:
    """무엇이 달라졌는지 댄 답이 맞는가. 이 학생의 모습이면 예전의 부족이 짐작되므로 뺀다."""
    owner = answer.strip(" .'\"")
    # 달라졌다는 말까지의 글에서 찾는다. "좌석 수가 줄고 표시등이 켜짐"의 표시등은 임자가 아니다
    known = bool(re.search(rf"(?<![가-힣]){re.escape(owner)}(?:[이가은는도의을를]|에서|\s|$)", question.words)) if len(letters(owner)) == 1 else bool(owner) and letters(owner) in letters(question.words)
    if not known or _THIS_STUDENT.fullmatch(owner):
        return say("ask_owner", label=question.label, words=question.words)
    if _COUNTER.fullmatch(owner) or is_student_change(question.source, *question.spot) and not other_owner(question.source, owner, question.spot[0]):
        return say("ask_owner", label=question.label, words=question.words)
    return ""


def ask_problems(body: str, questions: list[Question]) -> list[str]:
    """답하지 않았거나 답이 맞지 않는 되묻기."""
    answers = {match[1]: match[2].strip(" .`'\"") for line in body.splitlines() if (match := _ANSWER.match(line.strip()))}
    problems = []
    for question in dict.fromkeys(questions):
        answer = answers.get(question.code, "")
        if question.kind == CHANGE and answer:
            problems.append(_change_problem(question, answer))
        elif question.kind == MEANING and len(letters(answer)) >= LEAST_DEED and letters(answer) in letters(question.source):
            continue
        elif answer != {PEER: SCENE, LINK: SAME, BODY: LESSON}.get(question.kind):
            problems.append(say(TOLD[question.kind], label=question.label, code=question.code, words=question.words, clue=question.clue))
    return [problem for problem in problems if problem]

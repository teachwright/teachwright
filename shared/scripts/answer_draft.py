"""답변 글 파일(`== 칸 이름 ==` 줄로 나눈 글)을 읽는다. 문서 답변과 학생부 답변이 함께 쓴다. 표준 라이브러리만 쓴다.

스킬과 답변 종류마다 쓸 수 있는 칸이 정해져 있다.
"""

from __future__ import annotations

import datetime
import re
from dataclasses import dataclass

from answer_files import Place
from answer_notes import say
from answer_rules import ASK, CHECKS, DEFAULTS, GUIDE, NO_SENTENCE, PROCESS, RENAMED, RESULT, REVISE, heading_of, open_fence
from answer_sources import Source

SECTION = re.compile(r"^==\s*(.+?)\s*==\s*$")
COMMON = ("종류", "책임 안내")
ITEM = re.compile(r"^(?:[-*]|\d+\.)\s+")
REASON_MIN = 8
NOTICE_WORDS = ("이미 냄", "해당 없음")          # "책임 안내" 칸에 쓸 수 있는 말
SAID_SECTIONS = ("요청", "요청 풀이")          # 교사의 요청 문장. 도구가 견주는 데만 쓰고 답변에는 싣지 않는다
DOCUMENT_SECTIONS = {
    RESULT: ("용도", "학년도", "기본값", "질문", "본문", "확인 필요", "자리 아님", "받은 파일", *SAID_SECTIONS),
    ASK: (*SAID_SECTIONS, "용도", "덧붙임", "학년도", "질문", "있으면", "성취기준 후보"),
    GUIDE: ("본문", "확인 필요", "받은 파일", *SAID_SECTIONS),
}
RECORD_SECTIONS = {
    RESULT: ("받은 자료", "문장", "교사의 말", "바꿔 쓴 말", "되묻기 답", "기본값", "근거 표", "뼈대", "뺀 내용", "쓰지 않은 메모", "못 쓴 학생", "더 알릴 것", "확인 필요", "바꾼 이름", "판단", "장기결석 안내"),
    REVISE: ("요청", "문장", "교사의 말", "바꿔 쓴 말", "되묻기 답", "바꾼 곳", "뺀 내용", "쓰지 않은 메모", "확인 필요", "바꾼 이름", "판단"),
    NO_SENTENCE: ("받은 자료", "본문", "확인 필요", "바꾼 이름", "장기결석 안내"),
    ASK: ("자료 요청", "질문"),
    GUIDE: ("본문", "확인 필요"),
}
DOCUMENT_NEEDS = {RESULT: ("본문",), ASK: (), GUIDE: ("본문",)}
RECORD_NEEDS = {RESULT: ("받은 자료", "문장", "근거 표", "확인 필요"), REVISE: ("요청", "문장"), NO_SENTENCE: ("받은 자료", "본문"), ASK: (), GUIDE: ("본문",)}


class DraftError(Exception):
    """답변 글 파일의 꼴이 틀림."""


@dataclass(frozen=True)
class Fact:
    """만든 파일에서 도구가 읽은 수 하나 (answer_file_values, answer_reading.slide_count). kind는 "" (전체) 또는 "선택형"·"서답형"."""
    text: str
    unit: str
    number: float
    kind: str = ""


@dataclass(frozen=True)
class FileFacts:
    """파일 하나에서 읽은 값: 답변에 보일 글, 본문과 견줄 수, 선택형 정답 번호마다의 수."""
    name: str
    shown: str
    facts: tuple[Fact, ...] = ()
    marks: tuple[tuple[str, int], ...] = ()


@dataclass(frozen=True)
class Draft:
    """읽은 입력. names는 교사에게 주는 파일 이름, places는 그 파일에서 찾은 자리."""
    sections: dict[str, str]
    own_name: str
    today: datetime.date
    names: tuple[str, ...] = ()
    places: tuple[Place, ...] = ()
    memo: str | None = None
    old: str | None = None                     # 교사가 이미 쓴 초안 (고침)
    limit: int | None = None
    limit_bytes: int | None = None
    no_limit: bool = False
    facts: tuple[FileFacts, ...] = ()          # 만든 파일에서 도구가 읽은 값 (r56)
    checks: tuple[str, ...] = ()               # 도구가 답변에 붙이는 확인 안내 (서답형 시험지)
    preview: str = ""                          # 도구가 시험지 순서로 만든 문항 미리보기 (문항 출제)

    def get(self, name: str) -> str:
        return self.sections.get(name, "")

    @property
    def later(self) -> bool:
        """책임 안내를 붙이지 않는 답변: 이 대화에서 이미 냈거나, 학생부와 상관없는 개인정보 작업."""
        return self.get("책임 안내").strip() in NOTICE_WORDS


def parse_draft(text: str) -> dict[str, str]:
    sections: dict[str, list[str]] = {}
    current = None
    for line in text.replace("\r\n", "\n").splitlines():
        match = SECTION.match(line)
        if match and match[1] in sections:
            raise DraftError(say("section_twice", name=match[1]))
        if match:
            current = sections.setdefault(match[1], [])
        elif current is not None:
            current.append(line.rstrip())
        elif line.strip():
            raise DraftError(say("outside_section"))
    return {name: "\n".join(lines).strip("\n") for name, lines in sections.items()}


def shape_problems(source: Source, sections: dict[str, str]) -> list[str]:
    table, needs = (RECORD_SECTIONS, RECORD_NEEDS) if source.is_record else (DOCUMENT_SECTIONS, DOCUMENT_NEEDS)
    kind = sections.get("종류", "").strip()
    if kind not in table:
        return [say("kind", kinds=", ".join(table))]
    allowed = (*COMMON, *table[kind])
    problems = [say("unknown_section", kind=kind, name=name, allowed=", ".join(allowed)) for name in sections if name not in allowed]
    if "책임 안내" in sections and sections["책임 안내"].strip() not in NOTICE_WORDS:
        problems.append(say("notice_words"))
    problems += [say("fence") for body in sections.values() if open_fence(body)]
    return problems + [say("empty_section", name=name) for name in needs[kind] if not sections.get(name, "").strip()]


def body_problems(body: str, draft: Draft) -> list[str]:
    """본문 칸: 도구가 붙일 제목과 문구를 쓰지 않고, 작업 설명으로 시작하지 않는다."""
    lines = [line.strip() for line in body.splitlines() if line.strip()]
    titles = [title for title in map(heading_of, lines) if title in (DEFAULTS, CHECKS) or title in RENAMED]
    problems = [say("own_title", title=title) for title in titles]
    problems += [say("own_notice")] if "AI가 만드는 것은 초안입니다" in body else []
    problems += [say("process_body")] if lines and not heading_of(lines[0]) and PROCESS.search(lines[0]) else []
    return problems + ([say("work_file")] if re.search(rf"(?<![\w.\-]){re.escape(draft.own_name)}(?![A-Za-z0-9])", body) else [])


def list_items(body: str, title: str) -> tuple[list[str], list[str]]:
    """목록 칸의 항목들. 들여 쓴 줄은 앞 항목에 붙인다."""
    items, problems = [], []
    for line in filter(str.strip, body.splitlines()):
        if ITEM.match(line):
            items.append(ITEM.sub("", line).strip())
        elif line.strip(" .") == "없음":          # "넣을 것이 없으면 없음이라고 적음"이라는 안내대로 적은 것
            items.append("없음")
        elif items and line.startswith((" ", "\t")):
            items[-1] += "\n  " + line.strip()
        else:
            problems.append(say("list_shape", name=title))
    return items, list(dict.fromkeys(problems))


def bulleted(title: str, items: list[str]) -> list[str]:
    return [f"**{title}**\n" + "\n".join(f"- {item}" for item in items)] if items else []

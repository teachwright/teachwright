"""make_answer.py가 답변에 붙일 승인 문구를 원본에서 읽는다. 표준 라이브러리만 쓴다.

문구를 이 스크립트에 베껴 두지 않는다. 베껴 두면 원본이 바뀌었을 때 서로 달라진다. 질문 문구의 원본은 references/ask-text.md이고,
나머지는 스킬의 SKILL.md와 references 문서다.
찾지 못하면 다른 말로 채우지 않고 SourceError로 멈춘다.
"""

from __future__ import annotations

import datetime
import itertools
import re
from dataclasses import dataclass, field
from functools import cached_property
from pathlib import Path

HERE = Path(__file__).resolve().parent
RECORDS = {"subject-record": "세특", "activity-record": "창체", "behavior-record": "행특"}
SKILLS = ("assessment-items", "rubric", "course-plan", "lesson-plan", "unit-design", "class-slides", "worksheet", *RECORDS)
NOTICE_FIRST = "> AI가 만드는 것은 초안입니다."
YEAR_ASK_MONTHS = (11, 12, 1, 2)
YEAR_BLANK = "○○○○"
ASK_TEXT = "references/ask-text.md"
# 학생부 자료 요청에서 교사가 이미 말했으면 뺄 수 있는 줄: 이름 -> (줄의 첫머리, 남길 낱말). 개인정보 안내는 여기에 넣지 않는다
RECORD_TOLD = {"학년과 과목": ("학년과 과목", ""), "학년": ("학년과 과목", "과목"), "과목": ("학년과 과목", "학년"), "수업 활동": ("수업 활동이나 평가 과제", ""),
               "평가 기준": ("평가 기준", ""), "영역": ("어떤 영역인지 알려 주세요", "")}
TOLD = " 말함"
CLASS_HEADING = "**반 전체에 한 번만 알려 주세요**"
# 도구가 정한 자리에 스스로 붙이는 승인 문구의 첫머리. 문구 자체는 원본에서 읽는다
SECURITY, RATIO, PLAN_FORM = "정기시험 문항은 학교 평가 보안 규정을", "서·논술형 비율이 정해져 있으면", "학교 평가계획서 양식 파일을 올려 주세요."
SLIDE_NOTICES = {".pptx": ("이 파일에는 정답 장과",), ".html": ("이 파일에는 교사 메모와 정답이", "크롬이나 엣지로 여세요.")}
HWP_EXTRA = "한글에서 hwpx로 저장해 다시 올려 주세요"
LEVEL_TABLE = ("references/exam-composition.md", "## 학교급 기본값 표")


class SourceError(Exception):
    """원본에서 승인 문구를 찾지 못함."""


@dataclass(frozen=True)
class Ask:
    """승인된 질문 문구. first 첫 줄, items 번호 항목, tail 항목 뒤의 줄, text 원본 그대로."""
    first: str
    items: tuple[str, ...]
    tail: tuple[str, ...]
    text: str


def _blocks(text: str) -> list[list[str]]:
    """인용 묶음(>)과 코드 묶음(```)의 줄들."""
    found, current, fenced = [], [], False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            if current:
                found.append(current)
            current, fenced = [], not fenced
        elif fenced:
            current.append(line.rstrip())
        elif line.startswith(">"):
            current.append(re.sub(r"^>\s?", "", line).rstrip())
        elif current:
            found.append(current)
            current = []
    return found + ([current] if current else [])


@dataclass(frozen=True)
class Source:
    """스킬 하나의 원본 문서와 거기서 읽은 문구."""
    skill: str
    folder: Path
    shared: Path | None = None
    documents: dict = field(default_factory=dict, compare=False)

    @property
    def is_record(self) -> bool:
        return self.skill in RECORDS

    def read(self, name: str) -> str:
        """SKILL.md나 references/<문서>. 저장소에서는 references가 shared 폴더에 있을 수 있다."""
        if name not in self.documents:
            places = [self.folder / name]
            if self.shared and name.startswith("references/"):
                places.append(self.shared / name.split("/", 1)[1])
            path = next((place for place in places if place.is_file()), None)
            if path is None:
                raise SourceError(f"원본 문서를 찾지 못함: {name}")
            self.documents[name] = path.read_text(encoding="utf-8-sig")
        return self.documents[name]

    @cached_property
    def notice(self) -> str:
        """첫 응답 맨 위의 책임 안내. 없는 스킬은 빈 글."""
        lines = self.read("SKILL.md").splitlines()
        start = next((index for index, line in enumerate(lines) if line.startswith(NOTICE_FIRST)), None)
        if start is None:
            return ""
        end = next((index for index in range(start, len(lines)) if not lines[index].startswith(">")), len(lines))
        return "\n".join(line.rstrip() for line in lines[start:end])

    @cached_property
    def ask(self) -> Ask:
        for lines in _blocks(self.read(ASK_TEXT)):
            numbered = [index for index, line in enumerate(lines) if re.match(r"\d+\. ", line)]
            if self.is_record and lines[0].startswith("학생부 문장을 쓰기 위해"):
                return Ask(lines[0].strip(), (), (), "\n".join(lines).strip())
            if numbered and re.search(r"알려 주세요\.", lines[0]):
                items = tuple(re.sub(r"^\d+\. ", "", lines[index]) for index in numbered)
                tail = tuple(line for line in lines[numbered[-1] + 1:] if line.strip())
                return Ask(lines[0].strip(), items, tail, "\n".join(lines).strip())
        raise SourceError(f"{self.skill}의 ask-text.md에서 질문 문구를 찾지 못함")

    @cached_property
    def other_items(self) -> dict[str, str]:
        """자료를 일부만 받았을 때 바꿔 쓰는 항목: 받은 것의 이름 -> 문구 ('- 교과서를 받았을 때: 문구')."""
        return dict(re.findall(r"^- ([가-힣]{2,10})[을를] 받았을 때: (.+)$", self.read(ASK_TEXT), re.M))

    @cached_property
    def record_parts(self) -> dict[str, str]:
        """학생부: 자료 요청에 더하는 목록. 이름 -> 줄들. 빈 글은 늘 나가는 본 요청이다."""
        parts = {"자료": ""}
        for name in ("여러 학생", "학교급"):
            found = re.search(rf"^## {name}.*\n\n((?:- .+\n?)+)", self.read(ASK_TEXT), re.M)
            parts |= {name: found[1].strip()} if found else {}
        return parts

    @cached_property
    def record_names(self) -> tuple[str, ...]:
        """자료 요청에 쓸 수 있는 이름: 더하는 목록과, "영역 말함"처럼 빼는 줄."""
        return (*self.record_parts, *(name + TOLD for name, (start, _) in RECORD_TOLD.items() if re.search(rf"^(?:\d\. )?{start}", self.ask.text, re.M)))

    def record_request(self, names: list[str]) -> str:
        """자료 요청 문구에서 교사가 이미 말한 줄을 빼고 번호를 다시 매긴 글."""
        told = {name.removesuffix(TOLD) for name in names if name.endswith(TOLD)}
        told |= {"학년과 과목"} if {"학년", "과목"} <= told else set()
        lines = self.ask.text.splitlines()
        for start, keep in (RECORD_TOLD[name] for name in RECORD_TOLD if name in told):
            lines = [line for line in (re.sub(rf"^(\d\. )?{start}.*$", rf"\g<1>{keep}" if keep else "\0", line) for line in lines) if line != "\0"]
        numbers = itertools.count(1)
        lines = [re.sub(r"^\d(?=\. )", lambda _: str(next(numbers)), line) for line in lines]
        text = "\n".join(lines)
        text = text if re.search(r"^\d\. ", text, re.M) else text.replace(CLASS_HEADING, "")
        return re.sub(r"\n{3,}", "\n\n", text)

    @cached_property
    def behavior_list(self) -> str:
        """행특의 자료 요청에 늘 이어서 내는 "요청할 자료". 다른 스킬은 빈 글."""
        if self.skill != "behavior-record":
            return ""
        for lines in _blocks(self.read("references/behavior-record-details.md")):
            if lines[0].startswith("행특은 한 해 동안의"):
                return "\n".join(lines).strip()
        raise SourceError("behavior-record-details.md에서 요청할 자료를 찾지 못함")

    def quoted(self, name: str, start: str) -> str:
        """문서의 큰따옴표 안에서 start로 시작하는 승인 문구."""
        found = re.search(rf'"({re.escape(start)}[^"\n]*)"', self.read(name))
        if not found:
            raise SourceError(f'{name}에서 "{start}…" 문구를 찾지 못함')
        return found.group(1)

    def _quoted_or_empty(self, name: str, start: str) -> str:
        try:
            return self.quoted(name, start)
        except SourceError:
            return ""

    @cached_property
    def asks_year(self) -> bool:
        """11~2월에 학년도를 묻는 스킬인가 (학생부 세 스킬은 묻지 않는다)."""
        return "학년도 질문" in self.read("SKILL.md")

    def year_question(self, today: datetime.date) -> str:
        this_year = today.year if today.month >= 3 else today.year - 1
        question = self.quoted("references/curriculum-transition.md", "이번 학년도(" + YEAR_BLANK)
        return question.replace(YEAR_BLANK, str(this_year), 1).replace(YEAR_BLANK, str(this_year + 1), 1)

    @cached_property
    def range_question(self) -> str:
        """교과서 쪽 범위 질문. 묻지 않는 스킬은 빈 글."""
        return self._quoted_or_empty(ASK_TEXT, "교과서 몇 쪽부터")

    @cached_property
    def end_notice(self) -> str:
        """문장을 낸 학생부 답변의 마지막 한 줄."""
        return self.quoted("SKILL.md", "이 문장은 초안입니다.") if self.is_record else ""

    @cached_property
    def absence(self) -> str:
        """장기결석 안내. 행특에는 없다."""
        return self._quoted_or_empty("SKILL.md", "장기 결석 등으로")

    @cached_property
    def student_work(self) -> str:
        """학생 결과물을 받았을 때의 안내 (세특)."""
        return self._quoted_or_empty("SKILL.md", "학생 글은 무엇을 했는지")

    @cached_property
    def credit_line(self) -> str:
        """성취기준 출처 한 줄."""
        found = re.search(r"^> (출처: 2022 개정 교육과정\(.+)$", self.read("references/curriculum-lookup.md"), re.M)
        if not found:
            raise SourceError("curriculum-lookup.md에서 출처 줄을 찾지 못함")
        return found.group(1).rstrip()

    @cached_property
    def level_table(self) -> str:
        """문항 스킬의 학교급 기본값 표."""
        name, heading = LEVEL_TABLE
        after = self.read(name).partition(heading)[2]
        rows = re.search(r"(?:^\|.*\n?)+", after, re.M)
        if not rows:
            raise SourceError(f"{name}에서 학교급 기본값 표를 찾지 못함")
        return rows.group().strip()

    @property
    def extra_names(self) -> tuple[str, ...]:
        """"덧붙임" 칸에 적을 수 있는 이름. 글만 보고는 알 수 없어 적어야 하는 것은 hwp 안내뿐이다."""
        return ("hwp",) if not self.is_record and HWP_EXTRA in self.read("SKILL.md") else ()

    @cached_property
    def hwp_notice(self) -> str:
        return self.quoted("SKILL.md", HWP_EXTRA).rstrip(".") + "."

    def slide_notices(self, name: str) -> list[str]:
        """교사용 발표 파일 아래에 붙이는 줄. 정답을 뺀 학생용 파일에는 붙이지 않는다."""
        if self.skill != "class-slides" or "학생용" in name:
            return []
        starts = SLIDE_NOTICES.get(Path(name).suffix.lower(), ())
        return [self._line(start) for start in starts[:1]] + [self.quoted("references/visual-design.md", start) for start in starts[1:]]

    def _line(self, start: str) -> str:
        """SKILL.md에서 start부터 줄 끝까지."""
        found = re.search(rf"{re.escape(start)}.*$", self.read("SKILL.md"), re.M)
        if not found:
            raise SourceError(f'SKILL.md에서 "{start}…" 문구를 찾지 못함')
        return found.group().strip()

    @cached_property
    def rubric_line(self) -> str:
        """수행평가 결과 답변의 끝 안내 한 줄."""
        return self.quoted("SKILL.md", "배점과 기본점수는") if self.skill == "rubric" else ""

    def standard_sentence(self, code: str) -> str | None:
        """성취기준 코드의 고시문 문장. 자료에 없으면 None."""
        folders = [self.folder / "references" / "curriculum" / "2022"]
        folders += [self.shared / "curriculum" / "2022"] if self.shared else []
        for path in (path for folder in folders for path in sorted(folder.rglob("*.md"))):
            found = re.search(rf"^\| {re.escape(code)} \| (.+?) \|", path.read_text(encoding="utf-8-sig"), re.M)
            if found:
                return found.group(1).strip()
        return None


def load_source(skill: str) -> Source:
    """묶음 안(스크립트 옆 폴더가 스킬)과 저장소(shared/scripts) 두 곳에서 모두 찾는다."""
    if skill not in SKILLS:
        raise SourceError(f"모르는 스킬 이름입니다. 쓸 수 있는 이름: {', '.join(SKILLS)}")
    bundled = HERE.parent
    if (bundled / "SKILL.md").is_file() and bundled.name in SKILLS and bundled.name != skill:          # 폴더의 문구로 다른 스킬의 질문이 나가지 않게
        raise SourceError(f"이 도구는 {bundled.name} 폴더의 것임. {skill} 스킬은 그 스킬 폴더의 scripts/make_answer.py를 씀: {bundled.parent / skill / 'scripts' / 'make_answer.py'}")
    if (bundled / "SKILL.md").is_file():
        return Source(skill, bundled)
    root = bundled.parent
    folder = root / "skills" / skill
    if not (folder / "SKILL.md").is_file():
        raise SourceError(f"{skill}의 SKILL.md를 찾지 못함")
    return Source(skill, folder, root / "shared")

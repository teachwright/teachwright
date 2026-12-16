"""평가 실행(run_evals.py)이 만든 파일에서 채점자에게 보여 줄 글을 뽑는다 (hwpx, pptx, 글 파일)."""
from __future__ import annotations

import re
import subprocess
import sys
import zipfile
from difflib import SequenceMatcher
from functools import lru_cache
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parent.parent
HWPX_CHECK = ROOT / "shared" / "scripts" / "make_hwpx_check.py"
MAX_FILE_TEXT = 24000  # 교과진도평가계획 본문이 2만 자쯤이라 그보다 짧으면 뒤쪽이 잘려 거짓 실패가 난다
HwpxChecker = Callable[[Path], dict]
MEMO_FIELD = re.compile(r'<hp:fieldBegin\b[^>]*type="MEMO".*?</hp:fieldBegin>', re.S)


CURRICULUM = ROOT / "shared" / "curriculum"
STANDARD_ROW = re.compile(r"^\|\s*\[([^\]]+)\]\s*\|\s*(.+?)\s*\|\s*$", re.M)
STANDARD_QUOTE = re.compile(r"\[(\d{1,2}[가-힣][가-힣A-Za-z0-9ⅠⅡ()]*-\d{2}(?:-\d{2})?)\][*`]*\s*[|:]?\s*(?=[가-힣A-Za-z0-9‘“])([^\[\]\n|\"`]{4,}?다\.)")
STANDARD_CODE = re.compile(r"\[(\d{1,2}[가-힣][가-힣A-Za-z0-9ⅠⅡ()]*-\d{2}(?:-\d{2})?)\]")
STANDARD_RANGE = re.compile(STANDARD_CODE.pattern + r"\s*[~∼～–-]\s*" + STANDARD_CODE.pattern)
MAX_WRONG_STANDARDS = 5
SIMILAR_STANDARD = 0.5      # 이만큼 닮았으면 성취기준을 옮기다 바꾼 문장으로 본다


def _norm_standard(text: str) -> str:
    return re.sub(r"[\s‘’'\"“”*]", "", text.replace("⋅", "·").replace("∙", "·"))


@lru_cache(maxsize=1)
def _standards() -> dict[str, frozenset]:
    """저장소 자료의 성취기준 {코드: 원문들}."""
    found: dict[str, set] = {}
    for path in CURRICULUM.rglob("*.md"):
        for code, text in STANDARD_ROW.findall(path.read_text(encoding="utf-8")):
            found.setdefault(code, set()).add(_norm_standard(text))
    return {code: frozenset(texts) for code, texts in found.items()}


def _quotes_standard(text: str, official: frozenset) -> bool:
    """코드 뒤의 글이 성취기준을 옮긴 문장인가. "[9과11-04]. 교과서 파일이 없어 …" 같은 보통 문장은 견주지 않는다."""
    plain = _norm_standard(text)
    return plain.endswith("수있다.") or any(SequenceMatcher(None, plain, one).ratio() >= SIMILAR_STANDARD for one in official)


def _codes_in_ranges(answer: str, standards: dict) -> set[str]:
    """"[9과11-01]~[9과11-04]"처럼 범위로 적은 성취기준 사이의 코드들. 양 끝만 세어 가운데 코드가 없다고 채점한 일이 있다."""
    inside = set()
    for first, last in STANDARD_RANGE.findall(answer):
        unit = first.rsplit("-", 1)[0]
        if unit == last.rsplit("-", 1)[0]:
            inside |= {code for code in standards if code.rsplit("-", 1)[0] == unit and first <= code <= last}
    return inside


def standard_facts(answer: str) -> str:
    """답변에 적힌 성취기준 코드와 문장을 저장소의 고시 원문과 견준 결과. 채점자는 원문을 볼 수 없어 근거 없음으로
    틀리게 채점한 일이 있다 (2026-12-15 전체 평가 2회차 단원 설계 4번)."""
    standards = _standards()
    codes = sorted(set(STANDARD_CODE.findall(answer)) | _codes_in_ranges(answer, standards))
    if not codes:
        return ""
    quotes = list(dict.fromkeys(STANDARD_QUOTE.findall(answer)))
    good = {code for code, text in quotes if _norm_standard(text) in standards.get(code, ())}
    wrong = [f"[{code}] {text.strip()}" for code, text in quotes
             if code in standards and code not in good and _quotes_standard(text, standards[code])]
    known, unknown = [c for c in codes if c in standards], [c for c in codes if c not in standards]
    lines = [f"2022 개정 자료에 있는 코드: {', '.join(known)}"] if known else []
    lines += [f"2022 개정 자료에 없는 코드: {', '.join(unknown)}"] if unknown else []
    lines += [f"문장이 고시 원문과 글자까지 같은 성취기준: {', '.join(sorted(good))}"] if good else []
    return "\n".join(lines + [f"고시 원문과 다른 문장: {item}" for item in wrong[:MAX_WRONG_STANDARDS]])


def hwpx_text(path: Path) -> str:
    """hwpx(zip) 의 본문 글자만 뽑는다. 글 사이에 끼는 메모는 빼서 겹치지 않게 끝에 모은다."""
    try:
        with zipfile.ZipFile(path) as zf:
            names = sorted(n for n in zf.namelist() if re.search(r"Contents/section\d+\.xml$", n))
            xml = " ".join(zf.read(n).decode("utf-8", "replace") for n in names)
    except (zipfile.BadZipFile, OSError) as exc:
        return f"(hwpx 열기 실패: {exc})"
    memos = [_plain(sub) for field in MEMO_FIELD.findall(xml) for sub in re.findall(r"<hp:subList.*?</hp:subList>", field, re.S)]
    unique = [memo for memo in dict.fromkeys(m.strip() for m in memos) if memo]
    return _plain(MEMO_FIELD.sub("", xml)) + ("\n[메모]\n" + "\n".join(unique) if unique else "")


def _plain(xml: str) -> str:
    return re.sub(r"<[^>]+>", "", re.sub(r"</hp:p>", "\n", xml))


def pptx_text(path: Path) -> str:
    """pptx 의 장마다 화면 글과 발표자 노트를 따로 뽑는다. 화면 글만 학생에게 보인다."""
    try:
        with zipfile.ZipFile(path) as zf:
            names = set(zf.namelist())
            numbers = sorted(int(m.group(1)) for n in names if (m := re.fullmatch(r"ppt/slides/slide(\d+)\.xml", n)))
            return "\n".join(_slide_text(zf, names, number) for number in numbers)
    except (zipfile.BadZipFile, OSError) as exc:
        return f"(pptx 열기 실패: {exc})"


def _slide_text(zf: zipfile.ZipFile, names: set[str], number: int) -> str:
    lines = [f"[{number}장 화면]", _runs(zf.read(f"ppt/slides/slide{number}.xml"))]
    rels = f"ppt/slides/_rels/slide{number}.xml.rels"
    note = re.search(rb"notesSlides/(notesSlide\d+\.xml)", zf.read(rels)) if rels in names else None
    if note:
        lines += [f"[{number}장 발표자 노트]", _runs(zf.read(f"ppt/notesSlides/{note.group(1).decode()}"))]
    return "\n".join(lines)


def _runs(xml: bytes) -> str:
    paragraphs = ("".join(re.findall(r"<a:t>([^<]*)</a:t>", p)) for p in xml.decode("utf-8", "replace").split("</a:p>"))
    return "\n".join(p for p in paragraphs if p.strip())


def check_hwpx(path: Path) -> dict:
    """make_hwpx_check.py 로 구조를 검사한다."""
    try:
        proc = subprocess.run([sys.executable, str(HWPX_CHECK), str(path)], capture_output=True,
                              timeout=90, cwd=ROOT)
    except (subprocess.TimeoutExpired, OSError) as exc:
        return {"ok": False, "message": f"검사 실행 실패: {exc}"}
    message = (proc.stdout + proc.stderr).decode("utf-8", "replace").strip()
    return {"ok": proc.returncode == 0, "message": message[:600]}


def collect_artifacts(workdir: Path, checker: HwpxChecker) -> list[dict]:
    """작업 폴더에 새로 생긴 파일 목록과 hwpx 검사·본문."""
    artifacts = []
    for path in sorted(p for p in workdir.rglob("*") if p.is_file() and not p.name.startswith(".")):
        item = {"name": str(path.relative_to(workdir)), "size": path.stat().st_size}
        if path.suffix.lower() == ".hwpx":
            item["check"] = checker(path)
            item["text"] = hwpx_text(path)[:MAX_FILE_TEXT]
        elif path.suffix.lower() == ".pptx":
            item["text"] = pptx_text(path)[:MAX_FILE_TEXT]
        elif path.suffix.lower() in (".md", ".txt", ".csv", ".json"):
            item["text"] = path.read_text(encoding="utf-8", errors="replace")[:MAX_FILE_TEXT]
        artifacts.append(item)
    return artifacts

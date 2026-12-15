"""평가 실행(run_evals.py)이 만든 파일에서 채점자에게 보여 줄 글을 뽑는다 (hwpx, pptx, 글 파일)."""
from __future__ import annotations

import re
import subprocess
import sys
import zipfile
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parent.parent
HWPX_CHECK = ROOT / "shared" / "scripts" / "make_hwpx_check.py"
MAX_FILE_TEXT = 24000  # 교과진도평가계획 본문이 2만 자쯤이라 그보다 짧으면 뒤쪽이 잘려 거짓 실패가 난다
HwpxChecker = Callable[[Path], dict]
MEMO_FIELD = re.compile(r'<hp:fieldBegin\b[^>]*type="MEMO".*?</hp:fieldBegin>', re.S)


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

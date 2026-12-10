"""HWPX 본문을 문단과 표의 차례 목록으로 펼친다 (표준 라이브러리만 사용).

쓰는 곳: tools/achievement-levels/convert.py 가 NCIC 성취수준 자료(HWP 를 HWPX 로 바꾼 것)를 읽을 때.
받은 파일은 믿을 수 없는 자료이므로 압축을 풀지 않고 zipfile 로 XML 만 읽는다.
"""
from __future__ import annotations

import re
import zipfile
from dataclasses import dataclass
from xml.etree import ElementTree as ET

HP = "{http://www.hancom.co.kr/hwpml/2011/paragraph}"
SECTION_RE = re.compile(r"^Contents/section(\d+)\.xml$")
MAX_SECTION_BYTES = 200 * 1024 * 1024  # 한 구역 XML 이 이보다 크면 비정상 파일로 본다


@dataclass(frozen=True)
class Cell:
    row: int
    col: int
    row_span: int
    col_span: int
    paragraphs: tuple[str, ...]

    @property
    def text(self) -> str:
        """문단을 한 칸 띄어 이은 글. 문단 앞뒤 공백은 지운다."""
        return " ".join(p.strip() for p in self.paragraphs if p.strip())


@dataclass(frozen=True)
class Table:
    rows: int
    cols: int
    cells: tuple[Cell, ...]

    def row(self, index: int) -> list[Cell]:
        return [c for c in self.cells if c.row == index]

    def at(self, row: int, col: int) -> Cell | None:
        """(row, col) 자리를 덮는 칸. 병합된 칸이면 병합의 첫 칸을 돌려준다."""
        for c in self.cells:
            if c.row <= row < c.row + c.row_span and c.col <= col < c.col + c.col_span:
                return c
        return None


@dataclass(frozen=True)
class Paragraph:
    text: str


EQ_OPEN, EQ_CLOSE = "\u27ea", "\u27eb"  # ⟪ ⟫ : 한글 수식 스크립트 원문을 감싸는 표시
# <hp:t> 안의 빈 요소를 글자로 바꾸는 표. 여기 없는 요소(형광펜 표시 등)는 글자가 없다.
INLINE_CHARS = {"tab": " ", "lineBreak": " ", "fwSpace": " ", "nbSpace": " ", "hyphen": "-"}


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _t_text(t: ET.Element) -> str:
    parts = [t.text or ""]
    for sub in t:
        parts.append(INLINE_CHARS.get(_local(sub.tag), ""))
        parts.append(sub.tail or "")
    return "".join(parts)


def _paragraph_text(p: ET.Element) -> str:
    """문단 글(문단 안 표의 글은 빼고). 수식은 스크립트 원문을 ⟪ ⟫ 로 감싸 넣는다."""
    parts: list[str] = []

    def walk(el: ET.Element) -> None:
        for child in el:
            if child.tag == HP + "tbl":
                continue
            if child.tag == HP + "t":
                parts.append(_t_text(child))
            elif child.tag == HP + "equation":
                script = child.find(HP + "script")
                parts.append(EQ_OPEN + (script.text or "").strip() + EQ_CLOSE)
            else:
                walk(child)

    walk(p)
    return "".join(parts)


def _table(tbl: ET.Element) -> Table:
    cells = []
    for tr in tbl.findall(HP + "tr"):
        for tc in tr.findall(HP + "tc"):
            addr = tc.find(HP + "cellAddr")
            span = tc.find(HP + "cellSpan")
            sub = tc.find(HP + "subList")
            paras = tuple(_paragraph_text(p) for p in sub.findall(HP + "p")) if sub is not None else ()
            cells.append(
                Cell(
                    row=int(addr.get("rowAddr", "0")),
                    col=int(addr.get("colAddr", "0")),
                    row_span=int(span.get("rowSpan", "1")) if span is not None else 1,
                    col_span=int(span.get("colSpan", "1")) if span is not None else 1,
                    paragraphs=paras,
                )
            )
    return Table(rows=int(tbl.get("rowCnt", "0")), cols=int(tbl.get("colCnt", "0")), cells=tuple(cells))


def _walk_paragraphs(parent: ET.Element, out: list) -> None:
    """본문 문단을 차례로 보며 문단 글과, 문단 안에 든 표를 순서대로 모은다."""
    for p in parent.findall(HP + "p"):
        text = _paragraph_text(p)
        if text.strip():
            out.append(Paragraph(text))
        for run in p.findall(HP + "run"):
            for tbl in run.findall(HP + "tbl"):
                out.append(_table(tbl))


def section_names(archive: zipfile.ZipFile) -> list[str]:
    names = [n for n in archive.namelist() if SECTION_RE.match(n)]
    return sorted(names, key=lambda n: int(SECTION_RE.match(n).group(1)))


def read_blocks(path: str) -> list:
    """HWPX 파일의 본문 구역을 차례로 읽어 Paragraph 와 Table 의 목록을 돌려준다."""
    blocks: list = []
    with zipfile.ZipFile(path) as archive:
        names = section_names(archive)
        if not names:
            raise ValueError(f"HWPX 본문(Contents/section*.xml)이 없습니다: {path}")
        for name in names:
            if archive.getinfo(name).file_size > MAX_SECTION_BYTES:
                raise ValueError(f"본문 XML 이 너무 큽니다: {name}")
            root = ET.fromstring(archive.read(name))
            _walk_paragraphs(root, blocks)
    return blocks

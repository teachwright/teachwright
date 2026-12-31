"""make_answer.py가 받는 파일에서 글을 읽는다. 표준 라이브러리만 쓴다.

읽지 못했거나 글이 하나도 없으면 '자리 없음'으로 넘기지 않고 FileError로 멈춘다 (종료 코드 2).
"""

from __future__ import annotations

import re
import zipfile
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree

# 확장자 -> 글이 든 안쪽 파일
PARTS = {".hwpx": r"Contents/section\d+\.xml", ".pptx": r"ppt/(?:slides|notesSlides)/[^/]+\.xml",
         ".xlsx": r"xl/sharedStrings\.xml|xl/worksheets/[^/]+\.xml"}
PAGES, TEXTS = (".html", ".htm"), (".txt", ".md")
UNREADABLE = (".pdf", ".docx", ".hwp")          # 만들어 줄 수는 있지만 이 도구가 글을 읽지 못하는 꼴
MAX_PART = 200_000_000                          # 안쪽 파일 하나의 크기 한도 (바이트)
LINE_BREAKS, SPACES = ("lineBreak", "br"), ("tab", "nbSpace", "fwSpace")
INLINE = frozenset("a abbr b bdi bdo cite code data dfn em font i ins kbd label mark q rp rt ruby s samp small span strike strong sub sup time tt u var wbr".split())
SHOWN_ATTRIBUTES = ("placeholder", "value")     # 입력 칸에 보이는 글
_CELLS = ("td", "th")

ROW_NAME = 12                                    # 이보다 긴 첫 칸은 줄 이름이 아니라 내용이다
CHECK_WORD = re.compile(r"확인 ?필요")


class FileError(Exception):
    """파일을 읽지 못함."""


def decode(data: bytes) -> str:
    """윈도 메모장이 저장하는 네 가지 꼴(UTF-8, UTF-16 두 가지, cp949)을 읽는다."""
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return data.decode("utf-16")
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp949")


def read_text_file(path: Path, role: str) -> str:
    """답변 글이나 메모 파일. 파일 이름에 개인정보가 있을 수 있어 이름 대신 하는 일(role)로 알린다."""
    try:
        return decode(path.read_bytes())
    except UnicodeError as error:
        raise FileError(f"{role}의 글자를 읽을 수 없음. UTF-8로 다시 저장함") from error
    except FileNotFoundError as error:
        raise FileError(f"{role}이 없음. 경로를 확인함") from error
    except OSError as error:
        raise FileError(f"{role}을 열 수 없음 ({type(error).__name__})") from error


def _local(tag: object) -> str:
    return tag.rsplit("}", 1)[-1] if isinstance(tag, str) else ""


def _run_text(node: ElementTree.Element) -> str:
    """글 묶음 안의 글. 줄바꿈과 빈칸 표시를 글자로 바꾼다."""
    parts = [node.text or ""]
    for child in node:
        name = _local(child.tag)
        parts += ["\n" if name in LINE_BREAKS else " " if name in SPACES else _run_text(child), child.tail or ""]
    return "".join(parts)


def _own_text(node: ElementTree.Element) -> str:
    """문단 안의 글. 안쪽 표와 글상자의 글은 그 문단에서 따로 읽는다."""
    parts = []
    for child in node:
        name = _local(child.tag)
        if name in ("tbl", "p"):
            continue
        parts.append("\n" if name in LINE_BREAKS else _run_text(child) if name == "t" else _own_text(child))
    return "".join(parts)


def _lines(text: str) -> list[str]:
    """줄마다 빈칸을 하나로 줄인 글. 빈 줄은 뺀다."""
    return [line for line in (re.sub(r"\s+", " ", part).strip() for part in text.split("\n")) if line]


def _cell_text(cell: ElementTree.Element) -> str:
    return " ".join(line for p in cell.iter() if _local(p.tag) == "p" for line in _lines(_own_text(p)))


def _column(cell: ElementTree.Element, order: int) -> int:
    """칸의 열 번호. 위에서 내려온 합친 칸이 있으면 줄 안의 차례와 다르다."""
    found = next((int(node.get("colAddr", order)) for node in cell if _local(node.tag) == "cellAddr"), order)
    return found


def _width(cell: ElementTree.Element) -> int:
    """가로로 합친 칸 수."""
    return next((int(node.get("colSpan", 1)) for node in cell if _local(node.tag) == "cellSpan"), 1)


def _xml_units(root: ElementTree.Element) -> list[tuple[str, str]]:
    """(이름표, 글) 목록. 표 칸이면 같은 줄 왼쪽 칸의 글이 이름표다. 머리행이 있는 표는 첫 칸의 글과 열 이름이 이름표다."""
    units = []

    def headed(table: ElementTree.Element) -> bool:
        """머리행이 있는 표를 읽고 참. 열 이름이 없으면 왼쪽 칸이 이름표인 표다."""
        rows = [[tc for tc in row if _local(tc.tag) == "tc"] for row in table if _local(row.tag) == "tr"]
        if len(rows) < 2 or len(rows[0]) < 2 or not all(tc.get("header") == "1" for tc in rows[0]):
            return False
        names = {_column(tc, n) + more: _cell_text(tc) for n, tc in enumerate(rows[0]) for more in range(_width(tc))}
        first = ""
        for tc in rows[0]:
            walk(tc, "")
        for row in rows[1:]:
            for n, tc in enumerate(row):
                column = _column(tc, n)
                if column == 0:
                    first = _cell_text(tc)
                    walk(tc, names.get(0, ""))
                else:
                    near = first if len(first) <= ROW_NAME and not CHECK_WORD.search(first) else ""
                    walk(tc, " ".join(filter(None, (near, names.get(column, "")))))
        return True

    def walk(node: ElementTree.Element, label: str) -> None:
        left = ""
        for child in node:
            name = _local(child.tag)
            if name == "tbl" and headed(child):
                continue
            if name == "p":
                units.extend((label, line) for line in _lines(_own_text(child)))
                walk(child, label)
            elif name == "tc":
                walk(child, left)
                left = _cell_text(child)
            else:
                walk(child, label)

    walk(root, "")
    return units


def _zip_units(path: Path, wanted: str) -> list[tuple[str, str]]:
    units = []
    with zipfile.ZipFile(path) as archive:
        names = sorted(name for name in archive.namelist() if re.fullmatch(wanted, name))
        if not names:
            raise FileError(f"{path.name}: {path.suffix} 파일의 본문이 없음. 파일을 다시 만듦")
        for name in names:
            if archive.getinfo(name).file_size > MAX_PART:
                raise FileError(f"{path.name}: 본문이 너무 커서 읽지 않음")
            root = ElementTree.fromstring(archive.read(name))
            if path.suffix.lower() == ".xlsx":
                units += [("", line) for node in root.iter() if _local(node.tag) in ("si", "is") for line in _lines(_run_text(node))]
            else:
                units += _xml_units(root)
    return units


class _Page(HTMLParser):
    """html에서 (이름표, 글). 글자 꾸밈 태그는 글을 나누지 않고, 표 칸의 이름표는 같은 줄 왼쪽 칸의 글이다."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.units: list[tuple[str, str]] = []
        self.parts: list[str] = []
        self.rows: list[list[list[str]]] = []       # 열린 줄마다 [왼쪽 칸의 글, 지금 칸의 글]
        self.hidden = ""
        self.scripts: list[str] = []

    def _flush(self) -> None:
        text = re.sub(r"\s+", " ", "".join(self.parts)).strip()
        self.parts = []
        if text:
            self.units.append((" ".join(self.rows[-1][0]) if self.rows else "", text))
            if self.rows:
                self.rows[-1][1].append(text)

    def _next_cell(self) -> None:
        if self.rows and self.rows[-1][1]:
            self.rows[-1] = [self.rows[-1][1], []]

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in ("script", "style"):
            self.hidden = tag
        if tag not in INLINE:
            self._flush()
        if tag == "tr":
            self.rows.append([[], []])
        elif tag in _CELLS:
            self._next_cell()
        self.units += [("", text) for name, value in attrs if name in SHOWN_ATTRIBUTES and value for text in _lines(value)]

    def handle_endtag(self, tag: str) -> None:
        if tag == self.hidden:
            self.hidden = ""
        if tag not in INLINE:
            self._flush()
        if tag in _CELLS:
            self._next_cell()
        elif tag == "tr" and self.rows:
            self.rows.pop()

    def handle_data(self, data: str) -> None:
        if not self.hidden:
            self.parts.append(data)
        elif self.hidden == "script":
            self.scripts.append(data)

    def close(self) -> None:
        super().close()
        self._flush()


def _page(text: str) -> _Page:
    page = _Page()
    page.feed(text)
    page.close()
    return page


def script_text(path: Path) -> str:
    """html 안의 스크립트. 화면에 그리는 글은 열어 보아야 알 수 있어 알림에만 쓴다."""
    return "\n".join(_page(decode(path.read_bytes())).scripts).strip()


def read_units(path: Path) -> list[tuple[str, str]]:
    """파일의 글을 (이름표, 글)로 읽는다. 읽지 못하면 까닭이 무엇이든 FileError다."""
    kind = path.suffix.lower()
    if kind not in (*PARTS, *PAGES, *TEXTS, *UNREADABLE):
        raise FileError(f"{path.name}: 받을 수 있는 파일은 {', '.join((*PARTS, *PAGES, *TEXTS, *UNREADABLE))}임")
    try:
        if kind in UNREADABLE:
            if not path.stat().st_size:
                raise FileError(f"{path.name}: 빈 파일임. 다시 만듦")
            return []
        if kind in PARTS:
            units = _zip_units(path, PARTS[kind])
        else:
            text = decode(path.read_bytes())
            units = _page(text).units if kind in PAGES else [("", line) for line in _lines(text.replace("\r", "\n"))]
    except FileError:
        raise
    except Exception as error:      # 깨진 압축, 암호, 모르는 압축 방식·글자 꼴, 너무 깊은 xml 등. 하나라도 놓치면 종료 코드가 1이 된다
        raise FileError(f"{path.name}: 파일을 열 수 없음 ({type(error).__name__})") from error
    if not units and not (kind in PAGES and script_text(path)):
        raise FileError(f"{path.name}: 파일에 글이 하나도 없음. 다시 만듦")
    return units


def slide_count(path: Path) -> int | None:
    """pptx의 슬라이드 수: presentation.xml의 슬라이드 목록(sldIdLst)에 든 sldId 수. 읽지 못하면 None (r56, 수업 PPT의 "도구가 파일에서 확인한 값")."""
    if path.suffix.lower() != ".pptx" or not path.is_file():
        return None
    try:
        with zipfile.ZipFile(path) as archive:
            root = ElementTree.fromstring(archive.read("ppt/presentation.xml"))
    except (KeyError, zipfile.BadZipFile, ElementTree.ParseError, OSError, ValueError):
        return None
    lists = [node for node in root.iter() if _local(node.tag) == "sldIdLst"]
    return sum(_local(node.tag) == "sldId" for node in lists[0]) if len(lists) == 1 else None

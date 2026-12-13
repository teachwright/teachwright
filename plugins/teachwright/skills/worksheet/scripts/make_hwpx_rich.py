"""학습지 편집기 서식을 한글 파일로 낮추는 생성 중 연결(make_worksheet_render.worksheet_renderer 안에서만 켬).

make_hwpx.py 를 고치지 않고 생성하는 동안만 바꿔 끼운다(make_worksheet_render.py 와 같은 방식).
- 글 속 표지(make_worksheet_fmt.py) → 글 조각마다 글자 모양(색·형광펜 음영·크기·글씨체·기울임·밑줄·취소선)
- 문단 표지 → 문단 모양(정렬·줄 간격·왼쪽 여백). 글자 모양·문단 모양은 쓰면서 필요할 때 번호를 받아 header 끝에 붙는다
- 그림 표지 → 글자처럼 취급하는 그림(BinData), 맨 바깥 그림 표는 그림 문단 하나로
- 표 셀 꾸밈(make_worksheet_table.finalize) → 디자인 꾸밈 위에 덮기
- 글꼴(사용자 결정 2): 디자인 글꼴·사용자 글씨체를 앱이 깔아 주는 글꼴 이름으로, 대체 글꼴(substFont)을 함께 적는다
새 키도 앱 글꼴도 없는 문서는 아무것도 바꿔 끼우지 않는다(옛 기록 회귀 0).
"""

from __future__ import annotations

import json
import re
from contextlib import ExitStack, contextmanager
from dataclasses import replace
from functools import lru_cache
from pathlib import Path

import make_worksheet_fmt as fmt
import make_worksheet_image as images
import make_worksheet_table as tables
from make_hwpx_text import as_text

PARA_MARK = re.compile(r"<!--wsp:(\d+):(\d+)-->")
SAFE_FACE = re.compile(r"[0-9A-Za-z가-힣 ]{1,60}")
DEFAULT_SUB = "맑은 고딕"
SCRIPT_XML = {"sup": "<hh:supscript/>", "sub": "<hh:subscript/>"}   # 편집기 2차 꼬리표 sup · sub
IMAGE_TYPES = {"png": "image/png", "jpg": "image/jpg"}


class _Lazy(dict):
    """모르는 이름을 찾으면 그 자리에서 번호를 만들어 주는 글자·문단 모양 사전."""

    def __init__(self, base: dict, make):
        super().__init__(base)
        self._make = make

    def __missing__(self, key):
        made = self._make(key)
        if made is None:
            raise KeyError(key)
        self[key] = made
        return made


TEMPLATES = Path(__file__).resolve().parent.parent / "assets" / "templates"      # 스킬 안 디자인 사전(없어도 동작)
DESIGN_ID, PART_ID = re.compile(r"d\d{3}"), re.compile(r"I\d{2}")


@lru_cache(maxsize=64)
def _dictionary(kind: str, key: str) -> dict:
    """지금 사전의 글꼴 값(designs/<id>.json fonts, d4/parts/I.json items[id].hwp). 못 읽으면 빈 값."""
    try:
        if kind == "d3":
            return json.loads((TEMPLATES / "designs" / f"{key}.json").read_text(encoding="utf-8-sig")).get("fonts") or {}
        items = json.loads((TEMPLATES / "d4" / "parts" / "I.json").read_text(encoding="utf-8-sig")).get("items") or {}
        return (items.get(key) or {}).get("hwp") or {}
    except (OSError, ValueError, AttributeError):
        return {}


def app_faces(spec: dict) -> dict:
    """디자인 글꼴 자리 → (앱 글꼴 이름, 대체 글꼴). 사용자 결정 2: 화면과 같은 앱 글꼴을 한글 파일에도 쓴다.

    값은 지금 사전에서 디자인 번호로 찾는다(designs/<id>.json fonts.{title,body}.app, d4/parts/I.json 의 hwp.{title,body}.app).
    그래서 옛 기록도 화면과 같은 글꼴이 되고, 사전에서 app 을 지우면 그 디자인은 한글 기본 글꼴로 돌아간다.
    사전을 못 읽으면 기록에 든 값(d3 fonts, d4 part_values.I)을 본다."""
    found = {}
    d3 = spec.get("design3") if isinstance(spec.get("design3"), dict) else {}
    d4 = spec.get("design4") if isinstance(spec.get("design4"), dict) else {}
    sources = []
    if d3:
        key = str(d3.get("id") or "")
        sources.append(("d3", (_dictionary("d3", key) if DESIGN_ID.fullmatch(key) else {}) or d3.get("fonts") or {}))
    if d4:
        key = str((d4.get("parts") or {}).get("I") or "")
        part = (d4.get("part_values") or {}).get("I")
        part = part.get("hwp") if isinstance(part, dict) and isinstance(part.get("hwp"), dict) else part
        sources.append(("d4", (_dictionary("d4", key) if PART_ID.fullmatch(key) else {}) or part or {}))
    for prefix, source in sources:
        for role in ("title", "body"):
            value = source.get(role) if isinstance(source, dict) else None
            face = value.get("app") if isinstance(value, dict) else None
            if isinstance(face, str) and SAFE_FACE.fullmatch(face):
                sub = value.get("app_sub")
                found[f"{prefix}_{role}"] = (face, sub if isinstance(sub, str) and SAFE_FACE.fullmatch(sub) else DEFAULT_SUB)
    return found


@contextmanager
def rich_renderer(renderer, design, spec):
    found = spec.get("ws_fmt") or {}
    apps = app_faces(spec)
    if not (found or apps or tables.has_rich(spec.get("blocks"))):
        yield
        return
    with ExitStack() as stack:
        _Context(renderer, design, found, apps).install(stack)
        yield


class _Context:
    def __init__(self, renderer, design, found: dict, apps: dict):
        self.r, self.d = renderer, design
        self.tags, self.paras = found.get("tags") or [], found.get("paras") or []
        self.pictures = found.get("images") or []
        self.apps = apps
        table = fmt.font_table()
        self.user_fonts = {f"wf:{name}": table[name] for name in fmt.used_fonts(found)}
        self.subst = {face: sub for face, sub in apps.values()}
        self.subst.update({font["face"]: font["sub"] for font in self.user_fonts.values()
                           if font["group"] == "app" and SAFE_FACE.fullmatch(font["sub"])})
        self.font_ids: dict = {}
        self.next_char = self.next_para = 0
        self.chars: list[str] = []
        self.para_xml: list[str] = []
        self.binaries: list[tuple[str, bytes, str]] = []
        self._derived: dict = {}

    # ------------------------------------------------------------ 바꿔 끼우기
    def install(self, stack: ExitStack) -> None:
        r = self.r
        saved = {name: getattr(r, name) for name in ("EXTRA_FACES", "_add_font", "prepare_header", "_design_char_pr",
                                                      "SectionWriter", "build_hwpx", "_write_package",
                                                      "BOLD_OF", "UNDERLINE_OF")}
        stack.callback(lambda: [setattr(r, name, value) for name, value in saved.items()])
        faces = dict(r.EXTRA_FACES)
        faces.update({key: face for key, (face, _) in self.apps.items() if key in faces})
        faces.update({key: font["face"] for key, font in self.user_fonts.items() if SAFE_FACE.fullmatch(font["face"])})
        r.EXTRA_FACES = faces
        r.BOLD_OF, r.UNDERLINE_OF = dict(r.BOLD_OF), dict(r.UNDERLINE_OF)
        r._add_font = self._font_wrapper(saved["_add_font"])
        r.prepare_header = self._header_wrapper(saved["prepare_header"])
        r._design_char_pr = self._char_wrapper(saved["_design_char_pr"])
        r.SectionWriter = self._writer(saved["SectionWriter"])
        r.build_hwpx = lambda spec, path, *args, **kwargs: saved["build_hwpx"](tables.finalize(spec), path, *args, **kwargs)
        r._write_package = self._package_wrapper(saved["_write_package"])
        tables.install_diagonals(stack, r, self.d)      # 편집기 2차: 셀 대각선(slash · backSlash)

    def _font_wrapper(self, original):
        def add_font(header):
            header, ids = original(header)
            self.font_ids = ids
            for face, sub in self.subst.items():
                header = re.sub(rf'(<hh:font id="\d+" face="{re.escape(face)}" type="TTF" isEmbedded="0">)(?!<hh:substFont)',
                                rf'\1<hh:substFont face="{sub}" type="TTF" isEmbedded="0" binaryItemIDRef=""/>', header)
            return header, ids
        return add_font

    def _header_wrapper(self, original):
        def prepare(header, spec=None):
            header, styles = original(header, spec)
            self.next_char = self.r._next_id(header, "charPr")
            self.next_para = self.r._next_id(header, "paraPr")
            return header, replace(styles, char=_Lazy(styles.char, self._make_char), para=_Lazy(styles.para, self._make_para))
        return prepare

    def _char_wrapper(self, original):
        design = self.d

        def char_xml(char_id, key, font_ids):
            xml = original(char_id, key, font_ids)
            look = design.char_look(key)
            if look.italic:
                xml = re.sub(r"(<hh:bold/>)?(<hh:underline )", r"<hh:italic/>\1\2", xml, count=1)
            if look.user:
                xml = re.sub(r'(<hh:underline type="[A-Z]+" shape="[A-Z]+" )color="#[0-9A-Fa-f]{6}"', rf'\1color="{look.color}"', xml)
            if look.strike:
                xml = re.sub(r'<hh:strikeout shape="NONE" color="#[0-9A-Fa-f]{6}"/>',
                             f'<hh:strikeout shape="SOLID" color="{look.color}"/>', xml)
            script = SCRIPT_XML.get(design._split_key(key)[1].get("vs")) if isinstance(key, str) else None
            if script:                                   # 편집기 2차: 위·아래 첨자(글자 모양 맨 끝 요소)
                xml = xml.replace("</hh:charPr>", script + "</hh:charPr>", 1)
            return xml
        return char_xml

    def _package_wrapper(self, original):
        def write(path, order, entries):
            order, entries = list(order), dict(entries)
            header = entries["Contents/header.xml"].decode("utf-8")
            if self.chars:
                header = self.r._append_items(header, "charProperties", self.chars)
            if self.para_xml:
                header = self.r._append_items(header, "paraProperties", self.para_xml)
            entries["Contents/header.xml"] = header.encode("utf-8")
            manifest = entries["Contents/content.hpf"].decode("utf-8")
            for binary, data, kind in self.binaries:
                name = f"BinData/{binary}.{kind}"
                entries[name] = data
                order.append(name)
                manifest = manifest.replace("</opf:manifest>", f'<opf:item id="{binary}" href="{name}" '
                                            f'media-type="{IMAGE_TYPES[kind]}" isEmbeded="1"/></opf:manifest>', 1)
            entries["Contents/content.hpf"] = fmt.strip_marks(manifest).encode("utf-8")
            preview = entries.get("Preview/PrvText.txt")
            if isinstance(preview, bytes):
                entries["Preview/PrvText.txt"] = fmt.strip_marks(preview.decode("utf-8")).encode("utf-8")
            original(path, order, entries)
        return write

    # ------------------------------------------------------------ 글자·문단 모양 번호
    def _make_char(self, key):
        if not isinstance(key, str) or not key.startswith("design:"):
            return None
        char_id, self.next_char = self.next_char, self.next_char + 1
        self.chars.append(self.r._design_char_pr(char_id, key, self.font_ids))
        return char_id

    def _make_para(self, key):
        style = self._para_style(key) if isinstance(key, str) and "|" in key else None
        if style is None:
            return None
        para_id, self.next_para = self.next_para, self.next_para + 1
        self.para_xml.append(self.r._para_pr(para_id, style))
        return para_id

    def _para_style(self, key: str):
        if key.startswith("wsimg|"):
            return (key.split("|")[1].upper(), 100, images.GAP_UNIT, images.GAP_UNIT, 0, False)
        base, marker, size = key.rsplit("|", 2)
        values = self.paras[int(marker[3:])] if marker.startswith("fmt") and int(marker[3:]) < len(self.paras) else {}
        name, _, spacing = base.partition("@")
        style = list(self.r.PARA_STYLES.get(name) or self.r.PARA_STYLES["body"])
        if spacing:
            style[1] = int(spacing)
        if values.get("al"):
            style[0] = values["al"].upper()
        if values.get("lh"):
            style[1] = values["lh"]
        if values.get("ml"):
            style[4] = style[4] + values["ml"] * int(size)       # 글자 크기 pt × ml (1pt = 100 HWPUNIT)
        if values.get("sb"):
            style[2] = style[2] + round(values["sb"] * 100)       # 편집기 2차: 문단 위 간격 pt 를 디자인 간격에 더함
        if values.get("sa"):
            style[3] = style[3] + round(values["sa"] * 100)       # 문단 아래 간격
        return tuple(style)

    def _base_look(self, char: str):
        """글자 모양 이름 → (CharLook, 표시색, 남길 덧붙임)."""
        if char in self.r.CHAR_STYLES:
            height, bold, underline = self.r.CHAR_STYLES[char]
            return self.d.CharLook(height, bold, underline, "#000000"), None, {}
        parts, extras = self.d._split_key(char)
        keep = {name: extras[name] for name in ("shadow", "wavy") if name in extras}
        return self.d.char_look(char), (parts[4] if len(parts) == 5 else None), keep

    def derive(self, char: str, values: dict) -> str:
        """바탕 글자 모양에 서식 값을 덮은 글자 디자인 이름. 굵게·밑줄 짝도 함께 등록한다."""
        cache = (char, tuple(sorted(values.items())))
        if cache in self._derived:
            return self._derived[cache]
        look, mark, keep = self._base_look(char)
        font = f"wf:{values['f']}" if values.get("f") and f"wf:{values['f']}" in self.r.EXTRA_FACES else look.font

        def key(bold, underline):
            made = self.d.look_key(f"{(round(values['z'] * 100) if values.get('z') else look.height) / 100:g}",
                                   values.get("c") or look.color, bold, mark, font, underline,
                                   values.get("h") or look.shade, look.ratio, values.get("k", look.spacing), look.font_space,
                                   italic=look.italic or bool(values.get("i")), strike=look.strike or bool(values.get("s")),
                                   user=True)
            script = {"vs": "sup"} if values.get("sup") else {"vs": "sub"} if values.get("sub") else {}
            return made + "".join(f"|{name}={value}" for name, value in {**keep, **script}.items())
        underline = look.underline or bool(values.get("u"))
        made = key(look.bold, underline)
        self.r.BOLD_OF[made] = key(True, underline)
        self.r.UNDERLINE_OF[made] = key(True, True)
        self._derived[cache] = made
        return made

    def size_of(self, char: str, values: dict) -> int:
        if values.get("z"):
            return round(values["z"] * 100)
        return self._base_look(char)[0].height

    # ------------------------------------------------------------ 쓰는 이
    def _writer(self, base):
        context = self

        class RichWriter(base):
            def runs(self, text, char="body", blank_fill=None):
                text = as_text(text)
                if not fmt.has_marks(text):
                    return super().runs(text, char, blank_fill)
                para, pieces = fmt.split_marks(text, context.paras)   # 2차: 여러 줄 문단 간격 합치기
                common = {k: v for k, v in (context.paras[para] if para is not None and para < len(context.paras) else {}).items()
                          if k in ("c", "z", "f")}
                out = [f"<!--wsp:{para}:{context.size_of(char, common)}-->"] if para is not None else []
                written = False
                for piece, tag in pieces:
                    values = {**common, **(context.tags[tag] if tag is not None and tag < len(context.tags) else {})}
                    style = context.derive(char, values) if values else char
                    for chunk in fmt.split_images(piece):
                        out.append(self._picture_run(chunk, style) if isinstance(chunk, int)
                                   else super().runs(chunk, style, blank_fill))
                        written = True
                if not written:
                    out.append(super().runs("", char, blank_fill))
                return "".join(out)

            def paragraph(self, runs, para="body", in_cell=False):
                found = PARA_MARK.search(runs)
                if found:
                    runs = PARA_MARK.sub("", runs)
                    para = f"{para}|fmt{found.group(1)}|{found.group(2)}"
                return super().paragraph(runs, para, in_cell)

            def _table_block(self, block):
                index = block.get("ws_image")
                if isinstance(index, int) and not isinstance(index, bool):
                    picture = context.pictures[index] if index < len(context.pictures) else {}
                    return self.paragraph(self._picture_run(index, "body"), f"wsimg|{picture.get('al', 'center')}")
                return super()._table_block(block)

            def _picture_run(self, index: int, style: str) -> str:
                picture = context.pictures[index] if 0 <= index < len(context.pictures) else {}
                found = images.read_image(picture.get("file")) if picture.get("found") else None
                if not found:
                    alt = picture.get("alt") or ""
                    self.warnings.append(f"확인: 그림 파일을 찾지 못해 '{images.MISSING_TEXT}' 글로 넣었어요"
                                         + (f" (그림 설명: {alt[:30]})" if alt else ""))
                    return super().runs(images.MISSING_TEXT, style)
                room = self._room if self._room is not None else self.table_width + 2 * context.r.TABLE_OUT_MARGIN
                width, height = images.picture_size(found, room, picture.get("w", 100))
                binary = f"wsimg{len(context.binaries) + 1}"
                context.binaries.append((binary, found[0], found[1]))
                from make_worksheet_design3 import picture_xml
                xml = picture_xml(binary, next(self._table_ids), width, height, found[2])
                return f'<hp:run charPrIDRef="{self.styles.char["body"]}">{xml}<hp:t/></hp:run>'

        return RichWriter

"""원격 MCP의 hwpx 생성기(JS)가 쓸 서식 원본을 파이썬 생성기에서 뽑는다.

글자·문단 모양, 표 테두리, 쪽 설정은 shared/scripts/make_hwpx.py 가 유일한 원본이다.
이 스크립트는 그 생성기로 기본 문서(1단, 보통 여백, 세로 A4)의 header.xml 과 쪽 설정을 만들어
packages/mcp-remote/src/hwpx/template.json 으로 적는다. JS 쪽은 본문(section0.xml)만 만든다.

사용법:
    python tools/export_hwpx_template.py          # template.json 을 다시 쓴다
    python tools/export_hwpx_template.py --check  # 원본과 다르면 1 로 끝난다 (시험이 부른다)
"""

from __future__ import annotations

import base64
import json
import re
import sys
import zipfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "shared" / "scripts"
OUT = ROOT / "packages" / "mcp-remote" / "src" / "hwpx" / "template.json"
# JS 생성기가 쓰는 이름만 내보낸다 (원본 이름 그대로)
CHAR_NAMES = ("body", "bold", "body_ul", "title", "h1", "h2", "cell", "cell_bold", "spacer")
PARA_NAMES = ("body", "left", "center", "right", "body_keep", "left_keep", "center_keep", "right_keep", "title", "heading", "item", "item_num1", "item_num2",
              "spacer", "cell", "cell_center", "cell_right")


def export() -> dict:
    sys.path.insert(0, str(SCRIPTS))
    import make_hwpx as mh  # noqa: PLC0415  (shared/scripts 를 경로에 넣은 뒤에 불러온다)
    from make_hwpx_layout import _layout_options  # noqa: PLC0415

    with zipfile.ZipFile(mh.SKELETON) as archive:
        order = [info.filename for info in archive.infolist()]
        raw = {name: archive.read(name) for name in order}
    header, styles = mh.prepare_header(raw["Contents/header.xml"].decode("utf-8"), {})
    section = raw["Contents/section0.xml"].decode("utf-8")
    layout = _layout_options({})
    opening = re.match(r"(.*?<hs:sec [^>]*>)", section, re.S)
    if opening is None:
        raise ValueError(mh.SKELETON_SECTION_ERROR)
    raw["Contents/header.xml"] = header.encode("utf-8")
    entries = {}
    for name in order:
        if name in ("mimetype", "Contents/section0.xml", "Preview/PrvText.txt"):
            continue
        if name == "Contents/content.hpf":      # 제목·날짜를 JS 가 채운다
            entries[name] = {"text": raw[name].decode("utf-8")}
            continue
        entries[name] = _deflated(raw[name])
    return {
        "note": "tools/export_hwpx_template.py 가 make_hwpx.py 에서 만든 파일. 손으로 고치지 말 것. deflated 는 raw deflate 를 base64 로 담은 것.",
        "order": order,
        "entries": entries,
        "sectionOpening": opening.group(1),
        "sectionRun": mh._section_run(section, layout.margin, layout.orientation, layout.page),
        "bodyWidth": layout.page_width - 2 * layout.margin,
        "char": {name: styles.char[name] for name in CHAR_NAMES},
        "para": {name: styles.para[name] for name in PARA_NAMES},
        "border": styles.border,
        "headerBorder": styles.header_border,
        "numbers": {
            "rowHeight": mh.ROW_HEIGHT, "answerLineHeight": mh.ANSWER_LINE_HEIGHT,
            "cellMarginX": mh.CELL_MARGIN_X, "cellMarginY": mh.CELL_MARGIN_Y,
            "tableOutMargin": mh.TABLE_OUT_MARGIN, "tableOutMarginV": mh.TABLE_OUT_MARGIN_V,
            "inlineTableMaxHeight": mh.INLINE_TABLE_MAX_HEIGHT, "previewLimit": mh.PREVIEW_LIMIT,
        },
        "mimetype": mh.MIMETYPE.decode("ascii") if isinstance(mh.MIMETYPE, bytes) else mh.MIMETYPE,
    }


def _deflated(data: bytes) -> dict:
    """바뀌지 않는 항목은 미리 줄여 둔다 (Worker 가 요청마다 압축하지 않게: 무료 요금제 CPU 10ms)."""
    packer = zlib.compressobj(9, zlib.DEFLATED, -15)
    body = packer.compress(data) + packer.flush()
    return {"deflated": base64.b64encode(body).decode("ascii"), "crc": zlib.crc32(data), "size": len(data)}


def render() -> str:
    return json.dumps(export(), ensure_ascii=False, indent=1) + "\n"


def comparable(text: str) -> dict:
    """비교용: 미리 줄인 항목을 풀어 원래 바이트로 바꾼다.

    같은 내용이라도 zlib 판(파이썬 빌드·운영체제)에 따라 줄인 바이트가 조금 다를 수 있어서,
    template.json 이 맞는지는 풀어낸 내용·CRC·크기로 본다.
    """
    data = json.loads(text)
    for name, entry in data.get("entries", {}).items():
        if "deflated" in entry:
            raw = zlib.decompress(base64.b64decode(entry["deflated"]), -15)
            if zlib.crc32(raw) != entry["crc"] or len(raw) != entry["size"]:
                raise ValueError(f"{name}: 풀어낸 내용의 CRC·크기가 적힌 값과 다릅니다")
            data["entries"][name] = {"raw": base64.b64encode(raw).decode("ascii"), "crc": entry["crc"], "size": entry["size"]}
    return data


def up_to_date() -> bool:
    return OUT.exists() and comparable(OUT.read_text(encoding="utf-8")) == comparable(render())


def main(argv: list[str]) -> int:
    text = render()
    if "--check" in argv:
        same = up_to_date()
        print("hwpx 서식 원본이 make_hwpx.py 와 같습니다." if same
              else "hwpx 서식 원본이 make_hwpx.py 와 다릅니다. python tools/export_hwpx_template.py 를 실행하세요.")
        return 0 if same else 1
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_bytes(text.encode("utf-8"))
    print(f"썼습니다: {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

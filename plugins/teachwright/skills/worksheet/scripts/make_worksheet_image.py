"""학습지 그림 부품 image(계약 4절)를 한글 파일로: 글자처럼 취급하는 그림 문단(treatAsChar). 표준 라이브러리만 쓴다.

자료 { "kind": "image", "src": "wsimg/….png", "src_file": "<서버가 붙인 절대 경로>", "w": 62, "al": "center",
       "alt": "그림 설명", "credit": "출처" }
- 폭 = 본문 폭(칸 안이면 칸 안쪽 폭) × w%, 높이는 그림 비율대로. 파일은 BinData 로 넣는다(png·jpg, webp 는 png 로 바꿔 넣음)
- 파일이 없거나 읽지 못하면 '그림을 찾지 못했어요' 글 한 줄과 '확인:' 경고
- credit 이 있으면 그림 아래 작은 글
명세에서는 그림 하나를 칸 하나짜리 표(ws_image)로 두고 칸 글에 그림 표지 글자 하나를 넣는다. 생성기의 쪽 어림이
그림 높이를 세게 하려는 것이고, 두 단(columns) 안에서도 표지가 칸 글로 남는다. 한글 파일을 쓸 때(make_hwpx_rich.py)
맨 바깥 그림 표는 그림 문단 하나로, 칸 안의 표지는 칸 안 그림으로 바뀐다. 그림 값은 build_spec 동안 모아 명세에 붙인다.
"""

from __future__ import annotations

import contextvars
import io
import struct
from contextlib import contextmanager
from pathlib import Path

from make_worksheet_fmt import IMAGE_BASE, MAX_IMAGES

MISSING_TEXT = "그림을 찾지 못했어요"
ALIGNS = ("left", "center", "right")
MAX_BYTES = 8 * 1024 * 1024
BODY_PX = 680                     # 본문 폭 어림(A4 좌우 15mm 여백 = 180mm, 96dpi). 실제 폭은 쓸 때 다시 잰다
UNIT_PER_PX = 75                  # HWPUNIT / px (96dpi)
GAP_UNIT = 283                    # 그림 문단 위아래 1mm


def _number(value, low: float, high: float, default: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return default
    return min(high, max(low, float(value)))


def read_image(path) -> tuple[bytes, str, tuple[int, int]] | None:
    """그림 파일 → (바이트, 확장자 png|jpg, (너비, 높이) px). 못 읽으면 None."""
    try:
        file = Path(str(path))
        if not file.is_file() or file.stat().st_size > MAX_BYTES:
            return None
        data = file.read_bytes()
    except (OSError, ValueError):
        return None
    if data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) >= 24:
        return data, "png", struct.unpack(">II", data[16:24])
    if data[:2] == b"\xff\xd8":
        size = _jpeg_size(data)
        return (data, "jpg", size) if size else None
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return _webp_as_png(data)
    return None


def _jpeg_size(data: bytes) -> tuple[int, int] | None:
    position = 2
    while position + 9 < len(data):
        if data[position] != 0xFF:
            return None
        marker = data[position + 1]
        length = struct.unpack(">H", data[position + 2:position + 4])[0]
        if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
            height, width = struct.unpack(">HH", data[position + 5:position + 9])
            return (width, height) if width and height else None
        position += 2 + length
    return None


def _webp_as_png(data: bytes):
    """한글이 webp 를 받지 못할 수 있어 png 로 바꾼다(PIL 이 있을 때만)."""
    try:
        from PIL import Image
        with Image.open(io.BytesIO(data)) as picture:
            out = io.BytesIO()
            picture.save(out, format="PNG")
            return out.getvalue(), "png", picture.size
    except Exception:      # PIL 이 없거나 그림이 깨짐 → 못 찾은 그림과 같게
        return None


_FOUND: contextvars.ContextVar = contextvars.ContextVar("ws_images", default=None)


@contextmanager
def collecting():
    """build_spec 동안 그림 값을 모은다. with 안에서 목록을 돌려준다."""
    images: list = []
    token = _FOUND.set(images)
    try:
        yield images
    finally:
        _FOUND.reset(token)


def image_blocks(part: dict, look=None) -> list[dict]:
    """image 부품 → [그림 표(ws_image), (출처 글)]."""
    width = _number(part.get("w"), 10, 100, 100)
    align = part.get("al") if part.get("al") in ALIGNS else "center"
    found = read_image(part.get("src_file")) if part.get("src_file") else None
    size = found[2] if found else None
    height_px = round(BODY_PX * width / 100 * size[1] / size[0]) if size else 24
    image = {"file": str(part.get("src_file") or ""), "w": width, "al": align,
             "alt": str(part.get("alt") or ""), "found": bool(found)}
    images = _FOUND.get()
    if images is None or len(images) >= MAX_IMAGES:
        raise ValueError("그림 부품이 너무 많거나 그림 값을 모으는 중이 아님")
    images.append(image)
    mark = chr(IMAGE_BASE + len(images) - 1)
    blocks = [{"type": "table", "widths": [100], "border": "none", "gap": "small", "keep_together": True,
               "ws_image": len(images) - 1,
               "rows": [[{"text": mark, "edges": "none", "align": align, "pad_px": [0, 0, 0, 0],
                          "height_px": min(1000, max(8, height_px))}]]}]
    credit = part.get("credit")
    if isinstance(credit, str) and credit.strip():
        blocks.append({"type": "paragraph", "text": credit.strip(), "size": "small", "align": align})
    return blocks


def cell_mark(img, cell_px: float) -> tuple[str, float]:
    """표 셀 그림(편집기 2차, 셀 키 img: {src, w, src_file}) → (그림 표지 글자, 어림 높이 px). 틀리면 ("", 0).

    표지는 셀 글 앞에 넣는다. 한글 파일을 쓸 때 칸 안 그림(글자처럼 취급)으로 바뀌고 폭은 칸 안쪽 폭 × w%."""
    if not isinstance(img, dict) or not isinstance(img.get("src"), str):
        return "", 0
    images = _FOUND.get()
    if images is None or len(images) >= MAX_IMAGES:
        return "", 0
    width = _number(img.get("w"), 10, 100, 60)
    found = read_image(img.get("src_file")) if img.get("src_file") else None
    images.append({"file": str(img.get("src_file") or ""), "w": width, "al": "left", "alt": "", "found": bool(found)})
    size = found[2] if found else None
    height = cell_px * width / 100 * size[1] / size[0] if size else 20
    return chr(IMAGE_BASE + len(images) - 1), min(1000.0, max(8.0, height))


def picture_size(found, room: int, percent: float) -> tuple[int, int]:
    """그림 크기 HWPUNIT: 폭 = room × percent%, 높이는 비율대로."""
    width = max(UNIT_PER_PX, round(room * percent / 100))
    original = found[2]
    return width, max(UNIT_PER_PX, round(width * original[1] / original[0]))

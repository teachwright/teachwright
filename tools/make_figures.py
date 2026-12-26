"""문제지 대화 장면(dialogue)의 인물 그림을 OpenMoji 선 그림에서 만든다 (개발용, PyMuPDF와 Pillow 필요).

결과: shared/scripts/fill_exam_figure_<이름>.png. 사용권과 바꾼 내용은 fill_exam_figure_LICENSE.txt에 있다.
배포 묶음에는 PNG와 사용권 글만 들어가고 이 스크립트는 들어가지 않는다.

    python tools/make_figures.py OpenMoji의_black_svg_폴더
"""

from __future__ import annotations

import sys
from pathlib import Path

import pymupdf
from PIL import Image

OUT = Path(__file__).resolve().parent.parent / "shared" / "scripts"
SIZE = (300, 330)
SOURCES = {"student_m1": "1F466", "student_m2": "1F468", "student_f1": "1F467", "student_f2": "1F469",
           "teacher_f": "1F9D1-200D-1F3EB", "teacher_m": "1F9D1-200D-1F3EB", "elder_m": "1F474", "elder_f": "1F475"}


def draw(source: Path) -> Image.Image:
    """그림의 빈 가장자리를 잘라 내고 흰 바탕 가운데에 놓는다."""
    page = pymupdf.open(source)[0]
    zoom = 1200 / page.rect.width
    pixels = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom))
    image = Image.frombytes("RGB", (pixels.width, pixels.height), pixels.samples).convert("L")
    image = image.crop(image.point(lambda value: 255 - value).getbbox())
    scale = min((SIZE[0] - 10) / image.width, (SIZE[1] - 10) / image.height)
    image = image.resize((round(image.width * scale), round(image.height * scale)), Image.LANCZOS)
    paper = Image.new("L", SIZE, 255)
    paper.paste(image, ((SIZE[0] - image.width) // 2, SIZE[1] - image.height - 5))
    return paper


def main() -> None:
    folder = Path(sys.argv[1])
    for name, code in SOURCES.items():
        draw(folder / f"{code}.svg").save(OUT / f"fill_exam_figure_{name}.png", optimize=True)


if __name__ == "__main__":
    main()

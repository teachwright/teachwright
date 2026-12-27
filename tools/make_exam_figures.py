"""시험지 그림 원본 폴더 → 출제 스킬의 그림 묶음 skills/assessment-items/assets/exam-figures.pack (개발용, Pillow 필요).

    python tools/make_exam_figures.py <그림 폴더> <이름 목록.json>

그림 폴더는 <묶음>/<이름>.png 꼴이고, 이름 목록은 {묶음: {"이름": {그림: 한글 이름}, "낱개": {원본: ["그림=한글 이름"]}}} 꼴이다.
묶음은 zip 형식이고 확장자만 .pack이다(claude.ai는 스킬 안의 .zip을 받지 않는다). 같은 입력이면 같은 바이트가 나온다.

그림마다 바깥 여백을 자르고, 반투명한 가장자리를 없애고(인쇄가 거칠어지지 않게), 세로 560화소 안으로 줄인다.
index.json에는 크기, 한글 이름, 인물이 보는 쪽(look), 머리 자리(head: 가로 가운데와 머리 끝, 0~1)를 적는다. 여럿이 앉은 장면은 heads에 사람마다 적는다.
"""

from __future__ import annotations

import io
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

from make_worksheet_packs import write_pack

TARGET = Path(__file__).resolve().parents[1] / "skills" / "assessment-items" / "assets" / "exam-figures.pack"
GROUPS = ("students", "teachers", "people", "kings_old", "kings_joseon", "folk", "props", "lab", "scenes")
THINGS = ("props", "lab")
SCENES = "scenes"               # 배경과 여럿이 앉은 장면. 단 너비를 채우므로 크게 둔다
LONG_SIDE, SCENE_SIDE = 560, 1000
BACK_FADE = 0.75                # 배경은 앞의 인물보다 옅게
OPAQUE = 110                    # 이 값보다 진한 화소만 남긴다
HEAD_SHARE = 0.2                # 이 너비를 넘는 첫 줄이 머리다 (든 손은 이보다 좁다)
CORNER_PX, LINE_PX, LINE_GRAY = 160, 9, 51
TAIL_PX = (200, 200)
# 그림에서 본 방향. 적지 않은 인물은 오른쪽을 본다
LEFT = frozenset("""
boy_left boyA_summer_listen boyB_listen boyB_raise boyB_sit boyB_summer_talk boyC_listen boyD_talk
girl_left girlA_summer_listen girlB_listen girlB_raise girlB_sit girlB_summer_talk girlC_talk girlD_listen
hostB_listen speakerA_talk teacherA_explain teacherA_talk teacherB_talk teacherD_explain
teacherE_explain teacherE_listen teacherE_talk teacherH_explain teacherH_listen teacherH_talk
teacherJ_explain teacherJ_listen teacherJ_talk teacherL_explain speakerC_talk citizenB_talk citizenC_talk guideA_talk researcherB_talk
goguryeo_official_stand goguryeo_official_talk farmerA_left
""".split())
FRONT = frozenset("girl_front hostA_talk teacherC_explain teacherC_talk teacherD_talk reporterB_talk".split())


def clean(path: Path, side: int = LONG_SIDE) -> Image.Image:
    image = Image.open(path).convert("RGBA")
    image = image.crop(image.getchannel("A").getbbox())
    scale = min(1.0, side / max(image.size))
    image = image.resize((max(1, round(image.width * scale)), max(1, round(image.height * scale))), Image.LANCZOS)
    paper = Image.new("RGBA", image.size, (255, 255, 255, 255))
    gray = Image.alpha_composite(paper, image).convert("L").point(lambda v: 255 if v > 247 else v // 8 * 8)
    shown = image.getchannel("A").point(lambda v: 255 if v > OPAQUE else 0)
    return Image.merge("LA", (gray, shown)).crop(shown.getbbox())


def backdrop(path: Path) -> Image.Image:
    """배경은 흰 종이에 옅게 얹어 속이 비치지 않는 그림으로 만든다. 맨 뒤에 놓는다."""
    image = Image.open(path).convert("RGBA")
    image = image.crop(image.getchannel("A").getbbox())
    image = image.resize((SCENE_SIDE, round(image.height * SCENE_SIDE / image.width)), Image.LANCZOS)
    paper = Image.new("RGBA", image.size, (255, 255, 255, 255))
    gray = Image.alpha_composite(paper, image).convert("L").point(lambda v: round(255 - (255 - v) * BACK_FADE) // 8 * 8 + 7)
    return gray


def heads_of(image: Image.Image) -> list[list[float]]:
    """한 줄로 앉은 세 사람의 머리 자리. 그림을 셋으로 나누어 저마다 찾는다."""
    third, made = image.width / 3, []
    for place in range(3):
        part = image.crop((round(place * third), 0, round((place + 1) * third), image.height))
        x, y = head_of(part.crop(part.getchannel("A").getbbox()))
        left, top, right, low = part.getchannel("A").getbbox()
        made.append([round((place * third + left + x * (right - left)) / image.width, 3), round((top + y * (low - top)) / image.height, 3)])
    return made


def head_of(image: Image.Image) -> list[float]:
    """머리의 (가로 가운데, 위 끝). 위에서부터 줄마다 가장 긴 불투명 구간을 보고, 머리만큼 넓어지는 곳을 찾는다."""
    alpha, width = image.getchannel("A"), image.width
    pixels = alpha.load()

    def widest(y: int) -> tuple[int, int]:
        best, start = (0, 0), None
        for x in range(width + 1):
            solid = x < width and pixels[x, y] > 0
            if solid and start is None:
                start = x
            elif not solid and start is not None:
                best, start = max(best, (x - start, start)), None
        return best

    for y in range(image.height):
        size, left = widest(y)
        if size >= HEAD_SHARE * width:
            middle = left + size // 2
            top = y
            while top and pixels[middle, top - 1]:
                top -= 1
            low = min(image.height - 1, y + round(0.06 * image.height))
            size, left = widest(low)
            return [round((left + size / 2) / width, 3), round(top / image.height, 3)]
    return [0.5, 0.0]


def corner(number: int) -> Image.Image:
    """말풍선의 둥근 모서리 (0 왼위, 1 오른위, 2 왼아래, 3 오른아래)."""
    image = Image.new("L", (CORNER_PX, CORNER_PX), 255)
    ImageDraw.Draw(image).ellipse((3, 3, 2 * CORNER_PX, 2 * CORNER_PX), outline=LINE_GRAY, width=LINE_PX)
    image = image.transpose(Image.FLIP_LEFT_RIGHT) if number % 2 else image
    return image.transpose(Image.FLIP_TOP_BOTTOM) if number > 1 else image


def side_tail() -> Image.Image:
    """왼쪽 인물을 가리키는 옆 꼬리. 오른쪽 끝이 말풍선에 붙는다."""
    width, height = TAIL_PX
    image = Image.new("L", TAIL_PX, 255)
    draw = ImageDraw.Draw(image)
    for y in (LINE_PX // 2, height - LINE_PX // 2 - 1):
        draw.line((LINE_PX, height // 2, width, y), fill=LINE_GRAY, width=LINE_PX)
    return image


def png(image: Image.Image) -> bytes:
    out = io.BytesIO()
    image.save(out, "PNG", optimize=True)
    return out.getvalue()


def korean_names(listing: dict) -> dict[str, str]:
    names: dict[str, str] = {}
    for one in listing.values():
        names.update(one.get("이름", {}))
        names.update(item.split("=", 1) for items in one.get("낱개", {}).values() for item in items)
    return names


def members_of(folder: Path, listing: dict) -> dict[str, bytes]:
    names, index, members = korean_names(listing), {}, {}
    for group in GROUPS:
        for path in sorted((folder / group).glob("*.png")):
            key = path.stem
            if key in index or key not in names:
                raise ValueError(f"이름이 겹치거나 한글 이름이 없는 그림: {group}/{key}")
            together = key.startswith("discuss")
            image = clean(path, SCENE_SIDE if together else LONG_SIDE) if group != SCENES or together else backdrop(path)
            entry = {"group": group, "name": names[key], "size": list(image.size)}
            if together:
                entry = {**entry, "heads": heads_of(image)}
            elif group not in (*THINGS, SCENES):
                look = "left" if key in LEFT else "front" if key in FRONT else "right"
                entry = {**entry, "look": look, "head": head_of(image)}
            index[key] = entry
            members[f"{key}.png"] = png(image)
    unknown = (LEFT | FRONT) - set(index)
    if unknown:
        raise ValueError(f"보는 쪽을 적었지만 그림이 없음: {', '.join(sorted(unknown))}")
    members.update({f"bubble/corner{n}.png": png(corner(n)) for n in range(4)})
    members["bubble/tail.png"] = png(side_tail())
    members["index.json"] = json.dumps(index, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return members


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__, file=sys.stderr)
        return 2
    folder, listing = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text(encoding="utf-8-sig"))
    members = members_of(folder, listing)
    print(f"그림 {len(members) - 6}장, {write_pack(TARGET, members):,}바이트")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""학습지 그림 원본 폴더 → 그림 묶음(.pack, zip 형식). 같은 입력이면 같은 바이트가 나온다(시간·순서 고정). 표준 라이브러리만 쓴다.

    python tools/make_worksheet_packs.py <그림 원본 폴더>

그림 원본 폴더(학습지 그림을 그려 둔 작업 폴더)의 모양:
  server/ws-templates/d4/      index.json · packs.json · fit.json · parts/A~I.json · bg/g*.png
  server/ws-templates/scenes/  sc-*.png (이름이 -base 로 끝나는 것은 뺀다)
  server/ws-templates/art/     pack.json · tags.json
  public/ws-art/               *.png
  public/ws-d4/thumbs/         g*.webp

만드는 묶음:
  skills/worksheet/assets/packs/d4.pack · scenes.pack · mascot.pack      (모든 배포물)
  extras/worksheet-packs/art.pack · d4-thumbs.pack                      (플러그인·agent-skills 배포물만, tools/build.py)
묶음을 다시 만든 뒤에는 `python tools/make_d4_frame_table.py` 로 디자인 × 틀 맞춤 표도 다시 만든다.
"""
from __future__ import annotations

import argparse
import json
import sys
import zipfile
from pathlib import Path

ZIP_DATE_TIME = (1980, 1, 1, 0, 0, 0)
ZIP_FILE_ATTR = 0o644 << 16
ZIP_CREATE_SYSTEM_UNIX = 3
STORED_SUFFIXES = (".png", ".webp")          # 이미 눌린 그림은 다시 누르지 않는다
AXES = "ABCDEFGHI"
# 작은 마스코트 묶음에 넣는 그림: 컬러 디자인(d001~d012)의 마스코트 + 4세대 디자인 H 부품이 쓰는 그림
SMALL_ART = ("bear-peek", "book", "cat-peek", "chick", "crayon-box", "dog-peek", "globe-kid", "kid-circuit",
             "kid-drafting", "kid-magnifier", "kid-reading", "kid-thinking-math", "rabbit-peek", "ruler-kid",
             "ruler-triangle", "seonbi-kid", "sparkle")


def compact_json(path: Path) -> bytes:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def write_pack(target: Path, members: dict[str, Path | bytes]) -> int:
    """members = {묶음 안 이름: 파일 경로 또는 내용}. 쓴 파일 크기를 돌려준다."""
    target.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(target, "w") as archive:
        for name in sorted(members):
            value = members[name]
            info = zipfile.ZipInfo(name, ZIP_DATE_TIME)
            info.compress_type = zipfile.ZIP_STORED if name.endswith(STORED_SUFFIXES) else zipfile.ZIP_DEFLATED
            info.external_attr = ZIP_FILE_ATTR
            info.create_system = ZIP_CREATE_SYSTEM_UNIX
            archive.writestr(info, value if isinstance(value, bytes) else value.read_bytes())
    return target.stat().st_size


def d4_members(templates: Path) -> dict[str, Path | bytes]:
    folder = templates / "d4"
    members: dict[str, Path | bytes] = {name: compact_json(folder / name) for name in ("index.json", "packs.json", "fit.json")}
    members.update({f"parts/{axis}.json": compact_json(folder / "parts" / f"{axis}.json") for axis in AXES})
    members.update({f"bg/{path.name}": path for path in sorted((folder / "bg").glob("g*.png"))})
    return members


def scene_members(templates: Path) -> dict[str, Path | bytes]:
    return {path.name: path for path in sorted((templates / "scenes").glob("sc-*.png")) if not path.stem.endswith("-base")}


def art_members(templates: Path, art: Path, only: tuple[str, ...] | None = None) -> dict[str, Path | bytes]:
    """그림 묶음. only 를 주면 그 그림만 담고 pack.json 도 그만큼만 남긴다."""
    pack = json.loads((templates / "art" / "pack.json").read_text(encoding="utf-8-sig"))
    if only is None:
        members: dict[str, Path | bytes] = {path.name: path for path in sorted(art.glob("*.png"))}
        members["pack.json"] = compact_json(templates / "art" / "pack.json")
        members["tags.json"] = compact_json(templates / "art" / "tags.json")
        return members
    items = [item for item in pack["items"] if item["id"] in only and (art / item["file"]).is_file()]
    missing = sorted(set(only) - {item["id"] for item in items})
    if missing:
        raise ValueError(f"그림 원본에 없는 마스코트: {', '.join(missing)}")
    members = {item["file"]: art / item["file"] for item in items}
    members["pack.json"] = json.dumps({"version": pack.get("version", 1), "items": items}, ensure_ascii=False,
                                      separators=(",", ":")).encode("utf-8")
    return members


def make_packs(source: Path, root: Path) -> list[tuple[str, int, int]]:
    """묶음을 모두 만들고 [(저장소 안 경로, 파일 수, 바이트)]를 돌려준다."""
    templates, public = source / "server" / "ws-templates", source / "public"
    skill, extras = "skills/worksheet/assets/packs", "extras/worksheet-packs"
    plan = {
        f"{skill}/d4.pack": d4_members(templates),
        f"{skill}/scenes.pack": scene_members(templates),
        f"{skill}/mascot.pack": art_members(templates, public / "ws-art", SMALL_ART),
        f"{extras}/art.pack": art_members(templates, public / "ws-art"),
        f"{extras}/d4-thumbs.pack": {p.name: p for p in sorted((public / "ws-d4" / "thumbs").glob("g*.webp"))},
    }
    empty = [name for name, members in plan.items() if not members]
    if empty:
        raise ValueError(f"담을 파일이 없는 묶음: {', '.join(empty)}")
    return [(name, len(members), write_pack(root / name, members)) for name, members in plan.items()]


def main(argv: list[str] | None = None, root: Path | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="학습지 그림 원본 폴더에서 그림 묶음(.pack)을 만든다.")
    parser.add_argument("source", help="그림 원본 폴더(server/ws-templates 와 public 이 든 폴더)")
    args = parser.parse_args(argv)
    source = Path(args.source)
    if not (source / "server" / "ws-templates" / "d4" / "index.json").is_file():
        sys.stderr.write(f"오류: 그림 원본 폴더가 아닙니다(server/ws-templates/d4/index.json 없음): {source}\n")
        return 1
    try:
        made = make_packs(source, root or Path(__file__).resolve().parent.parent)
    except (OSError, ValueError, KeyError) as error:
        sys.stderr.write(f"오류: 묶음을 만들지 못했습니다 ({type(error).__name__}: {error})\n")
        return 1
    for name, count, size in made:
        sys.stdout.write(f"{name}: 파일 {count}개, {size / 1048576:.2f}MB\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

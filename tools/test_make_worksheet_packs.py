"""그림 묶음 만들기(make_worksheet_packs.py)와 디자인 × 틀 맞춤 표(make_d4_frame_table.py) 시험."""
from __future__ import annotations

import json
import zipfile
from pathlib import Path

import make_d4_frame_table as table_tool
import make_worksheet_packs as packs

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 16


def _source(base: Path) -> Path:
    """그림 원본 폴더 흉내: 디자인 사전, 장면 둘(하나는 -base), 그림 열일곱 + 하나, 미리보기 하나."""
    templates, public = base / "server" / "ws-templates", base / "public"
    for name in ("index.json", "packs.json", "fit.json"):
        (templates / "d4").mkdir(parents=True, exist_ok=True)
        (templates / "d4" / name).write_text('{ "rows": [] }', encoding="utf-8")
    for folder in ("d4/parts", "d4/bg", "scenes", "art"):
        (templates / folder).mkdir(parents=True, exist_ok=True)
    for axis in packs.AXES:
        (templates / "d4" / "parts" / f"{axis}.json").write_text('{"items": []}', encoding="utf-8")
    (templates / "d4" / "bg" / "g0001.png").write_bytes(PNG)
    (templates / "scenes" / "sc-a.png").write_bytes(PNG)
    (templates / "scenes" / "sc-a-base.png").write_bytes(PNG)
    ids = [*packs.SMALL_ART, "extra-object"]
    items = [{"id": i, "file": f"{i}.png", "kind": "mascot"} for i in ids]
    (templates / "art" / "pack.json").write_text(json.dumps({"version": 1, "items": items}), encoding="utf-8")
    (templates / "art" / "tags.json").write_text("{}", encoding="utf-8")
    (public / "ws-art").mkdir(parents=True)
    (public / "ws-d4" / "thumbs").mkdir(parents=True)
    for i in ids:
        (public / "ws-art" / f"{i}.png").write_bytes(PNG)
    (public / "ws-d4" / "thumbs" / "g0001.webp").write_bytes(b"RIFF")
    return base


def _names(path: Path) -> set[str]:
    with zipfile.ZipFile(path) as archive:
        return set(archive.namelist())


def test_packs_are_made_from_a_source_folder_and_are_byte_stable(tmp_path, capsys):
    source, root = _source(tmp_path / "src"), tmp_path / "repo"
    assert packs.main([str(source)], root) == 0
    skill, extras = root / "skills/worksheet/assets/packs", root / "extras/worksheet-packs"
    assert {"index.json", "parts/A.json", "bg/g0001.png"} <= _names(skill / "d4.pack")
    assert _names(skill / "scenes.pack") == {"sc-a.png"}                       # -base 그림은 뺀다
    small = _names(skill / "mascot.pack")
    assert "extra-object.png" not in small and len(small) == len(packs.SMALL_ART) + 1
    assert "extra-object.png" in _names(extras / "art.pack") and _names(extras / "d4-thumbs.pack") == {"g0001.webp"}
    assert not (extras / "scenes-svg.pack").exists()
    first = {path.name: path.read_bytes() for path in [*skill.iterdir(), *extras.iterdir()]}
    assert packs.main([str(source)], root) == 0
    assert first == {path.name: path.read_bytes() for path in [*skill.iterdir(), *extras.iterdir()]}
    assert "d4.pack: 파일 13개" in capsys.readouterr().out


def test_wrong_source_folder_and_missing_mascot_are_reported(tmp_path, capsys):
    assert packs.main([str(tmp_path / "nowhere")], tmp_path / "repo") == 1
    assert "그림 원본 폴더가 아닙니다" in capsys.readouterr().err
    source = _source(tmp_path / "src")
    (source / "public" / "ws-art" / "book.png").unlink()
    assert packs.main([str(source)], tmp_path / "repo") == 1
    assert "book" in capsys.readouterr().err


def test_frame_table_tool_agrees_with_the_stored_table_for_a_sample():
    import convert_frame_core
    import frame_assets
    import frame_design4
    stored = frame_design4._frame_table()
    frame_id = "f10"
    info = frame_assets.frame(frame_id)
    base, _ = convert_frame_core.convert(info["layout"], table_tool.samples.content_of(frame_id, False, "g"), None)
    column = stored["frames"].index(frame_id)
    for design_id in sorted(stored["rows"])[::40]:
        assert table_tool.grade(design_id, frame_id, base, info["pages"]) == stored["rows"][design_id][column]

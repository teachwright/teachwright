"""컬러 디자인(d001~d012) → theme 시험."""
from __future__ import annotations

import json
from pathlib import Path
import zipfile

import pytest

import convert_frame
import asset_packs
import frame_assets
import frame_design
import make_worksheet
from test_convert_frame import _write, content_of

DESIGN_IDS = [d["id"] for d in frame_design.designs()]


def test_twelve_designs_have_scene_pictures_and_parts():
    assert DESIGN_IDS == [f"d{n:03d}" for n in range(1, 13)]
    for design_id in DESIGN_IDS:
        info = frame_design.design_info(design_id)
        assert set(info["tokens"]) == set(frame_design.TOKEN_KEYS)
        assert set(info["part_values"]) == set(frame_design.PART_KINDS)
        assert info["scene"]["png"] in asset_packs.names("scenes")
        assert info["fonts"]["title"]["hwp"] and info["fonts"]["body"]["hwp"]
    with pytest.raises(frame_assets.AssetError):
        frame_design.design_info("d999")


def test_dense_frames_shrink_the_scene_margin_and_f22_drops_round_boxes():
    loose = frame_design.design_theme("d001", "f01")["design"]
    dense = frame_design.design_theme("d001", "f24")["design"]
    tight = frame_design.design_theme("d001", "f22")["design"]
    assert "fit" not in loose and dense["fit"] == "dense" and tight["fit"] == "dense2"
    assert all(dense["scene"]["safe"][side] <= loose["scene"]["safe"][side] for side in frame_design.SIDES)
    assert dense["scene"]["safe"]["left"] == min(loose["scene"]["safe"]["left"], 64)
    assert loose["hwp"]["round_box"] and dense["hwp"]["round_box"] and not tight["hwp"]["round_box"]
    assert frame_design.design_info("d001")["hwp"]["round_box"]          # 묶음 자료는 바뀌지 않는다


def test_deco_switches_and_denied_frame():
    on = frame_design.design_theme("d001", "f01")
    off = frame_design.design_theme("d001", "f01", {"scene": False, "mascot": False})
    assert on["deco"] == {"scene": True, "mascot": True, "sticker": True} and "png_file" in on["design"]["scene"]
    assert off["deco"]["scene"] is False and "png_file" not in off["design"]["scene"]
    assert Path(on["design"]["scene"]["png_file"]).is_file()
    assert Path(on["design"]["art_dir"], "pack.json").is_file() and "art_dir" not in off["design"]
    with pytest.raises(ValueError, match="쓸 수 없습니다"):
        frame_design.design_theme("d001", "f04")
    with pytest.raises(ValueError, match="함께 쓸 수 없습니다"):
        convert_frame.convert("f01", content_of("f01"), "v1", "d001")


def pictures(path) -> list[str]:
    with zipfile.ZipFile(path) as archive:
        return [name for name in archive.namelist() if name.startswith("BinData/")]


@pytest.mark.parametrize("design_id", DESIGN_IDS)
def test_every_design_builds_a_file_with_its_scene_picture(design_id, tmp_path):
    frame_id = "f24"
    doc, _ = convert_frame.convert(frame_id, content_of(frame_id), design_id=design_id)
    assert doc["theme"]["design"]["id"] == design_id
    source = _write(tmp_path / "in.json", doc)
    for flags in ([], ["--teacher"]):
        out = tmp_path / f"{design_id}-{len(flags)}.hwpx"
        make_worksheet.main([str(source), str(out), *flags])
        assert any(name.endswith(".png") for name in pictures(out))
    plain, _ = convert_frame.convert(frame_id, content_of(frame_id), design_id=design_id, deco={"scene": False, "mascot": False})
    out = tmp_path / "plain.hwpx"
    make_worksheet.main([str(_write(tmp_path / "plain.json", plain)), str(out)])
    assert pictures(out) == []


def test_mascot_pack_covers_every_design_mascot_and_a_given_folder_wins(tmp_path):
    pack = asset_packs.read_json("mascot", "pack.json")
    wanted = {m for design_id in DESIGN_IDS for m in frame_design.design_info(design_id)["mascots"]}
    assert wanted <= {item["id"] for item in pack["items"]}
    assert all(item["file"] in asset_packs.names("mascot") for item in pack["items"])
    theme = frame_design.design_theme("d001", "f01", art_dir=tmp_path)
    assert theme["design"]["art_dir"] == str(tmp_path.resolve())


def test_missing_packs_leave_the_pictures_out(monkeypatch, tmp_path):
    monkeypatch.setattr(asset_packs, "PACKS", tmp_path)
    theme = frame_design.design_theme("d001", "f01")
    assert "png_file" not in theme["design"]["scene"] and "art_dir" not in theme["design"]


def test_cli_design_option(tmp_path, capsys):
    good = _write(tmp_path / "good.json", content_of("f24"))
    out = tmp_path / "doc.json"
    assert convert_frame.main(["--frame", "f24", "--content", str(good), "--design", "d003", "--no-deco",
                               "--out", str(out)]) == 0
    theme = json.loads(out.read_text(encoding="utf-8"))["theme"]
    assert theme["design"]["id"] == "d003" and theme["deco"] == {"scene": False, "mascot": False, "sticker": False}
    assert convert_frame.main(["--frame", "f24", "--content", str(good), "--design", "d999", "--out", str(out)]) == 2
    assert convert_frame.main(["--list"]) == 0 and "d012" in capsys.readouterr().out


def _source_and_next(spec):
    """build_spec 결과에서 자료 상자(source)와 바로 뒤 블록을 찾는다."""
    found = []

    def walk(node):
        if isinstance(node, list):
            for i, item in enumerate(node):
                if isinstance(item, dict) and item.get("type") == "table" and "SHADOW-TEST" in json.dumps(item, ensure_ascii=False):
                    found.append((item, node[i + 1] if i + 1 < len(node) else None))
                walk(item)
        elif isinstance(node, dict):
            for value in node.values():
                walk(value)
    walk(spec)
    return found[0]


@pytest.mark.parametrize("design_id", ["d001", "d005"])
def test_shadow_box_leaves_room_below_for_the_next_line(design_id):
    """그림자(오른쪽·아래 2mm 굵은 선) 상자 바로 뒤 글이 상자에 닿지 않게 아래 간격을 넓힌다(d005 '원료 찾기')."""
    doc = {"subject": "과학", "unit": "광합성", "title": "광합성", "frame_name": "기본 학습지", "align": "left",
           "date": True, "pages": 1, "closing": "none",
           "activities": [{"title": "읽기", "parts": [
               {"kind": "source", "label": "자료", "text": "SHADOW-TEST 식물은 빛으로 양분을 만든다."},
               {"kind": "text", "text": "**원료 찾기**"}]}],
           "theme": frame_design.design_theme(design_id, "f22")}
    box, after = _source_and_next(make_worksheet.build_spec(doc))
    assert box["gap_px"][1] >= 10
    assert after is not None and after["type"] == "paragraph"


def test_packs_are_found_by_pack_name_and_by_the_old_zip_name(monkeypatch, tmp_path):
    source = asset_packs.PACKS / "mascot.pack"
    monkeypatch.setattr(asset_packs, "PACKS", tmp_path)
    assert asset_packs.pack_path("mascot") is None
    for name in ("mascot.pack", "mascot.zip"):
        (tmp_path / name).write_bytes(source.read_bytes())
        assert asset_packs.pack_path("mascot") == tmp_path / name
        assert "pack.json" in asset_packs.names("mascot")

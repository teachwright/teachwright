"""4세대 디자인(g0001~) 사전 읽기·고르기·생성 시험."""
from __future__ import annotations

import json
import random
import zipfile
from pathlib import Path

import pytest

import asset_packs
import convert_frame
import frame_design4
import make_worksheet
from test_convert_frame import _write, content_of

ALL = frame_design4.designs()
IDS = [d["id"] for d in ALL]
SAMPLE = sorted(random.Random(20261210).sample(IDS, 8))


def pictures(path) -> list[str]:
    with zipfile.ZipFile(path) as archive:
        return [name for name in archive.namelist() if name.startswith("BinData/")]


def test_dictionary_has_the_usable_designs_with_nine_parts_and_eight_colours():
    assert frame_design4.available() and len(IDS) == len(set(IDS)) == 244
    for design in ALL:
        info = frame_design4.design_info(design["id"])
        assert list(info["parts"]) == list(frame_design4.AXES) and len(info["tokens"]) == 8
        assert design["mood"] in frame_design4.MOODS and len(design["big"]) == 15
    assert frame_design4.design_info("g9999") is None and frame_design4.design_info("d001") is None


def test_every_design_refers_only_to_pictures_that_are_in_the_packs():
    scenes, backgrounds, art = asset_packs.names("scenes"), asset_packs.names("d4"), asset_packs.names("mascot")
    for design_id in IDS:
        info = frame_design4.design_info(design_id)
        steps = {0} | {frame_design4._art_step(design_id, frame_id, info["items"]) for frame_id in ("f22", "f23", "f24", "f25")}
        for step in steps:
            pack, member = frame_design4._background(info, step)
            assert member in (scenes if pack == "scenes" else backgrounds), (design_id, member)
        hwp = info["items"]["H"]["hwp"]
        if hwp.get("kind") in ("head_img", "band_img"):
            assert f"{hwp['art']}.png" in art, (design_id, hwp["art"])


def test_theme_carries_part_values_background_and_fit_for_the_frame():
    theme, notes = frame_design4.design_theme(IDS[0], "f24")
    design = theme["design"]
    assert notes == [] and design["gen"] == 4 and set(design["part_values"]) == set(frame_design4.AXES)
    assert Path(design["bg_file"]).is_file() and design["hwp_variant"].startswith("v")
    assert set(design["safe"]) == {"top", "right", "bottom", "left"} and design["fit"] in ("", "dense", "dense2")
    plain, _ = frame_design4.design_theme(IDS[0], "f24", {"scene": False, "mascot": False})
    assert "bg_file" not in plain["design"] and "art_dir" not in plain["design"]
    assert frame_design4.fit_of("g0010", "f22") == "dense2" and frame_design4.fit_of("g0001", "f01") == ""


def test_unknown_or_denied_design_is_refused():
    with pytest.raises(ValueError, match="없는 디자인"):
        frame_design4.design_theme("g9999", "f01")
    denied = next(((d["id"], d["deny"][0]) for d in ALL if d["deny"]), None)
    if denied:
        with pytest.raises(ValueError, match="쓸 수 없습니다"):
            frame_design4.design_theme(*denied)


def test_recommend_follows_topic_words_level_and_never_repeats_a_page_border():
    found = frame_design4.recommend("과학", "자석의 성질 탐구", "f24", "초3")
    assert len(found) == 6 and len(set(found)) == 6
    by_id = {d["id"]: d for d in ALL}
    assert len({by_id[i]["big"][:3] for i in found}) == 6
    assert any("과학" in by_id[i]["tags"] or "탐구" in by_id[i]["tags"] for i in found[:2])
    assert all("f24" not in by_id[i]["deny"] for i in found)
    assert len(frame_design4.recommend(count=2)) == 2


@pytest.mark.parametrize("design_id", SAMPLE)
def test_random_designs_build_student_and_teacher_files(design_id, tmp_path):
    frame_id = next(f for f in ("f24", "f01", "f22") if f not in frame_design4.design_info(design_id)["deny"])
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


def test_missing_pack_skips_the_design_and_says_house_style(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(asset_packs, "PACKS", tmp_path)
    frame_design4._index.cache_clear()
    try:
        assert not frame_design4.available()
        doc, notes = convert_frame.convert("f24", content_of("f24"), design_id="g0001")
        assert "theme" not in doc and any("기본 하우스 스타일" in note for note in notes)
        make_worksheet.main([str(_write(tmp_path / "in.json", doc)), str(tmp_path / "out.hwpx")])
        assert convert_frame.main(["--designs"]) == 0 and "없습니다" in capsys.readouterr().out
        assert convert_frame.main(["--pick-design", "--topic", "자석"]) == 0
        assert json.loads(capsys.readouterr().out) == {"designs": []}
    finally:
        frame_design4._index.cache_clear()


def test_cli_lists_and_picks_designs(tmp_path, capsys):
    assert convert_frame.main(["--designs", "--frame", "f24"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert 200 < len(lines) <= 244 and lines[0].startswith("g")
    assert convert_frame.main(["--pick-design", "--subject", "과학", "--topic", "자석", "--frame", "f24", "--count", "3"]) == 0
    picked = json.loads(capsys.readouterr().out)["designs"]
    assert len(picked) == 3
    out = tmp_path / "doc.json"
    good = _write(tmp_path / "good.json", content_of("f24"))
    assert convert_frame.main(["--frame", "f24", "--content", str(good), "--design", picked[0], "--out", str(out)]) == 0
    assert json.loads(out.read_text(encoding="utf-8"))["theme"]["design"]["gen"] == 4

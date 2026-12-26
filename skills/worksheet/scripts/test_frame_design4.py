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
        assert json.loads(capsys.readouterr().out) == {"designs": [], "names": {}}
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


FRAME_IDS = [f["id"] for f in frame_design4.frame_assets.catalog()["frames"]]


def test_frame_table_covers_every_frame_the_dictionary_did_not_measure():
    table = frame_design4._frame_table()
    measured = frame_design4.dictionary_frames()
    assert sorted(table["frames"] + measured) == FRAME_IDS and set(table["rows"]) == set(IDS)
    assert all(len(row) == len(table["frames"]) and set(row) <= set("01x-") for row in table["rows"].values())
    letters = "".join(table["rows"].values())
    assert letters.count("x") < len(letters) * 0.03          # 넘치는 조합은 드물어야 한다


def _by_letter(frame_id: str, letter: str) -> list[str]:
    return [i for i in IDS if frame_design4._letter(i, frame_id) == letter]


def test_narrow_margin_grade_and_overflow_notice_follow_the_frame_table():
    tight, over = _by_letter("f10", "1"), _by_letter("f10", "x")
    assert tight and over
    theme, notes = frame_design4.design_theme(tight[0], "f10")
    assert theme["design"]["fit"] == "dense" and notes == [] and frame_design4.fits(tight[0], "f10")
    theme, notes = frame_design4.design_theme(over[0], "f10")
    assert theme["design"]["fit"] == "dense" and "틀 쪽 수를 넘깁니다" in notes[0] and not frame_design4.fits(over[0], "f10")
    _, notes = convert_frame.convert("f10", content_of_g("f10"), design_id=over[0])
    assert any("틀 쪽 수를 넘깁니다" in note for note in notes)
    assert not set(frame_design4.recommend(frame_id="f10", count=24)) & set(over)
    assert "이 틀에서는 쪽이 넘침" in convert_frame.designs_text("f10")


def content_of_g(frame_id: str) -> dict:
    """4세대 디자인용 분량 한도("틀|g")에 맞춘 견본 내용."""
    import frame_assets
    from test_convert_frame import sample
    content = sample(frame_assets.schema(frame_id, frame_design4.TIGHTEN_KEY), True)
    unused = {line.split(":")[0] for line in convert_frame.check_frame_content.check_frame(frame_id, content, "g")}
    return {key: value for key, value in content.items() if key not in unused & {"goals", "core_question", "info"}}


def test_design_limits_apply_only_with_a_fourth_generation_design(capsys):
    import frame_assets
    plain = frame_assets.schema("f10")["properties"]["blocks"]["properties"]["friends"]["properties"]["rows"]
    tight = frame_assets.schema("f10", "g")["properties"]["blocks"]["properties"]["friends"]["properties"]["rows"]
    assert plain["maxItems"] == 4 and tight["maxItems"] == 2
    assert convert_frame.limit_key("g0027") == "g" and convert_frame.limit_key("d001") is None
    content = content_of("f10")
    content["blocks"]["friends"]["rows"] = [["", "", ""]] * 3
    convert_frame.convert("f10", content, "v1")
    with pytest.raises(ValueError, match="규격에 어긋납니다"):
        convert_frame.convert("f10", content, design_id=_by_letter("f10", "0")[0])
    assert convert_frame.main(["--guide", "f10", "--design", "g0027"]) == 0
    assert "쪽 테두리 그림이 있는 디자인" in capsys.readouterr().out


@pytest.mark.parametrize("frame_id", ["f17", "f18", "f21"])
def test_writing_cells_of_several_lines_split_into_rows_without_error(frame_id):
    by_kind = {}
    for design_id in IDS:
        kind = frame_design4.design_info(design_id)["items"]["F"]["hwp"].get("kind")
        by_kind.setdefault(kind, design_id)
    for design_id in by_kind.values():
        doc, _ = convert_frame.convert(frame_id, content_of_g(frame_id), design_id=design_id)
        spec = make_worksheet.build_spec(doc)
        assert all(row for block in spec["blocks"] if block["type"] == "table" for row in block["rows"])


def test_pick_design_gives_names_and_preview_pictures_when_the_preview_pack_is_there(monkeypatch, tmp_path, capsys):
    import shutil
    repo = Path(__file__).resolve().parents[3]
    thumbs = repo / "extras" / "worksheet-packs" / "d4-thumbs.pack"
    args = ["--pick-design", "--subject", "과학", "--topic", "자석", "--frame", "f24", "--count", "2"]
    assert convert_frame.main(args) == 0
    plain = json.loads(capsys.readouterr().out)
    assert len(plain["names"]) == 2 and "previews" not in plain
    if not thumbs.is_file():
        pytest.skip("미리보기 묶음(extras/worksheet-packs/d4-thumbs.pack)이 없음")
    for name in ("d4.pack", "scenes.pack", "mascot.pack"):
        shutil.copy2(asset_packs.PACKS / name, tmp_path / name)
    shutil.copy2(thumbs, tmp_path / "d4-thumbs.pack")
    monkeypatch.setattr(asset_packs, "PACKS", tmp_path)
    assert convert_frame.main(args) == 0
    picked = json.loads(capsys.readouterr().out)
    assert picked["designs"] == plain["designs"] and set(picked["previews"]) == set(picked["designs"])
    assert all(Path(path).is_file() and path.endswith(".webp") for path in picked["previews"].values())


def test_page_estimate_gives_fourth_generation_designs_one_percent_of_slack():
    from make_worksheet_pages import GEN4_SLACK, flow
    block = {"type": "paragraph", "text": "가"}
    from make_worksheet_pages import block_units
    height = sum(block_units(block, 4252, False))
    assert GEN4_SLACK == 1.01
    assert flow([block] * 100, height * 100 / 1.005, 4252, True)[0] == 1
    assert flow([block] * 100, height * 100 / 1.005, 4252, False)[0] == 2

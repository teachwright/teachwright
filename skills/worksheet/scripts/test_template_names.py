"""학습지 양식을 한글 이름으로 고르기(template_names, convert_frame·check_frame_content·apply_answer_review) 시험."""
from __future__ import annotations

import json

import pytest

import apply_answer_review
import check_frame_content
import convert_frame
import frame_assets
import frame_design
import frame_design4
import template_names as tn


def test_number_passes_through():
    assert tn.resolve("frame", "f03") == "f03"
    assert tn.resolve("variant", "v12") == "v12"
    assert tn.resolve("design", "d001") == "d001"
    assert tn.resolve("design", "g0154") == "g0154"
    assert tn.resolve("design", None) is None


def test_exact_names_ignore_spaces_and_dots():
    assert tn.resolve("frame", "빈칸 채움형") == "f03"
    assert tn.resolve("variant", "칠판 초록") == "v3"
    assert tn.resolve("design", "자석 탐구") == "d001"
    assert tn.resolve("design", "신문 · 낫표") == "g0154"
    assert tn.resolve("design", "신문낫표") == "g0154"
    assert tn.resolve("design", " 신문  ·  낫표 ") == "g0154"


def test_every_unique_name_resolves_to_itself():
    for kind in ("frame", "variant", "design"):
        rows = tn.entries(kind)
        counts = {}
        for e in rows:
            counts[tn.norm(e["name"])] = counts.get(tn.norm(e["name"]), 0) + 1
        for e in rows:
            if counts[tn.norm(e["name"])] == 1:
                assert tn.resolve(kind, e["name"]) == e["id"], (kind, e)


def test_counts_match_catalog():
    assert len(tn.entries("frame")) == 25
    assert len(tn.entries("variant")) == 17
    designs = tn.entries("design")
    assert len([e for e in designs if frame_design.DESIGN_ID.match(e["id"])]) == 12
    if frame_design4.available():
        assert len([e for e in designs if frame_design4.DESIGN_ID.match(e["id"])]) == 244


def test_same_name_gives_candidates():
    with pytest.raises(tn.NameChoiceError) as err:
        tn.resolve("frame", "기본 학습지")
    assert err.value.reason == "same"
    assert [c["id"] for c in err.value.candidates] == ["f22", "f23", "f24", "f25"]
    assert "f25" in str(err.value)


@pytest.mark.skipif(not frame_design4.available(), reason="d4.pack 없음")
def test_similar_name_gives_candidates_across_kinds():
    with pytest.raises(tn.NameChoiceError) as err:
        tn.resolve("design", "칠판")
    ids = [c["id"] for c in err.value.candidates]
    assert err.value.reason == "similar"
    assert "g0015" in ids                     # 눈금자 · 칠판
    assert "v3" in ids                        # 변주 칠판 초록도 보여 주고
    assert "--variant v3" in str(err.value)   # 그쪽 옵션을 알려 준다


def test_unknown_name():
    with pytest.raises(tn.NameChoiceError) as err:
        tn.resolve("design", "없는이름zz")
    assert err.value.reason == "none"
    assert err.value.candidates == []


def test_find_orders_exact_first():
    found = tn.find("빈칸 채움형")
    assert found[0]["id"] == "f03"
    assert tn.find("") == []


def test_cli_find(capsys):
    assert convert_frame.main(["--find", "빈칸 채움형"]) == 0
    assert capsys.readouterr().out.startswith("f03")
    assert convert_frame.main(["--find", "없는이름zz"]) == 0
    assert "없습니다" in capsys.readouterr().out


def test_cli_guide_by_name(capsys):
    assert convert_frame.main(["--guide", "빈칸 채움형"]) == 0
    assert "f03" in capsys.readouterr().out
    assert convert_frame.main(["--guide", "기본 학습지"]) == 2
    assert "f22" in capsys.readouterr().err


def test_cli_convert_by_names(tmp_path, capsys):
    import test_convert_frame as base
    content = base.sample(frame_assets.schema("f03"), full=False)
    src = tmp_path / "c.json"
    src.write_text(json.dumps(content, ensure_ascii=False), encoding="utf-8")
    out_a, out_b = tmp_path / "a.json", tmp_path / "b.json"
    assert convert_frame.main(["--frame", "빈칸 채움형", "--content", str(src), "--design", "자석 탐구", "--out", str(out_a)]) in (0, 1)
    assert convert_frame.main(["--frame", "f03", "--content", str(src), "--design", "d001", "--out", str(out_b)]) in (0, 1)
    capsys.readouterr()
    if out_b.exists():
        assert out_a.read_text(encoding="utf-8") == out_b.read_text(encoding="utf-8")
    assert convert_frame.main(["--frame", "기본 학습지", "--content", str(src), "--out", str(tmp_path / "x.json")]) == 2
    assert not (tmp_path / "x.json").exists()


def test_check_and_review_accept_names(tmp_path, capsys):
    src = tmp_path / "c.json"
    src.write_text("{}", encoding="utf-8")
    assert check_frame_content.main([str(src), "--frame", "기본 학습지"]) == 2
    assert "f22" in capsys.readouterr().err
    assert check_frame_content.main([str(src), "--frame", "빈칸 채움형"]) == 1      # 이름은 풀리고 빈 내용이라 규격 어긋남
    capsys.readouterr()
    assert apply_answer_review.main([str(src), str(src), "--out", str(tmp_path / "o.json"), "--frame", "기본 학습지"]) == 2

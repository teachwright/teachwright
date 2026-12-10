"""틀 자료·내용 규격 검사·틀 → 생성기 입력 변환 시험."""
from __future__ import annotations

import json
import zipfile

import pytest

import check_frame_content
import convert_frame
import frame_assets
import make_worksheet

FRAME_IDS = [f["id"] for f in frame_assets.catalog()["frames"]]
WORDS = "가나다라마바사아자차카타파하"


def words(count: int, seed: int = 0) -> str:
    """한글 낱말을 띄어 쓴 모양으로 count 글자."""
    out, index = "", seed
    while len(out) < count:
        out = (out + " " + WORDS[index % 14] * (2 + index % 4)).strip()
        index += 1
    return out[:count].strip().ljust(count, "가") if count else ""


def sample(schema: dict, full: bool, seed: int = 0):
    """규격에서 만든 견본 내용. full 이면 선택 칸까지 채우고 목록은 권장 범위 안에서 넉넉히."""
    choices = schema.get("oneOf") or schema.get("anyOf") or []
    banned = {key for other in choices[1:] for key in other.get("required", [])}
    for part in [*schema.get("allOf", []), *choices[:1]]:
        base = frame_assets.load_ref(part["$ref"]) if "$ref" in part else part
        schema = {**base, **schema, "properties": {**base.get("properties", {}), **schema.get("properties", {})},
                  "required": [*base.get("required", []), *schema.get("required", [])]}
    if "const" in schema:
        return schema["const"]
    if "enum" in schema:
        return schema["enum"][0]
    kind = schema.get("type")
    if kind == "object":
        props = schema.get("properties", {})
        keys = [key for key in (props if full else schema["required"]) if key not in banned or key in schema["required"]]
        return {key: sample(props[key], full, seed + i) for i, key in enumerate(keys) if key in props}
    if kind == "array":
        low = schema.get("minItems", 0)
        count = min(schema.get("maxItems", low + 1), max(low, 2)) if full else low
        items = schema.get("items", {})
        if isinstance(items, list):
            return [sample(items[i], full, seed + i) for i in range(min(max(count, low), len(items)))]
        return [sample(items, full, seed + i) for i in range(count)]
    if kind == "string":
        low, high = schema.get("minLength", 0), schema.get("maxLength", 20)
        return words(min(high, max(low, 12 if full else low)), seed)
    if kind in ("integer", "number"):
        return schema.get("minimum", 1)
    if kind == "boolean":
        return True
    raise AssertionError(f"견본을 만들 수 없는 규격: {schema}")


def content_of(frame_id: str, full: bool = True) -> dict:
    """견본 내용. 틀이 쓰지 않는 선택 머리 칸(틀 규격이 0개·0자로 막은 것)은 뺀다."""
    content = sample(frame_assets.schema(frame_id), full)
    unused = {line.split(":")[0] for line in check_frame_content.check_frame(frame_id, content)}
    return {key: value for key, value in content.items() if key not in unused & {"goals", "core_question", "info"}}


# ---------------------------------------------------------------- 자료

def test_catalog_has_25_frames_and_17_variants_with_schema_and_guide():
    assert len(FRAME_IDS) == 25 and len(frame_assets.variants()) == 17
    grouped = [frame_id for group in frame_assets.catalog()["groups"] for frame_id in group["frames"]]
    assert sorted(grouped) == FRAME_IDS
    for frame_id in FRAME_IDS:
        info = frame_assets.frame(frame_id)
        assert info["layout"]["pages"] and len(info["layout"]["pages"]) == info["pages"]
        assert frame_assets.guide(frame_id).startswith(f"# {frame_id}")
        assert frame_assets.schema(frame_id)["properties"]["blocks"]
        assert set(info["variants"]) <= {v["id"] for v in frame_assets.variants()}


def test_unknown_frame_or_variant_is_refused():
    for call in (lambda: frame_assets.frame("f99"), lambda: frame_assets.frame("../x"),
                 lambda: frame_assets.variant("v99"), lambda: frame_assets.schema("zz")):
        with pytest.raises(frame_assets.AssetError):
            call()


@pytest.mark.parametrize("audience,frame_id", [("초등 2학년", "f23"), ("초5", "f24"), ("중2", "f22"), ("고1", "f25"),
                                                ("", "f22")])
def test_basic_worksheet_frame_follows_school_level(audience, frame_id):
    assert frame_assets.pick("basic", audience=audience) == {"frame": frame_id, "variant": "v1"}


def test_activity_frame_follows_topic_words_and_unknown_kind_is_basic():
    assert frame_assets.pick("activity", topic="기후 변화 토론")["frame"] == "f10"
    assert frame_assets.pick("activity", topic="산과 염기 실험")["frame"] == "f09"
    assert frame_assets.pick("activity", topic="인구 그래프 읽기")["frame"] == "f08"
    assert frame_assets.pick("activity", topic="시 감상") == {"frame": "f07", "variant": "v4"}
    assert frame_assets.pick("모름", audience="중1")["frame"] == "f22"


def test_large_print_variant_tightens_limits_in_schema_and_guide():
    plain, tight = frame_assets.schema("f22"), frame_assets.schema("f22", "v9")
    assert tight["properties"]["blocks"]["properties"]["source"]["properties"]["text"]["maxLength"] == 100
    assert plain["properties"]["blocks"]["properties"]["source"]["properties"]["text"]["maxLength"] > 100
    assert "분량 한도" in frame_assets.guide("f22", "v9") and "분량 한도" not in frame_assets.guide("f22")
    assert frame_assets.schema("f22") == plain            # 묶음 자료는 바뀌지 않는다


# ---------------------------------------------------------------- 규격 검사

SCHEMA = {"type": "object", "required": ["title", "items"], "additionalProperties": False,
          "properties": {"title": {"type": "string", "minLength": 2, "maxLength": 5, "pattern": "^[^\\r\\n\\t]*$"},
                         "items": {"type": "array", "minItems": 1, "maxItems": 2, "items": {"type": "string"}},
                         "kind": {"enum": ["a", "b"]}, "count": {"type": "integer", "minimum": 1, "maximum": 3},
                         "pair": {"type": "array", "items": [{"type": "string"}, {"type": "integer"}],
                                  "additionalItems": False}}}


@pytest.mark.parametrize("value,word", [
    ({"items": ["가"]}, "꼭 있어야 하는 칸"),
    ({"title": "가", "items": ["가"]}, "너무 짧습니다"),
    ({"title": "가나다라마바", "items": ["가"]}, "너무 깁니다"),
    ({"title": "가\n나", "items": ["가"]}, "한 줄로"),
    ({"title": "가나", "items": []}, "1개 이상"),
    ({"title": "가나", "items": ["가", "나", "다"]}, "2개 이하"),
    ({"title": "가나", "items": [1]}, "글이어야 하는데 정수"),
    ({"title": "가나", "items": ["가"], "extra": 1}, "규격에 없는 칸"),
    ({"title": "가나", "items": ["가"], "kind": "c"}, "허용된 값"),
    ({"title": "가나", "items": ["가"], "count": 9}, "3 이하"),
    ({"title": "가나", "items": ["가"], "count": True}, "정수이어야 하는데 참·거짓"),
    ({"title": "가나", "items": ["가"], "pair": ["가", 1, 2]}, "항목이 많습니다"),
    ("글", "묶음이어야 하는데 글"),
])
def test_check_reports_each_kind_of_mismatch(value, word):
    errors = check_frame_content.check(SCHEMA, value)
    assert len(errors) == 1 and word in errors[0]


def test_check_passes_clean_value_and_caps_error_count():
    assert check_frame_content.check(SCHEMA, {"title": "가나", "items": ["가"], "pair": ["가", 1]}) == []
    many = {"type": "array", "items": {"type": "string"}}
    assert len(check_frame_content.check(many, list(range(40)))) == check_frame_content.MAX_ERRORS


def test_inherited_properties_are_not_extra_and_missing_ref_is_a_schema_error():
    base = {"type": "object", "properties": {"subject": {"type": "string"}}, "required": ["subject"]}
    schema = {"allOf": [{"$ref": "base"}], "type": "object", "additionalProperties": False,
              "properties": {"blocks": {"type": "object"}}}
    load = {"base": base}.get
    assert check_frame_content.check(schema, {"subject": "과학", "blocks": {}}, load) == []
    assert "꼭 있어야" in check_frame_content.check(schema, {"blocks": {}}, load)[0]
    with pytest.raises(check_frame_content.SchemaError):
        check_frame_content.check(schema, {"subject": "과학"})


def test_one_of_and_any_of():
    schema = {"oneOf": [{"type": "string"}, {"type": "integer"}]}
    assert check_frame_content.check(schema, "가") == []
    assert "정확히 하나" in check_frame_content.check(schema, [])[0]
    assert "어느 것과도" in check_frame_content.check({"anyOf": [{"type": "string"}]}, 3)[0]


@pytest.mark.parametrize("frame_id", FRAME_IDS)
def test_sample_content_passes_and_broken_content_fails(frame_id):
    for full in (True, False):
        assert check_frame_content.check_frame(frame_id, content_of(frame_id, full)) == []
    broken = {**content_of(frame_id), "answer_key": "여분"}
    assert any("규격에 없는 칸" in line for line in check_frame_content.check_frame(frame_id, broken))
    missing = {k: v for k, v in content_of(frame_id).items() if k != "title"}
    assert any("title" in line for line in check_frame_content.check_frame(frame_id, missing))


# ---------------------------------------------------------------- 변환

@pytest.mark.parametrize("frame_id", FRAME_IDS)
def test_every_frame_converts_and_builds_both_versions(frame_id, tmp_path):
    info = frame_assets.frame(frame_id)
    content = content_of(frame_id)
    before = json.dumps(content, ensure_ascii=False)
    doc, losses = convert_frame.convert(frame_id, content, info["variants"][0])
    assert json.dumps(content, ensure_ascii=False) == before          # 입력을 바꾸지 않는다
    assert doc["title"] == content["title"] and doc["activities"] and doc["theme"]["id"] == info["variants"][0]
    assert all(isinstance(line, str) for line in losses)
    for teacher in (False, True):
        spec = make_worksheet.build_spec(doc, teacher=teacher)
        assert spec["blocks"]
    out = tmp_path / f"{frame_id}.hwpx"
    make_worksheet.main([str(_write(tmp_path / "in.json", doc)), str(out)])
    with zipfile.ZipFile(out) as archive:
        assert "Contents/section0.xml" in archive.namelist()


def _write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
    return path


def test_every_variant_gives_a_theme_the_generator_accepts():
    content = content_of("f01")
    for variant in frame_assets.variants():
        if variant["id"] not in frame_assets.frame("f01")["variants"]:
            continue
        doc, _ = convert_frame.convert("f01", content, variant["id"])
        assert doc["theme"]["main"] == variant["colors"]["main"]
        assert make_worksheet.build_spec(doc, teacher=False)["blocks"]


def test_convert_refuses_content_off_schema_and_variant_not_allowed():
    with pytest.raises(ValueError, match="규격에 어긋"):
        convert_frame.convert("f03", {"title": "가나다라"})
    denied = next(v["id"] for v in frame_assets.variants() if v["id"] not in frame_assets.frame("f04")["variants"])
    with pytest.raises(ValueError, match="쓸 수 없습니다"):
        convert_frame.convert("f04", content_of("f04"), denied)


def test_without_variant_the_house_style_is_kept():
    doc, _ = convert_frame.convert("f03", content_of("f03"))
    assert "theme" not in doc


def test_teacher_answers_reach_the_teacher_version_only():
    content = content_of("f03")
    blanks = content["blocks"]["practice"]
    blanks["items"] = ["식물은 빛을 받아 ( )을 만든다. 가나다라"] * len(blanks["items"])
    blanks["answers"] = ["정답낱말" for _ in blanks["items"]]
    assert check_frame_content.check_frame("f03", content) == []
    doc, _ = convert_frame.convert("f03", content)
    student = json.dumps(make_worksheet.build_spec(doc, teacher=False), ensure_ascii=False)
    teacher = json.dumps(make_worksheet.build_spec(doc, teacher=True), ensure_ascii=False)
    assert "정답낱말" not in student and "정답낱말" in teacher


# ---------------------------------------------------------------- 명령 줄

def test_cli_list_pick_and_guide(capsys):
    assert convert_frame.main(["--list"]) == 0
    listed = capsys.readouterr().out
    assert "f25" in listed and "v17" in listed and "[기본 학습지]" in listed
    assert convert_frame.main(["--pick", "--kind", "basic", "--audience", "고2"]) == 0
    assert json.loads(capsys.readouterr().out) == {"frame": "f25", "variant": "v1"}
    assert convert_frame.main(["--guide", "f03"]) == 0
    guide = capsys.readouterr().out
    assert "작성 안내" in guide and '"blocks"' in guide and "머리 규격" in guide


def test_cli_converts_or_reports(tmp_path, capsys):
    good = _write(tmp_path / "good.json", content_of("f03"))
    out = tmp_path / "sub" / "doc.json"
    assert convert_frame.main(["--frame", "f03", "--content", str(good), "--variant", "v3", "--out", str(out)]) == 0
    assert json.loads(out.read_text(encoding="utf-8"))["theme"]["id"] == "v3"
    bad = _write(tmp_path / "bad.json", {"title": "가"})
    assert convert_frame.main(["--frame", "f03", "--content", str(bad), "--out", str(tmp_path / "x.json")]) == 1
    assert "규격에 어긋" in capsys.readouterr().err and not (tmp_path / "x.json").exists()
    assert convert_frame.main(["--frame", "f99", "--content", str(good), "--out", str(tmp_path / "x.json")]) == 2
    assert convert_frame.main(["--guide", "f99"]) == 2
    with pytest.raises(SystemExit) as stop:
        convert_frame.main(["--frame", "f03"])
    assert stop.value.code == 2


def test_check_cli_exit_codes(tmp_path, capsys):
    good = _write(tmp_path / "good.json", content_of("f03"))
    assert check_frame_content.main([str(good), "--frame", "f03"]) == 0
    bad = _write(tmp_path / "bad.json", {**content_of("f03"), "extra": 1})
    assert check_frame_content.main([str(bad), "--frame", "f03"]) == 1
    assert "규격에 없는 칸" in capsys.readouterr().out
    assert check_frame_content.main([str(tmp_path / "none.json"), "--frame", "f03"]) == 2


def test_measured_limits_apply_to_every_variant_and_merge_with_variant_limits():
    for variant in (None, "v1", "v2"):
        found = frame_assets.tighten("f04", variant)
        assert found["limits"]["choice.items"] == {"maxItems": 3} and "한 쪽" in found["note"]
    assert frame_assets.tighten("f14", "v1")["limits"]["reading.paragraphs"] == {"maxItems": 4}
    recommended = frame_assets.schema("f04")["properties"]["blocks"]["properties"]["choice"]["properties"]["items"]
    assert recommended["items"]["properties"]["options"]["items"]["description"].startswith("권장 1~14자")
    assert frame_assets.tighten("f01", "v1") is None

"""컬러 디자인(d001~d012) → make_worksheet 입력의 theme.

디자인은 색 8가지·글꼴·부품 모양·쪽 배경 장면을 한 벌로 묶은 것이다. 가까운 옛 변주 값 위에
design(부품 값을 풀어 넣은 것)과 deco(장면·마스코트·스티커 켬·끔)를 얹어 생성기에 넘긴다.
자료: assets/templates/designs.json(디자인·장면 값), parts.json(부품), 그림 묶음 assets/packs/scenes.pack(쪽 배경 그림)
      · art.pack 또는 mascot.pack(마스코트 그림). 묶음이 없으면 그 그림 없이 만든다.
"""
from __future__ import annotations

import copy
import json
import re
from functools import lru_cache
from pathlib import Path

import asset_packs
import convert_frame_core
import frame_assets

DESIGN_ID = re.compile(r"^d\d{3}$")
HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
MASCOT_ID = re.compile(r"^[a-z0-9-]{1,40}$")
TOKEN_KEYS = ("ink", "main", "main2", "accent", "tint", "tint2", "page", "line")
PART_KINDS = ("title", "box", "table", "answer", "mascot")
DECO_KEYS = ("scene", "mascot", "sticker")
SIDES = ("top", "right", "bottom", "left")
SAFE_MAX = 200
# 빽빽한 틀(기본 학습지 4틀: 두 쪽에 개념 정리·활동·이해 확인을 다 담음)은 장면 안전 여백을 이 값까지 줄인다
DENSE_SAFE = {"top": 34, "right": 44, "bottom": 58, "left": 44}
# 장면 그림이 여백 안으로 들어온 장면은 그림까지만 줄인다(글 상자가 그림을 덮지 않게)
DENSE_SAFE_SCENE = {"sc-crayon": {"top": 47, "left": 51}, "sc-forest": {"bottom": 104}, "sc-garden": {"bottom": 70},
                    "sc-magnet": {"left": 64, "right": 64, "bottom": 62}, "sc-note": {"top": 40, "left": 91},
                    "sc-village": {"top": 56, "left": 66, "right": 66, "bottom": 76}}
NO_ROUND_BOX = frozenset({"f22"})       # 한 쪽이 꽉 차는 틀은 둥근 글상자(표보다 높음) 대신 표 모양 상자
LEVEL_NAMES = {"e1": "초 1~2", "e2": "초 3~6", "m": "중", "h": "고"}


@lru_cache(maxsize=None)
def _data() -> dict:
    path = frame_assets.ASSETS / "designs.json"
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as error:
        raise frame_assets.AssetError(f"디자인 자료를 읽지 못했습니다: assets/templates/designs.json ({error})") from error


@lru_cache(maxsize=None)
def _parts() -> dict:
    path = frame_assets.ASSETS / "parts.json"
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as error:
        raise frame_assets.AssetError(f"부품 자료를 읽지 못했습니다: assets/templates/parts.json ({error})") from error


def designs() -> list[dict]:
    """디자인 요약 목록: id · name · mood · levels · deny_frames."""
    return [{"id": d["id"], "name": d.get("name", d["id"]), "mood": d.get("mood", "pop"),
             "levels": list(d.get("levels", [])), "deny_frames": list(d.get("deny_frames", []))}
            for d in _data()["designs"]]


def clean_deco(deco) -> dict:
    """꾸밈 스위치 → {scene, mascot, sticker}. 따로 끄지 않으면 켠다."""
    values = deco if isinstance(deco, dict) else {}
    return {key: values.get(key) is not False for key in DECO_KEYS}


def _raw(design_id: str) -> dict:
    found = next((d for d in _data()["designs"] if d.get("id") == design_id), None) \
        if DESIGN_ID.match(str(design_id or "")) else None
    if not found:
        raise frame_assets.AssetError(f"없는 디자인입니다: {design_id} (d001~d012 가운데 고릅니다)")
    return found


def _scene(raw: dict, tokens: dict) -> dict:
    scene_id = str(raw.get("parts", {}).get("scene") or "")
    scene = _data()["scenes"].get(scene_id)
    if not scene or not isinstance(scene.get("safe"), dict):
        raise frame_assets.AssetError(f"{raw['id']} 디자인의 장면 자료가 없습니다: {scene_id}")
    safe = {side: max(0, min(SAFE_MAX, float(scene["safe"].get(side) or 0))) for side in SIDES}
    return {"id": scene_id, "png": f"{scene_id}.png", "svg": f"{scene_id}.svg", "safe": safe,
            "fallback": copy.deepcopy(scene.get("hwp", {}).get("fallback") or {}),
            "bw_ink": scene.get("bw_ink") or tokens["ink"]}


def design_info(design_id: str) -> dict:
    """디자인 값에 부품 값을 풀어 넣은 것(theme.design 의 바탕)."""
    raw = _raw(design_id)
    tokens = {key: str(raw.get("tokens", {}).get(key) or "") for key in TOKEN_KEYS}
    if not all(HEX.match(value) for value in tokens.values()):
        raise frame_assets.AssetError(f"{design_id} 디자인의 색 값이 맞지 않습니다.")
    chosen = raw.get("parts", {})
    part_values = {}
    for kind in PART_KINDS:
        item = _parts().get(kind, {}).get("items", {}).get(chosen.get(kind))
        if not item:
            raise frame_assets.AssetError(f"{design_id} 디자인의 부품이 없습니다: {kind} {chosen.get(kind)}")
        part_values[kind] = {"html": copy.deepcopy(item.get("html") or {}), "hwp": copy.deepcopy(item.get("hwp") or {})}
    variant_id = str(raw.get("hwp", {}).get("variant") or "")
    return {
        "id": raw["id"], "name": str(raw.get("name") or raw["id"]), "concept": str(raw.get("concept") or ""),
        "mood": str(raw.get("mood") or "pop"), "levels": list(raw.get("levels", [])),
        "density": str(raw.get("density") or "mid"), "tokens": tokens, "fonts": copy.deepcopy(raw.get("fonts") or {}),
        "parts": {key: str(chosen.get(key) or "") for key in ("scene", *PART_KINDS)},
        "band_rotate": [key for key in raw.get("band_rotate") or ["main"] if key in TOKEN_KEYS][:4],
        "mascots": [m for m in raw.get("mascots", []) if MASCOT_ID.match(str(m))][:4],
        "scene": _scene(raw, tokens), "part_values": part_values,
        "hwp": {"variant": variant_id if frame_assets.VARIANT_ID.match(variant_id) else frame_assets.DEFAULT_VARIANT,
                "round_box": bool(raw.get("hwp", {}).get("round_box"))},
        "deny_frames": [f for f in raw.get("deny_frames", []) if frame_assets.FRAME_ID.match(str(f))],
    }


def _dense(scene: dict) -> dict:
    cap = {**DENSE_SAFE, **DENSE_SAFE_SCENE.get(scene["id"], {})}
    return {**scene, "safe": {side: min(value, cap[side]) for side, value in scene["safe"].items()}}


def design_theme(design_id: str, frame_id: str | None = None, deco=None, art_dir: str | Path | None = None) -> dict:
    """생성기 입력의 theme: 가까운 옛 변주 값 + name + design + deco.

    frame_id 가 빽빽한 틀이면 장면 여백을 줄인다. 장면을 켰고 장면 그림이 묶음(scenes.pack)에 있으면 꺼내 그 경로를 넣는다.
    art_dir 는 마스코트 그림 폴더(pack.json 과 PNG). 주지 않으면 그림 묶음(art.pack · mascot.pack)에서 꺼내 쓰고,
    묶음도 없으면 마스코트 그림 없이 만든다.
    """
    design = design_info(design_id)
    if frame_id and frame_id in design["deny_frames"]:
        raise ValueError(f"{design_id} 디자인은 {frame_id} 틀에 쓸 수 없습니다.")
    base = convert_frame_core.variant_theme(frame_assets.variant(design["hwp"]["variant"]))
    switches = clean_deco(deco)
    design.pop("deny_frames")
    if frame_id in frame_assets.catalog()["level_frames"].values():
        design["fit"] = "dense2" if frame_id in NO_ROUND_BOX else "dense"
        design["scene"] = _dense(design["scene"])
        if frame_id in NO_ROUND_BOX:
            design["hwp"] = {**design["hwp"], "round_box": False}
    png = asset_packs.extract("scenes", design["scene"]["png"]) if switches["scene"] else None
    if png:
        design["scene"]["png_file"] = str(png)
    folder = Path(art_dir) if art_dir and Path(art_dir).is_dir() else asset_packs.art_folder() if switches["mascot"] else None
    if switches["mascot"] and folder:
        design["art_dir"] = str(folder.resolve())
    return {**base, "name": design["name"], "design": design, "deco": switches}

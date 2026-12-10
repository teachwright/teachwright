"""4세대 디자인(g0001~, 부품 9개 조합) → make_worksheet 입력의 theme (Teachpod server/ws-templates.js 의 d4* 를 옮김).

디자인 하나 = 부품 9개(A 쪽 테두리·장면 … I 글꼴) + 색 묶음 + 가까운 옛 변주. 사전은 그림 묶음 d4.zip 에 있다:
index.json(디자인 줄) · parts/A~I.json(부품) · packs.json(색 묶음) · fit.json(틀마다 빽빽 등급·못 쓰는 틀) · bg/*.png(쪽 배경).
장면이 있는 디자인의 쪽 배경은 scenes.zip, 마스코트 그림은 art.zip(없으면 mascot.zip)에서 꺼낸다.
묶음이 없으면 PackMissing 을 던진다(부르는 쪽이 그 디자인을 건너뛰고 기본 하우스 스타일로 만든다).
"""
from __future__ import annotations

import copy
import re
from functools import lru_cache

import asset_packs
import convert_frame_core
import frame_assets
from frame_design import HEX, SIDES, TOKEN_KEYS, clean_deco

PACK = "d4"
DESIGN_ID = re.compile(r"^g\d{4}$")
CODE = re.compile(r"^(?:[A-I]\d{2}){9}$")
PART_ID = re.compile(r"^[A-I]\d{2}$")
PACK_ID = re.compile(r"^p\d{2}$")
SCENE_ID = re.compile(r"^sc-[a-z0-9-]{1,30}$")
AXES = ("A", "B", "C", "D", "E", "F", "G", "H", "I")
BIG_AXES = ("A", "B", "C", "D", "G")        # 큰 축(쪽 실루엣)
MOODS = ("cute", "pop", "pretty", "cool", "basic")
FAMILIES = {"A": ("scene", "note", "band", "frame", "pattern"), "G": ("center", "side", "wing"),
            "H": ("mascot", "none", "prop")}
LEVELS = ("e1", "e2", "m", "h")
FIT_NAME = {"0": "", "1": "dense", "2": "dense2"}
FIT_OLD = {"f22": "dense2", "f23": "dense", "f24": "dense", "f25": "dense"}    # fit.json 에 없는 틀: 옛 빽빽 맞춤 규칙
SAFE_DEFAULT, SAFE_MAX, PAD_MAX, NAME_MAX, TAG_MAX, ART_MAX = 48, 200, 40, 40, 12, 3
RECOMMEND_N, RECOMMEND_MAX, TOPIC_MAX = 6, 24, 600


class PackMissing(frame_assets.AssetError):
    """4세대 디자인 묶음(d4.zip)이 없거나 읽을 수 없다."""


def _clamp(value, low: int, high: int, default: int) -> int:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    if isinstance(value, bool) or number != number or number in (float("inf"), float("-inf")):
        return default
    return max(low, min(high, int(number + 0.5) if number >= 0 else -int(-number + 0.5)))


def _row(raw) -> dict | None:
    if not isinstance(raw, list) or len(raw) < 7:
        return None
    design_id, code, pack, mood, name, variant, status = (raw[i] for i in range(7))
    if not (DESIGN_ID.match(str(design_id)) and CODE.match(str(code)) and PACK_ID.match(str(pack)) and mood in MOODS):
        return None
    parts = {axis: str(code)[i * 3:i * 3 + 3] for i, axis in enumerate(AXES)}
    if any(part[0] != axis for axis, part in parts.items()):
        return None
    variant = str(variant) if frame_assets.VARIANT_ID.match(str(variant)) else frame_assets.DEFAULT_VARIANT
    return {"id": str(design_id), "parts": parts, "pack": str(pack), "mood": mood,
            "name": str(name or "").strip()[:NAME_MAX] or str(design_id), "variant": variant, "on": status == 1}


def _items(data) -> dict:
    items = data.get("items") if isinstance(data, dict) else None
    if isinstance(items, list):
        return {x["id"]: x for x in items if isinstance(x, dict) and PART_ID.match(str(x.get("id")))}
    return items if isinstance(items, dict) else {}


@lru_cache(maxsize=1)
def _index() -> dict:
    """사전 전체 {rows, parts, packs, fit, order}. 묶음이 없으면 PackMissing."""
    index = asset_packs.read_json(PACK, "index.json")
    if not isinstance(index, dict) or not isinstance(index.get("rows"), list):
        raise PackMissing("4세대 디자인 묶음(assets/packs/d4.zip)이 없거나 읽을 수 없습니다.")
    rows: dict = {}
    for row in filter(None, map(_row, index["rows"])):
        rows.setdefault(row["id"], row)
    pack_list = (asset_packs.read_json(PACK, "packs.json") or {}).get("items")
    packs = {p["id"]: p for p in pack_list if isinstance(p, dict) and PACK_ID.match(str(p.get("id")))} \
        if isinstance(pack_list, list) else {}
    fit = asset_packs.read_json(PACK, "fit.json")
    order = [i for i in index.get("order", []) if i in rows] if isinstance(index.get("order"), list) else []
    return {"rows": rows, "packs": packs, "fit": fit if isinstance(fit, dict) else None, "order": order,
            "parts": {axis: _items(asset_packs.read_json(PACK, f"parts/{axis}.json")) for axis in AXES}}


def available() -> bool:
    """4세대 디자인 묶음을 쓸 수 있는지."""
    try:
        return bool(_index()["rows"])
    except PackMissing:
        return False


def _tokens(pack) -> dict | None:
    tokens = pack.get("tokens") if isinstance(pack, dict) else None
    if not isinstance(tokens, dict) or not all(HEX.match(str(tokens.get(key) or "")) for key in TOKEN_KEYS):
        return None
    return {key: tokens[key] for key in TOKEN_KEYS}


def _deny(fit: dict | None, design_id: str) -> list[str]:
    """그 디자인을 못 쓰는 틀: fit.json 의 deny + 등급 글자가 x 인 틀."""
    if not fit:
        return []
    listed = fit.get("deny", {}).get(design_id) if isinstance(fit.get("deny"), dict) else None
    out = {f for f in (listed if isinstance(listed, list) else []) if frame_assets.FRAME_ID.match(str(f))}
    code = _code(fit, "rows", design_id)
    for i, frame_id in enumerate(fit.get("frames") if isinstance(fit.get("frames"), list) else []):
        if frame_assets.FRAME_ID.match(str(frame_id)) and code[i:i + 1] == "x":
            out.add(frame_id)
    return sorted(out)


def _code(fit: dict | None, key: str, design_id: str) -> str:
    table = fit.get(key) if fit else None
    value = table.get(design_id) if isinstance(table, dict) else None
    return value if isinstance(value, str) else ""


def _tags(item: dict) -> list[str]:
    tags = item.get("tags") if isinstance(item.get("tags"), list) else []
    return [t for t in (str(tag).strip() for tag in tags) if t and len(t) <= TAG_MAX]


def design_info(design_id: str) -> dict | None:
    """쓸 수 있는 디자인 하나(부품 9개·색 묶음이 모두 있고 켜진 것). 없으면 None."""
    data = _index()
    row = data["rows"].get(design_id) if DESIGN_ID.match(str(design_id or "")) else None
    if not row or not row["on"]:
        return None
    items = {axis: data["parts"][axis].get(row["parts"][axis]) for axis in AXES}
    tokens = _tokens(data["packs"].get(row["pack"]))
    if not tokens or not all(isinstance(item, dict) for item in items.values()):
        return None
    family = {axis: items[axis].get("fam") if items[axis].get("fam") in names else "" for axis, names in FAMILIES.items()}
    hint = [level for level in items["A"].get("hint", []) if level in LEVELS] if isinstance(items["A"].get("hint"), list) else []
    return {"id": row["id"], "name": row["name"], "mood": row["mood"], "parts": dict(row["parts"]), "pack": row["pack"],
            "tokens": tokens, "variant": row["variant"], "fam": family,
            "tags": list(dict.fromkeys(_tags(items["A"]) + _tags(items["H"]))), "hint": hint,
            "deny": _deny(data["fit"], row["id"]), "big": "".join(row["parts"][axis] for axis in BIG_AXES), "items": items}


def fit_of(design_id: str, frame_id: str | None) -> str:
    """그 틀에서의 빽빽 등급: "" 넉넉 · dense · dense2. fit.json 에 없으면 옛 규칙."""
    fit = _index()["fit"]
    frames = fit.get("frames") if fit and isinstance(fit.get("frames"), list) else []
    letter = _code(fit, "rows", design_id)[frames.index(frame_id):][:1] if frame_id in frames else ""
    return FIT_NAME[letter] if letter in FIT_NAME else FIT_OLD.get(str(frame_id or ""), "")


def _art_step(design_id: str, frame_id: str | None, items: dict) -> int:
    """장면 그림 크기 단계(0 원래 · 1~3 키움). 그 단계의 여백 값이 A 부품에 있고 키운 그림이 묶음에 있을 때만."""
    fit = _index()["fit"]
    frames = fit.get("frames") if fit and isinstance(fit.get("frames"), list) else []
    letter = _code(fit, "art", design_id)[frames.index(frame_id):][:1] if frame_id in frames else ""
    step = int(letter) if letter.isdigit() else 0
    sizes = (items["A"].get("m") or {}).get("art")
    if not (0 < step <= ART_MAX and isinstance(sizes, list) and len(sizes) >= step and sizes[step - 1]):
        return 0
    scene = str((items["A"].get("html") or {}).get("scene") or "")
    return step if not SCENE_ID.match(scene) or f"{scene}-a{step}.png" in asset_packs.names("scenes") else 0


def _safe(items: dict, fit: str, art: int) -> dict:
    """안전 여백 = (그림 단계 여백 | 빽빽 여백 | 보통 여백) + H 부품의 덧여백."""
    measure = items["A"].get("m") if isinstance(items["A"].get("m"), dict) else {}
    pad = (items["H"].get("m") or {}).get("pad") if isinstance(items["H"].get("m"), dict) else None
    pad = pad if isinstance(pad, dict) else {}
    base = (art and measure["art"][art - 1]) or (fit and measure.get("safe_dense")) or measure.get("safe") or {}
    base = base if isinstance(base, dict) else {}
    return {side: _clamp(_clamp(base.get(side), 0, SAFE_MAX, SAFE_DEFAULT) + _clamp(pad.get(side), 0, PAD_MAX, 0),
                         0, SAFE_MAX, SAFE_DEFAULT) for side in SIDES}


def _background(info: dict, art: int) -> tuple[str, str] | None:
    """쪽 배경 그림이 든 (묶음, 파일 이름). 장면이 있는 디자인은 장면 그림, 아니면 디자인마다 그린 그림."""
    scene = str((info["items"]["A"].get("html") or {}).get("scene") or "")
    if SCENE_ID.match(scene):
        return "scenes", f"{scene}{f'-a{art}' if art else ''}.png"
    return PACK, f"bg/{info['id']}.png"


def _files(info: dict, switches: dict, art: int, notes: list[str]) -> dict:
    """생성기에 넘길 때만 더하는 값: 부품 한글 값 9개 · 쪽 배경 그림 경로 · 그림 폴더 · 가까운 옛 변주."""
    out: dict = {"hwp_variant": info["variant"]}
    if all(isinstance(item.get("hwp"), dict) for item in info["items"].values()):
        out["part_values"] = {axis: copy.deepcopy(info["items"][axis]["hwp"]) for axis in AXES}
    if switches["scene"]:
        pack, member = _background(info, art)
        path = asset_packs.extract(pack, member)
        if path:
            out["bg_file"] = str(path)
        else:
            notes.append(f"쪽 배경 그림이 없어({pack}.zip 의 {member}) 테두리 선으로 대신 그립니다.")
    if switches["mascot"] and info["items"]["H"].get("hwp", {}).get("kind") in ("head_img", "band_img"):
        folder = asset_packs.art_folder()
        if folder:
            out["art_dir"] = str(folder)
        else:
            notes.append("그림 묶음(art.zip · mascot.zip)이 없어 마스코트 그림 없이 만듭니다.")
    return out


def design_theme(design_id: str, frame_id: str | None = None, deco=None) -> tuple[dict, list[str]]:
    """(생성기 입력의 theme, 알림). 없는 디자인이거나 그 틀에 못 쓰면 ValueError, 묶음이 없으면 PackMissing."""
    info = design_info(design_id)
    if not info:
        raise ValueError(f"없는 디자인입니다: {design_id} (--designs 로 쓸 수 있는 디자인을 봅니다)")
    frame_id = frame_id if frame_assets.FRAME_ID.match(str(frame_id or "")) else None
    if frame_id and frame_id in info["deny"]:
        raise ValueError(f"{design_id} 디자인은 {frame_id} 틀에 쓸 수 없습니다.")
    base = convert_frame_core.variant_theme(frame_assets.variant(info["variant"]))
    switches, notes = clean_deco(deco), []
    fit, art = fit_of(info["id"], frame_id), _art_step(info["id"], frame_id, info["items"])
    design = {"gen": 4, "id": info["id"], "mood": info["mood"], "tokens": dict(info["tokens"]), "parts": dict(info["parts"]),
              "safe": _safe(info["items"], fit, art), "fit": fit, **({"art": art} if art else {}),
              **_files(info, switches, art, notes)}
    return {**base, "name": info["name"], "design": design, "deco": switches}, notes


def designs() -> list[dict]:
    """쓸 수 있는 디자인 요약(섞음 차례): id · name · mood · fam · tags · hint · deny · main(대표 색) · big."""
    data = _index()
    found = {d["id"]: d for d in filter(None, map(design_info, sorted(data["rows"])))}
    order = [i for i in data["order"] if i in found]
    order += [i for i in found if i not in set(order)]
    return [{"id": d["id"], "name": d["name"], "mood": d["mood"], "fam": dict(d["fam"]), "tags": list(d["tags"]),
             "hint": list(d["hint"]), "deny": list(d["deny"]), "main": d["tokens"]["main"], "big": d["big"]}
            for d in (found[i] for i in order)]


def recommend(subject: str | None = None, topic: str | None = None, frame_id: str | None = None,
              audience: str | None = None, level: str | None = None, count: int = RECOMMEND_N) -> list[str]:
    """주제에 맞는 디자인 번호(규칙으로 고름): 교과·주제 낱말이 꼬리표와 맞음 × 3 + 학교급 힌트 × 2 + 그 틀에서 넉넉함 × 1.

    같은 쪽 테두리(A 부품)는 한 번만 고른다. 점수가 같으면 섞음 차례.
    """
    frame_id = frame_id if frame_assets.FRAME_ID.match(str(frame_id or "")) else ""
    frame_level = {f: lv for lv, f in frame_assets.catalog()["level_frames"].items()}
    level = level if level in LEVELS else frame_assets.level_of(audience) or frame_level.get(frame_id, "")
    text = re.sub(r"\s+", " ", f"{subject or ''} {topic or ''}")[:TOPIC_MAX]
    scored = []
    for rank, d in enumerate(designs()):
        if frame_id and frame_id in d["deny"]:
            continue
        score = 3 * sum(1 for tag in d["tags"] if tag in text) + (2 if level and level in d["hint"] else 0) \
            + (1 if frame_id and fit_of(d["id"], frame_id) == "" else 0)
        scored.append((-score, rank, d["id"], d["big"][:3]))
    out, used = [], set()
    for _, _, design_id, border in sorted(scored):
        if border not in used:
            used.add(border)
            out.append(design_id)
        if len(out) >= _clamp(count, 1, RECOMMEND_MAX, RECOMMEND_N):
            break
    return out

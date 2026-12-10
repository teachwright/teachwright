"""학습지 틀 자료 읽기: 틀 25개, 색·모양 변주 17개, 내용 규격, 작성 안내.

자료는 스킬 폴더의 assets/templates/ 묶음 파일(frames·variants·schemas·guides.json)에 있다.
틀과 변주를 고르는 규칙(학교급·종류·주제), 큰 글씨 변주의 분량 한도도 여기서 정한다.
"""
from __future__ import annotations

import copy
import json
import re
from functools import lru_cache
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets" / "templates"
FRAME_ID = re.compile(r"^f\d{2}$")
VARIANT_ID = re.compile(r"^v\d{1,2}$")
DEFAULT_VARIANT = "v1"
FALLBACK_FRAME = "f01"
# 활동지는 주제 낱말로 더 맞는 틀을 고른다(앞의 것이 먼저)
ACTIVITY_TOPIC_FRAMES = ((re.compile("토의|토론|쟁점|논쟁"), "f10"),
                         (re.compile("실험|탐구|관찰|조사"), "f09"),
                         (re.compile("자료|사료|그래프|통계|지도|기사"), "f08"))
LEVELS = ("e1", "e2", "m", "h")


class AssetError(Exception):
    """틀 자료를 읽지 못했거나 없는 틀·변주를 달라고 했을 때."""


@lru_cache(maxsize=None)
def _load(name: str) -> dict:
    path = ASSETS / f"{name}.json"
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as error:
        raise AssetError(f"틀 자료를 읽지 못했습니다: assets/templates/{name}.json ({error})") from error


def catalog() -> dict:
    """{groups, frames, tighten, kind_defaults, level_frames} — 읽기만 하고 고치지 않는다."""
    return _load("frames")


def frame(frame_id: str) -> dict:
    """틀 하나(이름·묶음·쓰임·쪽 수·쓸 수 있는 변주·layout)."""
    found = next((f for f in catalog()["frames"] if f["id"] == frame_id), None) \
        if FRAME_ID.match(str(frame_id or "")) else None
    if not found:
        raise AssetError(f"없는 틀입니다: {frame_id} (f01~f25 가운데 고릅니다)")
    return found


def variant(variant_id: str) -> dict:
    """변주 하나(색·글꼴·모양)."""
    found = next((v for v in _load("variants")["variants"] if v["id"] == variant_id), None) \
        if VARIANT_ID.match(str(variant_id or "")) else None
    if not found:
        raise AssetError(f"없는 변주입니다: {variant_id} (v1~v17 가운데 고릅니다)")
    return found


def variants() -> list[dict]:
    return _load("variants")["variants"]


def load_ref(name: str) -> dict | None:
    """규격의 $ref("common.schema.json") → 규격 객체."""
    return _load("schemas").get(str(name).replace(".schema.json", ""))


def tighten(frame_id: str, variant_id: str | None) -> dict | None:
    """틀 + 변주에 맞춘 분량 한도 {note, limits}. 없으면 None.

    "틀|*" 는 어느 변주에나 걸리는 한도(한글 파일로 실제 재어 틀의 쪽 수에 맞춘 값)이고,
    "틀|변주" 는 그 변주만의 한도다. 둘 다 있으면 변주 쪽 값이 이긴다.
    한도 경로가 "/"로 시작하면(예: "/goals") blocks 안이 아니라 머리 값(학습 목표·핵심 질문)에 거는 한도다.
    """
    table = catalog().get("tighten", {})
    found = [table[key] for key in (f"{frame_id}|*", f"{frame_id}|{variant_id or ''}") if key in table]
    if not found:
        return None
    return {"note": " ".join(item["note"] for item in found),
            "limits": {at: limit for item in found for at, limit in item["limits"].items()}}


def _tight_node(schema: dict, at: str) -> dict | None:
    top = at.startswith("/")            # "/goals" 처럼 /로 시작하면 blocks 가 아니라 머리 값(목표·핵심 질문)
    node = schema if top else schema.get("properties", {}).get("blocks")
    for raw in at.lstrip("/").split("."):
        key = raw[:-2] if raw.endswith("[]") else raw
        node = node.get("properties", {}).get(key) if isinstance(node, dict) else None
        if raw.endswith("[]"):
            node = node.get("items") if isinstance(node, dict) else None
    return node if isinstance(node, dict) else None


def schema(frame_id: str, variant_id: str | None = None) -> dict:
    """틀의 내용 규격. 변주에 분량 한도가 있으면 그 값을 덮어쓴 새 규격을 돌려준다."""
    frame(frame_id)
    result = copy.deepcopy(_load("schemas")[frame_id])
    tight = tighten(frame_id, variant_id)
    for at, limit in (tight or {}).get("limits", {}).items():
        node = _tight_node(result, at)
        if node is None:
            raise AssetError(f"{frame_id} 분량 한도 경로가 규격에 없습니다: {at}")
        node.update(limit)
        if "maxItems" in limit and node.get("minItems", 0) > limit["maxItems"]:
            node["minItems"] = limit["maxItems"]
    return result


def guide(frame_id: str, variant_id: str | None = None) -> str:
    """AI 가 읽을 틀 작성 안내. 변주에 분량 한도가 있으면 끝에 덧붙인다."""
    frame(frame_id)
    text = _load("guides")[frame_id]
    tight = tighten(frame_id, variant_id)
    return text + (f"\n\n## 분량 한도(이 디자인)\n- {tight['note']}" if tight else "")


def level_of(audience: str | None) -> str:
    """대상 글("중2", "초3", "고1", "초등 2학년") → e1·e2·m·h. 못 읽으면 빈 글."""
    text = re.sub(r"\s+", " ", str(audience or "")).strip()
    if not text:
        return ""
    if re.search(r"고\s*[1-3](?![0-9])|고등", text):
        return "h"
    if re.search(r"중\s*[1-3](?![0-9])|중학", text):
        return "m"
    found = re.search(r"초(?:등(?:학교|학생)?)?\s*([1-6])(?![0-9])", text)
    if found:
        return "e1" if int(found.group(1)) <= 2 else "e2"
    if "저학년" in text:
        return "e1"
    return "e2" if re.search("초등|고학년|어린이", text) else ""


def pick(kind: str | None = None, topic: str | None = None, audience: str | None = None,
         level: str | None = None) -> dict:
    """종류·주제·대상으로 틀과 변주를 고른다 → {frame, variant}.

    kind: basic(기본 학습지) · concept · activity · check · review. 모르는 값이면 basic.
    기본 학습지는 학교급으로 틀이 갈린다(초 저학년 f23 · 초 고학년 f24 · 중 f22 · 고 f25).
    """
    data = catalog()
    kind = kind if kind in data["kind_defaults"] else "basic"
    chosen = dict(data["kind_defaults"][kind])
    if kind == "activity":
        hit = next((frame_id for pattern, frame_id in ACTIVITY_TOPIC_FRAMES if pattern.search(str(topic or ""))), None)
        chosen["frame"] = hit or chosen["frame"]
    if kind == "basic":
        level = level if level in LEVELS else level_of(audience)
        chosen["frame"] = data["level_frames"].get(level, chosen["frame"])
    frames = {f["id"]: f for f in data["frames"]}
    info = frames.get(chosen["frame"]) or frames[FALLBACK_FRAME]
    allowed = info["variants"]
    variant_id = chosen["variant"] if chosen["variant"] in allowed else \
        (DEFAULT_VARIANT if DEFAULT_VARIANT in allowed else allowed[0])
    return {"frame": info["id"], "variant": variant_id}

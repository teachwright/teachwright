"""학습지 양식을 한글 이름으로 고르기.

교사가 "빈칸 채움형", "칠판 초록", "자석 탐구", "신문 · 낫표"처럼 말한 이름을 틀(f01~f25)·변주(v1~v17)·
컬러 디자인(d001~d012)·4세대 디자인(g0001~) 번호로 바꾼다.

- 번호를 그대로 주면 그 번호.
- 이름이 꼭 맞으면(띄어쓰기·가운뎃점·대소문자 무시) 그 양식.
- 꼭 맞는 것이 여럿이거나(예: 기본 학습지 f22~f25), 꼭 맞는 것은 없고 비슷한 것만 있으면
  고르지 않고 후보를 담아 NameChoiceError 를 낸다. 고른 것처럼 넘어가지 않는다.
"""
from __future__ import annotations

import re
import unicodedata

import frame_assets
import frame_design
import frame_design4

KINDS = {"frame": "틀", "variant": "변주", "design": "디자인"}
MAX_CANDIDATES = 8
_STRIP = re.compile(r"[\s·・‧∙\-_,./()\[\]'\"〈〉]+")
_ID = {"frame": re.compile(r"^f\d{2}$"), "variant": re.compile(r"^v\d{1,2}$")}


class NameChoiceError(ValueError):
    """이름으로 하나를 고르지 못함. candidates: [{"id", "name", "kind", "label"}]"""

    def __init__(self, message: str, candidates: list[dict], reason: str):
        super().__init__(message)
        self.candidates = candidates
        self.reason = reason            # same(같은 이름 여럿) · similar(비슷한 것만) · none(없음)


def norm(text) -> str:
    return _STRIP.sub("", unicodedata.normalize("NFC", str(text or "")).lower())


def entries(kind: str) -> list[dict]:
    """그 종류의 양식 목록 [{"id", "name", "kind", "label"}]. design 은 컬러 디자인 + 4세대 디자인."""
    if kind == "frame":
        rows = [(f["id"], f["name"], f"{f['pages']}쪽 · {f['desc']}") for f in frame_assets.catalog()["frames"]]
    elif kind == "variant":
        rows = [(v["id"], v["name"], v.get("use", "")) for v in frame_assets.variants()]
    elif kind == "design":
        rows = [(d["id"], d["name"], "컬러 디자인") for d in frame_design.designs()]
        if frame_design4.available():
            rows += [(d["id"], d["name"], "4세대 디자인") for d in frame_design4.designs()]
    else:
        raise ValueError(f"모르는 종류입니다: {kind}")
    return [{"id": i, "name": n, "kind": kind, "label": f"{KINDS[kind]} {n} — {extra}".rstrip(" —")} for i, n, extra in rows]


def _is_id(kind: str, text: str) -> bool:
    if kind == "design":
        return bool(frame_design.DESIGN_ID.match(text) or frame_design4.DESIGN_ID.match(text))
    return bool(_ID[kind].match(text))


def find(query: str, kinds=("frame", "variant", "design"), limit: int = MAX_CANDIDATES) -> list[dict]:
    """이름 일부로 찾기(꼭 맞지 않아도). 꼭 맞는 것, 이름에 든 것, 이름 조각(· 앞뒤)이 든 것 순."""
    q = norm(query)
    if not q:
        return []
    scored = []
    for order, kind in enumerate(kinds):
        for e in entries(kind):
            name = norm(e["name"])
            parts = [norm(p) for p in str(e["name"]).split("·") if norm(p)]
            if name == q:
                s = 4
            elif q in name:
                s = 3
            elif any(len(p) >= 2 and p in q for p in parts):
                s = 2
            else:
                continue
            scored.append((-s, order, e["id"], e))
    scored.sort(key=lambda t: t[:3])
    return [e for *_, e in scored[:limit]]


def resolve(kind: str, query: str | None) -> str | None:
    """이름이나 번호 → 번호. 없으면 None 그대로. 하나로 정하지 못하면 NameChoiceError."""
    if query is None:
        return None
    text = str(query).strip()
    if _is_id(kind, text):
        return text
    q = norm(text)
    pool = entries(kind)
    exact = [e for e in pool if norm(e["name"]) == q] if q else []
    if len(exact) == 1:
        return exact[0]["id"]
    if len(exact) > 1:
        raise NameChoiceError(_message(kind, text, exact, "same"), exact[:MAX_CANDIDATES], "same")
    others = tuple(k for k in KINDS if k != kind)
    similar = find(text, (kind, *others))
    reason = "similar" if similar else "none"
    raise NameChoiceError(_message(kind, text, similar, reason), similar, reason)


def _message(kind: str, query: str, candidates: list[dict], reason: str) -> str:
    what = KINDS[kind]
    lines = [f"  {c['id']}  {c['label']}" + ("" if c["kind"] == kind else f"  (→ --{c['kind']} {c['id']})")
             for c in candidates]
    if reason == "same":
        head = f"{what} 이름 \"{query}\"이 여럿에 맞습니다. 번호로 하나를 고르세요:"
    elif reason == "similar":
        head = f"{what} 이름 \"{query}\"과 꼭 맞는 것은 없습니다. 비슷한 것(이름이나 번호로 다시 주세요):"
    else:
        return f"모르는 {what}입니다: {query}. --list(틀·변주·컬러 디자인)나 --designs(4세대 디자인)로 목록을 보세요."
    return "\n".join([head, *lines])

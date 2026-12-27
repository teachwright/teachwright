"""시험지 한 벌에서 같은 인물 그림, 같은 장면, 같은 출제 틀을 두 번 쓰지 않게 한다. 표준 라이브러리만 쓴다.

그림을 안 적은 사람에게는 다른 문항이 쓰지 않은 인물을 골라 주고(varied), 그래도 겹치면 어느 문항끼리 겹쳤는지 알린다(repeat_notes).
표, 그래프, <보기>, 자료 상자, 값으로 그린 그림, 소품과 실험 기구는 되풀이해도 된다.
"""

from __future__ import annotations

from typing import Iterable

from fill_exam_panel import KINDS, panels_of
from fill_exam_people import cast, chosen, figures, is_person, pack_path
from fill_exam_spec import pictures_of

SEATS = {2: ("boyA_sit", "girlB_sit"), 3: ("boyA_sit", "girlA_sit", "boyB_sit"), 4: ("boyA_sit", "girlA_sit", "boyB_sit", "girlB_sit")}
AT_TABLE = {3: "discuss_b"}                     # 이 수의 사람이 그림을 안 적으면 한 탁자에 앉은 그림을 쓴다
TABLES = {"discuss_a", "discuss_b"}             # 둘은 짜임이 같아 시험지 한 벌에 하나만 쓴다
COUNTS = {1: "한", 2: "두", 3: "세", 4: "네"}
MARK = "[겹침]"
INSTEAD = "그림이 꼭 필요하지 않은 문항이면 자료 상자(box)에 글로 적어 주세요"


def placed(scene: dict, taken: frozenset[str] | set[str] = frozenset()) -> dict:
    """토의 장면에서 안 적은 것(함께 앉은 그림, 사람마다의 그림)을 정한다. taken은 다른 문항이 쓴 그림이다."""
    people = scene["say"]
    if scene.get("together"):
        return scene
    if "back" not in scene and not any(one.get("figure") for one in people):
        together = AT_TABLE.get(len(people), "")
        if together and not taken & TABLES:
            return {**scene, "together": together}
        seats = SEATS.get(len(people), ())
        if seats and not taken & set(seats):
            return {**scene, "say": [{**one, "figure": name} for one, name in zip(people, seats)]}
    return {**scene, "say": cast(people, taken)}


def _people_shown(item: dict) -> set[str]:
    """문항에 적힌 인물 그림과 장면 그림의 이름. 같은 사람이 여러 번 말해도 한 번으로 센다."""
    scene = item.get("scene") or {}
    names = chosen(item.get("dialogue") or []) | {str(scene[key]) for key in ("together", "back") if scene.get(key)}
    if not scene.get("together"):
        names |= chosen(scene.get("say") or [])
    files = {str(one.get("file", "")) for one in pictures_of(item)}
    files = {name for name in files if "." not in name}         # 묶음의 그림은 이름에 확장자가 없다
    return names | {name for name in files if is_person(name) or figures().get(name, {}).get("group") == "scenes"}


def varied(named: list[tuple[str, dict]]) -> list[tuple[str, dict]]:
    """그림을 안 적은 사람에게 시험지에서 아직 안 쓴 그림을 준다. 적은 그림은 바꾸지 않는다."""
    if pack_path() is None or not any(item.get("dialogue") or item.get("scene") for _, item in named):
        return named
    taken = {name for _, item in named for name in _people_shown(item)}
    made = []
    for where, item in named:
        if item.get("dialogue"):
            item = {**item, "dialogue": cast(item["dialogue"], taken)}
        if item.get("scene"):
            scene = item["scene"]
            scene = placed(scene, taken) if scene["kind"] == "토의" else {**scene, "say": cast(scene["say"], taken)}
            item = {**item, "scene": scene}
        taken = taken | _people_shown(item)
        made.append((where, item))
    return made


def talk_layout(people: list[dict], column: bool = False) -> str:
    """대화의 짜임. 나란히 놓은 대화는 아무것도 얹지 않은 토의와 똑같이 그려진다."""
    return f"{COUNTS[len(people)]} 사람의 대화(위아래로)" if column else scene_layout({"kind": "토의", "say": people})


def scene_layout(scene: dict, left: bool = True) -> str:
    """장면의 짜임. 이 글이 같으면 같은 장면으로 본다. 인물만 바꾼 것은 같은 장면이다."""
    board = scene["board"]["kind"] if scene.get("board") else ""
    if scene["kind"] == "설명":
        return f"{board} 앞의 설명"
    if scene["kind"] == "강연":
        return f"강연({'연단 있음' if scene.get('podium', True) else '연단 없음'}, 강연자가 {'오른쪽' if left else '왼쪽'})"
    seated = all(str(one.get("figure", "")).endswith("_sit") for one in scene["say"])
    around = [board, "제목 있는 스크린" if scene.get("title") else "", str(scene.get("back", "")),
              "한 탁자" if scene.get("together") else "책상" if seated else ""]
    around = [one for one in around if one]
    return f"{COUNTS[len(scene['say'])]} 사람의 토의({', '.join(around)})" if around else f"{COUNTS[len(scene['say'])]} 사람의 대화(나란히)"


def _repeated(uses: list[tuple[str, Iterable[str]]]) -> dict[str, list[str]]:
    """두 번 이상 쓴 이름 → 쓴 문항들. 한 문항이 두 번 썼으면 그 문항 하나만 적는다."""
    names = dict.fromkeys(name for _, used in uses for name in sorted(used))
    found = {name: [at for at, used in uses for one in used if one == name] for name in names}
    return {name: list(dict.fromkeys(places)) for name, places in found.items() if len(places) > 1}


def repeat_notes(named: list[tuple[str, dict]], numbers: dict[int, object], layouts: list[tuple[str, str]]) -> list[str]:
    """겹친 인물 그림, 출제 틀, 장면마다 한 줄. named는 varied가 돌려준 것, layouts는 그리면서 적은 (문항, 짜임)이다."""
    asked = [(f"{numbers[at]}번", where, item) for at, (where, item) in enumerate(named) if at in numbers]
    kinds = [(at, [str(panel["kind"]) for panel in panels_of(item)]) for at, _, item in asked]
    unused = [kind for kind in KINDS if not any(kind in used for _, used in kinds)]
    lines = []
    for name, places in _repeated([(at, _people_shown(item)) for at, _, item in asked]).items():
        title = figures().get(name, {}).get("name", "")
        lines.append(f"{MARK} {', '.join(places)}: 같은 그림 {name}{f'({title})' if title else ''}을 씁니다. 한 문항만 남기고 "
                     f"다른 그림으로 바꿔 주세요(이름은 python scripts/fill_exam_people.py). {INSTEAD}")
    for kind, places in _repeated(kinds).items():
        lines.append(f"{MARK} {', '.join(places)}: 같은 출제 틀 {kind}을(를) 씁니다. 한 문항만 남기고 다른 틀로 바꿔 주세요"
                     f"(아직 안 쓴 틀: {', '.join(unused) or '없음'}). {INSTEAD}")
    for layout, places in _repeated([(at, [told for place, told in layouts if place == where]) for at, where, _ in asked]).items():
        lines.append(f"{MARK} {', '.join(places)}: 같은 장면 짜임 '{layout}'을 씁니다. 사람 수, dialogue_layout(row, column), "
                     f"scene의 title·board·back을 바꾸거나 together를 빼서 다르게 보이게 해 주세요. {INSTEAD}")
    return lines

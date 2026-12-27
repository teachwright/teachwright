"""시험지 그림 묶음(assets/exam-figures.pack)에서 인물·소품·실험 기구 그림을 이름으로 꺼낸다. 표준 라이브러리만 쓴다.

    python fill_exam_people.py            # 묶음마다 그림 이름, 한글 이름, 보는 쪽
    python fill_exam_people.py lab        # 한 묶음만

이름은 dialogue의 figure("boyA_talk")와 picture의 file("beaker")에 그대로 적는다. 묶음은 zip 형식이고 확장자만 .pack이다.
묶음은 문항 스킬에만 들어 있다. 묶음 만들기는 저장소의 tools/make_exam_figures.py가 한다.
"""

from __future__ import annotations

import json
import sys
import zipfile
from functools import lru_cache
from pathlib import Path

from fill_hwpx import FillError

HERE = Path(__file__).resolve().parent
PACK_NAME = "exam-figures.pack"
PACK_PLACES = (HERE.parent / "assets" / PACK_NAME,                                        # 스킬 안
               HERE.parents[1] / "skills" / "assessment-items" / "assets" / PACK_NAME)    # 저장소
GROUPS = {"students": "학생", "teachers": "교사·사회자·강연자", "people": "기자·해설자·연구원·시민",
          "kings_old": "삼국~고려 인물", "kings_joseon": "조선·대한제국 인물", "folk": "농민·선비·승려·여성",
          "props": "소품", "lab": "실험 기구", "scenes": "배경과 여럿이 앉은 장면"}
LOOKS = {"left": "왼쪽을 봄", "right": "오른쪽을 봄", "front": "앞을 봄"}
# 예전 이름과 이름을 안 적은 사람의 그림. (왼쪽 자리에 설 때, 오른쪽 자리에 설 때): 서로 마주 보게 고른다
ALIASES = {"student_m1": ("boy_right", "boyD_talk"), "student_f1": ("girl_right", "girlC_talk"),
           "student_m2": ("boyC_talk", "boy_left"), "student_f2": ("girlD_talk", "girl_left"),
           "teacher_f": ("teacherG_talk", "teacherE_talk"), "teacher_m": ("teacherF_talk", "teacherH_talk"),
           "elder_m": ("citizenB_talk", "citizenB_talk"), "elder_f": ("citizenA_talk", "citizenA_talk")}
DEFAULTS = ("student_m1", "student_f1", "student_m2", "student_f2")


def pack_path() -> Path | None:
    return next((path for path in PACK_PLACES if path.is_file()), None)


@lru_cache(maxsize=1)
def figures() -> dict[str, dict]:
    """그림 이름 → {"group", "name", "size", 인물이면 "look"과 "head"}. 묶음이 없으면 빈 사전."""
    path = pack_path()
    if path is None:
        return {}
    try:
        with zipfile.ZipFile(path) as archive:
            return json.loads(archive.read("index.json").decode("utf-8"))
    except (OSError, KeyError, ValueError, zipfile.BadZipFile) as error:
        raise FillError(f"그림 묶음 {PACK_NAME}을 읽을 수 없음 ({error})") from error


def packed(name: str) -> Path:
    """묶음 안 그림을 가리키는 경로. 실제 파일이 아니라 read_packed가 알아보는 표시다."""
    path = pack_path()
    if path is None:
        raise FillError(f"이 스킬에는 그림 묶음 {PACK_NAME}이 없음. 그림 파일을 받아 주세요")
    return path / f"{name}.png"


def is_packed(path: Path) -> bool:
    return PACK_NAME in (parent.name for parent in path.parents)


def read_packed(path: Path) -> bytes:
    pack = next(parent for parent in path.parents if parent.name == PACK_NAME)
    try:
        with zipfile.ZipFile(pack) as archive:
            return archive.read(path.relative_to(pack).as_posix())
    except (OSError, KeyError, zipfile.BadZipFile) as error:
        raise FillError(f"그림 묶음에서 {path.name}을 꺼낼 수 없음 ({error})") from error


def is_person(name: str) -> bool:
    return "head" in figures().get(name, {})


def stand_in(name: str, on_right: bool) -> str:
    """예전 이름이면 선 자리에 맞는 그림 이름으로 바꾼다. 다른 이름은 그대로."""
    return ALIASES[name][on_right] if name in ALIASES else name


def person_of(name: str) -> str:
    """같은 사람이면 같은 이름 ("학생 가 · 손들기" → "학생 가")."""
    return figures().get(name, {}).get("name", name).split(" · ")[0]


def chosen(people: list[dict]) -> set[str]:
    """사람들에게 적어 둔 그림 이름."""
    half = len(people) / 2
    return {stand_in(str(one["figure"]), place >= half) for place, one in enumerate(people) if one.get("figure")}


def _spare(on_right: bool) -> list[str]:
    """기본 그림이 모자랄 때 쓰는 동복 입은 학생. 상대를 보는 그림만, 말하는 몸짓을 먼저."""
    look, poses = "left" if on_right else "right", ("talk", "raise", "think", "listen")
    found = [name for name, one in figures().items() if one["group"] == "students" and one["look"] == look and "summer" not in name]
    return sorted((name for name in found if name.endswith(poses)), key=lambda name: poses.index(name.rpartition("_")[2]))


def cast(people: list[dict], taken: frozenset[str] | set[str] = frozenset()) -> list[dict]:
    """사람마다 쓸 그림(figure)을 정한다. 안 적은 사람에게는 이 문항의 다른 사람이나 다른 문항(taken)과 겹치지 않는 학생을 준다."""
    half, used = len(people) / 2, chosen(people)
    others, last, made = {person_of(name) for name in taken}, "", []
    for place, one in enumerate(people):
        side = place >= half
        if one.get("figure"):
            figure = stand_in(str(one["figure"]), side)
        else:
            defaults = [stand_in(name, side) for name in DEFAULTS]
            choices, here = list(dict.fromkeys([*defaults, *_spare(side)])), {person_of(name) for name in used}
            free = [name for name in choices if name not in used and person_of(name) not in here]
            # 안 쓴 그림, 안 나온 사람, 기본 그림 차례. 기본 그림이 모자라면 앞사람과 성별이 다른 학생부터 고른다
            figure = min(free, default=choices[0], key=lambda name: (
                name in taken, person_of(name) in others, name not in defaults, name not in defaults and name[:3] == last[:3], choices.index(name)))
            used.add(figure)
        last = figure
        made.append({**one, "figure": figure})
    return made


def listing(group: str | None = None) -> str:
    lines = []
    for key, title in GROUPS.items():
        if group in (None, key):
            lines.append(f"[{key}] {title}")
            lines += [f"  {name}: {one['name']}" + (f" ({LOOKS[one['look']]})" if "look" in one else "")
                      for name, one in figures().items() if one["group"] == key]
    return "\n".join(lines)


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    group = sys.argv[1] if len(sys.argv) > 1 else None
    if len(sys.argv) > 2 or group not in (None, *GROUPS):
        print(f"묶음 이름은 {', '.join(GROUPS)} 가운데 하나", file=sys.stderr)
        return 2
    print(listing(group))
    return 0


if __name__ == "__main__":
    sys.exit(main())

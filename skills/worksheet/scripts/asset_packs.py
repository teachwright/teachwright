"""학습지 그림 묶음(assets/packs/*.pack)에서 필요한 파일만 꺼내 쓴다. 표준 라이브러리만 쓴다.

그림 수백 장을 스킬 파일로 하나씩 두면 스킬 파일 수 상한(200개)을 넘으므로 묶음 하나로 둔다.
묶음은 zip 형식이고 확장자만 .pack 이다(claude.ai 는 스킬 zip 안에 .zip 이 있으면 받지 않는다).
묶음이 없으면 None 을 돌려준다(부르는 쪽이 그 디자인·그림을 건너뛰고 알린다).

묶음: d4(4세대 디자인 사전·쪽 배경) · scenes(장면 쪽 배경) · mascot(마스코트 몇 장)
      · art(그림 전체) · d4-thumbs(디자인 미리보기, 고를 때 보는 그림) — 이 둘은 플러그인 배포물에만 있다
꺼낸 그림은 임시 폴더(묶음 크기·시각으로 이름 지은 폴더)에 두고 다시 쓴다.
"""
from __future__ import annotations

import json
import os
import re
import tempfile
import zipfile
from functools import lru_cache
from pathlib import Path

PACKS = Path(__file__).resolve().parent.parent / "assets" / "packs"
PACK_NAME = re.compile(r"^[a-z0-9][a-z0-9-]{0,30}$")
MEMBER_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]*(/[A-Za-z0-9][A-Za-z0-9_.-]*)*$")
CACHE_FOLDER = "teachwright-worksheet-packs"


def pack_path(name: str) -> Path | None:
    """묶음 파일 경로. 이름이 틀리거나 파일이 없으면 None."""
    if not PACK_NAME.match(str(name or "")):
        return None
    paths = (PACKS / f"{name}{suffix}" for suffix in (".zip", ".pack"))      # claude.ai 는 zip 안의 zip 을 받지 않아 .pack 으로 싣는다
    return next((path for path in paths if path.is_file()), None)


def has(name: str) -> bool:
    return pack_path(name) is not None


@lru_cache(maxsize=None)
def _names(path: str, stamp: tuple) -> frozenset:
    with zipfile.ZipFile(path) as archive:
        return frozenset(n for n in archive.namelist() if MEMBER_NAME.match(n) and ".." not in n)


def _stamp(path: Path) -> tuple:
    info = path.stat()
    return info.st_size, info.st_mtime_ns


def names(name: str) -> frozenset:
    """묶음에 든 파일 이름. 묶음이 없거나 못 읽으면 빈 집합."""
    path = pack_path(name)
    if not path:
        return frozenset()
    try:
        return _names(str(path), _stamp(path))
    except (OSError, zipfile.BadZipFile):
        return frozenset()


def read(name: str, member: str) -> bytes | None:
    """묶음 안 파일의 내용. 없으면 None."""
    if member not in names(name):
        return None
    try:
        with zipfile.ZipFile(pack_path(name)) as archive:
            return archive.read(member)
    except (OSError, KeyError, zipfile.BadZipFile):
        return None


def read_json(name: str, member: str):
    """묶음 안 JSON. 없거나 못 읽으면 None."""
    data = read(name, member)
    if data is None:
        return None
    try:
        return json.loads(data.decode("utf-8-sig"))
    except ValueError:
        return None


def _cache_dir(name: str) -> Path:
    size, mtime = _stamp(pack_path(name))
    return Path(tempfile.gettempdir()) / CACHE_FOLDER / f"{name}-{size:x}-{mtime:x}"


def extract(name: str, member: str) -> Path | None:
    """묶음 안 파일 하나를 임시 폴더에 꺼내 그 경로를 돌려준다(이미 꺼냈으면 그대로). 없으면 None."""
    data = read(name, member)
    if data is None:
        return None
    target = _cache_dir(name) / member
    try:
        if target.is_file() and target.stat().st_size == len(data):
            return target
        target.parent.mkdir(parents=True, exist_ok=True)
        partial = target.with_name(f"{target.name}.{os.getpid()}.part")
        partial.write_bytes(data)
        os.replace(partial, target)
    except OSError:
        return None
    return target


def art_folder() -> Path | None:
    """마스코트·소품 그림 폴더(묶음에서 꺼낸 것): 그림 전체 묶음(art)이 있으면 그것, 없으면 작은 묶음(mascot). 없으면 None."""
    return extract_all("art") or extract_all("mascot")


def extract_all(name: str) -> Path | None:
    """묶음 전체를 임시 폴더에 꺼내 그 폴더를 돌려준다(그림 폴더를 통째로 넘길 때). 묶음이 없으면 None."""
    members = sorted(names(name))
    if not members or any(extract(name, member) is None for member in members):
        return None
    return _cache_dir(name)

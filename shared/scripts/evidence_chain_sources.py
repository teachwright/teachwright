"""근거 사슬 보고서의 성취기준 조회 자료 고르기. 표준 라이브러리만 쓴다.

우선순위 (먼저 있는 하나만 쓴다):
1. --lookup: MCP get_standard 결과를 저장한 JSON (조회한 코드만 담으므로 없는 코드는 "확인 필요")
2. 저장소 데이터: data/kr/2022 의 standards.json (--data, TEACHWRIGHT_DATA, 저장소 경로)
3. 스킬 묶음 안: references/curriculum/2022/*.md (shared/curriculum/2022 를 묶음에 실은 것)
4. 없음: 코드만 점검하고 원문·출처는 "확인 필요"
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from evidence_chain_scan import DEFAULT_NOTICES, Catalog, DataError, load_catalog, normalize_code, prefix_of

LEVEL_IDS = {"초등학교": "elementary", "중학교": "middle", "고등학교": "high",
             "elementary": "elementary", "middle": "middle", "high": "high"}
MARKDOWN_ORIGIN = "스킬 묶음 성취기준 원문(references/curriculum/2022)"
NONE_ORIGIN = "없음 — 코드만 점검 (원문·출처 확인 필요)"
MAX_LOOKUP_BYTES = 16 * 1024 * 1024
MARKDOWN_ROW = re.compile(r"^\| (\[[^\]|]+\]) \| (.*) \|$")
NOTICE_PATTERN = re.compile(r"(?:교육부|국가교육위원회) 고시 제[0-9]{4}-[0-9]+호")


def _catalog(items: list[dict], notices: tuple[str, ...], complete: bool, origin: str) -> Catalog:
    standards: dict[str, list[dict]] = {}
    for item in items:
        standards.setdefault(normalize_code(item["code"]), []).append(item)
    prefixes = frozenset(prefix_of(found[0]["code"]) for found in standards.values()) - {""}
    return Catalog(standards, prefixes, notices, {}, complete, origin)


def empty_catalog() -> Catalog:
    return _catalog([], DEFAULT_NOTICES, False, NONE_ORIGIN)


def _markdown_items(path: Path) -> list[dict]:
    """과목 파일 하나: 머리 "# 2022 개정 / 중학교 / 과학 / 과학" 과 "| [코드] | 문장 |" 표."""
    lines = path.read_text(encoding="utf-8").splitlines()
    head = lines[0].lstrip("# ").split(" / ") if lines else []
    if len(head) < 3 or head[1] not in LEVEL_IDS:
        raise DataError(f"성취기준 마크다운 머리 형식이 맞지 않습니다: {path.name}")
    level, subject = LEVEL_IDS[head[1]], head[-1]
    return [{"code": match.group(1), "statement": match.group(2), "schoolLevel": level, "subject": subject,
             "source": {"document": None}}
            for match in map(MARKDOWN_ROW.match, lines) if match]


def load_markdown(folder: Path) -> Catalog:
    """스킬 묶음의 references/curriculum/2022 (INDEX.md 와 elementary·middle·high 의 과목 파일)."""
    folder = Path(folder)
    index = folder / "INDEX.md"
    if not index.is_file():
        raise DataError(f"성취기준 원문 색인(INDEX.md)이 없습니다: {folder}")
    source_line = next((line for line in index.read_text(encoding="utf-8").splitlines() if "원문:" in line), "")
    notices = tuple(NOTICE_PATTERN.findall(source_line.split("원문:", 1)[-1])) or DEFAULT_NOTICES
    items = [item for level in ("elementary", "middle", "high")
             for path in sorted((folder / level).glob("*.md")) for item in _markdown_items(path)]
    if not items:
        raise DataError(f"성취기준 원문 파일에서 성취기준을 찾지 못했습니다: {folder}")
    return _catalog(items, notices, True, MARKDOWN_ORIGIN)


def _lookup_standards(data: object) -> list[dict]:
    """get_standard 결과({standards: [...]})나 그 목록, 성취기준 dict 목록을 모두 받는다."""
    if isinstance(data, list):
        return [item for element in data for item in _lookup_standards(element)]
    if isinstance(data, dict) and isinstance(data.get("standards"), list):
        return _lookup_standards(data["standards"])
    if isinstance(data, dict) and "code" in data and "statement" in data:
        return [data]
    return []


def load_lookup(path: Path) -> Catalog:
    path = Path(path)
    if not path.is_file():
        raise DataError(f"조회 결과 파일이 없습니다: {path}")
    if path.stat().st_size > MAX_LOOKUP_BYTES:
        raise DataError(f"조회 결과 파일이 너무 큽니다(16MB 넘음): {path.name}")
    try:
        found = _lookup_standards(json.loads(path.read_text(encoding="utf-8-sig")))
    except (OSError, ValueError) as error:
        raise DataError(f"조회 결과를 읽을 수 없습니다: {path.name} ({error})") from error
    if not found or not all(isinstance(item["code"], str) and isinstance(item["statement"], str) for item in found):
        raise DataError(f"조회 결과에서 성취기준(code·statement)을 찾지 못했습니다: {path.name}. "
                        "MCP get_standard 결과를 그대로 저장해 주세요.")
    items = [{"code": item["code"], "statement": item["statement"],
              "schoolLevel": LEVEL_IDS.get(str(item.get("schoolLevel"))), "subject": item.get("subject"),
              "source": {"document": item.get("sourceDocument")}} for item in found]
    return _catalog(items, DEFAULT_NOTICES, False, f"MCP 조회 결과({path.name})")


def resolve_catalog(lookup: Path | None, data: Path | None, data_candidates: list[Path],
                    markdown_candidates: list[Path]) -> Catalog:
    """우선순위대로 조회 자료를 고른다. 명시한 --lookup·--data 가 없으면 오류, 나머지 후보는 있는 것만 쓴다."""
    if lookup is not None:
        return load_lookup(lookup)
    if data is not None:
        return load_catalog(data)
    for folder in data_candidates:
        if (folder / "standards.json").is_file():
            return load_catalog(folder)
    for folder in markdown_candidates:
        if (folder / "INDEX.md").is_file():
            return load_markdown(folder)
    return empty_catalog()

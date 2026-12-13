"""근거 사슬 결과를 A4 세로 한 장 hwpx 로 만든다 (make_hwpx 를 그대로 쓴다).

한 장을 넘지 않게 표는 MAX_ROWS 행, 점검 결과는 MAX_FINDINGS 줄까지만 싣고 넘친 수를 적는다 (전부는 --json).
세특 문장은 옮기지 않는다 (코드·줄 번호·낱말만 싣는다).
"""

from __future__ import annotations

from pathlib import Path

from make_hwpx import build_hwpx

STAGE_LABELS = {"design": "단원 설계", "rubric": "루브릭", "items": "문항", "record": "세특"}
SEVERITY_LABELS = {"error": "오류", "warn": "경고", "info": "정보"}
LEVEL_LABELS = {"elementary": "초등학교", "middle": "중학교", "high": "고등학교"}
MAX_ROWS = 12
MAX_FINDINGS = 8
SUMMARY_CHARS = 30
MAX_SHOWN_LINES = 2
MISSING_FILL = "#F6D5D5"
DATE_WARNING = "주의: 날짜"
TITLE = "단원 근거 사슬 보고서"
LEGEND = ("● 코드 있음(줄 번호)  △ 코드 없이 성취기준 낱말로 이어짐(추정)  ✕ 끊김  — 문서 받지 않음. "
          "규칙으로 찾은 결과이며, 고칠지와 성취수준 판단은 교사가 합니다.")


def cell_text(cell: dict) -> str:
    status = cell["status"]
    if status == "code":
        lines = cell["lines"]
        shown = "·".join(str(line) for line in lines[:MAX_SHOWN_LINES]) + ("…" if len(lines) > MAX_SHOWN_LINES else "")
        return f"● {shown}줄"
    if status == "words":
        return "△ " + "·".join(cell["words"][:2])
    return "✕" if status == "missing" else "—"


def _summary_text(row: dict) -> str:
    if row.get("verified") is None and not row["known"]:
        return "(원문 확인 필요)"
    if not row["known"]:
        return "(2022 데이터에 없음)"
    statement = row["statement"]
    return statement if len(statement) <= SUMMARY_CHARS else statement[: SUMMARY_CHARS - 1] + "…"


def _stage_cell(cell: dict) -> dict:
    made = {"text": cell_text(cell), "size": "small"}
    if cell["status"] == "missing":
        made["fill"] = MISSING_FILL
    return made


def _keep(count: int, limit: int, must: list[int]) -> list[int]:
    """0..count-1 가운데 limit 개를 차례대로 고른다. must 는 꼭 넣고 나머지는 앞에서부터 채운다."""
    chosen = set(must[:limit])
    for index in range(count):
        if len(chosen) >= limit:
            break
        chosen.add(index)
    return sorted(chosen)


# 넘칠 때도 표에 꼭 싣는 행: 데이터에 없거나 학교급이 섞인 코드 (끊김은 표의 ✕ 로 이미 보인다)
PROBLEM_KINDS = ("unknown_code", "school_level_mix")


def _table(result: dict) -> dict:
    rows = result["rows"]
    problems = {f["code"] for f in result["findings"] if f["kind"] in PROBLEM_KINDS}
    picked = _keep(len(rows), MAX_ROWS, [index for index, row in enumerate(rows) if row["code"] in problems])
    body = [[{"text": row["code"], "size": "small", "bold": True},
             {"text": _summary_text(row), "size": "small", "align": "left"},
             *(_stage_cell(row["cells"][stage]) for stage in STAGE_LABELS)] for row in (rows[i] for i in picked)]
    header = ["코드", "성취기준(요약)", *STAGE_LABELS.values()]
    return {"type": "table", "header": header, "rows": body, "widths": [1.5, 3.6, 1.1, 1.1, 1.1, 1.3], "gap": "small"}


def counts_line(result: dict) -> str:
    """보이는 줄(한 코드의 끊김은 한 줄) 기준의 개수. JSON summary 는 단계별 건수다."""
    shown = merged_findings(result["findings"], result["base"])
    counts = " · ".join(f"{label} {sum(f['severity'] == severity for f in shown)}"
                        for severity, label in SEVERITY_LABELS.items())
    return f"코드 {result['summary']['codes']}개 · {counts}"


def _intro(result: dict, names: dict[str, str]) -> str:
    level = LEVEL_LABELS.get(result["school_level"] or "", "정하지 않음")
    given = ", ".join(f"{STAGE_LABELS[stage]}({names[stage]})" if stage in names else STAGE_LABELS[stage]
                      for stage in result["stages"])
    return f"문서: {given} · 기준: {STAGE_LABELS[result['base']]} · 학교급: {level} · {counts_line(result)}"


def merged_findings(findings: list[dict], base: str) -> list[dict]:
    """한 코드의 끊김(단계마다 한 건)을 한 줄로 합친다: "… 루브릭·세특에서 끊김"."""
    merged: list[dict] = []
    broken: dict[str, dict] = {}
    for finding in findings:
        if finding["kind"] != "broken_chain":
            merged.append(finding)
            continue
        if finding["code"] not in broken:
            broken[finding["code"]] = {**finding, "stages": []}
            merged.append(broken[finding["code"]])
        broken[finding["code"]]["stages"].append(STAGE_LABELS[finding["stage"]])
    for line in broken.values():
        line["message"] = f"{line['code']} {STAGE_LABELS[base]}에 있으나 {'·'.join(line['stages'])}에서 끊김"
    return merged


def _findings_blocks(result: dict) -> list[dict]:
    blocks: list[dict] = [{"type": "heading", "text": "점검 결과", "level": 2}]
    findings = merged_findings(result["findings"], result["base"])
    if not findings:
        return blocks + [{"type": "paragraph", "text": "끊긴 곳이 없습니다.", "size": "small"}]
    first_of_kind = list({f["kind"]: index for index, f in reversed(list(enumerate(findings)))}.values())
    picked = _keep(len(findings), MAX_FINDINGS, sorted(first_of_kind))
    items = [f"[{SEVERITY_LABELS[findings[i]['severity']]}] {findings[i]['message']}" for i in picked]
    if len(findings) > len(picked):
        items.append(f"외 {len(findings) - len(picked)}건 (--json 결과에 전부 있음)")
    return blocks + [{"type": "bullets", "items": items}]


def _source_blocks(result: dict) -> list[dict]:
    books = list(dict.fromkeys(row["source"] for row in result["rows"] if row["source"]))
    levels = list(dict.fromkeys(row["level_source"] for row in result["rows"] if row["level_source"]))
    lines = [f"점검 자료: {result.get('data_origin', '')}",
             f"성취기준: {' · '.join(result['notices'])}" + (f" {', '.join(books)}" if books else "")]
    if levels:
        lines.append(f"성취수준: {'; '.join(levels)}")
    return [{"type": "heading", "text": "출처", "level": 2},
            *({"type": "paragraph", "text": line, "size": "small"} for line in lines)]


def report_spec(result: dict, names: dict[str, str]) -> dict:
    """make_hwpx 입력 JSON. names 는 단계별 파일 이름(보고서 머리에 적는다)."""
    blocks: list[dict] = [{"type": "paragraph", "text": _intro(result, names), "size": "small"}, _table(result)]
    hidden = len(result["rows"]) - MAX_ROWS
    if hidden > 0:
        blocks.append({"type": "paragraph", "text": f"표에 싣지 못한 코드 외 {hidden}개는 --json 결과에 있습니다.",
                       "size": "small"})
    blocks += _findings_blocks(result) + _source_blocks(result)
    blocks.append({"type": "paragraph", "text": LEGEND, "size": "small"})
    return {"title": TITLE, "margins": "narrow", "page": "compact", "orientation": "portrait", "blocks": blocks}


def write_report(result: dict, path: Path, names: dict[str, str]) -> list[str]:
    """보고서 hwpx 를 쓰고 표기 경고 목록을 돌려준다.

    이 보고서는 날짜를 쓰지 않는다. make_hwpx 의 날짜 표기 경고는 고시 번호("제2024-3호")나 파일 이름을
    날짜로 잘못 본 것이라 뺀다.
    """
    warnings = build_hwpx(report_spec(result, names), Path(path))
    return [warning for warning in warnings if not warning.startswith(DATE_WARNING)]

"""한 단원의 근거 사슬 보고서: 성취기준 → 단원 설계 → 루브릭 → 문항 → 세특이 같은 코드로 이어졌는지 본다.

규칙만 쓴다 (LLM·난수 없음). 같은 입력이면 늘 같은 결과다. 문서를 고치지 않고, 성취수준을 판정하지 않는다.
설계: docs/superpowers/specs/2026-12-11-evidence-chain-design.md

사용법:
    python evidence_chain.py --design 단원설계.hwpx --rubric 루브릭.hwpx --items 문항.hwpx --record 세특.txt \
        [--school-level middle] [--data data/kr/2022] -o 근거사슬.hwpx [--json 결과.json]
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from evidence_chain_report import counts_line, merged_findings, write_report
from evidence_chain_scan import (
    Catalog, CodeHit, DataError, find_codes, is_2015_prefix, read_lines, school_level_of)
from evidence_chain_sources import resolve_catalog
from evidence_chain_words import linked_words, sentences, statement_words  # noqa: F401  (statement_words 다시 내보냄)

STAGES = {"design": "단원 설계", "rubric": "루브릭", "items": "문항", "record": "세특"}
LEVEL_LABELS = {"elementary": "초등학교", "middle": "중학교", "high": "고등학교"}
SEVERITY_ORDER = {"error": 0, "warn": 1, "info": 2}
KIND_ORDER = ("no_base_codes", "unknown_code", "broken_chain", "school_level_mix", "extra_code", "unchecked_code",
              "record_without_code")
SEVERITY_LABELS = {"error": "오류", "warn": "경고", "info": "정보"}
SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_DATA = SCRIPT_DIR.parents[1] / "data" / "kr" / "2022"          # 저장소 안: shared/scripts → data/kr/2022
BUNDLE_MARKDOWN = SCRIPT_DIR.parent / "references" / "curriculum" / "2022"  # 스킬 묶음 안: scripts → references
NOTICE = "규칙으로 찾은 결과입니다. △ 는 코드 없이 낱말로 이은 추정이며, 고칠지와 성취수준 판단은 교사가 합니다."


def _cell(stage: str, given: list[str], lines: list[int], words: list[str]) -> dict:
    if stage not in given:
        return {"status": "absent"}
    if lines:
        return {"status": "code", "lines": lines}
    if words:
        return {"status": "words", "words": words}
    return {"status": "missing"}


def _joined(values: list[str | None]) -> str | None:
    unique = list(dict.fromkeys(value for value in values if value))
    return ", ".join(unique) if unique else None


def _row(key: str, hits: dict[str, list[CodeHit]], given: list[str], catalog: Catalog,
         record_sentences: list[str] | None) -> dict:
    """견주기용 코드(key) 하나의 행. 표기가 달라도(대시 종류·Ⅰ/I) 같은 코드면 한 행이다."""
    code = next(hit.code for stage in given for hit in hits[stage] if hit.key == key)
    standards = catalog.standards.get(key) or []
    statements = [standard["statement"] for standard in standards]
    cells = {}
    for stage in STAGES:
        lines = sorted({hit.line for hit in hits.get(stage, []) if hit.key == key})
        words: list[str] = []
        if stage == "record" and not lines and statements and record_sentences is not None:
            words = linked_words(statements, record_sentences)
        cells[stage] = _cell(stage, given, lines, words)
    return {
        "code": code, "known": bool(standards), "verified": True if standards else (False if catalog.complete else None),
        "statement": statements[0] if statements else None,
        "school_level": school_level_of(code, standards), "subject": _joined([s.get("subject") for s in standards]),
        "source": _joined([s["source"]["document"] for s in standards]),
        "level_source": catalog.level_sources.get(key), "cells": cells,
    }


def _reference_level(rows: list[dict], base: str, school_level: str | None) -> str | None:
    """기준 학교급: 준 값, 아니면 기준 단계에 있는 (데이터에 있는) 코드의 가장 많은 학교급 (같으면 먼저 나온 것)."""
    if school_level:
        return school_level
    counts: dict[str, int] = {}
    for row in rows:
        if row["verified"] is not False and row["school_level"] and row["cells"][base]["status"] == "code":
            counts[row["school_level"]] = counts.get(row["school_level"], 0) + 1
    return max(counts, key=lambda level: counts[level]) if counts else None


def _finding(kind: str, severity: str, message: str, code: str | None = None, stage: str | None = None) -> dict:
    return {"kind": kind, "severity": severity, "code": code, "stage": stage, "message": message}


def _unknown_finding(row: dict, given: list[str], catalog: Catalog) -> dict:
    code, cells = row["code"], row["cells"]
    stage = next(stage for stage in given if cells[stage]["status"] == "code")
    line = cells[stage]["lines"][0]
    old = " 2015 개정 코드일 수 있습니다." if is_2015_prefix(code, catalog) else ""
    message = f"{code} 2022 데이터에 없는 코드 ({STAGES[stage]} {line}줄) — 고시 출처를 댈 수 없음.{old}"
    return _finding("unknown_code", "error", message, code, stage)


def _row_findings(row: dict, base: str, given: list[str], catalog: Catalog, reference: str | None) -> list[dict]:
    """없는 코드는 그것만 알린다 (끊김·덧붙음으로 두 번 세지 않는다). 확인하지 못한 코드는 사슬만 본다."""
    if row["verified"] is False:
        return [_unknown_finding(row, given, catalog)]
    code, cells = row["code"], row["cells"]
    found: list[dict] = []
    if cells[base]["status"] == "code":
        for stage in given:
            if stage != base and cells[stage]["status"] == "missing":
                message = f"{code} {STAGES[base]}에 있으나 {STAGES[stage]}에서 끊김"
                found.append(_finding("broken_chain", "error", message, code, stage))
    else:
        where = "·".join(STAGES[stage] for stage in given if cells[stage]["status"] == "code")
        found.append(_finding("extra_code", "warn", f"{code} {STAGES[base]}에 없고 {where}에만 있음", code))
    if reference and row["school_level"] and row["school_level"] != reference:
        message = (f"{code} 학교급이 섞임: {LEVEL_LABELS.get(row['school_level'], row['school_level'])}"
                   f" (기준 {LEVEL_LABELS.get(reference, reference)})")
        found.append(_finding("school_level_mix", "warn", message, code))
    return found


def _chain_findings(rows: list[dict], base: str, given: list[str], hits: dict[str, list[CodeHit]],
                    catalog: Catalog, reference: str | None) -> list[dict]:
    findings = [finding for row in rows for finding in _row_findings(row, base, given, catalog, reference)]
    unchecked = [row["code"] for row in rows if row["verified"] is None]
    if unchecked:
        message = (f"코드 {len(unchecked)}개는 점검 자료에 없어 원문·출처 확인 필요: "
                   f"{', '.join(unchecked[:6])}{' 외' if len(unchecked) > 6 else ''}")
        findings.append(_finding("unchecked_code", "info", message))
    if not any(hit.known or not catalog.complete for hit in hits[base]):
        message = f"{STAGES[base]}에서 2022 성취기준 코드를 찾지 못해 사슬을 점검할 수 없습니다 (코드를 [9과05-01] 꼴로 적어 주세요)"
        findings.append(_finding("no_base_codes", "error", message, stage=base))
    elif "record" in given and not hits["record"]:
        findings.append(_finding("record_without_code", "info",
                                 "세특에 코드가 없어 성취기준 문장의 낱말로 이었습니다 (△, 추정)", stage="record"))
    return findings


def _sort_findings(findings: list[dict], order: list[str]) -> list[dict]:
    stage_order = list(STAGES)
    return sorted(findings, key=lambda f: (SEVERITY_ORDER[f["severity"]], KIND_ORDER.index(f["kind"]),
                                           order.index(f["code"]) if f["code"] in order else -1,
                                           stage_order.index(f["stage"]) if f["stage"] else -1))


def _summary(rows: list[dict], findings: list[dict]) -> dict:
    count = lambda severity: sum(f["severity"] == severity for f in findings)  # noqa: E731
    return {"codes": len(rows), "errors": count("error"), "warnings": count("warn"), "infos": count("info")}


def check_chain(texts: dict[str, list[str]], catalog: Catalog, school_level: str | None) -> dict:
    """단계별 글 줄({design|rubric|items|record: 줄 목록})을 받아 코드 × 단계 사슬과 점검 결과를 돌려준다."""
    given = [stage for stage in STAGES if stage in texts]
    if not given:
        raise ValueError("문서를 하나 이상 주세요 (--design, --rubric, --items, --record)")
    base = given[0]
    hits = {stage: find_codes(texts[stage], catalog) for stage in given}
    keys = list(dict.fromkeys(hit.key for stage in given for hit in hits[stage]))
    record_sentences = sentences(texts["record"]) if "record" in given else None
    rows = [_row(key, hits, given, catalog, record_sentences) for key in keys]
    reference = _reference_level(rows, base, school_level)
    findings = _chain_findings(rows, base, given, hits, catalog, reference)
    findings = _sort_findings(findings, [row["code"] for row in rows])
    return {"stages": given, "base": base, "school_level": reference, "rows": rows, "findings": findings,
            "summary": _summary(rows, findings), "notices": list(catalog.notices), "data_origin": catalog.origin,
            "notice": NOTICE}


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="evidence_chain.py", description="한 단원 문서의 성취기준 코드 사슬 보고서(hwpx)")
    for stage, label in STAGES.items():
        parser.add_argument(f"--{stage}", type=Path, help=f"{label} 문서 (.hwpx/.txt/.md)")
    parser.add_argument("--school-level", choices=tuple(LEVEL_LABELS), help="기준 학교급")
    parser.add_argument("--lookup", type=Path, help="MCP get_standard 결과를 저장한 JSON (있으면 이것을 먼저 쓴다)")
    parser.add_argument("--data", type=Path, help="standards.json 이 있는 폴더 (기본: 저장소 data/kr/2022)")
    parser.add_argument("-o", "--output", type=Path, required=True, help="보고서 hwpx 경로")
    parser.add_argument("--json", type=Path, help="같은 결과를 JSON 으로도 쓸 경로")
    return parser


def _catalog_for(args: argparse.Namespace) -> Catalog:
    """조회 자료: --lookup → --data → TEACHWRIGHT_DATA → 저장소 data/kr/2022 → 스킬 묶음 마크다운 → 없음."""
    env = os.environ.get("TEACHWRIGHT_DATA")
    data_candidates = [*([Path(env)] if env else []), DEFAULT_DATA]
    return resolve_catalog(args.lookup, args.data, data_candidates, [BUNDLE_MARKDOWN])


def _summary_lines(result: dict, output: Path) -> list[str]:
    lines = [f"완료: {output}", f"점검 자료: {result['data_origin']}", counts_line(result)]
    findings = merged_findings(result["findings"], result["base"])
    return lines + [f"[{SEVERITY_LABELS[f['severity']]}] {f['message']}" for f in findings]


def _refuse_overwriting_inputs(inputs: list[Path], outputs: list[Path]) -> None:
    """결과 파일이 입력 문서나 다른 결과와 같은 경로면 멈춘다 (이 도구는 문서를 고치지 않는다)."""
    seen = {path.resolve() for path in inputs}
    for path in outputs:
        resolved = path.resolve()
        if resolved in seen:
            raise DataError(f"결과 경로가 입력 문서나 다른 결과와 같습니다: {path}. 다른 이름을 주세요.")
        seen.add(resolved)


def _run(args: argparse.Namespace) -> list[str]:
    paths = {stage: getattr(args, stage) for stage in STAGES if getattr(args, stage) is not None}
    inputs = [*paths.values(), *([args.lookup] if args.lookup else [])]
    _refuse_overwriting_inputs(inputs, [args.output, *([args.json] if args.json else [])])
    catalog = _catalog_for(args)
    texts = {stage: read_lines(path) for stage, path in paths.items()}
    result = check_chain(texts, catalog, args.school_level)
    warnings = write_report(result, args.output, {stage: path.name for stage, path in paths.items()})
    if args.json is not None:
        args.json.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return _summary_lines(result, args.output) + warnings


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):      # 윈도 기본 출력(cp949)이면 도구가 한글 알림을 읽지 못한다
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    parser = _parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exit_:
        return int(exit_.code or 0)
    if not any(getattr(args, stage) is not None for stage in STAGES):
        sys.stdout.write("문서를 하나 이상 주세요: --design, --rubric, --items, --record\n" + parser.format_usage())
        return 2
    try:
        lines = _run(args)
    except PermissionError as error:
        sys.stdout.write(f"파일을 열거나 쓸 수 없습니다: {error.filename} "
                         "(한글에서 열려 있으면 닫고 다시 실행해 주세요)\n")
        return 1
    except (DataError, ValueError, RuntimeError, OSError) as error:
        sys.stdout.write(f"오류: {error}\n")
        return 1
    sys.stdout.write("".join(f"{line}\n" for line in lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""학교 양식(hwpx)에서 채울 자리를 찾고, 용도가 정해진 자리에 학습지 내용을 채울 지시를 만든다.

핵심: 채울 자리는 이 스크립트가 정하고, AI 는 자리마다 용도(use)만 고른다.
AI 가 고르지 못했거나 틀린 용도를 주면 칸 이름 낱말 규칙으로 고른 용도로 되돌린다.
양식 파일은 고치지 않는다. 실제로 채우는 일은 fill_hwpx.py 가 한다.

사용법:
    python inspect_form.py 양식.hwpx [--out 자리.json]
        채울 자리 목록(JSON). AI 는 이 파일의 use 만 고쳐서 돌려준다. --out 이 없으면 화면에 낸다.
    python inspect_form.py 양식.hwpx --plan 자리.json --content 내용.json --out 지시.json [--who student|teacher]
        용도가 정해진 자리 + 학습지 내용 -> fill_hwpx.py 지시 파일. 기본은 학생용(정답을 넣지 않음).
    python inspect_form.py 양식.hwpx [--plan 자리.json] --blank --out 틀.hwpx
        고친 학습지를 다음에 쓸 양식으로 남긴다: 새로 채울 자리·학생 글·개인 정보 값을 비우고 틀만 남긴 새 hwpx.

내용.json 모양:
    {"title": "제목", "info": {"unit": "단원", "lesson": "차시", "subject": "교과"},
     "regions": {"3": {"text": "빈칸은 [[낱말]] 로", "answer": "교사용 정답"}}}

결과 파일은 인자로 준 경로에만 만든다. 이미 있는 파일은 덮어쓰지 않는다.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if not (SCRIPT_DIR / "fill_hwpx.py").exists():      # 저장소에서 직접 실행할 때
    sys.path.insert(0, str(SCRIPT_DIR.parents[2] / "shared" / "scripts"))

import fill_hwpx as fh  # noqa: E402
from inspect_form_fill import blank_fills, build_fills  # noqa: E402
from inspect_form_regions import (  # noqa: E402
    ALLOWED, USE_NAME, Region, find_regions, rule_use, table_dicts, where_of, with_rules)

USAGE = "사용법:" + (__doc__ or "").split("사용법:")[1].split("\n\n내용.json")[0]
WHO_CHOICES = ("student", "teacher")
WHY_MAX = 60


class UsageError(ValueError):
    """명령줄이 틀렸을 때."""


# ---------------------------------------------------------------- 계획(AI 답) 합치기

def _plan_entries(plan: object, notes: list[str]) -> dict[int, dict]:
    items = plan.get("regions") if isinstance(plan, dict) else None
    if not isinstance(items, list):
        raise fh.FillError('자리 파일에 "regions" 목록이 없음')
    found: dict[int, dict] = {}
    for item in items:
        number = item.get("id") if isinstance(item, dict) else None
        if isinstance(number, bool) or not isinstance(number, int):
            notes.append(f"번호(id)가 없는 항목은 받지 않음: {str(item)[:40]}")
            continue
        found[number] = item
    return found


def merge_plan(regions: list[Region], plan: object, notes: list[str]) -> list[Region]:
    """자리는 양식에서 다시 찾은 그대로, 용도는 그 자리에 허용된 값만 받는다. 아니면 규칙으로 고른 용도."""
    entries = _plan_entries(plan, notes)
    known = {region["id"] for region in regions}
    for number in sorted(set(entries) - known):
        notes.append(f"{number}번은 양식에서 찾은 자리 목록에 없어 받지 않음")
    merged = []
    for region in regions:
        item = entries.get(region["id"])
        rule = rule_use(region)
        if item is None or item.get("use") == rule["use"]:
            merged.append({**region, **rule, "by": "rule"})
            continue
        use = item.get("use")
        if isinstance(use, str) and use in ALLOWED[region["target"]["kind"]]:
            why = " ".join(str(item.get("why") or "").split())[:WHY_MAX] or "AI가 알아봄"
            merged.append({**region, "use": use, "sure": item.get("sure") is not False, "why": why, "by": "ai"})
            continue
        notes.append(f"{region['id']}번 '{region['label']}': 용도 {json.dumps(use, ensure_ascii=False)}은(는) 쓸 수 없어 "
                     f"규칙으로 고른 '{rule['use']}'(으)로 되돌림")
        merged.append({**region, **rule, "by": "rule"})
    return merged


# ---------------------------------------------------------------- 입출력

def _read_json(path: str, what: str) -> Any:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, ValueError) as error:
        raise fh.FillError(f"{what} 파일을 읽을 수 없음: {error}") from error


def _write_json(path: str, data: object) -> None:
    """새 파일로만 쓴다. 이미 있으면 덮어쓰지 않는다."""
    target = Path(path)
    if not target.parent.is_dir():
        raise fh.FillError(f"결과를 저장할 폴더가 없음: {target.parent}")
    try:
        with target.open("x", encoding="utf-8") as handle:
            handle.write(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
    except FileExistsError as error:
        raise fh.FillError(f"이미 있는 파일이라 덮어쓰지 않음: {target.name}. 다른 이름을 적어 주세요") from error


def _current_text(form: fh.Form, region: Region) -> str:
    target = region["target"]
    if target["kind"] not in ("para", "line"):
        return ""
    paragraph = next((p for p in form.paragraphs if p.cell is None and p.number == target["para"]), None)
    return paragraph.text[:120] if paragraph else ""


def plan_json(form: fh.Form, source: Path, regions: list[Region]) -> dict:
    """AI 에게 줄 자리 목록. AI 는 use 만 고친다."""
    rows = [{"id": r["id"], "where": where_of(r), "label": r["label"], "small": r.get("small", ""),
             "text": _current_text(form, r), "lines": r["lines"], "use": r["use"], "sure": r["sure"], "why": r["why"],
             "by": r["by"], "candidates": list(ALLOWED[r["target"]["kind"]])} for r in regions]
    return {"form": source.name, "uses": USE_NAME, "memo": fh.memo_count(form),
            "rule": "use 만 candidates 안에서 고른다. 자리(id)를 더하거나 빼지 않는다. 모르겠으면 keep.", "regions": rows}


def _load_regions(source: Path, plan_path: str | None, notes: list[str]) -> tuple[fh.Form, list[Region]]:
    form = fh.read_form(source)
    regions = with_rules(find_regions(form))
    if plan_path:
        regions = merge_plan(regions, _read_json(plan_path, "자리"), notes)
    return form, regions


# ---------------------------------------------------------------- 명령

def run_inspect(source: Path, out: str | None) -> str:
    form = fh.read_form(source)
    plan = plan_json(form, source, with_rules(find_regions(form)))
    if out:
        _write_json(out, plan)
        return f"자리 {len(plan['regions'])}곳을 {out}에 적었습니다. AI 는 use 만 고쳐서 돌려주세요.\n"
    return json.dumps(plan, ensure_ascii=False, indent=1) + "\n"


def run_plan(source: Path, plan_path: str, content_path: str, out: str, who: str) -> str:
    notes: list[str] = []
    form, regions = _load_regions(source, plan_path, notes)
    content = _read_json(content_path, "내용")
    if not isinstance(content, dict):
        raise fh.FillError("내용 파일은 {...} 꼴이어야 함")
    fills, more = build_fills(form, regions, content, who)
    notes += more
    if not fills:
        raise fh.FillError("채울 내용이 없음. 내용 파일과 자리 파일의 용도를 확인해 주세요")
    _write_json(out, {"fills": fills})
    return _notice(notes) + f"지시 {len(fills)}곳을 {out}에 적었습니다({'교사용' if who == 'teacher' else '학생용'}).\n"


def run_blank(source: Path, plan_path: str | None, out: str) -> str:
    notes: list[str] = []
    form, regions = _load_regions(source, plan_path, notes)
    fills = blank_fills(form, regions, table_dicts(form))
    if not fills:
        raise fh.FillError("비울 자리가 없음. 이미 틀만 남은 양식이거나 자리를 찾지 못했습니다")
    count = fh.fill_form(source, {"fills": fills}, Path(out))
    memo = fh.memo_notice(fh.memo_count(form))
    guide = "그림, 머리말·꼬리말, 메모는 비우지 못했습니다. 개인 정보가 있는지 한글에서 확인해 주세요.\n"
    return _notice(notes) + f"{count}곳을 비워 {out}에 틀만 남겼습니다.\n{memo}{guide}"


def _notice(notes: list[str]) -> str:
    for note in notes:
        sys.stderr.write(f"알림: {note}\n")
    return ""


# ---------------------------------------------------------------- 명령줄

def parse_args(args: list[str]) -> tuple[str, dict[str, Any]]:
    options: dict[str, Any] = {"who": "student", "blank": False}
    names = {"--out": "out", "--plan": "plan", "--content": "content", "--who": "who"}
    positional: list[str] = []
    index = 0
    while index < len(args):
        arg = args[index]
        if arg == "--blank":
            options["blank"] = True
        elif arg in names:
            if index + 1 >= len(args):
                raise UsageError(f"{arg} 뒤에 값이 필요합니다")
            options[names[arg]] = args[index + 1]
            index += 1
        elif arg.startswith("--"):
            raise UsageError(f"모르는 옵션: {arg}")
        else:
            positional.append(arg)
        index += 1
    if len(positional) != 1:
        raise UsageError("양식 파일(hwpx) 하나를 적어 주세요")
    if options["who"] not in WHO_CHOICES:
        raise UsageError("--who 는 student 또는 teacher")
    return positional[0], options


def dispatch(source: str, options: dict[str, Any]) -> str:
    path, out = Path(source), options.get("out")
    if options["blank"]:
        if not out or options.get("content"):
            raise UsageError("--blank 는 --out 틀.hwpx 가 필요하고 --content 와 함께 쓰지 않습니다")
        return run_blank(path, options.get("plan"), out)
    if options.get("plan") or options.get("content"):
        if not (options.get("plan") and options.get("content") and out):
            raise UsageError("--plan, --content, --out 을 모두 적어 주세요")
        return run_plan(path, options["plan"], options["content"], out, options["who"])
    return run_inspect(path, out)


def main(argv: list[str] | None = None) -> int:
    """성공 0, 실패 1, 사용법이 틀리면 2."""
    args = sys.argv[1:] if argv is None else argv
    for stream in (sys.stdout, sys.stderr):      # 윈도 기본 출력(cp949)이면 도구가 한글 알림을 읽지 못한다
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    try:
        source, options = parse_args(args)
        sys.stdout.write(dispatch(source, options))
    except UsageError as error:
        sys.stderr.write(f"{error}\n{USAGE}\n")
        return 2
    except fh.FillError as error:
        sys.stderr.write(f"{error}\n")
        return 1
    except OSError as error:
        sys.stderr.write(f"파일을 다루지 못했습니다: {error}\n")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

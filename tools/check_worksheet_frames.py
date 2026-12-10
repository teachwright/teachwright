"""개발용: 학습지 틀·변주·디자인 조합을 실제 hwpx 로 만들어 한꺼번에 검사한다 (표준 라이브러리만).

    python tools/check_worksheet_frames.py [--out 폴더] [--frames f01,f22] [--all-variants] [--no-designs]

조합마다 규격에서 만든 견본 내용(권장 분량, 가장 긴 분량)으로 학생용·교사용 파일을 만들고 다음을 본다.
- 패키지 검사(make_hwpx_check.validate_package): zip·XML·참조 번호·표 칸 수
- 서식 표지 글자(사용 영역 U+F0000~)가 파일에 남지 않았는지
- 학생용 파일에 교사용 정답 낱말이 들어가지 않았는지
- 예상 쪽 수(생성기와 같은 어림)가 틀의 쪽 수를 넘지 않는지 — 넘으면 "쪽 넘침"으로 알린다(실패는 아님)

--out 을 주면 만든 파일과 manifest.json 을 남긴다. 실제 쪽 수는 그 폴더를
skills/worksheet/scripts/verify_worksheet_hwp.ps1 -InDir 폴더 (한글 프로그램 필요)로 재서 확인한다.
--mid-only 는 보통 분량 견본만 만든다.
끝 코드: 실패가 있으면 1. 배포물에는 들어가지 않는다.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for folder in (ROOT / "shared" / "scripts", ROOT / "skills" / "worksheet" / "scripts"):
    sys.path.insert(0, str(folder))

import convert_frame  # noqa: E402
import frame_assets  # noqa: E402
import frame_design  # noqa: E402
import make_hwpx_check  # noqa: E402
import make_worksheet  # noqa: E402
from make_worksheet_pages import flow, page_frame  # noqa: E402

MARKS = re.compile("[\U000F0000-\U000FFFFD]")
ANSWER_WORD = "교사용정답"
WORDS = "가나다라마바사아자차카타파하"
DENSE_FRAMES = ("f23", "f24", "f22", "f25")
RECOMMENDED = re.compile(r"권장 (\d+)~(\d+)자")       # 규격 설명에 적힌 권장 글자 수


def words(count: int, seed: int = 0) -> str:
    out, index = "", seed
    while len(out) < count:
        out = (out + " " + WORDS[index % 14] * (2 + index % 4)).strip()
        index += 1
    return out[:count].strip().ljust(count, "가") if count else ""


def sample(schema: dict, long: bool, seed: int = 0, key: str = ""):
    """규격에서 만든 견본. 보통 분량은 권장 글자 수의 가운데·목록 개수의 가운데, long 이면 권장 글자 수의 위 끝·최대 개수."""
    choices = schema.get("oneOf") or schema.get("anyOf") or []
    banned = {name for other in choices[1:] for name in other.get("required", [])}
    for part in [*schema.get("allOf", []), *choices[:1]]:
        base = frame_assets.load_ref(part["$ref"]) if "$ref" in part else part
        schema = {**base, **schema, "properties": {**base.get("properties", {}), **schema.get("properties", {})},
                  "required": [*base.get("required", []), *schema.get("required", [])]}
    if "const" in schema or "enum" in schema:
        return schema.get("const", (schema.get("enum") or [None])[0])
    kind = schema.get("type")
    if kind == "object":
        props = schema.get("properties", {})
        keys = [name for name in props if name not in banned or name in schema["required"]]
        return {name: sample(props[name], long, seed + i, name) for i, name in enumerate(keys)}
    if kind == "array":
        low, high = schema.get("minItems", 0), schema.get("maxItems", schema.get("minItems", 0) + 1)
        count, items = (high if long else max(low, min(high, (low + high + 1) // 2))), schema.get("items", {})
        if isinstance(items, list):
            return [sample(items[i], long, seed + i, key) for i in range(min(max(count, low), len(items)))]
        return [sample(items, long, seed + i, key) for i in range(count)]
    if kind == "string":
        low, high = schema.get("minLength", 0), schema.get("maxLength", 20)
        if key in ("answers", "model", "point", "points", "explains", "answer", "explain"):
            return ANSWER_WORD[:max(low, min(high, len(ANSWER_WORD)))]
        found = RECOMMENDED.search(schema.get("description", ""))
        short, upper = (int(found.group(1)), int(found.group(2))) if found else (12, 40)
        return words(min(high, max(low, upper if long else (short + upper) // 2)), seed)
    return schema.get("minimum", 1) if kind in ("integer", "number") else True


def content_of(frame_id: str, long: bool, limit_key: str | None = None) -> dict:
    """규격에서 만든 견본 내용. limit_key 는 분량 한도 열쇠(변주 번호, 4세대 디자인이면 "g")."""
    content = sample(frame_assets.schema(frame_id, limit_key), long)
    unused = {line.split(":")[0] for line in convert_frame.check_frame_content.check_frame(frame_id, content, limit_key)}
    return {key: value for key, value in content.items() if key not in unused & {"goals", "core_question", "info"}}


def combos(frame_ids: list[str], all_variants: bool, designs: bool) -> list[tuple[str, str | None, str | None]]:
    result = []
    for frame_id in frame_ids:
        allowed = frame_assets.frame(frame_id)["variants"]
        result += [(frame_id, variant, None) for variant in (allowed if all_variants else allowed[:1])]
        if designs and frame_id in DENSE_FRAMES:
            result += [(frame_id, None, d["id"]) for d in frame_design.designs() if frame_id not in d["deny_frames"]]
    return result


def check_one(frame_id: str, variant: str | None, design: str | None, long: bool, folder: Path,
              manifest: dict | None = None) -> tuple[list[str], list[str]]:
    """(실패, 알림). manifest 를 주면 한글 실측 도구(verify_worksheet_hwp.ps1)가 읽을 항목을 더한다."""
    name = f"{frame_id}-{variant or design}-{'long' if long else 'mid'}"
    doc, _ = convert_frame.convert(frame_id, content_of(frame_id, long, variant or convert_frame.limit_key(design)),
                                   variant, design)
    source = folder / f"{name}.json"
    source.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    failures, notes = [], []
    for teacher in (False, True):
        out = folder / f"{name}-{'teacher' if teacher else 'student'}.hwpx"
        make_worksheet.main([str(source), str(out), *(["--teacher"] if teacher else [])])
        failures += [f"{out.name}: {line}" for line in make_hwpx_check.validate_package(out)]
        with zipfile.ZipFile(out) as archive:
            text = "".join(archive.read(n).decode("utf-8") for n in archive.namelist() if n.endswith(".xml"))
        if MARKS.search(text):
            failures.append(f"{out.name}: 서식 표지 글자가 남았습니다.")
        if not teacher and ANSWER_WORD in text:
            failures.append(f"{out.name}: 학생용에 교사용 정답이 들어갔습니다.")
    capacity, side, gen4 = page_frame(doc.get("theme") or {})
    pages, _ = flow(make_worksheet.build_spec(doc)["blocks"], capacity, side, gen4)
    wanted = frame_assets.frame(frame_id)["pages"]
    if manifest is not None:
        manifest[f"{name}-student"] = {"파일": f"{name}-student.hwpx", "예상쪽수": pages, "명세해시": "", "틀쪽수": wanted}
        manifest[f"{name}-teacher"] = {"파일": f"{name}-teacher.hwpx", "예상쪽수": pages, "명세해시": "", "틀쪽수": wanted}
    if pages > wanted:
        notes.append(f"{name}: 쪽 넘침 어림 {pages}쪽(틀은 {wanted}쪽)")
    return failures, notes


def run(frame_ids: list[str], all_variants: bool, designs: bool, folder: Path,
        sizes: tuple[bool, ...] = (False, True)) -> tuple[int, list[str], list[str]]:
    failures, notes, count = [], [], 0
    manifest: dict = {}
    for frame_id, variant, design in combos(frame_ids, all_variants, designs):
        for long in sizes:
            try:
                failed, noted = check_one(frame_id, variant, design, long, folder, manifest)
            except (ValueError, OSError, KeyError) as error:
                failed, noted = [f"{frame_id}-{variant or design}: 만들지 못했습니다 — {error}"], []
            failures += failed
            notes += noted
            count += 1
    (folder / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    return count, failures, notes


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="학습지 틀·변주·디자인 조합 검사(개발용)")
    parser.add_argument("--out", help="만든 파일을 남길 폴더")
    parser.add_argument("--frames", help="쉼표로 이은 틀 번호(기본: 전부)")
    parser.add_argument("--all-variants", action="store_true", help="틀마다 쓸 수 있는 변주를 모두 검사")
    parser.add_argument("--no-designs", action="store_true", help="컬러 디자인 조합은 건너뜀")
    parser.add_argument("--mid-only", action="store_true", help="보통 분량 견본만(한글 실측용)")
    args = parser.parse_args(argv)
    frame_ids = args.frames.split(",") if args.frames else [f["id"] for f in frame_assets.catalog()["frames"]]
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(args.out) if args.out else Path(temp)
        folder.mkdir(parents=True, exist_ok=True)
        sizes = (False,) if args.mid_only else (False, True)
        count, failures, notes = run(frame_ids, args.all_variants, not args.no_designs, folder, sizes)
    for line in notes:
        sys.stdout.write(f"알림: {line}\n")
    for line in failures:
        sys.stdout.write(f"실패: {line}\n")
    sys.stdout.write(f"조합 {count}개 검사 · 실패 {len(failures)}건 · 쪽 넘침 알림 {len(notes)}건\n")
    return 1 if failures else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    raise SystemExit(main())

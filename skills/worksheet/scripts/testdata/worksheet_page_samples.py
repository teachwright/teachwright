# -*- coding: utf-8 -*-
"""학습지 쪽 수 어림 대조용 샘플 묶음(2026-12-11, 로드맵 Q4).

틀(f01~f25) × 변주(v1~v17, 큰 글씨 v9 포함) · 컬러 디자인(d001~) × 분량(보통·최대)에서 규격 견본 내용(가명, 의미 없는 낱말)으로
생성기 입력 JSON 을 만들고, 생성기와 같은 어림(make_worksheet_pages.flow)으로 쪽 수를 낸다.

    python worksheet_page_samples.py --write-fixtures      # testdata/pages/*.json 과 expected.json 의 어림값을 다시 쓴다
    python worksheet_page_samples.py --hwpx 폴더            # 한글 실측용 hwpx + manifest.json 을 폴더에 만든다(저장소 밖 폴더 권장)
실측은 같은 폴더를 verify_worksheet_hwp.ps1 -InDir 폴더 로 잰다(한글 2024 필요). 결과 hwp-result.json 의 쪽수를
    python worksheet_page_samples.py --record 폴더          # expected.json 의 "실측"에 적는다
어림값 확인(한글 없이)은 test_worksheet_pages_samples.py 가 한다.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
# testdata 폴더는 배포 묶음에 들어가지 않는다(tools/build.py 제외 규칙). 파일 수 200개 한도 때문에 샘플 입력도 여기 둔다
for folder in (ROOT / "shared" / "scripts", HERE.parent, ROOT / "tools"):
    sys.path.insert(0, str(folder))

FIXTURES = HERE / "pages"
EXPECTED = FIXTURES / "expected.json"

# (틀, 변주 또는 디자인, 분량) — 쪽 수가 1·2쪽인 틀, 문항 수가 적고 많은 것, 큰 글씨 v9 와 다른 변주·컬러 디자인을 섞었다
SAMPLES = [
    ("f01", "v1", "mid"), ("f01", "v9", "long"), ("f03", "v9", "mid"), ("f04", "v1", "mid"), ("f04", "v9", "long"),
    ("f04", "v17", "mid"), ("f09", "v1", "long"), ("f09", "v9", "mid"), ("f10", "v9", "long"), ("f13", "v1", "long"),
    ("f13", "v17", "long"), ("f14", "v9", "mid"), ("f16", "v1", "long"), ("f17", "v17", "mid"), ("f22", "v1", "mid"),
    ("f22", "v9", "long"), ("f24", "v1", "long"), ("f24", "v17", "mid"), ("f24", "d001", "long"), ("f23", "d002", "mid"),
]


# 틀을 쓰지 않은 자유 입력: 문단 수로 1~3쪽을 만든다(쪽 넘침 어림이 틀의 쪽 수 맞춤에 가려지지 않는 쪽)
FREE = [("free-text", n) for n in (12, 30, 38, 46, 52, 58, 64, 90, 130)] + [("free-lines", 25), ("free-space", 12)]


def free_doc(kind: str, count: int) -> dict:
    sentence = "학생A와 학생B가 ○○중학교 과학실에서 같은 실험을 하고 결과를 표에 정리한 뒤 느낀 점을 이야기했다."
    if kind == "free-text":
        parts = [{"kind": "text", "text": f"{i + 1}. {sentence}"} for i in range(count)]
    elif kind == "free-lines":
        parts = [{"kind": "lines", "count": count}, {"kind": "space", "lines": 12}, {"kind": "lines", "count": 2}]
    else:
        parts = [{"kind": "text", "text": sentence}, {"kind": "space", "lines": count}, {"kind": "lines", "count": 8}]
    return {"subject": "과학", "unit": "가명 단원", "title": "자유 입력 쪽 수 샘플", "closing": "none",
            "theme": {"head": "rule"}, "activities": [{"title": "활동", "parts": parts}]}


def sample_name(frame: str, look: str, size: str) -> str:
    return f"{frame}-{look}-{size}"


def build_doc(frame: str, look: str, size: str) -> dict:
    if frame.startswith("free"):
        return free_doc(frame, int(size))
    import check_worksheet_frames as frames
    import convert_frame
    variant, design = (None, look) if look.startswith("d") else (look, None)
    content = frames.content_of(frame, size == "long", variant or convert_frame.limit_key(design))
    doc, _ = convert_frame.convert(frame, content, variant, design)
    return doc


def estimate(doc: dict) -> dict:
    """생성기와 같은 쪽 수 어림 두 가지: flow(디자인·부품 조합까지 반영, 검사 도구가 쓰는 것), activity_flow(경고문이 쓰는 것)"""
    import make_worksheet
    from make_worksheet_base import activity_flow
    from make_worksheet_pages import flow, page_frame
    spec = make_worksheet.build_spec(doc)
    capacity, side, gen4 = page_frame(doc.get("theme") or {})
    pages, used = flow(spec["blocks"], capacity, side, gen4)
    return {"어림": pages, "옛어림": activity_flow(spec["blocks"])[0]}


def load_expected() -> dict:
    return json.loads(EXPECTED.read_text(encoding="utf-8")) if EXPECTED.exists() else {}


def write_fixtures() -> None:
    import frame_assets
    FIXTURES.mkdir(parents=True, exist_ok=True)
    old, table = load_expected(), {}
    for frame, look, size in [*SAMPLES, *((kind, "x", str(n)) for kind, n in FREE)]:
        name = sample_name(frame, look, size)
        doc = build_doc(frame, look, size)
        (FIXTURES / f"{name}.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
        wanted = None if frame.startswith("free") else frame_assets.frame(frame)["pages"]
        row = {"틀쪽수": wanted, **estimate(doc)}
        if "실측" in old.get(name, {}):
            row["실측"] = old[name]["실측"]
        table[name] = row
    EXPECTED.write_text(json.dumps(table, ensure_ascii=False, indent=1), encoding="utf-8")
    sys.stdout.write(f"샘플 {len(table)}개 기록: {FIXTURES}\n")


def write_hwpx(folder: Path) -> None:
    import make_worksheet
    folder.mkdir(parents=True, exist_ok=True)
    manifest = {}
    for name, row in load_expected().items():
        doc = json.loads((FIXTURES / f"{name}.json").read_text(encoding="utf-8"))
        make_worksheet.render_hwpx(make_worksheet.build_spec(doc), folder / f"{name}.hwpx")
        manifest[name] = {"파일": f"{name}.hwpx", "예상쪽수": row["어림"], "명세해시": ""}
    (folder / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    sys.stdout.write(f"한글 실측용 {len(manifest)}개 저장: {folder}\n")


def record(folder: Path) -> None:
    result = json.loads((folder / "hwp-result.json").read_text(encoding="utf-8-sig"))["결과"]
    table = load_expected()
    for name, row in result.items():
        if name in table:
            table[name]["실측"] = row["쪽수"]
    EXPECTED.write_text(json.dumps(table, ensure_ascii=False, indent=1), encoding="utf-8")
    sys.stdout.write(f"실측 {len(result)}개 기록\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--write-fixtures", action="store_true")
    parser.add_argument("--hwpx", type=Path, metavar="폴더")
    parser.add_argument("--record", type=Path, metavar="폴더")
    args = parser.parse_args(argv)
    if args.write_fixtures:
        write_fixtures()
    elif args.hwpx:
        write_hwpx(args.hwpx)
    elif args.record:
        record(args.record)
    else:
        parser.print_help()
    return 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    raise SystemExit(main())

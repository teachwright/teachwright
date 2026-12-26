"""4세대 디자인 × 틀 맞춤 표(skills/worksheet/assets/templates/d4_frames.json)를 만든다. 표준 라이브러리만 쓴다.

    python tools/make_d4_frame_table.py [--frames f01,f10]

디자인 사전(d4.pack 의 fit.json)은 기본 학습지 틀(f22~f25)만 재어 두었다. 나머지 틀은 여기서 잰다:
틀의 보통 분량 견본을 디자인마다 만들어 쪽 수를 어림하고, 틀이 정한 쪽 수에 들어가는 가장 넉넉한 등급을 적는다.
  0 넉넉한 여백으로 들어감 · 1 빽빽 여백(safe_dense)이면 들어감 · x 빽빽 여백으로도 넘침(추천에서 빼고, 고르면 알림)
그림 묶음이나 틀 규격·생성기 높이 셈을 바꾸면 다시 만든다(디자인 244개 × 틀 21개라 몇 분 걸린다).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "shared" / "scripts"), str(ROOT / "skills" / "worksheet" / "scripts")]

import check_worksheet_frames as samples  # noqa: E402
import convert_frame_core  # noqa: E402
import frame_assets  # noqa: E402
import frame_design4  # noqa: E402
import make_worksheet  # noqa: E402
from make_worksheet_pages import flow, page_frame  # noqa: E402

GRADES = (("0", ""), ("1", "dense"))
NO_FIT = "x"
DENIED = "-"            # 사전이 그 틀에 못 쓴다고 한 조합(재지 않음)
TARGET = ROOT / "skills" / "worksheet" / "assets" / "templates" / frame_design4.FRAME_TABLE


def pages_of(doc: dict) -> int:
    capacity, side, gen4 = page_frame(doc.get("theme") or {})
    return flow(make_worksheet.build_spec(doc)["blocks"], capacity, side, gen4)[0]


def grade(design_id: str, frame_id: str, base: dict, wanted: int) -> str:
    """그 디자인이 그 틀의 보통 분량을 틀 쪽 수 안에 담는 가장 넉넉한 등급 글자."""
    if frame_id in frame_design4.design_info(design_id)["deny"]:
        return DENIED
    for letter, fit in GRADES:
        theme, _ = frame_design4.design_theme(design_id, frame_id, fit=fit)
        if pages_of({**base, "theme": theme}) <= wanted:
            return letter
    return NO_FIT


def build(frame_ids: list[str]) -> dict:
    design_ids = [d["id"] for d in frame_design4.designs()]
    rows = {design_id: "" for design_id in design_ids}
    for frame_id in frame_ids:
        info = frame_assets.frame(frame_id)
        base, _ = convert_frame_core.convert(info["layout"], samples.content_of(frame_id, False, frame_design4.TIGHTEN_KEY), None)
        for design_id in design_ids:
            rows[design_id] += grade(design_id, frame_id, base, info["pages"])
        sys.stderr.write(f"{frame_id}: {''.join(sorted({rows[d][-1] for d in design_ids}))}\n")
    return {"version": 1, "frames": frame_ids, "rows": rows}


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="4세대 디자인 × 틀 맞춤 표를 만든다.")
    parser.add_argument("--frames", help="잴 틀(쉼표로 구분). 없으면 디자인 사전이 재지 않은 틀 전부")
    parser.add_argument("--out", help=f"쓸 파일(기본 {TARGET.relative_to(ROOT).as_posix()})")
    args = parser.parse_args(argv)
    measured = frame_design4.dictionary_frames()
    frame_ids = args.frames.split(",") if args.frames else \
        [f["id"] for f in frame_assets.catalog()["frames"] if f["id"] not in measured]
    table = build(frame_ids)
    out = Path(args.out) if args.out else TARGET
    out.write_text(json.dumps(table, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
    counts = {letter: sum(row.count(letter) for row in table["rows"].values()) for letter in ("0", "1", NO_FIT, DENIED)}
    sys.stdout.write(f"틀 {len(frame_ids)}개 × 디자인 {len(table['rows'])}개: 넉넉 {counts['0']} · 빽빽 {counts['1']} · "
                     f"넘침 {counts[NO_FIT]} · 못 씀 {counts[DENIED]} → {out}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

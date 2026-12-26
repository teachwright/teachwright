"""틀 + 내용(규격 JSON) + 변주 → make_worksheet.py 입력 JSON (표준 라이브러리만).

틀은 칸 배치가 정해진 학습지 뼈대(f01~f25), 변주는 색·글꼴·모양(v1~v17)이다.
AI 는 틀의 작성 안내와 규격대로 내용만 쓰고, 이 도구가 생성기 입력으로 바꾼다.

    python convert_frame.py --list                               # 틀·변주 목록
    python convert_frame.py --pick --kind basic --audience 중2    # 틀·변주 골라 주기
    python convert_frame.py --guide f03 [--variant v9 | --design g0027]   # 작성 안내 + 규격(그 변주·디자인의 분량 한도 포함)
    python convert_frame.py --frame f03 --content 내용.json [--variant v3] --out 입력.json
    python convert_frame.py --frame f24 --content 내용.json --design d001 [--no-deco] --out 입력.json

    python convert_frame.py --designs [--frame f24]              # 4세대 디자인(g0001~) 목록
    python convert_frame.py --find "칠판"                         # 한글 이름으로 틀·변주·디자인 찾기
    python convert_frame.py --pick-design --subject 과학 --topic "자석" --audience 초3 --frame f24
    python convert_frame.py --frame f24 --content 내용.json --design g0027 --out 입력.json

--design 은 컬러 디자인(d001~d012: 색·글꼴·부품 모양·쪽 배경 그림 한 벌)이나 4세대 디자인(g0001~: 부품 9개 조합)이다.
--variant 와 함께 쓰지 않는다.
--frame·--guide·--variant·--design 에는 번호 대신 한글 이름을 줘도 된다(예: --frame "빈칸 채움형", --design "신문 · 낫표").
이름이 여럿에 맞거나(기본 학습지 f22~f25) 비슷한 것만 있으면 바꾸지 않고 후보를 보여 준다(종료 코드 2). 그림은 assets/packs 의 묶음(d4.pack · scenes.pack · mascot.pack 또는 art.pack)에서 꺼내 쓴다.
4세대 디자인 묶음이 없는 배포물이면 그 디자인을 건너뛰고 기본 하우스 스타일로 만든다고 알린다.
--no-deco 는 쪽 배경 그림과 마스코트를 끈다(흑백 인쇄). --art-dir 로 마스코트 그림 폴더를 줄 수 있다(d001~d012).

바꾸기 전에 규격 검사를 먼저 한다. 어긋나면 바꾸지 않고 어긋난 곳을 알린다(종료 코드 1).
옮기지 못한 모양은 표준 오류로 알리고 계속 간다. 사용법·자료 오류는 종료 코드 2.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import asset_packs
import check_frame_content
import convert_frame_core
import frame_assets
import frame_design
import frame_design4
import template_names

KIND_NAMES = {"basic": "기본 학습지", "concept": "개념 정리", "activity": "활동·탐구", "check": "이해 확인",
              "review": "복습"}


def limit_key(design_id: str | None) -> str | None:
    """분량 한도를 찾는 열쇠: 4세대 디자인이면 그 디자인들에 걸리는 한도("틀|g"), 아니면 없음."""
    return frame_design4.TIGHTEN_KEY if design_id and frame_design4.DESIGN_ID.match(design_id) else None


def convert(frame_id: str, content: dict, variant_id: str | None = None, design_id: str | None = None,
            deco: dict | None = None, art_dir: str | None = None) -> tuple[dict, list[str]]:
    """(생성기 입력, 옮기지 못한 것 목록). 규격에 어긋나거나 쓸 수 없는 조합이면 ValueError."""
    if variant_id and design_id:
        raise ValueError("변주(--variant)와 디자인(--design)은 함께 쓸 수 없습니다. 하나만 고릅니다.")
    errors = check_frame_content.check_frame(frame_id, content, variant_id or limit_key(design_id))
    if errors:
        raise ValueError("내용이 틀 규격에 어긋납니다:\n" + "\n".join(f"- {line}" for line in errors))
    info = frame_assets.frame(frame_id)
    if variant_id and variant_id not in info["variants"]:
        raise ValueError(f"{frame_id} 틀에는 {variant_id} 변주를 쓸 수 없습니다. 쓸 수 있는 변주: {', '.join(info['variants'])}")
    variant = frame_assets.variant(variant_id) if variant_id else None
    doc, losses = convert_frame_core.convert(info["layout"], content, variant)
    if design_id and frame_design4.DESIGN_ID.match(design_id):
        try:
            theme, notes = frame_design4.design_theme(design_id, frame_id, deco)
        except frame_design4.PackMissing:       # 묶음이 없는 배포물: 디자인을 건너뛰고 기본 하우스 스타일로
            doc = {key: value for key, value in doc.items() if key != "theme"}
            return doc, [*losses, f"{design_id} 디자인: 그림 묶음(assets/packs/d4.pack)이 없어 건너뛰고 기본 하우스 스타일로 만듭니다"]
        return {**doc, "theme": theme}, [*losses, *(f"{design_id} 디자인: {note}" for note in notes)]
    if design_id:
        doc = {**doc, "theme": frame_design.design_theme(design_id, frame_id, deco, art_dir)}
    return doc, losses


def list_text() -> str:
    """틀·변주 목록(사람과 AI 가 읽는 글)."""
    data = frame_assets.catalog()
    frames = {f["id"]: f for f in data["frames"]}
    lines = []
    for group in data["groups"]:
        lines.append(f"[{group['name']}]")
        for frame_id in group["frames"]:
            f = frames[frame_id]
            lines.append(f"  {f['id']} {f['name']} ({f['pages']}쪽) — {f['desc']} · 쓰임: {f['subj']}")
    lines.append("[변주]")
    lines += [f"  {v['id']} {v['name']} — {v.get('use', '')}" for v in frame_assets.variants()]
    lines.append("[디자인]")
    for d in frame_design.designs():
        levels = "·".join(frame_design.LEVEL_NAMES.get(level, level) for level in d["levels"])
        denied = f" · 못 쓰는 틀: {', '.join(d['deny_frames'])}" if d["deny_frames"] else ""
        lines.append(f"  {d['id']} {d['name']} — {levels}{denied}")
    count = len(frame_design4.designs()) if frame_design4.available() else 0
    lines.append(f"[4세대 디자인] g0001~ {count}개 — --designs 로 목록, --pick-design 으로 주제에 맞는 것 고르기"
                 if count else "[4세대 디자인] 그림 묶음(assets/packs/d4.pack)이 없어 쓸 수 없음")
    return "\n".join(lines) + "\n"


MOOD_NAMES = {"cute": "귀여움", "pop": "선명함", "pretty": "예쁨", "cool": "시원함", "basic": "차분함"}


def designs_text(frame_id: str | None = None) -> str:
    """4세대 디자인 목록(한 줄에 하나). frame_id 를 주면 그 틀에 쓸 수 있는 것만."""
    if not frame_design4.available():
        return "4세대 디자인 그림 묶음(assets/packs/d4.pack)이 없습니다. d001~d012 나 변주(v1~v17)를 씁니다.\n"
    lines = []
    for d in frame_design4.designs():
        if frame_id and frame_id in d["deny"]:
            continue
        levels = "·".join(frame_design.LEVEL_NAMES.get(level, level) for level in d["hint"])
        tags = f" · {', '.join(d['tags'])}" if d["tags"] else ""
        denied = f" · 못 쓰는 틀: {', '.join(d['deny'])}" if d["deny"] else ""
        over = " · 이 틀에서는 쪽이 넘침" if frame_id and not frame_design4.fits(d["id"], frame_id) else ""
        lines.append(f"{d['id']} {d['name']} — {MOOD_NAMES.get(d['mood'], d['mood'])} · {levels}{tags}{denied}{over}")
    return "\n".join(lines) + "\n"


def guide_text(frame_id: str, variant_id: str | None) -> str:
    schema = json.dumps(frame_assets.schema(frame_id, variant_id), ensure_ascii=False, indent=1)
    common = json.dumps(frame_assets.load_ref("common"), ensure_ascii=False, indent=1)
    return (f"{frame_assets.guide(frame_id, variant_id)}\n\n## 내용 규격({frame_id})\n{schema}\n\n"
            f"## 머리 규격(공통)\n{common}\n")


def _arguments(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="틀 + 내용(+변주) → make_worksheet 입력 JSON")
    parser.add_argument("--list", action="store_true", help="틀·변주 목록")
    parser.add_argument("--pick", action="store_true", help="종류·주제·대상으로 틀과 변주 고르기")
    parser.add_argument("--kind", choices=sorted(KIND_NAMES), help="--pick 에 쓰는 학습지 종류")
    parser.add_argument("--topic", help="--pick 에 쓰는 주제")
    parser.add_argument("--audience", help="--pick 에 쓰는 대상(예: 중2, 초3)")
    parser.add_argument("--guide", metavar="틀", help="틀 작성 안내와 규격 출력")
    parser.add_argument("--frame", help="틀 번호(f01~f25)")
    parser.add_argument("--content", help="내용 JSON 파일")
    parser.add_argument("--variant", help="변주 번호(v1~v17)")
    parser.add_argument("--design", help="디자인 번호(d001~d012 또는 4세대 g0001~). --variant 와 함께 쓰지 않음")
    parser.add_argument("--designs", action="store_true", help="4세대 디자인 목록(--frame 을 주면 그 틀에 쓸 수 있는 것만)")
    parser.add_argument("--pick-design", action="store_true",
                        help="주제에 맞는 4세대 디자인 고르기(--subject --topic --audience --frame --count)")
    parser.add_argument("--subject", help="--pick-design 에 쓰는 교과")
    parser.add_argument("--count", type=int, default=frame_design4.RECOMMEND_N, help="--pick-design 이 고를 개수(기본 6)")
    parser.add_argument("--no-deco", action="store_true", help="쪽 배경 그림·마스코트 끄기")
    parser.add_argument("--art-dir", help="마스코트 그림 폴더(pack.json 과 PNG)")
    parser.add_argument("--out", help="생성기 입력 JSON 을 쓸 파일")
    parser.add_argument("--find", metavar="이름", help="한글 이름으로 틀·변주·디자인 찾기")
    args = parser.parse_args(argv)
    if not (args.list or args.pick or args.guide or args.designs or args.pick_design or args.find) \
            and not (args.frame and args.content and args.out):
        parser.error("--list, --pick, --guide 틀, --designs, --pick-design, --find 가운데 하나를 쓰거나 --frame·--content·--out 을 함께 줍니다.")
    return args


def find_text(query: str) -> str:
    """--find: 꼭 맞으면 그 번호 한 줄, 아니면 후보 줄들."""
    found = template_names.find(query)
    if not found:
        return f"\"{query}\"에 맞는 틀·변주·디자인이 없습니다. --list 와 --designs 로 목록을 보세요.\n"
    return "\n".join(f"{e['id']}  {e['label']}  (--{e['kind']} {e['id']})" for e in found) + "\n"


def resolve_names(args: argparse.Namespace) -> argparse.Namespace:
    """--frame·--guide·--variant·--design 의 한글 이름을 번호로. 못 정하면 NameChoiceError."""
    args.frame = template_names.resolve("frame", args.frame)
    args.guide = template_names.resolve("frame", args.guide)
    args.variant = template_names.resolve("variant", args.variant)
    args.design = template_names.resolve("design", args.design)
    return args


def _run(args: argparse.Namespace) -> int:
    if args.find:
        sys.stdout.write(find_text(args.find))
        return 0
    try:
        args = resolve_names(args)
    except template_names.NameChoiceError as error:
        sys.stderr.write(f"{error}\n")
        return 2
    if args.list:
        sys.stdout.write(list_text())
        return 0
    if args.pick:
        sys.stdout.write(json.dumps(frame_assets.pick(args.kind, args.topic, args.audience), ensure_ascii=False) + "\n")
        return 0
    if args.guide:
        sys.stdout.write(guide_text(args.guide, args.variant or limit_key(args.design)))
        return 0
    if args.designs:
        sys.stdout.write(designs_text(args.frame))
        return 0
    if args.pick_design:
        found = frame_design4.recommend(args.subject, args.topic, args.frame, args.audience, count=args.count) \
            if frame_design4.available() else []
        names = {d["id"]: d["name"] for d in frame_design4.designs()} if found else {}
        picked = {"designs": found, "names": {design_id: names[design_id] for design_id in found}}
        previews = {design_id: str(path) for design_id in found
                    if (path := asset_packs.extract("d4-thumbs", f"{design_id}.webp"))}
        if previews:            # 미리보기 묶음(d4-thumbs.pack)이 있는 배포물에서만: 꺼낸 그림 파일 경로
            picked["previews"] = previews
        sys.stdout.write(json.dumps(picked, ensure_ascii=False) + "\n")
        return 0
    content = json.loads(Path(args.content).read_text(encoding="utf-8-sig"))
    try:
        deco = {"scene": False, "mascot": False, "sticker": False} if args.no_deco else None
        doc, losses = convert(args.frame, content, args.variant, args.design, deco, args.art_dir)
    except ValueError as error:
        sys.stderr.write(f"{error}\n")
        return 1
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
    for line in losses:
        sys.stderr.write(f"옮기지 못한 것: {line}\n")
    sys.stdout.write(f"{args.frame}: 바꿈 → {out} (옮기지 못한 것 {len(losses)}가지)\n")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = _arguments(argv)
    try:
        return _run(args)
    except (OSError, json.JSONDecodeError, frame_assets.AssetError, check_frame_content.SchemaError) as error:
        sys.stderr.write(f"바꾸지 못했습니다: {error}\n")
        return 2


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    raise SystemExit(main())

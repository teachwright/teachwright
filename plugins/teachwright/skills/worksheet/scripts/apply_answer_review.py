"""교사용 정답 검토 결과를 안전하게 반영한다 (표준 라이브러리만).

AI 가 정답을 다시 풀어 본 결과(고칠 곳·확인이 필요한 곳)를 받아, 정답 칸에만 반영한다.
문제 글·보기·제목 같은 학생용 글은 어떤 경우에도 바꾸지 않는다.

    python apply_answer_review.py 내용.json --paths                    # 검토할 정답 칸 경로와 지금 값
    python apply_answer_review.py 내용.json 검토.json --out 고친.json [--frame f03 [--variant v9]]

검토.json: {"checked": 12, "fixes": [{"path": "…", "value": 고친 값, "why": "까닭"}],
            "doubtful": [{"path": "…", "why": "까닭"}]}
path 는 JSON 안 위치를 점으로 이은 글(목록은 0부터 센 번호). 예: blocks.choice.items.1.answer,
activities.0.parts.2.answer

지키는 규칙
- 정답 칸(answer · answer_text · answers · explain · explains · model · point · points · accept)과 그 안의 값만 바꾼다.
- 고친 값은 원래 값과 종류가 같아야 한다(숫자는 숫자, 글은 글). 빈 글은 받지 않는다.
- 확인이 필요한 글 정답 끝에는 " [확인 필요]" 를 붙인다.
- --frame 을 주면 고친 뒤 틀 규격을 다시 검사하고, 어긋나면 고친 것을 버리고 원래 내용을 쓴다.
"""
from __future__ import annotations

import argparse
import copy
import json
import sys
from pathlib import Path

ANSWER_KEYS = frozenset({"answer", "answer_text", "answers", "explain", "explains", "model", "point", "points", "accept"})
WHY_MAX, LIST_MAX = 80, 40
DOUBT = "[확인 필요]"


def answer_paths(content) -> list[str]:
    """정답 칸 경로: 정답 칸 이름 아래에 있는 값(글·숫자·참거짓)의 위치."""
    found: list[str] = []

    def walk(value, path: str, inside: bool) -> None:
        if isinstance(value, list):
            for index, item in enumerate(value):
                walk(item, f"{path}.{index}" if path else str(index), inside)
        elif isinstance(value, dict):
            for key, item in value.items():
                walk(item, f"{path}.{key}" if path else key, inside or key in ANSWER_KEYS)
        elif inside and value is not None:
            found.append(path)

    walk(content, "", False)
    return found


def _parent(root, path: str):
    """(부모, 마지막 열쇠). 길이 없으면 (None, None)."""
    keys = path.split(".")
    node = root
    for key in keys[:-1]:
        node = _step(node, key)
        if node is None:
            return None, None
    last = keys[-1]
    if isinstance(node, list) and last.isdigit() and int(last) < len(node):
        return node, int(last)
    return (node, last) if isinstance(node, dict) and last in node else (None, None)


def _step(node, key: str):
    if isinstance(node, list):
        return node[int(key)] if key.isdigit() and int(key) < len(node) else None
    return node.get(key) if isinstance(node, dict) else None


def _same_kind(old, new) -> bool:
    if isinstance(old, bool) or isinstance(new, bool):
        return isinstance(old, bool) and isinstance(new, bool)
    if isinstance(old, (int, float)):
        return isinstance(new, (int, float)) and new == new and abs(new) != float("inf")
    return isinstance(old, str) and isinstance(new, str) and bool(new.strip())


def _entries(review, key: str) -> list[dict]:
    items = review.get(key) if isinstance(review, dict) else None
    return [item for item in (items if isinstance(items, list) else [])[:LIST_MAX] if isinstance(item, dict)]


def apply_review(content, review) -> tuple[dict, list[dict], list[dict]]:
    """(새 내용, 고친 곳, 확인이 필요한 곳). 입력은 바꾸지 않는다."""
    allowed = set(answer_paths(content))
    result = copy.deepcopy(content)
    fixed, doubtful = [], []
    for item in _entries(review, "fixes"):
        path, value = str(item.get("path") or ""), item.get("value")
        parent, key = _parent(result, path) if path in allowed else (None, None)
        if parent is None or not _same_kind(parent[key], value):
            continue
        value = value.strip() if isinstance(value, str) else value
        if parent[key] == value:
            continue
        fixed.append({"path": path, "from": parent[key], "to": value, "why": str(item.get("why") or "")[:WHY_MAX]})
        parent[key] = value
    for item in _entries(review, "doubtful"):
        path = str(item.get("path") or "")
        parent, key = _parent(result, path) if path in allowed else (None, None)
        if parent is None:
            continue
        if isinstance(parent[key], str) and parent[key].strip() and DOUBT not in parent[key]:
            parent[key] = f"{parent[key]} {DOUBT}"
        doubtful.append({"path": path, "why": str(item.get("why") or "")[:WHY_MAX]})
    return result, fixed, doubtful


def review_content(content, review, frame_id: str | None = None, variant_id: str | None = None) -> tuple[dict, list[str]]:
    """검토를 반영한 내용과 교사에게 알릴 말. 틀 규격에 어긋나면 원래 내용을 돌려준다."""
    result, fixed, doubtful = apply_review(content, review)
    if frame_id and (fixed or doubtful):
        import check_frame_content
        if check_frame_content.check_frame(frame_id, result, variant_id):
            return content, ["정답 검토 결과를 넣지 못했습니다(틀 규격에 어긋남). 교사용 정답을 직접 확인해 주세요."]
    notes = [f"정답 검토로 고침: {f['path']} → {json.dumps(f['to'], ensure_ascii=False)[:60]}"
             + (f" ({f['why']})" if f["why"] else "") for f in fixed]
    notes += [f"정답 확인 필요: {d['path']}" + (f" ({d['why']})" if d["why"] else "") for d in doubtful]
    return result, notes


def _read(path: str):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="정답 검토 결과를 정답 칸에만 반영합니다.")
    parser.add_argument("content", help="학습지 내용 JSON(틀 내용 또는 make_worksheet 입력)")
    parser.add_argument("review", nargs="?", help="검토 결과 JSON")
    parser.add_argument("--paths", action="store_true", help="검토할 정답 칸 경로와 지금 값만 출력")
    parser.add_argument("--out", help="고친 내용을 쓸 파일")
    parser.add_argument("--frame", help="틀 번호. 주면 고친 뒤 틀 규격을 다시 검사")
    parser.add_argument("--variant", help="변주 번호(분량 한도가 있는 변주일 때)")
    args = parser.parse_args(argv)
    if not args.paths and not (args.review and args.out):
        parser.error("--paths 를 쓰거나, 검토 결과 파일과 --out 을 함께 줍니다.")
    import template_names               # 한글 이름도 받는다
    try:
        args.frame = template_names.resolve("frame", args.frame)
        args.variant = template_names.resolve("variant", args.variant)
    except template_names.NameChoiceError as error:
        sys.stderr.write(f"{error}\n")
        return 2
    try:
        content = _read(args.content)
        if args.paths:
            for path in answer_paths(content):
                parent, key = _parent(content, path)
                sys.stdout.write(f"{path}\t{json.dumps(parent[key], ensure_ascii=False)}\n")
            return 0
        result, notes = review_content(content, _read(args.review), args.frame, args.variant)
        Path(args.out).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    except (OSError, ValueError) as error:
        sys.stderr.write(f"정답 검토를 반영하지 못했습니다: {error}\n")
        return 1
    for note in notes:
        sys.stderr.write(f"{note}\n")
    sys.stdout.write(f"정답 칸 {len(answer_paths(content))}곳 · 알림 {len(notes)}건 → {args.out}\n")
    return 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    raise SystemExit(main())

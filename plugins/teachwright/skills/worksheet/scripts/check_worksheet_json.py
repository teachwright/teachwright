"""학습지 입력 JSON 정리·검사 (make_worksheet.py 에 넘기기 전에 쓴다). 표준 라이브러리만 쓴다.

막지 않고 고쳐서 받는다: 틀린 값은 버리거나 가까운 값으로 고치고 계속 간다. 무엇을 고쳤는지 "고침: …" 알림으로 알려 준다.
고칠 것이 없으면 알림이 없고 문서도 같은 값이다. 입력은 바꾸지 않는다(복사본을 정리한다).

정리하는 것: 글 꼬리표 {[…]}…{[/]} · fmt · page · 그림(image) · 표 칸(합치기·꾸밈·선·너비)
              · (--level 을 줄 때) 칸 공책·글자 칸·큰 O·X 칸을 학교급에 맞게.
theme 아래는 디자인 값이라 건드리지 않는다.

쓰는 법:
  python check_worksheet_json.py 입력.json [--out 정리된.json] [--level 초1-2|초3-4|초5-6|중|고]
  --out 이 없으면 고치지 않고 알림만 표준 오류로 낸다. 종료 코드: 0 정상(고칠 것이 있어도 0), 1 JSON 을 못 읽음, 2 사용법 오류.
파이썬에서: clean(doc, level=None) -> (정리한 새 문서, 알림 목록)
"""

from __future__ import annotations

import argparse
import copy
import json
import sys
from pathlib import Path

import check_worksheet_cells as cells
import check_worksheet_fmt as fmt
import check_worksheet_table as table
from check_worksheet_choice import answer_notes, answer_problems, empty_leads

SKIP_KEYS = ("fmt", "bd")        # 열쇠 경로·선 값에는 글이 없으니 안으로 들어가지 않는다


def _note(notes: list, path: str, what: str) -> None:
    notes.append(f"고침: {path or '문서'} {what}")


def _clean_str(text: str, path: str, notes: list) -> str:
    fixed = fmt.clean_text(text)
    if fixed != text:
        _note(notes, path, "글의 서식 꼬리표를 정리했어요(짝 없는 표기·틀린 값·빈 구간 제거)")
    return fixed


def _clean_fmt_key(cur: dict, path: str, notes: list) -> None:
    fixed = fmt.clean_fmt(cur["fmt"])
    if fixed == cur["fmt"]:
        return
    _note(notes, path, "fmt(글 덩어리 서식)에서 틀린 값을 버렸어요")
    if fixed:
        cur["fmt"] = fixed
    else:
        del cur["fmt"]


def _clean_node(cur: dict, path: str, top: bool, notes: list) -> dict:
    """부품 하나 자체의 값(표 · 그림 · fmt · page)을 정리한 얕은 복사본."""
    kind = cur.get("kind")
    if kind == "grid":
        fixed = table.clean_grid(cur)
        if fixed != cur:
            _note(notes, path, "표 칸(합치기·꾸밈·선·너비)을 고쳤어요")
        cur = dict(fixed)
    elif kind == "image":
        fixed = fmt.clean_image(cur)
        if fixed != cur:
            _note(notes, path, "그림의 너비·정렬·설명 값을 고쳤어요")
        cur = fixed
    if "fmt" in cur and kind != "grid":
        _clean_fmt_key(cur, path, notes)
    if top and "page" in cur:
        fixed = fmt.clean_page(cur["page"])
        if fixed != cur["page"]:
            _note(notes, path, "page(쪽 설정)에서 틀린 값을 버렸어요")
        if fixed:
            cur["page"] = fixed
        else:
            del cur["page"]
    return cur


def _walk(value, path: str, top: bool, notes: list):
    if isinstance(value, str):
        return _clean_str(value, path, notes)
    if isinstance(value, list):
        return [_walk(item, f"{path}[{i}]", False, notes) for i, item in enumerate(value)]
    if not isinstance(value, dict):
        return value
    cur = _clean_node(dict(value), path, top, notes)
    out = {}
    for key, sub in cur.items():
        keep = (top and key == "theme") or key in SKIP_KEYS
        out[key] = sub if keep else _walk(sub, f"{path}.{key}" if path else key, False, notes)
    return out


def clean(doc: dict, level: str | None = None) -> tuple[dict, list[str]]:
    """입력 문서를 바꾸지 않고, 정리한 새 문서와 "고침: …" 알림 목록을 돌려준다.
    level(초1-2·초3-4·초5-6·중·고)을 주면 학교급 규칙(칸 공책·글자 칸·큰 O·X 칸)도 적용한다."""
    notes: list[str] = []
    if not isinstance(doc, dict):
        return doc, notes
    if level is not None and level not in cells.LEVELS:
        raise ValueError(f"학교급은 {', '.join(cells.LEVELS)} 가운데 하나여야 해요: {level}")
    result = _walk(copy.deepcopy(doc), "", True, notes)
    if level is not None:
        result = cells.apply_level(result, level, notes)
    theme = result.get("theme")
    result = cells.fit_notebooks({key: value for key, value in result.items() if key != "theme"}, "", notes)
    if theme is not None:
        result["theme"] = theme
    return result, notes


def _parse(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="학습지 입력 JSON 을 정리하고 고친 곳을 알려 준다.")
    parser.add_argument("input", help="입력 JSON 파일")
    parser.add_argument("--out", help="정리한 JSON 을 쓸 파일(없으면 알림만)")
    parser.add_argument("--level", choices=cells.LEVELS, help="학교급 규칙을 적용(없으면 적용 안 함)")
    return parser.parse_args(argv)


def _write(stream, text: str) -> None:
    stream.write(text + "\n")


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    args = _parse(argv)          # 사용법 오류는 argparse 가 종료 코드 2 로 끝낸다
    try:
        doc = json.loads(Path(args.input).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as error:
        _write(sys.stderr, f"오류: JSON 을 읽지 못했어요 ({error})")
        return 1
    if not isinstance(doc, dict):
        _write(sys.stderr, "오류: 학습지 JSON 은 { … } 꼴이어야 해요")
        return 1
    result, notes = clean(doc, args.level)
    notes += [f"확인 필요: {line}" for line in answer_problems(result) + answer_notes(result) + empty_leads(result)]
    for line in notes:
        _write(sys.stderr, line)
    if not notes:
        _write(sys.stderr, "고칠 곳이 없어요.")
    if args.out:
        Path(args.out).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        _write(sys.stderr, f"정리한 파일을 썼어요: {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

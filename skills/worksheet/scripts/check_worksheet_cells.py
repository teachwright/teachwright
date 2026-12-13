"""학교급에 맞춘 칸 고르기 (Teachpod server/ws-cell-kinds.js 를 옮김). --level 을 줬을 때만 쓴다.

기준: 글자 쓰기 자체가 목적인 곳만 칸 공책(notebook)·글자 칸(단답형 cells)·큰 O·X 칸(boxes)을 둔다.
  - 낱말 따라 쓰기·받아쓰기·바르게 쓰기 (초등 1~2학년이거나 국어)
  - 원고지에 쓰라는 활동
  - 초등 1~2학년의 짧은 낱말 답(단답형 글자 칸)
그 밖의 문장·생각·설명·정리·서술형 쓰기는 줄 칸(lines)으로 바꾼다.
"""

from __future__ import annotations

import re

LEVELS = ("초1-2", "초3-4", "초5-6", "중", "고")
LOWER_LEVEL = "초1-2"
NOTEBOOK_LABEL = re.compile(r"따라|받아쓰|바르게|낱말")
SHORT_TEXT = re.compile(r"낱말|글자|받아쓰|따라|바르게")
MAX_WORD_LETTERS, MAX_WORDS, MAX_TOTAL_LETTERS, MAX_LINES = 5, 6, 12, 8   # 12 는 생성기 notebook 한도와 같다
DEFAULT_LABEL = "낱말을 줄 칸에 따라 써요."


def _words_ok(words) -> bool:
    """낱말이 짧은지: 1~6개, 낱말마다 5자 이하, 모두 합쳐 12자 이하."""
    return (isinstance(words, list) and 0 < len(words) <= MAX_WORDS
            and all(isinstance(w, str) and 0 < len(w.strip()) <= MAX_WORD_LETTERS for w in words)
            and sum(len(w.strip()) for w in words) <= MAX_TOTAL_LETTERS)


def keep_notebook(ctx: dict, part: dict) -> bool:
    """칸 공책을 둘지: 낱말이 짧음 + (원고지 | 따라 쓰기·받아쓰기·바르게 쓰기이면서 초1~2 또는 국어)."""
    label = str(part.get("label") or "")
    if not _words_ok(part.get("words")):
        return False
    return bool(re.search("원고지", label)) or bool(
        NOTEBOOK_LABEL.search(label) and (ctx["lower"] or ctx["korean"]))


def keep_short(ctx: dict, item: dict) -> bool:
    """단답 글자 칸을 둘지: 초1~2 + 낱말을 쓰라는 문항 + 답 글자 수가 칸 수 이하."""
    answer = "" if item.get("answer") is None else str(item["answer"])
    try:
        count = int(item.get("cells") or 0)
    except (TypeError, ValueError):
        count = 0
    return ctx["lower"] and bool(SHORT_TEXT.search(str(item.get("text") or ""))) and len(answer) >= 1 and count >= len(answer)


def _lines_for(part: dict) -> list:
    words = part.get("words")
    count = min(MAX_LINES, max(1, len(words) if isinstance(words, list) else 1))
    return [{"kind": "text", "text": str(part.get("label") or DEFAULT_LABEL)}, {"kind": "lines", "count": count}]


def _fix_parts(parts: list, ctx: dict, path: str, notes: list) -> list:
    out = []
    for i, part in enumerate(parts):
        if isinstance(part, dict) and part.get("kind") == "notebook" and not keep_notebook(ctx, part):
            notes.append(f"고침: {path}[{i}] 이 학교급에서는 칸 공책이 맞지 않아 줄 칸으로 바꿨어요")
            out.extend(_lines_for(part))
        else:
            out.append(_visit(part, ctx, f"{path}[{i}]", notes))
    return out


def _fix_item(node: dict, ctx: dict, path: str, notes: list) -> None:
    if node.get("kind") == "단답형" and "cells" in node and not keep_short(ctx, node):
        del node["cells"]
        notes.append(f"고침: {path} 글자 칸(cells)이 이 학교급에 맞지 않아 줄 답 칸으로 바꿨어요")
    if node.get("kind") == "O·X" and "boxes" in node and not ctx["lower"]:
        del node["boxes"]
        notes.append(f"고침: {path} 큰 O·X 칸(boxes)은 초등 1~2학년용이라 뺐어요")


def _visit(node, ctx: dict, path: str, notes: list):
    if isinstance(node, list):
        return [_visit(n, ctx, f"{path}[{i}]", notes) for i, n in enumerate(node)]
    if not isinstance(node, dict):
        return node
    out = {}
    for key, value in node.items():
        sub = f"{path}.{key}" if path else key
        out[key] = _fix_parts(value, ctx, sub, notes) if key == "parts" and isinstance(value, list) \
            else _visit(value, ctx, sub, notes)
    _fix_item(out, ctx, path, notes)
    return out


def apply_level(doc: dict, level: str, notes: list) -> dict:
    """학교급 규칙을 적용한 새 문서. level 은 LEVELS 가운데 하나."""
    ctx = {"lower": level == LOWER_LEVEL, "korean": "국어" in str(doc.get("subject") or "")}
    return _visit(doc, ctx, "", notes)


def _fit_words(part: dict) -> list[str]:
    """생성기가 받는 낱말만: 글인 낱말을 앞에서부터, 모두 합쳐 12자를 넘지 않을 때까지."""
    kept, total = [], 0
    for word in part.get("words") if isinstance(part.get("words"), list) else []:
        text = word.strip() if isinstance(word, str) else ""
        if not text or total + len(text) > MAX_TOTAL_LETTERS:
            continue
        kept.append(text)
        total += len(text)
    return kept


def fit_notebooks(node, path: str, notes: list):
    """학교급과 상관없이: 생성기 한도(낱말 글 목록, 합쳐 12자)를 넘는 칸 공책을 고친다.

    넘친 낱말은 빼고, 남는 낱말이 없으면 줄 칸으로 바꾼다. 고치지 않으면 생성기가 오류로 멈춘다.
    """
    if isinstance(node, list):
        out = []
        for i, item in enumerate(node):
            at = f"{path}[{i}]"
            if not (isinstance(item, dict) and item.get("kind") == "notebook"):
                out.append(fit_notebooks(item, at, notes))
                continue
            words = _fit_words(item)
            if words == item.get("words"):
                out.append(item)
            elif words:
                notes.append(f"고침: {at} 칸 공책 낱말이 한 줄에 다 들어가지 않아 {len(words)}개만 남겼어요(모두 합쳐 {MAX_TOTAL_LETTERS}자까지)")
                out.append({**item, "words": words})
            else:
                notes.append(f"고침: {at} 칸 공책에 쓸 낱말이 없거나 너무 길어 줄 칸으로 바꿨어요")
                out.extend(_lines_for(item))
        return out
    if isinstance(node, dict):
        return {key: fit_notebooks(value, f"{path}.{key}" if path else key, notes) for key, value in node.items()}
    return node

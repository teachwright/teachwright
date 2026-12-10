"""record_overlap 시험: 빨라진 비교가 예전 비교와 같은 결과를 내는지, 예전 비교보다 훨씬 빠른지. 예문은 지어낸 문장이다."""

import time
import unittest

import record_overlap as ro


class _OldGroups:
    """예전 구현 그대로 (결과 비교용)."""

    def __init__(self) -> None:
        self.groups: dict[str, dict] = {}

    def add(self, kind: str, phrase: str, items: list[dict]) -> None:
        group = self.groups.setdefault(f"{kind}:{phrase}", {"kind": kind, "phrase": phrase, "items": []})
        for item in items:
            if item not in group["items"]:
                group["items"].append(item)

    def has(self, kind: str, phrase: str) -> bool:
        return f"{kind}:{phrase}" in self.groups


def _old_compare(a: dict, b: dict, groups: _OldGroups, min_run: int, near_copy: bool) -> None:
    aw, bw = [t["word"] for t in a["tokens"]], [t["word"] for t in b["tokens"]]
    if ro._same_text(a["text"]) == ro._same_text(b["text"]):
        groups.add("same", a["text"], [ro._whole(a), ro._whole(b)])
    for x in range(len(aw)):
        for y in range(len(bw)):
            if x and y and aw[x - 1] == bw[y - 1]:
                continue
            n = 0
            while x + n < len(aw) and y + n < len(bw) and aw[x + n] == bw[y + n]:
                n += 1
            if n >= min_run:
                groups.add("similar", " ".join(aw[x:x + n]), [ro._item(a, x, x + n - 1), ro._item(b, y, y + n - 1)])
    if (near_copy and a["plain_len"] >= ro.NEAR_MIN and b["plain_len"] >= ro.NEAR_MIN
            and ro.dice(a["grams"], b["grams"]) >= ro.NEAR and not groups.has("same", a["text"])):
        groups.add("similar", a["text"], [ro._whole(a), ro._whole(b)])
    tail = ro.ENDING_WORDS
    if len(aw) >= tail and len(bw) >= tail and aw[-tail:] == bw[-tail:]:
        groups.add("ending", " ".join(aw[-tail:]),
                   [ro._item(a, len(aw) - tail, len(aw) - 1), ro._item(b, len(bw) - tail, len(bw) - 1)])


def old_overlap(texts: list[str], ignore: list[str] | None = None, min_run: int = ro.MIN_RUN, near_copy: bool = True) -> dict:
    phrases = sorted({p.strip() for p in ignore or [] if len(p.strip()) >= ro.MIN_IGNORE}, key=len, reverse=True)
    sentences = [s for number, text in enumerate(texts, 1) for s in ro._sentences(number, str(text or ""), phrases)]
    groups = _OldGroups()
    for i, a in enumerate(sentences):
        for b in sentences[i + 1:]:
            if a["entry"] != b["entry"]:
                _old_compare(a, b, groups, min_run, near_copy)
    found = list(groups.groups.values())
    return {"summary": {kind: sum(1 for g in found if g["kind"] == kind) for kind in ro.KIND_LABELS}, "groups": found}


SENTENCE = "학생은 실험 결과를 표로 정리하고 원인을 분석하여 발표함. "


def class_texts(students: int, sentences: int) -> list[str]:
    return [SENTENCE.replace("학생", f"학생{i}") * sentences for i in range(students)]


class SameResultTest(unittest.TestCase):
    def test_matches_the_old_comparison(self):
        cases = [
            (class_texts(6, 4), None),
            (["가 나 다 라 마 바 사 아 자 차. 하나 둘 셋 넷.", "x 가 나 다 라 마 바 사 아 자 차 카. 하나 둘 셋 넷.",
              "가 나 다 가 나 다 라 마 바 사 아 자. 다른 문장임.", "전혀 다른 글을 씀. 하나 둘 셋 넷."], None),
            (["실험 결과를 표로 정리하고 원인을 분석함 (2026.03.02.) 발표함.",
              "실험 결과를 표로 정리하고 원인을 분석함 (2026.04.02.) 발표함."], ["원인을"]),
            (["a a a a a a a a a a.", "a a a a a a a a a a a a."], None),
        ]
        for texts, ignore in cases:
            with self.subTest(texts=texts[:2]):
                self.assertEqual(ro.overlap(texts, ignore), old_overlap(texts, ignore))
                self.assertEqual(ro.overlap(texts, ignore, min_run=3, near_copy=False),
                                 old_overlap(texts, ignore, min_run=3, near_copy=False))


def _seconds(run) -> float:
    start = time.perf_counter()
    run()
    return time.perf_counter() - start


class SpeedTest(unittest.TestCase):
    def test_thirty_students_fifteen_sentences(self):
        self.assertEqual(ro.overlap(class_texts(30, 15))["summary"], {"same": 0, "similar": 30, "ending": 1})

    def test_much_faster_than_the_old_comparison(self):
        # 정해 둔 초 대신 같은 기계에서 예전 비교와 견준다: CI(커버리지 측정·느린 러너)에서도 흔들리지 않게.
        # 30명×15문장은 개발 PC에서 약 0.5초(예전 약 4~5초). 15명에서는 5배쯤 빠르다
        texts = class_texts(15, 15)
        new = min(_seconds(lambda: ro.overlap(texts)) for _ in range(3))
        old = _seconds(lambda: old_overlap(texts))
        self.assertLess(new * 3, old, f"새 비교 {new:.3f}초, 예전 비교 {old:.3f}초")


if __name__ == "__main__":
    unittest.main()

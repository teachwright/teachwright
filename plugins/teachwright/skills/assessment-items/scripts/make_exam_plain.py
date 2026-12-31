"""평가 문항 JSON을 일반 2단 시험지(문제지)와 정답·해설 hwpx로 만든다. 표준 라이브러리만 쓴다.

원안지(assets/exam_form.hwpx + fill_exam.py)가 아닌 문제지 경로(shared/exam-paper-plain.md)를 한 JSON으로 묶었다.
원격 MCP(packages/mcp-remote/src/hwpx/exam.ts)가 같은 규칙을 JS로 옮겨 ChatGPT 같은 앱에서도 같은 파일을 만든다.
이 스크립트가 원본이고, JS 시험은 같은 입력으로 만든 본문이 이 스크립트의 본문과 글자 하나까지 같은지 본다.

입력 꼴:
    {
      "title": "○○○○학년도 ○학기 정기시험",     # 시험 이름 (형성평가면 "Ⅱ단원 형성평가"). 모르는 값은 ○
      "subject": "공통수학1",
      "grade": "○학년", "period": "제○교시",          # 정기시험 머리. 모르면 적지 않는다(○로 나온다)
      "kind": "regular" | "quiz",                     # 정기시험(기본) 또는 형성평가·단원평가(가벼운 머리)
      "unit": "Ⅱ. 집합과 명제",                       # 형성평가 머리 왼쪽 칸
      "notes": ["…"],                                 # 유의사항 (정기시험은 없으면 기본 문장)
      "items": [
        {"stem": "…", "points": 3.5, "box": ["…"], "box_label": "<자료>", "bogi": ["ㄱ. …"],
         "choices": ["…", …], "layout": "auto", "answer": 3, "answer_text": "셋째 선지의 글 그대로", "explanation": "…"},
        {"stem": "…", "points": 5, "lines": 5, "answer": "모범 답안", "explanation": "…"}   # choices 없으면 서답형
      ]
    }
선택형 answer는 선지 번호(첫 선지가 1)이고 문항 번호가 아니다. answer_text가 그 번호의 선지와 다르면 만들지 않고, 정답·해설은 answer_text가 있어야 만든다.

사용법:
    python make_exam_plain.py 문항.json 문제지.hwpx            # 학생에게 나눠 줄 문제지 (정답 없음)
    python make_exam_plain.py 문항.json 정답.hwpx --answers    # 서답형 확인 안내·정답표·서답형 모범 답안·문항별 해설
"""

from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

from choice_text import MARKS as _MARKS, find_choice, listed_choice, names_all, read_numbers
from written_notice import written_notice

CIRCLED = "①②③④⑤"
KINDS = ("regular", "quiz")
LAYOUTS = ("auto", "1x5", "2x3", "5x1")
LIMITS = {"items": 25, "choices": 5, "box": 10, "notes": 6, "lines": 15, "chars": 1000, "total_chars": 12000,
          "equation_marks": 150, "bold_marks": 100}
# 파이썬과 JS 가 공백으로 보는 범위가 다른 글자(BOM·NEL·제어 문자)는 읽을 때 지운다 (두 쪽 본문을 같게)
STRAY = re.compile("[\x00-\x08\x0e-\x1f\x7f\x85\ufeff]")
EQUATION_MARK = re.compile(r"\{(?=\{)")
BOLD_MARK = re.compile(r"\*(?=\*)")
DEFAULT_LINES = 4
BUNDLE_ITEMS = 5            # 정답표 한 묶음에 들어갈 문항 수 어림 (묶음은 4개까지)
MAX_BUNDLES = 4
REGULAR_NOTES = ("선택형은 답안지에 컴퓨터용 사인펜으로 표기하시오.",
                 "서답형은 답안지의 정해진 칸에 검은색 볼펜으로 쓰시오.",
                 "문항마다 배점이 표시되어 있습니다.")
EXAM_PAGE = {"page": "sheet", "columns": 2, "column_line": True, "page_numbers": "center"}


class ExamError(ValueError):
    """입력이 잘못됐다. 교사에게 그대로 보여 줄 수 있는 문장."""


# ---------------------------------------------------------------- 입력 읽기

def _text(value, where: str, required: bool = False) -> str:
    if value is None or value == "":
        if required:
            raise ExamError(f"{where}이(가) 필요함")
        return ""
    if isinstance(value, bool) or not isinstance(value, (str, int, float)):
        raise ExamError(f"{where}: 글자여야 함")
    text = STRAY.sub("", str(value))
    if len(text) > LIMITS["chars"]:
        raise ExamError(f"{where}: 글이 너무 김 ({LIMITS['chars']}자까지)")
    return text


def _texts(value, where: str, limit: int) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, list):
        raise ExamError(f"{where}: 글 목록이어야 함")
    if len(value) > limit:
        raise ExamError(f"{where}: {limit}개까지 받음")
    return [_text(item, f"{where} {index}번째") for index, item in enumerate(value, 1)]


def _points(value, where: str) -> float:
    """배점: 0보다 크고 소수 첫째 자리까지 (합계를 정확히 셈하려고)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0.1 <= value <= 100:
        raise ExamError(f"{where}: points는 0.1 이상 100 이하인 수여야 함")
    if abs(value * 10 - round(value * 10)) > 1e-9:
        raise ExamError(f"{where}: points는 소수 첫째 자리까지 (예: 3.5)")
    return value


def fmt(value: float) -> str:
    return str(int(value)) if float(value).is_integer() else str(value)


# ---------------------------------------------------------------- 정답 번호와 정답 선지의 글 (호환 시험 문제 35: 선지 번호 자리에 문항 번호를 적음)

ECHO_CHARS = 40
SEVERAL_GUIDE = "정답이 둘 이상이면 \"②, ④\"처럼 번호만 적습니다"


def short(text: str) -> str:
    return text if len(text) <= ECHO_CHARS else f"{text[:ECHO_CHARS]}…"


def _pointed(choices: list[str], answer, where: str) -> tuple[list[int], bool]:
    """answer가 가리키는 선지 번호들과, 선지의 글까지 적었는지."""
    if isinstance(answer, list):
        raise ExamError(f"{where}: answer는 선지 번호 하나여야 함. {SEVERAL_GUIDE}")
    if isinstance(answer, float) and answer.is_integer():
        answer = int(answer)
    written = _text(answer, f"{where} answer").strip()
    if not written:
        return [], False
    same, head = find_choice(choices, written)
    numbers = read_numbers(written)
    inside = bool(numbers) and all(1 <= number <= len(choices) for number in numbers)
    listed = listed_choice(choices, written) if len(numbers) > 1 else 0
    if listed:                                                   # 선지의 글이 "2, 3"처럼 수를 늘어놓은 것
        return [listed], True
    if inside:
        return numbers, len(numbers) > 1 or same == numbers
    if isinstance(answer, int) or (numbers and not same):       # 범위 밖의 수를 선지의 글로 읽으면 문항 번호가 지나간다
        raise ExamError(f"{where}: answer는 1~{len(choices)} (선지 번호). 문항 번호가 아닙니다. {SEVERAL_GUIDE}")
    if not same:
        raise ExamError(f"{where}: answer \"{short(written)}\"와 같은 선지가 없음. 선지 번호(첫 선지가 1)나 정답 선지의 글을 그대로 적어 주세요. {SEVERAL_GUIDE}")
    if head and head not in same:
        raise ExamError(f"{where}: answer \"{short(written)}\"의 글은 {same[0]}번 선지임. 문항을 다시 풀어 번호와 글을 맞춰 주세요")
    return same[:1], True


def _choice_answer(choices: list[str], raw: dict, where: str) -> tuple[str, bool, str]:
    """(정답 기호, 정답 선지의 글을 받았는지, 번호와 글이 다르면 고칠 말)."""
    given = _text(raw.get("answer_text"), f"{where} answer_text").strip()
    numbers, stated = _pointed(choices, raw.get("answer"), where)
    if len(numbers) > 1:
        shown = ", ".join(CIRCLED[number - 1] for number in numbers)
        if given and not names_all(choices, numbers, given):
            return "", False, (f"{where}: answer는 {shown}인데 answer_text는 \"{short(given)}\"임. 문항을 다시 풀어 맞는 쪽으로 고치고, "
                               "정답이 둘 이상이면 answer_text에 그 선지들의 글을 쉼표로 이어 모두 적어 주세요")
        return shown, True, ""
    number = numbers[0] if numbers else 0
    if not given:
        return CIRCLED[number - 1] if number else "", stated, ""
    same, head = find_choice(choices, given)
    mine = f" (answer {number}번 선지는 \"{short(choices[number - 1])}\")" if number else ""
    if not same:
        return "", False, f"{where}: answer_text \"{short(given)}\"와 같은 선지가 없음{mine}. 정답 선지의 글을 choices에 적은 그대로 적어 주세요"
    if head and head not in same:
        return "", False, f"{where}: answer_text \"{short(given)}\"의 글은 {same[0]}번 선지임. 문항을 다시 풀어 번호와 글을 맞춰 주세요"
    if number and number not in same:
        return "", False, (f"{where}: answer는 {number}번({short(choices[number - 1])})인데 answer_text는 {same[0]}번 선지의 글임. 문항을 다시 풀어 맞는 쪽으로 "
                           "고쳐 주세요. answer는 문항 번호가 아니라 선지 번호(첫 선지가 1)입니다. 해설도 그 답과 맞는지 보세요")
    return CIRCLED[(number or same[0]) - 1], True, ""


def _item(raw, index: int) -> dict:
    where = f"{index}번째 문항"
    if not isinstance(raw, dict):
        raise ExamError(f"{where}: {{stem, points, …}} 꼴이어야 함")
    choices = _texts(raw.get("choices"), f"{where} choices", LIMITS["choices"])
    if choices and len(choices) < 2:
        raise ExamError(f"{where}: choices는 2~{LIMITS['choices']}개 (서답형이면 choices를 빼세요)")
    if any(not choice.strip() for choice in choices):
        raise ExamError(f"{where}: 빈 선지가 있음")
    layout = raw.get("layout") or "auto"
    if layout not in LAYOUTS:
        raise ExamError(f"{where}: layout은 {', '.join(LAYOUTS)} 가운데 하나")
    lines = raw.get("lines", DEFAULT_LINES)
    if lines is None:
        lines = DEFAULT_LINES
    if isinstance(lines, bool) or not isinstance(lines, int) or not 1 <= lines <= LIMITS["lines"]:
        raise ExamError(f"{where}: lines는 1~{LIMITS['lines']} 정수")
    answer, stated, problem = _choice_answer(choices, raw, where) if choices else (_text(raw.get("answer"), f"{where} answer"), True, "")
    return {
        "stem": _text(raw.get("stem"), f"{where} stem", required=True),
        "points": _points(raw.get("points"), where),
        "box": _texts(raw.get("box"), f"{where} box", LIMITS["box"]),
        "box_label": _text(raw.get("box_label"), f"{where} box_label"),
        "bogi": _texts(raw.get("bogi"), f"{where} bogi", LIMITS["box"]),
        "choices": choices, "layout": layout, "lines": lines,
        "answer": answer, "stated": stated, "problem": problem,
        "explanation": _text(raw.get("explanation"), f"{where} explanation"),
    }


def read_exam(raw) -> dict:
    if not isinstance(raw, dict):
        raise ExamError("평가 문항은 {title, subject, items} 꼴이어야 함")
    kind = raw.get("kind") or "regular"
    if kind not in KINDS:
        raise ExamError("kind는 regular(정기시험) 또는 quiz(형성평가·단원평가)")
    items = raw.get("items")
    if not isinstance(items, list) or not items:
        raise ExamError("items에 문항이 하나 이상 있어야 함")
    if len(items) > LIMITS["items"]:
        raise ExamError(f"문항은 {LIMITS['items']}개까지")
    exam = {
        "title": _text(raw.get("title"), "title", required=True),
        "subject": _text(raw.get("subject"), "subject", required=True),
        "grade": _text(raw.get("grade"), "grade") or "○학년",
        "period": _text(raw.get("period"), "period") or "제○교시",
        "unit": _text(raw.get("unit"), "unit"),
        "kind": kind,
        "notes": _texts(raw.get("notes"), "notes", LIMITS["notes"]),
        "items": [_item(item, index) for index, item in enumerate(items, 1)],
    }
    _check_totals(exam)
    problems = [item["problem"] for item in exam["items"] if item["problem"]]
    if problems:
        raise ExamError("\n".join(problems))
    return exam


def _all_texts(exam: dict) -> list[str]:
    head = [exam["title"], exam["subject"], exam["grade"], exam["period"], exam["unit"], *exam["notes"]]
    return head + [text for item in exam["items"] for text in
                   [item["stem"], item["explanation"], item["answer"], item["box_label"],
                    *item["box"], *item["bogi"], *item["choices"]]]


def _check_totals(exam: dict) -> None:
    """원격 MCP 무료 요금제 CPU 10ms 안에 들게 둔 합계 한도 (한도 끝 입력으로 잼).

    '{{'·'**' 는 하나마다 줄 끝까지 짝을 찾으므로 글 길이와 따로 수를 막는다."""
    texts = _all_texts(exam)
    if sum(map(len, texts)) > LIMITS["total_chars"]:
        raise ExamError(f"문항 글이 모두 합쳐 너무 김 ({LIMITS['total_chars']}자까지)")
    if sum(len(EQUATION_MARK.findall(text)) for text in texts) > LIMITS["equation_marks"]:
        raise ExamError(f"'{{{{' 가 너무 많음 (수식 {LIMITS['equation_marks']}개까지)")
    if sum(len(BOLD_MARK.findall(text)) for text in texts) > LIMITS["bold_marks"]:
        raise ExamError(f"'**' 가 너무 많음 (굵게 {LIMITS['bold_marks'] // 2}곳까지)")


# ---------------------------------------------------------------- 묶음 셈

def _split(exam: dict) -> tuple[list[dict], list[dict]]:
    return ([item for item in exam["items"] if item["choices"]], [item for item in exam["items"] if not item["choices"]])


def _total(items: list[dict]) -> float:
    return round(sum(item["points"] for item in items) * 10) / 10


def _summary(choice: list[dict], written: list[dict]) -> str:
    if choice and written:
        return f"선택형 {len(choice)}문항({fmt(_total(choice))}점) · 서답형 {len(written)}문항({fmt(_total(written))}점) · 총점 {fmt(_total(choice + written))}점"
    parts = [f"선택형 {len(choice)}문항"] * bool(choice) + [f"서답형 {len(written)}문항"] * bool(written)
    return f"{' · '.join(parts)} (총 {fmt(_total(choice + written))}점)"


def _center(text: str, **extra) -> dict:
    return {"text": text, "align": "center", **extra}


def _label(text: str) -> dict:
    return {"text": text, "shade": True, "bold": True, "align": "center"}


# ---------------------------------------------------------------- 문제지

def _head(exam: dict, choice: list[dict], written: list[dict]) -> list[dict]:
    """머리 표, 신원 표, (있으면) 유의사항 상자. 모두 1단(전체 너비)에 놓인다."""
    if exam["kind"] == "regular":
        head = {"type": "table", "widths": [2, 5, 2], "rows": [
            [_center(exam["period"]), _center(exam["title"]), _center(exam["grade"])],
            [_center(exam["subject"], colspan=3, bold=True)],
            [_center(_summary(choice, written), colspan=3)]]}
        names = ("학년", "반", "번호", "성명", "감독 확인")
        widths = [1.2, 1, 1, 1, 1.2, 1, 1.2, 2.4, 1.8, 1.4]
    else:
        left = f"{exam['subject']} · {exam['unit']}" if exam["unit"] else exam["subject"]
        count = len(choice) + len(written)
        head = {"type": "table", "widths": [3, 4, 2], "rows": [
            [_center(left), _center(exam["title"], bold=True), _center(f"{count}문항 / {fmt(_total(choice + written))}점")]]}
        names = ("학년", "반", "번호", "성명")
        widths = [1.2, 1, 1, 1, 1.2, 1, 1.2, 3]
    identity = {"type": "table", "widths": widths, "rows": [[cell for name in names for cell in (_label(name), "")]]}
    notes = exam["notes"] or ([] if exam["kind"] == "quiz" else
                              [note for note in REGULAR_NOTES if written or "서답형" not in note])
    blocks = [head, identity]
    if notes:
        blocks.append({"type": "table", "rows": [["\n".join(f"• {note}" for note in notes)]]})
    return blocks


def _choice_blocks(item: dict, number: int) -> list[dict]:
    blocks = [{"type": "stem", "number": number, "text": item["stem"], "points": item["points"]}]
    if item["box"]:
        blocks.append({"type": "box", "label": item["box_label"], "paragraphs": item["box"]})
    if item["bogi"]:
        blocks.append({"type": "box", "label": "<보 기>", "paragraphs": item["bogi"]})
    blocks.append({"type": "choices", "items": item["choices"], "layout": item["layout"]})
    return blocks


def exam_spec(exam: dict) -> dict:
    """문제지 make_hwpx 명세: 머리 블록은 1단, 문항부터 2단. 정답은 넣지 않는다."""
    choice, written = _split(exam)
    head = _head(exam, choice, written)
    blocks = [block for number, item in enumerate(choice, 1) for block in _choice_blocks(item, number)]
    if written:
        blocks.append({"type": "heading", "text": "서답형", "level": 2})
        for number, item in enumerate(written, 1):
            blocks.append({"type": "stem", "text": f"**[서답형 {number}]** {item['stem']}", "points": item["points"]})
            blocks.append({"type": "answer_box", "lines": item["lines"]})
    return {**EXAM_PAGE, "header_blocks": len(head), "doc_title": f"{exam['subject']} {exam['title']}",
            "blocks": head + blocks}


# ---------------------------------------------------------------- 정답·해설

def _answer_table(choice: list[dict]) -> dict:
    """선택형 정답표: (문항 | 배점 | 정답) 묶음을 옆으로 나란히. 5문항마다 한 묶음, 4묶음까지."""
    bundles = min(MAX_BUNDLES, math.ceil(len(choice) / BUNDLE_ITEMS))
    per = math.ceil(len(choice) / bundles)
    rows = []
    for row in range(per):
        cells: list = []
        for bundle in range(bundles):
            index = bundle * per + row
            item = choice[index] if index < len(choice) else None
            cells += ([_center(str(index + 1)), _center(fmt(item["points"])), _center(item["answer"])] if item
                      else ["", "", ""])
        rows.append(cells)
    return {"type": "table", "header": ["문항", "배점", "정답"] * bundles, "rows": rows}


def _explanations(choice: list[dict], written: list[dict]) -> list[dict]:
    explained = [(f"{number}.", item) for number, item in enumerate(choice, 1)]
    explained += [(f"서답형 {number}.", item) for number, item in enumerate(written, 1)]
    blocks = []
    for label, item in explained:
        if item["explanation"]:
            answer = f"정답 {item['answer']}. " if item["answer"] and item["choices"] else ""
            blocks.append({"type": "paragraph", "text": f"**{label}** {answer}{item['explanation']}"})
    return [{"type": "heading", "text": "문항별 해설", "level": 2}, *blocks] if blocks else []


def exam_notice(exam: dict) -> str:
    """서답형 확인 안내. 서답형이 없으면 빈 글."""
    return written_notice(list(range(1, len(_split(exam)[1]) + 1)))


def answers_spec(exam: dict) -> dict:
    """정답·해설 make_hwpx 명세 (1단): 서답형 확인 안내 → 점수표 → 선택형 정답표 → 서답형 모범 답안 → 문항별 해설."""
    choice, written = _split(exam)
    names = ["선택형"] * bool(choice) + ["서답형"] * bool(written) + ["합계"]
    totals = [_total(choice)] * bool(choice) + [_total(written)] * bool(written) + [_total(choice + written)]
    blocks = [{"type": "paragraph", "text": f"{exam['subject']} · {exam['title']}", "align": "center"},
              *([{"type": "paragraph", "text": exam_notice(exam)}] if written else []),
              {"type": "table", "header": names, "rows": [[_center(f"{fmt(total)}점") for total in totals]]}]
    if choice:
        blocks += [{"type": "heading", "text": "선택형 정답", "level": 2}, _answer_table(choice)]
    if written:
        blocks += [{"type": "heading", "text": "서답형 모범 답안", "level": 2},
                   {"type": "table", "header": ["문항", "모범 답안", "배점"], "widths": [1.4, 6, 1],
                    "rows": [[_center(f"서답형 {number}"), item["answer"], _center(fmt(item["points"]))]
                             for number, item in enumerate(written, 1)]}]
    return {"page": "sheet", "page_numbers": "center", "title": "정답 및 해설",
            "doc_title": f"{exam['subject']} {exam['title']} 정답 및 해설",
            "blocks": blocks + _explanations(choice, written)}


# ---------------------------------------------------------------- 정답 번호와 해설 견주기

MIN_CHOICE_CHARS = 2        # 한 글자 선지(가, ㄱ, 3)는 해설 어디에나 있어 견주지 않는다


def _mentioned(choices: list[str], explanation: str) -> list[int]:
    """해설에 글이 그대로 나온 선지 번호(0부터). 긴 선지부터 찾아 지워, 다른 선지에 든 짧은 선지를 잘못 세지 않는다."""
    rest, found = _MARKS.sub("", explanation), []
    for index, choice in sorted(enumerate(_MARKS.sub("", choice) for choice in choices), key=lambda pair: -len(pair[1])):
        pattern = re.compile(rf"(?<![A-Za-z0-9])(?<![0-9]\.){re.escape(choice)}(?![A-Za-z0-9]|\.[0-9])")
        if len(choice) >= MIN_CHOICE_CHARS and pattern.search(rest):
            found.append(index)
            rest = pattern.sub("\n", rest)
    return found


NEGATIVE_STEM = re.compile(r"않은|않는|아닌|틀린|없는|잘못")
DENIES = re.compile(r"아니|아닌|않|없|무관|틀리|틀린|잘못")


def _left_out(item: dict, answer: int, found: list[int]) -> int | None:
    """"해당하지 않는 것"을 묻는데 해설이 정답까지 넣어 하나만 빼고 다 말하면, 빠진 선지(0부터)가 정답일 수 있다 (문제 35)."""
    left = [index for index in range(len(item["choices"])) if index not in found]
    if len(item["choices"]) < 3 or len(left) != 1 or left[0] == answer or not NEGATIVE_STEM.search(item["stem"]):
        return None
    right = item["choices"][answer]
    denied = any(DENIES.search(line) and _mentioned([right], line) for line in re.split(r"[.!?\n]", item["explanation"]))
    return None if denied or len(_MARKS.sub("", item["choices"][left[0]])) < MIN_CHOICE_CHARS else left[0]


def answer_warnings(exam: dict) -> list[str]:
    """해설에 정답 선지의 글은 없고 다른 선지 하나의 글만 있거나, 부정형 문두에서 다른 선지만 빠졌으면 알린다. 추측이라 막지는 않는다."""
    out = []
    for number, item in enumerate(_split(exam)[0], 1):
        answer = CIRCLED.find(item["answer"]) if len(item["answer"]) == 1 else -1
        found = _mentioned(item["choices"], item["explanation"]) if answer >= 0 else []
        if len(found) == 1 and found[0] != answer:
            out.append(f"{number}번: 정답은 {CIRCLED[answer]}인데 해설에는 {CIRCLED[found[0]]}의 글만 나옵니다. 정답 번호(1부터)와 해설이 맞는지 확인하세요")
        elif found and (left := _left_out(item, answer, found)) is not None:
            out.append(f"{number}번: 정답은 {CIRCLED[answer]}인데 해설은 {CIRCLED[left]}만 빼고 나머지 선지를 모두 말합니다. "
                       f"\"않는 것\"을 묻는 문항이면 {CIRCLED[left]}가 정답일 수 있으니 다시 풀어 확인하세요")
    return out


def answer_text_gate(exam: dict) -> None:
    """정답·해설은 정답 선지의 글까지 받아야 만든다. 번호만으로는 문항 번호를 잘못 적어도 알 수 없다."""
    missing = [f"{number}번" for number, item in enumerate(_split(exam)[0], 1) if item["answer"] and not item["stated"]]
    if missing:
        raise ExamError(f"정답·해설을 만들려면 선택형마다 정답 선지의 글이 필요함 ({', '.join(missing)}). 문항을 다시 풀고 "
                        "\"answer_text\"에 정답 선지의 글을 choices에 적은 그대로 더해 주세요. answer_text를 넣을 수 없으면 answer에 \"④ 정답 선지의 글\"처럼 기호와 글을 함께 적어도 됩니다")


def answer_lines(exam: dict) -> list[str]:
    """선택형 정답을 선지의 글과 함께 되돌린다 (AI와 교사가 번호만 보고 지나치지 않게)."""
    return [f"{number}번 {item['answer']} {short(item['choices'][CIRCLED.index(item['answer'])])}" if len(item["answer"]) == 1 else f"{number}번 {item['answer']}"
            for number, item in enumerate(_split(exam)[0], 1) if item["answer"]]


def spec_of(raw, answers: bool = False) -> dict:
    exam = read_exam(raw)
    return answers_spec(exam) if answers else exam_spec(exam)


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    paths = [arg for arg in args if not arg.startswith("--")]
    if len(paths) != 2:
        print(__doc__.split("사용법:")[1].strip())
        return 2
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from make_hwpx import build_hwpx  # noqa: PLC0415  (스크립트 폴더를 경로에 넣은 뒤)
    from make_hwpx_save import file_error_message, input_error  # noqa: PLC0415
    from make_hwpx_text import real_newlines  # noqa: PLC0415

    try:
        raw = real_newlines(json.loads(Path(paths[0]).read_text(encoding="utf-8")))
        exam, answers = read_exam(raw), "--answers" in args
        if answers:
            answer_text_gate(exam)
        warnings = [*build_hwpx(answers_spec(exam) if answers else exam_spec(exam), Path(paths[1])),
                    *(f"확인 필요: {line}" for line in [*answer_warnings(exam), exam_notice(exam)] if line)]
        if answers and (told := answer_lines(exam)):
            warnings.append(f"정답 확인 (문항을 다시 풀어 맞는지 보세요): {' / '.join(told)}")
    except (OSError, ValueError) as error:
        print(file_error_message(error) if isinstance(error, OSError) else input_error(error))
        return 1
    for warning in warnings:
        print(warning)
    print(f"만들었습니다: {paths[1]}")
    return 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):      # 윈도 기본 출력(cp949)이면 도구가 한글 알림을 읽지 못한다
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    sys.exit(main())

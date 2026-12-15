"""학습지 학생용에 답이 드러나는지 점검한다 (2026-12-15 품질 평가: 이름표·제목·예시로 답이 보이던 문제).

보는 답:
  - 글 속 빈칸 [[답]] 의 답 (두 글자 이상). 학생용에서는 빈칸이 비지만, 같은 말이 제목·학습 목표·이름표·
    다른 문장·용어 풀이에 그대로 있으면 학생이 답을 보고 쓴다.
  - 숫자가 든 짧은 답 (문항·답 칸의 answer, 예: "x=3, y=6"). 개념 정리의 예시가 그 문항을 그대로 풀어 보여 주면 답이 보인다.
O·X, 선택형 번호, 한 글자 답은 보지 않는다(어디에나 나오는 글이라 점검이 뜻이 없다).
교사용 정답이 채점 기준·해설과 맞는지도 함께 본다 (check_worksheet_criteria.py).

쓰는 법:
  python check_worksheet_answers.py 입력.json [학생용.hwpx]
  입력 JSON 에서 답이 보이는 자리를 알려 주고, 학생용 hwpx 를 주면 만든 파일의 글(수식 포함)에서도 찾는다.
  마지막 줄은 RESULT: PASS 또는 RESULT: FIX. 종료 코드: 0 통과, 1 고칠 곳 있음, 2 사용법·파일 오류.
파이썬에서: answer_leaks(doc) -> 알림 목록, hwpx_leaks(doc, 경로) -> 알림 목록
"""

from __future__ import annotations

import json
import re
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree

from check_worksheet_criteria import criteria_conflicts

BLANK = re.compile(r"\[\[(.+?)\]\]", re.S)
TAG = re.compile(r"\{\[[^\]\n]*\]\}|\{\[/\]\}")
# 학생용에 나오지 않는 교사용 칸 (정답·해설·채점·지도 메모·교사용 정답지)
TEACHER_KEYS = frozenset({"answer", "answers", "explain", "point", "model", "accept", "tip", "blank_notes",
                          "teacher_sheet", "teacher", "notes", "review", "curriculum", "standards"})
# 글이 아닌 값(디자인·크기·종류)
SKIP_KEYS = frozenset({"fmt", "bd", "theme", "page", "image", "images", "kind", "layout", "align", "design", "deco"})
MIN_TEXT_ANSWER = 2      # 한 글자 답(해, 수, 물 …)은 어디에나 있어 보지 않는다
MIN_NUMBER_ANSWER = 3    # 정리한 뒤 세 글자 이상인 숫자 답만 본다 ("x=3y=6", "12cm")
MAX_NUMBER_ANSWER = 40
MAX_PLACES = 3
# 보기(선택지)는 답 후보를 늘어놓는 자리라 답 낱말이 있어도 드러난 것으로 보지 않는다. 숫자 답은 문항 글(식)도 뺀다
CHOICE_PATH = re.compile(r"\.options\[\d+\]$|\.items\[\d+\]$")
QUESTION_TEXT = re.compile(r"^questions\[\d+\]\.text$|\.question\.text$")
HWPX_TEXT_TAGS = ("}t", "}script")


def _plain(text: str) -> str:
    return re.sub(r"\s+", " ", TAG.sub("", text).replace("**", "").replace("{{", "").replace("}}", "")).strip()


def _squeeze(text: str) -> str:
    """숫자 답 견주기용: 빈칸·쉼표·수식 표지를 걷는다."""
    return re.sub(r"[\s,·]", "", _plain(text))


def _strings(value, path: str = ""):
    """교사용 칸과 디자인 값을 뺀 모든 글을 (자리, 글) 로 낸다. 빈칸 표지는 그대로 둔다."""
    if isinstance(value, str):
        yield path, value
    elif isinstance(value, list):
        for index, item in enumerate(value, 1):
            yield from _strings(item, f"{path}[{index}]")
    elif isinstance(value, dict):
        for key, item in value.items():
            if key in TEACHER_KEYS or key in SKIP_KEYS or key.startswith("_"):
                continue
            yield from _strings(item, f"{path}.{key}" if path else key)


def _blank_answers(doc) -> list[str]:
    found: list[str] = []
    for _, text in _strings(doc):
        for answer in BLANK.findall(text):
            answer = _plain(answer)
            if len(answer.replace(" ", "")) >= MIN_TEXT_ANSWER and answer not in found:
                found.append(answer)
    return found


def _answer_text(value: dict):
    """answer 글. 선택형 번호(1부터)면 그 보기의 글 (2026-12-15 재평가: 다음 문항 풀이가 보기 정답을 보였다)."""
    answer, options = value.get("answer"), value.get("options")
    if isinstance(answer, int) and not isinstance(answer, bool) and isinstance(options, list) \
            and 1 <= answer <= len(options) and isinstance(options[answer - 1], str):
        return options[answer - 1]
    return answer


def _number_answers(value) -> list[str]:
    """숫자가 든 짧은 답 글 (단답 answer, 선택형 정답 보기). 숫자 없는 낱말 보기는 개념 설명에 나와도 되므로 뺀다."""
    found: list[str] = []
    if isinstance(value, dict):
        answer = _answer_text(value)
        if isinstance(answer, str) and re.search(r"\d", answer) and len(answer) <= MAX_NUMBER_ANSWER:
            squeezed = _squeeze(answer)
            if len(squeezed) >= MIN_NUMBER_ANSWER:
                found.append(squeezed)
        children = [item for key, item in value.items() if key != "teacher_sheet"]
    elif isinstance(value, list):
        children = value
    else:
        return found
    for child in children:
        found.extend(_number_answers(child))
    return list(dict.fromkeys(found))


def _places(where: list[str]) -> str:
    shown = ", ".join(where[:MAX_PLACES])
    return shown + (f" 외 {len(where) - MAX_PLACES}곳" if len(where) > MAX_PLACES else "")


def answer_leaks(doc: dict) -> list[str]:
    """입력 JSON 에서 학생용에 답이 보이는 자리. 없으면 빈 목록."""
    if not isinstance(doc, dict):
        return []
    doc = {key: value for key, value in doc.items() if key != "teacher_sheet"}
    visible = [(path, _plain(BLANK.sub(" ", text))) for path, text in _strings(doc)]   # 빈칸 속 글은 학생용에서 빈다
    squeezed = [(path, _squeeze(text)) for path, text in visible if not QUESTION_TEXT.search(path)]
    visible = [(path, text) for path, text in visible if not CHOICE_PATH.search(path)]
    squeezed = [(path, text) for path, text in squeezed if not CHOICE_PATH.search(path)]
    messages = []
    for answer in _blank_answers(doc):
        where = [path for path, text in visible if answer in text]
        if where:
            messages.append(f"학생용에 빈칸 답 '{answer}'이(가) 보임: {_places(where)}. "
                            "빈칸 낱말을 바꾸거나, 그 자리(제목·이름표·다른 문장)의 말을 답이 드러나지 않게 고친다")
    for answer in _number_answers(doc):
        where = [path for path, text in squeezed if answer in text]
        if where:
            messages.append(f"학생용에 문항 답 '{answer}'이(가) 보임: {_places(where)}. "
                            "개념 예시·단서·풀이 첫머리를 문항과 다른 수·식으로 바꾼다")
    return messages


def hwpx_text(path: Path) -> str:
    """hwpx 본문 글(문단 글과 수식 글)을 이어 붙인다."""
    with zipfile.ZipFile(path) as archive:
        names = sorted(name for name in archive.namelist() if re.fullmatch(r"Contents/section\d+\.xml", name))
        pieces = []
        for name in names:
            root = ElementTree.fromstring(archive.read(name))
            pieces.extend(node.text or "" for node in root.iter() if node.tag.endswith(HWPX_TEXT_TAGS))
    return "\n".join(pieces)


def hwpx_leaks(doc: dict, path: Path) -> list[str]:
    """만든 학생용 hwpx 의 글에 빈칸 답이나 숫자 답이 남았는지."""
    text = hwpx_text(path)
    plain, squeezed = _plain(text), _squeeze(text)
    allowed = [(p, _plain(BLANK.sub(" ", t))) for p, t in _strings(doc) if CHOICE_PATH.search(p) or QUESTION_TEXT.search(p)]
    leaks = []
    for answer in _blank_answers(doc):      # 보기에 나온 만큼은 빼고 센다
        extra = plain.count(answer) - sum(t.count(answer) for p, t in allowed if CHOICE_PATH.search(p))
        if extra > 0:
            leaks.append(f"학생용 파일에 빈칸 답 '{answer}'이(가) 남음 ({extra}곳)")
    for answer in _number_answers(doc):     # 보기·문항 글에 나온 만큼은 빼고 센다
        extra = squeezed.count(answer) - sum(_squeeze(t).count(answer) for _, t in allowed)
        if extra > 0:
            leaks.append(f"학생용 파일에 문항 답 '{answer}'이(가) 남음 ({extra}곳)")
    return leaks


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) not in (1, 2):
        sys.stderr.write("사용법: python check_worksheet_answers.py 입력.json [학생용.hwpx]\n")
        return 2
    try:
        doc = json.loads(Path(args[0]).read_text(encoding="utf-8-sig"))
        messages = answer_leaks(doc) + criteria_conflicts(doc) + (hwpx_leaks(doc, Path(args[1])) if len(args) == 2 else [])
    except (OSError, json.JSONDecodeError, zipfile.BadZipFile, ElementTree.ParseError) as error:
        sys.stderr.write(f"점검하지 못함: {error}\n")
        return 2
    for message in messages:
        print(f"- {message}")
    print("RESULT: FIX" if messages else "RESULT: PASS")
    return 1 if messages else 0


if __name__ == "__main__":
    raise SystemExit(main())

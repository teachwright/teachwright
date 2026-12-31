"""학습지 학생용에 답이 드러나는지 점검한다 (2026-12-15 품질 평가: 이름표·제목·예시로 답이 보이던 문제).

보는 답:
  - 글 속 빈칸 [[답]] 의 답. 학생용에서는 빈칸이 비지만, 같은 말이 제목·학습 목표·이름표·
    다른 문장·용어 풀이에 그대로 있으면 학생이 답을 보고 쓴다.
  - 숫자가 든 짧은 답 (문항·답 칸의 answer, 예: "x=3, y=6"). 개념 정리의 예시가 그 문항을 그대로 풀어 보여 주면 답이 보인다.
  - 한 글자 답(물, 빛)은 낱말로 홀로 쓰인 곳만 본다: "빛", "물 +", "물과". "물질", "빛에너지", "식물"은 답이 보인 것이 아니다.
O·X, 선택형 번호는 보지 않는다(어디에나 나오는 글이라 점검이 뜻이 없다).
교사용 정답이 채점 기준·해설과 맞는지(check_worksheet_criteria.py), 선택형 정답 번호가 맞는지(check_worksheet_choice.py)도 함께 본다.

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

from check_worksheet_choice import answer_problems
from check_worksheet_criteria import criteria_conflicts

BLANK = re.compile(r"\[\[(.+?)\]\]", re.S)
TAG = re.compile(r"\{\[[^\]\n]*\]\}|\{\[/\]\}")
# 학생용에 나오지 않는 교사용 칸 (정답·해설·채점·지도 메모·교사용 정답지)
TEACHER_KEYS = frozenset({"answer", "answer_text", "answers", "explain", "point", "model", "accept", "tip", "blank_notes",
                          "teacher_sheet", "teacher", "notes", "review", "curriculum", "standards"})
# 글이 아닌 값(디자인·크기·종류)
SKIP_KEYS = frozenset({"fmt", "bd", "theme", "page", "image", "images", "kind", "layout", "align", "design", "deco"})
# 한 글자 답 뒤에 붙어도 그 낱말로 보는 조사
PARTICLES = (r"(?:에서부터|으로부터|로부터|만으로|에서|으로|까지|부터|처럼|보다|마다|조차|뿐|만|에|로|과|와|이라|이나)(?:는|도|만|의|을|이)?"
             r"|이|가|은|는|을|를|의|도|나|이다|이며|이고|이란|이라고|입니다|인")
HANGUL_WORD = re.compile(r"[가-힣]")
MIN_NUMBER_ANSWER = 3    # 정리한 뒤 세 글자 이상인 숫자 답만 본다 ("x=3y=6", "12cm")
MAX_NUMBER_ANSWER = 40
MAX_PLACES = 3
# 보기(선택지)는 답 후보를 늘어놓는 자리라 답 낱말이 있어도 드러난 것으로 보지 않는다. 숫자 답은 문항 글(식)도 뺀다
CHOICE_PATH = re.compile(r"\.options\[\d+\]$|\.보기 items\[\d+\]$")          # 실습 단계와 자기 점검의 items는 학생이 읽는 글이라 본다
# 활동의 예상 시간은 교사용에만 나온다
TEACHER_PATH = re.compile(r"^activities\[\d+\]\.time$")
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
            name = "보기 items" if key == "items" and value.get("kind") == "choices" else key
            place = f"{path}.{name}" if path else name
            if not TEACHER_PATH.search(place):
                yield from _strings(item, place)


def _count(answer: str, text: str) -> int:
    """글에 답이 나온 횟수. 한글 한 글자 답은 낱말로 홀로 쓰인 곳만 센다 ("할 수 있다"의 수는 뺀다)."""
    if len(answer) != 1:
        return text.count(answer)
    alone = rf"(?<![가-힣A-Za-z0-9]){answer}(?:{PARTICLES})?(?![가-힣A-Za-z0-9])(?! (?:있|없|밖))"
    return len(re.findall(alone, text))


def _blank_answers(doc) -> list[str]:
    found: list[str] = []
    for _, text in _strings(doc):
        for answer in BLANK.findall(text):
            answer = _plain(answer)
            if (len(answer) > 1 or HANGUL_WORD.fullmatch(answer)) and answer not in found:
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
        where = [path for path, text in visible if _count(answer, text)]
        if where:
            messages.append(f"학생용에 빈칸 답 '{answer}'이(가) 보임: {_places(where)}. "
                            "빈칸 낱말을 바꾸거나, 그 자리(제목·이름표·다른 문장)의 말을 답이 드러나지 않게 고친다")
    for answer in _number_answers(doc):
        where = [path for path, text in squeezed if answer in text]
        if where:
            messages.append(f"학생용에 문항 답 '{answer}'이(가) 보임: {_places(where)}. "
                            "개념 예시·단서·풀이 첫머리를 문항과 다른 수·식으로 바꾼다")
    return messages


def label_hints(value) -> list[str]:
    """같은 줄의 이름표가 빈칸 답의 일부인 곳("빛" 줄의 [[빛에너지]]). 답을 다 보인 것은 아니라 막지 않고 알린다."""
    if isinstance(value, list):
        return [hint for item in value for hint in label_hints(item)]
    if not isinstance(value, dict):
        return []
    label, hints = value.get("label"), []
    if isinstance(label, str) and _plain(label):
        answers = [_plain(answer) for key, item in value.items() if key != "label" for _, text in _strings(item, key) for answer in BLANK.findall(text)]
        hints = [f"이름표 '{_plain(label)}'이(가) 같은 줄 빈칸 답 '{answer}'의 일부라 답을 짐작하게 함. 이름표나 빈칸 낱말을 바꾼다"
                 for answer in dict.fromkeys(answers) if _plain(label) in answer and _plain(label) != answer]
    return hints + [hint for key, item in value.items() if key not in TEACHER_KEYS for hint in label_hints(item)]


ALLOW_FLAG = "--allow-visible-answers"


def student_gate(doc: dict, allowed: bool, target: Path) -> list[str]:
    """학생용을 만들기 전 점검. 답이 보이면 만들지 않는다(ValueError). 경고만 했더니 AI가 지나치고 답이 보이는
    학습지를 낸 일이 있다 (Codex 호환 시험 문제 12, 2026-12-15). 일부러 둔 것(allowed)이면 교사에게 알릴 말을 돌려준다."""
    leaks = answer_leaks(doc)
    hints = [f"확인 필요: {hint}" for hint in label_hints(doc)]
    if not leaks:
        return hints
    if allowed:
        return [f"확인 필요: {leak}" for leak in leaks] + ["교사에게 꼭 알리세요: 위 자리에는 답이 보입니다. 답변의 확인 필요 목록에 그대로 적어 주세요"] + hints
    lines = [f"학생용에 답이 보여 파일을 만들지 않았습니다 ({len(leaks)}개)", *(f"- {leak}" for leak in leaks), *hints,
             "줄을 지울 때는 그 줄을 가리키는 앞 문장(\"다음과 같다\")도 함께 고치세요",
             "위 자리를 모두 고친 뒤 학생용과 교사용을 다시 만드세요. 교사가 일부러 보이게 해 달라고 했을 때만 "
             f"{ALLOW_FLAG}를 붙이고, 답이 보이는 자리를 교사에게 알리세요"]
    if target.exists():
        lines.append(f"옛 파일이 그대로 남아 있습니다: {target.name}. 고치기 전 파일이니 학생에게 주지 않게 하세요")
    raise ValueError("\n".join(lines))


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
        extra = _count(answer, plain) - sum(_count(answer, t) for p, t in allowed if CHOICE_PATH.search(p))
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
        messages = answer_leaks(doc) + answer_problems(doc) + criteria_conflicts(doc) + (hwpx_leaks(doc, Path(args[1])) if len(args) == 2 else [])
    except (OSError, json.JSONDecodeError, zipfile.BadZipFile, ElementTree.ParseError) as error:
        sys.stderr.write(f"점검하지 못함: {error}\n")
        return 2
    for message in messages + [f"(확인) {hint}" for hint in label_hints(doc)]:
        print(f"- {message}")
    print("RESULT: FIX" if messages else "RESULT: PASS")
    return 1 if messages else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):      # 윈도 기본 출력(cp949)이면 도구가 한글 알림을 읽지 못한다
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    raise SystemExit(main())

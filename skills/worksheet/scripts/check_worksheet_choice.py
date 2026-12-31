"""선택형 정답 번호가 보기·해설과 맞는지 본다. 틀리면 학습지를 만들지 않는다.

정답이 ② 엽록체인 문항에 AI가 0부터 세어 "answer": 1을 적었고, 교사용 정답지에 "① 핵"이 아무 알림 없이 나왔다
(Codex 호환 시험 문제 30, 2026-12-16). 교사가 정답지를 믿고 채점하므로 알리지 않고 막는다. 경고만 하면 AI가 지나친다(문제 12).
막는 것:
  - 선택형 answer가 1부터 보기 수까지의 번호가 아님 (0, 보기 수를 넘는 수, "②"나 보기의 글)
  - 해설이 다른 번호를 정답이라고 함("정답은 ②"), 또는 정답 보기의 말은 없이 다른 보기 하나의 말만 함. answer_text가 번호와 맞으면 알리기만 한다
  - answer_text(정답 보기의 글)가 그 번호의 보기와 다름 (Gemini 웹 시험지에 문항 번호가 정답으로 적혔다: 문제 35). 없으면 막지 않는다
  - O·X의 answer가 O나 X가 아님, 보기 상자(choices)의 answer가 낱말이 아니라 번호임
답이 빠진 문항은 막지 않는다(make_worksheet.py 가 "주의"로 알린다). 문제를 푸는 것은 아니니 검산은 references/answer-review.md 대로 따로 한다.
쓰는 법: answer_problems(doc) -> 고칠 곳, answer_gate(doc) -> 있으면 ValueError, answer_lines(doc) -> 되돌려 줄 정답, empty_leads(doc), answer_notes(doc) -> 알릴 말
"""

from __future__ import annotations

import math
import re
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if not (SCRIPT_DIR / "choice_text.py").exists():        # 저장소에서는 shared/scripts 에 있고, 나눠 주는 스킬에는 함께 들어간다
    sys.path.insert(0, str(SCRIPT_DIR.parents[2] / "shared" / "scripts"))

from choice_text import find_choice  # noqa: E402
from check_worksheet_criteria import CIRCLED, _join, _normal, _stated_conflict  # noqa: E402

RULE = "answer는 첫 보기가 1인 번호다(0부터 세지 않음)"
LABELS = re.compile(r"[ㄱ-ㅎ㉠-㉻()가나다라마A-Ea-e,·\s]+")      # 기호뿐인 보기(ㄱ, ㄴ / (가))는 해설 어디에나 나온다
PARTICLE = r"(?=[은는이가을를의에와과로도])"              # 한 글자 보기(핵, 물)는 조사가 바로 붙은 때만 센다
CAN = re.compile(r"수(?:가|는|도|를)?\s*(?=있|없)")       # "알 수 있다"의 수는 보기 "수"가 아니다
LEAD = re.compile(r"(?:다음|아래)(?:과|와)\s*같(?:다|습니다|아요|이\s*나타낼 수 있다)\s*[.:]?\s*$")
DOUBT = re.compile(r"\s*\[확인\s*필요\]\s*$")               # 검토에서 모르겠다고 넘긴 답에 붙는다 (apply_answer_review.py). 견줄 때만 뗀다
QUOTE_MAX = 30


def _pattern(option: str) -> re.Pattern | None:
    """보기의 글을 해설에서 찾는 틀. 견줄 수 없는 보기(기호, 한 글자 수·로마자)는 None."""
    text = _normal(option).strip()
    if not text or LABELS.fullmatch(text) or (len(text) == 1 and not re.match("[가-힣]", text)):
        return None
    body = r"\s*".join(re.escape(letter) for letter in re.sub(r"\s", "", text))
    if len(text) == 1:
        return re.compile(rf"(?<![가-힣A-Za-z0-9]){body}{PARTICLE}")
    return re.compile(rf"(?<![A-Za-z0-9])(?<![0-9]\.){body}(?![A-Za-z0-9]|\.[0-9])")


def _says_answer(option: str, explain: str) -> bool:
    """해설에 정답 보기의 글이나 그 수가 나오는가. 막지 않는 쪽으로 넉넉하게 본다."""
    option, explain = (re.sub(r"\s", "", _normal(text)).lower() for text in (option, explain))
    option = option.rstrip(".?!。")
    number = re.search(r"-?\d+(?:\.\d+)?(?:/\d+)?", option)
    return option in explain or bool(number and re.search(rf"(?<![\d.]){re.escape(number[0])}(?![\d]|\.\d)", explain))


def _shown(option: str) -> list[str]:
    """학생에게 보이는 대로의 보기. 집합 기호와 띄어쓰기를 묻는 문항이 있어 꾸밈 표시만 벗기고 빈칸은 수만 같게 본다."""
    return re.sub(r"\{\{(.*?)\}\}(?!\})", r"\1", str(option)).replace("**", "").split()


def _only_other(options: list[str], answer: int, explain: str) -> int | None:
    """정답 보기의 말은 없고 다른 보기 하나의 말만 있으면 그 번호(1부터)."""
    if LABELS.fullmatch(options[answer - 1]) or _says_answer(options[answer - 1], explain):
        return None
    rest, found = CAN.sub(" ", _normal(explain)), []
    for number, option in sorted(enumerate(options, 1), key=lambda pair: -len(pair[1])):      # 긴 보기부터 지워 겹침을 막는다
        pattern = _pattern(option)
        if pattern and pattern.search(rest):
            found.append(number)
            rest = pattern.sub("\n", rest)
    return found[0] if len(found) == 1 else None


def _named(options: list[str], number: int) -> str:
    return f"{CIRCLED[number - 1]} {options[number - 1]}"


def _choice_problem(item: dict) -> str | None:
    options, answer = [str(option) for option in item["options"]][:len(CIRCLED)], item["answer"]
    whole = isinstance(answer, (int, float)) and not isinstance(answer, bool) and math.isfinite(answer) and answer == int(answer)
    if not whole or not 1 <= answer <= len(options):
        return (f"정답이 보기의 번호가 아님: answer {answer!r}. 보기가 {len(options)}개이니 1~{len(options)} 가운데 하나를 숫자로 적는다. {RULE}. "
                "답이 둘이면 하나만 맞게 보기를 고치거나 단답형으로 바꾼다")
    twins = [number for number, option in enumerate(options, 1) if _shown(option) == _shown(options[int(answer) - 1])]
    if len(twins) > 1:
        return f"정답과 같은 보기가 둘 이상임: {', '.join(_named(options, number) for number in twins)}. 하나만 맞게 다른 보기를 고친다"
    answer, explain, given = int(answer), _join(item.get("explain")), DOUBT.sub("", str(item.get("answer_text") or "")).strip()
    same, head = find_choice(options, given) if given else ([answer], 0)
    if answer not in same or (head and head != answer):
        return (f"정답 번호와 정답 보기의 글이 다름: answer {answer}은 {_named(options, answer)}인데 answer_text는 \"{given[:QUOTE_MAX]}\". {RULE}. "
                "문제를 다시 풀어 틀린 쪽을 고치고, answer_text는 보기의 글을 그대로 적는다")
    return None if given else _explain_conflict(options, answer, explain)


def _explain_conflict(options: list[str], answer: int, explain: str) -> str | None:
    """해설이 다른 보기를 정답으로 말하는 듯하면 고칠 말. 정답의 글이 번호와 맞으면 막지 않고 알리기만 한다 (2026-12-17 검토)."""
    stated = _stated_conflict({"options": options, "answer": answer}, explain)
    other = None if stated else _only_other(options, answer, explain)
    if not stated and not other:
        return None
    told = f"해설은 정답이 {stated}이라고 함" if stated else f"해설에는 {_named(options, other)}의 말만 나옴"
    return (f"정답 번호와 해설이 다름: answer {answer}은 {_named(options, answer)}인데 {told}. {RULE}. 문제를 다시 풀어 틀린 쪽을 고친다. "
            "번호가 맞으면 해설에 정답 보기의 글을 그대로 넣어 왜 정답인지 적는다")


def _filled(value) -> bool:
    return value is not None and value != "" and value != []


def _item_problem(item: dict) -> str | None:
    answer = item.get("answer")
    if not _filled(answer):
        return None
    if isinstance(item.get("options"), list) and item["options"]:
        return _choice_problem(item)
    if item.get("kind") == "O·X" and DOUBT.sub("", str(answer)).strip().upper() not in ("O", "X"):
        return f"O·X 문항의 정답이 O나 X가 아님: answer {answer!r}. 영어 대문자 \"O\"나 \"X\"로 적는다"
    if item.get("kind") == "choices" and isinstance(item.get("items"), list):
        given = answer if isinstance(answer, list) else [answer]
        numbers = [one for one in given if isinstance(one, (int, float)) and one not in item["items"]]
        if numbers:
            return f"보기 상자의 정답이 번호임: answer {numbers[0]!r}. 번호가 아니라 items에 있는 낱말을 그대로 적는다"
    return None


def _item_note(item: dict) -> str | None:
    """정답의 글이 번호와 맞는데 해설은 다른 보기를 말하는 문항."""
    options, answer = item.get("options"), item.get("answer")
    if not isinstance(options, list) or not options or not item.get("answer_text") or not _filled(answer) or _choice_problem(item):
        return None
    return _explain_conflict([str(option) for option in options][:len(CIRCLED)], int(answer), _join(item.get("explain")))


def answer_notes(doc) -> list[str]:
    """막지 않고 알리기만 할, 해설이 정답과 어긋나 보이는 자리."""
    return answer_problems(doc, look=_item_note)


def answer_problems(doc, path: str = "", look=_item_problem) -> list[str]:
    """입력 JSON 전체에서 정답 번호가 틀린 자리. 없으면 빈 목록."""
    if isinstance(doc, list):
        return [problem for index, value in enumerate(doc, 1) for problem in answer_problems(value, f"{path}[{index}]", look)]
    if not isinstance(doc, dict):
        return []
    found = look(doc)
    text = _join(doc.get("text"))
    quote = f" \"{text[:QUOTE_MAX]}{'…' if len(text) > QUOTE_MAX else ''}\"" if text else ""
    problems = [f"{path or '입력'}{quote}: {found}"] if found else []
    return problems + [problem for key, value in doc.items() if key != "teacher_sheet"
                       for problem in answer_problems(value, f"{path}.{key}" if path else key, look)]


def answer_gate(doc) -> None:
    """정답 번호가 틀렸으면 학생용·교사용 모두 만들지 않는다. 두 파일이 같은 입력에서 나오므로 먼저 만드는 학생용에서 걸러야 한다."""
    problems = answer_problems(doc)
    if problems:
        raise ValueError("\n".join([f"정답이 잘못 적혀 파일을 만들지 않았습니다 ({len(problems)}개)", *(f"- {problem}" for problem in problems),
                                    "고친 뒤 학생용과 교사용을 다시 만드세요"]))


def answer_lines(doc) -> list[str]:
    """선택형 정답을 보기의 글과 함께 되돌린다. 교사용을 만든 뒤 AI가 다시 풀어 견준다."""
    if isinstance(doc, list):
        return [line for value in doc for line in answer_lines(value)]
    if not isinstance(doc, dict):
        return []
    options, answer, own = doc.get("options"), doc.get("answer"), []
    if isinstance(options, list) and options and isinstance(answer, (int, float)) and not _choice_problem({**doc, "explain": ""}):
        text = _join(doc.get("text"))
        own = [f"\"{text[:QUOTE_MAX]}{'…' if len(text) > QUOTE_MAX else ''}\" {_named([str(option) for option in options], int(answer))}"]
    return own + [line for value in doc.values() for line in answer_lines(value)]


def _listed(value) -> list:
    return value if isinstance(value, list) else []


def empty_leads(doc) -> list[str]:
    """"다음과 같다."로 끝나고 뒤가 빈 글. 답이 보인다는 알림에 뒤 줄만 지우면 이렇게 남는다 (문제 31). 막지 않고 알린다."""
    if not isinstance(doc, dict):
        return []
    last = []
    for number, topic in enumerate(_listed(doc.get("topics")), 1):
        rows = topic.get("rows") if isinstance(topic, dict) else None
        lines = rows[-1].get("lines") if isinstance(rows, list) and rows and isinstance(rows[-1], dict) else None
        last.append((f"주제 {number}", lines[-1] if isinstance(lines, list) and lines else lines))
    for number, activity in enumerate(_listed(doc.get("activities")), 1):
        parts = activity.get("parts") if isinstance(activity, dict) else None
        last.append((f"활동 {number}", parts[-1].get("text") if isinstance(parts, list) and parts and isinstance(parts[-1], dict) else None))
    return [f"{where}의 마지막 글이 \"{text.strip()[-QUOTE_MAX:]}\"로 끝나고 뒤에 아무것도 없음. 뒤에 올 내용(답은 빈칸으로)을 넣거나 이 문장을 지운다"
            for where, text in last if isinstance(text, str) and LEAD.search(text)]

"""정답을 해설과 따로 계산해 견주는 검산. 표준 라이브러리만 쓴다. 쓰는 때와 쓰는 법은 references/verify.md.

두 쪽에서 쓴다.
- make_exam.py --verify 검산.py: run_checker가 검산 파일을 따로 돌리고, 끝내기 번호가 0이 아니면 멈춘다.
- 검산.py: 문항마다 함수를 쓰고 sys.exit(check(MODELS, CONCEPTS))로 끝낸다. 본보기는 references/verify_example.py.

검산 함수에는 문제지에 찍히는 자료와 facts만 건넨다. answer와 verdicts를 볼 수 있으면 해설을 베껴 견주게 된다.
"""

from __future__ import annotations

import copy
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable
from fractions import Fraction
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if not (SCRIPT_DIR / "fill_exam.py").exists():
    sys.path.insert(0, str(SCRIPT_DIR.parents[2] / "shared" / "scripts"))

from fill_exam_checks import LABEL_SET, STATEMENT, _parts, is_statement_set  # noqa: E402
from fill_exam_order import _choice_plain  # noqa: E402
from fill_exam_parse import CIRCLED, WRITTEN  # noqa: E402
from fill_exam_spec import PASSAGE, VERDICT  # noqa: E402
from make_hwpx_text import real_newlines  # noqa: E402

TIME_LIMIT = 60                         # 초
MAX_WRITTEN = 50_000_000                # 검산이 찍을 수 있는 바이트 수. 끝없이 찍으면 디스크가 찬다
HEAD_SHOWN, TAIL_SHOWN = 4_000, 12_000  # 출력이 길면 보여 주는 앞과 뒤의 글자 수. 오류의 까닭은 끝에 있다
KEPT_ENV = ("SYSTEMROOT", "WINDIR", "TEMP", "TMP", "TMPDIR", "LANG", "LC_ALL", "LD_LIBRARY_PATH")          # 열쇠나 토큰이 든 환경 변수는 넘기지 않는다
SUMMARY = "검산한 문항 {}개, 틀린 것 {}개"
SUMMARY_LINE = re.compile(r"^검산한 문항 (\d+)개, 틀린 것 (\d+)개$", re.M)
CONTROL = re.compile(r"\x1b\[[0-9;]*[A-Za-z]|[\x00-\x08\x0b-\x1f\x7f]")
SEEN = ("type", "stem", "box", "dialogue", "bogi", "table", "graph", "figure", "panel", "scene", "head", "rows", "choices", "facts")
HIDDEN = ("answer", "verdicts")
# 문두에서 마지막에 나온 말이 묻는 쪽이다. "잘못 놓은 전류계를 고친 회로에 대한 설명으로 옳은 것"은 옳은 것을 묻는다
# "바르게 고른"은 고르는 방법이라 보지 않는다
ASKS_WRONG = re.compile(r"(?:옳|맞|적절하|알맞|바르|타당하)지\s*(?:않|못)|틀린|잘못|거짓|(?:사실|것)이\s*아닌|옳다고\s*[가-힣]+\s*수\s*없")
ASKS_RIGHT = re.compile(r"옳은|맞는|적절한|알맞은|바른|타당한|옳게\s*(?:말|설명|해석|추론)")
UNCLEAR = re.compile(r"해당하지\s*않")          # 보기의 맞음이 "해당함"인지 "해당하지 않음"인지 알 수 없다
ASIDE = re.compile(r"\([^()]*\)|\[[^\[\]]*\]")
# 수 하나와 단위만 읽는다. 모르는 꼴은 짐작하지 않고 거절한다
SIZE = r"(?:\d+\s+\d+/\d+|\d+/\d+|(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?)"
UNIT = (r"(?:mmHg|pp[mb]|[kM]?eV|cc|ha|dL|[kM]?Ω|[㎀-㏟]|[mcknμµMG]?m|[mk]?g|t|[mk]?L|m?s|min|h|[mk]?A|[mk]?V|[kM]?Wh?|N|k?J|k?cal|[hk]?Pa|atm|[kM]?Hz|K|C|F|m?mol|M|dB|cd|lx|won)(?:[²³]|⁻[¹²³])?(?![A-Za-z²³⁻¹])")
NUMBER = re.compile(rf"(?P<lead>[가-힣\s]*)(?P<sign>[-+]?)\s*(?:\{{\{{\s*(?P<inner>[-+]?)(?P<formula>{SIZE})\s*\}}\}}|(?P<plain>{SIZE}))(?P<tail>(?:\s*(?:{UNIT}|[가-힣]++|%p|[%‰℃℉°′″/·.()]))*)\s*")
MINUS_WORD = re.compile(r"영하|기원전|마이너스|음수|루트|제곱근|로그|빼기|절댓값")
SCALED = re.compile(r"^\s*[십백천만억조]|수[십백천만]|이상|이하|초과|미만|제곱(?!미터|센티|킬로|밀리)")          # "5만 명"은 5가 아니다


class VerifyFailed(RuntimeError):
    """검산이 통과하지 못함. 글은 그대로 보여 준다."""


# ---------------------------------------------------------------- 검산 파일 돌리기 (make_exam.py)

def checker_path(checker: Path, source: Path) -> Path:
    """지시 파일과 같은 폴더나 그 아래의 .py만. 링크는 따라가 본 자리로 본다."""
    found, folder = checker.resolve(), source.resolve().parent
    if not found.is_relative_to(folder):
        raise VerifyFailed(f"검산 파일은 지시 파일과 같은 폴더나 그 아래에 있어야 합니다: {checker.name}")
    if found.suffix.lower() != ".py" or ":" in found.name:
        raise VerifyFailed(f"검산 파일은 .py여야 합니다: {checker.name}")
    if not found.is_file():
        raise VerifyFailed(f"검산 파일이 없습니다: {checker.name}")
    return found


def _stop_group(process: subprocess.Popen) -> None:
    """검산이 띄운 프로그램을 멈춘다. 윈도에서는 검산이 아직 돌 때, 이어져 있는 프로그램까지만 멈출 수 있다."""
    if os.name != "nt":
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):          # 남은 프로그램이 없음
            pass
    elif process.poll() is None:
        tool = Path(os.environ.get("SYSTEMROOT", r"C:\Windows")) / "System32" / "taskkill.exe"
        try:
            subprocess.run([str(tool), "/T", "/F", "/PID", str(process.pid)], stdin=subprocess.DEVNULL, capture_output=True, check=False, timeout=10)
        except (OSError, subprocess.TimeoutExpired):          # 아래에서 검산만이라도 멈춘다
            pass
    if process.poll() is None:
        process.kill()
    process.wait()


def _wait(process: subprocess.Popen, output) -> str:
    """끝날 때까지 기다린다. 멈추어야 하면 그 까닭을 돌려준다."""
    end = time.monotonic() + TIME_LIMIT
    while True:
        try:
            process.wait(timeout=0.1)
            return ""
        except subprocess.TimeoutExpired:
            if os.fstat(output.fileno()).st_size > MAX_WRITTEN:
                return "검산이 글을 너무 많이 찍어 멈췄습니다"
            if time.monotonic() > end:
                return f"검산이 {TIME_LIMIT}초 안에 끝나지 않아 멈췄습니다"


def _shown(said: str) -> str:
    """검산이 찍은 글. 도구의 말과 섞이지 않게 줄마다 표시를 붙인다."""
    if len(said) > HEAD_SHOWN + TAIL_SHOWN:
        said = f"{said[:HEAD_SHOWN]}\n(가운데 줄임)\n{said[-TAIL_SHOWN:]}"
    return "\n".join(f"  | {line}" for line in said.splitlines())


def _unchanged(source: Path, before: bytes) -> bool:
    try:
        return source.read_bytes() == before
    except FileNotFoundError:
        return False


def run_checker(checker: Path, source: Path) -> str:
    """검산 파일을 지금 쓰는 파이썬으로 돌려 출력을 돌려준다. 끝내기 번호가 0이 아니거나 견준 결과가 없으면 VerifyFailed."""
    path, before = checker_path(checker, source), source.read_bytes()
    env = {key: os.environ[key] for key in KEPT_ENV if key in os.environ}
    env |= {"PYTHONPATH": str(SCRIPT_DIR), "PYTHONUTF8": "1", "PYTHONSAFEPATH": "1", "PYTHONNOUSERSITE": "1", "PYTHONDONTWRITEBYTECODE": "1"}
    with tempfile.TemporaryFile() as output:          # 관(pipe)으로 받으면 검산이 띄운 프로그램이 남았을 때 끝나지 않는다
        process = subprocess.Popen([sys.executable, str(path), str(source)], cwd=source.parent, env=env, stdin=subprocess.DEVNULL,
                                   stdout=output, stderr=subprocess.STDOUT, start_new_session=os.name != "nt")
        try:
            stopped = _wait(process, output)
        finally:
            _stop_group(process)
        output.seek(0)
        said = CONTROL.sub("", output.read(MAX_WRITTEN).decode("utf-8", "replace").replace("\r\n", "\n")).strip()
    results = [(int(done), int(wrong)) for done, wrong in SUMMARY_LINE.findall(said)]
    if stopped:
        raise VerifyFailed(f"{stopped}: {path.name}\n{_shown(said)}")
    if not _unchanged(source, before):
        raise VerifyFailed("검산하는 동안 지시 파일이 바뀌었습니다. 검산 파일은 지시 파일을 고치지 않아야 합니다")
    if process.returncode or any(wrong for _, wrong in results):          # sys.exit를 빠뜨리면 틀려도 끝내기 번호가 0이다
        raise VerifyFailed(f"검산을 통과하지 못했습니다: {path.name} (끝내기 번호 {process.returncode})\n{_shown(said)}")
    if not any(done for done, _ in results):
        raise VerifyFailed(f"견준 결과가 없습니다: {path.name}. 끝에 sys.exit(check(MODELS, CONCEPTS))가 있는지 봐 주세요\n{_shown(said)}")
    return _shown(said)


# ---------------------------------------------------------------- 자료 읽기 (검산.py)

def num(value: object) -> Fraction:
    """글이나 수에 든 수 하나를 분수로. "1,200원", "{{2/3}}", "시속 30 km", "-3 ℃"를 읽는다.
    식, 거듭제곱, "5만", "영하 5", 모르는 단위는 틀린 수로 읽지 않게 ValueError로 거절한다. 그때는 함수에서 직접 읽는다."""
    if isinstance(value, bool) or not isinstance(value, (str, int, float, Fraction)):
        raise ValueError(f"수로 읽을 수 없음: {value!r}")
    try:
        if not isinstance(value, str):
            return Fraction(str(value))
        text = re.sub(r"\s+over\s+", "/", re.sub("[\u2212\u2013\uff0d]", "-", " ".join(value.split())))
        found = NUMBER.fullmatch(text)
        if not found or MINUS_WORD.search(found["lead"]) or SCALED.search(found["tail"]) or found["sign"] and found["inner"]:
            raise ValueError
        whole, _, part = (found["formula"] or found["plain"]).replace(",", "").rpartition(" ")
        size = Fraction(part) + (Fraction(whole.strip()) if whole.strip() else 0)
        return -size if "-" in (found["sign"], found["inner"]) else size
    except (ValueError, ZeroDivisionError):
        raise ValueError(f"수 하나로 읽을 수 없음: {value!r}") from None


def graph_values(graph: dict) -> dict:
    """graph 칸의 값. 막대와 꺾은선은 {계열: {항목: 수}}, points로 적은 그래프는 {계열: [(가로, 세로)]}. 이름 없는 계열은 ""."""
    return {str(one.get("name") or "").strip(): [(num(x), num(y)) for x, y in one["points"]] if "points" in one else
            {str(item).strip(): num(value) for item, value in zip(graph["x"]["items"], one["values"], strict=True)} for one in graph["series"]}


def table_values(table: dict) -> dict[str, dict[str, str]]:
    """table 칸의 글. {줄 이름(첫 칸): {칸 이름: 글}}. 수는 num으로 읽는다. 식은 {{ }}째로 남겨 num이 알아보게 한다."""
    head, *rows = [[str(cell).replace("**", "").strip() for cell in row] for row in (table["head"], *table["rows"])]
    head, rows = [_choice_plain(cell).strip() for cell in head], [[_choice_plain(row[0]).strip(), *row[1:]] for row in rows]
    names = [row[0] for row in rows]
    if len(set(names)) < len(names) or len(set(head[1:])) < len(head[1:]):
        raise ValueError("표에 같은 이름이 두 번 있어 이름으로 읽을 수 없음. item['table']을 직접 읽어 주세요")
    return {row[0]: dict(zip(head[1:], row[1:], strict=True)) for row in rows}


# ---------------------------------------------------------------- 견주기 (검산.py)

def _is_statements(item: dict) -> bool:
    """ㄱㄴㄷ이나 (가)(나), 갑·을을 묶어 고르는 문항인가. 표지를 하나씩만 고르거나 차례를 고르면("A, B, C", "A, C, B") 보통 선지다."""
    choices = [str(choice) for choice in item.get("choices") or []]
    if "verdicts" in item:
        return isinstance(item["verdicts"], dict) or is_statement_set(choices)
    joined = all(LABEL_SET.fullmatch(choice) for choice in choices) and any(len(_parts(choice)) > 1 for choice in choices)
    return is_statement_set(choices) or joined and len({frozenset(_parts(choice)) for choice in choices}) == len(choices)


def _labels(item: dict) -> list:
    if not _is_statements(item):
        return list(range(1, len(item.get("choices") or item.get("rows") or []) + 1))
    if item.get("bogi") and is_statement_set(item["choices"]):
        return list("ㄱㄴㄷㄹㅁㅂㅅ"[:len(item["bogi"])])
    told = item["verdicts"] if isinstance(item.get("verdicts"), dict) else {}
    return sorted({part for choice in item["choices"] for part in _parts(choice)} | set(told))


def _marked(label: object) -> str:
    return CIRCLED[label - 1] if isinstance(label, int) else str(label)


def _calculated(model: Callable, item: dict) -> dict:
    """검산 함수가 계산한 참거짓. 목록이면 선지 차례이고, None은 개념으로 정할 자리다."""
    try:
        found = model(copy.deepcopy({key: item[key] for key in SEEN if key in item}))
    except Exception as error:          # 검산 함수가 무엇으로 멈추든 그 문항의 까닭으로 알리고 다음 문항을 본다
        hint = ""
        if isinstance(error, KeyError):
            hint = ". 검산 함수는 답과 판정을 볼 수 없습니다. 문제지에 찍히는 자료와 facts만 읽습니다" if error.args[0] in HIDDEN else ". 그런 이름이 없습니다. 자료에 적힌 이름 그대로 적었는지 봐 주세요"
        raise ValueError(f"계산하지 못함: {type(error).__name__} {error}{hint}") from None
    if isinstance(found, list) and _is_statements(item) and not item.get("bogi"):
        raise ValueError('차례가 정해지지 않은 문항이라 목록으로 돌려주면 뒤바뀔 수 있음. {"갑": True, "을": False}처럼 이름을 적어 주세요')
    if isinstance(found, list):
        if len(found) != len(_labels(item)):
            raise ValueError(f"계산한 개수가 {len(found)}개인데 선지나 보기는 {len(_labels(item))}개임")
        found = {label: one for label, one in zip(_labels(item), found) if one is not None}
    if not isinstance(found, dict):
        raise ValueError("검산 함수는 보기마다 {\"ㄱ\": True, …}나 선지 차례의 [False, True, …]를 돌려주어야 함")
    if not found:
        raise ValueError("계산한 것이 없음. 모두 개념으로 정해지는 문항은 검산하지 않습니다")
    return found


def _concepts(given: object) -> dict:
    if not isinstance(given, dict) or not all(isinstance(one, tuple) and len(one) == 2 and str(one[1]).strip() for one in given.values()):
        raise ValueError('개념 판정은 {"ㄷ": (True, "까닭")}처럼 까닭과 함께 적어 주세요')
    return given


def _together(calculated: dict, concepts: dict, labels: list) -> dict:
    """계산한 것과 개념으로 정한 것을 모은다. 빠지거나 겹치면 까닭을 알린다."""
    if both := set(calculated) & set(concepts):
        raise ValueError(f"{', '.join(map(_marked, both))}를 계산과 개념 판정에 두 번 적음")
    truth = calculated | concepts
    if extra := [one for one in truth if one not in labels]:
        raise ValueError(f"문항에 없는 보기나 선지: {', '.join(map(str, extra))}")
    if missing := [one for one in labels if one not in truth]:
        raise ValueError(f"판정이 빠진 보기나 선지: {', '.join(map(_marked, missing))}")
    if wrong := [one for one, value in truth.items() if not isinstance(value, bool)]:
        raise ValueError(f"{', '.join(map(_marked, wrong))}의 판정은 True나 False여야 함")
    return truth


def _written(item: dict) -> dict:
    """verdicts에 적힌 참거짓. 선지마다 적은 것은 정답이면 참이다."""
    verdicts = item.get("verdicts")
    if isinstance(verdicts, dict):
        found = {label: STATEMENT.fullmatch(str(text)) for label, text in verdicts.items()}
        return {label: one[1] == "맞음" for label, one in found.items() if one}
    found = [VERDICT.fullmatch(str(text)) for text in verdicts or []]
    return {at: one[1] == "정답" for at, one in enumerate(found, 1) if one}


def _differences(item: dict, truth: dict) -> list[str]:
    """계산한 것이 verdicts, answer와 다른 곳."""
    written = _written(item)
    wrong = [f"{_marked(label)}: 계산 {_said(value, label)}, verdicts {_said(written[label], label)}" for label, value in truth.items()
             if label in written and written[label] != value]
    if _is_statements(item):
        sides = [{label for label, value in truth.items() if value == side} for side in (True, False)]
        found = [[at for at, choice in enumerate(item["choices"], 1) if set(_parts(choice)) == side] for side in sides]
        if UNCLEAR.search(str(item["stem"])) and all(found):
            return [*wrong, '문두가 묻는 쪽을 알 수 없음. "옳은 것"이나 "옳지 않은 것"으로 묻게 문두를 고쳐 주세요']
        asked = _asks_wrong(str(item["stem"])) if not UNCLEAR.search(str(item["stem"])) else not found[0]
        right, why = found[asked], f"문두가 묻는 것은 {', '.join(sorted(sides[asked])) or '없음'}"
    else:
        right = [label for label, value in truth.items() if value]
        why = "선지마다 맞는 말인지가 아니라 그 선지가 정답인지를 돌려주었는지 봐 주세요"
    if len(right) != 1:
        wrong.append(f"계산하면 정답인 선지가 {len(right)}개임 ({', '.join(map(_marked, right)) or '없음'}). {why}")
    elif right[0] != item.get("answer"):
        wrong.append(f"계산한 정답은 {right[0]}번인데 answer는 {item.get('answer')}번임")
    return wrong


def _asks_wrong(stem: str) -> bool:
    """<보기>에서 틀린 것을 묻는 문두인가."""
    stem = ASIDE.sub(" ", stem)          # "(단, …)"에 나온 말은 묻는 말이 아니다
    last = [max((one.start() for one in asks.finditer(stem)), default=-1) for asks in (ASKS_WRONG, ASKS_RIGHT)]
    return last[0] > last[1]


def _said(value: bool, label: object) -> str:
    return ("정답" if value else "오답") if isinstance(label, int) else ("맞음" if value else "틀림")


def _choice_at(item: dict) -> str:
    """도구가 선지를 옮기면 시험지의 번호와 다르므로 선지 글을 함께 보인다."""
    choices = item.get("choices") or [" - ".join(map(str, row)) for row in item["rows"]]
    return f"{item['answer']}번 선지 \"{_choice_plain(str(choices[item['answer'] - 1])).strip()}\""


def _check_item(number: int, item: dict, model: Callable, given: object) -> bool:
    """문항 하나를 견주어 알린다. 모두 같으면 참."""
    try:
        concepts = _concepts(given)
        calculated = _calculated(model, item)
        truth = _together(calculated, {label: value for label, (value, _) in concepts.items()}, _labels(item))
    except ValueError as error:
        print(f"{number}번 틀림: {error}")
        return False
    print(f"{number}번 계산: " + ", ".join(f"{_marked(label)} {_said(value, label)}" for label, value in calculated.items()))
    for label, (value, reason) in concepts.items():
        print(f"{number}번 {_marked(label)} 개념 판정(계산 아님): {_said(value, label)} - {reason}")
    wrong = _differences(item, truth)
    print(f"{number}번 틀림: " + " / ".join(wrong) if wrong else f"{number}번 맞음: 정답은 지시 파일의 {_choice_at(item)}")
    return not wrong


def check(models: dict[int, Callable], concepts: dict[int, dict] | None = None, source: Path | None = None) -> int:
    """문항 번호마다 적은 함수로 계산해 verdicts, answer와 견준다. 모두 맞으면 0, 아니면 1."""
    path = Path(source or sys.argv[1])
    items = [item for item in real_newlines(json.loads(path.read_text(encoding="utf-8-sig")))["items"] if item["type"] != PASSAGE]
    concepts = concepts or {}
    chosen = {number: item for number, item in enumerate(items, 1) if item["type"] != WRITTEN}
    problems = [f"{number}번은 선택형 문항이 아니거나 지시에 없음" + (". 번호는 따옴표 없는 수로 적습니다" if isinstance(number, str) else "") for number in models if number not in chosen]
    problems += [f"{number}번은 개념 판정만 있고 검산 함수가 없음" for number in concepts if number not in models]
    problems += [f"{number}번에 facts가 있는데 검산 함수가 없음" for number, item in chosen.items() if item.get("facts") and number not in models]
    if not models:
        problems.append("검산 함수가 하나도 없음")
    for problem in problems:
        print(f"틀림: {problem}")
    passed = [_check_item(number, item, models[number], concepts.get(number, {})) for number, item in chosen.items() if number in models]
    left = [f"{number}번" for number in chosen if number not in models]
    if left:
        print(f"검산하지 않은 문항: {', '.join(left)}")
    wrong = len(problems) + passed.count(False)
    print(SUMMARY.format(len(passed), wrong))
    return 1 if wrong else 0

"""평가 기록: make_answer.py가 낸 완성본과 교사가 받은 답변이 같은지 센다. 채점에는 쓰지 않는다 (2026-12-17).

도구는 완성본을 검사하지만 AI가 답변으로 옮기며 바꾸는 것은 막지 못한다. 그래서 같음 / 다름 / 도구 안 씀을 실행마다 적는다.
출력을 걸러 봐(| head, | Select-String, > 파일) 마지막 완성본을 알 수 없으면 "출력 거름"이고, 다름과 함께 우리 쪽 문제로 센다 (r51 바132. 그 전에는 "확인 못 함"). 명령이 읽은 글 파일도 남겨 다시 돌려 견줄 수 있다.
도구가 완성본을 내지 않고 되돌려 보낸 횟수(sent_back)와 알림 글(sent_back_notes)도 함께 적는다."""

from __future__ import annotations

import difflib
import os
import re
import tempfile
from pathlib import Path

from answer_stop_hook import _runs_tool as runs_tool          # 훅과 같은 판정 (r51 독립 검토)

BEGIN, END = "===== 완성본 시작 =====", "===== 완성본 끝 ====="
BUILT = re.compile(re.escape(BEGIN) + r"\r?\n(.*?)\r?\n" + re.escape(END), re.S)
SENT_BACK = re.compile(r"^RESULT: FIX \(\d+\) 완성본을 내지 않았습니다[^\n]*\n?(.*?)(?=\n\s*\n|^RESULT: |\Z)", re.M | re.S)
SAME, DIFFERENT, SPACES, UNUSED, UNSURE = "같음", "다름", "빈칸만 다름", "도구 안 씀", "확인 못 함"          # 확인 못 함은 r50까지의 옛 기록에만 있다
FILTERED = "출력 거름"          # 도구 출력을 걸러 봐 견줄 수 없음: 우리 쪽 문제로 센다 (r51 바132)
OURS = (DIFFERENT, FILTERED)
GAVE = re.compile(r"^RESULT: PASS 아래 두 줄 사이의 글을", re.M)          # 완성본을 냈다는 줄
NO_ANSWER = re.compile(r"--(?:help|places|check)\b")                     # 완성본을 내지 않는 명령
INPUT_FILE = re.compile(r"""(?:"([^"\n]+\.(?:txt|md))"|'([^'\n]+\.(?:txt|md))'|([^\s"'|;&<>]+\.(?:txt|md)))""")
ASSIGNED = re.compile(r"""(?:^|[\s;])\$?(?:env:)?(\w+)\s*=\s*["']?([^"'\s;]+)["']?""")
MAX_INPUT = 200_000
MAX_DIFF_LINES = 40


def tool_result_text(block: dict) -> str:
    """stream-json의 tool_result 한 덩이에서 글."""
    content = block.get("content")
    if isinstance(content, str):
        return content
    return "\n".join(part.get("text", "") for part in content or [] if isinstance(part, dict))


def _result_texts(event: dict) -> list[str]:
    """이벤트에 든 도구 결과의 글들."""
    content = event.get("message", {}).get("content") if event.get("type") == "user" else None
    blocks = [block for block in content if isinstance(block, dict)] if isinstance(content, list) else []
    return [tool_result_text(block) for block in blocks if block.get("type") == "tool_result"]


HOOK_FEEDBACK = "Stop hook feedback:"          # Claude Code가 Stop 훅의 reason을 모델에 돌려줄 때 붙이는 머리 (바126 훅이 되돌림)


def is_hook_feedback(event: dict) -> bool:
    """Stop 훅이 답변을 되돌린 user 이벤트인가: 도구 결과가 아닌 user 글이 그 머리로 시작한다."""
    content = event.get("message", {}).get("content", [])
    return isinstance(content, list) and any(block.get("type") == "text" and str(block.get("text", "")).startswith(HOOK_FEEDBACK) for block in content if isinstance(block, dict))


def hook_continued(state, message_id: str) -> None:
    """Stop 훅의 오류 아닌 되돌림(additionalContext): user 이벤트 없이 다른 메시지 번호의 글 답변이 이어진다. 앞 답변을 첫 답변으로 떼어 둔다."""
    if message_id and state.answer_message and message_id != state.answer_message and state.final_texts:
        state.hook_answers.append("\n".join(state.final_texts))
        state.final_texts.clear()
    state.answer_message = message_id or state.answer_message


def hook_fields(out, limit: int) -> dict:
    """Stop 훅 되돌림 기록 (r50). state·diff는 마지막 답변 기준이고, 되돌리기 전 첫 답변과 그 판정은 따로 남긴다."""
    if not out.hook_reverts:
        return {"hook_reverted": False, "hook_reverts": 0}
    return {"hook_reverted": True, "hook_reverts": out.hook_reverts, "first_answer": out.first_answer[-limit:],
            "first_state": match_answer(out.built_answer, out.first_answer, out.cut_answer)["state"]}


def built_answers(event: dict) -> list[str]:
    """도구 결과 이벤트에 든 완성본들."""
    return [built for text in _result_texts(event) for built in BUILT.findall(text)]


def is_cut(event: dict, commands: list[dict]) -> bool:
    """make_answer.py가 완성본을 냈는데 그 글이 다 보이지 않는 결과인가. 막힌 실행과 되돌림은 아니다."""
    content = event.get("message", {}).get("content") if event.get("type") == "user" else None
    called = {command["id"]: command["command"] for command in commands}
    for block in content if isinstance(content, list) else []:
        if not isinstance(block, dict) or block.get("tool_use_id") not in called:
            continue
        text = tool_result_text(block).replace("\r\n", "\n")
        rest = BUILT.sub("", text)
        if BEGIN in rest or END in rest or (GAVE.search(text) and not BUILT.search(text)):
            return True
        last = called[block["tool_use_id"]].rsplit("make_answer.py", 1)[1]
        if "RESULT: " not in text and not block.get("is_error") and not NO_ANSWER.search(last):
            return True
    return False


def _local_paths(text: str, names: dict[str, str], folder: Path) -> list[Path]:
    """명령에 적은 경로 -> 이 컴퓨터에서 그 파일일 수 있는 경로들. 같은 명령에서 정한 변수와 Git Bash의 /tmp, /c/를 푼다.

    Git Bash의 /tmp는 사용자 폴더의 Temp이고, 파이썬의 임시 폴더와 다를 수 있다."""
    for _ in range(3):
        text = re.sub(r"\$\{?(\w+)\}?", lambda match: names.get(match[1], match[0]), text)
    temps = [Path(os.environ.get("LOCALAPPDATA", "/")) / "Temp", Path(tempfile.gettempdir())] if text.startswith("/tmp/") else []
    return [temp / text[len("/tmp/"):] for temp in temps] or [folder / re.sub(r"^/([a-zA-Z])/", r"\1:/", text)]


def _read_first(paths: list[Path]) -> str:
    """처음으로 읽히는 파일의 내용. 하나도 읽지 못하면 빈 글."""
    for path in paths:
        try:
            return path.read_text(encoding="utf-8")[:MAX_INPUT]
        except (OSError, UnicodeDecodeError, ValueError):
            continue
    return ""


def read_inputs(command: str, folder: Path) -> dict[str, str]:
    """명령이 읽은 글 파일(답변 글, 메모)의 지금 내용. 다음 명령이 고치거나 지우기 전에 남긴다."""
    names, found = dict(ASSIGNED.findall(command)), {}
    for part in command.split("make_answer.py")[1:]:
        for match in INPUT_FILE.finditer(part.split("\n", 1)[0]):
            name = next(filter(None, match.groups()))
            found[name] = _read_first(_local_paths(name, names, folder))
    return found


def sent_back_notes(event: dict) -> list[tuple[str, ...]]:
    """도구 결과 이벤트에서 make_answer.py가 되돌려 보낼 때마다 알린 고칠 곳들."""
    found = [notes for text in _result_texts(event) for notes in SENT_BACK.findall(text.replace("\r\n", "\n"))]
    return [tuple(note.strip() for note in re.split(r"^- ", notes, flags=re.M) if note.strip()) for notes in found]


def tool_commands(event: dict) -> list[dict]:
    """도구 호출 이벤트에서 make_answer.py를 부른 명령. 자르지 않는다 (잘린 기록으로는 왜 되돌아갔는지 알 수 없었다)."""
    content = event.get("message", {}).get("content") if event.get("type") == "assistant" else None
    calls = [block for block in content if isinstance(block, dict) and block.get("type") == "tool_use"] if isinstance(content, list) else []
    return [{"id": block.get("id", ""), "tool": block.get("name", ""), "command": str(block["input"]["command"]), "result": ""}
            for block in calls if runs_tool(str((block.get("input") or {}).get("command", "")))]          # 돌린 명령만 ("Get-Content make_answer.py", test_make_answer.py는 아니다)


def with_results(commands: list[dict], event: dict, folder: Path | None = None) -> list[dict]:
    """명령마다 돌려받은 글과 그때의 글 파일을 붙인다. 완성본은 다른 칸에 있으므로 첫 줄만, 되돌림과 거절은 그대로 둔다."""
    content = event.get("message", {}).get("content") if event.get("type") == "user" else None
    blocks = [block for block in content if isinstance(block, dict)] if isinstance(content, list) else []
    texts = {block.get("tool_use_id"): tool_result_text(block).strip() for block in blocks if block.get("type") == "tool_result"}
    return [{**command, "result": texts[command["id"]].partition("\n" + BEGIN)[0].strip(), **({"inputs": inputs} if inputs else {})}
            if command["id"] in texts else command for command in commands
            for inputs in [read_inputs(command["command"], folder) if folder and command["id"] in texts else {}]]


def _lines(text: str) -> list[str]:
    return [line.rstrip() for line in text.replace("\r\n", "\n").strip().split("\n")]


def match_answer(built: str, answer: str, cut: bool = False) -> dict:
    """{"state": 같음·빈칸만 다름·다름·도구 안 씀·출력 거름, "diff": 달라진 줄}. cut은 마지막 완성본이 잘려 보인 것이다."""
    if cut:
        return {"state": FILTERED, "diff": []}
    if not built:
        return {"state": UNUSED, "diff": []}
    before, after = _lines(built), _lines(answer)
    if before == after:
        return {"state": SAME, "diff": []}
    diff = [line for line in difflib.unified_diff(before, after, "완성본", "실제 답변", lineterm="", n=0) if not line.startswith("@@")]
    squeezed = [re.sub(r"\s+", "", "".join(lines)) for lines in (before, after)]
    return {"state": SPACES if squeezed[0] == squeezed[1] else DIFFERENT, "diff": diff[:MAX_DIFF_LINES]}


def _sent_back_lines(known: list[dict]) -> list[str]:
    counted = [(result, result["answer_tool"]["sent_back"]) for result in known if "sent_back" in result["answer_tool"]]
    if not counted:
        return []
    at_once = sum(count == 0 for _, count in counted)
    return [f"도구가 되돌려 보낸 횟수: 모두 {sum(count for _, count in counted)}번, 한 번에 통과 {at_once}/{len(counted)}", "",
            *(f"- {result['skill']} #{result['id']} (실행 {result['run']}): {count}번" for result, count in counted if count), ""]


def match_markdown(results: list[dict]) -> list[str]:
    """요약에 넣을 줄. 기록이 없는 옛 결과면 빈 목록."""
    known = [result for result in results if result.get("answer_tool")]
    if not known:
        return []
    states = [result["answer_tool"]["state"] for result in known]
    shown = (SAME, SPACES, DIFFERENT, UNUSED, FILTERED) + ((UNSURE,) if UNSURE in states else ())
    lines = ["### 완성본과 실제 답변", "", ", ".join(f"{state} {states.count(state)}" for state in shown), "",
             f"우리 쪽 문제로 세는 실행(다름·출력 거름): {sum(state in OURS for state in states)}", ""]
    return lines + [f"- {result['skill']} #{result['id']} (실행 {result['run']}): {result['answer_tool']['state']}"
                    for result in known if result["answer_tool"]["state"] != SAME] + ["", *_sent_back_lines(known), *_hook_lines(known)]


def _hook_lines(known: list[dict]) -> list[str]:
    """Stop 훅이 되돌린 실행 (r50). 기록이 없는 옛 결과는 0으로 센다."""
    reverted = [result for result in known if result["answer_tool"].get("hook_reverted")]
    return [f"훅이 되돌린 실행: {len(reverted)}/{len(known)}", "",
            *(f"- {result['skill']} #{result['id']} (실행 {result['run']}): 첫 답변 {result['answer_tool'].get('first_state', '?')} → 마지막 답변 {result['answer_tool']['state']}" for result in reverted), ""]

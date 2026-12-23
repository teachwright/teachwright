"""바126 (r50에서 배포 플러그인에 넣음, 사용자 결정 2026-12-18): Claude Code Stop 훅. 이번 차례의 마지막 답변이 make_answer.py 완성본과 다르면 한 번 되돌린다.

make_answer.py는 최종 답변을 볼 수 없다. AI가 완성본을 다듬어 내면(r48 짧은 확인 30번 가운데 4번) 이 훅이 대화 기록(transcript)에서
마지막 완성본을 찾아 마지막 답변(Stop 입력의 last_assistant_message)과 견준다. 다르면 hookSpecificOutput.additionalContext(오류가 아닌 되돌림)로 완성본을 그대로 다시 내게 한다.

- 되돌림은 한 번뿐이다. 훅이 되돌린 뒤의 Stop에는 stop_hook_active=true가 온다. 그때는 견주지 않고 끝낸다.
- 완성본을 낸 차례에서만 본다. 이번 차례의 마지막 도구 결과가 make_answer.py PASS가 아니면(FIX·ERROR·다른 도구·도구 안 씀) 아무것도 하지 않는다.
- 빈칸만 다른 것은 같은 답으로 본다 (tools/eval_answer_match.py의 "빈칸만 다름"과 같다).
- 마지막 make_answer.py 실행의 출력을 걸러 봐(| Select-String, | head, > 파일 등) 기록에 완성본이 없으면, 견줄 수 없으므로 같은 명령을 거르지 말고
  다시 돌려 완성본을 그대로 내게 한 번 되돌린다 (r51 바132: r50 새 요청 3 r2에서 훅과 평가가 견주지 못함). 출력이 PASS였거나 명령이 출력을 거른 때만이다.
- 기록을 읽지 못하거나 기록이 아직 덜 써졌으면 막지 않고 끝낸다 (훅의 잘못으로 교사의 대화가 멈추면 안 된다). 표준 라이브러리만 쓴다.

tools/build.py가 이 파일을 Claude Code 플러그인의 hooks/에 넣고, plugins/claude/hooks/hooks.json이 Stop 훅으로 싣는다.
파일·네트워크는 건드리지 않고 기록을 읽기만 한다. Codex·Antigravity·claude.ai 채팅에는 싣지 않는다."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

BEGIN, END = "===== 완성본 시작 =====", "===== 완성본 끝 ====="
BUILT = re.compile(re.escape(BEGIN) + r"\r?\n(.*?)\r?\n" + re.escape(END), re.S)
RESULT = re.compile(r"^RESULT: (PASS|FIX|ERROR)", re.M)
REASON = ("방금 낸 답변이 make_answer.py 완성본과 다릅니다. 완성본은 한 글자도 바꾸지 않고 그대로 냅니다. "
          "사과나 설명, 다른 말을 붙이지 말고 아래 두 줄 사이의 글만 그대로 다시 답변으로 내세요.\n"
          f"{BEGIN}\n{{built}}\n{END}")
REASON_FILTERED = ("make_answer.py의 출력을 걸러 봐서(| Select-String, | head, > 파일 등) 완성본이 기록에 없습니다. 도구 출력을 거르지 말고 같은 명령을 다시 돌려, "
                   "RESULT: PASS면 두 줄 사이의 완성본을 한 글자도 바꾸지 않고 그대로 답변으로 내세요. FIX면 고친 뒤 다시 돌립니다.")
FILTERS = re.compile(r"make_answer\.py(?:(?!&&|;|\n).)*?(?:(?<!\|)\|(?!\|)|>(?!\s*\$?null\b))")          # 출력을 파이프·파일로 보낸 명령 (따옴표 속과 2>는 먼저 지운다)
QUOTED = re.compile(r'"(?:[^"\\]|\\.)*"|\'[^\']*\'')
STDERR = re.compile(r"\s\d>&\d|\s\d>\s?(?:\$null|/dev/null|nul)(?![\w])", re.I)          # 오류 출력만 보낸 것은 거름이 아니다 ("2>&1 | head"는 파이프로 걸린다)
TOOL = r"(?<![\w-])make_answer\.py"          # test_make_answer.py는 아니다
RUNS_TOOL = re.compile(rf"(?<![\w.-])(?:python[\w.]*|py)\b[^|;&\n]*?{TOOL}")          # make_answer.py를 돌린 명령 ("cat make_answer_out.txt"는 아니다)
MAX_TRANSCRIPT = 20_000_000          # 큰 기록은 끝의 이만큼만 읽는다 (이번 차례는 끝에 있다)


def _content(event: dict) -> list[dict]:
    message = event.get("message")
    content = message.get("content") if isinstance(message, dict) else None
    if isinstance(content, str):
        return [{"type": "text", "text": content}]
    return [block for block in content if isinstance(block, dict)] if isinstance(content, list) else []


def _command(block: dict) -> str:
    """도구 호출의 명령 글 (Bash·PowerShell의 command, 없으면 입력 전체)."""
    given = block.get("input")
    command = given.get("command") if isinstance(given, dict) else None
    return command if isinstance(command, str) else json.dumps(given, ensure_ascii=False)


def _runs_tool(command: str) -> bool:
    """make_answer.py를 돌린 명령인가. 경로를 변수에 담아 돌린 꼴("$s='…make_answer.py'" 뒤 "python $s")도 받는다."""
    return bool(RUNS_TOOL.search(command) or re.search(TOOL, command) and re.search(r"(?<![\w.-])(?:python[\w.]*|py)\b", command))


def filters(command: str) -> bool:
    """make_answer.py의 출력을 파이프나 파일로 보낸 명령인가. 따옴표 속 글("80점 > 70점")과 오류 출력 보내기(2>&1, 2>$null)는 보지 않는다."""
    return bool(FILTERS.search(STDERR.sub(" ", QUOTED.sub('""', command))))


def _result_text(block: dict) -> str:
    content = block.get("content")
    if isinstance(content, str):
        return content
    return "\n".join(str(part.get("text") or "") for part in content or [] if isinstance(part, dict))


def _is_prompt(event: dict) -> bool:
    """교사가 보낸 말인가 (도구 결과가 아닌 user 이벤트)."""
    blocks = _content(event)
    if event.get("type") != "user" or event.get("isMeta") or event.get("isCompactSummary"):          # 시스템이 넣은 글과 압축 요약은 교사 말이 아니다
        return False
    return bool(blocks) and not any(block.get("type") == "tool_result" for block in blocks)


def read_events(path: str) -> list[dict]:
    """transcript JSONL의 이벤트. 읽을 수 없는 줄은 건너뛴다."""
    file = Path(path) if path else None
    if not file or not file.is_file():
        return []
    with file.open("rb") as handle:
        handle.seek(max(0, file.stat().st_size - MAX_TRANSCRIPT))
        data = handle.read().decode("utf-8", errors="replace")
    events = []
    for line in data.splitlines():          # 끝만 읽었으면 첫 줄은 잘려 건너뛴다
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if isinstance(event, dict):
            events.append(event)
    return events


def this_turn(events: list[dict]) -> list[dict]:
    """마지막 교사 말 뒤의 이벤트."""
    starts = [index for index, event in enumerate(events) if _is_prompt(event)]
    return events[starts[-1] + 1:] if starts else events


def last_run(turn: list[dict]) -> tuple[str | None, bool]:
    """이번 차례의 마지막 도구 결과가 make_answer.py 실행이면 (PASS면 그 완성본, 출력을 걸러 완성본이 기록에 없는가). 아니면 (None, False)."""
    built, filtered, ours = None, False, {}
    for event in turn:
        for block in _content(event):
            if block.get("type") == "tool_use" and _runs_tool(_command(block)):
                ours[block.get("id")] = filters(_command(block))          # make_answer.py를 부른 도구 호출만 본다
            if event.get("type") != "user" or block.get("type") != "tool_result":
                continue
            text = _result_text(block).replace("\r\n", "\n") if block.get("tool_use_id") in ours else ""
            kinds = RESULT.findall(text)
            found = BUILT.findall(text)
            built = found[-1] if kinds and kinds[-1] == "PASS" and found else None          # 완성본 뒤에 다른 도구를 썼으면 마지막 답변은 완성본이 아닐 수 있다
            mine = block.get("tool_use_id") in ours and not block.get("is_error")          # 거절·실패한 실행은 걸러 본 것이 아니다
            filtered = mine and not found and (bool(kinds) and kinds[-1] == "PASS" or not kinds and ours[block.get("tool_use_id")])          # PASS인데 완성본이 없거나, 거른 명령이라 RESULT 줄도 안 보임
    return built, filtered


def last_built(turn: list[dict]) -> str | None:
    """이번 차례의 마지막 make_answer.py 결과가 PASS면 그 완성본. 아니면 None."""
    return last_run(turn)[0]


def last_answer(turn: list[dict]) -> str:
    """마지막 도구 결과 뒤에 AI가 쓴 글 (last_assistant_message가 없을 때만 쓴다)."""
    texts: list[str] = []
    for event in turn:
        blocks = _content(event)
        if event.get("type") == "user" and any(block.get("type") == "tool_result" for block in blocks):
            texts = []
        elif event.get("type") == "assistant":
            texts += [str(block.get("text") or "") for block in blocks if block.get("type") == "text" and str(block.get("text") or "").strip()]
    return "\n\n".join(texts)


def _squeezed(text: str) -> str:
    return re.sub(r"\s+", "", text)


def decide(hook_input: dict) -> dict | None:
    """막을 때 Claude Code에 줄 JSON. 막지 않으면 None."""
    if hook_input.get("stop_hook_active"):
        return None          # 한 번 되돌린 뒤에는 다시 막지 않는다
    turn = this_turn(read_events(str(hook_input.get("transcript_path") or "")))
    built, filtered = last_run(turn)
    if filtered:
        return {"hookSpecificOutput": {"hookEventName": "Stop", "additionalContext": REASON_FILTERED}}          # 견줄 완성본이 기록에 없다 (바132)
    if built is None:
        return None
    answer = hook_input.get("last_assistant_message")
    answer = answer if isinstance(answer, str) and answer.strip() else last_answer(turn)
    if not answer.strip() or _squeezed(answer) == _squeezed(built):
        return None          # 답변을 아직 볼 수 없으면(기록이 덜 써짐) 막지 않는다
    # 오류가 아닌 되돌림 (r50): {"decision": "block"}은 Claude Code가 "stop hook problem" 같은 오류 모양 알림을 띄운다(공식 문서와 이슈 #84385의 담당자 답).
    # additionalContext는 "Non-error feedback for Claude. The conversation continues"라 Claude가 이어서 완성본을 다시 내고, 다음 멈춤은 stop_hook_active가 참이라 한 번만 되돌린다.
    return {"hookSpecificOutput": {"hookEventName": "Stop", "additionalContext": REASON.format(built=built)}}


def main() -> int:
    try:
        hook_input = json.loads(sys.stdin.buffer.read().decode("utf-8") or "{}")
        result = decide(hook_input) if isinstance(hook_input, dict) else None
    except Exception:          # 훅의 잘못으로 대화를 멈추지 않는다
        return 0
    if result:
        sys.stdout.buffer.write(json.dumps(result, ensure_ascii=False).encode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())

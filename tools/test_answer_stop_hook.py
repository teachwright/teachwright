"""시제품 Stop 훅(answer_stop_hook.py)의 시험. r49 바126."""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

import answer_stop_hook as hook

BUILT = "> AI가 만드는 것은 초안입니다.\n\n문항을 출제하기 위해 알려 주세요.\n1. 학년, 교과"
PASS = f"RESULT: PASS 아래 두 줄 사이의 글을 한 글자도 바꾸지 않고 그대로 최종 답변으로 낸다.\n{hook.BEGIN}\n{BUILT}\n{hook.END}"
FIX = "RESULT: FIX (1) 완성본을 내지 않았습니다. 아래를 고친 뒤 같은 명령을 다시 돌리세요.\n- 2번 빠짐"


def prompt(text):
    return {"type": "user", "message": {"role": "user", "content": text}}


def call(command="python scripts/make_answer.py", tool_id="t1"):
    return {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": tool_id, "name": "Bash", "input": {"command": command}}]}}


def result(text, tool_id="t1"):
    return {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": tool_id, "content": [{"type": "text", "text": text}]}]}}


def say(text):
    return {"type": "assistant", "message": {"content": [{"type": "text", "text": text}]}}


def transcript(tmp_path: Path, *events) -> str:
    path = tmp_path / "t.jsonl"
    path.write_text("\n".join(json.dumps(event, ensure_ascii=False) for event in events), encoding="utf-8")
    return str(path)


def test_polished_answer_is_sent_back_once(tmp_path):
    path = transcript(tmp_path, prompt("중간고사 문제 내 줘"), call(), result(PASS), say(BUILT.replace("출제하기 위해", "출제하려면")))
    decided = hook.decide({"transcript_path": path, "stop_hook_active": False})
    assert decided["hookSpecificOutput"]["hookEventName"] == "Stop" and BUILT in decided["hookSpecificOutput"]["additionalContext"]
    assert hook.decide({"transcript_path": path, "stop_hook_active": True}) is None


def test_same_answer_or_spaces_only_passes(tmp_path):
    for answer in (BUILT, BUILT.replace("\n1.", "\n\n1.") + "\n"):
        path = transcript(tmp_path, prompt("문제 내 줘"), call(), result(PASS), say(answer))
        assert hook.decide({"transcript_path": path}) is None


def test_last_message_field_is_used_when_given(tmp_path):
    path = transcript(tmp_path, prompt("문제 내 줘"), call(), result(PASS), say(BUILT))
    assert hook.decide({"transcript_path": path, "last_assistant_message": BUILT + " 더 붙임"})["hookSpecificOutput"]["hookEventName"] == "Stop"
    assert hook.decide({"transcript_path": path, "last_assistant_message": BUILT}) is None


def test_turn_without_a_pass_is_left_alone(tmp_path):
    assert hook.decide({"transcript_path": transcript(tmp_path, prompt("안녕"), say("안녕하세요"))}) is None
    path = transcript(tmp_path, prompt("문제 내 줘"), call(), result(PASS), say(BUILT), prompt("고마워"), say("천만에요"))
    assert hook.decide({"transcript_path": path}) is None          # 지난 차례의 완성본은 보지 않는다
    path = transcript(tmp_path, prompt("문제 내 줘"), call(), result(PASS), call(), result(FIX), say("다시 묻겠습니다"))
    assert hook.decide({"transcript_path": path}) is None          # 마지막 결과가 FIX면 견줄 완성본이 없다


def test_text_before_the_last_tool_is_not_the_answer(tmp_path):
    path = transcript(tmp_path, prompt("문제 내 줘"), say("도구를 돌립니다"), call(), result(PASS), say(BUILT))
    assert hook.decide({"transcript_path": path}) is None


def test_broken_input_never_blocks(tmp_path):
    bad = tmp_path / "bad.jsonl"
    bad.write_text("{not json\n", encoding="utf-8")
    for given in ({"transcript_path": str(bad)}, {"transcript_path": str(tmp_path / "없음.jsonl")}, {}):
        assert hook.decide(given) is None
    done = subprocess.run([sys.executable, hook.__file__], input=b"not json", capture_output=True)
    assert done.returncode == 0 and done.stdout == b""


def test_command_line_prints_block_json(tmp_path):
    path = transcript(tmp_path, prompt("문제 내 줘"), call(), result(PASS), say("다듬은 글"))
    done = subprocess.run([sys.executable, hook.__file__], input=json.dumps({"transcript_path": path}).encode(), capture_output=True)
    assert done.returncode == 0 and json.loads(done.stdout.decode("utf-8"))["hookSpecificOutput"]["hookEventName"] == "Stop"


def test_real_r48_polished_runs_are_caught():
    """r48 짧은 확인에서 다듬은 4번: 그때 완성본과 실제 답변을 넣으면 모두 되돌리고, 같았던 답변은 되돌리지 않는다."""
    root = Path(__file__).resolve().parents[2] / "reports" / "evals" / "2026-12-15-r48-short"
    if not root.is_dir():
        pytest.skip("r48 평가 기록이 없음")
    caught, passed = 0, 0
    for path in root.glob("*/results.json"):
        for output in json.loads(path.read_text(encoding="utf-8"))["outputs"]:
            tool = output.get("answer_tool") or {}
            if tool.get("state") not in ("같음", "다름"):
                continue
            built = _built_from_diff(tool, output["response"])
            if built is None:
                continue
            decided = _decide_with(built, output["response"])
            caught += tool["state"] == "다름" and decided is not None
            passed += tool["state"] == "같음" and decided is None
    assert caught == 4 and passed == 26          # 같았던 답변 26번은 하나도 되돌리지 않는다


def _built_from_diff(tool, response):
    """기록에는 완성본 전체가 없다. 같았던 답은 답변이 곧 완성본이고, 다른 답은 diff로 되살린다."""
    if tool["state"] == "같음":
        return response
    return None if not tool.get("diff") else _undo(tool["diff"], response)


def _undo(diff, response):
    minus = [line[1:] for line in diff if line.startswith("-") and not line.startswith("---")]
    plus = [line[1:] for line in diff if line.startswith("+") and not line.startswith("+++")]
    text = response
    for line in plus:
        text = text.replace(line, "\x00", 1)
    for line in minus:
        text = text.replace("\x00", line, 1)
    return text.replace("\x00", "")


def _decide_with(built, answer):
    import tempfile
    with tempfile.TemporaryDirectory() as folder:
        path = transcript(Path(folder), prompt("요청"), call(), result(f"RESULT: PASS\n{hook.BEGIN}\n{built}\n{hook.END}"), say(answer))
        return hook.decide({"transcript_path": path, "last_assistant_message": answer})


def test_unwritten_answer_or_other_tool_after_pass_is_left_alone(tmp_path):
    path = transcript(tmp_path, prompt("문제 내 줘"), call(), result(PASS))
    assert hook.decide({"transcript_path": path}) is None          # 답변이 아직 기록에 없다
    path = transcript(tmp_path, prompt("문제 내 줘"), call(), result(PASS), call(), result("저장함"), say("저장했습니다"))
    assert hook.decide({"transcript_path": path}) is None          # 완성본 뒤에 다른 도구를 썼다


def test_meta_user_event_does_not_start_a_turn(tmp_path):
    meta = {**prompt("<system-reminder>…"), "isMeta": True}
    path = transcript(tmp_path, prompt("문제 내 줘"), call(), result(PASS), meta, say("다듬은 글"))
    assert hook.decide({"transcript_path": path})["hookSpecificOutput"]["hookEventName"] == "Stop"


def test_pass_text_from_another_tool_is_not_a_built_answer(tmp_path):          # r49 둘째 검토 낮음 2
    path = transcript(tmp_path, prompt("시험 돌려 줘"), call("pytest -q", "t2"), result("1 failed\n" + PASS, "t2"), say("시험 1개가 실패했습니다"))
    assert hook.decide({"transcript_path": path}) is None


def test_null_message_line_does_not_turn_the_hook_off(tmp_path):          # r49 둘째 검토 낮음 3
    path = transcript(tmp_path, prompt("문제 내 줘"), call(), {"type": "user", "message": None}, result(PASS), say("다듬은 글"))
    assert hook.decide({"transcript_path": path})["hookSpecificOutput"]["hookEventName"] == "Stop"


def test_large_transcript_is_read_from_the_end(tmp_path, monkeypatch):
    monkeypatch.setattr(hook, "MAX_TRANSCRIPT", 2_000)
    path = transcript(tmp_path, *[say("앞 대화 " * 30)] * 40, prompt("문제 내 줘"), call(), result(PASS), say("다듬은 글"))
    assert hook.decide({"transcript_path": path})["hookSpecificOutput"]["hookEventName"] == "Stop"


def test_only_a_run_of_make_answer_counts(tmp_path):          # r49 셋째 검토 낮음 3
    path = transcript(tmp_path, prompt("기록 보여 줘"), call("cat logs/make_answer_out.txt"), result(PASS), say("기록입니다"))
    assert hook.decide({"transcript_path": path}) is None
    path = transcript(tmp_path, prompt("문제 내 줘"), call("/c/x/.venv/Scripts/python.exe -X utf8 C:/x/scripts/make_answer.py --skill rubric"), result(PASS), say("다듬은 글"))
    assert hook.decide({"transcript_path": path})["hookSpecificOutput"]["hookEventName"] == "Stop"


def test_null_text_block_does_not_break_the_hook(tmp_path):          # r49 셋째 검토 낮음 4
    broken = {"type": "assistant", "message": {"content": [{"type": "text", "text": None}]}}
    path = transcript(tmp_path, prompt("문제 내 줘"), call(), result(PASS), broken, say("다듬은 글"))
    assert hook.decide({"transcript_path": path})["hookSpecificOutput"]["hookEventName"] == "Stop"


# r50: 배포 플러그인에 넣음 (사용자 결정 2026-12-18). 묶음 안의 hooks.json과 훅을 본다
ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def plugin(tmp_path_factory):
    """실제 저장소로 출력물을 만든 Claude Code 플러그인 폴더."""
    import build
    manifests, errors = build.check(ROOT)
    assert errors == []
    target = tmp_path_factory.mktemp("dist")
    build._write_outputs(ROOT, manifests, target)
    assert build.output_errors(target, manifests, "teachwright", ROOT) == []          # 훅 두 파일이 빠지면 빌드가 막는다
    return target / build.OUT_CLAUDE_PLUGIN / "teachwright"


def bundled_command(plugin: Path) -> list[str]:
    hooks = json.loads((plugin / "hooks" / "hooks.json").read_text(encoding="utf-8"))
    (entry,) = hooks["hooks"]["Stop"]
    (command,) = entry["hooks"]
    assert command["type"] == "command" and command["timeout"] == 10
    assert command["command"] == 'python "${CLAUDE_PLUGIN_ROOT}/hooks/answer_stop_hook.py"'
    return [sys.executable, command["command"].split('"')[1].replace("${CLAUDE_PLUGIN_ROOT}", str(plugin))]


def test_bundle_has_the_hook_json_and_the_same_hook(plugin):
    script = Path(bundled_command(plugin)[1])
    assert script.is_file() and script.read_bytes() == (ROOT / "tools" / "answer_stop_hook.py").read_bytes()


def test_bundled_hook_never_blocks_on_broken_input_and_sends_back_once(plugin, tmp_path):
    command = bundled_command(plugin)
    for given in (b"not json", json.dumps({"transcript_path": str(tmp_path / "없음.jsonl")}).encode(), b""):
        done = subprocess.run(command, input=given, capture_output=True, timeout=10)
        assert done.returncode == 0 and done.stdout == b""          # 기록이 깨졌거나 없으면 막지 않는다
    path = transcript(tmp_path, prompt("문제 내 줘"), call(), result(PASS), say("다듬은 글"))
    done = subprocess.run(command, input=json.dumps({"transcript_path": path}).encode(), capture_output=True, timeout=10)
    assert done.returncode == 0 and json.loads(done.stdout.decode("utf-8"))["hookSpecificOutput"]["hookEventName"] == "Stop"
    done = subprocess.run(command, input=json.dumps({"transcript_path": path, "stop_hook_active": True}).encode(), capture_output=True, timeout=10)
    assert done.returncode == 0 and done.stdout == b""          # 한 번 되돌린 뒤에는 견주지 않는다


@pytest.mark.skipif(not shutil.which("bash") and not shutil.which("cmd"), reason="셸이 없음")
def test_missing_python_fails_without_blocking(plugin, tmp_path):
    """python이 없는 PC: 명령이 실패해도 종료 코드 2(막음)가 아니고 출력도 없다. Claude Code는 2가 아닌 실패를 막지 않는 오류로 넘긴다."""
    command = 'python "${CLAUDE_PLUGIN_ROOT}/hooks/answer_stop_hook.py"'
    empty = tmp_path / "빈 폴더"
    empty.mkdir()
    shells = [[shell, "-c", command]] if (shell := shutil.which("bash")) else []
    shells += [[shutil.which("cmd"), "/d", "/c", command.replace("${CLAUDE_PLUGIN_ROOT}", "%CLAUDE_PLUGIN_ROOT%")]] if shutil.which("cmd") else []
    for argv in shells:
        env = {"PATH": str(empty), "CLAUDE_PLUGIN_ROOT": str(plugin), "SYSTEMROOT": __import__("os").environ.get("SYSTEMROOT", "")}
        done = subprocess.run(argv, input=b"{}", capture_output=True, timeout=10, env=env)
        assert done.returncode not in (0, 2) and b"hookSpecificOutput" not in done.stdout, (argv[0], done.returncode)


# ── r51 바132: 도구 출력을 걸러 본 차례 ──

FILTERED_RUNS = [('python scripts/make_answer.py --skill rubric 답변.txt --files 채점기준표.hwpx | Select-String "RESULT|점수 항목"', "RESULT: PASS 아래 두 줄 사이의 글을 한 글자도 바꾸지 않고 그대로 최종 답변으로 낸다."),
                 ("python scripts/make_answer.py --skill worksheet --ask 1 | head -3", "RESULT: PASS 아래 두 줄 사이의 글을\n===== 완성본 시작 =====\n> AI가"),
                 ('python scripts/make_answer.py --skill rubric 답변.txt | Select-String "점수"', "3. 점수: 평가 영역 수와 영역별 점수"),
                 ("python scripts/make_answer.py --skill rubric 답변.txt > 답.txt", "")]


@pytest.mark.parametrize("command, shown", FILTERED_RUNS)
def test_filtered_tool_output_is_sent_back_to_run_again(tmp_path, command, shown):
    """r50 새 요청 3 r2: 마지막 make_answer 실행의 출력을 걸러 완성본이 기록에 없으면, 거르지 말고 다시 돌려 완성본을 그대로 내게 한 번 되돌린다."""
    path = transcript(tmp_path, prompt("채점기준표 만들어 줘"), call(command), result(shown), say("채점기준표를 만들었습니다."))
    decided = hook.decide({"transcript_path": path})
    assert decided["hookSpecificOutput"]["hookEventName"] == "Stop", decided
    assert "거르지 말고" in decided["hookSpecificOutput"]["additionalContext"]
    assert hook.decide({"transcript_path": path, "stop_hook_active": True}) is None          # 한 번만


def test_filtered_run_then_a_whole_run_is_compared_as_usual(tmp_path):
    path = transcript(tmp_path, prompt("문제 내 줘"), call(FILTERED_RUNS[0][0]), result(FILTERED_RUNS[0][1]), call(tool_id="t2"), result(PASS, "t2"), say(BUILT))
    assert hook.decide({"transcript_path": path}) is None


def test_unfiltered_fix_or_stderr_redirect_is_left_alone(tmp_path):
    for command in ("python scripts/make_answer.py --ask 1", "python scripts/make_answer.py --ask 1 2>$null", "python scripts/make_answer.py --ask 1 2>&1"):
        path = transcript(tmp_path, prompt("문제 내 줘"), call(command), result(FIX), say("다시 묻겠습니다"))
        assert hook.decide({"transcript_path": path}) is None, command


@pytest.mark.parametrize("command", ['python scripts/make_answer.py --said "4->5단원 범위, 80점 > 70점" --ask 1', 'python scripts/make_answer.py --said "A | B" --ask 1',
                                     "python scripts/make_answer.py --ask 1 | Select-String RESULT"])
def test_quoted_signs_or_a_visible_fix_are_left_alone(tmp_path, command):
    """독립 검토(r51): 따옴표 속 기호는 거름이 아니고, FIX 줄이 보이면 걸렀어도 되돌리지 않는다."""
    path = transcript(tmp_path, prompt("문제 내 줘"), call(command), result(FIX), say("선생님, 몇 가지 여쭙겠습니다."))
    assert hook.decide({"transcript_path": path}) is None


def test_denied_or_other_runs_are_not_filtered_runs(tmp_path):
    denied = result("requires approval")
    denied["message"]["content"][0]["is_error"] = True
    path = transcript(tmp_path, prompt("문제 내 줘"), call("python scripts/make_answer.py --ask 1 | head -3"), denied, say("실행이 막혔습니다."))
    assert hook.decide({"transcript_path": path}) is None
    path = transcript(tmp_path, prompt("시험 돌려 줘"), call("python -m pytest scripts/test_make_answer.py -q | tail -3"), result("3 passed"), say("통과했습니다."))
    assert hook.decide({"transcript_path": path}) is None


def test_stderr_then_pipe_is_a_filter(tmp_path):
    path = transcript(tmp_path, prompt("문제 내 줘"), call("python scripts/make_answer.py --ask 1 2>&1 | Select-String 점수"), result("3. 점수"), say("물어보겠습니다."))
    assert "거르지 말고" in hook.decide({"transcript_path": path})["hookSpecificOutput"]["additionalContext"]

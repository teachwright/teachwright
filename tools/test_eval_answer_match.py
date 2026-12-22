"""완성본과 실제 답변을 견주는 기록."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "shared" / "scripts")]

import eval_answer_match as match  # noqa: E402
import make_answer  # noqa: E402
import run_evals as ev  # noqa: E402

BUILT = "> 책임 안내\n\n**확인 필요**\n- [확인 필요] 학교 이름"


def result_event(text: str, listed: bool = False) -> dict:
    content = [{"type": "text", "text": text}] if listed else text
    return {"type": "user", "message": {"content": [{"type": "tool_result", "content": content}]}}


def test_marks_are_the_same_as_the_tool():
    assert (match.BEGIN, match.END) == (make_answer.BEGIN, make_answer.END)


@pytest.mark.parametrize(("answer", "state"), [
    (BUILT, match.SAME), (BUILT + "\n", match.SAME), (BUILT.replace("\n\n", "\n"), match.SPACES),
    ("만들었습니다.\n" + BUILT, match.DIFFERENT), (BUILT.replace("[확인 필요] ", ""), match.DIFFERENT)])
def test_states(answer, state):
    assert match.match_answer(BUILT, answer)["state"] == state


def test_no_tool_is_its_own_state():
    assert match.match_answer("", "답변")["state"] == match.UNUSED


@pytest.mark.parametrize("listed", [True, False])
def test_stream_keeps_the_last_built_answer(listed):
    state = ev.StreamState()
    for text in ("먼저 것", BUILT):
        ev.consume_event(state, result_event(f"RESULT: PASS\n{match.BEGIN}\n{text}\n{match.END}\n", listed))
    ev.consume_event(state, {"type": "result", "result": BUILT})
    assert ev.finish_output(state, False, 1.0, 10).built_answer == BUILT


@pytest.mark.parametrize("listed", [True, False])
def test_stream_counts_how_often_the_tool_sent_it_back(listed):
    """도구가 완성본을 내지 않고 되돌려 보낸 횟수. 안내문을 읽은 것이나 다른 검사 도구의 FIX는 세지 않는다."""
    sent_back = make_answer._fix(["고칠 곳", "둘째 줄\n이어진 글"], ["자리 1: ○점"])
    state = ev.StreamState()
    for text in (sent_back, "RESULT: FIX (2) 문항 점검", "`RESULT: FIX`면 알린 곳을 고쳐 다시 돌린다", "끝(1)\n" + sent_back, f"{match.BEGIN}\n{BUILT}\n{match.END}"):
        ev.consume_event(state, result_event(text, listed))
    ev.consume_event(state, {"type": "result", "result": BUILT})
    assert ev.finish_output(state, False, 1.0, 10).sent_back == (("고칠 곳", "둘째 줄\n이어진 글"),) * 2


def test_summary_tells_the_number_of_returns():
    rows = [{"skill": "rubric", "id": number, "run": 1, "answer_tool": {**match.match_answer(BUILT, BUILT), "sent_back": count, "sent_back_notes": [["고칠 곳"]] * count}}
            for number, count in ((1, 0), (2, 3))]
    text = "\n".join(match.match_markdown(rows))
    assert "되돌려 보낸 횟수: 모두 3번, 한 번에 통과 1/2" in text and "rubric #2 (실행 1): 3번" in text and "rubric #1 (실행 1)" not in text


def test_summary_lists_only_what_differs():
    rows = [{"skill": "rubric", "id": 1, "run": 1, "answer_tool": match.match_answer(BUILT, BUILT)},
            {"skill": "rubric", "id": 2, "run": 1, "answer_tool": match.match_answer("", "답")}]
    text = "\n".join(match.match_markdown(rows))
    assert "같음 1" in text and "rubric #2" in text and "rubric #1" not in text


def call_event(call_id, command, tool="Bash"):
    return {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": call_id, "name": tool, "input": {"command": command}}]}}


def reply(call_id, text):
    return {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": call_id, "content": text}]}}


def test_commands_and_replies_are_kept_whole():
    """명령이 160자에서 잘려 학습지 2가 왜 되돌아갔는지 알 수 없었다. 채점에 넘기는 tool_calls는 그대로 짧게 둔다."""
    long = "python scripts/make_answer.py --skill worksheet --ask " + '"1: 차시" ' * 60
    sent_back, denied = make_answer._fix(["고칠 곳 " + "가" * 900], []), "Claude requested permissions to use PowerShell, but you haven't granted it yet."
    state = ev.StreamState()
    for event in (call_event("a", long, "PowerShell"), reply("a", denied), call_event("x", "ls"), reply("x", "목록"), call_event("b", long), reply("b", sent_back),
                  call_event("c", long), reply("c", f"RESULT: PASS\n{match.BEGIN}\n{BUILT}\n{match.END}"), {"type": "result", "result": BUILT}):
        ev.consume_event(state, event)
    calls = ev.finish_output(state, False, 1.0, 10).answer_commands
    assert [(call["tool"], call["command"]) for call in calls] == [("PowerShell", long), ("Bash", long), ("Bash", long)]
    assert [call["result"] for call in calls] == [denied, sent_back.strip(), "RESULT: PASS"]
    assert all(len(call) < 260 for call in state.tool_calls)


# ── 잘린 출력 (수행평가 1·2회차가 앞선 완성본과 견줘져 "다름"이 되었다, 2026-12-18) ──

WHOLE = f"{make_answer.GIVE}\n{match.BEGIN}\n{BUILT}\n{match.END}"
RUN = "python scripts/make_answer.py --skill rubric 답변.txt"


def played(*pairs):
    state = ev.StreamState()
    for number, (command, text) in enumerate(pairs):
        ev.consume_event(state, call_event(str(number), command))
        ev.consume_event(state, reply(str(number), text))
    ev.consume_event(state, {"type": "result", "result": BUILT})
    out = ev.finish_output(state, False, 1.0, 10)
    return match.match_answer(out.built_answer, BUILT, out.cut_answer)["state"]


@pytest.mark.parametrize("pairs,state", [
    ([(RUN, WHOLE)], match.SAME), ([(RUN, WHOLE.replace("학교", "옛")), (RUN + " | head -24", WHOLE[:-30])], match.FILTERED),
    ([(RUN + " | head -1", make_answer.GIVE)], match.FILTERED), ([(RUN + " | tail -3", WHOLE[-40:])], match.FILTERED), ([(RUN + " > 답.md", "")], match.FILTERED),
    ([(RUN + " | head -24", WHOLE[:-30]), (RUN, WHOLE)], match.SAME), ([(RUN, WHOLE), (RUN + " --help", "usage: make_answer.py")], match.SAME),
    ([(RUN, WHOLE), ("python scripts/make_answer.py --places 표.hwpx", "찾은 자리 없음")], match.SAME), ([(RUN, WHOLE), (RUN, make_answer._fix(["고칠 곳"], []))], match.SAME),
    ([(RUN, WHOLE), ("cat 답변.txt", "== 종류 ==")], match.SAME)])
def test_cut_output_is_not_counted_as_same(pairs, state):
    assert played(*pairs) == state


def test_blocked_run_is_not_a_cut_output():
    state = ev.StreamState()
    ev.consume_event(state, call_event("a", RUN, "PowerShell"))
    denied = reply("a", "requires approval")
    denied["message"]["content"][0]["is_error"] = True
    ev.consume_event(state, denied)
    assert not state.cut_answer


@pytest.mark.parametrize("command,name", [
    ("python s/make_answer.py --skill rubric 답변.txt --files 표.hwpx", "답변.txt"), ("W=작업; python s/make_answer.py --skill rubric $W/답변.txt", "$W/답변.txt"),
    ('$w="작업"\npython s/make_answer.py --skill rubric "$w/답변.txt" | head -3', "$w/답변.txt")])
def test_draft_is_kept_as_it_was(tmp_path, command, name):
    """다음 명령이 글을 고쳐도 그때의 글이 남아, 다시 돌려 견줄 수 있다."""
    for folder in (tmp_path, tmp_path / "작업"):
        folder.mkdir(exist_ok=True)
        (folder / "답변.txt").write_text("처음 글", encoding="utf-8")
    state = ev.StreamState(folder=tmp_path)
    for event in (call_event("a", command), reply("a", WHOLE)):
        ev.consume_event(state, event)
    for folder in (tmp_path, tmp_path / "작업"):
        (folder / "답변.txt").write_text("고친 글", encoding="utf-8")
    ev.consume_event(state, reply("b", "다른 결과"))
    assert state.answer_commands[0]["inputs"] == {name: "처음 글"}


def test_unreadable_draft_is_recorded_as_empty(tmp_path):
    assert match.read_inputs("python make_answer.py --skill rubric 없음.txt", tmp_path) == {"없음.txt": ""}


def test_git_bash_tmp_is_read(tmp_path, monkeypatch):
    """수행평가 1회차의 글은 /tmp 아래에 있었다."""
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    (tmp_path / "Temp/rubricwork").mkdir(parents=True)
    (tmp_path / "Temp/rubricwork/답변.txt").write_text("글", encoding="utf-8")
    command = "W=/tmp/rubricwork; python make_answer.py --skill rubric $W/답변.txt"
    assert match.read_inputs(command, tmp_path / "다른곳") == {"$W/답변.txt": "글"}


def test_filtered_output_is_counted_as_our_problem():
    """r51 바132: 도구 출력을 걸러 봐 견줄 수 없는 실행은 "확인 못 함"이 아니라 우리 쪽 문제("출력 거름")로 센다."""
    rows = [{"skill": "rubric", "id": 3, "run": 2, "answer_tool": match.match_answer(BUILT, "답", cut=True)},
            {"skill": "rubric", "id": 4, "run": 1, "answer_tool": match.match_answer(BUILT, BUILT.replace("학교", "옛"))},
            {"skill": "rubric", "id": 5, "run": 1, "answer_tool": match.match_answer(BUILT, BUILT)}]
    assert rows[0]["answer_tool"]["state"] == match.FILTERED != match.UNSURE
    text = "\n".join(match.match_markdown(rows))
    assert "출력 거름 1" in text and "우리 쪽 문제로 세는 실행(다름·출력 거름): 2" in text and "rubric #3 (실행 2): 출력 거름" in text, text


def test_reading_the_tool_source_after_a_pass_is_not_a_filtered_run():
    """독립 검토(r51): 완성본을 낸 뒤 소스를 읽은 명령은 make_answer 실행이 아니다."""
    assert played((RUN, WHOLE), ("Get-Content scripts/make_answer.py -TotalCount 40", "import argparse")) == match.SAME
    assert match.tool_commands(call_event("x", "python -m pytest scripts/test_make_answer.py | tail -3")) == []

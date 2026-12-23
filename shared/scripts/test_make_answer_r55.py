"""r55 (main 지시, r54 목록 3·4번): 학생부 '판단' 칸 면제를 좁히고, 저장한 답변(--check)도 메모와 대조한다."""
from test_make_answer import record, run  # noqa: F401  (run은 pytest 도구)
from test_make_answer_review import rows


def judged(run, text, reason, memo=None):  # noqa: F811
    table = rows(("1", text.rstrip(".")))
    return run("subject-record", record(문장=f"[학생A, 국어 세특]\n{text}", 판단=reason, **{"근거 표": table}), memo=memo or f"학생A: {text}")


def test_prior_error_cannot_be_judged_away(run):  # noqa: F811
    """메모에 '잘못된 곳을 찾아 고쳤음'이 있어도 '판단' 칸으로 둘 수 없다. 바140이 다시 새는 길이었다."""
    code, out = judged(run, "검산하면서 자기 풀이의 잘못된 곳을 찾아 수정함.", "잘못: 메모에 있는 말입니다\n풀이의 잘못된 곳을 찾아 수정함: 메모에 있는 말입니다")
    assert code == 1 and "고치기 전의 잘못" in out, out


def test_prohibited_topics_that_cannot_be_lesson_content_cannot_be_judged_away(run):  # noqa: F811
    code, out = judged(run, "교내 토론 대회에서 반론을 맡아 근거를 정리함.", "대회: 수업 안에서 한 토론이라 그대로 둡니다")
    assert code == 1, out


def test_lesson_content_word_in_the_memo_can_still_be_judged(run):  # noqa: F811
    assert judged(run, "병원 놀이의 대본을 작성함.", "병원 놀이: 역할놀이의 배경이라 그대로 둡니다")[0] == 0
    assert judged(run, "따돌림을 다룬 소설의 인물 관계를 표로 정리함.", "따돌림: 소설의 소재라 그대로 둡니다")[0] == 0


def test_judgement_needs_the_word_in_the_memo(run):  # noqa: F811
    text = "병원 놀이의 대본을 작성함."
    code, out = judged(run, text, "병원 놀이: 역할놀이의 배경이라 그대로 둡니다", memo="학생A: 역할놀이 대본을 작성함.")
    assert code == 1, out


def test_saved_answer_is_checked_against_the_memo(run, tmp_path):  # noqa: F811
    """저장한 학생부 답변(--check)도 --memo를 주면 조립할 때와 같이 메모에 없는 말을 막는다 (r54 목록 4번)."""
    from test_make_answer import MEMO, SENTENCE, answer
    code, out = run("subject-record", record(), memo=MEMO)
    assert code == 0, out
    saved = tmp_path / "저장.md"
    saved.write_text(answer(out), encoding="utf-8")
    assert run("subject-record", None, "--check", str(saved), memo=MEMO)[0] == 0
    saved.write_text(answer(out).replace(SENTENCE, SENTENCE.rstrip(".") + "하며 책임감이 강한 모습을 보임."), encoding="utf-8")
    assert run("subject-record", None, "--check", str(saved))[0] == 0          # 메모 없이는 문장 점검만
    code, out = run("subject-record", None, "--check", str(saved), memo=MEMO)
    assert code == 1 and "책임감" in out, out


def test_documents_still_refuse_a_memo_with_check(run, tmp_path):  # noqa: F811
    saved = tmp_path / "저장.md"
    saved.write_text("답변", encoding="utf-8")
    code, out = run("rubric", None, "--check", str(saved), memo="메모")
    assert code != 0, out


def test_process_first_line_is_caught_by_form_not_by_word():
    """r54 목록 6번: 첫 줄의 작업 설명을 낱말 목록이 아니라 꼴로 본다. 약속과 계획 내용은 아니다."""
    from answer_rules import PROCESS
    for line in ("결과물을 만들어 드렸습니다.", "채점기준표를 완성했습니다.", "평가 계획을 준비했습니다.", "수업안을 작성하였습니다.",
                 "문항을 구성해 두었습니다.", "학습지를 만들었습니다.", "점검을 마쳤습니다."):
        assert PROCESS.search(line), line
    for line in ("양식이 없으면 기본 구성으로 초안을 만들어 드립니다.", "서평은 집이 아니라 수업 시간에 완성합니다.",
                 "양식도 지금 계획대로는 만들어 드리지 않는 게 맞습니다."):
        assert not PROCESS.search(line), line
    assert not PROCESS.search("2번과 3번은 한두 줄만 알려 주시면 문장을 더 구체적으로 보완하겠습니다.")

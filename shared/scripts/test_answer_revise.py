"""이미 쓴 초안 고치기(answer_revise.py). 이름과 내용은 모두 지어낸 것이다.

REVISE_CASES와 REVISE_CONTENT는 test_make_answer_notes.py가 다른 알림 사례와 함께 돌린다."""

import pytest

import make_answer

OLD = "토론 자료를 표로 정리하는 활동을 진행함을 가짐. 상대 근거의 빠진 조건 두 가지를 찾아 질문함."
NEW = "토론 자료를 표로 정리함. 상대 근거의 빠진 조건 두 가지를 찾아 질문함."
HEAD = "| 초안 | 고친 글 | 까닭 |\n|---|---|---|\n"
ROW = "| 정리하는 활동을 진행함을 가짐 | 정리함 | 번역투를 줄임 |"
SECOND = " 상대 근거의 빠진 조건 두 가지를 찾아 질문함."


def revise(new=NEW, old=OLD, rows=ROW, memo=None, skill="subject-record", label="학생A, 국어 세특", said="다듬어 줘", **sections):
    """고침 답변 한 건. old가 None이면 초안 파일을 주지 않는다."""
    given = {"종류": "고침", "요청": said, "문장": f"[{label}]\n{new}", "바꾼 곳": HEAD + rows if rows else None, "확인 필요": "- 없음",
             **{name.replace("_", " "): text for name, text in sections.items()}}
    return {"skill": skill, "memo": memo, "old": old, "sections": {name: text for name, text in given.items() if text is not None}}


MEMO = "학생A: 토론 자료를 표로 정리함. 상대 근거의 빠진 조건 두 가지를 찾아 질문함"
TAUGHT = "표를 써 보라는 교사의 권유에 토론 자료를 표로 정리함."
LONG = "토론 자료를 표로 정리함. 토론 자료를 표로 정리한 뒤 상대 근거의 빠진 조건을 찾아 질문함."
SHORT = "토론 자료를 표로 정리한 뒤 상대 근거의 빠진 조건을 찾아 질문함."
LONG_ROW = "| 토론 자료를 표로 정리함 | 뺌 | 다음 문장과 되풀이됨 |"
ASK = "- 문장 1: 표에는 어떤 항목을 넣었나요?"
REVISE_CASES = {
    "revise_no_old": (revise(old=None), revise()),
    "revise_labels": (revise(old=f"[학생B, 국어 세특]\n{OLD}"), revise(old=f"[학생A, 국어 세특]\n{OLD}")),
    "revise_table": (revise(rows="| 정리함 | 번역투 |"), revise()),
    "revise_old_phrase": (revise(rows=ROW + "\n| 자료를 나열함 | 정리함 | 말을 줄임 |"), revise()),
    "revise_new_phrase": (revise(rows=ROW.replace("| 정리함 |", "| 간추림 |")), revise()),
    "revise_why": (revise(rows=ROW.replace("번역투를 줄임", "줄임")), revise()),
    "revise_stronger": (revise(NEW.replace("표로", "스스로 표로")), revise()),
    "revise_made_up": (revise("토론 자료를 표로 정리해 발표력이 향상됨." + SECOND, rows="| 정리하는 활동을 진행함을 가짐 | 정리해 발표력이 향상됨 | 결과를 더함 |"), revise()),
    "old_only_revise": ({**(AG := revise(NEW, OLD)), "sections": {"종류": "안내", "본문": "초안을 살펴보았습니다."}}, revise()),
    "revise_left_out": (revise("영어 기사를 읽고 주장을 정리함.", SC := "토익 900점을 받고 영어 기사를 읽고 주장을 정리함.", SCR := "| 토익 900점을 받고 영어 기사를 | 영어 기사를 | 어학 점수는 적을 수 없음 |"),
                        revise("영어 기사를 읽고 주장을 정리함.", SC, SCR, 뺀_내용="- 공인어학시험 점수")),
    "revise_shared": (revise(TWO := "자료를 표로 정리함.\n[학생B, 국어 세특]\n시의 말투를 비교함.", TWO_OLD := "[학생A, 국어 세특]\n자료를 표로 정리함. 친구의 물음에 예시를 들어 답함.\n[학생B, 국어 세특]\n시의 말투를 비교함. 친구의 물음에 예시를 들어 답함.",
                             TR := "| 친구의 물음에 예시를 들어 답함 | 뺌 | 학생A는 다른 과목의 일임 |"), revise(TWO, TWO_OLD, TR + "\n" + TR.replace("학생A", "학생B"))),
    "revise_added": (revise(A := "토론 자료를 표로 정리함. 친구의 물음에 예시를 들어 답함.", "토론 자료를 표로 정리함.", None, AM := "학생A: 토론 자료를 표로 정리함. 친구의 물음에 예시를 들어 답함"),
                     revise(A, "토론 자료를 표로 정리함.", "| 표로 정리함 | 친구의 물음에 예시를 들어 답함 | 메모의 장면을 더함 |", AM)),
    "revise_teacher_deed": (revise(C := "상자 뚜껑을 열고 종이에 눈금을 그린 뒤 단추를 눈금마다 놓음.", C, None, DEED := "학생A: 단추를 눈금마다 놓음. 상자 뚜껑을 열고 종이에 눈금을 그린 사람은 교사인 나였음."),
                            revise(C2 := "교사가 종이에 그려 둔 눈금마다 단추를 놓음.", C, "| 상자 뚜껑을 열고 종이에 눈금을 그린 뒤 단추를 눈금마다 놓음 | 교사가 종이에 그려 둔 눈금마다 단추를 놓음 | 메모에는 교사가 그렸다고 함 |", DEED)),
    "revise_swapped": (revise(S := "붉은 상자에 씨앗 다섯 개를, 푸른 상자에 씨앗 두 개를 담음.", S, None, SEED := "학생A: 붉은 상자에는 씨앗 2개, 푸른 상자에는 5개를 담음"),
                       revise(S2 := "붉은 상자에 씨앗 두 개를, 푸른 상자에 씨앗 다섯 개를 담음.", S, "| 씨앗 다섯 개를, 푸른 상자에 씨앗 두 개를 | 씨앗 두 개를, 푸른 상자에 씨앗 다섯 개를 | 메모와 수가 뒤바뀜 |", SEED)),
    "revise_lost_word": (revise("학급 회의에서 순서를 칠판에 적음.", V := "학급 회의에서 투표로 순서를 칠판에 적는 활동을 진행함.", "| 적는 활동을 진행함 | 적음 | 말만 다듬음 |"),
                         revise("학급 회의에서 투표로 순서를 칠판에 적음.", V, "| 적는 활동을 진행함 | 적음 | 말만 다듬음 |")),
    "revise_lost_cause": (revise("모둠 발표에서 그래프의 이해를 돕고자 가로축의 뜻을 예를 들어 설명함.", CAUSE := "모둠 발표에서 친구들이 그래프를 어려워하자 가로축의 뜻을 예를 들어 설명해 줌.", "| 친구들이 그래프를 어려워하자 | 그래프의 이해를 돕고자 | 말만 다듬음 |"),
                          revise(CAUSE_KEPT := "모둠 발표에서 친구들이 그래프를 어려워하자 가로축의 뜻을 예를 들어 설명함.", CAUSE, "| 설명해 줌 | 설명함 | 말만 다듬음 |")),
    "revise_stiff": (revise("상대의 위치를 고려하는 모습을 보임.", K := "상대의 위치를 고려하는 모습을 보여 줌.", "| 모습을 보여 줌 | 모습을 보임 | 말만 다듬음 |"),
                     revise("상대의 위치를 고려함.", K, "| 고려하는 모습을 보여 줌 | 고려함 | 말만 다듬음 |")),
    "revise_ask_needless": (revise(NEW, G := OLD + " 전시 기획에 관심을 보임.", G_ROW := ROW + "\n| 전시 기획에 관심을 보임 | 뺌 | 본 장면이 없음 |", 확인_필요="- 문장 1: 전시 기획에 관심을 보인 행동을 보셨나요?"), revise(NEW, G, G_ROW)),
    "revise_negation": (revise("투표 결과에 따라 제안을 채택함.", N := "투표 결과에 따라 제안을 채택하지 않음.", "| 채택하지 않음 | 채택함 | 말만 다듬음 |"), revise(N, N, None)),
    "revise_against_memo": (revise(B := "학생이 안내판을 붙임.", B, None, "학생A: 안내판은 교사가 붙였음. 학생은 안내판을 붙이지 않았음."),
                            revise(B2 := "안내판에 넣을 말을 정함.", B2 + " 안내판을 붙임.", "| 안내판을 붙임 | 뺌 | 메모에는 교사가 붙였다고 함 |", "학생A: 안내판에 넣을 말을 정함. 안내판은 교사가 붙였음. 학생은 안내판을 붙이지 않았음.")),
    "revise_new": (revise(NEW.replace("정리함", "정리하고 친구에게 나누어 줌")), revise()),
    "revise_new_many": (revise("도서관 신문 기사에서 통계 그림을 골라 토론 자료를 표로 정리함." + SECOND), revise()),
    "revise_lost": (revise("토론 자료를 표로 정리함."), revise("토론 자료를 표로 정리함.", rows=ROW + "\n| 상대 근거의 빠진 조건 두 가지를 찾아 질문함 | 뺌 | 다른 과목에서 한 일임 |")),
    "revise_silent": (revise(rows=None), revise()),
    "revise_not_in_memo": (revise(OLD2 := "토론 자료를 매번 표로 정리함.", OLD2, None, MEMO), revise("토론 자료를 표로 정리함.", OLD2, "| 매번 표로 | 표로 | 메모에 횟수가 없음 |", MEMO)),
    "revise_teacher": (revise("토론 자료를 표로 정리함.", TAUGHT, "| 표를 써 보라는 교사의 권유에 | 뺌 | 말을 줄임 |"), revise(TAUGHT, TAUGHT, None)),
    "revise_joint": (revise(JNEW := "공동교육과정, 도자 공예 입문(17시간)을 이수함. 유약의 농도를 바꾸어 색을 견줌.", JOLD := "공동교육과정, 도자 공예 입문(17시간)을 이수함. 유약의 농도를 바꾸어 색을 견주는 능력이 향상됨.", "| 견주는 능력이 향상됨 | 견줌 | 말만 다듬음 |"),
                     revise(JOLD, JOLD, None)),
    "revise_reason": (revise(NEW, NEW, None, MEMO + "\n학생A: 말로만 하면 상대가 놓칠 것 같아서 표를 고름"), revise(NEW, NEW, None, MEMO + "\n학생A: 말로만 하면 상대가 놓칠 것 같아서 표를 고름", 쓰지_않은_메모="- 말로만 하면 상대가 놓칠 것 같아서 표를 고름: 교사가 말만 다듬어 달라고 함")),
    "revise_hearsay": (revise("친구들이 고마워함.", "친구들이 고마워했다고 전함.", "| 고마워했다고 전함 | 고마워함 | 말을 줄임 |"),
                       revise("친구들이 고마워함.", "친구들이 고마워했다고 전함.", "| 고마워했다고 전함 | 고마워함 | 말을 줄임 |", 확인_필요="- 문장 1: 고마워하는 모습을 직접 보셨나요?")),
    "revise_long": (revise(LONG, LONG, None, said="40자로 줄여 줘"), revise(SHORT, LONG, LONG_ROW, said="40자로 줄여 줘")),
    "revise_not_short": (revise(LONG, LONG, None, said="줄여 줘"), revise(SHORT, LONG, LONG_ROW, said="줄여 줘")),
    "revise_ask_place": (revise(확인_필요="- 표에는 어떤 항목을 넣었나요?"), revise(확인_필요=ASK)),
}
_KEPT = ((NEW, "| 정리하는 활동을 진행함을 가짐 | 정리함 |"), ())
REVISE_CONTENT = {
    **{key: _KEPT for key in REVISE_CASES}, "revise_joint": ((JOLD, "초안 그대로 두었습니다"), ()),
    "revise_left_out": (("| 기재할 수 없는 대목 | 영어 기사를 |",), ("900점",)), "revise_shared": (("학생B는 다른 과목",), ()), "revise_added": ((A, "메모의 장면을 더함"), ()), "revise_teacher_deed": ((C2,), ()), "revise_swapped": ((S2, "메모와 수가 뒤바뀜"), ()), "revise_lost_word": (("투표로 순서를",), ()), "revise_lost_cause": ((CAUSE_KEPT, "| 설명해 줌 | 설명함 | 말만 다듬음 |"), ()), "revise_stiff": (("위치를 고려함.",), ()),
    "revise_ask_needless": ((NEW, "본 장면이 없음"), ("보셨나요",)), "revise_negation": ((N, "고칠 곳이 없습니다"), ()), "revise_against_memo": ((B2, "메모에는 교사가"), ()),
    "revise_lost": (("**바꾼 곳**", "다른 과목에서 한 일임"), ()), "revise_not_in_memo": (("메모에 횟수가 없음",), ()),
    "revise_teacher": ((TAUGHT, "고칠 곳이 없습니다"), ("**바꾼 곳**",)), "revise_reason": ((NEW, "그대로 두었습니다"), ("놓칠 것",)), "revise_hearsay": (("직접 보셨나요",), ()), "revise_long": ((SHORT, "고치기 전 "), ()),
    "revise_not_short": ((SHORT, "고치기 전 "), ()), "revise_ask_place": ((NEW, "문장 1: 표에는"), ()),
}


@pytest.fixture
def play(tmp_path, capsys):
    def call(case):
        def write(name, text):
            (tmp_path / name).write_text(text, encoding="utf-8")
            return str(tmp_path / name)
        body = "\n".join(f"== {name} ==\n{text}" for name, text in case["sections"].items())
        args = [write("답변.txt", body), "--skill", case["skill"], "--old", write("초안.txt", case["old"])]
        code = make_answer.main(args + (["--memo", write("메모.txt", case["memo"])] if case["memo"] else []))
        return code, capsys.readouterr().out
    return call


def _answer(out):
    return out.split(make_answer.BEGIN + "\n", 1)[1].split("\n" + make_answer.END, 1)[0]


def test_good_draft_is_left_as_it_is_even_with_the_teachers_own_words(play):
    """교사의 말투("짚고", "글로 씀")와 따옴표를 규칙에 맞추려고 바꾸지 않는다 (지금 모습 7번)."""
    draft = "토론에서 '교내 휴대전화' 논제의 반대 측을 맡아 설문의 허점을 짚고 반박함. 토론 뒤 절충안을 글로 씀."
    code, out = play(revise(draft, draft, None))
    assert code == 0, out
    assert "고칠 곳이 없습니다" in out and "근거 표" not in out and "교사 메모" not in out


def test_banned_facts_stop_even_in_an_untouched_sentence(play):
    draft = "교내 영어 말하기 대회에서 금상을 수상함."
    assert play(revise(draft, draft, None))[0] == 1


def test_banned_facts_are_told_by_kind_only(play):
    old = "토익 850점을 받음. 토론 자료를 표로 정리함. 서울대학교 의과대학에 진학하고자 노력함."
    code, out = play(revise("토론 자료를 표로 정리함.", old, None, 뺀_내용="- 공인어학시험\n- 특정 대학명과 지원 목표"))
    assert code == 0, out
    assert "850" not in _answer(out) and "서울대" not in _answer(out) and "공인어학시험:" in out


def test_changing_a_banned_kind_does_not_excuse_a_lost_fact(play):
    code, out = play(revise("토론 자료를 표로 정리함.", 뺀_내용="- 수상 실적"))
    assert code == 1 and "사라짐" in out


def test_answer_shows_sizes_before_and_after(play):
    code, out = play(revise())
    assert code == 0, out
    assert "고치기 전 54자" in out and "고친 뒤 41자" in out and "2문장 가운데 1문장은 그대로" in out


def test_spacing_and_verb_forms_are_not_new_words(play):
    old = "풀이를 알려주기보다는 이해한 곳을 먼저 묻는 것으로 도움을 제공함."
    new = "풀이를 알려 주기보다 이해한 곳을 먼저 물으며 도움."
    code, out = play(revise(new, old, "| 묻는 것으로 도움을 제공함 | 물으며 도움 | 돌려 말한 끝맺음을 줄임 |"))
    assert code == 0, out
    assert "초안에 없던 낱말" not in out


def test_reworded_words_are_shown_to_the_teacher(play):
    code, out = play(revise(NEW.replace("정리함", "요약함"), rows="| 정리하는 활동을 진행함을 가짐 | 요약함 | 번역투를 줄임 |"))
    assert code == 0, out
    assert "초안에 없던 낱말: 요약함" in out


def test_a_number_may_not_change(play):
    code, out = play(revise(NEW.replace("두 가지", "3가지"), rows=ROW + "\n| 두 가지 | 3가지 | 말을 줄임 |"))
    assert code == 1 and "'3" in out


def test_answers_to_questions_become_evidence(play):
    memo = "교사 답: 표에 근거와 출처를 나누어 적음"
    new = "토론 자료를 근거와 출처로 나누어 표로 정리함." + SECOND
    code, out = play(revise(new, memo=memo, rows="| 토론 자료를 표로 정리하는 활동을 진행함을 가짐 | 근거와 출처로 나누어 표로 정리함 | 답해 주신 사실을 넣음 |"))
    assert code == 0, out


def test_two_students_are_checked_against_their_own_draft(play):
    old = f"[학생A, 국어 세특]\n{OLD}\n[학생B, 국어 세특]\n지도를 그려 발표함."
    case = revise(old=old)
    case["sections"]["문장"] = f"[학생A, 국어 세특]\n{NEW}\n[학생B, 국어 세특]\n토론 자료를 표로 정리함."
    code, out = play(case)
    assert code == 1 and "학생B" in out and "지도를 그려" in out


def test_old_option_is_only_for_record_skills(capsys):
    assert make_answer.main(["없음.txt", "--skill", "worksheet", "--old", "없음.txt"]) != 0


def test_same_draft_with_a_question_does_not_say_it_is_finished(play):
    draft = "번호를 보고 꽂자고 제안함."
    code, out = play(revise(draft, draft, None, 확인_필요="- 문장 1: 번호를 고른 까닭은 무엇이었나요?"))
    assert code == 0, out
    assert "지금 있는 사실로는" in out and "그대로 두었습니다" not in out


def test_answer_to_a_question_is_not_a_memo_to_compare_with(play):
    draft = "꾸준히 번호를 보고 꽂자고 제안함."
    new = "색 이름이 닳아서 안 보인다며 꾸준히 번호를 보고 꽂자고 제안함."
    code, out = play(revise(new, draft, "| 번호를 보고 | 색 이름이 닳아서 안 보인다며 꾸준히 번호를 보고 | 답해 주신 까닭을 넣음 |", memo="교사 답: 색 이름이 닳아서 안 보임"))
    assert code == 0, out


def test_plain_words_of_the_draft_are_not_asked_when_a_memo_is_given(play):
    draft = "점심 방송을 준비하며 소리의 크기를 맞춤."
    code, out = play(revise(draft, draft, None, memo="학생A: 두 사람의 목소리를 녹음함"))
    assert code == 0, out


def test_words_of_the_memo_in_another_form_are_not_new(play):
    memo = "학생A: 창을 낸 종이는 내가 건네며 가려 보라고 함. 카드를 나눠 붙임"
    new = "교사가 건넨 종이로 가려 보라는 권유에 주변을 가림. 카드를 나누어 붙임."
    code, out = play(revise(new, "주변을 가리는 방법을 고안함. 카드를 붙임.", "| 방법을 고안함 | 교사가 건넨 종이로 | 메모에 맞춤 |\n| 카드를 붙임 | 카드를 나누어 붙임 | 메모의 사실을 더함 |", memo))
    assert "건넨" not in out.split("초안에 없던 낱말")[-1] if "초안에 없던 낱말" in out else True
    assert code == 0, out


def test_own_word_of_the_teacher_may_stay_in_a_changed_sentence(play):
    code, out = play(revise("녹이 스는 까닭을 설명함.", "녹이 스는 까닭을 설명하는 활동을 진행함을 가짐.", "| 설명하는 활동을 진행함을 가짐 | 설명함 | 번역투를 줄임 |"))
    assert code == 0, out


def test_nothing_to_ask_leaves_no_empty_section(play):
    code, out = play(revise(확인_필요=None))
    assert code == 0, out
    assert "확인 필요**" not in out and "그 외 통과" not in out


def test_saved_revised_answer_passes_the_check(play, tmp_path):
    draft = "설문의 허점을 짚고 반박함."
    code, out = play(revise(draft, draft, None))
    path = tmp_path / "저장.md"
    path.write_text(_answer(out), encoding="utf-8")
    assert make_answer.main(["--skill", "subject-record", "--check", str(path)]) == 0


@pytest.mark.parametrize("old, new, row", [
    ("안내판을 만들어 붙임.", "안내판을 만들어 붙여 분리배출이 잘됨.", "| 안내판을 만들어 붙임 | 안내판을 만들어 붙여 분리배출이 잘됨 | 결과를 더함 |"),
    ("실험에 참여함. 부스 운영에 참여함.", "실험에 참여함. 실험을 바탕으로 부스를 운영함.", "| 부스 운영에 참여함 | 실험을 바탕으로 부스를 운영함 | 흐름을 이음 |"),
    ("친구 두 명이 낸 질문 세 개를 표로 정리함.", "친구 세 명이 낸 질문 두 개를 표로 정리함.", "| 친구 두 명이 낸 질문 세 개를 | 친구 세 명이 낸 질문 두 개를 | 말만 다듬음 |"),
    ("창문을 닫음. 소리가 작아짐.", "창문을 닫아서 소리가 작아짐.", "| 창문을 닫음. 소리가 작아짐 | 창문을 닫아서 소리가 작아짐 | 말만 다듬음 |"),
    ("일주일에 두 번 물을 줌.", "일주일에 세 번 물을 줌.", "| 두 번 | 세 번 | 바로잡음 |"),
])
def test_writing_an_invented_fact_in_the_table_does_not_allow_it(play, old, new, row):
    code, out = play(revise(new, old, row))
    assert code == 1 and "바꾼 곳에 적어도 쓸 수 없음" in out, out


def test_the_same_count_in_digits_is_not_a_new_fact(play):
    code, out = play(revise("질문 두 개를 만듦.", "질문을 만드는 활동을 함.", "| 만드는 활동을 함 | 두 개를 만듦 | 메모의 수를 더함 |", "학생A: 질문 2개 만듦"))
    assert code == 0, out


def test_quotation_marks_of_the_draft_may_stay_in_a_changed_sentence(play):
    old = "'급식 순서'를 주제로 토론하는 활동을 진행함을 가짐."
    code, out = play(revise("'급식 순서'를 주제로 토론함.", old, "| 토론하는 활동을 진행함을 가짐 | 토론함 | 번역투를 줄임 |"))
    assert code == 0, out


def test_rows_that_only_smooth_words_are_listed_too(play):
    old = "표로 정리하는 활동을 진행함을 가짐. 매우 훌륭한 학생임. 빠진 조건을 찾는 것을 함."
    new = "표로 정리함. 빠진 조건을 찾음."
    rows = "| 정리하는 활동을 진행함을 가짐 | 정리함 | 말만 다듬음 |\n| 매우 훌륭한 학생임 | 뺌 | 받치는 장면이 없음 |\n| 찾는 것을 함 | 찾음 | 말만 다듬음 |"
    code, out = play(revise(new, old, rows))
    assert code == 0, out
    assert "곳 있습니다" not in out and "받치는 장면이 없음" in out
    assert "| 정리하는 활동을 진행함을 가짐 | 정리함 | 말만 다듬음 |" in out and "| 찾는 것을 함 | 찾음 | 말만 다듬음 |" in out


def test_calling_a_new_fact_only_words_still_shows_it(play):
    code, out = play(revise(NEW.replace("정리함", "요약함"), rows="| 정리하는 활동을 진행함을 가짐 | 요약함 | 말만 다듬음 |"))
    assert code == 0, out
    assert "| 요약함 |" in out


def test_one_row_may_cover_two_sentences(play):
    old = "지시약 실험에 참여함. 부스 운영에 참여함."
    row = "| 지시약 실험에 참여함. 부스 운영에 참여함 | 지시약 실험과 부스 운영에 참여함 | 말만 다듬음 |"
    code, out = play(revise("지시약 실험과 부스 운영에 참여함.", old, row))
    assert code == 0, out


def test_hearsay_may_be_kept_as_hearsay(play):
    old = "이러한 모습은 친구들에게 도움이 되었다고 전함. 자리를 정돈하는 것을 함."
    code, out = play(revise("이러한 모습은 친구들에게 도움이 되었다고 전함. 자리를 정돈함.", old, "| 정돈하는 것을 함 | 정돈함 | 말만 다듬음 |"))
    assert code == 0, out


def test_prize_events_are_told_without_taking_a_question(play):
    draft = "동아리 발표회에서 실험 결과를 발표함."
    code, out = play(revise(draft, draft, None, skill="activity-record", label="학생A, 동아리활동"))
    assert code == 0, out
    assert "시상이 있었다면" in out and "확인 필요**" not in out


def test_a_change_for_one_student_does_not_stop_another(play):
    old = "[학생A, 과학 세특]\n관찰 결과를 표로 정리함.\n[학생B, 과학 세특]\n달의 모양을 그림으로 기록함."
    new = "온도를 측정하고 관찰 결과를 표로 정리함.\n[학생B, 과학 세특]\n달의 모양을 그림으로 기록함."
    code, out = play(revise(new, old, "| 관찰 결과를 표로 정리함 | 온도를 측정하고 관찰 결과를 표로 정리함 | 메모의 관찰 대상을 더함 |", "학생A: 온도를 측정함.", label="학생A, 과학 세특"))
    assert code == 0, out


def test_a_fact_lost_outside_the_told_phrase_is_reported(play):
    code, out = play(revise("학급 회의에서 순서를 칠판에 적음.", "학급 회의에서 투표로 정한 순서를 칠판에 적는 활동을 진행함.", "| 적는 활동을 진행함 | 적음 | 말만 다듬음 |"))
    assert code == 1 and "투표로 정한" in out, out


def test_a_shortened_word_may_be_written_out(play):
    code, out = play(revise("찬성 의견과 반대 의견을 표로 정리함.", "찬반 의견을 표로 정리함.", "| 찬반 의견을 | 찬성 의견과 반대 의견을 | 줄임말을 풀어 씀 |"))
    assert code == 0, out


def test_what_cannot_be_written_is_not_repeated_in_the_table(play):
    old = "교외 글쓰기 대회에서 금상을 받음. 설명표 두 장을 씀."
    code, out = play(revise("설명표 두 장을 씀.", old, "| 교외 글쓰기 대회에서 금상을 받음 | 뺌 | 교외 수상은 적을 수 없음 |", skill="activity-record", label="학생A, 진로활동", 뺀_내용="- 수상 실적"))
    assert code == 0, out
    assert "금상" not in out and "| 기재할 수 없는 대목 | 뺌 |" in out


def test_a_new_answer_that_says_nothing_to_fix_is_not_a_revised_one():
    from answer_rules import REVISED
    assert not REVISED.search("검토 의견은 고칠 곳이 없습니다.")
    assert REVISED.search("고칠 곳이 없습니다. 초안을 그대로 두었습니다.") and REVISED.search("지금 있는 사실로는 고칠 곳이 없습니다. 아래")


STRIPS = "학생A: 한 겹 접은 끈과 두 겹 접은 끈을 따로 걸었음. 버틴 추는 각각 3개와 6개"


@pytest.mark.parametrize("new, wrong", [
    ("한 겹 접은 끈은 추 3개, 두 겹 접은 끈은 6개를 버팀.", False), ("한 겹 접은 끈은 추 6개, 두 겹 접은 끈은 3개를 버팀.", True),
    ("두 겹 접은 끈은 추 6개를 버티고 한 겹 접은 끈은 3개를 버팀.", False), ("두 겹 접은 끈과 한 겹 접은 끈이 추를 각각 3개와 6개 버팀.", True)])
def test_who_owns_each_of_two_counts(new, wrong):
    from answer_revise_facts import count_owners
    memo = STRIPS.replace("한 겹", "한 번").replace("두 겹", "두 번")
    new = new.replace("한 겹", "한 번").replace("두 겹", "두 번")
    assert count_owners(new, new, memo) == (["3개, 6개" if new.index("3개") < new.index("6개") else "6개, 3개"] if wrong else [], [])


def test_counts_nobody_can_match_are_asked_not_stopped(play):
    draft = "앞쪽 화면에 그림 4장, 뒤쪽 화면에 7장을 띄움."
    code, out = play(revise(draft, draft, None, "학생A: 화면에 그림을 띄움. 4장과 7장이었음"))
    assert code == 0, out
    assert "문장 1: 4장, 7장는" not in out and "각각 무엇의 수인가요" in out


def test_smoothing_words_is_not_reported_as_a_lost_word(play):
    old = "친구에게 자료를 활용하여 원리를 설명해 주는 것을 진행함. 결과를 그래프로 나타내는 것을 함."
    code, out = play(revise("친구에게 자료로 원리를 설명함. 결과를 그래프로 나타냄.", old, "| 자료를 활용하여 원리를 설명해 주는 것을 진행함 | 자료로 원리를 설명함 | 말만 다듬음 |\n| 나타내는 것을 함 | 나타냄 | 말만 다듬음 |"))
    assert code == 0, out


def test_stiff_words_of_the_teacher_stay_when_only_shortening():
    from answer_revise_facts import stiff_words
    assert not stiff_words("돕는 모습을 보임.", "돕는 모습을 보임.", "줄여 줘") and stiff_words("돕는 모습을 보임.", "돕는 모습을 보임.", "다듬어 줘")


def test_one_row_may_start_in_the_middle_of_two_sentences(play):
    old = "오전에 안내 글을 붙임. 오후에 장부를 확인함."
    code, out = play(revise("오전에 안내 글을 붙이고 오후에 장부를 확인함.", old, "| 붙임. 오후에 | 붙이고 오후에 | 두 문장을 이음 |", said="한 문장으로 이어 줘"))
    assert code == 0, out


def test_an_activity_named_in_the_request_is_not_a_new_fact(play):
    old = "나사를 구멍 자리에 놓는 것을 함."
    code, out = play(revise("시계 수리 체험에서 나사를 구멍 자리에 놓음.", old, "| 나사를 구멍 자리에 놓는 것을 함 | 시계 수리 체험에서 나사를 구멍 자리에 놓음 | 활동 이름을 더함 |", said="시계 수리 체험에서 한 일을 다듬어 줘"))
    assert code == 0, out


def test_no_need_to_do_may_be_written_as_not_done(play):
    old = "두 소리의 크기를 맞춤."
    new = "두 소리의 크기를 맞춤. 소리가 바뀌어도 단추를 만지지 않고 들음."
    code, out = play(revise(new, old, "| 크기를 맞춤 | 소리가 바뀌어도 단추를 만지지 않고 들음 | 답해 주신 결과를 넣음 |", "교사 답: 소리가 바뀌어도 단추를 만질 필요는 없이 들었어요"))
    assert code == 0, out


def test_the_kind_of_an_activity_and_its_doer_are_kept(play):
    code, out = play(revise("재판을 진행함.", "모의 재판을 진행함.", "| 모의 재판을 | 재판을 | 말만 다듬음 |", "학생A: 교사가 모의 재판을 진행함. 학생은 방청함."))
    assert code == 1 and "모의" in out and "교사가 했다고 적힌 일" in out, out


@pytest.mark.parametrize("new, old, wrong", [
    ("온도계는 6개, 온도조절기는 3개라고 기록함.", "온도계는 3개, 온도조절기는 6개라고 기록함.", True),
    ("구슬을 세어 3개는 파란 구슬, 6개는 빨간 구슬이라고 기록함.", "파란 구슬은 3개, 빨간 구슬은 6개로 기록함.", False)])
def test_similar_names_and_other_word_orders(new, old, wrong):
    from answer_revise_facts import count_owners
    assert bool(count_owners(old, new, "")[0]) is wrong


@pytest.mark.parametrize("new, old, rows, memo", [
    ("종이컵에 소금을 넣음.", "종이컵에 소금을 넣음.", None, "학생A: 교사가 종이컵에 소금을 넣음. 학생도 별도의 종이컵에 소금을 넣음."),
    ("짝과 소리를 녹음함.", "짝과 함께 소리를 녹음함.", "| 짝과 함께 | 짝과 | 말만 다듬음 |", None)])
def test_harmless_answers_are_not_stopped(play, new, old, rows, memo):
    code, out = play(revise(new, old, rows, memo))
    assert code == 0, out


def test_a_question_the_teacher_wanted_may_be_asked(play):
    old = "과학 수업에서 기구를 정리함. 현미경 렌즈를 분리하고 닦음."
    code, out = play(revise("과학 수업에서 기구를 정리함.", old, "| 현미경 렌즈를 분리하고 닦음 | 뺌 | 손질한 사람이 확인될 때까지 보류함 |", said="현미경 손질도 이 학생이 한 일인지 확인해서 써 주세요.",
                            확인_필요="- 문장 1: 현미경 렌즈를 분리하고 닦은 사람이 이 학생인가요?"))
    assert code == 0, out


def test_the_length_note_is_only_for_teachers_who_asked_about_length(play):
    draft = "친구의 말을 끝까지 듣고 답함."
    for said, wanted in (("겹치는 말만 줄여 주세요", False), ("글자 수도 봐 주세요", True)):
        out = play(revise(draft, draft, None, "초5 자율 메모\n학생A: 친구의 말을 끝까지 듣고 답함", skill="activity-record", label="학생A, 자율·자치활동", said=said))[1]
        assert ("글자 수 제한을 적용하지" in out) is wanted, out


def test_using_what_the_teacher_made_is_not_the_teachers_deed():
    from answer_revise_facts import teacher_deeds
    memo = "뒷판을 열고 종이에 윤곽과 구멍 자리를 그린 사람은 교사인 나였음."
    assert not teacher_deeds("뒷판 나사를 종이에 표시된 구멍 자리에 놓음.", memo) and teacher_deeds("뒷판을 열고 종이에 구멍 자리를 그림.", memo)


def test_private_lines_of_the_draft_stop_the_answer(play):
    code, out = play(revise("토론 자료를 표로 정리함.", "토론 자료를 표로 정리함. 연락처 010-1234-5678.", "| 연락처 | 뺌 | 개인정보임 |"))
    assert code == 1 and "초안 파일 1째 줄" in out and "되살리" not in out and "1234" not in out, out


def test_questions_added_by_the_tool_never_exceed_the_limit(play):
    lines = [f"앞쪽 {thing}에 그림 4장, 뒤쪽 {thing}에 7장을 붙임." for thing in ("화면", "칠판", "창문", "기둥")]
    text = "\n".join([lines[0], *(f"[학생{name}, 국어 세특]\n{line}" for name, line in zip("BCD", lines[1:]))])
    memo = "\n".join(f"학생{name}: 그림을 붙임. 4장과 7장이었음" for name in "ABCD")
    code, out = play(revise(text, "[학생A, 국어 세특]\n" + text, None, memo))
    assert code == 0, out
    assert "가릴 수 없는 곳이 더 있습니다. 학생D" in out


def test_pass_output_ends_with_first_and_last_line_of_the_answer():
    """Codex가 안내와 표를 버리고 문장만 새로 써 내던 일(2027-01-01): 완성본 뒤에 답의 첫 줄과 끝 줄을 짚는다."""
    answer = "> 책임 안내\n\n문장임.\n\n| 초안 | 고친 글 |\n\n이 문장은 초안입니다.\n"
    tail = make_answer._pass(answer).split(make_answer.END, 1)[1]
    assert tail.rstrip().endswith("답의 첫 줄: > 책임 안내\n답의 마지막 줄: 이 문장은 초안입니다.")
    assert "Quote it verbatim as the final answer" in tail and "점검하지 않은 글이 나간다" in tail

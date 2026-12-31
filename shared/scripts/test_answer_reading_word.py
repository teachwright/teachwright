"""교사의 말 칸(answer_reading_word.py)의 시험. 이름과 내용은 모두 지어낸 것이다."""
import pytest

import make_answer
from answer_evidence import Entry
from answer_draft import list_items
from answer_askback import BODY, CHANGE, MEANING, PEER, link_question, sentence_questions
from answer_reading_word import ending_notes, read_words, saved_words, untold_problems, word_notes, word_problems
from test_answer_askback import run_twice

LABEL = "학생A, 과학 세특"
MEMO = "종이컵 두 개에 같은 온도의 물을 담음. 뚜껑을 덮은 쪽이 천천히 식자 바닥도 감싸 보자고 제안함"
PROOF = "바닥도 감싸 보자고 제안함"
WORD = "열이 빠져나가는 곳을 따져 보는 탐구 태도가 돋보임"


GOOD = "자료를 살피는 꼼꼼함이 돋보임"
DEED = "토론 자료를 표로 정리함"


def case(word=GOOD, proof=DEED, memo=None, line=None, reworded="", asked=""):
    old = f"{DEED}."
    return {"skill": "subject-record", "memo": memo, "old": old, "sections": {
        "종류": "고침", "요청": "고쳐 줘", "문장": f"[{LABEL}]\n{old} {word}.", "교사의 말": line if line is not None else f"- 학생A: {word} = {proof}", "바꿔 쓴 말": reworded, "되묻기 답": asked, "확인 필요": "- 없음"}}


def same(phrase, clues, label=LABEL):
    """되묻기에 같다고 답한 줄."""
    return f"- {link_question(label, phrase, clues).code}: 같음"


TWO = "[학생A, 과학 세특]\n토론 자료를 표로 정리함. {}.\n[학생B, 과학 세특]\n질문을 공책에 적음. {}."


def pair(first, second, reworded="- 물음을: 질문을 공책에 적음"):
    asked = same(second, {"물음을": "질문을 공책에 적음"}, "학생B, 과학 세특")
    old = "[학생A, 과학 세특]\n토론 자료를 표로 정리함.\n[학생B, 과학 세특]\n질문을 공책에 적음."
    return {"skill": "subject-record", "memo": None, "old": old, "sections": {
        "종류": "고침", "요청": "고쳐 줘", "문장": TWO.format(first, second), "교사의 말": f"- 학생A: {first} = {DEED}\n- 학생B: {second} = 질문을 공책에 적음", "바꿔 쓴 말": reworded, "되묻기 답": asked, "확인 필요": "- 없음"}}


def told_peer(proof):
    """문장에서는 뺐는데 근거 표에 남은 다른 학생의 단서."""
    text = "자리를 바꾸자고 제안함."
    return {"skill": "subject-record", "memo": "학생A: 키 작은 친구들이 쓰기 어렵다고 하자 자리를 바꾸자고 제안함", "sections": {
        "종류": "결과", "받은 자료": "교사 메모", "문장": f"[{LABEL}]\n{text}", "근거 표": f"| 문장 | 근거 자료 | 확인 방식 |\n|---|---|---|\n| 1 | 교사 메모({proof}) | 교사 관찰 |",
        "뼈대": "| 칸 | 메모 구절 | 누가 | 쓴 곳 |\n|---|---|---|---|\n| 판단 | 자리를 바꾸자고 제안함 | 학생 | 1 |", "쓰지 않은 메모": "- 키 작은 친구들이 쓰기 어렵다고 하자: 다른 학생의 사정", "뺀 내용": "- 다른 학생을 알아볼 단서", "확인 필요": "- 없음"}}


CHART = "도표의 짜임을 살피는 꼼꼼함이 돋보임"
BANNED = "토익 900점을 받음"
TIED = {"reworded": "- 도표의 짜임을: 표로 정리함", "asked": same(CHART, {"도표의": "표로 정리함", "짜임을": "표로 정리함"})}
SEATS, HABIT = "교실 뒤 의자 수가 줄고 통로가 넓어짐", "준비물을 두고 오는 날이 줄고 활동에 바로 참여함"
LINKED, TRAIT = "도자기는 흙의 성질을 읽는 일이라 재료 공학을 바라는 진로에 뜻깊음", "옛 지도에 관심이 많고 눈썰미가 좋은 학생임"
CLINIC = "질병 이름의 뜻을 옛 신문에서 찾아 소개함"
WET = "우산이 없는 친구에게 학급 우산을 빌려줌"


def asked_case(text, answer="", kind=CHANGE):
    code = next(one.code for one in sentence_questions(Entry(LABEL, False, f"{text}."), [(0, len(text) + 1)]) if one.kind == kind)
    return {"skill": "subject-record", "memo": None, "old": f"{text}.", "sections": {"종류": "고침", "요청": "맞춤법만 봐 줘", "문장": f"[{LABEL}]\n{text}.", "되묻기 답": f"- {code}: {answer}" if answer else "", "확인 필요": "- 없음"}}


# test_make_answer_notes.py가 다른 알림 사례와 함께 돌린다
WORD_CASES = {
    "word_shape": (case(line="꼼꼼함이 돋보임"), case()),
    "word_phrase": (case(line=f"- 학생A: 신중함이 엿보임 = {DEED}\n- 학생A: {GOOD} = {DEED}"), case()),
    "word_proof": (case(proof="발표를 잘함"), case()),
    "word_teacher": (case(proof="조건을 골라 표시함", memo=f"학생A: {DEED}. 교사가 조건을 골라 표시함."), case(memo=f"학생A: {DEED}. 교사가 조건을 골라 표시함.")),
    "word_fact": (case("친구를 살피는 꼼꼼함이 돋보임"), case()),
    "reword_missing": (case(CHART), case(CHART, **TIED)),
    "reword_clue": (case(CHART, reworded="- 도표의 짜임을: 그림을 그림"), case(CHART, **TIED)),
    "ask_link": (case(CHART, reworded=TIED["reworded"]), case(CHART, **TIED)),
    "ask_change": (asked_case(SEATS), asked_case(SEATS, "의자 수")),
    "ask_owner": (asked_case(HABIT, "준비물"), asked_case(SEATS, "의자 수")),
    "ask_peer": (asked_case(WET, kind=PEER), asked_case(WET, "그 자리", PEER)),
    "ask_meaning": (asked_case(LINKED, kind=MEANING), asked_case(TRAIT, "옛 지도에 관심", MEANING)),
    "ask_body": (asked_case(CLINIC, kind=BODY), asked_case(CLINIC, "배운 내용", BODY)),
    "word_banned": (case(proof=BANNED, memo=f"학생A: {DEED}. {BANNED}."), case(memo=f"학생A: {DEED}. {BANNED}.")),
    "word_grade": (case("뛰어난 꼼꼼함이 돋보임"), case()),
    "word_always": (case("늘 자료를 살피는 태도가 돋보임"), case()),
    "word_same": (pair(GOOD, "발표를 살피는 뛰어난 꼼꼼함이 돋보임"), pair(GOOD, "물음을 챙겨 두는 태도를 보임")),
    "word_untold": (case(line=""), case()),
    "peer_told": (told_peer("키 작은 친구들이 쓰기 어렵다고 하자 자리를 바꾸자고 제안함"), told_peer("자리를 바꾸자고 제안함")),
}
WORD_CONTENT = {**{key: ((GOOD, "교사의 말과 근거", DEED), ()) for key in WORD_CASES}, "ask_link": ((CHART, DEED), ("되묻기",)), "ask_change": ((SEATS,), ("되묻기",)), "ask_meaning": ((TRAIT,), ("되묻기",)), "ask_body": ((CLINIC,), ("되묻기",)), "ask_owner": ((SEATS,), ("준비물",)), "ask_peer": ((WET,), ("되묻기",)), "word_grade": ((GOOD,), ("뛰어난",)), "word_always": ((GOOD,), ("늘 ",)), "word_banned": ((GOOD,), ("900점",)), "peer_told": (("자리를 바꾸자고 제안함",), ("키 작은",)), "word_fact": ((GOOD,), ("친구",)), **{key: ((CHART, DEED), ("선생님이 확인할 말",)) for key in ("reword_missing", "reword_clue")}}


def test_a_view_already_in_the_draft_needs_no_new_proof():
    draft = "차분한 자세로 임하여 규칙에 관심을 보이고 계획을 세움."
    assert found("차분한 자세로 임하여 계획을 세우며 규칙에 관심을 보임.", "", draft=draft) == []
    assert found("모범적인 자세로 임하여 계획을 세움.", "", draft=draft) != []


def found(text, body, memo=MEMO, draft=""):
    entries = [Entry(LABEL, False, text)]
    readings, problems = read_words(body, entries, f"{draft}\n{memo}")
    evidence, own = {LABEL: f"{draft}\n{memo}"}, {LABEL: memo}
    return [note.key for note in problems + word_problems(readings, entries, evidence, own) + untold_problems(entries, readings, evidence)]


def test_a_word_with_its_deed_passes_and_is_shown_to_the_teacher():
    text = f"바닥도 감싸 보자고 제안하는 등 {WORD}."
    assert found(text, f"- 학생A: {WORD} = {PROOF}") == []
    readings, _ = read_words(f"- 학생A: {WORD} = {PROOF}", [Entry(LABEL, False, text)])
    note = word_notes(readings)[0]
    assert WORD in note and PROOF in note
    assert saved_words(note, LABEL, text, MEMO) == [WORD]
    assert saved_words(note, LABEL, text, "다른 메모") == []


def test_a_short_deed_is_a_proof():
    assert found("색을 고루 칠하는 꼼꼼함이 엿보임.", "- 학생A: 꼼꼼함이 엿보임 = 다 그림", "다 그림") == []


def test_the_number_of_words_is_never_counted():
    words = ["쓰는 사람을 헤아린 제안임이 엿보임", WORD, "조건을 맞추는 신중함이 드러남"]
    text = ". ".join(words) + "."
    assert found(text, "\n".join(f"- 학생A: {word} = {PROOF}" for word in words)) == []


@pytest.mark.parametrize("word, proof, key", [
    ("탐구 태도가 돋보임", "없던 일을 해냄", "word_proof"),
    ("성실한 태도가 돋보임", "성실함", "word_proof"),
    ("탐구 태도가 돋보임", "열심히 함", "word_proof"),
    ("뛰어난 탐구 태도를 보임", PROOF, "word_grade"),
    ("매우 진지한 태도를 보임", PROOF, "word_grade"),
    ("늘 궁리하는 태도를 보임", PROOF, "word_always"),
    ("책임감이 강한 모습을 보임", PROOF, "word_always"),
    ("탐구를 즐기는 학생임", PROOF, "word_always"),
])
def test_words_without_a_deed_or_larger_than_it_are_told(word, proof, key):
    assert found(f"바닥도 감싸 보자고 제안하는 등 {word}.", f"- 학생A: {word} = {proof}", f"{MEMO}. 열심히 함. 성실함") == [key]


@pytest.mark.parametrize("proof, memo", [
    ("매주 화분에 물을 줌", "매주 화분에 물을 줌"),
    ("쏟은 물을 먼저 닦음 + 빠진 의자를 채워 둠", "쏟은 물을 먼저 닦음. 빠진 의자를 채워 둠"),
])
def test_repeated_or_separate_deeds_allow_a_lasting_trait(proof, memo):
    word = "주변을 먼저 살피는 학생임"
    assert found(f"먼저 움직이며 {word}.", f"- 학생A: {word} = {proof}", memo) == []


def test_the_same_scene_twice_is_one_scene():
    word = "주변을 먼저 살피는 학생임"
    assert found(f"{word}.", f"- 학생A: {word} = 쏟은 물을 먼저 닦음 + 물을 먼저 닦음", "쏟은 물을 먼저 닦음") == ["word_always"]


def test_what_the_teacher_did_is_not_a_proof():
    memo = "내가 바닥도 감싸 보자고 제안함"
    assert found(f"{WORD}.", f"- 학생A: {WORD} = {memo}", memo) == ["word_teacher"]


def test_a_word_without_the_section_is_told_unless_the_teacher_wrote_it():
    text = "바닥도 감싸 보자고 제안하는 꼼꼼한 모습을 보임."
    assert found(text, "") == ["word_untold"]
    assert found(text, "", MEMO + ". 꼼꼼함") == []


@pytest.mark.parametrize("body", ["", "없음", "- 없음", "- 학생A: 없음"])
def test_facts_alone_are_never_told_as_a_problem(body):
    assert found("바닥도 감싸 보자고 제안함.", body) == []


@pytest.mark.parametrize("word, memo, proof, keys", [
    ("변인을 구별하는 안목이 돋보임", "학생은 결과를 적음. 교사가 비교할 조건을 골라 표에 표시함.", "비교할 조건을 골라 표에 표시함", ["word_teacher"]),
    ("변인을 구별하는 안목이 돋보임", "내가 표를 주자 비교할 조건을 골라 표에 표시함.", "비교할 조건을 골라 표에 표시함", []),
    ("친구에게 실험 방법을 가르치는 태도가 돋보임", "유리컵을 한 번 닦음", "유리컵을 한 번 닦음", ["word_fact"]),
    ("평소 주변을 정돈하는 학생임", "유리컵을 1회 세척함", "유리컵을 1회 세척함", ["word_always"]),
    ("평소 주변을 정돈하는 학생임", "유리컵을 11회 세척함", "유리컵을 11회 세척함", []),
    ("칭찬할 만한 면모가 돋보임", "유리컵을 1회 세척함", "유리컵을 1회 세척함", ["word_grade"]),
    ("읽는 사람의 입장을 헤아리는 태도가 드러남", "글씨가 작다는 말을 듣고 큰 글씨로 다시 씀", "글씨가 작다는 말을 듣고 큰 글씨로 다시 씀", []),
])
def test_what_codex_found(word, memo, proof, keys):
    assert found(f"{word}.", f"- 학생A: {word} = {proof}", memo) == keys


@pytest.mark.parametrize("word, memo, proof, keys", [
    (GOOD, "수행평가에서 95점을 받음", "수행평가에서 95점을 받음", ["word_banned"]),
    (GOOD, "지각을 세 번 했으나 자료를 정리함", "지각을 세 번 했으나 자료를 정리함", ["word_banned"]),
    (GOOD, "할머니와 둘이 살면서도 자료를 정리함", "할머니와 둘이 살면서도 자료를 정리함", ["word_banned"]),
    ("맡은 일을 챙기는 모습을 보임", "모둠 활동에 끝까지 참여하지 않음", "모둠 활동에 끝까지 참여", ["word_proof"]),
    (GOOD, "표로 정리함. 실험 조건을 봄", "정리함 실험", ["word_proof"]),
    (GOOD, "선생님께서 실험 조건을 골라 표시함", "실험 조건을 골라 표시함", ["word_teacher"]),
    (GOOD, "담임이 실험 조건을 골라 표시함", "실험 조건을 골라 표시함", ["word_teacher"]),
    (GOOD, "친구가 실험 조건을 골라 표시함", "실험 조건을 골라 표시함", ["word_teacher"]),
    (GOOD, "학생은 내가 빼 둔 나사를 받아 해당 위치에 놓음", "나사를 받아 해당 위치에 놓음", []),
    (GOOD, "친구가 조건을 골라 표시함", "친구가 조건을 골라 표시함", ["word_teacher"]),
    (GOOD, "친구가 먼저 조건을 골라 표시함", "조건을 골라 표시함", ["word_teacher"]),
    (GOOD, "짝꿍이 조건을 골라 표시함", "조건을 골라 표시함", ["word_teacher"]),
    (GOOD, "모둠장이 조건을 골라 표시함", "조건을 골라 표시함", ["word_teacher"]),
    (GOOD, "친구가 만든 표를 다시 정리함", "친구가 만든 표를 다시 정리함", []),
    (GOOD, "친구가 넘어지자 일으켜 줌", "친구가 넘어지자 일으켜 줌", []),
    (GOOD, "조건을 골라 표시하지 않음", "조건을 골라 표시하지 않음", ["word_proof"]),
    (GOOD, "끝까지 참여를 하지 않음", "끝까지 참여", ["word_proof"]),
    (GOOD, "조건을 골라 표시한 적이 없음", "조건을 골라 표시", ["word_proof"]),
    (GOOD, "조건을 골라 표시하다가 그만둠", "조건을 골라 표시", ["word_proof"]),
    (GOOD, "나머지는 친구들 것이라 손대지 않음", "나머지는 친구들 것이라 손대지 않음", []),
    (GOOD, "뚜껑을 열지 않고 양을 확인함", "뚜껑을 열지 않고 양을 확인함", []),
    (GOOD, "다문화 가정인데 조건을 골라 표시함", "다문화 가정인데 조건을 골라 표시함", ["word_banned"]),
    (GOOD, "이모와 둘이 살면서도 조건을 골라 표시함", "이모와 둘이 살면서도 조건을 골라 표시함", ["word_banned"]),
    (GOOD, "상위 5% 안에 들며 조건을 골라 표시함", "상위 5% 안에 들며 조건을 골라 표시함", ["word_banned"]),
    (GOOD, "이모티콘으로 조건을 골라 표시함", "이모티콘으로 조건을 골라 표시함", []),
    (GOOD, "친구가 어려워하는 문제를 함께 풂", "문제를 함께 풂", []),
    ("악기를 연주하고 무대를 꾸미는 책임감이 돋보임", DEED, DEED, ["word_fact"]),
    ("친구를 돕는 태도가 돋보임", "친구의 자료 정리를 도와줌", "친구의 자료 정리를 도와줌", []),
    ("모둠을 이끄는 책임감이 돋보임", "모둠을 이끌어 자료를 정리함", "모둠을 이끌어 자료를 정리함", []),
    ("친구를 배려하는 마음이 돋보임", "짝에게 필기를 보여 줌", "짝에게 필기를 보여 줌", []),
    ("모둠원의 의견을 존중하는 태도가 돋보임", "모둠에서 나온 의견을 하나씩 적음", "모둠에서 나온 의견을 하나씩 적음", []),
    ("자료의 신뢰도를 따져 보는 탐구 태도가 돋보임", "자료마다 출처를 확인함", "자료마다 출처를 확인함", []),
    ("식물의 성장을 살피는 꼼꼼함이 돋보임", "강낭콩의 키를 재어 표로 적음", "강낭콩의 키를 재어 표로 적음", []),
    ("조건을 견주는 꼼꼼함이 돋보임", "y = x + 1의 그래프를 그려 절편을 비교함", "y = x + 1의 그래프를 그려 절편을 비교함", []),
])
def test_what_the_code_review_found(word, memo, proof, keys):
    assert found(f"{word}.", f"- 학생A: {word} = {proof}", memo) == keys


@pytest.mark.parametrize("text", ["훌륭한 지도자의 조건을 주제로 발표함.", "바람직한 토론 방법을 조사하여 발표함.", "빗면에서 마찰력이 드러나는 조건을 관찰함."])
def test_words_of_the_subject_are_not_praise(text):
    assert found(text, "", "힘의 변화를 봄") == []


def test_a_list_section_may_just_say_none():
    assert list_items("없음", "확인 필요") == list_items("- 없음", "확인 필요") == (["없음"], [])


def test_praise_of_the_student_in_the_draft_is_told():
    assert found("매우 훌륭한 학생임.", "", "") == ["word_grade"]


def endings(*texts, body=""):
    entries = [Entry(f"학생{name}, 행특", False, text) for name, text in zip("ABCDEFGHIJKL", texts)]
    return [str(note) for note in ending_notes(entries, read_words(body, entries)[0])]


def test_the_same_ending_of_several_students_is_told():
    told = endings("표를 만드는 등 조건을 살피는 태도가 돋보임.", "컵을 감싸는 등 열을 따지는 꼼꼼함이 돋보임.", "의견을 적으며 고루 살핌.")
    assert len(told) == 1 and '"~ 돋보임" (학생A, 학생B)' in told[0] and '"~하는 등" (학생A, 학생B)' in told[0] and "학생C" not in told[0]


def test_verbs_of_reading_words_are_seen_too():
    body = "- 학생A: 함께 쓰는 물건을 챙김 = 붓을 씻음\n- 학생B: 곁의 친구를 챙김 = 약도를 건넴"
    assert "챙김" in endings("붓을 씻으며 함께 쓰는 물건을 챙김.", "약도를 건네며 곁의 친구를 챙김.", body=body)[0]


@pytest.mark.parametrize("texts", [
    ("조건을 살피는 태도가 돋보임. 열을 따지는 태도가 돋보임.",),
    ("수를 세어 기록함.", "값을 재어 기록함."),
    ("조건을 살피는 태도가 돋보임.", "의견을 고루 살핌."),
    ("조건을 살피는 태도가 돋보임.",) * 2 + ("수를 셈.",) * 10,
])
def test_one_student_plain_facts_and_a_few_of_a_class_are_not_told(texts):
    assert endings(*texts) == []


def test_two_records_of_one_student_are_one_student():
    entries = [Entry(f"학생A, {name}", False, "조건을 살피는 태도가 돋보임.") for name in ("과학 세특", "수학 세특")] + [Entry("학생 A, 국어 세특", False, "조건을 살피는 태도가 돋보임.")]
    assert ending_notes(entries, read_words("", entries)[0]) == []


@pytest.mark.parametrize("word", ['""', "."])
def test_an_empty_word_is_told_and_does_not_stop_the_tool(word):
    entries = [Entry("학생A, 행특", False, "붓을 씻음."), Entry("학생B, 행특", False, ". . .")]
    readings, problems = read_words(f"- 학생A: {word} = 붓을 씻음", entries, "붓을 씻음")
    assert [note.key for note in problems] == ["word_shape"] and ending_notes(entries, readings) == []


def test_the_same_ending_does_not_stop_the_answer(tmp_path, capsys):
    alike = pair(GOOD, "물음을 챙기는 꼼꼼함이 돋보임")
    answer, draft = tmp_path / "답변.txt", tmp_path / "초안.txt"
    answer.write_text("\n".join(f"== {name} ==\n{text}" for name, text in alike["sections"].items()), encoding="utf-8")
    draft.write_text(alike["old"], encoding="utf-8")
    code = make_answer.main(["--skill", "subject-record", str(answer), "--old", str(draft)])
    out = capsys.readouterr().out
    before, _, final = out.partition(make_answer.BEGIN)
    assert code == 0 and "막지 않음" in before and "막지 않음" not in final, out


def revise(tmp_path, capsys, new, words, rows, old, said="고쳐 줘", asks="- 없음", reworded="- 열이 빠져나가는: 천천히 식자"):
    answer, draft = tmp_path / "답변.txt", tmp_path / "초안.txt"
    draft.write_text(old, encoding="utf-8")
    answer.write_text(f"== 종류 ==\n고침\n== 요청 ==\n{said}\n== 문장 ==\n[{LABEL}]\n{new}\n== 교사의 말 ==\n{words}\n== 바꿔 쓴 말 ==\n{reworded}\n== 바꾼 곳 ==\n| 초안 | 고친 글 | 까닭 |\n|---|---|---|\n{rows}\n== 확인 필요 ==\n{asks}\n", encoding="utf-8")
    return run_twice(["--skill", "subject-record", str(answer), "--old", str(draft)], answer, capsys)[1:]


OLD = "뚜껑을 덮은 컵이 천천히 식자 바닥도 감싸 보자고 제안함."


def test_revising_may_add_a_word_but_not_a_fact_inside_it(tmp_path, capsys):
    new = f"뚜껑을 덮은 컵이 천천히 식자 바닥도 감싸 보자고 제안하는 등 {WORD}."
    row = f"| 바닥도 감싸 보자고 제안함 | 바닥도 감싸 보자고 제안하는 등 {WORD} | 교사의 말을 더함 |"
    code, out = revise(tmp_path, capsys, new, f"- 학생A: {WORD} = {PROOF}", row, OLD)
    assert code == 0, out
    assert "교사의 말과 근거" in out
    bad = "발표력이 향상된 태도가 돋보임"
    code, out = revise(tmp_path, capsys, new.replace(WORD, bad), f"- 학생A: {bad} = {PROOF}", row.replace(WORD, bad), OLD)
    assert code == 1 and "향상" in out


def test_a_fitting_word_of_the_draft_is_enough(tmp_path, capsys):
    old = "바닥도 감싸 보자고 제안하며 열의 이동을 따져 보는 탐구 태도를 보임."
    code, out = revise(tmp_path, capsys, old, "", "", old)
    assert code == 0, out


def test_a_new_sentence_that_only_reads_the_deed_needs_no_row(tmp_path, capsys):
    code, out = revise(tmp_path, capsys, f"{OLD} {WORD}.", f"- 학생A: {WORD} = {PROOF}", "", OLD)
    assert code == 0, out


@pytest.mark.parametrize("old, new, words, rows", [
    ("화분 물주기를 4월부터 10월까지 거의 매일 함.", "화분 물주기를 4월부터 10월까지 거의 매일 하는 등 맡은 화분을 꾸준히 돌보는 모습을 보임.",
     "- 학생A: 맡은 화분을 꾸준히 돌보는 모습을 보임 = 화분 물주기를 4월부터 10월까지 거의 매일 함", "| 거의 매일 함 | 거의 매일 하는 등 맡은 화분을 꾸준히 돌보는 모습을 보임 | 교사의 말을 더함 |"),
    ("조건을 두가지로 나누어 봄.", "조건을 두 가지로 나누어 원인을 가려내는 꼼꼼함이 돋보임.",
     "- 학생A: 원인을 가려내는 꼼꼼함이 돋보임 = 조건을 두가지로 나누어 봄", "| 두가지로 나누어 봄 | 두 가지로 나누어 원인을 가려내는 꼼꼼함이 돋보임 | 띄어쓰기를 맞추고 교사의 말을 더함 |"),
])
def test_fitting_words_are_not_stopped(tmp_path, capsys, old, new, words, rows):
    code, out = revise(tmp_path, capsys, new, words, rows, old, said="다듬어 주세요")
    assert code == 0, out

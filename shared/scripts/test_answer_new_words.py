"""교사의 말에 섞인 새 사실(answer_new_words.py)의 시험. 이름과 내용은 모두 지어낸 것이다."""
import pytest

import make_answer
from answer_new_words import lacks_thought, must_be_asked, new_facts, unsure_words
from test_answer_askback import run_twice
from test_make_answer_notes import HEAD, rec


@pytest.mark.parametrize("phrase, proof, fact", [
    ("점심시간마다 화분을 살피는 책임감", "화분에 물을 줌", "점심시간"),
    ("후배에게 요령을 알려 주는 다정함", "표시법을 한 장으로 정리함", "후배"),
    ("세 번이나 되짚는 신중함", "값을 다시 잼", "세 번"),
    ("호응을 얻은 진행 솜씨", "회의에서 순서를 정함", "호응"),
    ("악기를 연주하며 분위기를 살피는 태도", "합창 순서를 정함", "연주하며"),
    ("약도를 그려 도움을 줌", "이동 수업 교실을 그림", "도움"),
    ("맡은 일을 돕는 자세", "숙제를 선생님께 보여 줌", "돕"),
    ("친구를 돕는 마음", "친구에게서 공책을 건네받음", "돕"),
    ("짝에게 달의 원리를 가르치는 태도", "짝에게 연필 깎는 방법을 알려 줌", "원리"),
    ("풀이를 가르치는 다정함", "풀이를 공책에 적음", "가르치"),
])
def test_facts_that_are_surely_new_are_stopped(phrase, proof, fact):
    assert any(fact in found for found in new_facts(phrase, proof, proof))


@pytest.mark.parametrize("phrase, proof", [
    ("약도를 건네 도움을 줌", "이동 수업 교실을 그린 약도를 건넴"),
    ("짝에게 도움을 주는 다정함", "짝의 공책에 빠진 곳을 적어 줌"),
    ("친구의 어려움을 살펴 도움을 줌", "막힌 친구에게 첫 단계를 알려 줌"),
    ("모르는 부분을 도와주는 배려", "친구에게 풀이를 알려 줌"),
    ("길을 안내하는 친절함", "교실 가는 길을 약도로 그려 줌"),
    ("친구를 돕는 마음", "넘어진 친구를 일으켜 줌"),
    ("신중하고 꼼꼼한 태도", "값을 다시 잼"),
    ("쓰는 사람의 처지를 헤아려", "손잡이 높이를 두 가지로 제안함"),
    ("어긋난 값을 버리지 않는 신중함", "같은 조건에서 다시 잼"),
    ("드러나지 않는 일을 먼저 챙기는 책임감", "빈 분필 통을 채워 둠"),
    ("두 가지를 나란히 놓고 따지는 안목", "기사와 통계를 견줌"),
    ("찾기 쉽게 정돈함", "색종이를 색마다 칸에 나눠 담음"),
])
def test_words_read_from_the_deed_pass(phrase, proof):
    assert new_facts(phrase, proof, proof) == [] and unsure_words(phrase, proof) == []


@pytest.mark.parametrize("phrase, proof, word", [
    ("포스터를 붙이며 규칙을 알리려는 마음", "분리배출 통을 비움", "포스터를"),
    ("이웃 사람의 의견을 모아 살핌", "안내판의 낡은 글씨를 사진으로 찍음", "이웃"),
    ("안전 도구를 먼저 점검함", "실험대를 닦음", "도구를"),
    ("전문가의 의견을 듣고 판단함", "기사를 읽고 요약함", "의견을"),
    ("안전 규칙을 가르치는 태도", "매듭 묶는 방법을 가르침", "규칙을"),
    ("떡을 나누는 넉넉함", "책상을 닦음", "떡을"),
    ("도서관까지 찾아가 근거를 견주는 끈기", "기사 두 편을 견줌", "도서관까지"),
    ("끈을 바꾸어 튼튼하게 하는 세심함", "끈을 다시 묶음", "바꾸어"),
])
def test_words_the_tool_cannot_judge_are_shown(phrase, proof, word):
    assert new_facts(phrase, proof, proof) == [] and word in unsure_words(phrase, proof)


def play(tmp_path, capsys, case):
    draft, memo = tmp_path / "답변.txt", tmp_path / "메모.txt"
    draft.write_text("\n".join(f"== {name} ==\n{text}" for name, text in case["sections"].items()), encoding="utf-8")
    memo.write_text(case["memo"], encoding="utf-8")
    argv = ["--skill", case["skill"], str(draft), "--memo", str(memo)]
    return run_twice(argv, draft, capsys)[1:]


def written(text, word, memo, proof, reworded=""):
    return rec(f"학생A: {memo}", 문장=f"[학생A, 국어 세특]\n{text}", 근거_표=HEAD + f"| 1 | 교사 메모({proof}) | 교사 관찰 |", 교사의_말=f"- 학생A: {word} = {proof}", 바꿔_쓴_말=reworded, 확인_필요="- 문장 1: 순서를 정할 때 무엇을 기준으로 했나요?", 뼈대=f"| 칸 | 메모 구절 | 누가 | 쓴 곳 |\n|---|---|---|---|\n| 한 일 | {proof} | 학생 | 1 |\n| 판단 | 없음 | | 물음 1, 문장 1 |")


def test_a_doubtful_word_does_not_stop_the_answer_but_the_teacher_sees_it(tmp_path, capsys):
    memo = "토론 자료의 순서를 정리함"
    code, out = play(tmp_path, capsys, written("토론 자료의 순서를 정리하며 무대까지 살피는 세심함이 드러남.", "무대까지 살피는 세심함이 드러남", memo, memo, "- 무대까지: 없음"))
    assert "무대까지 (메모에 없는 말입니다)" in out, out


CHART = "도표의 짜임을 살피는 세심함이 드러남"


def reworded(line):
    memo = "토론 자료의 순서를 정리함"
    return written(f"토론 자료의 순서를 정리하며 {CHART}.", CHART, memo, memo, line)


def test_a_word_tied_to_the_memo_is_not_asked_again(tmp_path, capsys):
    _, out = play(tmp_path, capsys, reworded("- 도표의 짜임을: 자료의 순서"))
    assert "선생님이 확인할 말" not in out and "바꿔 쓴 말" not in out, out


def test_a_word_that_cannot_be_tied_goes_to_the_teacher(tmp_path, capsys):
    _, out = play(tmp_path, capsys, reworded("- 도표의: 없음\n- 짜임을: 자료의 순서"))
    assert "도표의 (메모에 없는 말입니다)" in out, out


def test_a_word_left_untied_or_tied_to_nothing_is_sent_back(tmp_path, capsys):
    code, out = play(tmp_path, capsys, reworded("- 도표의: 자료의 순서"))
    assert code == 1 and "짜임을: 메모에 없는 말" in out, out
    for line in ("- 도표의:\n- 짜임을:", "- 도: 자료의 순서\n- 짜: 자료의 순서"):          # 비우거나 낱말을 줄인 것
        code, out = play(tmp_path, capsys, reworded(line))
        assert code == 1 and "도표의, 짜임을: 메모에 없는 말" in out, out
    code, out = play(tmp_path, capsys, reworded("- 도표의 짜임을: 그림의 순서"))
    assert code == 1 and "그림의 순서" in out, out


def test_the_same_deed_by_another_name_passes_when_tied(tmp_path, capsys):
    memo, word = "발표 순서를 정하고 차례마다 이름을 부름", "발표를 이끄는 책임감이 드러남"
    text = f"발표 순서를 정하고 차례마다 이름을 부르며 {word}."
    code, out = play(tmp_path, capsys, written(text, word, memo, memo))
    assert code == 1 and "이끄는" in out, out
    _, out = play(tmp_path, capsys, written(text, word, memo, memo, "- 이끄는: 차례마다 이름을 부름"))
    assert "이끄는" not in out.partition(make_answer.BEGIN)[0] and "선생님이 확인할 말" not in out, out


def test_what_was_taught_is_asked_even_when_tied():
    phrase = "안전 규칙을 가르치는 태도"
    assert must_be_asked("안전", phrase) and must_be_asked("규칙을", phrase) and not must_be_asked("결을", "재료의 결을 살핌")


@pytest.mark.parametrize("phrase, proof, told", [
    ("논리적 추론력이 돋보임", "컵을 닦아 선반에 놓음", True),
    ("논리적 추론력이 돋보임", "컵을 닦아 선반에 놓고 날짜를 적음", True),
    ("논리적 추론력이 돋보임", "값이 다른 까닭을 조건에서 찾음", False),
])
def test_an_ability_needs_a_deed_of_thinking(phrase, proof, told):
    assert lacks_thought(phrase, proof) == told


def test_a_plain_answer_has_no_such_section(tmp_path, capsys):
    memo = "토론 자료의 순서를 정리함"
    _, out = play(tmp_path, capsys, written("토론 자료의 순서를 정리하며 흐름을 따져 보는 세심함이 드러남.", "흐름을 따져 보는 세심함이 드러남", memo, memo))
    assert "선생님이 확인할 말" not in out

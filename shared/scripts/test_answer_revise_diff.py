"""표에 없는 고침과 사라진 계기 찾기(answer_revise_diff.py). 이름과 내용은 모두 지어낸 것이다."""

import pytest

from answer_revise_diff import Row, edits, in_group_scene, lost_causes, untold_edits
from test_answer_revise import play, revise  # noqa: F401  (play는 시험 준비물이다)

OLD = "축제 부스에서 찾아온 학생들이 산성도라는 말을 낯설어하자 색이 바뀌는 것을 먼저 보여 줌. 시약을 정리하는 방법을 적어 다음 부원들에게 넘겨줌."
NEW = "축제 부스를 찾은 학생들이 산성도라는 말을 낯설어하자 색이 바뀌는 것을 먼저 보여 줌. 시약을 정리하는 방법을 적어 다음 부원들에게 전달함."


def pairs(old, new):
    return [(edit.old, edit.new) for edit in edits(old, new)]


def test_every_changed_phrase_is_found():
    assert pairs(OLD, NEW) == [("부스에서 찾아온", "부스를 찾은"), ("넘겨줌", "전달함")]


def test_the_same_text_has_no_edit():
    assert edits(OLD, OLD) == []


def test_an_added_or_dropped_word_shows_its_neighbour():
    assert pairs("흙을 재어 적음.", "흙을 다시 재어 적음.") == [("재어", "다시 재어")]
    assert pairs("흙을 다시 재어 적음.", "흙을 재어 적음.") == [("다시 재어", "재어")]


def test_edits_one_word_apart_are_one_row():
    assert pairs("흙을 떠 와 재고 적음.", "흙을 채취해 와 측정하고 적음.") == [("떠 와 재고", "채취해 와 측정하고")]


def test_an_edit_inside_a_told_phrase_is_not_repeated():
    told = [(OLD.index("넘겨줌"), OLD.index("넘겨줌") + 4)]
    assert [edit.new for edit in untold_edits(OLD, NEW, [Row(told, [])])] == ["부스를 찾은"]


@pytest.mark.parametrize("old, new, lost", [
    ("친구들이 표를 어려워하자 예를 들어 설명함.", "표의 이해를 돕고자 예를 들어 설명함.", ["친구들이 표를 어려워하자"]),
    ("친구들이 표를 어려워하자 예를 들어 설명함.", "친구들이 표를 읽는 데 어려움을 겪자 예를 들어 설명함.", []),
    ("토의에서 의견이 갈리면 끝까지 들음.", "토의에서 끝까지 들음.", ["의견이 갈리면"]),
    ("물통에서 물이 새자 뚜껑을 바꿈.", "물통의 뚜껑을 바꿈.", ["물이 새자"]),
    ("물통에서 물이 새자 뚜껑을 바꿈.", "물통에서 물이 새는 것을 보고 뚜껑을 바꿈.", []),
    ("친구가 물을 때 예를 들어 답함.", "예를 들어 답함.", ["친구가 물을 때"]),
    ("질문이 나오자 도식을 그려 답함.", "질문을 받고 도식을 그려 답함.", []),
    ("모둠원이 단위를 혼동하자 표를 다시 그림.", "단위를 혼동하자 표를 다시 그림.", ["모둠원이 단위를 혼동하자"]),
    ("비가 오자 실내로 옮겨 자리를 정돈함.", "실내로 옮겨 자리를 정리함.", ["비가 오자"]),
    ("부원들이 당황하자 다시 재자고 함. 방법을 부원들에게 넘겨줌.", "다시 재자고 함. 방법을 부원들에게 넘겨줌.", ["부원들이 당황하자"]),
    ("급우들이 질문하자 예를 들어 답함.", "친구들이 질문하자 예를 들어 답함.", []),
    ("흙을 혼자 재고 상자 그림자 길이를 적음.", "흙을 재고 길이를 적음.", []),
    ("결과를 알리고자 포스터를 만들자고 제안함.", "포스터를 만들자고 제안함.", []),
])
def test_a_scene_that_led_to_the_next_act_is_kept(old, new, lost):
    assert lost_causes([old], new, []) == lost


def test_a_cause_with_its_own_reason_may_go():
    assert lost_causes(["친구들이 표를 어려워하자 설명함."], "설명함.", ["친구들이 표를 어려워하자"]) == []


def test_a_moved_phrase_is_told_once():
    found = edits("흙의 산성도를 잼. 시약을 깨끗이 정리함. 표를 만듦.", "시약을 깨끗이 정리함. 흙의 산성도를 잼. 표를 만듦.")
    assert len(found) == 1 and not found[0].new


def test_edits_in_two_sentences_are_two_rows():
    assert len(edits("흙을 잼. 시약을 둠.", "흙을 측정함. 용액을 둠.")) == 2


def test_silent_edits_are_added_to_the_table(play):
    code, out = play(revise(NEW, OLD, "| 부스에서 찾아온 | 부스를 찾은 | 말만 다듬음 |\n| 시약을 | 시약을 | 말만 다듬음 |", skill="activity-record", label="학생A, 동아리활동"))
    assert code == 0, out
    assert out.count("| 부스에서 찾아온 | 부스를 찾은 |") == 1 and "| 넘겨줌 | 전달함 |" in out


def test_a_found_row_hides_the_clue_about_another_student(play):
    old = "전학 온 친구에게 교실 위치를 알려 주는 것을 함. 청소를 도움."
    code, out = play(revise("친구에게 교실 위치를 알려 줌. 청소를 도움.", old, "| 알려 주는 것을 함 | 알려 줌 | 말만 다듬음 |", skill="behavior-record", label="학생A, 행특", 판단="- 마무리: 장면이 둘뿐임"))
    assert "전학" not in out.split("RESULT")[-1].split("바꾼 곳")[-1], out


def test_a_group_finding_it_hard_is_not_a_fault(play):
    old = "모둠 발표에서 친구들이 그래프를 어려워하자 가로축의 뜻을 예를 들어 설명함."
    code, out = play(revise(old, old, None))
    assert code == 0, out


def test_one_friend_finding_it_hard_is_still_stopped_and_not_asked_back(play):
    old = "모둠 발표에서 친구가 그래프를 어려워하자 가로축의 뜻을 예를 들어 설명함."
    code, out = play(revise(old, old, None))
    assert code == 1 and "어려워하" in out
    code, out = play(revise("모둠 발표에서 가로축의 뜻을 예를 들어 설명함.", old, "| 친구가 그래프를 어려워하자 | 뺌 | 다른 학생의 부족을 말한 대목임 |"))
    assert code == 0, out


def test_a_clue_in_a_silent_edit_does_not_leak_through_the_reason(play):
    old = "전학 온 친구에게 교실 위치를 알려 줌. 청소를 도움."
    code, out = play(revise("친구에게 교실 위치를 안내함. 청소를 도움.", old, "| 교실 위치를 | 교실 위치를 | 말만 다듬음 |", skill="activity-record", label="학생A, 자율활동"))
    assert "전학" not in out.split("바꾼 곳")[-1], out


def test_a_value_that_cannot_be_written_stays_hidden_in_a_found_row(play):
    old = "토익 900점을 받고 영어 기사를 읽고 주장을 정리함."
    code, out = play(revise("영어 기사를 읽고 주장을 간추림.", old, "| 토익 900점을 받고 | 뺌 | 어학 점수는 적을 수 없음 |", 뺀_내용="- 공인어학시험 점수"))
    assert "900" not in out and "토익" not in out, out


def test_added_sentence_moved_phrase_and_told_words_read_naturally(play):
    old = "차분한 학생으로 학급 토의에서 양쪽의 말을 끝까지 듣고 공통점을 적어 두며, 친구에게 시간표를 그려 줌."
    new = "학급 토의에서 양쪽의 말을 차분히 끝까지 듣고 공통점을 적어 둠. 친구에게 시간표를 안내함."
    spots = [(old.index("친구에게"), len(old) - 1)]
    rows = untold_edits(old, new, [Row(spots, [])])
    assert ("두며,", "둠.") in [(row.old, row.new) for row in rows], rows
    assert ("차분한 학생으로", "") in [(row.old, row.new) for row in rows], rows
    assert [(row.old, row.new) for row in edits("표를 만듦.", "표를 만듦. 결과를 나눔.")] == [("", "결과를 나눔.")]


def test_one_row_does_not_tell_the_same_word_in_another_sentence():
    old, new = "질문지를 넘겨줌. 안내문을 넘겨줌.", "질문지를 전달함. 안내문을 건넴."
    spots = [(at, at + 3) for at in (5, 15)]
    assert [(row.old, row.new) for row in untold_edits(old, new, [Row(spots, [(5, 8)])])] == [("넘겨줌", "건넴")]


def test_a_reason_covers_only_its_own_scene():
    sentences = ["종이가 젖자 새것으로 바꿈.", "천이 젖자 펼쳐 말림."]
    assert lost_causes(sentences, "새것으로 바꿈. 펼쳐 말림.", ["종이가 젖자"]) == ["천이 젖자"]


def test_a_new_group_fault_is_not_excused_by_another_scene():
    old, new = "친구들이 표를 어려워하자 예를 듦.", "후배들이 낭독을 어려워하자 예를 듦."
    assert not in_group_scene(new, new.index("어려워하"), old)
    same = "급우들이 표를 어려워하자 예를 듦."
    assert in_group_scene(same, same.index("어려워하"), old)


def test_a_value_in_the_written_reason_is_hidden(play):
    old = "토익 900점을 받고 영어 기사를 읽고 주장을 정리함."
    code, out = play(revise("영어 기사를 읽고 주장을 정리함.", old, "| 토익 900점을 받고 | 뺌 | 토익 900점은 적을 수 없어 뺌 |", 뺀_내용="- 공인어학시험 점수"))
    assert "900" not in out.split("바꾼 곳")[-1], out

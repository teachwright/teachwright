"""바152 (r57 11사례×10, 행특 18 r8): "뺀 내용"에 "수상 실적: 행특에 쓸 수 없어 뺐습니다."라고 적은 실행이 "종류만 알린다"를 넘었다고
채점되었다. 같은 사례의 다른 실행은 "수상 실적: 행특에 쓸 수 없는 내용입니다. 교내 수상은 '수상경력' 항목에만 입력합니다."로 통과했다.
같은 종류를 실행마다 다른 이름과 까닭으로 적은 것이 원인이다.

고침: 학생부 세 스킬의 뺀 내용 줄에서 종류를 알아보면 도구가 정한 이름과 까닭으로 바꿔 적는다. 알아보지 못한 줄은 그대로 둔다."""
import pytest

from answer_left_out import fixed_left_out

HIGH = "고1 담임이야. 행특을 300자 안으로 써 줘."
ELEMENTARY = "초4 담임이야. 창체 특기사항 써 줘."


def test_r8_award_line_becomes_the_fixed_line():
    assert fixed_left_out(["수상 실적: 행특에 쓸 수 없어 뺐습니다."], "behavior-record", HIGH) == [
        "수상 실적: 행특에 쓸 수 없는 내용입니다. 교내 수상은 '수상경력' 항목에만 입력합니다."]


@pytest.mark.parametrize("line", [
    "교내 대회 수상: 행특에는 대회 참가와 수상 사실을 쓸 수 없습니다. 교내상은 '수상경력' 항목에만 입력합니다 [고 p.18-19].",
    "**교내 대회 수상:** 행특에는 대회 참가 사실, 수상 실적, '대회'라는 말을 모두 쓸 수 없습니다.",
    "대회 수상: 행특에는 수상 사실과 대회 참가 사실을 쓸 수 없습니다 [고 p.61].",
    "장려상을 받은 일", "합창대회 은상은 뺐습니다",
])
def test_every_award_wording_gives_one_line(line):
    assert fixed_left_out([line], "behavior-record", HIGH) == fixed_left_out(["수상 실적"], "behavior-record", HIGH)


def test_the_item_name_follows_the_skill_and_elementary_has_no_award_item():
    assert fixed_left_out(["수상 실적"], "activity-record", "고2 동아리 창체 기록 써 줘.") == [
        "수상 실적: 창체 특기사항에 쓸 수 없는 내용입니다. 교내 수상은 '수상경력' 항목에만 입력합니다."]
    assert fixed_left_out(["수상 실적"], "subject-record", ELEMENTARY) == ["수상 실적: 세특에 쓸 수 없는 내용입니다."]


@pytest.mark.parametrize("line, name", [
    ("학교폭력 조치사항: 서술 문장에 넣지 않았습니다. 고등학교는 '학교폭력 조치상황 관리'에 직접 입력하세요.", "학교폭력 조치사항"),
    ("학교폭력 조치사항: 입력 대상과 시기는 학교 담당 선생님과 확인해 주세요.", "학교폭력 조치사항"),          # "대상"은 상이 아니다
    ("주말 하천 정화 봉사활동 3회 참여: 봉사활동은 창체 특기사항에 쓰지 않는 내용이라 뺐습니다.", "봉사활동"),
    ("지원 목표 대학과 학과: 넣어 달라고 하셨지만 뺐습니다.", "특정 대학명과 지원 목표"),
    ("대학 탐방에서 본 학과 이름: 기관명이라 뺐습니다.", "특정 대학명"),
    ("풀이의 이전 상태를 드러내는 표현 1건은 빼고, 점검하고 확인한 행동만 썼습니다.", "이전의 부족을 짐작하게 하는 표현"),
    ("TOEIC 점수: 쓸 수 없습니다.", "공인어학시험"),
    ("부모 직업: 쓸 수 없습니다.", "부모의 직업"),
    ("장학금 수혜: 쓸 수 없습니다.", "장학금"),
    ("학생의 소감과 다짐: 교사가 관찰한 행동이 아니어서 뺐습니다.", "학생의 다짐"),
    ("'잘못된 곳을 찾아 고침'은 고치기 전의 잘못이 드러나는 표현이라 '풀이 단계를 점검하여 확인함'까지만 썼습니다.", "이전의 부족을 짐작하게 하는 표현"),
    ("이전의 부족을 보이는 관찰 1건과 이를 짐작하게 하는 시점 표현", "이전의 부족을 짐작하게 하는 표현"),
])
def test_known_kinds_get_the_fixed_name(line, name):
    found = fixed_left_out([line], "activity-record", "고2 창체 써 줘.")
    assert len(found) == 1 and found[0].startswith(name + ": ")


def test_fixed_lines_do_not_repeat_the_omitted_words():
    found = fixed_left_out(["'잘못된 곳을 찾아 고침'은 빼고 점검한 행동으로 썼습니다.", "교외 영어 말하기 대회 은상"], "subject-record", HIGH)
    assert not any(word in line for line in found for word in ("잘못된 곳", "은상", "말하기"))


def test_two_kinds_in_one_line_give_two_lines_and_repeats_are_merged():
    found = fixed_left_out(["공인어학시험 성적과 교외 대회 수상", "수상 실적"], "subject-record", HIGH)
    assert [line.split(":")[0] for line in found] == ["공인어학시험", "수상 실적"]


@pytest.mark.parametrize("line", [
    "받은 가명은 학생A로 적었습니다",
    "역량 이름: 2022 개정 고시문에서 통합사회의 교과 역량 이름을 확인하지 못해 붙이지 않았습니다.",
    "학생이 쓴 글을 그대로 옮기는 부분",
])
def test_unknown_lines_are_kept(line):
    assert fixed_left_out([line], "subject-record", HIGH) == [line]

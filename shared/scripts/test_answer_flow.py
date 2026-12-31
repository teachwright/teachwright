"""막지 않는 알림과 행발 마무리. 예문은 모두 새로 지은 것이다.

FLOW_CASES와 FLOW_CONTENT는 test_make_answer_notes.py가 다른 알림 사례와 함께 돌린다."""
import pytest

from answer_evidence import Entry
from answer_flow import backed_praise, flow_notes, lost_praise, lowered_sentences
from record_closing import has_conclusion, outlook, without_outlook
from test_answer_revise import revise

WHO = {"skill": "behavior-record", "label": "학생A, 행동특성 및 종합의견"}
ACT = {"skill": "activity-record", "label": "학생A, 자율활동"}
JOINED = "우산 꽂이의 물을 비우고 바닥을 닦고 젖은 신발장 안쪽까지 살펴보며 정리함."
PARTED = "우산 꽂이의 물을 비우고 바닥을 닦음. 젖은 신발장 안쪽까지 살펴 정리함."
ROW = "| 물을 비우고 바닥을 닦고 젖은 신발장 안쪽까지 살펴보며 정리함 | 물을 비우고 바닥을 닦음. 젖은 신발장 안쪽까지 살펴 정리함 | 말만 다듬음 |"
OLD_JOINED = JOINED.replace("살펴보며 정리함", "살펴보면서 정리함")
CHOPPY, SMOOTH = "흙을 고름. 씨를 심음. 물을 줌.", "흙을 고르고 씨를 심은 뒤 물을 줌."
OLD_CHOPPY = "흙을 고른 다음 씨를 심고 물을 줌."
PLAIN = "학급 문고의 책등에 번호표를 붙임."
STOCKY = "번호표를 붙이는 모습을 보임. 책을 꽂는 모습을 보임."
OLD_STOCKY = "번호표를 붙임. 책을 꽂음."
PRAISED = "복도 전등을 끄기 전에 남은 사람을 살피는 세심함이 돋보임."
CUT = "복도 전등을 끄기 전에 남은 사람을 살핌."
END = "남은 사람까지 살피는 학생이라 앞으로 여럿이 쓰는 공간을 알뜰히 꾸리는 사람으로 성장할 것으로 기대됨."
LONG = "강당 의자를 줄마다 열두 개씩 놓고 통로의 너비를 줄자로 잼. 뒷줄에서 무대가 보이는지 직접 앉아 확인한 뒤 가운데 두 줄의 간격을 넓힘."
BRIEF = "강당 의자를 놓음."


def _two(first: str, second: str, rows: str | None) -> dict:
    old = "[학생A, 자율활동]\n화분에 물을 주는 정성이 돋보임.\n[학생B, 자율활동]\n칠판의 글씨를 지우는 부지런함을 보임."
    case = revise(first, old, rows, **ACT)
    case["sections"]["문장"] = f"[학생A, 자율활동]\n{first}\n[학생B, 자율활동]\n{second}"
    return case


FLOW_CASES = {
    "flow_joined": (revise(JOINED, OLD_JOINED, None, **ACT), revise(PARTED, OLD_JOINED, ROW.replace("살펴보며", "살펴보면서"), **ACT)),
    "flow_choppy": (revise(CHOPPY, OLD_CHOPPY, None, **ACT), revise(SMOOTH, OLD_CHOPPY, "| 고른 다음 씨를 심고 물을 줌 | 고르고 씨를 심은 뒤 물을 줌 | 말만 다듬음 |", **ACT)),
    "flow_comma": (revise(PLAIN.replace("책등에", "책등을, 닦고"), PLAIN, None, **ACT), revise(PLAIN, PLAIN, None, **ACT)),
    "flow_stock": (revise(STOCKY, OLD_STOCKY, None, **ACT), revise(OLD_STOCKY, OLD_STOCKY, None, **ACT)),
    "flow_endings": (_two("칠판의 글씨를 지움.", "칠판의 글씨를 지움.", None), _two("화분에 물을 주는 정성이 돋보임.", "칠판의 글씨를 지우는 부지런함을 보임.", None)),
    "flow_closing": (revise(CUT, f"{CUT} {END}", None, **WHO), revise(f"{CUT} {END}", f"{CUT} {END}", None, **WHO)),
    "flow_praise": (revise(CUT, PRAISED, None, **ACT), revise(PRAISED, PRAISED, None, **ACT)),
    "flow_short": (revise(BRIEF, LONG, None, **ACT), revise(LONG, LONG, None, **ACT)),
}
FLOW_CONTENT = {"flow_joined": ((PARTED,), ("막지 않음",)), "flow_choppy": ((SMOOTH,), ("막지 않음",)), "flow_comma": ((PLAIN,), ("책등을,",)), "flow_stock": ((OLD_STOCKY,), ("모습을",)),
                "flow_endings": (("정성이 돋보임", "부지런함을 보임"), ()), "flow_closing": ((END,), ()), "flow_praise": ((PRAISED,), ()), "flow_short": ((LONG,), ())}


def keys(new: str, old: str = "", label: str = "학생A, 자율활동", request: str = "") -> list[str]:
    return [note.key for note in flow_notes([Entry(label, False, new)], "", [Entry(label, False, old)] if old else None, request)]


@pytest.mark.parametrize("new, old", [
    ("씨앗을 물에 담가 껍질을 불린 뒤 심음.", ""),
    ("전시 순서를 표로 만들어 '색과 빛, 그리고 그림자'라는 제목을 붙임.", ""),
    ("노을, 안개, 이슬을 주제로 사진을 찍음.", "노을과 안개와 이슬을 주제로 사진을 찍음."),
    ("유리병을 통해 들어온 빛, 작은 구멍을 통해 나온 빛, 렌즈를 통해 모인 빛을 비교함.", ""),
    (JOINED, JOINED),          # 초안에 그대로 있던 문장
    ("장부의 합계를 두 번 맞춰 볼 만큼 세심함.", "장부의 합계를 두 번 맞춰 보는 꼼꼼함이 돋보임."),
    ("학교 밖 교육(대학)에서 지도 읽기(12시간)를 이수함. 축척을, 등고선을 읽고 길을 찾고 거리를 재며 두 지도를 견주어 살펴봄.", ""),
])
def test_a_sound_text_is_left_alone(new, old):
    assert keys(new, old) == []


def test_asking_for_a_shorter_text_is_not_told():
    assert "flow_short" in keys(BRIEF, LONG)
    assert "flow_short" not in keys(BRIEF, LONG, request="줄여 줘")


@pytest.mark.parametrize("text", [END, "막힌 배수구를 보면 먼저 소매를 걷는 편임.", "맡은 일을 말없이 끝내는 책임감이 큼.", "작은 소리에도 귀를 기울이는 다정한 학생임."])
def test_a_conclusion_is_seen(text):
    assert has_conclusion(f"{CUT} {text}")


@pytest.mark.parametrize("text", [CUT, "사물함을 정리하는 꼼꼼함도 지님."])
def test_one_more_deed_is_not_a_conclusion(text):
    assert not has_conclusion(text)


@pytest.mark.parametrize("text", ["앞으로가 기대됨.", "앞으로 훌륭한 인재로 성장할 것으로 기대됨.", "이런 모습으로 앞으로 더욱 성장할 것으로 기대됨."])
def test_a_wish_for_anyone_is_not_an_outlook(text):
    assert outlook(text) is None


def test_only_the_last_sentence_may_look_ahead():
    assert outlook(f"{END} {CUT}") is None
    assert without_outlook(f"{CUT} {END}") == f"{CUT} 남은 사람까지 살피는 학생이라"


@pytest.mark.parametrize("told", ["세 차례 진행한 전국 행사의 경험을 살려", "축제를 기획했던 솜씨로", "대회 입상 실적으로"])
def test_a_deed_inside_the_outlook_is_still_checked(told):
    text = f"색연필을 종류별로 나누며 앞으로 {told} 성장할 것으로 기대됨."
    assert without_outlook(text) == text


@pytest.mark.parametrize("old, new, kept", [
    ("상자를 나르는 책임감이 훌륭함.", "상자를 나르는 책임감이 돋보임.", True),
    ("상자를 나르는 책임감이 훌륭함.", "상자를 나르는 협상 솜씨가 돋보임.", False),
    ("상자를 나르는 책임감을 보임.", "상자를 나르는 책임감이 매우 돋보임.", False),
    ("상자를 나르는 책임감이 훌륭함.", "공책을 걷는 책임감이 돋보임.", False),
])
def test_lowering_keeps_the_same_praise_for_the_same_deed(old, new, kept):
    assert (lowered_sentences(old, new) == [new]) is kept


def test_praise_without_a_deed_is_not_backed():
    assert backed_praise("매우 훌륭한 학생임.", "매우 훌륭한 학생임.") == []
    assert lost_praise(PRAISED, CUT) == ["세심함"]

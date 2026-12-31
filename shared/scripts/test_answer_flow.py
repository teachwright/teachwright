"""막지 않는 알림과 행발 마무리. 예문은 모두 새로 지은 것이다.

FLOW_CASES와 FLOW_CONTENT는 test_make_answer_notes.py가 다른 알림 사례와 함께 돌린다."""
import pytest

from answer_evidence import Entry
from answer_flow import backed_praise, flow_notes, lost_praise, lowered_sentences
from record_closing import has_conclusion, outlook, restated, without_outlook
from test_answer_revise import play, revise  # noqa: F401 (pytest가 play를 씀)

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
SCENES = f"{CUT} 연필이 부러지면 깎아서 끝까지 씀. 비가 오면 창틀의 물기를 닦음."
AGAIN = "남은 사람을 살피고 부러진 연필도 끝까지 쓰는 학생임."
READ = "사소한 것도 귀하게 여기는 마음씨가 고와 앞으로 낯선 곳에 가도 이웃이 반기는 어른으로 자랄 것임."
READ_WORDS = "- 학생A: 사소한 것도 귀하게 여기는 마음씨가 고와 = 연필이 부러지면 깎아서 끝까지 씀 + 창틀의 물기를 닦음"

PROOFS = "연필이 부러지면 깎아서 끝까지 씀 + 창틀의 물기를 닦음"
FAKE = "전국 과학 경시에서 이름을 떨친 마음씨가 고운 학생임."
FAKE_WORDS = f"- 학생A: 마음씨가 고운 = {PROOFS}"


def _two(first: str, second: str, rows: str | None) -> dict:
    old = "[학생A, 자율활동]\n화분에 물을 주는 정성이 돋보임.\n[학생B, 자율활동]\n칠판의 글씨를 지우는 부지런함을 보임."
    case = revise(first, old, rows, **ACT)
    case["sections"]["문장"] = f"[학생A, 자율활동]\n{first}\n[학생B, 자율활동]\n{second}"
    return case


WRONG = "풀이를 다시 적어 어디에서 틀렸는지 찾음."
NOT_WRONG = "풀이를 다시 적어 막힌 곳을 찾음."
FLOW_CASES = {
    "revise_praise": (revise(CUT, PRAISED, None, **ACT), revise(CUT, PRAISED, f"| {PRAISED[:-1]} | {CUT[:-1]} | 선생님이 본 장면이 한 번뿐임 |", 판단="- 세심함: 한 번 본 장면이라 칭찬으로 적기 어려움", **ACT)),
    "revise_closing": (revise(CUT, f"{CUT} {END}", None, **WHO), revise(f"{CUT} {END}", f"{CUT} {END}", None, **WHO)),
    "revise_repeat": (revise(f"{SCENES} {AGAIN}", SCENES, None, 교사의_말="- 학생A: 학생임 = 남은 사람을 살핌 + 깎아서 끝까지 씀", **WHO), revise(f"{SCENES} {READ}", SCENES, None, 교사의_말=READ_WORDS, **WHO)),
    "revise_closing_proof": (revise(f"{SCENES} {READ}", SCENES, None, 교사의_말=READ_WORDS.split(" + ")[0].replace("사소한 것도 귀하게 여기는 ", ""), **WHO), revise(f"{SCENES} {READ}", SCENES, None, 교사의_말=READ_WORDS, **WHO)),
    "word_closing": (revise(f"{SCENES} {FAKE}", SCENES, None, 교사의_말=FAKE_WORDS, **WHO), revise(f"{SCENES} {READ}", SCENES, None, 교사의_말=READ_WORDS, **WHO)),
    "flow_repeat": (dict(revise(f"{SCENES} {AGAIN}", SCENES, None, **WHO), old=None), revise(f"{SCENES} {READ}", SCENES, None, 교사의_말=READ_WORDS, **WHO)),
    "revise_prior": (revise(WRONG, WRONG, None, **ACT), revise(WRONG, WRONG, None, 판단="- 틀렸: 학생이 스스로 찾은 과정이라 그대로 둠", **ACT)),
    "judged_refused": (revise(WRONG, NOT_WRONG, "| 찾음 | 어디에서 틀렸는지 찾음 | 말만 다듬음 |", 판단="- 틀렸: 학생이 스스로 찾은 과정이라 그대로 둠", **ACT), revise(NOT_WRONG, NOT_WRONG, None, **ACT)),
    "flow_joined": (revise(JOINED, OLD_JOINED, None, **ACT), revise(PARTED, OLD_JOINED, ROW.replace("살펴보며", "살펴보면서"), **ACT)),
    "flow_choppy": (revise(CHOPPY, OLD_CHOPPY, None, **ACT), revise(SMOOTH, OLD_CHOPPY, "| 고른 다음 씨를 심고 물을 줌 | 고르고 씨를 심은 뒤 물을 줌 | 말만 다듬음 |", **ACT)),
    "flow_comma": (revise(PLAIN.replace("책등에", "책등을, 닦고"), PLAIN, None, **ACT), revise(PLAIN, PLAIN, None, **ACT)),
    "flow_stock": (revise(STOCKY, OLD_STOCKY, None, **ACT), revise(OLD_STOCKY, OLD_STOCKY, None, **ACT)),
    "flow_endings": (_two("칠판의 글씨를 지움.", "칠판의 글씨를 지움.", None), _two("화분에 물을 주는 정성이 돋보임.", "칠판의 글씨를 지우는 부지런함을 보임.", None)),
    "flow_closing": (revise(CUT, f"{CUT} {END}", None, **WHO), revise(f"{CUT} {END}", f"{CUT} {END}", None, **WHO)),
    "flow_praise": (revise(CUT, PRAISED, None, **ACT), revise(PRAISED, PRAISED, None, **ACT)),
    "flow_short": (revise(BRIEF, LONG, None, **ACT), revise(LONG, LONG, None, **ACT)),
}
FLOW_CONTENT = {"closing_future": (("이웃이 반기는 어른으로",), ()), "word_closing": ((READ,), ()), "revise_repeat": ((READ,), ()), "flow_repeat": ((READ,), ()), "revise_closing_proof": ((READ,), ()), "revise_praise": ((CUT,), ()), "revise_closing": ((END,), ()), "judged_refused": ((NOT_WRONG,), ()), "revise_prior": ((WRONG, '초안의 "틀렸"은(는) 그대로 두었습니다'), ()),
                "flow_joined": ((PARTED,), ("막지 않음",)), "flow_choppy": ((SMOOTH,), ("막지 않음",)), "flow_comma": ((PLAIN,), ("책등을,",)), "flow_stock": ((OLD_STOCKY,), ("모습을",)),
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


@pytest.mark.parametrize("text", [CUT, "사물함을 정리하는 꼼꼼함도 지님.", "엎질러진 물을 닦고 젖은 공책까지 펴서 말리는 등 배려심이 큼."])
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


def test_praise_is_seen_as_lost_even_if_its_first_letters_remain():
    before = "별자리 탐구 발표에서 그늘 길이를 재고 모형으로 견주어 우수한 탐구력이 엿보임. 의견을 칠판에 나누어 적고 한 방안으로 모아 뛰어난 지도력을 보여줌."
    after = "별자리 탐구 발표에서 그늘 길이를 재고 모형으로 견줌. 의견을 칠판에 나누어 적고 한 방안으로 모음."
    assert lost_praise(before, after) == ["탐구력", "지도력"]
    assert lost_praise(before, "별자리 탐구 발표에서 그늘 길이를 재고 모형으로 견주는 탐구력이 엿보임. 의견을 칠판에 나누어 적고 한 방안으로 모으는 지도력을 드러냄.") == []


@pytest.mark.parametrize("said", ["쉼표만 고쳐 줘", "짧게 줄여 줘"])
def test_a_narrow_request_is_not_sent_back(said):
    from answer_revise import _dropped_problems, Pair
    pair = Pair(Entry(WHO["label"], False, PRAISED), Entry(WHO["label"], False, CUT), "")
    assert _dropped_problems(pair, {}, said, [], WHO["skill"]) == ([], set())
    assert [problem.key for problem in _dropped_problems(pair, {}, "고쳐 줘", [], WHO["skill"])[0]] == ["revise_praise", "revise_closing"]


def test_a_closing_that_names_the_student_passes(play):
    old = "복도 전등을 끄기 전에 남은 사람을 살핌. 연필이 부러지면 깎아서 끝까지 씀."
    end = "남은 사람을 살피는 세심함과 연필을 끝까지 쓰는 끈질김을 지닌 학생임."
    words = "- 학생A: 남은 사람을 살피는 세심함 = 남은 사람을 살핌\n- 학생A: 연필을 끝까지 쓰는 끈질김 = 깎아서 끝까지 씀"
    code, out = play(revise(f"{old} {end}", old, None, 교사의_말=words, **WHO))
    assert code == 0, out
    assert end in out


def test_a_closing_may_be_left_out_only_when_there_are_few_scenes():
    from answer_revise import _dropped_problems, Pair
    why = {"마무리": "사실을 그대로 두라고 함"}
    few, many = CUT, f"{CUT} 연필을 끝까지 씀. 의자를 바로 놓음."
    for text, keys in ((few, []), (many, ["revise_closing"])):
        pair = Pair(Entry(WHO["label"], False, f"{text} 창문을 엶."), Entry(WHO["label"], False, text), "")
        assert [problem.key for problem in _dropped_problems(pair, why, "고쳐 줘", [], WHO["skill"])[0]] == keys


def test_a_longer_word_with_the_blocked_word_is_a_reason_too(play):
    code, out = play(revise(WRONG, WRONG, None, 판단="- 틀렸는지: 학생이 스스로 찾은 과정이라 그대로 둠", **ACT))
    assert code == 0, out


@pytest.mark.parametrize("closing, old, again", [
    (AGAIN, SCENES, True),
    (READ, SCENES, False),
    ("항상 밝고 성실하며 배려심이 큼.", f"항상 밝고 성실하며 배려심이 깊은 학생으로 {SCENES}", True),          # 앞의 칭찬을 끝으로 옮긴 것
    ("맡은 자리를 책임 있게 지키며 둘레의 빈 곳도 성실히 돌보는 학생임.", f"책임감이 강하고 성실한 학생으로 {SCENES}", True),
    (AGAIN, f"{SCENES} {AGAIN}", False),          # 선생님이 스스로 맺은 문장
])
def test_a_closing_that_only_repeats_is_not_a_conclusion(closing, old, again):
    assert bool(restated(f"{SCENES} {closing}", old)) is again


def test_a_few_scenes_may_be_named_again():
    assert restated(f"{CUT} 남은 사람을 살피는 학생임.") == []


@pytest.mark.parametrize("end, words, code", [
    (READ, READ_WORDS, 0),
    (READ, READ_WORDS.split(" + ")[0], 1),          # 한 장면만으로는 새 말로 맺지 못한다
    (READ.replace("이웃이 반기는 어른으로", "이름난 건축가로"), READ_WORDS, 1),          # 글에 없는 진로
    (READ.replace("사소한 것도", "세 번의 대회에서"), READ_WORDS.replace("사소한 것도", "세 번의 대회에서"), 1),
])
def test_a_new_reading_needs_two_scenes_and_no_made_up_future(play, end, words, code):
    assert play(revise(f"{SCENES} {end}", SCENES, None, 교사의_말=words, **WHO))[0] == code


def test_the_answer_is_followed_by_what_to_send(play):
    code, out = play(revise(f"{SCENES} {READ}", SCENES, None, 교사의_말=READ_WORDS, **WHO))
    assert code == 0 and "바꾼 곳 표" in out.split("완성본 끝 =====")[-1] and "> AI가 만드는 것은" in out.split("완성본 끝 =====")[-1]


def test_two_scenes_for_a_part_cover_the_whole_closing(play):
    part = READ_WORDS.replace("사소한 것도 귀하게 여기는 ", "")
    code, out = play(revise(f"{SCENES} {READ}", SCENES, None, 교사의_말=part, **WHO))
    assert code == 0, out
    assert "'사소한 것도 귀하게 여기는 마음씨가 고와' (근거" in out


def test_a_sent_back_revision_says_it_is_not_ready(play):
    code, out = play(revise(f"{SCENES} {AGAIN}", SCENES, None, **WHO))
    assert code == 1 and "문장만 따로 내지 않고" in out


def _closed(play, end: str, words: str, who: dict = WHO, **more):
    return play(revise(f"{SCENES} {end}", SCENES, None, 교사의_말=f"- 학생A: {words} = {PROOFS}", **who, **more))


@pytest.mark.parametrize("end", [
    FAKE,
    "이웃 마을 양로원에서 말벗을 하며 정을 나누는 마음씨가 고운 학생임.",
    "바이올린을 능숙하게 켜고 새벽마다 운동장을 달리는 마음씨가 고운 학생임.",
    "밤마다 수학 문제를 풀며 실력을 키우는 마음씨가 고운 학생임.",
])
def test_a_new_fact_in_the_closing_is_sent_back_even_with_two_proofs(play, end):
    for words in ("마음씨가 고운", end.rstrip(".")):          # 한 토막에 대도, 문장째 대도
        assert _closed(play, end, words)[0] == 1


@pytest.mark.parametrize("end", [
    "사소한 것도 귀하게 여기는 마음씨를 지닌 학생임.",
    "사소한 것도 귀하게 여기는 살뜰함이 몸에 밴 학생임.",
    "벌인 일은 손수 매듭짓고 시작한 일을 오래 이어 가는 학생임.",
    "주변을 찬찬히 살펴 빈자리를 찾고 행동으로 옮기는 학생임.",
])
def test_a_plain_reading_of_the_scenes_passes(play, end):
    code, out = _closed(play, end, end.rstrip("."))
    assert code == 0, out


def test_one_new_word_in_the_closing_is_shown_to_the_teacher(play):
    code, out = _closed(play, "사소한 것도 귀하게 여기는 장인 같은 학생임.", "사소한 것도 귀하게 여기는 장인 같은 학생임")
    assert code == 0 and '맺음 문장의 "장인"은(는) 초안이나 메모에 없던 말입니다' in out, out


@pytest.mark.parametrize("ahead", ["뛰어난 변호사로 자랄", "서울대에 들어가 이름난 프로그래머로 자랄", "의사의 길을 걸을", "요리사가 될", "이름난 건축가로 성장할"])
def test_a_job_the_draft_never_named_is_sent_back(play, ahead):
    assert _closed(play, f"알뜰한 마음씨가 고와 앞으로 {ahead} 것임.", "알뜰한 마음씨가 고와")[0] == 1


def test_a_school_subject_or_leadership_is_not_a_job():
    from record_closing import made_up_future
    known = f"{SCENES} 수학 시간에 과학 자료를 씀."
    assert made_up_future(f"{known} 수학과 과학을 익히며 리더십을 기른 학생임.", known) == []
    assert made_up_future(f"{known} {READ}", known) == []


def test_the_label_may_leave_out_the_record_name(play):
    code, out = _closed(play, READ, "사소한 것도 귀하게 여기는 마음씨가 고와", {"skill": "behavior-record", "label": "학생A"})
    assert code == 0, out


@pytest.mark.parametrize("own", ["친구들에게 깊은 믿음을 얻음.", "책임감이 강함.", "학급의 모범이 됨.", "밝고 예의 바름."])
def test_the_teachers_own_ending_is_not_sent_back(play, own):
    old, new = f"{SCENES} 화분에 물을 주는 활동을 진행함. {own}", f"{SCENES} 화분에 물을 줌. {own}"
    code, out = play(revise(new, old, "| 물을 주는 활동을 진행함 | 물을 줌 | 번역투를 줄임 |", **WHO))
    assert code == 0, out


@pytest.mark.parametrize("said", ["맺음 문장은 새로 넣지 말고 고쳐 줘", "새 문장은 추가하지 말고 다듬어 줘", "맞춤법만 확인해 줘", "맞춤법과 번역투만 다시 고쳐 줘"])
def test_a_narrow_request_gets_no_new_closing(play, said):
    old, new = f"{SCENES} 화분에 물을 주는 활동을 진행함.", f"{SCENES} 화분에 물을 줌."
    code, out = play(revise(new, old, "| 물을 주는 활동을 진행함 | 물을 줌 | 번역투를 줄임 |", said=said, **WHO))
    assert code == 0, out


def test_every_kept_word_is_known_to_the_saved_check(play):
    from answer_saved import saved_problems
    text = f"{WRONG} 자신의 계산에서 오류를 찾아 표시함."
    code, out = play(revise(text, text, None, 판단="- 틀렸: 학생이 스스로 찾은 과정이라 그대로 둠\n- 오류: 학생이 스스로 찾은 과정이라 그대로 둠", **ACT))
    assert code == 0, out
    answer = out.split("완성본 시작 =====")[1].split("===== 완성본 끝")[0]
    assert [problem for problem in saved_problems(answer) if problem.key == "saved_lint"] == []

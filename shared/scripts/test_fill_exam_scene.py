"""자료 틀(fill_exam_sheet)과 장면(fill_exam_scene) 시험. 글은 모두 새로 지은 것이다."""
import re
import xml.etree.ElementTree as ET

import pytest

from fill_exam import fill_exam
from fill_exam_clues import _shown_text
from fill_exam_kit import LEAST_HEIGHT, Piece, clashes, corner_png
from fill_exam_media import image_size
from fill_exam_order import _context
from fill_exam_pairs import _digest, _given
from fill_exam_panel import KINDS, all_figures_known, is_new, panel_words, scene_words
from fill_exam_spec import pictures_of
from fill_hwpx import FillError
from test_fill_exam_media import FORM, item
from test_fill_exam_talk import groups_of, made as made_once

pytestmark = pytest.mark.skipif(not FORM.exists(), reason="기본 원안지 양식이 없음")
CUP = '<svg viewBox="0 0 100 60"><rect x="10" y="10" width="60" height="40" fill="none" stroke="#000"/></svg>'
TABLE = {"head": ["용액", "(가)"], "rows": [["염산", "10"], ["모형", {"svg": CUP}]]}
PARTS = [["첫째", "새로 지은 글이다."], ["둘째", "이것도 새로 지은 글이다."]]
PANELS = {
    "칠판": {"title": "학습 내용", "lines": ["1. 기후"], "table": TABLE, "foot": "가상 자료"},
    "전자칠판": {"title": "실험", "figure": {"svg": CUP, "width_mm": 30}},
    "스크린": {"title": "열섬 현상", "lines": ["도시의 기온이 높다."]},
    "신문": {"title": "한빛 신문", "side": "20○○년", "headline": "마을 숲", "lines": ["첫 문단이다.", "둘째 문단이다."]},
    "포스터": {"title": "장터로 오세요", "lines": ["나누어요"], "foot": ["때: 토요일", "곳: 회관"]},
    "편지": {"to": "친구에게", "lines": ["여기는 햇볕이 뜨거워."], "from": "친구가"},
    "안내장": {"title": "공개 수업", "parts": [["때", "○월 ○일"], ["곳", "교실"]], "foot": "○○고등학교"},
    "보고서": {"title": "물 사용 보고서", "parts": PARTS},
    "검색": {"title": "고산 도시", "parts": PARTS},
    "휴대폰": {"title": "모둠방", "me": "나", "talk": [["수아", "주제를 정했어?"], ["나", "응, 정했어."]]},
    "게시판": {"title": "알림판", "parts": [*PARTS, ["셋째", "글"]]},
    "카드": {"parts": [*PARTS, ["셋째", "글"], ["넷째", "글"]]},
    "책": {"side": "머리글", "title": "농부의 하루", "lines": ["첫 문단이다.", "그림 옆 문단이다. " * 9], "picture": "farmerA_stand"},
}
DECORATED = {"칠판": 1, "전자칠판": 2, "스크린": 2, "편지": 1, "보고서": 1, "검색": 2, "휴대폰": 2, "게시판": 3}
SAY = [{"who": "갑", "text": "값이 커져."}, {"who": "을", "text": "아니야, 작아져."}, {"who": "병", "text": "그대로야."}]
BOARD = {"kind": "전자칠판", "title": "실험 결과", "table": {"head": ["용액", "(가)"], "rows": [["염산", "10"]]}}
EXPLAIN = {"kind": "설명", "say": [{"who": "교사", "figure": "teacherL_explain", "text": "표를 봅시다."}], "board": BOARD}
LECTURE = {"kind": "강연", "say": [{"who": "강연자", "figure": "speakerC_talk", "text": "도덕의 범위를 넓혀야 합니다. " * 6}]}


def made(folder, *items) -> tuple:
    """시험 하나에서 여러 번 만들 수 있게 번호 붙인 폴더에 만든다."""
    here = folder / str(len(list(folder.iterdir())))
    here.mkdir()
    return made_once(here, *items)


def panel(kind: str) -> dict:
    return {"kind": kind, **PANELS[kind]}


def texts(xml: str) -> str:
    return re.sub(r"\s+", " ", " ".join(re.findall(r"<hp:t>([^<]*)</hp:t>", xml.replace("<hp:nbSpace/>", " "))))


# ---------------------------------------------------------------- 자료 틀

def test_every_kind_is_tried():
    assert set(PANELS) | {"누리집"} == set(KINDS) and all_figures_known()


@pytest.mark.parametrize("kind", PANELS)
def test_a_frame_keeps_its_words_in_growing_cells(tmp_path, kind):
    xml = made(tmp_path, item(panel=panel(kind)))[0]
    outside = re.sub(r"<hp:container .*?</hp:container>", "", xml, flags=re.S)
    for word in panel_words(panel(kind)):
        assert " ".join(word.split()) in texts(outside), word
    assert f'height="{LEAST_HEIGHT}"' in outside
    if "figure" not in PANELS[kind] and "table" not in PANELS[kind]:
        assert len(groups_of(xml)) == DECORATED.get(kind, 0)
    ET.fromstring(re.sub(r"^<\?xml[^>]*\?>", "", xml))


def test_a_drawing_can_sit_in_a_table_cell(tmp_path):
    xml = made(tmp_path, item(panel=panel("칠판")))[0]
    assert len(groups_of(xml)) == 2 and "가상 자료" in texts(xml)


def test_only_the_old_kinds_go_to_the_old_drawer():
    assert not is_new({"kind": "누리집"}) and not is_new({"kind": "카드", "title": "가"}) and is_new({"kind": "카드", "parts": PARTS})


@pytest.mark.parametrize("bad, word", [
    ({"kind": "두루마리", "title": "가"}, "두루마리|kind"), ({"kind": "편지", "title": "가", "lines": ["글"]}, "title"),
    ({"kind": "휴대폰", "title": "가"}, "talk"), ({"kind": "카드", "parts": PARTS[:1]}, "둘부터"),
    ({"kind": "게시판", "parts": PARTS * 3}, "4개까지"), ({"kind": "검색", "title": "가", "parts": ["글"]}, "parts"),
    ({"kind": "책", "title": "가", "lines": "글"}, "lines"), ({"kind": "칠판", "title": " "}, "title"),
    ({"kind": "칠판", "table": {**TABLE, "caption": "가"}}, "caption"), ({"kind": "칠판", "table": {"head": ["가"], "rows": [["나", "다"]]}}, "칸 수")])
def test_a_wrong_frame_is_refused(tmp_path, bad, word):
    with pytest.raises(FillError, match=word):
        made(tmp_path, item(panel=bad))


# ---------------------------------------------------------------- 장면

def test_a_teacher_explains_beside_a_board(tmp_path):
    xml = made(tmp_path, item(scene=EXPLAIN))[0]
    person = next(one for one in groups_of(xml) if "<hp:pic " in one)
    assert person.count("<hp:pic ") == 1 and person.count("<hp:polygon ") == 1 and person.count("<hp:line ") == 2
    assert "표를 봅시다." in texts(re.sub(r"<hp:container .*?</hp:container>", "", xml, flags=re.S)) and "<hp:t>교사</hp:t>" not in xml


def test_the_teacher_stands_on_the_side_that_faces_the_board(tmp_path):
    left = made(tmp_path, item(scene=EXPLAIN))[0]
    right = made(tmp_path, item(scene={**EXPLAIN, "say": [{**EXPLAIN["say"][0], "figure": "teacherK_explain"}]}))[0]
    assert left.index("실험 결과") < left.index("<hp:pic ") and right.index("실험 결과") > right.index("<hp:pic ")


def test_a_lecture_groups_speaker_podium_and_tail(tmp_path):
    xml = made(tmp_path, item(scene=LECTURE))[0]
    assert [one.count("<hp:pic ") for one in groups_of(xml)] == [3]
    assert [one.count("<hp:pic ") for one in groups_of(made(tmp_path, item(scene={**LECTURE, "podium": False}))[0])] == [1]


def test_three_students_without_figures_share_one_table(tmp_path):
    xml = made(tmp_path, item(scene={"kind": "토의", "title": "주제 : [[(가)]]", "say": SAY}))[0]
    group = groups_of(xml)[-1]
    assert group.count("<hp:pic ") == 1 and all(name in texts(group) for name in "갑을병") and "[[" not in xml


def test_two_or_four_students_sit_at_a_desk(tmp_path):
    four = [*SAY, {"who": "정", "text": "다시 보자."}]
    for say in (SAY[:2], four):
        xml = made(tmp_path, item(scene={"kind": "토의", "say": say, "names": False}))[0]
        assert groups_of(xml)[-1].count("<hp:pic ") == len(say) and "갑" not in texts(groups_of(xml)[-1])


def test_a_backdrop_lies_behind_the_people(tmp_path):
    say = [{**one, "figure": name} for one, name in zip(SAY, ("scholarB_talk", "farmerA_talk"))]
    names = made(tmp_path, item(scene={"kind": "토의", "back": "village", "say": say}))
    group = groups_of(names[0])[-1]
    assert group.count("<hp:pic ") == 3


def test_any_frame_can_stand_above_a_discussion(tmp_path):
    for kind in PANELS:
        xml = made(tmp_path, item(scene={"kind": "토의", "board": panel(kind), "say": SAY[:2]}))[0]
        assert all(word in texts(xml) for word in ("값이 커져.", " ".join(panel_words(panel(kind))[0].split()))), kind


@pytest.mark.parametrize("bad, word", [
    ({"kind": "연극", "say": SAY}, "kind"), ({"kind": "토의"}, "say"), ({"kind": "설명", "say": SAY[:1]}, "board"),
    ({**EXPLAIN, "say": SAY}, "1명까지"), ({"kind": "토의", "say": SAY, "podium": True}, "podium"),
    ({"kind": "토의", "say": SAY, "title": "가", "board": BOARD}, "하나만"), ({"kind": "토의", "say": SAY, "back": "sea"}, "back"),
    ({"kind": "토의", "say": SAY[:2], "together": "discuss_a"}, "3명"), ({"kind": "토의", "say": SAY, "together": "boyA_sit"}, "together"),
    ({"kind": "토의", "say": SAY, "names": "예"}, "names"), ({**LECTURE, "say": [{"who": "가"}]}, "text"),
    ({**EXPLAIN, "board": {"kind": "칠판"}}, "board")])
def test_a_wrong_scene_is_refused(tmp_path, bad, word):
    with pytest.raises(FillError, match=word):
        made(tmp_path, item(scene=bad))


# ---------------------------------------------------------------- 넘침과 겹침

def notes_of(tmp_path, **more) -> str:
    out = tmp_path / f"{len(list(tmp_path.iterdir()))}.hwpx"
    return "\n".join(fill_exam(FORM, {"items": [item(**more)]}, out).notes)


def test_wide_words_and_long_frames_are_told(tmp_path):
    long = "x" * 60
    assert "칸보다 넓어" in notes_of(tmp_path, panel={"kind": "카드", "parts": [["(가)", long], ["(나)", "글"]]})
    assert "단 높이의" in notes_of(tmp_path, panel={"kind": "칠판", "lines": ["긴 글을 적는다."] * 40})
    with pytest.raises(FillError, match="한 단보다 길어"):
        notes_of(tmp_path, panel={"kind": "칠판", "lines": ["긴 글을 적는다."] * 90})


def test_numbers_are_taken_as_words(tmp_path):
    for number, one in enumerate(({"kind": "칠판", "title": 2024, "lines": [5]}, {"kind": "안내장", "title": "가", "parts": [["때", 3]]},
                                  {"kind": "포스터", "title": 1, "foot": 7}, {"kind": "휴대폰", "title": 3, "talk": [["갑", 5]]})):
        folder = tmp_path / str(number)
        folder.mkdir()
        assert made(folder, item(panel=one))


@pytest.mark.parametrize("more, told", [
    ({"panel": {"kind": "칠판", "title": "가", "lines": 0}}, "글 목록"),
    ({"panel": {"kind": ["칠판"], "title": "가"}}, "꼴이어야"),
    ({"panel": {"kind": "책", "lines": ["가"], "picture": ["beaker"]}}, "한 장만"),
    ({"panel": {"kind": "누리집", "title": "가", "lines": ["[[(가)]]"]}}, "빈칸 상자를 쓰지 못함"),
    ({"panel": {"kind": "칠판", "lines": ["**주제 [[(가)]] 이다**"]}}, "표시 밖으로"),
    ({"panel": {"kind": "칠판", "table": {"head": list("가나다라"), "rows": [list("1234")], "widths": [1, 1, 1, 90]}}}, "widths"),
    ({"scene": {"kind": "토의", "say": SAY, "board": {"kind": "누리집", "title": "가", "lines": ["글"]}}}, "다른 틀"),
    ({"scene": {**EXPLAIN, "board": {"kind": "카드", "title": "가", "lines": ["글"]}}}, "다른 틀"),
])
def test_what_cannot_be_drawn_is_told_plainly(tmp_path, more, told):
    with pytest.raises(FillError, match=told):
        made(tmp_path, item(**more))


def test_a_long_name_tag_grows_and_is_told(tmp_path):
    say = [{**LECTURE["say"][0], "who": "조선 후기의 실학자이자 농업을 고치려 한 개혁가"}]
    assert "이름표가" in notes_of(tmp_path, scene={**LECTURE, "names": True, "say": say})


def test_a_long_speech_and_a_tall_picture_are_told(tmp_path):
    say = [{**one, "text": "말이 아주 길어지면 말풍선이 여러 줄이 된다. " * 3} for one in SAY]
    assert "줄을 넘거나" in notes_of(tmp_path, scene={"kind": "토의", "say": say})
    assert "옆 글보다" in notes_of(tmp_path, panel={"kind": "책", "lines": ["짧다."], "picture": {"file": "farmerA_stand", "width_mm": 30}})


def test_good_examples_raise_no_layout_note(tmp_path):
    for more in (*({"panel": panel(kind)} for kind in PANELS), {"scene": EXPLAIN}, {"scene": LECTURE}, {"scene": {"kind": "토의", "say": SAY}}):
        assert not re.search("겹칩니다|넓어|줄여", notes_of(tmp_path, **more)), more


def test_overlaps_are_found():
    def piece(left: int, role: str) -> Piece:
        return Piece((left, 0, 1000, 1000), lambda x, y: "", role)
    assert clashes([piece(0, "그림 갑"), piece(500, "그림 을")], 5000) == ["그림 갑와 그림 을"]
    assert not clashes([piece(0, "그림 갑"), piece(0, "꼬리 갑"), piece(1000, "그림 을")], 5000)
    assert clashes([piece(4500, "그림 갑")], 5000) == ["그림 갑이(가) 단 밖"]


# ---------------------------------------------------------------- 다른 도구가 읽는 글

def test_scene_words_reach_the_other_checks():
    one = item(scene={**EXPLAIN, "board": {**BOARD, "picture": {"file": "beaker", "credit": "가"}}})
    assert "표를 봅시다." in _shown_text(one) and "실험 결과" in _context(one)
    assert any("표를 봅시다." in line for line in _given(one))
    assert [one["file"] for one in pictures_of(one)] == ["beaker"]
    assert _digest(one) != _digest(item(scene=EXPLAIN))


def test_blank_boxes_are_read_without_brackets():
    scene = {"kind": "토의", "title": "주제 : [[(가)]]", "say": SAY, "names": False}
    assert scene_words(scene)[0] == "주제 : (가)" and "갑" not in scene_words(scene)
    assert "갑" in scene_words({**scene, "names": True})


def test_corner_pictures_are_small(tmp_path):
    data = corner_png(0, "#FFFFFF", "#FFFFFF", "#333333", 0.1)
    assert image_size(data, "시험") == (96, 96) and len(data) < 3000

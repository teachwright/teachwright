"""대화 장면(fill_exam_talk)과 그림 묶음(fill_exam_people) 시험. 기본 원안지 양식을 쓴다."""
import re
import subprocess
import sys
import time
import zipfile
from pathlib import Path

import pytest

import fill_exam_people
from fill_exam import fill_exam
from fill_exam_media import image_size
from fill_exam_people import ALIASES, GROUPS, cast, figures, is_person, listing, pack_path, packed, read_packed
from fill_exam_talk import GAP, dialogue_part, lines_of, spread
from fill_hwpx import FillError
from test_fill_exam_media import FORM, SHORT, item, package, png

pytestmark = pytest.mark.skipif(not FORM.exists(), reason="기본 원안지 양식이 없음")
LONG = [{"who": "교사", "figure": "teacher_f",
         "text": "이 왕은 6조의 일을 왕에게 바로 아뢰게 하고, 호패법을 처음 실시했어요. 이 왕이 펼친 다른 정책을 말해 볼까요? "
                 "여러분이 배운 정책 가운데 군사 제도와 관련된 것을 먼저 떠올려 보고, 그 정책이 왕권에 미친 영향까지 설명해 보세요."},
        {"who": "갑", "text": "(가)"}]
PAIR = [{"who": "갑", "text": "비열이 큰 물질은 온도가 천천히 변해."}, {"who": "을", "text": "낮에는 바다에서 육지로 바람이 불어."}]


def made(tmp_path, *items, **more) -> tuple:
    out = tmp_path / "out.hwpx"
    fill_exam(FORM, {"items": list(items)}, out, **more)
    return package(out)


def groups_of(xml: str) -> list[str]:
    return re.findall(r"<hp:container .*?</hp:container>", xml, re.S)


# ---------------------------------------------------------------- 그림 묶음

def test_the_pack_holds_every_listed_picture():
    index = figures()
    assert len(index) == 155 and {one["group"] for one in index.values()} == set(GROUPS)
    with zipfile.ZipFile(pack_path()) as archive:
        assert archive.testzip() is None
        assert {f"{name}.png" for name in index} <= set(archive.namelist())
        for name, one in index.items():
            assert list(image_size(archive.read(f"{name}.png"), "시험")) == one["size"], name


def test_people_know_where_the_head_is_and_things_do_not():
    for name, one in figures().items():
        assert is_person(name) == (one["group"] not in ("props", "lab", "scenes")), name
        if is_person(name):
            assert one["look"] in ("left", "right", "front") and 0.2 < one["head"][0] < 0.8 and 0 <= one["head"][1] < 0.2, name


def test_old_names_still_work_and_partners_face_each_other():
    for left, right in ALIASES.values():
        assert is_person(left) and is_person(right)
    for name in ("student_m1", "student_f1", "student_m2", "student_f2", "teacher_f", "teacher_m"):
        assert [figures()[one]["look"] for one in ALIASES[name]] == ["right", "left"], name


def test_speakers_get_distinct_default_figures():
    chosen = [one["figure"] for one in cast([{"who": "갑"}, {"who": "을", "figure": "student_f1"}, {"who": "병"}, {"who": "정"}])]
    assert len(set(chosen)) == 4 and all(is_person(one) for one in chosen)


def test_the_listing_shows_names_and_directions():
    assert "beaker: 비커" in listing("lab") and "boyA_listen" not in listing("lab")
    assert "boy_left" in listing() and "왼쪽을 봄" in listing("students")
    run = subprocess.run([sys.executable, fill_exam_people.__file__, "없는묶음"], capture_output=True, encoding="utf-8")
    assert run.returncode == 2 and "students" in run.stderr


def test_a_skill_without_the_pack_says_so(monkeypatch):
    monkeypatch.setattr(fill_exam_people, "PACK_PLACES", ())
    with pytest.raises(FillError, match="그림 묶음"):
        packed("beaker")


def test_a_broken_pack_is_told(tmp_path):
    broken = tmp_path / "exam-figures.pack"
    broken.write_bytes(b"not a zip")
    with pytest.raises(FillError, match="꺼낼 수 없음"):
        read_packed(broken / "beaker.png")


# ---------------------------------------------------------------- 가로 배치

def test_short_dialogue_puts_growing_bubbles_above_one_group(tmp_path):
    xml, header, manifest, infos = made(tmp_path, item(dialogue=SHORT))
    [group] = groups_of(xml)
    assert 'rowCnt="4"' in xml and "<hp:tbl" not in group                    # 말풍선은 커지는 표 칸이고, 표는 묶음에 못 들어간다
    assert group.count("<hp:pic ") == 3 and group.count("<hp:polygon ") == 3 and group.count("<hp:line ") == 6
    for person in SHORT:
        assert person["text"] in xml and person["text"] not in group
        assert f"<hp:t>{person['who']}</hp:t>" in group                      # 이름표는 묶음 안의 글이라 고칠 수 있다
    used = set(re.findall(r'binaryItemIDRef="([^"]+)"', xml + header))
    listed = dict(re.findall(r'<opf:item id="(image\d+)" href="(BinData/[^"]+)"', manifest))
    assert used == set(listed)                                               # 쓴 그림이 모두 목록에 있고 남는 것이 없다
    assert all(infos[entry].compress_type == zipfile.ZIP_STORED for entry in listed.values())


def test_bubble_text_keeps_even_word_spaces(tmp_path):
    """좁은 말풍선에서 양쪽 정렬을 하면 낱말 사이가 줄마다 다르게 벌어진다. 줄 간격은 양식의 문두와 같다."""
    xml, header, *_ = made(tmp_path, item(dialogue=SHORT))
    number = re.search(r'<hp:p [^>]*paraPrIDRef="(\d+)"[^>]*><hp:run [^>]*><hp:t>전국에', xml).group(1)
    shape = re.search(rf'<hh:paraPr id="{number}".*?</hh:paraPr>', header, re.S).group(0)
    assert 'horizontal="LEFT"' in shape and 'keepWithNext="0"' in shape and 'value="160"' in shape


def test_the_group_floats_and_every_piece_can_be_ungrouped(tmp_path):
    """한글은 글자처럼 놓인 묶음을 풀면 조각이 흩어지고, 행렬이 한 벌뿐인 조각을 풀면 오류로 멈춘다."""
    [group] = groups_of(made(tmp_path, item(dialogue=PAIR))[0])
    head, tail = group[:group.index("<hp:pic ")], group[group.rindex("</hp:rect>"):]
    assert 'textWrap="IN_FRONT_OF_TEXT"' in head and 'treatAsChar="0"' in tail
    matrices = re.findall(r"<hp:renderingInfo>(.*?)</hp:renderingInfo>", group[len(head):], re.S)
    assert len(matrices) == 2 + 2 + 4 + 2 and all(one.count("scaMatrix") == one.count("rotMatrix") == 2 for one in matrices)


def test_pieces_stay_inside_the_group_and_people_do_not_overlap(tmp_path):
    for people in (PAIR, SHORT, [*SHORT, {"who": "정", "text": "다시 보자."}]):
        folder = tmp_path / str(len(people))
        folder.mkdir()
        [group] = groups_of(made(folder, item(dialogue=people))[0])
        frames = [tuple(map(int, one)) for one in
                  re.findall(r'groupLevel="1".*?<hp:offset x="(-?\d+)" y="(-?\d+)"/><hp:orgSz width="(\d+)" height="(\d+)"', group, re.S)]
        wide, tall = map(int, re.search(r'<hp:orgSz width="(\d+)" height="(\d+)"', group).groups())
        assert all(x >= 0 and y >= 0 and x + w <= wide and y + h <= tall for x, y, w, h in frames)
        persons = sorted(frames[:len(people)])
        assert all(a[0] + a[2] <= b[0] for a, b in zip(persons, persons[1:]))
        assert all(low[1] + low[3] <= name[1] for low, name in zip(frames, frames[-len(people):]))      # 이름표는 그림 아래


def test_table_rows_have_the_same_width(tmp_path):
    xml = made(tmp_path, item(dialogue=SHORT))[0]
    table = re.search(r'<hp:tbl [^>]*rowCnt="4".*?</hp:tbl>', xml, re.S).group(0)
    total = int(re.search(r'<hp:sz width="(\d+)"', table).group(1))
    for row in re.findall(r"<hp:tr>(.*?)</hp:tr>", re.sub(r"<hp:container.*?</hp:container>", "", table, flags=re.S), re.S):
        assert sum(map(int, re.findall(r'<hp:cellSz width="(\d+)"', row))) == total


def test_a_longer_text_gets_a_wider_bubble():
    (first, long), (second, short) = spread(["가나다라마바사 " * 9, "짧은 말이에요 그래요 " * 3], 27000, 1000)
    assert long > short and first + long + GAP <= second + 1


def test_one_line_of_text_gets_a_bubble_of_its_size():
    [(left, width)] = spread(["짧은 말."], 27000, 1000)
    assert width < 27000 // 2 and abs(left + width // 2 - 13500) < 5


def test_closing_marks_do_not_start_a_line():
    lines = [line for line, _ in lines_of("가나다라마.", 5000, 1000)]
    assert lines == ["가나다라", "마."]


def test_same_figure_is_stored_once(tmp_path):
    people = [{"who": "갑", "figure": "boy_right", "text": "가"},
              {"who": "을", "figure": "boy_right", "text": "나"}]
    xml, _, manifest, _ = made(tmp_path, item(dialogue=people), item(dialogue=people))
    assert xml.count("<hp:pic ") == 4
    assert manifest.count("BinData/") == 1 + 4                               # 인물 하나와 말풍선 모서리 넷


# ---------------------------------------------------------------- 세로 배치

def test_long_dialogue_switches_to_figures_beside_bubbles(tmp_path):
    xml = made(tmp_path, item(dialogue=LONG))[0]
    assert 'rowCnt="2" colCnt="2"' in xml and not groups_of(xml)             # 사람마다 한 줄. 겹치는 것이 없어 묶지 않는다
    assert xml.count('rowCnt="4" colCnt="4"') == 2 and xml.count("<hp:pic ") == 2


def test_layout_can_be_forced(tmp_path):
    assert 'rowCnt="3" colCnt="2"' in made(tmp_path, item(dialogue=SHORT, dialogue_layout="column"))[0]


# ---------------------------------------------------------------- 그림 고르기

def test_a_picture_can_be_taken_from_the_pack(tmp_path):
    xml, _, manifest, _ = made(tmp_path, item(picture={"file": "beaker", "caption": "(가)"}), item(picture=["balance", "microscope"]))
    assert xml.count("<hp:pic ") == 3 and manifest.count("BinData/") == 3
    height = int(re.search(r"<hp:pic .*?<hp:sz [^>]*height=\"(\d+)\"", xml, re.S).group(1))
    assert abs(height - 32 * 7200 / 25.4) < 60                               # 너비를 안 적으면 높이 32mm


def test_a_teacher_picture_can_stand_in_for_a_person(tmp_path):
    (tmp_path / "me.png").write_bytes(png(30, 40))
    xml = made(tmp_path, item(dialogue=[{"who": "갑", "figure": "me.png", "text": "가"}]), base_dir=tmp_path)[0]
    assert groups_of(xml)[0].count("<hp:pic ") == 1


@pytest.mark.parametrize("figure", ["dragon", "beaker"])
def test_only_people_can_speak(tmp_path, figure):
    with pytest.raises(FillError, match="figure는"):
        made(tmp_path, item(dialogue=[{"who": "갑", "figure": figure, "text": "가"}]))


def test_student_copy_keeps_the_scene(tmp_path):
    xml = made(tmp_path, item(dialogue=SHORT), student=True)[0]
    assert xml.count("<hp:pic ") == 3 and "hp:markpen" not in xml


# ---------------------------------------------------------------- 검토에서 나온 경우

@pytest.mark.parametrize("who", ["학생 ___", "**갑**", "__갑__"])
def test_marks_in_a_name_are_kept(tmp_path, who):
    [group] = groups_of(made(tmp_path, item(dialogue=[{"who": who, "text": "가"}, {"who": "을", "text": "나"}]))[0])
    assert "**" not in group and "__" not in group


@pytest.mark.parametrize("who, more", [("조선 총독부 관리", 1), ("학생\n갑", 1), ("갑", 0)])
def test_a_long_name_gets_a_taller_plate(tmp_path, who, more):
    people = [{"who": who, "text": "가"}, *({"who": one, "text": "나"} for one in "을병정")]
    [group] = groups_of(made(tmp_path, item(dialogue=people))[0])
    heights = {int(one) for one in re.findall(r'<hp:rect .*?<hp:orgSz width="\d+" height="(\d+)"', group, re.S)}
    assert len(heights) == 1 and (heights.pop() > 2000) == bool(more)


def test_an_equation_wider_than_the_bubble_goes_to_the_side_layout(tmp_path):
    wide = "{{" + "+".join("x^2" for _ in range(9)) + "}}"
    people = [{"who": one, "text": wide} for one in "갑을병"]
    assert not groups_of(made(tmp_path, item(dialogue=people))[0])


def test_a_very_long_text_is_laid_out_quickly(tmp_path):
    start = time.perf_counter()
    with pytest.raises(FillError, match="한 단보다 길어"):
        made(tmp_path, item(dialogue=[{"who": one, "text": "가나다라 마바사 " * 220} for one in "갑을"]))
    assert time.perf_counter() - start < 5


def test_a_narrow_column_and_a_missing_pack_are_told(tmp_path, monkeypatch):
    class Narrow:
        room, writer = 9000, None
        _base, _em = staticmethod(lambda stem: (None, "0")), staticmethod(lambda char: 1000)
    with pytest.raises(FillError, match="너무 좁아"):
        dialogue_part(Narrow, PAIR, None, "문항 1")
    monkeypatch.setattr(fill_exam_people, "PACK_PLACES", ())
    with pytest.raises(FillError, match="자료 상자"):
        made(tmp_path, item(dialogue=PAIR))


def test_a_broken_pack_does_not_block_a_teacher_picture(tmp_path, monkeypatch):
    broken = tmp_path / "exam-figures.pack"
    broken.write_bytes(b"not a zip")
    monkeypatch.setattr(fill_exam_people, "PACK_PLACES", (broken,))
    figures.cache_clear()
    try:
        (tmp_path / "me.png").write_bytes(png(30, 40))
        assert "<hp:pic " in made(tmp_path, item(picture="me.png"), base_dir=tmp_path)[0]
    finally:
        figures.cache_clear()

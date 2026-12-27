"""fill_exam의 직접 그린 그림(figure)과 자료 틀(panel) 시험. 그림과 글은 모두 새로 지은 것이다."""
import re
from pathlib import Path

import pytest

from fill_exam import fill_exam
from fill_exam_figure import check_figure, figure_words
from fill_exam_graph import MM
from fill_exam_pairs import _digest
from fill_hwpx import FillError
from make_hwpx_check import validate_package
from test_fill_exam_graph import FORM, OLD_CODE, item, loose_places, loose_shapes, section
from test_fill_exam_media import png

pytestmark = pytest.mark.skipif(not FORM.exists(), reason="기본 원안지 양식이 없음")
CUP = """<svg viewBox="0 0 200 100"><rect x="20" y="20" width="60" height="70" fill="#eeeeee" stroke="#000"/>
<path d="M20 50H80" fill="none" stroke="#000"/><circle cx="50" cy="70" r="6" fill="#c00000" stroke="#000"/>
<line x1="90" y1="50" x2="130" y2="50" stroke="#000" marker-end="url(#a)"/><text x="160" y="54" font-size="11" text-anchor="middle">○○ 용액</text></svg>"""


def made(tmp_path, **extra):
    out = tmp_path / "out.hwpx"
    fill_exam(FORM, {"items": [item(**extra)]}, out)
    assert validate_package(out) == []
    return section(out)


def svg(inside, box="0 0 200 100"):
    return {"svg": f'<svg viewBox="{box}">{inside}</svg>'}


def test_the_drawing_becomes_shapes_and_editable_words(tmp_path):
    xml = made(tmp_path, figure={"svg": CUP, "width_mm": 80, "caption": "(가)"})
    group = re.search(r"<hp:container .*?</hp:container>", xml, re.S).group(0)
    assert "<hp:ellipse " in group and "<hp:polygon " in group and "○○ 용액" in group and "(가)" in xml
    assert re.search(r'<hp:sz width="(\d+)"', group)[1] == str(round(80 * MM))
    assert "#c00000" not in group.lower()          # 색은 같은 밝기의 회색으로 바뀐다


def test_the_drawing_can_be_ungrouped_in_hangul(tmp_path):
    xml = made(tmp_path, figure=[{"svg": CUP, "width_mm": 45}] * 2)
    assert loose_shapes(xml) == [] and loose_places(xml) == []


def test_a_drawing_that_fills_a_panel_keeps_its_line(tmp_path):
    """자리를 잡는 네모가 칸만큼 넓으면 한글에서 둘째 줄로 밀려 틀이 한 줄 길어진다."""
    xml = made(tmp_path, panel={"kind": "신문", "title": "○○ 소식", "figure": {"svg": CUP}, "lines": ["새로 지은 글이다."]})
    group, holder = (int(re.search(rf'<hp:{tag} (?:(?!</hp:{tag}>).)*?<hp:orgSz width="(\d+)"', part, re.S)[1])
                     for tag, part in (("container", xml), ("rect", xml.split("</hp:container>")[1])))
    assert loose_places(xml) == [] and holder * 10 < group


def test_an_open_line_is_not_closed_into_a_shape(tmp_path):
    xml = made(tmp_path, figure=svg('<path d="M10 10L60 60L110 10" fill="none" stroke="#000"/>'))
    assert xml.count("<hp:line ") == 2 and xml.count("<hp:polygon ") == 1          # 하나는 그림의 바탕


def test_a_full_width_symbol_gets_a_whole_letter_of_room(tmp_path):
    """좁게 세면 글상자가 좁아 한글에서 끝 글자가 사라진다."""
    xml = made(tmp_path, figure={**svg('<text x="100" y="50" font-size="11" text-anchor="middle">○○℃→회</text>'), "width_mm": 80})
    box = int(re.search(r'<hp:drawText lastWidth="(\d+)"', xml)[1])
    assert box >= 5 * 11 * 80 * MM / 200


@pytest.mark.parametrize("figure, said", [
    (svg('<text x="50" y="50" font-size="4">작은 글</text>'), "작음"),
    (svg('<text x="50" y="50" font-size="11">첫 글</text><text x="55" y="50" font-size="11">둘째 글</text>'), "겹침"),
    (svg('<line x1="10" y1="10" x2="260" y2="10" stroke="#000"/>'), "viewBox 밖"),
    (svg('<image href="사진.png" x="0" y="0"/>'), "image"),
])
def test_drawings_that_would_print_badly_are_refused(tmp_path, figure, said):
    with pytest.raises(FillError, match=said):
        made(tmp_path, figure={**figure, "width_mm": 80})
    assert not (tmp_path / "out.hwpx").exists()


def test_more_than_three_drawings_or_unknown_keys_are_refused():
    for value in ([svg("")] * 4, {"svg": CUP, "color": "red"}, {"svg": CUP, "width_mm": 500}, "그림.svg"):
        with pytest.raises(FillError):
            check_figure(value, "문항 1")


@pytest.mark.parametrize("kind", ["신문", "누리집", "카드"])
def test_a_panel_holds_photo_and_words_but_not_the_credit(tmp_path, kind):
    (tmp_path / "사진.png").write_bytes(png(60, 40))
    panel = {"kind": kind, "title": "○○ 자료실", "picture": {"file": str(tmp_path / "사진.png"), "width_mm": 40, "caption": "사진 설명", "credit": "작가 모름(1948)"},
             "lines": ["○ 뽑은 날: 5월"]}
    xml = made(tmp_path, panel=panel)
    assert "○○ 자료실" in xml and "사진 설명" in xml and "뽑은 날" in xml and "<hp:pic " in xml
    assert "작가 모름" not in xml


@pytest.mark.parametrize("panel", [{"kind": "포스터", "title": "가", "lines": ["글"]}, {"kind": "신문", "lines": ["글"]}, {"kind": "신문", "title": "가"},
                                   {"kind": "신문", "title": "가", "lines": []}, {"kind": "신문", "title": "가", "lines": ["글"], "footer": "나"}])
def test_a_panel_without_a_name_or_content_is_refused(tmp_path, panel):
    with pytest.raises(FillError, match="panel"):
        made(tmp_path, panel=panel)


def test_changing_only_the_drawing_or_panel_asks_for_the_clue_check_again():
    codes = {_digest(item()), _digest(item(figure={"svg": CUP})), _digest(item(figure={"svg": CUP.replace("70", "60")})),
             _digest(item(panel={"kind": "카드", "title": "가", "lines": ["글"]}))}
    assert len(codes) == 4
    assert _digest(item()) == OLD_CODE          # 그림이 없는 옛 지시의 표시는 그대로다


def test_words_in_the_drawing_are_read():
    assert figure_words({"svg": CUP, "caption": "(가)"}) == ["○○ 용액", "(가)"]

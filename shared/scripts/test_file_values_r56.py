"""r56 (main 승인 2026-12-20): 만든 파일에서 도구가 읽은 값을 답변에 붙이고, 본문의 수를 그 값과 견준다. 문항 미리보기는 도구가 만든다.

파일은 도구가 쓰는 꼴(make_exam.py의 점수표·정답표, fill_exam의 "문항배점" 줄과 "1. … [4점]" 문두)을 본떠 지어낸 것이다."""

import io
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

import make_answer
from answer_document import FACTS_TITLE, PREVIEW_TITLE, fact_problems, file_facts, own_order_basis, own_preview
from answer_file_values import ORDER_PREVIEW_TITLE
from answer_draft import Draft, Fact, FileFacts
from answer_reading import slide_count
from test_make_answer import answer, with_use

TODAY = "2026-05-12"


def _p(text: str) -> str:
    return f"<hp:p><hp:run><hp:t>{escape(text)}</hp:t></hp:run></hp:p>"


def _table(rows: list[list[str]]) -> str:
    cells = "".join("<hp:tr>" + "".join(f'<hp:tc><hp:cellAddr colAddr="{c}" rowAddr="{r}"/><hp:cellSpan colSpan="1" rowSpan="1"/>{_p(text)}</hp:tc>'
                                        for c, text in enumerate(row)) + "</hp:tr>" for r, row in enumerate(rows))
    return f"<hp:p><hp:run><hp:tbl>{cells}</hp:tbl></hp:run></hp:p>"


def hwpx(*parts: str | list[list[str]]) -> bytes:
    """글은 문단, 목록은 표 (첫 줄이 머리)."""
    body = "".join(_table(part) if isinstance(part, list) else _p(part) for part in parts)
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        archive.writestr("Contents/section0.xml", f'<hs:sec xmlns:hs="s" xmlns:hp="p">{body}</hs:sec>')
    return data.getvalue()


ORDER = ["1번: 짧은 것부터 (AI가 정함) (인쇄 폭 6 → 7.5 → 9)", "2번: 값 순서 (작은 수부터)", "3번: 대상 순서 (A → B → C). 앞머리 대상이 하나인 선지 → …"]


def exam_files(count_line="◈ 문항배점: 선택형 3문항(12점), 서답형 1문항(8점), 총점 20점 - 총 ○면", total="20점", order=()) -> dict[str, bytes]:
    key = hwpx("정답 및 채점 기준", [["선택형 만점", "서답형 만점", "과목 만점"], ["12점", "8점", total]], "선택형 정답",
               [["문항", "배점", "정답", "문항", "배점", "정답"], ["1", "4", "②", "3", "4", "②"], ["2", "4", "①", "", "", ""]],
               *(["선지 순서 기준", *order, "서답형 채점 기준"] if order else []))
    paper = hwpx(count_line, "선택형(3문항)", "1. 그림은 물의 순환을 나타낸 것이다. 옳은 것은? [4점]", "2. 표를 보고 고른 것은? [4점]",
                 "3. 다음 설명으로 옳은 것은? [4점]", "서답형 1. 증발이 일어나는 까닭을 쓰시오. [8점]")
    return {"정답및채점기준.hwpx": key, "문제지_학생용.hwpx": paper}


def _write(tmp_path: Path, files: dict[str, bytes]) -> list[Path]:
    paths = []
    for name, data in files.items():
        (tmp_path / name).write_bytes(data)
        paths.append(tmp_path / name)
    return paths


def test_exam_values_and_preview_are_read_from_the_files(tmp_path):
    facts, preview = file_facts("assessment-items", _write(tmp_path, exam_files()))
    assert [found.shown for found in facts] == ["4문항(선택형 3, 서답형 1), 총점 20점, 선택형 정답 ① 1개 ② 2개"]
    rows = preview.splitlines()[2:]
    assert [row.split(" | ")[0] for row in rows] == ["| 1", "| 2", "| 3", "| 서답형 1"]
    assert [row.rsplit(" | ", 1)[1] for row in rows] == ["② |", "① |", "② |", "정답및채점기준 참고 |"]
    assert "[4점]" not in preview


def test_the_older_count_lines_are_still_read(tmp_path):
    for line in ("◈ 문항배점: 선택형 3문항, 서답형 1문항(20점) - 총 ○면", "선택형 3문항 · 서답형 1문항 (총 20점)", "선택형 3문항(12점) · 서답형 1문항(8점) · 총점 20점"):
        assert file_facts("assessment-items", _write(tmp_path, exam_files(count_line=line)))[1], line


def test_exam_values_are_left_out_when_the_files_disagree(tmp_path):
    """시험지의 문항 수나 총점이 정답표와 다르면 짐작하지 않고 값도 미리보기도 내지 않는다."""
    for files in (exam_files(count_line="◈ 문항배점: 선택형 4문항, 서답형 1문항(20점) - 총 ○면"), exam_files(total="30점"),
                  exam_files(count_line="◈ 문항배점: 선택형 3문항(12점), 서답형 1문항(8점) - 총 ○면")):          # 옛 도구의 꼴은 읽지 않는다
        assert file_facts("assessment-items", _write(tmp_path, files)) == ((), "")


def test_numbers_in_the_body_are_checked_only_with_a_marker():
    facts = (FileFacts("정답및채점기준.hwpx", "", (Fact("15문항", "문항", 15), Fact("100점", "점", 100), Fact("선택형 12문항", "문항", 12, "선택형"),
                                                  Fact("서답형 3문항", "문항", 3, "서답형")), (("①", 3), ("②", 3), ("③", 2), ("④", 2), ("⑤", 2))),)
    for wrong in ("- 총 16문항: 선택형 13문항 + 서답형 3문항", "- 총 15문항: 선택형 11문항 + 서답형 4문항", "- 배점 합계: 총 90점",
                  "최종 정답 번호 분포: ① 4개, ② 2개, ③ 2개, ④ 2개, ⑤ 2개", "만든 시험지는 모두 14문항입니다.", "- 문항 구성: 총 14문항"):
        assert fact_problems(wrong, facts), wrong
    for right in ("- 총 15문항: 선택형(5지선다) 12문항 + 서답형 3문항, 총 100점", "요청하신 20문항 가운데 15문항을 만들었습니다.",
                  "- 총 15문항 = 선택형 12문항 + 서답형 1문항 + 서술형 2문항", "서술형 총 3문항은 채점 기준을 붙였습니다.",
                  "최종 정답 번호 분포(선택형 12문항): ① 3개, ② 3개, ③ 2개, ④ 2개, ⑤ 2개", "1~3차시 활동",
                  "- **정답 번호 분포**: ① 3, ② 3, ③ 2, ④ 2, ⑤ 2개"):
        assert fact_problems(right, facts) == [], right
    # 일부의 수 (r56 검토): 주어가 앞에 있거나, 뒤에 "가운데·을"이 오거나, 분포를 일부만 적은 줄은 견주지 않는다
    for part in ("선택형은 총 12문항, 서답형은 총 3문항입니다.", "선택형은 모두 4점, 서답형은 8점씩입니다.", "서답형 배점은 총 30점입니다.",
                 "검증에서 총 2문항을 고쳤습니다.", "그림 자료가 든 문항은 모두 3문항입니다.", "요청하신 총 20문항 가운데 15문항만 만들었습니다.",
                 "- 총 15문항 가운데 선택형 3문항(4, 7, 11번)은 그래프 자료를 씁니다.", "- 총 15문항, 이 가운데 서답형 1문항은 그림을 그려 답합니다.",
                 "정답 분포: ① 3개, ② 3개로 앞쪽에 몰리지 않게 했습니다."):
        assert fact_problems(part, facts) == [], part
    hours = (FileFacts("진도.hwpx", "", (Fact("68시간", "시간", 68),)),)
    assert fact_problems("1학기는 총 34시간, 2학기는 총 34시간입니다.\n공휴일과 학교 행사로 모두 3시간이 빠집니다.", hours) == []
    assert fact_problems("- 총 70시간", hours)
    slides = (FileFacts("수업.pptx", "", (Fact("12장", "장", 12),)),)
    assert fact_problems("활동 슬라이드는 총 3장, 정리 1장\n- 교과서 총 4쪽(32~35쪽) 분량", slides) == []


def test_ai_preview_is_refused_only_for_exam_results():
    draft = Draft(sections={}, own_name="답변.txt", today=None, names=("정답및채점기준.hwpx",), preview="| 문항 | 문두 (앞부분) | 정답 |")
    for body in ("**문항 미리보기**\n| 문항 | 묻는 내용 | 정답 |\n|---|---|---|\n| 1 | 물의 순환 | ② |", "| 문항 | 정답 |\n|---|---|\n| 1 | ② |"):
        assert own_preview("assessment-items", body, draft)
        assert own_preview("rubric", body, draft) == []
    assert own_preview("assessment-items", "**문항 구성 요약**\n- 총 15문항", draft) == []
    for other in ("| 문항 | 성취기준 | 난이도 | 예상 정답률 |\n|---|---|---|---|", "| 문항 | 고친 내용 | 정답 변화 |\n|---|---|---|"):          # 정답 칸이 없는 표
        assert own_preview("assessment-items", other, draft) == [], other
    no_tool = Draft(sections={}, own_name="답변.txt", today=None, names=("정답및채점기준.hwpx",))          # 도구가 미리보기를 못 만들었으면 막지 않는다
    assert own_preview("assessment-items", "**문항 미리보기**\n| 문항 | 정답 |\n|---|---|\n| 1 | ② |", no_tool) == []


def test_slide_count_reads_the_slide_list(tmp_path):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        archive.writestr("ppt/presentation.xml", '<p:presentation xmlns:p="p"><p:sldIdLst><p:sldId id="256"/><p:sldId id="257"/><p:sldId id="258"/></p:sldIdLst></p:presentation>')
    (tmp_path / "수업.pptx").write_bytes(data.getvalue())
    assert slide_count(tmp_path / "수업.pptx") == 3
    assert [found.shown for found in file_facts("class-slides", [tmp_path / "수업.pptx"])[0]] == ["슬라이드 3장"]


def test_hours_are_read_only_when_they_are_certain(tmp_path):
    lesson = _write(tmp_path, {"지도안.hwpx": hwpx([["차시", "2/4"], ["탐구 질문", "물은 어디로 갈까?"]])})
    assert [found.shown for found in file_facts("lesson-plan", lesson)[0]] == ["차시 2/4"]
    unknown = _write(tmp_path, {"지도안.hwpx": hwpx([["차시", "1/○"]])})
    assert file_facts("lesson-plan", unknown) == ((), "")
    dated = _write(tmp_path, {"지도안.hwpx": hwpx([["일시", "대상", "차시"], ["5/12", "2-3", "2/4"]])})          # 머리 줄 아래의 날짜를 차시로 읽지 않는다 (r56 검토)
    assert file_facts("lesson-plan", dated) == ((), "")
    unit = _write(tmp_path, {"단원설계.hwpx": hwpx([["적용 교육과정", "2022 개정"], ["단원 차시", "8차시"]])})
    assert [found.shown for found in file_facts("unit-design", unit)[0]] == ["단원 8차시"]
    plan = [["시기", "시수/누계", "단원명"], ["3.2.~3.6.", "3/3", "1. 수와 연산"], ["3.9.~3.13.", "4/7", "2. 문자와 식"]]
    assert [found.shown for found in file_facts("course-plan", _write(tmp_path, {"진도.hwpx": hwpx(plan)}))[0]] == ["시수 누계 7시간"]
    broken = [row[:] for row in plan]
    broken[2][1] = "4/8"          # 누계가 시수의 합과 맞지 않으면 읽지 않는다
    assert file_facts("course-plan", _write(tmp_path, {"진도.hwpx": hwpx(broken)})) == ((), "")
    tail = [*plan, ["3.16.~3.20.", "○/○", "3. 방정식"]]          # 끝 줄을 못 읽으면 그 앞의 누계를 전체로 내지 않는다
    assert file_facts("course-plan", _write(tmp_path, {"진도.hwpx": hwpx(tail)})) == ((), "")


def test_answer_numbers_that_are_not_digits_leave_the_values_out(tmp_path):
    """손본 정답표의 번호 칸이 "①", "1²"이어도 멈추지 않고 값을 내지 않는다 (r56 검토)."""
    for odd in ("①", "1²"):
        files = exam_files()
        files["정답및채점기준.hwpx"] = hwpx([["선택형 만점", "서답형 만점", "과목 만점"], ["12점", "8점", "20점"]],
                                           [["문항", "배점", "정답"], [odd, "4", "②"], ["2", "4", "①"], ["3", "4", "②"]])
        assert file_facts("assessment-items", _write(tmp_path, files)) == ((), "")


def exam_answer(files: dict[str, bytes], body: str) -> dict:
    """test_make_answer_notes의 사례 꼴 (그 파일의 doc과 같다. 서로 가져오지 않게 따로 둔다)."""
    sections = {"종류": "결과", "용도": "단원평가", "요청": "중1 과학 물의 순환 단원평가 4문항", "기본값": "- 배점: 선택형 4점, 서답형 8점",
                "본문": body, "확인 필요": "- 한글에서 열어 쪽 수를 확인해 '총 ○면'을 채워 주세요 (자리 1)"}
    return {"skill": "assessment-items", "files": files, "options": (), "today": TODAY, "sections": with_use("assessment-items", sections)}


EXAM_BODY = "**문항 구성 요약**\n- 총 4문항: 선택형 3문항 + 서답형 1문항, 총 20점\n\n**만든 파일**\n- `정답및채점기준.hwpx`\n- `문제지_학생용.hwpx`"
OWN_PREVIEW_BODY = EXAM_BODY.replace("\n\n**만든 파일**", "\n\n**문항 미리보기**\n| 문항 | 묻는 내용 | 정답 |\n|---|---|---|\n| 1 | 물의 순환 | ① |\n\n**만든 파일**")


def test_exam_answer_gets_the_tool_preview_and_values(tmp_path, capsys):
    case = exam_answer(exam_files(), EXAM_BODY)
    draft = tmp_path / "답변.txt"
    draft.write_text("\n".join(f"== {name} ==\n{text}" for name, text in case["sections"].items()), encoding="utf-8")
    files = [str(path) for path in _write(tmp_path, case["files"])]
    code = make_answer.main([str(draft), "--skill", "assessment-items", "--today", TODAY, "--files", *files])
    out = capsys.readouterr().out
    assert code == 0, out
    final = answer(out)
    assert final.index(PREVIEW_TITLE) < final.index("**만든 파일**") < final.index(FACTS_TITLE)
    assert "- `정답및채점기준.hwpx`: 4문항(선택형 3, 서답형 1), 총점 20점, 선택형 정답 ① 1개 ② 2개" in final


def test_order_basis_lines_are_attached_after_the_preview(tmp_path):
    """바147: 선지 순서 기준은 도구가 정답및채점기준에 넣고, 답변에도 도구가 붙인다. 번호가 시험지 선택형과 맞을 때만."""
    _, preview = file_facts("assessment-items", _write(tmp_path, exam_files(order=ORDER)))
    assert preview.index("| 3 |") < preview.index(ORDER_PREVIEW_TITLE) and all(f"- {line}" in preview for line in ORDER)
    assert "서답형 채점 기준" not in preview
    for broken in (ORDER[:2], [ORDER[1], ORDER[0], ORDER[2]]):           # 빠지거나 차례가 다르면 붙이지 않는다
        _, preview = file_facts("assessment-items", _write(tmp_path, exam_files(order=broken)))
        assert ORDER_PREVIEW_TITLE not in preview and "| 3 |" in preview


OWN_ORDER_BODY = EXAM_BODY.replace("\n\n**만든 파일**", "\n\n선지 순서: 1번은 짧은 것부터 놓았습니다.\n\n**만든 파일**")


def test_order_basis_written_by_the_ai_is_blocked(tmp_path):
    draft = Draft(sections={}, own_name="답변.txt", today=None, preview=f"표\n\n{ORDER_PREVIEW_TITLE}\n- {ORDER[0]}")
    assert own_order_basis("assessment-items", OWN_ORDER_BODY, draft)
    assert not own_order_basis("assessment-items", EXAM_BODY, draft)
    assert not own_order_basis("assessment-items", OWN_ORDER_BODY, Draft(sections={}, own_name="답변.txt", today=None, preview="표"))   # 도구가 붙이지 못했으면 막지 않는다


def test_answer_document_knows_the_order_title_without_importing_file_values():
    """answer_document는 answer_file_values가 없는 스킬 묶음에도 들어간다(빌드가 막았다). 제목 앞머리를 따로 갖고, 같은지 여기서 본다."""
    import answer_document
    import answer_file_values
    assert answer_file_values.ORDER_PREVIEW_TITLE.startswith(answer_document.ORDER_PREVIEW_MARK)


def test_a_merged_heading_names_every_column_under_it():
    from xml.etree import ElementTree
    from answer_reading import _xml_units
    cell = lambda col, text, span=1, head=0: (f'<tc header="{head}"><subList><p><run><t>{text}</t></run></p></subList>'          # noqa: E731
                                              f'<cellAddr colAddr="{col}" rowAddr="0"/><cellSpan colSpan="{span}" rowSpan="1"/></tc>')
    table = (f'<sec><tbl><tr>{cell(0, "과목", head=1)}{cell(1, "평가 시기", 2, 1)}</tr>'
             f'<tr>{cell(0, "수학")}{cell(1, "3월")}{cell(2, "[확인 필요]")}</tr></tbl></sec>')
    assert ("수학 평가 시기", "[확인 필요]") in _xml_units(ElementTree.fromstring(table))

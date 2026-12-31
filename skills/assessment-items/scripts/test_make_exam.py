"""지시 하나로 원안지·학생용·정답을 함께 만들기 (Codex 호환 시험 9차 문제 17·20·23·24, 2026-12-15)."""
import json
import re
import zipfile
from html import unescape

import pytest

import make_exam  # 먼저 불러야 저장소에서 shared/scripts를 찾는다
import fill_exam
import make_hwpx
from fill_exam_order import choice_order_notes
from image_search import make_credit
from test_fill_exam_media import png
from test_fill_exam_pairs import with_clues

HEAD = {"school": "○○중학교", "year": 2026, "exam": "광합성 형성평가", "grade": 1, "subject": "과학"}
CHOICES = ["빛이 세지면 기포 수가 늘 줄어든다.", "빛이 4 이상이면 속도가 같다.", "기포는 질소이다.", "빛이 없어도 기포 수는 같다.", "물이 없다."]
ITEM = {"type": "combo_table", "stem": "옳은 것은?", "points": 60, "answer": 2, "layout": "5x1", "choices": CHOICES, "order_by": "길이",
        "verdicts": ["오답: 줄지 않았다", "정답: 4와 5가 같다", "오답: 산소이다", "오답: 빛이 없으면 0이다", "오답: 물에서 했다"]}
WRITTEN = {"type": "written", "stem": "까닭을 쓰시오.", "points": 40}
KEY = [{"type": "heading", "level": 2, "text": "서답형 1 채점 기준"}, {"type": "paragraph", "text": "예시 답안: 빛이 필요하다."}]
INFO = {"header": ["문항", "유형", "내용 영역", "성취기준", "행동 영역", "난이도", "배점", "정답"],
        "rows": [["1", "선택형", "빛", "[9과12-01]", "분석", "보통", "60", ""], ["서답형 1", "서술형", "빛", "[9과12-01]", "탐구", "보통", "40", "별첨"]]}


BASE = {"code": "[9과12-01]", "text": "광합성 과정을 이해하고, 환경 요인과 광합성의 관계를 탐구하는 실험을 설계할 수 있다.", "does": "탐구", "source": "받은 자료 없음"}


def based(spec):
    """근거를 보지 않는 시험의 문항에 근거를 채운다."""
    items = spec.get("items")
    return {**spec, "items": [{"base": BASE, **item} if isinstance(item, dict) and item.get("type") != "passage" else item for item in items]} if isinstance(items, list) else spec


def write(folder, spec, name="지시.json"):
    spec = based(spec)
    (folder / name).write_text(json.dumps(with_clues(spec), ensure_ascii=False), encoding="utf-8")
    return str(folder / name)


def exam(**change):
    spec = {"head": HEAD, "items": [ITEM, WRITTEN], "key": KEY, **change}
    return {key: value for key, value in spec.items() if value is not None}


def xml(path):
    return zipfile.ZipFile(path).read("Contents/section0.xml").decode("utf-8")


def words(path):
    return "".join(re.findall(r"<hp:t>(.*?)</hp:t>", xml(path), re.S))


def test_one_command_makes_teacher_student_and_key_files(tmp_path, capsys):
    out = tmp_path / "결과"
    assert make_exam.main([write(tmp_path, exam(info=INFO)), str(out)]) == 0
    said = capsys.readouterr().out
    assert sorted(path.name for path in out.iterdir()) == sorted([make_exam.TEACHER, make_exam.STUDENT, make_exam.KEY, make_exam.INFO])
    assert "markpen" in xml(out / make_exam.TEACHER) and "markpen" not in xml(out / make_exam.STUDENT)
    assert "나눠 주지 않습니다" in said and "구조 검사 통과" in said
    key, paper = words(out / make_exam.KEY), words(out / make_exam.STUDENT)
    order = sorted(CHOICES, key=paper.index)
    for mark, choice in zip("①②③④⑤", order):
        assert mark + " " + ITEM["verdicts"][CHOICES.index(choice)] in key
    answer = "①②③④⑤"[order.index(CHOICES[1])]
    assert f"1번 정답 {answer}" in key and answer in words(out / make_exam.INFO) and "별첨" in words(out / make_exam.INFO)
    assert "60점" in key and "40점" in key and "100점" in key and "예시 답안" in key
    assert "선지 순서 기준" in key and "1번: 짧은 것부터 (AI가 정함) (인쇄 폭" in key        # 도구가 정한 기준 (바147)
    import answer_file_values                                                       # 답변에도 같은 줄을 도구가 붙인다
    lines = answer_file_values._order_lines(out / make_exam.KEY, 1)
    assert len(lines) == 1 and lines[0].startswith("1번: 짧은 것부터")
    widths = [float(one) for one in lines[0].split("인쇄 폭 ")[1].rstrip(")").split(" → ")]
    assert widths == sorted(widths) and len(widths) == len(order)                      # 시험지에 찍힌 순서의 폭


def test_files_need_a_record_of_every_pair(tmp_path, capsys):
    """바166: 문항 쌍을 대조한 기록이 없으면 하나도 만들지 않고, 미리 보기는 적을 꼴을 알린다."""
    out, source = tmp_path / "결과", tmp_path / "지시.json"
    source.write_text(json.dumps(based(exam()), ensure_ascii=False), encoding="utf-8")
    assert make_exam.main([str(source), str(out)]) == 1 and not out.exists()
    assert "[대조]" in capsys.readouterr().out
    assert make_exam.main([str(source), str(out), "--check"]) == 0 and '"clues"' in capsys.readouterr().out


def test_check_leaves_no_file(tmp_path, capsys):
    out = tmp_path / "결과"
    assert make_exam.main([write(tmp_path, exam()), str(out), "--check"]) == 0
    assert not out.exists() and "아직 만들지 않음" in capsys.readouterr().out


@pytest.mark.parametrize("change, message", [
    ({"key": None}, "서답형 1문항의 채점 기준"), ({"head": None}, "head로 채워야"), ({"key": "글"}, "목록이어야"),
    ({"items": [{key: value for key, value in ITEM.items() if key != "verdicts"}, WRITTEN]}, "verdicts가 없어"),
    ({"key": [*KEY, {"type": "paragraph", "text": "1번 정답 ②. ① 줄지 않았다."}]}, "선택형 1번의 해설이 있음"),
    ({"items": [{**ITEM, "answer": 3}, WRITTEN]}, "answer는 3번"), ({"key": [{"type": "없음"}]}, "")])
def test_any_problem_leaves_nothing_behind(tmp_path, capsys, change, message):
    out = tmp_path / "결과"
    assert make_exam.main([write(tmp_path, exam(**change)), str(out)]) == 1
    said = capsys.readouterr().out
    assert message in said and "하나도 만들지 않았습니다" in said and [path.name for path in tmp_path.iterdir()] == ["지시.json"]


def test_own_files_are_replaced_in_the_same_folder(tmp_path):
    out = tmp_path / "결과"
    assert make_exam.main([write(tmp_path, exam()), str(out)]) == 0
    assert make_exam.main([write(tmp_path, exam(items=[ITEM, {**WRITTEN, "stem": "새 발문을 쓰시오."}])), str(out)]) == 0
    assert "새 발문" in words(out / make_exam.STUDENT) and "새 발문" in words(out / make_exam.TEACHER)


@pytest.mark.parametrize("name", [make_exam.TEACHER, make_exam.STUDENT, make_exam.KEY])
def test_files_saved_by_a_teacher_are_not_replaced(tmp_path, capsys, name):
    source, out = write(tmp_path, exam()), tmp_path / "결과"
    assert make_exam.main([source, str(out)]) == 0
    with zipfile.ZipFile(out / name) as archive:
        entries = {info: archive.read(info) for info in archive.infolist()}
    with zipfile.ZipFile(out / name, "w") as archive:
        for info, data in entries.items():
            archive.writestr(info, re.sub(rb'("lastsaveby" content="text">)[^<]*', rb"\1someone", data))
    before = {path.name: path.read_bytes() for path in out.iterdir()}
    assert make_exam.main([source, str(out)]) == 1 and "덮어쓰지 않음" in capsys.readouterr().out
    assert {path.name: path.read_bytes() for path in out.iterdir()} == before


def test_failed_replacement_restores_the_old_files(tmp_path, monkeypatch):
    out, real, calls = tmp_path / "결과", open, []
    assert make_exam.main([write(tmp_path, exam()), str(out)]) == 0
    before = {path.name: path.read_bytes() for path in out.iterdir()}

    def failing(path, mode="r", *rest, **options):
        calls.append(path) if mode == "wb" else None
        if len(calls) == 3:
            raise PermissionError(13, "잠김", str(path))
        return real(path, mode, *rest, **options)

    monkeypatch.setattr(make_exam, "open", failing, raising=False)
    assert make_exam.main([write(tmp_path, exam(items=[ITEM, {**WRITTEN, "stem": "새 발문을 쓰시오."}])), str(out)]) == 1
    assert {path.name: path.read_bytes() for path in out.iterdir()} == before


def test_old_info_table_is_not_left_beside_a_new_exam(tmp_path, capsys):
    out = tmp_path / "결과"
    assert make_exam.main([write(tmp_path, exam(info=INFO)), str(out)]) == 0
    assert make_exam.main([write(tmp_path, exam()), str(out)]) == 1 and "info를 함께" in capsys.readouterr().out


def test_exam_of_choices_only_and_of_written_only(tmp_path):
    assert make_exam.main([write(tmp_path, exam(items=[{**ITEM, "points": 100}], key=None)), str(tmp_path / "가")]) == 0
    assert make_exam.main([write(tmp_path, exam(items=[{**WRITTEN, "points": 100}])), str(tmp_path / "나")]) == 0


def test_usage_and_school_form(tmp_path, capsys):
    assert make_exam.main([]) == 2 and "--check" in capsys.readouterr().out
    assert make_exam.main([write(tmp_path, exam()), str(tmp_path / "가"), "--form", str(tmp_path / "없음.hwpx")]) == 1
    assert make_exam.main([write(tmp_path, exam()), str(tmp_path / "나"), "--form", str(make_exam.DEFAULT_FORM)]) == 0


def test_marked_paper_needs_a_teacher_name(tmp_path, capsys):
    """정답이 표시된 파일만 "시험지.hwpx"로 나온 일 (문제 24)."""
    source, form = write(tmp_path, exam()), str(make_exam.DEFAULT_FORM)
    assert fill_exam.main([form, source, str(tmp_path / "시험지.hwpx")]) == 1 and "--student를 붙이고" in capsys.readouterr().out
    assert fill_exam.main([form, source, str(tmp_path / "시험지.hwpx"), "--student"]) == 0
    assert fill_exam.main([form, source, str(tmp_path / "시험지_원안지.hwpx")]) == 0 and "형광펜 표시 있음" in capsys.readouterr().out


def test_default_form_without_head_is_refused(tmp_path, capsys):
    source = write(tmp_path, exam(head=None))
    assert fill_exam.main([str(make_exam.DEFAULT_FORM), source, str(tmp_path / "원안지.hwpx")]) == 1 and '"head"' in capsys.readouterr().out


def test_hand_written_choice_explanations_are_refused(tmp_path, capsys):
    """정답 번호는 맞는데 ③과 ④의 까닭만 바뀐 해설은 번호로 잡을 수 없다 (문제 17, 9차 1번째)."""
    write(tmp_path, exam())
    table = {"type": "table", "header": ["문항", "정답"], "rows": [["1", "④"]]}
    hand = [table, {"type": "heading", "text": "1번 정답 ④"}, {"type": "paragraph", "text": "① 물에서 했다."}]
    source = write(tmp_path, {"blocks": hand}, "정답.json")
    assert make_hwpx.main([source, str(tmp_path / "정답.hwpx")]) == 1 and "exam_explain" in capsys.readouterr().out
    source = write(tmp_path, {"blocks": [table, {"type": "exam_explain", "exam": "지시.json"}]}, "정답.json")
    assert make_hwpx.main([source, str(tmp_path / "정답.hwpx")]) == 0


def test_items_with_the_same_answer_are_noted():
    long = {**ITEM, "order": None, "choices": ["물", "흙", "불", "쇠", "빛을 받은 잎에서 녹말이 만들어진다"], "answer": 5}
    named = [(f"문항 {number}", long) for number in (1, 2, 3, 4, 5)]
    notes = " ".join(choice_order_notes(named))
    assert "분포가 고르지 않음(①0 ②0 ③0 ④0 ⑤5)" in notes and "문항 1, 문항 2, 문항 3, 문항 4, 문항 5: 정답 선지가 가장 깁니다" in notes
    even = [(f"문항 {number}", {**ITEM, "order": None, "choices": ["가나", "다라", "마바", "사아", "자차"], "answer": number}) for number in (1, 2, 3)]
    assert choice_order_notes(even) == []


def test_info_rows_must_cover_every_choice_item(tmp_path, capsys):
    """번호가 어긋난 줄의 정답 칸이 조용히 비는 것을 막는다."""
    rows = [["가", *INFO["rows"][0][1:]], INFO["rows"][1]]
    assert make_exam.main([write(tmp_path, exam(info={**INFO, "rows": rows})), str(tmp_path / "가")]) == 1
    assert "선택형 1번 줄이 없음" in capsys.readouterr().out


def test_short_answer_table_in_key_is_left_alone(tmp_path):
    table = {"type": "table", "header": ["문항", "정답"], "rows": [["1", "엽록체"]]}
    assert make_exam.main([write(tmp_path, exam(key=[*KEY, table])), str(tmp_path / "가")]) == 0
    assert "엽록체" in words(tmp_path / "가" / make_exam.KEY)


# ---------------------------------------------------------------- 코드 검토에서 재현된 문제 (2026-12-15)

def test_failure_while_writing_leaves_nothing(tmp_path, monkeypatch, capsys):
    """둘째 파일에서 멈추면 정답이 표시된 원안지만 남던 일."""
    real, calls = open, []

    def failing(path, mode="r", *rest, **options):
        calls.append(path) if mode == "xb" else None
        if len(calls) == 3:
            raise PermissionError(13, "잠김", str(path))
        return real(path, mode, *rest, **options)

    monkeypatch.setattr(make_exam, "open", failing, raising=False)
    assert make_exam.main([write(tmp_path, exam()), str(tmp_path / "가" / "나")]) == 1
    assert calls[-1].name == make_exam.TEACHER and "하나도 만들지 않았습니다" in capsys.readouterr().out
    assert [path.name for path in tmp_path.iterdir()] == ["지시.json"]


def test_folder_is_made_with_its_parents_and_check_sees_changed_files(tmp_path, capsys):
    source, out = write(tmp_path, exam()), tmp_path / "가" / "나"
    assert make_exam.main([source, str(out)]) == 0
    (out / make_exam.STUDENT).write_bytes(b"changed")
    assert make_exam.main([source, str(out), "--check"]) == 1 and "덮어쓰지 않음" in capsys.readouterr().out


def test_info_keeps_the_written_row_numbered_one(tmp_path):
    rows = [INFO["rows"][0], ["1", *INFO["rows"][1][1:]]]
    assert make_exam.main([write(tmp_path, exam(info={**INFO, "rows": rows})), str(tmp_path / "가")]) == 0
    text = words(tmp_path / "가" / make_exam.INFO)
    assert "별첨" in text and text.count("④") == 1


@pytest.mark.parametrize("names, code", [(("문항 번호", "정답"), 0), (("번호", "답"), 0), (("순서", "맞는 것"), 1)])
def test_info_header_names(tmp_path, names, code):
    """머리가 "문항 번호"면 손으로 적은 옛 번호가 그대로 나오던 일."""
    rows = [[*INFO["rows"][0][:-1], "②"], INFO["rows"][1]]
    header = [names[0], *INFO["header"][1:-1], names[1]]
    assert make_exam.main([write(tmp_path, exam(info={"header": header, "rows": rows})), str(tmp_path / "가")]) == code
    if code == 0:
        text = words(tmp_path / "가" / make_exam.INFO)
        assert "④" in text and "②" not in text


@pytest.mark.parametrize("title", ["선택형 1번 정답 ②", "문항 1 정답 ②", "[1번] 정답: ②", "1번 (②)", "1번 해설"])
@pytest.mark.parametrize("kind", ["heading", "paragraph"])
def test_hand_written_titles_are_seen(tmp_path, capsys, title, kind):
    key = [{"type": kind, "text": title}, {"type": "paragraph", "text": "① 줄지 않았다. ② 4와 5가 같다."}, *KEY]
    assert make_exam.main([write(tmp_path, exam(key=key)), str(tmp_path / "가")]) == 1
    assert "선택형 1번의 해설이 있음" in capsys.readouterr().out


def test_explanation_table_is_seen(tmp_path):
    key = [{"type": "table", "header": ["문항", "해설"], "rows": [["1", "① 줄지 않았다."]]}, *KEY]
    assert make_exam.main([write(tmp_path, exam(key=key)), str(tmp_path / "가")]) == 1


@pytest.mark.parametrize("key", [
    [{"type": "heading", "text": "1. 서답형 채점 기준"}, {"type": "paragraph", "text": "정답: ① 이산화 탄소 ② 산소"}],
    [{"type": "heading", "level": 2, "text": "서답형 채점 기준"}, {"type": "heading", "level": 3, "text": "1번"}, {"type": "paragraph", "text": "① 물 ② 산소"}],
    [{"type": "heading", "text": "서답형 정답"}, {"type": "table", "header": ["문항", "정답", "배점"], "rows": [["1", "① 이산화 탄소 ② 산소", "40"]]}]])
def test_blanks_of_written_items_are_not_choices(tmp_path, key):
    assert make_exam.main([write(tmp_path, exam(key=key)), str(tmp_path / "가")]) == 0


def test_written_only_exam_can_have_an_info_table(tmp_path):
    spec = exam(items=[{**WRITTEN, "points": 100}], info={**INFO, "rows": [["100" if cell == "40" else cell for cell in row] for row in INFO["rows"][1:]]})
    assert make_exam.main([write(tmp_path, spec), str(tmp_path / "가")]) == 0


def test_written_before_choice_says_how_to_fix(tmp_path, capsys):
    assert make_exam.main([write(tmp_path, exam(items=[WRITTEN, ITEM])), str(tmp_path / "가")]) == 1
    assert "선택형을 모두 적은 뒤 서답형" in capsys.readouterr().out


@pytest.mark.parametrize("head, title", [({"exam": "1학기말고사"}, "1학기 기말고사"), ({"exam": "2학기 중간고사"}, "2학기 중간고사"),
                                         ({"exam": "2026학년도 ○학기 중간고사"}, "○학기 중간고사"), ({"exam": "학기말 시험"}, "○학기 학기말 시험")])
def test_term_written_in_the_exam_name_is_used(tmp_path, head, title):
    assert make_exam.main([write(tmp_path, exam(head={**HEAD, **head}, no_info="필요 없다고 함")), str(tmp_path / "가")]) == 0
    assert f"2026학년도 {title}" in words(tmp_path / "가" / make_exam.STUDENT)


@pytest.mark.parametrize("head, message", [({}, "school, exam, grade, subject"), ({**HEAD, "school": ""}, "빠진 값: school"),
                                           ({**HEAD, "term": 2, "exam": "1학기 중간고사"}, "하나로 맞춰")])
def test_head_must_have_the_basic_values(tmp_path, capsys, head, message):
    assert make_exam.main([write(tmp_path, exam(head=head, no_info="필요 없다고 함")), str(tmp_path / "가")]) == 1
    assert message in capsys.readouterr().out


def test_another_exam_in_the_folder_does_not_block_a_key(tmp_path):
    """가형 지시가 옆에 있을 뿐인 나형의 해설."""
    write(tmp_path, exam(), "가형.json")
    blocks = [{"type": "heading", "text": "1번 정답 ①"}, {"type": "paragraph", "text": "② 산소이다."}]
    assert make_hwpx.main([write(tmp_path, {"blocks": blocks}, "나형_정답.json"), str(tmp_path / "나형.hwpx")]) == 0


def test_hand_explanation_beside_an_exam_block_is_refused(tmp_path, capsys):
    write(tmp_path, exam())
    blocks = [{"type": "exam_table", "exam": "지시.json"}, {"type": "heading", "text": "1번 해설"}, {"type": "paragraph", "text": "① 물에서 했다."}]
    assert make_hwpx.main([write(tmp_path, {"blocks": blocks}, "정답.json"), str(tmp_path / "정답.hwpx")]) == 1
    assert "exam_explain" in capsys.readouterr().out


def test_paper_key_and_info_agree_when_choices_are_moved(tmp_path):
    """길이로 옮긴 문항, 도구가 옮긴 수 선지, ㄱㄴㄷ 조합 문항의 번호가 문제지·해설·정답표·문항정보표에서 같다 (2026-12-17 검토)."""
    grams = {**ITEM, "order_by": None, "points": 20, "stem": "질량은?", "choices": ["50 g", "10 g", "40 g", "20 g", "30 g"], "answer": 3,
             "verdicts": ["오답: 더 무겁다", "오답: 너무 가볍다", "정답: 저울의 값이다", "오답: 절반이다", "오답: 물을 뺐다"]}
    combo = {"type": "combo_table", "stem": "<보기>에서 옳은 것을 모두 고른 것은?", "points": 20, "answer": 4, "bogi": ["잎은 초록색이다.", "잎은 파란색이다.", "잎에는 기공이 있다."],
             "choices": ["ㄴ", "ㄱ", "ㄱ, ㄴ, ㄷ", "ㄱ, ㄷ", "ㄴ, ㄷ"], "verdicts": {"ㄱ": "맞음: 초록색이다", "ㄴ": "틀림: 파랗지 않다", "ㄷ": "맞음: 기공이 있다"}}
    items = [{**ITEM, "points": 20}, grams, combo, WRITTEN]
    rows = [[str(number), "선택형", "빛", "[9과12-01]", "분석", "보통", "20", ""] for number in (1, 2, 3)] + [INFO["rows"][1]]
    out = tmp_path / "결과"
    assert make_exam.main([write(tmp_path, exam(items=items, info={**INFO, "rows": rows})), str(out)]) == 0
    key, info = words(out / make_exam.KEY), words(out / make_exam.INFO)
    answers = []
    for file in (make_exam.TEACHER, make_exam.STUDENT):
        paper, seen = re.sub("<[^>]*>", "", words(out / file)), []          # 원안지의 형광펜 표지를 걷는다
        parts = [paper[paper.index(one["stem"].replace("<", "&lt;").replace(">", "&gt;")):] for one in items]
        for item, part in zip(items[:3], parts):
            spots = [part.index(mark) for mark in "①②③④⑤"]
            assert spots == sorted(spots)
            shown = [re.sub(r"\s", "", part[start + 1:end]) for start, end in zip(spots, [*spots[1:], len(part)])]
            right = re.sub(r"\s", "", item["choices"][item["answer"] - 1])
            [place] = [at for at, text in enumerate(shown[:4] + [shown[4][:len(right)]]) if text == right]
            seen.append("①②③④⑤"[place])
        answers.append(seen)
    assert answers[0] == answers[1] == ["④", "④", "③"]
    for number, mark in enumerate(answers[0], 1):
        assert f"{number}번 정답 {mark}" in key
    assert re.findall("[①-⑤]", info) == answers[0] and "④ 정답: 저울의 값이다" in key and "④ 정답: 4와 5가 같다" in key


def test_a_rubric_with_partial_points_needs_sample_answers_graded(tmp_path, capsys):
    """서답형 채점표에 부분 점수가 있으면 본보기 답을 매겨 본 기록(trials)이 있어야 파일이 나온다 (r75 문항 1)."""
    key = [KEY[0], {"type": "table", "header": ["채점 요소", "배점", "수행 수준"],
                    "rows": [["까닭", "40점", "빛의 세기를 들어 까닭을 씀"], ["", "20점", "빛이라고만 씀"], ["", "0점", "자료만 옮기거나 쓰지 않음"]]}, KEY[1]]
    item = {**WRITTEN, "stem": "기포 수가 달라진 까닭을 빛의 세기를 들어 쓰시오."}
    out = tmp_path / "결과"
    assert make_exam.main([write(tmp_path, exam(items=[ITEM, item], key=key)), str(out)]) == 1
    assert "[매겨 보기]" in capsys.readouterr().out and not out.exists()
    none = "없음: 까닭 하나만 묻는 요소라 답과 까닭이 나뉘지 않음"
    trials = {"1": [{"시킨 것만": ["빛이 세졌기 때문이다.", 40, "빛의 세기를 들어", "빛의 세기를 들어"], "답만": none, "까닭만": none,
                     "자료만": ["기포 수가 달라졌다.", 0, "자료만 옮기거나"], "다른 까닭": ["빛 때문이다.", 20, "빛이라고만 씀"]}]}
    assert make_exam.main([write(tmp_path, exam(items=[ITEM, item], key=key, trials=trials)), str(out)]) == 0, capsys.readouterr().out


CREDIT = "사진: Kim_Lee__Studio · CC BY-SA 4.0 · 위키미디어 공용 · https://commons.wikimedia.org/wiki/File:A__b__c.jpg"


def pictured(tmp_path, *pictures):
    for name in ("가.png", "나.png"):
        (tmp_path / name).write_bytes(png(40, 20))
    return {**ITEM, "picture": list(pictures) if len(pictures) > 1 else pictures[0]}


def test_picture_credits_end_the_key_and_stay_off_the_papers(tmp_path, capsys):
    out = tmp_path / "결과"
    item = pictured(tmp_path, {"file": "가.png", "caption": "(가)", "credit": CREDIT}, {"file": "나.png", "credit": "사진: 국가유산청 · 공공누리 제1유형 · 국가유산포털"})
    info = {**INFO, "rows": [["30" if cell == "60" else cell for cell in row] for row in (INFO["rows"][0], ["2", *INFO["rows"][0][1:]])] + [INFO["rows"][1]]}
    assert make_exam.main([write(tmp_path, exam(items=[ITEM | {"points": 30}, item | {"points": 30, "stem": "그림에 맞는 것은?"}, WRITTEN], info=info)), str(out)]) == 0, capsys.readouterr().out
    key = words(out / make_exam.KEY)
    assert key.count("자료 출처") == 1 and key.index("자료 출처") > key.index("선택형 해설") > key.index("예시 답안")
    tail = key[key.index("자료 출처"):]
    assert "2번 (가)" in tail and CREDIT in tail and "2번 나.png" in tail and "공공누리 제1유형" in tail
    for name in (make_exam.TEACHER, make_exam.STUDENT, make_exam.INFO):
        assert "자료 출처" not in words(out / name) and "Kim_Lee" not in xml(out / name) and "국가유산청" not in xml(out / name)


def test_only_the_file_name_of_a_picture_is_printed(tmp_path):
    """그림 경로에는 교사의 컴퓨터 폴더 이름이 들어 있을 수 있다."""
    folder = tmp_path / "교사폴더"
    folder.mkdir()
    (folder / "가.png").write_bytes(png(40, 20))
    blocks = make_exam.credit_blocks([{**ITEM, "picture": {"file": str(folder / "가.png"), "credit": CREDIT}}])
    assert "1번 가.png" in str(blocks) and "교사폴더" not in str(blocks)


@pytest.mark.parametrize("author, page", [
    ("Kim Lee", "https://www.heritage.go.kr/heri/cul/culSelectDetail.do?ccbaKdcd=11&ccbaAsno=00010000&ccbaCtcd=11&x=1"),
    ("__Kim__", "https://commons.wikimedia.org/wiki/File:Leaf_(__a__).jpg"), ("**별**", "https://commons.wikimedia.org/wiki/File:Leaf_2019-05-03.jpg"),
    ("{{Kim}}", "https://example.org/a"), ("{{김=1}} ①", "https://example.org/b")])
def test_a_found_picture_is_credited_letter_for_letter(tmp_path, capsys, author, page):
    """image_search.py가 준 글과 주소가 바뀌지 않고, 도구가 고칠 수 없는 알림(칸 너비, 날짜, 수식)도 나오지 않는다."""
    credit = make_credit(author, "CC BY-SA 4.0", "위키미디어 공용") + " · " + page
    out = tmp_path / "결과"
    assert make_exam.main([write(tmp_path, exam(items=[pictured(tmp_path, {"file": "가.png", "credit": credit}), WRITTEN])), str(out)]) == 0, capsys.readouterr().out
    said = capsys.readouterr().out
    assert credit in unescape(words(out / make_exam.KEY))
    assert not [word for word in ("칸보다 넓어", "공문서 표기", "수식 안에", "출처") if word in said]


def test_a_blank_caption_falls_back_to_the_file_name():
    blocks = make_exam.credit_blocks([ITEM, {**ITEM, "picture": {"file": "가.png", "caption": " ", "credit": CREDIT}}])
    assert blocks[1]["text"].startswith("2번 가.png: 사진: ")


def test_without_credits_the_key_is_as_before(tmp_path):
    out = tmp_path / "결과"
    assert make_exam.main([write(tmp_path, exam(items=[pictured(tmp_path, {"file": "가.png"}), WRITTEN])), str(out)]) == 0
    assert "자료 출처" not in words(out / make_exam.KEY) and make_exam.credit_blocks([ITEM, pictured(tmp_path, "가.png")]) == []

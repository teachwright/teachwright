"""학생용 답 노출 점검 (2026-12-15 품질 평가 학습지 3건: 이름표·제목·예시로 답이 보이던 것)."""
import json

import pytest

import check_worksheet_answers as check
import make_worksheet


def activity_doc(title="식물의 양분 만들기", second="엽록체에는 초록색 색소가 있다.", standards=None):
    return {"subject": "과학", "unit": "식물과 에너지", "title": title, "goal": "양분을 만드는 과정을 설명할 수 있다.",
            "standards": standards or [], "activities": [{"title": "빈칸에 알맞은 말을 쓰세요.", "parts": [
                {"kind": "text", "text": "식물이 빛에너지로 양분을 만드는 과정을 [[광합성]]이라고 한다."},
                {"kind": "text", "text": second}]}]}


def concept_doc(label="첫째", example="{{x+y=8}}, {{x-y=2}} → {{x=5}}, {{y=3}}"):
    return {"subject": "사회", "unit": "민주주의", "title": "민주주의의 기본 정신", "goal": ["기본 정신을 말할 수 있다."],
            "topics": [{"title": "기본 정신", "rows": [
                {"label": label, "lines": ["성별·재산 때문에 차별받지 않음 → [[평등]]"]},
                {"label": "예", "lines": [example]}]}],
            "questions": [{"kind": "선택형", "text": "사례와 관계 깊은 정신을 고르세요.", "options": ["평등", "자유"],
                           "answer": 1},
                          {"kind": "단답형", "text": "{{x+y=5}}, {{x-y=1}}을 푸시오.", "answer": "x=3, y=2"}]}


@pytest.mark.parametrize("doc, word", [
    (activity_doc(title="광합성 형성평가"), "광합성"),                                  # 제목 (평가 worksheet #5)
    (activity_doc(second="광합성은 엽록체에서 일어난다."), "광합성"),                       # 다른 문장 (평가 worksheet #5)
    (concept_doc(label="평등"), "평등"),                                                # 이름표 (평가 worksheet #3)
])
def test_blank_answer_visible_elsewhere_is_reported(doc, word):
    leaks = check.answer_leaks(doc)
    assert any(f"'{word}'" in leak for leak in leaks)


def test_worked_example_that_solves_a_question_is_reported():
    """개념 예시가 문항을 그대로 풀어 답이 보이면 알린다 (평가 worksheet #4)."""
    leaks = check.answer_leaks(concept_doc(example="{{x+y=5}}, {{x-y=1}} → {{x=3}}, {{y=2}}"))
    assert any("'x=3y=2'" in leak for leak in leaks)


def test_clean_sheet_passes_and_choices_and_standards_do_not_count():
    """보기(선택지)와 학생용에 나오지 않는 성취기준에 답 낱말이 있어도 드러난 것이 아니다."""
    assert check.answer_leaks(concept_doc()) == []
    assert check.answer_leaks(activity_doc(standards=["[9과12-01] 광합성 과정을 이해한다."])) == []


def test_teacher_only_text_is_ignored():
    doc = {"title": "방정식 이해하기", "activities": [{"title": "t", "parts": [
        {"kind": "text", "text": "방정식을 참이 되게 하는 값을 [[해]]라고 한다.", "explain": "해의 뜻"}]}]}
    assert check.answer_leaks(doc) == []


def build(tmp_path, doc, *flags, name="s.hwpx"):
    source = tmp_path / "in.json"
    source.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    out = tmp_path / name
    assert make_worksheet.main([str(source), str(out), *flags]) == 0
    return source, out


@pytest.mark.parametrize("doc, leaked", [
    (activity_doc(title="광합성 형성평가"), True),
    (concept_doc(label="평등"), True),
    (concept_doc(example="{{x+y=5}}, {{x-y=1}} → {{x=3}}, {{y=2}}"), True),
    (activity_doc(), False),
    (concept_doc(), False),
])
def test_built_student_file_fails_when_an_answer_remains(tmp_path, capsys, doc, leaked):
    """만든 학생용 hwpx 에서도 찾고, 명령은 답이 보이면 FIX·종료 코드 1이다."""
    source, out = build(tmp_path, doc, *([check.ALLOW_FLAG] if leaked else []))
    made = capsys.readouterr().err
    assert ("교사에게 꼭 알리세요" in made) is leaked
    assert bool(check.hwpx_leaks(doc, out)) is leaked
    assert ("확인 필요: 학생용에" in made) is leaked          # make_worksheet.py 도 학생용을 만들 때 알린다
    code = check.main([str(source), str(out)])
    printed = capsys.readouterr().out
    assert code == (1 if leaked else 0)
    assert printed.strip().endswith("RESULT: FIX" if leaked else "RESULT: PASS")


def test_teacher_file_is_not_checked_for_leaks(tmp_path, capsys):
    source = tmp_path / "in.json"
    source.write_text(json.dumps(activity_doc(title="광합성 형성평가"), ensure_ascii=False), encoding="utf-8")
    assert make_worksheet.main([str(source), str(tmp_path / "t.hwpx"), "--teacher"]) == 0
    assert "학생용에" not in capsys.readouterr().err


def test_usage_and_unreadable_file(tmp_path):
    assert check.main([]) == 2
    bad = tmp_path / "bad.json"
    bad.write_text("{", encoding="utf-8")
    assert check.main([str(bad)]) == 2


def test_choice_answer_shown_in_a_later_hint_is_reported():
    """선택형 정답 보기를 뒤 문항 풀이 첫머리가 보이면 알린다 (2026-12-15 재평가 worksheet #4)."""
    doc = {"title": "연립방정식", "questions": [
        {"kind": "선택형", "text": "알맞은 식을 고르세요.", "options": ["2x+(x+1)=7", "2x-(x+1)=7"], "answer": 1},
        {"kind": "단답형", "text": "풀어 보세요.", "starter": "2x+(x+1)=7 에서 시작", "answer": "x=2"}]}
    assert any("'2x+(x+1)=7'" in leak for leak in check.answer_leaks(doc))
    doc["questions"][1]["starter"] = "괄호를 먼저 푼다"
    assert check.answer_leaks(doc) == []


def photosynthesis_doc():
    """Codex 호환 시험에서 나온 꼴: 답이 물·빛인데 옆 칸과 설명 글에 그대로 있었다 (2026-12-15)."""
    return {"subject": "과학", "unit": "식물과 에너지", "title": "식물은 어떻게 스스로 먹이를 만들까?", "topics": [
        {"title": "광합성의 뜻", "rows": [{"label": "뜻", "lines": ["식물이 빛에너지를 이용하여 물과 이산화 탄소로부터 스스로 [[양분]]을 만드는 과정"]}]},
        {"title": "광합성에 필요한 것", "rows": [
            {"label": "재료", "lines": ["뿌리에서 흡수한 [[물]]과 잎의 기공으로 들어온 이산화 탄소이다."]},
            {"label": "조건", "lines": ["광합성이 일어나려면 [[빛]]이 필요하다."]}]}],
        "side": {"title": "한눈에 보기", "items": [["재료", "물 + 이산화 탄소"], ["조건", "빛"], ["생성물", "포도당 + 산소"]]}}


def test_one_letter_answers_are_found_as_words():
    leaks = check.answer_leaks(photosynthesis_doc())
    assert len(leaks) == 2
    water, light = (next(m for m in leaks if f"'{word}'" in m) for word in ("물", "빛"))
    assert "topics[1].rows[1].lines[1]" in water and "side.items[1][2]" in water
    assert "side.items[2][2]" in light and "topics[1]" not in light       # "빛에너지"는 답이 아니다


@pytest.mark.parametrize("answer, text, count", [
    ("물", "식물은 물질을 만든다. 물체, 동물", 0), ("빛", "빛에너지와 햇빛", 0), ("수", "설명할 수 있다. 할 수 없다.", 0),
    ("물", "물이 끓는다. 찬 물(얼음) ‘물’", 3), ("빛", "빛", 1), ("해", "이 방정식의 해는 3이다.", 1), ("평등", "불평등", 1),
    ("물", "이산화 탄소와 물로부터 양분을", 1), ("물", "물만으로는 물에서부터 물까지도 물로 물이라는 물과의", 6),
    ("빛", "빛나는 별, 빛깔, 빛에너지", 0), ("물", "식물로부터 물질로 물가 근처", 1)])
def test_count_looks_at_whole_words_for_one_letter(answer, text, count):
    assert check._count(answer, text) == count


def test_student_file_is_not_made_while_an_answer_is_visible(tmp_path, capsys):
    """경고만 내면 AI가 지나치고 답이 보이는 학습지를 냈다 (Codex 호환 시험 문제 12, 2026-12-15)."""
    source, out = tmp_path / "in.json", tmp_path / "학생용.hwpx"
    source.write_text(json.dumps(concept_doc(label="평등"), ensure_ascii=False), encoding="utf-8")
    assert make_worksheet.main([str(source), str(out)]) == 1 and not out.exists()
    first = capsys.readouterr().err
    assert "파일을 만들지 않았습니다" in first and "'평등'" in first and "옛 파일" not in first
    out.write_bytes(b"old")
    assert make_worksheet.main([str(source), str(out)]) == 1
    assert out.read_bytes() == b"old" and "옛 파일이 그대로 남아 있습니다: 학생용.hwpx" in capsys.readouterr().err
    assert make_worksheet.main([str(source), str(tmp_path / "교사용.hwpx"), "--teacher"]) == 0      # 교사용은 막지 않는다


def test_label_that_is_part_of_the_answer_is_a_hint_not_a_block(tmp_path):
    """"빛" 줄의 [[빛에너지]] (Codex 호환 시험 5차). 막지 않고 알린다."""
    from check_worksheet_answers import label_hints, student_gate
    doc = {"topics": [{"title": "필요한 것", "rows": [{"label": "빛", "lines": ["광합성에 필요한 에너지는 [[빛에너지]]이다."]},
                                                   {"label": "기체", "lines": ["잎은 [[이산화 탄소]]를 받아들인다."]}]}]}
    assert len(label_hints(doc)) == 1 and "'빛에너지'" in label_hints(doc)[0]
    assert student_gate(doc, False, tmp_path / "a.hwpx") == [f"확인 필요: {label_hints(doc)[0]}"]


def test_steps_the_student_reads_are_checked_but_the_teacher_time_is_not():
    """실습 지시문이 보기로 여겨져 빈칸 답이 그대로 나갔고, 교사용 시간 15분이 답과 같다고 막혔다 (Codex, 2026-12-30)."""
    doc = activity_doc()
    doc["activities"][0]["parts"].append({"kind": "steps", "items": ["광합성은 양분을 만드는 과정이다. 짝에게 설명하세요."]})
    assert any("광합성" in leak for leak in check.answer_leaks(doc))
    timed = activity_doc()
    timed["activities"][0]["time"] = "15분"
    timed["questions"] = [{"kind": "단답형", "text": "9시 12분부터 9시 27분까지 걸린 시간은?", "answer": "15분"}]
    assert check.answer_leaks(timed) == []

"""make_answer.py의 알림마다: 틀린 글이면 그 알림이 나오고, 알림이 시킨 대로 고치면 통과하고, 그 완성본의 내용도 옳다.

알림대로 고쳤는데 다른 검사가 막는 일을 막는다 (코드 검토, 2026-12-17). 새 알림을 더하면 CASES와 CONTENT에도 더해야 한다.
통과만 보면 맞는 사실을 빼거나 틀린 글을 실어야 통과하는 알림을 찾지 못한다 (코드 검토 2차).
이름과 내용은 모두 지어낸 것이다."""

import io
import re
import zipfile
from pathlib import Path

import pytest

import answer_scene
import make_answer
from answer_notes import NOTES
from answer_rules import CHECKS, DEFAULTS, STOP_AGAIN, STOP_FIRST
from answer_sources import load_source
from test_answer_reading_word import WORD_CASES, WORD_CONTENT
from test_answer_flow import FLOW_CASES, FLOW_CONTENT, READ_WORDS, SCENES
from test_answer_revise import REVISE_CASES, REVISE_CONTENT
from test_file_values_r56 import EXAM_BODY, ORDER, OWN_ORDER_BODY, OWN_PREVIEW_BODY, exam_answer, exam_files
from test_make_answer import MEMO, SENTENCE, TABLE, answer, record, with_said, with_use

DECEMBER = "2026-12-16"
HEAD = "| 문장 | 근거 자료 | 확인 방식 |\n|---|---|---|\n"
HEAD_MANY = "| 학생 | 문장에 쓴 사실 | 근거 자료 | 확인 방식 |\n|---|---|---|---|\n"
FILE = {"학습지.html": "<p>1. 광합성의 뜻을 쓰세요.</p>"}
BLANK = {"학습지.html": "<p>총 ○면</p>"}
MARKED_CELL = {"학습지.html": "<table><tr><td>미제출·백지</td><td>[확인 필요]</td></tr></table>"}
GUIDE = {"종류": "안내", "본문": "적용 교육과정은 2022 개정입니다."}
ASK = {"종류": "질문", "질문": "2"}
APPLIED = "적용: 2022 개정, 고2 물리학, 2026학년도 기준\n[12물리01-01]"


def doc(skill="worksheet", files=None, options=(), today="2026-05-12", **sections):
    """문서 스킬의 답변 글. files는 만든 파일의 이름과 내용."""
    return {"skill": skill, "files": files or {}, "options": options, "today": today,
            "sections": with_use(skill, {key.replace("_", " "): text for key, text in sections.items() if text is not None})}


def rubric_hwpx(areas: list[tuple[int, list[str]]]) -> bytes:
    """평가 영역(만점)·평가 요소 표 하나가 든 hwpx (r51 바130 알림 사례). areas는 (영역 만점, 요소 이름들)."""
    def cell(column, row, text, rows=1):
        return f'<hp:tc><hp:cellAddr colAddr="{column}" rowAddr="{row}"/><hp:cellSpan colSpan="1" rowSpan="{rows}"/><hp:p><hp:run><hp:t>{text}</hp:t></hp:run></hp:p></hp:tc>'
    rows, row = [f"<hp:tr>{cell(0, 0, '평가 영역')}{cell(1, 0, '평가요소')}</hp:tr>"], 1
    for index, (points, names) in enumerate(areas, 1):
        for offset, name in enumerate(names):
            rows.append(f"<hp:tr>{cell(0, row, f'영역{index}({points}점)', len(names)) if offset == 0 else ''}{cell(1, row, name)}</hp:tr>")
            row += 1
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        archive.writestr("Contents/section0.xml", f'<hs:sec xmlns:hs="s" xmlns:hp="p"><hp:tbl>{"".join(rows)}</hp:tbl></hs:sec>')
    return data.getvalue()


TOLD_SAID = "중1 미술 수행평가 채점기준표, 3개 영역으로 나눠서 30점 만점"          # r50 새 요청 3 (바130)


def told_file(areas):
    return doc("rubric", files={"채점기준표.hwpx": rubric_hwpx(areas)}, 종류="결과", 요청=TOLD_SAID, 기본값="- 과제: 주제 표현 작품 제작", 본문="**만든 파일**\n- `채점기준표.hwpx`")


PART_SAID = "고1 공통수학1 1학기 4학점 3개 반 진도표. 중간고사 범위는 2단원까지"          # 여러 항목 번호(진도계획 4번)의 한 항목만 말함 (B1)
TASK_SAID = "고1 공통수학1 1학기 4학점 3개 반 진도표. 수행평가는 실험 보고서"          # 6번의 과제 이름만 표지가 있음 (r50: 쓸 명령은 표지가 든 항목만 note로 싣는다)
HINT_SAID = "중2 수학 일차함수 10차시 단원 설계해 줘"


def command(skill, *options, today="2026-05-12"):
    return {"skill": skill, "options": options, "today": today}


def made(files=FILE, skill="worksheet", extra="", **sections):
    return doc(skill, files, 종류="결과", 본문="- `학습지.html`: 학습지" + extra, **sections)


def rec(memo=MEMO, skill="subject-record", options=(), **sections):
    return {"skill": skill, "memo": memo, "options": options,
            "sections": {key: text for key, text in record(**{key.replace("_", " "): text for key, text in sections.items()}).items() if text is not None}}


def sentence(text, memo=None, evidence=None, skill="subject-record", **sections):
    """한 문장짜리 학생부 답변."""
    memo = memo or f"학생A: {text}"
    return rec(memo, skill, 문장=f"[학생A, 국어 세특]\n{text}", 근거_표=HEAD + f"| 1 | 교사 메모({evidence or memo.partition(': ')[2]}) | 교사 관찰 |", **sections)


def rows(*cells, head=HEAD, confirm="교사 관찰"):
    return head + "\n".join(f"| {' | '.join(row)} | {confirm} |" for row in cells)


def saved(skill, text, today="2026-05-12"):
    return {"skill": skill, "check": text, "today": today}


def stop(kind, where="대화 글"):
    return {"skill": "subject-record", "options": ("--stop", kind, "--where", where)}


FIRST, SECOND = "교사 메모(기울기와 절편의 뜻을 표로 정리해 설명함)", "교사 메모(자료의 단위를 하나씩 확인함)"
WORK = "토론 자료를 표로 정리함"
SHIFT_FIRST, SHIFT_LAST = "토론 자료를 표로 정리함", "도형의 성질을 그림으로 설명함"
SHIFT_TEXT, SHIFT_MEMO = f"{SHIFT_FIRST}. {SHIFT_LAST}.", f"{SHIFT_FIRST}, {SHIFT_LAST}"
ASK_SOURCE = "- 2번째 문장의 근거 자료를 알려 주세요."
TWO = f"[학생A, 수학]\n{WORK}.\n[학생A, 수학 심화]\n도형의 성질을 그림으로 설명함."
TWO_MEMO = f"학생A: {WORK}. 심화 시간에 도형의 성질을 그림으로 설명함."
TWO_ROWS = [("학생A, 수학 1", f"교사 메모({WORK})"), ("학생A, 수학 심화 1", "교사 메모(도형의 성질을 그림으로 설명함)")]
THREE = "\n".join(f"[학생{name}]\n{WORK}." for name in "ABC")
THREE_ASK = "- 세 학생의 문장이 같습니다. 학생마다 다른 장면을 알려 주세요."          # 메모가 같으면 문장만 바꾸지 않고 묻는다 (R8)
THREE_MEMO = "\n".join(f"학생{name}: {WORK}." for name in "ABC")
THREE_ROWS = [(f"학생{name}", "자료 정리", f"교사 메모({WORK})") for name in "ABC"]
OTHER_MEMO = f"학생A: {WORK}.\n학생B: 도형의 성질을 그림으로 설명함."
APART_MEMO = OTHER_MEMO + "\n학생C: 질문을 적어 모둠에 나눔."
APART = f"[학생A]\n{WORK}.\n\n[학생B]\n도형의 성질을 그림으로 설명함.\n\n[학생C]\n질문을 적어 모둠에 나눔."
HEAD_APART = "| 학생 | 문장 | 근거 자료 | 확인 방식 |\n|---|---|---|---|\n"
ESSAY_MEMO = "학생A: 토론에서 발표함\n독후감: 나는 이 책을 읽고 작은 실천이 마을 전체를 바꿀 수 있다는 것을 알게 되었다."
ESSAY = {"memo": ESSAY_MEMO, "evidence": "토론에서 발표함", "받은_자료": "교사 메모, 학생 결과물"}
NEAR = "작은 실천이 모여 마을 전체를 바꿀 수 있다고 발표함."


def behavior(**sections):
    return rec(f"학생A: {WORK}.", "behavior-record", 문장=f"[학생A, 행특]\n{WORK}.", 근거_표=rows(("1", f"교사 메모({WORK})")), **sections)


def closed(ahead):
    """새로 쓴 행발. 전망에 적은 자리만 다르다."""
    text = f"{SCENES} 사소한 것도 귀하게 여기는 마음씨가 고와 앞으로 {ahead} 자랄 것임."
    cells = [(str(number), f"교사 메모({scene.strip(' .')})") for number, scene in enumerate(SCENES.split(". "), 1)]
    return rec(f"학생A: {SCENES}", "behavior-record", 문장=f"[학생A, 행특]\n{text}", 근거_표=rows(*cells, ("4", "1, 2, 3번 문장을 묶은 특성")), 교사의_말=READ_WORDS, 판단="- 씀.: 연필을 쓴 일이라 다른 말로 바꾸면 뜻이 달라짐")


WORKSHEET, RUBRIC, SUBJECT, BEHAVIOR = map(load_source, ("worksheet", "rubric", "subject-record", "behavior-record"))
STOP = f"> {STOP_FIRST}\n> {STOP_AGAIN}"
MARKED = f"**{CHECKS}**\n- [확인 필요] 시행일"
RECORD_TEXT = f"{SUBJECT.notice}\n\n**학생A** (10자 / 30바이트)\n\n자료를 정리함.\n\n**{CHECKS}**\n1. 날짜\n\n그 외 통과\n\n{SUBJECT.end_notice}"
CREDIT = "2: 단원 차시 수와 이 교과의 한 학기 차시 기준 (예: 물리학은 4학점이라 한 학기 {}차시입니다)"

# 알림 이름 -> (틀린 글, 알림이 시킨 대로 고친 글)
SIDE = "\n학생A: 줄넘기를 오래 연습하고 기록함"
SCENE = "| 칸 | 메모 구절 | 누가 | 쓴 곳 |\n|---|---|---|---|\n| 한 일 | 기울기와 절편의 뜻을 표로 정리해 설명함 | 학생 | 1 |"
ASKED, ASKED_LEFT = "\n학생A: \"단위도 볼래?\" 했더니 고개를 끄덕임", "- 단위도 볼래?\" 했더니 고개를 끄덕임: 다른 장면"
STUCK_LINE = "\n학생A: 줄이 자꾸 엉켜서 새 줄을 가져옴"
def scene(memo, rows, text, checks="- 없음"):
    """메모 한 줄을 더해 그 줄로 문장과 뼈대, 근거 표를 채운 답변."""
    table = "| 칸 | 메모 구절 | 누가 | 쓴 곳 |\n|---|---|---|---|\n" + rows
    said = [line.partition(": ")[2] for line in memo.splitlines()]
    evidence = "\n".join(f"| {number} | 교사 메모({said[number - 1]}) | 교사 관찰 |" for number in range(1, text.count(".") + 1))
    return rec(memo, 문장=f"[학생A, 국어 세특]\n{text}", 근거_표=HEAD + evidence, 뼈대=table, 확인_필요=checks)


CUT = "시간이 모자라서 설명 카드를 한 장으로 줄임"
CUT_ROW = f"| 판단 | {CUT} | 학생 | 1 |"
UNSURE = "설명 카드를 만듦\n학생A: 카드 그림을 찾은 건 누군지 모르겠음"
CARD_ROW = "| 한 일 | 설명 카드를 만듦 | 학생 | 1 |"
CASES = {
    **REVISE_CASES,
    **FLOW_CASES,
    **WORD_CASES,
    "section_twice": ("== 종류 ==\n안내\n== 본문 ==\n가\n== 본문 ==\n나", "== 종류 ==\n안내\n== 본문 ==\n가\n나"),
    "outside_section": ("안내입니다\n== 종류 ==\n안내\n== 본문 ==\n가", "== 종류 ==\n안내\n== 본문 ==\n가"),
    "kind": (doc(종류="조회", 본문="가"), doc(종류="안내", 본문="가")),
    "unknown_section": (doc(**GUIDE, 메모="가"), doc(**GUIDE)),
    "notice_words": (doc("rubric", **ASK, 책임_안내="이미 냄. 일정도 알림"), doc("rubric", **ASK, 책임_안내="이미 냄")),
    "empty_section": (doc(종류="안내", 본문=""), doc(**GUIDE)),
    "list_shape": (made(기본값="분량 2쪽"), made(기본값="- 분량 2쪽")),
    "fence": (made(extra="\n```\n미리보기"), made(extra="\n```\n미리보기\n```")),
    "clue_left": (made(FILE, "assessment-items", extra="\n- 3번에 약한 단서가 남아 있습니다"),
                  made(FILE, "assessment-items", extra="\n- 고친 뒤 남은 단서가 없습니다")),
    "lost_line": (doc(종류="질문", 질문="범위: 3단원만 할까요?"), doc(종류="질문", 질문="범위")),
    "private_document": (made(extra="\n문의: minho07@naver.com"), made(extra="\n문의: minho@example.com")),
    "private_record": (rec(MEMO + " 010-1234-5678"), stop("연락처")),
    "record_files": ({**rec(), "files": FILE}, rec()),
    "document_memo": ({**doc(**GUIDE), "memo": "메모"}, doc(**GUIDE)),
    "files_kind": (doc(files=FILE, 종류="안내", 본문="- `학습지.html`"), made()),
    "stop_skill": ({**stop("학생 이름"), "skill": "worksheet"}, doc(**GUIDE)),
    "alone": ({**rec(), **stop("학생 이름")}, stop("학생 이름")),
    "where_alone": (doc(**GUIDE, options=("--where", "대화 글")), doc(**GUIDE)),
    "stop_names": (stop("홍길동"), stop("학생 이름")),
    "own_title": (made(extra="\n\n**확인할 것**\n- 개념"), made(extra="\n\n**형성평가에서 볼 점**\n- 개념")),
    "own_notice": (doc("rubric", 종류="안내", 본문="표입니다.\n" + RUBRIC.notice), doc("rubric", 종류="안내", 본문="표입니다.")),
    "process_body": (doc(종류="결과", 본문="학습지를 만들었습니다. 2번은 그림이 빠져 있습니다.\n- 1쪽 구성"),
                     doc(종류="결과", 본문="**알릴 것**\n- 2번은 그림이 빠져 있습니다.\n- 1쪽 구성")),
    "work_file": (doc(종류="안내", 본문="답변.txt에 적었습니다."), doc(**GUIDE)),
    "file_not_given": (doc(종류="안내", 본문="올려 주신 `평가계획.hwpx`의 3쪽 기준입니다."),
                       doc(종류="안내", 본문="올려 주신 `평가계획.hwpx`의 3쪽 기준입니다.", 받은_파일="평가계획.hwpx")),
    "file_not_told": (doc(files=FILE, 종류="결과", 본문="- 학습지 한 벌"), made()),
    "place_outside": (made(BLANK, extra=" (자리 1)", 확인_필요="- 쪽수 (자리 1)"), made(BLANK, 확인_필요="- 쪽수 (자리 1)")),
    "place_missing": (made(BLANK), made(BLANK, 확인_필요="- 쪽수 (자리 1)")),
    "place_value": (made({"학습지.html": "<p>총점: ○점</p>"}, 자리_아님="1: 양식에 원래 있는 글자입니다"), made({"학습지.html": "<p>총점: ○점</p>"}, 확인_필요="- 총점 (자리 1)")),
    "place_shared": (made({"학습지.html": "<p>학교 이름 ○○중학교</p><p>총점 ○점</p>"}, 확인_필요="- 학교 이름 (자리 1-2)"), made({"학습지.html": "<p>학교 이름 ○○중학교</p><p>총점 ○점</p>"}, 확인_필요="- 학교 이름 (자리 1)\n- 총점 (자리 2)")),
    "place_marked": (made(MARKED_CELL, 자리_아님="1: 위 점수 질문에서 물음"), made(MARKED_CELL, 확인_필요="- 미제출 점수 (자리 1)")),
    "place_to_fill": (made(BLANK, 자리_아님="1: 위 질문에서 쪽수를 물음"), made(BLANK, 확인_필요="- 쪽수 (자리 1)")),
    "place_unknown": (made(BLANK, 확인_필요="- 쪽수 (자리 1-99999999999)"), made(BLANK, 확인_필요="- 쪽수 (자리 1)")),
    "place_excuse": (made(BLANK, 자리_아님="1: 아님"), made(BLANK, 자리_아님="1: 학생이 쪽수를 세어 적는 빈칸")),
    "empty_check": (made(BLANK, 확인_필요="- (자리 1)"), made(BLANK, 확인_필요="- 쪽수 (자리 1)")),
    "guide_question": (doc(종류="안내", 본문=WORKSHEET.ask.first), doc(**ASK)),
    "ask_in_result": (made(질문="2"), made()),
    "year_choice": (doc("rubric", today=DECEMBER, **ASK), doc("rubric", today=DECEMBER, **ASK, 학년도="묻기")),
    "year_words": (doc("rubric", today=DECEMBER, **ASK, 학년도="기본값"), doc("rubric", today=DECEMBER, **ASK, 학년도="교사가 말함: 내년 것")),
    "year_off": (command("worksheet", "--ask", "2", "--year", "ask"), command("worksheet", "--ask", "2")),
    "use": (doc("rubric", 종류="결과", 본문="구성", 용도="시험"), doc("rubric", 종류="결과", 본문="구성", 용도="평가계획, 양식 받음")),
    "draft_first": (command("assessment-items", "--ask", "2", "--use", "단원평가"), command("assessment-items", "--ask", "1: 출제 범위", "2", "--use", "단원평가")),          # 바149 B (r57)
    "use_unasked": (command("assessment-items", "--ask", "2", "--use", "모름"), command("assessment-items", "--ask", "1: 용도", "2", "--use", "모름")),
    "use_skill": (command("worksheet", "--ask", "2", "--use", "모름"), command("worksheet", "--ask", "2")),
    "ask_record": (command("subject-record", "--ask", "자료, 학년"), command("subject-record", "--ask", "자료, 여러 학생")),
    "ask_only": (doc(**GUIDE, options=("--later",)), doc(**GUIDE, 책임_안내="이미 냄")),
    "year_default": (doc("rubric", today=DECEMBER, 종류="결과", 본문="구성", 학년도="기본값"),
                     doc("rubric", today=DECEMBER, 종류="결과", 본문="구성", 학년도="기본값", 기본값="- 학년도: 2026학년도")),
    "ask_number": (doc(종류="질문", 질문="99"), doc(**ASK)),
    "ask_twice": (doc(종류="질문", 질문="2\n2\n1"), doc(종류="질문", 질문="2\n1")),
    "ask_shape": (doc(종류="질문", 질문="분량을 알려 주세요"), doc(**ASK)),
    "ask_free_empty": (doc("unit-design", 종류="질문", 질문="2\n더:"), doc("unit-design", 종류="질문", 질문="2\n더: 한 학기에 34차시가 맞나요?")),
    "ask_free_many": (doc(종류="질문", 질문="2\n더: 언제 쓰나요?"), doc(**ASK)),
    "ask_words": (doc("rubric", 종류="질문", 질문="1: 과제와 평가하고 싶은 역량"), doc("rubric", 종류="질문", 질문="1: 과제")),
    "ask_cut": (doc("unit-design", 종류="질문", 질문="2: 단원 차시 수와"), doc("unit-design", 종류="질문", 질문="2: 단원 차시 수")),
    "ask_files": (doc(종류="질문", 질문="1: 차시 (지도안이 있으면 함께 올려 주세요)"), doc(종류="질문", 질문="1: 차시, 교과서 쪽 PDF 받음, 학교 학습지 양식 받음")),
    "ask_maybe": (doc(종류="질문", 질문="1: 차시, 교과서 있음"), doc(종류="질문", 질문="1: 차시, 교과서 쪽 PDF 받음")),
    "ask_received": (doc(종류="질문", 질문="1: 차시, 사진 받음"), doc(종류="질문", 질문="1: 차시, 교과서 받음")),
    "ask_which": (doc("rubric", 종류="질문", 질문="2: 점수: 총점, 점수"), doc("rubric", 종류="질문", 질문="2: 총점, 영역별 점수")),
    "ask_type": (doc(종류="질문", 질문="2: 분량: 몇 쪽"), doc(종류="질문", 질문="2: 유형과 분량: 복습, 몇 쪽 (기본: 1~2쪽)")),
    # 요청 문장과 견줌
    "said_missing": ({**command("rubric", "--ask", "1,2,3", "--use", "채점기준표"), "bare": True}, command("rubric", "--said", "토론 채점기준표 만들어 줘", "--ask", "1,2,3", "--use", "채점기준표")),
    "said_record": (command("subject-record", "--ask", "자료", "--said", "세특 써 줘"), command("subject-record", "--ask", "자료")),
    "said_long": (command("rubric", "--said", "토론 채점기준표 만들어 줘. " * 40, "--ask", "1,2,3", "--use", "채점기준표"), command("rubric", "--said", "토론 채점기준표 만들어 줘.", "--ask", "1,2,3", "--use", "채점기준표")),
    "said_private": (command("rubric", "--said", "토론 채점기준표 만들어 줘. 010-1234-5678로 연락해", "--ask", "1,2,3", "--use", "채점기준표"), command("rubric", "--said", "토론 채점기준표 만들어 줘. 연락해", "--ask", "1,2,3", "--use", "채점기준표")),
    "said_again": (command("lesson-plan", "--said", "중1 과학 지도안", "--ask", "1,2,3"), command("lesson-plan", "--said", "중1 과학 지도안", "--ask", "1: 단원 또는 주제", "2,3")),
    "said_file": (command("worksheet", "--said", "학습지 만들어 줘", "--ask", "1: 학년, 교과, 단원·차시, 교과서 받음", "2,3"), command("worksheet", "--said", "학습지 만들어 줘", "--ask", "1,2,3")),
    "said_file_other": (command("worksheet", "--said", "학습지 만들어 줘", "--ask", "1,2,3", "--extra", "hwp"), command("worksheet", "--said", "학습지 만들어 줘", "--ask", "1,2,3")),
    "said_file_again": (command("lesson-plan", "--said", "중1 과학 지도안. 학교 양식 첨부했어요", "--ask", "1: 단원 또는 주제", "2", "3"),
                        command("lesson-plan", "--said", "중1 과학 지도안. 학교 양식 첨부했어요", "--ask", "1: 단원 또는 주제", "2", "3: 양식 받음")),
    "said_range": (command("worksheet", "--said", "중2 과학 교과서 pdf 올렸어요. 45~52쪽으로 학습지", "--ask", "범위", "2", "3"), command("worksheet", "--said", "중2 과학 교과서 pdf 올렸어요. 45~52쪽으로 학습지", "--ask", "2", "3")),
    "said_part": (command("course-plan", "--said", PART_SAID, "--ask", "2", "3", "5", "6", "7"), command("course-plan", "--said", PART_SAID, "--ask", "2", "3", "4", "5", "6", "7")),
    "ask_quote": (command("course-plan", "--said", TASK_SAID, "--ask", "2", "3", "4", "5", "7"),
                  command("course-plan", "--said", TASK_SAID, "--ask", "2", "3", "4", "5", "6: 수행평가 시기 (정했으면, 채점기준표나 단원 설계서가 있으면 파일로)", "7", "--said-note", "수행평가 과제 이름: 수행평가는 실험")),          # r50 검토: 과제 이름은 수행평가 낱말과 함께 옮긴다
    "own_preview": (exam_answer(exam_files(), OWN_PREVIEW_BODY), exam_answer(exam_files(), EXAM_BODY)),
    "own_order_basis": (exam_answer(exam_files(order=ORDER), OWN_ORDER_BODY), exam_answer(exam_files(order=ORDER), EXAM_BODY)),
    "fact_differs": (exam_answer(exam_files(), EXAM_BODY.replace("총 4문항", "총 5문항")), exam_answer(exam_files(), EXAM_BODY)),
    "told_file_count": (told_file([(30, ["표현 계획", "조형 표현", "성찰"])]), told_file([(10, ["표현 계획"]), (10, ["조형 표현"]), (10, ["성찰"])])),
    "told_file_total": (told_file([(20, ["표현 계획"]), (20, ["조형 표현"]), (20, ["성찰"])]), told_file([(10, ["표현 계획"]), (10, ["조형 표현"]), (10, ["성찰"])])),
    "said_item_note": (command("course-plan", "--said", PART_SAID, "--ask", "2", "3", "5", "6", "7", "--said-note", "정기시험 날짜와 범위: 중간고사 범위는 2단원까지"),
                       command("course-plan", "--said", PART_SAID, "--ask", "2", "3", "4", "5", "6", "7")),          # r50: 번호 이름의 note는 받지 않는다(번호가 필요 없다는 말일 때만)
    "said_told_hint": (command("unit-design", "--said", HINT_SAID, "--ask", "2: 단원 차시 수", "3"), command("unit-design", "--said", HINT_SAID, "--ask", "2: 이 교과의 한 학기 차시 기준", "3", "--said-note", "단원 차시 수: 10차시")),
    "ask_all": (command("worksheet", "--said", "중2 과학 학습지", "--ask", "1,2,3"), command("worksheet", "--said", "중2 과학 학습지", "--ask", "1: 단원·차시", "2", "3")),
    "said_no_credit": (command("course-plan", "--said", "중1 수학 진도표 만들어 주세요", "--ask", "1: 학기, 학점, 맡은 학급", "2", "3", "4", "5", "6", "7"),
                       command("course-plan", "--said", "중1 수학 진도표 만들어 주세요", "--ask", "1: 학기, 맡은 학급", "2", "3", "4", "5", "6", "7")),
    "said_all": (command("class-slides", "--said", "PPT 15장으로", "--ask", "1,2,3,4"), command("class-slides", "--said", "PPT 15장으로", "--ask", "1,3,4")),
    "said_missed": (command("worksheet", "--said", "중1 과학 형성평가 학습지", "--ask", "1: 단원·차시", "3"), command("worksheet", "--said", "중1 과학 형성평가 학습지", "--ask", "1: 단원·차시", "2: 유형과 분량: 형성평가, 몇 쪽 (기본: 1~2쪽)", "3")),
    "said_type": (command("worksheet", "--said", "국어 독서 감상 학습지", "--ask", "1", "2: 유형과 분량: 활동지, 몇 쪽", "3"), command("worksheet", "--said", "국어 독서 감상 학습지", "--ask", "1,2,3")),
    "said_use": (command("assessment-items", "--said", "중3 영어 시험 문제 좀", "--ask", "1: 출제 범위", "2", "3", "--use", "정기시험"),
                 command("assessment-items", "--said", "중3 영어 시험 문제 좀", "--ask", "1: 용도(형성평가·단원평가·정기시험), 출제 범위 (교과서 쪽 PDF나 수업 자료가 있으면 함께)", "2", "3", "--use", "모름")),
    "said_unit": (command("lesson-plan", "--said", "중2 과학 지금 단원 지도안", "--ask", "1: 단원 또는 주제", "2,3"), command("lesson-plan", "--said", "중2 과학 지금 단원 지도안", "--ask", "1: 단원 또는 주제", "2,3", "--said-note", "단원: 이름이 아님")),
    "said_use_other": (command("assessment-items", "--said", "중2 역사 기말고사 문제 만들어 줘. 쉬운 개념 확인 문제도", "--ask", "1: 출제 범위", "2", "--use", "형성평가"),
                       command("assessment-items", "--said", "중2 역사 기말고사 문제 만들어 줘. 쉬운 개념 확인 문제도", "--ask", "1: 출제 범위", "2,3", "--use", "정기시험")),
    "level_unsaid": (command("assessment-items", "--said", "고2 화학 기말고사 문제", "--ask", "1: 출제 범위", "2,3", "--use", "정기시험, 난이도 말함"),
                     command("assessment-items", "--said", "고2 화학 기말고사 문제", "--ask", "1: 출제 범위", "2,3", "--use", "정기시험")),
    "level_default": ({"skill": "assessment-items", "sections": {"종류": "결과", "본문": "구성", "용도": "정기시험", "기본값": "- 총점 100점"}},
                      {"skill": "assessment-items", "sections": {"종류": "결과", "본문": "구성", "용도": "정기시험", "기본값": "- 난이도: 보통(어려움 20% / 보통 60% / 쉬움 20%). 질문 없이 진행해 기본값으로 정함"}}),
    "said_use_told": (command("assessment-items", "--said", "기말고사 문제", "--ask", "1: 학년, 교과, 용도, 출제 범위", "2,3", "--use", "모름"), command("assessment-items", "--said", "기말고사 문제", "--ask", "1: 학년, 교과, 출제 범위", "2,3", "--use", "정기시험")),
    "said_year_told": (command("rubric", "--said", "2027학년도 토론 채점기준표", "--ask", "1,2,3", "--use", "채점기준표", "--year", "ask", today=DECEMBER),
                       command("rubric", "--said", "2027학년도 토론 채점기준표", "--ask", "1,2,3", "--use", "채점기준표", "--year", "교사가 말함: 2027학년도", today=DECEMBER)),
    "said_year_new": (command("rubric", "--said", "다음 주에 쓸 채점기준표", "--ask", "1,2,3", "--use", "채점기준표", "--year", "교사가 말함: 다음 주", today=DECEMBER),
                      command("rubric", "--said", "다음 주에 쓸 채점기준표", "--ask", "1,2,3", "--use", "채점기준표", "--year", "ask", today=DECEMBER)),
    "said_if_any": (command("lesson-plan", "--said", "지도안, 공개수업이야", "--ask", "1,2,3"), command("lesson-plan", "--said", "지도안, 공개수업이야", "--ask", "1,2,3", "--if-any", "세안 여부(기본은 약안), 학습 환경")),
    "said_reading": (command("lesson-plan", "--said", "수업 공개 연구회에서 쓸 지도안", "--ask", "1,2,3", "--said-note", "모임 이름임"),
                     command("lesson-plan", "--said", "수업 공개 연구회에서 쓸 지도안", "--ask", "1,2,3", "--said-note", "공개수업: 모임 이름임")),
    "year_default_ask": (doc("rubric", today=DECEMBER, 종류="결과", 본문="구성", 학년도="기본값", 기본값="- 학년도: 2026학년도", 질문="3"),
                         doc("rubric", today=DECEMBER, 종류="결과", 본문="구성", 학년도="묻기", 기본값="- 학년도: 2026학년도", 질문="3")),
    "ask_range": (command("rubric", "--ask", "범위", "1", "--use", "채점기준표"), command("rubric", "--ask", "1", "--use", "채점기준표")),
    "standard_skill": (doc(**ASK, 성취기준_후보=APPLIED), doc(**ASK)),
    "ask_credit": (doc("unit-design", 종류="질문", 질문=CREDIT.format(68)), doc("unit-design", 종류="질문", 질문=CREDIT.format(64))),
    "ask_none": (doc(종류="질문"), doc(**ASK)),
    "ask_extra": (doc(**ASK, 덧붙임="보안"), doc(**ASK, 덧붙임="hwp")),
    "ask_if_any": (doc("unit-design", **ASK, 있으면="교무실 자리"), doc("unit-design", **ASK, 있으면="없음")),
    "standard_shape": (doc("unit-design", **ASK, 성취기준_후보=APPLIED + "\n힘을 골랐습니다"),
                       doc("unit-design", **ASK, 성취기준_후보=APPLIED + "\n까닭: 힘을 골랐습니다")),
    "standard_reason": (doc("lesson-plan", **ASK, 성취기준_후보=APPLIED + "\n까닭: 힘을 골랐습니다"), doc("lesson-plan", **ASK, 성취기준_후보=APPLIED)),
    "standard_code": (doc("unit-design", **ASK, 성취기준_후보=APPLIED + "\n[12물리01-99]"), doc("unit-design", **ASK, 성취기준_후보=APPLIED)),
    "memo_missing": (rec(None), rec()),
    "entry_shape": (rec(문장=f"[학생A 홍길동, 수학 세특]\n{SENTENCE}"), rec(문장=f"[학생A, 수학 세특]\n{SENTENCE}")),
    "entry_empty": (rec(문장=f"[학생A]\n{SENTENCE}\n[학생B]"), rec(문장=f"[학생A]\n{SENTENCE}", 못_쓴_학생="- 학생B: 메모에 장면이 없음")),
    "entry_twice": (rec(TWO_MEMO, 문장=TWO.replace(" 심화", ""), 근거_표=rows(*TWO_ROWS)), rec(TWO_MEMO, 문장=TWO, 근거_표=rows(*TWO_ROWS))),
    "over_limit": (rec(options=("--limit", "20")), rec(options=("--limit", "200"))),
    "lint": (sentence("토론 자료를 표로 정리하는 법을 배움."), sentence(f"{WORK}.")),
    "lint_judged": (sentence("교내 병원 놀이의 대본을 작성함."), sentence("교내 병원 놀이의 대본을 작성함.", 판단="병원: 역할놀이의 배경이라 그대로 둡니다")),
    "unsupported": (sentence("토론 자료를 책임감 있게 표로 정리함.", memo=f"학생A: {WORK}"), sentence(f"{WORK}.")),
    "copied": (sentence("토론에서 작은 실천이 마을 전체를 바꿀 수 있다고 발표함.", **ESSAY), sentence("토론에서 마을을 주제로 발표함.", **ESSAY)),
    "copied_near": (sentence(NEAR, **ESSAY), sentence(NEAR, **ESSAY, 판단="학생 글: 학생이 수업에서 발표한 내용입니다")),
    "judged_reason": (sentence("교내 병원 놀이의 대본을 작성함.", 판단="병원: 놀이"),
                      sentence("교내 병원 놀이의 대본을 작성함.", 판단="병원 놀이: 역할놀이의 배경이라 그대로 둡니다")),
    "judged_unused": (rec(판단="간호사: 교과 내용이라 그대로 둡니다"), rec()),
    "names_shape": (rec(바꾼_이름="민준은 학생A"), rec(바꾼_이름="민준 = 학생A")),
    "names_missing": (rec(MEMO.replace("학생A", "민준(가명)")), rec(MEMO.replace("학생A", "민준(가명)"), 바꾼_이름="민준 = 학생A")),
    "names_left": (rec(바꾼_이름="민준 = 학생A", 더_알릴_것="민준이 맡은 역할을 적었습니다."), rec(바꾼_이름="민준 = 학생A", 더_알릴_것="학생A가 맡은 역할을 적었습니다.")),
    "materials": (rec(받은_자료="관찰 기록"), rec(받은_자료="교사 메모")),
    "student_work": (rec(근거_표=TABLE.replace("교사 메모(자료", "활동지(자료")),
                     rec(근거_표=TABLE.replace("교사 메모(자료", "활동지(자료"), 받은_자료="교사 메모, 학생 결과물")),
    "absence_skill": (behavior(장기결석_안내="넣음"), behavior()),
    "absence_switch": (rec(장기결석_안내="없음"), rec(장기결석_안내="넣음")),
    "memo_missed": (rec(MEMO + SIDE), rec(MEMO + SIDE, 쓰지_않은_메모="- 줄넘기를 오래 연습하고 기록함: 다른 장면")),
    "memo_missed_shape": (rec(MEMO + SIDE, 쓰지_않은_메모="- 줄넘기를 오래 연습하고 기록함: 부족해 보여 뺌"), rec(MEMO + SIDE, 쓰지_않은_메모="- 줄넘기를 오래 연습하고 기록함: 다른 장면")),
    "memo_missed_kind": (rec(MEMO + SIDE.replace("줄넘기를 오래 연습하고 기록함", "학원에서 줄넘기를 오래 연습하고 기록함"), 쓰지_않은_메모="- 학원에서 줄넘기를 오래 연습하고 기록함: 학교 밖 활동"),
                         rec(MEMO + SIDE.replace("줄넘기를 오래 연습하고 기록함", "학원에서 줄넘기를 오래 연습하고 기록함"), 뺀_내용="- 학교 밖에서 한 활동", 쓰지_않은_메모="- 학원에서 줄넘기를 오래 연습하고 기록함: 학교 밖 활동")),
    "scene_missing": (rec(), rec(뼈대=SCENE)),
    "scene_unread": (rec(뼈대=SCENE + "\n[학생C]\n| 결과 | 없음 | | |"), rec(뼈대=SCENE)),
    "scene_empty": (rec(뼈대="| 결과 | 없음 | | |"), rec(뼈대=SCENE)),
    "scene_shape": (rec(뼈대=SCENE + "\n| 느낌 | 없음 | | |"), rec(뼈대=SCENE)),
    "scene_not_memo": (rec(뼈대=SCENE + "\n| 결과 | 자신감이 붙음 | 학생 | 1 |"), rec(뼈대=SCENE)),
    "scene_who": (rec(뼈대=SCENE.replace("| 학생 |", "| 이 학생 |")), rec(뼈대=SCENE)),
    "scene_teacher_said": (rec(MEMO + ASKED, 뼈대=SCENE + "\n| 한 일 | 단위도 볼래? | 학생 | 2 |", 쓰지_않은_메모=ASKED_LEFT), rec(MEMO + ASKED, 뼈대=SCENE, 쓰지_않은_메모=ASKED_LEFT)),
    "scene_kind": (rec(뼈대=SCENE.replace("| 1 |", "| 뺌: 부족한 모습 |")), rec(뼈대=SCENE)),
    "scene_unknown": (scene("학생A: 친구와 이야기하다 설명 카드를 만듦", "| 한 일 | 설명 카드를 만듦 | 모름 | 1 |", "설명 카드를 만듦."), scene("학생A: 친구와 이야기하다 설명 카드를 만듦", "| 한 일 | 설명 카드를 만듦 | 학생 | 1 |", "설명 카드를 만듦.")),
    "scene_place": (rec(뼈대=SCENE.replace("| 1 |", "| 9 |")), rec(뼈대=SCENE)),
    "scene_unused": (rec(뼈대=SCENE.replace("| 1 |", "| 2 |")), rec(뼈대=SCENE)),
    "scene_teacher": (rec(뼈대=SCENE.replace("| 학생 |", "| 교사 |")), rec(뼈대=SCENE)),
    "scene_group": (scene("학생A: 모둠이 설명 카드를 만듦", "| 한 일 | 모둠이 설명 카드를 만듦 | 모둠 | 1 |", "설명 카드를 만듦."), scene("학생A: 모둠이 설명 카드를 만듦", "| 한 일 | 모둠이 설명 카드를 만듦 | 모둠 | 1 |", "모둠에서 설명 카드를 만듦.")),
    "scene_reason": (scene(f"학생A: {CUT}", CUT_ROW, "설명 카드를 시간에 맞추어 한 장으로 줄임."), scene(f"학생A: {CUT}", CUT_ROW, "시간이 모자라자 설명 카드를 한 장으로 줄임.")),
    "scene_known_unknown": (scene(f"학생A: {UNSURE}", CARD_ROW + "\n| 한 일 | 카드 그림을 찾은 건 | 모름 | 물음 1, 문장 1 |", "설명 카드를 만듦.", "- 그림은 누가 찾았나요?"), scene(f"학생A: {UNSURE}", CARD_ROW, "설명 카드를 만듦.")),
    "scene_not_unknown": (scene("학생A: 설명 카드를 만듦\n학생A: 순서를 표로 정리함", CARD_ROW + "\n| 한 일 | 순서를 표로 정리함 | 모름 | 물음 1, 문장 1 |", "설명 카드를 만듦.", "- 순서는 누가 정리했나요?"),
                          scene("학생A: 설명 카드를 만듦\n학생A: 순서를 표로 정리함", CARD_ROW + "\n| 한 일 | 순서를 표로 정리함 | 학생 | 1 |", "설명 카드를 만들고 순서를 표로 정리함.")),
    "scene_unclear": (scene(f"학생A: {UNSURE}", CARD_ROW, "카드 그림을 찾아 설명 카드를 만듦."), scene(f"학생A: {UNSURE}", CARD_ROW, "설명 카드를 만듦.")),
    "scene_stock": (scene("학생A: 설명 카드를 만듦\n학생A: 순서를 표로 정리함", CARD_ROW, "교사의 안내에 따라 설명 카드를 만듦. 교사의 안내에 따라 순서를 표로 정리함."), scene("학생A: 설명 카드를 만듦\n학생A: 순서를 표로 정리함", CARD_ROW, "설명 카드를 만듦. 순서를 표로 정리함.")),
    "scene_hidden": (rec(MEMO + STUCK_LINE, 뼈대=SCENE, 뺀_내용="- 이어지지 않는 일"), rec(MEMO + STUCK_LINE, 뼈대=SCENE, 쓰지_않은_메모="- 줄이 자꾸 엉켜서 새 줄을 가져옴: 다른 장면")),
    "scene_blank": (rec(뼈대=SCENE + "\n| 결과 | 없음 | | 모르겠음 |"), rec(뼈대=SCENE + "\n| 결과 | 없음 | | |")),
    "scene_ask_place": (rec(뼈대=SCENE + "\n| 결과 | 없음 | | 물음 3, 문장 1 |"), rec(뼈대=SCENE + "\n| 결과 | 없음 | | 물음 1, 문장 1 |")),
    "scene_vague": (rec(뼈대=SCENE, 확인_필요="- 이 밖에 다른 장면이 있나요?"), rec(뼈대=SCENE, 확인_필요="- 없음")),
    "scene_loose": (rec(뼈대=SCENE, 확인_필요="- 표는 몇 칸이었나요?"), rec(뼈대=SCENE + "\n| 결과 | 없음 | | 물음 1, 문장 1 |", 확인_필요="- 표는 몇 칸이었나요?")),
    "two_questions": (rec(확인_필요="- 다시 쟀나요? 결과는 어떻게 달랐나요?"), rec(확인_필요="- 다시 잰 결과는 처음과 어떻게 달랐나요?")),
    "too_many_checks": (rec(확인_필요="- 가\n- 나\n- 다\n- 라"), rec(확인_필요="- 가, 나\n- 다\n- 라")),
    "page_form": (rec(MEMO.replace("학생A: ", "학생A: 고1 수학. ", 1), 더_알릴_것="- 근거: 고등학교판 95쪽"), rec(MEMO.replace("학생A: ", "학생A: 고1 수학. ", 1), 더_알릴_것="- 근거: [고 p.95]")),
    "page_level": (rec(MEMO.replace("학생A: ", "학생A: 고1 수학. ", 1), 더_알릴_것="- 근거: [고 p.95], [중 p.88]"), rec(MEMO.replace("학생A: ", "학생A: 고1 수학. ", 1), 더_알릴_것="- 근거: [고 p.95]. 고1이라 중학교판 쪽수는 달지 않았습니다.")),
    "page_mixed": (rec(더_알릴_것="- 근거: [고 p.95], [중 p.88]"), rec(더_알릴_것="- 근거: [고 p.95]")),
    "competency_unknown": (rec(더_알릴_것="- 역량 이름: 교과 역량(창의적 사고력, 사회적 탐구 역량)"), rec(더_알릴_것="- 역량 이름: 교과 역량(창의적 사고력, 비판적 사고력)")),
    "code_unknown": (rec(더_알릴_것="- 성취기준 [10통사01-02]를 과제 이해에 참고함"), rec(더_알릴_것="- 성취기준 [9수01-01]을 과제 이해에 참고함")),
    "code_not_asked": (rec(더_알릴_것="- 성취기준: 통합사회1의 코드는 [10통사1-01-02]입니다"), rec(더_알릴_것="- 성취기준: 통합사회1의 코드는 [10통사1-01-02]입니다", 확인_필요="- 이 과제의 성취기준이 [10통사1-01-02]가 맞나요?")),
    "page_unknown": (rec(MEMO.replace("학생A: ", "학생A: 고1 수학. ", 1), 더_알릴_것="- 근거: [고 p.999]"), rec(MEMO.replace("학생A: ", "학생A: 고1 수학. ", 1), 더_알릴_것="- 근거: [고 p.95]")),
    "award": (behavior(뺀_내용="- 수상 실적: 수학경시대회 은상은 쓸 수 없습니다", 확인_필요="- 토론대회에서 맡은 역할"),
              behavior(뺀_내용="- 수상 실적: 행특에 쓸 수 없습니다", 확인_필요="- 교내 행사에서 맡은 역할")),
    "new_sentences": ({**rec(), "memo": None, "sections": {"종류": "안내", "본문": f"[학생A, 수학 세특]\n{SENTENCE}"}}, rec()),
    "reason_only": (rec(종류="문장 못 씀", 문장=None, 근거_표=None, 본문=f"[학생A]\n{WORK}.\n[학생B]\n활동 이름만 적혀 있음"),
                    rec(종류="문장 못 씀", 문장=None, 근거_표=None, 본문="[학생B]\n- 활동 이름만 적혀 있음")),
    "about_material": (rec(f"학생A: {WORK}. 학생B: 성실함", 문장=f"[학생A]\n{WORK}.\n[학생B]\n메모가 성실함뿐이라 쓸 수 있는 장면이 없음.", 근거_표=rows(("학생A 1", f"교사 메모({WORK})"), ("학생B 1", "교사 메모(성실함)"))),
                       rec(f"학생A: {WORK}. 학생B: 성실함", 문장=f"[학생A]\n{WORK}.", 근거_표=rows(("1", f"교사 메모({WORK})")), 못_쓴_학생="- 학생B: 메모가 성실함뿐이라 쓸 수 있는 장면이 없음")),
    "table_head": (rec(근거_표=TABLE.replace("| 문장 |", "| 번호 |")), rec()),
    "table_head_many": (rec(THREE_MEMO, 문장=THREE, 근거_표=rows(("1", f"교사 메모({WORK})")), 확인_필요=THREE_ASK), rec(THREE_MEMO, 문장=THREE, 근거_표=rows(*THREE_ROWS, head=HEAD_MANY), 확인_필요=THREE_ASK)),
    "row_cells": (rec(근거_표=TABLE + "\n| 2 | 교사 관찰 |"), rec()),
    "row_unread": (rec(TWO_MEMO, 문장=TWO, 근거_표=rows(("1", TWO_ROWS[0][1]), *TWO_ROWS)), rec(TWO_MEMO, 문장=TWO, 근거_표=rows(*TWO_ROWS))),
    "row_number": (rec(근거_표=rows(("1", FIRST), ("2~3", SECOND))), rec(근거_표=rows(("1", FIRST), ("2", SECOND)))),
    "row_missing": (rec(TWO_MEMO, 문장=TWO, 근거_표=rows(TWO_ROWS[1])), rec(TWO_MEMO, 문장=TWO, 근거_표=rows(*TWO_ROWS))),
    "row_student": (rec(THREE_MEMO, 문장=THREE, 근거_표=rows(*THREE_ROWS[:2], head=HEAD_MANY), 확인_필요=THREE_ASK), rec(THREE_MEMO, 문장=THREE, 근거_표=rows(*THREE_ROWS, head=HEAD_MANY), 확인_필요=THREE_ASK)),
    "prize_ask": (sentence("합창 발표회에서 반주를 맡음", skill="activity-record"), sentence("합창 발표회에서 반주를 맡음", skill="activity-record", 확인_필요="- 발표회에 시상이 있었나요?")),
    "same_sentence": (rec(THREE_MEMO, 문장=THREE, 근거_표=rows(*THREE_ROWS, head=HEAD_MANY)), rec(THREE_MEMO, 문장=THREE, 근거_표=rows(*THREE_ROWS, head=HEAD_MANY), 확인_필요=THREE_ASK)),
    "sentence_label": (sentence(f"학생B와 함께 {WORK}.", memo=f"학생A: {WORK}.", evidence=WORK), sentence(f"모둠원과 함께 {WORK}.", memo=f"학생A: {WORK}.", evidence=WORK)),
    "guide_lint": ({**rec(), "memo": None, "sections": {"종류": "안내", "본문": "| 원문 | 문제 | 수정안 |\n|---|---|---|\n| 발표를 잘함. | 평가어 | 교내 대회에서 수상하여 발표함. |"}},
                   {**rec(), "memo": None, "sections": {"종류": "안내", "본문": "| 원문 | 문제 | 수정안 |\n|---|---|---|\n| 발표를 잘함. | 평가어 | 기울기와 절편의 뜻을 표로 정리하여 설명함. |"}}),
    "saved_lint": (saved("subject-record", RECORD_TEXT.replace("자료를 정리함.", "교내 대회에서 자료를 정리함.")), saved("subject-record", RECORD_TEXT)),
    "row_no_source": (rec(근거_표=rows(("1", FIRST), ("2", "(자료 없음)")), 확인_필요=ASK_SOURCE), rec(근거_표=rows(("1", FIRST)) + "\n| 2 | (자료 없음) | [확인 필요] |", 확인_필요=ASK_SOURCE)),
    "row_no_source_ask": (rec(근거_표=rows(("1", FIRST)) + "\n| 2 | (자료 없음) | [확인 필요] |"), rec(근거_표=rows(("1", FIRST)) + "\n| 2 | (자료 없음) | [확인 필요] |", 확인_필요=ASK_SOURCE)),
    "row_no_part": (rec(근거_표=rows(("1", FIRST), ("2", "교사 메모"))), rec(근거_표=rows(("1", FIRST), ("2", SECOND)))),
    "row_bracket": (rec(근거_표=rows(("1", FIRST), ("2", SECOND + ")"))), rec(근거_표=rows(("1", FIRST), ("2", SECOND)))),
    "row_short": (rec(근거_표=rows(("1", FIRST), ("2", "교사 메모(함)"))), rec(근거_표=rows(("1", FIRST), ("2", "교사 메모(하나씩 확인함)")))),
    "row_cut": (rec(근거_표=rows(("1", FIRST), ("2", "교사 메모(자료의 단위를)"))), rec(근거_표=rows(("1", FIRST), ("2", SECOND)))),
    "told_again": (rec(MEMO + "\n학생A: 한빛대 의대 지원 목표", 확인_필요="- 지원 목표가 의대인 메모가 맞나요?"), rec(MEMO + "\n학생A: 한빛대 의대 지원 목표", 확인_필요="- 지원 목표를 적은 메모가 맞나요?")),
    "odd_word": (rec(확인_필요="- 자료의 이름을 알려 주시면 문장이 구체해집니다."), rec(확인_필요="- 자료의 이름을 알려 주시면 더 구체적으로 쓸 수 있습니다.")),
    "row_not_in_memo": (rec(근거_표=rows(("1", FIRST), ("2", "교사 메모(지어낸 실험을 (자료의 단위를 하나씩 확인함) 하고 우승함)"))), rec()),
    "row_other_student": (rec(OTHER_MEMO, 문장=f"[학생A]\n{WORK}.", 근거_표=rows(("1", "교사 메모(도형의 성질을 그림으로 설명함)"))),
                          rec(OTHER_MEMO, 문장=f"[학생A]\n{WORK}.", 근거_표=rows(("1", f"교사 메모({WORK})")))),
    "row_many": (rec(APART_MEMO, 문장=APART, 근거_표=rows(("학생A, 학생B, 학생C", "1", f"교사 메모({WORK}, 도형의 성질을 그림으로 설명함, 질문을 적어 모둠에 나눔)"), head=HEAD_APART)),
                 rec(APART_MEMO, 문장=APART, 근거_표=rows(("학생A", "1", f"교사 메모({WORK})"), ("학생B", "1", "교사 메모(도형의 성질을 그림으로 설명함)"), ("학생C", "1", "교사 메모(질문을 적어 모둠에 나눔)"), head=HEAD_APART))),
    "row_mixed": (rec(f"학생A는 {WORK}. 학생B는 도형의 성질을 그림으로 설명함.", 문장=f"[학생A]\n{WORK}.", 근거_표=rows(("1", "교사 메모(도형의 성질을 그림으로 설명함)"))),
                  rec(f"학생A는 {WORK}.\n학생B는 도형의 성질을 그림으로 설명함.", 문장=f"[학생A]\n{WORK}.", 근거_표=rows(("1", f"교사 메모({WORK})")))),
    "row_shifted": (rec(f"학생A: {SHIFT_MEMO}", 문장=f"[학생A, 국어 세특]\n{SHIFT_TEXT}", 근거_표=rows(("1", f"교사 메모({SHIFT_LAST})"), ("2", f"교사 메모({SHIFT_FIRST})"))),
                    rec(f"학생A: {SHIFT_MEMO}", 문장=f"[학생A, 국어 세특]\n{SHIFT_TEXT}", 근거_표=rows(("1", f"교사 메모({SHIFT_FIRST})"), ("2", f"교사 메모({SHIFT_LAST})")))),
    "row_apart": (rec(근거_표=rows(("1", FIRST), ("2", "교사 메모(체육 시간에 줄넘기를 오래 함)")), memo=MEMO + "\n학생A: 체육 시간에 줄넘기를 오래 함"), rec(memo=MEMO + "\n학생A: 체육 시간에 줄넘기를 오래 함", 쓰지_않은_메모="- 체육 시간에 줄넘기를 오래 함: 다른 장면")),
    "entry_name": (rec(문장=f"[학생A, 홍길동]\n{SENTENCE}"), rec(문장=f"[학생A, 수학 세특]\n{SENTENCE}")),
    "kind_alone": (doc(**GUIDE, options=("--kind", "안내")), doc(**GUIDE)),
    "row_reference": (rec(근거_표=rows(("1", "2번 장면을 묶은 특성"), ("2", "1번 장면을 묶은 특성"))), rec(근거_표=rows(("1", FIRST), ("2", "1번 장면을 묶은 특성")))),
    "pseudonym_record": (rec(더_알릴_것="민준(가명)의 역할입니다."), rec(더_알릴_것="학생A의 역할입니다.")),
    "pseudonym_document": (doc(종류="안내", 본문="2학년 3반 홍길동(가명)의 풀이입니다."), doc(종류="안내", 본문="학생A의 풀이입니다.")),
    "checks_missing": (doc(종류="안내", 본문="시행일은 `[확인 필요]`입니다."), doc(종류="안내", 본문="시행일은 `[확인 필요]`입니다.", 확인_필요="- 시행일")),
    # 아래는 저장된 답변 검사에서 나온다
    "answer_empty": (saved("worksheet", "\n"), saved("worksheet", "내용")),
    "answer_private": (saved("worksheet", "문의 010-1234-5678"), saved("worksheet", "문의는 교무실로")),
    "notice_place": (saved("rubric", "표입니다.\n\n" + RUBRIC.notice), saved("rubric", RUBRIC.notice + "\n\n표입니다.")),
    "notice_text": (saved("rubric", "표입니다."), saved("rubric", RUBRIC.notice)),
    "defaults_place": (saved("worksheet", f"학습지\n\n**{DEFAULTS}**\n- 2쪽"), saved("worksheet", f"**{DEFAULTS}**\n- 2쪽\n\n학습지")),
    "ask_place": (saved("worksheet", "안녕하세요\n\n" + WORKSHEET.ask.text), saved("worksheet", WORKSHEET.ask.text)),
    "process": (saved("worksheet", "점검을 마쳤습니다.\n내용"), saved("worksheet", "내용")),
    "year_text": (saved("worksheet", "이번 학년도(2026학년도)인가요, 다음 학년도(2027학년도)인가요?"),
                  saved("worksheet", "1. 이번 학년도(2026학년도) 자료인가요, 다음 학년도(2027학년도) 자료인가요?")),
    "year_unasked": (saved("rubric", f"{RUBRIC.notice}\n\n{RUBRIC.ask.text}", DECEMBER), saved("rubric", f"{RUBRIC.notice}\n\n{RUBRIC.ask.text}")),
    "ask_order": (saved("worksheet", WORKSHEET.ask.first + "\n1. 가\n3. 나"), saved("worksheet", WORKSHEET.ask.first + "\n1. 가\n2. 나")),
    "title_name": (saved("worksheet", "**확인할 것**\n- 가"), saved("worksheet", MARKED)),
    "title_twice": (saved("worksheet", MARKED + "\n\n" + MARKED), saved("worksheet", MARKED)),
    "checks_bare": (saved("worksheet", MARKED + "\n- 쪽수"), saved("worksheet", MARKED + "\n- [확인 필요] 쪽수")),
    "checks_empty": (saved("worksheet", f"내용\n\n**{CHECKS}**"), saved("worksheet", f"내용\n\n{MARKED}")),
    "checks_last": (saved("worksheet", MARKED + "\n\n**끝말**\n- 가"), saved("worksheet", "**끝말**\n- 가\n\n" + MARKED)),
    "end_missing": (saved("subject-record", RECORD_TEXT.replace(SUBJECT.end_notice, "끝")), saved("subject-record", RECORD_TEXT)),
    "end_extra": (saved("subject-record", f"{SUBJECT.notice}\n\n자료가 없습니다.\n\n{SUBJECT.end_notice}"), saved("subject-record", f"{SUBJECT.notice}\n\n자료가 없습니다.")),
    "others_pass": (saved("subject-record", RECORD_TEXT.replace("그 외 통과\n\n", "")), saved("subject-record", RECORD_TEXT)),
    "record_checks": (saved("subject-record", RECORD_TEXT.replace(f"**{CHECKS}**\n1. 날짜", "")), saved("subject-record", RECORD_TEXT)),
    "student_text": (saved("subject-record", RECORD_TEXT.replace("1. 날짜", "1. 독후감 날짜")),
                     saved("subject-record", RECORD_TEXT.replace("1. 날짜", "1. 독후감 날짜\n\n" + SUBJECT.student_work))),
    "closing_future": (closed("이름난 건축가로"), closed("이웃이 반기는 어른으로")),
    "award_item": (saved("behavior-record", BEHAVIOR.notice + "\n\n**뺀 내용**\n- 교내 대회 수상: 쓸 수 없음"),
                   saved("behavior-record", BEHAVIOR.notice + "\n\n**뺀 내용**\n- 수상 실적: 쓸 수 없음")),
    "stop_notice": (saved("subject-record", f"{STOP}\n\n{SUBJECT.notice}"), saved("subject-record", STOP)),
    "stop_first": (saved("subject-record", f"실명이 있어 작업을 멈췄습니다.\n{STOP_AGAIN}"), saved("subject-record", STOP)),
    "stop_again": (saved("subject-record", STOP_FIRST), saved("subject-record", STOP)),
    "stop_more": (saved("subject-record", STOP + "\n\n활동을 1~3줄 적어 주시면 초안을 쓰겠습니다."), saved("subject-record", STOP)),
}


# 알림 이름 -> (고친 완성본에 남아야 할 글, 있으면 안 되는 글). 저장된 답변 검사는 고친 답변을 본다
TABLED, ONLY_WORK = (SENTENCE, "표로 정리해 설명함"), (f"{WORK}.", f"교사 메모({WORK})")
CONTENT = {
    **REVISE_CONTENT,
    **FLOW_CONTENT,
    **WORD_CONTENT,
    "section_twice": (("가\n나",), ()), "outside_section": (("가",), ("안내입니다",)), "kind": (("가",), ("조회",)),
    "unknown_section": (("2022 개정",), ("메모",)), "notice_words": ((RUBRIC.ask.first,), ("AI가 만드는 것은", "일정도")),
    "empty_section": (("2022 개정",), ()), "list_shape": (("- 분량 2쪽",), ()), "fence": (("```\n미리보기\n```",), ()), "clue_left": (("남은 단서가 없습니다",), ("약한 단서",)),
    "lost_line": (("1. " + WORKSHEET.range_question,), ("3단원만",)), "private_document": (("minho@example.com",), ("naver",)),
    "private_record": ((STOP_FIRST, "찾은 것: 연락처"), ("1234", "기울기", "정리함")), "record_files": (TABLED, ("학습지",)),
    "document_memo": (("2022 개정",), ()), "files_kind": (("`학습지.html`",), ()), "stop_skill": (("2022 개정",), (STOP_FIRST,)),
    "alone": ((STOP_FIRST, "찾은 것: 학생 이름"), ("정리함",)), "where_alone": (("2022 개정",), (STOP_FIRST,)),
    "stop_names": (("찾은 것: 학생 이름",), ("홍길동",)), "own_title": (("**형성평가에서 볼 점**\n- 개념",), ("확인할 것",)),
    "own_notice": ((RUBRIC.notice, "표입니다."), (RUBRIC.notice + "\n\n" + RUBRIC.notice,)),
    "process_body": (("2번은 그림이 빠져 있습니다", "1쪽 구성"), ("만들었습니다",)), "work_file": (("2022 개정",), ("답변.txt",)),
    "file_not_given": (("올려 주신 `평가계획.hwpx`의 3쪽",), ("만든 파일",)), "file_not_told": (("`학습지.html`",), ()),
    "place_outside": (("- [확인 필요] 쪽수",), ("(자리",)), "place_missing": (("- [확인 필요] 쪽수",), ("(자리",)),
    "place_marked": (("- [확인 필요] 미제출 점수",), ("(자리",)),
    "place_to_fill": (("- [확인 필요] 쪽수",), ("(자리",)),
    "place_unknown": (("- [확인 필요] 쪽수",), ("99999",)), "place_excuse": (("`학습지.html`",), ("확인 필요",)),
    "empty_check": (("- [확인 필요] 쪽수",), ()), "guide_question": ((WORKSHEET.ask.first, "\n1. "), ()),
    "year_off": (("\n1. 유형과 분량",), ("이번 학년도(",)), "use": (("구성", RUBRIC.rubric_line), ("시험", "옮겨야")),
    "draft_first": (("\n1. 출제 범위",), ()),
    "use_unasked": (("\n1. 용도(형성평가·단원평가·정기시험) (교과서", "\n2. 문항 구성"), ()), "use_skill": (("\n1. 유형과 분량",), ("모름",)), "ask_record": ((SUBJECT.ask.text, "- 같은 과제를 쓰는 학생 수"), ()), "ask_only": (("2022 개정",), ()), "ask_in_result": (("`학습지.html`",), (WORKSHEET.ask.first,)),
    "year_choice": (("1. 이번 학년도(2026학년도)", "다음 학년도(2027학년도)", "\n2. "), ()), "year_words": ((RUBRIC.ask.first,), ("이번 학년도(", "기본값으로 정한")),
    "year_default": (("- 학년도: 2026학년도", "구성"), ()), "ask_number": (("\n1. ",), ("99",)), "ask_twice": (("\n1. ", "\n2. "), ("\n3. ",)),
    "ask_shape": (("\n1. ",), ("\n2. ",)), "ask_free_empty": (("2. 한 학기에 34차시가 맞나요?",), ()), "ask_free_many": (("\n1. ",), ("언제 쓰나요",)),
    "ask_words": (("1. 과제",), ("역량",)), "ask_cut": (("\n1. 단원 차시 수\n",), ("수와",)), "ask_files": (("1. 차시 (지도안이 있으면 함께 올려 주세요)",), ("교과서",)), "ask_maybe": (("1. 차시 (지도안, 학교 학습지 양식이",), ("교과서",)), "ask_received": (("1. 차시 (지도안, 학교 학습지 양식이",), ("사진",)), "ask_which": (("1. 점수: 총점, 영역별 점수",), ("참여하지",)), "ask_type": (("\n1. 유형과 분량: 복습, 몇 쪽",), ("개념 정리",)), "ask_range": (("\n1. 학년, 교과",), ("몇 쪽부터",)), "standard_skill": (("\n1. ",), ("성취기준 후보",)),
    "said_missing": (("\n3. 학교 채점기준표",), ()), "said_record": (("자료를 올려 주세요",), ("세특 써 줘",)), "said_long": (("\n3. 학교 채점기준표",), ("만들어 줘",)),
    "said_private": (("\n3. 학교 채점기준표",), ("010", "연락해")), "said_again": (("\n1. 단원 또는 주제\n2. 차시",), ("학년, 교과",)), "said_file": (("\n1. 학년, 교과, 단원·차시 (지도안, 교과서 쪽 PDF",), ()), "said_file_other": (("\n1. 학년, 교과",), ("hwpx로 저장",)), "ask_all": (("\n1. 단원·차시 (", "\n2. 유형과 분량", "\n3. 학생 수준"), ("학년, 교과",)),
    "said_no_credit": (("\n1. 학기, 맡은 학급",), ("학점",)),
    "said_all": (("\n1. 학년, 교과, 단원·차시", "\n2. 인터넷 자료",), ("슬라이드 수",)), "said_range": (("\n1. 유형과 분량",), ("범위",)), "said_file_again": (("\n3. 교과서 해당 쪽 PDF",), ("양식(hwpx)",)),
    "own_preview": (("문항 미리보기** (도구가", "| 서답형 1 |"), ("묻는 내용", "물의 순환 | ① |")),
    "own_order_basis": (("**선지 순서 기준** (도구가 정함", "- 2번: 값 순서 (작은 수부터)"), ("1번은 짧은 것부터 놓았습니다",)),
    "fact_differs": (("총 4문항", "4문항(선택형 3, 서답형 1)"), ("총 5문항",)),
    "told_file_count": (("만든 파일",), ()), "told_file_total": (("만든 파일",), ()),
    "said_part": (("정기시험 날짜와 범위",), ()), "ask_quote": (("수행평가 시기",), ("과제 이름",)), "said_item_note": (("정기시험 날짜와 범위",), ()),
    "said_told_hint": (("단원 설계 양식",), ("단원 차시 수",)),
    "said_missed": (("\n2. 유형과 분량: 형성평가, 몇 쪽 (기본: 1~2쪽)\n3. 학생 수준",), ("개념 정리",)), "said_type": (("개념 정리 / 활동지 / 형성평가 / 복습, 몇 쪽",), ()),
    "said_use": (("\n1. 용도(형성평가·단원평가·정기시험), 출제 범위", "3. 정기시험이면"), ("보안 규정", "학년, 교과")), "level_unsaid": (("3. 난이도: 쉽게", "| 수준 |"), ()), "level_default": (("질문 없이 진행해 기본값으로 정함",), ("총점 100점",)), "said_use_told": (("\n1. 학년, 교과, 출제 범위", "보안 규정"), ("용도(",)), "place_value": (("- [확인 필요] 총점",), ("(자리",)), "place_shared": (("- [확인 필요] 학교 이름", "- [확인 필요] 총점"), ("(자리",)), "said_unit": (("\n1. 단원 또는 주제", "2. 차시"), ()), "said_use_other": (("\n1. 출제 범위", "보안 규정"), ()),
    "said_year_told": (("\n3. 학교 채점기준표",), ("이번 학년도(",)), "said_year_new": (("\n1. 이번 학년도(", "\n4. 학교 채점기준표"), ("다음 주",)),
    "said_if_any": (("있으면 알려 주세요: 세안 여부(기본은 약안), 학습 환경",), ("공개수업",)),
    "said_reading": (("공개수업 여부",), ("모임 이름",)),
    "year_default_ask": (("- 학년도: 2026학년도", "\n1. 이번 학년도(", "\n2. 학교 채점기준표"), ()),
    "ask_credit": (("한 학기 64차시",), ("68",)), "ask_none": (("\n1. ",), ()),
    "ask_extra": ((WORKSHEET.hwp_notice,), ("보안",)), "ask_if_any": (("\n1. ",), ("교무실", "있으면 알려 주세요")),
    "standard_shape": (("[12물리01-01]", "힘을 골랐습니다"), ()), "standard_reason": (("[12물리01-01]",), ("골랐습니다",)),
    "standard_code": (("[12물리01-01]",), ("01-99",)), "memo_missing": (TABLED, ()), "entry_shape": (TABLED, ("홍길동",)),
    "entry_empty": ((*TABLED, "학생B: 메모에 장면이 없음"), ("**학생B**",)), "entry_twice": ((f"{WORK}.", "도형의 성질을 그림으로 설명함.", "학생A, 수학 심화"), ()),
    "over_limit": ((SENTENCE,), ()), "lint": ((f"{WORK}.",), ("배움",)), "lint_judged": (("교내 병원 놀이의 대본을 작성함.",), ("그대로 둡니다",)),
    "unsupported": ((f"{WORK}.",), ("책임감",)),
    "copied": (("토론에서 마을을 주제로 발표함.", SUBJECT.student_work), ("바꿀 수 있다",)),
    "copied_near": ((NEAR, SUBJECT.student_work), ()), "judged_reason": (("교내 병원 놀이의 대본을 작성함.",), ("그대로 둡니다",)),
    "judged_unused": (TABLED, ("간호사",)), "names_shape": (TABLED, ("민준",)), "names_missing": ((*TABLED, "학생A로 적었습니다"), ("민준",)),
    "names_left": ((*TABLED, "학생A가 맡은 역할"), ("민준",)), "materials": (TABLED, ("관찰 기록",)), "student_work": ((*TABLED, SUBJECT.student_work), ()),
    "absence_skill": (ONLY_WORK, ("장기결석",)), "absence_switch": ((*TABLED, SUBJECT.absence), ()), "memo_missed": (("메모의 \"줄넘기를 오래 연습하고 기록함\": 중심 장면과",), ()), "memo_missed_shape": (("중심 장면과",), ()), "memo_missed_kind": (("학교 밖에서 한 활동",), ("줄넘기",)),
    **{key: (TABLED, ("뼈대",)) for key in ("scene_missing", "scene_unread", "scene_empty", "scene_shape", "scene_not_memo", "scene_who", "scene_teacher_said", "scene_kind",
                                            "scene_place", "scene_unused", "scene_teacher", "scene_hidden", "scene_blank", "scene_ask_place", "scene_vague", "scene_loose")},
    **{key: (("설명 카드를",), ("뼈대", "누군지")) for key in ("scene_unknown", "scene_group", "scene_reason", "scene_known_unknown", "scene_not_unknown", "scene_unclear", "scene_stock")},
    "two_questions": (("다시 잰 결과는",), ()), "too_many_checks": (("1. 가, 나\n2. 다\n3. 라",), ()),
    "page_form": (("[고 p.95]", "대조했습니다"), ("95쪽",)), "page_level": (("[고 p.95]", "달지 않았습니다"), ("중 p.88",)),
    "page_mixed": (("[고 p.95]",), ("중 p.88",)), "page_unknown": (("[고 p.95]", "record-guide.md"), ("999",)),
    "competency_unknown": (("창의적 사고력, 비판적 사고력은 도구가", "subject-competencies.md"), ("사회적 탐구 역량",)),
    "code_not_asked": (("성취기준이 [10통사1-01-02]가 맞나요?",), ()),
    "code_unknown": (("[9수01-01]은 도구가 2022 개정 고시문 자료",), ("[10통사01-02]",)),
    "award": ((*ONLY_WORK, "수상 실적: 행특에", "교내 행사에서 맡은 역할"), ("경시", "은상", "토론대회", "수상 실적에서")), "new_sentences": (TABLED, ()),
    "prize_ask": (("반주를 맡음", "시상이 있었나요"), ()),
    "same_sentence": (("다른 장면",), ()), "sentence_label": (("모둠원과 함께",), ("학생B와",)), "guide_lint": (("표로 정리하여",), ("수상",)),
    "saved_lint": (("자료를 정리함.",), ("교내 대회",)),
    "reason_only": (("활동 이름만 적혀 있음",), (WORK,)), "about_material": ((*ONLY_WORK, "- 학생B: 메모가 성실함뿐이라"), ("**학생B**", "\n\n메모가")),
    "table_head": (TABLED, ()), "table_head_many": (("| 학생C | 자료 정리 |",), ()), "row_cells": (TABLED, ("| 2 | 교사 관찰 |",)),
    "row_unread": (("도형의 성질을 그림으로 설명함.", WORK), ("| 1 |",)), "row_number": (TABLED, ("2~3",)),
    "row_missing": (("| 학생A, 수학 1 |", "| 학생A, 수학 심화 1 |"), ()), "row_student": (("| 학생C | 자료 정리 |",), ()),
    "row_no_source": (("| 2 | (자료 없음) | [확인 필요] |",), ()), "row_no_source_ask": (("2번째 문장의 근거 자료",), ()), "row_no_part": ((SECOND,), ("| 교사 메모 |",)), "row_bracket": ((SECOND,), (SECOND + ")",)),
    "row_short": (("하나씩 확인함",), ("메모(함)",)), "row_not_in_memo": (TABLED, ("우승",)), "row_cut": (("하나씩 확인함",), ()), "told_again": (("지원 목표를 적은",), ("의대",)), "odd_word": (("더 구체적으로",), ("구체해",)), "row_other_student": (ONLY_WORK, ("도형",)),
    "row_mixed": (ONLY_WORK, ("도형",)), "row_many": ((WORK, "도형의 성질"), ()), "row_shifted": ((SHIFT_TEXT,), ()), "row_apart": ((*TABLED, "중심 장면과"), ()), "entry_name": (TABLED, ("홍길동",)), "kind_alone": (("2022 개정",), ()),
    "row_reference": (("1번 장면을 묶은 특성", FIRST), ("2번 장면",)), "pseudonym_record": (("학생A의 역할",), ("민준",)),
    "pseudonym_document": (("학생A의 풀이",), ("홍길동", "3반")), "checks_missing": (("시행일은 `[확인 필요]`입니다.", "- [확인 필요] 시행일"), ()),
    "answer_empty": (("내용",), ()), "answer_private": (("문의",), ("1234",)), "notice_place": (("표입니다.",), ()), "notice_text": ((RUBRIC.notice,), ()),
    "defaults_place": (("- 2쪽", "학습지"), ()), "ask_place": ((WORKSHEET.ask.text,), ("안녕",)), "process": (("내용",), ("마쳤",)), "year_text": (("2026학년도", "2027학년도"), ()),
    "year_unasked": ((RUBRIC.ask.text,), ()), "ask_order": (("1. 가\n2. 나",), ()), "title_name": ((CHECKS,), ("확인할 것",)), "title_twice": ((MARKED,), (MARKED + "\n\n" + MARKED,)),
    "checks_bare": (("[확인 필요] 쪽수",), ("- 쪽수",)), "checks_empty": (("내용", "시행일"), ()), "checks_last": (("**끝말**\n- 가", "시행일"), ()),
    "end_missing": ((SUBJECT.end_notice, "자료를 정리함."), ()), "end_extra": (("자료가 없습니다.",), (SUBJECT.end_notice,)), "others_pass": (("그 외 통과", "자료를 정리함."), ()),
    "record_checks": (("1. 날짜", "자료를 정리함."), ()), "student_text": ((SUBJECT.student_work, "독후감 날짜"), ()), "award_item": (("수상 실적",), ("대회",)),
    "stop_notice": ((STOP_FIRST, STOP_AGAIN), (SUBJECT.notice,)), "stop_first": ((STOP_FIRST,), ("실명이 있어",)), "stop_again": ((STOP_AGAIN,), ()),
    "stop_more": ((STOP_FIRST,), ("적어 주시면",)),
}


def pattern(key):
    """알림 문구에서 바뀌는 자리를 아무 글로 바꾼 정규식."""
    return re.compile(r"(?s)" + ".*?".join(map(re.escape, re.split(r"\{\w+\}", NOTES[key]))) + "$")


PATTERNS = {key: pattern(key) for key in NOTES}


@pytest.fixture
def play(tmp_path, capsys):
    """사례를 글 파일로 써서 돌리고 (종료 코드, 출력, 알림 줄들)을 돌려준다."""
    def write(name, text):
        (tmp_path / name).write_bytes(text) if isinstance(text, bytes) else (tmp_path / name).write_text(text, encoding="utf-8")
        return str(tmp_path / name)

    def call(case):
        case = {"skill": "worksheet", "raw": case} if isinstance(case, str) else case
        sections, options = with_said(case["skill"], case.get("sections"), tuple(case.get("options", ()))) if not case.get("bare") else (case.get("sections"), case.get("options", ()))
        draft = case.get("raw") or "\n".join(f"== {name} ==\n{text}" for name, text in (sections or {}).items())
        args = [write("답변.txt", draft)] if draft else []
        args += ["--skill", case["skill"], "--today", case.get("today", "2026-05-12"), *options]
        args += ["--memo", write("메모.txt", case["memo"])] if case.get("memo") else []
        args += ["--old", write("초안.txt", case["old"])] if case.get("old") else []
        args += ["--check", write("저장.md", case["check"])] if "check" in case else []
        files = [write(name, text) for name, text in case.get("files", {}).items()]
        code = make_answer.main([*args, *(["--files", *files] if files else [])])
        out = capsys.readouterr().out
        lines = out.partition("\n\n파일에서 찾은 자리:")[0].splitlines()[1:]
        return code, out, [line.removeprefix("- ").removeprefix(make_answer.ALERT) for line in lines if line.startswith(("- ", "고친 질문 전체", "교사가 요청에서 이미 말했으면", make_answer.ALERT))]
    return call


def test_every_note_has_a_case():
    assert set(CASES) == set(CONTENT) == set(NOTES)


def test_every_note_is_used():
    scripts = [path for path in Path(make_answer.__file__).parent.glob("*answer*.py") if not path.name.startswith(("test_", "answer_notes"))]
    code = "\n".join(path.read_text(encoding="utf-8") for path in scripts)
    assert [key for key in NOTES if f'"{key}"' not in code] == []


@pytest.mark.parametrize("key", list(CASES))
def test_note_is_told_and_following_it_passes(key, play, monkeypatch):
    monkeypatch.setattr(answer_scene, "REQUIRED", key == "scene_missing")
    wrong, right = CASES[key]
    code, out, lines = play(wrong)
    assert code == 1, out
    assert any(PATTERNS[key].match(line) for line in lines), f"{key}\n{out}"
    assert [line for line in lines if not any(found.match(line) for found in PATTERNS.values())] == [], "목록에 없는 알림"
    code, out, _ = play(right)
    assert code == 0, f"시킨 대로 고쳤는데 막힘: {key}\n{out}"
    kept, gone = CONTENT[key]
    final = right["check"] if "check" in right else answer(out)
    assert kept and [text for text in kept if text not in final] == [], f"맞는 글이 빠짐: {key}\n{final}"
    assert [text for text in gone if text in final] == [], f"틀린 글이 남음: {key}\n{final}"

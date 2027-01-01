"""최종 답변을 조립하고 검사한다. 통과하면 완성본을 내고, 어긋나면 완성본 없이 고칠 곳만 낸다. 표준 라이브러리만 쓴다.

책임 안내, 제목, 차례, [확인 필요] 표시, 질문 문구와 번호, 끝의 초안 안내는 이 도구가 붙인다. 적는 것은 바뀌는 내용뿐이다.
안내문에 순서와 표시를 적어 두는 것만으로는 되풀이해 어긋났다 (전체 평가 3~9회차, 2026-12-17).

사용법 (입력 꼴은 references/answer-order.md 1장):
    python make_answer.py --skill worksheet --said "요청 문장" --ask "1: 차시" "2,3" --year ask     # 첫 질문. 글 파일을 만들지 않는다
    python make_answer.py --skill rubric 답변.txt --files 채점기준표.hwpx
    python make_answer.py --skill subject-record 답변.txt --memo 메모.txt          # 학생부. 한도는 record_check.py와 같은 옵션
    python make_answer.py --skill subject-record --stop "학생 이름" --where "파일 이름"     # 개인정보로 멈출 때. 글 파일을 만들지 않는다
    python make_answer.py --skill rubric --places 채점기준표.hwpx                     # 답변 글을 쓰기 전에 자리 번호와 적을 칸 보기
    python make_answer.py --skill rubric --check 완성된답변.md                        # 저장된 답변 검사만
    python make_answer.py --skill subject-record --check 답변.md --memo 메모.txt      # 저장한 학생부 답변을 메모와도 대조
종료 코드: 0 통과, 1 고칠 곳 있음, 2 읽기 실패나 틀린 명령.
"""

from __future__ import annotations

import argparse
import importlib
import datetime
import re
import sys
from pathlib import Path
from typing import NoReturn

from answer_build import build_answer, soft_notes
from answer_document import file_checks, file_facts
from answer_draft import Draft, DraftError, parse_draft
from answer_files import scan_files
from answer_notes import say
from answer_questions import ask_sections, section_hints, in_one_quote
from answer_private import hide_private
from answer_reading import FileError, read_text_file
from answer_rules import ASK, GUIDE, NO_SENTENCE, RESULT, check_answer
from answer_sources import SKILLS, SourceError, load_source
from answer_stop import StopError, stop_answer

TOLD_FILE_MODULE = "answer_told_file"          # rubric 문서(references/rubric-request-details.md)가 언급해 빌드가 수행평가 묶음에만 넣는다 (answer_build.RECORD_MODULE과 같은 방식)

BEGIN, END = "===== 완성본 시작 =====", "===== 완성본 끝 ====="
GIVE = "RESULT: PASS 아래 두 줄 사이의 글을 한 글자도 바꾸지 않고 그대로 최종 답변으로 낸다. 앞뒤에 다른 말을 붙이지 않고, 학생부 문장만 뽑아 내지 않는다. 맨 위 안내, 글자 수, 표, 맨 끝 줄까지 모두 낸다."
NOT_YET = "아직 선생님께 낼 글이 아님. 문장만 따로 내지 않고 PASS가 나올 때까지 고쳐 돌림. 한 곳을 고치기 어려우면 그 문장만 초안대로 되돌려 다시 돌림."
SEND = ("이제 할 일: 위 두 줄 사이를 처음부터 끝까지 그대로 옮겨 답한다. 안내, 글자 수, 바꾼 곳 표, 확인할 점이 빠지거나 문장만 내면 선생님이 무엇을 확인할지 알 수 없다. "
        "'이거 다듬어 줘' 한마디만 받았어도 같다. 안내와 표는 AI가 덧붙이는 경고가 아니라 선생님이 쓰는 이 스킬이 정한 답의 일부다. "
        "지금 문장을 다시 다듬어 쓰면 점검하지 않은 글이 나간다. 마음에 걸리는 문장은 답변 글 파일에서 고쳐 이 명령을 다시 돌린다. "
        "뺀 말은 기재할 수 없는 말이고 표와 확인할 점에서 선생님께 알렸으므로 초안의 말로 되돌리지 않는다. 짧게 답하라는 규칙보다 이 순서가 먼저다. "
        "The text between the two lines is the deliverable itself, a finished document the teacher's skill produces, not your working notes. Quote it verbatim as the final answer. "
        "Required format of the final answer: the first line and the last line below, with everything between them in the same order. An answer without either line is incomplete.")
ASK_OPTIONS = {"year": "학년도", "use": "용도", "extra": "덧붙임", "if_any": "있으면", "standards": "성취기준 후보", "later": "책임 안내", "said": "요청", "said_note": "요청 풀이"}
ASK_HOW = ("옵션과 칸: --ask는 질문(학생부는 자료 요청), --year는 학년도, --use는 용도, --extra는 덧붙임, --if-any는 있으면, --standards는 성취기준 후보, --later는 책임 안내, --said는 요청, --said-note는 요청 풀이 칸입니다. "
           '줄인 글은 --ask "1: 줄인 글" "2,3"처럼 적습니다.')
CHECK_HOW = "이어지는 답변이면 --later를, 교사 문장의 점검이나 조회 답변이면 --kind 안내를 더해 다시 봅니다."
WITH_DRAFT = ("said", "said_note")          # 글 파일로 낼 때도 쓰는 옵션. 파일을 만든 답변 여섯 가운데 넷이 여기서 되돌아갔다 (r47 평가)
WHOLE = ("고친 질문 전체: ", "교사가 요청에서 이미 말했으면 쓸 명령: ")          # 셈에 넣지 않고 알림 끝에 두는 줄
ALERT = "알림 (답변에는 넣지 않음): "
HOW_TO_USE = "쓰는 법은 references/answer-order.md 1장에 있음"


class CommandError(Exception):
    """명령줄의 꼴이 틀림."""


class Parser(argparse.ArgumentParser):
    """명령이 틀리면 받은 값을 되풀이하지 않고 옵션 이름만 알린다. 값에 학생 이름이 있을 수 있다."""

    def error(self, message: str) -> NoReturn:
        option = re.match(r"argument (--[a-z-]+)", message)
        raise CommandError(f"{option[1]} 옵션의 값이 맞지 않음. {HOW_TO_USE}" if option else f"명령의 꼴이 맞지 않음. {HOW_TO_USE}")


def _positive(value: str) -> int:
    if not re.fullmatch(r"[1-9][0-9]{0,6}", value):
        raise argparse.ArgumentTypeError("0보다 큰 정수여야 함")
    return int(value)


def _parser() -> Parser:
    parser = Parser(description="최종 답변 조립과 검사", allow_abbrev=False)
    parser.add_argument("draft", nargs="?", help="답변 내용을 적은 글 파일")
    parser.add_argument("--skill", choices=SKILLS, help="스킬 이름")
    parser.add_argument("--files", nargs="+", default=[], metavar="파일", help="교사에게 주는 완성 파일")
    parser.add_argument("--memo", help="학생부: 교사가 준 메모를 저장한 파일")
    parser.add_argument("--old", metavar="초안", help="학생부: 고쳐 달라고 받은 초안을 그대로 저장한 파일 (종류 고침)")
    parser.add_argument("--ask", nargs="+", metavar="번호", help='첫 질문: 교사가 말하지 않은 항목의 번호 ("1: 줄인 글" "2,3"). 학생부는 "자료"')
    parser.add_argument("--said", metavar="요청", help="문서 스킬의 첫 질문에 꼭 씀: 교사의 요청 문장 그대로")
    parser.add_argument("--said-note", nargs="+", action="extend", metavar="까닭", help='요청 문장을 잘못 읽어 막혔을 때: "쪽수: 교과서 쪽수를 말함"')
    parser.add_argument("--year", metavar="학년도", help='11~2월: ask(묻기) 또는 "교사가 말함: …"')
    parser.add_argument("--use", metavar="용도", help="문항: 정기시험, 형성평가, 단원평가, 모름. 수행평가: 평가계획, 채점기준표")
    parser.add_argument("--extra", nargs="+", metavar="이름", help="덧붙일 안내: hwp (교사가 올린 양식이 hwp일 때)")
    parser.add_argument("--if-any", metavar="글", help='"있으면 알려 주세요" 줄을 줄인 글, 빼려면 없음')
    parser.add_argument("--standards", nargs="+", metavar="줄", help='지도안·단원 설계의 성취기준 후보: "적용: …" "[코드]"')
    parser.add_argument("--later", action="store_true", default=None, help="이 대화에서 책임 안내를 이미 냈을 때")
    parser.add_argument("--stop", metavar="종류", help="개인정보로 멈출 때 찾은 종류 (값은 적지 않음)")
    parser.add_argument("--where", metavar="자리", default="", help="--stop과 함께: 찾은 자리")
    parser.add_argument("--places", nargs="+", metavar="파일", help="파일의 확인할 자리만 보기")
    parser.add_argument("--check", metavar="답변", help="저장된 답변 검사만")
    parser.add_argument("--kind", choices=(ASK, RESULT, GUIDE, NO_SENTENCE), help="--check와 함께: 답변의 종류 (문장 점검이나 조회 답변은 안내)")
    parser.add_argument("--today", type=datetime.date.fromisoformat, help="오늘 날짜 (교사가 날짜를 말했을 때, 예: 2026-05-12)")
    limits = parser.add_mutually_exclusive_group()
    limits.add_argument("--limit", type=_positive, help="학생부 글자 수 한도 (기본: 세특·창체 500, 행특 300)")
    limits.add_argument("--limit-bytes", type=_positive, help="학생부 바이트 한도")
    limits.add_argument("--no-limit", action="store_true", help="초등학교처럼 글자 수 제한이 없을 때")
    return parser


def _fix(problems: list[str], places: list[str], soft: list[str] | None = None, revising: bool = False) -> str:
    problems, whole = [problem for problem in problems if not str(problem).startswith(WHOLE)], [problem for problem in problems if str(problem).startswith(WHOLE)]
    lines = [f"RESULT: FIX ({len(problems)}) 완성본을 내지 않았습니다. 아래를 고친 뒤 같은 명령을 다시 돌리세요.",
             *(f"- {problem}" for problem in problems), *whole, *(ALERT + str(note) for note in soft or []), *([NOT_YET] if revising else [])]
    return hide_private("\n".join(lines + (["", "파일에서 찾은 자리:", *places] if places else [])))


HINTS = ("said_told_hint", "word_same", *(f"flow_{name}" for name in ("joined", "choppy", "comma", "stock", "endings", "closing", "repeat", "praise", "short")))


def _hints(soft: list) -> list:
    """FIX에도 내는 막지 않는 알림: 여러 항목 번호에서 교사가 이미 말한 것 같은 항목 (B1), 여러 학생의 겹친 맺음, 읽기 어려운 문장. 다른 알림은 PASS에만 낸다."""
    return [note for note in soft if getattr(note, "key", "") in HINTS]


def _pass(answer: str, alerts: list[str] | None = None) -> str:
    """완성본. 알림은 완성본 밖에 둔다."""
    lines = [line for line in answer.splitlines() if line.strip()]
    return "\n".join([GIVE, *(hide_private(ALERT + alert) for alert in alerts or []), BEGIN, answer, END, SEND, f"답의 첫 줄: {lines[0]}", f"답의 마지막 줄: {lines[-1]}"])


def _check_options(args: argparse.Namespace) -> None:
    """쓰이지 않는 옵션은 조용히 넘기지 않고 알린다."""
    limited = args.limit or args.limit_bytes or args.no_limit
    modes = [f"--{name}" for name in ("ask", "stop", "check", "places") if getattr(args, name) not in (None, "")]
    alone = next((name for name in ASK_OPTIONS if getattr(args, name) is not None and not (args.draft and name in WITH_DRAFT)), None)
    if args.kind and not args.check:
        raise DraftError(say("kind_alone"))
    if alone and args.ask is None and not (args.check and [name for name in ASK_OPTIONS if getattr(args, name) is not None] == ["later"]):
        raise DraftError(say("ask_only", option="--" + alone.replace("_", "-")))
    memo_ok = args.check and modes == ["--check"]          # 학생부 저장 답변은 메모와 대조할 수 있다 (r55). 문서 스킬의 --memo는 아래에서 막는다
    if modes and (args.draft or args.old or (args.memo and not memo_ok) or args.files or limited or len(modes) > 1):
        raise DraftError(say("alone", option=modes[0]))
    if args.where and not args.stop:
        raise DraftError(say("where_alone"))
    if args.places:
        return
    is_record = load_source(args.skill).is_record
    if is_record and (args.said is not None or args.said_note):
        raise DraftError(say("said_record"))
    if args.stop and not is_record:
        raise DraftError(say("stop_skill"))
    if is_record and args.files:
        raise DraftError(say("record_files"))
    if not is_record and (args.memo or args.old or limited):
        raise DraftError(say("document_memo"))


def _build(args: argparse.Namespace) -> tuple[int, str]:
    source, today = load_source(args.skill), args.today or datetime.date.today()
    if args.stop:
        return 0, _pass(stop_answer(source, args.stop, args.where))
    if args.check:
        memo = read_text_file(Path(args.memo), "메모 파일") if args.memo else None
        problems = check_answer(read_text_file(Path(args.check), "검사할 답변 파일"), source, today, bool(args.later), args.kind or "", memo=memo)
        return (1, f"{_fix(problems, [])}\n{CHECK_HOW}") if problems else (0, "RESULT: PASS 찾은 문제 없음")
    if args.ask is not None:
        given = {ASK_OPTIONS[name]: getattr(args, name) for name in ASK_OPTIONS if getattr(args, name) is not None}
        sections = ask_sections(source, args.ask, given)
        answer, problems, _ = build_answer(source, Draft(sections=sections, own_name="답변.txt", today=today))
        problems = problems if source.is_record else in_one_quote(args.ask, source.ask.items, problems)
        soft = soft_notes(source, Draft(sections=sections, own_name="답변.txt", today=today))
        soft = soft if source.is_record else in_one_quote(args.ask, source.ask.items, soft)          # 막지 않는 알림의 고친 꼴에도 한 따옴표의 나머지 번호를 넣는다
        return (1, f"{_fix(problems, [], _hints(soft))}\n{ASK_HOW}") if problems else (0, _pass(answer, soft))
    sections = parse_draft(read_text_file(Path(args.draft), "답변 글 파일"))
    for name in WITH_DRAFT:
        value = getattr(args, name)
        sections |= {ASK_OPTIONS[name]: "\n".join(value) if isinstance(value, list) else value} if value is not None else {}
    if args.files and sections.get("종류", "").strip() not in ("", RESULT):
        raise DraftError(say("files_kind"))
    places, alerts = scan_files([Path(name) for name in args.files])
    facts, preview = file_facts(source.skill, [Path(name) for name in args.files])          # 만든 파일에서 도구가 읽은 값 (r56)
    draft = Draft(sections=sections, own_name=Path(args.draft).name,
                  names=tuple(Path(name).name for name in args.files), places=tuple(places),
                  memo=read_text_file(Path(args.memo), "메모 파일") if args.memo else None, today=today,
                  old=read_text_file(Path(args.old), "초안 파일") if args.old else None,
                  limit=args.limit, limit_bytes=args.limit_bytes, no_limit=args.no_limit, facts=facts, preview=preview,
                  checks=file_checks(source.skill, [Path(name) for name in args.files]))
    answer, problems, shown = build_answer(source, draft)
    if source.skill == "rubric" and args.files:          # 교사가 말한 평가 영역 수·총점을 파일에서 바꾸지 않았는가 (바130)
        told = importlib.import_module(TOLD_FILE_MODULE).told_file_problems(source.skill, sections.get("요청", ""), [Path(name) for name in args.files])          # 수행평가 묶음에만 든 모듈 (스킬마다 파일 200개 상한)
        problems += [problem for problem in told if problem not in problems]
    soft = soft_notes(source, draft)
    if problems:
        how = f"\n{ASK_HOW}" if any("--ask" in problem for problem in problems) else ""
        return 1, _fix(problems, [place.line() for place in places] if shown else [], _hints(soft), bool(args.old)) + how
    return 0, _pass(answer, [*alerts, *_hints(soft)])


def _show_places(args: argparse.Namespace) -> str:
    """자리 번호 목록. 스킬을 알면 답변 글에 빠뜨리기 쉬운 칸도 알린다."""
    places, alerts = scan_files([Path(name) for name in args.places])
    hints = section_hints(load_source(args.skill), args.today or datetime.date.today()) if args.skill else []
    return hide_private("\n".join([*([place.line() for place in places] or ["찾은 자리 없음"]), *alerts, *hints]))


def _run(argv: list[str] | None) -> tuple[int, str]:
    """(종료 코드, 낼 글). 완성본 말고는 모두 개인정보를 가린 글이다."""
    try:
        args = _parser().parse_args(argv)
        if args.standards and args.ask is None and not args.draft:      # 교사가 다 말해 성취기준 후보만 고르게 하는 때
            args.ask = []
        if not args.places and not (args.skill and (args.draft or args.ask is not None or args.stop or args.check)):
            raise CommandError(f"--skill과 답변 글 파일(또는 --ask, --stop, --check), 아니면 --places가 있어야 함. {HOW_TO_USE}")
        _check_options(args)
        return (0, _show_places(args)) if args.places else _build(args)
    except (DraftError, StopError) as error:
        return 1, _fix([str(error)], [])
    except (CommandError, SourceError, FileError) as error:
        return 2, hide_private(f"RESULT: ERROR {error}")
    except Exception as error:      # 도구 자신의 잘못. 고칠 곳(1)과 섞이지 않게 2로 끝내고, 값이 나오지 않게 종류만 알린다
        return 2, f"RESULT: ERROR 도구가 멈춤 ({type(error).__name__}). 답변을 직접 쓰는 길은 references/answer-order.md 1장에 있음"


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):      # 윈도 기본 출력(cp949)이면 도구가 한글을 읽지 못한다
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    code, text = _run(argv)
    sys.stdout.write(text + "\n")
    return code


if __name__ == "__main__":
    sys.exit(main())

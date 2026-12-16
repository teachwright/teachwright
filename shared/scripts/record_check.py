"""학생부 초안 한 번에 점검: 바이트(neis_bytes), 문장 점검(record_lint), 메모 대조, 답변에 넣을 안내 문구.

에이전트가 SKILL.md를 깨진 글자로 읽어도 핵심 규칙이 지켜지도록 규칙을 이 스크립트가 직접 검사한다
(2026-12-11 Codex 시험: 바이트를 안 셈, 책임 안내 없음, 메모에 없는 평가어, 중국어 간체 섞임).
- 바이트: NEIS 계산(neis_bytes.py)으로 세고, 한도를 넘으면 실패로 본다.
- 문장 점검: record_lint.py의 금지 소재·부정 서술·형식·한자 섞임을 모두 본다.
- 메모 대조: 초안의 평가어·역량어와 숫자가 교사 메모에 없으면 '메모에 없는 말'로 알린다.
- 안내 문구: 첫 응답 맨 위의 책임 안내와 문장을 낸 답변 끝의 한 줄을 그대로 출력한다.
출력은 UTF-8이다. 결과 줄 맨 앞의 RESULT: 는 깨진 화면에서도 읽히도록 ASCII로 쓴다.

사용법:
    python record_check.py --item 세특 --memo 메모.txt 초안.txt
    python record_check.py --item 행특 --split --memo 메모.txt 여러명.txt     # '---' 줄로 학생 구분
    python record_check.py --item 창체 --limit 700 --memo 메모.txt 초안.txt   # 한도를 직접 줄 때
    python record_check.py --item 세특 --no-limit --memo 메모.txt 초안.txt    # 초등학교(글자 수 제한 없음)
    python record_check.py --item 행특 --no-memo 교사문장.txt                  # 교사가 쓴 문장 점검만 할 때
--item 은 세특·창체·행특 (영문 subject·activity·behavior 도 됨).
종료 코드: 0 통과, 1 고칠 곳 있음, 2 읽기 실패·기록 없음·메모 없음.
"""

from __future__ import annotations

import argparse
import re
import sys
import unicodedata

from neis_bytes import _format as format_bytes
from neis_bytes import _positive_int, check, decode_text, read_text, split_entries
from record_lint import format_report, lint

# 항목별 기본 글자 수 한도 (2026학년도 중·고). 창체는 영역마다 다르면 --limit 으로 준다
ITEMS = {"세특": 500, "창체": 500, "행특": 300}
ITEM_ALIASES = {"subject": "세특", "activity": "창체", "behavior": "행특",
                "교과세특": "세특", "세부능력": "세특", "창의적체험활동": "창체", "행동특성": "행특", "행발": "행특"}

# 사용자가 승인한 문구 (tools/skill_rules.py APPROVED, 세 학생부 SKILL.md와 글자까지 같아야 한다)
NOTICE_TOP = ("> AI가 만드는 것은 초안입니다. 검토와 최종 제출은 선생님의 몫입니다.\n"
              "> 학교생활기록부의 오류는 학생에게 바로 영향을 줍니다. 관찰한 사실과 맞는지, 허위나 과장이 없는지 "
              "직접 확인한 뒤 학교 절차에 따라 입력해 주세요.")
NOTICE_END = ("이 문장은 초안입니다. 2026학년도 기재요령에 따라 생성형 AI가 만든 글을 그대로 입력하면 안 되므로, "
              "선생님이 관찰한 사실과 맞는지, 허위나 과장이 없는지 확인하고 고쳐서 입력해 주세요.")

# 통과하면 답변 틀을 맨 끝에 낸다. 점검을 마친 뒤 완료 문장으로 답을 열어 책임 안내가 맨 위에 오지 않았고,
# 쓰지 말라는 안내만으로는 줄지 않았다 (2026-12-16 전체 평가 4회차). 점검했다는 말을 적을 자리도 틀 안에 둔다
ANSWER_FRAME = f"""== 답변 틀: 최종 답변은 아래 '>' 줄에서 시작해 초안 안내 줄에서 끝난다. [ ] 자리만 채운다 ==
{NOTICE_TOP}

[학생마다: 가명, 항목 이름(초등 교과는 '성취수준 및 특기사항'), 글자 수 / 바이트, 통과한 문장]
[있는 것만: 기본값으로 정한 내용, 근거 표, 뺀 내용, 문장을 쓰지 못한 학생]
[확인 필요: 번호 목록 3개 이내. 점검을 마쳤다는 말은 목록 뒤 "그 외 통과" 한 줄로 쓴다]

{NOTICE_END}
== 틀 끝 ==
선생님이 책임 안내를 가장 먼저 읽어야 하므로 '>' 줄이 답변의 첫 줄이다. 이 대화에서 책임 안내를 이미 냈으면 문장부터 쓴다.
개인정보로 멈춘 답변에는 이 틀을 쓰지 않는다."""

# 메모에 근거가 있어야 쓰는 평가어·역량어의 줄기. 초안에 있는데 메모에 없으면 알린다 (공통 규칙 1장 지어내지 않기)
JUDGEMENT_STEMS = (
    "역량", "능력", "의사소통", "소통", "성실", "적극", "원만", "차분", "배려", "책임감", "리더십", "주도", "열정",
    "꼼꼼", "탁월", "뛰어", "돋보", "우수", "협력", "협동", "공감", "경청", "창의", "논리", "비판적", "탐구심",
    "호기심", "끈기", "인내", "성장", "회복", "신뢰", "모범", "사고력", "이해력", "표현력", "분석력", "통찰",
    "존중", "솔선", "헌신", "성숙", "자신감", "진지", "핵심", "과학적", "체계적", "주체적", "자기주도", "공동체",
    "갈등", "입장", "인성", "품성", "태도",
)
_JUDGEMENT = re.compile("|".join(sorted(map(re.escape, JUDGEMENT_STEMS), key=len, reverse=True)))
_NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
_SPACES = re.compile(r"\s+")


def normalize_item(value: str) -> str:
    """항목 이름을 세특·창체·행특 가운데 하나로. 모르는 이름이면 ArgumentTypeError."""
    name = ITEM_ALIASES.get(value.strip().lower(), ITEM_ALIASES.get(value.strip(), value.strip()))
    if name not in ITEMS:
        raise argparse.ArgumentTypeError(f"--item 은 세특, 창체, 행특 가운데 하나입니다: {value!r}")
    return name


def _squeeze(text: str) -> str:
    return _SPACES.sub("", unicodedata.normalize("NFC", text))


def unsupported_words(draft: str, memo: str) -> list[str]:
    """초안의 평가어·역량어와 숫자 가운데 메모에서 찾지 못한 것 (처음 나온 순서대로 한 번씩).

    띄어쓰기는 무시하고 찾는다. 날짜는 숫자로 보고 메모에 있어야 한다."""
    memo_plain = _squeeze(memo)
    draft = unicodedata.normalize("NFC", draft)
    found = [m.group() for m in _JUDGEMENT.finditer(draft) if m.group() not in memo_plain]
    memo_numbers = set(_NUMBER.findall(memo_plain))
    found += [n for n in _NUMBER.findall(draft) if n not in memo_numbers and n not in memo_plain]
    return list(dict.fromkeys(found))


def check_entry(text: str, memo: str | None, limit: int | None, limit_bytes: int | None) -> dict:
    """학생 한 명의 초안 점검 결과: bytes(neis_bytes.check), lint(record_lint.lint), unsupported(메모에 없는 말)."""
    result = {"bytes": check(text, limit, limit_bytes), "lint": lint(text),
              "unsupported": unsupported_words(text, memo) if memo is not None else None}
    result["ok"] = (result["bytes"]["ok"] is not False and not result["lint"] and not result["unsupported"])
    return result


def _entry_lines(index: int, result: dict) -> list[str]:
    lines = [format_bytes(index, result["bytes"])]
    lint_report = format_report([result["lint"]]).splitlines()
    lines.append("  문장 점검: " + lint_report[0].split("] ", 1)[1])
    lines += ["  " + line for line in lint_report[1:]]
    if result["unsupported"] is None:
        lines.append("  메모 대조: 건너뜀 (--no-memo)")
    elif result["unsupported"]:
        words = ", ".join(f"'{word}'" for word in result["unsupported"])
        lines.append(f"  메모 대조: 메모에 없는 말 {words}. 메모에 근거 문장이 없으면 빼거나 메모에 있는 사실로 바꿔 주세요.")
    else:
        lines.append("  메모 대조: 통과")
    return lines


def format_result(item: str, results: list[dict], memo_given: bool) -> str:
    lines = [f"== 학생부 초안 점검 ({item}) =="]
    for index, result in enumerate(results, start=1):
        lines += _entry_lines(index, result)
    failed = sum(not result["ok"] for result in results)
    if failed:
        lines.append(f"RESULT: FIX ({failed}/{len(results)}) 고칠 곳이 있습니다. 고친 뒤 이 명령을 다시 돌리고, "
                     "통과한 글만 교사에게 냅니다. 글자 수와 바이트는 직접 세지 말고 이 출력을 씁니다.")
    else:
        lines.append(f"RESULT: PASS ({len(results)}/{len(results)}) 통과")
    if not memo_given:
        lines.append("※ 메모 대조를 건너뛰었습니다. 새로 쓴 초안이면 --memo 메모.txt 로 다시 돌리세요.")
    if not failed:
        return "\n".join([*lines, "", ANSWER_FRAME])
    lines += ["", "== 답변에 그대로 넣을 문구 (줄이거나 바꾸지 않음) ==",
              "[대화의 첫 응답 맨 위. 개인정보로 멈춘 답변에는 쓰지 않음]", NOTICE_TOP, "",
              "[문장을 낸 답변의 맨 끝 한 줄]", NOTICE_END]
    return "\n".join(lines)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="학생부 초안 한 번에 점검 (바이트, 문장 점검, 메모 대조, 안내 문구)")
    parser.add_argument("file", help="초안 텍스트 파일")
    parser.add_argument("--item", required=True, type=normalize_item, help="세특, 창체, 행특")
    memo = parser.add_mutually_exclusive_group(required=True)
    memo.add_argument("--memo", help="교사가 준 메모·근거 자료를 저장한 텍스트 파일")
    memo.add_argument("--no-memo", action="store_true", help="교사가 쓴 문장 점검만 할 때 (메모 대조를 건너뜀)")
    limits = parser.add_mutually_exclusive_group()
    limits.add_argument("--limit", type=_positive_int, help="글자 수 한도 (기본: 세특·창체 500, 행특 300)")
    limits.add_argument("--limit-bytes", type=_positive_int, help="바이트 한도 (NEIS 화면 값을 그대로 쓸 때)")
    limits.add_argument("--no-limit", action="store_true", help="초등학교처럼 글자 수 제한이 없을 때")
    parser.add_argument("--split", action="store_true", help="'---' 줄로 여러 학생의 글 구분")
    return parser


def main(argv: list[str] | None = None) -> int:
    """명령줄 진입점. 종료 코드: 0 통과, 1 고칠 곳 있음, 2 읽기 실패·기록 없음."""
    for stream in (sys.stdout, sys.stderr):      # 윈도 기본 출력(cp949)이면 도구가 한글 알림을 읽지 못한다
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    args = _parser().parse_args(argv)
    try:
        text = read_text(args.file)
        memo = read_text(args.memo) if args.memo else None
    except (OSError, UnicodeDecodeError) as error:
        sys.stdout.write(f"RESULT: ERROR 파일을 읽을 수 없음: {error}\n")
        return 2
    if memo is not None and not memo.strip():
        sys.stdout.write("RESULT: ERROR 메모 파일이 비어 있음. 교사가 준 메모를 그대로 저장해 주세요.\n")
        return 2
    entries = split_entries(text) if args.split else ([text.strip()] if text.strip() else [])
    if not entries:
        sys.stdout.write("RESULT: ERROR 확인할 기록이 없음\n")
        return 2
    limit = None if args.no_limit or args.limit_bytes else (args.limit or ITEMS[args.item])
    results = [check_entry(entry, memo, limit, args.limit_bytes) for entry in entries]
    sys.stdout.write(format_result(args.item, results, memo is not None) + "\n")
    return 0 if all(result["ok"] for result in results) else 1


if __name__ == "__main__":
    sys.exit(main())

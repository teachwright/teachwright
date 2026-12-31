"""원안지의 머리·꼬리를 이름 있는 칸(head)으로 채운다. 표준 라이브러리만 쓴다.

fills로 자리를 하나씩 찾게 했더니 "2곳에 있음", "자리가 겹침" 오류가 되풀이되고 오늘 날짜가 들어갔다 (Codex 호환 시험 문제 18, 2026-12-15).
head에는 아는 값만 적는다. 적지 않은 값은 ○로 두고 알린다. 문항 수와 점수는 items에서 센다.
    "head": {"school": "○○중학교", "year": 2026, "exam": "광합성 형성평가", "grade": 1, "subject": "과학"}
교사가 알려 준 때만 더하는 값: term(학기), date("○월 ○일 (○)" 꼴), period(교시), class(반), code(코드번호)
"""

from __future__ import annotations

import datetime
import re
from pathlib import Path

from fill_exam_head import _left_label
from fill_exam_parse import WRITTEN
from fill_exam_spec import PASSAGE
from fill_hwpx import FillError, is_text, read_form
from make_hwpx_save import unknown_keys

HEAD_KEYS = {"school": "학교", "year": "학년도", "term": "학기", "exam": "시험 이름", "date": "시험 날짜", "period": "교시",
             "grade": "학년", "subject": "과목", "class": "반", "code": "코드번호"}
TITLE = "2026학년도 0학기 제0회 정기시험"                     # 아래 글은 모두 assets/exam_form.hwpx에 있는 그대로다
WHEN = "2026년 00월 00일 (0) 3교시"
COPIES = "35*11=385매"
COUNT_LINE, PAGE_COUNT, COUNT_TITLE = "선택형 26문항(100점)", "총 7면", "선택형(26문항)"
LABELLED = (("subject", "과목명", "000", "○○"), ("code", "코드번호", "00", "○○"), ("class", "반", "공통", None))
NEEDED = ("school", "exam", "grade", "subject")
TEACHER_NAMES = ("원안지", "교사", "정답")
FULL_SCORE, FULL_CHOICES = 100, 5
DAY = re.compile(r"(\d{1,2})\s*월\s*(\d{1,2})\s*일")


def check_head_given(form: Path, spec: dict) -> None:
    """기본 원안지인데 head의 기본 값이 없으면 막는다. 머리말을 빈 양식 그대로 낸 일이 있다 (호환 시험 9차, 2026-12-15)."""
    head = spec.get("head") if isinstance(spec.get("head"), dict) else {}
    missing = [key for key in NEEDED if not str(head.get(key) or "").strip()]
    if missing and any(TITLE in paragraph.text for paragraph in read_form(form).paragraphs):
        raise FillError(f'기본 원안지는 머리와 꼬리를 head로 채워야 함. 빠진 값: {", ".join(missing)}. 지시에 "head": {{"school": "○○중학교", "year": 2026, '
                        '"exam": "광합성 형성평가", "grade": 1, "subject": "과학"}처럼 적고, 같은 자리를 고치는 fills는 지워 주세요. '
                        '학교 이름을 모르면 학교급만 "○○중학교"처럼, 그 밖에 모르는 값은 "○"로 적습니다')


def check_teacher_name(target: str) -> None:
    """정답이 표시된 파일을 "시험지.hwpx"로 내면 교사가 그대로 인쇄한다 (호환 시험 문제 24, 2026-12-15)."""
    if not any(word in Path(target).name for word in TEACHER_NAMES):
        raise FillError(f"{Path(target).name}: 정답에 형광펜이 들어가는 교사용 파일임. 학생에게 줄 문제지면 --student를 붙이고, 교사용이면 파일 이름에 '원안지'를 넣어 주세요. "
                        "문항 출제 스킬의 make_exam.py를 쓰면 둘을 함께 만듭니다")


def check_head(head: object) -> dict:
    """모양을 보고 글로 바꾼 값. 빈 값은 적지 않은 것으로 본다."""
    if not isinstance(head, dict):
        raise FillError('head는 {"school": "○○중학교", "exam": "형성평가", "grade": 1, "subject": "과학"} 꼴이어야 함')
    extra = set(head) - set(HEAD_KEYS)
    if extra:
        raise FillError(unknown_keys("head: ", extra, set(HEAD_KEYS)))
    wrong = [key for key, value in head.items() if value is not None and not is_text(value)]
    if wrong:
        raise FillError(f"head의 {', '.join(wrong)}에는 글이나 수를 적어 주세요")
    values = {key: str(value).strip() for key, value in head.items() if value is not None and str(value).strip()}
    marked = [key for key, value in values.items() if re.search(r"확인\s*필요", value)]
    if marked:      # 꼬리말이 "[확인 필요]중학교"로 인쇄된 일이 있다 (호환 시험 문제 32, 2026-12-16)
        raise FillError(f'head의 {", ".join(marked)}에 "[확인 필요]"를 적으면 그대로 인쇄됨. 학교 이름을 모르면 "○○중학교"처럼, 그 밖에 모르는 값은 "○"로 적고 '
                        "확인할 일은 답변의 확인 필요 목록에 적어 주세요")
    for key, pattern in (("year", r"(\d{4})"), ("term", r"([12])(?!\d)"), ("period", r"(\d{1,2})"), ("grade", r"([1-6])\s*(?:학년|$)")):
        found = re.search(pattern, values.get(key, ""))
        if key in values and not found and "○" not in values[key]:
            raise FillError(f"head의 {key}에는 {HEAD_KEYS[key]} 숫자를 적어 주세요 (지금: {values[key]})")
        values = {**values, key: found[1]} if found else {name: value for name, value in values.items() if name != key}
    return _split_exam_name(values)


def _split_exam_name(values: dict) -> dict:
    """시험 이름에 함께 적은 학년도·학기를 떼어 제 값으로 쓴다. "1학기말고사"는 1학기 기말고사다."""
    name = re.sub(r"([12])\s*학기\s*말", r"\1학기 기말", values.get("exam", ""))
    found = re.match(r"\s*(?:(\d{4}|\S*)\s*학년도\s*)?(?:(\S)\s*학기\s*)?(.*)$", name, re.S)
    told = {key: text for key, text in (("year", found[1]), ("term", found[2])) if text and text.isdigit()}
    differs = [key for key, text in told.items() if values.get(key, text) != text]
    if differs:
        raise FillError(f"head의 exam에 적은 {'·'.join(HEAD_KEYS[key] for key in differs)}가 {', '.join(differs)} 값과 다릅니다. 하나로 맞춰 주세요")
    return {**told, **values, "exam": found[3].strip()} if found[3].strip() else {**told, **{key: text for key, text in values.items() if key != "exam"}}


def _count_texts(items: list[dict]) -> tuple[str, str]:
    """(유의사항의 문항 수와 점수, 소제목). 두 종류가 있으면 점수를 나누고 총점을 따로 적는다. "서답형 1문항(20점)"은 총점이 서답형 점수로 읽힌다."""
    items = [item for item in items if item["type"] != PASSAGE]
    written = sum(item["type"] == WRITTEN for item in items)
    scored = all("points" in item for item in items)
    kinds = [(name, [float(item.get("points", 0)) for item in items if (item["type"] == WRITTEN) == is_written])
             for name, is_written in (("선택형", False), ("서답형", True))]
    parts = [f"{name} {len(points)}문항" + (f"({round(sum(points), 1):g}점)" if scored else "") for name, points in kinds if points]
    total = round(sum(sum(points) for _, points in kinds), 1)
    score = f", 총점 {total:g}점" if scored and len(parts) > 1 else ""
    first, count = ("선택형", len(items) - written) if len(items) > written else ("서답형", written)
    return ", ".join(parts) + score, f"{first}({count}문항)"


def _cell_fills(values: dict, tables: tuple) -> list[tuple[str, dict]]:
    """과목명·코드번호·반 칸은 글이 짧아(000, 00) 찾기로 고치지 않고 이름표 오른쪽 칸을 짚는다."""
    fills = []
    for table in tables:
        for cell in table.cells:
            place = {"table": table.number, "row": cell.row + 1, "col": cell.col + 1}
            for key, label, old, unknown in LABELLED:
                text = values.get(key, unknown)
                if text and cell.text.strip() == old and _left_label(place, tables) == label:
                    fills.append((key, {**place, "text": text}))
    return fills


def named_fills(values: dict, items: list[dict], tables: tuple) -> list[tuple[str, dict]]:
    """(head의 항목 이름, fills 지시) 목록. 양식에 없는 자리는 부르는 쪽이 건너뛴다."""
    def get(key: str, unknown: str) -> str:
        return values.get(key, unknown)

    name = get("exam", "제○회 정기시험")
    day = get("date", "○월 ○일 (○)")
    year = "" if "년" in day else f"{get('year', '○○○○')}년 "
    counts, heading = _count_texts(items)
    finds = [("exam", TITLE, f"{get('year', '○○○○')}학년도 {get('term', '○')}학기 {name}"), ("year", "", ""), ("term", "", ""),
             ("date", WHEN, f"{year}{day} {get('period', '○')}교시"), ("period", "", ""),
             ("grade", "제0학년", f"제{get('grade', '○')}학년"), ("subject", "<000>", f"<{get('subject', '○○')}>"),
             ("copies", COPIES, "○매"), ("", COUNT_LINE, counts), ("pages", PAGE_COUNT, "총 ○면"), ("", COUNT_TITLE, heading)]
    if "school" in values:
        finds += [("school", blank, values["school"]) for blank in ("00고등학교", "○○고등학교") if blank != values["school"]]
    return _cell_fills(values, tables) + [(key, {"find": find, "replace": text, "all": True}) for key, find, text in finds if find]


def _check_lines(values: dict, places: set[str]) -> list[str]:
    """○로 둔 자리를 답변의 확인 필요 목록에 옮겨 적을 줄. 표시 없이 ○만 남거나 쪽 수가 빠진 일이 있다 (7회차 문항 5, 2026-12-17)."""
    unknown = [HEAD_KEYS[key] for key in HEAD_KEYS if key not in values and key in places and key not in ("class", "school")]
    school = values.get("school", "")
    lines = [f"학교 이름: {school}로 둠"] if "○" in school else []
    lines += [f"{', '.join(unknown)}: 값을 받지 못해 ○로 둠"] if unknown else []
    lines += ['쪽 수: 한글에서 열어 확인하고 "총 ○면"을 채워 주세요'] if "pages" in places else []
    lines += ["인쇄매수: ○매로 둠"] if "copies" in places else []
    return [f"- [확인 필요] {line}" for line in lines]


def head_value_notes(values: dict, applied: set[str], items: list[dict]) -> list[str]:
    """○로 둔 값, 양식에 자리가 없던 값, 100점이 아닌 배점 합계를 알린다."""
    places = applied | ({"year", "term"} if "exam" in applied else set()) | ({"period"} if "date" in applied else set())
    notes = []
    lines = _check_lines(values, places)
    if lines:
        notes.append("\n".join(['머리·꼬리에 ○로 둔 자리가 있습니다. 답변 맨 아래 "확인 필요" 목록에 아래 줄을 [확인 필요] 표시까지 그대로 옮겨 적으세요', *lines]))
    lost = [key for key in values if key not in places]
    if lost:
        notes.append(f"이 양식에서 넣을 자리를 찾지 못한 head 값: {', '.join(lost)}. --inspect로 보고 fills로 넣어 주세요")
    asked = [item for item in items if item["type"] != PASSAGE]
    fewer = {len(item["choices"]) for item in asked if len(item.get("choices", [])) not in (0, FULL_CHOICES)}
    if fewer and re.search(r"중학교|고등학교|[중고]$", values.get("school", "")):
        notes.append(f"{'·'.join(map(str, sorted(fewer)))}지선다 문항이 있습니다. 교사가 정하지 않았으면 중·고등학교 기본값인 {FULL_CHOICES}지선다로 만드세요. "
                     "교사가 정했으면 그대로 두고 답변에 밝히세요")
    total = round(sum(float(item.get("points", 0)) for item in asked), 1)
    if all("points" in item for item in asked) and total != FULL_SCORE:
        notes.append(f"배점 합계가 {total:g}점입니다. 교사가 총점을 정하지 않았으면 {FULL_SCORE}점이 되게 points를 나눠 주세요. 이대로 두려면 답변의 기본값 목록에 밝히세요")
    return notes


def today_notes(fills: list[dict], today: datetime.date | None = None) -> list[str]:
    """시험 날짜에 오늘을 적었으면 되묻는다. 교사가 알려 주지 않은 날짜를 오늘로 채우는 일이 잦다."""
    today = today or datetime.date.today()
    written = " ".join(str(fill.get("replace", fill.get("text", ""))) for fill in fills)
    if (str(today.month), str(today.day)) not in [(month.lstrip("0"), day.lstrip("0")) for month, day in DAY.findall(written)]:
        return []
    return ["시험 날짜가 오늘입니다. 교사가 알려 준 날짜가 아니면 head의 date를 빼고(fills면 ○월 ○일) 다시 만드세요"]

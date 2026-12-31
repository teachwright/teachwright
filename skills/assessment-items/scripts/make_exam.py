"""지시 파일 하나로 문제지 원안지, 학생용, 정답및채점기준(, 문항정보표)을 한 번에 만든다. 표준 라이브러리만 쓴다.

파일을 따로 만들게 했더니 정답이 표시된 원안지만 내거나, 손으로 쓴 해설의 선지 번호가 시험지와 어긋났다
(Codex 호환 시험 문제 17·24, 2026-12-15). 하나라도 만들지 못하면 아무 파일도 남기지 않는다.

사용법:
    python make_exam.py 지시.json 결과폴더 --check              # 파일을 남기지 않고 고칠 곳만 본다
    python make_exam.py 지시.json 결과폴더                      # 파일을 만든다
    python make_exam.py 지시.json 결과폴더 --verify 검산.py      # 정답을 따로 계산해 견주고, 다르면 만들지 않는다 (references/verify.md)
    python make_exam.py 지시.json 결과폴더 --form 학교양식.hwpx  # 학교 시험지 양식 (머리와 꼬리는 fills로 고친다)

지시 JSON은 fill_exam.py와 같고(head, fills, items. 선택형마다 verdicts가, 시험이면 모든 문항에 base(성취기준과 근거, exam_standards.py)가 있어야 한다), 아래를 더한다.
{
  "key": [                                # 정답및채점기준에 넣을 글. make_hwpx.py의 blocks와 같다. 서답형이 있으면 꼭 적는다
    {"type": "heading", "level": 2, "text": "서답형 1 채점 기준"},
    {"type": "table", "header": ["평가 요소", "채점 요소", "배점", "수행 수준"], "rows": [["...", "...", "10점", "..."]]},
    {"type": "paragraph", "text": "예시 답안: ..."}
  ],
  "judged": {"3F2A": "눈에 띄지 않음: 오답도 모두 세포 안 구조라 낱말 수로 답이 좁혀지지 않음"},   # 도구가 "[판단 3F2A]"로 알린 곳을 고치지 않을 때. 문항을 고치면 표시가 바뀐다
  "clues": {"code": "도구가 알린 표시", "items": {"1": {"fact": "정답을 알게 하는 사실", "near": {"4": "4번을 읽어도 좁혀지지 않는 까닭"}}}},   # 모든 문항 쌍의 단서를 대조한 기록. 문항이 둘 이상이면 꼭 있어야 한다
  # 서답형 하나에 물음이 (1), (2)로 나뉘면 그 문항의 clues에 "parts": {"1": "까닭", "2": "까닭"}도 적는다 (fill_exam_parts.py)
  "trials": {"1": [{"시킨 것만": ["답 글", 5, "그 답이 들어가는 칸의 말", "문두의 말"], "답만": [...], "까닭만": [...], "자료만": [...], "다른 까닭": [...]}]},   # 서답형 채점표로 본보기 답을 매겨 본 기록. 부분 점수가 있는 채점 요소마다 꼭 있어야 한다 (fill_exam_trial.py)
  "info": {"header": ["문항", "유형", "내용 영역", "성취기준", "행동 영역", "난이도", "배점", "정답"], "rows": [...]},   # 문항정보표 (있을 때만 만든다)
  "level": "보통"                         # 교사가 정한 난이도: "쉽게", "보통", "어렵게" 또는 비율. 정기시험이면 꼭 적는다. 문항정보표의 난이도와 견준다 (exam_level.py)
}
서답형 확인 안내(written_notice.py), 점수표, 선택형 정답표, 선지 순서 기준, 선택형 해설("1번 정답 ③"과 선지별 까닭), 문항정보표의 선택형 정답은 items에서 만드니 적지 않는다.
그림 칸에 credit(출처)이 있으면 정답및채점기준 맨 끝에 "자료 출처"로 모은다. 시험지(원안지, 학생용)에는 찍지 않는다.
"""

from __future__ import annotations

import json
import re
import sys
import tempfile
import zipfile
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if not (SCRIPT_DIR / "fill_exam.py").exists():
    sys.path.insert(0, str(SCRIPT_DIR.parents[2] / "shared" / "scripts"))

from exam_info import check_codes, check_points, unread_answer_head  # noqa: E402
from exam_level import check_level  # noqa: E402
from exam_standards import base_blocks, base_notes, check_bases, drawing_notes, needs_bases, standard_notes, standards_on_paper  # noqa: E402
from exam_verify import run_checker  # noqa: E402
from fill_exam import check_head_given, fill_exam  # noqa: E402
from fill_exam_arrange import ORDER_TITLE, answer_columns, arrange_choices, expand_blocks  # noqa: E402
from fill_exam_figure import drawn_words  # noqa: E402
from fill_exam_judge import ask, require_judged, settle  # noqa: E402
from fill_exam_numbers import exam_written_notice  # noqa: E402
from fill_exam_pairs import open_pairs  # noqa: E402
from fill_exam_parse import WRITTEN  # noqa: E402
from fill_exam_spec import PASSAGE, _validate, pictures_of  # noqa: E402
from fill_exam_trial import open_trials  # noqa: E402
from make_hwpx import build_hwpx  # noqa: E402
from make_hwpx_answers import CIRCLED, check_key, explained_by_hand  # noqa: E402
from make_hwpx_check import refuse_foreign_target, validate_package  # noqa: E402
from make_hwpx_save import BLANK_PNG, PREVIEW_IMAGE, file_error_message, input_error  # noqa: E402
from make_hwpx_text import real_newlines  # noqa: E402

DEFAULT_FORM = SCRIPT_DIR.parent / "assets" / "exam_form.hwpx"
TEACHER, STUDENT, KEY, INFO = "문제지_원안지.hwpx", "문제지_학생용.hwpx", "정답및채점기준.hwpx", "문항정보표.hwpx"
METADATA = re.compile(rb"<opf:metadata.*?</opf:metadata>", re.S)
INFO_WIDTHS = {"문항": 3, "유형": 3.5, "내용 영역": 6, "성취기준": 6, "행동 영역": 3, "난이도": 2.5, "배점": 2, "정답": 2}      # 성취기준 코드가 한 줄에 든다
OTHER_WIDTH = 4


def _blocks(value: object, name: str) -> list[dict]:
    blocks = [value] if isinstance(value, dict) else value
    if not isinstance(blocks, list) or not all(isinstance(block, dict) for block in blocks):
        raise ValueError(f"{name}는 make_hwpx.py의 blocks와 같은 {{...}} 목록이어야 함")
    return blocks


def _with_answers(block: dict, exam: str, chosen: bool) -> dict:
    """문항 번호와 정답 칸이 있는 표는 선택형 정답을 items에서 채운다. 칸 이름을 알아보지 못한 채 손으로 적은 정답을 내지 않는다."""
    if not chosen or "rows" not in block:
        return block
    unread = unread_answer_head(block.get("header"))
    if answer_columns(block.get("header")) and not unread:
        return {**block, "exam": exam}
    if unread or any(mark in json.dumps(block["rows"], ensure_ascii=False) for mark in CIRCLED):
        raise ValueError(f'info의 정답 칸을 찾지 못했거나 채우지 못하는 정답 칸이 있음{f" ({unread})" if unread else ""}. header의 칸 이름을 "문항"과 "정답"으로 적어 주세요. 정답은 도구가 채웁니다')
    return block


def _center(text: str) -> dict:
    return {"text": text, "align": "center"}


def _score_table(chosen: list[dict], written: list[dict]) -> list[dict]:
    """과목 점수표(선택형 만점 | 서답형 만점 | 과목 만점). 배점이 빠진 문항이 있으면 만들지 않는다."""
    if not all("points" in item for item in chosen + written):
        return []
    parts = [(f"{name} 만점", sum(float(item["points"]) for item in items)) for name, items in (("선택형", chosen), ("서답형", written)) if items]
    parts.append(("과목 만점", sum(points for _, points in parts)))
    return [{"type": "table", "header": [name for name, _ in parts], "rows": [[_center(f"{round(points, 1):g}점") for _, points in parts]]}]


def _picture_name(picture: dict) -> str:
    return str(picture.get("caption") or "").strip() or str(re.split(r"[\\/]", picture["file"])[-1])


def credit_blocks(items: list[dict]) -> list[dict]:
    """그림 출처. 표에 넣으면 긴 주소가 칸을 넘어서 문단으로, 이름과 주소가 바뀌지 않게 글자 그대로(literal) 찍는다."""
    lines = [f"{number}번 {_picture_name(one)}: {str(one['credit']).strip()}"
            for number, item in enumerate(items, 1) for one in pictures_of(item) if one.get("credit")]
    return [{"type": "heading", "level": 2, "text": "자료 출처"},
            *({"type": "paragraph", "text": line, "align": "left", "literal": True} for line in lines)] if lines else []


def _refuse_empty_key(blocks: list[dict]) -> None:
    """제목만 있고 답이나 기준이 없는 서답형. 그대로 내면 채점할 근거가 없다."""
    def is_heading(block: dict) -> bool:
        return block.get("type") == "heading"

    def printed(block: dict) -> bool:
        """종이에 글이나 그림이 찍히는가. 빈 문단과 칸이 모두 빈 표는 없는 것과 같다."""
        if "rows" in block:
            return any(str(cell.get("text", "") if isinstance(cell, dict) else cell).strip() for row in block["rows"] or [] for cell in row)
        return bool(str(block["text"]).strip()) if "text" in block else True
    blocks = [block for block in blocks if is_heading(block) or printed(block)]
    empty = [str(block.get("text", "")) for block, after in zip(blocks, [*blocks[1:], {"type": "heading", "level": 1}])
             if is_heading(block) and is_heading(after) and int(after.get("level") or 1) <= int(block.get("level") or 1)]
    if empty or not any(not is_heading(block) for block in blocks):
        raise ValueError(f"key에 제목만 있고 내용이 없음: {', '.join(empty) or '전체'}. 그 아래에 예시 답안과 채점 기준을 적어 주세요")


def key_spec(spec: dict, exam: str, folder: Path, notice: str = "") -> dict:
    """정답및채점기준 명세: 서답형 확인 안내(notice) → 점수표 → 선택형 정답표 → key에 적은 글(서답형 채점 기준 등) → 선택형 해설 → 그림 출처."""
    items = [item for item in spec["items"] if item["type"] != PASSAGE]
    written = [item for item in items if item["type"] == WRITTEN]
    chosen = [item for item in items if item["type"] != WRITTEN]
    given = _blocks(spec.get("key") or [], "key")
    if written and not given:
        raise ValueError(f"서답형 {len(written)}문항의 채점 기준과 예시 답안이 없음. key에 make_hwpx.py의 blocks처럼 적어 주세요")
    if written:
        _refuse_empty_key(given)
    by_hand = explained_by_hand({"blocks": given}, set(range(1, len(chosen) + 1)))
    if by_hand:
        raise ValueError(f"key에 선택형 {', '.join(map(str, by_hand))}번의 해설이 있음. 선택형 해설은 verdicts에서 만드니 지우고, 덧붙일 까닭은 verdicts에 적어 주세요")
    blocks = ([{"type": "paragraph", "text": notice}] if notice else []) + _score_table(chosen, written)
    if chosen:
        blocks += [{"type": "heading", "level": 2, "text": "선택형 정답"}, {"type": "exam_table", "exam": exam},
                   {"type": "heading", "level": 2, "text": ORDER_TITLE}, {"type": "exam_order", "exam": exam}]      # 도구가 정한 기준 (바147)
    blocks += given
    if chosen:
        blocks += [{"type": "heading", "level": 2, "text": "선택형 해설"}, {"type": "exam_explain", "exam": exam}]
    names, count = [], 0
    for number, item in enumerate(items, 1):
        count += item["type"] == WRITTEN
        names.append(f"서답형 {count}" if item["type"] == WRITTEN else str(number))
    blocks += base_blocks(names, items) + credit_blocks(items)
    return _document("정답 및 채점 기준", spec, blocks, folder)


def info_spec(spec: dict, exam: str, folder: Path) -> dict:
    chosen = any(item["type"] not in (PASSAGE, WRITTEN) for item in spec["items"])
    blocks = [{"type": "table", **block} if "rows" in block else block for block in _blocks(spec["info"], "info")]
    blocks = [{**block, "rows": [[_center(cell) if isinstance(cell, str) else cell for cell in row] for row in block["rows"]]}
              if "rows" in block else block for block in blocks]
    blocks = [{**block, "widths": [INFO_WIDTHS.get(name, OTHER_WIDTH) for name in block["header"]]}
              if "성취기준" in (block.get("header") or []) and "widths" not in block else block for block in blocks]
    return _document("문항정보표", spec, [_with_answers(block, exam, chosen) for block in blocks], folder)


def _document(title: str, spec: dict, blocks: list[dict], folder: Path) -> dict:
    head = spec.get("head") if isinstance(spec.get("head"), dict) else {}
    name = " ".join(str(head[key]) for key in ("subject", "exam") if head.get(key))
    return expand_blocks({"page": "sheet", "page_numbers": "center", "title": title, "doc_title": f"{name} {title}".strip(), "blocks": blocks}, folder)


CLASS_TEST = re.compile(r"퀴즈|쪽지|연습|확인\s?문제")          # 수업에서 보는 짧은 시험. 정기시험이 아니다
NOT_WANTED = re.compile(r"필요\s?(?:는\s?|가\s?)?(?:없|하지\s?않)|불필요|빼|생략|제외|없이|없어도|말고|만들지|안\s?만들|안\s?(?:내|해)도")
STILL_WANTED = re.compile(r"(?:빼|빼먹|빠뜨리|생략하|제외하)지\s?(?:말|않|마)")


def _info_notes(spec: dict) -> list[str]:
    """문항정보표(info)가 없을 때: 정기시험은 막고, 단원평가는 알리고, 형성평가는 그대로 둔다.
    정기시험도 교사가 필요 없다고 했으면 그 말을 no_info에 적어 만든다."""
    said = spec.get("no_info")
    if said is not None and (not isinstance(said, str) or not said.strip()):
        raise ValueError("'no_info'에는 문항정보표가 필요 없다고 한 선생님의 말을 글로 적어 주세요")
    if said and (not NOT_WANTED.search(said) or STILL_WANTED.search(said)):
        raise ValueError(f"'no_info'의 말({said.strip()})이 문항정보표가 필요 없다는 뜻인지 알 수 없습니다. "
                         "필요하면 info를 적고, 필요 없다고 했으면 그 말을 그대로 옮겨 주세요")
    if spec.get("info"):
        if said:
            raise ValueError("'info'와 'no_info'를 함께 적을 수 없습니다. 문항정보표를 만들면 'no_info'를 빼 주세요")
        return []
    exam = str((spec.get("head") or {}).get("exam", "")).strip()
    if not exam or CLASS_TEST.search(exam) or not needs_bases(spec.get("head"), []):
        return ["문항정보표를 만들지 않음: 단원평가는 info를 적으면 네 파일로 냄"] if "단원" in exam and not said else []
    if said:
        return [f"문항정보표 없이 만듦: 선생님이 필요 없다고 함(\"{said.strip()}\")"]
    raise ValueError("정기시험인데 문항정보표(info)가 없습니다. info를 적어 주세요. "
                     "선생님이 필요 없다고 했을 때만 그 말을 'no_info'에 적으면 문항정보표 없이 만듭니다")


def make_files(source: Path, form: Path, folder: Path) -> tuple[list[str], list[str], str]:
    """folder에 파일을 모두 만든다. (파일 이름들, 알림, 서답형 확인 안내)"""
    spec = real_newlines(json.loads(source.read_text(encoding="utf-8-sig")))
    _validate(spec)
    check_head_given(form, spec)
    asked = [item for item in spec["items"] if item["type"] != PASSAGE]
    notes = []
    if shown := standards_on_paper(spec["items"], lambda item: drawn_words(item, source.parent)):
        raise ValueError(f"문항 {', '.join(shown)}: 문제지에 성취기준이 들어 있습니다. 문두와 자료에서 빼고 base와 info에만 적어 주세요")
    if needs_bases(spec.get("head"), asked):
        check_bases(asked)
        written = [at for at, item in enumerate(asked) if item["type"] == WRITTEN]
        check_codes(_blocks(spec.get("info") or [], "info"), [item["base"]["code"].strip() for item in asked], written)
        notes += drawing_notes(asked, str(spec.get("head", {}).get("subject", "")))
    check_points(_blocks(spec.get("info") or [], "info"), [float(item["points"]) if "points" in item else None for item in asked],
                 [at for at, item in enumerate(asked) if item["type"] == WRITTEN])
    notes += _info_notes(spec)
    notice = exam_written_notice(form, spec)          # 서답형이 있으면 늘 넣는다. 지시로 빼거나 고칠 수 없다
    documents = [(KEY, key_spec(spec, source.name, source.parent, notice))]
    if spec.get("info"):
        documents.append((INFO, info_spec(spec, source.name, source.parent)))
    notes += check_level(spec.get("level"), _blocks(spec.get("info") or [], "info"), needs_bases(spec.get("head"), []))
    notes += base_notes(asked)
    notes += list(fill_exam(form, spec, folder / TEACHER, False, source.parent).notes)
    notes += fill_exam(form, spec, folder / STUDENT, True, source.parent).notes
    for name, document in documents:
        check_key(document)
        notes += [f"{name}: {note}" for note in build_hwpx(document, folder / name)]
    head = spec.get("head") if isinstance(spec.get("head"), dict) else {}
    written = json.dumps([spec.get("key"), spec.get("info")], ensure_ascii=False)
    notes += [ask(note, ("다른 영역",), note) for note in standard_notes(written, str(head.get("exam", "")), str(head.get("subject", "")))]
    names = [TEACHER, STUDENT, *(name for name, _ in documents)]
    problems = [f"{name}: {problem}" for name in names for problem in validate_package(folder / name)]
    if problems:
        raise RuntimeError("만든 파일 검사 실패\n" + "\n".join(problems))
    return names, list(dict.fromkeys(notes)), notice


def _metadata(path: Path) -> tuple[bytes, bytes]:
    """한글에서 저장하면 바뀌는 자리: 저장한 사람·때, 미리 보기 그림."""
    with zipfile.ZipFile(path) as archive:
        found = METADATA.search(archive.read("Contents/content.hpf"))
        return found[0] if found else b"", archive.read(PREVIEW_IMAGE) if PREVIEW_IMAGE in archive.namelist() else BLANK_PNG


def refuse_changed(target: Path, form: Path) -> None:
    """같은 폴더에 다시 만들 때 이 도구가 만든 그대로인 파일만 바꾼다. 교사가 한글에서 저장한 파일은 건드리지 않는다.

    늘 막았더니 AI가 새 폴더를 만들어 옛 시험지 폴더가 함께 남았다 (재평가 r2-fix8, 2026-12-15)."""
    for name in (KEY, INFO):
        refuse_foreign_target(target / name)
    for path in (one for one in (target / TEACHER, target / STUDENT) if one.exists()):
        try:
            same = _metadata(path) == (_metadata(form)[0], BLANK_PNG)
        except (zipfile.BadZipFile, KeyError, RuntimeError):
            same = False
        if not same:
            raise FileExistsError(f"고친 파일일 수 있어 덮어쓰지 않음: {path.name}. 다른 폴더 이름을 적어 주세요")


def publish_all(made: Path, target: Path, names: list[str]) -> None:
    """모두 쓰거나 처음 상태로 되돌린다. 옮기지 않고 새로 써서 결과 폴더의 접근 권한을 그대로 물려받게 한다(윈도의 임시 폴더는 권한이 좁다).

    정답이 표시된 원안지는 맨 나중에 쓴다."""
    folders = [folder for folder in (target, *target.parents) if not folder.exists()]
    before = {target / name: (target / name).read_bytes() for name in names if (target / name).exists()}
    written = []
    try:
        target.mkdir(parents=True, exist_ok=True)
        for name in sorted(names, key=lambda one: one == TEACHER):
            path = target / name
            with open(path, "wb" if path in before else "xb") as file:      # 그사이 생긴 파일은 덮어쓰지 않는다
                written.append(path)
                file.write((made / name).read_bytes())
    except BaseException:
        for path in written:
            if path in before:
                path.write_bytes(before[path])
            else:
                path.unlink(missing_ok=True)
        for folder in folders:
            if folder.is_dir() and not any(folder.iterdir()):
                folder.rmdir()
        raise


def _pairs_of(spec: dict) -> list[str]:
    named = arrange_choices(_validate(spec)[1])[0]
    return open_pairs(named, spec.get("clues"), spec.get("key")) + open_trials(named, spec.get("trials"), spec.get("key"), spec)


def _pairs_early(source: Path) -> list[str]:
    """다른 오류로 멈춘 --check에 붙일 대조 알림. 지시를 읽지 못하면 없다(먼저 난 오류를 알린다)."""
    try:
        return _pairs_of(real_newlines(json.loads(source.read_text(encoding="utf-8-sig"))))
    except (ValueError, TypeError, KeyError, AttributeError):
        return []


def verify(source: Path, checker: Path | None) -> str:
    """검산 결과로 보여 줄 글. 검산 파일이 없으면 facts가 있는 문항만 알린다. 통과하지 못하면 VerifyFailed."""
    spec = real_newlines(json.loads(source.read_text(encoding="utf-8-sig")))
    _validate(spec)
    if checker:
        return f"검산 통과: {checker.name}\n{run_checker(checker, source)}\n"
    items = [item for item in spec["items"] if item["type"] != PASSAGE]
    left = [f"{number}번" for number, item in enumerate(items, 1) if item.get("facts")]
    return f"참고: {', '.join(left)}에 facts가 있는데 검산하지 않았습니다. --verify 검산.py를 붙이면 정답을 따로 계산해 견줍니다\n" if left else ""


def run(source: Path, target: Path, form: Path, check: bool, checker: Path | None = None) -> str:
    """검산하고, 임시 폴더에 모두 만들어 본 뒤 결과 폴더에 쓴다."""
    refuse_changed(target, form)
    before = source.read_bytes()
    checked = verify(source, checker)
    with tempfile.TemporaryDirectory(prefix="make_exam_") as temp:
        try:
            names, notes, notice = make_files(source, form, Path(temp))
        except ValueError as error:
            if check and (early := _pairs_early(source)):          # 다른 오류를 고친 다음 실행까지 기다리지 않게 함께 알린다
                raise type(error)(f"{error}\n문항 사이의 단서와 서답형 매겨 보기도 함께 고칩니다\n" + "\n".join(early)) from error
            raise
        if INFO not in names and (target / INFO).exists():
            raise ValueError(f"결과 폴더에 전에 만든 {INFO}가 있어 새 시험지와 어긋날 수 있음. info를 함께 적거나 다른 폴더 이름을 적어 주세요")
        spec = real_newlines(json.loads(source.read_text(encoding="utf-8-sig")))
        judged, pairs = spec.get("judged"), _pairs_of(spec)
        notes, waiting = settle(notes, judged) if check else (require_judged(notes, judged, pairs), [])
        waiting += pairs if check else []
        if not check:
            if source.read_bytes() != before:
                raise ValueError("파일을 만드는 동안 지시 파일이 바뀌었습니다. 다시 실행해 주세요")
            refuse_changed(target, form)          # 검산하는 동안 교사가 저장했을 수 있다
            publish_all(Path(temp), target, names)
    said = "".join(f"참고: {note}\n" for note in notes) + checked
    told = f"확인 필요: {notice}\n" if notice else ""
    if check:
        todo = "".join(f"- {question}\n" for question in waiting)
        first = f"판단이 필요한 곳 {len(waiting)}개. 문항을 고치거나 지시의 judged·clues·trials에 적어야 파일이 나옵니다\n{todo}" if waiting else ""
        return f"미리 보기: 파일 {len(names)}개를 만들어 보았습니다(아직 만들지 않음). 아래를 고친 뒤 --check 없이 실행하세요\n{first}{told}{said}"
    return (f"완료: {target} (파일 {len(names)}개, 구조 검사 통과)\n  {TEACHER}: 교사용. 정답에 형광펜이 있으니 학생에게 나눠 주지 않습니다\n"
            f"  {STUDENT}: 학생에게 나눠 줄 문제지\n" + "".join(f"  {name}\n" for name in names[2:]) + told + said)


def main(argv: list[str] | None = None) -> int:
    """만들면 0, 실패면 1, 사용법이 틀리면 2."""
    args = list(sys.argv[1:] if argv is None else argv)
    for stream in (sys.stdout, sys.stderr):      # 윈도 기본 출력(cp949)이면 도구가 한글 알림을 읽지 못한다
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    check = "--check" in args
    args = [arg for arg in args if arg != "--check"]
    form = DEFAULT_FORM
    if "--form" in args[:-1]:
        at = args.index("--form")
        form, args = Path(args[at + 1]), args[:at] + args[at + 2:]
    checker = None
    if "--verify" in args[:-1]:
        at = args.index("--verify")
        checker, args = Path(args[at + 1]), args[:at] + args[at + 2:]
    if len(args) != 2 or any(arg.startswith("--") for arg in args):
        sys.stdout.write("사용법:" + __doc__.split("사용법:")[1].split("지시 JSON은")[0])
        return 2
    try:
        sys.stdout.write(run(Path(args[0]).resolve(), Path(args[1]).resolve(), form, check, checker))
        return 0
    except OSError as error:
        failure = file_error_message(error)
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        failure = input_error(error)
    except RuntimeError as error:
        failure = str(error)
    sys.stdout.write(f"{failure}\n파일을 하나도 만들지 않았습니다\n")
    return 1


if __name__ == "__main__":
    sys.exit(main())

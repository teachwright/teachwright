"""지시 파일 하나로 문제지 원안지, 학생용, 정답및채점기준(, 문항정보표)을 한 번에 만든다. 표준 라이브러리만 쓴다.

파일을 따로 만들게 했더니 정답이 표시된 원안지만 내거나, 손으로 쓴 해설의 선지 번호가 시험지와 어긋났다
(Codex 호환 시험 문제 17·24, 2026-12-15). 하나라도 만들지 못하면 아무 파일도 남기지 않는다.

사용법:
    python make_exam.py 지시.json 결과폴더 --check              # 파일을 남기지 않고 고칠 곳만 본다
    python make_exam.py 지시.json 결과폴더                      # 파일을 만든다
    python make_exam.py 지시.json 결과폴더 --form 학교양식.hwpx  # 학교 시험지 양식 (머리와 꼬리는 fills로 고친다)

지시 JSON은 fill_exam.py와 같고(head, fills, items. 선택형마다 verdicts가 있어야 한다), 아래 둘을 더한다.
{
  "key": [                                # 정답및채점기준에 넣을 글. make_hwpx.py의 blocks와 같다. 서답형이 있으면 꼭 적는다
    {"type": "heading", "level": 2, "text": "서답형 1 채점 기준"},
    {"type": "table", "header": ["평가 요소", "채점 요소", "배점", "수행 수준"], "rows": [["...", "...", "10점", "..."]]},
    {"type": "paragraph", "text": "예시 답안: ..."}
  ],
  "info": {"header": ["문항", "유형", "내용 영역", "성취기준", "행동 영역", "난이도", "배점", "정답"], "rows": [...]}   # 문항정보표 (있을 때만 만든다)
}
점수표, 선택형 정답표, 선택형 해설("1번 정답 ③"과 선지별 까닭), 문항정보표의 선택형 정답은 items에서 만드니 적지 않는다.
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

from exam_standards import standard_notes  # noqa: E402
from fill_exam import check_head_given, fill_exam  # noqa: E402
from fill_exam_arrange import answer_columns, expand_blocks  # noqa: E402
from fill_exam_parse import WRITTEN  # noqa: E402
from fill_exam_spec import PASSAGE, _validate  # noqa: E402
from make_hwpx import build_hwpx  # noqa: E402
from make_hwpx_answers import CIRCLED, check_key, explained_by_hand  # noqa: E402
from make_hwpx_check import refuse_foreign_target, validate_package  # noqa: E402
from make_hwpx_save import BLANK_PNG, PREVIEW_IMAGE, file_error_message, input_error  # noqa: E402
from make_hwpx_text import real_newlines  # noqa: E402

DEFAULT_FORM = SCRIPT_DIR.parent / "assets" / "exam_form.hwpx"
TEACHER, STUDENT, KEY, INFO = "문제지_원안지.hwpx", "문제지_학생용.hwpx", "정답및채점기준.hwpx", "문항정보표.hwpx"
METADATA = re.compile(rb"<opf:metadata.*?</opf:metadata>", re.S)
INFO_WIDTHS = [3, 4, 6, 4, 3, 2, 2, 2]                        # 문항, 유형, 내용 영역, 성취기준, 행동 영역, 난이도, 배점, 정답


def _blocks(value: object, name: str) -> list[dict]:
    blocks = [value] if isinstance(value, dict) else value
    if not isinstance(blocks, list) or not all(isinstance(block, dict) for block in blocks):
        raise ValueError(f"{name}는 make_hwpx.py의 blocks와 같은 {{...}} 목록이어야 함")
    return blocks


def _with_answers(block: dict, exam: str, chosen: bool) -> dict:
    """문항 번호와 정답 칸이 있는 표는 선택형 정답을 items에서 채운다. 칸 이름을 알아보지 못한 채 손으로 적은 정답을 내지 않는다."""
    if not chosen or "rows" not in block:
        return block
    if answer_columns(block.get("header")):
        return {**block, "exam": exam}
    if any(mark in json.dumps(block["rows"], ensure_ascii=False) for mark in CIRCLED):
        raise ValueError('info의 정답 칸을 찾지 못함. header의 칸 이름을 "문항"과 "정답"으로 적어 주세요')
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


def key_spec(spec: dict, exam: str, folder: Path) -> dict:
    """정답및채점기준 명세: 점수표 → 선택형 정답표 → key에 적은 글(서답형 채점 기준 등) → 선택형 해설."""
    items = [item for item in spec["items"] if item["type"] != PASSAGE]
    written = [item for item in items if item["type"] == WRITTEN]
    chosen = [item for item in items if item["type"] != WRITTEN]
    given = _blocks(spec.get("key") or [], "key")
    if written and not given:
        raise ValueError(f"서답형 {len(written)}문항의 채점 기준과 예시 답안이 없음. key에 make_hwpx.py의 blocks처럼 적어 주세요")
    by_hand = explained_by_hand({"blocks": given}, set(range(1, len(chosen) + 1)))
    if by_hand:
        raise ValueError(f"key에 선택형 {', '.join(map(str, by_hand))}번의 해설이 있음. 선택형 해설은 verdicts에서 만드니 지우고, 덧붙일 까닭은 verdicts에 적어 주세요")
    blocks = _score_table(chosen, written)
    if chosen:
        blocks += [{"type": "heading", "level": 2, "text": "선택형 정답"}, {"type": "exam_table", "exam": exam}]
    blocks += given
    if chosen:
        blocks += [{"type": "heading", "level": 2, "text": "선택형 해설"}, {"type": "exam_explain", "exam": exam}]
    return _document("정답 및 채점 기준", spec, blocks, folder)


def info_spec(spec: dict, exam: str, folder: Path) -> dict:
    chosen = any(item["type"] not in (PASSAGE, WRITTEN) for item in spec["items"])
    blocks = [{"type": "table", **block} if "rows" in block else block for block in _blocks(spec["info"], "info")]
    blocks = [{**block, "rows": [[_center(cell) if isinstance(cell, str) else cell for cell in row] for row in block["rows"]]}
              if "rows" in block else block for block in blocks]
    blocks = [{**block, "widths": INFO_WIDTHS} if len(block.get("header") or []) == len(INFO_WIDTHS) and "widths" not in block else block
              for block in blocks]
    return _document("문항정보표", spec, [_with_answers(block, exam, chosen) for block in blocks], folder)


def _document(title: str, spec: dict, blocks: list[dict], folder: Path) -> dict:
    head = spec.get("head") if isinstance(spec.get("head"), dict) else {}
    name = " ".join(str(head[key]) for key in ("subject", "exam") if head.get(key))
    return expand_blocks({"page": "sheet", "page_numbers": "center", "title": title, "doc_title": f"{name} {title}".strip(), "blocks": blocks}, folder)


def make_files(source: Path, form: Path, folder: Path) -> tuple[list[str], list[str]]:
    """folder에 파일을 모두 만든다. (파일 이름들, 알림)"""
    spec = real_newlines(json.loads(source.read_text(encoding="utf-8-sig")))
    _validate(spec)
    check_head_given(form, spec)
    documents = [(KEY, key_spec(spec, source.name, source.parent))]
    if spec.get("info"):
        documents.append((INFO, info_spec(spec, source.name, source.parent)))
    notes = list(fill_exam(form, spec, folder / TEACHER, False, source.parent).notes)
    notes += fill_exam(form, spec, folder / STUDENT, True, source.parent).notes
    for name, document in documents:
        check_key(document)
        notes += [f"{name}: {note}" for note in build_hwpx(document, folder / name)]
    head = spec.get("head") if isinstance(spec.get("head"), dict) else {}
    written = json.dumps([spec.get("key"), spec.get("info")], ensure_ascii=False)
    notes += standard_notes(written, str(head.get("exam", "")), str(head.get("subject", "")))
    names = [TEACHER, STUDENT, *(name for name, _ in documents)]
    problems = [f"{name}: {problem}" for name in names for problem in validate_package(folder / name)]
    if problems:
        raise RuntimeError("만든 파일 검사 실패\n" + "\n".join(problems))
    return names, list(dict.fromkeys(notes))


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


def run(source: Path, target: Path, form: Path, check: bool) -> str:
    """임시 폴더에 모두 만들어 본 뒤 결과 폴더에 쓴다."""
    refuse_changed(target, form)
    with tempfile.TemporaryDirectory(prefix="make_exam_") as temp:
        names, notes = make_files(source, form, Path(temp))
        if INFO not in names and (target / INFO).exists():
            raise ValueError(f"결과 폴더에 전에 만든 {INFO}가 있어 새 시험지와 어긋날 수 있음. info를 함께 적거나 다른 폴더 이름을 적어 주세요")
        if not check:
            publish_all(Path(temp), target, names)
    said = "".join(f"참고: {note}\n" for note in notes)
    if check:
        return f"미리 보기: 파일 {len(names)}개를 만들 수 있습니다(아직 만들지 않음). 아래 알림을 고친 뒤 --check 없이 실행하세요\n{said}"
    return (f"완료: {target} (파일 {len(names)}개, 구조 검사 통과)\n  {TEACHER}: 교사용. 정답에 형광펜이 있으니 학생에게 나눠 주지 않습니다\n"
            f"  {STUDENT}: 학생에게 나눠 줄 문제지\n" + "".join(f"  {name}\n" for name in names[2:]) + said)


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
    if len(args) != 2 or any(arg.startswith("--") for arg in args):
        sys.stdout.write("사용법:" + __doc__.split("사용법:")[1].split("지시 JSON은")[0])
        return 2
    try:
        sys.stdout.write(run(Path(args[0]).resolve(), Path(args[1]).resolve(), form, check))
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

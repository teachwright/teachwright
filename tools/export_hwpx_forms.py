"""원격 MCP 의 양식 문서 생성기(JS)가 쓸 양식 원본과 비교 기준을 파이썬 스킬 스크립트에서 뽑는다.

수행평가 채점 기준표(rubric)와 수업지도안(lesson-plan)은 스킬의 기본 양식(assets/*.hwpx)을 바탕으로
make_rubric_form.py·make_lesson_form.py 가 칸을 늘리고 줄인다. JS 판(packages/mcp-remote/src/hwpx/rubric.ts,
lesson.ts)은 그 규칙을 그대로 옮긴 것이다. 이 스크립트는
- 양식 파일의 항목을 packages/mcp-remote/src/hwpx/forms/<이름>.json 으로 적고
  (JS 가 고치는 section0.xml·header.xml 은 글로, 바뀌지 않는 항목은 미리 줄여서),
- 시험 입력(tests/fixtures/hwpx-<이름>*.json)을 파이썬 스크립트로 만든 본문을 기준 파일로 적는다.
JS 시험은 같은 입력으로 만든 본문이 기준 파일과 글자 하나까지 같은지 본다.

사용법:
    python tools/export_hwpx_forms.py          # 양식 JSON 과 기준 파일을 다시 쓴다
    python tools/export_hwpx_forms.py --check  # 파이썬 스크립트와 다르면 1 로 끝난다 (시험이 부른다)
"""

from __future__ import annotations

import base64
import importlib.util
import json
import sys
import tempfile
import zipfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REMOTE = ROOT / "packages" / "mcp-remote"
FORMS_OUT = REMOTE / "src" / "hwpx" / "forms"
FIXTURES = REMOTE / "tests" / "fixtures"
SHARED = ROOT / "shared" / "scripts"
# 이름: (스킬 스크립트, 양식 파일, 시험 입력 이름들)
FORMS = {
    "rubric": (ROOT / "skills" / "rubric" / "scripts" / "make_rubric_form.py",
               ROOT / "skills" / "rubric" / "assets" / "rubric_form.hwpx", ("hwpx-rubric", "hwpx-rubric-stages", "hwpx-rubric-100")),
    "lesson": (ROOT / "skills" / "lesson-plan" / "scripts" / "make_lesson_form.py",
               ROOT / "skills" / "lesson-plan" / "assets" / "lesson_plan_form.hwpx",
               ("hwpx-lesson-split", "hwpx-lesson-integrated", "hwpx-lesson-long")),
}
TEXT_ENTRIES = ("mimetype", "Contents/section0.xml", "Contents/header.xml", "Preview/PrvText.txt")
OUTPUTS = (("Contents/section0.xml", "section0.xml"), ("Contents/header.xml", "header.xml"), ("Preview/PrvText.txt", "preview.txt"))


def _deflated(data: bytes) -> dict:
    packer = zlib.compressobj(9, zlib.DEFLATED, -15)
    body = packer.compress(data) + packer.flush()
    return {"deflated": base64.b64encode(body).decode("ascii"), "crc": zlib.crc32(data), "size": len(data)}


def _module(path: Path):
    sys.path.insert(0, str(SHARED))
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def form_json(form: Path) -> dict:
    with zipfile.ZipFile(form) as archive:
        infos = archive.infolist()
        entries = {}
        for info in infos:
            data = archive.read(info.filename)
            if info.filename in TEXT_ENTRIES:
                entries[info.filename] = {"text": data.decode("utf-8"), "stored": info.compress_type == zipfile.ZIP_STORED}
            else:
                entries[info.filename] = _deflated(data)
    return {
        "note": f"tools/export_hwpx_forms.py 가 {form.relative_to(ROOT).as_posix()} 에서 뽑은 파일. 손으로 고치지 말 것.",
        "order": [info.filename for info in infos],
        "entries": entries,
    }


def golden(script: Path, spec: dict) -> dict[str, str]:
    """스킬 스크립트로 만든 파일의 본문·머리 정보·미리 보기 글."""
    module = _module(script)
    with tempfile.TemporaryDirectory() as folder:
        out = Path(folder) / "out.hwpx"
        module.build(spec, out)
        with zipfile.ZipFile(out) as archive:
            return {suffix: archive.read(name).decode("utf-8") for name, suffix in OUTPUTS}


def render() -> dict[Path, str]:
    """다시 쓸 파일: 경로 → 글."""
    files: dict[Path, str] = {}
    for name, (script, form, fixtures) in FORMS.items():
        files[FORMS_OUT / f"{name}.json"] = json.dumps(form_json(form), ensure_ascii=False, indent=1) + "\n"
        for fixture in fixtures:
            spec = json.loads((FIXTURES / f"{fixture}.json").read_text(encoding="utf-8"))
            for suffix, text in golden(script, spec).items():
                files[FIXTURES / f"{fixture}.{suffix}"] = text
    return files


def comparable(path: Path, text: str):
    """비교용. 양식 JSON 은 미리 줄인 항목을 풀어 보고(zlib 판마다 바이트가 다를 수 있음), 글은 줄바꿈을 맞춘다."""
    if path.suffix != ".json" or path.parent != FORMS_OUT:
        return text.replace("\r\n", "\n")
    data = json.loads(text)
    for name, entry in data["entries"].items():
        if "deflated" in entry:
            raw = zlib.decompress(base64.b64decode(entry["deflated"]), -15)
            if zlib.crc32(raw) != entry["crc"] or len(raw) != entry["size"]:
                raise ValueError(f"{path.name} {name}: 풀어낸 내용의 CRC·크기가 적힌 값과 다릅니다")
            data["entries"][name] = {"raw": base64.b64encode(raw).decode("ascii")}
    return data


def stale() -> list[str]:
    """파이썬 스크립트와 다른 파일 이름 목록."""
    return [path.relative_to(ROOT).as_posix() for path, text in render().items()
            if not path.exists() or comparable(path, path.read_text(encoding="utf-8")) != comparable(path, text)]


def main(argv: list[str]) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if "--check" in argv:
        different = stale()
        if different:
            print("양식 원본·기준 파일이 파이썬 스크립트와 다릅니다. python tools/export_hwpx_forms.py 를 실행하세요: "
                  + ", ".join(different))
            return 1
        print("양식 원본·기준 파일이 파이썬 스크립트와 같습니다.")
        return 0
    FORMS_OUT.mkdir(parents=True, exist_ok=True)
    for path, text in render().items():
        path.write_bytes(text.encode("utf-8"))
        print(f"썼습니다: {path.relative_to(ROOT).as_posix()}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

"""Gemini 웹 앱용 가벼운 스킬 zip (tools/build_agents.py 가 부른다).

Gemini 웹 앱 스킬 업로드 한도 (support.google.com/gemini/answer/18977944, 2026-12-10 확인):
파일 100개 이하, 폴더 100MB 미만, SKILL.md 10MB 미만, zip 으로 올릴 수 있지만 그 안에 든 압축 파일(.zip, .hwpx)은 안 된다.
SKILL.md 는 zip 맨 위에 있어야 한다. .py·.sh·.js 는 올릴 수 있으나 인터넷·외부 API 가 필요하면 막힌다.

그래서 스킬마다 원본에서 다음을 뺀 가벼운 판을 만든다. 원본 SKILL.md 는 건드리지 않고 zip 안의 SKILL.md 에만 환경 안내를 붙인다.

  1. 올릴 수 없는 형식 (압축 파일·.hwpx·.ps1·글꼴·그림 원본 등)과 1MB 넘는 파일
  2. 이 환경에서 쓸 수 없는 기능의 파일 (LITE_ALWAYS_DROP: 근거 사슬 보고서)
  3. 위에서 뺀 파일을 쓰거나, 뺀 스크립트를 가져다 쓰는 스크립트
  4. 그래도 100개를 넘으면 쓸모가 낮은 순서(LITE_TIERS)로 파일 수가 맞을 때까지 더 뺀다

무엇을 왜 뺐는지는 dist/gemini-web/README.md 에 자동으로 적는다.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from build import _imported_modules, _write_zip

GEMINI_MAX_FILES = 100                 # 이하여야 한다 (문서: no more than 100)
LITE_MAX_FILES = GEMINI_MAX_FILES - 1  # 100개 미만으로 만든다 (여유 1개)
GEMINI_MAX_BYTES = 100 * 1024 * 1024
LITE_MAX_FILE_BYTES = 1024 * 1024      # 큰 자산 기준
# 문서가 막는 형식: 압축 파일(.hwpx 도 zip), 구형 Office, 오디오·비디오, 일부 코드, 그림 원본. 글꼴·ps1 은 쓸 곳이 없어 뺀다
GEMINI_UNSUPPORTED_SUFFIXES = (".hwpx", ".zip", ".tar", ".gz", ".7z", ".rar", ".skill", ".ps1",
                               ".woff", ".woff2", ".ttf", ".otf", ".eot", ".ts", ".tsx", ".jsx", ".sql",
                               ".cs", ".kt", ".kts", ".php", ".r", ".rb", ".scala", ".swift",
                               ".doc", ".xls", ".ppt", ".mp3", ".mp4", ".wav", ".pyc",
                               ".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".tif", ".tiff", ".ico")
SKILL_MD = "SKILL.md"
LICENSE_NAME, LICENSE_TXT = "LICENSE", "LICENSE.txt"   # 확장자 없는 파일은 올릴 때 거부될 수 있어 .txt 로 바꾼다

LITE_NOTE_MARK = "Gemini 웹 앱 가벼운 판"   # 환경 안내가 들어갔는지 알아보는 표지
LITE_NOTE = (
    f"> **{LITE_NOTE_MARK}**: 이 판은 Gemini 웹 앱의 스킬 업로드 한도(파일 100개, 100MB, 압축 파일 금지)에 맞춰 줄였다. "
    "이 환경에서는 한글(hwpx) 파일을 만들 수 없다. 아래 지침이 한글·엑셀·파워포인트 파일을 만들라고 해도 파일을 만들려 하지 말고, "
    "내용을 표와 글로 답에 내고 교사가 한글에 옮겨 붙이도록 안내한다. "
    "양식 파일·글꼴·일부 스크립트와 참고 자료는 이 판에 들어 있지 않다. 지침이 언급한 파일이 없으면 있는 자료만으로 진행하고, "
    "없는 파일의 내용을 지어내지 않는다.\n\n"
)


@dataclass(frozen=True)
class Tier:
    reason: str
    pattern: re.Pattern


# 파일 수와 상관없이 늘 빼는 것. 근거 사슬 보고서는 한글 보고서를 만드는 일이 전부라 이 환경에서 쓸 수 없다.
# 본체(evidence_chain.py)는 make_hwpx 가 빠지면 따라 빠지지만, 남는 보조 모듈과 안내 문서가 파일 수만 차지한다
# (문항 97→99개, 세특 96→98개로 한도에 닿았다. 2026-12-11)
LITE_ALWAYS_DROP = (
    Tier("근거 사슬 보고서(한글 보고서를 만드는 스크립트와 그 안내라 이 환경에서 쓸 수 없음)",
         re.compile(r"^(scripts/evidence_chain[a-z_]*\.py|references/evidence-chain\.md)$")),
)

# 한글 생성기(make_hwpx.py)가 빠졌을 때 함께 빼는 짝 파일: 그 코드의 라이선스·안내와 그 생성기만 쓰는 점검 모듈.
# 혼자서는 쓸 곳이 없는데 파일 수만 차지했다 (세특은 근거 사슬을 따라 make_hwpx 가 실리면서 99개로 한도에 닿았다)
HWPX_WRITER = "scripts/make_hwpx.py"
HWPX_WRITER_COMPANIONS = Tier("빠진 한글 생성기(make_hwpx.py)의 라이선스·안내·점검 파일(혼자서는 쓸 곳이 없음)",
                              re.compile(r"^scripts/make_hwpx_(LICENSE\.txt|NOTICE\.txt|lint\.py)$"))

# 100개를 넘을 때만, 앞에서부터 하나씩 더 뺀다 (쓸모가 낮은 것부터)
LITE_TIERS = (
    Tier("슬라이드 엔진(Node 실행 환경이 필요함)", re.compile(r"^scripts/slides/")),
    Tier("스크립트 시험 자료", re.compile(r"^scripts/fixtures/")),
    Tier("한글·엑셀 파일을 만드는 스크립트(이 환경은 파일을 만들 수 없음)",
         re.compile(r"^scripts/(make_|convert_|fill_|inspect_form|apply_|verify_|frame_|asset_)")),
    Tier("한글 파일을 점검하는 스크립트(점검할 파일이 없음)", re.compile(r"^scripts/(check_|worksheet_legacy)")),
    Tier("교육과정 보조 자료(핵심 아이디어·내용 요소·교수학습 및 평가 원문)",
         re.compile(r"^references/curriculum/(core-ideas|content-elements|teaching-assessment)/")),
    Tier("한글 학습지 생성기가 읽는 틀·디자인 데이터(생성기 스크립트가 빠져 쓸 곳이 없음)",
         re.compile(r"^assets/templates/[^/]+\.json$")),
)


@dataclass(frozen=True)
class LiteSkill:
    files: dict[str, Path]                   # 가벼운 판에 들어갈 파일 {zip 안 경로: 원본}
    removed: dict[str, list[str]]            # {뺀 이유: [스킬 안 경로]}
    original_count: int


def _unsupported_reason(path: str, source: Path) -> str | None:
    if path.lower().endswith(GEMINI_UNSUPPORTED_SUFFIXES):
        return "Gemini 웹이 받지 않는 형식(압축 파일·한글 양식·글꼴·그림 원본·ps1 등)"
    if source.stat().st_size >= LITE_MAX_FILE_BYTES:
        return "큰 자산(1MB 이상)"
    if "." not in Path(path).name and path != LICENSE_NAME:
        return "확장자 없는 파일"
    return None


def _dependent_names(removed: dict[str, Path]) -> set[str]:
    """빠진 파일 이름(경로와 파일 이름). 스크립트가 이 글자를 담고 있으면 그 파일을 쓰는 것으로 본다."""
    names: set[str] = set()
    for path in removed:
        base = path.rsplit("/", 1)[-1]
        if base != LICENSE_NAME and not base.endswith(".md"):
            names.update({path, base})
    return names


def _broken_scripts(files: dict[str, Path], removed: dict[str, Path]) -> list[str]:
    """빠진 파일·모듈을 쓰는 스크립트."""
    removed_modules = {Path(p).stem for p in removed if p.startswith("scripts/") and p.endswith(".py")}
    names = _dependent_names(removed)
    broken: list[str] = []
    for path, source in sorted(files.items()):
        if not (path.startswith("scripts/") and path.endswith(".py")):
            continue
        text = source.read_text(encoding="utf-8")
        try:
            uses_removed_module = bool(_imported_modules(source) & removed_modules)
        except (SyntaxError, ValueError):
            uses_removed_module = False
        if uses_removed_module or any(name in text for name in names):
            broken.append(path)
    return broken


def _drop(files: dict[str, Path], removed: dict[str, Path], reason: str, paths, log: dict[str, list[str]]) -> None:
    for path in sorted(paths):
        if path in files:
            removed[path] = files.pop(path)
            log.setdefault(reason, []).append(path)


def _drop_broken(files: dict[str, Path], removed: dict[str, Path], log: dict[str, list[str]]) -> None:
    while True:
        broken = _broken_scripts(files, removed)
        if not broken:
            return
        _drop(files, removed, "빠진 파일이나 스크립트를 쓰는 스크립트", broken, log)


def make_lite(files: dict[str, Path]) -> LiteSkill:
    """원본 파일 목록에서 Gemini 웹 가벼운 판 파일 목록을 만든다."""
    kept = dict(files)
    removed: dict[str, Path] = {}
    log: dict[str, list[str]] = {}
    for path, source in sorted(files.items()):
        reason = _unsupported_reason(path, source)
        if reason and path != SKILL_MD:
            _drop(kept, removed, reason, [path], log)
    for tier in LITE_ALWAYS_DROP:
        _drop(kept, removed, tier.reason, [p for p in kept if tier.pattern.match(p)], log)
    _drop_broken(kept, removed, log)
    if HWPX_WRITER in removed:
        _drop(kept, removed, HWPX_WRITER_COMPANIONS.reason,
              [p for p in kept if HWPX_WRITER_COMPANIONS.pattern.match(p)], log)
        _drop_broken(kept, removed, log)
    for tier in LITE_TIERS:
        if len(kept) <= LITE_MAX_FILES:
            break
        _drop(kept, removed, tier.reason, [p for p in kept if tier.pattern.match(p)], log)
        _drop_broken(kept, removed, log)
    renamed = {(LICENSE_TXT if path == LICENSE_NAME else path): source for path, source in kept.items()}
    return LiteSkill(renamed, log, len(files))


def lite_skill_md(text: str) -> str:
    """원본 SKILL.md 의 frontmatter 는 그대로 두고, 그 바로 뒤(본문 맨 앞)에 환경 안내를 붙인다."""
    lines = text.lstrip("﻿").splitlines(keepends=True)
    end = next(i for i, line in enumerate(lines[1:], 1) if line.strip() == "---")
    return "".join([*lines[:end + 1], "\n", LITE_NOTE, *lines[end + 1:]])


def lite_errors(name: str, lite: LiteSkill) -> list[str]:
    """한도를 지키는지 본다 (못 지키면 빌드를 멈춘다)."""
    errors: list[str] = []
    if len(lite.files) > LITE_MAX_FILES:
        errors.append(f"{name}: Gemini 웹 가벼운 판이 파일 {len(lite.files)}개 (한도 {LITE_MAX_FILES}개 이하: Gemini 업로드 한도 {GEMINI_MAX_FILES}개에서 여유 1개). 줄일 단계(LITE_TIERS)를 더해야 함")
    if sum(p.stat().st_size for p in lite.files.values()) >= GEMINI_MAX_BYTES:
        errors.append(f"{name}: Gemini 웹 가벼운 판이 100MB 이상")
    return errors


def write_lite_zip(path: Path, lite: LiteSkill) -> None:
    """zip 맨 위에 SKILL.md 를 두고 (폴더 없음) 환경 안내를 붙여 쓴다."""
    note = lite_skill_md(lite.files[SKILL_MD].read_text(encoding="utf-8"))
    _write_zip(path, "", lite.files, {SKILL_MD: note.encode("utf-8")})


def lite_readme_lines(lites: dict[str, LiteSkill]) -> list[str]:
    """dist/gemini-web/README.md 에 덧붙일 줄: 스킬마다 몇 개가 남았고 무엇을 왜 뺐는지."""
    lines = ["", "## 가벼운 판에서 뺀 것 (자동 기록)", "",
             f"Gemini 웹 한도(파일 {GEMINI_MAX_FILES}개 이하)에 맞추려고 원본 스킬에서 아래를 뺐습니다. "
             "원본(claude.ai 판·플러그인)에는 모두 들어 있습니다.", ""]
    for name, lite in lites.items():
        size = sum(p.stat().st_size for p in lite.files.values()) / (1024 * 1024)
        lines.append(f"### `{name}`: 파일 {lite.original_count}개 → {len(lite.files)}개 ({size:.1f}MB)")
        if not lite.removed:
            lines.append("- 뺀 것 없음 (SKILL.md 앞에 환경 안내만 붙임)")
        for reason, paths in lite.removed.items():
            shown = ", ".join(f"`{p}`" for p in paths[:3])
            lines.append(f"- {reason}: {len(paths)}개 ({shown}{' 등' if len(paths) > 3 else ''})")
        lines.append("")
    return lines

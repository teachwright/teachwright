"""Teachwright 빌드 도구.

skills/<name>/SKILL.md 가 언급하는 `references/...`, `scripts/...` 경로를 shared/ 에서 찾아
스킬마다 복사한 뒤 다음 네 가지를 만든다.

    dist/claude-ai/<name>.zip            claude.ai 스킬 업로드용 (zip 안에 <name>/ 폴더. description은
                                         plugins/claude-ai/descriptions.json 의 200자 이하 짧은 설명)
    dist/claude-plugin/<plugin-name>/    Claude Code 플러그인 폴더 (plugins/claude/ 설정)
    dist/codex-plugin/<plugin-name>/     Codex 플러그인 폴더 (plugins/codex/ 설정)
    dist/agent-skills/<name>/            Agent Skills 표준 스킬 폴더 (.agents/skills/ 등에 복사해 쓴다)

shared/ 의 마크다운이 `다른파일.md` 처럼 backtick 으로 언급한 파일도 함께 따라간다.
스크립트가 import 하는 같은 폴더 모듈은 ast 로 읽어 따라가고, 빠진 모듈이 있으면 오류로 막는다.
스킬이 쓰지 않는 파일은 SKILL_EXCLUDES 에 적어 따라가지 않게 한다.
SKILL_PACKAGES 에 적은 저장소 패키지(예: packages/slides 슬라이드 엔진)는 실행에 필요한 항목만 스킬 안 폴더에 넣는다.

사용법:
    python tools/build.py           # 검사 후 빌드
    python tools/build.py --check   # 검사만
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import posixpath
import re
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path, PureWindowsPath

MAX_NAME_LENGTH = 64
MAX_DESCRIPTION_LENGTH = 1024
MAX_SKILL_FILES = 200  # claude.ai 스킬 zip 하나에 담을 수 있는 파일 수
WARN_SKILL_FILES = 180  # 이만큼 넘으면 빌드는 되지만 상한이 가깝다고 알린다
# 스킬 하나의 압축 전 용량 상한. Claude API 스킬 문서의 "Total upload size must be under 30 MB (uncompressed)".
# claude.ai 업로드 도움말에는 수치가 없어(2026-12-10 확인) 같은 값을 쓴다
MAX_SKILL_BYTES = 30 * 1024 * 1024
BYTES_PER_MB = 1024 * 1024
NAME_PATTERN = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
# 경로 문자는 ASCII로 제한해서 "x.md를" 같은 조사가 경로에 붙지 않게 한다
EXPLICIT_REF = re.compile(r"\b(references|scripts)/([A-Za-z0-9_\-./]*)")
BARE_MD_REF = re.compile(r"`([A-Za-z0-9_\-/]+\.md)`")
# 저장소 개발자용 실측 도구와 시험 입력도 뺀다: 호환 시험에서 AI가 교사 폴더에 시험용 문서를 만들었다 (2026-12-15)
EXCLUDED_NAMES = re.compile(
    r"^(test_.*\.py|testdata|check_worksheet_pages\.py|verify_worksheet_hwp\.ps1|convert2|.*_legacy_snapshot\.json|__pycache__|.*\.pyc|\..*|.*\.(bak|tmp)|Thumbs\.db|desktop\.ini|~\$.*)$",
    re.IGNORECASE)
ZIP_DATE_TIME = (1980, 1, 1, 0, 0, 0)
ZIP_COMPRESS_LEVEL = 6      # zlib 기본값을 적어 둔다. 파이썬·zlib 버전이 달라져도 같은 입력이면 같은 zip이 나오게 고정
MARKETPLACE_FILE = "marketplace.json"   # 저장소용 마켓플레이스 파일. 플러그인 복사에서 뺀다
CLAUDE_PLUGIN_DIR = "plugins/claude"     # Claude Code 플러그인 설정 원본 (.claude-plugin/plugin.json)
CODEX_PLUGIN_DIR = "plugins/codex"       # Codex 플러그인 설정 원본 (plugin.json, .codex-plugin/plugin.json)
STOP_HOOK = "tools/answer_stop_hook.py"   # Claude Code 플러그인의 hooks/에 넣는 Stop 훅 (바126). hooks.json은 plugins/claude/hooks/에 있다
# 플러그인 매니페스트 (저장소 안 경로). 이름과 버전이 모두 같아야 한다
PLUGIN_MANIFESTS = (
    f"{CLAUDE_PLUGIN_DIR}/.claude-plugin/plugin.json",
    f"{CODEX_PLUGIN_DIR}/plugin.json",
    f"{CODEX_PLUGIN_DIR}/.codex-plugin/plugin.json",
    "plugins/antigravity/plugin.json",        # Antigravity 플러그인 (tools/build_agents.py)
)
# dist 아래 출력 폴더 이름
OUT_CLAUDE_AI = "claude-ai"
OUT_CLAUDE_PLUGIN = "claude-plugin"
OUT_CODEX_PLUGIN = "codex-plugin"
OUT_AGENT_SKILLS = "agent-skills"
# claude.ai 스킬 업로드는 description을 200자까지만 받는다 (support.claude.com/en/articles/12512198
# "200 characters maximum". Agent Skills 표준은 1,024자). 그래서 claude.ai zip의 SKILL.md만
# 이 파일의 짧은 설명으로 바꾼다. 다른 출력물은 SKILL.md 그대로(긴 설명)
CLAUDE_AI_DESCRIPTIONS = "plugins/claude-ai/descriptions.json"
MAX_CLAUDE_AI_DESCRIPTION_LENGTH = 200
# claude.ai 업로드 도움말이 적은 frontmatter 키: name, description(필수), dependencies(선택). 그 밖의 키는 뺀다
CLAUDE_AI_KEYS = ("name", "description", "dependencies")
MAX_BMP_CODEPOINT = 0xFFFF  # 이 위 글자(이모지 등)는 UTF-16에서 2칸으로 세어질 수 있어 막는다
ZIP_FILE_ATTR = 0o644 << 16
ZIP_CREATE_SYSTEM_UNIX = 3
REPARSE_POINT = 0x400  # Windows 정션·심볼릭 링크 표시
BLOCK_SCALAR_MARKS = (">", "|")  # YAML 여러 줄 형식. 한 줄짜리만 읽으므로 거부한다
SHARED_SUBDIR = {"references": "", "scripts": "scripts"}

# 문서가 언급만 해도 따라 들어가는 파일 가운데, 그 스킬이 실제로 쓰지 않는 것을 적는다 (스킬 이름 -> 스킬 안 경로).
# 끝이 "/" 이면 폴더 전체다. 제외한 파일을 스킬 자기 문서(SKILL.md, 스킬 폴더의 문서)가 언급하면 빌드 오류,
# 여러 스킬이 함께 쓰는 shared 문서가 언급하면 경고다 (shared 문서는 스킬마다 고칠 수 없으므로).
_RECORD_ONLY = ("references/record-guide.md", "references/record-check-scripts.md", "scripts/neis_bytes.py",
                "scripts/record_lint.py", "scripts/record_memo.py", "scripts/record_overlap.py", "scripts/privacy_map.py",
                "scripts/record_check.py", "scripts/answer_record.py", "scripts/answer_record_build.py", "scripts/answer_saved.py",
                "scripts/answer_left_out.py", "scripts/answer_memo_lines.py", "scripts/answer_scene.py", "scripts/answer_revise.py",
                "scripts/answer_revise_facts.py", "scripts/answer_revise_diff.py", "scripts/answer_reading_word.py", "scripts/answer_new_words.py", "scripts/answer_askback.py",
                "scripts/record_context.py", "scripts/record_about.py", "scripts/record_joint.py",
                "scripts/record_closing.py", "scripts/answer_flow.py")  # 학생부 세 스킬만 쓴다
_EXAM_FORM_ONLY = ("scripts/fill_exam.py", "scripts/fill_exam_parse.py", "scripts/fill_exam_spec.py")  # 시험지 양식 채우기: 문항 스킬만
_RUBRIC_ONLY = ("scripts/answer_told_file.py",)  # 요청의 평가 영역 수·총점과 만든 채점기준표 견주기 (r51 바130): 수행평가만 쓴다
_NO_FILE_VALUES = ("scripts/answer_file_values.py",)  # 만든 hwpx에서 값 읽기 (r56): 학습지·학생부는 읽지 않고, 수업 PPT는 파일 200개 상한이라 answer_reading.slide_count로 센다
# 엑셀 양식 채우기(fill_xlsx)는 양식을 받는 네 스킬 모두에 넣는다 (test_skill_wiring 이 요구하는 정책)
_NO_CURRICULUM = ("references/curriculum/",)  # 성취기준 데이터를 쓰지 않는 스킬
_NO_SUBJECT_COMPETENCIES = ("references/subject-competencies.md",)  # 교과 역량 이름표: 세특·지도안만 쓴다
_UNIT_ONLY_CURRICULUM = ("references/curriculum/teaching-assessment/",)  # 과목별 교수⋅학습 및 평가 원문(4MB): 단원 설계·교과진도만 쓴다
_LESSON_ONLY_CURRICULUM = ("references/curriculum/core-ideas/", "references/curriculum/content-elements/",
                           *_UNIT_ONLY_CURRICULUM)
SKILL_EXCLUDES: dict[str, tuple[str, ...]] = {
    "activity-record": _NO_CURRICULUM + _RUBRIC_ONLY + _NO_FILE_VALUES,
    # 행특·창체만 쓰므로 교과 역량 이름표는 필요 없다. curriculum-transition.md는 교사 프로필의 학년도·교육과정 판별(2절)에 쓰므로 둔다
    "behavior-record": _NO_CURRICULUM + _NO_SUBJECT_COMPETENCIES + _RUBRIC_ONLY + _NO_FILE_VALUES,
    "subject-record": _LESSON_ONLY_CURRICULUM + _RUBRIC_ONLY + _NO_FILE_VALUES,
    "assessment-items": _RECORD_ONLY + _LESSON_ONLY_CURRICULUM + _RUBRIC_ONLY,
    "class-slides": _RECORD_ONLY + _LESSON_ONLY_CURRICULUM + _RUBRIC_ONLY + _NO_FILE_VALUES,
    "rubric": _RECORD_ONLY + _EXAM_FORM_ONLY + _LESSON_ONLY_CURRICULUM,
    "worksheet": _RECORD_ONLY + _EXAM_FORM_ONLY + _LESSON_ONLY_CURRICULUM + _RUBRIC_ONLY + _NO_FILE_VALUES,
    "lesson-plan": _RECORD_ONLY + _EXAM_FORM_ONLY + _UNIT_ONLY_CURRICULUM + _RUBRIC_ONLY,
    "unit-design": _RECORD_ONLY + _EXAM_FORM_ONLY + _RUBRIC_ONLY,
    # 교과진도평가계획: 교수⋅학습 및 평가 원문과 핵심 아이디어는 쓰고, 내용 요소는 쓰지 않는다
    "course-plan": _RECORD_ONLY + _EXAM_FORM_ONLY + ("references/curriculum/content-elements/",) + _RUBRIC_ONLY,
}

# 스킬 안에 통째로 넣는 저장소 패키지: 스킬 이름 -> ((스킬 안 폴더, 저장소 안 패키지 폴더, 넣을 항목), ...).
# 슬라이드 엔진은 실행에 필요한 것만 넣는다. examples/·test/·scripts/(글꼴 다시 고르기)·README.md는 뺀다.
# package.json은 "type": "module"을 Node에 알려야 하므로 넣는다 (없으면 Node 18이 src/*.js를 CommonJS로 읽는다)
SLIDES_RUNTIME = ("package.json", "LICENSE", "THIRD-PARTY-NOTICES.md", "bin", "src", "engine", "fonts", "docs")
FONT_LICENSE = re.compile(r"/fonts/[^/]+/LICENSE\.txt$")
SKILL_PACKAGES: dict[str, tuple[tuple[str, str, tuple[str, ...]], ...]] = {
    "class-slides": (("scripts/slides", "packages/slides", SLIDES_RUNTIME),),
}

# 빌드 두 갈래: 플러그인(Claude Code·Codex)과 agent-skills 출력에만 더 넣는 큰 그림 묶음.
# 스킬 이름 -> ((스킬 안 경로, 저장소 안 원본), ...). claude.ai zip(파일 200개·30MB 상한)에는 넣지 않는다.
# 학습지: claude.ai 에는 스킬 폴더의 핵심 묶음(d4·scenes·mascot)만, 플러그인에는 그림 전체·디자인 미리보기까지
PLUGIN_ONLY_FILES: dict[str, tuple[tuple[str, str], ...]] = {
    "worksheet": (("assets/packs/art.pack", "extras/worksheet-packs/art.pack"),
                  ("assets/packs/d4-thumbs.pack", "extras/worksheet-packs/d4-thumbs.pack")),
}


def _unquote(value: str) -> str:
    """'값' 이나 "값" 처럼 통째로 감싼 따옴표만 벗긴다 ("가" 할 때 "나" 는 그대로)."""
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"" and value[0] not in value[1:-1]:
        return value[1:-1]
    return value


def parse_frontmatter(text: str) -> dict:
    lines = text.lstrip("﻿").splitlines()  # 메모장이 붙이는 BOM 제거
    if not lines or lines[0].strip() != "---":
        return {}
    meta = {}
    for line in lines[1:]:
        if line.strip() == "---":
            return meta
        key, sep, value = line.partition(":")
        if sep:
            meta[key.strip()] = _unquote(value.strip())
    return {}


def plain_value_errors(text: str) -> list[str]:
    """따옴표 없는 값에 ': '나 ' #'이 있으면 YAML이 값을 끊어 스킬을 불러오지 못한다. 값 전체를 작은따옴표로 감싸야 한다."""
    lines = text.lstrip("﻿").splitlines()
    if not lines or lines[0].strip() != "---":
        return []
    errors = []
    for line in lines[1:]:
        if line.strip() == "---":
            break
        key, sep, value = line.partition(":")
        value = value.strip()
        if sep and value and not value.startswith(("'", '"', ">", "|")) and (": " in value or " #" in value):
            errors.append(f"{key.strip()} 값에 따옴표 없이 ': ' 또는 ' #'이 있어 YAML로 읽히지 않음. 값 전체를 작은따옴표로 감싸야 함")
        # 따옴표로 시작한 값은 같은 따옴표로 끝나야 한다. 닫은 따옴표 뒤에 글이 붙으면 YAML이 읽지 못한다
        if sep and value[:1] in ("'", '"') and (len(value) < 2 or not value.endswith(value[0])):
            errors.append(f"{key.strip()} 값이 따옴표로 시작했지만 같은 따옴표로 끝나지 않아 YAML로 읽히지 않음. 닫는 따옴표 뒤에 글이 붙지 않았는지 확인")
    return errors


def validate_frontmatter(meta: dict, folder_name: str) -> list[str]:
    errors = []
    name = meta.get("name", "")
    description = meta.get("description", "")
    if not NAME_PATTERN.match(name) or len(name) > MAX_NAME_LENGTH:
        errors.append(f"name '{name}'은 영문 소문자·숫자·하이픈 {MAX_NAME_LENGTH}자 이내여야 함")
    if name != folder_name:
        errors.append(f"name '{name}'이 폴더 이름 '{folder_name}'과 다름")
    if description.startswith(BLOCK_SCALAR_MARKS):
        return errors + ["description은 한 줄로 써야 함 (>, | 여러 줄 형식은 읽지 못함)"]
    if not description:
        errors.append("description이 비어 있음")
    elif len(description) > MAX_DESCRIPTION_LENGTH:
        errors.append(f"description이 {len(description)}자로 {MAX_DESCRIPTION_LENGTH}자를 넘음")
    if "<" in description or ">" in description:
        errors.append("description에 꺾쇠(< >)를 쓸 수 없음")
    return errors


def _short_description_errors(name: str, value: object) -> list[str]:
    if not isinstance(value, str) or not value.strip():
        return [f"{name}: claude.ai용 짧은 설명이 비어 있거나 글이 아님"]
    errors = []
    if len(value) > MAX_CLAUDE_AI_DESCRIPTION_LENGTH:
        errors.append(f"{name}: claude.ai용 짧은 설명이 {len(value)}자로 {MAX_CLAUDE_AI_DESCRIPTION_LENGTH}자를 넘음")
    if "<" in value or ">" in value or "\n" in value or "\r" in value:
        errors.append(f"{name}: claude.ai용 짧은 설명에 꺾쇠(< >)나 줄바꿈을 쓸 수 없음")
    if any(ord(char) > MAX_BMP_CODEPOINT for char in value):
        errors.append(f"{name}: claude.ai용 짧은 설명에 이모지 같은 확장 글자를 쓸 수 없음 (글자 수가 달리 세어짐)")
    return errors


def load_claude_ai_descriptions(root: Path, skill_names: list[str]) -> tuple[dict[str, str], list[str]]:
    """claude.ai용 짧은 설명 {스킬 이름: 설명}과 오류. 모든 스킬에 하나씩 있어야 한다."""
    try:
        data = json.loads((root / CLAUDE_AI_DESCRIPTIONS).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as error:  # JSONDecodeError, UnicodeDecodeError는 ValueError
        return {}, [f"{CLAUDE_AI_DESCRIPTIONS}을(를) 읽을 수 없음: {error}"]
    if not isinstance(data, dict):
        return {}, [f"{CLAUDE_AI_DESCRIPTIONS}은(는) {{스킬 이름: 설명}} 형태여야 함"]
    errors = [f"{name}: {CLAUDE_AI_DESCRIPTIONS}에 claude.ai용 짧은 설명이 없음"
              for name in skill_names if name not in data]
    errors += [f"{CLAUDE_AI_DESCRIPTIONS}: '{name}' 스킬이 없음" for name in sorted(set(data) - set(skill_names))]
    for name in skill_names:
        if name in data:
            errors += _short_description_errors(name, data[name])
    return ({name: data[name] for name in skill_names if isinstance(data.get(name), str)}, errors)


def _yaml_single_quoted(value: str) -> str:
    """YAML 작은따옴표 값. 안의 작은따옴표는 두 번 쓴다 (': '와 ' #'이 있어도 안전)."""
    return "'" + value.replace("'", "''") + "'"


def claude_ai_skill_md(text: str, short_description: str) -> str:
    """claude.ai zip에 넣을 SKILL.md: frontmatter를 허용 키만으로 다시 쓰고 description을 짧은 설명으로 바꾼다.

    본문(닫는 --- 뒤)은 한 글자도 바꾸지 않는다.
    """
    lines = text.lstrip("﻿").splitlines(keepends=True)
    end = next(i for i, line in enumerate(lines[1:], 1) if line.strip() == "---")
    meta = {**parse_frontmatter(text), "description": short_description}
    # name은 validate_frontmatter가 영문 소문자·숫자·하이픈만 허용하므로 따옴표 없이 쓴다
    head = [f"{key}: {meta[key] if key == 'name' else _yaml_single_quoted(meta[key])}\n"
            for key in CLAUDE_AI_KEYS if meta.get(key)]
    return "".join(["---\n", *head, *lines[end:]])


def _excluded(parts) -> bool:
    return any(EXCLUDED_NAMES.match(part) for part in parts)


def _is_link(path: Path) -> bool:
    """심볼릭 링크 또는 Windows 정션이면 True."""
    try:
        info = path.lstat()
    except OSError:
        return False
    return path.is_symlink() or bool(getattr(info, "st_file_attributes", 0) & REPARSE_POINT)


def _is_inside(path: Path, base: Path) -> bool:
    return path.resolve().is_relative_to(base.resolve())


def _packable(path: Path, base: Path) -> bool:
    """base 기준 상대 경로가 제외 대상이 아닌 실제(링크 아닌) 파일인가."""
    return path.is_file() and not _is_link(path) and not _excluded(path.relative_to(base).parts)


def _script_assets(source: Path, target: str) -> dict[str, Path]:
    """scripts/make_x.py 를 복사할 때 make_x_* 자료 파일(템플릿, 라이선스)도 함께 가져간다.

    같은 앞머리의 .py 모듈은 가져가지 않는다. import 하는 모듈만 따라간다 (_import_targets).
    """
    folder = target.rsplit("/", 1)[0]
    return {
        f"{folder}/{path.name}": path
        for path in sorted(source.parent.glob(f"{source.stem}_*"))
        if path.suffix != ".py" and _packable(path, source.parent)
    }


def _expand(source: Path, target: str) -> dict[str, Path]:
    if source.is_file() and source.suffix == ".py":
        return {target: source, **_script_assets(source, target)}
    if source.is_file():
        return {target: source}
    return {
        f"{target.rstrip('/')}/{path.relative_to(source).as_posix()}": path
        for path in sorted(source.rglob("*"))
        if _packable(path, source) and _is_inside(path, source)  # 정션 하위 폴더로 밖을 끌어오지 않게
    }


def _normalise_ref(rel: str) -> str | None:
    """참조 경로를 정리해 돌려준다. 위험한 경로(상위 이동, 절대 경로, 드라이브)면 None."""
    if rel.startswith("/") or ":" in rel or PureWindowsPath(rel).drive:
        return None
    if ".." in rel.split("/"):
        return None
    trimmed = rel.rstrip(".")  # 문장 끝 마침표
    if not trimmed:
        return ""
    cleaned = posixpath.normpath(trimmed)
    return "" if cleaned == "." else cleaned


def _wanted_refs(text: str) -> list[tuple[str, str, bool]]:
    """(종류, 상대 경로, 반드시 있어야 하는지) 목록."""
    explicit = [(kind, rel, True) for kind, rel in EXPLICIT_REF.findall(text)]
    bare = [("references", rel, False) for rel in BARE_MD_REF.findall(text)]
    return explicit + bare


def _is_provided(target: str, provided: frozenset[str]) -> bool:
    """target(스킬 안 경로)이 패키지로 들어오는 파일이거나 그 파일들이 든 폴더인가."""
    return target in provided or any(path.startswith(target + "/") for path in provided)


def _resolve_reference(root: Path, skill_dir: Path, kind: str, raw: str, required: bool,
                       provided: frozenset[str] = frozenset()):
    """(정리된 경로, 원본 경로, 오류 문장)을 돌려준다. provided 는 패키지로 들어오는 스킬 안 경로."""
    rel = _normalise_ref(raw)
    if rel is None:
        return None, None, f"{skill_dir.name}: '{kind}/{raw}' 경로가 안전하지 않음 (상위 폴더·절대 경로 금지)"
    if not rel or (skill_dir / kind / rel).exists() or _is_provided(f"{kind}/{rel}", provided):
        return None, None, None
    base = root / "shared" / SHARED_SUBDIR[kind]
    source = base / rel
    if not source.exists():
        return None, None, (f"{skill_dir.name}: '{kind}/{rel}' 파일이 없음" if required else None)
    if not _is_inside(source, base):
        return None, None, f"{skill_dir.name}: '{kind}/{rel}' 가 shared 폴더 밖을 가리킴"
    if _is_link(source):
        return None, None, (f"{skill_dir.name}: '{kind}/{rel}' 가 링크(심볼릭 링크/정션)라 가져올 수 없음"
                            if required else None)
    return rel, source, None


def _is_excluded(skill_name: str, target: str) -> bool:
    return any(target.startswith(rule) if rule.endswith("/") else target == rule
               for rule in SKILL_EXCLUDES.get(skill_name, ()))


def _imported_modules(path: Path) -> set[str]:
    """스크립트가 import 하는 최상위 모듈 이름 (상대 import와 표준 라이브러리 제외)."""
    names: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            names.add(node.module.split(".")[0])
    return names - set(sys.stdlib_module_names)


def _known_local_modules(root: Path) -> set[str]:
    """저장소 안 스크립트 모듈 이름 (shared/scripts 와 skills/*/scripts). 이 밖의 이름은 외부 패키지로 본다."""
    folders = [root / "shared" / "scripts", *(root / "skills").glob("*/scripts")]
    return {path.stem for folder in folders for path in folder.glob("*.py") if _packable(path, folder)}


def _import_targets(root: Path, skill_dir: Path, script: Path) -> dict[str, Path]:
    """스크립트가 import 하는 shared 모듈 중 스킬 폴더에 없는 것: {스킬 안 경로: 원본}."""
    wanted: dict[str, Path] = {}
    shared = root / "shared" / "scripts"
    for module in sorted(_imported_modules(script)):
        source = shared / f"{module}.py"
        if (skill_dir / "scripts" / f"{module}.py").exists() or not _packable(source, shared):
            continue
        wanted[f"scripts/{module}.py"] = source
    return wanted


def collect_dependencies(root: Path, skill_dir: Path,
                         provided: frozenset[str] = frozenset()) -> tuple[dict[str, Path], list[str]]:
    """스킬이 필요로 하는 shared 파일을 {스킬 안 경로: 원본 경로}로 돌려준다.

    provided 는 패키지(SKILL_PACKAGES)로 들어오는 스킬 안 경로다. 문서가 언급해도 shared 에서 찾지 않는다.
    """
    deps: dict[str, Path] = {}
    errors: list[str] = []
    # SKILL.md 뿐 아니라 스킬 폴더의 references/*.md 등이 언급한 shared 파일도 따라간다
    pending = [skill_dir / "SKILL.md", *_skill_files(skill_dir).values()]
    scanned: set[Path] = set()

    def add(targets: dict[str, Path]) -> None:
        for target, path in targets.items():
            if target not in deps and not _is_excluded(skill_dir.name, target):
                deps[target] = path
                pending.append(path)

    while pending:
        document = pending.pop()
        if document in scanned or document.suffix not in (".md", ".py"):
            continue
        scanned.add(document)

        if document.suffix == ".py":
            try:
                imported = _import_targets(root, skill_dir, document)
            except (SyntaxError, ValueError) as error:  # UnicodeDecodeError는 ValueError
                errors.append(f"{skill_dir.name}: '{document.name}'을(를) 읽을 수 없음 ({type(error).__name__}: {error})")
                continue
            for target, source in imported.items():
                add(_expand(source, target))
            continue

        for kind, raw, required in _wanted_refs(document.read_text(encoding="utf-8")):
            rel, source, error = _resolve_reference(root, skill_dir, kind, raw, required, provided)
            if error:
                errors.append(error)
            if source is not None:
                add(_expand(source, f"{kind}/{rel}"))

    return deps, sorted(set(errors))


def _mentions(text: str, target: str) -> bool:
    """문서 글이 target(스킬 안 경로)을 언급하는가: 전체 경로, 또는 backtick 으로 감싼 짧은 이름."""
    if target.endswith("/"):
        return target in text
    if re.search(re.escape(target) + r"(?![A-Za-z0-9_])", text):
        return True
    short = target.split("/", 1)[1] if target.startswith("references/") else target.rsplit("/", 1)[-1]
    return f"`{short}`" in text


def exclusion_findings(root: Path, name: str, files: dict[str, Path]) -> tuple[list[str], list[str]]:
    """제외한 파일을 남은 문서가 언급하는지 본다. (오류, 경고).

    스킬 자기 문서(SKILL.md, 스킬 폴더의 문서)의 언급은 오류, shared 문서의 언급은 경고다.
    성취기준 데이터 폴더 안의 문서는 보지 않는다.
    """
    skill_dir = root / "skills" / name
    errors: list[str] = []
    warnings: list[str] = []
    for path_in_skill, source in sorted(files.items()):
        if not path_in_skill.endswith(".md") or path_in_skill.startswith("references/curriculum/"):
            continue
        text = source.read_text(encoding="utf-8")
        own = _is_inside(source, skill_dir)
        for target in SKILL_EXCLUDES.get(name, ()):
            if _mentions(text, target):
                message = f"{name}: '{path_in_skill}'이(가) 이 스킬에 넣지 않는 '{target}'을(를) 언급함"
                (errors if own else warnings).append(message)
    return errors, warnings


def _check_imports(root: Path, name: str, files: dict[str, Path]) -> list[str]:
    """스킬 안 스크립트가 import 하는 저장소 모듈이 zip에 다 들어 있는가."""
    local = _known_local_modules(root)
    errors: list[str] = []
    for path_in_skill, source in sorted(files.items()):
        if not (path_in_skill.startswith("scripts/") and path_in_skill.endswith(".py")):
            continue
        try:
            missing = sorted(m for m in _imported_modules(source) & local if f"scripts/{m}.py" not in files)
        except (SyntaxError, ValueError):
            continue  # 읽지 못하는 스크립트는 collect_dependencies 가 이미 알렸다
        errors += [f"{name}: '{path_in_skill}'이(가) import 하는 모듈 '{m}'이(가) 스킬에 없음" for m in missing]
    return errors


def _skill_files(skill_dir: Path) -> dict[str, Path]:
    return {
        path.relative_to(skill_dir).as_posix(): path
        for path in sorted(skill_dir.rglob("*"))
        if _packable(path, skill_dir) and _is_inside(path, skill_dir)  # 정션 하위 폴더로 밖을 끌어오지 않게
    }


def package_files(root: Path, name: str) -> tuple[dict[str, Path], list[str]]:
    """SKILL_PACKAGES 에 적은 패키지 파일을 {스킬 안 경로: 원본}으로 돌려준다. 빠진 항목은 오류."""
    files: dict[str, Path] = {}
    errors: list[str] = []
    for target, package, items in SKILL_PACKAGES.get(name, ()):
        base = root / package
        for item in items:
            source = base / item
            if not source.exists() or _is_link(source) or not _is_inside(source, base):
                errors.append(f"{name}: 패키지 '{package}/{item}'이(가) 없거나 링크라 넣을 수 없음")
                continue
            files.update(_expand(source, f"{target}/{item}") if source.is_dir() else {f"{target}/{item}": source})
    return _without_same_license(root, _merged_font_licenses(files)), errors


def _merged_font_licenses(files: dict[str, Path]) -> dict[str, Path]:
    """글꼴마다 든 라이선스 전문 대신 모두 모은 fonts/LICENSES.txt 하나를 넣는다 (파일 200개 상한).
    모은 파일이 전문과 같은지는 test_slides_package.py가 본다."""
    if not any(path.endswith("/fonts/LICENSES.txt") for path in files):
        return files
    return {path: source for path, source in files.items() if not FONT_LICENSE.search(path)}


def _without_same_license(root: Path, files: dict[str, Path]) -> dict[str, Path]:
    """저장소 LICENSE와 글자까지 같은 패키지의 LICENSE는 빼고 넣는다. 스킬마다 든 LICENSE가 같은 글이다 (파일 200개 상한)."""
    own = root / "LICENSE"
    if not own.is_file():
        return files
    return {path: source for path, source in files.items() if not (path.endswith("/LICENSE") and source.read_bytes() == own.read_bytes())}


def plugin_only_files(root: Path, name: str) -> tuple[dict[str, Path], list[str]]:
    """PLUGIN_ONLY_FILES 에 적은 파일을 {스킬 안 경로: 원본}으로 돌려준다. 없거나 링크면 오류."""
    files: dict[str, Path] = {}
    errors: list[str] = []
    for target, relative in PLUGIN_ONLY_FILES.get(name, ()):
        source = root / relative
        if not source.is_file() or _is_link(source) or not _is_inside(source, root):
            errors.append(f"{name}: 플러그인용 파일 '{relative}'이(가) 없거나 링크라 넣을 수 없음")
            continue
        files[target] = source
    return files, errors


def nested_zip_errors(name: str, targets) -> list[str]:
    """스킬 안의 .zip 파일. claude.ai 는 이런 스킬 zip 을 "zip cannot contain zip files"로 거절한다. 묶음은 .pack 으로 싣는다."""
    return [f"{name}: '{target}'은(는) 스킬 zip 안에 넣을 수 없음 (claude.ai 업로드 거부, 확장자를 .pack 으로)"
            for target in targets if target.lower().endswith(".zip")]


def skill_bytes(files: dict[str, Path]) -> int:
    """스킬 파일들의 압축 전 용량 합."""
    return sum(path.stat().st_size for path in files.values())


NOTICE_FILE = "NOTICE.md"
NOTICE_HEADER = "\n\n---\n\n아래는 저장소 NOTICE.md 전문입니다 (빌드할 때 LICENSE 끝에 붙였습니다).\n\n"


def license_with_notice(license_text: str, notice_text: str | None) -> str:
    """LICENSE 끝에 NOTICE.md 전문을 붙인 글. NOTICE 가 없으면 LICENSE 그대로.

    LICENSE 가 "NOTICE.md를 보세요"라고 하는데, NOTICE.md 를 따로 넣으면 스킬 파일이 하나 늘어
    claude.ai 업로드 상한(200개)에 걸리는 스킬이 있다. 그래서 파일을 늘리지 않고 한 파일에 담는다.
    """
    if not notice_text:
        return license_text
    return license_text.rstrip("\n") + NOTICE_HEADER + notice_text.rstrip("\n") + "\n"


def _license_file(root: Path) -> dict[str, Path]:
    """저장소 LICENSE(+NOTICE.md 전문)를 스킬마다 함께 넣는다 (zip 하나만 받아 가도 라이선스가 따라가게)."""
    license_path = root / "LICENSE"
    if not _packable(license_path, root):
        return {}
    notice_path = root / NOTICE_FILE
    if not _packable(notice_path, root):
        return {"LICENSE": license_path}
    text = license_with_notice(license_path.read_text(encoding="utf-8"), notice_path.read_text(encoding="utf-8"))
    data = text.encode("utf-8")
    combined = Path(tempfile.gettempdir()) / "teachwright-build" / hashlib.sha256(data).hexdigest()[:16] / "LICENSE"
    if not combined.is_file() or combined.read_bytes() != data:
        combined.parent.mkdir(parents=True, exist_ok=True)
        combined.write_bytes(data)
    return {"LICENSE": combined}


def check(root: Path) -> tuple[dict[str, dict[str, Path]], list[str]]:
    """모든 스킬을 검사하고 {스킬 이름: {스킬 안 경로: 원본}}을 돌려준다."""
    manifests: dict[str, dict[str, Path]] = {}
    errors: list[str] = []
    for skill_md in sorted((root / "skills").glob("*/SKILL.md")):
        skill_dir = skill_md.parent
        skill_text = skill_md.read_text(encoding="utf-8")
        meta = parse_frontmatter(skill_text)
        errors += [f"{skill_dir.name}: {e}" for e in validate_frontmatter(meta, skill_dir.name)]
        errors += [f"{skill_dir.name}: {e}" for e in plain_value_errors(skill_text)]
        packaged, package_errors = package_files(root, skill_dir.name)
        deps, dep_errors = collect_dependencies(root, skill_dir, frozenset(packaged))
        extra, extra_errors = plugin_only_files(root, skill_dir.name)
        errors += package_errors + dep_errors + extra_errors
        manifests[skill_dir.name] = {**deps, **_skill_files(skill_dir), **packaged, **_license_file(root)}
        errors += [f"{skill_dir.name}: 플러그인용 파일 '{target}'이(가) 스킬 파일과 겹침"
                   for target in extra if target in manifests[skill_dir.name]]
        errors += exclusion_findings(root, skill_dir.name, manifests[skill_dir.name])[0]
        errors += _check_imports(root, skill_dir.name, manifests[skill_dir.name])
        # claude.ai 업로드는 한글·괄호·+ 가 든 경로를 "invalid characters"로 거부한다
        errors += [f"{skill_dir.name}: '{target}' 경로는 ASCII 글자만 써야 함 (claude.ai 업로드 거부)"
                   for target in manifests[skill_dir.name] if not target.isascii()]
        errors += nested_zip_errors(skill_dir.name, [*manifests[skill_dir.name], *(t for t, _ in PLUGIN_ONLY_FILES.get(skill_dir.name, ()))])
        if len(manifests[skill_dir.name]) > MAX_SKILL_FILES:
            errors.append(f"{skill_dir.name}: 파일 {len(manifests[skill_dir.name])}개 "
                          f"(claude.ai 업로드는 {MAX_SKILL_FILES}개까지)")
        size = skill_bytes(manifests[skill_dir.name])
        if size >= MAX_SKILL_BYTES:
            errors.append(f"{skill_dir.name}: 압축 전 {size / BYTES_PER_MB:.1f}MB "
                          f"(스킬 업로드는 {MAX_SKILL_BYTES // BYTES_PER_MB}MB 미만)")
    errors += load_claude_ai_descriptions(root, list(manifests))[1]
    return manifests, errors + _check_plugin_meta(root)


def _read_manifest(root: Path, relative: str) -> tuple[dict | None, str | None]:
    try:
        meta = json.loads((root / relative).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as error:  # JSONDecodeError, UnicodeDecodeError는 ValueError
        return None, f"{relative}을(를) 읽을 수 없음: {error}"
    if not isinstance(meta, dict) or not NAME_PATTERN.match(str(meta.get("name", ""))):
        return None, f"{relative}의 name이 없거나 형식이 잘못됨"
    return meta, None


def _check_plugin_meta(root: Path) -> list[str]:
    """Claude·Codex 플러그인 매니페스트를 읽고 이름·버전이 서로 같은지 본다."""
    errors: list[str] = []
    metas: dict[str, dict] = {}
    for relative in PLUGIN_MANIFESTS:
        meta, error = _read_manifest(root, relative)
        if error:
            errors.append(error)
        else:
            metas[relative] = meta
    for key in ("name", "version"):
        values = {relative: meta.get(key) for relative, meta in metas.items()}
        if len(set(map(str, values.values()))) > 1:
            listed = ", ".join(f"{relative}={value}" for relative, value in values.items())
            errors.append(f"플러그인 매니페스트의 {key}이(가) 서로 다름: {listed}")
    return errors


def _checked_target(base: Path, relative: str) -> Path:
    """base 밖으로 나가는 경로면 오류."""
    destination = base / relative
    if posixpath.normpath(relative) != relative or not _is_inside(destination, base):
        raise ValueError(f"출력 경로가 허용 범위를 벗어남: {relative}")
    return destination


def _write_zip(zip_path: Path, name: str, files: dict[str, Path],
               replaced: dict[str, bytes] | None = None) -> None:
    """같은 입력이면 같은 바이트가 나오도록 시간·권한·순서를 고정해서 쓴다.

    replaced 에 적은 스킬 안 경로는 원본 대신 그 내용을 넣는다 (claude.ai용 SKILL.md).
    """
    replaced = replaced or {}
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED, compresslevel=ZIP_COMPRESS_LEVEL) as archive:
        for path_in_skill in sorted(files):
            entry = f"{name}/{path_in_skill}" if name else path_in_skill   # name 이 비면 폴더 없이 zip 맨 위에 둔다 (Gemini 웹)
            _checked_target(zip_path.parent, entry)
            info = zipfile.ZipInfo(entry, ZIP_DATE_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = ZIP_FILE_ATTR
            info.create_system = ZIP_CREATE_SYSTEM_UNIX
            data = replaced.get(path_in_skill)
            if data is None:
                data = files[path_in_skill].read_bytes()
            archive.writestr(info, data, compresslevel=ZIP_COMPRESS_LEVEL)


def _copy_files(base: Path, files: dict[str, Path]) -> None:
    for relative, source in files.items():
        destination = _checked_target(base, relative)
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)


def _plugin_shell(root: Path, config_dir: str, plugin_dir: Path) -> None:
    """플러그인 설정 폴더(marketplace.json 제외)와 LICENSE 를 플러그인 폴더에 놓는다."""
    # marketplace.json은 저장소에서 마켓플레이스로 쓰는 파일이라 플러그인 안에는 넣지 않는다
    shutil.copytree(root / config_dir, plugin_dir, ignore=shutil.ignore_patterns(MARKETPLACE_FILE))
    _copy_files(plugin_dir, _license_file(root))


def _write_outputs(root: Path, manifests: dict[str, dict[str, Path]], target: Path) -> None:
    plugin_name = json.loads((root / PLUGIN_MANIFESTS[0]).read_text(encoding="utf-8-sig"))["name"]
    zip_dir = target / OUT_CLAUDE_AI
    zip_dir.mkdir(parents=True)
    plugin_dirs = [target / OUT_CLAUDE_PLUGIN / plugin_name, target / OUT_CODEX_PLUGIN / plugin_name]
    _plugin_shell(root, CLAUDE_PLUGIN_DIR, plugin_dirs[0])
    if (root / CLAUDE_PLUGIN_DIR / "hooks" / "hooks.json").is_file():          # 최종 답변이 완성본과 다르면 한 번 되돌리는 훅 (바126). hooks.json이 있으면 훅 파일도 반드시 넣는다
        shutil.copy2(root / STOP_HOOK, plugin_dirs[0] / "hooks" / Path(STOP_HOOK).name)
    _plugin_shell(root, CODEX_PLUGIN_DIR, plugin_dirs[1])
    short_descriptions, errors = load_claude_ai_descriptions(root, list(manifests))
    if errors:  # check()가 이미 막지만, 짧은 설명 없이 긴 설명 zip이 나가지 않게 한 번 더 막는다
        raise ValueError("; ".join(errors))
    for name, files in manifests.items():
        skill_md = claude_ai_skill_md(files["SKILL.md"].read_text(encoding="utf-8"), short_descriptions[name])
        _write_zip(zip_dir / f"{name}.zip", name, files, {"SKILL.md": skill_md.encode("utf-8")})
        full = {**files, **plugin_only_files(root, name)[0]}      # claude.ai zip 밖의 출력에는 큰 그림 묶음까지
        _copy_files(target / OUT_AGENT_SKILLS / name, full)
        for plugin_dir in plugin_dirs:
            _copy_files(plugin_dir / "skills" / name, full)
    import build_agents  # 순환 import 를 피하려고 여기서 읽는다 (Gemini·Antigravity·ChatGPT 출력)
    build_agents.write_agent_outputs(root, manifests, target, plugin_name)


def output_errors(dist: Path, manifests: dict[str, dict[str, Path]], plugin_name: str,
                  root: Path | None = None) -> list[str]:
    """만든 출력물에 스킬마다 모든 파일이 들어갔는지, 플러그인 매니페스트가 있는지 본다.

    root 를 주면 플러그인·agent-skills 출력에 플러그인용 파일(PLUGIN_ONLY_FILES)이 들어갔는지도 본다.
    """
    errors: list[str] = []
    expected_manifests = {
        dist / OUT_CLAUDE_PLUGIN / plugin_name: (".claude-plugin/plugin.json", *(("hooks/hooks.json", f"hooks/{Path(STOP_HOOK).name}") if root and (root / CLAUDE_PLUGIN_DIR / "hooks").is_dir() else ())),
        dist / OUT_CODEX_PLUGIN / plugin_name: ("plugin.json", ".codex-plugin/plugin.json"),
    }
    for plugin_dir, wanted in expected_manifests.items():
        errors += [f"{plugin_dir.relative_to(dist).as_posix()}: '{w}' 없음"
                   for w in wanted if not (plugin_dir / w).is_file()]
        if (plugin_dir / MARKETPLACE_FILE).exists() or (plugin_dir / ".claude-plugin" / MARKETPLACE_FILE).exists():
            errors.append(f"{plugin_dir.relative_to(dist).as_posix()}: 플러그인 안에 {MARKETPLACE_FILE}이(가) 들어감")
    skill_bases = [dist / OUT_AGENT_SKILLS] + [plugin_dir / "skills" for plugin_dir in expected_manifests]
    for name, files in manifests.items():
        if not (dist / OUT_CLAUDE_AI / f"{name}.zip").is_file():
            errors.append(f"{OUT_CLAUDE_AI}/{name}.zip 없음")
        for base in skill_bases:
            wanted_files = {**files, **(plugin_only_files(root, name)[0] if root else {})}
            missing = sorted(relative for relative in wanted_files if not (base / name / relative).is_file())
            if missing:
                errors.append(f"{(base / name).relative_to(dist).as_posix()}: 파일 {len(missing)}개 빠짐 ({missing[0]} 등)")
    return errors


def _refuse_links(*paths: Path) -> None:
    for path in paths:
        if _is_link(path):
            raise RuntimeError(f"'{path.name}' 이(가) 링크(심볼릭 링크/정션)라 빌드를 중단함: {path}")


def _swap_dist(dist: Path, staging: Path) -> None:
    """dist 를 staging 으로 교체한다. 실패하면 이전 dist 를 되돌린다."""
    old = dist.with_name(dist.name + ".old")
    _refuse_links(dist, staging, old)
    if old.exists():
        shutil.rmtree(old)
    had_previous = dist.exists()
    if had_previous:
        dist.rename(old)
    try:
        staging.rename(dist)
    except OSError:
        if had_previous:
            old.rename(dist)
        raise
    shutil.rmtree(old, ignore_errors=True)


def build(root: Path) -> list[str]:
    manifests, errors = check(root)
    if errors:
        return errors
    # 임시 폴더에 다 만든 뒤에만 기존 dist와 바꾼다 (중간에 실패해도 이전 결과가 남게)
    dist, staging = root / "dist", root / "dist.tmp"
    _refuse_links(dist, staging)
    if staging.exists():
        shutil.rmtree(staging)
    _write_outputs(root, manifests, staging)
    plugin_name = json.loads((root / PLUGIN_MANIFESTS[0]).read_text(encoding="utf-8-sig"))["name"]
    import build_agents
    problems = output_errors(staging, manifests, plugin_name, root) + build_agents.agent_output_errors(staging, manifests, plugin_name)
    if problems:
        return problems  # 이전 dist 는 그대로 둔다 (staging 은 다음 빌드가 지운다)
    _swap_dist(dist, staging)
    return []


def file_count_line(count: int) -> str:
    """빌드 결과의 파일 수 줄. 상한에 가까우면 미리 알린다."""
    if count > WARN_SKILL_FILES:
        return f"파일 {count}개 (경고: claude.ai 상한 {MAX_SKILL_FILES}개에 가까움)"
    return f"파일 {count}개"


def main(argv: list[str] | None = None, root: Path | None = None) -> int:
    parser = argparse.ArgumentParser(description="Teachwright 빌드")
    parser.add_argument("--check", action="store_true", help="검사만 하고 빌드하지 않음")
    args = parser.parse_args(argv)
    root = root or Path(__file__).resolve().parent.parent
    for stream in (sys.stdout, sys.stderr):  # 한국어가 아닌 콘솔에서도 깨지지 않게
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8")

    try:
        manifests, errors = check(root)
        if not errors and not args.check:
            errors = build(root)
    except (OSError, ValueError, RuntimeError) as error:  # UnicodeDecodeError는 ValueError
        sys.stderr.write(f"빌드 실패: {type(error).__name__}: {error}\n")
        return 1

    if errors:
        sys.stdout.write("오류:\n" + "\n".join(f"  - {e}" for e in errors) + "\n")
        return 1
    warnings = sorted({w for name, files in manifests.items() for w in exclusion_findings(root, name, files)[1]})
    if warnings:
        lines = [f"  - {w}" for w in warnings]
        sys.stdout.write("\n".join(["경고 (shared 문서가 이 스킬에 없는 파일을 언급함):", *lines]) + "\n")
    for name, files in manifests.items():
        sys.stdout.write(f"  {name}: {file_count_line(len(files))}, 압축 전 {skill_bytes(files) / BYTES_PER_MB:.1f}MB\n")
        extra = plugin_only_files(root, name)[0]
        if extra:
            total = skill_bytes(files) + skill_bytes(extra)
            sys.stdout.write(f"    플러그인·agent-skills 출력에는 파일 {len(extra)}개 더: 모두 {len(files) + len(extra)}개, "
                             f"압축 전 {total / BYTES_PER_MB:.1f}MB\n")
    sys.stdout.write(f"완료: 스킬 {len(manifests)}개\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

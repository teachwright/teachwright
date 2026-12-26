"""Gemini CLI·Antigravity·ChatGPT 용 출력물 (tools/build.py 가 _write_outputs 끝에서 부른다).

    dist/gemini-web/<스킬>.zip      Gemini 웹 앱(스킬 업로드)용 가벼운 스킬 zip(tools/gemini_lite.py) + 안내 README.md   (plugins/gemini-web/README.md)
    dist/antigravity/<이름>/        Antigravity 플러그인: plugin.json + mcp_config.json + skills/   (plugins/antigravity/ 설정)
    dist/antigravity/project/       프로젝트용: .agents/skills/ + .agents/mcp_config.json
    dist/chatgpt/<이름>-plugin.zip  Codex 플러그인 폴더 + 이식형 mcp.json (plugins/chatgpt/mcp.json). 플러그인 전용 큰 그림 묶음은 뺀다
    dist/chatgpt/README.md          안내 + 뺀 파일 목록   (plugins/chatgpt/README.md)

조사 근거와 확인 필요 항목은 docs/research/agent-packaging.md.
"""

from __future__ import annotations

import shutil
import zipfile
from pathlib import Path

from build import PLUGIN_ONLY_FILES, _checked_target, _copy_files, _license_file, _write_zip
from gemini_lite import GEMINI_MAX_FILES, GEMINI_UNSUPPORTED_SUFFIXES, LITE_NOTE_MARK, lite_errors, lite_readme_lines, make_lite, write_lite_zip

GEMINI_WEB_GUIDE = "plugins/gemini-web/README.md"
ANTIGRAVITY_PLUGIN_DIR = "plugins/antigravity"
CHATGPT_PLUGIN_DIR = "plugins/chatgpt"
OUT_GEMINI_WEB = "gemini-web"
OUT_ANTIGRAVITY = "antigravity"
OUT_CHATGPT = "chatgpt"
ANTIGRAVITY_PROJECT_DIR = "project"      # dist/antigravity/project/.agents/...
ANTIGRAVITY_MCP_FILE = "mcp_config.json"
CHATGPT_MCP_FILE = "mcp.json"
CHATGPT_ZIP_SUFFIX = "-plugin.zip"
# 플러그인 전용 묶음 말고도 더 빼는 파일 (zip 을 30MB 아래로 줄이려고. 학습지 장면 쪽 배경 묶음 9.6MB:
# 없으면 변환 도구가 "그림 묶음이 없어 건너뛴다"고 알리고 꾸밈 없이 만든다, skills/worksheet/references/frames.md)
CHATGPT_EXTRA_EXCLUDES = ("skills/worksheet/assets/packs/scenes.pack",)


def _shell(root: Path, config_dir: str, destination: Path) -> None:
    """설정 폴더를 통째로 복사하고 LICENSE 를 더한다."""
    shutil.copytree(root / config_dir, destination)
    _copy_files(destination, _license_file(root))


def _walk(base: Path) -> dict[str, Path]:
    return {path.relative_to(base).as_posix(): path for path in sorted(base.rglob("*")) if path.is_file()}


def _write_gemini_web(root: Path, manifests: dict[str, dict[str, Path]], target: Path) -> None:
    """스킬마다 가벼운 판 zip 을 만든다 (tools/gemini_lite.py). 한도를 못 지키면 오류."""
    out = target / OUT_GEMINI_WEB
    out.mkdir(parents=True)
    lites = {name: make_lite(files) for name, files in manifests.items()}
    errors = [e for name, lite in lites.items() for e in lite_errors(name, lite)]
    if errors:
        raise ValueError("; ".join(errors))
    for name, lite in lites.items():
        write_lite_zip(out / f"{name}.zip", lite)
    guide = (root / GEMINI_WEB_GUIDE).read_text(encoding="utf-8")
    (out / "README.md").write_text(guide.rstrip("\n") + "\n" + "\n".join(lite_readme_lines(lites)) + "\n", encoding="utf-8")


def chatgpt_excluded(plugin_name: str) -> set[str]:
    """ChatGPT zip 에서 뺄 플러그인 전용 큰 그림 묶음 (zip 안 경로, 플러그인 폴더 기준). claude.ai 판과 같은 스킬 파일만 남긴다."""
    plugin_only = {f"skills/{name}/{target}" for name, items in PLUGIN_ONLY_FILES.items() for target, _ in items}
    return plugin_only | set(CHATGPT_EXTRA_EXCLUDES)


def _chatgpt_readme(root: Path, plugin_name: str) -> str:
    guide_path = root / CHATGPT_PLUGIN_DIR / "README.md"
    guide = guide_path.read_text(encoding="utf-8") if guide_path.is_file() else "# ChatGPT 플러그인 zip\n"
    lines = ["", "## 이 zip 에서 뺀 파일 (자동 기록)", ""]
    lines += [f"- `{path}`" for path in sorted(chatgpt_excluded(plugin_name))]
    return guide.rstrip("\n") + "\n" + "\n".join(lines) + "\n"


def write_agent_outputs(root: Path, manifests: dict[str, dict[str, Path]], target: Path, plugin_name: str) -> None:
    antigravity = target / OUT_ANTIGRAVITY / plugin_name
    project = target / OUT_ANTIGRAVITY / ANTIGRAVITY_PROJECT_DIR / ".agents"
    _write_gemini_web(root, manifests, target)
    _shell(root, ANTIGRAVITY_PLUGIN_DIR, antigravity)
    project.mkdir(parents=True)
    shutil.copy2(root / ANTIGRAVITY_PLUGIN_DIR / ANTIGRAVITY_MCP_FILE, project / ANTIGRAVITY_MCP_FILE)
    for name, files in manifests.items():
        _copy_files(antigravity / "skills" / name, files)
        _copy_files(project / "skills" / name, files)
    # ChatGPT: 방금 만든 Codex 플러그인 폴더에 이식형 mcp.json 을 얹어 zip 한 벌로 묶는다
    codex_dir = target / "codex-plugin" / plugin_name
    skipped = chatgpt_excluded(plugin_name)
    zip_files = {path: source for path, source in _walk(codex_dir).items() if path not in skipped}
    zip_files[CHATGPT_MCP_FILE] = root / CHATGPT_PLUGIN_DIR / CHATGPT_MCP_FILE
    chatgpt_dir = target / OUT_CHATGPT
    chatgpt_dir.mkdir(parents=True)
    _checked_target(chatgpt_dir, f"{plugin_name}{CHATGPT_ZIP_SUFFIX}")
    _write_zip(chatgpt_dir / f"{plugin_name}{CHATGPT_ZIP_SUFFIX}", plugin_name, zip_files)
    (chatgpt_dir / "README.md").write_text(_chatgpt_readme(root, plugin_name), encoding="utf-8")


def _gemini_zip_errors(out: Path, manifests: dict[str, dict[str, Path]]) -> list[str]:
    """만든 Gemini zip 이 한도 안이고 SKILL.md 가 맨 위에 있으며 환경 안내가 붙었는지 본다."""
    errors: list[str] = []
    for name in manifests:
        path = out / f"{name}.zip"
        if not path.is_file():
            continue
        with zipfile.ZipFile(path) as archive:
            names = archive.namelist()
            skill = archive.read("SKILL.md").decode("utf-8") if "SKILL.md" in names else ""
        if len(names) > GEMINI_MAX_FILES - 1:
            errors.append(f"{OUT_GEMINI_WEB}/{name}.zip: 파일 {len(names)}개 (100개 미만이어야 함)")
        if not skill.startswith("---"):
            errors.append(f"{OUT_GEMINI_WEB}/{name}.zip: 맨 위에 SKILL.md 가 없음")
        elif LITE_NOTE_MARK not in skill:
            errors.append(f"{OUT_GEMINI_WEB}/{name}.zip: SKILL.md 에 환경 안내가 없음")
        errors += [f"{OUT_GEMINI_WEB}/{name}.zip: 올릴 수 없는 형식 {n}" for n in names
                   if n.lower().endswith(GEMINI_UNSUPPORTED_SUFFIXES)]
    return errors


def agent_output_errors(dist: Path, manifests: dict[str, dict[str, Path]], plugin_name: str) -> list[str]:
    """만든 Gemini·Antigravity·ChatGPT 출력물에 필수 파일과 스킬 파일이 다 있는지 본다."""
    errors: list[str] = []
    antigravity = dist / OUT_ANTIGRAVITY / plugin_name
    project = dist / OUT_ANTIGRAVITY / ANTIGRAVITY_PROJECT_DIR / ".agents"
    required = {
        antigravity: ("plugin.json", ANTIGRAVITY_MCP_FILE),
        project: (ANTIGRAVITY_MCP_FILE,),
    }
    for base, wanted in required.items():
        errors += [f"{base.relative_to(dist).as_posix()}: '{w}' 없음" for w in wanted if not (base / w).is_file()]
    if not (dist / OUT_CHATGPT / f"{plugin_name}{CHATGPT_ZIP_SUFFIX}").is_file():
        errors.append(f"{OUT_CHATGPT}/{plugin_name}{CHATGPT_ZIP_SUFFIX} 없음")
    if not (dist / OUT_GEMINI_WEB / "README.md").is_file():
        errors.append(f"{OUT_GEMINI_WEB}/README.md 없음")
    errors += [f"{OUT_GEMINI_WEB}/{name}.zip 없음" for name in manifests
               if not (dist / OUT_GEMINI_WEB / f"{name}.zip").is_file()]
    errors += _gemini_zip_errors(dist / OUT_GEMINI_WEB, manifests)
    for name, files in manifests.items():
        for skills in (antigravity / "skills", project / "skills"):
            missing = sorted(relative for relative in files if not (skills / name / relative).is_file())
            if missing:
                errors.append(f"{(skills / name).relative_to(dist).as_posix()}: 파일 {len(missing)}개 빠짐 ({missing[0]} 등)")
    return errors

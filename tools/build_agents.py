"""Gemini CLI·Antigravity·ChatGPT 용 출력물 (tools/build.py 가 _write_outputs 끝에서 부른다).

    dist/gemini-web/<스킬>.zip      Gemini 웹 앱(스킬 업로드)용 스킬 zip + 안내 README.md   (plugins/gemini-web/README.md)
    dist/antigravity/<이름>/        Antigravity 플러그인: plugin.json + mcp_config.json + skills/   (plugins/antigravity/ 설정)
    dist/antigravity/project/       프로젝트용: .agents/skills/ + .agents/mcp_config.json
    dist/chatgpt/<이름>-plugin.zip  Codex 플러그인 폴더 + 이식형 mcp.json (plugins/chatgpt/mcp.json)

조사 근거와 확인 필요 항목은 docs/research/agent-packaging.md.
"""

from __future__ import annotations

import shutil
from pathlib import Path

from build import _checked_target, _copy_files, _license_file, _write_zip

GEMINI_WEB_GUIDE = "plugins/gemini-web/README.md"
# Gemini 웹 앱 스킬 업로드 한도 (support.google.com/gemini/answer/18977944): 100MB, 파일 100개, SKILL.md 10MB.
# 압축 파일(.hwpx 도 zip 이다)·구형 Office·오디오·비디오·일부 코드(.ts .tsx .sql)는 올릴 수 없다.
GEMINI_MAX_FILES = 100
GEMINI_MAX_BYTES = 100 * 1024 * 1024
GEMINI_UNSUPPORTED_SUFFIXES = (".hwpx", ".zip", ".ps1", ".woff", ".woff2", ".ts", ".tsx", ".sql",
                               ".doc", ".xls", ".ppt", ".mp3", ".mp4", ".wav")
ANTIGRAVITY_PLUGIN_DIR = "plugins/antigravity"
CHATGPT_PLUGIN_DIR = "plugins/chatgpt"
OUT_GEMINI_WEB = "gemini-web"
OUT_ANTIGRAVITY = "antigravity"
OUT_CHATGPT = "chatgpt"
ANTIGRAVITY_PROJECT_DIR = "project"      # dist/antigravity/project/.agents/...
ANTIGRAVITY_MCP_FILE = "mcp_config.json"
CHATGPT_MCP_FILE = "mcp.json"
CHATGPT_ZIP_SUFFIX = "-plugin.zip"


def _shell(root: Path, config_dir: str, destination: Path) -> None:
    """설정 폴더를 통째로 복사하고 LICENSE 를 더한다."""
    shutil.copytree(root / config_dir, destination)
    _copy_files(destination, _license_file(root))


def _walk(base: Path) -> dict[str, Path]:
    return {path.relative_to(base).as_posix(): path for path in sorted(base.rglob("*")) if path.is_file()}


def gemini_web_blockers(files: dict[str, Path]) -> list[str]:
    """Gemini 웹 앱에 그대로 올릴 수 없는 이유 (비어 있으면 올릴 수 있음)."""
    reasons: list[str] = []
    bad = sorted(p for p in files if p.lower().endswith(GEMINI_UNSUPPORTED_SUFFIXES))
    if bad:
        reasons.append(f"올릴 수 없는 형식 {len(bad)}개 ({bad[0]} 등)")
    if len(files) > GEMINI_MAX_FILES:
        reasons.append(f"파일 {len(files)}개 (한도 {GEMINI_MAX_FILES}개)")
    if sum(p.stat().st_size for p in files.values()) >= GEMINI_MAX_BYTES:
        reasons.append("용량 100MB 초과")
    return reasons


def _write_gemini_web(root: Path, manifests: dict[str, dict[str, Path]], target: Path) -> None:
    out = target / OUT_GEMINI_WEB
    out.mkdir(parents=True)
    skipped: list[str] = []
    for name, files in manifests.items():
        reasons = gemini_web_blockers(files)
        if reasons:
            skipped.append(f"- `{name}`: {', '.join(reasons)}")
            continue
        # 확장자 없는 파일은 올릴 때 거부될 수 있어 LICENSE 를 LICENSE.txt 로 둔다
        renamed = {("LICENSE.txt" if rel == "LICENSE" else rel): src for rel, src in files.items()}
        _write_zip(out / f"{name}.zip", name, renamed)
    guide = (root / GEMINI_WEB_GUIDE).read_text(encoding="utf-8")
    lines = ["", "## 이번 빌드에서 올릴 수 없어 만들지 않은 스킬", ""] + (skipped or ["- 없음"])
    (out / "README.md").write_text(guide.rstrip("\n") + "\n" + "\n".join(lines) + "\n", encoding="utf-8")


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
    zip_files = _walk(codex_dir)
    zip_files[CHATGPT_MCP_FILE] = root / CHATGPT_PLUGIN_DIR / CHATGPT_MCP_FILE
    chatgpt_dir = target / OUT_CHATGPT
    chatgpt_dir.mkdir(parents=True)
    _checked_target(chatgpt_dir, f"{plugin_name}{CHATGPT_ZIP_SUFFIX}")
    _write_zip(chatgpt_dir / f"{plugin_name}{CHATGPT_ZIP_SUFFIX}", plugin_name, zip_files)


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
    errors += [f"{OUT_GEMINI_WEB}/{name}.zip 없음" for name, files in manifests.items()
               if not gemini_web_blockers(files) and not (dist / OUT_GEMINI_WEB / f"{name}.zip").is_file()]
    for name, files in manifests.items():
        for skills in (antigravity / "skills", project / "skills"):
            missing = sorted(relative for relative in files if not (skills / name / relative).is_file())
            if missing:
                errors.append(f"{(skills / name).relative_to(dist).as_posix()}: 파일 {len(missing)}개 빠짐 ({missing[0]} 등)")
    return errors

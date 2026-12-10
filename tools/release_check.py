"""릴리스 검사 도구 (.github/workflows/release.yml 이 부른다). 표준 라이브러리만 쓴다.

    python tools/release_check.py versions [--tag v0.1.0]
        태그 버전과 플러그인 매니페스트(plugins/claude, plugins/codex), packages/*/package.json 버전이
        모두 같은지 본다. 저장소 안 패키지끼리의 의존 범위(예: "^0.1.0")도 그 버전을 가리켜야 한다.
        --tag 가 없으면 Claude 플러그인 버전을 기준으로 서로 같은지만 본다 (수동 dry-run 용).
        맞으면 버전을 한 줄로 출력한다.

    python tools/release_check.py npm-metadata packages/curriculum packages/mcp ...
        npm 에 올릴 패키지가 공개 대상이고(private 아님), repository 가 이 저장소를 가리키는지 본다.
        npm publish --provenance 는 repository.url 이 빌드한 GitHub 저장소와 다르면 거부한다.

    python tools/release_check.py licensed-data PACK.json [--allow]
        `npm pack --dry-run --json` 결과에 비상업 조건 데이터(성취수준, achievement-levels)가 들어 있으면
        멈춘다. --allow 를 주면 경고만 하고 통과한다. 이 허용은 사용자가 공개 전에 정한다
        (docs/research/achievement-levels-license.md).

종료 코드: 0 통과, 1 검사 실패.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from build import PLUGIN_MANIFESTS

REPO_URL = "https://github.com/teachwright/teachwright"
PACKAGES_GLOB = "packages/*/package.json"
SEMVER = re.compile(r"^\d+\.\d+\.\d+(-[0-9A-Za-z.-]+)?$")
TAG_PREFIX = "v"
REFS_TAGS = "refs/tags/"
# 비상업 조건(공공누리 제2유형으로 추정)이 붙은 데이터 폴더 이름. 이 이름이 든 경로는 기본으로 배포하지 않는다
RESTRICTED_DATA_MARK = "achievement-levels"
DEPENDENCY_FIELDS = ("dependencies", "peerDependencies", "optionalDependencies", "devDependencies")
RANGE_PREFIXES = ("", "^", "~", "=")


def tag_version(tag: str) -> str:
    """'v0.1.0', 'refs/tags/v0.1.0' 에서 '0.1.0' 을 꺼낸다. 형식이 틀리면 ValueError."""
    name = tag.removeprefix(REFS_TAGS)
    if not name.startswith(TAG_PREFIX) or not SEMVER.match(name[len(TAG_PREFIX):]):
        raise ValueError(f"태그 '{tag}'은(는) v1.2.3 형식이어야 함")
    return name[len(TAG_PREFIX):]


def _read_json(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: JSON 객체가 아님")
    return data


def _relative(root: Path, path: Path) -> str:
    return path.relative_to(root).as_posix()


def collect_versions(root: Path) -> dict[str, str]:
    """{저장소 안 경로: version} — 플러그인 매니페스트와 패키지 package.json."""
    paths = [root / relative for relative in PLUGIN_MANIFESTS] + sorted(root.glob(PACKAGES_GLOB))
    return {_relative(root, path): str(_read_json(path).get("version", "")) for path in paths}


def _internal_range_errors(root: Path, version: str) -> list[str]:
    """저장소 안 패키지를 가리키는 의존 범위가 이번 버전을 가리키는가 ('^0.1.0' 이면 0.1.0).

    범위가 예전 버전에 머물면 npm 이 방금 올린 패키지 대신 예전 판을 받아 간다.
    """
    manifests = {path: _read_json(path) for path in sorted(root.glob(PACKAGES_GLOB))}
    names = {meta.get("name") for meta in manifests.values()}
    wanted = {prefix + version for prefix in RANGE_PREFIXES}
    errors = []
    for path, meta in manifests.items():
        for field in DEPENDENCY_FIELDS:
            for name, spec in (meta.get(field) or {}).items():
                if name in names and spec not in wanted:
                    errors.append(f"{_relative(root, path)}: {field}.{name} = '{spec}' (버전 {version}을 가리켜야 함, 예: '^{version}')")
    return errors


def version_errors(root: Path, expected: str | None = None) -> tuple[str, list[str]]:
    """(기준 버전, 오류 목록). expected 가 없으면 Claude 플러그인 버전이 기준이다."""
    versions = collect_versions(root)
    if not versions:
        return "", ["버전을 읽을 파일이 없음"]
    baseline = expected or versions[PLUGIN_MANIFESTS[0]]
    if not SEMVER.match(baseline):
        return baseline, [f"기준 버전 '{baseline}'이(가) 1.2.3 형식이 아님"]
    source = "태그" if expected else PLUGIN_MANIFESTS[0]
    errors = [f"{path}: version '{value}' ≠ {source} 버전 '{baseline}'"
              for path, value in versions.items() if value != baseline]
    return baseline, errors + _internal_range_errors(root, baseline)


def _normalise_repo_url(url: str) -> str:
    url = url.strip().removeprefix("git+")
    url = url.removesuffix("/").removesuffix(".git")
    return url.replace("git://", "https://").replace("ssh://git@github.com/", "https://github.com/")


def npm_metadata_errors(package_dir: Path, folder: str | None = None) -> list[str]:
    """npm 에 올릴 수 있는 package.json 인가 (공개, repository 가 이 저장소). folder 는 저장소 안 경로(안내 문장용)."""
    meta = _read_json(package_dir / "package.json")
    name = meta.get("name", package_dir.name)
    errors = []
    if meta.get("private"):
        errors.append(f"{name}: private 패키지라 npm 에 올리지 않음")
    repository = meta.get("repository")
    url = repository.get("url", "") if isinstance(repository, dict) else str(repository or "")
    if _normalise_repo_url(url) != REPO_URL:
        errors.append(f"{name}: package.json 의 repository.url 이 '{REPO_URL}' 이 아님 (지금: '{url}'). "
                      "npm publish --provenance 가 거부한다. "
                      f'예: "repository": {{"type": "git", "url": "git+{REPO_URL}.git", "directory": "{folder or package_dir.name}"}}')
    return errors


def pack_entries(pack_json: str) -> list[tuple[str, list[str]]]:
    """`npm pack --dry-run --json` 출력에서 [(패키지 이름, 파일 경로 목록)]을 꺼낸다.

    npm 판과 --workspace 사용 여부에 따라 모양이 다르다: [{...}] (npm 10 등), {"이름": {...}} (npm 12 + --workspace),
    {...} 하나. 파일 목록(files)이 없는 모양이면 검사를 건너뛰지 않도록 ValueError 를 낸다.
    """
    data = json.loads(pack_json)
    if isinstance(data, list):
        items = data
    elif isinstance(data, dict) and "files" in data:
        items = [data]
    elif isinstance(data, dict):
        items = list(data.values())
    else:
        items = []
    if not items or not all(isinstance(item, dict) and isinstance(item.get("files"), list) for item in items):
        raise ValueError("npm pack --json 결과에서 파일 목록(files)을 찾지 못함")
    return [(str(item.get("name", "?")), [str(entry["path"]) for entry in item["files"]]) for item in items]


def restricted_files(paths: list[str]) -> list[str]:
    """비상업 조건 데이터 폴더(achievement-levels)에 든 파일."""
    return [path for path in paths if RESTRICTED_DATA_MARK in path.replace("\\", "/").split("/")]


def _cmd_versions(args: argparse.Namespace, root: Path) -> int:
    try:
        expected = tag_version(args.tag) if args.tag else None
        version, errors = version_errors(root, expected)
    except (OSError, ValueError) as error:  # JSONDecodeError는 ValueError
        sys.stdout.write(f"오류: {error}\n")
        return 1
    if errors:
        sys.stdout.write("버전이 맞지 않음:\n" + "\n".join(f"  - {e}" for e in errors) + "\n")
        return 1
    sys.stdout.write(version + "\n")
    return 0


def _cmd_npm_metadata(args: argparse.Namespace, root: Path) -> int:
    errors: list[str] = []
    for folder in args.packages:
        try:
            errors += npm_metadata_errors(root / folder, folder)
        except (OSError, ValueError) as error:
            errors.append(f"{folder}: {error}")
    if errors:
        sys.stdout.write("npm 배포 준비가 안 됨:\n" + "\n".join(f"  - {e}" for e in errors) + "\n")
        return 1
    sys.stdout.write(f"npm 배포 준비 확인: {', '.join(args.packages)}\n")
    return 0


def _cmd_licensed_data(args: argparse.Namespace, root: Path) -> int:
    try:
        entries = pack_entries(Path(args.pack_json).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError, KeyError, TypeError) as error:
        sys.stdout.write(f"오류: npm pack 결과를 읽을 수 없음: {error}\n")
        return 1
    found = [(name, restricted_files(paths)) for name, paths in entries]
    found = [(name, paths) for name, paths in found if paths]
    if not found:
        sys.stdout.write("비상업 조건 데이터(achievement-levels) 없음\n")
        return 0
    lines = [f"  - {name}: {len(paths)}개 파일 (예: {paths[0]})" for name, paths in found]
    if args.allow:
        sys.stdout.write("경고: 비상업 조건 데이터(성취수준)를 함께 배포함 (명시적으로 허용됨):\n" + "\n".join(lines) + "\n")
        return 0
    sys.stdout.write("배포 멈춤: 비상업 조건(공공누리 제2유형 추정) 데이터가 패키지에 들어 있음:\n" + "\n".join(lines) + "\n"
                     "  공개 배포해도 되는지 정한 뒤, 허용하려면 수동 실행 입력 allow_achievement_levels 를 켜거나\n"
                     "  저장소 변수 ALLOW_ACHIEVEMENT_LEVELS 를 'true' 로 두세요 (docs/research/achievement-levels-license.md).\n")
    return 1


def main(argv: list[str] | None = None, root: Path | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):  # 한국어가 아닌 콘솔에서도 깨지지 않게
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Teachwright 릴리스 검사")
    commands = parser.add_subparsers(dest="command", required=True)
    versions = commands.add_parser("versions", help="태그·플러그인·패키지 버전이 같은지 본다")
    versions.add_argument("--tag", help="예: v0.1.0 (없으면 Claude 플러그인 버전을 기준으로)")
    metadata = commands.add_parser("npm-metadata", help="npm 에 올릴 package.json 을 검사한다")
    metadata.add_argument("packages", nargs="+", help="저장소 안 패키지 폴더 (예: packages/mcp)")
    licensed = commands.add_parser("licensed-data", help="npm pack 결과에 성취수준 데이터가 있으면 멈춘다")
    licensed.add_argument("pack_json", help="npm pack --dry-run --json 출력 파일")
    licensed.add_argument("--allow", action="store_true", help="성취수준 데이터 배포를 허용한다 (경고만)")
    args = parser.parse_args(argv)
    root = root or Path(__file__).resolve().parent.parent
    handlers = {"versions": _cmd_versions, "npm-metadata": _cmd_npm_metadata, "licensed-data": _cmd_licensed_data}
    return handlers[args.command](args, root)


if __name__ == "__main__":
    sys.exit(main())

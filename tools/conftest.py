"""시험 세션 공용 설정.

`build.check(저장소 루트)`는 모든 스킬의 파일 목록과 규칙을 검사하는 데 한 번에 2~3초가 든다.
여러 시험 파일이 같은 저장소 루트로 수십 번 부르므로, 세션에서 한 번만 계산해 함께 쓴다.
임시 폴더로 만든 가짜 저장소(test_build.py 등)는 매번 새로 검사하고, 결과는 호출마다 복사본을 준다
(받은 쪽이 목록·딕셔너리를 고쳐도 다른 시험에 번지지 않는다).
"""

import os
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
REPO_ROOT = TOOLS.parent

if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import build  # noqa: E402

_real_check = build.check
_cache: dict[Path, tuple[dict[str, dict[str, Path]], list[str]]] = {}


def _copy(manifests: dict[str, dict[str, Path]], errors: list[str]):
    return {name: dict(files) for name, files in manifests.items()}, list(errors)


def cached_check(root: Path):
    key = Path(root).resolve()
    if key != REPO_ROOT:
        return _real_check(root)
    if key not in _cache:
        _cache[key] = _real_check(root)
    return _copy(*_cache[key])


# TW_NO_BUILD_CACHE=1 이면 캐시를 끄고 예전처럼 매번 검사한다 (전후 시간 비교용)
if not os.environ.get("TW_NO_BUILD_CACHE"):
    build.check = cached_check

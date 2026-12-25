# Teachwright에 기여하기

Teachwright는 교사가 AI 도우미(Claude, Codex 등) 안에서 쓰는 교육과정 도구와 스킬입니다. 교사의 눈과 개발자의 손이 모두 필요합니다. 코드를 몰라도 기여할 수 있습니다.

먼저 [docs/design.md](docs/design.md)를 읽어 주세요. 무엇을 만들고 무엇을 만들지 않는지가 적혀 있습니다.

## 1. 어떤 기여가 있나

### 교사라면 (코드 몰라도 됨)

| 기여 | 하는 일 | 어디에 |
|---|---|---|
| **교과별 검수** | 내 교과의 성취기준 해석, 스킬이 만든 결과물(수업 계획, 평가 문항, 루브릭, 학생부 기록 초안 등)이 현장에서 쓸 만한지 읽고 의견을 남깁니다 | 이슈에 "어느 스킬·어느 교과·무엇이 문제·어떻게 고치면 좋은지"를 적어 주세요 |
| **스킬 결과물 평가** | 스킬마다 품질 평가 문항이 있습니다. 빠진 상황이나 잘못된 채점 기준을 알려 주세요 | `evals/` (스킬 이름별 JSON) |
| **데이터 오류 신고** | 성취기준 코드·문장·학년군이 고시 원문과 다를 때 알려 주세요 | 이슈에 성취기준 코드, 틀린 내용, 원문(별책 이름과 쪽)을 적어 주세요 |

### 개발자라면

| 기여 | 하는 일 | 어디에 |
|---|---|---|
| **스킬 개선** | 스킬 본문(SKILL.md), 참고 문서, 스크립트를 고칩니다 | `skills/<스킬 이름>/`, 여러 스킬이 함께 쓰는 것은 `shared/` |
| **코드** | 교육과정 엔진, MCP 서버, 슬라이드 엔진, 빌드 도구 | `packages/curriculum/`, `packages/mcp/`, `packages/slides/`, `tools/` |
| **나라별 팩** | 다른 나라 교육과정 데이터. 아직 구조를 정하지 않았습니다(design.md 5절). **먼저 이슈로 의논**해 주세요 | 의논 후 결정 |

## 2. 개발 환경

### Python (스킬 스크립트, 빌드 도구)

- Python **3.11 이상**. 스킬 스크립트는 claude.ai 등에서 패키지를 설치할 수 없으므로 **표준 라이브러리만** 씁니다(design.md 6절).

```
python -m pip install -r requirements-dev.txt   # 테스트용 패키지 (배포 스킬에는 필요 없음)
python -m pytest -q                             # 모든 Python 테스트
python tools/build.py --check                   # 빌드 검사만
python tools/build.py                           # 스킬 zip, Claude·Codex 플러그인 등을 만든다
python tools/run_evals.py --validate            # evals/ JSON 모양만 검사
```

### Node.js (교육과정 엔진, MCP 서버, 슬라이드 엔진)

- 저장소 전체 개발은 Node **20 이상**(`package.json`의 `engines`).
- 슬라이드 엔진(`packages/slides/`)은 Node **18**에서도 돌아가야 하고, npm 의존성 없이 순수 JS로 둡니다. claude.ai 실행 환경 때문입니다(design.md 6절).

```
npm install
npm test        # 모든 패키지 테스트
npm run build   # 모든 패키지 빌드
```

### 변경을 보내기 전에

- 위 테스트와 `python tools/build.py --check`를 통과시켜 주세요. GitHub Actions(`.github/workflows/test.yml`)가 Windows·Ubuntu, Python 3.11·3.14에서 같은 검사를 하고, Node 20·최신 LTS에서 `npm ci` → `npm run build` → `npm test`, Node 18에서 슬라이드 엔진 시험을 돌립니다.
- 새 기능이나 버그 수정에는 테스트를 함께 넣어 주세요.

### 배포하는 법 (관리자)

1. **버전 올리기**: 아래 파일의 버전을 모두 같은 값(예: `0.2.0`)으로 바꿉니다. 저장소 안 패키지끼리의 의존 범위(`"@teachwright/curriculum": "^0.2.0"` 등)도 함께 바꾼 뒤 `npm install`로 `package-lock.json`을 고칩니다.
   - `plugins/claude/.claude-plugin/plugin.json`, `plugins/codex/plugin.json`, `plugins/codex/.codex-plugin/plugin.json`, `plugins/antigravity/plugin.json`
   - `packages/curriculum`, `packages/mcp`, `packages/mcp-remote`, `packages/slides`, `packages/website`의 `package.json`
   - `packages/mcp-remote/server.json`의 `version`, `packages/mcp/src/server.ts`의 `SERVER_VERSION`
   - 버전을 견주는 시험: `packages/mcp-remote/tests/handler.test.ts`, `packages/mcp/tests/stdio.e2e.test.ts`
   - `CHANGELOG.md`: 맨 위에 `## 0.2.0 (날짜)` 부분을 더하고(`## 다음 버전 (미배포)` 부분이 있으면 그 내용을 여기로 옮깁니다) 선생님이 알아볼 말로 바뀐 점을 적습니다. 릴리스 노트에 이 부분이 그대로 들어가고, 없으면 배포가 멈춥니다.
   - 내려받기 주소와 "v0.1.0에서 설치 확인" 같은 시험 기록은 여기서 바꾸지 않습니다. 새 릴리스로 다시 확인한 뒤에 고칩니다.
2. **확인**: `python tools/release_check.py versions --tag v0.2.0`이 버전을 한 줄로 찍으면 맞습니다(`server.json`과 `SERVER_VERSION`은 이 검사가 아니라 `npm test`가 봅니다). `python tools/release_check.py notes 0.2.0`은 릴리스 노트에 들어갈 글을 보여 줍니다. 시험(`python -m pytest -q`, `npm test`)도 통과시킵니다.
3. **미리 돌려 보기(선택)**: GitHub의 Actions → release → Run workflow를 `dry_run` 켠 채(기본값) 실행하면 시험·빌드·검사·zip 만들기까지만 하고 아무것도 올리지 않습니다. 만든 파일은 실행 결과의 Artifacts에서 받아 볼 수 있습니다.
4. **태그**: main에 커밋한 뒤 `git tag v0.2.0` → `git push origin v0.2.0`.
5. **워크플로**(`.github/workflows/release.yml`)가 시험 → 버전 검사 → 빌드 → GitHub 릴리스(스킬 zip, 플러그인 zip, Agent Skills zip) → `plugin`·`codex-plugin` 가지 갱신 → npm 배포 순서로 진행합니다. 이미 있는 npm 버전은 건너뜁니다.

- npm 배포는 토큰을 쓰지 않고 **trusted publishing**으로 합니다. GitHub가 배포할 때마다 일회용 신분증을 받아 npm에 보여 주는 방식이라, 저장소에 npm 토큰을 넣지 않습니다. npm은 2단계 인증을 건너뛰는 토큰을 줄여 가고 있습니다.
- **패키지마다 처음 한 번**은 관리자가 직접 합니다.
  1. 2단계 인증이 켜진 계정으로 `npm run build -w packages/curriculum -w packages/mcp` 뒤 각 패키지 폴더에서 `npm publish --access public`을 실행합니다.
  2. npmjs.com → 그 패키지 → Settings → **Trusted publisher**에서 GitHub Actions를 고르고 `Organization or user`: `teachwright`, `Repository`: `teachwright`, `Workflow filename`: `release.yml`을 넣습니다. **Allowed actions에서 `npm publish`를 꼭 켭니다**(2026-09-03 이후 만든 연결은 기본이 stage publish만 허용).
  3. 같은 Settings의 Publishing access를 "Require two-factor authentication and disallow tokens"로 둡니다.
- npm에 아직 없는 패키지는 워크플로가 경고만 남기고 건너뜁니다. 공개 저장소에서 trusted publishing으로 올리면 출처 증명(provenance)이 저절로 붙습니다.
- `@teachwright/curriculum`에는 성취수준 데이터(`achievement-levels`)도 함께 실립니다. 출처(attribution)는 데이터와 도구 답에 그대로 둡니다.
- 학습지 그림 묶음(`skills/worksheet/assets/packs/*.zip`, `extras/worksheet-packs/*.zip`)은 그림 원본 폴더에서 `python tools/make_worksheet_packs.py <그림 원본 폴더>`로 다시 만들고, 이어서 `python tools/make_d4_frame_table.py`로 디자인 × 틀 맞춤 표를 다시 만듭니다. 묶음 안 그림을 손으로 바꾸지 않습니다.

## 3. 꼭 지킬 규칙

1. **학생 개인정보와 실명 금지.** 예시, 테스트, 평가 문항, 이슈 어디에도 실제 학생의 이름·학번·사진·상담 내용을 넣지 않습니다. 예시는 "학생 A"처럼 지어낸 것만 씁니다.
2. **교과서·출판사 자료 금지.** 교과서 본문, 지도서, 출판사 문제집, 유료 자료를 옮기지 않습니다. 저작권이 분명하지 않은 자료(시도교육청·평가원 자료 포함)는 먼저 이슈로 물어 주세요. 예: 평가원 성취수준 자료는 문의 중이라 지금은 출처 링크만 싣습니다(`docs/research/achievement-levels-license.md`).
3. **원문과 해석을 나눕니다.** 고시 원문(성취기준 문장, 해설)은 글자 그대로 두고 고치지 않습니다. 교사의 풀이·예시·수업 아이디어는 원문과 다른 필드나 문단에 "해석"으로 표시합니다.
4. **모든 성취기준에 출처.** 성취기준을 인용하거나 데이터에 넣을 때는 성취기준 코드와 출처(고시 번호, 데이터 출처)를 함께 적습니다. 근거 없는 성취기준을 만들어 내지 않습니다.
5. **비밀 값과 개인 연락처 금지.** API 키, 비밀번호, 개인 이메일·전화번호를 올리지 않습니다.
6. **특정 에이전트 전용 기능은 따로.** 스킬 본문은 어느 에이전트에서나 읽히는 공통 형식으로 쓰고, Claude 전용 기능(훅, 슬래시 명령)은 `plugins/claude/`에만 둡니다.

## 4. 라이선스와 서명

- **코드**: MIT ([LICENSE](LICENSE))
- **데이터**: CC BY 4.0. 성취기준 데이터는 [greatsong/k-curriculum-2022](https://github.com/greatsong/k-curriculum-2022)(CC BY 4.0)를 바탕으로 하며 그 출처 표기를 유지합니다. 고시 원문 자체에는 저작권 조건이 붙지 않는 것으로 봅니다(그 저장소의 LICENSE-DATA 참고).
- **기여물**: 보내 주신 코드는 MIT, 데이터와 문서는 CC BY 4.0으로 받습니다. 기여하시면 이 조건에 동의하신 것으로 봅니다.
- **서명(권장)**: 커밋할 때 `git commit -s`로 [DCO](https://developercertificate.org/) 서명을 붙여 주시면 좋습니다. "이 내용을 이 라이선스로 낼 권리가 내게 있다"는 확인입니다. 필수는 아닙니다.

## 5. 질문

모르는 것이 있으면 이슈로 물어 주세요. 교사의 "이건 현장에서 안 씁니다" 한 줄도 큰 기여입니다.

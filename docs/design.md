# Teachwright 설계 (v0.1)

- 정한 날: 2026-12-10
- 바탕: `claude-teacher`(teacher kit 0.6.1, Python)와 `html pt`(Teachpod 0.1.1, Node.js)

## 1. 무엇을, 누구를 위해

- **쓰는 사람**: 교사, 교육 전문가
- **쓰는 곳**: Claude, Codex 등 AI 에이전트 안. 플러그인·스킬 형태로 쓴다. 따로 설치하는 앱이 아니다.
- **목표**: 어떤 에이전트에서든 같은 스킬과 같은 교육과정 근거로 같은 결과물(hwpx, 슬라이드 등)을 얻는다.
- **하지 않을 것**: 독립 실행 앱(Teachpod 같은 화면) 만들기, 교과서 원문 내장, 학생 개인정보 저장
- **실패로 보는 것**: 특정 에이전트에서만 돌아감, 근거 없는 성취기준 인용, 학생 실명이 남는 출력

## 2. 만드는 방법 (선택: ① 역할 나누기)

| 안 | 내용 | 판단 |
|---|---|---|
| ① 역할 나누기 | 교육과정 조회는 TypeScript MCP, 파일 생성은 스킬 안 스크립트(Python hwpx, JS 슬라이드) | **선택.** 검증된 코드를 살리고 MCP 중심 구조도 지킨다 |
| ② TypeScript 통일 | hwpx 생성까지 TS로 다시 써서 모두 MCP 도구로 | 검증된 hwpx 코드(테스트 1,618개) 재작성으로 일정 지연 |
| ③ 스킬만 | MCP 없이 데이터를 스킬 안 md로 | 정렬 사슬·성취수준 같은 차별점을 만들기 어렵다 |

## 3. 저장소 구조

```
Teachwright/
├─ skills/            스킬 10개 (Agent Skills 공개 표준 SKILL.md, 앱에 묶이지 않게)
├─ shared/            스킬들이 함께 쓰는 참고 문서와 Python 스크립트 (빌드 때 스킬마다 복사)
├─ tools/             build.py: 스킬 zip, Claude 플러그인, Codex 플러그인, 범용 스킬 폴더를 만든다
├─ plugins/           앱별 얇은 포장 설정 (claude/, codex/, claude-ai/: zip용 200자 이하 짧은 설명)
├─ evals/             스킬별 품질 평가 정의
├─ data/kr/           교육과정 데이터 (JSON, 출처 필드 포함)
├─ packages/
│  ├─ curriculum/     핵심 엔진 (TypeScript 라이브러리): 데이터 읽기·검색·조회
│  ├─ mcp/            MCP 서버 (stdio, npx 실행): 엔진을 도구로 노출
│  └─ slides/         슬라이드 엔진 (Teachpod에서 분리): 덱 JSON → HTML
└─ docs/
```

## 4. 원칙

- 스킬 본문은 공통 형식으로 쓴다. Claude 전용 기능(훅, 슬래시 명령)은 `plugins/claude/`에만 둔다.
- 실제 일을 하는 코드는 스크립트나 MCP 도구로 꺼낸다. 어느 에이전트에서든 같은 결과가 나오게 하기 위해서다.
- 모든 성취기준 답에는 출처(고시 번호, 데이터 출처)를 붙인다.
- 코드 라이선스는 MIT. 성취기준 데이터는 CC BY 4.0이고 출처를 "Teachwright Curriculum Atlas (교육부 고시 원문 기반)"으로 적는다(2026-12-26부터).
- 기존 두 저장소의 git 기록은 가져오지 않는다. 교과서, 실제 교사 자료, 비밀 값, 개인 연락처는 옮기지 않는다.

## 5. 나중으로 미룬 것

- 원격 MCP: `packages/mcp-remote`(Cloudflare Workers, 상태 없는 Streamable HTTP)로 만들었고 배포는 사용자 확인 뒤에 한다. **무료 요금제(하루 10만 요청, 요청당 CPU 10ms)를 목표로 한다.** 이를 위해 검색은 글자 2-gram 위치 색인을 쓴다. 색인은 Worker 시작 때 한 번 만들고(약 40ms, 시작 시간 상한 1초 안. 미리 만들어 번들에 넣으면 번들이 커져 이득이 없어 하지 않음), 검색 결과(순서·점수)는 예전 선형 탐색과 같다. 이 PC 기준 보통 질의는 도구 1ms 안쪽이고, 검색 낱말은 10개까지로 막아 최악도 약 2.5ms(HTTP 요청 전체 약 3.3ms)로 묶는다. curriculum 의 파일 시스템 없는 진입점(`@teachwright/curriculum/core`)을 써서 `nodejs_compat` 없이 돈다. 하루 10만 요청을 넘으면 유료(월 5달러)로 올린다. (2026-12-10 결정)
- REST API
- 성취수준 데이터: 2026-12-10 수록하기로 결정. 코드(MIT)·성취기준(CC BY 4.0)과 섞지 않고 `data/kr/2022/achievement-levels/` 별도 묶음으로 두며, 그 폴더에 출처(NCIC 성취수준 자료)를 따로 적는다. 2026-12-10 사용자 결정으로 원격 서버와 npm 배포에도 모두 싣는다. (근거: `docs/research/achievement-levels-license.md`)
- 2015 개정 교육과정, 나라별 팩(일본 등)

## 6. 실행 환경 조건 (근거: `docs/research/agent-runtimes.md`)

- hwpx 등 Python 스크립트는 표준 라이브러리만 쓴다. claude.ai·Claude API 환경은 인터넷이 막혀 있어 패키지를 설치할 수 없다.
- 슬라이드 스크립트는 npm 의존성 없는 순수 JS로, Node 18에서 돌아가야 한다. claude.ai의 Node가 v18일 가능성이 높다.
- Node가 없는 환경을 위한 대안 경로를 둔다.
- 환경 점검용 시험 스킬을 evals/에 둔다. 각 에이전트에서 Python·Node 버전을 직접 확인한다.

## 7. 배포 구조

`v*` 태그를 push 하면 `.github/workflows/release.yml`이 `test.yml`과 같은 시험을 다시 돌리고, 태그·플러그인 매니페스트·`packages/*/package.json` 버전이 같은지(`tools/release_check.py`) 본 뒤 `tools/build.py`로 만든 결과를 세 곳에 낸다. ① GitHub 릴리스: claude.ai용 스킬 zip, `teachwright-claude-plugin.zip`·`teachwright-codex-plugin.zip`·`teachwright-agent-skills.zip`. ② 배포 가지: `plugin` 가지 맨 위에 Claude 플러그인(`.claude-plugin/marketplace.json`의 `ref: plugin`), `codex-plugin` 가지의 `plugins/teachwright/`에 Codex 플러그인(`.agents/plugins/marketplace.json`의 `path`). 가지에는 main 기록 없이 릴리스마다 스냅숏 커밋 하나만 이전 배포 커밋 위에 쌓고(`tools/dist_branches.py`, 내용이 같으면 커밋하지 않음), 강제 push 는 하지 않는다. 설치한 사용자의 업데이트가 fast-forward 로 받아지고 예전 판이 남게 하기 위해서다. ③ npm: `@teachwright/curriculum`, `teachwright-mcp`, `@teachwright/slides`를 토큰 없이 trusted publishing(OIDC)으로 올린다. 출처 증명은 저절로 붙고, npm에 아직 없는 패키지는 건너뛰어 첫 버전은 관리자가 직접 올린다(`mcp-remote`는 private). 성취수준 데이터가 든 패키지는 명시적으로 허용해야만 올린다. 작업마다 권한을 따로 주며 쓰기 권한은 릴리스·가지 작업(`contents: write`)과 npm 작업(`id-token: write`)에만 있다. (2026-12-10)

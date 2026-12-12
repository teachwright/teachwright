# Teachwright

**교사를 위한 오픈소스 AI 도구 모음.** 교육과정 MCP와 교사용 스킬을 Claude, Codex 등 여러 AI 에이전트에서 똑같이 쓸 수 있게 만듭니다.

> Open-source curriculum MCP server and teacher skills that work across AI agents (Claude, Codex, and any agent supporting MCP or Agent Skills). Korea is the first country pack.

- 상태: v0.1.0 개발 중 (아직 배포 전)
- 라이선스: 코드 MIT, 교육과정 데이터 CC BY 4.0 (`NOTICE.md`)

## 무엇이 들어 있나

| 구성 | 하는 일 | 위치 |
|---|---|---|
| **교육과정 MCP** | 2022 개정 성취기준 5,167개, 핵심 아이디어 1,133개를 검색·조회합니다. 모든 답에 고시 출처가 붙습니다 | `packages/mcp`, `packages/curriculum`, `data/kr` |
| **교사용 스킬 10개** | 단원 설계, 수업지도안, 수업 PPT, 학습지, 수행평가 채점기준표, 시험 문항, 교과진도평가계획, 세특, 창체, 행특. 한글(hwpx) 파일로 만듭니다 | `skills/`, `shared/` |
| **슬라이드 엔진** | 덱 JSON을 디자인 990종 중 하나로 그린 HTML 발표 자료로 만듭니다. 인터넷 없이 돌아갑니다 | `packages/slides` |

## 어떤 에이전트에서 쓰나

| 에이전트 | 교육과정 MCP | 스킬·플러그인 |
|---|---|---|
| Claude Code | 시험함 (2026-12-10) | Claude 플러그인 |
| Codex CLI | 시험함 (2026-12-10) | Codex 플러그인 |
| claude.ai | 원격 주소 `https://mcp.teachwright.dev/mcp` | 스킬 zip 업로드 |
| ChatGPT 웹·앱 | 원격 주소 연결 확인 (2026-12-10) | 플러그인 zip(릴리스 `teachwright-chatgpt-plugin.zip`, 약 25MB, 큰 그림 묶음 일부 제외) 업로드. 업로드는 시험 전 |
| Antigravity CLI (agy) | 시험함 (2026-12-10, 프로젝트 단위) | 플러그인(릴리스 `teachwright-antigravity.zip`을 풀어 폴더로 설치) 또는 프로젝트 `.agents/` 폴더. 시험함 |
| Gemini 웹 앱 | 사용자 지정 앱(미국 거주·개인 계정·영어만), 시험 전 | 스킬 10개의 가벼운 판 zip 업로드(릴리스 `teachwright-gemini-web.zip`, 한글 파일은 못 만들고 내용을 표·글로 냄), 시험 전 |
| 그 밖의 에이전트 (Cursor 등) | 설정 예시 제공, 시험 전 | Agent Skills 표준 폴더 |

처음이면 [5분 설치 안내](docs/guide/quick-start.md)부터 보세요. 학생 정보가 어디로 가는지는 [개인정보 1쪽 설명서](docs/guide/privacy.md), 학교 양식에 채우는 모습은 [학교 양식 채우기 예시](docs/examples/school-forms/README.md)에 있습니다.

설치 방법은 [docs/guide/install.md](docs/guide/install.md), 교사용 안내는 [docs/guide/README.md](docs/guide/README.md), MCP 연결 설정은 [packages/mcp/README.md](packages/mcp/README.md)에 있습니다. 에이전트별 시험 결과는 [docs/research/agent-compat.md](docs/research/agent-compat.md), 포장 조사는 [docs/research/agent-packaging.md](docs/research/agent-packaging.md)에 있습니다.

## 양식 고르기

슬라이드 디자인 990종(108묶음)과 학습지 틀 25종, 컬러 디자인 12종, 4세대 디자인 244종을 이름으로 고를 수 있습니다. 요청에 "디자인은 \"칠판\"으로", "틀은 \"개념 정리 노트형\"으로"처럼 이름을 넣으면 되고, 말하지 않으면 과목·주제에 맞는 것으로 만든 뒤 쓴 이름과 다른 후보 3개를 알려 줍니다. 그림으로 보려면 [양식 갤러리](docs/gallery/README.md)를 보세요.

## 지키는 원칙

- **근거를 밝힙니다.** 성취기준을 인용할 때마다 고시 번호와 데이터 출처를 붙입니다.
- **원문과 해석을 나눕니다.** AI가 만든 해석은 원문과 구분해 표시하고, 교사가 검수했는지 밝힙니다.
- **학생 개인정보를 다루지 않습니다.** 실명이나 연락처가 든 자료가 오면 작업을 멈추고 지우도록 안내합니다.
- **AI가 만든 것은 초안입니다.** 검토와 최종 제출은 교사가 합니다.

## 개발

```bash
# 교육과정 MCP와 슬라이드 엔진 (Node 20 이상, 슬라이드 엔진 실행은 Node 18 이상)
npm install
npm run build
npm test

# 스킬과 hwpx 스크립트 (Python 3.11 이상)
pip install -r requirements-dev.txt
python -m pytest -q
python tools/build.py        # dist/ 아래에 claude.ai zip, Claude·Codex·Antigravity 플러그인, ChatGPT 플러그인 zip, Gemini 웹 스킬 zip, Agent Skills 폴더를 만듭니다
```

구조와 설계 결정은 [docs/design.md](docs/design.md)에, 기여 방법은 [CONTRIBUTING.md](CONTRIBUTING.md)에 있습니다.

## 바탕이 된 프로젝트

같은 저작자의 teacher-kit(Claude용 교사 스킬)과 Teachpod(HTML 슬라이드 앱)를 합쳐 새로 시작했습니다.

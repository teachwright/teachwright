<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/readme/banner-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/readme/banner-light.svg">
  <img src="docs/assets/readme/banner-light.svg" alt="Teachwright: 교사를 위한 오픈소스 AI 도구 모음" width="100%">
</picture>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/%EC%BD%94%EB%93%9C-MIT-2f6feb" alt="코드 라이선스 MIT"></a>
  <a href="NOTICE.md"><img src="https://img.shields.io/badge/%EB%8D%B0%EC%9D%B4%ED%84%B0-CC%20BY%204.0-2f6feb" alt="데이터 라이선스 CC BY 4.0"></a>
  <a href="https://github.com/teachwright/teachwright/actions/workflows/test.yml"><img src="https://github.com/teachwright/teachwright/actions/workflows/test.yml/badge.svg?branch=main" alt="시험(CI) 상태"></a>
  <img src="https://img.shields.io/badge/%EC%83%81%ED%83%9C-v0.1.0%20%EA%B0%9C%EB%B0%9C%20%EC%A4%91-f4a261" alt="상태: v0.1.0 개발 중">
  <br>
  <img src="https://img.shields.io/badge/%EC%84%B1%EC%B7%A8%EA%B8%B0%EC%A4%80-5%2C167%EA%B0%9C-5a2d82" alt="성취기준 5,167개">
  <img src="https://img.shields.io/badge/%ED%95%B5%EC%8B%AC%20%EC%95%84%EC%9D%B4%EB%94%94%EC%96%B4-1%2C133%EA%B0%9C-5a2d82" alt="핵심 아이디어 1,133개">
  <img src="https://img.shields.io/badge/%EA%B3%BC%EB%AA%A9-323%EA%B0%9C-5a2d82" alt="과목 323개">
  <img src="https://img.shields.io/badge/%EA%B5%90%EC%82%AC%EC%9A%A9%20%EC%8A%A4%ED%82%AC-10%EA%B0%9C-1f3a8a" alt="교사용 스킬 10개">
  <img src="https://img.shields.io/badge/%EC%8A%AC%EB%9D%BC%EC%9D%B4%EB%93%9C%20%EB%94%94%EC%9E%90%EC%9D%B8-990%EC%A2%85-1f3a8a" alt="슬라이드 디자인 990종">
</p>

**교사를 위한 오픈소스 AI 도구 모음.** 교육과정 MCP와 교사용 스킬을 Claude, Codex 등 여러 AI 에이전트에서 똑같이 쓸 수 있게 만듭니다.

> Open-source curriculum MCP server and teacher skills that work across AI agents (Claude, Codex, and any agent supporting MCP or Agent Skills). Korea is the first country pack.

- 상태: v0.1.0 개발 중 (아직 배포 전)
- 라이선스: 코드 MIT, 교육과정 데이터 CC BY 4.0 (`NOTICE.md`)
- 숫자는 2022 개정 교육과정 데이터(`data/kr/2022`) 기준입니다. 과목 323개는 초 14, 중 24, 고 285입니다.

## 무엇이 들어 있나

<table>
  <tr><td width="50%" valign="top">🧭 <b>교육과정 MCP</b><br>2022 개정 성취기준 5,167개, 핵심 아이디어 1,133개를 검색·조회합니다. 모든 답에 고시 출처가 붙습니다.<br><sub><code>packages/mcp</code> · <code>packages/curriculum</code> · <code>data/kr</code></sub></td><td width="50%" valign="top">🎞️ <b>슬라이드 엔진</b><br>덱 JSON을 디자인 990종 중 하나로 그린 HTML 발표 자료로 만듭니다. 인터넷 없이 돌아갑니다.<br><sub><code>packages/slides</code></sub></td></tr>
</table>

**교사용 스킬 10개** — 한글(hwpx) 파일로 만듭니다(수업 PPT는 .pptx·HTML). <sub>`skills/` · `shared/`</sub>

<table>
  <tr><td width="50%" valign="top">🗺️ <b>단원 설계</b><br><sub>백워드 설계로 단원 설계서 · <code>unit-design</code></sub></td><td width="50%" valign="top">📝 <b>수업지도안</b><br><sub>약안·세안, 공개수업용 지도안 · <code>lesson-plan</code></sub></td></tr>
  <tr><td width="50%" valign="top">🎞️ <b>수업 PPT</b><br><sub>설명·확인·연습이 이어지는 수업 슬라이드 · <code>class-slides</code></sub></td><td width="50%" valign="top">📄 <b>학습지</b><br><sub>학생용·교사용 학습지와 활동지 · <code>worksheet</code></sub></td></tr>
  <tr><td width="50%" valign="top">📏 <b>수행평가 채점기준표</b><br><sub>과제의 채점 기준표(루브릭) · <code>rubric</code></sub></td><td width="50%" valign="top">✅ <b>시험 문항</b><br><sub>문항, 정답·해설, 문항정보표 · <code>assessment-items</code></sub></td></tr>
  <tr><td width="50%" valign="top">📅 <b>교과진도평가계획</b><br><sub>한 과목 한 학기 진도·평가 계획 · <code>course-plan</code></sub></td><td width="50%" valign="top">🖋️ <b>세특</b><br><sub>교과 세부능력 및 특기사항 초안 · <code>subject-record</code></sub></td></tr>
  <tr><td width="50%" valign="top">🎯 <b>창체</b><br><sub>창의적 체험활동 특기사항 초안 · <code>activity-record</code></sub></td><td width="50%" valign="top">🌱 <b>행특</b><br><sub>행동특성 및 종합의견 초안 · <code>behavior-record</code></sub></td></tr>
</table>

## 결과물 견본

같은 내용(중2 과학 「광합성」)으로 만든 견본입니다. 더 많은 양식은 [양식 갤러리](docs/gallery/README.md)에 있습니다.

<p align="center">
  <img src="docs/gallery/img/slides/board.webp" width="240" alt="슬라이드 견본: 칠판">
  <img src="docs/gallery/img/slides/fm-sci-1.webp" width="240" alt="슬라이드 견본: 주기율표">
  <img src="docs/gallery/img/slides/classroom.webp" width="240" alt="슬라이드 견본: 교실 라이트">
  <br>
  <img src="docs/gallery/img/frames/f01.webp" width="150" alt="학습지 견본: 개념 정리 노트형">
  <img src="docs/gallery/img/frames/f04.webp" width="150" alt="학습지 견본: 형성평가지형">
  <img src="docs/gallery/img/designs/d005.webp" width="150" alt="학습지 견본: 팝 매거진">
  <img src="docs/gallery/img/designs/d001.webp" width="150" alt="학습지 견본: 자석 탐구">
</p>

## 빠른 시작

처음이면 [5분 설치 안내](docs/guide/quick-start.md)부터 보세요. claude.ai·ChatGPT 같은 웹에서는 원격 교육과정 MCP 주소 `https://mcp.teachwright.dev/mcp`를 연결하고, 스킬은 릴리스 zip이나 플러그인으로 넣습니다. 자세한 방법은 [설치와 업데이트](docs/guide/install.md)에 있습니다.

### 어떤 에이전트에서 쓰나

| 에이전트 | 교육과정 MCP | 스킬·플러그인 |
|---|---|---|
| Claude Code | 시험함 (2026-12-10) | Claude 플러그인 |
| Codex CLI | 시험함 (2026-12-10) | Codex 플러그인 |
| claude.ai | 원격 주소 `https://mcp.teachwright.dev/mcp` | 스킬 zip 업로드 |
| ChatGPT 웹·앱 | 원격 주소 연결 확인 (2026-12-10) | 플러그인 zip(릴리스 `teachwright-chatgpt-plugin.zip`, 약 25MB, 큰 그림 묶음 일부 제외) 업로드. 업로드는 시험 전 |
| Antigravity CLI (agy) | 시험함 (2026-12-10, 프로젝트 단위) | 플러그인(릴리스 `teachwright-antigravity.zip`을 풀어 폴더로 설치) 또는 프로젝트 `.agents/` 폴더. 시험함 |
| Gemini 웹 앱 | 커넥터(맞춤 앱)로 연결 확인 (2026-12-12). 요청 때 `@`로 꼭 불러야 함 | 스킬 10개의 가벼운 판 zip 업로드(릴리스 `teachwright-gemini-web.zip`, 한글 파일은 못 만들고 내용을 표·글로 냄), 시험 전 |
| 그 밖의 에이전트 (Cursor 등) | 설정 예시 제공, 시험 전 | Agent Skills 표준 폴더 |

## 양식 고르기

슬라이드 디자인 990종(108묶음)과 학습지 틀 25종, 컬러 디자인 12종, 4세대 디자인 244종을 이름으로 고를 수 있습니다. 요청에 "디자인은 \"칠판\"으로", "틀은 \"개념 정리 노트형\"으로"처럼 이름을 넣으면 되고, 말하지 않으면 과목·주제에 맞는 것으로 만든 뒤 쓴 이름과 다른 후보 3개를 알려 줍니다. 그림으로 보려면 [양식 갤러리](docs/gallery/README.md)를 보세요.

## 문서

| 읽을 것 | 문서 |
|---|---|
| 🚀 처음 설치 | [5분 설치 안내](docs/guide/quick-start.md) · [설치와 업데이트](docs/guide/install.md) |
| 📘 교사용 안내 | [교사용 안내](docs/guide/README.md) · [사용법](docs/guide/usage.md) |
| 🔒 학생 정보 | [개인정보 1쪽 설명서](docs/guide/privacy.md) |
| 🏫 학교 양식 | [학교 양식 채우기 예시](docs/examples/school-forms/README.md) |
| 🔌 MCP 연결 | [MCP 연결 설정](packages/mcp/README.md) |
| 🧪 시험·조사 | [에이전트별 시험 결과](docs/research/agent-compat.md) · [포장 조사](docs/research/agent-packaging.md) |
| 🛠️ 개발 | [구조와 설계 결정](docs/design.md) · [기여 방법](CONTRIBUTING.md) |

## 지키는 원칙

- 📌 **근거를 밝힙니다.** 성취기준을 인용할 때마다 고시 번호와 데이터 출처를 붙입니다.
- 🧾 **원문과 해석을 나눕니다.** AI가 만든 해석은 원문과 구분해 표시하고, 교사가 검수했는지 밝힙니다.
- 🔒 **학생 개인정보를 다루지 않습니다.** 실명이나 연락처가 든 자료가 오면 작업을 멈추고 지우도록 안내합니다.
- ✍️ **AI가 만든 것은 초안입니다.** 검토와 최종 제출은 교사가 합니다.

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

## 라이선스

코드는 [MIT](LICENSE), 교육과정 데이터는 CC BY 4.0입니다. 다만 성취수준 데이터에는 둘 다 적용되지 않습니다. 데이터 출처와 이 예외, 그림 묶음·디자인 파일의 저작자, 글꼴 라이선스는 [NOTICE.md](NOTICE.md)에 있습니다.

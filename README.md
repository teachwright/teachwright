<p align="center">
  <img src="docs/assets/readme/logo.svg" width="88" height="88" alt="Teachwright 로고">
</p>

<h1 align="center">Teachwright</h1>

<p align="center">
  교육과정 MCP와 교사용 스킬을 Claude, ChatGPT, Gemini, Codex 같은 여러 AI 에이전트에서 똑같이 쓰게 하는 오픈소스 도구 모음
</p>

<p align="center">
  <a href="docs/guide/quick-start.md"><b>시작하기</b></a> &nbsp;·&nbsp;
  <a href="docs/gallery/README.md"><b>양식 갤러리</b></a> &nbsp;·&nbsp;
  <a href="#문서"><b>문서</b></a> &nbsp;·&nbsp;
  <a href="#교육과정-mcp"><b>MCP</b></a>
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/%EC%BD%94%EB%93%9C-MIT-2f5bd3" alt="코드 라이선스 MIT"></a>
  <a href="NOTICE.md"><img src="https://img.shields.io/badge/%EB%8D%B0%EC%9D%B4%ED%84%B0-CC%20BY%204.0-2f5bd3" alt="데이터 라이선스 CC BY 4.0"></a>
  <a href="https://github.com/teachwright/teachwright/actions/workflows/test.yml"><img src="https://github.com/teachwright/teachwright/actions/workflows/test.yml/badge.svg?branch=main" alt="시험(CI) 상태"></a>
  <img src="https://img.shields.io/badge/%EC%83%81%ED%83%9C-v0.1.0%20%EA%B0%9C%EB%B0%9C%20%EC%A4%91-e07a2f" alt="상태: v0.1.0 개발 중">
</p>

<br>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/readme/showcase-dark.webp">
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/readme/showcase-light.webp">
  <img src="docs/assets/readme/showcase-light.webp" width="100%" alt="같은 수업(중2 과학 광합성)으로 만든 수업 슬라이드 3종과 학습지 4종">
</picture>

<p align="center"><sub>같은 수업(중2 과학 「광합성」)으로 만든 수업 슬라이드 3종과 학습지 4종. 더 많은 양식은 <a href="docs/gallery/README.md">양식 갤러리</a>에 있습니다.</sub></p>

<br>

> Open-source curriculum MCP server and teacher skills that work across AI agents (Claude, Codex, and any agent supporting MCP or Agent Skills). Korea is the first country pack.

- 상태: v0.1.0 개발 중 (아직 배포 전)
- 라이선스: 코드 MIT, 교육과정 데이터 CC BY 4.0 (`NOTICE.md`)

## 무엇을 하나

<table>
  <tr>
    <td width="50%" valign="top"><b>교육과정 MCP</b><br>2022 개정 성취기준과 성취수준을 찾고 점검합니다. 모든 답에 고시 출처가 붙습니다.<br><sub><code>packages/mcp</code> · <code>packages/curriculum</code> · <code>data/kr</code></sub></td>
    <td width="50%" valign="top"><b>슬라이드 엔진</b><br>덱 JSON을 디자인 990종 중 하나로 그린 HTML 발표 자료로 만듭니다. 인터넷 없이 돌아갑니다.<br><sub><code>packages/slides</code></sub></td>
  </tr>
</table>

**교사용 스킬 10개.** 한글(hwpx) 파일로 만듭니다(수업 PPT는 .pptx·HTML). <sub>`skills/` · `shared/`</sub>

<table>
  <tr>
    <td width="50%" valign="top"><b>단원 설계</b><br><sub>백워드 설계로 단원 설계서 · <code>unit-design</code></sub></td>
    <td width="50%" valign="top"><b>수업지도안</b><br><sub>약안·세안, 공개수업용 지도안 · <code>lesson-plan</code></sub></td>
  </tr>
  <tr>
    <td valign="top"><b>수업 PPT</b><br><sub>설명·확인·연습이 이어지는 수업 슬라이드 · <code>class-slides</code></sub></td>
    <td valign="top"><b>학습지</b><br><sub>학생용·교사용 학습지와 활동지 · <code>worksheet</code></sub></td>
  </tr>
  <tr>
    <td valign="top"><b>수행평가 채점기준표</b><br><sub>과제의 채점 기준표(루브릭) · <code>rubric</code></sub></td>
    <td valign="top"><b>시험 문항</b><br><sub>문항, 정답·해설, 문항정보표 · <code>assessment-items</code></sub></td>
  </tr>
  <tr>
    <td valign="top"><b>교과진도평가계획</b><br><sub>한 과목 한 학기 진도·평가 계획 · <code>course-plan</code></sub></td>
    <td valign="top"><b>세특</b><br><sub>교과 세부능력 및 특기사항 초안 · <code>subject-record</code></sub></td>
  </tr>
  <tr>
    <td valign="top"><b>창체</b><br><sub>창의적 체험활동 특기사항 초안 · <code>activity-record</code></sub></td>
    <td valign="top"><b>행특</b><br><sub>행동특성 및 종합의견 초안 · <code>behavior-record</code></sub></td>
  </tr>
</table>

## 빠른 시작

```text
# 1. 웹 앱(ChatGPT·Gemini 등)에 교육과정 도구 연결: 커넥터에 이 주소를 넣습니다
https://mcp.teachwright.dev/mcp

# 2. Claude Code에 스킬 10개와 교육과정 도구 설치 (v0.1.0에서 설치 확인)
claude plugin marketplace add teachwright/teachwright
claude plugin install teachwright@teachwright

# 3. 새 대화에서 확인
중학교 과학 광합성 성취기준 알려줘
```

claude.ai에서는 스킬 zip을 설정의 Skills에 올리고, 다른 에이전트는 릴리스 zip이나 플러그인으로 스킬을 넣습니다. 처음이면 [5분 설치 안내](docs/guide/quick-start.md)를, 자세한 방법은 [설치와 업데이트](docs/guide/install.md)를 보세요.

<details>
<summary><b>어떤 에이전트에서 쓰나</b> (에이전트별 시험 상태)</summary>

<br>

| 에이전트 | 교육과정 MCP | 스킬·플러그인 |
|---|---|---|
| Claude Code | 시험함 (2026-12-10) | Claude 플러그인 |
| Codex CLI | 시험함 (2026-12-10) | Codex 플러그인 |
| claude.ai | 원격 주소 `https://mcp.teachwright.dev/mcp` | 스킬 zip 업로드 |
| ChatGPT 웹·앱 | 원격 주소 연결 확인 (2026-12-10) | 플러그인 zip(릴리스 `teachwright-chatgpt-plugin.zip`, 약 25MB, 큰 그림 묶음 일부 제외) 업로드. 업로드는 시험 전 |
| Antigravity CLI (agy) | 시험함 (2026-12-10, 프로젝트 단위) | 플러그인(릴리스 `teachwright-antigravity.zip`을 풀어 폴더로 설치) 또는 프로젝트 `.agents/` 폴더. 시험함 |
| Gemini 웹 앱 | 커넥터(맞춤 앱)로 연결 확인 (2026-12-12). 요청 때 `@`로 꼭 불러야 함 | 스킬 10개의 가벼운 판 zip 업로드(릴리스 `teachwright-gemini-web.zip`, 한글 파일은 못 만들고 내용을 표·글로 냄), 시험 전 |
| 그 밖의 에이전트 (Cursor 등) | 설정 예시 제공, 시험 전 | Agent Skills 표준 폴더 |

</details>

## 교육과정 MCP

AI가 성취기준을 지어내지 않도록, 2022 개정 교육과정 원문을 도구로 내주는 MCP 서버입니다. 읽기만 하고, 모든 답에 출처(고시 번호, 데이터 출처, 라이선스)가 붙으며, 데이터에 없는 것은 없다고 답합니다.

### 연결하기

```text
https://mcp.teachwright.dev/mcp
```

인증 없이 쓰는 원격 주소입니다. 앱마다 붙이는 곳만 다릅니다.

| 앱 | 연결 방법 | 확인 |
|---|---|---|
| Claude (웹·데스크톱·앱) | 설정의 커넥터에서 사용자 지정 커넥터로 주소를 더합니다 | 확인 필요 |
| Claude Code | 플러그인을 설치하면 함께 연결됩니다. `/mcp`로 확인 | v0.1.0 플러그인으로 연결 확인 (2026-12-13) |
| ChatGPT (웹·앱) | **플러그인 → 추가 → 사용자 지정 MCP 서버 추가**, 인증 **없음** | 확인됨 (2026-12-10) |
| Gemini 웹 | **맞춤설정 → 커넥터 → + 맞춤**. 요청할 때 `@`로 **Teachwright 교육과정**을 불러야 씁니다 | 확인됨 (2026-12-12) |
| Codex | 플러그인을 설치하면 함께 연결됩니다 | v0.1.0 플러그인 설치 확인 (2026-12-13). 대화 속 도구 호출은 시험 전 |

<details>
<summary><b>로컬 서버로 붙이기</b> (Claude Code·Codex, 2026-12-10 시험함)</summary>

<br>

저장소를 받아 `npm install && npm run build` 한 뒤, `/절대/경로`를 저장소 위치로 바꿉니다.

```bash
# Claude Code
claude mcp add --transport stdio --scope user teachwright -- node /절대/경로/packages/mcp/dist/cli.js

# Codex
codex mcp add teachwright -- node /절대/경로/packages/mcp/dist/cli.js
```

</details>

메뉴 이름은 앱 판과 요금제에 따라 다를 수 있습니다. 단계별 그림과 업데이트·지우기는 [설치와 업데이트](docs/guide/install.md), 로컬 서버 설정은 [MCP 연결 설정](packages/mcp/README.md)에 있습니다.

### 담긴 데이터

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/readme/data-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/readme/data-light.svg">
  <img src="docs/assets/readme/data-light.svg" width="640" alt="교육과정 MCP 데이터: 성취기준 5,167개(초 611, 중 714, 고 3,842), 성취수준 연결률 99.9%">
</picture>

| 데이터 | 범위 |
|---|---|
| 성취기준 | 5,167개 · 과목 323개(초 14, 중 24, 고 285) · 해설이 있는 성취기준 2,666개 |
| 성취수준 | 성취기준 5,161개에 연결(99.9%) · 수준별 문장 35,619개 · 영역별 성취수준 927개 |
| 핵심 아이디어 | 1,133개 (교육과정 내용 체계표 문장) |
| 교수·학습 및 평가 | 264개 과목의 '성취기준 적용 시 고려 사항', 교수·학습 방법, 평가 방법 (고시 원문) |
| 선수·후속 성취기준 | 1,742개 연결 (같은 교과 1,679개, 과목 사이 63개) · 수학·과학·국어·영어·사회 · 규칙으로 만든 참고용 |

숫자는 `data/kr/2022`에서 센 값입니다. 성취기준 원문은 교육부 고시, 성취수준은 한국교육과정평가원 자료이고 라이선스가 따로입니다(아래 [라이선스](#라이선스)).

### 도구 12개

| 하는 일 | 이렇게 물어보세요 |
|---|---|
| 낱말로 성취기준 찾기<br><sub><code>search_curriculum</code></sub> | "중학교 과학 광합성 성취기준 찾아 줘" |
| 코드로 원문·해설·핵심 아이디어 보기<br><sub><code>get_standard</code></sub> | "[9과12-03] 원문과 해설 보여 줘" |
| 과목 목록<br><sub><code>list_subjects</code></sub> | "고등학교 사회 교과 과목 목록 알려 줘" |
| 과목 하나의 성취기준을 영역별로<br><sub><code>get_subject</code></sub> | "중학교 수학 성취기준을 영역별로 정리해 줘" |
| 과목의 핵심 아이디어<br><sub><code>get_core_ideas</code></sub> | "초등 사회 핵심 아이디어가 뭐야?" |
| 단원 설계에 필요한 맥락을 한 번에<br><sub><code>get_unit_context</code></sub> | "중학교 과학 '식물과 에너지' 단원 설계 자료 모아 줘" |
| 교과진도평가계획에 필요한 과목 전체 맥락<br><sub><code>get_course_plan_context</code></sub> | "공통수학1 진도·평가 계획에 쓸 자료 정리해 줘" |
| 쓴 글이 성취기준과 이어지는지 점검<br><sub><code>check_alignment</code></sub> | "이 지도안이 [9과12-01]과 맞는지 봐 줘" |
| 성취수준(A~E) 문장<br><sub><code>get_achievement_levels</code></sub> | "[9과04-03]의 성취수준을 수준별로 보여 줘" |
| 문서 속 코드·문장을 원문과 대조<br><sub><code>check_document</code></sub> | "이 평가계획서에 틀린 성취기준 코드 있어?" |
| 활동 기록에서 성취수준 근거 찾기 (등급은 정하지 않음)<br><sub><code>find_level_evidence</code></sub> | "이 관찰 기록이 어느 수준 문장과 가까워?" |
| 선수·후속 성취기준<br><sub><code>find_prerequisites</code></sub> | "[9과04-03]을 배우기 전에 무엇을 배웠어?" |

### 구조

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/readme/architecture-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/readme/architecture-light.svg">
  <img src="docs/assets/readme/architecture-light.svg" width="640" alt="구조: 교사가 AI 앱에 요청하면, AI 앱이 원격(mcp.teachwright.dev, Cloudflare Worker) 또는 로컬 교육과정 MCP로 교육과정 데이터를 찾고, 스킬이 그 원문으로 hwpx·pptx 파일을 만든다">
</picture>

## 양식 고르기

슬라이드 디자인 990종(108묶음)과 학습지 틀 25종, 컬러 디자인 12종, 4세대 디자인 244종을 이름으로 고를 수 있습니다. 요청에 "디자인은 \"칠판\"으로", "틀은 \"개념 정리 노트형\"으로"처럼 이름을 넣으면 되고, 말하지 않으면 과목·주제에 맞는 것으로 만든 뒤 쓴 이름과 다른 후보 3개를 알려 줍니다. 그림으로 보려면 [양식 갤러리](docs/gallery/README.md)를 보세요.

## 문서

| 읽을 것 | 문서 |
|---|---|
| 처음 설치 | [5분 설치 안내](docs/guide/quick-start.md) · [설치와 업데이트](docs/guide/install.md) |
| 교사용 안내 | [교사용 안내](docs/guide/README.md) · [사용법](docs/guide/usage.md) |
| 학생 정보 | [개인정보 1쪽 설명서](docs/guide/privacy.md) |
| 학교 양식 | [학교 양식 채우기 예시](docs/examples/school-forms/README.md) |
| MCP 연결 | [MCP 연결 설정](packages/mcp/README.md) |
| 시험·조사 | [에이전트별 시험 결과](docs/research/agent-compat.md) · [포장 조사](docs/research/agent-packaging.md) |
| 개발 | [구조와 설계 결정](docs/design.md) · [기여 방법](CONTRIBUTING.md) |

## 지키는 원칙

- **근거를 밝힙니다.** 성취기준을 인용할 때마다 고시 번호와 데이터 출처를 붙입니다.
- **원문과 해석을 나눕니다.** AI가 만든 해석은 원문과 구분해 표시하고, 교사가 검수했는지 밝힙니다.
- **학생 개인정보를 다루지 않습니다.** 실명이나 연락처가 든 자료가 오면 작업을 멈추고 지우도록 안내합니다.
- **AI가 만든 것은 초안입니다.** 검토와 최종 제출은 교사가 합니다.

<details>
<summary><b>개발</b></summary>

<br>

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

</details>

## 바탕이 된 프로젝트

같은 저작자의 teacher-kit(Claude용 교사 스킬)과 Teachpod(HTML 슬라이드 앱)를 합쳐 새로 시작했습니다.

## 라이선스

코드는 [MIT](LICENSE), 교육과정 데이터는 CC BY 4.0입니다. 다만 성취수준 데이터에는 둘 다 적용되지 않습니다. 데이터 출처와 이 예외, 그림 묶음·디자인 파일의 저작자, 글꼴 라이선스는 [NOTICE.md](NOTICE.md)에 있습니다.

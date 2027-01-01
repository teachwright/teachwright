<p align="center">
  <img src="docs/assets/readme/logo.svg" width="88" height="88" alt="Teachwright 로고">
</p>

<h1 align="center">Teachwright</h1>

<p align="center">
  <b>한국어</b> &nbsp;·&nbsp; <a href="README.en.md">English</a>
</p>

<h3 align="center">한국의 학교 선생님들을 위해 만들었습니다</h3>

<p align="center">
  교육과정 MCP와 교사용 스킬을 Claude, ChatGPT, Gemini, Codex 같은 여러 AI 에이전트에서 똑같이 쓰게 하는 오픈소스 도구 모음
</p>

<p align="center">
  <a href="#설치"><b>설치</b></a> &nbsp;·&nbsp;
  <a href="docs/guide/call-skills.md"><b>스킬 부르는 법</b></a> &nbsp;·&nbsp;
  <a href="docs/gallery/README.md"><b>양식 갤러리</b></a> &nbsp;·&nbsp;
  <a href="#문서"><b>문서</b></a> &nbsp;·&nbsp;
  <a href="#교육과정-mcp"><b>MCP</b></a>
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/%EC%BD%94%EB%93%9C-MIT-2f5bd3" alt="코드 라이선스 MIT"></a>
  <a href="NOTICE.md"><img src="https://img.shields.io/badge/%EB%8D%B0%EC%9D%B4%ED%84%B0-CC%20BY%204.0-2f5bd3" alt="데이터 라이선스 CC BY 4.0"></a>
  <a href="https://github.com/teachwright/teachwright/actions/workflows/test.yml"><img src="https://github.com/teachwright/teachwright/actions/workflows/test.yml/badge.svg?branch=main" alt="시험(CI) 상태"></a>
  <img src="https://img.shields.io/badge/%EB%A6%B4%EB%A6%AC%EC%8A%A4-v1.2.1-e07a2f" alt="릴리스 v1.2.1">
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

- 상태: v1.2.1 ([릴리스 노트](https://github.com/teachwright/teachwright/releases/tag/v1.2.1))
- teacher-kit을 쓰셨다면: [teacher-kit에서 옮겨 오기](docs/guide/teacher-kit.md) · [사이트에서 보기](https://teachwright.dev/install#teacher-kit)
- 라이선스: 코드 MIT, 교육과정 데이터 CC BY 4.0 (`NOTICE.md`)

## 무엇을 하나

<table>
  <tr>
    <td width="50%" valign="top"><b>교육과정 MCP</b><br>2022 개정 성취기준과 성취수준을 찾고 점검합니다. 모든 답에 고시 출처가 붙습니다.<br><sub><code>packages/mcp</code> · <code>packages/curriculum</code> · <code>data/kr</code></sub></td>
    <td width="50%" valign="top"><b>슬라이드 엔진</b><br>덱 JSON을 디자인 990종 중 하나로 그린 HTML 발표 자료로 만듭니다. 인터넷 없이 돌아갑니다.<br><sub><code>packages/slides</code></sub></td>
  </tr>
</table>

**교사용 스킬 10개.** 한글(hwpx) 파일로 만듭니다(수업 PPT는 .pptx·HTML, 세특·창체·행특은 대화 글). <sub>`skills/` · `shared/`</sub>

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
    <td valign="top"><b>세특</b><br><sub>교과 세부능력 및 특기사항 쓰기와 초안 고치기 · <code>subject-record</code></sub></td>
  </tr>
  <tr>
    <td valign="top"><b>창체</b><br><sub>창의적 체험활동 특기사항 쓰기와 초안 고치기 · <code>activity-record</code></sub></td>
    <td valign="top"><b>행특</b><br><sub>행동특성 및 종합의견 쓰기와 초안 고치기 · <code>behavior-record</code></sub></td>
  </tr>
</table>

**스킬은 먼저 골라 부르세요.** 짧게만 부탁하면 스킬을 건너뛰고 답하기도 합니다. 앱마다 고르는 순서와 복사해 쓸 문장은 [스킬 부르는 법](docs/guide/call-skills.md)에 있습니다.

### 시험지 예시

정기고사 문제를 자료와 그림이 있는 수능형으로 냅니다. 시험지 겉모습은 학교 원안지 그대로입니다.

<table>
  <tr>
    <td width="50%"><img src="docs/assets/readme/exam-1.webp" width="100%" alt="시험지 예시 1쪽: 학교 원안지 머리 표 아래에 강연 장면, 편지, 해설사와 게시판이 든 문항"></td>
    <td width="50%"><img src="docs/assets/readme/exam-2.webp" width="100%" alt="시험지 예시 2쪽: 칠판 앞 토의 장면, 신문, 표, 두 학생의 대화가 든 문항"></td>
  </tr>
</table>

<p align="center"><sub>예시로 만든 통합사회 13문항 시험지의 1쪽과 2쪽입니다. 한글 2014에서 열어 뽑았습니다.</sub></p>

- **자료 틀 13가지.** 칠판, 전자칠판, 스크린, 신문, 포스터, 편지, 안내장, 보고서, 검색 화면, 휴대폰, 게시판, 카드, 책 모양에 자료를 담습니다.
- **장면과 그림 155장.** 설명, 토의, 강연 장면을 말풍선과 함께 넣습니다. 교사와 학생, 역사 인물, 실험 기구, 소품 그림이 들어 있습니다.
- **난이도를 먼저 묻기.** 정기고사는 만들기 전에 쉽게, 보통, 어렵게, 직접 정하기 가운데 무엇으로 할지 묻습니다.
- **한글에서 바로 고치기.** 글을 고치면 칸과 말풍선이 함께 커집니다.
- **한 벌 안에서 겹치지 않기.** 같은 인물, 장면, 틀이 겹치면 시험지를 만들지 않고 문항 번호를 알려 줍니다. 겹친 문항을 바꿔 다시 만듭니다.

그림과 틀은 스크립트를 돌릴 수 있는 앱에서 됩니다. Claude Code에서 시험지를 만들어 한글 2014에서 열고 고쳐 보았습니다. 다른 앱과 다른 한글 버전은 시험 전입니다. Gemini 웹 앱과 교육과정 도구로 만드는 시험지에는 아직 없습니다.

### 생기부 예시

세특, 창체, 행특을 새로 쓰고, 이미 써 둔 초안도 고칩니다. 선생님이 적은 사실만 씁니다.

- **초안 고치기.** 써 둔 글을 붙이고 "다듬어 줘"라고 하면 사실은 그대로 두고 문장만 고칩니다.
- **행발 마무리.** 여러 장면을 묶어 어떤 학생인지로 글을 맺습니다. 앞에서 한 말을 되풀이하지 않습니다.
- **근거 구절과 바꾼 곳 표.** 평가하는 말마다 근거가 된 구절을 보여 주고, 말만 다듬은 곳까지 바꾼 곳과 까닭을 표로 알려 줍니다.
- **공동교육과정은 초안 그대로.** 공동교육과정과 학교 밖 교육 내용은 고치지 않고, 고칠 점이 보이면 알려만 줍니다.

**고치기 전**

> 차분하고 생각이 깊은 학생으로 학급 토의에서 의견이 갈리면 양쪽의 말을 끝까지 듣고 공통점을 칠판 한쪽에 적어 두며, 전학 온 친구에게 교실 이동 시간표를 그려 주고 첫 주 동안 함께 이동하는 등 따뜻한 마음을 지님. 과학 실험에서 결과가 예상과 다르게 나오면 조건을 하나씩 바꾸어 다시 해 보고, 바꾼 조건을 실험 공책에 표로 남김. 학급 텃밭의 상추가 시들자 물 주는 시간을 아침으로 옮기자고 하고 당번표를 새로 만들었으며, 방학에도 일주일에 한 번 나와 텃밭을 돌봄.

**고친 뒤**

> 학급 토의에서 의견이 갈리면 양쪽의 말을 차분히 끝까지 듣고 공통점을 칠판 한쪽에 적어 둠. 친구에게 교실 이동 시간표를 그려 주고 첫 주 동안 함께 이동하며 따뜻한 마음을 보여 줌. 과학 실험에서 결과가 예상과 다르게 나오면 조건을 하나씩 바꾸어 다시 실험하고 바꾼 조건을 실험 공책에 표로 남김. 학급 텃밭의 상추가 시들자 물 주는 시간을 아침으로 옮기자고 제안하고 당번표를 새로 만듦. 방학에도 일주일에 한 번 나와 텃밭을 돌봄. 주변을 세심하게 살피고 필요한 일을 찾아 실천하는 생각 깊은 학생임.

**바꾼 곳**

| 초안 | 고친 글 | 까닭 |
|---|---|---|
| 양쪽의 말을 끝까지 듣고 | 양쪽의 말을 차분히 끝까지 듣고 | 차분한 태도를 토의 장면에 담음 |
| 조건을 하나씩 바꾸어 다시 해 보고 | 조건을 하나씩 바꾸어 다시 실험하고 | 반복한 행동을 분명히 함 |
| 아침으로 옮기자고 하고 | 아침으로 옮기자고 제안하고 | 학생의 제안을 분명히 함 |
| (다른 학생을 설명한 말)에게 | 친구에게 | 친구의 이력을 드러내는 표현을 덜어 냄 |
| 차분하고 생각이 깊은 학생으로 | (다른 자리로 옮김) | 말만 다듬음 |
| 두며, | 둠 | 말만 다듬음 |
| 이동하는 등 | 이동하며 | 말만 다듬음 |
| 지님 | 보여 줌 | 도구가 찾은 곳임. 뜻이 같은지 보아 주세요 |
| 만들었으며, | 만듦 | 말만 다듬음 |
| (없음) | 주변을 세심하게 살피고 필요한 일을 찾아 실천하는 생각 깊은 학생임 | 도구가 찾은 곳임. 더한 글이 맞는지 보아 주세요 |

지어낸 학생의 초안을 Codex에서 행특 스킬로 고친 답입니다(2027-01-01). 264자(638바이트)에서 282자(684바이트)가 됐습니다. 표는 같은 글을 1.2.1 도구로 다시 점검한 것입니다. 고친 글도 초안입니다. 선생님이 본 사실과 맞는지 확인하고 고쳐서 입력해 주세요.

## 설치

<!-- install-guide:start · packages/website/src/install-guide.mjs 에서 만듭니다. 고칠 때는 그 파일을 고치고 npm run guide:sync -w packages/website -->
**내 앱에서 무엇이 되나요?**

| 앱 | 데이터 도구 | 스킬 | 한글 파일 |
|---|:---:|:---:|:---:|
| Claude 웹 | O | O | O |
| Claude 데스크톱 앱 | O | O | O |
| Claude Code | O | O | O |
| ChatGPT 웹 | O | O | O |
| ChatGPT 데스크톱 앱 | O | O | O |
| Codex | O | O | O |
| Gemini 웹 | O | O | O |
| Gemini 데스크톱 앱 | O | O | O |
| Antigravity | O | O | O |

O 됨

- Gemini에서 교과진도평가계획과 단원 설계는 한글 파일 대신 글과 표로 나옵니다.
- **ChatGPT 웹**: 스킬을 먼저 골라 부르세요. 입력칸에 `@`와 스킬 이름(예: `@behavior`)을 쳐서 목록에서 고른 뒤 부탁합니다. 고르지 않으면 스킬을 건너뛰고 답할 수 있습니다. 「Instant」에서는 스킬이 제대로 돌지 않습니다. 10개 중 3개로 시험했습니다.
- **Claude·ChatGPT·Gemini 웹의 한글 파일**: 데이터 도구를 붙이면 링크로 받습니다.
- **Gemini**: 먼저 호출하고 일을 시키세요. 새 대화의 입력칸에 `@`와 스킬 이름(예: `@rubric`)을 쳐서 목록에서 스킬을 고르고, 이어서 `@Teach`를 쳐서 **Teachwright**를 고른 뒤 부탁합니다. 부르지 않으면 빈 파일이 나오거나 성취기준이 틀릴 수 있습니다.
- **Gemini 데스크톱 앱**: 지도안과 채점 기준표로 확인했습니다.

**스킬은 먼저 골라 부르세요.** 앱마다 고르는 순서와 복사해 쓸 문장은 [스킬 부르는 법](docs/guide/call-skills.md)에 있습니다.

**어떤 앱을 쓰세요?** 앱 이름을 누르면 저장소의 [설치와 업데이트](docs/guide/install.md) 문서에서 그 앱 설치 순서로 갑니다. 복사 단추가 있는 화면은 [teachwright.dev 설치 안내](https://teachwright.dev/install)에도 있습니다.

| 쓰는 앱 | 설치 방법 |
|---|---|
| [Claude](docs/guide/install.md#1-claudeai-웹-데스크톱-앱) · claude.ai 웹 · 데스크톱 앱 | 스킬 zip을 설정의 Skills에 올리기 · 커넥터에 데이터 도구 주소 넣기 |
| [ChatGPT](docs/guide/install.md#9-1-chatgpt-웹-chatgptcom) · 웹 (chatgpt.com) | 설정에 데이터 도구 주소 붙여넣기 · (선택) 스킬 zip 올리기 |
| [ChatGPT](docs/guide/install.md#9-2-chatgpt-데스크톱-앱) · 데스크톱 앱 (Windows · macOS) | 웹에서 데이터 도구를 연결한 뒤 앱에서 쓰기 |
| [Gemini](docs/guide/install.md#8-gemini-웹-앱-geminigooglecom) · 웹 (gemini.google.com) | 커넥터에 주소 + 가벼운 판 스킬 zip 올리기 |
| [Claude Code](docs/guide/install.md#2-claude-code-플러그인) · 터미널 | 명령 두 줄로 플러그인 설치 |
| [Codex](docs/guide/install.md#3-codex-openai) · 터미널 (Codex CLI) | 명령 두 줄로 플러그인 설치 |
| [Antigravity](docs/guide/install.md#7-antigravity-agy-cli) · 터미널 (agy CLI) | zip을 풀어 폴더째 플러그인 설치 |

내려받는 파일은 [v1.2.1 릴리스](https://github.com/teachwright/teachwright/releases/tag/v1.2.1)에 있습니다.

<details>
<summary><b>업데이트·지우기</b></summary>

| 앱 | 업데이트 | 지우기 |
|---|---|---|
| Claude | 새 zip을 받아 **설정 → Skills → 스킬 이름 → ⋯ → 교체**로 같은 이름의 zip을 올립니다. | **Skills** 목록에서 스위치를 끄면 쓰지 않습니다. 완전히 지우는 메뉴는 시험하지 않았습니다. (시험 전) |
| ChatGPT | 데이터 도구는 서버 쪽에서 새 판으로 바뀝니다. 새 도구가 생기면(예: 2026-12-13 학습지·채점 기준표·수업지도안·시험지 한글 파일) **설정 → 플러그인 → Teachwright → 도구 새로 고침**을 한 번 눌러야 보입니다. | 플러그인 목록에서 Teachwright를 지웁니다. (시험 전) |
| ChatGPT | 데이터 도구는 서버 쪽에서 새 판으로 바뀝니다. 데스크톱 앱에서 따로 할 일이 있는지는 도움말에 없습니다. (시험 전) | 데스크톱 앱에서 연결을 지우는 방법은 도움말에 따로 없습니다. (시험 전) |
| Gemini | 스킬: 스킬 카드 메뉴의 **기능 바꾸기**로 새 zip을 올립니다. 지우지 않아도 됩니다. (시험함 2027-01-01)<br>데이터 도구: 할 일이 없습니다. 서버 쪽에서 새 판으로 바뀝니다. | 스킬: **맞춤설정 → 스킬**의 카드 메뉴에서 삭제합니다. (시험함 2026-12-12)<br>데이터 도구: **맞춤설정 → 커넥터**에서 맞춤 앱을 지웁니다. (시험 전) |
| Claude Code | `claude plugin marketplace update teachwright` 뒤 `claude plugin update teachwright@teachwright`를 하고 다시 시작합니다. (시험함 2027-01-01) | 터미널에서 `claude plugin uninstall teachwright@teachwright`를 입력합니다. (시험함 2026-12-26) |
| Codex | `codex plugin marketplace upgrade`를 하고 새 세션을 엽니다. (시험함 2027-01-01) | `codex plugin remove teachwright@teachwright`를 먼저 하고 `codex plugin marketplace remove teachwright`를 합니다. 데이터 도구를 따로 연결했다면 `codex mcp remove teachwright`도 합니다. 둘째 명령만 하면 플러그인 파일과 설정이 남습니다. (시험함 2026-12-26) |
| Antigravity | 새 zip을 풀어 같은 `agy plugin install`을 다시 합니다. (시험함 2026-12-26) | `agy plugin uninstall teachwright` (시험함 2026-12-10) |

</details>
<!-- install-guide:end -->

가장 짧은 길 (개발 도구를 쓰는 분):

```text
# 웹 앱(ChatGPT·Gemini)에 교육과정 데이터 도구 연결: 커넥터에 이 주소를 넣습니다
https://mcp.teachwright.dev/mcp

# Claude Code에 스킬 10개와 데이터 도구 설치
claude plugin marketplace add teachwright/teachwright
claude plugin install teachwright@teachwright
```

그림이 든 단계별 기록과 Codex 스킬 폴더·로컬 서버 같은 다른 길은 [설치와 업데이트](docs/guide/install.md)에 있습니다.

## 교육과정 MCP

AI가 성취기준을 지어내지 않도록, 2022 개정 교육과정 원문을 도구로 내주는 MCP 서버입니다. 읽기만 하고, 모든 답에 출처(고시 번호, 데이터 출처, 라이선스)가 붙으며, 데이터에 없는 것은 없다고 답합니다.

### 연결하기

```text
https://mcp.teachwright.dev/mcp
```

인증 없이 쓰는 원격 주소입니다. 앱마다 붙이는 곳만 다릅니다.

| 앱 | 연결 방법 | 확인 |
|---|---|---|
| Claude (웹·데스크톱 앱) | 설정의 커넥터에서 사용자 지정 커넥터로 주소를 더합니다 | 웹과 데스크톱 앱에서 확인됨 (2026-12-26) |
| Claude Code | 플러그인을 설치하면 함께 연결됩니다. `/mcp`로 확인 | 연결 확인 (2026-12-26) |
| ChatGPT (웹) | **플러그인 → 추가 → 사용자 지정 MCP 서버 추가**, 인증 **없음** | 확인됨 (2026-12-10, 한글 파일 도구는 2026-12-13) |
| ChatGPT (데스크톱 앱) | 웹에서 먼저 연결한 뒤 앱에서 씁니다 | 성취기준 찾기와 지도안 한글 파일 확인됨 (2026-12-26) |
| Gemini 웹 | **맞춤설정 → 커넥터 → + 맞춤**. **먼저 호출하고 일을 시킵니다.** 스킬을 올렸으면 `@`로 스킬을 고르고, 이어서 `@Teach`로 Teachwright를 고릅니다. 부르지 않으면 Gemini가 한글 파일을 직접 만들어 빈 파일이 나올 수 있습니다 | 웹에서 학습지·지도안·채점 기준표·시험지, 데스크톱 앱에서 지도안·채점 기준표 한글 파일 확인됨 (2026-12-26) |
| Codex | 플러그인을 설치하면 함께 연결됩니다 | 도구 16개 확인 (2026-12-26) |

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

### 이렇게 부르세요

<!-- call-words:start · packages/mcp/src/call-words.ts 에서 만듭니다. 고칠 때는 그 파일을 고치고 npm run guide:sync -w packages/website -->
첫마디를 부르는 말로 시작하면 알맞은 도구가 불립니다. 스킬을 설치했다면 학습지·수행평가·지도안·문항은 스킬이 먼저 받습니다.

| 부르는 말 | 예시 | 결과 |
|---|---|---|
| `성취기준:` | 성취기준: 중2 과학 광합성 | 성취기준 코드와 원문, 출처 |
| `성취수준:` | 성취수준: [9과12-01] | 수준별(A~E) 문장과 출처 |
| `점검:` | 점검: (지도안이나 평가계획 글 붙여 넣기) | 틀린 코드, 원문과 다른 문장이 있는 곳 |
| `학습지:` | 학습지: 중2 과학 광합성 1차시 | 학습지 한글 파일 링크 |
| `수행평가:` | 수행평가: 중2 과학 광합성 탐구 보고서 | 채점 기준표 한글 파일 링크 |
| `지도안:` | 지도안: 중2 과학 광합성 1차시 | 수업지도안 한글 파일 링크 |
| `문항:` | 문항: 중2 과학 광합성 형성평가 5문항 | 시험지와 정답·해설 한글 파일 링크 |

Claude Code와 Codex에서 시험했습니다. ChatGPT는 시험 전입니다.
<!-- call-words:end -->

### 담긴 데이터

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/readme/data-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/readme/data-light.svg">
  <img src="docs/assets/readme/data-light.svg" width="640" alt="교육과정 MCP 데이터: 성취기준 5,167개(초 611, 중 714, 고 3,842), 성취수준 연결률 99.9%">
</picture>

| 데이터 | 범위 |
|---|---|
| 성취기준 | 5,167개 · 과목 327개(초 13, 중 24, 고 290) · 해설이 있는 성취기준 2,670개 |
| 성취수준 | 성취기준 5,161개에 연결(99.9%) · 수준별 문장 35,619개 · 영역별 성취수준 927개 |
| 핵심 아이디어 | 1,133개 (교육과정 내용 체계표 문장) |
| 교수·학습 및 평가 | 268개 과목의 '성취기준 적용 시 고려 사항', 교수·학습 방법, 평가 방법 (고시 원문) |
| 선수·후속 성취기준 | 1,757개 연결 (같은 교과 1,694개, 과목 사이 63개) · 수학·과학·국어·영어·사회 · 규칙으로 만든 참고용 |

숫자는 `data/kr/2022`에서 센 값입니다. 성취기준 원문은 교육부 고시, 성취수준은 한국교육과정평가원 자료이고 라이선스가 따로입니다(아래 [라이선스](#라이선스)).

### 도구 12개

로컬 서버([저장소를 받아 빌드](#연결하기))와 원격 주소에 모두 있는 교육과정 도구입니다. 원격 주소(`https://mcp.teachwright.dev/mcp`)에는 학습지·채점 기준표·수업지도안·시험지를 한글 파일로 만드는 도구 4개가 더 있어 모두 16개입니다.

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
| 스킬 부르기 | [스킬 부르는 법](docs/guide/call-skills.md) |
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

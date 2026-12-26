# 설치와 업데이트

Teachwright는 쓰시는 앱에 따라 받는 것(교육과정 데이터 도구 · 스킬 · 한글 파일 만들기)과 설치 방법이 다릅니다. 아래 표에서 앱을 고르면 [teachwright.dev 설치 안내](https://teachwright.dev/install)의 그 앱 절로 갑니다. 이 문서에는 그림이 든 단계별 기록과 시험 기록을 자세히 적었습니다(1절 claude.ai · 2절 Claude Code · 3절 Codex · 4절 그 밖의 에이전트 · 7절 Antigravity · 8절 Gemini · 9절 ChatGPT). teacher-kit을 쓰고 계셨다면 [11절 옮겨 오기](#11-teacher-kit에서-옮겨-오기)를 보세요.

<!-- install-guide:start · packages/website/src/install-guide.mjs 에서 만듭니다. 고칠 때는 그 파일을 고치고 npm run guide:sync -w packages/website -->
**내 앱에서 무엇이 되나요?**

| | 웹 | 데스크톱 앱 | 모바일 앱 | CLI (터미널) |
|---|---|---|---|---|
| **Claude** | **웹**<sup>1</sup><br>데이터 도구 ✓ 됨<br>스킬 ✓ 됨<br>한글 파일 ✓ 됨 | **데스크톱 앱**<sup>2</sup><br>데이터 도구 ○ 공식 안내<br>스킬 ? 시험 전<br>한글 파일 ? 시험 전 | **모바일 앱**<sup>2</sup><br>데이터 도구 ? 시험 전<br>스킬 ? 시험 전<br>한글 파일 ? 시험 전 | **Claude Code**<br>데이터 도구 ✓ 됨<br>스킬 ✓ 됨<br>한글 파일 ✓ 됨 |
| **ChatGPT** | **웹**<sup>3</sup><br>데이터 도구 ✓ 됨<br>스킬 ✓ 됨<br>한글 파일 ✓ 됨 | **데스크톱 앱**<sup>4</sup><br>데이터 도구 ✓ 됨<br>스킬 ○ 공식 안내<br>한글 파일 ? 시험 전 | **모바일 앱**<sup>4</sup><br>데이터 도구 — 안 됨<br>스킬 ? 시험 전<br>한글 파일 ? 시험 전 | **Codex**<br>데이터 도구 ✓ 됨<br>스킬 ✓ 됨<br>한글 파일 ✓ 됨 |
| **Gemini** | **웹**<sup>5</sup><br>데이터 도구 ✓ 됨<br>스킬 △ 일부<br>한글 파일 — 안 됨 | **데스크톱 앱**<sup>6</sup><br>데이터 도구 — 안 됨<br>스킬 ○ 공식 안내<br>한글 파일 ? 시험 전 | **모바일 앱**<sup>6</sup><br>데이터 도구 ○ 공식 안내<br>스킬 ○ 공식 안내<br>한글 파일 ? 시험 전 | **Antigravity**<br>데이터 도구 ✓ 됨<br>스킬 ✓ 됨<br>한글 파일 ✓ 됨 |

✓ 됨(직접 시험함) · △ 일부(직접 시험함, 일부만 됨) · ○ 공식 안내(회사 도움말에는 된다고 적혀 있고 직접 시험은 전) · ? 시험 전(아직 모름) · — 안 됨(시험 결과나 회사 도움말에서 안 됨)

1. **Claude 웹**: 한글 파일은 데이터 도구(커넥터)를 붙이면 받기 링크로 받습니다.
2. **Claude 앱**: 도움말은 사용자 지정 커넥터를 데스크톱 앱에서 쓸 수 있다고 안내합니다. 모바일 앱에서 되는지는 분명히 적혀 있지 않습니다. [공식 도움말 1](https://support.claude.com/en/articles/11175166) [공식 도움말 2](https://support.claude.com/en/articles/11176164)
3. **ChatGPT 웹**: 스킬은 생각 단계를 「높음」으로 올려야 됩니다. 스킬 10개 가운데 학습지와 수업지도안 두 개로 시험했습니다.
4. **ChatGPT 앱**: 데이터 도구는 웹에서 연결한 뒤 데스크톱 앱에서 씁니다(2026-12-26 확인). 도움말은 스킬을 데스크톱 앱에서 쓸 수 있다고 안내합니다. 모바일 앱에서는 데이터 도구를 연결할 수 없습니다. [공식 도움말 1](https://learn.chatgpt.com/docs/build-skills) [공식 도움말 2](https://help.openai.com/en/articles/12584461)
5. **Gemini 웹**: 스킬은 스크립트와 한글 양식을 뺀 가벼운 판입니다. 한글 파일 대신 표와 글로 답합니다.
6. **Gemini 앱**: 도움말은 데이터 도구를 웹에서 붙인 뒤 모바일 앱에서도 쓸 수 있고, 스킬은 Mac 앱과 모바일 앱에서 쓸 수 있다고 안내합니다. 올린다면 가벼운 판을 쓰세요. [공식 도움말 1](https://support.google.com/gemini/answer/17209137) [공식 도움말 2](https://support.google.com/gemini/answer/17094296)

**어떤 앱을 쓰세요?** 앱 이름을 누르면 [teachwright.dev 설치 안내](https://teachwright.dev/install)의 그 앱 설치 순서로 갑니다. 앱마다 **필요한 것 → 설치 순서(복사 단추) → 설치 확인 → 자주 막히는 곳**을 같은 틀로 적었습니다.

| 쓰는 앱 | 설치 방법 | 데이터 도구 | 스킬 | 한글 파일 | 시험 |
|---|---|---|---|---|---|
| [Claude](https://teachwright.dev/install#claude-web) · claude.ai 웹 · 데스크톱 앱 | 스킬 zip을 설정의 Skills에 올리기 · 커넥터에 데이터 도구 주소 넣기 | ✓ 됨 | ✓ 됨 | ✓ 됨 | 2026-12-26 |
| [ChatGPT](https://teachwright.dev/install#chatgpt) · 웹 (chatgpt.com) | 설정에 데이터 도구 주소 붙여넣기 · (선택) 스킬 zip 올리기 | ✓ 됨 | ✓ 됨 | ✓ 됨 | 2026-12-26 |
| [ChatGPT](https://teachwright.dev/install#chatgpt-desktop) · 데스크톱 앱 (Windows · macOS) | 웹에서 데이터 도구를 연결한 뒤 앱에서 쓰기 | ✓ 됨 | ? 시험 전 | ? 시험 전 | 2026-12-26 |
| [Gemini](https://teachwright.dev/install#gemini) · 웹 (gemini.google.com) | 커넥터에 주소 + 가벼운 판 스킬 zip 올리기 | ✓ 됨 | △ 가벼운 판 | — 안 됨 | 2026-12-12 |
| [Claude Code](https://teachwright.dev/install#claude-code) · 터미널 | 명령 두 줄로 플러그인 설치 | ✓ 됨 | ✓ 됨 | ✓ 됨 | 2026-12-26 |
| [Codex](https://teachwright.dev/install#codex) · 터미널 (Codex CLI) | 명령 두 줄로 플러그인 설치 | ✓ 됨 | ✓ 됨 | ✓ 됨 | 2026-12-26 |
| [Antigravity](https://teachwright.dev/install#antigravity) · 터미널 (agy CLI) | zip을 풀어 폴더째 플러그인 설치 | ✓ 됨 | ✓ 됨 | ✓ 됨 | 2026-12-10 |

✓ 됨 · △ 가벼운 판 · ? 시험 전 · — 안 됨. 「△ 가벼운 판」은 스크립트·한글 양식을 뺀 스킬입니다. 내려받는 파일은 [v1.1.0 릴리스](https://github.com/teachwright/teachwright/releases/tag/v1.1.0)에 있습니다. 적힌 내용은 직접 시험한 것과 회사 공식 도움말에 있는 것뿐입니다.

<details>
<summary><b>업데이트·지우기</b></summary>

| 앱 | 업데이트 | 지우기 |
|---|---|---|
| Claude | 새 zip을 받아 **설정 → Skills → 스킬 이름 → ⋯ → 교체**로 같은 이름의 zip을 올립니다. | **Skills** 목록에서 스위치를 끄면 쓰지 않습니다. 완전히 지우는 메뉴는 시험하지 않았습니다. (시험 전) |
| ChatGPT | 데이터 도구는 서버 쪽에서 새 판으로 바뀝니다. 새 도구가 생기면(예: 2026-12-13 학습지·채점 기준표·수업지도안·시험지 한글 파일) **설정 → 플러그인 → Teachwright → 도구 새로 고침**을 한 번 눌러야 보입니다. | 플러그인 목록에서 Teachwright를 지웁니다. (시험 전) |
| ChatGPT | 데이터 도구는 서버 쪽에서 새 판으로 바뀝니다. 데스크톱 앱에서 따로 할 일이 있는지는 도움말에 없습니다. (시험 전) | 데스크톱 앱에서 연결을 지우는 방법은 도움말에 따로 없습니다. (시험 전) |
| Gemini | 스킬: 옛 스킬을 삭제하고 새 zip을 올립니다. (시험함 2026-12-12)<br>데이터 도구: 할 일이 없습니다. 서버 쪽에서 새 판으로 바뀝니다. | 스킬: **맞춤설정 → 스킬**의 카드 메뉴에서 삭제합니다. (시험함 2026-12-12)<br>데이터 도구: **맞춤설정 → 커넥터**에서 맞춤 앱을 지웁니다. (시험 전) |
| Claude Code | `claude plugin marketplace update teachwright` 뒤 `claude plugin update teachwright@teachwright`를 하고 다시 시작합니다. (시험함 2026-12-26) | 터미널에서 `claude plugin uninstall teachwright@teachwright`를 입력합니다. (시험함 2026-12-26) |
| Codex | `codex plugin marketplace upgrade`를 하고 새 세션을 엽니다. (시험함 2026-12-26) | `codex plugin remove teachwright@teachwright`를 먼저 하고 `codex plugin marketplace remove teachwright`를 합니다. 데이터 도구를 따로 연결했다면 `codex mcp remove teachwright`도 합니다. 둘째 명령만 하면 플러그인 파일과 설정이 남습니다. (시험함 2026-12-26) |
| Antigravity | 새 zip을 풀어 같은 `agy plugin install`을 다시 합니다. (시험함 2026-12-26) | `agy plugin uninstall teachwright` (시험함 2026-12-10) |

</details>
<!-- install-guide:end -->

설치가 끝나면 [사용법](usage.md)으로 가세요. 막히면 [자주 묻는 질문](faq.md)을 보세요.

> 이 문서에서 **(확인 필요)**라고 적은 절차는 아직 실제 설치로 시험하지 않았습니다. 그대로 해 보시고 안 되면 [문의처](https://github.com/teachwright/teachwright/issues)에 알려 주세요.

## 1. claude.ai (웹, 데스크톱 앱)

순서는 네 단계입니다. 처음 한 번만 하면 됩니다.

1. 설정에서 **클라우드에서 코드 실행**을 켭니다.
2. 릴리스 페이지에서 **스킬 zip 파일**을 내려받습니다.
3. 설정의 **Skills** 메뉴에서 zip 파일을 하나씩 올립니다.
4. 대화창에서 한 줄 써 보며 확인합니다.

> claude.ai용 zip은 설명(description)을 200자 이하로 줄여 만듭니다. claude.ai 스킬 업로드가 설명을 200자까지만 받기 때문입니다([근거](https://support.claude.com/en/articles/12512198)). 짧은 설명은 `plugins/claude-ai/descriptions.json`에 있고, Claude Code·Codex·그 밖의 에이전트용 묶음은 원래의 긴 설명을 그대로 씁니다. 2026-12-10 짧은 설명을 넣은 루브릭 zip(이름만 바꾼 시험본)을 claude.ai에 실제로 올려, 새 대화의 Claude가 그 스킬과 설명을 알아보는 것을 확인했습니다.

### 1-1. '클라우드에서 코드 실행' 켜기

이 기능이 꺼져 있으면 한글, 엑셀, 파워포인트 파일을 만들 수 없습니다.

1. claude.ai(또는 데스크톱 앱) 왼쪽 아래의 **내 이름**을 누르고 **설정**을 엽니다.
2. 설정 창 왼쪽에서 **① 기능**을 누릅니다.
3. '코드 실행 및 파일 생성' 아래 **② 클라우드에서 코드 실행** 스위치가 파란색(켜짐)인지 확인합니다. 회색이면 눌러서 켭니다.

![설정 > 기능 > 클라우드에서 코드 실행 켜기](images/install-2-code-execution.png)

### 1-2. 릴리스 페이지에서 스킬 zip 내려받기

1. 아래 주소를 엽니다.
   **https://github.com/teachwright/teachwright/releases/latest**
   GitHub 가입이나 로그인은 필요 없습니다.
2. 화면을 조금 내리면 **Assets**라는 목록이 있습니다. 접혀 있으면 'Assets'를 눌러 펼칩니다.
3. 목록에서 **스킬 이름으로 된 zip 10개**(아래 표) 가운데 필요한 것을 눌러 내려받습니다. 무엇을 고를지 모르겠으면 10개를 모두 받으세요.

![릴리스 페이지의 Assets 목록: 받을 파일과 받지 않을 파일 (이전 이름 teacher-kit 때의 화면)](images/install-1-release.png)

> 그림은 예전 화면이라 `unit-design.zip`과 `course-plan.zip`이 보이지 않습니다. 받을 파일은 아래 표를 보세요.

| 받을 파일 | 이런 일을 할 때 |
|---|---|
| `unit-design.zip` | 단원 설계 |
| `lesson-plan.zip` | 수업지도안. **처음 쓰는 분은 꼭 받으세요** (교사 프로필 만들기도 이 스킬이 맡습니다) |
| `worksheet.zip` | 학습지·활동지 |
| `class-slides.zip` | 수업 PPT |
| `assessment-items.zip` | 시험·평가 문항 |
| `rubric.zip` | 수행평가 채점기준표 |
| `course-plan.zip` | 교과진도평가계획 |
| `subject-record.zip` | 교과세특 |
| `activity-record.zip` | 창체(자율·자치·동아리·진로) 특기사항 |
| `behavior-record.zip` | 행동특성 및 종합의견 |

**받지 않을 파일**

- `teachwright-`로 시작하는 묶음(`teachwright-claude-plugin.zip`, `teachwright-codex-plugin.zip`, `teachwright-antigravity.zip`, `teachwright-chatgpt-plugin.zip`, `teachwright-gemini-web.zip`, `teachwright-agent-skills.zip`): 다른 앱에서 쓰는 묶음입니다. claude.ai에 올리면 오류가 납니다.
- `SHA256SUMS.txt`: 파일이 온전한지 확인하는 값입니다. 받지 않아도 됩니다.
- `Source code (zip)`, `Source code (tar.gz)`: GitHub가 자동으로 붙이는 개발용 원본입니다. 스킬로 올릴 수 없습니다.

**내려받은 뒤 확인할 것**

- 파일은 보통 컴퓨터의 **다운로드** 폴더에 `lesson-plan.zip`처럼 저장됩니다.
- **압축을 풀지 마세요.** zip 파일 그대로 올립니다. 반디집·알집 등으로 '압축 풀기'를 하지 않습니다.
- **Mac의 Safari**는 내려받은 zip을 저절로 풀어 폴더로 만들 수 있습니다. 다운로드 폴더에 zip 대신 폴더가 보이면, Safari 설정의 '일반'에서 **'다운로드 후 안전한 파일 열기'** 체크를 끄고 다시 내려받으세요. Chrome이나 Edge는 풀지 않습니다.

### 1-3. Skills 메뉴에서 올리기

1. 1-1처럼 **설정**을 엽니다.
2. 설정 창 왼쪽 목록을 아래로 내려 '사용자 지정' 아래의 **① Skills**를 누릅니다.
3. 오른쪽 위 **② + 추가**를 누르고 **③ Skill 업로드**를 고릅니다.
4. 파일 고르는 창이 뜨면 다운로드 폴더에서 zip 파일 **하나**를 골라 엽니다.
5. 받은 zip마다 3~4를 되풀이합니다. 10개를 받았으면 10번 올립니다.

![설정 > Skills > + 추가 > Skill 업로드](images/install-3-upload.png)

다 올리면 Skills 목록에 `lesson-plan`, `worksheet`처럼 올린 스킬 이름이 보입니다. 이름 오른쪽 스위치가 켜져 있어야 스킬이 일합니다.

> 메뉴 이름과 위치는 claude.ai 화면이 바뀌면 달라질 수 있습니다. 위 그림은 2026년 11월 화면입니다. 메뉴가 안 보이면 설정 창 위쪽 검색칸에 "Skills"를 입력해 보세요.

### 1-4. 잘 설치됐는지 확인

새 대화를 열고 아래처럼 써 보세요. 스킬이 학교급이나 차시를 묻거나 바로 지도안을 만들기 시작하면 설치된 것입니다.

```
지도안: 초5 사회 국토의 위치 1차시
```

- 올릴 때 오류가 나면 [자주 묻는 질문](faq.md)의 "업로드가 안 돼요"를 보세요.
- 학생부 세 스킬(`subject-record`, `activity-record`, `behavior-record`)은 서로 항목을 넘겨받는 일이 있어, 학생부를 쓰신다면 셋을 함께 올려 두면 편합니다.

### 1-5. 새 판이 나왔을 때 (업데이트)

1. 1-2처럼 릴리스 페이지에서 새 zip을 내려받습니다.
2. 설정 → **Skills**에서 바꿀 스킬의 **① 이름**을 눌러 상세 화면을 엽니다.
3. 오른쪽 위 **② ⋯** 단추를 누르고 **③ 교체**를 고른 뒤, **같은 이름**의 새 zip을 고릅니다. (예: `class-slides` 스킬에는 `class-slides.zip`)
4. 바꾼 뒤에는 새 대화를 열어 확인해 보세요.

![Skills > 스킬 이름 > ⋯ > 교체](images/install-4-replace.png)

### 1-6. 교육과정 도구 붙이기 (선택)

사용자 지정 커넥터로 `https://mcp.teachwright.dev/mcp`를 로그인 없이 더하면, 성취기준을 원문과 출처로 찾고 한글 파일을 받기 링크(1시간)로 받을 수 있습니다.

- **확인함 (2026-12-26, claude.ai 웹)**: 새 대화에서 도구 16개가 보였고, "Teachwright 도구로 중1 과학 광합성 성취기준을 찾아 줘"에 [9과12-01]~[9과12-03] 원문과 출처가 데이터와 같게 나왔습니다. "그 성취기준의 학습지를 한글 파일로 만들어 줘"로 받은 학생용·교사용 파일이 한글 2024에서 열렸습니다.
- 올린 스킬만으로 한글 파일을 만드는 것과 데스크톱·휴대폰 앱의 커넥터는 아직 시험하지 않았습니다(시험 전).

## 2. Claude Code (플러그인)

Claude Code 안에서 아래 두 줄을 차례로 입력합니다.

```
/plugin marketplace add teachwright/teachwright
/plugin install teachwright@teachwright
```

터미널(셸)에서 바로 하려면 이렇게 입력합니다.

```
claude plugin marketplace add teachwright/teachwright
claude plugin install teachwright@teachwright
```

- **업데이트**: 터미널에서 아래 두 줄을 입력하고 Claude Code를 다시 시작합니다.

  ```
  claude plugin marketplace update teachwright
  claude plugin update teachwright@teachwright
  ```

  설치된 판은 `claude plugin list`로 확인합니다.
- **지우기**: 터미널에서 `claude plugin uninstall teachwright@teachwright`를 입력합니다. Claude Code 안에서 `/plugin uninstall teachwright@teachwright`를 입력하는 길은 아직 시험하지 않았습니다.
- 플러그인에는 스킬 10개가 모두 들어 있습니다. 골라 설치하는 방식이 아닙니다.
- 플러그인을 설치하면 교육과정 도구(원격 MCP `https://mcp.teachwright.dev/mcp`)도 함께 연결됩니다. 따로 `claude mcp add`를 하지 않아도 됩니다. 연결 상태는 Claude Code 안에서 `/mcp`로 확인합니다.
- 플러그인에는 답변 확인 훅(Stop 훅, `hooks/answer_stop_hook.py`)이 들어 있습니다. 스킬의 `make_answer.py`가 완성본을 냈는데 마지막 답변이 그 완성본과 다르면, Claude에게 완성본을 한 번 더 그대로 내게 합니다. 대화 기록을 읽기만 하고 파일과 네트워크는 건드리지 않습니다. 이 훅은 Claude Code 플러그인에서만 돌고, Codex·Antigravity·claude.ai 웹에서는 돌지 않거나 따로 신뢰(승인)가 필요합니다. `python` 명령이 없는 PC에서는 훅이 돌지 않을 뿐 대화는 막히지 않습니다. **확인함 (2026-12-18, Claude Code 2.1.348)**: 완성본을 다듬어 낸 답에 훅이 완성본을 돌려주었고, 두 번째 답이 완성본과 같았습니다. 오류 알림은 뜨지 않고, 화면에는 두 번째 답이 이어서 나옵니다.
- Claude Code에서는 클로드 앱의 슬라이드와 디자인 기능이 없어 수업 PPT를 파이썬 생성기로 만듭니다. 이 생성기를 쓰려면 파이썬과 `python-pptx`가 필요합니다.
- **확인함 (2026-12-23, v0.1.1)**: 터미널에서 `claude plugin marketplace add teachwright/teachwright`와 `claude plugin install teachwright@teachwright`를 실행하니 0.1.1이 설치되고 스킬 10개가 들어 있었으며, `claude mcp list`에 교육과정 도구가 연결됨(Connected)으로 나왔습니다.
- **확인함 (2026-12-26, Claude Code 2.1.357)**: 위 업데이트 두 줄로 0.1.0이 0.1.1로 바뀌었고 스킬 10개와 도구 연결이 그대로였습니다. 터미널의 지우기 명령 뒤에는 플러그인과 도구가 목록에서 사라졌습니다. 임시 설정과 저장소 복사본으로 시험했습니다.

## 3. Codex (OpenAI)

Codex는 플러그인과 스킬 폴더 두 가지 길이 있습니다. 둘 중 하나만 하세요.

### 3-1. 플러그인으로 설치

터미널에서 마켓플레이스를 더한 뒤, Codex 안에서 플러그인을 고릅니다.

```
codex plugin marketplace add teachwright/teachwright
```

1. 터미널에서 `codex`를 실행합니다.
2. `/plugins`를 입력해 플러그인 목록을 엽니다.
3. `teachwright`를 골라 설치하고, **새 세션**을 열어 씁니다.

화면 대신 터미널에서 `codex plugin add teachwright@teachwright`로 설치해도 됩니다.

- **교육과정 도구 연결**: 1.0.0부터 플러그인을 설치하면 교육과정 도구(원격 MCP `https://mcp.teachwright.dev/mcp`)가 함께 연결됩니다.
- **0.1.1을 쓰고 계시면**: 0.1.1 플러그인에는 도구 연결 파일이 빠져 있었습니다. 아래 업데이트를 하고 새 세션을 여세요. `codex mcp add`로 따로 연결해 두셨다면 그대로 두어도 도구가 두 벌로 보이지 않고, `codex mcp remove teachwright`로 빼도 됩니다.
- **스킬 폴더로 설치(3-2)한 경우**에는 교육과정 도구를 따로 연결합니다.

  ```
  codex mcp add teachwright --url https://mcp.teachwright.dev/mcp
  ```

- 업데이트: `codex plugin marketplace upgrade`를 입력한 뒤 새 세션을 엽니다.
- 지우기: 아래 순서로 입력합니다. 둘째 줄만 하면 플러그인 파일과 설정 한 줄이 남습니다. 교육과정 도구를 따로 연결했다면 셋째 줄도 합니다.

  ```
  codex plugin remove teachwright@teachwright
  codex plugin marketplace remove teachwright
  codex mcp remove teachwright
  ```

- **확인함 (2026-12-23, v0.1.1)**: `codex plugin marketplace add`로 마켓플레이스를 더하고 `codex plugin add teachwright@teachwright`로 0.1.1을 설치하니 스킬 10개와 교육과정 도구 설정이 들어 있었습니다. `/plugins` 화면은 아직 직접 시험하지 않았습니다.
- **확인함 (2026-12-26, Codex CLI 0.175.0)**: 업데이트 한 줄로 0.1.0이 0.1.1로 바뀌었고, 위 순서로 지우니 설정이 설치 전과 같아졌습니다. v0.1.1 플러그인의 교육과정 도구는 대화에 실리지 않았고, 위 `codex mcp add` 뒤에는 16개가 실렸습니다. 연결 파일을 넣어 고친 플러그인(1.0.0에 들어감)은 설치만으로 16개가 실렸고, 0.1.1에서 업데이트로 올라갔습니다. ([시험 기록](../research/agent-compat.md))

### 3-2. 스킬 폴더로 설치

Codex는 아래 폴더의 스킬을 스스로 찾습니다.

- 내 컴퓨터의 모든 작업에서 쓰기: `~/.agents/skills/` (Windows는 `%USERPROFILE%\.agents\skills\`)
- 한 저장소(작업 폴더)에서만 쓰기: 그 저장소의 `.agents/skills/`

릴리스에서 `teachwright-agent-skills.zip`을 내려받아 풀거나(맨 위에 스킬 폴더 10개가 있습니다), 저장소에서 `python tools/build.py`로 만든 `dist/agent-skills/` 안의 스킬 폴더(예: `lesson-plan/`)를 위 폴더에 **폴더째** 복사합니다. 복사한 뒤 Codex를 다시 시작합니다.

### 3-3. Windows에서 파일이 만들어지지 않을 때

Windows에서 Codex의 기본 샌드박스(`workspace-write`)는 Python 실행을 막을 수 있습니다. 이 경우 한글·엑셀·파워포인트 파일을 만드는 스킬은 파일을 만들지 못하고, 오류와 해결 방법을 알린 뒤 멈춥니다. 다른 방법으로 비슷한 파일을 대신 만들지 않도록 스킬에 정해 두었습니다. 학생부 스킬은 이때 글자 수와 바이트를 세지 못했다고 알립니다.

- **확인된 범위**: 2026-12-10, Windows 11의 Codex CLI 0.175.0에서 `-s workspace-write`로 실행했을 때, 사용자 폴더(`%LOCALAPPDATA%\Programs\Python`)에 설치한 Python이 "Unable to create process"로 실행되지 않았습니다. 다른 Python 설치 위치, 다른 Codex 버전, macOS·Linux는 시험하지 않았습니다. (근거: [에이전트 호환 조사](../research/agent-compat.md)의 "스킬 시험")
- **원인**: Codex 샌드박스는 명령을 별도 Windows 계정(그룹 `CodexSandboxUsers`)으로 돌립니다. 사용자 폴더에 설치한 Python 폴더는 선생님 계정·관리자·SYSTEM만 접근할 수 있어 그 계정이 Python을 실행하지 못합니다. 같은 Python을 작업 폴더로 복사하면 샌드박스에서 실행됩니다(2026-12-10 확인).
- **해결 방법 (확인됨)**: Python 폴더에 샌드박스 그룹의 읽기·실행 권한만 줍니다. PowerShell에서 한 번 실행합니다(관리자 권한 불필요, Python 버전 폴더 이름은 설치에 맞게 바꿉니다).

  ```powershell
  icacls "$env:LOCALAPPDATA\Programs\Python\Python314" /grant "CodexSandboxUsers:(OI)(CI)(RX)"
  ```

  2026-12-10 이 설정 뒤 Codex CLI 0.175.0(`-s workspace-write`)이 학습지 스킬 스크립트로 학생용·교사용 hwpx를 끝까지 만들었습니다. 샌드박스는 켠 그대로이고, 다른 폴더에는 권한을 주지 않습니다. 되돌릴 때는 `/grant` 대신 `/remove "CodexSandboxUsers"`를 씁니다. Python을 새 버전으로 설치하면 새 폴더에 다시 해야 합니다. `CodexSandboxUsers` 그룹은 Codex 샌드박스를 한 번 설정해야 생깁니다.
- **다른 방법**: Python을 "모든 사용자용"(Program Files)으로 설치하는 방법도 있으나 시험하지 않았습니다(**확인 필요**). 샌드박스를 끄는 방법(`danger-full-access`)은 권하지 않습니다.
- **Codex의 한글 깨짐**: Windows의 Codex는 PowerShell 5.1로 파일을 읽어, 인코딩을 지정하지 않으면 UTF-8 한글이 깨집니다. 그래서 Teachwright 스킬 설명에 "UTF-8로 읽으라"는 안내를 넣어 두었습니다(2026-12-10 시험에서 효과 확인).

## 4. 그 밖의 에이전트 (Agent Skills 표준)

Teachwright의 스킬은 Agent Skills 공개 표준(`SKILL.md` + `references/`, `scripts/` 폴더) 형식입니다. 이 표준을 읽는 에이전트라면 같은 스킬 폴더를 씁니다.

1. 스킬 폴더(`dist/agent-skills/<스킬 이름>/`)를 준비합니다. 만드는 법은 3-2와 같습니다.
2. 쓰시는 에이전트가 스킬을 찾는 폴더에 **폴더째** 복사합니다. 알려진 위치는 아래와 같습니다.

| 에이전트 | 스킬 폴더 | 상태 |
|---|---|---|
| Codex | `~/.agents/skills/`, 저장소의 `.agents/skills/` | 공식 문서로 확인 |
| Claude Code (플러그인 없이) | `~/.claude/skills/`, 저장소의 `.claude/skills/` | 확인 필요 |
| 그 밖의 에이전트 | 각 에이전트 문서를 보세요 | 확인 필요 |

- 한글·엑셀·파워포인트 파일을 만드는 스킬은 **파이썬 3.11 이상**이 있어야 합니다. 수업 PPT 생성기는 `python-pptx`, 엑셀 양식 채우기는 `openpyxl`도 필요합니다.
- 클로드 앱의 슬라이드·디자인 캔버스는 다른 에이전트에 없으므로, 그곳에서는 한글(hwpx)·pptx 파일로 만듭니다.

## 5. 처음 설정: 교사 프로필 만들기

학교급, 담당 학년, 담당 교과를 한 번 알려 두면 스킬마다 같은 질문을 되풀이하지 않습니다. 대화창에 이렇게 말하세요.

```
프로필 설정해 줘
```

이 일은 **수업지도안(`lesson-plan`) 스킬**이 맡습니다. 새 학년도(3월)가 되면 "프로필 다시 설정해 줘"라고 말씀하세요.

### 무엇을 묻나요

한 번에 모아서 묻습니다. 이미 말씀하신 내용은 다시 묻지 않습니다.

1. 학교급: 초등, 중학교, 고등학교
2. 담당 학년 (여러 개 가능)
3. 담당 교과(과목). 초등 담임이면 "전 교과"라고 쓰셔도 됩니다
4. 담임 여부
5. 학교 사정 (선택): 블록 수업, 차시 시간 변경, 특수학급, 혁신학교 등
6. 소속 교육청 (선택)

교사 이름, 학교 이름, 연락처는 묻지 않습니다. 필요 없는 정보이기 때문입니다.

### 어떤 결과가 나오나요

아래처럼 생긴 **프로필 블록**을 만들어 줍니다. 값은 예시입니다.

```
[교사 프로필]
- 기준 학년도: 2026학년도
- 학교급: 중학교
- 담당 학년: 2학년, 3학년
- 담당 교과: 과학
- 담임: 2학년 담임
- 적용 교육과정: 2학년 2022 개정 / 3학년 2015 개정
- 성적 체계: 성취평가 A~E (체육·예술 A~C)
- 1차시: 45분
- 학교 사정: 없음
- 소속 교육청: (미입력)
- 학생 정보 원칙: 학생은 가명(학생A 등)으로만 입력
```

말씀하시지 않은 값은 지어내지 않고 `(미입력)`으로 둡니다.

### 저장해 두기

> **저장 방법 (둘 중 하나)**
> 1. **프로젝트 사용 (추천)**: 쓰는 AI 앱에서 "프로젝트"를 하나 만들고(예: "2026 수업"), 프로젝트 지침(instructions)에 위 블록을 붙여 넣으세요(claude.ai, ChatGPT 등 프로젝트 기능이 있는 앱). 그 프로젝트 안의 모든 대화에 자동으로 적용됩니다.
> 2. **개인 설정**: 설정의 프로필 메뉴에 있는 개인 선호 사항 칸에 붙여 넣으세요. 모든 대화에 적용됩니다.
>
> 새 학년도(3월)가 되면 "프로필 다시 설정해 줘"라고 말씀해 주세요.

## 6. 설치 확인하기

대화창에 아래처럼 말해 보세요. 스킬이 첫 질문을 하면 잘 설치된 것입니다.

```
지도안: 중2 과학 물질의 구성 1차시
```

- 질문이 오지 않고 일반 답만 오면 [자주 묻는 질문](faq.md)의 "스킬이 불리지 않아요"를 보세요.
- claude.ai에서 파일이 만들어지지 않으면 1-1의 기능이 켜져 있는지 확인하세요. 다른 에이전트에서는 파이썬이 설치되어 있는지 확인하세요.

## 7. Antigravity (agy CLI)

Antigravity CLI(`agy`)는 플러그인 폴더 하나에 스킬 10개와 교육과정 도구(원격 MCP `https://mcp.teachwright.dev/mcp`)를 함께 담아 읽습니다. 릴리스의 `teachwright-antigravity.zip`(또는 `python tools/build.py`로 만든 `dist/antigravity/`)을 씁니다. zip을 풀면 `teachwright/` 폴더가 나옵니다. 아래에서 `dist/antigravity/teachwright`라고 쓴 곳에 이 폴더를 넣습니다. `agy plugin install`은 zip 파일 째로는 받지 못하고 폴더만 받으므로(2026-12-10 agy 1.5.27에서 확인) 꼭 풀어서 씁니다. `agy plugin validate`는 zip 째로도 점검할 수 있습니다(읽기만 합니다).

### 7-1. 한 프로젝트에서만 쓰기 (시험함)

1. 쓸 프로젝트 폴더 안에 `.agents/plugins/` 폴더를 만듭니다.
2. `dist/antigravity/teachwright/` 폴더를 통째로 `.agents/plugins/teachwright/`에 복사합니다.
3. 그 프로젝트 폴더에서 `agy`를 실행하고 "지도안: 중2 과학 물질의 구성 1차시"처럼 말합니다.

- 2026-12-10 agy 1.5.27(Windows)에서 이 방법으로 스킬이 읽히고 교육과정 도구가 불렸습니다. 컴퓨터 전체 설정은 바뀌지 않습니다.
- 스킬만 쓰고 플러그인 없이 하려면 `dist/antigravity/project/.agents/` 폴더를 프로젝트에 복사합니다(`.agents/skills/`와 `.agents/mcp_config.json`이 들어 있습니다). 이것도 시험했습니다.
- **비대화 모드(`agy -p`)**에서는 교육과정 도구마다 허용 규칙이 있어야 합니다. 없으면 도구가 거부되고 답이 비어 옵니다. 이번 실행에만 `--settings '{"permissions":{"allow":["mcp(teachwright_teachwright/*)"]}}'`를 붙입니다(`.agents/mcp_config.json` 방식은 `mcp(teachwright/*)`). 대화 모드에서는 쓸 때 물어보는 것으로 보이나 시험하지 않았습니다.

### 7-2. 컴퓨터 전체에서 쓰기 (시험함)

```
agy plugin install dist/antigravity/teachwright
agy plugin list
```

- 이 명령은 `~/.gemini/config/plugins/`에 설치합니다(전역). 설치하면 스킬 10개와 교육과정 도구(MCP 서버 1개)가 함께 들어갑니다.
- 2026-12-10 agy 1.5.27에서 시험했습니다. 프로젝트 설정이 없는 빈 폴더에서 성취기준 질문에 교육과정 도구로 답했고, 세특 요청에 스킬과 `neis_bytes.py`·`record_lint.py`를 실행했습니다. 시험 뒤 `agy plugin uninstall teachwright`로 지웠고 `mcp_config.json`·`settings.json`은 설치 전과 같았습니다.
- 대화 모드에서는 교육과정 도구를 처음 쓸 때 허락을 묻습니다. 비대화 모드(`agy -p`)에서는 묻지 못해 도구가 거부되므로 `--settings '{"permissions":{"allow":["mcp(teachwright_teachwright/*)"]}}'`처럼 허용 규칙을 붙입니다.
- 설치 전에 `agy plugin validate dist/antigravity/teachwright`로 점검할 수 있습니다(읽기만 합니다).
- 업데이트: 새 폴더로 같은 `install`을 다시 합니다(2026-12-26 agy 1.6.2에서 0.1.0 → 0.1.1 확인). 지우기: `agy plugin uninstall teachwright`.
- `agy plugin install https://github.com/teachwright/teachwright`처럼 주소로 설치하는 방법도 Antigravity 문서에 있으나, 이 저장소로는 아직 시험하지 않았습니다(**확인 필요**).
- 교육과정 도구만 전역으로 붙이려면 `agy mcp add teachwright https://mcp.teachwright.dev/mcp`를 쓸 수 있습니다. 지울 때는 `agy mcp remove teachwright` 뒤에 `~/.gemini/antigravity-cli/mcp/teachwright/` 폴더가 남을 수 있습니다.
- `agy plugin import claude`로 Claude Code 플러그인을 변환해 가져오는 길도 있으나 시험하지 않았습니다.

### 7-3. 알아 둘 점

- `agy plugin validate`가 일곱 스킬에 "SKILL.md 본문이 24,000바이트를 넘어 앞부분만 읽힌다"고 경고합니다. 실제 시험에서는 에이전트가 파일을 직접 열어 문제가 없었으나, 긴 스킬의 끝부분 규칙이 빠질 수 있습니다(**확인 필요**).
- agy는 작업 중간 파일을 `~/.gemini/antigravity-cli/` 아래 자기 작업 폴더에 쓸 수 있습니다. 학생 이름은 가명으로만 입력하세요.

## 8. Gemini 웹 앱 (gemini.google.com)

Gemini 앱의 **스킬**에 zip을 올립니다. 만 18세 이상 **개인 Google 계정**만 되고, 직장·학교 계정은 아직 지원되지 않습니다(학교 계정은 2027년 예정).

1. 릴리스의 `teachwright-gemini-web.zip`을 풀면 스킬 10개의 **가벼운 판** zip(`lesson-plan.zip` 등)과 안내 `README.md`가 나옵니다(직접 만들려면 `python tools/build.py` 뒤 `dist/gemini-web/`). 스킬 zip은 하나씩 올립니다.
2. gemini.google.com 왼쪽 메뉴 **맞춤설정** → **스킬** 탭에서 **만들기 → 업로드하기**를 누르고 zip 하나를 고릅니다(압축을 풀지 않습니다). 이름·설명·요청 사항이 자동으로 채워지면 **만들기**(저장)를 누르고 "기능 생성됨"이 뜨는지 봅니다. 한 번에 하나씩 올립니다.
3. 스킬이 켜져 있는지 확인하고, 새 대화의 입력칸에 `@`를 쳐서 스킬을 고른 뒤(예: `@subject-record`) 일을 부탁합니다. 예전의 `/` 입력은 2026년 12월 화면에서 `@`로 바뀌었습니다(입력칸에 `/`를 치면 "/가 @으로 변경되었습니다"라고 나옵니다).
4. 업데이트: 같은 이름이 이미 있으면 저장되지 않으므로 옛 스킬을 **삭제**한 뒤 새 zip을 올립니다. 카드 메뉴의 **스킬 바꾸기**는 2026-12-12 시험에서 "업로드하는 중에 오류가 발생했습니다"로 두 번 실패했습니다.

- **가벼운 판이란**: Gemini 스킬은 파일 100개·100MB까지이고 압축 파일(한글 양식 `.hwpx` 포함)·글꼴·그림 원본을 받지 않습니다(2026-12-10 Google 도움말 확인). 그래서 스킬마다 한글 양식·글꼴·그림 묶음·**스크립트 전부**·일부 참고 자료를 뺀 판을 만들었습니다(파일 100개 미만). 뺀 파일과 이유는 zip 묶음의 `README.md`에 스킬마다 적혀 있습니다.
- **스크립트를 모두 뺀 까닭(2026-12-12 실제로 올려 시험)**: 스크립트가 하나라도 든 스킬은 저장은 되지만 채팅에서 "실행 가능한 코드가 포함되어 있어 직접 실행할 수 없습니다"라며 스킬을 불러오지 않았습니다(세특·행특·학습지). 스크립트가 없는 스킬(채점기준표·지도안·문항·단원 설계)은 잘 불러왔습니다. 또 `privacy_map.py`가 든 zip은 "보안 스캔을 통과할 수 없습니다"로 저장되지 않았습니다. 그래서 가벼운 판에는 `neis_bytes.py`·`record_check.py`도 없고, **글자 수·바이트는 어림값**입니다. NEIS 입력 칸에서 꼭 확인하세요.
- 가벼운 판은 **한글(hwpx) 파일을 만들지 못합니다.** SKILL.md 맨 앞에 붙인 안내대로 Gemini가 내용을 표와 글로 답하면 한글에 붙여 넣어 씁니다. 수업 PPT는 Gemini가 자기 화면(캔버스)에 슬라이드를 만들고 **내보내기**로 가져갈 수 있었습니다. 완성된 한글 파일이 필요하면 Claude Code·Codex·Antigravity를 쓰세요. 원본 SKILL.md는 그대로이고 zip 안 SKILL.md에만 안내가 붙습니다.
- 교육과정 보조 자료(핵심 아이디어·내용 요소·교수학습 및 평가 원문)는 파일 수 때문에 일부 스킬에서 빠졌습니다. 성취기준 자료(`references/curriculum/2022/`)는 모두 들어 있습니다.
- **2026-12-12 시험 결과**(agy와 같은 질문 10개): 10개 모두 스킬을 불러와 표와 글로 답했습니다. 학생부 3개는 책임 안내를 그대로 넣었고, 답에서 떼어 낸 초안을 `record_check.py`로 따로 돌려 3개 모두 통과했습니다(안내를 보강한 뒤. 처음에는 메모에 없는 '성실·책임감' 같은 말을 붙여 3개 모두 고칠 곳이 나왔습니다). 답에 나온 성취기준 코드는 데이터에 모두 있었습니다.
- **교육과정 도구(커넥터)**: 왼쪽 메뉴 **맞춤설정** → **커넥터** 탭 → **+ 맞춤**(사용자 지정 앱)에 `https://mcp.teachwright.dev/mcp`를 넣습니다. 인증은 없습니다. 연결할 때 "Google이 검토하지 않은 앱에 정보를 보내도록 허용"하는 안내에 동의해야 합니다. 연결되면 커넥터 목록의 **맞춤 앱**에 "Teachwright 교육과정"이 보이고, 누르면 읽기 전용 작업 12개(성취기준 검색, 성취수준 등)가 나왔습니다(2026-12-12). 그 뒤 원격 주소에 한글 파일 도구 4개가 더해졌는데, Gemini에서는 아직 시험하지 않았습니다.
  - **시험 결과 (2026-12-12, 한국에서 쓰는 개인 계정·Pro 요금제·한국어 화면, 데스크톱 Chrome)**: 성취기준 찾기, 학습지(문항 5개·정답·해설), 공통수학1 교과진도평가계획(성취기준 19개 전부), 성취수준·선수·후속 성취기준 조회가 모두 됐습니다. 답은 10~40초 안에 왔고 코드·원문은 데이터와 같았습니다. Google 도움말의 "미국 거주·영어만" 조건과 달리 이 계정에서는 한국어로 됐습니다. 다른 계정·요금제에서는 다를 수 있습니다.
  - **꼭 커넥터를 불러 주세요.** 입력칸에 `@`를 쳐서 **Teachwright 교육과정**을 고르거나, 요청에 "Teachwright 교육과정 앱으로 확인해서"라고 넣으면 Gemini가 도구를 씁니다. 둘 다 없이 "중1 과학 상태 변화 지도안 만들어 줘"처럼만 쓰면 Gemini가 도구를 부르지 않고 기억으로 답해, **성취기준 코드가 틀릴 수 있습니다**(시험에서 상태 변화 단원에 세포 단원의 코드 [9과02-01]을 붙였습니다. 바른 코드는 [9과04-03]·[9과04-04]). 답 끝에 "출처: 2022 개정 교육과정 … Teachwright Curriculum Atlas (교육부 고시 원문 기반)" 같은 출처가 없으면 도구를 안 쓴 답입니다.
  - 도구를 쓸 때마다 묻게 할지는 커넥터 화면의 "항상 묻기" 설정으로 바꿉니다.
  - 스킬 안에도 성취기준 자료가 있어 커넥터 없이 스킬만 써도 됩니다.
- Gemini CLI는 2026년 6월부터 Antigravity CLI(7절)가 대체했습니다.

## 9. ChatGPT

ChatGPT 웹의 **플러그인**에 zip을 올립니다. 스킬 10개와 교육과정 도구가 한 묶음입니다. (사용자 지정 MCP 서버만 따로 붙이는 방법은 아래에 있습니다.)

1. 릴리스의 `teachwright-chatgpt-plugin.zip`(또는 `python tools/build.py`로 만든 `dist/chatgpt/teachwright-plugin.zip`)을 씁니다. 약 26MB입니다.
2. ChatGPT 사이드바의 **플러그인**에서 **플러그인 압축 파일 업로드**를 골라 올립니다(메뉴 이름은 요금제와 화면에 따라 다릅니다).
3. 새 대화에서 Teachwright를 고르고 "중학교 과학 광합성 성취기준 알려줘"처럼 말해 확인합니다.

- **크기를 줄이려고 뺀 것**: 이 zip은 원래 약 58MB였습니다. 업로드 한도가 문서에 없어, 스킬 파일을 claude.ai 스킬 zip과 같은 구성(플러그인 전용 큰 그림 묶음 제외)으로 하고 학습지의 장면 쪽 배경 묶음(`scenes.zip`, 약 10MB)도 뺐습니다. 빠진 것: 학습지 스킬의 `assets/packs/`에서 `art.zip`(그림 전체), `scenes-svg.zip`(장면 원본), `d4-thumbs.zip`(디자인 미리보기), `scenes.zip`(장면 쪽 배경). 학습지는 만들어지지만 고를 수 있는 그림이 줄고, 묶음이 없으면 변환 도구가 "그림 묶음이 없어 건너뛰고 기본 하우스 스타일로 만듭니다"라고 알린 뒤 꾸밈 없이 만듭니다. 그림을 모두 쓰려면 Claude Code·Codex·Antigravity 플러그인을 쓰세요. 빠진 파일의 정확한 목록은 `dist/chatgpt/README.md`에 빌드마다 적힙니다. Antigravity는 컴퓨터에 설치하는 방식이라 전체가 그대로 들어 있습니다.
- **시험 결과 (2026-12-11, 한 번)**: 올리기와 인식은 됐습니다(개인용 플러그인으로 MCP 서버 1개, 스킬 10개). 그러나 일반 대화(Chat)에서는 고를 수 없었고 Work 모드에서만 골라 쓸 수 있었으며, 교육과정 도구는 불렀지만 스킬 규칙(한글 hwpx로 내기)은 따르지 않고 PDF와 글로 답했습니다. 그래서 묶음 zip은 권하지 않고, 교육과정 도구 연결과 스킬 하나씩 올리기를 권합니다. ([시험 기록](../research/agent-compat.md))
- **한글 파일 (2026-12-13, 한 번)**: 교육과정 도구 연결에 한글 파일 도구 4개(학습지 `make_worksheet_hwpx`, 채점 기준표 `make_rubric_hwpx`, 수업지도안 `make_lesson_plan_hwpx`, 시험지 `make_exam_hwpx`)가 생겼습니다. 「Teachwright 도구로 학습지를 한글 파일로 만들어 링크를 줘」라고 부탁하면 1시간 동안 받을 수 있는 링크가 나오고, 받은 파일이 한글 2024에서 열렸습니다. 이미 연결한 사람은 **설정 → 플러그인 → Teachwright → 도구 새로 고침**을 한 번 눌러야 보입니다. 무료 서버라 하루 한도가 있습니다. 도구 없이 ChatGPT가 스스로 만든 hwpx는 한글에서 열리지 않았습니다. ([시험 기록](../research/agent-compat.md))
- **스킬 하나씩 올리기 (2026-12-26, Plus 요금제 웹, v0.1.1)**: 사이드바 플러그인 → **스킬** 탭 → **추가** → **컴퓨터에서 업로드**에서 릴리스의 스킬 zip(claude.ai용과 같은 파일)을 하나씩 올립니다. 요금제에 따라 스킬 메뉴가 없을 수 있습니다. 학습지와 수업지도안 두 개를 시험했습니다.
  - 모델 선택을 **높음**으로 올리면 대화가 **Work**로 바뀌고, 스킬이 자기 스크립트로 한글 파일을 만들었습니다. 학습지(학생용·교사용)와, [직접 만든 예시 양식](../examples/school-forms/README.md)에 채운 수업지도안이 한글 2024에서 열렸습니다. 양식의 표와 글자 모양은 원본과 같았습니다.
  - **Instant**에서도 `@`로 스킬을 고를 수는 있지만 스킬의 스크립트는 쓰지 못했습니다. 교육과정 도구를 연결해 두었으면 그 도구의 받기 링크로 답했습니다. 양식을 올리면 ChatGPT가 스스로 채웠고, 이 한 번은 양식 모양이 그대로였습니다.
  - 학습지 zip은 시험 도구의 크기 제한 때문에 장면 그림 묶음(`scenes.zip`)을 뺀 판으로 시험했습니다. 나머지 스킬 8개와 실제 학교 양식은 v0.1.1로 시험하지 않았습니다(시험 전).
- 교육과정 도구만 쓰려면 플러그인 → 추가 → **사용자 지정 MCP 서버 추가**에서 주소 `https://mcp.teachwright.dev/mcp`, 인증 없음으로 등록합니다(2026-12-10 Plus 요금제 웹에서 등록하고 성취기준 답을 확인했습니다. [시험 기록](../research/agent-compat.md)).
- 스킬의 한글 파일 스크립트는 Work에서 돌았습니다(2026-12-26, 위). 엑셀·파워포인트 스크립트는 v0.1.1로 시험하지 않았습니다(**확인 필요**).

## 10. 양식 고르기

설치한 뒤에는 요청에 양식 이름을 넣어 슬라이드 디자인·학습지 틀·학습지 디자인을 고를 수 있습니다. 이름을 말하지 않으면 과목·주제에 맞는 것으로 만들고 결과 끝에 쓴 이름과 다른 후보 3개를 알려 줍니다. 그림과 이름 목록은 [양식 갤러리](../gallery/README.md)에 있습니다.

## 11. teacher-kit에서 옮겨 오기

teacher-kit([AKAZ01/claude-teacher](https://github.com/AKAZ01/claude-teacher), 마지막 판 0.6.1)의 스킬 10개가 **같은 이름으로 모두** 들어 있습니다. 여기에 교육과정 도구와, ChatGPT·Codex 같은 다른 앱에서 쓰는 길이 더해졌습니다. 새 기능과 고침은 Teachwright에 올립니다.

### 11-1. Claude 웹·데스크톱 앱 (시험 전)

1. [1.1.0 릴리스](https://github.com/teachwright/teachwright/releases/tag/v1.1.0)에서 쓰시던 스킬의 zip을 받습니다. 압축은 풀지 않습니다.
2. 설정 → **Skills**에서 **같은 이름**의 스킬을 열고 **⋯ → 교체**로 새 zip을 올립니다([1-5절](#1-5-새-판이-나왔을-때-업데이트)의 그림). 스킬마다 되풀이합니다. 새로 **추가**하면 같은 스킬이 겹칠 수 있습니다.
3. 교육과정 도구도 쓰려면 커넥터에 `https://mcp.teachwright.dev/mcp`를 더합니다([1-6절](#1-6-교육과정-도구-붙이기-선택)).

teacher-kit 스킬을 "교체"로 바꾸는 것은 아직 해 보지 않았습니다.

### 11-2. Claude Code

터미널에서 차례로 입력하고 Claude Code를 다시 시작합니다. 앞의 두 줄이 옛 플러그인과 옛 마켓플레이스를 뺍니다.

```
claude plugin uninstall teacher-kit@claude-teacher
claude plugin marketplace remove claude-teacher
claude plugin marketplace add teachwright/teachwright
claude plugin install teachwright@teachwright
```

- 둘을 함께 두면 같은 이름의 스킬이 두 벌씩(20개) 보입니다. teacher-kit을 꼭 먼저 지우세요.
- **확인함 (2026-12-26, Claude Code 2.1.357)**: 임시 설정에 teacher-kit 0.6.1을 설치한 뒤 옮기니 스킬 10개가 한 번씩만 보이고 교육과정 도구 16개가 연결됐습니다.

### 11-3. 그대로 쓰는 것

- **[교사 프로필] 블록**: 형식이 같습니다. 프로젝트 지침 등에 저장해 둔 것을 그대로 쓰세요.
- **부르는 말**: `지도안:`, `학습지:`, `생기부:` 등이 그대로입니다.
- **만들어 둔 파일**: 한글·PPT 파일은 그대로 쓰시면 됩니다.
- **계정에 저장된 "teacher-kit 수업 디자인"**: 새로 만들지 않고 그것을 이어 씁니다.

### 11-4. 달라진 점

- **교육과정 도구**: teacher-kit에는 없던 기능입니다. 도구를 쓰면 물어본 내용이 Teachwright 서버로 갑니다. 학생 정보는 넣지 마세요([개인정보 설명서](privacy.md)).
- **답변 확인 기능**: Claude Code 플러그인은 마지막 답이 도구가 만든 완성본과 같은지 확인합니다(2절).
- **라이선스**: teacher-kit은 CC BY-NC 4.0(비영리)이고, Teachwright의 코드와 스킬은 MIT입니다. 교육과정 데이터에는 따로 정한 조건이 있습니다([NOTICE](../../NOTICE.md)).

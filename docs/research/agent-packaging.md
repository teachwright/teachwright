# 에이전트별 포장 조사 (Gemini 웹, Antigravity, ChatGPT)

- 조사한 날: 2026-12-10
- 질문: Teachwright 스킬 10개와 교육과정 MCP를 Gemini 웹 앱, Antigravity(agy CLI), ChatGPT에 어떻게 한 번에 붙이는가.
- 표기: **확인됨** = 공식 문서 또는 직접 시험 / **확인 필요** = 문서에 없거나 시험하지 못함.
- 빌드 출력: `dist/gemini-web/`, `dist/antigravity/`, `dist/chatgpt/` (만드는 코드는 `tools/build_agents.py`, 설정 원본은 `plugins/gemini-web/`, `plugins/antigravity/`, `plugins/chatgpt/`).

## 한눈에 보기

| 에이전트 | 스킬 | 교육과정 MCP | 스크립트 실행 | 상태 |
|---|---|---|---|---|
| Antigravity CLI (agy) | 플러그인 또는 `.agents/skills/` 로 됨 | 플러그인의 `mcp_config.json` 또는 `.agents/mcp_config.json` 으로 됨 | 됨 (python 실행됨) | **직접 시험함**(프로젝트 단위, 아래) |
| Gemini 웹 앱 | 스킬 업로드(zip). 파일 100개·압축 파일 금지 때문에 스킬 3개만 | 사용자 지정 앱(MCP). 미국·개인 계정·영어만 | 문서상 인터넷 없는 스크립트만. 실제 실행은 확인 필요 | 문서로만 확인, **시험 못 함** |
| ChatGPT 웹 | 스킬은 플러그인으로 올림 | 플러그인 안 이식형 `mcp.json`(`streamable-http`, 인증 없음) | 확인 필요 | zip 만듦, **업로드 시험 못 함** |
| Gemini CLI | 확장 `skills/` 지원 | `httpUrl` | - | 2026-06-18부터 Antigravity CLI가 대체. 확장 출력은 만들지 않음 |

## Antigravity (agy CLI)

| 항목 | 내용 | 근거 |
|---|---|---|
| 플러그인 구조 | `plugin.json`(필수), `skills/<이름>/SKILL.md`, `mcp_config.json`, `hooks.json` 등. 스키마는 정의 안 된 최상위 키를 막음 | https://antigravity.google/docs/build-plugins.md (확인됨) |
| 설치 | `agy plugin install <이름>` / `<GitHub 주소>` / `<폴더>`, `list`, `enable`, `disable`, `uninstall`, `validate`, `import gemini\|claude` | https://antigravity.google/docs/cli/plugins , `agy plugin --help` (확인됨) |
| 설치 위치 | 프로젝트: `<프로젝트>/.agents/plugins/`, 전역: `~/.gemini/config/plugins/` | 위 문서 (확인됨). 프로젝트 위치는 직접 시험 |
| MCP 설정 | 전역 `~/.gemini/config/mcp_config.json`, 프로젝트 `<프로젝트>/.agents/mcp_config.json`, 플러그인 `mcp_config.json`. 원격 서버 키는 `serverUrl`(또는 `url`), Streamable HTTP만 | https://www.antigravity.google/docs/cli/mcp (확인됨) |
| 스킬 위치 | 프로젝트 `.agents/skills/`, 전역 `~/.gemini/skills/` 또는 `~/.gemini/antigravity-cli/skills/` | https://antigravity.google/docs/cli/gcli-migration.md (확인됨) |
| Claude 플러그인 | `plugin.json` 이 없어 그대로는 안 읽히고 `plugin install` 이 변환한다고 안내함. `agy plugin validate dist/claude-plugin/teachwright` 에서 확인 | 직접 실행 (확인됨). 변환 설치는 전역이라 시험 안 함 |
| Codex 플러그인 | 루트 `plugin.json`(Agent Plugins 1.0.0)이 있어 읽히나 `.mcp.json` 은 쓰지 않아 MCP 0개 | `agy plugin validate dist/codex-plugin/teachwright` (확인됨) |
| 도구 승인 | 비대화 모드(`-p`)에서 MCP 도구는 허용 규칙이 없으면 거부됨(종료 코드 0, 답 비어 있음). 이번 실행에만 `--settings '{"permissions":{"allow":["mcp(<서버 이름>/*)"]}}'`. 플러그인의 MCP 서버 이름은 `<플러그인>_<서버>`(예: `teachwright_teachwright`) | 직접 시험 (확인됨) |
| SKILL.md 길이 | `plugin validate` 가 "본문이 24,000바이트를 넘으면 앞 24,000바이트만 읽는다"고 경고. 지금 7개 스킬이 넘음(assessment-items 46KB, class-slides 41KB, rubric 37KB, lesson-plan 31KB, worksheet 29KB, subject-record 26KB, behavior-record 26KB) | 직접 실행 (확인됨). 실제 시험에서는 에이전트가 SKILL.md 와 참고 문서를 파일로 읽어 문제가 드러나지 않았으나 **끝부분 규칙이 빠질 수 있음 (확인 필요)** |

### 시험 (2026-12-10, agy 1.5.27, Windows 11)

전역 설정은 쓰지 않고 스크래치 프로젝트 폴더에서만 했다. 시험 전후 `~/.gemini/config/mcp_config.json`(SHA-256 `e3b0c442…b855`, 빈 파일)과 `~/.gemini/antigravity-cli/settings.json`(`e03d21ff…59d1`)이 **같았다**. `agy mcp add`는 쓰지 않았다. agy가 MCP 호출 때 만든 도구 설명 캐시 `~/.gemini/antigravity-cli/mcp/`는 시험 뒤 지웠다.

| 시험 | 구성 | 결과 |
|---|---|---|
| A | `dist/antigravity/project/.agents/`(스킬 10개 + `mcp_config.json`)를 프로젝트에 복사 | "중학교 과학 광합성 성취기준 알려줘": `lesson-plan` 스킬을 읽고 원격 MCP `search_curriculum`, `get_subject` 호출. [9과12-01]~[9과12-03] 원문과 출처 고시 번호를 답함. **성공** |
| A | 같은 프로젝트에서 "세특: 고1 통합과학, 학생A … 500바이트 안으로" | `subject-record` 스킬을 읽고 `neis_bytes.py` 실행(267바이트), 책임 안내·근거 표·확인 필요 목록을 스킬 순서대로 냄. **성공**. 허용 규칙 없이 처음 돌렸을 때는 MCP 거부로 답이 비어 있었음 |
| B | `dist/antigravity/teachwright/`(플러그인)를 `<프로젝트>/.agents/plugins/teachwright/` 에 복사 | 스킬 `lesson-plan` 을 읽고 MCP 서버 `teachwright_teachwright` 로 같은 질문에 **성공**. 단, 이 위치는 `agy plugin list` 에는 안 나옴(목록은 "No plugins installed") |

- `agy plugin install <폴더>` 로 전역 설치하는 것은 전역 설정을 바꾸므로 시험하지 않았다. **확인 필요**.
- `agy plugin validate dist/antigravity/teachwright` 통과(스킬 10, MCP 서버 1). 경고는 SKILL.md 길이 7개뿐이고 로고 없음 안내 1개가 있다.
- GitHub 주소로 설치(`agy plugin install https://github.com/…`)는 저장소에 올린 뒤에야 시험할 수 있다. **확인 필요**.

## Gemini 웹 앱 (gemini.google.com)

| 항목 | 내용 | 근거 |
|---|---|---|
| 스킬 | Gem 을 대체. 2026-09-30 출시. 개인 계정은 2026-11-17 Gem 읽기 전용, 12-17 Gem 제거 | https://blog.google/products-and-platforms/products/gemini/automate-tasks-with-skills/ , https://support.google.com/gemini/answer/18560919 (확인됨) |
| 올리는 법 | 스킬 페이지 → 만들기 → 업로드. SKILL.md, 폴더, **.zip**(맨 위에 SKILL.md) 가능. 한 번에 스킬 하나. 웹과 Mac 앱만 | https://support.google.com/gemini/answer/18977944 (확인됨) |
| SKILL.md | kebab-case 이름(64자 이하), description 1,024자 이하, 폴더 이름은 스킬 이름과 같게 | 위 문서 (확인됨) |
| 한도 | 스킬당 파일 **100개**, 총 **100MB**, SKILL.md 10MB | 위 문서 (확인됨) |
| 못 올리는 파일 | 압축 파일(.zip .tar .7z .rar .gz), 구형 Office(.doc .xls .ppt), 오디오·비디오, 일부 코드(.ts .tsx .sql) | https://support.google.com/gemini/answer/17094296 (확인됨). `.hwpx` 는 zip 구조지만 "압축 파일" 판정 여부는 **확인 필요**(안전하게 뺌) |
| 스크립트 | `.py .sh .js` 허용, 단 인터넷·외부 API 호출 금지. 코드 실행 환경이 Python 몇 버전인지, 만든 파일을 내려받을 수 있는지는 문서에 없음 | 위 문서 (확인됨 / 나머지 확인 필요) |
| 계정 | 만 18세 이상. 직장·학교 계정은 지금은 안 됨(Workspace 교육은 2027년 6월 예정) | 위 문서 (확인됨) |
| 사용자 지정 앱(MCP) | 웹 → 설정 → Connected Apps → Add a custom app → MCP 주소. **미국 거주, 개인 계정, History 켬, 영어만**. DCR 미지원 서버는 자격 증명 입력. 인증 없는 서버 허용 여부, 전송 방식, 스킬과 함께 쓸 수 있는지는 문서에 없음 | https://support.google.com/gemini/answer/17209137 (확인됨 / 나머지 확인 필요) |

결과: 파일 100개 이하이고 압축 파일이 없는 스킬은 `subject-record`(94개), `activity-record`(22개), `behavior-record`(21개) 셋뿐이다. 이 셋만 `dist/gemini-web/<스킬>.zip` 으로 만든다. 나머지 일곱 스킬은 파일 수(101~200개)와 한글 양식(.hwpx)·글꼴·.ps1 때문에 **올릴 수 없다**(빌드할 때마다 `dist/gemini-web/README.md` 아래에 이유가 적힌다). 이 일곱을 올리려면 `references/` 를 줄이는 별도 스킬 설계가 필요하다.

한국 교사는 사용자 지정 앱 요건(미국 거주, 영어만)에 안 맞을 수 있다. 그래도 스킬 안에 성취기준 자료가 들어 있어 MCP 없이 돈다.

### Gemini CLI (참고)

2026-06-18부터 Antigravity CLI가 대체했다(Gemini CLI 문서 상단 공지). 확장 형식은 `gemini-extension.json`(`mcpServers`의 원격 키는 `httpUrl`, `contextFileName`, `skills/` 폴더 지원)이고 `agy plugin import gemini` 로 Antigravity 플러그인으로 변환된다. 사용자 요청에 따라 확장 출력은 만들지 않았다. (https://geminicli.com/docs/extensions/reference/ , https://antigravity.google/docs/cli/gcli-migration.md)

## ChatGPT

| 항목 | 내용 | 근거 |
|---|---|---|
| 스킬 올리기 | 사이드바 Plugins → Skills 탭 → Add → Upload from your computer. 올리면 검사(Needs Review, Blocked 가능) | https://help.openai.com/en/articles/20001066 (확인됨). zip·폴더·SKILL.md 중 무엇을 받는지, description·파일 수·용량 한도는 **문서에 없음** |
| 참고 한도 | OpenAI API 스킬: zip 50MB, 파일 500개, 파일 하나 25MB(풀었을 때), 맨 위에 폴더 하나, SKILL.md 하나 | https://developers.openai.com/api/docs/guides/tools-skills (API 기준. ChatGPT 웹에 같은지 **확인 필요**) |
| 단독 스킬 사용처 | ChatGPT 데스크톱 앱, Codex. 플러그인에 든 스킬은 웹·데스크톱·모바일 | https://learn.chatgpt.com/docs/build-skills (확인됨) |
| 플러그인 형식 | 호환 레이아웃 `.codex-plugin/plugin.json` + `.mcp.json`, 또는 이식형(권장) 루트 `plugin.json` + `mcp.json`. 이식형 MCP는 서버마다 `type`(예: `streamable-http`)과 `extensions.com.openai.auth.type`(`none`/`oauth`/`mixed`) 필요. `.mcp.json` 이름만 바꾸지 말라고 경고 | https://developers.openai.com/plugins/build/plugins.md (확인됨) |
| 플러그인 zip 제출 | 템플릿 ZIP은 원격 MCP 서버를 정확히 하나, 비밀 값 없이. ZIP 한도는 문서에 없음. ChatGPT 웹의 "플러그인 압축 파일 업로드"가 이 형식인지는 문서로 못 찾음 | 같은 문서 (**확인 필요**) |
| 코드 실행 환경 | Python·Node 버전·인터넷은 공식 문서에 없음 (`agent-runtimes.md`) | **확인 필요** |

만든 것: `dist/chatgpt/teachwright-plugin.zip` = Codex 플러그인 폴더 + 이식형 `mcp.json`. 안에는 `.codex-plugin/plugin.json`(호환), 루트 `plugin.json`(이식형), `.mcp.json`(호환), `mcp.json`(이식형), `skills/`가 모두 있다. 맨 위는 폴더 `teachwright/` 하나다(API 스킬 규칙을 따름, 플러그인에도 같은지 **확인 필요**). 크기 약 23MB, 파일 약 1,175개로, 한도를 모르는 상태다. `agy plugin validate` 는 이 zip 을 읽어 스킬 10개와 MCP 서버 1개를 확인했다(`extensions` 필드는 무시 경고).

단독 스킬 zip 은 `dist/claude-ai/<스킬>.zip` 과 같은 모양(맨 위 폴더 하나, `SKILL.md`)이라 그대로 올려 볼 수 있다. 이 zip 은 description 이 200자로 줄어 있다.

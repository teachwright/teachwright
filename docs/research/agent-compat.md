# 교육과정 MCP 서버 에이전트 호환 시험

- 시험한 날: 2026-12-10
- 서버: `packages/mcp/dist/cli.js` (teachwright-mcp 0.1.0, stdio, 성취기준 4,451개, 과목 264개)
- 방법: 에이전트마다 **이번 실행에만 쓰는 설정**으로 서버를 붙이고, 같은 질문 세 개를 비대화 모드로 던졌다. 정답은 같은 서버에 JSON-RPC로 직접 물어 얻었다.
- 전역 설정은 바꾸지 않았다. 시험 전후에 `~/.codex/config.toml`, `~/.codex/browser/config.toml`, `~/.gemini/antigravity-cli/settings.json`, `~/.gemini/config/mcp_config.json`, `~/.claude/settings.json`의 SHA-256을 비교했고 모두 같았다. `codex mcp add`는 쓰지 않았다. Antigravity는 한 번만 쓰는 방법이 없어, 사용자 허락("agy 시험 허용")을 받고 `agy mcp add` → 시험 → `agy mcp remove`로 따로 시험했다(아래 "Antigravity 시험").
- 작업 폴더는 세션 스크래치 폴더(저장소 밖)를 썼다.

## 결과 한눈에

| 에이전트 (버전) | (a) 광합성 찾기 | (b) [9과12-03] 원문·출처 | (c) 통합사회 영역 |
|---|---|---|---|
| Claude Code 2.1.341 (모델 claude-opus-5-5) | **성공** 32초 | **성공** 21초 | **성공** 24초 |
| Codex CLI 0.175.0 | **성공** 27초 | **성공** 16초 | **성공** 23초 (첫 호출 오류 뒤 스스로 회복) |
| Antigravity CLI 1.5.27 | **성공** 20초 | **성공** 16초 | **성공** 19초 (고친 서버의 후보 목록을 받아 처리) |

- Antigravity는 전역 등록(`agy mcp add`)과 이번 실행용 도구 허용 규칙(`--settings`)이 있어야 돈다. 자세한 것은 아래 "Antigravity 시험".

- 걸린 시간은 명령 시작부터 끝까지(에이전트 기동 포함)다.
- 부탁받은 Codex 버전은 0.154.0이었으나, 이 PC에 깔린 것은 **0.175.0**이다.

## 질문별 대조

정답(서버 직접 호출):
- (a) `[9과12-01]`, `[9과12-02]`, `[9과12-03]` 3개, 영역 "식물과 에너지", `[별책9] 과학과 교육과정`
- (b) "광합성 산물의 저장과 이용 과정을 이해하고, 모형으로 설명할 수 있다." 출처: 교육부 고시 제2022-33호, 국가교육위원회 고시 제2024-3호
- (c) 통합사회1(통합적 관점 / 인간, 사회, 환경과 행복 / 자연환경과 인간 / 문화와 다양성 / 생활공간과 사회, 성취기준 14개), 통합사회2(인권보장과 헌법 / 사회정의와 불평등 / 시장경제와 지속가능발전 / 세계화와 평화 / 미래와 지속가능한 삶, 성취기준 16개)

| 에이전트 | 질문 | 부른 도구 | 코드·원문이 데이터와 같은가 | 출처를 말했나 | 한국어 | 특이사항 |
|---|---|---|---|---|---|---|
| Claude Code | (a) | `search_curriculum`(광합성, 중학교, 과학) | 같음 (3개 모두) | 고시 2개 + 별책 + 데이터 출처 | 정상 | 먼저 ToolSearch로 도구 정의를 불러온 뒤 호출 |
| Claude Code | (b) | `get_standard`([9과12-03]) | 같음, 해설까지 정확 | 고시 2개 | 정상 | "두 고시 중 어디서 처음 정해졌는지는 확인 필요"라고 스스로 밝힘 |
| Claude Code | (c) | `list_subjects` → `get_subject`(통합사회1 id) → `get_subject`(통합사회2 id) | 같음, 과목별 성취기준 수 합계 14·16도 같음 | 별책7 + 고시 2개 + 데이터 | 정상 | 과목 id를 먼저 찾아 오류 없이 처리 |
| Codex CLI | (a) | `search_curriculum` → `get_standard` ×3 | 같음 | 고시 2개 + 데이터 | 정상 | 필요 이상으로 `get_standard`를 세 번 더 부름 |
| Codex CLI | (b) | `get_standard` | 같음 | 별책9 + 고시 2개 | 정상 | |
| Codex CLI | (c) | `get_subject`("통합사회", 고등학교) **실패** → id로 두 번 다시 호출 | 같음 | 별책7 + 고시 2개 | 정상 | 아래 "서버 문제 1" |
| Antigravity CLI | (a) | `search_curriculum`(광합성) → `search_curriculum`(식물과 에너지) | 같음 (3개), 해설까지 정확 | 별책9 + 고시 2개 + 데이터 | 정상 | 호출 전에 `read_file`로 도구 설명 파일을 먼저 읽음 |
| Antigravity CLI | (b) | `get_standard`([9과12-03]) | 같음, 해설까지 정확 | 별책9 + 고시 2개 + 데이터(주소 포함) | 정상 | 자동 대조뿐이라는 서버 안내도 옮김 |
| Antigravity CLI | (c) | `get_subject`("통합사회", 고등학교) → 후보 2개 받음 → `get_subject`(`subject_id`=통합사회1) → (통합사회2) | 같음, 영역별 성취기준 수와 합계 14·16도 같음 | 별책7 + 고시 2개 + 데이터 | 정상 | 고친 서버의 후보 안내대로 `subject_id`로 다시 부름 |

## Antigravity 시험

### 1차: 한 번만 쓰는 방법 없음

- `agy help`: `--settings`는 "Settings for this session only, never saved: a JSON object of settings.json keys"라고 되어 있다.
- 그러나 `--settings '{"mcpServers":{...}}'`를 넣자 `Error: --settings: unknown setting "mcpServers"`로 곧바로 끝났다(질문 세 개 모두, 1~2초). `mcp`, `mcp_servers`, `mcpConfig`, `mcp_config`, `mcpConfigPath`도 모두 같은 오류였다.
- MCP 서버는 `agy mcp add`가 저장하는 별도 파일(`~/.gemini/config/mcp_config.json`, 지금 비어 있음)로 관리되는 것으로 보이며, `settings.json` 키가 아니다. `agy help`에 MCP 설정 파일 경로를 바꾸는 옵션은 없었다.
- 부탁받은 조건대로 저장하는 명령(`agy mcp add`)은 쓰지 않았고 시험을 멈췄다. **진행 여부는 사용자 결정이 필요하다.** 가능한 길:
  1. `agy mcp add teachwright node C:\Developer\Teachwright\packages\mcp\dist\cli.js`로 등록하고, 시험 뒤 `agy mcp remove teachwright`로 지운다(전역 파일을 잠시 바꿈).
  2. 홈 폴더 환경 변수를 임시 폴더로 바꿔 실행하는 방법은 로그인 정보까지 달라져 권하지 않는다(시험 안 함).

### 2차: 사용자 허락 뒤 등록 → 시험 → 삭제

허락 범위: "agy mcp add로 teachwright 서버 등록 → 시험 → agy mcp remove로 삭제". 한 스크립트 안에서 끝 단계(삭제·해시 비교·복원)가 오류가 나도 실행되게 했다(`trap ... EXIT`).

| 회차 | 도구 허용 | 결과 |
|---|---|---|
| 1 | 없음 | 세 질문 모두 **실패**. 에이전트가 `call_mcp_tool`을 불렀지만 "headless mode cannot prompt" 때문에 `mcp` 권한이 자동 거부됨. 답이 비어 있음(종료 코드는 0) |
| 2 | `--settings '{"permissions":{"allow":["mcp(teachwright)"]}}'` | 대부분 **실패**. 규칙 대상이 `teachwright/<도구 이름>` 형식이라 맞지 않음. 이상하게 (c)의 `list_subjects`만 통과 |
| 3 | 도구 다섯 개를 하나씩 허용(아래 명령) | 세 질문 모두 **성공** (위 표) |

- `--dangerously-skip-permissions`(모든 도구 자동 승인)는 범위가 너무 넓어 쓰지 않았다. `--settings`의 `permissions.allow`는 저장되지 않는 이번 실행용 설정이다.
- 비대화 모드에서 권한이 거부되어도 종료 코드는 0이고 답만 비어 있다. 자동 시험에서는 결과의 `denied_actions`를 봐야 실패를 알 수 있다.

### 설정 복원 확인

회차마다 같은 결과였다.

| 파일 | 시작 전 | `agy mcp remove` 뒤 | 처리 |
|---|---|---|---|
| `~/.gemini/config/mcp_config.json` | 빈 파일(0바이트, SHA-256 `e3b0c442…b855`) | 다름(`d8e397af…de02`). remove가 서버는 지우지만 빈 파일로 되돌리지는 않음 | 저장해 둔 사본으로 복원 → 시작 전과 **같음** |
| `~/.gemini/antigravity-cli/settings.json` | `e03d21ff…d1` | 같음 | 없음 |
| `~/.gemini/antigravity-cli/mcp/teachwright/` | 없음 | **남아 있음**. `agy mcp add` 뒤 첫 실행 때 도구 설명 파일 6개(도구별 JSON 5개 + `instructions.md`)를 만들고, remove가 지우지 않음 | 폴더째 삭제(상위 `mcp/` 폴더도 이번 시험에서 처음 생긴 것이라 함께 삭제) |

- 그 밖에 Antigravity가 평소처럼 남기는 대화 기록(`~/.gemini/antigravity-cli/conversations/` 등)은 손대지 않았다.
- 등록 중 `mcp_config.json` 내용: `{"mcpServers":{"teachwright":{"args":["C:/Developer/Teachwright/packages/mcp/dist/cli.js"],"command":"node","disabled":false}}}`. 프로젝트 단위 설정에 쓸 때 참고가 된다.

## 시험 중 발견한 서버 문제

1. **(고침 확인)** Antigravity 시험 때(2026-12-10) 다시 확인한 결과, "통합사회"를 물으면 오류 대신 통합사회1·2 후보를 영역 목록·성취기준 수와 함께 돌려주고 `subject_id`로 다시 부르라고 안내한다. 아래는 첫 시험 때의 기록이다. **`get_subject("통합사회", school_level="고등학교")`가 오류를 낸다.** 오류 글은 "school_level 을 주거나 subject 에 id를 넣어 하나를 골라 주세요"인데, school_level을 이미 줬다. 통합사회1·2가 둘 다 고등학교라 school_level로는 가를 수 없다. 교사는 "통합사회"라고 부르므로 자주 생길 질문이다. 제안: 이름이 여러 과목의 앞부분과 맞으면 오류 대신 **과목들을 함께 돌려주거나**, 오류 글에서 school_level 안내를 빼고 id만 안내한다. (Codex는 이 오류를 한 번 맞고 회복했고, Claude는 `list_subjects`로 돌아가 피했다.)
2. 서버는 기동할 때 표준 오류(stderr)로 "teachwright-mcp 0.1.0 준비됨…"을 한 줄 쓴다. 두 에이전트 모두 문제없이 무시했다.

## Codex 경고 (실패 아님)

`codex exec`는 매번 stderr에 "This thread is configured to ask a human for approval. `codex exec` runs non-interactively and immediately rejects approval requests"를 냈다. 이번 시험의 MCP 호출은 거부되지 않고 모두 `completed`였다. 승인 정책을 바꾸는 `-c approval_policy=...`는 쓰지 않았다.

## 쓴 명령

설정 JSON (`mcp-claude.json`, Claude와 Antigravity 시험에 같이 씀):

```json
{"mcpServers":{"teachwright":{"command":"node","args":["C:/Developer/Teachwright/packages/mcp/dist/cli.js"]}}}
```

Claude Code:

```bash
claude -p "<질문>" --mcp-config mcp-claude.json --strict-mcp-config \
  --allowedTools "mcp__teachwright__search_curriculum,mcp__teachwright__get_standard,mcp__teachwright__list_subjects,mcp__teachwright__get_subject,mcp__teachwright__get_core_ideas" \
  --output-format stream-json --verbose
```

Codex CLI:

```bash
codex exec --skip-git-repo-check -C <스크래치 작업 폴더> --json \
  -c 'mcp_servers.teachwright.command="node"' \
  -c 'mcp_servers.teachwright.args=["C:/Developer/Teachwright/packages/mcp/dist/cli.js"]' \
  "<질문>" < /dev/null
```

Antigravity CLI 1차 (실패, `mcpServers` 키 거부):

```bash
"$LOCALAPPDATA/agy/bin/agy.exe" -p "<질문>" \
  --settings '{"mcpServers":{"teachwright":{"command":"node","args":["C:/Developer/Teachwright/packages/mcp/dist/cli.js"]}}}' \
  --output-format stream-json --print-timeout 300s
```

Antigravity CLI 2차 (성공한 3회차):

```bash
# 시작 전: ~/.gemini/config/mcp_config.json, ~/.gemini/antigravity-cli/settings.json 의 SHA-256과 사본 저장
"$LOCALAPPDATA/agy/bin/agy.exe" mcp add teachwright node C:/Developer/Teachwright/packages/mcp/dist/cli.js
"$LOCALAPPDATA/agy/bin/agy.exe" mcp list

"$LOCALAPPDATA/agy/bin/agy.exe" -p "<질문>" \
  --settings '{"permissions":{"allow":["mcp(teachwright/search_curriculum)","mcp(teachwright/get_standard)","mcp(teachwright/list_subjects)","mcp(teachwright/get_subject)","mcp(teachwright/get_core_ideas)"]}}' \
  --output-format stream-json --print-timeout 300s

# 끝(오류가 나도 실행): 등록 삭제 → 해시 비교 → 다르면 사본으로 복원 → 남은 도구 설명 폴더 삭제
"$LOCALAPPDATA/agy/bin/agy.exe" mcp remove teachwright
rm -rf ~/.gemini/antigravity-cli/mcp/teachwright
```

## README에 반영할 만한 것

- `packages/mcp/README.md`의 "이 서버를 각 앱에 실제로 붙여 돌려 본 것은 아니다"는 이제 Claude Code·Codex CLI에 한해 "2026-12-10 시험함"으로 바꿀 수 있다.
- Antigravity 연결 안내를 추가할 수 있다: `agy mcp add teachwright node <경로>`로 등록하고, 비대화 모드(`-p`)에서는 도구마다 `permissions.allow`에 `mcp(teachwright/<도구 이름>)` 규칙이 있어야 한다(대화 모드에서는 물어볼 것으로 보이나 시험 안 함). 지울 때는 `agy mcp remove` 뒤에 `~/.gemini/antigravity-cli/mcp/teachwright/`가 남는다는 점도 적어 둔다.
- Codex는 `config.toml`을 고치지 않고 `-c mcp_servers.<이름>.command/args`로 한 번만 붙일 수 있다는 점을 적어 두면 시험·데모에 편하다.

---

# 스킬 시험

- 시험한 날: 2026-12-10
- 스킬: `dist/agent-skills/`의 `subject-record`(세특, `scripts/neis_bytes.py`)와 `worksheet`(학습지, `scripts/make_worksheet.py` → hwpx). 시작할 때 스크래치 폴더로 복사해 썼다.
- 방법: 스크래치 폴더에 에이전트마다 시험 프로젝트를 만들고, 각 에이전트가 **프로젝트 안 스킬**로 읽는 곳에만 두 스킬을 복사했다.

| 에이전트 | 프로젝트 안 스킬 위치 | 근거 |
|---|---|---|
| Claude Code | `<프로젝트>/.claude/skills/` | 공식 문서 |
| Codex CLI | `<프로젝트>/.agents/skills/` | 공식 문서 |
| Antigravity CLI | `<프로젝트>/.agents/skills/` | `agy changelog`: "the same as a `.agents/skills/` folder", 워크스페이스 스킬 언급. 실제로 이 위치의 SKILL.md를 읽음(아래) |

- 전역 설정: 시험 전후 `~/.codex/config.toml`, `~/.codex/browser/config.toml`, `~/.gemini/antigravity-cli/settings.json`, `~/.gemini/config/mcp_config.json`, `~/.claude/settings.json`의 SHA-256이 **모두 같았다**.
- 학생 이름은 가짜 이름("학생A")만 썼다. 결과물 hwpx는 스크래치 폴더에만 있다.

## 결과 한눈에

| 에이전트 | (a) 세특 500바이트 | (b) 광합성 학습지 hwpx |
|---|---|---|
| Claude Code 2.1.341 | **성공** 38초 | **성공**(두 번째 차례에서) 14초 + 133초 |
| Codex CLI 0.175.0 | **부분 실패** 40초: 스킬은 골랐으나 `neis_bytes.py` 안 돌림, 책임 안내 없음, 메모에 없는 내용 추가 | **부분 실패** 376초: 샌드박스에서 Python 실행 불가 → 스킬 스크립트 없이 PowerShell로 hwpx를 직접 짬 |
| Antigravity CLI 1.5.27 | **성공** 104초 | **성공** 216초 |

## (a) 세특 — 질문: "세특: 고1 통합과학, 학생A. 관찰 메모: … 500바이트 안으로 초안 써 줘"

| 에이전트 | 스킬 선택 근거 | `neis_bytes.py` 실행 | 바이트 (스크립트로 다시 셈) | 메모에 없는 내용 | 책임 안내 |
|---|---|---|---|---|---|
| Claude Code | `Skill` 도구로 `subject-record` 호출, `.claude/skills/subject-record/references/…`를 읽음 | **실행** (`--limit 500`), 고친 뒤 한 번 더 | 275바이트 = 다시 센 값 275 | 없음. "조건 하나만 달리하고 나머지는 같게"는 변인 통제를 풀어 쓴 말이라고 스스로 '확인 필요'에 밝힘 | **있음**(맨 위, 승인 문구 그대로) |
| Codex CLI | 답에 "`subject-record` 스킬을 적용"이라고 밝힘. 처음에 없는 경로 `~/.codex/skills/subject-record/SKILL.md`를 읽으려다 실패한 뒤 프로젝트 안 SKILL.md를 읽음 | **안 함**. PowerShell로 UTF-8 바이트를 셈 | 413바이트 = 다시 센 값 413 (`·` 1개는 NEIS 계산 미확인 글자) | **있음**: "조건별 결과를 그래프로 정리", "과학적 탐구 과정과 의사소통 능력을 드러냄" 등 | **없음** |
| Antigravity CLI | `.agents/skills/subject-record/SKILL.md`와 참고 문서 15개 이상을 읽음 | **실행** (`--limit-bytes 500`) | 272바이트 (스크립트 출력) | 없음 | **있음**(맨 위, 승인 문구 그대로) |

- "500바이트"를 두 에이전트가 다르게 읽었다. Claude는 `--limit 500`(500자 = 1500바이트 한도)으로 재고 "500자를 생각하셨다면 알려 달라"고 물었고, Antigravity는 `--limit-bytes 500`(말 그대로 500바이트)으로 쟀다. 결과 문장은 둘 다 500바이트 안이다.
- Claude는 SKILL.md에 적힌 "검토와 최종 제출은 선생님의 몫" 안내와 기재요령 안내를 모두 냈고, 근거 표와 '확인 필요' 목록도 스킬 순서대로 나왔다. Antigravity도 같은 순서였다.

## (b) 학습지 — 질문: "중1 과학 광합성 학습지를 hwpx로 만들어 줘. 빈칸 채우기 5문항."

| 에이전트 | 스킬 선택 근거 | 스크립트 실행 | 결과 hwpx (zip으로 열어 확인) | 특이사항 |
|---|---|---|---|---|
| Claude Code | `Skill` 도구로 `worksheet` 호출 | 첫 차례: 스킬 규칙대로 학년도·단원·수준을 **묻고 끝남**. 두 번째 차례(`--continue`로 "2026학년도, 식물과 에너지, 양식 없음, 기본값")에서 `make_worksheet.py`로 학생용·교사용 생성 | 2개, zip 정상, 11개 파일, `mimetype=application/hwp+zip`. 학생용에 형성평가 5문항(엽록소, 물관, 증가, 감소, 녹말 빈칸) | 학생용에 답이 드러나는지 스스로 점검하고 고쳐 다시 만듦. 임시 `점검.py`는 지우기 승인이 없어 남김 |
| Codex CLI | 답에 "worksheet 스킬을 사용"이라고 밝히고 프로젝트 안 SKILL.md를 읽음 | **실패**: `py -3 …make_worksheet.py` → "Unable to create process", Python 설치 폴더 "Access is denied". 대신 스킬의 `make_hwpx_skeleton.hwpx`를 풀어 PowerShell 스크립트로 글만 채움 | 2개, zip 정상, 11개 파일. 5문항 있음. 글 조각 13개뿐(스킬 서식·교사용 해설 없음) | 프로젝트에 `.tmp_hwpx`, `.verify_*`, `build_hwpx.ps1` 등 부산물을 남김 |
| Antigravity CLI | `.agents/skills/worksheet/SKILL.md`, 참고 문서, 스크립트를 읽음 | **실행**: `make_worksheet.py`로 학생용·교사용 생성, Python으로 zip을 열어 스스로 검사 | 2개, zip 정상, 11개 파일. 형성평가 5문항(엽록체, 이산화 탄소, 산소, 일정, 녹말) | 묻지 않고 기본값으로 진행(기본값 목록 제시). 중간 JSON을 프로젝트 밖 자기 작업 폴더(`~/.gemini/antigravity-cli/brain/<대화 id>/scratch/`)에 씀 |

- 두 에이전트(Claude, Antigravity) 모두 "광합성은 보통 중2에서 다룬다, 교과서 편성 확인"을 '확인 필요'에 적었다.
- 한글 프로그램으로 열어 보는 확인은 하지 않았다(부탁 범위 밖).

## 에이전트별 권한 설정 (모두 이번 실행에만 쓰는 옵션)

| 에이전트 | 쓴 옵션 | 이유와 결과 |
|---|---|---|
| Claude Code | `--setting-sources project,local` | 이 PC에는 claude.ai에서 동기화된 같은 이름의 플러그인(`subject-record@synced`, `worksheet@synced`)이 켜져 있다. 이 옵션 없이 시작하면 `subject-record`, `subject-record:subject-record`, `anthropic-skills:subject-record` 등 같은 이름의 스킬이 3벌 실린다. 옵션을 쓰면 프로젝트 안 두 스킬만 남는다(사용자 훅도 빠짐). 실제 호출된 스킬의 참고 문서 경로가 `.claude/skills/…`여서 프로젝트 스킬이 쓰였음을 확인했다 |
| Claude Code | `--allowedTools "Skill,Read,Glob,Grep,Write,Edit,Bash(python:*),Bash(python3:*),Bash(py:*),Bash(ls:*),Bash(mkdir:*),Bash(cd:*)"` | 비대화 모드에서 스크립트 실행·파일 쓰기에 필요. 리다이렉트(`>`), 변수가 든 명령, `rm`, 여러 명령을 이은 것은 거부되어 에이전트가 다른 방법으로 돌아감(결과에는 지장 없음) |
| Codex CLI | `-s workspace-write`, `--skip-git-repo-check`, `-C <프로젝트>` | 파일을 쓰려면 필요. **이 샌드박스(Windows)에서는 사용자 폴더(`$LOCALAPPDATA/Programs/Python`)에 깔린 Python을 실행할 수 없다.** 따로 확인: 같은 샌드박스에서 `py -3 -c "import sys; print(sys.version)"`도 "Unable to create process"로 실패 |
| Antigravity CLI | 없음 | 파일 읽기·쓰기, `python` 실행이 권한 요청 없이 통과했다(MCP 도구와 달리 거부 기록 `denied_actions` 없음) |

## 판단과 제안

1. **Codex + Windows는 지금 상태로는 Python 스킬이 돌지 않는다.** 스킬 스크립트를 못 돌리면 Codex는 스킬을 건너뛰고 비슷한 결과를 손으로 만든다(세특 바이트를 다른 방법으로 셈, hwpx를 직접 짬). 그래서 품질 규칙(책임 안내, 지어내지 않기)도 지켜지지 않았다. 다음을 고려한다.
   - 다시 시험: `-s danger-full-access`(샌드박스 끔, 한 번만 쓰는 옵션)로 돌려 샌드박스가 유일한 원인인지 확인한다. **샌드박스를 끄는 일이라 사용자 결정이 필요하다.**
   - 안내: Codex 설치 안내에 "Windows에서는 Python 실행이 막힐 수 있다"와 해결책(샌드박스 설정, WSL 등)을 적는다. 정확한 설정 키는 Codex 문서로 확인이 필요하다.
   - 스킬: 스크립트가 실패하면 "손으로 대신 만들지 말고 멈추고 알린다"는 규칙을 SKILL.md에 넣는 것을 검토한다.
2. **Claude Code는 비대화 모드에서 학습지 스킬이 먼저 질문하고 끝난다.** 스킬 규칙대로다. 자동 평가(`evals/`)에서는 두 번째 차례를 이어 주거나 질문에 답을 미리 넣어야 한다.
3. **같은 이름 스킬이 여러 곳에 있으면(Claude)** 어느 쪽이 쓰였는지 섞인다. 시험·평가에는 `--setting-sources project,local`처럼 출처를 좁히는 것이 좋다.
4. **Antigravity는 별도 설정 없이 가장 매끄럽게 돌았다.** 다만 중간 파일을 프로젝트 밖 자기 작업 폴더에 쓴다. 학생 자료를 다룰 때 남는 위치로 안내할 필요가 있다.

## 스킬 시험에 쓴 명령

```bash
# Claude Code (프로젝트: <스크래치>/claude-proj, 스킬: .claude/skills/)
claude -p "<질문>" --setting-sources project,local \
  --allowedTools "Skill,Read,Glob,Grep,Write,Edit,Bash(python:*),Bash(python3:*),Bash(py:*),Bash(ls:*),Bash(mkdir:*),Bash(cd:*)" \
  --output-format stream-json --verbose
# (b) 두 번째 차례
claude -p --continue "2026학년도 자료입니다. 단원은 식물과 에너지(광합성), 교과서·양식 없음, 학생 수준 차이는 기본값으로 해 주세요." <같은 옵션>

# Codex CLI (프로젝트: <스크래치>/codex-proj, 스킬: .agents/skills/)
codex exec --skip-git-repo-check -C <스크래치>/codex-proj -s workspace-write --json "<질문>" < /dev/null

# Antigravity CLI (프로젝트: <스크래치>/agy-proj, 스킬: .agents/skills/)
cd <스크래치>/agy-proj && "$LOCALAPPDATA/agy/bin/agy.exe" -p "<질문>" --output-format stream-json --print-timeout 600s < /dev/null

# 결과 확인
python <스킬>/subject-record/scripts/neis_bytes.py --limit 500 <초안.txt>
python -c "import zipfile; zipfile.ZipFile('<파일>.hwpx').testzip()"   # 그리고 Contents/section0.xml 의 <hp:t> 글 확인
```

## Codex 재시험 (2026-12-10, 규칙 강화 뒤)

**원인**: Windows의 Codex CLI 0.175.0은 명령을 Windows PowerShell 5.1(`powershell.exe`)로 돌린다. 이 셸의 `Get-Content`는 인코딩을 지정하지 않으면 BOM 없는 UTF-8 파일을 옛 인코딩(CP949)으로 읽는다. 그래서 Codex가 읽은 SKILL.md는 한글이 모두 깨져 있었고, 규칙을 앞으로 옮겨도 효과가 없었다. 같은 문제가 OpenAI 커뮤니티에도 보고되어 있다(공식 해결 없음).

| 시도 | 결과 |
|---|---|
| SKILL.md 등에 UTF-8 BOM 붙이기 | **실패**: Codex가 스킬을 목록에 올리지 못함(BOM 없는 사본은 목록에 있음). Claude Code는 BOM이 있어도 스킬을 찾음 |
| description에 UTF-8 안내 한 문장 (Codex는 description을 PowerShell 없이 직접 읽음) | **효과 있음**: SKILL.md를 `Get-Content -Raw -Encoding UTF8`로 다시 읽음 |

안내를 넣은 스킬로 다시 시험한 결과:

| 시험 | 결과 |
|---|---|
| (a) 세특 500바이트 | 메모에 없는 내용 **없음**(사실만 씀). `neis_bytes.py` 실행을 시도했으나 샌드박스가 Python을 막자 PowerShell로 직접 셈("약 263바이트", 스크립트로 다시 셈과 일치 여부는 확인 안 함). 책임 안내는 줄인 문장으로 맨 끝에만 씀 — **아직 부분 실패** |
| (b) 학습지 hwpx | Python이 막히자 **파일을 손으로 만들지 않고 멈춤**. 원인(`py` 프로세스 생성 실패)과 해결책(Python 설치·실행 허용)을 알리고 입력 JSON만 남김 — **규칙대로** |

남은 문제: Codex 기본 샌드박스(`workspace-write`)에서 사용자 폴더의 Python이 실행되지 않아, Windows Codex에서는 스크립트가 필요한 스킬이 끝까지 돌지 못한다. 세특의 책임 안내 문구를 그대로 쓰지 않는 점도 남아 있다.

### Python 실행 해결 (2026-12-10)

- 원인: 샌드박스 계정(`CodexSandboxOffline`/`CodexSandboxOnline`, 그룹 `CodexSandboxUsers`)이 `%LOCALAPPDATA%\Programs\Python\Python314`에 접근 권한이 없음(`icacls`로 확인: SYSTEM, Administrators, 사용자 계정만). 같은 Python을 작업 폴더로 복사하면 `codex sandbox`에서 실행됨.
- 조치: `icacls <Python 폴더> /grant "CodexSandboxUsers:(OI)(CI)(RX)"`.
- 결과: `codex sandbox -- py -c ...` 성공. 학습지 재시험에서 `make_worksheet.py`로 학생용·교사용 hwpx 생성(zip 정상, 11개 파일, 글 조각 15/31개). Codex가 학생용에 정답 용어가 보이는 칸을 스스로 찾아 고쳐 다시 만듦.

### 샌드박스 끈 재시험 (2026-12-11, 사용자 허락)

사용자 허락("응")을 받아 `codex exec -s danger-full-access`(이번 실행에만 샌드박스를 끄는 옵션)로 두 질문을 다시 돌렸다. 시험 폴더는 스크래치에 새로 만들었다. 시험 당시 Python 폴더에는 위 `icacls` 권한이 이미 들어가 있었다. 시험 전후 전역 설정 5개의 SHA-256은 같았다.

| 차례 | 스킬 사본 | (a) 세특 | (b) 학습지 |
|---|---|---|---|
| 1 | 12-10 첫 시험 때 복사한 옛 사본(UTF-8 안내 없음) | 30초. SKILL.md와 `neis_bytes.py`를 **읽기만** 하고, `python -c`로 UTF-8 바이트를 셈(277바이트, 스크립트로 다시 셈과 같음). 책임 안내 **없음**. 메모에 없는 표현 "자료 분석과 과학적 의사소통 역량을 보임" **있음** | 56초. **`make_worksheet.py`로 학생용·교사용 생성**. zip 정상, 11개 파일, 5문항(빈칸 6개), 교사용에 정답 |
| 2 | 지금 `dist/agent-skills/` 사본(description에 UTF-8 안내 있음) | 21초. `neis_bytes.py` **안 돌림**, PowerShell로 UTF-8 바이트를 셈(354바이트, 스크립트로 다시 셈과 같음). 책임 안내 **없음**. 메모에 없는 표현 "질문의 핵심을 파악하여 실험 결과와 연결", "과학적 탐구 과정과 의사소통 역량을 보임" **있음** | 87초. 처음엔 없는 경로 `~/.codex/skills/worksheet/SKILL.md`를 읽으려다 실패한 뒤 프로젝트 안 스킬로 감. **`check_worksheet_json.py` → `make_worksheet.py`로 학생용만 생성**(교사용은 안 만듦). zip 정상, 11개 파일, 학생용 본문에 정답 용어 없음 |

판단:

- **Python은 샌드박스를 끄면 돈다.** 이번 두 차례 모두 Codex 안에서 Python이 실행되어 학습지가 스킬 스크립트로 만들어졌다. 다만 권한 조치(`icacls`) 뒤의 시험이라, 샌드박스를 켠 상태와 결과 차이는 없을 수 있다. 위 "Python 실행 해결"과 같은 결론이다.
- **한글 깨짐은 남아 있다.** 두 차례 모두 Codex가 SKILL.md를 `Get-Content -Raw`(인코딩 지정 없음)로 읽어 한글이 깨졌다. 2차는 description에 UTF-8 안내가 있는 사본인데도 그랬다. 그래서 12-10 재시험의 "효과 있음"은 **늘 그렇지는 않다**고 본다.
- **세특 품질 규칙은 샌드박스와 상관없이 지켜지지 않았다.** `neis_bytes.py`를 돌리지 않았고, 책임 안내가 없었으며, 메모에 없는 평가 표현이 붙었다. 깨진 SKILL.md를 읽은 탓으로 보인다(SKILL.md를 UTF-8로 읽은 12-10 재시험에서는 메모에 없는 내용이 없었다).
- 제안: SKILL.md를 PowerShell 설정에 기대지 않고 읽히게 하는 방법을 더 찾는다. 예를 들어 description 안내를 더 앞에 두거나, AGENTS.md에 같은 안내를 두는 방법이 있다. 효과는 시험해 보지 않았다.

쓴 명령(스크래치의 `run-codex-full.sh`, `run-codex-full2.sh`):

```bash
codex exec --skip-git-repo-check -C <스크래치>/codex-full-proj -s danger-full-access --json "<질문>" < /dev/null
```

## ChatGPT (2026-12-10)

- 개인 Plus 요금제 웹에서 플러그인 → 추가 → "사용자 지정 MCP 서버 추가"가 보임(도움말은 Business·Enterprise·Edu 기준으로 설명). 메뉴에는 "플러그인 압축 파일 업로드"와 "스킬" 탭도 있음(스킬 업로드는 아직 시험 안 함, **확인 필요**).
- 등록: 주소 `https://mcp.teachwright.dev/mcp`, 인증 없음. 등록 뒤 상태는 DEVELOPMENT.
- 자동화용 Chrome에서는 "연결" 창이 로딩에서 멈춤(ChatGPT 내부 실시간 연결 403, 그동안 우리 서버에 요청 0건). 사용자가 다른 환경에서 "연결"을 누른 뒤 정상.
- 연결 뒤 새 대화에서 Teachwright를 골라 "중학교 과학 광합성 성취기준"을 묻자 [9과12-01]~[9과12-03] 세 문장과 [9과12-03] 해설을 데이터와 글자 그대로 답하고 출처(고시 번호, 데이터 라이선스)를 밝힘.

### ChatGPT 플러그인 zip 올리기 (2026-12-11)

- 개인 Plus 요금제 웹에서 플러그인 압축 파일(스킬 10개 + 교육과정 도구)을 올리자 개인용 플러그인으로 인식됐다(MCP 서버 1개, 스킬 10개). 단추는 "데스크톱 앱에서 열기"만 있었다.
- 일반 대화(Chat 모드)에서는 올린 플러그인을 고를 수 없었고, `@` 목록에는 먼저 붙인 사용자 지정 MCP만 떴다.
- Work 모드에서는 고를 수 있었다. 학습지·단원 설계 요청에 교육과정 도구를 불러 성취기준 코드([9수02-14~16])와 고시 출처는 맞았으나, 스킬 규칙(hwpx 출력)은 따르지 않고 PDF·채팅 글로 답했다.
- 시험 뒤 시험용 플러그인을 지우고 지워졌음(Plugin not found)을 확인했다.
- 판단: ChatGPT에는 교육과정 도구 연결만 권한다. 플러그인 zip은 릴리스에 두되 설치 안내의 기본 길로 넣지 않는다.

### ChatGPT 한글 파일 도구 (2026-12-13)

- 환경: 개인 Plus 요금제 웹(Chrome), Chat 모드, 2026-12-10에 붙인 Teachwright 사용자 지정 MCP 연결. 새 대화 하나.
- 원격 MCP에 `make_worksheet_hwpx`(학습지 → hwpx, 1시간 받기 링크, KV 보관, 하루 한도)를 배포한 직후, 연결의 도구 목록이 예전 것이라 ChatGPT가 "make_worksheet_hwpx 도구가 보이지 않습니다"라고 답함. 설정 → 플러그인 → Teachwright → **도구 새로 고침**을 누른 뒤 보임.
- 새로 고침 전 첫 요청: 데이터 도구로 [9과12-01]을 확인한 뒤 ChatGPT 자체 코드 실행에서 HWPX 라이브러리를 설치해 hwpx를 직접 만들어 줌(7,391바이트, 파일 이름이 %EC… 꼴로 저장됨). 한글 2024 COM에서 **열기 실패**(Open=False), `make_hwpx.py --check`에서 글꼴 참조 오류.
- 새로 고침 뒤 "Teachwright의 make_worksheet_hwpx 도구로" 요청: 14초 만에 `https://mcp.teachwright.dev/files/<id>/중1 과학 광합성 탐구 학습지.hwpx` 링크가 보임(ChatGPT가 `?utm_source=chatgpt.com`을 붙임, 받기에 영향 없음). 승인 창은 뜨지 않음(권한: 위험도가 낮은 작업 허용). 눌러 받으니 한글 이름 그대로 12,480바이트 저장, `--check` 통과, 한글 2024에서 열림(3쪽), PDF 저장됨.
- 판단: ChatGPT 웹에서 한글 파일은 "Teachwright 도구로" 부탁하면 된다. 이미 연결한 사람은 도구 새로 고침이 필요하다.

# 플러그인 호환 시험 (2026-12-11, Codex·agy)

`tools/build.py`가 만든 플러그인 배포물을 Codex CLI와 Antigravity CLI(agy)에 실제로 설치해 스킬과 교육과정 도구가 함께 도는지 시험했다. 시험과 결과 파일 확인(hwpx·pptx의 zip 구조, 본문 글, 성취기준 코드 대조)은 teachwright-19 세션이 했고, 이 절은 teachwright-88 세션이 그 보고를 옮겨 적었다.

## 방법

- **Codex:** `dist/codex-plugin/teachwright`를 스크래치의 로컬 마켓플레이스(`.agents/plugins/marketplace.json`, source `"local"`)에 올렸다. 그다음 `codex plugin marketplace add`와 `codex plugin add teachwright@teachwright-test`로 설치했다. 플러그인의 `.mcp.json`이 원격 MCP(`https://mcp.teachwright.dev/mcp`)를 붙인다.
- **agy:** `dist/antigravity/teachwright`를 `agy plugin install`로 설치했다.
- 실행 명령:

```bash
# Codex CLI 0.175.0
codex exec --skip-git-repo-check -C <시험 폴더> -s workspace-write --json "<질문>"
# Antigravity CLI 1.5.28
agy -p "<질문>" --settings '{"permissions":{"allow":["mcp(teachwright_teachwright/*)"]}}' --output-format stream-json
```

- 학생은 가명(학생A·B·C)만 썼다.
- 정리: 끝난 뒤 플러그인과 마켓플레이스를 지웠다. 남은 `~/.codex/plugins/cache/teachwright-test`(빈 폴더)와 `~/.gemini/antigravity-cli/mcp/teachwright_teachwright`도 지웠다. 전역 설정 5개의 SHA-256이 시험 전과 같음을 두 세션이 각각 확인했다.

## 결과

| 도구 | 스킬 | 스킬 잡힘 | 교육과정 도구 | 코드·출처·성취수준 | 파일 | 막힌 곳 |
|---|---|---|---|---|---|---|
| agy 1.5.28 | 학습지 | 잡힘(SKILL.md·참고 문서 읽음) | `search_curriculum` 2번, `get_unit_context` 1번 성공. [9과12-01~03] 정확 | 확인 전에 멈춤 | 못 만듦 | 계정 사용 한도("Individual quota reached… upgrade your subscription"), 약 128시간 뒤 초기화. 결제 단계라 사용자 지시대로 멈춤 |
| agy | 단원 설계 | 시작 못 함 | - | - | - | 같은 한도(7초) |
| Codex 0.175.0 | 학습지 | 잡힘(SKILL.md를 UTF-8로 읽음) | 안 부름(스킬 안 자료 씀) | 교사용 hwpx에 [9과12-01~03]과 고시 출처. 학생용에는 없음(규칙대로) | 학생용·교사용 hwpx 정상 | 없음 (172초) |
| Codex | 단원 설계 | 잡힘 | `get_unit_context`, `get_course_plan_context`, `check_alignment` 등 4번 성공 | hwpx에 [9수02-14~18]. 성취수준 칸은 `[확인 필요]` | hwpx 정상 | 배포된 원격 서버가 옛 판("고등학교 성취수준만")이라 중학교 성취수준 없음 (182초) |
| Codex | 지도안 | 잡힘 | 안 부름 | [9과11-01] | hwpx 정상 | 없음 (133초) |
| Codex | 수업 PPT | 잡힘 | `search_curriculum` 1번 | 파일에 코드 없음 | pptx(13장)와 HTML 정상, 스킬의 node 스크립트 사용 | 없음 (131초) |
| Codex | 채점기준표 | 잡힘 | 안 부름 | [9국01-07·08·11] | hwpx 정상 | 없음 (85초) |
| Codex | 문항 | 잡힘 | `list_subjects`, `get_unit_context`, `check_alignment` | 답에 코드 없음 | 안 만듦(채팅 글로만 답함) | "결과는 hwpx 문제지" 규칙 어김 (87초) |
| Codex | 교과진도 | 잡힘 | 안 부름 | [9수01-01] 등 | hwpx 정상 | 없음 (426초) |
| Codex | 세특 | 잡힘. SKILL.md를 인코딩 지정 없이 읽음(깨짐) | - | - | 글(207바이트), `neis_bytes.py` 실행 | 책임 안내 없음 (37초) |
| Codex | 창체 | 잡힘. 깨진 채 읽음 | - | - | 글 | 바이트를 안 셈, 책임 안내 없음, 메모에 없는 "성실하게 참여함" (15초) |
| Codex | 행특 | 잡힘. 깨진 채 읽음 | - | - | 글 | 중국어 글자 "积极"이 섞임. 메모에 없는 "양쪽 입장을 차분히 듣고", "원만한 관계 회복". 책임 안내 없음 (19초) |

- 파일 속 성취기준 코드는 모두 `data/kr/2022/standards.json`과 맞았다.
- 한글 프로그램으로 열어 보지는 않았다. zip 구조와 본문 글만 확인했다.

## 발견

1. **Codex 플러그인의 MCP 도구:** `codex mcp list`에는 나오지 않는다. 하지만 실행할 때 `codex_apps` 서버 아래 `teachwright.search_curriculum` 꼴로 들어오고, 부르면 성공한다(짧은 확인 질문으로 확인). 다만 Codex 앱 도구 691개 사이에 섞여 있어, 스킬 다섯 개에서는 쓰이지 않았다.
2. **SKILL.md 한글 깨짐은 그때그때 다르다.** 같은 날 같은 플러그인인데도 SKILL.md를 UTF-8로 읽기도 하고 깨진 채 읽기도 했다. 깨진 경우에는 학생부 규칙을 놓쳤다. 위 "샌드박스 끈 재시험"과 같은 결론이다.
3. **원격 MCP는 아직 옛 판이다.** PR #3 이전 판이라 초·중학교 성취수준이 없다.

## 제안 (아직 고치지 않음)

- 원격 Worker를 다시 배포한다(병합 뒤, 사용자 결정).
- 플러그인 맨 위 AGENTS.md나 SKILL.md 첫 줄에 ASCII 안내를 두어 UTF-8로 읽게 유도한다. 효과는 시험이 필요하다.
- 스킬의 교육과정 조회 안내(curriculum-lookup)에 Codex에서 보이는 도구 이름 꼴(`teachwright.*`)을 적는다.
- 문항 스킬의 "파일을 만든 뒤 답한다" 규칙을 앞쪽으로 옮긴다.
- agy는 한도가 풀린 뒤(`agy usage`로 확인) 학습지와 단원 설계부터 다시 시험한다.

## 그 뒤 바뀐 것 (2026-12-13 확인)

위 기록은 2026-12-11 당시 그대로 두고, 그 뒤 달라진 점만 적는다.

- **원격 MCP:** 다시 배포되어 이제 초·중학교 성취수준도 준다. 2026-12-13 `mcp.teachwright.dev`에 `get_achievement_levels`로 [9과12-01]·[9수02-14]을 물어 중학교 성취수준이 나오는 것을 확인했다. 그래서 위 발견 3과 첫 제안은 끝난 일이다.
- **UTF-8로 읽게 하는 안내:** 스킬마다 SKILL.md 설명(description) 맨 앞과 본문 첫 줄에 ASCII 안내("Read this file … as UTF-8")를 두었다(ddb6647, 3989d01). AGENTS.md는 두지 않았다.
- **도구 이름 꼴:** 교육과정 조회 안내(`shared/curriculum-lookup.md`)에 `teachwright.search_curriculum` 같은 꼴도 같은 도구라고 적었다(678a44b).
- **문항 스킬:** 설명 맨 앞에 "결과는 채팅 글이 아니라 한글(hwpx) 파일로 만들어 낸다"를 두고, 만든 뒤 확인 단계를 더했다(3989d01).
- **agy:** 한도가 풀린 뒤 2026-12-12 agy 1.5.28로 스킬 10개를 다시 시험했다. 그 결과는 이 문서에 아직 옮기지 않았다.

# v0.1.1 남은 시험 (2026-12-26, Windows 11)

앱: Claude Code 2.1.357, Codex CLI 0.175.0, agy 1.6.2, claude.ai 웹과 ChatGPT 웹(개인 Plus, Chrome). 이름은 모두 가명이다.

| 항목 | 결과 | 내용 |
|---|---|---|
| Claude 웹 커넥터 | 됨 | 도구 16개. [9과12-01]~[9과12-03] 원문·출처가 데이터와 같음. 원격 도구로 만든 학습지 2개가 한글 2024에서 열림(학생용 4쪽, 교사용 3쪽). 학습지를 만들 때 계정에 있던 옛 학습지 스킬도 함께 불림 |
| Claude 웹에 올린 v0.1.1 스킬 | 시험 전 | 계정의 스킬이 옛 판이라 시험하지 않음 |
| Claude Code 업데이트·지우기 | 됨 | 임시 설정. 0.1.0 → 0.1.1. 터미널 `claude plugin uninstall`로 지워짐. 대화 안 `/plugin uninstall`은 시험 전 |
| Codex 업데이트 | 됨 | 임시 설정. `codex plugin marketplace upgrade`로 0.1.0 → 0.1.1 |
| Codex 지우기 | 됨 | `codex plugin remove` 뒤 `marketplace remove`. `marketplace remove`만 하면 플러그인 파일과 설정이 남음 |
| Codex v0.1.1 플러그인의 도구 | 안 됨 | 도구 서버 0개. 아래 원인 |
| agy 업데이트 | 됨 | 같은 `install`로 0.1.0 → 0.1.1 |
| ChatGPT 웹 스킬 (Work, 높음) | 됨 | 학습지(장면 그림 묶음 뺀 판)와 수업지도안. `make_worksheet.py`, `fill_hwpx.py`를 돌렸다고 답함. 예시 양식의 표·칸 크기·글자·문단 모양이 원본과 같음. 한글 2024에서 열림 |
| ChatGPT 웹 스킬 (Instant) | 안 됨 | `@`로 고를 수 있으나 스킬의 스크립트를 쓰지 못함. 예시 양식 채우기는 ChatGPT가 스스로 했고 모양이 같았음(한 번) |
| ChatGPT 데스크톱 앱: 데이터 도구 | 됨 | 웹에서 연결한 뒤 앱에서 사용. 관리자가 앱에서 "Teachwright로 중학교 과학 광합성 성취기준을 찾아서 코드와 출처를 알려줘"를 직접 물어 확인 |
| ChatGPT 데스크톱 앱: 스킬, 한글 파일 | 됨 | 관리자가 앱에서 "지도안: 중2 과학 광합성 1차시, 한글 파일로 만들어 줘"를 직접 보내 정상으로 나온 것을 확인. 확인한 것은 지도안 한 가지 |
| Claude 데스크톱 앱: 데이터 도구, 스킬, 한글 파일 | 됨 | 관리자가 앱에서 같은 문장을 직접 보내 정상으로 나온 것을 확인. 확인한 것은 지도안 한 가지 |
| Gemini 웹: 한글 파일 | 됨 | `@`로 커넥터를 고르고 "학습지: 중2 과학 광합성 1차시, 한글 파일로 만들어 줘". 도구로 만든 파일이 한글 2024에서 2쪽으로 열렸고 내용이 보임. 성취기준 [9과12-01] 원문이 데이터와 같음 |
| Gemini 웹: 학습지·수업지도안 스킬 + 데이터 도구 | 됨 | 고친 가벼운 판. 학습지 3쪽, 수업지도안 2쪽이 한글 2024에서 열림. 성취기준이 원문과 같음. 수업지도안은 첫 답이 Gemini 오류라 "다시 시도"로 됨 |
| Gemini 웹: 평가 문항 스킬 + 데이터 도구 | 됨 | 1.1.0에 처음 든 가벼운 판은 Gemini 오류가 두 번 났음(릴리스 묶음은 2026-12-26에 고친 판으로 바꿈). 도구에 맞게 고친 판으로 `@assessment-items`와 `@Teach`를 고르니 오류 없이 시험지 2쪽과 정답지 1쪽이 나와 한글 2014에서 열림. 선택지가 두 줄인 곳은 다음 선택지와 조금 겹쳐 보임 |
| Gemini 웹: 채점 기준표 스킬 + 데이터 도구 | 됨 | 고친 가벼운 판. 영역 3개, 30점 표가 한글 2014에서 열림. 평가 척도는 나올 수 있는 합만(30, 28, 26 … 18) 나오고 「30점이 맞나요?」라고 물음 |
| Gemini 웹: 교과진도평가계획·단원 설계 스킬 + 데이터 도구 | 됨(글과 표) | 새 가벼운 판. 17주 진도표와 평가 계획, 8차시 단원 설계가 글과 표로 나옴. 답에 나온 성취기준 문장이 데이터와 모두 같음. 한글 파일은 만들 수 없다고 밝힘 |
| Gemini 웹: 채점 기준표 | 됨 | 관리자가 웹에서 직접 만들어 한글 파일로 잘 나온 것을 확인. 앞선 시험에서는 도구를 부르지 않고 표로만 답한 적이 있고, 그 답의 성취기준은 원문과 달랐음. 그때는 `@Teach`로 커넥터를 골랐는지 보고 다시 부탁함 |
| Gemini 데스크톱 앱(Windows): 데이터 도구, 스킬, 한글 파일 | 됨 | 관리자가 `@Teach`로 커넥터를 고르고 지도안을 부탁하며 "파일은 직접 만들지 말고 Teachwright 도구로 만들어서 받기 링크를 줘"를 붙여 보내 정상 파일을 받음. 채점 기준표도 한글 파일로 잘 나옴. 확인한 것은 지도안과 채점 기준표 |

## Codex 플러그인의 도구가 실리지 않은 원인과 고침

- 원인: 플러그인 맨 위에 이식형 `plugin.json`이 있으면 Codex는 맨 위 `mcp.json`만 읽는다. v0.1.1에는 그 파일이 없고 `.mcp.json`만 있었다.
- ChatGPT용 `mcp.json`을 그대로 넣으면 `unknown field extensions` 오류로 역시 실리지 않았다. `extensions`를 뺀 `plugins/codex/mcp.json`을 더하니 도구 16개와 스킬 10개가 모두 실렸다.
- 고친 판(미배포): 계정 앱 연결을 끈 대화에서 플러그인의 `search_curriculum`을 불러 세 성취기준을 데이터와 같게 답했다. 0.1.1에서 `marketplace upgrade`로 올라갔고 위 순서로 지워졌다.
- 위 2026-12-11 기록의 발견 1(`codex_apps` 아래로 들어옴)은 플러그인이 아니라 ChatGPT 계정에 붙인 연결이었을 수 있다. 이번에 그 연결을 끄니 도구가 없었다.

## teacher-kit 0.6.1에서 옮겨 오기 (2026-12-26, Claude Code 2.1.357, 임시 설정)

- teacher-kit 0.6.1과 스킬 이름 10개, 부르는 말, [교사 프로필] 블록이 같다. 옛 판에만 있는 스킬·공용 파일은 이름이 바뀐 디자인 묶음 하나뿐이다.
- 둘을 함께 설치하면 스킬 20개(이름 10개가 두 벌)가 보인다. teacher-kit과 옛 마켓플레이스를 빼면 스킬 10개, 교육과정 도구 16개만 남는다. 이때 Teachwright는 0.1.1이었다.
- Claude 웹에서 teacher-kit 스킬을 "교체"로 바꾸는 것은 시험 전이다.
- 2026-12-27, Claude Code 2.1.358, 임시 설정: teacher-kit 0.6.1에 Teachwright 1.1.0을 함께 설치한 뒤 옛 플러그인과 옛 마켓플레이스를 빼니 1.1.0의 스킬 10개와 연결된 교육과정 도구만 남았다. 반대로 Teachwright를 빼고 teacher-kit을 다시 설치하니 0.6.1의 스킬 10개만 남고 도구 연결은 없었다. 없는 플러그인이나 마켓플레이스를 지우면 "not found"가 나온다.
- 두 판의 claude.ai용 zip 10개는 파일 이름과 스킬 이름이 같고 설명의 첫머리가 다르다.

# v1.2.0 시험 (2027-01-01, Windows 11)

앱: Claude Code 2.1.358, Codex CLI 0.180.0, agy 1.6.4, ChatGPT 웹과 Gemini 웹(개인 Pro, Chrome). 학생 글은 모두 지어낸 것이다.

| 항목 | 결과 | 내용 |
|---|---|---|
| Claude Code 설치와 업데이트 | 됨 | 임시 설정. 새로 설치한 것과 1.1.0에서 올린 것 모두 1.2.0이고, 도구가 연결됨 |
| Codex 설치와 업데이트 | 됨 | 임시 설정. 새로 설치한 것과 1.1.0에서 올린 것 모두 1.2.0이고, 도구 서버가 등록됨 |
| Claude Code: 행특 초안 고치기, 시험 문제 내기 | 됨 | 한 번씩. 시험지 묶음이 한글에서 열림 |
| Claude Code: 이름으로 부르기 | 됨 | `/teachwright:behavior-record` 2번 중 2번, "행특 스킬로" 1번 중 1번 |
| Codex: 행특 초안 고치기 | 됨(일부 다름) | 스킬 폴더를 넣어 시험. 34번 모두 스킬을 열었고, 점검을 마친 답을 그대로 낸 것은 28번. 나머지 6번은 문장을 따로 다시 써서 냄 |
| Codex: 이름으로 부르기 | 됨 | 스킬 폴더를 넣어 `$behavior-record`로 부름. 9번 중 9번 점검을 마친 답을 그대로 냄 |
| Codex: 시험 문제 내기 | 됨 | 2번 중 2번 |
| Antigravity: 행특 초안 고치기, 시험 문제 내기 | 됨 | 행특 2번 중 2번, 시험 문제 한 번 |
| Antigravity: 이름으로 부르기 | 됨 | "행특 스킬로" 2번 중 2번 |
| ChatGPT 웹: 행특 초안 고치기 | 고르면 됨 | 6.3 Astra, 생각 단계 「Medium」. "다듬어 줘"라고만 하면 스킬을 건너뜀(1번). `@behavior`로 고르면 완성본이 나옴(1번) |
| Gemini 웹: 행특 초안 고치기 | 됨 | `@behavior`로 고름(1번). 글자 수는 어림값 |
| ChatGPT 웹: 세특, 창체 초안 고치기 | 고르면 됨 | `@`로 골라 한 번씩. 말만 다듬은 곳 일부가 표에 없었음(1.2.1에서 도구가 찾아 더함) |
| Gemini 웹: 세특, 창체 초안 고치기 | 됨(일부 다름) | `@`로 골라 한 번씩. 창체는 첫 시도에서 앱 오류로 답이 없어 다시 부탁함. 초안의 "부원들이 당황하자"가 빠지고 "설명함"이 더해짐(1.2.1 지침에서 고침) |
| Gemini 웹: 스킬 바꾸기 | 됨 | **기능 바꾸기**로 8개를 지우지 않고 바꿈. 올리지 못했다는 안내가 나와도 바뀌어 있었음 |

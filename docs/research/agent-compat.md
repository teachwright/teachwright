# 교육과정 MCP 서버 에이전트 호환 시험

- 시험한 날: 2026-12-10
- 서버: `packages/mcp/dist/cli.js` (teachwright-mcp 0.1.0, stdio, 성취기준 4,451개, 과목 264개)
- 방법: 에이전트마다 **이번 실행에만 쓰는 설정**으로 서버를 붙이고, 같은 질문 세 개를 비대화 모드로 던졌다. 정답은 같은 서버에 JSON-RPC로 직접 물어 얻었다.
- 전역 설정은 바꾸지 않았다. 시험 전후에 `~/.codex/config.toml`, `~/.codex/browser/config.toml`, `~/.gemini/antigravity-cli/settings.json`, `~/.gemini/config/mcp_config.json`, `~/.claude/settings.json`의 SHA-256을 비교했고 모두 같았다. `codex mcp add`, `agy mcp add`는 쓰지 않았다.
- 작업 폴더는 세션 스크래치 폴더(저장소 밖)를 썼다.

## 결과 한눈에

| 에이전트 (버전) | (a) 광합성 찾기 | (b) [9과12-03] 원문·출처 | (c) 통합사회 영역 |
|---|---|---|---|
| Claude Code 2.1.341 (모델 claude-opus-5-5) | **성공** 32초 | **성공** 21초 | **성공** 24초 |
| Codex CLI 0.175.0 | **성공** 27초 | **성공** 16초 | **성공** 23초 (첫 호출 오류 뒤 스스로 회복) |
| Antigravity CLI 1.5.27 | **시험 못 함**: 한 번만 쓰는 방법 없음 | 같음 | 같음 |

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
| Antigravity CLI | (a)(b)(c) | 없음 | | | | `--settings`가 MCP 키를 받지 않음 (아래) |

## Antigravity: 한 번만 쓰는 방법 없음

- `agy help`: `--settings`는 "Settings for this session only, never saved: a JSON object of settings.json keys"라고 되어 있다.
- 그러나 `--settings '{"mcpServers":{...}}'`를 넣자 `Error: --settings: unknown setting "mcpServers"`로 곧바로 끝났다(질문 세 개 모두, 1~2초). `mcp`, `mcp_servers`, `mcpConfig`, `mcp_config`, `mcpConfigPath`도 모두 같은 오류였다.
- MCP 서버는 `agy mcp add`가 저장하는 별도 파일(`~/.gemini/config/mcp_config.json`, 지금 비어 있음)로 관리되는 것으로 보이며, `settings.json` 키가 아니다. `agy help`에 MCP 설정 파일 경로를 바꾸는 옵션은 없었다.
- 부탁받은 조건대로 저장하는 명령(`agy mcp add`)은 쓰지 않았고 시험을 멈췄다. **진행 여부는 사용자 결정이 필요하다.** 가능한 길:
  1. `agy mcp add teachwright node C:\Developer\Teachwright\packages\mcp\dist\cli.js`로 등록하고, 시험 뒤 `agy mcp remove teachwright`로 지운다(전역 파일을 잠시 바꿈).
  2. 홈 폴더 환경 변수를 임시 폴더로 바꿔 실행하는 방법은 로그인 정보까지 달라져 권하지 않는다(시험 안 함).

## 시험 중 발견한 서버 문제

1. **`get_subject("통합사회", school_level="고등학교")`가 오류를 낸다.** 오류 글은 "school_level 을 주거나 subject 에 id를 넣어 하나를 골라 주세요"인데, school_level을 이미 줬다. 통합사회1·2가 둘 다 고등학교라 school_level로는 가를 수 없다. 교사는 "통합사회"라고 부르므로 자주 생길 질문이다. 제안: 이름이 여러 과목의 앞부분과 맞으면 오류 대신 **과목들을 함께 돌려주거나**, 오류 글에서 school_level 안내를 빼고 id만 안내한다. (Codex는 이 오류를 한 번 맞고 회복했고, Claude는 `list_subjects`로 돌아가 피했다.)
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

Antigravity CLI (실패):

```bash
"$LOCALAPPDATA/agy/bin/agy.exe" -p "<질문>" \
  --settings '{"mcpServers":{"teachwright":{"command":"node","args":["C:/Developer/Teachwright/packages/mcp/dist/cli.js"]}}}' \
  --output-format stream-json --print-timeout 300s
```

## README에 반영할 만한 것

- `packages/mcp/README.md`의 "이 서버를 각 앱에 실제로 붙여 돌려 본 것은 아니다"는 이제 Claude Code·Codex CLI에 한해 "2026-12-10 시험함"으로 바꿀 수 있다.
- Codex는 `config.toml`을 고치지 않고 `-c mcp_servers.<이름>.command/args`로 한 번만 붙일 수 있다는 점을 적어 두면 시험·데모에 편하다.

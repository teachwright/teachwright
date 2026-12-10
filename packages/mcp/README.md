# teachwright-mcp

교육과정(성취기준, 핵심 아이디어)을 AI 에이전트에게 근거와 함께 내주는 MCP 서버다. 표준 입출력(stdio)으로 통신하고, 첫 데이터는 한국 2022 개정 교육과정(초·중·고 성취기준 4,451행, 과목 264개, 핵심 아이디어 1,133개)이다.

- 읽기만 한다. 파일을 쓰거나 인터넷에 접속하지 않는다. 데이터는 패키지에 들어 있다.
- 모든 답에 출처(`source`: 고시 번호, 데이터 출처, 라이선스)가 붙는다.
- 고등학교 성취수준(한국교육과정평가원, **비상업 조건**)도 함께 실려 있어 `get_achievement_levels`로 볼 수 있다. 이 데이터는 교육과정 데이터(CC BY 4.0)와 조건이 달라, 답마다 따로 출처와 이용 조건을 붙인다.
- 데이터에 없는 것은 없다고 답한다. 에이전트가 성취기준을 지어내지 않게 하기 위해서다.

## 도구 (v0.1)

기본 도구 다섯 개와, 성취수준 데이터가 실렸을 때만 나오는 `get_achievement_levels`가 있다.

| 도구 | 하는 일 | 입력 |
|---|---|---|
| `search_curriculum` | 낱말로 성취기준 찾기 (점수순) | `query`(필수), `school_level`, `grade_group`, `subject`, `subject_group`, `category`, `include_explanation`, `limit`(1~50, 기본 10), `offset` |
| `get_standard` | 코드로 성취기준 문장·해설·핵심 아이디어 가져오기 | `code`(필수, 대괄호 없어도 됨), `include_core_ideas` |
| `list_subjects` | 과목 목록 (입력이 없으면 학교급별 교과 요약) | `school_level`, `subject_group`, `category`, `grade_group` |
| `get_subject` | 과목 하나의 성취기준을 영역별로 | `subject`(이름) 또는 `subject_id` 중 하나, `school_level`, `area`, `include_explanation` |
| `get_core_ideas` | 과목의 핵심 아이디어를 영역별로 | `subject`(이름) 또는 `subject_id` 중 하나, `school_level`, `domain` |
| `get_achievement_levels` | 성취기준별 성취수준(A~E, 일부 A~C)의 수준별 진술문, 요청하면 영역별 성취수준. **고등학교 2022 개정만 있음** | `code`(하나) 또는 `codes`(최대 10개), 또는 `subject`·`subject_id`와 `area`, `include_area_levels` |

과목 이름이 여러 과목과 맞으면(예: `통합사회` → 통합사회1, 통합사회2) 오류를 내지 않고 후보 과목의 요약(id, 이름, 학교급, 학년군, 구분, 성취기준 수, 영역 목록)을 준다. 그중 하나의 id를 `subject_id`에 넣어 다시 부른다.

`school_level`은 `초등학교`, `중학교`, `고등학교`(또는 `elementary`, `middle`, `high`), `grade_group`은 `초1-2`, `초3-4`, `초5-6`, `중1-3`, `고공통`, `고선택`, `category`는 `공통`, `선택`, `일반선택`, `진로선택`, `융합선택`이다.

입력 예:

```json
{ "name": "search_curriculum", "arguments": { "query": "광합성", "school_level": "중학교", "limit": 1 } }
```

답 예 (글자로 된 JSON, 줄임):

```json
{
  "query": "광합성",
  "matchMode": "all",
  "total": 3,
  "results": [
    {
      "code": "[9과12-03]",
      "statement": "광합성 산물의 저장과 이용 과정을 이해하고, 모형으로 설명할 수 있다.",
      "schoolLevel": "중학교", "gradeGroup": "중1-3", "subject": "과학", "category": "공통",
      "area": "식물과 에너지", "origin": "official", "reviewed": false,
      "sourceDocument": "[별책9] 과학과 교육과정"
    }
  ],
  "source": {
    "curriculum": "2022 개정 교육과정",
    "notices": ["교육부 고시 제2022-33호", "국가교육위원회 고시 제2024-3호"],
    "dataSource": "greatsong/k-curriculum-2022 v3.0.1 (CC BY 4.0)",
    "license": "CC BY 4.0"
  }
}
```

### 성취수준 (`get_achievement_levels`)

- 데이터: `data/kr/2022/achievement-levels/` (성취기준별 3,108개, 영역별 647개). 한국교육과정평가원 자료를 옮긴 것이고, 이용 조건은 **조사상 공공누리 제2유형(출처표시·비상업)으로 추정**한다(평가원 확인 전). 그래서 코드·교육과정 데이터와 따로 묶고, 답마다 `achievementLevelsSource`(원 자료 이름·주소, 이용 조건, `reviewed: false`)를 붙인다. 성취수준을 보여 줄 때 이 출처와 조건을 함께 밝힌다.
- 고등학교 2022 개정 공통·선택과목만 있다. 초등·중학교 코드나 외국어·국제 계열 과목 코드는 `status: "noData"`와 "이 코드의 성취수준 데이터가 없습니다"로 답한다(지어내지 않게). 데이터에 없는 코드는 `status: "unknownCode"`.
- 과목 이름이 여러 과목과 맞으면 성취수준이 있는 과목만 후보로 준다. 답(JSON)이 40,000자를 넘으면 내용 대신 `tooLarge: true`와 영역 목록을 주고 `area`로 나눠 부르라고 안내한다.
- `get_standard`는 그 코드의 성취수준이 있으면 `achievementLevels` 한 줄 힌트만 붙인다(본문은 넣지 않음).
- 성취수준은 `@teachwright/curriculum` 패키지 안에 실려 기본으로 켜진다. 빼고 띄우려면 `--no-achievement-levels`. 데이터가 없으면(빼거나, `curriculumFromData`에 `achievementLevels`를 주지 않으면) 이 도구는 `tools/list`에 나오지 않고 나머지 다섯 도구는 그대로 돈다. 원격 서버(`packages/mcp-remote`)는 이 데이터를 싣지 않는다.

입력 예와 답 (줄임):

```json
{ "name": "get_achievement_levels", "arguments": { "code": "[10한사1-01-03]" } }
```

```json
{
  "mode": "codes", "requested": 1, "foundCount": 1,
  "results": [
    {
      "code": "[10한사1-01-03]", "status": "found", "subject": "한국사1", "levelScale": "ABCDE",
      "levels": [
        { "level": "A", "statement": "조선의 성립과 정치 운영의 변화를 역사적 맥락에서 파악할 수 있다." },
        { "level": "E", "statement": "조선의 성립과 정치 운영의 사례를 말할 수 있다." }
      ],
      "sourceId": "ncic-782", "origin": "official", "reviewed": false
    }
  ],
  "achievementLevelsSource": {
    "publisher": "한국교육과정평가원",
    "documents": [{ "id": "ncic-782", "document": "2022 개정 교육과정에 따른 고등학교 역사과 공통과목 성취수준", "url": "https://ncic.re.kr/bbs/standard/view/782.do" }],
    "license": "공공누리 제2유형(출처표시-상업적 이용금지) — 조사상 추정, README.md 참고",
    "conditions": ["비상업적 목적으로만 ...", "다시 쓸 때는 attribution 의 출처를 ...", "사람이 원문과 전수 대조하지 않았습니다 (reviewed: false) ..."],
    "reviewed": false
  }
}
```

잘못된 입력은 `isError: true`와 한국어 글로 답한다 (예: `오류: 'limit' 값은 50 이하여야 합니다.`).

## 다른 전송에서 쓰기 (원격 서버)

패키지 진입점(`teachwright-mcp`)은 `createServer(curriculum)`, `callTool`, `TOOLS`, `availableTools(curriculum)`를 내보낸다. `tools/list`에는 `availableTools`(엔진에 실린 데이터로 쓸 수 있는 도구)만 나간다. `createServer`는 전송 방식에 묶이지 않아 stdio(`cli.js`)든 HTTP든 붙일 수 있다. 원격 서버 `packages/mcp-remote`(Cloudflare Workers, Streamable HTTP)가 이 함수를 그대로 써서, 로컬과 원격의 도구·답이 같다. 다만 성취수준 도구 `get_achievement_levels`는 로컬에만 있다 (`tests/shared.test.ts`, `packages/mcp-remote/tests/remote.e2e.test.ts`가 확인).

```ts
import { loadCurriculum } from '@teachwright/curriculum';
import { createServer } from 'teachwright-mcp';

const server = createServer(loadCurriculum());
await server.connect(/* 원하는 MCP 전송 */);
```

파일 시스템이 없는 곳(Cloudflare Workers 등)에서는 `@teachwright/curriculum/core`의 `curriculumFromData({ country, version, framework, files })`로 엔진을 만든다. `server.ts`·`tools.ts`도 이 진입점만 불러오므로 `nodejs_compat` 없이 묶인다.

## 실행

Node.js 20 이상이 필요하다.

```bash
# 저장소에서 (지금 쓸 수 있는 방법)
npm install
npm run build
node packages/mcp/dist/cli.js --help
```

npm에는 아직 올리지 않았다. 올린 뒤에는 `npx -y teachwright-mcp`로 실행할 수 있다. 아래 설정 예시는 저장소에서 빌드한 파일을 쓰는 형태이고, `/절대/경로`는 저장소를 받은 곳으로 바꾼다 (Windows 예: `C:\\Developer\\Teachwright\\packages\\mcp\\dist\\cli.js`). npm에 올린 뒤에는 `"command": "npx", "args": ["-y", "teachwright-mcp"]`로 바꾸면 된다.

옵션: `--country kr`(나라 팩), `--curriculum 2022`(판), `--data-dir <폴더>`(다른 데이터 폴더), `--no-achievement-levels`(성취수준을 싣지 않음).

## 앱별 연결 설정

각 앱의 공식 문서를 2026-12-10에 열어 확인한 형식이다. 2026-12-10 Claude Code 2.1.341, Codex CLI 0.175.0에서 시험함 (자세한 결과: docs/research/agent-compat.md). 나머지 앱은 문서의 형식만 확인했고, 문서에서 확인하지 못한 것은 **확인 필요**로 적었다.

### Claude Code

문서: <https://code.claude.com/docs/en/mcp>

```bash
claude mcp add --transport stdio --scope user teachwright -- node /절대/경로/packages/mcp/dist/cli.js
```

- 옵션(`--transport`, `--scope`, `--env`)은 이름 앞에 쓰고, `--` 뒤가 실행할 명령이다.
- `--scope`: `local`(기본, 이 프로젝트에서 나만), `project`(프로젝트의 `.mcp.json`에 적어 함께 씀), `user`(내 모든 프로젝트).

프로젝트의 `.mcp.json`에 직접 적을 때:

```json
{
  "mcpServers": {
    "teachwright": {
      "command": "node",
      "args": ["/절대/경로/packages/mcp/dist/cli.js"]
    }
  }
}
```

### Claude Desktop

문서: <https://modelcontextprotocol.io/docs/develop/connect-local-servers>

설정 파일 `claude_desktop_config.json` (설정 > Developer > Edit Config 로 열 수 있다):

- macOS: `~/Library/Application Support/Claude/claude_desktop_config.json`
- Windows: `%APPDATA%\Claude\claude_desktop_config.json`
- Linux: `~/.config/Claude/claude_desktop_config.json`

```json
{
  "mcpServers": {
    "teachwright": {
      "command": "node",
      "args": ["/절대/경로/packages/mcp/dist/cli.js"]
    }
  }
}
```

저장한 뒤 앱을 완전히 끝냈다가 다시 켠다. 경로는 절대 경로여야 한다.

### Codex CLI

문서: <https://developers.openai.com/codex/mcp> (열었을 때 <https://learn.chatgpt.com/docs/extend/mcp?surface=cli> 로 넘어갔고, 그 쪽에서 확인했다)

`~/.codex/config.toml` (프로젝트 단위는 신뢰한 프로젝트의 `.codex/config.toml`):

```toml
[mcp_servers.teachwright]
command = "node"
args = ["/절대/경로/packages/mcp/dist/cli.js"]
```

또는 명령으로:

```bash
codex mcp add teachwright -- node /절대/경로/packages/mcp/dist/cli.js
```

`config.toml`을 고치지 않고 실행할 때만 `-c` 덮어쓰기로 연결할 수도 있다 (Codex CLI 0.175.0에서 시험함):

```bash
codex -c 'mcp_servers.teachwright.command="node"' -c 'mcp_servers.teachwright.args=["/절대/경로/packages/mcp/dist/cli.js"]'
```

### Cursor

**확인 필요.** Cursor 공식 문서 주소(`cursor.com/docs/context/mcp`, `docs.cursor.com`)가 다른 곳으로 넘어가 Cursor 자체 문서에서는 형식을 확인하지 못했다. 아래는 널리 알려진 형식이며(프로젝트 `.cursor/mcp.json`, 전역 `~/.cursor/mcp.json`), 쓰기 전에 Cursor의 MCP 설정 화면이나 최신 문서로 확인한다.

```json
{
  "mcpServers": {
    "teachwright": {
      "command": "node",
      "args": ["/절대/경로/packages/mcp/dist/cli.js"]
    }
  }
}
```

### Gemini CLI

문서: <https://geminicli.com/docs/tools/mcp-server/>

`~/.gemini/settings.json` (프로젝트 단위는 `.gemini/settings.json`):

```json
{
  "mcpServers": {
    "teachwright": {
      "command": "node",
      "args": ["/절대/경로/packages/mcp/dist/cli.js"]
    }
  }
}
```

또는 명령으로 (`-s`는 `user` 또는 `project`, 기본은 `project`):

```bash
gemini mcp add -s user teachwright node /절대/경로/packages/mcp/dist/cli.js
```

문서에 2026-06-18부터 무료 등급과 Google One 사용자에게는 Gemini CLI가 Antigravity CLI로 바뀌었다는 알림이 있다. 그 쪽의 설정 형식은 **확인 필요**.

### Windows에서 npx를 쓸 때

위 다섯 문서 어디에도 `cmd /c npx`로 감싸라는 안내는 없었다. npm에 올린 뒤 Windows에서 `npx`로 실행이 안 되는 앱이 있는지는 **확인 필요**. Claude Desktop 문서에는 Windows에서 `${APPDATA}` 오류가 나면 `env`에 `APPDATA` 경로를 적으라는 안내가 있다.

## 출처와 라이선스

- 코드: MIT
- 성취기준 데이터: greatsong/k-curriculum-2022 v3.0.1 (CC BY 4.0). 원문은 교육부 고시 제2022-33호와 국가교육위원회 고시 제2024-3호다. 자세한 것은 저장소의 `data/kr/README.md`에 있다.
- 성취수준 데이터: 한국교육과정평가원, 2022 개정 교육과정에 따른 고등학교 공통과목·선택과목 성취수준(2024~2025), 국가교육과정정보센터(NCIC). **비상업적 목적으로만** 쓰고 출처를 밝힌다(조사상 공공누리 제2유형 추정, 확인 필요). MIT·CC BY 4.0이 적용되지 않는다. 자세한 것은 `data/kr/2022/achievement-levels/README.md`.

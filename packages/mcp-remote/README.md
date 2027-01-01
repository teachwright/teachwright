# @teachwright/mcp-remote

Teachwright 교육과정 MCP를 **원격 주소**로 내놓는 Cloudflare Workers 서버다. claude.ai, ChatGPT처럼 프로그램을 설치할 수 없는 웹 앱에서 "원격 MCP 주소" 하나로 연결하려고 만들었다.

- 교육과정 도구 12개와 그 답은 로컬 서버(`teachwright-mcp`, stdio)와 **똑같다.** 원격에는 한글 파일 도구 4개가 더 있어 모두 16개다(아래 "한글 파일 도구"). 둘 다 `teachwright-mcp`의 `createServer(curriculum)`를 쓴다. 교육과정 도구 12개: `search_curriculum`, `get_standard`, `list_subjects`, `get_subject`, `get_core_ideas`, `get_unit_context`(단원 맥락), `get_course_plan_context`(교과진도평가계획 맥락: 고려 사항, 교수⋅학습·평가의 방향과 방법), `check_alignment`(정렬 점검), `get_achievement_levels`(성취수준), `check_document`(문서 점검), `find_level_evidence`(성취수준 근거 찾기), `find_prerequisites`(선수·후속 성취기준, 지금은 수학·과학·국어·영어·사회). 성취수준 데이터와 선수학습 그래프도 함께 실어, `check_alignment`의 성취수준 점검과 `get_unit_context`·`get_course_plan_context`의 성취수준 개요도 로컬과 똑같이 나온다.
- `check_alignment`는 교사가 쓴 글(최대 2만 자), `check_document`는 문서(원격은 최대 2만 자, 로컬은 6만 자. 무료 요금제 CPU 한도 때문이며 넘으면 나눠 부르라고 안내한다), `find_level_evidence`는 학생 활동 기록(최대 5천 자)을 받는다. Worker 코드는 그 글을 저장하거나 기록(log)에 남기지 않고 답만 계산해 돌려준다. 그래도 글이 인터넷으로 나가므로, 학생 이름 등 개인정보는 넣지 말고 가명으로 바꿔 보내야 한다(도구 설명에도 적혀 있다). 학생이 드러나는 글은 로컬 서버를 쓰는 편이 낫다.
- 전송: MCP 공식 **Streamable HTTP**, **상태 없음**(세션 없음, 요청마다 새 서버), 응답은 JSON 한 번.
- 인증 없음. 공개된 교육과정 데이터(2022 개정 교육과정 성취기준, CC BY 4.0)를 내놓는다. 교육과정 도구 12개에는 `readOnlyHint: true`가, 파일을 만드는 한글 파일 도구 4개에는 `readOnlyHint: false`가 붙어 있다.
- 교수⋅학습 및 평가(`teaching-assessment.json`, 과목별 고려 사항과 교수⋅학습·평가의 방향·방법)는 교육부 고시 원문이라 원격에도 묶는다. 묶은 뒤에도 크기와 시작 시간이 상한 안이다(아래 "크기와 시간").
- 교육과정 데이터(`data/kr/2022`)를 Worker 안에 함께 묶는다. 교육과정 조회에는 KV·R2·데이터베이스를 쓰지 않는다(한글 파일 보관에만 KV를 쓴다, 아래). 엔진은 `@teachwright/curriculum/core`의 `curriculumFromData`로 만든다(파일 시스템 없음, `nodejs_compat` 없음).

**공식 주소: `https://mcp.teachwright.dev/mcp`** (상태 확인: `https://mcp.teachwright.dev/health`)

## 주소

| 경로 | 방법 | 하는 일 |
|---|---|---|
| `/mcp` | POST | MCP 엔드포인트 (Streamable HTTP) |
| `/mcp` | GET, DELETE | 405 (상태 없는 서버라 알림 스트림·세션 종료가 없다. 명세대로 405로 답한다) |
| `/`, `/health` | GET | 상태 확인 JSON (서버 이름·판, 성취기준 수, 데이터 출처) |
| `/` | GET (Accept 에 `text/html`, 브라우저) | 소개 페이지 HTML (`src/landing.ts`). 숫자는 묶은 데이터에서 시작할 때 센다. 외부 스크립트·글꼴·추적 코드 없음. `Accept` 가 없거나 `*/*`·`application/json` 이 먼저면 위 JSON 을 그대로 준다 |
| `/files/<id>/<이름>.hwpx` | GET, HEAD | 만든 한글 파일 받기. 만든 뒤 1시간까지 (KV 바인딩이 있을 때만) |
| 모든 경로 | OPTIONS | CORS 사전 요청 |

## 남용 막기

- 요청 본문 상한 **400 KiB** (`MAX_REQUEST_BODY_BYTES`). `Content-Length`가 크면 읽기 전에 413, 스트림으로 들어와도 SDK가 같은 상한으로 413을 낸다. 가장 큰 입력은 `check_document`의 글(최대 6만 자)이고, 그다음이 `check_alignment`의 글(최대 2만 자)과 코드 10개다. 한글을 UTF-8로 보내면 약 180 KB지만, `\uXXXX`로 적어 보내는 클라이언트(Python `json.dumps` 기본)는 글 360,000바이트로 약 361 KB가 되므로, 어떤 인코딩으로 와도 거절되지 않게 잡았다. `find_level_evidence`의 기록은 최대 5천 자(UTF-8 약 15 KB, `\uXXXX`로 약 30 KB)이고, 나머지 도구의 입력 글자는 200자 이하다.
- 예상하지 못한 오류는 내용을 싣지 않고 고정 문구로만 답한다 (HTTP 500, 도구 오류 모두).
- 결과 개수 상한은 도구에 이미 있다: 검색 `limit` 최대 50(기본 10), 과목 후보 최대 20개, `offset` 최대 10000. 검색 낱말은 10개까지.
- CORS는 브라우저용 MCP 클라이언트가 쓰는 만큼만 연다: `Access-Control-Allow-Origin: *`, 메서드 `POST, GET, OPTIONS`, 헤더 `Content-Type, Accept, Mcp-Protocol-Version, Mcp-Session-Id, Last-Event-ID`. 쿠키·인증을 쓰지 않으므로 `Allow-Credentials`는 주지 않는다.
- 교육과정 도구에는 요청 수 제한을 코드에 넣지 않았다(한글 파일 만들기·받기에는 있다, 아래 "한글 파일 도구"). 필요하면 배포 뒤 Cloudflare 대시보드의 요청 수 제한 규칙(WAF)이나 Workers Rate Limiting 바인딩을 쓴다 (설정법은 **확인 필요**).

## 왜 이 방식인가 (2026-12-10 공식 문서 확인)

| 안 | 필요한 것 | 판단 |
|---|---|---|
| **공식 SDK `@modelcontextprotocol/sdk` 1.x의 `WebStandardStreamableHTTPServerTransport`** | 이미 쓰는 SDK 하나 | **선택.** 웹 표준 Request/Response로 돌아 Workers에서 그대로 쓴다. `sessionIdGenerator`를 주지 않으면 상태 없음. 로컬 서버의 `createServer`를 그대로 붙일 수 있다 |
| Cloudflare `agents` 패키지의 `createMcpHandler` | `agents`, MCP SDK **v2**(`@modelcontextprotocol/server`), `zod` | 상태 없음이라 조건은 맞지만, 의존성이 셋 늘고 SDK v2로 도구 정의를 다시 써야 해서 로컬 서버와 코드를 나눌 수 없다 |
| `McpAgent` | Durable Objects | Cloudflare 문서에서 **deprecated**. 상태가 있는 방식 |

근거:
- Cloudflare MCP 전송: <https://developers.cloudflare.com/agents/model-context-protocol/transport/> ("Streamable HTTP: The standard transport method for remote MCP connections", `createMcpHandler`는 상태 없음, `McpAgent`는 deprecated)
- `createMcpHandler` API: <https://developers.cloudflare.com/agents/api-reference/mcp-handler-api/> (`@modelcontextprotocol/server` v2, `agents`, `zod` 필요. v1 전송 옵션은 거부)
- 공식 SDK의 웹 표준 전송: `node_modules/@modelcontextprotocol/sdk/dist/esm/server/webStandardStreamableHttp.d.ts` ("works on any runtime that supports Web Standards: Node.js 18+, Cloudflare Workers ..."; "If not provided, session management is disabled (stateless mode)")

## 크기와 시간 (2026-12-10 측정, 무료 요금제 기준; 묶음 크기는 2026-12-11 다시 잼)

운영은 Cloudflare **무료 요금제**(요청당 CPU 10 ms, 하루 100,000 요청)로 한다.

| 항목 | 값 | 상한 (Cloudflare 문서) |
|---|---|---|
| 번들 (압축 전, `Total Upload`) | **22,573 KiB** (2027-01-01, JSON 은 글·바이트 모듈) | 64 MiB (무료·유료 같음) |
| 번들 (gzip) | **2,578 KiB** (2027-01-01. 글 모듈로 바꾸기 전에는 2026-12-11에 2,956 KiB) | 무료 요금제 3 MB 를 기준으로 삼고, 시험이 여유 100 KiB 이상을 요구한다(`tests/remote.e2e.test.ts`) |
| 시작 시간 (`wrangler check startup`, 이 PC) | 중앙값 202 ms, 가장 느린 값 274 ms (2027-01-01, 번갈아 10번. 같은 때 잰 고치기 전 코드는 280 ms, 458 ms. 고치기 전의 운영 배포 기록은 816 ms) | 1초 (시험 예산 800 ms) |
| 요청 하나 (이 PC, 아래 표) | 보통 0.4~1.6 ms, 최악 약 3.3 ms | CPU 10 ms (무료) |

출처: <https://developers.cloudflare.com/workers/platform/limits/> ("Worker size (uncompressed) 64 MiB", "There is no compressed size limit", "A Worker must parse and execute its global scope ... within 1 second", 무료 요청 하루 100,000건).

- 검색은 `@teachwright/curriculum`의 **글자 2-gram 위치 색인**을 쓴다. Worker가 시작할 때 한 번 만들고 요청 때는 색인만 본다. 결과(순서·점수·matchedIn)는 예전 선형 탐색과 같다 (`packages/curriculum/tests/search-index.test.ts`).
- 색인을 미리 만들어 번들에 넣지 않은 까닭: 만드는 데 40 ms 안팎이고, 시작 시간의 나머지 대부분은 7 MB 스크립트를 읽는 시간이다. 색인을 번들에 넣으면 번들이 수 MB 커져 읽는 시간이 그만큼 는다.
- 검색 낱말(중복 뺀 것)은 **10개까지**다. 검색 시간이 낱말 수에 비례해서, 흔한 한 글자 낱말 100개짜리 질의는 8~12 ms가 걸렸다(무료 요금제 상한 위험). 넘으면 한국어 오류로 답한다.
- 교수⋅학습 및 평가 JSON(4.4 MB, 고시 원문)을 2026-12-10에 더했다. 번들이 압축 전 8 MiB, gzip 1 MiB 늘고 시작 시간은 이 PC에서 10~50 ms 늘었다. gzip 3 MiB를 기준으로 삼아도 1.2 MiB가 남아 원격에 넣었다. 성취수준(7.4 MB)도 2026-12-10에 사용자 결정으로 넣었다. 번들 gzip 크기는 `npm run build -w packages/mcp-remote` 뒤 약 2.5 MiB로 무료 한도(3 MB) 안이다.
- **교육과정 JSON 은 글(Text) 모듈로 묶는다** (2026-12-11). JS 로 묶으면 번들러가 한글을 모두 `\uXXXX` 로 바꿔(약 440만 곳) 압축 전 34 MB, gzip 2,956 KiB 가 되어, 외국어·국제 계열 성취기준과 성취수준을 더하자 3 MB 에 44 KiB 만 남았다. `wrangler.jsonc` 의 `rules`(`**/data/kr/**/*.json` → `Text`)로 JSON 6개를 UTF-8 그대로 따로 올리고, `src/data.ts` 가 시작할 때 `JSON.parse` 한다(가장 큰 두 묶음은 2027-01-01부터 바이트 모듈, 아래)(이 PC에서 약 40 ms, 엔진 만들기 60~90 ms). vitest(Node)에서는 같은 import 가 객체로 들어오므로 둘 다 받는다(`jsonModule`). 성취수준 진술문을 떼어 따로 불러오는 방법은 쓰지 않았다(도구 동작이 바뀌지 않게).
- `nodejs_compat`을 쓰지 않는다. 엔진을 파일 시스템 없는 진입점 `@teachwright/curriculum/core`(`curriculumFromData`)로 불러오며, 번들에 `node:` 모듈이 없다.

### 시작 시간이 늘어난 원인 (2026-12-11, PR별 측정)

각 병합 커밋을 따로 꺼내 `wrangler check startup`(workerd, CPU 프로파일의 Profile window)을 7번 재서 중앙값을 냈다. 이 PC 값이라 운영 값(Worker Startup Time)과 절대값은 다르고(운영이 약 1.5~1.6배), 같은 PC에서 잰 값끼리만 비교한다. 같은 코드도 ±10% 흔들린다.

| 병합 커밋 | 변화 | 시작 시간 (이 PC) | gzip |
|---|---|---|---|
| 9dc5186 (기준) | 교수⋅학습 포함, JSON 을 JS 로 묶음 | 321 ms | 2,578 KiB |
| 0d68690 (#4) | 시험 캐시 | 319 ms | 2,578 KiB |
| 25d8ab6 (#3) | 초·중 성취수준 데이터 (+성취수준 7.4 MB → 11 MB) | **393 ms (+74)** | 2,848 KiB |
| 6f74c20 (#5) | 검색 확장 사전 | 367 ms (흔들림 안) | 2,851 KiB |
| b515346 (#6) | 선수학습 그래프 | 362 ms | 2,862 KiB |
| 4665545 (#7) | 평가 기준선 | 362 ms | 2,862 KiB |
| 8bf9eda (#10) | 근거 사슬 | 363 ms | 2,862 KiB |
| 9c7b19a (#11) | 도입 자료 (코드·데이터 그대로. 409 는 흔들림) | 409 ms | 2,862 KiB |
| 5325152 (#12) | 59과목 추가 + JSON 을 글 모듈로 | **264 ms (-145)** | 2,426 KiB |

- 늘어난 원인은 성취수준 데이터(#3)가 거의 전부다. 검색 사전(#5)·그래프(#6) 등은 흔들림 안이다. 운영에서 652 ms 까지 간 것은 JSON 을 JS 문자열로 묶은 상태에서 데이터가 늘었기 때문이고, #12 의 글 모듈이 이를 되돌렸다(운영 320 ms).
- 지금(5325152) 시작 약 230~260 ms 의 구성: 번들·글 모듈을 올리고 읽는 시간 약 95 ms(데이터 크기에 비례), `JSON.parse` 약 23 ms, 엔진 만들기 약 70 ms(검색 색인 40 ms, 글 정리 `squash` 17 ms), 그 밖에 SDK·검증 라이브러리 초기화와 GC.
- **큰 묶음 둘은 과목을 처음 쓸 때 그 과목 것만 읽는다 (2027-01-01).** 성취수준(`levels.json`)과 교수⋅학습 및 평가(`teaching-assessment.json`)는 바이트(Data) 모듈로 올리고, `src/deferred-data.ts` 가 자리표(`src/data-index.json`)를 보고 묻는 과목의 항목만 잘라 읽는다. 과목 하나는 1 ms 안이다. 정렬 점검처럼 여러 과목의 성취기준을 한 번에 묻는 도구는 과목 전체가 아니라 그 성취기준 한 줄만 읽는다(과목 10개를 모두 읽으면 첫 요청이 약 5 ms 늘었다). 답은 한꺼번에 읽은 것과 같고, `tests/deferred-data.test.ts` 가 모든 과목과 성취기준에서 견준다.
- 통째로 읽는 것을 요청 때로 미루지는 않는다. 성취수준 전체 `JSON.parse` 만 25 ms, 검색 색인 만들기는 약 40 ms 라서 첫 요청이 한도를 넘는다. 그래서 검색 색인과 나머지 데이터는 지금처럼 시작할 때 만든다.
- 데이터를 바꾸면 `node scripts/make-data-index.mjs` 로 자리표를 다시 만든다. 묶을 때 `--check` 가 돌아 자리표가 데이터와 다르면 멈춘다.
- 다시 늘지 않게 `tests/startup.test.ts` 가 엔진 만들기(중앙값 500 ms 안)와 `wrangler check startup`(중앙값 800 ms 안)을 지킨다.

요청 하나의 시간 (Node 24에서 묶은 Worker 번들을 직접 불러 200번씩 잼, ms, 중앙값/95%/최대. "HTTP 전체"는 Request → Response, SDK 처리와 JSON 만들기 포함. 최대값의 튀는 값은 GC):

| 도구 | 입력 | 도구만 | HTTP 전체 |
|---|---|---|---|
| search_curriculum | 광합성 | 0.13 / 0.35 / 0.81 | 0.54 / 1.07 / 2.88 |
| search_curriculum | 기후 변화 탐구 | 0.29 / 0.49 / 2.85 | 0.84 / 1.27 / 2.48 |
| search_curriculum | 탐구 (과학, 중학교) | 0.16 / 0.54 / 0.85 | 0.51 / 1.25 / 4.27 |
| search_curriculum | 다 (50개, 해설 포함) | 0.70 / 1.03 / 1.63 | 1.33 / 1.90 / 4.29 |
| search_curriculum | 할 수 있다 (50개) | 0.57 / 0.91 / 1.58 | 1.11 / 1.77 / 3.92 |
| search_curriculum | **최악**: 흔한 한 글자 10개 (50개, 해설 포함) | 2.42 / 3.01 / 3.58 | 3.28 / 4.09 / 5.85 |
| get_standard | 9과01-01 | 0.04 / 0.05 / 0.14 | 0.56 / 0.66 / 0.73 |
| get_standard | 없는 코드 | 0.14 / 0.19 / 0.37 | 0.60 / 0.68 / 4.27 |
| list_subjects | 입력 없음 | 0.11 / 0.18 / 3.21 | 0.61 / 0.73 / 0.91 |
| list_subjects | 고등학교 (응답 77 KB) | 0.32 / 0.41 / 0.77 | 1.55 / 1.98 / 13.69 |
| get_subject | 통합사회, 고등학교 (후보) | 0.04 / 0.06 / 0.12 | 0.49 / 0.69 / 9.20 |
| get_subject | 중학교 과학, 해설 포함 | 0.16 / 0.19 / 0.26 | 1.00 / 1.12 / 4.67 |
| get_core_ideas | 수학, 중학교 | 0.06 / 0.08 / 0.13 | 0.50 / 0.64 / 0.80 |
| get_core_ideas | "과" (후보 많음) | 0.06 / 0.09 / 0.11 | 0.55 / 0.80 / 3.91 |
| get_unit_context | 한국사1, 영역 하나 | 0.08 / 0.16 / 0.22 | 재지 않음 |
| get_unit_context | 중학교 역사, 여러 영역 (가장 큰 답) | 0.47 / 0.96 / 1.06 | 재지 않음 |
| get_course_plan_context | 한국사1, 전부 (답 12 KB) | 0.14 / 0.24 / 9.80 | 재지 않음 |
| get_course_plan_context | 중학교 사회, 성취기준+해설 (가장 큰 답 38 KB) | 0.26 / 0.37 / 1.85 | 재지 않음 |
| get_course_plan_context | **최악**: 초등 국어, 전부+해설 (내용을 다 만든 뒤 상한을 넘어 안내로 바꿈) | 0.49 / 0.65 / 3.02 | 재지 않음 |
| check_alignment | 짧은 지도안, 코드 1개 | 0.34 / 0.55 / 3.62 | 재지 않음 |
| check_alignment | 3,000자, 코드 3개 | 0.85 / 1.24 / 3.51 | 재지 않음 |
| check_alignment | **최악**: 2만 자, 코드 10개 | 1.94 / 3.10 / 4.95 | 재지 않음 |

`get_unit_context`·`get_course_plan_context`·`check_alignment` 줄은 번들이 아니라 `packages/mcp/dist`의 `callTool`을 성취수준 없는 엔진으로 부른 값이다(JSON 만들기 포함, HTTP 처리 제외).

Cloudflare 서버의 CPU는 이 PC와 다르므로 배포 뒤 대시보드로 확인했다. 2026-12-10 지난 24시간 호출 177번(정렬 점검·진도계획 도구 시험 포함): **CPU 시간 0.74 ms**(대시보드 표시값), "CPU 시간 제한 초과" 0번, 오류 0번. 시작 시간(Worker Startup Time)은 교수·학습 데이터를 넣은 뒤 366 ms.

## 개발과 시험

```bash
# 저장소 루트에서
npm install
npm run build          # 모든 패키지 빌드. 이 패키지는 형식 검사 + 번들(dist/, 배포하지 않음)
npm test               # 모든 패키지 시험

# 이 패키지만
npm run dev  -w @teachwright/mcp-remote    # http://127.0.0.1:8787/mcp (wrangler dev, 로그인 필요 없음)
npm test     -w @teachwright/mcp-remote    # 단위 시험 + 종단 시험
```

- `tests/handler.test.ts`: 처리기를 Node에서 바로 부른다. 경로·CORS·405·413, 공식 SDK 클라이언트(`StreamableHTTPClientTransport`)로 initialize → tools/list → tools/call.
- `tests/remote.e2e.test.ts`: `wrangler dev`를 빈 포트에 띄우고, 공식 SDK 클라이언트로 원격과 **로컬 stdio 서버**(`packages/mcp/dist/cli.js`)에 같은 요청을 보내 서버 정보·안내문·tools/list(원격에 없는 `get_achievement_levels` 빼고)·tools/call 18가지 결과가 같은지 비교하고, 번들(`wrangler deploy --dry-run`)에 성취수준 데이터가 없는지 본다.
- `npm run bundle`은 `wrangler deploy --dry-run --outdir dist`다. 이름에 deploy가 들어 있지만 `--dry-run`이라 올리지 않고 묶기만 한다.

## 배포하기 (사용자가 직접)

> 이 저장소의 자동화(에이전트)는 배포하지 않는다. 아래는 Cloudflare 계정 주인이 직접 한다.

1. **계정 준비**: <https://dash.cloudflare.com/sign-up> 에서 가입한다. 무료 요금제(Workers Free)로 시작할 수 있다. 처음 배포할 때 `*.workers.dev` 하위 도메인 이름을 정하라고 할 수 있다.
2. **로그인**: 저장소 루트에서 `npx wrangler login` (브라우저가 열린다). 계정 ID는 `wrangler.jsonc`에 적지 않는다. 계정이 여러 개면 `CLOUDFLARE_ACCOUNT_ID` 환경 변수로 고른다.
3. **배포**:
   ```bash
   npm install
   npm run build
   cd packages/mcp-remote
   npx wrangler deploy
   ```
   이 패키지에는 실수로 배포하지 않도록 `deploy` 스크립트를 일부러 넣지 않았다.
4. **확인**: 나온 주소(예: `https://teachwright-mcp.<하위도메인>.workers.dev`)에서 `/health`를 열어 `"status": "ok"`를 본다. MCP 주소는 그 뒤에 `/mcp`를 붙인 것이다.
5. **(선택) 사용자 도메인**: Cloudflare에 올린 도메인이 있으면 `wrangler.jsonc`에 아래를 넣고 다시 배포하거나, 대시보드 Workers & Pages → 이 Worker → Settings → Domains & Routes → Add → Custom Domain에서 붙인다. 그 호스트 이름에 CNAME 레코드가 이미 있으면 안 된다. (근거: <https://developers.cloudflare.com/workers/configuration/routing/custom-domains/>)
   ```jsonc
   "routes": [{ "pattern": "mcp.example.org", "custom_domain": true }]
   ```
6. **고친 뒤 다시 배포**: 데이터나 코드를 바꾸면 `npm run build` 뒤 `npx wrangler deploy`를 다시 한다. 데이터는 번들에 들어 있으므로 다시 배포해야 바뀐다.

## 앱에서 연결하기 (배포 뒤)

공식 주소는 `https://mcp.teachwright.dev/mcp`다(2026-12-10 배포). 직접 배포했다면 받은 주소로 바꾼다. 각 앱의 공식 문서를 2026-12-10에 열어 확인했다. 2026-12-10 Claude Code(`--mcp-config`의 `type: http`)로 이 주소에 연결해 검색이 되는 것을 확인했다. ChatGPT 웹(2026-12-10, 한글 파일 도구 2026-12-13)과 Gemini 웹(2026-12-12)에서도 연결과 답을 확인했다. claude.ai 웹은 아직 시험하지 않았다.

### claude.ai (사용자 지정 커넥터)

문서: <https://support.claude.com/en/articles/11175166-getting-started-with-custom-connectors-using-remote-mcp>

- Pro·Max: **Customize → Connectors → "+ Add" → "Add custom connector"**, 주소를 넣고 Continue. 로그인 방식은 **No sign-in**을 고른다.
- Team·Enterprise: Owner가 **Organization settings → Connectors → Add → Custom → Web**으로 추가하고, 구성원은 Customize → Connectors에서 Connect.
- Free 요금제도 쓸 수 있지만 사용자 지정 커넥터는 **1개까지**.
- 주소는 Anthropic 클라우드에서 닿아야 하고 **HTTPS 기본 포트(443)**만 된다. `workers.dev`·사용자 도메인 모두 해당한다. 로컬 `wrangler dev` 주소(127.0.0.1:8787)는 연결되지 않는다.

### ChatGPT (개발자 모드, 사용자 지정 MCP)

문서: <https://developers.openai.com/api/docs/guides/developer-mode>, 도움말 <https://help.openai.com/en/articles/12584461>

- 개발자 문서 기준: **Plugins에서 + → "Add custom MCP server"** → 이름 입력 → Connection에 Server URL 입력 → 인증 **No authentication** → 위험 안내 확인 → **Create as a plugin** → 대화에서 쓰기 전에 설치.
- 지원 전송: "SSE and streaming HTTP". 인증: OAuth, 인증 없음 등.
- 도구에 `readOnlyHint`가 없으면 쓰기 동작으로 보고 매번 확인을 묻는다. 이 서버의 교육과정 도구 12개는 `readOnlyHint: true`, 한글 파일 도구 4개는 `false`다.
- **확인 필요**: 개발자 모드를 켜는 메뉴 위치와 쓸 수 있는 요금제. 문서마다 다르다 (개발자 문서·검색 요약은 Plus·Pro·Business·Enterprise·Edu, 도움말 문서는 Business·Enterprise·Edu에 쓰기 동작 포함 기능을 베타로 배포한다고 적음). Business에서는 관리자만 켤 수 있다는 설명이 있다.
- 도구 설명이 바뀌면 커넥터 설정에서 새로고침(Refresh)해야 한다는 안내가 있다 (**확인 필요**, 공식 문서 아닌 출처).

### Claude Code

문서: <https://code.claude.com/docs/en/mcp>

```bash
claude mcp add --transport http teachwright https://mcp.teachwright.dev/mcp
# 모든 프로젝트에서: --scope user,  저장소에 함께 두려면: --scope project (.mcp.json 에 기록)
```

`.mcp.json` 형식 (`type`을 빼면 stdio로 잘못 읽고 건너뛴다):

```json
{ "mcpServers": { "teachwright": { "type": "http", "url": "https://mcp.teachwright.dev/mcp" } } }
```

### Codex (CLI·IDE 확장)

문서: <https://developers.openai.com/codex/mcp> (→ <https://learn.chatgpt.com/docs/extend/mcp?surface=cli> 로 넘어감)

`~/.codex/config.toml` (신뢰한 프로젝트라면 `.codex/config.toml`도 됨):

```toml
[mcp_servers.teachwright]
url = "https://mcp.teachwright.dev/mcp"
```

또는 `codex mcp add teachwright --url https://mcp.teachwright.dev/mcp`. `codex mcp list`, TUI의 `/mcp`로 확인한다. `auth` 기본값이 `oauth`로 적혀 있어, 인증 없는 서버에서 로그인을 요구하는지는 **확인 필요** (실제 연결 시험 필요).

## 출처와 라이선스

- 코드: MIT
- 성취기준 데이터: Teachwright Curriculum Atlas (교육부 고시 원문 기반) (CC BY 4.0). 모든 도구 답의 `source`와 `/health`에 출처가 붙는다.
- 교수⋅학습 및 평가 데이터(`data/kr/2022/teaching-assessment.json`): 교육부 고시 제2022-33호 별책 5~22의 원문을 옮긴 것이다. `get_course_plan_context` 답의 `teachingAssessmentSource`에 고시 번호와 별책이 붙는다.
- 성취수준 데이터(`data/kr/2022/achievement-levels/`)도 이 Worker에 묶는다(사용자 결정). 그래서 원격 `tools/list`에도 `get_achievement_levels`가 있고(`tests/handler.test.ts`, `tests/remote.e2e.test.ts`가 도구 목록과 번들 크기로 확인), 묶는 파일은 `framework.json`, `subjects.json`, `standards.json`, `core-ideas.json`, `teaching-assessment.json`, `achievement-levels/levels.json`이다.
- 선수학습 그래프(`data/kr/2022/graph/prerequisites.json`, 지금은 수학·과학·국어·영어·사회)도 묶는다. 성취기준 원문에서 규칙으로 만든 참고용 연결이고 사람 검수 전이다. 4판(2026-12-11)에서 빈 곳을 채워 같은 교과(군) 안 1,679개, 과목 사이 63개가 되었고(2026-12-26 성취기준을 고시 원문에서 다시 뽑은 뒤 같은 교과(군) 1,694개) gzip 은 2,437.10 → 2,452.91 KiB 다. 그래서 원격 `tools/list`에 `find_prerequisites`가 있다(`tests/handler.test.ts`가 확인). 만드는 법과 품질 판정은 `docs/superpowers/specs/2026-12-11-curriculum-graph-design.md`.

## 한글 파일 도구

`src/hwpx/`는 문서 내용을 받아 한글(hwpx) 파일을 만들고 1시간 동안 받을 링크(`/files/<id>/<이름>.hwpx`)를 돌려주는 도구들이다. ChatGPT처럼 파일을 직접 만들 수 없는 앱을 위한 것이다.

| 도구 | 문서 | 입력 | 원본 생성기 |
|---|---|---|---|
| `make_worksheet_hwpx` | 학습지 | 제목·블록(문단·글머리·번호·표·답 칸·쪽 나눔) | `shared/scripts/make_hwpx.py` |
| `make_rubric_hwpx` | 수행평가 채점 기준표 | `make_rubric_form.py`의 JSON (`tasks`) | `skills/rubric/scripts/make_rubric_form.py` + `rubric_form.hwpx` |
| `make_lesson_plan_hwpx` | 수업지도안(약안, 분리형·통합형) | `make_lesson_form.py`의 JSON | `skills/lesson-plan/scripts/make_lesson_form.py` + `lesson_plan_form.hwpx` |
| `make_exam_hwpx` | 평가 문항: 일반 2단 문제지(`part: "exam"`)·정답 해설(`part: "answers"`) | `make_exam_plain.py`의 JSON (`title`, `subject`, `items`) | `shared/scripts/make_exam_plain.py` + `make_hwpx.py` (`page: "sheet"`) |

- 문서마다 도구를 따로 둔다(`src/hwpx/documents.ts`). ChatGPT가 이름으로 고르기 쉽고, 입력 형식이 작고 분명하다. 검사 → 한도 → 만들기 → 보관 → 링크 순서와 한도(하루 몫)는 모든 문서가 함께 쓴다(`src/hwpx/tool.ts`). 입력이 틀리면 한도를 세지 않는다.
- 채점 기준표·수업지도안은 스킬의 학교 양식 파일을 그대로 쓴다: `python tools/export_hwpx_forms.py`가 양식을 `src/hwpx/forms/*.json`으로, 파이썬 스크립트의 결과를 `tests/fixtures/hwpx-{rubric,lesson-*}.*`로 내보낸다. `tests/hwpx-forms.test.ts`가 JS 결과(본문·머리 정보·미리보기)를 그 기준 파일과 글자 하나까지 비교하고, `tools/test_export_hwpx_forms.py`가 기준 파일이 지금 스크립트와 같은지 본다. 스크립트나 양식을 고치면 export를 다시 돌린다.
- 평가 문항은 학교 원안지 양식(`fill_exam.py`)이 아니라 일반 2단 문제지 경로(`shared/exam-paper-plain.md`)다. 원안지 채우기는 20문항에 JS로 25~35ms로 어림되어 무료 요금제 CPU 10ms에 들지 않는다(2026-12-13 측정). 도구 설명이 원안지는 플러그인에서 만들라고 안내한다. `sheet.ts`가 `make_hwpx.py`의 문제지 부분(표·합친 칸·답 칸·stem·choices·box·2단·쪽 번호)을, `exam.ts`가 `make_exam_plain.py`를 옮겼다. `python tools/export_hwpx_template.py`가 시험지 용지·문단 모양을 `template.json`에, 기준 본문을 `tests/fixtures/hwpx-exam*.*`에 쓰고 `tests/hwpx-exam.test.ts`가 글자 하나까지 비교한다. 문항 25개·글 전체(머리 글·자료 이름 포함) 1만 2천 자·`{{` 150개·`**` 100개까지(`{{`·`**`는 하나마다 줄 끝까지 짝을 찾아, 수를 따로 막지 않으면 한도 안 글로도 50~200ms가 걸렸다): 20문항 시험 예시가 로컬 Node에서 중앙값 3.4ms(95% 5.2ms), 상한 끝(자료 상자·<보기>·수식이 든 25문항)이 중앙값 7.5ms(95% 약 10ms)였다(zip CRC를 8바이트씩 셈하고 서식 항목을 한 번만 풀게 고친 뒤).
- 입력 상한(파이썬 스크립트에는 없음, Worker CPU 10ms를 지키려고 둠): 글 전체 2만 자, 채점 기준표는 과제 6개·수준 행 모두 60개·척도 합 400가지, 수업지도안은 단계 12개·활동 행 모두 40개·`{{` 60개. 입력 형식의 `maxItems`와 같다. 상한 끝의 입력이 로컬 Node에서 약 10ms, 보통 입력은 4~7ms였다(2026-12-13).

- Workers KV 네임스페이스 바인딩 `HWPX_FILES`(이름 `teachwright-hwpx`)가 있을 때만 켜진다. 파일은 `expirationTtl` 1시간으로 저절로 지워지고, 코드도 만든 시각을 보고 1시간 뒤 거절한다.
- 무료 요금제에서 KV 한도(쓰기 하루 1,000건, 00:00 UTC 초기화)를 넘으면 쓰기가 오류로 거절될 뿐 요금은 나가지 않는다([KV 한도](https://developers.cloudflare.com/kv/platform/limits/)). 그때 도구는 "오늘 한도가 찼다"고 답한다.
- 서식은 `shared/scripts/make_hwpx.py`가 원본이다. 서식을 고치면 `python tools/export_hwpx_template.py`로 `src/hwpx/template.json`을 다시 만든다(pytest가 어긋남을 잡는다).
- 요청 수 제한(`src/hwpx/limit.ts`): 만들기는 접속 주소마다 1분 10번·인스턴스마다 하루(UTC) 300번, 받기는 주소마다 1분 30번·전체 1분 600번. Worker 인스턴스 메모리에서 세므로 설정·비용이 없고, 인스턴스마다 따로 센다.
- 본문 XML은 파이썬 생성기와 같아야 한다: `tests/hwpx.test.ts`가 `tests/fixtures/hwpx-worksheet.*`(파이썬판 결과)와 비교한다.

## MCP 목록 등록 (준비만, 2026-12-14)

- **공식 MCP Registry**: `server.json`(이 폴더). 이름 `io.github.teachwright/teachwright`, 원격 전용(`remotes` 하나, `packages` 없음), 로고 없음. 짧은 설명(100자 한도)은 영어·한국어를 함께 쓰고, 긴 설명 두 언어·도구 목록·데이터 출처는 `_meta["io.modelcontextprotocol.registry/publisher-provided"]["dev.teachwright"]`에 둔다(게시 때 이 키만 남고 4KB 한도). `tests/server-json.test.ts`가 스키마 제약과 실제 배포(서버 판·원격 주소·도구 목록)를 맞춰 본다. 서버 판(`SERVER_VERSION`)을 올리면 `version`도 올린다. 레지스트리는 같은 판을 다시 게시할 수 없다.
  - 조직 네임스페이스는 조직 Owner만 게시할 수 있고, `mcp-publisher login github`(기기 코드 로그인)은 지금 조직 네임스페이스에 게시하지 못한다(registry 이슈 #1468). 조직 권한을 읽는 PAT(`read:org`)로 `mcp-publisher login github --token …` 하거나 GitHub Actions OIDC(`login github-oidc`)로 게시한다.
  - 게시: GitHub Actions 의 **Publish to MCP Registry**(`.github/workflows/mcp-registry.yml`)를 main 에서 손으로 돌린다. 공식 릴리스의 `mcp-publisher`(판 고정, cosign 서명 검증)를 받아 `validate` → `login github-oidc` → `publish` 한다.
- **Glama**: 원격 서버는 "connectors"의 Hosted endpoint로 오르거나, 공식 Registry에 게시하면 매시간 자동으로 가져간다. 저장소 루트 `glama.json`은 관리자 GitHub 아이디(`maintainers`)를 적는 소유 주장 파일이다. 커넥터 소유 주장은 로그인 뒤 받는 토큰을 `https://mcp.teachwright.dev/.well-known/glama.json`으로 내주거나 `io.github` 네임스페이스로 한다.
- **Smithery**: 2026-10-31에 계정·CLI·게시 기능을 닫고, 큐레이션한 공개 목록만 남겼다(https://smithery.ai/future). 스스로 올리는 길이 없어 파일을 두지 않는다.

# 학생 정보는 어디로 가나요 (개인정보 1쪽 설명서)

교사와 학교·교육청 보안 담당자를 위한 요약입니다. 저장소 코드에서 확인한 사실만 적었습니다(2026-12-11 기준). 확인하지 못한 것은 **확인 필요**로 적었습니다.

## 한눈에 보기

```
교사가 쓴 글·올린 파일 → AI 서비스(claude.ai, ChatGPT, Codex 등) → 그 서비스의 정책을 따름
AI 서비스 → 교육과정 MCP (검색어, 점검할 글)    → 답만 돌려줌. 서버 코드는 글을 저장·기록하지 않음
AI 서비스 → 스킬 스크립트 (한글·PPT 파일 만들기) → 아래 2절 "스크립트가 도는 곳"
교사 PC  → privacy_map.py (실명 ↔ 가명)          → 인터넷으로 보내지 않음
```

## 1. Teachwright 가 직접 받는 것: 교육과정 MCP

| 구분 | 주소 | 학생 정보 |
|---|---|---|
| 로컬 | 교사 PC 안의 프로그램(stdio) | 서버 코드에 인터넷 접속이 없어, 받은 글을 PC 밖으로 보내지 않음 |
| 원격 | `https://mcp.teachwright.dev/mcp` | 글을 받는 세 도구에는 **가명으로 보내야 함** |

- 도구 11개 가운데 8개는 검색어·성취기준 코드·과목 이름(200자 이하)만 받습니다.
- 글을 받는 도구는 셋입니다: `check_document`(문서, 원격 2만 자·로컬 6만 자), `check_alignment`(교사 글, 2만 자), `find_level_evidence`(학생 활동 기록, 5천 자).
- 원격 서버 코드(`packages/mcp-remote`)는 받은 글을 저장하지 않고 기록(log)에도 쓰지 않습니다. 데이터베이스·KV·R2, 세션, 인증, 쿠키를 쓰지 않습니다.
- 서버는 Cloudflare Workers 위에서 돌고 관측 기능(`observability`)이 켜져 있습니다. 서버 코드에는 기록을 찍는 줄이 없지만, Cloudflare가 요청마다 호출 기록을 자동으로 남깁니다: 요청 주소·방법·헤더(접속 IP가 든 `cf-connecting-ip` 포함 가능), 응답 상태, 처리 시간. **요청 본문(검색어·점검할 글)은 남지 않습니다.** 기록은 최대 7일 보관됩니다([Cloudflare Workers Logs 문서](https://developers.cloudflare.com/workers/observability/logs/workers-logs/), 2026-12-11 확인).
- 글이 인터넷으로 나가므로 학생이 드러나는 글은 가명으로 바꾸거나 로컬 MCP를 씁니다. 도구 설명에도 이 안내가 들어 있습니다.

## 2. 스크립트가 도는 곳

| 쓰는 곳 | 스크립트가 도는 곳 |
|---|---|
| Claude Code, Codex, Antigravity(agy) | **교사 PC** |
| claude.ai | Anthropic의 클라우드 코드 실행 환경("클라우드에서 코드 실행" 기능) |
| ChatGPT | 코드 실행 환경에서 도는지 **확인 필요** |

- 한글·엑셀·PPT를 만드는 스크립트는 인터넷에 접속하지 않습니다. 예외는 `image_search.py` 하나입니다. 공개 그림을 찾을 때 **검색어만** 위키미디어 공용 등 다섯 곳에 보냅니다. 교사 이름·학교·파일 내용은 보내지 않습니다.
- HTML 슬라이드 엔진은 인터넷 없이 열립니다. 브라우저에는 글자 크기와 번호 뽑기 최댓값만 저장합니다.

## 3. 가명화 도구 `privacy_map.py`

- 학생부 스킬 셋(`subject-record`, `activity-record`, `behavior-record`)에 들어 있습니다.
- 교사가 만든 명단(`실명,가명`)으로 글의 실명을 `학생A`로 바꾸고, AI가 쓴 초안의 가명을 다시 실명으로 되돌립니다. 전화번호·주민등록번호·학번은 가리고 되돌리지 않습니다.
- **교사 PC에서 명령을 실행할 수 있을 때만**(Claude Code, Codex 등) 씁니다. 파일을 대화에 올리는 claude.ai 같은 곳에서는 쓰지 않습니다. 올리는 순간 실명이 밖으로 나가기 때문입니다.
- 에이전트는 명단과 원문을 열지 않고 경로만 넘깁니다. 스크립트도 실명을 화면에 찍지 않습니다. 에이전트가 읽는 것은 가명으로 바꾼 파일뿐입니다.
- 한계: 명단에 없는 이름, 별명, 사진 속 이름표는 찾지 못합니다. 남은 곳이 있으면 종류와 줄·칸 번호만 알립니다.

## 4. 경계: Teachwright 밖의 일

- 교사가 대화창에 쓰거나 올린 내용, 에이전트가 읽은 파일은 **AI 서비스로 전송**됩니다. 교사 PC에서 도는 Claude Code·Codex도 같습니다. 보관 기간·학습 사용 여부는 각 서비스의 정책과 계정 설정을 따릅니다.
- 그래서 스킬은 실명·연락처가 보이면 작업을 멈추고, 대화를 지운 뒤 가명으로 다시 올리도록 안내합니다. 이미 나간 정보는 되돌릴 수 없습니다.
- 교사 프로필은 학교급·학년·교과만 묻습니다. 교사 이름·학교 이름·연락처는 묻지 않습니다.
- 학교가 허용한 계정을 쓰고, 소속 교육청의 생성형 AI 활용 지침을 따라 주세요.

근거 파일: `packages/mcp-remote/src/handler.ts`, `packages/mcp-remote/wrangler.jsonc`, `packages/mcp/src/*-tool.ts`, `shared/scripts/privacy_map.py`, `shared/record-check-scripts.md`, `shared/scripts/image_search.py`, `packages/slides/engine/player.js`, [설치와 업데이트](install.md).

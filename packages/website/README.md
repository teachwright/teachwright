# @teachwright/website

Teachwright 공식 사이트 **teachwright.dev** 입니다. 저장소 데이터로 정적 페이지를 만들고, Cloudflare Workers 정적 파일(static assets)로 올립니다.

- 첫 화면: 소개와 시작하기, 결과물 쇼케이스, 교사용 스킬 10개, 교육과정 MCP와 앱별 연결하기(주소 복사), 담긴 데이터, 구조, 양식 갤러리, GitHub 링크
- 숫자는 `npm run build` 할 때 센다: `data/kr/2022`(성취기준·과목·성취수준·핵심 아이디어·교수⋅학습 및 평가·선수학습 그래프), `packages/slides` 디자인 목록, `docs/gallery/img` 그림 수, `teachwright-mcp` 도구 목록
- 외부 스크립트·글꼴·추적 코드 없음. 그림은 `docs/assets/readme` 와 `docs/gallery/img` 에서 옮긴다
- 한국어판(`/`, `/install`)이 원본이고 영문판(`/en`, `/en/install`)과 저장소의 `README.en.md` 는 `src/en` 의 짝으로 만든다. 한국어 글을 고치면 그 짝도 고쳐야 만들기와 시험이 통과한다. 앱 표·명령·주소·버전은 따로 적지 않는다
- `www.teachwright.dev` 는 `teachwright.dev` 로 301 (경로·쿼리 그대로). `mcp.teachwright.dev` 는 `packages/mcp-remote` 가 맡고 이 패키지와 상관없다

| 파일 | 하는 일 |
|---|---|
| `build.mjs` | `dist/` 에 `index.html`, `install.html`(주소 `/install`), `404.html`, 영문판 `en.html`·`en/install.html`·`en/404.html`, `img/` 를 만든다 (덮어쓰기만 하고 지우지 않는다) |
| `src/stats.mjs` | 저장소 데이터에서 숫자를 센다 |
| `src/content.mjs` | 스킬·질문 예시·갤러리 견본 문구 |
| `src/apps.mjs` | 환경(웹·앱·CLI)별 앱과 연결 방법. 근거는 저장소 시험 기록과 회사 공식 도움말뿐 |
| `src/apps-view.mjs` | 첫 화면 환경별 앱 칸, 세 단계 그림, 연결하기 안내 |
| `src/page.mjs` | 첫 화면 HTML (라이트·다크, 휴대폰 폭) |
| `src/layout.mjs` | 모든 페이지가 함께 쓰는 머리·메뉴·바닥글·스타일·복사 단추 |
| `src/install-guide.mjs` | 앱별 설치 안내의 단 하나의 자료 (필요한 것·설치 순서·확인·막히는 곳·업데이트·지우기, 시험 날짜와 「시험 전」 표시) |
| `src/install-view.mjs` | 설치 안내 페이지 HTML (「어떤 앱을 쓰세요?」 → 앱별 절) |
| `src/install-summary.mjs`, `sync-guide.mjs` | 같은 자료로 README.md·docs/guide/install.md 의 설치 요약을 만든다. 자료를 고치면 `npm run guide:sync` (시험이 어긋남을 잡는다) |
| `src/mark.mjs`, `sync-mark.mjs` | Teachwright 마크의 하나뿐인 원본. 로고·README 배너·서버 아이콘(`packages/mcp/src/mark.ts`)을 만든다. 고치면 `npm run mark:sync` (시험이 어긋남을 잡는다) |
| `src/en/` | 영문판. `home`·`install`·`readme-text` 는 [한국어, 영어] 짝, `index` 는 숫자·버전이 든 짝, `notes` 는 영문판에만 있는 용어 풀이, `translate`·`readme` 는 옮기는 틀 |
| `src/worker.js`, `src/site.mjs` | www → 본 주소 이동, 정적 파일에 보안 머리글 |

```bash
npm run build                 # dist/ 만들기
npm run dev                   # 로컬 미리보기 http://127.0.0.1:8788
npm run deploy:dry            # 올리지 않고 묶음 확인
npx wrangler deploy           # 배포 (본 주소·www 사용자 지정 도메인이 함께 붙는다)
```

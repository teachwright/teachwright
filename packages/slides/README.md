# @teachwright/slides

덱 JSON을 **발표용 HTML 한 파일**로 그리는 슬라이드 엔진. 교사·교육 전문가가 Claude, Codex 같은 AI 에이전트 안에서
스킬로 쓰도록 만들었다. 화면(편집기)도 서버도 없이 명령줄 하나로 돈다.

- Node.js 18 이상, npm 의존성 없음, 빌드 없음(순수 JS). 폴더째 스킬 안에 복사해도 돈다.
- 만든 HTML은 인터넷 없이 열린다(엔진·글꼴·그림이 파일 안에 들어간다). 크롬·엣지 권장.
- 장면 29종, 디자인 약 990개(기본 테마 10 + 디자인 묶음 98개 × 색 10).

## 명령

```bash
teachwright-slides render <deck.json> -o <out.html> [--design <id>] [--student] [--fonts embed|none] [--force]
teachwright-slides validate <deck.json> [--design <id>] [--json]
teachwright-slides schema [--rules | --all]
teachwright-slides designs [--all] [--group <분류>] [--json]
```

| 명령 | 하는 일 |
|---|---|
| `render` | 검사 뒤 HTML 한 파일로 저장. 검사 오류가 있으면 멈춘다(`--force`로 무시). `--student`는 교사 메모·정답·예상 답을 뺀 학생용. `--fonts none`이면 글꼴을 넣지 않아 파일이 작아진다(PC 글꼴로 보임) |
| `validate` | 덱 형식 검사. 한국어 오류("3번째 장면(quiz): answer는 정답 보기 번호…")와 알림. 오류가 있으면 끝 코드 1 |
| `schema` | 에이전트가 덱을 쓰는 데 필요한 형식(`docs/schema.md`). `--rules`는 작성 안내(`docs/authoring.md`), `--all`은 둘 다 |
| `designs` | 디자인 목록. 기본은 묶음별 한 줄(색 갈래 c0~c9), `--all`은 id마다 한 줄, `--group 국어`처럼 거르기, `--json` |

끝 코드: 0 성공 · 1 검사 실패/읽기 실패 · 2 명령을 잘못 씀.

설치 없이: `node <이 폴더>/bin/teachwright-slides.js render deck.json -o out.html`

발표 화면에서: 방향키·스페이스·클릭으로 넘기기, 단계 공개, `N` 교사 메모, 발표자 화면, 펜·확대·타이머·번호 뽑기, 장면 목록. 주소 끝 `#s=7`로 7번째 장면부터.

## 스킬에서 부르는 법

에이전트가 할 일은 세 단계다.

1. `teachwright-slides schema --all` 을 읽고(또는 `docs/schema.md`, `docs/authoring.md` 를 스킬 참고 문서로 둔다) 덱 JSON을 쓴다.
   성취기준 원문은 Teachwright 교육과정 도구에서 받아 `goals.standard` 에 그대로 넣는다.
2. `teachwright-slides validate deck.json` — 오류 문구를 보고 JSON을 고친다(끝 코드 0이 될 때까지).
3. `teachwright-slides render deck.json -o 수업.html --design <id>` — 만든 파일을 사용자에게 건넨다. 필요하면 `--student` 로 학생용도.

SKILL.md 예:

```markdown
슬라이드가 필요하면 scripts/slides/bin/teachwright-slides.js 를 쓴다.
1. `node scripts/slides/bin/teachwright-slides.js schema --all` 로 형식을 읽는다.
2. deck.json 을 쓰고 `... validate deck.json` 이 통과할 때까지 고친다.
3. `... render deck.json -o out.html` 로 HTML을 만든다.
```

라이브러리로도 쓴다:

```js
import { buildHtml, validateDeck, listDesigns } from "@teachwright/slides";
const { ok, errors } = validateDeck(deck);
const { html, warnings } = buildHtml(deck, { design: "board", baseDir: "./" });
```

## 그리는 방식

장면 배치(글 크기 맞추기, 넘침 처리, 그림 칸 크기)는 글자를 실제로 그려 재야 하므로 Node에서 흉내 내지 않는다.
Teachpod의 HTML 내보내기처럼 엔진 JS를 파일 안에 넣고, **보는 사람의 브라우저가 그린다**.
Node 쪽은 검사, 디자인 고르기, 그림·글꼴 넣기, 학생용 사본만 한다(엔진 파일은 `node:vm` 에 실어 쓴다).

## 그림

`image.src` 에 덱 JSON 기준 상대 경로(또는 절대 경로)의 png·jpg·webp·gif·svg를 쓰면 파일 안에 넣는다(20MB까지).
`http(s)://` 주소는 그대로 두며 인터넷이 있어야 보인다(알림을 낸다). 영상·웹(embed) 장면도 인터넷이 필요하다.

## 글꼴

넣은 글꼴(OFL 1.1, 16종, 13.3MB): Pretendard, SUIT, Wanted Sans, IBM Plex Sans KR, IBM Plex Mono, 주아, 도현, 검은고딕(Black Han Sans), 고운돋움,
나눔명조(Regular·Bold), 해바라기(Sunflower), 함렛, 구기, 오르빗, 배민 한나, 싱글데이. 목록과 저작권은 `THIRD-PARTY-NOTICES.md`.

고른 기준: 기본 테마와 디자인 묶음에서 많이 쓰는 글꼴부터, 합계 15MB 이하. 디자인이 쓰는 글꼴 가운데 넣지 않은 것
(본고딕 Noto Sans KR, KoPub바탕, 고운바탕, 나눔고딕, 손글씨 글꼴 등 28종)은 PC에 있으면 그 글꼴로, 없으면 모양이 가까운 넣은 글꼴로 보인다
(`src/fonts.js` SUBSTITUTE: 고딕 → Pretendard, 바탕·명조 → 나눔명조·함렛, 손글씨 → 싱글데이, 굵은 제목 → 검은고딕).

`render` 는 덱이 쓰는 글꼴 파일을 통째로 넣는다(자르지 않는다). 그래서 HTML은 보통 3~9MB다. 작게 하려면 `--fonts none`.
글꼴을 다시 고르려면 Teachpod 글꼴 폴더를 두고 `node scripts/build-fonts.mjs <public/fonts>` (패키지를 만드는 사람만).

## v0.1에서 뺀 것과 까닭

| 뺀 것 | 까닭 |
|---|---|
| 지도(map 장면, 지도 엔진·자료 약 330KB) | 지명 → 좌표 정리를 Teachpod 서버(`server/maps.js`)가 했고, 지도 자료의 출처·라이선스를 따로 확인해야 한다. 검사에서 오류로 알린다 |
| 시네마틱 연출(cine, 효과 48종) | 덱 전체를 켜는 선택 기능이고 핵심 장면 그리기와 떨어져 있다. 엔진은 없으면 건너뛴다. 칸이 있으면 무시하고 알린다 |
| PPTX/PPTM 내보내기 | 아래 "PPTX" |
| 편집기(free-edit.js), 교사 양식(tpl-…) 가져오기 | 화면 기능 |

넣은 것: 움직이는 그림(sims.js, 13종)과 자유 편성(free) 장면. 둘 다 브라우저만으로 돌고 외부 자료가 없으며, 쓰는 덱에만 파일에 들어간다.

## PPTX

넣지 않았다. Teachpod의 `export-pptx.js` 는 숨은 브라우저 창(Teachpod.exe `--render`, `pptx-session.js`)을 띄워 장면마다 실제로 그린 DOM을 읽고
사진을 찍어 PPTX 조각을 만든다. 브라우저와 앱 서버(http://127.0.0.1) 없이는 돌 수 없어서, 화면 없는 명령줄 엔진의 범위를 넘는다.
`--format pptx` 를 주면 "아직 없다"는 오류(끝 코드 2)를 낸다. 넣으려면 헤드리스 크롬(예: Playwright) 같은 선택 의존성이 필요하다.

## 개발

```bash
npm test        # node:test, 브라우저 없이 (Node 18 이상)
```

시험 내용: 예시 덱 3개(`examples/`, 직접 쓴 가상 수업 내용) 검사·렌더, HTML 구조와 외부 주소 없음, 엔진의 장면별 HTML 생성(vm),
디자인 990개 id 해석, 학생용 사본, 한국어 오류, 명령줄 끝 코드, 글꼴 용량·라이선스, WOFF 감싸기.
실제 화면 확인(배치·글꼴 적용)은 브라우저로 HTML을 열어 본다.

## 출처

Teachpod 0.1.1(같은 저작자의 로컬 HTML 슬라이드 앱)에서 슬라이드 엔진(`public/engine`)과 HTML 내보내기(`server/export.js`),
장면 형식(`server/prompt.js`)을 분리했다. 바꾼 것: 서버 글꼴 경로 제거(`engine/themes.js` FONT_CSS), 명령줄·검사·글꼴 묶음 새로 작성.
엔진의 전역 이름은 `TeachwrightSims`, `TeachwrightMaps` 로 바꿨다(Teachpod의 `TeachpodSims` 등). 엔진에는 서버 호출·통계·업데이트 확인·잠금 코드·외부 요청이 없다
(남는 외부 주소는 사용자가 덱에 쓴 영상·링크·그림 주소뿐이다). 라이선스: MIT(`LICENSE`), 글꼴은 OFL(`THIRD-PARTY-NOTICES.md`).

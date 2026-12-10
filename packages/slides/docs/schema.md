# 덱 JSON 형식 (Teachwright slides v0.1)

에이전트가 덱 JSON을 쓰고 `teachwright-slides validate deck.json` → `teachwright-slides render deck.json -o out.html` 순서로 부른다.
장면 하나는 1600×900 화면 한 장이다. 배치(글 크기, 그림 칸, 넘침 처리)는 엔진이 정하므로 JSON에는 내용만 쓴다. HTML·CSS·색·글꼴 값은 쓰지 않는다.
(Teachpod `server/prompt.js` 의 장면 형식을 옮겼다. 앱 전용 칸(사진 목록 번호 ref, 인터넷 검색어 query, AI 그림 draw)은 뺐다.)

## 덱

```json
{
  "schema": 1,
  "kind": "lesson",
  "title": "덱 제목",
  "short": "바닥글에 쓸 짧은 제목",
  "theme": "classroom",
  "chapters": ["생각 열기", "1장 주제", "정리하기"],
  "slides": [ { "type": "cover", "ch": 0, "title": "…" } ]
}
```

| 칸 | 뜻 |
|---|---|
| `title` (필수) | 덱 제목 |
| `slides` (필수) | 장면 배열 |
| `kind` | `"lesson"`(수업, 기본) 또는 `"talk"`(발표·연수·보고) |
| `short` | 바닥글 제목 (없으면 title) |
| `theme` | 디자인 id. `teachwright-slides designs`로 목록. 명령의 `--design`이 앞선다. 없으면 `classroom` |
| `chapters` | 장 이름 배열. 장면의 `ch`가 이 번호(0부터)다. 수업은 `["생각 열기", 장마다 주제, "정리하기"]`, 발표는 `["시작", …, "정리"]` |
| `talkType` | 발표 종류: 연수·설명회·특강·보고·제안·수업 나눔 |
| `standards` | `[{code, text}]` 성취기준 원문 (goals 장면의 standard와 같은 값) |

## 모든 장면 공통

`type`(필수), `ch`(장 번호, 0부터), `notes`(교사 메모, 머리표 줄), `sec`(목표 시간, 초), `cat`("지식·이해"|"과정·기능"|"가치·태도"),
필요하면 `eyebrow`(머리글), `src`(근거 줄 예: "교과서 104쪽"), `stamp`(도장 글씨 예: "1980. 5"), `key`(학생이 기억할 한 줄), `reveal`(false면 한꺼번에 보이기), `appendix`(true면 예비 장면).

- `intent`(꼭 쓴다): 이 장면이 하는 일 하나. `"설명"|"순서"|"비교"|"확인"|"활동"|"질문"|"자료"|"정리"|"표지"`. 엔진이 이 값으로 그림과 글 가운데 무엇을 크게 놓을지 고른다.
- `question`: `{q(발문), a(예상 답)}` — 발표 때 눌러야 답이 나온다.
- 글 표기: `**굵게**`, `==형광펜==`, `[글](https://주소)` 링크, 줄바꿈 `\n`. 굵게는 한 장면에 2곳, 형광펜은 1곳까지.

### 그림 `image`

`image{src, alt, caption, sim}` — cover·section·content·image 장면과, 그림을 넣은 timeline·cards·compare·flow·vocab 장면이 같은 형식을 쓴다.

- `src`: 그림 파일 경로(덱 JSON 파일 기준 상대 경로 또는 절대 경로, png·jpg·webp·gif·svg). render가 파일 안에 넣는다(20MB까지). `http(s)://` 주소도 되지만 보는 컴퓨터가 인터넷에 연결돼야 보인다.
- `alt`: 그림 설명, `caption`: 그림 아래 한 줄(출처·기준 시점·볼 곳처럼 새 정보일 때만).
- `sim`: 사진 대신 움직이는 그림 `{kind, cfg, clear}` (아래). 그림을 지어내지 않는다: 맞는 그림이 없으면 image를 빼고 도식 장면으로 짠다.

### 움직이는 그림 `image.sim`

`{kind, cfg, clear(선택: true면 판 바탕 없이. 표지·장 표지에)}`. 그림 속 이름은 짧게(단계 이름 8자, 설명 20자 이내). cfg는 수업 자료의 실제 낱말·수치로 채우고, 자료에 없는 수치는 지어내지 않는다.

- 일반형: `"cycle"` 순환 `{steps:"단계\n단계\n…"(2~5), center(가운데 제목 8자), back:true(선택: 안쪽에 반대 방향 흐름), flow·backFlow(흐름 이름 6자), flowLabels·backLabels(화살표 이름, 줄마다 4자)}` | `"process"` 과정 `{steps:"이름|설명\n…"(3~6)}` | `"route"` 가상 지도 위 이동 `{points:[{x,y(0~100),label}] 2~6곳}` | `"graph"` 그래프 `{data:[{x,y}] 3~10개, unit, ymin, ymax}` | `"bars"` 변하는 막대 `{frames:"연도|이름:값,이름:값\n…"(막대 5개 이하), unit}`
- 수학형: `"numberline"` 수직선 `{mode:"jump"|"fraction", min, max, start, moves:"+3\n-5"(6번 이하), denom, mixed, parts, shade, add:"2\n1", percent}` | `"balance"` 양팔 저울 `{left:"이름|무게\n…"(한쪽 4개 이하), right:"…"}`
- 과학형: `"particles"` 입자 운동 `{state:"solid"|"liquid"|"gas", temp:0~100}` | `"circuit"` 전자의 흐름 `{closed:true}` | `"wave"` 파동 `{type:"transverse"|"longitudinal"}` | `"orbit"` 공전과 달의 모양 `{level:"elem"(초등용)}` | `"diffusion"` 확산 | `"watercycle"` 물의 순환

## 장면 종류와 칸

괄호 속 개수·글자 수가 한도다. 넘기면 엔진이 글을 줄이거나 장면이 붐빈다: 같은 종류의 "(계속)" 장면으로 나누고 긴 글은 notes로 옮긴다.

- **cover**: kicker(학교급·과목·단원 / 발표는 행사·날짜), big(큰 글자 1~6자), title, subtitle, tags[3개 이내], image
- **goals**: title, standard{code,text}(성취기준 원문 그대로), items[학습 목표 2개 이내], flow[{h,t} 3~5개: 오늘 배울 순서]
- **question**: title(질문 문장), nums[{v,t} 0~3개], lead, question{q,a}
- **section**: label(예: "1장", "둘째 시간"), title, text(이 장에서 볼 것 1~2문장), image
- **content**: title, lead(선택), items[3~4개, 항목당 44자 이내(그림을 넣으면 28자, question을 넣으면 3개 이내), 한 항목 한 줄], image(꼭 필요할 때만), question{q,a}(선택), key
- **timeline**: title, rows[{date,text,hl(true면 강조)} 3~5개, 항목당 40자 이내(그림을 넣으면 3개·30자)], question(선택), key, image(선택: 오른쪽 그림 칸)
- **cards**: title, lead(선택), cards[{h(12자 이내), t, back(뒤집으면 나오는 설명, 선택, 70자 이내)} 2~4개, 항목당 40자 이내(그림을 넣으면 2개·30자)], key, image(선택)
- **compare**: title, left{h,items[]}, right{h,items[]} — 면마다 items 4개 이내, 항목당 24자 이내(그림을 넣으면 2개·16자), vs(가운데 글자, 기본 "vs"), key, image(선택)
- **flow**: title, lead(선택), steps[{h,t} 3~4개, 항목당 36자 이내(그림을 넣으면 3개·24자): 원인→결과, 과정], key, image(선택)
- **image**: title, image, spots[{x,y(0~100 %),h,t}](사진 위 번호, 선택), boxes[{h,t} 1~2개, 항목당 30자 이내], question{q,a}
- **embed**: title, url(교사가 준 유튜브·웹 주소만), lead(보기 전 질문·볼 구간), question{q,a} — 인터넷이 있어야 보인다
- **numbers**: title, nums[{v(10자 이내), t} 2~4개, 항목당 35자 이내: 자료에 있는 수치만], lead, key — 발표 때 숫자가 0부터 올라간다
- **chart**: title, chartType("bar"|"line"|"stack"), unit, data[{label, value(숫자), target(선택)} 3~8개], key(해석 한 줄), src — 수치는 주어진 자료에 있을 때만
- **table**: title, cols[열 이름 2~5개], rows[[칸,…] 2~5행(key를 쓰면 4행). 칸당 2열 24자·3열 15자·4열 11자·5열 8자 이내(행이 3개 이하면 두 배)], hl(강조할 행 번호, 선택), key. 학생이 채울 칸은 `""`로 비운다
- **options**: title, columns[{h, points[2~3개, 20자 이내], cost(선택), rec(true면 추천)} 2~3개], key(추천 근거)
- **source**: title, source{text(원문 일부, 220자 이내), from(출처), kind("사료"|"지문"|"기사"|"통계"|"본문"|"대화문"|"작품"|"예문")}, marks[{phrase(원문 속 구절 그대로), note(풀이)} 1~3개, 30자 이내(원문이 150자를 넘으면 2개)], questions[{q,a} 1~2개], key(선택)
- **vocab**: title, words[{w(낱말), mean(뜻), ex(예문, 선택)} 3개 이내, 30자 이내], image(선택)
- **quiz**: title, q(문제), bogi(선택: <보기> ㄱ·ㄴ·ㄷ 문장 2~4개), options[4~5개: 초·중 4개, 고 5개, 28자 이내], answer(정답 번호 0부터), explain(정답 근거 한 줄, 40자 이내). 보기마다 틀린 까닭은 notes의 `[해설]` 줄에
- **order**: title, lead, items[{t, sub(10자 이내)} 4~6개, 22자 이내, 맞는 순서대로] — 발표 때 섞여 나온다
- **think**: title, lead(진행 방법 예: "혼자 1분 쓰기 → 짝과 2분 → 번호 뽑기로 3명"), items[생각할 질문 2~3개, 56자 이내]
- **activity**: title, steps[지시문 3~4개, 40자 이내], time("11분 (혼자 3분 → 모둠 8분)" 꼴, 20자 이내), group, output, materials(쉼표 나열, 8개 이내), safety(선택)
- **summary**: title, points[2~3개, 70자 이내의 문장], question{q,a}(선택)
- **finale**: title, message, sign
- **kinetic**: kicker(선택), lines[1~4줄, 한 줄 18자 안팎(최대 30자), 가장 중요한 말 하나를 ==형광펜==으로], style("rise"|"pop"|"type"|"stamp"), sub(선택) — 큰 글자가 낱말마다 움직이며 나오는 장면
- **solve** (수학 풀이): title, problem, expr(선택), steps[{m(식 한 줄), why(까닭 2~6자)} 2~4개], answer, key — 식 표기: `x^2` 위첨자, `a_1` 아래첨자, `{a}/{b}` 분수
- **lab** (실험·탐구): title(탐구 질문), predict(빈칸은 `___`), materials, steps[과정 3~4개, 24자 이내], cols[결과표 열 2~4개], rows[[첫 칸에 조건만, 나머지 ""] 2~4행: 결과 값을 지어내지 않는다], conclusion(`___` 빈칸), safety(쓰면 과정 3개까지)
- **sentence** (영어 문장 분석): title(볼 구문 20자 안팎), eyebrow, chunks[["끊어 읽는 말", 성분] 2~20개](성분 "S"|"V"|"O"|"C"|"M"|null. 이어 붙이면 원문과 같아야 한다), lit(덩어리마다 직독직해를 " / "로), ko(우리말 해석 90자 안팎), grammar["말: 설명" 1~3줄], src
- **ask** (보고·제안 덱의 결정 요청): title, what(무엇을), who(누가), when(언제까지), note(예산·조건 한 줄, 선택)
- **free** (자유 편성): 아래

### free (자유 편성)

`title, blocks[요소 1~6개], key(선택)`. 요소를 12열 × 4줄 격자에 놓아 장면을 직접 짠다.

- 요소 공통: `kind`, `at{c(시작 열 1~12), w(열 수), r(시작 줄 1~4), h(줄 수, 기본 1)}`, `step`(선택: 클릭 공개 순서 1,2,…), `each`(선택: true면 항목이 하나씩)
- 같은 줄(r)의 요소는 열이 겹치지 않고 합이 12를 넘지 않는다. 주 요소는 7~12열, 돕는 글은 4~5열.
- `text`: role("lead" 이끄는 한 문장 40자|"body"|"question" 발문|"example" 예시 상자|"tip" 30자|"note"), h(소제목), t(글), items[4개 이내], a(question의 예상 답)
- `pic`: image{src, alt, caption, crop([x,y,w,h] 그림의 %)}
- `cards`: items[{h(12자), t(22자), tip(22자, 선택), image(선택)} 2~4개]
- `diagram`: shape과 그 칸 — `"route"` {stops[{h(10자), t(18자), ex(32자, 선택)} 2~5개]} | `"hub"` {center(10자), around[{h,t} 3~6개]} | `"tree"` {root, branches[{h, items[3개 이내]} 2~4개]} | `"venn"` {left{h,items[]}, right{h,items[]}, both[]} 항목 3개·8자 이내 | `"cause"` {causes[3개 이내], result, effects[선택]} | `"matrix"` {cols[2~5], rows[[칸,…] 5행 이내], hl} | `"pie"` {parts[{label,value} 2~6개], unit, center} | `"dial"` 시간 원 {parts[{label, min(분)}]}
- `quiz`: q, options[2~5개], answer(0부터), explain(한 줄 40자)
- `steps`: items[{t(할 일 36자), who(누가·몇 분, 선택)} 1~5개]
- `strip`: items[{label("준비물"·"결과물"), t(30자)} 1~3개]
- `sim`: sim{kind,cfg}, caption
- 수업 장치(한 장면에 하나, 12열 전부): `gallery` items[{image, cap(16자)} 2~4장] | `choice` q(36자), options[{h(6자), t(24자)} 2~3개], actual(40자, 선택) | `sources` left{label(12자), t(원문 64자), from(24자)}, right{…}, q(36자), a | `lanes` top(6자), bottom, cols[{when(10자), top(18자), bottom} 3~5개] | `quiz2` items[{q(40자), options[2~4개, 14자], answer, explain(28자)} 꼭 2개] | `people` items[{name(8자), years(14자), feat(28자), image(선택)} 1~3명]

## 장면 넘김과 움직임 (선택)

- `trans`: "fade" 서서히 | "zoom" 확대 | "push" 밀어내기 | "morph" 같은 제목·사진이 제자리로 옮겨 가며 이어짐 | "none". 쓰지 않으면 옆으로 넘김.
- `anim`: `{kt(제목 글자 움직임: "rise"|"pop"|"type"|"stamp"), pic(사진 등장: "fade"|"zoom"|"left"|"right"|"rise"|"wipe"|"blur"|"pop"), picMove("drift": 사진이 천천히 다가옴)}`

## 글 양 한도 (모든 장면)

제목 28자 이내(한 줄, 22자 안쪽이 좋다), src 40자 이내, key 28자 이내(한 문장). 한 장면에 보이는 글은 모두 합쳐 150자 안팎(많아도 220자, 발표 덱은 더 적게).

## PPTX로 만들 때 (`teachwright-slides pptx deck.json -o out.pptx`)

같은 덱 JSON을 쓴다. 칸이 PPTX에서 어떻게 옮겨지는지:

| 칸 | PPTX에서 |
|---|---|
| `notes` | 발표자 노트. quiz는 끝에 `[정답] ②  보기 — explain`, `question.a`는 `[예상 답]` 줄이 붙는다 |
| `quiz.answer`·`explain`, `question.a`, cards의 `back`, source `questions[].a`, solve `steps`·`answer`, sentence `lit`·`ko`·`grammar`, order의 맞는 차례 | 누르면 나온다(클릭 등장 애니메이션) |
| `reveal` | 쓰지 않거나 true면 flow·timeline·content·summary 항목이 하나씩 나온다. false면 한꺼번에 |
| `anim.kt`, `anim.pic`, `trans` | 제목 글자·사진 등장 효과와 장면 넘김으로 옮긴다(`picMove`는 무시) |
| `image.src` | png·jpg·gif·svg 파일을 넣는다. webp와 `http(s)://` 주소는 넣지 못해 `[그림: alt]` 자리와 알림을 남긴다 |
| `image.sim` | 움직이지 않는다. cycle·process는 단계 도식, 나머지는 자리 표시 |
| `[글](https://주소)` | 누르면 열리는 링크 |
| `theme` | 색만 쓴다(테마 색·도형 색). 글꼴은 모두 맑은 고딕 |

## 이 버전에서 그리지 않는 것

- `map` 장면과 `image.map`, free의 `map` 요소 (지도) → validate 오류. image(지도 그림 파일)나 free로 바꾼다.
- 시네마틱 연출(`deck.cine`, anim의 scene·focus 등) → 무시하고 알림.
- 교사 양식(사용자 템플릿 `tpl-…`) → 디자인 id만 쓴다.

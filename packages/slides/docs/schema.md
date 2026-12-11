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
| `cine` | 시네마틱 연출 켜기 `{on: true, mood: "soft"\|"off", auto: false}`. **기본은 꺼짐**: 교사가 원할 때만 쓴다(아래 "시네마틱 연출") |

## 모든 장면 공통

`type`(필수), `ch`(장 번호, 0부터), `notes`(교사 메모, 머리표 줄), `sec`(목표 시간, 초), `cat`("지식·이해"|"과정·기능"|"가치·태도"),
필요하면 `eyebrow`(머리글), `src`(근거 줄 예: "교과서 104쪽"), `stamp`(도장 글씨 예: "1980. 5"), `key`(학생이 기억할 한 줄), `reveal`(false면 한꺼번에 보이기), `appendix`(true면 예비 장면).

- `intent`(꼭 쓴다): 이 장면이 하는 일 하나. `"설명"|"순서"|"비교"|"확인"|"활동"|"질문"|"자료"|"정리"|"표지"`. 엔진이 이 값으로 그림과 글 가운데 무엇을 크게 놓을지 고른다.
- `question`: `{q(발문), a(예상 답)}` — 발표 때 눌러야 답이 나온다.
- 글 표기: `**굵게**`, `==형광펜==`, `[글](https://주소)` 링크, 줄바꿈 `\n`. 굵게는 한 장면에 2곳, 형광펜은 1곳까지.

### 그림 `image`

`image{src, alt, caption, sim, map}` — cover·section·content·image 장면과, 그림을 넣은 timeline·cards·compare·flow·vocab 장면이 같은 형식을 쓴다. `map`을 쓰면 그림 칸에 실제 지도를 그린다(형식은 아래 "지도").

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
- **sentence** (영어 문장 분석, 한 장면에 문장 하나): title(볼 구문 20자 안팎), eyebrow, en(원문, 선택), chunks[["끊어 읽는 말", 성분] 2~20개, 원문 260자 이내](성분 "S"|"V"|"O"|"C"|"M"|null, 동사만 V. 띄어쓰기로 이어 붙이면 원문과 같아야 한다), lit(덩어리마다 직독직해를 " / "로, 덩어리 수와 같게), ko(우리말 해석 90자 안팎), grammar["말: 설명" 1~3줄, 줄당 50자. 말은 본문 글자 그대로], src
  - render 가 그리기 전에 정리한다: 성분의 다른 꼴(IO·DO → O, SC·OC → C, ADV·A·MOD → M), `{t, r}` 객체 덩어리, 배열로 쓴 lit, 글 하나로 쓴 grammar 를 맞춘다. 직독직해 수가 덩어리 수와 다르면 lit 을 화면에서 빼고 notes 의 `[확인]` 줄에 남긴다.
  - 덩어리가 없거나, en 과 이어 붙인 글이 다르거나, 너무 긴 문장(덩어리 20개·260자 넘음)은 validate 오류다. 덩어리를 나누거나 문장을 줄여 고친다(`--force`로 검사를 건너뛰지 않는다. 쓰면 자료 읽기(source, kind "본문") 장면으로 바뀌고 까닭이 notes 에 남는다).
  - 학생용(`--student`)에는 lit·ko 가 빠진다.
- **map** (실제 지도 위의 위치·이동·지역): title, map{…}(아래 "지도"), question{q,a}(선택), key. 지도는 엔진이 그리므로 image 가 필요 없다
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
- `map`: map{…}(아래 "지도"). 그림 칸처럼 놓인다
- 수업 장치(한 장면에 하나, 12열 전부): `gallery` items[{image, cap(16자)} 2~4장] | `choice` q(36자), options[{h(6자), t(24자)} 2~3개], actual(40자, 선택) | `sources` left{label(12자), t(원문 64자), from(24자)}, right{…}, q(36자), a | `lanes` top(6자), bottom, cols[{when(10자), top(18자), bottom} 3~5개] | `quiz2` items[{q(40자), options[2~4개, 14자], answer, explain(28자)} 꼭 2개] | `people` items[{name(8자), years(14자), feat(28자), image(선택)} 1~3명]

## 장면 넘김과 움직임 (선택)

- `trans`: "fade" 서서히 | "zoom" 확대 | "push" 밀어내기 | "morph" 같은 제목·사진이 제자리로 옮겨 가며 이어짐 | "none". 쓰지 않으면 옆으로 넘김.
- `anim`: `{kt(제목 글자 움직임: "rise"|"pop"|"type"|"stamp"), pic(사진 등장: "fade"|"zoom"|"left"|"right"|"rise"|"wipe"|"blur"|"pop"), picMove("drift": 사진이 천천히 다가옴)}`

## 지도 `map`

map 장면, `image.map`, free 의 `map` 요소가 같은 형식을 쓴다. 바탕은 Natural Earth(퍼블릭 도메인)로 만든 실제 지도이고, 위치는 **지명 표에 있는 이름만** 좌표로 바뀐다.
표에 없는 지명은 그리지 않고 validate 가 알린다(위치를 지어내지 않는다: 이름을 고치거나 `at: [경도, 위도]`를 적는다).

`map{view, base, borders, points, routes, regions, lines, rivers, names, seas, legend, reveal, caption, alt}` — 모두 선택이지만 points·routes·regions 가운데 하나나 view 는 있어야 한다.

| 칸 | 뜻 |
|---|---|
| `view` | "한반도"\|"남한"\|"북한"\|"한반도와 주변"\|"동아시아"\|"동북아시아"\|"동남아시아"\|"남아시아"\|"서아시아"\|"중앙아시아"\|"아시아"\|"유럽"\|"유라시아"\|"아프리카"\|"북아메리카"\|"남아메리카"\|"오세아니아"\|"세계"\|"세계(대서양 중심)", 또는 `{lon:[서, 동], lat:[남, 북]}`. 빼면 내용에 맞춰 고른다 |
| `borders` | 한반도 지도의 경계: "시도"(기본)\|"남북"(군사 분계선만)\|"없음"(1945년 이전 내용) |
| `points` | `[{name(지명), at([경도, 위도], 선택), label(지도에 적을 이름 12자, 빼면 name), kind("dot"\|"num" 번호\|"star" 중심지), color, key(범례 16자), step, text}]` 10곳 이내 (key·question 이 하나 있을 때마다 2곳 적게) |
| `routes` | `[{via[지나는 지명 2~8개, 차례대로], label, color, arrow(false면 화살표 없음), dash(true면 점선), straight, step, text}]` 4개 이내 |
| `regions` | `[{name(시도·나라 이름, 또는 묶음: 영남·호남·충청·수도권·소련·유고슬라비아·체코슬로바키아·유럽 같은 대륙), color, key, step, text}]` |
| `lines` | `[{lat(위도), label}]` 3개 이내 (예: `{lat: 38, label: "38도선"}`) |
| `rivers` | 한반도 지도에 이름을 적을 강: 한강·낙동강·압록강·두만강 |
| `names` · `seas` · `legend` · `reveal` | false 면 둘레 나라 이름·바다 이름·범례·단계 공개를 끈다 |
| `caption` | 출처·기준 시점 (80자) |

- `color`: "accent"\|"accent2"\|"red"\|"blue"\|"green"\|"orange"\|"purple"\|"teal"\|"yellow"\|"gray". 색만으로 구별하지 않게 key 나 이름표를 함께 쓴다.
- `step`: 몇 번째 클릭에 나타나는지(1부터, 같은 번호는 함께, 0은 처음부터). 지도 속 점·경로·지역과 옆 목록 줄이 같은 클릭에 함께 나타난다.
- `text`: 그 단계에 지도 옆 목록에 나올 한 줄(30자, 날짜 + 일어난 일). 목록은 4줄 이내(key 를 쓰면 3줄, question 까지 쓰면 2줄)라서 text 는 단계마다 한 요소에만 적는다. 설명이 하나도 없으면 지도가 칸을 다 쓴다.
- 지명은 자료에 나온 실제 지명만 쓴다. 우리나라 시·군, 북한의 주요 도시, 나라 이름, 각 나라의 수도와 큰 도시는 이름만 적으면 찾는다(예: "마산", "평양", "상하이"). 동·읍·면이나 건물·유적은 그곳이 속한 시·군 이름을 name 에, 원래 이름을 label 에 적는다(예: name "천안", label "아우내 장터").
- 나라 경계는 오늘날 경계뿐이다. 옛 나라의 영토(삼국·고려·제국의 영역 등)는 칠할 수 없으니 points·routes 로만 나타내고, 꼭 필요하면 지도 그림 파일(image.src)을 쓴다. 1945년 이전 한반도는 `borders: "없음"`, 옛 시대의 세계·동아시아 지도는 `names: false`.
- 위치·이동·퍼져 나감·지역 구분이 내용의 핵심일 때 쓴다(시위가 번진 도시, 전선의 이동, 탐험·무역의 길, 공업 단지 분포). 실제 지명이 있는 이동은 움직이는 그림 route 가 아니라 map 으로 만든다.
- HTML 에는 지도를 쓰는 덱에만 지도 엔진(약 220KB)이 들어간다. 한반도 지도만 쓰면 세계 바탕 자료는 넣지 않는다.
- 라이브러리 함수 `cleanMap(map)`(src/maps.js)은 지명 표에 없는 곳을 빼고 한도를 넘는 것을 줄인 사본과, 교사 메모에 남길 줄을 돌려준다(render 는 덱을 바꾸지 않는다).

## 시네마틱 연출 (선택, 기본 꺼짐)

장면에 영화 같은 효과(도장·흐림·사진 분위기·장면 효과 48종)를 더한다. **덱에 `"cine": {"on": true}` 가 있을 때만** HTML 에 시네마틱 엔진이 들어가고 효과가 보인다.
켜지 않은 덱의 시네마틱 칸은 validate 가 "무시됩니다"라고 알리고 그리지 않는다. 교사가 원할 때만 켠다.

덱 칸 `cine`:

| 칸 | 뜻 |
|---|---|
| `on` | true 면 켠다 (`"cine": true` 도 같다) |
| `mood` | "soft"(기본: 장면 가장자리를 살짝 어둡게) \| "off"(분위기 표시 없이 효과만) |
| `auto` | true 면 발표를 열고 1.2초 뒤 자동 재생을 시작한다(장면마다 `anim.dur` ms, 없으면 단계마다 3.5초). 주소 끝 `?auto` 도 같다 |

발표 중 키: `A` 자동 재생 켜고 끄기, `V` 시네마틱 효과 끄고 켜기. 움직임 줄이기 설정을 켠 컴퓨터에서는 움직이지 않고 끝 모습만 보인다. 장면 넘김(trans)을 적지 않은 장면은 흐려지며 넘어간다.

장면의 `anim` 안에 더하는 칸 (모두 선택):

- `scene`: `{name: 효과 이름, s: 클릭 차례(0 = 장면과 함께, 1 = 첫 클릭 …), …재료}` 장면 효과 하나. 재료가 모자라거나 맞지 않으면 그리지 않고 validate 가 알린다. 모르는 이름은 오류.
- `stamp`: `{t: 결론 한 마디(8자), s: 클릭 차례}` 장면 안 도장
- `focus`: `[{s: 클릭 차례, keep: [또렷하게 남길 요소 번호(1부터)]}]` 그 클릭부터 나머지 요소는 흐리게
- `until`: `[요소마다 몇 번째 클릭까지 보일지, 0 = 끝까지]` 앞 단계 요소를 치울 때
- `picMood`: `[처음, 1번째 클릭 뒤, …]` 값은 ""\|"mono"\|"dark"\|"sepia"\|"blur" (사진 장면만)
- `blurText`: true 면 제목을 한 글자씩 흐릿하게 (표지·핵심 장면 두세 곳만)
- `quiet`: true 면 무거운 내용(전쟁·재난·피해): 장면 효과·도장·사진 분위기 없이
- `dur`: 자동 재생 때 이 장면에 머물 시간(ms, 2000~60000)

쓰는 규칙:

1. 장면마다 학생이 기억할 한 문장을 정하고, 그 뜻에 맞는 장면 효과를 **하나만** 고른다. 맞는 것이 없으면 넣지 않는다. 효과 없는 장면을 덱의 절반 안팎 섞는다.
2. 같은 장면 효과는 한 덱에 두 번까지. 표지·장 표지·마무리·kinetic 장면에는 화면을 덮는 효과를 그리지 않는다(letters 는 blurText 로 바뀐다). blurText·stampbig·glow 정도만 쓴다.
3. 화면을 덮는 효과(글·수·공간·시간 묶음, 큰 도장·창살·금 가기·질문 상자)는 제 클릭 하나를 따로 갖고 다음 클릭에 빠진다. 그 뒤의 내용·도장 차례는 한 클릭씩 뒤로 밀린다. 내용과 다른 클릭(s ≥ 1)에 둔다.
4. 차례는 사실 → 강조 → 질문. 질문 상자(askbox)는 그 장면의 마지막 클릭, 생각할 시간 막대(thinkbar)는 질문이 나온 클릭.
5. 재료의 글·숫자는 자료에 있는 사실만 쓴다. 수·양 효과는 자료에 수치가 있을 때만. 사진 효과는 image.src 가 있는 장면에만(`src2` 두 번째 사진은 png·jpg·webp·gif).
6. 글자 수 한도(아래 표의 숫자)를 넘기면 화면에서 잘린다.

효과 표 (이름 — 효과 (뜻) {재료: 글N = N자까지, 수 = 숫자, ? = 선택}):

```
· 글·타이포그래피
  - letters — 한 글자씩 흐릿하게 (제목·핵심 문장을 또렷하게 새긴다) {t:글40}
  - scramble — 글자 섞이다 바뀜 (이름·용어·제도가 바뀌었다) {from:글12, to:글12}
  - rewrite — 지우고 고쳐 쓰기 (잘못 알던 것을 바로잡는다) {wrong:글16, right:글16}
  - echo — 메아리 (강요·되풀이되는 말) {t:글30}
  - typewriter — 타자기 (기록·문서·사료를 읽는다) {t:글80, from?:글20}
  - zoomword — 낱말 하나만 커짐 (문장 속 핵심어를 짚는다) {t:글40, word:글8}
  - fillblank — 빈칸에 낱말 떨어짐 (정답·개념을 채운다) {t:글40, word:글10}
  - ticker — 흐르는 글 띠 (구호·뉴스 제목이 지나간다) {items:[글20 2~5개]}
· 수·양
  - dots — 점 그림 (큰 수를 셀 수 있는 점으로) {total:수, unit:수, noun?:글6, label?:글16}
  - dotgap — 두 수 차이 (겉보기 수와 실제 수의 차이) {a:수, b:수, unit:수, noun?:글6, la:글12, lb:글12}
  - fill — 물 차오름 (비율·채움 정도) {pct:수, label?:글16}
  - stack — 쌓이는 블록 (해마다 늘어나는 양) {items:[{k:글8,v:수} 2~6개], noun?:글6}
  - scale — 저울 기울어짐 (두 쪽을 견주고 불균형을 본다) {la:글10, a:수, lb:글10, b:수, noun?:글6}
  - circles — 크기 비교 원 (넓이로 크기 차이를 본다) {items:[{k:글10,v:수} 2~3개], noun?:글6}
  - pieout — 조각 벌어지는 원그래프 (전체 가운데 한 부분을 강조) {items:[{k:글10,v:수} 2~5개], pick?:수}
  - countdown — 줄어드는 수 (감소·남은 양) {from:수, to:수, noun?:글6, label?:글16}
· 공간·관계
  - draw — 선·화살표 그려짐 (이동·연결·경로) {nodes:[글10 2~5개]}
  - travel — 경로 따라 움직이는 점 (이동·전파되는 길) {nodes:[글10 2~5개]}
  - ripple — 퍼지는 원 (영향·범위가 넓어진다) {steps:[글12 2~3개]}
  - network — 연결망 이어짐 (관계·협력) {center:글10, items:[글10 3~6개]}
  - gather — 흩어진 것이 모임 (조직·통제·통합) {item:글8, n?:수, label?:글16}
  - scatter — 모인 것이 흩어짐 (해체·확산·이주) {item:글8, n?:수, label?:글16}
  - pull — 가운데로 빨려 들어감 (수탈·집중) {center:글10, items:[글8 3~8개]}
  - burst — 밖으로 퍼져 나감 (전파·수출) {center:글10, items:[글8 3~8개]}
  - split — 하나가 둘로 갈라짐 (분열·분화) {from:글10, a:글10, b:글10}
· 시간·흐름
  - playhead — 연표 위 빛나는 점 (시대 흐름과 중요한 구간) {marks:[{when:글10,t:글12} 2~6개], hi?:수}
  - clock — 시계 바늘 돌기 (시간이 흐른다) {from:글8, to:글8, label?:글16}
  - calendar — 달력 넘어감 (날짜·기간) {dates:[글12 2~5개]}
  - beforeafter — 밀어서 전/후 비교 (변화 전과 후) {before:글12, after:글12, src2?:두 번째 사진}
  - daynight — 색이 바뀌는 바탕 (낮과 밤, 계절의 흐름) {from:글8, to:글8}
  - cycle — 순환 화살표 (되풀이·순환) {items:[글10 3~5개], center?:글8}
· 사진 (image.src 가 있는 장면만)
  - kenburns — 천천히 다가옴 (사진을 오래 들여다보게)
  - slit — 가는 띠에서 열림 (극적인 첫 사진)
  - polaroid — 떨어져 놓임 (사람·장소를 기억에 남긴다) {cap?:글12}
  - mood — 분위기 바뀜 (흑백·어둡게·옛 사진 색으로 분위기 전환) {to?:mono|dark|sepia}
  - loupe — 돋보기 (사진의 한 곳을 키워 본다) {x:수, y:수, label?:글12}
  - spotlight — 스포트라이트 (사진의 한 곳만 밝게) {x:수, y:수, label?:글12}
  - crossfade — 겹쳐 바뀜 (같은 곳의 전과 후) {src2?:두 번째 사진, la?:글10, lb?:글10}
  - parallax — 앞뒤 층 깊이 (사진에 깊이를 준다)
· 감정·분위기
  - stampbig — 크게 도장 쾅 (장면의 결론 한 마디) {t:글8}
  - bars — 창살 내려옴 (억압·구속) {label?:글16}
  - crack — 금 가기 (붕괴·균열) {label?:글16}
  - shake — 흔들림 (충격·지진) {label?:글16}
  - glow — 빛이 번짐 (희망·해방) {label?:글16}
  - depth — 깊이 재기 (깊이·높이·규모) {to:수, noun?:글4, label?:글16}
· 수업 장치
  - askbox — 질문 상자 떠오름 (마지막 단계의 생각할 질문) {q:글44, hint?:글30}
  - curtain — 가림막 열기 (답·사진을 극적으로 공개) {label?:글12}
  - thinkbar — 생각할 시간 막대 (토의·생각 시간을 보여 준다) {sec?:수, label?:글12}
```

(효과 표의 원본은 `engine/cine.js` 안 CineModel 의 SCENE 표다.)

## 글 양 한도 (모든 장면)

제목 28자 이내(한 줄, 22자 안쪽이 좋다), src 40자 이내, key 28자 이내(한 문장). 한 장면에 보이는 글은 모두 합쳐 150자 안팎(많아도 220자, 발표 덱은 90자 안팎·많아도 150자).
장면 종류별 개수·글자 한도는 위 "장면 종류와 칸"의 괄호 숫자다. 넘치면 validate 가 어느 칸이 몇 자 넘쳤는지 알린다. 엔진도 validate 도 글을 자르지 않는다: 고치는 법은 `authoring.md` 8절.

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
| map 장면, `image.map`, free `map` | 엔진이 그린 실제 지도를 그림(svg)으로 넣는다. map 장면은 `step` 마다 점·경로·지역과 옆 목록 줄이 클릭으로 함께 나온다. 지명 표에 없는 곳은 빼고 노트에 적는다. 그릴 것이 없으면 `[지도: …]` 자리와 노트 안내 |
| `cine`, `anim.scene`·`stamp`·`blurText` 등 시네마틱 칸 | 옮기지 않는다(알림만). 장면 내용은 그대로 들어간다 |
| `[글](https://주소)` | 누르면 열리는 링크 |
| `theme` | 색만 쓴다(테마 색·도형 색). 글꼴은 모두 맑은 고딕 |

## 그리지 않는 것

- 교사 양식(사용자 템플릿 `tpl-…`) → 디자인 id만 쓴다.

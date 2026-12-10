# 성취수준 데이터 (data/kr/2022/achievement-levels)

2022 개정 교육과정 **고등학교 공통과목과 선택과목**(일반·진로·융합선택, 제2외국어, 교양, 정보·한문·보건·환경·진로와 직업, 과학·체육·예술 계열)의 성취기준별 성취수준과 영역별 성취수준을 JSON으로 담는다.
이 폴더는 저장소의 코드(MIT)·성취기준 데이터(CC BY 4.0)와 **이용 조건이 다른 별도 묶음**이다.

| 파일 | 내용 |
|---|---|
| `levels.json` | 성취수준 항목 3,755개 (성취기준별 3,108, 영역별 647), 진술문 23,715개, 과목(`subjects.json` id) 225개, 원 자료 41개 |
| `schema.json` | `levels.json` 의 JSON Schema (2020-12) |

## 출처

- **자료**: 한국교육과정평가원, 「2022 개정 교육과정에 따른 고등학교 ○○과 공통과목 성취수준」(2024), 「○○과 선택과목 성취수준 현장 보급본」(2025), 「○○과 성취수준(고등학교)」(2024)
- **배포처**: 국가교육과정정보센터(NCIC) 성취수준 게시판 <https://ncic.re.kr/bbs/standard/list.do>

게시물 주소는 목록 페이지를 먼저 연 브라우저(세션 쿠키)에서만 열린다. 받은 파일 이름과 sha256은 `levels.json` 의 `sources` 와 `tools/achievement-levels/sources.json` 에 있다. 과목 수는 원 자료 장 제목(`sourceSubject`) 기준이다.

| 게시물 | 자료 | 과목 | 성취기준별 | 영역별 | 진술문 |
|---|---|---:|---:|---:|---:|
| [782](https://ncic.re.kr/bbs/standard/view/782.do) | 역사과 공통과목 | 2 | 26 | 6 | 160 |
| [784](https://ncic.re.kr/bbs/standard/view/784.do) | 국어과 공통과목 | 2 | 29 | 12 | 325 |
| [780](https://ncic.re.kr/bbs/standard/view/780.do) | 수학과 공통과목 | 4 | 73 | 14 | 575 |
| [781](https://ncic.re.kr/bbs/standard/view/781.do) | 영어과 공통과목 | 4 | 65 | 8 | 445 |
| [783](https://ncic.re.kr/bbs/standard/view/783.do) | 사회과 공통과목 | 2 | 30 | 10 | 300 |
| [779](https://ncic.re.kr/bbs/standard/view/779.do) | 과학과 공통과목 | 4 | 43 | 10 | 317 |
| [774](https://ncic.re.kr/bbs/standard/view/774.do) | 정보과 (고등학교) | 5 | 98 | 22 | 820 |
| [775](https://ncic.re.kr/bbs/standard/view/775.do) | 한문과 (고등학교) | 3 | 33 | 4 | 225 |
| [776](https://ncic.re.kr/bbs/standard/view/776.do) | 보건과 (고등학교) | 1 | 26 | 5 | 93 |
| [777](https://ncic.re.kr/bbs/standard/view/777.do) | 환경과 (고등학교) | 1 | 21 | 5 | 78 |
| [778](https://ncic.re.kr/bbs/standard/view/778.do) | 진로와 직업 (고등학교) | 1 | 15 | 3 | 54 |
| [1396](https://ncic.re.kr/bbs/standard/view/1396.do) | 수학과 선택과목 | 11 | 181 | 39 | 1,490 |
| [1398](https://ncic.re.kr/bbs/standard/view/1398.do) | 영어과 선택과목 | 11 | 144 | 10 | 870 |
| [1399](https://ncic.re.kr/bbs/standard/view/1399.do) | 역사과 선택과목 | 3 | 39 | 13 | 260 |
| [1400](https://ncic.re.kr/bbs/standard/view/1400.do) | 과학과 선택과목 | 15 | 241 | 47 | 1,910 |
| [1401](https://ncic.re.kr/bbs/standard/view/1401.do) | 도덕과 선택과목 | 4 | 57 | 21 | 600 |
| [1402](https://ncic.re.kr/bbs/standard/view/1402.do) | 음악과 선택과목 | 4 | 37 | 9 | 192 |
| [1403](https://ncic.re.kr/bbs/standard/view/1403.do) | 체육과 선택과목 | 7 | 48 | 16 | 288 |
| [1404](https://ncic.re.kr/bbs/standard/view/1404.do) | 사회과 선택과목 | 12 | 156 | 49 | 1,515 |
| [1405](https://ncic.re.kr/bbs/standard/view/1405.do) | 미술과 선택과목 | 4 | 36 | 9 | 189 |
| [1406](https://ncic.re.kr/bbs/standard/view/1406.do) | 제2외국어과(독일어) 선택과목 | 4 | 53 | 10 | 415 |
| [1407](https://ncic.re.kr/bbs/standard/view/1407.do) | 제2외국어과(스페인어) 선택과목 | 4 | 60 | 10 | 450 |
| [1408](https://ncic.re.kr/bbs/standard/view/1408.do) | 제2외국어과(일본어) 선택과목 | 4 | 63 | 10 | 465 |
| [1409](https://ncic.re.kr/bbs/standard/view/1409.do) | 제2외국어과(중국어) 선택과목 | 4 | 61 | 10 | 455 |
| [1410](https://ncic.re.kr/bbs/standard/view/1410.do) | 제2외국어과(아랍어) 선택과목 | 4 | 66 | 10 | 480 |
| [1411](https://ncic.re.kr/bbs/standard/view/1411.do) | 제2외국어과(러시아어) 선택과목 | 4 | 55 | 10 | 425 |
| [1412](https://ncic.re.kr/bbs/standard/view/1412.do) | 교양과 선택과목 | 7 | 90 | 28 | 354 |
| [1413](https://ncic.re.kr/bbs/standard/view/1413.do) | 제2외국어과(베트남어) 선택과목 | 4 | 58 | 10 | 440 |
| [1414](https://ncic.re.kr/bbs/standard/view/1414.do) | 예술 계열(문예 창작) 선택과목 | 7 | 70 | 14 | 560 |
| [1415](https://ncic.re.kr/bbs/standard/view/1415.do) | 제2외국어과(프랑스어) 선택과목 | 4 | 57 | 10 | 435 |
| [1416](https://ncic.re.kr/bbs/standard/view/1416.do) | 과학 계열(과학) 선택과목 | 9 | 266 | 35 | 1,855 |
| [1417](https://ncic.re.kr/bbs/standard/view/1417.do) | 체육 계열 선택과목 | 13 | 91 | 36 | 995 |
| [1418](https://ncic.re.kr/bbs/standard/view/1418.do) | 예술 계열(음악) 선택과목 | 7 | 56 | 14 | 490 |
| [1419](https://ncic.re.kr/bbs/standard/view/1419.do) | 기술가정과 선택과목 | 7 | 124 | 22 | 950 |
| [1420](https://ncic.re.kr/bbs/standard/view/1420.do) | 예술 계열(무용) 선택과목 | 8 | 58 | 16 | 530 |
| [1421](https://ncic.re.kr/bbs/standard/view/1421.do) | 예술 계열(미술) 선택과목 | 7 | 77 | 20 | 685 |
| [1422](https://ncic.re.kr/bbs/standard/view/1422.do) | 국어과 선택과목 | 8 | 75 | 0 | 375 |
| [1423](https://ncic.re.kr/bbs/standard/view/1423.do) | 과학 계열(수학) 선택과목 | 5 | 105 | 17 | 780 |
| [1424](https://ncic.re.kr/bbs/standard/view/1424.do) | 예술 계열(사진) 선택과목 | 6 | 50 | 11 | 415 |
| [1425](https://ncic.re.kr/bbs/standard/view/1425.do) | 예술 계열(연극) 선택과목 | 8 | 111 | 27 | 910 |
| [1426](https://ncic.re.kr/bbs/standard/view/1426.do) | 예술 계열(영화) 선택과목 | 6 | 64 | 15 | 545 |

## 이용 조건 (반드시 읽을 것)

- **조사상 공공누리 제2유형(출처표시-상업적 이용금지-변경 가능)으로 본다.** NCIC 저작권 정책이 평가원 저작물을 제2유형으로 이용하게 한다(<https://ncic.re.kr/mbr/policy.do>). 근거와 남은 의문은 `docs/research/achievement-levels-license.md`.
- 2026-12-10 확인: 넣은 게시물 41개(와 넣지 않은 외국어·국제 계열 10개)의 본문과 받은 hwp 문서 안에는 공공누리 표시나 별도 이용 조건 문구가 **없다**. 정책상 "공공누리가 부착되지 않은 자료"는 담당자와 사전 협의 대상이므로, 평가원 답을 받으면 이 절을 고친다.
- 따라서 이 폴더의 데이터는 **비상업적 목적으로만** 쓰고, 다시 쓸 때 다음 출처를 붙인다.
  > 출처: 한국교육과정평가원, 2022 개정 교육과정에 따른 고등학교 공통과목·선택과목 성취수준(2024~2025), 국가교육과정정보센터(NCIC) <https://ncic.re.kr/bbs/standard/list.do>
- 저장소의 MIT·CC BY 4.0 라이선스는 이 폴더에 적용되지 않는다. 이 폴더를 상업 배포물(유료 패키지 등)에 넣지 않는다.

## 형식 (schemaVersion 1)

`{ schemaVersion, frameworkId: "kr-2022", kind: "achievementLevels", license, sources[], counts, count, items[] }`. 항목 하나가 한 줄이다.

### 성취기준별 성취수준 (`type: "standardLevels"`)

| 필드 | 뜻 | 예 |
|---|---|---|
| `id` | `al:` + `standards.json` 의 `id`. 보통 성취기준 코드이고, 한 코드를 두 과목이 쓰면 `코드\|과목` | `al:[10한사1-01-01]`, `al:[12심독01-01]\|심화 독일어` |
| `standardCode` | `standards.json` 의 `code` | `[10한사1-01-01]` |
| `subjectId` | `subjects.json` 의 `id` (코드로 찾음) | `high:사회:한국사1` |
| `sourceSubject` | 원 자료 장 제목의 과목 이름 | `한국사1`, `공통국어1` |
| `levelScale` | `ABCDE`(5수준) 또는 `ABC`(3수준: 과학탐구실험, 체육·음악·미술 일반선택과 진로선택, 교양, 보건, 생태와 환경, 진로와 직업 등 28과목) | |
| `levels[]` | `{ level, statement }` | `{ "level": "A", "statement": "고대 국가의 … 파악할 수 있다." }` |
| `source` | `{ id, document, url, publisher, year }` | `url`: 게시물 주소 |
| `origin` / `reviewed` | `official` / `false` | |

### 영역별 성취수준 (`type: "areaLevels"`)

`id`(`al:area:<코드 앞자리>-<영역 차례>`, 예 `al:area:10한사1-01`; 코드 앞자리를 두 과목이 쓰면 뒤에 `|과목`), `subjectId`, `sourceSubject`, `area`(원 자료의 영역 이름), `areaIndex`, `standardCodes[]`, `levelScale`, `levels[]`(`{ level, category, statement }`), `source`, `origin`, `reviewed`.

- `category` 는 `지식·이해`, `과정·기능`, `가치·태도` 가운데 하나다. 한국사처럼 범주를 나누지 않은 표는 `null` 이다(영역 19개).
- `levelScale` 이 `P` 인 영역 41개가 있다. 보건, 생태와 환경, 진로와 직업, 교양 7과목은 영역별 성취수준을 이수(P) 한 수준으로만 진술한다.
- `area` 는 원 자료 표의 영역 이름이다. 앞의 `(1)` 같은 번호는 뗐고, 표 칸이 비어 있으면 그 앞 `(1) 영역 이름` 문단에서 가져온다. 영역 구분이 없는 과목(한문 고전 읽기, 언어생활과 한자)은 `null` 이다.
- 국어 선택과목 8과목, 영어 선택과목 6과목, 제2외국어 회화·문화 16과목에는 영역별 성취수준이 없다(원 자료대로: 영역 구분이 없는 과목).
- `standardCodes` 는 코드 가운데 두 자리(영역 번호)와 `areaIndex` 를 맞춰 **기계적으로 이은 것**이다.

### 진술문 표기

- 원문 그대로다. 표 칸 안의 여러 문단은 공백 하나로 이었고, 문단 앞뒤 공백만 지웠다(문장 안 겹공백도 원문대로 남겼다).
- `⟪ ⟫` 안은 **한글 수식 스크립트 원문**이다(예: `⟪y= {ax+b} over {cx+d}⟫`). 41개 항목에 있다. 읽기 좋은 꼴로 바꾸지 않았다.
- 범주 이름만 `지식･이해`, `지식ㆍ이해` 등을 `지식·이해` 로 맞췄다.

## 알아 둘 점

- 사람이 원문과 전수 대조하지 않았으므로 모든 항목이 `reviewed: false` 다.
- **PDF판 대조**: 각 진술문의 한글 글자열이 같은 게시물의 PDF판에 있는지 확인했다. 23,715개 중 23,620개가 그대로 있고, 89개는 PDF 쪽 머리글이 끼어든 것, 6개는 쪽이 바뀌는 곳에서 PDF 글자 순서가 섞인 것이다(갈라진 앞뒤 글은 모두 PDF에 있다). 글이 실제로 다른 곳은 공통과목의 아래 2곳뿐이다.
  - `al:area:10공수2-01` C수준 과정·기능(HWP에만 "원의 중심의 좌표와 반지름의 길이가 주어졌을 때"), `al:area:10기수2-01` C수준 과정·기능(HWP는 "두 직선의 평행 조건과 수직 조건에 관련된 간단한 문제를 해결할 수 있다", PDF는 "안내된 절차에 따라 …"). 이 데이터는 HWP판을 따른다.
- **원 자료를 고친 곳** (`tools/achievement-levels/sources.json` 의 `textFixes`, 변환 보고서의 `codeFixes`)
  - 과학과 선택과목(1400) '물질과 에너지' 장: 성취기준 칸에 `[12화학03-03]` 으로 적힌 "엔트로피의 의미를 …" 는 문장으로 보아 `[12물에03-03]` 이다.
  - 체육과 선택과목(1403) 스포츠 생활2 첫 성취기준: 원문 코드 `〔2스생2-01-01` 을 `[12스생2-01-01]` 로 고쳤다.
  - 영어과: 원문 코드의 라틴 글자 `II` 를 `Ⅱ` 로 맞췄다(`[12영II-01-01]` → `[12영Ⅱ-01-01]`).
- **원 자료에 없는 성취기준**: 교양과(1412) 심리학의 `[12심리02-04]`, `[12심리02-05]`, `[12심리03-04]` 는 HWP·PDF 모두에 성취수준이 없다(`sources.json` 의 `knownMissing`). 나머지 다룬 과목은 성취기준이 빠짐없이 있다.
- **원 자료의 성취기준 문장이 `standards.json`(고시)과 글자가 다른 곳**: 327곳 중 대부분은 가운뎃점·띄어쓰기·수식 표기 차이와, 과학 선택과목 문서가 성취기준 칸에 `<탐구 활동>` 을 함께 적은 것이다. 낱말이 다른 곳은 약 30곳이다(예: `[12삶종04-01]` 자료 "덕묵", `[12동역03-02]` 자료 "시아·태평양", `[12음사02-03]` 자료 "음악 국가유산"/고시 "음악 문화유산", `[12사삶02-05]` 자료 "시각예술"/고시 "시간예술", `[12생활03-01]` 고시 "생할과학"). 성취기준 문장은 이 폴더에 싣지 않고 `standards.json` 을 쓴다.
- **영역 이름이 `standards.json` 의 `area` 와 다른 곳**(가운뎃점·띄어쓰기 차이 빼고 11곳): 통합사회1 5영역("생활공간의 변화"/"생활공간과 사회"), 물리학 3영역(표 칸 "탄성파와 소리", 그러나 문단 제목·진술문·고시는 "빛과 물질" — 원 자료 표 칸의 잘못으로 보인다), 과학의 역사와 문화 1·2, 기후변화와 환경생태 2, 삶과 종교 3, 무용 기초 실기 1·2, 안무 1, 한문 고전 읽기·언어생활과 한자(영역 이름 없음).
- `subjects.json` 은 공통국어1·2, 공통수학1·2 등을 한 과목으로 묶는다. 원 자료의 과목 구분은 `sourceSubject` 에 있다.
- 원 자료에 있는 "성취수준의 일반적 특성" 표(전 과목 공통), 예시 평가 도구, 채점 기준은 싣지 않았다. 원 자료에는 과목 전체 성취수준(학기 단위)이 없다.

## 넣지 않은 자료 (2026-12-10 기준)

| 자료 | 게시물 | 이유 |
|---|---|---|
| 외국어·국제 계열 선택과목(사회, 영어, 제2외국어 8종) | 1847 ~ 1856 | 원 자료의 성취기준 코드(예: `[12국경01-01]`, `[12심독Ⅰ03-01]`) 716개 가운데 `standards.json` 과 맞는 것이 하나도 없다. 고시 데이터에 이 계열의 성취기준이 들어오면 다시 본다. 받은 파일의 sha256 은 `sources.json` 의 `excluded` 에 있다. |
| 중학교 각 교과 | 762 ~ 773 | 범위 밖 |
| 초등학교 학년별 묶음 | 761 | 범위 밖 |

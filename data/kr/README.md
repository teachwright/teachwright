# 한국 교육과정 데이터 (data/kr)

Teachwright의 첫 나라 팩이다. 2022 개정 교육과정(초·중·고, 직업계 고등학교 전문 교과 제외)의 성취기준, 성취기준 해설, 핵심 아이디어를 JSON으로 담는다.

| 파일 | 내용 | 개수 |
|---|---|---|
| `2022/framework.json` | 이 판 전체의 설명, 고시 번호, 데이터 출처, 라이선스, 학년(군) 표, 개수 | 1 |
| `2022/subjects.json` | 과목과 과목별 영역 목록 | 과목 264, 영역 916 |
| `2022/standards.json` | 성취기준 (문장, 해설, 학교급, 학년군, 과목, 구분, 영역, 출처) | 4,451행 (서로 다른 코드 4,440) |
| `2022/core-ideas.json` | 핵심 아이디어 문장 | 1,133 |
| `schema.json` | 위 파일들의 JSON Schema (2020-12) | |

## 출처와 라이선스

- **고시**: 교육부 고시 제2022-33호 「초·중등학교 교육과정」(2022. 12. 22.), 국가교육위원회 고시 제2024-3호.
- **성취기준·해설 데이터**: [greatsong/k-curriculum-2022](https://github.com/greatsong/k-curriculum-2022) v3.0.1의 `data/standards.json`. **CC BY 4.0** (<https://creativecommons.org/licenses/by/4.0/>). 이 폴더의 데이터를 다시 쓸 때는 이 출처 표기를 유지한다.
  - 바꾼 점: 직업계 전문 교과(1,993행)를 뺐다. 필드 이름을 바꿨다. 한 낱말 안에 잘못 들어간 띄어쓰기 37곳을 고쳤다(목록: `packages/curriculum/scripts/spacing-fixes.json`). `keywords`와 `application_notes`는 옮기지 않았다. 핵심 아이디어 연결(`coreIdeaIds`)을 더했다.
- **핵심 아이디어**: 교육부 고시 제2022-33호 별책 5~22의 내용 체계표에서 옮긴 문장이다(처음에는 claude-teacher 키트의 `shared/curriculum/core-ideas/`를 거쳐 왔다). 이제는 `2022/core-ideas.json`이 원천이다.
- 이 저장소의 코드는 MIT, 이 폴더의 데이터는 위 출처 조건을 따른다.

### 알아 둘 점

- 성취기준 문장은 데이터 제작처의 자동 대조만 거쳤다. 사람이 전수 확인한 것이 아니므로 모든 항목이 `reviewed: false`다. 학교 제출 문서에 그대로 옮길 때는 고시 원문과 대조하기를 권한다.
- 초1~2 '즐거운 생활'은 국가교육위원회 고시 제2026-1호로 새 문장이 정해졌지만 2028. 3. 1.부터 적용된다. 이 데이터는 지금 적용되는 문장이다.
- 핵심 아이디어가 이후 고시로 바뀌었는지는 대조하지 못했다.
- 2015 개정 교육과정, 성취수준, 내용 요소, 교수·학습 및 평가(성취기준 적용 시 고려 사항)는 아직 없다.

## 형식 (schemaVersion 1)

모음 파일(`subjects`, `standards`, `core-ideas`)은 `{ schemaVersion, frameworkId, kind, count, items: [...] }` 꼴이고, 항목 하나가 한 줄이다.

### 성취기준 (`standards.json`)

| 필드 | 뜻 | 예 |
|---|---|---|
| `id` | 고유 식별자. 보통 코드와 같다. 한 코드가 두 과목에 쓰이면 `코드\|과목` | `[9과01-01]`, `[12심독01-01]\|심화 독일어` |
| `type` | 항목 종류 | `standard` |
| `code` | 고시의 성취기준 코드 (대괄호 포함) | `[9과01-01]` |
| `statement` | 성취기준 문장 (고시 원문) | |
| `explanation` | 성취기준 해설 (고시 원문). 없으면 `null` (2,666개에 있음) | |
| `schoolLevel` | 학교급 | `elementary`, `middle`, `high` |
| `gradeGroup` | 학년(군) | `초1-2`, `초3-4`, `초5-6`, `중1-3`, `고공통`, `고선택` |
| `subjectGroup` | 교과(군) | `과학` |
| `subject` | 과목 | `과학` |
| `subjectId` | `subjects.json`의 id | `middle:과학:과학` |
| `category` | 과목 구분 | `공통`, `선택`, `일반선택`, `진로선택`, `융합선택` |
| `area` | 고시문의 성취기준 묶음 제목(영역). 없으면 `null` | `과학과 인류의 지속가능한 삶` |
| `curriculumVersion` | 교육과정 판 | `2022` |
| `coreIdeaIds` | 이어진 핵심 아이디어 id (아래 '기계적으로 이은 연결') | `["ci:science:012"]` |
| `source` | 원문이 실린 책과 문서 | `{ "book": "별책9", "document": "[별책9] 과학과 교육과정" }` |
| `origin` | `official`(고시 원문) 또는 `interpretation`(풀이·추론) | `official` |
| `reviewed` | 사람이 고시 원문과 대조했는지 | `false` |

고시 번호, 데이터 출처, 라이선스는 항목마다 되풀이하지 않고 `framework.json`의 `notices`, `sources`, `citation`에 한 번 적는다.

### 과목 (`subjects.json`)

`id`(`학교급:교과(군):과목`), `type`, `name`, `schoolLevel`, `subjectGroup`, `gradeGroups[]`, `categories[]`, `standardCount`, `areas[]`(`name`, `standardCount`), `curriculumVersion`, `source`, `origin`, `reviewed`.

### 핵심 아이디어 (`core-ideas.json`)

`id`(`ci:<교과 파일>:<순번>`), `type`, `statement`(고시 원문), `subjectTitle`(원문 문서의 과목 제목, 예: `수학 (공통 교육과정)`), `domain`(내용 영역, 과목 전체면 `null`), `subjectIds[]`, `curriculumVersion`, `source`(`book`, `page`, `file`), `origin`, `reviewed`.

### 원문과 풀이를 가르는 법

- 문장 자체(`statement`, `explanation`)는 모두 `origin: "official"`이다.
- **기계적으로 이은 연결**은 고시에 적힌 것이 아니므로 `framework.json`의 `derivedLinks`에 `origin: "interpretation"`, `reviewed: false`로 밝혀 둔다.
  - `coreIdea.subjectIds`: 핵심 아이디어 문서의 과목 제목과 과목 이름을 맞춘 것. 1,133개 중 1,123개가 이어졌고, 과목 255개에 핵심 아이디어가 있다. `생물의 유전`(데이터의 과목 이름은 `유전`)과 `생활 외국어 (중학교)`(여덟 과목이 함께 쓰는 체계)는 짐작으로 잇지 않고 비워 두었다.
  - `standard.coreIdeaIds`: 같은 과목에서 성취기준의 영역 이름과 핵심 아이디어의 영역 이름이 같을 때만 이은 것. 4,451개 중 2,138개. 나머지는 과목 단위로만 이어진다(과학처럼 성취기준 묶음이 내용 영역보다 작은 교과가 있다).
- 앞으로 사람이나 AI가 쓴 풀이(성취수준 초안, 수업 연결 등)를 더할 때는 항목마다 `origin: "interpretation"`을 달고, 사람이 확인한 것만 `reviewed: true`로 바꾼다.

### 코드가 겹치는 과목

코드 11개가 두 과목에 함께 나온다. `[12심독01-01]`~`[12심독02-04]` 8개는 「심화 영어 독해와 작문」과 「심화 독일어」, `[12스문01-01]`~`[12스문01-03]` 3개는 「스포츠 문화」와 「스페인어권 문화」에 있고 문장은 과목마다 다르다. 지우거나 합치지 않고 22행을 모두 두었다. 이 22행만 `id`가 `코드|과목`이고, 엔진은 코드로 물으면 둘 다 돌려준다. 목록은 `framework.json`의 `duplicatedCodes`에 있다.

## CASE와의 대응

[1EdTech CASE](https://www.imsglobal.org/activity/case)(Competencies and Academic Standards Exchange)로 내보낼 수 있게 짝을 맞춰 두었다. CASE 파일 자체는 아직 만들지 않는다.

| 이 형식 | CASE |
|---|---|
| `framework.json` | CFDocument (`title`, `notices` → officialSourceURL·notes, `sources[].license` → licenseURI) |
| 성취기준, 과목, 핵심 아이디어 항목 | CFItem (`type` → CFItemType) |
| `code` | humanCodingScheme |
| `statement` | fullStatement |
| `explanation` | notes |
| `gradeGroup` (`framework.gradeGroups[].grades`) | educationLevel |
| `subjectId`, `area` (과목 → 영역 → 성취기준) | CFAssociation `isChildOf` |
| `coreIdeaIds`, `subjectIds` | CFAssociation `isRelatedTo` |
| `id` | identifier (내보낼 때 id에서 UUID를 만든다) |

정렬 사슬(핵심역량 → 교과 역량 → 핵심 아이디어 → 성취기준 → 성취수준 → 수업 → 평가 → 기록)은 같은 방식으로 넓힌다. 새 항목 종류(`type`)와 그 파일을 더하고, 항목 사이는 id 배열로 잇고, 연결이 원문에 있는지 풀이인지를 `origin`으로 밝힌다.

## 원천과 생성물

- **이 폴더의 JSON이 교육과정 데이터의 유일한 원천이다.** 교육과정 MCP(`teachwright-mcp`)는 이 JSON을 읽고(`packages/curriculum`의 `copy-data`가 패키지 안으로 복사한다), 스킬이 읽는 `shared/curriculum/2022/**/*.md`, `2022/INDEX.md`, `core-ideas/*.md`는 `tools/import_curriculum.py`가 이 JSON에서 만든 생성물이다.
- `2022/markdown/core-ideas-headers.json`은 핵심 아이디어 md 파일마다 맨 위에 붙는 설명 줄이다(데이터 항목이 아니라 패키지에는 싣지 않는다).
- 고치는 법: JSON을 고친 뒤 `python tools/import_curriculum.py`로 md를 다시 만든다. `tools/test_import_curriculum.py`가 JSON에서 만든 md와 저장소의 md를 바이트까지 대조하므로, 한쪽만 고치면 시험이 실패한다.
- 원 데이터(greatsong/k-curriculum-2022)의 새 판을 받아 성취기준을 다시 만들 때는 아래 "다시 만드는 법"을 쓴 뒤 md도 다시 만든다.

## 다시 만드는 법

```bash
# 1. 원 데이터(v3.0.1)를 받는다
curl -L -o standards.json https://raw.githubusercontent.com/greatsong/k-curriculum-2022/v3.0.1/data/standards.json

# 2. 변환한다 (핵심 아이디어는 저장된 2022/core-ideas.json 을 원천으로 읽고, 과목 연결 subjectIds 만 다시 계산한다)
node packages/curriculum/scripts/build-kr-data.mjs --standards standards.json

# 저장된 데이터와 같은지만 볼 때
node packages/curriculum/scripts/build-kr-data.mjs --standards standards.json --check

# 3. 스킬이 읽는 md 를 다시 만든다
python tools/import_curriculum.py
```

이 저장소만 있으면 된다(예전에 쓰던 claude-teacher 폴더는 필요 없다). `--kit <shared/curriculum 폴더>`를 주면 그 폴더의 `2022/**/*.md`와 변환 결과를 글자 단위로 더 대조한다(선택). `--core-ideas <파일>`로 다른 핵심 아이디어 파일을 줄 수 있다.

스크립트는 다음을 검사하고 하나라도 어긋나면 파일을 쓰지 않는다.

- 원 파일의 sha256이 v3.0.1과 같은지
- 성취기준 4,451행, 서로 다른 코드 4,440개, 과목 264개, 핵심 아이디어 1,133개인지
- 코드 앞자리와 학년(군), 학교급이 서로 맞는지
- (`--kit`을 줬을 때) 그 폴더의 `2022/**/*.md` 66개 파일과 (과목, 코드)마다 문장, 해설, 영역이 글자까지 같은지
- 띄어쓰기 수정 규칙 37개가 모두 쓰였는지

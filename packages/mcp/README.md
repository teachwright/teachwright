# teachwright-mcp

교육과정(성취기준, 핵심 아이디어)을 AI 에이전트에게 근거와 함께 내주는 MCP 서버다. 표준 입출력(stdio)으로 통신하고, 첫 데이터는 한국 2022 개정 교육과정(초·중·고 성취기준 5,167행, 과목 327개, 핵심 아이디어 1,133개)이다.

- 읽기만 한다. 파일을 쓰거나 인터넷에 접속하지 않는다. 데이터는 패키지에 들어 있다.
- 모든 답에 출처(`source`: 고시 번호, 데이터 출처, 라이선스)가 붙는다.
- 초등학교·중학교·고등학교 성취수준(한국교육과정평가원)도 함께 실려 있어 `get_achievement_levels`로 볼 수 있다. 이 데이터는 교육과정 데이터(CC BY 4.0)와 출처가 달라, 답마다 따로 출처를 붙인다.
- 데이터에 없는 것은 없다고 답한다. 에이전트가 성취기준을 지어내지 않게 하기 위해서다.

## 도구

조회 도구 다섯 개, 단원 맥락(`get_unit_context`), 교과진도평가계획 맥락(`get_course_plan_context`), 정렬 점검(`check_alignment`), 문서 점검(`check_document`) 도구, 성취수준 데이터가 실렸을 때만 나오는 `get_achievement_levels`·`find_level_evidence`, 선수학습 그래프가 실렸을 때만 나오는 `find_prerequisites`가 있다 (모두 열두 개).

| 도구 | 하는 일 | 입력 |
|---|---|---|
| `search_curriculum` | 낱말로 성취기준 찾기 (점수순) | `query`(필수), `school_level`, `grade_group`, `subject`, `subject_group`, `category`, `include_explanation`, `limit`(1~50, 기본 10), `offset` |
| `get_standard` | 코드로 성취기준 문장·해설·핵심 아이디어, 성취수준(있을 때) 가져오기 | `code`(필수, 대괄호 없어도 됨), `include_core_ideas`, `include_achievement_levels` |
| `list_subjects` | 과목 목록 (입력이 없으면 학교급별 교과 요약) | `school_level`, `subject_group`, `category`, `grade_group` |
| `get_subject` | 과목 하나의 성취기준을 영역별로 | `subject`(이름) 또는 `subject_id` 중 하나, `school_level`, `area`, `include_explanation` |
| `get_core_ideas` | 과목의 핵심 아이디어를 영역별로 | `subject`(이름) 또는 `subject_id` 중 하나, `school_level`, `domain` |
| `get_unit_context` | 단원 설계 맥락을 한 번에: 과목, 영역, 성취기준(원문·해설), 이어진 핵심 아이디어, 성취수준 개요(있는지와 개수) | `subject` 또는 `subject_id` 또는 `codes`(최대 10개) 중 하나, `school_level`, `area`(없으면 영역 목록만), `include_explanation`(기본 켬) |
| `get_course_plan_context` | 교과진도평가계획에 쓸 과목 전체 맥락을 한 번에: 영역별 성취기준, 핵심 아이디어, 영역별 '성취기준 적용 시 고려 사항', 교수⋅학습의 방향·방법, 평가의 방향·방법(고시 원문 그대로), 성취수준 개요 | `subject` 또는 `subject_id` 중 하나, `school_level`, `sections`(`standards`·`considerations`·`teaching`·`assessment`·`levels` 중 골라서, 없으면 전부), `include_explanation`(기본 끔) |
| `check_alignment` | 교사가 쓴 글(지도안, 문항, 루브릭, 세특 초안)과 성취기준의 정렬을 규칙으로 점검해 **참고용 신호**를 준다 | `text`(필수, 최대 20,000자, 학생 이름은 가명으로), `codes`(최대 10개, 없으면 글 안의 코드를 찾음), `kind`(`lesson`·`items`·`rubric`·`record`·`other`) |
| `get_achievement_levels` | 성취기준별 성취수준(A~E, 초등학교와 일부 과목 A~C)의 수준별 진술문, 요청하면 영역별 성취수준. **2022 개정 초·중·고** 모든 과목 (원 자료에 없는 성취기준 몇 개는 없음) | `code`(하나) 또는 `codes`(최대 10개), 또는 `subject`·`subject_id`와 `school_level`·`grade_group`·`area`, `include_area_levels` |
| `check_document` | 교사가 쓴 문서(평가계획서, 지도안, 세특 초안 등)의 성취기준 코드와 문장을 2022 개정 데이터에 견주어 점검한다: 없는 코드, 원문과 다른 문장, 과목·학교급 섞임, 중복, 빠진 성취기준. 모두 줄 번호와 함께 | `text`(필수, 최대 60,000자, 학생 이름은 가명으로), `subject`, `school_level`, `coverage`(켜면 `subject` 의 빠진 성취기준) |
| `find_prerequisites` | 성취기준 하나의 선수·후속 성취기준을 학년(군) 순서로 찾는다. 결과마다 근거(공유 핵심어·영역·핵심 아이디어, 근거가 나온 곳 `note`), `method`(`auto`·`needs_review`·`reviewed`), 고시 출처가 붙는다. 빈 곳을 채우려고 더한 연결에는 `rule`(`explanation` 해설 낱말·`core_idea` 핵심 아이디어 낱말·`unit` 영역 낱말·`sequence` 같은 학년(군) 안 코드 순서)이 붙고 모두 `needs_review` 다. 결과마다 `relation` 이 있다: `prerequisite`(같은 교과(군) 안), `cross_subject`(과목 사이: 다른 교과(군)의 선수 개념이 이 성취기준의 문장·해설에 쓰임. 수학 그래프 → 과학 운동 그래프, 과학 속력 → 수학 정비례. 모두 `needs_review`). 규칙으로 만든 참고용 연결이고 사람 검수 전이다. **지금은 수학·과학·국어·영어·사회** | `code`(필수), `direction`(`prerequisites`·`successors`·`both`, 기본 선수), `depth`(1~3, 기본 1), `include_needs_review`(기본 켬), `include_cross_subject`(기본 켬) |
| `find_level_evidence` | 학생 활동 기록에서 성취기준 하나의 성취수준(A~E)마다 맞는 표현·근거 문장·점수와 가장 가까운 수준 후보를 보인다. **등급을 정하지 않는다.** 2022 개정 초·중·고 | `code`(필수), `evidence`(필수, 최대 5,000자, 학생 이름은 가명으로), `subject` |

과목 이름이 여러 과목과 맞으면(예: `통합사회` → 통합사회1, 통합사회2) 오류를 내지 않고 후보 과목의 요약(id, 이름, 학교급, 학년군, 구분, 성취기준 수, 영역 목록)을 준다. 그중 하나의 id를 `subject_id`에 넣어 다시 부른다.

`school_level`은 `초등학교`, `중학교`, `고등학교`(또는 `elementary`, `middle`, `high`), `grade_group`은 `초등학교 1~2학년`, `초등학교 3~4학년`, `초등학교 5~6학년`, `중학교 1~3학년`, `고등학교 공통 과목`, `고등학교 선택 과목`, `category`는 `공통`, `선택`, `일반선택`, `진로선택`, `융합선택`이다.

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
      "schoolLevel": "중학교", "gradeGroup": "중학교 1~3학년", "subject": "과학", "category": "공통",
      "area": "식물과 에너지", "origin": "official", "reviewed": false,
      "sourceDocument": "[별책9] 과학과 교육과정"
    }
  ],
  "source": {
    "curriculum": "2022 개정 교육과정",
    "notices": ["교육부 고시 제2022-33호", "국가교육위원회 고시 제2024-3호"],
    "dataSource": "Teachwright Curriculum Atlas (교육부 고시 원문 기반)",
    "license": "CC BY 4.0"
  }
}
```

### 단원 맥락 (`get_unit_context`)

- `area` 없이 부르면 영역 목록(`mode: "areas"`)만 준다. 영역 이름(일부도 됨)을 `area`에 넣어 다시 부르면 그 영역의 성취기준(코드·고시 원문·해설), 이어진 핵심 아이디어, 성취수준 개요를 준다(`mode: "unit"`). `codes`를 주면 그 성취기준만 주고, `codes`만 줘도 과목을 찾아 준다.
- 핵심 아이디어 연결은 `get_standard`와 같다: `link`가 `area`(영역 이름이 같아 이음), `subject`(과목 전체의 핵심 아이디어), `none`(연결 데이터 없음. 오류가 아님)이고 `linkOrigin: "interpretation"`이다.
- 성취수준은 진술문을 싣지 않는다. 성취기준마다 `achievementLevels: { levelScale, levelCount }`(없으면 `null`)와 전체 개요(`standardsWithLevels`, `areaLevelCount`, `howToGet`)만 준다. 본문은 `get_achievement_levels`로 본다. 성취수준 데이터가 없는 서버(원격)에서는 `available: false`와 "지어내지 마세요"로 답한다.
- 답(실제로 내보내는 글자 수: 출처 포함, 들여쓴 JSON)이 40,000자를 넘으면 내용 대신 `tooLarge: true`와 영역 목록을 주고 `area`·`codes`로 나누거나 `include_explanation`을 끄라고 안내한다. 지금 데이터에서는 한 과목의 여러 영역을 한꺼번에 받아도 약 31,000자가 가장 크다.

```json
{ "name": "get_unit_context", "arguments": { "subject": "한국사1", "area": "근대 이전 한국사의 이해" } }
```

### 교과진도평가계획 맥락 (`get_course_plan_context`)

학기·학년 단위 계획(교과진도평가계획)에 필요한 과목 전체 맥락을 준다. `get_unit_context`가 영역 하나를 깊게 준다면, 이 도구는 과목 전체와 고시문의 '교수⋅학습 및 평가'를 준다.

| 답의 열쇠 | 내용 | `sections` 값 |
|---|---|---|
| `subject` | 과목 정보 (id, 학교급, 학년군, 구분, 성취기준 수) | 늘 |
| `standards`, `coreIdeas` | 영역별 성취기준(코드·고시 원문, `include_explanation`을 켜면 해설), 과목의 핵심 아이디어 | `standards` |
| `considerations` | 영역별 '성취기준 적용 시 고려 사항': `number`, `area`, `firstCode`, `lastCode`, `paragraphs`(원문 줄) | `considerations` |
| `teaching` | '가. 교수⋅학습': `heading`, `sections[]`(`kind`: `direction` 방향 / `method` 방법, `heading`: 원문 소제목, `paragraphs`) | `teaching` |
| `assessment` | '나. 평가'. 꼴은 `teaching`과 같다 | `assessment` |
| `achievementLevels` | 성취수준 개요 (있는지와 개수, 보는 법). 진술문은 `get_achievement_levels`로 본다 | `levels` |
| `teachingAssessmentSource` | 고려 사항·교수⋅학습·평가의 출처: 고시 번호, 별책, 원문 과목 제목, 과목을 이은 근거(`subjectLink`) | 위 셋 중 하나라도 받을 때 |
| `source` | 고시 번호, 데이터 출처 | 늘 |

- 고려 사항과 교수⋅학습·평가는 교육부 고시 제2022-33호 별책 5~22의 원문 줄을 **고치지 않고** 싣는다(`data/kr/2022/teaching-assessment.json`, `origin: official`, `reviewed: false`). 표는 `[표 n]` 줄과 칸을 ` | `로 나눈 줄이고 그림은 없다.
- 원문 과목 하나가 여러 과목에 걸치면(초·중학교 공통 교육과정, 한국사1·한국사2) 영역 제목의 성취기준 코드로 **그 과목 영역만** 싣고 `notice`에 몇 곳 가운데 몇 곳인지 적는다. 교수⋅학습·평가의 방향과 방법은 원문 과목 전체에 공통이다. 과목과의 연결은 제목과 코드로 이은 것이다(해석).
- 이름이 여러 과목과 맞으면 다른 도구처럼 후보를 준다. 고려 사항이 없는 과목(세계 문화와 영어)이나 교수⋅학습 및 평가 데이터가 없는 엔진에서는 그 부분에 `available: false`와 "지어내지 말라"는 안내를 준다. 이 도구는 데이터가 없어도 `tools/list`에 나온다(성취기준과 성취수준 개요는 준다).
- 답(실제로 내보내는 글자 수: 출처 포함, 들여쓴 JSON)이 40,000자를 넘으면 내용 대신 `tooLarge: true`와 부분별 글자 수(`sectionChars`)를 주고 `sections`로 나눠 부르라고 안내한다. 264과목 가운데 전부를 한 번에 못 받는 과목은 7개(초등 국어·수학·과학, 중학교 국어·사회·과학, 공통국어1·2)이고, 어느 과목이든 부분 하나씩은 해설을 켜도 상한 안에 든다(시험이 확인한다).

```json
{ "name": "get_course_plan_context", "arguments": { "subject": "한국사1" } }
{ "name": "get_course_plan_context", "arguments": { "subject": "과학", "school_level": "중학교", "sections": ["considerations", "teaching", "assessment"] } }
```

### 정렬 점검 (`check_alignment`)

정렬 사슬(핵심 아이디어 → 성취기준 → 성취수준 → 수업 활동 → 평가 문항 → 기록) 가운데 **문서 하나와 성취기준 사이**가 끊긴 곳을 규칙으로 찾는다. LLM을 쓰지 않아 같은 입력에는 늘 같은 결과가 나온다. 결과는 참고용 신호이고 판단은 교사가 한다(답의 `notice`·`limits`에 적힌다). 받은 글은 저장하지 않는다. 학생 이름 등 개인정보는 넣지 말고 가명으로 바꿔 보낸다.

| 점검 | 내용 | 신호 (`type`) |
|---|---|---|
| 코드 | 코드가 데이터에 있는지, 한 문서의 코드들이 학교급·과목이 섞였는지, 두 과목에 쓰이는 코드인지 | `unknownCode`, `mixedSchoolLevels`, `mixedSubjects`, `ambiguousCode` |
| 코드 차이 | 글에 적힌 코드와 `codes`의 차이. 대괄호로 싼 것은 없는 코드도 잡고, 대괄호가 없으면 실제 있는 코드만 잡는다 | `codeInTextNotRequested`, `requestedCodeNotInText`(알림) |
| 내용 겹침 | 성취기준 문장(과 해설)의 핵심 낱말이 글에 나오는 비율과 나온 낱말·빠진 낱말. 문장 쪽 비율이 0.5 미만이면 신호 | `contentNotVisible` |
| 인지 수준 동사 | 성취기준 끝 동사와 글의 활동·문항 동사를 낮음·중간·높음 묶음으로 견준다. 글의 가장 높은 묶음이 성취기준보다 낮을 때만 신호. 끝 동사가 표에 없거나 글에 동사가 없으면 비교하지 않는다(알림) | `verbLevelLower`, `verbNotInTable`·`noDocumentVerbs`(알림) |
| 사슬 위쪽 | 영역과 이어진 핵심 아이디어. 없으면 "연결 데이터 없음"(오류 아님) | `noCoreIdeaLink`(알림) |
| 성취수준 | 성취수준 데이터가 있고 `kind`가 `rubric`일 때만: 루브릭에 수준 구분(A~E, 상·중·하, 우수·보통·미흡, 점수)이 보이는지, 성취수준 진술문의 핵심 낱말이 나오는지. 데이터가 없는 서버(원격)에서는 건너뛰고 `achievementLevelsCheck.available: false`로 밝힌다 | `rubricNoLevels`, `rubricLevelsNotVisible` |

- 답: `summary`(점검한 성취기준 수, 확인할 신호 수 `signalCount`, 알림 수 `infoCount`, 신호 종류별 개수), `codes`, `documentSignals`, `documentVerbs`, `standards`(성취기준별 `content`·`verbs`·`upstream`·`achievementLevels`·`signals`), `coreIdeas`, `achievementLevelsCheck`, `suggestions`(고칠 점), `verbTable`, `method`, `limits`, `source`.
- 성취기준 문장이나 해설을 글에 그대로 옮겨 적은 부분은 빼고 본다 (낱말 겹침과 동사 모두). 마침표·줄바꿈·띄어쓰기가 달라도 뺀다. 옮겨 적기만 하고 활동·문항에서 다루지 않은 경우를 가리려는 것이다.
- 크기: 글에서 찾는 코드는 30개까지(넘으면 `codes.textScanStopped: true`), 코드 목록(`codes.foundInText`, `codes.inTextNotRequested`)은 20개까지 싣고 전체 개수는 `foundInTextCount`·`inTextNotRequestedCount`로 준다. 답이 40,000자를 넘으면(두 과목에 쓰이는 코드가 여럿일 때) 내용 대신 `tooLarge: true`와 `summary`를 주고 `codes`를 나눠 부르라고 안내한다.
- **동사 묶음 표는 해석이다** (`verbTable.origin: "interpretation"`, 성취기준별 `verbs.origin`도 같다). 고시가 정한 분류가 아니라 블룸 신교육목표분류를 참고해 Teachwright가 묶었다. 정의적·실기 동사(참여한다, 실천한다, 기른다 등)는 표에 넣지 않아 비교하지 않는다. 성취기준 4,451개 가운데 끝 동사가 표에 있는 것은 약 3,200개다.

| 묶음 | 동사 |
|---|---|
| 낮음 (기억·이해) | 이해·파악·설명·인식·제시·확인·요약·묘사·구별·식별·정리·기술·서술·나열·기억·암기·답하다, 알다, 말하다, 쓰다, 읽다, 고르다, 찾다, 채우다, 나타내다 |
| 중간 (적용·분석) | 탐구·탐색·분석·비교·적용·활용·추론·해석·해결·조사·분류·예측·계산·관찰·측정·실험·수행·토론·토의·표현·작성·사용·발표·도출·발견·구분하다, 구하다, 풀다 |
| 높음 (평가·창안) | 평가·설계·제안·비평·비판·판단·성찰·논증·정당화·창작·제작·구성·구상·계획·기획·개발·고안·모색·증명·수립·개선·종합하다, 만들다 |

- 핵심 낱말은 형태소 분석기 없이 규칙으로 뽑는다(어절을 나누고 조사·어미를 떼고 흔한 말을 뺀 두 글자 이상 낱말). 같은 뜻의 다른 표현은 "빠진 낱말"로 나올 수 있고, 낱말이 어색하게 잘려 보일 수 있다.
- 문서끼리의 정렬(지도안 ↔ 문항 ↔ 기록)은 보지 않는다. 문서 전체의 동사를 한꺼번에 보므로 어느 문항이 어느 성취기준을 겨냥하는지도 가르지 못한다.

입력 예와 답 (줄임):

```json
{ "name": "check_alignment", "arguments": { "kind": "items", "text": "[10한사1-02-03] 문항\n1. 고려 시대 향리가 속한 신분을 쓰시오.\n2. 조선 시대 사회 구조와 신분제에 대한 설명으로 옳은 것을 고르시오." } }
```

```json
{
  "kind": "items",
  "notice": "규칙으로 찾은 참고용 신호입니다 (LLM 이나 사람이 판단한 것이 아님). ... 판단은 교사가 합니다.",
  "summary": { "standardsChecked": 1, "unknownCodes": 0, "signalCount": 1, "infoCount": 0, "signalTypes": { "verbLevelLower": 1 } },
  "codes": { "usedFrom": "text", "used": ["[10한사1-02-03]"], "foundInText": ["[10한사1-02-03]"], "foundInTextCount": 1 },
  "documentVerbs": { "found": [{ "verb": "쓰다", "level": "low", "count": 1 }, { "verb": "고르다", "level": "low", "count": 1 }], "highestLevel": "low" },
  "standards": [{
    "code": "[10한사1-02-03]", "status": "found",
    "content": { "statement": { "total": 4, "matchedCount": 3, "ratio": 0.75, "matched": ["사회", "구조", "신분제"], "missing": ["근대"] } },
    "verbs": { "ending": "분석한다", "final": { "verb": "분석하다", "level": "mid", "levelLabel": "중간" }, "comparison": "documentLower", "origin": "interpretation" },
    "upstream": { "area": "근대 이전 한국사의 탐구", "coreIdeaLink": "subject", "linkOrigin": "interpretation" },
    "signals": [{ "type": "verbLevelLower", "severity": "check", "message": "성취기준의 끝 동사는 '분석한다'(중간 묶음)인데, 글에서 찾은 활동·문항 동사는 낮음 묶음까지입니다 (쓰다, 고르다). 낱말만 본 것이라 실제 과제가 요구하는 사고 수준은 다를 수 있습니다. 동사 묶음 표는 해석입니다." }]
  }],
  "suggestions": ["성취기준의 끝 동사 수준에 맞는 활동이나 문항(...)이 있는지 확인하고, 있다면 그 동사가 글에 드러나게 적습니다."]
}
```

### 문서 점검 (`check_document`)

평가계획서·지도안·세특 초안처럼 성취기준 코드가 적힌 문서를 **다 쓴 뒤** 한 번 넣어 본다. LLM을 쓰지 않아 같은 입력에는 늘 같은 결과가 나온다.

- `unknown_code`(error): 2022 개정에 없는 코드. 앞부분이 같은 코드 중 비슷한 것을 `suggestions`로 주고, 2022 에 없는 과목 약칭이면 "2015 개정 코드일 수 있습니다"라고 덧붙인다.
- `statement_changed`(warn): 코드 옆 문장(같은 줄, 없으면 다음 줄. 한 줄에 코드가 여럿이거나 표(`|`)여도 코드마다 짝짓는다)이 성취기준 원문과 비슷하지만(글자 2-gram 유사도 0.6 이상) 같지 않을 때 `diff`(같은 말·빠진 말·더한 말)를 준다. 띄어쓰기·마침표·줄바꿈만 다르면 알리지 않는다.
- `statement_mismatch`(warn): 같은 코드인데 문장이 전혀 다를 때(유사도 0.3 미만, 15자 이상). 다른 개정판 문장이거나 다른 성취기준 문장일 수 있다.
- `subject_mismatch`·`school_level_mismatch`(warn): `subject`·`school_level` 을 준 경우 다른 과목·학교급 코드.
- `duplicate_code`(info): 같은 코드가 여러 번 나올 때의 줄 번호 목록.
- `coverage: true` 이고 `subject` 가 한 과목으로 정해지면 그 과목의 성취기준 중 문서에 없는 것을 영역별로 준다.
- 두 과목이 같은 코드를 쓰면(예: 심화 영어 독해와 작문, 심화 독일어) 없는 코드로 알리지 않고, `subject` 를 주면 그 과목 문장과 견준다.
- 답(실제로 내보내는 글자 수)이 40,000자를 넘으면 `tooLarge: true`, `summary`, 앞쪽 `findings` 일부만 주고 문서를 나눠 부르라고 안내한다. 받은 글은 저장하지 않는다. `notice`: "표시된 곳이 반드시 틀린 것은 아니며, 고칠지는 교사가 정합니다."

```json
{ "name": "check_document", "arguments": { "text": "[9과12-01] 광합성 과정을 이해하고, 광합성에 영향을 주는 요인을 조사하는 실험을 설계할 수 있다.\n[9과99-01]", "subject": "과학", "school_level": "중학교", "coverage": true } }
```

### 성취수준 근거 찾기 (`find_level_evidence`)

성취수준 문장은 대개 같은 뼈대에 꾸밈말·끝 동사만 다르다. 그래서 수준마다 **바로 아래 수준에 없는 낱말·동사**(`distinctive`)를 뽑아 학생 기록과 맞춰 본다. 수준마다 맞은 표현(`matched`), 근거가 된 기록 문장(`evidence`, 최대 3개), 점수(`score`, 맞은 수 / max(`distinctive` 수, 3) — 표현이 1~2개뿐인 수준이 쉽게 만점이 되지 않게 한 신뢰 가중이며, 그 수준 문장에만 있는 표현이 맞으면 하나마다 0.34를 더한다)를 주고, 가장 가까운 수준 후보 1~2개(`closest`)를 낸다. 후보 순위는 맞은 비율로 매기고, 위 수준에만 있는 표현이 기록에 있으면 그 위 수준을 맨 위로 올린다. 수준을 가르는 표현이 모두 맞으면 아래 수준은 후보로 내지 않으며(동점이면 더 높은 수준), 맞은 비율이 0.34 미만이거나 성취기준의 핵심 낱말이 기록에 없으면 `insufficient: true`("근거 부족")와 빈 `closest` 로 답한다. 성취수준이 없는 성취기준(초·중학교 등)은 오류가 아니라 `status: "no_levels"` 로 답한다. 어려워함·못함·부족함·미흡 같은 부정 서술 문장은 근거에서 빼고 `notice` 앞에 "부정 서술은 수준 판단 근거로 쓰기 어렵습니다"를 붙인다. 등급을 정하지 않으며 `notice` 는 "성취수준 판정은 교사가 합니다"다. 성취수준 묶음이 있을 때만 `tools/list` 에 나온다.

```json
{ "name": "find_level_evidence", "arguments": { "code": "[10한사1-01-01]", "evidence": "고대 국가의 형성과 성장 과정을 역사적 맥락에서 종합적으로 파악하여 발표함." } }
```

### 성취수준 (`get_achievement_levels`)

- 데이터: `data/kr/2022/achievement-levels/` (성취기준별 5,161개, 영역별 927개: 초등 611·131, 중학교 711·149, 고등 3,839·647). 한국교육과정평가원 자료를 옮긴 것이다. 그래서 코드·교육과정 데이터와 따로 묶고, 답마다 `achievementLevelsSource`(원 자료 이름·주소, 출처 표시 문구, `reviewed`)를 붙인다. 성취수준을 보여 줄 때 이 출처를 함께 밝힌다.
- 2022 개정 초등학교(1~2·3~4·5~6학년군)·중학교·고등학교 공통·선택과목(외국어·국제 계열 포함)이 있다. 원 자료에 없는 성취기준(예: `[9생독05-04]`, `[12심리02-04]`) 코드는 `status: "noData"`와 "이 코드의 성취수준 데이터가 없습니다"로 답한다(지어내지 않게). 데이터에 없는 코드는 `status: "unknownCode"`(비슷한 코드는 `similarCodes`). 원 자료에 성취기준별 성취수준이 없어도 `include_area_levels` 면 그 영역의 영역별 성취수준은 준다.
- 외국어·국제 계열 코드는 성취수준 자료의 꼴(`[12독회Ⅰ01-01]`)이나 하이픈을 넣은 꼴(`[12심영Ⅰ-01-01]`)로 물어도 찾고, 결과에 물은 꼴을 `requestedCode` 로 적는다. 2022 개정 영어Ⅰ·미적분Ⅰ 등의 하이픈 없는 꼴(`[12영Ⅰ01-01]`, 2015 개정 영어Ⅰ 코드와 같은 꼴)은 잇지 않고 `similarCodes` 첫째로 2022 개정 코드를 준다.
- 결과마다 `schoolLevel`(초등학교·중학교·고등학교), `gradeGroup`(학년군), `levelScale`(초등은 `ABC`)을 준다.
- 과목 이름이 여러 과목과 맞으면(예: 과학) 성취수준이 있는 과목만 후보로 준다. `school_level`로 학교급을 고르면 바로 그 과목을 준다. `grade_group`(예: `초등학교 3~4학년`)을 주면 학교급은 그 학년군의 것이 되고, 결과는 그 학년군 성취기준만이다(`gradeGroupFilter`). 둘이 어긋나면 오류다. 코드로 찾을 때는 이 둘을 쓰지 않는다(코드에 학교급이 들어 있음). 답(실제로 내보내는 글자 수: 출처 포함, 들여쓴 JSON)이 40,000자를 넘으면 내용 대신 `tooLarge: true`와 영역 목록(`areas`), 학년군이 여럿인 과목은 `gradeGroups`를 주고 `area`로 나눠 부르라고 안내한다. 영역으로 나눠도 크면(초등 수학 '도형과 측정') `area`와 `grade_group`을 함께 주라고 안내한다. 안내대로 부르면 모든 과목의 모든 성취기준을 받는다(`tests/achievement-coverage.test.ts`).
- `get_standard`는 그 코드의 성취수준이 있으면 `achievementLevels`에 수준 체계와 수준별 진술문(`levelScale`, `levels`, `sourceId`, `reviewed`)을 함께 주고, 답 맨 위에 `achievementLevelsSource`를 붙인다. `include_achievement_levels: false`면 전처럼 한 줄 안내만 준다. 영역별 성취수준은 `get_achievement_levels`로 본다.
- 성취수준은 `@teachwright/curriculum` 패키지 안에 실려 기본으로 켜진다. 빼고 띄우려면 `--no-achievement-levels`. 데이터가 없으면(빼거나, `curriculumFromData`에 `achievementLevels`를 주지 않으면) 이 도구와 `find_level_evidence`는 `tools/list`에 나오지 않고 나머지 아홉 도구는 그대로 돈다 (`check_alignment`의 성취수준 점검과 `get_unit_context`의 성취수준 개요는 빠진다). 원격 서버(`packages/mcp-remote`)도 이 데이터를 함께 싣는다.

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
    "conditions": ["다시 쓸 때는 attribution 의 출처를 함께 밝힙니다."],
    "reviewed": false
  }
}
```

잘못된 입력은 `isError: true`와 한국어 글로 답한다 (예: `오류: 'limit' 값은 50 이하여야 합니다. 1~50 사이의 정수로 넣어 주세요 (예: 10).` 뒤에 인자 설명이 붙는다).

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
- 성취기준 데이터: Teachwright Curriculum Atlas (교육부 고시 원문 기반) (CC BY 4.0). 원문은 교육부 고시 제2022-33호와 국가교육위원회 고시 제2024-3호다. 자세한 것은 저장소의 `data/kr/README.md`에 있다.
- 성취수준 데이터: 한국교육과정평가원, 2022 개정 교육과정에 따른 고등학교 공통과목·선택과목 성취수준(2024~2025), 국가교육과정정보센터(NCIC). 쓸 때 출처를 밝힌다. MIT·CC BY 4.0이 적용되지 않는다. 자세한 것은 `data/kr/2022/achievement-levels/README.md`.

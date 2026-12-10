# 문서 점검 · 성취수준 근거 찾기 구현 계획

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 교사 문서를 2022 개정 교육과정에 비춰 점검하는 `check_document`와, 학생 기록에서 성취수준(A~E) 근거를 찾는 `find_level_evidence` MCP 도구를 로컬·원격 모두에 낸다.

**Architecture:** 판정 로직은 `@teachwright/curriculum` 엔진(core 진입점, 파일 시스템 없이 동작)에 두고, `@teachwright/mcp` 는 입력 검사·응답 상한만 맡는 얇은 도구 정의를 둔다(기존 `check_alignment` 와 같은 구조). 원격 Worker 는 성취수준 묶음을 함께 싣는다.

**Tech Stack:** TypeScript(ESM), vitest, Cloudflare Workers(wrangler), Python 시험(tools/), GitHub Actions.

**Spec:** `docs/superpowers/specs/2026-12-10-document-check-and-level-evidence-design.md`

## Global Constraints

- 규칙만 쓴다: LLM·난수·시간 의존 없음. 같은 입력 → 같은 출력.
- 사용자에게 보이는 모든 문구(설명, 오류, notice)는 한국어. 도구 설명 끝에만 영어 한 줄(기존 도구와 같음).
- 도구 응답은 `capResponse` 로 40,000자 상한 (기존 `MAX_*_RESPONSE_CHARS` 와 같은 방식).
- 입력 상한: `check_document.text` 60,000자, `find_level_evidence.evidence` 5,000자.
- 받은 글을 저장·로그하지 않는다. 학생 이름은 가명으로 넣으라고 설명에 쓴다.
- 등급을 단정하지 않는다: notice 에 "판정은 교사가 한다".
- 성취수준 데이터는 원격·npm 모두에 싣는다(사용자 결정). 출처(attribution)는 응답에 그대로 둔다. 이용 조건 경고 문구(비상업·확인 전)는 응답에서 뺀다.
- 기존 `npm test`(curriculum, mcp, mcp-remote), `python -m pytest -q`, `python tools/build.py --check` 가 모두 통과해야 한다.

## Review Focus

1. 성취기준 문장을 **글자 그대로** 옮긴 문서(띄어쓰기·마침표·줄바꿈만 다름) → `statement_changed` 가 나오면 안 된다. (Task 2 시험)
2. 한 줄에 코드가 여러 개(`[9과12-01], [9과12-02]`)이거나 코드 뒤에 문장이 다음 줄에 오는 표 형식 → 각 코드에 맞는 문장을 짝지어야 한다. (Task 2 시험)
3. 두 과목이 같은 코드를 쓰는 경우(예: 심화 영어 독해와 작문 / 심화 독일어) → 없는 코드로 잘못 알리면 안 되고, `subject` 를 주면 그 과목 쪽으로 견준다. (Task 2 시험)
4. 성취수준이 없는 성취기준(초·중학교)으로 `find_level_evidence` 를 부름 → 오류가 아니라 "이 성취기준은 성취수준 데이터가 없음" 답. (Task 4 시험)
5. 아주 짧거나 관련 없는 기록("성실함") → `insufficient: true`, `closest` 비움. (Task 4 시험)

---

### Task 1: 성취수준을 원격·npm 에 싣기

**Files:**
- Modify: `packages/mcp-remote/src/data.ts` (achievement-levels/levels.json 을 `achievementLevels` 로 BUNDLED_PACK 에 추가, 주석 고침)
- Modify: `packages/mcp/src/achievement-tool.ts` (`CONDITIONS` 에서 비상업·확인 전 문구 삭제, 출처 문구만 유지)
- Modify: `.github/workflows/release.yml`, `tools/release_check.py`, `tools/test_release.py`, `CONTRIBUTING.md`, `docs/design.md` (성취수준 차단 `licensed-data` 단계·`allow_achievement_levels` 입력·`ALLOW_ACHIEVEMENT_LEVELS` 제거)
- Modify: mcp-remote 시험(도구 수 8 → 9, `get_achievement_levels` 노출)
- Test: `packages/mcp-remote` vitest, `tools/test_release.py`

**Interfaces:**
- Produces: 원격 `tools/list` 에 `get_achievement_levels` 포함. `curriculum.hasAchievementLevels()` 가 Worker 에서 true.

- [ ] **Step 1:** mcp-remote 시험의 도구 목록 기대값에 `get_achievement_levels` 를 넣고 실행 → FAIL.
- [ ] **Step 2:** data.ts 에 levels.json import 추가.
- [ ] **Step 3:** `npm test -w packages/mcp-remote` PASS, `npm run build -w packages/mcp-remote` 후 `dist` 번들을 gzip 으로 재서 3,000,000 바이트 미만인지 확인. 넘으면 Worker 용 levels.json 에서 쓰지 않는 필드(`sources[].sha256`, `attachment`, `postedDate`)를 빌드 때 빼는 스크립트를 `packages/mcp-remote/scripts/` 에 둔다.
- [ ] **Step 4:** release.yml 의 `비상업 조건 데이터 검사` 단계와 `allow_achievement_levels` 입력 제거, `release_check.py licensed-data` 와 그 시험 제거, 문서의 해당 문단 삭제. `python -m pytest -q tools/test_release.py` PASS.
- [ ] **Step 5:** 커밋 `feat: 성취수준을 원격 서버와 npm 배포에 포함`.

### Task 2: 문서 점검 엔진 `checkDocument`

**Files:**
- Create: `packages/curriculum/src/document-check.ts`
- Create: `packages/curriculum/src/text-diff.ts` (낱말 단위 차이)
- Modify: `packages/curriculum/src/core.ts` (export 추가)
- Test: `packages/curriculum/tests/document-check.test.ts`

**Interfaces:**
- Consumes: `Curriculum.getStandard(code)`, `Curriculum.suggestCodes(code, limit)`, `Curriculum.findSubjects`, `Curriculum.resolveSchoolLevel`, `normalizeCode`, `normalizeText`.
- Produces:
  ```ts
  export const MAX_DOCUMENT_TEXT_CHARS = 60_000;
  export type DocumentFindingKind = 'unknown_code' | 'statement_changed' | 'statement_mismatch' | 'subject_mismatch' | 'school_level_mismatch' | 'duplicate_code';
  export interface WordDiff { op: 'same' | 'removed' | 'added'; text: string }
  export interface DocumentFinding { kind: DocumentFindingKind; severity: 'error' | 'warn' | 'info'; line: number | null; code: string | null; message: string; official?: string; written?: string; diff?: WordDiff[]; suggestions?: string[]; lines?: number[] }
  export interface DocumentCheckInput { text: string; subject?: string; schoolLevel?: string; coverage?: boolean }
  export interface DocumentCheckResult { summary: { lines: number; codesFound: number; uniqueCodes: number; errors: number; warnings: number; infos: number }; findings: DocumentFinding[]; coverage?: { subjectId: string; total: number; covered: number; missingByArea: Array<{ area: string; codes: string[] }> }; notice: string }
  export function checkDocument(curriculum: Curriculum, input: DocumentCheckInput): DocumentCheckResult;
  export function diffWords(official: string, written: string): WordDiff[];
  ```

판정 규칙 (구현자가 정할 수 없는 값):
- 코드 찾기: 정렬 엔진(alignment.ts)에 코드 찾기 정규식이 있으면 재사용. 없으면 `\[[0-9]{1,2}[가-힣A-Za-z0-9]+(?:-[0-9]{2}){1,2}\]`.
- 짝 문장: 코드 바로 뒤 같은 줄 글. 같은 줄에 코드 뒤 글이 6자 미만이면 다음 줄(빈 줄·다른 코드로 시작하는 줄이면 짝 없음). 한 줄에 코드가 여럿이면 각 코드 뒤~다음 코드 앞까지. 표 칸 구분자 `|` 는 공백으로 본다.
- 비교 전 정규화: `normalizeText` 후 공백·문장부호(.,·:;'"‘’“”()) 제거.
- 유사도: 글자 2-gram Dice 계수. 같으면 발견 없음. 0.6 이상 1 미만 → `statement_changed`(warn, `diff` 포함). 0.3 미만이면서 짝 문장 길이 15자 이상 → `statement_mismatch`(warn, "다른 개정판(2015 등) 문장이거나 다른 성취기준 문장일 수 있음"). 그 사이는 인용이 아니라고 보고 넘어간다.
- `unknown_code`(error): 2022 에 없음. `suggestions` = `suggestCodes(code, 3)`. 과목 약칭 부분이 2022 어떤 코드의 약칭과도 맞지 않으면 message 에 "2015 개정 교육과정 코드일 수 있습니다" 를 더한다.
- 두 과목 공유 코드: `subject` 를 주면 그 과목 성취기준과, 안 주면 유사도가 가장 높은 쪽과 견준다.
- `subject_mismatch`/`school_level_mismatch`(warn): 입력을 준 경우만.
- `duplicate_code`(info): 같은 코드가 2번 이상, `lines` 에 줄 번호.
- `coverage: true` 이고 `subject` 가 한 과목으로 풀릴 때만 `coverage` 블록 생성. `subject` 가 없거나 여럿으로 풀리면 `CurriculumInputError`("coverage 에는 과목 하나가 필요합니다…").
- `text` 가 60,000자 초과 → `CurriculumInputError`.
- `notice`: "규칙으로 찾은 점검 결과입니다. 표시된 곳이 반드시 틀린 것은 아니며, 고칠지는 교사가 정합니다."
- `diffWords`: 공백 기준 낱말 LCS. 연속 같은 op 는 합친다.

- [ ] **Step 1: 실패하는 시험 쓰기** — `document-check.test.ts`:
  - 원문 그대로(`[9과12-01] 광합성 과정을 이해하고, 환경 요인과 광합성의 관계를 탐구하는 실험을 설계할 수 있다.`) → findings 0개.
  - 띄어쓰기·마침표만 다름 → findings 0개. (Review Focus 1)
  - "환경 요인과 광합성의 관계를 탐구하는" 을 "광합성에 영향을 주는 요인을 조사하는" 으로 바꿈 → `statement_changed` 1개, `diff` 에 removed·added 가 있음.
  - `[9과12-01], [9과12-02]` 한 줄 + 다음 줄들에 각 문장 / 표 형식(`| [9과12-03] | 광합성 산물의 저장과 이용 과정을 이해하고, 모형으로 설명할 수 있다. |`) → findings 0개. (Review Focus 2)
  - `[9과99-01]` → `unknown_code` error, suggestions 1개 이상.
  - `[12국어01-01]`(2015 형식) → `unknown_code`, message 에 "2015".
  - 공유 코드(데이터에서 `getStandard` 가 2개를 돌려주는 코드 하나를 시험 안에서 찾아 씀) → `unknown_code` 아님, `subject` 를 주면 그 과목 문장과 견줌. (Review Focus 3)
  - `subject: '과학', schoolLevel: '중학교'` 에 `[10공국1-01-01]` → `subject_mismatch`.
  - 같은 코드 3번 → `duplicate_code` info, lines 길이 3.
  - `coverage: true` + 중학교 과학 과목 + 코드 2개 → `coverage.covered === 2`, `total` 이 그 과목 성취기준 수와 같음.
  - 60,001자 → throw.
  - `diffWords('가 나 다', '가 라 다')` → `[same 가][removed 나][added 라][same 다]`.
- [ ] **Step 2:** `npm test -w packages/curriculum` → 새 시험 FAIL.
- [ ] **Step 3:** `text-diff.ts`, `document-check.ts` 구현, core.ts export.
- [ ] **Step 4:** `npm test -w packages/curriculum` 전체 PASS.
- [ ] **Step 5:** 커밋 `feat(curriculum): 교사 문서 점검 엔진 checkDocument`.

### Task 3: MCP 도구 `check_document`

**Files:**
- Create: `packages/mcp/src/document-tool.ts`
- Modify: `packages/mcp/src/server.ts` (TOOLS 에 추가, `MAX_DOCUMENT_RESPONSE_CHARS` 재수출)
- Test: `packages/mcp/tests/document.test.ts`, mcp-remote 도구 목록 시험(+1), 도구 수를 세는 다른 시험

**Interfaces:**
- Consumes: Task 2 의 `checkDocument`, `MAX_DOCUMENT_TEXT_CHARS`.
- Produces: 도구 `check_document` (title "문서 점검"), 입력 `text`(maxLength 60000) · `subject` · `schoolLevel` · `coverage`(boolean). `requires` 없음. 응답 상한 40,000자, 넘으면 summary + 앞쪽 findings 일부와 "문서를 나눠 다시 불러 주세요" 안내.

- [ ] **Step 1:** 시험 — 설명에 "평가계획서", "가명", "교사가" 포함 / 정상 호출이 `summary`·`findings`·출처 블록 반환 / coverage 를 과목 없이 주면 isError 와 한국어 안내 / 60,001자는 입력 검사 오류.
- [ ] **Step 2:** FAIL 확인 (`npm test -w packages/mcp`).
- [ ] **Step 3:** `document-tool.ts` 구현 (alignment-tool.ts 와 같은 모양).
- [ ] **Step 4:** `npm test -w packages/mcp`, `npm test -w packages/mcp-remote` PASS.
- [ ] **Step 5:** 커밋 `feat(mcp): check_document 도구`.

### Task 4: 성취수준 근거 찾기 엔진 + 도구 `find_level_evidence`

**Files:**
- Create: `packages/curriculum/src/level-evidence.ts`, `packages/mcp/src/level-evidence-tool.ts`
- Modify: `packages/curriculum/src/core.ts`, `packages/mcp/src/server.ts`
- Test: `packages/curriculum/tests/level-evidence.test.ts`, `packages/mcp/tests/level-evidence.test.ts`

**Interfaces:**
- Consumes: `Curriculum.getStandard`, `Curriculum.standardLevelsFor`, `extractKeywords`, `findVerbs`.
- Produces:
  ```ts
  export const MAX_EVIDENCE_CHARS = 5_000;
  export interface LevelEvidence { level: AchievementLevelName; statement: string; distinctive: string[]; matched: string[]; evidence: string[]; score: number }
  export interface LevelEvidenceResult { code: string; subject: string; status: 'found' | 'no_levels'; levels: LevelEvidence[]; closest: AchievementLevelName[]; insufficient: boolean; notice: string }
  export function findLevelEvidence(curriculum: Curriculum, input: { code: string; evidence: string; subject?: string }): LevelEvidenceResult;
  ```

알고리즘(구현자가 정할 수 없는 부분):
- 수준 문장은 대부분 같은 뼈대에 꾸밈말·끝 동사만 다르다(예: A "역사적 맥락에서 종합적으로 파악할 수 있다" / B "종합적으로 파악할 수 있다" / C "…사건을 설명할 수 있다" / D "…말할 수 있다"). 수준마다 **바로 아래 수준에 없는 낱말·동사**를 `distinctive` 로 뽑는다(가장 낮은 수준은 자기 낱말 전체).
- 기록을 문장으로 나눠(`.`, `!`, `?`, 줄바꿈), `distinctive` 낱말(어간 일치)과 끝 동사가 나오는 문장을 `evidence` 로 모은다(수준당 최대 3문장).
- `score` = 맞은 distinctive 수 / distinctive 수 (0~1, 소수 둘째 자리). 성취기준 문장의 핵심 낱말이 기록에 하나도 없으면 모든 score 0, `insufficient: true`.
- `closest`: score 최고 수준(동점이면 낮은 수준 우선). 최고 score 가 0.34 미만이면 `insufficient: true`, `closest` 빈 배열.
- 성취수준 없는 성취기준 → `status: 'no_levels'`, levels 빈 배열, notice 에 "이 성취기준은 성취수준 데이터가 없습니다(고등학교 공통·선택과목만 있음)". (Review Focus 4)
- 없는 코드 → `CurriculumInputError`. evidence 5,000자 초과 → `CurriculumInputError`.
- notice: "기록과 성취수준 문장의 표현을 규칙으로 맞춰 본 근거입니다. 성취수준 판정은 교사가 합니다."

- [ ] **Step 1:** 엔진 시험 — `[10한사1-01-01]` + "고대 국가의 형성과 성장 과정을 역사적 맥락에서 종합적으로 파악하여 발표함" → closest `['A']`, A.evidence 1개 이상 / "고대 국가 형성 과정에서 발생한 사건을 말함" → closest 에 'D' / "성실함" → insufficient true, closest [] (Review Focus 5) / `[9과12-01]` → status 'no_levels' / 같은 입력 두 번 → 같은 결과.
- [ ] **Step 2:** 도구 시험 — 설명에 "가명", "교사가" / 정상 호출에 attribution 출처 / `requires: 'achievementLevels'`.
- [ ] **Step 3:** FAIL 확인 → 구현 → 세 패키지 `npm test` PASS.
- [ ] **Step 4:** 커밋 `feat: 성취수준 근거 찾기 find_level_evidence`.

### Task 5: 스킬 연결·문서·배포

**Files:**
- Modify: `skills/{lesson-plan,unit-design,assessment-items,rubric,course-plan}/SKILL.md` — 다 쓴 뒤 `check_document` 를 부르라는 한 줄(기존 check_alignment 줄 옆, 도구가 없으면 건너뜀).
- Modify: `skills/{subject-record,activity-record,behavior-record}/SKILL.md` — 고등학교 과목 세특 근거를 정리할 때 `find_level_evidence` 를 쓸 수 있다는 한 줄(등급을 문장에 쓰지 않는다).
- Modify: `packages/mcp/README.md`, `packages/mcp-remote/README.md`, `README.md`, `docs/guide/*.md` 의 도구 목록·개수, 도구 이름을 검사하는 `tools/` 시험.
- Test: `python -m pytest -q`, `python tools/build.py --check`, 세 패키지 `npm test`.

- [ ] **Step 1:** 고치고 전체 시험 PASS.
- [ ] **Step 2:** packages/mcp-remote 에서 `npx wrangler deploy` → 원격 `tools/list` 에 도구 11개 확인.
- [ ] **Step 3:** 커밋 `docs: 문서 점검·성취수준 근거 도구 안내와 스킬 연결`, push.

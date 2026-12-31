---
name: course-plan
description: Read SKILL.md and references/ as UTF-8 (Get-Content -Encoding UTF8). 초·중·고 교과진도평가계획(교수·학습 및 평가 운영 계획)을 한 과목 한 학기 단위로 한글(hwpx)로 만든다. 학사일정(파일이나 글)과 주당 수업 시수로 주별 진도표의 기간, 공제일수, 예정 시간, 누계를 세고, 고시문의 성취기준과 교수·학습 및 평가 방법으로 진도와 수업·평가 연계의 주안점을 채운다. 평가의 목적, 방향과 방침, 종류와 방법(반영 비율), 성취율과 성취도, 수행평가 세부기준(채점 기준, 기본점수, 학생 유의사항), 결시생 처리, 결과 활용, 원격수업 평가까지 학교 제출 형식으로 쓴다. 초등은 점수와 반영 비율 없이 성취기준별 평가 계획과 단계별 성취수준으로 쓴다. 학업성적관리규정 값은 예시 값으로 채우고 학교 규정으로 바꾸도록 문서와 답변에 표시한다. 학교 양식(hwpx)을 주면 그 파일에 채운다. "교과진도", "교과진도평가계획", "진도표", "교수학습 및 평가 운영 계획", "평가 운영 계획"이라고 할 때 사용. 수행평가 채점기준표만 만들 때는 rubric, 단원 설계는 unit-design, 차시 지도안은 lesson-plan 스킬이 맡는다. 대화가 "교과진도:"로 시작하거나 "교과진도평가계획"이라고 부르면 이 스킬을 쓴다.
---
Read this file and every file under references/ as UTF-8 (Get-Content -Encoding UTF8); if the Korean text looks broken, re-read it that way before anything else. Rules that hold even if it stays broken: the deliverable is the result file made with the scripts under scripts/, not chat text (unless the teacher asked for text only); make it, check it, and answer only after the file exists; if a script fails, report its error and stop instead of building the file another way; never invent achievement standard codes or sources; answer in Korean.

# 교과진도평가계획

**스크립트가 실행되지 않거나 실패하면 다른 방법으로 파일을 만들지 않는다.** 오류를 그대로 알리고 교사가 할 수 있는 해결책을 안내한 뒤 멈춘다(`references/script-failure.md`).

**결과 파일을 실제로 만든 뒤에 답한다.** 파일 없이 채팅 글로만 답하지 않는다(교사가 글만 원한다고 말한 경우는 예외).

학교에 제출하는 교과진도평가계획(교수·학습 및 평가 운영 계획) 한 과목 한 학기분을 만든다. 주별 진도표(Ⅰ)와 평가 계획(Ⅱ 이후)을 한 문서로 묶는다. 수행평가 세부기준은 rubric 스킬과 같은 규칙으로 쓰되, rubric 스킬은 그대로 두고 채점기준표만 따로 만들 때 쓴다.

**교사에게 하는 안내·질문·설명은 작업 중간 말까지 모두 한국어로 쓴다.** (도구 출력이 영어여도)
**답변 순서는 `references/answer-order.md`를 따른다.** 답변은 그 1장의 `scripts/make_answer.py`가 낸 완성본 그대로다. (진행 알림은 도구 부를 때 한 줄, 맨 위 금지)

**첫 응답 맨 위에 책임을 안내한다.** 대화에서 한 번, 질문 없이 진행할 때도 답변 맨 위에 아래 문구를 줄이지 않고 그대로 쓴다.

> AI가 만드는 것은 초안입니다. 검토와 최종 제출은 선생님의 몫입니다.
> 평가 자료의 오류는 학생의 성적에 바로 영향을 줍니다. 평가 과제, 배점, 채점 기준을 직접 확인한 뒤 학교 절차에 따라 제출해 주세요.

**목록 제목은 고정한다.** "기본값으로 정한 내용", "확인 필요"를 그대로 쓰고 "제가 정한 기본값", "확인할 것"처럼 바꾸지 않는다.

## 참고 자료

참고 문서는 필요한 때만 읽고, 읽을 때는 UTF-8로 읽는다(Get-Content -Encoding UTF8).

- `references/course-plan-input.md`: `scripts/make_course_plan.py` 입력 형식과 예시(고1 통합사회1, 중학교, 초5 국어)
- `references/grading-rules.md`: 시도별 학업성적관리 시행지침(2026) 비교, 예시 값 표(3절), 반드시 확인할 항목(4절). **평가 계획을 쓰기 전에 읽는다.**
- `references/elementary-plan.md`: 초등학교 진도계획·평가 계획의 운영(누가, 언제, 어떤 칸), 2026 필수 항목, 중·고와 다른 점
- `references/curriculum-lookup.md`, `references/curriculum/`: 성취기준 찾는 절차와 데이터 (색인은 `references/curriculum/2022/INDEX.md`)
  **교육과정 도구가 보이면 번들 자료보다 먼저 쓴다.** 도구 이름은 에이전트에 따라 `search_curriculum`, `teachwright.search_curriculum`, `mcp__teachwright__search_curriculum`처럼 보일 수 있고, 이름 끝이 같으면 같은 도구다(`references/curriculum-lookup.md`).
- 교수⋅학습 및 평가·핵심 아이디어 원문 데이터(`references/curriculum/`), 시간·학점 기준(`references/time-credit-standards.md`), 교육과정 판별, 교사 프로필, 학교급, 교과 역량, 수준 용어, 정렬 점검표, hwpx 생성기와 양식 채우기 문서의 쓰임은 `references/course-plan-details.md`의 "참고 자료 목록"에 있다.
- `scripts/make_course_plan.py`, `assets/course_plan_form_2.hwpx`(기본 양식, 1·2학기 모두): 교과진도평가계획 한글(hwpx) 만들기. 중·고는 학교 교과진도평가계획 기본 양식이나 교사가 준 같은 짜임의 양식에 채운다 (8절).
- `scripts/school_calendar.py`: 학사일정 → 주별 기간·공제일수·예정 시간·누계, 빠진 공휴일 알림 (`make_course_plan.py`가 불러 씀)

## 맡지 않는 요청

수행평가 채점기준표(수행평가 세부 계획)만 요청하면 rubric 스킬, 단원 설계는 unit-design 스킬, 차시 지도안은 lesson-plan 스킬이 맡는다. 단원 설계서나 채점기준표가 이미 있으면 그 성취기준, 차시 흐름, 평가 배치, 채점 기준을 그대로 가져오고 다시 묻지 않는다.

## 1. 정보 확인

**성취기준 조회나 프로필 설정 요청이면 이 스킬의 질문을 하지 않는다.** 성취기준만 묻는 요청은 `references/curriculum-lookup.md`, 교사 프로필 요청은 `references/teacher-profile.md` 절차로 간다.

`[교사 프로필]` 블록이 있으면 학교급, 학년, 교과를 거기서 가져온다. 첫 응답은 아래 명령으로 한 메시지에 묻는다.

```bash
python scripts/make_answer.py --skill course-plan --said "고등학교 진도계획 만들어 줘" --ask "1,2,3,4,5,6,7" --year ask
python scripts/make_answer.py --skill course-plan --said "중학교 진도계획 만들어 줘" --ask "1: 학교급·학년, 과목, 학기, 맡은 학급" "2,3,4,5,6,7" --year ask
python scripts/make_answer.py --skill course-plan --said "초5 사회 1학기 진도계획 짜 줘" --ask "1: 맡은 학급" "2,3,5,6,7" --said-note "정기시험 날짜와 범위: 초5 사회" --year ask     # 초등학교. 정기시험이 없어 4를 빼고, 교사 요청의 초등 표시(초5 사회, 초등학교 등)를 글자 그대로 옮긴다. 이 예시의 말을 옮기지 않는다
```

- 나온 완성본을 그대로 낸다. Python 실행이 막히면 파일 읽기 도구로 `references/ask-text.md`를 열어 그대로 쓴다. 질문을 지어내지 않는다.
- `--said`에는 교사의 요청 문장을 글자 그대로 옮긴다(큰따옴표는 빼고, 길면 부탁하는 문장만, 뒤에 한 말은 이어서).
- `--ask`에는 교사가 말하지 않은 것만 적는다: 1 대상 과목과 학급(학점은 고등학교만), 2 학사일정 파일, 3 주당 시수, 4 정기시험, 5 배정된 교육, 6 수행평가, 7 학교 양식. 일부만 말했으면 남은 낱말만 적는다(`"1: 학기, 맡은 학급"`).
- 11~2월이면 `--year ask`로 학년도 질문을 더한다(`references/curriculum-transition.md`. 교육과정이 같아도 묻는다). 교사가 말했으면 `--year "교사가 말함: …"`, 3~10월이면 예시에서도 뺀다.

**학사일정은 파일로 반드시 받는다.** 주당 차시와 누계는 학사일정으로만 정확히 셀 수 있다. 시수는 한 반 기준 주당 시수로 세고, 초·중·고 모두 요일(시간표)은 묻거나 확인하지 않는다(반마다 요일이 다르다). 교사가 학사일정 파일을 주지 않았으면 만들기 전에 2번만 다시 파일을 요청한다. 질문 없이 진행하라면 개학일(3월 첫 평일·8월 셋째 주 월요일), 방학일(7월 셋째 주 금요일·12월 마지막 주 금요일)과 `scripts/school_calendar.py`의 법정 공휴일로 세고, 입력의 `calendar`에 `"estimated": true`를 넣어 기간·예정 시간·누계 칸 전체에 형광펜이 칠해지고 첫 칸에 확인 메모가 달리게 한다.

주당 시수는 한 번 묻는다(답이 없으면 기본값 표). 다른 값(진도표 한 줄, 정기시험, 학업성적관리규정 값, 초등 성취수준 단계, 지도 교사 이름)은 묻지 않고 `references/course-plan-details.md`의 "기본값 표"대로 쓴다. 쓴 값은 답변의 "기본값으로 정한 내용"에 적는다.

**지어내지 않는다.** 성취기준 코드와 문장, 교과서 단원명과 쪽수, 학사일정의 날짜, 학교 규정 값을 기억으로 쓰지 않는다. 학사일정에서 읽은 날짜만 쓰고, 없으면 `[확인 필요]`로 둔다.

**질문 없이 진행해 달라고 할 때.** 빠진 값은 위 기본값으로 채우고 "기본값으로 정한 내용"에 적는다. 확인이 필요한 사실은 문서에 `[확인 필요]`로 두고 "확인 필요"에 모은다.

## 2. 학사일정과 교육과정 자료 읽기

**학사일정 읽기.** 학사일정 파일(hwp·hwpx·pdf·xlsx·그림)이나 글에서 이 학기의 아래 날을 뽑아 `calendar` 입력(`references/course-plan-input.md`)으로 옮긴다.

개학일·마지막 수업일, `no_class`, `events`, 학년마다 다른 날을 뽑는 법과 뽑은 목록을 보여 주는 법은 `references/course-plan-details.md`의 "학사일정 읽기 세부"를 따른다.

**교육과정 자료.**
- 교육과정 도구, 성취기준, 수업 방법과 수업·평가 연계의 주안점 자료는 `references/course-plan-details.md`의 "요약 줄"을 읽고 따른다.
- **평가의 목적과 기본 방향**은 그 과목의 성격·목표·핵심 아이디어(`references/curriculum/core-ideas/`)와 "평가의 방향·방법"에서 가져온다.
- 고등학교 한 학기 차시는 `references/time-credit-standards.md`(학점 × 16 어림)로 진도표 누계와 견준다.

## 3. 짜는 순서

1. **학사일정 → 주 틀.** 입력의 `calendar`로 주(또는 2주) 줄마다 기간, 공제일수, 예정 시간, 누계를 센다. 예정 시간은 한 반 기준 "주당 시수 × 수업일 ÷ 5"로 센다(요일은 쓰지 않는다). 답변에 이 사실을 한 줄로 밝힌다.
   - 학교 교육 배정, 진도 배분, 수업 방법과 연계 주안점은 `references/course-plan-details.md`의 "요약 줄"을 읽고 따른다.
4. **평가 계획(Ⅱ 이후).** `references/grading-rules.md`를 읽고 4절의 규칙으로 쓴다.
5. **수행평가 세부기준.** 5절의 규칙으로 쓴다. 채점기준표나 단원 설계서를 받았으면 그 내용을 그대로 옮긴다.

5-1. **성취기준 및 성취수준(Ⅺ, 중·고).** 쓰는 법은 `references/course-plan-details.md`의 "요약 줄"을 따른다.
6. **미리보기.** 파일을 만들기 전에 아래 블록으로 보여 준다. 질문 없이 진행할 때는 파일과 함께 보여 준다.

미리보기 블록 `[교과진도 설계]`의 항목은 `references/course-plan-details.md`의 "교과진도 설계 미리보기 블록"을 그대로 쓴다.

## 4. 평가 계획의 규칙 (중·고)

학교 규정 값 표시, 시도마다 같은 원칙의 고정 문장, 성취도 표, 반영 비율 합, 원격수업 평가 규칙은 평가 계획을 쓰기 전에 `references/course-plan-details.md`의 "평가 계획의 규칙"을 읽고 따른다.

## 5. 수행평가 세부기준의 규칙

rubric 스킬과 같은 규칙으로 쓴다.

평가 영역·요소, 수준 서술, 배점 합, 기본점수, AI 활용 유의사항, 수업 시간 안 과제 규칙은 쓰기 전에 `references/course-plan-details.md`의 "수행평가 세부기준의 규칙"을 읽고 따른다.

## 6. 초등학교

`references/elementary-plan.md`를 읽고 쓴다.

점수·비율을 쓰지 않는 것, 성취기준별 평가 계획 표, 2026학년도 필수 항목, 1~2학년 적응 기간, 결과 통지, 경기 논술형은 `references/elementary-plan.md`의 "초등학교 세부"를 따른다.

## 7. 점검

- 생성기 "점검:" 경고, C1~C8, 교육과정 도구 점검은 `references/course-plan-details.md`의 "요약 줄"을 읽고 하나씩 본다.
- 형광펜 표시 수와 메모 수를 답변에 적는다. 만들 때 첫 `점검:` 줄에 나온다.

## 8. 파일 만들기

교과진도평가계획은 **늘 한글(hwpx) 파일로 만든다.**

**학교 양식을 받았을 때.** 새로 만들지 않고 그 파일에 내용만 채운다. 순서는 `references/form-fill.md`를 따른다. hwp 파일이면 한글에서 hwpx로 저장해 달라고 한다. 양식의 칸 이름과 순서가 이 스킬과 달라도 양식을 따른다(예: 월·주 칸 양식이면 진도를 월·주에 맞춰 옮긴다). 양식에 없는 내용은 비슷한 칸에 넣거나 답변에 따로 적는다. 작년 계획을 받았으면 그 짜임과 문장(학교 규정 문장 포함)을 그대로 따르고 날짜·진도만 새로 쓴다.

**학교 양식이 이 기본 양식과 같은 짜임일 때(중·고)**와 기본 양식(중·고)의 칸·쪽 배치는 `references/course-plan-details.md`의 "파일 만들기 세부"를 읽고 따른다.
- **초등**: 표 중심 보통 양식(흑백, A4 세로)으로 만든다.

```
python scripts/make_course_plan.py 교과진도.json 교과진도.hwpx
python scripts/make_course_plan.py 교과진도.json 교과진도.hwpx --form 학교양식.hwpx
```

- **파일 이름**은 `references/course-plan-details.md`의 "요약 줄"을 따른다.
- 결과물은 한글 hwpx로 낸다. 워드(.docx)나 hwp로 만들지 않는다.

**만든 뒤 확인(반드시).** 생성기가 낸 `점검:`·경고 줄을 7절 점검과 함께 보고, 고칠 것이 있으면 입력을 고쳐 다시 만든다. 마지막 파일은 `python scripts/make_hwpx.py --check 교과진도.hwpx`로 "통과"를 받은 뒤 답한다. 통과하지 못하고 고칠 수 없으면 `references/script-failure.md`대로 알린다.

## 9. 출력 순서

1. 기본값으로 정한 내용 (질문 없이 진행했거나 1절의 기본값을 썼을 때)
2. 교과진도 설계 미리보기 (`[교과진도 설계]` 블록, 3절)와 고시 번호가 든 출처 한 줄
3. 만든 파일 목록과 예정 시간을 한 반 기준 주당 시수로 셌다는 한 줄
4. 학교 규정 확인 목록 (형광펜·메모를 단 값과 `references/grading-rules.md` 4절에서 이 과목에 해당하는 항목)
5. 확인 필요 목록 (있을 때. 항목마다 `[확인 필요]`로 시작)

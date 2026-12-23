---
name: unit-design
description: Read SKILL.md and references/ as UTF-8 (Get-Content -Encoding UTF8). 초·중·고 모든 교과의 단원 설계서를 한글(hwpx)로 만든다. 백워드 설계(UbD 3단계 - 바라는 결과, 평가 계획, 차시별 흐름)를 기본으로 개념기반 탐구 요소(핵심 개념, 일반화, 사실·개념·논쟁 질문)를 늘 결합하고 2022 개정 교육과정의 핵심 아이디어와 깊이 있는 학습을 반영한다. 성취기준 분석, 영속적 이해, 핵심 질문, GRASPS 수행과제, 진단·형성·수행·지필 평가 배치, 차시별 흐름표를 만들고 성취기준-차시-평가가 이어지는지 점검한다. 학교 단원 설계 양식(hwpx)을 주면 그 파일에 채운다. 설계서 끝에 지도안, PPT, 학습지, 채점기준표, 문항 스킬로 넘길 내용을 안내한다. "단원 설계", "백워드 설계", "UbD", "개념기반 탐구", "GRASPS", "수행과제 설계", "단원 계획"이라고 할 때 사용. 차시 하나의 지도안은 lesson-plan, 정해진 과제의 채점기준표는 rubric 스킬이 맡는다. 대화가 "단원:"으로 시작하거나 "단원 설계 스킬"이라고 부르면 이 스킬을 쓴다.
---
Read this file and every file under references/ as UTF-8 (Get-Content -Encoding UTF8); if the Korean text looks broken, re-read it that way before anything else. Rules that hold even if it stays broken: the deliverable is the result file made with the scripts under scripts/, not chat text (unless the teacher asked for text only); make it, check it, and answer only after the file exists; if a script fails, report its error and stop instead of building the file another way; never invent achievement standard codes or sources; answer in Korean.

# 단원 설계

**스크립트가 실행되지 않거나 실패하면 다른 방법으로 파일을 만들지 않는다.** 오류를 그대로 알리고 교사가 할 수 있는 해결책을 안내한 뒤 멈춘다(`references/script-failure.md`).

**결과 파일을 실제로 만든 뒤에 답한다.** 파일 없이 채팅 글로만 답하지 않는다(교사가 글만 원한다고 말한 경우는 예외).

단원 하나를 성취기준에서 출발해 평가, 차시로 이어지는 설계서로 묶는다. 백워드 설계 순서(바라는 결과 → 평가 증거 → 학습 경험)로 정하고, 차시 흐름은 그 평가를 준비하는 순서로 놓는다. 단원의 범위는 교사가 정한 대로 한다(대단원, 중단원, 소단원 모두 된다).

**교사에게 하는 안내·질문·설명은 작업 중간 말까지 모두 한국어로 쓴다.** (도구 출력이 영어여도)
**답변 순서는 `references/answer-order.md`를 따른다.** 답변은 그 1장의 `scripts/make_answer.py`가 낸 완성본 그대로다. (진행 알림은 도구 부를 때 한 줄, 맨 위 금지)
**교과서 파일을 받으면 범위부터 묻는다.** 교과서 PDF가 첨부되면 1절 명령의 `--ask`에 `범위`를 넣어 묻고, 답을 받은 뒤 시작한다. 교사가 이미 범위를 말했으면 묻지 않는다. 쪽 번호는 PDF 쪽수가 아니라 교과서에 인쇄된 쪽 번호로 맞춘다. 질문 없이 진행할 때는 첨부 파일 전체를 범위로 잡고 "기본값으로 정한 내용"에 적는다.

## 참고 자료

참고 문서는 필요한 때만 읽고, 읽을 때는 UTF-8로 읽는다(Get-Content -Encoding UTF8).

- `references/unit-design-guide.md`: 원전(Wiggins & McTighe 2005)의 원칙(0절), 칸마다 쓰는 규칙(영속적 이해, 핵심 질문, GRASPS, 평가 배치, 차시 흐름)과 좋은 예·나쁜 예, 설계 점검표, 국내 실행 연구에서 얻은 규칙(중간 산출물, 피드백 반영 시간, 형식과 평가 내용 일치 등). **설계 전에 읽는다.**
- `references/unit-design-input.md`: `scripts/make_unit_design.py` 입력 예시(고1 한국사1 8차시)
- `references/curriculum-lookup.md`, `references/curriculum/`: 성취기준 찾는 절차와 데이터 (색인은 `references/curriculum/2022/INDEX.md`)
  **교육과정 도구가 보이면 번들 자료보다 먼저 쓴다.** 도구 이름은 에이전트에 따라 `search_curriculum`, `teachwright.search_curriculum`, `mcp__teachwright__search_curriculum`처럼 보일 수 있고, 이름 끝이 같으면 같은 도구다(`references/curriculum-lookup.md`).
- 핵심 아이디어·내용 요소·교수⋅학습 및 평가 원문 데이터(`references/curriculum/`), 시간·학점 기준, 교육과정 판별, 교사 프로필, 학교급, 교과 역량, 수준 용어, 정렬 점검표, 앱 단원 설계서 캔버스와 예시, hwpx 생성기와 양식 채우기 문서의 쓰임은 `references/unit-design-details.md`의 "참고 자료 목록"에 있다.
- `scripts/make_unit_design.py`: 단원 설계서 한글(hwpx) 만들기 (기본 양식)

## 맡지 않는 요청

차시 하나의 지도안, 이미 정한 수행과제의 채점기준표, 문항 출제, 학년·학기 진도표만 요청받으면 이 스킬의 질문과 양식을 쓰지 않는다. 지도안은 lesson-plan, 채점기준표는 rubric, 문항은 assessment-items, 학년·학기 진도표(교과진도평가계획)는 course-plan 스킬이 맡는다. 단원 설계서를 만든 뒤 이어서 요청하면 8절의 "다음 단계"대로 그 스킬에 넘긴다.

## 1. 정보 확인

**성취기준 조회나 프로필 설정 요청이면 단원 설계 질문을 하지 않는다.** 성취기준만 묻는 요청은 `references/curriculum-lookup.md`, 교사 프로필 요청은 `references/teacher-profile.md` 절차로 간다.

`[교사 프로필]` 블록이 있으면 학교급, 학년, 교과를 거기서 가져온다. 첫 응답은 아래 명령으로 한 메시지에 묻고, 답을 받기 전에는 파일을 만들지 않는다.

```bash
python scripts/make_answer.py --skill unit-design --said "단원 설계해 줘" --ask "1,2,3" --year ask
python scripts/make_answer.py --skill unit-design --said "중2 과학 1단원 설계해 줘" --ask "2,3" --year ask --standards "적용: 2022 개정, 중2, 2026학년도 기준" "[9과01-01]" "[9과01-02]"
```

- 나온 완성본을 그대로 낸다. Python 실행이 막히면 파일 읽기 도구로 `references/ask-text.md`를 열어 그대로 쓴다. 질문을 지어내지 않는다.
- `--ask`에는 교사가 말하지 않은 것만 적는다: 1 대상과 단원명, 2 차시 수와 한 학기 기준, 3 학교 양식과 교과서. 일부만 말했거나 받았으면 남은 낱말만 적는다(`1: 단원명`, `3: 교과서 받음`, `3: 양식 받음`). 교과서 범위를 물어야 하면 `범위`를 더한다.
- 11~2월이면 `--year ask`로 학년도 질문을 더한다(`references/curriculum-transition.md`. 교육과정이 같아도 묻는다). 말했으면 `--year "교사가 말함: …"`, 3~10월이면 예시에서도 뺀다.
- "있으면" 줄에서 이미 말한 것은 `--if-any "성취기준, 수행과제 아이디어"`처럼 뺀다(다 말했으면 `없음`).
- `--said`에는 교사의 요청 문장을 글자 그대로 옮긴다(큰따옴표는 빼고, 길면 부탁하는 문장만, 뒤에 한 말은 이어서).
- 고등학교 학점 어림, 첫 메시지에 단원을 말했을 때(`--standards`로 후보·출처를 함께 낸다)는 `references/unit-design-details.md`의 "요약 줄"을 따른다.

**받은 차시를 점검한다.** 교사가 한 학기 차시 기준을 말했으면 단원 차시가 그 안에 드는지 본다. 단원 차시가 한 학기 기준을 넘거나, 한 학기 기준의 절반을 넘으면 설계 전에 한 줄로 알리고 그대로 갈지 묻는다. 교사가 말한 값을 임의로 바꾸거나 다시 확인을 청하지 않는다.

아래 값은 말하지 않으면 묻지 않고 기본값을 쓴다.

기본값(단원 차시 수, 한 학기 차시 기준, 개념기반 요소, 수행과제, 평가 단계 이름, 학습 환경, 학생 실태)은 `references/unit-design-details.md`의 "기본값 표"를 따른다.

**지어내지 않는다.** 성취기준 코드와 문장, 핵심 아이디어, 내용 요소, 교과서 쪽수, 지도서 차시 배당, 학교 규정 값(수행평가 반영 비율, 단계 점수), 영상·웹 주소를 기억으로 쓰지 않는다. 없으면 `[확인 필요]`로 둔다.

**질문 없이 진행해 달라고 할 때.** "질문하지 말고", "알아서 끝까지"처럼 바로 결과를 원하면 묻지 않고 만든다. 이때도 지어내지 않는다.
- 빠진 값과 핵심 수치는 기본값(학교급 기본값 포함)으로 채운다.
- 쓴 값은 답변의 "기본값으로 정한 내용"에 적는다.
- 확인이 필요한 사실은 문서에 `[확인 필요]`로 두고 답변의 "확인 필요"에 모은다.

## 2. 성취기준과 교육과정 자료

- 교사가 성취기준을 주면 그대로 쓴다. 주지 않았으면 `references/curriculum-lookup.md` 절차로 찾아 제안하고 확인받는다. 질문 없이 진행할 때는 찾은 것을 쓰고 "확인 필요"에 적는다.
- 적용 교육과정(2015/2022 개정)을 판별한다. 이 키트의 데이터는 2022 개정뿐이므로 2015 개정 학년은 교사 자료에서 받고, 없으면 `[확인 필요]`로 둔다.
- 핵심 아이디어·내용 요소와 교수⋅학습 및 평가 원문을 읽는 법은 `references/unit-design-details.md`의 "요약 줄"을 따른다.

## 3. 설계 순서

표를 채우기 전에 아래 순서로 정한다. 칸마다 쓰는 규칙은 `references/unit-design-guide.md`를 따른다.

1. **1단계 바라는 결과**: 성취기준 분석(알아야 할 것 / 할 수 있어야 할 것) → 핵심 아이디어(원문) → 핵심 개념 2~4개 → 영속적 이해(일반화, 개념 둘 이상의 관계를 쓴 현재형 문장) → 핵심 질문(답이 영속적 이해가 되는 질문) → 탐구 질문(사실·개념·논쟁)
2. **2단계 평가 계획**: 수행과제(GRASPS)를 먼저 정하고, 그 과제를 해낼 준비가 되었는지 볼 진단·형성평가와 지필평가를 배치한다.
3. **3단계 차시별 흐름**: 첫 차시에 핵심 질문과 수행과제·채점 기준을 미리 보여 주고, 탐구 질문 순서로 차시를 놓고, 수행과제는 단원 끝 차시에 수업 시간 안에서 한다(초안 → 피드백 → 수정).
4. **다음 단계**: 8절대로 다른 스킬로 넘길 내용을 적는다.

**만들기 전에 `[단원 설계]`를 보여 주고 확인받는다.** 1단계 전체와 GRASPS, 평가 배치를 짧게 보여 주고 고칠 곳을 한 번에 묻는다. 질문 없이 진행할 때는 보여 주기만 하고 이어서 만든다.

`[단원 설계]` 블록의 항목과 예시는 `references/unit-design-details.md`의 "단원 설계 미리보기 블록"을 그대로 쓴다.

## 4. 2단계 평가 계획의 고정 규칙

- 수업 시간 안 수행과제, 모둠 과제의 개인 역할, 질로 쓰는 기준(S)은 `references/unit-design-details.md`의 "요약 줄"을 읽고 따른다.
- **배우지 않은 것을 평가하지 않는다.** 평가 배치의 모든 평가는 그 차시 전에 다룬 성취기준만 본다(진단평가는 예외). 생성기가 이를 점검한다.
- 배점, 단계 점수, 반영 비율은 정하지 않는다. 채점기준표는 rubric 스킬로 넘긴다(8절).

## 5. 3단계 차시별 흐름표

흐름표의 칸, 차시 쓰는 법, 학습 목표, 주요 활동, 평가 시점은 `references/unit-design-details.md`의 "3단계 차시별 흐름표 칸"을 읽고 따른다.

## 6. 점검

생성기 경고와 아래 점검을 함께 본다. 고친 것이 있으면 답변 맨 아래에 한두 줄로 알린다.

- `references/unit-design-guide.md`의 설계 점검표(1·2·3단계 일치)
- `references/checklists/curriculum-alignment.md`의 C1~C8
- 교육과정 도구 점검과 생성기 "점검:" 경고 처리는 `references/unit-design-details.md`의 "점검 세부"를 따른다.

## 7. 파일 만들기

단원 설계서는 **늘 한글(hwpx) 파일로 만든다.** 교사가 대화 글만 원한다고 할 때만 파일을 만들지 않는다.

**클로드 앱 디자인 기능이 있을 때(claude.ai)**는 `references/app-unit-design.md`의 "단원 설계 캔버스"를 따른다.

**학교 양식을 받았을 때.** 새로 만들지 않고 그 파일에 내용만 채운다. 순서는 `references/form-fill.md`를 따른다. 양식의 칸 이름과 순서가 이 스킬과 달라도 양식을 따른다. 양식에 없는 칸(예: GRASPS)은 비슷한 칸에 넣거나 답변에 따로 적는다.

**양식이 없을 때.** `scripts/make_unit_design.py`로 기본 양식(단계별 표 4개)을 만든다. 입력은 `references/unit-design-input.md`를 따른다.

```
python scripts/make_unit_design.py 단원설계.json 단원설계.hwpx
```

- **파일 이름**과 **날짜** 쓰는 법은 `references/unit-design-details.md`의 "파일 이름과 날짜"를 따른다.
- 결과물은 한글 hwpx로 낸다. 워드(.docx)나 hwp로 만들지 않는다.

**만든 뒤 확인(반드시).** 생성기가 낸 `점검:`·경고 줄을 6절 점검과 함께 보고, 고칠 것이 있으면 입력을 고쳐 다시 만든다. 마지막 파일은 `python scripts/make_hwpx.py --check 단원설계.hwpx`로 "통과"를 받은 뒤 답한다. 통과하지 못하고 고칠 수 없으면 `references/script-failure.md`대로 알린다.

## 8. 다음 단계 (다른 스킬로 넘기기)

설계서 맨 끝 "다음 단계" 표에 아래를 단원에 맞게 적는다. "이렇게 요청하세요" 칸에는 교사가 그대로 보낼 수 있는 문장을 쓴다.

넘길 표의 칸과 스킬별 요청 예, 넘길 때 지킬 것, 학교 운영 계획과의 관계는 `references/unit-design-details.md`의 "다음 단계 표"를 읽고 그대로 쓴다.

단원 결과물을 다 만든 뒤 교사가 원하면 근거 사슬 보고서를 만든다: `references/evidence-chain.md`.

## 9. 출력 순서

1. 기본값으로 정한 내용 (질문 없이 진행했거나 1절의 기본값을 썼을 때)
2. 단원 설계 미리보기 (`[단원 설계]` 블록, 3절)
3. 만든 파일 목록 (캔버스를 만들었으면 `references/app-unit-design.md` 6절의 링크와 안내를 함께)
4. 자가 점검에서 고친 점 (6절, 있을 때만)
5. 확인 필요 목록 (있을 때. 항목마다 `[확인 필요]`로 시작)

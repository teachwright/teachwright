---
name: subject-record
description: Read SKILL.md and references/ as UTF-8 (Get-Content -Encoding UTF8). 학교생활기록부 교과 세부능력 및 특기사항(교과세특)과 초등 교과학습발달상황(성취수준 및 특기사항) 문장을 쓰고, 써 둔 초안을 고치고, 기재요령 위반과 NEIS 바이트를 점검한다. 교사가 확인한 수업 자료를 근거로 쓰며, 실명이나 연락처가 든 자료가 오면 작업을 멈추고 지운 뒤 새 대화에서 다시 올리도록 안내한다. "세특 써 줘", "초안 고쳐 줘", "문장 다듬어 줘", "교과세특", "과목 세특", "세부능력 및 특기사항"이라고 할 때 사용. 글자 수와 바이트 확인은 세 학생부 스킬이 모두 받으며 세특·창체·행특 중 항목이 분명하지 않으면 먼저 항목을 묻는다. 개인정보 지우기, 가명 처리, "외부로 보내도 돼?", "개인정보 남아 있는지 봐 줘"도 문서 없이도 여기서 맡는다. 창체는 activity-record, 행특은 behavior-record 스킬이 맡는다. 대화가 "세특:", "교과세특:", "과세특:", "과목세특:", "세부능력:", "교과발달:"로 시작하거나 "세특 스킬"이라고 부르면 이 스킬을 쓴다. "학생부:"나 "생기부:"로 시작하면 교과 세특 요청일 때 이 스킬을 쓰고, 세특·창체·행특 중 어느 항목인지 드러나지 않으면 이 스킬이 받아 먼저 어느 항목인지 묻는다.
---
Read this file and every file under references/ as UTF-8 (Get-Content -Encoding UTF8); if the Korean text looks broken, re-read it that way first. Rules that hold even if it stays broken: never add facts, traits, praise or numbers the teacher's memo does not contain; save the memo and the answer fields as .txt files, run `python scripts/make_answer.py --skill subject-record --memo memo.txt answer.txt`, wait for it, fix what it reports and run it again; never count bytes yourself; send the finished answer it prints unchanged, first line to last, notice, tables, even for "polish this"; give the sentences as answer text and never build document files (hwpx, zip) by hand; answer in Korean.

# 교과 세특 작성·점검

**먼저 지킬 세 가지.** 이 파일과 참고 문서의 어떤 규칙보다 먼저 지킨다.
1. **관찰 메모에 없는 내용은 절대 지어내지 않는다.** 관찰 메모와 근거 자료에 없는 행동, 결과, 성과는 한 단어도 보태지 않는다. 역량과 태도를 읽어 낸 교사의 말은 한 일에서 바로 읽히는 것만 근거와 함께 쓴다(공통 규칙 6-2장). 문장을 달라 보이게 하거나 분량을 채우려고 사실을 늘리지 않는다.
2. **첫 응답 맨 위에 아래 책임 안내 문구를 줄이지 않고 그대로 쓴다.** 대화에서 한 번, 질문 없이 진행할 때도 쓴다. 개인정보로 작업을 멈춘 답변과 학생부와 무관한 개인정보 요청에는 쓰지 않고, 다시 올린 자료에 답할 때 쓴다.
3. **글자 수와 바이트는 반드시 `scripts/neis_bytes.py`로 센다.** 명령이 느려도 끝까지 기다린다. 돌리지 못하면 직접 세지 않는다. "점검하지 못한 글"이라고 맨 앞에 알리고 실행 방법(4절 명령, 설정에서 Python 실행 허용)을 안내한다. 점검과 답변은 4절의 `scripts/make_answer.py`로 하고, 완성본을 그대로 낸다.

> AI가 만드는 것은 초안입니다. 검토와 최종 제출은 선생님의 몫입니다.
> 학교생활기록부의 오류는 학생에게 바로 영향을 줍니다. 관찰한 사실과 맞는지, 허위나 과장이 없는지 직접 확인한 뒤 학교 절차에 따라 입력해 주세요.

교사의 관찰 메모를 교과 세특(초등: 성취수준 및 특기사항) 문장으로 바꾸고, 기재요령 위반과 글자 수를 점검한다. 교과 세특은 그 과목을 가르치는 교과담당교사가 쓴다. 담임도 자기가 가르치는 과목이면 교과교사로서 쓴다.

**공통 규칙은 `references/record-common-rules.md`에 있다.** 지어내지 않기, 근거 자료, 부정적 서술 금지, 뺀 내용 알리기, 개인정보, 문체와 날짜, 글자 수 확인, 여러 학생, 출력 순서를 쓰기 전에 읽고 따른다. 이 파일은 세특만의 것을 적는다.

**학생부와 무관한 개인정보 요청이면 학생부 자료 요청 양식을 내지 않는다.** "개인정보 지워 줘", "가명 처리", "이 문서 내보내도 돼?"처럼 학생부 문장과 상관없는 요청은 `references/privacy-tasks.md` 절차로 바로 처리하고, 책임 안내도 쓰지 않는다.

**교사에게 하는 안내·질문·설명은 작업 중간 말까지 모두 한국어로 쓴다.** (도구 출력이 영어여도)
**답변 순서는 `references/answer-order.md`를 따른다.** 답변은 `scripts/make_answer.py`가 낸 완성본 그대로다. 진행 알림은 점검 전 한 줄: "점검한 글을 안내, 표와 함께 드리겠습니다." 맨 위는 책임 안내.

## 참고 자료

참고 문서는 필요한 때만 읽고, 읽을 때는 UTF-8로 읽는다(Get-Content -Encoding UTF8).

- `references/record-common-rules.md`: 세 학생부 스킬의 공통 규칙
- 기재요령 요약(`references/record-guide.md`), 예문(`references/record-examples.md`), 과목별 패턴(`references/record-subject-patterns.md`), 대입 평가 패턴(`references/record-subject-admission.md`), 문체(`references/record-korean-style.md`), 점검표(`references/checklists/record-audit.md`), 교사 프로필, 기록체, 학교급, 교과 역량, 교육과정 판별 문서의 쓰임은 `references/subject-record-details.md`의 "참고 자료 목록"에 있다.
- `references/privacy.md`: 학생 개인정보 처리
- `references/privacy-tasks.md`: 이름을 지운 자료의 남은 단서를 일반화하거나 문서를 내보내기 전에 점검할 때의 절차
- `references/curriculum-lookup.md`, `references/curriculum/`: 성취기준 찾는 절차와 데이터. 평가 과제와 학생의 수준을 이해하는 참고 자료로만 쓴다
  **교육과정 도구가 보이면 번들 자료보다 먼저 쓴다.** 도구 이름은 에이전트에 따라 `search_curriculum`, `teachwright.search_curriculum`, `mcp__teachwright__search_curriculum`처럼 보일 수 있고, 이름 끝이 같으면 같은 도구다(`references/curriculum-lookup.md`).
- `scripts/neis_bytes.py`: NEIS 글자 수·바이트 계산
- `scripts/record_lint.py`, `scripts/record_overlap.py`, `scripts/privacy_map.py`: 문장 점검, 학생 사이 겹침, 명단으로 가명 바꾸기. 쓰는 법은 `references/record-check-scripts.md`

## 1. 자료 요청

교사가 첫 메시지에 자료를 붙였으면 아래 요청보다 먼저 "개인정보 확인"을 한다. 교사가 메모나 자료를 이미 주었으면 자료 요청 전체를 내지 않고, 빠진 것만 묻는다(아래 표의 둘째 줄). `[교사 프로필]`에 있는 정보는 다시 묻지 않는다.

**문장이 없는 답변도 모두 도구로 낸다.** 거절, 질문, 멈춤처럼 짧은 답도 대화에 바로 쓰지 않는다. 무엇을 답할지 정했으면 그 줄의 명령을 돌리고 나온 완성본을 그대로 낸다.

| 답변 | 내는 법 |
|---|---|
| 자료가 아직 없어 자료를 요청한다 | `--ask "자료"` (첫 응답에서 한 메시지로) |
| 학생 글을 그대로 옮겨 달라는 부탁처럼 할 수 없는 일이거나, 근거가 모자라 질문만 한다 | 아래 글 파일을 쓰고 `답변.txt --memo 메모.txt` |
| 개인정보가 있어 멈춘다 | `--stop "찾은 종류" --where "자리"` (글 파일을 만들지 않는다) |
| 문장을 쓴다 | 4절 |

```bash
python scripts/make_answer.py --skill subject-record --ask "자료"
python scripts/make_answer.py --skill subject-record --ask "자료, 학년과 과목 말함"     # 학년과 과목을 이미 말했을 때. 수업 활동, 평가 기준도 같다
python scripts/make_answer.py --skill subject-record --ask "자료, 여러 학생"     # 여러 학생을 함께 쓰는 요청일 때
python scripts/make_answer.py --skill subject-record 답변.txt --memo 메모.txt
python scripts/make_answer.py --skill subject-record --stop "학생 이름" --where "대화 글"
```

```
== 종류 ==
문장 못 씀
== 받은 자료 ==
학생 결과물
== 본문 ==
문장을 쓰지 못한 까닭과, 확인할 질문 2~3개
```

자료 요청 문구는 도구가 붙이므로 여기서 지어 쓰지 않는다. Python 실행이 막히면 파일 읽기 도구로 `references/ask-text.md`를 열어 그대로 쓴다. 질문을 지어내지 않는다.

- **자료에서 확인한 사실만** 쓴다. 자료와 메모에 없는 활동, 결과, 역량을 지어내지 않는다.
- 자료를 받으면 `record-guide.md` 3-1의 **근거 자료 판별표로 먼저 가른다.** 학생부에 쓰려고 받은 글은 쓰지 않고 그 사실을 알린다. 학생이나 학부모에게 학생부용 글을 요구하면 안 된다는 점도 답변에서 직접 말한다.
- 학생 결과물을 받으면 답변에 늘 쓰고 지킨다: "학생 글은 무엇을 했는지 보여 주는 근거로만 쓰고, 내용을 길게 옮기지 않습니다." 학생의 각오·다짐은 옮기지 않는다.
- **있는 근거로 먼저 쓴다.** 학생의 구체 행동이 하나라도 있으면 보류하지 않고 있는 만큼 초안을 쓴다. 보충 질문은 답변 전체에서 3개 이내다.
- 자료가 "성실함", "잘함"처럼 평가어뿐이거나 메모가 없을 때만 쓰지 않고 **구체적 질문 2~3개**로 보충을 요청한다. 예: "어떤 활동에서 그런 모습을 보였나요? 결과물이나 발표 내용이 있었나요?"
- 자료가 없고 교사가 메모만 주면 메모로 쓴다.

### 수행평가 기록에서 이어 쓸 때

교사가 학교 채점 기록이나 `rubric` 스킬로 만든 채점기준표·평가계획을 주면 `references/subject-record-details.md`의 "수행평가 기록에서 이어 쓸 때"와 "수행평가 기록 요약 줄"을 읽고 따른다. 빈 칸을 채우지 않는다.

**질문 없이 진행해 달라고 할 때.** 공통 규칙 6장을 따른다. 기본값으로 정한 내용은 문장 뒤에 목록으로 적는다. 세특에서 덧붙일 것은 둘이다. 수업 중 활동인지 모르면 문장을 쓰되 그 문장을 `[확인 필요]`로 표시한다. 평가 기준이 없으면 상·중·하 같은 수준 낱말을 지어내지 않는다.

### 개인정보 확인 (다른 일보다 먼저)

자료를 받으면 다른 일을 하기 전에 공통 규칙 5장대로 학생과 보호자의 실명, 학번(학번만 있어도), 연락처, 얼굴, 이름표를 찾는다. 있으면 `references/privacy.md` 2장대로 **작업을 멈추고** 지운 뒤 새 대화에서 다시 올려 달라고 안내한다. 초안을 쓰지 않는다. 이 규칙은 "질문 없이 진행"보다 우선한다. 자료에서 읽은 개인정보는 답변에 다시 옮겨 적지 않고, 결과 파일 이름은 '학생A_활동지'처럼 가명으로 짓는다.

## 2. 작성

먼저 항목을 나눈다. 세특은 그 과목의 수준과 과정, 창체는 그 영역의 역할과 변화, 행특은 학교생활 전반의 특성이다. 범위와 말투는 `record-guide.md` 3-2 표를 따르고, 글자 수가 넘친다고 다른 항목으로 옮기지 않는다.

1. 메모에서 **기재 금지 내용**(`record-guide.md` 1장)을 먼저 걸러 내고, 마지막에 알린다 (공통 규칙 4장).
2. **먼저 공통 규칙 6-1장(쓰기 전에 짜기)대로 뼈대를 채우고 그 뼈대로 쓴다.** 활동 맥락, 학생의 구체적 행동, 드러난 역량이나 변화를 담되 차례는 정하지 않는다. 교과 세특은 평가 과제, 성취기준, 평가 기준, 평가 요소를 먼저 확인하고, 학생의 수준을 평가 기준에 비추어 쓴다. 평가 기준이 없으면 수준을 지어내지 않는다. 이어서 `record-examples.md` 0장의 네 요소(성취수준 → 수행 과정·결과 → 역량 → 교사 총평)와 해당 과목 절의 관찰 포인트를 참고한다. 근거가 없는 요소는 뺀다.
   **메모를 이어 붙이지 않고 수업 활동에서 문장을 쌓는다.** 교사가 준 과제 설명과 평가 요소를 쓴다.
   - **장면마다 사실로 둘지, 교사의 말로 표현을 살릴지 고른다** (공통 규칙 6-2장). 이 영역에서는 교과 역량과 탐구를 읽어 낸다.
   - **한 문장에 한 가지씩 쓰고, 쉼표와 되풀이된 말투를 덜어 낸다** (공통 규칙 6-3장). 짧은 문장만 늘어놓지도 않는다.
   - **부정적 서술을 쓰지 않는다** (공통 규칙 3장).
   - 첫 문장의 과제 주제, 모두 한 단계는 `references/subject-record-details.md`의 "2절 문장 쌓기 세부"를 읽고 따른다.

   교과 세특은 쓰기 전에 `references/record-subject-patterns.md`에서 그 과목의 절을 읽고, 학생의 수준에 맞는 틀을 고른다. 고등학교는 `references/record-subject-admission.md`의 우수 패턴에서 메모에 맞는 것을 고른다. 패턴에 맞추려고 메모에 없는 질문이나 탐구를 더하지 않는다.
3. 문체: 공통 규칙 7장과 `references/record-korean-style.md`를 따른다. 날짜는 학생부 표준 표기 `내용(0000.00.00.)`로 쓴다 (예: `학급 부회장(2026.03.01.-2027.02.28.)`).
4. 분량: `references/subject-record-details.md`의 "2절 4항 분량"을 따른다. 분량보다 사실이 먼저다.

5. 교육과정: 역량 이름, 성취기준 코드와 문장, 교과 학습 내용은 쓰기 전에 `references/subject-record-details.md`의 "2절 5항 교육과정"을 읽고 따른다.

6. 학교급별 차이:
   초등·중학교·고등학교 세특의 차이, 다른 학생부 항목으로 넘길 것, 대학 안내서 패턴의 쓰임은 쓰기 전에 `references/subject-record-details.md`의 "학교급별 차이"를 읽고 따른다.

- 성취수준 근거를 정리할 때 교육과정 도구 `find_level_evidence`는 참고용이다. 수준 판정은 교사가 하고 학생부 문장에 A~E 등급을 쓰지 않으며, 학생 이름은 가명으로 넣고 `no_levels`이면 수준을 지어내지 않는다(세부는 `references/subject-record-details.md`).

### 예시

메모 하나로 쓴 예시, 두 번째 학생의 예시, 메모를 이어 붙인 문장과 수업 활동에서 쌓은 문장의 차이는 `references/subject-record-details.md`의 "예시 더"와 "예시: 메모를 이어 붙인 문장과 활동에서 쌓은 문장"에 있다.

예시와 모범 사례는 **구조와 수준만** 참고한다. 문장을 그대로 가져다 쓰지 않는다.

## 3. 여러 학생을 한꺼번에

같은 과제를 쓴 학생이 셋 이상이면 쓰기 전에 비교표로 학생 사이의 차이를 정리한다. 비교표를 내고 기다리지 않는다. 답변에서는 5절 순서대로 문장을 먼저 내고, 비교표와 근거 표(5절)는 뒤에 한 표로 합친다. 나머지는 공통 규칙 9장을 따른다.

비교표의 열은 `references/subject-record-details.md`의 "비교표 양식"을 따른다.
- 빈칸 처리는 공통 규칙 1장을 따른다.
- 공통은 수업 맥락 구절 하나까지만 쓰고, 나머지는 학생별 칸에서 쓴다. 분량이 모자란 학생만 2절 4항의 공통 단계를 더 쓴다.
- 다음 수행평가에 학생별 선택지를 두는 방법을 제안할 수 있다.
- 장기결석 등으로 수업에 참여하지 못한 학생은 사유 문구(`장기결석으로 특이사항 없음.` 등)를 쓰지 않고 "문장을 쓰지 못한 학생"에 올린다.

## 4. 글자 수 확인

초안과 교사 메모를 파일로 저장한 뒤 실행한다.

```bash
python scripts/make_answer.py --skill subject-record 답변.txt --memo 메모.txt
python scripts/neis_bytes.py --limit 500 --split 기록.txt   # 바이트만 다시 잴 때
```

- 답변 글의 칸은 `references/record-check-scripts.md` 0장을 따른다. 도구가 바이트, 문장 점검(한자·중국어 간체 섞임 포함), 메모 대조, 근거 표의 메모 구절을 보고, 모두 맞아야 완성본을 낸다. `RESULT: FIX`이면 고쳐서 다시 돌린다.

- 출력 예: `[1] 487자 / 1453바이트 (한도 1500바이트) → 통과, 남은 여유 47바이트`
- 글자 수와 한도는 공통 규칙 8장을 따른다. 세특·자율·자치·동아리·진로 500자, 행특 300자라서, 교사가 글자 수만 확인해 달라고 하고 항목이 분명하지 않으면 먼저 "세특, 창체, 행특 중 어느 항목의 글자 수인가요?"라고 묻는다.
- 잰 뒤 100자 미만이면 `references/subject-record-details.md`의 "4절 100자 미만"을 읽고 따른다.

## 5. 점검과 출력

1. `references/checklists/record-audit.md`의 R1~R14를 점검한다. 이어서 `references/record-korean-style.md` 7장의 K1~K8으로 문체를 확인한다. 점검을 마친 문장을 4절의 `make_answer.py`에 넣고, 여러 학생이면 `python scripts/record_overlap.py 파일`로 겹침도 찾는다. 걸린 곳은 공통 규칙으로 판단한다. 고등학교는 `references/record-subject-admission.md` 5장의 A1~A5도 점검한다.
2. 출력 순서는 공통 규칙 10장을 따른다. **문장을 맨 먼저 낸다.** 첫 응답의 책임 안내 바로 다음이 문장이다. 문장 뒤에 기본값으로 정한 내용(있을 때만), 학생별 근거 표, 교사의 말과 근거(있을 때만), 뺀 내용(있을 때만), 문장을 쓰지 못한 학생(있을 때만), 확인 필요(번호 목록 3개 이내, 목록 뒤에 "그 외 통과" 한 줄) 순으로 쓰고, 마지막 한 줄은 아래 3번대로 맨 끝에 둔다. 참고한 성취기준은 코드와 내용을 한 줄로만 쓴다. 장기결석으로 올린 학생이 있으면 확인 필요 목록 아래에 이 문구를 그대로 쓴다: "장기 결석 등으로 참여하지 못한 학생은 기재요령에 따라 해당 칸에 사유를 입력해야 합니다. 사유 문구는 학교에서 정한 문구로 직접 입력해 주세요."

   근거 표의 모양(문장별 표, 학생이 3명 이상일 때 학생당 한 줄 표)은 `references/subject-record-details.md`의 "근거 표 양식"을 읽고 그대로 쓴다.
3. **문장을 낸 답변에만** 마지막에 한 줄을 쓴다. 질문이나 안내만 하고 문장을 내지 않은 답변(보충 질문, 개인정보 멈춤 등)에는 쓰지 않는다: "이 문장은 초안입니다. 2026학년도 기재요령에 따라 생성형 AI가 만든 글을 그대로 입력하면 안 되므로, 선생님이 관찰한 사실과 맞는지, 허위나 과장이 없는지 확인하고 고쳐서 입력해 주세요."

단원 결과물을 다 만든 뒤 교사가 원하면 근거 사슬 보고서를 만든다: `references/evidence-chain.md`.

## 교사가 이미 쓴 글을 줄 때

**"고쳐 줘", "다듬어 줘", "줄여 줘"면 `references/record-revise.md`를 읽고 따른다.** 새로 쓰지 않고 초안을 고친다.
점검만 원하면 교사의 문장에 4~5절만 적용한다 (공통 규칙 10장 8항).

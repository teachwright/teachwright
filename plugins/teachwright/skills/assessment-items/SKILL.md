---
name: assessment-items
description: Read SKILL.md and references/ as UTF-8 (Get-Content -Encoding UTF8). 결과는 채팅 글이 아니라 한글(hwpx) 파일로 만들어 낸다. 형성평가, 단원평가, 정기시험(지필평가·정기고사) 문항을 출제하고 정답·해설, 서술형 채점기준표, 문항정보표(이원목적분류표)를 만든다. 문항·정답·문항정보표가 필요한 평가는 이 스킬이 맡고, 수업 중에 쓰는 한 장짜리 형성평가지·복습지는 worksheet 스킬이 맡는다. 총 문항 수, 몇 지선다, 서답형·서술형 문항 수를 교사에게 확인하고, 모든 문항을 직접 풀어 정답을 검증한다. 결과는 한글(hwpx) 문제지(2단 편집 가능)·정답 및 채점기준·문항정보표로 내고, 학교 양식(hwpx)을 주면 그 파일에 내용을 채운다. "문제 내 줘", "시험 문제", "형성평가", "단원평가", "중간고사", "기말고사", "지필평가 출제", "서술형 문항", "문항정보표", "이원목적분류표"라고 할 때 사용. 대화가 "문항:"으로 시작하거나 "문항 스킬"이라고 부르면 이 스킬을 쓴다.
---
Read this file and every file under references/ as UTF-8 (Get-Content -Encoding UTF8); if the Korean text looks broken, re-read it that way before anything else. Rules that hold even if it stays broken: the deliverable is .hwpx files, never chat text only (unless the teacher asked for text only): fill assets/exam_form.hwpx with `python scripts/fill_exam.py`, make the answer key and the item table with `python scripts/make_hwpx.py`, run `python scripts/make_hwpx.py --check FILE.hwpx` on every file, and answer only after all files exist and pass; if a script fails, report its error and stop instead of building the file another way; never invent achievement standard codes or sources; answer in Korean.

# 평가 문항 출제

**스크립트가 실행되지 않거나 실패하면 다른 방법으로 파일을 만들지 않는다.** 오류를 그대로 알리고 교사가 할 수 있는 해결책을 안내한 뒤 멈춘다(`references/script-failure.md`).

**결과 파일을 실제로 만든 뒤에 답한다.** 파일 없이 채팅 글로만 답하지 않는다(교사가 글만 원한다고 말한 경우는 예외).

성취기준에 맞는 문항을 출제하고, 정답을 직접 풀어 검증한 뒤, 문제지와 정답지와 문항정보표를 만든다.

**표준은 학교 정기시험 원안지다.** 형성평가·단원평가도 원안지 양식과 같은 형식(머리 표, 2단, 문항 틀, 정렬)과 같은 검토(정답 검증, 문항 간 단서 검토, 문항정보표)를 거친다. 한 장짜리 간이 평가지 꼴로 낮추지 않는다. 정렬과 배치는 `references/exam-layout.md`를 따른다.

**교사에게 하는 안내·질문·설명은 모두 한국어로 쓴다.** (작업 중 도구 출력이 영어여도 답변은 한국어)
**답변 순서는 `references/answer-order.md`를 따른다.** (작업 중 설명 문장을 답변 맨 위에 쓰지 않는다)

**첫 응답 맨 위에 책임을 안내한다.** 대화에서 한 번, 질문 없이 진행할 때도 답변 맨 위에 아래 문구를 줄이지 않고 그대로 쓴다.

> AI가 만드는 것은 초안입니다. 검토와 최종 제출은 선생님의 몫입니다.
> 평가 자료의 오류는 학생의 성적에 바로 영향을 줍니다. 문항, 정답, 배점, 채점 기준을 직접 확인한 뒤 학교 절차에 따라 제출해 주세요.

**목록 제목은 고정한다.** "기본값으로 정한 내용", "확인 필요"를 그대로 쓰고 "제가 정한 기본값", "확인할 것"처럼 바꾸지 않는다. 정기시험 보안 안내는 책임 안내 바로 아래, 기본값 목록 앞에 둔다.

**교과서 파일을 받으면 범위부터 묻는다.** 교과서 PDF가 첨부되면 "교과서 몇 쪽부터 몇 쪽까지 출제할까요?"라고 묻고, 답을 받은 뒤 시작한다. 교사가 이미 범위를 말했으면 묻지 않는다. 쪽 번호는 PDF 쪽수가 아니라 교과서에 인쇄된 쪽 번호로 맞춘다. 질문 없이 진행할 때는 첨부 파일 전체를 범위로 잡고 "기본값으로 정한 내용"에 적는다.
**정기시험이면 첫 응답에서 보안을 안내한다.** 진행은 막지 않는다. "정기시험 문항은 학교 평가 보안 규정을 따릅니다. 경기·부산처럼 평가 파일의 네트워크·메신저·이메일 전송이나 반출을 제한하는 시·도가 있습니다. 생성형 AI에 시험 문항을 넣어도 되는지는 학교 규정과 교육청 지침을 먼저 확인해 주세요. 학생 이름 같은 개인정보는 넣지 말아 주세요."

## 참고 자료

참고 문서는 필요한 때만 읽고, 읽을 때는 UTF-8로 읽는다(Get-Content -Encoding UTF8).

- `references/school-levels.md`: 학교급별 평가 체계
- `references/curriculum-lookup.md`, `references/curriculum/`: 성취기준 찾는 절차와 데이터 (색인은 `references/curriculum/2022/INDEX.md`)
  **교육과정 도구가 보이면 번들 자료보다 먼저 쓴다.** 도구 이름은 에이전트에 따라 `search_curriculum`, `teachwright.search_curriculum`, `mcp__teachwright__search_curriculum`처럼 보일 수 있고, 이름 끝이 같으면 같은 도구다(`references/curriculum-lookup.md`).
- 교사 프로필, 교육과정 판별, 문항 품질 점검표, 수준 진술 표, 정렬 점검표, hwpx 생성기, 양식 채우기(`references/form-fill.md`, `references/exam-form-fill.md`), 시험지 정렬(`references/exam-layout.md`), 원안지가 아닌 문제지 문서의 쓰임은 `references/item-writing-rules.md`의 "참고 자료 목록"에 있다.
- `references/item-patterns/`: 교과별 문항 패턴. 어떤 파일을 언제 읽는지는 `references/item-writing-rules.md`의 "참고 자료 더"에 있다.
- `references/item-writing-rules.md`: 4절 출제 세부 규칙(자료로 묻기, 선택형, 서술형·논술형, 배열, 그림과 지문), 문항정보표 행동 영역 목록
- `references/exam-composition.md`: 형성평가·단원평가 기본 구성과 11~2월 학년도 질문
- `references/exam-file-making.md`: 문제지 파일 만들기 세부(원안지 채우기, 선지 틀, 머리·꼬리, 정답 정리표 구성, 학교 양식)

## 1. 한 번에 요청하기

**문항 구성은 반드시 교사에게 묻는다.** 묻는 때는 용도에 따라 다르다. `[교사 프로필]`에 있는 정보는 다시 묻지 않는다.
- **정기시험**: 만들기 전에 아래 문구로 문항 구성을 묻는다. 학교급별 기본값은 예시로만 보여 준다.
- **형성평가·단원평가**: "문항: 중2 수학 일차함수 형성평가"처럼 한 줄 요청이면 아래 "형성평가·단원평가 기본 구성"으로 초안을 먼저 만들고, 답변 맨 위(책임 안내 바로 아래)에 쓴 구성(총 문항, 유형별 수, 지선다, 배점)을 밝히고 바꿀 값을 묻는다. 교사가 구성을 말했으면 그 값을 쓴다.
- 용도를 알 수 없으면 아래 문구로 묻는다.
- 질문 없이 진행해 달라고 할 때는 아래 학교급 기본값(형성평가·단원평가는 기본 구성 표)을 쓰고 "기본값으로 정한 내용"에 적는다.

```
문항을 출제하기 위해 알려 주세요.

1. 학년, 교과, 용도(형성평가·단원평가·정기시험), 출제 범위 (교과서 쪽 PDF나 수업 자료가 있으면 함께)
2. 문항 구성: 총 ○문항 = 선택형 ○문항(○지선다) + 서답형 ○문항 + 서술형 ○문항, 배점 또는 총점
3. 정기시험이면 학교 시험지 양식 파일
```

교사가 올린 양식이 hwp 파일이면 "한글에서 hwpx로 저장해 다시 올려 주세요"라고 안내한다. 난이도 분포(어려움 20% / 보통 60% / 쉬움 20%)와 시험지 편집(2단)은 묻지 않고 기본값으로 두며, 교사가 말하면 그 값을 쓴다. 묻지 않고 정한 값은 답변 맨 위 "기본값으로 정한 내용"에 적는다.

11~2월이고 교사가 학년도를 말하지 않았으면 학년도 질문을 첫 응답 목록 맨 앞 번호로 넣는다(`references/curriculum-transition.md` 판별 절차 1번, 교육과정이 두 학년도에 같아도 묻는다). 한 줄 요청이면 기본값 목록 아래 질문의 맨 앞에 두고, 초안은 11~12월은 이번 학년도, 1~2월은 다음 학년도로 만들어 "기본값으로 정한 내용"에 적는다. 세부는 `references/exam-composition.md`를 따른다.

질문 아래에 학교급 기본값을 예시로 덧붙인다.

학교급 기본값 표와 한 줄 요청 초안의 구성은 `references/exam-composition.md`의 "학교급 기본값 표"를 따른다.

**질문 없이 진행해 달라고 할 때.** 교사가 "질문하지 말고", "알아서 끝까지"처럼 바로 결과를 원하면 묻고 확인받는 단계를 건너뛴다. 이 경우에도 지어내지 않는다.
- 빠진 값은 이 스킬의 기본값(학교급 기본값 포함)으로 채운다. 핵심 수치도 같다.
- 답변 맨 위(책임 안내 바로 아래)에 "기본값으로 정한 내용"을 목록으로 적는다.
- 확인이 필요한 사실은 문서에 `[확인 필요]`로 두고, 답변 맨 아래 "확인 필요" 목록에 모은다. 목록의 항목도 `[확인 필요]`로 시작해 문서의 자리와 짝을 맞춘다 (예: "- [확인 필요] 학교 이름: 문제지 꼬리말에 ○○중학교로 둠").

## 2. 성취기준과 범위

- `references/curriculum-transition.md`로 적용 교육과정을 판별해 문항정보표에 적는다.
- 성취기준은 교사가 준 것을 쓴다. **주지 않았으면 출제 전에 반드시 `references/curriculum-lookup.md` 절차로 출제 범위의 성취기준을 찾아** 문항정보표에 넣는다. 데이터베이스에도 없을 때만 `[확인 필요]`로 둔다. 성취기준 문장과 코드를 기억으로 쓰지 않는다.
- 교과서 PDF나 수업 자료를 받았으면 **그 범위 안에서만** 출제한다.

## 3. 문항정보표 먼저 (단원평가, 정기시험)

출제 전에 표를 보여 주고 확인받는다. 확인받는 때와 방법은 `references/item-writing-rules.md`의 "5절·6절 요약 줄"을 따른다.

문항정보표의 열과 예시, 학교 양식, 내용 영역·행동 영역·난이도 표기, 더하는 열, 분포 점검은 `references/exam-composition.md`의 "문항정보표 예시와 칸 규칙"을 읽고 따른다.

## 4. 출제

문항을 쓰기 전에 `references/item-writing-rules.md`를 반드시 읽고 따른다(자료로 묻기, 선택형, 서답형, 서술형·논술형, 문항 수준과 배열, 학교급별, 그림과 지문). 어기면 안 되는 규칙만 아래에 줄여 둔다.

- 문학 작품, 신문 기사 등 저작권이 있는 긴 지문은 **교사가 제공한 것만** 쓴다. 기억에 의존해 원문을 옮기지 않는다.
- 가상 자료, 대화 장면, 선택형 기호·선지, 부정형 문두, 서답형 허용 답은 `references/item-writing-rules.md`의 "4절 출제 요점"을 따른다.
- **문항 간 단서 차단 (가장 중요, 절대 금지)**: 한 문항의 문두, 자료, <보기>, 선지가 다른 문항의 정답이나 정답의 근거를 알려 주거나 좁혀 주지 않게 한다(서답형, 서술형 하위 문항, 공통 지문 문항도 같다). 다 쓴 뒤 5절 6번대로 모든 문항 쌍을 대조한다.

## 5. 정답 검증 (반드시)

1. **모든 문항을 직접 푼다.** 계산 문항은 코드 실행이 가능하면 계산해서 확인한다.
2. 선택형은 선지마다 근거를 한 줄씩 쓴다. 정답은 왜 맞는지, 오답은 왜 틀린지 적는다. 까닭을 못 대면 문항을 고친다. 이 근거는 문항별 해설에 넣는다.
3. 문항의 조건과 전제를 답에 대입해 성립하는지 본다.
4. `references/checklists/item-quality.md`의 공통, 선택형, 서술형·논술형 항목을 문항마다 점검한다.

5. `references/checklists/curriculum-alignment.md`의 C2, C5, C8로 범위 밖 출제와 문항 유형이 성취기준의 수행을 끌어내는지 본다. 고치는 법과 교육과정 도구 점검(`check_alignment`, `check_document`)은 `references/item-writing-rules.md`의 "5절 5번 본문"을 따른다.

5~7. 범위 밖 출제 점검(C2, C5), 시험지 전체 점검(문항 간 단서, 정답을 가린 검토), 고친 문항 기록은 `references/item-writing-rules.md`의 "5절·6절 요약 줄"과 "5절 6항 세부"를 읽고 그대로 한다.

## 6. 파일 만들기

한글(hwpx) 파일을 만든다. 단원평가·정기시험은 4개(문제지 원안지, 문제지 학생용, 정답및채점기준, 문항정보표), 형성평가는 문항정보표를 뺀 3개다 (교사가 원하면 4개).

파일별 만드는 법(원안지는 학교 양식이 없으면 기본 양식 `assets/exam_form.hwpx`를 `scripts/fill_exam.py`로 채움, 정답및채점기준·문항정보표는 `scripts/make_hwpx.py`의 `"page": "sheet"`)과 칸 너비는 `references/exam-file-making.md`의 "파일별 만드는 법 표"를 따른다.

`make_hwpx.py`가 줄바꿈 알림을 내면 `references/exam-file-making.md`의 "줄바꿈 알림"을 따른다.

**편집 용지(고정).** 문제지는 원안지의 용지(A4, 2단)를 그대로 쓰고 `make_hwpx.py`로 짜는 문서는 `"page": "sheet"`를 쓴다. 여백을 따로 넓히거나 `margins`로 바꾸지 않는다. 학교 양식은 양식의 용지를 그대로 둔다. 자세한 값은 `references/exam-file-making.md`의 "편집 용지"를 본다.

### 기본 문제지: 원안지 채우기

학교 문제지 양식이 없을 때 기본 원안지를 채우는 법은 `references/exam-file-making.md`와 `references/item-writing-rules.md`의 "5절·6절 요약 줄"을 따른다.

```
python scripts/fill_exam.py assets/exam_form.hwpx 지시.json 문제지_원안지.hwpx
python scripts/fill_exam.py assets/exam_form.hwpx 지시.json 문제지_학생용.hwpx --student
```

**만든 뒤 확인(반드시).** 파일을 모두 만든 뒤 파일마다 `python scripts/make_hwpx.py --check 파일.hwpx`를 돌려 "통과"를 받는다. 통과하지 못한 파일은 고쳐 다시 만들고, 고칠 수 없으면 `references/script-failure.md`대로 알린다. 7절의 "만든 파일 목록"에는 검사를 통과한 파일만 적는다. 파일 없이 문항을 채팅 글로만 내지 않는다(교사가 글만 원한 경우는 예외).

`fill_exam.py` 알림 처리, `answer`·`points`, 모르는 값, 쪽 수는 `references/exam-file-making.md`의 "원안지 채우기 요점"을 따른다.

**원안지가 아닌 문제지** (교사가 원안지가 아닌 꼴을 따로 원할 때, 원안지에 맞는 틀이 없을 때만): `references/exam-paper-plain.md`대로 `scripts/make_hwpx.py`로 짠다. 머리 표, 신원 표, 단 편집, 쪽 번호, 문항 작성 규칙이 그 문서에 있다. 그때도 양식이 없으면 묻지 않고 2단을 기본값으로 쓴다(정기시험·단원평가·형성평가 모두).

- 표 안 글자와 지시문은 기본으로 가운데 정렬한다(학교 양식이 있으면 양식이 우선). 분수·수식은 `{{2/3}}`처럼 `{{ }}`로 감싸고 한글 수식 문법을 쓴다(`\frac` 금지). `references/equations.md`를 따르고, 수식이 든 칸은 넓게 잡는다.
- 학교 시험지 양식을 받았을 때는 `references/exam-file-making.md`의 "학교 시험지 양식"을 읽고 따른다.

- 결과물은 한글 hwpx로 낸다. 학교는 워드를 쓰지 않으므로 .docx로 만들지 않고, hwp가 아니라 hwpx로 저장한다.

단원 결과물을 다 만든 뒤 교사가 원하면 근거 사슬 보고서를 만든다: `references/evidence-chain.md`.

## 7. 출력 순서

`references/answer-order.md`를 따른다. 책임 안내와 "기본값으로 정한 내용"이 맨 위에 오고, 기본값 목록에 쓴 구성은 아래 1번에서 다시 쓰지 않는다. 아래 번호는 본문 자리의 순서다.

1. 문항 구성 요약 (총 문항 수, 유형별 문항 수, 배점 합계, 난이도 분포)
2. 문항 미리보기
3. 검증 결과 (고친 문항이 있을 때), 최종 정답 번호 분포
4. 만든 파일 목록 (6절의 `--check`를 통과한 파일)
5. 쪽 수 안내: "한글에서 열어 쪽 수와 단 나뉨, 문항이 쪽이나 단을 넘지 않는지 확인하고 '총 ○쪽'을 채워 주세요." (정기시험 머리 표를 쓸 때)
6. 정기시험일 때만 한 줄 안내: "최종 검토는 교과협의회 절차에 따라 진행해 주세요."
7. 정기시험일 때 `references/checklists/item-quality.md`의 "사람 확인 목록"을 적는다. AI가 확인할 수 없는 일이다.
8. 확인 필요 (맨 아래. 문서에 `[확인 필요]`로 둔 자리와 확인받지 못한 값을 모은다. 없으면 뺀다)

**출제 뒤 질문.** 정답 수정, 정답 없음, 채점기준 변경, 유출을 물으면 출제 교사가 혼자 정할 수 없고 교과협의회와 학업성적관리위원회 절차를 거친다고 먼저 알린다. 시·도 규정을 확인해 달라고 한다.

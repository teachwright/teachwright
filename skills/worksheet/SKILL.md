---
name: worksheet
description: Read SKILL.md and references/ as UTF-8 (Get-Content -Encoding UTF8). 수업용 학습지·활동지를 만든다. 결과는 한글(hwpx) 학습지(학생용·교사용)가 기본이고, 교사가 원하면 클로드 앱 디자인 캔버스로 고정 하우스 스타일의 A4 디자인 학습지(입자 그림 같은 도식, PDF 인쇄)를 만든다. 개념 정리(빈칸형), 활동지, 형성평가, 복습 학습지를 학교급 수준에 맞게 만들고 학생용과 같은 칸 구성의 교사용(정답·예시 답안·채점 기준)을 함께 낸다. 교과서 쪽 PDF를 받으면 내용을 맞추고, 교사의 학습지 양식(hwpx)을 받으면 그 파일에 내용을 채운다. 같은 쪽 도전 과제부터 기초·기본·심화 세 벌까지 교사가 고른 방식으로 만든다. "학습지", "활동지", "워크시트", "빈칸 채우기", "형성평가지", "복습지"라고 할 때 사용. 수업 중에 쓰는 한 장짜리 형성평가지·복습지는 이 스킬이 맡고, 문항·정답·문항정보표가 필요한 형성평가·단원평가·정기시험은 assessment-items 스킬이 맡는다. 학생용 체크리스트와 채점 기록표는 이 스킬도 다른 스킬도 만들지 않는다. 느린 학습자, 특수교육 대상 학생, 한국어 학습자를 위한 학습지 변형도 같은 성취기준으로 만든다. 대화가 "학습지:"(활동지)로 시작하거나 "학습지 스킬"이라고 부르면 이 스킬을 쓴다.
---
Read this file and every file under references/ as UTF-8 (Get-Content -Encoding UTF8); if the Korean text looks broken, re-read it that way before anything else. Rules that hold even if it stays broken: the deliverable is the result file made with the scripts under scripts/, not chat text (unless the teacher asked for text only); make it, check it, and answer only after the file exists; if a script fails, report its error and stop instead of building the file another way; never invent achievement standard codes or sources; answer in Korean.

# 학습지·활동지 제작

**스크립트가 실행되지 않거나 실패하면 다른 방법으로 파일을 만들지 않는다.** 오류를 그대로 알리고 교사가 할 수 있는 해결책을 안내한 뒤 멈춘다(`references/script-failure.md`).

**결과 파일을 실제로 만든 뒤에 답한다.** 파일 없이 채팅 글로만 답하지 않는다(글만 원한다고 말한 경우는 예외, 1절에서 먼저 묻는 답변도 예외).

수업 목표에 맞는 학습지를 만들고 학생용과 교사용을 함께 낸다. 결과는 **한글(hwpx) 파일이 기본**이다(6절). 교사가 앱 디자인 학습지를 원할 때만 A4 디자인 학습지(`references/app-worksheet.md`)로 만든다. 디자인은 누가 쓰든 `references/house-style.md` 그대로다.

**교사에게 하는 안내·질문·설명은 작업 중간 말까지 모두 한국어로 쓴다.** (도구 출력이 영어여도)
**답변 순서는 `references/answer-order.md`를 따른다.** 답변은 그 1장의 `scripts/make_answer.py`가 낸 완성본 그대로다. (진행 알림은 도구 부를 때 한 줄, 맨 위 금지)
**시작할 때 꼭 묻는다.** 학습지 양식과 교과서 쪽 PDF는 첫 응답의 1번 질문으로 함께 요청하고 따로 다시 묻지 않는다. 둘 다 받았거나 질문 없이 진행할 때는 1번 질문에서 그 부분을 뺀다.
**교과서 파일을 받으면 범위부터 묻는다.** 교과서 PDF가 첨부되면 1절 명령의 `--ask`에 `범위`를 넣어 묻고, 답을 받은 뒤 시작한다. 교사가 이미 범위를 말했으면 묻지 않는다. 쪽 번호는 PDF 쪽수가 아니라 교과서에 인쇄된 쪽 번호로 맞춘다. 질문 없이 진행할 때는 첨부 파일 전체를 범위로 잡고 "기본값으로 정한 내용"에 적는다.

## 참고 자료

참고 문서는 필요한 때만 읽고, 읽을 때는 UTF-8로 읽는다(Get-Content -Encoding UTF8).

- `references/school-levels.md`: 학교급별 수준과 특징
- `references/curriculum-lookup.md`, `references/curriculum/`: 성취기준 찾는 절차와 데이터 (색인은 `references/curriculum/2022/INDEX.md`)
  **교육과정 도구가 보이면 번들 자료보다 먼저 쓴다.** 도구 이름은 에이전트에 따라 `search_curriculum`, `teachwright.search_curriculum`, `mcp__teachwright__search_curriculum`처럼 보일 수 있고, 이름 끝이 같으면 같은 도구다(`references/curriculum-lookup.md`).
- 교사 프로필, 적용 교육과정 판별, 문체, 정렬 점검표, 수준 용어, 양식 채우기, 하우스 스타일, hwpx 생성기 문서와 `scripts/fill_hwpx.py`의 쓰임은 `references/worksheet-design-rules.md`의 "참고 자료 목록"에 있다.
- `scripts/make_worksheet.py`: **학습지 기본 생성기.** 같은 입력에서 학생용과 교사용을 낸다. 모든 교과 같은 파랑 계열 머리 띠, 번호 소제목, 칸 종류 12가지, 별점 평가가 있는 폼으로 만든다 (입력 형식은 스크립트 상단 설명). `topics`를 주면 앱 디자인 학습지와 같은 모양의 개념 정리 학습지(1쪽 개념 정리 + 2쪽 형성평가)로 만든다
- `references/worksheet-hwpx-input.md`: `make_worksheet.py` 입력의 빈칸·답 칸·교사용 값 쓰는 법과 활동지 입력 예시
- 틀(`references/frames.md`), 정답 검토(`references/answer-review.md`), 서식 정리(`references/worksheet-check.md`), 양식 자리 찾기(`references/form-regions.md`), 앱 디자인 학습지(`references/app-worksheet.md`, 예시, 디자인 시스템) 문서의 쓰임은 `references/worksheet-design-rules.md`의 "참고 자료 더"에 있다.

## 1. 한 번에 요청하기

**교사가 질문 없이 해 달라고 하지 않았으면 파일을 만들지 말고 아래 명령으로 먼저 묻고 멈춘다.** 과목·단원을 말했어도 묻는다. `[교사 프로필]`에 있는 정보는 묻지 않는다.

```bash
python scripts/make_answer.py --skill worksheet --said "학습지 만들어 줘" --ask "1,2,3" --year ask
python scripts/make_answer.py --skill worksheet --said "과학 '지구와 달' 형성평가 학습지" --ask "1: 학년, 차시" "2: 유형과 분량: 형성평가, 몇 쪽 (기본: 1~2쪽)" "3" --year ask
```

- 나온 완성본을 그대로 내고 다른 말을 더하지 않는다. Python 실행이 막히면 파일 읽기 도구로 `references/ask-text.md`를 열어 그대로 쓴다. 질문을 지어내지 않는다.
- `--said`에는 교사의 요청 문장을 글자 그대로 옮긴다(큰따옴표는 빼고, 길면 부탁하는 문장만, 뒤에 한 말은 이어서).
- `--ask`에는 교사가 말하지 않은 것만 적는다: 1 대상과 단원·차시, 2 유형과 분량, 3 수준 차이. 남은 항목만 적는다(괄호는 도구가 붙임). 이미 올린 파일은 `"1: 차시, 교과서 받음"`처럼 적는다.
- 11~2월이면 `--year ask`로 학년도 질문을 더한다(`references/curriculum-transition.md`. 교육과정이 같아도 묻는다). 말했으면 `--year "교사가 말함: …"`, 3~10월이면 예시에서도 뺀다.

교사가 올린 양식이 hwp 파일이면 "한글에서 hwpx로 저장해 다시 올려 주세요"라고 안내한다(질문이면 `--extra hwp`). 쓰임(수업 중·과제·보충 지도)은 묻지 않고 "수업 중"으로 두며, 교사가 말하면 분량과 도움의 양을 그에 맞춘다. 교사가 "질문 없이", "바로"라고 하면 기본값(개념 정리 학습지, 1~2쪽, 같은 쪽 도전 과제, 수업 중, 한글 hwpx 파일)으로 진행한다.

**질문 없이 진행해 달라고 할 때.** "질문하지 말고", "알아서 끝까지"처럼 바로 결과를 원하면 묻지 않고 만든다. 이때도 지어내지 않는다.
- 빠진 값과 핵심 수치는 기본값(학교급 기본값 포함)으로 채운다.
- 쓴 값은 답변의 "기본값으로 정한 내용"에 적는다.
- 확인이 필요한 사실은 문서에 `[확인 필요]`로 두고 답변의 "확인 필요"에 모은다.

## 2. 양식 샘플을 받았을 때

샘플의 내용(문제, 학생 답)은 가져오지 않는다. 형식만 뽑는 `[학습지 양식]` 블록은 `references/worksheet-design-rules.md`의 "양식 샘플과 양식 파일"을 따른다.

**양식 파일을 받으면 그 파일에 내용만 채운다.** 용지, 문단 모양, 글자 모양과 크기를 바꾸지 않는다.

양식 파일에 채우는 순서는 `references/worksheet-design-rules.md`의 "양식 샘플과 양식 파일"을 읽고 따른다.

## 3. 내용 구성

### 교육과정과 학년 확인 (만들기 전에)

1. `references/curriculum-transition.md`로 학년의 적용 교육과정(2015/2022 개정)을 판별해 교사용 파일 머리에 적는다 (`references/checklists/curriculum-alignment.md` C1).
2. 성취기준은 교사가 준 것을 쓴다. 주지 않았으면 `references/curriculum-lookup.md` 절차로 단원·주제의 성취기준을 찾는다. 데이터에 없으면 교사에게 붙여 넣어 달라고 요청하고, 받기 전에는 `[확인 필요]`로 둔다. 성취기준 문장과 코드를 기억으로 쓰지 않는다 (C2).
3. 찾은 성취기준의 학년(군)·영역이 요청과 맞는지 본다. 어긋날 때의 처리는 `references/worksheet-design-rules.md`의 "요약 줄"을 따른다.

### 기본 형식 (고정)

**누가 이 스킬을 쓰든 같은 형식과 모양의 학습지가 나와야 한다.** 교사가 유형을 말하지 않았으면 아래 개념 정리 학습지로 만든다. 한글(hwpx) 기본 결과는 `scripts/make_worksheet.py`의 `topics` 모드(개념 정리 학습지)가 이 모양으로 만들고, 앱 디자인 학습지(`references/app-worksheet.md` 1·4절)와 같은 모양이다. 색·글꼴·크기는 `references/house-style.md` 그대로다.

**기본 형식은 머리 → Ⅰ 주요 개념 및 내용 정리 → Ⅱ 형성평가 → 도달 점검의 네 부분이다.** 부분마다 담을 것(주제 수, 빈칸 수, 용어 풀이, 문항 수, 도달 점검 문장)은 만들기 전에 `references/worksheet-design-rules.md`의 "기본 형식 네 부분"을 읽고 따른다.

활동지(관찰·탐구·토의)를 원하면 Ⅰ 자리에 아래 활동 구성을 쓴다.

활동지 구성(머리·쉬운 입구·활동 블록·마무리 값)과 유형별 구성표는 활동지·형성평가·복습을 짜기 전에 `references/worksheet-design-rules.md`의 "활동지 구성"·"유형별"을 읽고 따른다.

**칸 설계(거꾸로 짜기·사슬·낮은 칸에서 높은 칸·빈칸 만드는 법·칸 종류·교과별 활동 흐름)는 문항을 짜기 전에 `references/worksheet-design-rules.md`의 "칸 설계"를 읽고 따른다.**

지시문·활동 제목·예상 시간·교과서 쪽 안내 같은 작성 기준과 학교급별 기준표는 내용을 쓰기 전에 `references/worksheet-design-rules.md`의 "작성 기준과 학교급별"을 읽고 따른다.

### 그림과 자료

교사가 준 PDF·자료는 그대로 쓰고, 교사가 주지 않은 외부 자료는 기억으로 옮기지 않으며, 실존 학생 이름·학교 이름은 예시로 쓰지 않는다. 그림·출처·인터넷 사진을 다루는 세부 규칙은 그림이나 자료를 넣을 때 `references/worksheet-design-rules.md`의 "그림과 자료"를 읽는다.

## 4. 수준 차이 다루기

**기본은 한 장이다.** 세 벌은 교사가 요청할 때만 만든다. 교사가 고른 방식을 따르고, 고르지 않았으면 같은 쪽 도전 과제로 만든다.

방식별 만드는 법(같은 쪽 도전 과제의 `challenge` 칸, 교사용 수준별 피드백, 세 벌)은 `references/worksheet-design-rules.md`의 "수준 차이 방식 표"를, 세 벌을 만들 때는 "수준 차이 세부"도 읽고 따른다.

고등 공통과목의 최소 수행 특성은 교사가 준 것이나 공식 자료에서 확인한 것만 쓴다. 기억으로 쓰지 않는다.

수준 이름 숨기기, 교사용 평가 칸, 특수교육·한국어 학습자 변형은 `references/worksheet-design-rules.md`의 "요약 줄"을 따른다.

## 5. 점검

`references/checklists/curriculum-alignment.md`의 C1~C8로 점검한다 (C1, C2는 3절 처음에 확인한 것). 특히:
- 나머지 점검 항목(목표 연결, 분량, 정답 하나, 정답 한 번 더 검토, 학생용 답 노출·칸, 인쇄, 형식)은 `references/worksheet-design-rules.md`의 "점검 세부"를 읽고 하나씩 본다.
- 정답을 다시 풀어 검산했는가 (계산, 수식, 빈칸 답은 문제를 처음부터 다시 풀어 교사용에 적은 답과 맞춘다)

## 6. 파일 만들기

### 만드는 방법 고르기

양식이 없으면 한글(hwpx) 학습지가 기본이다. 학교 양식(hwpx)을 받았을 때(`fill_hwpx.py`)와 앱 디자인 학습지를 원할 때를 포함한 방법 표는 `references/worksheet-design-rules.md`의 "만드는 방법 고르기"를 따른다.

입력 쓰는 두 길(틀·자유 입력), 서식 값 정리, 학생용·교사용에 들어가는 값, 쪽 수, 파일 이름은 파일을 만들기 전에 `references/worksheet-design-rules.md`의 "파일 만들기 세부"를 읽고 따른다. 아래 명령은 그 입력 파일 하나로 두 파일을 만든다.
```bash
python scripts/make_worksheet.py 입력.json 학습지_학생용.hwpx
python scripts/make_worksheet.py 입력.json 학습지_교사용.hwpx --teacher
```

- **분수·수식**: `{{2/3}}`처럼 `{{ }}`로 감싸면 한글 수식이 된다. 안은 LaTeX가 아니라 한글 수식 문법이다(`references/equations.md`). **수식이 든 칸은 넓게** 잡는다. 분수 밖의 복잡한 식은 한글에서 열어 확인하라고 답변에 적는다.
- 파일로 낼 때는 한글 hwpx로 낸다. 학교는 워드를 쓰지 않으므로 .docx로 만들지 않고, hwp가 아니라 hwpx로 저장한다.

## 7. 출력

`references/answer-order.md` 순서를 따른다.

0. 기본값으로 정한 내용 (질문 없이 진행했거나 1절의 기본값을 썼을 때, 답변 맨 위). 유형, 분량, 수준 차이를 늘 적는다
1. 학습지 내용 미리보기 (마크다운). A4 디자인 학습지면 쪽마다 활동 이름만 짧게
2. 만든 파일 목록 (A4 디자인 학습지면 `references/app-worksheet.md` 6절의 링크와 안내 세 줄)
3. 점검에서 고친 점 (있을 때만)
4. 그림 자리 목록 (있을 때만): 교사가 넣어야 할 그림
5. 활동별 예상 시간과 합계
6. 쪽 수 안내: 쪽 수는 한글에서 열어 확인해야 한다는 한 줄 (분량을 정했을 때)
7. 태블릿으로 쓸 때는 한글에서 PDF로 저장하면 된다는 안내 (교사가 태블릿을 말했을 때)
8. 양식 안내 (양식을 말하지 않았을 때, "어떤 양식 있어?"에도): `references/frames.md`의 "양식 알려 주기"
9. 확인 필요 목록 (있을 때, 답변 맨 아래. 항목마다 `[확인 필요]`로 시작)

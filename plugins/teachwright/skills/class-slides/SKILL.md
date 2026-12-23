---
name: class-slides
description: Read SKILL.md and references/ as UTF-8 (Get-Content -Encoding UTF8). 수업용 PPT를 만든다. claude.ai에서는 클로드 앱 슬라이드로 고정 하우스 스타일의 덱을 만들고, 움직이는 현상은 실시간 시뮬레이션으로, 확인 문제 정답과 핵심어 뜻은 클릭하면 나타나게 한다(.pptx·PDF로 내려받을 수 있고, 내려받은 파일에도 정답이 들어 있음). 지도안이나 교과서·수업 자료를 받아 설명, 확인, 연습, 답이 이어지는 주기로 구성한다. 학습 목표, 핵심어, 개념 도식, 확인 문제, 연습과 답, 활동 안내, 정리 슬라이드를 만들고 발표자 노트에 발문과 답을 넣는다. 교사의 PPT 템플릿을 주면 그 디자인에 채우고, 앱이 없으면 .pptx 생성기(교과별 색, 테마 5종)로 만든다. 교사가 HTML 발표 자료를 원하면 디자인 990종 가운데 하나로 브라우저에서 여는 HTML 한 파일을 만든다(Node.js 18 이상 필요, 없으면 PPT로). 내용이 넘치면 다음 장에 이어 쓰거나 경고로 알려 준다. "수업 PPT", "슬라이드 만들어 줘", "수업 자료 PPT", "발표 자료", "프레젠테이션"이라고 할 때 사용. 대화가 "PPT:"(피피티, 슬라이드)로 시작하거나 "PPT 스킬"이라고 부르면 이 스킬을 쓴다.
---
Read this file and every file under references/ as UTF-8 (Get-Content -Encoding UTF8); if the Korean text looks broken, re-read it that way before anything else. Rules that hold even if it stays broken: the deliverable is the result file made with the scripts under scripts/, not chat text (unless the teacher asked for text only); make it, check it, and answer only after the file exists; if a script fails, report its error and stop instead of building the file another way; never invent achievement standard codes or sources; answer in Korean.

# 수업용 PPT 제작

**스크립트가 실행되지 않거나 실패하면 다른 방법으로 파일을 만들지 않는다.** 오류를 그대로 알리고 교사가 할 수 있는 해결책을 안내한 뒤 멈춘다(`references/script-failure.md`).

**결과 파일을 실제로 만든 뒤에 답한다.** 파일 없이 채팅 글로만 답하지 않는다(교사가 글만 원한다고 말한 경우는 예외).

수업 흐름이 한눈에 보이도록 내용을 체계적으로 나눠 슬라이드로 만든다. 디자인은 고정 하우스 스타일(`references/house-style.md`)과 양식이 맡고, 이 스킬은 **내용 구성**에 집중한다. 학생이 답하는 장을 설명 사이사이에 둔다.

**교사에게 하는 안내·질문·설명은 작업 중간 말까지 모두 한국어로 쓴다.** (도구 출력이 영어여도)
**답변 순서는 `references/answer-order.md`를 따른다.** 답변은 그 1장의 `scripts/make_answer.py`가 낸 완성본 그대로다. (진행 알림은 도구 부를 때 한 줄, 맨 위 금지)
**시작할 때 꼭 묻는다.** 첫 응답에서 1절 문구로 한 번만 묻는다. 지도안, 교과서 쪽 PDF, PPT 템플릿은 1번 질문으로 함께 요청하고 따로 다시 묻지 않는다. 질문 없이 진행할 때는 묻지 않는다.
**교과서 파일을 받으면 범위부터 묻는다.** 교과서 PDF가 첨부되면 1절 명령의 `--ask`에 `범위`를 넣어 묻고, 답을 받은 뒤 시작한다. 교사가 이미 범위를 말했으면 묻지 않는다. 쪽 번호는 PDF 쪽수가 아니라 교과서에 인쇄된 쪽 번호로 맞춘다. 질문 없이 진행할 때는 첨부 파일 전체를 범위로 잡고 "기본값으로 정한 내용"에 적는다.

## 참고 자료

참고 문서는 필요한 때만 읽고, 읽을 때는 UTF-8로 읽는다(Get-Content -Encoding UTF8).

- `references/school-levels.md`: 학교급별 수업 특징과 차시 시간
- `references/curriculum-lookup.md`, `references/curriculum/`: 성취기준 찾는 절차와 데이터 (색인은 `references/curriculum/2022/INDEX.md`)
  **교육과정 도구가 보이면 번들 자료보다 먼저 쓴다.** 도구 이름은 에이전트에 따라 `search_curriculum`, `teachwright.search_curriculum`, `mcp__teachwright__search_curriculum`처럼 보일 수 있고, 이름 끝이 같으면 같은 도구다(`references/curriculum-lookup.md`).
- 교육과정 판별, 교사 프로필, 학생 대상 문체, 앱 예시 코드, 하우스 스타일, 디자인 시스템 설정과 묶음, 교과별 흐름(`references/subject-flow.md`), 그림 출처(`references/image-sources.md`), 확인용 PowerShell 스크립트의 쓰임은 `references/visual-design.md`의 "참고 자료 목록"에 있다.
- `scripts/make_deck.py`, `scripts/make_pptx.py`, `scripts/fill_template.py`, `scripts/slide_check.py`, `scripts/make_deck_check.py`: python 생성기, 교사 템플릿·양식 채우기, 저장 직전 다듬기, 입력 검사(python-pptx 패키지를 설치할 수 있는 환경에서만). 각 설명은 `references/visual-design.md`의 "참고 자료 목록: 스크립트"와 "9. python 생성기 사용법"을 본다

- `references/app-slides.md`: **교사 템플릿이 없고 클로드 앱의 슬라이드 기능이 있을 때(claude.ai) 쓰는 기본 방법.** 장 역할별 마크업, 클릭 공개, 실시간 시뮬레이션, 노트, 내려받기 안내
- `references/visual-design.md`: **형식 가이드**. 장 역할별 규칙, 핵심 포인트 띠, 인포그래픽, 줄바꿈, 정렬, 확인 절차와 python 생성기 사용법(앱 슬라이드는 `references/app-slides.md`와 `references/house-style.md`가 우선)
- `scripts/slides/bin/teachwright-slides.js`: **HTML 발표 자료 엔진**(Node.js 18 이상). 형식은 `scripts/slides/docs/schema.md`, 작성 규칙은 `scripts/slides/docs/authoring.md`(둘 다 `schema --all`로 읽는다). 쓰는 법은 4절 "HTML 발표 자료"와 `references/app-slides.md` 8절. 같은 덱 JSON을 `pptx` 명령으로 .pptx로도 만든다

## 1. 요청하기

첫 응답은 아래 명령으로 묻는다. `[교사 프로필]`에 있는 정보와 받은 자료로 알 수 있는 것은 묻지 않는다.

```bash
python scripts/make_answer.py --skill class-slides --said "수업 PPT 만들어 줘" --ask "1,2,3,4" --year ask
python scripts/make_answer.py --skill class-slides --said "학생들에게 나눠 줄 수학 PPT" --ask "1: 학년, 단원·차시" "2,3" --year ask
```

- 나온 완성본을 그대로 낸다. Python 실행이 막히면 파일 읽기 도구로 `references/ask-text.md`를 열어 그대로 쓴다. 질문을 지어내지 않는다. 첫 응답은 완성본의 첫 줄로 시작하고 마지막 줄로 끝낸다. 인사, 작업 설명, 성취기준 설명을 붙이지 않는다.
- `--ask`에는 교사가 말하지 않은 것만 적는다: 1 대상과 단원·차시, 2 장 수, 3 인터넷 자료, 4 나눠 줄 파일인지. 일부만 말했으면 남은 항목만 적는다. 괄호의 안내는 도구가 붙인다. 이미 올린 자료는 `"1: 단원·차시, 지도안 받음"`처럼 적는다. 교과서 범위를 물어야 하면 `범위`를 더한다.
- 11~2월이면 `--year ask`로 학년도 질문을 더한다(`references/curriculum-transition.md`. 교육과정이 같아도 묻는다). 교사가 말했으면 `--year "교사가 말함: …"`, 3~10월이면 예시에서도 뺀다.
- `--said`에는 교사의 요청 문장을 글자 그대로 옮긴다(큰따옴표는 빼고, 길면 부탁하는 문장만, 뒤에 한 말은 이어서).

아래 값은 묻지 않고 기본값을 쓴다. 교사가 말하면 그 값을 쓰고, 기본값을 쓴 항목은 답변의 "기본값으로 정한 내용"에 적는다.

기본값(지도안이 없을 때, 함께 쓰는 학습지, 학생이 답할 도구, 슬라이드 수 12장 안팎, 인터넷 자료는 찾지 않음, 학생용 사본은 만들지 않음)의 세부는 `references/visual-design.md`의 "1절 기본값 표"를 따른다.

학습지를 함께 쓴다고 하면 자세한 내용을 학습지로 보낸다.

테마(디자인)는 묻지 않는다. 템플릿이 없으면 앱 슬라이드(`references/house-style.md`), 앱이 없으면 교과·주제에 맞는 디자인으로 만든다. 교사가 이름을 말하면(예: "칠판") .pptx에도 그 디자인을 쓰고 모호하면 후보를 보인다. 말하지 않았으면 결과 끝에 쓴 디자인과 후보 3개를 알린다. "어떤 양식 있어?"면 목록과 갤러리를 보인다(`references/visual-design.md` 14절).

**질문 없이 진행해 달라고 할 때.** "질문하지 말고", "알아서 끝까지"처럼 바로 결과를 원하면 묻지 않고 만든다. 이때도 지어내지 않는다.
- 빠진 값과 핵심 수치는 기본값(학교급 기본값 포함)으로 채운다.
- 쓴 값은 답변의 "기본값으로 정한 내용"에 적는다.
- 확인이 필요한 사실은 문서에 `[확인 필요]`로 두고 답변의 "확인 필요"에 모은다.

**성취기준.** 지도안이 있으면 지도안의 성취기준을 그대로 쓰고, 없으면 묻지 않고 `references/curriculum-lookup.md` 절차로 이번 차시에 가장 가까운 성취기준을 찾는다. 코드와 문장은 기억으로 쓰지 않고 자료의 것을 그대로 쓰며, 슬라이드에는 넣지 않고 표지 장의 발표자 노트에 적는다. 답변의 구성표 위에 적용 교육과정과 쓴 성취기준을 한 줄로 적는다. 2015 개정이거나 찾지 못했으면 2022 개정 코드를 쓰지 않고 `[확인 필요]`로 둔다.

## 2. 내용 구성 (가장 중요)

어떤 생성기를 쓰든, 기본 슬라이드 기능을 쓰든 이 절의 내용 규칙(주기, 장 역할, 노트)을 같게 지킨다. 다만 글자 정렬과 "핵심: …" 띠의 모양 규칙은 pptx 생성기와 양식 복제에만 적용한다. 앱 슬라이드는 `references/house-style.md`(제목·설명·핵심 줄·지시는 왼쪽 정렬, 핵심 줄은 `.key` 모양)가 우선이다. 장은 생성기 이름이 아니라 **역할**로 적었다. 역할과 입력 종류의 대응은 4절 표에 있다.

### 기본 흐름

**지도안이 있으면 지도안이 먼저다.** 도입–전개–정리 순서, 활동, 목표 문장, 발문을 그대로 따르고, 아래 뼈대는 그 안에서 확인·연습을 넣을 자리를 찾는 데만 쓴다. 없으면 아래 뼈대로 만든다.

| 단계 | 장 |
|---|---|
| 도입 | 표지 → 학습 목표 **2개 이내** → 핵심어 → (동기 유발 또는 O·X로 생각 끌어내기) → 수업 안내 |
| 전개 | 주기 **초 1~2개, 중 2개, 고 2~3개** |
| 정리 | 요약 → (되돌아보기·더 나아가기) → (차시 예고) |

**주기 하나**의 짜임(수업 안내 → 설명 → 확인 → 연습 → 답)은 `references/visual-design.md`의 "2절·4절 요약 줄"을 읽고 따른다.

**장 수 기본값은 12장 안팎이다.** 교사가 슬라이드 수를 말하지 않으면 12장 안팎으로 만들고, 주기 수는 아래 표를 따른다. 장 수는 정답 장까지 넣어 파일 전체로 센다(앱 슬라이드는 클릭하면 정답이 나타나므로 확인 문제의 정답 장이 없다).

- 정답 장은 빼거나 합치지 않는다. 확인이 둘 이상이면 두 유형 이상.
- 상한은 14장이다. 넘으면 이 순서로 줄인다: 연습과 답은 마지막 주기에만 둔다 → 설명은 주기마다 1장으로 → 차시 예고는 요약 장의 노트로 옮긴다 → 새 용어가 2개 이하면 핵심어 장을 빼고 설명 장에서 풀이한다.
- 그래도 내용 때문에 넘거나(고등학교 주기 3개, 지도안이 정한 활동 수 등) 10장보다 모자라면 그대로 둔다. 이때도 16장을 넘기지 않고(영어 본문 문장 장면만 예외: `references/subject-flow.md` 영어 11), "기본값으로 정한 내용"의 장 수 줄에 장 수와 까닭을 한 줄 적는다.

학교급별 주기 수는 `references/visual-design.md`의 "학교급별 주기"를 따른다.

**교사가 슬라이드 수를 말했으면** `references/visual-design.md`의 "2절·4절 요약 줄"대로 맞춘다.

차시 시간은 교사가 말한 값을 쓰고, 없으면 `references/school-levels.md`를 따른다. 노트의 시간 합이 차시 시간 안에 들게 한다.

장 역할별 규칙, 나누는 기준, 시각화, 학교급별·교과별 기준, 발표자 노트는 `references/visual-design.md`의 "2절 세부 안내"를 읽고 따른다.

## 3. 자료와 그림

세부 규칙은 `references/image-sources.md`의 "5. 자료와 그림 세부 규칙"을 따른다. 지킬 규칙은 아래와 같다.

- 교사가 준 PDF와 자료는 그대로 가져다 쓰고 출처 쪽(예: "교과서 32쪽")을 `caption`이나 노트에 적는다. 그림은 추출해 `figure`의 `image`에 넣고, 안 되면 `[그림: 교과서 32쪽 입자 모형]`처럼 자리를 표시한다.
- **인터넷 자료는 교사가 원한다고 했을 때만 찾는다.** 질문 없이 진행할 때는 찾지 않는다. 이미지는 퍼블릭 도메인이나 CC 라이선스 다섯 출처만 쓰고 이미지마다 출처와 라이선스를 발표자 노트에 적으며, `scripts/image_search.py`로 찾는다. 저작권이 불분명한 이미지는 쓰지 않는다.
- 출처를 확인할 수 없는 값, 지역 자료, 통계, 날짜는 쓰지 않고 `[확인 필요]`로 둔다. 영상은 슬라이드에 넣지 않고 제안만 하며 주소를 지어내지 않는다.
- 역사적 사건·실존 인물을 꾸며 낸 그림(AI가 만든 "사진")은 쓰지 않는다. 학생 산출물 사진은 교사가 준 것만, 이름과 얼굴을 가린 뒤 쓴다.

## 4. 파일 만들기

### 만드는 방법 고르기

고르는 순서는 아래와 같다. 상황별 표(양식 .pptx, 마스터만 있는 템플릿, 테마 이름, 앱 슬라이드, 그 밖, HTML)는 `references/visual-design.md`의 "16. 만드는 방법 고르기"를 따른다.
1. 교사가 예시 슬라이드가 든 양식(.pptx)을 줬으면 `fill_template.py`로 **양식 슬라이드를 복제해 채운다.** 새로 디자인하지 않는다. 슬라이드 없는 템플릿이면 `make_pptx.py`, 디자인 이름을 말했으면 "14. 테마 이름"이다.
2. 템플릿이 없고 클로드 앱의 슬라이드 기능이 있으면(claude.ai) **앱 슬라이드가 기본이다**(`references/app-slides.md`, `references/house-style.md`, `references/app-deck-example.md`).
3. 그 밖(Claude Code, Codex 등)은 `node --version`이 v18 이상이면 "PPTX 내보내기"로, Node가 없고 python-pptx를 설치할 수 있으면 `make_deck.py`로 만든다. 교사가 HTML을 원했을 때만 "HTML 발표 자료"이며, 실행 환경에 Node.js 18 이상이 없으면 PPTX로 만든다.

세부는 `references/visual-design.md`의 "2절·4절 요약 줄"에 있다.

python 생성기에 필요한 패키지 설치는 `references/visual-design.md`의 "python 생성기 요점"을 따른다.

**둘 다 없을 때** (Node.js 18 이상도 없고 python-pptx도 설치할 수 없을 때)는 `references/visual-design.md`의 "2절·4절 요약 줄"을 따른다.

python 생성기(장 역할과 입력 종류, `make_deck.py`·`make_pptx.py`·`fill_template.py`)와 HTML 발표 자료·PPTX 내보내기(`scripts/slides/bin/teachwright-slides.js`)를 쓸 때는 `references/visual-design.md`의 "4절 python 생성기·HTML 엔진 안내"를 읽고 따른다.

## 5. 출력

`references/answer-order.md` 순서를 따른다.

0. 기본값으로 정한 내용 (1절 기본값 표의 값을 썼을 때, 답변 맨 위). 장 수(정답 장까지 센 전체)와 인터넷 자료 여부를 늘 적는다. 장 수가 14장을 넘거나 10장보다 모자라면 그 줄에 까닭을 덧붙인다
1. 적용 교육과정과 쓴 성취기준 (한 줄)과 슬라이드 구성표 (번호, 역할, 제목, 핵심 내용 한 줄). 주기마다 구분해 보인다.
2. 만든 파일 (앱 슬라이드로 만들었으면 `references/app-slides.md` 6절의 링크와 안내 네 줄)
   - `make_deck.py`·`make_pptx.py`·`fill_template.py`나 `teachwright-slides pptx`로 만든 파일이면 이 한 줄이 붙는다(`make_answer.py`가 그 파일의 줄 아래에 넣으므로 쓰지 않는다): 이 파일에는 정답 장과 발표자 노트의 정답이 들어 있습니다. 학생에게 나눠 줄 때는 정답을 뺀 학생용 사본을 쓰세요.
   - HTML 발표 자료면 쓴 디자인 id를 적는다. 이 한 줄은 `make_answer.py`가 붙인다: 이 파일에는 교사 메모와 정답이 들어 있습니다. 학생에게 나눠 줄 때는 학생용 HTML을 쓰세요.
3. 그림 자리 목록 (있을 때): 교사가 넣어야 할 그림과 출처 쪽
4. 학습지로 보낸 내용 (있을 때): 학습지가 필요하면 `worksheet` 스킬로 이어 달라고 안내한다.
5. 생성기 경고 (있을 때)

6. 확인 필요 목록 (있을 때, 답변 맨 아래. 항목마다 `[확인 필요]`로 시작)

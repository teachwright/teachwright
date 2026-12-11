# 학교 양식 그대로 채우기 예시

학교마다 지도안·평가 계획·관찰 기록 양식이 다릅니다. Teachwright는 교사가 준 한글(hwpx) 양식의 **모양은 그대로 두고 글만** 채웁니다. 이 폴더는 그 과정을 처음부터 끝까지 보여 주는 예시입니다.

- 세 양식은 흔한 모양을 본떠 **직접 만든 것**입니다. 실제 학교 양식이 아닙니다.
- 채운 내용은 모두 가명입니다: ○○중학교, 교사 홍길동, 학생A·학생B. 날짜(2027년)도 예시입니다.
- 성취기준 `[9과12-01]`, `[9과12-03]` 문장은 저장소의 2022 개정 교육과정 데이터(`data/kr/2022/standards.json`)에서 그대로 옮겼습니다.

## 들어 있는 것

| 양식 | 빈 양식 | 채운 결과 | 한글 PDF 미리보기 | 빈 양식 입력 | 채우기 지시 |
|---|---|---|---|---|---|
| 교수·학습 과정안 | [blank/lesson-plan.hwpx](blank/lesson-plan.hwpx) | [filled/lesson-plan.hwpx](filled/lesson-plan.hwpx) | [preview/lesson-plan.pdf](preview/lesson-plan.pdf) | [inputs/blank-lesson-plan.json](inputs/blank-lesson-plan.json) | [inputs/fill-lesson-plan.json](inputs/fill-lesson-plan.json) |
| 수행평가 계획 | [blank/assessment-plan.hwpx](blank/assessment-plan.hwpx) | [filled/assessment-plan.hwpx](filled/assessment-plan.hwpx) | [preview/assessment-plan.pdf](preview/assessment-plan.pdf) | [inputs/blank-assessment-plan.json](inputs/blank-assessment-plan.json) | [inputs/fill-assessment-plan.json](inputs/fill-assessment-plan.json) |
| 학생 관찰 기록 | [blank/observation.hwpx](blank/observation.hwpx) | [filled/observation.hwpx](filled/observation.hwpx) | [preview/observation.pdf](preview/observation.pdf) | [inputs/blank-observation.json](inputs/blank-observation.json) | [inputs/fill-observation.json](inputs/fill-observation.json) |

hwpx는 한 파일에 약 10~11KB, PDF는 약 50KB입니다.

## 다시 만드는 법

저장소 맨 위 폴더에서 실행합니다(Python 3.11 이상, 표준 라이브러리만 씀).

```bash
# 1) 빈 양식 만들기 (실제로는 교사가 학교 양식을 hwpx로 저장해 주는 단계)
python shared/scripts/make_hwpx.py docs/examples/school-forms/inputs/blank-lesson-plan.json docs/examples/school-forms/blank/lesson-plan.hwpx

# 2) 채울 자리 보기: 문단과 표 칸에 번호가 붙어 나옴
python shared/scripts/fill_hwpx.py --inspect docs/examples/school-forms/blank/lesson-plan.hwpx

# 3) 채우기: 원본은 그대로 두고 새 파일을 만듦
python shared/scripts/fill_hwpx.py docs/examples/school-forms/blank/lesson-plan.hwpx docs/examples/school-forms/inputs/fill-lesson-plan.json docs/examples/school-forms/filled/lesson-plan.hwpx

# 4) 구조 검사
python shared/scripts/make_hwpx.py --check docs/examples/school-forms/filled/lesson-plan.hwpx
```

`assessment-plan`, `observation`도 이름만 바꿔 같은 순서로 합니다.

## 채우기 지시 읽는 법

```json
{"find": "(학교 이름)", "replace": "○○중학교"}
{"table": 1, "row": 2, "col": 2, "text": "2027. 4. 15.(목) 3교시"}
```

- `find`/`replace`: 양식에 적힌 자리 표시 글(예: `(학교 이름)`)을 찾아 바꿉니다. 글자 모양은 원래 글을 따릅니다.
- `table`/`row`/`col`/`text`: `--inspect`가 보여 준 표 번호·행·칸(1부터)의 빈 칸에 글을 넣습니다.
- 찾지 못한 자리가 하나라도 있으면 파일을 만들지 않고 오류를 알립니다. 용지·글꼴·표 구조는 바꾸지 않습니다.
- 자세한 형식은 `shared/scripts/fill_hwpx.py` 맨 위 설명에 있습니다.

## 확인한 것 (2026-12-11)

| 확인 | 결과 |
|---|---|
| `fill_hwpx.py`로 채움 | 지도안 18곳, 평가 계획 21곳, 관찰 기록 16곳 채움 |
| `make_hwpx.py --check` 구조 검사 | 세 파일 모두 통과 |
| 한글 2024에서 열기 (작업 전용 자동화 인스턴스, 테스트 복사본) | 세 파일 모두 열림, 각 1쪽 |
| 한글 2024에서 PDF로 저장 | 세 파일 모두 저장됨 (`preview/`) |
| 문서 정보의 작성자 | `teachwright` (PC 사용자 이름이 들어가지 않음) |

## 실제 학교 양식으로 할 때

1. 학교 양식(hwp)을 한글에서 열고 **[파일 > 다른 이름으로 저장하기]에서 hwpx로** 저장합니다. hwp는 바로 채울 수 없습니다.
2. 양식에 학생 이름·연락처가 남아 있지 않은지 확인합니다([개인정보 1쪽 설명서](../../guide/privacy.md)).
3. 양식을 받는 스킬(단원 설계, 지도안, 학습지, 시험 문항, 수행평가, 교과진도평가계획)에 양식을 함께 주며 요청합니다. 이 스킬들은 `fill_hwpx.py`로 위와 같이 그 파일에 글만 채웁니다([사용법](../../guide/usage.md)의 "학교 양식 쓰는 법"). 관찰 기록처럼 맡는 스킬이 없는 양식은 위 명령으로 직접 채울 수 있습니다.
4. 결과를 한글에서 열어 쪽이 넘어가지 않았는지 확인합니다. 글이 길면 쪽 수가 늘 수 있습니다.

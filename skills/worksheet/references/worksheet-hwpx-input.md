# 학습지 hwpx 입력 쓰는 법 (make_worksheet.py)

SKILL.md 6절에서 `scripts/make_worksheet.py`의 입력 JSON을 쓸 때 본다. 칸 종류와 모든 값은 스크립트 상단 설명이 기준이고, 이 파일은 자주 틀리는 곳과 예시를 모았다. 학생용·교사용을 가르는 원칙과 쪽 수 안내는 SKILL.md 6절에 있다.

## 1. 답과 교사용 값

- **빈칸**: 문장에 `[[광합성]]`처럼 쓴다. 학생용은 답 길이와 상관없이 같은 너비의 괄호, 교사용은 괄호 안에 답이 들어간다(개념 정리 형식은 한 학습지 안 모든 빈칸이 같은 너비의 음영 밑줄 칸). 제목·제시문·보기·용어 풀이 등 어느 칸에 써도 학생용에는 답이 남지 않는다. `___`는 밑줄 서식으로 처리되니 쓰지 않는다.
- **개념 정리 형식 값 범위**: 서술형 `lines`는 1~8, 선택형 `cols`는 1~5. 쪽이 넘치거나 도달 점검이 빠지면 "확인:" 경고가 나온다. 경고가 나오면 주제·줄·문항을 줄여 2쪽에 맞춘다.
- **답 칸**: 칸마다 `answer`를 넣는다. 표와 이름표 칸은 값을 `{"answer": "답", "lines": 2}`로 쓴다. 수학은 풀이를 한 줄씩 쓴다.
- **칸보다 긴 답**: 활동의 `model`에 쓰면 활동 바로 뒤 "예시 답안" 칸에 들어간다.
- **서술형**: 예시 답안과 함께 `point`에 채점 포인트(꼭 들어가야 할 낱말이나 내용, 어디서 인정이 갈리는지)를 쓴다.
- **인정 답안**: 같은 뜻으로 인정할 답이 있으면 `accept`에 쓴다. 없으면 쓰지 않는다.

## 2. 입력 예시 (활동지)

```json
{
  "subject": "과학", "unit": "물질의 상태 변화", "title": "입자의 운동", "lesson": "3/8차시",
  "goal": "확산을 입자의 운동으로 설명할 수 있다.", "question": "향수 냄새는 어떻게 방 안 전체로 퍼질까?",
  "curriculum": "2022 개정", "standards": ["[9과04-01] 확산 및 증발 현상을 관찰하여 물질을 구성하는 입자가 운동하고 있음을 추론할 수 있다."],
  "activities": [
    {"title": "(개별) 관찰한 내용을 정리해 봅시다.", "time": "10분", "parts": [
      {"kind": "text", "text": "물질이 스스로 퍼져 나가는 현상을 [[확산]]이라고 한다."},
      {"kind": "grid", "header": ["관찰 조건", "잉크가 퍼지는 모습"], "widths": [30, 70], "rows": [
        ["찬물", {"answer": "천천히 퍼진다", "lines": 2}], ["더운물", {"answer": "빠르게 퍼진다", "lines": 2}]]}
    ]},
    {"title": "(개별) 활동 1의 표를 보고 차이가 나는 까닭을 쓰세요.", "time": "15분",
     "model": "온도가 높을수록 입자의 운동이 활발해 잉크 입자가 더 빨리 퍼진다.",
     "point": "온도와 입자의 운동을 이어서 쓰면 인정", "parts": [
      {"kind": "frame", "label": "내 설명", "starter": "더운물에서 더 빨리 퍼진 까닭은", "lines": 3},
      {"kind": "challenge", "text": "겨울과 여름에 향수 냄새가 퍼지는 빠르기를 비교해 쓰세요.", "lines": 2,
       "answer": "여름에 더 빨리 퍼진다. 기온이 높아 입자의 운동이 활발하기 때문이다."}
    ]}
  ],
  "check": ["나는 확산을 입자의 운동으로 설명할 수 있다."], "closing": "check"
}
```

## 3. 그 밖의 입력

- **쪽 나뉨**: 활동 소제목, 지시문, `hint`, `choices`는 다음 칸과 같은 쪽에 놓인다. 행이 많은 표는 쪽을 넘어 나뉠 수 있다.
- **분수·수식**: 분수는 `{{2/3}}`, 대분수는 `{{1 7/12}}`처럼 `{{ }}`로 감싸면 한글 수식(위아래로 쌓은 분수)으로 들어간다. 문단, 표 칸, 목록 어디서나 쓴다. 안은 LaTeX가 아니라 한글 수식 문법이다(`\frac` 금지, 한글 금지). 식 쓰는 법과 자주 쓰는 식(`over`, `sqrt`, `lim`, `int`, `inf`, `LEQ` 등)은 `references/equations.md`를 따른다. 지수는 `{{x^2+1}}`처럼 붙여 써도 생성기가 묶어 준다. **수식이 든 칸은 넓게** 잡는다(칸보다 긴 식은 잘리고 생성기가 경고한다). 교사용 답이 수식이면(`"answer": "{{x=2}}"`) 파랑·굵게로 나온다. 분수 밖의 복잡한 식은 한글에서 열어 확인하라고 답변에 적는다.
- 교사 양식을 채울 수 없어 칸을 직접 짜야 할 때만 `python scripts/make_hwpx.py 입력.json 출력.hwpx`를 쓴다. 칸 합치기(`colspan`, `rowspan`), 음영(`shade`), 높이(`lines`)는 `scripts/make_hwpx.py` 상단 설명과 같다.

## 4. 활동지 확장 입력

아래 값은 `activities`를 쓰는 활동지 형식에 적용한다. 기존 입력은 기존 색·머리·가운데 정렬을 유지한다. `topics`를 쓰는 개념 정리 형식은 기존 입력 규칙을 따른다.

| 위치 | 필드 | 값과 동작 |
|---|---|---|
| 문서 | `align` | `"left"` 또는 `"center"`. 글과 표 칸의 정렬. 생략하면 기존 정렬 유지 |
| 부품 | `align` | 문서의 정렬보다 우선. 두 단 안에서도 각각 지정 가능 |
| 문서 | `goal` | 선택. 없거나 빈 글·빈 목록이면 학습 목표 줄을 만들지 않음 |
| 문서 | `date` | `true`면 날짜 기입란, 글이면 그 날짜를 이름 줄에 표시. `false`·생략이면 없음 |
| 문서 | `info` | `{"교과서": "110~113쪽", "모둠": ""}`처럼 추가 정보 줄. 값은 글 또는 글 목록 |
| 문서 | `score` | `true`면 점수 기입란, 글이면 그 글을 이름 줄에 표시 |
| 문서 | `frame_name` | 머리의 틀 이름. 생략하면 기존 `lesson` 사용 |
| 문서 | `pages` | 1 이상의 정수인 쪽 수 상한. 행 높이·자동 넘김·명시적 쪽 나눔을 센 어림이 상한을 넘으면 `확인:` 경고 |
| 활동 | `page_break_before` | `true`면 이 활동의 소제목 앞에서 새 쪽 시작 |
| 부품 | `kind: "page_break"` | 이 위치에서 새 쪽 시작 |
| 부품 | `kind: "columns"` | `cols: [[왼쪽 부품들], [오른쪽 부품들]]`, `widths: [62, 38]`. 너비 생략 시 50:50 |
| 부품 | `kind: "question"` | `number: 1`, `item: {문항}`. 기존 개념 정리 형식의 문항 입력·보기·답 표시 재사용 |
| 부품 | `kind: "check"` | `items: ["나는 설명할 수 있다."]` 또는 `text`. 문장 앞에 네모 체크 칸 |
| 부품 | `kind: "stars"` | `text: "오늘 활동을 평가해 보세요."`. 문장 옆에 별 다섯 개 |
| 부품 | `kind: "thin_header"` | `title: "둘째 쪽 · 풀이"`, 선택 `name`. 제목 한 줄과 이름 칸. `page_break` 바로 뒤에 배치 |
| 부품 | `kind: "paste_box"` | 점선 테두리 자료 붙임 상자. `text`, `lines`(1~30, 기본 5) |
| 부품 | `kind: "graph_paper"` | 표로 된 모눈. `cols`(1~30, 기본 24), `rows`(1~100, 기본 8), `cell_px`(8~40, 기본 24). 전체 너비가 본문·단 너비를 넘으면 오류 |
| 쓰기 부품 | `fill` | `lines`·`space`에서 `true`면 해당 쪽 끝의 남는 높이까지 확장. 쪽의 마지막 부품이어야 함 |

`columns`는 한글 표의 칸 합치기로 구현하여 글·답 칸을 직접 고칠 수 있다. 두 단 안의 `page_break`와 `fill`은 지원하지 않는다. 쪽 나눔은 두 단 바깥에 놓는다. 복잡한 두 단은 공용 표 제한(30열·500행·한 칸 50행 합치기)을 넘으면 오류로 알려 준다.

```json
{
  "subject": "과학", "unit": "물질", "title": "관찰하고 설명하기",
  "align": "left", "date": true, "score": true,
  "info": {"교과서": "110~113쪽"}, "pages": 2, "closing": "none",
  "activities": [{"title": "관찰과 확인", "parts": [
    {"kind": "columns", "widths": [62, 38], "cols": [
      [{"kind": "source", "text": "관찰 자료를 읽어 보세요."}],
      [{"kind": "question", "number": 1,
        "item": {"kind": "단답형", "text": "관찰한 변화를 쓰세요.", "answer": "예시 답"}}]
    ]},
    {"kind": "check", "items": ["자료의 변화를 설명할 수 있다."]},
    {"kind": "page_break"},
    {"kind": "stars", "text": "활동에 얼마나 참여했나요?"},
    {"kind": "lines", "count": 3, "fill": true}
  ]}]
}
```

문항의 `item.kind`는 `선택형`·`단답형`·`O·X`·`서술형`이다. `options`(2~5개), `cols`(1~5), `source`, `source_note`, `answer`, `explain`, `starter`, `lines`(서술형 1~8), `point`는 기존 문항과 같다. 정답·해설은 교사용에만 들어가고 `[[답]]`도 학생용에서 가린다. 본문 `check`·`stars`는 문서 끝의 `check`·`closing`과 별개이므로 끝맺음을 추가하지 않으려면 `closing: "none"`을 지정한다.

## 5. 선택 테마

문서 최상위 `theme`에 넣는다. 색은 `#` 뒤 여섯 자리 코드다.

| 필드 | 값 |
|---|---|
| `main`, `sub`, `tint`, `line`, `accent`, `ink` | 주색·보조색·연한 바탕·테두리·강조색·본문 글자색 |
| `title_font`, `body_font` | 제목·본문 글꼴. `font_title`, `font_body`도 같은 뜻 |
| `head` | `rule`(제목 + 1mm 굵은 밑줄, v1 권장), `band`, `underline2`, `left_bar`, `round_box`, `info_box`, `big_title`, `official_table`, `notebook`, `simple` |
| `section` | `band`, `underline`, `tag`, `number01`, `dark_band`. 생략하면 기존 번호·밑줄 소제목 |
| `table_head` | `dark`(진한 바탕·흰 글자), `tint`(연한 바탕), `lines`(아래 선) |
| `number` | `box_outline`, `bold_dot`, `box_filled`, `big01`, `paren`. 활동 번호와 문항 번호에 적용 |
| `scale` | 0보다 큰 글자 배율. 기본 1. 너무 크거나 작아 공용 글자 크기 범위를 벗어나면 오류 |
| `line_px` | 0보다 큰 쓰기 줄 높이(px). `scale`과 별개. 공용 칸 높이 범위는 1~1200px |
| `line_width` | 쓰기 선 굵기(mm). 공용 생성기가 지원하는 가까운 굵기로 맞춤 |
| `margin_line` | 공책처럼 쓰기 칸 왼쪽에 넣는 세로선 색. 생략하면 없음 |

```json
"theme": {
  "main": "#1F5A45", "sub": "#2F7D5F", "tint": "#E3F0EA",
  "line": "#B9D6C8", "accent": "#F2C14E", "ink": "#14213D",
  "title_font": "함초롬바탕", "body_font": "함초롬돋움",
  "head": "left_bar", "section": "tag", "table_head": "tint",
  "number": "box_outline", "scale": 1.1, "line_px": 34
}
```

글꼴은 `맑은 고딕`·`함초롬돋움`·`함초롬바탕`·`나눔고딕`·`나눔명조`·`바탕`·`돋움`을 받는다. 나눔 글꼴이 Windows에 등록되어 있지 않으면 `확인:` 경고를 내고 맑은 고딕으로 대체한다. 글꼴 파일을 문서에 포함하거나 설치하지는 않는다.

변주 원본의 중첩 구조(`colors`, `fonts: {title, body}`, `shape: {head, sec, table, num}`, `special`)도 받는다. 같은 값이 평탄한 필드에도 있으면 평탄한 값이 우선한다. 변주의 `special.size: "large"`는 배율 1.2이며, 명시한 `scale`이 우선한다. `rule_gap`은 쓰기 줄 높이, `rule_width`는 px를 mm로 환산하며 `notebook_margin`은 왼쪽 선 색으로 읽는다. `head: "rule"`은 독립된 머리 모양이며 `simple`과 다르다. 기존 변환 입력이 `band`를 보내면 그 값을 그대로 따른다.

테마 문서의 일반 본문은 한글 문단으로 유지한다. 글꼴·크기·색, `**굵게**`, `__굵게와 밑줄__`, `[[답]]`, 한글 수식을 문단에서 직접 편집할 수 있다. 색 띠·자료·쓰기 칸과 두 단은 표로 만든다. 테마 문항의 번호·종류 이름표는 글자로 출력하고, `round_box`도 표 칸으로 표현하므로 그림·떠 있는 글상자·잠금을 만들지 않는다. 테마 없는 옛 문서는 기준 해시를 유지한다.

명령행은 기존처럼 실행한다. 파이썬에서 테마 글꼴까지 저장하려면 `make_worksheet.render_hwpx(make_worksheet.build_spec(doc), 출력경로)`를 쓴다. 이 함수가 생성 중에만 공용 렌더러의 글꼴을 연결하고 복구하므로 뒤에 만드는 기존 문서의 글꼴 번호와 출력이 바뀌지 않는다.

쪽 수와 `fill`은 높이 어림에 따른다. 짧은 표·합친 칸의 통째 이동과 긴 표의 행별 넘김을 구분한다. `fill`은 자동 넘김 뒤 현재 쪽의 사용 높이에서 남는 높이를 구하고 조판 오차 여유를 남긴다. 실제 한글의 줄바꿈·수식·글꼴 대체에 따라 달라질 수 있으므로 `확인:` 경고가 나온 문서는 내용을 줄이고 한글에서 쪽 수를 확인한다.

## 6. 변환 입력 회귀와 한글 실측

`scripts/fixtures/convert2/`에는 변환 2판의 f04·f10·f09·f13 원본 입력을 보관한다. 목표 쪽 수는 각각 1·1·2·1이다. 앞선 한글 실측은 각각 2·2·2·1이었으므로 수정본의 실측을 새로 해야 한다. 자동 시험의 어림 일치만으로 실제 쪽 수가 확인됐다고 보고하지 않는다.

```powershell
# 저장소 루트에서 기존 시험·기준 해시·새 회귀 시험
python -m pytest skills/worksheet/scripts -q
# 실제 입력 4개 + 자동 넘김/fill 비교 4개 + 새 부품 1개
python skills/worksheet/scripts/check_worksheet_pages.py 결과폴더
powershell -NoProfile -ExecutionPolicy Bypass -File skills/worksheet/scripts/verify_worksheet_hwp.ps1 -InDir 결과폴더
$env:WORKSHEET_HWP_RESULT = '결과폴더/hwp-result.json'
python -m pytest skills/worksheet/scripts -q
```

실측 도구는 공용 보안 모듈을 연결한 작업 전용 한글 인스턴스로만 열기·쪽 수 확인·PDF 저장·시험 복사본 저장·재열기를 수행한다. 모듈 연결이나 인스턴스 생성 실패 시 중단하고 오류를 결과 JSON에 기록한다. `WORKSHEET_HWP_RESULT`가 없으면 한글 실측 비교 시험 한 개만 건너뛴다. `thin_header`는 명시적으로 넣는 부품이며 자동으로 넘어간 모든 쪽에 반복되는 머리말은 아니다.

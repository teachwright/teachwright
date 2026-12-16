# 학습지 쪽 수 어림 대 한글 실측 (2026-12-11, 로드맵 Q4)

학습지 생성기가 어림한 쪽 수와 한글 2024 가 실제로 여는 쪽 수가 같은지 31개 샘플로 대조했다.

## 스킬이 쪽 수를 어림하는 법

- `skills/worksheet/scripts/make_worksheet_pages.py` 의 `flow()`: 부품(문단·표 행 묶음)의 높이(px)를 쌓다가 쪽 용량(`capacity`)을 넘으면 다음 쪽으로 센다.
  쪽 용량은 디자인(새 디자인·4세대 부품 조합)의 여백으로 줄어들고, 부품 조합은 1% 풀어 준다(`GEN4_SLACK`, 커밋 754e0f4 가 한글 실측 27벌로 정함).
- `make_worksheet_base.activity_flow()`: 옛 셈. 생성기 경고(`확인: 활동지 예상 N쪽…`)가 쓴다.
- 어림이 쪽 한도(쪽 나눔 수 + 1, 틀이 정한 쪽 수)를 넘으면 `squeeze()` 가 두 단 표의 틈·쪽 끝 쓰기 칸을 줄여 한도에 맞춘다(2쪽 맞춤, cb97d8b·a64a833 이후 같은 흐름).
  그래서 틀(f01~f25)로 만든 학습지는 어림이 늘 틀의 쪽 수 안에 든다.

## 샘플 (31개)

- 틀 샘플 20개: 틀 f01·f03·f04·f09·f10·f13·f14·f16·f17·f22·f23·f24 × 변주 v1·v9(큰 글씨)·v17 · 컬러 디자인 d001·d002 × 분량 보통·최대.
  내용은 규격에서 뽑은 의미 없는 낱말이다(`tools/check_worksheet_frames.py` 의 견본과 같은 방식).
- 자유 입력 11개: 틀 없이 문단 12~130개(`free-text`), 줄 칸(`free-lines`), 빈 칸(`free-space`). 문단의 학생A·학생B·○○중학교는 가명이다.
- 입력과 기대값: `skills/worksheet/scripts/testdata/pages/*.json`, `expected.json`(틀 쪽수·어림·옛 어림·실측). 만든 hwpx 는 저장소에 넣지 않았다.

## 결과 표 (한글 2024, 자동화 보안 모듈 연결 성공, 작업 전용 인스턴스)

처음 잰 결과(dc0bc66)와 쪽 계산을 고친 뒤(b5b 묶음, 아래 "고친 것")의 어림을 함께 적는다. 실측은 두 번 다 같았다.

| 구분 | 샘플 | 고치기 전 어림 | 고친 뒤 어림 | 실측 |
|---|---|---|---|---|
| 틀 | f01-v1-mid, f01-v9-long, f03-v9-mid, f04-v1-mid, f04-v9-long, f04-v17-mid, f10-v9-long, f13-v1-long, f13-v17-long, f14-v9-mid, f17-v17-mid | 1 | 1 | 1 |
| 틀 | f09-v1-long, f09-v9-mid, f16-v1-long, f22-v1-mid, f22-v9-long, f24-v1-long, f24-v17-mid, f24-d001-long, f23-d002-mid | 2 | 2 | 2 |
| 자유 | free-text 12, 30, 38 | 1 | 1 | 1 |
| 자유 | free-text 46 | 2 | 2 | 2 |
| 자유 | free-lines 25 | 2 | 2 | 2 |
| 자유 | free-space 12 | 1 | 1 | 1 |
| 자유 | free-text 52 | 2 (모자람) | 3 | 3 |
| 자유 | free-text 58 | 2 (모자람) | 3 | 3 |
| 자유 | free-text 64 | 2 (모자람) | 3 | 3 |
| 자유 | free-text 90 | 2 (모자람) | 3 | 3 |
| 자유 | free-text 130 | 3 (모자람) | 5 | 5 |

- 일치율: 고치기 전 31개 중 26개 = 83.9%(틀 20/20, 자유 6/11) → 고친 뒤 31/31 = 100%(틀 20/20, 자유 11/11).
- 옛 어림(`activity_flow`, 생성기 경고가 쓰는 것)도 31개 모두 `flow()` 와 같은 값이다.
- 고친 코드로 hwpx 를 다시 만들어 한글로 재도 31개 모두 어림과 같았다(생성 결과가 달라져도 쪽 수는 맞음).
- 덧붙여 잰 34벌(문단 30~140개를 `keep_with_next` 켠 판·끈 판으로, 저장소에는 넣지 않음):
  고치기 전 22/34 일치, 모자람 12 → 고친 뒤 32/34 일치, 모자람 0, 넘침 2(문단 50개·100개 켠 판: 덩어리가 쪽 높이와 거의 같아
  어림은 한 쪽 더, 실제로는 들어감). 넘침은 쪽 넘침 경고를 한 번 더 띄우는 쪽이라 그대로 두었다.

## 어긋났던 원인 (고치기 전)

모두 문단 부품(`kind: text`)이 한 쪽을 넘게 연달아 이어진 학습지였다.

1. 연속 문단의 쪽나눔 잠금(주 원인): 생성기는 문단에 `keep_with_next`(다음 부품과 같은 쪽)를 붙인다.
   한글은 이렇게 이어진 덩어리가 남은 자리에 들어가지 않으면, 덩어리가 한 쪽보다 길어도 통째로 다음 쪽으로 민 뒤 보통처럼 흘린다.
   PDF 로 확인: 문단 46~140개 켠 판은 모두 1쪽에 머리 표만 남고 문단 1번이 2쪽에서 시작했다. `flow()` 는 바로 다음 부품 하나만 같이 옮긴다고 셌다.
2. 문단 줄바꿈 폭(보조 원인): 문단은 장평 100% 맑은 고딕으로 그려지는데, 어림은 표 칸과 같은 장평 92%·빈칸 0.35em 으로 셌다.
   한글 PDF 에서 글자 사이를 재 보니 빈칸은 0.5045em, 한글은 1.0035em 이었다. 그래서 "100. …" 처럼 세 자리 번호 문단은 실제로는
   두 줄인데 어림은 한 줄이었다(130개 샘플이 4쪽이 아니라 5쪽이 된 까닭). 줄 높이 계수 1.45 는 실측(10pt 문단 한 줄 20.36px)과 맞아 그대로 두었다.
3. 표 칸 높이(고치는 중에 찾음): 문단을 바르게 두 줄로 세자 틀 샘플 2개(f01-v9-long, f10-v9-long)가 1쪽 → 2쪽으로 넘치게 어림됐다.
   그동안 표 칸 높이를 크게 센 것을 문단을 짧게 센 것이 덮고 있었다. 한글은 칸의 마지막 줄을 줄 간격 없이 글자 높이만큼만 그린다
   (16.8pt 한 줄 제목 칸 실측 26.4px = 22.4 + 안쪽 여백 4, 어림은 33.1px).

## 고친 것 (b5b 묶음)

- `make_worksheet_base.keep_chain()`: `keep_with_next` 로 이어진 부품 전부와 덩어리 뒤 첫 부품의 첫 단위를 한 덩어리로 센다.
  `flow()`·`activity_flow()` 가 덩어리 첫 부품에서 "쓴 높이 + 덩어리 > 쪽 용량" 이면 다음 쪽으로 넘긴다(덩어리가 쪽보다 길어도).
  예전에는 덩어리가 한 쪽에 들어갈 때만 넘겼다. 소제목 하나 + 다음 부품처럼 짧은 덩어리는 예전과 같다.
- `make_worksheet_base.paragraph_lines()`: 문단 줄 수를 실측 글자 폭 표(`PARAGRAPH_EM`, 영문·기호는 맑은 고딕 글꼴 파일 폭 × 1.007)와
  어절 줄바꿈으로 센다. 본문 폭은 한글 본문 폭 680.3px 에 맞춘다. 글꼴을 따로 고른 문단(함초롬바탕·HY견명조 등)은 예전 셈.
- `activity_row_heights(..., fit=True)`: 쪽 수 셈에서만 칸 마지막 줄을 글자 높이로 센다. 두 단 표(`keep_together`)는 생성기가 어림 높이로 칸
  좌표를 그리므로 예전 셈을 그대로 쓰고, 둥근 글상자·두 단 배치처럼 그리는 데 쓰는 셈도 바꾸지 않았다(생성 결과의 칸 높이는 그대로).

## 남은 점

- 경계 사례: 표본 문장 "99. …"은 본문 폭 51.02em 에 51.00em 으로 겨우 한 줄이다. 글자 폭 표를 조금만 크게 잡아도 두 자리 번호 문단이 모두
  두 줄로 세어져 크게 넘친다. 글자 폭 표는 실측 평균값이어서, 표에 없는 글자가 많은 문단(영문 소문자 위주 등)은 한 줄쯤 어긋날 수 있다.
- 첫 쪽과 다음 쪽의 실제 용량이 다르다(실측: 1쪽은 머리 표 뒤 문단 44개, 2쪽부터는 51개). 어림은 두 쪽 모두 1032px 로 센다.
  위 넘침 2벌이 이 때문이다.
- 샘플을 4세대 디자인(g0001~)까지 넓히는 일은 남았다. 이 작업 PC 의 묶음에는 4세대 그림 묶음이 없어 건너뛰었다.

## 다시 재는 법

한글 2024 가 있는 PC 에서 (작업 전용 인스턴스를 쓰고 사용자가 연 한글 창은 건드리지 않는다. 공용 보안 모듈 연결이 실패하면 스크립트가 멈춘다).

```
python skills/worksheet/scripts/testdata/worksheet_page_samples.py --hwpx <저장소 밖 폴더>
powershell -NoProfile -ExecutionPolicy Bypass -File skills/worksheet/scripts/verify_worksheet_hwp.ps1 -InDir <같은 폴더>
python skills/worksheet/scripts/testdata/worksheet_page_samples.py --record <같은 폴더>     # expected.json 의 "실측"을 고친다
```

생성기를 고쳐 어림이 달라지면 `--write-fixtures` 로 입력·어림값을 다시 쓰고 위 순서로 실측을 갱신한다.
한글 없이 하는 확인은 `python -m pytest -q skills/worksheet/scripts/test_worksheet_pages_samples.py`(어림값이 기록과 같은지, 기준선 31/31 아래로 떨어지지 않는지).

## 변환 입력 회귀와 한글 실측

저장소 개발자용이다. 배포 묶음에는 넣지 않는다(`tools/build.py`의 `EXCLUDED_NAMES`).

`skills/worksheet/scripts/fixtures/convert2/`에는 변환 2판의 f04·f10·f09·f13 원본 입력을 보관한다. 목표 쪽 수는 각각 1·1·2·1이다. 앞선 한글 실측은 각각 2·2·2·1이었으므로 수정본의 실측을 새로 해야 한다. 자동 시험의 어림 일치만으로 실제 쪽 수가 확인됐다고 보고하지 않는다.

```powershell
# 저장소 루트에서 기존 시험·기준 해시·새 회귀 시험
python -m pytest skills/worksheet/scripts -q
# 실제 입력 4개 + 자동 넘김/fill 비교 4개 + 새 부품 1개
python skills/worksheet/scripts/check_worksheet_pages.py 결과폴더
powershell -NoProfile -ExecutionPolicy Bypass -File skills/worksheet/scripts/verify_worksheet_hwp.ps1 -InDir 결과폴더
$env:WORKSHEET_HWP_RESULT = '결과폴더/hwp-result.json'
python -m pytest skills/worksheet/scripts -q
```

실측 도구는 공용 보안 모듈을 연결한 작업 전용 한글 인스턴스로만 열기·쪽 수 확인·PDF 저장·시험 복사본 저장·재열기를 수행한다. 모듈 연결이나 인스턴스 생성 실패 시 중단하고 오류를 결과 JSON에 기록한다. `WORKSHEET_HWP_RESULT`가 없으면 한글 실측 비교 시험 한 개만 건너뛴다.

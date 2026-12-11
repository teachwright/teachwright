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

| 구분 | 샘플 | 어림 | 실측 | 일치 |
|---|---|---|---|---|
| 틀 | f01-v1-mid, f01-v9-long, f03-v9-mid, f04-v1-mid, f04-v9-long, f04-v17-mid, f10-v9-long, f13-v1-long, f13-v17-long, f14-v9-mid, f17-v17-mid | 1 | 1 | O (11) |
| 틀 | f09-v1-long, f09-v9-mid, f16-v1-long, f22-v1-mid, f22-v9-long, f24-v1-long, f24-v17-mid, f24-d001-long, f23-d002-mid | 2 | 2 | O (9) |
| 자유 | free-text 12, 30, 38 | 1 | 1 | O |
| 자유 | free-text 46 | 2 | 2 | O |
| 자유 | free-lines 25 | 2 | 2 | O |
| 자유 | free-space 12 | 1 | 1 | O |
| 자유 | free-text 52 | 2 | 3 | 모자람 |
| 자유 | free-text 58 | 2 | 3 | 모자람 |
| 자유 | free-text 64 | 2 | 3 | 모자람 |
| 자유 | free-text 90 | 2 | 3 | 모자람 |
| 자유 | free-text 130 | 3 | 5 | 모자람 |

- 일치율: 31개 중 26개 = 83.9%. 틀 샘플은 20/20 = 100%, 자유 입력은 6/11.
- 어림이 실측보다 큰(여유 있게 센) 샘플은 0개. 어긋난 5개는 모두 어림이 모자랐다(쪽 넘침을 놓침).
- 옛 어림(`activity_flow`)도 31개 모두 `flow()` 와 같은 값이었다.

## 어긋난 경우와 원인

모두 같은 모양이다. 문단 부품(`kind: text`)이 한 쪽을 넘게 연달아 이어진 학습지다.

1. 연속 문단의 쪽나눔 잠금(주 원인): 생성기는 문단에 `keep_with_next`(다음 문단과 같은 쪽)를 붙인다.
   한글에서 이것이 40개 넘게 이어지면 쪽 끝의 줄이 줄줄이 밀려 쪽이 하나 더 생긴다. `flow()` 는 바로 다음 부품 하나만 같이 옮긴다고 셈한다.
   확인: 같은 입력(64개·130개)에서 `keep_with_next` 만 뺀 hwpx 를 한글로 열면 64개는 2쪽(어림과 같음), 130개는 4쪽(어림 3쪽)이었다.
2. 문단 높이 모자람(보조 원인, 추정): 130개에서 `keep_with_next` 를 빼도 4쪽 대 3쪽이다. 문단 한 줄을 `글자 크기 × 1.45` 로 세는데 한글의 줄 간격·문단 간격이 조금 더 커 보인다.
   틀 샘플 20개에서는 `squeeze()` 와 쪽 끝 여유가 가려 드러나지 않았다.

실제 학습지는 문단 사이에 표·쓰기 칸이 끼어 한 연속이 짧아 영향이 작을 것이다. 다만 "개념 설명 문단만 길게 이어 붙인" 입력에서는 경고(`확인: 활동지 예상 N쪽`)가 뜨지 않고 한글에서 쪽이 늘 수 있다.

## 고칠 점 제안 (이번 묶음에서는 고치지 않음, 어림 쪽 코드는 손대지 않았다)

- `flow()` 가 `keep_with_next` 가 3개 이상 이어진 구간을 쪽 끝에서 함께 밀리는 덩어리로 세게 한다. 또는 문단 연속이 길면 생성기가 `keep_with_next` 를 앞쪽 몇 개에만 붙인다.
- 문단 줄 높이 1.45 를 한글 실측으로 다시 맞춘다(문단만 있는 입력 20벌 정도를 `--hwpx` 로 만들어 재면 된다).
- 샘플을 4세대 디자인(g0001~)까지 넓힌다. 이 작업 PC 의 묶음에는 4세대 그림 묶음이 없어 건너뛰었다.

## 다시 재는 법

한글 2024 가 있는 PC 에서 (작업 전용 인스턴스를 쓰고 사용자가 연 한글 창은 건드리지 않는다. 공용 보안 모듈 연결이 실패하면 스크립트가 멈춘다).

```
python skills/worksheet/scripts/testdata/worksheet_page_samples.py --hwpx <저장소 밖 폴더>
powershell -NoProfile -ExecutionPolicy Bypass -File skills/worksheet/scripts/verify_worksheet_hwp.ps1 -InDir <같은 폴더>
python skills/worksheet/scripts/testdata/worksheet_page_samples.py --record <같은 폴더>     # expected.json 의 "실측"을 고친다
```

생성기를 고쳐 어림이 달라지면 `--write-fixtures` 로 입력·어림값을 다시 쓰고 위 순서로 실측을 갱신한다.
한글 없이 하는 확인은 `python -m pytest -q skills/worksheet/scripts/test_worksheet_pages_samples.py`(어림값이 기록과 같은지, 기준선 26/31 아래로 떨어지지 않는지).

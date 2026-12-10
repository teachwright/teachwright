/* Teachpod 슬라이드 디자인 규칙 — 기계용 (숫자를 한 곳에 모은 파일).
   사람이 읽는 설명은 docs/Teachpod_슬라이드_디자인규칙.md, 옮기는 순서는 docs/Teachpod_디자인규칙_구현설계.md.

   여기서 값을 가져가는 곳 (2026-12-01 연결됨):
     - 엔진: deck.css 의 CSS 변수(cssVars 와 같은 값), layout.js 의 배치 고르기·넘침 처리(pickColumns·PIC·UNDERFLOW·FRAMELESS_TYPES)
     - 서버: deck-budget.js 의 글 양 한도(BUDGET·TABLE·COMMON), prompt.js 의 지시문 숫자
     - 검사기: scripts/lint/measure.js 의 기준값(lintThresholds)과 규칙 검사

   단위: 모든 길이는 "장면 px" = 엔진 장면 1600×900 기준. 1920×1080으로 볼 때는 ×1.2 (px1920).
   조사 문서의 1920 기준 값과 견줄 때는 반드시 px1920()으로 바꿔서 본다.

   브라우저에서는 window.DeckRules, Node에서는 require()로 같은 객체를 얻는다. 모든 값은 얼려 두었다(바꾸지 못함). */
(function (g) {
  "use strict";

  function deepFreeze(o) {
    Object.keys(o).forEach(function (k) { if (o[k] && typeof o[k] === "object") deepFreeze(o[k]); });
    return Object.freeze(o);
  }

  /* ---------- 1. 장면과 격자 ---------- */
  var CANVAS = { w: 1600, h: 900, scale1920: 1.2 };
  /* 안전 여백: 본문 칸은 x 100~1500, y 72~804 (1400×732). 좌우 6.25%, 위 8%, 아래 10.7%(바닥글 포함) */
  var SAFE = { l: 100, r: 100, t: 72, b: 96, edgeMin: 48 };
  /* 12열 격자: 열 80 + 사이 40. 80×12 + 40×11 = 1400 */
  var GRID = { cols: 12, col: 80, gutter: 40, nestedGap: 24 };
  /* 간격 단계: 이 값만 쓴다(4는 상자 안 가는 틈에만) */
  var SPACE = [8, 16, 24, 32, 48, 64, 96];
  var SPACE_USE = { inGroup: 8, labelToValue: 8, betweenItems: 16, blockGap: 24, cardGap: 40, titleToContent: 48, contentToBand: 24, sectionGap: 64 };

  /* ---------- 2. 고정 자리 (모든 내용 장면에서 같은 좌표) ---------- */
  var FRAME = {
    chapterTab: { right: 1500, top: 28, bottom: 52 },        /* 장 이름: 오른쪽 위 */
    eyebrow: { left: 100, top: 72, bottom: 104 },              /* 머리글 줄(장면 구실·목표 번호) */
    source: { right: 1500, top: 72, bottom: 104, maxWidth: 600 },   /* 근거 쪽수: 머리글 줄 오른쪽 끝 */
    title: { left: 100, top: 112, lineHeightPx: 80, maxLines: 2, maxWidth: 1300 },   /* 한 줄 112~192, 두 줄 112~272 */
    titleDeco: { top: 192, bottom: 224 },                        /* 제목 밑 꾸밈(템플릿이 쓸 수 있는 띠) */
    contentTop: { oneLine: 240, twoLines: 320 },
    contentBottom: { noBand: 804, withBand: 684 },
    band: { left: 100, right: 1500, top: 708, bottom: 804 },     /* 핵심 띠(수업) · 결론 띠(발표) · 해설 띠 · 안전 띠가 함께 쓰는 한 자리 */
    footer: { left: 100, right: 1500, top: 844, bottom: 870, progressTop: 877, progressBottom: 880 },   /* 왼쪽 덱·장 제목, 오른쪽 쪽 번호 */
    photoCredit: "그림 바로 아래 한 줄(그림 칸 안)"
  };
  /* 표지형 장면은 위 틀을 쓰지 않는다(바닥글·장 이름 없음). 제목 덩어리 폭은 장면의 60~75% */
  var FRAMELESS_TYPES = ["cover", "section", "finale", "kinetic"];

  /* ---------- 3. 글자 ---------- */
  /* 크기 단계(장면 px). 1920 환산: 24 · 28.8 · 36 · 43.2 · 52.8 · 64.8 · 76.8 · 115.2 · 153.6~228 */
  var TYPE = {
    chrome: 20,   /* 쪽 번호 · 장 이름 · 근거 쪽수 · 사진 저작 표시 (읽지 않아도 수업이 되는 글) */
    label: 24,    /* 머리글 · 꼬리표 · 사진 설명 · 표 머리 덧말 · 그림 속 글자 */
    small: 30,    /* 본문 하한. 카드 · 표 · 비교 · 연표처럼 칸이 좁은 본문의 기본 */
    body: 36,     /* 본문 기본 */
    lead: 44,     /* 핵심 띠 · 발문 · 카드 머리 · 소제목 · 내용이 적을 때 키운 본문 */
    q: 54,        /* 질문 장면의 질문 · 활동 시간 · 큰 답 */
    title: 64,    /* 장면 제목 */
    display: 96,  /* 표지 · 장 표지 제목 */
    hero: 160     /* 큰 글자 · 큰 숫자 (128~190) */
  };
  /* 하한: 이 아래로는 어떤 경우에도 줄이지 않는다(넘치면 배치를 바꾸거나 장면을 나눈다) */
  var TYPE_FLOOR = { body: 30, label: 24, chrome: 20, figure: 20, title: 64, band: 44, question: 44 };
  var LINE_HEIGHT = { title: 1.25, display: 1.15, lead: 1.35, body: 1.5, small: 1.45, label: 1.4, chrome: 1.3 };
  var TRACKING = { display: "-0.02em", title: "-0.02em", body: "0", chrome: "0.02em" };
  var WEIGHT = { regular: 400, medium: 500, bold: 700, heavy: 800, maxWeightBelow: { px: 30, weight: 700 } };
  var HIERARCHY = { titleToBodyMin: 1.6, titleToBodyMax: 2.2, coverTitleToSubMin: 2.5, maxSizesPerSlide: 4 };
  /* 한 줄 길이: 본문은 한 줄 12~32자. 글 칸 폭은 본문 글자 크기의 30배(약 9열)를 넘기지 않는다 */
  var MEASURE = { minChars: 12, recChars: 32, warnChars: 36, maxEm: 30, charsPerEm: 1.15 };
  /* 한글 조판 */
  var HANGUL = {
    wordBreak: "keep-all",
    titleWrap: "balance",
    bodyWrap: "pretty",
    noLineStart: ")]}」』〉》,.!?·:;%",   /* 줄 첫머리에 올 수 없는 글자 */
    noLineEnd: "([{「『〈《",              /* 줄 끝에 올 수 없는 글자 */
    keepTogether: "숫자와 단위 · 분수 · 날짜 조각(2024년 3월) · 줄표와 말줄임표는 줄을 나누지 않는다",
    orphanMinChars: 3                      /* 마지막 줄에 3자 미만이 혼자 남지 않게 */
  };

  /* ---------- 4. 글 양 ---------- */
  /* 덱 종류별: 장면 하나에 보이는 글자 수(바닥글·근거 줄 제외) */
  var PROFILE = {
    lesson: { name: "수업용", charsRec: 150, charsMax: 220, linesRec: 10, linesMax: 14, band: "key", picShareRec: 0.3 },
    talk: { name: "발표용", charsRec: 90, charsMax: 150, linesRec: 6, linesMax: 10, band: "none", picShareRec: 0.4, items: 3, itemChars: 20, diagramShareMin: 0.6 }
  };
  /* 장면 공통 한 줄 글 */
  var COMMON = { title: 28, titleRec: 22, titleMax2Lines: 40, src: 40, key: 28, eyebrow: 16, caption: 40 };
  /* 장면 종류별 한도: [항목 수, 항목당 글자]. none 그림 없음 · pic 그림 있음 · picQ 그림+발문일 때 항목 수.
     basis: "실측" = 2026-12-01 새 글자 크기(본문 36)로 그려 잰 값, "설계" = 칸 크기에서 계산한 값(구현 때 다시 잰다) */
  var BUDGET = {
    content: { none: [4, 44], pic: [4, 28], picQ: 3, basis: "실측" },
    timeline: { none: [5, 40], pic: [3, 30], picQ: 3, basis: "실측" },
    cards: { none: [4, 40], pic: [2, 30], basis: "실측" },
    compare: { none: [4, 24], pic: [2, 16], basis: "실측" },
    flow: { none: [4, 36], pic: [3, 24], basis: "실측(그림 없음) · 설계(그림 있음)" },
    image: { pic: [2, 30], basis: "설계" },
    vocab: { none: [3, 30], pic: [2, 24], basis: "설계" },
    numbers: { none: [4, 35], basis: "실측" },
    think: { none: [3, 56], basis: "설계" },
    activity: { none: [4, 40], basis: "설계" },
    summary: { none: [3, 70], basis: "실측" },
    order: { none: [6, 22], basis: "실측" },
    options: { none: [3, 20], basis: "설계" },
    solve: { none: [4, 0], soft: true, basis: "설계" },
    kinetic: { none: [4, 30], soft: true, basis: "현행 유지" },
    quiz: { none: [5, 28], soft: true, basis: "설계" },
    lab: { none: [4, 24], basis: "설계" },
    source: { none: [3, 30], basis: "설계" }
  };
  /* 표: 본문 하한(30)에서 한 줄 칸이면 5행, 두 줄 칸이면 3행. 5열은 칸 글이 8자 이하일 때만 */
  var TABLE = { rows: 5, rowsWithBand: 4, wideRows: 3, narrow: { 2: 24, 3: 15, 4: 11, 5: 8 }, wide: { 2: 48, 3: 30, 4: 22, 5: 16 } };
  /* 자료 읽기(2026-12-01 엔진 3차 실측: 원문 칸 8열에 30px · 행간 1.6 이면 한 줄 약 29자, 핵심 띠가 없을 때 8줄 · 있을 때 6줄):
     sourceTextMax 원문 글자 수, sourceTextMaxWithKey 핵심(key)을 함께 쓸 때, sourceLongText 를 넘거나 핵심을 쓰면 풀이(밑줄)는 sourceMarksWhenLong 개까지,
     sourceQuestions 질문 수, sourceQuestionsWithKey 핵심을 함께 쓸 때. labStepsWithBand: 실험 기록에 안전 수칙 띠가 있으면 과정은 이 개수까지 */
  var OTHER_LIMITS = { sourceTextMax: 220, sourceTextMaxWithKey: 150, sourceLongText: 150, sourceMarksWhenLong: 2, sourceQuestions: 2, sourceQuestionsWithKey: 1, coverTags: 3, labRows: 4, labStepsWithBand: 3,
    /* 저학년 양식(fm-low-*)의 실험 기록(2026-12-02 실측, 저학년 세 양식 모두): 글자가 커서 왼쪽 단(예상·준비물·과정)과 오른쪽 단(결과표·결론)이 일반 한도로는 넘친다.
       rows 결과표 행 수 · stepsWithBand 안전 수칙 띠가 있을 때 과정 수 · line 예상·결론 글자 수 · materials 준비물 글자 수. 과정 한 줄 글자 수는 BUDGET.lab × TIGHT.chars */
    labTight: { rows: 3, stepsWithBand: 2, line: 32, materials: 28 },
    /* 저학년 양식의 풀이(solve) 장면(2026-12-02 실측, 저학년 세 양식 모두): 문제 글이 세 줄(problem 자 초과)이고 답이 두 줄(answer 자 초과)이면
       왼쪽 단(문제 상자 + 답 띠)이 핵심 띠 위로 넘친다. 식과 답은 줄이지 않고 핵심 줄을 메모로 옮긴다(deck-budget.js solveTightSlide) */
    solveTight: { problem: 44, answer: 14 },
    /* 고학년 양식(fm-upper-*)의 중간 한도(2026-12-02 실측, 고학년 세 양식 모두. 그림과 숫자는 참고/고학년-한도). 글자가 약 7% 커서(본문 38 · 작은 글 32)
       일반 양식에서는 들어가는 글이 아래 경우에만 넘친다. 저학년처럼 글자를 줄이지 않고 글 양을 줄인다(넘는 글은 메모로).
       labMid 실험 기록: 예상·결론은 line 자, 준비물은 materials 자까지(이보다 길면 세 줄이 되어 단이 띠 위로 넘친다). 과정 수·결과표 행은 일반 한도 그대로 들어간다
       solveMid 풀이: 문제 글이 problem 자를 넘고 답이 answer 자를 넘으면(문제 네 줄 + 답 두 줄), 또는 문제 글만으로 problemAlone 자를 넘으면 핵심 줄을 메모로 옮긴다(식·답·풀이 줄은 그대로) */
    labMid: { line: 44, materials: 40 },
    /* solveMid 의 경계(잰 점): 문제 40자 + 답 37자 · 문제 80자 + 답 14자는 핵심 띠와 함께 들어간다. 문제 44자 + 답 37자부터 넘친다(답이 세 줄) */
    solveMid: { problem: 40, answer: 14, problemAlone: 80 },
    cardHead: 12, answerChars: 40, answerCharsMax: 80, explainChars: 40, questionChars: 28,
    ask: { what: 60, who: 30, when: 20, note: 60 },
    /* 영어 문장 분석(2026-12-07 설계, 화면 실측으로 확인): 한 장면에 문장 하나. grammar 화면 문법 줄 수(넘는 줄은 메모로) · grammarChars 문법 한 줄 글자 수(지시문) ·
       ko 해석 글자 수(지시문) · chunks 덩어리 수 상한(넘으면 문장 분석 대신 자료 읽기 장면으로) · enChars 영어 문장 글자 수 상한(같은 처리) */
    sentence: { grammar: 3, grammarChars: 50, ko: 90, chunks: 20, enChars: 260 },
    /* 지도 장면(2026-12-01 실측: 지도 칸 약 790×480 에 이름표 24px). points 위치 수 · routes 경로 수 · regions 칠할 지역 수 · lines 위선 수,
       pointsLess 핵심 띠·발문이 하나 있을 때마다 줄이는 위치 수(지도 칸이 낮아져 이름표 자리가 모자란다: 10 → 8 → 6),
       label 지도 속 이름표 글자 수 · rows 옆 목록 줄 수(본문 36px 두 줄씩 4줄이 내용 칸 높이 564 에 들어간다. 5줄은 넘침) · text 목록 한 줄 글자 수(두 줄에 들어가는 길이) · key 범례 글자 수 · caption 출처 줄 */
    map: { points: 10, pointsLess: 2, routes: 4, regions: 24, lines: 3, label: 12, rows: 4, text: 30, key: 16, caption: 80 } };
  /* 저학년 양식(fm-low-*)은 글자가 13% 커서 한 단계 빡빡하게 (현행 유지) */
  var TIGHT = { items: 1, chars: 0.8, rows: 1 };
  /* 고학년 양식(fm-upper-*)은 글자가 약 7% 커서 중간 한도(2026-12-02 실측: 일반 한도를 꽉 채운 장면을 고학년 세 양식에 그려, 넘친 종류만 줄인다).
     items 덜 두는 개수 · chars 글자 비율(1 = 일반 한도 그대로) · rows 표에서 덜 두는 행 수. types 는 종류별로 따로 정한 값:
     options 점수 글자 65%(20 → 13자: 세 칸 폭에서 두 줄로 꺾이지 않는 길이. 14자까지 들어가고 15자부터 넘친다) · table 두 줄 칸(wideChars) 90%(2열 48 → 43자 · 5열 16 → 14자).
     쓰는 곳: server/deck-budget.js(TIERS.upper) */
  var MID = { items: 0, chars: 1, rows: 0, types: { options: { chars: 0.65 }, table: { wideChars: 0.9 } } };
  /* 저학년 양식(fm-low-*)의 자유 편성 요소 한도(2026-12-02 실측: 저학년 세 양식에서, 요소마다 이 한도를 꽉 채운 장면이 넘치지 않는 값. 그림과 숫자는 참고/저학년-한도).
     적힌 칸만 일반 한도(free-model.js · free-lesson.js 의 LIMIT)를 덮어쓴다. 글자 크기 하한은 그대로다(글자를 줄이지 않고 글 양을 줄인다).
     max·items·rows 는 개수, 그 밖은 그 칸의 글자 수. 항목이 개수 한도보다 적으면 글자 한도가 (한도 ÷ 실제 개수)배로 늘어난다(많아도 1.5배).
     withKey 핵심 띠(key)가 있는 장면에서 띠와 함께 둘 수 있는 한도(여러 벌이면 어느 하나) — 넘으면 요소를 자르지 않고 핵심 줄을 메모로 옮긴다. never 는 띠와 함께 둘 수 없음.
     relief 기본 한도를 넘을 때 글을 자르는 대신 쓰는 길: relief.drop 칸을 메모로 옮기고 relief 의 한도까지 둔다(문제가 길면 해설 줄을 메모로).
     board 는 시간 원·띠가 딸린 활동 단계(steps). 쓰는 곳: server/free-budget.js(한도 적용 · 지시문 조각) */
  var FREE_TIGHT = {
    text: { withKey: { item: 32 } },
    cards: { withKey: [{ max: 3, tip: 18 }, { drop: ["tip"] }] },
    route: { max: 4, t: 16, ex: 28, withKey: { max: 3, ex: 16 } },
    hub: { max: 5, h: 7, t: 12, withKey: { max: 4 } },
    tree: { max: 3, withKey: { items: 2 } },
    cause: { withKey: { items: 2 } },
    matrix: { rows: 4, cell: 14, withKey: { rows: 3 } },
    board: { max: 4, t: 28, withKey: { max: 3 } },
    strip: { t: 24, withKey: { max: 2 } },
    quiz: { q: 42, explain: 32, withKey: { max: 4, option: 19 } },
    quiz2: { q: 36, explain: 25, relief: { drop: ["explain"], q: 40 }, withKey: { never: true } },
    sources: { withKey: { t: 36, from: 20 } },
    lanes: { withKey: { max: 4, cell: 14 } }
  };
  /* 고학년 양식(fm-upper-*)의 자유 편성 요소 한도(2026-12-02 실측: 고학년 세 양식에서, 요소마다 이 한도를 꽉 채운 장면과 항목을 하나 던 장면이 넘치지 않는 값. 참고/고학년-한도).
     읽는 법은 FREE_TIGHT 와 같다. 저학년 표와 일반 한도 사이의 값이고, 적히지 않은 요소·칸은 일반 한도 그대로 들어간다(두 자료 sources 는 띠가 있어도 그대로). */
  var FREE_MID = {
    text: { withKey: { item: 36 } },
    cards: { withKey: [{ max: 3 }, { drop: ["tip"] }] },
    route: { max: 4, withKey: [{ max: 3 }, { ex: 16 }] },
    hub: { max: 5, h: 8, t: 14, withKey: { max: 4 } },
    tree: { max: 3, withKey: { items: 2 } },
    cause: { withKey: { item: 13 } },
    matrix: { rows: 4, withKey: { rows: 3 } },
    board: { max: 4, t: 32, withKey: { max: 3 } },
    strip: { t: 27, withKey: { max: 2 } },
    quiz: { withKey: { max: 4, option: 22 } },
    quiz2: { withKey: { never: true } },
    lanes: { withKey: [{ max: 4 }, { cell: 12 }] }
  };
  /* 강조 */
  var EMPHASIS = { accentColorsPerSlide: 2, highlightsPerSlide: 2, boldPerSlide: 3, emphasisBandsPerSlide: 1 };

  /* ---------- 5. 색과 대비 ---------- */
  var COLOR = {
    contrastErr: 4.5,          /* 이 아래면 오류 */
    contrastLargeErr: 3,       /* 44px 이상 굵은 글자에만 허용되는 하한 */
    contrastBodyRec: 7,        /* 본문 권장(교실 화면은 색이 바랜다) */
    largeTextPx: 44,
    roles: { accent: "구조(머리글 · 번호 · 테두리)", accent2: "정답 · 주목 한 곳", mark: "형광펜, 한 장면 2곳까지" },
    notByColorAlone: ["정답과 오답(✓ 기호 + 굵기 + 색)", "비교의 두 쪽(위치 + 머리 글자 + 색)", "차트 계열(직접 이름표 + 색)", "강조 행(왼쪽 굵은 띠 + 색)"]
  };

  /* ---------- 6. 배치 고르기 ---------- */
  /* 항목 수 → 열 수. 반환값이 0이면 장면을 나눈다 */
  var COLUMNS_BY_COUNT = { 1: 1, 2: 2, 3: 3, 4: 4, 5: 3, 6: 3 };
  var FOUR_AS_GRID_CHARS = 20;   /* 4개인데 항목 글이 이보다 길면 2×2 (3열 폭 칸에는 본문 하한 30px로 한 줄 10자쯤만 들어간다) */
  /* 그림 칸: 그림의 가로÷세로 비율로 자리를 고른다. span = 그림이 차지하는 열 수(오른쪽) */
  var PIC_SLOTS = [
    { id: "R7", span: 7, minRatio: 1.6 },    /* 가로로 긴 그림: 그림 800 · 글 560 */
    { id: "R6", span: 6, minRatio: 1.25 },   /* 4:3 안팎: 그림 680 · 글 680 */
    { id: "R5", span: 5, minRatio: 0.9 },    /* 정사각 안팎: 그림 560 · 글 800 */
    { id: "R4", span: 4, minRatio: 0 }       /* 세로로 긴 그림: 그림 440 · 글 920 */
  ];
  var PIC = { minSpan: 4, wideBandRatio: 2.2, wideBandHeightShare: 0.55, photoFit: "cover", diagramFit: "contain", cropMax: 0.15, captionGap: 8,
    /* 그림 크기 자동 조정(layout.js picBalance · free.js rebalance, 2026-12-01 사용자: "공간이 많이 남으면 이미지 크기도 알아서 깔끔하게 조정"):
       글이 적어 자리가 남고 그림이 칸 높이를 다 쓰지 못하면 그림 칸을 한 단계 넓힌다(R7 800 → R8 920, 글 칸은 4열 440 아래로 내려가지 않는다).
       9열(1040) 칸은 두지 않는다: 글 칸이 3열(320)이 되어 본문 36px 한 줄이 9자뿐이다 */
    growSlot: { id: "R8", span: 8 }, growWhenTextFillBelow: 0.75, textFullAbove: 0.92, textMinCharsPerLine: 12,
    sideCenterBelow: 0.6,      /* 그림 옆 글이 그림 높이의 이 비율보다 적으면 글 묶음을 그림 높이의 가운데에 둔다 */
    freeMinSpan: 4, freeMaxSpan: 8, freeGainMin: 0.05 };
  /* 넘칠 때 처리 순서. 앞 단계로 해결되면 뒤는 하지 않는다. 겹쳐 그리기와 하한 아래 축소는 어느 단계에도 없다 */
  var OVERFLOW_STEPS = [
    { id: "variant", what: "같은 종류의 다른 배치로 바꾼다(열 수 · 가로/세로 흐름 · 글 칸 넓히기)" },
    { id: "type-step", what: "본문을 한 단계만 내린다(36 → 30). 제목 · 핵심 띠 · 발문은 줄이지 않는다" },
    { id: "pic-shrink", what: "그림 칸을 한 단계씩 줄인다(R7 → R6 → R5 → R4). R4에서도 넘치면 그림을 다음 장면으로" },
    { id: "split", what: "장면을 나눈다(같은 종류의 이어지는 장면, 제목에 (계속))" },
    { id: "ask-ai", what: "AI에 그 장면만 줄이기 · 나누기를 맡긴다. 남으면 편집기 점검 창에 알린다" }
  ];
  /* 내용이 적을 때: 본문을 lead(44)로 키우고, 그래도 본문 칸의 이 비율보다 비면 '큰 한 문장' 배치로 */
  /* growTo: 본문을 키우는 크기. grow2: 그래도 비면 한 번 더 — 칸 안 글 44 · 칸 머리 54(본문은 44에서 멈춘다), 항목이 grow2ItemsAtMost 개 이하일 때만 */
  var UNDERFLOW = { growTo: 44, grow2: { cell: 44, head: 54 }, grow2ItemsAtMost: 4, growWhenFillBelow: 0.66, centerWhenFillBelow: 0.8, emptyShareWarn: 0.45, emptyBandWarn: 0.3 };

  /* ---------- 7. 수업 요소의 고정 자리 ---------- */
  var LESSON_SLOTS = {
    goalChip: { where: "머리글 줄", note: "어느 학습 목표의 장면인지 '목표 1' 꼴로" },
    question: { height: 64, fontPx: 44, maxLines: 1, where: "내용 칸 맨 아래(띠가 있으면 띠 바로 위), 장면 폭 전체" },
    answer: { height: 80, fontPx: 30, gapFromQuestion: 8, reserve: true, where: "발문 바로 아래. 자리를 미리 비워 두어 답이 열려도 다른 글이 밀리거나 덮이지 않는다" },
    qaBlock: { height: 152, gapAbove: 24 },
    key: { top: 708, bottom: 804, fontPx: 44, chip: "핵심", chipFontPx: 20 },
    /* 2026-12-01 사용자: 해설이 보기를 덮는 띠로 길게 뜨지 않게. 정답은 정답 보기 그 자리에 표시하고, 해설은 보기 묶음 바로 아래 한 줄(explainChars 자) */
    explain: { height: 64, gapAbove: 24, fontPx: 30, maxLines: 1, reserve: true, where: "확인 문제의 해설: 보기 묶음 바로 아래 한 줄. 정답 표시는 정답 보기 그 자리(✓ + 강조색 + 다른 보기 흐리게)" },
    safety: { top: 708, bottom: 804, fontPx: 30, where: "활동 · 실험의 안전 수칙: 핵심 띠와 같은 자리" },
    activityPanel: { span: 5, left: 940, right: 1500, order: ["time", "group", "materials", "output"], timeFontPx: 54, labelFontPx: 24, valueFontPx: 30, chipChars: 14, chipManyFontPx: 24 },
    source: { where: "머리글 줄 오른쪽 끝", fontPx: 20 }
  };

  /* ---------- 8. 템플릿 계약 ---------- */
  var TEMPLATE = {
    may: ["색 변수(bg · sheet · ink · muted · line · card · accent · accent-ink · accent-soft · accent2 · mark)", "글꼴(제목용 1 · 본문용 1)과 제목 굵기",
      "모서리 반지름(0~28)", "장식 층(.deco 와 그 ::before/::after)", "카드 · 상자의 바탕 · 테두리 · 그림자", "글머리 기호 모양", "제목 밑 꾸밈(제목 꾸밈 자리 192~224 안)",
      "표지형 장면(cover · section · finale)의 정해진 배치 세 가지 중 고르기"],
    mayNot: ["글자 크기 단계와 하한", "본문 칸 여백", "제목 · 머리글 · 바닥글 · 띠의 자리", "칸 나누기(grid-template · flex 방향 · 열 수)", "내용 요소의 position · width · height · margin · transform", "줄 간격 · 낱말 단위 줄바꿈"],
    limits: {
      titleSize: [60, 68], titleWeight: [600, 900], radius: [0, 28],
      padInner: { l: [100, 140], r: [100, 140], t: [72, 88], b: [96, 112] },   /* 내용 장면: 본문 칸이 1320×700보다 작아지면 안 된다 */
      contentBoxMin: { w: 1320, h: 700 },
      decoOpacityInContent: 0.2,                                                   /* 본문 칸 안에 깔리는 장식의 최대 진하기 */
      contrastMin: 4.5
    },
    forbiddenProps: ["font-size", "line-height", "position", "inset", "top", "left", "right", "bottom", "width", "height", "min-height", "max-height", "margin", "display", "grid-template-columns", "grid-template-rows", "flex-direction", "transform", "translate", "zoom", "word-break"],
    freeSelectors: [".deco", "::before", "::after"],
    framelessFree: ["--pad-l", "--pad-r", "--pad-t", "--pad-b"]
  };

  /* ---------- 9. 검사기 기준값 (글자는 1920 기준 px — 검사기가 그 단위로 알린다) ---------- */
  var LINT = {
    overlapErrArea: 1,                       /* 겹침은 넓이가 조금이라도 있으면 오류(의도된 겹침 목록 제외) */
    fontErr1920: 36, fontWarn1920: 43,       /* 본문: 하한 30 · 기본 36 */
    labelErr1920: 28, chromeErr1920: 24,
    figErr1920: 24, figWarn1920: 28,
    titleMin1920: 76, titleRatioWarn: 1.6,
    lineHeightBodyWarn: 1.4, lineHeightBodyErr: 1.3,
    lineCharsWarn: 36, lineCharsNarrowWarn: 8,
    accentColorsWarn: 2, highlightsWarn: 2,
    contrastErr: 4.5, contrastWarn: 7,
    titlePosTolerance: 1, footerPosTolerance: 1, bandPosTolerance: 1,
    gapOffLadderWarn: 4, alignMin: 2.5, alignMax: 12,
    emptyBandWarn: 0.3, emptyBandErr: 0.42, emptyRatioWarn: 0.62, biasWarn: 0.28,
    charsWarnLesson: 150, charsErrLesson: 220, charsWarnTalk: 90, charsErrTalk: 150,
    sizesPerSlideWarn: 4,
    /* 편성(규칙 문서 덧붙임 "장면 편성"): 그림 판 속 빈 넓이 · 줄 끝에 혼자 남는 칸(2+1) */
    picEmptyWarn: 0.5, orphanCellMaxItems: 5
  };

  /* ---------- 계산 도우미 ---------- */
  function px1920(px) { return Math.round(px * CANVAS.scale1920 * 10) / 10; }
  /* k번째 열(0~11)의 왼쪽 x */
  function colX(k) { return SAFE.l + k * (GRID.col + GRID.gutter); }
  /* 열 n개를 합친 폭 */
  function spanW(n) { return n * GRID.col + (n - 1) * GRID.gutter; }
  /* 폭(px)과 글자 크기(px)에서 한 줄에 들어가는 한글 글자 수(띄어쓰기 포함, 낱말 단위 줄바꿈의 손실을 뺀 값) */
  function charsPerLine(widthPx, fontPx) { return Math.floor(widthPx / fontPx * MEASURE.charsPerEm); }
  /* 내용 칸의 위 · 아래 · 높이. titleLines 1|2, band true면 띠 자리를 뺀다 */
  function contentZone(titleLines, band) {
    var top = titleLines >= 2 ? FRAME.contentTop.twoLines : FRAME.contentTop.oneLine;
    var bottom = band ? FRAME.contentBottom.withBand : FRAME.contentBottom.noBand;
    return { left: SAFE.l, right: CANVAS.w - SAFE.r, top: top, bottom: bottom, width: CANVAS.w - SAFE.l - SAFE.r, height: bottom - top };
  }
  /* 항목 수와 가장 긴 항목 글자 수에서 열 수를 고른다. { cols, rows } — cols 0이면 나누기 */
  function pickColumns(count, maxChars) {
    if (count <= 0) return { cols: 1, rows: 0 };
    if (count > 6) return { cols: 0, rows: 0 };
    if (count === 4 && maxChars > FOUR_AS_GRID_CHARS) return { cols: 2, rows: 2 };
    var cols = COLUMNS_BY_COUNT[count];
    return { cols: cols, rows: Math.ceil(count / cols) };
  }
  /* 그림의 가로÷세로 비율에서 그림 칸을 고른다. shrink만큼 좁은 칸으로 내려간다(넘침 처리 3단계) */
  function picSlot(ratio, shrink) {
    var at = PIC_SLOTS.findIndex(function (s) { return ratio >= s.minRatio; });
    var i = Math.min(PIC_SLOTS.length - 1, (at < 0 ? PIC_SLOTS.length - 1 : at) + (shrink || 0));
    var slot = PIC_SLOTS[i];
    return { id: slot.id, picSpan: slot.span, textSpan: GRID.cols - slot.span, picWidth: spanW(slot.span), textWidth: spanW(GRID.cols - slot.span), last: i === PIC_SLOTS.length - 1 };
  }
  /* 장면 종류 · 그림 · 발문 · 저학년 여부에 따른 한도 { items, chars, soft } (표에 없으면 null). deck-budget.js limitsOf 와 같은 뜻 */
  function limitsOf(type, pic, question, tight) {
    var b = BUDGET[type];
    if (!b) return null;
    var pair = pic && b.pic ? b.pic : (b.none || b.pic);
    var items = pic && question && b.picQ ? b.picQ : pair[0];
    if (!tight) return { items: items, chars: pair[1], soft: !!b.soft };
    return { items: Math.max(2, items - TIGHT.items), chars: Math.floor(pair[1] * TIGHT.chars), soft: !!b.soft };
  }
  /* 엔진 CSS 변수 이름 → 값. deck.css 의 .deck{} 머리에 그대로 들어갈 값 */
  function cssVars() {
    return {
      "--fs-note": TYPE.chrome + "px", "--fs-cap": TYPE.label + "px", "--fs-small": TYPE.small + "px", "--fs-body": TYPE.body + "px",
      "--fs-lead": TYPE.lead + "px", "--fs-h3": TYPE.lead + "px", "--fs-q": TYPE.q + "px", "--title-size": TYPE.title + "px",
      "--fs-display": TYPE.display + "px", "--fs-hero": TYPE.hero + "px",
      "--lh-title": String(LINE_HEIGHT.title), "--lh-body": String(LINE_HEIGHT.body),
      "--s1": "8px", "--s2": "16px", "--s3": "24px", "--s4": "32px", "--s5": "48px", "--s6": "64px", "--s7": "96px",
      "--pad-t": SAFE.t + "px", "--pad-r": SAFE.r + "px", "--pad-b": SAFE.b + "px", "--pad-l": SAFE.l + "px",
      "--col": GRID.col + "px", "--gutter": GRID.gutter + "px",
      "--title-top": FRAME.title.top + "px", "--content-top": FRAME.contentTop.oneLine + "px", "--content-top-2": FRAME.contentTop.twoLines + "px",
      "--band-top": FRAME.band.top + "px", "--band-h": (FRAME.band.bottom - FRAME.band.top) + "px"
    };
  }
  /* 검사기 기준값(measure.js CONFIG.th 에 덮어쓸 값) */
  function lintThresholds() { return LINT; }
  /* 규칙 숫자끼리 서로 맞는지 스스로 확인한다. 어긋난 문장 목록을 돌려준다(비면 정상) */
  function validate() {
    var bad = [];
    function need(ok, msg) { if (!ok) bad.push(msg); }
    need(spanW(GRID.cols) === CANVAS.w - SAFE.l - SAFE.r, "격자 폭이 본문 칸 폭과 다르다");
    need(FRAME.band.bottom === CANVAS.h - SAFE.b, "띠 아래 끝이 본문 칸 아래 끝과 다르다");
    need(FRAME.contentBottom.withBand + SPACE_USE.contentToBand === FRAME.band.top, "내용 칸과 띠 사이 간격이 규칙과 다르다");
    need(FRAME.title.top + FRAME.title.lineHeightPx + SPACE_USE.titleToContent === FRAME.contentTop.oneLine, "제목 한 줄 아래 내용 시작 자리가 다르다");
    need(FRAME.title.top + FRAME.title.lineHeightPx * 2 + SPACE_USE.titleToContent === FRAME.contentTop.twoLines, "제목 두 줄 아래 내용 시작 자리가 다르다");
    need(TYPE.title * LINE_HEIGHT.title === FRAME.title.lineHeightPx, "제목 줄 높이가 글자 크기 × 행간과 다르다");
    need(TYPE.title / TYPE.body >= HIERARCHY.titleToBodyMin, "제목/본문 비가 하한보다 작다");
    need(TYPE_FLOOR.body === TYPE.small, "본문 하한은 small 단계와 같아야 한다");
    need(LINT.fontErr1920 === px1920(TYPE_FLOOR.body), "검사기 본문 오류선이 본문 하한과 다르다");
    need(LINT.chromeErr1920 === px1920(TYPE_FLOOR.chrome), "검사기 바닥글 오류선이 하한과 다르다");
    Object.keys(SPACE_USE).forEach(function (k) { need(SPACE.indexOf(SPACE_USE[k]) >= 0 || SPACE_USE[k] === GRID.gutter, "간격 단계 밖의 값: " + k); });
    need(LESSON_SLOTS.qaBlock.height === LESSON_SLOTS.question.height + LESSON_SLOTS.answer.gapFromQuestion + LESSON_SLOTS.answer.height, "발문·답 묶음 높이가 맞지 않는다");
    need(GRID.cols - PIC.growSlot.span >= PIC.minSpan, "넓힌 그림 칸 옆의 글 칸이 4열보다 좁다");
    need(charsPerLine(spanW(GRID.cols - PIC.growSlot.span), TYPE.body) >= PIC.textMinCharsPerLine, "넓힌 그림 칸 옆의 글 한 줄 글자 수가 하한보다 적다");
    need(COMMON.key <= charsPerLine(FRAME.band.right - FRAME.band.left - 150, LESSON_SLOTS.key.fontPx), "핵심 띠 글자 한도가 한 줄에 들어가지 않는다");
    return bad;
  }

  var RULES = deepFreeze({
    version: "2026-12-01", unit: "장면 px (1600×900). 1920 환산은 ×1.2",
    CANVAS: CANVAS, SAFE: SAFE, GRID: GRID, SPACE: SPACE, SPACE_USE: SPACE_USE, FRAME: FRAME, FRAMELESS_TYPES: FRAMELESS_TYPES,
    TYPE: TYPE, TYPE_FLOOR: TYPE_FLOOR, LINE_HEIGHT: LINE_HEIGHT, TRACKING: TRACKING, WEIGHT: WEIGHT, HIERARCHY: HIERARCHY, MEASURE: MEASURE, HANGUL: HANGUL,
    PROFILE: PROFILE, COMMON: COMMON, BUDGET: BUDGET, TABLE: TABLE, OTHER_LIMITS: OTHER_LIMITS, TIGHT: TIGHT, FREE_TIGHT: FREE_TIGHT, MID: MID, FREE_MID: FREE_MID, EMPHASIS: EMPHASIS, COLOR: COLOR,
    COLUMNS_BY_COUNT: COLUMNS_BY_COUNT, FOUR_AS_GRID_CHARS: FOUR_AS_GRID_CHARS, PIC_SLOTS: PIC_SLOTS, PIC: PIC, OVERFLOW_STEPS: OVERFLOW_STEPS, UNDERFLOW: UNDERFLOW,
    LESSON_SLOTS: LESSON_SLOTS, TEMPLATE: TEMPLATE, LINT: LINT,
    px1920: px1920, colX: colX, spanW: spanW, charsPerLine: charsPerLine, contentZone: contentZone, pickColumns: pickColumns, picSlot: picSlot,
    limitsOf: limitsOf, cssVars: cssVars, lintThresholds: lintThresholds, validate: validate
  });

  if (typeof module !== "undefined" && module.exports) module.exports = RULES;
  else g.DeckRules = RULES;
})(typeof window !== "undefined" ? window : globalThis);

/* 장면 배치: 내용을 보고 배치를 고르고(pick), 그린 뒤 넘침·모자람을 재어 맞춘다(settle).
   규칙은 docs/Teachpod_슬라이드_디자인규칙.md 7장, 숫자는 design-rules.js(DeckRules)에서 가져온다.

   하지 않는 것: 장면 전체 축소, 제목·핵심 띠 축소, 겹쳐 그리기.
   넘칠 때 순서: ① 다른 배치 ② 본문 한 단계(36 → 30) ③ 간격 좁히기 ④ 그림 칸 줄이기 ⑤ 그래도 넘치면 crowded(장면 나누기 대상).
   (영상 칸은 ① 앞에서 내용 칸 높이에 맞춰 좁히고, 흐름·실험·풀이 장면은 ⑤ 앞에서 간격을 한 번 더 좁혀 본다 — embedFit · TIGHT2)
   crowded 장면은 겹친 채로 두지 않으려고 내용 칸만 임시로 줄여 그린다(제목·띠·바닥글은 그대로) — 편집기·검사기가 넘침으로 알린다.

   render.js 가 DeckLayout.pick 으로 class 를 붙이고, DeckRender.fit 이 DeckLayout.settle 을 부른다. */
(function (g) {
  "use strict";

  var RULES = g.DeckRules || {};
  var SLOT_W = { R8: 920, R7: 800, R6: 680, R5: 560, R4: 440 };
  var SLOT_ORDER = ["R7", "R6", "R5", "R4"];
  var PIC = RULES.PIC || { wideBandRatio: 2.2, wideBandHeightShare: 0.55, cropMax: 0.15 };
  /* 그림 크기 자동 조정(picBalance): 글이 적고 그림이 칸 높이를 다 쓰지 못하면 R7 → R8(920)로 한 단계 넓힌다 */
  var GROW_SLOT = (PIC.growSlot && PIC.growSlot.id) || "R8";
  var BAL_TEXT_BELOW = PIC.growWhenTextFillBelow || 0.75, BAL_TEXT_FULL = PIC.textFullAbove || 0.92, BAL_MIN_CHARS = PIC.textMinCharsPerLine || 12, SIDE_MID_BELOW = PIC.sideCenterBelow || 0.6;
  var UNDER = RULES.UNDERFLOW || { growWhenItemsAtMost: 3 };
  var FRAMELESS = RULES.FRAMELESS_TYPES || ["cover", "section", "finale", "kinetic"];
  var CROP = 1 + (PIC.cropMax || 0.15);      /* 사진이 칸을 채울 때 잘려도 되는 한도(15%) */
  var FILL_CENTER = 0.8;                     /* 내용이 내용 칸의 이 비율보다 적으면 묶음을 가운데에 둔다 */
  var FILL_GROW = 0.66;                      /* 이 비율보다 적으면 본문을 한 단계 키워 본다(36 → 44), 그래도 모자라면 칸 글·머리·안 여백을 한 단계 더 */
  var GROW2_ITEMS = 4;                       /* 두 번째 키우기는 항목이 이 수 이하일 때만 */
  var ANSWER_ROOM = 88;                      /* 발문 하나의 답이 펼쳐질 자리(답 80 + 사이 8). 미리 비워 두어 답이 열려도 배치가 바뀌지 않는다 */
  var EXPLAIN_SLOT = (RULES.LESSON_SLOTS && RULES.LESSON_SLOTS.explain) || { height: 64, gapAbove: 24 };
  var EXPLAIN_ROOM = EXPLAIN_SLOT.height + EXPLAIN_SLOT.gapAbove;   /* 확인 문제의 해설 한 줄 자리(줄 64 + 사이 24): 보기 묶음 바로 아래 */
  var COLS_CHARS = { 2: 18, 3: 18, 4: 12 };  /* 설명 장면의 짧은 항목을 가로 칸으로 놓을 때: 항목 수별 가장 긴 항목 글자 수 */
  var EMERGENCY_MIN = 0.7;                   /* crowded 장면의 내용 칸 임시 축소 한도 */
  var SIM_RATIO = 1.6;                       /* 움직이는 그림 판 800×500 */
  var SIM_MIN_H = 385, SIM_LOW_H = 280;      /* 움직이는 그림 칸 높이 하한: 385(판 폭 616)이면 그림 속 글자(26)가 장면 20px 이상. 그래도 자리가 없을 때만 280까지 */
  var EMBED_MIN_W = SLOT_W.R6;               /* 영상 칸을 내용 칸 높이에 맞춰 좁힐 때의 폭 하한(6열 680) */
  /* 마지막 간격 단계(.tight-2)를 써 보는 장면: 흐름 · 실험 기록 · 풀이. 2026-12-02 템플릿 120종 검사에서 여러 템플릿에 되풀이해 넘친 종류다(몇 px ~ 30px 모자람).
     위 단계를 다 쓰고도 넘칠 때만 붙이므로 지금 들어가는 장면의 배치는 바뀌지 않는다. 좁히는 값은 deck-types.css 의 .tight-2 */
  var TIGHT2 = ":scope > .lab, :scope > .solve, :scope .flow";

  /* 활동 장면의 배치 어림(PICKERS.activity). 내용 칸 높이: 띠 없음 564 · 안전 띠 있음 444.
     글자 단계마다(body 본문 36, small 본문 30 + 간격 좁힘): 줄 높이 · 카드 안 여백 · 카드 최소 높이 · 카드 사이 ·
     한 줄 글자 수(7열 카드 colChars, 전폭 카드 rowChars) · 가로 줄 안내 판 한 줄 높이.
     가로 줄 안내 판의 폭 어림: 글자 하나 26 · 칸 여백 48 · 타이머 단추 230 · 판 안쪽 폭 1344 */
  var ACT_FIT = {
    room: 564, roomBand: 444,
    body: { lineH: 50, cardPad: 18, cardMin: 74, gap: 16, colChars: 19, rowChars: 36, stripLine: 110 },
    small: { lineH: 42, cardPad: 10, cardMin: 54, gap: 8, colChars: 23, rowChars: 44, stripLine: 96 },
    stripChar: 26, stripPad: 48, stripTimer: 230, stripWidth: 1344,
    panelChars: 45      /* 5열 안내 판에 본문 30으로 넣을 수 있는 글 양(모둠 + 준비물 + 결과물 글자 수) */
  };
  var ACT_FIELDS = ["time", "group", "materials", "output"];
  /* 문장 분석 장면의 글자 단계 경계: 영어 문장 글자 수 60 · 110 · 170 까지 a · b · c, 넘으면 d. 해석 + 문법 글자 합이 140 을 넘으면 한 단계 작게 */
  var SEN_CHARS = [60, 110, 170, 140];

  function arr(v) { return Array.isArray(v) ? v : []; }
  function plainLen(v) { return String(v == null ? "" : v).replace(/\{\{[^|]*\|([\s\S]+?)\}\}/g, "$1").replace(/[*=~`]/g, "").trim().length; }
  function maxLen(list, get) { return list.reduce(function (m, x) { return Math.max(m, plainLen(get(x))); }, 0); }
  function hasPic(s) {
    var im = s && s.image;
    return !!(im && typeof im === "object" && (im.src || (im.sim && typeof im.sim === "object" && im.sim.kind)));
  }
  function columns(count, chars) {
    if (RULES.pickColumns) return RULES.pickColumns(count, chars);
    if (count === 4 && chars > 20) return { cols: 2, rows: 2 };
    var c = count <= 4 ? Math.max(1, count) : 3;
    return { cols: count > 6 ? 0 : c, rows: Math.ceil(count / c) };
  }

  /* ---------- 배치 고르기 (순수 함수: 장면 자료만 본다) ----------
     돌려주는 값 { v: 처음 배치 class, alts: [넘칠 때 차례로 바꿔 볼 class], kind: "talk"|"lesson" } */
  var PICKERS = {
    cards: function (s, pic) {
      var l = arr(s.cards), n = l.length;
      /* 그림 옆 카드: 3장까지는 세로 한 줄로 고르게 — 머리와 글을 위아래로 쌓고(.v-stack: 좁은 칸에서 머리가 '생각 / 모으기'처럼 꺾이지 않는다),
         쌓을 높이가 없으면 머리와 글을 옆으로 나란히(.v-rows). 2열에 놓아 마지막 한 장만 따로 남기지(2+1) 않는다 */
      if (pic) return n <= 3 ? { v: "v-stack", alts: ["v-rows"] } : { v: "v-cols2", alts: ["v-rows"] };
      var c = columns(n, maxLen(l, function (k) { return k && k.t; }));
      if (n > 6) return { v: "v-cols4", alts: ["v-cols2", "v-rows"] };
      if (c.cols === 4) return { v: "v-cols4", alts: ["v-cols2", "v-rows"] };
      if (c.cols === 3) return { v: "v-cols3", alts: n > 3 ? ["v-cols2", "v-rows"] : ["v-rows"] };
      if (c.cols === 2) return { v: "v-cols2", alts: ["v-rows"] };
      return { v: "v-cols1", alts: [] };
    },
    flow: function (s, pic) {
      var n = arr(s.steps).length;
      /* 그림 옆 단계: 3개까지는 세로 한 줄로만 놓는다. 넘친다고 2열로 바꾸면 2+1로 갈라지고 글이 어중간하게 꺾인다(2026-12-01 사용자 지적)
         — 넘치면 본문 한 단계·간격·그림 칸 순서로 맞춘다. 짝수(4·6)는 2열, 홀수 5 이상은 한 줄 */
      if (pic) return n <= 3 ? { v: "v-flow-v", alts: [] } : n % 2 ? { v: "v-flow-v", alts: ["v-flow-v2"] } : { v: "v-flow-v2", alts: [] };
      return n <= 4 ? { v: "v-flow-h", alts: ["v-flow-v"] } : { v: "v-flow-v", alts: ["v-flow-v2"] };
    },
    timeline: function (s, pic) {
      var rows = arr(s.rows);
      var short = rows.length >= 2 && rows.length <= 4 && maxLen(rows, function (r) { return r && r.text; }) <= 16;
      return !pic && short ? { v: "v-tl-h", alts: ["v-tl-v"] } : { v: "v-tl-v", alts: [] };
    },
    quiz: function (s) {
      var o = arr(s.options), longest = maxLen(o, function (x) { return x; });
      /* 보기가 아주 짧으면(6자까지) 넘칠 때 한 줄에 모두 놓을 수 있다 */
      var line = o.length >= 3 && longest <= 6 ? ["v-qline"] : [];
      if (o.length === 4 && longest <= 24) return { v: "v-q22", alts: longest > 14 ? ["v-qrows"] : line };
      return { v: "v-qrows", alts: (o.length >= 4 && longest <= 14 ? ["v-q22"] : []).concat(line) };
    },
    order: function (s) {
      return arr(s.items).length <= 4 ? { v: "v-ord1", alts: ["v-ord2"] } : { v: "v-ord2", alts: [] };
    },
    vocab: function (s, pic) {
      var l = arr(s.words);
      var longest = maxLen(l, function (w) { return w ? String(w.mean || "") + String(w.ex || "") : ""; });
      if (pic || longest > 30 || l.length > 3) return { v: "v-rows", alts: [] };
      return { v: "v-cols" + Math.max(1, l.length), alts: ["v-rows"] };
    },
    think: function (s) { return arr(s.items).length === 1 ? { v: "v-big", alts: ["v-rows"] } : { v: "v-rows", alts: [] }; },
    content: function (s, pic) {
      var l = arr(s.items), n = l.length;
      if (n === 1 && !pic && !s.lead) return { v: "v-big", alts: ["v-list"] };
      /* 글 목록 없이 그림 하나로 전하는 장면(편성: 그림이 주 표현): 그림을 가장 크게, 이끄는 글은 그 옆에 큰 한 문장으로 */
      if (!n && pic) return { v: "v-picmain", alts: [] };
      /* 짧은 항목 2~4개뿐인 장면: 왼쪽에 작게 몰린 글머리 목록 대신 번호 붙은 가로 칸으로 장면 폭을 채운다 */
      var short = !pic && !s.lead && COLS_CHARS[n] && maxLen(l, function (x) { return x; }) <= COLS_CHARS[n] && !l.some(function (x) { return String(x).indexOf("\n") >= 0; });
      return !!short ? { v: "v-ptcols", alts: ["v-list"] } : { v: "v-list", alts: [] };
    },
    /* 학습 목표: 3개까지이고 짧으면 한 단계 크게(54) */
    goals: function (s) {
      var l = arr(s.items);
      return l.length <= 3 && maxLen(l, function (x) { return x; }) <= 26 ? { v: "v-gbig", alts: ["v-g"] } : { v: "v-g", alts: [] };
    },
    /* 핵심 질문: 제목(질문)뿐이면 질문을 장면 가운데에 크게 */
    question: function (s) {
      var q = s.question && typeof s.question === "object" ? s.question.q : "";
      var solo = !arr(s.nums).length && !plainLen(s.lead) && !plainLen(q);
      return solo ? { v: "v-solo", alts: [] } : { v: "", alts: [] };
    },
    solve: function () { return { v: "v-solve", alts: ["v-ans-left"] }; },
    /* 실험 기록: 기본은 윗줄 예상·준비물 / 과정·결과표 / 결론. 넘치면 왼쪽에 예상·준비물·과정, 오른쪽에 결과표·결론 */
    lab: function () { return { v: "v-lab", alts: ["v-lab2"] }; },
    /* 자료 읽기: 질문은 풀이 아래(오른쪽 칸). 넘치면 원문 아래 전폭으로 */
    source: function () { return { v: "v-src", alts: ["v-src2"] }; },
    /* 영어 문장 분석: 문장 길이(글자 수)로 영어 글자 크기 단계를 고른다(a 60 · b 52 · c 44 · d 38, deck-types.css).
       해석·문법이 길면 한 단계 작게 시작한다. 넘치면 다음 단계들로 차례로 내려가 본다 */
    sentence: function (s) {
      var all = ["v-sen-a", "v-sen-b", "v-sen-c", "v-sen-d"];
      var n = plainLen(arr(s.chunks).map(function (ch) { return Array.isArray(ch) ? ch[0] : ch && typeof ch === "object" ? ch.t || ch.text : ch; }).join(" "));
      var i = n <= SEN_CHARS[0] ? 0 : n <= SEN_CHARS[1] ? 1 : n <= SEN_CHARS[2] ? 2 : 3;
      var extra = plainLen(s.ko) + arr(s.grammar).reduce(function (m, x) { return m + plainLen(x); }, 0);
      if (extra > SEN_CHARS[3] && i < 3) i += 1;
      return { v: all[i], alts: all.slice(i + 1) };
    },
    /* 활동: 왼쪽 단계 카드(7열) + 오른쪽 안내 판(5열)이 기본(v-act-col). 단계 글이 길거나 많아 7열 카드로는 내용 칸 높이를 넘기면
       안내 판을 위쪽 가로 줄로 올리고 단계를 전폭으로 놓는다(v-act-row). 높이는 글자 수로 어림한다(ACT_FIT).
       settle 은 처음 배치 → alts 순으로 본문 36에서 맞춰 보고, 다 넘치면 마지막 배치에서 본문을 30으로 줄인다.
       그래서 36으로는 둘 다 넘칠 때, 30에서 들어갈 배치를 마지막에 둔다 */
    activity: function (s) {
      var steps = arr(s.steps), room = plainLen(s.safety) ? ACT_FIT.roomBand : ACT_FIT.room;
      if (!ACT_FIELDS.some(function (k) { return plainLen(s[k]) > 0; })) return { v: "", alts: [] };
      /* 단계 카드 묶음의 높이: size = 글자 단계(body 36 · small 30), chars = 한 줄 글자 수 */
      function stepsH(size, chars) {
        return steps.reduce(function (h, t) {
          var lines = Math.max(1, Math.ceil(plainLen(t) / chars));
          return h + Math.max(size.cardMin, lines * size.lineH + size.cardPad) + size.gap;
        }, -size.gap);
      }
      /* 가로 줄 안내 판의 높이: 칸들의 폭 합이 판 폭을 넘으면 두 줄 */
      function stripH(size) {
        var w = ACT_FIELDS.reduce(function (sum, k) { var n = plainLen(s[k]); return n ? sum + n * ACT_FIT.stripChar + ACT_FIT.stripPad : sum; }, ACT_FIT.stripTimer);
        return (w > ACT_FIT.stripWidth ? 2 : 1) * size.stripLine + size.gap;
      }
      var B = ACT_FIT.body, S = ACT_FIT.small;
      var col = { v: "v-act-col", alts: ["v-act-row"] }, row = { v: "v-act-row", alts: ["v-act-col"] };
      /* 단계는 7열에 들어가는데 넘친다면 안내 판이 높은 것이다: 가로 줄(36)로도 안 되면 7열로 돌아와 본문을 줄인다(판의 간격이 함께 줄어든다).
         다만 판에 적은 글이 아주 많으면(준비물 목록 등) 5열 판에는 줄여도 들어가지 않는다: 가로 줄에서 줄인다 */
      if (stepsH(B, B.colChars) <= room) {
        var panelChars = ACT_FIELDS.reduce(function (sum, k) { return k === "time" ? sum : sum + plainLen(s[k]); }, 0);
        return panelChars > ACT_FIT.panelChars ? col : { v: "v-act-col", alts: ["v-act-row", "v-act-col"] };
      }
      if (stripH(B) + stepsH(B, B.rowChars) <= room) return row;
      var rowSmall = stripH(S) + stepsH(S, S.rowChars) <= room, colSmall = stepsH(S, S.colChars) <= room;
      return rowSmall || !colSmall ? col : row;
    }
  };
  function pick(s, deck) {
    var type = s && s.type, kind = deck && deck.kind === "talk" ? "talk" : "lesson";
    if (!s || FRAMELESS.indexOf(type) >= 0) return { v: "", alts: [], kind: kind };
    var p = PICKERS[type] ? PICKERS[type](s, hasPic(s)) : { v: "", alts: [] };
    /* 주 표현(그림·글): 편성 도우미가 장면의 의도(intent)와 내용으로 고른다. 그림이 주 표현이면 그림 칸을 한 단계 크게 잡는다(picPlace) */
    var main = g.DeckCompose && hasPic(s) ? g.DeckCompose.mainOf(s) : "";
    return { v: p.v, alts: p.alts, kind: kind, main: main };
  }
  /* 띠 자리의 '핵심' 글: 수업 덱은 색 띠('핵심' 꼬리표), 발표 덱은 가벼운 결론 줄(바탕 없이 가는 선 + 굵은 한 줄).
     어느 쪽이든 덱에 적힌 핵심 글은 화면에서 사라지지 않는다. 발표 덱의 요약 장면만 '결론' 꼬리표를 붙인다 */
  function bandFor(s, deck) {
    if (!(deck && deck.kind === "talk")) return { show: true, chip: "핵심", line: false };
    return { show: true, chip: s.type === "summary" ? "결론" : "", line: true };
  }

  /* ---------- 재기 ---------- */
  /* 높이가 정해진 안쪽 칸: 글이 칸을 넘는지 하나씩 잰다 */
  var INNER = ".split,.compare,.act,.col,.side,.card,.cards,.tline,.tline .row,.flow,.flow li,.options,.opt-col,.reading,.doc-card,.doc-side,.doc-qs,.tbl-wrap,.vocab,.voc," +
    ".embed-wrap,.embed-side,.chart-wrap,ul.pts,ol.sum,ul.think,ul.think li,ol.act-steps,.act-meta,.solve,.sv-prob,.sv-steps,.lab,.lab-b,.quiz,.opt,.order,.ord,.nums,.num,.ask,.ask-c,.box,.side-boxes";
  var TOL = 3;
  function scaleOf(e) { return e.offsetWidth ? e.getBoundingClientRect().width / e.offsetWidth || 1 : 1; }
  /* 안쪽 칸의 넘침: 스크롤 크기에는 템플릿 장식(::before·::after)과 뒤집는 카드의 뒷면도 들어가므로,
     넘쳐 보이면 실제 글과 요소(장식·뒷면 제외)의 자리만 다시 재어 판정한다 */
  function innerOver(e) {
    if (e.scrollHeight <= e.clientHeight + TOL && e.scrollWidth <= e.clientWidth + TOL) return false;
    var r = e.getBoundingClientRect();
    if (!r.width || !e.offsetWidth) return false;
    var k = r.width / e.offsetWidth, cs = getComputedStyle(e);
    var bottom = r.bottom - (parseFloat(cs.borderBottomWidth) || 0) * k, right = r.right - (parseFloat(cs.borderRightWidth) || 0) * k;
    var qb = -1e9, qr = -1e9;
    (function visit(box) {
      [].forEach.call(box.childNodes, function (n) {
        var q;
        if (n.nodeType === 1) {
          if (n.matches(".bk,.rec-chip,.doc-kind,.bogi-h,.stamp")) return;
          /* 상자 없이 자식만 놓는 칸(display:contents)은 그 자식을 잰다 */
          if (!n.offsetWidth) { if (getComputedStyle(n).display === "contents") visit(n); return; }
          q = n.getBoundingClientRect();
          /* 글만 든 요소(칸 머리·꼬리표)는 끊을 수 없는 낱말('1920년대')이 요소 폭을 넘어 삐져나와도 요소 상자는 그대로다:
             넘쳐 보이면 글 자리로 다시 잰다(장식 ::before·::after 는 글 자리에 들지 않는다) */
          if (!n.firstElementChild && n.scrollWidth > n.clientWidth + TOL && n.textContent.trim()) {
            var rt = document.createRange();
            rt.selectNodeContents(n);
            qr = Math.max(qr, rt.getBoundingClientRect().right);
          }
        } else if (n.nodeType === 3 && n.textContent.trim()) {
          var rg = document.createRange();
          rg.selectNodeContents(n);
          q = rg.getBoundingClientRect();
        } else return;
        qb = Math.max(qb, q.bottom); qr = Math.max(qr, q.right);
      });
    })(e);
    return qb > bottom + TOL * k || qr > right + TOL * k;
  }
  function zoneOf(f) { return f.querySelector(":scope > .zone"); }
  /* 장면이 넘치는지: 틀(제목·띠가 늘어 본문 칸을 넘김) · 내용 칸 · 안쪽 칸 */
  function overflow(f) { return !!overflowWhy(f); }
  /* 넘치는 까닭(없으면 빈 글). 검사·점검 창에서 어디가 넘쳤는지 알리는 데도 쓴다 */
  function overflowWhy(f) {
    /* 자유 편성 장면은 제 격자를 스스로 잰다(free.js) */
    if (g.DeckFree && f.closest && f.closest(".slide.t-free")) return g.DeckFree.overflowWhy(f);
    var box = f.parentNode.getBoundingClientRect();
    if (!box.height) return "";
    var k = scaleOf(f), tol = TOL * k, zone = zoneOf(f);
    var bottom = -1e9, right = -1e9;
    [].forEach.call(f.children, function (ch) {
      /* 양식 제목은 양식의 제목 자리(본문 칸보다 넓을 수 있음)에 놓이므로 넘침 계산에서 뺀다 */
      if (ch.classList.contains("title") && getComputedStyle(ch).alignContent === "end") return;
      if (ch.classList.contains("stamp")) return;
      var r = ch.getBoundingClientRect();
      if (r.height) { bottom = Math.max(bottom, r.bottom); right = Math.max(right, r.right); }
    });
    if (bottom > box.bottom + tol || right > box.right + tol) return "틀";
    if (zone && zone.offsetWidth) {
      var zr = zone.getBoundingClientRect(), zk = scaleOf(zone);
      /* 답·해설이 펼쳐질 자리로 비워 둔 아래 여백(settle 의 reserve)은 내용이 쓸 수 없다 */
      var room = zr.bottom - (parseFloat(zone.style.paddingBottom) || 0) * zk;
      if (zr.height < 8 || room - zr.top < 8) return "내용 칸 없음";      /* 제목·띠가 내용 칸을 다 차지함 */
      var over = [].filter.call(zone.children, function (ch) {
        if (!ch.offsetHeight) return false;
        var r = ch.getBoundingClientRect();
        return r.bottom > room + TOL * zk || r.right > zr.right + TOL * zk;
      })[0];
      if (over) return "내용 칸:" + (over.className || over.tagName);
    }
    var inner = [].filter.call(f.querySelectorAll(INNER), innerOver)[0];
    return inner ? "안쪽 칸:" + (inner.className || inner.tagName) : "";
  }

  /* ---------- 틀 다듬기 (머리글 줄 · 형광펜 · 표지 사진) ---------- */
  /* 양식 제목 칸(높이가 정해진 PPT 양식의 제목 자리)에 제목이 안 들어갈 때만 PowerPoint처럼 글자를 줄인다.
     보통 장면의 제목은 어떤 경우에도 줄이지 않는다 */
  var TITLE_MIN = 0.6;
  function titleFit(f) {
    var t = f.querySelector(":scope > .title");
    if (!t || getComputedStyle(t).alignContent !== "end") return;
    t.style.removeProperty("font-size");
    var base = parseFloat(getComputedStyle(t).fontSize) || 64, k = 1;
    while (t.scrollHeight > t.clientHeight + 2 && k > TITLE_MIN) {
      k = Math.round((k - 0.05) * 100) / 100;
      t.style.fontSize = Math.round(base * k) + "px";
    }
  }
  /* 사진 표지: 템플릿마다 사진 자리가 달라서 실제 자리를 재어
     ① 사진이 오른쪽 판이면 글 칸을 사진 앞에서 끝내고 ② 글 밑에 넓게 깔린 사진이면 글 쪽에 바탕색 덮개(.cover-scrim)를 깐다 */
  var COVER_GAP = 48, COVER_MIN = 420;
  /* 자르지 않는 그림(.ai-fit)의 가로÷세로: 바탕 그림은 크기를 물어볼 수 없어 한 번 따로 읽어 기억해 둔다 */
  var RATIOS = {};
  function bgRatio(el, again) {
    var m = /url\(["']?(.*?)["']?\)/.exec(el.style.backgroundImage || "");
    if (!m) return 0;
    var src = m[1];
    if (RATIOS[src] > 0) return RATIOS[src];
    if (RATIOS[src] === undefined) {
      RATIOS[src] = 0;
      var im = new Image();
      im.onload = function () { RATIOS[src] = im.naturalWidth > 0 && im.naturalHeight > 0 ? im.naturalWidth / im.naturalHeight : -1; if (RATIOS[src] > 0) again(); };
      im.onerror = function () { RATIOS[src] = -1; };
      im.src = src;
    }
    return 0;
  }
  /* 표지의 AI 그림: 사진 판을 그림 비율에 맞춰 줄여 그림 전체가 보이게 한다(판의 폭·가운데 자리는 템플릿이 정한 대로).
     편집기에서 판을 직접 옮기거나 크기를 바꾼 덱은 그 칸 안에서 전체가 보이게만 한다 */
  function coverWhole(slideEl, img) {
    if (!img.classList.contains("ai-fit") || img.dataset.placed) return;
    ["top", "bottom", "height", "width", "left", "right"].forEach(function (k) { img.style[k] = ""; });
    var ratio = bgRatio(img, function () { if (slideEl.isConnected) settle(slideEl); });
    if (!(ratio > 0) || !img.offsetWidth || !img.offsetHeight) return;
    var k = scaleOf(slideEl), sr = slideEl.getBoundingClientRect(), r = img.getBoundingClientRect();
    var W = r.width / k, H = r.height / k, top = (r.top - sr.top) / k, left = (r.left - sr.left) / k;
    var w = Math.min(W, H * ratio), h = w / ratio;
    img.style.width = Math.round(w) + "px"; img.style.height = Math.round(h) + "px";
    img.style.left = Math.round(left + (W - w) / 2) + "px"; img.style.top = Math.round(top + (H - h) / 2) + "px";
    img.style.right = "auto"; img.style.bottom = "auto";
  }
  function coverRoom(slideEl) {
    if (!slideEl.classList.contains("t-cover") || !slideEl.classList.contains("has-bg")) return;
    var img = slideEl.querySelector(".cover-img"), ci = slideEl.querySelector(".cover-in"), tags = slideEl.querySelector(".tags");
    if (!img || !ci || !slideEl.offsetWidth) return;
    coverWhole(slideEl, img);
    ci.style.maxWidth = ci.style.alignSelf = ci.style.marginLeft = ci.style.marginRight = ""; if (tags) tags.style.maxWidth = "";
    slideEl.classList.remove("cover-scrim");
    var k = scaleOf(slideEl);
    var body = ci.closest(".fit") || ci.parentNode;
    var sr = slideEl.getBoundingClientRect(), ir = img.getBoundingClientRect();
    var L = (ir.left - sr.left) / k, W = ir.width / k, H = ir.height / k, textL = (body.getBoundingClientRect().left - sr.left) / k;
    if (+getComputedStyle(img).opacity < 0.5 || !W) return;          /* 흐리게 깐 바탕 사진은 템플릿 설계대로 */
    if (L > textL + COVER_MIN) {
      var room = Math.max(COVER_MIN, L - textL - COVER_GAP) + "px";
      ci.style.maxWidth = room; ci.style.alignSelf = "flex-start"; ci.style.marginLeft = "0px"; ci.style.marginRight = "auto";
      if (tags) tags.style.maxWidth = room;
    } else {
      var cr = ci.getBoundingClientRect(), cL = (cr.left - sr.left) / k, cR = cL + cr.width / k;
      var under = Math.min(cR, L + W) - Math.max(cL, L);
      if (under > COVER_MIN / 2 && W * H > 1600 * 900 * 0.3) slideEl.classList.add("cover-scrim");
    }
  }
  /* 표지형 장면(틀 없음): 글이 길어 장면을 넘거나 꼬리표와 겹치면 표지 제목을 한 단계씩 줄인다(96 → 80 → 64).
     표지 제목은 본문 장면의 제목(줄이지 않음)과 달리 덱마다 길이가 크게 달라 단계를 둔다 */
  function coverFit(slideEl, f) {
    ["long-1", "long-2"].forEach(function (c) { slideEl.classList.remove(c); });
    if (!slideEl.matches(".t-cover,.t-section,.t-finale,.t-kinetic")) return;
    var tags = slideEl.querySelector(".tags"), inner = f.firstElementChild, big = slideEl.querySelector(".big");
    var over = function () {
      if (overflow(f)) return true;
      /* 표지의 큰 글자(한 줄)가 글 칸 폭을 넘는지 */
      if (big && big.offsetWidth && big.scrollWidth > big.clientWidth + 2) return true;
      var top = f.parentNode.getBoundingClientRect().top;
      if (inner && inner.getBoundingClientRect().top < top - 2) return true;
      return !!(tags && tags.offsetHeight && inner && inner.getBoundingClientRect().bottom > tags.getBoundingClientRect().top - 8);
    };
    if (!over()) return;
    slideEl.classList.add("long-1");
    if (over()) slideEl.classList.add("long-2");
  }
  /* 머리글 줄의 근거(.src)는 한 줄 20px, 넘치면 말줄임(CSS). 오른쪽 위 장 표시(.ch-tab)와 위아래로 붙거나 겹치면
     장 이름을 근거와 같은 줄 왼쪽(.ch-in)으로 옮긴다. 편집 화면에서는 옮기지 않는다 */
  var HEAD_GAP = 12;
  function headRoom(slideEl) {
    var old = slideEl.querySelector(".eyebrow > .ch-in");
    if (old) old.remove();
    slideEl.classList.remove("ch-merged");
    var src = slideEl.querySelector(".fit > .eyebrow > .src");
    var tab = slideEl.querySelector(":scope > .ch-tab");
    if (!src || !src.offsetWidth || !tab || !tab.offsetWidth || slideEl.closest(".editing")) return;
    var a = tab.getBoundingClientRect(), b = src.getBoundingClientRect(), k = scaleOf(slideEl);
    var side = Math.min(a.right, b.right) - Math.max(a.left, b.left) > 0;
    var gap = (Math.max(a.top, b.top) - Math.min(a.bottom, b.bottom)) / k;
    if (!side || gap >= HEAD_GAP) return;
    var ci = document.createElement("span");
    ci.className = "ch-in";
    ci.textContent = tab.textContent;
    src.parentNode.insertBefore(ci, src);
    slideEl.classList.add("ch-merged");
  }
  /* 형광펜 낱말(em.k)이 밝은 글자(어두운 띠 위)면 낱말 전체를 칠하고 글자를 어둡게(.k-solid) */
  function lum(rgb) {
    var m = /(\d+)\D+(\d+)\D+(\d+)/.exec(rgb || "");
    if (!m) return 0;
    return [m[1], m[2], m[3]].reduce(function (s, v, i) { v = v / 255; v = v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); return s + v * [0.2126, 0.7152, 0.0722][i]; }, 0);
  }
  function solidMarks(slideEl) {
    [].forEach.call(slideEl.querySelectorAll(".fit em.k"), function (e) {
      e.classList.remove("k-solid");
      var cs = getComputedStyle(e);
      if (lum(cs.color) > 0.45 && lum(cs.backgroundImage) > 0.45) e.classList.add("k-solid");
    });
  }
  /* 옮긴 상자(편집기 배치 lay)가 장면 테두리 밖으로 나갔는지 */
  function movedOut(slideEl) {
    var st = slideEl.querySelector(":scope > style");
    if (!st || !/translate:/.test(st.textContent)) return false;
    var sr = slideEl.getBoundingClientRect(), tol = sr.height * 0.004 + 1;
    return [].some.call(slideEl.querySelectorAll(".fit *"), function (e) {
      var t = e.style.translate || getComputedStyle(e).translate;
      if (!t || t === "none") return false;
      var r = e.getBoundingClientRect();
      return r.width > 0 && (r.left < sr.left - tol || r.top < sr.top - tol || r.right > sr.right + tol || r.bottom > sr.bottom + tol);
    });
  }

  /* ---------- 띠 ---------- */
  /* 핵심 띠는 44px 한 줄이 기본이다. 예전 덱처럼 글이 길어 한 줄에 안 들어가면 같은 자리(높이 96)에 30px 두 줄로 놓는다
     (해설 띠와 같은 크기). 띠 자리가 늘어나 내용 칸을 밀지 않게 하려는 것이다 */
  function bandFit(f) {
    var key = f.querySelector(":scope > .key");
    if (!key) return;
    key.classList.remove("key-long");
    var t = key.querySelector(".key-t");
    if (!t || !t.offsetHeight) return;
    var lh = parseFloat(getComputedStyle(t).lineHeight) || 60;
    if (t.getBoundingClientRect().height / scaleOf(t) > lh * 1.5) key.classList.add("key-long");
  }
  /* 띠 자리에 놓인 해설(그림·PPT로 찍을 때): 30px 두 줄이 기본, 더 길면 24px로 */
  function expFit(f) {
    var ex = f.querySelector(":scope > .exp-band");
    if (!ex) return;
    ex.classList.remove("exp-long");
    var lh = parseFloat(getComputedStyle(ex).lineHeight) || 42;
    var side = ex.closest(".slide").classList.contains("exp-side");
    var tooTall = side ? ex.getBoundingClientRect().bottom > f.parentNode.getBoundingClientRect().bottom + 2 : ex.clientHeight > lh * 2.6 + 28;
    if (tooTall) ex.classList.add("exp-long");
  }
  /* 해설이 띠 자리에서 길어 장면이 넘치면(찍을 때) 해설을 보기 오른쪽 칸으로 옮긴다 */
  function expSide(slideEl, f, zone, on) {
    slideEl.classList.toggle("exp-side", !!on);
    if (on) f.style.setProperty("--zone-top", zone.offsetTop + "px");
    else f.style.removeProperty("--zone-top");
    expFit(f);
  }

  /* ---------- 그림 칸 ---------- */
  function picParts(zone) {
    var sp = zone.querySelector(":scope > .split");
    if (!sp) return null;
    var fig = sp.querySelector(":scope > .col > figure.ph");
    if (!fig) return null;
    var media = fig.querySelector(":scope > img, :scope > .sim-box, :scope > .hot-in");
    if (!media) return null;
    return { sp: sp, fig: fig, media: media, col: fig.parentNode };
  }
  function picRatio(p) {
    if (p.media.classList.contains("sim-box")) return SIM_RATIO;
    var im = p.media.tagName === "IMG" ? p.media : p.media.querySelector("img");
    if (im && im.naturalWidth > 0 && im.naturalHeight > 0) return im.naturalWidth / im.naturalHeight;
    return 0;
  }
  /* 그림이 칸 폭보다 좁아질 때: 가장 좁은 칸(4열 440)까지는 칸을 그림 폭으로 좁히고, 그보다 좁은 그림은 4열 칸 안에서 그림만 좁힌다(설명 줄이 여러 줄로 늘지 않게) */
  function fitWidth(sp, fig, w) {
    sp.style.setProperty("--pic-w", Math.max(SLOT_W.R4, w) + "px");
    if (w < SLOT_W.R4) fig.style.setProperty("--pic-mw", w + "px"); else fig.style.removeProperty("--pic-mw");
  }
  function picContain(p) { return p.fig.classList.contains("ai-pic") || p.fig.classList.contains("ph-sim") || p.fig.classList.contains("hot"); }
  /* 그림의 가로÷세로와 칸 높이에서 그림 칸 폭을 고른다. shrink 만큼 좁은 칸으로 내려간다(넘침 처리).
     사진은 칸을 채우되 잘리는 넓이가 15%를 넘지 않게 칸 높이를 맞추고, 도식·움직이는 그림은 전체가 보이게 한다 */
  function picPlace(slideEl, zone, shrink, simLow, grow) {
    var p = picParts(zone);
    if (!p) return null;
    var sp = p.sp;
    sp.classList.remove("pic-top"); sp.classList.remove("pic-main"); sp.classList.remove("pic-" + GROW_SLOT);
    sideMidOff(sp);
    SLOT_ORDER.forEach(function (id) { sp.classList.remove("pic-" + id); });
    sp.style.removeProperty("--pic-w"); sp.style.removeProperty("--pic-box"); p.fig.style.removeProperty("--pic-h"); p.fig.style.removeProperty("--pic-mw");
    var ratio = picRatio(p), known = ratio > 0;
    if (!known) ratio = 4 / 3;
    var contain = picContain(p), talk = slideEl.classList.contains("k-talk"), big = slideEl.classList.contains("look-picsize-big");
    var cap = p.fig.querySelector(":scope > figcaption"), capH = cap && cap.offsetHeight ? cap.offsetHeight + 12 : 0;
    var H = sp.clientHeight - capH;
    if (H < 80) return { last: true };
    /* 그림 하나로 전하는 장면(.v-picmain)에 이끄는 글도 없으면: 한 칸에 그림만 가운데로, 칸 높이를 다 쓴다 */
    if (slideEl.classList.contains("v-picmain") && !sp.querySelector(":scope > .col > .lead")) {
      sp.classList.add("pic-main");
      var wm = Math.min(sp.clientWidth, Math.round(H * ratio * (contain ? 1 : CROP)));
      p.fig.style.setProperty("--pic-h", Math.min(H, Math.round(wm / ratio * (contain ? 1 : CROP))) + "px");
      p.fig.style.setProperty("--pic-mw", wm + "px");
      return { last: true };
    }
    /* 파노라마: 내용 칸 위쪽 전폭에 놓고 글은 아래로 */
    /* 전폭 띠는 그림이 잘림 한도(15%) 안에서 띠 높이에 들어갈 만큼 길쭉할 때만 쓴다. 그보다 덜 긴 그림(2.2~4.6쯤)을 전폭으로 놓으면
       위아래가 절반 넘게 잘린다(2026-12-01 측정: 2.4 그림이 1400×264 띠에서 55% 잘림) → 옆 칸에 놓고 picBalance 가 넓힌다 */
    var W0 = sp.clientWidth, bandH = Math.round(sp.clientHeight * (PIC.wideBandHeightShare || 0.55)) - capH;
    if (known && ratio >= (PIC.wideBandRatio || 2.2) && !sp.classList.contains("img-split") && !shrink && (contain || W0 / ratio <= bandH * CROP)) {
      sp.classList.add("pic-top");
      var h0 = Math.min(bandH, Math.round(W0 / ratio * CROP));
      p.fig.style.setProperty("--pic-h", Math.max(120, h0) + "px");
      return { last: false, top: true };
    }
    var ideal = H * ratio;                                   /* 칸 높이를 다 쓸 때 잘림 없는 폭 */
    var at = 0;
    while (at < SLOT_ORDER.length - 1 && SLOT_W[SLOT_ORDER[at]] > ideal * (contain ? 1.02 : CROP)) at++;
    /* 사진 장면(image)은 그림이 주인공: 6열 아래로 고르지 않는다. 발표 덱·'사진 크게'는 한 단계 크게 */
    if (sp.classList.contains("img-split")) at = Math.min(at, ratio >= 1.25 ? 0 : 1);
    /* 그림이 주 표현인 장면(.main-pic: 순서·자료를 그림으로 보이는 장면, 글 목록 없는 장면)도 한 단계 크게 */
    if ((talk || big || slideEl.classList.contains("main-pic")) && at > 0) at -= 1;
    /* 사진 장면과 움직이는 그림은 6열 아래로 줄이지 않는다(그림 속 글자·번호가 읽혀야 한다). 자리가 없을 때(simLow)만 움직이는 그림을 5열까지 */
    var isSim = p.media.classList.contains("sim-box");
    var floorAt = sp.classList.contains("img-split") ? 1 : isSim ? (simLow ? 2 : 1) : SLOT_ORDER.length - 1;
    at = Math.min(floorAt, at + (shrink || 0));
    var id = SLOT_ORDER[at], W = SLOT_W[id];
    /* 넓히기(picBalance): 가장 넓은 기본 칸(R7)에서만 한 단계 더 */
    var canGrow = at === 0 && !shrink && !sp.classList.contains("img-split");
    if (grow && canGrow) { id = GROW_SLOT; W = SLOT_W[id]; }
    sp.classList.add("pic-" + id);
    /* 움직이는 그림은 판이 작아지면 그림 속 글자를 읽을 수 없다: 높이 하한 아래로는 줄이지 않고 넘침으로 본다 */
    var minH = isSim ? (simLow ? SIM_LOW_H : SIM_MIN_H) : 120;
    var h;
    if (contain) h = Math.min(H, Math.round(W / ratio));
    else h = Math.min(H, Math.round(W * CROP / ratio));     /* 칸이 그림보다 길쭉하면 높이를 줄여 옆이 덜 잘리게 */
    h = Math.max(minH, h);
    p.fig.style.setProperty("--pic-h", h + "px");
    /* 그림 옆 상자(비교·카드·흐름)는 그림 높이까지 늘여 아래 끝선을 맞춘다 */
    sp.style.setProperty("--pic-box", h + "px");
    /* 칸 높이가 낮아 그림이 칸 폭보다 좁아지면 그림 칸 자체를 그 폭으로 좁힌다: 그림 · 설명 줄 · 본문 칸 오른쪽 끝선이 한 줄로 맞고 글 칸이 그만큼 넓어진다
       (예전에는 그림만 칸 가운데에 좁게 놓여 설명 줄과 왼쪽 끝이 어긋났다) */
    if (contain && W / ratio > H + 1) fitWidth(sp, p.fig, Math.round(h * ratio));
    /* 세로로 아주 긴 사진: 가장 좁은 칸에서도 위아래가 15% 넘게 잘리면 그림 폭만 줄인다(설명 줄은 칸 폭을 다 쓴다 — 칸까지 좁히면 설명이 여러 줄로 늘어 넘친다) */
    if (!contain && W > ideal * CROP) p.fig.style.setProperty("--pic-mw", Math.round(ideal * CROP) + "px");
    /* 그림 설명 줄의 높이·여백이 템플릿마다 달라 그림 칸이 내용 칸을 조금 넘을 수 있다: 넘은 만큼 그림 높이를 줄인다 */
    var extra = Math.ceil((p.fig.getBoundingClientRect().bottom - sp.getBoundingClientRect().bottom) / scaleOf(sp));
    if (extra > 0 && h - extra >= minH) {
      p.fig.style.setProperty("--pic-h", (h - extra) + "px");
      sp.style.setProperty("--pic-box", (h - extra) + "px");
      if (contain && (sp.style.getPropertyValue("--pic-w") || p.fig.style.getPropertyValue("--pic-mw"))) fitWidth(sp, p.fig, Math.round((h - extra) * ratio));
    }
    /* known: 그림 비율을 안다 · roomy: 그림이 칸 높이를 다 쓰지 못한다(넓히면 커진다) · canGrow: 넓힐 칸이 남았다 */
    var hNow = parseFloat(p.fig.style.getPropertyValue("--pic-h")) || h;
    return { last: at >= floorAt, known: known, roomy: hNow < H - 8, canGrow: canGrow && !grow, grown: !!(grow && canGrow), h: hNow, H: H };
  }
  /* ---------- 그림 크기 자동 조정 ----------
     글 칸이 얼마나 찼나: 글 묶음을 제 높이로 되돌려(.nat) 마지막 글의 아래 끝 ÷ 그림 칸 높이 */
  function textColOf(sp) { return sp.querySelector(":scope > .col:not(:has(> figure.ph))"); }
  function sideMidOff(sp) {
    var col = textColOf(sp);
    if (col) { col.classList.remove("side-mid"); col.style.removeProperty("--side-pad"); }
  }
  function textFillOf(slideEl, sp) {
    var col = textColOf(sp);
    if (!col || !col.clientHeight || !sp.clientHeight) return { fill: 1, used: 0, col: col };
    var last = col.lastElementChild;
    while (last && !last.offsetHeight) last = last.previousElementSibling;
    if (!last) return { fill: 0, used: 0, col: col };
    slideEl.classList.add("nat");
    var used = (last.getBoundingClientRect().bottom - col.getBoundingClientRect().top) / scaleOf(col);
    slideEl.classList.remove("nat");
    return { fill: used / sp.clientHeight, used: used, col: col };
  }
  /* 글 칸의 본문 한 줄에 들어가는 글자 수(어림): 칸 폭 ÷ 본문 글자 크기 */
  function charsPerLineOf(col) {
    var probe = col.querySelector("li, p, .row, .card") || col;
    var fs = parseFloat(getComputedStyle(probe).fontSize) || 36;
    return col.clientWidth / fs;
  }
  /* arrange 가 넘침 없이(본문 36, 그림 칸 줄임 없음) 끝난 뒤에 부른다. 돌려주는 값: 바뀐 그림 칸 상태(바꾸지 않았으면 받은 그대로)
     ① 글이 적고(0.75 아래) 그림이 칸 높이를 다 쓰지 못하면 그림 칸을 한 단계 넓힌다. 넘치거나, 글이 꽉 차거나(0.92 초과), 글 한 줄이 12자 아래가 되면 되돌린다
     ② 글이 꽉 차고(0.92 초과) 그림은 칸 높이를 다 쓰지 못해 헐렁하면 그림 칸을 한 단계 줄여 글 칸을 넓힌다. 글이 덜 차지 않으면 되돌린다 */
  function picBalance(slideEl, f, zone, pic, simLow) {
    if (!pic || !pic.known || pic.top) return pic;
    var p = picParts(zone);
    if (!p || p.sp.classList.contains("pic-top") || p.sp.classList.contains("pic-main")) return pic;
    var tf = textFillOf(slideEl, p.sp);
    if (!tf.col) return pic;
    /* 여러 칸으로 나뉜 묶음(비교의 두 쪽·카드·흐름·낱말·표)은 글 칸이 4열로 좁아지면 칸 속 글이 제 상자를 넘는다: 넓히지 않는다 */
    var boxed = !!tf.col.querySelector(":scope > :is(.compare,.cards,.flow,.vocab,.tbl-wrap,.options)");
    if (pic.roomy && pic.canGrow && !boxed && tf.fill < BAL_TEXT_BELOW) {
      var wide = picPlace(slideEl, zone, 0, simLow, true);
      var t2 = textFillOf(slideEl, p.sp);
      if (wide && wide.grown && !overflow(f) && t2.fill <= BAL_TEXT_FULL && charsPerLineOf(t2.col) >= BAL_MIN_CHARS && wide.h > pic.h) return wide;
      return picPlace(slideEl, zone, 0, simLow, false);
    }
    if (pic.roomy && !pic.last && tf.fill > BAL_TEXT_FULL) {
      var narrow = picPlace(slideEl, zone, 1, simLow, false);
      var t3 = textFillOf(slideEl, p.sp);
      if (narrow && !overflow(f) && t3.fill < tf.fill - 0.04) { narrow.shrunk = 1; return narrow; }
      return picPlace(slideEl, zone, 0, simLow, false);
    }
    return pic;
  }
  /* 그림 옆 글이 적으면(그림 높이의 0.6 아래) 글 묶음을 그림 높이의 가운데에 둔다. 자리는 한 번 재어 px 로 고정한다(발표 중 다시 움직이지 않는다).
     그림 높이까지 늘여 놓는 상자(카드·비교·흐름·낱말)와 발문이 글 칸에 들어온 장면, 편집 화면은 그대로 둔다 */
  function sideMid(slideEl, f, zone) {
    var p = picParts(zone);
    if (!p || slideEl.closest(".editing") || p.sp.classList.contains("pic-top") || p.sp.classList.contains("pic-main") || picRatio(p) <= 0) return;
    var col = textColOf(p.sp);
    if (!col || col.querySelector(":scope > :is(.cards,.compare,.flow,.vocab,.q-in-col,.qwrap)")) return;
    var picH = p.media.offsetHeight, tf = textFillOf(slideEl, p.sp);
    if (!picH || !tf.used || tf.used >= picH * SIDE_MID_BELOW) return;
    col.style.setProperty("--side-pad", Math.max(0, Math.floor((picH - tf.used) / 2)) + "px");
    col.classList.add("side-mid");
    if (overflow(f)) sideMidOff(p.sp);
  }
  /* 그림이 아직 뜨지 않았으면 뜬 뒤에 그 장면만 다시 맞춘다(그림 비율을 알아야 칸을 고른다) */
  function watchImages(slideEl) {
    [].forEach.call(slideEl.querySelectorAll(".fit img"), function (im) {
      /* 잘라 쓰는 그림의 크기 읽기용 그림(.fz-probe)은 free.js fitCrops 가 지켜본다: 여기서도 걸면 그림이 뜰 때 장면을 두 번 맞춘다(코드 검토 화면 L4) */
      if (im.complete || im.__tpWatch || im.classList.contains("fz-probe")) return;
      im.__tpWatch = true;
      var again = function () { im.__tpWatch = false; if (slideEl.isConnected) settle(slideEl); };
      im.addEventListener("load", again, { once: true });
      im.addEventListener("error", again, { once: true });
    });
  }

  /* ---------- 카드 줄 배치의 머리 칸 ---------- */
  /* 카드를 줄로 놓을 때(.v-rows) 머리 칸 폭: 장면에서 가장 긴 머리 글의 폭(카드마다 같은 폭이라 글 시작선이 맞는다).
     글자 크기 단계(본문 한 단계·키우기)가 바뀌어도 맞도록 머리 글자 크기(--t-head)의 배수로 둔다. 상한(32%·그림 옆 42%)은 CSS가 지킨다 */
  var ROW_HEAD_PAD = 1.04;                  /* 글꼴 반올림·굵기 차이로 머리가 꺾이지 않게 둔 여유 */
  function rowHeads(f) {
    [].forEach.call(f.querySelectorAll(".cards"), function (box) {
      box.style.removeProperty("--row-head");
      var k = 0;
      [].forEach.call(box.querySelectorAll(":scope > .card > .fr > b"), function (b) {
        if (!b.textContent.trim()) return;
        var fs = parseFloat(getComputedStyle(b).fontSize) || 0;
        if (!fs) return;
        b.style.width = "max-content"; b.style.whiteSpace = "nowrap";
        k = Math.max(k, b.offsetWidth / fs);
        b.style.width = ""; b.style.whiteSpace = "";
      });
      if (k > 0) box.style.setProperty("--row-head", "calc(var(--t-head) * " + (Math.ceil(k * ROW_HEAD_PAD * 100) / 100) + " + 4px)");
    });
  }

  /* ---------- 숫자 크기 ---------- */
  /* 핵심 수치의 숫자는 칸 폭에 맞춰 한 줄에 들어가는 가장 큰 크기로(54까지만 줄인다). 같은 줄의 숫자는 크기가 같다 */
  var NUM_MIN = 54;
  function numsFit(f) {
    [].forEach.call(f.querySelectorAll(".nums"), function (box) {
      box.style.removeProperty("--num-size");
      var bs = [].slice.call(box.querySelectorAll(".num > b"));
      if (!bs.length) return;
      var size = parseFloat(getComputedStyle(bs[0]).fontSize) || 96;
      /* 숫자가 칸 폭을 넘어 두 줄로 갈라졌는지(줄 높이 1.1) */
      var wide = function () { return bs.some(function (b) { return b.offsetHeight > size * 1.1 * 1.5; }); };
      while (wide() && size > NUM_MIN) { size = Math.max(NUM_MIN, size - 6); box.style.setProperty("--num-size", size + "px"); }
    });
  }

  /* ---------- 맞추기 ---------- */
  var STATE = ["step-1", "tight", "tight-2", "grow", "grow-2", "v-center", "nat", "fitted", "crowded"];
  function setVariant(slideEl, v) {
    var cur = slideEl.dataset.variant || "";
    if (cur) slideEl.classList.remove(cur);
    if (v) slideEl.classList.add(v);
    slideEl.dataset.variant = v || "";
  }
  /* 내용이 내용 칸을 얼마나 채우나(0~1+): 늘어나는 상자를 제 높이로 되돌려(.nat) 잰다 */
  function fillOf(slideEl, zone) {
    slideEl.classList.add("nat");
    var zr = zone.getBoundingClientRect(), bottom = zr.top, any = false;
    [].forEach.call(zone.children, function (ch) {
      if (!ch.offsetHeight) return;
      any = true;
      bottom = Math.max(bottom, ch.getBoundingClientRect().bottom);
    });
    slideEl.classList.remove("nat");
    /* 위 여백(가운데 두기)과 아래 여백(답·해설 자리)은 내용이 쓸 수 있는 높이에서 뺀다 */
    var k = scaleOf(zone), cs = getComputedStyle(zone);
    var top = zr.top + (parseFloat(cs.paddingTop) || 0) * k, room = zr.bottom - (parseFloat(cs.paddingBottom) || 0) * k - top;
    return any && room > 0 ? (bottom - top) / room : 1;
  }
  /* 내용이 적어도 내용 칸 높이를 다 쓰는 묶음(활동: 단계 카드 + 안내 판): 가운데로 모으지 않는다 — 두 칸의 위·아래 끝선이 내용 칸에 맞는다 */
  function fillsZone(zone) { return !!zone.querySelector(":scope > .act"); }
  /* 키울 수 있는 장면이면 맨 바깥 묶음의 항목 수를, 아니면 -1 을 돌려준다.
     그림 칸·원문·영상·차트·실험 기록처럼 칸 크기가 내용으로 정해진 장면은 키우지 않는다 */
  function growable(slideEl, zone) {
    /* 활동 장면은 단계 카드와 안내 판이 내용 칸 높이를 채우고, 글 크기는 단계 수·길이로 정한다(render.js as-big): 키우지 않는다 */
    if (fillsZone(zone)) return -1;
    if (zone.querySelector(":scope > .split, :scope > .chart-wrap, :scope > .reading, :scope > .embed-wrap, :scope > .lab, :scope > .map-wrap")) return -1;
    /* 항목 수는 맨 바깥 묶음에서만 센다(비교의 두 쪽, 선택지의 안, 카드…). 그 안의 작은 글머리는 세지 않는다 */
    var box = zone.querySelector(":scope > :is(.compare,.options,.cards,.flow,.vocab,.nums,.tline,ul.pts,ol.sum,ul.think,.ask,.quiz,.order)");
    if (!box) return zone.querySelector(":scope > :is(.tbl-wrap,.act,.solve,.lead), :scope > div > .lead") ? 99 : -1;
    return box.querySelectorAll(":scope > :is(li,.row,.card,.voc,.num,.opt-col,.side,.ask-c,.opt,.ord)").length;
  }
  /* 한 단계 키워 본다. 넘치거나 내용 칸을 거의 다 채우게 되면 되돌린다. 돌려주는 값: 키운 뒤의 채움 비율 */
  var GROW_FULL = 0.92;
  function tryGrow(slideEl, f, zone, cls) {
    slideEl.classList.add(cls); numsFit(f);
    if (overflow(f) || fillOf(slideEl, zone) > GROW_FULL) { slideEl.classList.remove(cls); numsFit(f); }
    return fillOf(slideEl, zone);
  }
  /* 답·해설이 펼쳐질 자리(내용 칸 아래 여백). 발문의 답은 제 질문 바로 아래, 확인 문제의 해설은 띠 자리에 뜬다.
     미리 비워 두면 발표 중 답이 열려도 다른 글이 밀리거나 덮이지 않는다(디자인 규칙 6-2). 편집 화면과 이미 펼쳐진 답은 세지 않는다 */
  function reserveOf(slideEl, f, zone) {
    if (slideEl.closest(".editing")) return 0;
    var room = 0;
    [].forEach.call(zone.querySelectorAll(":scope > .qwrap[data-a]"), function (q) {
      var box = q.querySelector(":scope > .qa");
      if (!box || !box.offsetHeight) room += ANSWER_ROOM;
    });
    /* 확인 문제의 해설 한 줄은 보기 묶음 바로 아래에 뜬다: 해설 글이 있고 아직 열리지 않았을 때 그 자리를 비워 둔다 */
    var quiz = zone.querySelector(':scope > .quiz[data-answer]:not([data-answer="-1"])');
    if (quiz && quiz.dataset.exp && !zone.querySelector(":scope > .exp-line")) room += EXPLAIN_ROOM;
    return room;
  }
  /* 그림 칸이 있는 장면의 발문은 내용 칸 아래에 장면 폭 전체로 놓는다. 그러면 그림 칸이 발문 높이만큼 낮아지는데,
     제목이 두 줄이고 띠까지 있어 그림(특히 움직이는 그림)이 들어갈 높이가 모자라면 발문을 글 칸 아래로 옮긴다(그림 칸은 내용 칸 높이를 다 쓴다) */
  function questionToCol(zone) {
    var col = zone.querySelector(":scope > .split > .col:not(:has(> figure.ph))");
    var qs = [].slice.call(zone.querySelectorAll(":scope > .qwrap, :scope > .q-ans"));
    if (!col || !qs.length) return false;
    qs.forEach(function (q) { q.classList.add("q-in-col"); col.appendChild(q); });
    return true;
  }
  function questionHome(zone) {
    [].forEach.call(zone.querySelectorAll(":scope > .split > .col > .q-in-col"), function (q) { q.classList.remove("q-in-col"); zone.appendChild(q); });
  }
  /* 영상 칸(16:9 · 폭 920 = 높이 517)은 제목이 두 줄이면 내용 칸(484)보다 높아 넘친다: 그때만 칸 높이에 맞는 폭으로 좁힌다(옆 글 칸이 그만큼 넓어진다).
     2026-12-02 템플릿 전체 검사: 제목 글꼴 폭이 넓은 템플릿 4종에서 27자 제목이 두 줄로 꺾여 영상 장면이 33px 넘쳤다. 돌려주는 값: 좁혔는가 */
  function embedFit(zone) {
    var wrap = zone.querySelector(":scope > .embed-wrap"), box = wrap && wrap.querySelector(":scope > .embed-box");
    if (!box || !box.offsetHeight) return false;
    var room = wrap.clientHeight, w = Math.floor(room * 16 / 9);
    if (box.offsetHeight <= room || w < EMBED_MIN_W) return false;
    wrap.style.setProperty("--embed-w", w + "px");
    return true;
  }
  /* 넘침 처리: ① 다른 배치 ② 본문 한 단계 ③ 간격 좁히기 ④ 그림 칸 한 단계씩 ⑤ 발문을 글 칸으로. reserve 는 내용 칸 아래에 비워 둘 높이 */
  function arrange(slideEl, f, zone, alts, reserve, inCol, simLow) {
    function place(shrink) { return picPlace(slideEl, zone, shrink, simLow); }
    ["step-1", "tight"].forEach(function (c) { slideEl.classList.remove(c); });
    zone.style.paddingBottom = reserve ? reserve + "px" : "";
    var embed = zone.querySelector(":scope > .embed-wrap");
    if (embed) embed.style.removeProperty("--embed-w");
    setVariant(slideEl, slideEl.dataset.v0 || "");
    bandFit(f); expSide(slideEl, f, zone, false);
    var st = { step: 0, shrink: 0, tight: false, pic: place(0), over: false, simLow: !!simLow };
    numsFit(f);
    st.over = overflow(f);
    /* 영상 칸이 내용 칸보다 높아 넘치는 것이면 글자를 줄이기 전에 칸부터 맞춘다 */
    if (st.over && embed && embedFit(zone)) st.over = overflow(f);
    for (var i = 0; st.over && i < alts.length; i++) { setVariant(slideEl, alts[i]); numsFit(f); st.over = overflow(f); }
    if (st.over && f.querySelector(":scope > .exp-band")) { expSide(slideEl, f, zone, true); numsFit(f); st.over = overflow(f); }
    if (st.over) { slideEl.classList.add("step-1"); st.step = 1; bandFit(f); expFit(f); if (st.pic) st.pic = place(st.shrink); numsFit(f); st.over = overflow(f); }
    if (st.over) { slideEl.classList.add("tight"); st.tight = true; expFit(f); if (st.pic) st.pic = place(st.shrink); st.over = overflow(f); }
    while (st.over && st.pic && !st.pic.last) { st.shrink += 1; st.pic = place(st.shrink); st.over = overflow(f); }
    if (st.over && st.pic && !inCol && questionToCol(zone)) return arrange(slideEl, f, zone, alts, 0, true, simLow);
    /* 움직이는 그림이 하한 크기로는 들어가지 않으면 더 작은 칸을 허락하고 처음부터 다시 맞춘다(검사기가 그림 속 글자 작음으로 알린다) */
    if (st.over && st.pic && !simLow && zone.querySelector(":scope > .split figure.ph > .sim-box")) { questionHome(zone); return arrange(slideEl, f, zone, alts, reserve, false, true); }
    return st;
  }
  /* 그림 옆 글 칸이 한참 비면(절반 아래) 글을 한 단계 키운다 */
  function splitGrow(slideEl, f, zone) {
    var p = picParts(zone);
    if (!p) return;
    var col = p.sp.querySelector(":scope > .col:not(:has(> figure.ph))");
    if (!col || !col.clientHeight) return;
    var last = col.lastElementChild;
    while (last && !last.offsetHeight) last = last.previousElementSibling;
    if (!last) return;
    /* 글 묶음은 그림 높이까지 늘여 놓으므로(deck-types.css) 제 높이로 되돌려(.nat) 글이 실제로 얼마나 차는지 잰다 */
    var room = p.sp.clientHeight;
    slideEl.classList.add("nat");
    var used = (last.getBoundingClientRect().bottom - col.getBoundingClientRect().top) / scaleOf(col);
    slideEl.classList.remove("nat");
    if (!room || used / room >= FILL_GROW) return;
    slideEl.classList.add("grow");
    if (overflow(f)) slideEl.classList.remove("grow");
  }

  /* 내용 칸만 줄여 그리기(crowded 장면과 편집 화면의 덧칸용). 제목·띠·바닥글은 그대로 둔다 */
  function zoneShrink(slideEl, f, zone, pic, shrink, simLow) {
    var z = 1, H0 = zone.clientHeight, over = true;
    zone.style.flex = "none";
    while (over && z > EMERGENCY_MIN) {
      z = Math.round((z - 0.04) * 100) / 100;
      zone.style.zoom = String(z);
      /* 줄인 만큼 칸 높이를 늘려 내용 칸 자리를 그대로 채운다(브라우저마다 zoom 안의 높이 계산이 달라 재어서 맞춘다) */
      zone.style.height = (H0 / z) + "px";
      var got = zone.getBoundingClientRect().height / scaleOf(f);
      if (got && Math.abs(got / H0 - 1) > 0.01) zone.style.height = (H0 / z) * (H0 / got) + "px";
      if (pic) picPlace(slideEl, zone, shrink, simLow);
      over = overflow(f);
    }
  }

  /* 지도 칸(.map-box): 칸의 실제 크기로 지도를 다시 그린다. 크기를 CSS 로 줄이면 지도 속 글자도 같이 줄어들기 때문에
     그림을 줄이지 않고 그 크기에 맞는 지도를 새로 만든다. 이미 나타난 단계(.on)는 그대로 둔다 */
  function fitMaps(slideEl) {
    var M = g.TeachpodMaps;
    if (!M || !M.render) return;
    [].forEach.call(slideEl.querySelectorAll(".map-box[data-map]"), function (box) {
      var w = box.clientWidth, h = box.clientHeight, spec, res, on = 0;
      if (w < 160 || h < 140) return;
      if (box.querySelector("svg.tp-map") && Math.abs(+box.dataset.w - w) < 3 && Math.abs(+box.dataset.h - h) < 3) return;
      try { spec = JSON.parse(box.dataset.map); res = M.render(spec, { w: w, h: h, mode: box.dataset.mode, stepBase: +box.dataset.sb || 0 }); } catch (e) { return; }
      if (!res || !res.svg) return;
      [].forEach.call(box.querySelectorAll(".f.on[data-s]"), function (e) { on = Math.max(on, +e.dataset.s); });
      /* 시네마틱 제 클릭 효과로 밀린 단계(cine-render shiftHTML)를 다시 그린 지도에도 똑같이 적용한다 */
      var sl = box.closest(".slide"), k = sl && sl.hasAttribute("data-cslot") ? +sl.getAttribute("data-cslot") : -1;
      if (k >= 0) res = { svg: String(res.svg).replace(/(\sdata-s=")(\d+)"/g, function (m0, pre, n) { return pre + (+n >= k ? +n + 1 : +n) + '"'; }) };
      box.innerHTML = res.svg; box.dataset.w = w; box.dataset.h = h;
      if (on) [].forEach.call(box.querySelectorAll(".f[data-s]"), function (e) { e.classList.toggle("on", +e.dataset.s <= on); });
    });
  }

  /* 맞춘 뒤, 글꼴을 받는 중이었으면 표시해 둔다(fontMark): 글꼴이 다 오면 그 장면을 다시 맞춘다 */
  function settle(slideEl) {
    var z = settleCore(slideEl);
    fontMark(slideEl);
    return z;
  }
  function settleCore(slideEl) {
    /* 자유 편성 장면: 격자 맞춤은 free.js 가 하고, 틀 손질(제목 칸·띠·머리글 줄·그림 기다리기·지도)은 여기 함수를 넘겨 함께 쓴다 */
    if (slideEl && g.DeckFree && slideEl.classList.contains("t-free"))
      return g.DeckFree.settle(slideEl, { titleFit: titleFit, solidMarks: solidMarks, headRoom: headRoom, watchImages: watchImages, fitMaps: fitMaps, bandFit: bandFit });
    var f = slideEl && slideEl.querySelector(".fit");
    if (!f) return 1;
    var zone = zoneOf(f);
    coverRoom(slideEl);
    solidMarks(slideEl);
    var hidden = [].slice.call(f.querySelectorAll(".f:not(.on)"));
    hidden.forEach(function (e) { e.classList.add("measuring"); });
    /* 편집기에서 옮긴 상자(translate)는 넘침을 잴 때 원래 자리로 본다 */
    slideEl.classList.add("fit-measuring");
    var lean = !!slideEl.closest(".editing");
    slideEl.classList.toggle("edit-lean", lean);
    STATE.forEach(function (c) { slideEl.classList.remove(c); });
    delete slideEl.dataset.over;
    f.style.removeProperty("--z");
    var step = 0, over = false;
    titleFit(f);
    rowHeads(f);
    /* 제목뿐인 장면(.v-solo)은 내용 칸이 없다: 표지형처럼 넘침만 본다 */
    if (zone && !slideEl.classList.contains("v-solo")) {
      zone.style.zoom = ""; zone.style.paddingTop = ""; zone.style.paddingBottom = ""; zone.style.height = ""; zone.style.flex = "";
      var alts = (slideEl.dataset.alts || "").split(",").filter(Boolean);
      /* 답·해설 자리를 비워 두고 맞춰 본다. 그러느라 본문을 줄여야 하면 자리를 비우지 않는다(발표 화면은 장면 아래 띠로 띄운다) */
      questionHome(zone);
      var reserve = reserveOf(slideEl, f, zone);
      var st = arrange(slideEl, f, zone, alts, reserve);
      if (reserve && (st.over || st.step)) { questionHome(zone); reserve = 0; st = arrange(slideEl, f, zone, alts, 0); }
      /* 마지막 간격 단계: 흐름·실험·풀이 장면이 위 단계를 다 쓰고도 넘치면 안 여백을 한 번 더 좁혀(.tight-2) 처음부터 다시 맞춘다.
         그래도 넘치면 되돌린다(넘친 장면의 모습은 예전 그대로). 여기 올 때 reserve 는 0 이다(넘친 장면은 답 자리를 비우지 않는다) */
      if (st.over && zone.querySelector(TIGHT2)) {
        slideEl.classList.add("tight-2");
        questionHome(zone);
        var st2 = arrange(slideEl, f, zone, alts, 0);
        if (st2.over) { slideEl.classList.remove("tight-2"); questionHome(zone); st2 = arrange(slideEl, f, zone, alts, 0); }
        st = st2;
      }
      var shrink = st.shrink, pic = st.pic;
      step = st.step; over = st.over;
      /* 모자랄 때: 키우기(두 단계까지) → 묶음을 가운데로 */
      if (!over && step === 0 && !shrink) {
        if (pic) {
          /* 그림 크기 자동 조정 → (넓히지 않았으면) 글 한 단계 키우기 → 글이 적으면 그림 높이의 가운데로 */
          pic = picBalance(slideEl, f, zone, pic, st.simLow);
          if (pic && pic.shrunk) shrink = pic.shrunk;
          if (!pic || !pic.grown) splitGrow(slideEl, f, zone);
          sideMid(slideEl, f, zone);
        }
        else {
          var fill = fillOf(slideEl, zone), items = growable(slideEl, zone);
          if (items >= 0 && fill < FILL_GROW) fill = tryGrow(slideEl, f, zone, "grow");
          if (items >= 0 && items <= GROW2_ITEMS && fill < FILL_GROW && slideEl.classList.contains("grow")) fill = tryGrow(slideEl, f, zone, "grow-2");
          if (fill < FILL_CENTER && !slideEl.closest(".editing") && !fillsZone(zone) && !zone.querySelector(":scope > .split, :scope > .map-wrap")) {
            /* 가운데 자리는 한 번 재어 px로 고정한다 — 발표 중 답이 펼쳐질 때 내용이 다시 가운데로 움직이지 않고 아래로만 자란다 */
            slideEl.classList.add("v-center");
            var room = zone.clientHeight - reserve;
            var pad = Math.floor((1 - fillOf(slideEl, zone)) * room / 2);
            zone.style.paddingTop = Math.max(0, pad) + "px";
            /* 가운데에 두느라 넘치면(칸 최소 높이 때문에) 가운데 두기를 거둔다 */
            if (overflow(f)) { slideEl.classList.remove("v-center"); zone.style.paddingTop = ""; }
          }
        }
      }
      /* ⑤ 그래도 넘치면 crowded: 겹친 채로 두지 않게 내용 칸만 줄여 그린다(제목·띠는 그대로) */
      if (over) {
        slideEl.dataset.over = overflowWhy(f);
        zoneShrink(slideEl, f, zone, pic, shrink, st.simLow);
      }
      /* 편집 화면: 빈 입력 칸·예상 답 칸은 빼고 쟀다(발표 화면과 같은 배치·같은 넘침 판정).
         그 칸들을 다시 보이게 했을 때 자리가 모자라면 편집 화면에서만 내용 칸을 줄여 겹치지 않게 한다 */
      if (lean) {
        slideEl.classList.remove("edit-lean");
        if (!over && overflow(f)) zoneShrink(slideEl, f, zone, pic, shrink, st.simLow);
      }
    } else { coverFit(slideEl, f); coverRoom(slideEl); over = overflow(f); }
    headRoom(slideEl);
    watchImages(slideEl);
    fitMaps(slideEl);
    slideEl.classList.remove("fit-measuring");
    hidden.forEach(function (e) { e.classList.remove("measuring"); });
    slideEl.classList.toggle("fitted", step > 0);
    slideEl.classList.toggle("crowded", over || movedOut(slideEl));
    slideEl.dataset.zoom = "1";
    slideEl.dataset.step = String(step);
    /* 돌려주는 값: 본문을 줄인 비율(편집기의 "글자 N%로 줄여 맞춤" 표시용). 줄이지 않았으면 1 */
    return step ? Math.round(30 / 36 * 100) / 100 : 1;
  }

  /* ---------- 준비 끝 신호 (글꼴 · 그림) ----------
     같은 덱·같은 템플릿인데 잴 때마다 배치가 달라지던 까닭(참고/배치-흔들림-조사.md): 글꼴 파일은 그 글꼴을 쓰는 글이 화면에 놓인 뒤에야 받기 시작하는데,
     "글꼴 다 받음"(document.fonts.ready)을 장면을 그리기 전에 한 번만 기다리고 쟀다. 굵은 글꼴·제목 글꼴처럼 장면마다 새로 필요한 글꼴이
     늦게 오면(바쁜 PC) 대신 쓰는 글꼴의 폭으로 맞춘 배치가 그대로 남았다.
     ready(장면) 은 ① 그 장면에 필요한 글꼴 ② 그 장면의 그림(바탕 그림 포함)이 다 온 뒤에 맞추고, 맞추다가 새 글꼴이 필요해지면 한 번 더 맞춘다.
     한도(기본 4초) 안에 다 오지 않으면 온 데까지로 맞추고 무엇을 못 기다렸는지 장면에 적는다(data-ready). 검사기·품질 고리·그림/PPT 찍기가 이것을 기다린다.
     이 파일에 둔 까닭: 맞춤(settle)·바탕 그림 비율 기억(RATIOS)과 한 몸이라 따로 떼면 화면마다 스크립트 줄을 더 넣어야 한다 */
  var READY_MS = 4000, FRAME_MS = 120, FONT_ROUNDS = 8;
  var FONT_WAIT = [], fontWired = false;
  function fontsBusy() { return typeof document !== "undefined" && !!document.fonts && document.fonts.status === "loading"; }
  function refit(slideEl) {
    if (!slideEl || !slideEl.isConnected) return;
    if (g.DeckRender && g.DeckRender.fit) g.DeckRender.fit(slideEl); else settle(slideEl);
  }
  /* 글꼴을 받는 중에 맞춘 장면을 적어 두었다가, 다 받으면(loadingdone) 그 장면들만 다시 맞춘다(발표 화면·편집 화면·작은 그림 모두) */
  function fontMark(slideEl) {
    if (!slideEl || !fontsBusy()) return;
    if (FONT_WAIT.indexOf(slideEl) < 0) FONT_WAIT.push(slideEl);
    if (fontWired || !document.fonts.addEventListener) return;
    fontWired = true;
    document.fonts.addEventListener("loadingdone", function () { FONT_WAIT.splice(0).forEach(refit); });
  }
  function waitMs(ms) { return new Promise(function (r) { setTimeout(function () { r(false); }, ms); }); }
  /* p 가 ms 안에 끝나면 true, 아니면 false (실패해도 끝난 것으로 본다) */
  function within(p, ms) {
    if (ms <= 0) return Promise.resolve(false);
    var done = function () { return true; };
    return Promise.race([Promise.resolve(p).then(done, done), waitMs(ms)]);
  }
  /* 화면이 두 번 그려질 때까지. 숨은 창에서는 그리기 신호가 오지 않을 수 있어 시간으로도 넘어간다 */
  function frames() {
    var raf = g.requestAnimationFrame;
    if (!raf) return waitMs(0);
    return within(new Promise(function (r) { raf(function () { raf(r); }); }), FRAME_MS);
  }
  /* 이 장면에 필요한 글꼴이 다 올 때까지: 배치를 한 번 돌려 글꼴을 요청하게 하고, 받는 중이면 끝나길 기다린다.
     받은 글꼴에 없는 글자가 있으면 다음 글꼴을 또 요청하므로 몇 번 되풀이한다. 돌려주는 값 { ok, waited } */
  function fontsSettled(slideEl, left) {
    var waited = false, rounds = 0;
    if (typeof document === "undefined" || !document.fonts || !document.fonts.ready) return Promise.resolve({ ok: true, waited: false });
    function round() {
      void slideEl.offsetHeight;
      if (!fontsBusy()) return Promise.resolve({ ok: true, waited: waited });
      if (left() <= 0 || rounds++ >= FONT_ROUNDS) return Promise.resolve({ ok: false, waited: waited });
      waited = true;
      return within(document.fonts.ready, left()).then(function (done) { return done ? round() : { ok: false, waited: true }; });
    }
    return round();
  }
  /* 이 장면의 그림이 다 올 때까지(실패한 그림도 '끝난 것'). 바탕 그림(표지)은 따로 읽어 가로÷세로를 기억해 둔다(coverWhole 이 쓴다) */
  function imagesSettled(slideEl, left) {
    var waits = [];
    var imgs = [].slice.call(slideEl.querySelectorAll("img"));
    imgs.forEach(function (im) {
      if (im.complete) return;
      waits.push(new Promise(function (r) { im.addEventListener("load", r, { once: true }); im.addEventListener("error", r, { once: true }); }));
    });
    [].forEach.call(slideEl.querySelectorAll('[style*="background-image"]'), function (el) {
      var m = /url\(["']?(.*?)["']?\)/.exec(el.style.backgroundImage || ""), src = m && m[1];
      if (!src || RATIOS[src] > 0 || RATIOS[src] === -1) return;
      waits.push(new Promise(function (r) {
        var im = new Image();
        im.onload = function () { RATIOS[src] = im.naturalWidth > 0 && im.naturalHeight > 0 ? im.naturalWidth / im.naturalHeight : -1; r(); };
        im.onerror = function () { RATIOS[src] = -1; r(); };
        im.src = src;
      }));
    });
    /* 기다릴 그림이 없으면 남은 시간과 상관없이 '다 왔다'(글꼴을 기다리느라 시간을 다 써도 그림 탓으로 적지 않는다) */
    return (waits.length ? within(Promise.all(waits), left()) : Promise.resolve(true)).then(function (ok) {
      /* 그림을 다 풀어 둔다(찍을 때 빈 칸으로 찍히지 않게). 깨진 그림은 그대로 둔다 */
      var decs = imgs.filter(function (im) { return im.complete && im.naturalWidth > 0 && im.decode; }).map(function (im) { return im.decode().catch(function () { /* 풀지 못한 그림 */ }); });
      return within(Promise.all(decs), left()).then(function () { return ok; });
    });
  }
  /* 돌려주는 값(Promise): { ok, fonts, images, broken(불러오지 못한 그림 수), state, ms }. state 는 장면의 data-ready 에도 적는다:
     "ok" · "fonts"(글꼴을 다 못 기다림) · "images"(그림을 다 못 기다림) · "broken"(불러오지 못한 그림이 있음) — 여럿이면 빈칸으로 잇는다 */
  function ready(slideEl, opts) {
    var limit = (opts && opts.timeout) || READY_MS, t0 = Date.now();
    var left = function () { return Math.max(0, limit - (Date.now() - t0)); };
    var st = { fonts: true, images: true };
    if (!slideEl || typeof document === "undefined") return Promise.resolve({ ok: false, fonts: false, images: false, broken: 0, state: "none", ms: 0 });
    return fontsSettled(slideEl, left)
      .then(function (fr) { st.fonts = fr.ok; return imagesSettled(slideEl, left); })
      .then(function (ok) { st.images = ok; return frames(); })
      .then(function () { refit(slideEl); return fontsSettled(slideEl, left); })
      .then(function (fr) {
        /* 맞추면서 글자 단계·배치가 바뀌어 새 글꼴을 받았으면 그 글꼴로 한 번 더 맞춘다 */
        if (!fr.ok) st.fonts = false;
        if (fr.waited) refit(slideEl);
        var broken = [].filter.call(slideEl.querySelectorAll("img"), function (im) { return im.complete && !im.naturalWidth && !!im.getAttribute("src"); }).length;
        var state = [st.fonts ? "" : "fonts", st.images ? "" : "images", broken ? "broken" : ""].filter(Boolean).join(" ") || "ok";
        slideEl.dataset.ready = state;
        return { ok: st.fonts && st.images, fonts: st.fonts, images: st.images, broken: broken, state: state, ms: Date.now() - t0 };
      });
  }

  g.DeckLayout = { pick: pick, bandFor: bandFor, settle: settle, ready: ready, overflow: overflow, overflowWhy: overflowWhy, zoneOf: zoneOf, FRAMELESS: FRAMELESS };
})(typeof window !== "undefined" ? window : globalThis);

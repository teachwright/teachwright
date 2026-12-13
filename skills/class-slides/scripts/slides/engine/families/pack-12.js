/* 디자인 묶음 12: 초록 칠판 투사 (디자인 5개 × 분필 색 10가지)
   교실 초록 칠판에 빔프로젝터로 쏜다. 검정(#000)은 빛을 쏘지 않아 칠판색이 그대로 비치므로
   바탕 · 카드 · 상자는 모두 #000을 유지하고, 글자와 선만 분필처럼 밝고 굵게 칠한다. 넓은 면은 밝게 칠하지 않는다.
   표지 · 장 표지 · 마무리는 DeckKit.cover/section/finale 을 쓰지 않고, '검정 면 + 강조색 굵은 테두리 · 밑줄'로 직접 꾸민다.
   글 자리 60%는 테두리 상자의 크기로, 무늬 40%는 오른쪽 640 × 900 칸의 분필 무늬로 지킨다.
   내용 요소에는 자리 · 크기 · 여백 · 기울임 · 글자 크기를 직접 정하지 않는다(장식은 가상 요소로만). */
(function (g) {
  "use strict";
  var F = g.DeckFamilies || (g.DeckFamilies = []);
  var K = g.DeckKit;

  /* ---------- 색 도우미: 실제 칠판색(짙은 초록) 위에서도 글자 대비 5:1 이상을 코드로 보장한다 ---------- */
  var BOARD = "#2f4a3c";
  function h2r(h) { h = h.replace("#", ""); return [parseInt(h.substr(0, 2), 16), parseInt(h.substr(2, 2), 16), parseInt(h.substr(4, 2), 16)]; }
  function r2h(r) { return "#" + r.map(function (v) { v = Math.max(0, Math.min(255, Math.round(v))); return (v < 16 ? "0" : "") + v.toString(16); }).join(""); }
  function mix(a, b, t) { var x = h2r(a), y = h2r(b); return r2h([0, 1, 2].map(function (i) { return x[i] * (1 - t) + y[i] * t; })); }
  function lum(h) {
    var c = h2r(h).map(function (v) { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); });
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
  }
  function cr(a, b) { var x = lum(a), y = lum(b); if (x < y) { var t = x; x = y; y = t; } return (x + 0.05) / (y + 0.05); }
  /* 칠판색 위에서 5:1이 될 때까지 흰색 쪽으로 밝힌다 */
  function lift(c) { var t = 0, o = c; while (cr(o, BOARD) < 5 && t < 1) { t += 0.04; o = mix(c, "#ffffff", t); } return o; }
  function rgba(h, a) { var c = h2r(h); return "rgba(" + c[0] + "," + c[1] + "," + c[2] + "," + a + ")"; }

  /* 분필 색 조합: 글씨 분필 · 강조 분필 · 보조 분필 · 형광 분필. 바탕은 언제나 #000 */
  function C(name, ink, accent, accent2, mark) {
    var acc = lift(accent);
    return {
      name: name,
      vars: {
        bg: "#000000", sheet: "#000000", card: "#000000",
        ink: lift(ink), muted: lift(mix(ink, "#000000", 0.14)), line: mix(ink, "#000000", 0.24),
        accent: acc, "accent-text": acc, "accent-ink": "#000000", "accent-soft": rgba(acc, 0.16),
        accent2: lift(accent2), mark: lift(mark)
      }
    };
  }
  var CH = {
    white: C("흰 분필", "#ffffff", "#ffe45c", "#ff9ec7", "#ffe45c"),
    yellow: C("노랑 분필", "#fff7d1", "#ffd84a", "#8fdcff", "#c6f57a"),
    pink: C("분홍 분필", "#ffffff", "#ff9ec7", "#ffe45c", "#ffc9e0"),
    sky: C("하늘 분필", "#f2fbff", "#8fdcff", "#ffd166", "#c8f0ff"),
    lime: C("연두 분필", "#fbffef", "#c6f57a", "#ffb48a", "#e6ffb0"),
    orange: C("주황 분필", "#fff8ee", "#ffb15c", "#9fe0ff", "#ffd6a8"),
    violet: C("보라 분필", "#fbf7ff", "#d2b6ff", "#ffe45c", "#e6d9ff"),
    mint: C("민트 분필", "#f0fffa", "#7ff0c8", "#ff9ec7", "#c2ffe9"),
    mono: C("백묵 단색", "#fffdf4", "#ffffff", "#fff0a8", "#ffffff"),
    coral: C("산호 분필", "#fffaf7", "#ff9e8a", "#a8e8ff", "#ffd2c7"),
    lemon: C("레몬 하늘", "#ffffff", "#fff27a", "#7fd6ff", "#fff27a"),
    cream: C("크림 주황", "#fff1d6", "#ffc46b", "#ff9ec7", "#ffe0a8")
  };
  /* 칠판 투사: 색 체계는 바탕에 강조색을 섞지 않는다(tint 0). 카드는 검정 그대로 두고 테두리만 쓴다 */
  function pick(keys) {
    return keys.map(function (k) {
      var v = K.tone(CH[k].vars, { tint: 0 });
      v.card = "#000000";
      return { name: CH[k].name, vars: v };
    });
  }

  /* ---------- CSS 도우미 ---------- */
  function S(list) { return list.map(function (s) { return "@ " + s; }).join(","); }
  function R(list, body) { return S(list) + "{" + body + "}"; }
  /* 상자 열세 가지(DeckKit.BOX)는 한 규칙에 전부 넣는다: 일부만 꾸미면 검사에서 걸린다 (활동 단계 카드 ol.act-steps li 를 2026-12-02 더함) */
  var BOX12 = [".card", ".box", ".side", ".voc", ".opt-col", ".act-meta", "ol.act-steps li", ".flow li", ".ask-c", "ul.think li", ".doc-card", ".tbl-wrap", ".sv-prob"];
  /* 상자 바탕을 바꾸면 자료 종이 글자(엔진의 진한 고정색)도 칠판 글자색으로 — 칠판 분할 · 굵은 괘선에서 자료 글이 묻히던 것 */
  function boxAll(body) { return R(BOX12, body) + K.DOC_INK; }
  /* 가림막 그림(작은 장식): 선 모양만 쓰고 색은 background 변수로 칠한다 */
  function sv(w, h, body) { return "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 " + w + " " + h + "'>" + body + "</svg>"; }
  function stroke(d, w) { return "<path d='" + d + "' fill='none' stroke='#000' stroke-width='" + w + "' stroke-linecap='round' stroke-linejoin='round'/>"; }
  function url(svg) { return 'url("data:image/svg+xml,' + encodeURIComponent(svg) + '")'; }
  function mask(svg, size, rep, pos) {
    var u = url(svg), s = "-webkit-mask-image:" + u + ";mask-image:" + u + ";";
    s += "-webkit-mask-size:" + (size || "100% 100%") + ";mask-size:" + (size || "100% 100%") + ";";
    s += "-webkit-mask-repeat:" + (rep || "no-repeat") + ";mask-repeat:" + (rep || "no-repeat") + ";";
    s += "-webkit-mask-position:" + (pos || "0 0") + ";mask-position:" + (pos || "0 0") + ";";
    return s;
  }
  function fam(o, keys) { o.palettes = pick(keys); o.vars = Object.assign({}, o.palettes[0].vars); F.push(o); }

  /* 표지형 세 장면의 무늬 칸(오른쪽 40% = 640 × 900). 그림은 한 색(검정)으로 그리고 색은 accent 변수로 칠한다 */
  function patt(body) { return "background:var(--accent);" + K.mask(body, "0 0 640 900"); }
  /* 표지형 장면: 왼쪽 글 자리 60% 안에 굵은 테두리 상자(frame), 오른쪽 40%에 분필 무늬(pattern) */
  function scenes(frame, pattern) {
    /* 세 장면의 무늬 · 테두리 칸은 내용 요소가 아니므로 자리 · 크기를 정한다. 본문 규칙이 남긴 크기 · 테두리는 지운다 */
    var FR = "content:'';position:absolute;left:48px;right:600px;top:48px;bottom:52px;width:auto;height:auto;border-radius:0;background:none;box-shadow:none;-webkit-mask:none;mask:none;" + frame;
    var PT = "content:'';position:absolute;left:960px;right:0;top:0;bottom:0;width:auto;height:auto;border:0;border-radius:0;" + patt(pattern);
    return [
      "@ .t-cover .deco::before{" + FR + "}",
      "@ .t-cover .deco::after{" + PT + "}",
      /* 장 표지 · 마무리도 표지와 같은 구도: 글 자리 60% 테두리 상자(가상 요소) + 오른쪽 40% 무늬 */
      "@ .t-section .deco::before{" + FR + "}",
      "@ .t-section .deco::after{" + PT + "}",
      "@ .t-finale .deco::before{" + FR + "}",
      "@ .t-finale .deco::after{" + PT + "}"
    ];
  }
  /* 640 × 900 무늬 그림 조각 */
  function ln(d, w) { return "<path d='" + d + "' fill='none' stroke='#000' stroke-width='" + w + "' stroke-linecap='round' stroke-linejoin='round'/>"; }
  function gridBody() {
    var d = "", x, y;
    for (x = 80; x < 640; x += 80) d += "M" + x + " 0V900";
    for (y = 90; y < 900; y += 90) d += "M0 " + y + "H640";
    return ln(d, 4);
  }
  function ruleBody() {
    var d = "", y;
    for (y = 70; y < 900; y += 70) d += "M0 " + y + "H640";
    return ln(d, 7);
  }
  var STAR_PTS = "50,7 61,38 94,38 67,58 77,91 50,71 23,91 33,58 6,38 39,38";
  function starAt(x, y, s) { return "<polygon points='" + STAR_PTS + "' transform='translate(" + x + " " + y + ") scale(" + s + ")' fill='none' stroke='#000' stroke-width='6' stroke-linejoin='round'/>"; }
  var SCRIBBLE_BODY = starAt(110, 120, 1.8) + starAt(430, 560, 2.4) + starAt(200, 700, 1.2) +
    ln("M60 380C120 420 20 460 90 500C160 540 40 580 110 620", 9) + ln("M480 120C540 160 470 200 530 240", 7);
  var RINGS_BODY = "<circle cx='320' cy='450' r='190' fill='none' stroke='#000' stroke-width='12'/>" +
    "<circle cx='320' cy='450' r='262' fill='none' stroke='#000' stroke-width='6' stroke-dasharray='22 16'/>";
  var ARROW_BODY = ln("M430 60C470 380 370 640 120 760", 26) + ln("M250 800L120 760L200 680", 26);

  /* 분필 선 모양(작은 장식용 가림막) */
  var SVG_ARROW = sv(80, 48, stroke("M6 24H66M48 8L70 24L48 40", 8));
  var SVG_HEAD_R = sv(44, 44, stroke("M10 6L38 22L10 38", 7));
  var SVG_HEAD_D = sv(28, 28, stroke("M4 9L14 21L24 9", 5.5));
  var SVG_CHEV = sv(24, 28, stroke("M6 4L19 14L6 24", 5.5));
  var SVG_WAVE = sv(60, 18, stroke("M2 9Q16 1 30 9T58 9", 5));
  var SVG_CHECK = sv(32, 28, stroke("M4 15L12 23L28 5", 5.5));
  var SVG_STAR = sv(100, 100, "<polygon points='" + STAR_PTS + "' fill='none' stroke='#000' stroke-width='6' stroke-linejoin='round'/>");
  var SVG_SQUIG = sv(46, 150, stroke("M23 6C44 20 2 34 23 48C44 62 2 76 23 90C44 104 2 118 23 132", 5));
  var SVG_HANDARROW = sv(40, 28, stroke("M3 15C12 11 24 17 34 13M24 5L35 13L25 23", 4.5));
  var SVG_CORNER = sv(70, 110, stroke("M14 10C60 20 62 70 30 96M52 94L30 96L36 75", 6));
  var SVG_LOOP = sv(400, 400, stroke("M330 125A150 150 0 1 0 341 251M300 280L341 251L354 299", 16));

  var HATCH = function (v, a, b) { return "repeating-linear-gradient(-45deg," + v + " 0 " + a + "px,transparent " + a + "px " + b + "px)"; };
  var SEG = ["var(--accent)", "var(--accent2)", "var(--ink)", "var(--mark)", "var(--muted)", "var(--line)"];

  /* 모든 디자인 공통: 밝은 면 없이 검정 바탕 + 분필 글자 · 선 */
  var COMMON = [
    /* 본문 굵기는 엔진 기본을 따른다(굵히면 글 폭이 늘어 퀴즈 장면이 넘친다) */
    /* 형광펜: 면 칠 대신 밝은 글자색 + 그려지는 분필 밑줄 */
    "@ .slide em.k{color:var(--mark);background:linear-gradient(transparent 70%,var(--mark) 70%) 0 100%/100% 42% no-repeat}",
    "@ .key-chip{background:var(--accent);color:#000}",
    "@ .std{border:3px dashed var(--line)}@ .std b{color:var(--accent)}",
    /* 해설 상자: 펼쳐져도 자리를 넘지 않도록 테두리만 얇게(그림자 없음) */
    R([".qa", ".exp:not(.edit)"], "background:#000;color:var(--ink);border:3px solid var(--ink);border-left:8px solid var(--accent2);box-shadow:none"),
    "@ .tip{background:#000;color:var(--ink);border:3px solid var(--ink);border-left:8px solid var(--accent2);box-shadow:none}",
    "@ .spot{color:#000;border-color:#000}@ .spot.seen{color:#000}",
    "@ .doc-kind{background:var(--accent);color:#000}@ .doc-from{color:var(--muted)}@ .doc-text mark{border-bottom-color:var(--accent2)}@ .doc-text mark.f.on{background:none;border-bottom-color:var(--accent2)}@ .doc-text mark sup{color:var(--accent2)}",
    "@ ol.mk-notes li b{background:var(--accent2);color:#000}",
    "@ .card .bk{background:#000;color:var(--ink);border:5px solid var(--accent)}",
    R([".opt.ans", ".quiz.revealed .opt.ans"], "background:#000;color:var(--accent);border:5px solid var(--accent)"),
    R([".opt.ans i", ".quiz.revealed .opt.ans i"], "color:var(--accent)"),
    "@ .opt.sel{border-color:var(--accent);box-shadow:inset 0 0 0 3px var(--accent)}",
    "@ .ord.ok{background:#000;border-color:var(--accent)}@ .ord.ok::before{background:var(--accent);color:#000}@ .ord small{color:var(--accent)}@ .ord::before{border-color:var(--muted)}",
    "@ .tbl thead th{background:none;color:var(--accent);border-bottom:5px solid var(--accent)}",
    "@ .tbl tbody tr:nth-child(even),@ .tbl tbody tr.hl{background:none}@ .tbl tbody tr.hl th,@ .tbl tbody tr.hl td{color:var(--mark)}@ .tbl th,@ .tbl td{border-bottom:3px solid var(--line)}",
    /* 막대: 분필로 빗금 친 막대 (넓게 칠하지 않는다) */
    "@ .bar-row .bt{background:#000;border:3px solid var(--line);border-radius:6px}",
    "@ .bar-row .bt i{border-radius:3px;background:" + HATCH("var(--accent)", 10, 16) + "}",
    "@ .bar-row.hl .bt i{background:" + HATCH("var(--accent2)", 10, 16) + "}@ .bar-row .tgt{border-left-color:var(--mark)}",
    "@ .line-chart .axis{stroke:var(--ink);stroke-width:4}@ .line-chart .ln{stroke:var(--accent);stroke-width:9}@ .line-chart .dot{fill:#000;stroke:var(--accent);stroke-width:6}@ .line-chart .lab{fill:var(--muted)}",
    "@ .stack-bar{gap:6px;border-radius:0}@ .stack-bar .sb-seg{border:5px solid;border-radius:8px;color:var(--ink);background:#000}@ .stack-bar .sb-seg b{background:#000;border-radius:4px}"
  ].concat(SEG.map(function (v, i) {
    return "@ .stack-bar .s" + i + "{border-color:" + v + ";background:" + HATCH(v, 6, 18) + "}@ .legend .s" + i + "{background:" + v + "}";
  })).concat([
    "@ .act-timer{color:#000}@ .act-timer.done{color:#000}@ .act-timer.run{background:var(--ink);color:#000}",
    "@ .opt-col.rec{background:#000;box-shadow:none}@ .rec-chip{background:var(--accent);color:#000}",
    "@ figure.ph img{box-shadow:none;border:4px solid var(--ink)}@ .embed-box{box-shadow:none;border:4px solid var(--ink)}",
    "@ .ph-empty .ph-box{border-color:var(--line)}@ .stamp{background:#000;border-width:5px}",
    "@ .sec-img::after{background:rgba(0,0,0,.74)}@ .has-bg .sec-text{color:var(--ink)}",
    "@ .q-ans{border:3px dashed var(--line)}@ .opt-col .cost{border-top:3px solid var(--line)}@ .act-meta div{border-bottom:3px solid var(--line)}@ .act-meta div:last-of-type{border:0}"
  ]);

  /* ===================================================================
     1 · 판서 번호: 원형 번호 · 둥근 상자 · 분필 동그라미 무늬
     =================================================================== */
  fam({
    id: "fm-green-1", pack: "12", sub: "green", name: "판서 번호",
    desc: "항목마다 붙는 분필 동그라미 번호, 둥근 상자, 원형 무늬. 차례대로 짚어 가며 판서하는 수업에 맞습니다.",
    fonts: { display: "jua", body: "pretendard" }, titleWeight: 400, radius: 22,
    css: [].concat(K.frameText(), K.skin({ surface: "outline", band: "soft" }), COMMON, [
      boxAll("background:#000;color:var(--ink);border:4px solid var(--ink);border-radius:22px;box-shadow:none"),
      /* 본문 장면 장식: 오른쪽 아래 분필 동그라미 두 겹 (칸 밖으로 걸친다) */
      "@ .deco::before{content:'';position:absolute;right:-120px;bottom:-110px;width:250px;height:250px;border:7px solid var(--accent);border-radius:50%}",
      "@ .deco::after{content:'';position:absolute;right:-30px;bottom:-182px;width:260px;height:260px;border:4px dashed var(--accent2);border-radius:50%}",
      /* 바닥글의 장면 번호를 판서 번호 동그라미로 */
      /* 바닥글 장면 번호: 강조색 면 위 검정 글자(대비 확보) */
      "@ .foot-n{background:var(--accent);color:#000;border-radius:999px;padding:2px 14px;font-weight:700}",
      "@ .eyebrow .eb{border:3px solid var(--accent);border-radius:999px}",
      "@ ul.pts:not(.goals){counter-reset:p}@ ul.pts:not(.goals) li{counter-increment:p}",  /* 학습 목표 목록(.goals)은 엔진의 번호 세기(goal)를 쓴다 — 덮어쓰면 목표 번호가 0이 된다(2026-12-01 실제 AI 평가에서 발견) */
      /* 번호 원은 엔진 글머리 자리(왼쪽 여백 40px 안)에 맞춘 작은 원: 첫 글자를 가리지 않는다 */
      "@ ul.pts:not(.goals) li::before{content:counter(p);left:0;top:.33em;width:30px;height:30px;box-sizing:border-box;display:grid;place-items:center;border:3px solid var(--accent);border-radius:50%;background:none;color:var(--accent);font-family:var(--f-display);font-weight:400;font-size:18px;line-height:1}",  /* 번호 원은 글머리 자리(40) 안에 30(테두리 포함) — 글과 10 띄운다(실제 AI 평가: 번호가 글에 붙던 것) */
      "@ .side.right ul.pts li::before{border-color:var(--accent2);color:var(--accent2)}",
      "@ .side h3{color:var(--accent)}@ .side.right h3{color:var(--accent2)}",
      "@ .card .fr b{color:var(--accent)}",
      "@ .vs{color:var(--accent2)}",
      /* 번호 칸: 크기를 정하면 늘어나므로 원은 빼고 강조색 굵은 숫자로 */
      R(["ul.think li i", "ol.sum li i", "ol.act-steps li i", ".flow li i"], "color:var(--accent);font-weight:800;font-style:normal"),
      "@ .tline .row::before{content:'';position:absolute;left:-52px;top:22px;width:26px;height:26px;border:5px solid var(--accent);border-radius:50%}@ .tline .row.hl::before{border-color:var(--accent2);background:var(--accent2)}",
      "@ ol.sum li{border-bottom:3px dashed var(--line)}",
      "@ .num:first-child,@ .num.hl{border-color:var(--accent2)}",
      "@ .opt{border:3px solid var(--line);border-radius:999px}@ .ord{border:3px solid var(--line);border-radius:999px}",
      "@ .ord::before{border:4px dashed var(--accent)}",
      "@ .key{border:4px solid var(--accent);border-radius:999px}@ .key-chip{border-radius:999px}",
      "@ .std{border-radius:999px}",
      "@ .opt-col.rec{border:6px solid var(--accent)}",
      ...scenes("border:8px solid var(--accent);border-radius:26px", RINGS_BODY),
      "@ .t-cover .big{color:var(--accent)}",
      "@ .t-cover .kicker{color:var(--accent2)}@ .t-cover .subtitle{color:var(--muted)}",
      "@ .t-section .title{display:inline-block;border-bottom:8px solid var(--accent)}",
      /* 장 꼬리표: 블록 한 줄을 차지하고(table), 글자 폭만큼의 원 테두리 */
      "@ .t-section .sec-label{display:table;border:6px solid var(--accent);border-radius:999px;color:var(--accent)}",
      "@ .t-finale .msg{color:var(--ink)}@ .t-finale .sign{color:var(--accent2)}"
    ])
  }, ["white", "pink", "sky", "lime", "orange", "violet", "mint", "mono", "coral", "yellow"]);

  /* ===================================================================
     2 · 칠판 분할: 왼쪽 여백의 이중 세로줄, 칸막이 세로줄, 이중 밑줄 제목
     =================================================================== */
  fam({
    id: "fm-green-2", pack: "12", sub: "green", name: "칠판 분할",
    desc: "칠판을 이중 세로줄로 나누고, 상자는 굵은 세로줄 칸막이로 구분합니다. 판서 칸을 나눠 쓰는 수업에 맞습니다.",
    fonts: { display: "suit", body: "suit" }, titleWeight: 800, radius: 4,
    css: [].concat(K.frameText(), K.skin({ surface: "rule", band: "soft" }), COMMON, [
      /* 칸막이: 상자 대신 굵은 왼쪽 세로줄로 나눈다(상자 열두 가지 같은 겉) */
      boxAll("background:transparent;border:0;border-left:4px solid var(--ink);border-radius:0;box-shadow:none"),
      /* 왼쪽 여백의 이중 세로줄 (여백 100 안쪽, 폭 16) */
      "@ .deco::before{content:'';position:absolute;left:24px;top:44px;bottom:44px;width:16px;border-left:4px solid var(--ink);border-right:4px solid var(--ink)}",
      "@ .foot-n{font-weight:800;color:var(--accent)}@ .foot-t{color:var(--muted);font-weight:700}",
      "@ .eyebrow{color:var(--accent);font-weight:800;letter-spacing:.06em}@ .eyebrow::before{content:'';flex:none;width:18px;height:18px;border:4px solid var(--accent)}",
      /* 제목 밑 이중 밑줄: 그림자로 그려 제목 높이(줄 높이 배수)를 바꾸지 않는다 */
      "@ .slide .title{letter-spacing:0;box-shadow:0 4px 0 0 var(--ink),0 8px 0 0 #000,0 12px 0 0 var(--ink)}",
      "@ ul.pts li::before{width:18px;height:18px;border-radius:0;background:none;border:4px solid var(--accent)}@ .side.right ul.pts li::before{border-color:var(--accent2)}",
      "@ .cards{column-gap:0;row-gap:30px}@ ul.think{column-gap:0}@ .options{column-gap:0}",
      "@ .opt-col.rec{border:0;border-left:14px solid var(--accent)}",
      "@ .side h3{color:var(--accent);border-bottom:4px solid var(--ink)}@ .side.right h3{color:var(--accent2)}",
      "@ .vs{color:var(--accent2);background:linear-gradient(var(--ink),var(--ink)) calc(50% - 6px) 0/4px 34% no-repeat,linear-gradient(var(--ink),var(--ink)) calc(50% + 6px) 0/4px 34% no-repeat,linear-gradient(var(--ink),var(--ink)) calc(50% - 6px) 100%/4px 34% no-repeat,linear-gradient(var(--ink),var(--ink)) calc(50% + 6px) 100%/4px 34% no-repeat}",
      "@ .num{border-top:0;border-left:5px solid var(--ink)}@ .num:first-child,@ .num.hl{border-left-color:var(--accent2)}",
      "@ .key{border:0;border-top:12px double var(--ink);border-radius:0}@ .key-chip{border-radius:0}",
      "@ .std{border:0;border-left:8px solid var(--accent);border-radius:0}",
      "@ .opt,@ .ord{border:3px solid var(--line)}",
      "@ .tbl th,@ .tbl td{border-right:3px solid var(--line)}@ .tbl th:last-child,@ .tbl td:last-child{border-right:0}@ .tbl thead th{border-bottom:12px double var(--ink)}",
      "@ .tline .row{border-top:3px solid var(--line)}@ .tline .row > b{border-right:4px solid var(--ink)}",
      "@ .flow li i{color:var(--accent)}@ .flow li span{color:var(--muted)}",
      "@ ol.sum li{border-bottom:3px solid var(--line)}",
      ...scenes("border:8px double var(--accent);border-radius:4px", gridBody()),
      /* 표지 · 장 표지 · 마무리: 제목 밑줄은 강조색 굵은 선 */
      R([".t-cover .title", ".t-section .title", ".t-finale .title"], "box-shadow:0 10px 0 0 var(--accent)"),
      "@ .t-cover .kicker{color:var(--accent2);font-weight:800}@ .t-cover .subtitle{color:var(--muted)}",
      "@ .t-section .sec-text{color:var(--ink)}",
      "@ .t-finale .sign{color:var(--accent2)}"
    ])
  }, ["yellow", "white", "sky", "orange", "lime", "mint", "violet", "pink", "mono", "cream"]);

  /* ===================================================================
     3 · 분필 손글씨: 손글씨 제목, 물결 밑줄, 삐뚤빼뚤 손으로 그린 상자, 별 낙서
     =================================================================== */
  var WOB = "border-radius:255px 18px 225px 18px/18px 225px 18px 255px";
  var WOB2 = "border-radius:14px 120px 14px 140px/140px 14px 120px 14px";
  var HANDFONT = [".card .fr b", ".side h3", ".opt-col h3", ".voc b", ".box h3", ".flow li b", ".flow li i", ".num b", ".tline .row > b",
    "ul.think li i", "ol.sum li i", "ol.act-steps li i", ".mini-flow b", ".q", ".sign", ".key-chip", ".vs", ".eyebrow", ".kicker"];
  fam({
    id: "fm-green-3", pack: "12", sub: "green", name: "분필 손글씨",
    desc: "둥근 손글씨 제목과 물결 밑줄, 삐뚤빼뚤 손으로 그린 상자, 별 낙서. 친근하게 판서하듯 이야기하는 수업에 맞습니다.",
    fonts: { display: "jua", body: "pretendard" }, titleWeight: 400, radius: 18,
    css: [].concat(K.frameText(), K.skin({ surface: "outline", band: "soft" }), COMMON, [
      /* 손글씨 글자: 굵은 글꼴이 있는 것만 굵게, 자간은 조금 좁게 */
      R(HANDFONT, "font-family:var(--f-display);font-weight:400;letter-spacing:-.05em"),
      "@ .eyebrow{color:var(--accent)}@ .eyebrow .src{font-family:var(--f-body);font-weight:600}",
      "@ .slide .title{letter-spacing:-.04em;line-height:1.1}",
      "@ .title::after{content:'';display:block;width:280px;max-width:60%;height:18px;margin-top:8px;background:var(--accent2);" + mask(SVG_WAVE, "60px 18px", "repeat-x", "0 0") + "}",
      "@ .t-cover .title::after,@ .t-section .title::after,@ .t-finale .title::after{display:none}",
      "@ .deco::before{content:'';position:absolute;right:30px;top:112px;width:86px;height:86px;background:var(--accent);" + mask(SVG_STAR) + "}",
      "@ .deco::after{content:'';position:absolute;left:28px;bottom:150px;width:46px;height:150px;background:var(--accent2);" + mask(SVG_SQUIG) + "}",
      boxAll("background:#000;color:var(--ink);border:4px solid var(--ink);" + WOB + ";box-shadow:none"),
      "@ .card .fr b{color:var(--accent)}",
      "@ .side h3,@ .opt-col h3{color:var(--accent)}@ .side.right h3{color:var(--accent2)}",
      "@ ul.pts li::before{width:32px;height:28px;border-radius:0;background:var(--accent);" + mask(SVG_CHECK) + "}",
      "@ .opt,@ .ord{border:3px solid var(--line);" + WOB2 + "}@ .opt.ans,@ .quiz.revealed .opt.ans{" + WOB2 + "}",
      "@ .key{border:4px solid var(--accent);" + WOB2 + "}@ .key-chip{border-radius:4px}",
      "@ .std{border:3px dashed var(--line);" + WOB2 + "}",
      "@ .tbl thead th{font-family:var(--f-display);font-weight:400;border-bottom:4px solid var(--accent)}",
      "@ .tbl th,@ .tbl td{border-bottom:3px dashed var(--line)}@ .tbl tbody tr:last-child th,@ .tbl tbody tr:last-child td{border-bottom:0}",
      "@ .flow li:not(:last-child)::after{content:'';position:absolute;right:-46px;top:50%;width:42px;height:30px;margin-top:-15px;background:var(--accent);" + mask(SVG_HANDARROW) + "}",
      "@ .flow li i{color:var(--accent)}@ .flow li span{color:var(--muted)}",
      "@ .flow.n6,@ .flow.n7,@ .flow.n8{column-gap:24px}",
      "@ .tline .row{border-top:3px dashed var(--line)}",
      "@ ol.sum li{border-bottom:3px dashed var(--line)}",
      "@ .num{border:4px solid var(--ink);" + WOB + "}@ .num:first-child,@ .num.hl{border-color:var(--accent2)}",
      "@ .vs{color:var(--accent2)}@ .act-meta b{color:var(--accent)}",
      "@ .opt-col.rec{border:6px solid var(--accent)}@ .rec-chip{border-radius:4px}",
      "@ figure.ph img{" + WOB2 + "}",
      ...scenes("border:8px solid var(--accent);" + WOB2, SCRIBBLE_BODY),
      /* 표지: 손글씨 큰 글자와 밑줄 */
      "@ .t-cover .kicker{display:inline-block;color:var(--accent2);border-bottom:4px solid var(--accent2)}",
      "@ .t-cover .big{color:var(--accent)}@ .t-cover .subtitle{color:var(--muted)}",
      "@ .t-cover .tags li{border:3px solid var(--ink);" + WOB2 + "}",
      /* 장 표지: 손그림 타원 이름표 */
      "@ .t-section .sec-label{font-family:var(--f-display);font-weight:400;border:5px solid var(--accent);" + WOB + ";color:var(--accent)}",
      "@ .t-section .sec-text{color:var(--ink)}",
      "@ .t-finale .msg{color:var(--ink)}@ .t-finale .sign{color:var(--accent2)}"
    ])
  }, ["pink", "white", "lime", "sky", "violet", "orange", "mint", "coral", "lemon", "mono"]);

  /* ===================================================================
     4 · 굵은 괘선: 가로 괘선 칠판, 칸 제목, 표처럼 맞붙은 칸
     =================================================================== */
  fam({
    id: "fm-green-4", pack: "12", sub: "green", name: "굵은 괘선",
    desc: "가로 괘선이 그어진 칠판에 칸 제목을 두르고, 카드 · 표 · 연표를 굵은 선으로 맞붙은 칸에 채웁니다. 개념을 표로 정리하는 수업에 맞습니다.",
    fonts: { display: "blackhan", body: "noto" }, titleWeight: 400, radius: 0,
    css: [].concat(K.frameText(), K.skin({ surface: "rule", band: "soft" }), COMMON, [
      "@ .slide{background-image:repeating-linear-gradient(180deg,transparent 0 70px,rgba(255,255,255,.13) 70px 73px)}",
      "@ .deco::before{content:'';position:absolute;left:62px;top:0;bottom:0;width:16px;border-left:4px solid var(--accent2);border-right:4px solid var(--accent2)}",
      /* 칸 제목: 머리글은 위에 붙은 탭, 제목은 굵은 테두리 칸 */
      "@ .eyebrow{align-self:flex-start;border:4px solid var(--ink);border-bottom:0;color:var(--accent);font-weight:800}@ .eyebrow .src{margin-left:28px}",
      /* 제목 테두리: 윤곽선으로 그려 제목 높이를 바꾸지 않는다 */
      "@ .slide .title{align-self:flex-start;outline:5px solid var(--ink);outline-offset:5px;letter-spacing:0}",
      "@ .card .fr b{border-bottom:4px solid var(--ink);color:var(--accent)}",
      /* 맞붙은 칸: 상자 열두 가지 모두 검정 바탕에 굵은 외곽선, 둥근 모서리 없음 */
      boxAll("background:#000;border:0;border-radius:0;box-shadow:none;outline:4px solid var(--ink);outline-offset:-2px"),
      "@ .side h3{border-bottom:4px solid var(--ink);color:var(--accent)}@ .side.right h3{color:var(--accent2)}",
      "@ .box h3{border-bottom:4px solid var(--ink)}",
      "@ .voc b{color:var(--accent)}@ ul.think li i{color:var(--accent)}@ .num b{color:var(--ink)}@ .num:first-child b,@ .num.hl b{color:var(--accent2)}",
      "@ .opt-col.rec{outline:7px solid var(--accent);outline-offset:-3px;z-index:1}@ .opt-col h3{color:var(--accent)}",
      "@ .act-meta div{border-bottom:4px solid var(--ink)}@ .vs{color:var(--accent2)}",
      "@ .cards,@ ul.think,@ .vocab,@ .options,@ .nums,@ .mini-flow,@ .quiz,@ .order{gap:0}",
      R([".opt.ans", ".quiz.revealed .opt.ans"], "border:0;outline:6px solid var(--accent);outline-offset:-3px;z-index:1"),
      "@ .key{background:#000;border:0;border-radius:0;outline:5px solid var(--ink);outline-offset:-2px}",
      "@ .key-chip{border-radius:0;display:flex;align-items:center}",
      "@ .tbl th,@ .tbl td{border-bottom:4px solid var(--ink);border-right:4px solid var(--ink)}@ .tbl thead th{border-bottom:12px double var(--ink);border-right:4px solid var(--ink);border-radius:0}",
      "@ .tbl th:last-child,@ .tbl td:last-child{border-right:0}@ .tbl tbody tr:last-child th,@ .tbl tbody tr:last-child td{border-bottom:0}",
      "@ .tline{outline:5px solid var(--ink);outline-offset:-2px}@ .tline .row{border-top:4px solid var(--ink)}@ .tline .row:first-child{border-top:0}",
      "@ .tline .row > b{border-right:4px solid var(--ink)}",
      "@ .flow li:not(:last-child)::after{content:'';position:absolute;right:-18px;top:50%;width:34px;height:44px;margin-top:-22px;background:var(--accent);clip-path:polygon(0 0,100% 50%,0 100%);z-index:2}",
      "@ .flow li i{color:var(--accent)}@ .flow li span{color:var(--muted)}@ .flow.n6 li::after,@ .flow.n7 li::after,@ .flow.n8 li::after{display:none}",
      "@ ol.sum li{border-bottom:4px solid var(--ink)}@ ol.sum li:last-child{border-bottom:0}",
      "@ figure.ph img{border-radius:0}",
      ...scenes("border:8px solid var(--ink);border-radius:0", ruleBody()),
      /* 표지: 칸을 나눈 큰 틀 (머리 칸 · 큰 글자 칸 · 제목 칸) */
      "@ .t-cover .kicker{border-bottom:5px solid var(--ink);color:var(--accent)}",
      "@ .t-cover .big{border-right:5px solid var(--ink);color:var(--accent)}",
      "@ .t-cover .title{outline:0;border:0;border-bottom:5px solid var(--ink)}",
      "@ .t-cover .tags li{border:4px solid var(--ink);border-radius:0}",
      /* 장 표지: 이름 칸 · 제목 칸 · 설명 칸이 위아래로 쌓인 표 */
      "@ .t-section .sec-label{border-bottom:5px solid var(--ink);color:var(--accent)}",
      "@ .t-section .title{outline:0;border:0;border-bottom:0}",
      "@ .t-section .sec-in>div:has(.sec-text){border-top:4px dashed var(--line)}@ .t-section .sec-text{color:var(--ink)}",
      /* 마무리: 이중 틀 안의 세 칸 */
      "@ .t-finale .fin-in{box-shadow:0 0 0 14px #000,0 0 0 19px var(--ink)}",
      "@ .t-finale .title{outline:0;border:0;border-bottom:5px solid var(--ink)}",
      "@ .t-finale .sign{border-top:4px dashed var(--line);color:var(--accent2)}"
    ])
  }, ["sky", "white", "yellow", "lime", "orange", "pink", "mint", "violet", "cream", "mono"]);

  /* ===================================================================
     5 · 화살표 흐름: 화살표로 여는 머리말, 화살표로 이어지는 카드 · 단계, 아래로 흐르는 연표
     =================================================================== */
  fam({
    id: "fm-green-5", pack: "12", sub: "green", name: "화살표 흐름",
    desc: "화살표로 여는 머리말, 화살표로 이어지는 카드와 단계, 아래로 흐르는 연표. 원인과 결과, 과정을 따라가는 수업에 맞습니다.",
    fonts: { display: "hahmlet", body: "plex" }, titleWeight: 800, radius: 10,
    css: [].concat(K.frameText(), K.skin({ surface: "outline", band: "soft" }), COMMON, [
      boxAll("background:#000;color:var(--ink);border:4px solid var(--ink);border-radius:10px;box-shadow:none"),
      "@ .deco::before{content:'';position:absolute;right:24px;top:120px;width:70px;height:110px;background:var(--accent2);" + mask(SVG_CORNER) + "}",
      /* 화살표로 여는 머리말: 머리말 앞의 화살표 (가상 요소라 자리를 밀지 않는다) */
      "@ .eyebrow{color:var(--accent2);font-weight:700}",
      "@ .eyebrow::before{content:'';display:inline-block;vertical-align:middle;width:56px;height:36px;margin-right:16px;background:var(--accent);" + mask(SVG_ARROW) + "}",
      "@ .foot::before{height:4px;background:var(--line);right:12px}",
      "@ .foot::after{content:'';position:absolute;right:-4px;bottom:-21px;width:26px;height:26px;background:var(--line);" + mask(SVG_HEAD_R) + "}",
      "@ ul.pts li::before{width:24px;height:28px;border-radius:0;background:var(--accent);" + mask(SVG_CHEV) + "}",
      "@ .card .fr b{color:var(--accent)}",
      /* 카드 사이 화살표: 번호 꼬리표(::before)는 건드리지 않고 ::after에 건다 */
      "@ .cards.n2,@ .cards.n3,@ .cards.n4{column-gap:66px}",
      "@ .cards.n2 .card:not(:last-child)::after,@ .cards.n3 .card:not(:last-child)::after,@ .cards.n4 .card:not(:last-child)::after{content:'';position:absolute;right:-60px;top:50%;width:52px;height:32px;margin-top:-16px;background:var(--accent);" + mask(SVG_ARROW) + "}",
      "@ .side h3{color:var(--accent)}@ .side.right h3{color:var(--accent2)}",
      "@ .vs{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:12px;color:var(--accent2)}",
      "@ .vs::before,@ .vs::after{content:'';width:62px;height:38px;background:var(--accent2);" + mask(SVG_ARROW) + "}@ .vs::before{rotate:180deg}",
      "@ .flow li i{color:var(--accent)}@ .flow li span{color:var(--muted)}",
      "@ .flow li:not(:last-child)::after{content:'';position:absolute;right:-64px;top:50%;width:56px;height:36px;margin-top:-18px;background:var(--accent);" + mask(SVG_ARROW) + "}",
      "@ .flow.n6,@ .flow.n7,@ .flow.n8{column-gap:72px}@ .flow li:nth-child(4n)::after{display:none}",
      /* 연표: 아래로 흐르는 화살표 줄기와 마디 (줄기는 왼쪽 여백에 건다) */
      "@ .tline::before{content:'';position:absolute;left:-88px;top:18px;bottom:34px;width:6px;border-radius:3px;background:var(--accent)}",
      "@ .tline::after{content:'';position:absolute;left:-99px;bottom:8px;width:28px;height:28px;background:var(--accent);" + mask(SVG_HEAD_D) + "}",
      "@ .tline .row{border-top:3px solid var(--line)}@ .tline .row:first-child{border-top:0}",
      "@ .tline .row::before{content:'';position:absolute;left:-52px;top:23px;width:22px;height:22px;border-radius:50%;background:#000;border:5px solid var(--accent)}@ .tline .row.hl::before{background:var(--accent2);border-color:var(--accent2)}",
      "@ .num{border-bottom:5px solid var(--ink)}@ .num:first-child,@ .num.hl{border-bottom-color:var(--accent2)}",
      "@ .num::after{content:'';position:absolute;right:-8px;bottom:-17px;width:28px;height:28px;background:var(--ink);" + mask(SVG_HEAD_R) + "}@ .num:first-child::after,@ .num.hl::after{background:var(--accent2)}",
      "@ .key{background:#000;border:4px solid var(--ink);border-radius:10px}",
      "@ .key-chip::after{content:'';position:absolute;right:-60px;top:50%;width:46px;height:28px;margin-top:-14px;background:var(--accent);" + mask(SVG_ARROW) + "}",
      "@ .opt-col.rec{border:6px solid var(--accent)}",
      "@ .opt,@ .ord{border:3px solid var(--line)}@ .std{border-radius:10px}",
      "@ .tbl tbody th{color:var(--accent)}@ ol.sum li{border-bottom:3px solid var(--line)}@ ol.sum li i{color:var(--accent)}",
      ...scenes("border:8px solid var(--accent);border-radius:10px", ARROW_BODY),
      /* 표지: 머리말 앞의 화살표, 큰 글자 */
      "@ .t-cover .kicker{display:flex;align-items:center;gap:18px;color:var(--accent2)}",
      "@ .t-cover .kicker::before{content:'';flex:none;width:60px;height:36px;background:var(--accent2);" + mask(SVG_ARROW) + "}",
      "@ .t-cover .big{color:var(--accent)}@ .t-cover .subtitle{color:var(--muted)}",
      /* 장 표지: 장 이름에서 오른쪽 끝까지 뻗는 화살표 줄 */
      "@ .t-section .sec-label{display:flex;align-items:center;gap:30px;color:var(--accent)}",
      "@ .t-section .sec-label::after{content:'';flex:1;height:44px;background:var(--accent);-webkit-mask:" + url(SVG_HEAD_R) + " right center/44px 44px no-repeat,linear-gradient(#000,#000) left center/calc(100% - 10px) 7px no-repeat;mask:" + url(SVG_HEAD_R) + " right center/44px 44px no-repeat,linear-gradient(#000,#000) left center/calc(100% - 10px) 7px no-repeat}",
      "@ .t-section .sec-text{color:var(--ink)}",
      "@ .t-finale .msg{color:var(--ink)}@ .t-finale .sign{color:var(--accent2)}"
    ])
  }, ["orange", "white", "sky", "lime", "pink", "mint", "violet", "coral", "lemon", "mono"]);
})(typeof window !== "undefined" ? window : globalThis);

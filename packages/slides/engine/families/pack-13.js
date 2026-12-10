/* 디자인 묶음 13: 화이트보드 투사 (디자인 5개 × 색 10가지)
   흰 칠판(화이트보드)에 빔프로젝터로 쏜다. 흰 면이 빛을 되쏘아 눈부시므로 바탕은 미색으로 두고,
   그림자 대신 굵은 테두리로 면을 나눈다. 카드는 면을 칠하지 않고 테두리만 둔다(카드 색 = 바탕 색).
   상자 겉은 DeckKit.skin({ surface: "outline", band: "soft" }) 에 맞추고, 표지 · 장 표지 · 마무리는
   도우미를 쓰지 않고 템플릿이 직접 꾸민다(칠판 투사 예외, 참고/시안-템플릿/갈래-지시서.md 4절). */
(function (g) {
  "use strict";
  var F = g.DeckFamilies || (g.DeckFamilies = []);
  var K = g.DeckKit;

  /* ---------- 색 도우미: 대비를 코드로 보장한다 ---------- */
  function h2r(h) { h = h.replace("#", ""); return [parseInt(h.substr(0, 2), 16), parseInt(h.substr(2, 2), 16), parseInt(h.substr(4, 2), 16)]; }
  function r2h(r) { return "#" + r.map(function (v) { v = Math.max(0, Math.min(255, Math.round(v))); return (v < 16 ? "0" : "") + v.toString(16); }).join(""); }
  function mix(a, b, t) { var x = h2r(a), y = h2r(b); return r2h([0, 1, 2].map(function (i) { return x[i] * (1 - t) + y[i] * t; })); }
  function lum(h) {
    var c = h2r(h).map(function (v) { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); });
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
  }
  function cr(a, b) { var x = lum(a), y = lum(b); if (x < y) { var t = x; x = y; y = t; } return (x + 0.05) / (y + 0.05); }
  function worst(c, bgs) { return Math.min.apply(null, bgs.map(function (b) { return cr(c, b); })); }
  function rgba(h, a) { var c = h2r(h); return "rgba(" + c[0] + "," + c[1] + "," + c[2] + "," + a + ")"; }
  function hue(h) {
    var c = h2r(h).map(function (v) { return v / 255; }), mx = Math.max.apply(null, c), mn = Math.min.apply(null, c), d = mx - mn;
    if (d < 0.08) return -1;
    var r = c[0], gg = c[1], b = c[2], x = mx === r ? ((gg - b) / d) % 6 : mx === gg ? (b - r) / d + 2 : (r - gg) / d + 4;
    return (x * 60 + 360) % 360;
  }
  function far(a, b) { var x = hue(a), y = hue(b); if (x < 0 || y < 0) return x !== y; var d = Math.abs(x - y); return Math.min(d, 360 - d) > 28; }

  /* 차트 구성비 칸(s3~s5)에 쓰는 보드마커 색. 흰 글자가 4.5:1 이상 읽히는 짙은 색만 둔다 */
  var PENS = ["#0b6b35", "#5b21a6", "#7a3e0e", "#006a70", "#a84300", "#1e2d78", "#b3121f", "#1b3e9c"];

  /* 팔레트: 바탕 · 글자 · 강조 · 보조 강조 · 형광펜 다섯 색만 고르면 나머지는 대비를 맞춰 만든다.
     바탕은 밝기 82~90%로 누른 색만 쓴다 */
  function P(name, sheet, ink, accent, accent2, mark) {
    var card = sheet;
    var bgs = [sheet, card];
    var acc = accent, i = 0;
    while (cr("#ffffff", acc) < 4.8 && i < 30) { acc = mix(acc, "#000000", 0.05); i++; }
    var a2 = accent2;
    i = 0;
    while ((worst(a2, bgs) < 5 || cr("#ffffff", a2) < 4.8) && i < 30) { a2 = mix(a2, "#000000", 0.05); i++; }
    var pens = PENS.filter(function (p) { return far(p, acc) && far(p, a2); }).slice(0, 3);
    return {
      name: name,
      vars: {
        bg: mix(sheet, ink, 0.14), sheet: sheet, ink: ink, muted: mix(ink, sheet, 0.25),
        line: mix(sheet, ink, 0.55), card: card,
        accent: acc, "accent-text": acc, "accent-ink": "#ffffff", "accent-soft": rgba(acc, 0.14),
        accent2: a2, mark: mark,
        pen3: pens[0] || "#0b6b35", pen4: pens[1] || "#5b21a6", pen5: pens[2] || "#7a3e0e"
      }
    };
  }
  /* 칠판 투사 색: 바탕을 그대로 두고(tint 0), 카드는 바탕과 같은 색 → 테두리만 보인다.
     강조 글자 · 흐린 글자 대비는 DeckKit.tone 이 맞춘다 */
  function toned(list) {
    return list.map(function (p) {
      var v = K.tone(p.vars, { tint: 0 });
      v.card = p.vars.sheet;
      return { name: p.name, vars: v };
    });
  }

  /* 칠판 투사 장면 구도: 표지 · 장 표지 · 마무리는 왼쪽 60%에 옅은 면 + 강조색 굵은 테두리(글은 그 위), 오른쪽 40%는 무늬 칸 */
  function panel(type) { return "@ .t-" + type + "::after{content:'';position:absolute;left:0;top:0;bottom:0;width:60%;z-index:0;background:var(--accent-soft);box-shadow:6px 0 0 var(--accent)}"; }
  var POSTER = [panel("cover"), panel("section"), panel("finale")];

  /* ---------- CSS 도우미 ---------- */
  function S(list) { return list.map(function (s) { return "@ " + s; }).join(","); }
  function R(list, body) { return S(list) + "{" + body + "}"; }
  /* 상자 열두 가지 전부에 같은 규칙을 준다(상자 일부만 꾸미면 검사 오류) */
  function BOXES(body) { return R(K.BOX, body); }
  function BOX_PSEUDO(suffix, body) { return R(K.BOX.map(function (s) { return s + suffix; }), body); }
  function SVG(w, h, inner, stretch) {
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ' + w + " " + h + '"' + (stretch ? ' preserveAspectRatio="none"' : "") + ">" + inner + "</svg>";
  }
  function MASK(s) { var u = "url('data:image/svg+xml," + encodeURIComponent(s) + "')"; return "-webkit-mask:" + u + " center/100% 100% no-repeat;mask:" + u + " center/100% 100% no-repeat;"; }
  function ST(d, w) { return '<path d="' + d + '" fill="none" stroke="#000" stroke-width="' + w + '" stroke-linecap="round" stroke-linejoin="round"/>'; }

  /* ---------- 다섯 디자인이 함께 쓰는 투사용 기본: 굵은 글자, 짙은 선, 흐린 글자 없음 ---------- */
  var COMMON = [
    "@ .slide{font-weight:600}@ .slide b{font-weight:800}",
    "@ .eyebrow{font-weight:800}@ .eyebrow .src{color:var(--muted);font-weight:700}",
    "@ .foot{color:var(--ink);font-weight:700}@ .foot::before{height:3px;background:var(--line)}@ .foot .prog{height:6px;bottom:-11px;border-radius:0}",
    "@ .tline .row{border-top:3px solid var(--ink)}@ ol.sum li{border-bottom:3px solid var(--ink)}",
    "@ .tbl th,@ .tbl td{border-bottom:3px solid var(--ink)}@ .tbl tbody th{color:var(--accent-text)}",
    "@ .tbl tbody tr.hl{background:var(--mark)}@ .tbl tbody tr.hl th,@ .tbl tbody tr.hl td{color:var(--ink)}",
    "@ .act-meta div{border-bottom:3px solid var(--ink)}@ .act-meta div:last-of-type{border:0}",
    "@ .opt-col .cost{border-top:3px solid var(--ink);color:var(--ink)}@ .q-ans{border:3px dashed var(--ink);color:var(--ink)}",
    "@ .opt{border:3px solid var(--ink);font-weight:600}@ .opt.sel{box-shadow:inset 0 0 0 3px var(--accent)}@ .quiz.revealed .opt.sel:not(.ans){border-color:var(--accent2);opacity:1}",
    "@ .ord{border:3px solid var(--ink);font-weight:600}@ .ord::before{border:3px dashed var(--ink)}@ .ord small{color:var(--accent-text)}@ .ord.ok{background:var(--accent-soft);border-color:var(--accent)}",
    "@ .mini{border:3px solid var(--ink);background:var(--card);font-weight:700}@ .ord-tools,@ .hint-edit{color:var(--ink);font-weight:700}",
    "@ .qa,@ .exp:not(.edit){background:var(--card);color:var(--ink);border-left-width:12px}",
    "@ .doc-text{font-family:var(--f-body);font-weight:700}@ .doc-from{color:var(--muted);font-weight:700}",
    "@ .key-chip{color:#141414}",
    "@ .line-chart .axis{stroke:var(--ink);stroke-width:4}@ .line-chart .ln{stroke-width:10}@ .line-chart .dot{fill:var(--card);stroke-width:7}@ .line-chart .lab{fill:var(--ink);font-weight:700}",
    "@ .s2{background:var(--ink)}@ .s3{background:var(--pen3)}@ .s4{background:var(--pen4)}@ .s5{background:var(--pen5)}",
    "@ .stack-bar{gap:4px}@ .stack-bar .sb-seg{font-weight:800}@ .legend{font-weight:700}",
    "@ .bar-row .bt{background:var(--card);border:3px solid var(--ink)}@ .bar-row .bt i{border-radius:4px}@ .bar-row .bl,@ .bar-row .bv{font-weight:800}@ .bar-row .tgt{border-left-color:var(--accent2)}",
    "@ .chart-note{font-weight:800}",
    "@ figure.ph img{box-shadow:none;border:4px solid var(--ink)}@ figure.ph figcaption{color:var(--muted);font-weight:600}@ .embed-box{box-shadow:none;border:4px solid var(--ink)}",
    "@ .ph-empty .ph-box{border:4px dashed var(--ink);color:var(--ink);background:var(--card)}@ .embed-box.edit{border:4px dashed var(--ink);color:var(--ink)}",
    "@ .stamp{border-width:5px;background:var(--sheet)}@ .vs{color:var(--ink)}@ .flow li span{color:var(--ink)}@ .card.flip::after{color:var(--muted);font-weight:700}",
    "@ .std{font-weight:700}@ .tags li{border-width:3px;color:var(--ink)}@ .credit{color:var(--muted);font-weight:700}"
  ];

  function fam(o, pals) {
    o.palettes = pals;
    o.vars = Object.assign({}, pals[0].vars);
    F.push(o);
  }

  /* ================= 1. 마커 판서: 보드마커 손글씨 제목, 마커 밑줄, 손으로 그린 칸 ================= */
  var HAND = "22px 8px 26px 10px/10px 26px 8px 22px";
  var SWOOSH = SVG(300, 22, ST("M6 13C80 3 170 3 294 9", 9) + ST("M46 19C120 13 196 14 254 16", 5), true);
  var HARROW = SVG(38, 30, ST("M3 16C13 13 23 14 32 15M21 4L34 15L21 26", 5));
  var MARKERS = SVG(330, 20, [0, 115, 230].map(function (x) {
    return '<rect x="' + x + '" y="3" width="80" height="14" rx="4"/><rect x="' + (x + 76) + '" y="1" width="24" height="18" rx="6"/>';
  }).join(""));
  var DOODLE = SVG(380, 300, ST("M290 30L305 70L348 72L314 98L326 140L290 115L254 140L266 98L232 72L275 70Z", 7) +
    ST("M330 180C300 262 180 282 60 230", 8) + ST("M88 204L56 230L94 252", 8) + ST("M196 40L218 56", 6) + ST("M186 92L214 94", 6));
  var DOODLE2 = SVG(300, 240, ST("M165 34C235 30 282 80 272 132C260 196 182 222 122 206C56 190 24 130 50 86C70 52 106 34 150 32", 7) +
    ST("M150 72L150 140", 15) + '<circle cx="150" cy="176" r="10"/>');

  fam({
    id: "fm-white-1", pack: "13", sub: "white", name: "마커 판서",
    desc: "보드마커 손글씨 제목과 마커 밑줄, 손으로 그린 칸과 받침대의 마커. 판서하듯 풀어 가는 수업에 맞습니다.",
    fonts: { display: "jua", body: "suit" }, titleWeight: 400, radius: 14,
    css: COMMON.concat(K.frameText(), K.skin({ surface: "outline", band: "soft" }), POSTER, [
      /* 화이트보드 테두리와 아래 받침대, 받침대 위 마커 세 자루 */
      "@ .slide{box-shadow:inset 0 0 0 12px rgba(0,0,0,.16),inset 0 0 0 15px rgba(255,255,255,.4),inset 0 0 0 17px rgba(0,0,0,.14)}",
      "@ .deco::before{content:'';position:absolute;left:60px;right:60px;bottom:17px;height:9px;border-radius:5px;background:rgba(0,0,0,.18)}",
      "@ .deco::after{content:'';position:absolute;right:150px;bottom:24px;width:330px;height:20px;background:linear-gradient(90deg,var(--ink) 0 33%,var(--accent) 33% 67%,var(--accent2) 67%);" + MASK(MARKERS) + "}",
      /* 손글씨 제목 + 마커 밑줄 */
      "@ .eyebrow{font-family:var(--f-display);font-weight:400;letter-spacing:-.04em}@ .eyebrow .src{font-family:var(--f-body);font-weight:700}",
      "@ .slide .title{letter-spacing:-.07em;line-height:1.15}",
      "@ .title::after{content:'';display:block;width:300px;height:22px;margin-top:8px;background:var(--accent2);" + MASK(SWOOSH) + "}",
      "@ .t-cover .title::after,@ .t-finale .title::after{display:none}",
      /* 손으로 그린 칸: 굵은 테두리 + 손그림 모서리 */
      BOXES("background:none;border:4px solid var(--ink);border-radius:" + HAND + ";box-shadow:none"),
      R([".card .fr b", ".side h3", ".opt-col h3", ".voc b", ".box h3", ".num b"], "font-family:var(--f-display);font-weight:400"),
      "@ .card .fr b,@ .opt-col h3,@ .voc b,@ .box h3{color:var(--accent-text)}@ .side h3{color:var(--accent-text)}@ .side.right h3{color:var(--accent2)}",
      "@ ul.think li i,@ ol.sum li i,@ ol.act-steps li i,@ .flow li i{font-family:var(--f-body);font-weight:900}@ ul.think li i{color:var(--accent2)}",
      "@ .tline .row > b{font-family:var(--f-body);font-weight:800;color:var(--accent-text)}",
      "@ .opt-col.rec{border:6px solid var(--accent);background:var(--accent-soft)}@ .rec-chip{background:var(--accent2);color:#fff}",
      "@ .key:not(.key-line){background:none;border:4px solid var(--accent2);border-radius:" + HAND + ";box-shadow:none}",
      "@ .std{background:none;border:4px dashed var(--accent);border-radius:" + HAND + "}",
      "@ .tbl thead th{background:none;color:var(--accent-text);border-bottom:5px solid var(--accent);font-family:var(--f-display);font-weight:400}@ .tbl tbody tr:nth-child(even){background:none}",
      /* 흐름: 손그림 칸 사이에 마커 화살표 */
      "@ .flow{column-gap:46px}@ .flow li{clip-path:none}@ .flow li:first-child{clip-path:none}",
      "@ .flow li+li::before{content:'';position:absolute;left:-44px;top:50%;width:38px;height:30px;margin-top:-15px;background:var(--accent2);" + MASK(HARROW) + "}",
      "@ .opt,@ .ord{border-radius:" + HAND + "}",
      "@ .bar-row .bt,@ .bar-row .bt i{border-radius:" + HAND + "}@ .chart-note{border-left:10px solid var(--accent2)}",
      "@ .num b::after{content:'';display:block;width:70%;height:16px;margin-top:2px;background:currentColor;" + MASK(SWOOSH) + "}",
      "@ figure.ph img{border-radius:" + HAND + "}",
      "@ .tags li{border:4px solid var(--ink);border-radius:" + HAND + ";font-family:var(--f-display);font-weight:400;padding:4px 20px}",
      /* 표지: 큰 글자를 마커 색으로, 오른쪽 위에 별·화살표 낙서 */
      "@ .t-cover .kicker{font-family:var(--f-display);font-weight:400}",
      "@ .t-cover .big{color:var(--accent2)}",
      "@ .t-cover:not(.has-bg)::before{content:'';position:absolute;right:110px;top:110px;width:380px;height:300px;z-index:1;background:var(--accent);" + MASK(DOODLE) + "}",
      "@ .cover-img{border:6px solid var(--ink);border-radius:" + HAND + "}@ .cover-img::after{display:none}",
      /* 장 표지: 손그림 괄호 + 물결 낙서 */
      "@ .t-section .sec-in{border-radius:" + HAND + "}",
      "@ .t-section .sec-label{display:inline-block;font-family:var(--f-display);font-weight:400;letter-spacing:-.05em;color:var(--accent2);border-bottom:5px solid var(--accent2)}",
      "@ .t-section .title::after{width:420px;height:30px}",
      "@ .t-section:not(.has-bg)::before{content:'';position:absolute;right:120px;bottom:150px;width:300px;height:240px;z-index:1;background:var(--accent2);" + MASK(DOODLE2) + "}",
      /* 마무리: 손그림 말풍선 */
      "@ .t-finale .fin-in{text-align:center;background:none;border:0}",
      "@ .t-finale::before{content:'';position:absolute;right:110px;top:110px;width:380px;height:300px;z-index:1;background:var(--accent);" + MASK(DOODLE) + "}",
      "@ .t-finale .title{font-family:var(--f-display);font-weight:400}@ .t-finale .msg{color:var(--ink)}",
      "@ .t-finale .sign{font-family:var(--f-display);font-weight:400;color:var(--accent2)}"
    ])
  }, toned([
    P("검정·빨강", "#e8e4d9", "#141414", "#1b3e9c", "#c1121f", "#ffd43b"),
    P("파랑 마커", "#dde2e8", "#0c1a3a", "#1549b8", "#c2410c", "#ffd43b"),
    P("빨강 마커", "#e9e2dc", "#1c0f0f", "#b3121f", "#1e40af", "#ffe066"),
    P("초록 마커", "#e0e6dd", "#0e1d14", "#0b6b35", "#b3121f", "#ffe066"),
    P("보라 마커", "#e1dde7", "#170f26", "#5b21a6", "#0f766e", "#ffd43b"),
    P("주황 마커", "#eae3d8", "#20140a", "#b04a00", "#1e3a8a", "#ffd43b"),
    P("청록 마커", "#dde6e5", "#072221", "#006a70", "#b3125a", "#ffe066"),
    P("남색·주황", "#dfe2ea", "#0d1530", "#1e2d78", "#b45309", "#ffd43b"),
    P("갈색 마커", "#e7e0d3", "#20150b", "#7a3e0e", "#1d4ea6", "#ffd43b"),
    P("자주 마커", "#e9e0e4", "#1b0d16", "#a3155f", "#1d5aa6", "#ffe066")
  ]));

  /* ================= 2. 자석 카드: 종이 카드를 둥근 자석으로 붙인 판 ================= */
  function MAG(c) {
    return "background:radial-gradient(circle at 34% 30%,rgba(255,255,255,.7) 0 15%,rgba(255,255,255,0) 16%)," + c +
      ";border:3px solid var(--ink);border-radius:50%";
  }
  var TRIO = "radial-gradient(circle at 35px 35px,var(--accent) 0 28px,var(--ink) 28px 32px,transparent 32.5px)," +
    "radial-gradient(circle at 130px 35px,var(--accent2) 0 28px,var(--ink) 28px 32px,transparent 32.5px)," +
    "radial-gradient(circle at 225px 35px,var(--pen3) 0 28px,var(--ink) 28px 32px,transparent 32.5px)";

  fam({
    id: "fm-white-2", pack: "13", sub: "white", name: "자석 카드",
    desc: "점 무늬 판 위에 종이 카드를 둥근 자석으로 붙였습니다. 개념 카드를 하나씩 붙여 가며 정리하는 수업에 맞습니다.",
    fonts: { display: "suit", body: "pretendard" }, titleWeight: 900, radius: 8,
    css: COMMON.concat(K.frameText(), K.skin({ surface: "outline", band: "soft" }), POSTER, [
      /* 점 무늬 판과 왼쪽 위 자석 세 개 */
      "@ .deco::before{content:'';position:absolute;inset:0;background-image:radial-gradient(rgba(0,0,0,.13) 1.8px,transparent 2.4px);background-size:44px 44px;background-position:22px 22px}",
      "@ .deco::after{content:'';position:absolute;left:40px;top:18px;width:150px;height:42px;" +
        "background:radial-gradient(circle at 21px 21px,var(--accent) 0 16px,var(--ink) 16px 19px,transparent 19.5px)," +
        "radial-gradient(circle at 75px 21px,var(--accent2) 0 16px,var(--ink) 16px 19px,transparent 19.5px)," +
        "radial-gradient(circle at 129px 21px,var(--pen3) 0 16px,var(--ink) 16px 19px,transparent 19.5px)}",
      "@ .t-cover::before,@ .t-section::before,@ .t-finale::before{content:'';position:absolute;left:60%;right:0;top:0;bottom:0;background-image:radial-gradient(rgba(0,0,0,.16) 2px,transparent 2.6px);background-size:44px 44px;background-position:22px 22px}",
      /* 카드: 굵은 테두리 종이 + 위 가운데 자석 */
      BOXES("background:var(--card);border:4px solid var(--ink);border-radius:8px;box-shadow:none"),
      BOX_PSEUDO("::before", "content:'';position:absolute;top:-19px;left:50%;margin-left:-19px;width:38px;height:38px;z-index:2;" + MAG("var(--accent)")),
      "@ .card:nth-child(3n+2)::before,@ .voc:nth-child(3n+2)::before{background:radial-gradient(circle at 34% 30%,rgba(255,255,255,.7) 0 15%,rgba(255,255,255,0) 16%),var(--accent2)}",
      "@ .card:nth-child(3n)::before,@ .voc:nth-child(3n)::before{background:radial-gradient(circle at 34% 30%,rgba(255,255,255,.7) 0 15%,rgba(255,255,255,0) 16%),var(--pen3)}",
      "@ ul.pts li::before{position:static;display:inline-grid;width:22px;height:22px;margin-right:12px;" + MAG("var(--accent)") + "}",
      "@ .side.right h3{color:var(--accent2)}@ .num b{color:var(--ink)}@ .num:first-child b,@ .num.hl b{color:var(--accent2)}",
      "@ .opt-col.rec{border:5px solid var(--accent);background:var(--card)}",
      "@ .key:not(.key-line){background:var(--card);border:4px solid var(--ink);border-radius:8px;box-shadow:none}",
      "@ .key-chip{background:var(--accent);color:var(--accent-ink);border-radius:999px}",
      "@ .tbl-wrap::before,@ .tbl-wrap::after{content:'';position:absolute;top:-17px;width:34px;height:34px;z-index:2;" + MAG("var(--accent2)") + "}@ .tbl-wrap::before{left:24px}@ .tbl-wrap::after{right:24px}",
      "@ .tbl thead th{background:var(--accent-soft);color:var(--ink);border-bottom:4px solid var(--ink)}@ .tbl tbody tr:nth-child(even){background:none}",
      /* 흐름: 자석 카드 사이에 화살표 */
      "@ .flow{column-gap:44px}@ .flow li{clip-path:none}@ .flow li:first-child{clip-path:none}",
      "@ .flow li+li::after{content:'→';position:absolute;left:-42px;top:50%;margin-top:-24px;width:40px;text-align:center;font:900 40px/48px var(--f-body);color:var(--accent2)}",
      "@ .opt,@ .ord{background:var(--card);border-radius:8px}",
      "@ figure.ph img{border:3px solid var(--ink);border-radius:8px}",
      "@ .bar-row .bt,@ .bar-row .bt i{border-radius:999px}@ .chart-note{border-left:10px solid var(--accent)}",
      /* 표지: 두 자석으로 붙인 큰 종이 한 장(가운데) */
      "@ .t-cover .cover-in{text-align:center;background:var(--card);border:4px solid var(--ink);border-radius:8px}",
      "@ .t-cover .cover-in::before,@ .t-cover .cover-in::after{content:'';position:absolute;top:-27px;width:54px;height:54px;" + MAG("var(--accent2)") + "}",
      "@ .t-cover .cover-in::before{left:70px}@ .t-cover .cover-in::after{right:70px;" + MAG("var(--accent)") + "}",
      "@ .t-cover .big{color:var(--accent)}",
      "@ .cover-img{border:4px solid var(--ink);border-radius:8px}@ .cover-img::after{inset:auto;top:-26px;left:50%;margin-left:-26px;width:52px;height:52px;" + MAG("var(--accent)") + "}",
      "@ .tags li{background:var(--card);border:3px solid var(--ink);border-radius:8px}",
      /* 장 표지: 가운데 큰 자석 하나로 붙인 종이 */
      "@ .t-section .sec-in{text-align:center;background:var(--card);border:4px solid var(--ink);border-radius:8px}",
      "@ .t-section .sec-in::before{content:'';position:absolute;top:-32px;left:50%;margin-left:-32px;width:64px;height:64px;" + MAG("var(--accent2)") + "}",
      "@ .t-section .sec-label{display:inline-block;background:var(--accent);color:var(--accent-ink);border-radius:999px;letter-spacing:.04em}",
      /* 마무리: 자석 세 개 + 제목 종이 */
      "@ .t-finale .fin-in{text-align:center}",
      "@ .t-finale .fin-in::before{content:'';display:block;margin:0 auto 34px;width:260px;height:70px;background:" + TRIO + "}",
      "@ .t-finale .title{display:inline-block;background:var(--card);border:4px solid var(--ink);border-radius:8px}",
      "@ .t-finale .msg{color:var(--ink)}@ .t-finale .sign{color:var(--accent2)}"
    ])
  }, toned([
    P("흰 자석판", "#e2e4e3", "#121417", "#1c47b5", "#c8161d", "#ffd43b"),
    P("빨간 자석", "#e6e2df", "#1a1212", "#c0161f", "#1b3e9c", "#ffd43b"),
    P("초록 자석", "#dfe5e0", "#0e1c14", "#0d7a3c", "#b3121f", "#ffe066"),
    P("주황 자석", "#e8e2d8", "#1f150a", "#b34700", "#1e40af", "#ffd43b"),
    P("파란 자석", "#dbe2ea", "#0b1832", "#1557c0", "#c2410c", "#ffe066"),
    P("보라 자석", "#e3e0ea", "#181028", "#6d28d9", "#0f766e", "#ffd43b"),
    P("청록 자석", "#dce5e4", "#072221", "#00737a", "#c2185b", "#ffe066"),
    P("남색 자석", "#dfe1e8", "#0e1530", "#283593", "#c62828", "#ffd43b"),
    P("분홍 자석", "#e9e0e3", "#1d0f16", "#b0186a", "#1f5fa8", "#ffe066"),
    P("먹 자석", "#e1e1df", "#0c0c0c", "#2b2b2b", "#c1121f", "#ffd43b")
  ]));

  /* ================= 3. 칸 판서: 굵은 테두리로 칸을 나눈 판서 ================= */
  var CELL = "background:none;border:0;border-radius:0;box-shadow:none;outline:4px solid var(--ink);outline-offset:-2px";
  var TODO = SVG(515, 832, '<rect x="0" y="88" width="515" height="5"/>' + [210, 360, 510, 660].map(function (y) {
    return '<rect x="64" y="' + (y - 32) + '" width="60" height="60" rx="4" fill="none" stroke="#000" stroke-width="7"/>' + ST("M164 " + (y + 22) + "H450", 6);
  }).join("") + ST("M76 208L94 228L136 168", 10));

  fam({
    id: "fm-white-3", pack: "13", sub: "white", name: "칸 판서",
    desc: "판 전체를 굵은 테두리로 두르고 제목·내용·아랫단을 칸으로 나눴습니다. 표와 분류처럼 칸을 채워 가며 정리하는 수업에 맞습니다.",
    fonts: { display: "dohyeon", body: "pretendard" }, titleWeight: 400, radius: 0,
    css: COMMON.concat(K.frameText(), K.skin({ surface: "outline", band: "soft" }), POSTER, [
      /* 판 테두리 */
      "@ .deco::before{content:'';position:absolute;left:40px;right:40px;top:28px;bottom:30px;border:5px solid var(--ink);border-radius:4px}",
      "@ .t-cover .deco::before,@ .t-section .deco::before,@ .t-finale .deco::before{border:0}",
      "@ .foot::before,@ .foot .prog{display:none}@ .foot-n{border-left:4px solid var(--ink);padding-left:18px;align-self:stretch;display:flex;align-items:center}",
      "@ .ch-tab{color:var(--ink)}@ .eyebrow{color:var(--accent-text)}",
      /* 제목: 굵은 가로줄이 본문 칸의 윗선 */
      "@ .fit>.title::after{content:'';display:block;height:5px;background:var(--ink);margin-top:14px}",
      "@ .fit>.title::before{content:'';display:inline-block;width:.42em;height:.42em;background:var(--accent);margin-right:.3em;vertical-align:.06em}",
      /* 칸: 겹친 굵은 선으로 이어 붙인 표 칸 */
      R([".cards", ".vocab", "ul.think", ".nums", ".options", ".compare", ".mini-flow"], "gap:0"),
      BOXES(CELL),
      R([".num", ".std", ".vs"], CELL),
      R([".card .fr b", ".voc b", ".opt-col h3", ".side h3"], "border-bottom:3px solid var(--ink);color:var(--accent-text)"),
      "@ .side.right h3{color:var(--accent2)}@ ul.think li i{color:var(--accent2)}",
      "@ .opt-col.rec{background:var(--accent-soft);outline:6px solid var(--accent);outline-offset:-3px}@ .rec-chip{border-radius:0}",
      "@ .vs{display:grid;place-items:center;color:var(--accent2)}",
      "@ ul.pts li::before{position:static;display:inline-block;width:16px;height:16px;margin-right:12px;border-radius:0;background:var(--ink)}",
      "@ .key:not(.key-line){background:none;border:0;border-top:5px solid var(--ink);border-radius:0;box-shadow:none}",
      "@ .key-chip{background:var(--accent);color:var(--accent-ink);border-radius:0}",
      "@ .tbl{border-collapse:collapse;outline:4px solid var(--ink);outline-offset:-2px}@ .tbl th,@ .tbl td{border:3px solid var(--ink)}",
      "@ .tbl thead th{background:var(--accent-soft);color:var(--ink);border-bottom:5px solid var(--ink);font-family:var(--f-display);font-weight:400}@ .tbl tbody tr:nth-child(even){background:none}",
      "@ .tline{gap:0;outline:4px solid var(--ink);outline-offset:-2px}@ .tline .row{gap:0;align-items:center}@ .tline .row:first-child{border-top:0}",
      "@ .tline .row > b{align-self:stretch;display:flex;align-items:center;border-right:4px solid var(--ink)}",
      "@ ol.sum{gap:0;outline:4px solid var(--ink);outline-offset:-2px}@ ol.sum li{grid-template-columns:90px 1fr;align-items:center}@ ol.sum li:last-child{border-bottom:0}",
      "@ ol.sum li i{align-self:stretch;display:flex;align-items:center;justify-content:center;border-right:4px solid var(--ink);color:var(--accent-text)}",
      /* 활동 단계: 칸 사이를 띄우지 않고 한 판으로 잇는다(요약 ol.sum 과 같은 칸 판서). 단계 카드(ol.act-steps li)가 상자(DeckKit.BOX)가 된 뒤로
         카드 겉은 다른 상자와 같이 두고(일부만 꾸미면 box-part), 판 바깥 굵은 테두리만 목록에 준다 — 칸 사이 선은 카드 테두리 2+2px 가 4px 로 맞닿는다 */
      "@ ol.act-steps{gap:0;outline:4px solid var(--ink);outline-offset:-2px}@ ol.act-steps li i{color:var(--accent-text)}@ .act-meta b{color:var(--accent-text)}",
      /* 흐름: 칸 경계마다 동그란 화살표 */
      "@ .flow{gap:0}@ .flow li{clip-path:none}@ .flow li:first-child{clip-path:none}",
      "@ .flow li+li::before{content:'→';position:absolute;left:-22px;top:50%;margin-top:-22px;width:44px;height:44px;display:grid;place-items:center;background:var(--sheet);border:4px solid var(--ink);border-radius:50%;font:900 24px/1 var(--f-body);color:var(--accent-text);z-index:2}",
      R(rowStart("::before"), "display:none"),
      "@ .opt,@ .ord{border-width:4px;border-radius:0}@ .ord::before{border-radius:0}",
      "@ figure.ph img{border-radius:0}@ .bar-row .bt,@ .bar-row .bt i{border-radius:0}",
      "@ .chart-note{border:0;outline:4px solid var(--ink);outline-offset:-2px;border-top:12px solid var(--accent)}",
      /* 표지: 왼쪽 머리 칸 + 오른쪽 '할 일' 칸(무늬 칸) */
      "@ .t-cover .kicker{color:var(--ink);font-weight:800;border-bottom:5px solid var(--ink)}",
      "@ .t-cover .big{color:var(--accent)}",
      "@ .t-cover .tags{gap:0}@ .t-cover .tags li{border:0;border-radius:0;outline:4px solid var(--ink);outline-offset:-2px}",
      "@ .t-cover:not(.has-bg) .deco::after{content:'';position:absolute;top:33px;bottom:35px;right:45px;width:520px;border-left:5px solid var(--ink);background:var(--accent-soft)}",
      "@ .t-cover:not(.has-bg)::before{content:'';position:absolute;top:33px;bottom:35px;right:45px;width:515px;z-index:2;background:var(--ink);" + MASK(TODO) + "}",
      "@ .cover-img{border-left:5px solid var(--ink)}@ .cover-img::after{display:none}",
      /* 장 표지: 왼쪽 큰 번호 칸 | 오른쪽 제목 칸 */
      "@ .t-section::before{content:'';position:absolute;top:33px;bottom:35px;right:45px;width:515px;border:5px solid var(--ink)}",
      "@ .t-finale::before{content:'';position:absolute;top:33px;bottom:35px;right:45px;width:515px;border:5px solid var(--ink)}",
      "@ .t-section .sec-label{display:inline-block;font-family:var(--f-display);color:var(--accent-text);border-bottom:5px solid var(--ink)}",
      /* 마무리: 머리 칸 + 굵은 가로줄 */
      "@ .t-finale .fin-in{text-align:center}",
      "@ .t-finale .fin-in .title{border-bottom:5px solid var(--ink)}",
      "@ .t-finale .msg{color:var(--ink)}@ .t-finale .sign{color:var(--accent2)}"
    ])
  }, toned([
    P("먹 칸", "#e4e2db", "#0d0d0d", "#1b3e9c", "#c1121f", "#ffd43b"),
    P("쪽빛 칸", "#dee3e8", "#0a1a36", "#17419e", "#b3261e", "#ffe066"),
    P("초록 칸", "#e0e5dc", "#0c1d12", "#0a6630", "#a61b1b", "#ffe066"),
    P("적갈 칸", "#e8e1d9", "#1e100a", "#9c2a12", "#1d4ea6", "#ffd43b"),
    P("보라 칸", "#e3e0e8", "#140d22", "#55209c", "#0f6e66", "#ffd43b"),
    P("청록 칸", "#dce4e2", "#06201e", "#00666b", "#b3124f", "#ffe066"),
    P("남색 칸", "#dee0e6", "#0c1430", "#1f2c70", "#b45309", "#ffd43b"),
    P("갈색 칸", "#e6dfd2", "#1c130a", "#6f3a10", "#1f55a6", "#ffd43b"),
    P("자주 칸", "#e8dfe3", "#1a0c15", "#9c1457", "#1f5aa6", "#ffe066"),
    P("회색 칸", "#dfdfdf", "#111111", "#333333", "#c1121f", "#ffd43b")
  ]));

  /* ================= 4. 번호 단계: 동그란 번호가 중심인 단계 판 ================= */
  function DOTS(filled) {
    var ring = filled ? "var(--accent) 0 16px" : "var(--card) 0 11px,var(--ink) 11px 16px";
    return "radial-gradient(circle at 18px 18px,var(--accent) 0 16px,transparent 16.5px)," +
      "radial-gradient(circle at 130px 18px," + ring + ",transparent 16.5px)," +
      "radial-gradient(circle at 242px 18px," + ring + ",transparent 16.5px)," +
      "linear-gradient(" + (filled ? "var(--accent),var(--accent)" : "var(--ink),var(--ink)") + ") 0 15px/100% 6px no-repeat";
  }

  fam({
    id: "fm-white-4", pack: "13", sub: "white", name: "번호 단계",
    desc: "쪽 번호를 오른쪽 위 큰 원에 두고, 목록·카드·흐름을 모두 동그란 번호로 이었습니다. 차례대로 따라 하는 실습·풀이 수업에 맞습니다.",
    fonts: { display: "blackhan", body: "suit" }, titleWeight: 400, radius: 18,
    css: COMMON.concat(K.frameText(), K.skin({ surface: "outline", band: "soft" }), POSTER, [
      /* 쪽 번호를 오른쪽 위 큰 원으로 */
      "@ .foot-n{position:absolute;right:60px;top:60px;width:112px;height:112px;border-radius:50%;border:6px solid var(--ink);background:var(--card);display:grid;place-items:center;font-family:var(--f-display);font-weight:400;color:var(--accent-text)}",
      "@ .eyebrow .eb{display:inline-block;border:4px solid var(--accent);border-radius:999px;color:var(--accent-text)}",
      "@ .fit>.title::after{content:'';display:block;width:118px;height:22px;margin-top:18px;background:radial-gradient(circle at 11px 11px,var(--accent) 0 10px,transparent 10.5px),radial-gradient(circle at 59px 11px,var(--accent2) 0 10px,transparent 10.5px),radial-gradient(circle at 107px 11px,var(--ink) 0 10px,transparent 10.5px)}",
      /* 글머리도 번호 원 */
      "@ ul.pts:not(.goals){counter-reset:pt}@ ul.pts:not(.goals) li{counter-increment:pt}",  /* 학습 목표 목록(.goals)은 엔진의 번호 세기를 쓴다(덮어쓰면 목표 번호가 0) */
      "@ ul.pts:not(.goals) li::before{content:counter(pt) '.';position:static;margin-right:10px;color:var(--accent-text);font-weight:900;font-family:var(--f-display)}",
      /* 상자: 굵은 테두리 카드, 모서리 18 */
      BOXES("background:var(--card);border:4px solid var(--ink);border-radius:18px;box-shadow:none"),
      "@ .side h3{color:var(--accent-text)}@ .side.right h3{color:var(--accent2)}",
      "@ .cards{counter-reset:cd}@ .card{counter-increment:cd}@ .card .fr b{color:var(--ink)}",
      "@ .vocab{counter-reset:vc}@ .voc{counter-increment:vc}",
      R(["ul.think li i", "ol.sum li i", "ol.act-steps li i"], "color:var(--accent-text);font-weight:900"),
      "@ ol.sum li{grid-template-columns:86px 1fr;align-items:center}",
      "@ ol.act-steps li{grid-template-columns:74px 1fr;align-items:center}",
      "@ .num:first-child,@ .num.hl{border-color:var(--accent2)}",
      /* 흐름: 번호 원 + 굵은 선 */
      "@ .flow{column-gap:28px}@ .flow li{clip-path:none}@ .flow li:first-child{clip-path:none}",
      "@ .flow li i{color:var(--accent-text);font-weight:900;background:none;border-radius:0}",
      R(rowStart("::before"), "display:none"),
      "@ .tline .row > b{border:4px solid var(--accent);border-radius:999px;line-height:1.4}",
      "@ .key:not(.key-line){background:var(--card);border:4px solid var(--ink);border-radius:999px;box-shadow:none}@ .key-chip{background:var(--accent2);color:#fff;border-radius:999px}",
      "@ .tbl-wrap{overflow:hidden}",
      "@ .tbl thead th{background:var(--accent-soft);color:var(--ink);border-bottom:5px solid var(--accent);font-family:var(--f-display);font-weight:400}",
      "@ .tbl thead th:first-child,@ .tbl thead th:last-child{border-radius:0}@ .tbl tbody tr:nth-child(even){background:var(--accent-soft)}@ .tbl tbody tr:last-child th,@ .tbl tbody tr:last-child td{border-bottom:0}",
      "@ .opt,@ .ord{border-radius:18px}@ .ord::before{border:4px solid var(--ink)}",
      "@ .chart-note{border:4px solid var(--ink);border-radius:18px;background:var(--card)}@ .bar-row .bt,@ .bar-row .bt i{border-radius:999px}",
      "@ figure.ph img{border-radius:18px}",
      /* 표지: 오른쪽에 큰 외곽 숫자 1 (무늬 칸) */
      "@ .t-cover:not(.has-bg) .deco::after{content:'1';position:absolute;right:120px;top:50%;transform:translateY(-50%);font-family:var(--f-display);font-size:700px;line-height:1;color:var(--accent-soft);-webkit-text-stroke:0}",
      "@ .t-cover .kicker{display:inline-block;border:4px solid var(--ink);border-radius:999px;color:var(--ink);font-weight:800}",
      "@ .t-cover .big{color:var(--accent2)}",
      "@ .t-cover .cover-in::after{content:'';display:block;margin-top:40px;width:260px;height:36px;background:" + DOTS(false) + "}",
      "@ .tags li{border-radius:999px}",
      "@ .cover-img{border:6px solid var(--ink);border-radius:28px}@ .cover-img::after{display:none}",
      "@ .t-section::before,@ .t-finale::before{content:'';position:absolute;right:140px;top:50%;margin-top:-170px;width:340px;height:340px;border:26px solid var(--accent2);border-radius:50%;opacity:.35}",
      /* 장 표지: 가운데 큰 번호 원 */
      "@ .t-section .sec-label{display:inline-block;font-weight:900;border-radius:999px;border:8px solid var(--accent);background:var(--accent);color:var(--accent-ink);white-space:nowrap}",
      "@ .t-section .deco::after{content:'';position:absolute;left:50%;bottom:70px;margin-left:-130px;width:260px;height:36px;background:" + DOTS(false) + "}",
      /* 마무리: 큰 확인 표시 원, 아래 단계 점이 모두 채워짐 */
      "@ .t-finale .fin-in::before{content:'✓';display:grid;place-items:center;width:150px;height:150px;margin:0 auto var(--s4);border-radius:50%;background:var(--accent);color:var(--accent-ink);font:900 92px/1 var(--f-body)}",
      "@ .t-finale .msg{color:var(--ink)}@ .t-finale .sign{color:var(--accent2)}",
      "@ .t-finale .deco::after{content:'';position:absolute;left:50%;bottom:70px;margin-left:-130px;width:260px;height:36px;background:" + DOTS(true) + "}"
    ])
  }, toned([
    P("파랑 번호", "#e2e5e8", "#0c1426", "#1846b4", "#c1121f", "#ffd43b"),
    P("빨강 번호", "#e8e2dc", "#1a0e0e", "#b8141e", "#1b3e9c", "#ffe066"),
    P("초록 번호", "#dfe6df", "#0c1c12", "#0b6e36", "#b3261e", "#ffe066"),
    P("주황 번호", "#e9e2d6", "#1f1409", "#a84300", "#1e3a8a", "#ffd43b"),
    P("보라 번호", "#e4e0e9", "#150e24", "#5f22aa", "#0f766e", "#ffd43b"),
    P("청록 번호", "#dce5e5", "#062120", "#006a70", "#b3125a", "#ffe066"),
    P("남색 번호", "#dee1e9", "#0c142f", "#222f7a", "#b45309", "#ffd43b"),
    P("먹 번호", "#e3e3df", "#0b0b0b", "#1f1f1f", "#c1121f", "#ffd43b"),
    P("자주 번호", "#e8e0e5", "#1b0c16", "#a1155e", "#1f5aa6", "#ffe066"),
    P("갈색 번호", "#e6dfd3", "#1d140a", "#7a3f0f", "#1f55a6", "#ffd43b")
  ]));

  /* ================= 5. 한 줄 강조: 큰 글자와 형광펜, 굵은 가로줄 ================= */
  function HL(h) { return "background:linear-gradient(transparent 56%,var(--mark) 56% 90%,transparent 90%) 0 0/100% " + h + " repeat-y"; }

  fam({
    id: "fm-white-5", pack: "13", sub: "white", name: "한 줄 강조",
    desc: "아주 큰 글자에 형광펜을 칠하고 굵은 가로줄로 한 줄을 띄웠습니다. 한 장에 꼭 기억할 한 문장을 남기는 수업·안내에 맞습니다.",
    fonts: { display: "wanted", body: "wanted" }, titleWeight: 900, radius: 0,
    css: COMMON.concat(K.frameText(), K.skin({ surface: "outline", band: "soft" }), POSTER, [
      /* 왼쪽 마커 세로줄 */
      "@ .deco::before{content:'';position:absolute;left:70px;top:72px;bottom:92px;width:8px;border-radius:4px;background:var(--accent2)}",
      "@ .t-cover .deco::before,@ .t-finale .deco::before{display:none}",
      "@ .eyebrow{letter-spacing:.06em;color:var(--ink)}@ .eyebrow .eb::before{content:'';display:inline-block;width:40px;height:8px;background:var(--accent);margin-right:14px;vertical-align:.25em}",
      /* 제목: 줄마다 형광펜 */
      "@ .fit>.title{letter-spacing:-.035em;line-height:1.2;" + HL("1.2em") + "}",
      /* 상자 없이 굵은 윗줄만 */
      BOXES("background:none;border:0;border-top:8px solid var(--accent);border-radius:0;box-shadow:none"),
      "@ .opt-col.rec{background:var(--accent-soft)}@ .rec-chip{border-radius:0}",
      "@ .card .fr b,@ .voc b,@ .side h3,@ .opt-col h3{font-weight:900;letter-spacing:-.03em}@ .card .fr b,@ .voc b{color:var(--accent-text)}@ .side.right h3{color:var(--accent2)}",
      "@ ul.think li i,@ ol.sum li i,@ ol.act-steps li i{color:var(--accent2)}@ ul.think li i{font-weight:900}",
      "@ .key:not(.key-line){background:none;border:0;border-top:6px solid var(--ink);border-bottom:6px solid var(--ink);border-left:0;border-radius:0;box-shadow:none;font-weight:900;letter-spacing:-.02em}",
      "@ .key-chip{background:var(--accent2);color:#fff;border-radius:0}",
      "@ .std{background:none;border-left:8px solid var(--accent);border-radius:0}",
      "@ .num{border-top:10px solid var(--ink)}@ .num:first-child,@ .num.hl{border-color:var(--accent2)}@ .num b{font-weight:900;letter-spacing:-.04em}",
      "@ .tbl thead th{background:none;color:var(--accent-text);border-bottom:6px solid var(--ink);font-weight:900}@ .tbl tbody tr:nth-child(even){background:none}",
      "@ .flow{column-gap:32px}@ .flow li{clip-path:none}@ .flow li:first-child{clip-path:none}",
      "@ .flow li i{font-weight:900;color:var(--accent2);letter-spacing:-.04em}",
      "@ .tline .row > b{font-weight:900}",
      "@ .opt{border-radius:0;border-width:0 0 0 10px;border-color:var(--ink);background:var(--card)}@ .ord{border-radius:0}",
      "@ .chart-note{border-left:10px solid var(--accent2);font-weight:900}",
      "@ figure.ph img,@ .bar-row .bt,@ .bar-row .bt i{border-radius:0}",
      "@ .t-section::before,@ .t-finale::before{content:'';position:absolute;top:0;bottom:0;right:0;width:40%;background:repeating-linear-gradient(90deg,var(--accent2) 0 14px,transparent 14px 44px);opacity:.3}",
      /* 표지: 가운데 아주 큰 글자에 형광펜, 위아래 굵은 줄 */
      "@ .t-cover .deco::after,@ .t-finale .deco::after{content:'';position:absolute;left:0;right:0;top:54px;bottom:54px;border-top:10px solid var(--ink);border-bottom:10px solid var(--ink)}",
      "@ .t-cover .kicker{display:flex;align-items:center;justify-content:center;gap:20px;color:var(--ink);letter-spacing:.06em}",
      "@ .t-cover .kicker::before,@ .t-cover .kicker::after{content:'';flex:none;width:60px;height:8px;background:var(--accent2)}",
      "@ .t-cover .big{display:inline-block;color:var(--ink);" + HL("100%") + "}",
      "@ .t-cover .title{letter-spacing:-.035em}",
      "@ .tags li{border-radius:0}",
      "@ .cover-img{border:6px solid var(--ink)}@ .cover-img::after{display:none}",
      /* 장 표지: 왼쪽에 아주 큰 제목 한 줄 */
      "@ .t-section .sec-label{display:flex;align-items:center;gap:16px;letter-spacing:.06em;color:var(--accent-text)}@ .t-section .sec-label::before{content:'';flex:none;width:70px;height:10px;background:var(--accent2)}",
      "@ .t-section .title{line-height:1.05;letter-spacing:-.045em}",
      "@ .t-section .sec-text{border-top:6px solid var(--ink)}",
      /* 마무리: 가운데 한 줄 + 형광펜 */
      "@ .t-finale .fin-in{text-align:center}",
      "@ .t-finale .fin-in .title{line-height:1.12;letter-spacing:-.04em;" + HL("1.12em") + "}",
      "@ .t-finale .msg{color:var(--ink)}@ .t-finale .sign{color:var(--accent2)}"
    ])
  }, toned([
    P("노랑 형광", "#e7e4da", "#111111", "#1b3e9c", "#c1121f", "#ffd43b"),
    P("분홍 형광", "#e8e1e2", "#1a1014", "#a3155f", "#1d4ea6", "#ffa8cf"),
    P("연두 형광", "#e1e5dc", "#0e1a10", "#0b6b35", "#b3121f", "#b6ef6a"),
    P("주황 형광", "#e9e2d8", "#1e1409", "#a84300", "#1e3a8a", "#ffc078"),
    P("하늘 형광", "#dee3e9", "#0b1730", "#1549b8", "#c2410c", "#9fd8ff"),
    P("보라 형광", "#e4e0e9", "#160e24", "#5b21a6", "#0f766e", "#d6b8ff"),
    P("청록 형광", "#dce5e3", "#072120", "#006a70", "#b3125a", "#8ff0d8"),
    P("빨강 형광", "#e9e1dd", "#1b0e0e", "#b3121f", "#1b3e9c", "#ffd43b"),
    P("먹·노랑", "#e2e2df", "#0a0a0a", "#1f1f1f", "#c1121f", "#ffe066"),
    P("남색 형광", "#dfe1e9", "#0d1530", "#1f2c78", "#b45309", "#ffd43b")
  ]));

  /* 흐름 칸의 연결 표시는 줄 첫 칸에서 숨긴다(여러 겹 흐름) */
  function rowStart(pseudo) { return [".flow.n6 li:nth-child(4n+1)", ".flow.n7 li:nth-child(4n+1)", ".flow.n8 li:nth-child(4n+1)"].map(function (s) { return s + pseudo; }); }
})(typeof window !== "undefined" ? window : globalThis);

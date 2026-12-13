/* 디자인 묶음 10: 축제·체육대회 · 산뜻한 · 따뜻한 (디자인 9개 × 색 10가지)
   새 디자인 방향: 색 체계는 DeckKit.tone, 상자·띠·표지는 DeckKit(skin·cover·section·finale·panel)이 만들고
   여기서는 겉 하나 · 모서리 값 · 템플릿 고유 꾸밈 · 표지 무늬 한 가지만 정한다. */
(function (g) {
  "use strict";
  var F = g.DeckFamilies || (g.DeckFamilies = []);
  var K = g.DeckKit;

  /* ---------- 색 도우미: 글자와 바탕의 대비 4.5:1 이상을 코드로 보장한다 ---------- */
  function h2r(h) { h = h.replace("#", ""); return [parseInt(h.substr(0, 2), 16), parseInt(h.substr(2, 2), 16), parseInt(h.substr(4, 2), 16)]; }
  function r2h(r) { return "#" + r.map(function (v) { v = Math.max(0, Math.min(255, Math.round(v))); return (v < 16 ? "0" : "") + v.toString(16); }).join(""); }
  function mix(a, b, t) { var x = h2r(a), y = h2r(b); return r2h([0, 1, 2].map(function (i) { return x[i] * (1 - t) + y[i] * t; })); }
  function lum(h) {
    var c = h2r(h).map(function (v) { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); });
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
  }
  function cr(a, b) { var x = lum(a), y = lum(b); if (x < y) { var t = x; x = y; y = t; } return (x + 0.05) / (y + 0.05); }
  function worst(c, bgs) { return Math.min.apply(null, bgs.map(function (b) { return cr(c, b); })); }
  function push(c, bgs, min, to) { var t = 0, o = c; while (worst(o, bgs) < min && t < 1) { t += 0.04; o = mix(c, to, t); } return o; }
  function rgba(h, a) { var c = h2r(h); return "rgba(" + c[0] + "," + c[1] + "," + c[2] + "," + a + ")"; }

  /* 팔레트: 바탕 · 글자 · 강조 · 보조 강조 · 형광펜 다섯 색만 고르면 나머지는 대비를 맞춰 만든다 */
  function P(name, sheet, ink, accent, accent2, mark) {
    var dark = lum(sheet) < 0.4;
    var card = dark ? mix(sheet, "#ffffff", 0.08) : mix(sheet, "#ffffff", 0.65);
    var line = mix(sheet, ink, dark ? 0.28 : 0.16);
    var toBg = dark ? "#ffffff" : "#000000";
    var acc = accent, w = cr("#ffffff", acc), d = cr("#14141a", acc), i = 0;
    while (w >= 3.6 && w < 4.5 && i < 20) { acc = mix(acc, "#000000", 0.05); w = cr("#ffffff", acc); i++; }
    d = cr("#14141a", acc);
    while (Math.max(w, d) < 4.5 && i < 40) { acc = mix(acc, w >= d ? "#000000" : "#ffffff", 0.06); w = cr("#ffffff", acc); d = cr("#14141a", acc); i++; }
    var accInk = w >= 4.5 ? "#ffffff" : "#14141a";
    /* 연한 강조 바탕(accent-soft)을 깐 자리에서도 글자가 읽히도록 그 바탕까지 함께 맞춘다 */
    var soft = mix(sheet, acc, dark ? 0.26 : 0.14);
    var bgs = [sheet, card, soft];
    var muted = push(mix(ink, sheet, 0.36), bgs, 5, ink);
    return {
      name: name,
      vars: K.tone({
        bg: mix(sheet, ink, 0.1), sheet: sheet, ink: ink, muted: muted, line: line, card: card,
        accent: acc, "accent-text": push(acc, bgs, 4.5, toBg), "accent-ink": accInk, "accent-soft": rgba(acc, dark ? 0.24 : 0.12),
        accent2: push(accent2, bgs, 4.5, toBg), mark: push(mark, [ink], 4.5, lum(ink) < 0.5 ? "#ffffff" : "#000000")
      })
    };
  }

  /* ---------- CSS 도우미 ---------- */
  function SV(s) { return "url('data:image/svg+xml," + encodeURIComponent(s) + "')"; }
  function MASKX(s, size, rep) {
    var u = SV(s), v = u + " 0 0/" + size + " " + rep;
    return "-webkit-mask:" + v + ";mask:" + v + ";";
  }
  /* 별 모양(뾰족한 방사형) 다각형(clip-path 용, 백분율) */
  function burst(n, a, b) {
    var pts = [], k;
    for (k = 0; k < n * 2; k++) {
      var r = k % 2 ? b : a, t = Math.PI * k / n - Math.PI / 2;
      pts.push((50 + r * Math.cos(t)).toFixed(1) + "% " + (50 + r * Math.sin(t)).toFixed(1) + "%");
    }
    return "polygon(" + pts.join(",") + ")";
  }
  /* 별 모양 점 목록(무늬 그림 용) */
  function starPts(cx, cy, n, a, b) {
    var pts = [], k;
    for (k = 0; k < n * 2; k++) {
      var r = k % 2 ? b : a, t = Math.PI * k / n - Math.PI / 2;
      pts.push((cx + r * Math.cos(t)).toFixed(1) + "," + (cy + r * Math.sin(t)).toFixed(1));
    }
    return pts.join(" ");
  }
  /* 상자 열두 가지에 같은 규칙을 씌운다 */
  var BOXSEL = K.BOX.map(function (s) { return "@ " + s; }).join(",");
  function boxes(rule) { return BOXSEL + "{" + rule + "}"; }
  function nth(suf, rule) { return K.BOX.map(function (s) { return "@ " + s + suf; }).join(",") + "{" + rule + "}"; }
  /* 모서리 한 계열: 상자 · 번호 꼬리표 · 핵심 띠 · 보기 · 표지 꼬리표를 같은 값으로 */
  function corners(box, small) {
    return [boxes("border-radius:" + box + "px"),
      "@ .cards .card::before{border-radius:" + small + "px}@ .key:not(.key-line){border-radius:" + small + "px}@ .key-chip{border-radius:" + small + "px}" +
      "@ .opt,@ .ord{border-radius:" + small + "px}@ .tags li{border-radius:" + small + "px}@ .t-cover .kicker,@ .t-section .sec-label{border-radius:" + small + "px}"];
  }

  /* 표지 · 장 표지 · 마무리: 오른쪽 40% 칸(640 × 900)에 무늬 한두 겹. 장 표지는 색 면 위라 accent-ink 로 옅게 */
  function covers(a, b, sec) {
    return [].concat(
      K.cover(), K.panel("cover", a, b),
      K.section(), K.panel("section", sec),
      K.finale(), K.panel("finale", a, b)
    );
  }
  function M(body) { return K.mask(body); }

  function fam(o, pals) {
    o.palettes = pals;
    o.vars = Object.assign({}, pals[0].vars);
    F.push(o);
  }

  /* 상자 밖에서 쓰는 공통(그대로 둬도 되는 작은 규칙) */
  var COMMON = [
    "@ .qa,@ .exp:not(.edit){background:var(--card);color:var(--ink)}",
    "@ .doc-from{color:var(--muted)}",
    /* 구성비 막대의 흰 숫자는 밝은 색 위에서 안 읽히니 어두운 알약에 담는다 */
    "@ .stack-bar .sb-seg b{background:rgba(0,0,0,.66);color:#fff;border-radius:999px}"
  ];

  /* ================= 축제·체육대회 ================= */

  /* ---- 1. 만국기 운동회: 삼각 깃발 줄 ---- */
  var FLAG_TILE = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 64"><rect width="100" height="5"/><polygon points="6,5 94,5 50,62"/></svg>';
  var FLAG_COLORS = "linear-gradient(90deg,var(--accent) 0 33.33%,var(--accent2) 33.33% 66.66%,var(--ink) 66.66%)";
  var PENNANT = "polygon(0 0,100% 0,calc(100% - 16px) 50%,100% 100%,0 100%)";
  /* 무늬: 깃발 줄 네 가닥(가로로 걸린 줄에 삼각 깃발) */
  function bunting(y, shift) {
    var d = "<path d='M0 " + y + "Q320 " + (y + 30) + " 640 " + y + "' fill='none' stroke='#000' stroke-width='6'/>", x;
    for (x = shift; x < 640; x += 92) d += "<path d='M" + x + " " + (y + 8) + "h72l-36 92z'/>";
    return d;
  }
  var FEST1_A = M(bunting(150, 18) + bunting(560, 18));
  var FEST1_B = M(bunting(350, 64) + bunting(760, 64));
  fam({
    id: "fm-fest-1", pack: "10", sub: "fest", name: "만국기 운동회",
    desc: "화면 위로 삼각 깃발 줄이 걸리고 상자는 눌린 그림자. 운동회·체육대회·학교 축제 안내에 맞습니다.",
    fonts: { display: "bagelfatone", body: "pretendard" }, titleWeight: 400, radius: 4,
    css: COMMON.concat(
      /* 깃발 줄은 위 가장자리(높이 56, 본문 칸 위), 아래 색 띠는 맨 아래 가장자리 */
      ["@ .deco::before{content:'';position:absolute;left:0;right:0;top:0;height:56px;background:" + FLAG_COLORS + " 0 0/300px 100%;" + MASKX(FLAG_TILE, "88px 56px", "repeat-x") + "}",
        "@ .deco::after{content:'';position:absolute;left:0;right:0;bottom:0;height:14px;background:repeating-linear-gradient(90deg,var(--accent) 0 60px,var(--mark) 60px 120px,var(--accent2) 120px 180px)}",
        "@ .eyebrow .eb{background:var(--accent);color:var(--accent-ink);clip-path:" + PENNANT + ";font-weight:700}",
        "@ .title::before{content:'';display:inline-block;width:.56em;height:.62em;margin-right:.32em;background:var(--accent2);clip-path:polygon(0 0,100% 50%,0 100%);vertical-align:-.02em}",
        "@ .t-cover .title::before,@ .t-section .title::before,@ .t-finale .title::before{display:none}"],
      K.skin({ surface: "pop", band: "solid" }),
      corners(4, 4),
      [boxes("box-shadow:6px 6px 0 var(--accent)"),
        nth(":nth-child(3n+2)", "box-shadow:6px 6px 0 var(--accent2)"),
        "@ .slide .side.right{box-shadow:6px 6px 0 var(--accent2)}",
        "@ ul.pts li::before{top:.5em;width:18px;height:20px;border-radius:0;background:var(--accent);clip-path:polygon(0 0,100% 50%,0 100%)}",
        "@ .side.right ul.pts li::before{background:var(--accent2)}",
        "@ .tline .row > b{background:var(--accent);color:var(--accent-ink);clip-path:" + PENNANT + "}",
        "@ .tline .row.hl > b{background:var(--mark);color:var(--ink)}"],
      covers("background:var(--accent2);" + FEST1_A, "background:var(--mark);" + FEST1_B, "background:var(--accent-ink);opacity:.3;" + FEST1_A)
    )
  }, [
    P("청백 운동회", "#ffffff", "#10213f", "#1a56db", "#e11d48", "#ffe066"),
    P("홍백 대항전", "#fffafa", "#3a0d12", "#d6293e", "#1d4ed8", "#ffd9de"),
    P("햇살 주황", "#fffaf0", "#2b1700", "#e8590c", "#1971c2", "#ffd43b"),
    P("초록 운동장", "#f6fdf6", "#0f2a14", "#2f9e44", "#e03131", "#d3f9a0"),
    P("보랏빛 응원", "#faf7ff", "#24103d", "#6f42c1", "#f08c00", "#e5dbff"),
    P("하늘 소풍", "#f2fbff", "#06303f", "#0b7fab", "#e64980", "#c5f0ff"),
    P("분홍 축제", "#fff6fa", "#3a0f27", "#d6336c", "#2b8a9e", "#ffd6e7"),
    P("병아리 노랑", "#fffdf0", "#2d2600", "#c47f00", "#1c7ed6", "#ffec99"),
    P("저녁 운동장", "#13263d", "#f4f8ff", "#ffb703", "#4cc9f0", "#ffb703"),
    P("밤 응원", "#1c1233", "#f6f1ff", "#ff6b9d", "#4dd4ff", "#ffd166")
  ]);

  /* ---- 2. 응원 피켓: 막대에 단 판과 관중석 ---- */
  /* 관중석은 바닥글(y 844~870) 아래 가장자리(높이 28)에만 */
  var CROWD = "radial-gradient(circle at 50% 100%,var(--accent) 0 17px,transparent 18px) 0 100%/52px 28px repeat-x,radial-gradient(circle at 50% 100%,var(--accent2) 0 17px,transparent 18px) 26px 100%/52px 28px repeat-x";
  var PICKET = "<g fill='none' stroke='#000' stroke-width='16' stroke-linejoin='round'><rect x='110' y='110' width='420' height='300' rx='28'/></g>" +
    "<polygon points='320,180 342,236 402,238 354,274 372,332 320,298 268,332 286,274 238,238 298,236'/>" +
    "<rect x='300' y='410' width='40' height='300'/>";
  var CROWD_SVG = (function () {
    var d = "", x, i = 0;
    for (x = 20; x < 640; x += 112) { d += "<circle cx='" + x + "' cy='" + (800 + (i % 2) * 30) + "' r='56'/>"; i++; }
    return d + "<circle cx='76' cy='740' r='40'/><circle cx='300' cy='752' r='40'/><circle cx='524' cy='740' r='40'/>";
  })();
  fam({
    id: "fm-fest-2", pack: "10", sub: "fest", name: "응원 피켓",
    desc: "또렷한 테두리와 옆으로 떨어진 옅은 면의 응원 피켓 판, 아래에는 관중석. 응원전·학급 대항전·시상식 안내에 맞습니다.",
    fonts: { display: "blackhan", body: "pretendard" }, titleWeight: 400, radius: 12,
    css: COMMON.concat(
      ["@ .slide{background-image:repeating-linear-gradient(90deg,color-mix(in srgb,var(--accent) 6%,transparent) 0 100px,transparent 100px 200px)}",
        "@ .deco::before{content:'';position:absolute;left:0;right:0;bottom:0;height:28px;background:" + CROWD + "}",
        "@ .eyebrow .eb{background:var(--ink);color:var(--sheet);border-radius:6px;font-weight:700}",
        /* 제목 밑 꾸밈 하나: 굵은 테두리의 짧은 막대(피켓 막대) */
        "@ .title::after{content:'';display:block;box-sizing:border-box;width:150px;height:14px;margin-top:10px;background:var(--accent);border:3px solid var(--ink);border-radius:4px}",
        "@ .t-cover .title::after,@ .t-section .title::after,@ .t-finale .title::after{display:none}"],
      K.skin({ surface: "outline", band: "solid" }),
      corners(12, 8),
      [boxes("border-color:var(--ink);box-shadow:8px 8px 0 var(--accent-soft)"),
        "@ .slide .side,@ .slide .ask-c,@ .slide.v-flow-h .flow li{border-top-color:var(--accent)}@ .slide .side.right{border-top-color:var(--accent2)}",
        "@ ul.pts li::before{border-radius:50%;background:var(--accent2);width:16px;height:16px;top:.6em;box-shadow:0 0 0 3px var(--ink)}",
        "@ .num{background:var(--ink);color:var(--sheet);border:0;border-radius:12px}",
        "@ .num b,@ .num:first-child b,@ .num.hl b{color:var(--mark)}@ .num span{color:var(--sheet)}",
        "@ .tbl thead th{background:var(--ink);color:var(--sheet);border-radius:0!important}"],
      covers("background:var(--accent2);" + M(PICKET), "background:var(--mark);" + M(CROWD_SVG), "background:var(--accent-ink);opacity:.3;" + M(PICKET))
    )
  }, [
    P("빨강 피켓", "#fffaf5", "#2a0a08", "#d62f1f", "#1a56db", "#ffd54f"),
    P("파랑 응원", "#f5f9ff", "#0a1f44", "#1d4ed8", "#f08c00", "#ffe066"),
    P("초록 팀", "#f4fcf6", "#0b2a18", "#198754", "#e8590c", "#ffe066"),
    P("노랑 팀", "#fffdf2", "#231b00", "#e6a700", "#1c7ed6", "#ffe066"),
    P("보라 팀", "#fbf7ff", "#260f40", "#7c3aed", "#f08c00", "#e9d8fd"),
    P("주황 팀", "#fff8f1", "#2e1500", "#ea580c", "#0b7285", "#ffd8a8"),
    P("분홍 팀", "#fff5f8", "#3a0b20", "#db2777", "#1971c2", "#ffc9de"),
    P("청록 팀", "#f2fdfc", "#052e2b", "#0d9488", "#e11d48", "#b2f2ea"),
    P("검정 경기장", "#141414", "#f7f7f2", "#ffd43b", "#ff6b6b", "#ffd43b"),
    P("남색 야간 경기", "#0d1b3e", "#f0f4ff", "#4dabf7", "#ffa94d", "#ffd43b")
  ]);

  /* ---- 3. 불꽃 방사선: 모서리에서 퍼지는 햇살과 별 ---- */
  var STAR = burst(14, 50, 37);
  var ZIGZAG = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 16"><polyline fill="none" stroke="#000" stroke-width="5" points="0,3 16,13 32,3"/></svg>';
  /* 무늬: 한가운데 큰 별 + 방사선 */
  var RAYS = (function () {
    var d = "", a, t;
    for (a = 0; a < 360; a += 15) {
      t = a * Math.PI / 180;
      d += "<polygon points='" + (320 + 250 * Math.cos(t - .045)).toFixed(1) + "," + (450 + 250 * Math.sin(t - .045)).toFixed(1) + " " +
        (320 + 470 * Math.cos(t)).toFixed(1) + "," + (450 + 470 * Math.sin(t)).toFixed(1) + " " +
        (320 + 250 * Math.cos(t + .045)).toFixed(1) + "," + (450 + 250 * Math.sin(t + .045)).toFixed(1) + "'/>";
    }
    return d;
  })();
  var BIGSTAR = "<polygon points='" + starPts(320, 450, 14, 220, 160) + "'/>";
  var MIDSTAR = "<polygon points='" + starPts(320, 450, 14, 130, 92) + "' fill='#fff'/>";
  fam({
    id: "fm-fest-3", pack: "10", sub: "fest", name: "불꽃 방사선",
    desc: "모서리에서 햇살처럼 퍼지는 선과 터지는 별. 표지는 오른쪽 칸의 터지는 별, 카드에는 번호표가 붙습니다. 시상식·개막·결과 발표에 맞습니다.",
    fonts: { display: "gugi", body: "pretendard" }, titleWeight: 400, radius: 14,
    css: COMMON.concat(
      /* 햇살은 오른쪽 위 모서리에만 아주 옅게(0.08), 별은 본문 칸 바깥 모서리에 */
      ["@ .deco::before{content:'';position:absolute;inset:0;background:repeating-conic-gradient(from 0deg at 100% 0%,var(--accent) 0 4deg,transparent 4deg 9deg);opacity:.08;-webkit-mask-image:radial-gradient(circle 700px at 100% 0%,#000,transparent);mask-image:radial-gradient(circle 700px at 100% 0%,#000,transparent)}",
        "@ .deco::after{content:'';position:absolute;right:-56px;top:-56px;width:140px;height:140px;background:radial-gradient(circle,var(--accent) 0 27%,transparent 28%),var(--mark);clip-path:" + STAR + "}",
        "@ .eyebrow::before{content:'';width:30px;height:30px;background:var(--accent2);clip-path:" + STAR + "}",
        "@ .title::after{content:'';display:block;width:300px;height:14px;margin-top:6px;background:var(--accent2);" + MASKX(ZIGZAG, "32px 16px", "repeat-x") + "}",
        "@ .t-cover .title::after,@ .t-section .title::after,@ .t-finale .title::after{display:none}"],
      K.skin({ surface: "raised", band: "solid" }),
      corners(14, 8),
      [boxes("border-color:var(--accent)"),
        "@ .slide .side.right{border-color:var(--accent2)}",
        "@ ul.pts li::before{top:.42em;width:22px;height:22px;border-radius:0;background:var(--accent2);clip-path:" + STAR + "}",
        "@ .num{border-top:0;border-bottom:6px double var(--accent)}",
        "@ .tbl tbody tr:nth-child(even){background:var(--accent-soft)}"],
      covers("background:var(--accent2);" + M(RAYS), "background:var(--mark);" + M(BIGSTAR + MIDSTAR), "background:var(--accent-ink);opacity:.3;" + M(RAYS))
    )
  }, [
    P("금빛 축포", "#fffaf0", "#2b1a00", "#d9480f", "#7048e8", "#ffe08a"),
    P("밤하늘 불꽃", "#0e1230", "#f3f4ff", "#ff7bac", "#5ee6ff", "#ffcf4d"),
    P("남보라 밤", "#1a1040", "#f5f0ff", "#b197fc", "#ffd43b", "#b197fc"),
    P("홍염", "#fff5f5", "#3b0a0a", "#e03131", "#1c7ed6", "#ffc9c9"),
    P("청량 하늘", "#f0f9ff", "#06283d", "#0a78c2", "#f06595", "#bde6ff"),
    P("연둣빛", "#f7fff0", "#1b2e05", "#5c940d", "#e64980", "#e0f5a8"),
    P("분홍 불꽃", "#fff3f8", "#3a0924", "#d6336c", "#7048e8", "#ffd0e5"),
    P("흑요석", "#0c0c10", "#f5f5f7", "#ffa94d", "#66d9e8", "#ffa94d"),
    P("심해 청록", "#082a2f", "#effffd", "#3ddbd9", "#ffa8a8", "#3ddbd9"),
    P("한여름 주황", "#fff7ed", "#3a1700", "#f76707", "#0ca678", "#ffd8a8")
  ]);

  /* ================= 산뜻한 ================= */

  /* ---- 4. 알약 버튼: 둥근 알약 모양 화면 ---- */
  /* 무늬: 길이가 다른 알약 여섯 개를 어긋나게 쌓는다 */
  function pill(x, y, w, h) { return "<rect x='" + x + "' y='" + y + "' width='" + w + "' height='" + h + "' rx='" + (h / 2) + "'/>"; }
  var PILLS_A = pill(60, 150, 460, 120) + pill(180, 330, 400, 120) + pill(40, 510, 360, 120) + pill(250, 690, 330, 120);
  var PILLS_B = pill(540, 150, 60, 120) + pill(600, 330, 30, 120) + pill(420, 510, 120, 120) + pill(60, 690, 160, 120);
  fam({
    id: "fm-fresh-1", pack: "10", sub: "fresh", name: "알약 버튼",
    desc: "모든 단추와 꼬리표가 알약 모양. 앱 화면처럼 산뜻한 느낌으로 과학·정보·진로 수업에 맞습니다.",
    fonts: { display: "suit", body: "pretendard" }, titleWeight: 800, radius: 28,
    css: COMMON.concat(
      ["@ .slide{background-image:linear-gradient(165deg,var(--sheet) 55%,var(--accent-soft) 100%)}",
        /* 위 가장자리의 알약 점 셋, 바닥 가장자리의 긴 알약 하나 */
        "@ .deco::before{content:'';position:absolute;left:100px;top:30px;width:92px;height:22px;background:radial-gradient(circle at 11px 11px,var(--accent2) 0 8px,transparent 9px),radial-gradient(circle at 46px 11px,var(--accent) 0 8px,transparent 9px),radial-gradient(circle at 81px 11px,var(--line) 0 8px,transparent 9px)}",
        "@ .deco::after{content:'';position:absolute;right:-90px;bottom:0;width:380px;height:24px;border-radius:999px;background:var(--accent-soft)}",
        "@ .eyebrow .eb{background:var(--accent-soft);color:var(--accent-text);border-radius:999px}",
        "@ .title{letter-spacing:-.035em}"],
      K.skin({ surface: "raised", band: "soft" }),
      corners(28, 999),
      ["@ .cards .card::before{width:auto}",
        "@ ul.pts li::before{top:.62em;width:20px;height:14px;border-radius:999px;left:0}",
        "@ .tline .row > b{background:var(--accent-soft);color:var(--accent-text);border-radius:999px;text-align:center}",
        "@ .tline .row.hl > b{background:var(--accent);color:var(--accent-ink)}",
        "@ .bar-row .bt,@ .bar-row .bt i,@ .stack-bar{border-radius:999px}"],
      covers("background:var(--accent2);" + M(PILLS_A), "background:var(--mark);" + M(PILLS_B), "background:var(--accent-ink);opacity:.25;" + M(PILLS_A))
    )
  }, [
    P("민트 알약", "#f4fffb", "#0b2e26", "#0e9f7e", "#f06595", "#c7f5e8"),
    P("하늘 알약", "#f3f9ff", "#0b2545", "#1c7ed6", "#f59f00", "#cfe8ff"),
    P("라벤더", "#f8f5ff", "#2a1a4d", "#7950f2", "#12b886", "#e4daff"),
    P("복숭아", "#fff6f2", "#3a1608", "#e8590c", "#1c7ed6", "#ffd8c4"),
    P("레몬 소다", "#fffef0", "#2a2800", "#c59000", "#0ca678", "#fff3a3"),
    P("딸기 우유", "#fff4f8", "#3a0d22", "#e64980", "#0ca678", "#ffd6e6"),
    P("바다 청록", "#f0fcfd", "#062f35", "#0c8599", "#f76707", "#c5f6fa"),
    P("라임", "#f9fff0", "#1d2b04", "#5c940d", "#7048e8", "#e9fac8"),
    P("흑백 모노", "#ffffff", "#111827", "#1f2937", "#3b82f6", "#e5e7eb"),
    P("한밤 앱", "#0f172a", "#f1f5f9", "#38bdf8", "#f472b6", "#38bdf8")
  ]);

  /* ---- 5. 큰 원 하나: 화면을 가로지르는 큰 원 ---- */
  var CIRCLE_A = "<circle cx='320' cy='450' r='250'/>";
  var CIRCLE_B = "<circle cx='320' cy='450' r='320' fill='none' stroke='#000' stroke-width='10'/><circle cx='590' cy='140' r='34'/>";
  fam({
    id: "fm-fresh-2", pack: "10", sub: "fresh", name: "큰 원 하나",
    desc: "큰 원 하나가 화면을 지배하는 구도. 상자는 위 굵은 선만 긋고, 표지는 오른쪽 칸의 큰 원. 도입·개념 설명 수업에 맞습니다.",
    fonts: { display: "wanted", body: "pretendard" }, titleWeight: 800, radius: 0,
    css: COMMON.concat(
      /* 바닥 모서리의 옅은 원(진하기 0.1 이하)과 위 왼쪽 점 하나 */
      ["@ .deco::before{content:'';position:absolute;right:-190px;bottom:-290px;width:640px;height:640px;border-radius:50%;background:var(--accent-soft);opacity:.8}",
        "@ .deco::after{content:'';position:absolute;left:38px;top:40px;width:22px;height:22px;border-radius:50%;background:var(--accent2)}",
        "@ .title::before{content:'';display:inline-block;width:.5em;height:.5em;border-radius:50%;background:var(--accent);margin-right:.34em;vertical-align:.04em}",
        "@ .t-cover .title::before,@ .t-section .title::before,@ .t-finale .title::before{display:none}",
        "@ .eyebrow{letter-spacing:.08em}"],
      K.skin({ surface: "rule", band: "solid" }),
      [boxes("border-top-color:var(--accent)"),
        nth(":nth-child(3n+2)", "border-top-color:var(--accent2)"),
        "@ .slide .side,@ .slide .ask-c,@ .slide.v-flow-h .flow li{border-top-color:var(--accent)}@ .slide .side.right{border-top-color:var(--accent2)}",
        "@ .cards .card::before{border-radius:999px}@ .key:not(.key-line){border-radius:0}@ .opt,@ .ord{border-radius:999px}@ .tags li{border-radius:999px}@ .t-cover .kicker,@ .t-section .sec-label{border-radius:999px}",
        "@ ul.pts li::before{border-radius:50%;width:16px;height:16px;top:.58em}",
        
        "@ .bar-row .bt,@ .bar-row .bt i{border-radius:999px}"],
      covers("background:var(--accent2);" + M(CIRCLE_A), "background:var(--mark);" + M(CIRCLE_B), "background:var(--accent-ink);opacity:.25;" + M(CIRCLE_A))
    )
  }, [
    P("아침 하늘", "#f7fbff", "#0b2a4a", "#2f80ed", "#ff8a3d", "#d6e9ff"),
    P("산호", "#fff7f5", "#3a1410", "#ef5d4f", "#1f78b4", "#ffd9d2"),
    P("초원", "#f6fff4", "#10300f", "#2f9e44", "#f08c00", "#d6f5d0"),
    P("보라 노을", "#faf6ff", "#2a1550", "#8b5cf6", "#f97316", "#e8dcff"),
    P("오렌지 해", "#fffaf3", "#3a1d00", "#f76707", "#0b7285", "#ffe0b8"),
    P("옥빛", "#f1fffb", "#07322a", "#12a07f", "#e64980", "#c4f3e6"),
    P("장미", "#fff5f7", "#3e0a1a", "#e03166", "#1c7ed6", "#ffd0dc"),
    P("쪽빛", "#f5f7ff", "#101d4d", "#3b5bdb", "#f59f00", "#dbe4ff"),
    P("밤바다", "#0d1f33", "#eef6ff", "#4cc9f0", "#ffb703", "#4cc9f0"),
    P("숯 노랑", "#17171a", "#f6f6f0", "#ffd43b", "#74c0fc", "#ffd43b")
  ]);

  /* ---- 6. 유리 카드: 투명 유리판과 밝은 그라데이션 ---- */
  /* 무늬: 겹친 유리판 둘(윤곽 + 옅은 면) */
  var GLASS_A = "<rect x='70' y='150' width='430' height='330' rx='56' fill-opacity='.45'/><circle cx='520' cy='170' r='60'/>";
  var GLASS_B = "<rect x='140' y='420' width='430' height='330' rx='56' fill='none' stroke='#000' stroke-width='12'/>";
  fam({
    id: "fm-fresh-3", pack: "10", sub: "fresh", name: "유리 카드",
    desc: "번지는 빛 위에 맑은 선의 판이 겹치는 밝은 그라데이션. 표지는 오른쪽 칸에 겹친 유리판. 프로젝트·발표 수업에 맞습니다.",
    /* 제목 글꼴: 고딕 A1 굵은꼴은 폭이 넓어 긴 제목이 두 줄로 꺾이고, 글 많은 장면(실험 · 흐름 · 자료 넣기)이 최소 배율에서도 넘쳤다
       (2026-12-02 최종 검사 오류 6) → 같은 굵기의 좁은 프리텐다드로 */
    fonts: { display: "pretendard", body: "pretendard" }, titleWeight: 800, radius: 24,
    css: COMMON.concat(
      /* 번지는 빛은 가장자리에 아주 옅게(0.1 이하) */
      ["@ .slide{background-image:linear-gradient(135deg,var(--sheet) 30%,color-mix(in srgb,var(--sheet) 80%,var(--accent)))}",
        "@ .deco::before{content:'';position:absolute;left:-140px;top:-130px;width:520px;height:520px;border-radius:50%;background:var(--accent);filter:blur(70px);opacity:.1}",
        "@ .deco::after{content:'';position:absolute;right:-120px;bottom:-140px;width:560px;height:560px;border-radius:50%;background:var(--accent2);filter:blur(80px);opacity:.1}",
        "@ .eyebrow{letter-spacing:.1em}",
        "@ .title::after{content:'';display:block;width:132px;height:7px;border-radius:4px;margin-top:18px;background:linear-gradient(90deg,var(--accent),var(--accent2))}",
        "@ .t-cover .title::after,@ .t-section .title::after,@ .t-finale .title::after{display:none}"],
      K.skin({ surface: "outline", band: "soft" }),
      corners(24, 999),
      [boxes("border-color:var(--accent)"),
        "@ .slide .side.right{border-color:var(--accent2)}",
        "@ .key:not(.key-line){border-radius:999px}",
        "@ ul.pts li::before{border-radius:50%;background:linear-gradient(135deg,var(--accent),var(--accent2));width:16px;height:16px;top:.58em}",
        "@ .num{border-radius:24px;border:2px solid var(--accent)}"],
      covers("background:var(--accent);" + M(GLASS_A), "background:var(--accent2);" + M(GLASS_B), "background:var(--accent-ink);opacity:.25;" + M(GLASS_A + GLASS_B))
    )
  }, [
    P("유리 하늘", "#eef6ff", "#0b2545", "#2563eb", "#ec4899", "#bfdbfe"),
    P("유리 민트", "#ecfdf8", "#053a2f", "#0d9488", "#7c3aed", "#a7f3d0"),
    P("유리 라일락", "#f5f0ff", "#2a1550", "#7c3aed", "#0891b2", "#ddd6fe"),
    P("유리 복숭아", "#fff1ec", "#451a0b", "#ea580c", "#db2777", "#fed7aa"),
    P("유리 레몬", "#fffbe6", "#3a3000", "#c2860a", "#0ea5e9", "#fde68a"),
    P("유리 분홍", "#fff0f6", "#4a0d29", "#db2777", "#6366f1", "#fbcfe8"),
    P("유리 연둣", "#f4ffe9", "#1f3305", "#4d7c0f", "#e11d48", "#d9f99d"),
    P("유리 자정", "#0b1020", "#eef2ff", "#818cf8", "#f472b6", "#818cf8"),
    P("유리 숲", "#0c1f1a", "#ecfdf5", "#34d399", "#fbbf24", "#34d399"),
    P("유리 노을", "#1d1030", "#fdf2f8", "#fb7185", "#fbbf24", "#fb7185")
  ]);

  /* ================= 따뜻한 ================= */

  /* ---- 7. 리넨 자수: 천 질감과 바느질 ---- */
  var LINEN = "repeating-linear-gradient(0deg,rgba(0,0,0,.03) 0 1px,transparent 1px 4px),repeating-linear-gradient(90deg,rgba(0,0,0,.03) 0 1px,transparent 1px 4px)";
  var STITCH = "color-mix(in srgb,var(--accent) 62%,transparent)";
  /* 무늬: 점선 고리 둘과 단추 셋(자수 틀) */
  function button(cx, cy, r) {
    return "<path fill-rule='evenodd' d='M" + (cx - r) + " " + cy + "a" + r + " " + r + " 0 1 0 " + (2 * r) + " 0a" + r + " " + r + " 0 1 0 -" + (2 * r) + " 0z" +
      "M" + (cx - 14) + " " + (cy - 14) + "a5 5 0 1 0 .1 0zM" + (cx + 14) + " " + (cy - 14) + "a5 5 0 1 0 .1 0zM" + (cx - 14) + " " + (cy + 14) + "a5 5 0 1 0 .1 0zM" + (cx + 14) + " " + (cy + 14) + "a5 5 0 1 0 .1 0z'/>";
  }
  var STITCH_A = "<circle cx='320' cy='450' r='250' fill='none' stroke='#000' stroke-width='8' stroke-dasharray='28 20' stroke-linecap='round'/><circle cx='320' cy='450' r='190' fill='none' stroke='#000' stroke-width='6' stroke-dasharray='18 16' stroke-linecap='round'/>";
  var STITCH_B = button(320, 450, 70) + button(150, 180, 46) + button(500, 730, 54);
  fam({
    id: "fm-warm-1", pack: "10", sub: "warm", name: "리넨 자수",
    desc: "리넨 천 바탕에 바느질 점선 테두리. 표지는 오른쪽 칸의 자수 고리와 단추. 국어·도덕·가정 수업에 맞습니다.",
    fonts: { display: "kopubbatang", body: "gowun" }, titleWeight: 700, radius: 12,
    css: COMMON.concat(
      /* 바늘땀 테두리는 가장자리에서 22 안쪽에 얇게 */
      ["@ .slide{background-image:" + LINEN + "}@ .slide b{font-synthesis-weight:none}",
        "@ .deco::before{content:'';position:absolute;inset:22px;border:3px dashed " + STITCH + ";border-radius:22px}",
        "@ .eyebrow .eb{background:var(--card);border:2px dashed " + STITCH + ";border-radius:8px}",
        "@ .title::after{content:'';display:block;width:240px;margin-top:14px;border-top:3px dashed var(--accent)}",
        "@ .t-cover .title::after,@ .t-section .title::after,@ .t-finale .title::after{display:none}"],
      K.skin({ surface: "outline", band: "solid" }),
      corners(12, 8),
      [boxes("border:2px dashed var(--accent)"),
        "@ .slide .side{border-top:8px solid var(--accent)}@ .slide .side.right{border-top-color:var(--accent2);border-color:var(--accent2)}",
        "@ .slide .ask-c,@ .slide.v-flow-h .flow li{border-top:8px solid var(--accent)}",
        "@ .opt-col.rec{border:4px solid var(--accent)}",
        "@ ul.pts li::before{width:20px;height:20px;border-radius:50%;background:none;border:3px dashed var(--accent);top:.5em}",
        "@ .side.right ul.pts li::before{border-color:var(--accent2)}",
        "@ .num{border:0;border-top:3px dashed var(--accent)}",
        "@ .tline .row{border-top:3px dashed " + STITCH + "}",
        "@ .tbl tbody tr:nth-child(even){background:var(--accent-soft)}@ .tbl td,@ .tbl th{border-bottom:2px dashed " + STITCH + "}"],
      covers("background:var(--accent2);" + M(STITCH_A), "background:var(--mark);" + M(STITCH_B), "background:var(--accent-ink);opacity:.3;" + M(STITCH_A))
    )
  }, [
    P("아마포", "#f6efe0", "#3a2a14", "#a8562a", "#4a7c59", "#f0d9a0"),
    P("오트밀", "#f3ede3", "#33291f", "#8a5a3b", "#4f7a68", "#e5d3b3"),
    P("세이지", "#eef0e4", "#2a3320", "#5d7a45", "#b5651d", "#dbe6b6"),
    P("분홍 리넨", "#faeeea", "#402219", "#b8504a", "#4f7a68", "#f3cfc6"),
    P("블루 데님", "#e9eef3", "#1c2c40", "#3d5f8f", "#c2693d", "#cfdcec"),
    P("겨자 천", "#f7efd6", "#3a2c05", "#a67200", "#7a4a8f", "#f5de8a"),
    P("먹 회색", "#ecebe6", "#26262b", "#55606e", "#b0503a", "#d8d6cc"),
    P("자두", "#f4e9ee", "#3b1a2c", "#8f3a63", "#4f7a6a", "#ecc9db"),
    P("밤 갈색", "#2b211b", "#f6ece0", "#e0a96d", "#8fbf9f", "#e0a96d"),
    P("짙은 숲", "#1f2a24", "#eef3e8", "#9fd18b", "#f2b36b", "#9fd18b")
  ]);

  /* ---- 8. 아치 창: 둥근 아치 창과 풍경 ---- */
  /* 무늬: 아치 창(창틀 + 가운데 살대 + 해) */
  var ARCH_A = "<path d='M110 800V330a210 210 0 0 1 420 0V800z' fill='none' stroke='#000' stroke-width='22' stroke-linejoin='round'/><path d='M320 120V800M110 520H530' stroke='#000' stroke-width='14' fill='none'/>";
  var ARCH_B = "<circle cx='430' cy='360' r='46'/><path d='M60 830H580' stroke='#000' stroke-width='18' stroke-linecap='round'/>";
  fam({
    id: "fm-warm-2", pack: "10", sub: "warm", name: "아치 창",
    desc: "왼쪽 가장자리에 작은 아치 창이 서 있고 상자는 부드러운 올린 면. 표지는 오른쪽 칸의 큰 아치 창. 사회·역사·문학 수업에 맞습니다.",
    fonts: { display: "hahmlet", body: "pretendard" }, titleWeight: 700, radius: 24,
    css: COMMON.concat(
      /* 작은 아치 창: 왼쪽 여백 안(폭 56, x 20~76) */
      ["@ .deco::before{content:'';position:absolute;left:20px;top:72px;bottom:0;width:56px;border:4px solid var(--accent);border-bottom:0;border-radius:28px 28px 0 0;background:linear-gradient(var(--sheet),var(--sheet)) 50% 0/4px 100% no-repeat,radial-gradient(circle 12px at 50% 24%,var(--mark) 0 98%,transparent 100%),var(--accent-soft)}",
        "@ .eyebrow::before{content:'';width:18px;height:26px;border-radius:9px 9px 0 0;background:var(--accent2)}",
        "@ .title{letter-spacing:-.03em}"],
      K.skin({ surface: "raised", band: "solid" }),
      corners(24, 999),
      ["@ .cards .card:nth-child(3n+2){background:var(--accent-soft)}",
        "@ ul.pts li::before{top:.5em;width:18px;height:22px;border-radius:9px 9px 0 0;background:var(--accent)}",
        "@ .side.right ul.pts li::before{background:var(--accent2)}",
        "@ .num{border-top:0;border-bottom:5px solid var(--accent)}",
        "@ .tline .row{border-top:0;border-bottom:2px solid var(--line)}"],
      covers("background:var(--accent2);" + M(ARCH_A), "background:var(--mark);" + M(ARCH_B), "background:var(--accent-ink);opacity:.3;" + M(ARCH_A))
    )
  }, [
    P("테라코타", "#fbf3ea", "#3b2218", "#c2603a", "#5f7f6e", "#f2c9a8"),
    P("올리브", "#f5f3e6", "#2f3319", "#6b7a2a", "#c0612f", "#e2e6b3"),
    P("라일락 베이지", "#f6f0f2", "#3a2a3a", "#8a5a8f", "#b5703a", "#e6d2ea"),
    P("바다 유리", "#eef6f3", "#12332e", "#2f8a7a", "#d0683d", "#c6e8df"),
    P("살구", "#fdf1e8", "#43241a", "#d9774a", "#4f7f8a", "#fbd3b6"),
    P("모래 하늘", "#f7f2e8", "#2c3342", "#4f6f9a", "#c8793f", "#d3e0ef"),
    P("장미 먼지", "#f9eeee", "#44222a", "#b85468", "#6a8a6a", "#f1ccd3"),
    P("버섯 회갈", "#efebe5", "#2e2a26", "#7a6552", "#4f7f72", "#dcd2c4"),
    P("한밤 창가", "#1e2433", "#f3efe6", "#f2b968", "#8fb7d9", "#f2b968"),
    P("자작 숲 밤", "#18261f", "#eef0e4", "#c9d98a", "#f0a878", "#c9d98a")
  ]);

  /* ---- 9. 손글씨 메모: 마스킹 테이프와 붙임쪽지 ---- */
  var TORN = "polygon(0 0,3% 14%,0 30%,2% 52%,0 74%,3% 100%,100% 100%,98% 78%,100% 56%,97% 32%,100% 14%,98% 0)";
  var TAPE = "color-mix(in srgb,var(--mark) 82%,transparent)";
  /* 무늬: 비스듬히 겹쳐 붙인 쪽지 둘과 테이프 */
  var NOTE_A = "<g transform='rotate(-7 300 400)'><rect x='90' y='150' width='400' height='440'/></g>";
  var NOTE_B = "<g transform='rotate(6 340 560)'><rect x='170' y='400' width='380' height='400' fill-opacity='.8'/></g><g transform='rotate(-4 300 150)'><rect x='190' y='110' width='200' height='56'/></g>";
  fam({
    id: "fm-warm-3", pack: "10", sub: "warm", name: "손글씨 메모",
    desc: "마스킹 테이프 띠와 붙임쪽지 카드. 표지는 오른쪽 칸에 겹쳐 붙인 쪽지. 모둠 활동·글쓰기·생활 수업에 맞습니다.",
    fonts: { display: "singleday", body: "gowun" }, titleWeight: 400, radius: 4,
    css: COMMON.concat(
      ["@ .slide{background-image:radial-gradient(rgba(0,0,0,.07) 1.2px,transparent 1.6px),radial-gradient(rgba(255,255,255,.4) 1.2px,transparent 1.6px);background-size:18px 18px,18px 18px;background-position:0 0,9px 9px}@ .slide b{font-synthesis-weight:none}",
        /* 제목 밑 꾸밈 하나: 찢은 테이프 한 조각 */
        "@ .title::after{content:'';display:block;width:200px;height:16px;margin-top:8px;background:" + TAPE + ";clip-path:" + TORN + "}",
        "@ .t-cover .title::after,@ .t-section .title::after,@ .t-finale .title::after{display:none}",
        "@ ul.pts:not(.goals) li::before{content:'✓';width:auto;height:auto;border-radius:0;background:none;color:var(--accent-text);font:400 40px/1 var(--f-display);top:.1em;left:2px}",
        "@ .side.right ul.pts li::before{color:var(--accent2)}"],
      K.skin({ surface: "raised", band: "solid" }),
      corners(4, 4),
      ["@ .opt-col.rec{border-style:dashed}",
        "@ .tline .row{border-top:2px dashed var(--line)}@ .tline .row > b{background:" + TAPE + ";color:var(--ink);clip-path:" + TORN + "}",
        "@ .tline .row.hl > b{background:var(--accent);color:var(--accent-ink)}",
        "@ .tbl thead th{background:var(--ink);color:var(--sheet);border-radius:0!important}@ .tbl tbody tr:nth-child(even){background:" + TAPE + "}@ .tbl tbody tr:nth-child(even) :is(td,th){color:var(--ink)}",
        "@ .chart-note{border-left-style:dashed}"],
      covers("background:var(--accent);" + M(NOTE_A), "background:var(--mark);" + M(NOTE_B), "background:var(--accent-ink);opacity:.25;" + M(NOTE_A))
    )
  }, [
    P("크래프트", "#efe2c8", "#3a2a12", "#a8582a", "#3f7a65", "#ffe38a"),
    P("노랑 메모", "#fdf6dc", "#33290a", "#b57800", "#2f6fa8", "#ffe45e"),
    P("분홍 메모", "#fcece8", "#43201a", "#c2493f", "#3f7a8f", "#ffc7bd"),
    P("하늘 메모", "#eaf3f7", "#15303d", "#2b7aa3", "#c0663a", "#bfe2f2"),
    P("연두 메모", "#eef3dc", "#25330f", "#5c8a1f", "#b5503a", "#d6ec9a"),
    P("라벤더 메모", "#f1ecf6", "#2d2147", "#7a56b5", "#b8703a", "#ddd0f0"),
    P("흰 도화지", "#fbfaf6", "#222222", "#2f5fd0", "#d9482b", "#ffe66d"),
    P("먹지", "#e6e3dc", "#1f2124", "#4a5560", "#b5463a", "#fadf8a"),
    P("칠판 메모", "#26332e", "#f3f1e6", "#ffd9a0", "#9fd8c0", "#ffd9a0"),
    P("밤 공책", "#221f33", "#f3f0ff", "#ffc27a", "#9fb7ff", "#ffc27a")
  ]);
})(typeof window !== "undefined" ? window : globalThis);

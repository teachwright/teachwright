/* 디자인 묶음 02: 수학 · 과학 · 정보 (9가지 디자인, 디자인마다 색 10가지)
   템플릿은 색 · 글꼴 · 모서리 · 상자 겉 한 가지 · 무늬 한 가지만 정한다. 상자 · 띠 · 표지의 겉은 공통 도우미(DeckKit, kit.js)가 만든다.
   배치 · 여백 · 글자 크기는 엔진이 정한 그대로 둔다(참고/시안-템플릿/갈래-지시서.md) */
(function (g) {
  "use strict";
  var F = g.DeckFamilies || (g.DeckFamilies = []);
  var K = g.DeckKit;

  /* ---------- 공통 도우미 ---------- */
  /* 작은 꾸밈(제목 밑 수직선 · 글머리 기호 · 가장자리 틀)에 쓰는 가림막: SVG는 모양으로만 쓰고 색은 var(--…)로 칠한다 */
  function svg(w, h, body) {
    return 'url("data:image/svg+xml,' + encodeURIComponent("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 " + w + " " + h + "'>" + body + "</svg>") + '")';
  }
  function mask(img, pos) { var v = img + " " + (pos || "0 0/100% 100%") + " no-repeat"; return "-webkit-mask:" + v + ";mask:" + v; }
  var MONO = "'IBM Plex Mono',Consolas,monospace";
  function pal(name, v) { return { name: name, vars: v || {} }; }
  function rgba(h, a) { var n = parseInt(h.slice(1), 16); return "rgba(" + (n >> 16) + "," + ((n >> 8) & 255) + "," + (n & 255) + "," + a + ")"; }
  /* 점으로 그린 그림(픽셀): "X"가 칠한 칸. 한 칸 s, 왼쪽 위 (ox, oy) 에서 시작하는 네모들을 돌려준다 */
  function pixels(rows, s, ox, oy) {
    var b = "";
    rows.forEach(function (r, y) { for (var x = 0; x < r.length; x++) if (r.charAt(x) === "X") b += "<rect x='" + ((ox || 0) + x * s) + "' y='" + ((oy || 0) + y * s) + "' width='" + s + "' height='" + s + "'/>"; });
    return b;
  }
  function pix(rows, s) { return svg(rows[0].length * s, rows.length * s, pixels(rows, s)); }
  function sels(list, post) { return list.map(function (x) { return "@ " + x + (post || ""); }).join(","); }

  /* ---------- 새 디자인 방향의 공통 도우미 ---------- */
  /* 색 10가지에 새 색 체계를 씌운다. 이 묶음의 색은 '바탕 색 + 덮어쓸 값' 꼴이라 먼저 합치고, 옅은 강조색 면(accent-soft)이 없으면 만든다 */
  function toned(base, list, o) {
    return list.map(function (p) {
      var v = Object.assign({}, base, p.vars);
      if (!v["accent-soft"] && K.isHex(v.accent) && K.isHex(v.sheet)) v["accent-soft"] = rgba(v.accent, K.lum(v.sheet) < K.DARK_LUM ? 0.2 : 0.1);
      return { name: p.name, vars: K.tone(v, o) };
    });
  }
  /* 상자 열두 가지 전부를 고른 선택자(상자를 더 꾸밀 때는 늘 이 목록 전부에) */
  function box(post) { return sels(K.BOX, post); }
  /* 각진 디자인: 상자 밖의 작은 것(번호 꼬리표 · 띠 딱지 · 태그 · 표지 꼬리표)도 같은 모서리 값으로 */
  function corner(r) {
    /* 모서리 0: 정의의 radius: 0 은 엔진이 '안 정함'으로 읽어 기본 둥근 모서리가 남는다. 띠 · 보기까지 직접 각지게 적는다 */
    var sq = r === "0" ? "@ .key:not(.key-line){border-radius:0}@ .opt,@ .ord{border-radius:0}" : "";
    return sq + "@ .cards .card::before{border-radius:" + r + "}@ .key-chip{border-radius:" + r + "}@ .tags li{border-radius:" + r + "}@ .t-cover .kicker,@ .t-section .sec-label{border-radius:" + r + "}";
  }
  /* 한 색 그림(가림막)을 그리는 조각 */
  function line(d, w, o) { return "<path d='" + d + "' fill='none' stroke='#000' stroke-width='" + w + "' stroke-linecap='" + (o || "round") + "' stroke-linejoin='" + (o ? "miter" : "round") + "'/>"; }
  function ring(x, y, r, w) { return "<circle cx='" + x + "' cy='" + y + "' r='" + r + "' fill='none' stroke='#000' stroke-width='" + w + "'/>"; }
  function dot(x, y, r) { return "<circle cx='" + x + "' cy='" + y + "' r='" + r + "'/>"; }
  /* 표지 · 장 표지 · 마무리: 무늬 한 가지를 오른쪽 무늬 칸(640 × 900)에. a = 주 그림(강조색), b = 곁들인 조각(보조색, 없어도 됨)
     o.a: 표지 · 마무리에서 주 그림의 진하기, o.sec: 장 표지(색 면 위)에서 주 그림의 진하기 */
  function scenes(a, b, o) {
    o = o || {};
    function m(color, art, op) { return art ? "background:" + color + ";" + (op ? "opacity:" + op + ";" : "") + K.mask(art) : null; }
    return [].concat(
      K.cover(), K.panel("cover", m("var(--accent)", a, o.a), m("var(--accent2)", b)),
      K.section(), K.panel("section", m("var(--cover-ink,var(--accent-ink))", a, o.sec || ".26"), m("var(--cover-pop,var(--pop))", b)),
      K.finale(), K.panel("finale", m("var(--accent)", a, o.a), m("var(--accent2)", b)));
  }
  /* 모든 디자인에 넣는 규칙: 색 10가지(밝은 색 · 어두운 색) 어디서나 그래프 · 자료 카드의 글자가 읽히게 */
  var COMMON = [
    "@ .stack-bar .sb-seg{color:var(--sheet)}",
    "@ .s0{background:var(--accent)}@ .s1{background:var(--accent2)}@ .s2{background:var(--ink)}@ .s3{background:var(--muted)}",
    "@ .s4{background:color-mix(in srgb,var(--accent) 55%,var(--ink))}@ .s5{background:color-mix(in srgb,var(--accent2) 55%,var(--ink))}",
    "@ .spot{color:var(--sheet);border-color:var(--sheet)}@ ol.mk-notes li b{color:var(--sheet)}@ .act-timer.done{color:var(--sheet)}",
    /* 자료 카드는 엔진이 어두운 글자색을 박아 두었다: 카드색이 어두운 색 벌에서도 읽히게 템플릿 글자색을 따르게 한다 */
    "@ .doc-card{color:var(--ink)}@ .doc-from{color:var(--muted)}"
  ];
  function add(o) { o.css = COMMON.concat(o.css); F.push(o); }

  /* ===================== 수학 1: 좌표평면 =====================
     겉: 올린 면(왼쪽 · 아래 두 변만 그은 L자 좌표축) · 모서리 4 · 무늬: 좌표축 위 포물선 · 틀: 왼쪽 · 아래 가장자리의 좌표축 */
  var M1_AX = (function () {
    var t = "", v;
    for (v = 80; v < 1540; v += 40) t += "M" + v + " 882V894";
    for (v = 848; v > 60; v -= 40) t += "M34 " + v + "H46";
    return svg(1600, 900, "<g stroke='#000' fill='none' stroke-linecap='round'><path d='M40 888H1566M40 888V32' stroke-width='3'/><path d='" + t + "' stroke-width='2'/></g>" +
      "<path d='M1548 878L1574 888L1548 898ZM30 50L40 24L50 50Z'/>");
  })();
  var M1_NUMLINE = svg(260, 18, "<path d='M2 9H244M2 3V15M52 3V15M102 3V15M152 3V15M202 3V15' stroke='#000' stroke-width='3' fill='none'/><path d='M242 2L258 9L242 16Z'/><circle cx='152' cy='9' r='7'/>");
  var M1_PLANE = "<g fill='none' stroke='#000' stroke-linecap='round'><path d='M40 640H610M118 820V110' stroke-width='5'/>" +
    "<path d='M198 630v20M278 630v20M358 630v20M438 630v20M518 630v20M108 560h20M108 480h20M108 400h20M108 320h20M108 240h20' stroke-width='4'/></g><path d='M592 626l26 14-26 14zM104 128l14-26 14 26z'/>";
  var M1_CURVE = "<path d='M160 150Q340 1010 520 150' fill='none' stroke='#000' stroke-width='14' stroke-linecap='round'/><circle cx='340' cy='580' r='20'/>";
  var M1_BASE = { bg: "#e6eaf0", sheet: "#fbfcfe", ink: "#14203a", muted: "#56627a", line: "#d5dce7", card: "#ffffff",
    accent: "#1f4fd1", "accent-ink": "#ffffff", accent2: "#d1343f", mark: "#ffe27a" };
  var M1_PALS = toned(M1_BASE, [
      pal("청람"),
      pal("초록 모눈", { sheet: "#f7fbf8", card: "#ffffff", ink: "#132a1f", muted: "#4f6659", line: "#d2e2d8", accent: "#0f7a4a", "accent-ink": "#ffffff", accent2: "#c2410c", mark: "#fde68a", bg: "#e1ebe4" }),
      pal("자줏빛", { sheet: "#fcfaff", card: "#ffffff", ink: "#23173a", muted: "#5e5375", line: "#e2dbef", accent: "#6d28d9", "accent-ink": "#ffffff", accent2: "#be185d", mark: "#fde68a", bg: "#ebe5f3" }),
      pal("주황 그래프", { sheet: "#fffaf5", card: "#ffffff", ink: "#2b1a0f", muted: "#6b5646", line: "#eddccb", accent: "#c2410c", "accent-ink": "#ffffff", accent2: "#1d4ed8", mark: "#fef08a", bg: "#f1e6da" }),
      pal("먹선", { sheet: "#fafaf9", card: "#ffffff", ink: "#111111", muted: "#555555", line: "#d9d9d6", accent: "#111827", "accent-ink": "#ffffff", accent2: "#dc2626", mark: "#fde047", bg: "#e7e7e4" }),
      pal("청록", { sheet: "#f5fbfb", card: "#ffffff", ink: "#0f2a2e", muted: "#4c6669", line: "#cfe3e4", accent: "#0e7490", "accent-ink": "#ffffff", accent2: "#be123c", mark: "#fde68a", bg: "#dfecec" }),
      pal("남색 밤", { sheet: "#121a2e", card: "#1a2440", ink: "#eef2ff", muted: "#a5b0cc", line: "#2d3a5c", accent: "#7cb2ff", "accent-ink": "#0b1a33", accent2: "#ff8a7a", mark: "rgba(124,178,255,.35)", bg: "#0b1120" }),
      pal("연분홍", { sheet: "#fff8fa", card: "#ffffff", ink: "#2a1420", muted: "#6d5160", line: "#f0dbe4", accent: "#be185d", "accent-ink": "#ffffff", accent2: "#1e40af", mark: "#fde68a", bg: "#f3e3ea" }),
      pal("모래", { sheet: "#faf7f0", card: "#ffffff", ink: "#2a2416", muted: "#635b48", line: "#e5dcc6", accent: "#875800", "accent-ink": "#ffffff", accent2: "#0f5f8c", mark: "#fcd34d", bg: "#ece5d4" }),
      pal("흑판", { sheet: "#102420", card: "#163430", ink: "#eaf5f0", muted: "#a3c2b8", line: "#2b4a44", accent: "#6ee7b7", "accent-ink": "#062a1e", accent2: "#fcd34d", mark: "rgba(110,231,183,.3)", bg: "#0a1815" })
  ]);
  add({
    id: "fm-math-1", pack: "02", sub: "math",
    name: "좌표평면", desc: "장면 가장자리를 x·y축이 지나고 제목 밑에 수직선이 놓입니다. 칸은 두 변만 그은 좌표축 꼴, 표지에는 포물선이 놓입니다. 함수·그래프·도형의 방정식 수업에 맞습니다.",
    fonts: { display: "wanted", body: "pretendard" }, titleWeight: 800, radius: 4,
    vars: M1_PALS[0].vars, palettes: M1_PALS,
    css: [
      "@ .deco::before{content:'';position:absolute;inset:0;background:var(--muted);opacity:.55;" + mask(M1_AX) + "}",
      "@ .eyebrow::before{content:'';width:14px;height:14px;border-radius:50%;border:3px solid var(--accent2)}",
      "@ .title::after{content:'';display:block;width:260px;height:18px;margin-top:10px;background:var(--accent);" + mask(M1_NUMLINE) + "}",
      "@ ul.pts li::before{width:18px;height:18px;border-radius:50%;background:var(--sheet);border:4px solid var(--accent);top:.48em}",
      "@ .side.right ul.pts li::before{background:var(--sheet);border-color:var(--accent2)}"
    ].concat(
      K.skin({ surface: "raised", band: "solid" }),
      [box() + "{border:0;border-left:4px solid var(--ink);border-bottom:4px solid var(--ink);border-radius:0;box-shadow:none}",
        "@ .slide .side{border-top:0;border-left-color:var(--accent);border-bottom-color:var(--accent)}@ .slide .side.right{border-left-color:var(--accent2);border-bottom-color:var(--accent2)}",
        "@ .slide.v-flow-h .flow li{border-top:0;border-left-color:var(--accent);border-bottom-color:var(--accent)}",
        corner("4px")],
      scenes(M1_CURVE, M1_PLANE, { sec: ".9" }))
  });

  /* ===================== 수학 2: 기하 도형 =====================
     겉: 눌린 그림자(원색 그림자, 오른쪽 아래만 둥근 모서리) · 모서리 0(한쪽 28) · 무늬: 겹친 원 · 삼각형 · 정사각형 · 틀: 귀퉁이의 원과 삼각형 */
  var TRI = "clip-path:polygon(50% 0,100% 100%,0 100%)";
  var M2_ROUND = "<circle cx='330' cy='400' r='210'/><path d='M60 790h520v16H60z'/>";
  var M2_EDGES = "<path d='M480 540L610 770H350zM60 600h170v170H60z'/><circle cx='520' cy='170' r='44'/>";
  var M2_BASE = { bg: "#e7decd", sheet: "#f6f1e7", ink: "#1b1a1f", muted: "#5a5650", line: "#ddd3c2", card: "#fffaf0",
    accent: "#2747b8", "accent-ink": "#ffffff", accent2: "#c8361f", mark: "#f5c518" };
  var M2_PALS = toned(M2_BASE, [
      pal("바우하우스"),
      pal("몬드리안", { sheet: "#fbfbf8", card: "#ffffff", ink: "#111111", muted: "#555555", line: "#dddddd", accent: "#1f3fbf", accent2: "#c8241b", mark: "#f7d117", bg: "#e8e8e4" }),
      pal("올리브", { sheet: "#f3f1e6", card: "#fbfaf3", ink: "#1f2116", muted: "#5b5d4a", line: "#dcd9c3", accent: "#4d6a1c", accent2: "#b83c0b", mark: "#f2c94c", bg: "#e3e0cf" }),
      pal("청록 주황", { sheet: "#f1f5f4", card: "#fbfdfc", ink: "#10201f", muted: "#4d5f5d", line: "#d1dcda", accent: "#0f6e6e", accent2: "#b9440f", mark: "#ffcf4a", bg: "#dde6e4" }),
      pal("검정 노랑", { sheet: "#f5f2ea", card: "#fdfbf6", ink: "#121212", muted: "#55524b", line: "#dcd7cb", accent: "#121212", accent2: "#c81e1e", mark: "#ffd400", bg: "#e4dfd3" }),
      pal("보라 분홍", { sheet: "#f7f2f7", card: "#fdfafd", ink: "#221626", muted: "#625468", line: "#e3d6e5", accent: "#5b21b6", accent2: "#b8235a", mark: "#fbbf24", bg: "#e8dde9" }),
      pal("하늘 빨강", { sheet: "#f2f6fb", card: "#fbfcfe", ink: "#121a2a", muted: "#4f5b70", line: "#d3dce8", accent: "#1d5fb8", accent2: "#c62828", mark: "#ffc93c", bg: "#dde5ef" }),
      pal("초록 바우", { sheet: "#f4f6ef", card: "#fcfdf9", ink: "#15200f", muted: "#55604a", line: "#d6dccb", accent: "#2e6b2f", accent2: "#b03f17", mark: "#f2c230", bg: "#e1e6d8" }),
      pal("벽돌", { sheet: "#f8f0e8", card: "#fffaf5", ink: "#2a1a12", muted: "#6a5548", line: "#e6d4c4", accent: "#9a3412", accent2: "#1e3a8a", mark: "#f6c445", bg: "#ecdccd" }),
      pal("회색 미니멀", { sheet: "#eeeeec", card: "#f9f9f8", ink: "#1a1a1a", muted: "#555555", line: "#d4d4d0", accent: "#3a3a3a", accent2: "#c43a22", mark: "#e9b824", bg: "#dcdcd8" })
  ]);
  add({
    id: "fm-math-2", pack: "02", sub: "math",
    name: "기하 도형", desc: "귀퉁이의 원과 삼각형, 원색 그림자가 진 굵은 테두리 칸. 표지에는 원·삼각형·정사각형을 겹친 구도가 놓입니다. 도형·작도·대칭 수업에 맞습니다.",
    fonts: { display: "gasoekone", body: "suit" }, titleWeight: 400, radius: 0,
    vars: M2_PALS[0].vars, palettes: M2_PALS,
    css: [
      "@ .deco::before{content:'';position:absolute;right:-110px;top:-110px;width:220px;height:220px;border-radius:50%;background:var(--mark)}",
      "@ .deco::after{content:'';position:absolute;left:0;bottom:0;width:84px;height:84px;background:var(--accent2);clip-path:polygon(0 0,0 100%,100% 100%)}",
      "@ .eyebrow::before{content:'';width:34px;height:12px;background:var(--accent)}",
      /* 제목 자간: 가장 넓은 제목 글꼴(가스오그) + 앞 세모 때문에 긴 제목이 두 줄로 꺾여 역사 #39 자료 넣기 장면이 넘쳤다(2026-12-02) */
      "@ .slide .title{letter-spacing:-.03em}",
      "@ .slide .title::before{content:'';display:inline-block;width:.6em;height:.52em;margin-right:.26em;background:var(--accent2);" + TRI + "}",
      "@ ul.pts li::before{border-radius:50%;width:18px;height:18px;top:.48em}@ ul.pts li:nth-child(3n+2)::before{border-radius:0;background:var(--accent2)}@ ul.pts li:nth-child(3n)::before{border-radius:0;background:var(--ink);" + TRI + "}"
    ].concat(
      K.skin({ surface: "pop", band: "solid" }),
      [box() + "{border-radius:0 0 28px 0;box-shadow:6px 6px 0 var(--accent)}",
        box(":nth-child(3n+2)") + "{box-shadow:6px 6px 0 var(--accent2)}",
        "@ .slide .side.right{box-shadow:6px 6px 0 var(--accent2)}@ .opt,@ .ord{border:3px solid var(--ink);box-shadow:0 4px 0 var(--ink)}",
        corner("0")],
      scenes(M2_ROUND, M2_EDGES, { sec: ".3" }))
  });

  /* ===================== 수학 3: 공식 상자 =====================
     겉: 선 면(이중선 상자) · 모서리 2 · 무늬: 큰 ∑ 와 증명 끝 표시 ∎ · 틀: 가장자리 이중선 액자, 바탕: 옅은 점 모눈 */
  var M3_SIGMA = "<text x='70' y='590' font-family='Georgia,Times New Roman,serif' font-size='560'>∑</text>" +
    "<text x='390' y='770' font-family='Georgia,Times New Roman,serif' font-style='italic' font-size='300' opacity='.5'>∫</text>";
  var M3_QED = "<path d='M130 690h70v70h-70z'/>";
  var M3_BASE = { bg: "#e9e6dc", sheet: "#fdfcf7", ink: "#1d1b16", muted: "#5d5a50", line: "#ddd8c8", card: "#ffffff",
    accent: "#0e5a8a", "accent-ink": "#ffffff", accent2: "#b5452b", mark: "#ffe58a" };
  var M3_PALS = toned(M3_BASE, [
      pal("공책 남색"),
      pal("적갈", { sheet: "#fbf7f2", card: "#ffffff", ink: "#2a1d16", muted: "#66574b", line: "#e6d9cb", accent: "#8b3a1e", "accent-ink": "#ffffff", accent2: "#1f5f7a", mark: "#fde68a", bg: "#ede3d8" }),
      pal("보라 증명", { sheet: "#fbf9fd", card: "#ffffff", ink: "#1f1830", muted: "#5d5670", line: "#e1dbec", accent: "#5b2a9e", "accent-ink": "#ffffff", accent2: "#b02d63", mark: "#fde68a", bg: "#e8e3ef" }),
      pal("숲", { sheet: "#f8faf5", card: "#ffffff", ink: "#16210f", muted: "#55614a", line: "#d9e0cf", accent: "#2f6b2a", "accent-ink": "#ffffff", accent2: "#a3471a", mark: "#fbe38a", bg: "#e3e8db" }),
      pal("칠판 남", { sheet: "#18213a", card: "#1f2a47", ink: "#f1efe6", muted: "#b0b6c8", line: "#3a4566", accent: "#ffd166", "accent-ink": "#2a1d00", accent2: "#7fd1ff", mark: "rgba(255,209,102,.32)", bg: "#0f1527" }),
      pal("먹색", { sheet: "#f7f7f5", card: "#ffffff", ink: "#0f0f0f", muted: "#555555", line: "#dadad6", accent: "#222222", "accent-ink": "#ffffff", accent2: "#b8352a", mark: "#fde047", bg: "#e4e4e0" }),
      pal("하늘", { sheet: "#f5f9fd", card: "#ffffff", ink: "#0f1f33", muted: "#4c5d72", line: "#d4e0ec", accent: "#1565c0", "accent-ink": "#ffffff", accent2: "#b93c0a", mark: "#fde68a", bg: "#dfe8f1" }),
      pal("초콜릿", { sheet: "#241a16", card: "#2e221d", ink: "#f5ece3", muted: "#c2b2a4", line: "#4a3a32", accent: "#f0a868", "accent-ink": "#2b1405", accent2: "#9ad1c4", mark: "rgba(240,168,104,.32)", bg: "#160f0c" }),
      pal("청록", { sheet: "#f4fbfa", card: "#ffffff", ink: "#0c2624", muted: "#4a6462", line: "#cfe3e1", accent: "#0f766e", "accent-ink": "#ffffff", accent2: "#b91c1c", mark: "#fde68a", bg: "#ddebe9" }),
      pal("장미", { sheet: "#fdf7f8", card: "#ffffff", ink: "#2b1419", muted: "#6d5157", line: "#efd9de", accent: "#9f1239", "accent-ink": "#ffffff", accent2: "#1e3a8a", mark: "#fde68a", bg: "#f1e1e5" })
  ]);
  add({
    id: "fm-math-3", pack: "02", sub: "math",
    name: "공식 상자", desc: "옅은 점 모눈 위 이중선 액자와 이중선 상자, 등호 글머리. 표지에는 큰 ∑ 와 증명 끝 표시 ∎ 가 놓입니다. 공식·증명·정의 수업에 맞습니다.",
    fonts: { display: "hahmlet", body: "noto" }, titleWeight: 700, radius: 2,
    vars: M3_PALS[0].vars, palettes: M3_PALS,
    css: [
      "@ .deco::before{content:'';position:absolute;inset:12px;border:5px double var(--ink);opacity:.4}",
      "@ .deco::after{content:'';position:absolute;inset:0;background-image:radial-gradient(circle,var(--line) 0 1.8px,transparent 2.4px);background-size:30px 30px;background-position:15px 15px}",
      "@ .title::after{content:'';display:block;width:160px;height:8px;margin-top:14px;border-top:3px solid var(--ink);border-bottom:1px solid var(--ink)}",
      "@ ul.pts li::before{width:18px;height:11px;border-radius:0;top:.6em;background:linear-gradient(var(--accent) 0 3px,transparent 3px 8px,var(--accent) 8px 11px)}",
      "@ .side.right ul.pts li::before{background:linear-gradient(var(--accent2) 0 3px,transparent 3px 8px,var(--accent2) 8px 11px)}"
    ].concat(
      K.skin({ surface: "outline", band: "solid" }),
      /* 이중선: 테두리(2)는 도우미 그대로 두고 안쪽 가는 선을 외곽선으로 그어 높이를 늘리지 않는다(빽빽한 세로 흐름에서 넘침 방지) */
      [box() + "{outline:1px solid var(--ink);outline-offset:-6px}",
        "@ .slide .side{border-top:8px solid var(--accent)}@ .slide .side.right{border-top-color:var(--accent2)}",
        corner("2px")],
      scenes(M3_SIGMA, M3_QED, { sec: ".3" }))
  });

  /* ===================== 과학 1: 주기율표 =====================
     겉: 선 면(굵은 강조색 테두리의 원소 칸) · 모서리 4 · 무늬: 주기율표와 원소 칸 하나 · 틀: 위 가장자리의 원소 칸 한 줄 */
  /* 주기율표 모양(18족 × 7주기 + 아래 두 줄): 한 칸 cell, 틈 gap, 왼쪽 위 (ox, oy) */
  function ptable(cell, gap, ox, oy) {
    var st = cell + gap, b = "", r, c;
    function put(cc, rr) { b += "<rect x='" + (ox + cc * st) + "' y='" + (oy + rr * st) + "' width='" + cell + "' height='" + cell + "' rx='3'/>"; }
    put(0, 0); put(17, 0);
    for (r = 1; r <= 2; r++) { put(0, r); put(1, r); for (c = 12; c < 18; c++) put(c, r); }
    for (r = 3; r <= 6; r++) for (c = 0; c < 18; c++) put(c, r);
    for (r = 8; r <= 9; r++) for (c = 3; c < 17; c++) put(c, r);
    return b;
  }
  var S1_TABLE = "<g opacity='.6'>" + ptable(27, 5, 34, 330) + "</g>";
  var S1_CELL = "<rect x='40' y='130' width='150' height='150' rx='8' fill='none' stroke='#000' stroke-width='10'/><rect x='60' y='150' width='30' height='30' rx='4'/><path d='M62 222h106v14H62zM62 248h70v10H62z'/>";
  var S1_ROW = "repeating-linear-gradient(90deg,rgba(0,0,0,1) 0 26px,transparent 26px 30px)";
  var S1_BASE = { bg: "#e3e8e4", sheet: "#f7f8f6", ink: "#17201d", muted: "#55615c", line: "#d6ddd9", card: "#ffffff",
    accent: "#0d7a5f", "accent-ink": "#ffffff", accent2: "#c2410c", mark: "#ffd96b" };
  var S1_PALS = toned(S1_BASE, [
      pal("원소 초록"),
      pal("알칼리 주황", { sheet: "#fdf8f3", card: "#ffffff", ink: "#2a1a10", muted: "#6a5547", line: "#ecdccd", accent: "#c2410c", "accent-ink": "#ffffff", accent2: "#1d4ed8", mark: "#fde68a", bg: "#efe3d6" }),
      pal("비활성 보라", { sheet: "#faf8fd", card: "#ffffff", ink: "#1e1630", muted: "#5d5470", line: "#e2dbee", accent: "#6d28d9", "accent-ink": "#ffffff", accent2: "#0f766e", mark: "#fde68a", bg: "#e8e3f1" }),
      pal("할로젠 파랑", { sheet: "#f5f9fd", card: "#ffffff", ink: "#0f1d33", muted: "#4b5b72", line: "#d3dfec", accent: "#1d4ed8", "accent-ink": "#ffffff", accent2: "#be123c", mark: "#fde68a", bg: "#dfe7f1" }),
      pal("전이 금속", { sheet: "#f4f5f7", card: "#ffffff", ink: "#15181d", muted: "#545a64", line: "#d6d9de", accent: "#374151", "accent-ink": "#ffffff", accent2: "#a84b06", mark: "#fcd34d", bg: "#e1e3e7" }),
      pal("란탄 분홍", { sheet: "#fdf7fa", card: "#ffffff", ink: "#2a1220", muted: "#6c5060", line: "#efd8e3", accent: "#be185d", "accent-ink": "#ffffff", accent2: "#4338ca", mark: "#fde68a", bg: "#f2e2ea" }),
      pal("밤 실험실", { sheet: "#0f1a1c", card: "#16252a", ink: "#e8f4f2", muted: "#9fb8b4", line: "#284045", accent: "#4fd1b5", "accent-ink": "#04231d", accent2: "#ffb057", mark: "rgba(79,209,181,.32)", bg: "#091113" }),
      pal("수소 하늘", { sheet: "#f3fafd", card: "#ffffff", ink: "#0b2230", muted: "#47606e", line: "#cfe4ee", accent: "#0369a1", "accent-ink": "#ffffff", accent2: "#b93c0b", mark: "#fde68a", bg: "#dcebf2" }),
      pal("황 노랑", { sheet: "#fdfbef", card: "#ffffff", ink: "#26220c", muted: "#625c3d", line: "#e9e3c1", accent: "#766500", "accent-ink": "#ffffff", accent2: "#b91c1c", mark: "#fde047", bg: "#efebd2" }),
      pal("탄소 먹", { sheet: "#17171a", card: "#212126", ink: "#f2f2f2", muted: "#b0b0b8", line: "#3a3a42", accent: "#ececec", "accent-ink": "#17171a", accent2: "#ff7a59", mark: "rgba(255,255,255,.22)", bg: "#0d0d0f" })
  ]);
  add({
    id: "fm-sci-1", pack: "02", sub: "sci",
    name: "주기율표", desc: "위 가장자리의 원소 칸 한 줄과 굵은 테두리의 원소 칸 카드. 표지에는 주기율표와 원소 칸 하나가 놓입니다. 물질·원소·화학 수업에 맞습니다.",
    /* 제목 글꼴: 고딕 A1 굵은꼴은 폭이 넓어 긴 제목이 두 줄로 꺾이고 글 많은 장면(실험 · 흐름 · 자료 넣기)이 최소 배율에서도 넘쳤다
       (2026-12-02 최종 검사 오류 7, 유리 카드와 같은 원인) → 같은 굵기의 좁은 프리텐다드로. 본문 고딕 A1 은 그대로 */
    fonts: { display: "pretendard", body: "gothica1" }, titleWeight: 800, radius: 4,
    vars: S1_PALS[0].vars, palettes: S1_PALS,
    css: [
      "@ .deco::before{content:'';position:absolute;left:100px;top:26px;width:538px;height:22px;background:linear-gradient(90deg,var(--accent) 0 60px,var(--line) 60px 360px,var(--accent2) 360px);" + mask(S1_ROW) + "}",
      "@ .title::after{content:'';display:block;width:204px;height:14px;margin-top:12px;background:repeating-linear-gradient(90deg,var(--accent) 0 14px,transparent 14px 19px)}",
      "@ ul.pts li::before{width:18px;height:18px;border-radius:2px;background:transparent;border:4px solid var(--accent);top:.48em}@ .side.right ul.pts li::before{background:transparent;border-color:var(--accent2)}"
    ].concat(
      K.skin({ surface: "outline", band: "solid" }),
      [box() + "{border:3px solid var(--accent)}",
        "@ .slide .side.right{border-color:var(--accent2)}",
        corner("4px")],
      scenes(S1_TABLE, S1_CELL, { sec: ".4" }))
  });

  /* ===================== 과학 2: 현미경 시야 =====================
     겉: 올린 면(어두운 바탕 위 둥근 표본판) · 모서리 28 · 무늬: 둥근 시야 속 세포와 십자 눈금 · 틀: 오른쪽 가장자리 눈금자, 바탕: 큰 시야 테두리의 가는 호 */
  var S2_CROSS = svg(40, 40, "<g fill='none' stroke='#000' stroke-width='4'><circle cx='20' cy='20' r='14'/><path d='M20 0V12M20 28V40M0 20H12M28 20H40'/></g><circle cx='20' cy='20' r='3'/>");
  var S2_RULER = (function () {
    var t = "", y;
    for (y = 2; y <= 498; y += 10) t += "M" + ((y - 2) % 50 ? 12 : 2) + " " + y + "H22";
    return svg(24, 500, "<path d='M22 0V500" + t + "' stroke='#000' stroke-width='2' fill='none'/>");
  })();
  var S2_FIELD = (function () {
    var t = "", x;
    for (x = 80; x <= 560; x += 24) t += "M" + x + " " + ((x - 80) % 120 ? 442 : 432) + "V" + ((x - 80) % 120 ? 458 : 468);
    return "<circle cx='320' cy='450' r='270' opacity='.12'/>" + ring(320, 450, 270, 10) + line("M320 200V700M70 450H570", 2) + line(t, 2) +
      ring(250, 372, 70, 6) + ring(404, 524, 92, 6) + ring(226, 584, 48, 6) + ring(436, 316, 40, 6);
  })();
  var S2_NUCLEI = dot(250, 372, 13) + dot(404, 524, 16) + dot(226, 584, 9) + dot(436, 316, 8);
  var S2_BASE = { bg: "#05090b", sheet: "#0b1215", ink: "#e9f3f1", muted: "#9db3ae", line: "#24363a", card: "#111c20",
    accent: "#5ee0c0", "accent-ink": "#04231c", accent2: "#ffb35c", mark: "rgba(94,224,192,.32)" };
  var S2_PALS = toned(S2_BASE, [
      pal("형광 청록"),
      pal("염색 보라", { bg: "#0a0710", sheet: "#120d1a", card: "#1a1424", ink: "#f1ecf8", muted: "#b3a8c4", line: "#352b45", accent: "#c39bff", "accent-ink": "#1d0b38", accent2: "#ff8fb1", mark: "rgba(195,155,255,.32)" }),
      pal("명시야 호박", { bg: "#0c0905", sheet: "#15110a", card: "#1e1910", ink: "#f6efe2", muted: "#c2b49a", line: "#3b3222", accent: "#ffc861", "accent-ink": "#2a1a00", accent2: "#7fd6ff", mark: "rgba(255,200,97,.3)" }),
      pal("형광 초록", { bg: "#040a06", sheet: "#08130b", card: "#0e1d12", ink: "#e6f6e8", muted: "#9cbfa2", line: "#1f3a26", accent: "#7dff8a", "accent-ink": "#032209", accent2: "#ffd75e", mark: "rgba(125,255,138,.28)" }),
      pal("심해 파랑", { bg: "#040a14", sheet: "#08111f", card: "#0e1a2e", ink: "#e7effb", muted: "#9fb0cb", line: "#22324d", accent: "#6cb8ff", "accent-ink": "#031a33", accent2: "#ff9e6c", mark: "rgba(108,184,255,.32)" }),
      pal("적색 형광", { bg: "#0c0506", sheet: "#160a0c", card: "#201114", ink: "#f8e9eb", muted: "#c7a4a9", line: "#402328", accent: "#ff7b8a", "accent-ink": "#33050c", accent2: "#ffd27a", mark: "rgba(255,123,138,.3)" }),
      pal("무채 흑백", { bg: "#060606", sheet: "#111111", card: "#1a1a1a", ink: "#f0f0f0", muted: "#a8a8a8", line: "#333333", accent: "#e6e6e6", "accent-ink": "#111111", accent2: "#ffb35c", mark: "rgba(255,255,255,.22)" }),
      pal("청록 남", { bg: "#050d13", sheet: "#0a1620", card: "#10202d", ink: "#e6f2f7", muted: "#9bb4c2", line: "#20384a", accent: "#4fd6e8", "accent-ink": "#02232a", accent2: "#ffa8d1", mark: "rgba(79,214,232,.3)" }),
      pal("올리브 밤", { bg: "#0a0b05", sheet: "#12140a", card: "#1b1e10", ink: "#f0f2e2", muted: "#b2b79a", line: "#34381f", accent: "#d4e86a", "accent-ink": "#222a00", accent2: "#ff9f7a", mark: "rgba(212,232,106,.3)" }),
      pal("자홍", { bg: "#0c060c", sheet: "#150b16", card: "#1f1220", ink: "#f7e9f6", muted: "#c6a7c3", line: "#3e2540", accent: "#ff7ee6", "accent-ink": "#33062c", accent2: "#8fe3ff", mark: "rgba(255,126,230,.3)" })
  ]);
  add({
    id: "fm-sci-2", pack: "02", sub: "sci",
    name: "현미경 시야", desc: "어두운 바탕에 큰 시야 테두리와 눈금자, 둥근 표본판 카드. 표지에는 둥근 시야 속 세포와 십자 눈금이 놓입니다. 세포·생물·관찰 수업에 맞습니다.",
    fonts: { display: "plex", body: "pretendard" }, titleWeight: 700, radius: 28,
    vars: S2_PALS[0].vars, palettes: S2_PALS,
    css: [
      "@ .deco::before{content:'';position:absolute;right:-430px;top:-400px;width:1100px;height:1100px;border-radius:50%;border:2px solid var(--line)}",
      "@ .deco::after{content:'';position:absolute;right:34px;top:200px;width:24px;height:500px;background:var(--accent);opacity:.55;" + mask(S2_RULER) + "}",
      "@ .eyebrow::before{content:'';flex:none;width:12px;height:12px;border-radius:50%;border:3px solid var(--accent);box-shadow:0 0 0 5px var(--accent-soft)}",
      "@ .slide .title::before{content:'';display:inline-block;width:.6em;height:.6em;margin-right:.28em;vertical-align:-.02em;background:var(--accent);" + mask(S2_CROSS) + "}",
      "@ ul.pts li::before{width:20px;height:20px;border-radius:50%;background:radial-gradient(circle,var(--accent) 0 3px,transparent 4px);border:2px solid var(--accent);top:.45em}",
      "@ .side.right ul.pts li::before{background:radial-gradient(circle,var(--accent2) 0 3px,transparent 4px);border-color:var(--accent2)}"
    ].concat(
      K.skin({ surface: "raised", band: "solid" }),
      [box() + "{border:1px solid color-mix(in srgb,var(--accent) 34%,var(--line))}",
        "@ .key:not(.key-line){border-radius:999px}@ .opt,@ .ord{border-radius:999px}"],
      scenes(S2_FIELD, S2_NUCLEI, { sec: ".5" }))
  });

  /* ===================== 과학 3: 관찰 기록지 =====================
     겉: 선 면(위에 굵은 색 띠가 있는 표본 이름표) · 모서리 4 · 무늬: 표본 꼬리표와 둥근 도장 · 틀: 왼쪽 가장자리의 철 구멍과 붉은 여백선, 바탕: 옅은 줄 */
  function hole(y) { return "radial-gradient(circle at 34px " + y + "px,var(--bg) 0 13px,rgba(0,0,0,.16) 13px 15px,transparent 15.5px)"; }
  var S3_TAG = "<path d='M170 240H570V560H170L80 400Z' opacity='.16'/>" + line("M170 240H570V560H170L80 400Z", 10) + ring(160, 400, 18, 8) +
    line("M240 330H500M240 400H500M240 470H410", 8);
  var S3_SEAL = ring(430, 700, 120, 12) + ring(430, 700, 96, 4) +
    "<path transform='translate(430 700)' d='M0-58L14-18L56-18L22 8L34 48L0 24L-34 48L-22 8L-56-18L-14-18Z'/>";
  var S3_BASE = { bg: "#e4dccd", sheet: "#f5efe3", ink: "#2a2219", muted: "#64584a", line: "#d8cdb8", card: "#fffcf5",
    accent: "#3d6b35", "accent-ink": "#ffffff", accent2: "#a8431f", mark: "#f6d77a" };
  var S3_PALS = toned(S3_BASE, [
      pal("크라프트 초록"),
      pal("표본 갈색", { bg: "#e2d6c4", sheet: "#f4ede2", card: "#fffaf2", ink: "#2b2018", muted: "#665547", line: "#dccdb9", accent: "#7a4a22", "accent-ink": "#ffffff", accent2: "#2f5d7a", mark: "#f5d27a" }),
      pal("식물 연두", { bg: "#dfe4cf", sheet: "#f3f5ea", card: "#fcfdf6", ink: "#1f2614", muted: "#59624a", line: "#d5dbc2", accent: "#4b6b1d", "accent-ink": "#ffffff", accent2: "#ac3f19", mark: "#f1dc6e" }),
      pal("바다 기록", { bg: "#d6e2e3", sheet: "#edf3f3", card: "#fbfefe", ink: "#10262a", muted: "#4b6366", line: "#cbdcdd", accent: "#1b6470", "accent-ink": "#ffffff", accent2: "#ab4226", mark: "#f6d77a" }),
      pal("곤충 주황", { bg: "#e8d8c2", sheet: "#f8efe3", card: "#fffaf3", ink: "#2b1d10", muted: "#6a5644", line: "#e5d2bc", accent: "#9c4709", "accent-ink": "#ffffff", accent2: "#2f5f3a", mark: "#f8d36d" }),
      pal("광물 회청", { bg: "#d8dde3", sheet: "#eef0f2", card: "#fbfcfd", ink: "#161c24", muted: "#535c68", line: "#d0d5dc", accent: "#3b5170", "accent-ink": "#ffffff", accent2: "#a3401c", mark: "#f4d97a" }),
      pal("꽃잎 분홍", { bg: "#eadadd", sheet: "#f8eef0", card: "#fffafb", ink: "#2a171b", muted: "#6a5157", line: "#e8d3d8", accent: "#9b2c4d", "accent-ink": "#ffffff", accent2: "#2f6b4f", mark: "#f7d98a" }),
      pal("흙빛", { bg: "#ddd0bd", sheet: "#efe6da", card: "#faf5ee", ink: "#2a2017", muted: "#62554a", line: "#d9c9b5", accent: "#6b4b2a", "accent-ink": "#ffffff", accent2: "#3d6b35", mark: "#efd27a" }),
      pal("밤 기록", { bg: "#131110", sheet: "#1e1b16", card: "#28241e", ink: "#f1eadf", muted: "#bdb2a2", line: "#403a31", accent: "#9fd38a", "accent-ink": "#10240a", accent2: "#f0a070", mark: "rgba(159,211,138,.3)" }),
      pal("하늘 공책", { bg: "#dbe3ef", sheet: "#f1f5fb", card: "#fcfdff", ink: "#142033", muted: "#4f5d72", line: "#d3ddea", accent: "#2b5aa8", "accent-ink": "#ffffff", accent2: "#ab4126", mark: "#f6dd7a" })
  ]);
  add({
    id: "fm-sci-3", pack: "02", sub: "sci",
    name: "관찰 기록지", desc: "옅은 줄 공책에 철 구멍과 붉은 여백선, 꼬리표 머리글, 위에 색 띠가 있는 표본 이름표 카드. 표지에는 표본 꼬리표와 둥근 도장이 놓입니다. 관찰·실험 기록 수업에 맞습니다.",
    fonts: { display: "gowunbatang", body: "noto" }, titleWeight: 700, radius: 4,
    vars: S3_PALS[0].vars, palettes: S3_PALS,
    css: [
      "@ .deco::before{content:'';position:absolute;inset:0;opacity:.08;background:repeating-linear-gradient(180deg,transparent 0 46px,var(--ink) 46px 48px) 0 130px/100% calc(100% - 130px) no-repeat}",
      "@ .deco::after{content:'';position:absolute;left:0;top:0;bottom:0;width:72px;background:" + hole(210) + "," + hole(450) + "," + hole(690) + ",linear-gradient(var(--accent2),var(--accent2)) 68px 0/2px 100% no-repeat}",
      "@ .eyebrow .eb{display:inline-block;background:radial-gradient(circle at 17px 50%,var(--sheet) 0 5px,transparent 6px),var(--accent);color:var(--accent-ink);padding:3px 22px 3px 36px;clip-path:polygon(14px 0,100% 0,100% 100%,14px 100%,0 50%)}",
      "@ .title::after{content:'';display:block;height:3px;margin-top:12px;background:var(--ink)}",
      "@ ul.pts li::before{width:22px;height:22px;border-radius:3px;background:var(--card);border:3px solid var(--accent);top:.38em;left:0}@ .side.right ul.pts li::before{background:var(--card);border-color:var(--accent2)}"
    ].concat(
      K.skin({ surface: "outline", band: "solid" }),
      /* 위 색 띠: 테두리를 굵히면 빽빽한 세로 흐름이 넘치므로 안쪽 그림자로 그린다. 윗선이 이미 있는 비교 칸 · 가로 흐름에는 겹치지 않는다 */
      [box() + "{box-shadow:inset 0 8px 0 var(--accent)}",
        box(":nth-child(3n+2)") + "{box-shadow:inset 0 8px 0 var(--accent2)}",
        "@ .slide .side,@ .slide.v-flow-h .flow li{box-shadow:none}",
        corner("3px")],
      scenes(S3_TAG, S3_SEAL))
  });

  /* ===================== 정보 1: 코드 편집기 =====================
     겉: 올린 면(위에 탭 선이 있는 창) · 모서리 4 · 무늬: 들여쓴 코드 줄 · 틀: 위 가장자리의 창 제목줄과 왼쪽 가장자리의 줄 번호
     (줄 번호 칸과 상태 막대 때문에 본문 여백을 따로 잡던 것을 없앴다. 줄 번호는 여백 100 안쪽 폭 64 로 줄이고 상태 막대는 뺐다) */
  var I1_NUMS = (function () {
    var b = "", i;
    for (i = 1; i <= 18; i++) b += "<text x='50' y='" + (22 + (i - 1) * 44) + "'>" + i + "</text>";
    return svg(64, 800, "<g font-family='Consolas,monospace' font-size='20' text-anchor='end'>" + b + "</g>");
  })();
  /* 코드 줄: [들여쓰기 단, 길이]. hot 에 든 줄 번호는 곁들인 조각(보조색)으로 그린다 */
  var I1_ROWS = [[0, 220], [1, 300], [1, 180], [2, 260], [2, 340], [2, 150], [1, 90], [0, 60], [0, 260], [1, 330], [2, 210], [2, 280], [1, 120], [0, 60]];
  function codeLines(hot) {
    var b = "";
    I1_ROWS.forEach(function (r, i) {
      if ((hot.indexOf(i) >= 0) !== hot.on) return;
      b += "<rect x='" + (90 + r[0] * 52) + "' y='" + (176 + i * 40) + "' width='" + r[1] + "' height='18' rx='9'/>";
    });
    return b;
  }
  var I1_HOT = [1, 4, 9]; I1_HOT.on = true;
  var I1_REST = [1, 4, 9]; I1_REST.on = false;
  var I1_CODE = "<g opacity='.75'>" + codeLines(I1_REST) + "</g>";
  var I1_MARK = codeLines(I1_HOT);
  var I1_BAR = "radial-gradient(circle at 30px 27px,var(--accent2) 0 7px,transparent 8px),radial-gradient(circle at 54px 27px,var(--muted) 0 7px,transparent 8px),radial-gradient(circle at 78px 27px,var(--accent) 0 7px,transparent 8px)," +
    "linear-gradient(var(--accent),var(--accent)) 110px 10px/300px 3px no-repeat,linear-gradient(var(--sheet),var(--sheet)) 110px 10px/300px 44px no-repeat,linear-gradient(rgba(0,0,0,.2),rgba(0,0,0,.2))";
  var I1_BASE = { bg: "#0f1117", sheet: "#1b1e27", ink: "#e6e9f0", muted: "#9aa3b5", line: "#343a48", card: "#232733",
    accent: "#6cb6ff", "accent-ink": "#0b1a2c", accent2: "#f2a65a", mark: "rgba(108,182,255,.32)" };
  var I1_PALS = toned(I1_BASE, [
      pal("다크 기본"),
      pal("모노카이", { bg: "#1b1c17", sheet: "#272822", card: "#2f302a", ink: "#f8f8f2", muted: "#a9aa9c", line: "#45463d", accent: "#a6e22e", "accent-ink": "#1d2b00", accent2: "#fd971f", mark: "rgba(166,226,46,.28)" }),
      pal("솔라 밝음", { bg: "#eee8d5", sheet: "#fdf6e3", card: "#f5efdc", ink: "#24323a", muted: "#566a71", line: "#e0d8c0", accent: "#1e64a0", "accent-ink": "#ffffff", accent2: "#ad4510", mark: "#ffe08a" }),
      pal("드라큘라", { bg: "#1d1e26", sheet: "#282a36", card: "#313342", ink: "#f8f8f2", muted: "#b0b4cc", line: "#44475a", accent: "#bd93f9", "accent-ink": "#1e1033", accent2: "#ff79c6", mark: "rgba(189,147,249,.3)" }),
      pal("깃 밝음", { bg: "#eef1f4", sheet: "#ffffff", card: "#f6f8fa", ink: "#1f2328", muted: "#59636e", line: "#d8dee4", accent: "#0969da", "accent-ink": "#ffffff", accent2: "#bc4c00", mark: "#fff1a8" }),
      pal("노드 초록", { bg: "#08140f", sheet: "#0d1f17", card: "#132a1f", ink: "#e4f5ec", muted: "#98bfa9", line: "#24402f", accent: "#5fdd9d", "accent-ink": "#03241a", accent2: "#ffd166", mark: "rgba(95,221,157,.28)" }),
      pal("종이 밝음", { bg: "#e7e3da", sheet: "#f7f5f0", card: "#efece4", ink: "#2a2723", muted: "#5d5850", line: "#ddd8cc", accent: "#6f36b5", "accent-ink": "#ffffff", accent2: "#ad3434", mark: "#ffe38a" }),
      pal("심야 파랑", { bg: "#0a1220", sheet: "#0f1a2b", card: "#15233a", ink: "#e6edf7", muted: "#9aabc4", line: "#263752", accent: "#7cc4ff", "accent-ink": "#04203a", accent2: "#ffab70", mark: "rgba(124,196,255,.3)" }),
      pal("호박 밝음", { bg: "#f1e8d6", sheet: "#fffaf0", card: "#fbf1df", ink: "#2d2213", muted: "#65563d", line: "#eadcc2", accent: "#a34b06", "accent-ink": "#ffffff", accent2: "#1d4ed8", mark: "#fde68a" }),
      pal("고대비", { bg: "#000000", sheet: "#000000", card: "#111111", ink: "#ffffff", muted: "#c8c8c8", line: "#3a3a3a", accent: "#ffd400", "accent-ink": "#000000", accent2: "#7ee0ff", mark: "rgba(255,212,0,.35)" })
  ]);
  add({
    id: "fm-info-1", pack: "02", sub: "info",
    name: "코드 편집기", desc: "창 제목줄과 파일 탭, 왼쪽 가장자리의 줄 번호, # 머리가 붙은 제목, 위에 탭 선이 있는 창 카드. 표지에는 들여쓴 코드 줄이 놓입니다. 프로그래밍·알고리즘 수업에 맞습니다.",
    fonts: { display: "suit", body: "plex" }, titleWeight: 800, radius: 4,
    vars: I1_PALS[0].vars, palettes: I1_PALS,
    css: [
      "@ .deco::before{content:'수업 노트.md';position:absolute;left:0;right:0;top:0;height:54px;padding:13px 0 0 136px;box-sizing:border-box;font:600 18px/28px var(--f-body);color:var(--muted);background:" + I1_BAR + "}",
      "@ .deco::after{content:'';position:absolute;left:0;top:78px;width:64px;height:800px;background:var(--muted);opacity:.6;" + mask(I1_NUMS, "0 0/64px 800px") + "}",
      "@ .ch-tab{top:15px;right:26px}",
      "@ .eyebrow::before{content:'//';font-family:" + MONO + ";color:var(--muted);font-weight:700}",
      "@ .slide .title::before{content:'# ';font-family:" + MONO + ";font-weight:700;color:var(--accent2)}",
      "@ .title::after{content:'';display:block;width:56px;height:6px;margin-top:14px;background:var(--accent)}",
      "@ ul.pts:not(.goals) li::before{content:'›';width:auto;height:auto;top:0;left:6px;border-radius:0;background:none;color:var(--accent);font:700 1em/1.45 " + MONO + "}@ .side.right ul.pts li::before{background:none;color:var(--accent2)}"
    ].concat(
      K.skin({ surface: "raised", band: "solid" }),
      [box() + "{border-top:3px solid var(--accent)}",
        "@ .slide .side{border-top:8px solid var(--accent)}@ .slide .side.right{border-top-color:var(--accent2)}",
        corner("4px")],
      scenes(I1_CODE, I1_MARK, { sec: ".4" }))
  });

  /* ===================== 정보 2: 터미널 (목록에서는 코드 편집기로 합쳤지만 이미 만든 덱이 쓴다) =====================
     겉: 괘선 면(위 점선) · 모서리 0 · 무늬: 큰 입력 표시 >_ 와 진행 칸 · 틀: 둥근 화면 테두리, 바탕: 옅은 주사선 */
  var I2_PROMPT = line("M130 300L330 440L130 580", 48, "square") + "<path d='M370 556h190v48H370z'/>";
  var I2_BLOCKS = (function () { var b = "", i; for (i = 0; i < 7; i++) b += "<rect x='" + (110 + i * 58) + "' y='700' width='44' height='44'/>"; return b; })();
  var I2_BASE = { bg: "#000000", sheet: "#0a0f0a", ink: "#d8f5d0", muted: "#8fb889", line: "rgba(140,220,130,.25)", card: "#101810",
    accent: "#6ef07a", "accent-ink": "#021a05", accent2: "#f5d76e", mark: "rgba(110,240,122,.30)" };
  var I2_PALS = toned(I2_BASE, [
      pal("녹색 인광"),
      pal("호박 인광", { sheet: "#0f0a02", card: "#1a1305", ink: "#ffe2b0", muted: "#c9a46a", line: "rgba(255,176,0,.25)", accent: "#ffb000", "accent-ink": "#241700", accent2: "#ff8a5c", mark: "rgba(255,176,0,.3)" }),
      pal("흰 인광", { sheet: "#0c0c0c", card: "#161616", ink: "#ececec", muted: "#a6a6a6", line: "rgba(255,255,255,.2)", accent: "#f2f2f2", "accent-ink": "#0c0c0c", accent2: "#7fdcff", mark: "rgba(255,255,255,.22)" }),
      pal("청록 콘솔", { sheet: "#04141a", card: "#0a2028", ink: "#d4f4fa", muted: "#8fbac4", line: "rgba(78,230,255,.25)", accent: "#4ee6ff", "accent-ink": "#002630", accent2: "#ffd36b", mark: "rgba(78,230,255,.28)" }),
      pal("파워셸 파랑", { bg: "#001634", sheet: "#012456", card: "#0a2f66", ink: "#eef4ff", muted: "#a9bde0", line: "rgba(170,200,255,.3)", accent: "#ffd866", "accent-ink": "#2a1f00", accent2: "#7cffb2", mark: "rgba(255,216,102,.3)" }),
      pal("보라 셸", { sheet: "#140d22", card: "#1d1430", ink: "#eee6ff", muted: "#b1a3cf", line: "rgba(199,146,255,.25)", accent: "#c792ff", "accent-ink": "#1e0b3a", accent2: "#7cf0c6", mark: "rgba(199,146,255,.3)" }),
      pal("적색 경보", { sheet: "#140606", card: "#200c0c", ink: "#ffe6e1", muted: "#cfa49c", line: "rgba(255,107,87,.25)", accent: "#ff6b57", "accent-ink": "#2b0702", accent2: "#ffd166", mark: "rgba(255,107,87,.3)" }),
      pal("우분투", { bg: "#1a0012", sheet: "#2c001e", card: "#3a0a2b", ink: "#f7ecf3", muted: "#c9a9bd", line: "rgba(233,84,32,.3)", accent: "#f0662f", "accent-ink": "#1a0010", accent2: "#f6c344", mark: "rgba(233,84,32,.35)" }),
      pal("새벽 남", { sheet: "#0b1020", card: "#121a30", ink: "#e3e9ff", muted: "#9ca8cc", line: "rgba(138,168,255,.25)", accent: "#8aa8ff", "accent-ink": "#0a1330", accent2: "#ff9ec7", mark: "rgba(138,168,255,.3)" }),
      pal("올리브 콘솔", { sheet: "#101207", card: "#191c0c", ink: "#eef2d6", muted: "#aeb48c", line: "rgba(200,224,90,.25)", accent: "#c8e05a", "accent-ink": "#1d2500", accent2: "#ffa66b", mark: "rgba(200,224,90,.28)" })
  ]);
  add({
    id: "fm-info-2", pack: "02", sub: "info",
    name: "터미널", desc: "옅은 주사선이 비치는 검은 화면과 둥근 화면 테두리, > 머리가 붙은 제목, 점선 괘선 칸. 표지에는 큰 입력 표시 >_ 가 놓입니다. 명령어·데이터·네트워크 수업에 맞습니다.",
    fonts: { display: "plex", body: "plex" }, titleWeight: 700, radius: 0,
    vars: I2_PALS[0].vars, palettes: I2_PALS,
    css: [
      "@ .deco::before{content:'';position:absolute;inset:0;background:repeating-linear-gradient(180deg,rgba(255,255,255,.035) 0 2px,transparent 2px 5px)}",
      "@ .deco::after{content:'';position:absolute;inset:10px;border:2px solid var(--line);border-radius:14px}",
      "@ .eyebrow::before{content:'$';font-family:" + MONO + ";color:var(--accent2);font-weight:700}",
      "@ .slide .title::before{content:'> ';color:var(--accent)}",
      "@ .title::after{content:'';display:block;width:240px;height:6px;margin-top:14px;background:repeating-linear-gradient(90deg,var(--accent) 0 14px,transparent 14px 20px)}",
      "@ ul.pts:not(.goals) li::before{content:'*';width:auto;height:auto;top:0;left:4px;border-radius:0;background:none;color:var(--accent2);font:700 1em/1.45 " + MONO + "}@ .side.right ul.pts li::before{background:none}"
    ].concat(
      K.skin({ surface: "rule", band: "solid" }),
      [box() + "{border-top:3px dashed var(--accent)}",
        corner("0")],
      scenes(I2_PROMPT, I2_BLOCKS, { sec: ".5" }))
  });

  /* ===================== 정보 3: 픽셀 블록 =====================
     겉: 눌린 그림자(모서리가 계단처럼 빠진 픽셀 테두리) · 모서리 0 · 무늬: 8비트 외계인과 하트 · 틀: 귀퉁이의 작은 외계인과 계단 블록 */
  /* 픽셀 테두리: 네 방향 그림자로 모서리가 계단처럼 빠진 테두리를 만든다 */
  function px(c, w) { return "box-shadow:" + w + "px 0 0 0 " + c + ",-" + w + "px 0 0 0 " + c + ",0 " + w + "px 0 0 " + c + ",0 -" + w + "px 0 0 " + c; }
  var I3_ALIEN = ["..X.....X..", "...X...X...", "..XXXXXXX..", ".XX.XXX.XX.", "XXXXXXXXXXX", "X.XXXXXXX.X", "X.X.....X.X", "...XX.XX..."];
  var I3_HEART = [".XX.XX.", "XXXXXXX", "XXXXXXX", ".XXXXX.", "..XXX..", "...X..."];
  var I3_INV = pix(I3_ALIEN, 6);
  var I3_STAIRS = pix(["..X", ".XX", "XXX"], 28);
  var I3_BIG = pixels(I3_ALIEN, 44, 78, 220);
  var I3_HEARTS = pixels(I3_HEART.map(function (r) { return r + ".." + r + ".." + r; }), 16, 120, 660);
  var I3_BASE = { bg: "#dfe6ef", sheet: "#f4f7fb", ink: "#1a1d2b", muted: "#555b70", line: "#cfd6e2", card: "#ffffff",
    accent: "#5b3fd6", "accent-ink": "#ffffff", accent2: "#c9341f", mark: "#ffd84d" };
  var I3_PALS = toned(I3_BASE, [
      pal("게임기 보라"),
      pal("초록 화면", { bg: "#d9e6c8", sheet: "#eef5e4", card: "#fafdf5", ink: "#18240f", muted: "#52603f", line: "#cfdcbd", accent: "#2f7a1f", "accent-ink": "#ffffff", accent2: "#b0340e", mark: "#f4d03f" }),
      pal("분홍 사탕", { bg: "#f3dce6", sheet: "#fdf2f6", card: "#ffffff", ink: "#2a1420", muted: "#6b4e5d", line: "#f0d2df", accent: "#c2185b", "accent-ink": "#ffffff", accent2: "#1565c0", mark: "#ffd54f" }),
      pal("하늘 블록", { bg: "#d8e6f3", sheet: "#eef6fd", card: "#ffffff", ink: "#0f2236", muted: "#4b5f75", line: "#cfe0ef", accent: "#1e63b8", "accent-ink": "#ffffff", accent2: "#c43c12", mark: "#ffd740" }),
      pal("오렌지", { bg: "#f2e1cd", sheet: "#fff5ea", card: "#ffffff", ink: "#2b1a0b", muted: "#6b5440", line: "#f0dcc4", accent: "#b8440b", "accent-ink": "#ffffff", accent2: "#3b48b8", mark: "#ffd84d" }),
      pal("밤 오락실", { bg: "#0b0a1c", sheet: "#14122b", card: "#1f1c3d", ink: "#f1efff", muted: "#aaa6d1", line: "#34305e", accent: "#8f7cff", "accent-ink": "#120a3a", accent2: "#ff6b9a", mark: "#4b3fb5" }),
      pal("민트", { bg: "#d6efe6", sheet: "#eefaf6", card: "#ffffff", ink: "#0f2a22", muted: "#4a665c", line: "#cde7de", accent: "#0d7a5e", "accent-ink": "#ffffff", accent2: "#bd3f0c", mark: "#ffd84d" }),
      pal("회색 카트리지", { bg: "#d6d6dc", sheet: "#e9e9ec", card: "#f7f7f8", ink: "#1b1b22", muted: "#53535d", line: "#d0d0d6", accent: "#3d3d55", "accent-ink": "#ffffff", accent2: "#b8352a", mark: "#f6c945" }),
      pal("밤 녹색", { bg: "#08110a", sheet: "#0f1c12", card: "#17291b", ink: "#e8f7ea", muted: "#a0c2a6", line: "#284330", accent: "#6be37f", "accent-ink": "#062210", accent2: "#ffcf5a", mark: "#2f6b3a" }),
      pal("레몬", { bg: "#f3ecc4", sheet: "#fffbe6", card: "#ffffff", ink: "#2a2408", muted: "#5f5730", line: "#efe6b8", accent: "#6b4fd6", "accent-ink": "#ffffff", accent2: "#bd3f0c", mark: "#f5b700" })
  ]);
  add({
    id: "fm-info-3", pack: "02", sub: "info",
    name: "픽셀 블록", desc: "모서리가 계단처럼 빠진 픽셀 테두리 칸, 귀퉁이의 작은 외계인과 계단 블록. 표지에는 8비트 외계인과 하트가 놓입니다. 코딩 입문·게임·디지털 수업에 맞습니다.",
    fonts: { display: "gugi", body: "pretendard" }, titleWeight: 400, radius: 0,
    vars: I3_PALS[0].vars, palettes: I3_PALS,
    css: [
      "@ .deco::before{content:'';position:absolute;right:26px;top:22px;width:66px;height:48px;background:var(--accent2);" + mask(I3_INV) + "}",
      "@ .deco::after{content:'';position:absolute;right:0;bottom:0;width:84px;height:84px;background:var(--accent);" + mask(I3_STAIRS) + "}",
      "@ .eyebrow .eb{display:inline-block;margin-left:4px;padding:2px 14px;background:var(--accent);color:var(--accent-ink);" + px("var(--accent)", 4) + "}",
      "@ .title::after{content:'';display:block;width:150px;height:10px;margin-top:14px;background:repeating-linear-gradient(90deg,var(--accent) 0 10px,transparent 10px 14px)}",
      "@ ul.pts li::before{border-radius:0;width:14px;height:14px;top:.55em;box-shadow:4px 4px 0 var(--mark)}"
    ].concat(
      K.skin({ surface: "pop", band: "solid" }),
      [box() + "{border:0;border-top:10px solid var(--accent);border-radius:0;" + px("var(--ink)", 5) + "}",
        box(":nth-child(3n+2)") + "{border-top-color:var(--accent2)}",
        "@ .slide .side,@ .slide.v-flow-h .flow li{border-top:10px solid var(--accent)}@ .slide .side.right{border-top-color:var(--accent2)}",
        corner("0")],
      scenes(I3_BIG, I3_HEARTS, { sec: ".35" }))
  });
})(typeof window !== "undefined" ? window : globalThis);

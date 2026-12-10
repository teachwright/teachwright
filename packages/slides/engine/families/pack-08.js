/* 디자인 묶음 08: 봄 · 여름 · 새 학기 (디자인 9개 × 색 10가지)
   새 디자인 방향(색 면으로 위계를 만든다): 상자 · 띠 · 표지의 겉은 DeckKit(kit.js)이 만들고,
   여기서는 색 · 글꼴 · 모서리 · 겉 한 가지 · 무늬 한 가지만 정한다. 배치 · 여백 · 글자 크기는 건드리지 않는다. */
(function (g) {
  "use strict";
  var F = g.DeckFamilies || (g.DeckFamilies = []);
  var K = g.DeckKit;
  var KM = K.mask;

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
    var bgs = [sheet, card], toBg = dark ? "#ffffff" : "#000000";
    var muted = push(mix(ink, sheet, 0.36), bgs, 5, ink);
    var acc = accent, w = cr("#ffffff", acc), d = cr("#14141a", acc), i = 0;
    while (w >= 3.6 && w < 4.5 && i < 20) { acc = mix(acc, "#000000", 0.05); w = cr("#ffffff", acc); i++; }
    d = cr("#14141a", acc);
    while (Math.max(w, d) < 4.5 && i < 40) { acc = mix(acc, w >= d ? "#000000" : "#ffffff", 0.06); w = cr("#ffffff", acc); d = cr("#14141a", acc); i++; }
    var accInk = w >= 4.5 ? "#ffffff" : "#14141a";
    return {
      name: name,
      vars: {
        bg: mix(sheet, ink, 0.1), sheet: sheet, ink: ink, muted: muted, line: line, card: card,
        accent: acc, "accent-text": push(acc, bgs, 4.5, toBg), "accent-ink": accInk, "accent-soft": rgba(acc, dark ? 0.24 : 0.12),
        accent2: push(accent2, bgs, 4.5, toBg), "accent2-raw": accent2, mark: push(mark, [ink], 4.5, lum(ink) < 0.5 ? "#ffffff" : "#000000")
      }
    };
  }

  /* 팔레트는 K.tone()으로 감싸 색 체계(바탕 5% 강조색 · 카드 · 선 · 면 위 강조 글자)를 씌운다 */
  function fam(o, pals) {
    var toned = pals.map(function (p) { return { name: p.name, vars: K.tone(p.vars) }; });
    o.palettes = toned;
    o.vars = Object.assign({}, toned[0].vars);
    F.push(o);
  }

  /* ---------- CSS 도우미 ---------- */
  function S(list) { return list.map(function (s) { return "@ " + s; }).join(","); }
  function R(list, body) { return S(list) + "{" + body + "}"; }
  /* 상자 열두 가지(K.BOX)를 같은 규칙으로 꾸민다. 상자 일부만 꾸미면 글 검사가 잡는다 */
  function boxRule(body, suffix) {
    return K.BOX.map(function (s) { return "@ " + s + (suffix || ""); }).join(",") + "{" + body + "}";
  }
  var COMMON = [
    R([".key-chip"], "background:var(--accent);color:var(--accent-ink)"),
    R([".stack-bar .s0"], "color:var(--accent-ink)"), R([".stack-bar .s1"], "color:var(--sheet)"),
    R([".act-timer.done", "ol.mk-notes li b"], "color:var(--sheet)"),
    R([".qa", ".exp:not(.edit)", ".tip"], "background:var(--sheet);color:var(--ink);outline:2px solid var(--line)"),
    R([".doc-from"], "color:var(--muted)"),
    R([".doc-text mark sup"], "color:var(--accent2)")
  ];

  /* 마스크 그림용 도구: 모양만 쓰고 색은 background 변수로 칠한다 (내용 장면의 장식 전용) */
  function sv(w, h, body) { return "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 " + w + " " + h + "'>" + body + "</svg>"; }
  function url(svg) { return 'url("data:image/svg+xml,' + encodeURIComponent(svg) + '")'; }
  function mask(svg, size, rep, position) {
    var u = url(svg), s = "mask-image:" + u + ";-webkit-mask-image:" + u + ";";
    if (size) s += "mask-size:" + size + ";-webkit-mask-size:" + size + ";";
    s += "mask-repeat:" + (rep || "no-repeat") + ";-webkit-mask-repeat:" + (rep || "no-repeat") + ";";
    if (position) s += "mask-position:" + position + ";-webkit-mask-position:" + position + ";";
    return s;
  }
  function pos(w, h, extra) { return "content:'';position:absolute;width:" + w + "px;height:" + h + "px;" + (extra || ""); }
  function tint(v, n, base) { return "color-mix(in srgb," + v + " " + n + "%," + (base || "transparent") + ")"; }
  /* 흐린 번짐 한 겹(수채 · 바탕 무늬용): 원형 그라데이션 */
  function blot(x, y, r, v, a) {
    return "radial-gradient(circle " + r + "px at " + x + " " + y + "," + tint(v, a * 0.55) + " 0," + tint(v, a * 0.7) + " 78%," + tint(v, a * 1.7) + " 92%,transparent 100%)";
  }
  /* 칸(cells) 색 블록: [x, y, 너비, 높이, 색] 목록을 배경 그라데이션으로 */
  function cells(list) {
    return list.map(function (c) { return "linear-gradient(" + c[4] + "," + c[4] + ") " + c[0] + "px " + c[1] + "px/" + c[2] + "px " + c[3] + "px no-repeat"; }).join(",");
  }
  var CL = ["var(--accent)", "var(--accent2)", "var(--mark)", tint("var(--accent)", 45, "var(--sheet)"), tint("var(--accent2)", 45, "var(--sheet)")];
  function rowCells(x0, y, h, n, w) {
    var out = [];
    for (var k = 0; k < n; k++) out.push([x0 + k * w + 3, y, w - 6, h, CL[(k + 1) % 5]]);
    return cells(out);
  }
  /* 칸 무늬(무늬 칸 640 × 900 안): 색 블록 격자 */
  function blockGrid() {
    var out = [], r, c;
    for (r = 0; r < 4; r++) for (c = 0; c < 3; c++) out.push([40 + c * 200, 60 + r * 205, 160, 160, CL[(r + c) % 5]]);
    return cells(out);
  }
  /* 물결 한 줄: y 높이의 물결 선부터 아래 끝까지 채운다 (무늬 칸 640 × 900) */
  function wave(y, amp) {
    return "<path d='M0 " + y + " Q80 " + (y - amp) + " 160 " + y + " T320 " + y + " T480 " + y + " T640 " + y + " V900 H0Z'/>";
  }
  /* 세로 줄무늬(타월) · 가로 줄무늬(타월 아랫단): 무늬 칸 안에서 쓴다 */
  var TOWEL_V = "repeating-linear-gradient(90deg,var(--accent) 0 36px,var(--sheet) 36px 46px,var(--accent2) 46px 100px,var(--sheet) 100px 110px,var(--mark) 110px 150px,var(--sheet) 150px 160px)";
  var TOWEL_H = "repeating-linear-gradient(0deg,var(--accent) 0 26px,var(--sheet) 26px 36px,var(--accent2) 36px 74px,var(--sheet) 74px 84px,var(--mark) 84px 112px,var(--sheet) 112px 122px)";
  var TOWEL_S = "repeating-linear-gradient(90deg,var(--accent) 0 12px,var(--sheet) 12px 16px,var(--accent2) 16px 30px,var(--sheet) 30px 34px,var(--mark) 34px 46px,var(--sheet) 46px 50px)";
  var TOWEL_EDGE = "repeating-linear-gradient(90deg,var(--accent) 0 18px,var(--sheet) 18px 24px,var(--accent2) 24px 48px,var(--sheet) 48px 54px,var(--mark) 54px 72px,var(--sheet) 72px 78px)";
  var FRINGE = "repeating-linear-gradient(90deg,var(--accent) 0 3px,transparent 3px 8px)";
  var CHECKER = "repeating-conic-gradient(var(--accent-soft) 0 25%,transparent 0 50%) 0 0/120px 120px";
  var HOLES = "radial-gradient(circle at 42px 50%,var(--sheet) 0 12px," + "rgba(0,0,0,.28) 12px 15px,transparent 16px) 0 0/84px 150px repeat-y";

  /* ===================================================================
     봄 1 · 꽃잎 흩날림: 무늬 칸에 흩뿌린 꽃잎, 꽃잎 모양 모서리 (올린 면)
     =================================================================== */
  var PET = "M0 -40C26 -22 30 14 0 40C-30 14 -26 -22 0 -40Z";
  function petal(x, y, r, s, o) { return "<path transform='translate(" + x + " " + y + ") rotate(" + r + ") scale(" + s + ")' fill-opacity='" + o + "' d='" + PET + "'/>"; }
  function flower(x, y, r, s) {
    var p = "";
    for (var k = 0; k < 5; k++) p += "<path transform='rotate(" + k * 72 + ") translate(0 -26)' d='M0 -26C18 -14 20 10 0 26C-20 10 -18 -14 0 -26Z'/>";
    return "<g transform='translate(" + x + " " + y + ") rotate(" + r + ") scale(" + s + ")'>" + p + "<circle r='9' fill-opacity='.35'/></g>";
  }
  /* 꽃잎 흩날림은 무늬 칸(640 × 900) 안에만 모은다 */
  var PETAL_FIELD = [[120, 140, 30, 1.3, 0.9], [420, 90, -20, 1.1, 0.8], [540, 260, 60, 0.9, 0.7], [250, 330, -40, 1, 0.85],
    [80, 470, 15, 0.8, 0.6], [460, 520, -10, 1.2, 0.9], [300, 700, 45, 1.4, 0.8], [90, 800, -30, 0.9, 0.7], [560, 840, 70, 0.7, 0.6]]
    .map(function (p) { return petal(p[0], p[1], p[2], p[3], p[4]); }).join("");
  var FLOWER_FIELD = flower(170, 690, 10, 2.2) + flower(470, 300, -20, 1.6);
  /* 내용 장면 가장자리 꽃잎(본문 칸 밖 · 폭 88 이하) */
  var SP1_EDGE = sv(560, 420, flower(470, 80, 10, 1.7) + petal(390, 190, 40, 0.8, 0.8) + petal(250, 130, -30, 0.6, 0.6) + petal(470, 260, 70, 0.65, 0.7));
  var SP1_EDGE2 = sv(520, 380, flower(70, 310, -20, 1.5) + petal(190, 250, -30, 0.75, 0.8) + petal(120, 170, 20, 0.6, 0.6));
  var SP1_ROW = sv(52, 30, "<path transform='translate(13 15) rotate(80) scale(.3)' d='" + PET + "'/><path transform='translate(39 15) rotate(-80) scale(.3)' fill-opacity='.65' d='" + PET + "'/>");
  var SP1_PALS = [
    P("벚꽃", "#fff6f8", "#3a1f2b", "#d6457a", "#e0709a", "#ffd9e4"),
    P("연두 새순", "#f6fbef", "#1f3318", "#4f9a2f", "#e0709a", "#e6f5a8"),
    P("개나리", "#fffbe6", "#3a3100", "#e0a800", "#7bb33a", "#fff0a0"),
    P("라일락", "#f6f1ff", "#2a1b45", "#7a52d1", "#e068a8", "#e6dcff"),
    P("봄 하늘", "#eef7fd", "#12293d", "#2f86c9", "#f0768a", "#ffe0e6"),
    P("진달래", "#fff0f6", "#3d1030", "#c2255c", "#8e44ad", "#ffd6e8"),
    P("봄밤 벚꽃", "#2b1830", "#fbeaf2", "#ff8fb8", "#ffd37a", "#6b2f58"),
    P("이끼 봄", "#14261a", "#eefbe8", "#8fdc6a", "#ff9fbf", "#2f5a2a"),
    P("배꽃", "#ffffff", "#1e2a33", "#3f8f7a", "#e87aa0", "#d9f2ea"),
    P("노을 꽃", "#fff4ea", "#3a1d10", "#e0592a", "#c0408a", "#ffd8b8")
  ];
  fam({
    id: "fm-spring-1", pack: "08", sub: "spring", name: "꽃잎 흩날림",
    desc: "모서리에서 꽃잎이 흩날리고 카드와 글머리가 꽃잎 모양입니다. 봄맞이·새 학기 첫 수업에 어울립니다.",
    fonts: { display: "gowunbatang", body: "pretendard" }, titleWeight: 700, radius: 20,
    css: [].concat(COMMON, K.skin({ surface: "raised", band: "solid" }), [
      "@ .deco::before{" + pos(88, 330, "right:0;top:76px;opacity:.5;background:linear-gradient(135deg,var(--accent2),var(--accent));") + mask(SP1_EDGE, "560px 420px", null, "right top") + "}",
      "@ .deco::after{" + pos(88, 300, "left:0;bottom:0;opacity:.42;background:linear-gradient(45deg,var(--accent),var(--accent2));") + mask(SP1_EDGE2, "520px 380px", null, "left bottom") + "}",
      "@ ul.pts li::before{left:2px;top:.5em;width:20px;height:20px;border-radius:0 100% 0 100%;background:var(--accent2);transform:rotate(-8deg)}",
      "@ ul.pts li:nth-child(even)::before{background:var(--accent);border-radius:100% 0 100% 0}",
      boxRule("border-top:7px solid var(--accent);border-radius:0 24px 0 24px"),
      "@ .key:not(.key-line){border-radius:0 24px 0 24px}",
      "@ .opt,@ .ord{border-radius:0 24px 0 24px}",
      R([".num"], "border-top:0;border-left:6px solid var(--accent2);border-radius:0 0 0 24px"),
      R([".tbl thead th"], "border-radius:0!important")
    ], K.cover(),
    K.panel("cover", "background:var(--accent);opacity:.55;" + KM(PETAL_FIELD), "background:var(--accent2);opacity:.6;" + KM(FLOWER_FIELD)),
    K.section(),
    K.panel("section", "background:var(--accent-ink);opacity:.45;" + KM(PETAL_FIELD)),
    K.finale(),
    K.panel("finale", "background:var(--accent);opacity:.55;" + KM(PETAL_FIELD), "background:var(--accent2);opacity:.6;" + KM(FLOWER_FIELD)))
  }, SP1_PALS);

  /* ===================================================================
     봄 2 · 새싹 줄기: 왼쪽 가장자리의 줄기, 새싹 제목 아이콘 (선 면)
     =================================================================== */
  var STEM_TILE = sv(110, 300, "<path d='M55 0C75 50 35 100 55 150C75 200 35 250 55 300' fill='none' stroke='black' stroke-width='7' stroke-linecap='round'/>" +
    "<path transform='translate(62 72) rotate(-35) scale(.9)' d='M0 0C16 -22 40 -22 52 -4C34 14 14 16 0 0Z'/><path transform='translate(48 218) scale(-.9 .9) rotate(-35)' d='M0 0C16 -22 40 -22 52 -4C34 14 14 16 0 0Z'/>");
  var SPROUT_ICON = sv(60, 60, "<path d='M30 58V30' stroke='black' stroke-width='6' stroke-linecap='round' fill='none'/><path d='M30 36C14 36 6 26 4 12C20 12 30 20 30 36Z'/><path d='M30 30C46 30 54 20 56 6C40 6 30 14 30 30Z'/>");
  /* 큰 새싹 그림(안쪽 그림만): 무늬 칸에 맞게 400 × 500 좌표로 그린다 */
  var SPROUT_BODY = "<path d='M200 500C200 400 196 320 200 240' fill='none' stroke='black' stroke-width='13' stroke-linecap='round'/>" +
    "<path d='M200 280C140 280 80 240 56 150C140 150 195 195 200 280Z'/><path d='M200 250C262 250 334 200 354 106C270 106 205 160 200 250Z'/>" +
    "<path fill-opacity='.7' d='M198 360C160 360 120 340 100 290C150 290 190 310 198 360Z'/><ellipse cx='200' cy='496' rx='130' ry='12'/>";
  var SPROUT_VB = "0 0 400 500";
  var SP2_PALS = [
    P("새싹 초록", "#f7fbf1", "#1d3322", "#3f9a3a", "#d08a2a", "#e3f4a8"),
    P("흙 갈색", "#fbf5ec", "#3a2615", "#4d8a2e", "#a8642c", "#f2e2b3"),
    P("봄비", "#eef6f8", "#14303a", "#2a8a8f", "#78a82c", "#d6f0ee"),
    P("콩나물 노랑", "#fffdf0", "#3a3410", "#c49a00", "#5f9f2b", "#fff3a3"),
    P("보리밭", "#f4f7ec", "#26301a", "#7a9a1d", "#c2751f", "#eaf2b0"),
    P("연보라 새순", "#f6f3fb", "#2a2040", "#6a8f2a", "#9a5fc4", "#e8def7"),
    P("밤 숲 새싹", "#13221a", "#ecfbe9", "#7bd66b", "#f3c969", "#2e5a31"),
    P("하늘 정원", "#edf6fd", "#10283d", "#2f7fc0", "#4aa84f", "#d3eafb"),
    P("딸기 새순", "#fff5f5", "#3a1a1c", "#3e9a4a", "#d13d4f", "#ffd9dc"),
    P("먹빛 이끼", "#222b26", "#f0f6ee", "#a6d96a", "#f0a463", "#4a5a34")
  ];
  fam({
    id: "fm-spring-2", pack: "08", sub: "spring", name: "새싹 줄기",
    desc: "왼쪽 가장자리에서 줄기가 자라 잎을 내고, 제목 앞에 새싹 아이콘이 붙습니다. 관찰·성장·식물 수업에 맞습니다.",
    fonts: { display: "jua", body: "pretendard" }, titleWeight: 400, radius: 14,
    css: [].concat(COMMON, K.skin({ surface: "outline", band: "soft" }), [
      "@ .deco::before{" + pos(64, 900, "left:18px;top:0;background:linear-gradient(var(--accent),var(--accent2) 160%);") + mask(STEM_TILE, "64px 175px", "repeat-y") + "}",
      "@ .deco::after{" + pos(1600, 14, "left:0;top:0;background:radial-gradient(circle,var(--accent2) 0 3px,transparent 4px) 0 0/30px 14px repeat-x;opacity:.7") + "}",
      "@ .title::before{content:'';display:inline-block;width:56px;height:56px;margin-right:14px;vertical-align:middle;background:var(--accent2);" + mask(SPROUT_ICON, "contain") + "}",
      "@ ul.pts li::before{left:2px;top:.55em;width:24px;height:15px;border-radius:0 100% 0 100%;background:var(--accent);transform:rotate(-28deg)}",
      "@ ul.pts li:nth-child(even)::before{background:var(--accent2)}",
      boxRule("border:2px solid var(--ink);border-left:6px solid var(--accent);border-radius:4px"),
      "@ .key:not(.key-line){border-radius:4px}",
      "@ .opt,@ .ord{border-radius:4px}",
      R([".num"], "border-top:0;border-left:6px solid var(--accent);border-radius:0 4px 4px 0"),
      R([".tbl thead th"], "border-radius:0!important"),
      "@ .foot .prog{height:6px;bottom:-12px;border-radius:6px}"
    ], K.cover(),
    K.panel("cover", "background:var(--accent);opacity:.7;" + KM(SPROUT_BODY, SPROUT_VB)),
    K.section(),
    K.panel("section", "background:var(--accent-ink);opacity:.28;" + KM(SPROUT_BODY, SPROUT_VB)),
    K.finale(),
    K.panel("finale", "background:var(--accent2);opacity:.6;" + KM(SPROUT_BODY, SPROUT_VB)))
  }, SP2_PALS);

  /* ===================================================================
     봄 3 · 수채 번짐: 물감이 번진 둥근 얼룩 무늬, 붓으로 칠한 듯한 제목 밑 얼룩 (올린 면 · 옅은 띠)
     =================================================================== */
  var WATER = [blot("78%", "22%", 330, "var(--accent)", 36), blot("22%", "84%", 280, "var(--accent2)", 28), blot("62%", "98%", 220, "var(--mark)", 52)].join(",");
  var SP3_PALS = [
    P("수채 분홍", "#fffafa", "#33232e", "#d9608f", "#6aa6d6", "#ffd8e4"),
    P("수채 하늘", "#f9fcff", "#1d2c3d", "#4a8fd0", "#e58aa8", "#d3e8fb"),
    P("수채 연두", "#fbfef7", "#26331f", "#6aa83a", "#e69a5a", "#e2f3b4"),
    P("수채 보라", "#fcfaff", "#2b2140", "#8a62cf", "#52a6a0", "#e6dcfa"),
    P("수채 노랑", "#fffef6", "#37301a", "#d9a21a", "#d96a7a", "#fff0a8"),
    P("수채 청록", "#f6fdfc", "#173331", "#2a9d96", "#e28a6a", "#cdf0ec"),
    P("저녁 물감", "#221a2e", "#f6eefc", "#c58bf0", "#ff9d8a", "#503a6e"),
    P("새벽 물감", "#14232e", "#eef7fc", "#6cc3f0", "#f5a3b8", "#2c5068"),
    P("살구빛", "#fff8f2", "#3a2318", "#e57f4a", "#7a9ed6", "#ffe0c8"),
    P("먹물 번짐", "#f6f6f4", "#222426", "#4a5560", "#c9563a", "#dfe3e6")
  ];
  fam({
    id: "fm-spring-3", pack: "08", sub: "spring", name: "수채 번짐",
    desc: "물감이 번진 둥근 얼룩 무늬와 붓으로 칠한 듯한 제목, 둥글고 부드러운 카드. 미술·글쓰기·감성 수업에 맞습니다.",
    fonts: { display: "yeonsung", body: "pretendard" }, titleWeight: 700, radius: 28,
    css: [].concat(COMMON, K.skin({ surface: "raised", band: "soft" }), [
      "@ ul.pts li::before{left:2px;top:.5em;width:20px;height:20px;border-radius:52% 48% 56% 44%;background:var(--accent)}",
      boxRule("border-radius:28px"),
      "@ .key:not(.key-line){border-radius:28px}",
      "@ .opt,@ .ord{border-radius:28px}",
      R([".num"], "border-radius:28px")
    ], K.cover(),
    K.panel("cover", "background:" + WATER + ";"),
    K.section(),
    K.panel("section", "background:" + blot("70%", "30%", 330, "var(--accent-ink)", 30) + ";"),
    K.finale(),
    K.panel("finale", "background:" + WATER + ";"))
  }, SP3_PALS);

  /* ===================================================================
     여름 1 · 물결 띠: 위쪽 출렁이는 물결 띠, 물결 밑줄 (눌린 그림자)
     =================================================================== */
  var W_BAND = sv(200, 56, "<path d='M0 0H200V28C166 52 134 52 100 28C66 4 34 4 0 28Z'/>");
  var W_BAND2 = sv(260, 70, "<path d='M0 0H260V36C217 62 173 62 130 36C87 10 43 10 0 36Z'/>");
  var W_LINE = sv(44, 14, "<path d='M0 7C11 -1 11 -1 22 7C33 15 33 15 44 7' fill='none' stroke='black' stroke-width='4'/>");
  var SU1_PALS = [
    P("바다 파랑", "#f2fafd", "#10304a", "#1a85c2", "#e8704a", "#fff0a8"),
    P("청록 파도", "#f0fbfa", "#0d3a3a", "#1a9c97", "#e8884a", "#d8f5ee"),
    P("산호 노을", "#fff6f1", "#3a1f18", "#e5603f", "#1f86b0", "#ffe0cc"),
    P("모래사장", "#fdf8ec", "#3a2f18", "#c9962a", "#1f86b0", "#fff0b8"),
    P("한낮 하늘", "#eef7ff", "#0f2a4a", "#2f6fd6", "#f0a32a", "#d8ecff"),
    P("민트 소다", "#f1fcf6", "#10382a", "#27a87a", "#e0607a", "#d4f7e4"),
    P("한밤 바다", "#0f2238", "#e8f4ff", "#4cb8f0", "#ffb05a", "#1d4a78"),
    P("깊은 청록", "#0c2a2e", "#e8fbf8", "#35d0c0", "#ff9a7a", "#1a5a58"),
    P("수영장", "#effcff", "#0c3446", "#16a6d4", "#f26a8a", "#ccf2fb"),
    P("석양 바다", "#2a1a30", "#fff0e8", "#ff7a5a", "#5ac8e8", "#6a3050")
  ];
  fam({
    id: "fm-summer-1", pack: "08", sub: "summer", name: "물결 띠",
    desc: "위쪽에 출렁이는 물결 띠가 흐르고 제목 밑줄도 물결입니다. 바다·물·여름 방학 수업에 맞습니다.",
    fonts: { display: "dohyeon", body: "pretendard" }, titleWeight: 400, radius: 26,
    css: [].concat(COMMON, K.skin({ surface: "pop", band: "solid" }), [
      "@ .deco::before{" + pos(1600, 56, "left:0;top:0;background:var(--accent);") + mask(W_BAND, "200px 56px", "repeat-x") + "}",
      "@ .deco::after{" + pos(1600, 70, "left:0;top:0;background:var(--accent);opacity:.4;") + mask(W_BAND2, "260px 70px", "repeat-x", "-70px 0") + "}",
      "@ ul.pts li::before{left:2px;top:.5em;width:20px;height:20px;border-radius:50%;background:transparent;border:5px solid var(--accent);box-shadow:inset 3px -3px 0 -1px var(--accent2)}",
      boxRule("border-radius:16px;border-bottom:5px solid var(--accent)"),
      "@ .key:not(.key-line){border-radius:16px}",
      "@ .opt,@ .ord{border-radius:16px}",
      R([".num"], "border-top:0;border-bottom:5px solid var(--accent);border-radius:0 0 16px 16px"),
      R([".tbl thead th"], "border-radius:0!important")
    ], K.cover(),
    K.panel("cover", "background:var(--accent);opacity:.9;" + KM(wave(620, 40)), "background:var(--accent2);opacity:.5;" + KM(wave(730, 36))),
    K.section(),
    K.panel("section", "background:var(--accent-ink);opacity:.25;" + KM(wave(700, 40))),
    K.finale(),
    K.panel("finale", "background:var(--accent);opacity:.9;" + KM(wave(620, 40)), "background:var(--accent2);opacity:.5;" + KM(wave(730, 36))))
  }, SU1_PALS);

  /* ===================================================================
     여름 2 · 비치 타월: 줄무늬 타월 띠와 술 장식 (선 면 · 굵은 강조 윗선)
     =================================================================== */
  var SU2_PALS = [
    P("파랑 줄무늬", "#fffaf0", "#14284a", "#1f6fb8", "#e8573a", "#ffe08a"),
    P("산호 줄무늬", "#fff8f2", "#3a1f1a", "#e0583a", "#1d8aa8", "#ffd9b8"),
    P("민트 줄무늬", "#f6fffb", "#12382e", "#1fa57e", "#e8607a", "#cdf5e4"),
    P("노랑 줄무늬", "#fffdf2", "#3a3010", "#d9a00a", "#2c7fb8", "#fff0a0"),
    P("자주 줄무늬", "#fff7fb", "#3a1530", "#b8387a", "#2a9a9a", "#ffd6ea"),
    P("남색 해군", "#f9f8f3", "#10213a", "#1f3f7a", "#d9433a", "#e8e2c8"),
    P("저녁 해변", "#2a1c38", "#fff2ea", "#ff8a5a", "#5ad0e0", "#6a3a58"),
    P("야간 수영", "#0e2438", "#eaf6ff", "#4ab8e8", "#ff9a6a", "#1c4a70"),
    P("레몬 소다", "#fbfff0", "#2a3510", "#7aa818", "#e8a020", "#f0f8a0"),
    P("분홍 모래", "#fff3ef", "#3a2020", "#d96a7a", "#3a8aa8", "#ffd8d0")
  ];
  fam({
    id: "fm-summer-2", pack: "08", sub: "summer", name: "비치 타월",
    desc: "해변 타월 같은 굵은 줄무늬 띠와 아래쪽 술, 줄무늬 제목 밑줄. 여름 방학·체험·야외 수업에 어울립니다.",
    fonts: { display: "bagelfatone", body: "pretendard" }, titleWeight: 400, radius: 8,
    css: [].concat(COMMON, K.skin({ surface: "outline", band: "solid" }), [
      "@ .deco::before{" + pos(78, 900, "left:0;top:0;background:" + TOWEL_EDGE + ";") + "}",
      "@ .deco::after{" + pos(1522, 26, "left:78px;bottom:0;background:" + FRINGE + ";") + "}",
      "@ ul.pts li::before{left:2px;top:.52em;width:18px;height:18px;border-radius:2px;background:" + TOWEL_S + ";background-size:50px 100%;background-position:0 0;box-shadow:0 0 0 2px var(--ink)}",
      boxRule("border-radius:2px;border-top:8px solid var(--accent)"),
      "@ .key:not(.key-line){border-radius:2px}",
      "@ .opt,@ .ord{border-radius:2px;border-left:8px solid var(--accent)}",
      R([".num"], "border-top:0;border-left:0;border-radius:2px;background:linear-gradient(90deg,var(--accent) 0 100%) 0 100%/100% 6px no-repeat,linear-gradient(90deg,var(--accent2) 0 100%) 0 calc(100% - 10px)/100% 6px no-repeat"),
      R([".tbl thead th"], "border-radius:0!important"),
      "@ .foot .prog{border-radius:0;height:6px;bottom:-12px}"
    ], K.cover(),
    K.panel("cover", "background:" + TOWEL_V + ";opacity:.5;"),
    K.section(),
    K.panel("section", "background:" + TOWEL_H + ";opacity:.4;"),
    K.finale(),
    K.panel("finale", "background:" + TOWEL_V + ";opacity:.5;"))
  }, SU2_PALS);

  /* ===================================================================
     여름 3 · 수박 단면: 반원 수박과 씨앗, 아래가 둥근 카드 (올린 면 · 진한 띠)
     =================================================================== */
  function seeds(list, top) {
    return list.map(function (s) {
      var x = 50 + s[0] * Math.cos(s[1] * Math.PI / 180) * 50, y = s[0] * Math.sin(s[1] * Math.PI / 180) * 100;
      return "radial-gradient(ellipse 6px 10px at " + x.toFixed(1) + "% " + (top ? y : 100 - y).toFixed(1) + "%,var(--ink) 0 98%,transparent 100%)";
    }).join(",");
  }
  var SEED_LIST = [[0.4, 30], [0.4, 80], [0.4, 130], [0.62, 18], [0.62, 52], [0.62, 90], [0.62, 128], [0.62, 162]];
  /* 내용 장면 귀퉁이의 작은 수박 반원 (96 × 96 칸) */
  var SLICE_CORNER = seeds(SEED_LIST, true) + ",radial-gradient(circle farthest-side at 50% 0%,var(--accent2-raw) 0 76%,var(--sheet) 76% 82%,var(--accent) 82% 99.6%,transparent 100%)";
  /* 무늬 칸 아래 가운데 큰 수박 반원 (640 × 900 칸, 바닥 중앙이 원의 중심) */
  var WATERMELON_SEEDS = [[220, 770], [320, 700], [420, 770], [270, 650], [370, 650], [320, 830], [190, 860], [450, 860]]
    .map(function (p) { return "radial-gradient(ellipse 7px 11px at " + p[0] + "px " + p[1] + "px,var(--ink) 0 98%,transparent 100%)"; });
  var WATERMELON = WATERMELON_SEEDS.concat([
    "radial-gradient(circle 270px at 50% 900px,var(--accent2) 0 99%,transparent 100%)",
    "radial-gradient(circle 286px at 50% 900px,var(--sheet) 0 99%,transparent 100%)",
    "radial-gradient(circle 320px at 50% 900px,var(--accent) 0 99%,transparent 100%)"
  ]).join(",");
  var SU3_PALS = [
    P("수박 빨강", "#fffaf5", "#1d2a1a", "#2f8a3a", "#e03a4a", "#ffe08a"),
    P("수박 분홍", "#fff7f8", "#2a2a1d", "#3a9a3f", "#f0607a", "#ffd9e0"),
    P("멜론", "#fbfff2", "#23331a", "#4a9a2f", "#f08a2a", "#f2f8a8"),
    P("라임", "#f6fff0", "#1d3318", "#6ab02a", "#e04a6a", "#e4f8b0"),
    P("오렌지 조각", "#fffaf0", "#3a2410", "#e8802a", "#d9a30a", "#ffe6b0"),
    P("자몽", "#fff6f4", "#3a1c1c", "#d9503a", "#4a9a5a", "#ffd8cc"),
    P("한밤 수박", "#10241c", "#effaf0", "#58c872", "#ff6a7a", "#2a5a3a"),
    P("밤 자몽", "#2a1620", "#fff0f0", "#ff8a7a", "#7ad49a", "#6a2f40"),
    P("블루베리 수박", "#f4f2ff", "#1f1a40", "#4a4ab8", "#e0507a", "#dcd8fb"),
    P("레몬 조각", "#fffef0", "#33300f", "#c8a800", "#4a9a4a", "#fff3a0")
  ];
  fam({
    id: "fm-summer-3", pack: "08", sub: "summer", name: "수박 단면",
    desc: "수박을 자른 반원과 씨앗, 아래가 둥근 조각 카드와 씨앗 글머리. 상큼한 여름 수업과 간식 시간에 어울립니다.",
    fonts: { display: "sunflower", body: "pretendard" }, titleWeight: 800, radius: 20,
    css: [].concat(COMMON, K.skin({ surface: "raised", band: "solid" }), [
      "@ .deco::before{" + pos(96, 96, "right:0;top:0;background:" + SLICE_CORNER + ";") + "}",
      "@ ul.pts li::before{left:5px;top:.5em;width:12px;height:19px;border-radius:50% 50% 50% 50%/62% 62% 38% 38%;background:var(--ink);transform:rotate(18deg)}",
      "@ ul.pts li:nth-child(even)::before{background:var(--accent2);box-shadow:0 0 0 3px var(--accent)}",
      boxRule("border-radius:12px 12px 28px 28px;border-top:4px solid var(--accent2);border-bottom:4px solid var(--accent)"),
      "@ .key:not(.key-line){border-radius:28px}",
      "@ .opt,@ .ord{border-radius:28px}",
      R([".num"], "border-radius:10px 10px 28px 28px;border-top:4px solid var(--accent2);border-bottom:4px solid var(--accent)"),
      R([".tbl thead th"], "border-radius:0!important")
    ], K.cover(),
    K.panel("cover", "background:" + WATERMELON + ";"),
    K.section(),
    K.panel("section", "background:" + WATERMELON + ";opacity:.35;"),
    K.finale(),
    K.panel("finale", "background:" + WATERMELON + ";"))
  }, SU3_PALS);

  /* ===================================================================
     새 학기 1 · 새 공책: 왼쪽 구멍 줄과 제본선, 이름표 라벨 제목 (괘선 면)
     =================================================================== */
  var NT1_PALS = [
    P("공책 파랑", "#fdfcf6", "#16233a", "#2f5fb8", "#e0583a", "#ffe58a"),
    P("공책 빨강", "#fffaf6", "#3a1a18", "#d03a3a", "#2f6fb0", "#ffd8c8"),
    P("공책 초록", "#fbfef6", "#16301f", "#2f8a52", "#e0883a", "#dcf5b8"),
    P("공책 노랑", "#fffef4", "#38300f", "#d0a000", "#2f6fb0", "#fff0a0"),
    P("공책 보라", "#fcfaff", "#2a1d44", "#6a46c8", "#e0508a", "#e8defb"),
    P("공책 분홍", "#fffafb", "#3a1a2a", "#d6457a", "#2a9a9a", "#ffd9e6"),
    P("공책 하늘", "#f8fcff", "#12304a", "#2a8ad0", "#e8683a", "#d6ecfb"),
    P("공책 회색", "#fafafa", "#20242a", "#505a66", "#d4503a", "#e4e8ec"),
    P("밤 공책", "#1c2438", "#f2f5ff", "#7aa8ff", "#ffb35a", "#3a4a78"),
    P("칠판 공책", "#1d2e26", "#f4f8f2", "#e8d36a", "#ff9a8a", "#4a5f3a")
  ];
  /* 공책 무늬(한 색): 제본 구멍 고리 · 줄 쳐진 종이 · 이름표 */
  var NOTEBOOK = (function () {
    var out = "", y;
    for (y = 120; y <= 840; y += 110) out += "<circle cx='70' cy='" + y + "' r='22' fill='none' stroke='#000' stroke-width='8'/>";
    for (y = 200; y <= 820; y += 56) out += "<path d='M170 " + y + "H600' stroke='#000' stroke-width='3'/>";
    out += "<rect x='230' y='330' width='300' height='200' rx='12' fill='none' stroke='#000' stroke-width='10'/>";
    out += "<path d='M260 395H500M260 455H430' stroke='#000' stroke-width='8'/>";
    return out;
  })();
  fam({
    id: "fm-newterm-1", pack: "08", sub: "newterm", name: "새 공책",
    desc: "왼쪽에 제본선과 구멍이 있는 새 공책. 제목은 이름표 라벨, 표지 무늬는 구멍 줄과 이름표입니다. 새 학기 첫 수업에 맞습니다.",
    fonts: { display: "jua", body: "pretendard" }, titleWeight: 400, radius: 12,
    css: [].concat(COMMON, K.skin({ surface: "rule", band: "solid" }), [
      "@ .deco::before{" + pos(84, 900, "left:0;top:0;background:" + HOLES + ",var(--accent);") + "}",
      "@ .deco::after{" + pos(0, 900, "left:92px;top:0;border-left:3px dashed " + tint("var(--accent)", 55) + ";") + "}",
      "@ .title::after{content:'';display:block;width:120px;height:6px;margin-top:14px;background:var(--accent)}",
      "@ ul.pts li{background:var(--sheet);border-radius:8px}",
      "@ ul.pts li::before{left:6px;top:.52em;width:16px;height:16px;border-radius:50%;border:4px solid var(--accent);background:var(--sheet)}",
      "@ ul.pts li:nth-child(even)::before{border-color:var(--accent2)}",
      boxRule("border-top-color:var(--accent);border-radius:0"),
      R([".num"], "border-top:3px solid var(--accent);border-radius:0"),
      R([".tbl thead th"], "border-radius:0!important")
    ], K.cover(),
    K.panel("cover", "background:var(--accent);opacity:.55;" + K.mask(NOTEBOOK)),
    K.section(),
    K.panel("section", "background:var(--accent-ink);opacity:.3;" + K.mask(NOTEBOOK)),
    K.finale(),
    K.panel("finale", "background:var(--accent2);opacity:.55;" + K.mask(NOTEBOOK)))
  }, NT1_PALS);

  /* ===================================================================
     새 학기 2 · 출석부: 칸칸이 나뉜 모눈과 맨 위 번호 띠 (선 면 · 사각)
     =================================================================== */
  var NT2_PALS = [
    P("출석부 남색", "#fdfdfb", "#14213d", "#2a4a9a", "#d6502a", "#ffe58a"),
    P("출석부 초록", "#fbfdf8", "#16301f", "#2a7a46", "#c8502a", "#dcf5b8"),
    P("출석부 빨강", "#fffdfb", "#2a1414", "#c02a2a", "#2a5aa0", "#ffd8cc"),
    P("출석부 먹색", "#ffffff", "#17181a", "#33373d", "#c8402a", "#e6e8ea"),
    P("출석부 보라", "#fcfbff", "#251a40", "#5a3ab8", "#d8486a", "#e4dcf8"),
    P("출석부 청록", "#f7fdfd", "#0f3036", "#1a8a96", "#d8602a", "#cdf0f2"),
    P("출석부 노랑", "#fffef5", "#33300f", "#c09a00", "#2a5aa0", "#fff0a0"),
    P("출석부 분홍", "#fffafc", "#3a1a2a", "#c83a74", "#2a8a8a", "#ffd8e6"),
    P("밤 출석부", "#161c2a", "#eef2fb", "#7a9eff", "#ffb85a", "#33447a"),
    P("칠판 출석부", "#1c2a24", "#f2f7f0", "#8ed6a0", "#ffd36a", "#3a5a40")
  ];
  var GRID_LINES = "repeating-linear-gradient(90deg,var(--accent) 0 2px,transparent 2px 80px),repeating-linear-gradient(180deg,var(--accent) 0 2px,transparent 2px 80px)";
  fam({
    id: "fm-newterm-2", pack: "08", sub: "newterm", name: "출석부",
    desc: "칸칸이 나뉜 모눈 바탕과 위쪽 번호 띠, 체크 칸 글머리와 번호 달린 카드. 학급 규칙·역할 정하기·출석 확인 수업에 맞습니다.",
    fonts: { display: "plex", body: "pretendard" }, titleWeight: 700, radius: 0,
    css: [].concat(COMMON, K.skin({ surface: "outline", band: "solid" }), [
      "@ .deco::before{" + pos(1600, 46, "left:0;top:0;background:repeating-linear-gradient(90deg,var(--accent) 0 78px,var(--sheet) 78px 80px);border-bottom:4px solid var(--ink);box-sizing:border-box") + "}",
      "@ .deco::after{" + pos(70, 854, "left:0;top:46px;background:repeating-linear-gradient(180deg,var(--accent-soft) 0 78px,var(--sheet) 78px 80px);border-right:4px solid var(--ink);box-sizing:border-box") + "}",
      "@ .title::after{content:'';display:block;width:120px;height:6px;margin-top:14px;background:var(--accent)}",
      "@ ul.pts:not(.goals) li::before{left:2px;top:.36em;width:28px;height:28px;border-radius:3px;border:3px solid var(--ink);background:var(--sheet);color:var(--accent-text);content:'✓';display:grid;place-items:center;font-size:22px;font-weight:900;line-height:1}",
      "@ ul.pts:not(.goals) li:nth-child(even)::before{color:var(--accent2)}",
      "@ ul.pts:not(.goals) li{background:var(--sheet)}",
      boxRule("border-radius:0;border-top:6px solid var(--accent)"),
      R([".num"], "border-top:6px solid var(--accent);border-radius:0"),
      R([".tbl thead th"], "background:var(--ink);color:var(--sheet);border-radius:0!important"),
      R([".tbl th", ".tbl td"], "border:2px solid var(--ink)"),
      "@ .foot .prog{border-radius:0}"
    ], K.cover(),
    K.panel("cover", "background:" + GRID_LINES + ";opacity:.5;"),
    K.section(),
    K.panel("section", "background:" + CHECKER.replace("var(--accent-soft)", "var(--accent-ink)") + ";opacity:.12;"),
    K.finale(),
    K.panel("finale", "background:" + GRID_LINES + ";opacity:.5;"))
  }, NT2_PALS);

  /* ===================================================================
     새 학기 3 · 시간표 격자: 칸마다 색이 다른 시간표, 색 머리 카드 (눌린 그림자)
     =================================================================== */
  var NT3_PALS = [
    P("시간표 기본", "#fffdf8", "#1c2438", "#3a6ad0", "#e8603a", "#ffe58a"),
    P("시간표 파스텔", "#fffafc", "#2d2a3a", "#6a7ad8", "#e87a9a", "#ffe6a8"),
    P("시간표 초록", "#fbfef8", "#18301f", "#2f9a5a", "#e8903a", "#d8f5b8"),
    P("시간표 노랑", "#fffef4", "#38300f", "#d0a000", "#3a6ab8", "#fff0a0"),
    P("시간표 분홍", "#fffafb", "#3a1a2a", "#d6457a", "#4a8ad0", "#ffd9e6"),
    P("시간표 청록", "#f6fdfd", "#0f3036", "#1a9aa0", "#e8683a", "#cdf0f2"),
    P("시간표 보라", "#fcfaff", "#2a1d44", "#7a52d8", "#e8803a", "#e8defb"),
    P("시간표 먹색", "#f9f9f9", "#1c1e22", "#454c58", "#d8503a", "#e4e8ec"),
    P("밤 시간표", "#1a2036", "#f0f4ff", "#7a9eff", "#ff9a6a", "#3a4a80"),
    P("칠판 시간표", "#1c2c26", "#f2f8f0", "#8ed6a0", "#ffc86a", "#3a5a40")
  ];
  fam({
    id: "fm-newterm-3", pack: "08", sub: "newterm", name: "시간표 격자",
    desc: "칸마다 색이 다른 시간표 모양의 띠, 교시 칸처럼 색 머리가 붙은 카드. 학급 운영·일과 안내 수업에 맞습니다.",
    fonts: { display: "nanumgothic", body: "pretendard" }, titleWeight: 800, radius: 14,
    css: [].concat(COMMON, K.skin({ surface: "pop", band: "solid" }), [
      "@ .deco::before{" + pos(1600, 40, "left:56px;top:0;background:" + rowCells(0, 3, 34, 15, 100) + ";") + "}",
      "@ .title::after{content:'';display:block;width:120px;height:6px;margin-top:14px;background:var(--accent2)}",
      "@ ul.pts li::before{left:2px;top:.5em;width:18px;height:18px;border-radius:5px;background:var(--accent);box-shadow:0 0 0 3px var(--sheet),0 0 0 5px var(--accent)}",
      "@ ul.pts li:nth-child(3n+2)::before{background:var(--accent2);box-shadow:0 0 0 3px var(--sheet),0 0 0 5px var(--accent2)}",
      "@ ul.pts li:nth-child(3n)::before{background:var(--mark);box-shadow:0 0 0 3px var(--sheet),0 0 0 5px var(--ink)}",
      boxRule("border:2px solid var(--ink);border-top:6px solid var(--accent);border-radius:12px"),
      boxRule("border-top-color:var(--accent2)", ":nth-child(3n+2)"),
      boxRule("border-top-color:var(--mark)", ":nth-child(3n)"),
      "@ .key:not(.key-line){border-radius:12px}",
      "@ .opt,@ .ord{border-radius:12px}",
      R([".num"], "border:2px solid var(--ink);border-top:6px solid var(--accent);border-radius:12px"),
      R([".num:nth-child(2)"], "border-top-color:var(--accent2)"),
      R([".num:nth-child(3)"], "border-top-color:var(--mark)"),
      R([".tbl thead th"], "border-radius:0!important"),
      R([".tbl tbody th"], "background:var(--accent-soft)"),
      "@ .foot .prog{border-radius:0}"
    ], K.cover(),
    K.panel("cover", "background:" + blockGrid() + ";"),
    K.section(),
    K.panel("section", "background:" + cells([[40, 60, 560, 120, CL[0]], [40, 200, 260, 120, CL[1]], [320, 200, 280, 120, CL[2]], [40, 340, 560, 120, CL[3]], [40, 480, 200, 120, CL[4]], [260, 480, 340, 120, CL[0]]]) + ";"),
    K.finale(),
    K.panel("finale", "background:" + rowCells(20, 740, 120, 6, 100) + ";"))
  }, NT3_PALS);
})(typeof window !== "undefined" ? window : globalThis);

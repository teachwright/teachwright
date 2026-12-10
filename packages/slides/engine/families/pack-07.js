/* 디자인 묶음 07: 발표·연수 · 학부모 설명회 · 진로·특강 (디자인 9개 × 색 10가지)
   새 디자인 방향(색 면으로 위계): 색은 DeckKit.tone, 상자 · 띠 · 표지는 DeckKit 도우미가 만들고 이 파일은 색 · 글꼴 · 모서리 · 겉 · 무늬 한 가지만 정한다 */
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
        accent2: push(accent2, bgs, 4.5, toBg), mark: push(mark, [ink], 4.5, lum(ink) < 0.5 ? "#ffffff" : "#000000")
      }
    };
  }
  /* 색 10가지 모두에 새 색 체계(DeckKit.tone)를 씌운다 */
  function toned(list, o) { return list.map(function (p) { return { name: p.name, vars: K.tone(p.vars, o) }; }); }

  /* ---------- CSS 도우미 ---------- */
  function S(list) { return list.map(function (s) { return "@ " + s; }).join(","); }
  function R(list, body) { return S(list) + "{" + body + "}"; }
  /* 모서리 값을 상자 밖의 작은 것(번호 꼬리표 · 띠 · 보기 · 태그 · 표지 꼬리표)에도 맞춘다. pill 이면 번호 꼬리표는 알약 그대로 */
  function corners(r, pill) {
    var v = "{border-radius:" + r + "px}";
    return [(pill ? "" : "@ .cards .card::before" + v) + "@ .key:not(.key-line)" + v + "@ .opt,@ .ord" + v + "@ .tags li" + v + "@ .t-cover .kicker,@ .t-section .sec-label" + v];
  }
  /* 나머지 장면 공통 꾸밈(키 · 문서 칸): 새 겉을 해치지 않는 것만 */
  var COMMON = [
    R([".qa", ".exp:not(.edit)"], "background:var(--card);color:var(--ink)"),
    R([".doc-from"], "color:var(--muted)")
  ];
  function M(body) { return K.mask(body); }

  function fam(o, pals) {
    o.palettes = pals;
    o.vars = Object.assign({}, pals[0].vars);
    F.push(o);
  }

  /* ================= 발표·연수 ================= */

  /* ---- 1. 키노트 여백: 큰 여백과 거대한 숫자 (겉: 괘선 면) ----
     고유 꾸밈: 가는 세로줄 + 제목 밑 짧은 막대 + 굵은 숫자. 표지 무늬는 가는 세로줄과 큰 숫자 1 */
  var K_ONE = "<path d='M232 330L392 250V720H306V366L232 392z'/>";
  var K_LINES = "<path d='M150 0h4v900h-4zM520 0h2v900h-2z'/><path d='M150 780h220v12H150z'/>";
  fam({
    id: "fm-pres-1", pack: "07", sub: "pres", name: "키노트 여백",
    desc: "넓은 여백, 가는 세로줄, 화면을 채우는 거대한 숫자. 한 장에 한 메시지만 던지는 발표·연수에 맞습니다.",
    fonts: { display: "suit", body: "pretendard" }, titleWeight: 700, radius: 4,
    css: COMMON.concat([
      "@ .deco::before{content:'';position:absolute;left:96px;top:0;bottom:0;width:1px;background:var(--line)}",
      "@ .eyebrow{letter-spacing:.22em;color:var(--muted);font-weight:600}",
      "@ .slide .title{letter-spacing:-.035em}",
      "@ .title::after{content:'';display:block;width:76px;height:8px;margin-top:14px;background:var(--accent)}",
      "@ ul.pts li::before{left:0;top:.8em;width:24px;height:4px;border-radius:0}",
      "@ .num{border-top:2px solid var(--ink)}@ .num b{font-weight:800;letter-spacing:-.05em}",
      "@ .tbl thead th{background:none;color:var(--ink);border-bottom:3px solid var(--ink)}@ .tbl tbody tr:nth-child(even){background:none}",
      "@ figure.ph img{border-radius:0;box-shadow:none}"
    ], K.skin({ surface: "rule", band: "solid" }),
    [R(K.BOX, "border-radius:0"), "@ .slide .side.right{border-top-color:var(--accent2)}"],
    corners(4),
    K.cover(), K.panel("cover", "background:var(--accent);" + M(K_ONE), "background:var(--ink);opacity:.5;" + M(K_LINES)),
    K.section(), K.panel("section", "background:var(--accent-ink);opacity:.22;" + M(K_ONE)),
    K.finale(), K.panel("finale", "background:var(--accent);" + M(K_ONE), "background:var(--ink);opacity:.5;" + M(K_LINES)))
  }, toned([
    P("순백 주황", "#ffffff", "#111111", "#e2381f", "#1d4ed8", "#ffe27a"),
    P("코발트", "#fbfcff", "#0b1530", "#1f4fd8", "#e8590c", "#cfe0ff"),
    P("에메랄드", "#f7fdfa", "#0c2a22", "#0f8a63", "#d9480f", "#c3f0dc"),
    P("일출", "#fffaf5", "#2a1608", "#e8590c", "#1c7ed6", "#ffd8a8"),
    P("자주", "#fdf8fb", "#2b0f22", "#b0206f", "#0b7285", "#ffd1e8"),
    P("회청", "#f4f6f8", "#1e2630", "#3b5b7a", "#c92a2a", "#d3e4f5"),
    P("올리브", "#fafaf3", "#24270f", "#5f7a10", "#c2255c", "#e6f0a8"),
    P("겨자", "#ffffff", "#181818", "#a56f00", "#d6336c", "#ffe066"),
    P("검정 무대", "#111317", "#f5f5f2", "#ff6b4a", "#5cc8ff", "#6a4a00"),
    P("남색 밤", "#0f1b3d", "#f1f4ff", "#ffcc4d", "#6fd0ff", "#5a4400")
  ]));

  /* ---- 2. 컨설팅 보고서: 머리띠 · 제목 밑 괘선 · 위 선이 굵은 각진 칸 (겉: 올린 면) ----
     참고\시안-템플릿\고친코드\redesign-sample.js 의 본보기와 같은 결과(무늬는 704 × 900 그림) */
  function M704(body) { return K.mask(body, "0 0 704 900"); }
  var BARS = "<path d='M120 700h92V560h-92zM250 700h92V470h-92zM380 700h92V360h-92zM510 700h92V230h-92z'/><path d='M90 716h544v10H90z'/>";
  var TREND = "<path d='M166 500L296 410L426 300L556 170' fill='none' stroke='#000' stroke-width='10' stroke-linecap='round' stroke-linejoin='round'/><circle cx='166' cy='500' r='15'/><circle cx='296' cy='410' r='15'/><circle cx='426' cy='300' r='15'/><circle cx='556' cy='170' r='15'/>";
  fam({
    id: "fm-pres-2", pack: "07", sub: "pres", name: "컨설팅 보고서",
    desc: "위쪽 머리띠와 굵은 한 줄 제목, 번호 붙은 각진 칸. 현황 분석·연수 결과 보고에 맞는 보고서 모양입니다.",
    fonts: { display: "noto", body: "plex" }, titleWeight: 800, radius: 2,
    css: COMMON.concat([
      "@ .deco::before{content:'';position:absolute;left:0;right:0;top:0;height:20px;background:var(--accent);box-shadow:0 6px 0 var(--accent2)}",
      "@ .eyebrow{color:var(--accent-text);font-weight:800;border-left:6px solid var(--accent2);letter-spacing:.06em}",
      "@ ul.pts li::before{width:12px;height:12px;border-radius:0;top:.6em}",
      "@ .num{border:1px solid var(--line);border-top:8px solid var(--ink);background:var(--card);border-radius:2px}",
      "@ .num:first-child,@ .num.hl{border-top-color:var(--accent2)}",
      "@ .tbl thead th{background:var(--ink);color:var(--sheet);border-radius:0}@ .tbl{border-top:0}",
      "@ .tbl th,@ .tbl td{border-bottom:1px solid var(--line)}@ .tbl tbody tr:nth-child(even){background:var(--card)}",
      "@ figure.ph img{border-radius:2px}",
      "@ .title::after{content:\"\";display:block;height:3px;margin-top:16px;background:var(--ink)}",
      "@ .t-cover .title::after,@ .t-section .title::after,@ .t-finale .title::after{display:none}"
    ], K.skin({ surface: "raised", band: "solid" }),
    [R(K.BOX, "border-radius:2px;border-top:6px solid var(--accent)"), "@ .slide .side.right{border-top-color:var(--accent2)}"],
    corners(2),
    K.cover(), K.panel("cover", "background:var(--accent);opacity:.9;" + M704(BARS), "background:var(--accent2);" + M704(TREND)),
    K.section(), K.panel("section", "background:var(--accent-ink);opacity:.2;" + M704(BARS)),
    K.finale(), K.panel("finale", "background:var(--accent);opacity:.9;" + M704(BARS), "background:var(--accent2);" + M704(TREND)))
  }, toned([
    P("컨설팅 남색", "#ffffff", "#1b2433", "#14306b", "#0e8a7d", "#ffe27a"),
    P("딥그린", "#fbfdfb", "#17261f", "#0e5e45", "#b7791f", "#d4f0e2"),
    P("버건디", "#fffcfb", "#2a1517", "#8a1c2b", "#1f5f8b", "#ffd9dd"),
    P("슬레이트", "#f8f9fb", "#20262e", "#3d4a5c", "#d9480f", "#dde5ee"),
    P("틸", "#f8fcfc", "#112a2d", "#0b7285", "#c2255c", "#c5f0f5"),
    P("금 먹", "#fdfcf8", "#1c1a12", "#8a6a00", "#7a1e1e", "#f6e7a8"),
    P("보라", "#fbf9ff", "#1d1530", "#5a31b8", "#d9480f", "#e4d9ff"),
    P("산호", "#fffaf9", "#2b1a18", "#c0392b", "#1a5276", "#ffd9d2"),
    P("야간 보고", "#141c2b", "#eef2fa", "#5aa0ff", "#ffb347", "#5c4700"),
    P("흑연", "#1d1f23", "#f1f1ee", "#4cc9a8", "#ff8c69", "#5b4a00")
  ]));

  /* ---- 3. 다크 스테이지: 무대 조명과 빛무리 (겉: 선 면, 어두운 바탕에서 또렷한 테두리) ----
     고유 꾸밈: 위에서 내려오는 조명 한 줄기 + 제목 밑 빛 막대. 표지 무늬는 스포트라이트 원뿔과 무대 바닥 */
  var S_BEAM = "<path d='M290 0h60l210 650H80z'/>";
  var S_FLOOR = "<ellipse cx='320' cy='690' rx='250' ry='52'/><ellipse cx='320' cy='690' rx='170' ry='30' fill='none' stroke='#000' stroke-width='8'/>";
  fam({
    id: "fm-pres-3", pack: "07", sub: "pres", name: "다크 스테이지",
    desc: "어두운 무대 위로 스포트라이트가 비치고 제목이 빛납니다. 강연·연수 오프닝과 큰 화면 발표에 맞습니다.",
    fonts: { display: "wanted", body: "pretendard" }, titleWeight: 800, radius: 16,
    css: COMMON.concat([
      "@ .slide{background-image:radial-gradient(ellipse 62% 72% at 80% -10%,var(--accent-soft),transparent 72%),radial-gradient(ellipse 90% 42% at 50% 118%,var(--accent-soft),transparent 72%)}",
      "@ .deco::before{content:'';position:absolute;top:-60px;left:62%;width:560px;height:1100px;background:linear-gradient(180deg,rgba(255,255,255,.07),transparent 78%);clip-path:polygon(38% 0,62% 0,100% 100%,0 100%);transform:rotate(15deg);transform-origin:50% 0}",
      "@ .title::after{content:'';display:block;width:140px;height:5px;margin-top:14px;background:var(--accent);box-shadow:0 0 22px 2px var(--accent);border-radius:3px}",
      "@ ul.pts li::before{border-radius:50%;box-shadow:0 0 14px var(--accent)}"
    ], K.skin({ surface: "outline", band: "solid" }),
    [R(K.BOX, "border-radius:16px;border-color:var(--line)"), "@ .slide .side.right{border-top-color:var(--accent2)}"],
    corners(16, true),
    K.cover(), K.panel("cover", "background:var(--accent);opacity:.4;" + M(S_BEAM), "background:var(--accent);" + M(S_FLOOR)),
    K.section(), K.panel("section", "background:var(--accent-ink);opacity:.22;" + M(S_BEAM), "background:var(--accent-ink);opacity:.22;" + M(S_FLOOR)),
    K.finale(), K.panel("finale", "background:var(--accent);opacity:.4;" + M(S_BEAM), "background:var(--accent);" + M(S_FLOOR)))
  }, toned([
    P("무대 앰버", "#120f0b", "#f8f1e4", "#ffb62e", "#ff6b6b", "#5c4300"),
    P("시안 조명", "#0b1520", "#e8f6fb", "#35d0ff", "#ff7ab8", "#0b4a63"),
    P("마젠타 스포트", "#170c1c", "#f9eefc", "#ff4fd8", "#ffd24d", "#6b1a5c"),
    P("에메랄드 쇼", "#09160f", "#eafaf0", "#3ee08f", "#ffb84d", "#0d5b35"),
    P("블루 아워", "#0a1030", "#eef1ff", "#6c8bff", "#ffcf5c", "#2a3f9a"),
    P("레드 커튼", "#1a0b0d", "#fff0ee", "#ff4d4d", "#ffc857", "#6a1b1b"),
    P("바이올렛", "#130c24", "#f3eeff", "#a678ff", "#5ef0c8", "#3d2a7a"),
    P("은빛 조명", "#181a1e", "#f4f5f7", "#d6dbe3", "#ff9f43", "#4a5160"),
    P("백색 조명", "#f4f6fa", "#14181f", "#2f5bd6", "#e8590c", "#d5e0ff"),
    P("크림 조명", "#fbf6ec", "#2a1f12", "#c2570c", "#1f6f8b", "#ffe3b0")
  ]));

  /* ================= 학부모 설명회 ================= */

  /* ---- 4. 가정통신문: 이중선 테두리 · 이중 괘선 제목 · ※ 표시 · 직인 (겉: 선 면, 모서리 0) ----
     고유 꾸밈: 이중선 틀 + 머리 칸 + 제목 밑 이중선 + ※ 글머리. 표지 무늬는 공문 한 장과 직인 */
  var P_DOC = "<path d='M110 130h420v620H110z' fill='none' stroke='#000' stroke-width='8'/><path d='M110 130h420v90H110z'/><path d='M160 290h320v10H160zM160 340h320v10H160zM160 390h250v10H160zM160 440h320v10H160zM160 490h200v10H160z'/>";
  var P_SEAL = "<circle cx='410' cy='640' r='74' fill='none' stroke='#000' stroke-width='9'/><circle cx='410' cy='640' r='54' fill='none' stroke='#000' stroke-width='5'/><path d='M388 612h44v10h-44zM388 636h44v10h-44zM388 660h44v10h-44z'/>";
  fam({
    id: "fm-parent-1", pack: "07", sub: "parent", name: "가정통신문",
    desc: "이중선 테두리와 머리 칸, ※ 표시, 마무리의 직인. 공문 같은 믿음직한 설명회 자료에 맞습니다.",
    fonts: { display: "gowunbatang", body: "noto" }, titleWeight: 700, radius: 0,
    css: COMMON.concat([
      "@ .slide{background-image:repeating-linear-gradient(0deg,transparent 0 47px,rgba(0,0,0,.05) 47px 48px)}",
      "@ .deco::before{content:'';position:absolute;inset:22px;border:6px double var(--accent)}",
      "@ .eyebrow{color:var(--accent-text)}",
      "@ .title::after{content:'';display:block;height:8px;margin-top:12px;border-top:3px solid var(--ink);border-bottom:1px solid var(--ink)}",
      "@ ul.pts:not(.goals) li::before{content:'※';left:0;top:.1em;width:auto;height:auto;background:none;color:var(--accent-text);font-size:30px;line-height:1.3;border-radius:0}",
      "@ .tbl{border-collapse:collapse;border:3px solid var(--ink)}@ .tbl th,@ .tbl td{border:1.5px solid var(--ink)}@ .tbl thead th{border-radius:0}",
      "@ .num{border:2px solid var(--ink);border-top:10px solid var(--accent);background:var(--card)}@ .num:first-child,@ .num.hl{border-top-color:var(--accent2)}",
      "@ figure.ph img{border-radius:0;box-shadow:none}"
    ], K.skin({ surface: "outline", band: "solid" }),
    [R(K.BOX, "border-radius:0"), "@ .slide .side.right{border-top-color:var(--accent2)}@ .opt-col.rec{border:4px double var(--accent)}"],
    corners(0),
    K.cover(), K.panel("cover", "background:var(--accent);" + M(P_DOC), "background:var(--accent2);" + M(P_SEAL)),
    K.section(), K.panel("section", "background:var(--accent-ink);opacity:.25;" + M(P_DOC)),
    K.finale(), K.panel("finale", "background:var(--accent);" + M(P_DOC), "background:var(--accent2);" + M(P_SEAL)))
  }, toned([
    P("학교 남색", "#fffefa", "#20243a", "#223d8f", "#c0392b", "#ffe9a0"),
    P("새싹 녹색", "#fbfff6", "#1e3320", "#2f7d32", "#d9480f", "#dcf5b8"),
    P("분홍 안내", "#fff8f8", "#3a1f26", "#c2456b", "#2b7a8a", "#ffd9e3"),
    P("하늘 안내", "#f5fbff", "#17304a", "#1971c2", "#e8590c", "#cfe9ff"),
    P("노랑 공지", "#fffcee", "#35300f", "#a67c00", "#1c7ed6", "#fff0a0"),
    P("보라 공문", "#fbf8ff", "#2a1d44", "#6741d9", "#d6336c", "#e5dcff"),
    P("갈색 편지", "#fbf5ec", "#3a2815", "#8a4f1d", "#1f6f8b", "#f3dfbf"),
    P("회색 공문", "#f6f6f4", "#232323", "#4a4f57", "#c92a2a", "#dcdcd6"),
    P("밤 공지", "#1c2438", "#f2f4fb", "#8fb4ff", "#ffb86b", "#4a3d00"),
    P("먹물 공지", "#222222", "#f6f1e7", "#f2c14e", "#ff8a80", "#5a4500")
  ]));

  /* ---- 5. 따뜻한 안내판: 매달린 둥근 간판과 알약 제목 (겉: 눌린 그림자, 모서리 28) ----
     고유 꾸밈: 둥근 안내판 틀 + 줄에 매달린 간판 + 알약 제목. 표지 무늬는 줄에 매달린 둥근 간판 */
  var W_SIGN = "<path d='M220 0v160M420 0v160' stroke='#000' stroke-width='10' fill='none'/><rect x='90' y='150' width='460' height='580' rx='70' fill='none' stroke='#000' stroke-width='16'/><circle cx='320' cy='350' r='96'/>";
  var W_LINES = "<rect x='170' y='500' width='300' height='28' rx='14'/><rect x='210' y='560' width='220' height='28' rx='14'/><rect x='240' y='620' width='160' height='28' rx='14'/>";
  fam({
    id: "fm-parent-2", pack: "07", sub: "parent", name: "따뜻한 안내판",
    desc: "줄에 매달린 둥근 간판, 알약 모양 제목, 도톰한 카드. 학부모를 맞이하는 포근한 설명회에 맞습니다.",
    fonts: { display: "sunflower", body: "pretendard" }, titleWeight: 400, radius: 28,
    css: COMMON.concat([
      "@ .slide{background-image:radial-gradient(circle at 6% 14%,var(--accent-soft) 0 170px,transparent 171px),radial-gradient(circle at 97% 94%,var(--accent-soft) 0 230px,transparent 231px)}",
      "@ .deco::before{content:'';position:absolute;inset:30px;border-radius:28px;background:var(--card);box-shadow:0 8px 0 var(--line);opacity:.5}",
      "@ .deco::after{content:'';position:absolute;left:50%;top:0;width:420px;height:34px;margin-left:-210px;background:linear-gradient(var(--ink),var(--ink)) 0 0/6px 100% no-repeat,linear-gradient(var(--ink),var(--ink)) 100% 0/6px 100% no-repeat}",
      "@ .slide:not(.t-cover):not(.t-section):not(.t-finale) .title{align-self:flex-start;background:var(--accent);color:var(--accent-ink);border-radius:44px;box-shadow:0 0 0 8px var(--accent)}",
      "@ ul.pts li::before{border-radius:50%;width:20px;height:20px;top:.5em;box-shadow:0 0 0 6px var(--accent-soft)}",
      "@ .num{background:var(--card);border:3px solid var(--ink);border-radius:28px;box-shadow:6px 6px 0 var(--accent)}@ .num:first-child,@ .num.hl{border-color:var(--ink)}",
      "@ figure.ph img{border-radius:28px}"
    ], K.skin({ surface: "pop", band: "solid" }),
    [R(K.BOX, "border-radius:28px;box-shadow:6px 6px 0 var(--accent)"), "@ .slide .side.right{box-shadow:6px 6px 0 var(--accent2)}@ .slide .side,@ .slide .side.right{border-top:3px solid var(--ink)}"],
    corners(28, true), ["@ .opt,@ .ord{border-radius:999px}"],
    K.cover(), K.panel("cover", "background:var(--accent);" + M(W_SIGN + W_LINES)),
    K.section(), K.panel("section", "background:var(--accent-ink);opacity:.22;" + M(W_SIGN + W_LINES)),
    K.finale(), K.panel("finale", "background:var(--accent);" + M(W_SIGN + W_LINES)))
  }, toned([
    P("살구", "#fff5ea", "#4a2a12", "#e8731f", "#1c8a7a", "#ffd8a8"),
    P("복숭아", "#fff2ef", "#4a2020", "#e0556b", "#2e8b9a", "#ffd0d6"),
    P("버터", "#fffbe6", "#3d3410", "#c99700", "#d6336c", "#fff0a0"),
    P("민트", "#effcf6", "#123a2e", "#12a37a", "#e8590c", "#c3f2de"),
    P("하늘 구름", "#eef7ff", "#16324f", "#2f8ae0", "#f08c00", "#cde7ff"),
    P("라벤더", "#f6f1ff", "#2e2050", "#8156e0", "#e64980", "#e6dbff"),
    P("토마토", "#fff3f0", "#4a1c14", "#d9472b", "#2b8a5f", "#ffd5cc"),
    P("연두 잔디", "#f4fbe9", "#24380f", "#5c9e1e", "#e8590c", "#e2f5b8"),
    P("저녁 노을", "#3b2233", "#fff1e8", "#ffb26b", "#ff7a9c", "#6d4a00"),
    P("밤 숲", "#1f3a35", "#f1f7ee", "#ffd166", "#ff9aa2", "#5c4a00")
  ]));

  /* ---- 6. 일정 달력: 고리 달력 머리와 모눈 (겉: 올린 면, 모서리 4) — 합친 디자인(고르기 목록에서 빠짐) ----
     고유 꾸밈: 위쪽 고리 머리 + 100px 모눈 + 제목 밑 날짜 칸 막대. 표지 무늬는 달력 한 장 */
  var C_PAGE = "<path d='M110 150h420v610H110z' fill='none' stroke='#000' stroke-width='8'/><path d='M110 150h420v110H110z'/><circle cx='210' cy='150' r='18'/><circle cx='430' cy='150' r='18'/>";
  var C_DAYS = (function () { var d = "", r, c; for (r = 0; r < 4; r++) for (c = 0; c < 4; c++) d += "<rect x='" + (150 + c * 90) + "' y='" + (310 + r * 100) + "' width='60' height='60' rx='4'/>"; return d; })();
  var C_MARK = "<circle cx='330' cy='540' r='46' fill='none' stroke='#000' stroke-width='9'/>";
  fam({
    id: "fm-parent-3", pack: "07", sub: "parent", name: "일정 달력",
    desc: "고리 달린 달력 머리, 100px 모눈, 날짜 칸과 접힌 모서리. 학사 일정·연간 계획을 안내하는 설명회에 맞습니다.",
    fonts: { display: "nanumgothic", body: "nanumgothic" }, titleWeight: 800, radius: 4,
    css: COMMON.concat([
      "@ .slide{background-image:linear-gradient(rgba(0,0,0,.05) 1px,transparent 1px),linear-gradient(90deg,rgba(0,0,0,.05) 1px,transparent 1px);background-size:100px 100px;background-position:0 0}",
      "@ .deco::before{content:'';position:absolute;left:0;right:0;top:0;height:62px;background:radial-gradient(circle 10px at 50% 50%,var(--sheet) 0 9px,transparent 10px) 0 0/90px 62px repeat-x,var(--accent)}",
      "@ .ch-tab{color:var(--accent-ink)}",
      "@ .title::after{content:'';display:block;height:10px;margin-top:14px;background:repeating-linear-gradient(90deg,var(--accent) 0 100px,transparent 100px 110px)}",
      "@ ul.pts li::before{width:18px;height:18px;border-radius:50%;background:none;border:4px solid var(--accent);top:.5em}",
      "@ .tline .row{border-left:10px solid var(--accent);border-radius:4px;background:var(--card)}@ .tline .row.hl{border-left-color:var(--accent2)}",
      "@ .tline .row > b{color:var(--accent-text)}@ .tline .row.hl > b{color:var(--accent2)}",
      "@ .num{border:2px solid var(--ink);border-top:14px solid var(--accent);background:var(--card)}@ .num:first-child,@ .num.hl{border-top-color:var(--accent2)}",
      "@ figure.ph img{border-radius:4px}"
    ], K.skin({ surface: "raised", band: "solid" }),
    [R(K.BOX, "border-radius:4px"), "@ .slide .side.right{border-top-color:var(--accent2)}"],
    corners(4),
    K.cover(), K.panel("cover", "background:var(--accent);" + M(C_PAGE), "background:var(--ink);opacity:.6;" + M(C_DAYS + C_MARK)),
    K.section(), K.panel("section", "background:var(--accent-ink);opacity:.25;" + M(C_PAGE + C_DAYS)),
    K.finale(), K.panel("finale", "background:var(--accent);" + M(C_PAGE), "background:var(--ink);opacity:.6;" + M(C_DAYS + C_MARK)))
  }, toned([
    P("달력 빨강", "#fffefc", "#25211f", "#d93636", "#1f6fa8", "#ffe9a8"),
    P("달력 파랑", "#fbfdff", "#172338", "#1f5fbf", "#e8590c", "#d3e5ff"),
    P("달력 초록", "#fbfef9", "#19301f", "#2b8a3e", "#d6336c", "#d8f5c8"),
    P("달력 주황", "#fffaf3", "#33210f", "#e8710a", "#1c7ed6", "#ffdfae"),
    P("달력 보라", "#fcf9ff", "#271a42", "#7048d6", "#e8590c", "#e7dcff"),
    P("달력 청록", "#f6fdfd", "#0f2c30", "#0c8599", "#d9480f", "#c5f0f5"),
    P("달력 분홍", "#fff8fa", "#3d1a28", "#d6336c", "#2b7a8a", "#ffd6e4"),
    P("달력 흑백", "#f9f9f7", "#1a1a1a", "#333a45", "#d9480f", "#e8e8e0"),
    P("야간 달력", "#1b2233", "#f1f4fb", "#ff6b6b", "#4dd4ac", "#5a4a00"),
    P("칠판 달력", "#20382f", "#f2f4ea", "#ffd43b", "#ff9e9e", "#5c4a00")
  ]));

  /* ================= 진로·특강 ================= */

  /* ---- 7. 로드맵 길: 굽이진 길과 이정표 점선 (겉: 괘선 면, 위 선이 점선, 모서리 18) ----
     고유 꾸밈: 점선 이정표 + 지도 핀 제목 + 점선 연결 글머리. 표지 무늬는 굽이진 길과 가운데 점선 */
  var ROAD = "<path d='M-20 900C250 790 90 590 300 480S560 260 430 -20' fill='none' stroke='#000' stroke-width='96' stroke-linecap='round'/>";
  var ROAD_D = "<path d='M-20 900C250 790 90 590 300 480S560 260 430 -20' fill='none' stroke='#000' stroke-width='6' stroke-dasharray='30 26'/><circle cx='430' cy='110' r='24'/>";
  fam({
    id: "fm-career-1", pack: "07", sub: "career", name: "로드맵 길",
    desc: "아래쪽 굽이진 길, 지도 핀 제목, 점선으로 이어진 이정표. 진로 설계·성장 단계를 보여 주는 특강에 맞습니다.",
    fonts: { display: "dohyeon", body: "pretendard" }, titleWeight: 400, radius: 18,
    css: COMMON.concat([
      "@ .title::before{content:'';display:inline-block;width:.5em;height:.5em;margin-right:.35em;border-radius:50% 50% 50% 0;background:var(--accent2);transform:rotate(-45deg);vertical-align:.05em}",
      "@ ul.pts li::before{left:2px;top:.45em;width:22px;height:22px;border-radius:50%;background:var(--sheet);border:5px solid var(--accent)}",
      "@ ul.pts li:not(:last-child)::after{content:'';position:absolute;left:11px;top:calc(.45em + 26px);bottom:-17px;border-left:4px dashed var(--accent)}",
      "@ .tline .row{border-top:3px dashed var(--accent)}@ .tline .row.hl{border-top-color:var(--accent2)}",
      "@ .num{border-top:0;border-bottom:6px dashed var(--accent)}@ .num:first-child,@ .num.hl{border-bottom-color:var(--accent2)}",
      "@ .key:not(.key-line){border-left-style:dashed}"
    ], K.skin({ surface: "rule", band: "solid" }),
    [R(K.BOX, "border-top:5px dashed var(--accent);border-radius:0 0 18px 18px"), "@ .slide .side.right{border-top-color:var(--accent2)}@ .slide .side{border-top-style:dashed}@ .slide.v-flow-h .flow li{border-top-style:dashed}"],
    corners(18, true),
    K.cover(), K.panel("cover", "background:var(--sheet);" + M(ROAD_D), "background:var(--accent);opacity:.9;" + M(ROAD)),
    K.section(), K.panel("section", "background:var(--accent-ink);opacity:.22;" + M(ROAD)),
    K.finale(), K.panel("finale", "background:var(--sheet);" + M(ROAD_D), "background:var(--accent);opacity:.9;" + M(ROAD)))
  }, toned([
    P("청록 길", "#f7fbfb", "#123036", "#0c8a8f", "#e8590c", "#c9f0ee"),
    P("남색 이정표", "#f8faff", "#15244a", "#2b4fbf", "#e8890c", "#d6e2ff"),
    P("초록 숲길", "#f8fcf3", "#1d3320", "#3a8a2e", "#d6336c", "#dcf3b8"),
    P("노을길", "#fffaf4", "#3a1f0a", "#e8590c", "#1c6fa8", "#ffd9b0"),
    P("붉은 길", "#fff8f6", "#3d1713", "#cc3a2b", "#1f7a6f", "#ffd6cf"),
    P("보라 항로", "#faf8ff", "#261a44", "#6a3fd0", "#e58a00", "#e4dbff"),
    P("모래 길", "#fbf6ec", "#3a2c18", "#a0701c", "#1b6f8e", "#f3e2b8"),
    P("아스팔트", "#f4f5f6", "#1d2126", "#3f4a57", "#e8590c", "#dfe4ea"),
    P("야간 주행", "#14202b", "#eef6fb", "#4cc2ff", "#ffb347", "#4a3d00"),
    P("새벽 도로", "#261a33", "#f7f0ff", "#ff9d5c", "#6fe0d0", "#5c3a00")
  ]));

  /* ---- 8. 명함 이력서: 명함 카드와 이력서 띠 (겉: 눌린 그림자 — 옅은 선, 왼쪽 굵은 띠, 모서리 4) — 합친 디자인 ----
     고유 꾸밈: 왼쪽 구멍 뚫린 띠 + 제목 밑 짧은 막대 + 카드 왼쪽 굵은 선. 표지 무늬는 명함 한 장 */
  var B_CARD = "<rect x='90' y='230' width='460' height='300' rx='10' fill='none' stroke='#000' stroke-width='9'/><rect x='90' y='230' width='36' height='300'/><path d='M190 320h280v14H190zM190 380h200v12H190zM190 440h240v12H190z'/>";
  var B_FACE = "<circle cx='430' cy='650' r='58'/><path d='M120 720h300v12H120zM120 760h220v12H120z'/>";
  fam({
    id: "fm-career-2", pack: "07", sub: "career", name: "명함 이력서",
    desc: "표지는 책상 위 명함 한 장, 본문은 왼쪽 띠가 있는 이력서 종이. 직업 소개·멘토 특강에 맞습니다.",
    fonts: { display: "hahmlet", body: "suit" }, titleWeight: 700, radius: 4,
    css: COMMON.concat([
      "@ .deco::before{content:'';position:absolute;left:0;top:0;bottom:0;width:56px;background:radial-gradient(circle,var(--sheet) 0 8px,transparent 9px) center 56px/100% 120px repeat-y,var(--accent)}",
      "@ .title::after{content:'';display:block;height:6px;margin-top:14px;background:linear-gradient(var(--accent),var(--accent)) 0 0/110px 100% no-repeat,var(--line)}",
      "@ ul.pts li::before{width:16px;height:16px;border-radius:50%;top:.5em}",
      "@ .num{background:var(--card);border:1px solid var(--line);border-top:0;border-left:10px solid var(--accent);border-radius:4px;box-shadow:6px 6px 0 var(--line)}@ .num:first-child,@ .num.hl{border-left-color:var(--accent2)}",
      "@ .tbl thead th{background:var(--ink);color:var(--sheet);border-radius:0}@ .tbl tbody th{background:var(--accent-soft)}",
      "@ figure.ph img{border-radius:4px}"
    ], K.skin({ surface: "pop", band: "solid" }),
    [R(K.BOX, "border:1px solid var(--line);border-left:12px solid var(--accent);border-radius:4px;box-shadow:7px 7px 0 var(--line)"),
      R(K.BOX.map(function (b) { return b + ":nth-child(even)"; }), "border-left-color:var(--accent2)"),
      "@ .slide .side{border-top:1px solid var(--line)}@ .slide .side.right{border-left-color:var(--accent2)}@ .slide .ask-c{border-top:10px solid var(--accent)}@ .slide.v-flow-h .flow li{border-top:1px solid var(--line)}"],
    corners(4),
    K.cover(), K.panel("cover", "background:var(--accent);" + M(B_CARD), "background:var(--accent2);" + M(B_FACE)),
    K.section(), K.panel("section", "background:var(--accent-ink);opacity:.22;" + M(B_CARD)),
    K.finale(), K.panel("finale", "background:var(--accent);" + M(B_CARD), "background:var(--accent2);" + M(B_FACE)))
  }, toned([
    P("명함 흰색", "#ffffff", "#1c1f26", "#1d4ed8", "#e8590c", "#d9e4ff"),
    P("명함 크림", "#fbf7ee", "#2b2316", "#8a5a12", "#1f6f8b", "#f3e0b5"),
    P("명함 먹", "#f5f5f5", "#111111", "#2d2d2d", "#c92a2a", "#e0e0e0"),
    P("명함 청록", "#f4fbfa", "#0f2d2b", "#0b7a73", "#d6336c", "#c3efe9"),
    P("명함 와인", "#fcf6f6", "#2f1318", "#8e1b3a", "#1f6f8b", "#ffd5de"),
    P("명함 숲", "#f6faf4", "#17301d", "#2f7a3a", "#c2570c", "#d3efc3"),
    P("명함 하늘", "#f3f9ff", "#12293f", "#1f78c8", "#e8890c", "#cde6ff"),
    P("명함 금박", "#fffdf5", "#2a2410", "#9a7500", "#1d4ed8", "#fbe9a0"),
    P("명함 심야", "#161b27", "#f2f4fa", "#6ea8ff", "#ffc857", "#4a3d00"),
    P("에스프레소", "#2a1f1a", "#f7eee6", "#e8b04a", "#8ed1c4", "#5a4200")
  ]));

  /* ---- 9. 별자리: 별 먼지와 별자리 선 (겉: 선 면 — 가는 선, 모서리 12) ----
     고유 꾸밈: 별 먼지(진하기 0.1) + 오른쪽 가장자리 별자리 선 + 제목 앞 별. 표지 무늬는 별자리 선과 큰 별 */
  function CON(groups) {
    var s = "<g fill='#000' stroke='#000' stroke-width='2.5' stroke-linejoin='round'>";
    groups.forEach(function (gr) {
      s += "<polyline fill='none' points='" + gr.map(function (p) { return p.join(","); }).join(" ") + "'/>";
      gr.forEach(function (p, i) { s += "<circle cx='" + p[0] + "' cy='" + p[1] + "' r='" + (i % 2 ? 7 : 10) + "'/>"; });
    });
    return s + "</g>";
  }
  var SPARK_LINE = "polygon(0 45%,38% 45%,50% 0,62% 45%,100% 45%,100% 55%,62% 55%,50% 100%,38% 55%,0 55%)";
  var SPARK = "polygon(50% 0,60% 40%,100% 50%,60% 60%,50% 100%,40% 60%,0 50%,40% 40%)";
  var CON_S = CON([[[1548, 90], [1520, 230], [1566, 360], [1530, 500], [1562, 640], [1528, 780]]]);
  var CON_B = CON([[[110, 150], [240, 230], [170, 380], [290, 470], [190, 610]], [[360, 90], [480, 170], [570, 110], [600, 260]], [[330, 690], [450, 760], [390, 850], [560, 820]]]);
  var BIG_STAR = "<path d='M320 330L350 420L440 450L350 480L320 570L290 480L200 450L290 420z'/>";
  var DUST = "radial-gradient(circle,var(--ink) 0 1.3px,transparent 2px) 20px 30px/130px 130px,radial-gradient(circle,var(--ink) 0 2px,transparent 3px) 90px 140px/230px 230px,radial-gradient(circle,var(--ink) 0 1px,transparent 1.6px) 60px 80px/70px 90px";
  fam({
    id: "fm-career-3", pack: "07", sub: "career", name: "별자리",
    desc: "별 먼지가 깔린 밤하늘, 별자리 선과 모서리 별로 이어 붙인 카드. 꿈·진로를 이야기하는 특강에 맞습니다.",
    fonts: { display: "kopubbatang", body: "noto" }, titleWeight: 700, radius: 12,
    css: COMMON.concat([
      "@ .slide{background-image:radial-gradient(ellipse 70% 60% at 88% 0%,var(--accent-soft),transparent 70%)}",
      "@ .deco::before{content:'';position:absolute;inset:0;background:" + DUST + ";opacity:.1}",
      "@ .deco::after{content:'';position:absolute;inset:0;background:var(--accent);opacity:.5;" + K.mask(CON_S, "0 0 1600 900") + "}",
      "@ .title::after{content:'';display:block;width:44px;height:14px;margin-top:14px;background:var(--accent);clip-path:"+SPARK_LINE+"}",
      "@ ul.pts li::before{width:22px;height:22px;top:.38em;border-radius:0;clip-path:" + SPARK + "}",
      "@ .num{border-top:2px dotted var(--accent)}@ .num:first-child,@ .num.hl{border-top-color:var(--accent2)}",
      "@ .tline .row{border-top:1px dashed var(--line)}"
    ], K.skin({ surface: "outline", band: "solid" }),
    [R(K.BOX, "border:1px solid var(--ink);border-radius:12px"), "@ .slide .side.right{border-top-color:var(--accent2)}"],
    corners(12, true),
    K.cover(), K.panel("cover", "background:var(--accent);" + M(CON_B), "background:var(--accent2);" + M(BIG_STAR)),
    K.section(), K.panel("section", "background:var(--accent-ink);opacity:.3;" + M(CON_B), "background:var(--accent-ink);opacity:.22;" + M(BIG_STAR)),
    K.finale(), K.panel("finale", "background:var(--accent);" + M(CON_B), "background:var(--accent2);" + M(BIG_STAR)))
  }, toned([
    P("북두칠성", "#0e1530", "#eef2ff", "#ffd86b", "#7fb8ff", "#5c4900"),
    P("오로라", "#0a1c1f", "#e9fbf5", "#4ff0c0", "#b18cff", "#0d5a45"),
    P("은하수", "#1a0f33", "#f4eeff", "#c79cff", "#ffd36b", "#4a2a80"),
    P("새벽 하늘", "#1d2540", "#fff3e8", "#ff9e7a", "#8ecbff", "#6a3a1a"),
    P("초록 별", "#0c1f17", "#ecf9ef", "#7be08b", "#ffd36b", "#1f5a2b"),
    P("붉은 별", "#200f16", "#fff0f2", "#ff7b8f", "#7fe0ff", "#6a1f2f"),
    P("청색 성운", "#08183a", "#eaf2ff", "#5fa8ff", "#ffb86b", "#1f3f8a"),
    P("달빛", "#202327", "#f6f4ec", "#e9dfb0", "#8fb8ff", "#5a5030"),
    P("낮별", "#f1f6ff", "#142040", "#2f55d4", "#e8890c", "#d6e4ff"),
    P("새벽 종이", "#fbf5ee", "#2a1f33", "#7a3fb8", "#d9480f", "#eadbf7")
  ]));
})(typeof window !== "undefined" ? window : globalThis);

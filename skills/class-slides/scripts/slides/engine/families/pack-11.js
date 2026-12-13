/* 디자인 묶음 11: 차분한 · 고급스러운 · 어두운 (디자인 9개 × 색 10가지) */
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
  /* 어두운 분류는 바탕이 모두 어두워야 한다 */
  function PD() {
    if (lum(arguments[1]) > 0.1) throw new Error("어두운 분류에 밝은 바탕: " + arguments[0]);
    return P.apply(null, arguments);
  }
  /* 색 10가지 모두에 새 색 체계(DeckKit.tone)를 씌운다 */
  function toned(list) { return list.map(function (p) { return { name: p.name, vars: K.tone(p.vars) }; }); }

  /* ---------- CSS 도우미 ---------- */
  function S(list) { return list.map(function (s) { return "@ " + s; }).join(","); }
  function R(list, body) { return S(list) + "{" + body + "}"; }
  function SV(s) { return "url('data:image/svg+xml," + encodeURIComponent(s) + "')"; }
  function MASK(s) { var u = SV(s); return "-webkit-mask:" + u + " 0 0/100% 100% no-repeat;mask:" + u + " 0 0/100% 100% no-repeat;"; }
  var MONO = "font-family:'IBM Plex Mono',var(--f-body),Consolas,monospace;";
  var BODYF = "font-family:var(--f-body);";

  /* 모든 디자인에 같은 공통 규칙: 답 상자, 구성비 막대의 흰 숫자 */
  var COMMON = [
    R([".qa", ".exp:not(.edit)"], "background:var(--card);color:var(--ink)"),
    R([".doc-from"], "color:var(--muted)"),
    R([".stack-bar .sb-seg b"], "background:rgba(0,0,0,.58);color:#fff;border-radius:8px")
  ];
  /* 디자인이 상자 바탕을 바꿔도 정답 보기는 늘 강조색 칠로 */
  var END = [
    R([".opt.ans", ".quiz.revealed .opt.ans"], "background:var(--accent);color:var(--accent-ink);border-color:var(--accent)")
  ];
  var BOXES = S(K.BOX);
  /* 모서리 값 하나를 상자 · 꼬리표 · 띠 · 보기에 같은 계열로 */
  function corners(r) {
    var v = r + "px";
    return BOXES + "{border-radius:" + v + "}" +
      "@ .cards .card::before,@ .key:not(.key-line),@ .key-chip,@ .opt,@ .ord,@ .tags li,@ .t-cover .kicker,@ .t-section .sec-label{border-radius:" + (r > 14 ? 14 : r) + "px}" +
      "@ .opt,@ .ord{border-radius:" + (r > 14 ? 14 : r) + "px}";
  }

  function fam(o, pals) {
    var tp = toned(pals);
    o.css = COMMON.concat(o.css, END);
    o.palettes = tp;
    o.vars = Object.assign({}, tp[0].vars);
    F.push(o);
  }

  /* 한 색 그림을 만드는 작은 도우미(무늬 칸 640 × 900) */
  function fan(cx, cy, from, to, step, len, w) {
    var d = "", a, x, y;
    for (a = from; a <= to; a += step) { x = cx + Math.cos(a * Math.PI / 180) * len; y = cy + Math.sin(a * Math.PI / 180) * len; d += "M" + cx + " " + cy + "L" + Math.round(x) + " " + Math.round(y); }
    return "<path d='" + d + "' fill='none' stroke='#000' stroke-width='" + w + "'/>";
  }

  /* ================= 차분한 ================= */

  /* ---- 1. 북유럽 여백: 가는 선 하나, 비워 둔 칸, 괘선 면 ---- */
  var NORD_RING = "<g fill='none' stroke='#000' stroke-width='3'><circle cx='320' cy='400' r='190'/><path d='M60 650H580'/></g><circle cx='478' cy='255' r='24'/><path d='M60 650h150v8H60z'/>";
  var NORD_TICKS = "<path d='M60 740h20v-3H60zM100 740h20v-3h-20zM140 740h20v-3h-20z'/>";
  fam({
    id: "fm-calm-1", pack: "11", sub: "calm", name: "북유럽 여백",
    desc: "넓은 여백과 가는 선 하나, 위쪽 괘선만 그은 상자가 조용히 놓이는 북유럽 미니멀. 생각하며 읽는 설명 수업에 맞습니다.",
    fonts: { display: "pretendard", body: "pretendard" }, titleWeight: 300, radius: 2,
    css: [
      /* 고유 꾸밈: 위 여백의 짧은 선 하나, 제목 밑 가는 괘선, 흐린 글자의 머리글 */
      "@ .deco::before{content:'';position:absolute;left:100px;top:44px;width:56px;height:2px;background:var(--accent)}",
      "@ .eyebrow{letter-spacing:.16em;color:var(--muted)}",
      "@ .title::after{content:'';display:block;width:72px;height:1px;background:var(--ink);margin-top:14px}"
    ].concat(
      K.skin({ surface: "rule", band: "soft" }),
      [BOXES + "{border-top-width:2px}", "@ .slide .side,@ .slide .ask-c{border-top-width:3px}", corners(2)],
      K.cover(), K.panel("cover", "background:var(--accent);" + K.mask(NORD_RING), "background:var(--ink);opacity:.5;" + K.mask(NORD_TICKS)),
      K.section(), K.panel("section", "background:var(--accent-ink);opacity:.4;" + K.mask(NORD_RING)),
      K.finale(), K.panel("finale", "background:var(--accent);" + K.mask(NORD_RING), "background:var(--ink);opacity:.5;" + K.mask(NORD_TICKS))
    )
  }, [
    P("안개 흰색", "#fbfbf9", "#1d2327", "#3f6f7a", "#b5543a", "#dfe9e6"),
    P("눈 쌓인 숲", "#f7f9f8", "#14231d", "#2f6b57", "#a8503a", "#d6eadf"),
    P("자작나무", "#faf8f4", "#26221c", "#8a6a3b", "#3d6a8a", "#efe3c8"),
    P("연보라 새벽", "#f8f7fb", "#25223a", "#5b50a3", "#b0476b", "#e2dcf5"),
    P("흐린 하늘", "#f3f5f8", "#1c2533", "#3d5f8a", "#c06a2b", "#d7e3f2"),
    P("분홍 모래", "#fbf6f4", "#33211f", "#b25a4a", "#3b6e78", "#f4d9d1"),
    P("이끼 돌", "#f4f6f1", "#232a1c", "#5d7a3a", "#8c4a6b", "#dfe9c9"),
    P("회색 노을", "#f6f4f3", "#2a2523", "#7a5c52", "#3f6b7a", "#eadbd5"),
    P("밤 안개", "#1b2229", "#e9eef0", "#8fc1cf", "#e8a77a", "#3d5560"),
    P("깊은 숲", "#17221d", "#ecf1ec", "#9ccaa8", "#e3b07a", "#36503f")
  ]);

  /* ---- 2. 모래 언덕: 돌처럼 둥근 상자, 낮은 언덕, 아치 ---- */
  var DUNE_SOFT = "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1600 300' preserveAspectRatio='none'><path fill-opacity='.55' d='M0 150C250 40 470 200 760 120S1240 20 1600 130V300H0Z'/><path d='M0 220C300 150 600 260 900 200S1400 150 1600 210V300H0Z'/></svg>";
  var HILLS = "<path d='M0 620C130 540 280 650 420 600S560 540 640 590V900H0Z' fill-opacity='.55'/><path d='M0 730C150 670 290 770 440 720S580 690 640 720V900H0Z'/>";
  var ARCH = "<path d='M130 600V330A190 190 0 0 1 510 330V600' fill='none' stroke='#000' stroke-width='10'/><path d='M200 600V340A120 120 0 0 1 440 340V600' fill='none' stroke='#000' stroke-width='5'/>";
  fam({
    id: "fm-calm-2", pack: "11", sub: "calm", name: "모래 언덕",
    desc: "아래에 옅게 깔린 낮은 언덕과 둥근 돌 상자, 아치창 무늬. 마음을 가라앉히는 읽기·성찰 수업에 맞습니다.",
    fonts: { display: "gowunbatang", body: "pretendard" }, titleWeight: 700, radius: 28,
    css: [
      /* 고유 꾸밈: 아래 가장자리의 낮은 언덕(진하기 .08), 제목 밑 짧은 막대, 모래색 그림자 */
      "@ .deco::before{content:'';position:absolute;left:0;right:0;bottom:0;height:300px;background:var(--accent);opacity:.08;" + MASK(DUNE_SOFT) + "}",
      "@ .title::after{content:'';display:block;width:64px;height:6px;border-radius:3px;background:var(--accent);margin-top:16px}"
    ].concat(
      K.skin({ surface: "raised", band: "soft" }),
      [corners(28), BOXES + "{border-color:transparent}"],
      K.cover(), K.panel("cover", "background:var(--accent);opacity:.5;" + K.mask(HILLS), "background:var(--accent2);" + K.mask(ARCH)),
      K.section(), K.panel("section", "background:var(--accent-ink);opacity:.3;" + K.mask(HILLS), "background:var(--accent-ink);opacity:.6;" + K.mask(ARCH)),
      K.finale(), K.panel("finale", "background:var(--accent);opacity:.5;" + K.mask(HILLS), "background:var(--accent2);" + K.mask(ARCH))
    )
  }, [
    P("모래", "#f5efe4", "#3a2f25", "#a0693a", "#4f6f6a", "#ecd9b0"),
    P("석회암", "#f2f0eb", "#2b2a27", "#7b7568", "#b0553b", "#e1ddd2"),
    P("황토", "#f3e7d9", "#3b2518", "#b3541e", "#3d6a6a", "#f0cfa8"),
    P("사막 분홍", "#f7ebe6", "#3a2420", "#b5524a", "#5a6b3e", "#f2cdc4"),
    P("해변 안개", "#eef1ef", "#20302f", "#4a7a76", "#b5693b", "#cfe3df"),
    P("돌 이끼", "#eceee6", "#262b1f", "#66783f", "#a65a3c", "#d9e2bd"),
    P("점토 보라", "#f1ebee", "#30222b", "#8a5370", "#4a6e66", "#e6cfdc"),
    P("푸른 돌", "#e9eef2", "#1c2a36", "#3f6b8c", "#b8663a", "#cadbe8"),
    P("밤 사막", "#2a2320", "#f1e8dd", "#e0a468", "#8fc2b6", "#5a4228"),
    P("먹돌", "#23262a", "#eceae4", "#b9b29f", "#e59a74", "#4b4a40")
  ]);

  /* ---- 3. 수평선: 아래 수평선과 물결, 떠 있는 해 ---- */
  var SEA_SUN = "<circle cx='320' cy='330' r='150'/>";
  var SEA_WAVES = "<path d='M0 560H640' stroke='#000' stroke-width='5'/><g fill='none' stroke='#000' stroke-width='6' stroke-linecap='round'><path d='M60 640q40-30 80 0t80 0 80 0 80 0 80 0'/><path d='M0 720q40-30 80 0t80 0 80 0 80 0 80 0 80 0 80 0 80 0'/><path d='M60 800q40-30 80 0t80 0 80 0 80 0 80 0'/></g>";
  var WAVE_LINE = "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 48 12' preserveAspectRatio='none'><path d='M0 6q12-10 24 0t24 0' fill='none' stroke='#000' stroke-width='3'/></svg>";
  fam({
    id: "fm-calm-3", pack: "11", sub: "calm", name: "수평선",
    desc: "화면 아래 수평선과 제목 밑 물결, 떠 있는 해. 잔잔한 바다 느낌의 올린 상자. 자연·환경·마음 수업에 맞습니다.",
    fonts: { display: "nanumgothic", body: "nanumgothic" }, titleWeight: 700, radius: 14,
    css: [
      /* 고유 꾸밈: 아래 수평선(바닥글 위) + 위 오른쪽 가장자리의 옅은 해 + 제목 밑 물결 */
      "@ .deco::before{content:'';position:absolute;left:0;right:0;top:828px;bottom:0;background:linear-gradient(var(--accent-soft),transparent);border-top:2px solid var(--accent)}",
      "@ .deco::after{content:'';position:absolute;right:60px;top:-90px;width:150px;height:150px;border-radius:50%;background:var(--accent);opacity:.14}",
      "@ .title::after{content:'';display:block;width:150px;height:12px;margin-top:12px;background:var(--accent);" + MASK(WAVE_LINE) + "}"
    ].concat(
      K.skin({ surface: "raised", band: "solid" }),
      [corners(14), "@ .tline .row{border-left:2px solid var(--line)}"],
      K.cover(), K.panel("cover", "background:var(--accent2);" + K.mask(SEA_SUN), "background:var(--accent);" + K.mask(SEA_WAVES)),
      K.section(), K.panel("section", "background:var(--pop);opacity:.8;" + K.mask(SEA_SUN), "background:var(--accent-ink);opacity:.35;" + K.mask(SEA_WAVES)),
      K.finale(), K.panel("finale", "background:var(--accent2);" + K.mask(SEA_SUN), "background:var(--accent);" + K.mask(SEA_WAVES))
    )
  }, [
    P("새벽 바다", "#f4f8fa", "#15303a", "#2d7f94", "#d0684a", "#d3ecf3"),
    P("여름 호수", "#f2f7f4", "#17332a", "#2f8a6e", "#c9634a", "#cdeadc"),
    P("해질녘", "#fbf5f0", "#3a2323", "#c0583a", "#3a6f8f", "#f6d6c6"),
    P("은빛 강", "#f3f5f7", "#212b36", "#5b7186", "#c4623c", "#dde5ec"),
    P("라벤더 물", "#f6f4fa", "#2a2540", "#6f5fb8", "#2f8a86", "#e3def6"),
    P("연잎", "#f4f8ef", "#22331a", "#5c8a2c", "#b84f6a", "#dcebc3"),
    P("산호 해변", "#fbf4f3", "#3b2220", "#d0605a", "#2d7f86", "#f7d4d0"),
    P("맑은 한낮", "#f7fafc", "#12263d", "#2663c4", "#d5662b", "#d6e6fb"),
    P("한밤 바다", "#0f1f2c", "#e6f1f6", "#5cc4dd", "#f0a770", "#1e4a5e"),
    P("달빛 호수", "#1c2230", "#eaeef7", "#a9b9f0", "#f2c28b", "#3b4670")
  ]);

  /* ================= 고급스러운 ================= */

  /* ---- 4. 금박 액자: 이중 금테, 명조, 마름모 ---- */
  var GILT = "<g fill='none' stroke='#000' stroke-width='3'><path d='M320 150L500 450L320 750L140 450Z'/><path d='M320 230L440 450L320 670L200 450Z'/><rect x='60' y='60' width='520' height='780'/><rect x='76' y='76' width='488' height='748' stroke-width='1.5'/></g><path d='M320 405l45 45-45 45-45-45z'/>";
  var GILT_DOTS = "<path d='M320 96l12 12-12 12-12-12zM320 780l12 12-12 12-12-12z'/>";
  fam({
    id: "fm-lux-1", pack: "11", sub: "lux", name: "금박 액자",
    desc: "화면 가장자리를 두르는 이중 금테와 명조 글씨, 마름모 장식. 시상·기념·고전 강독처럼 격식 있는 수업에 맞습니다.",
    fonts: { display: "myeongjo", body: "gowunbatang" }, titleWeight: 800, radius: 2,
    css: [
      /* 고유 꾸밈: 가장자리의 이중 금테(바닥글 밖), 금빛 테두리와 안쪽 가는 선, 마름모 머리표 */
      "@ .deco::before{content:'';position:absolute;inset:10px;border:2px solid var(--accent)}",
      "@ .deco::after{content:'';position:absolute;inset:20px;border:1px solid var(--accent);opacity:.7}",
      "@ .eyebrow{letter-spacing:.14em;color:var(--accent-text)}",
      "@ .title::after{content:'';display:block;width:140px;height:2px;background:var(--accent);margin-top:16px}"
    ].concat(
      K.skin({ surface: "outline", band: "solid" }),
      [BOXES + "{border-color:var(--accent);outline:1px solid var(--accent);outline-offset:-7px}", corners(2),
        "@ .slide .side.right{border-color:var(--accent2);outline-color:var(--accent2)}"],
      K.cover(), K.panel("cover", "background:var(--accent);" + K.mask(GILT), "background:var(--accent2);" + K.mask(GILT_DOTS)),
      K.section(), K.panel("section", "background:var(--accent-ink);opacity:.5;" + K.mask(GILT)),
      K.finale(), K.panel("finale", "background:var(--accent);" + K.mask(GILT), "background:var(--accent2);" + K.mask(GILT_DOTS))
    )
  }, [
    P("상아 금", "#fbf7ee", "#2b2418", "#9a7418", "#7a1f2b", "#f1deaa"),
    P("흑단 금", "#121212", "#f4ecd8", "#d9b45b", "#e08a8a", "#55430f"),
    P("남청 금", "#0e1b3a", "#f3efe2", "#e0bf6a", "#8fd0e8", "#5a4a14"),
    P("버건디 금", "#4a0f1c", "#fbefe0", "#e6bf72", "#f2a3a3", "#6e4a0c"),
    P("에메랄드 금", "#0d2f27", "#f1f0e4", "#dcbb6a", "#9fe0cc", "#5e4c14"),
    P("진주 은", "#f4f5f7", "#1f2530", "#6b7686", "#9a3b55", "#dfe3ea"),
    P("로즈 골드", "#fbf1ee", "#3b2523", "#b0705f", "#5a4a6e", "#f0d0c8"),
    P("샴페인", "#f7efe0", "#3a2c18", "#a37a2a", "#2f5d57", "#ecd7a2"),
    P("자수정 금", "#241437", "#f2ebf8", "#e2c26b", "#d79bff", "#52346e"),
    P("청자", "#eef3ef", "#1f3430", "#6f8f82", "#a2733a", "#d4e3dc")
  ]);

  /* ---- 5. 대리석 결: 돌결 무늬, 제목 아래 긴 금줄 ---- */
  var VEIN_BODY = "<g fill='none' stroke='#000' stroke-linecap='round'>" +
    "<path stroke-width='3.2' d='M-20 140C180 90 260 250 470 210S760 60 940 150S1250 320 1640 190'/>" +
    "<path stroke-width='2.4' d='M-20 520C220 470 330 640 560 590S900 430 1100 560S1420 720 1640 640'/>" +
    "<path stroke-width='2' d='M300 -20C330 140 250 260 330 400S520 640 470 920'/>" +
    "<path stroke-width='2.6' d='M1180 -20C1130 150 1230 300 1160 460S1050 700 1180 920'/>" +
    "<path stroke-width='1.4' d='M470 210C520 300 480 380 560 450'/><path stroke-width='1.2' d='M940 150C1010 230 960 330 1040 400'/>" +
    "<path stroke-width='1.2' d='M1100 560C1150 640 1100 720 1190 800'/><path stroke-width='1.2' d='M330 400C250 470 260 540 180 610'/></g>";
  var VEIN_FULL = "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1600 900' preserveAspectRatio='none'>" + VEIN_BODY + "</svg>";
  var VEIN_CELL = "<g transform='translate(-560 0)'>" + VEIN_BODY + "</g>";
  var SLAB = "<rect x='40' y='40' width='560' height='820' fill='none' stroke='#000' stroke-width='3'/>";
  fam({
    id: "fm-lux-2", pack: "11", sub: "lux", name: "대리석 결",
    desc: "아주 옅은 대리석 결 무늬와 제목 아래로 길게 뻗은 금줄, 표지·마무리의 돌결 석판. 전시·예술·인문 수업에 맞습니다.",
    fonts: { display: "kopubbatang", body: "pretendard" }, titleWeight: 700, radius: 2,
    css: [
      /* 고유 꾸밈: 돌결 무늬(진하기 .08), 제목 밑 길고 가는 금줄, 위가 굵은 각진 상자 */
      "@ .deco::before{content:'';position:absolute;inset:0;background:var(--accent);opacity:.08;" + MASK(VEIN_FULL) + "}",
      "@ .eyebrow{letter-spacing:.2em;font-weight:600}",
      "@ .title::after{content:'';display:block;width:100%;height:3px;margin-top:14px;background:linear-gradient(var(--accent),var(--accent)) 0 0/140px 3px no-repeat,linear-gradient(var(--accent),var(--accent)) 0 1px/100% 1px no-repeat}"
    ].concat(
      K.skin({ surface: "raised", band: "solid" }),
      [BOXES + "{border-top:4px solid var(--accent)}", "@ .slide .side{border-top-width:8px}", corners(2)],
      K.cover(), K.panel("cover", "background:var(--accent);opacity:.6;" + K.mask(VEIN_CELL, "0 0 640 900"), "background:var(--accent2);" + K.mask(SLAB)),
      K.section(), K.panel("section", "background:var(--accent-ink);opacity:.3;" + K.mask(VEIN_CELL, "0 0 640 900")),
      K.finale(), K.panel("finale", "background:var(--accent);opacity:.6;" + K.mask(VEIN_CELL, "0 0 640 900"), "background:var(--accent2);" + K.mask(SLAB))
    )
  }, [
    P("백색 대리석", "#f6f5f2", "#1d1d1f", "#a07d2e", "#7a2e2e", "#eadcae"),
    P("검은 대리석", "#15161a", "#f3efe6", "#d6b25e", "#e8908f", "#55430f"),
    P("청록 대리석", "#e9f0ee", "#12302b", "#1f6f62", "#b0813a", "#c6e3dc"),
    P("분홍 대리석", "#f8eeee", "#3a1f24", "#a8505e", "#7a6a2e", "#f0cdd3"),
    P("회색 대리석", "#e9eaec", "#1b1e24", "#4e5868", "#b0722e", "#cfd5de"),
    P("녹색 대리석", "#0f2a22", "#eef3ea", "#5fb08a", "#e6c46a", "#2c5b49"),
    P("남색 대리석", "#101a33", "#eef1fa", "#8fa8e8", "#e8c874", "#34457a"),
    P("황금 석재", "#f4ecd9", "#2c2213", "#8c6514", "#1f5a50", "#e5d193"),
    P("먹 대리석", "#1a1a1d", "#f2f2f0", "#c8a96a", "#8cc0d8", "#4a3f20"),
    P("자주 대리석", "#2a1226", "#f6ecf3", "#d98fb5", "#f0cf8a", "#5f2a52")
  ]);

  /* ---- 6. 아르데코: 부채살과 겹겹의 호, 위아래 쌍줄 상자 ---- */
  var DECO_FAN = fan(320, 900, 182, 358, 7, 1000, 4);
  var DECO_ARCS = "<g fill='none' stroke='#000' stroke-width='3'><path d='M120 900A200 200 0 0 1 520 900'/><path d='M60 900A260 260 0 0 1 580 900'/><path d='M0 900A320 320 0 0 1 640 900'/></g><path d='M320 560l24 36-24 36-24-36z'/>";
  fam({
    id: "fm-lux-3", pack: "11", sub: "lux", name: "아르데코",
    desc: "부채살과 겹호 무늬, 위아래를 금줄로 두른 각진 상자. 1920년대 극장 같은 과감한 발표·시상 장면에 맞습니다.",
    fonts: { display: "wanted", body: "wanted" }, titleWeight: 800, radius: 2,
    css: [
      /* 고유 꾸밈: 오른쪽 위 모서리의 옅은 부채살(진하기 .1), 제목 밑 줄무늬 띠, 위아래 굵은 줄 */
      "@ .deco::before{content:'';position:absolute;right:0;top:0;width:560px;height:560px;background:repeating-conic-gradient(from 180deg at 100% 0,var(--accent) 0 1.5deg,transparent 1.5deg 7.5deg);opacity:.1;-webkit-mask:radial-gradient(circle 560px at 100% 0,#000,transparent);mask:radial-gradient(circle 560px at 100% 0,#000,transparent)}",
      "@ .title::after{content:'';display:block;width:160px;height:14px;margin-top:12px;background:repeating-linear-gradient(var(--accent) 0 2px,transparent 2px 8px)}"
    ].concat(
      K.skin({ surface: "outline", band: "solid" }),
      [BOXES + "{border:0;border-top:5px solid var(--accent);border-bottom:5px solid var(--accent)}",
        "@ .slide .side{border-top-width:8px}@ .opt-col.rec{border:4px solid var(--accent)}", corners(2)],
      K.cover(), K.panel("cover", "background:var(--accent);opacity:.7;" + K.mask(DECO_FAN), "background:var(--accent2);" + K.mask(DECO_ARCS)),
      K.section(), K.panel("section", "background:var(--accent-ink);opacity:.3;" + K.mask(DECO_FAN), "background:var(--accent-ink);opacity:.6;" + K.mask(DECO_ARCS)),
      K.finale(), K.panel("finale", "background:var(--accent);opacity:.7;" + K.mask(DECO_FAN), "background:var(--accent2);" + K.mask(DECO_ARCS))
    )
  }, [
    PD("흑금", "#0f0f12", "#f5ecd2", "#d4af37", "#7fd0c4", "#5c4a0e"),
    P("상아 남청", "#f7f2e6", "#0f1c3a", "#1c3d7a", "#b88a1c", "#e9dcae"),
    PD("청록 금", "#0c2b2e", "#f2efe0", "#e0b94f", "#7fd6cf", "#5a4a14"),
    PD("버건디", "#3a0f1a", "#f8ece6", "#e5b36a", "#f09aa5", "#64400a"),
    P("진주 흑", "#eceae6", "#17171a", "#2b2b30", "#a8832a", "#d9d3c2"),
    PD("코발트", "#0d1b4a", "#eef2ff", "#f0c35a", "#7ec8ff", "#5b4a10"),
    P("비취", "#e8f1ec", "#12332a", "#1e7a5c", "#b0862a", "#c4e2d3"),
    P("장미 금", "#fbeeea", "#3a1f22", "#b0605a", "#5a3f73", "#f2cfc7"),
    PD("와인 은", "#26202c", "#f0edf4", "#c9c9d6", "#e37f9a", "#473b5a"),
    P("황동", "#f1e9d8", "#2a2112", "#8a6a1c", "#2d5b6a", "#e4d097")
  ]);

  /* ================= 어두운 ================= */

  /* ---- 7. 네온 사인: 빛나는 테두리, 네온 관 무늬 ---- */
  var NEON_TUBES = "<g fill='none' stroke='#000' stroke-width='10' stroke-linecap='round'><circle cx='320' cy='330' r='170'/><circle cx='320' cy='330' r='105'/><path d='M120 650H520M190 745H450'/></g>";
  var NEON_DOTS = "<circle cx='320' cy='330' r='34'/><path d='M80 120h40v8H80zM520 120h40v8h-40z'/>";
  fam({
    id: "fm-dark-1", pack: "11", sub: "dark", name: "네온 사인",
    desc: "빛나는 네온 관 테두리와 둥근 상자, 네온 관 무늬. 밤거리 간판 같은 분위기의 퀴즈·발표·동아리 수업에 맞습니다.",
    fonts: { display: "dohyeon", body: "pretendard" }, titleWeight: 400, radius: 14,
    css: [
      /* 고유 꾸밈: 가장자리의 네온 테두리 하나(바닥글 밖), 상자의 번짐 빛, 둥근 모서리 */
      "@ .deco::before{content:'';position:absolute;inset:14px;border:2px solid var(--accent);border-radius:18px;box-shadow:0 0 14px var(--accent),inset 0 0 14px var(--accent-soft);opacity:.65}"
    ].concat(
      K.skin({ surface: "outline", band: "solid" }),
      [BOXES + "{border-color:var(--accent);box-shadow:0 0 18px var(--accent-soft),inset 0 0 18px var(--accent-soft)}",
        "@ .slide .side.right{border-color:var(--accent2)}", corners(14),
        "@ ul.pts li::before{box-shadow:0 0 10px var(--accent)}@ .bar-row .bt i{box-shadow:0 0 14px var(--accent)}"],
      K.cover(), K.panel("cover", "background:var(--pop);" + K.mask(NEON_TUBES), "background:var(--accent2);" + K.mask(NEON_DOTS)),
      K.section(), K.panel("section", "background:var(--accent-ink);opacity:.35;" + K.mask(NEON_TUBES), "background:var(--pop);" + K.mask(NEON_DOTS)),
      K.finale(), K.panel("finale", "background:var(--pop);" + K.mask(NEON_TUBES), "background:var(--accent2);" + K.mask(NEON_DOTS))
    )
  }, [
    PD("분홍 네온", "#0c0a14", "#f5f0ff", "#ff4fd8", "#3df2ff", "#5a1a50"),
    PD("청록 네온", "#07131a", "#eafcff", "#2ef2e0", "#ff5fa2", "#0e5a58"),
    PD("라임 네온", "#0a1208", "#f2ffe9", "#b6ff3b", "#ff9f3b", "#3f5a0a"),
    PD("주황 네온", "#140b06", "#fff3e6", "#ff8a2b", "#46d9ff", "#6a3200"),
    PD("파랑 네온", "#070b1c", "#eaf0ff", "#4d8bff", "#ff5a7a", "#1a3a8a"),
    PD("보라 네온", "#0d0818", "#f3ecff", "#b36bff", "#3dffb0", "#3f1a7a"),
    PD("빨강 네온", "#130708", "#fff0f0", "#ff3b4f", "#ffd23d", "#6a0f1a"),
    PD("노랑 네온", "#0f0f06", "#fffbe0", "#ffe53b", "#ff4fa0", "#5a5000"),
    PD("민트 흑", "#061210", "#e8fff7", "#3dffb8", "#ffb347", "#0f5a42"),
    PD("청백 네온", "#101014", "#ffffff", "#8ec5ff", "#ff7ad9", "#2a4a7a")
  ]);

  /* ---- 8. 엔딩 크레딧: 위아래 검은 띠, 괘선 면, 크레딧 줄 ---- */
  var CREDITS = (function () {
    var d = "", y = 170, i, w = [300, 180, 360, 220, 280, 160, 330, 200];
    for (i = 0; i < w.length; i++) { d += "M" + (320 - w[i] / 2) + " " + y + "h" + w[i] + "v" + (i % 2 ? 8 : 14) + "h-" + w[i] + "z"; y += i % 2 ? 80 : 70; }
    return "<path d='" + d + "'/>";
  })();
  var FILM = (function () {
    var d = "", y;
    for (y = 60; y < 860; y += 70) d += "M48 " + y + "h26v36h-26zM566 " + y + "h26v36h-26z";
    return "<path d='" + d + "'/>";
  })();
  fam({
    id: "fm-dark-2", pack: "11", sub: "dark", name: "엔딩 크레딧",
    desc: "영화 같은 위아래 검은 띠와 괘선 상자, 가늘고 넓은 글자 간격, 크레딧 줄 무늬. 한 해를 돌아보거나 감사를 전하는 마무리 수업에 맞습니다.",
    fonts: { display: "gothica1", body: "gothica1" }, titleWeight: 300, radius: 2,
    css: [
      /* 고유 꾸밈: 위아래 가장자리의 검은 띠(바닥글 밖, 높이 28), 넓은 머리글 간격, 제목 밑 가는 선 */
      "@ .deco::before{content:'';position:absolute;left:0;right:0;top:0;height:28px;background:rgba(0,0,0,.62);border-bottom:1px solid var(--line)}",
      "@ .deco::after{content:'';position:absolute;left:0;right:0;bottom:0;height:28px;background:rgba(0,0,0,.62);border-top:1px solid var(--line)}",
      "@ .eyebrow{letter-spacing:.3em}",
      "@ .title::after{content:'';display:block;width:96px;height:1px;background:var(--accent);margin-top:16px}"
    ].concat(
      K.skin({ surface: "rule", band: "soft" }),
      [BOXES + "{border-top-width:1px;border-top-color:var(--accent)}", "@ .slide .side{border-top-width:3px}", corners(2)],
      K.cover(), K.panel("cover", "background:var(--accent);opacity:.8;" + K.mask(CREDITS), "background:var(--ink);opacity:.4;" + K.mask(FILM)),
      K.section(), K.panel("section", "background:var(--accent-ink);opacity:.5;" + K.mask(CREDITS), "background:var(--accent-ink);opacity:.25;" + K.mask(FILM)),
      K.finale(), K.panel("finale", "background:var(--accent);opacity:.8;" + K.mask(CREDITS), "background:var(--ink);opacity:.4;" + K.mask(FILM))
    )
  }, [
    PD("흑백 영화", "#0b0b0c", "#f0f0ee", "#d8d8d2", "#c9a24a", "#4a4a44"),
    PD("필름 호박", "#12100b", "#f4ecd8", "#e0a04a", "#8fb8c8", "#5a4010"),
    PD("심야 청", "#090d16", "#e8eefa", "#7fa8e8", "#e8b27a", "#26427a"),
    PD("붉은 막", "#140808", "#f6e8e6", "#e0574d", "#e8c88a", "#6a1a16"),
    PD("숲 극장", "#08120e", "#e6f2ea", "#6fc79a", "#e8c06a", "#1f5a3e"),
    PD("자주 극장", "#120a14", "#f2e6f4", "#c78ae0", "#ffd08a", "#4a2a5a"),
    PD("은막", "#101114", "#eceef2", "#b8c0d0", "#f2b8a0", "#3a4254"),
    PD("세피아", "#14100c", "#efe4d4", "#c8a074", "#7fb0a8", "#54401f"),
    PD("바다 새벽", "#07131a", "#e4f2f6", "#58c0d0", "#f0a878", "#164a58"),
    PD("금빛 엔딩", "#0c0a06", "#fbf1d6", "#f0c64a", "#d9e8ff", "#5a4608")
  ]);

  /* ---- 9. 다크 대시보드: 왼쪽 메뉴줄, 모눈, 고정폭 숫자판 ---- */
  var DASH_TILES = "<g fill='none' stroke='#000' stroke-width='4'><rect x='50' y='120' width='540' height='230' rx='12'/><rect x='50' y='390' width='255' height='200' rx='12'/><rect x='335' y='390' width='255' height='200' rx='12'/><rect x='50' y='630' width='540' height='120' rx='12'/></g>";
  var DASH_BARS = "<path d='M100 320h50v-80h-50zM180 320h50v-130h-50zM260 320h50v-60h-50zM340 320h50v-160h-50zM420 320h50v-110h-50zM500 320h50v-190h-50z'/><path d='M90 700h300v14H90z'/>";
  fam({
    id: "fm-dark-3", pack: "11", sub: "dark", name: "다크 대시보드",
    desc: "왼쪽 메뉴줄과 모눈, 창 모양 타일과 고정폭 숫자판. 데이터·정보·코딩 수업의 관제 화면 느낌입니다.",
    fonts: { display: "plex", body: "pretendard" }, titleWeight: 700, radius: 14,
    css: [
      /* 고유 꾸밈: 왼쪽 가장자리의 메뉴줄(폭 64), 고정폭 숫자판 */
      "@ .deco::before{content:'';position:absolute;left:0;top:0;bottom:0;width:64px;background:rgba(0,0,0,.28);border-right:1px solid var(--line)}",
      "@ .deco::after{content:'';position:absolute;left:24px;top:72px;width:16px;height:360px;background:radial-gradient(circle,var(--accent) 0 6px,transparent 7px) 0 0/16px 48px no-repeat,radial-gradient(circle,var(--line) 0 5px,transparent 6px) 0 48px/16px 48px repeat-y}",
      "@ .eyebrow{" + BODYF + "letter-spacing:.08em;color:var(--muted)}",
      "@ .foot{" + BODYF + "}@ .num b,@ .bar-row .bv,@ .line-chart .val,@ .tline .row > b{" + MONO + "}"
    ].concat(
      K.skin({ surface: "raised", band: "solid" }),
      [corners(14), "@ .tbl thead th{" + BODYF + "color:var(--muted)}"],
      K.cover(), K.panel("cover", "background:var(--accent);" + K.mask(DASH_TILES), "background:var(--accent2);" + K.mask(DASH_BARS)),
      K.section(), K.panel("section", "background:var(--accent-ink);opacity:.3;" + K.mask(DASH_TILES), "background:var(--accent-ink);opacity:.5;" + K.mask(DASH_BARS)),
      K.finale(), K.panel("finale", "background:var(--accent);" + K.mask(DASH_TILES), "background:var(--accent2);" + K.mask(DASH_BARS))
    )
  }, [
    PD("관제 초록", "#0d1117", "#e6edf3", "#3fb950", "#58a6ff", "#1f4d2c"),
    PD("관제 파랑", "#0b1220", "#e6eefb", "#4c9aff", "#ffb347", "#1c3d73"),
    PD("호박 모니터", "#14100a", "#f6ead2", "#ffb000", "#6fd0ff", "#5c4000"),
    PD("보라 콘솔", "#110d1c", "#eee8fb", "#a371f7", "#3fe0b0", "#43256f"),
    PD("청록 터미널", "#06161a", "#e0f7f8", "#2fd6c8", "#ff7a90", "#0e5a58"),
    PD("산호 경보", "#150c0d", "#fbe9e8", "#ff6b5e", "#5cc8ff", "#6a231d"),
    PD("은회색", "#14161a", "#e8eaee", "#9fb0c8", "#f2b05e", "#374154"),
    PD("분홍 지표", "#150b14", "#fbe8f4", "#ff6fb5", "#6ee7b7", "#6a1f4c"),
    PD("레몬 코드", "#12130a", "#f6f7dc", "#d7ef3a", "#7cc4ff", "#4b5a0a"),
    PD("진남색", "#0a0f24", "#e8ecff", "#7b8cff", "#ffd166", "#2a3580")
  ]);
})(typeof window !== "undefined" ? window : globalThis);

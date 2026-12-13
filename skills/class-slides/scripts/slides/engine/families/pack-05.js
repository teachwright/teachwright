/* 디자인 묶음 05: 초등 저학년 · 초등 고학년 · 행사 안내 (디자인 9개 × 색 10가지)
   새 디자인 방향("색 면으로 위계를 만든다")을 따른다: 색 · 글꼴 · 모서리 · 상자 겉 한 가지 · 무늬 한 가지만 정하고,
   상자 · 띠 · 표지의 겉은 공통 도우미(DeckKit)가 만든다. 배치 · 여백 · 글자 크기는 엔진이 정한 그대로다. */
(function (g) {
  "use strict";
  var F = g.DeckFamilies || (g.DeckFamilies = []);
  var K = g.DeckKit;
  if (!K) return;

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

  /* 팔레트: 바탕 · 글자 · 강조 · 보조 강조 · 형광펜 다섯 색만 고르면 나머지는 대비를 맞춰 만든다. 끝에 DeckKit.tone() 이 새 색 체계를 씌운다 */
  function P(name, sheet, ink, accent, accent2, mark, o) {
    o = o || {};
    var dark = lum(sheet) < 0.4;
    var card = o.card || (dark ? mix(sheet, "#ffffff", 0.08) : mix(sheet, "#ffffff", 0.65));
    var line = o.line || mix(sheet, ink, dark ? 0.28 : 0.16);
    var bgs = [sheet, card], toBg = dark ? "#ffffff" : "#000000";
    var muted = push(mix(ink, sheet, 0.36), bgs, 5, ink);
    var acc = accent, w = cr("#ffffff", acc), d = cr("#14141a", acc), i = 0;
    while (w >= 3.6 && w < 4.5 && i < 20) { acc = mix(acc, "#000000", 0.05); w = cr("#ffffff", acc); i++; }
    d = cr("#14141a", acc);
    while (Math.max(w, d) < 4.5 && i < 40) { acc = mix(acc, w >= d ? "#000000" : "#ffffff", 0.06); w = cr("#ffffff", acc); d = cr("#14141a", acc); i++; }
    var accInk = w >= 4.5 ? "#ffffff" : "#14141a";
    var v = {
      bg: mix(sheet, ink, 0.1), sheet: sheet, ink: ink, muted: muted, line: line, card: card,
      accent: acc, "accent-text": push(acc, bgs, 4.5, toBg), "accent-ink": accInk, "accent-soft": rgba(acc, dark ? 0.24 : 0.12),
      accent2: push(accent2, bgs, 4.5, toBg), mark: push(mark, [ink], 4.5, lum(ink) < 0.5 ? "#ffffff" : "#000000")
    };
    return { name: name, vars: v };
  }
  function toned(list) { return list.map(function (p) { return { name: p.name, vars: K.tone(p.vars) }; }); }

  /* ---------- CSS 도우미 ---------- */
  function S(list) { return list.map(function (s) { return "@ " + s; }).join(","); }
  function R(list, body) { return S(list) + "{" + body + "}"; }
  /* 상자 열세 가지(K.BOX) 전부에 같은 겉을 준다 */
  function BOXR(body) { return R(K.BOX, body); }
  function BOXN(suf, body) { return R(K.BOX.map(function (s) { return s + suf; }), body); }

  /* 모든 디자인 공통: 어두운 바탕에서도 겹침 상자 · 자료 카드의 글자가 읽히게 한다 */
  var COMMON = [
    R([".key-chip"], "color:var(--ink)"),
    R([".qa", ".exp:not(.edit)"], "background:var(--card);color:var(--ink)"),
    R([".doc-card"], "color:var(--ink)"),
    R([".doc-from"], "color:var(--muted)")
  ];

  /* ---------- 무늬 그림 도우미: 한 색(검정)으로 그리고 K.mask 로 칠한다. 새 무늬는 640 × 900 ---------- */
  function burstPts(cx, cy, ro, ri, n) {
    var p = [];
    for (var i = 0; i < n * 2; i++) {
      var r = i % 2 ? ri : ro, a = i * Math.PI / n - Math.PI / 2;
      p.push((cx + r * Math.cos(a)).toFixed(1) + " " + (cy + r * Math.sin(a)).toFixed(1));
    }
    return "M" + p.join("L") + "Z";
  }
  function brick(x, y, w, h) {
    var s = "<rect x='" + x + "' y='" + y + "' width='" + w + "' height='" + h + "' rx='10'/>", n = w >= 190 ? 2 : 1, i;
    for (i = 0; i < n; i++) s += "<rect x='" + (x + w * (i + 1) / (n + 1) - 24) + "' y='" + (y - 15) + "' width='48' height='18' rx='7'/>";
    return s;
  }

  function fam(o, pals) {
    var tp = toned(pals);
    o.palettes = tp;
    o.vars = Object.assign({}, tp[0].vars);
    F.push(o);
  }

  /* ================= 초등 저학년 ================= */

  /* ---- 1. 크레용 낙서: 손으로 그린 삐뚤빼뚤 모서리 + 옆으로 떨어진 색 그림자 (겉: 눌린 그림자) ---- */
  var W1 = "30px 12px 28px 14px/14px 28px 12px 30px", W2 = "12px 28px 14px 30px/28px 14px 30px 12px";
  var STAR5 = "polygon(50% 0,61% 35%,98% 35%,68% 57%,79% 91%,50% 70%,21% 91%,32% 57%,2% 35%,39% 35%)";
  /* 본보기 무늬는 704 × 900 칸에 그렸다 */
  function M704(body) { return K.mask(body, "0 0 704 900"); }
  var SUN = "<circle cx='352' cy='430' r='118'/>" + [0, 30, 60, 90, 120, 150, 180, 210, 240, 270, 300, 330].map(function (a) {
    return "<rect x='340' y='200' width='24' height='74' rx='12' transform='rotate(" + a + " 352 430)'/>"; }).join("");
  var STAR = "<path d='M150 640l22 62 66 2-52 40 19 63-55-37-55 37 19-63-52-40 66-2zM560 150l14 40 42 1-33 26 12 40-35-24-35 24 12-40-33-26 42-1z'/>";
  fam({
    id: "fm-low-1", pack: "05", sub: "low", name: "크레용 낙서",
    desc: "크레용으로 쓱쓱 그린 삐뚤빼뚤한 테두리와 별 모양 글머리. 저학년 담임 수업에 맞습니다.",
    fonts: { display: "jua", body: "sunflower" }, titleWeight: 400, radius: 22,
    css: COMMON.concat([
      "@ .slide{background-image:radial-gradient(rgba(0,0,0,.045) 1.5px,transparent 2px);background-size:30px 30px}",
      "@ .deco::before{content:'';position:absolute;inset:16px;border:6px solid var(--accent);border-radius:46px 16px 52px 18px/18px 52px 16px 46px;opacity:.9}",
      R([".foot-n"], "width:42px;height:42px;display:grid;place-items:center;border-radius:50%;background:var(--accent);color:var(--accent-ink)"),
      "@ .title::after{content:'';display:block;width:260px;height:14px;margin-top:8px;border-radius:8px;background:repeating-linear-gradient(120deg,var(--accent2) 0 7px,transparent 7px 13px)}",
      "@ ul.pts li::before{left:2px;top:.4em;width:26px;height:26px;border-radius:0;background:var(--accent);clip-path:" + STAR5 + "}",
      "@ ul.pts li:nth-child(3n+2)::before{background:var(--accent2)}"
    ], K.skin({ surface: "pop", band: "solid" }), [
      BOXR("border:4px solid var(--ink);border-radius:" + W1 + ";box-shadow:7px 7px 0 var(--accent)"),
      BOXN(":nth-child(3n+2)", "box-shadow:7px 7px 0 var(--accent2)"),
      "@ .slide .side.right{box-shadow:7px 7px 0 var(--accent2)}",
      "@ .opt,@ .ord{border:4px solid var(--ink);border-radius:" + W2 + ";box-shadow:0 6px 0 var(--ink)}",
      "@ .key:not(.key-line){border-radius:" + W1 + "}",
      "@ .cards .card::before{border-radius:14px}"
    ], K.cover(), K.panel("cover", "background:var(--accent2);" + M704(SUN), "background:var(--accent);" + M704(STAR)),
    K.section(), K.panel("section", "background:var(--accent-ink);opacity:.22;" + M704(SUN)),
    K.finale(), K.panel("finale", "background:var(--accent2);" + M704(SUN), "background:var(--accent);" + M704(STAR)))
  }, [
    P("크레파스", "#fffdf4", "#2a2a40", "#d93636", "#1f78d6", "#ffe45c"),
    P("하늘 낙서", "#f3faff", "#1f2f4a", "#1f7fd6", "#e8641f", "#ffe27a"),
    P("풀잎", "#f6fff0", "#213a24", "#2f9e44", "#e8590c", "#ffec99"),
    P("포도 사탕", "#fbf6ff", "#2f1f4a", "#8e44d6", "#e0338a", "#f0d4ff"),
    P("귤 주스", "#fffaf0", "#3a2410", "#ee8a00", "#1c7ed6", "#ffe08a"),
    P("솜사탕", "#fff5f8", "#4a2036", "#e0407c", "#1098ad", "#ffd6e7"),
    P("바다 물감", "#effbff", "#0f3340", "#0c8599", "#f76707", "#c5f6fa"),
    P("레몬 소다", "#fffde8", "#33321a", "#5c940d", "#d6336c", "#fff3a3"),
    P("밤하늘 크레용", "#1d2340", "#fff8e6", "#ffd43b", "#ff8787", "#6b5300"),
    P("분필 칠판", "#25463a", "#f4f1e4", "#ffe066", "#ffa8a8", "#6e5f0c")
  ]);

  /* ---- 2. 블록 쌓기: 장난감 벽돌 (겉: 올린 면 + 아래 받침 한 칸) ---- */
  var STUD = "radial-gradient(ellipse 13px 9px at 50% 100%,var(--accent) 0 96%,transparent 100%) 0 0/54px 11px repeat-x";
  var TOWER = brick(70, 730, 220, 120) + brick(300, 730, 220, 120) + brick(530, 730, 100, 120) + brick(170, 588, 220, 120) + brick(400, 588, 200, 120) + brick(270, 446, 220, 120);
  var FLOAT = brick(40, 150, 170, 90) + brick(250, 240, 190, 90) + brick(420, 90, 170, 90);
  fam({
    id: "fm-low-2", pack: "05", sub: "low", name: "블록 쌓기",
    desc: "장난감 벽돌처럼 아래 받침이 솟은 카드와 쌓아 올린 블록 탑. 놀이하듯 배우는 저학년 수업에 맞습니다.",
    fonts: { display: "bagelfatone", body: "sunflower" }, titleWeight: 400, radius: 14,
    css: COMMON.concat([
      /* 본문 크기 글씨는 장식 글꼴 대신 읽기 쉬운 굵은 본문 고딕으로 (제목 · 큰 숫자는 그대로) */
      "@ .slide .q,@ .slide .mini-flow b,@ .slide .card .fr b,@ .slide .side h3,@ .slide .opt-col h3,@ .slide .voc b,@ .slide .tline .row > b,@ .slide .vs{font-family:var(--f-body);font-weight:800;letter-spacing:0}",
      "@ .slide{background-image:radial-gradient(circle at 50% 50%,rgba(255,255,255,.25) 0 7px,rgba(0,0,0,.05) 8px 11px,transparent 12px);background-size:48px 48px}",
      "@ .deco::before{content:'';position:absolute;left:0;right:0;top:0;height:22px;background:repeating-linear-gradient(90deg,var(--accent) 0 150px,rgba(0,0,0,.28) 150px 154px,var(--accent2) 154px 304px,rgba(0,0,0,.28) 304px 308px,var(--ink) 308px 458px,rgba(0,0,0,.28) 458px 462px)}",
      "@ .title::after{content:'';display:block;width:190px;height:18px;margin-top:12px;border-radius:4px;background:linear-gradient(var(--accent),var(--accent)) 0 0/58px 100% no-repeat,linear-gradient(var(--accent2),var(--accent2)) 66px 0/58px 100% no-repeat,linear-gradient(var(--ink),var(--ink)) 132px 0/58px 100% no-repeat}",
      "@ ul.pts li::before{left:2px;top:.48em;width:24px;height:16px;border-radius:3px;background:var(--accent);box-shadow:0 5px 0 rgba(0,0,0,.28)}",
      "@ ul.pts li:nth-child(3n+2)::before{background:var(--accent2)}@ ul.pts li:nth-child(3n)::before{background:var(--ink)}"
    ], K.skin({ surface: "raised", band: "solid" }), [
      BOXR("border:0;border-radius:14px;box-shadow:0 8px 0 var(--b,var(--accent)),0 14px 16px -8px rgba(0,0,0,.3)"),
      BOXN(":nth-child(3n+2)", "--b:var(--accent2)"), BOXN(":nth-child(3n)", "--b:var(--ink)"),
      "@ .slide .side.right{--b:var(--accent2)}",
      "@ .cards .card::before{border-radius:8px}@ .key:not(.key-line){border-radius:14px}@ .opt,@ .ord{border-radius:12px}",
      R([".num"], "border-top-color:var(--accent)")
    ], K.cover(), K.panel("cover", "background:var(--accent2);" + K.mask(TOWER), "background:var(--accent);" + K.mask(FLOAT)),
    K.section(), K.panel("section", "background:var(--accent-ink);opacity:.25;" + K.mask(TOWER)),
    K.finale(), K.panel("finale", "background:var(--accent2);" + K.mask(TOWER), "background:var(--accent);" + K.mask(FLOAT)))
  }, [
    P("블록 파랑", "#eef4fd", "#14213d", "#1971c2", "#e8590c", "#ffe066"),
    P("블록 빨강", "#fdf1f0", "#3b1414", "#d9342b", "#1c7ed6", "#ffe066"),
    P("블록 노랑", "#fffbea", "#3a3100", "#f5b800", "#1971c2", "#ffe066"),
    P("블록 초록", "#effaf2", "#12331f", "#2b8a3e", "#e03131", "#d3f9d8"),
    P("블록 보라", "#f6f1fe", "#271546", "#7048e8", "#f08c00", "#e5dbff"),
    P("블록 주황", "#fff4e6", "#3d1f05", "#e8590c", "#1864ab", "#ffe8cc"),
    P("블록 청록", "#e8fafa", "#0b3037", "#0c8599", "#e8590c", "#c5f6fa"),
    P("블록 분홍", "#fff0f6", "#401030", "#d6336c", "#1971c2", "#ffdeeb"),
    P("밤 블록", "#151b33", "#eef2ff", "#4dabf7", "#ffa94d", "#1c4a8a"),
    P("쇳빛 블록", "#23272e", "#f1f3f5", "#ffd43b", "#74c0fc", "#6b5900")
  ]);

  /* ---- 3. 그림책 한 장: 동화책의 이중 테두리 (겉: 선 면 + 안쪽 이중선). 제목은 왼쪽 100 · 위 112 로 되돌렸다 ---- */
  var HILLS = "<ellipse cx='120' cy='930' rx='470' ry='300' fill-opacity='.55'/><ellipse cx='520' cy='950' rx='380' ry='250'/>";
  var SKYS = "<circle cx='430' cy='210' r='84'/><path d='M120 330l10 28 28 10-28 10-10 28-10-28-28-10 28-10zM230 120l7 20 20 7-20 7-7 20-7-20-20-7 20-7z'/>";
  fam({
    id: "fm-low-3", pack: "05", sub: "low", name: "그림책 한 장",
    desc: "동화책을 펼친 듯 이중 테두리를 두른 카드와 언덕 그림. 이야기 수업에 맞습니다.",
    fonts: { display: "jua", body: "nanumgothic" }, titleWeight: 400, radius: 28,
    css: COMMON.concat([
      /* 본문 크기 글씨는 장식 글꼴 대신 읽기 쉬운 굵은 본문 고딕으로 (제목 · 큰 숫자는 그대로) */
      "@ .slide .q,@ .slide .mini-flow b,@ .slide .card .fr b,@ .slide .side h3,@ .slide .opt-col h3,@ .slide .voc b,@ .slide .tline .row > b,@ .slide .vs{font-family:var(--f-body);font-weight:800;letter-spacing:0}",
      "@ .deco::before{content:'';position:absolute;inset:24px;border:6px double var(--accent);border-radius:22px}",
      "@ .title::after{content:'';display:block;width:200px;height:14px;margin-top:12px;background:linear-gradient(var(--accent),var(--accent)) 0 50%/74px 3px no-repeat,linear-gradient(var(--accent),var(--accent)) 100% 50%/74px 3px no-repeat,radial-gradient(circle,var(--accent2) 0 6px,transparent 7px) 50% 50%/14px 14px no-repeat}",
      "@ ul.pts li::before{left:0;top:.36em;width:28px;height:28px;border-radius:0;background:var(--accent2);clip-path:" + STAR5 + "}"
    ], K.skin({ surface: "outline", band: "solid" }), [
      BOXR("border:3px solid var(--accent);border-radius:28px;box-shadow:inset 0 0 0 6px var(--card),inset 0 0 0 8px var(--line)"),
      "@ .slide .side.right{border-color:var(--accent2)}",
      "@ .key:not(.key-line){border-radius:28px}@ .cards .card::before{border-radius:14px}",
      R([".num"], "border-top:0;border-bottom:4px double var(--accent)"), R([".num:first-child", ".num.hl"], "border-bottom-color:var(--accent2)"),
      R(["figure.ph img"], "border:8px solid var(--card);outline:3px solid var(--accent);box-shadow:none"),
      "@ .opt,@ .ord{border:3px solid var(--line);border-radius:28px}"
    ], K.cover(), K.panel("cover", "background:var(--accent);" + K.mask(HILLS), "background:var(--accent2);" + K.mask(SKYS)),
    K.section(), K.panel("section", "background:var(--accent-ink);opacity:.3;" + K.mask(HILLS)),
    K.finale(), K.panel("finale", "background:var(--accent);" + K.mask(HILLS), "background:var(--accent2);" + K.mask(SKYS)))
  }, [
    P("아침 동산", "#fffaf0", "#3a2e2a", "#3f8f5f", "#d9622b", "#ffe8a3"),
    P("여름 바다", "#f2fbff", "#17323f", "#1d7fa8", "#e0572d", "#ffe39a"),
    P("가을 단풍", "#fff6ec", "#402414", "#c2571a", "#5a7d2a", "#ffd9a0"),
    P("겨울 눈", "#f4f8ff", "#1f2a44", "#4c6ef5", "#c2255c", "#dbe4ff"),
    P("봄 벚꽃", "#fff5f7", "#44232f", "#d6457a", "#3b8d6e", "#ffd8e4"),
    P("숲속 요정", "#f1f8ee", "#1f3320", "#2f7d4a", "#a8541c", "#d8f0c0"),
    P("노을 마을", "#fff3ee", "#3c1f2a", "#d9480f", "#5f3dc4", "#ffe0cc"),
    P("한밤 별빛", "#1b2447", "#fdf6e3", "#ffd166", "#8ecae6", "#6b5200"),
    P("달빛 호수", "#12303a", "#eefaf8", "#7fe0d0", "#ffb68a", "#5f4a00"),
    P("우유 보라", "#f8f4ff", "#2e2147", "#7950c8", "#cc5f2e", "#eadcff")
  ]);

  /* ================= 초등 고학년 ================= */

  /* ---- 4. 탐험 일지: 보물 지도 (겉: 선 면 + 안쪽 점선) ---- */
  var X_MARK = "linear-gradient(45deg,transparent 40%,var(--accent2) 40% 60%,transparent 60%),linear-gradient(-45deg,transparent 40%,var(--accent2) 40% 60%,transparent 60%)";
  var ROSE = "<g fill='none' stroke='#000'><circle cx='320' cy='330' r='190' stroke-width='8'/><circle cx='320' cy='330' r='150' stroke-width='4'/></g>" +
    "<path d='M320 120L346 304L530 330L346 356L320 540L294 356L110 330L294 304Z'/>" +
    "<path fill-opacity='.45' d='M320 190L336 314L450 330L336 346L320 470L304 346L190 330L304 314Z'/>" +
    "<path d='M320 70l16 34h-32z'/>";
  var ROUTE = "<path d='M70 850C180 790 140 690 280 680S470 640 520 740' fill='none' stroke='#000' stroke-width='10' stroke-linecap='round' stroke-dasharray='1 24'/>" +
    "<path d='M490 710L550 770M550 710L490 770' stroke='#000' stroke-width='18' stroke-linecap='round'/>";
  fam({
    id: "fm-upper-1", pack: "05", sub: "upper", name: "탐험 일지",
    desc: "양피지 지도 위에 나침반과 점선 항로. 탐구 · 모험 단원 수업에 맞습니다.",
    fonts: { display: "hahmlet", body: "pretendard" }, titleWeight: 800, radius: 4,
    css: COMMON.concat([
      "@ .slide{background-image:radial-gradient(ellipse at 50% 50%,transparent 60%,rgba(0,0,0,.08) 100%),repeating-linear-gradient(0deg,transparent 0 63px,rgba(0,0,0,.05) 63px 64px),repeating-linear-gradient(90deg,transparent 0 63px,rgba(0,0,0,.05) 63px 64px)}",
      "@ .deco::before{content:'';position:absolute;inset:18px;border:3px solid var(--accent);outline:2px solid var(--accent);outline-offset:-12px}",
      "@ .slide .title::before{content:'';display:inline-block;width:.46em;height:.46em;margin-right:.3em;vertical-align:.02em;background:" + X_MARK + "}",
      "@ .title::after{content:'';display:block;width:420px;max-width:100%;margin-top:14px;border-top:5px dotted var(--accent)}",
      "@ ul.pts li::before{left:2px;top:.52em;width:20px;height:20px;border-radius:0;background:" + X_MARK + "}"
    ], K.skin({ surface: "outline", band: "solid" }), [
      BOXR("border:2px solid var(--accent);border-radius:3px;outline:2px dashed var(--line);outline-offset:-9px;box-shadow:none"),
      "@ .slide .side.right{border-color:var(--accent2)}",
      "@ .cards .card::before{border-radius:4px}@ .key:not(.key-line){border-radius:4px}",
      R([".num"], "border-top:5px dotted var(--accent)"), R([".num:first-child", ".num.hl"], "border-top-color:var(--accent2)"),
      R([".tline .row"], "border-top:3px dotted var(--accent)"),
      "@ .opt,@ .ord{border:2px solid var(--accent);border-radius:3px}",
      R(["figure.ph img"], "border:10px solid var(--card);outline:2px solid var(--accent);border-radius:2px")
    ], K.cover(), K.panel("cover", "background:var(--accent);" + K.mask(ROSE), "background:var(--accent2);" + K.mask(ROUTE)),
    K.section(), K.panel("section", "background:var(--accent-ink);opacity:.3;" + K.mask(ROSE)),
    K.finale(), K.panel("finale", "background:var(--accent);" + K.mask(ROSE), "background:var(--accent2);" + K.mask(ROUTE)))
  }, [
    P("양피지", "#f3e7cc", "#3b2a17", "#9c4f1d", "#1f6f78", "#f5d98a"),
    P("해적 지도", "#efe2c1", "#2d2416", "#7a2e2e", "#1b5e7a", "#f0cf7a"),
    P("정글 탐험", "#e9efd6", "#1e2d17", "#3b7a2a", "#b5522b", "#dcea9a"),
    P("사막 지도", "#f6e6c8", "#3d2a14", "#b5651d", "#2c6e8f", "#f6d58c"),
    P("북극 탐험", "#eaf3f8", "#14293a", "#2b6a99", "#c2410c", "#cfe6f3"),
    P("심해 탐사", "#e3f0f1", "#0e2b30", "#17707a", "#b3481a", "#bfe3e6"),
    P("화산 섬", "#f1e4dc", "#3a1f17", "#b03a1a", "#2f6b5a", "#f2cdb8"),
    P("밤 항해", "#1a2433", "#f0e6cf", "#e0b25a", "#7fc4c0", "#6b4d10"),
    P("먹물 지도", "#2a2118", "#f3e8d0", "#e3a857", "#8fc2a1", "#6b4a10"),
    P("라벤더 항로", "#f1ecf7", "#2c2140", "#6a4c9c", "#b4541e", "#e0d4f2")
  ]);

  /* ---- 5. 퀘스트 카드: 게임 화면 (겉: 올린 면 + 왼쪽 굵은 선, 각진 모서리) ---- */
  var SEG = "repeating-linear-gradient(90deg,#000 0 28px,transparent 28px 32px)";
  var CHEV = "<path d='M0 560L640 200V330L0 690Z'/><path fill-opacity='.6' d='M0 700L640 340V470L0 830Z'/><path fill-opacity='.3' d='M0 840L640 480V610L0 970Z'/>";
  var PIPS = [80, 200, 320, 440].map(function (x, i) { return "<path d='M" + x + " 130l44 44-44 44-44-44z'" + (i === 3 ? " fill-opacity='.35'" : "") + "/>"; }).join("");
  fam({
    id: "fm-upper-2", pack: "05", sub: "upper", name: "퀘스트 카드",
    desc: "게임 화면처럼 각진 카드와 칸으로 나뉜 진행 막대. 미션형 · 프로젝트 수업에 맞습니다.",
    fonts: { display: "gugi", body: "pretendard" }, titleWeight: 400, radius: 0,
    css: COMMON.concat([
      "@ .slide{background-image:repeating-linear-gradient(135deg,rgba(255,255,255,.03) 0 2px,transparent 2px 24px),repeating-linear-gradient(135deg,transparent 0 12px,rgba(0,0,0,.03) 12px 14px,transparent 14px 24px)}",
      "@ .deco::before{content:'';position:absolute;left:0;right:0;top:0;height:12px;background:var(--accent);-webkit-mask:repeating-linear-gradient(90deg,#000 0 54px,transparent 54px 60px);mask:repeating-linear-gradient(90deg,#000 0 54px,transparent 54px 60px)}",
      "@ .foot::before,@ .foot .prog{height:10px;bottom:-14px;border-radius:0;-webkit-mask-image:" + SEG + ";mask-image:" + SEG + "}",
      "@ .eyebrow::before{content:'';flex:none;width:14px;height:14px;background:var(--accent2);transform:rotate(45deg)}",
      "@ .title::after{content:'';display:block;height:8px;width:420px;max-width:100%;margin-top:12px;background:linear-gradient(90deg,var(--accent) 0 70%,var(--accent2) 70% 76%,var(--line) 76% 100%);transform:skewX(-30deg);transform-origin:0 0}",
      "@ ul.pts li::before{left:5px;top:.6em;width:14px;height:14px;border-radius:0;transform:rotate(45deg);background:var(--accent)}"
    ], K.skin({ surface: "raised", band: "solid" }), [
      BOXR("border-radius:0;border-left:8px solid var(--accent)"),
      "@ .slide .side.right{border-left-color:var(--accent2)}",
      "@ .cards .card::before{border-radius:0}@ .key:not(.key-line){border-radius:0}@ .key-chip{border-radius:0}@ .opt,@ .ord{border-radius:0}@ .rec-chip{border-radius:0}",
      R([".num"], "border-top-color:var(--accent)"), R([".num:first-child", ".num.hl"], "border-top-color:var(--accent2)")
    ], K.cover(), K.panel("cover", "background:var(--accent);" + K.mask(CHEV), "background:var(--accent2);" + K.mask(PIPS)),
    K.section(), K.panel("section", "background:var(--accent-ink);opacity:.3;" + K.mask(CHEV)),
    K.finale(), K.panel("finale", "background:var(--accent);" + K.mask(CHEV), "background:var(--accent2);" + K.mask(PIPS)))
  }, [
    P("마나 보라", "#14122b", "#f1efff", "#9d8cff", "#ff9f43", "#5a3fd0"),
    P("용암 빨강", "#200f10", "#fff1ee", "#ff6b57", "#ffd166", "#7a2b1a"),
    P("요정 숲", "#0f2218", "#eafbef", "#5fd68a", "#ffd166", "#1f6b3a"),
    P("얼음 마법", "#0c1f2e", "#e8f6ff", "#5ec8ff", "#ffb347", "#1d5b86"),
    P("황금 보물", "#221b0b", "#fff7dc", "#ffc83d", "#6fd0c4", "#7a5a00"),
    P("사이버 분홍", "#1d1030", "#fdeeff", "#ff5fc8", "#5eead4", "#7a1f66"),
    P("밝은 모험", "#f4f6ff", "#1a1d3a", "#4c4fe0", "#d9480f", "#dfe3ff"),
    P("민트 스테이지", "#eefcf6", "#0f2f26", "#0b8a6a", "#c2410c", "#c8f5e3"),
    P("레몬 퀘스트", "#fffbe6", "#2d2a05", "#7c8a00", "#c2410c", "#fff09a"),
    P("철갑 회색", "#1c2026", "#eef1f5", "#9fb4cc", "#ff9a62", "#46566a")
  ]);

  /* ---- 6. 만화 칸: 굵은 테두리 칸 + 망점 (겉: 눌린 그림자, 각진 모서리) ---- */
  var BURST = "<path d='" + burstPts(320, 450, 290, 205, 14) + "'/>";
  var BURST_SHADOW = "<path d='" + burstPts(338, 468, 290, 205, 14) + "'/>";
  fam({
    id: "fm-upper-3", pack: "05", sub: "upper", name: "만화 칸",
    desc: "망점 무늬 바탕에 굵은 테두리 칸과 폭발 무늬. 토론 · 이야기 중심 수업에 맞습니다.",
    fonts: { display: "bagelfatone", body: "pretendard" }, titleWeight: 900, radius: 0,
    css: COMMON.concat([
      "@ .slide{background-image:radial-gradient(rgba(0,0,0,.09) 1.6px,transparent 2.2px);background-size:16px 16px}",
      "@ .deco::before{content:'';position:absolute;right:0;top:0;width:64px;height:64px;background:var(--accent);clip-path:polygon(0 0,100% 0,100% 100%)}",
      "@ .deco::after{content:'';position:absolute;left:0;bottom:0;width:56px;height:56px;background:var(--ink);clip-path:polygon(0 0,0 100%,100% 100%)}",
      "@ .eyebrow .eb{display:inline-block;background:var(--ink);color:var(--sheet);padding:2px 16px}",
      "@ .title::after{content:'';display:block;width:200px;height:14px;margin-top:12px;background:var(--accent);box-shadow:6px 6px 0 var(--ink)}",
      "@ ul.pts li::before{left:2px;top:.5em;width:20px;height:20px;border-radius:0;background:var(--accent);border:3px solid var(--ink);transform:rotate(12deg)}"
    ], K.skin({ surface: "pop", band: "solid" }), [
      BOXR("border:5px solid var(--ink);border-radius:0;box-shadow:8px 8px 0 var(--ink)"),
      "@ .slide .side.right{background:var(--accent-soft)}",
      "@ .cards .card::before{border-radius:0}@ .key:not(.key-line){border-radius:0}@ .key-chip{border-radius:0}",
      R([".num"], "border-top:8px solid var(--ink)"), R([".num:first-child", ".num.hl"], "border-top-color:var(--accent)"),
      "@ .opt,@ .ord{border:4px solid var(--ink);border-radius:0;box-shadow:5px 5px 0 var(--ink)}",
      R(["figure.ph img"], "border:6px solid var(--ink);border-radius:0;box-shadow:8px 8px 0 var(--ink)")
    ], K.cover(), K.panel("cover", "background:var(--accent);" + K.mask(BURST), "background:var(--ink);" + K.mask(BURST_SHADOW)),
    K.section(), K.panel("section", "background:var(--accent-ink);opacity:.25;" + K.mask(BURST)),
    K.finale(), K.panel("finale", "background:var(--accent);" + K.mask(BURST), "background:var(--ink);" + K.mask(BURST_SHADOW)))
  }, [
    P("팝 노랑", "#fffdf2", "#151515", "#e8333a", "#1668e0", "#ffe34d"),
    P("팝 파랑", "#f2f8ff", "#0f1b33", "#1e6bff", "#e0334f", "#ffe34d"),
    P("팝 초록", "#f3fff3", "#0d2a12", "#1a9a42", "#e0472a", "#fff176"),
    P("팝 보라", "#faf3ff", "#20103a", "#8a3ffc", "#d96000", "#ffe14d"),
    P("팝 주황", "#fff6ec", "#2a1405", "#e85d00", "#1565c0", "#ffe14d"),
    P("팝 분홍", "#fff0f7", "#3a0d27", "#e0206f", "#00808a", "#ffe84d"),
    P("팝 청록", "#effffe", "#06302f", "#00867c", "#d63e3e", "#fff176"),
    P("흑백 신문", "#f7f7f2", "#111111", "#3a3a3a", "#c92a2a", "#ffe94d"),
    P("밤 만화", "#151826", "#f4f4ff", "#ffd23f", "#4cc9f0", "#6e5b00"),
    P("네온 만화", "#1b1033", "#ffffff", "#00e0b0", "#ff4fa3", "#6a2a80")
  ]);

  /* ================= 행사 안내 ================= */

  /* ---- 7. 초대장 봉투: 항공 우편 테두리와 우표 (겉: 선 면 + 안쪽 가는 줄). 합친 디자인(펜팔 편지로 합침)이지만 이미 만든 덱이 쓰므로 같이 고쳤다 ---- */
  var AIR = "repeating-linear-gradient(135deg,var(--accent) 0 22px,var(--sheet) 22px 34px,var(--accent2) 34px 56px,var(--sheet) 56px 68px)";
  var STAMP = "<rect x='150' y='140' width='340' height='420' fill='none' stroke='#000' stroke-width='18' stroke-dasharray='1 22' stroke-linecap='round'/>" +
    "<rect x='190' y='180' width='260' height='340' fill='none' stroke='#000' stroke-width='10'/><circle cx='320' cy='310' r='64'/><path d='M222 490q98-130 196 0z'/>";
  var POSTMARK = "<g fill='none' stroke='#000' stroke-linecap='round'><circle cx='440' cy='660' r='92' stroke-width='8'/><circle cx='440' cy='660' r='66' stroke-width='4'/>" +
    "<path d='M90 620q40-28 80 0t80 0t80 0M90 670q40-28 80 0t80 0t80 0M90 720q40-28 80 0t80 0t80 0' stroke-width='8'/></g>";
  fam({
    id: "fm-notice-1", pack: "05", sub: "notice", name: "초대장 봉투",
    desc: "항공 우편 줄무늬 테두리와 겹줄 카드. 표지는 우표와 소인 무늬. 학부모 초대 · 행사 안내에 맞습니다.",
    fonts: { display: "myeongjo", body: "pretendard" }, titleWeight: 800, radius: 4,
    css: COMMON.concat([
      "@ .deco::before{content:'';position:absolute;left:0;right:0;top:0;height:18px;background:" + AIR + "}",
      "@ .deco::after{content:'';position:absolute;left:0;right:0;bottom:0;height:18px;background:" + AIR + "}",
      "@ .eyebrow .eb{letter-spacing:.12em}",
      "@ .title::after{content:'';display:block;width:150px;height:0;margin-top:14px;border-top:5px double var(--accent2)}",
      "@ ul.pts li::before{left:4px;top:.55em;width:12px;height:12px;border-radius:50%;background:var(--accent);box-shadow:0 0 0 3px var(--card),0 0 0 5px var(--accent)}"
    ], K.skin({ surface: "outline", band: "solid" }), [
      BOXR("border:2px solid var(--accent);border-radius:3px;outline:1px solid var(--accent);outline-offset:-8px;box-shadow:none"),
      "@ .slide .side.right{border-color:var(--accent2);outline-color:var(--accent2)}",
      "@ .cards .card::before{border-radius:3px}@ .key:not(.key-line){border-radius:0}@ .key-chip{border-radius:0}",
      R([".num"], "border-top:4px double var(--accent)"), R([".num:first-child", ".num.hl"], "border-top-color:var(--accent2)"),
      "@ .opt,@ .ord{border:2px solid var(--accent);border-radius:3px}",
      R(["figure.ph img"], "border:10px solid var(--card);outline:2px solid var(--accent);border-radius:2px")
    ], K.cover(), K.panel("cover", "background:var(--accent2);" + K.mask(STAMP), "background:var(--accent);" + K.mask(POSTMARK)),
    K.section(), K.panel("section", "background:var(--accent-ink);opacity:.3;" + K.mask(STAMP)),
    K.finale(), K.panel("finale", "background:var(--accent2);" + K.mask(STAMP), "background:var(--accent);" + K.mask(POSTMARK)))
  }, [
    P("쪽빛 우편", "#fbf7ee", "#26303f", "#2a4f8a", "#c2402b", "#f4e3b0"),
    P("와인 초대", "#fbf5f3", "#3a1620", "#8c2a3f", "#8a5d00", "#f3dfc4"),
    P("숲 초록", "#f6f8f0", "#1d2e22", "#2f6b45", "#a0522d", "#e6eab8"),
    P("금빛 편지", "#fdf8e8", "#35290d", "#8a6a12", "#1f5f7a", "#f5e2a0"),
    P("장미 초대", "#fdf3f4", "#43202a", "#c14b6b", "#3a7d6e", "#f9d6de"),
    P("하늘 편지", "#f1f8fc", "#17303f", "#1f7fb0", "#c2552b", "#d3ebf7"),
    P("보라 초대", "#f7f3fb", "#2b1f42", "#6b46a8", "#b0561f", "#e5d9f3"),
    P("먹색 정장", "#f4f4f1", "#1b1b1b", "#333c4d", "#a52b2b", "#e8e2c8"),
    P("밤 초대", "#141c33", "#f6efdc", "#e6c067", "#8fb8e8", "#6b5415"),
    P("올리브 편지", "#f4f5e6", "#2a2d12", "#667a1f", "#b5472a", "#e3e8a8")
  ]);

  /* ---- 8. 큰 날짜 포스터: 찢는 달력 (겉: 괘선 면, 위 굵은 줄 10) ---- */
  var CAL = (function () {
    var s = "<rect x='120' y='140' width='400' height='560' rx='16' fill='none' stroke='#000' stroke-width='12'/><path d='M120 156a16 16 0 0 1 16-16H504a16 16 0 0 1 16 16V250H120z'/><rect x='200' y='96' width='26' height='76' rx='13'/><rect x='414' y='96' width='26' height='76' rx='13'/>", r, c;
    for (r = 0; r < 4; r++) for (c = 0; c < 5; c++) s += "<rect x='" + (156 + c * 70) + "' y='" + (290 + r * 100) + "' width='50' height='66' rx='6' fill-opacity='" + (r === 2 && c === 2 ? 1 : 0.3) + "'/>";
    return s;
  })();
  var CAL_RING = "<circle cx='321' cy='455' r='58' fill='none' stroke='#000' stroke-width='12'/>";
  fam({
    id: "fm-notice-2", pack: "05", sub: "notice", name: "큰 날짜 포스터",
    desc: "굵은 세로 띠와 위 굵은 줄 칸, 표지는 찢는 달력 무늬. 행사 · 발표회 안내에 맞습니다.",
    fonts: { display: "gasoekone", body: "pretendard" }, titleWeight: 900, radius: 0,
    css: COMMON.concat([
      "@ .deco::before{content:'';position:absolute;left:0;top:0;bottom:0;width:44px;background:var(--accent)}",
      "@ .deco::after{content:'';position:absolute;left:0;right:0;bottom:0;height:12px;background:var(--accent2)}",
      "@ .eyebrow .eb{display:inline-block;background:var(--accent);color:var(--accent-ink);padding:2px 32px 2px 16px;clip-path:polygon(0 0,100% 0,calc(100% - 16px) 50%,100% 100%,0 100%)}",
      "@ .title::after{content:'';display:block;width:120px;height:12px;background:var(--accent2);margin-top:14px}",
      "@ ul.pts li::before{left:2px;top:.6em;width:16px;height:16px;border-radius:0;background:var(--accent);transform:skewX(-12deg)}"
    ], K.skin({ surface: "rule", band: "solid" }), [
      BOXR("border-top:10px solid var(--accent);border-radius:0"),
      "@ .slide .side.right{border-top-color:var(--accent2)}",
      "@ .cards .card::before{border-radius:0}@ .key:not(.key-line){border-radius:0}@ .key-chip{border-radius:0}",
      R([".num"], "border-top-width:10px;border-top-color:var(--accent)"),
      "@ .opt,@ .ord{border:0;border-bottom:6px solid var(--accent);border-radius:0}",
      R(["figure.ph img"], "border-radius:0;border-bottom:10px solid var(--accent);box-shadow:none")
    ], K.cover(), K.panel("cover", "background:var(--accent);" + K.mask(CAL), "background:var(--accent2);" + K.mask(CAL_RING)),
    K.section(), K.panel("section", "background:var(--accent-ink);opacity:.3;" + K.mask(CAL)),
    K.finale(), K.panel("finale", "background:var(--accent);" + K.mask(CAL), "background:var(--accent2);" + K.mask(CAL_RING)))
  }, [
    P("포스터 빨강", "#fffaf5", "#1a1210", "#e03a2f", "#0b5cff", "#ffd43b"),
    P("포스터 파랑", "#f5f9ff", "#0b1a33", "#1456e0", "#e04a28", "#ffd43b"),
    P("포스터 노랑", "#fffdf0", "#231f05", "#ffc800", "#c2255c", "#ffe566"),
    P("포스터 초록", "#f3fbf4", "#0e2415", "#188f43", "#e05a10", "#ffe45c"),
    P("포스터 보라", "#f8f4ff", "#1c0f38", "#6d3bd9", "#e0397a", "#ffe45c"),
    P("포스터 주황", "#fff6ee", "#2b1304", "#ff6a13", "#0b6bcb", "#ffe45c"),
    P("포스터 청록", "#f0fffd", "#05302d", "#00998a", "#e04a4a", "#fff06a"),
    P("포스터 분홍", "#fff2f6", "#3a0b21", "#e8266f", "#0a7f8c", "#ffe45c"),
    P("먹 포스터", "#15151a", "#f7f4ea", "#ffd23f", "#ff6a4d", "#6b5700"),
    P("남색 포스터", "#0f1b3a", "#f3f6ff", "#ffb703", "#5cc8ff", "#6b4e00")
  ]);

  /* ---- 9. 티켓 절취선: 구멍 난 입장권 (겉: 올린 면 + 점선 테두리) ---- */
  function barcode(c, w, h, b) { return "repeating-linear-gradient(90deg,var(--" + c + ") 0 3px,transparent 3px 7px,var(--" + c + ") 7px 8px,transparent 8px 12px,var(--" + c + ") 12px 16px,transparent 16px 19px) 50% calc(100% - " + (b || 36) + "px)/" + (w || 112) + "px " + (h || 64) + "px no-repeat"; }
  function ticket(bgc, dash, x) {
    x = x || 1332;
    return "radial-gradient(circle at " + x + "px 0,var(--accent) 0 24px,transparent 25px),radial-gradient(circle at " + x + "px 100%,var(--accent) 0 24px,transparent 25px),repeating-linear-gradient(0deg,var(--" + dash + ") 0 12px,transparent 12px 24px) " + (x - 2) + "px 40px/4px calc(100% - 80px) no-repeat,linear-gradient(var(--" + bgc + "),var(--" + bgc + "))";
  }
  var TICKET = "<path d='M124 230H516A24 24 0 0 1 540 254V394A36 36 0 0 0 540 466V606A24 24 0 0 1 516 630H124A24 24 0 0 1 100 606V466A36 36 0 0 0 100 394V254A24 24 0 0 1 124 230Z' fill='none' stroke='#000' stroke-width='12'/>" +
    "<path d='M400 262V598' stroke='#000' stroke-width='8' stroke-dasharray='14 14' fill='none'/><path d='M250 360l22 52 56 4-43 36 14 55-49-30-49 30 14-55-43-36 56-4z'/>";
  var BARS = [0, 1, 3, 4, 6, 8, 9, 11, 13, 14].map(function (n, i) { return "<rect x='" + (430 + n * 5) + "' y='360' width='" + (i % 3 === 0 ? 6 : 3) + "' height='140'/>"; }).join("");
  fam({
    id: "fm-notice-3", pack: "05", sub: "notice", name: "티켓 절취선",
    desc: "장면 가장자리가 구멍 난 입장권. 오른쪽 이 떼는 칸에 바코드, 카드는 점선 테두리입니다. 공연 · 체험 행사 안내에 맞습니다.",
    fonts: { display: "plex", body: "pretendard" }, titleWeight: 700, radius: 14,
    css: COMMON.concat([
      "@ .slide{background-color:var(--accent)}",
      "@ .deco::before{content:'';position:absolute;inset:34px;border-radius:22px;background:" + ticket("sheet", "accent", 1508) + "}",
      "@ .deco::after{content:'초대권';position:absolute;right:34px;top:34px;bottom:34px;width:58px;display:flex;align-items:center;justify-content:center;writing-mode:vertical-rl;text-orientation:upright;font-family:var(--f-display);font-weight:700;font-size:24px;letter-spacing:.3em;color:var(--accent-text);padding-top:8px;background:" + barcode("ink", 34, 46, 26) + "}",
      "@ .eyebrow .eb{display:inline-block;border:2px solid var(--accent);padding:0 16px;border-radius:999px;color:var(--accent-text)}",
      "@ .title::after{content:'';display:block;margin-top:14px;border-top:5px dotted var(--accent)}",
      "@ ul.pts li::before{left:3px;top:.5em;width:18px;height:18px;border-radius:50%;background:none;border:4px solid var(--accent)}"
    ], K.skin({ surface: "raised", band: "solid" }), [
      BOXR("border:2px dashed var(--accent);border-radius:14px"),
      "@ .slide .side.right{border-color:var(--accent2)}@ .opt-col.rec{border-style:solid}",
      "@ .cards .card::before{border-radius:14px}@ .key:not(.key-line){border-radius:14px}@ .opt,@ .ord{border:2px dashed var(--accent);border-radius:14px}",
      R([".num"], "border-top:5px dotted var(--accent)"), R([".num:first-child", ".num.hl"], "border-top-color:var(--accent2)"),
      R(["figure.ph img"], "border:8px solid var(--card);outline:2px dashed var(--accent);border-radius:14px;box-shadow:none")
    ], K.cover(), K.panel("cover", "background:var(--accent);" + K.mask(TICKET), "background:var(--accent2);" + K.mask(BARS)),
    K.section(), K.panel("section", "background:var(--accent-ink);opacity:.3;" + K.mask(TICKET)),
    K.finale(), K.panel("finale", "background:var(--accent);" + K.mask(TICKET), "background:var(--accent2);" + K.mask(BARS)))
  }, [
    P("극장 빨강", "#fffaf6", "#2a1816", "#c1272d", "#1d5e8a", "#ffe3b0"),
    P("콘서트 남색", "#f6f8ff", "#121c3a", "#2447b8", "#c2410c", "#dce5ff"),
    P("축제 주황", "#fff7ee", "#3a1d08", "#d9650a", "#1b6e8c", "#ffe0b8"),
    P("놀이공원 초록", "#f2fbf4", "#112a1a", "#1c8c4e", "#c8412d", "#d3f2dc"),
    P("영화관 보라", "#f7f2fc", "#281445", "#7236c8", "#b8531f", "#e6d8f8"),
    P("박람회 청록", "#eefbfb", "#0c2e30", "#0f8f8f", "#c24a1f", "#c9f1f1"),
    P("공연 분홍", "#fff1f5", "#3d0f26", "#d12e6e", "#1a7a86", "#ffd6e5"),
    P("금빛 입장권", "#fffbea", "#2e2406", "#b8860b", "#7a2e1a", "#fbe7a1"),
    P("심야 극장", "#181a2b", "#f5f1ff", "#ff7a59", "#8bd0ff", "#7a3a20"),
    P("흑백 필름", "#1d1d1f", "#f5f5f5", "#e8e8e8", "#ffb84d", "#5c4a00")
  ]);
})(typeof window !== "undefined" ? window : globalThis);

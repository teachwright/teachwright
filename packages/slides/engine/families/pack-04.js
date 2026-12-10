/* 디자인 묶음 04: 음악 · 미술 · 체육 (디자인 9개 × 색 10가지)
   겉 · 표지 · 마무리 · 장 표지는 DeckKit 도우미가 만들고, 템플릿은 색 · 모서리 · 무늬 한 가지 · 고유 꾸밈만 정한다.
   무늬 칸은 오른쪽 640 × 900 이라 K.mask 그림의 좌표도 그 칸 기준이다. */
(function (g) {
  "use strict";
  var F = g.DeckFamilies || (g.DeckFamilies = []);
  var K = g.DeckKit;

  /* 색 한 벌: 바탕·글·보조글·선·카드·강조·강조 위 글·보조 강조·형광펜(·강조 글) */
  function P(name, sheet, ink, muted, line, card, accent, accentInk, accent2, mark, accentText) {
    return {
      name: name,
      vars: {
        bg: sheet, sheet: sheet, ink: ink, muted: muted, line: line, card: card,
        accent: accent, "accent-text": accentText || accent, "accent-ink": accentInk, accent2: accent2, mark: mark
      }
    };
  }
  /* 색 10가지 모두 K.tone()으로 감싼다(바탕 강조색 섞기 · 카드 밝기 · 글자 대비) */
  function toned(list) { return list.map(function (p) { return { name: p.name, vars: K.tone(p.vars) }; }); }
  /* 상자 열두 가지에 같은 규칙을 준다. 상자 일부만 고치면 검사에서 오류가 된다 */
  function boxes(decls) { return K.BOX.map(function (s) { return "@ " + s; }).join(",") + "{" + decls + "}"; }

  /* ---------- 무늬 그림 도우미 (640 × 900 칸 좌표, 검정 = 보이는 곳) ---------- */
  function R(x, y, w, h) { return "<rect x='" + x + "' y='" + y + "' width='" + w + "' height='" + h + "'/>"; }
  function C(cx, cy, r) { return "<circle cx='" + cx + "' cy='" + cy + "' r='" + r + "'/>"; }
  function RING(cx, cy, r, w) { return "<circle cx='" + cx + "' cy='" + cy + "' r='" + r + "' fill='none' stroke='#000' stroke-width='" + w + "'/>"; }
  function E(cx, cy, rx, ry, rot) { return "<ellipse cx='" + cx + "' cy='" + cy + "' rx='" + rx + "' ry='" + ry + "' transform='rotate(" + (rot || 0) + " " + cx + " " + cy + ")'/>"; }
  function POLY(pts) { return "<polygon points='" + pts + "'/>"; }
  /* 비스듬한 띠 한 줄: x에서 시작해 w 너비, 아래로 갈수록 160 왼쪽으로 기운다 */
  function SLANT(x, w) { return POLY(x + ",0 " + (x + w) + ",0 " + (x + w - 160) + ",900 " + (x - 160) + ",900"); }
  /* 오선 다섯 줄 · 음표(머리 + 기둥) */
  function STAFF(y0, gap, x0, x1) { var s = ""; for (var k = 0; k < 5; k++) s += R(x0, y0 + k * gap, x1 - x0, 2); return s; }
  function NOTES(y0, gap, list) {
    return list.map(function (n) {
      var y = y0 + n[1] * gap / 2;
      return E(n[0], y, 13, 9.5, -20) + R(n[0] + 11, y - 78, 3, 78);
    }).join("");
  }
  /* 점 격자(전광판) */
  function DOTS(x0, y0, nx, ny, step, r) {
    var s = "";
    for (var i = 0; i < nx; i++) for (var j = 0; j < ny; j++) s += C(x0 + i * step, y0 + j * step, r);
    return s;
  }

  /* ---------- 음악 그림 도우미(내용 장면 위 상단 오선) ---------- */
  function staffLayer(x, y, w, gap, color) {
    return "repeating-linear-gradient(to bottom," + color + " 0 2px,transparent 2px " + gap + "px) " + x + "px " + y + "px/" + w + "px " + (gap * 4 + 2) + "px no-repeat";
  }
  function barLayer(x, y, h, w, color) {
    return "linear-gradient(" + color + "," + color + ") " + x + "px " + y + "px/" + w + "px " + h + "px no-repeat";
  }
  var M1_TOP = [staffLayer(64, 14, 1472, 14, "var(--line)"), barLayer(64, 14, 58, 3, "var(--ink)"), barLayer(71, 14, 58, 1, "var(--ink)"), barLayer(1533, 14, 58, 3, "var(--ink)")].join(",");

  /* 공통 바탕 규칙: 어두운 색에서도 글이 읽히게 */
  var SHARED = [
    "@ .stack-bar .s0{color:var(--accent-ink)}@ .stack-bar .s1{color:var(--sheet)}",
    "@ .act-timer.done{color:var(--sheet)}@ ol.mk-notes li b{color:var(--sheet)}",
    "@ .doc-card{color:var(--ink)}@ .doc-from{color:var(--muted)}@ .doc-text mark sup{color:var(--accent2)}",
    "@ .qa,@ .exp,@ .tip{background:var(--sheet);color:var(--ink);outline:2px solid var(--line)}",
    "@ .key-chip{background:var(--accent);color:var(--accent-ink)}"
  ];
  function withShared(list) { return list.concat(SHARED); }

  /* =================================================================
     음악 1 · 오선지: 다섯 줄 보표 위에 음표가 놓인 악보 지면 (겉: 괘선 면)
     ================================================================= */
  var M1_PALS = [
    P("악보 크림", "#fbf8f0", "#1c1a17", "#5d584f", "#cfc6b2", "#f3eee1", "#1f3a5f", "#ffffff", "#b3342b", "#ffe08a"),
    P("먹물", "#ffffff", "#111111", "#55555b", "#c9c9cf", "#f2f2f4", "#111111", "#ffffff", "#c4262e", "#ffe45c"),
    P("금빛 바로크", "#f7f0dc", "#2a2112", "#66583a", "#d4c392", "#efe5c8", "#7a5a12", "#ffffff", "#8c2f1f", "#f5d56a"),
    P("쪽빛 밤", "#14213d", "#f4f1e6", "#b7c0d6", "rgba(244,241,230,.28)", "rgba(255,255,255,.07)", "#fca311", "#14213d", "#ff9a85", "rgba(252,163,17,.38)"),
    P("와인 벨벳", "#2b0f1a", "#fbeef0", "#d9b4bd", "rgba(251,238,240,.26)", "rgba(255,255,255,.07)", "#e9b7c3", "#2b0f1a", "#ffb347", "rgba(255,179,71,.38)"),
    P("숲 녹음", "#f3f6ee", "#17261b", "#4d6152", "#c3d1bd", "#e8efe0", "#2d5a3d", "#ffffff", "#b5532d", "#e3f08a"),
    P("분홍 왈츠", "#fff5f7", "#2d1520", "#744b5c", "#efc7d3", "#fde8ee", "#b4235f", "#ffffff", "#3b5bdb", "#ffd6e3"),
    P("하늘 보표", "#eef5fb", "#10263d", "#4a6178", "#bcd2e6", "#e1edf8", "#1c64b8", "#ffffff", "#c2410c", "#ffe08a"),
    P("재즈 보라", "#1d1530", "#f2ecff", "#c1b3e0", "rgba(242,236,255,.26)", "rgba(255,255,255,.07)", "#b79bff", "#1d1530", "#ff9ecb", "rgba(183,155,255,.42)"),
    P("먹빛 주황", "#f4f2ee", "#1d1d1b", "#5b5953", "#cfcac0", "#ebe8e1", "#a8380a", "#ffffff", "#1d4e89", "#ffd27a")
  ];
  var M1 = toned(M1_PALS);
  F.push({
    id: "fm-music-1", pack: "04", sub: "music",
    name: "오선지", desc: "다섯 줄 보표와 음표가 깔린 악보 지면. 글머리는 음표, 카드는 마디. 음악·노래·악기 수업에 어울립니다.",
    fonts: { display: "hahmlet", body: "pretendard" }, titleWeight: 700, radius: 0,
    vars: M1[0].vars, palettes: M1,
    css: withShared([
      "@ .deco{background:" + M1_TOP + "}",
      "@ .deco::before{content:'♪';position:absolute;left:92px;top:12px;font-size:44px;line-height:1.2;color:var(--accent2)}",
      "@ .eyebrow::before{content:'';flex:none;width:6px;height:24px;border-left:3px solid var(--ink);border-right:1px solid var(--ink)}",
      "@ .eyebrow{letter-spacing:.06em}",
      "@ .title::after{content:'';display:block;width:240px;height:26px;margin-top:8px;background:repeating-linear-gradient(to bottom,var(--ink) 0 2px,transparent 2px 6px)}",
      "@ ul.pts li::before{left:2px;top:.62em;width:17px;height:12px;border-radius:50%;transform:rotate(-20deg);background:var(--accent)}",
      "@ ul.pts li::after{content:'';position:absolute;left:16px;top:.18em;width:3px;height:.84em;background:var(--accent)}",
      "@ .side.right ul.pts li::before,@ .side.right ul.pts li::after{background:var(--accent2)}",
      "@ .tbl thead th{background:var(--ink);color:var(--sheet);border-radius:0!important}",
      "@ .foot::before{height:2px;background:var(--ink)}@ .foot .prog{height:4px;background:var(--accent2);border-radius:0}"
    ]).concat(
      K.skin({ surface: "rule", band: "soft" }),
      K.cover(),
      K.panel("cover", "background:var(--accent);" + K.mask(NOTES(560, 26, [[120, 6], [200, 5], [280, 4], [360, 5], [440, 3], [520, 4]])),
        "background:var(--muted);" + K.mask(STAFF(560, 26, 40, 600) + R(40, 560, 3, 104) + R(597, 560, 3, 104))),
      K.section(),
      K.panel("section", "background:var(--accent-ink);" + K.mask(NOTES(380, 26, [[110, 2], [200, 4], [300, 3], [400, 5], [500, 2]])),
        "background:var(--pop);" + K.mask(STAFF(380, 26, 40, 600) + R(40, 380, 3, 104) + R(597, 380, 3, 104))),
      K.finale(),
      K.panel("finale", "background:var(--accent-ink);" + K.mask(R(560, 430, 3, 104) + R(596, 430, 8, 104) + STAFF(430, 26, 40, 600)),
        "background:var(--pop);" + K.mask(NOTES(430, 26, [[120, 3], [220, 5], [330, 4], [440, 2]])))
    ),
    palettes: M1
  });

  /* =================================================================
     음악 2 · 공연 티켓: 무대 조명 아래 입장권 (겉: 올린 면, 모서리 12)
     ================================================================= */
  var M2_PALS = [
    P("무대 검정", "#15101f", "#f7f2ea", "#c9c0d6", "rgba(255,255,255,.26)", "#241a36", "#ffb020", "#1a1000", "#ff6b8b", "rgba(255,176,32,.32)"),
    P("붉은 커튼", "#1f0b10", "#fff1ee", "#e0bdb8", "rgba(255,255,255,.26)", "#34131b", "#ff6a57", "#2a0606", "#ffd166", "rgba(255,106,87,.35)"),
    P("네온 청록", "#07161c", "#eafcff", "#a9d3dc", "rgba(255,255,255,.26)", "#0e2a35", "#2ee6d6", "#032421", "#ff7ac8", "rgba(46,230,214,.3)"),
    P("재즈 남색", "#0f1a35", "#f1f4ff", "#b8c3e6", "rgba(255,255,255,.26)", "#192a55", "#ffd23f", "#1b1500", "#7fd6ff", "rgba(255,210,63,.3)"),
    P("록 보라", "#1c0f2e", "#f6efff", "#cbb6e8", "rgba(255,255,255,.26)", "#2d1a4a", "#d18bff", "#1d0a2e", "#ffd24d", "rgba(209,139,255,.35)"),
    P("클래식 금", "#1a1712", "#f6f0e0", "#cfc5a8", "rgba(255,255,255,.24)", "#2a251b", "#d9b45a", "#1b1405", "#e8836b", "rgba(217,180,90,.32)"),
    P("낮 공연", "#fff7ea", "#241a10", "#6a5a44", "#e4d3b4", "#ffffff", "#c2410c", "#ffffff", "#1f5f8b", "#ffd88a"),
    P("라벤더 낮", "#f3efff", "#1d1633", "#5c5380", "#d4cbf0", "#ffffff", "#5b3fd0", "#ffffff", "#b4400a", "#ffe08a"),
    P("에메랄드 극장", "#08201a", "#eafff6", "#a7d6c4", "rgba(255,255,255,.26)", "#0f3a2f", "#f2c14e", "#1d1500", "#ff8f80", "rgba(242,193,78,.3)"),
    P("분홍 팝", "#230f22", "#fff0fa", "#e0b8d6", "rgba(255,255,255,.26)", "#3a1a39", "#ff5fb0", "#2a0018", "#7ee0ff", "rgba(255,95,176,.35)")
  ];
  var M2 = toned(M2_PALS);
  var M2_GLOW = "radial-gradient(ellipse 900px 380px at 50% -140px,color-mix(in srgb,var(--accent) 12%,transparent),transparent 70%)";
  var M2_DOTS = "radial-gradient(circle,var(--line) 4px,transparent 5px) 22px 18px/16px 36px repeat-y,radial-gradient(circle,var(--line) 4px,transparent 5px) 1562px 18px/16px 36px repeat-y";
  /* 입장권: 둘레 반원 구멍은 칸 바탕색 원으로, 가운데 찢는 선은 점선 */
  var M2_TICKET = R(60, 120, 520, 660).replace("/>", " rx='28'/>");
  var M2_STUB = "<line x1='440' y1='150' x2='440' y2='770' stroke='#000' stroke-width='6' stroke-dasharray='18 14'/>" + C(60, 450, 34) + C(580, 450, 34);
  var M2_PLEAT = (function () { var s = ""; for (var i = 0; i < 10; i++) s += R(i * 64, 0, 30, 900); return s; })();
  F.push({
    id: "fm-music-2", pack: "04", sub: "music",
    name: "공연 티켓", desc: "무대 조명과 입장권 모양 카드, 붉은 막이 내려오는 마무리. 발표회·공연 감상·악기 소개 수업에 어울립니다.",
    fonts: { display: "bagelfatone", body: "pretendard" }, titleWeight: 400, radius: 12,
    vars: M2[0].vars, palettes: M2,
    css: withShared([
      "@ .deco{background:" + M2_GLOW + "," + M2_DOTS + "}",
      "@ .eyebrow .eb{border:2px solid var(--accent);color:var(--accent-text);padding:0 18px;border-radius:999px;letter-spacing:.12em}",
      "@ .title::after{content:'';display:block;width:360px;margin-top:16px;border-top:4px dotted var(--line)}",
      "@ ul.pts li::before{width:14px;height:14px;border-radius:50%;background:var(--accent);top:.58em}",
      "@ .num{border:2px solid var(--line);border-radius:10px;background:var(--card)}@ .num:first-child,@ .num.hl{border-color:var(--accent)}",
      "@ .key{background:var(--card);border:2px dashed var(--accent);border-radius:8px}",
      "@ .tbl thead th{letter-spacing:.08em}",
      "@ .tags li{border-radius:6px;border-width:2px}",
      "@ .foot-n{border:2px solid var(--accent);color:var(--accent-text);border-radius:6px}@ .foot .prog{background:var(--accent)}"
    ]).concat(
      K.skin({ surface: "raised", band: "solid" }),
      [boxes("border-radius:12px;box-shadow:inset 0 8px 0 var(--accent),0 2px 0 var(--line),0 22px 36px -26px color-mix(in srgb,var(--ink) 50%,transparent)")],
      K.cover(),
      K.panel("cover", "background:var(--sheet);" + K.mask(M2_STUB), "background:var(--accent);" + K.mask(M2_TICKET)),
      K.section(),
      K.panel("section", "background:var(--accent2);" + K.mask(M2_PLEAT), "background:var(--mark);" + K.mask(E(320, 0, 260, 140, 0))),
      K.finale(),
      K.panel("finale", "background:var(--accent2);" + K.mask(M2_PLEAT + R(0, 0, 640, 78)), "background:var(--accent);" + K.mask(E(320, 450, 300, 260, 0)))
    ),
    palettes: M2
  });

  /* =================================================================
     음악 3 · 레코드: 검은 판과 건반 띠 (겉: 선 면, 모서리 16)
     ================================================================= */
  var M3_PALS = [
    P("카세트 크림", "#f4ead3", "#2b1d10", "#6b5840", "#d8c7a0", "#fbf3df", "#a8400f", "#ffffff", "#1f6e6a", "#f7d774"),
    P("하이파이 밤", "#17120d", "#f3e8d2", "#c9b99a", "rgba(243,232,210,.26)", "#271f17", "#ff8a3d", "#1c0e00", "#6fd1c8", "rgba(255,138,61,.32)"),
    P("민트 소다", "#eaf6f0", "#13302a", "#4a6f65", "#bcdacf", "#ffffff", "#0f766e", "#ffffff", "#c2410c", "#fff0a3"),
    P("레트로 분홍", "#fde8ea", "#35121b", "#7b4551", "#efbcc4", "#fff6f7", "#c4234f", "#ffffff", "#1f5f7a", "#ffe38a"),
    P("올리브 빈티지", "#ecefd9", "#222a10", "#59623a", "#cbd1a4", "#f8faea", "#566b1b", "#ffffff", "#b4491c", "#f3dc74"),
    P("하늘 LP", "#e6f1fa", "#0f2740", "#4a6a88", "#b7d0e6", "#ffffff", "#1d62b5", "#ffffff", "#c2410c", "#ffe08a"),
    P("보랏빛 소울", "#1e1430", "#f4ecff", "#c5b4e4", "rgba(244,236,255,.26)", "#2e2046", "#ffb347", "#231400", "#c9a7ff", "rgba(255,179,71,.32)"),
    P("와인 클럽", "#2a0f14", "#fdeee8", "#e0b9ae", "rgba(253,238,232,.26)", "#40181f", "#f0b26b", "#2a1000", "#ff8b8b", "rgba(240,178,107,.32)"),
    P("모래 노랑", "#f6ecc8", "#2c2208", "#6b5a22", "#dccb8a", "#fff9e0", "#8c4a00", "#ffffff", "#2d5d73", "#ffd54d"),
    P("청회색 스튜디오", "#e9ecf0", "#1b2330", "#566272", "#c4ccd6", "#ffffff", "#2f4a6d", "#ffffff", "#b03a0a", "#ffd77a")
  ];
  var M3 = toned(M3_PALS);
  /* 바깥 모서리의 동심원 홈(본문 칸 밖, 반지름 102 이내) */
  var M3_RINGS = "radial-gradient(circle at 100% 0,transparent 0 34px,var(--line) 35px 37px,transparent 38px 66px,var(--line) 67px 69px,transparent 70px 98px,var(--line) 99px 101px,transparent 102px)";
  F.push({
    id: "fm-music-3", pack: "04", sub: "music",
    name: "레코드", desc: "커다란 LP판과 건반 띠가 있는 레트로 음반 가게 느낌. 감상·음악 역사·장르 소개 수업에 어울립니다.",
    fonts: { display: "sunflower", body: "pretendard" }, titleWeight: 400, radius: 16,
    vars: M3[0].vars, palettes: M3,
    css: withShared([
      "@ .deco{background:" + M3_RINGS + "}",
      "@ .eyebrow::before{content:'';flex:none;width:30px;height:30px;border-radius:50%;background:radial-gradient(circle closest-side,var(--sheet) 0 8%,var(--accent) 12% 40%,rgba(0,0,0,.9) 44%)}",
      "@ .eyebrow{font-weight:800}",
      "@ .title::after{content:'';display:block;height:9px;width:240px;margin-top:14px;background:repeating-linear-gradient(to bottom,var(--ink) 0 2px,transparent 2px 5px)}",
      "@ ul.pts li::before{left:0;top:.5em;width:22px;height:22px;border-radius:50%;background:radial-gradient(circle closest-side,var(--sheet) 0 9%,var(--accent) 14% 42%,rgba(0,0,0,.9) 48%)}",
      "@ .side.right ul.pts li::before{background:radial-gradient(circle closest-side,var(--sheet) 0 9%,var(--accent2) 14% 42%,rgba(0,0,0,.9) 48%)}",
      "@ .tline .row{border-top:2px dotted var(--line);grid-template-columns:56px minmax(150px,max-content) 1fr}",
      "@ .tline{counter-reset:trk}@ .tline .row{counter-increment:trk}",
      "@ .tline .row::before{content:counter(trk,decimal-leading-zero);font-family:var(--f-display);font-size:30px;color:var(--accent2)}",
      "@ .num{border:3px solid var(--ink);background:var(--card);box-shadow:6px 6px 0 var(--line);border-radius:2px}@ .num:first-child,@ .num.hl{border-color:var(--accent2)}",
      "@ .tbl thead th{border-radius:0!important}",
      "@ .foot::before{bottom:-28px;height:20px;border-radius:0 0 4px 4px;background:" + "linear-gradient(90deg,transparent 0 15px,rgba(0,0,0,.9) 15px 29px,transparent 29px 37px,rgba(0,0,0,.9) 37px 51px,transparent 51px 81px,rgba(0,0,0,.9) 81px 95px,transparent 95px 103px,rgba(0,0,0,.9) 103px 117px,transparent 117px 125px,rgba(0,0,0,.9) 125px 139px,transparent 139px) 0 0/154px 62%,repeating-linear-gradient(90deg,#ffffff 0 21px,rgba(0,0,0,.5) 21px 22px)}",
      "@ .foot .prog{bottom:-28px;height:20px;border-radius:0;background:color-mix(in srgb,var(--accent) 60%,transparent);z-index:2}"
    ]).concat(
      K.skin({ surface: "outline", band: "solid" }),
      [boxes("border-radius:16px")],
      K.cover(),
      K.panel("cover", "background:var(--accent);" + K.mask(C(430, 450, 120)), "background:var(--ink);" + K.mask(C(430, 450, 390))),
      K.section(),
      K.panel("section", "background:var(--accent-ink);opacity:.9;" + K.mask(C(380, 450, 120)), "background:var(--accent-ink);opacity:.22;" + K.mask(C(380, 450, 400))),
      K.finale(),
      K.panel("finale", "background:var(--accent);" + K.mask(C(320, 880, 110)), "background:var(--ink);" + K.mask(C(320, 880, 380)))
    ),
    palettes: M3
  });

  /* =================================================================
     미술 1 · 갤러리: 흰 벽의 액자와 작품 설명 라벨 (겉: 올린 면, 모서리 2)
     ================================================================= */
  var A1_PALS = [
    P("흰 벽", "#f6f4ee", "#1b1b1b", "#5e5a52", "#d9d4c7", "#ffffff", "#2a2a2a", "#ffffff", "#9c3b2b", "#f3dc94"),
    P("금 액자", "#f8f4ea", "#231c10", "#665a42", "#ddd2b4", "#fffdf6", "#8a6a1d", "#ffffff", "#8c2f2f", "#f2dc8a"),
    P("호두나무", "#f3ece3", "#2a1b12", "#6a5646", "#d9c9b8", "#fffaf3", "#5a3a22", "#ffffff", "#2f6a62", "#f1d9a0"),
    P("청회색 벽", "#e8edf1", "#14202b", "#52626f", "#c1ccd5", "#ffffff", "#34495e", "#ffffff", "#a83f29", "#ffe4a3"),
    P("세이지 벽", "#e9eee6", "#18261c", "#53665a", "#c2cfbd", "#fbfdf8", "#3b5a45", "#ffffff", "#a8452d", "#f0e19a"),
    P("연분홍 벽", "#f8ebe8", "#2c1717", "#7a5656", "#e6c9c3", "#fffaf8", "#7b2d3a", "#ffffff", "#2c5f77", "#f6d8a8"),
    P("먹빛 전시실", "#1b1b1d", "#f2efe8", "#bdb8ac", "rgba(242,239,232,.26)", "rgba(255,255,255,.06)", "#d9b45a", "#1b1405", "#f08a72", "rgba(217,180,90,.34)"),
    P("심야 미술관", "#101826", "#eef2f8", "#aebace", "rgba(238,242,248,.26)", "rgba(255,255,255,.06)", "#e8e2d0", "#101826", "#ff9b85", "rgba(232,226,208,.28)"),
    P("흑백 사진", "#fbfaf6", "#0d0d0d", "#555555", "#d4d4d0", "#ffffff", "#0d0d0d", "#ffffff", "#b3261e", "#fde68a"),
    P("테라코타 벽", "#f5e6da", "#2e1a10", "#7a5742", "#e2c7b3", "#fff6ef", "#9a4a2a", "#ffffff", "#2d6a75", "#f4d58d")
  ];
  var A1 = toned(A1_PALS);
  /* 액자 두 겹(바깥 테두리 · 안쪽 가는 선) */
  var A1_FRAME = "<path fill-rule='evenodd' d='M60 110H580V790H60Z M78 128V772H562V128Z'/>";
  var A1_DOUBLE = "<rect x='40' y='40' width='560' height='820' fill='none' stroke='#000' stroke-width='3'/><rect x='54' y='54' width='532' height='792' fill='none' stroke='#000' stroke-width='1.5'/>";
  F.push({
    id: "fm-art-1", pack: "04", sub: "art",
    name: "갤러리", desc: "흰 벽에 걸린 액자와 작품 설명 라벨. 작품 감상·미술사·전시 기획 수업에 어울립니다.",
    fonts: { display: "kopubbatang", body: "pretendard" }, titleWeight: 700, radius: 2,
    vars: A1[0].vars, palettes: A1,
    css: withShared([
      "@ .deco{background:radial-gradient(ellipse 700px 200px at 50% -40px,rgba(255,255,255,.55),transparent 75%),linear-gradient(var(--line),var(--line)) 0 56px/100% 2px no-repeat}",
      "@ .eyebrow{letter-spacing:.2em;font-weight:700;color:var(--accent2);border-bottom:1px solid var(--ink)}@ .eyebrow .src{letter-spacing:.04em}",
      "@ .title::after{content:'';display:block;width:120px;height:2px;margin-top:12px;background:var(--accent2)}",
      "@ ul.pts li::before{left:0;top:.82em;width:20px;height:2px;border-radius:0;background:var(--accent2)}",
      "@ .card .fr b::after{content:'';display:block;width:38px;height:2px;margin-top:10px;background:var(--accent2)}",
      "@ .num{border-bottom:1px solid var(--ink)}@ .num b{font-weight:700}",
      "@ figure.ph img{border:12px solid var(--accent);background:var(--card);border-radius:0;box-shadow:0 18px 30px -16px rgba(0,0,0,.45)}",
      "@ .embed-box{border:12px solid var(--accent);border-radius:0}",
      "@ .tbl thead th{background:transparent;color:var(--ink);border-top:3px solid var(--ink);border-bottom:2px solid var(--ink);border-radius:0!important;letter-spacing:.1em}",
      "@ .tbl tbody tr:nth-child(even){background:transparent}",
      "@ .opt,@ .ord{border:1px solid var(--ink);background:var(--card)}@ .opt.sel{border-color:var(--accent2);box-shadow:inset 0 0 0 2px var(--accent2)}",
      "@ .foot::before{height:1px;background:var(--ink)}@ .foot .prog{height:3px;background:var(--accent2);border-radius:0}"
    ]).concat(
      K.skin({ surface: "raised", band: "soft" }),
      [boxes("border-radius:2px;box-shadow:inset 0 0 0 6px var(--card),inset 0 0 0 7px var(--line),0 16px 26px -14px color-mix(in srgb,var(--ink) 35%,transparent)")],
      K.cover(),
      K.panel("cover", "background:var(--accent);" + K.mask(A1_FRAME), "background:var(--line);" + K.mask(R(78, 128, 484, 644))),
      K.section(),
      K.panel("section", "background:var(--accent-ink);" + K.mask(A1_DOUBLE)),
      K.finale(),
      K.panel("finale", "background:var(--accent2);" + K.mask(A1_DOUBLE))
    ),
    palettes: A1
  });

  /* =================================================================
     미술 2 · 붓터치: 번지는 물감, 손그림 테두리 (겉: 눌린 그림자, 모서리 24)
     ================================================================= */
  var A2_PALS = [
    P("물감 상자", "#fff9ec", "#2a231d", "#655a4f", "#e6d8bd", "#fff1cf", "#b83219", "#ffffff", "#1e6b8a", "#ffd54a"),
    P("하늘 수채", "#eef7fc", "#12283a", "#4c6679", "#c3dbea", "#ffffff", "#1767b5", "#ffffff", "#c2410c", "#ffe27a"),
    P("풀빛 크레용", "#f3f9ea", "#1c2b12", "#566a45", "#cde0b4", "#ffffff", "#2b6f14", "#ffffff", "#b8431f", "#ffe97a"),
    P("분홍 파스텔", "#fff1f5", "#35121f", "#7d4d5f", "#f2c9d6", "#ffffff", "#c02a5c", "#ffffff", "#2b6cb0", "#ffe0a0"),
    P("보라 잉크", "#f6f0ff", "#241638", "#625080", "#d9cdf0", "#ffffff", "#6d3fd1", "#ffffff", "#c2410c", "#ffe27a"),
    P("해바라기", "#fff9d9", "#2b2306", "#6a5c1f", "#ead98a", "#fffdf0", "#b45309", "#ffffff", "#1d5f94", "#ffd42a"),
    P("밤하늘 먹", "#1c1f2e", "#fff6e5", "#c7c1b0", "rgba(255,246,229,.26)", "#2a2e44", "#ffb84d", "#251700", "#ff8a9a", "rgba(255,184,77,.34)"),
    P("깊은 숲", "#12261f", "#f1fbe9", "#b6d0bd", "rgba(241,251,233,.26)", "#1d3a2f", "#a5e05a", "#10200a", "#ff9f7a", "rgba(165,224,90,.3)"),
    P("저녁 노을", "#2b1520", "#fff0e6", "#e3bfc0", "rgba(255,240,230,.26)", "#43202f", "#ff7a59", "#2a0a00", "#ffd37a", "rgba(255,122,89,.34)"),
    P("먹물 한 점", "#f7f5f0", "#111111", "#565450", "#d8d4ca", "#ffffff", "#111111", "#ffffff", "#b83219", "#ffe066")
  ];
  var A2 = toned(A2_PALS);
  F.push({
    id: "fm-art-2", pack: "04", sub: "art",
    name: "붓터치", desc: "붓으로 쓱 칠한 물감 띠와 둥글게 번진 스티커 상자. 표현 활동·색 탐구·작품 만들기 수업에 어울립니다.",
    fonts: { display: "yeonsung", body: "pretendard" }, titleWeight: 400, radius: 24,
    vars: A2[0].vars, palettes: A2,
    css: withShared([
      "@ .slide .num b,@ .slide .tline .row > b,@ .slide .tbl td,@ .slide .tbl th{font-family:var(--f-body);letter-spacing:0}",
      "@ .deco::before{content:'';position:absolute;left:-80px;top:-56px;width:540px;height:104px;background:var(--accent);border-radius:46% 54% 60% 40%/62% 48% 52% 38%;transform:rotate(-3deg)}",
      "@ .deco::after{content:'';position:absolute;right:-44px;top:150px;width:92px;height:560px;background:var(--accent2);border-radius:50% 50% 45% 55%/12% 10% 90% 88%;transform:rotate(2.5deg)}",
      "@ .deco{background:radial-gradient(circle at 48px 640px,var(--mark) 0 14px,transparent 15px),radial-gradient(circle at 30px 700px,var(--accent) 0 8px,transparent 9px),radial-gradient(circle at 74px 760px,var(--accent2) 0 6px,transparent 7px),radial-gradient(circle at 1540px 790px,var(--accent) 0 12px,transparent 13px),radial-gradient(circle at 1570px 120px,var(--mark) 0 9px,transparent 10px)}",
      "@ .eyebrow .eb{background:var(--accent2);color:var(--sheet);padding:2px 18px;border-radius:24px;transform:rotate(-1.5deg);display:inline-block}",
      "@ .title::after{content:'';display:block;width:280px;height:.36em;margin-top:6px;background:var(--mark);border-radius:24px;transform:rotate(-.7deg)}",
      "@ ul.pts li::before{width:20px;height:20px;border-radius:55% 45% 50% 50%/50% 55% 45% 50%;background:var(--accent);top:.5em}",
      "@ ul.pts li:nth-child(even)::before{background:var(--accent2)}",
      "@ .num{border:4px solid var(--ink);border-radius:24px;background:var(--card)}@ .num:first-child,@ .num.hl{border-color:var(--accent)}",
      "@ .opt,@ .ord{border:3px solid var(--ink);border-radius:24px}@ .opt.sel{border-color:var(--accent2)}",
      "@ .tbl thead th{border-radius:0!important}@ .tbl thead th:first-child{border-radius:24px !important}",
      "@ figure.ph img{border:6px solid var(--ink);border-radius:24px}@ .embed-box{border:6px solid var(--ink);border-radius:24px}",
      "@ .t-cover .kicker{display:inline-block;background:var(--accent-ink);color:var(--accent);border-radius:24px}",
      "@ .tags li{border-radius:24px;background:var(--card);border-width:3px}",
      "@ .foot::before{height:5px;border-radius:24px}@ .foot .prog{height:5px;border-radius:24px;background:var(--accent2)}"
    ]).concat(
      K.skin({ surface: "pop", band: "solid" }),
      [boxes("border-radius:24px")],
      K.cover(),
      K.panel("cover", "background:var(--accent2);" + K.mask(E(330, 760, 200, 120, 8)), "background:var(--accent);" + K.mask(E(320, 430, 330, 250, -3))),
      K.section(),
      K.panel("section", "background:var(--accent2);" + K.mask(E(360, 150, 170, 110, 6)), "background:var(--mark);" + K.mask(E(300, 740, 320, 170, -6))),
      K.finale(),
      K.panel("finale", "background:var(--mark);" + K.mask(E(180, 200, 150, 100, 10) + E(470, 700, 190, 110, -6)), "background:var(--accent2);" + K.mask(E(330, 450, 200, 130, 0)))
    ),
    palettes: A2
  });

  /* =================================================================
     미술 3 · 바우하우스: 원·사각형·삼각형 색면과 굵은 직선 (겉: 눌린 그림자, 모서리 0)
     ================================================================= */
  var A3_PALS = [
    P("삼원색", "#f1ede2", "#151515", "#54514a", "#bfb9a8", "#ffffff", "#bf2418", "#ffffff", "#1b4f9c", "#f6c928"),
    P("청황", "#eef0f2", "#101820", "#4f5963", "#c0c8d0", "#ffffff", "#1b4f9c", "#ffffff", "#b4400a", "#f7c933"),
    P("흑백 빨강", "#f3f3f1", "#111111", "#555555", "#c8c8c4", "#ffffff", "#c4151c", "#ffffff", "#111111", "#ffd23f"),
    P("올리브 겨자", "#ece8d6", "#1b1a10", "#59563f", "#c6c0a0", "#fbf9ee", "#5f6b1d", "#ffffff", "#a8461a", "#f2c94c"),
    P("청록 산호", "#eaf3f1", "#0f2523", "#4a6663", "#b9d3cf", "#ffffff", "#0e7066", "#ffffff", "#b4400a", "#f7d154"),
    P("자홍 군청", "#f6edf1", "#220f1c", "#6c4a5e", "#e0c5d2", "#ffffff", "#b0185f", "#ffffff", "#27438f", "#f9d44a"),
    P("밤 기하", "#14171f", "#f3f1ea", "#b9bdc9", "rgba(243,241,234,.28)", "#1f2430", "#ff5a3c", "#1a0500", "#4da3ff", "rgba(255,210,63,.4)"),
    P("흑 노랑", "#17140d", "#f7f1dc", "#c9bf9c", "rgba(247,241,220,.28)", "#262015", "#ffd23f", "#1a1400", "#ff6a4d", "rgba(255,210,63,.4)"),
    P("연분홍 청", "#fdf1ee", "#1d1318", "#6a5058", "#ecd0ca", "#ffffff", "#c8283d", "#ffffff", "#1f4e9a", "#ffd84d"),
    P("회색 주황", "#e9eaec", "#16181d", "#555a63", "#c2c5cc", "#ffffff", "#ab380a", "#ffffff", "#264a8f", "#f4c430")
  ];
  var A3 = toned(A3_PALS);
  F.push({
    id: "fm-art-3", pack: "04", sub: "art",
    name: "바우하우스", desc: "원·사각형·삼각형 색면과 굵은 직선으로 짠 기하 구성. 조형 요소·디자인·현대 미술 수업에 어울립니다.",
    fonts: { display: "gugi", body: "pretendard" }, titleWeight: 900, radius: 0,
    vars: A3[0].vars, palettes: A3,
    css: withShared([
      "@ .deco{background:linear-gradient(var(--ink),var(--ink)) 1514px 0/6px 100% no-repeat,radial-gradient(circle at 1560px 92px,var(--accent) 0 30px,transparent 31px),linear-gradient(var(--mark),var(--mark)) 1536px 160px/52px 52px no-repeat,linear-gradient(to bottom right,transparent 50%,var(--accent2) 50%) 1536px 236px/52px 52px no-repeat}",
      "@ .eyebrow .eb{background:var(--ink);color:var(--sheet);padding:2px 16px;letter-spacing:.1em}",
      "@ .title{letter-spacing:-.03em}",
      "@ .title::before{content:'';display:inline-block;width:.46em;height:.46em;margin-right:.3em;background:var(--accent);vertical-align:.04em}",
      /* 내용 장면: 네모를 제목 왼쪽 여백(x 60~86)으로 빼 제목 폭에 들지 않게 — 안에 두면 27자 제목이 상한 1300px를 넘어 두 줄로 꺾이고 내용 칸이 줄어 넘쳤다(2026-12-02 최종 검사) */
      "@ .slide.framed .fit > .title::before{position:absolute;left:-.62em;top:.36em;width:.4em;height:.4em;margin:0;vertical-align:baseline}",
      "@ ul.pts li::before{left:2px;top:.6em;width:16px;height:16px;border-radius:0;background:var(--accent)}@ ul.pts li:nth-child(even)::before{border-radius:50%;background:var(--accent2)}",
      "@ .num{border-top-width:12px}@ .num b{font-weight:900}",
      "@ .opt,@ .ord{border:3px solid var(--ink);border-radius:0;box-shadow:5px 5px 0 var(--ink)}@ .opt.sel{border-color:var(--accent2);box-shadow:5px 5px 0 var(--accent2)}",
      "@ .tbl thead th{background:var(--ink);color:var(--sheet);border-radius:0!important}",
      "@ figure.ph img{border:4px solid var(--ink);border-radius:0;box-shadow:10px 10px 0 var(--accent)}@ .embed-box{border:4px solid var(--ink);border-radius:0;box-shadow:10px 10px 0 var(--accent)}",
      "@ .t-cover .kicker{display:inline-block;background:var(--ink);color:var(--sheet);letter-spacing:.1em}",
      "@ .t-cover .big{color:var(--accent);font-weight:900}@ .t-cover .title{letter-spacing:-.04em}",
      "@ .t-cover .subtitle{border-left:12px solid var(--mark)}",
      "@ .tags li{border-radius:0;border-width:3px;background:var(--card)}",
      "@ .fin-in .title{border-bottom:12px solid var(--ink);display:inline-block}@ .t-finale .sign{color:var(--accent-text)}",
      "@ .foot::before{height:4px;background:var(--ink);border-radius:0}@ .foot .prog{height:4px;background:var(--accent);border-radius:0}"
    ]).concat(
      K.skin({ surface: "pop", band: "solid" }),
      [boxes("border-radius:0")],
      K.cover(),
      K.panel("cover", "background:var(--accent2);" + K.mask(POLY("320,440 580,900 60,900")), "background:var(--accent);" + K.mask(C(320, 270, 200))),
      K.section(),
      K.panel("section", "background:var(--ink);" + K.mask(R(200, 520, 300, 300)), "background:var(--mark);" + K.mask(C(320, 300, 170))),
      K.finale(),
      K.panel("finale", "background:var(--accent2);" + K.mask(POLY("0,700 640,700 640,900 0,900")), "background:var(--mark);" + K.mask(C(200, 240, 110) + R(330, 120, 170, 170)))
    ),
    palettes: A3
  });

  /* =================================================================
     체육 1 · 코트 라인: 바닥에 그은 경기장 선 (겉: 괘선 면)
     ================================================================= */
  var P1_PALS = [
    P("초록 코트", "#11513a", "#ffffff", "#cfe8da", "rgba(255,255,255,.55)", "rgba(255,255,255,.07)", "#ffd23f", "#1d2600", "#ffb59c", "rgba(255,210,63,.2)"),
    P("파랑 코트", "#0f3a75", "#ffffff", "#cfe0f7", "rgba(255,255,255,.55)", "rgba(255,255,255,.07)", "#ffb347", "#2a1700", "#9be8ff", "rgba(255,179,71,.22)"),
    P("마루 체육관", "#ecd29f", "#2b1a05", "#6b4a1a", "rgba(90,50,0,.5)", "rgba(255,255,255,.45)", "#9a3412", "#ffffff", "#14478c", "#fff0b8"),
    P("붉은 트랙", "#8f2519", "#ffffff", "#fadbd6", "rgba(255,255,255,.6)", "rgba(255,255,255,.07)", "#ffe27a", "#2b1500", "#ffe9d9", "rgba(255,226,122,.2)"),
    P("보라 코트", "#4a2a86", "#ffffff", "#e0d4f7", "rgba(255,255,255,.55)", "rgba(255,255,255,.1)", "#7ff0c1", "#04251a", "#ffd37a", "rgba(127,240,193,.3)"),
    P("모래 운동장", "#f1e3c1", "#2a2312", "#6a5c36", "rgba(120,90,30,.5)", "rgba(255,255,255,.5)", "#2f6f3e", "#ffffff", "#a83a14", "#ffe27a"),
    P("밤 경기장", "#0f1d2b", "#f2f7fb", "#b3c3d3", "rgba(255,255,255,.5)", "rgba(255,255,255,.08)", "#4ade80", "#05200f", "#ffb86b", "rgba(74,222,128,.3)"),
    P("하늘 실내", "#dcecf9", "#0f2a44", "#456a8a", "rgba(30,90,160,.5)", "rgba(255,255,255,.55)", "#1d62b5", "#ffffff", "#b4400a", "#ffe08a"),
    P("주황 코트", "#8f3207", "#ffffff", "#ffe3d0", "rgba(255,255,255,.6)", "rgba(255,255,255,.07)", "#fff2a8", "#3a2000", "#ffe0c2", "rgba(255,242,168,.2)"),
    P("흑백 체육관", "#1d1f23", "#ffffff", "#c6cad2", "rgba(255,255,255,.5)", "rgba(255,255,255,.08)", "#ff6b6b", "#2a0000", "#ffd166", "rgba(255,107,107,.35)")
  ];
  var P1 = toned(P1_PALS);
  /* 옆 가장자리 반원 호(본문 칸 밖, x 28~98) */
  /* 왼쪽 호는 ::after 로 두어 표지 · 장 표지 · 마무리에서는 무늬 칸이 대신하게 하고(글 옆에 걸리지 않게), 오른쪽 호는 본문 칸 밖 가장자리에만 둔다 */
  var P1_ARC_L = "radial-gradient(ellipse 66px 130px at 0 50%,transparent 0 94%,var(--line) 95% 100%,transparent 101%) 28px 0/70px 100% no-repeat";
  var P1_ARC_R = "radial-gradient(ellipse 66px 130px at 100% 50%,transparent 0 94%,var(--line) 95% 100%,transparent 101%) right 28px top 0/70px 100% no-repeat";
  var COURT_LINE = RING(320, 450, 300, 8) + R(316, 28, 8, 844);
  F.push({
    id: "fm-pe-1", pack: "04", sub: "pe",
    name: "코트 라인", desc: "체육관 바닥에 그은 경기장 선과 중앙 원. 구기·육상·경기 규칙·전술 수업에 어울립니다.",
    fonts: { display: "suit", body: "pretendard" }, titleWeight: 800, radius: 0,
    vars: P1[0].vars, palettes: P1,
    css: withShared([
      "@ .deco{background:" + P1_ARC_R + "}",
      "@ .deco::before{content:'';position:absolute;inset:28px;border:4px solid var(--line);pointer-events:none}",
      "@ .deco::after{content:'';position:absolute;inset:0;background:" + P1_ARC_L + "}",
      "@ .eyebrow .eb{background:var(--accent);color:var(--accent-ink);border-radius:4px;letter-spacing:.06em;font-weight:800}",
      "@ .title::after{content:'';display:block;margin-top:14px;height:6px;width:240px;background:var(--line);border-radius:3px}",
      "@ ul.pts li::before{left:2px;top:.55em;width:18px;height:18px;border-radius:50%;background:transparent;border:4px solid var(--accent-text)}",
      "@ .side.right ul.pts li::before{background:transparent;border-color:var(--accent2)}",
      "@ .num{border:3px solid var(--line);border-radius:var(--radius);background:var(--card)}@ .num:first-child,@ .num.hl{border-color:var(--accent)}",
      "@ .opt,@ .ord{border:3px solid var(--line);background:var(--card)}@ .opt.sel{border-color:var(--accent)}@ .opt{border-radius:999px}",
      "@ .key{border:3px solid var(--line);border-radius:999px}",
      "@ .tline .row{border-top:3px dashed var(--line)}",
      "@ .foot::before{height:4px;background:var(--line)}@ .foot .prog{height:4px;background:var(--accent);border-radius:0}"
    ]).concat(
      K.skin({ surface: "rule", band: "soft" }),
      K.cover(),
      K.panel("cover", "background:var(--accent);" + K.mask(C(320, 450, 38)), "background:var(--muted);" + K.mask(COURT_LINE)),
      K.section(),
      K.panel("section", "background:var(--accent-ink);" + K.mask(C(320, 450, 30)), "background:var(--accent-ink);opacity:.5;" + K.mask(COURT_LINE)),
      K.finale(),
      K.panel("finale", "background:var(--muted);" + K.mask(RING(320, 450, 430, 14)))
    ),
    palettes: P1
  });

  /* =================================================================
     체육 2 · 스코어보드: 점 전광판과 숫자판 (겉: 선 면, 모서리 4)
     ================================================================= */
  var P2_PALS = [
    P("호박 전광판", "#0b0f14", "#f4f6f8", "#aab6c4", "rgba(255,255,255,.22)", "#131b25", "#ffc83d", "#0b0f14", "#ff6b6b", "rgba(255,200,61,.3)"),
    P("초록 전광판", "#05120c", "#ecfff4", "#9fc9b0", "rgba(255,255,255,.22)", "#0b2118", "#5dff9a", "#04170d", "#ffb86b", "rgba(93,255,154,.28)"),
    P("청록 전광판", "#06121a", "#e8faff", "#9ac4d3", "rgba(255,255,255,.22)", "#0c2230", "#4de3ff", "#031620", "#ff8fa3", "rgba(77,227,255,.28)"),
    P("빨강 전광판", "#140808", "#fff0ee", "#d9aaa5", "rgba(255,255,255,.22)", "#241010", "#ff5a4a", "#1a0300", "#ffd166", "rgba(255,90,74,.32)"),
    P("흰 전광판", "#0d0d10", "#f7f7fa", "#b5b5c0", "rgba(255,255,255,.22)", "#18181d", "#f2f2f7", "#0d0d10", "#ffc83d", "rgba(255,255,255,.22)"),
    P("보라 전광판", "#120b1f", "#f5eeff", "#c0aee0", "rgba(255,255,255,.22)", "#1e1433", "#c79bff", "#16082b", "#ffd166", "rgba(199,155,255,.3)"),
    P("낮 경기장", "#eef1f4", "#101820", "#4c5b6b", "#b9c3cf", "#ffffff", "#0a58ca", "#ffffff", "#c62828", "#ffe08a"),
    P("체육관 베이지", "#f3ede0", "#201a10", "#625640", "#d3c8ae", "#ffffff", "#b4400a", "#ffffff", "#14478c", "#ffd97a"),
    P("청팀 보드", "#0a1633", "#eef3ff", "#a8b8e0", "rgba(255,255,255,.22)", "#122352", "#6ea8ff", "#07122b", "#ffcf5a", "rgba(110,168,255,.3)"),
    P("홍팀 보드", "#2b0c0c", "#fff0f0", "#e6b5b5", "rgba(255,255,255,.22)", "#421414", "#ff8a7a", "#2b0300", "#ffd166", "rgba(255,138,122,.32)")
  ];
  var P2 = toned(P2_PALS);
  var P2_STRIP_MASK = (function () { var s = ""; for (var i = 0; i < 16; i++) s += R(i * 40, 820, 20, 22); return s; })();
  var P2_FRAME = "<rect x='60' y='120' width='520' height='660' rx='14' fill='none' stroke='#000' stroke-width='12'/>";
  F.push({
    id: "fm-pe-2", pack: "04", sub: "pe",
    name: "스코어보드", desc: "점으로 이루어진 전광판 바탕에 숫자판과 점수 타일. 기록·측정·경기 결과·건강 체력 수업에 어울립니다.",
    fonts: { display: "plex", body: "pretendard" }, titleWeight: 700, radius: 4,
    vars: P2[0].vars, palettes: P2,
    css: withShared([
      "@ .deco{background:radial-gradient(circle,color-mix(in srgb,var(--line) 20%,transparent) 1.4px,transparent 2px) 0 0/12px 12px}",
      "@ .deco::before{content:'';position:absolute;inset:14px;border:3px solid var(--line);border-radius:12px}",
      "@ .deco::after{content:'';position:absolute;left:44px;right:44px;top:24px;height:8px;background:repeating-linear-gradient(90deg,var(--accent) 0 40px,transparent 40px 56px);opacity:.9}",
      "@ .ch-tab{top:40px}",
      "@ .eyebrow{letter-spacing:.1em}@ .eyebrow .eb{background:var(--card);border:2px solid var(--line);border-radius:4px}",
      "@ .title{color:var(--accent-text);letter-spacing:-.01em}",
      "@ .title::after{content:'';display:block;width:160px;height:8px;margin-top:14px;background:var(--accent)}",
      "@ ul.pts li::before{left:2px;top:.58em;width:16px;height:16px;border-radius:3px;background:var(--accent)}",
      "@ .card .fr b{font-family:var(--f-display)}@ .card .bk{border-radius:4px}",
      "@ .side.right{box-shadow:inset 0 10px 0 var(--accent2)}",
      "@ .vs{font-family:var(--f-display);color:var(--accent-text)}",
      "@ .key{background:var(--card);border:2px solid var(--line);border-bottom:6px solid var(--accent);border-radius:6px}",
      "@ .num{border:2px solid var(--line);border-bottom:8px solid var(--accent);border-radius:6px;background:var(--card)}@ .num:first-child,@ .num.hl{border-bottom-color:var(--accent2)}",
      "@ .num b{font-family:\"IBM Plex Mono\",\"Noto Sans KR\",Consolas,monospace;color:var(--accent-text)}",
      "@ .tbl thead th{background:var(--card);color:var(--accent-text);border-bottom:4px solid var(--accent);border-radius:0!important;letter-spacing:.06em}",
      "@ .tbl tbody th{color:var(--accent-text)}",
      "@ .flow li i{font-family:var(--f-display);color:var(--accent-text)}",
      "@ ol.sum li i,@ ul.think li i,@ ol.act-steps li i{font-family:var(--f-display)}",
      "@ .opt,@ .ord{border:2px solid var(--line);background:var(--card)}@ .opt.sel{border-color:var(--accent)}",
      "@ .bar-row .bt{background:var(--card);border:2px solid var(--line)}",
      "@ .foot-n{font-family:var(--f-display);background:var(--card);border:2px solid var(--line);border-radius:4px;color:var(--accent-text)}",
      "@ .foot::before,@ .foot .prog{height:6px;border-radius:0}@ .foot .prog{background:var(--accent)}",
      "@ .t-cover .kicker{display:inline-block;background:var(--accent2);color:var(--sheet);border-radius:4px;letter-spacing:.14em}",
      "@ .t-cover .big{font-family:\"IBM Plex Mono\",\"Noto Sans KR\",Consolas,monospace;letter-spacing:.02em}",
      "@ .tags li{border-radius:4px;border-width:2px;background:var(--card)}",
      "@ .t-section .sec-label{font-family:var(--f-display);letter-spacing:.02em}",
      "@ .t-finale .fin-in::before{content:'경기 종료';display:inline-block;background:var(--accent2);color:var(--sheet);padding:6px 24px;font-size:30px;font-weight:800;letter-spacing:.14em;border-radius:4px;margin-bottom:var(--s4)}",
      "@ .t-finale .sign{color:var(--accent-text)}"
    ]).concat(
      K.skin({ surface: "outline", band: "solid" }),
      [boxes("border-radius:4px;box-shadow:inset 0 10px 0 var(--accent)")],
      K.cover(),
      K.panel("cover", "background:var(--accent2);" + K.mask(P2_STRIP_MASK), "background:var(--accent);" + K.mask(P2_FRAME)),
      K.section(),
      K.panel("section", "background:var(--accent-ink);opacity:.35;" + K.mask(DOTS(60, 120, 8, 10, 64, 12))),
      K.finale(),
      K.panel("finale", "background:var(--accent2);opacity:.5;" + K.mask(DOTS(60, 120, 8, 10, 64, 12)))
    ),
    palettes: P2
  });

  /* =================================================================
     체육 3 · 유니폼: 등번호와 사선 속도 띠 (겉: 눌린 그림자, 모서리 12)
     ================================================================= */
  var P3_PALS = [
    P("청팀", "#ffffff", "#101828", "#4b5565", "#d5dbe5", "#eef2f8", "#1556c0", "#ffffff", "#c2410c", "#ffd84d"),
    P("홍팀", "#ffffff", "#1c0f12", "#5b4349", "#e5d3d6", "#f8eef0", "#c4182e", "#ffffff", "#1d4e9a", "#ffd84d"),
    P("흑백팀", "#f5f5f4", "#0f0f10", "#52525b", "#d4d4d8", "#ffffff", "#18181b", "#ffffff", "#c2410c", "#ffe14d"),
    P("초록팀", "#f1f8f2", "#0f2315", "#4a6a52", "#c8dfcd", "#ffffff", "#157a3a", "#ffffff", "#b45309", "#ffe14d"),
    P("노랑팀", "#fffbe6", "#1f1900", "#5f5420", "#e8dc9a", "#fffef2", "#facc15", "#1f1900", "#1f4aa8", "#ffe066", "#7a5a00"),
    P("보라팀", "#f7f2ff", "#1c1233", "#5d5380", "#ddd3f3", "#ffffff", "#6428c9", "#ffffff", "#b4400a", "#ffe14d"),
    P("하늘팀", "#eef8fd", "#0b2535", "#44677c", "#c0dcea", "#ffffff", "#0a6ea0", "#ffffff", "#b4400a", "#ffe14d"),
    P("밤팀", "#0e1424", "#f2f5ff", "#b4bde0", "rgba(242,245,255,.26)", "#192238", "#ffd23f", "#1a1400", "#ff6a5c", "rgba(255,210,63,.3)"),
    P("주황팀", "#fff4ea", "#2a1405", "#7a5236", "#efd3bd", "#ffffff", "#c2410c", "#ffffff", "#1d4e9a", "#ffd84d"),
    P("검정 금팀", "#121212", "#f5f5f5", "#bdbdbd", "rgba(255,255,255,.24)", "#1f1f1f", "#f5c518", "#171100", "#ff7a59", "rgba(245,197,24,.3)")
  ];
  var P3 = toned(P3_PALS);
  F.push({
    id: "fm-pe-3", pack: "04", sub: "pe",
    name: "유니폼", desc: "등번호와 비스듬한 속도 띠, 왼쪽 색 띠를 두른 카드. 팀 활동·응원·체육대회·종목 소개 수업에 어울립니다.",
    fonts: { display: "bagelfatone", body: "pretendard" }, titleWeight: 400, radius: 12,
    vars: P3[0].vars, palettes: P3,
    css: withShared([
      "@ .deco::before{content:'';position:absolute;left:0;right:0;top:0;height:30px;background:repeating-linear-gradient(115deg,var(--accent) 0 72px,transparent 72px 92px)}",
      "@ .deco::after{content:'';position:absolute;left:0;right:0;top:36px;height:8px;background:repeating-linear-gradient(115deg,var(--accent2) 0 72px,transparent 72px 92px)}",
      "@ .ch-tab{top:52px}",
      "@ .eyebrow .eb{font-style:italic;letter-spacing:.1em;font-weight:800}",
      "@ .eyebrow::before{content:'';flex:none;width:36px;height:12px;background:var(--accent2);transform:skewX(-30deg)}",
      "@ .title{color:var(--ink);letter-spacing:0}",
      "@ .title::after{content:'';display:block;width:240px;height:12px;margin-top:12px;background:var(--accent);transform:skewX(-25deg)}",
      "@ ul.pts li::before{left:2px;top:.6em;width:20px;height:14px;border-radius:0;transform:skewX(-25deg);background:var(--accent)}",
      "@ .side.right ul.pts li::before{background:var(--accent2)}",
      "@ .num{border-left:12px solid var(--ink);border-radius:0}@ .num:first-child,@ .num.hl{border-left-color:var(--accent2)}",
      "@ .num b{font-weight:400}",
      "@ .tbl thead th{border-radius:0!important;font-family:var(--f-display);font-weight:400;letter-spacing:.06em}",
      "@ .opt,@ .ord{border-radius:12px}",
      "@ .foot::before{height:6px;border-radius:0;transform:skewX(-35deg)}@ .foot .prog{height:6px;border-radius:0;background:var(--accent);transform:skewX(-35deg)}",
      "@ .t-cover .big{color:var(--accent-text)}",
      "@ .tags li{border-radius:0;border-width:3px;background:var(--card)}",
      "@ .t-finale .title{color:var(--accent-text)}"
    ]).concat(
      K.skin({ surface: "pop", band: "solid" }),
      [boxes("border-radius:12px;box-shadow:inset 10px 0 0 var(--accent),6px 6px 0 var(--ink)")],
      K.cover(),
      K.panel("cover", "background:var(--accent2);" + K.mask(SLANT(0, 70)), "background:var(--accent);" + K.mask(SLANT(100, 70))),
      K.section(),
      K.panel("section", "background:var(--accent2);" + K.mask(SLANT(260, 30) + SLANT(340, 60) + SLANT(460, 90))),
      K.finale(),
      K.panel("finale", "background:var(--accent2);" + K.mask(SLANT(40, 40) + SLANT(120, 80)), "background:var(--accent);" + K.mask(SLANT(260, 40)))
    ),
    palettes: P3
  });
})(typeof window !== "undefined" ? window : globalThis);

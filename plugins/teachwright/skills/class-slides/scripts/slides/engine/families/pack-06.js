/* 디자인 묶음 06: 중학교 · 고등학교 · 시험·평가 (9개 디자인 × 색 10가지)
   새 디자인 방향("색 면으로 위계를 만든다"): 색·글꼴·모서리·상자 겉 한 가지·무늬 한 가지만 정하고, 상자·띠·표지의 겉은 DeckKit 이 만든다 */
(function (g) {
  "use strict";
  var F = g.DeckFamilies || (g.DeckFamilies = []);
  var K = g.DeckKit;

  /* ---------- 도우미: 색은 변수로만 칠하고, 모양은 SVG 마스크로 만든다 ---------- */
  function svg(s) { return 'url("data:image/svg+xml,' + encodeURIComponent(s) + '")'; }
  function mask(u, size, rep, pos) {
    return "-webkit-mask-image:" + u + ";mask-image:" + u + ";-webkit-mask-repeat:" + rep + ";mask-repeat:" + rep +
      ";-webkit-mask-size:" + size + ";mask-size:" + size + ";-webkit-mask-position:" + (pos || "center") + ";mask-position:" + (pos || "center") + ";";
  }
  var X = "xmlns='http://www.w3.org/2000/svg'";
  var STAR = mask(svg("<svg " + X + " viewBox='0 0 24 24'><path d='M12 1.5l3 6.8 7.4.7-5.6 4.9 1.7 7.2L12 17.3 5.5 21.1l1.7-7.2L1.6 9l7.4-.7z'/></svg>"), "100% 100%", "no-repeat");
  var WAVE = mask(svg("<svg " + X + " viewBox='0 0 80 14'><path d='M0 7Q10 0 20 7T40 7T60 7T80 7' fill='none' stroke='#000' stroke-width='4'/></svg>"), "80px 14px", "repeat-x", "left center");
  var WAVE2 = mask(svg("<svg " + X + " viewBox='0 0 120 20'><path d='M0 5Q15 -1 30 5T60 5T90 5T120 5M0 15Q15 9 30 15T60 15T90 15T120 15' fill='none' stroke='#000' stroke-width='3.5'/></svg>"), "120px 20px", "repeat-x", "left center");
  /* 모든 디자인 공통: 구성비 막대의 숫자는 어떤 바탕에서도 읽히게 검은 반투명 알약에 담는다 */
  var COMMON = "@ .stack-bar .sb-seg b{background:rgba(0,0,0,.58);color:#fff;border-radius:8px;box-shadow:0 0 0 4px rgba(0,0,0,.58)}";
  var BOX = K.BOX.map(function (s) { return "@ " + s; }).join(",");

  /* 규칙마다 쉼표로 이은 선택자 앞에 모두 "@"를 붙인다 (한 곳이라도 빠지면 다른 디자인으로 새기 때문) */
  function fix(list) {
    return list.map(function (rule) {
      return rule.split("}").map(function (piece) {
        var i = piece.indexOf("{");
        if (i < 0) return piece;
        var sel = piece.slice(0, i), parts = [], depth = 0, cur = "", k, ch;
        for (k = 0; k < sel.length; k++) {
          ch = sel.charAt(k);
          if (ch === "(") depth++;
          if (ch === ")") depth--;
          if (ch === "," && !depth) { parts.push(cur); cur = ""; } else cur += ch;
        }
        parts.push(cur);
        return parts.map(function (x) { return "@ " + x.trim().replace(/^@\s*/, ""); }).join(",") + piece.slice(i);
      }).join("}");
    });
  }

  function soft(hex, a) {
    var n = parseInt(hex.slice(1), 16);
    return "rgba(" + (n >> 16) + "," + ((n >> 8) & 255) + "," + (n & 255) + "," + a + ")";
  }
  /* 색 하나: [이름, 바탕, 글, 흐린 글, 선, 카드, 강조, 강조 위 글, 보조 강조, 형광펜, 바깥]
     색 10가지 모두에 DeckKit.tone() 을 씌운다(바탕에 강조색 5%, 카드는 바탕보다 밝게, 글자 대비 보정, 면 위 강조 글자색 pop) */
  function toned(rows) {
    return rows.map(function (a) {
      var v = { bg: a[10], sheet: a[1], ink: a[2], muted: a[3], line: a[4], card: a[5], accent: a[6], "accent-ink": a[7],
        "accent-soft": soft(a[6], 0.11), accent2: a[8], mark: a[9] };
      return { name: a[0], vars: K.tone(v) };
    });
  }
  function seq(n, f) { var s = "", i; for (i = 0; i < n; i++) s += f(i); return s; }

  /* 무늬(오른쪽 640 × 900 칸): 두 겹. a 는 강조색, b 는 보조색 — 장 표지에서는 a 가 옅은 강조 글자색, b 가 pop */
  function assemble(pre, skinOpt, post, art) {
    var aOp = art.aOp ? "opacity:" + art.aOp + ";" : "";
    var A = "background:var(--accent);" + aOp + K.mask(art.a), B = "background:var(--accent2);" + K.mask(art.b);
    return fix(pre).concat(K.skin(skinOpt), fix(post),
      K.cover(), K.panel("cover", A, B),
      K.section(), K.panel("section", "background:var(--accent-ink);opacity:.3;" + K.mask(art.a), "background:var(--pop);" + K.mask(art.b)),
      K.finale(), K.panel("finale", A, B));
  }

  /* =====================================================================
     중학교 1. 스프링 노트: 줄 공책, 붉은 여백선, 왼쪽 스프링 고리(폭 64 안쪽), 눌린 그림자 상자
     ===================================================================== */
  var m1p = toned([
    ["하늘 줄공책", "#fffef8", "#243049", "#566178", "#c9dbee", "#ffffff", "#2f64b8", "#ffffff", "#c8412f", "#ffe58a", "#cfd8e3"],
    ["분홍 노트", "#fffafa", "#3a2a35", "#6b5560", "#f0cddc", "#ffffff", "#b83a74", "#ffffff", "#2b7a6c", "#ffd6e7", "#ecd3dc"],
    ["연두 노트", "#fcfff5", "#25361f", "#53664a", "#cfe5b8", "#ffffff", "#3b7d2e", "#ffffff", "#bd531d", "#e4f58a", "#d5e3c5"],
    ["노랑 노트", "#fffdf0", "#3a3220", "#695f46", "#f0e1a0", "#ffffff", "#9a5b00", "#ffffff", "#b8321f", "#ffd95a", "#e6dcae"],
    ["보라 노트", "#fcfaff", "#2d2745", "#5f5a7a", "#dcd3f2", "#ffffff", "#6044b5", "#ffffff", "#c4372f", "#e7d8ff", "#dcd5ee"],
    ["청록 노트", "#f7fffd", "#12342f", "#46635e", "#bfe6df", "#ffffff", "#0f7a6e", "#ffffff", "#c8481f", "#bff0e4", "#c8e3de"],
    ["주황 노트", "#fffaf4", "#3b2616", "#6c5543", "#f5d6b8", "#ffffff", "#b9501a", "#ffffff", "#2b6aa8", "#ffd7a3", "#e8d3bd"],
    ["회색 연필", "#fbfbfa", "#1f2328", "#565c64", "#d8dadd", "#ffffff", "#3d4652", "#ffffff", "#c0392b", "#ffe27a", "#d5d8dc"],
    ["밤 노트", "#1c2438", "#eef2fb", "#aeb8d0", "#34415f", "#26314b", "#ffd25e", "#1c2438", "#ff8f7a", "rgba(255,210,94,.30)", "#0f1524"],
    ["석양 노트", "#2b1f24", "#fbeee8", "#d1b8b0", "#4a3540", "#382830", "#ff9d6e", "#2b1f24", "#ffd27a", "rgba(255,157,110,.30)", "#170f12"]
  ]);
  var ART1 = {
    a: "<g fill='none' stroke='#000' stroke-width='12' stroke-linecap='round'><rect x='170' y='150' width='400' height='600' rx='24'/><path d='M250 300H510M250 390H510M250 480H510M250 570H430'/></g>" +
      seq(8, function (i) { return "<circle cx='170' cy='" + (210 + i * 70) + "' r='20'/>"; }),
    b: "<g transform='translate(400 520) scale(9)'><path d='M12 1.5l3 6.8 7.4.7-5.6 4.9 1.7 7.2L12 17.3 5.5 21.1l1.7-7.2L1.6 9l7.4-.7z'/></g>"
  };
  var m1pre = [
    "@ .deco::after{content:'';position:absolute;left:0;right:0;top:0;bottom:0;opacity:.1;background:repeating-linear-gradient(180deg,transparent 0 56px,var(--ink) 56px 58px) 0 44px}",
    "@ .deco::before{content:'';position:absolute;left:0;top:0;bottom:0;width:92px;background:linear-gradient(180deg,transparent 0 21px,var(--muted) 21px 27px,transparent 27px) 0 0/64px 60px repeat-y,radial-gradient(circle at 32px 24px,var(--bg) 0 11px,transparent 12px) 0 0/64px 60px repeat-y,linear-gradient(var(--accent2),var(--accent2)) 84px 0/3px 100% no-repeat}",
    "@ .title::after{content:'';display:block;width:min(100%,460px);height:14px;margin-top:8px;background:var(--accent2);" + WAVE + "}",
    "@ .eyebrow .eb{display:inline-block;background:var(--mark);color:var(--ink);padding:0 16px;border-radius:3px}",
    "@ ul.pts:not(.goals) li::before{width:24px;height:24px;border-radius:0;background:var(--accent2);top:.38em;left:2px;" + STAR + "}",
    "@ .side.right ul.pts:not(.goals) li::before{background:var(--accent)}"
  ];
  var m1post = [
    BOX + "{border-radius:14px;box-shadow:6px 6px 0 var(--accent)}",
    "@ .key:not(.key-line){border-radius:14px}@ .opt,@ .ord{border-radius:14px}@ .cards .card::before{border-radius:12px}",
    "@ .num{border-top:5px dashed var(--ink)}@ .tline .row{border-top:3px dotted var(--muted)}",
    COMMON
  ];
  F.push({
    id: "fm-middle-1", pack: "06", sub: "middle", name: "스프링 노트",
    desc: "줄 공책에 붉은 여백선, 왼쪽 스프링 고리, 손글씨 제목. 필기하듯 풀어 가는 중학교 수업에 맞습니다.",
    fonts: { display: "singleday", body: "pretendard" }, titleWeight: 400, radius: 14,
    vars: m1p[0].vars, css: assemble(m1pre, { surface: "pop", band: "solid" }, m1post, ART1), palettes: m1p
  });

  /* =====================================================================
     중학교 2. 포스트잇 메모판: 코르크 판에 나무 틀, 올린 면 쪽지 카드
     ===================================================================== */
  var m2p = toned([
    ["코르크", "#e6c796", "#2b1b0b", "#4d3515", "#c4a06c", "#fff6b0", "#5e2a05", "#ffffff", "#8f1d14", "#ffd0e0", "#8a5a2b"],
    ["칠판 초록", "#24594a", "#f3f8f4", "#cfe3d7", "#3f7d69", "#fff6b0", "#ffe27a", "#1d2b25", "#ffb4a2", "#ffd1e1", "#0f2b23"],
    ["하늘 보드", "#bcd6ee", "#10243d", "#34506f", "#93b4d3", "#fff8b5", "#1b4f93", "#ffffff", "#a8281c", "#ffd6e8", "#6f93b6"],
    ["화이트보드", "#f4f6f8", "#1a2230", "#4a5565", "#d5dbe3", "#fff3a8", "#1f5fbf", "#ffffff", "#c4271a", "#c8f0d4", "#aeb7c2"],
    ["분홍 보드", "#f4c9d6", "#3a1226", "#6a2f4a", "#dea2b8", "#fff7b3", "#8a1f52", "#ffffff", "#1a527f", "#cfeeff", "#c98ba3"],
    ["라벤더", "#d9cff0", "#231a44", "#4a4072", "#b6a8dd", "#fff7b3", "#51359b", "#ffffff", "#a31f3d", "#c9f0dc", "#8f80c0"],
    ["민트", "#c4eadb", "#0f3328", "#2f5c4c", "#98cfba", "#fff6b0", "#0f6a50", "#ffffff", "#a8321f", "#ffd9e6", "#6fb39b"],
    ["살구 보드", "#f6d3b3", "#3b200c", "#6b4222", "#dba980", "#fff8bb", "#a0400c", "#ffffff", "#1f5fa0", "#d4ecff", "#c08e5f"],
    ["밤 보드", "#1d2742", "#eef2ff", "#b9c4e6", "#3a4a77", "#fff3a8", "#9fd0ff", "#14203a", "#ffa28e", "#cfeee0", "#0d1428"],
    ["와인 보드", "#4a1f2e", "#fdeef2", "#ecc4d0", "#7a3a50", "#ffefb0", "#ffc9a0", "#3a1220", "#ff9aa8", "#d2f0e4", "#240d16"]
  ]);
  var ART2 = {
    a: "<g fill='none' stroke='#000' stroke-width='12' stroke-linecap='round' stroke-linejoin='round'><rect x='110' y='150' width='240' height='240' rx='6'/><rect x='300' y='330' width='240' height='240' rx='6'/><rect x='130' y='520' width='240' height='240' rx='6'/>" +
      "<path d='M150 240H310M150 300H270M340 420H500M340 480H460M170 610H330M170 670H290'/></g>",
    b: "<circle cx='230' cy='150' r='28'/><circle cx='420' cy='330' r='28'/><circle cx='250' cy='520' r='28'/>"
  };
  var m2pre = [
    "@ .slide{box-shadow:inset 0 0 0 16px var(--accent),inset 0 0 0 20px rgba(0,0,0,.25)}",
    "@ .deco::after{content:'';position:absolute;left:0;right:0;top:0;bottom:0;opacity:.08;background:radial-gradient(var(--ink) 1.4px,transparent 2px) 0 0/23px 23px}",
    "@ .title::after{content:'';display:block;width:min(100%,380px);height:14px;margin-top:8px;border-radius:3px;background:var(--mark)}",
    "@ .eyebrow .eb{display:inline-block;background:var(--mark);color:var(--ink);padding:0 16px;border-radius:3px}"
  ];
  var m2post = [
    BOX + "{border-radius:3px}",
    "@ .key:not(.key-line){border-radius:3px}@ .opt,@ .ord{border-radius:3px}@ .cards .card::before{border-radius:3px}",
    "@ .tbl tbody tr:nth-child(even){background:color-mix(in srgb,var(--ink) 6%,transparent)}",
    COMMON
  ];
  F.push({
    id: "fm-middle-2", pack: "06", sub: "middle", name: "포스트잇 메모판",
    desc: "코르크 판에 나무 틀을 두른 쪽지 카드. 모둠 의견을 모으거나 생각을 붙여 가는 수업에 맞습니다.",
    fonts: { display: "blackhan", body: "pretendard" }, titleWeight: 400, radius: 3,
    vars: m2p[0].vars, css: assemble(m2pre, { surface: "raised", band: "solid" }, m2post, ART2), palettes: m2p
  });

  /* =====================================================================
     중학교 3. 교과서 날개: 오른쪽 가장자리 메모 날개(폭 64), 왼쪽 굵은 선 상자
     ===================================================================== */
  var m3p = toned([
    ["남색 지면", "#ffffff", "#1b2433", "#5a6577", "#d8dee8", "#f3f6fb", "#174a8b", "#ffffff", "#c8481f", "#ffe9a6", "#e5e9f0"],
    ["초록 지면", "#fffffc", "#1d2a22", "#55665b", "#d9e4dc", "#f3f8f4", "#1f6b45", "#ffffff", "#c24c1a", "#e6f3a8", "#dfe8e1"],
    ["자주 지면", "#fffdfd", "#2c1d28", "#695562", "#e9d9e1", "#faf2f6", "#8a2a5c", "#ffffff", "#1d6b8a", "#ffe3ef", "#eadfe5"],
    ["주황 지면", "#fffdf9", "#33220f", "#6b5742", "#ead8c0", "#fbf3e8", "#b4530a", "#ffffff", "#1b5aa0", "#ffe0a3", "#eadfcf"],
    ["하늘 지면", "#fbfdff", "#10283d", "#4c6378", "#d3e3f0", "#eef6fc", "#0a6ca8", "#ffffff", "#c9421f", "#cfeaff", "#dde8f0"],
    ["보라 지면", "#fdfcff", "#251d3f", "#5e5780", "#e0dbf0", "#f5f2fc", "#5a3fb0", "#ffffff", "#c04a1b", "#e8dcff", "#e3dff0"],
    ["갈색 지면", "#fbf6ec", "#30241a", "#695a4a", "#e0d4bf", "#f6eee0", "#7a4a1e", "#ffffff", "#1f6a5c", "#ffe08a", "#e4d9c6"],
    ["회색 지면", "#fafafa", "#1f2326", "#596066", "#dcdfe2", "#f0f2f3", "#3c4650", "#ffffff", "#c4361f", "#ffe27a", "#e0e3e5"],
    ["밤 지면", "#151c2b", "#eaf0fb", "#a9b6cf", "#2c3852", "#1e283c", "#7fb8ff", "#0f1726", "#ffab7a", "rgba(127,184,255,.28)", "#0a0f19"],
    ["숲 지면", "#14231d", "#eaf5ee", "#a7c3b2", "#294237", "#1c3128", "#7fe0aa", "#0e1d16", "#ffbf7a", "rgba(127,224,170,.26)", "#09130f"]
  ]);
  var ART3 = {
    a: "<g fill='none' stroke='#000' stroke-width='12' stroke-linejoin='round' stroke-linecap='round'><rect x='110' y='140' width='380' height='620'/><path d='M170 330H430M170 410H430M170 490H430M170 570H350'/></g><rect x='170' y='200' width='200' height='34'/>",
    b: "<path d='M490 210h60v110h-60zM490 350h60v110h-60zM490 490h60v110h-60z'/>"
  };
  var m3pre = [
    "@ .deco::before{content:'';position:absolute;right:0;top:0;bottom:0;width:64px;border-left:3px solid var(--accent);background:linear-gradient(var(--accent),var(--accent)) 0 0/100% 200px no-repeat,var(--accent-soft)}",
    "@ .title::after{content:'';display:block;width:150px;height:8px;margin-top:14px;background:var(--accent)}",
    "@ .eyebrow .eb{display:inline-block;background:var(--accent);color:var(--accent-ink);padding:0 16px}",
    "@ ul.pts:not(.goals) li::before{border-radius:0;rotate:45deg;width:13px;height:13px;top:.62em;left:6px}"
  ];
  var m3post = [
    BOX + "{border-radius:2px;border-left:8px solid var(--accent)}",
    "@ .slide .side.right{border-left-color:var(--accent2)}",
    "@ .key:not(.key-line){border-radius:2px}@ .opt,@ .ord{border-radius:2px}@ .cards .card::before{border-radius:2px}",
    COMMON
  ];
  F.push({
    id: "fm-middle-3", pack: "06", sub: "middle", name: "교과서 날개",
    desc: "오른쪽 가장자리에 메모 날개를 단 교과서 지면. 왼쪽에 굵은 선을 댄 상자로 개념을 차근차근 정리하는 수업에 맞습니다.",
    fonts: { display: "kopubbatang", body: "noto" }, titleWeight: 700, radius: 2,
    vars: m3p[0].vars, css: assemble(m3pre, { surface: "outline", band: "solid" }, m3post, ART3), palettes: m3p
  });

  /* =====================================================================
     고등학교 1. 수능 문제지: 겹줄 머리·바닥, 번호 매긴 목록, 각진 선 상자
     ===================================================================== */
  var h1p = toned([
    ["흑백 인쇄", "#fffefb", "#0d0d0d", "#4d4d4d", "#bdbdb8", "#f5f5f0", "#1a1a1a", "#ffffff", "#b3261e", "#ffe680", "#dcdcd6"],
    ["남청 인쇄", "#fbfcff", "#0b1630", "#46506b", "#c3cadd", "#f1f4fb", "#17306b", "#ffffff", "#b3261e", "#ffe680", "#d3d9e8"],
    ["오래된 종이", "#f7f0e0", "#2a2013", "#5e5038", "#cdbf9f", "#efe6d0", "#4a3418", "#ffffff", "#a02a1a", "#ffd96b", "#d6c9aa"],
    ["초록 인쇄", "#fbfefb", "#0f2216", "#475a4d", "#c3d6c8", "#eff7f1", "#14502d", "#ffffff", "#a8321b", "#dff09a", "#d3e0d6"],
    ["모의고사 회색", "#f2f2f0", "#151515", "#505050", "#c8c8c4", "#e9e9e6", "#2d2d2d", "#ffffff", "#a31d1d", "#fff09c", "#d2d2ce"],
    ["자주 인쇄", "#fffbfd", "#2a0f22", "#66485d", "#dcc4d4", "#f8eef4", "#6b1b4e", "#ffffff", "#1a5a8a", "#ffe3a8", "#e3d3dc"],
    ["청록 인쇄", "#fafffe", "#082a2a", "#3f5f5f", "#bfd9d6", "#ecf6f5", "#0b5e5a", "#ffffff", "#b04a14", "#d6f2a8", "#cfe0de"],
    ["노란 갱지", "#fbf0cf", "#2a1c05", "#5f4a1c", "#d9c488", "#f3e4b3", "#6b3d00", "#ffffff", "#a02a14", "#ffb27a", "#d9c78f"],
    ["야간 독서실", "#181b20", "#f2f2ee", "#b3b6bd", "#3a3f48", "#22262d", "#e8d9a8", "#181b20", "#ff9585", "rgba(232,217,168,.28)", "#0b0d10"],
    ["파랑 야간", "#0f1a33", "#eef3ff", "#a9b8de", "#28385f", "#172545", "#8fb8ff", "#0f1a33", "#ff9f8a", "rgba(143,184,255,.28)", "#070d1c"]
  ]);
  var ART4 = {
    a: "<g fill='none' stroke='#000' stroke-width='8'><rect x='100' y='130' width='440' height='640'/><rect x='116' y='146' width='408' height='608'/><path d='M320 260V730'/>" +
      seq(7, function (i) { return "<path d='M140 " + (300 + i * 60) + "H290M350 " + (300 + i * 60) + "H500'/>"; }) + "</g><rect x='140' y='180' width='360' height='44'/>",
    b: "<circle cx='420' cy='540' r='54' fill='none' stroke='#000' stroke-width='12'/>"
  };
  var h1pre = [
    "@ .deco::before{content:'';position:absolute;left:100px;right:100px;top:40px;height:7px;border-top:4px solid var(--ink);border-bottom:1px solid var(--ink)}",
    "@ .deco::after{content:'';position:absolute;left:100px;right:100px;bottom:62px;height:7px;border-top:1px solid var(--ink);border-bottom:4px solid var(--ink)}",
    "@ .eyebrow{letter-spacing:.14em}@ .eyebrow .eb{border-bottom:3px double var(--ink)}",
    "@ .title::after{content:'';display:block;height:6px;margin-top:12px;border-top:4px solid var(--ink);border-bottom:1px solid var(--ink)}",
    "@ ul.pts:not(.goals){counter-reset:p}@ ul.pts:not(.goals) li{counter-increment:p}",
    "@ ul.pts:not(.goals) li::before{content:counter(p) '.';width:auto;height:auto;border-radius:0;background:none;color:var(--ink);font:800 30px/1.45 var(--f-display);left:0;top:0}",
    "@ .side.right ul.pts:not(.goals) li::before{background:none;color:var(--accent2)}"
  ];
  var h1post = [
    BOX + "{border-radius:0}",
    "@ .key:not(.key-line){border-radius:0}@ .opt,@ .ord{border-radius:0;border-color:var(--ink);box-shadow:0 4px 0 var(--ink)}@ .cards .card::before{border-radius:0}",
    "@ .tbl thead th{background:var(--ink);color:var(--sheet)}@ .num{border-top-width:4px}",
    COMMON
  ];
  F.push({
    id: "fm-high-1", pack: "06", sub: "high", name: "수능 문제지",
    desc: "겹줄 머리와 바닥, 번호 목록, 각진 선 상자. 모의고사 풀이나 개념 정리 수업에 맞습니다.",
    fonts: { display: "myeongjo", body: "noto" }, titleWeight: 800, radius: 2,
    vars: h1p[0].vars, css: assemble(h1pre, { surface: "outline", band: "solid" }, h1post, ART4), palettes: h1p
  });

  /* =====================================================================
     고등학교 2. 플래너 시간표: 요일 칸 머리띠, 모눈 칸, 올린 면 카드
     ===================================================================== */
  var h2p = toned([
    ["파랑 플래너", "#fbfcfe", "#14202e", "#52606f", "#d4dce6", "#ffffff", "#1257a8", "#ffffff", "#c43d12", "#ffe27a", "#e3e8f0"],
    ["초록 플래너", "#fbfdfb", "#13241a", "#50625a", "#d3e1d8", "#ffffff", "#1b7a47", "#ffffff", "#b44a12", "#dff3a0", "#dde8e0"],
    ["주황 플래너", "#fffdfa", "#2a1b0d", "#6a5340", "#efdcc4", "#ffffff", "#bb4a08", "#ffffff", "#1d5fa8", "#ffe08a", "#eee2d0"],
    ["보라 플래너", "#fdfcff", "#1f1a3a", "#5a5478", "#ded9f0", "#ffffff", "#5a3db5", "#ffffff", "#c4421f", "#e6dbff", "#e5e1f2"],
    ["분홍 플래너", "#fffcfd", "#34121f", "#6e4a58", "#f0d3dc", "#ffffff", "#b02a63", "#ffffff", "#1a6a85", "#ffd9e6", "#efdfe5"],
    ["청록 플래너", "#fafffe", "#0e2a2a", "#466060", "#cde4e1", "#ffffff", "#0d7a74", "#ffffff", "#b84812", "#c8f2e4", "#dbe9e7"],
    ["붉은 플래너", "#fffcfb", "#2b1412", "#6a4a46", "#f0d6d2", "#ffffff", "#b5301f", "#ffffff", "#1b5aa0", "#ffe08a", "#efe0dd"],
    ["먹 플래너", "#f9f9f8", "#161616", "#555555", "#d9d9d6", "#ffffff", "#2b2f36", "#ffffff", "#d4361f", "#ffe27a", "#e1e1de"],
    ["밤 파랑", "#121a2b", "#eaf0fb", "#a8b6d2", "#27344f", "#1a2438", "#5ea4ff", "#0a1426", "#ff9a7a", "rgba(94,164,255,.28)", "#070c16"],
    ["밤 초록", "#111c17", "#eaf6ef", "#a5c2b2", "#243b30", "#182a22", "#53d19a", "#07170f", "#ffb27a", "rgba(83,209,154,.26)", "#060e0a"]
  ]);
  var ART5 = {
    a: "<g fill='none' stroke='#000' stroke-width='6'><rect x='90' y='170' width='460' height='600'/>" +
      seq(4, function (i) { return "<path d='M" + (182 + i * 92) + " 170V770'/>"; }) + seq(5, function (i) { return "<path d='M90 " + (270 + i * 100) + "H550'/>"; }) + "</g><rect x='90' y='170' width='460' height='100'/>",
    b: "<rect x='186' y='376' width='84' height='88'/><rect x='370' y='476' width='84' height='188'/><rect x='278' y='576' width='84' height='88'/>"
  };
  var h2pre = [
    "@ .deco::before{content:'';position:absolute;left:0;right:0;top:0;height:44px;background:repeating-linear-gradient(90deg,rgba(255,255,255,.45) 0 2px,transparent 2px 20%),var(--accent)}",
    "@ .deco::after{content:'';position:absolute;left:0;right:0;top:44px;bottom:0;opacity:.1;background:repeating-linear-gradient(180deg,var(--ink) 0 1px,transparent 1px 100px),repeating-linear-gradient(90deg,var(--ink) 0 1px,transparent 1px 20%)}",
    "@ .ch-tab{top:10px;color:var(--accent-ink)}",
    "@ .eyebrow .eb{background:var(--ink);color:var(--sheet);padding:0 16px;border-radius:999px}",
    "@ .title::after{content:'';display:block;width:140px;height:8px;margin-top:12px;border-radius:4px;background:var(--accent)}"
  ];
  var h2post = [
    BOX + "{border-radius:14px}",
    "@ .key:not(.key-line){border-radius:14px}@ .opt,@ .ord{border-radius:14px}@ .cards .card::before{border-radius:10px}",
    "@ .tline .row{border-top:2px solid var(--line)}@ .tline .row > b{color:var(--accent-text)}",
    COMMON
  ];
  F.push({
    id: "fm-high-2", pack: "06", sub: "high", name: "플래너 시간표",
    desc: "요일 칸 머리띠와 모눈 칸, 시간표 같은 카드. 학습 계획이나 단계별 일정을 짜는 수업에 맞습니다.",
    fonts: { display: "wanted", body: "pretendard" }, titleWeight: 800, radius: 14,
    vars: h2p[0].vars, css: assemble(h2pre, { surface: "raised", band: "solid" }, h2post, ART5), palettes: h2p
  });

  /* =====================================================================
     고등학교 3. 스위스 그리드: 12칸 눈금, 위 굵은 선만 두른 상자
     ===================================================================== */
  var h3p = toned([
    ["흰 바탕 빨강", "#fafaf7", "#111111", "#555555", "#d4d4ce", "#efefe9", "#111111", "#ffffff", "#d6261c", "#ffe500", "#e2e2dc"],
    ["크림 코발트", "#f6f1e6", "#12141c", "#565a66", "#d8d0bd", "#ece4d2", "#1a3a9e", "#ffffff", "#c02c06", "#ffd84a", "#e6dfcf"],
    ["연회색 청록", "#f1f3f4", "#0f1a1c", "#4f5d60", "#d0d7d9", "#e5eaeb", "#0a5a63", "#ffffff", "#c22c12", "#ffe34d", "#dde3e4"],
    ["노란 쪽", "#ffe500", "#111111", "#4d4d00", "#cdb800", "#fff2a0", "#111111", "#ffe500", "#c1121a", "#fffbe0", "#d8c400"],
    ["분홍 쪽", "#ffd9e0", "#1a0b10", "#5a2f3b", "#eeb1be", "#ffc7d3", "#1a0b10", "#ffd9e0", "#b0102e", "#fff2a8", "#e6bfc8"],
    ["파란 쪽", "#1740c8", "#ffffff", "#cdd8ff", "#4a6ae0", "#2650d4", "#ffffff", "#1740c8", "#ffd400", "rgba(255,212,0,.35)", "#0c2478"],
    ["연두 쪽", "#e4f2d0", "#11200b", "#435a38", "#bcd49e", "#d6e9bc", "#11200b", "#e4f2d0", "#b2300a", "#fff08a", "#d0e2b8"],
    ["라일락 쪽", "#e6defa", "#14102b", "#4b4570", "#c4b8ee", "#d9cff5", "#14102b", "#e6defa", "#b01d05", "#fff08a", "#d4c9f0"],
    ["검정 쪽", "#0e0e0e", "#f4f4f0", "#b0b0aa", "#333333", "#1a1a1a", "#f4f4f0", "#0e0e0e", "#ff4a36", "rgba(255,229,0,.30)", "#000000"],
    ["남색 쪽", "#0b1b3a", "#f1f5ff", "#a8b8de", "#22386a", "#12285a", "#f1f5ff", "#0b1b3a", "#ffcf33", "rgba(255,207,51,.30)", "#050d20"]
  ]);
  var ART6 = {
    a: "<rect x='100' y='250' width='400' height='400'/>" + seq(13, function (i) { return "<rect x='" + (100 + i * 34) + "' y='140' width='4' height='70'/>"; }),
    b: "<circle cx='430' cy='260' r='120'/>"
  };
  var h3pre = [
    "@ .deco::before{content:'';position:absolute;left:100px;right:100px;top:40px;height:14px;background:repeating-linear-gradient(90deg,var(--ink) 0 2px,transparent 2px 8.3333%)}",
    "@ .deco::after{content:'';position:absolute;left:100px;top:30px;width:8.3333%;height:10px;background:var(--accent2)}",
    "@ .title{letter-spacing:-.05em}",
    "@ .eyebrow .eb::before{content:'';display:inline-block;width:14px;height:14px;margin-right:12px;background:var(--accent2)}",
    "@ ul.pts:not(.goals) li::before{width:14px;height:14px;border-radius:0;background:var(--accent2)}"
  ];
  var h3post = [
    BOX + "{border-radius:0}",
    "@ .key:not(.key-line){border-radius:0}@ .opt,@ .ord{border-radius:0}@ .cards .card::before{border-radius:0}@ .key-chip{border-radius:0}",
    "@ .tbl thead th{background:var(--ink);color:var(--sheet);border-radius:0}",
    COMMON
  ];
  F.push({
    id: "fm-high-3", pack: "06", sub: "high", name: "스위스 그리드",
    desc: "12칸 눈금과 위 굵은 선만 두른 상자, 장식을 덜어 낸 스위스풍 편집. 핵심만 또렷하게 보여 주는 고등학교 수업에 맞습니다.",
    fonts: { display: "gothica1", body: "gothica1" }, titleWeight: 800, radius: 0,
    vars: h3p[0].vars, css: assemble(h3pre, { surface: "rule", band: "solid" }, h3post, ART6), palettes: h3p
  });

  /* =====================================================================
     시험 1. OMR 답안지: 왼쪽 위 타이밍 마크, 빈 마킹 동그라미, 강조색 선 상자
     ===================================================================== */
  var e1p = toned([
    ["분홍 OMR", "#fff6f4", "#2a2323", "#5f5252", "#f1c9c2", "#fffcfb", "#c0392b", "#ffffff", "#7a1d14", "#ffe2dc", "#e8cdc8"],
    ["초록 OMR", "#f5fff6", "#1d2b20", "#4c5f50", "#c3e6c8", "#fcfffc", "#1a7a33", "#ffffff", "#14501f", "#d9f7b8", "#cde5d0"],
    ["하늘 OMR", "#f3faff", "#12263a", "#476078", "#bcdcf3", "#fbfeff", "#0f6ab5", "#ffffff", "#0b3a6e", "#cdeaff", "#c4dcee"],
    ["보라 OMR", "#fbf7ff", "#261a3a", "#5a4d78", "#dccdf3", "#fefcff", "#7a3fc4", "#ffffff", "#4a1d8a", "#ead9ff", "#ddd2ec"],
    ["노랑 OMR", "#fffdf0", "#2e2808", "#605716", "#f0e39a", "#fffef8", "#9c6a00", "#ffffff", "#6b3d00", "#ffe98a", "#e8dfae"],
    ["흑백 OMR", "#f7f7f6", "#111111", "#505050", "#d0d0cc", "#ffffff", "#222222", "#ffffff", "#8a1c1c", "#dcdcd4", "#dadad6"],
    ["주황 OMR", "#fff8f1", "#33200f", "#6a5039", "#f6d7bc", "#fffdfb", "#b4500e", "#ffffff", "#7a2e00", "#ffd9ac", "#ead6c0"],
    ["청록 OMR", "#f2fffc", "#0b2d29", "#3f6561", "#b5e8e0", "#fbfffe", "#0a7a70", "#ffffff", "#064540", "#bff5ea", "#c6e4de"],
    ["밤 OMR", "#14182a", "#f1f3fb", "#aab2cf", "#2f3656", "#1c2238", "#ff8a7a", "#14182a", "#ffd0c8", "rgba(255,138,122,.28)", "#080a14"],
    ["초록 밤 OMR", "#0f1f17", "#effaf1", "#a6c4ad", "#25402f", "#162b20", "#6fe08f", "#0f1f17", "#c8f7d4", "rgba(111,224,143,.26)", "#060f0a"]
  ]);
  var ART7 = {
    a: "<g fill='none' stroke='#000' stroke-width='8'>" + seq(40, function (i) { return "<circle cx='" + (130 + (i % 5) * 90) + "' cy='" + (170 + Math.floor(i / 5) * 90) + "' r='30'/>"; }) + "</g>",
    b: seq(8, function (j) { return "<circle cx='" + (130 + ((j * 3 + 1) % 5) * 90) + "' cy='" + (170 + j * 90) + "' r='26'/>"; })
  };
  var RING = "radial-gradient(circle at 17px 17px,transparent 0 10px,var(--accent) 11px 13px,transparent 14px)";
  var e1pre = [
    "@ .deco::before{content:'';position:absolute;left:34px;top:70px;bottom:70px;width:30px;background:repeating-linear-gradient(180deg,var(--ink) 0 14px,transparent 14px 40px)}",
    "@ .deco::after{content:'';position:absolute;left:100px;right:100px;top:26px;height:14px;background:repeating-linear-gradient(90deg,var(--ink) 0 22px,transparent 22px 54px)}",
    "@ .title::after{content:'';display:block;width:300px;height:34px;margin-top:16px;background:radial-gradient(circle at 137px 17px,var(--ink) 0 11px,transparent 12px) 0 0/300px 34px no-repeat," + RING + " 0 0/60px 34px repeat-x}",
    "@ ul.pts:not(.goals) li::before{width:26px;height:26px;border-radius:50%;background:none;border:3px solid var(--accent);top:.4em;left:2px}",
    "@ .side.right ul.pts:not(.goals) li::before{background:none;border-color:var(--accent2)}"
  ];
  var e1post = [
    BOX + "{border-color:var(--accent);border-radius:12px}",
    "@ .key:not(.key-line){border-radius:12px}@ .opt,@ .ord{border-radius:12px}@ .cards .card::before{border-radius:10px}",
    "@ .quiz.revealed .opt.ans,@ .opt.ans{background:var(--accent);color:var(--accent-ink)}@ .opt.ans i{color:var(--accent-ink)}",
    COMMON
  ];
  F.push({
    id: "fm-exam-1", pack: "06", sub: "exam", name: "OMR 답안지",
    desc: "타이밍 마크와 마킹 동그라미, 수험번호 마킹판 무늬. 객관식 풀이와 시험 안내 수업에 맞습니다.",
    fonts: { display: "plex", body: "plex" }, titleWeight: 700, radius: 12,
    vars: e1p[0].vars, css: assemble(e1pre, { surface: "outline", band: "solid" }, e1post, ART7), palettes: e1p
  });

  /* =====================================================================
     시험 2. 채점 빨간 동그라미: 빨간 펜 겹물결 밑줄, 동그라미 친 낱말, 눌린 그림자 상자
     ===================================================================== */
  var e2p = toned([
    ["빨간 펜", "#fffdf8", "#1d2433", "#565e6d", "#dce0e8", "#f7f5ef", "#1b3a7a", "#ffffff", "#c4231a", "#ffe98a", "#e4e0d6"],
    ["파란 펜", "#fcfdff", "#101a2e", "#4a5670", "#d4dcec", "#f2f5fb", "#8a1f1f", "#ffffff", "#1448b0", "#ffe27a", "#dde2ee"],
    ["초록 펜", "#fcfffb", "#14241a", "#4b5f52", "#d3e3d8", "#f1f7f2", "#3a2a6b", "#ffffff", "#0f7433", "#f6f1a0", "#dce6de"],
    ["분홍 펜", "#fffcfd", "#2a1520", "#65495a", "#ecd6df", "#faf1f5", "#20457a", "#ffffff", "#c2185b", "#ffe8a0", "#eadde3"],
    ["주황 펜", "#fffcf7", "#2c1d10", "#685543", "#efdfcb", "#f9f2e7", "#1d4f7c", "#ffffff", "#bd4a14", "#ffe28a", "#ece1d1"],
    ["보라 펜", "#fdfcff", "#1e1a33", "#58547a", "#dcd8ee", "#f4f2fb", "#124f55", "#ffffff", "#7c2fc4", "#e9defe", "#e4e0f0"],
    ["갈색 펜", "#f8f1e1", "#2b2112", "#5e4f35", "#d8c9a6", "#f0e6cf", "#3b3a6b", "#ffffff", "#a23412", "#ffd978", "#ddd0b4"],
    ["먹물 펜", "#fafaf8", "#131313", "#4f4f4f", "#d6d6d2", "#f1f1ee", "#131313", "#ffffff", "#222222", "#ffe45c", "#dededa"],
    ["칠판 채점", "#1b2430", "#eef2f7", "#adb8c8", "#34414f", "#232e3c", "#9fc7ff", "#101822", "#ff7a6a", "rgba(255,122,106,.28)", "#0a0f16"],
    ["갱지 채점", "#2a2418", "#f7efd8", "#cbbf9c", "#4b4128", "#342d1e", "#ffd873", "#2a2418", "#ff8f7a", "rgba(255,216,115,.30)", "#14110a"]
  ]);
  var ART8 = {
    a: "<g fill='none' stroke='#000' stroke-width='7'><rect x='120' y='170' width='400' height='560'/><path d='M320 170V730'/>" +
      seq(8, function (i) { return "<path d='M120 " + (232 + i * 62) + "H520'/>"; }) + "</g>",
    b: "<ellipse cx='350' cy='320' rx='190' ry='80' fill='none' stroke='#000' stroke-width='16' transform='rotate(-6 350 320)'/>" +
      "<path d='M190 590Q270 560 350 590T510 590M190 650Q270 620 350 650T510 650' fill='none' stroke='#000' stroke-width='16' stroke-linecap='round'/>"
  };
  var e2pre = [
    "@ .title::after{content:'';display:block;width:min(100%,560px);height:20px;margin-top:6px;background:var(--accent2);" + WAVE2 + "}"
  ];
  var e2post = [
    BOX + "{border-radius:4px;box-shadow:6px 6px 0 var(--accent2)}",
    "@ .slide em.k{background:none;border:3px solid var(--accent2);border-radius:50% 46% 52% 48%/58% 50% 50% 44%}",
    "@ .key:not(.key-line) em.k{border-color:transparent}",
    "@ .key:not(.key-line){border-radius:4px}@ .opt,@ .ord{border-radius:4px}@ .cards .card::before{border-radius:4px}",
    "@ .opt.sel{border-color:var(--accent2);box-shadow:inset 0 0 0 2px var(--accent2)}",
    "@ .num{border-top-width:5px}@ .num:first-child,@ .num.hl{border-color:var(--accent2)}",
    "@ .tbl tbody tr.hl{background:var(--mark)}@ .tbl tbody tr.hl th,@ .tbl tbody tr.hl td{text-decoration:underline wavy var(--accent2);text-underline-offset:6px}",
    COMMON
  ];
  F.push({
    id: "fm-exam-2", pack: "06", sub: "exam", name: "채점 동그라미",
    desc: "빨간 펜 겹물결 밑줄과 동그라미 친 낱말, 점수표 무늬. 채점·피드백과 시험 후 해설 수업에 맞습니다.",
    fonts: { display: "yeonsung", body: "pretendard" }, titleWeight: 700, radius: 4,
    vars: e2p[0].vars, css: assemble(e2pre, { surface: "pop", band: "solid" }, e2post, ART8), palettes: e2p
  });

  /* =====================================================================
     시험 3. 오답 노트: 점 모눈 종이, 붉은 여백선, 점선 상자, 형광펜 제목 밑줄
     ===================================================================== */
  var e3p = toned([
    ["크림 노트", "#fbf7ee", "#2b2a33", "#5f5d6b", "#d9d2c0", "#fffdf6", "#2a4cab", "#ffffff", "#b8321f", "#ffe27a", "#ddd5c0"],
    ["초록 노트", "#fcfdfb", "#1f2a22", "#54635a", "#d8e0d3", "#ffffff", "#1e6b4a", "#ffffff", "#b53a22", "#e8f59a", "#dde4da"],
    ["회색 노트", "#f6f6f4", "#202226", "#575a62", "#d5d6d8", "#ffffff", "#3a4a8c", "#ffffff", "#b32d2e", "#fff09a", "#dcdcda"],
    ["분홍 노트", "#fff8f8", "#33202a", "#6a525b", "#efd5da", "#fffefe", "#7a3a8c", "#ffffff", "#b0283d", "#ffd9e3", "#ecdcdf"],
    ["하늘 노트", "#f5fbff", "#14283a", "#4b6277", "#cfe2ee", "#ffffff", "#0f5a96", "#ffffff", "#b5361f", "#d8eefc", "#d9e6ee"],
    ["노랑 노트", "#fffbe8", "#2f2a12", "#62592a", "#eadf9e", "#fffef6", "#6b4a00", "#ffffff", "#ab2f1a", "#ffe066", "#e8e0b4"],
    ["보라 노트", "#faf8ff", "#251f3d", "#5c5680", "#dcd6ee", "#ffffff", "#4a3a9a", "#ffffff", "#b0302f", "#e5dcff", "#e0dbee"],
    ["민트 노트", "#f5fffb", "#10302a", "#446459", "#c9e8de", "#ffffff", "#0d7a68", "#ffffff", "#b5391f", "#c9f3e4", "#d6e8e1"],
    ["밤 남색 노트", "#181c2c", "#eef1fa", "#adb4cc", "#2c3350", "#202640", "#8fb2ff", "#12162a", "#ff8f7a", "rgba(143,178,255,.28)", "#0a0c16"],
    ["밤 갈색 노트", "#261e18", "#f7ece0", "#cdb9a4", "#44362b", "#30261e", "#ffc27a", "#261e18", "#ff8f7a", "rgba(255,194,122,.28)", "#120d09"]
  ]);
  var ART9 = {
    a: "<path d='M170 480L290 610L510 300' fill='none' stroke='#000' stroke-width='34' stroke-linecap='round' stroke-linejoin='round'/>",
    b: "<circle cx='330' cy='450' r='230' fill='none' stroke='#000' stroke-width='28'/>"
  };
  var e3pre = [
    "@ .deco::after{content:'';position:absolute;left:0;right:0;top:0;bottom:0;opacity:.1;background:radial-gradient(var(--ink) 2.4px,transparent 3px) 20px 20px/40px 40px}",
    "@ .deco::before{content:'';position:absolute;left:84px;top:0;bottom:0;width:3px;background:var(--accent2);opacity:.6}",
    "@ .title::after{content:'';display:block;width:min(100%,420px);height:14px;margin-top:6px;border-radius:3px;background:var(--mark)}"
  ];
  var e3post = [
    BOX + "{border:3px dashed var(--muted);border-radius:8px}",
    "@ .slide .side{border-top:8px solid var(--accent)}@ .slide .side.right{border-top-color:var(--accent2)}",
    "@ .opt,@ .ord{border-style:dashed;border-radius:8px}@ .cards .card::before{border-radius:8px}@ .key:not(.key-line){border-radius:8px}",
    "@ .num{border-top:4px dashed var(--ink)}@ .tline .row{border-top:2px dashed var(--line)}",
    COMMON
  ];
  F.push({
    id: "fm-exam-3", pack: "06", sub: "exam", name: "오답 노트",
    desc: "점 모눈 종이에 붉은 여백선, 점선 상자와 형광펜 밑줄. 틀린 문제를 다시 풀어 보는 오답 정리 수업에 맞습니다.",
    fonts: { display: "dohyeon", body: "pretendard" }, titleWeight: 400, radius: 8,
    vars: e3p[0].vars, css: assemble(e3pre, { surface: "outline", band: "solid" }, e3post, ART9), palettes: e3p
  });
})(typeof window !== "undefined" ? window : globalThis);

/* 디자인 묶음 03: 사회(지도·대시보드·정책 브리핑) · 역사(족자·박물관·단청) · 기술·가정(청사진·레시피 카드·공구함)
   템플릿은 색 · 글꼴 · 모서리 · 상자 겉 한 가지 · 무늬 한 가지만 정한다. 상자 · 띠 · 표지의 겉은 공통 도우미(DeckKit, kit.js)가 만든다.
   배치 · 여백 · 글자 크기는 엔진이 정한 그대로 둔다(참고/시안-템플릿/갈래-지시서.md).
   예전에 본문 여백을 밀어 자리를 내주던 장식(지도 테두리 · 메뉴 막대 · 족자 틀 · 도면 틀 · 색인 카드)은 여백 100 안쪽 가장자리(폭 64 이하)로 줄였다 */
(function (g) {
  "use strict";
  var F = g.DeckFamilies || (g.DeckFamilies = []);
  var K = g.DeckKit;

  /* ---------- 도우미 ---------- */
  function svg(s) { return 'url("data:image/svg+xml,' + encodeURIComponent(s) + '")'; }
  var NS = "xmlns='http://www.w3.org/2000/svg'";
  function rgb(hex) { var n = parseInt(hex.slice(1), 16); return [n >> 16, (n >> 8) & 255, n & 255]; }
  function lum(hex) {
    return rgb(hex).map(function (c) { c /= 255; return c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4); })
      .reduce(function (a, c, i) { return a + c * [0.2126, 0.7152, 0.0722][i]; }, 0);
  }
  /* 색 한 벌: [sheet, bg, ink, muted, line, card, accent, accent-ink, accent2, mark], 덧붙일 값 */
  function pal(name, c, alpha, extra) {
    var a = rgb(c[6]), dark = lum(c[0]) < 0.2;
    var v = { sheet: c[0], bg: c[1], ink: c[2], muted: c[3], line: c[4], card: c[5], accent: c[6], "accent-text": c[6], "accent-ink": c[7], accent2: c[8], mark: c[9],
      "accent-soft": "rgba(" + a.join(",") + "," + (dark ? Math.min(0.3, alpha * 1.4) : alpha).toFixed(2) + ")" };
    Object.keys(extra || {}).forEach(function (k) { v[k] = extra[k]; });
    return { name: name, vars: v };
  }
  function pals(alpha, list) { return list.map(function (p) { return pal(p[0], p[1], alpha, p[2]); }); }
  function mask(u, pos) { var m = u + " " + (pos || "center/contain no-repeat"); return "-webkit-mask:" + m + ";mask:" + m; }
  function sels(list, post) { return list.map(function (x) { return "@ " + x + (post || ""); }).join(","); }

  /* ---------- 새 디자인 방향의 공통 도우미 ---------- */
  /* 색 10가지에 새 색 체계를 씌운다(바탕에 강조색 5%, 카드는 바탕보다 밝게, 면 위 강조 글자색 pop) */
  function toned(list, o) { return list.map(function (p) { return { name: p.name, vars: K.tone(p.vars, o) }; }); }
  /* 상자 열두 가지 전부를 고른 선택자(상자를 더 꾸밀 때는 늘 이 목록 전부에) */
  function box(post) { return sels(K.BOX, post); }
  /* 각진 디자인: 상자와 상자 밖의 작은 것(띠 · 보기 · 번호 꼬리표 · 띠 딱지 · 태그 · 표지 꼬리표)을 같은 모서리 값으로.
     (radius: 0 은 엔진이 빈 값으로 읽어 --radius 를 내보내지 않으므로 모서리 0 은 여기서 직접 준다) */
  function corner(r) {
    return box() + "{border-radius:" + r + "}@ .key:not(.key-line){border-radius:" + r + "}@ .opt,@ .ord{border-radius:" + r + "}@ .cards .card::before{border-radius:" + r + "}@ .key-chip{border-radius:" + r + "}@ .tags li{border-radius:" + r + "}@ .t-cover .kicker,@ .t-section .sec-label{border-radius:" + r + "}";
  }
  /* 한 색 그림(가림막)을 그리는 조각: 선 · 구멍 뚫기 */
  function line(d, w) { return "<path d='" + d + "' fill='none' stroke='#000' stroke-width='" + w + "' stroke-linecap='round' stroke-linejoin='round'/>"; }
  function holed(body, holes) {
    return "<defs><mask id='h'><rect width='640' height='900' fill='#fff'/><g fill='#000'>" + holes + "</g></mask></defs><g mask='url(#h)'>" + body + "</g>";
  }
  /* 표지 · 장 표지 · 마무리: 무늬 한 가지를 오른쪽 무늬 칸(640 × 900)에. a = 주 그림(강조색), b = 곁들인 조각(보조색, 없어도 됨).
     장 표지의 무늬 색은 도우미가 정한 면 위 글자색(--cover-ink · --cover-pop)을 따른다: 어두운 색에서는 표지형 장면이 어두운 면으로 나온다
     o.a: 표지 · 마무리에서 주 그림의 진하기, o.sec: 장 표지(색 면 위)에서 주 그림의 진하기 */
  function scenes(a, b, o) {
    o = o || {};
    function m(color, art, op) { return art ? "background:" + color + ";" + (op ? "opacity:" + op + ";" : "") + K.mask(art) : null; }
    return [].concat(
      K.cover(), K.panel("cover", m("var(--accent)", a, o.a), m("var(--accent2)", b)),
      K.section(), K.panel("section", m("var(--cover-ink,var(--accent-ink))", a, o.sec || ".26"), m("var(--cover-pop,var(--pop))", b)),
      K.finale(), K.panel("finale", m("var(--accent)", a, o.a), m("var(--accent2)", b)));
  }

  /* 모양만 쓰는 작은 SVG (색은 background로 칠한다) */
  var SEAL = svg("<svg " + NS + " viewBox='0 0 100 100'><path fill-rule='evenodd' d='M5 5H95V95H5Z M13 13V87H87V13Z'/>" +
    "<rect x='22' y='22' width='22' height='7'/><rect x='22' y='22' width='7' height='30'/><rect x='22' y='45' width='22' height='7'/>" +
    "<rect x='56' y='22' width='22' height='7'/><rect x='71' y='22' width='7' height='30'/><rect x='56' y='37' width='22' height='6'/>" +
    "<rect x='22' y='60' width='56' height='7'/><rect x='46' y='60' width='7' height='26'/><rect x='22' y='79' width='56' height='7'/></svg>");
  var BRUSH = svg("<svg " + NS + " viewBox='0 0 120 24' preserveAspectRatio='none'><path d='M3 15C22 5 62 1 117 7C105 12 96 13 88 15C62 20 30 22 6 21C2 20 1 17 3 15Z'/></svg>");
  var SCALLOP = svg("<svg " + NS + " viewBox='0 0 64 72' preserveAspectRatio='none'><path d='M0 0H64V56A32 16 0 0 1 0 56Z'/></svg>");

  /* 모든 디자인 공통: 어두운 색 벌에서도 글자가 보이게 고정색을 변수로 바꾼다 */
  var COMMON = [
    "@ ol.mk-notes li b,@ .spot,@ .act-timer.done{color:var(--sheet)}",
    "@ .stack-bar .s0{color:var(--accent-ink)}@ .stack-bar .s1{color:var(--sheet)}",
    /* 자료 카드: 도우미가 바탕을 카드색으로 바꾸므로 글자색도 템플릿 색을 따르게 한다(어두운 색에서 엔진의 고정 글자색이 묻힌다) */
    "@ .doc-card{color:var(--ink)}@ .doc-from{color:var(--muted)}"
  ];
  function css(list) { return COMMON.concat(list); }

  /* ===================== 사회 1: 등고선 지도 =====================
     겉: 선 면(범례 상자 같은 각진 테두리 + 옆으로 떨어진 옅은 면) · 모서리 0 · 무늬: 등고선과 나침반 · 틀: 눈금이 있는 지도 테두리 */
  var MAP_SCALE = "linear-gradient(90deg,var(--ink) 0 25%,transparent 0 50%,var(--ink) 0 75%,transparent 0)";
  var S1_CONTOUR = "<g fill='none' stroke='#000' stroke-width='6'><ellipse cx='330' cy='470' rx='60' ry='44'/><ellipse cx='330' cy='470' rx='120' ry='92' opacity='.85'/>" +
    "<ellipse cx='322' cy='474' rx='182' ry='146' opacity='.7'/><ellipse cx='314' cy='480' rx='246' ry='204' opacity='.55'/><ellipse cx='306' cy='486' rx='312' ry='266' opacity='.4'/><ellipse cx='298' cy='492' rx='380' ry='330' opacity='.28'/></g>";
  var S1_COMPASS = "<g transform='translate(390 110) scale(.95)'><path d='M100 0L113 87L200 100L113 113L100 200L87 113L0 100L87 87Z'/><path opacity='.55' d='M150 50L106 100L150 150L100 106L50 150L94 100L50 50L100 94Z'/>" +
    "<circle cx='100' cy='100' r='64' fill='none' stroke='#000' stroke-width='4'/></g>";
  var S1_PALS = toned(pals(0.12, [
      ["지형도", ["#f3efe2", "#d8d0b8", "#1f2a22", "#525d4c", "#cbc2a5", "#fbf8ee", "#2f5d3a", "#ffffff", "#a8481f", "#f2d46b"]],
      ["바다 해도", ["#eef4f6", "#cfdde3", "#10273a", "#475d6c", "#bfd2dc", "#f9fcfd", "#1d5a8a", "#ffffff", "#b2452a", "#ffe08a"]],
      ["사막", ["#f5ead6", "#e0cba5", "#2e2216", "#655541", "#dcc8a4", "#fcf6ea", "#924614", "#ffffff", "#2b6266", "#ffd27a"]],
      ["행정 구역", ["#f4f4f1", "#dadad2", "#1d1f24", "#545961", "#d3d3cc", "#ffffff", "#6a3d8f", "#ffffff", "#ad4515", "#e9d5ff"]],
      ["밤바다", ["#0f1d2c", "#08121c", "#e6eef5", "#9db2c6", "#2a4157", "#152739", "#7fd1c7", "#0a1d1c", "#f2b36b", "rgba(242,179,107,.35)"]],
      ["등산로", ["#eef1e6", "#d3dac2", "#1d2618", "#4d5843", "#c7cfb3", "#f8faf2", "#3d6b1f", "#ffffff", "#b53627", "#ffe27a"]],
      ["옛 지도", ["#efe3c8", "#d6c29a", "#2b2014", "#5a4830", "#d4c09a", "#f8efda", "#7a3b1d", "#ffffff", "#2d5a6b", "#f4cf86"]],
      ["위성 사진", ["#14201a", "#0b130f", "#e9f1ea", "#a4b8aa", "#2c3d33", "#1b2a22", "#a8d672", "#14200d", "#ffb38a", "rgba(168,214,114,.32)"]],
      ["학교 둘레", ["#f2f6fb", "#d6e2ef", "#16233a", "#4d5d76", "#cfdbe9", "#ffffff", "#1f4fa3", "#ffffff", "#b84b1a", "#ffd98a"]],
      ["화산 지형", ["#f6ece8", "#e4cfc6", "#2a1714", "#644740", "#e0c8bf", "#fdf7f4", "#9c2a1a", "#ffffff", "#3c5a2a", "#ffd08a"]]
    ]));
  F.push({
    id: "fm-soc-1", pack: "03", sub: "soc",
    name: "등고선 지도", desc: "눈금이 있는 지도 테두리와 옅은 등고선, 제목 밑 축척 막대, 범례 상자 같은 각진 칸. 표지에는 등고선과 나침반이 놓입니다. 지리·지역·환경 수업에서 장소를 짚어 가며 설명할 때 좋습니다.",
    fonts: { display: "nanumgothic", body: "noto" }, titleWeight: 800, radius: 0,
    vars: S1_PALS[0].vars, palettes: S1_PALS,
    css: css([
      /* 지도 테두리: 두 겹 선과 눈금(가장자리 22~40) */
      "@ .deco::before{content:'';position:absolute;inset:22px;border:2px solid var(--ink);box-shadow:inset 0 0 0 5px var(--sheet),inset 0 0 0 6px var(--ink);" +
        "background:repeating-linear-gradient(90deg,var(--ink) 0 2px,transparent 2px 50px) 0 6px/100% 10px no-repeat,repeating-linear-gradient(90deg,var(--ink) 0 2px,transparent 2px 50px) 0 calc(100% - 6px)/100% 10px no-repeat," +
        "repeating-linear-gradient(var(--ink) 0 2px,transparent 2px 50px) 6px 0/10px 100% no-repeat,repeating-linear-gradient(var(--ink) 0 2px,transparent 2px 50px) calc(100% - 6px) 0/10px 100% no-repeat}",
      /* 등고선: 본문 칸을 지나므로 옅게 */
      "@ .deco::after{content:'';position:absolute;right:-180px;top:-250px;width:1000px;height:820px;opacity:.55;background:repeating-radial-gradient(ellipse 520px 420px at 50% 50%,transparent 0 30px,var(--line) 30px 33px);" +
        "-webkit-mask-image:radial-gradient(closest-side,#000 30%,transparent 100%);mask-image:radial-gradient(closest-side,#000 30%,transparent 100%)}",
      "@ .ch-tab{top:44px}",
      /* 머리말 앞: 위치 핀 (제목 앞에 두면 제목 폭을 먹어 두 줄로 꺾인다) */
      "@ .eyebrow::before{content:'';flex:none;width:22px;height:22px;margin-left:2px;border-radius:50% 50% 50% 0;transform:rotate(-45deg);background:radial-gradient(circle,var(--sheet) 0 4px,var(--accent2) 5px)}",
      /* 제목 밑: 지도 축척 막대 */
      "@ .title::after{content:'';display:block;width:120px;height:14px;margin-top:14px;box-sizing:border-box;border:2px solid var(--ink);background:" + MAP_SCALE + "}",
      "@ ul.pts li::before{width:20px;height:20px;box-sizing:border-box;border-radius:50%;background:var(--sheet);border:5px solid var(--accent);top:.5em;left:2px}"
    ]).concat(
      K.skin({ surface: "outline", band: "solid" }),
      [box() + "{box-shadow:6px 6px 0 var(--line)}",
        "@ .opt,@ .ord{border-color:var(--ink)}",
        corner("0")],
      scenes(S1_CONTOUR, S1_COMPASS, { a: ".6", sec: ".3" }))
  });

  /* ===================== 사회 2: 데이터 대시보드 =====================
     겉: 올린 면(위젯 카드) · 모서리 14 · 무늬: 도넛 그래프와 막대 · 틀: 왼쪽 메뉴 막대(폭 64)와 위쪽 상태 줄 */
  var S2_DONUT = "<circle cx='320' cy='330' r='150' fill='none' stroke='#000' stroke-width='70' opacity='.16'/>" +
    "<circle cx='320' cy='330' r='150' fill='none' stroke='#000' stroke-width='70' stroke-dasharray='584 942' transform='rotate(-90 320 330)'/>" +
    "<path d='M110 760h70V690h-70zM210 760h70V640h-70z' opacity='.45'/><path d='M310 760h70V670h-70z' opacity='.7'/><path d='M410 760h70V600h-70z'/><path d='M90 776h460v8H90z' opacity='.5'/>";
  var S2_SLICE = "<circle cx='320' cy='330' r='150' fill='none' stroke='#000' stroke-width='70' stroke-dasharray='179 942' stroke-dashoffset='-584' transform='rotate(-90 320 330)'/><path d='M510 760h40V560h-40z'/>";
  var S2_PALS = toned(pals(0.12, [
      ["관제실", ["#121a2b", "#0b1020", "#e8eefb", "#9fb0cc", "#2a3754", "#18233a", "#4cc9f0", "#04121f", "#ffb703", "rgba(255,183,3,.33)"]],
      ["흰 보고서", ["#f4f6fa", "#dfe4ec", "#121826", "#4d596e", "#dfe4ec", "#ffffff", "#2459d6", "#ffffff", "#bd3f0b", "#ffe08a"]],
      ["초록 지표", ["#0f1f1a", "#08120f", "#e6f4ee", "#9cbfb1", "#24413a", "#16302a", "#3ddc97", "#05170f", "#ff8fa3", "rgba(61,220,151,.30)"]],
      ["보라 분석", ["#17142b", "#0d0b1c", "#eeeaff", "#b0a8d6", "#332c57", "#211c3d", "#b69cff", "#160f2f", "#4fd1c5", "rgba(182,156,255,.35)"]],
      ["민트", ["#f1f7f6", "#d5e6e3", "#10231f", "#48605b", "#d3e4e0", "#ffffff", "#0f7b6c", "#ffffff", "#bd3f0b", "#c6f6e6"]],
      ["주황 경보", ["#1d1712", "#120d09", "#f7efe6", "#c4b19c", "#3d3127", "#2a211a", "#ff9f43", "#1d1205", "#6fc3ff", "rgba(255,159,67,.33)"]],
      ["남색", ["#eef1f8", "#d3daea", "#141b33", "#4a5473", "#d6dcea", "#ffffff", "#3a3fb8", "#ffffff", "#a8158f", "#fde68a"]],
      ["탄소", ["#1b1d21", "#111214", "#eceef1", "#a7adb7", "#33373e", "#24272c", "#f4d35e", "#1b1a0e", "#5ec8ff", "rgba(244,211,94,.30)"]],
      ["산호", ["#fbf3f1", "#ecd9d4", "#2a1614", "#684944", "#ecd9d4", "#ffffff", "#b83528", "#ffffff", "#1f6f8b", "#ffd6a5"]],
      ["하늘", ["#f0f6fc", "#d2e3f3", "#0f2236", "#455e75", "#d2e3f3", "#ffffff", "#0b67ae", "#ffffff", "#a64c07", "#fff1a8"]]
    ]));
  F.push({
    id: "fm-soc-2", pack: "03", sub: "soc",
    name: "데이터 대시보드", desc: "왼쪽 가장자리의 메뉴 막대와 위쪽 상태 줄, 떠 있는 위젯 카드. 표지에는 도넛 그래프와 막대가 놓입니다. 통계·경제·여론처럼 숫자로 사회를 읽는 수업에 맞습니다.",
    fonts: { display: "wanted", body: "pretendard" }, titleWeight: 800, radius: 14,
    vars: S2_PALS[0].vars, palettes: S2_PALS,
    css: css([
      /* 왼쪽 메뉴 막대(폭 64: 여백 100 안쪽 가장자리) */
      "@ .deco::before{content:'';position:absolute;left:0;top:0;bottom:0;width:64px;border-right:1px solid var(--line);" +
        "background:linear-gradient(135deg,var(--accent),var(--accent2)) 14px 20px/36px 36px no-repeat,linear-gradient(var(--accent),var(--accent)) 0 96px/5px 48px no-repeat," +
        "radial-gradient(circle,var(--accent) 0 8px,transparent 9px) 50% 100px/64px 40px no-repeat,radial-gradient(circle,var(--muted) 0 6px,transparent 7px) 50% 164px/64px 40px no-repeat," +
        "radial-gradient(circle,var(--muted) 0 6px,transparent 7px) 50% 220px/64px 40px no-repeat,radial-gradient(circle,var(--muted) 0 6px,transparent 7px) 50% 276px/64px 40px no-repeat,var(--card)}",
      /* 위쪽 상태 줄(본문 칸 위 56) */
      "@ .deco::after{content:'';position:absolute;left:64px;right:0;top:0;height:56px;border-bottom:1px solid var(--line);" +
        "background:radial-gradient(circle,var(--accent2) 0 6px,transparent 7px) 36px 50%/16px 16px no-repeat,linear-gradient(var(--line),var(--line)) 66px 50%/180px 8px no-repeat,linear-gradient(var(--line),var(--line)) 262px 50%/90px 8px no-repeat}",
      "@ .ch-tab{top:16px}",
      /* 제목 밑: 색이 흐르는 막대 */
      "@ .title::after{content:'';display:block;width:120px;height:8px;margin-top:16px;border-radius:4px;background:linear-gradient(90deg,var(--accent),var(--accent2))}",
      "@ .eyebrow::before{content:'';flex:none;width:12px;height:12px;border-radius:50%;background:var(--accent2);box-shadow:0 0 0 5px var(--accent-soft)}",
      "@ .eyebrow .eb{border:1px solid var(--line);background:var(--card);border-radius:999px;padding:1px 16px}",
      "@ ul.pts li::before{width:14px;height:14px;border-radius:4px;top:.56em}"
    ]).concat(
      K.skin({ surface: "raised", band: "solid" }),
      scenes(S2_DONUT, S2_SLICE, { sec: ".5" }))
  });

  /* ===================== 사회 3: 정책 브리핑 =====================
     겉: 괘선 면(위 굵은 강조색 선) · 모서리 0 · 무늬: 보고서 한 장과 직인 · 틀: 위 가장자리 머리띠 */
  var S3_DOC = (function () {
    var d = "", y;
    for (y = 390; y <= 670; y += 40) d += "M150 " + y + "H" + (y % 120 === 30 ? 400 : 490);
    return "<path d='M110 150h420v600H110z' opacity='.14'/>" + line("M110 150h420v600H110z", 8) + "<path d='M110 150h420v70H110z'/><path d='M150 270h250v44H150z' opacity='.6'/>" +
      "<path d='" + d + "' fill='none' stroke='#000' stroke-width='10' opacity='.5'/>";
  })();
  var S3_STAMP = "<circle cx='460' cy='660' r='78' fill='none' stroke='#000' stroke-width='12'/><circle cx='460' cy='660' r='46'/>";
  var S3_PALS = toned(pals(0.08, [
      ["청색 브리핑", ["#ffffff", "#e3e7ee", "#1a1f2b", "#505868", "#d5dbe5", "#f3f6fa", "#1b3f8b", "#ffffff", "#bb3628", "#fff0a0"]],
      ["녹색 정책", ["#ffffff", "#e1e9e4", "#17231d", "#4d5d53", "#d3e0d8", "#f2f7f4", "#1d6b46", "#ffffff", "#ae4318", "#ffeaa0"]],
      ["자주 보고", ["#fffdfb", "#ebe2e6", "#24161d", "#5d4b54", "#e3d5dc", "#f8f2f5", "#7a1f4b", "#ffffff", "#1f5f8b", "#ffe3ec"]],
      ["회색 공문", ["#f7f7f5", "#deded9", "#1b1b1b", "#535353", "#d4d4ce", "#ffffff", "#2b2b2b", "#ffffff", "#ad241d", "#ffe27a"]],
      ["하늘 시민", ["#f7fbff", "#dae8f5", "#13263b", "#495e76", "#d0e1f2", "#ffffff", "#0a5ea8", "#ffffff", "#b33c0b", "#fff2a8"]],
      ["남색 밤", ["#141b2d", "#0b101c", "#e9edf6", "#a6b0c6", "#2e3955", "#1c2540", "#8fb3ff", "#0b1530", "#ffb86b", "rgba(143,179,255,.32)"]],
      ["주황 공지", ["#fffaf5", "#f0e1d2", "#26190e", "#64503d", "#ecdcc9", "#fff3e6", "#a84300", "#ffffff", "#1d4e89", "#ffe0b0"]],
      ["청록 의회", ["#f5fbfa", "#d8ebe8", "#102421", "#48605c", "#cfe3df", "#ffffff", "#0e6b66", "#ffffff", "#a33d72", "#d4f5ef"]],
      ["먹 회색", ["#1c1c1e", "#111112", "#f0f0f0", "#aeaeb2", "#3a3a3c", "#2a2a2c", "#f2c94c", "#1c1a0f", "#ff8a80", "rgba(242,201,76,.30)"]],
      ["갈색 연구", ["#fcf8f2", "#e9dfcf", "#2a1f14", "#63523e", "#e2d5c0", "#fff8ec", "#7b4a1a", "#ffffff", "#2f6b5a", "#ffe2a6"]]
    ]));
  F.push({
    id: "fm-soc-3", pack: "03", sub: "soc",
    name: "정책 브리핑", desc: "위 가장자리 머리띠와 제목 밑 보고서 괘선, □ 글머리, 위에 굵은 선을 얹은 칸. 표지에는 보고서 한 장과 직인이 놓입니다. 정책·제도·법을 차례대로 정리하는 수업에 맞습니다.",
    /* 제목 글꼴: 고딕 A1 굵은꼴의 넓은 폭으로 긴 제목이 꺾여 글 많은 장면이 넘쳤다(2026-12-02 최종 검사 오류 7, 유리 카드와 같은 원인) → 프리텐다드 */
    fonts: { display: "pretendard", body: "noto" }, titleWeight: 900, radius: 0,
    vars: S3_PALS[0].vars, palettes: S3_PALS,
    css: css([
      "@ .deco::before{content:'';position:absolute;left:0;right:0;top:0;height:16px;background:var(--accent);box-shadow:0 5px 0 var(--sheet),0 9px 0 var(--accent2)}",
      "@ .deco::after{content:'';position:absolute;left:100px;top:40px;width:100px;height:16px;background:linear-gradient(90deg,var(--accent) 0 28px,transparent 0 36px,var(--accent2) 0 64px,transparent 0 72px,var(--ink) 0)}",
      "@ .ch-tab{top:36px}",
      /* 제목 밑: 보고서 제목 괘선 */
      "@ .title::after{content:'';display:block;height:8px;margin-top:12px;background:linear-gradient(var(--accent2),var(--accent2)) 0 0/120px 8px no-repeat,linear-gradient(var(--accent),var(--accent)) 0 0/100% 3px no-repeat}",
      "@ .eyebrow::before{content:'';flex:none;width:13px;height:13px;margin:0 4px;background:var(--accent2);transform:rotate(45deg)}",
      "@ ul.pts li::before{width:18px;height:18px;box-sizing:border-box;border-radius:0;background:transparent;border:3px solid var(--accent);top:.52em;left:2px}",
      "@ .side.right ul.pts li::before{background:transparent;border-color:var(--accent2)}"
    ]).concat(
      K.skin({ surface: "rule", band: "solid" }),
      [box() + "{border-top:4px solid var(--accent);border-bottom:1px solid var(--line)}",
        corner("0")],
      scenes(S3_DOC, S3_STAMP, { sec: ".3" }))
  });

  /* ===================== 역사 1: 족자 =====================
     겉: 선 면(위아래 축만 그은 족자 꼴) · 모서리 0 · 무늬: 걸어 둔 족자와 낙관 · 틀: 양 가장자리의 족자 축
     (비단 바탕 위 족자 틀은 본문 여백을 150씩 먹고 있어 뺐고, 축은 여백 100 안쪽 가장자리로 옮겼다) */
  var ROD_SHADE_V = "linear-gradient(90deg,rgba(255,255,255,.28),rgba(255,255,255,0) 45%,rgba(0,0,0,.32))";
  var H1_ROD = "content:'';position:absolute;top:26px;bottom:26px;width:22px;border-radius:11px;background:" + ROD_SHADE_V + ",var(--ink);box-shadow:0 8px 12px -6px rgba(0,0,0,.45)";
  var H1_SCROLL = "<path d='M170 170h300v560H170z' opacity='.16'/>" + line("M170 170h300v560H170z", 6) +
    "<rect x='140' y='132' width='360' height='38' rx='19'/><rect x='128' y='730' width='384' height='46' rx='16'/>" + line("M320 132V60M250 60h140", 8) +
    line("M250 260C300 240 330 300 390 270M240 350C300 330 340 390 400 356M260 440C300 424 330 470 380 450", 12) + line("M320 500V640", 12);
  var H1_SEAL = "<path fill-rule='evenodd' d='M372 600h72v72h-72zM384 612v48h48v-48z'/><path d='M396 624h24v24h-24z'/>";
  var H1_PALS = toned(pals(0.1, [
      ["쪽빛 비단", ["#f4ecd8", "#2d3c63", "#241a12", "#5c4c3c", "#d8c9a8", "#faf4e4", "#2d3c63", "#ffffff", "#a92d27", "#f3d58a"]],
      ["자주 비단", ["#f3ead6", "#5b2340", "#2a1a14", "#5f4d3c", "#d9c8a4", "#f9f2e1", "#6b2448", "#ffffff", "#a8302a", "#f5d38a"]],
      ["비취", ["#f2eddc", "#2f5a4f", "#1f2219", "#535647", "#d4cdb2", "#f9f6ea", "#2a5e50", "#ffffff", "#ab3a2d", "#f2dd8a"]],
      ["먹빛", ["#efe6cf", "#1d1d1f", "#1d1810", "#5a4f40", "#d5c7a6", "#f7f0dd", "#3b3a36", "#ffffff", "#a62f29", "#f0d48a"]],
      ["홍매", ["#f6ece0", "#8a2f35", "#2b1712", "#61463b", "#e0cbb5", "#fbf4ea", "#8a2f35", "#ffffff", "#2f5a76", "#f6cf9a"]],
      ["먹지", ["#22201c", "#6b4a2b", "#efe4cc", "#bfae90", "#4a4236", "#2c2924", "#d9b56a", "#22201c", "#ec8576", "rgba(217,181,106,.35)"]],
      ["송화", ["#f6efd9", "#b07a22", "#2a2115", "#5f513d", "#ddcfa9", "#fbf6e6", "#7e5212", "#ffffff", "#a92d27", "#f2d57a"]],
      ["청자", ["#eef1e6", "#5e8a83", "#1d2620", "#4d584e", "#cfd8c4", "#f7f9f1", "#2e6a62", "#ffffff", "#a3382b", "#e9e09a"]],
      ["남색 먹지", ["#172031", "#3a2e22", "#e7e0cf", "#b0a78f", "#33405a", "#1e2a40", "#e2c27a", "#172031", "#f39283", "rgba(226,194,122,.32)"]],
      ["담채", ["#f7f2ea", "#9aa7b5", "#28231d", "#5c5449", "#ddd3c3", "#fbf8f2", "#475a73", "#ffffff", "#ab3a2e", "#f4dc9c"]]
    ]));
  F.push({
    id: "fm-hist-1", pack: "03", sub: "hist",
    name: "족자", desc: "양 가장자리의 족자 축과 붓 자국 제목, 위아래 축만 그은 칸. 표지에는 걸어 둔 족자와 붉은 낙관이 놓입니다. 고대·중세사와 고전 읽기에 어울립니다.",
    fonts: { display: "kopubbatang", body: "noto" }, titleWeight: 700, radius: 0,
    vars: H1_PALS[0].vars, palettes: H1_PALS,
    css: css([
      "@ .deco::before{" + H1_ROD + ";left:22px}",
      "@ .deco::after{" + H1_ROD + ";right:22px}",
      /* 제목 밑: 붓 자국 */
      "@ .title::after{content:'';display:block;width:240px;height:12px;margin-top:8px;background:var(--accent);" + mask(BRUSH, "center/100% 100% no-repeat") + "}",
      /* 머리말 앞: 낙관 */
      "@ .eyebrow::before{content:'';flex:none;width:28px;height:28px;background:var(--accent2);" + mask(SEAL) + "}",
      "@ ul.pts li::before{width:13px;height:13px;border-radius:0;transform:rotate(45deg);background:var(--accent2);top:.62em;left:6px}"
    ]).concat(
      K.skin({ surface: "outline", band: "solid" }),
      /* 위아래 축선 5 → 3px · 제목 밑 붓 자국 16 → 12px: 칸이 여럿 쌓이는 흐름 장면(과학 #22)이 축선 두께만큼 넘쳤다(2026-12-02) */
      [box() + "{border:0;border-top:3px solid var(--ink);border-bottom:3px solid var(--ink)}",
        corner("0")],
      scenes(H1_SCROLL, H1_SEAL, { sec: ".3" }))
  });

  /* ===================== 역사 2: 박물관 전시 =====================
     겉: 올린 면(금빛 가는 테두리의 설명판) · 모서리 2 · 무늬: 금빛 액자와 설명판 · 틀: 위 그림 걸이 선과 아래 굽도리 */
  var H2_FRAME = "<path d='M130 170h380v470H130z' opacity='.12'/>" + line("M130 170h380v470H130z", 18) + line("M164 204h312v402H164z", 4) +
    "<path d='M210 520l70-110 60 80 40-50 60 80z' opacity='.55'/><circle cx='400' cy='300' r='30' opacity='.55'/>" + line("M320 170V90M290 90h60", 5);
  var H2_PLATE = "<path d='M230 700h180v56H230z'/>";
  var H2_PALS = toned(pals(0.12, [
      ["적갈 전시실", ["#2a1a1c", "#1a1011", "#f3ece4", "#c9b8a8", "#5a3f3d", "#3a2729", "#d8b36a", "#2a1a1c", "#f08c6a", "rgba(216,179,106,.38)"]],
      ["짙은 청록", ["#13282a", "#0b1819", "#e9f1ef", "#a9c2bd", "#2e4a4b", "#1c3638", "#d9b56b", "#13282a", "#f29a85", "rgba(217,181,107,.36)"]],
      ["감청", ["#161d33", "#0d1220", "#ecebf3", "#b0b4c8", "#323b5c", "#212a45", "#e0c07a", "#161d33", "#ff9a8a", "rgba(224,192,122,.36)"]],
      ["흑단", ["#161616", "#0b0b0b", "#f0ede8", "#b6b0a6", "#3a3734", "#242322", "#c9a45c", "#161616", "#e98b6d", "rgba(201,164,92,.38)"]],
      ["올리브 벽", ["#252a1d", "#171a12", "#eef0e4", "#b8bda6", "#454c37", "#323828", "#e3c27a", "#252a1d", "#ffa48a", "rgba(227,194,122,.36)"]],
      ["흰 갤러리", ["#f5f3ef", "#dcd8d0", "#1c1a17", "#5a554e", "#d8d3ca", "#ffffff", "#7f6126", "#ffffff", "#a13d28", "#f3dfa6"]],
      ["회벽", ["#e9e8e4", "#cfcdc6", "#1b1b1a", "#4f4e4a", "#cfcdc6", "#f7f6f3", "#5b4a2f", "#ffffff", "#963829", "#efd9a0"]],
      ["보랏빛 벽", ["#251b2e", "#160f1c", "#f1eaf4", "#c2b3c9", "#46375a", "#33273f", "#e3bf7f", "#251b2e", "#7fd1c0", "rgba(227,191,127,.36)"]],
      ["쑥색 벽", ["#e6eadf", "#c8cfbd", "#1b2118", "#4a5343", "#c9d1bd", "#f5f7f0", "#55642b", "#ffffff", "#93382a", "#efe0a3"]],
      ["남포 회색", ["#22262b", "#15181b", "#eef0f2", "#b2b8c0", "#3e444c", "#2e333a", "#d6b675", "#22262b", "#8fc3ff", "rgba(214,182,117,.35)"]]
    ]));
  F.push({
    id: "fm-hist-2", pack: "03", sub: "hist",
    name: "박물관 전시", desc: "전시실 벽의 그림 걸이 선과 굽도리, 금빛 가는 테두리의 설명판 칸. 표지에는 금빛 액자가 걸립니다. 유물·문화재·인물을 하나씩 살펴보는 수업에 좋습니다.",
    fonts: { display: "hahmlet", body: "suit" }, titleWeight: 700, radius: 2,
    vars: H2_PALS[0].vars, palettes: H2_PALS,
    css: css([
      /* 그림 걸이 선과 굽도리 */
      "@ .deco::before{content:'';position:absolute;left:0;right:0;top:22px;height:3px;background:var(--accent)}",
      "@ .deco::after{content:'';position:absolute;left:0;right:0;bottom:0;height:14px;background:var(--card);border-top:3px solid var(--accent)}",
      "@ .ch-tab{top:36px}",
      /* 제목 밑: 가는 금선 */
      "@ .title::after{content:'';display:block;width:72px;height:3px;margin-top:16px;background:var(--accent)}",
      "@ .eyebrow{letter-spacing:.22em;font-weight:600;color:var(--muted)}@ .eyebrow .src{letter-spacing:0}",
      "@ ul.pts li::before{width:24px;height:2px;border-radius:0;background:var(--accent);top:.76em;left:0}"
    ]).concat(
      K.skin({ surface: "raised", band: "solid" }),
      [box() + "{border:1px solid var(--accent)}",
        corner("2px")],
      scenes(H2_FRAME, H2_PLATE, { sec: ".4" }))
  });

  /* ===================== 역사 3: 단청 =====================
     겉: 선 면(색동 머리를 얹은 칸) · 모서리 0 · 무늬: 연꽃 바퀴 · 틀: 위 단청 띠와 아래 색동 줄 */
  var DC_BAND = "radial-gradient(circle at 50% 100%,var(--mark) 0 7px,var(--accent2) 7.5px 13px,var(--card) 13.5px 16px,transparent 16.5px) 0 0/64px 34px repeat-x," +
    "linear-gradient(var(--ink) 0 4px,var(--mark) 0 7px,var(--accent2) 0 12px,var(--card) 0 14px,var(--accent) 0)";
  var DC_WHEEL = "radial-gradient(circle,var(--mark) 0 22%,var(--accent) 23% 38%,transparent 39%),repeating-conic-gradient(var(--accent2) 0 22.5deg,var(--card) 0 45deg)";
  var H3_WHEEL = (function () {
    var petals = "", a;
    for (a = 0; a < 360; a += 45) petals += "<ellipse cx='320' cy='250' rx='52' ry='100' transform='rotate(" + a + " 320 430)'" + (a % 90 ? " opacity='.55'" : "") + "/>";
    return holed(petals + "<circle cx='320' cy='430' r='96'/>", "<circle cx='320' cy='430' r='70'/>") +
      "<circle cx='320' cy='430' r='300' fill='none' stroke='#000' stroke-width='10'/><circle cx='320' cy='430' r='322' fill='none' stroke='#000' stroke-width='3'/>";
  })();
  var H3_CORE = "<circle cx='320' cy='430' r='52'/>";
  var H3_PALS = toned(pals(0.1, [
      ["뇌록", ["#f6f0e4", "#24443a", "#1d2420", "#575c54", "#d9cfbd", "#fffaf0", "#1f6f5c", "#ffffff", "#b02f27", "#f2c84b"]],
      ["주홍", ["#f8efe6", "#6e1d18", "#231a16", "#5f534a", "#e5d3c2", "#fffaf3", "#a32a1f", "#ffffff", "#1d5f74", "#f3c64a"]],
      ["청색", ["#f3f1ea", "#1d3557", "#18202c", "#515864", "#d7d2c4", "#fdfbf5", "#1d4e89", "#ffffff", "#b02f27", "#f2c84b"]],
      ["궁궐 밤", ["#1a2320", "#0f1513", "#efe9dc", "#b8b3a4", "#36433e", "#23302b", "#5fc4a3", "#0d1f19", "#ff8a6e", "rgba(242,200,75,.38)"], { wall: "#0f1513", "wall-ink": "#efe9dc" }],
      ["연지", ["#f8eef0", "#6a2440", "#26161c", "#614a53", "#e6d0d6", "#fff8f9", "#8e2a52", "#ffffff", "#1f6f5c", "#f4c95d"]],
      ["하늘", ["#eff5f6", "#2a6f86", "#14242a", "#4a5c62", "#cfdfe3", "#fbfdfd", "#1d657c", "#ffffff", "#b02f27", "#f6cf57"]],
      ["황토", ["#f5ead2", "#7a4a1a", "#2a1d10", "#5f4d37", "#e0cba3", "#fcf5e4", "#764710", "#ffffff", "#1f6f5c", "#f2c84b"]],
      ["먹 단청", ["#191919", "#0d0d0d", "#f1ede4", "#b4aea2", "#3b3936", "#262523", "#ee6b58", "#1a0d0a", "#4fc3a1", "rgba(242,200,75,.36)"], { wall: "#0d0d0d", "wall-ink": "#f1ede4" }],
      ["녹청", ["#eef3ee", "#2f4f45", "#16231d", "#4a5850", "#cfdcd2", "#fafcf9", "#2b6b4f", "#ffffff", "#a13e29", "#ecd25a"]],
      ["자색", ["#f4f0f6", "#3c2a5c", "#1f1a26", "#585064", "#dcd3e4", "#fcfaff", "#5a3a8a", "#ffffff", "#ad2f27", "#f2c84b"]]
    ]));
  F.push({
    id: "fm-hist-3", pack: "03", sub: "hist",
    name: "단청", desc: "위 가장자리 단청 띠와 아래 색동 줄, 머리말 앞 연꽃 바퀴와 제목 밑 색동 줄, 색동 머리를 얹은 칸. 표지에는 큰 연꽃 바퀴가 놓입니다. 궁궐·사찰·조선 문화처럼 우리 전통을 다룰 때 어울립니다.",
    fonts: { display: "kopubbatang", body: "pretendard" }, titleWeight: 700, radius: 0,
    vars: H3_PALS[0].vars, palettes: H3_PALS,
    css: css([
      "@ .deco::before{content:'';position:absolute;left:0;right:0;top:0;height:40px;background:" + DC_BAND + ";" + mask(SCALLOP, "0 0/64px 40px repeat-x") + "}",
      "@ .deco::after{content:'';position:absolute;left:0;right:0;bottom:0;height:14px;background:linear-gradient(var(--accent) 0 5px,var(--card) 0 6px,var(--accent2) 0 10px,var(--mark) 0 12px,var(--ink) 0)}",
      "@ .ch-tab{top:44px}",
      /* 머리말 앞: 연꽃 바퀴 무늬 (제목 앞에 두면 제목 폭을 먹어 두 줄로 꺾인다) */
      "@ .eyebrow::before{content:'';flex:none;width:30px;height:30px;box-sizing:border-box;border-radius:50%;border:3px solid var(--accent);background:" + DC_WHEEL + "}",
      /* 제목 밑: 색동 줄 */
      "@ .title::after{content:'';display:block;width:120px;height:12px;margin-top:14px;background:linear-gradient(var(--accent2) 0 4px,var(--mark) 0 8px,var(--accent) 0)}",
      "@ ul.pts li::before{width:16px;height:16px;border-radius:50%;background:radial-gradient(circle,var(--mark) 0 30%,var(--accent2) 31%);top:.55em}"
    ]).concat(
      K.skin({ surface: "outline", band: "solid" }),
      [box() + "{border:2px solid var(--ink);border-top:6px solid var(--accent2)}",
        corner("0")],
      scenes(H3_WHEEL, H3_CORE, { sec: ".34" }))
  });

  /* ===================== 기술·가정 1: 청사진 =====================
     겉: 선 면(도면 선 색의 가는 테두리) · 모서리 0 · 무늬: 치수선이 붙은 기계 도면 · 틀: 가운데 표시가 있는 도면 테두리 */
  var BP_LINE = "linear-gradient(var(--accent),var(--accent))";
  var BP_INK = "linear-gradient(var(--ink),var(--ink))";
  var BP_SLASH = "linear-gradient(45deg,transparent 42%,var(--accent) 42% 58%,transparent 58%)";
  var T1_DRAW = "<g fill='none' stroke='#000'><circle cx='320' cy='400' r='170' stroke-width='8'/><circle cx='320' cy='400' r='110' stroke-width='4' stroke-dasharray='18 12'/><circle cx='320' cy='400' r='44' stroke-width='8'/>" +
    "<path d='M90 400H550M320 170V630' stroke-width='3' stroke-dasharray='30 8 6 8'/><path d='M150 690H490M150 660V720M490 660V720' stroke-width='4'/><path d='M150 690l22-10v20zM490 690l-22-10v20z' fill='#000' stroke='none'/></g>" +
    "<path d='M260 740h120v14H260z' opacity='.6'/>";
  var T1_MARK = "<circle cx='440' cy='280' r='16'/><circle cx='200' cy='520' r='16'/><circle cx='440' cy='520' r='16'/><circle cx='200' cy='280' r='16'/>";
  var T1_PALS = toned(pals(0.12, [
      ["청사진", ["#123a6b", "#0c2a52", "#eaf2ff", "#a9c2e6", "#3d6699", "#164479", "#8fd3ff", "#06213f", "#ffd166", "rgba(255,209,102,.32)"]],
      ["흰 도면", ["#f7f9fc", "#dfe6ef", "#0f2340", "#485b76", "#c9d6e6", "#ffffff", "#1554a8", "#ffffff", "#b83d0b", "#ffe08a"]],
      ["청록 도면", ["#0f3b3a", "#092827", "#e6f7f4", "#a5cfc8", "#2f6a66", "#134846", "#7ff0d9", "#06231f", "#ffc46b", "rgba(255,196,107,.32)"]],
      ["보라 도면", ["#2a1f4a", "#1a1333", "#efeaff", "#bdb2e0", "#4f4380", "#33285a", "#c4b5ff", "#1a1333", "#7ef0c9", "rgba(196,181,255,.32)"]],
      ["연필 스케치", ["#f2f2ef", "#d9d9d3", "#1d1f22", "#53565c", "#cfd0ca", "#fafaf8", "#2f3a4a", "#ffffff", "#b33c0b", "#ffe58a"]],
      ["밤 도면", ["#121417", "#0a0b0d", "#e9edf2", "#a3acb8", "#2e343c", "#1b1f24", "#ffcf5a", "#1a1405", "#73c7ff", "rgba(255,207,90,.30)"]],
      ["청색 인화", ["#f3efe2", "#ddd5bf", "#1d2a55", "#4b5378", "#d3ccb5", "#fbf8ee", "#2b3f9c", "#ffffff", "#a83727", "#f6dc8a"]],
      ["적사진", ["#4a1c1c", "#331212", "#fbecea", "#e2b9b4", "#7a3c3a", "#5a2524", "#ffd0a8", "#3a1414", "#9fe0ff", "rgba(255,208,168,.30)"]],
      ["녹색 화면", ["#0e1a12", "#08100b", "#e3f6e8", "#9cc4a8", "#24432f", "#15271b", "#59e38a", "#04160a", "#ffd166", "rgba(89,227,138,.28)"]],
      ["하늘 모눈", ["#eef6fd", "#d3e6f6", "#0e2a44", "#43607b", "#c2d9ee", "#ffffff", "#0b5fae", "#ffffff", "#b5362a", "#fff0a0"]]
    ]));
  F.push({
    id: "fm-tech-1", pack: "03", sub: "tech",
    name: "청사진", desc: "옅은 모눈이 깔린 설계 도면과 도면 테두리, 제목 아래 치수선, 도면 선으로 그은 각진 칸. 표지에는 치수선이 붙은 기계 도면이 놓입니다. 설계·제작·발명과 기술 시스템 수업에 맞습니다.",
    fonts: { display: "plex", body: "suit" }, titleWeight: 700, radius: 0,
    vars: T1_PALS[0].vars, palettes: T1_PALS,
    css: css([
      /* 모눈: 본문 칸을 지나므로 옅게 */
      "@ .deco::before{content:'';position:absolute;inset:0;opacity:.45;background:linear-gradient(var(--line) 2px,transparent 2px) -1px -1px/200px 200px,linear-gradient(90deg,var(--line) 2px,transparent 2px) -1px -1px/200px 200px," +
        "linear-gradient(var(--line) 1px,transparent 1px) 0 0/40px 40px,linear-gradient(90deg,var(--line) 1px,transparent 1px) 0 0/40px 40px}",
      /* 도면 테두리와 가운데 표시 */
      "@ .deco::after{content:'';position:absolute;inset:26px;border:2px solid var(--ink);opacity:.85;background:" + BP_INK + " 50% 0/2px 16px no-repeat," +
        BP_INK + " 50% 100%/2px 16px no-repeat," + BP_INK + " 0 50%/16px 2px no-repeat," + BP_INK + " 100% 50%/16px 2px no-repeat}",
      "@ .ch-tab{top:40px}",
      /* 제목 밑: 치수선 */
      "@ .title::after{content:'';display:block;width:360px;height:20px;margin-top:8px;background:" + BP_LINE + " 0 50%/100% 2px no-repeat," + BP_LINE + " 0 0/2px 100% no-repeat," + BP_LINE + " 100% 0/2px 100% no-repeat," +
        BP_SLASH + " 0 50%/18px 18px no-repeat," + BP_SLASH + " 100% 50%/18px 18px no-repeat}",
      "@ .eyebrow{font-family:var(--f-display);letter-spacing:.08em}",
      "@ .eyebrow::before{content:'';flex:none;width:26px;height:26px;box-sizing:border-box;border-radius:50%;border:2px solid var(--accent);background:" + BP_LINE + " center/100% 2px no-repeat," + BP_LINE + " center/2px 100% no-repeat}",
      "@ ul.pts li::before{width:16px;height:16px;box-sizing:border-box;border-radius:0;background:transparent;border:3px solid var(--accent);transform:rotate(45deg);top:.56em;left:3px}"
    ]).concat(
      K.skin({ surface: "outline", band: "solid" }),
      [box() + "{border:2px solid var(--accent)}",
        "@ .slide .side.right{border-color:var(--accent2)}@ .opt,@ .ord{border-color:var(--accent)}",
        corner("0")],
      scenes(T1_DRAW, T1_MARK, { sec: ".45" }))
  });

  /* ===================== 기술·가정 2: 레시피 카드 =====================
     겉: 올린 면(둥근 색인 카드) · 모서리 12 · 무늬: 접시와 수저 · 바탕: 옅은 체크무늬 식탁보
     (식탁보 위에 놓인 큰 색인 카드는 본문 여백을 먹고 있어 뺐다. 제목 글꼴은 가는 손글씨에서 주아로) */
  var T2_PLATE = "<circle cx='320' cy='420' r='170' opacity='.16'/><circle cx='320' cy='420' r='170' fill='none' stroke='#000' stroke-width='12'/><circle cx='320' cy='420' r='112' fill='none' stroke='#000' stroke-width='5'/>" +
    line("M92 250V380M70 250v70a22 22 0 0 0 44 0v-70M92 380V600", 10) + line("M548 380V600", 10) + "<ellipse cx='548' cy='310' rx='30' ry='62'/>";
  var T2_FOOD = "<circle cx='290' cy='400' r='40'/><circle cx='362' cy='446' r='28'/><path d='M150 690h340v24H150z'/>";
  var T2_PALS = toned(pals(0.16, [
      ["토마토", ["#fffdf7", "#fbe8e3", "#2b211c", "#665649", "#e9ddd0", "#ffffff", "#c0392b", "#ffffff", "#2e7d4f", "#ffd7a0"]],
      ["바질", ["#fffef8", "#e7f1e2", "#1f2a1c", "#535f4d", "#dfe6d5", "#ffffff", "#2f7d3a", "#ffffff", "#b0441e", "#ffe39a"]],
      ["블루베리", ["#fbfcff", "#e3e8f7", "#1c2135", "#505876", "#dde2f0", "#ffffff", "#3949ab", "#ffffff", "#a83279", "#ffd9ec"]],
      ["레몬", ["#fffef5", "#fbf3c9", "#2a2512", "#5f5739", "#eee6c0", "#ffffff", "#8a5700", "#ffffff", "#1f6f8b", "#ffe680"]],
      ["초콜릿", ["#2b201b", "#1b1310", "#f5ece4", "#c9b6a8", "#4a3a32", "#352823", "#f0a36b", "#2b170c", "#8fd1b0", "rgba(240,163,107,.33)"]],
      ["복숭아", ["#fffaf6", "#fde3d6", "#2d1f18", "#685145", "#f0ddd2", "#ffffff", "#b94b27", "#ffffff", "#2b6f8a", "#ffd3b8"]],
      ["가지", ["#fdfaff", "#ece3f3", "#241a2c", "#5a4d64", "#e5dcec", "#ffffff", "#6a2c91", "#ffffff", "#2e7d4f", "#f3d6ff"]],
      ["민트 차", ["#f9fffd", "#dcf3ec", "#14302a", "#48615a", "#d5e9e2", "#ffffff", "#0f766e", "#ffffff", "#ac431d", "#c8f5e4"]],
      ["밤 부엌", ["#1e2326", "#121517", "#eef1f2", "#a9b3b8", "#394147", "#272d31", "#ff8f70", "#2a0f08", "#7cc6ff", "rgba(255,143,112,.32)"]],
      ["호박", ["#fffbf3", "#fbe7c8", "#2b1e10", "#66523a", "#efdcc0", "#ffffff", "#a84f00", "#ffffff", "#3d6b2f", "#ffd98a"]]
    ]));
  F.push({
    id: "fm-tech-2", pack: "03", sub: "tech",
    name: "레시피 카드", desc: "옅은 체크무늬 식탁보 바탕에 둥근 색인 카드, 형광펜 그은 제목과 체크 상자 글머리. 표지에는 접시와 수저가 놓입니다. 조리·식생활·생활 실습 수업에 어울립니다.",
    fonts: { display: "jua", body: "pretendard" }, titleWeight: 400, radius: 12,
    vars: T2_PALS[0].vars, palettes: T2_PALS,
    css: css([
      /* 체크무늬 식탁보: 본문 칸을 지나므로 옅게 */
      "@ .deco::before{content:'';position:absolute;inset:0;opacity:.3;background-image:repeating-linear-gradient(90deg,var(--accent-soft) 0 44px,transparent 44px 88px),repeating-linear-gradient(var(--accent-soft) 0 44px,transparent 44px 88px)}",
      /* 제목 밑: 형광펜으로 그은 줄 */
      "@ .title::after{content:'';display:block;width:260px;height:12px;margin-top:10px;border-radius:6px;background:var(--mark)}",
      "@ .eyebrow::before{content:'';flex:none;width:30px;height:30px;border-radius:50%;background:radial-gradient(circle,var(--sheet) 0 6px,var(--accent) 7px)}",
      "@ ul.pts li::before{width:20px;height:20px;box-sizing:border-box;border-radius:5px;background:var(--sheet);border:3px solid var(--accent);top:.46em;left:1px}"
    ]).concat(
      K.skin({ surface: "raised", band: "solid" }),
      [box() + "{border:2px solid var(--line)}"],
      scenes(T2_PLATE, T2_FOOD, { sec: ".4" }))
  });

  /* ===================== 기술·가정 3: 공구함 =====================
     겉: 눌린 그림자(굵은 테두리의 부품 칸) · 모서리 4 · 무늬: 톱니바퀴와 스패너 · 틀: 아래 가장자리 경고 띠 · 바탕: 옅은 타공판 */
  var TB_HAZARD = "repeating-linear-gradient(-45deg,var(--accent) 0 24px,var(--ink) 24px 48px)";
  var T3_GEAR = holed("<circle cx='300' cy='380' r='168' fill='none' stroke='#000' stroke-width='56' stroke-dasharray='66 66'/><circle cx='300' cy='380' r='150'/>", "<circle cx='300' cy='380' r='58'/>");
  var T3_WRENCH = holed(line("M250 800L500 550", 44) + "<circle cx='520' cy='530' r='62'/><circle cx='236' cy='814' r='40'/>", "<path d='M520 530l70-70v90z'/><circle cx='236' cy='814' r='14'/>");
  var T3_PALS = toned(pals(0.14, [
      ["주황 공구", ["#d9c3a0", "#b89c74", "#1f1a14", "#463b2e", "#a78b62", "#f3ece0", "#e0661b", "#1f1a14", "#164a73", "#ffd23f"], { "accent-text": "#84380a" }],
      ["강철", ["#2b2f33", "#1d2023", "#eef1f3", "#b0b8bf", "#4a5157", "#3a4046", "#ffb020", "#1d1606", "#6cc4ff", "rgba(255,176,32,.33)"]],
      ["파란 공구", ["#cfd8e3", "#aebccc", "#142131", "#3d4b5d", "#9fb0c4", "#f4f7fa", "#1f5fbf", "#ffffff", "#953709", "#ffd23f"], { "accent-text": "#174a96" }],
      ["초록 작업대", ["#c8d4c0", "#a9b89f", "#17221a", "#3c4a3e", "#9fb093", "#f3f6ef", "#2f7d32", "#ffffff", "#833a09", "#ffe066"], { "accent-text": "#1f5a22" }],
      ["빨강 공구함", ["#e7dfd6", "#c9bcae", "#221814", "#53453e", "#c4b5a6", "#fbf8f4", "#c62828", "#ffffff", "#1f4f7a", "#ffd54a"], { "accent-text": "#9e1d1d" }],
      ["검정 작업장", ["#1a1a1a", "#0f0f0f", "#f2f2f2", "#b5b5b5", "#3d3d3d", "#2a2a2a", "#ffd400", "#1a1600", "#ff7a59", "rgba(255,212,0,.30)"]],
      ["형광 노랑", ["#e9e4d4", "#d2cbb4", "#1c1a14", "#4b4636", "#cdc5aa", "#fbf9f2", "#f2c200", "#1c1a14", "#b3261e", "#ffb38a"], { "accent-text": "#6b5200" }],
      ["보라 공구", ["#d9d3e3", "#bdb3cc", "#1d1828", "#484056", "#b1a6c4", "#f6f3fa", "#6a3fb5", "#ffffff", "#7e4400", "#ffd23f"]],
      ["군청 작업복", ["#1b2433", "#101722", "#eef2f8", "#a8b4c6", "#36435a", "#253247", "#ff8a3d", "#1f0d02", "#7fd4a0", "rgba(255,138,61,.30)"]],
      ["자작나무", ["#ece2cf", "#d4c3a5", "#231c12", "#574a38", "#cdbb98", "#fbf7ef", "#2a7a6f", "#ffffff", "#9d421d", "#ffd86b"], { "accent-text": "#1f5f56" }]
    ]));
  F.push({
    id: "fm-tech-3", pack: "03", sub: "tech",
    name: "공구함", desc: "옅은 타공판 바탕과 아래 가장자리의 경고 띠, 굵은 테두리의 부품 칸. 표지에는 톱니바퀴와 스패너가 놓입니다. 공구·안전·목공처럼 손으로 만드는 수업에 맞습니다.",
    fonts: { display: "gasoekone", body: "noto" }, titleWeight: 400, radius: 4,
    vars: T3_PALS[0].vars, palettes: T3_PALS,
    css: css([
      /* 타공판: 본문 칸을 지나므로 옅게 */
      "@ .deco::before{content:'';position:absolute;inset:0;background:radial-gradient(circle,rgba(0,0,0,.09) 0 4px,rgba(255,255,255,.07) 4.5px 5.5px,transparent 6px) 22px 22px/44px 44px}",
      "@ .deco::after{content:'';position:absolute;left:0;right:0;bottom:0;height:14px;background:" + TB_HAZARD + "}",
      /* 제목 밑: 경고 띠 한 토막 */
      "@ .title::after{content:'';display:block;width:160px;height:12px;margin-top:12px;border-radius:2px;background:repeating-linear-gradient(-45deg,var(--accent) 0 12px,var(--ink) 12px 24px)}",
      "@ .eyebrow .eb{background:var(--accent);color:var(--accent-ink);padding:2px 14px;border-radius:4px}",
      "@ ul.pts li::before{width:18px;height:18px;border-radius:2px;background:var(--accent);box-shadow:inset 0 0 0 4px var(--ink);top:.5em;left:2px}"
    ]).concat(
      K.skin({ surface: "pop", band: "solid" }),
      ["@ .opt,@ .ord{border:3px solid var(--ink);box-shadow:0 4px 0 var(--ink)}",
        corner("4px")],
      scenes(T3_GEAR, T3_WRENCH, { sec: ".4" }))
  });
})(typeof window !== "undefined" ? window : globalThis);

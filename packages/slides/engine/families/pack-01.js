/* 디자인 묶음 01: 국어 · 영어 · 도덕 (각 3개, 모두 9개 디자인 × 색 10가지)
   템플릿은 색 · 글꼴 · 모서리 · 상자 겉 한 가지 · 무늬 한 가지만 정한다. 상자 · 띠 · 표지의 겉은 공통 도우미(DeckKit, kit.js)가 만든다.
   배치 · 여백 · 글자 크기는 엔진이 정한 그대로 둔다(참고/시안-템플릿/갈래-지시서.md) */
(function (g) {
  "use strict";
  var F = g.DeckFamilies || (g.DeckFamilies = []);
  var K = g.DeckKit;

  /* ---------- 색 도우미: 장면 색 몇 가지만 정하면 나머지 변수를 계산한다 ---------- */
  function rgb(h) { h = h.replace("#", ""); return [0, 2, 4].map(function (i) { return parseInt(h.substr(i, 2), 16); }); }
  function hex(c) { return "#" + c.map(function (v) { return ("0" + Math.round(v).toString(16)).slice(-2); }).join(""); }
  function mix(a, b, t) { var A = rgb(a), B = rgb(b); return hex([0, 1, 2].map(function (i) { return A[i] + (B[i] - A[i]) * t; })); }
  function lum(h) {
    var c = rgb(h).map(function (v) { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); });
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
  }
  function ratio(a, b) { var x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); }
  function rgba(h, a) { var c = rgb(h); return "rgba(" + c[0] + "," + c[1] + "," + c[2] + "," + a + ")"; }

  /* 바탕들 위에서 4.6 이상이 되도록 색을 글자 쪽으로 조금씩 옮긴다 (밝은 바탕은 어둡게, 어두운 바탕은 밝게) */
  function fit(color, bgs, dark, ink) {
    var c = color, n = 0;
    while (n++ < 40 && bgs.some(function (b) { return ratio(c, b) < 4.6; })) c = mix(c, dark ? "#ffffff" : ink, 0.06);
    return c;
  }

  /* pal(이름, 바탕, 글자, 강조색, 보조색, 형광펜 [, {tint: 카드에 강조색을 섞는 정도}]) */
  function pal(name, sheet, ink, accent, accent2, mark, o) {
    o = o || {};
    var dark = lum(sheet) < 0.2;
    var card = dark ? mix(sheet, "#ffffff", 0.07) : mix(sheet, ink, 0.05);
    if (o.tint) card = mix(card, accent, o.tint);
    var bgs = [sheet, card];
    accent = fit(accent, bgs, dark, ink);
    accent2 = fit(accent2, bgs, dark, ink);
    var muted = fit(mix(ink, sheet, 0.3), bgs, dark, ink);
    var darkInk = dark ? mix(sheet, "#000000", 0.3) : mix(ink, "#000000", 0.4);
    return { name: name, vars: {
      bg: mix(sheet, dark ? "#000000" : ink, dark ? 0.4 : 0.12), sheet: sheet, ink: ink,
      muted: muted, line: mix(sheet, dark ? "#ffffff" : ink, dark ? 0.2 : 0.16), card: card,
      accent: accent, "accent-ink": ratio("#ffffff", accent) >= ratio(darkInk, accent) ? "#ffffff" : darkInk,
      "accent-soft": rgba(accent, dark ? 0.2 : 0.1), accent2: accent2, mark: dark ? rgba(mark, 0.38) : mark
    } };
  }
  function sels(list, post) { return list.map(function (x) { return "@ " + x + (post || ""); }).join(","); }

  /* ---------- 새 디자인 방향의 공통 도우미 ---------- */
  /* 색 10가지에 새 색 체계를 씌운다(바탕에 강조색 5%, 카드는 바탕보다 밝게, 면 위 강조 글자색 pop) */
  function toned(list, o) { return list.map(function (p) { return { name: p.name, vars: K.tone(p.vars, o) }; }); }
  /* 상자 열두 가지 전부를 고른 선택자(상자를 더 꾸밀 때는 늘 이 목록 전부에) */
  function box(post) { return sels(K.BOX, post); }
  /* 각진 디자인: 상자와 상자 밖의 작은 것(띠 · 보기 · 번호 꼬리표 · 띠 딱지 · 태그 · 표지 꼬리표)을 같은 모서리 값으로(radius: 0 은 엔진이 기본값으로 읽으므로 여기서 직접 준다) */
  function corner(r) {
    return box() + "{border-radius:" + r + "}@ .key:not(.key-line){border-radius:" + r + "}@ .opt,@ .ord{border-radius:" + r + "}@ .cards .card::before{border-radius:" + r + "}@ .key-chip{border-radius:" + r + "}@ .tags li{border-radius:" + r + "}@ .t-cover .kicker,@ .t-section .sec-label{border-radius:" + r + "}";
  }
  /* 자료 읽기의 자료 카드: 도우미가 카드 바탕을 템플릿 색으로 바꾸므로 글자색도 템플릿 색으로(엔진 기본은 밝은 종이 위 검은 글자 고정이라 어두운 색에서 안 보인다) */
  var DOC_INK = "@ .doc-card{color:var(--ink)}@ .doc-from{color:var(--muted)}";
  /* 한 색 그림(가림막)을 그리는 조각: 선 · 구멍 뚫기 */
  function line(d, w) { return "<path d='" + d + "' fill='none' stroke='#000' stroke-width='" + w + "' stroke-linecap='round' stroke-linejoin='round'/>"; }
  function holed(body, holes) {
    return "<defs><mask id='h'><rect width='640' height='900' fill='#fff'/><g fill='#000'>" + holes + "</g></mask></defs><g mask='url(#h)'>" + body + "</g>";
  }
  /* 표지 · 장 표지 · 마무리: 무늬 한 가지를 오른쪽 무늬 칸(640 × 900)에. a = 주 그림(강조색), b = 곁들인 조각(보조색, 없어도 됨)
     o.a: 표지 · 마무리에서 주 그림의 진하기, o.sec: 장 표지(색 면 위)에서 주 그림의 진하기 */
  function scenes(a, b, o) {
    o = o || {};
    function m(color, art, op) { return art ? "background:" + color + ";" + (op ? "opacity:" + op + ";" : "") + K.mask(art) : null; }
    return [DOC_INK].concat(
      K.cover(), K.panel("cover", m("var(--accent)", a, o.a), m("var(--accent2)", b)),
      K.section(), K.panel("section", m("var(--cover-ink,var(--accent-ink))", a, o.sec || ".26"), m("var(--cover-pop,var(--pop))", b)),
      K.finale(), K.panel("finale", m("var(--accent)", a, o.a), m("var(--accent2)", b)));
  }

  /* ================= 국어 1: 원고지 =================
     겉: 선 면(각진 칸 + 옆으로 떨어진 옅은 면) · 모서리 0 · 무늬: 원고지 칸과 붉은 칸 · 틀: 가장자리 겹테두리 */
  var K1_GRID = (function () {
    var d = "", x, y;
    for (y = 150; y <= 690; y += 90) d += "M90 " + y + "H550";
    for (x = 90; x <= 550; x += 92) d += "M" + x + " 150V690";
    return "<path d='" + d + "' fill='none' stroke='#000' stroke-width='5'/><path d='M90 114H550M90 726H550' fill='none' stroke='#000' stroke-width='10'/>";
  })();
  var K1_FILL = "<path d='M458 600h92v90h-92zM90 150h92v90h-92zM182 150h92v90h-92z'/>";
  var K1_PALS = toned([
      pal("팥빛", "#fbf6ea", "#2a2118", "#9c3d2a", "#2f5d8a", "#ffe08a"),
      pal("쪽빛", "#f6f8fb", "#1a2433", "#1f4f9a", "#b5452c", "#ffe39a"),
      pal("솔빛", "#f6f9f3", "#1d2a1f", "#2e6b3f", "#b4532a", "#e3f0a0"),
      pal("먹색", "#f4f3f0", "#1c1c1c", "#3a3a3a", "#c0392b", "#ffd966"),
      pal("자두", "#fbf4f6", "#2a1820", "#8a2e55", "#2f6b5e", "#ffd6e2"),
      pal("감빛", "#fff7ec", "#2c1d10", "#a65000", "#2b5d7c", "#ffd9a0"),
      pal("청자", "#f3f8f7", "#12302f", "#1d6b66", "#a8442d", "#cdeee7"),
      pal("보랏빛", "#f7f5fb", "#231d33", "#5a3f9b", "#b4402e", "#e2d8ff"),
      pal("달빛", "#1c2230", "#eef0f5", "#ffd37a", "#ff8f7a", "#ffd37a"),
      pal("벚꽃", "#fff5f5", "#35202a", "#b0345a", "#2d6a8f", "#ffd0dc")
  ]);
  F.push({
    id: "fm-kor-1", pack: "01", sub: "kor", name: "원고지",
    desc: "옅은 원고지 칸 바탕에 각진 칸과 겹테두리. 표지에는 원고지 칸 무늬가 놓입니다. 글쓰기·맞춤법·문학 감상 수업에 맞습니다.",
    fonts: { display: "kopubbatang", body: "noto" }, titleWeight: 700, radius: 0,
    vars: K1_PALS[0].vars, palettes: K1_PALS,
    css: [
      "@ .deco::before{content:'';position:absolute;inset:0;opacity:.1;background:linear-gradient(color-mix(in srgb,var(--accent) 40%,transparent) 1px,transparent 1px) 0 25px/50px 50px,linear-gradient(90deg,color-mix(in srgb,var(--accent) 40%,transparent) 1px,transparent 1px) 25px 0/50px 50px,linear-gradient(var(--accent) 2px,transparent 2px) 0 0/50px 50px,linear-gradient(90deg,var(--accent) 2px,transparent 2px) 0 0/50px 50px}",
      "@ .deco::after{content:'';position:absolute;inset:26px;border:3px solid var(--accent);outline:1px solid var(--accent);outline-offset:6px;opacity:.5}",
      "@ .ch-tab{top:42px}",
      "@ .eyebrow .eb{border:2px solid var(--accent);background:var(--sheet);padding:0 14px;letter-spacing:.06em}",
      "@ .title::after{content:'';display:block;height:9px;margin-top:14px;border-top:4px solid var(--accent);border-bottom:1px solid var(--accent)}",
      "@ ul.pts li::before{width:22px;height:22px;border-radius:0;background:var(--sheet);border:3px solid var(--accent);top:.5em;left:2px}"
    ].concat(
      K.skin({ surface: "outline", band: "solid" }),
      [box() + "{border:2px solid var(--accent);box-shadow:8px 8px 0 var(--accent-soft)}",
        "@ .slide .side.right{border-color:var(--accent2)}@ .opt,@ .ord{border-color:var(--accent)}",
        corner("0")],
      scenes(K1_GRID, K1_FILL, { a: ".5" }))
  });

  /* ================= 국어 2: 책 펼침 =================
     겉: 올린 면(겹쳐 쌓은 종이) · 모서리 4 · 무늬: 펼친 책과 책갈피 · 틀: 양 가장자리 책배 줄 */
  var K2_PAGE = "M320 300C250 250 150 240 70 262V640C150 618 250 628 320 678C390 628 490 618 570 640V262C490 240 390 250 320 300Z";
  var K2_BOOK = "<path d='" + K2_PAGE + "' opacity='.2'/>" + line(K2_PAGE + "M320 300V678", 10) +
    line("M120 340C180 328 240 336 280 356M120 410C180 398 240 406 280 426M120 480C180 468 240 476 280 496M360 356C400 336 460 328 520 340M360 426C400 406 460 398 520 410M360 496C400 476 460 468 520 480", 6);
  var K2_RIBBON = "<path d='M430 150h56v270l-28-34-28 34z'/>";
  var K2_PALS = toned([
      pal("고서 갈색", "#f9f2e3", "#2b2118", "#7a3b1d", "#1f5a6b", "#ffe19b"),
      pal("남색 양장", "#f5f6f9", "#162036", "#1f3a7a", "#b5532a", "#ffe7a3"),
      pal("녹색 양장", "#f3f7f2", "#14281c", "#1f5c3a", "#a44a2a", "#e6f0a5"),
      pal("자주 양장", "#faf3f6", "#2b1620", "#7b1f4c", "#1e6a63", "#ffd5e4"),
      pal("청회", "#f2f5f7", "#1b2830", "#2f5a73", "#b0472a", "#d8ecf5"),
      pal("황토", "#fbf4e6", "#2d2112", "#8a5a00", "#3d5a80", "#ffe08c"),
      pal("포도", "#f6f3fa", "#20183a", "#4b3a92", "#b04a37", "#e5dcff"),
      pal("비취", "#f1f8f6", "#10302c", "#14706a", "#a5472f", "#c8f0e8"),
      pal("밤 책", "#1e2430", "#f1ece0", "#e6b85c", "#7fc4c0", "#e6b85c"),
      pal("홍옥", "#fbf4f2", "#2c1816", "#a02b2b", "#2b5d7a", "#ffd2c6")
  ]);
  F.push({
    id: "fm-kor-2", pack: "01", sub: "kor", name: "책 펼침",
    desc: "가운데가 살짝 접힌 책 지면에 겹쳐 쌓은 종이 카드. 표지에는 펼친 책과 책갈피가 놓입니다. 독서·단원 읽기 수업에 맞습니다.",
    fonts: { display: "hahmlet", body: "gowunbatang" }, titleWeight: 700, radius: 4,
    vars: K2_PALS[0].vars, palettes: K2_PALS,
    css: [
      /* 가운데 접힌 자리: 본문 칸을 지나므로 아주 옅게(진하기 0.1 이하) */
      "@ .deco::before{content:'';position:absolute;inset:0;background:linear-gradient(90deg,transparent calc(50% - 70px),rgba(0,0,0,.035) calc(50% - 20px),rgba(0,0,0,.09) calc(50% - 1px),rgba(255,255,255,.1) calc(50% + 2px),rgba(0,0,0,.03) calc(50% + 22px),transparent calc(50% + 70px))}",
      "@ .deco::after{content:'';position:absolute;inset:0;background:repeating-linear-gradient(90deg,rgba(0,0,0,.16) 0 1px,transparent 1px 4px) 0 0/24px 100% no-repeat,repeating-linear-gradient(90deg,rgba(0,0,0,.16) 0 1px,transparent 1px 4px) 100% 0/24px 100% no-repeat}",
      "@ .title::after{content:'';display:block;width:84px;height:7px;margin-top:16px;background:var(--accent)}",
      "@ ul.pts li::before{width:11px;height:11px;border-radius:0;rotate:45deg;top:.68em;left:6px;background:var(--accent2)}"
    ].concat(
      K.skin({ surface: "raised", band: "solid" }),
      [box() + "{box-shadow:3px 3px 0 var(--card),3px 3px 0 1px var(--line),6px 6px 0 var(--card),6px 6px 0 1px var(--line)}",
        corner("3px")],
      scenes(K2_BOOK, K2_RIBBON))
  });

  /* ================= 국어 3: 시집 =================
     겉: 괘선 면(위 가는 선, 아래 옅은 선) · 모서리 0 · 무늬: 세로쓰기 줄과 달 · 틀: 가장자리 가는 테두리 */
  var K3_LINES = line("M150 170V690M220 170V560M290 170V640M360 170V480M430 170V600", 4);
  var K3_MOON = "<circle cx='500' cy='720' r='62'/>";
  var K3_PALS = toned([
      pal("한지", "#faf7f0", "#26221c", "#7d5f30", "#5b6f63", "#f3e6c4"),
      pal("새벽 청", "#f3f6fa", "#1d2736", "#3d5a80", "#8a5a6b", "#dbe7f3"),
      pal("살구", "#fdf5ee", "#3a2519", "#a54f31", "#4f6b78", "#ffe0c8"),
      pal("안개", "#f4f4f2", "#222222", "#55606a", "#9a5b4b", "#e6e6df"),
      pal("이끼", "#f4f6ee", "#232a1c", "#5c6b2f", "#8a5a3b", "#e8eccd"),
      pal("라일락", "#f7f4f9", "#2a2236", "#6b4f8a", "#8f5a4a", "#e8def2"),
      pal("눈빛", "#ffffff", "#111111", "#8c2f2f", "#3a3a3a", "#f0eee9"),
      pal("노을", "#fcf3f0", "#33201f", "#a8433a", "#5a5f7a", "#ffd9cf"),
      pal("밤 시집", "#14181f", "#ece9e1", "#d9b982", "#8fa6bf", "#d9b982"),
      pal("새싹", "#f6faf1", "#1e2a1c", "#3f7a3c", "#a8643a", "#e0f1c4")
  ]);
  F.push({
    id: "fm-kor-3", pack: "01", sub: "kor", name: "시집",
    desc: "가는 테두리와 괘선만 쓴 조용한 지면. 표지에는 세로쓰기 줄과 달이 놓입니다. 시·수필 감상 수업에 맞습니다.",
    fonts: { display: "kopubbatang", body: "gowun" }, titleWeight: 700, radius: 0,
    vars: K3_PALS[0].vars, palettes: K3_PALS,
    css: [
      "@ .deco::before{content:'';position:absolute;inset:34px;border:1px solid var(--ink);opacity:.35}",
      "@ .title::after{content:'';display:block;width:300px;height:14px;margin-top:10px;background:linear-gradient(var(--ink),var(--ink)) 0 50%/118px 1px no-repeat,linear-gradient(var(--ink),var(--ink)) 100% 50%/118px 1px no-repeat,radial-gradient(circle,var(--accent) 0 5px,transparent 5.5px) 50% 50%/14px 14px no-repeat}",
      "@ ul.pts li::before{width:20px;height:2px;border-radius:0;top:.8em;left:0}"
    ].concat(
      K.skin({ surface: "rule", band: "solid" }),
      [box() + "{border-top:2px solid var(--ink);border-bottom:1px solid var(--line)}",
        corner("0")],
      scenes(K3_LINES, K3_MOON, { a: ".7", sec: ".4" }))
  });

  /* ================= 영어 1: 펜팔 편지 =================
     겉: 선 면(우표 절취선 같은 점선) · 모서리 4 · 무늬: 우표와 소인 · 틀: 항공우편 줄무늬 테두리 */
  var E1_STAMP = "<rect x='150' y='210' width='340' height='430' opacity='.2'/>" +
    "<rect x='150' y='210' width='340' height='430' fill='none' stroke='#000' stroke-width='16' stroke-dasharray='1 27' stroke-linecap='round'/>" +
    "<rect x='190' y='250' width='260' height='350' fill='none' stroke='#000' stroke-width='6'/>" +
    "<circle cx='380' cy='340' r='40'/><path d='M190 600V520C250 470 300 470 350 520S420 560 450 500V600Z'/>";
  var E1_MARK = "<circle cx='470' cy='690' r='84' fill='none' stroke='#000' stroke-width='8'/><circle cx='470' cy='690' r='58' fill='none' stroke='#000' stroke-width='4'/>" +
    line("M70 730q30-22 60 0t60 0t60 0t60 0M70 770q30-22 60 0t60 0t60 0t60 0M70 810q30-22 60 0t60 0t60 0t60 0", 7);
  var E1_PALS = toned([
      pal("항공우편", "#fffaf0", "#1d2433", "#c0392b", "#1f4e9a", "#ffe08a"),
      pal("파랑 우표", "#f7faff", "#14202e", "#1f4e9a", "#c0392b", "#ffe6a0"),
      pal("초록 편지", "#f6faf4", "#17281c", "#2d6a3e", "#b8502e", "#e8f5b8"),
      pal("노란 봉투", "#fff6dc", "#2c2210", "#9a5a00", "#2c5d8a", "#ffe38a"),
      pal("분홍 엽서", "#fff5f7", "#34202a", "#b02f5c", "#2b6a7a", "#ffd3e0"),
      pal("하늘 편지", "#f1f8fc", "#12293a", "#1a6f9a", "#c0522e", "#cfeaf8"),
      pal("보라 소인", "#f8f5fc", "#241c36", "#6a3fa0", "#c04a3a", "#e3d8f8"),
      pal("크래프트", "#f6ecda", "#2e2012", "#8a4b1c", "#2d5f6a", "#f3d79c"),
      pal("야간 우편", "#172033", "#f1f2f6", "#ffc857", "#7fb2ff", "#ffc857"),
      pal("민트 우체통", "#f1faf7", "#12302a", "#0f7a68", "#c4472e", "#c9f2e6")
  ]);
  F.push({
    id: "fm-eng-1", pack: "01", sub: "eng", name: "펜팔 편지",
    desc: "항공우편 줄무늬 테두리와 점선 칸, 손글씨 제목. 표지에는 우표와 소인이 놓입니다. 영어 편지 쓰기·문화 소개 수업에 맞습니다.",
    fonts: { display: "yeonsung", body: "gowunbatang" }, titleWeight: 400, radius: 4,
    vars: E1_PALS[0].vars, palettes: E1_PALS,
    css: [
      "@ .deco::before{content:'';position:absolute;inset:0;border:16px solid transparent;border-image:repeating-linear-gradient(135deg,var(--accent) 0 26px,var(--sheet) 26px 46px,var(--accent2) 46px 72px,var(--sheet) 72px 92px) 16}",
      "@ .eyebrow::before{content:'';flex:none;width:36px;height:26px;border:3px solid var(--accent);border-radius:3px;background:linear-gradient(to bottom right,transparent calc(50% - 1.5px),var(--accent) calc(50% - 1.5px) calc(50% + 1.5px),transparent calc(50% + 1.5px)) 0 0/50% 62% no-repeat,linear-gradient(to bottom left,transparent calc(50% - 1.5px),var(--accent) calc(50% - 1.5px) calc(50% + 1.5px),transparent calc(50% + 1.5px)) 100% 0/50% 62% no-repeat}",
      "@ .title::after{content:'';display:block;width:360px;height:14px;margin-top:8px;background:radial-gradient(circle at 10px 0,transparent 8px,var(--accent2) 9px 11px,transparent 12px) 0 0/20px 14px repeat-x}",
      "@ ul.pts li::before{width:20px;height:24px;border-radius:0;border:3px dotted var(--sheet);background:var(--accent2);top:.4em;left:2px}"
    ].concat(
      K.skin({ surface: "outline", band: "solid" }),
      [box() + "{border:2px dashed var(--accent)}",
        "@ .slide .side.right{border-color:var(--accent2)}",
        corner("4px")],
      scenes(E1_STAMP, E1_MARK))
  });

  /* ================= 영어 2: 영자 신문 =================
     겉: 괘선 면(위 겹줄) · 모서리 0 · 무늬: 신문 지면(제호 · 머리기사 · 단) · 틀: 위쪽 제호 괘선 */
  var E2_NEWS = (function () {
    var d = "", y;
    for (y = 322; y <= 462; y += 28) d += "M330 " + y + "h230";
    for (y = 510; y <= 734; y += 28) d += "M80 " + y + "h224M336 " + y + "h224";
    return "<path d='M80 150h480v14H80zM80 176h480v4H80zM80 220h296v64H80z'/><path d='M80 310h220v164H80z' opacity='.45'/>" +
      "<path d='" + d + "' fill='none' stroke='#000' stroke-width='8' opacity='.6'/><path d='M319 500v244' fill='none' stroke='#000' stroke-width='2'/>";
  })();
  var E2_BLOCK = "<path d='M400 220h160v64H400z'/>";
  var E2_PALS = toned([
      pal("조간", "#f4f0e6", "#181613", "#181613", "#b3261e", "#ffe38a"),
      pal("경제지", "#fbe9d7", "#2a1d14", "#7a1f2b", "#1d4e6b", "#ffd08a"),
      pal("석간 청", "#eaf0f4", "#131c26", "#173a5e", "#b3261e", "#cfe3f2"),
      pal("흰 종이", "#ffffff", "#111111", "#111111", "#d0371e", "#fff0a0"),
      pal("재생지", "#ece8dc", "#22201a", "#3b4a2f", "#a8431e", "#e0e8b0"),
      pal("주말판", "#fbeeee", "#2a1818", "#9b1c31", "#1d5a6b", "#ffd0d4"),
      pal("체육면", "#eaf4ec", "#12261a", "#14532d", "#b3361e", "#c9f0d2"),
      pal("국제면", "#e9ecf6", "#161a30", "#25307a", "#b3261e", "#d6dcff"),
      pal("야간판", "#1a1b1f", "#ecebe6", "#e9e6dc", "#ff6b57", "#f2c14e"),
      pal("황색지", "#f7e9b8", "#2a2208", "#5a3d00", "#a3321c", "#fff1a8")
  ]);
  F.push({
    id: "fm-eng-2", pack: "01", sub: "eng", name: "영자 신문",
    desc: "굵은 머리기사 제목과 겹줄 괘선, 옅은 인쇄 점 무늬. 표지에는 신문 지면이 놓입니다. 시사·뉴스 읽기 수업에 맞습니다.",
    fonts: { display: "blackhan", body: "myeongjo" }, titleWeight: 400, radius: 0,
    vars: E2_PALS[0].vars, palettes: E2_PALS,
    css: [
      "@ .deco::before{content:'';position:absolute;left:100px;right:100px;top:38px;height:10px;border-top:4px solid var(--ink);border-bottom:1px solid var(--ink)}",
      "@ .deco::after{content:'';position:absolute;inset:0;background-image:radial-gradient(rgba(0,0,0,.055) 1px,transparent 1.5px);background-size:7px 7px}",
      "@ .ch-tab{top:8px}",
      "@ .eyebrow .eb{background:var(--ink);color:var(--sheet);padding:2px 14px;letter-spacing:.14em}",
      "@ .title::after{content:'';display:block;height:9px;margin-top:12px;background:linear-gradient(var(--accent2),var(--accent2)) 0 0/150px 9px no-repeat,linear-gradient(var(--ink),var(--ink)) 0 100%/100% 3px no-repeat}",
      "@ ul.pts li::before{width:11px;height:11px;border-radius:0;top:.62em;left:8px;background:var(--accent2)}"
    ].concat(
      K.skin({ surface: "rule", band: "solid" }),
      [box() + "{border-top:3px double var(--ink)}",
        corner("0")],
      scenes(E2_NEWS, E2_BLOCK, { sec: ".3" }))
  });

  /* ================= 영어 3: 노선도 =================
     겉: 선 면(굵은 테두리의 둥근 역 이름판) · 모서리 16 · 무늬: 갈아타는 두 노선 · 틀: 위쪽 노선 띠
     (흐름 · 연표 · 목록을 잇던 노선 연결선은 엔진이 배치를 바꿀 때 따라가지 못해 뺐다) */
  var E3_LINE1 = holed(line("M-30 660H240L430 470V-30", 28) + "<circle cx='110' cy='660' r='34'/><circle cx='240' cy='660' r='38'/><circle cx='430' cy='470' r='34'/><circle cx='430' cy='240' r='34'/>",
    "<circle cx='110' cy='660' r='16'/><circle cx='240' cy='660' r='19'/><circle cx='430' cy='470' r='16'/><circle cx='430' cy='240' r='16'/>");
  var E3_LINE2 = holed(line("M670 790H370L240 660", 28) + "<circle cx='370' cy='790' r='34'/><circle cx='530' cy='790' r='34'/>",
    "<circle cx='370' cy='790' r='16'/><circle cx='530' cy='790' r='16'/>");
  var E3_PALS = toned([
      pal("1호선 파랑", "#ffffff", "#14213d", "#1f4fb8", "#e0622c", "#cfe0ff"),
      pal("2호선 초록", "#fbfdfb", "#10261a", "#12823b", "#7a3fb0", "#c9f2d3"),
      pal("3호선 주황", "#fffaf5", "#2a1a0c", "#b85200", "#1f5a9a", "#ffdcb8"),
      pal("4호선 하늘", "#f7fbfe", "#10283a", "#0d6fa8", "#c04a2a", "#cdeafa"),
      pal("5호선 보라", "#faf7fd", "#24173a", "#6a2fb0", "#b05f00", "#e6d6fa"),
      pal("6호선 갈색", "#fbf6f0", "#2c1d12", "#8a4a1e", "#1a7a6a", "#f0dcc4"),
      pal("7호선 올리브", "#f9faf1", "#232a10", "#5f7a0a", "#a8323a", "#e8f0b8"),
      pal("9호선 금빛", "#fffcf0", "#2a2208", "#8a6a00", "#1f4e8a", "#ffe88a"),
      pal("야간 노선", "#0f1a2e", "#eef3fb", "#5ec2ff", "#ffb454", "#5ec2ff"),
      pal("심야 초록", "#10211c", "#ecf6f1", "#5fe0a8", "#ffd166", "#5fe0a8")
  ]);
  F.push({
    id: "fm-eng-3", pack: "01", sub: "eng", name: "노선도",
    desc: "위쪽 노선 띠와 역 동그라미, 굵은 테두리의 둥근 칸. 표지에는 갈아타는 두 노선이 놓입니다. 순서·길 찾기·대화 수업에 맞습니다.",
    fonts: { display: "wanted", body: "suit" }, titleWeight: 800, radius: 16,
    vars: E3_PALS[0].vars, palettes: E3_PALS,
    css: [
      "@ .deco::before{content:'';position:absolute;left:0;right:0;top:30px;height:34px;background:radial-gradient(circle,var(--sheet) 0 8px,var(--ink) 9px 13px,transparent 14px) 40px 50%/160px 34px repeat-x,linear-gradient(var(--accent),var(--accent)) 0 50%/100% 12px no-repeat}",
      "@ .ch-tab{top:36px;background:var(--sheet);padding:0 14px;border:3px solid var(--accent);border-radius:999px;color:var(--ink)}",
      "@ .eyebrow .eb{background:var(--accent);color:var(--accent-ink);border-radius:999px;padding:2px 18px}",
      "@ .slide .title::before{content:'';display:inline-block;width:.62em;height:.62em;border-radius:50%;border:.14em solid var(--accent);background:var(--sheet);margin-right:.34em;vertical-align:.02em}",
      "@ ul.pts li::before{left:0;top:.5em;width:18px;height:18px;box-sizing:border-box;border-radius:50%;border:5px solid var(--accent);background:var(--sheet)}",
      "@ .side.right ul.pts li::before{border-color:var(--accent2);background:var(--sheet)}"
    ].concat(
      K.skin({ surface: "outline", band: "solid" }),
      [box() + "{border:3px solid var(--ink)}",
        "@ .opt,@ .ord{border:3px solid var(--ink);box-shadow:0 4px 0 var(--ink)}"],
      scenes(E3_LINE1, E3_LINE2, { sec: ".5" }))
  });

  /* ================= 도덕 1: 말풍선 =================
     겉: 올린 면(한쪽 모서리만 뾰족한 말풍선 꼴) · 모서리 28 · 무늬: 주고받는 두 말풍선 · 바탕: 귀퉁이의 옅은 동그라미 */
  var T1_ROUND = "28px 28px 28px 6px", T1_ROUND_R = "28px 28px 6px 28px";
  var T1_TALK = "<path fill-rule='evenodd' d='M120 220h330a70 70 0 0 1 70 70v170a70 70 0 0 1-70 70H250l-90 80v-80h-40a70 70 0 0 1-70-70V290a70 70 0 0 1 70-70zM190 375a26 26 0 1 0 52 0a26 26 0 1 0-52 0zM260 375a26 26 0 1 0 52 0a26 26 0 1 0-52 0zM330 375a26 26 0 1 0 52 0a26 26 0 1 0-52 0z'/>";
  var T1_REPLY = "<path d='M320 620h210a56 56 0 0 1 56 56v70a56 56 0 0 1-56 56h-10v64l-72-64H320a56 56 0 0 1-56-56v-70a56 56 0 0 1 56-56z'/>";
  var T1_PALS = toned([
      pal("하늘 대화", "#f6fafe", "#17263a", "#2a62c9", "#d4452f", "#ffe38a", { tint: 0.12 }),
      pal("살구 수다", "#fff7f0", "#35200f", "#c2491d", "#1f6f7a", "#ffd9b0", { tint: 0.12 }),
      pal("연두", "#f6fbf1", "#1a2b14", "#2c7a2f", "#c24a2e", "#dcf2a8", { tint: 0.12 }),
      pal("분홍", "#fff5f8", "#3a1a28", "#c2255c", "#2a6f8a", "#ffd0e0", { tint: 0.12 }),
      pal("보라", "#f8f5ff", "#231b3d", "#6741d9", "#d6432e", "#e2d8ff", { tint: 0.12 }),
      pal("민트", "#f0fbf8", "#0f2e28", "#0e8a76", "#c4452a", "#c4f1e4", { tint: 0.12 }),
      pal("병아리", "#fffbe8", "#2d2508", "#9a6b00", "#2a5fa8", "#ffe680", { tint: 0.12 }),
      pal("코랄", "#fff4f2", "#351a17", "#c8352f", "#1d6a8f", "#ffd1cb", { tint: 0.12 }),
      pal("밤 대화", "#151b2b", "#eef1f8", "#8aa8ff", "#ff9e80", "#8aa8ff", { tint: 0.12 }),
      pal("라벤더 회색", "#f4f4f8", "#20203a", "#4a4fb5", "#c2503a", "#dcdcf5", { tint: 0.12 })
  ]);
  F.push({
    id: "fm-eth-1", pack: "01", sub: "eth", name: "말풍선",
    desc: "한쪽 모서리만 뾰족한 말풍선 꼴의 둥근 칸. 표지에는 주고받는 두 말풍선이 놓입니다. 역할놀이·갈등 상황 토론 수업에 맞습니다.",
    fonts: { display: "sunflower", body: "gowun" }, titleWeight: 400, radius: 28,
    vars: T1_PALS[0].vars, palettes: T1_PALS,
    css: [
      "@ .deco::before{content:'';position:absolute;inset:0;background:radial-gradient(circle at 96% 4%,var(--accent-soft) 0 74px,transparent 75px),radial-gradient(circle at 4% 96%,var(--accent-soft) 0 92px,transparent 93px),radial-gradient(circle at 10% 86%,var(--accent-soft) 0 30px,transparent 31px)}",
      "@ .eyebrow::before{content:'';flex:none;width:36px;height:36px;border-radius:50%;background:radial-gradient(circle at 34% 42%,var(--sheet) 0 3.5px,transparent 4px),radial-gradient(circle at 66% 42%,var(--sheet) 0 3.5px,transparent 4px),radial-gradient(ellipse 8px 5px at 50% 70%,var(--sheet) 0 90%,transparent 100%),var(--accent2)}",
      /* 제목 밑: 입력 중 점 세 개 */
      "@ .title::after{content:'';display:block;width:76px;height:14px;margin-top:12px;background:radial-gradient(circle,var(--accent) 0 6.5px,transparent 7px) 0 0/28px 14px repeat-x}",
      "@ ul.pts li::before{border-radius:50%}"
    ].concat(
      K.skin({ surface: "raised", band: "solid" }),
      [box() + "{border-radius:" + T1_ROUND + "}",
        box(":nth-child(even)") + "{border-radius:" + T1_ROUND_R + "}",
        "@ .slide .side.right{border-radius:" + T1_ROUND_R + "}@ .key:not(.key-line){border-radius:" + T1_ROUND + "}"],
      scenes(T1_TALK, T1_REPLY, { sec: ".3" }))
  });

  /* ================= 도덕 2: 저울 =================
     겉: 선 면(아래가 굵은 저울 접시 꼴) · 모서리 12 · 무늬: 양팔 저울 · 틀: 양 가장자리 겹줄
     (가운데 맞춘 제목은 규칙 자리인 왼쪽으로 되돌렸다. 저울대는 제목 밑 꾸밈으로 남겼다) */
  var T2_SCALE = line("M320 240V700M210 700H430M110 310L530 270", 14) + line("M110 310L50 510M110 310L170 510M530 270L470 450M530 270L590 450", 6) +
    "<path d='M36 510h148a74 74 0 0 1-148 0zM456 450h148a74 74 0 0 1-148 0z'/>";
  var T2_PIVOT = "<circle cx='320' cy='232' r='34'/>";
  var T2_PALS = toned([
      pal("청동", "#f8f5ee", "#231f18", "#7a5a1a", "#2b5d6e", "#f0dca6"),
      pal("남청", "#f4f7fb", "#14233a", "#24508f", "#a8452a", "#d8e6f7"),
      pal("묵록", "#f3f7f4", "#14281e", "#24603f", "#9a4a2a", "#d3ecd9"),
      pal("적갈", "#faf4f2", "#2c1814", "#8a2e24", "#2a5a7a", "#f3d5cf"),
      pal("자수정", "#f7f4fa", "#221a34", "#5a3a8c", "#a8472e", "#e3d8f3"),
      pal("회청", "#f2f4f6", "#1c2530", "#3d5368", "#b0502e", "#d9e2ea"),
      pal("금빛", "#fdf8ea", "#2a2008", "#8a6400", "#2a5d7a", "#f7e29a"),
      pal("청록", "#f1f8f8", "#0f2b2e", "#146a73", "#b04a2a", "#c5eaee"),
      pal("밤", "#151a24", "#eceff5", "#e0b45a", "#7ab8d9", "#e0b45a"),
      pal("장미", "#fbf4f6", "#2e1822", "#9a2b4f", "#2a6a5a", "#f5d3de")
  ]);
  F.push({
    id: "fm-eth-2", pack: "01", sub: "eth", name: "저울",
    desc: "양 가장자리 겹줄과 제목 밑 저울대, 아래가 굵은 접시 꼴 칸. 표지에는 양팔 저울이 놓입니다. 가치 갈등·옳고 그름 따져 보는 수업에 맞습니다.",
    fonts: { display: "suit", body: "pretendard" }, titleWeight: 800, radius: 12,
    vars: T2_PALS[0].vars, palettes: T2_PALS,
    css: [
      "@ .deco::before{content:'';position:absolute;inset:0;background:linear-gradient(90deg,var(--accent) 0 10px,transparent 10px 22px,var(--accent) 22px 24px,transparent 24px calc(100% - 24px),var(--accent) calc(100% - 24px) calc(100% - 22px),transparent calc(100% - 22px) calc(100% - 10px),var(--accent) calc(100% - 10px))}",
      "@ .title::after{content:'';display:block;width:320px;height:22px;margin-top:8px;background:radial-gradient(circle,var(--accent2) 0 6px,transparent 7px) 50% 0/14px 14px no-repeat,linear-gradient(var(--ink),var(--ink)) 0 5px/100% 3px no-repeat,linear-gradient(var(--ink),var(--ink)) 20px 6px/2px 12px no-repeat,linear-gradient(var(--ink),var(--ink)) calc(100% - 20px) 6px/2px 12px no-repeat,linear-gradient(var(--accent),var(--accent)) 0 100%/42px 5px no-repeat,linear-gradient(var(--accent),var(--accent)) 100% 100%/42px 5px no-repeat}"
    ].concat(
      K.skin({ surface: "outline", band: "solid" }),
      [box() + "{border-bottom:8px solid var(--accent)}",
        "@ .slide .side,@ .slide.v-flow-h .flow li{border-top:2px solid var(--ink)}@ .slide .side.right{border-bottom-color:var(--accent2)}"],
      scenes(T2_SCALE, T2_PIVOT, { sec: ".4" }))
  });

  /* ================= 도덕 3: 일기장 =================
     겉: 올린 면(테두리 없이 그림자만 있는 메모지) · 모서리 4 · 무늬: 테이프로 붙인 사진과 하트 · 틀: 왼쪽 가장자리의 구멍과 붉은 여백선
     (줄 공책 바탕은 본문 칸을 지나므로 옅게. 여백선과 구멍은 여백 100 안쪽 가장자리로 줄였다) */
  var T3_PHOTO = "<rect x='140' y='230' width='360' height='430' rx='6' opacity='.22'/><rect x='140' y='230' width='360' height='430' rx='6' fill='none' stroke='#000' stroke-width='8'/>" +
    "<rect x='174' y='264' width='292' height='292' opacity='.5'/>" + line("M196 608h170", 8);
  var T3_HEART = "<path transform='translate(470 690)' d='M0 30C-40-30-120 10-90 70C-74 104-30 130 0 160C30 130 74 104 90 70C120 10 40-30 0 30Z'/><rect x='258' y='206' width='124' height='42' transform='rotate(-4 320 227)'/>";
  var T3_PALS = toned([
      pal("분홍 일기", "#fffdf8", "#2a2322", "#b8346a", "#c93a30", "#ffd9e6"),
      pal("파랑 공책", "#fbfdff", "#162236", "#1f5fb0", "#c63b32", "#d6e8ff"),
      pal("초록 공책", "#fbfef9", "#17281a", "#2a7a3a", "#c2452e", "#dcf2c4"),
      pal("노랑 공책", "#fffdf0", "#2a2408", "#a06a00", "#c2402f", "#ffe88a"),
      pal("보라 공책", "#fdfbff", "#231a38", "#6a3fb0", "#c8402f", "#e6dcfa"),
      pal("주황 공책", "#fffaf4", "#30200f", "#c0501a", "#1f6a8a", "#ffdcb8"),
      pal("하늘 편지", "#f6fbfe", "#112a3a", "#107aa8", "#c8453a", "#cdeaf8"),
      pal("가죽 갈색", "#faf4ea", "#2b1e12", "#8a4a22", "#b83a2e", "#f0d9b4"),
      pal("별밤 일기", "#1b2133", "#eef0f6", "#ffd166", "#ff8a7a", "#ffd166"),
      pal("민트 일기", "#f5fcfa", "#10302a", "#0c7a6a", "#c8453a", "#c9f1e6")
  ]);
  F.push({
    id: "fm-eth-3", pack: "01", sub: "eth", name: "일기장",
    desc: "옅은 줄 공책 바탕, 왼쪽 가장자리의 구멍과 붉은 여백선, 메모지 같은 카드, 손글씨 제목. 생각 일기·마음 나누기 수업에 맞습니다.",
    fonts: { display: "singleday", body: "gowun" }, titleWeight: 400, radius: 4,
    vars: T3_PALS[0].vars, palettes: T3_PALS,
    css: [
      "@ .deco::before{content:'';position:absolute;inset:0;opacity:.09;background:linear-gradient(var(--ink) 2px,transparent 2px) 0 22px/100% 48px}",
      "@ .deco::after{content:'';position:absolute;left:0;top:0;bottom:0;width:76px;background:radial-gradient(circle,rgba(0,0,0,.2) 0 11px,transparent 12px) 10px 60px/40px 160px repeat-y,linear-gradient(var(--accent2),var(--accent2)) 62px 0/3px 100% no-repeat,linear-gradient(var(--accent2),var(--accent2)) 71px 0/3px 100% no-repeat}",
      "@ .eyebrow::before{content:'';flex:none;width:34px;height:34px;border:3px dotted var(--accent2);border-radius:50%;background:radial-gradient(circle,var(--accent2) 0 7px,transparent 8px)}",
      /* 제목 밑: 형광펜으로 그은 줄 */
      "@ .title::after{content:'';display:block;width:220px;height:12px;margin-top:8px;border-radius:6px;background:var(--mark)}",
      "@ ul.pts li::before{left:0;top:.42em;width:26px;height:26px;border-radius:0;background:var(--accent2);clip-path:polygon(50% 0,61% 35%,98% 35%,68% 57%,79% 91%,50% 70%,21% 91%,32% 57%,2% 35%,39% 35%)}"
    ].concat(
      K.skin({ surface: "raised", band: "solid" }),
      [box() + "{border:0;box-shadow:0 1px 0 var(--line),0 14px 20px -12px color-mix(in srgb,var(--ink) 55%,transparent)}",
        corner("4px")],
      scenes(T3_PHOTO, T3_HEART))
  });
})(typeof window !== "undefined" ? window : globalThis);

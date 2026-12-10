/* 템플릿 공통 겉모양 도우미 (DeckKit). 템플릿은 색·글꼴·모서리·장식만 정하고, 상자·띠·표지의 겉은 이 도우미가 같은 규칙으로 만든다.
   규칙: 참고/시안-템플릿/디자인방향.md, 쓰는 법: 참고/시안-템플릿/갈래-지시서.md. 배치·여백·글자 크기는 건드리지 않는다(템플릿 계약).
   돌려주는 값은 "@"로 시작하는 규칙 목록("@" = ".th-<템플릿 id>"). 내장 템플릿은 DeckKit.css(id, 목록)으로 글로 바꿔 쓴다.
   themes.js 와 pack-*.js 보다 먼저 싣는다(화면 4곳, server/export.js, catalog.js 의 서버 쪽 읽기).

   사용자가 정한 것(2026-12-01) — 템플릿마다 바꿀 수 없게 선택지 없이 여기 한 곳에 둔다:
   ① 카드 번호 꼬리표(01 · 02 · 03)는 모든 템플릿에 붙인다           → skin() 이 늘 넣는다
   ② 표지 · 마무리의 색 면 폭은 60%                                    → SPLIT
   ③ 가는 한 굵기 제목 글꼴은 또렷한 글꼴로 바꾼다                     → THIN_TITLE · TITLE_MIN_WEIGHT · titleFont() */
(function (g) {
  "use strict";

  /* ---------- 고정값 ---------- */
  var CANVAS_W = 1600;
  /* 색 면 폭(%): 표지 · 마무리는 왼쪽 60%가 강조색 면, 장 표지는 한 면 전체가 강조색이고 오른쪽 40%에 무늬 */
  var SPLIT = { cover: 60, section: 60, finale: 60 };
  /* 무늬 칸: 세 장면 모두 오른쪽 40% = 640 × 900 */
  var CELL = { w: CANVAS_W * (100 - SPLIT.cover) / 100, h: 900 };
  var CELL_VIEWBOX = "0 0 " + CELL.w + " " + CELL.h;
  var PAD_L = 100, TEXT_GAP = 56;
  /* 색 면 위 글 폭: 면 폭 - 왼쪽 여백 100 - 면 끝과의 틈 56 (60% → 804) */
  function textWidth(split) { return Math.round(CANVAS_W * split / 100 - PAD_L - TEXT_GAP); }

  function svgUrl(s) { return "url(\"data:image/svg+xml," + encodeURIComponent(s).replace(/'/g, "%27") + "\")"; }
  function list(a, post) { return a.map(function (x) { return "@ " + x + (post || ""); }).join(","); }

  /* 겉이 같은 상자들: 카드 · 글상자 · 비교 칸 · 낱말 · 선택지 칸 · 활동 안내 판 · 활동 단계 카드 · 흐름 단계 · 생각 항목 · 자료 카드 · 표 · 풀이 문제 상자 · 질문 카드.
     (시안의 열 가지에 엔진이 카드색으로 칠하는 나머지 두 가지를 더했다. 실험 기록 칸 .lab-b 는 손으로 채우는 빈칸이라 선만 두른 엔진 모양 그대로 둔다.
      활동 단계 카드 ol.act-steps li 는 2026-12-02 활동 장면을 바꾸며 더했다: 오른쪽 안내 판만 템플릿 겉이고 왼쪽 단계는 엔진 기본(카드색 + 왼쪽 강조 띠)이던 것) */
  var BOX = [".card", ".box", ".side", ".voc", ".opt-col", ".act-meta", "ol.act-steps li", ".flow li", "ul.think li", ".doc-card", ".tbl-wrap", ".sv-prob", ".ask-c"];
  var SHADOW = "0 2px 0 var(--line),0 22px 36px -26px color-mix(in srgb,var(--ink) 50%,transparent)";
  var DOC_INK = "@ .doc-card{color:var(--ink)}@ .doc-from{color:var(--muted)}";
  var SURFACE = {
    /* 올린 면: 옅게 물든 바탕 위 밝은 카드 + 가는 선 + 낮은 그림자 */
    raised: "background:var(--card);border:1px solid var(--line);box-shadow:" + SHADOW,
    /* 선 면: 그림자 없이 또렷한 테두리 */
    outline: "background:var(--card);border:2px solid var(--ink);box-shadow:none",
    /* 눌린 그림자: 초등용. 굵은 테두리 + 옆으로 떨어진 단색 그림자 */
    pop: "background:var(--card);border:3px solid var(--ink);box-shadow:6px 6px 0 var(--ink)",
    /* 괘선 면: 상자 없이 위 굵은 선만 (보고서·잡지) */
    rule: "background:transparent;border:0;border-top:3px solid var(--ink);border-radius:0;box-shadow:none"
  };

  /* 표지형 면의 색: 밝은 바탕 템플릿은 강조색 면(예전과 같음). 어두운 바탕 템플릿은 tone() 이 cover-* 변수를 만들어
     '바탕보다 한 단계 밝은 어두운 면 + 글자색 글 + 강조색은 큰 낱말 · 꼬리표 · 60% 경계선'으로 바뀐다(2026-12-01 조율 결정: 어두운 분위기를 지킨다).
     변수가 없으면 var() 기본값이 예전 값이라 밝은 템플릿의 결과는 바뀌지 않는다 */
  var FACE = "var(--cover-face,var(--accent))", FACE_INK = "var(--cover-ink,var(--accent-ink))", FACE_POP = "var(--cover-pop,var(--pop,var(--mark)))";
  /* 60% 자리의 강조색 세로 경계선(어두운 면에서만 보인다. 밝은 템플릿은 투명).
     장 표지 글 폭이 60%(x 960)에서 끝나므로 선은 그 바깥(960~966)에 그어 글자에 닿지 않게 한다 */
  function edge(sp) { return "linear-gradient(90deg,transparent 0 " + sp + "%,var(--cover-edge,transparent) 0 calc(" + sp + "% + 6px),transparent 0)"; }

  /* 표지형 장면에서는 제목 밑 꾸밈을 쓰지 않는다 */
  var NO_TITLE_DECO = "@ .t-cover .title::after,@ .t-section .title::after,@ .t-finale .title::after,@ .t-cover .title::before,@ .t-section .title::before,@ .t-finale .title::before{display:none}";

  /* skin({ surface, band, hl }) — 내용 장면의 겉모양 한 벌
     surface: raised | outline | pop | rule      band: solid(강조색 면) | soft(옅은 면)
     hl: 강조색 면 위에서 쓸 밝은 강조 글자색(기본 --pop)
     카드 위 번호 꼬리표(01 · 02 …)는 늘 붙는다(끄는 선택지 없음) */
  function skin(o) {
    o = o || {};
    if (o.surface && !SURFACE[o.surface]) throw new Error("DeckKit.skin: 모르는 겉 '" + o.surface + "' (raised · outline · pop · rule 가운데 하나)");
    if (o.band && o.band !== "solid" && o.band !== "soft") throw new Error("DeckKit.skin: 모르는 띠 '" + o.band + "' (solid · soft 가운데 하나)");
    var sf = SURFACE[o.surface || "raised"], hl = o.hl || "var(--pop,var(--mark))", r = [];
    r.push(list(BOX) + "{" + sf + "}");
    /* 자료 종이(.doc-card)는 엔진이 진한 글자 #1c1f26 · 출처 #5b6370 을 박아 둔다: 상자 바탕을 템플릿 색으로 바꾸면 글자도 템플릿 색으로(어두운 템플릿에서 자료 글이 바탕에 묻히던 것, 2026-12-02) */
    r.push(DOC_INK);
    /* 비교: 왼쪽은 강조색, 오른쪽은 보조색. 칸 머리 글자와 윗선이 같은 색 */
    r.push("@ .slide .side{border-top:8px solid var(--accent)}@ .slide .side.right{border-top-color:var(--accent2)}");
    /* 질문 카드: 위 굵은 강조색 선은 남긴다 */
    r.push("@ .slide .ask-c{border-top:10px solid var(--accent)}");
    r.push("@ .side h3{color:var(--accent-text)}@ .side.right h3{color:var(--accent2)}@ .vs{color:var(--ink)}");
    /* 선택지: '추천' 칸은 뜻이 있는 표시라 겉을 통일한 뒤에도 굵은 강조색 테두리로 남긴다 */
    r.push("@ .opt-col.rec{border:4px solid var(--accent);box-shadow:0 24px 40px -24px color-mix(in srgb,var(--ink) 45%,transparent)}");
    /* 흐름: 번호와 화살표가 강조색 */
    r.push("@ .slide.v-flow-h .flow li{border-top:8px solid var(--accent)}@ .slide.v-flow-h .flow li:not(:last-child)::after{background:var(--accent)}");
    r.push("@ .flow li span{color:var(--ink)}");
    /* 확인 문제 보기: 누를 수 있어 보이는 단추 */
    r.push("@ .opt,@ .ord{background:var(--card);border:2px solid var(--line);box-shadow:0 4px 0 var(--line)}@ .opt:hover{border-color:var(--accent)}");
    r.push("@ .quiz .opt.ans,@ .quiz.revealed .opt.ans{box-shadow:0 4px 0 color-mix(in srgb,var(--accent) 60%,#000)}");
    /* 활동 안내 판: 시간은 강조색 큰 숫자 */
    r.push("@ .act-meta .am-time span{color:var(--accent-text)}");
    /* 카드 본문은 흐린 글자색을 쓰지 않는다(교실 뒷자리 가독성) */
    r.push("@ .card .fr span,@ .voc-mean{color:var(--ink)}");
    /* 카드 번호 꼬리표: 카드 밖 위쪽에 걸쳐 있어 글을 가리지 않는다 */
    r.push("@ .cards{counter-reset:kc}@ .cards .card{counter-increment:kc}");
    r.push("@ .cards .card::before{content:counter(kc,decimal-leading-zero);position:absolute;left:var(--pad-card);top:-19px;height:38px;padding:0 16px;border-radius:999px;background:var(--accent);color:var(--accent-ink);font:800 22px/38px var(--f-body);letter-spacing:.08em;font-variant-numeric:tabular-nums}");
    /* 줄로 쌓은 카드(v-rows)는 카드 사이가 좁아 위에 걸칠 자리가 없다: 번호를 왼쪽 가장자리 가운데에 동그랗게 건다(글을 가리지 않고 제목 밑 꾸밈과도 닿지 않는다) */
    r.push("@ .slide.v-rows .cards .card::before{left:-19px;top:50%;margin-top:-19px;width:38px;padding:0;text-align:center;letter-spacing:0}");
    if ((o.band || "solid") === "solid") {
      r.push("@ .key:not(.key-line){background:var(--accent);color:var(--accent-ink);border-left:10px solid " + hl + ";box-shadow:none}");
      r.push("@ .key:not(.key-line) .key-chip{background:" + hl + ";color:var(--accent)}@ .key:not(.key-line) em.k{background:none;color:" + hl + "}");
    } else {
      r.push("@ .key:not(.key-line){background:var(--accent-soft);color:var(--ink);border-left:10px solid var(--accent);box-shadow:none}");
    }
    return r;
  }

  /* cover({ pop }) — 표지: 왼쪽 60% 강조색 면(글) + 오른쪽 40% 바탕. 글 뒤에는 무늬를 두지 않는다.
     오른쪽 칸의 무늬는 panel("cover", …) 로 따로 넣는다.   pop: 색 면 위 큰 낱말 색(기본 --pop) */
  function cover(o) {
    o = o || {};
    var sp = SPLIT.cover, pop = o.pop || FACE_POP, ink = FACE_INK;
    var r = [
      "@ .t-cover{background-image:" + edge(sp) + ",linear-gradient(90deg," + FACE + " 0 " + sp + "%,var(--sheet) 0);background-size:100% 100%;background-repeat:no-repeat}",
      NO_TITLE_DECO,
      "@ .t-cover .deco::before{display:none}",
      "@ .t-cover .deco::after{display:none}",
      "@ .t-cover .cover-in{max-width:" + textWidth(sp) + "px;color:" + ink + "}",
      "@ .t-cover .title{color:" + ink + "}@ .t-cover .big{color:" + pop + ";text-shadow:none;-webkit-text-stroke:0}",
      "@ .t-cover .kicker{display:inline-block;background:color-mix(in srgb," + ink + " 16%,transparent);color:" + ink + ";padding:6px 20px;border-radius:999px;letter-spacing:.02em}",
      "@ .t-cover .subtitle{color:color-mix(in srgb," + ink + " 84%,transparent)}",
      "@ .t-cover .tags{color:" + ink + "}@ .t-cover .tags li{background:" + ink + ";color:" + FACE + ";border-color:" + ink + "}",
      "@ .t-cover .cover-img{width:" + (100 - sp) + "%;right:0;top:0;bottom:0;border-radius:0;box-shadow:none}@ .t-cover .cover-img::after{display:none}"
    ];
    return r;
  }

  /* section({ pop }) — 장 표지: 강조색으로 뒤집은 한 면. 장 번호는 밝은 꼬리표. 오른쪽 40%의 옅은 무늬는 panel("section", …) (글 폭 860과 닿지 않는다) */
  function section(o) {
    o = o || {};
    var sp = SPLIT.section, pop = o.pop || FACE_POP, ink = FACE_INK;
    var r = [
      "@ .t-section{background-image:" + edge(sp) + ",linear-gradient(" + FACE + "," + FACE + ");background-size:100% 100%;background-repeat:no-repeat}",
      "@ .t-section .deco::before,@ .t-section .deco::after{display:none}",
      "@ .t-section:not(.has-bg) .sec-in{max-width:" + (CANVAS_W * sp / 100 - PAD_L) + "px}",
      "@ .t-section .title{color:" + ink + "}@ .t-section .sec-text{color:color-mix(in srgb," + ink + " 86%,transparent)}",
      "@ .t-section .sec-label{display:inline-block;background:" + pop + ";color:" + FACE + ";padding:4px 26px;border-radius:999px;letter-spacing:.04em;font-size:var(--fs-body);-webkit-text-stroke:0;line-height:1.5}"
    ];
    return r;
  }

  /* finale({ pop }) — 마무리: 표지와 같은 구도(수미상관). 왼쪽 60% 색 면에 인사, 오른쪽 40%의 무늬는 panel("finale", …) */
  function finale(o) {
    o = o || {};
    var sp = SPLIT.finale, ink = FACE_INK;
    var r = [
      "@ .t-finale{background-image:" + edge(sp) + ",linear-gradient(90deg," + FACE + " 0 " + sp + "%,var(--sheet) 0);background-size:100% 100%;background-repeat:no-repeat}",
      "@ .t-finale .deco::before,@ .t-finale .deco::after{display:none}",
      "@ .t-finale .fit{align-items:flex-start}",
      "@ .t-finale .fin-in{max-width:" + textWidth(sp) + "px;color:" + ink + ";background:none;box-shadow:none;border:0;outline:0;padding:0;text-align:left;rotate:none}",
      "@ .t-finale .title{color:" + ink + "}@ .t-finale .msg{color:color-mix(in srgb," + ink + " 86%,transparent)}@ .t-finale .sign{color:" + (o.pop || FACE_POP) + "}"
    ];
    return r;
  }

  /* frameText() — 표지형 장면의 글 폭만(색 면 · 장식 없이): 표지 · 마무리 804, 장 표지 860(글이 왼쪽 60% 안에서 끝난다).
     칠판 투사처럼 cover · section · finale 을 쓰지 않는 템플릿이 '글 자리 60%'를 지키게 할 때 쓴다(템플릿은 글 폭을 직접 정할 수 없다) */
  function frameText() {
    return [
      "@ .t-cover .cover-in{max-width:" + textWidth(SPLIT.cover) + "px}",
      "@ .t-section:not(.has-bg) .sec-in{max-width:" + (CANVAS_W * SPLIT.section / 100 - PAD_L) + "px}",
      "@ .t-finale .fin-in{max-width:" + textWidth(SPLIT.finale) + "px}"
    ];
  }

  /* 무늬: 한 템플릿에 한 가지. 그림 칸은 640 × 900(오른쪽 40%). 다른 크기로 그린 그림은 vb 를 넘기면 가운데를 맞춰 잘라 보인다 */
  function svgCell(body, vb) {
    return svgUrl("<svg xmlns='http://www.w3.org/2000/svg' viewBox='" + (vb || CELL_VIEWBOX) + "' preserveAspectRatio='xMidYMid slice'>" + body + "</svg>") + " center/cover no-repeat";
  }
  /* mask(svg 속 그림 [, viewBox]) — 색을 템플릿 변수로 칠하는 무늬: svg 를 가림막으로 쓴다(색 10가지와 사용자 양식의 색에 그대로 따라간다).
     그림은 한 색(검정)으로 그리고 진하기는 opacity 로 준다. 쓰는 쪽: "background:var(--accent);" + mask(그림) */
  function mask(body, vb) { var u = svgCell(body, vb); return "-webkit-mask:" + u + ";mask:" + u; }
  /* panel(type, a, b) — 오른쪽 무늬 칸(표지 · 장 표지 · 마무리 모두 40%)에 무늬 두 겹까지. type: cover | section | finale
     a · b 는 "background:…;" + mask(…) 꼴의 선언 글. 칸의 자리(왼쪽 끝 60%)는 여기서 정한다 */
  function panel(type, a, b) {
    if (!SPLIT[type]) throw new Error("DeckKit.panel: 모르는 장면 '" + type + "' (cover · section · finale 가운데 하나)");
    if (typeof a === "number") throw new Error("DeckKit.panel: 칸의 자리는 넘기지 않는다 — panel(type, 무늬, 무늬) 로 쓴다");
    var left = SPLIT[type], r = [], sel = "@ .t-" + type + (type === "finale" ? "" : ":not(.has-bg)") + " .deco::";
    var box = "display:block;content:\"\";position:absolute;left:" + left + "%;right:0;top:0;bottom:0;border:0;outline:0;border-radius:0;box-shadow:none;opacity:1;transform:none;clip-path:none;width:auto;height:auto;";
    if (a) r.push(sel + "after{" + box + a + "}");
    if (b) r.push(sel + "before{" + box + b + "}");
    return r;
  }

  /* ---------- 색 도우미 (묶음마다 따로 있던 것을 한곳으로) ---------- */
  function rgb(h) { h = h.replace("#", ""); return [0, 2, 4].map(function (i) { return parseInt(h.substr(i, 2), 16); }); }
  function hex(c) { return "#" + c.map(function (v) { return ("0" + Math.round(v).toString(16)).slice(-2); }).join(""); }
  function mix(a, b, t) { var A = rgb(a), B = rgb(b); return hex([0, 1, 2].map(function (i) { return A[i] + (B[i] - A[i]) * t; })); }
  function lum(h) { var c = rgb(h).map(function (v) { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }); return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]; }
  function ratio(a, b) { var x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); }
  function isHex(v) { return /^#[0-9a-f]{6}$/i.test(v || ""); }
  function fit(c, bgs, to, min) { var n = 0; while (n++ < 40 && bgs.some(function (b) { return ratio(c, b) < min; })) c = mix(c, to, 0.06); return c; }

  /* 대비 기준(검사 scripts/template-lint.js 도 이 값을 쓴다) */
  var CONTRAST = { ink: 5, muted: 5, accent: 4.5, onAccent: 4.5, pop: 3 };
  var DARK_LUM = 0.2;

  /* tone(vars [, { tint }]) — 색 체계: 밝은 템플릿은 바탕에 강조색을 5% 섞고 카드는 그보다 밝게(올린 면), 어두운 템플릿은 카드를 9% 밝게.
     흐린 글자 5:1, 강조 글자·보조색 4.5:1 이상이 되게 글자색 쪽으로 옮긴다. 넘겨받은 객체는 바꾸지 않고 새 객체를 돌려준다.
     tint: 바탕에 강조색을 섞는 정도(기본 0.05). 빛을 쏘지 않는 칠판 투사처럼 바탕을 그대로 둘 때만 0 */
  function tone(v, o) {
    o = o || {};
    if (!isHex(v.sheet) || !isHex(v.ink) || !isHex(v.accent)) return v;
    var n = {}, k; for (k in v) n[k] = v[k];
    var dark = lum(v.sheet) < DARK_LUM, t = o.tint == null ? 0.05 : o.tint;
    if (dark) { n.card = mix(v.sheet, "#ffffff", 0.09); n.line = mix(v.sheet, "#ffffff", 0.22); }
    else { n.sheet = mix(v.sheet, v.accent, t); n.card = mix(v.sheet, "#ffffff", 0.82); n.line = mix(n.sheet, v.ink, 0.16); n.bg = mix(n.sheet, v.ink, 0.1); }
    var bgs = [n.sheet, n.card];
    if (isHex(n.muted)) n.muted = fit(n.muted, bgs, v.ink, CONTRAST.muted);
    var at = isHex(n["accent-text"]) ? n["accent-text"] : n.accent;
    at = fit(at, bgs, v.ink, CONTRAST.accent); if (at !== n.accent) n["accent-text"] = at;
    if (isHex(n.accent2)) n.accent2 = fit(n.accent2, bgs, v.ink, CONTRAST.accent);
    /* 강조색 면 위에서 쓸 밝은 강조 글자색: 형광펜 색이 강조색과 3:1 이상이면 그 색, 아니면 강조색 위 글자색 */
    var ai = isHex(n["accent-ink"]) ? n["accent-ink"] : "#ffffff";
    n.pop = isHex(n.mark) && ratio(n.mark, n.accent) >= CONTRAST.pop ? n.mark : ai;
    /* 어두운 바탕: 표지형 면을 강조색 대신 어두운 면으로(바탕을 흰색 쪽으로 6% — 카드(9%)보다 조금 어둡게).
       면 위 글자는 글자색(4.5:1 이상), 큰 낱말 · 꼬리표는 강조색(3:1 이상, 큰 글), 60% 경계선은 강조색 */
    if (dark) {
      var face = mix(v.sheet, "#ffffff", 0.06);
      n["cover-face"] = face;
      n["cover-ink"] = fit(v.ink, [face], "#ffffff", CONTRAST.onAccent);
      n["cover-pop"] = fit(n.accent, [face], "#ffffff", CONTRAST.pop);
      n["cover-edge"] = n.accent;
    }
    return n;
  }

  /* ---------- 제목 글꼴 (사용자 결정: 가는 한 굵기 제목 글꼴은 또렷한 글꼴로) ----------
     기준: 제목 크기 64 로 그려 잰 평균 획 굵기(2026-12-01 숨은 렌더 창에서 잼). KoPub 바탕 700 = 5.28, 프리텐다드 800 = 7.62.
     5.0 에 못 미치는 한 굵기 글꼴이 '가는 제목 글꼴'이다(송명 4.6 · 푸어 스토리 4.26 · 개구 4.22 · 디필레이아 3.43 …).
     값 = 대신 쓸 글꼴과 굵기. 글꼴의 성격(명조 · 어린이 손글씨 · 붓글씨 · 고딕)은 지킨다 */
  var THIN_TITLE = {
    /* 명조 → KoPub 바탕 굵게 */
    songmyung: { display: "kopubbatang", weight: 700 },
    diphylleia: { display: "kopubbatang", weight: 700 },
    /* 어린이 손글씨 → 주아(둥글고 굵은 글씨) */
    poorstory: { display: "jua", weight: 400 },
    gaegu: { display: "jua", weight: 400 },
    nanumpenscript: { display: "jua", weight: 400 },
    dongle: { display: "jua", weight: 400 },
    cutefont: { display: "jua", weight: 400 },
    /* 붓글씨 · 필기체 → 기랑해랑(굵은 붓펜) */
    nanumbrushscript: { display: "kiranghaerang", weight: 400 },
    eastseadokdo: { display: "kiranghaerang", weight: 400 },
    dokdo: { display: "kiranghaerang", weight: 400 },
    grandifloraone: { display: "kiranghaerang", weight: 400 },
    /* 가는 고딕 → 프리텐다드 굵게, 고정폭 → IBM 플렉스 굵게 */
    gowun: { display: "pretendard", weight: 800 },
    orbit: { display: "pretendard", weight: 800 },
    nanumgothiccoding: { display: "plex", weight: 700 }
  };
  /* 굵기가 여럿인 글꼴 가운데 낮은 굵기에서는 가는 것: 제목 굵기를 이 값 이상으로 */
  var TITLE_MIN_WEIGHT = { kopubbatang: 700, gowunbatang: 700, myeongjo: 800 };
  /* titleFont(글꼴 열쇠 [, 굵기]) → { display, weight, changed }. 가는 글꼴이면 짝 글꼴로, 굵기가 모자라면 최소 굵기로 바꿔 돌려준다 */
  function titleFont(key, weight) {
    var swap = THIN_TITLE[key];
    if (swap) return { display: swap.display, weight: swap.weight, changed: true };
    var min = TITLE_MIN_WEIGHT[key];
    if (min && (weight || 0) < min) return { display: key, weight: min, changed: (weight || 0) !== min };
    return { display: key, weight: weight, changed: false };
  }

  function css(id, rules) { return rules.join("").split("@").join(".th-" + id); }

  var api = {
    skin: skin, cover: cover, section: section, finale: finale, frameText: frameText, panel: panel, mask: mask, css: css,
    tone: tone, mix: mix, ratio: ratio, lum: lum, isHex: isHex, svgUrl: svgUrl, titleFont: titleFont,
    BOX: BOX, DOC_INK: DOC_INK, SURFACE: SURFACE, SPLIT: SPLIT, CELL: CELL, CONTRAST: CONTRAST, DARK_LUM: DARK_LUM,
    THIN_TITLE: THIN_TITLE, TITLE_MIN_WEIGHT: TITLE_MIN_WEIGHT
  };
  g.DeckKit = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof window !== "undefined" ? window : globalThis);

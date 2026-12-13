/* 디자인 묶음 09: 가을 · 겨울 · 졸업 (디자인 9개 × 색 10가지)
   공통 겉은 DeckKit(kit.js)이 만든다. 여기서는 색 · 글꼴 · 모서리 · 고유 꾸밈 · 무늬 한 가지만 정한다. */
(function (g) {
  "use strict";
  var F = g.DeckFamilies || (g.DeckFamilies = []);
  var K = g.DeckKit;

  /* ---------- 색 도우미: 다섯 색(바탕·글·강조·보조 강조·형광펜)으로 나머지를 계산하고, 결과는 K.tone()으로 씌운다 ---------- */
  function hx(h) { var n = parseInt(h.slice(1), 16); return [n >> 16, (n >> 8) & 255, n & 255]; }
  function rgb(a) {
    return "#" + a.map(function (v) { v = Math.max(0, Math.min(255, Math.round(v))); return (v < 16 ? "0" : "") + v.toString(16); }).join("");
  }
  function mix(a, b, t) { var x = hx(a), y = hx(b); return rgb([0, 1, 2].map(function (i) { return x[i] + (y[i] - x[i]) * t; })); }
  function lum(h) {
    var c = hx(h).map(function (v) { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); });
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
  }
  function cr(a, b) { var x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); }
  /* fg를 toward 쪽으로 조금씩 옮겨 모든 바탕과의 대비가 min 이상이 되게 한다 */
  function ensure(fg, bgs, min, toward) {
    var t = 0, c = fg;
    while (t <= 1.001) {
      c = mix(fg, toward, t);
      if (bgs.every(function (b) { return cr(c, b) >= min; })) return c;
      t += 0.04;
    }
    return toward;
  }
  function rgba(h, a) { var x = hx(h); return "rgba(" + x[0] + "," + x[1] + "," + x[2] + "," + a + ")"; }
  /* 색 한 벌: 이름, 바탕, 글, 강조, 보조 강조, 형광펜, (선택) {card, bg} → 색 체계(K.tone)를 씌운 결과 */
  function C(name, sheet, ink, accent, accent2, mark, o) {
    o = o || {};
    var dark = lum(sheet) < 0.3;
    var card = o.card || (dark ? mix(sheet, "#ffffff", 0.08) : mix(sheet, ink, 0.05));
    var muted = ensure(mix(ink, sheet, 0.36), [sheet, card], 4.8, ink);
    var line = mix(sheet, ink, dark ? 0.26 : 0.2);
    /* o.on: 강조색 면 위 글자색을 고정(예: 흰색). 면 색은 그 글자와 4.7:1 이상이 되게 더 짙게 내린다 */
    var best = o.on || (cr("#ffffff", accent) >= cr("#14110f", accent) ? "#ffffff" : "#14110f");
    if (cr(best, accent) < 4.7) accent = ensure(accent, [best], 4.7, best === "#ffffff" ? "#000000" : "#ffffff");
    var accentText = ensure(accent, [sheet, card], 4.6, ink);
    var a2 = ensure(accent2, [sheet, card], 4.6, ink);
    var mk = ensure(mark, [ink], 4.7, sheet);
    return {
      name: name,
      vars: K.tone({
        bg: o.bg || sheet, sheet: sheet, ink: ink, muted: muted, line: line, card: card,
        accent: accent, "accent-text": accentText, "accent-ink": best, "accent-soft": rgba(accent, dark ? 0.2 : 0.11),
        accent2: a2, mark: mk
      })
    };
  }
  function base(pals) { return Object.assign({}, pals[0].vars); }

  /* ---------- 모양 도우미: 묶음 안에서만 쓰는 꾸밈(마스크 그림) ---------- */
  var X = "xmlns='http://www.w3.org/2000/svg'";
  function svg(s) { return 'url("data:image/svg+xml,' + encodeURIComponent(s) + '")'; }
  function mask(u, size, rep, pos) {
    return "-webkit-mask-image:" + u + ";mask-image:" + u + ";-webkit-mask-repeat:" + rep + ";mask-repeat:" + rep +
      ";-webkit-mask-size:" + size + ";mask-size:" + size + ";-webkit-mask-position:" + (pos || "center") + ";mask-position:" + (pos || "center") + ";";
  }
  function fill(u) { return mask(u, "100% 100%", "no-repeat"); }
  function one(inner, vb) { return svg("<svg " + X + " viewBox='" + (vb || "0 0 24 24") + "'>" + inner + "</svg>"); }
  function noMask() { return "-webkit-mask:none;mask:none;"; }
  function poly(n, ro, ri) {
    var pts = [], i, r, a;
    for (i = 0; i < n * 2; i++) {
      r = i % 2 ? ri : ro; a = -Math.PI / 2 + i * Math.PI / n;
      pts.push((50 + r * Math.cos(a)).toFixed(1) + "% " + (50 + r * Math.sin(a)).toFixed(1) + "%");
    }
    return "clip-path:polygon(" + pts.join(",") + ");";
  }
  /* 규칙마다 쉼표로 이은 선택자 앞에 모두 "@"를 붙인다 */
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
  /* 묶음 전체에 쓰는 보정. DeckKit 이 정한 겉과 충돌하는 규칙(상자 하나만 꾸밈, 표지 글자색 덮어쓰기)은 뺐다 */
  var SHARED = fix([
    "@ .stack-bar .sb-seg b{background:rgba(0,0,0,.58);color:#fff;border-radius:8px}",
    "@ .act-timer.done,@ ol.mk-notes li b,@ .spot{color:var(--sheet)}",
    "@ .doc-from{color:var(--muted)}@ .doc-text mark sup{color:var(--accent2)}",
    "@ .qa,@ .exp:not(.edit),@ .tip{background:var(--sheet);color:var(--ink);outline:2px solid var(--line)}"
  ]);
  function own(list) { return fix(list); }
  /* 상자 열두 가지(K.BOX) 전부에 같은 규칙을 준다. 일부만 따로 꾸미면 검사가 오류로 잡는다 */
  function boxAll(decl) { return "@ " + K.BOX.join(",@ ") + "{" + decl + "}"; }
  /* 무늬 칸(640 × 900)에 넣을 한 겹: 색 변수 + 그림 가림막(+ 진하기) */
  function cell(color, body, opacity) {
    return "background:var(--" + color + ");" + (opacity ? "opacity:" + opacity + ";" : "") + K.mask(body);
  }

  /* ---------- 그림 조각 ---------- */
  var LEAF_D = "M4 21C3 11 9 3 21 3c0 12-6 18-15 18zM6.4 18.6L16.5 7.8l.9.8L7.3 19.5z";
  var MAPLE_D = "M12 1.5l2.4 4.8 2.6-1.4-.5 4.7 4.2-1.6-1.5 3.3 3.1.9-4.4 3.9.9 1.9-4.6-.6.4 4.2h-2.2l.4-4.2-4.6.6.9-1.9-4.4-3.9 3.1-.9-1.5-3.3 4.2 1.6-.5-4.7 2.6 1.4z";
  var LEAF = fill(one("<path fill-rule='evenodd' d='" + LEAF_D + "'/>"));
  var SF_ARM = "M12 1.5v21M8.2 4.6L12 8l3.8-3.4M8.2 19.4L12 16l3.8 3.4";
  var SF_INNER = "<g stroke='#000' stroke-width='1.7' stroke-linecap='round' stroke-linejoin='round' fill='none'><path d='" + SF_ARM + "'/><path transform='rotate(60 12 12)' d='" + SF_ARM + "'/><path transform='rotate(120 12 12)' d='" + SF_ARM + "'/></g>";
  var SNOW = fill(one(SF_INNER));
  function cluster(w, h, list, d, evenodd) {
    return svg("<svg " + X + " viewBox='0 0 " + w + " " + h + "'>" + list.map(function (l) {
      return "<path" + (evenodd ? " fill-rule='evenodd'" : "") + " transform='translate(" + l[0] + " " + l[1] + ") rotate(" + l[3] + ") scale(" + (l[2] / 24) + ") translate(-12 -12)' d='" + d + "'/>";
    }).join("") + "</svg>");
  }
  function clusterMask(w, h, list, d, evenodd) { return mask(cluster(w, h, list, d, evenodd), "100% 100%", "no-repeat"); }

  /* 무늬 칸(640 × 900)용 도형 경로 */
  function leafPaths(list, d, evenodd) {
    return list.map(function (l) {
      return "<path" + (evenodd ? " fill-rule='evenodd'" : "") + " transform='translate(" + l[0] + " " + l[1] + ") rotate(" + l[3] + ") scale(" + (l[2] / 24) + ") translate(-12 -12)' d='" + d + "'/>";
    }).join("");
  }
  function rectD(x, y, w, h) { return "M" + x + " " + y + "H" + (x + w) + "V" + (y + h) + "H" + x + "Z"; }
  function circD(cx, cy, r) { return "M" + (cx - r) + " " + cy + "a" + r + " " + r + " 0 1 0 " + (2 * r) + " 0a" + r + " " + r + " 0 1 0 " + (-2 * r) + " 0Z"; }
  function starD(cx, cy, ro, ri, n) {
    var s = "", i, r, a;
    for (i = 0; i < n * 2; i++) {
      r = i % 2 ? ri : ro; a = -Math.PI / 2 + i * Math.PI / n;
      s += (i ? "L" : "M") + (cx + r * Math.cos(a)).toFixed(1) + " " + (cy + r * Math.sin(a)).toFixed(1);
    }
    return s + "Z";
  }
  /* 눈 결정 선 그림: 가지 여섯 개와 양쪽 잔가지 */
  function snowD(cx, cy, r) {
    var d = "", i, a, q, k;
    for (i = 0; i < 6; i++) {
      a = -Math.PI / 2 + i * Math.PI / 3;
      d += "M" + cx + " " + cy + "L" + (cx + r * Math.cos(a)).toFixed(1) + " " + (cy + r * Math.sin(a)).toFixed(1);
      q = [cx + r * 0.6 * Math.cos(a), cy + r * 0.6 * Math.sin(a)];
      for (k = -1; k <= 1; k += 2) {
        d += "M" + q[0].toFixed(1) + " " + q[1].toFixed(1) + "L" + (q[0] + r * 0.32 * Math.cos(a + k * Math.PI / 4)).toFixed(1) + " " + (q[1] + r * 0.32 * Math.sin(a + k * Math.PI / 4)).toFixed(1);
      }
    }
    return d;
  }
  /* 뜨개 코(V) 격자 */
  function stitchD(x0, y0, w, h, sx, sy) {
    var d = "", x, y;
    for (y = y0; y < y0 + h; y += sy) {
      for (x = x0; x < x0 + w; x += sx) d += "M" + x + " " + y + "l" + (sx / 2) + " " + (sy * 0.7) + "l" + (sx / 2) + " " + (-sy * 0.7);
    }
    return d;
  }
  function archD(x0, x1, top, bottom) {
    var rr = (x1 - x0) / 2, cy = top + rr;
    return "M" + x0 + " " + bottom + "V" + cy + "A" + rr + " " + rr + " 0 0 1 " + x1 + " " + cy + "V" + bottom;
  }
  function strokeEl(d, sw) { return "<path d='" + d + "' fill='none' stroke='#000' stroke-width='" + sw + "' stroke-linecap='round' stroke-linejoin='round'/>"; }
  function fillEl(d, rule) { return "<path d='" + d + "'" + (rule ? " fill-rule='" + rule + "'" : "") + "/>"; }
  /* 졸업 인장: 고리 + 가운데 별 */
  function sealBody(cx, cy) { return fillEl(circD(cx, cy, 170) + circD(cx, cy, 130), "evenodd") + fillEl(starD(cx, cy, 100, 42, 5)); }
  /* 졸업 인장 리본 꼬리 두 가닥 */
  var TAILS_D = "M340 600H390V820L365 796L340 820Z" + "M450 600H500V820L475 796L450 820Z";
  /* 사진 한 장: 액자(바탕색 칸)와 사진 면(강조색 산·해) 두 겹을 같은 자리에 만든다 */
  function polaroid(x, y, w, h, rot) {
    var m = 22, bottom = 78, px = x + m, py = y + m, pw = w - 2 * m, ph = h - m - bottom, c = "<g transform='rotate(" + rot + " " + (x + w / 2) + " " + (y + h / 2) + ")'>";
    var frame = "<path fill-rule='evenodd' d='" + rectD(x, y, w, h) + rectD(px, py, pw, ph) + "'/>";
    var photo = "<path d='M" + px + " " + (py + ph) + "L" + (px + pw * 0.3) + " " + (py + ph * 0.45) + "L" + (px + pw * 0.55) + " " + (py + ph * 0.7) + "L" + (px + pw * 0.8) + " " + (py + ph * 0.25) + "L" + (px + pw) + " " + (py + ph * 0.5) + "V" + (py + ph) + "Z'/>" +
      "<circle cx='" + (px + pw * 0.78) + "' cy='" + (py + ph * 0.2) + "' r='" + (pw * 0.1) + "'/>";
    return { frame: c + frame + "</g>", photo: c + photo + "</g>" };
  }

  /* =================================================================
     가을 1 · 낙엽 모서리: 낙엽 무리가 네 모서리에 쌓이고, 상자는 잎사귀처럼 둥근 면 (올린 면 · 핵심 띠 강조색)
     ================================================================= */
  var A1_PALS = [
    C("단풍 주황", "#fbf3e6", "#3a2214", "#b4440f", "#6b7d1f", "#ffd98a"),
    C("은행 노랑", "#fff9e3", "#3b3010", "#a8740a", "#a33a1d", "#ffe27a", { on: "#ffffff" }),
    C("밤나무", "#f4ebe0", "#2d1d14", "#7a3b1d", "#b5651d", "#f0cf9a"),
    C("갈대 올리브", "#f6f4e4", "#2a2c14", "#5f6b1c", "#b0481a", "#e3ec9a"),
    C("와인 낙엽", "#fbf0ee", "#3a1620", "#8e2a3a", "#b8751a", "#f6cdd2"),
    C("감 주홍", "#fff5ea", "#3b2012", "#d1481b", "#5a6b2a", "#ffd2a3"),
    C("저녁 숲", "#1f2616", "#f5efd9", "#e8a33b", "#e8795a", "#5a4a1c"),
    C("밤 단풍", "#2a1a14", "#fbeadd", "#f08a4b", "#e9c46a", "#6a3a1e"),
    C("가을 하늘", "#eef3f1", "#1c2f33", "#1f6f78", "#c4531d", "#cfe8e2"),
    C("도토리", "#efe3d0", "#2b1c10", "#8a5a2b", "#3f6b43", "#e7cf9f")
  ];
  var A1_TL = clusterMask(100, 230, [[22, 36, 92, 205], [78, 104, 66, 140], [14, 170, 78, 330], [86, 24, 46, 95], [60, 206, 44, 20]], LEAF_D, true);
  var A1_BR = clusterMask(100, 230, [[80, 194, 92, 25], [26, 126, 66, 320], [86, 60, 78, 150], [14, 206, 46, 275], [44, 22, 44, 200]], LEAF_D, true);
  var A1_TILE = mask(svg("<svg " + X + " viewBox='0 0 40 26'><path fill-rule='evenodd' transform='translate(13 13) rotate(-35) scale(.9) translate(-12 -12)' d='" + LEAF_D + "'/></svg>"), "40px 26px", "repeat-x", "left center");
  var A1_COVER_A = leafPaths([[470, 120, 300, 200], [600, 380, 220, 150], [330, 330, 170, 310], [500, 600, 260, 20], [230, 760, 180, 100], [600, 830, 200, 250], [360, 40, 120, 70]], MAPLE_D, false);
  var A1_COVER_B = leafPaths([[560, 230, 150, 20], [380, 520, 130, 200], [580, 690, 120, 330], [290, 880, 150, 40], [440, 330, 90, 120]], LEAF_D, true);
  var A1_SEC_BIG = leafPaths([[330, 430, 760, 120]], MAPLE_D, false);
  var A1_SEC_SMALL = leafPaths([[120, 160, 110, 200], [420, 260, 80, 300], [240, 720, 120, 40], [520, 800, 100, 120]], LEAF_D, true);
  var A1_FIN_A = leafPaths([[330, 260, 320, 200], [220, 620, 180, 60], [520, 720, 240, 260], [420, 120, 110, 40]], MAPLE_D, false);
  var A1_FIN_B = leafPaths([[120, 120, 100, 210], [480, 480, 80, 150], [260, 860, 110, 300]], LEAF_D, true);

  F.push({
    id: "fm-autumn-1", pack: "09", sub: "autumn",
    name: "낙엽 모서리", desc: "모서리마다 낙엽이 쌓이고 카드는 잎사귀처럼 둥근 가을 지면. 계절·자연·관찰 수업에 어울립니다.",
    fonts: { display: "kopubbatang", body: "pretendard" }, titleWeight: 700, radius: 24,
    vars: base(A1_PALS),
    css: SHARED.concat(own([
      "@ .deco::before{content:'';position:absolute;left:0;top:0;width:86px;height:230px;background:var(--accent);" + A1_TL + "}",
      "@ .deco::after{content:'';position:absolute;right:0;bottom:0;width:86px;height:230px;background:var(--accent2);" + A1_BR + "}",
      "@ .eyebrow::before{content:'';flex:none;width:30px;height:30px;background:var(--accent2);" + LEAF + "}",
      "@ .title::after{content:'';display:block;margin-top:14px;width:240px;height:26px;background:var(--accent2);" + A1_TILE + "}",
      "@ ul.pts li::before{width:24px;height:24px;border-radius:0;top:.42em;left:2px;background:var(--accent2);rotate:-25deg;" + LEAF + "}",
      "@ .side.right ul.pts li::before{background:var(--accent)}",
      "@ .num{border-top-width:0;border-bottom:5px solid var(--accent)}",
      "@ .tline .row{border-top:0;border-bottom:2px dotted var(--muted)}",
      "@ .tbl thead th:first-child{border-radius:24px 0 0 0}@ .tbl thead th:last-child{border-radius:0 24px 0 0}",
      "@ .opt,@ .ord{border-radius:24px}@ .key:not(.key-line){border-radius:24px}",
      "@ .foot .prog{background:var(--accent2)}"
    ])).concat(
      K.skin({ surface: "raised", band: "solid" }),
      [ boxAll("border-radius:24px") ],
      K.cover(), K.panel("cover", cell("accent", A1_COVER_A), cell("accent2", A1_COVER_B)),
      K.section(), K.panel("section", cell("accent-ink", A1_SEC_BIG, 0.2), cell("pop", A1_SEC_SMALL, 0.6)),
      K.finale(), K.panel("finale", cell("accent", A1_FIN_A), cell("accent2", A1_FIN_B))
    ),
    palettes: A1_PALS
  });

  /* =================================================================
     가을 2 · 책갈피: 책등 띠와 늘어진 책갈피 리본, 괘선 종이 (괘선 면)
     ================================================================= */
  var A2_PALS = [
    C("고서 갈색", "#f6efdf", "#2e2114", "#7b3f1e", "#a8321f", "#f1d9a0"),
    C("와인 리본", "#faf3ee", "#2f1a1c", "#6e1f2f", "#b8872b", "#f2d5cf"),
    C("숲 서가", "#f1f3e8", "#1d2a1e", "#2f5a3a", "#b5532b", "#d9e8b0"),
    C("남색 표지", "#f3f1ea", "#1a2238", "#24396b", "#c4572a", "#cfd9f2"),
    C("겨자 노트", "#fbf4d9", "#33280d", "#8a6508", "#9c3a22", "#f6dc7a"),
    C("고동 가죽", "#ede0cf", "#2a1a10", "#6b3a1a", "#2e6a5c", "#e8c79a"),
    C("밤 서재", "#1e1914", "#f3e8d5", "#e0a85a", "#e8705a", "#5b4524"),
    C("자주 저녁", "#241621", "#f7e7ef", "#e59ab8", "#f0b34f", "#5c2c4a"),
    C("회청 도서관", "#eef0f0", "#1f2a30", "#3c5a66", "#b04a2a", "#cfe0e6"),
    C("올리브 책등", "#f0efdc", "#26280f", "#5c6118", "#a9441c", "#e0e39a")
  ];
  var RIBBON = "clip-path:polygon(0 0,100% 0,100% 100%,50% 80%,0 100%);";
  var A2_SPINE = "linear-gradient(90deg,transparent 0 40px,rgba(0,0,0,.28) 40px 44px) 0 0/44px 100% no-repeat,repeating-linear-gradient(180deg,transparent 0 118px,rgba(255,255,255,.35) 118px 122px,transparent 122px 128px) 0 0/40px 100% no-repeat,linear-gradient(var(--accent),var(--accent)) 0 0/44px 100% no-repeat";
  /* 리본 한 가닥(끝이 갈라진 모양)과 괘선 묶음 */
  function ribbonD(x, top, w, h) { return "M" + x + " " + top + "H" + (x + w) + "V" + (top + h) + "L" + (x + w / 2) + " " + (top + h * 0.9) + "L" + x + " " + (top + h) + "Z"; }
  function rulesD(x, y, w, n, gap) { var d = "", i; for (i = 0; i < n; i++) d += rectD(x, y + i * gap, w, 2); return d; }
  var A2_SPINES_D = (function () {
    var d = "", hs = [520, 700, 430, 640, 560, 740, 480], i;
    for (i = 0; i < hs.length; i++) d += rectD(70 + i * 70, 900 - hs[i], 46, hs[i]);
    return d;
  })();

  F.push({
    id: "fm-autumn-2", pack: "09", sub: "autumn",
    name: "책갈피", desc: "책등 띠와 늘어진 책갈피 리본, 괘선 종이 위에 놓인 글. 독서·글쓰기·국어 수업에 어울립니다.",
    fonts: { display: "hahmlet", body: "noto" }, titleWeight: 700, radius: 4,
    vars: base(A2_PALS),
    css: SHARED.concat(own([
      "@ .deco{background:" + A2_SPINE + "}",
      "@ .deco::before{content:'';position:absolute;right:46px;top:0;width:54px;height:200px;background:linear-gradient(90deg,transparent 0 24px,rgba(255,255,255,.4) 24px 26px,transparent 26px),var(--accent2);" + RIBBON + "filter:drop-shadow(0 4px 4px rgba(0,0,0,.3))}",
      "@ .deco::after{content:'';position:absolute;left:44px;top:0;bottom:0;width:6px;background:linear-gradient(90deg,rgba(0,0,0,.22),transparent)}",
      "@ .eyebrow{letter-spacing:.06em}",
      "@ .title::after{content:'';display:block;margin-top:14px;width:150px;height:22px;background:var(--accent2);" + RIBBON + "}",
      "@ ul.pts li::before{left:6px;top:.28em;width:16px;height:30px;border-radius:0;background:var(--accent2);" + RIBBON + "}",
      "@ .tline{border-left:3px solid var(--accent)}@ .tline .row{border-top:0;border-bottom:1px solid var(--line)}",
      "@ .num{border-top:0;border-left:8px solid var(--ink)}@ .num:first-child,@ .num.hl{border-left-color:var(--accent2)}",
      "@ .tbl thead th{border-radius:0!important}@ .opt,@ .ord{border-radius:4px}",
      "@ .foot::before{height:2px;background:var(--ink);opacity:.5}@ .foot .prog{height:5px;background:var(--accent2)}"
    ])).concat(
      K.skin({ surface: "rule", band: "soft" }),
      [ boxAll("border-radius:4px;border-top:3px solid var(--accent)") ],
      K.cover(), K.panel("cover", cell("accent2", fillEl(ribbonD(430, 0, 80, 600))), cell("accent", fillEl(rulesD(60, 120, 500, 12, 40)), 0.35)),
      K.section(), K.panel("section", cell("accent-ink", fillEl(A2_SPINES_D), 0.25), cell("pop", fillEl(ribbonD(420, 0, 60, 420)))),
      K.finale(), K.panel("finale", cell("accent2", fillEl(ribbonD(280, 0, 80, 640))), cell("accent", fillEl(rulesD(60, 160, 500, 10, 44)), 0.35))
    ),
    palettes: A2_PALS
  });

  /* =================================================================
     가을 3 · 크래프트: 포장지 질감, 점선 둘레, 구멍 뚫린 라벨 같은 상자 (눌린 그림자 · 옅은 띠)
     ================================================================= */
  var A3_PALS = [
    C("크래프트", "#dcc19a", "#33200f", "#7a3b12", "#3f5b2e", "#f4e3b6", { card: "#f5e8cf" }),
    C("연한 종이", "#e8d5b5", "#2f2010", "#8a4a1e", "#2f5d6a", "#fbefc8", { card: "#f9f0dd" }),
    C("짙은 갈색", "#c9a77c", "#2a1a0c", "#5e2d0e", "#1f4f3b", "#ffe9b0", { card: "#f2e2c4" }),
    C("회갈색 종이", "#d8cfc0", "#2b2620", "#5a4a38", "#a2452a", "#f2e8d2", { card: "#f1ece2" }),
    C("붉은 도장", "#e2c7a4", "#301c10", "#9a2f1a", "#2d5a4f", "#ffe2b8", { card: "#f7ebd6" }),
    C("올리브 포장", "#cfc9a0", "#262712", "#4f5a17", "#9b3d1e", "#eef0b8", { card: "#ecebd0" }),
    C("남색 끈", "#d9c8ac", "#1f2433", "#26407a", "#a54a1f", "#f6e8c8", { card: "#f4ead6" }),
    C("검은 포장지", "#2b2118", "#f2e3cc", "#e3a45a", "#d97a55", "#5c4426", { card: "#3a2d21" }),
    C("먹지 숲", "#1f2a22", "#eee6cf", "#d6b45c", "#e58a62", "#4b4a22", { card: "#2b3a2e" }),
    C("분홍 포장", "#e9cdbb", "#3a2018", "#a2402e", "#3d6652", "#fde3c9", { card: "#f8e7da" })
  ];
  var A3_TEX = "radial-gradient(rgba(0,0,0,.09) 1px,transparent 1.6px) 0 0/23px 29px,radial-gradient(rgba(255,255,255,.08) 1px,transparent 1.6px) 11px 14px/31px 19px," +
    "repeating-linear-gradient(97deg,rgba(0,0,0,.035) 0 1px,transparent 1px 6px),repeating-linear-gradient(7deg,rgba(255,255,255,.06) 0 1px,transparent 1px 9px)";
  var A3_RING_D = circD(320, 380, 230) + circD(320, 380, 196);
  var A3_TAG_D = rectD(110, 560, 420, 240) + circD(320, 600, 22);

  F.push({
    id: "fm-autumn-3", pack: "09", sub: "autumn",
    name: "크래프트", desc: "포장지 질감에 점선 둘레, 구멍 뚫린 라벨처럼 보이는 상자. 만들기·체험·가을 활동 수업에 어울립니다.",
    fonts: { display: "singleday", body: "pretendard" }, titleWeight: 400, radius: 12,
    vars: base(A3_PALS),
    css: SHARED.concat(own([
      "@ .deco{background:" + A3_TEX + "}",
      "@ .deco::before{content:'';position:absolute;inset:22px;border:3px dashed var(--ink);opacity:.4;border-radius:16px}",
      "@ .eyebrow{letter-spacing:.08em}@ .eyebrow::before{content:'';flex:none;width:16px;height:16px;border-radius:50%;border:4px solid var(--accent)}",
      "@ .title::after{content:'';display:block;margin-top:14px;width:300px;height:0;border-top:4px dashed var(--ink);opacity:.5}",
      "@ ul.pts li::before{width:20px;height:20px;border-radius:50%;background:transparent;border:5px solid var(--accent);top:.5em;left:2px}",
      "@ .side.right ul.pts li::before{background:transparent;border-color:var(--accent2)}",
      "@ .opt,@ .ord{background:var(--card);border:2px dashed var(--ink);border-radius:12px}",
      "@ .num{border-top:6px dashed var(--ink)}@ .num:first-child,@ .num.hl{border-color:var(--accent2)}",
      "@ .tline .row{border-top:2px dashed var(--line)}",
      "@ .key:not(.key-line){border:3px dashed var(--ink);border-radius:12px}",
      "@ .foot::before{height:0;border-top:3px dashed var(--ink);opacity:.4;background:transparent}@ .foot .prog{height:5px;background:var(--accent);bottom:-12px}"
    ])).concat(
      K.skin({ surface: "pop", band: "soft" }),
      [ boxAll("border-radius:12px;outline:2px dashed var(--line);outline-offset:-10px") ],
      K.cover(), K.panel("cover", cell("accent", fillEl(A3_RING_D, "evenodd"), 0.85), cell("accent2", fillEl(A3_TAG_D, "evenodd"))),
      K.section(), K.panel("section", cell("accent-ink", strokeEl(rectD(60, 60, 520, 780), 6).replace("fill='none'", "fill='none' stroke-dasharray='24 16'"), 0.25), cell("pop", fillEl(circD(320, 450, 120)))),
      K.finale(), K.panel("finale", cell("accent", fillEl(A3_RING_D, "evenodd"), 0.6), cell("accent2", fillEl(A3_TAG_D, "evenodd")))
    ),
    palettes: A3_PALS
  });

  /* =================================================================
     겨울 1 · 눈 결정: 얼음빛 지면에 눈 결정 무늬 (올린 면 · 옅은 띠)
     ================================================================= */
  var W1_PALS = [
    C("얼음 파랑", "#f1f7fc", "#14283d", "#1f5f9e", "#b14a2c", "#cfe6f7"),
    C("눈밤", "#10213a", "#eef6ff", "#8ec9ff", "#ffb39a", "#1f4a7a"),
    C("은빛", "#f4f5f7", "#202833", "#4a5d78", "#a8402a", "#dfe5ee"),
    C("청록 설원", "#eef8f6", "#11302e", "#12766f", "#b3472a", "#c4ece6"),
    C("라벤더 눈", "#f5f2fc", "#231a40", "#5a43b0", "#b24578", "#ddd3f7"),
    C("북극 밤", "#0d2a30", "#e9fbfb", "#6fe0e6", "#ffb88a", "#1d5560"),
    C("분홍 눈송이", "#fdf3f6", "#3a1a28", "#b03466", "#2f6fa8", "#f8d3e0"),
    C("깊은 남색", "#0c1530", "#eaf0ff", "#7ea6ff", "#ffd27a", "#243a7a"),
    C("솔잎 겨울", "#eff5ef", "#172a1c", "#2f6a43", "#b5432a", "#cde6d2"),
    C("석판 파랑", "#1f2a37", "#f1f5f9", "#9cc4e8", "#f2a679", "#35506d")
  ];
  var W1_TILE = mask(svg("<svg " + X + " viewBox='0 0 180 180'><g transform='translate(34 36) scale(2.4)'>" + SF_INNER + "</g><g transform='translate(122 112) scale(1.5)'>" + SF_INNER + "</g><g transform='translate(130 20) scale(.8)'>" + SF_INNER + "</g></svg>"), "180px 180px", "repeat", "0 0");
  var W1_RULE = mask(svg("<svg " + X + " viewBox='0 0 400 30'><rect x='38' y='14' width='362' height='2.4'/><g transform='translate(0 0) scale(1.25)'>" + SF_INNER + "</g></svg>"), "100% 100%", "no-repeat");

  F.push({
    id: "fm-winter-1", pack: "09", sub: "winter",
    name: "눈 결정", desc: "얼음빛 지면에 눈 결정 무늬가 깔리고 제목 밑에는 눈 결정 괘선. 겨울 과학·절기·계절 수업에 어울립니다.",
    fonts: { display: "wanted", body: "suit" }, titleWeight: 800, radius: 4,
    vars: base(W1_PALS),
    css: SHARED.concat(own([
      "@ .deco::before{content:'';position:absolute;inset:0;background:var(--accent);opacity:.085;" + W1_TILE + "}",
      "@ .deco::after{content:'';position:absolute;right:-50px;top:-40px;width:150px;height:150px;background:var(--accent);opacity:.3;" + SNOW + "}",
      "@ .slide::before{content:'';position:absolute;left:-50px;bottom:-40px;width:150px;height:150px;background:var(--accent2);opacity:.22;z-index:1;pointer-events:none;" + SNOW + "}",
      "@ .t-cover .slide::before,@ .t-section .slide::before,@ .t-finale .slide::before{display:none}",
      "@ .eyebrow::before{content:'';flex:none;width:30px;height:30px;background:var(--accent);" + SNOW + "}",
      "@ .title::after{content:'';display:block;margin-top:12px;width:520px;height:30px;background:var(--accent);" + W1_RULE + "}",
      "@ ul.pts li::before{width:26px;height:26px;border-radius:0;top:.38em;left:2px;background:var(--accent);" + SNOW + "}",
      "@ .side.right ul.pts li::before{background:var(--accent2)}",
      "@ .num{border-top:0;border-bottom:4px solid var(--accent)}@ .num:first-child,@ .num.hl{border-color:var(--accent2)}",
      "@ .tline .row{border-top:0;border-bottom:2px solid var(--line)}",
      "@ .tbl thead th{border-radius:0!important}",
      "@ .foot::before{background:var(--line)}@ .foot .prog{background:var(--accent)}"
    ])).concat(
      K.skin({ surface: "raised", band: "soft" }),
      [ boxAll("border-radius:4px") ],
      K.cover(), K.panel("cover", cell("accent", strokeEl(snowD(320, 430, 250), 26), 0.9), cell("accent2", strokeEl(snowD(70, 120, 60), 10) + strokeEl(snowD(560, 790, 80), 10) + strokeEl(snowD(520, 140, 40), 8), 0.6)),
      K.section(), K.panel("section", cell("accent-ink", strokeEl(snowD(330, 450, 380), 24), 0.22), cell("pop", strokeEl(snowD(560, 200, 70), 8) + strokeEl(snowD(150, 760, 90), 10), 0.6)),
      K.finale(), K.panel("finale", cell("accent", strokeEl(snowD(320, 660, 210), 24), 0.35), cell("accent2", fillEl(circD(120, 140, 14) + circD(520, 240, 10) + circD(300, 820, 18) + circD(560, 640, 12))))
    ),
    palettes: W1_PALS
  });

  /* =================================================================
     겨울 2 · 니트 띠: 뜨개 코 격자 무늬, 골지 윗단 상자, 털실 둥근 무늬 (바깥 선 면)
     ================================================================= */
  var W2_PALS = [
    C("크림 니트", "#f7efe2", "#2d1b18", "#b3261e", "#1f4b7a", "#f3d3a8"),
    C("눈사람", "#f4f6f8", "#1c2a3a", "#2b5f9e", "#c43a2f", "#d6e4f2"),
    C("초록 성탄", "#f4f1e6", "#1c2a1d", "#1f6b3a", "#b3261e", "#d8e8c4"),
    C("오트밀", "#efe6d7", "#2e241a", "#7a5a3a", "#a23b3b", "#e8d6b4"),
    C("자주 목도리", "#f6eef3", "#2e1626", "#8a2a5e", "#2f6a6a", "#efcfe0"),
    C("밤 털실", "#172338", "#f4f1ea", "#f27f6b", "#8ec5e8", "#5a3340"),
    C("숯 회색", "#262a30", "#f2f0eb", "#f2c14e", "#7fc8d9", "#5a4c1f"),
    C("하늘 털모자", "#eaf4fa", "#14304a", "#1d6fa5", "#d1553a", "#c7e3f3"),
    C("노랑 장갑", "#fcf6dc", "#35290c", "#a87400", "#276a8a", "#f5de8a", { on: "#ffffff" }),
    C("진녹", "#12302a", "#f1efe0", "#e8b44f", "#ee8a7a", "#3d5a2c")
  ];
  function zig(c1, c2, s) {
    var h = s / 2;
    return "repeating-linear-gradient(90deg,rgba(0,0,0,.1) 0 2px,transparent 2px 5px)," +
      "linear-gradient(135deg," + c1 + " 25%,transparent 25%) -" + h + "px 0/" + s + "px " + s + "px," +
      "linear-gradient(225deg," + c1 + " 25%,transparent 25%) -" + h + "px 0/" + s + "px " + s + "px," +
      "linear-gradient(315deg," + c1 + " 25%,transparent 25%) 0 0/" + s + "px " + s + "px," +
      "linear-gradient(45deg," + c1 + " 25%,transparent 25%) 0 0/" + s + "px " + s + "px," + c2;
  }
  var W2_V = mask(one("<path d='M3 3l9 16 9-16' fill='none' stroke='#000' stroke-width='4.5' stroke-linecap='round' stroke-linejoin='round'/>"), "100% 100%", "no-repeat");
  var W2_DASH = mask(svg("<svg " + X + " viewBox='0 0 24 12'><rect x='1' y='1' width='16' height='10' rx='5'/></svg>"), "24px 12px", "repeat-x", "left center");

  F.push({
    id: "fm-winter-2", pack: "09", sub: "winter",
    name: "니트 띠", desc: "위아래에 겨울 털실 무늬 띠를 두르고, 글머리는 뜨개 코, 상자는 골지 윗단을 단 포근한 지면. 겨울 생활·연말 수업에 어울립니다.",
    fonts: { display: "sunflower", body: "pretendard" }, titleWeight: 400, radius: 12,
    vars: base(W2_PALS),
    css: SHARED.concat(own([
      "@ .deco::before{content:'';position:absolute;left:0;right:0;top:0;height:20px;background:" + zig("var(--accent2)", "var(--accent)", 20) + "}",
      "@ .deco::after{content:'';position:absolute;left:0;right:0;bottom:0;height:20px;background:" + zig("var(--accent2)", "var(--accent)", 20) + "}",
      "@ .eyebrow{letter-spacing:.04em}",
      "@ .title::after{content:'';display:block;margin-top:12px;width:min(100%,560px);height:12px;background:var(--accent2);" + W2_DASH + "}",
      "@ ul.pts li::before{width:22px;height:20px;border-radius:0;top:.48em;left:2px;background:var(--accent);" + W2_V + "}",
      "@ .side.right ul.pts li::before{background:var(--accent2)}",
      "@ .num{border-top:7px dashed var(--ink)}@ .num:first-child,@ .num.hl{border-color:var(--accent2)}",
      "@ .tline .row{border-top:3px dotted var(--line)}",
      "@ .opt,@ .ord{border-radius:12px}@ .tbl thead th:first-child{border-radius:12px 0 0 0}@ .tbl thead th:last-child{border-radius:0 12px 0 0}",
      "@ .foot::before{height:4px;background:repeating-linear-gradient(90deg,var(--line) 0 12px,transparent 12px 18px)}@ .foot .prog{height:4px;background:var(--accent)}",
      "@ .key:not(.key-line){border-radius:12px}"
    ])).concat(
      K.skin({ surface: "outline", band: "solid" }),
      [ boxAll("border-radius:12px;border-top:8px solid var(--accent)") ],
      K.cover(), K.panel("cover", cell("accent", strokeEl(stitchD(0, 0, 640, 900, 64, 56), 7), 0.55), cell("accent2", strokeEl(circD(430, 560, 150), 26) + strokeEl(circD(430, 560, 60), 12))),
      K.section(), K.panel("section", cell("accent-ink", strokeEl(stitchD(20, 20, 600, 860, 64, 56), 6), 0.25), cell("pop", strokeEl(circD(330, 460, 150), 22), 0.7)),
      K.finale(), K.panel("finale", cell("accent", strokeEl(stitchD(0, 0, 640, 900, 64, 56), 7), 0.4), cell("accent2", strokeEl(circD(300, 600, 120), 22)))
    ),
    palettes: W2_PALS
  });

  /* =================================================================
     겨울 3 · 성에 창: 서리 낀 유리창, 아치 창틀 무늬, 괘선 면 (조용한 여백형)
     ================================================================= */
  var W3_PALS = [
    C("한밤 창", "#0e1c2f", "#eaf3ff", "#9fd0ff", "#ffc89a", "#234a78"),
    C("새벽 보라", "#1c1630", "#f3eeff", "#c4b0ff", "#ffb7c8", "#4a3a82"),
    C("청록 서리", "#0b2a2f", "#e6fbfb", "#7fe3e0", "#ffc59a", "#1f5a5e"),
    C("먹빛 유리", "#17181d", "#f1f3f6", "#b8c7dd", "#f2a67a", "#38485e"),
    C("눈 덮인 숲", "#10261c", "#eaf6ee", "#9bdcb4", "#ffbf8a", "#25583a"),
    C("장밋빛 노을", "#2a1520", "#fdeef2", "#ff9fb8", "#ffd08a", "#6a2c44"),
    C("아침 서리", "#eaf2f8", "#14263a", "#2a6ba8", "#b5472a", "#cfe3f2"),
    C("하얀 창", "#f6f9fb", "#1b2733", "#3a6e91", "#b04a33", "#dbe9f1"),
    C("새벽 연보라", "#f1eef8", "#241a3d", "#5e47a8", "#b0446e", "#ddd5f1"),
    C("겨울 호수", "#0a2236", "#e8f4fc", "#6cc0f0", "#ffbf94", "#1c5278")
  ];
  var W3_SPECK = "radial-gradient(var(--accent) 1px,transparent 1.8px) 0 0/19px 23px,radial-gradient(var(--accent) .8px,transparent 1.4px) 9px 11px/13px 17px";
  var W3_FROST = mask("radial-gradient(circle at 0 0,#000,transparent 380px),radial-gradient(circle at 100% 0,#000,transparent 380px),radial-gradient(circle at 0 100%,#000,transparent 380px),radial-gradient(circle at 100% 100%,#000,transparent 380px)", "100% 100%", "no-repeat");

  F.push({
    id: "fm-winter-3", pack: "09", sub: "winter",
    name: "성에 창", desc: "서리 낀 유리창에 아치 창틀 무늬, 상자는 위 선만 남긴 여백형. 조용한 겨울 이야기·독서·시 수업에 어울립니다.",
    fonts: { display: "plex", body: "plex" }, titleWeight: 700, radius: 12,
    vars: base(W3_PALS),
    css: SHARED.concat(own([
      "@ .deco::before{content:'';position:absolute;inset:16px;border:10px solid var(--line);box-shadow:inset 0 0 0 2px var(--line),0 0 0 2px var(--line);opacity:.8}",
      "@ .deco::after{content:'';position:absolute;inset:0;background:" + W3_SPECK + ";opacity:.55;" + W3_FROST + "}",
      "@ .eyebrow::before{content:'';flex:none;width:12px;height:12px;background:var(--accent);rotate:45deg}",
      "@ ul.pts li::before{width:12px;height:12px;border-radius:0;top:.62em;left:6px;background:var(--accent);rotate:45deg;box-shadow:0 0 0 4px var(--accent-soft)}",
      "@ .side.right ul.pts li::before{background:var(--accent2)}",
      "@ .num{border-top:0;border-bottom:3px solid var(--accent)}@ .num:first-child,@ .num.hl{border-color:var(--accent2)}",
      "@ .tline .row{border-top:0;border-bottom:1px solid var(--line)}",
      "@ .opt,@ .ord{border-radius:12px}",
      "@ .foot::before{background:var(--line)}@ .foot .prog{background:var(--accent)}"
    ])).concat(
      K.skin({ surface: "rule", band: "soft" }),
      [ boxAll("border-radius:12px;border-top:2px solid var(--accent)") ],
      K.cover(), K.panel("cover", cell("accent", strokeEl(archD(120, 520, 200, 860), 16) + strokeEl("M320 200V860M120 520H520", 10), 0.85), cell("accent", fillEl(archD(120, 520, 200, 860) + "Z"), 0.12)),
      K.section(), K.panel("section", cell("accent-ink", strokeEl(archD(90, 550, 140, 860), 14), 0.45), cell("accent-ink", fillEl(archD(90, 550, 140, 860) + "Z"), 0.12)),
      K.finale(), K.panel("finale", cell("accent", strokeEl(archD(160, 480, 260, 860), 12), 0.7), cell("accent", fillEl(archD(160, 480, 260, 860) + "Z"), 0.1))
    ),
    palettes: W3_PALS
  });

  /* =================================================================
     졸업 1 · 상장: 겹줄 테두리, 제목 밑 금빛 장식, 인장 (테두리 선 면 · 옅은 띠 대신 강조색 띠)
     ================================================================= */
  var G1_PALS = [
    C("크림 금테", "#fbf6e6", "#26211a", "#a0781a", "#8c2a22", "#f4e0a2", { on: "#ffffff" }),
    C("흰 종이 남색", "#fdfdfb", "#141c33", "#1c2f6b", "#a37a16", "#d9e1f7", { on: "#ffffff" }),
    C("자주 인장", "#fbf3f4", "#2c1620", "#7e1d3a", "#a37a16", "#f0d3da", { on: "#ffffff" }),
    C("초록 졸업", "#f4f8ef", "#14281a", "#1f5a35", "#a37a16", "#d7ead0", { on: "#ffffff" }),
    C("검정 금박", "#17151a", "#f5efe0", "#e0b94f", "#e8806a", "#5a481a", { on: "#ffffff" }),
    C("진남 금박", "#0f1c3b", "#f5f1e2", "#e8c15a", "#ff9a85", "#3a4a7d", { on: "#ffffff" }),
    C("하늘 수료", "#eef5fb", "#112a44", "#1d5fa6", "#b5832a", "#cfe3f6", { on: "#ffffff" }),
    C("분홍 장미", "#fff3f1", "#3a1c1c", "#b03a3a", "#7a5a12", "#f8d6cf", { on: "#ffffff" }),
    C("고동 양피지", "#efe3c8", "#2b1d0f", "#6e4318", "#8f2c22", "#e8cf93", { on: "#ffffff" }),
    C("은회색", "#f1f2f4", "#1e2229", "#44546a", "#a8741a", "#d9dee6", { on: "#ffffff" })
  ];
  var G1_ORN = mask(svg("<svg " + X + " viewBox='0 0 420 22'><rect x='0' y='10' width='170' height='2'/><rect x='250' y='10' width='170' height='2'/><path d='M210 1l9 10-9 10-9-10z'/><circle cx='186' cy='11' r='3'/><circle cx='234' cy='11' r='3'/></svg>"), "100% 100%", "no-repeat");
  var G1_CORNERS = "linear-gradient(var(--accent),var(--accent)) 20px 20px/30px 30px no-repeat,linear-gradient(var(--accent),var(--accent)) calc(100% - 20px) 20px/30px 30px no-repeat,linear-gradient(var(--accent),var(--accent)) 20px calc(100% - 20px)/30px 30px no-repeat,linear-gradient(var(--accent),var(--accent)) calc(100% - 20px) calc(100% - 20px)/30px 30px no-repeat";
  var G1_TAIL_CELL = fillEl(TAILS_D);
  var G1_FRAME_CELL = "";

  F.push({
    id: "fm-grad-1", pack: "09", sub: "grad",
    name: "상장", desc: "겹줄 테두리와 모서리 장식, 제목 밑 장식과 금빛 인장을 갖춘 상장 지면. 졸업식·수료식·시상 수업에 어울립니다.",
    fonts: { display: "myeongjo", body: "gowunbatang" }, titleWeight: 800, radius: 2,
    vars: base(G1_PALS),
    css: SHARED.concat(own([
      "@ .deco{background:" + G1_CORNERS + "}",
      "@ .slide::before{content:'';position:absolute;inset:22px;border:12px double var(--accent);z-index:1;pointer-events:none}",
      "@ .slide::after{content:'';position:absolute;inset:44px;border:1px solid var(--accent2);z-index:1;pointer-events:none}",
      "@ .eyebrow{letter-spacing:.14em}",
      "@ .title::after{content:'';display:block;margin-top:14px;width:420px;height:22px;background:var(--accent);" + G1_ORN + "}",
      "@ ul.pts li::before{width:14px;height:14px;border-radius:0;top:.62em;left:6px;background:var(--accent);rotate:45deg}",
      "@ .side.right ul.pts li::before{background:var(--accent2)}",
      "@ .num{border-top:0;border-bottom:3px double var(--accent)}@ .num:first-child,@ .num.hl{border-color:var(--accent2)}",
      "@ .tline .row{border-top:0;border-bottom:1px solid var(--accent)}@ .tbl thead th{border-radius:0!important}",
      "@ .foot::before{height:2px;background:var(--accent)}@ .foot .prog{height:5px;background:var(--accent2);border-radius:0}"
    ])).concat(
      K.skin({ surface: "outline", band: "solid" }),
      [ boxAll("border-radius:2px;border-color:var(--accent);outline:1px solid var(--accent);outline-offset:-8px") ],
      K.cover(), K.panel("cover", cell("accent2", sealBody(420, 470)), cell("accent", G1_TAIL_CELL)),
      K.section(), K.panel("section", cell("accent-ink", sealBody(320, 450), 0.3), cell("accent-ink", G1_TAIL_CELL, 0.35)),
      K.finale(), K.panel("finale", cell("accent2", sealBody(420, 470)), cell("accent", G1_TAIL_CELL))
    ),
    palettes: G1_PALS
  });

  /* =================================================================
     졸업 2 · 앨범: 사진 두 장이 겹친 카드 (눌린 그림자 · 옅은 띠), 링 제본 구멍
     ================================================================= */
  var G2_PALS = [
    C("앨범 크림", "#efe6d6", "#2c2218", "#3e6b8f", "#c2553a", "#f3d98b", { card: "#fffaf0" }),
    C("검정 앨범", "#1f1e22", "#f1ede4", "#7fb4d6", "#f2a65a", "#4a4220", { card: "#2d2c32" }),
    C("연분홍", "#fbeff1", "#3a2028", "#c2517a", "#3f7f8f", "#f8d1dc", { card: "#fffafb" }),
    C("초록 숲", "#e8efe1", "#1f2e1c", "#4a8a52", "#c06a2e", "#d6e8b8", { card: "#f8fbf2", on: "#ffffff" }),
    C("하늘 하굣길", "#e6f0f8", "#172c42", "#2e7bc0", "#e07a32", "#c9e1f5", { card: "#f9fcfe" }),
    C("노랑 봄", "#fbf2cf", "#3a2e0a", "#b88400", "#3b7a9a", "#f5df82", { card: "#fffbe8", on: "#ffffff" }),
    C("보라 추억", "#eeeaf7", "#2a2145", "#6b55b8", "#d0603f", "#dcd3f3", { card: "#fcfbff" }),
    C("석양 앨범", "#2a1d24", "#fbeee6", "#ff9a6b", "#f2c35a", "#5e3a2c", { card: "#3a2830" }),
    C("청색 사진", "#17243a", "#eef3fb", "#8cb8ee", "#ffb36b", "#2f4d7a", { card: "#223250" }),
    C("흑백 필름", "#e9e9e7", "#1c1c1c", "#4d4d4d", "#b3402a", "#d6d6d2", { card: "#fafaf8" })
  ];
  var G2_HOLES = "radial-gradient(circle,rgba(0,0,0,.4) 0 9px,var(--line) 10px 12px,transparent 13px) 36px 0/36px 300px repeat-y";
  var G2_PERF = "repeating-linear-gradient(180deg,var(--line) 0 10px,transparent 10px 20px) 90px 0/2px 100% no-repeat";
  var G2_BIG = [polaroid(50, 110, 300, 400, 6), polaroid(330, 330, 290, 400, -5)];
  var G2_SMALL = [polaroid(300, 160, 240, 300, 7), polaroid(360, 440, 220, 280, -8)];
  var G2_FIN = [polaroid(70, 120, 260, 320, -6), polaroid(300, 420, 280, 340, 5)];

  F.push({
    id: "fm-grad-2", pack: "09", sub: "grad",
    name: "졸업 앨범", desc: "링 제본 구멍이 난 앨범 쪽에 사진 카드가 겹쳐 놓인 지면, 손글씨 제목. 추억 돌아보기·학급 사진·졸업 소감 수업에 어울립니다.",
    fonts: { display: "yeonsung", body: "pretendard" }, titleWeight: 400, radius: 4,
    vars: base(G2_PALS),
    css: SHARED.concat(own([
      /* 손글씨 제목 글꼴이 숫자·연도·표에 번지지 않게 본문 글꼴로 */
      "@ .slide .num b,@ .slide .tline .row > b,@ .slide .tbl td,@ .slide .tbl th{font-family:var(--f-body);letter-spacing:0}",
      "@ .deco{background:" + G2_HOLES + "," + G2_PERF + "}",
      "@ .eyebrow{letter-spacing:.05em}@ .eyebrow::before{content:'';flex:none;width:24px;height:24px;background:var(--accent2);" + poly(4, 50, 18) + "}",
      "@ .title::after{content:'';display:block;margin-top:12px;width:280px;height:16px;background:var(--mark)}",
      "@ ul.pts li::before{width:18px;height:18px;border-radius:50%;top:.55em;left:4px;background:var(--accent2);box-shadow:0 0 0 4px var(--card),0 0 0 6px var(--accent2)}",
      "@ .side.right ul.pts li::before{background:var(--accent);box-shadow:0 0 0 4px var(--card),0 0 0 6px var(--accent)}",
      "@ .num{border:0;background:var(--card);box-shadow:0 10px 18px -10px rgba(0,0,0,.45);border-bottom:22px solid var(--card)}",
      "@ .tline .row{border-top:0;border-bottom:2px dotted var(--line)}@ .tbl thead th{border-radius:0!important}@ .opt,@ .ord{border-radius:4px}",
      "@ .foot::before{background:var(--line)}@ .foot .prog{background:var(--accent2)}"
    ])).concat(
      K.skin({ surface: "pop", band: "soft" }),
      [ boxAll("border-radius:4px") ],
      K.cover(), K.panel("cover", cell("card", G2_BIG[0].frame + G2_BIG[1].frame), cell("accent2", G2_BIG[0].photo + G2_BIG[1].photo)),
      K.section(), K.panel("section", cell("card", G2_SMALL[0].frame + G2_SMALL[1].frame), cell("accent2", G2_SMALL[0].photo + G2_SMALL[1].photo)),
      K.finale(), K.panel("finale", cell("card", G2_FIN[0].frame + G2_FIN[1].frame), cell("accent", G2_FIN[0].photo + G2_FIN[1].photo))
    ),
    palettes: G2_PALS
  });

  /* =================================================================
     졸업 3 · 리본 메달: 걸려 있는 메달, 제비 꼬리 리본 제목, 별 모양 글머리 (올린 면 · 강조색 띠)
     ================================================================= */
  var G3_PALS = [
    C("금메달 남색", "#f5f1e4", "#172139", "#1f3a7a", "#b88a12", "#f2dc8b"),
    C("빨간 리본", "#fbf4f1", "#2c1816", "#b3261e", "#1f3f7a", "#f6d2c8"),
    C("초록 월계관", "#f1f6ee", "#15291a", "#23703c", "#b88a12", "#d4eac8"),
    C("보라 메달", "#f4f0fa", "#261a40", "#5b3fa8", "#c2812a", "#ddd2f4"),
    C("하늘 리본", "#eaf4fb", "#11293f", "#1d6fb0", "#d1633a", "#c9e3f5"),
    C("검정 시상대", "#17171c", "#f6f1e3", "#f0c84a", "#ef7f6a", "#5a4a14"),
    C("남색 시상식", "#101a38", "#f4f1e4", "#f2c14e", "#ff8f78", "#36457f"),
    C("분홍 리본", "#fff1f4", "#3a1824", "#c22c5e", "#1f6b80", "#f8cfdb"),
    C("청록 메달", "#ecf6f4", "#112e2c", "#0f7a72", "#c2692a", "#c0e8e2"),
    C("주황 트로피", "#fff4e6", "#35200e", "#c2570c", "#1f5a8a", "#fbd7a4")
  ];
  var SWALLOW = "clip-path:polygon(0 0,100% 0,calc(100% - 26px) 50%,100% 100%,0 100%,26px 50%);";
  var G3_MEDAL = "radial-gradient(circle,var(--accent) 0 30%,transparent 31%),radial-gradient(circle,var(--mark) 0 62%,transparent 63%),var(--accent2)";
  var G3_RIB = "background:linear-gradient(90deg,transparent 0 21px,rgba(255,255,255,.4) 21px 23px,transparent 23px),var(--accent2);";
  var G3_STAR_CELL = fillEl(starD(320, 420, 100, 44, 5));

  F.push({
    id: "fm-grad-3", pack: "09", sub: "grad",
    name: "리본 메달", desc: "모서리에 걸린 메달과 제비 꼬리 리본 제목, 별 모양 글머리가 달린 카드. 시상·칭찬·성취 돌아보기 수업에 어울립니다.",
    fonts: { display: "gasoekone", body: "pretendard" }, titleWeight: 400, radius: 12,
    vars: base(G3_PALS),
    css: SHARED.concat(own([
      "@ .deco::before{content:'';position:absolute;right:28px;top:0;width:44px;height:96px;" + G3_RIB + "clip-path:polygon(0 0,100% 0,100% 100%,50% 82%,0 100%)}",
      "@ .deco::after{content:'';position:absolute;right:20px;top:68px;width:64px;height:64px;border-radius:50%;background:" + G3_MEDAL + ";box-shadow:0 8px 14px -6px rgba(0,0,0,.45)}",
      "@ .eyebrow{letter-spacing:.04em}",
      "@ .title::after{content:'';display:block;margin-top:12px;width:300px;height:28px;background:var(--accent);" + SWALLOW + "}",
      "@ ul.pts li::before{width:24px;height:24px;border-radius:0;top:.38em;left:2px;background:var(--accent2);" + poly(5, 50, 21) + "}",
      "@ .side.right ul.pts li::before{background:var(--accent)}",
      "@ .num{border-top:0;border-left:10px solid var(--accent)}@ .num:first-child,@ .num.hl{border-left-color:var(--accent2)}",
      "@ .tline .row{border-top:0;border-bottom:2px solid var(--line)}@ .opt,@ .ord{border-radius:12px}",
      "@ .foot::before{background:var(--line)}@ .foot .prog{background:var(--accent2)}"
    ])).concat(
      K.skin({ surface: "raised", band: "solid" }),
      [ boxAll("border-radius:12px;border-top:7px solid var(--accent)") ],
      K.cover(), K.panel("cover", cell("accent2", fillEl(circD(320, 420, 190) + circD(320, 420, 150), "evenodd")), cell("accent", fillEl(TAILS_D) + G3_STAR_CELL)),
      K.section(), K.panel("section", cell("accent-ink", fillEl("M640 0H380L640 260Z"), 0.22), cell("mark", fillEl(circD(320, 450, 160) + circD(320, 450, 120), "evenodd") + fillEl(starD(320, 450, 80, 34, 5)))),
      K.finale(), K.panel("finale", cell("accent2", fillEl(circD(420, 440, 190) + circD(420, 440, 150), "evenodd")), cell("accent", fillEl(TAILS_D.replace(/M(\d+) 600/g, "M$1 640").replace(/V820/g, "V860").replace(/L365 796L340 820/, "L365 836L340 860").replace(/L475 796L450 820/, "L475 836L450 860")) + fillEl(starD(420, 440, 100, 44, 5))))
    ),
    palettes: G3_PALS
  });
})(typeof window !== "undefined" ? window : globalThis);

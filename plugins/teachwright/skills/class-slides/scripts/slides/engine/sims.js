/* 움직이는 그림(시뮬레이션) 엔진: 수업 슬라이드 안에서 실제로 움직이고, 교사가 값을 바꿔 가며 설명하는 그림.
   - window.TeachwrightSims 하나만 내보낸다. 외부 라이브러리 없음, ES5 문법.
   - 장면마다 init/step/draw 를 한 벌만 만들고, 같은 draw 를 (1) 살아 있는 캔버스 (2) 정지 SVG(poster) 양쪽에 쓴다.
     poster 는 캔버스 그리기 명령을 SVG 글로 옮겨 적는 작은 "기록 붓"(SvgCtx)으로 만든다.
   - 장면 좌표는 항상 800x500 이고, el 크기에 맞춰 비율을 유지하며 가운데로 맞춘다. 아래 약 50은 조절 막대가 덮는다. */
(function (g) {
  "use strict";

  var W = 800, H = 500, TAU = Math.PI * 2, HP = Math.PI / 2;
  var FONT = "'Malgun Gothic','Apple SD Gothic Neo','Noto Sans KR',sans-serif";
  var DEFPAL = { accent: "#e11d48", accent2: "#2563eb", ink: "#1b2335", card: "#ffffff", sheet: "#fbfaf6", muted: "#6b7280", line: "#d9d6cc" };
  var PALKEYS = ["accent", "accent2", "ink", "card", "sheet", "muted", "line"];
  var POSTERPAL = {};
  PALKEYS.forEach(function (k) { POSTERPAL[k] = "var(--" + k + "," + DEFPAL[k] + ")"; });
  var IMPL = {}, ORDER = [];

  /* ---------- 작은 도구 ---------- */
  function clamp(v, a, b) { return v < a ? a : v > b ? b : v; }
  function lerp(a, b, t) { return a + (b - a) * t; }
  function nrm(a) { a %= TAU; return a < 0 ? a + TAU : a; }
  function smooth(t) { t = clamp(t, 0, 1); return t * t * (3 - 2 * t); }
  function f2(v) { return Math.round(v * 100) / 100; }
  function esc(s) { return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;"); }
  function rng(seed) {
    var s = seed >>> 0;
    return function () { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
  }
  function nice(raw) {
    var p = Math.pow(10, Math.floor(Math.log(raw) / Math.LN10)), m = raw / p;
    return (m <= 1 ? 1 : m <= 2 ? 2 : m <= 2.5 ? 2.5 : m <= 5 ? 5 : 10) * p;
  }
  function fmtNum(v) {
    var r = Math.round(v * 100) / 100, neg = r < 0, s = String(Math.abs(r)), p = s.split(".");
    p[0] = p[0].replace(/\B(?=(\d{3})+(?!\d))/g, ",");
    return (neg ? "-" : "") + p.join(".");
  }
  /* 그림 속 글자 크기: 그리는 쪽은 예전처럼 24로 적고, 실제로는 26으로 그린다(TXT_K).
     판(800×500)이 6열 그림 칸(680)이나 핵심 띠가 있는 장면의 낮은 칸(높이 385)에 맞춰 줄어도 화면에서 20px 이상으로 읽히게 하려는 것이다
     (24 였을 때는 5열 칸에서 16.8px). 큰 글자(30 이상)는 그대로 둔다. 줄 사이·글 상자 크기도 같은 배율을 쓴다(lh · fs) */
  var TXT_K = 26 / 24, TXT_BIG = 30;
  /* 칸 맞춤(실제 AI 평가 M3: 좁거나 낮은 칸에서 그림 속 글자가 장면 px 12까지 줄었다).
     BOOST = 지금 그리는 칸에서 보통 글자가 화면에서 TEXT_FLOOR(장면 px) 이상이 되게 곱하는 배율. 글 상자·줄 사이도 같은 배율을 쓴다(tw · lh).
       글자를 키워도 그림 속 글이 서로 겹치지 않는 것을 눈으로 확인한 그림만 키운다: 그림마다 boost(가장 큰 배율)를 적고, 적지 않은 그림은 1(키우지 않음).
       키우지 못해 글자가 작은 그림은 품질 고리가 그림 칸을 넓힌다(free.js measure → free-model.js fixByIssues).
     ASPECT = 지금 그리는 칸의 가로세로 비: 칸 모양에 따라 배치를 고르는 그림(과정)이 읽는다. 둘 다 frameOf 가 셈하고 withFrame 이 그리는 동안만 건다 */
  var BOOST = 1, ASPECT = 800 / 500, TEXT_FLOOR = 20, ZOOM_MAX = 1.3;
  function fs(size) { return size < TXT_BIG ? Math.round(size * TXT_K * BOOST * 100) / 100 : Math.max(size, Math.round(24 * TXT_K * BOOST * 100) / 100); }
  function lh(px) { return px * TXT_K * BOOST; }
  /* 글자 너비 어림값(한글은 글자 크기만큼): 캔버스와 SVG 가 같은 값을 쓰도록 직접 계산한다 */
  function tw(s, size) {
    var w = 0, i, ch;
    size = fs(size);
    s = String(s);
    for (i = 0; i < s.length; i++) {
      ch = s.charCodeAt(i);
      w += ch > 0x2e80 ? size : (ch === 32 ? size * 0.3 : size * 0.57);
    }
    return w;
  }
  function ell(s, size, maxW) {
    var t = String(s);
    while (t.length > 1 && tw(t + "…", size) > maxW) t = t.slice(0, -1);
    return t + "…";
  }
  function fit(s, size, maxW) { s = String(s); return tw(s, size) <= maxW ? s : ell(s, size, maxW); }
  function wrap(s, size, maxW, maxLines) {
    var out = [], line = "", i, ch, sp;
    s = String(s);
    for (i = 0; i < s.length; i++) {
      ch = s.charAt(i);
      if (ch === "\n") { out.push(line); line = ""; continue; }
      if (line && tw(line + ch, size) > maxW) {
        sp = line.lastIndexOf(" ");
        if (sp > 0 && ch !== " ") { out.push(line.slice(0, sp)); line = line.slice(sp + 1) + ch; } else { out.push(line); line = ch === " " ? "" : ch; }
      } else { line += ch; }
    }
    if (line || !out.length) out.push(line);
    if (out.length > maxLines) { out = out.slice(0, maxLines); out[maxLines - 1] = ell(out[maxLines - 1], size, maxW); }
    return out;
  }

  /* ---------- 값 검사 ---------- */
  function N(v) {
    if (v === null || v === undefined) return NaN;
    if (typeof v === "string" && v.trim() === "") return NaN;
    var n = Number(String(v).replace(/−/g, "-"));
    return isFinite(n) ? n : NaN;
  }
  function toBool(v, d) {
    if (v === true || v === false) return v;
    var s = String(v).trim().toLowerCase();
    if (s === "true" || s === "1" || s === "yes" || s === "on") return true;
    if (s === "false" || s === "0" || s === "no" || s === "off") return false;
    return d;
  }
  function lineList(v) {
    if (Array.isArray(v)) return v;
    if (v === null || v === undefined) return [];
    return String(v).split(/\r?\n/).map(function (s) { return s.trim(); }).filter(function (s) { return s.length > 0; });
  }
  function cleanSelect(f, v, d) {
    var i, s;
    if (typeof d === "boolean") return toBool(v, d);
    s = String(v);
    for (i = 0; i < f.options.length; i++) { if (String(f.options[i][0]) === s) return f.options[i][0]; }
    return d;
  }
  function cleanRange(f, v, d) {
    var n = N(v), st = f.step || 1;
    if (isNaN(n) || n < f.min || n > f.max) return d;
    n = Math.round(n / st) * st;
    return Math.round(n * 1000) / 1000;
  }
  function cleanCfg(id, raw) {
    var I = IMPL[id], M = I.meta, out = {}, i, f, v, d, p;
    raw = raw && typeof raw === "object" ? raw : {};
    for (i = 0; i < M.fields.length; i++) {
      f = M.fields[i]; v = raw[f.k]; d = M.defaults[f.k];
      if (f.type === "select") { out[f.k] = cleanSelect(f, v, d); }
      else if (f.type === "range") { out[f.k] = cleanRange(f, v, d); }
      else if (f.type === "lines") {
        p = I.parse[f.k](v === null || v === undefined ? d : v);
        if (!p) p = I.parse[f.k](d);
        out[f.k] = p;
      } else {
        out[f.k] = v === null || v === undefined ? d : String(v).slice(0, f.maxLen || 200);
      }
    }
    if (I.post) I.post(out);
    return out;
  }

  /* ---------- SVG 기록 붓 (캔버스 2D 명령의 일부를 SVG 로 옮김) ---------- */
  function SvgCtx() {
    this.isSvg = true; this.o = []; this.stk = []; this.m = [1, 0, 0, 1, 0, 0]; this.d = ""; this.cid = 0;
    this.fillStyle = "#000"; this.strokeStyle = "#000"; this.lineWidth = 1; this.globalAlpha = 1;
    this.font = "12px sans-serif"; this.textAlign = "left"; this.textBaseline = "alphabetic";
    this.lineCap = "butt"; this.lineJoin = "miter"; this.dash = [];
  }
  var SP = SvgCtx.prototype;
  SP.save = function () {
    this.stk.push({ m: this.m.slice(), a: this.fillStyle, b: this.strokeStyle, c: this.lineWidth, d: this.globalAlpha, e: this.font, f: this.textAlign, g: this.textBaseline, h: this.lineCap, i: this.lineJoin, j: this.dash });
  };
  SP.restore = function () {
    var s = this.stk.pop();
    if (!s) return;
    this.m = s.m; this.fillStyle = s.a; this.strokeStyle = s.b; this.lineWidth = s.c; this.globalAlpha = s.d;
    this.font = s.e; this.textAlign = s.f; this.textBaseline = s.g; this.lineCap = s.h; this.lineJoin = s.i; this.dash = s.j;
  };
  SP.translate = function (x, y) { var m = this.m; m[4] += m[0] * x + m[2] * y; m[5] += m[1] * x + m[3] * y; };
  SP.rotate = function (r) {
    var m = this.m, co = Math.cos(r), si = Math.sin(r), a = m[0], b = m[1], c = m[2], d = m[3];
    m[0] = a * co + c * si; m[1] = b * co + d * si; m[2] = -a * si + c * co; m[3] = -b * si + d * co;
  };
  SP.scale = function (x, y) { var m = this.m; m[0] *= x; m[1] *= x; m[2] *= y; m[3] *= y; };
  SP.tf = function () {
    var m = this.m;
    if (m[0] === 1 && m[1] === 0 && m[2] === 0 && m[3] === 1 && m[4] === 0 && m[5] === 0) return "";
    return ' transform="matrix(' + m.map(function (v) { return Math.round(v * 10000) / 10000; }).join(" ") + ')"';
  };
  SP.setLineDash = function (a) { this.dash = a || []; };
  SP.beginPath = function () { this.d = ""; };
  SP.moveTo = function (x, y) { this.d += "M" + f2(x) + " " + f2(y); };
  SP.lineTo = function (x, y) { this.d += "L" + f2(x) + " " + f2(y); };
  SP.closePath = function () { this.d += "Z"; };
  SP.quadraticCurveTo = function (a, b, x, y) { this.d += "Q" + f2(a) + " " + f2(b) + " " + f2(x) + " " + f2(y); };
  SP.bezierCurveTo = function (a, b, c, d, x, y) { this.d += "C" + f2(a) + " " + f2(b) + " " + f2(c) + " " + f2(d) + " " + f2(x) + " " + f2(y); };
  SP.rect = function (x, y, w, h) { this.d += "M" + f2(x) + " " + f2(y) + "h" + f2(w) + "v" + f2(h) + "h" + f2(-w) + "Z"; };
  SP.arc = function (x, y, r, a0, a1, ccw) {
    var d = a1 - a0, sw = ccw ? 0 : 1, ex, ey, mx, my;
    this.d += (this.d ? "L" : "M") + f2(x + r * Math.cos(a0)) + " " + f2(y + r * Math.sin(a0));
    if (Math.abs(d) >= TAU - 1e-6) {
      mx = x + r * Math.cos(a0 + Math.PI); my = y + r * Math.sin(a0 + Math.PI);
      this.d += "A" + f2(r) + " " + f2(r) + " 0 1 " + sw + " " + f2(mx) + " " + f2(my) + "A" + f2(r) + " " + f2(r) + " 0 1 " + sw + " " + f2(x + r * Math.cos(a0)) + " " + f2(y + r * Math.sin(a0));
      return;
    }
    if (!ccw) { while (d < 0) d += TAU; } else { while (d > 0) d -= TAU; }
    ex = x + r * Math.cos(a0 + d); ey = y + r * Math.sin(a0 + d);
    this.d += "A" + f2(r) + " " + f2(r) + " 0 " + (Math.abs(d) > Math.PI ? 1 : 0) + " " + sw + " " + f2(ex) + " " + f2(ey);
  };
  SP.fill = function () {
    if (!this.d) return;
    this.o.push('<path d="' + this.d + '"' + this.tf() + ' style="fill:' + this.fillStyle + ';fill-opacity:' + f2(this.globalAlpha) + '"/>');
  };
  SP.stroke = function () {
    if (!this.d) return;
    this.o.push('<path d="' + this.d + '"' + this.tf() + ' style="fill:none;stroke:' + this.strokeStyle + ';stroke-width:' + f2(this.lineWidth) + ';stroke-opacity:' + f2(this.globalAlpha) +
      ';stroke-linecap:' + this.lineCap + ';stroke-linejoin:' + this.lineJoin + (this.dash.length ? ";stroke-dasharray:" + this.dash.join(",") : "") + '"/>');
  };
  SP.fillRect = function (x, y, w, h) { this.beginPath(); this.rect(x, y, w, h); this.fill(); };
  SP.clearRect = function () { };
  SP.fillText = function (s, x, y) {
    var m = /^(bold )?([\d.]+)px/.exec(this.font) || [], anc = this.textAlign === "center" ? "middle" : this.textAlign === "right" ? "end" : "start",
      bl = this.textBaseline === "middle" ? "central" : this.textBaseline === "top" ? "hanging" : "alphabetic";
    this.o.push('<text x="' + f2(x) + '" y="' + f2(y) + '"' + this.tf() + ' style="fill:' + this.fillStyle + ';fill-opacity:' + f2(this.globalAlpha) + ";font-size:" + (m[2] || 12) +
      "px;font-weight:" + (m[1] ? "bold" : "normal") + ";font-family:" + FONT + ";text-anchor:" + anc + ";dominant-baseline:" + bl +
      (this.halo && this.haloW ? ";stroke:" + this.halo + ";stroke-width:" + f2(this.haloW) + ";stroke-linejoin:round;stroke-opacity:" + f2(this.globalAlpha) + ";paint-order:stroke" : "") + '">' + esc(s) + "</text>");
  };
  /* 그림 파일 넣기(둥근 판 안으로 오려서 가득 채움) */
  SP.imageUrl = function (url, x, y, w, h, r) {
    var id = "tpc" + (this.cid++);
    this.o.push('<clipPath id="' + id + '"><rect x="' + x + '" y="' + y + '" width="' + w + '" height="' + h + '" rx="' + r + '"/></clipPath>' +
      '<image x="' + x + '" y="' + y + '" width="' + w + '" height="' + h + '" preserveAspectRatio="xMidYMid slice" clip-path="url(#' + id + ')" href="' + esc(url) + '" xlink:href="' + esc(url) + '"/>');
  };
  function svgDoc(body, label, view) {
    var vb = view ? view.map(f2).join(" ") : "0 0 " + W + " " + H;
    return '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="' + vb + '" width="100%" height="100%" preserveAspectRatio="xMidYMid meet" role="img" aria-label="' + esc(label) + '">' + body + "</svg>";
  }

  /* ---------- 그리기 도구 ---------- */
  function rr(c, x, y, w, h, r) {
    r = Math.min(r, w / 2, h / 2);
    c.beginPath();
    c.moveTo(x + r, y); c.lineTo(x + w - r, y); c.arc(x + w - r, y + r, r, -HP, 0);
    c.lineTo(x + w, y + h - r); c.arc(x + w - r, y + h - r, r, 0, HP);
    c.lineTo(x + r, y + h); c.arc(x + r, y + h - r, r, HP, Math.PI);
    c.lineTo(x, y + r); c.arc(x + r, y + r, r, Math.PI, Math.PI * 1.5);
    c.closePath();
  }
  function ln(c, x1, y1, x2, y2, col, w, a, dash) {
    c.save(); c.globalAlpha = a === undefined ? 1 : a; c.strokeStyle = col; c.lineWidth = w; c.lineCap = "round"; c.setLineDash(dash || []);
    c.beginPath(); c.moveTo(x1, y1); c.lineTo(x2, y2); c.stroke(); c.restore();
  }
  function pl(c, pts, col, w, a, dash) {
    var i;
    if (pts.length < 2) return;
    c.save(); c.globalAlpha = a === undefined ? 1 : a; c.strokeStyle = col; c.lineWidth = w; c.lineCap = "round"; c.lineJoin = "round"; c.setLineDash(dash || []);
    c.beginPath(); c.moveTo(pts[0][0], pts[0][1]);
    for (i = 1; i < pts.length; i++) c.lineTo(pts[i][0], pts[i][1]);
    c.stroke(); c.restore();
  }
  function fp(c, pts, col, a) {
    var i;
    c.save(); c.globalAlpha = a === undefined ? 1 : a; c.fillStyle = col; c.beginPath(); c.moveTo(pts[0][0], pts[0][1]);
    for (i = 1; i < pts.length; i++) c.lineTo(pts[i][0], pts[i][1]);
    c.closePath(); c.fill(); c.restore();
  }
  function dot(c, x, y, r, col, a, scol, sw) {
    c.save(); c.globalAlpha = a === undefined ? 1 : a; c.beginPath(); c.arc(x, y, r, 0, TAU);
    if (col) { c.fillStyle = col; c.fill(); }
    if (scol) { c.strokeStyle = scol; c.lineWidth = sw || 2; c.stroke(); }
    c.restore();
  }
  function box(c, x, y, w, h, r, fill, a, scol, sw) {
    c.save(); c.globalAlpha = a === undefined ? 1 : a; rr(c, x, y, w, h, r);
    if (fill) { c.fillStyle = fill; c.fill(); }
    if (scol) { c.strokeStyle = scol; c.lineWidth = sw || 2; c.stroke(); }
    c.restore();
  }
  /* 색 글의 밝기(0~1). "var(--card,#ffffff)"처럼 대신 색이 적힌 글은 그 색으로 본다. 모르면 -1 */
  function lum(col) {
    var m = /#([0-9a-f]{6}|[0-9a-f]{3})(?![0-9a-f])(?![\s\S]*#)/i.exec(String(col || "")), h, r, gg, b;
    if (m) {
      h = m[1].length === 3 ? m[1].replace(/(.)/g, "$1$1") : m[1];
      r = parseInt(h.slice(0, 2), 16); gg = parseInt(h.slice(2, 4), 16); b = parseInt(h.slice(4, 6), 16);
    } else {
      m = /rgba?\(\s*([\d.]+)\s*,\s*([\d.]+)\s*,\s*([\d.]+)/i.exec(String(col || ""));
      if (!m) return -1;
      r = +m[1]; gg = +m[2]; b = +m[3];
    }
    return (0.2126 * r + 0.7152 * gg + 0.0722 * b) / 255;
  }
  /* 판 바탕 없이 그릴 때(clear)는 c.halo 에 판 색이 들어 있다: 글자 둘레에 그 색 테두리를 둘러 어느 장면 바탕 위에서도 읽히게 한다.
     글자색이 테두리색과 비슷하게 밝으면(강조색 꼬리표 위 흰 글자 등, 이미 바탕이 있는 글) 두르지 않는다 */
  function needHalo(c, col) {
    var a, b;
    if (!c.halo) return false;
    a = lum(col); b = lum(c.halo);
    return a < 0 || b < 0 || Math.abs(a - b) > 0.4;
  }
  function txt(c, s, x, y, size, col, align, bold, a) {
    c.save(); c.globalAlpha = a === undefined ? 1 : a; c.font = (bold ? "bold " : "") + fs(size) + "px " + FONT;
    c.fillStyle = col; c.textAlign = align || "left"; c.textBaseline = "middle";
    if (c.isSvg) c.haloW = 0;
    if (needHalo(c, col)) {
      if (c.isSvg) c.haloW = fs(size) * 0.3;
      else { c.strokeStyle = c.halo; c.lineWidth = fs(size) * 0.3; c.lineJoin = "round"; c.strokeText(String(s), x, y); }
    }
    c.fillText(String(s), x, y); c.restore();
  }
  function chip(c, s, x, y, size, fg, bg, align, a, scol) {
    var w = tw(s, size) + fs(size) * 1.1, h = fs(size) * 1.7, l = align === "center" ? x - w / 2 : align === "right" ? x - w : x;
    var halo = c.halo;
    box(c, l, y - h / 2, w, h, h / 2, bg, a, scol, 1.5);
    c.halo = bg ? null : halo;
    txt(c, s, l + w / 2, y, size, fg, "center", true, a);
    c.halo = halo;
  }
  function arrowHead(c, x, y, ang, size, col, a) {
    fp(c, [[x, y], [x - size * Math.cos(ang - 0.45), y - size * Math.sin(ang - 0.45)], [x - size * Math.cos(ang + 0.45), y - size * Math.sin(ang + 0.45)]], col, a);
  }
  function arrow(c, x1, y1, x2, y2, col, w, a, hs, dash) {
    var ang = Math.atan2(y2 - y1, x2 - x1);
    hs = hs || w * 3;
    ln(c, x1, y1, x2 - Math.cos(ang) * hs * 0.6, y2 - Math.sin(ang) * hs * 0.6, col, w, a, dash);
    arrowHead(c, x2, y2, ang, hs, col, a);
  }
  function panelFill(c, P) { box(c, 0, 0, W, H, 18, P.card); }
  /* 판 바탕을 깔거나(보통), 바탕 없이(clear) 글자 테두리만 준비한다. 바탕 없는 그림은 장면 바탕·사진 위에 그대로 얹힌다 */
  function backdrop(c, P, clear) {
    c.halo = clear ? P.card : null;
    if (!clear) panelFill(c, P);
  }
  /* 그림판 테두리는 그리지 않는다. 그림판(16:10)이 비율이 다른 액자 안에 작게 들어가 테두리가 두 겹으로 보였다.
     그림판 바탕(P.card)이 액자 바탕(.sim의 var(--card))과 같아 테두리가 없으면 액자에 꼭 맞은 그림으로 보인다 (2026-11-30 사용자 신고) */

  /* ---------- 1. 입자 운동 ---------- */
  IMPL.particles = (function () {
    var B = { x: 40, y: 40, w: 570, h: 390 }, SURF = 255, R = 11, COLS = 12, ROWS = 5, N_ = 60;
    function tempColor(t) {
      var a, b, u;
      if (t <= 50) { a = [47, 127, 224]; b = [245, 154, 35]; u = t / 50; } else { a = [245, 154, 35]; b = [224, 48, 44]; u = (t - 50) / 50; }
      return "rgb(" + Math.round(lerp(a[0], b[0], u)) + "," + Math.round(lerp(a[1], b[1], u)) + "," + Math.round(lerp(a[2], b[2], u)) + ")";
    }
    function scatter(st, mode) {
      var i, p, a, y0;
      for (i = 0; i < st.p.length; i++) {
        p = st.p[i];
        if (mode === "solid") { p.x = p.hx; p.y = p.hy; p.vx = 0; p.vy = 0; continue; }
        y0 = mode === "gas" ? B.y + R : SURF + R;
        p.x = B.x + R + st.r() * (B.w - 2 * R);
        p.y = y0 + st.r() * (B.y + B.h - R - y0);
        a = st.r() * TAU; p.vx = Math.cos(a) * 50; p.vy = Math.sin(a) * 50;
      }
    }
    return {
      meta: {
        id: "particles", name: "입자 운동", desc: "고체·액체·기체 상태와 온도에 따른 입자의 움직임",
        defaults: { state: "liquid", temp: 45 },
        fields: [
          { k: "state", label: "상태", type: "select", options: [["solid", "고체"], ["liquid", "액체"], ["gas", "기체"]] },
          { k: "temp", label: "온도(0~100)", type: "range", min: 0, max: 100, step: 1 }
        ]
      },
      init: function (cfg) {
        var st = { t: 0, r: rng(7), p: [], mode: cfg.state }, i, x0 = B.x + (B.w - COLS * 40) / 2 + 20;
        for (i = 0; i < N_; i++) st.p.push({ hx: x0 + (i % COLS) * 40, hy: B.y + B.h - 24 - Math.floor(i / COLS) * 36, x: 0, y: 0, vx: 0, vy: 0, ph: st.r() * TAU, ph2: st.r() * TAU });
        scatter(st, cfg.state);
        return st;
      },
      step: function (st, dt, cfg) {
        var i, j, p, q, sp, nf, a, co, si, t1, tg, dx, dy, d, ov, k;
        st.t += dt;
        if (st.mode !== cfg.state) {
          st.mode = cfg.state;
          for (i = 0; i < st.p.length; i++) { a = st.r() * TAU; st.p[i].vx = Math.cos(a) * 60; st.p[i].vy = Math.sin(a) * 60; }
        }
        if (st.mode === "solid") {
          k = Math.min(1, dt * 7);
          for (i = 0; i < st.p.length; i++) { p = st.p[i]; p.x += (p.hx - p.x) * k; p.y += (p.hy - p.y) * k; }
          return;
        }
        tg = (st.mode === "gas" ? 210 : 85) * (0.25 + cfg.temp / 100 * 1.75);
        for (i = 0; i < st.p.length; i++) {
          p = st.p[i];
          sp = Math.sqrt(p.vx * p.vx + p.vy * p.vy) || 0.001; nf = (sp + (tg - sp) * Math.min(1, dt * 3)) / sp;
          p.vx *= nf; p.vy *= nf;
          a = (st.r() - 0.5) * dt * 8; co = Math.cos(a); si = Math.sin(a);
          t1 = p.vx * co - p.vy * si; p.vy = p.vx * si + p.vy * co; p.vx = t1;
          if (st.mode === "liquid" && p.y < SURF) p.vy += 900 * dt;
          p.x += p.vx * dt; p.y += p.vy * dt;
          if (p.x < B.x + R) { p.x = B.x + R; p.vx = Math.abs(p.vx); }
          if (p.x > B.x + B.w - R) { p.x = B.x + B.w - R; p.vx = -Math.abs(p.vx); }
          if (p.y < B.y + R) { p.y = B.y + R; p.vy = Math.abs(p.vy); }
          if (p.y > B.y + B.h - R) { p.y = B.y + B.h - R; p.vy = -Math.abs(p.vy); }
        }
        if (st.mode === "liquid") {
          for (i = 0; i < st.p.length; i++) {
            for (j = i + 1; j < st.p.length; j++) {
              p = st.p[i]; q = st.p[j]; dx = q.x - p.x; dy = q.y - p.y; d = Math.sqrt(dx * dx + dy * dy);
              if (d < R * 1.9 && d > 0.01) { ov = (R * 1.9 - d) / 2; dx /= d; dy /= d; p.x -= dx * ov; p.y -= dy * ov; q.x += dx * ov; q.y += dy * ov; }
            }
          }
        }
      },
      draw: function (c, st, cfg, P) {
        var i, p, a, w, pos = [], col = tempColor(cfg.temp), nm = { solid: "고체", liquid: "액체", gas: "기체" }[st.mode];
        var cap = { solid: "입자들이 제자리에서 떨어요", liquid: "입자들이 서로 미끄러지며 아래쪽에 모여요", gas: "입자들이 사방으로 빠르게 날아다녀요" }[st.mode];
        box(c, B.x, B.y, B.w, B.h, 14, P.sheet, 1, P.line, 3);
        if (st.mode === "liquid") {
          c.save(); c.globalAlpha = 0.12; c.fillStyle = P.accent2; c.fillRect(B.x + 2, SURF, B.w - 4, B.y + B.h - SURF - 2); c.restore();
          ln(c, B.x + 3, SURF, B.x + B.w - 3, SURF, P.accent2, 2, 0.35, [8, 6]);
        }
        /* 설명 줄: 글자를 키운 칸에서도 상자를 넘지 않게 두 줄까지 접는다 */
        wrap(cap, 24, B.w - 32, 2).forEach(function (line, j) { txt(c, line, B.x + 16, B.y + 24 + j * lh(30), 24, P.muted, "left", false); });
        a = st.mode === "solid" ? 1.5 + cfg.temp / 100 * 5 : 0; w = 14 + cfg.temp * 0.1;
        for (i = 0; i < st.p.length; i++) {
          p = st.p[i];
          pos.push([p.x + a * Math.sin(w * st.t + p.ph), p.y + a * Math.sin(w * st.t * 1.13 + p.ph2)]);
        }
        if (st.mode === "solid") {
          for (i = 0; i < pos.length; i++) {
            if (i % COLS < COLS - 1) ln(c, pos[i][0], pos[i][1], pos[i + 1][0], pos[i + 1][1], P.muted, 2, 0.4);
            if (i + COLS < pos.length) ln(c, pos[i][0], pos[i][1], pos[i + COLS][0], pos[i + COLS][1], P.muted, 2, 0.4);
          }
        }
        for (i = 0; i < pos.length; i++) { dot(c, pos[i][0], pos[i][1], R, col, 1); dot(c, pos[i][0] - 3.5, pos[i][1] - 3.5, 3.6, "#ffffff", 0.35); }
        /* 오른쪽: 상태 이름과 온도계 */
        txt(c, nm, 705, 66, 32, P.accent, "center", true);
        /* 온도 값은 0~100의 상대 눈금이라 숫자로 적지 않는다(실제 AI 평가 L4: 얼음이 녹는 장면에 '온도 30' — 실제 온도처럼 읽힌다). 높낮이는 온도계가 보인다 */
        txt(c, "온도", 705, 108, 24, P.ink, "center", true);
        box(c, 695, 130, 20, 262, 10, P.sheet, 1, P.ink, 2.5);
        box(c, 698, 392 - 262 * cfg.temp / 100 - 0, 14, 262 * cfg.temp / 100 + 4, 6, col, 1);
        dot(c, 705, 408, 22, col, 1, P.ink, 2.5);
        txt(c, "높음", 796, 150, 24, P.muted, "right"); txt(c, "낮음", 796, 372, 24, P.muted, "right");
      },
      boost: 1.3,
      final: function (st, cfg) { var i; for (i = 0; i < 50; i++) this.step(st, 0.03, cfg); },
      ctrls: function (A) {
        function sb(v, t) { return { t: "btn", text: t, on: function () { A.set("state", v); }, active: function () { return A.cfg.state === v; } }; }
        return [sb("solid", "고체"), sb("liquid", "액체"), sb("gas", "기체"), { t: "range", k: "temp", label: "온도", min: 0, max: 100, step: 1 }];
      }
    };
  })();

  /* ---------- 2. 전자의 흐름 ---------- */
  IMPL.circuit = (function () {
    var PATH = [[140, 280], [140, 370], [660, 370], [660, 110], [140, 110], [140, 200]], SEG = [], LEN = 0, NE = 30, i;
    for (i = 0; i < PATH.length - 1; i++) {
      SEG.push(Math.sqrt(Math.pow(PATH[i + 1][0] - PATH[i][0], 2) + Math.pow(PATH[i + 1][1] - PATH[i][1], 2)));
      LEN += SEG[i];
    }
    function at(s) {
      var k = 0, a, b, u;
      s = ((s % LEN) + LEN) % LEN;
      while (k < SEG.length - 1 && s > SEG[k]) { s -= SEG[k]; k++; }
      a = PATH[k]; b = PATH[k + 1]; u = s / SEG[k];
      return [a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u];
    }
    return {
      meta: {
        id: "circuit", name: "전자의 흐름", desc: "전지·전구·스위치 회로에서 전자가 (−)극에서 나와 도는 모습",
        defaults: { closed: true, speed: 5, showCurrent: false },
        fields: [
          { k: "closed", label: "스위치", type: "select", options: [["true", "닫힘(켜짐)"], ["false", "열림(꺼짐)"]] },
          { k: "speed", label: "전자 속도(1~10)", type: "range", min: 1, max: 10, step: 1 },
          { k: "showCurrent", label: "전류 방향 화살표", type: "select", options: [["false", "숨기기"], ["true", "보이기"]] }
        ]
      },
      init: function (cfg) { return { t: 0, off: 0, glow: cfg.closed ? 1 : 0 }; },
      step: function (st, dt, cfg) {
        st.t += dt;
        if (cfg.closed) st.off += cfg.speed * 28 * dt;
        st.glow += ((cfg.closed ? 1 : 0) - st.glow) * Math.min(1, dt * 6);
      },
      draw: function (c, st, cfg, P) {
        var i, q, g_ = st.glow * (0.55 + 0.45 * cfg.speed / 10) * (0.94 + 0.06 * Math.sin(st.t * 17)), bx = 400, by = 110, ang, ca = cfg.closed ? 1 : 0.3;
        txt(c, cfg.closed ? "스위치가 닫혔어요: 전자가 (−)극에서 나와 회로를 돌아요" : "스위치가 열렸어요: 회로가 끊겨 전자가 멈추고 전구가 꺼져요", 400, 40, 24, P.ink, "center", true);
        /* 전선 */
        pl(c, [[140, 200], [140, 110], [660, 110], [660, 370], [440, 370]], P.ink, 5, 1);
        pl(c, [[140, 280], [140, 370], [360, 370]], P.ink, 5, 1);
        /* 전자: (−)극에서 나와 반시계 방향 */
        for (i = 0; i < NE; i++) {
          q = at(i * LEN / NE + st.off);
          dot(c, q[0], q[1], 8, "#3b82f6", 1, "#ffffff", 1.5);
          ln(c, q[0] - 3.5, q[1], q[0] + 3.5, q[1], "#ffffff", 2);
        }
        /* 전구 */
        dot(c, bx, by, 96, "#ffd54a", g_ * 0.07); dot(c, bx, by, 72, "#ffd54a", g_ * 0.12); dot(c, bx, by, 52, "#ffd54a", g_ * 0.2);
        for (i = 0; i < 10; i++) { ang = i * TAU / 10 + 0.3; ln(c, bx + Math.cos(ang) * 46, by + Math.sin(ang) * 46, bx + Math.cos(ang) * 62, by + Math.sin(ang) * 62, "#f59e0b", 3, g_ * 0.9); }
        dot(c, bx, by, 33, P.card, 1, P.ink, 3.5); dot(c, bx, by, 33, "#ffe27a", g_ * 0.9);
        pl(c, [[386, 128], [391, 108], [396, 126], [401, 106], [406, 124], [412, 110]], g_ > 0.3 ? "#d97706" : P.muted, 3, 1);
        txt(c, "전구", bx, by + 58, 24, P.ink, "center", true);
        /* 전지 */
        box(c, 112, 200, 56, 80, 10, P.card, 1, P.ink, 3.5);
        txt(c, "+", 140, 222, 28, P.accent, "center", true); txt(c, "−", 140, 258, 30, "#3b82f6", "center", true);
        txt(c, "전지", 92, 240, 24, P.ink, "right", true);
        /* 스위치 */
        dot(c, 360, 370, 7, P.ink); dot(c, 440, 370, 7, P.ink);
        if (cfg.closed) ln(c, 360, 370, 440, 370, P.accent, 7, 1); else ln(c, 360, 370, 428, 330, P.accent, 7, 1);
        txt(c, "스위치", 400, 406, 24, P.ink, "center", true);
        /* 전류 방향(시계 방향) */
        if (cfg.showCurrent) {
          arrow(c, 215, 96, 290, 96, P.accent, 6, ca, 18); arrow(c, 692, 190, 692, 270, P.accent, 6, ca, 18);
          arrow(c, 570, 400, 500, 400, P.accent, 6, ca, 18); arrow(c, 106, 175, 106, 130, P.accent, 6, ca, 18);
          arrow(c, 106, 345, 106, 305, P.accent, 6, ca, 18);
          txt(c, "전류 방향", 252, 72, 24, P.accent, "center", true, ca);
        }
        /* 범례 */
        dot(c, 46, 440, 8, "#3b82f6", 1); ln(c, 42.5, 440, 49.5, 440, "#fff", 2);
        txt(c, "전자(−)는 (−)극에서 (+)극 쪽으로 움직여요", 62, 440, 24, P.muted, "left");
      },
      final: function (st, cfg) { st.off = 20; st.glow = cfg.closed ? 1 : 0; },
      ctrls: function (A) {
        return [
          { t: "btn", text: function () { return A.cfg.closed ? "스위치 열기" : "스위치 닫기"; }, on: function () { A.set("closed", !A.cfg.closed); } },
          { t: "range", k: "speed", label: "속도", min: 1, max: 10, step: 1 },
          { t: "btn", text: "전류 방향", on: function () { A.set("showCurrent", !A.cfg.showCurrent); }, active: function () { return A.cfg.showCurrent; } }
        ];
      },
      settle: function (st, cfg) { return !(cfg.closed || Math.abs(st.glow) > 0.005); }
    };
  })();

  /* ---------- 3. 파동 ---------- */
  IMPL.wave = (function () {
    function par(cfg) { var f = 0.2 + cfg.frequency * 0.2, lam = 260 / f; return { f: f, lam: lam, k: TAU / lam }; }
    function trans(c, st, cfg, P, q) {
      var cy = 250, x0 = 60, A = cfg.amplitude * 11, pts = [], x, i, xc, xt, x1, x2, by;
      for (x = x0; x <= 740; x += 5) pts.push([x, cy - A * Math.sin(q.k * (x - x0) - st.ph)]);
      ln(c, x0, cy, 740, cy, P.muted, 2, 0.7, [8, 8]);
      ln(c, 400, cy - A - 16, 400, cy + A + 16, P.accent2, 2, 0.6, [4, 5]);
      pl(c, pts, P.accent, 5, 1);
      for (i = 0; i <= 20; i++) {
        x = x0 + i * 34;
        if (i === 10) dot(c, x, cy - A * Math.sin(q.k * (x - x0) - st.ph), 10, P.accent2, 1, P.card, 2.5);
        else dot(c, x, cy - A * Math.sin(q.k * (x - x0) - st.ph), 5, P.ink, 0.5);
      }
      xc = x0 + (((HP + st.ph) % TAU + TAU) % TAU) / q.k;
      while (xc < 110) xc += q.lam;
      if (xc > 700) xc -= q.lam;
      xt = xc + q.lam / 2;
      if (xt > 700) xt = xc - q.lam / 2;
      if (xc >= 100 && xc <= 710) {
        dot(c, xc, cy - A, 7, P.card, 1, P.ink, 3); chip(c, "마루", xc, cy - A - 26, 24, "#fff", P.accent, "center");
        if (A >= 24) { ln(c, xc, cy, xc, cy - A + 8, P.ink, 2, 0.7, [5, 4]); txt(c, "진폭", xc - 10, cy - A / 2, 24, P.ink, "right", true); }
      }
      if (xt >= 100 && xt <= 710) { dot(c, xt, cy + A, 7, P.card, 1, P.ink, 3); chip(c, "골", xt, cy + A + 26, 24, "#fff", P.accent2, "center"); }
      x1 = xc; x2 = xc + q.lam;
      if (x2 > 745) { x1 = xc - q.lam; x2 = xc; }
      if (x1 >= 45) {
        by = Math.max(76, cy - A - 54);
        arrow(c, (x1 + x2) / 2 + 2, by, x2, by, P.ink, 2.5, 1, 11); arrow(c, (x1 + x2) / 2 - 2, by, x1, by, P.ink, 2.5, 1, 11);
        ln(c, x1, by, x1, by + 14, P.ink, 2, 0.6); ln(c, x2, by, x2, by + 14, P.ink, 2, 0.6);
        txt(c, "파장", (x1 + x2) / 2, by - 15, 24, P.ink, "center", true);
      }
      dot(c, 70, 424, 5, P.accent2); txt(c, "점(매질)은 제자리에서 위아래로만 움직여요", 82, 424, 24, P.muted, "left");
    }
    function longi(c, st, cfg, P, q) {
      var n = 54, cy = 230, A = Math.min(cfg.amplitude * 3.6, 0.8 / q.k), top = [], bot = [], i, x0, xi, xd, xs, x1, x2, hx = 0, hu = 0;
      for (i = 0; i < n; i++) {
        x0 = 60 + i * 680 / (n - 1); xi = x0 + A * Math.sin(q.k * (x0 - 60) - st.ph);
        top.push([xi, cy - 62]); bot.push([xi, cy + 62]);
        if (i === 26) { hx = xi; hu = x0; }
      }
      pl(c, top, P.accent, 2, 0.5); pl(c, bot, P.accent, 2, 0.5);
      for (i = 0; i < n; i++) ln(c, top[i][0], top[i][1], bot[i][0], bot[i][1], i === 26 ? P.accent2 : P.accent, i === 26 ? 7 : 4, i === 26 ? 1 : 0.85);
      dot(c, hx, cy, 10, P.accent2, 1, P.card, 2.5);
      arrow(c, hu, cy + 84, hu + A + 4, cy + 84, P.accent2, 2.5, 1, 10); arrow(c, hu, cy + 84, hu - A - 4, cy + 84, P.accent2, 2.5, 1, 10);
      txt(c, "점은 좌우로 왔다 갔다 해요", hu, cy + 106, 24, P.accent2, "center", true);
      xd = 60 + (((Math.PI + st.ph) % TAU + TAU) % TAU) / q.k;
      while (xd < 100) xd += q.lam;
      if (xd > 720) xd -= q.lam;
      xs = xd + q.lam / 2;
      if (xs > 720) xs -= q.lam;
      if (xd >= 90 && xd <= 730) chip(c, "밀", xd, cy - 90, 24, "#fff", P.accent, "center");
      if (xs >= 90 && xs <= 730) chip(c, "소", xs, cy - 90, 24, "#fff", P.accent2, "center");
      x1 = xd; x2 = xd + q.lam;
      if (x2 > 745) { x1 = xd - q.lam; x2 = xd; }
      if (x1 >= 45) {
        arrow(c, (x1 + x2) / 2 + 2, 100, x2, 100, P.ink, 2.5, 1, 11); arrow(c, (x1 + x2) / 2 - 2, 100, x1, 100, P.ink, 2.5, 1, 11);
        ln(c, x1, 90, x1, 110, P.ink, 2, 0.6); ln(c, x2, 90, x2, 110, P.ink, 2, 0.6);
        txt(c, "파장(밀~밀)", (x1 + x2) / 2, 70, 24, P.ink, "center", true);
      }
      txt(c, "촘촘한 곳이 밀, 듬성한 곳이 소", 70, 424, 24, P.muted, "left");
    }
    return {
      meta: {
        id: "wave", name: "파동", desc: "가로파(줄)와 세로파(용수철) 비교",
        defaults: { type: "transverse", amplitude: 5, frequency: 4 },
        fields: [
          { k: "type", label: "종류", type: "select", options: [["transverse", "가로파(줄)"], ["longitudinal", "세로파(용수철)"]] },
          { k: "amplitude", label: "진폭(1~10)", type: "range", min: 1, max: 10, step: 1 },
          { k: "frequency", label: "진동수(1~10)", type: "range", min: 1, max: 10, step: 1 }
        ]
      },
      init: function () { return { ph: 0 }; },
      step: function (st, dt, cfg) { st.ph += TAU * (0.2 + cfg.frequency * 0.2) * dt; },
      draw: function (c, st, cfg, P) {
        var q = par(cfg);
        txt(c, cfg.type === "transverse" ? "가로파(줄)" : "세로파(용수철)", 30, 36, 24, P.accent, "left", true);
        txt(c, "진폭 " + cfg.amplitude + " · 진동수 " + cfg.frequency, 770, 36, 24, P.muted, "right");
        if (cfg.type === "transverse") trans(c, st, cfg, P, q); else longi(c, st, cfg, P, q);
        arrow(c, 600, 424, 760, 424, P.ink, 3, 1, 12); txt(c, "파동의 진행 방향", 680, 392, 24, P.ink, "center", true);
      },
      final: function (st) { st.ph = 2.0; },
      ctrls: function (A) {
        function tb(v, t) { return { t: "btn", text: t, on: function () { A.set("type", v); }, active: function () { return A.cfg.type === v; } }; }
        return [tb("transverse", "가로파"), tb("longitudinal", "세로파"),
          { t: "range", k: "amplitude", label: "진폭", min: 1, max: 10, step: 1 }, { t: "range", k: "frequency", label: "진동수", min: 1, max: 10, step: 1 }];
      }
    };
  })();

  /* ---------- 4. 공전과 달의 모양 ---------- */
  IMPL.orbit = (function () {
    var RE = 150, RM = 44;
    function phaseName(p) {
      if (p < 0.25 || p > 6.03) return "삭(새달)";
      if (p < 1.35) return "초승달";
      if (p < 1.8) return "상현달(반달)";
      if (p < 2.9) return "차오르는 달";
      if (p < 3.4) return "보름달";
      if (p < 4.5) return "기우는 달";
      if (p < 4.95) return "하현달(반달)";
      return "그믐달";
    }
    /* 쉬운 이름(level "elem"): 초등에서 배우는 다섯 가지만. 그 사이 모양(삭 · 차오르는 달 · 기우는 달)에는 이름을 붙이지 않는다 */
    var EASY = ["초승달", "상현달", "보름달", "하현달", "그믐달"];
    function easyIndex(p) {
      if (p >= 0.25 && p < 1.35) return 0;
      if (p >= 1.35 && p < 1.8) return 1;
      if (p >= 2.9 && p < 3.4) return 2;
      if (p >= 4.5 && p < 4.95) return 3;
      if (p >= 4.95 && p <= 6.03) return 4;
      return -1;
    }
    /* 지구에서 본 달의 모양(밝은 쪽이 오른쪽부터 차오른다) */
    function moonFace(c, cx, cy, r, psi, P) {
      var s = Math.sin(psi) >= 0 ? 1 : -1, co = Math.cos(psi), pts = [], t;
      dot(c, cx, cy, r, "#1d2236", 1, P.line, 2);
      for (t = -HP; t <= HP + 0.01; t += Math.PI / 16) pts.push([cx + s * r * Math.cos(t), cy + r * Math.sin(t)]);
      for (t = HP; t >= -HP - 0.01; t -= Math.PI / 16) pts.push([cx + s * co * r * Math.cos(t), cy + r * Math.sin(t)]);
      fp(c, pts, "#f4efd6", 1);
      dot(c, cx, cy, r, null, 1, P.line, 2);
    }
    /* 쉽게 보기(level "elem"): 태양·지구·궤도(모양이 바뀌는 까닭)와 백분율을 그리지 않고, 여러 날 동안 본 달의 모양과 이름의 차례만 보인다
       (초등 성취기준 해설: 위상 변화의 원인은 다루지 않는다 · 백분율은 6학년) */
    function elemDraw(c, psi, P) {
      var on = easyIndex(nrm(psi)), i, y;
      txt(c, "여러 날 동안 본 달의 모양", 400, 44, 24, P.ink, "center", true);
      box(c, 110, 96, 320, 316, 14, P.ink, 0.05, P.line, 2);
      moonFace(c, 270, 254, 124, psi, P);
      for (i = 0; i < EASY.length; i++) {
        y = 122 + i * 66;
        if (i) arrowHead(c, 610, y - 27, HP, 10, P.muted, 0.7);
        box(c, 515, y - 25, 190, 50, 25, i === on ? P.accent : P.card, 1, i === on ? P.accent : P.line, 2.5);
        txt(c, EASY[i], 610, y, 24, i === on ? "#ffffff" : P.ink, "center", true);
      }
    }
    function litHalf(c, mx, my, r, dir) {
      var pts = [], u;
      for (u = -HP; u <= HP + 0.01; u += Math.PI / 12) pts.push([mx + r * Math.cos(dir + u), my - r * Math.sin(dir + u)]);
      fp(c, pts, "#f4efd6", 1);
    }
    function phaseBox(c, psi, P) {
      var cx = 685, cy = 226, r = 50, co = Math.cos(psi), t, ill = (1 - co) / 2, name, k, lines;
      box(c, 590, 96, 190, 316, 14, P.ink, 0.05, P.line, 2);
      txt(c, "지구에서 본", 685, 124, 24, P.ink, "center", true); txt(c, "달의 모양", 685, 152, 24, P.ink, "center", true);
      moonFace(c, cx, cy, r, psi, P);
      /* 이름이 길면(상현달(반달)) 괄호 앞은 칩, 괄호 부분은 그 아래 글로 나눈다 (폭 190 안에 맞추기) */
      name = phaseName(nrm(psi)); k = name.indexOf("(");
      chip(c, k > 0 ? name.slice(0, k) : name, cx, 304, 24, "#fff", P.accent, "center");
      if (k > 0) txt(c, name.slice(k), cx, 346, 24, P.ink, "center", true);
      lines = wrap("빛을 받는 부분 " + Math.round(ill * 100) + "%", 24, 170, 2);
      for (t = 0; t < lines.length; t++) txt(c, lines[t], cx, 372 + t * 26, 24, P.muted, "center");
    }
    return {
      meta: {
        id: "orbit", name: "공전과 달의 모양", desc: "태양 둘레를 도는 지구, 지구 둘레를 도는 달, 지구에서 본 달의 위상",
        defaults: { speed: 4, showPhase: true, level: "full" },
        fields: [
          { k: "speed", label: "속도(1~10)", type: "range", min: 1, max: 10, step: 1 },
          { k: "showPhase", label: "달의 모양 칸", type: "select", options: [["true", "보이기"], ["false", "숨기기"]] },
          { k: "level", label: "보여 줄 정도", type: "select", options: [["full", "원리까지(태양·지구·달)"], ["elem", "쉽게(달 모양과 이름만 · 초등)"]] }
        ]
      },
      init: function () { var te = 0.8; return { te: te, am: te + Math.PI + 1.6 }; },
      step: function (st, dt, cfg) { var we = cfg.speed * 0.05; st.te = nrm(st.te + we * dt); st.am = nrm(st.am + 13 * we * dt); },
      draw: function (c, st, cfg, P) {
        var cx = cfg.showPhase ? 255 : 400, cy = 240, ex = cx + RE * Math.cos(st.te), ey = cy - RE * Math.sin(st.te), ds = st.te + Math.PI,
          mx = ex + RM * Math.cos(st.am), my = ey - RM * Math.sin(st.am), i, a, psi = nrm(st.am - ds);
        if (cfg.level === "elem") { elemDraw(c, psi, P); return; }
        c.save(); c.setLineDash([6, 7]); dot(c, cx, cy, RE, null, 0.6, P.muted, 2); c.restore();
        dot(c, cx, cy, 70, "#ffb020", 0.12); dot(c, cx, cy, 54, "#ffb020", 0.2);
        for (i = 0; i < 12; i++) { a = i * TAU / 12; ln(c, cx + Math.cos(a) * 44, cy + Math.sin(a) * 44, cx + Math.cos(a) * 58, cy + Math.sin(a) * 58, "#f59e0b", 3, 0.7); }
        dot(c, cx, cy, 36, "#ffb020", 1); chip(c, "태양", cx, cy + 82, 24, P.ink, P.card, "center", 0.9, P.line);
        c.save(); c.setLineDash([4, 5]); dot(c, ex, ey, RM, null, 0.6, P.muted, 1.5); c.restore();
        dot(c, ex, ey, 16, "#3b82c4", 1); dot(c, ex - 5, ey - 3, 5, "#58a55c", 1); dot(c, ex + 5, ey + 5, 4, "#58a55c", 1);
        var ecx = ex + Math.cos(st.te) * (RM + 24), ecy = ey - Math.sin(st.te) * (RM + 24), mlx = mx + Math.cos(st.am) * 30, mly = my - Math.sin(st.am) * 30;
        chip(c, "지구", ecx, ecy, 24, P.ink, P.card, "center", 0.9, P.line);
        dot(c, mx, my, 11, "#2a2f45", 1, P.line, 1.5); litHalf(c, mx, my, 11, ds);
        dot(c, mx, my, 11, null, 1, P.line, 1.5);
        /* "달" 이름표가 "지구" 칩과 겹치면 달 둘레의 직각 방향으로 옮긴다 */
        if (Math.abs(mlx - ecx) < 48 && Math.abs(mly - ecy) < 24) { mlx = mx + Math.sin(st.am) * 36; mly = my + Math.cos(st.am) * 36; }
        txt(c, "달", mlx, mly, 24, P.ink, "center", true);
        arrow(c, cx + 80, 424, cx + 60, 424, "#f59e0b", 3, 1, 10); txt(c, "햇빛", cx + 96, 424, 24, P.muted, "left");
        if (cfg.showPhase) phaseBox(c, psi, P);
      },
      final: function () { },
      ctrls: function (A) {
        return [{ t: "range", k: "speed", label: "속도", min: 1, max: 10, step: 1 },
          { t: "btn", text: "달의 모양", show: function () { return A.cfg.level !== "elem"; }, on: function () { A.set("showPhase", !A.cfg.showPhase); }, active: function () { return A.cfg.showPhase; } }];
      }
    };
  })();

  /* ---------- 5. 확산 ---------- */
  IMPL.diffusion = (function () {
    var BX = 70, BY = 80, BW = 660, BH = 320, MID = 400, R = 6.5, NA = 40, CA = "#3b82f6", CB = "#f59e0b";
    function spd(cfg) { return 45 + cfg.temp * 2.0; }
    return {
      meta: {
        id: "diffusion", name: "확산", desc: "칸막이로 나뉜 두 기체가 칸막이를 열면 서로 섞이는 모습",
        defaults: { open: false, temp: 50 },
        fields: [
          { k: "open", label: "칸막이", type: "select", options: [["false", "닫힘"], ["true", "열림"]] },
          { k: "temp", label: "온도(0~100)", type: "range", min: 0, max: 100, step: 1 }
        ]
      },
      init: function (cfg) {
        var st = { r: rng(21), p: [], door: cfg.open ? 1 : 0 }, i, a, left;
        for (i = 0; i < NA * 2; i++) {
          left = i < NA; a = st.r() * TAU;
          st.p.push({ side: left ? 0 : 1, x: (left ? BX : MID) + R + 4 + st.r() * (BW / 2 - 2 * R - 8), y: BY + R + st.r() * (BH - 2 * R), vx: Math.cos(a), vy: Math.sin(a), q: 0.7 + st.r() * 0.6 });
        }
        return st;
      },
      step: function (st, dt, cfg) {
        var i, p, ox, a, co, si, t1, sp, gate, bottom;
        st.door += ((cfg.open ? 1 : 0) - st.door) * Math.min(1, dt * 4);
        bottom = BY + BH - st.door * BH;
        for (i = 0; i < st.p.length; i++) {
          p = st.p[i]; ox = p.x;
          sp = Math.sqrt(p.vx * p.vx + p.vy * p.vy) || 0.001;
          a = (st.r() - 0.5) * dt * 7; co = Math.cos(a); si = Math.sin(a); t1 = p.vx * co - p.vy * si; p.vy = p.vx * si + p.vy * co; p.vx = t1;
          sp = spd(cfg) * p.q / (Math.sqrt(p.vx * p.vx + p.vy * p.vy) || 1);
          p.vx *= sp; p.vy *= sp;
          p.x += p.vx * dt; p.y += p.vy * dt;
          if (p.x < BX + R) { p.x = BX + R; p.vx = Math.abs(p.vx); }
          if (p.x > BX + BW - R) { p.x = BX + BW - R; p.vx = -Math.abs(p.vx); }
          if (p.y < BY + R) { p.y = BY + R; p.vy = Math.abs(p.vy); }
          if (p.y > BY + BH - R) { p.y = BY + BH - R; p.vy = -Math.abs(p.vy); }
          gate = (ox < MID && p.x >= MID) || (ox > MID && p.x <= MID);
          if (gate && p.y < bottom + R * 0.5 && st.door < 0.999) { p.x = ox; p.vx = -p.vx; }
        }
      },
      draw: function (c, st, cfg, P) {
        var i, p, ra = 0, bottom = BY + BH - st.door * BH, mix;
        for (i = 0; i < NA; i++) { if (st.p[i].x > MID) ra++; }
        mix = Math.round(Math.min(1, 2 * ra / NA) * 100);
        box(c, BX, BY, BW, BH, 12, P.sheet, 1, P.line, 3);
        txt(c, "기체 A", BX + BW / 4, 58, 24, CA, "center", true); txt(c, "기체 B", BX + BW * 3 / 4, 58, 24, CB, "center", true);
        for (i = 0; i < st.p.length; i++) { p = st.p[i]; dot(c, p.x, p.y, R, p.side ? CB : CA, 1); dot(c, p.x - 2, p.y - 2, 2, "#ffffff", 0.4); }
        if (bottom > BY + 4) {
          ln(c, MID, BY, MID, bottom, P.ink, 7, 1);
          chip(c, "칸막이", MID, 56, 24, P.ink, P.card, "center", 0.9, P.line);
        } else {
          ln(c, MID, BY, MID, BY + 10, P.ink, 7, 1); txt(c, "칸막이를 열었어요", MID, 56, 24, P.muted, "center");
        }
        txt(c, "섞인 정도 " + mix + "%", 190, 436, 24, P.ink, "center", true);
        box(c, 280, 427, 260, 16, 8, P.sheet, 1, P.line, 2);
        if (mix > 0) box(c, 281, 428, Math.max(14, 258 * mix / 100), 14, 7, P.accent, 1);
        txt(c, "온도 " + cfg.temp, 650, 436, 24, P.muted, "center", true);
      },
      final: function (st, cfg) { var i; for (i = 0; i < 80; i++) this.step(st, 0.03, cfg); },
      ctrls: function (A) {
        return [
          { t: "btn", text: function () { return A.cfg.open ? "칸막이 닫기" : "칸막이 열기"; }, on: function () { A.set("open", !A.cfg.open); } },
          { t: "btn", text: "처음부터", on: function () { A.cfg.open = false; A.reset(); } },
          { t: "range", k: "temp", label: "온도", min: 0, max: 100, step: 1 }
        ];
      }
    };
  })();

  /* ---------- 6. 물의 순환 ---------- */
  IMPL.watercycle = (function () {
    var EVAP = [[150, 318], [158, 225], [240, 150], [420, 112]];
    var RIVER = [[548, 176], [310, 327], [255, 334]];
    var GROUND = [[600, 196], [606, 300], [580, 408], [330, 410], [262, 412]];
    var CLOUD = [], i;
    for (i = 0; i <= 16; i++) CLOUD.push([482 + 38 * Math.cos(i * TAU / 16), 108 + 13 * Math.sin(i * TAU / 16)]);
    var NAMES = ["① 증발", "② 응결", "③ 강수", "④ 강·지하수"];
    var DESC = ["햇빛을 받은 바닷물이 수증기가 되어 올라가요(증발).", "수증기가 식어 작은 물방울이 되어 구름을 이뤄요(응결).",
      "물방울이 커져 비나 눈으로 내려요(강수).", "빗물이 강과 지하수가 되어 다시 바다로 흘러가요."];
    function frac(v) { return v - Math.floor(v); }
    function groundY(x) { return x <= 560 ? 330 - (x - 310) * 0.64 : 170 + (x - 560) * 0.386; }
    function along(pts, u) {
      var tot = 0, k, s, segs = [];
      for (k = 0; k < pts.length - 1; k++) { s = Math.sqrt(Math.pow(pts[k + 1][0] - pts[k][0], 2) + Math.pow(pts[k + 1][1] - pts[k][1], 2)); segs.push(s); tot += s; }
      u = frac(u) * tot;
      for (k = 0; k < segs.length - 1 && u > segs[k]; k++) u -= segs[k];
      s = segs[k] ? u / segs[k] : 0;
      return [lerp(pts[k][0], pts[k + 1][0], s), lerp(pts[k][1], pts[k + 1][1], s)];
    }
    function flow(c, pts, on, P) {
      var a = pts[pts.length - 2], b = pts[pts.length - 1];
      pl(c, pts, on ? P.accent : P.muted, on ? 5 : 3, on ? 0.9 : 0.35, [12, 9]);
      arrowHead(c, b[0], b[1], Math.atan2(b[1] - a[1], b[0] - a[0]), on ? 18 : 13, on ? P.accent : P.muted, on ? 0.95 : 0.4);
    }
    function drops(c, pts, n, ph, a, k) {
      var j, q;
      for (j = 0; j < n; j++) { q = along(pts, ph * k + j / n); dot(c, q[0], q[1], 5, "#3aa0ff", a, "#ffffff", 1); }
    }
    return {
      meta: {
        id: "watercycle", name: "물의 순환", desc: "바다→증발→구름(응결)→비(강수)→강·지하수→바다로 이어지는 물의 이동",
        defaults: { speed: 4, labels: true },
        fields: [
          { k: "speed", label: "속도(1~10)", type: "range", min: 1, max: 10, step: 1 },
          { k: "labels", label: "이름표", type: "select", options: [["true", "보이기"], ["false", "숨기기"]] }
        ]
      },
      init: function () { return { cy: 0, ph: 0 }; },
      step: function (st, dt, cfg) { st.ph += dt * cfg.speed / 4; st.cy = (st.cy + dt * cfg.speed / 12) % 4; },
      draw: function (c, st, cfg, P) {
        var s = Math.floor(st.cy) % 4, j, x, y, rg, sx, on, lab = cfg.labels;
        box(c, 0, 0, W, 330, 18, "#7fc4ff", 0.14);
        dot(c, 80, 75, 52, "#ffb020", 0.13); dot(c, 80, 75, 30, "#ffb020", 1);
        for (j = 0; j < 10; j++) ln(c, 80 + Math.cos(j * TAU / 10) * 38, 75 + Math.sin(j * TAU / 10) * 38, 80 + Math.cos(j * TAU / 10) * 52, 75 + Math.sin(j * TAU / 10) * 52, "#f59e0b", 3, 0.7);
        fp(c, [[310, 330], [560, 170], [780, 255], [780, 440], [310, 440]], "#6b9a56", 1);
        fp(c, [[528, 190], [560, 170], [588, 187], [570, 185], [556, 197], [542, 187]], "#ffffff", 0.9);
        c.save(); c.globalAlpha = 0.9; c.fillStyle = "#7a5c3e"; c.fillRect(310, 385, 470, 55); c.restore();
        c.save(); c.globalAlpha = 0.85; c.fillStyle = "#2f7fc1"; c.fillRect(20, 322, 292, 118); c.restore();
        ln(c, 22, 322, 312, 322, "#ffffff", 2, 0.5);
        /* 구름 */
        rg = s === 2 ? 0.6 : 0;
        function cloudPath() { c.beginPath(); c.moveTo(470, 118); c.arc(448, 118, 22, 0, TAU); c.moveTo(502, 100); c.arc(474, 100, 28, 0, TAU); c.moveTo(531, 108); c.arc(506, 108, 25, 0, TAU); c.moveTo(550, 119); c.arc(532, 119, 18, 0, TAU); }
        function cloudBase() { rr(c, 430, 114, 120, 24, 12); }
        c.save(); c.strokeStyle = "#8fa3c4"; c.lineWidth = 5; cloudPath(); c.stroke(); cloudBase(); c.stroke(); c.restore();
        for (j = 0; j < 2; j++) {
          c.save(); c.fillStyle = j ? "#9aa6bb" : "#eef3fb"; c.globalAlpha = j ? rg : 1;
          cloudPath(); c.fill(); cloudBase(); c.fill(); c.restore();
        }
        /* 흐름 화살표 */
        flow(c, EVAP, s === 0, P);
        pl(c, CLOUD, s === 1 ? P.accent : P.muted, s === 1 ? 4 : 2.5, s === 1 ? 0.9 : 0.3, [7, 6]);
        arrow(c, 490, 150, 490, groundY(490) - 12, s === 2 ? P.accent : P.muted, s === 2 ? 5 : 3, s === 2 ? 0.95 : 0.35, s === 2 ? 18 : 13, [12, 9]);
        flow(c, RIVER, s === 3, P); flow(c, GROUND, s === 3, P);
        /* 물방울 */
        drops(c, EVAP, 9, st.ph, s === 0 ? 0.95 : 0.3, 0.3); drops(c, CLOUD, 8, st.ph, s === 1 ? 0.95 : 0.3, 0.5);
        drops(c, RIVER, 8, st.ph, s === 3 ? 0.95 : 0.3, 0.3); drops(c, GROUND, 8, st.ph, s === 3 ? 0.95 : 0.3, 0.2);
        on = s === 2 ? 0.95 : 0.3;
        for (j = 0; j < 14; j++) {
          x = 456 + (j % 7) * 11 + (j < 7 ? 0 : 5); y = lerp(138, groundY(x) - 4, frac(st.ph * 0.9 + j * 0.37));
          ln(c, x, y - 8, x - 2, y, "#3aa0ff", 3, on);
        }
        if (lab) {
          txt(c, "바다", 150, 395, 24, "#ffffff", "center", true); txt(c, "지하수", 700, 415, 24, "#ffffff", "center", true);
          txt(c, "해", 80, 128, 24, P.muted, "center", true);
          var pos = [[96, 235], [480, 60], [640, 118], [650, 350]];
          for (j = 0; j < 4; j++) chip(c, NAMES[j], pos[j][0], pos[j][1], 24, j === s ? "#fff" : P.ink, j === s ? P.accent : P.card, "center", 1, j === s ? null : P.line);
          txt(c, DESC[s], 400, 24, 24, P.ink, "center", true);
        }
        sx = 0;
      },
      final: function (st) { st.cy = 0.5; st.ph = 0.6; },
      ctrls: function (A) {
        return [{ t: "range", k: "speed", label: "속도", min: 1, max: 10, step: 1 },
          { t: "btn", text: "이름표", on: function () { A.set("labels", !A.cfg.labels); }, active: function () { return A.cfg.labels; } }];
      }
    };
  })();

  /* ---------- 7. 지도 위 이동 경로 ---------- */
  IMPL.route = (function () {
    var URLOK = /^(https?:\/\/|\/uploads\/|data:image\/)/i;
    function geom(cfg) {
      var pts = cfg.points.map(function (p) { return [40 + p.x * 7.2, 55 + p.y * 3.8]; }), cum = [0], i;
      for (i = 1; i < pts.length; i++) cum.push(cum[i - 1] + Math.sqrt(Math.pow(pts[i][0] - pts[i - 1][0], 2) + Math.pow(pts[i][1] - pts[i - 1][1], 2)));
      return { pts: pts, cum: cum, total: cum[cum.length - 1] };
    }
    /* 이름표 자리 찾기: 오른쪽 위·아래, 왼쪽 위·아래 순서로 비어 있는 자리를 고른다. 자리가 없으면 이름표를 생략한다(번호 점은 항상 그림) */
    function labelSpot(s, x, y, taken) {
      var t = fit(s, 24, 300), w = tw(t, 24) + 28, cand = [[x + 22, y - 30], [x + 22, y + 30], [x - 22 - w, y - 30], [x - 22 - w, y + 30]], i, l, tp, q, j, ok;
      for (i = 0; i < cand.length; i++) {
        l = cand[i][0]; tp = cand[i][1] - 20;
        ok = l >= 8 && l + w <= W - 8 && tp >= 8 && tp + 40 <= H - 8;
        for (j = 0; ok && j < taken.length; j++) {
          q = taken[j];
          if (l < q.r + 4 && l + w > q.l - 4 && tp < q.b + 4 && tp + 40 > q.t - 4) ok = false;
        }
        if (ok) { taken.push({ l: l, r: l + w, t: tp, b: tp + 40 }); return { l: l, t: tp, w: w, s: t }; }
      }
      return null;
    }
    function mapBack(c, P) {
      var r = rng(5), i, j, n, k, cx, cy, rad, pts;
      for (i = 40; i < W; i += 80) ln(c, i, 14, i, H - 14, P.line, 1, 0.45);
      for (i = 62; i < H; i += 62) ln(c, 14, i, W - 14, i, P.line, 1, 0.45);
      for (k = 0; k < 4; k++) {
        cx = 120 + k * 180 + r() * 60; cy = 140 + r() * 220; rad = 70 + r() * 60; pts = [];
        for (j = 0; j < 14; j++) { n = rad * (0.65 + r() * 0.5); pts.push([cx + n * 1.3 * Math.cos(j * TAU / 14), cy + n * 0.8 * Math.sin(j * TAU / 14)]); }
        fp(c, pts, P.accent2, 0.09);
      }
    }
    return {
      meta: {
        id: "route", name: "지도 위 이동 경로", desc: "지도 위에 점선 경로가 그려지고 지점 이름표가 차례로 나타남",
        defaults: { points: "22,35,서울 1919\n50,62,상하이 1919\n78,40,충칭 1940", bg: "", speed: 4, loop: false },
        fields: [
          { k: "points", label: "지점(x,y,이름)", type: "lines", hint: "줄마다 x,y,이름 (x·y는 0~100) 예: 80,20,상하이 1919" },
          { k: "bg", label: "배경 그림 주소", type: "text", maxLen: 3000000 },
          { k: "speed", label: "속도(1~10)", type: "range", min: 1, max: 10, step: 1 },
          { k: "loop", label: "반복", type: "select", options: [["false", "한 번만"], ["true", "계속 반복"]] }
        ]
      },
      parse: {
        points: function (v) {
          var arr = lineList(v), out = [], i, it, p, x, y, lab;
          for (i = 0; i < arr.length && out.length < 12; i++) {
            it = arr[i];
            if (typeof it === "string") { p = it.split(","); x = N(p[0]); y = N(p[1]); lab = p.slice(2).join(",").trim(); }
            else if (it && typeof it === "object") { x = N(it.x); y = N(it.y); lab = it.label === undefined || it.label === null ? "" : String(it.label).trim(); }
            else continue;
            if (!isNaN(x) && !isNaN(y)) out.push({ x: clamp(x, 0, 100), y: clamp(y, 0, 100), label: lab.slice(0, 40) });
          }
          return out.length >= 2 ? out : null;
        }
      },
      post: function (cfg) { if (cfg.bg && !URLOK.test(cfg.bg)) cfg.bg = ""; },
      init: function (cfg, A) {
        var st = { d: 0, hold: 0, t: 0, img: null, ok: false };
        if (cfg.bg && g.Image && A && A.redraw) {
          st.img = new g.Image();
          st.img.onload = function () { st.ok = true; A.redraw(); };
          st.img.src = cfg.bg;
        }
        return st;
      },
      step: function (st, dt, cfg) {
        var G = geom(cfg);
        st.t += dt;
        if (st.d < G.total + 40) { st.d += cfg.speed * 30 * dt; return true; }
        if (cfg.loop) { st.hold += dt; if (st.hold > 1.4) { st.hold = 0; st.d = 0; } return true; }
        return false;
      },
      draw: function (c, st, cfg, P) {
        var G = geom(cfg), i, pts = [G.pts[0]], head, a, x, y, w, cw, lx, ly, lab, al, ang;
        if (cfg.bg && c.isSvg) c.imageUrl(cfg.bg, 0, 0, W, H, 18);
        else if (cfg.bg && st.img && st.ok) {
          c.save(); rr(c, 0, 0, W, H, 18); c.clip();
          a = Math.max(W / st.img.naturalWidth, H / st.img.naturalHeight);
          c.drawImage(st.img, (st.img.naturalWidth - W / a) / 2, (st.img.naturalHeight - H / a) / 2, W / a, H / a, 0, 0, W, H);
          c.restore();
        } else mapBack(c, P);
        for (i = 1; i < G.pts.length; i++) {
          if (st.d >= G.cum[i]) pts.push(G.pts[i]);
          else { a = (st.d - G.cum[i - 1]) / (G.cum[i] - G.cum[i - 1]); pts.push([lerp(G.pts[i - 1][0], G.pts[i][0], a), lerp(G.pts[i - 1][1], G.pts[i][1], a)]); break; }
        }
        head = pts[pts.length - 1];
        pl(c, pts, P.card, 10, 0.75); pl(c, pts, P.accent, 5, 1, [13, 10]);
        var taken = G.pts.map(function (p) { return { l: p[0] - 18, r: p[0] + 18, t: p[1] - 18, b: p[1] + 18 }; }), spots = [];
        for (i = 0; i < G.pts.length; i++) spots.push(cfg.points[i].label ? labelSpot(cfg.points[i].label, G.pts[i][0], G.pts[i][1], taken) : null);
        for (i = 0; i < G.pts.length; i++) {
          al = clamp((st.d - G.cum[i]) / 50 + (i === 0 ? 0.3 : 0), 0, 1);
          if (al <= 0) continue;
          x = G.pts[i][0]; y = G.pts[i][1];
          dot(c, x, y, 18, P.card, al, P.accent, 4.5); txt(c, i + 1, x, y, 24, P.ink, "center", true, al);
          if (spots[i]) {
            box(c, spots[i].l, spots[i].t, spots[i].w, 40, 20, P.card, al * 0.95, P.accent, 2);
            txt(c, spots[i].s, spots[i].l + spots[i].w / 2, spots[i].t + 20, 24, P.ink, "center", true, al);
          }
        }
        if (st.d < G.total + 40) {
          dot(c, head[0], head[1], 17 + 3 * Math.sin(st.t * 8), P.accent, 0.25); dot(c, head[0], head[1], 8, P.accent, 1, "#ffffff", 3);
        }
        ang = 0; w = 0;
      },
      final: function (st, cfg) { st.d = geom(cfg).total + 100; },
      ctrls: function (A) {
        return [{ t: "btn", text: "다시 그리기", on: function () { A.replay(); } },
          { t: "range", k: "speed", label: "속도", min: 1, max: 10, step: 1 },
          { t: "btn", text: "반복", on: function () { A.set("loop", !A.cfg.loop); }, active: function () { return A.cfg.loop; } }];
      }
    };
  })();

  /* ---------- 8. 그래프가 그려지기 ---------- */
  IMPL.graph = (function () {
    var X0 = 110, X1 = 740, Y0 = 90, Y1 = 365;
    function geom(cfg) {
      var d = cfg.data, n = d.length, mn = 0, mx = 0, i, lo, hi, step, ticks = [], v, pts = [], spacing, need, skip, a = N(cfg.ymin), b = N(cfg.ymax), flip, top;
      for (i = 0; i < n; i++) { mn = Math.min(mn, d[i].y); mx = Math.max(mx, d[i].y); }
      /* 세로 눈금 끝(ymin · ymax)을 정해 주면 그 범위까지 넓힌다: 나란히 놓은 두 그래프에 같은 값을 적으면 눈금이 같아져 폭·높이를 견줄 수 있다.
         자료가 잘리지 않게 자료 범위보다 좁히지는 않는다 */
      if (!isNaN(a)) mn = Math.min(mn, a);
      if (!isNaN(b)) mx = Math.max(mx, b);
      if (mx === mn) mx = mn + 1;
      step = nice((mx - mn) / 5);
      lo = Math.floor(mn / step + 1e-9) * step; hi = Math.ceil(mx / step - 1e-9) * step;
      for (v = lo; v <= hi + step * 0.01; v += step) ticks.push(Math.round(v * 1000) / 1000);
      /* 값이 모두 0 이하면(y=−x²) 가로축이 맨 위에 온다: 가로 이름을 축 바로 위에 적을 자리만큼 그림을 내린다(flip) */
      flip = hi <= 0; top = flip ? Y0 + 28 : Y0;
      for (i = 0; i < n; i++) pts.push([X0 + 34 + i * (X1 - X0 - 68) / (n - 1), Y1 - (d[i].y - lo) / (hi - lo) * (Y1 - top)]);
      /* 점이 많으면 값 칩·가로 이름을 건너뛰어(skip) 서로 겹치지 않게 한다. 실제로 적을 값들의 너비로 가장 작은 건너뛰기를 고른다
         (적지 않을 값 '-6.25' 때문에 세 칸씩 건너뛰어 정수 자리에 값이 붙지 않던 것) */
      spacing = n > 1 ? (X1 - X0 - 68) / (n - 1) : 1;
      for (skip = 1; skip < n; skip++) {
        need = 0;
        for (i = 0; i < n; i += skip) need = Math.max(need, tw(fmtNum(d[i].y) + (cfg.unit || ""), 24) + 26);
        if (need + 8 <= spacing * skip) break;
      }
      return { lo: lo, hi: hi, ticks: ticks, pts: pts, skip: skip, flip: flip, top: top, base: Y1 - (0 - lo) / (hi - lo) * (Y1 - top) };
    }
    function yOf(G, v) { return Y1 - (v - G.lo) / (G.hi - G.lo) * (Y1 - G.top); }
    return {
      meta: {
        id: "graph", name: "그래프가 그려지기", desc: "꺾은선 그래프가 왼쪽부터 그려지며 점마다 값이 나타남",
        defaults: { title: "월|평균 기온", data: "1월,3\n2월,5\n3월,9\n4월,14\n5월,18\n6월,22", unit: "℃", ymin: "", ymax: "", speed: 4 },
        fields: [
          { k: "title", label: "축 이름(x축|y축)", type: "text" },
          { k: "data", label: "자료(이름,값)", type: "lines", hint: "줄마다 이름,값 예: 1월,3" },
          { k: "unit", label: "단위", type: "text", maxLen: 12 },
          { k: "ymin", label: "세로 눈금 아래 끝(비우면 자동)", type: "text", maxLen: 12 },
          { k: "ymax", label: "세로 눈금 위 끝(비우면 자동)", type: "text", maxLen: 12 },
          { k: "speed", label: "속도(1~10)", type: "range", min: 1, max: 10, step: 1 }
        ]
      },
      parse: {
        data: function (v) {
          var arr = lineList(v), out = [], i, it, idx, nm, y;
          for (i = 0; i < arr.length && out.length < 24; i++) {
            it = arr[i];
            if (typeof it === "string") { idx = it.lastIndexOf(","); if (idx < 0) continue; nm = it.slice(0, idx).trim(); y = N(it.slice(idx + 1)); }
            else if (it && typeof it === "object") { nm = String(it.x === undefined || it.x === null ? "" : it.x).trim(); y = N(it.y); }
            else continue;
            if (!isNaN(y)) out.push({ x: nm.slice(0, 12), y: y });
          }
          return out.length >= 2 ? out : null;
        }
      },
      init: function () { return { p: 0, t: 0 }; },
      step: function (st, dt, cfg) {
        var last = cfg.data.length - 1;
        st.t += dt;
        if (st.p >= last) { st.p = last; return false; }
        st.p = Math.min(last, st.p + dt * cfg.speed * 0.3);
        return true;
      },
      draw: function (c, st, cfg, P) {
        var G = geom(cfg), n = cfg.data.length, i, pts = [], k, a, parts = String(cfg.title).split("|"), xT, yT, area, lab, al, y, skip;
        if (parts.length > 1) { xT = parts[0].trim(); yT = parts.slice(1).join("|").trim(); }
        else { xT = ""; yT = ""; if (parts[0].trim()) txt(c, fit(parts[0].trim(), 24, 600), 400, 40, 24, P.ink, "center", true); }
        if (yT || cfg.unit) txt(c, fit((yT || "") + (cfg.unit ? (yT ? " (" : "(") + cfg.unit + ")" : ""), 24, 330), X0 - 30, 56, 24, P.ink, "left", true);
        /* 가로축이 맨 위에 올 때(flip)는 가로축 이름·가로 이름도 축 곁(위쪽)에 적는다: 축은 위, 이름은 아래에 따로 놓이던 것 */
        if (xT) txt(c, fit(xT, 24, 200), X1, G.flip ? 56 : 428, 24, P.ink, "right", true);
        for (i = 0; i < G.ticks.length; i++) {
          y = yOf(G, G.ticks[i]);
          ln(c, X0, y, X1, y, P.line, 1.5, G.ticks[i] === 0 ? 1 : 0.7);
          txt(c, fmtNum(G.ticks[i]), X0 - 12, y, 24, P.muted, "right");
        }
        ln(c, X0, G.flip ? G.base : Y0 - 8, X0, Y1, P.ink, 2.5, 0.8); ln(c, X0, G.base, X1, G.base, P.ink, 2.5, 0.8);
        skip = G.skip;
        for (i = 0; i < n; i += skip) txt(c, fit(cfg.data[i].x, 24, (X1 - X0) / n * skip - 14), G.pts[i][0], G.flip ? G.base - 26 : Y1 + 30, 24, P.ink, "center");
        pts.push(G.pts[0]);
        for (i = 1; i < n; i++) {
          if (st.p >= i) pts.push(G.pts[i]);
          else if (st.p > i - 1) { a = st.p - (i - 1); pts.push([lerp(G.pts[i - 1][0], G.pts[i][0], a), lerp(G.pts[i - 1][1], G.pts[i][1], a)]); break; }
          else break;
        }
        if (pts.length >= 2) {
          area = pts.slice(); area.push([pts[pts.length - 1][0], G.base]); area.push([pts[0][0], G.base]);
          fp(c, area, P.accent, 0.12); pl(c, pts, P.accent, 5, 1);
        }
        for (i = 0; i < n; i++) {
          al = clamp((st.p - i) * 3 + 1, 0, 1);
          if (al <= 0) continue;
          dot(c, G.pts[i][0], G.pts[i][1], 8, P.card, al, P.accent, 4);
          if (i % skip !== 0) continue;
          lab = fmtNum(cfg.data[i].y) + (cfg.unit || "");
          /* 값 칩은 점 위에. 위가 모자라거나, 가로축이 맨 위라 위쪽에 가로 이름이 있으면(flip) 점 아래에 */
          k = G.flip || G.pts[i][1] - 32 < Y0 - 20 ? G.pts[i][1] + 32 : G.pts[i][1] - 32;
          chip(c, lab, G.pts[i][0], k, 24, "#ffffff", P.accent, "center", al);
        }
        if (st.p < n - 1 && pts.length) dot(c, pts[pts.length - 1][0], pts[pts.length - 1][1], 6, P.accent, 1, "#ffffff", 2);
      },
      final: function (st, cfg) { st.p = cfg.data.length - 1; },
      ctrls: function (A) {
        return [{ t: "btn", text: "다시 그리기", on: function () { A.replay(); } }, { t: "range", k: "speed", label: "속도", min: 1, max: 10, step: 1 }];
      }
    };
  })();

  /* ================= 과목에 상관없이 쓰는 일반형 5가지 ================= */

  /* ---------- 9. 순환 ---------- */
  IMPL.cycle = (function () {
    var CX = 400, CY = 240;
    /* 단계가 5개 이상이면 좌우 이름표가 가운데 글을 덮는다: 가로로 긴 고리(240×170)에 놓는다 */
    /* 단계가 적을 때도 가로로 긴 고리에 놓는다: 판(800×500)이 가로로 길어 둥근 고리(반지름 160)는 판 가운데에 작게 몰렸다(2026-12-01 그림 판 속 빈 넓이) */
    function radii(n) { return n >= 5 ? [240, 170] : [230, 165]; }
    /* 화살표 이름들: 줄마다 하나(6개까지, 10자까지). "-" 는 그 화살표에 이름을 붙이지 않는다는 뜻 */
    function arrowNames(v) {
      var arr = lineList(v), out = [], i, t;
      for (i = 0; i < arr.length && out.length < 6; i++) { t = String(arr[i] && typeof arr[i] === "object" ? (arr[i].label || arr[i].name || "") : arr[i]).trim().slice(0, 10); out.push(t === "-" || t === "−" ? "" : t); }
      return out;
    }
    /* 고리 크기와 내용 구역(view): 단계 이름표 · 고리 · 흐름 이름을 둘러싼 상자에 여백을 둔 것.
       칸에 맞출 때 이 구역만 채워 그리므로 좁은 칸(장 표지 옆 칸)에서도 고리와 글자가 크게 보인다(판 800×500 전체를 줄여 넣으면 둘레 여백만큼 작아졌다).
       세로로 긴 칸(가로/세로 1.4 미만)에서는 고리를 세로로 늘려 칸 모양에 맞춘다(둥근 고리까지) */
    function geom(cfg, asp) {
      var n = cfg.steps.length, RR = radii(n), RX = RR[0], RY = RR[1], pill = n >= 5 ? 180 : 200, A0 = n === 2 ? Math.PI : -HP, pw = 0, i, a, w, x, y,
        named = cfg.flowLabels.length || (cfg.back && cfg.backLabels.length), m = named ? 26 : 14, pad = 20, x0, x1, y0, y1;
      for (i = 0; i < n; i++) pw = Math.max(pw, Math.min(pill, tw(cfg.steps[i], 24) / BOOST + 36));
      if (asp < 1.4) RY = clamp(((2 * RX + pw) / asp - 60) / 2, RY, RX);
      x0 = CX - RX - m; x1 = CX + RX + m; y0 = CY - RY - m; y1 = CY + RY + m;
      for (i = 0; i < n; i++) {
        a = A0 + i * TAU / n; x = CX + RX * Math.cos(a); y = CY + RY * Math.sin(a); w = Math.min(pill, tw(cfg.steps[i], 24) / BOOST + 36);
        x0 = Math.min(x0, x - w / 2); x1 = Math.max(x1, x + w / 2); y0 = Math.min(y0, y - 30); y1 = Math.max(y1, y + 30);
      }
      /* 왼쪽 위 흐름 이름(flow · backFlow)이 있으면 그 자리까지 */
      if (cfg.flow || (cfg.back && cfg.backFlow)) { x0 = Math.min(x0, 36); y0 = Math.min(y0, 28); }
      return { RX: RX, RY: RY, pill: pill, view: [x0 - pad, y0 - pad, x1 - x0 + pad * 2, y1 - y0 + pad * 2] };
    }
    function hit(a, b, pad) { return a[0] < b[2] + pad && a[2] > b[0] - pad && a[1] < b[3] + pad && a[3] > b[1] - pad; }
    return {
      meta: {
        id: "cycle", name: "순환", desc: "2~6단계가 원을 이루고 표시가 돌며 지금 단계를 밝힘. 안쪽에 반대 방향 흐름을 겹칠 수 있음 (한살이·경제 순환·글쓰기 과정·계절)",
        defaults: { steps: "알\n애벌레\n번데기\n나비", center: "나비의 한살이", back: false, flow: "", backFlow: "", flowLabels: "", backLabels: "", speed: 4 },
        fields: [
          { k: "steps", label: "단계(줄마다 하나, 2~6개)", type: "lines", hint: "줄마다 단계 이름 예: 알" },
          { k: "center", label: "가운데 글(선택)", type: "text", maxLen: 40 },
          { k: "back", label: "반대 방향 흐름(안쪽 고리)", type: "select", options: [["false", "없음(한 방향)"], ["true", "있음(두 겹 순환)"]] },
          { k: "flow", label: "바깥 흐름 이름(선택)", type: "text", maxLen: 12 },
          { k: "backFlow", label: "안쪽 흐름 이름(선택)", type: "text", maxLen: 12 },
          { k: "flowLabels", label: "바깥 화살표마다 이름(선택)", type: "lines", hint: "줄마다 하나, 단계 순서대로(첫 줄 = 1단계 → 2단계 화살표). 건너뛸 화살표는 -" },
          { k: "backLabels", label: "안쪽 화살표마다 이름(선택)", type: "lines", hint: "줄마다 하나, 같은 구간의 반대 방향(첫 줄 = 2단계 → 1단계 화살표). 건너뛸 화살표는 -" },
          { k: "speed", label: "속도(1~10)", type: "range", min: 1, max: 10, step: 1 }
        ]
      },
      parse: {
        steps: function (v) {
          var arr = lineList(v), out = [], i, s;
          for (i = 0; i < arr.length && out.length < 6; i++) {
            s = typeof arr[i] === "object" && arr[i] ? (arr[i].label || arr[i].name || "") : arr[i];
            s = String(s).trim().slice(0, 24);
            if (s) out.push(s);
          }
          /* 두 단계도 받는다(가계 ↔ 기업처럼 둘이 주고받는 순환) */
          return out.length >= 2 ? out : null;
        },
        flowLabels: arrowNames, backLabels: arrowNames
      },
      view: function (cfg, asp) { return geom(cfg, asp).view; },
      /* 그림 속 글(단계 이름표)은 꼬리표 하한 24(장면 px)를 지킨다: 좁은 칸에서는 이 크기까지 글자를 키운다 */
      boost: 1.3, floor: 24,
      init: function () { return { pos: 0 }; },
      step: function (st, dt, cfg) { st.pos = (st.pos + dt * cfg.speed / 8) % cfg.steps.length; },
      draw: function (c, st, cfg, P) {
        var n = cfg.steps.length, i, a, a0, a1, pts, k, idx = Math.floor(st.pos) % n, fr = st.pos - Math.floor(st.pos), u = smooth((fr - 0.6) / 0.4),
          act = u > 0.5 ? (idx + 1) % n : idx, gap = n <= 4 ? 0.4 : 0.3, x, y, w, lines, y0, on, m, G = geom(cfg, ASPECT), RX = G.RX, RY = G.RY, V = G.view,
          /* 글자를 키운 칸에서는 이름표 너비 한도도 같이 키운다(키운 글자가 말줄임으로 잘리지 않게) */
          pill = G.pill * BOOST,
          pitch = lh(30), last, halo,
          /* 글자를 키워야 하는 좁은 칸에서는 진행 표시 줄("1 / 5 단계")을 빼고 가운데 글만 둔다 */
          showStep = BOOST <= 1,
          /* 두 단계는 왼쪽·오른쪽에 마주 놓는다(위·아래보다 주고받는 모습이 잘 보인다). 그 밖에는 맨 위부터 */
          A0 = n === 2 ? Math.PI : -HP, FL = cfg.flowLabels, BL = cfg.back ? cfg.backLabels : [],
          /* 화살표 이름을 붙일 때는 두 고리 사이를 조금 벌려 이름표 두 개가 위아래로 들어가게 한다 */
          IN = BL.length && FL.length ? 52 : 40, ly, idle, taken = [], cw, r, t, s, q, tries, px, py, done;
        for (i = 0; i < n; i++) {
          a0 = A0 + i * TAU / n + gap; a1 = A0 + (i + 1) * TAU / n - gap; pts = [];
          for (k = 0; k <= 12; k++) { a = lerp(a0, a1, k / 12); pts.push([CX + RX * Math.cos(a), CY + RY * Math.sin(a)]); }
          on = i === idx && u > 0; last = pts[12];
          /* 두 겹 순환에서는 쉬는 바깥 화살표도 바깥 흐름 색으로(옅게): 안쪽 흐름(다른 색)과 색으로 나뉘어 보이게 */
          idle = cfg.back ? P.accent : P.muted;
          /* 바탕 없이 그릴 때(clear): 화살표 밑에 판 색 띠를 먼저 깐다. 장면 바탕이 강조색·짙은 색이면(장 표지) 옅은 회색 화살표와 강조색 화살표가
             바탕에 묻혀 이름표와 점만 보였다(2026-12-02 실제 AI 3차 평가 ⑩ 5번 장 표지). 쉬는 화살표도 조금 더 또렷하게 그린다 */
          if (c.halo) {
            pl(c, pts, c.halo, on ? 12 : 10, 0.9);
            arrowHead(c, last[0], last[1], Math.atan2(last[1] - pts[11][1], last[0] - pts[11][0]), on ? 26 : 22, c.halo, 0.9);
          }
          pl(c, pts, on ? P.accent : idle, on ? 6 : 4, on ? 1 : (c.halo ? 0.85 : 0.5));
          arrowHead(c, last[0], last[1], Math.atan2(last[1] - pts[11][1], last[0] - pts[11][0]), on ? 18 : 14, on ? P.accent : idle, on ? 1 : (c.halo ? 0.9 : 0.6));
          /* 반대 방향 흐름(back): 안쪽에 한 겹 더, 점선으로 거꾸로 돈다(돈 ↔ 상품처럼 서로 반대로 도는 두 흐름) */
          if (!cfg.back) continue;
          pts = [];
          for (k = 0; k <= 12; k++) { a = lerp(a0, a1, k / 12); pts.push([CX + (RX - IN) * Math.cos(a), CY + (RY - IN) * Math.sin(a)]); }
          /* 바깥 화살표가 지나는 바로 그 구간에서 안쪽 화살표가 거꾸로 지난다(가계 → 기업으로 일이 갈 때 기업 → 가계로 돈이 온다) */
          on = i === idx && u > 0;
          pl(c, pts, P.accent2, on ? 5 : 3.5, on ? 1 : 0.55, [9, 7]);
          arrowHead(c, pts[0][0], pts[0][1], Math.atan2(pts[0][1] - pts[1][1], pts[0][0] - pts[1][0]), on ? 17 : 13, P.accent2, on ? 1 : 0.7);
        }
        m = A0 + (idx + u) * TAU / n;
        dot(c, CX + RX * Math.cos(m), CY + RY * Math.sin(m), 20, P.accent, 0.22); dot(c, CX + RX * Math.cos(m), CY + RY * Math.sin(m), 10, P.accent, 1, "#ffffff", 3);
        if (cfg.back) { m = A0 + (idx + 1 - u) * TAU / n; dot(c, CX + (RX - IN) * Math.cos(m), CY + (RY - IN) * Math.sin(m), 8, P.accent2, 1, "#ffffff", 3); }
        for (i = 0; i < n; i++) {
          a = A0 + i * TAU / n; x = CX + RX * Math.cos(a); y = CY + RY * Math.sin(a);
          w = Math.min(pill, tw(cfg.steps[i], 24) + 36 * BOOST); on = i === act;
          /* 바탕 없이 그릴 때(clear) 지금 단계 이름표는 판 색 테두리를 두른다: 장면 바탕이 강조색이면(장 표지) 이름표가 바탕에 묻혀 글자만 떠 보였다 */
          box(c, x - w / 2, y - 30, w, 60, 30, on ? P.accent : P.card, 1, on ? (c.halo ? P.card : P.accent) : P.line, 2.5);
          txt(c, fit(cfg.steps[i], 24, w - 24), x, y, 24, on ? "#ffffff" : P.ink, "center", true);
          taken.push([x - w / 2, y - 30, x + w / 2, y + 30]);
        }
        /* 가운데 글: 위아래 이름표(높이 60) 사이에 들어가는 줄 수만 쓴다. 진행 표시("1 / 4 단계")가 그 아래 한 줄 */
        lines = cfg.center ? wrap(cfg.center, 24, n >= 5 ? 230 : 190, Math.max(1, Math.min(3, Math.floor((2 * RY - 96) / pitch) - 1))) : [];
        y0 = CY - (lines.length + (showStep ? 1 : 0)) * pitch / 2;
        cw = showStep ? tw((n) + " / " + n + " 단계", 24) : 0;
        for (i = 0; i < lines.length; i++) cw = Math.max(cw, tw(lines[i], 24));
        /* 바탕 없이 그릴 때(clear): 가운데 글은 글자마다 테두리를 두르지 않고 판 색 바탕 한 장 위에 적는다(굵은 테두리에 글자가 뭉개져 보였다) */
        halo = c.halo;
        if (halo && cw) { box(c, CX - cw / 2 - 18, y0 - 8, cw + 36, (lines.length + (showStep ? 1 : 0)) * pitch + 16, 18, P.card, 0.94); c.halo = null; }
        for (i = 0; i < lines.length; i++) txt(c, lines[i], CX, y0 + i * pitch + pitch / 2, 24, P.ink, "center", true);
        if (showStep) txt(c, (act + 1) + " / " + n + " 단계", CX, y0 + lines.length * pitch + pitch / 2, 24, P.muted, "center");
        c.halo = halo;
        /* 흐름 이름(선택): 왼쪽 위 귀퉁이에 화살표 견본과 함께. 이름을 주지 않으면 적지 않는다 */
        ly = 30;
        if (cfg.flow) { arrow(c, 24, ly, 66, ly, P.accent, 4, 1, 13); txt(c, fit(cfg.flow, 24, 180), 76, ly, 24, P.ink, "left", true); taken.push([20, ly - lh(16), 76 + tw(fit(cfg.flow, 24, 180), 24), ly + lh(16)]); ly += lh(36); }
        if (cfg.back && cfg.backFlow) { arrow(c, 66, ly, 24, ly, P.accent2, 3.5, 1, 13, [9, 7]); txt(c, fit(cfg.backFlow, 24, 180), 76, ly, 24, P.ink, "left", true); taken.push([20, ly - lh(16), 76 + tw(fit(cfg.backFlow, 24, 180), 24), ly + lh(16)]); }
        /* 화살표마다 이름(flowLabels · backLabels): 그 화살표 위(가운데 → 앞·뒤로 조금 옮긴 자리 → 고리 바깥·안쪽)에서
           단계 이름표 · 가운데 글 · 흐름 이름 · 먼저 놓은 이름과 겹치지 않는 첫 자리에 놓는다. 자리가 없으면 그 이름은 적지 않는다 */
        if (!FL.length && !BL.length) return;
        taken.push([CX - cw / 2, y0, CX + cw / 2, y0 + (lines.length + (showStep ? 1 : 0)) * pitch]);
        for (k = 0; k < 2; k++) {
          for (i = 0; i < n; i++) {
            s = (k ? BL : FL)[i];
            if (!s) continue;
            s = fit(s, 24, 150); w = tw(s, 24) + fs(24) * 1.1; q = fs(24) * 1.7;
            a0 = A0 + i * TAU / n + gap; a1 = A0 + (i + 1) * TAU / n - gap;
            tries = [[0.5, 0], [0.36, 0], [0.64, 0], [0.5, 1], [0.36, 1], [0.64, 1]]; done = false;
            for (t = 0; t < tries.length && !done; t++) {
              a = lerp(a0, a1, tries[t][0]);
              px = CX + (RX - (k ? IN : 0)) * Math.cos(a) + tries[t][1] * (k ? -34 : 34) * Math.cos(a);
              py = CY + (RY - (k ? IN : 0)) * Math.sin(a) + tries[t][1] * (k ? -34 : 34) * Math.sin(a);
              r = [px - w / 2, py - q / 2, px + w / 2, py + q / 2];
              if (r[0] < V[0] + 4 || r[2] > V[0] + V[2] - 4 || r[1] < V[1] + 4 || r[3] > V[1] + V[3] - 4) continue;
              done = !taken.some(function (o) { return hit(r, o, 4); });
            }
            if (!done) continue;
            taken.push(r);
            chip(c, s, px, py, 24, P.ink, P.card, "center", 1, k ? P.accent2 : P.accent);
          }
        }
      },
      final: function (st) { st.pos = 0.2; },
      ctrls: function (A) {
        return [{ t: "btn", text: "다음 단계", on: function () { var s = A.st(); s.pos = (Math.floor(s.pos) + 1) % A.cfg.steps.length; } },
          { t: "range", k: "speed", label: "속도", min: 1, max: 10, step: 1 }];
      }
    };
  })();

  /* ---------- 10. 과정 따라가기 ---------- */
  IMPL.process = (function () {
    /* plain: 단계 설명이 하나도 없는 그림(설명은 옆 글이 맡는다 — 편성 규칙). 설명 칸을 그리지 않으므로
       단계를 오르는 계단처럼 놓아 판 전체를 쓴다(판 위쪽에 작게 몰리고 아래가 비던 것, 2026-12-01 사용자 지적).
       단계가 적으면(3~4) 칸을 키워 이름이 한 줄에 들어가게 한다 */
    /* flat: 계단 대신 한 줄로(넓고 낮은 칸에서는 한 줄이 더 크게 보인다 — pick 이 칸 비로 고른다) */
    function layout(n, plain, flat) {
      var out = [], i, w, h, zig = n >= 6, gap, stair = !!plain && !zig && !flat, x;
      /* 지그재그(6단계 이상)는 위·아래 줄이 달라 칸을 넓게 잡아도 겹치지 않는다 */
      w = zig ? 170 : Math.min(n <= 3 ? 190 : n === 4 ? 152 : 140, (720 - (n - 1) * 30) / n);
      h = !zig && w >= 150 ? 92 : 80;
      gap = zig ? 0 : (720 - n * w) / Math.max(1, n - 1);
      if (!zig) gap = Math.min(gap, 44);
      for (i = 0; i < n; i++) {
        if (zig) { out.push([40 + w / 2 + i * (720 - w) / (n - 1), i % 2 ? 205 : 105]); continue; }
        x = 400 - (n * w + (n - 1) * gap) / 2 + w / 2 + i * (w + gap);
        out.push([x, stair ? lerp(350, 130, i / Math.max(1, n - 1)) : 142]);
      }
      return { pts: out, w: w, h: h, zig: zig, gap: gap, stair: stair, size: !zig && w >= 170 ? 28 : 24 };
    }
    function isPlain(cfg) { return !cfg.steps.some(function (s) { return s.note; }); }
    /* 내용이 있는 구역 [x, y, w, h]: 칸·번호 원·지금 단계 표시(·설명 칸)를 둘러싼 상자에 여백을 둔 것 */
    function bounds(L, plain) {
      var xs = L.pts.map(function (p) { return p[0]; }), ys = L.pts.map(function (p) { return p[1]; }), pad = 16;
      var x0 = Math.min.apply(null, xs) - L.w / 2 - 22, x1 = Math.max.apply(null, xs) + L.w / 2 + 8;
      var y0 = Math.min.apply(null, ys) - L.h / 2 - 22, y1 = Math.max.apply(null, ys) + L.h / 2 + 24;
      if (!plain) { x0 = Math.min(x0, 60); x1 = Math.max(x1, 740); y1 = (L.zig ? 274 + 146 : 262 + 164) + 4; }
      return [x0 - pad, y0 - pad, x1 - x0 + pad * 2, y1 - y0 + pad * 2];
    }
    /* 칸 비(가로/세로)에 맞는 배치: 설명 없는 5단계 이하 그림은 계단과 한 줄 가운데 칸에 더 크게 들어가는 쪽(같으면 계단) */
    function pick(cfg, asp) {
      var n = cfg.steps.length, plain = isPlain(cfg), A = layout(n, plain, false), B, va, vb, sa, sb;
      va = bounds(A, plain);
      if (!A.stair) return { L: A, view: va, plain: plain };
      B = layout(n, plain, true); vb = bounds(B, plain);
      sa = Math.min(asp / va[2], 1 / va[3]); sb = Math.min(asp / vb[2], 1 / vb[3]);
      return sb > sa * 1.05 ? { L: B, view: vb, plain: plain } : { L: A, view: va, plain: plain };
    }
    return {
      meta: {
        id: "process", name: "과정 따라가기", desc: "3~7단계가 순서대로 놓이고 표시가 단계마다 멈추며 이동, 지금 단계 설명이 아래에 나타남 (제정 과정·소화 과정·실험 절차·요리 순서)",
        defaults: { steps: "법안 발의|국회의원이나 정부가 법률안을 제출합니다.\n위원회 심사|해당 상임위원회에서 내용을 검토합니다.\n본회의 의결|국회의원 모두가 모여 표결합니다.\n정부 이송|의결된 법률안을 정부로 보냅니다.\n공포|대통령이 법률을 국민에게 알립니다.", speed: 4, loop: false },
        fields: [
          { k: "steps", label: "단계(이름|설명, 3~7개)", type: "lines", hint: "줄마다 이름|설명 (설명은 생략 가능) 예: 법안 발의|법률안을 제출합니다" },
          { k: "speed", label: "속도(1~10)", type: "range", min: 1, max: 10, step: 1 },
          { k: "loop", label: "반복", type: "select", options: [["false", "한 번만"], ["true", "계속 반복"]] }
        ]
      },
      parse: {
        steps: function (v) {
          var arr = lineList(v), out = [], i, it, p, lab, note;
          for (i = 0; i < arr.length && out.length < 7; i++) {
            it = arr[i];
            if (typeof it === "string") { p = it.indexOf("|"); lab = (p < 0 ? it : it.slice(0, p)).trim(); note = p < 0 ? "" : it.slice(p + 1).trim(); }
            else if (it && typeof it === "object") { lab = String(it.label || it.name || "").trim(); note = String(it.note || it.desc || "").trim(); }
            else continue;
            if (lab) out.push({ label: lab.slice(0, 24), note: note.slice(0, 160) });
          }
          return out.length >= 3 ? out : null;
        }
      },
      view: function (cfg, asp) { return pick(cfg, asp).view; },
      boost: 1.25,
      init: function () { return { pos: 0, t: 0 }; },
      step: function (st, dt, cfg) {
        var n = cfg.steps.length;
        st.t += dt;
        st.pos += dt * cfg.speed / 8;
        if (st.pos >= n) {
          if (cfg.loop) { st.pos = 0; return true; }
          st.pos = n - 1; return false;
        }
        return true;
      },
      draw: function (c, st, cfg, P) {
        var n = cfg.steps.length, K = pick(cfg, ASPECT), plain = K.plain, L = K.L, idx = Math.min(n - 1, Math.floor(st.pos)), fr = st.pos - Math.floor(st.pos),
          u = idx < n - 1 ? smooth((fr - 0.6) / 0.4) : 0, act = u > 0.5 ? idx + 1 : idx, i, p, q, t, th, x, y, lines, s, lab, k, mx, my, done;
        for (i = 0; i < n - 1; i++) {
          p = L.pts[i]; q = L.pts[i + 1];
          ln(c, p[0], p[1], q[0], q[1], i < act ? P.accent : P.muted, 5, i < act ? 0.8 : 0.4);
          th = L.zig ? 0.5 : (L.w / 2 + L.gap / 2) / (L.w + L.gap);
          arrowHead(c, lerp(p[0], q[0], th) + (L.zig ? 0 : 5), lerp(p[1], q[1], th), Math.atan2(q[1] - p[1], q[0] - p[0]), 15, i < act ? P.accent : P.muted, i < act ? 0.95 : 0.55);
        }
        for (i = 0; i < n; i++) {
          x = L.pts[i][0]; y = L.pts[i][1]; done = i < act; k = i === act;
          box(c, x - L.w / 2, y - L.h / 2, L.w, L.h, 14, k ? P.accent : P.card, 1, k ? P.accent : (done ? P.accent : P.line), 2.5);
          if (done) box(c, x - L.w / 2, y - L.h / 2, L.w, L.h, 14, P.accent, 0.16);
          lines = wrap(cfg.steps[i].label, L.size, L.w - 20, 2);
          for (t = 0; t < lines.length; t++) txt(c, lines[t], x, y + 4 + (t - (lines.length - 1) / 2) * lh(L.size + 6), L.size, k ? "#ffffff" : P.ink, "center", true);
          /* 번호 표시는 칸의 왼쪽 위 모서리에 걸쳐 놓아 글자와 겹치지 않게 한다 */
          dot(c, x - L.w / 2, y - L.h / 2, 17, k ? "#ffffff" : P.accent, 1);
          txt(c, i + 1, x - L.w / 2, y - L.h / 2, 24, k ? P.accent : "#ffffff", "center", true);
        }
        if (idx < n - 1) {
          p = L.pts[idx]; q = L.pts[idx + 1]; mx = lerp(p[0], q[0], u); my = lerp(p[1], q[1], u);
        } else { mx = L.pts[n - 1][0]; my = L.pts[n - 1][1]; }
        my += L.h / 2 + 14;
        fp(c, [[mx, my - 12], [mx - 10, my + 4], [mx + 10, my + 4]], P.accent, 1);
        /* 설명 칸: 설명이 하나도 없는 그림에는 그리지 않는다(빈 칸이 판을 차지하지 않게) */
        if (plain) return;
        box(c, 60, L.zig ? 274 : 262, 680, L.zig ? 146 : 164, 16, P.sheet, 1, P.line, 2);
        s = cfg.steps[act];
        txt(c, (act + 1) + ". " + fit(s.label, 26, 560), 84, L.zig ? 304 : 298, 26, P.accent, "left", true);
        lines = s.note ? wrap(s.note, 26, 630, 3) : [];
        for (i = 0; i < lines.length; i++) txt(c, lines[i], 84, (L.zig ? 342 : 340) + i * lh(31), 26, P.ink, "left");
      },
      final: function (st) { st.pos = 1; },
      ctrls: function (A) {
        return [{ t: "btn", text: "처음부터", on: function () { A.replay(); } },
          { t: "btn", text: "다음 단계", on: function () { var s = A.st(); s.pos = Math.min(A.cfg.steps.length - 1, Math.floor(s.pos) + 1); } },
          { t: "range", k: "speed", label: "속도", min: 1, max: 10, step: 1 },
          { t: "btn", text: "반복", on: function () { A.set("loop", !A.cfg.loop); }, active: function () { return A.cfg.loop; } }];
      }
    };
  })();

  /* ---------- 11. 수직선 ---------- */
  IMPL.numberline = (function () {
    var LX0 = 60, LX1 = 740, LY = 330;
    function sgn(v) { return (v < 0 ? "−" : "+") + Math.abs(v); }
    /* 수 읽기: "+5/7" 처럼 분수로 적어도 분자(칸 수)를 읽는다 */
    function num(v) {
      var m = /^\s*([+\-−]?)\s*(\d+)\s*\/\s*\d+\s*$/.exec(String(v));
      return m ? N(m[1] + m[2]) : N(String(v).replace(/\s+/g, ""));
    }
    function path(x0, x1, h, u, base) {
      var pts = [], k, n = Math.max(2, Math.round(u * 28)), t;
      base = base === undefined ? LY : base;
      for (k = 0; k <= n; k++) { t = u * k / n; pts.push([lerp(x0, x1, t), base - 8 - h * Math.sin(Math.PI * t)]); }
      return pts;
    }
    /* ---- 분수 글: 분자 · 가로줄 · 분모를 세로로 쌓아 교과서 모양으로 적는다 ----
       글 토막: { s: 글 } 또는 { n: 분자, d: 분모 }. 토막마다 col(색) · a(투명도)를 따로 줄 수 있다 */
    /* { w: 자연수, n, d } 는 대분수: 자연수를 분수 바로 왼쪽에 붙여 적는다 */
    function tokW(t, size) { return t.d !== undefined ? (t.w !== undefined ? tw(t.w, size) + fs(size) * 0.12 : 0) + Math.max(tw(t.n, size), tw(t.d, size)) + fs(size) * 0.24 : tw(t.s, size); }
    function runW(toks, size) { var w = 0, i; for (i = 0; i < toks.length; i++) w += tokW(toks[i], size) + (i ? fs(size) * 0.28 : 0); return w; }
    /* 토막들을 한 줄로 그린다. x 는 가운데(left 가 참이면 왼쪽 끝) */
    function run(c, toks, x, y, size, col, bold, left) {
      var f = fs(size), cx = left ? x : x - runW(toks, size) / 2, i, t, w, cc, a, fx;
      for (i = 0; i < toks.length; i++) {
        t = toks[i]; w = tokW(t, size); cc = t.col || col; a = t.a === undefined ? 1 : t.a;
        if (a > 0 && t.d !== undefined) {
          fx = cx;
          if (t.w !== undefined) { txt(c, t.w, cx, y, size, cc, "left", bold, a); fx = cx + tw(t.w, size) + f * 0.12; }
          txt(c, t.n, (fx + cx + w) / 2, y - f * 0.6, size, cc, "center", bold, a);
          ln(c, fx + 1, y, cx + w - 1, y, cc, Math.max(2, f * 0.09), a);
          txt(c, t.d, (fx + cx + w) / 2, y + f * 0.64, size, cc, "center", bold, a);
        } else if (a > 0) txt(c, t.s, cx + w / 2, y, size, cc, "center", bold, a);
        cx += w + f * 0.28;
      }
    }
    /* 눈금 v(1/D 가 몇 개인지)를 글 토막으로: 정수면 정수, 아니면 분수 v/D (약분하지 않는다 — 같은 분모로 세는 그림) */
    function val(v, D) {
      var m = String(Math.abs(v));
      if (v % D === 0) return [{ s: String(v / D).replace("-", "−") }];
      return (v < 0 ? [{ s: "−" }] : []).concat([{ n: m, d: String(D) }]);
    }
    function jumpDraw(c, st, cfg, P) {
      var mv = cfg.moves, n = mv.length, span = cfg.max - cfg.min, sc = (LX1 - LX0) / span, i, v, x, m, fr, u, pos = [cfg.start], k, a, h, pts, col, cnt, expr, size, cur, q, every, placed = [], cw, D = cfg.denom, chH = fs(24) * (D === 1 ? 1.7 : 2.5), cx, cy, hit, tries, cand, qx, qy, whole, lab, halo, toks,
        /* 선 높이: 분수 눈금은 숫자가 두 줄(분자·분모)이라 선을 조금 올려 아래 '시작' 이름표가 조절 막대에 가리지 않게 한다 */
        JY = D === 1 ? LY : LY - 22;
      every = sc >= 40 ? 1 : sc * 2 >= 40 ? 2 : Math.ceil(40 / sc);
      function xv(val) { return LX0 + (val - cfg.min) * sc; }
      for (i = 0; i < n; i++) pos.push(pos[i] + mv[i]);
      ln(c, LX0 - 20, JY, LX1 + 20, JY, P.ink, 4, 1); arrowHead(c, LX1 + 28, JY, 0, 14, P.ink, 1); arrowHead(c, LX0 - 28, JY, Math.PI, 14, P.ink, 1);
      for (v = cfg.min; v <= cfg.max; v++) {
        x = xv(v);
        /* 분수 눈금(denom 2 이상): 눈금 한 칸이 1/D. 정수 자리(D칸마다)는 굵은 눈금과 정수로, 그 사이는 분수(v/D)로 적는다 */
        if (D > 1) {
          whole = v % D === 0;
          ln(c, x, JY - (whole ? 11 : 7), x, JY + (whole ? 11 : 7), v === 0 ? P.accent : P.ink, whole ? 4 : 2.5, 1);
          if (whole) txt(c, String(v / D).replace("-", "−"), x, JY + 40, 28, v === 0 ? P.accent : P.ink, "center", true);
          else if (v % every === 0) run(c, val(v, D), x, JY + 40, 24, P.ink, false);
          continue;
        }
        ln(c, x, JY - (v === 0 ? 11 : 7), x, JY + (v === 0 ? 11 : 7), v === 0 ? P.accent : P.ink, v === 0 ? 4 : 2.5, 1);
        /* 눈금 숫자는 24 글자가 겹치지 않도록 몇 칸 건너서 쓴다(0은 항상 쓴다) */
        if (v === 0 || v % every === 0) txt(c, String(v).replace("-", "−"), x, JY + 30, 24, v === 0 ? P.accent : P.ink, "center", v === 0);
      }
      m = Math.min(Math.floor(st.k), n); fr = st.k - m; u = m < n ? clamp(fr / 0.85, 0, 1) : 1;
      dot(c, xv(cfg.start), JY, 7, P.muted, 1); chip(c, "시작", xv(cfg.start), JY + (D === 1 ? 68 : 94), 24, P.ink, P.card, "center", 1, P.line);
      for (i = 0; i <= Math.min(m, n - 1); i++) {
        if (i >= n) break;
        a = i < m ? 1 : smooth(u); if (a <= 0) continue;
        h = Math.min(150, clamp(30 + Math.abs(mv[i]) * sc * 0.3, 40, 110) + i * 20); col = mv[i] >= 0 ? P.accent : P.accent2;
        pts = path(xv(pos[i]), xv(pos[i + 1]), h, a, JY);
        pl(c, pts, col, 5, i < m ? 0.85 : 1, [10, 7]);
        /* 이름표 자리: 뛴 호의 꼭대기 위. 앞서 놓은 이름표와 겹치면 한 칸씩 위로 올린다(식 줄 아래까지만) */
        lab = [{ s: mv[i] < 0 ? "−" : "+" }].concat(val(Math.abs(mv[i]), D));
        cw = (D === 1 ? tw(sgn(mv[i]), 24) : runW(lab, 24)) + fs(24) * 1.1; cx = (xv(pos[i]) + xv(pos[i + 1])) / 2; cy = JY - 8 - h - (D === 1 ? 18 : chH / 2 + 6);
        /* 후보 자리를 차례로 본다: 제자리 → 위 한 칸 → 위 두 칸 → 옆(오른쪽·왼쪽) → 옆 위. 식 줄(위 끝 100)과 판 밖은 쓰지 않는다 */
        cand = [[0, 0], [0, -1], [0, -2], [1, 0], [-1, 0], [1, -1], [-1, -1], [2, 0], [-2, 0], [0, 1]];
        for (tries = 0; tries < cand.length; tries++) {
          qx = cx + cand[tries][0] * (cw + 6); qy = cy + cand[tries][1] * (chH + 4);
          if (qy - chH / 2 < 100 || qx - cw / 2 < 6 || qx + cw / 2 > W - 6) continue;
          hit = false;
          for (k = 0; k < placed.length; k++) if (Math.abs(placed[k][0] - qx) < (placed[k][2] + cw) / 2 + 4 && Math.abs(placed[k][1] - qy) < chH + 2) { hit = true; break; }
          if (!hit) { cx = qx; cy = qy; break; }
        }
        placed.push([cx, cy, cw]);
        if ((i < m || a > 0.5) && D === 1) chip(c, sgn(mv[i]), cx, cy, 24, "#ffffff", col, "center");
        else if (i < m || a > 0.5) {
          /* 분수 이름표: 색 판 위에 분수를 쌓아 적는다(판 위 글이라 글자 테두리는 두르지 않는다) */
          box(c, cx - cw / 2, cy - chH / 2, cw, chH, 16, col, 1);
          halo = c.halo; c.halo = null; run(c, lab, cx, cy, 24, "#ffffff", true); c.halo = halo;
        }
        if (i < m) arrowHead(c, xv(pos[i + 1]), JY - 8, HP, 17, col, 0.95);
      }
      if (m < n) { q = path(xv(pos[m]), xv(pos[m + 1]), Math.min(150, clamp(30 + Math.abs(mv[m]) * sc * 0.3, 40, 110) + m * 20), smooth(u), JY); cur = q[q.length - 1]; }
      else cur = [xv(pos[n]), JY - 8];
      dot(c, cur[0], cur[1], 14, P.card, 1, P.ink, 4); dot(c, cur[0], cur[1], 6, P.accent, 1);
      cnt = m + (fr >= 0.85 || m >= n ? 1 : 0); cnt = Math.min(cnt, n);
      if (D > 1) {
        /* 식도 분수로: 3/7 + 5/7 = 8/7. 정수 눈금 때 아래에 적던 '지금 위치'는 분수 눈금 숫자와 겹쳐 적지 않는다(식과 점이 같은 것을 보인다) */
        toks = val(cfg.start, D);
        for (i = 0; i < cnt; i++) toks = toks.concat([{ s: mv[i] >= 0 ? "+" : "−" }], val(Math.abs(mv[i]), D));
        if (cnt === n) toks = toks.concat([{ s: "=" }], val(pos[n], D));
        /* 끝값이 가분수면 대분수로도 적는다(mixed 를 켰을 때만): 8/7 = 1 1/7 */
        if (cnt === n && cfg.mixed && Math.abs(pos[n]) > D && pos[n] % D !== 0) {
          toks = toks.concat([{ s: pos[n] < 0 ? "= −" : "=" }], [{ w: String(Math.floor(Math.abs(pos[n]) / D)), n: String(Math.abs(pos[n]) % D), d: String(D) }]);
        }
        run(c, toks, 400, 64, runW(toks, 32) > 700 ? 24 : 32, P.ink, true);
        return;
      }
      expr = String(cfg.start).replace("-", "−");
      for (i = 0; i < cnt; i++) expr += (mv[i] >= 0 ? " + " : " − ") + Math.abs(mv[i]);
      if (cnt === n) expr += " = " + String(pos[n]).replace("-", "−");
      size = 32; if (tw(expr, size) > 700) size = 24;
      txt(c, expr, 400, 64, size, P.ink, "center", true);
      txt(c, "지금 위치: " + String(pos[cnt]).replace("-", "−"), 400, 436, 24, P.muted, "center", true);
    }
    function addTotal(cfg) { var t = 0, i; for (i = 0; i < cfg.add.length; i++) t += Math.abs(cfg.add[i]); return t; }
    /* 분수의 덧셈(·뺄셈): add 에 적은 분자만큼 한 칸씩 뛰며 칸을 칠한다(2/5 + 1/5 → 두 칸, 이어서 한 칸).
       더하는 수마다 색을 달리하고, 위의 식도 같은 색으로 적는다. 뺄 때는 칠한 칸이 옅어진다 */
    function addDraw(c, st, cfg, P) {
      var T = cfg.add, p = cfg.parts, BX0 = 80, BX1 = 720, BY = 150, BH = 60, AY = 286, w = (BX1 - BX0) / p, left = Math.min(st.h, addTotal(cfg)), pos = 0, done = 0, sum = 0,
        da = clamp(st.t / 0.8, 0, 1), fill = [], hops = [], i, j, k, n, sg, u, ci, toks = [], cap, full, fin, q, h, pts, x0;
      function colOf(t) { return t === 0 ? P.accent : P.accent2; }
      for (i = 0; i < p; i++) fill.push({ a: 0, col: null, gone: 0 });
      for (j = 0; j < T.length; j++) sum += T[j];
      for (j = 0; j < T.length && left > 1e-9; j++) {
        n = Math.abs(T[j]); sg = T[j] > 0 ? 1 : -1;
        for (k = 0; k < n; k++) {
          u = clamp(left - k, 0, 1);
          if (u <= 0) break;
          ci = sg > 0 ? pos + k : pos - 1 - k;
          if (sg > 0) fill[ci] = { a: u, col: colOf(j), gone: 0 }; else fill[ci].gone = u;
          hops.push({ from: pos + sg * k, to: pos + sg * (k + 1), u: u, col: colOf(j) });
        }
        if (left >= n - 1e-9) done = j + 1;
        pos += sg * n; left -= n;
      }
      box(c, BX0, BY, BX1 - BX0, BH, 6, P.sheet, 1);
      for (i = 0; i < p; i++) {
        if (fill[i].a <= 0) continue;
        c.save(); c.globalAlpha = 0.78 * (1 - 0.78 * fill[i].gone); c.fillStyle = fill[i].col; c.fillRect(BX0 + i * w, BY, w * fill[i].a, BH); c.restore();
      }
      for (i = 1; i < p; i++) ln(c, BX0 + i * w, BY, BX0 + i * w, BY + BH, P.ink, 3, da);
      box(c, BX0, BY, BX1 - BX0, BH, 6, null, 1, P.ink, 4);
      ln(c, BX0 - 16, AY, BX1 + 16, AY, P.ink, 3, 1);
      for (i = 0; i <= p; i++) {
        ln(c, BX0 + i * w, AY - 8, BX0 + i * w, AY + 8, P.ink, 2.5, 1);
        if (i === 0 || i === p) txt(c, i === 0 ? "0" : "1", BX0 + i * w, AY + 44, 28, P.ink, "center", true);
        else run(c, [{ n: String(i), d: String(p) }], BX0 + i * w, AY + 44, 24, P.ink, false);
      }
      /* 한 칸씩 뛴 자국과 점 */
      q = [BX0, AY - 8];
      for (i = 0; i < hops.length; i++) {
        h = hops[i]; pts = path(BX0 + h.from * w, BX0 + h.to * w, 40, smooth(h.u), AY);
        pl(c, pts, h.col, 4, 0.9, [8, 6]);
        if (h.u >= 1) arrowHead(c, BX0 + h.to * w, AY - 8, HP, 13, h.col, 0.95);
        q = h.u >= 1 ? [BX0 + h.to * w, AY - 8] : pts[pts.length - 1];
      }
      dot(c, q[0], q[1], 11, P.card, 1, P.ink, 3.5); dot(c, q[0], q[1], 5, P.accent, 1);
      /* 식: 아직 뛰지 않은 수는 옅게, 다 뛰면 답이 나타난다(자리는 처음부터 잡아 두어 글이 밀리지 않는다) */
      fin = done === T.length ? 1 : 0;
      for (j = 0; j < T.length; j++) {
        if (j) toks.push({ s: T[j] > 0 ? "+" : "−", a: j <= done ? 1 : 0.3 });
        toks.push({ n: String(Math.abs(T[j])), d: String(p), col: colOf(j), a: j <= done ? 1 : 0.3 });
      }
      toks.push({ s: "=", a: fin });
      toks.push(sum === 0 ? { s: "0", a: fin } : { n: String(sum), d: String(p), a: fin });
      if (sum === p) toks.push({ s: "= 1", a: fin });
      run(c, toks, 400, 84, 40, P.ink, true);
      /* 세는 말: 1/5이 2개 + 1개 = 3개 */
      cap = "이 " + T[0] + "개"; full = cap;
      for (j = 1; j < T.length; j++) { full += (T[j] > 0 ? " + " : " − ") + Math.abs(T[j]) + "개"; if (j <= done) cap = full; }
      full += " = " + sum + "개"; if (fin) cap = full;
      x0 = 400 - runW([{ n: "1", d: String(p) }, { s: full }], 24) / 2;
      run(c, [{ n: "1", d: String(p) }, { s: cap }], x0, 400, 24, P.ink, true, true);
    }
    function fracDraw(c, st, cfg, P) {
      /* 소수·백분율 줄은 설정(percent)을 켰을 때만 적는다(초등 4학년은 백분율을 배우지 않는다). 끄면 그 줄만큼 막대와 아래 글을 올려 조절 막대에 가리지 않게 한다 */
      var BX0 = 80, BX1 = 720, BY = cfg.percent ? 190 : 160, BH = 64, p = cfg.parts, i, w = (BX1 - BX0) / p, f = Math.min(st.f, cfg.shade), k = Math.floor(f + 0.001), da = clamp(st.t / 0.8, 0, 1), a, val = cfg.shade / p;
      box(c, BX0, BY, BX1 - BX0, BH, 6, P.sheet, 1);
      for (i = 0; i < p; i++) {
        a = clamp(f - i, 0, 1);
        if (a > 0) { c.save(); c.globalAlpha = 0.78; c.fillStyle = P.accent; c.fillRect(BX0 + i * w, BY, w * a, BH); c.restore(); }
      }
      for (i = 1; i < p; i++) ln(c, BX0 + i * w, BY, BX0 + i * w, BY + BH, P.ink, 3, da);
      box(c, BX0, BY, BX1 - BX0, BH, 6, null, 1, P.ink, 4);
      ln(c, BX0 - 16, BY + BH + 14, BX1 + 16, BY + BH + 14, P.ink, 3, 1);
      for (i = 0; i <= p; i++) {
        ln(c, BX0 + i * w, BY + BH + 6, BX0 + i * w, BY + BH + 22, P.ink, 2.5, 1);
        /* 칸이 많으면(7칸 이상) 숫자를 한 칸씩 건너 쓴다. 0과 1은 항상 쓴다 */
        if (p <= 6 || i % 2 === 0 || i === p) txt(c, i === 0 ? "0" : i === p ? "1" : i + "/" + p, BX0 + i * w, BY + BH + 42, 24, P.ink, "center", i === 0 || i === p);
      }
      dot(c, BX0 + f * w, BY + BH + 14, 9, P.accent, 1, "#ffffff", 3);
      txt(c, k + "/" + p, 400, 96, 68, P.accent, "center", true);
      if (cfg.percent) txt(c, "= " + (Math.round(val * 1000) / 1000) + " (" + (Math.round(val * 1000) / 10) + "%)", 400, 158, 24, P.muted, "center", true);
      txt(c, "전체를 " + p + "칸으로 똑같이 나눈 것 중 " + k + "칸", 400, BY + 170, 24, P.ink, "center", true);
      txt(c, "분모는 나눈 칸 수, 분자는 색칠한 칸 수예요", 400, BY + 206, 24, P.muted, "center");
    }
    return {
      meta: {
        id: "numberline", name: "수직선", desc: "수직선 위에서 점이 화살표로 뛰어 이동(덧셈·뺄셈, 분수 눈금도 됨), 또는 0~1 사이를 똑같이 나누기(분수 · 분모가 같은 분수의 덧셈)",
        defaults: { mode: "jump", min: -5, max: 10, start: 0, moves: "+3\n-5\n+4", denom: 1, mixed: false, parts: 4, shade: 3, add: "", percent: false, speed: 4 },
        fields: [
          { k: "mode", label: "모양", type: "select", options: [["jump", "점 뛰기(덧셈·뺄셈)"], ["fraction", "분수(똑같이 나누기)"]] },
          { k: "min", label: "왼쪽 끝(-10~0)", type: "range", min: -10, max: 0, step: 1 },
          { k: "max", label: "오른쪽 끝(5~20)", type: "range", min: 5, max: 20, step: 1 },
          { k: "start", label: "시작점", type: "range", min: -10, max: 20, step: 1 },
          { k: "moves", label: "이동(줄마다)", type: "lines", hint: "줄마다 +3 또는 -5 처럼 (최대 8개)" },
          { k: "denom", label: "점 뛰기 눈금 분모(1이면 정수 눈금)", type: "range", min: 1, max: 12, step: 1 },
          { k: "mixed", label: "끝값을 대분수로도 적기(분수 눈금)", type: "select", options: [["false", "적지 않기"], ["true", "적기(8/7 = 1 1/7)"]] },
          { k: "parts", label: "나눌 칸 수(2~12)", type: "range", min: 2, max: 12, step: 1 },
          { k: "shade", label: "색칠할 칸 수(0~12)", type: "range", min: 0, max: 12, step: 1 },
          { k: "add", label: "분수 더하기(분자를 줄마다, 비우면 색칠만)", type: "lines", hint: "분모는 '나눌 칸 수'. 줄마다 분자 예: 2 다음 줄 1 → 2/5 + 1/5 (빼기는 -1)" },
          { k: "percent", label: "소수·백분율 표시", type: "select", options: [["false", "숨기기"], ["true", "보이기"]] },
          { k: "speed", label: "속도(1~10)", type: "range", min: 1, max: 10, step: 1 }
        ]
      },
      parse: {
        moves: function (v) {
          var arr = lineList(v), out = [], i, n;
          for (i = 0; i < arr.length && out.length < 8; i++) { n = num(arr[i]); if (!isNaN(n) && n !== 0) out.push(Math.round(n)); }
          return out;
        },
        /* 더할 분자들: 줄마다 하나("2" · "+1" · "-1" · "2/5"), 한 줄에 "2+1" 로 적어도 된다. 4개까지 */
        add: function (v) {
          var arr = lineList(v), out = [], i, j, parts, n;
          for (i = 0; i < arr.length; i++) {
            parts = String(arr[i]).replace(/−/g, "-").match(/[+-]?\s*\d+(\s*\/\s*\d+)?/g) || [];
            for (j = 0; j < parts.length && out.length < 4; j++) { n = num(parts[j]); if (!isNaN(n) && n !== 0) out.push(Math.round(n)); }
          }
          return out;
        }
      },
      post: function (cfg) {
        var i, pos, mv = [];
        cfg.start = clamp(cfg.start, cfg.min, cfg.max);
        cfg.shade = Math.min(cfg.shade, cfg.parts);
        pos = cfg.start;
        for (i = 0; i < cfg.moves.length; i++) {
          if (pos + cfg.moves[i] < cfg.min || pos + cfg.moves[i] > cfg.max) break;
          pos += cfg.moves[i]; mv.push(cfg.moves[i]);
        }
        cfg.moves = mv;
        /* 더하기: 첫 수는 0보다 커야 하고, 0 과 1(나눈 칸 수) 사이를 벗어나는 수부터는 버린다 */
        pos = 0; mv = [];
        for (i = 0; i < cfg.add.length; i++) {
          if (pos + cfg.add[i] < 0 || pos + cfg.add[i] > cfg.parts || (!i && cfg.add[i] < 0)) break;
          pos += cfg.add[i]; mv.push(cfg.add[i]);
        }
        cfg.add = mv;
      },
      init: function () { return { k: 0, t: 0, f: 0, h: 0, hold: 0 }; },
      step: function (st, dt, cfg) {
        var tot, b, i, nh;
        st.t += dt;
        if (cfg.mode !== "jump" && cfg.add.length) {
          /* 더하기: 한 칸씩 뛰다가, 수 하나를 다 뛰면 잠깐 멈췄다가 다음 수로 */
          tot = addTotal(cfg);
          if (st.t < 0.9) return true;
          if (st.h >= tot) { st.h = tot; return false; }
          if (st.hold > 0) { st.hold -= dt; return true; }
          for (b = 0, i = 0; i < cfg.add.length && b <= st.h + 1e-9; i++) b += Math.abs(cfg.add[i]);
          nh = st.h + dt * cfg.speed * 0.35;
          if (nh >= b - 1e-9) { nh = b; if (b < tot) st.hold = 0.7; }
          st.h = nh;
          return true;
        }
        if (cfg.mode === "jump") {
          if (st.k >= cfg.moves.length) { st.k = cfg.moves.length; return false; }
          st.k = Math.min(cfg.moves.length, st.k + dt * cfg.speed / 6);
          return true;
        }
        if (st.t > 0.9 && st.f < cfg.shade) st.f = Math.min(cfg.shade, st.f + dt * cfg.speed * 0.35);
        else if (st.f > cfg.shade) st.f = cfg.shade;
        return st.t < 0.9 || st.f < cfg.shade;
      },
      draw: function (c, st, cfg, P) { if (cfg.mode === "jump") jumpDraw(c, st, cfg, P); else if (cfg.add.length) addDraw(c, st, cfg, P); else fracDraw(c, st, cfg, P); },
      onCfg: function (st, cfg, k) {
        if (k === "parts" && cfg.shade > cfg.parts) cfg.shade = cfg.parts;
        if (k === "mode") { st.k = 0; st.t = 0; st.f = 0; st.h = 0; st.hold = 0; }
        if (k === "shade" && st.f > cfg.shade) st.f = cfg.shade;
      },
      final: function (st, cfg) { st.k = cfg.moves.length; st.t = 2; st.f = cfg.shade; st.h = addTotal(cfg); st.hold = 0; },
      ctrls: function (A) {
        function mb(v, t) { return { t: "btn", text: t, on: function () { A.set("mode", v); }, active: function () { return A.cfg.mode === v; } }; }
        function fb(text, k, d, lo, hi) { return { t: "btn", text: text, show: function () { return A.cfg.mode === "fraction" && !A.cfg.add.length; }, on: function () { A.set(k, clamp(A.cfg[k] + d, lo, hi)); } }; }
        return [mb("jump", "점 뛰기"), mb("fraction", "분수"),
          { t: "btn", text: "다시", on: function () { A.replay(); } },
          fb("색칠 −", "shade", -1, 0, 12), fb("색칠 +", "shade", 1, 0, 12), fb("칸 −", "parts", -1, 2, 12), fb("칸 +", "parts", 1, 2, 12),
          { t: "range", k: "speed", label: "속도", min: 1, max: 10, step: 1 }];
      }
    };
  })();

  /* ---------- 12. 양팔 저울 ---------- */
  IMPL.balance = (function () {
    function parseItems(v) {
      var arr = lineList(v), out = [], i, it, p, nm, w;
      for (i = 0; i < arr.length && out.length < 6; i++) {
        it = arr[i];
        if (typeof it === "string") { p = it.split("|"); if (p.length >= 2) { nm = p[0].trim(); w = N(p[1]); } else { nm = ""; w = N(p[0]); } }
        else if (it && typeof it === "object") { nm = String(it.name || it.label || it.n || "").trim(); w = N(it.w !== undefined ? it.w : it.weight); }
        else continue;
        if (!isNaN(w) && w > 0 && w <= 99) out.push({ n: nm.slice(0, 10), w: Math.round(w * 10) / 10 });
      }
      return out;
    }
    function sum(a) { var s = 0, i; for (i = 0; i < a.length; i++) s += a[i].w; return Math.round(s * 10) / 10; }
    function target(cfg) { var l = sum(cfg.left), r = sum(cfg.right); return -((l - r) / Math.max(l, r, 1)) * 0.3; }
    /* 이름과 값을 둘 다 적을 물건인가(실제 AI 평가 L3: 'x 위에 4', '3 위에 3'처럼 두 번 적혔다).
       이름이 값과 같은 수면 한 번만 적고, 이름이 미지수(x · □ 같은 한 글자)면 이름만 적는다 — 값을 적으면 구하려는 답이 그림에 먼저 나온다 */
    function unknown(it) { return /^[A-Za-z□△○☆◇?？]$/.test(it.n); }
    function both(it, cfg) { return !!it.n && cfg.showWeights && !unknown(it) && N(it.n) !== it.w; }
    function plate(c, ex, ey, items, col, name, cfg, P) {
      var top = ey + 130, i, row, cnt, x, y, it, bw = 96, two = items.some(function (q) { return both(q, cfg); }), bh = two ? Math.max(64, lh(30) * 2 + 6) : 60, perRow = items.length > 4 ? 3 : 2, half = perRow === 3 ? 150 : 98, start, inRow, tot = sum(items);
      ln(c, ex, ey, ex - half + 13, top, P.muted, 2, 0.9); ln(c, ex, ey, ex + half - 13, top, P.muted, 2, 0.9);
      for (i = 0; i < items.length; i++) {
        row = Math.floor(i / perRow); inRow = Math.min(perRow, items.length - row * perRow); start = ex - (inRow * (bw + 4) - 4) / 2;
        x = start + (i - row * perRow) * (bw + 4); y = top - (row + 1) * (bh + 3);
        it = items[i];
        box(c, x, y, bw, bh, 8, col, 0.93, P.card, 2);
        if (it.n) {
          txt(c, fit(it.n, 24, bw - 10), x + bw / 2, y + (both(it, cfg) ? bh / 2 - lh(15) : bh / 2), 24, "#ffffff", "center", true);
          if (both(it, cfg)) txt(c, String(it.w), x + bw / 2, y + bh / 2 + lh(15), 24, "#ffffff", "center");
        } else txt(c, cfg.showWeights ? String(it.w) : "?", x + bw / 2, y + bh / 2, 24, "#ffffff", "center", true);
      }
      box(c, ex - half, top, half * 2, 12, 6, P.ink, 0.88);
      /* 접시에 미지수가 있으면 합도 적지 않는다(합에서 답이 드러난다) */
      cnt = name + (cfg.showWeights && !items.some(unknown) ? " " + tot : "");
      txt(c, cnt, ex, top + 34, 24, col, "center", true);
    }
    return {
      meta: {
        id: "balance", name: "양팔 저울", desc: "왼쪽·오른쪽 접시에 물건(이름+무게)을 올리면 무게에 따라 기울고, 같으면 수평 (등식의 성질·무게 비교)",
        defaults: { left: "x|3", right: "1|1\n1|1", showWeights: true },
        fields: [
          { k: "left", label: "왼쪽 접시", type: "lines", hint: "줄마다 이름|무게 예: x|3 또는 사과|2" },
          { k: "right", label: "오른쪽 접시", type: "lines", hint: "줄마다 이름|무게 예: 1|1" },
          { k: "showWeights", label: "무게 숫자", type: "select", options: [["true", "보이기"], ["false", "숨기기"]] }
        ]
      },
      parse: { left: parseItems, right: parseItems },
      boost: 1.3,
      init: function (cfg) { return { ang: 0, vel: 0, t: 0 }; },
      step: function (st, dt, cfg) {
        var tg = target(cfg), acc = -60 * (st.ang - tg) - 7 * st.vel;
        st.vel += acc * dt; st.ang += st.vel * dt;
        if (Math.abs(st.ang - tg) < 0.0005 && Math.abs(st.vel) < 0.003) { st.ang = tg; st.vel = 0; return false; }
        return true;
      },
      draw: function (c, st, cfg, P) {
        var L = 180, PX = 400, PY = 210, co = Math.cos(st.ang), si = Math.sin(st.ang), lx = PX - L * co, ly = PY - L * si, rx = PX + L * co, ry = PY + L * si,
          wl = sum(cfg.left), wr = sum(cfg.right), sign = wl === wr ? "=" : wl > wr ? ">" : "<", msg = wl === wr ? "양쪽 무게가 같아서 수평이에요" : (wl > wr ? "왼쪽이 더 무거워요" : "오른쪽이 더 무거워요");
        txt(c, sign, 400, 50, 46, wl === wr ? P.accent : P.ink, "center", true);
        txt(c, msg, 400, 94, 24, P.ink, "center", true);
        fp(c, [[320, 422], [480, 422], [462, 396], [338, 396]], P.ink, 0.85);
        box(c, 394, PY, 12, 396 - PY, 4, P.ink, 0.85);
        ln(c, lx, ly, rx, ry, P.ink, 10, 1);
        dot(c, PX, PY, 15, P.card, 1, P.ink, 5);
        plate(c, lx, ly, cfg.left, P.accent, "왼쪽", cfg, P);
        plate(c, rx, ry, cfg.right, P.accent2, "오른쪽", cfg, P);
      },
      final: function (st, cfg) { st.ang = target(cfg); st.vel = 0; },
      ctrls: function (A) {
        function add(key) { var a = A.cfg[key]; if (a.length < 6) a.push({ n: "", w: 1 }); else a[a.length - 1].w = Math.min(99, a[a.length - 1].w + 1); }
        function sub(key) {
          var a = A.cfg[key], i, last;
          for (i = a.length - 1; i >= 0; i--) { if (a[i].w === 1) { a.splice(i, 1); return; } }
          if (a.length) { last = a[a.length - 1]; last.w = Math.round((last.w - 1) * 10) / 10; if (last.w <= 0) a.pop(); }
        }
        return [
          { t: "btn", text: "왼쪽 +1", on: function () { add("left"); } }, { t: "btn", text: "왼쪽 −1", on: function () { sub("left"); } },
          { t: "btn", text: "오른쪽 +1", on: function () { add("right"); } }, { t: "btn", text: "오른쪽 −1", on: function () { sub("right"); } },
          { t: "btn", text: "무게 숫자", on: function () { A.set("showWeights", !A.cfg.showWeights); }, active: function () { return A.cfg.showWeights; } }
        ];
      }
    };
  })();

  /* ---------- 13. 변하는 막대 ---------- */
  IMPL.bars = (function () {
    /* LBL: 이름 오른쪽 끝, BX: 막대 시작, BW: 가장 긴 막대 길이(값 글자가 판 밖으로 나가지 않도록 줄임) */
    var LBL = 236, BX = 256, BW = 380, TOP = 100, AREA = 320;
    var COLS = ["accent", "accent2", "#10b981", "#f59e0b", "#8b5cf6", "#ec4899", "#14b8a6", "#84cc16", "#ef4444", "#64748b"];
    function names(fr) {
      var out = [], i, j;
      for (i = 0; i < fr.length; i++) { for (j = 0; j < fr[i].items.length; j++) { if (out.indexOf(fr[i].items[j].n) < 0 && out.length < 10) out.push(fr[i].items[j].n); } }
      return out;
    }
    function valOf(f, nm) { var j; for (j = 0; j < f.items.length; j++) { if (f.items[j].n === nm) return f.items[j].v; } return 0; }
    function valuesAt(cfg, nms, pos) {
      var F = cfg.frames, i0 = Math.min(F.length - 1, Math.floor(pos)), i1 = Math.min(F.length - 1, i0 + 1), u = pos - i0;
      return nms.map(function (nm) { return lerp(valOf(F[i0], nm), valOf(F[i1], nm), u); });
    }
    function ranks(vals) {
      var idx = vals.map(function (v, i) { return i; });
      idx.sort(function (a, b) { return vals[b] - vals[a] || a - b; });
      var r = [], k;
      for (k = 0; k < idx.length; k++) r[idx[k]] = k;
      return r;
    }
    function maxAll(cfg, nms) {
      var m = 0, i, j, step;
      for (i = 0; i < cfg.frames.length; i++) { for (j = 0; j < nms.length; j++) m = Math.max(m, valOf(cfg.frames[i], nms[j])); }
      m = m || 1; step = nice(m / 4);
      return { M: step * Math.ceil(m / step - 1e-9), step: step };
    }
    function snap(st, cfg) { var nms = names(cfg.frames); st.ry = ranks(valuesAt(cfg, nms, st.f)); }
    return {
      meta: {
        id: "bars", name: "변하는 막대", desc: "해(또는 단계)가 바뀌며 막대 길이가 부드럽게 변하고 순위대로 정렬됨 (인구 변화·생산량·득표율)",
        defaults: { frames: "1960|서울:244,부산:116,대구:68,인천:40\n1990|서울:1061,부산:380,대구:223,인천:182\n2020|서울:967,부산:335,대구:241,인천:295", unit: "만 명", speed: 4 },
        fields: [
          { k: "frames", label: "자료(해|이름:값,…)", type: "lines", hint: "줄마다 해|이름:값,이름:값 예: 1960|서울:244,부산:116" },
          { k: "unit", label: "단위", type: "text", maxLen: 12 },
          { k: "speed", label: "속도(1~10)", type: "range", min: 1, max: 10, step: 1 }
        ]
      },
      parse: {
        frames: function (v) {
          var arr = lineList(v), out = [], i, j, it, p, lab, items, parts, idx, nm, val, src, key;
          for (i = 0; i < arr.length && out.length < 12; i++) {
            it = arr[i]; items = [];
            if (typeof it === "string") {
              p = it.indexOf("|"); if (p < 0) continue;
              lab = it.slice(0, p).trim(); parts = it.slice(p + 1).split(",");
              for (j = 0; j < parts.length; j++) {
                idx = parts[j].lastIndexOf(":"); if (idx < 0) continue;
                nm = parts[j].slice(0, idx).trim(); val = N(parts[j].slice(idx + 1));
                if (nm && !isNaN(val) && val >= 0) items.push({ n: nm.slice(0, 12), v: val });
              }
            } else if (it && typeof it === "object") {
              lab = String(it.label === undefined ? "" : it.label).trim(); src = it.items || it.values || [];
              if (Array.isArray(src)) { for (j = 0; j < src.length; j++) { nm = String(src[j].n || src[j].name || "").trim(); val = N(src[j].v !== undefined ? src[j].v : src[j].value); if (nm && !isNaN(val) && val >= 0) items.push({ n: nm.slice(0, 12), v: val }); } }
              else { for (key in src) { if (Object.prototype.hasOwnProperty.call(src, key)) { val = N(src[key]); if (!isNaN(val) && val >= 0) items.push({ n: key.slice(0, 12), v: val }); } } }
            } else continue;
            if (items.length) out.push({ label: lab.slice(0, 16), items: items });
          }
          return out.length >= 2 ? out : null;
        }
      },
      init: function (cfg) { var st = { f: 0 }; snap(st, cfg); return st; },
      step: function (st, dt, cfg) {
        var nms = names(cfg.frames), last = cfg.frames.length - 1, tg, i, k = Math.min(1, dt * 8), settled = true;
        st.f = Math.min(last, st.f + dt * cfg.speed / 6);
        tg = ranks(valuesAt(cfg, nms, st.f));
        for (i = 0; i < nms.length; i++) { st.ry[i] += (tg[i] - st.ry[i]) * k; if (Math.abs(tg[i] - st.ry[i]) > 0.01) settled = false; }
        return !(st.f >= last && settled);
      },
      draw: function (c, st, cfg, P) {
        var nms = names(cfg.frames), vals = valuesAt(cfg, nms, st.f), ax = maxAll(cfg, nms), mx = ax.M, n = nms.length, rowH = Math.min(46, AREA / n), bh = rowH * 0.72, i, y, w, col, q, fi = Math.round(st.f), dec, lab;
        dec = cfg.frames.some(function (f) { return f.items.some(function (it) { return it.v % 1 !== 0; }); });
        txt(c, fit(cfg.frames[fi].label, 80, 360), 730, 372, 80, P.ink, "right", true, 0.12);
        txt(c, fit(cfg.frames[fi].label, 26, 300), 30, 40, 26, P.accent, "left", true);
        for (q = ax.step; q <= mx + ax.step * 0.01; q += ax.step) {
          ln(c, BX + BW * q / mx, TOP - 12, BX + BW * q / mx, TOP + AREA, P.line, 1.5, 0.8, [5, 5]);
          txt(c, fmtNum(q), BX + BW * q / mx, TOP - 24, 24, P.muted, "center");
        }
        ln(c, BX, TOP - 12, BX, TOP + AREA, P.ink, 2.5, 0.8);
        for (i = 0; i < n; i++) {
          y = TOP + st.ry[i] * rowH + rowH / 2; w = Math.max(3, BW * vals[i] / mx);
          col = COLS[i % COLS.length]; col = col.charAt(0) === "#" ? col : P[col];
          box(c, BX, y - bh / 2, w, bh, Math.min(8, bh / 2), col, 1);
          txt(c, fit(nms[i], 24, LBL - 10), LBL, y, 24, P.ink, "right", true);
          lab = fmtNum(dec ? Math.round(vals[i] * 10) / 10 : Math.round(vals[i])) + (cfg.unit ? " " + cfg.unit : "");
          txt(c, lab, BX + w + 8, y, 24, P.ink, "left", true);
        }
      },
      final: function (st, cfg) { st.f = cfg.frames.length - 1; snap(st, cfg); },
      ctrls: function (A) {
        return [{ t: "btn", text: "다시", on: function () { A.replay(); } }, { t: "range", k: "speed", label: "속도", min: 1, max: 10, step: 1 }];
      }
    };
  })();

  ORDER = ["particles", "circuit", "wave", "orbit", "diffusion", "watercycle", "route", "graph", "cycle", "process", "numberline", "balance", "bars"];

  /* ================= 엔진: 포스터·붙이기·떼기 ================= */
  function parseJson(s) {
    if (s && typeof s === "object") return s;
    try { var v = JSON.parse(s); return v && typeof v === "object" ? v : {}; } catch (e) { return {}; }
  }
  /* opts.clear: 판 바탕 없이 그린 정지 그림 */
  /* 칸(bw × bh, 장면 px)에 그릴 때의 틀: view = 판(800×500)에서 보일 구역 [x, y, w, h] · s = 판 1칸이 장면 몇 px 인지 · boost = 글자 배율.
     그림이 view(cfg, 칸 비)를 내놓으면 내용이 있는 구역만 칸에 꽉 채운다(넓고 낮은 칸에 계단 그림이 가운데 작게 놓이던 것).
     너무 크게 불어나지 않게 ZOOM_MAX 까지만 키우고, 그래도 글자가 TEXT_FLOOR 보다 작으면 그림이 허락한 만큼(boost) 글자 배율로 채운다. 칸 크기를 모르면 예전 그대로(판 전체, 배율 1) */
  function frameOf(id, cfg, bw, bh) {
    var I = IMPL[id], known = bw > 0 && bh > 0, asp = known ? bw / bh : W / H, v = null, s, k, cx, cy;
    if (known && I && I.view) { try { v = I.view(cfg, asp); } catch (e) { v = null; } }
    if (!v) v = [0, 0, W, H];
    s = known ? Math.min(bw / v[2], bh / v[3]) : 1;
    if (s > ZOOM_MAX && (v[2] < W || v[3] < H)) {
      k = s / ZOOM_MAX; cx = v[0] + v[2] / 2; cy = v[1] + v[3] / 2;
      v = [cx - v[2] * k / 2, cy - v[3] * k / 2, v[2] * k, v[3] * k]; s = ZOOM_MAX;
    }
    return { view: v, s: s, aspect: asp, boost: known ? clamp(((I && I.floor) || TEXT_FLOOR) / (24 * TXT_K * s), 1, (I && I.boost) || 1) : 1 };
  }
  function withFrame(F, fn) {
    var b = BOOST, a = ASPECT;
    BOOST = F.boost; ASPECT = F.aspect;
    try { return fn(); } finally { BOOST = b; ASPECT = a; }
  }
  /* opts.box = { w, h }: 그림 칸의 실제 크기(장면 px). 주면 그 칸에 맞춘 틀로 그린다 */
  function poster(kind, cfg, opts) {
    var I = IMPL[kind], c, st, k, F, clear = !!(opts && opts.clear), bx = opts && opts.box;
    if (!I) return svgDoc('<text x="400" y="250" text-anchor="middle" style="font-size:28px;fill:#6b7280;font-family:' + FONT + '">알 수 없는 그림</text>', "알 수 없는 그림");
    k = cleanCfg(kind, parseJson(cfg));
    st = I.init(k, null); I.final(st, k);
    c = new SvgCtx();
    F = frameOf(kind, k, bx ? +bx.w || 0 : 0, bx ? +bx.h || 0 : 0);
    withFrame(F, function () { backdrop(c, POSTERPAL, clear); I.draw(c, st, k, POSTERPAL); });
    return svgDoc(c.o.join(""), I.meta.name + " - " + I.meta.desc, bx ? F.view : null);
  }
  /* 그림 칸 요소의 크기(장면 px: 장면이 화면에 맞춰 줄어 있어도 줄기 전 크기) */
  function boxOf(el) { return { w: el.offsetWidth || 0, h: el.offsetHeight || 0 }; }
  /* 이 칸에서 그림 속 보통 글자가 화면에 그려지는 크기(장면 px). 품질 재기(free.js measure)가 쓴다. 크기를 모르면 0 */
  function textPx(el) {
    var id = el && el.getAttribute && el.getAttribute("data-sim"), b, F;
    if (!id || !IMPL[id]) return 0;
    b = boxOf(el);
    if (!b.w || !b.h) return 0;
    F = frameOf(id, cleanCfg(id, parseJson(el.getAttribute("data-cfg"))), b.w, b.h);
    return Math.round(24 * TXT_K * F.boost * F.s * 10) / 10;
  }
  /* 정지 그림을 칸의 실제 크기에 맞춰 다시 그린다(장면을 맞춘 뒤 render.js fit 이 부른다). 살아 움직이는 그림은 제 크기 맞춤(resize)이 같은 틀을 쓴다 */
  function fitPoster(el) {
    var id = el.getAttribute("data-sim"), b, key;
    if (!IMPL[id] || el.__tpSim) return false;
    b = boxOf(el); key = b.w + "x" + b.h;
    if (!b.w || !b.h || el.getAttribute("data-fit") === key) return false;
    el.innerHTML = poster(id, parseJson(el.getAttribute("data-cfg")), { clear: el.hasAttribute("data-clear"), box: b });
    el.setAttribute("data-fit", key);
    return true;
  }

  var STYLE_ID = "tpsim-style", scratch = null;
  var CSS = ".tpsim-bar{position:absolute;left:0;right:0;bottom:0;display:flex;flex-wrap:wrap;align-items:center;gap:.3em .6em;padding:.35em .7em;box-sizing:border-box;" +
    "background:var(--tp-bg);color:var(--tp-ink);border-top:1px solid var(--tp-line);font-family:" + FONT + ";line-height:1.25;user-select:none;-webkit-user-select:none;text-align:left}" +
    ".tpsim-bar button{font:inherit;color:var(--tp-ink);background:var(--tp-card);border:1px solid var(--tp-line);border-radius:.5em;padding:.2em .6em;cursor:pointer;white-space:nowrap;margin:0}" +
    ".tpsim-bar button[aria-pressed=true]{background:var(--tp-accent);border-color:var(--tp-accent);color:#fff}" +
    ".tpsim-bar label{display:inline-flex;align-items:center;gap:.45em;white-space:nowrap}" +
    ".tpsim-bar input[type=range]{width:6.5em;accent-color:var(--tp-accent);margin:0}" +
    ".tpsim-bar .tpv{min-width:1.8em;text-align:right;color:var(--tp-muted)}" +
    ".tpsim-bar button:focus-visible,.tpsim-bar input:focus-visible{outline:2px solid var(--tp-accent);outline-offset:2px}";
  function ensureStyle() {
    var s;
    if (document.getElementById(STYLE_ID)) return;
    s = document.createElement("style"); s.id = STYLE_ID; s.textContent = CSS; document.head.appendChild(s);
  }
  function normColor(v, fb) {
    var r;
    if (!v) return fb;
    if (!scratch) scratch = document.createElement("canvas").getContext("2d");
    scratch.fillStyle = "#123456"; scratch.fillStyle = v; r = scratch.fillStyle;
    return r === "#123456" && String(v).toLowerCase().replace(/\s/g, "") !== "#123456" ? fb : r;
  }
  function rgba(col, a) {
    var m = /^#([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})$/i.exec(col);
    if (m) return "rgba(" + parseInt(m[1], 16) + "," + parseInt(m[2], 16) + "," + parseInt(m[3], 16) + "," + a + ")";
    return col;
  }
  function noop() { }

  function mount(el) {
    var id, I, cfg, cfg0, saved, playing, visible = true, docVis = !document.hidden, raf = 0, last = 0, cv, ctx, bar, st, pal = {}, pf = 0, S = 1, OX = 0, OY = 0, F = { view: [0, 0, W, H], s: 1, aspect: W / H, boost: 1 },
      stopped = false, ro = null, io = null, addedPos = false, clear = false, upd = [], A, reduce, onVis, onWin, barStop = ["pointerdown", "pointerup", "mousedown", "mouseup", "click", "dblclick", "keydown", "keyup", "touchstart"];
    if (!el || el.nodeType !== 1) return noop;
    if (el.__tpSim) return el.__tpSim.stop;
    id = el.getAttribute("data-sim"); I = IMPL[id];
    if (!I) return noop;
    ensureStyle();
    cfg0 = parseJson(el.getAttribute("data-cfg"));
    cfg = cleanCfg(id, cfg0);
    clear = el.hasAttribute("data-clear");
    saved = el.innerHTML;
    reduce = !!(g.matchMedia && g.matchMedia("(prefers-reduced-motion: reduce)").matches);
    playing = !reduce;

    function readPal() {
      var cs = g.getComputedStyle(el), i, k;
      for (i = 0; i < PALKEYS.length; i++) { k = PALKEYS[i]; pal[k] = normColor(cs.getPropertyValue("--" + k).trim(), DEFPAL[k]); }
      bar.style.setProperty("--tp-bg", rgba(pal.card, 0.86)); bar.style.setProperty("--tp-card", pal.card); bar.style.setProperty("--tp-ink", pal.ink);
      bar.style.setProperty("--tp-line", pal.line); bar.style.setProperty("--tp-accent", pal.accent); bar.style.setProperty("--tp-muted", pal.muted);
    }
    function render() {
      if (stopped || cv.width < 2) return;
      try {
        ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.clearRect(0, 0, cv.width, cv.height);
        ctx.setTransform(S, 0, 0, S, OX, OY);
        withFrame(F, function () { backdrop(ctx, pal, clear); I.draw(ctx, st, cfg, pal); });
      } catch (e) {
        playing = false;
        g.setTimeout(function () { throw e; }, 0);
      }
    }
    function resize() {
      var r = el.getBoundingClientRect(), dpr = Math.min(2, g.devicePixelRatio || 1), cw = Math.max(1, Math.round(r.width * dpr)), ch = Math.max(1, Math.round(r.height * dpr));
      if (cv.width !== cw) cv.width = cw;
      if (cv.height !== ch) cv.height = ch;
      /* 막대 글자도 장면 기준 24(800x500 좌표)가 되도록, 칸 크기에 맞춘 배율을 곱한다 */
      bar.style.fontSize = Math.max(12, 24 * Math.min(el.clientWidth / W, el.clientHeight / H)) + "px";
      /* 칸 맞춤 틀(frameOf): 내용 구역만 보이는 그림은 아래 조절 막대 높이를 뺀 칸에 맞춘다(판 전체를 보이는 그림은 판 아래쪽을 막대 자리로 비워 그린다) */
      var bx = boxOf(el), own = !!I.view, barH = own ? bar.offsetHeight || 0 : 0, px = bx.w ? cw / bx.w : dpr;
      F = frameOf(id, cfg, bx.w, Math.max(1, bx.h - barH));
      S = F.s * px; OX = (cw - F.view[2] * S) / 2 - F.view[0] * S; OY = (ch - barH * px - F.view[3] * S) / 2 - F.view[1] * S;
    }
    function shouldRun() { return playing && visible && docVis && !stopped; }
    function frame(ts) {
      var dt, busy;
      raf = 0;
      if (!shouldRun()) { last = 0; return; }
      dt = last ? Math.min(0.05, (ts - last) / 1000) : 0.016; last = ts;
      if (++pf % 60 === 0) readPal();
      busy = I.step(st, dt, cfg);
      render();
      if (busy !== false) raf = g.requestAnimationFrame(frame); else last = 0;
    }
    function kick() { if (!raf && shouldRun()) { last = 0; raf = g.requestAnimationFrame(frame); } }
    function refresh() { var i; for (i = 0; i < upd.length; i++) upd[i](); }
    function act(fn) { return function () { fn(); refresh(); render(); kick(); }; }

    A = {
      cfg: cfg,
      st: function () { return st; },
      set: function (k, v) { cfg[k] = v; if (I.onCfg) I.onCfg(st, cfg, k); },
      reset: function () { st = I.init(cfg, A); },
      replay: function () { st = I.init(cfg, A); playing = true; },
      redraw: function () { render(); }
    };

    function addItem(it) {
      var b, lab, sp, inp, val, f;
      if (it.t === "btn") {
        b = document.createElement("button"); b.type = "button";
        b.addEventListener("click", act(it.on));
        upd.push(function () {
          b.textContent = typeof it.text === "function" ? it.text() : it.text;
          if (it.active) b.setAttribute("aria-pressed", it.active() ? "true" : "false");
          if (it.show) b.style.display = it.show() ? "" : "none";
        });
        bar.appendChild(b);
      } else {
        f = I.meta.fields.filter(function (x) { return x.k === it.k; })[0];
        lab = document.createElement("label"); sp = document.createElement("span"); sp.textContent = it.label;
        inp = document.createElement("input"); inp.type = "range"; inp.min = it.min; inp.max = it.max; inp.step = it.step;
        inp.setAttribute("aria-label", it.label); val = document.createElement("span"); val.className = "tpv";
        inp.addEventListener("input", act(function () { A.set(it.k, cleanRange(f, inp.value, cfg[it.k])); }));
        upd.push(function () { inp.value = cfg[it.k]; val.textContent = cfg[it.k]; });
        lab.appendChild(sp); lab.appendChild(inp); lab.appendChild(val); bar.appendChild(lab);
      }
    }

    el.innerHTML = "";
    if (g.getComputedStyle(el).position === "static") { el.style.position = "relative"; addedPos = true; }
    cv = document.createElement("canvas");
    cv.style.cssText = "position:absolute;left:0;top:0;width:100%;height:100%;display:block";
    cv.setAttribute("role", "img"); cv.setAttribute("aria-label", I.meta.name + " - " + I.meta.desc);
    ctx = cv.getContext("2d");
    bar = document.createElement("div"); bar.className = "tpsim-bar"; bar.setAttribute("role", "group"); bar.setAttribute("aria-label", "그림 조절");
    barStop.forEach(function (n) { bar.addEventListener(n, function (e) { e.stopPropagation(); }); });
    el.appendChild(cv); el.appendChild(bar);

    st = I.init(cfg, A);
    if (reduce) I.final(st, cfg);
    addItem({ t: "btn", text: function () { return playing ? "⏸ 멈춤" : "▶ 재생"; }, on: function () { playing = !playing; } });
    I.ctrls(A).forEach(addItem);
    readPal(); resize(); refresh(); render();

    if (g.ResizeObserver) { ro = new g.ResizeObserver(function () { resize(); render(); }); ro.observe(el); }
    else { onWin = function () { resize(); render(); }; g.addEventListener("resize", onWin); }
    if (g.IntersectionObserver) {
      io = new g.IntersectionObserver(function (es) { visible = es[es.length - 1].isIntersecting; if (visible) kick(); }, { threshold: 0 });
      io.observe(el);
    }
    onVis = function () { docVis = !document.hidden; if (docVis) kick(); };
    document.addEventListener("visibilitychange", onVis);
    kick();

    function stop() {
      if (stopped) return;
      stopped = true;
      if (raf) g.cancelAnimationFrame(raf);
      raf = 0;
      if (ro) ro.disconnect();
      if (io) io.disconnect();
      if (onWin) g.removeEventListener("resize", onWin);
      document.removeEventListener("visibilitychange", onVis);
      el.innerHTML = saved && saved.indexOf("<svg") >= 0 ? saved : poster(id, cfg0, { clear: clear });
      if (addedPos) el.style.position = "";
      delete el.__tpSim;
    }
    /* hold/tick: PPT 내보내기가 움직이는 그림을 일정한 간격으로 한 장씩 찍을 때 쓴다 (실시간 재생을 멈추고 시간을 직접 보낸다) */
    el.__tpSim = {
      stop: stop,
      hold: function () { playing = false; if (raf) g.cancelAnimationFrame(raf); raf = 0; st = I.init(cfg, A); resize(); render(); },
      tick: function (dt) { I.step(st, dt, cfg); render(); }
    };
    return stop;
  }

  function eachSim(root, fn) {
    var list, i, n = 0;
    if (!root || !root.querySelectorAll) return 0;
    list = root.querySelectorAll(".sim");
    for (i = 0; i < list.length; i++) n += fn(list[i]) ? 1 : 0;
    return n;
  }

  g.TeachwrightSims = {
    kinds: ORDER.map(function (id) {
      var M = IMPL[id].meta;
      return { id: M.id, name: M.name, desc: M.desc, defaults: JSON.parse(JSON.stringify(M.defaults)), fields: JSON.parse(JSON.stringify(M.fields)) };
    }),
    poster: poster,
    textPx: textPx,
    fitIn: function (root) { return eachSim(root, fitPoster); },
    mount: mount,
    mountIn: function (root) { return eachSim(root, function (el) { if (el.__tpSim) return false; mount(el); return !!el.__tpSim; }); },
    unmountIn: function (root) { return eachSim(root, function (el) { if (!el.__tpSim) return false; el.__tpSim.stop(); return true; }); }
  };
})(window);

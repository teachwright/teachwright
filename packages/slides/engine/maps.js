/* 지도 엔진 1/2: 바탕 자료 풀기 · 투영 · 바탕 지도(땅·해안선·경계) 그리기 · 이름 찾기.
   위치 점·경로·이름표는 maps-draw.js 가 이 위에 얹는다. 화면(DOM) 없이도 돌아가는 순수 계산이라 서버·검사기에서도 쓴다.

   바탕 자료(map-data/world.js · korea.js · places.js)는 Natural Earth(퍼블릭 도메인)에서 만든 것이다.
   좌표는 모두 [경도, 위도]. 그릴 때만 투영해서 px 로 바꾼다. */
(function (g) {
  "use strict";
  var RAD = Math.PI / 180;
  function NAMES() { return g.TeachwrightMapNames || { VIEWS: {}, VIEW_ALIAS: {}, ALIAS: {}, GROUP: {}, SEAS: {}, CONTEXT: {} }; }
  function DATA() { return g.TeachwrightMapData || {}; }
  function r1(v) { return Math.round(v * 10) / 10; }
  /* 이름표 찾기는 자기 칸만: 'constructor'·'toString' 같은 객체 기본 속성 이름을 지명·보기로 잡지 않는다 */
  var HAS = Object.prototype.hasOwnProperty;
  function own(o, k) { return o && typeof k === "string" && HAS.call(o, k) ? o[k] : undefined; }

  /* ---------- 바탕 자료 풀기 ---------- */
  var AB = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_", ABI = {};
  (function () { for (var i = 0; i < AB.length; i++) ABI[AB.charAt(i)] = i; })();
  /* 글자열 하나 → 정수 좌표 [x0, y0, x1, y1, …] (차이값 + zigzag 가변 길이) */
  function decodeInts(s) {
    var out = [], v = 0, mul = 1, i, c, px = 0, py = 0, isX = true, d;
    for (i = 0; i < s.length; i++) {
      c = ABI[s.charAt(i)];
      v += (c & 31) * mul;
      if (c & 32) { mul *= 32; continue; }
      d = v % 2 ? -(v + 1) / 2 : v / 2;
      if (isX) { px += d; out.push(px); } else { py += d; out.push(py); }
      isX = !isX; v = 0; mul = 1;
    }
    return out;
  }
  var bases = {};
  /* base(id) → { q, box, arcs: [정수 좌표 배열], feats: [{ id, name, group, c: [경도, 위도], rings, i }], use: [호마다 쓰는 땅 번호들], rivers, byName, detail } */
  function base(id) {
    if (bases[id]) return bases[id];
    var raw = DATA()[id];
    if (!raw || !raw.arcs) return null;
    var b = { id: id, q: raw.q, box: raw.box, detail: raw.detail || null, src: raw.src || "" };
    b.arcs = raw.arcs.split(";").map(decodeInts);
    b.use = b.arcs.map(function () { return []; });
    b.byName = Object.create(null);
    b.feats = raw.feats.map(function (f, i) {
      var o = { i: i, id: f[0], name: f[1], group: f[2], c: f[3] ? [f[3][0] / raw.q, f[3][1] / raw.q] : null, rings: f[4] };
      o.rings.forEach(function (r) { r.forEach(function (x) { var u = b.use[x < 0 ? ~x : x]; if (u.indexOf(i) < 0) u.push(i); }); });
      if (o.name) b.byName[o.name] = o;
      return o;
    });
    b.rivers = (raw.rivers || []).map(function (r) { return { name: r[0], pts: decodeInts(r[1]) }; });
    bases[id] = b;
    return b;
  }
  /* 고리 하나의 좌표(도 단위) [[경도, 위도], …]. 닫는 점은 되풀이하지 않는다 */
  function ringCoords(b, ring) {
    var out = [], k, a, x, n, j, q = b.q;
    for (k = 0; k < ring.length; k++) {
      x = ring[k]; a = b.arcs[x < 0 ? ~x : x]; n = a.length / 2;
      for (j = k ? 1 : 0; j < n; j++) { var m = x < 0 ? n - 1 - j : j; out.push([a[m * 2] / q, a[m * 2 + 1] / q]); }
    }
    if (out.length > 1 && out[0][0] === out[out.length - 1][0] && out[0][1] === out[out.length - 1][1]) out.pop();
    return out;
  }

  /* ---------- 투영 ----------
     regional: 보기 가운데에 맞춘 람베르트 정적 방위 도법(넓이가 바르고, 가운데 둘레의 모양이 교과서 지도와 비슷하다)
     ee: Equal Earth(세계 전도. 넓이가 바르다) + 가운데 경도 옮기기 */
  function laea(lon0, lat0) {
    var s0 = Math.sin(lat0 * RAD), c0 = Math.cos(lat0 * RAD);
    return function (lon, lat) {
      var p = lat * RAD, dl = (lon - lon0) * RAD, sp = Math.sin(p), cp = Math.cos(p), cc = s0 * sp + c0 * cp * Math.cos(dl);
      if (cc < -0.6) return null; /* 지구 반대편: 그리지 않는다 */
      var k = Math.sqrt(2 / (1 + cc));
      return [k * cp * Math.sin(dl), -k * (c0 * sp - s0 * cp * Math.cos(dl))];
    };
  }
  var EE = [1.340264, -0.081106, 0.000893, 0.003796], EM = Math.sqrt(3) / 2;
  function equalEarth(lon, lat) { /* lon 은 가운데 경도를 뺀 값(-180~180) */
    var t = Math.asin(EM * Math.sin(lat * RAD)), t2 = t * t, t6 = t2 * t2 * t2;
    return [lon * RAD * Math.cos(t) / (EM * (EE[0] + 3 * EE[1] * t2 + t6 * (7 * EE[2] + 9 * EE[3] * t2))), -t * (EE[0] + EE[1] * t2 + t6 * (EE[2] + EE[3] * t2))];
  }
  function wrap(l) { return l > 180 ? l - 360 * Math.ceil((l - 180) / 360) : l < -180 ? l + 360 * Math.ceil((-180 - l) / 360) : l; }

  /* 보기 풀기: 이름·범위·자동 → { base, proj, lon, lat, center, name } */
  function resolveView(view, hint) {
    var N = NAMES(), v = null, name = "";
    if (typeof view === "string" && view) { name = own(N.VIEW_ALIAS, view.trim()) || view.trim(); v = own(N.VIEWS, name) || null; }
    else if (view && typeof view === "object" && Array.isArray(view.lon) && Array.isArray(view.lat)) {
      var lo = [+view.lon[0], +view.lon[1]], la = [+view.lat[0], +view.lat[1]];
      if (lo.concat(la).every(isFinite) && lo[1] > lo[0] && la[1] > la[0] && la[0] >= -85 && la[1] <= 85) v = { base: view.base === "korea" || view.base === "world" ? view.base : (hint && hint.base) || "world", lon: lo, lat: la };
    }
    if (!v) return null;
    return { name: name, base: v.base, proj: v.proj || "", center: v.center || 0, lon: v.lon || null, lat: v.lat || null };
  }

  /* 화면 맞춤: 보기 범위를 W×H 안에 넣는다. 바탕 자료가 없는 곳(자료 상자 밖)이 보이지 않게 그림 크기를 줄인다.
     → { w, h, pt(경도, 위도) → [x, y] | null, ee, center } */
  function frame(b, view, W, H) {
    var PAD = 14, i, t, raw, pts = [], ee = view.proj === "ee";
    if (ee) {
      var top = equalEarth(0, 84), left = equalEarth(-180, 0), s0 = Math.min((W - 2 * PAD) / (-2 * left[0]), (H - 2 * PAD) / (equalEarth(0, -58)[1] - top[1]));
      var w0 = Math.min(W, Math.round(-2 * left[0] * s0 + 2 * PAD)), h0 = Math.min(H, Math.round((equalEarth(0, -58)[1] - top[1]) * s0 + 2 * PAD)), c = view.center || 0;
      return { w: w0, h: h0, ee: true, center: c, scale: s0, pt: function (lon, lat) { var p = equalEarth(wrap(lon - c), lat); return [w0 / 2 + p[0] * s0, PAD + (p[1] - top[1]) * s0]; },
        raw: function (l, lat) { var p = equalEarth(l, lat); return [w0 / 2 + p[0] * s0, PAD + (p[1] - top[1]) * s0]; } };
    }
    var lon = view.lon, lat = view.lat, lon0 = (lon[0] + lon[1]) / 2, lat0 = (lat[0] + lat[1]) / 2, f = laea(lon0, lat0);
    for (i = 0; i <= 16; i++) { t = i / 16; pts.push(f(lon[0] + (lon[1] - lon[0]) * t, lat[0]), f(lon[0] + (lon[1] - lon[0]) * t, lat[1]), f(lon[0], lat[0] + (lat[1] - lat[0]) * t), f(lon[1], lat[0] + (lat[1] - lat[0]) * t)); }
    var x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9;
    pts.forEach(function (p) { if (!p) return; x0 = Math.min(x0, p[0]); x1 = Math.max(x1, p[0]); y0 = Math.min(y0, p[1]); y1 = Math.max(y1, p[1]); });
    var s = Math.min((W - 2 * PAD) / (x1 - x0), (H - 2 * PAD) / (y1 - y0)), cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
    /* 자료 상자의 안쪽 한계(px, 그림 가운데 기준): 서·동·남·북 변을 따라 가장 안쪽으로 들어온 값 */
    var lim = { l: -1e9, r: 1e9, t: -1e9, b: 1e9 }, q = b.q, B = b.box;
    if (b.id !== "world") {
      for (i = 0; i <= 24; i++) {
        t = i / 24;
        raw = f(B[0] / q, (B[1] + (B[3] - B[1]) * t) / q); if (raw) lim.l = Math.max(lim.l, (raw[0] - cx) * s);
        raw = f(B[2] / q, (B[1] + (B[3] - B[1]) * t) / q); if (raw) lim.r = Math.min(lim.r, (raw[0] - cx) * s);
        raw = f((B[0] + (B[2] - B[0]) * t) / q, B[3] / q); if (raw) lim.t = Math.max(lim.t, (raw[1] - cy) * s);
        raw = f((B[0] + (B[2] - B[0]) * t) / q, B[1] / q); if (raw) lim.b = Math.min(lim.b, (raw[1] - cy) * s);
      }
    }
    var hw = Math.min(W / 2, -lim.l, lim.r), hh = Math.min(H / 2, -lim.t, lim.b);
    var w = Math.max(120, Math.floor(hw * 2)), h = Math.max(120, Math.floor(hh * 2));
    return { w: w, h: h, ee: false, center: lon0, scale: s, pt: function (lo, la) { var p = f(lo, la); return p ? [w / 2 + (p[0] - cx) * s, h / 2 + (p[1] - cy) * s] : null; } };
  }

  /* ---------- 선·고리를 px 길로 ---------- */
  /* 화면에서 구별되지 않는 점 덜어 내기(Douglas–Peucker, tol px). 바탕 자료는 확대해도 쓸 수 있게 자세해서, 그릴 때마다 화면 크기에 맞춰 줄인다 */
  function thin(pts, tol) {
    var n = pts.length; if (n < 3) return pts;
    var keep = new Uint8Array(n), st = [0, n - 1], a, b, i, A, B, dx, dy, L, d, md, mi, P, tt, out = [];
    keep[0] = keep[n - 1] = 1;
    while (st.length) {
      b = st.pop(); a = st.pop(); if (b - a < 2) continue;
      A = pts[a]; B = pts[b]; dx = B[0] - A[0]; dy = B[1] - A[1]; L = dx * dx + dy * dy; md = -1; mi = -1;
      for (i = a + 1; i < b; i++) {
        P = pts[i];
        if (!L) d = (P[0] - A[0]) * (P[0] - A[0]) + (P[1] - A[1]) * (P[1] - A[1]);
        else { tt = ((P[0] - A[0]) * dx + (P[1] - A[1]) * dy) / L; tt = tt < 0 ? 0 : tt > 1 ? 1 : tt; d = Math.pow(P[0] - A[0] - tt * dx, 2) + Math.pow(P[1] - A[1] - tt * dy, 2); }
        if (d > md) { md = d; mi = i; }
      }
      if (md > tol * tol) { keep[mi] = 1; st.push(a, mi, mi, b); }
    }
    for (i = 0; i < n; i++) if (keep[i]) out.push(pts[i]);
    return out;
  }
  /* px 점 목록 → SVG 길(첫 점만 절대 좌표, 뒤는 차이값이라 글자 수가 적다). raw 가 참이면 점을 덜어 내지 않는다 */
  function pathOf(pts, closed, raw) {
    if (pts.length < 2) return "";
    var p = raw ? pts : closed ? thin(pts.concat([pts[0]]), 0.6) : thin(pts, 0.6), i, x, y, lx, ly, d;
    if (closed && !raw) p = p.slice(0, -1);
    if (closed && p.length < 3) return "";
    lx = r1(p[0][0]); ly = r1(p[0][1]); d = "M" + lx + " " + ly + "l";
    for (i = 1; i < p.length; i++) { x = r1(p[i][0]); y = r1(p[i][1]); d += (i > 1 ? " " : "") + r1(x - lx) + " " + r1(y - ly); lx = x; ly = y; }
    return d + (closed ? "Z" : "");
  }
  function bbox(pts) {
    var b = [1e9, 1e9, -1e9, -1e9], i, p;
    for (i = 0; i < pts.length; i++) { p = pts[i]; if (p[0] < b[0]) b[0] = p[0]; if (p[0] > b[2]) b[2] = p[0]; if (p[1] < b[1]) b[1] = p[1]; if (p[1] > b[3]) b[3] = p[1]; }
    return b;
  }
  function seen(bb, F, m) { return bb[2] >= -m && bb[0] <= F.w + m && bb[3] >= -m && bb[1] <= F.h + m; }
  /* 세계 전도: 가운데 경도를 옮기면 지도 끝(가운데+180도)을 넘는 땅을 둘로 잘라야 한다.
     경도를 이어 붙인 뒤(unwrap) -180~180 창으로 자르고, 창 밖으로 나간 쪽은 360도 옮겨 한 번 더 자른다 */
  function unwrapLons(coords, center) {
    var out = [], prev = null, i, l;
    for (i = 0; i < coords.length; i++) { l = wrap(coords[i][0] - center); if (prev !== null) l = prev + wrap(l - prev); out.push([l, coords[i][1]]); prev = l; }
    return out;
  }
  function clipPolyX(pts, lo, hi) {
    [[lo, 1], [hi, -1]].forEach(function (e) {
      var inp = pts, v = e[0], sg = e[1], i, a, b, ia, ib; pts = [];
      for (i = 0; i < inp.length; i++) {
        a = inp[i]; b = inp[(i + 1) % inp.length]; ia = (a[0] - v) * sg >= 0; ib = (b[0] - v) * sg >= 0;
        if (ia) pts.push(a);
        if (ia !== ib) pts.push([v, a[1] + (b[1] - a[1]) * (v - a[0]) / (b[0] - a[0])]);
      }
    });
    return pts;
  }
  function clipLineX(pts, lo, hi) {
    var out = [], cur = [], i, a, b, ia, ib, t0, t1, cut = function (a2, b2, v) { return [v, a2[1] + (b2[1] - a2[1]) * (v - a2[0]) / (b2[0] - a2[0])]; };
    for (i = 0; i + 1 < pts.length; i++) {
      a = pts[i]; b = pts[i + 1]; ia = a[0] >= lo && a[0] <= hi; ib = b[0] >= lo && b[0] <= hi;
      if (ia && !cur.length) cur.push(a);
      if (ia && ib) { cur.push(b); continue; }
      if (ia && !ib) { cur.push(cut(a, b, b[0] > hi ? hi : lo)); out.push(cur); cur = []; continue; }
      if (!ia && ib) { cur = [cut(a, b, a[0] > hi ? hi : lo), b]; continue; }
      if ((a[0] < lo && b[0] > hi) || (a[0] > hi && b[0] < lo)) { t0 = cut(a, b, a[0] < lo ? lo : hi); t1 = cut(a, b, a[0] < lo ? hi : lo); out.push([t0, t1]); }
    }
    if (cur.length > 1) out.push(cur);
    return out;
  }
  /* 고리(도 단위 좌표) → px 고리 목록 */
  function projRing(F, coords) {
    var out = [], pts, i, p;
    if (!F.ee) {
      pts = [];
      for (i = 0; i < coords.length; i++) { p = F.pt(coords[i][0], coords[i][1]); if (p) pts.push(p); }
      if (pts.length >= 3) out.push(pts);
      return out;
    }
    var u = unwrapLons(coords, F.center), lo = 1e9, hi = -1e9;
    u.forEach(function (q) { if (q[0] < lo) lo = q[0]; if (q[0] > hi) hi = q[0]; });
    [0, 360, -360].forEach(function (sh) {
      if (lo + sh > 180 || hi + sh < -180) return;
      var s = sh ? u.map(function (q) { return [q[0] + sh, q[1]]; }) : u;
      if (lo + sh < -180 || hi + sh > 180) s = clipPolyX(s, -180, 180);
      if (s.length >= 3) out.push(s.map(function (q) { return F.raw(q[0], q[1]); }));
    });
    return out;
  }
  function projLine(F, coords) {
    var out = [], cur = [], i, p;
    if (!F.ee) {
      for (i = 0; i < coords.length; i++) { p = F.pt(coords[i][0], coords[i][1]); if (p) cur.push(p); else { if (cur.length > 1) out.push(cur); cur = []; } }
      if (cur.length > 1) out.push(cur);
      return out;
    }
    var u = unwrapLons(coords, F.center);
    [0, 360, -360].forEach(function (sh) {
      clipLineX(sh ? u.map(function (q) { return [q[0] + sh, q[1]]; }) : u, -180, 180).forEach(function (l) { out.push(l.map(function (q) { return F.raw(q[0], q[1]); })); });
    });
    return out;
  }

  /* ---------- 바탕 지도 ----------
     borders: "시도"(시도 경계 + 군사 분계선) · "남북"(군사 분계선만) · "없음"(나누지 않은 한반도). world 는 늘 나라 경계를 그린다 */
  var layers = {}, layerKeys = [];
  function baseLayer(b, view, W, H, borders) {
    var key = [b.id, view.proj, view.center, view.lon, view.lat, W, H, borders].join("|");
    if (layers[key]) return layers[key];
    var F = frame(b, view, W, H), q = b.q, B = b.box, det = b.detail;
    var L = { F: F, w: F.w, h: F.h, feat: [], land: "", ctx: "", coast: "", border: "", prov: "", mdl: "", river: "", riverPx: {} };
    b.feats.forEach(function (f) {
      var rings = [], d = "", bb = [1e9, 1e9, -1e9, -1e9];
      f.rings.forEach(function (r) {
        projRing(F, ringCoords(b, r)).forEach(function (px) {
          var rb = bbox(px);
          if (!seen(rb, F, 4) || (rb[2] - rb[0] < 1.6 && rb[3] - rb[1] < 1.6)) return;
          var p = pathOf(px, true); if (!p) return;
          rings.push({ px: px, bb: rb }); d += p;
          bb = [Math.min(bb[0], rb[0]), Math.min(bb[1], rb[1]), Math.max(bb[2], rb[2]), Math.max(bb[3], rb[3])];
        });
      });
      L.feat[f.i] = rings.length ? { d: d, rings: rings, bb: bb } : null;
      if (!d) return;
      if (det && det.indexOf(f.group) < 0) L.ctx += d; else L.land += d;
    });
    /* 선: 호를 한 번씩만. 자료 상자 변 위의 선분(잘린 자리·날짜 변경선)은 긋지 않는다 */
    function edge(x, y) { return (x === B[0] ? 1 : 0) | (x === B[2] ? 2 : 0) | (y === B[1] ? 4 : 0) | (y === B[3] ? 8 : 0); }
    b.arcs.forEach(function (a, ai) {
      var u = b.use[ai], cls = "coast", f0, f1;
      if (u.length >= 2) {
        f0 = b.feats[u[0]]; f1 = b.feats[u[1]];
        if (!det) cls = "border";
        else if (f0.group !== f1.group) cls = det.indexOf(f0.group) >= 0 && det.indexOf(f1.group) >= 0 ? (borders === "없음" ? "" : "mdl") : "border";
        else cls = det.indexOf(f0.group) >= 0 && borders === "시도" ? "prov" : "";
      } else if (!u.length) cls = "";
      if (!cls || (!L.feat[u[0]] && !(u[1] != null && L.feat[u[1]]))) return;
      var runs = [], cur = [], i, n = a.length / 2, e0, e1;
      for (i = 0; i < n; i++) {
        e1 = edge(a[i * 2], a[i * 2 + 1]);
        if (i && (e0 & e1)) { if (cur.length > 1) runs.push(cur); cur = []; }
        cur.push([a[i * 2] / q, a[i * 2 + 1] / q]); e0 = e1;
      }
      if (cur.length > 1) runs.push(cur);
      runs.forEach(function (run) { projLine(F, run).forEach(function (px) { if (seen(bbox(px), F, 4)) L[cls] += pathOf(px, false); }); });
    });
    b.rivers.forEach(function (rv) {
      var co = [], i;
      for (i = 0; i < rv.pts.length; i += 2) co.push([rv.pts[i] / q, rv.pts[i + 1] / q]);
      projLine(F, co).forEach(function (px) { if (!seen(bbox(px), F, 4)) return; L.river += pathOf(px, false); (L.riverPx[rv.name] = L.riverPx[rv.name] || []).push(px); });
    });
    /* 너무 작아 보이지 않는 섬(독도): 자리에 작은 점을 찍는다 */
    L.islets = [];
    (NAMES().ISLETS && NAMES().ISLETS[b.id] || []).forEach(function (it) {
      var p = F.pt(it[1], it[2]);
      if (p && p[0] > 8 && p[0] < F.w - 8 && p[1] > 8 && p[1] < F.h - 8) L.islets.push({ name: it[0], x: p[0], y: p[1] });
    });
    layers[key] = L; layerKeys.push(key);
    if (layerKeys.length > 8) delete layers[layerKeys.shift()];
    return L;
  }

  /* ---------- 이름 찾기 ---------- */
  var placeIdx = null;
  function places() {
    if (placeIdx) return placeIdx;
    var list = DATA().places; if (!list) return {};
    placeIdx = Object.create(null);
    list.forEach(function (r) { String(r[3]).split("|").forEach(function (n) { if (!(n in placeIdx)) placeIdx[n] = r; }); });
    return placeIdx;
  }
  function clean(s) { return String(s == null ? "" : s).replace(/\s+/g, " ").trim(); }
  /* 지역 이름 → 그 이름에 드는 땅 목록과 이름표 자리. 없으면 null */
  function findRegion(b, name) {
    var N = NAMES(), n = clean(name), al = own(own(N.ALIAS, b.id), n), grp = own(own(N.GROUP, b.id), n), f, list, at;
    if (!n) return null;
    f = own(b.byName, al || n);
    if (f) return { name: f.name, feats: [f], c: f.c };
    if (grp) {
      list = b.feats.filter(function (x) {
        return (grp.group && x.group === grp.group) || (grp.groups && grp.groups.indexOf(x.group) >= 0) || (grp.ids && grp.ids.indexOf(x.id) >= 0) || (grp.names && grp.names.indexOf(x.name) >= 0);
      });
      if (!list.length) return null;
      at = grp.at ? list.filter(function (x) { return x.id === grp.at; })[0] : null;
      return { name: n, feats: list, c: at ? at.c : null };
    }
    return null;
  }
  /* 지명 → [경도, 위도]. 표에 없으면 null (지어내지 않는다) */
  function findPlace(name) {
    var n = clean(name), P = places(), r = own(P, n) || own(P, n.replace(/(특별자치시|특별자치도|광역시|특별시|직할시)$/, "")) || (n.length > 2 ? own(P, n.replace(/[시군]$/, "")) : null);
    return r ? [r[0], r[1]] : null;
  }
  /* 경도·위도가 어느 땅 위인가(확인용): 그 땅의 이름, 없으면 "" */
  function regionAt(baseId, lon, lat) {
    var b = base(baseId), hit = "";
    if (!b) return "";
    b.feats.some(function (f) {
      var inside = false;
      f.rings.forEach(function (r) {
        var co = ringCoords(b, r), i, j, a, c;
        for (i = 0, j = co.length - 1; i < co.length; j = i++) { a = co[i]; c = co[j]; if ((a[1] > lat) !== (c[1] > lat) && lon < (c[0] - a[0]) * (lat - a[1]) / (c[1] - a[1]) + a[0]) inside = !inside; }
      });
      if (inside) hit = f.name || f.group;
      return inside;
    });
    return hit;
  }

  g.TeachwrightMaps = {
    version: 1,
    ready: function (id) { return !!base(id || "world"); },
    base: base, resolveView: resolveView, baseLayer: baseLayer, findRegion: findRegion, findPlace: findPlace, regionAt: regionAt,
    views: function () { return Object.keys(NAMES().VIEWS); },
    _: { pathOf: pathOf, bbox: bbox, projLine: projLine, r1: r1, clean: clean, NAMES: NAMES }
  };
})(typeof window !== "undefined" ? window : globalThis);

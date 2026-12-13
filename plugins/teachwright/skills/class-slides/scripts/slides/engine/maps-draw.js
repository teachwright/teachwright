/* 지도 엔진 2/2: 지역 칠하기 · 위치 점 · 이동 경로 · 이름표 자동 배치 · 범례 · 단계 공개.
   TeachwrightMaps.render(지도 설정, { w, h, mode }) → { svg, w, h, steps, list, warnings }

   지도 설정(덱 JSON 의 map)
     view     "한반도" | "남한" | "동아시아" | "세계" | "유럽" … 또는 { lon: [서, 동], lat: [남, 북] }. 없으면 내용에 맞춰 고른다
     borders  한반도 지도의 경계: "시도"(기본) | "남북" | "없음"(분단 이전)
     regions  [{ name, color, label, key, step, text }]         지역 칠하기 (시도·나라·묶음 이름)
     points   [{ name, at, lon, lat, label, kind, color, key, step, text }]   위치 점 (kind: dot | num | star)
     routes   [{ via: [지명 | [경도, 위도]…], label, color, arrow, dash, straight, key, step, text }]   이동 경로·화살표
     lines    [{ lat, label }]                                    위선 (예: 38도선)
     rivers   ["낙동강"]                                          이름을 적을 강 (한반도 지도)
     names · seas · legend · reveal   true | false
   step = 몇 번째 클릭에 나타나는지(같은 번호는 함께, 0 = 처음부터). text = 지도 옆 목록에 적을 한 줄.
   지명·지역 이름이 표에 없으면 그리지 않고 warnings 에 남긴다(위치를 지어내지 않는다). */
(function (g) {
  "use strict";
  var M = g.TeachwrightMaps;
  if (!M || !M._) return;
  var pathOf = M._.pathOf, bbox = M._.bbox, r1 = M._.r1, clean = M._.clean, NAMES = M._.NAMES;
  var FS = 24; /* 그림 속 글자 최소 크기(장면 px). 디자인 규칙 3-3: 그림 속 글자 권장 24 */
  var MAX = { regions: 40, points: 16, routes: 10, lines: 4, text: 40 };

  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function arr(v) { return Array.isArray(v) ? v : []; }
  /* 글자 폭 어림(굵은 글자 기준, 조금 넉넉하게): 한글·한자 0.96em, 그 밖 0.6em, 빈칸 0.3em */
  function tw(s, fs) {
    var w = 0, i, ch; s = String(s);
    for (i = 0; i < s.length; i++) { ch = s.charCodeAt(i); w += ch > 0x2e80 ? fs * 0.96 : ch === 32 ? fs * 0.3 : (ch === 183 || ch === 46 || ch === 44) ? fs * 0.36 : fs * 0.6; }
    return w;
  }

  /* 색: 테마 색(강조·보조) 또는 정해 둔 색. 밝은 바탕·어두운 바탕 모두에서 읽히는 값만 둔다 */
  var COLORS = {
    accent: "var(--accent,#d9482f)", accent2: "var(--accent2,#2f6fd9)",
    red: "#e5484d", blue: "#3b82f6", green: "#2f9e5b", orange: "#f08c00", purple: "#8b5cf6", teal: "#0d9488", yellow: "#d9a406", gray: "var(--map-gray,#8a94a3)"
  };
  var COLOR_KO = { "강조": "accent", "보조": "accent2", "빨강": "red", "파랑": "blue", "초록": "green", "주황": "orange", "보라": "purple", "청록": "teal", "노랑": "yellow", "회색": "gray" };
  function colorKey(v, def) { v = clean(v); v = COLOR_KO[v] || v; return COLORS[v] ? v : def; }

  /* ---------- 설정 다듬기 ---------- */
  function lonlat(o) {
    var a = Array.isArray(o) ? o : o && Array.isArray(o.at) ? o.at : o && typeof o === "object" && o.lon != null ? [o.lon, o.lat] : null;
    if (!a) return null;
    var lo = +a[0], la = +a[1];
    return isFinite(lo) && isFinite(la) && lo >= -180 && lo <= 180 && la >= -85 && la <= 85 ? [lo, la] : null;
  }
  function stepOf(v) { v = Math.round(+v); return isFinite(v) && v >= 0 && v <= 30 ? v : null; }
  function txt(v) { return clean(v).slice(0, MAX.text); }
  /* normalize(지도 설정) → 형식만 바로잡은 사본(원본은 바꾸지 않는다). 이름 풀이는 render 에서 한다 */
  function normalize(spec) {
    var s = spec && typeof spec === "object" ? spec : {};
    var out = { view: typeof s.view === "string" ? clean(s.view) : (s.view && typeof s.view === "object" ? { lon: arr(s.view.lon).slice(0, 2), lat: arr(s.view.lat).slice(0, 2) } : ""),
      base: s.base === "korea" || s.base === "world" ? s.base : "", borders: ["시도", "남북", "없음"].indexOf(s.borders) >= 0 ? s.borders : "시도",
      names: s.names !== false, seas: s.seas !== false, legend: s.legend !== false, reveal: s.reveal !== false,
      rivers: arr(s.rivers).slice(0, 4).map(txt).filter(Boolean), alt: txt(s.alt) };
    out.regions = arr(s.regions).slice(0, MAX.regions).map(function (r, i) {
      r = typeof r === "string" ? { name: r } : r || {};
      return { i: i, name: txt(r.name), color: colorKey(r.color, "accent"), label: r.label === false ? false : txt(r.label === true ? "" : r.label), key: txt(r.key), step: stepOf(r.step), text: txt(r.text) };
    }).filter(function (r) { return r.name; });
    out.points = arr(s.points).slice(0, MAX.points).map(function (p, i) {
      p = typeof p === "string" ? { name: p } : p || {};
      var at = typeof p.at === "string" ? txt(p.at) : "";
      return { i: i, name: txt(p.name), at: at, ll: lonlat(p), label: p.label === false ? false : txt(p.label), kind: ["dot", "num", "star"].indexOf(p.kind) >= 0 ? p.kind : "dot",
        color: colorKey(p.color, "accent"), key: txt(p.key), step: stepOf(p.step), text: txt(p.text) };
    }).filter(function (p) { return p.name || p.at || p.ll; });
    out.routes = arr(s.routes).slice(0, MAX.routes).map(function (r, i) {
      r = r || {};
      return { i: i, via: arr(r.via).slice(0, 12).map(function (v) { return typeof v === "string" ? txt(v) : lonlat(v); }).filter(Boolean), label: txt(r.label), color: colorKey(r.color, "accent"),
        arrow: r.arrow !== false, dash: r.dash === true, straight: r.straight === true, key: txt(r.key), step: stepOf(r.step), text: txt(r.text) };
    }).filter(function (r) { return r.via.length >= 2; });
    out.lines = arr(s.lines).slice(0, MAX.lines).map(function (l) { l = l || {}; return { lat: +l.lat, label: txt(l.label) }; }).filter(function (l) { return isFinite(l.lat) && l.lat > -80 && l.lat < 80; });
    return out;
  }

  /* 단계 번호 매기기: 적힌 번호가 하나도 없으면 점 → 경로 순서로 하나씩. 지역은 번호를 적은 것만 단계로 나온다.
     마지막에 1, 2, 3 … 으로 빈 번호 없이 다시 매긴다 */
  function assignSteps(s) {
    var els = [].concat(s.regions, s.points, s.routes), any = els.some(function (e) { return e.step != null; }), n = 0, used = [], map = {};
    if (!s.reveal) { els.forEach(function (e) { e.step = 0; }); return 0; }
    if (!any) { s.points.forEach(function (e) { e.step = ++n; }); s.routes.forEach(function (e) { e.step = ++n; }); }
    els.forEach(function (e) { if (e.step == null) e.step = 0; if (e.step > 0 && used.indexOf(e.step) < 0) used.push(e.step); });
    used.sort(function (a, b) { return a - b; }).forEach(function (v, i) { map[v] = i + 1; });
    els.forEach(function (e) { if (e.step > 0) e.step = map[e.step]; });
    return used.length;
  }

  /* ---------- 보기 고르기 ---------- */
  var KOREA_BOX = [123.5, 32.8, 132.3, 43.3];
  function autoView(s, coords, regionNames) {
    var kb = M.base("korea"), wb = M.base("world"), N = NAMES();
    var inKorea = kb && coords.every(function (c) { return c[0] >= KOREA_BOX[0] && c[0] <= KOREA_BOX[2] && c[1] >= KOREA_BOX[1] && c[1] <= KOREA_BOX[3]; }) &&
      regionNames.every(function (n) { return M.findRegion(kb, n); }) && (coords.length || regionNames.length);
    var baseId = s.base || (inKorea ? "korea" : "world"), b = M.base(baseId) || wb || kb;
    if (!b) return null;
    baseId = b.id;
    /* 지역이 차지하는 범위도 넣는다 */
    var all = coords.slice();
    regionNames.forEach(function (n) {
      var rg = M.findRegion(b, n); if (!rg) return;
      rg.feats.forEach(function (f) { if (f.c) all.push(f.c); });
    });
    if (!all.length) return M.resolveView(baseId === "korea" ? "한반도" : "세계");
    var lo0 = 1e9, lo1 = -1e9, la0 = 1e9, la1 = -1e9;
    all.forEach(function (c) { lo0 = Math.min(lo0, c[0]); lo1 = Math.max(lo1, c[0]); la0 = Math.min(la0, c[1]); la1 = Math.max(la1, c[1]); });
    if (baseId === "world" && lo1 - lo0 > 150) return M.resolveView("세계");
    var minSpan = baseId === "korea" ? 2.4 : 14, dx = Math.max(minSpan, (lo1 - lo0) * 1.4) / 2, dy = Math.max(minSpan * 0.8, (la1 - la0) * 1.4) / 2, cx = (lo0 + lo1) / 2, cy = (la0 + la1) / 2;
    var want = { lon: [cx - dx, cx + dx], lat: [Math.max(-80, cy - dy), Math.min(80, cy + dy)] }, best = null, bestA = 1e9, wantA = (want.lon[1] - want.lon[0]) * (want.lat[1] - want.lat[0]);
    /* 내용이 다 들어가는 정해진 보기 가운데 가장 좁은 것. 너무 헐렁하면(넓이 4배 초과) 내용에 맞춘 범위를 쓴다 */
    Object.keys(N.VIEWS).forEach(function (k) {
      var v = N.VIEWS[k]; if (v.base !== baseId || !v.lon) return;
      if (lo0 < v.lon[0] + 0.3 || lo1 > v.lon[1] - 0.3 || la0 < v.lat[0] + 0.3 || la1 > v.lat[1] - 0.3) return;
      var a = (v.lon[1] - v.lon[0]) * (v.lat[1] - v.lat[0]);
      if (a < bestA) { bestA = a; best = k; }
    });
    if (best && bestA <= wantA * 4) return M.resolveView(best);
    if (baseId === "korea") { var kq = b.q, B = b.box; want.lon = [Math.max(B[0] / kq + 1, want.lon[0]), Math.min(B[2] / kq - 1, want.lon[1])]; want.lat = [Math.max(B[1] / kq + 1, want.lat[0]), Math.min(B[3] / kq - 1, want.lat[1])]; }
    return M.resolveView({ base: baseId, lon: want.lon, lat: want.lat });
  }

  /* ---------- 도형 ---------- */
  function hit(a, b, m) { return a.x < b.x + b.w + m && a.x + a.w + m > b.x && a.y < b.y + b.h + m && a.y + a.h + m > b.y; }
  function inPx(pt, ring) {
    var c = false, i, j, a, b;
    for (i = 0, j = ring.length - 1; i < ring.length; j = i++) { a = ring[i]; b = ring[j]; if ((a[1] > pt[1]) !== (b[1] > pt[1]) && pt[0] < (b[0] - a[0]) * (pt[1] - a[1]) / (b[1] - a[1]) + a[0]) c = !c; }
    return c;
  }
  function landAt(L, x, y) {
    var i, j, f, r, inside;
    for (i = 0; i < L.feat.length; i++) {
      f = L.feat[i]; if (!f || x < f.bb[0] || x > f.bb[2] || y < f.bb[1] || y > f.bb[3]) continue;
      inside = false;
      for (j = 0; j < f.rings.length; j++) { r = f.rings[j]; if (x < r.bb[0] || x > r.bb[2] || y < r.bb[1] || y > r.bb[3]) continue; if (inPx([x, y], r.px)) inside = !inside; }
      if (inside) return true;
    }
    return false;
  }
  /* 점들을 부드럽게 잇는 길의 표본 점(px). 두 점이면 살짝 휜 활 모양, 셋 이상이면 점을 모두 지나는 곡선 */
  function curve(pts, straight) {
    var out = [], i, t, k, n = pts.length;
    if (straight || n < 2) return pts.slice();
    if (n === 2) {
      var a = pts[0], b = pts[1], dx = b[0] - a[0], dy = b[1] - a[1], len = Math.sqrt(dx * dx + dy * dy) || 1, bend = Math.min(60, len * 0.16), cx = (a[0] + b[0]) / 2 + dy / len * bend, cy = (a[1] + b[1]) / 2 - dx / len * bend;
      for (i = 0; i <= 24; i++) { t = i / 24; out.push([(1 - t) * (1 - t) * a[0] + 2 * t * (1 - t) * cx + t * t * b[0], (1 - t) * (1 - t) * a[1] + 2 * t * (1 - t) * cy + t * t * b[1]]); }
      return out;
    }
    for (i = 0; i < n - 1; i++) {
      var p0 = pts[Math.max(0, i - 1)], p1 = pts[i], p2 = pts[i + 1], p3 = pts[Math.min(n - 1, i + 2)];
      for (k = i ? 1 : 0; k <= 12; k++) {
        t = k / 12;
        out.push([0, 1].map(function (d) { return 0.5 * (2 * p1[d] + (p2[d] - p0[d]) * t + (2 * p0[d] - 5 * p1[d] + 4 * p2[d] - p3[d]) * t * t + (3 * p1[d] - p0[d] - 3 * p2[d] + p3[d]) * t * t * t); }));
      }
    }
    return out;
  }
  function polyLen(p) { var l = 0, i; for (i = 1; i < p.length; i++) l += Math.sqrt(Math.pow(p[i][0] - p[i - 1][0], 2) + Math.pow(p[i][1] - p[i - 1][1], 2)); return l; }
  /* 길의 앞뒤를 a, b px 만큼 잘라 낸다(점 표시·화살촉 자리) */
  function trim(p, a, b) {
    var total = polyLen(p), out = [], acc = 0, i, seg, t, from = a, to = total - b, x, y;
    if (to - from < 8) return p.slice();
    for (i = 1; i < p.length; i++) {
      seg = Math.sqrt(Math.pow(p[i][0] - p[i - 1][0], 2) + Math.pow(p[i][1] - p[i - 1][1], 2)) || 1e-6;
      if (acc + seg >= from && acc <= to) {
        if (!out.length) { t = Math.max(0, (from - acc) / seg); out.push([p[i - 1][0] + (p[i][0] - p[i - 1][0]) * t, p[i - 1][1] + (p[i][1] - p[i - 1][1]) * t]); }
        if (acc + seg > to) { t = (to - acc) / seg; x = p[i - 1][0] + (p[i][0] - p[i - 1][0]) * t; y = p[i - 1][1] + (p[i][1] - p[i - 1][1]) * t; out.push([x, y]); break; }
        out.push(p[i]);
      }
      acc += seg;
    }
    return out.length > 1 ? out : p.slice();
  }
  function at(p, frac) {
    var total = polyLen(p), want = total * frac, acc = 0, i, seg, t;
    for (i = 1; i < p.length; i++) {
      seg = Math.sqrt(Math.pow(p[i][0] - p[i - 1][0], 2) + Math.pow(p[i][1] - p[i - 1][1], 2)) || 1e-6;
      if (acc + seg >= want) { t = (want - acc) / seg; return { x: p[i - 1][0] + (p[i][0] - p[i - 1][0]) * t, y: p[i - 1][1] + (p[i][1] - p[i - 1][1]) * t, dx: (p[i][0] - p[i - 1][0]) / seg, dy: (p[i][1] - p[i - 1][1]) / seg }; }
      acc += seg;
    }
    return { x: p[p.length - 1][0], y: p[p.length - 1][1], dx: 1, dy: 0 };
  }

  /* ---------- 이름표 자리 찾기 ----------
     점 둘레 여덟 방향 × 세 거리(붙여서 · 조금 떨어져 · 멀리, 떨어지면 이음선)를 차례로 재서
     다른 이름표·점·범례와 겹치지 않고 그림 안에 들어오는 자리 가운데 값이 가장 싼 곳을 고른다.
     값: 거리 · 방향 순서 · 경로 선을 가리는 정도 · 땅을 가리는 정도(바다 쪽이 읽기 쉽다) */
  var DIRS = [[1, 0], [-1, 0], [1, -1], [1, 1], [-1, -1], [-1, 1], [0, -1], [0, 1]];
  function placeLabel(env, ax, ay, r, w, h, self) {
    var best = null, ring, i, d, gap, x, y, box, cost, k, bad;
    for (ring = 0; ring < 5; ring++) {
      gap = [7, 30, 58, 92, 130][ring];
      for (i = 0; i < DIRS.length; i++) {
        d = DIRS[i];
        x = d[0] > 0 ? ax + (d[1] ? r * 0.6 : r) + gap * (d[1] ? 0.75 : 1) : d[0] < 0 ? ax - (d[1] ? r * 0.6 : r) - gap * (d[1] ? 0.75 : 1) - w : ax - w / 2;
        y = d[1] > 0 ? ay + (d[0] ? r * 0.6 : r) + gap * (d[0] ? 0.75 : 1) : d[1] < 0 ? ay - (d[0] ? r * 0.6 : r) - gap * (d[0] ? 0.75 : 1) - h : ay - h / 2;
        box = { x: x, y: y, w: w, h: h };
        if (x < 5 || y < 5 || x + w > env.w - 5 || y + h > env.h - 5) continue;
        bad = false;
        for (k = 0; k < env.occ.length; k++) if (env.occ[k] !== self && hit(box, env.occ[k], 3)) { bad = true; break; }
        if (bad) continue;
        cost = ring * 5 + i * 0.35;
        for (k = 0; k < env.lines.length; k++) if (env.lines[k][0] > x - 4 && env.lines[k][0] < x + w + 4 && env.lines[k][1] > y - 4 && env.lines[k][1] < y + h + 4) cost += 1.4;
        cost += (landAt(env.L, x + 6, y + h / 2) ? 0.5 : 0) + (landAt(env.L, x + w / 2, y + h / 2) ? 0.5 : 0) + (landAt(env.L, x + w - 6, y + h / 2) ? 0.5 : 0);
        if (!best || cost < best.cost) best = { x: x, y: y, w: w, h: h, cost: cost, lead: ring > 0 };
      }
      if (best && best.cost < (ring + 1) * 5) break;
    }
    return best;
  }

  /* ---------- 그리기 ---------- */
  function elOpen(cls, step, mode, base) {
    if (mode === "steps" && step > 0) return '<g class="mp-el ' + cls + ' f" data-s="' + (base + step) + '">';
    if (mode === "auto" && step > 0) return '<g class="mp-el ' + cls + ' mp-auto" style="--mp-d:' + r1(0.5 + (step - 1) * 0.9) + 's">';
    return '<g class="mp-el ' + cls + '">';
  }
  function labelSvg(b, s, fs, cls) {
    return '<rect class="mp-tag' + (cls || "") + '" x="' + r1(b.x) + '" y="' + r1(b.y) + '" width="' + r1(b.w) + '" height="' + r1(b.h) + '" rx="7"/>' +
      '<text class="mp-tag-t" x="' + r1(b.x + b.w / 2) + '" y="' + r1(b.y + b.h / 2) + '" font-size="' + fs + '">' + esc(s) + "</text>";
  }
  function star(x, y, R) {
    var d = "", i, a, rr;
    for (i = 0; i < 10; i++) { a = -Math.PI / 2 + i * Math.PI / 5; rr = i % 2 ? R * 0.46 : R; d += (i ? "L" : "M") + r1(x + rr * Math.cos(a)) + " " + r1(y + rr * Math.sin(a)); }
    return d + "Z";
  }

  function render(spec, opts) {
    opts = opts || {};
    var warnings = [], s = normalize(spec), W = Math.max(240, Math.min(1600, +opts.w || 760)), H = Math.max(200, Math.min(900, +opts.h || 560));
    var mode = opts.mode === "steps" || opts.mode === "auto" ? opts.mode : "static", sb = Math.max(0, +opts.stepBase || 0), fs = Math.max(FS, Math.min(34, +opts.fs || FS));
    var steps = assignSteps(s);

    /* 1) 이름을 좌표로. 표에 없는 이름은 그리지 않고 알린다 */
    function coordOf(v, b) {
      if (Array.isArray(v)) return v;
      var p = M.findPlace(v); if (p) return p;
      var rg = b && M.findRegion(b, v);
      return rg && rg.c ? rg.c : null;
    }
    var pre = M.base(s.base || "korea") || M.base("world"), coords = [];
    if (!pre) return { svg: "", w: 0, h: 0, steps: 0, list: [], warnings: ["지도 바탕 자료가 실려 있지 않습니다"] };
    s.points.forEach(function (p) { p.co = p.ll || coordOf(p.at || p.name, null); if (p.co) coords.push(p.co); });
    s.routes.forEach(function (r) { r.via.forEach(function (v) { var c = Array.isArray(v) ? v : M.findPlace(v); if (c) coords.push(c); }); });
    var view = s.view ? M.resolveView(s.view, { base: s.base }) : null;
    if (s.view && !view) warnings.push("지도 보기 이름을 알 수 없어 내용에 맞춰 골랐습니다: " + (typeof s.view === "string" ? s.view : "범위"));
    if (!view) view = autoView(s, coords, s.regions.map(function (r) { return r.name; }));
    var b = view ? M.base(view.base) : null;
    if (!b) return { svg: "", w: 0, h: 0, steps: 0, list: [], warnings: ["지도 바탕 자료가 실려 있지 않습니다: " + (view ? view.base : "")] };
    var L = M.baseLayer(b, view, W, H, s.borders), F = L.F, w = L.w, h = L.h;
    var env = { w: w, h: h, occ: [], lines: [], L: L };
    function px(co) { var p = co ? F.pt(co[0], co[1]) : null; return p && p[0] >= 4 && p[0] <= w - 4 && p[1] >= 4 && p[1] <= h - 4 ? p : null; }

    /* 2) 지역 */
    var legend = [];
    function legendAdd(type, key, color) { if (key && !legend.some(function (l) { return l.key === key && l.type === type; })) legend.push({ type: type, key: key, color: color }); }
    s.regions.forEach(function (rgn) {
      var rg = M.findRegion(b, rgn.name), d = "", bb = [1e9, 1e9, -1e9, -1e9];
      if (!rg) { warnings.push("지역 이름을 찾지 못해 칠하지 않았습니다: " + rgn.name); rgn.miss = true; return; }
      rg.feats.forEach(function (f) { var lf = L.feat[f.i]; if (!lf) return; d += lf.d; bb = [Math.min(bb[0], lf.bb[0]), Math.min(bb[1], lf.bb[1]), Math.max(bb[2], lf.bb[2]), Math.max(bb[3], lf.bb[3])]; });
      if (!d) { warnings.push("지역이 지도 보기 밖에 있습니다: " + rgn.name); rgn.miss = true; return; }
      rgn.svg = '<path class="mp-rg" fill="' + COLORS[rgn.color] + '" d="' + d + '"/>';
      legendAdd("rg", rgn.key, COLORS[rgn.color]);
      if (rgn.label === false || rgn.key) { rgn.lab = null; return; }
      var name = rgn.label || rgn.name, c = px(rg.c || null), tw0 = tw(name, fs);
      if (!c) { /* 이름표 자리가 화면 밖이면 보이는 범위의 가운데 */ c = [Math.max(20, Math.min(w - 20, (bb[0] + bb[2]) / 2)), Math.max(20, Math.min(h - 20, (bb[1] + bb[3]) / 2))]; }
      rgn.lab = { name: name, c: c, big: bb[2] - bb[0] > tw0 + 16 && bb[3] - bb[1] > fs * 1.5 };
    });
    /* 3) 점 */
    var numSeq = 0;
    s.points.forEach(function (p) {
      p.px = px(p.co);
      if (!p.co) { warnings.push("지명을 찾지 못해 표시하지 않았습니다: " + (p.at || p.name) + " (지명 표에 없으면 경도·위도를 적어야 합니다)"); return; }
      if (!p.px) { warnings.push("위치가 지도 보기 밖에 있습니다: " + (p.label || p.name)); return; }
      p.r = p.kind === "num" ? 19 : p.kind === "star" ? 15 : 10;
      if (p.kind === "num") p.num = ++numSeq;
      p.box = { x: p.px[0] - p.r - 2, y: p.px[1] - p.r - 2, w: p.r * 2 + 4, h: p.r * 2 + 4 };
      env.occ.push(p.box);
      legendAdd("pt", p.key, COLORS[p.color]);
    });
    /* 4) 경로 */
    s.routes.forEach(function (r) {
      var pts = [], miss = "";
      r.via.forEach(function (v) { var co = coordOf(v, b), p = co ? F.pt(co[0], co[1]) : null; if (!co) miss = Array.isArray(v) ? "좌표" : v; else if (p) pts.push(p); });
      if (miss) { warnings.push("경로의 지명을 찾지 못해 그리지 않았습니다: " + miss); return; }
      if (pts.length < 2) { warnings.push("경로가 지도 보기 밖에 있습니다" + (r.label ? ": " + r.label : "")); return; }
      function gapAt(q) { var g0 = 4; s.points.forEach(function (p) { if (p.px && Math.abs(p.px[0] - q[0]) < 2 && Math.abs(p.px[1] - q[1]) < 2) g0 = p.r + 5; }); return g0; }
      var HEAD = 20, full = curve(pts, r.straight), body = trim(full, gapAt(pts[0]), gapAt(pts[pts.length - 1]) + (r.arrow ? HEAD - 2 : 0));
      r.poly = body; r.len = polyLen(body);
      if (r.arrow) {
        var e = body[body.length - 1], e0 = body[Math.max(0, body.length - 3)], dx = e[0] - e0[0], dy = e[1] - e0[1], l = Math.sqrt(dx * dx + dy * dy) || 1; dx /= l; dy /= l;
        r.head = "M" + r1(e[0] + dx * HEAD) + " " + r1(e[1] + dy * HEAD) + "L" + r1(e[0] - dy * 11) + " " + r1(e[1] + dx * 11) + "L" + r1(e[0] + dy * 11) + " " + r1(e[1] - dx * 11) + "Z";
      }
      var i; for (i = 0; i < body.length; i += 2) env.lines.push(body[i]);
      legendAdd("rt", r.key, COLORS[r.color]);
    });
    /* 5~7) 범례 · 지역 이름 · 이름표 · 경로 이름을 한 묶음으로 놓아 본다.
       범례를 어느 구석에 두느냐, 이름표를 어떤 순서로 놓느냐에 따라 자리가 모자랄 수 있어서
       (범례 구석 4곳 × 순서 2가지)를 차례로 해 보고, 놓지 못한 이름표가 가장 적은 배치를 쓴다. 다 놓이면 바로 멈춘다 */
    var legendSvg = "", baseOcc = env.occ.slice(), lw = 0, lh = legend.length * (fs + 12) + 16, corners = [null];
    if (s.legend && legend.length) {
      legend.forEach(function (l) { lw = Math.max(lw, tw(l.key, fs)); });
      lw += 34 + 28;
      /* 구석 순서: 점이 걸리지 않고 땅을 덜 가리는 곳부터 */
      corners = [[10, h - lh - 10], [w - lw - 10, h - lh - 10], [10, 10], [w - lw - 10, 10]].map(function (c, i) {
        var box = { x: c[0], y: c[1], w: lw, h: lh }, cost = i * 0.1, k;
        baseOcc.forEach(function (o) { if (hit(box, o, 2)) cost += 10; });
        for (k = 0; k < 9; k++) if (landAt(L, box.x + lw * (k % 3 + 0.5) / 3, box.y + lh * (Math.floor(k / 3) + 0.5) / 3)) cost += 0.6;
        return { box: box, cost: cost };
      }).sort(function (x, y) { return x.cost - y.cost; });
    }
    function legendDraw(box) {
      return '<g class="mp-legend"><rect class="mp-legend-bg" x="' + r1(box.x) + '" y="' + r1(box.y) + '" width="' + r1(lw) + '" height="' + r1(lh) + '" rx="10"/>' + legend.map(function (l, i) {
        var y = box.y + 8 + i * (fs + 12) + (fs + 12) / 2, x = box.x + 14;
        var sw = l.type === "rg" ? '<rect x="' + r1(x) + '" y="' + r1(y - 10) + '" width="22" height="20" rx="4" fill="' + l.color + '" fill-opacity=".7"/>' :
          l.type === "pt" ? '<circle cx="' + r1(x + 11) + '" cy="' + r1(y) + '" r="8" fill="' + l.color + '"/>' : '<path d="M' + r1(x) + " " + r1(y) + "h22" + '" stroke="' + l.color + '" stroke-width="5" stroke-linecap="round"/>';
        return sw + '<text class="mp-legend-t" x="' + r1(x + 34) + '" y="' + r1(y) + '" font-size="' + fs + '">' + esc(l.key) + "</text>";
      }).join("") + "</g>";
    }
    /* 한 번 놓아 보기 → 놓지 못한 것의 알림 목록 */
    function arrange(corner, crowdedFirst) {
      var fails = [], floats = [];
      env.occ = baseOcc.slice();
      legendSvg = corner ? legendDraw(corner.box) : "";
      if (corner) env.occ.push(corner.box);
      /* 넓은 지역의 이름: 지역 한가운데(자리 고정). 좁은 지역은 점처럼 둘레에서 자리를 찾는다 */
      s.regions.forEach(function (rgn) {
        rgn.labSvg = ""; rgn.tagSvg = "";
        if (rgn.miss || !rgn.lab) return;
        var lb = rgn.lab, tw0 = tw(lb.name, fs), box = { x: lb.c[0] - tw0 / 2 - 4, y: lb.c[1] - fs * 0.65, w: tw0 + 8, h: fs * 1.3 };
        if (lb.big && box.x > 4 && box.y > 4 && box.x + box.w < w - 4 && box.y + box.h < h - 4 && !env.occ.some(function (o) { return hit(box, o, 2); })) {
          env.occ.push(box);
          rgn.labSvg = '<text class="mp-rg-t" x="' + r1(lb.c[0]) + '" y="' + r1(lb.c[1]) + '" font-size="' + fs + '">' + esc(lb.name) + "</text>";
        } else floats.push({ el: rgn, text: lb.name, ax: lb.c[0], ay: lb.c[1], r: 4, dot: true });
      });
      s.points.forEach(function (p) { p.tagSvg = ""; if (p.px && p.label !== false && (p.label || p.name)) floats.push({ el: p, text: p.label || p.name, ax: p.px[0], ay: p.px[1], r: p.r, self: p.box }); });
      /* 붐비는 곳(둘레 130px 안에 다른 점이 많은 곳)의 이름표부터 놓으면 자리를 빼앗기지 않는다 */
      if (crowdedFirst) {
        floats.forEach(function (f0, i) { f0.i = i; f0.near = floats.filter(function (g0) { return g0 !== f0 && Math.abs(g0.ax - f0.ax) < 130 && Math.abs(g0.ay - f0.ay) < 130; }).length; });
        floats.sort(function (x, y) { return y.near - x.near || x.i - y.i; });
      }
      floats.forEach(function (f0) {
        var bw = tw(f0.text, fs) + 20, bh = Math.round(fs * 1.42), pos = placeLabel(env, f0.ax, f0.ay, f0.r, bw, bh, f0.self);
        if (!pos) { fails.push("이름표를 겹치지 않게 놓을 자리가 없습니다: " + f0.text + " (위치 수를 줄이거나 지도를 키워야 합니다)"); pos = { x: Math.max(5, Math.min(w - bw - 5, f0.ax + f0.r + 7)), y: Math.max(5, Math.min(h - bh - 5, f0.ay - bh / 2)), w: bw, h: bh, lead: false }; }
        env.occ.push(pos);
        var cxp = Math.max(pos.x, Math.min(pos.x + pos.w, f0.ax)), cyp = Math.max(pos.y, Math.min(pos.y + pos.h, f0.ay));
        f0.el.tagSvg = (pos.lead ? '<path class="mp-lead" d="M' + r1(f0.ax) + " " + r1(f0.ay) + "L" + r1(cxp) + " " + r1(cyp) + '"/>' : "") + (f0.dot ? '<circle class="mp-anchor" cx="' + r1(f0.ax) + '" cy="' + r1(f0.ay) + '" r="4"/>' : "") + labelSvg(pos, f0.text, fs);
      });
      /* 경로 이름: 먼저 길 바로 곁(길을 가리지 않는 쪽), 안 되면 길 가운데에서 이음선을 달아 둘레의 빈자리 */
      s.routes.forEach(function (r) {
        r.tagSvg = "";
        if (!r.poly || !r.label) return;
        var bw = tw(r.label, fs) + 20, bh = Math.round(fs * 1.42), found = null, lead = "";
        [0.5, 0.36, 0.64, 0.25, 0.75].some(function (fr) {
          var m = at(r.poly, fr);
          return [1, -1].some(function (sd) {
            var cx = m.x - m.dy * sd * (bw / 2 + 12), cy = m.y + m.dx * sd * (bh / 2 + 12), box = { x: cx - bw / 2, y: cy - bh / 2, w: bw, h: bh };
            if (box.x < 5 || box.y < 5 || box.x + bw > w - 5 || box.y + bh > h - 5 || env.occ.some(function (o) { return hit(box, o, 3); })) return false;
            if (env.lines.some(function (q) { return q[0] > box.x + 2 && q[0] < box.x + bw - 2 && q[1] > box.y + 2 && q[1] < box.y + bh - 2; })) return false;
            found = box; return true;
          });
        });
        if (!found) {
          var mid = at(r.poly, 0.5), pos = placeLabel(env, mid.x, mid.y, 6, bw, bh, null);
          if (pos) { found = pos; lead = '<path class="mp-lead" d="M' + r1(mid.x) + " " + r1(mid.y) + "L" + r1(Math.max(pos.x, Math.min(pos.x + pos.w, mid.x))) + " " + r1(Math.max(pos.y, Math.min(pos.y + pos.h, mid.y))) + '"/>'; }
        }
        if (!found) { fails.push("경로 이름을 놓을 자리가 없어 적지 않았습니다: " + r.label); return; }
        env.occ.push(found); r.tagSvg = lead + labelSvg(found, r.label, fs, " mp-tag-rt");
      });
      return fails;
    }
    var tries = [], bestTry = null, ti;
    corners.forEach(function (c) { tries.push([c, true], [c, false]); });
    for (ti = 0; ti < tries.length; ti++) {
      var failed = arrange(tries[ti][0], tries[ti][1]);
      if (!bestTry || failed.length < bestTry.fails.length) bestTry = { i: ti, fails: failed };
      if (!failed.length) break;
    }
    if (bestTry.i !== Math.min(ti, tries.length - 1)) bestTry.fails = arrange(tries[bestTry.i][0], tries[bestTry.i][1]);
    bestTry.fails.forEach(function (m) { warnings.push(m); });
    /* 8) 위선(38도선 등)·강 이름·둘레 나라·바다 이름: 자리가 비어 있을 때만 */
    var lineSvg = "", softSvg = "";
    function soft(text, x, y, cls) {
      var tw0 = tw(text, fs) + 8, box = { x: x - tw0 / 2, y: y - fs * 0.65, w: tw0, h: fs * 1.3 };
      if (box.x < 6 || box.y < 6 || box.x + box.w > w - 6 || box.y + box.h > h - 6 || env.occ.some(function (o) { return hit(box, o, 4); })) return false;
      env.occ.push(box);
      softSvg += '<text class="' + cls + '" x="' + r1(x) + '" y="' + r1(y) + '" font-size="' + fs + '">' + esc(text) + "</text>";
      return true;
    }
    s.lines.forEach(function (ln) {
      var co = [], i, lon0 = F.ee ? F.center - 179 : F.center - 80, span = F.ee ? 358 : 160, segs, placed = false;
      for (i = 0; i <= 80; i++) co.push([lon0 + span * i / 80, ln.lat]);
      segs = M._.projLine(F, co).filter(function (pp) { var bb = bbox(pp); return bb[2] > 0 && bb[0] < w && bb[3] > 0 && bb[1] < h; });
      segs.forEach(function (pp) { lineSvg += '<path class="mp-par" d="' + pathOf(pp, false) + '"/>'; });
      if (!ln.label || !segs.length) return;
      [0.86, 0.14, 0.7, 0.3, 0.5].some(function (fr) {
        var x = w * fr, bestP = null;
        segs.forEach(function (pp) { pp.forEach(function (q) { if (!bestP || Math.abs(q[0] - x) < Math.abs(bestP[0] - x)) bestP = q; }); });
        placed = !!bestP && soft(ln.label, Math.max(60, Math.min(w - 60, bestP[0])), bestP[1] - fs * 0.85, "mp-par-t");
        return placed;
      });
      if (!placed) warnings.push("선 이름을 놓을 자리가 없어 적지 않았습니다: " + ln.label);
    });
    s.rivers.forEach(function (nm) {
      var list = L.riverPx[nm], longest = null;
      if (!list) { warnings.push("강 이름을 찾지 못했습니다: " + nm + " (한반도 지도의 한강·낙동강·압록강·두만강만 됩니다)"); return; }
      list.forEach(function (pp) { if (!longest || pp.length > longest.length) longest = pp; });
      if (![0.5, 0.35, 0.65, 0.2, 0.8].some(function (fr) { var m = at(longest, fr); return soft(nm, m.x + 6, m.y - fs * 0.8, "mp-river-t") || soft(nm, m.x + 6, m.y + fs * 0.9, "mp-river-t"); })) warnings.push("강 이름을 놓을 자리가 없어 적지 않았습니다: " + nm);
    });
    if (s.names) {
      var ctxDone = {};
      (NAMES().CONTEXT[b.id] || []).forEach(function (c) {
        if (ctxDone[c[0]]) return;
        var p = px([c[1], c[2]]); if (p && soft(c[0], p[0], p[1], "mp-ctx-t")) ctxDone[c[0]] = 1;
      });
      if (b.id === "world" && !F.ee) {
        var painted = {}; s.regions.forEach(function (rgn) { var rg = M.findRegion(b, rgn.name); if (rg) rg.feats.forEach(function (f) { painted[f.i] = 1; }); });
        b.feats.map(function (f) { var lf = L.feat[f.i]; return lf && f.c && !painted[f.i] ? { f: f, a: (lf.bb[2] - lf.bb[0]) * (lf.bb[3] - lf.bb[1]), bb: lf.bb } : null; })
          .filter(Boolean).sort(function (x, y) { return y.a - x.a; }).slice(0, 14).forEach(function (o) {
            /* 남북한 이름은 저절로 적지 않는다: 1948년 이전을 다루는 지도에 오늘날 이름이 찍히면 틀린 지도가 된다 */
            if (o.f.id === "KOR" || o.f.id === "PRK") return;
            if (o.bb[2] - o.bb[0] < tw(o.f.name, fs) * 1.25 || o.bb[3] - o.bb[1] < fs * 2.2) return;
            var p = px(o.f.c), lf = L.feat[o.f.i];
            if (!p) { /* 이름 자리가 화면 밖인 큰 나라: 화면에 보이는 부분의 가운데가 그 나라 땅이면 거기에 */
              p = [(Math.max(0, o.bb[0]) + Math.min(w, o.bb[2])) / 2, (Math.max(0, o.bb[1]) + Math.min(h, o.bb[3])) / 2];
              var inside = false; lf.rings.forEach(function (r) { if (inPx(p, r.px)) inside = !inside; });
              if (!inside) return;
            }
            soft(o.f.name, p[0], p[1], "mp-ctx-t");
          });
      }
    }
    /* 독도처럼 너무 작아 땅 모양이 보이지 않는 섬: 작은 점으로 찍었으니 이름을 적는다 */
    (L.islets || []).forEach(function (it) { if (!soft(it.name, it.x + tw(it.name, fs) / 2 + 12, it.y, "mp-ctx-t")) soft(it.name, it.x, it.y + fs * 0.95, "mp-ctx-t"); });
    if (s.seas) {
      var seaDone = {};
      (NAMES().SEAS[b.id] || []).forEach(function (c) {
        if ((seaDone[c[0]] && !F.ee) || (F.ee && c[0] === "동해")) return; /* 세계 전도에서는 동해가 너무 좁아 이름이 땅을 가린다 */
        var p = px([c[1], c[2]]); if (p && !landAt(L, p[0], p[1]) && soft(c[0], p[0], p[1], "mp-sea-t")) seaDone[c[0]] = 1;
      });
    }

    /* 9) 조립 */
    var out = '<svg class="tp-map" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ' + w + " " + h + '" width="' + w + '" height="' + h + '" data-base="' + b.id + '" data-steps="' + steps + '"' + (warnings.length ? ' data-warn="' + esc(warnings.join(" / ")) + '"' : "") + ' role="img" aria-label="' + esc(s.alt || "지도") + '">' +
      '<rect class="mp-sea" width="' + w + '" height="' + h + '"/>' +
      (L.ctx ? '<path class="mp-ctx" fill-rule="evenodd" d="' + L.ctx + '"/>' : "") + '<path class="mp-land" fill-rule="evenodd" d="' + L.land + '"/>';
    s.regions.forEach(function (rgn) { if (rgn.svg) out += elOpen("mp-region", rgn.step, mode, sb) + rgn.svg + "</g>"; });
    out += (L.river ? '<path class="mp-river" d="' + L.river + '"/>' : "") + (L.prov ? '<path class="mp-prov" d="' + L.prov + '"/>' : "") + (L.border ? '<path class="mp-border" d="' + L.border + '"/>' : "") +
      (L.mdl ? '<path class="mp-mdl" d="' + L.mdl + '"/>' : "") + '<path class="mp-coast" d="' + L.coast + '"/>' +
      (L.islets || []).map(function (it) { return '<circle class="mp-islet" cx="' + r1(it.x) + '" cy="' + r1(it.y) + '" r="3"/>'; }).join("") + lineSvg + '<g class="mp-soft">' + softSvg + "</g>";
    s.regions.forEach(function (rgn) { if (rgn.labSvg || rgn.tagSvg) out += elOpen("mp-rlab", rgn.step, mode, sb) + (rgn.labSvg || "") + (rgn.tagSvg || "") + "</g>"; });
    s.routes.forEach(function (r) {
      if (!r.poly) return;
      var d = pathOf(r.poly, false), col = COLORS[r.color];
      out += elOpen("mp-route" + (r.dash ? " mp-dash" : ""), r.step, mode, sb) + '<path class="mp-rt-halo" d="' + d + '"/>' +
        '<path class="mp-rt"' + (r.dash ? ' stroke-dasharray="13 11"' : ' pathLength="1"') + ' stroke="' + col + '" d="' + d + '"/>' +
        (r.head ? '<path class="mp-rt-head" fill="' + col + '" d="' + r.head + '"/>' : "") + (r.tagSvg || "") + "</g>";
    });
    s.points.forEach(function (p) {
      if (!p.px) return;
      var x = r1(p.px[0]), y = r1(p.px[1]), col = COLORS[p.color], mk;
      if (p.kind === "num") mk = '<circle class="mp-mk" cx="' + x + '" cy="' + y + '" r="' + p.r + '" fill="' + col + '"/><text class="mp-num" x="' + x + '" y="' + y + '" font-size="' + fs + '">' + p.num + "</text>";
      else if (p.kind === "star") mk = '<path class="mp-mk" fill="' + col + '" d="' + star(p.px[0], p.px[1], p.r) + '"/>';
      else mk = '<circle class="mp-mk" cx="' + x + '" cy="' + y + '" r="' + p.r + '" fill="' + col + '"/>';
      out += elOpen("mp-pt", p.step, mode, sb) + '<circle class="mp-pulse" cx="' + x + '" cy="' + y + '" r="' + (p.r + 4) + '" fill="' + col + '"/><g class="mp-mkg">' + mk + "</g>" + (p.tagSvg || "") + "</g>";
    });
    out += legendSvg + "</svg>";

    /* 지도 옆 목록: 설명(text)을 적은 요소만, 나타나는 순서대로 */
    var list = [];
    [].concat(s.regions, s.points, s.routes).forEach(function (e) {
      var shown = e.svg || e.px || e.poly;
      if (e.text && shown) list.push({ step: e.step, text: e.text, color: COLORS[e.color], num: e.num || 0, type: e.svg ? "rg" : e.px ? "pt" : "rt", path: (e.svg ? "regions." : e.px ? "points." : "routes.") + e.i });
    });
    list.sort(function (a, c) { return a.step - c.step; });
    return { svg: out, w: w, h: h, steps: steps, list: list, warnings: warnings, base: b.id, view: view.name || "" };
  }

  M.render = render;
  M.normalize = normalize;
  M.colors = function () { return Object.keys(COLORS); };
  /* 지도 설정만 보고 문제(없는 지명·겹치는 이름표)를 알려 준다 — 서버가 AI 결과를 받을 때, 검사기가 덱을 볼 때 쓴다 */
  M.check = function (spec, opts) { return render(spec, opts).warnings; };
})(typeof window !== "undefined" ? window : globalThis);

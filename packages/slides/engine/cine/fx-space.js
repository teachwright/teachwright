/* 시네마틱 장면 효과 · 공간·관계 묶음 9가지
   draw travel ripple network gather scatter pull burst split
   - build(p, h): 끝난 모습 HTML. 층 안쪽만 돌려준다(층 div는 엔진이 감싼다).
   - 움직임은 fx-space.css 의 `.c-run` 아래 CSS만으로 한다. travel 의 움직이는 점만 enter 에서 옮긴다.
   - 좌표는 1300×560 짜리 도화지(SVG viewBox)에 맞추고, 이름표는 같은 도화지 위 % 위치의 HTML로 얹는다.
   - 글은 모두 h.esc 를 거친다. */
(function (g) {
  "use strict";
  var FX = g.CineFX || (g.CineFX = {});

  var VW = 1300, VH = 560, CX = 650, CY = 280;
  var K = 13;              /* 도화지 너비 1cqw = 13칸 */
  var TRV_D = 0.5, TRV_T = 2.4;   /* travel: 점이 출발하는 때 · 걸리는 시간(초) */

  /* ---------- 작은 도구 ---------- */
  function n2(v) { v = +v; return isFinite(v) ? Math.round(v * 100) / 100 : 0; }
  function clamp(v, a, b) { v = +v; return isFinite(v) ? Math.max(a, Math.min(b, v)) : a; }
  function sec(v) { return n2(v) + "s"; }
  function px(x) { return n2(x / VW * 100) + "%"; }
  function py(y) { return n2(y / VH * 100) + "%"; }
  function text(v) { return v == null ? "" : String(v); }
  function list(a, max) { return (Array.isArray(a) ? a : []).slice(0, max).map(text); }

  /* 글 너비 어림: 한글·한자는 1칸, 그 밖은 0.6칸 */
  function tw(t, f) {
    var w = 0, i, c;
    for (i = 0; i < t.length; i++) { c = t.charCodeAt(i); w += c > 0x2e7f ? 1 : (c === 32 ? 0.3 : 0.6); }
    return w * f;
  }
  /* 이름표 상자 크기 어림(칸). f = 글자 크기, mw = 최대 너비. 화살촉 자리 계산에만 쓴다 */
  function box(t, f, mw) {
    var ex = f * 1.4 + 6, tx = tw(t, f), av = Math.max(f, mw - ex), ln = Math.max(1, Math.ceil(tx / av));
    return { w: ln > 1 ? mw : Math.min(mw, tx + ex), h: ln * f * 1.2 + f * 0.6 + 6 };
  }
  /* 가운데에서 방향(ux,uy)으로 나가며 반폭 hw · 반높이 hh 상자를 벗어나는 거리 */
  function exitT(hw, hh, ux, uy) {
    var a = Math.abs(ux) < 1e-6 ? 1e9 : hw / Math.abs(ux), b = Math.abs(uy) < 1e-6 ? 1e9 : hh / Math.abs(uy);
    return Math.min(a, b);
  }
  /* 타원 둘레에 n개를 위(-90도)부터 고르게 */
  function ringPts(n, rx, ry) {
    var out = [], i, a;
    for (i = 0; i < n; i++) { a = (-90 + i * 360 / n) * Math.PI / 180; out.push([CX + rx * Math.cos(a), CY + ry * Math.sin(a)]); }
    return out;
  }
  /* 두 점을 잇되 양쪽을 r1, r2 만큼 비운다 → [시작x, 시작y, 끝x, 끝y] */
  function trim(a, b, r1, r2) {
    var dx = b[0] - a[0], dy = b[1] - a[1], L = Math.hypot(dx, dy) || 1, ux = dx / L, uy = dy / L;
    return [a[0] + ux * r1, a[1] + uy * r1, b[0] - ux * r2, b[1] - uy * r2];
  }
  /* 왼→오로 살짝 지그재그 놓이는 마디 자리 */
  function zig(n) {
    var x0 = n < 3 ? 26 : 11, x1 = n < 3 ? 74 : 89, a = [], i, x, y;
    for (i = 0; i < n; i++) {
      x = (n > 1 ? x0 + (x1 - x0) * i / (n - 1) : 50) / 100 * VW;
      y = (n === 2 ? (i ? 62 : 40) : (i % 2 ? 64 : 38)) / 100 * VH;
      a.push([x, y]);
    }
    return a;
  }
  /* 씨앗이 같으면 늘 같은 수열(찍을 때마다 같은 모습) */
  function hash(str) { var x = 2166136261, i; for (i = 0; i < str.length; i++) { x ^= str.charCodeAt(i); x = Math.imul(x, 16777619); } return x >>> 0; }
  function rng(seed) {
    var s = seed >>> 0;
    return function () {
      var t; s = (s + 0x6D2B79F5) >>> 0; t = s;
      t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  /* ---------- 조각 만들기 ---------- */
  function stage(inner) { return '<div class="c-sp-stage"><div class="c-sp-box">' + inner + "</div></div>"; }
  function svg(inner) { return '<svg class="c-sp-svg" viewBox="0 0 1300 560" preserveAspectRatio="xMidYMid meet" aria-hidden="true">' + inner + "</svg>"; }
  function pt(x, y) { return n2(x) + " " + n2(y); }

  /* 이름표. o = { cls, fs(글자 크기 cqw), mw(최대 너비 cqw), d(늦춤 초), st(덧붙일 style) } */
  function pill(h, t, x, y, o) {
    return '<div class="c-sp-pill' + (o.cls ? " " + o.cls : "") + '" style="left:' + px(x) + ";top:" + py(y) + ";--fs:" + o.fs + ";--mw:" + o.mw +
      ";--d:" + sec(o.d || 0) + (o.st || "") + '">' + h.esc(t) + "</div>";
  }
  function headEl(tx, ty, ux, uy, cls, d) {
    var bx = tx - ux * 24, by = ty - uy * 24, qx = -uy * 11, qy = ux * 11;
    return '<polygon class="c-sp-head ' + cls + '" points="' + pt(tx, ty).replace(" ", ",") + " " + pt(bx + qx, by + qy).replace(" ", ",") + " " +
      pt(bx - qx, by - qy).replace(" ", ",") + '" style="--d:' + sec(d) + '"/>';
  }
  /* 선 하나(머리 없음) */
  function plain(x1, y1, x2, y2, cls, d, t) {
    return '<path class="c-sp-line ' + cls + '" pathLength="1" d="M' + pt(x1, y1) + "L" + pt(x2, y2) + '" style="--d:' + sec(d) + ";--t:" + sec(t) + '"/>';
  }
  /* 화살표: (x1,y1)에서 화살촉 끝 (tx,ty)까지. 너무 짧으면 그리지 않는다 */
  function arrow(x1, y1, tx, ty, cls, d, t, hd) {
    var dx = tx - x1, dy = ty - y1, L = Math.hypot(dx, dy), ux, uy;
    if (!(L > 30)) return "";
    ux = dx / L; uy = dy / L;
    return plain(x1, y1, tx - ux * 14, ty - uy * 14, cls, d, t) + headEl(tx, ty, ux, uy, cls, hd);
  }
  /* 마디(점 + 둘레 빛) */
  function nodeSvg(x, y, r, o) {
    var d = sec(o.d || 0);
    return '<circle class="c-sp-halo' + (o.end ? " c-sp-hend" : "") + '" cx="' + n2(x) + '" cy="' + n2(y) + '" r="' + (r + 11) + '" style="--d:' + d + '"/>' +
      '<circle class="c-sp-dot' + (o.end ? " c-sp-end" : "") + (o.on ? " c-sp-on" : "") + '" cx="' + n2(x) + '" cy="' + n2(y) + '" r="' + r + '" style="--d:' + d + '"/>';
  }

  /* ---------- 1. draw : 마디가 놓이고 화살표가 차례로 그려진다 ---------- */
  FX.draw = {
    build: function (p, h) {
      var nodes = list(p.nodes, 5), n = nodes.length, P = zig(n), s = "", lab = "";
      var mw = n2(Math.min(24, 80 / Math.max(1, n - 1) - 1.5)), fs = n >= 5 ? 2.3 : 2.6, i, d, nd, t;
      for (i = 0; i < n - 1; i++) {
        t = trim(P[i], P[i + 1], 26, 30); d = 0.35 + i * 0.5;
        s += arrow(t[0], t[1], t[2], t[3], "", d, 0.45, d + 0.35);
      }
      for (i = 0; i < n; i++) {
        nd = i === 0 ? 0.1 : 0.75 + (i - 1) * 0.5;
        s += nodeSvg(P[i][0], P[i][1], i === n - 1 && n > 1 ? 18 : 14, { d: nd, end: i === n - 1 && n > 1 });
        lab += pill(h, nodes[i], P[i][0], P[i][1] + (i % 2 ? 34 : -34), { cls: i % 2 ? "c-sp-dn" : "c-sp-up", fs: fs, mw: mw, d: nd + 0.1 });
      }
      return stage(svg(s) + lab);
    }
  };

  /* ---------- 2. travel : 같은 길 위를 점이 따라가며 지나간 마디가 켜진다 ---------- */
  FX.travel = {
    build: function (p, h) {
      var nodes = list(p.nodes, 5), n = nodes.length, P = zig(n), s = "", lab = "", len = [], cum = [0], tot = 0, i, t, d, du, nd, pts = [];
      var mw = n2(Math.min(24, 80 / Math.max(1, n - 1) - 1.5)), fs = n >= 5 ? 2.3 : 2.6, last = n - 1;
      for (i = 0; i < n - 1; i++) { len.push(Math.hypot(P[i + 1][0] - P[i][0], P[i + 1][1] - P[i][1])); tot += len[i]; cum.push(tot); }
      tot = tot || 1;
      for (i = 0; i < n - 1; i++) {   /* 길(옅게) 위에 지나간 만큼 진하게 */
        t = trim(P[i], P[i + 1], 26, 30); d = TRV_D + TRV_T * cum[i] / tot; du = TRV_T * len[i] / tot;
        s += arrow(t[0], t[1], t[2], t[3], "c-sp-track", 0, 0, 0);
        s += arrow(t[0], t[1], t[2], t[3], "c-sp-lit", d, du, d + du - 0.1);
      }
      for (i = 0; i < n; i++) {
        nd = i === 0 ? 0.2 : TRV_D + TRV_T * cum[i] / tot - 0.05;
        s += nodeSvg(P[i][0], P[i][1], i === last && n > 1 ? 18 : 14, { d: nd, end: i === last && n > 1, on: true });
        lab += pill(h, nodes[i], P[i][0], P[i][1] + (i % 2 ? 34 : -34), { cls: (i % 2 ? "c-sp-dn" : "c-sp-up") + " c-sp-labon", fs: fs, mw: mw, d: nd });
        pts.push(n2(P[i][0]) + "," + n2(P[i][1]));
      }
      if (n > 1) {
        s += '<circle class="c-sp-pulse" cx="' + n2(P[last][0]) + '" cy="' + n2(P[last][1]) + '" r="20" style="--d:' + sec(TRV_D + TRV_T) + '"/>';
        s += '<circle class="c-sp-tdot" r="12" cx="0" cy="0" data-pts="' + pts.join(" ") + '"/>';
      }
      return stage(svg(s) + lab);
    },
    enter: function (el, api) {
      var dot = el.querySelector(".c-sp-tdot"), raw, pts, segs = [], tot = 0, t0 = 0, i;
      if (!dot) return;
      raw = String(dot.getAttribute("data-pts") || "").split(" ");
      pts = raw.map(function (q) { var a = q.split(","); return [+a[0] || 0, +a[1] || 0]; });
      for (i = 0; i < pts.length - 1; i++) { segs.push(Math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1])); tot += segs[i]; }
      if (!pts.length || !(tot > 0)) return;
      function place(f) {
        var at = f * tot, k = 0, q;
        while (k < segs.length - 1 && at > segs[k]) { at -= segs[k]; k++; }
        q = segs[k] > 0 ? Math.min(1, at / segs[k]) : 0;
        dot.setAttribute("transform", "translate(" + n2(pts[k][0] + (pts[k + 1][0] - pts[k][0]) * q) + " " + n2(pts[k][1] + (pts[k + 1][1] - pts[k][1]) * q) + ")");
      }
      place(0);
      dot.style.opacity = "1";
      api.frame(function (now) {
        var f;
        if (!t0) t0 = now;
        f = Math.min(1, Math.max(0, (now - t0 - TRV_D * 1000) / (TRV_T * 1000)));
        place(f);
        if (f >= 1) { dot.style.opacity = "0"; return false; }
        return true;
      });
    },
    leave: function (el) {
      var dot = el.querySelector(".c-sp-tdot");
      if (!dot) return;
      dot.removeAttribute("transform");
      dot.style.opacity = "";
    }
  };

  /* ---------- 3. ripple : 한 점에서 원이 차례로 퍼진다(바닥 한 점에서 맞닿은 겹원) ---------- */
  FX.ripple = {
    build: function (p, h) {
      var steps = list(p.steps, 3), n = steps.length, R = n >= 3 ? [118, 190, 265] : (n === 2 ? [150, 265] : [265]), s = "", lab = "", i, top, prev, y, mw, d;
      for (i = n - 1; i >= 0; i--) {
        s += '<circle class="c-sp-ring c-sp-r' + i + '" cx="' + CX + '" cy="' + n2(545 - R[i]) + '" r="' + R[i] + '" style="--d:' + sec(0.1 + i * 0.6) + '"/>';
      }
      for (i = 0; i < n; i++) {
        top = 545 - 2 * R[i];
        prev = i === 0 ? 545 : 545 - 2 * R[i - 1];
        y = i === 0 ? 545 - R[0] : (top + prev) / 2;
        mw = i === 0 && n > 1 ? n2(R[0] * 1.5 / K) : 38;
        d = 0.1 + i * 0.6 + 0.45;
        lab += '<div class="c-sp-txt" style="left:' + px(CX) + ";top:" + py(y) + ";--fs:" + (i === 0 && n > 1 ? 2.3 : 2.9) + ";--mw:" + mw + ";--d:" + sec(d) + '">' + h.esc(steps[i]) + "</div>";
      }
      return stage(svg(s) + lab);
    }
  };

  /* ---------- 4. network : 가운데와 둘레가 선으로, 둘레끼리는 옅게 ---------- */
  FX.network = {
    build: function (p, h) {
      var items = list(p.items, 6), n = items.length, P = ringPts(n, 470, 180), s = "", pills = "", i, j, d;
      for (i = 0; i < n; i++) s += plain(CX, CY, P[i][0], P[i][1], "", 0.45 + i * 0.15, 0.45);
      if (n >= 3) for (i = 0; i < n; i++) { j = (i + 1) % n; s += plain(P[i][0], P[i][1], P[j][0], P[j][1], "c-sp-faint", 0.45 + n * 0.15 + 0.3 + i * 0.1, 0.5); }
      pills += pill(h, p.center, CX, CY, { cls: "c-sp-core", fs: 3.5, mw: 20, d: 0.1 });
      for (i = 0; i < n; i++) {
        d = 0.45 + i * 0.15 + 0.3;
        pills += pill(h, items[i], P[i][0], P[i][1], { fs: 2.3, mw: 18, d: d });
      }
      return stage(svg(s) + pills);
    }
  };

  /* ---------- 5·6. gather / scatter : 같은 조각 n개의 흩어진 자리와 모인 자리 ---------- */
  function spreadLayout(p, mode) {
    var item = text(p.item), nn = +p.n, n = isFinite(nn) ? clamp(Math.round(nn), 4, 16) : 10;
    var f = 2.4 * K, w1 = tw(item, f) + f * 1.4 + 6, h1 = f * 1.8 + 6;
    var AX = 70, AW = 1160, AY = 28, AH = 415, best = null, s, k, c, rows, sc, i, r, cnt;
    for (s = 20; s >= 10 && !best; s--) {            /* 크기를 줄여 가며 모아 놓을 격자 찾기 */
      k = s / 20;
      for (c = 1; c <= n; c++) {
        rows = Math.ceil(n / c);
        if (c * (w1 + 14) * k <= AW && rows * (h1 + 14) * k <= AH) {
          sc = Math.abs(c * (w1 + 14) / (rows * (h1 + 14)) - 2.4);
          if (!best || sc < best.sc) best = { k: k, cols: c, rows: rows, sc: sc };
        }
      }
    }
    if (!best) { c = Math.ceil(Math.sqrt(n * 2.4)); best = { k: 0.5, cols: c, rows: Math.ceil(n / c) }; }
    var gc = Math.max(1, Math.ceil(Math.sqrt(n * AW / AH))), gr = Math.ceil(n / gc), cwid = AW / gc, chei = AH / gr;
    k = best.k;
    if (mode === "scatter") k = Math.max(0.5, Math.min(k, Math.floor(Math.min(1, 0.92 * cwid / w1, 0.92 * chei / h1) * 20) / 20));
    var cw = (w1 + 14) * k, ch = (h1 + 14) * k, y0 = AY + (AH - best.rows * ch) / 2 + ch / 2, grid = [];
    for (r = 0; r < best.rows; r++) {
      cnt = Math.min(best.cols, n - r * best.cols);
      for (c = 0; c < cnt; c++) grid.push({ x: CX + (c - (cnt - 1) / 2) * cw, y: y0 + r * ch, rot: 0 });
    }
    var rnd = rng(hash(item + "|" + n + "|" + text(p.label))), cells = [], j, tmp, scat = [], cc, rr, jx, jy;
    for (i = 0; i < gc * gr; i++) cells.push(i);
    for (i = cells.length - 1; i > 0; i--) { j = Math.floor(rnd() * (i + 1)); tmp = cells[i]; cells[i] = cells[j]; cells[j] = tmp; }
    jx = Math.max(0, cwid - w1 * k) * 0.8; jy = Math.max(0, chei - h1 * k) * 0.8;
    for (i = 0; i < n; i++) {
      cc = cells[i] % gc; rr = Math.floor(cells[i] / gc);
      scat.push({ x: AX + (cc + 0.5) * cwid + (rnd() - 0.5) * jx, y: AY + (rr + 0.5) * chei + (rnd() - 0.5) * jy, rot: (rnd() - 0.5) * 26 });
    }
    return { item: item, n: n, k: k, grid: grid, scat: scat, blockW: best.cols * cw, blockH: best.rows * ch, top: y0 - ch / 2 };
  }
  function spreadBuild(p, h, mode) {
    var L = spreadLayout(p, mode), gather = mode === "gather", s = "", html = "", i, fin, ini, label = text(p.label), step = gather ? 0.06 : 0.045, endAt;
    for (i = 0; i < L.n; i++) {
      fin = gather ? L.grid[i] : L.scat[i]; ini = gather ? L.scat[i] : L.grid[i];
      html += pill(h, L.item, fin.x, fin.y, { cls: "c-sp-pc", fs: n2(2.4 * L.k), mw: 60, d: 0.1 + i * step,
        st: ";--sx:" + n2((ini.x - fin.x) / K) + ";--sy:" + n2((ini.y - fin.y) / K) + ";--ir:" + n2(ini.rot) + "deg;--fr:" + n2(fin.rot) + "deg" });
    }
    endAt = 0.1 + L.n * step + (gather ? 0.9 : 0.5);
    if (gather) s += '<rect class="c-sp-brk" x="' + n2(CX - L.blockW / 2 - 18) + '" y="' + n2(L.top - 14) + '" width="' + n2(L.blockW + 36) + '" height="' + n2(L.blockH + 28) + '" rx="24" style="--d:' + sec(endAt) + '"/>';
    if (label) html += '<div class="c-sp-cap" style="left:' + px(CX) + ";top:" + py(505) + ";--fs:3.6;--d:" + sec(endAt + (gather ? 0.2 : 0)) + '">' + h.esc(label) + "</div>";
    return stage(svg(s) + html);
  }
  FX.gather = { build: function (p, h) { return spreadBuild(p, h, "gather"); } };
  FX.scatter = { build: function (p, h) { return spreadBuild(p, h, "scatter"); } };

  /* ---------- 7. pull : 둘레 항목이 화살표와 함께 가운데로 빨려 든다 ---------- */
  FX.pull = {
    build: function (p, h) {
      var items = list(p.items, 8), n = items.length, O = ringPts(n, 470, 205), rxI = n >= 7 ? 335 : 300, ryI = n >= 7 ? 135 : 125, I = ringPts(n, rxI, ryI);
      var FO = 2.3, FI = 1.85, MI = 13.7, DUR = 1.1, D0 = 0.3, ST = 0.1, s = "", pills = "", i, o, q, dx, dy, L, ux, uy, b, te, d;
      for (i = 0; i < n; i++) {
        o = O[i]; q = I[i]; dx = q[0] - o[0]; dy = q[1] - o[1]; L = Math.hypot(dx, dy) || 1; ux = dx / L; uy = dy / L;
        b = box(items[i], FI * K, MI * K); te = exitT(b.w / 2 + 10, b.h / 2 + 10, ux, uy); d = D0 + i * ST;
        s += '<circle class="c-sp-origin" cx="' + n2(o[0]) + '" cy="' + n2(o[1]) + '" r="7"/>';
        s += arrow(o[0], o[1], q[0] - ux * te, q[1] - uy * te, "c-sp-trail", d, DUR, d + DUR - 0.15);
        pills += pill(h, items[i], q[0], q[1], { cls: "c-sp-fly", fs: FI, mw: MI, d: d,
          st: ";--t:" + sec(DUR) + ";--sx:" + n2((o[0] - q[0]) / K) + ";--sy:" + n2((o[1] - q[1]) / K) + ";--ss:" + n2(FO / FI) + ";--o0:1" });
      }
      pills += pill(h, p.center, CX, CY, { cls: "c-sp-core c-sp-beat", fs: 3.2, mw: 20, d: 0, st: ";--d2:" + sec(D0 + n * ST + DUR - 0.3) });
      return stage(svg(s) + pills);
    }
  };

  /* ---------- 8. burst : 가운데에서 바깥으로 퍼져 나간다 ---------- */
  FX.burst = {
    build: function (p, h) {
      var items = list(p.items, 8), n = items.length, O = ringPts(n, 470, 212), center = text(p.center), cb = box(center, 3.2 * K, 20 * K);
      var DUR = 0.9, D0 = 0.45, ST = 0.1, s = "", pills = "", i, o, dx, dy, L, ux, uy, pb, tc, tp, d;
      s += '<circle class="c-sp-wave" cx="' + CX + '" cy="' + CY + '" r="170" style="--d:0.05s"/><circle class="c-sp-wave" cx="' + CX + '" cy="' + CY + '" r="170" style="--d:0.35s"/>';
      for (i = 0; i < n; i++) {
        o = O[i]; dx = o[0] - CX; dy = o[1] - CY; L = Math.hypot(dx, dy) || 1; ux = dx / L; uy = dy / L;
        pb = box(items[i], 2.3 * K, 17 * K);
        tc = exitT(cb.w / 2 + 12, cb.h / 2 + 12, ux, uy); tp = exitT(pb.w / 2 + 10, pb.h / 2 + 10, ux, uy); d = D0 + i * ST;
        s += arrow(CX + ux * tc, CY + uy * tc, o[0] - ux * tp, o[1] - uy * tp, "c-sp-out", d, DUR, d + DUR - 0.15);
        pills += pill(h, items[i], o[0], o[1], { cls: "c-sp-fly", fs: 2.3, mw: 17, d: d,
          st: ";--t:" + sec(DUR) + ";--sx:" + n2((CX - o[0]) / K) + ";--sy:" + n2((CY - o[1]) / K) + ";--ss:0.4;--o0:0" });
      }
      pills += pill(h, center, CX, CY, { cls: "c-sp-core c-sp-beat", fs: 3.2, mw: 20, d: 0, st: ";--d2:0.05s" });
      return stage(svg(s) + pills);
    }
  };

  /* ---------- 9. split : 하나가 가운데에서 갈라져 두 갈래로(Y자) ---------- */
  FX.split = {
    build: function (p, h) {
      var from = text(p.from), a = text(p.a), b = text(p.b), s = "", pills = "", fb = box(from, 3.3 * K, 24 * K), FORK = 250, AXs = 330, BXs = 970, PY = 472;
      var y0 = Math.min(FORK - 20, 80 + fb.h / 2 + 8), pbA = box(a, 2.8 * K, 22 * K), pbB = box(b, 2.8 * K, 22 * K);
      function branch(bx, pb, d) {
        var tipY = PY - pb.h / 2 - 12, endY = tipY - 14, dy = Math.max(10, endY - FORK);
        return '<path class="c-sp-line" pathLength="1" d="M' + CX + " " + FORK + " C" + CX + " " + n2(FORK + 0.45 * dy) + " " + bx + " " + n2(endY - 0.45 * dy) + " " + bx + " " + n2(endY) +
          '" style="--d:' + sec(d) + ";--t:0.7s" + '"/>' + headEl(bx, tipY, 0, 1, "", d + 0.6);
      }
      s += plain(CX, y0, CX, FORK, "", 0.25, 0.5);
      s += nodeSvg(CX, FORK, 11, { d: 0.7 });
      s += branch(AXs, pbA, 0.85) + branch(BXs, pbB, 0.85);
      pills += pill(h, from, CX, 80, { cls: "c-sp-core", fs: 3.3, mw: 24, d: 0 });
      pills += pill(h, a, AXs, PY, { fs: 2.8, mw: 22, d: 1.35 });
      pills += pill(h, b, BXs, PY, { fs: 2.8, mw: 22, d: 1.35 });
      return stage(svg(s) + pills);
    }
  };
})(typeof window !== "undefined" ? window : globalThis);

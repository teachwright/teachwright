/* 시네마틱 장면 효과 ② 수·양 묶음: dots · dotgap · fill · stack · scale · circles · pieout · countdown
   build(p, h) 는 "끝난 모습"을 돌려준다(숫자는 최종값, 막대는 다 찬 상태).
   움직임은 층에 .c-run 이 붙었을 때만 CSS(fx-number.css)가 낸다. 숫자 올리기는 enter 의 api.countTo.
   글은 모두 h.esc 를 거치고, 숫자는 유한한 값만 쓴다(NaN·Infinity 방지). */
(function (g) {
  "use strict";
  var FX = g.CineFX || (g.CineFX = {});
  var uid = 0;

  /* ---------- 작은 도구 ---------- */
  function fin(v) { v = +v; return isFinite(v) ? v : 0; }
  function pos(v) { v = fin(v); return v > 0 ? v : 0; }
  function clamp(v, lo, hi) { return Math.max(lo, Math.min(hi, v)); }
  function r1(v) { return Math.round(v * 10) / 10; }
  function pctStr(v) { return r1(fin(v)) + "%"; }
  function pt(v) { return Math.round(fin(v) * 100) / 100; }
  function kn(h, v) { return h.kNum(fin(v)); }

  /* 올라가는 숫자 칸: data-k(k=우리말 단위 · p=퍼센트) · data-to(끝값) · data-from · data-dec(퍼센트 소수 자리) */
  function numNode(cls, kind, to, text, from) {
    var dec = kind === "p" && Math.round(pos(to) * 10) % 10 ? 1 : 0;
    return '<b class="' + cls + '" data-k="' + kind + '" data-to="' + fin(to) + '"' +
      (from != null ? ' data-from="' + fin(from) + '"' : "") + ' data-dec="' + dec + '">' + text + "</b>";
  }
  function fmtFor(node) {
    var R = g.CineRender || {};
    if (node.dataset.k === "p") {
      var m = +node.dataset.dec ? 10 : 1;
      return function (v) { return Math.round(v * m) / m + "%"; };
    }
    return R.kNum || function (v) { return String(Math.round(v)); };
  }
  function enterCount(el, api, ms) {
    [].forEach.call(el.querySelectorAll("[data-to]"), function (n) {
      api.countTo(n, +n.dataset.to, { from: +n.dataset.from || 0, ms: ms || 1500, fmt: fmtFor(n) });
    });
  }
  function leaveCount(el) {
    [].forEach.call(el.querySelectorAll("[data-to]"), function (n) { n.textContent = fmtFor(n)(+n.dataset.to); });
  }
  var COUNT = { enter: function (el, api) { enterCount(el, api); }, leave: leaveCount };

  function unitText(h, noun) { return noun ? '<i class="c-nm-u">' + h.esc(noun) + "</i>" : ""; }

  /* ---------- 점 격자(dots·dotgap 공용) ----------
     n 개 점을 가로로 넓은 격자에 놓는다. 앞의 hi 개는 기본색, 나머지는 차이 색 */
  function dotSvg(n, hi) {
    var cols = clamp(Math.ceil(Math.sqrt(n * 4)), 1, n), rows = Math.ceil(n / cols), C = 24, step = Math.min(0.035, 1.5 / n), out = [];
    for (var i = 0; i < n; i++) {
      var cx = (i % cols) * C + C / 2, cy = Math.floor(i / cols) * C + C / 2;
      out.push('<circle class="c-nm-dot ' + (i < hi ? "c-nm-d-a" : "c-nm-d-gap") + '" cx="' + cx + '" cy="' + cy + '" r="9" style="--d:' + pt(i * step) + 's"/>');
    }
    return '<svg class="c-nm-grid" viewBox="0 0 ' + cols * C + " " + rows * C + '" style="--cols:' + cols + '" aria-hidden="true">' + out.join("") + "</svg>";
  }
  function dotN(v, unit) {
    var u = pos(unit) || 1;
    return clamp(Math.round(pos(v) / u), 2, 120);
  }

  /* 1) dots: 큰 수 = 점 여러 개 */
  FX.dots = {
    build: function (p, h) {
      var n = dotN(p.total, p.unit);
      return '<div class="c-nm c-nm-dots">' +
        (p.label ? '<div class="c-nm-cap">' + h.esc(p.label) + "</div>" : "") +
        '<div class="c-nm-big">' + numNode("c-nm-n", "k", p.total, kn(h, p.total)) + unitText(h, p.noun) + "</div>" +
        dotSvg(n, n) +
        '<div class="c-nm-leg"><div class="c-nm-chip c-nm-d-a"></div>점 하나 = <b>' + kn(h, p.unit) + "</b>" + (p.noun ? " " + h.esc(p.noun) : "") + "</div></div>";
    },
    enter: COUNT.enter, leave: COUNT.leave
  };

  /* 2) dotgap: 두 무리의 점, 차이 나는 부분은 강조색 */
  function stat(cls, label, to, h, noun) {
    return '<div class="c-nm-stat ' + cls + '"><div class="c-nm-sl"><div class="c-nm-chip"></div>' + label + "</div>" +
      '<div class="c-nm-sn">' + numNode("c-nm-n", "k", to, kn(h, to)) + unitText(h, noun) + "</div></div>";
  }
  FX.dotgap = {
    build: function (p, h) {
      var a = pos(p.a), b = Math.min(pos(p.b), a), n = dotN(a, p.unit), nb = clamp(Math.round(b / (pos(p.unit) || 1)), 0, n);
      var note = '<div class="c-nm-leg">점 하나 = <b>' + kn(h, p.unit) + "</b>" + (p.noun ? " " + h.esc(p.noun) : "") + "</div>";
      return '<div class="c-nm c-nm-gap">' +
        '<div class="c-nm-stats">' +
        stat("c-nm-s-a", h.esc(p.la), a, h, p.noun) + stat("c-nm-s-b", h.esc(p.lb), b, h, p.noun) +
        stat("c-nm-s-gap", "차이", a - b, h, p.noun) + "</div>" +
        dotSvg(n, nb) + note + "</div>";
    },
    enter: COUNT.enter, leave: COUNT.leave
  };

  /* 3) fill: 그릇에 물이 pct% 까지 차오름 */
  FX.fill = {
    build: function (p, h) {
      var pc = clamp(fin(p.pct), 0, 100), id = "cNmClip" + (++uid), top = pt(22 + 316 * (1 - pc / 100)), water = "", ticks = [];
      [0.25, 0.5, 0.75].forEach(function (t) {
        var y = pt(22 + 316 * t);
        ticks.push('<line class="c-nm-tick" x1="22" x2="218" y1="' + y + '" y2="' + y + '"/>');
      });
      if (pc > 0) {
        water = '<g class="c-nm-water"><path class="c-nm-wv" d="M-20 ' + top + " q25 -9 50 0 t50 0 t50 0 t50 0 t50 0 t50 0 V400 H-20 Z\"/></g>";
      }
      return '<div class="c-nm c-nm-fill">' +
        '<svg class="c-nm-tankwrap" viewBox="0 0 240 360" aria-hidden="true">' +
        '<defs><clipPath id="' + id + '"><rect x="22" y="22" width="196" height="316" rx="18"/></clipPath></defs>' +
        '<g clip-path="url(#' + id + ')"><rect class="c-nm-tankbg" x="22" y="22" width="196" height="316"/>' + ticks.join("") + water + "</g>" +
        '<rect class="c-nm-tank" x="20" y="20" width="200" height="320" rx="20"/></svg>' +
        '<div class="c-nm-side">' + numNode("c-nm-pct", "p", pc, pctStr(pc)) +
        (p.label ? '<div class="c-nm-cap">' + h.esc(p.label) + "</div>" : "") + "</div></div>";
    },
    enter: COUNT.enter, leave: COUNT.leave
  };

  /* 4) stack: 해마다 늘어나는 막대가 차례로 올라옴 */
  FX.stack = {
    build: function (p, h) {
      var items = (p.items || []).slice(0, 6), mx = 0;
      items.forEach(function (it) { mx = Math.max(mx, pos(it.v)); });
      var cols = items.map(function (it, i) {
        var pc = mx > 0 ? pt(pos(it.v) / mx * 100) : 0, last = i === items.length - 1;
        return '<div class="c-nm-col' + (last ? " c-nm-last" : "") + '" style="--i:' + i + ';--h:' + pc + '">' +
          '<div class="c-nm-area"><div class="c-nm-bar"><div class="c-nm-fillbar"></div>' +
          '<div class="c-nm-val"><b>' + kn(h, it.v) + "</b>" + (p.noun ? '<i class="c-nm-u">' + h.esc(p.noun) + "</i>" : "") + "</div></div></div>" +
          '<div class="c-nm-k">' + h.esc(it.k) + "</div></div>";
      });
      return '<div class="c-nm c-nm-stack">' + cols.join("") + "</div>";
    }
  };

  /* 5) scale: 저울이 두 값의 비율만큼 기울어짐(최대 ±16도) */
  var SC = { px: 650, py: 135, r: 380, max: 16 };
  function pan(side, x, dx, dy, name, v, h, noun) {
    return '<g class="c-nm-pan c-nm-pan-' + side + '" style="--dx:' + pt(dx) + "px;--dy:" + pt(dy) + 'px"><g transform="translate(' + x + " " + SC.py + ')">' +
      '<path class="c-nm-str" d="M0 0 L-100 112 M0 0 L100 112"/>' +
      '<path class="c-nm-bowl" d="M-115 108 H115 C105 168 -105 168 -115 108 Z"/>' +
      '<text class="c-nm-sname" y="212" text-anchor="middle">' + h.esc(name) + "</text>" +
      '<text class="c-nm-sval" y="278" text-anchor="middle">' + kn(h, v) + (noun ? '<tspan class="c-nm-sun" dx="8">' + h.esc(noun) + "</tspan>" : "") + "</text></g></g>";
  }
  FX.scale = {
    build: function (p, h) {
      var a = pos(p.a), b = pos(p.b), mx = Math.max(a, b), diff = mx > 0 ? (a - b) / mx : 0;
      var ang = -diff * SC.max, rad = ang * Math.PI / 180, dyR = SC.r * Math.sin(rad), dxL = SC.r * (1 - Math.cos(rad));
      return '<svg class="c-nm c-nm-sc" viewBox="0 0 1300 560" role="img">' +
        '<path class="c-nm-base" d="M550 545 H750 L706 508 H594 Z"/><rect class="c-nm-post" x="642" y="' + SC.py + '" width="16" height="380" rx="8"/>' +
        '<g class="c-nm-beam" style="--ang:' + pt(ang) + 'deg"><rect class="c-nm-bm" x="' + (SC.px - SC.r - 10) + '" y="' + (SC.py - 8) + '" width="' + (SC.r * 2 + 20) + '" height="16" rx="8"/></g>' +
        '<circle class="c-nm-pivot" cx="' + SC.px + '" cy="' + SC.py + '" r="20"/>' +
        pan("a", SC.px - SC.r, dxL, -dyR, p.la, a, h, p.noun) + pan("b", SC.px + SC.r, -dxL, dyR, p.lb, b, h, p.noun) + "</svg>";
    }
  };

  /* 6) circles: 넓이가 값에 비례하는 원(반지름 = √값) */
  FX.circles = {
    build: function (p, h) {
      var items = (p.items || []).slice(0, 3), mx = 0, MAXR = 175, BASE = 360;
      items.forEach(function (it) { mx = Math.max(mx, pos(it.v)); });
      var rs = items.map(function (it) { return mx > 0 ? Math.max(3, MAXR * Math.sqrt(pos(it.v) / mx)) : 3; });
      var xs = [0], total;
      for (var i = 1; i < items.length; i++) xs.push(xs[i - 1] + Math.max(rs[i - 1] + rs[i] + 90, 330));
      total = xs[xs.length - 1] + rs[rs.length - 1] + rs[0];
      var x0 = (1300 - total) / 2 + rs[0];
      var gs = items.map(function (it, i) {
        var cx = pt(x0 + xs[i]), r = pt(rs[i]);
        return '<g class="c-nm-cg c-nm-cg' + i + '" style="--i:' + i + '"><circle class="c-nm-circ" cx="' + cx + '" cy="' + pt(BASE - rs[i]) + '" r="' + r + '"/>' +
          '<text class="c-nm-cname" x="' + cx + '" y="428" text-anchor="middle">' + h.esc(it.k) + "</text>" +
          '<text class="c-nm-cval" x="' + cx + '" y="496" text-anchor="middle">' + kn(h, it.v) + (p.noun ? '<tspan class="c-nm-sun" dx="8">' + h.esc(p.noun) + "</tspan>" : "") + "</text></g>";
      });
      return '<svg class="c-nm c-nm-cs" viewBox="0 0 1300 560" role="img"><line class="c-nm-ground" x1="60" x2="1240" y1="' + BASE + '" y2="' + BASE + '"/>' + gs.join("") + "</svg>";
    }
  };

  /* 7) pieout: 원그래프, 고른 조각이 밖으로 벌어짐. pick 은 1부터(없으면 가장 큰 조각) */
  var PIE = { c: 260, r: 190, out: 34 };
  function slicePath(a0, a1) {
    var x0 = PIE.c + PIE.r * Math.cos(a0), y0 = PIE.c + PIE.r * Math.sin(a0), x1 = PIE.c + PIE.r * Math.cos(a1), y1 = PIE.c + PIE.r * Math.sin(a1);
    return "M" + PIE.c + " " + PIE.c + " L" + pt(x0) + " " + pt(y0) + " A" + PIE.r + " " + PIE.r + " 0 " + (a1 - a0 > Math.PI ? 1 : 0) + " 1 " + pt(x1) + " " + pt(y1) + " Z";
  }
  FX.pieout = {
    build: function (p, h) {
      var items = (p.items || []).slice(0, 5), vs = items.map(function (it) { return pos(it.v); }), total = 0, big = 0;
      vs.forEach(function (v, i) { total += v; if (v > vs[big]) big = i; });
      var pick = +p.pick >= 1 ? clamp(Math.round(+p.pick) - 1, 0, items.length - 1) : big;
      var ang = -Math.PI / 2, tint = 0, slices = [], rows = [];
      items.forEach(function (it, i) {
        var frac = total > 0 ? vs[i] / total : 0, a1 = ang + frac * Math.PI * 2, mid = (ang + a1) / 2;
        var cls = i === pick ? "c-nm-hot" : "c-nm-t" + Math.min(tint++, 3);
        if (frac > 0) {
          var shape = frac >= 0.9999 ? '<circle cx="' + PIE.c + '" cy="' + PIE.c + '" r="' + PIE.r + '" class="c-nm-sp ' + cls + '"/>' : '<path d="' + slicePath(ang, a1) + '" class="c-nm-sp ' + cls + '"/>';
          var off = i === pick && frac < 0.9999 ? ' c-nm-out" style="--dx:' + pt(Math.cos(mid) * PIE.out) + "px;--dy:" + pt(Math.sin(mid) * PIE.out) + 'px' : "";
          slices.push('<g class="c-nm-sl" style="--i:' + i + '"><g class="c-nm-in' + off + '">' + shape + "</g></g>");
        }
        rows.push('<div class="c-nm-row' + (i === pick ? " c-nm-pickrow" : "") + '"><div class="c-nm-chip ' + cls + '"></div><div class="c-nm-rk">' + h.esc(it.k) + '</div><b class="c-nm-rp">' + pctStr(frac * 100) + "</b></div>");
        ang = a1;
      });
      return '<div class="c-nm c-nm-pie"><svg class="c-nm-piesvg" viewBox="0 0 520 520" aria-hidden="true">' + slices.join("") + '</svg><div class="c-nm-legend">' + rows.join("") + "</div></div>";
    }
  };

  /* 8) countdown: from 에서 to 로 줄어드는 수, 아래 막대도 함께 줄어듦 */
  FX.countdown = {
    build: function (p, h) {
      var from = pos(p.from), to = Math.min(pos(p.to), from || pos(p.to)), ratio = from > 0 ? clamp(to / from, 0, 1) : 0;
      return '<div class="c-nm c-nm-cd">' +
        (p.label ? '<div class="c-nm-cap">' + h.esc(p.label) + "</div>" : "") +
        '<div class="c-nm-big">' + numNode("c-nm-n", "k", to, kn(h, to), from) + unitText(h, p.noun) + "</div>" +
        '<div class="c-nm-track"><div class="c-nm-cfill" style="--r:' + pt(ratio) + '"></div></div>' +
        '<div class="c-nm-cdfoot"><div>처음 <b>' + kn(h, from) + "</b>" + (p.noun ? " " + h.esc(p.noun) : "") + "</div><div>처음의 <b>" + pctStr(ratio * 100) + "</b> 남음</div></div></div>";
    },
    enter: function (el, api) { enterCount(el, api, 1500); },
    leave: leaveCount
  };
})(typeof window !== "undefined" ? window : globalThis);

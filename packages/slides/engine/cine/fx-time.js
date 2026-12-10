/* 시네마틱 장면 효과 — 시간 묶음 6가지: playhead · clock · calendar · beforeafter · daynight · cycle
   모양과 움직임은 fx-time.css 가 맡는다(움직임은 층에 .c-run 이 붙을 때만).
   build(p, h) 는 '끝난 모습' HTML 을 돌려준다. 글은 모두 h.esc 를 거친다. 숫자·각도는 이 파일에서 계산한 값만 style 에 넣는다.
   이 묶음은 enter/leave 가 필요 없다(CSS 만으로 움직이고 끝 모습에서 멈춘다). */
(function (g) {
  "use strict";
  var FX = g.CineFX || (g.CineFX = {});

  /* 소수 둘째 자리까지 줄인 수(style 에 넣을 값) */
  function r2(n) { return Math.round(n * 100) / 100; }
  function rad(deg) { return deg * Math.PI / 180; }

  /* ---------- playhead: 연표 위 빛나는 점 ---------- */
  FX.playhead = {
    build: function (p, h) {
      var marks = p.marks || [], n = marks.length || 1;
      /* hi: 1~n 이면 그 눈금에서 끝나는 구간, 0(없음)이면 마지막 구간 */
      var hiIdx = p.hi >= 1 && p.hi <= n ? Math.round(p.hi) - 1 : n - 1;
      var segFrom = Math.max(0, hiIdx - 1);
      var colW = 100 / n;
      var lineL = r2(colW / 2), lineW = r2(100 - colW);
      var segL = r2(segFrom * colW + colW / 2), segW = hiIdx === 0 ? 0 : r2(colW);
      var step = n > 1 ? 1.8 / (n - 1) : 0;
      var cols = marks.map(function (m, i) {
        return '<div class="c-tm-pl-col' + (i === hiIdx ? " c-tm-pl-hi" : "") + '" style="--d:' + r2(i * step) + 's">' +
          '<div class="c-tm-pl-when">' + h.esc(m.when) + "</div>" +
          '<div class="c-tm-pl-dot"></div>' +
          '<div class="c-tm-pl-t">' + h.esc(m.t) + "</div></div>";
      }).join("");
      return '<div class="c-tm-pl" style="--n:' + n + '">' +
        '<div class="c-tm-pl-line" style="left:' + lineL + "%;width:" + lineW + '%"></div>' +
        '<div class="c-tm-pl-seg" style="left:' + segL + "%;width:" + segW + "%;--d:" + r2(hiIdx * step) + 's"></div>' +
        '<div class="c-tm-pl-sweep" style="left:' + lineL + "%;width:" + lineW + '%"><div class="c-tm-pl-run"><i class="c-tm-pl-head"></i></div></div>' +
        cols + "</div>";
    }
  };

  /* ---------- clock: 시계 바늘 돌기 ---------- */
  var WORD_HOUR = { "자정": 0, "새벽": 5, "아침": 8, "오전": 9, "정오": 12, "점심": 12, "낮": 13, "오후": 15, "저녁": 18, "밤": 22 };
  /* "8:00" "8시 30분" 같은 글이면 { h, m }, 시간 낱말(아침·저녁…)이면 그 무렵, 아니면 null */
  function parseTime(s) {
    var t = /(\d{1,2})\s*(?::|시)\s*(\d{1,2})?/.exec(String(s));
    if (t) {
      var hh = +t[1], mm = t[2] ? +t[2] : 0;
      if (hh <= 24 && mm < 60) return { h: hh % 12, m: mm };
    }
    var keys = Object.keys(WORD_HOUR);
    for (var i = 0; i < keys.length; i++) if (String(s).indexOf(keys[i]) >= 0) return { h: WORD_HOUR[keys[i]] % 12, m: 0 };
    return null;
  }
  function hourDeg(t) { return t.h * 30 + t.m * 0.5; }
  /* 시작·끝 각도(시침·분침). 시간 글이 아니면 한 바퀴 돌고 멈춘다 */
  function clockAngles(from, to) {
    var a = parseTime(from), b = parseTime(to);
    if (!a && !b) return { h0: 0, h1: 30, m0: 0, m1: 360 };
    if (!a) a = { h: 0, m: 0 };
    if (!b) b = { h: (a.h + 1) % 12, m: a.m };
    var h0 = hourDeg(a), dh = ((hourDeg(b) - h0) % 360 + 360) % 360;
    if (dh < 1) dh = 360;
    var m0 = a.m * 6, dm = ((b.m * 6 - m0) % 360 + 360) % 360;
    var turns = Math.min(3, Math.round(dh / 30));
    return { h0: h0, h1: h0 + dh, m0: m0, m1: m0 + dm + 360 * turns };
  }
  function clockFace() {
    var out = "";
    for (var i = 0; i < 60; i++) {
      var big = i % 5 === 0, a = rad(i * 6), r1 = big ? 142 : 152, r2v = 162;
      out += '<line class="' + (big ? "c-tm-ck-tk big" : "c-tm-ck-tk") + '" x1="' + r2(200 + r1 * Math.sin(a)) + '" y1="' + r2(200 - r1 * Math.cos(a)) +
        '" x2="' + r2(200 + r2v * Math.sin(a)) + '" y2="' + r2(200 - r2v * Math.cos(a)) + '"/>';
    }
    [12, 3, 6, 9].forEach(function (n, k) {
      var a = rad(k * 90);
      out += '<text class="c-tm-ck-num" x="' + r2(200 + 118 * Math.sin(a)) + '" y="' + r2(200 - 118 * Math.cos(a) + 13) + '" text-anchor="middle">' + n + "</text>";
    });
    return out;
  }
  FX.clock = {
    build: function (p, h) {
      var A = clockAngles(p.from, p.to);
      var hand = function (cls, s, e) {
        return '<g class="c-tm-ck-hand ' + cls + '" style="--s:' + r2(s) + "deg;--e:" + r2(e) + "deg;transform:rotate(" + r2(e) + 'deg)">' +
          '<line x1="200" y1="' + (cls === "c-tm-ck-hh" ? 216 : 222) + '" x2="200" y2="' + (cls === "c-tm-ck-hh" ? 128 : 78) + '"/></g>';
      };
      return '<div class="c-tm-ck">' +
        '<svg class="c-tm-ck-svg" viewBox="0 0 400 400" aria-hidden="true"><circle class="c-tm-ck-face" cx="200" cy="200" r="176"/>' +
        clockFace() + hand("c-tm-ck-mh", A.m0, A.m1) + hand("c-tm-ck-hh", A.h0, A.h1) + '<circle class="c-tm-ck-pin" cx="200" cy="200" r="11"/></svg>' +
        '<div class="c-tm-ck-text"><b class="c-tm-ck-range">' + h.esc(p.from) + ' <i class="c-tm-ck-arrow">→</i> ' + h.esc(p.to) + "</b>" +
        (p.label ? '<div class="c-tm-ck-label">' + h.esc(p.label) + "</div>" : "") + "</div></div>";
    }
  };

  /* ---------- calendar: 달력 넘어감 ---------- */
  FX.calendar = {
    build: function (p, h) {
      var dates = p.dates || [], n = dates.length;
      var sheets = dates.map(function (d, i) {
        return '<div class="c-tm-cal-sheet" style="--i:' + i + ";--k:" + (n - 1 - i) + ";z-index:" + (i + 1) + '">' +
          '<div class="c-tm-cal-band"><i class="c-tm-cal-ring"></i><i class="c-tm-cal-ring"></i><b class="c-tm-cal-no">' + (i + 1) + " / " + n + "</b></div>" +
          '<div class="c-tm-cal-date">' + h.esc(d) + "</div></div>";
      }).join("");
      return '<div class="c-tm-cal" style="--n:' + n + '">' + sheets + "</div>";
    }
  };

  /* ---------- beforeafter: 밀어서 전/후 비교 ---------- */
  FX.beforeafter = {
    build: function (p, h) {
      var photo = !!(h.pic && p.src2);
      var bef, aft;
      if (photo) {
        bef = '<img class="c-tm-ba-img" src="' + h.esc(h.pic) + '" alt="">';
        aft = '<img class="c-tm-ba-img" src="' + h.esc(p.src2) + '" alt="">';
      } else {
        bef = '<div class="c-tm-ba-card c-tm-ba-l"><b class="c-tm-ba-txt">' + h.esc(p.before) + "</b></div>";
        aft = '<div class="c-tm-ba-card c-tm-ba-r"><b class="c-tm-ba-txt">' + h.esc(p.after) + "</b></div>";
      }
      var tagB = photo ? p.before : "전", tagA = photo ? p.after : "후";
      return '<div class="c-tm-ba' + (photo ? " c-tm-ba-photo" : "") + '">' +
        '<div class="c-tm-ba-side c-tm-ba-before">' + bef + '<span class="c-tm-ba-tag c-tm-ba-tl">' + h.esc(tagB) + "</span></div>" +
        '<div class="c-tm-ba-side c-tm-ba-after">' + aft + '<span class="c-tm-ba-tag c-tm-ba-tr">' + h.esc(tagA) + "</span></div>" +
        '<div class="c-tm-ba-bar"><i class="c-tm-ba-line"></i><i class="c-tm-ba-knob"></i></div></div>';
    }
  };

  /* ---------- daynight: 색이 바뀌는 바탕 ---------- */
  var NIGHT_RE = /밤|저녁|새벽|겨울|어둠|해질|황혼|달/;
  var WARM_RE = /낮|아침|한낮|여름|봄|해|맑|밝/;
  /* 분위기 낱말 → 색 덮개 종류(밤·낮·그 밖) */
  function tone(s) {
    s = String(s);
    if (NIGHT_RE.test(s)) return "night";
    if (WARM_RE.test(s)) return "day";
    return "mid";
  }
  FX.daynight = {
    build: function (p, h) {
      return '<i class="c-tm-dn-veil c-tm-dn-from c-tm-dn-' + tone(p.from) + '"></i>' +
        '<i class="c-tm-dn-veil c-tm-dn-to c-tm-dn-' + tone(p.to) + '"></i>' +
        '<div class="c-tm-dn-chip"><i class="c-tm-dn-dot c-tm-dn-' + tone(p.from) + '"></i>' + h.esc(p.from) +
        ' <i class="c-tm-dn-arrow">→</i> <i class="c-tm-dn-dot c-tm-dn-' + tone(p.to) + '"></i>' + h.esc(p.to) + "</div>";
    }
  };

  /* ---------- cycle: 순환 화살표 ---------- */
  var CY_W = 900, CY_H = 500, CY_CX = 450, CY_CY = 250;
  var CY_RX = 340, CY_RY = 190, CY_IRX = 250, CY_IRY = 128, CY_GAP = 20;
  function ellipsePt(rx, ry, deg) { return { x: CY_CX + rx * Math.cos(rad(deg)), y: CY_CY + ry * Math.sin(rad(deg)) }; }
  /* 안쪽 타원 위에서 deg1 → deg2 로 시계 방향 호 + 끝 화살촉 */
  function cycleArrow(deg1, deg2, i) {
    var a = ellipsePt(CY_IRX, CY_IRY, deg1), b = ellipsePt(CY_IRX, CY_IRY, deg2);
    var tx = -CY_IRX * Math.sin(rad(deg2)), ty = CY_IRY * Math.cos(rad(deg2)), len = Math.sqrt(tx * tx + ty * ty) || 1;
    tx /= len; ty /= len;
    var nx = -ty, ny = tx, s = 17;
    var p1 = (b.x - tx * s + nx * s * 0.6), q1 = (b.y - ty * s + ny * s * 0.6), p2 = (b.x - tx * s - nx * s * 0.6), q2 = (b.y - ty * s - ny * s * 0.6);
    return '<path class="c-tm-cy-arc" pathLength="1" style="--d:' + r2(i * 0.55) + 's" d="M' + r2(a.x) + " " + r2(a.y) + " A" + CY_IRX + " " + CY_IRY + " 0 0 1 " + r2(b.x) + " " + r2(b.y) + '"/>' +
      '<path class="c-tm-cy-head" style="--d:' + r2(i * 0.55 + 0.45) + 's" d="M' + r2(b.x + tx * 4) + " " + r2(b.y + ty * 4) + " L" + r2(p1) + " " + r2(q1) + " L" + r2(p2) + " " + r2(q2) + ' Z"/>';
  }
  FX.cycle = {
    build: function (p, h) {
      var items = p.items || [], n = items.length, step = 360 / n, arrows = "", pills = "";
      items.forEach(function (it, i) {
        var deg = -90 + i * step, pt = ellipsePt(CY_RX, CY_RY, deg);
        pills += '<div class="c-tm-cy-item' + (i === 0 ? " c-tm-cy-first" : "") + '" style="left:' + r2(pt.x / CY_W * 100) + "%;top:" + r2(pt.y / CY_H * 100) + "%;--d:" + r2(i * 0.55) + 's">' +
          '<b class="c-tm-cy-no">' + (i + 1) + "</b>" + h.esc(it) + "</div>";
        arrows += cycleArrow(deg + CY_GAP, deg + step - CY_GAP, i);
      });
      return '<div class="c-tm-cy"><svg class="c-tm-cy-svg" viewBox="0 0 ' + CY_W + " " + CY_H + '" aria-hidden="true">' + arrows + "</svg>" + pills +
        (p.center ? '<div class="c-tm-cy-center">' + h.esc(p.center) + "</div>" : "") + "</div>";
    }
  };
})(typeof window !== "undefined" ? window : globalThis);

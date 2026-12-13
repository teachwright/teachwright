/* 자유 편성의 도식 부품: 가운데–둘레 · 항로(흐름) · 나무 · 벤 · 원인결과 · 비교표 · 원 그래프 · 시간 원.
   글은 모두 HTML(장면의 글자 단계를 그대로 쓴다 — 도식 속 글자가 규칙 하한 아래로 내려가지 않는다), 선·원만 SVG.
   색은 템플릿 변수(--accent · --accent2 · --card · --line · --ink …)만 쓴다. 겉(상자의 바탕·테두리)은 엔진·템플릿의 .box · .tbl 을 그대로 입는다.
   c = render.js 의 장면 맥락(c.t 고칠 수 있는 글, c.edit), b = 요소, p = 자료 경로 머리("blocks.2.") */
(function (g) {
  "use strict";
  function arr(v) { return Array.isArray(v) ? v : []; }
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (ch) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[ch]; }); }
  var SERIES = 6;

  /* 고리(도넛): values 의 비율대로 호를 그린다. 호 사이는 조금 띄운다 */
  function donut(values, label) {
    var R = 118, C = 2 * Math.PI * R, sum = values.reduce(function (a, v) { return a + v; }, 0) || 1, off = 0, gap = values.length > 1 ? 5 : 0;
    var arcs = values.map(function (v, i) {
      var len = v / sum * C, seg = '<circle class="fz-arc fz-s' + (i % SERIES) + '" cx="150" cy="150" r="' + R + '" fill="none" stroke-width="30" stroke-dasharray="' +
        Math.max(1, len - gap).toFixed(1) + " " + C.toFixed(1) + '" stroke-dashoffset="' + (-off).toFixed(1) + '" transform="rotate(-90 150 150)" style="--i:' + i + '"/>';
      off += len;
      return seg;
    }).join("");
    return '<svg class="fz-donut-g" viewBox="0 0 300 300" role="img" aria-label="' + esc(label) + '"><circle class="fz-donut-bg" cx="150" cy="150" r="' + R + '"/>' + arcs + "</svg>";
  }
  function legend(c, parts, p, valueOf) {
    return '<ul class="fz-legend">' + parts.map(function (it, i) {
      var v = valueOf(it, i);
      return '<li><i class="fz-s' + (i % SERIES) + '"></i>' + c.t("span", p + "parts." + i + ".label", it.label, "", "이름") + (v ? "<b>" + esc(v) + "</b>" : "") + "</li>";
    }).join("") + "</ul>";
  }

  var D = {};

  /* 시간 원: 가운데 큰 숫자(합) + 나눔 꼬리표 + 타이머 단추(발표 화면에서 눌러 쓴다: player.js 의 .act-timer) */
  D.dial = function (c, b, p) {
    var parts = arr(b.parts), total = parts.reduce(function (n, x) { return n + (+x.min || 0); }, 0);
    var chips = parts.length > 1 || (parts[0] && parts[0].label) ? '<ul class="fz-legend fz-chips">' + parts.map(function (it, i) {
      return '<li><i class="fz-s' + (i % SERIES) + '"></i>' + c.t("span", p + "parts." + i + ".label", it.label, "", "누가") + "<b>" + (+it.min) + "분</b></li>";
    }).join("") + "</ul>" : "";
    var timer = b.timer === false ? "" : '<button type="button" class="act-timer fz-timer" data-min="' + total + '"' + (c.edit ? " disabled" : "") + ">" + total + "분 타이머 시작</button>";
    return '<div class="fz-dial"><div class="fz-donut">' + donut(parts.map(function (x) { return +x.min || 0; }), "활동 시간 " + total + "분") +
      '<div class="fz-donut-c"><b class="cnt">' + total + "</b><span>분</span></div></div>" + chips + timer + "</div>";
  };

  /* 원 그래프: 고리 + 옆 범례(이름 · 값 · 백분율). 값은 범례에 글로도 적는다(색만으로 구별하지 않는다) */
  D.pie = function (c, b, p) {
    var parts = arr(b.parts), sum = parts.reduce(function (n, x) { return n + (+x.value || 0); }, 0) || 1, unit = b.unit || "";
    var center = b.center || c.edit ? '<div class="fz-donut-c fz-donut-t">' + c.t("span", p + "center", b.center, "", "가운데 글") + "</div>" : "";
    return '<div class="fz-pie"><div class="fz-donut">' + donut(parts.map(function (x) { return +x.value || 0; }), "원 그래프") + center + "</div>" +
      legend(c, parts, p, function (it) {
        /* 단위가 %면 값이 곧 비율이다: 같은 숫자를 두 번 적지 않는다. 1% 아래는 소수 한 자리까지 */
        var share = +it.value / sum * 100, pct = (share < 1 ? Math.round(share * 10) / 10 : Math.round(share)) + "%";
        return unit === "%" ? (+it.value) + "%" : (+it.value).toLocaleString("ko-KR") + unit + " · " + pct;
      }) + "</div>";
  };

  /* 가운데–둘레: 가운데 개념에서 둘레 항목으로 선이 뻗는다(선은 그린 뒤 DeckFree.settle 이 실제 자리를 재어 긋는다) */
  D.hub = function (c, b, p) {
    var around = arr(b.around), half = Math.ceil(around.length / 2);
    function node(it, i) {
      return '<div class="box fz-node" data-w="to">' + c.t("b", p + "around." + i + ".h", it.h, "", "항목") + c.t("span", p + "around." + i + ".t", it.t, "", "설명") + "</div>";
    }
    return '<div class="fz-hub n' + around.length + '" data-wire="h"><svg class="fz-wires" aria-hidden="true"></svg>' +
      '<div class="fz-hub-side l">' + around.slice(0, half).map(node).join("") + "</div>" +
      '<div class="fz-core" data-w="from">' + c.t("b", p + "center", b.center, "", "가운데 개념") + "</div>" +
      '<div class="fz-hub-side r">' + around.slice(half).map(function (it, i) { return node(it, half + i); }).join("") + "</div></div>";
  };

  /* 나무: 뿌리 하나에서 가지 2~4개, 가지마다 잎(짧은 항목) */
  D.tree = function (c, b, p) {
    var br = arr(b.branches);
    return '<div class="fz-tree n' + br.length + '" data-wire="v"><svg class="fz-wires" aria-hidden="true"></svg>' +
      '<div class="fz-tree-top"><div class="fz-core" data-w="from">' + c.t("b", p + "root", b.root, "", "뿌리 개념") + "</div></div>" +
      '<div class="fz-tree-row">' + br.map(function (x, i) {
        var leaves = arr(x.items).map(function (t, j) { return "<li>" + c.t("span", p + "branches." + i + ".items." + j, t) + "</li>"; }).join("");
        return '<div class="fz-branch"><div class="box fz-node" data-w="to">' + c.t("b", p + "branches." + i + ".h", x.h, "", "가지") + "</div>" + (leaves ? '<ul class="fz-leaves">' + leaves + "</ul>" : "") + "</div>";
      }).join("") + "</div></div>";
  };

  /* 벤: 두 대상의 다른 점(양쪽)과 같은 점(가운데) */
  D.venn = function (c, b, p) {
    function col(cls, head, items, path) {
      return '<div class="fz-venn-col ' + cls + '">' + head + "<ul>" + arr(items).map(function (t, j) { return "<li>" + c.t("span", path + "." + j, t) + "</li>"; }).join("") + "</ul></div>";
    }
    return '<div class="fz-venn"><div class="fz-venn-in"><svg viewBox="0 0 600 340" aria-hidden="true"><circle class="l" cx="212" cy="170" r="162"/><circle class="r" cx="388" cy="170" r="162"/></svg>' +
      col("l", c.t("b", p + "left.h", b.left.h, "", "왼쪽"), b.left.items, p + "left.items") +
      col("m", '<b class="fz-venn-both">같은 점</b>', b.both, p + "both") +
      col("r", c.t("b", p + "right.h", b.right.h, "", "오른쪽"), b.right.items, p + "right.items") + "</div></div>";
  };

  /* 원인 → 결과 (→ 영향) */
  var ARROW = '<svg class="fz-arrow" viewBox="0 0 64 40" aria-hidden="true"><path d="M2 20h50M38 6l16 14-16 14"/></svg>';
  D.cause = function (c, b, p) {
    function stack(label, items, path) {
      return '<div class="fz-cause-col"><span class="fz-cap">' + label + "</span>" + arr(items).map(function (t, j) { return '<div class="box fz-node">' + c.t("span", path + "." + j, t) + "</div>"; }).join("") + "</div>";
    }
    var eff = arr(b.effects);
    return '<div class="fz-cause' + (eff.length ? " has-eff" : "") + '">' + stack("원인", b.causes, p + "causes") + ARROW +
      '<div class="fz-cause-col"><span class="fz-cap">결과</span><div class="fz-core">' + c.t("b", p + "result", b.result, "", "결과") + "</div></div>" +
      (eff.length ? ARROW + stack("영향", eff, p + "effects") : "") + "</div>";
  };

  /* 항로(흐름): 번호 원을 점선으로 잇고, 단계마다 이름 · 한 구절 · 예시 상자 */
  D.route = function (c, b, p) {
    var stops = arr(b.stops), label = b.exLabel || "예시";
    return '<ol class="fz-route n' + stops.length + '">' + stops.map(function (it, i) {
      var q = p + "stops." + i + ".";
      var ex = it.ex || c.edit ? '<div class="box fz-ex" data-label="' + esc(label) + '">' + c.t("span", q + "ex", it.ex, "", "예시 (선택)") + "</div>" : "";
      return "<li " + c.fzItem(i) + '><i class="fz-badge">' + (i + 1) + "</i>" + c.t("b", q + "h", it.h, "fz-stop-h", "단계") + c.t("span", q + "t", it.t, "fz-stop-t", "한 구절") + ex + "</li>";
    }).join("") + "</ol>";
  };

  /* 비교표: 엔진의 표(.tbl) 겉을 그대로 입는다 */
  /* 열 너비: 열마다 가장 긴 글의 글자 수에 맞춰 나눈다(실제 AI 평가 L1: 모든 열이 같은 너비라 긴 칸만 두 줄로 꺾였다).
     글자 수는 COL_MIN~COL_MAX 로 잘라 너무 좁거나 넓은 열이 생기지 않게 하고, 칸 안 여백 몫(COL_PAD)을 더한다. 백분율 목록을 돌려준다 */
  var COL_MIN = 3, COL_MAX = 18, COL_PAD = 2;
  function plainLen(v) { return String(v == null ? "" : v).replace(/\{\{[^|]*\|([\s\S]+?)\}\}/g, "$1").replace(/[*=~`]/g, "").trim().length; }
  function colShares(cols, rows) {
    var w = cols.map(function (h, j) {
      var n = rows.reduce(function (m, r) { return Math.max(m, plainLen(arr(r)[j])); }, plainLen(h));
      return Math.max(COL_MIN, Math.min(COL_MAX, n)) + COL_PAD;
    }), sum = w.reduce(function (a, v) { return a + v; }, 0) || 1;
    return w.map(function (v) { return Math.round(v / sum * 1000) / 10; });
  }
  /* 학생이 채울 칸(실제 AI 평가 L5): 빈 칸은 점선 밑줄로 '쓰는 자리'임을 보이고, 첫 빈 칸에 작은 안내 글을 적는다 — 교사가 '내용이 빠진 표'로 오해하지 않는다.
     편집 화면에서는 칸을 눌러 쓸 수 있어야 하므로 표시하지 않는다. hint = 안내 글을 이미 적었는가(표 하나에 한 번) */
  var FILL_HINT = "학생이 채울 칸";
  function blankCell(c, val, state) {
    if (c.edit || String(val == null ? "" : val).trim()) return null;
    var first = !state.hint;
    state.hint = true;
    return first ? '<span class="cell-hint">' + FILL_HINT + "</span>" : "";
  }
  D.matrix = function (c, b, p) {
    var cols = arr(b.cols), rows = arr(b.rows), state = { hint: false };
    var group = "<colgroup>" + colShares(cols, rows).map(function (w) { return '<col style="width:' + w + '%">'; }).join("") + "</colgroup>";
    var head = "<thead><tr>" + cols.map(function (h, j) { return "<th>" + c.t("span", p + "cols." + j, h, "", "열 이름") + "</th>"; }).join("") + "</tr></thead>";
    var body = rows.map(function (r, i) {
      return "<tr" + (+b.hl === i + 1 ? ' class="hl"' : "") + ">" + cols.map(function (_, j) {
        var hint = blankCell(c, arr(r)[j], state), blank = hint != null ? ' class="cell-blank"' : "";
        return (j ? "<td" + blank + ">" : '<th scope="row"' + blank + ">") + c.t("span", p + "rows." + i + "." + j, arr(r)[j], "", "") + (hint || "") + (j ? "</td>" : "</th>");
      }).join("") + "</tr>";
    }).join("");
    return '<div class="tbl-wrap fz-matrix"><table class="tbl fz-cw c' + cols.length + '">' + group + head + "<tbody>" + body + "</tbody></table></div>";
  };

  /* 선 긋기: [data-wire] 묶음 안에서 [data-w=from] → [data-w=to] 로. h = 옆으로 뻗는 굽은 선, v = 아래로 내려가는 꺾은 선 */
  function wire(box) {
    var svg = box.querySelector(":scope > .fz-wires"), from = box.querySelector('[data-w="from"]');
    if (!svg || !from || !box.offsetWidth) return;
    var k = box.getBoundingClientRect().width / box.offsetWidth || 1, o = box.getBoundingClientRect();
    function rect(e) { var r = e.getBoundingClientRect(); return { l: (r.left - o.left) / k, r: (r.right - o.left) / k, t: (r.top - o.top) / k, b: (r.bottom - o.top) / k }; }
    var f = rect(from), vertical = box.dataset.wire === "v", d = "";
    [].forEach.call(box.querySelectorAll('[data-w="to"]'), function (n) {
      var t = rect(n);
      if (vertical) {
        var x1 = (f.l + f.r) / 2, x2 = (t.l + t.r) / 2, mid = (f.b + t.t) / 2;
        d += "M" + x1.toFixed(1) + " " + f.b.toFixed(1) + "V" + mid.toFixed(1) + "H" + x2.toFixed(1) + "V" + t.t.toFixed(1);
      } else {
        var left = t.r <= f.l + 1, a = left ? f.l : f.r, e = left ? t.r : t.l, y1 = (f.t + f.b) / 2, y2 = (t.t + t.b) / 2, m = (a + e) / 2;
        d += "M" + a.toFixed(1) + " " + y1.toFixed(1) + "C" + m.toFixed(1) + " " + y1.toFixed(1) + " " + m.toFixed(1) + " " + y2.toFixed(1) + " " + e.toFixed(1) + " " + y2.toFixed(1);
      }
    });
    svg.setAttribute("viewBox", "0 0 " + box.offsetWidth + " " + box.offsetHeight);
    svg.innerHTML = '<path d="' + d + '"/>';
  }

  g.DeckFreeParts = { diagram: D, wire: wire, donut: donut, colShares: colShares, blankCell: blankCell };
})(typeof window !== "undefined" ? window : globalThis);

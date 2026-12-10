/* 자유 편성의 수업 장치 요소 (참고/웹수업-분석.md 의 배울 점 3 · 7 · 9 · 10 · 12 · 17 을 요소로 옮긴 것).
   설계: docs/Teachpod_자유편성_설계.md 11장

   gallery 그림 여러 장 묶음   그림 2~4장을 한 줄에 같은 높이로(잘리지 않게) + 그림마다 짧은 설명
   choice  선택 장면           상황·물음 → 두세 갈래 → 손 든 수 세기 → "실제로는"
   sources 두 사료 나란히      (가)·(나) 두 원문을 나란히 + 물음
   lanes   두 줄 연표          같은 때끼리 세로로 맞춘 두 흐름
   quiz2   확인 문제 두 개      한 장에 두 문항(누르면 고름 → 한 번 더 누르면 정답: player.js 의 기존 동작)
   people  인물 카드           얼굴 그림 자리 + 이름 · 연도 · 한 줄 업적

   - 앞부분(자료)은 화면 없이 도는 순수 계산이다: free-model.js 가 불러 다듬기·글 뽑기·고정 틀 바꾸기에 끼운다(서버도 같은 파일을 쓴다).
   - 뒷부분(그리기)은 free.js 가 부른다. 겉은 엔진·템플릿의 부품(.card · .box · .opt · figure.ph)을 그대로 입고,
     색은 템플릿 변수만 쓴다(AI는 색·글꼴을 정하지 않는다). 글은 모두 HTML 이라 장면의 글자 단계를 따른다.
   - 이 파일은 free-model.js 보다 먼저 읽는다(화면에서는 script 차례, 서버에서는 free-model.js 가 require 한다). */
(function (g) {
  "use strict";
  function arr(v) { return Array.isArray(v) ? v : []; }
  function isObj(v) { return !!v && typeof v === "object" && !Array.isArray(v); }
  function has(v) { return v != null && String(v).trim() !== ""; }
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (ch) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[ch]; }); }
  function plainLen(v) { return String(v == null ? "" : v).replace(/\{\{[^|]*\|([\s\S]+?)\}\}/g, "$1").replace(/[*=~`]/g, "").trim().length; }

  var KINDS = ["gallery", "choice", "sources", "lanes", "quiz2", "people"];
  /* AI가 흔히 쓸 만한 다른 이름 → 정해진 이름 */
  var ALIAS = { pics: "gallery", photos: "gallery", album: "gallery", vote: "choice", dilemma: "choice", source2: "sources", pair: "sources",
    timeline2: "lanes", twolane: "lanes", quizpair: "quiz2", quizzes: "quiz2", person: "people", figures: "people" };
  /* 항목 수 범위와 글자 수 권장(지시문·검사·어림에 쓴다. 다듬기는 개수만 자르고 글은 자르지 않는다) */
  var LIMIT = {
    gallery: { min: 2, max: 4, cap: 16 },
    choice: { q: 36, min: 2, max: 3, h: 6, t: 24, actual: 40 },
    sources: { label: 12, t: 64, from: 24, q: 36 },
    lanes: { name: 6, min: 3, max: 5, when: 10, cell: 18 },
    quiz2: { q: 40, min: 2, max: 4, option: 14, explain: 28 },
    people: { min: 1, max: 3, name: 8, years: 14, feat: 28 }
  };
  var CHOICE_KEYS = "ABC", DOC_KEYS = ["가", "나"];
  var ACTUAL_ASK = "실제로는 어떻게 되었을까요?";

  /* ---------- 다듬기 (정해진 칸만 새 객체로 옮긴다) ----------
     T = free-model.js 가 넘겨주는 도구 { str, int, strList, cleanPic } */
  function side(x, T) {
    if (typeof x === "string") x = { t: x };
    if (!isObj(x) || !has(x.t || x.text)) return null;
    var o = { t: T.str(x.t || x.text) };
    if (has(x.label || x.h)) o.label = T.str(x.label || x.h);
    if (has(x.from)) o.from = T.str(x.from);
    return o;
  }
  var CLEAN = {
    gallery: function (b, hooks, T) {
      var items = arr(b.items || b.images).map(function (x) {
        if (!isObj(x)) return null;
        var img = T.cleanPic(x.image || (x.src || x.ref || x.query ? x : null), hooks);
        if (!img) return null;
        var it = { image: img };
        if (has(x.cap || x.caption || x.t)) it.cap = T.str(x.cap || x.caption || x.t);
        return it;
      }).filter(Boolean).slice(0, LIMIT.gallery.max);
      return items.length >= LIMIT.gallery.min ? { kind: "gallery", items: items } : null;
    },
    choice: function (b, hooks, T) {
      var options = arr(b.options || b.items).map(function (x) {
        if (typeof x === "string") x = { h: x };
        if (!isObj(x) || !has(x.h || x.t)) return null;
        var o = {};
        if (has(x.h)) o.h = T.str(x.h);
        if (has(x.t)) o.t = T.str(x.t);
        return o;
      }).filter(Boolean).slice(0, LIMIT.choice.max);
      if (options.length < LIMIT.choice.min) return null;
      var o = { kind: "choice", options: options };
      if (has(b.q || b.situation)) o.q = T.str(b.q || b.situation);
      if (has(b.actual)) o.actual = T.str(b.actual);
      if (b.tally === false || b.tally === "false") o.tally = false;
      return o;
    },
    sources: function (b, hooks, T) {
      var left = side(b.left || arr(b.items)[0], T), right = side(b.right || arr(b.items)[1], T);
      if (!left || !right) return null;
      var o = { kind: "sources", left: left, right: right };
      if (has(b.q)) { o.q = T.str(b.q); if (has(b.a)) o.a = T.str(b.a); }
      return o;
    },
    lanes: function (b, hooks, T) {
      var cols = arr(b.cols || b.items).map(function (x) {
        if (!isObj(x) || !has(x.when || x.date)) return null;
        var c = { when: T.str(x.when || x.date) };
        if (has(x.top)) c.top = T.str(x.top);
        if (has(x.bottom)) c.bottom = T.str(x.bottom);
        return c.top || c.bottom ? c : null;
      }).filter(Boolean).slice(0, LIMIT.lanes.max);
      /* 두 줄 모두에 글이 있어야 '견주는' 연표다: 한 줄뿐이면 받지 않는다(항로·연표 장면이 맞다) */
      var both = cols.some(function (c) { return c.top; }) && cols.some(function (c) { return c.bottom; });
      if (cols.length < 2 || !both || !has(b.top) || !has(b.bottom)) return null;
      return { kind: "lanes", top: T.str(b.top), bottom: T.str(b.bottom), cols: cols };
    },
    quiz2: function (b, hooks, T) {
      var items = arr(b.items || b.quizzes).map(function (x) {
        if (!isObj(x)) return null;
        var opts = T.strList(x.options, LIMIT.quiz2.max);
        if (opts.length < 2 || !has(x.q)) return null;
        var it = { q: T.str(x.q), options: opts, answer: T.int(x.answer, -1, opts.length - 1) };
        if (it.answer == null) it.answer = 0;
        if (has(x.explain)) it.explain = T.str(x.explain);
        return it;
      }).filter(Boolean).slice(0, 2);
      return items.length === 2 ? { kind: "quiz2", items: items } : null;
    },
    people: function (b, hooks, T) {
      var src = arr(b.items || b.people);
      if (!src.length && has(b.name)) src = [b];
      var items = src.map(function (x) {
        if (!isObj(x) || !has(x.name || x.h)) return null;
        var it = { name: T.str(x.name || x.h) };
        if (has(x.years || x.when)) it.years = T.str(x.years || x.when);
        if (has(x.feat || x.t)) it.feat = T.str(x.feat || x.t);
        if (x.image) { var p = T.cleanPic(x.image, hooks); if (p) it.image = p; }
        return it;
      }).filter(Boolean).slice(0, LIMIT.people.max);
      return items.length ? { kind: "people", items: items } : null;
    }
  };

  /* ---------- 자료에서 읽어 내기 ---------- */
  /* 화면에 보이는 글(되풀이 찾기 · 글자 수 세기). add(구실, 글, 경로) */
  function texts(b, p, add) {
    if (b.kind === "gallery") arr(b.items).forEach(function (it, j) { add("caption", it.cap, p + "items." + j + ".cap"); });
    else if (b.kind === "choice") { add("item", b.q, p + "q"); arr(b.options).forEach(function (it, j) { add("head", it.h, p + "options." + j + ".h"); add("item", it.t, p + "options." + j + ".t"); }); }
    else if (b.kind === "sources") { ["left", "right"].forEach(function (k) { add("head", b[k].label, p + k + ".label"); add("cell", b[k].t, p + k + ".t"); }); add("item", b.q, p + "q"); }
    else if (b.kind === "lanes") {
      add("head", b.top, p + "top"); add("head", b.bottom, p + "bottom");
      arr(b.cols).forEach(function (c, j) { add("label", c.when, p + "cols." + j + ".when"); add("cell", c.top, p + "cols." + j + ".top"); add("cell", c.bottom, p + "cols." + j + ".bottom"); });
    }
    else if (b.kind === "quiz2") arr(b.items).forEach(function (it, j) { add("item", it.q, p + "items." + j + ".q"); arr(it.options).forEach(function (t, k) { add("option", t, p + "items." + j + ".options." + k); }); });
    else if (b.kind === "people") arr(b.items).forEach(function (it, j) { add("head", it.name, p + "items." + j + ".name"); add("label", it.years, p + "items." + j + ".years"); add("item", it.feat, p + "items." + j + ".feat"); });
  }
  /* 남는 높이를 받는가(그림이 든 요소). 이 파일의 요소가 아니면 null */
  function isFill(b) {
    if (KINDS.indexOf(b.kind) < 0) return null;
    return b.kind === "gallery" || b.kind === "people";
  }
  /* 하나씩 나타나는 항목 수(each) */
  function eachCount(b) {
    if (b.kind === "choice") return arr(b.options).length;
    if (b.kind === "lanes") return arr(b.cols).length;
    if (b.kind === "gallery" || b.kind === "people") return arr(b.items).length;
    return 0;
  }
  /* 요소가 가진 그림(그림 채우기가 고친다: 같은 객체를 돌려준다) */
  function pics(b) {
    if (!b || (b.kind !== "gallery" && b.kind !== "people")) return [];
    return arr(b.items).map(function (it) { return it && it.image; }).filter(Boolean);
  }
  /* 학생용 사본: 정답·해설·"실제로는"·예상 답을 지운 새 요소 */
  function student(b) {
    if (!b) return b;
    if (b.kind === "quiz2") return Object.assign({}, b, { items: arr(b.items).map(function (it) { return Object.assign({}, it, { answer: -1, explain: "" }); }) });
    if (b.kind === "choice" && b.actual) return Object.assign({}, b, { actual: "" });
    if (b.kind === "sources" && b.a) return Object.assign({}, b, { a: "" });
    return b;
  }
  /* 고정 틀로 바꾸기(자유 편성이 끝내 맞지 않을 때). 돌려주는 값 { out(장면 칸), image(선택), note(화면에서 빠져 메모로 가는 글) } 또는 null.
     글은 잃지 않는다: 틀에 자리가 없는 글은 note 로 넘긴다 */
  function toFixed(blocks) {
    var b = arr(blocks).filter(function (x) { return KINDS.indexOf(x.kind) >= 0; })[0];
    if (!b) return null;
    var noCrop = function (im) { if (!im) return null; var o = Object.assign({}, im); delete o.crop; return o; };
    if (b.kind === "quiz2") {
      var q1 = b.items[0], q2 = b.items[1];
      return { out: { type: "quiz", q: q1.q, options: q1.options, answer: q1.answer, explain: q1.explain || "" },
        note: "둘째 문제: " + q2.q + " (" + q2.options.join(" / ") + ")" + (q2.answer >= 0 ? " 정답 " + (q2.answer + 1) + "번" : "") + (q2.explain ? " · " + q2.explain : "") };
    }
    if (b.kind === "choice") {
      var res = { out: { type: "cards", cards: b.options.map(function (it, i) { return { h: CHOICE_KEYS[i] + (it.h ? " " + it.h : ""), t: it.t || "" }; }) } };
      if (b.q) res.out.lead = b.q;
      if (b.actual) res.note = "실제로는: " + b.actual;
      return res;
    }
    if (b.kind === "sources") {
      var col = function (s, i) { return { h: "(" + DOC_KEYS[i] + ")" + (s.label ? " " + s.label : ""), items: [s.t].concat(s.from ? [s.from] : []) }; };
      var r2 = { out: { type: "compare", left: col(b.left, 0), right: col(b.right, 1), vs: "" } };
      if (b.q) r2.note = "물음: " + b.q + (b.a ? " → " + b.a : "");
      return r2;
    }
    if (b.kind === "lanes") return { out: { type: "table", cols: ["때", b.top, b.bottom], rows: b.cols.map(function (c) { return [c.when, c.top || "", c.bottom || ""]; }) } };
    if (b.kind === "people") {
      var first = b.items.filter(function (it) { return it.image && it.image.src; })[0];
      return { out: { type: "cards", cards: b.items.map(function (it) { return { h: it.name, t: [it.years, it.feat].filter(Boolean).join(" · ") }; }) }, image: first ? noCrop(first.image) : null };
    }
    var shown = b.items.filter(function (it) { return it.image && it.image.src; })[0];
    return { out: { type: "content", items: b.items.map(function (it) { return it.cap; }).filter(Boolean) }, image: shown ? noCrop(shown.image) : null };
  }
  /* 화면 없이 높이 어림(장면 px). w = 요소 폭, lines(글, 폭, 글자 크기) = 줄 수, T = 글자 단계 */
  function height(b, w, lines, T) {
    if (b.kind === "gallery") return 240 + 46;
    if (b.kind === "people") return 300;
    if (b.kind === "choice") {
      var n = b.options.length, cw = (w - 40 * (n - 1)) / n - 64;
      /* 카드: 안쪽 여백 40 + 글자 표·갈래 이름·세기 단추 한 줄 52 + 한 구절(카드 폭을 다 쓴다) */
      var one = Math.max.apply(null, b.options.map(function (it) { return 40 + 52 + (it.t ? 8 + lines(it.t, cw, T.small) * 42 : 0); }));
      return (b.q ? lines(b.q, w, T.lead) * 60 + 24 : 0) + one + (b.actual ? 24 + 42 + 76 : 0);
    }
    if (b.kind === "sources") {
      var dw = (w - 104) / 2 - 80;
      var doc = Math.max.apply(null, [b.left, b.right].map(function (s) { return 40 + lines(s.t, dw, T.small) * 48 + (s.from ? 42 : 0); }));
      return 44 + doc + (b.q ? 24 + lines(b.q, w, T.lead) * 60 + (b.a ? 88 : 0) : 0);
    }
    if (b.kind === "lanes") {
      var lw = (w - 150) / b.cols.length - 56;
      var row = function (k) { return Math.max.apply(null, b.cols.map(function (c) { return c[k] ? lines(c[k], lw, T.small) * 42 + 36 : 0; })); };
      return row("top") + row("bottom") + 64 + 2 * 28;
    }
    if (b.kind === "quiz2") {
      var qw = (w - 40) / 2;
      return Math.max.apply(null, b.items.map(function (it) { return lines(it.q, qw - 64, T.body) * 50 + 24 + it.options.length * 88 - 16 + (it.explain ? 88 : 0); }));
    }
    return 0;
  }

  /* ---------- 그리기 ---------- */
  /* 채움 줄의 최소 높이(장면 px) */
  var MIN_H = { gallery: 240, people: 280 };
  function DF() { return g.DeckFree || {}; }
  function hasSrc(img) { return !!(img && typeof img === "object" && img.src); }
  function picInner(img) { var f = DF().picInner; return f ? f(img) : '<img src="' + esc(img.src) + '" alt="' + esc(img.alt || "") + '">'; }
  /* 얼굴 그림 자리(그림이 아직 없을 때): 머리와 어깨의 윤곽. 색은 템플릿 변수 */
  var FACE = '<svg class="fz-face" viewBox="0 0 120 160" aria-hidden="true"><circle cx="60" cy="58" r="30"/><path d="M8 160c0-34 22-56 52-56s52 22 52 56z"/></svg>';
  var VS = '<svg class="fz-src-vs" viewBox="0 0 64 64" aria-hidden="true"><path d="M10 24h40M38 12l12 12-12 12M54 42H14M26 30 14 42l12 12"/></svg>';

  var R = {};

  /* 그림 여러 장 묶음: 한 줄에 같은 높이로. 폭은 그림마다 제 가로세로 비대로 나눠 가진다(settle 이 실제 크기를 읽어 맞춘다) — 잘리는 그림이 없다 */
  R.gallery = function (c, b, p) {
    var items = arr(b.items), shown = items.filter(function (it) { return hasSrc(it.image) || c.edit; });
    if (!shown.length) return "";
    return '<div class="fz-gal n' + shown.length + '">' + items.map(function (it, i) {
      var q = p + "items." + i + ".", img = it.image || {};
      if (!hasSrc(img) && !c.edit) return "";
      var cap = '<figcaption><b class="fz-gal-n">' + (i + 1) + "</b>" + c.t("span", q + "cap", it.cap, "", "그림 설명") + "</figcaption>";
      if (!hasSrc(img)) return '<figure class="ph ph-empty fz-gal-i" data-img="' + q + 'image" data-pic="' + q + 'image"><div class="ph-box"><b>그림 자리</b><span>' + esc(img.alt || "누르면 그림을 넣을 수 있어요") + "</span></div>" + cap + "</figure>";
      return "<figure " + c.fzItem(i, "ph fz-gal-i" + (img.crop ? " fz-cropped" : "")) + ' data-pic="' + q + 'image">' + picInner(img) + cap + "</figure>";
    }).join("") + "</div>";
  };

  /* 선택 장면: 상황·물음 → 갈래 카드(A·B·C) → 손 든 수 세기 단추 → "실제로는"(눌러서 여는 답: player.js 의 [data-a]) */
  R.choice = function (c, b, p) {
    var opts = arr(b.options), tally = b.tally !== false && !c.edit && !c.student;
    var q = b.q || c.edit ? c.t("p", p + "q", b.q, "qtitle fz-ch-q", "상황과 물음 (예: 그때 나라면 어떻게 했을까?)") : "";
    var cards = opts.map(function (it, i) {
      var path = p + "options." + i + ".";
      var count = tally ? '<button type="button" class="fz-tally" data-n="0" title="손 든 수: 누르면 한 명 늘고, Shift를 누른 채 누르면 한 명 줄어요" aria-label="' + CHOICE_KEYS[i] + '를 고른 학생 수. 누르면 한 명 늘고, Shift를 누른 채 누르면 한 명 줄어요">' +
        '<i class="fz-tally-bar"></i><b class="fz-tally-n">0</b><span>명</span></button>' : "";
      return "<div " + c.fzItem(i, "card fz-ch") + '><i class="fz-ch-k">' + CHOICE_KEYS[i] + '</i><span class="fr">' + c.t("b", path + "h", it.h, "", "갈래 이름") + c.t("span", path + "t", it.t, "", "한 구절") + "</span>" + count + "</div>";
    }).join("");
    var actual = "";
    if (c.edit) actual = c.t("p", p + "actual", b.actual, "q-ans fz-actual-edit", "실제로는 … (발표 때 누르면 나타남, 선택)");
    else if (b.actual && !c.student) actual = '<div class="qwrap fz-actual" data-a="' + esc(b.actual) + '"><p class="fz-actual-q">' + ACTUAL_ASK + "</p></div>";
    return q + '<div class="fz-ch-row n' + opts.length + '">' + cards + "</div>" + actual;
  };

  /* 두 사료 나란히: 템플릿의 상자(.box) 두 장에 원문 글꼴(.doc-text) + 사이의 견줌 표시 + 물음. 달라진 곳은 원문에 ==형광펜== 으로 표시한다 */
  R.sources = function (c, b, p) {
    function doc(k, i) {
      var s = b[k] || {}, q = p + k + ".";
      var label = s.label || c.edit ? c.t("span", q + "label", s.label, "", "자료 이름") : "";
      var from = s.from || c.edit ? c.t("p", q + "from", s.from, "doc-from", "출처 (선택)") : "";
      return '<div class="box fz-doc"><span class="fz-doc-kind"><b>(' + DOC_KEYS[i] + ")</b>" + label + "</span>" + c.t("div", q + "t", s.t, "doc-text", "원문 (자료 그대로)") + from + "</div>";
    }
    var ask = "";
    if (b.q || c.edit) {
      var a = b.a && !c.student ? ' data-a="' + esc(b.a) + '"' : "";
      ask = '<div class="qwrap fz-src-q"' + a + ">" + c.t("p", p + "q", b.q, "q", "두 자료를 견주는 물음") + "</div>" + (c.edit ? c.t("p", p + "a", b.a, "q-ans", "예상 답 (발표 때 누르면 나타남)") : "");
    }
    return '<div class="fz-src2">' + doc("left", 0) + VS + doc("right", 1) + "</div>" + ask;
  };

  /* 두 줄 연표: 가운데 시간 축(때 꼬리표), 위 줄과 아래 줄의 사건이 같은 때끼리 세로로 맞는다. 줄 이름은 왼쪽에 */
  R.lanes = function (c, b, p) {
    var cols = arr(b.cols), n = cols.length;
    function cell(lane, col, i) {
      var v = col[lane], path = p + "cols." + i + "." + lane;
      if (!v && !c.edit) return "<div " + c.fzItem(i, "fz-ln-c " + lane + " none") + ' style="grid-column:' + (i + 2) + '"></div>';
      return "<div " + c.fzItem(i, "fz-ln-c " + lane) + ' style="grid-column:' + (i + 2) + '"><div class="box fz-node">' + c.t("span", path, v, "", lane === "top" ? "위 줄 사건" : "아래 줄 사건") + "</div></div>";
    }
    var top = cols.map(function (col, i) { return cell("top", col, i); }).join("");
    var bottom = cols.map(function (col, i) { return cell("bottom", col, i); }).join("");
    var axis = cols.map(function (col, i) { return "<div " + c.fzItem(i, "fz-ln-when") + ' style="grid-column:' + (i + 2) + '">' + c.t("b", p + "cols." + i + ".when", col.when, "", "때") + "</div>"; }).join("");
    return '<div class="fz-ln n' + n + '" style="--fz-n:' + n + '">' +
      c.t("b", p + "top", b.top, "fz-ln-name top", "위 줄 이름") + top +
      '<i class="fz-ln-axis" aria-hidden="true"></i>' + axis +
      c.t("b", p + "bottom", b.bottom, "fz-ln-name bottom", "아래 줄 이름") + bottom + "</div>";
  };

  /* 확인 문제 두 개: 엔진의 확인 문제 부품(.quiz · .opt)을 두 칸에. 문항마다 제 정답 표시와 해설 한 줄 자리를 가진다 */
  R.quiz2 = function (c, b, p) {
    var CP = g.DeckCompose, RL = g.DeckRules && g.DeckRules.OTHER_LIMITS;
    return '<div class="fz-q2">' + arr(b.items).map(function (it, k) {
      var q = p + "items." + k + ".", ans = c.student ? -1 : +it.answer, opts = arr(it.options);
      var ex = CP && CP.explainLine ? CP.explainLine(it.explain, opts, ans, RL && RL.explainChars) : { line: String(it.explain || ""), more: false };
      return '<div class="fz-q2-col"><div class="fz-q2-head"><i class="fz-q2-n">' + (k + 1) + "</i>" + c.t("p", q + "q", it.q, "qtitle", "문제 " + (k + 1)) + "</div>" +
        '<div class="quiz n' + opts.length + '" data-answer="' + ans + '" data-exp="' + (c.student ? "" : esc(ex.line)) + '">' + opts.map(function (o, i) {
          return '<button type="button" class="opt' + (c.edit && i === ans ? " ans" : "") + '" data-i="' + i + '"><i>' + "①②③④"[i] + "</i>" + c.t("span", q + "options." + i, o) + "</button>";
        }).join("") + (c.edit ? c.t("div", q + "explain", it.explain, "exp edit", "해설 한 줄") : "") + "</div></div>";
    }).join("") + "</div>";
  };

  /* 인물 카드: 얼굴 그림 자리 + 이름 · 연도 · 한 줄 업적. 한두 명은 그림이 옆에, 세 명이거나 좁은 칸이면 그림이 위에 */
  R.people = function (c, b, p) {
    var items = arr(b.items);
    return '<div class="fz-pp n' + items.length + '">' + items.map(function (it, i) {
      var q = p + "items." + i + ".", img = it.image || {};
      var face = hasSrc(img) ? picInner(img) : FACE + (c.edit ? '<span class="fz-face-tip">얼굴 그림 자리</span>' : "");
      var years = it.years || c.edit ? c.t("em", q + "years", it.years, "fz-pp-years", "연도") : "";
      var feat = it.feat || c.edit ? c.t("span", q + "feat", it.feat, "fz-pp-feat", "한 줄 업적") : "";
      return "<div " + c.fzItem(i, "card fz-person") + '><div class="fz-pp-pic' + (hasSrc(img) ? "" : " none") + '" data-pic="' + q + 'image"' + (c.edit ? ' data-img="' + q + 'image"' : "") + ">" + face + "</div>" +
        '<span class="fr">' + c.t("b", q + "name", it.name, "", "이름") + years + feat + "</span></div>";
    }).join("") + "</div>";
  };

  /* ---------- 맞추기 (free.js settle 이 부른다) ---------- */
  var GAL_DEFAULT_RATIO = 4 / 3, GAL_MIN_W = 150;
  function galleryReset(slideEl) {
    [].forEach.call(slideEl.querySelectorAll(".fz-gal"), function (box) {
      box.classList.remove("fz-gal-fit");
      [].forEach.call(box.children, function (fig) { fig.style.width = ""; var m = fig.querySelector(":scope > img:not(.fz-probe), :scope > svg.fz-crop, :scope > .ph-box"); if (m) m.style.height = ""; });
    });
  }
  /* 그림의 가로세로 비(잘라 쓰는 그림은 잘린 부분의 비). 아직 읽지 못했으면 0 */
  function ratioOf(fig) {
    var svg = fig.querySelector(":scope > svg.fz-crop"), im = fig.querySelector(":scope > img.fz-probe, :scope > img");
    if (!im || !im.naturalWidth || !im.naturalHeight) return 0;
    var r = im.naturalWidth / im.naturalHeight;
    if (svg && svg.dataset.crop) { var cr = svg.dataset.crop.split(",").map(Number); if (cr[2] > 0 && cr[3] > 0) r = r * cr[2] / cr[3]; }
    return r;
  }
  /* 같은 높이로 맞추기: 높이 h = min(줄 높이 − 설명 줄, (폭 − 사이) ÷ 비의 합). 그림 폭 = h × 비 */
  function galleryFit(slideEl) {
    [].forEach.call(slideEl.querySelectorAll(".fz-gal"), function (box) {
      var figs = [].filter.call(box.children, function (f) { return f.offsetWidth; });
      if (!figs.length || !box.clientHeight) return;
      var ratios = figs.map(function (f) { return ratioOf(f) || GAL_DEFAULT_RATIO; });
      var gap = parseFloat(getComputedStyle(box).columnGap) || 0, W = box.clientWidth - gap * (figs.length - 1);
      var sum = ratios.reduce(function (a, r) { return a + r; }, 0), H = box.clientHeight;
      var capOf = function () { return figs.reduce(function (m, f) { var cap = f.querySelector(":scope > figcaption"); return Math.max(m, cap ? cap.offsetHeight + (parseFloat(getComputedStyle(cap).marginTop) || 0) : 0); }, 0); };
      /* 폭을 정하면 좁은 그림의 설명이 두 줄로 꺾여 높이가 달라진다: 설명 높이를 다시 재어 한 번 더 맞춘다 */
      for (var pass = 0, capH = capOf(); pass < 3; pass++) {
        var h = Math.floor(Math.min(H - capH, W / sum));
        if (h < 60) return;
        /* 좁고 긴 그림도 설명 줄이 읽히게 최소 폭을 준다: 그만큼 높이를 다시 낮춘다 */
        var need = ratios.reduce(function (a, r) { return a + Math.max(GAL_MIN_W, h * r); }, 0);
        if (need > W) h = Math.floor(h * W / need);
        box.classList.add("fz-gal-fit");
        figs.forEach(function (f, i) {
          var media = f.querySelector(":scope > img:not(.fz-probe), :scope > svg.fz-crop, :scope > .ph-box");
          f.style.width = Math.max(GAL_MIN_W, Math.floor(h * ratios[i])) + "px";
          if (media) media.style.height = Math.min(h, Math.floor(Math.max(GAL_MIN_W, h * ratios[i]) / ratios[i])) + "px";
        });
        var now = capOf();
        if (now <= capH) break;
        capH = now;
      }
    });
  }
  /* phase "reset": 재기 전에 직접 준 크기를 걷는다 · "fit": 격자가 정해진 뒤 그림 줄을 맞춘다 */
  function settle(slideEl, phase) {
    if (phase === "reset") galleryReset(slideEl);
    else galleryFit(slideEl);
  }

  /* ---------- 손 든 수 세기 (선택 장면) ----------
     누르면 +1, Shift 를 누른 채 누르거나 오른쪽 단추로 누르면 −1. 막대는 같은 묶음에서 가장 많은 갈래를 기준으로 자란다.
     센 수는 발표하는 동안만 화면에 있고 덱에 저장하지 않는다 */
  function tallyPaint(group) {
    var btns = [].slice.call(group.querySelectorAll(".fz-tally"));
    var max = btns.reduce(function (m, x) { return Math.max(m, +x.dataset.n || 0); }, 0);
    btns.forEach(function (x) {
      var n = +x.dataset.n || 0;
      x.querySelector(".fz-tally-n").textContent = String(n);
      x.style.setProperty("--v", max ? String(n / max) : "0");
      x.classList.toggle("top", n > 0 && n === max);
    });
  }
  function tallyStep(btn, by) {
    btn.dataset.n = String(Math.max(0, Math.min(99, (+btn.dataset.n || 0) + by)));
    var group = btn.closest(".fz-ch-row");
    if (group) tallyPaint(group);
  }
  if (typeof document !== "undefined" && document.addEventListener && !g.__fzTallyWired) {
    g.__fzTallyWired = true;
    document.addEventListener("click", function (e) {
      var btn = e.target && e.target.closest ? e.target.closest(".fz-tally") : null;
      if (btn && !btn.disabled) tallyStep(btn, e.shiftKey ? -1 : 1);
    });
    document.addEventListener("contextmenu", function (e) {
      var btn = e.target && e.target.closest ? e.target.closest(".fz-tally") : null;
      if (btn && !btn.disabled) { e.preventDefault(); tallyStep(btn, -1); }
    });
  }

  var API = {
    KINDS: KINDS, ALIAS: ALIAS, LIMIT: LIMIT, CLEAN: CLEAN, ACTUAL_ASK: ACTUAL_ASK,
    texts: texts, isFill: isFill, eachCount: eachCount, pics: pics, student: student, toFixed: toFixed, height: height, plainLen: plainLen,
    render: R, MIN_H: MIN_H, settle: settle
  };
  g.DeckFreeLesson = API;
  if (typeof module !== "undefined" && module.exports) module.exports = API;
})(typeof window !== "undefined" ? window : globalThis);

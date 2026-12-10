/* 자유 편성 장면의 자료 모델 (화면 없이 도는 순수 계산: 엔진·서버·검사기가 함께 쓴다).
   설계: docs/Teachpod_자유편성_설계.md

   장면 = { type:"free", eyebrow, title, src, key, notes, …, blocks:[요소] }
   요소 = { kind, at:{c,w,r,h}(12열 격자 칸: c 시작 열 1~12 · w 열 수 · r 시작 줄 · h 줄 수), step(공개 순서), each(낱개 공개), … 종류별 칸 }
   AI는 '무엇을 어디에'만 정한다. 색·글꼴·테두리 같은 겉은 적을 자리가 없다(템플릿이 입힌다).

   여기서 하는 일: 모양 다듬기(normalize) · 격자 자리 잡기(place) · 줄 높이 종류(rowsOf) · 글 덩이 뽑기(textsOf) ·
   규칙 고침(fixByIssues) · 장면 나누기(splitScene) · 고정 틀로 바꾸기(toFixed).
   모든 함수는 받은 객체를 바꾸지 않고 새 객체를 돌려준다. */
(function (g) {
  "use strict";

  var COLS = 12;
  var MAX = { blocks: 6, rows: 4, rowSpan: 3, text: 300 };
  var KINDS = ["text", "pic", "cards", "diagram", "quiz", "steps", "strip", "sim", "map"];
  var SHAPES = ["hub", "route", "tree", "venn", "cause", "matrix", "pie", "dial"];
  var ROLES = ["lead", "body", "question", "example", "tip", "note"];
  /* 요소의 등장 방식 이름(render.js 의 FX 와 같은 값. 기본인 rise 는 적지 않는다) */
  var FXS = ["fade", "left", "right", "down", "pop", "zoom", "blur", "wipe", "flip", "bounce"];
  /* 요소마다 항목 수 범위와 글자 수 권장(지시문·검사에 쓴다. 다듬기는 개수만 자르고 글은 자르지 않는다) */
  var LIMIT = {
    text: { h: 16, lead: 40, body: 90, question: 44, example: 60, tip: 30, note: 40, items: 4, item: 40 },
    cards: { min: 2, max: 4, h: 12, t: 22, tip: 22 },
    route: { min: 2, max: 5, h: 10, t: 18, ex: 32 },
    hub: { min: 3, max: 6, center: 10, h: 10, t: 18 },
    tree: { min: 2, max: 4, root: 12, h: 10, items: 3, item: 14 },
    venn: { h: 8, items: 3, item: 8 },
    cause: { items: 3, item: 16, result: 16 },
    matrix: { cols: 5, rows: 5, cell: 16 },
    pie: { min: 2, max: 6, label: 8 },
    dial: { min: 1, max: 4, label: 8 },
    quiz: { q: 60, min: 2, max: 5, option: 28, explain: 40 },
    steps: { min: 1, max: 5, t: 36, who: 12 },
    strip: { min: 1, max: 3, label: 6, t: 30 }
  };
  /* 남는 높이를 받아 커지는 요소(그림·도식·활동 단계). 그 밖은 내용 높이만큼만 차지한다 */
  var FILL_SHAPES = ["hub", "venn", "pie", "dial", "tree"];
  /* 수업 장치 요소(그림 여러 장·선택 장면·두 사료·두 줄 연표·문제 두 개·인물 카드)는 free-lesson.js 가 맡는다: 여기서는 종류·한도·다듬기를 끼워 넣기만 한다.
     화면에서는 free-lesson.js 를 이 파일보다 먼저 읽고, 서버에서는 여기서 require 한다. 없으면 기본 요소만으로 돈다 */
  var X = g.DeckFreeLesson || (typeof module !== "undefined" && module.exports && typeof require === "function" ? require("./free-lesson.js") : null);
  if (X) { KINDS = KINDS.concat(X.KINDS); LIMIT = Object.assign({}, LIMIT, X.LIMIT); }
  var CONT = "(계속)";
  var NOTE_TAG = "[편성]";

  function arr(v) { return Array.isArray(v) ? v : []; }
  function isObj(v) { return !!v && typeof v === "object" && !Array.isArray(v); }
  function str(v) { return v == null ? "" : String(v).slice(0, MAX.text); }
  function int(v, lo, hi) { var n = Math.round(+v); return isFinite(n) ? Math.max(lo, Math.min(hi, n)) : null; }
  function plainLen(v) { return String(v == null ? "" : v).replace(/\{\{[^|]*\|([\s\S]+?)\}\}/g, "$1").replace(/[*=~`]/g, "").trim().length; }
  function addNote(s, line) { var o = Object.assign({}, s); o.notes = (str(s.notes) ? String(s.notes) + "\n" : "") + NOTE_TAG + " " + line; return o; }

  /* ---------- 모양 다듬기 ---------- */
  /* 그림 칸: 정해진 칸만 남긴다. crop = [x, y, w, h] (그림의 백분율: 그림 한 장에서 필요한 부분만 잘라 쓴다) */
  function cleanCrop(v) {
    var a = arr(v).map(function (x) { return +x; });
    if (a.length !== 4 || a.some(function (x) { return !isFinite(x); })) return null;
    var x = Math.max(0, Math.min(95, a[0])), y = Math.max(0, Math.min(95, a[1]));
    var w = Math.max(5, Math.min(100 - x, a[2])), h = Math.max(5, Math.min(100 - y, a[3]));
    return w >= 99.5 && h >= 99.5 ? null : [x, y, w, h];
  }
  function cleanPic(img, hooks) {
    if (typeof img === "string") img = { alt: img };
    if (!isObj(img)) return null;
    var base = hooks && hooks.image ? hooks.image(img) : img;
    if (!isObj(base)) return null;
    var out = {};
    ["src", "alt", "caption", "ref", "query"].forEach(function (k) { if (base[k] != null && base[k] !== "") out[k] = str(base[k]); });
    /* 그림 주소는 앱이 저장한 것(/uploads/)과 그림 data 주소만 남긴다. 서버는 hooks.image 가 같은 일을 하지만,
       훅 없이 다듬는 길(편집기 · 규칙 고침)에서도 바깥 주소가 남지 않게 한다(코드 검토 화면 L1) */
    if (out.src && !/^(\/uploads\/|data:image\/)/.test(out.src)) delete out.src;
    ["draw", "ai", "web"].forEach(function (k) { if (base[k] === true || base[k] === "true") out[k] = true; });
    /* 앱이 그림을 채운 뒤 적어 둔 값은 다시 다듬어도 지킨다(품질 고리가 장면을 고칠 때마다 normalize 를 거친다):
       ai = 그린 AI 이름(전체가 보이게 그리는 표시이기도 하다) · 출처 정보(origin · web · page · from) · 그림 크기(w · h) · 영어 검색어.
       예전에는 true 만 남겨, 고침이 한 번이라도 걸린 장면의 AI 그림이 '사진'으로 바뀌어 가장자리가 잘렸다 */
    if (typeof base.ai === "string" && base.ai.trim()) out.ai = str(base.ai).slice(0, 40);
    if (base.queryEn != null && base.queryEn !== "") out.queryEn = str(base.queryEn);
    if (out.src) ["origin", "web", "page", "from", "w", "h"].forEach(function (k) {
      var v = base[k];
      if (out[k] == null && v != null && v !== "" && (typeof v !== "object" || isObj(v))) out[k] = typeof v === "string" ? str(v) : v;
    });
    var crop = cleanCrop(base.crop);
    if (crop) out.crop = crop;
    return Object.keys(out).length ? out : null;
  }
  function strList(v, max) { return arr(v).map(function (x) { return isObj(x) ? str(x.t || x.h || "") : str(x); }).filter(function (x) { return x.trim(); }).slice(0, max); }
  function objList(v, max, keys, hooks, withPic) {
    return arr(v).map(function (x) {
      if (typeof x === "string") x = { h: x };
      if (!isObj(x)) return null;
      var o = {};
      keys.forEach(function (k) { if (x[k] != null && String(x[k]).trim()) o[k] = str(x[k]); });
      if (withPic && x.image) { var p = cleanPic(x.image, hooks); if (p) o.image = p; }
      return Object.keys(o).length ? o : null;
    }).filter(Boolean).slice(0, max);
  }

  var CLEAN = {
    text: function (b) {
      var o = { kind: "text", role: ROLES.indexOf(b.role) >= 0 ? b.role : "body" };
      if (b.h != null && String(b.h).trim()) o.h = str(b.h);
      if (b.t != null && String(b.t).trim()) o.t = str(b.t);
      var items = strList(b.items, 6);
      if (items.length) o.items = items;
      if (o.role === "question" && b.a != null && String(b.a).trim()) o.a = str(b.a);
      return o.t || o.h || o.items ? o : null;
    },
    pic: function (b, hooks) {
      var img = cleanPic(b.image || (b.src ? { src: b.src, alt: b.alt, caption: b.caption, crop: b.crop } : null), hooks);
      if (!img) return null;
      var o = { kind: "pic", image: img };
      if (b.fit === "cover" || b.fit === "contain") o.fit = b.fit;
      return o;
    },
    cards: function (b, hooks) {
      var items = objList(b.items || b.cards, 6, ["h", "t", "tip"], hooks, true);
      if (!items.length) return null;
      var o = { kind: "cards", items: items };
      var cols = int(b.cols, 1, 4);
      if (cols) o.cols = cols;
      return o;
    },
    diagram: function (b, hooks) {
      var shape = b.shape === "flow" ? "route" : b.shape === "compare" || b.shape === "table" ? "matrix" : b.shape === "timer" ? "dial" : b.shape;
      /* 순환은 움직이는 그림(cycle)이 맡는다: 같은 것을 두 가지로 만들지 않는다 */
      if (shape === "cycle") {
        var st = arr(b.steps).map(function (x) { return isObj(x) ? str(x.h) : str(x); }).filter(Boolean).slice(0, 6);
        return st.length >= 3 ? CLEAN.sim({ sim: { kind: "cycle", cfg: { steps: st.join("\n"), center: str(b.center).slice(0, 8) }, clear: true } }, hooks) : null;
      }
      if (SHAPES.indexOf(shape) < 0) return null;
      var o = { kind: "diagram", shape: shape };
      if (shape === "hub") {
        o.center = str(b.center); o.around = objList(b.around || b.items, LIMIT.hub.max, ["h", "t"]);
        return o.center && o.around.length >= 2 ? o : null;
      }
      if (shape === "route") {
        o.stops = objList(b.stops || b.steps || b.items, LIMIT.route.max, ["h", "t", "ex"]);
        if (b.exLabel != null && String(b.exLabel).trim()) o.exLabel = str(b.exLabel).slice(0, 8);
        return o.stops.length >= 2 ? o : null;
      }
      if (shape === "tree") {
        o.root = str(b.root);
        o.branches = arr(b.branches || b.children).map(function (x) {
          if (typeof x === "string") x = { h: x };
          if (!isObj(x) || !String(x.h || "").trim()) return null;
          var br = { h: str(x.h) }, it = strList(x.items, LIMIT.tree.items);
          if (it.length) br.items = it;
          return br;
        }).filter(Boolean).slice(0, LIMIT.tree.max);
        return o.root && o.branches.length >= 2 ? o : null;
      }
      if (shape === "venn") {
        var side = function (x) { x = isObj(x) ? x : {}; return { h: str(x.h), items: strList(x.items, LIMIT.venn.items) }; };
        o.left = side(b.left); o.right = side(b.right); o.both = strList(b.both, LIMIT.venn.items);
        return o.left.h && o.right.h ? o : null;
      }
      if (shape === "cause") {
        o.causes = strList(b.causes, LIMIT.cause.items); o.result = str(b.result);
        var eff = strList(b.effects, LIMIT.cause.items);
        if (eff.length) o.effects = eff;
        return o.causes.length && o.result ? o : null;
      }
      if (shape === "matrix") {
        o.cols = strList(b.cols, LIMIT.matrix.cols);
        o.rows = arr(b.rows).filter(Array.isArray).slice(0, LIMIT.matrix.rows).map(function (r) { return o.cols.map(function (_, j) { return str(r[j]); }); });
        var hl = int(b.hl, 1, LIMIT.matrix.rows);
        if (hl) o.hl = hl;
        return o.cols.length >= 2 && o.rows.length ? o : null;
      }
      if (shape === "pie") {
        o.parts = arr(b.parts || b.data).map(function (x) { return isObj(x) && isFinite(+x.value) && +x.value > 0 ? { label: str(x.label), value: +x.value } : null; }).filter(Boolean).slice(0, LIMIT.pie.max);
        if (b.unit != null && String(b.unit).trim()) o.unit = str(b.unit).slice(0, 6);
        if (b.center != null && String(b.center).trim()) o.center = str(b.center).slice(0, 12);
        return o.parts.length >= 2 ? o : null;
      }
      /* dial: 시간 원. parts[{label, min}] 의 합이 가운데 큰 숫자 */
      o.parts = arr(b.parts).map(function (x) { return isObj(x) && +x.min > 0 ? { label: str(x.label), min: Math.min(600, +x.min) } : null; }).filter(Boolean).slice(0, LIMIT.dial.max);
      if (!o.parts.length && +b.total > 0) o.parts = [{ label: "", min: Math.min(600, +b.total) }];
      if (b.timer === false || b.timer === "false") o.timer = false;
      return o.parts.length ? o : null;
    },
    quiz: function (b) {
      var opts = strList(b.options, LIMIT.quiz.max);
      if (opts.length < 2) return null;
      var o = { kind: "quiz", q: str(b.q), options: opts, answer: int(b.answer, -1, opts.length - 1) };
      if (o.answer == null) o.answer = 0;
      if (b.explain != null && String(b.explain).trim()) o.explain = str(b.explain);
      return o;
    },
    steps: function (b) {
      var items = arr(b.items || b.steps).map(function (x) {
        if (typeof x === "string") x = { t: x };
        if (!isObj(x) || !String(x.t || "").trim()) return null;
        var it = { t: str(x.t) };
        if (x.who != null && String(x.who).trim()) it.who = str(x.who);
        return it;
      }).filter(Boolean).slice(0, 8);
      return items.length ? { kind: "steps", items: items } : null;
    },
    strip: function (b) {
      var items = arr(b.items).map(function (x) { return isObj(x) && String(x.t || "").trim() ? { label: str(x.label), t: str(x.t) } : null; }).filter(Boolean).slice(0, LIMIT.strip.max);
      return items.length ? { kind: "strip", items: items } : null;
    },
    sim: function (b, hooks) {
      var sim = hooks && hooks.sim ? hooks.sim(b.sim) : (isObj(b.sim) && /^[a-z]{2,20}$/.test(String(b.sim.kind || "")) ? b.sim : null);
      if (!sim) return null;
      var o = { kind: "sim", sim: sim };
      if (b.caption != null && String(b.caption).trim()) o.caption = str(b.caption);
      return o;
    },
    map: function (b, hooks) {
      var map = hooks && hooks.map ? hooks.map(b.map) : (isObj(b.map) ? b.map : null);
      return map ? { kind: "map", map: map } : null;
    }
  };

  if (X) {
    var TOOLS = { str: str, int: int, strList: strList, cleanPic: cleanPic };
    X.KINDS.forEach(function (k) { CLEAN[k] = function (b, hooks) { return X.CLEAN[k](b, hooks, TOOLS); }; });
  }

  function cleanAt(at) {
    if (!isObj(at)) return null;
    var c = int(at.c, 1, COLS), w = int(at.w, 1, COLS), r = int(at.r, 1, 12), h = int(at.h, 1, MAX.rowSpan);
    if (c == null || w == null) return null;
    if (c + w - 1 > COLS) w = COLS - c + 1;
    return { c: c, w: w, r: r || 1, h: h || 1 };
  }
  function cleanBlock(b, hooks) {
    if (X && isObj(b) && X.ALIAS[b.kind]) b = Object.assign({}, b, { kind: X.ALIAS[b.kind] });
    if (!isObj(b) || KINDS.indexOf(b.kind) < 0) {
      if (isObj(b) && SHAPES.concat(["cycle", "flow"]).indexOf(b.kind) >= 0) b = Object.assign({}, b, { kind: "diagram", shape: b.kind });
      else return null;
    }
    var o = CLEAN[b.kind](b, hooks || null);
    if (!o) return null;
    var at = cleanAt(b.at);
    if (at) o.at = at;
    var step = int(b.step, 1, 12);
    if (step) o.step = step;
    if (b.each === true || b.each === "true") o.each = true;
    /* 등장 방식(편집기의 애니메이션 편집이 적는다): 정해진 이름만 */
    if (FXS.indexOf(b.fx) >= 0) o.fx = b.fx;
    return o;
  }

  /* ---------- 격자 자리 ---------- */
  /* 자리가 없거나 서로 겹치는 요소를 바로잡는다: 자리 없는 요소는 맨 아래 전폭 한 줄, 겹치면 아래로 민다. 빈 줄은 없앤다 */
  function place(blocks) {
    var used = [];   /* used[r][c] = true */
    function free(c, w, r, h) {
      for (var y = r; y < r + h; y++) for (var x = c; x < c + w; x++) if (used[y] && used[y][x]) return false;
      return true;
    }
    function take(c, w, r, h) {
      for (var y = r; y < r + h; y++) { used[y] = used[y] || []; for (var x = c; x < c + w; x++) used[y][x] = true; }
    }
    var out = arr(blocks).map(function (b) {
      var at = cleanAt(b.at), r;
      if (!at) { r = used.length || 1; at = { c: 1, w: COLS, r: r, h: 1 }; }
      r = at.r;
      while (!free(at.c, at.w, r, at.h)) r++;
      take(at.c, at.w, r, at.h);
      return Object.assign({}, b, { at: { c: at.c, w: at.w, r: r, h: at.h } });
    });
    /* 빈 줄 없애기 */
    var rowsUsed = {}, map = {}, k = 0;
    out.forEach(function (b) { for (var y = b.at.r; y < b.at.r + b.at.h; y++) rowsUsed[y] = true; });
    Object.keys(rowsUsed).map(Number).sort(function (a, b) { return a - b; }).forEach(function (y) { map[y] = ++k; });
    return out.map(function (b) {
      var top = map[b.at.r], bottom = map[b.at.r + b.at.h - 1];
      return Object.assign({}, b, { at: { c: b.at.c, w: b.at.w, r: top, h: bottom - top + 1 } });
    });
  }
  function rowCount(blocks) { return arr(blocks).reduce(function (m, b) { return Math.max(m, b.at ? b.at.r + b.at.h - 1 : 1); }, 0); }
  function isFill(b) {
    var ext = X ? X.isFill(b) : null;
    if (ext != null) return ext;
    if (b.kind === "pic" || b.kind === "sim" || b.kind === "map" || b.kind === "steps") return true;
    if (b.kind === "cards") return arr(b.items).some(function (it) { return it && it.image; });
    return b.kind === "diagram" && FILL_SHAPES.indexOf(b.shape) >= 0;
  }
  /* 줄마다 높이 종류: "fill"(남는 높이를 받음) | "auto"(내용만큼). 한 줄짜리 채움 요소가 시작하는 줄이 fill.
     여러 줄에 걸친 채움 요소뿐이면 그 요소의 마지막 줄을 fill 로 본다 */
  function rowsOf(blocks) {
    var n = rowCount(blocks), rows = [];
    for (var i = 0; i < n; i++) rows.push("auto");
    arr(blocks).forEach(function (b) { if (isFill(b) && b.at.h === 1) rows[b.at.r - 1] = "fill"; });
    if (rows.indexOf("fill") < 0) arr(blocks).forEach(function (b) { if (isFill(b)) rows[b.at.r + b.at.h - 2] = "fill"; });
    return rows;
  }

  /* 장면 다듬기. hooks = { image(img), sim(sim), map(map) } — 서버가 그림 주소·움직이는 그림·지명을 확인하는 함수를 넘긴다.
     돌려주는 값 { slide, dropped } — dropped: 모양이 틀려 뺀 요소 수 */
  function normalize(slide, hooks) {
    var src = arr(slide && slide.blocks), dropped = 0;
    var blocks = src.map(function (b) { var o = cleanBlock(b, hooks); if (!o) dropped++; return o; }).filter(Boolean);
    if (blocks.length > MAX.blocks) { dropped += blocks.length - MAX.blocks; blocks = blocks.slice(0, MAX.blocks); }
    var out = Object.assign({}, slide, { type: "free", blocks: place(blocks) });
    return { slide: out, dropped: dropped };
  }

  /* ---------- 글 덩이 ---------- */
  /* 화면에 보이는 글을 구실과 함께 뽑는다(되풀이 찾기 · 글자 수 세기 · 고정 틀로 바꾸기). path 는 편집 경로 */
  function textsOf(slide) {
    var out = [];
    function add(role, text, path) { if (plainLen(text)) out.push({ role: role, text: String(text), path: path, block: /^blocks\.(\d+)\./.test(path) ? +RegExp.$1 : -1 }); }
    add("title", slide.title, "title"); add("key", slide.key, "key");
    arr(slide.blocks).forEach(function (b, i) {
      var p = "blocks." + i + ".";
      if (b.kind === "text") { add("head", b.h, p + "h"); add(b.role === "lead" ? "lead" : "item", b.t, p + "t"); arr(b.items).forEach(function (t, j) { add("item", t, p + "items." + j); }); }
      else if (b.kind === "pic") add("caption", b.image && b.image.caption, p + "image.caption");
      else if (b.kind === "cards") arr(b.items).forEach(function (it, j) { add("head", it.h, p + "items." + j + ".h"); add("item", it.t, p + "items." + j + ".t"); add("note", it.tip, p + "items." + j + ".tip"); });
      else if (b.kind === "quiz") { add("item", b.q, p + "q"); arr(b.options).forEach(function (t, j) { add("option", t, p + "options." + j); }); }
      else if (b.kind === "steps") arr(b.items).forEach(function (it, j) { add("item", it.t, p + "items." + j + ".t"); });
      else if (b.kind === "strip") arr(b.items).forEach(function (it, j) { add("item", it.t, p + "items." + j + ".t"); });
      else if (X && X.KINDS.indexOf(b.kind) >= 0) X.texts(b, p, add);
      else if (b.kind === "diagram") {
        if (b.shape === "hub") { add("head", b.center, p + "center"); arr(b.around).forEach(function (it, j) { add("head", it.h, p + "around." + j + ".h"); add("item", it.t, p + "around." + j + ".t"); }); }
        if (b.shape === "route") arr(b.stops).forEach(function (it, j) { add("head", it.h, p + "stops." + j + ".h"); add("item", it.t, p + "stops." + j + ".t"); add("note", it.ex, p + "stops." + j + ".ex"); });
        if (b.shape === "tree") { add("head", b.root, p + "root"); arr(b.branches).forEach(function (br, j) { add("head", br.h, p + "branches." + j + ".h"); arr(br.items).forEach(function (t, k) { add("item", t, p + "branches." + j + ".items." + k); }); }); }
        if (b.shape === "venn") ["left", "right"].forEach(function (k) { add("head", b[k].h, p + k + ".h"); arr(b[k].items).forEach(function (t, j) { add("item", t, p + k + ".items." + j); }); });
        if (b.shape === "venn") arr(b.both).forEach(function (t, j) { add("item", t, p + "both." + j); });
        if (b.shape === "cause") { arr(b.causes).forEach(function (t, j) { add("item", t, p + "causes." + j); }); add("head", b.result, p + "result"); arr(b.effects).forEach(function (t, j) { add("item", t, p + "effects." + j); }); }
        if (b.shape === "matrix") { arr(b.cols).forEach(function (t, j) { add("head", t, p + "cols." + j); }); arr(b.rows).forEach(function (r, j) { arr(r).forEach(function (t, k) { add("cell", t, p + "rows." + j + "." + k); }); }); }
        if (b.shape === "pie" || b.shape === "dial") arr(b.parts).forEach(function (it, j) { add("label", it.label, p + "parts." + j + ".label"); });
      }
    });
    return out;
  }
  var REPEAT_MIN = 6;
  /* 자리 표시: 자료가 없어 비워 둔 곳에 AI가 적는 '[확인 필요: 무엇]' */
  function isPlaceholder(v) { return /\[\s*확인\s*필요/.test(String(v == null ? "" : v)); }
  function visibleChars(slide) { return textsOf(slide).reduce(function (n, t) { return n + plainLen(t.text); }, 0); }
  /* 같은 말 되풀이: 제목·핵심·이끄는 글·항목 가운데 같은 문장이 두 자리에 있는가. same(a, b) 는 닮음 판단(DeckCompose.sameText) */
  function repeatsOf(slide, same) {
    var C = g.DeckCompose;
    same = same || (C && C.sameText) || function (a, b) { var bare = function (t) { return String(t).replace(/[^\p{L}\p{N}]/gu, ""); }; return bare(a) === bare(b); };
    /* '[확인 필요: …]' 자리 표시는 되풀이로 보지 않는다(실제 AI 평가 M4: 카드 세 장의 자리 표시가 '같은 말'로 지워져 제목만 남았다).
       자리 표시는 '여기를 채워야 한다'는 알림이라 자리마다 있어야 한다. 6자 미만의 짧은 글(이름표·낱말)도 견주지 않는다 */
    var list = textsOf(slide).filter(function (t) { return ["title", "key", "lead", "item", "note", "caption"].indexOf(t.role) >= 0 && plainLen(t.text) >= REPEAT_MIN && !isPlaceholder(t.text); });
    var out = [];
    var exact = function (t) { return String(t).replace(/[\s*=~`]/g, ""); };
    for (var i = 0; i < list.length; i++) for (var j = i + 1; j < list.length; j++) {
      /* 한 요소 안의 항목끼리는 문장 틀이 같아 닮게 마련이다: 글자가 똑같을 때만 되풀이로 본다 */
      var mates = list[i].block >= 0 && list[i].block === list[j].block;
      if (mates ? exact(list[i].text) === exact(list[j].text) : same(list[i].text, list[j].text)) out.push({ a: list[i], b: list[j] });
    }
    return out;
  }

  /* ---------- 경로로 값 바꾸기 (원본을 바꾸지 않는다) ---------- */
  function setPath(obj, path, val) {
    var keys = String(path).split(".");
    function walk(cur, i) {
      var k = keys[i], copy = Array.isArray(cur) ? cur.slice() : Object.assign({}, cur);
      if (i === keys.length - 1) { if (val === undefined) { if (Array.isArray(copy)) copy.splice(+k, 1); else delete copy[k]; } else copy[k] = val; }
      else copy[k] = walk(cur[k] == null ? {} : cur[k], i + 1);
      return copy;
    }
    return walk(obj, 0);
  }

  /* ---------- 장면 나누기 ---------- */
  /* 넘치는 장면을 둘로: 줄이 둘 이상이면 줄 묶음으로, 한 요소에 항목이 많으면 항목으로 나눈다. 못 나누면 null.
     뒤 장면 제목에 (계속)을 붙이고 핵심 띠는 뒤 장면에만 둔다. newId(뒤 장면 id 만들기) */
  var LIST_KEY = { cards: "items", steps: "items" };
  /* 활동 판: 활동 단계(steps)에 시간 원(dial)이나 띠(strip)가 딸린 묶음. 한 장면에서 함께 읽는 한 벌이라 장면을 나눌 때 갈라놓지 않는다
     (실제 AI 평가 M2: 단계는 앞 장, 시간 원과 준비물·결과물 띠는 '(계속)' 장으로 갈라졌다). 묶음이 없으면 빈 목록 */
  function boardOf(blocks) {
    var list = arr(blocks), steps = list.filter(function (x) { return x.kind === "steps"; })[0];
    var parts = list.filter(function (x) { return (x.kind === "diagram" && x.shape === "dial") || x.kind === "strip"; });
    return steps && parts.length ? [steps].concat(parts) : [];
  }
  /* 활동 판의 바른 짜임: 시간 원(4열) + 단계(8열)를 한 줄에, 띠는 그 아래 전폭. 다른 요소는 처음 차례대로 그 윗줄에 전폭으로 */
  function boardLayout(blocks) {
    var board = boardOf(blocks), rest = arr(blocks).filter(function (x) { return board.indexOf(x) < 0; }), r = 0, out = [];
    var dial = board.filter(function (x) { return x.kind === "diagram"; })[0], strip = board.filter(function (x) { return x.kind === "strip"; })[0];
    rest.forEach(function (x) { out.push(Object.assign({}, x, { at: { c: 1, w: COLS, r: ++r, h: 1 } })); });
    r++;
    if (dial) out.push(Object.assign({}, dial, { at: { c: 1, w: 4, r: r, h: 1 } }));
    out.push(Object.assign({}, board[0], { at: { c: dial ? 5 : 1, w: dial ? 8 : COLS, r: r, h: 1 } }));
    if (strip) out.push(Object.assign({}, strip, { at: { c: 1, w: COLS, r: r + 1, h: 1 } }));
    return place(out);
  }
  function splitScene(slide, newId) {
    var blocks = place(arr(slide.blocks)), rows = rowCount(blocks);
    var a = null, b = null;
    /* 활동 판이 있는 장면은 나누지 않는다: 띠를 메모로 덜고(fixByIssues) 그래도 안 되면 다시 짜거나 정해진 틀(activity)로 간다 */
    if (boardOf(blocks).length) return null;
    /* 줄로 나누기는 두 쪽 모두에 주 요소(글이 아닌 요소)가 있을 때만: 발문 한 줄만 남는 장면을 만들지 않는다 */
    var main = function (x) { return x.kind !== "text"; };
    var mainRows = blocks.filter(main).map(function (x) { return x.at.r; }).sort(function (p, q) { return p - q; });
    if (rows >= 2 && mainRows.length >= 2 && mainRows[0] !== mainRows[mainRows.length - 1]) {
      var cut = mainRows[Math.ceil(mainRows.length / 2)] - 1;
      var top = blocks.filter(function (x) { return x.at.r <= cut; }), rest = blocks.filter(function (x) { return x.at.r > cut; });
      if (top.some(main) && rest.some(main)) {
        a = top.map(function (x) { return Object.assign({}, x, { at: Object.assign({}, x.at, { h: Math.min(x.at.h, cut - x.at.r + 1) }) }); });
        b = rest.map(function (x) { return Object.assign({}, x, { at: Object.assign({}, x.at, { r: x.at.r - cut }) }); });
      }
    }
    if (!a) {
      var at = -1;
      blocks.forEach(function (x, i) { var k = x.kind === "diagram" && x.shape === "route" ? "stops" : LIST_KEY[x.kind]; if (at < 0 && k && arr(x[k]).length >= 4) at = i; });
      if (at < 0) return null;
      var blk = blocks[at], key = blk.kind === "diagram" ? "stops" : LIST_KEY[blk.kind], half = Math.ceil(blk[key].length / 2);
      var one = {}, two = {};
      one[key] = blk[key].slice(0, half); two[key] = blk[key].slice(half);
      /* 그 요소보다 아래 줄의 요소(발문·띠)는 뒤 장면으로, 위·옆의 요소는 앞 장면에 둔다 */
      var below = blocks.filter(function (x) { return x.at.r >= blk.at.r + blk.at.h; });
      a = blocks.filter(function (x) { return below.indexOf(x) < 0; }).map(function (x) { return x === blk ? Object.assign({}, x, one) : x; });
      b = [Object.assign({}, blk, two, { at: { c: 1, w: COLS, r: 1, h: 1 } })].concat(below.map(function (x) { return Object.assign({}, x, { at: Object.assign({}, x.at, { r: x.at.r - blk.at.r + 1 }) }); }));
    }
    var first = Object.assign({}, slide, { blocks: place(a) }), second = Object.assign({}, slide, { blocks: place(b) });
    delete first.key;
    second.id = newId ? newId() : String(slide.id || "s") + "b";
    second.title = String(slide.title || "").indexOf(CONT) >= 0 ? slide.title : String(slide.title || "").trim() + " " + CONT;
    second.notes = "[이어짐] 앞 장면에서 이어지는 장면입니다.";
    delete second.anim; delete second.lay;
    return [first, second];
  }

  /* ---------- 고정 틀로 바꾸기 (자유 편성이 끝내 맞지 않을 때의 마지막 길) ---------- */
  function toFixed(slide) {
    var blocks = arr(slide.blocks), base = {};
    ["id", "ch", "notes", "sec", "cat", "eyebrow", "title", "src", "stamp", "key", "intent", "goal", "appendix", "trans"].forEach(function (k) { if (slide[k] != null) base[k] = slide[k]; });
    function find(kind, shape) { return blocks.filter(function (b) { return b.kind === kind && (!shape || b.shape === shape); })[0]; }
    var pic = find("pic"), image = pic ? Object.assign({}, pic.image) : null;
    if (image) delete image.crop;
    var texts = blocks.filter(function (b) { return b.kind === "text"; });
    var lead = texts.filter(function (b) { return b.role === "lead"; })[0];
    var q = texts.filter(function (b) { return b.role === "question"; })[0];
    var out, b, ext = X ? X.toFixed(blocks) : null;
    if (ext) { out = ext.out; if (ext.image && !image) image = ext.image; }
    else if ((b = find("quiz"))) out = { type: "quiz", q: b.q, options: b.options, answer: b.answer, explain: b.explain || "" };
    else if ((b = find("steps"))) {
      var dial = find("diagram", "dial"), strip = find("strip");
      out = { type: "activity", steps: b.items.map(function (it) { return it.who ? it.t + " (" + it.who + ")" : it.t; }) };
      if (dial) { var total = dial.parts.reduce(function (n, p) { return n + p.min; }, 0); out.time = total + "분" + (dial.parts.length > 1 ? " (" + dial.parts.map(function (p) { return (p.label ? p.label + " " : "") + p.min + "분"; }).join(" → ") + ")" : ""); }
      if (strip) strip.items.forEach(function (it) { if (/준비/.test(it.label)) out.materials = it.t; else if (/결과|산출/.test(it.label)) out.output = it.t; else if (/모둠|역할/.test(it.label)) out.group = it.t; });
      /* 활동 틀에 자리가 없는 글(예시 상자·덧글)은 버리지 않고 메모에 남긴다 */
      var left = texts.filter(function (t) { return t !== lead && t !== q; }).map(function (t) { return [t.h, t.t].concat(arr(t.items)).filter(Boolean).join(" / "); }).filter(Boolean);
      if (left.length) base.notes = (str(base.notes) ? String(base.notes) + "\n" : "") + NOTE_TAG + " 활동 틀에 싣지 못한 글: " + left.join(" · ");
    }
    else if ((b = find("map"))) out = { type: "map", map: b.map };
    else if ((b = find("cards"))) {
      out = { type: "cards", cards: b.items.map(function (it) { return { h: it.h || "", t: [it.t, it.tip].filter(Boolean).join(" · ") }; }) };
      var cpic = b.items.filter(function (it) { return it.image && it.image.src; })[0];
      if (!image && cpic) { image = Object.assign({}, cpic.image); delete image.crop; }
    }
    else if ((b = find("diagram", "route"))) out = { type: "flow", steps: b.stops.map(function (it) { return { h: it.h || "", t: [it.t, it.ex].filter(Boolean).join(" · ") }; }) };
    else if ((b = find("diagram", "matrix"))) out = { type: "table", cols: b.cols, rows: b.rows };
    else if ((b = find("diagram", "venn"))) out = { type: "compare", left: { h: b.left.h, items: b.left.items.concat(b.both) }, right: { h: b.right.h, items: b.right.items.concat(b.both) }, vs: "" };
    else if ((b = find("diagram", "hub"))) out = { type: "cards", lead: b.center, cards: b.around.map(function (it) { return { h: it.h || "", t: it.t || "" }; }) };
    else if ((b = find("diagram", "tree"))) out = { type: "cards", lead: b.root, cards: b.branches.map(function (br) { return { h: br.h, t: arr(br.items).join(" · ") }; }) };
    else if ((b = find("diagram", "cause"))) out = { type: "flow", steps: [{ h: "원인", t: b.causes.join(" · ") }, { h: "결과", t: b.result }].concat(b.effects ? [{ h: "영향", t: b.effects.join(" · ") }] : []) };
    else {
      var items = [];
      texts.forEach(function (t) { if (t === lead || t === q) return; if (t.t) items.push(t.h ? "**" + t.h + "** " + t.t : t.t); arr(t.items).forEach(function (x) { items.push(x); }); });
      out = { type: "content", items: items.slice(0, 5) };
      var sim = find("sim");
      if (!image && sim) image = { alt: "", sim: sim.sim };
    }
    if (lead && out.lead == null && ["content", "cards", "flow"].indexOf(out.type) >= 0) out.lead = lead.t || "";
    if (q && ["content", "map"].indexOf(out.type) >= 0) out.question = { q: q.t || "", a: q.a || "" };
    if (image && ["content", "cards", "flow", "compare"].indexOf(out.type) >= 0) out.image = image;
    var fixed = addNote(Object.assign(base, out), "자유 편성 장면이 화면에 맞지 않아 정해진 틀(" + out.type + ")로 바꿨습니다.");
    return ext && ext.note ? addNote(fixed, ext.note) : fixed;
  }

  /* ---------- 규칙으로 고치기 ---------- */
  /* issues = [{ code, block(요소 번호), … }] (엔진의 DeckFree.measure 가 잰 것). 한 번에 한 가지만 고쳐 { slide, how } 를 돌려준다.
     더 고칠 것이 없으면 null. 차례: 되풀이 걷어 내기 → 자리 다시 잡기 → 덧글(팁·작은 글)을 메모로 → 좁은 글 칸 넓히기 → 그림 줄이기 */
  function fixByIssues(slide, issues) {
    var has = function (code) { return arr(issues).filter(function (x) { return x.code === code; }); };
    var blocks = arr(slide.blocks), rep = has("repeat")[0];
    if (rep && rep.path && rep.path !== "title") {
      var gone = rep.text || "";
      return { slide: addNote(setPath(slide, rep.path, rep.path === "key" ? undefined : ""), "같은 말이 두 자리에 있어 하나를 뺐습니다: " + gone), how: "repeat" };
    }
    if (has("overlap").length || has("offscreen").length) {
      var plain = blocks.map(function (b) { var o = Object.assign({}, b); delete o.at; return o; });
      if (blocks.some(function (b) { return b.at && b.at.w < COLS; })) return { slide: Object.assign({}, slide, { blocks: place(plain) }), how: "restack" };
    }
    /* 움직이는 그림 속 글자가 작다: 그림 칸을 넓힌다 — 같은 줄의 그림들이 12열을 나눠 갖고(하나면 전폭), 곁의 글은 바로 아랫줄로 내린다.
       이미 줄을 다 쓰고 있으면 여기서는 못 고친다(다음 단계: 장면 나누기 · 다시 짜기) */
    var simSmall = has("small").filter(function (x) { return x.where === "sim"; })[0];
    if (simSmall) {
      var target = blocks[simSmall.block];
      var rowOf = target && target.at ? blocks.filter(function (x) { return x.at && x.at.r === target.at.r; }) : [];
      var sims = rowOf.filter(function (x) { return x.kind === "sim"; }), others = rowOf.filter(function (x) { return x.kind !== "sim"; });
      var used = sims.reduce(function (n, x) { return n + x.at.w; }, 0);
      if (sims.length && sims.length <= 2 && used < COLS) {
        var each = Math.floor(COLS / sims.length), r0 = target.at.r;
        var moved = blocks.map(function (x) {
          if (!x.at) return x;
          var k = sims.indexOf(x), j = others.indexOf(x);
          if (k >= 0) return Object.assign({}, x, { at: { c: 1 + k * each, w: each, r: r0, h: 1 } });
          if (j >= 0) { var w = Math.floor(COLS / others.length); return Object.assign({}, x, { at: { c: 1 + j * w, w: w, r: r0 + 1, h: 1 } }); }
          return x.at.r > r0 ? Object.assign({}, x, { at: Object.assign({}, x.at, { r: x.at.r + 1 }) }) : x;
        });
        return { slide: Object.assign({}, slide, { blocks: place(moved) }), how: "simwide" };
      }
      /* 그림이 이미 전폭인데도 작다 = 칸이 가로로 넓고 낮아 그림 판(8:5)이 높이에 맞춰 줄어든 것(실제 AI 재평가 M3: '(계속)' 장면의 저울 그림).
         나머지 요소가 글 한두 덩이뿐이면 그림을 왼쪽 7열에 세로로 길게 놓고 글을 오른쪽 5열에 쌓는다 — 그림 칸이 내용 칸 높이를 다 쓴다 */
      var rest = blocks.filter(function (x) { return x !== target; });
      if (sims.length === 1 && target.at.w === COLS && rest.length >= 1 && rest.length <= 2 && rest.every(function (x) { return x.kind === "text" && x.at; })) {
        var SIDE_SIM = 7, k2 = 0;
        var side = blocks.map(function (x) {
          if (x === target) return Object.assign({}, x, { at: { c: 1, w: SIDE_SIM, r: 1, h: rest.length } });
          k2 += 1;
          return Object.assign({}, x, { at: { c: SIDE_SIM + 1, w: COLS - SIDE_SIM, r: k2, h: 1 } });
        });
        return { slide: Object.assign({}, slide, { blocks: place(side) }), how: "simside" };
      }
    }
    /* 그림 속 글자만 작은 것은 위에서 다뤘다: 글을 메모로 더는 고침은 넘침·본문 글자 작음에만 쓴다 */
    if (has("overflow").length || has("small").some(function (x) { return x.where !== "sim"; })) {
      /* ⓪ 활동 판이 넘친다: 준비물·결과물 띠를 메모로 덜고 시간 원 + 단계를 한 줄로 다시 짠다(판을 두 장면으로 가르지 않는다) */
      var board = boardOf(blocks), bStrip = board.filter(function (x) { return x.kind === "strip"; })[0];
      if (bStrip) {
        return { slide: addNote(Object.assign({}, slide, { blocks: boardLayout(blocks.filter(function (x) { return x !== bStrip; })) }),
          "자리가 모자라 활동 판의 띠를 메모로 옮겼습니다: " + bStrip.items.map(function (it) { return (it.label ? it.label + " " : "") + it.t; }).join(" / ")), how: "board" };
      }
      /* ① 카드의 덧글(tip) → 메모 */
      var tips = [];
      var b1 = blocks.map(function (b) {
        if (b.kind !== "cards" || !b.items.some(function (it) { return it.tip; })) return b;
        return Object.assign({}, b, { items: b.items.map(function (it) { if (!it.tip) return it; tips.push(it.tip); var o = Object.assign({}, it); delete o.tip; return o; }) });
      });
      if (tips.length) return { slide: addNote(Object.assign({}, slide, { blocks: b1 }), "자리가 모자라 카드의 덧글을 메모로 옮겼습니다: " + tips.join(" / ")), how: "tips" };
      /* ② 작은 글 덩이(팁·주석) → 메모 */
      var small = blocks.filter(function (b) { return b.kind === "text" && (b.role === "tip" || b.role === "note"); });
      if (small.length && blocks.length > small.length) {
        return { slide: addNote(Object.assign({}, slide, { blocks: place(blocks.filter(function (b) { return small.indexOf(b) < 0; })) }),
          "자리가 모자라 작은 글을 메모로 옮겼습니다: " + small.map(function (b) { return b.t || arr(b.items).join(" / "); }).join(" / ")), how: "notes" };
      }
      /* ③ 그림 설명 줄 → 메모 */
      var caps = [];
      var b3 = blocks.map(function (b) { if (b.kind !== "pic" || !b.image.caption) return b; caps.push(b.image.caption); var im = Object.assign({}, b.image); delete im.caption; return Object.assign({}, b, { image: im }); });
      if (caps.length) return { slide: addNote(Object.assign({}, slide, { blocks: b3 }), "자리가 모자라 그림 설명을 메모로 옮겼습니다: " + caps.join(" / ")), how: "caption" };
      /* ④ 좁은 글 칸(5열 미만)에 긴 글: 칸을 넓힌다(옆 요소와 자리를 6:6으로) */
      var narrow = blocks.filter(function (b) { return b.kind !== "pic" && b.at && b.at.w < 5; })[0];
      if (narrow) {
        var widened = blocks.map(function (b) {
          var mates = blocks.filter(function (x) { return x.at.r === b.at.r && x.at.h === b.at.h; });
          if (mates.length !== 2 || mates.indexOf(narrow) < 0) return b;
          return Object.assign({}, b, { at: { c: b.at.c < mates[b === mates[0] ? 1 : 0].at.c ? 1 : 7, w: 6, r: b.at.r, h: b.at.h } });
        });
        /* 자리가 실제로 바뀔 때만 '넓히기'로 친다: 옆 요소와 줄 수가 달라 6:6으로 못 나누는 장면에서 바뀐 것 없이 같은 고침을 되풀이했다(실제 AI 평가 M9) */
        if (widened.some(function (b, i) { return b !== blocks[i]; })) return { slide: Object.assign({}, slide, { blocks: place(widened) }), how: "widen" };
      }
      /* ⑤ 발문의 예상 답 → 메모: 답이 펼쳐질 자리(88px)를 비워 두느라 넘치는 장면(실제 AI 재평가 N1: 도식 + 사진 + 발문).
         질문은 화면에 남고 답은 교사 메모로 간다 — 장면을 나누거나 정해진 틀로 바꿔 그림·도식을 잃는 것보다 낫다 */
      var asked = blocks.filter(function (b) { return b.kind === "text" && b.role === "question" && b.a; });
      if (asked.length && blocks.length > asked.length) {
        var b5 = blocks.map(function (b) { if (asked.indexOf(b) < 0) return b; var o = Object.assign({}, b); delete o.a; return o; });
        return { slide: addNote(Object.assign({}, slide, { blocks: b5 }), "자리가 모자라 발문의 예상 답을 메모로 옮겼습니다: " + asked.map(function (b) { return b.t + " → " + b.a; }).join(" / ")), how: "answer" };
      }
    }
    return null;
  }

  var API = {
    COLS: COLS, MAX: MAX, KINDS: KINDS, SHAPES: SHAPES, ROLES: ROLES, LIMIT: LIMIT, CONT: CONT, NOTE_TAG: NOTE_TAG,
    normalize: normalize, cleanBlock: cleanBlock, place: place, rowCount: rowCount, rowsOf: rowsOf, isFill: isFill,
    textsOf: textsOf, visibleChars: visibleChars, repeatsOf: repeatsOf, setPath: setPath, isPlaceholder: isPlaceholder, boardOf: boardOf, boardLayout: boardLayout,
    splitScene: splitScene, toFixed: toFixed, fixByIssues: fixByIssues, plainLen: plainLen, EXT: X
  };
  if (typeof module !== "undefined" && module.exports) module.exports = API;
  else g.DeckFreeModel = API;
})(typeof window !== "undefined" ? window : globalThis);

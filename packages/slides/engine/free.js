/* 자유 편성 장면(type "free") 그리기 · 맞추기 · 재기.
   형식: docs/schema.md 의 free 장면 · 자료 모델: free-model.js · 도식 부품: free-parts.js · 모양: free.css

   틀(머리글 줄 · 제목 · 띠 · 바닥글)은 다른 장면과 같은 자리 그대로. 내용 칸 안만 12열 격자(.fz)에 요소를 놓는다.
   요소의 겉은 엔진·템플릿이 이미 꾸미는 부품(.card · .box · .opt · .tbl · ol.act-steps · figure.ph · .key)을 그대로 써서
   사용자가 고른 템플릿의 컨셉(색 · 글꼴 · 표면 · 장식)을 따른다. 이 파일은 색·글꼴을 정하지 않는다.

   render.js 는 R.free 에서 DeckFree.render 를, layout.js 는 settle·overflowWhy 에서 DeckFree.settle·overflowWhy 를 부른다. */
(function (g) {
  "use strict";
  function M() { return g.DeckFreeModel; }
  function P() { return g.DeckFreeParts; }
  /* 수업 장치 요소(free-lesson.js): 그리기 · 채움 줄 최소 높이 · 그림 줄 맞추기를 끼운다 */
  function X() { return g.DeckFreeLesson || null; }
  function arr(v) { return Array.isArray(v) ? v : []; }
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (ch) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[ch]; }); }

  var ROLE_PH = { lead: "이끄는 한 문장", body: "본문", question: "학생에게 던질 질문", example: "예시", tip: "한 줄 도움말", note: "작은 덧글" };
  /* 채움 줄의 최소 높이(장면 px): 이보다 낮아지면 넘침으로 보고 글자 단계·간격을 조정한다 */
  var MIN_H = { pic: 200, sim: 280, map: 300, cards: 300, steps: 0, hub: 300, tree: 260, venn: 320, pie: 260, dial: 300 };
  var QUIZ_22_CHARS = 24;

  /* ---------- 요소 그리기 ---------- */
  var B = {};
  B.text = function (c, b, p) {
    var role = b.role || "body";
    if (role === "question") {
      var a = b.a && !c.student ? ' data-a="' + esc(b.a) + '"' : "";
      return '<div class="qwrap"' + a + ">" + c.t("p", p + "t", b.t, "q", ROLE_PH.question) + "</div>" + (c.edit ? c.t("p", p + "a", b.a, "q-ans", "예상 답 (발표 때 누르면 나타남)") : "");
    }
    var head = b.h || (c.edit && role !== "lead" && role !== "tip" && role !== "note") || role === "example" ? c.t(role === "example" ? "b" : "h3", p + "h", b.h || (role === "example" && !c.edit ? "예시" : ""), "fz-h", role === "example" ? "예시" : "소제목 (선택)") : "";
    var body = c.t("p", p + "t", b.t, "fz-t", ROLE_PH[role]);
    var items = arr(b.items).length ? '<ul class="pts">' + arr(b.items).map(function (t, j) { return "<li>" + c.t("span", p + "items." + j, t) + "</li>"; }).join("") + "</ul>" : "";
    return '<div class="fz-text r-' + role + (role === "example" ? " box" : "") + '">' + head + body + items + "</div>";
  };

  /* 그림: 잘라 쓰는 그림(crop)은 SVG 로 그려 필요한 부분만 보인다(그림 한 장을 카드마다 나눠 쓰는 편성). 크기는 settle 이 그림의 실제 크기를 읽어 맞춘다 */
  var cropSeq = 0;
  /* 잘라 쓰기 값은 숫자 넷일 때만 쓴다(속성에 그대로 들어가는 값이다: 다듬기를 거치지 않고 저장된 덱이어도 글자가 섞이지 않게 — 코드 검토 화면 M1) */
  function cropOf(v) {
    var a = arr(v).map(Number);
    return a.length === 4 && a.every(isFinite) ? a : null;
  }
  function picInner(img) {
    var crop = cropOf(img.crop);
    if (crop) {
      /* 잘린 부분 밖은 가림막(clipPath)으로 가린다: 칸이 잘린 부분보다 넓어도 옆 그림이 비치지 않는다 */
      var id = "fzc" + (++cropSeq) + Math.random().toString(36).slice(2, 7);
      return '<svg class="fz-crop" data-crop="' + crop.join(",") + '" viewBox="0 0 100 100" preserveAspectRatio="xMidYMid meet" role="img" aria-label="' + esc(img.alt || img.caption || "") + '">' +
        '<defs><clipPath id="' + id + '"><rect x="0" y="0" width="100" height="100"/></clipPath></defs>' +
        '<image clip-path="url(#' + id + ')" href="' + esc(img.src) + '" x="0" y="0" width="100" height="100" preserveAspectRatio="none"/></svg><img class="fz-probe" src="' + esc(img.src) + '" alt="" aria-hidden="true">';
    }
    return '<img src="' + esc(img.src) + '" alt="' + esc(img.alt || img.caption || "") + '">';
  }
  function hasSrc(img) { return !!(img && typeof img === "object" && img.src); }
  B.pic = function (c, b, p) {
    var img = b.image || {};
    var cap = c.t("figcaption", p + "image.caption", img.caption, "", "그림 설명 · 출처");
    if (!hasSrc(img)) {
      if (!c.edit) return "";
      return '<figure class="ph ph-empty fz-pic" data-img="' + p + 'image" data-pic="' + p + 'image"><div class="ph-box"><b>그림 자리</b><span>' + esc(img.alt || "누르면 그림을 넣을 수 있어요") + "</span></div></figure>";
    }
    var whole = img.ai || /\.svg(\?|$)/i.test(String(img.src)) || b.fit === "contain" || img.crop;
    return '<figure class="ph fz-pic' + (whole ? " ai-pic" : "") + (img.crop ? " fz-cropped" : "") + '" data-pic="' + p + 'image">' + picInner(img) + cap + "</figure>";
  };

  B.cards = function (c, b, p) {
    /* 열 수는 1~6 의 정수로만(style 속성에 들어간다 — 코드 검토 화면 M1) */
    var items = arr(b.items), n = items.length, cols = Math.max(1, Math.min(6, Math.round(+b.cols) || (n <= 4 ? n : 3) || 1));
    return '<div class="cards fz-cards" style="--fz-n:' + cols + '">' + items.map(function (it, i) {
      var q = p + "items." + i + ".";
      var pic = hasSrc(it.image) ? '<div class="fz-card-pic" data-pic="' + q + 'image">' + picInner(it.image) + "</div>" : "";
      var tip = it.tip || c.edit ? c.t("small", q + "tip", it.tip, "fz-tip", "덧글 (선택)") : "";
      return "<div " + c.fzItem(i, "card fz-card" + (pic ? " has-pic" : "")) + ">" + pic + '<span class="fr">' + c.t("b", q + "h", it.h, "", "카드 제목") + c.t("span", q + "t", it.t, "", "한 구절") + "</span>" + tip + "</div>";
    }).join("") + "</div>";
  };

  /* 확인 문제: 엔진의 확인 문제와 같은 부품(.quiz · .opt). 정답은 정답 보기 그 자리에 표시되고 해설은 보기 묶음 아래 한 줄로 뜬다(player.js) */
  B.quiz = function (c, b, p) {
    var ans = c.student ? -1 : +b.answer, opts = arr(b.options);
    var longest = opts.reduce(function (m, t) { return Math.max(m, M().plainLen(t)); }, 0);
    var grid = opts.length === 4 && longest <= QUIZ_22_CHARS ? " fz-q22" : opts.length >= 3 && longest <= 6 ? " fz-qline" : "";
    var CP = g.DeckCompose, RL = g.DeckRules && g.DeckRules.OTHER_LIMITS;
    var ex = CP && CP.explainLine ? CP.explainLine(b.explain, opts, ans, RL && RL.explainChars) : { line: String(b.explain || ""), more: false };
    return c.t("p", p + "q", b.q, "qtitle", "문제") + '<div class="quiz n' + opts.length + grid + '" data-answer="' + ans + '" data-exp="' + (c.student ? "" : esc(ex.line)) + '"' +
      (!c.student && ex.more ? ' data-exp-full="' + esc(b.explain || "") + '"' : "") + ">" + opts.map(function (o, i) {
        return '<button type="button" class="opt' + (c.edit && i === ans ? " ans" : "") + '" data-i="' + i + '"><i>' + "①②③④⑤"[i] + "</i>" + c.t("span", p + "options." + i, o) + "</button>";
      }).join("") + (c.edit ? c.t("div", p + "explain", b.explain, "exp edit", "해설 한 줄 (정답을 열면 보기 아래에 나타남)") : "") + "</div>";
  };

  /* 활동 요소는 고정 틀 활동 장면과 같은 조각으로 그린다(render.js 의 DeckRender.parts — 단계 카드 · 꼬리표 안내 판).
     모양과 규칙(번호 카드 · 머리말 굵게 · 나열은 꺾이지 않는 꼬리표)이 두 곳에서 같고, 고칠 곳도 한 군데다 */
  function actParts() { return g.DeckRender.parts; }

  /* 활동 단계 카드: 엔진의 단계 카드(ol.act-steps) + 누가·몇 분 꼬리표(안내 판과 같은 꼬리표 .am-chip).
     글자 크기는 자유 편성의 맞춤(키우기·줄이기)이 정하므로 '적고 짧으면 크게'(as-big)는 쓰지 않는다 */
  B.steps = function (c, b, p) {
    return actParts().actSteps(c, p + "items", b.items, 0, {
      cls: "fz-steps", big: false, ph: "할 일",
      text: function (it) { return it.t; },
      itemPath: function (i) { return p + "items." + i + ".t"; },
      attr: function (i, cls) { return c.fzItem(i, cls); },
      extra: function (it, i) { return it.who || c.edit ? c.t("em", p + "items." + i + ".who", it.who, "am-chip fz-who", "누가 · 몇 분") : ""; }
    });
  };

  /* 띠 묶음(준비물 · 결과물): 가로 줄 안내 판(.act-meta.am-strip). 칸마다 이름표 아래 값, 나열한 값은 꼬리표로 나뉜다.
     이름으로 줄 종류를 읽어 고정 틀과 같은 class(am-materials · am-output · am-group)를 붙인다 — 템플릿이 줄마다 꾸민 것이 그대로 입혀진다 */
  var STRIP_KEYS = [["materials", /준비/], ["output", /결과|산출/], ["group", /모둠|역할/]];
  function stripKey(label) {
    var hit = STRIP_KEYS.filter(function (k) { return k[1].test(String(label || "")); })[0];
    return hit ? hit[0] : "row";
  }
  B.strip = function (c, b, p) {
    var rows = arr(b.items).map(function (it, i) {
      return { key: stripKey(it.label), label: it.label, labelPath: p + "items." + i + ".label", value: it.t, path: p + "items." + i + ".t", ph: "내용" };
    });
    return actParts().actRows(c, rows, "am-strip fz-meta");
  };

  B.diagram = function (c, b, p) {
    var fn = P() && P().diagram[b.shape];
    return fn ? fn(c, b, p) : "";
  };
  B.sim = function (c, b, p, H) {
    if (!H.simOK(b.sim)) return "";
    return '<figure class="ph ph-sim fz-pic fz-sim"><div class="sim-box">' + H.simHTML(b.sim) + "</div>" + c.t("figcaption", p + "caption", b.caption, "", "그림 설명") + "</figure>";
  };
  B.map = function (c, b, p, H) {
    if (!H.mapOK(b.map)) return "";
    return '<figure class="fz-map">' + H.mapBox(b.map, c.edit ? "static" : "auto", 0, 820, 460).html + c.t("figcaption", p + "map.caption", b.map.caption, "map-cap", "지도 설명 · 출처") + "</figure>";
  };

  /* 보이지 않게 된 요소(그림이 아직 없는 그림 칸)가 있으면 같은 줄의 이웃이 그 폭을 이어받는다 */
  function closeGaps(list) {
    var COLS = M().COLS, groups = {};
    list.forEach(function (x) { var k = x.at.r + ":" + x.at.h; (groups[k] = groups[k] || []).push(x); });
    Object.keys(groups).forEach(function (k) {
      var row = groups[k].sort(function (a, b) { return a.at.c - b.at.c; });
      var used = row.reduce(function (n, x) { return n + x.at.w; }, 0);
      var alone = !list.some(function (x) { return row.indexOf(x) < 0 && x.at.r < row[0].at.r + row[0].at.h && x.at.r + x.at.h > row[0].at.r; });
      if (!alone || used >= COLS) return;
      var c = 1;
      row.forEach(function (x, i) { var w = i === row.length - 1 ? COLS - c + 1 : Math.max(1, Math.round(x.at.w / used * COLS)); x.at = { c: c, w: w, r: x.at.r, h: x.at.h }; c += w; });
    });
    return list;
  }

  /* 요소가 하나도 남지 않은 줄(그림이 아직 없는 그림 칸만 있던 줄)은 줄 번호를 당긴다: 빈 줄이 남으면 줄 사이 간격이 두 번 들어간다(코드 검토 화면 L6) */
  function closeRows(list) {
    var last = list.reduce(function (m, x) { return Math.max(m, x.at.r + x.at.h - 1); }, 0);
    for (var r = last; r >= 1; r--) {
      var used = list.some(function (x) { return x.at.r <= r && r < x.at.r + x.at.h; });
      if (used) continue;
      list.forEach(function (x) { if (x.at.r > r) x.at = { c: x.at.c, w: x.at.w, r: x.at.r - 1, h: x.at.h }; });
    }
    return list;
  }

  function render(c, s, deck, H) {
    var model = M();
    if (!model) return H.eyebrow(c, s, deck) + H.title(c, s) + '<p class="err">자유 편성 엔진을 읽지 못했습니다.</p>' + H.key(c, s);
    var placed = model.place(arr(s.blocks).map(function (b) { return b && typeof b === "object" ? b : { kind: "none" }; }));
    /* 공개 순서: step 이 적힌 요소만 클릭에 나온다(작은 수부터). each 면 그 요소의 항목이 하나씩(항목마다 번호를 붙여 그리는 요소만: 카드·단계·항로·수업 장치.
       띠·글 덩이·문제 두 개처럼 통째로 나오는 요소에 each 가 적혀 있어도 한 클릭으로 센다 — 번호만 밀려 빈 클릭이 생기지 않게). 같은 수를 적은 요소는 한 클릭에 함께 나온다.
       제목 같은 낱개 글·자유 상자에도 클릭 차례(anim.parts · anim.objs)가 있으면 편집기가 모두를 한 차례로 매겨 둔 것이므로 적힌 수를 그대로 쓴다.
       그렇지 않거나 적힌 수가 서로 겹치면(1, 2, 3 으로만 적고 낱개 공개를 켠 경우) 1부터 차례대로 다시 매긴다 */
    var order = placed.map(function (b, i) { return { i: i, step: +b.step || 0, n: b.each ? (X() && X().eachCount(b)) || (b.kind === "cards" || b.kind === "steps" || (b.kind === "diagram" && b.shape === "route") ? arr(b.items || b.stops).length : 0) : 0 }; }).filter(function (x) { return x.step > 0; }).sort(function (a, b) { return a.step - b.step || a.i - b.i; });
    var an = s.anim && typeof s.anim === "object" ? s.anim : {};
    var shared = arr(an.objs).some(function (o) { return o && +o.s > 0; }) || (an.parts && typeof an.parts === "object" && Object.keys(an.parts).some(function (p) { return an.parts[p] && +an.parts[p].s > 0; }));
    var together = function (x, prev) { return !!prev && x.step === prev.step && !x.n && !prev.n; };
    var literal = !!shared && order.every(function (x, n) { var prev = order[n - 1]; return !prev || together(x, prev) || x.step >= prev.step + Math.max(1, prev.n); });
    var stepOf = {}, k = 0;
    order.forEach(function (x, n) {
      var prev = order[n - 1], base = literal ? x.step : together(x, prev) ? stepOf[prev.i].base : k + 1;
      stepOf[x.i] = { base: base, each: x.n > 0 };
      k = Math.max(k, base + Math.max(1, x.n) - 1);
    });
    var FXS = (g.DeckRender && g.DeckRender.FX) || [];
    var fxOf = function (b) { return b.fx && b.fx !== "rise" && FXS.indexOf(b.fx) >= 0 ? " fx-" + b.fx : ""; };
    var live = c.reveal && !c.edit;
    var drawn = placed.map(function (b, i) {
      var st = live ? stepOf[i] : null;
      c.fzItem = function (j, cls) {
        cls = cls || "";
        return st && st.each ? 'class="' + (cls + " f" + fxOf(b)).trim() + '" data-s="' + (st.base + j) + '"' : (cls ? 'class="' + cls + '"' : "");
      };
      var html = "";
      try { var draw = B[b.kind] || (X() && X().render[b.kind]); html = draw ? draw(c, b, "blocks." + i + ".", H) : ""; } catch (e) { html = c.edit ? '<p class="err">이 요소를 그리지 못했습니다: ' + esc(e.message) + "</p>" : ""; }
      return { i: i, b: b, html: html, at: b.at, st: st };
    }).filter(function (x) { return x.html; });
    c.fzItem = null;
    if (live) c.n += k;
    closeGaps(drawn);
    closeRows(drawn);
    var rows = model.rowsOf(drawn.map(function (x) { return Object.assign({}, x.b, { at: x.at }); }));
    var tracks = rows.map(function (kind, r) {
      /* 내용만큼 줄은 max-content 로 적는다(auto 가 아니다). 요소에 min-height:0 이 걸려 있어 auto 줄의 바닥 높이는 0 이고,
         여러 줄에 걸친 요소(도식·그림)가 높이를 다 쓰면 줄이 0 으로 눌려 발문·답 줄이 옆 요소 밑에 깔렸다(실제 AI 재평가 N1: 한국사 7번).
         max-content 줄은 글 높이를 지키므로 모자라면 넘침으로 드러나고, 넘침 처리(글자 단계·간격·그림 줄 낮추기)와 품질 고리가 받는다 */
      if (kind !== "fill") return "max-content";
      var min = drawn.reduce(function (m, x) { return x.at.r === r + 1 && x.at.h === 1 && model.isFill(x.b) ? Math.max(m, MIN_H[x.b.kind === "diagram" ? x.b.shape : x.b.kind] || (X() && X().MIN_H[x.b.kind]) || 0) : m; }, 0);
      return "minmax(" + (min ? "min(" + min + "px,var(--fz-min," + min + "px))" : "min-content") + ",1fr)";
    });
    var body = drawn.map(function (x) {
      var cls = "fz-b fz-" + x.b.kind + (x.b.kind === "diagram" ? " fz-d-" + x.b.shape : "") + (x.b.kind === "text" ? " fz-r-" + (x.b.role || "body") : "") + (x.at.w <= 5 ? " fz-narrow" : x.at.w >= 10 ? " fz-wide" : "") +
        (x.st && !x.st.each ? " f" + fxOf(x.b) : "");
      return '<div class="' + cls + '" data-b="' + x.i + '" data-kind="' + x.b.kind + '"' + (x.st && !x.st.each ? ' data-s="' + x.st.base + '"' : "") +
        ' style="grid-column:' + x.at.c + " / span " + x.at.w + ";grid-row:" + x.at.r + " / span " + x.at.h + '">' + x.html + "</div>";
    }).join("");
    var empty = !drawn.length && c.edit ? '<p class="fz-empty">오른쪽 칸에서 요소를 더하거나, AI에게 이 장면을 다시 짜 달라고 해 보세요.</p>' : "";
    return H.eyebrow(c, s, deck) + H.title(c, s) +
      '<div class="fz' + (rows.indexOf("fill") >= 0 ? " fz-has-fill" : " fz-all-auto") + '" data-rows="' + rows.length + '" style="grid-template-rows:' + tracks.join(" ") + '">' + body + empty + "</div>" + H.key(c, s);
  }

  /* ---------- 재기 ---------- */
  var TOL = 3, TOP_TOL = 16;
  function scaleOf(e) { return e.offsetWidth ? e.getBoundingClientRect().width / e.offsetWidth || 1 : 1; }
  function fzOf(f) { return f.querySelector(":scope > .zone > .fz"); }
  /* 요소 안의 실제 글·상자가 요소 칸을 넘는지(템플릿 장식 ::before·::after 와 답 상자는 세지 않는다) */
  function innerOver(box) {
    var r = box.getBoundingClientRect(), k = scaleOf(box), over = false;
    (function visit(e) {
      [].forEach.call(e.children, function (n) {
        /* 해설 줄(.exp-line)은 센다: 정답을 연 최종 모습에서 해설 줄이 요소 칸을 넘으면 바닥글을 덮는다(실제 AI 평가 H2).
           열기 전에는 같은 높이를 미리 비워 두므로(free.css 의 padding-bottom) 열기 전·후의 판정이 같다 */
        if (over || n.matches(".bk,.fz-wires,.fz-probe,.qa,.fz-donut-bg")) return;
        if (!n.offsetWidth && !n.getBBox) { if (getComputedStyle(n).display === "contents") visit(n); return; }
        var q = n.getBoundingClientRect();
        if (!q.width && !q.height) return;
        /* 위로 넘는 것도 센다: 아래 끝에 맞춘 요소(발문)는 칸이 모자라면 글이 위로 밀려 올라가 윗줄 요소를 덮는다(실제 AI 재평가 N1).
           꼬리표처럼 칸 위로 몇 px 걸치게 그린 장식은 넘침이 아니므로 위쪽은 TOP_TOL 까지 봐준다 */
        if (q.bottom > r.bottom + TOL * k || q.right > r.right + TOL * k || q.left < r.left - TOL * k || q.top < r.top - TOP_TOL * k) { over = true; return; }
        /* 글이 제 상자를 넘는지(높이가 정해진 카드·단계 안) */
        if (n.scrollHeight > n.clientHeight + TOL && n.clientHeight > 0 && getComputedStyle(n).overflow !== "visible") { over = true; return; }
        if (n.children.length && !n.matches("svg,table,button.opt")) visit(n);
      });
    })(box);
    return over;
  }
  /* 넘치는 까닭(없으면 빈 글): 틀(제목·띠가 본문 칸을 넘김) · 내용 칸(격자가 내용 칸보다 큼) · 요소(요소 안의 글이 칸을 넘음) */
  function overflowWhy(f) {
    var box = f.parentNode.getBoundingClientRect();
    if (!box.height) return "";
    var k = scaleOf(f), tol = TOL * k, bottom = -1e9, right = -1e9;
    [].forEach.call(f.children, function (ch) {
      if (ch.classList.contains("stamp") || (ch.classList.contains("title") && getComputedStyle(ch).alignContent === "end")) return;
      var r = ch.getBoundingClientRect();
      if (r.height) { bottom = Math.max(bottom, r.bottom); right = Math.max(right, r.right); }
    });
    if (bottom > box.bottom + tol || right > box.right + tol) return "틀";
    var zone = f.querySelector(":scope > .zone"), fz = fzOf(f);
    if (!zone || !fz) return "";
    var zr = zone.getBoundingClientRect(), room = zr.bottom - (parseFloat(zone.style.paddingBottom) || 0) * k;
    if (zr.height < 8) return "내용 칸 없음";
    var last = -1e9, wide = -1e9;
    [].forEach.call(fz.children, function (b) { var r = b.getBoundingClientRect(); if (r.height) { last = Math.max(last, r.bottom); wide = Math.max(wide, r.right); } });
    /* 격자 아래에 다른 줄(찍기 모드의 질문·답 줄 .qa-strip 등)이 있으면 격자 안 요소는 그 줄의 위 끝을 넘으면 안 된다:
       격자 상자는 줄어들어도 그 안의 요소가 줄지 못하면 아래 줄 밑에 깔린다(실제 AI 재평가 N1) */
    var under = 1e9, after = false;
    [].forEach.call(zone.children, function (ch) {
      if (ch === fz) { after = true; return; }
      if (!ch.offsetHeight) return;
      var r = ch.getBoundingClientRect();
      if (after) under = Math.min(under, r.top);
      last = Math.max(last, r.bottom);
    });
    var inGrid = -1e9;
    [].forEach.call(fz.children, function (b) { if (b.offsetHeight) inGrid = Math.max(inGrid, b.getBoundingClientRect().bottom); });
    if (last > room + tol || wide > zr.right + tol || inGrid > under + tol) return "내용 칸:fz";
    var bad = [].filter.call(fz.children, innerOver)[0];
    return bad ? "요소:" + bad.dataset.kind + "#" + bad.dataset.b : "";
  }

  /* ---------- 맞추기 ---------- */
  var STATE = ["step-1", "tight", "grow", "grow-2", "v-center", "nat", "fitted", "crowded", "fz-lean"];
  var EMERGENCY_MIN = 0.7, FILL_GROW = 0.66, FILL_CENTER = 0.86, GROW_FULL = 0.94;
  /* 잘라 쓰는 그림: 그림의 실제 크기를 읽어 잘린 부분만 보이게 한다 */
  function fitCrops(slideEl, again) {
    [].forEach.call(slideEl.querySelectorAll("svg.fz-crop"), function (svg) {
      var probe = svg.parentNode.querySelector(":scope > img.fz-probe"), image = svg.querySelector("image");
      if (!probe || !image) return;
      if (!probe.complete || !probe.naturalWidth) {
        if (!probe.__fz) { probe.__fz = true; probe.addEventListener("load", function () { if (slideEl.isConnected) again(); }, { once: true }); }
        return;
      }
      var W = probe.naturalWidth, H = probe.naturalHeight, cr = svg.dataset.crop.split(",").map(Number);
      var box = [cr[0] / 100 * W, cr[1] / 100 * H, cr[2] / 100 * W, cr[3] / 100 * H].map(function (v) { return Math.round(v * 10) / 10; });
      image.setAttribute("width", W); image.setAttribute("height", H);
      svg.setAttribute("viewBox", box.join(" "));
      var clip = svg.querySelector("clipPath > rect");
      if (clip) ["x", "y", "width", "height"].forEach(function (k, i) { clip.setAttribute(k, box[i]); });
      svg.classList.add("on");
    });
  }
  /* 사진: 칸을 채우되 잘리는 넓이가 15%를 넘으면 그림 크기를 줄여 덜 잘리게 한다(디자인 규칙의 그림 자르기 한도). 도식·AI 그림은 전체가 보이게 */
  var CROP_MAX = 1.15;
  function resetPics(slideEl) {
    [].forEach.call(slideEl.querySelectorAll(".fz figure.fz-pic > img:not(.fz-probe)"), function (im) {
      im.classList.remove("fz-sized"); im.style.width = ""; im.style.height = "";
      var fig = im.parentNode, cap = fig.querySelector(":scope > figcaption");
      fig.style.alignItems = "";
      if (cap) { cap.style.alignSelf = ""; cap.style.width = ""; }
    });
  }
  /* 칸보다 좁게 놓인 그림(세로 그림 등)은 칸 가운데가 아니라 장면 바깥쪽 끝선에 붙이고, 설명 줄도 그림과 같은 폭·같은 자리에 둔다
     (왼쪽 끝 칸의 그림은 제목과 같은 왼쪽 끝선, 오른쪽 끝 칸의 그림은 본문 칸 오른쪽 끝선). 가운데 칸·전폭 그림은 가운데 그대로 */
  function alignPics(slideEl) {
    [].forEach.call(slideEl.querySelectorAll(".fz > .fz-b[data-kind='pic'] > figure.fz-pic > img.fz-sized"), function (im) {
      var fig = im.parentNode, at = gridOf(fig.parentNode), cap = fig.querySelector(":scope > figcaption");
      if (!at || at.w >= 12 || im.offsetWidth >= fig.clientWidth - 8) return;
      var side = at.c === 1 ? "flex-start" : at.c + at.w - 1 === 12 ? "flex-end" : "";
      if (!side) return;
      fig.style.alignItems = side;
      if (cap) { cap.style.alignSelf = side; cap.style.width = im.offsetWidth + "px"; }
    });
  }
  function fitPics(slideEl) {
    [].forEach.call(slideEl.querySelectorAll(".fz figure.fz-pic > img:not(.fz-probe)"), function (im) {
      if (!im.complete || !im.naturalWidth || !im.clientWidth || !im.clientHeight) return;
      var W = im.clientWidth, H = im.clientHeight, ratio = im.naturalWidth / im.naturalHeight;
      var whole = im.parentNode.classList.contains("ai-pic"), k = whole ? 1 : CROP_MAX;
      var w = Math.min(W, Math.round(H * ratio * k)), h = Math.min(H, Math.round(w / ratio * k));
      if (w >= W - 2 && h >= H - 2) return;
      im.classList.add("fz-sized"); im.style.width = w + "px"; im.style.height = h + "px";
    });
  }
  function wires(slideEl) { var W = P() && P().wire; if (W) [].forEach.call(slideEl.querySelectorAll(".fz [data-wire]"), W); }
  /* 내용이 내용 칸을 얼마나 채우나(채움 줄이 없는 장면): 격자 안 요소의 아래 끝 */
  function fillOf(zone, fz) {
    var zr = zone.getBoundingClientRect(), top = zr.top + (parseFloat(zone.style.paddingTop) || 0) * scaleOf(zone);
    var room = zr.bottom - (parseFloat(zone.style.paddingBottom) || 0) * scaleOf(zone) - top, bottom = top;
    [].forEach.call(fz.children, function (b) { if (b.offsetHeight) bottom = Math.max(bottom, b.getBoundingClientRect().bottom); });
    return room > 0 ? (bottom - top) / room : 1;
  }
  /* ---------- 그림 줄 다시 나누기 (그림 크기 자동 조정) ----------
     2026-12-01 사용자: "이미지를 넣었을 때 공간이 많이 남으면 이미지 크기도 알아서 깔끔하게 조정".
     같은 줄에 그림 요소 하나와 이웃 1~2개가 나란히 있을 때, 그림의 실제 가로세로 비와 줄 높이를 보고 열 나눔을 다시 잡는다.
       세로 그림이 넓은 칸에 놓여 옆이 비면 → 그림 칸을 좁혀 글 칸을 넓힌다 · 가로 그림이 좁은 칸에 놓여 위아래가 비면 → 그림 칸을 넓힌다
       가로로 아주 긴 그림(2.2 이상)이 글 하나와 나란하면 → 그림을 윗줄 전폭으로, 글을 아랫줄로(그쪽이 그림이 더 클 때만)
     그릴 때만 바꾼다(자료의 at 은 그대로). 그림 칸·이웃 칸 모두 4열 이상, 합 12 유지. 넘침·본문 줄임이 늘어나는 나눔은 고르지 않는다.
     잘라 쓰는 그림(crop)·카드 속 그림·아직 뜨지 않은 그림은 건드리지 않는다(그림이 뜨면 watchImages 가 다시 맞춘다) */
  var PICR = (g.DeckRules && g.DeckRules.PIC) || {};
  var BAL = { min: PICR.freeMinSpan || 4, max: PICR.freeMaxSpan || 8, gain: PICR.freeGainMin || 0.05, top: PICR.wideBandRatio || 2.2, slack: 100, keep: 0.6, worth: 1.6, textGrow: 0.5 };
  function gridOf(el) {
    var c = /^\s*(\d+)\s*\/\s*span\s*(\d+)/.exec(el.style.gridColumn || ""), r = /^\s*(\d+)\s*\/\s*span\s*(\d+)/.exec(el.style.gridRow || "");
    return c && r ? { c: +c[1], w: +c[2], r: +r[1], h: +r[2] } : null;
  }
  function setGrid(el, at) { el.style.gridColumn = at.c + " / span " + at.w; el.style.gridRow = at.r + " / span " + at.h; }
  /* 처음 그린 자리를 기억해 두었다가 맞출 때마다 그 자리에서 다시 시작한다 */
  function balanceReset(fz) {
    if (fz.dataset.rows0 == null) fz.dataset.rows0 = fz.style.gridTemplateRows || "";
    else fz.style.gridTemplateRows = fz.dataset.rows0;
    [].forEach.call(fz.children, function (b) {
      if (!b.classList.contains("fz-b")) return;
      if (b.dataset.at0 == null) { var a = gridOf(b); b.dataset.at0 = a ? [a.c, a.w, a.r, a.h].join(",") : ""; }
      else if (b.dataset.at0) { var v = b.dataset.at0.split(",").map(Number); setGrid(b, { c: v[0], w: v[1], r: v[2], h: v[3] }); }
    });
  }
  /* 다시 나눌 수 있는 줄: [{ pic(요소), img, ratio, whole, row:[요소…](왼쪽부터), ats }] */
  function picRowsOf(fz) {
    var blocks = [].filter.call(fz.children, function (b) { return b.classList.contains("fz-b") && b.offsetHeight && gridOf(b); });
    var groups = {}, out = [];
    blocks.forEach(function (b) { var a = gridOf(b); (groups[a.r + ":" + a.h] = groups[a.r + ":" + a.h] || []).push(b); });
    Object.keys(groups).forEach(function (k) {
      var row = groups[k].sort(function (x, y) { return gridOf(x).c - gridOf(y).c; }), ats = row.map(gridOf);
      var pics = row.filter(function (b) { return b.dataset.kind === "pic"; });
      if (pics.length !== 1 || row.length < 2 || row.length > 3) return;
      /* 표(비교표) 옆의 그림은 다시 나누지 않는다: 표는 열 너비가 글 길이에 맞춰져 있어 칸을 좁히면 머리글·칸이 두 줄로 꺾인다(실제 AI 평가 L1) */
      if (row.some(function (b) { return b !== pics[0] && (/^(sim|map)$/.test(b.dataset.kind) || b.classList.contains("fz-d-matrix")); })) return;
      if (ats.reduce(function (n, a) { return n + a.w; }, 0) !== 12) return;
      /* 이 줄과 세로로 걸치는 다른 요소가 있으면(여러 줄에 걸친 요소) 건드리지 않는다 */
      var r0 = ats[0].r, r1 = r0 + ats[0].h;
      if (blocks.some(function (b) { var a = gridOf(b); return row.indexOf(b) < 0 && a.r < r1 && a.r + a.h > r0; })) return;
      var fig = pics[0].querySelector(":scope > figure.fz-pic:not(.fz-cropped):not(.ph-empty)"), img = fig && fig.querySelector(":scope > img:not(.fz-probe)");
      if (!img || !img.complete || !img.naturalWidth || !img.naturalHeight) return;
      out.push({ pic: pics[0], img: img, ratio: img.naturalWidth / img.naturalHeight, whole: fig.classList.contains("ai-pic"), row: row, ats: ats });
    });
    return out;
  }
  /* 지금 놓인 칸에서 그림이 실제로 그려질 크기(fitPics 와 같은 셈) */
  function picShown(x) {
    var W = x.img.clientWidth, H = x.img.clientHeight, k = x.whole ? 1 : CROP_MAX;
    if (!W || !H) return { area: 0, slack: 1e9 };
    var w = Math.min(W, Math.round(H * x.ratio * k)), h = Math.min(H, Math.round(w / x.ratio * k));
    return { area: w * h, slack: (W - w) + (H - h) };
  }
  /* 그림 칸을 w 열로: 이웃은 남은 열을 처음 비율대로 나눠 갖는다(4열 이상). 안 되면 null */
  function splitCols(x, w) {
    var others = x.ats.filter(function (a, i) { return x.row[i] !== x.pic; }), rest = 12 - w;
    if (rest < BAL.min * others.length) return null;
    var sum = others.reduce(function (n, a) { return n + a.w; }, 0), left = rest, c = 1, k = 0;
    return x.row.map(function (b, i) {
      var span;
      if (b === x.pic) span = w;
      else { k++; span = k === others.length ? left : Math.max(BAL.min, Math.min(left - BAL.min * (others.length - k), Math.round(x.ats[i].w / sum * rest))); left -= span; }
      var at = { c: c, w: span, r: x.ats[i].r, h: x.ats[i].h };
      c += span;
      return at;
    });
  }
  function rebalance(slideEl, f, fz, L, base) {
    var rows = picRowsOf(fz), state = base;
    rows.forEach(function (x) {
      var rows0 = fz.style.gridTemplateRows, saved = [].map.call(fz.children, function (b) { return [b, b.style.gridColumn, b.style.gridRow]; });
      function restore() { fz.style.gridTemplateRows = rows0; saved.forEach(function (s) { s[0].style.gridColumn = s[1]; s[0].style.gridRow = s[2]; }); }
      function grade(apply, span) {
        restore(); apply();
        var st = fitSeq(slideEl, f, L), shown = picShown(x);
        return { apply: apply, span: span, over: st.over ? 1 : 0, pen: st.pen, area: shown.area, slack: shown.slack };
      }
      var cur = x.ats[x.row.indexOf(x.pic)].w, cands = [grade(function () {}, cur)];
      for (var w = BAL.min; w <= BAL.max; w++) {
        if (w === cur) continue;
        (function (ats, span) { if (ats) cands.push(grade(function () { x.row.forEach(function (b, i) { setGrid(b, ats[i]); }); }, span)); })(splitCols(x, w), w);
      }
      /* 아주 긴 가로 그림 + 글 하나: 그림을 윗줄 전폭으로, 글을 바로 아랫줄로(아래 줄들은 한 줄씩 밀린다) */
      var other = x.row.length === 2 ? x.row[x.row[0] === x.pic ? 1 : 0] : null;
      if (other && other.dataset.kind === "text" && x.ratio >= BAL.top && x.ats[0].h === 1) {
        cands.push(grade(function () {
          var r = x.ats[0].r, tracks = splitTracks(rows0);
          [].forEach.call(fz.children, function (b) { var a = gridOf(b); if (a && a.r > r) setGrid(b, { c: a.c, w: a.w, r: a.r + 1, h: a.h }); });
          setGrid(x.pic, { c: 1, w: 12, r: r, h: 1 }); setGrid(other, { c: 1, w: 12, r: r + 1, h: 1 });
          if (tracks.length >= r) { tracks.splice(r, 0, "auto"); fz.style.gridTemplateRows = tracks.join(" "); }
        }, 12));
      }
      /* 고르기(처음 나눔보다 나아질 때만 바꾼다):
           넘침 없는 쪽 → (둘 다 넘치면 글 칸이 넓은 쪽: 덜 넘친다)
           → 본문 줄임·간격 좁힘이 적은 쪽. 다만 그러느라 그림이 0.6배 아래로 작아지면 바꾸지 않고, 반대로 한 단계만 더 줄여 그림이 1.6배 넘게 커지면 그쪽
           → 그림이 큰 쪽(5% 넘게 차이 날 때) → 그림 칸의 남는 자리가 적은 쪽 */
      var best = cands[0];
      cands.slice(1).forEach(function (c) {
        if (c.over !== best.over) { if (c.over < best.over) best = c; return; }
        if (c.over) { if (c.span < best.span) best = c; return; }
        if (c.pen < best.pen) { if (c.area >= best.area * BAL.keep) best = c; return; }
        if (c.pen > best.pen) { if (c.pen - best.pen === 1 && c.area > best.area * BAL.worth) best = c; return; }
        if (c.area > best.area * (1 + BAL.gain)) { best = c; return; }
        if (c.area >= best.area * (1 - 0.02) && c.slack < best.slack - BAL.slack) best = c;
      });
      restore(); best.apply();
      state = fitSeq(slideEl, f, L);
      /* 그림 옆 글이 줄 높이의 절반도 차지 않으면 본문을 한 단계 키운다(36 → 44). 넘치거나 글이 거의 꽉 차면 되돌린다 */
      if (!state.over && !state.pen && !slideEl.classList.contains("grow")) {
        var texts = x.row.filter(function (b) { return b !== x.pic && b.dataset.kind === "text" && gridOf(b) && gridOf(b).r === gridOf(x.pic).r; });
        var share = function () { return Math.max.apply(null, texts.map(function (b) { var h = 0; [].forEach.call(b.children, function (e) { h += e.offsetHeight; }); return b.clientHeight ? h / b.clientHeight : 1; })); };
        if (texts.length && share() < BAL.textGrow) {
          slideEl.classList.add("grow");
          if (overflowWhy(f) || share() > GROW_FULL) slideEl.classList.remove("grow");
        }
      }
    });
    return state;
  }
  /* "minmax(a,b) auto …" 를 줄 단위로 나눈다(괄호 안의 빈칸은 나누지 않는다) */
  function splitTracks(text) {
    var out = [], depth = 0, cur = "";
    String(text || "").split("").forEach(function (ch) {
      if (ch === "(") depth++; else if (ch === ")") depth--;
      if (ch === " " && !depth) { if (cur) out.push(cur); cur = ""; } else cur += ch;
    });
    if (cur) out.push(cur);
    return out;
  }
  /* 넘침 처리 한 바퀴: 본문 한 단계 → 간격 좁히기 → 그림·도식 줄을 한 단계 낮게(최소 높이 0.7배). pen = 쓴 단계 수 */
  function fitSeq(slideEl, f, L) {
    ["step-1", "tight", "fz-lean"].forEach(function (c) { slideEl.classList.remove(c); });
    var step = 0, pen = 0, over = !!overflowWhy(f);
    if (over) { slideEl.classList.add("step-1"); step = 1; pen++; if (L.bandFit) L.bandFit(f); over = !!overflowWhy(f); }
    if (over) { slideEl.classList.add("tight"); pen++; over = !!overflowWhy(f); }
    if (over) { slideEl.classList.add("fz-lean"); pen++; over = !!overflowWhy(f); }
    return { over: over, step: step, pen: pen };
  }
  /* L = layout.js 가 넘겨주는 공통 손질(titleFit · solidMarks · headRoom · watchImages · fitMaps · bandFit) */
  function settle(slideEl, L) {
    var f = slideEl.querySelector(".fit"), zone = f && f.querySelector(":scope > .zone"), fz = f && fzOf(f);
    if (!f || !zone || !fz) return 1;
    L = L || {};
    if (L.solidMarks) L.solidMarks(slideEl);
    var hidden = [].slice.call(f.querySelectorAll(".f:not(.on)"));
    hidden.forEach(function (e) { e.classList.add("measuring"); });
    slideEl.classList.add("fit-measuring");
    var lean = !!slideEl.closest(".editing");
    slideEl.classList.toggle("edit-lean", lean);
    STATE.forEach(function (c) { slideEl.classList.remove(c); });
    delete slideEl.dataset.over;
    zone.style.paddingTop = ""; zone.style.paddingBottom = ""; fz.style.zoom = ""; fz.style.height = ""; fz.style.flex = "";
    if (L.titleFit) L.titleFit(f);
    if (L.bandFit) L.bandFit(f);
    fitCrops(slideEl, function () { settle(slideEl, L); });
    resetPics(slideEl);
    if (X()) X().settle(slideEl, "reset");
    balanceReset(fz);
    var seq = fitSeq(slideEl, f, L);
    /* 그림 줄 다시 나누기: 그림이 뜬 뒤에만(비율을 알아야 한다) */
    try { seq = rebalance(slideEl, f, fz, L, seq); } catch (e) { balanceReset(fz); seq = fitSeq(slideEl, f, L); }
    var step = seq.step, over = seq.over;
    if (!over && !step && fz.classList.contains("fz-all-auto")) {
      /* 내용이 적다: 글자 한 단계 키우기 → 그래도 비면 묶음을 가운데로 */
      var fill = fillOf(zone, fz);
      if (fill < FILL_GROW) {
        slideEl.classList.add("grow");
        if (overflowWhy(f) || fillOf(zone, fz) > GROW_FULL) slideEl.classList.remove("grow");
        fill = fillOf(zone, fz);
      }
      if (fill < FILL_CENTER && !lean) {
        slideEl.classList.add("v-center");
        zone.style.paddingTop = Math.max(0, Math.floor((1 - fill) * zone.clientHeight / 2)) + "px";
        if (overflowWhy(f)) { slideEl.classList.remove("v-center"); zone.style.paddingTop = ""; }
      }
    }
    if (over) {
      /* 그래도 넘치면 crowded: 겹친 채 두지 않게 격자만 임시로 줄여 그린다(제목·띠·바닥글은 그대로). 검사기·품질 고리가 넘침으로 알린다 */
      slideEl.dataset.over = overflowWhy(f);
      var z = 1, H0 = zone.clientHeight;
      fz.style.flex = "none";
      while (overflowWhy(f) && z > EMERGENCY_MIN) { z = Math.round((z - 0.05) * 100) / 100; fz.style.zoom = String(z); fz.style.height = (H0 / z) + "px"; }
    }
    if (lean) slideEl.classList.remove("edit-lean");
    fitPics(slideEl);
    alignPics(slideEl);
    if (X()) X().settle(slideEl, "fit");
    if (L.fitMaps) L.fitMaps(slideEl);
    wires(slideEl);
    if (L.headRoom) L.headRoom(slideEl);
    if (L.watchImages) L.watchImages(slideEl);
    slideEl.classList.remove("fit-measuring");
    hidden.forEach(function (e) { e.classList.remove("measuring"); });
    slideEl.classList.toggle("fitted", step > 0);
    slideEl.classList.toggle("crowded", over);
    slideEl.dataset.zoom = "1";
    slideEl.dataset.step = String(step);
    return step ? Math.round(30 / 36 * 100) / 100 : 1;
  }

  /* ---------- 품질 재기 (품질 고리 · 편집기 점검 · 검사기가 쓴다) ----------
     돌려주는 값 { ok, issues:[{ code, block, msg, … }], fill, minFont, step }
     code: overflow 넘침 · small 최소 글자 미달 · offscreen 화면 밖 · overlap 겹침 · empty 빈 곳 · repeat 되풀이 */
  /* sim: 움직이는 그림 속 보통 글자의 하한(장면 px). 그림 판(800×500)은 칸에 맞춰 통째로 줄어들어 본문 하한(24)을 그대로 물을 수 없다:
     검사기가 경고로 보는 선(1920 기준 19px = 장면 16px)과 같게 둔다 */
  var FLOOR = { text: 24, chrome: 20, sim: 16 }, EMPTY_WARN = 0.5;
  /* 움직이는 그림이 칸 폭의 이 비율도 못 채우면 '작게 그려짐'으로 알린다(절반에 못 미치면 그림보다 빈 바탕이 넓다) */
  var SIM_FLAT = 0.45;
  /* 정답을 연 최종 모습으로 만든다(재기 화면용): 발표 화면(player.js)이 정답을 열 때와 같은 모양 — 정답 보기 표시 + 보기 묶음 아래 해설 한 줄.
     품질 고리는 이 모습으로 재야 해설 줄이 바닥글을 덮는 것을 본다(실제 AI 평가 H2). 연 문제 수를 돌려준다 */
  function openAnswers(slideEl) {
    var n = 0;
    [].forEach.call(slideEl.querySelectorAll('.fz .quiz[data-answer]:not([data-answer="-1"]):not(.revealed)'), function (q) {
      var opt = q.querySelectorAll(".opt")[+q.dataset.answer];
      q.classList.add("revealed");
      if (opt) opt.classList.add("ans");
      if (q.dataset.exp && !(q.nextElementSibling && q.nextElementSibling.classList.contains("exp-line"))) {
        var ex = document.createElement("div");
        ex.className = "exp exp-line";
        /* 발표 화면(player.js)과 같은 표기로 그린다(굵게·형광펜이 풀린 길이로 재야 넘침 판정이 같다 — 코드 검토 화면 L2). md 는 먼저 이스케이프한다 */
        ex.innerHTML = '<b aria-label="해설">▲</b><span>' + (g.DeckRender && g.DeckRender.md ? g.DeckRender.md : esc)(q.dataset.exp) + "</span>";
        q.insertAdjacentElement("afterend", ex);
      }
      n++;
    });
    return n;
  }
  function measure(slideEl, slide) {
    var issues = [], f = slideEl.querySelector(".fit"), fz = f && fzOf(f);
    if (!f || !fz) return { ok: true, issues: issues, fill: 1, minFont: 0, step: 0 };
    var k = scaleOf(slideEl), sr = slideEl.getBoundingClientRect(), br = f.parentNode.getBoundingClientRect();
    var why = slideEl.dataset.over || overflowWhy(f);
    if (why) issues.push({ code: "overflow", block: /#(\d+)$/.test(why) ? +RegExp.$1 : -1, msg: "내용이 장면에 다 들어가지 않습니다 (" + why + ")" });
    /* 높이가 0 으로 눌린 요소도 안에 글이 있으면 잰다(글은 칸 밖으로 넘쳐 보인다) */
    var blocks = [].slice.call(fz.children).filter(function (b) { return b.offsetHeight || b.scrollHeight; });
    /* 요소의 자리 = 격자 칸 + 그 안에서 실제로 보이는 글·상자의 끝(칸을 넘친 글까지). 칸끼리는 안 겹쳐도 넘친 글이 옆 요소를 덮는 것을 본다(실제 AI 재평가 N1) */
    var rects = blocks.map(function (b) {
      var r = b.getBoundingClientRect(), box = { l: r.left, t: r.top, r: r.right, b: r.bottom };
      [].forEach.call(b.querySelectorAll("*"), function (n) {
        if (n.closest("svg,.bk,.fz-wires,.fz-probe,.fz-donut-bg,.map-box,.sim") || !n.offsetWidth || !n.offsetHeight) return;
        var q = n.getBoundingClientRect();
        box.l = Math.min(box.l, q.left); box.t = Math.min(box.t, q.top); box.r = Math.max(box.r, q.right); box.b = Math.max(box.b, q.bottom);
      });
      return { i: +b.dataset.b, l: (box.l - sr.left) / k, t: (box.t - sr.top) / k, r: (box.r - sr.left) / k, b: (box.b - sr.top) / k };
    });
    rects.forEach(function (r) {
      if (r.l < (br.left - sr.left) / k - TOL || r.r > (br.right - sr.left) / k + TOL || r.t < (br.top - sr.top) / k - TOL || r.b > (br.bottom - sr.top) / k + TOL)
        issues.push({ code: "offscreen", block: r.i, msg: "요소가 본문 칸 밖으로 나갔습니다" });
    });
    for (var i = 0; i < rects.length; i++) for (var j = i + 1; j < rects.length; j++) {
      var a = rects[i], b = rects[j], w = Math.min(a.r, b.r) - Math.max(a.l, b.l), h = Math.min(a.b, b.b) - Math.max(a.t, b.t);
      if (w > TOL && h > TOL) issues.push({ code: "overlap", block: a.i, other: b.i, msg: "요소 둘이 겹칩니다" });
    }
    /* 최소 글자: 보이는 글의 실제 크기(장면 px) */
    var minFont = 1e9, smallAt = -1;
    blocks.forEach(function (bl) {
      var tw = document.createTreeWalker(bl, NodeFilter.SHOW_TEXT, null), n;
      while ((n = tw.nextNode())) {
        if (!n.textContent.trim() || !n.parentNode.offsetWidth || n.parentNode.closest(".fz-probe,.sim,.map-box,svg")) continue;
        var fs = parseFloat(getComputedStyle(n.parentNode).fontSize) * (parseFloat(fz.style.zoom) || 1);
        if (fs < minFont) { minFont = fs; smallAt = +bl.dataset.b; }
      }
    });
    if (minFont < FLOOR.text - 0.5) issues.push({ code: "small", block: smallAt, size: Math.round(minFont * 10) / 10, msg: "글자가 하한(" + FLOOR.text + ")보다 작습니다: " + (Math.round(minFont * 10) / 10) });
    /* 움직이는 그림 속 글자: 그림 판이 작은 칸에 맞춰 줄어들면 글자도 함께 줄어든다(실제 AI 평가 M3: 장면 px 12).
       그림 엔진(sims.js textPx)이 칸 크기로 셈한 '보통 글자'의 화면 크기가 하한 아래면 알린다 — 고침은 그림 칸 넓히기(free-model.js fixByIssues) */
    var S = g.TeachwrightSims;
    if (S && S.textPx) blocks.forEach(function (bl) {
      [].forEach.call(bl.querySelectorAll(".sim[data-sim]"), function (el) {
        var px = S.textPx(el);
        if (px > 0 && px < FLOOR.sim - 0.5 && !issues.some(function (x) { return x.where === "sim" && x.block === +bl.dataset.b; }))
          issues.push({ code: "small", where: "sim", block: +bl.dataset.b, size: Math.round(px * 10) / 10, msg: "움직이는 그림 속 글자가 하한(" + FLOOR.sim + ")보다 작습니다: " + (Math.round(px * 10) / 10) });
      });
    });
    /* 움직이는 그림이 칸에 비해 작게 그려지는가: 칸이 가로로 넓고 낮으면 그림 판이 높이에 맞춰 줄어 칸의 절반도 못 채운다
       (실제 AI 재평가 M3: 1400×246 칸에 저울 그림이 394×246 으로 그려짐). 그림 판의 비율(svg viewBox)로 그려지는 폭을 셈한다 — 고침은 그림을 옆 칸으로(free-model.js simside) */
    blocks.forEach(function (bl) {
      if (issues.some(function (x) { return x.where === "sim" && x.block === +bl.dataset.b; })) return;
      var el = bl.querySelector(".sim[data-sim]"), svg = el && el.querySelector(":scope > svg"), vb = svg && svg.viewBox && svg.viewBox.baseVal;
      if (!vb || !vb.width || !vb.height || !el.clientWidth || !el.clientHeight) return;
      var share = Math.min(el.clientWidth, el.clientHeight * vb.width / vb.height) / el.clientWidth;
      if (share < SIM_FLAT) issues.push({ code: "small", where: "sim", flat: true, block: +bl.dataset.b, share: Math.round(share * 100) / 100, msg: "움직이는 그림이 칸에 비해 작게 그려집니다(칸 폭의 " + Math.round(share * 100) + "%)" });
    });
    /* 빈 곳: 내용 칸 넓이 가운데 요소가 차지하지 않은 비율(채움 줄이 없는 장면에서만 본다) */
    var zone = f.querySelector(":scope > .zone"), zr = zone.getBoundingClientRect();
    var used = rects.reduce(function (n, r) { return n + (r.r - r.l) * (r.b - r.t); }, 0), area = zr.width / k * (zr.height / k) || 1;
    var fill = Math.min(1, used / area);
    if (1 - fill > EMPTY_WARN) issues.push({ code: "empty", block: -1, share: Math.round((1 - fill) * 100) / 100, msg: "내용 칸의 절반 넘게 비었습니다" });
    if (slide && M()) M().repeatsOf(slide).forEach(function (rp) { issues.push({ code: "repeat", block: -1, path: rp.b.path, text: rp.b.text, msg: "같은 말이 두 자리에 있습니다: " + rp.b.text }); });
    var hard = issues.filter(function (x) { return x.code !== "empty"; });
    return { ok: !hard.length, issues: issues, fill: Math.round(fill * 100) / 100, minFont: minFont === 1e9 ? 0 : Math.round(minFont * 10) / 10, step: +slideEl.dataset.step || 0 };
  }

  g.DeckFree = { render: render, settle: settle, overflowWhy: overflowWhy, measure: measure, openAnswers: openAnswers, MIN_H: MIN_H, picInner: picInner };
})(typeof window !== "undefined" ? window : globalThis);

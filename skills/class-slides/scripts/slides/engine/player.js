/* 발표 엔진: 장면 넘기기, 단계 공개, 교사 메모, 장면 목록, 발표자 화면, 교실 도구.
   앱의 발표 화면과 내보낸 HTML 파일이 함께 쓴다. DeckRender, DeckThemes가 먼저 있어야 한다.
   (내보내기는 이 파일 하나만 넣으므로 나누지 않았다.) */
(function (g) {
  "use strict";
  var W = 1600, H = 900;
  var R = g.DeckRender;
  var IDLE_MS = 3000, HELLO_MS = 2000, LOST_MS = 3000, ZOOM = 2;
  var PEN_COLORS = ["#ffd84d", "#ff5b4f", "#4fd1c5", "#5aa9ff", "#ffffff", "#111111"];
  /* 조작 막대 아이콘 (선 아이콘, 글자색을 따름) */
  function svg(d) { return '<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">' + d + "</svg>"; }
  var ICON = {
    prev: svg('<path d="M15 5l-7 7 7 7"/>'),
    next: svg('<path d="M9 5l7 7-7 7"/>'),
    pen: svg('<path d="M4 20l4-1 11-11-3-3L5 16l-1 4z"/><path d="M14 6l3 3"/>'),
    zoom: svg('<circle cx="10.5" cy="10.5" r="6.5"/><path d="M20 20l-4.8-4.8M10.5 7.5v6M7.5 10.5h6"/>'),
    laser: svg('<circle cx="12" cy="12" r="3.2"/><path d="M12 2.5v3M12 18.5v3M2.5 12h3M18.5 12h3M5.3 5.3l2.1 2.1M16.6 16.6l2.1 2.1M5.3 18.7l2.1-2.1M16.6 7.4l2.1-2.1"/>'),
    pick: svg('<rect x="3.5" y="3.5" width="17" height="17" rx="3.5"/><circle cx="8.5" cy="8.5" r="1.2" fill="currentColor"/><circle cx="15.5" cy="15.5" r="1.2" fill="currentColor"/><circle cx="12" cy="12" r="1.2" fill="currentColor"/>'),
    index: svg('<rect x="3.5" y="3.5" width="7" height="7" rx="1.5"/><rect x="13.5" y="3.5" width="7" height="7" rx="1.5"/><rect x="3.5" y="13.5" width="7" height="7" rx="1.5"/><rect x="13.5" y="13.5" width="7" height="7" rx="1.5"/>'),
    notes: svg('<path d="M6 3.5h9l3.5 3.5v13.5H6z"/><path d="M9 11h6M9 15h6M9 7.5h3"/>'),
    presenter: svg('<rect x="2.5" y="4" width="13" height="10" rx="1.5"/><rect x="17.5" y="7" width="4" height="7" rx="1"/><path d="M6 20h6M9 14v6"/>'),
    fs: svg('<path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/>'),
    help: svg('<circle cx="12" cy="12" r="9"/><path d="M9.6 9.3a2.5 2.5 0 0 1 4.8.9c0 1.7-2.4 2.2-2.4 3.8"/><circle cx="12" cy="17.2" r=".6" fill="currentColor"/>')
  };
  var CLOCK = '<svg width="1em" height="1em" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" style="vertical-align:-.12em"><circle cx="12" cy="13" r="8"/><path d="M12 9v4l3 2M9 2h6"/></svg>';

  function el(tag, cls, html) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (html != null) e.innerHTML = html;
    return e;
  }
  function fmt(sec) {
    sec = Math.max(0, sec);
    var m = Math.floor(sec / 60), s = sec % 60;
    return (m < 10 ? "0" : "") + m + ":" + (s < 10 ? "0" : "") + s;
  }
  function addStyle(css) { var st = el("style"); st.textContent = css; document.head.appendChild(st); }
  function store(key, val) { try { if (val === undefined) return localStorage.getItem(key); localStorage.setItem(key, val); } catch (err) { return null; } return null; }
  function slideLabel(s) { return R.plain(s.title || s.label || R.TYPES[s.type] || "").replace(/\*\*|==/g, ""); }

  function Player(root, deck, theme, opts) {
    this.root = root; this.deck = deck; this.opts = opts || {};
    this.i = 0; this.step = 0; this.t0 = Date.now();
    this.th = g.DeckThemes.resolve(theme);
    this.chan = "BroadcastChannel" in g ? new BroadcastChannel("pan-deck-" + (deck.id || "x")) : null;
    this.presenter = /presenter/.test(location.hash);
    this.zoomPt = null; this.zoomArm = false; this.numBuf = "";
    /* PowerPoint 안 장면(.pptm 내보내기): 장면 하나만 보이고, 단계가 끝나면 PowerPoint 의 다음·이전 장으로 넘긴다 */
    this.ppt = this.opts.ppt > 0 ? this.opts.ppt - 1 : -1;
    if (this.ppt >= 0) this.pptSetup();
    addStyle(this.th.css);
    this.watchVideos();
    if (this.presenter) this.buildPresenter(); else this.buildAudience();
    this.listen();
  }

  /* ---------- 동영상: 파일을 못 불러오면 상자에 missing 표시, 장면을 떠나면 멈춤 ---------- */
  Player.prototype.watchVideos = function () {
    /* error 이벤트는 거품이 일지 않으므로 포착 단계에서 받는다 */
    this.root.addEventListener("error", function (e) {
      var v = e.target, box = v && v.tagName === "VIDEO" && v.closest(".obj-v");
      if (box) box.classList.add("missing");
    }, true);
    this.root.addEventListener("loadedmetadata", function (e) {
      var v = e.target, box = v && v.tagName === "VIDEO" && v.closest(".obj-v");
      if (box) box.classList.remove("missing");
    }, true);
  };
  Player.prototype.checkVideos = function (scope) {
    [].forEach.call(scope.querySelectorAll(".obj-v video"), function (v) {
      var box = v.closest(".obj-v");
      if (v.error || (v.networkState === 3 && v.readyState === 0)) box.classList.add("missing");
    });
  };
  Player.prototype.pauseOthers = function () {
    var cur = this.i;
    this.wraps.forEach(function (w, k) {
      if (k === cur) return;
      [].forEach.call(w.querySelectorAll("video"), function (v) { if (!v.paused) v.pause(); });
    });
  };

  /* ---------- 청중 화면 ---------- */
  Player.prototype.buildAudience = function () {
    var self = this, d = this.deck;
    document.body.classList.add("pl-body");
    var vp = el("div", "pl-viewport");
    var stage = el("div", this.th.cls + " pl-stage");
    d.slides.forEach(function (s, i) {
      var wrap = el("div", "pl-slide", R.slideHTML(d, s, i, { student: self.opts.student }));
      stage.appendChild(wrap);
    });
    vp.appendChild(stage);
    this.root.appendChild(vp);
    this.stage = stage;
    this.wraps = [].slice.call(stage.children);
    this.buildBar();
    this.wire(stage);
    this.addTimers();
    this.layout();
    addEventListener("resize", function () { self.layout(); });
    this.tools();
    this.pointerTools();
    /* 시네마틱 덱: 분위기 표시 · A 자동 재생 · V 효과 끄기 (engine/cine/cine-run.js) */
    if (g.CineRun) g.CineRun.mount(this);
    var fitAll = function () {
      self.wraps.forEach(function (w) { R.fit(w.firstElementChild); });
      /* 답을 펼쳐 둔 장면이 다시 맞춘 뒤 넘치면 답을 띠로 옮긴다 */
      var cur = self.wraps[self.i];
      if (cur && cur.querySelector(".slide.qa-open.crowded")) self.paint();
    };
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(fitAll); else setTimeout(fitAll, 300);
    setTimeout(fitAll, 1500);
    /* 사진이 늦게 뜨면 그 장면만 다시 맞춘다 (사진 크기가 정해지기 전에 잰 배치를 바로잡기, 2026-12-01) */
    [].forEach.call(stage.querySelectorAll(".slide img"), function (im) {
      if (im.complete) return;
      im.addEventListener("load", function () { var sl = im.closest(".slide"); if (sl) R.fit(sl); }, { once: true });
    });
    setTimeout(function () { self.checkVideos(self.stage); }, 1200);
    /* 주소 #s=7.2 = 7번째 장면의 2단계 (새로 고침해도 그 자리에서 다시 시작) */
    var hm = location.hash.match(/s=(\d+)(?:\.(\d+))?/) || [];
    var start = this.ppt >= 0 ? this.ppt : parseInt(hm[1] || "1", 10) - 1;
    this.go(Math.max(0, Math.min(start, d.slides.length - 1)), 0, true);
    var startStep = parseInt(hm[2] || "0", 10);
    if (startStep > 0) { this.step = Math.min(startStep, this.stepsOf(this.i).total); this.paint(); this.send(); }
    setInterval(function () { self.timerEl.textContent = fmt(Math.floor((Date.now() - self.t0) / 1000)); }, 1000);
  };

  /* 장면 크기: 화면에 맞추고, 돋보기가 켜져 있으면 누른 자리를 중심으로 2배 */
  Player.prototype.layout = function () {
    var barH = document.body.classList.contains("pl-hidebar") ? 0 : this.bar.offsetHeight;
    var k = Math.min(innerWidth / W, (innerHeight - barH) / H), z = this.zoomPt;
    var tf = "translate(-50%,-50%)";
    if (z) tf += " translate(" + (-k * (z[0] - W / 2)) + "px," + (-k * (z[1] - H / 2)) + "px) scale(" + (k * ZOOM) + ")";
    else tf += " scale(" + k + ")";
    this.stage.style.transform = tf;
    this.stage.style.top = ((innerHeight - barH) / 2) + "px";
    document.documentElement.style.setProperty("--pl-barh", barH + "px");
    this.baseK = k;
  };

  Player.prototype.buildBar = function () {
    var self = this, d = this.deck;
    var bar = el("nav", "pl-bar");
    bar.setAttribute("aria-label", "발표 조작");
    /* 동영상 재생기처럼: 맨 위 가장자리에 장 진행 띠(눌러서 장 이동) | 왼쪽 넘기기와 '몇 번째 · 지금 장' | 오른쪽 도구 묶음.
       아이콘 단추는 모두 같은 크기, 이름은 말풍선과 화면 읽기 이름으로 */
    var ib = function (act, label, key) { return '<button class="pl-ic" data-act="' + act + '" title="' + label + (key ? " (" + key + ")" : "") + '" aria-label="' + label + '">' + ICON[act] + "</button>"; };
    bar.innerHTML =
      '<div class="pl-prog"><div class="pl-chaps" role="group" aria-label="장으로 가기"></div></div>' +
      '<div class="pl-grp pl-nav">' +
        '<button class="pl-ic" data-act="prev" title="이전 (←)" aria-label="이전">' + ICON.prev + "</button>" +
        '<button class="pl-btn pl-next" data-act="next" title="다음 (→, Space)">다음' + ICON.next + "</button>" +
        '<span class="pl-where"><span class="pl-pos" aria-live="polite"></span><span class="pl-chname"></span></span>' +
      "</div>" +
      '<div class="pl-grp pl-tools">' + ib("pen", "판서 펜", "D") + ib("zoom", "돋보기", "Z") + ib("laser", "레이저 포인터", "L") + ib("pick", "번호 뽑기", "R") + "</div>" +
      '<button class="pl-time pl-timer" data-act="timer" title="지난 시간 · 누르면 처음부터">00:00</button>' +
      '<div class="pl-grp">' + ib("index", "장면 목록", "G") + (this.opts.student ? "" : ib("notes", "메모", "N") + ib("presenter", "발표자 화면", "P")) + "</div>" +
      '<div class="pl-grp">' + ib("fs", "전체 화면", "F") + ib("help", "단축키 도움말", "?") + "</div>";
    this.root.appendChild(bar);
    this.bar = bar;
    this.posEl = bar.querySelector(".pl-pos");
    this.timerEl = bar.querySelector(".pl-timer");
    /* opts.noTimer: 지난 시간 단추를 숨긴다 (앱 환경설정 · 발표 · 타이머 보이기) */
    if (this.opts.noTimer) this.timerEl.style.display = "none";
    this.chNameEl = bar.querySelector(".pl-chname");
    var chaps = bar.querySelector(".pl-chaps");
    /* 장마다 한 칸: 칸 너비는 그 장의 장면 수에 비례, 지나온 칸은 채워진다. 이름은 말풍선과 위쪽 글자로 */
    (d.chapters || []).forEach(function (name, ci) {
      var idx = []; d.slides.forEach(function (s, i) { if ((+s.ch || 0) === ci) idx.push(i); });
      if (!idx.length) return;
      var b = el("button", "");
      b.dataset.ch = ci; b.dataset.first = idx[0]; b.dataset.last = idx[idx.length - 1];
      b.style.flexGrow = idx.length;
      b.title = name + " (" + idx.length + "장)";
      b.setAttribute("aria-label", name + "로 가기");
      b.innerHTML = "<i></i>";
      b.addEventListener("click", function () { self.go(idx[0], 0); });
      chaps.appendChild(b);
    });
    this.chapBtns = [].slice.call(chaps.children);
    bar.addEventListener("click", function (e) {
      var b = e.target.closest("[data-act]");
      if (b) self.act(b.dataset.act);
    });
    this.notes = el("aside", "pl-notes");
    this.notes.hidden = true;
    this.root.appendChild(this.notes);
    this.help = el("div", "pl-help", this.helpHTML());
    this.help.hidden = true;
    this.help.addEventListener("click", function () { self.help.hidden = true; });
    this.root.appendChild(this.help);
    this.cover = el("div", "pl-cover");
    this.cover.hidden = true;
    this.cover.addEventListener("click", function () { self.cover.hidden = true; });
    this.root.appendChild(this.cover);
    this.index = el("div", "pl-index");
    this.index.hidden = true;
    this.root.appendChild(this.index);
    this.toastEl = el("div", "pl-toast");
    this.toastEl.hidden = true;
    this.root.appendChild(this.toastEl);
  };

  /* ? 도움말: 키별 표 */
  Player.prototype.helpHTML = function () {
    function K(keys) { return "<kbd>" + keys.split(" ").join("</kbd> <kbd>") + "</kbd>"; }
    var rows = [
      ["넘기기", [[K("→ Space Enter PageDown"), "다음 (단계가 남았으면 단계부터)"], [K("← Backspace PageUp"), "이전"], [K("Home End"), "처음 · 끝 장면"], [K("숫자") + " + " + K("Enter"), "그 번호 장면으로 (예: 12 Enter)"], [K("O G"), "장면 목록 (그림 격자)"]]],
      ["화면", [[K("F"), "전체 화면"], [K("B ."), "검은 화면 (한 번 더 누르면 돌아옴)"], [K("W"), "흰 화면"], [K("H"), "조작부 숨기기 · 보이기"], [K("N"), "교사 메모"], [K("P"), "발표자 화면 열기"]]],
      ["도구", [[K("D"), "판서 펜 켜고 끄기"], [K("M"), "형광펜"], [K("E"), "지우개 (그은 선 하나씩)"], [K("C"), "이 장면의 판서 모두 지우기"], [K("Z"), "돋보기: 마우스 자리를 2배로 (다시 누르면 풀기)"], [K("L"), "레이저 포인터"], [K("R"), "번호 뽑기"], [K("Esc"), "열린 창 닫기 · 돋보기 풀기 · 펜 끄기"]]],
      ["눌러서 쓰기", [["사진", "눌러서 크게 보기"], ["질문 · 확인 문제", "눌러서 답 열기"], ["동영상", "누르거나 Space로 재생 · 멈춤 (장면은 안 넘어감)"], [K("?"), "이 도움말"]]]
    ];
    var h = "<h3>단축키</h3><table>";
    rows.forEach(function (grp) {
      h += '<tr><th colspan="2">' + grp[0] + "</th></tr>";
      grp[1].forEach(function (r) { h += "<tr><td>" + r[0] + "</td><td>" + r[1] + "</td></tr>"; });
    });
    return h + '</table><p class="pl-help-x">아무 곳이나 누르거나 ? 를 다시 누르면 닫힙니다</p>';
  };

  /* 장면 목록: 작은 그림 격자 (처음 열 때 한 번 만든다) */
  Player.prototype.buildIndex = function () {
    var self = this, d = this.deck;
    if (!this._ix) {
      var html = '<div class="pl-ix-top"><h2>장면 목록</h2><span>누르면 바로 이동 · O, G 또는 Esc로 닫기</span></div>', groups = {};
      d.slides.forEach(function (s, i) { var c = +s.ch || 0; (groups[c] = groups[c] || []).push(i); });
      Object.keys(groups).forEach(function (c) {
        html += '<section><h3>' + R.esc((d.chapters || [])[c] || "") + '</h3><div class="pl-ix-grid">';
        groups[c].forEach(function (i) {
          html += '<button data-i="' + i + '"><span class="pl-th"></span><span class="pl-ix-t"><b>' + (i + 1) + "</b><span>" + (d.slides[i].appendix ? "[부록] " : "") + R.esc(slideLabel(d.slides[i])) + "</span></span></button>";
        });
        html += "</div></section>";
      });
      this.index.innerHTML = html;
      [].forEach.call(this.index.querySelectorAll("button[data-i]"), function (b) {
        var i = +b.dataset.i;
        var st = el("div", self.th.cls + " pr-stage", R.slideHTML(d, d.slides[i], i, { student: self.opts.student }));
        [].forEach.call(st.querySelectorAll(".f"), function (e) { e.classList.add("on"); });
        [].forEach.call(st.querySelectorAll("video"), function (v) { v.removeAttribute("src"); v.removeAttribute("controls"); v.preload = "none"; });
        st.style.transform = "scale(" + (260 / W) + ")";
        b.querySelector(".pl-th").appendChild(st);
        b.addEventListener("click", function () { self.index.hidden = true; self.go(i, 0); });
      });
      this._ix = true;
    }
    [].forEach.call(this.index.querySelectorAll("button[data-i]"), function (b) { b.classList.toggle("cur", +b.dataset.i === self.i); });
  };
  Player.prototype.toggleIndex = function () {
    this.index.hidden = !this.index.hidden;
    if (this.index.hidden) return;
    this.buildIndex();
    var c = this.index.querySelector("button.cur");
    if (c) c.scrollIntoView({ block: "center" });
  };

  Player.prototype.act = function (a) {
    var self = this;
    if (a === "prev") this.prev();
    else if (a === "next") this.next();
    else if (a === "index") this.toggleIndex();
    else if (a === "notes") { this.notes.hidden = !this.notes.hidden; this.paintNotes(); }
    else if (a === "timer") { this.t0 = Date.now(); this.timerEl.textContent = "00:00"; this.send(); }
    else if (a === "presenter") { g.open(location.href.split("#")[0] + "#presenter", "pan-presenter", "width=1280,height=760"); setTimeout(function () { self.send(); }, 800); }
    /* opts.fsToggle: 앱 창이 대신 전체 화면을 맡았으면 그쪽에서 끈다 (true를 돌려주면 여기서는 하지 않음) */
    else if (a === "fs" && this.opts.fsToggle && this.opts.fsToggle()) return;
    else if (a === "fs") { if (document.fullscreenElement) document.exitFullscreen(); else document.documentElement.requestFullscreen().catch(function () {}); }
    else if (a === "help") this.help.hidden = !this.help.hidden;
    else if (a === "pen") this.penToggle();
    else if (a === "zoom") this.zoomButton();
    else if (a === "laser") this.laserToggle();
    else if (a === "pick") this.pick();
  };

  Player.prototype.toast = function (msg, ms) {
    var self = this;
    this.toastEl.textContent = msg;
    this.toastEl.hidden = false;
    clearTimeout(this._tt);
    if (ms !== 0) this._tt = setTimeout(function () { self.toastEl.hidden = true; }, ms || 2200);
  };

  Player.prototype.paintNotes = function () {
    if (!this.notes || this.notes.hidden) return;
    var s = this.deck.slides[this.i];
    this.notes.innerHTML = "<h4>메모 · " + (this.i + 1) + "장</h4><div>" + (R.md(s.notes || "메모가 없습니다.")) + "</div>";
  };

  /* 장면 안의 단계: .f[data-s] 요소, 그다음 질문 답(data-a), 그다음 확인 문제 정답 */
  Player.prototype.stepsOf = function (i) {
    var w = this.wraps[i];
    var n = 0, exit = 0;
    /* 시네마틱이 빠지는 클릭(c-exit)은 답이 있으면 답 첫 클릭이 대신한다: 내용 단계에 세지 않는다 */
    [].forEach.call(w.querySelectorAll(".f[data-s]"), function (e) {
      if (e.classList.contains("c-exit")) exit = Math.max(exit, +e.dataset.s); else n = Math.max(n, +e.dataset.s);
    });
    var extra = w.querySelectorAll("[data-a]").length + w.querySelectorAll('.quiz[data-answer]:not([data-answer="-1"])').length;
    if (!extra) n = Math.max(n, exit);
    return { base: n, total: n + extra };
  };

  Player.prototype.paint = function () {
    var w = this.wraps[this.i], st = this.step, info = this.stepsOf(this.i);
    [].forEach.call(w.querySelectorAll(".f[data-s]"), function (e) { e.classList.toggle("on", +e.dataset.s <= st); });
    if (g.CineRun) g.CineRun.paint(w, st);
    runCounts(w);
    var k = info.base, openQs = [];
    [].forEach.call(w.querySelectorAll("[data-a]"), function (q) {
      k += 1;
      if (st >= k || q._open) openQs.push(q);
    });
    /* 단계를 넘기면 앞 질문을 눌러 띠에 다시 띄운 답은 놓고, 새로 연 답을 띠에 띄운다 */
    if (w._qaAt !== st) { w._qaAt = st; w._qaFront = null; }
    paintAnswers(w, openQs);
    /* 답이 열리면 아래 띠 효과(생각할 시간·질문 상자·흐르는 글)는 빠진다: 답을 덮지 않게 (2026-12-07) */
    if (w.firstElementChild) w.firstElementChild.classList.toggle("c-qa", openQs.length > 0);
    /* 답이 열려 질문 상자가 빠졌으면 내용도 돌아와야 한다: 답 상태가 정해진 뒤 비켜 주기를 다시 셈 */
    if (g.CineRun && g.CineRun.stage && w.firstElementChild) g.CineRun.stage(w.firstElementChild);
    [].forEach.call(w.querySelectorAll('.quiz[data-answer]:not([data-answer="-1"])'), function (q) {
      k += 1;
      /* 참·거짓으로 못 박는다: toggle 의 둘째 값이 undefined 면 '뒤집기'가 되어, 그릴 때마다 열림 표시가 켜졌다 꺼졌다 했다 */
      var open = !!(st >= k || q._open);
      q.classList.toggle("revealed", open);
      /* 정답은 정답 보기 그 자리에 표시하고(강조색 + ✓ + 튀어나옴, 다른 보기는 흐리게 — CSS), 해설은 보기 묶음 바로 아래 한 줄로 놓는다
         (2026-12-01 사용자: "정답 팝업도 적절한 위치에", "해설이 길면 꼴보기도 싫어" — 예전에는 장면 아래 띠가 보기를 덮으며 여러 줄로 떴다).
         해설 줄은 내용 흐름 안에 있어 발표 화면·그림·PPT가 같은 모습이고, 장면 맞춤(layout.js reserveOf)이 그 자리를 미리 비워 둔다 */
      var ex = q._exp;
      if (open && !ex) {
        var opt = q.querySelectorAll(".opt")[+q.dataset.answer];
        if (opt) opt.classList.add("ans");
        ex = el("div", "exp exp-line", '<b aria-label="해설">▲</b><span>' + R.md(q.dataset.exp || "") + "</span>" +
          (q.dataset.expFull ? '<button type="button" class="exp-more">자세히</button>' : ""));
        q._exp = ex;
        if (!q.dataset.exp) return;                       /* 해설 글이 없으면 정답 표시만 */
        q.insertAdjacentElement("afterend", ex);
        var sl = q.closest(".slide"), fitEl = q.closest(".fit"), zone = fitEl && fitEl.querySelector(":scope > .zone");
        if (!sl || !zone || document.documentElement.classList.contains("shot")) return;   /* 찍을 때는 뒤이어 장면 전체를 다시 맞춘다 */
        /* 비워 둔 자리(내용 칸 아래 여백)를 해설 줄이 차지한 만큼 돌려준다: 다른 글이 움직이지 않는다. 그래도 넘치면 장면을 다시 맞춘다 */
        var held = parseFloat(zone.style.paddingBottom) || 0;
        if (held) zone.style.paddingBottom = Math.max(0, held - ex.offsetHeight - (parseFloat(getComputedStyle(zone).rowGap) || 0)) + "px";
        if (g.DeckLayout && g.DeckLayout.overflow(fitEl)) {
          R.fit(sl);
          /* 보기와 <보기> 상자로 장면이 이미 꽉 차 한 줄 자리도 없으면 해설 줄은 띄우지 않는다(정답 도장만).
             보기를 덮는 띠로 띄우지 않으려는 것이고, 해설은 교사 메모에 있다 */
          if (sl.classList.contains("crowded")) { ex.remove(); R.fit(sl); }
        }
      } else if (!open && ex) {
        var had = ex.isConnected, slide = q.closest(".slide");
        ex.remove(); q._exp = null;
        var dock = w.querySelector(".body > .exp-dock"); if (dock) dock.remove();
        [].forEach.call(q.querySelectorAll(".opt.ans"), function (o) { o.classList.remove("ans"); });
        if (had && slide) R.fit(slide);                   /* 해설 자리를 다시 비워 둔 배치로 */
      }
    });
  };

  /* 질문 답 펼치기 (2026-12-01 사용자 요청: 답 여러 개가 장면 아래 같은 자리에 겹쳐 지저분했다).
     - 답은 제 질문 바로 아래에 펼친다. 그래서 답이 여러 개여도 서로 겹치지 않고, 어느 질문의 답인지 바로 보인다
     - 펼치면 장면이 넘칠 때만 장면 아래 띠(.qa-dock)에 띄운다. 띠는 한 장면에 하나뿐이고 가장 나중에 연 답만 보인다.
       띠에 뜬 답의 질문에는 .qa-cur 표시를 붙여 어느 질문의 답인지 알 수 있게 한다
     - 띠에 가려진 앞 질문을 누르면 그 답을 띠에 다시 띄운다 (Player.wire) */
  function paintAnswers(w, openQs) {
    var all = w.querySelectorAll("[data-a]");
    var sl = w.querySelector(".slide");
    [].forEach.call(all, function (q) {
      if (openQs.indexOf(q) >= 0) return;
      var b = q.querySelector(".qa");
      if (b) b.remove();
      q._docked = false;
      q.classList.remove("qa-cur");
    });
    if (w._qaFront && openQs.indexOf(w._qaFront) < 0) w._qaFront = null;
    /* 그림·PPT로 찍을 때(html.shot)는 띠에 띄우지 않고 늘 제 질문 아래 흐름에 둔다: 띠는 장면 위에 겹쳐 떠서
       모든 단계를 켜고 찍으면 질문을 덮었다(2026-12-01 math-06). 장면 맞춤(fit)이 답까지 재어 배치한다. 발표 화면은 그대로 */
    var shot = document.documentElement.classList.contains("shot");
    openQs.forEach(function (q) {
      if (q._docked) return;
      var fit = q.closest(".fit");
      /* 내용 칸(.zone): 답이 내용 칸 아래 끝(띠 위)을 넘으면 넘침이다 */
      var zone = fit ? fit.querySelector(":scope > .zone") : null;
      var room = zone || fit;
      var before = room ? room.scrollHeight - room.clientHeight : 0;
      var cell = q.parentNode && q.parentNode.closest(".reading,.split,.embed-wrap");
      var cellBefore = cell ? cell.scrollHeight - cell.clientHeight : 0;
      var box = q.querySelector(":scope > .qa"), fresh = !box;
      if (fresh) {
        box = el("div", "qa", "<b>답</b>" + R.md(q.dataset.a));
        q.appendChild(box);
        /* 장면을 맞출 때 답 자리로 비워 둔 아래 여백(layout.js reserveOf)을 답이 차지한 만큼 돌려준다: 답이 그 자리에 들어가 다른 글이 움직이지 않는다 */
        var held = zone && q.parentNode === zone ? parseFloat(zone.style.paddingBottom) || 0 : 0;
        if (held && !shot) zone.style.paddingBottom = Math.max(0, held - box.offsetHeight - 8) + "px";
      }
      if (shot || !fit || !sl) return;
      /* 넘침: 장면 전체가 넘치거나, 답이 든 칸(자료 읽기·사진 옆 칸)이 눌려 넘치거나, 답이 아래 띠에 닿으면 */
      var over = function () {
        if (room.scrollHeight - room.clientHeight > Math.max(2, before)) return true;
        var key = fit.querySelector(":scope > .band");
        if (key && key.offsetHeight && (q.compareDocumentPosition(key) & 4) && box.getBoundingClientRect().bottom > key.getBoundingClientRect().top + 1) return true;
        return !!(cell && cell.scrollHeight - cell.clientHeight > Math.max(3, cellBefore + 1));
      };
      /* 답이 펼쳐진 장면(.qa-open)은 다시 맞출 때 답까지 재어 배치한다 */
      var wasOpen = sl.classList.contains("qa-open");
      sl.classList.add("qa-open");
      if (fresh ? over() : sl.classList.contains("crowded")) {
        /* 내용 묶음을 가운데에 두려고 위에 준 여백(layout.js settle)이 있으면 먼저 거둬 답 자리를 만든다 */
        if (zone && zone.style.paddingTop) zone.style.paddingTop = "";
        if (!fresh || over()) {
          /* 그래도 자리가 없으면 답을 둔 채 장면을 다시 맞춰 본다(본문 한 단계·그림 칸). 그래도 넘칠 때만 장면 아래 띠로 띄운다 */
          R.fit(sl);
          if (sl.classList.contains("crowded")) {
            box.remove(); q._docked = true;
            if (!wasOpen && !sl.querySelector(".qwrap > .qa")) sl.classList.remove("qa-open");
            R.fit(sl);
          }
        }
      }
    });
    /* 펼친 답이 하나도 없으면 장면을 답 없는 배치로 되돌린다 */
    if (sl && sl.classList.contains("qa-open") && !sl.querySelector(".qwrap > .qa")) { sl.classList.remove("qa-open"); R.fit(sl); }
    var front = w._qaFront && w._qaFront._docked ? w._qaFront : null;
    if (!front) openQs.forEach(function (q) { if (q._docked) front = q; });
    var body = w.querySelector(".body"), dock = body && body.querySelector(":scope > .qa-dock");
    [].forEach.call(all, function (q) { q.classList.toggle("qa-cur", q === front); });
    if (dock && dock._q !== front) { dock.remove(); dock = null; }
    if (front && !dock && body) {
      dock = el("div", "qa qa-dock", "<b>답</b>" + R.md(front.dataset.a));
      dock._q = front;
      body.appendChild(dock);
    }
  }

  /* ---- 움직임: 숫자가 0부터 올라가기, 장면 넘김 효과 ---- */
  function reduceMotion() { return !!(g.matchMedia && g.matchMedia("(prefers-reduced-motion: reduce)").matches) || document.documentElement.classList.contains("shot"); }
  /* 숫자 칸(.cnt)의 숫자를 0(연도는 조금 앞)에서 제 값까지 올린다. 서식이 든 칸은 그대로 둔다 */
  function countUp(el) {
    if (el._counted) return;
    el._counted = true;
    if (el._final == null) el._final = el.innerHTML;
    var txt = el.textContent, m = /\d[\d,]*(?:\.\d+)?/.exec(txt);
    if (!m || el.children.length || reduceMotion()) return;
    var raw = m[0], target = parseFloat(raw.replace(/,/g, ""));
    if (!(target > 0)) return;
    var dec = (raw.split(".")[1] || "").length, comma = raw.indexOf(",") >= 0;
    var year = !comma && !dec && /^\d{4}$/.test(raw) && target >= 1000 && target <= 2200;
    var start = year ? target - Math.min(40, target) : 0;
    var pre = txt.slice(0, m.index), post = txt.slice(m.index + raw.length);
    var dur = year ? 900 : Math.min(1700, 700 + String(Math.round(target)).length * 140), t0 = 0;
    function fmt(v) { var s = v.toFixed(dec); return comma ? Number(s).toLocaleString("ko-KR", { minimumFractionDigits: dec, maximumFractionDigits: dec }) : s; }
    function tick(now) {
      if (!t0) t0 = now;
      var k = Math.min(1, (now - t0) / dur), e = 1 - Math.pow(1 - k, 3);
      el.textContent = pre + fmt(start + (target - start) * e) + post;
      if (k < 1) el._raf = requestAnimationFrame(tick); else { el.innerHTML = el._final; el._raf = 0; }
    }
    el.textContent = pre + fmt(start) + post;
    el._raf = requestAnimationFrame(tick);
  }
  /* 장면에 들어올 때 숫자를 처음으로 되돌려, 보일 때 다시 올라가게 한다 */
  function resetCounts(w) {
    [].forEach.call(w.querySelectorAll(".cnt"), function (e) {
      if (e._raf) cancelAnimationFrame(e._raf);
      if (e._final != null) e.innerHTML = e._final;
      e._raf = 0; e._counted = false;
    });
  }
  /* 지금 보이는 숫자 칸만 올린다 (하나씩 나오는 칸은 나온 뒤에) */
  function runCounts(w) {
    [].forEach.call(w.querySelectorAll(".cnt"), function (e) {
      var f = e.closest(".f");
      if (!f || f.classList.contains("on")) countUp(e);
    });
  }
  /* 이어 옮기기(morph): 앞뒤 장면의 같은 역할 요소(제목·머리글·사진·큰 글)가 제자리로 옮겨 가며 바뀐다 */
  var MORPH = [[".slide .title", "tpm-title"], [".slide .eyebrow", "tpm-eyebrow"], [".slide figure.ph", "tpm-pic"], [".slide .big", "tpm-big"]];
  function morphTag(w, on) {
    if (!w) return;
    MORPH.forEach(function (p) { var e = w.querySelector(p[0]); if (e) e.style.viewTransitionName = on ? p[1] : ""; });
  }
  var TRANS = ["slide", "fade", "zoom", "push", "morph", "none"];
  function transOf(s) { return s && TRANS.indexOf(s.trans) >= 0 ? s.trans : "slide"; }

  /* 장면 넘김 효과: 앞으로 갈 때는 들어오는 장면의 효과, 뒤로 갈 때는 나가는 장면의 효과를 쓴다 */
  Player.prototype.go = function (i, step, instant) {
    var to = Math.max(0, Math.min(i, this.deck.slides.length - 1)), from = this.i, self = this;
    var trSlide = this.deck.slides[to >= from ? to : from], tr = transOf(trSlide);
    if (g.CineRun) tr = g.CineRun.trans(this.deck, trSlide, tr);
    if (!instant && to !== from && tr === "morph" && document.startViewTransition && this.wraps[from] && !reduceMotion()) {
      var old = this.wraps[from];
      morphTag(old, true);
      var vt = document.startViewTransition(function () { morphTag(old, false); self.goNow(i, step, true, tr); morphTag(self.wraps[self.i], true); });
      var done = function () { morphTag(self.wraps[self.i], false); };
      vt.finished.then(done, done);
      return;
    }
    this.goNow(i, step, instant, tr);
  };
  /* 움직이는 그림: 지금 장면 것만 움직이고 지나간 장면은 멈춘다 (그림 찍기·인쇄 모드에서는 정지 그림 그대로) */
  Player.prototype.liveSims = function () {
    var S = g.TeachwrightSims, self = this;
    if (!S || document.documentElement.classList.contains("shot")) return;
    this.wraps.forEach(function (w, k) { if (k !== self.i) { try { S.unmountIn(w); } catch (e) { /* 무시 */ } } });
    try { S.mountIn(this.wraps[this.i]); } catch (e) { /* 움직이는 그림이 실패해도 정지 그림은 남는다 */ }
  };
  Player.prototype.goNow = function (i, step, instant, tr) {
    var prevI = this.i;
    this.i = Math.max(0, Math.min(i, this.deck.slides.length - 1));
    this.step = step === "end" ? this.stepsOf(this.i).total : (step || 0);
    var self = this, dir = this.i >= prevI ? 1 : -1;
    this.stage.dataset.trans = tr === "morph" ? "fade" : (tr || "slide");
    if (prevI !== this.i) resetCounts(this.wraps[this.i]);
    this.wraps.forEach(function (w, k) {
      w.classList.toggle("cur", k === self.i);
      w.classList.toggle("before", k < self.i);
      if (instant) w.classList.add("instant"); else w.classList.remove("instant");
    });
    this.stage.dataset.dir = dir;
    this.pauseOthers();
    this.liveSims();
    if (g.CineRun) g.CineRun.go(this, prevI);
    this.checkVideos(this.wraps[this.i]);
    if (this.zoomPt) this.zoomOff();
    this.paint();
    this.posEl.textContent = (this.i + 1) + " / " + this.deck.slides.length;
    var ch = +this.deck.slides[this.i].ch || 0;
    var at = this.i;
    this.chapBtns.forEach(function (b) {
      var f = +b.dataset.first, l = +b.dataset.last;
      b.classList.toggle("cur", +b.dataset.ch === ch);
      /* 칸 안 채움: 지난 장은 가득, 지금 장은 지금 장면까지 */
      var fill = at > l ? 1 : at < f ? 0 : (at - f + 1) / (l - f + 1);
      b.firstChild.style.transform = "scaleX(" + fill + ")";
    });
    if (this.chNameEl) this.chNameEl.textContent = (this.deck.chapters || [])[ch] || "";
    this.paintNotes();
    if (this.ppt < 0) history.replaceState(null, "", "#s=" + (this.i + 1));
    if (this.penDraw) this.penDraw();
    this.send();
  };

  Player.prototype.next = function () {
    var info = this.stepsOf(this.i);
    if (this.step < info.total) {
      if (this.quizGuard(info)) return;
      this.step += 1; this.paint(); this.send(); return;
    }
    if (this.ppt >= 0) { pptNav("next"); return; }
    var j = this.nextMain(this.i, 1);
    if (j >= 0) this.go(j, 0);
  };
  /* 확인 문제 정답은 다음 키 한 번에 열리지 않게 (2026-12-01 베테랑 교사 평가: 리모컨으로 넘기다 학생이 답하기 전에 열림).
     다음 단계가 확인 문제 정답이면 첫 누름은 "한 번 더 누르면 정답" 안내만 띄우고, 6초 안에 한 번 더 누르면 연다.
     PPT 촬영·발표자 화면 따라가기에는 쓰지 않는다 */
  var QUIZ_ARM_MS = 6000;
  Player.prototype.quizGuard = function (info) {
    if (document.documentElement.classList.contains("shot")) return false;
    var w = this.wraps[this.i];
    var quizStart = info.base + w.querySelectorAll("[data-a]").length;
    if (this.step + 1 <= quizStart) return false;
    var key = this.i + ":" + (this.step + 1);
    if (this._quizArm && this._quizArm.key === key && Date.now() - this._quizArm.at < QUIZ_ARM_MS) { this._quizArm = null; return false; }
    this._quizArm = { key: key, at: Date.now() };
    this.toast("한 번 더 누르면 정답이 열려요", 2200);
    return true;
  };

  /* 부록 장면은 넘기기 순서에서 건너뛴다 (장면 목록에서 불러 씀). 지금 부록이면 그대로 이어 간다 */
  Player.prototype.nextMain = function (from, dir) {
    var sl = this.deck.slides, inApp = !!(sl[from] && sl[from].appendix);
    for (var j = from + dir; j >= 0 && j < sl.length; j += dir) if (inApp || !sl[j].appendix) return j;
    return -1;
  };
  Player.prototype.prev = function () {
    if (this.step > 0) { this.step -= 1; this.paint(); this.send(); return; }
    if (this.ppt >= 0) { pptNav("prev"); return; }
    var j = this.nextMain(this.i, -1);
    if (j >= 0) this.go(j, "end");
  };

  Player.prototype.send = function () {
    if (this.chan) this.chan.postMessage({ type: "state", i: this.i, step: this.step, t0: this.t0 });
    /* 지금 자리를 주소에 남긴다: #s=장면.단계 (발표자 화면 주소는 건드리지 않는다) */
    if (!this.presenter && this.ppt < 0 && !document.documentElement.classList.contains("shot")) {
      try { history.replaceState(null, "", "#s=" + (this.i + 1) + (this.step ? "." + this.step : "")); } catch (e) { /* 주소를 못 바꿔도 발표는 이어 간다 */ }
    }
  };

  /* 장면 안의 눌러서 쓰는 요소: 질문, 확인 문제, 카드, 사진 번호, 순서 맞히기 */
  Player.prototype.wire = function (stage) {
    var self = this;
    stage.addEventListener("click", function (e) {
      /* 동영상 위 클릭은 재생 조작에만 쓴다 */
      if (e.target.closest(".obj-v")) return;
      if (self.zoomPt) { self.zoomOff(); return; }
      if (self.zoomArm) { self.zoomAt(e.clientX, e.clientY); return; }
      var q = e.target.closest("[data-a]");
      if (q) {
        var w = self.wraps[self.i];
        /* 띠에 다른 답이 떠 있고 이 질문의 답은 띠 밖으로 밀려나 있으면: 이 답을 띠에 다시 띄운다 */
        if (q._docked && !q.classList.contains("qa-cur")) w._qaFront = q;
        else { q._open = !q._open; if (!q._open) w._qaFront = null; }
        self.paint();
        return;
      }
      if (self.penOn) return;
      var tm = e.target.closest(".act-timer");
      if (tm) { self.timerToggle(tm); return; }
      var img = e.target.closest("figure.ph img");
      if (img && !e.target.closest(".spot")) { self.lightbox(img); return; }
      var voc = e.target.closest(".voc");
      if (voc) { voc.classList.toggle("open"); return; }
      var card = e.target.closest(".card.flip");
      if (card) { card.classList.toggle("open"); return; }
      /* 예전 덱의 긴 해설: 한 줄 옆 '자세히'를 누를 때만 장면 아래 띠로 전체를 보인다(다시 누르거나 띠를 누르면 닫힌다) */
      var more = e.target.closest(".exp-more"), dockEl = e.target.closest(".exp-dock");
      if (more || dockEl) {
        var body = self.wraps[self.i].querySelector(".body"), cur = body && body.querySelector(":scope > .exp-dock");
        if (cur) { cur.remove(); return; }
        var qz = more && more.closest(".zone") && more.closest(".zone").querySelector(".quiz[data-exp-full]");
        if (body && qz) body.appendChild(el("div", "exp exp-dock", "<b>해설</b> " + R.md(qz.dataset.expFull)));
        return;
      }
      var opt = e.target.closest(".opt");
      if (opt) {
        var quiz = opt.closest(".quiz");
        if (quiz.classList.contains("revealed")) return;
        var sel = quiz.querySelector(".opt.sel");
        if (sel === opt && quiz.dataset.answer !== "-1") { quiz._open = true; self.paint(); return; }
        if (sel) sel.classList.remove("sel");
        opt.classList.add("sel");
        return;
      }
      var spot = e.target.closest(".spot");
      if (spot) { self.tip(spot); return; }
      var reset = e.target.closest(".ord-reset");
      if (reset) { self.shuffle(reset.closest(".body").querySelector(".order")); return; }
      var ord = e.target.closest(".ord");
      if (ord) { self.ordClick(ord); return; }
      /* 눌러 쓰는 곳이 아니면 장면을 눌러도 다음으로 넘긴다 (글을 고르는 중이면 넘기지 않는다) */
      if (e.target.closest("a,button,input,select,textarea,video,iframe,.embed-wrap")) return;
      if (String(g.getSelection ? g.getSelection() : "").trim()) return;
      self.next();
    });
    [].forEach.call(stage.querySelectorAll(".order"), function (o) { self.shuffle(o); });
  };

  Player.prototype.tip = function (spot) {
    var fig = spot.parentNode, old = fig.querySelector(".tip");
    if (old) { var same = old._spot === spot; old.remove(); if (same) return; }
    var t = el("div", "tip", "<b>" + R.esc(spot.dataset.h) + "</b>" + R.esc(spot.dataset.t));
    t._spot = spot;
    t.style.left = Math.min(78, Math.max(22, parseFloat(spot.style.left))) + "%";
    t.style.top = spot.style.top;
    fig.appendChild(t);
    spot.classList.add("seen");
  };

  Player.prototype.shuffle = function (box) {
    if (!box) return;
    var items = [].slice.call(box.children);
    for (var i = items.length - 1; i > 0; i--) { var j = Math.floor(Math.random() * (i + 1)); var t = items[i]; items[i] = items[j]; items[j] = t; }
    items.forEach(function (b) { b.classList.remove("ok", "no"); b.dataset.n = ""; box.appendChild(b); });
    box._want = 0;
  };
  Player.prototype.ordClick = function (b) {
    var box = b.parentNode;
    if (b.classList.contains("ok")) return;
    if (+b.dataset.k === (box._want || 0)) { b.classList.add("ok"); box._want = (box._want || 0) + 1; b.dataset.n = box._want; }
    else { b.classList.remove("no"); void b.offsetWidth; b.classList.add("no"); }
  };

  /* ---------- 키보드와 청중·발표자 연락 ---------- */
  Player.prototype.listen = function () {
    var self = this;
    if (this.chan) this.chan.onmessage = function (e) {
      var m = e.data || {};
      if (self.presenter) { if (m.type === "state") self.presenterPaint(m); return; }
      if (m.type === "cmd") {
        if (m.cmd === "next") self.next(); else if (m.cmd === "prev") self.prev();
        else if (m.cmd === "go") self.go(+m.i || 0, 0); else if (m.cmd === "black") self.blank("#000");
        else if (m.cmd === "hello") self.send();
      }
    };
    /* opts.wheel: 마우스 휠로 넘기기 (내리면 다음, 올리면 이전). 목록·메모·도움말 위, 펜·돋보기를 쓰는 중에는 넘기지 않는다 */
    if (this.opts.wheel && !this.presenter) addEventListener("wheel", function (e) {
      if (e.ctrlKey || Math.abs(e.deltaY) < 4) return;
      if (e.target.closest && e.target.closest(".pl-notes,.pl-index,.pl-help,.pl-bar,textarea,input,select")) return;
      if (self.penOn || self.zoomPt || (self.index && !self.index.hidden)) return;
      var now = Date.now();
      if (now - (self.wheelAt || 0) < 450) return;
      self.wheelAt = now;
      if (e.deltaY > 0) self.next(); else self.prev();
    }, { passive: true });
    addEventListener("keydown", function (e) {
      if (e.target.closest && e.target.closest("input,textarea,[contenteditable]")) return;
      if (e.ctrlKey || e.metaKey || e.altKey) return;
      var k = e.key;
      if (self.presenter) {
        if (k === "ArrowRight" || k === " " || k === "PageDown") { e.preventDefault(); self.cmd("next"); }
        else if (k === "ArrowLeft" || k === "PageUp") { e.preventDefault(); self.cmd("prev"); }
        return;
      }
      /* 동영상에 초점이 있으면 Space·Enter는 재생 조작에 맡긴다 */
      if (e.target.tagName === "VIDEO" && (k === " " || k === "Enter")) return;
      /* PowerPoint 안: 넘기기 키만 받는다(장면 고르기·목록·발표자 화면은 PowerPoint 가 맡는다) */
      if (self.ppt >= 0) {
        /* 키 이름이 없이 번호만 오는 경우(쇼 연결·원격 발표기)도 받는다: → Space PgDn Enter ↓ / ← PgUp Backspace ↑ */
        var kc = e.keyCode;
        if (k === "ArrowRight" || k === " " || k === "PageDown" || k === "Enter" || k === "ArrowDown" || kc === 39 || kc === 32 || kc === 34 || kc === 13 || kc === 40) { e.preventDefault(); self.next(); }
        else if (k === "ArrowLeft" || k === "PageUp" || k === "Backspace" || k === "ArrowUp" || kc === 37 || kc === 33 || kc === 8 || kc === 38) { e.preventDefault(); self.prev(); }
        return;
      }
      if (self.numKey(e, k)) return;
      if (k === "ArrowRight" || k === " " || k === "PageDown" || k === "Enter") { e.preventDefault(); self.next(); }
      else if (k === "ArrowLeft" || k === "PageUp" || k === "Backspace") { e.preventDefault(); self.prev(); }
      else if (k === "Home") self.go(0, 0);
      else if (k === "End") self.go(self.deck.slides.length - 1, 0);
      else if (k === "o" || k === "O" || k === "g" || k === "G") self.act("index");
      else if ((k === "n" || k === "N") && !self.opts.student) self.act("notes");
      else if ((k === "p" || k === "P") && !self.opts.student) self.act("presenter");
      else if (k === "f" || k === "F") self.act("fs");
      else if (k === "b" || k === "B" || k === ".") self.blank("#000");
      else if (k === "w" || k === "W") self.blank("#fff");
      else if (k === "h" || k === "H") { document.body.classList.toggle("pl-hidebar"); self.layout(); }
      else if (k === "?") self.act("help");
      else if (k === "d" || k === "D") self.penToggle();
      else if (k === "m" || k === "M") self.penMode("hl");
      else if (k === "e" || k === "E") self.penMode("er");
      else if ((k === "c" || k === "C") && self.penOn) self.penClear();
      else if (k === "z" || k === "Z") self.zoomKey();
      else if (k === "l" || k === "L") self.laserToggle();
      else if (k === "r" || k === "R") self.pick();
      else if (k === "Escape") self.escape();
    });
  };
  Player.prototype.escape = function () {
    if (this.opts.onEscape) this.opts.onEscape();
    this.index.hidden = true; this.help.hidden = true; this.cover.hidden = true;
    if (this.zoomPt) this.zoomOff();
    this.zoomArm = false; document.body.classList.remove("pl-zoomarm");
    if (this.penOn) this.penToggle();
    if (this.lb) { this.lb.remove(); this.lb = null; }
  };
  /* 숫자를 치고 Enter: 그 장면으로 (PowerPoint와 같다) */
  Player.prototype.numKey = function (e, k) {
    var self = this;
    if (/^[0-9]$/.test(k)) {
      e.preventDefault();
      this.numBuf = (this.numBuf + k).slice(0, 3);
      this.toast("이동할 장면 " + this.numBuf + "번 · Enter를 누르세요", 0);
      clearTimeout(this._nt);
      this._nt = setTimeout(function () { self.numBuf = ""; self.toastEl.hidden = true; }, 3000);
      return true;
    }
    if (!this.numBuf) return false;
    var n = parseInt(this.numBuf, 10);
    if (k === "Enter") {
      e.preventDefault();
      this.numBuf = ""; this.toastEl.hidden = true; clearTimeout(this._nt);
      if (n >= 1) this.go(Math.min(n, this.deck.slides.length) - 1, 0);
      return true;
    }
    if (k === "Backspace") {
      e.preventDefault();
      this.numBuf = this.numBuf.slice(0, -1);
      if (this.numBuf) this.toast("이동할 장면 " + this.numBuf + "번 · Enter를 누르세요", 0); else this.toastEl.hidden = true;
      return true;
    }
    if (k === "Escape") { this.numBuf = ""; this.toastEl.hidden = true; return true; }
    return false;
  };
  Player.prototype.blank = function (color) {
    if (!this.cover.hidden && this.cover.style.background === color) { this.cover.hidden = true; return; }
    this.cover.style.background = color;
    this.cover.hidden = false;
  };

  /* ---------- 발표자 화면 ---------- */
  Player.prototype.cmd = function (c, extra) {
    if (this.chan) this.chan.postMessage(Object.assign({ type: "cmd", cmd: c }, extra || {}));
  };
  Player.prototype.buildPresenter = function () {
    var self = this, d = this.deck;
    document.title = "발표자 화면 · " + (d.title || "");
    document.body.classList.add("pr-body");
    this.root.innerHTML = '<div class="pr"><div class="pr-top"><header><b class="pr-title"></b><span class="pr-pos"></span>' +
      '<span class="pr-clock"></span><span class="pr-box"><small>경과</small><span class="pr-timer">00:00</span></span>' +
      '<span class="pr-box"><small>남은 계획</small><span class="pr-left">--:--</span></span></header>' +
      '<div class="pr-warn" role="alert" hidden>청중 화면과 연결되지 않았습니다. 청중 화면(발표 화면)을 먼저 열고, 거기서 [발표자 화면] 단추나 P 키로 이 창을 여세요.</div></div>' +
      '<div class="pr-main"><div class="pr-cur"><div class="pr-frame"></div><p class="pr-step"></p></div>' +
      '<div class="pr-side"><div class="pr-next"><h4>다음 장면</h4><div class="pr-frame small"></div></div><div class="pr-notes"><h4>메모</h4><div class="pr-notes-body"></div></div></div></div>' +
      '<footer><button data-c="prev">◀ 이전</button><button data-c="next" class="pr-go">다음 ▶</button><button data-c="black">검은 화면</button>' +
      '<span class="pr-fs"><button data-fs="-1" aria-label="메모 글자 작게">A−</button><button data-fs="1" aria-label="메모 글자 크게">A+</button></span>' +
      '<button data-list>장면 목록</button><span class="pr-hint">이 창에서 → ← 키로 넘길 수 있습니다.</span></footer>' +
      '<aside class="pr-list" hidden></aside></div>';
    this.root.querySelector(".pr-title").textContent = d.title || "";
    this.fontPx = Math.max(14, Math.min(48, +store("ts-pr-font") || 19));
    this.paintFont();
    this.root.querySelector("footer").addEventListener("click", function (e) {
      var b = e.target.closest("button");
      if (!b) return;
      if (b.dataset.c) self.cmd(b.dataset.c);
      else if (b.dataset.fs) { self.fontPx = Math.max(14, Math.min(48, self.fontPx + 3 * +b.dataset.fs)); store("ts-pr-font", self.fontPx); self.paintFont(); }
      else if (b.hasAttribute("data-list")) self.toggleList();
    });
    this.buildList();
    this.prState = { i: 0, step: 0, t0: Date.now() };
    this.lastSeen = 0;
    setInterval(function () {
      var now = new Date(), warn = self.root.querySelector(".pr-warn");
      self.root.querySelector(".pr-clock").textContent = now.toLocaleTimeString("ko-KR", { hour: "2-digit", minute: "2-digit" });
      self.paintClocks();
      warn.hidden = !!self.lastSeen && Date.now() - self.lastSeen < LOST_MS;
    }, 500);
    /* 청중 화면이 살아 있는지 계속 물어본다. 답(state)이 3초 넘게 없으면 연결 안내 띠를 보인다 */
    this.cmd("hello");
    setInterval(function () { self.cmd("hello"); }, HELLO_MS);
    addEventListener("resize", function () { self.presenterPaint(self.prState, true); });
    this.presenterPaint(this.prState, true);
    this.root.querySelector(".pr-warn").hidden = false;
  };
  Player.prototype.paintFont = function () {
    this.root.querySelector(".pr-notes-body").style.fontSize = this.fontPx + "px";
  };
  Player.prototype.buildList = function () {
    var self = this, d = this.deck, box = this.root.querySelector(".pr-list");
    var html = "<h4>장면 목록 · 누르면 청중 화면이 이동합니다</h4>";
    d.slides.forEach(function (s, i) {
      html += '<button data-i="' + i + '"><b>' + (i + 1) + "</b><span>" + (s.appendix ? "[부록] " : "") + R.esc(slideLabel(s)) + "</span></button>";
    });
    box.innerHTML = html;
    box.addEventListener("click", function (e) {
      var b = e.target.closest("button[data-i]");
      if (b) self.cmd("go", { i: +b.dataset.i });
    });
  };
  Player.prototype.toggleList = function () {
    var box = this.root.querySelector(".pr-list");
    box.hidden = !box.hidden;
    if (!box.hidden) { var c = box.querySelector("button.cur"); if (c) c.scrollIntoView({ block: "center" }); }
  };
  Player.prototype.paintClocks = function () {
    var s = this.prState, d = this.deck, i = s.i;
    var used = Math.floor((Date.now() - s.t0) / 1000), plan = 0, left = 0;
    d.slides.forEach(function (x, k) { if (x.appendix) return; plan += +x.sec || 0; if (k >= i) left += +x.sec || 0; });
    this.root.querySelector(".pr-timer").textContent = fmt(used);
    var lf = this.root.querySelector(".pr-left");
    lf.textContent = plan ? fmt(left) + " / " + fmt(plan) : "계획 없음";
    lf.classList.toggle("over", !!plan && used > plan);
  };
  Player.prototype.presenterPaint = function (m, force) {
    var d = this.deck, self = this;
    if (!force) this.lastSeen = Date.now();
    var same = this.prState && !force && m.i === this.prState.i && m.step === this.prState.step && this._painted;
    this.prState = m;
    if (same) { this.paintClocks(); return; }
    this._painted = true;
    function frame(box, i, step) {
      box.innerHTML = "";
      if (i >= d.slides.length) { box.style.height = ""; box.innerHTML = '<p class="pr-end">마지막 장면입니다</p>'; return; }
      var st = el("div", self.th.cls + " pr-stage", R.slideHTML(d, d.slides[i], i, {}));
      box.appendChild(st);
      [].forEach.call(st.querySelectorAll(".f[data-s]"), function (e) { e.classList.toggle("on", step === "all" || +e.dataset.s <= step); });
      var k = box.clientWidth / W;
      st.style.transform = "scale(" + k + ")";
      box.style.height = (H * k) + "px";
      self.checkVideos(st);
    }
    frame(this.root.querySelector(".pr-cur .pr-frame"), m.i, m.step);
    frame(this.root.querySelector(".pr-next .pr-frame"), m.i + 1, "all");
    var s = d.slides[m.i] || {};
    this.root.querySelector(".pr-notes-body").innerHTML = R.md(s.notes || "메모가 없습니다.");
    this.root.querySelector(".pr-pos").textContent = (m.i + 1) + " / " + d.slides.length + " · " + ((d.chapters || [])[+s.ch || 0] || "") + (s.appendix ? " · 부록" : "") +
      (s.sec ? " · 이 장면 목표 " + fmt(+s.sec) : "");
    var n = this.root.querySelector(".pr-cur .pr-frame .pr-stage");
    var more = n ? n.querySelectorAll(".f[data-s]:not(.on)").length : 0;
    this.root.querySelector(".pr-step").textContent = more ? "이 장면에 아직 " + more + "개가 더 나옵니다" : "다음을 누르면 다음 장면으로 넘어갑니다";
    [].forEach.call(this.root.querySelectorAll(".pr-list button"), function (b) { b.classList.toggle("cur", +b.dataset.i === m.i); });
    this.paintClocks();
  };

  /* ---------- 교실 도구: 판서 펜(펜·형광펜·지우개), 돋보기, 레이저, 사진 크게 보기, 활동 타이머, 번호 뽑기 ---------- */
  Player.prototype.tools = function () {
    var self = this;
    this.ink = {};
    var cv = el("canvas", "pl-ink");
    cv.width = W; cv.height = H;
    this.stage.appendChild(cv);
    this.cv = cv; this.ctx = cv.getContext("2d");
    this.penColor = PEN_COLORS[0]; this.mode = "pen"; this.penW = 6;
    var bar = el("div", "pl-penbar");
    bar.hidden = true;
    bar.setAttribute("aria-label", "판서 도구");
    bar.innerHTML = '<span class="pb-g" data-modes><button data-mode="pen">펜</button><button data-mode="hl">형광펜</button><button data-mode="er">지우개</button></span>' +
      '<span class="pb-g">' + PEN_COLORS.map(function (c) { return '<button class="pb-c" style="background:' + c + '" data-color="' + c + '" aria-label="색 ' + c + '"></button>'; }).join("") + "</span>" +
      '<span class="pb-g"><button data-w="4">가늘게</button><button data-w="10">굵게</button></span>' +
      '<button data-clear>모두 지우기 (C)</button><button data-off>펜 끄기</button>';
    this.root.appendChild(bar);
    this.penbar = bar;
    bar.addEventListener("click", function (e) {
      var b = e.target.closest("button");
      if (!b) return;
      if (b.dataset.color) { self.penColor = b.dataset.color; if (self.mode === "er") self.mode = "pen"; }
      else if (b.dataset.mode) self.mode = b.dataset.mode;
      else if (b.dataset.w) self.penW = +b.dataset.w;
      else if (b.hasAttribute("data-clear")) self.penClear();
      else if (b.hasAttribute("data-off")) { self.penToggle(); return; }
      self.penPaintBar();
    });
    this.penPaintBar();
    var cur = null, erasing = false;
    function pt(e) {
      var r = cv.getBoundingClientRect();
      return [(e.clientX - r.left) / r.width * W, (e.clientY - r.top) / r.height * H];
    }
    cv.addEventListener("pointerdown", function (e) {
      if (!self.penOn) return;
      cv.setPointerCapture(e.pointerId);
      if (self.mode === "er") { erasing = true; self.erase(pt(e)); return; }
      var hl = self.mode === "hl";
      var w = hl ? 30 : self.penW * (e.pressure && e.pointerType === "pen" ? 0.6 + e.pressure : 1);
      cur = { c: self.penColor, w: w, hl: hl, p: [pt(e)] };
      self.ink[self.i] = (self.ink[self.i] || []).concat([cur]);
    });
    cv.addEventListener("pointermove", function (e) {
      if (erasing) self.erase(pt(e));
      else if (cur) { cur.p.push(pt(e)); self.penDraw(); }
    });
    var stop = function () { cur = null; erasing = false; };
    cv.addEventListener("pointerup", stop);
    cv.addEventListener("pointercancel", stop);
  };
  Player.prototype.penPaintBar = function () {
    var self = this;
    [].forEach.call(this.penbar.querySelectorAll("[data-mode]"), function (b) { b.classList.toggle("on", b.dataset.mode === self.mode); });
    [].forEach.call(this.penbar.querySelectorAll("[data-color]"), function (b) { b.classList.toggle("on", b.dataset.color === self.penColor && self.mode !== "er"); });
    [].forEach.call(this.penbar.querySelectorAll("[data-w]"), function (b) { b.classList.toggle("on", +b.dataset.w === self.penW && self.mode === "pen"); });
    document.body.classList.toggle("pl-eraser", this.mode === "er");
  };
  Player.prototype.penDraw = function () {
    var x = this.ctx;
    if (!x) return;
    x.clearRect(0, 0, W, H);
    (this.ink[this.i] || []).forEach(function (s) {
      x.globalAlpha = s.hl ? 0.38 : 1;
      x.strokeStyle = s.c; x.lineWidth = s.w; x.lineCap = s.hl ? "butt" : "round"; x.lineJoin = "round";
      x.beginPath();
      s.p.forEach(function (q, k) { if (k) x.lineTo(q[0], q[1]); else x.moveTo(q[0], q[1]); });
      if (s.p.length === 1) { x.lineCap = "round"; x.lineTo(s.p[0][0] + 0.1, s.p[0][1]); }
      x.stroke();
    });
    x.globalAlpha = 1;
  };
  function segDist(px, py, a, b) {
    var dx = b[0] - a[0], dy = b[1] - a[1], l = dx * dx + dy * dy;
    var t = l ? Math.max(0, Math.min(1, ((px - a[0]) * dx + (py - a[1]) * dy) / l)) : 0;
    var x = a[0] + t * dx - px, y = a[1] + t * dy - py;
    return Math.sqrt(x * x + y * y);
  }
  /* 지우개: 지우개 자리에 닿은 선 하나를 통째로 지운다 */
  Player.prototype.erase = function (q) {
    var list = this.ink[this.i] || [], R0 = 26;
    var keep = list.filter(function (s) {
      var r = R0 + s.w / 2;
      if (s.p.length === 1) return segDist(q[0], q[1], s.p[0], s.p[0]) > r;
      for (var k = 1; k < s.p.length; k++) if (segDist(q[0], q[1], s.p[k - 1], s.p[k]) <= r) return false;
      return true;
    });
    if (keep.length !== list.length) { this.ink[this.i] = keep; this.penDraw(); }
  };
  Player.prototype.penToggle = function () {
    this.penOn = !this.penOn;
    document.body.classList.toggle("pl-pen", this.penOn);
    this.penbar.hidden = !this.penOn;
    if (this.penOn) { if (this.zoomPt) this.zoomOff(); this.zoomArm = false; document.body.classList.remove("pl-zoomarm"); }
  };
  Player.prototype.penMode = function (m) {
    if (!this.penOn) this.penToggle();
    this.mode = m;
    this.penPaintBar();
  };
  Player.prototype.penClear = function () { this.ink[this.i] = []; this.penDraw(); };

  /* 돋보기: Z 키는 마우스 자리를, 단추는 다음에 누르는 자리를 2배로 */
  Player.prototype.zoomAt = function (cx, cy) {
    var r = this.stage.getBoundingClientRect();
    var px = Math.max(0, Math.min(W, (cx - r.left) / r.width * W)), py = Math.max(0, Math.min(H, (cy - r.top) / r.height * H));
    this.zoomArm = false;
    document.body.classList.remove("pl-zoomarm");
    this.zoomPt = [px, py];
    this.stage.classList.add("zt");
    document.body.classList.add("pl-zoomed");
    this.layout();
  };
  Player.prototype.zoomOff = function () {
    this.zoomPt = null;
    document.body.classList.remove("pl-zoomed");
    this.layout();
  };
  Player.prototype.zoomKey = function () {
    if (this.zoomPt) { this.zoomOff(); return; }
    if (this.penOn) this.penToggle();
    var x = this.mx, y = this.my;
    if (x == null) { x = innerWidth / 2; y = innerHeight / 2; }
    this.zoomAt(x, y);
  };
  Player.prototype.zoomButton = function () {
    if (this.zoomPt) { this.zoomOff(); return; }
    if (this.penOn) this.penToggle();
    this.zoomArm = !this.zoomArm;
    document.body.classList.toggle("pl-zoomarm", this.zoomArm);
    if (this.zoomArm) this.toast("키울 곳을 누르세요 (다시 누르면 풀립니다)", 3000); else this.toastEl.hidden = true;
  };

  /* 레이저 포인터와 조작부 숨김(마우스가 3초 멈추면) */
  Player.prototype.laserToggle = function () {
    this.laserOn = !this.laserOn;
    document.body.classList.toggle("pl-laser-on", this.laserOn);
    this.laser.hidden = !this.laserOn || this.mx == null;
    if (this.laserOn) this.placeLaser();
  };
  Player.prototype.placeLaser = function () {
    if (this.mx == null) return;
    this.laser.style.transform = "translate(" + this.mx + "px," + this.my + "px)";
  };
  Player.prototype.pointerTools = function () {
    var self = this, idle;
    this.laser = el("div", "pl-laser");
    this.laser.hidden = true;
    document.body.appendChild(this.laser);
    function wake() {
      document.body.classList.remove("pl-idle");
      clearTimeout(idle);
      idle = setTimeout(function () { document.body.classList.add("pl-idle"); }, IDLE_MS);
    }
    addEventListener("pointermove", function (e) {
      self.mx = e.clientX; self.my = e.clientY;
      if (self.laserOn) { self.laser.hidden = false; self.placeLaser(); }
      wake();
    });
    addEventListener("pointerdown", wake);
    document.addEventListener("pointerleave", function () { if (self.laser) self.laser.hidden = true; });
    wake();
  };

  Player.prototype.lightbox = function (img) {
    var self = this;
    var lb = el("div", "pl-lightbox", '<img alt="">' + (img.alt ? "<p>" + R.esc(img.alt) + "</p>" : ""));
    lb.querySelector("img").src = img.src;
    lb.addEventListener("click", function () { lb.remove(); self.lb = null; });
    document.body.appendChild(lb);
    this.lb = lb;
  };

  Player.prototype.timerToggle = function (btn) {
    if (btn._iv) { clearInterval(btn._iv); btn._iv = null; btn.classList.remove("run"); btn.innerHTML = CLOCK + " " + fmt(btn._left) + " 이어서"; return; }
    if (btn._left == null || btn._left <= 0) btn._left = (+btn.dataset.min || 5) * 60;
    btn.classList.add("run");
    var tick = function () {
      btn.innerHTML = CLOCK + " " + fmt(btn._left) + " 남음 · 누르면 멈춤";
      if (btn._left <= 0) { clearInterval(btn._iv); btn._iv = null; btn.classList.remove("run"); btn.classList.add("done"); btn.textContent = "시간이 다 되었습니다"; return; }
      btn._left -= 1;
    };
    tick();
    btn._iv = setInterval(tick, 1000);
  };
  Player.prototype.addTimers = function () {
    this.wraps.forEach(function (w) {
      /* 자유 편성의 띠(.fz-meta)도 안내 판 조각이지만 타이머는 시간 원(dial)이 맡는다: 띠에 적힌 '5분 모래시계' 같은 글로 단추를 더 만들지 않는다 */
      var meta = w.querySelector(".act-meta:not(.fz-meta)");
      if (!meta) return;
      var txt = meta.textContent;
      var m = /(\d+)\s*분/.exec(txt);
      if (!m) return;
      var b = el("button", "act-timer", CLOCK + " " + m[1] + "분 타이머 시작");
      b.type = "button";
      b.dataset.min = m[1];
      meta.appendChild(b);
    });
  };

  Player.prototype.pick = function () {
    var max = +store("ts-pick-max") || 30;
    var used = this.picked || (this.picked = []);
    var box = el("div", "pl-pick", '<div class="pk"><b>?</b><p>1번부터 <input type="number" min="2" max="99" value="' + max + '">번까지 · 뽑은 번호는 다시 나오지 않습니다</p><div class="pk-row"><button data-go>뽑기</button><button data-reset>처음부터</button><button data-close>닫기</button></div><small></small></div>');
    document.body.appendChild(box);
    var input = box.querySelector("input"), out = box.querySelector("b"), log = box.querySelector("small");
    function draw() {
      max = Math.max(2, Math.min(99, +input.value || 30));
      store("ts-pick-max", max);
      var left = [];
      for (var n = 1; n <= max; n++) if (used.indexOf(n) < 0) left.push(n);
      if (!left.length) { out.textContent = "끝"; log.textContent = "모든 번호를 뽑았습니다. [처음부터]를 누르세요."; return; }
      var k = 0, spins = 12;
      var iv = setInterval(function () {
        out.textContent = left[Math.floor(Math.random() * left.length)];
        if (++k >= spins) {
          clearInterval(iv);
          var n2 = left[Math.floor(Math.random() * left.length)];
          used.push(n2); out.textContent = n2;
          log.textContent = "뽑은 번호: " + used.join(", ");
        }
      }, 60);
    }
    box.addEventListener("click", function (e) {
      if (e.target === box || e.target.hasAttribute("data-close")) box.remove();
      else if (e.target.hasAttribute("data-go")) draw();
      else if (e.target.hasAttribute("data-reset")) { used.length = 0; out.textContent = "?"; log.textContent = ""; }
    });
    box.addEventListener("keydown", function (e) { e.stopPropagation(); if (e.key === "Escape") box.remove(); if (e.key === "Enter") draw(); });
    draw();
  };

  /* ---------- PowerPoint 안 장면 (server/export-pptm.js, 연결: server/pphtml 의 pptHtml) ---------- */
  function pptNav(dir) {
    var p = g.pptHtml;
    if (p && typeof p[dir] === "function") { try { p[dir](); } catch (e) { /* 쇼가 끝나는 중이면 넘기지 않는다 */ } }
  }
  Player.prototype.pptSetup = function () {
    var self = this;
    document.body.classList.add("pl-hidebar", "pl-ppt");
    /* 쇼 연결 코드는 우리보다 먼저 키를 받아 PowerPoint 로 보낸다(한 번 눌러 단계와 장이 함께 넘어감).
       그래서 키·휠은 이 장면이 맡고(keepKeys), Esc 만 PowerPoint 로 보내 쇼를 끝낼 수 있게 둔다 */
    var lastKey = 0;
    addEventListener("keydown", function (e) { lastKey = e.keyCode; }, true);
    if (g.pptHtml) { try { Object.defineProperty(g.pptHtml, "keepKeys", { configurable: true, get: function () { return lastKey !== 27; }, set: function () {} }); } catch (e) { g.pptHtml.keepKeys = true; } }
    /* 이 장이 다시 보일 때마다 처음 단계부터 (시네마틱 등장도 다시) */
    addEventListener("pptshow", function () {
      if (!self.stage) return;
      /* 같은 장으로 다시 가는 것이라 goNow 가 건너뛰는 되감기(숫자 세기·시네마틱 효과)를 여기서 먼저 한다 */
      var w = self.wraps[self.ppt];
      resetCounts(w);
      if (g.CineRun && g.CineRun.stopAll) g.CineRun.stopAll(w);
      self.go(self.ppt, 0, true);
    });
  };

  g.DeckPlayer = { mount: function (root, deck, theme, opts) { return new Player(root, deck, theme, opts); } };
})(window);

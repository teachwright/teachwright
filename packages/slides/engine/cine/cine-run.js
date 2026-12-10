/* 시네마틱 발표 움직임: player.js 가 단계·장면이 바뀔 때마다 부른다.
   설계: docs/schema.md "시네마틱 연출"

   CineRun.mount(player)        발표 화면이 처음 만들어질 때: 분위기 표시, A(자동 재생) · V(효과 끄기) 키, ?auto
   CineRun.go(player, prevI)    장면이 바뀐 뒤: 지난 장면의 움직임을 멈추고(예약 취소) 새 장면을 준비
   CineRun.paint(w, st)         단계가 바뀐 뒤: 단계 표시(cs1…), 사라지기(c-gone), 강조 흐림(c-dim), 사진 분위기(data-cm), 장면 효과 시작·멈춤
   CineRun.trans(deck, slide, tr)  시네마틱 덱에서 장면 넘김을 따로 정하지 않았으면 "cine"(흐려지며 넘어가기)

   장면 효과(window.CineFX[이름])의 enter(el, api) 에 주는 api:
     later(ms, fn)       단계·장면이 바뀌면 저절로 취소되는 예약
     countTo(node, to, o) 숫자를 o.from(기본 0)에서 to 까지 올린다(끝에서 반드시 to 그대로). o.ms · o.fmt(수 → 글)
     frame(fn)           요청 프레임(취소 함께 관리). fn(시각) 이 true 를 돌려주면 다음 프레임도
     photo               사진 요소(사진 효과일 때) · slide 장면 section
   찍기(html.shot)·움직임 줄이기·V 끄기에서는 enter 를 부르지 않는다: build 가 만든 끝 모습 그대로 보인다. */
(function (g) {
  "use strict";
  var M = g.CineModel;
  var STEP_MS = 3500, STEP_MS_MIN = 1500;

  function reduced() {
    return !!(g.matchMedia && g.matchMedia("(prefers-reduced-motion: reduce)").matches) || document.documentElement.classList.contains("shot");
  }
  var off = false;

  /* ---------- 예약: 효과 층마다 묶어 두고 한꺼번에 취소 ---------- */
  function addJob(el, kind, id) { (el._cj || (el._cj = [])).push([kind, id]); }
  function cancelJobs(el) {
    (el._cj || []).forEach(function (j) { if (j[0] === "t") clearTimeout(j[1]); else cancelAnimationFrame(j[1]); });
    el._cj = [];
  }
  function apiFor(el, slide) {
    var api = {
      slide: slide,
      photo: el._photo || null,
      reduced: reduced(),
      later: function (ms, fn) { var id = setTimeout(function () { try { fn(); } catch (e) { /* 효과 하나가 실패해도 발표는 이어 간다 */ } }, ms); addJob(el, "t", id); return id; },
      frame: function (fn) {
        var step = function (now) {
          var more = false;
          try { more = fn(now) === true; } catch (e) { more = false; }
          if (more) addJob(el, "f", requestAnimationFrame(step));
        };
        addJob(el, "f", requestAnimationFrame(step));
      },
      countTo: function (node, to, o) {
        o = o || {};
        var from = +o.from || 0, ms = +o.ms || 1400, fmt = o.fmt || function (v) { return g.CineRender.fmtNum(v); }, t0 = 0;
        node.textContent = fmt(from);
        api.frame(function (now) {
          if (!t0) t0 = now;
          var p = Math.min(1, (now - t0) / ms), e = p >= 1 ? 1 : 1 - Math.pow(2, -10 * p);
          node.textContent = p >= 1 ? fmt(to) : fmt(from + (to - from) * e);
          return p < 1;
        });
      }
    };
    return api;
  }

  /* ---------- 효과 층 시작·멈춤 ---------- */
  function fxOf(el) { return g.CineFX && g.CineFX[el.dataset.cfx]; }
  function start(el, slide) {
    if (el._run) return;
    el._run = true;
    el.classList.add("c-run");
    if (off || reduced()) return;
    var fx = fxOf(el);
    if (fx && typeof fx.enter === "function") { try { fx.enter(el, apiFor(el, slide)); } catch (e) { /* 끝 모습이 남는다 */ } }
  }
  function stop(el) {
    if (!el._run) return;
    el._run = false;
    cancelJobs(el);
    var fx = fxOf(el);
    if (fx && typeof fx.leave === "function") { try { fx.leave(el); } catch (e) { /* 무시 */ } }
    el.classList.remove("c-run");
  }
  function stopAll(w) { if (w) [].forEach.call(w.querySelectorAll(".c-layer"), stop); }

  /* ---------- 사진 효과 층·패널 층 자리 잡기 ---------- */
  var PHOTO_SEL = "figure.ph .hot-in, figure.ph > img, .cover-img, .sec-img";
  function rectIn(slide, el) {
    var rs = slide.getBoundingClientRect(), re = el.getBoundingClientRect(), k = rs.width / (slide.offsetWidth || 1600) || 1;
    return { x: (re.left - rs.left) / k, y: (re.top - rs.top) / k, w: re.width / k, h: re.height / k };
  }
  function place(slide) {
    [].forEach.call(slide.querySelectorAll(".c-L-photo, .c-L-panel"), function (ly) {
      var isPhoto = ly.classList.contains("c-L-photo");
      var target = isPhoto ? slide.querySelector(PHOTO_SEL) : slide.querySelector(".fit > .zone") || slide.querySelector(".body");
      if (!target) { if (isPhoto) ly.classList.add("c-nophoto"); return; }
      var r = rectIn(slide, target);
      if (r.w < 40 || r.h < 40) return;
      ly.style.left = r.x + "px"; ly.style.top = r.y + "px"; ly.style.width = r.w + "px"; ly.style.height = r.h + "px";
      ly.classList.add("c-placed");
      if (isPhoto) { ly._photo = target; target.classList.add("c-ph-t"); }
    });
  }
  function prepare(w) {
    var slide = w && w.firstElementChild;
    if (!slide || !slide.classList.contains("c-on")) return;
    place(slide);
    if (slide._cro || typeof ResizeObserver === "undefined") return;
    var targets = slide.querySelectorAll(PHOTO_SEL + ", .fit > .zone, .body");
    if (!targets.length) return;
    slide._cro = new ResizeObserver(function () { place(slide); });
    [].forEach.call(targets, function (t) { slide._cro.observe(t); });
  }

  /* ---------- 단계 그리기 ---------- */
  function focusOf(slide) {
    if (slide._cf !== undefined) return slide._cf;
    try { slide._cf = slide.dataset.cfocus ? JSON.parse(slide.dataset.cfocus) : null; } catch (e) { slide._cf = null; }
    return slide._cf;
  }
  /* 제 클릭 효과가 지금 보이나: 보이면 내용이 비켜 준다(c-stage). 답이 열려(c-qa) 숨은 아래 띠 효과는 세지 않는다 */
  function stage(slide) {
    if (!slide || !slide.classList) return;
    var qa = slide.classList.contains("c-qa");
    var staged = [].some.call(slide.querySelectorAll(".c-slotfx"), function (ly) {
      if (qa && ly.classList.contains("c-L-dock")) return false;
      return (!ly.classList.contains("f") || ly.classList.contains("on")) && !ly.classList.contains("c-gone");
    });
    slide.classList.toggle("c-stage", staged);
  }

  function paint(w, st) {
    var slide = w && w.firstElementChild;
    if (!slide || !slide.classList.contains("c-on")) return;
    var cur = w.classList.contains("cur");
    /* 단계 표시: 지금까지 지난 단계마다 cs1 cs2 … (CSS로 "2단계부터 이렇게"를 쓸 수 있게) */
    slide.className = slide.className.replace(/\s?cs\d+/g, "");
    for (var k = 1; k <= st && k <= M.STEP_MAX; k++) slide.classList.add("cs" + k);
    slide.dataset.cst = st;
    /* 사라지기: data-u 단계를 넘으면 숨긴다 */
    [].forEach.call(slide.querySelectorAll("[data-u]"), function (e) { e.classList.toggle("c-gone", st > +e.dataset.u); });
    /* 제 클릭을 갖는 효과가 보이는 동안 내용이 비켜 준다(c-stage): 내용이 빠진 뒤 효과가 들어오고, 효과가 빠진 뒤 내용이 돌아온다 */
    stage(slide);
    /* 강조 흐림: 이 단계에 해당하는 강조가 있으면 고른 요소 말고는 흐리게 */
    var fo = focusOf(slide), act = null;
    if (fo) fo.forEach(function (f) { if (f.s <= st) act = f; });
    [].forEach.call(slide.querySelectorAll("[data-k]"), function (e) { e.classList.toggle("c-dim", !!act && act.keep.indexOf(+e.dataset.k) < 0); });
    /* 사진 분위기: 이 단계까지의 마지막 값 */
    if (slide.dataset.cmood != null) {
      var moods = slide.dataset.cmood.split("|"), m = moods[Math.min(st, moods.length - 1)] || "";
      if (m) slide.dataset.cm = m; else delete slide.dataset.cm;
    }
    /* 장면 효과 층: 보이면 시작, 숨으면 멈춤 (지금 장면만 움직인다) */
    [].forEach.call(slide.querySelectorAll(".c-layer"), function (ly) {
      var shown = !ly.classList.contains("f") || ly.classList.contains("on");
      if (shown && cur) start(ly, slide); else stop(ly);
    });
    if (auto.on && auto.player && auto.player.wraps[auto.player.i] === w) auto.arm();
  }

  function go(player, prevI) {
    if (!M.isOn(player.deck)) return;
    if (prevI != null && prevI !== player.i) stopAll(player.wraps[prevI]);
    prepare(player.wraps[player.i]);
  }

  function trans(deck, slide, tr) {
    if (!M.isOn(deck) || !slide) return tr;
    return slide.trans ? tr : "cine";
  }

  /* ---------- 자동 재생(A · ?auto) ---------- */
  var auto = {
    on: false, player: null, timer: 0,
    stepMs: function () {
      var p = this.player, s = p.deck.slides[p.i] || {}, a = s.anim || {}, n = p.stepsOf(p.i).total + 1;
      var dur = +a.dur;
      return Math.max(STEP_MS_MIN, isFinite(dur) && dur > 0 ? Math.round(dur / n) : STEP_MS);
    },
    arm: function () {
      var self = this;
      clearTimeout(this.timer);
      if (!this.on) return;
      this.timer = setTimeout(function () {
        var p = self.player, last = p.i >= p.deck.slides.length - 1 && p.step >= p.stepsOf(p.i).total;
        if (last) { self.set(false); return; }
        var at = p.i + ":" + p.step;
        p.next();
        /* 넘어가지 못했으면(확인 문제 정답 막기·뒤가 부록뿐) 말없이 멈춰 있지 않게 끈다 */
        if (p.i + ":" + p.step === at) self.set(false);
      }, this.stepMs());
    },
    set: function (on) {
      this.on = !!on;
      clearTimeout(this.timer);
      if (this.player && this.player.toast) this.player.toast(this.on ? "자동 재생 켬 · A로 끄기" : "자동 재생 끔", 1600);
      if (this.on) this.arm();
    }
  };

  function setOff(player, v) {
    off = !!v;
    var vp = player.root.querySelector(".pl-viewport");
    if (vp) vp.classList.toggle("cine-off", off);
    stopAll(player.wraps[player.i]);
    player.paint();
    if (player.toast) player.toast(off ? "시네마틱 효과 끔 · V로 켜기" : "시네마틱 효과 켬", 1600);
  }

  function mount(player) {
    if (!M || !M.isOn(player.deck) || player.presenter) return;
    var vp = player.root.querySelector(".pl-viewport");
    var mood = player.deck.cine && player.deck.cine.mood === "off" ? "off" : "soft";
    if (vp) { vp.classList.add("cine-on"); vp.classList.add("cine-mood-" + mood); }
    auto.player = player;
    addEventListener("keydown", function (e) {
      if (e.target.closest && e.target.closest("input,textarea,[contenteditable]")) return;
      if (e.ctrlKey || e.metaKey || e.altKey) return;
      if (e.key === "a" || e.key === "A") { e.preventDefault(); auto.set(!auto.on); }
      else if (e.key === "v" || e.key === "V") { e.preventDefault(); setOff(player, !off); }
    });
    /* 자동 재생: 덱 JSON 의 cine.auto(true) 또는 주소 끝 ?auto 로 처음부터 켠다 (Teachwright: 앱 화면 대신 덱 옵션) */
    var autoOn = (player.deck.cine && player.deck.cine.auto === true) || /[?&]auto\b/.test(location.search);
    if (autoOn && !document.documentElement.classList.contains("shot")) setTimeout(function () { auto.set(true); }, 1200);
  }

  g.CineRun = { mount: mount, go: go, paint: paint, stage: stage, trans: trans, prepare: prepare, stopAll: stopAll };
})(typeof window !== "undefined" ? window : globalThis);

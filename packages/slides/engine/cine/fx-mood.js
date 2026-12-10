/* 시네마틱 장면 효과 — 감정·분위기 묶음: stampbig · bars · crack · shake · glow · depth
   계약: window.CineFX[이름] = { build(p, h) → 끝난 모습 HTML, enter(el, api), leave(el) }
   build 는 끝 모습만 만든다. 움직임은 .c-run 아래 CSS(fx-mood.css)와 enter 가 맡는다. */
(function (g) {
  "use strict";
  var FX = g.CineFX || (g.CineFX = {});
  var SHAKE_CLASS = "c-shaking";

  /* 아래 띠·구석에 놓는 이름표 (재료가 없으면 빈 글) */
  function label(h, text, cls) {
    return text ? '<div class="c-md-label ' + cls + '">' + h.esc(text) + "</div>" : "";
  }
  /* 장면 전체 흔들림: 클래스를 잠깐 붙였다 뗀다 */
  function shakeSlide(api, delay, ms) {
    var slide = api.slide;
    if (!slide) return;
    api.later(delay, function () { slide.classList.add(SHAKE_CLASS); });
    api.later(delay + ms, function () { slide.classList.remove(SHAKE_CLASS); });
  }
  function unshake(el) {
    var slide = el.closest ? el.closest(".slide") : null;
    if (slide) slide.classList.remove(SHAKE_CLASS);
  }

  /* ---- stampbig: 가운데 큰 도장 ---- */
  FX.stampbig = {
    build: function (p, h) {
      var len = Array.from(String(p.t)).length;
      var size = len <= 3 ? 200 : len <= 5 ? 160 : 120;
      return '<div class="c-md-dust"></div><div class="c-md-stamp" style="font-size:' + size + 'px">' + h.esc(p.t) + "</div>";
    },
    enter: function (el, api) {
      shakeSlide(api, 700, 500);
    },
    leave: unshake
  };

  /* ---- bars: 창살 ---- */
  var BAR_X = [0, 2.6, 5.2, 7.8, 10.4, 13, 38, 43, 48, 53, 58, 87, 89.6, 92.2, 94.8, 97.4];
  FX.bars = {
    build: function (p, h) {
      var out = "";
      BAR_X.forEach(function (x, i) {
        var mid = x > 15 && x < 85;
        out += '<i class="c-md-bar' + (mid ? " c-md-bar-mid" : "") + '" style="left:' + x + "%;--i:" + i + '"></i>';
      });
      return '<i class="c-md-rail"></i>' + out + label(h, p.label, "c-md-strip");
    },
    leave: function () {}
  };

  /* ---- crack: 금 ---- */
  var CRACKS = [
    "M1600 0 L1490 70 L1450 150 L1360 190 L1320 290 L1230 330",
    "M1450 150 L1500 240 L1470 330",
    "M1360 190 L1290 150 L1220 170",
    "M0 900 L100 820 L130 730 L220 700 L250 610 L340 570",
    "M130 730 L60 680",
    "M250 610 L300 520"
  ];
  FX.crack = {
    build: function (p, h) {
      var paths = CRACKS.map(function (d, i) {
        return '<path d="' + d + '" pathLength="1" style="--i:' + i + '"/>';
      }).join("");
      return '<svg class="c-md-crk" viewBox="0 0 1600 900" preserveAspectRatio="none" aria-hidden="true">' + paths + "</svg>" +
        '<i class="c-md-flash"></i>' + label(h, p.label, "c-md-corner c-md-corner-l");
    },
    enter: function (el, api) { shakeSlide(api, 250, 450); },
    leave: unshake
  };

  /* ---- shake: 장면 흔들림 + 붉은 번쩍임 ---- */
  FX.shake = {
    build: function (p, h) {
      return '<i class="c-md-edge"></i>' + label(h, p.label, "c-md-corner c-md-corner-r");
    },
    enter: function (el, api) { shakeSlide(api, 0, 800); },
    leave: unshake
  };

  /* ---- glow: 빛이 번짐 ---- */
  FX.glow = {
    build: function (p, h) {
      return '<i class="c-md-glow"></i>' + label(h, p.label, "c-md-glowtext");
    },
    leave: function () {}
  };

  /* ---- depth: 깊이 재기 ---- */
  function depthFont(text) {
    var n = Array.from(text).length;
    return n <= 5 ? 150 : n <= 8 ? 120 : 90;
  }
  FX.depth = {
    build: function (p, h) {
      var big = h.kNum(p.to), noun = p.noun ? " " + p.noun : "";
      var ticks = "";
      for (var i = 0; i <= 5; i++) ticks += '<i class="c-md-tick" style="top:' + i * 20 + '%"></i>';
      return (p.label ? '<div class="c-md-dlabel">' + h.esc(p.label) + "</div>" : "") +
        '<div class="c-md-dbody">' +
        '<div class="c-md-ruler"><b class="c-md-z0">0</b><div class="c-md-track">' + ticks + '<i class="c-md-mark"></i></div>' +
        '<b class="c-md-zn">' + h.esc(big) + "</b></div>" +
        '<div class="c-md-read" style="font-size:' + depthFont(big + noun) + 'px"><b class="c-md-num" data-to="' + (+p.to) + '" data-end="' + h.esc(big) + '">' + h.esc(big) + "</b>" +
        '<b class="c-md-noun">' + h.esc(p.noun || "") + "</b></div></div>";
    },
    enter: function (el, api) {
      var node = el.querySelector(".c-md-num");
      if (!node || !g.CineRender) return;
      var to = +node.getAttribute("data-to");
      if (!isFinite(to)) return;
      api.countTo(node, to, { ms: 1800, fmt: function (v) { return g.CineRender.kNum(v); } });
    },
    /* 중간에 멈췄어도 끝 모습(최종 숫자)으로 되돌린다 */
    leave: function (el) {
      var node = el.querySelector(".c-md-num");
      if (node) node.textContent = node.getAttribute("data-end") || node.textContent;
    }
  };
})(typeof window !== "undefined" ? window : globalThis);

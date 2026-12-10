/* 시네마틱 장면 효과 — 수업 장치: askbox · curtain · thinkbar
   계약: window.CineFX[이름] = { build(p, h) → 끝난 모습 HTML, enter(el, api), leave(el) } */
(function (g) {
  "use strict";
  var FX = g.CineFX || (g.CineFX = {});

  /* ---- askbox: 질문 상자 ---- */
  FX.askbox = {
    build: function (p, h) {
      return '<div class="c-cl-ask"><b class="c-cl-q" aria-hidden="true">?</b><div class="c-cl-qbody">' +
        '<div class="c-cl-qtext">' + h.esc(p.q) + "</div>" +
        (p.hint ? '<div class="c-cl-hint">' + h.esc(p.hint) + "</div>" : "") + "</div></div>";
    }
  };

  /* ---- curtain: 가림막 (끝 모습 = 걷힌 상태) ---- */
  FX.curtain = {
    build: function (p, h) {
      return '<i class="c-cl-side c-cl-left"></i><i class="c-cl-side c-cl-right"></i>' +
        (p.label ? '<div class="c-cl-curlabel">' + h.esc(p.label) + "</div>" : "");
    }
  };

  /* ---- thinkbar: 생각할 시간 막대 ---- */
  function secText(n) { return n + "초"; }
  FX.thinkbar = {
    build: function (p, h) {
      var sec = Math.max(1, Math.round(+p.sec) || 60);
      return (p.label ? '<div class="c-cl-tlabel">' + h.esc(p.label) + "</div>" : "") +
        '<div class="c-cl-track"><i class="c-cl-fill" style="animation-duration:' + sec + 's"></i></div>' +
        '<div class="c-cl-sec" data-sec="' + sec + '">' + secText(sec) + "</div>";
    },
    enter: function (el, api) {
      var node = el.querySelector(".c-cl-sec");
      if (!node) return;
      var sec = +node.getAttribute("data-sec") || 60, left = sec;
      var tick = function () {
        left -= 1;
        if (left <= 0) {
          node.textContent = "시간 끝";
          node.classList.add("c-cl-done");
          return;
        }
        node.textContent = secText(left);
        api.later(1000, tick);
      };
      api.later(1000, tick);
    },
    /* 멈췄을 때 끝 모습(가득 찬 막대 + sec초)으로 */
    leave: function (el) {
      var node = el.querySelector(".c-cl-sec");
      if (!node) return;
      node.textContent = secText(+node.getAttribute("data-sec") || 60);
      node.classList.remove("c-cl-done");
    }
  };
})(typeof window !== "undefined" ? window : globalThis);

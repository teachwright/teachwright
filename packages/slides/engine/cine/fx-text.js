/* 시네마틱 글 묶음 효과 8가지: letters · scramble · rewrite · echo · typewriter · zoomword · fillblank · ticker
   부르는 곳: cine-render.js 의 sceneHTML 과 cine-run.js 가 window.CineFX[이름] 을 쓴다.
   build 는 끝난 모습 HTML 을 돌려준다(움직임은 층에 .c-run 이 붙을 때 CSS 가 낸다).
   enter/leave 는 JS 움직임이 꼭 필요한 scramble 만 쓴다. 색·모양은 fx-text.css. */
(function (g) {
  "use strict";
  var FX = g.CineFX || (g.CineFX = {});

  /* 글자 수(낱글자 기준) */
  function len(s) { return Array.from(String(s == null ? "" : s)).length; }
  /* 글 길이에 맞는 글자 크기 단계 1(가장 큼)~4: 경계값 배열을 차례로 넘는 수 */
  function zClass(n, cuts) {
    var k = 1;
    for (var i = 0; i < cuts.length; i++) if (n > cuts[i]) k = i + 2;
    return "c-tx-z" + k;
  }

  /* ---------- letters: 글자마다 흐림 → 또렷 ---------- */
  FX.letters = {
    build: function (p, h) {
      var z = zClass(len(p.t), [8, 16, 30]);
      return '<div class="c-tx-box c-tx-big ' + z + '">' + h.letters(h.esc(p.t), 0) + "</div>";
    }
  };

  /* ---------- scramble: from 이 뒤섞이다 to 로 굳는다 ---------- */
  var POOL_KO = "가나다라마바사아자차카타파하글말생각뜻이름새옛제도법나라사람";
  var POOL_EN = "ABCDEFGHJKLMNPRSTUWabcdefghkmnrstuw";
  function glyph(ch) {
    if (/[가-힣]/.test(ch)) return POOL_KO.charAt(Math.floor(Math.random() * POOL_KO.length));
    if (/[A-Za-z]/.test(ch)) return POOL_EN.charAt(Math.floor(Math.random() * POOL_EN.length));
    if (/[0-9]/.test(ch)) return String(Math.floor(Math.random() * 10));
    return ch;
  }
  var SCR_START = 500, SCR_SPAN = 1000, SCR_TICK = 60;
  FX.scramble = {
    build: function (p, h) {
      var z = zClass(len(p.to), [5, 8, 10]);
      return '<div class="c-tx-box c-tx-col ' + z + '"><div class="c-tx-from">' + h.esc(p.from) + '</div>' +
        '<div class="c-tx-to" data-to="' + h.esc(p.to) + '">' + h.esc(p.to) + "</div></div>";
    },
    enter: function (el, api) {
      var node = el.querySelector(".c-tx-to");
      if (!node) return;
      var chars = Array.from(node.getAttribute("data-to") || node.textContent);
      var n = chars.length, t0 = 0, last = -1e9, out = "";
      api.frame(function (now) {
        if (!t0) t0 = now;
        var dt = now - t0;
        if (dt >= SCR_START + SCR_SPAN) { node.textContent = chars.join(""); return false; }
        if (now - last < SCR_TICK) return true;
        last = now;
        out = chars.map(function (ch, i) {
          return dt >= SCR_START + (SCR_SPAN * i) / Math.max(1, n) ? ch : glyph(ch);
        }).join("");
        node.textContent = out;
        return true;
      });
    },
    leave: function (el) {
      var node = el.querySelector(".c-tx-to");
      if (node) node.textContent = node.getAttribute("data-to") || node.textContent;
    }
  };

  /* ---------- rewrite: wrong 에 줄 긋고 right 를 손글씨처럼 쓴다 ---------- */
  FX.rewrite = {
    build: function (p, h) {
      var z = zClass(Math.max(len(p.wrong), len(p.right)), [5, 8, 12]);
      return '<div class="c-tx-box c-tx-col ' + z + '">' +
        '<div class="c-tx-wrong"><b class="c-tx-wtext">' + h.esc(p.wrong) + '</b><i class="c-tx-strike"></i></div>' +
        '<div class="c-tx-right"><b class="c-tx-rtext">' + h.esc(p.right) + "</b></div></div>";
    }
  };

  /* ---------- echo: 또렷한 문장 + 옅은 메아리 3겹 ---------- */
  FX.echo = {
    build: function (p, h) {
      var z = zClass(len(p.t), [8, 16]);
      var t = h.esc(p.t), e = "";
      for (var k = 1; k <= 3; k++) e += '<div class="c-tx-ech c-tx-e' + k + '" aria-hidden="true">' + t + "</div>";
      return '<div class="c-tx-box c-tx-stack ' + z + '">' + e + '<div class="c-tx-main">' + t + "</div></div>";
    }
  };

  /* ---------- typewriter: 한 글자씩 타자(글자마다 CSS 지연) ---------- */
  var TYPE_MAX_STEP = 70, TYPE_TOTAL = 3200;
  FX.typewriter = {
    build: function (p, h) {
      var n = len(p.t), z = zClass(n, [16, 30, 50]);
      var step = Math.min(TYPE_MAX_STEP, Math.floor(TYPE_TOTAL / Math.max(1, n)));
      var src = p.from ? '<div class="c-tx-src">' + h.esc(p.from) + "</div>" : "";
      return '<div class="c-tx-box c-tx-col ' + z + '" style="--tx-st:' + step + 'ms"><div class="c-tx-type">' +
        h.letters(h.esc(p.t), 0) + '<i class="c-tx-cur"></i></div>' + src + "</div>";
    }
  };

  /* ---------- zoomword: 핵심어만 커지고 강조, 나머지는 옅어짐 ---------- */
  FX.zoomword = {
    build: function (p, h) {
      var z = zClass(len(p.t), [10, 20, 30]);
      var at = p.t.indexOf(p.word);
      var a = at < 0 ? p.t : p.t.slice(0, at), b = at < 0 ? "" : p.t.slice(at + p.word.length);
      var w = at < 0 ? "" : '<b class="c-tx-zw">' + h.esc(p.word) + "</b>";
      return '<div class="c-tx-box c-tx-line ' + z + '"><b class="c-tx-za">' + h.esc(a) + "</b>" + w + '<b class="c-tx-zb">' + h.esc(b) + "</b></div>";
    }
  };

  /* ---------- fillblank: ___ 칸에 낱말이 떨어져 들어간다 ---------- */
  FX.fillblank = {
    build: function (p, h) {
      var z = zClass(len(p.t), [10, 20, 30]);
      var at = p.t.indexOf("___");
      var a = at < 0 ? p.t : p.t.slice(0, at), b = at < 0 ? "" : p.t.slice(at + 3);
      var box = at < 0 ? "" : '<b class="c-tx-blank" style="--n:' + Math.max(1, len(p.word)) + '"><b class="c-tx-fall">' + h.esc(p.word) + "</b></b>";
      return '<div class="c-tx-box c-tx-line ' + z + '">' + h.esc(a) + box + h.esc(b) + "</div>";
    }
  };

  /* ---------- ticker: 뉴스 띠(발표 때 오른쪽 → 왼쪽으로 흐름) ---------- */
  var TICK_SEC_PER_CHAR = 0.32, TICK_MIN_SEC = 14;
  FX.ticker = {
    build: function (p, h) {
      var items = (p.items || []).map(function (s) { return h.esc(s); });
      var total = (p.items || []).reduce(function (a, s) { return a + len(s) + 3; }, 0);
      var z = zClass(total, [24, 40, 60, 90]).replace("z", "t");
      var seq = items.map(function (s) { return '<b class="c-tx-item">' + s + "</b>"; }).join('<i class="c-tx-dot">·</i>') + '<i class="c-tx-dot c-tx-tail">·</i>';
      var dur = Math.max(TICK_MIN_SEC, Math.round(total * TICK_SEC_PER_CHAR));
      return '<div class="c-tx-band ' + z + '" style="--tx-dur:' + dur + 's"><div class="c-tx-track">' +
        '<div class="c-tx-seq">' + seq + '</div><div class="c-tx-seq c-tx-dup" aria-hidden="true">' + seq + "</div></div></div>";
    }
  };
})(typeof window !== "undefined" ? window : globalThis);

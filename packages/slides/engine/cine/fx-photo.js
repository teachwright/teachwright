/* 시네마틱 사진 효과 8가지: kenburns · slit · polaroid · mood · loupe · spotlight · crossfade · parallax
   - build(p, h) 는 끝난 모습 HTML 을 돌려준다. 움직임은 fx-photo.css 가 층의 .c-run 아래에서만 건다.
   - 층은 cine-run.js 가 원래 사진 위, 같은 자리·크기로 옮겨 놓는다. 여기서는 사진 사본(.c-ph-copy)만 다룬다.
   - 원래 사진 요소는 건드리지 않으므로 enter · leave 는 필요 없다(CSS 움직임이 .c-run 을 따라 시작·끝난다). */
(function (g) {
  "use strict";
  var FX = g.CineFX || (g.CineFX = {});

  /* 사진 주소를 CSS url("…") 안에 안전하게: 따옴표·괄호·역슬래시·공백을 % 부호로 바꾸고, HTML 속성용으로 한 번 더 거른다 */
  function cssUrl(h, src) {
    var enc = String(src == null ? "" : src).replace(/[\\"'()\s<>]/g, function (c) {
      return "%" + ("0" + c.charCodeAt(0).toString(16).toUpperCase()).slice(-2);
    });
    return h.esc('url("' + enc + '")');
  }
  /* 사진 사본 한 겹. cls 는 우리가 정한 낱말만 들어간다 */
  function copy(h, src, cls) {
    return '<div class="c-ph-copy' + (cls ? " " + cls : "") + '" style="background-image:' + cssUrl(h, src) + '"></div>';
  }
  /* 0~100 사이 수. 숫자가 아니면 기본값 */
  function pct(v, d) {
    var n = parseFloat(v);
    if (!isFinite(n)) n = d;
    return Math.round(Math.max(0, Math.min(100, n)) * 100) / 100;
  }
  function tag(h, text, cls) {
    return text ? '<div class="c-pf-tag ' + cls + '">' + h.esc(text) + "</div>" : "";
  }

  FX.kenburns = {
    build: function (p, h) {
      return h.pic ? copy(h, h.pic, "c-pk-copy") : "";
    }
  };

  FX.slit = {
    build: function (p, h) {
      return h.pic ? copy(h, h.pic, "c-ps-copy") + '<div class="c-ps-line"></div>' : "";
    }
  };

  FX.polaroid = {
    build: function (p, h) {
      if (!h.pic) return "";
      return '<div class="c-pf-card"><div class="c-pf-frame">' + copy(h, h.pic) + "</div>" +
        '<div class="c-pf-cap">' + h.esc(p && p.cap) + "</div></div>";
    }
  };

  FX.mood = {
    build: function (p, h) {
      if (!h.pic) return "";
      var to = p && (p.to === "dark" || p.to === "sepia") ? p.to : "mono";
      return copy(h, h.pic, "c-pm-" + to);
    }
  };

  FX.loupe = {
    build: function (p, h) {
      if (!h.pic) return "";
      var x = pct(p && p.x, 50), y = pct(p && p.y, 50), side = x <= 50 ? "c-lp-r" : "c-lp-l";
      return '<div class="c-lp-wrap" style="--lx:' + x + ";--ly:" + y + '">' +
        '<div class="c-lp-lens"><div class="c-lp-in" style="background-image:' + cssUrl(h, h.pic) + '"></div></div>' +
        (p && p.label ? '<div class="c-pf-tag c-lp-label ' + side + '">' + h.esc(p.label) + "</div>" : "") +
        "</div>";
    }
  };

  FX.spotlight = {
    build: function (p, h) {
      if (!h.pic) return "";
      var x = pct(p && p.x, 50), y = pct(p && p.y, 50), side = x <= 50 ? "c-sp-r" : "c-sp-l";
      return '<div class="c-sp-wrap" style="--lx:' + x + ";--ly:" + y + '">' +
        '<div class="c-sp-dim"></div><div class="c-sp-ring"></div>' +
        (p && p.label ? '<div class="c-pf-tag c-sp-label ' + side + '">' + h.esc(p.label) + "</div>" : "") +
        "</div>";
    }
  };

  FX.crossfade = {
    build: function (p, h) {
      if (!h.pic) return "";
      var two = p && p.src2;
      /* 두 번째 사진이 없으면 같은 사진을 흑백(그때) → 컬러(지금) 로 */
      var first = copy(h, h.pic, two ? "c-px-a" : "c-px-a c-px-gray");
      var second = copy(h, two ? p.src2 : h.pic, "c-px-b");
      return first + second + tag(h, p && p.la, "c-px-la") + tag(h, p && p.lb, "c-px-lb");
    }
  };

  FX.parallax = {
    build: function (p, h) {
      if (!h.pic) return "";
      return copy(h, h.pic, "c-pl-back") + copy(h, h.pic, "c-pl-front");
    }
  };
})(typeof window !== "undefined" ? window : globalThis);

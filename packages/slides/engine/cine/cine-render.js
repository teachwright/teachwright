/* 시네마틱 그리기: render.js 가 장면을 그릴 때 불러 쓰는 조각.
   설계: docs/schema.md "시네마틱 연출"

   - CineRender.ctx(slide, deck, opts) → 시네마틱 덱이면 장면 하나의 도우미, 아니면 null
       .uAttr(n)        n번째 단계 요소에 붙일 '몇 단계까지 보이기'(data-u)
       .blur            제목을 한 글자씩 흐릿하게 쪼갤지
       .letters(html)   글을 낱말(.cw) · 글자(.cc --i) 로 쪼갠다 (낱말은 줄바꿈으로 갈라지지 않는다)
       .section()       { cls, attr, html } — section 에 붙일 클래스·속성과 장면 안에 넣을 층(단계 표시·도장·장면 효과)
   - 장면 효과의 HTML은 window.CineFX[이름].build(재료, 도우미) 가 만든다. 끝난 모습을 돌려준다(움직임은 발표 때만).
   - 편집 화면(opts.edit)에서는 층을 그리지 않고 구석에 효과 이름표만 붙인다(편집할 글을 가리지 않게). */
(function (g) {
  "use strict";
  var M = g.CineModel;

  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; });
  }
  function isObj(v) { return !!v && typeof v === "object" && !Array.isArray(v); }

  /* 수를 보기 좋게: 1234567 → "1,234,567", 소수는 두 자리까지 */
  function fmtNum(n) {
    var v = +n;
    if (!isFinite(v)) return "";
    var r = Math.abs(v) >= 100 ? Math.round(v) : Math.round(v * 100) / 100;
    return r.toLocaleString("ko-KR", { maximumFractionDigits: 2 });
  }
  /* 큰 수를 우리말 단위로: 7500000 → "750만", 230000000 → "2억 3,000만" */
  function kNum(n) {
    var v = Math.round(+n);
    if (!isFinite(v)) return "";
    if (Math.abs(v) < 10000) return fmtNum(+n);
    var eok = Math.floor(v / 1e8), man = Math.floor((v % 1e8) / 1e4), rest = v % 1e4;
    var out = [];
    if (eok) out.push(fmtNum(eok) + "억");
    if (man) out.push(fmtNum(man) + "만");
    if (rest && !eok) out.push(fmtNum(rest));
    return out.join(" ");
  }

  /* 글(이미 HTML로 바뀐 것)을 낱말·글자로 쪼갠다. 태그와 &…; 는 그대로 둔다 */
  function letters(html, start) {
    var i = start || 0;
    return String(html).split(/(<[^>]+>)/).map(function (part) {
      if (!part || part.charAt(0) === "<") return part;
      return part.split(/(\s+)/).map(function (w) {
        if (!w) return "";
        if (/^\s+$/.test(w)) return " ";
        var chars = w.match(/&[#a-z0-9]+;|[\s\S]/gi) || [];
        return '<span class="cw">' + chars.map(function (ch) { return '<span class="cc" style="--i:' + (i++) + '">' + ch + "</span>"; }).join("") + "</span>";
      }).join("");
    }).join("");
  }

  /* 장면 효과가 쓰는 도우미 */
  function helpers(slide) {
    var md = g.DeckRender && g.DeckRender.md ? g.DeckRender.md : esc;
    return { esc: esc, md: md, num: fmtNum, kNum: kNum, letters: letters, pic: M.slideHasPic(slide) ? slide.image.src : "" };
  }

  function sceneHTML(slide, sc) {
    var def = M.SCENE[sc.name], fx = g.CineFX && g.CineFX[sc.name];
    if (!def || !fx || typeof fx.build !== "function") return "";
    var inner = "";
    try { inner = fx.build(sc, helpers(slide)) || ""; } catch (e) { return ""; }
    var step = sc.s > 0 ? " f" : "";
    /* 내용 칸을 덮는 효과(panel)는 제 단계에서만 보이고 다음 클릭에 사라진다: 덮인 카드·사진·글이 계속 가려지지 않게
       (2026-12-07 사용자 그림 '가야의 철' 퍼져 나감이 카드 위를 끝까지 덮음). 맨 끝 단계의 효과는 다음 단계가 없으니 그대로 남는다 */
    /* 치고 빠지기(2026-12-07 사용자): 사진 효과 말고는 모두 제 단계에서만 보이고, 다음 클릭(다음 내용·답 공개)이 오면 빠진다.
       먼저 들어간 효과가 빠져야 다음 것이 들어온다 — 생각할 시간 막대·질문 상자·도장이 뒤에 나온 답·카드를 덮지 않게 */
    var gone = def.layer !== "photo" ? ' data-u="' + (sc.s > 0 ? sc.s : 0) + '"' : "";
    var slotCls = M.needsSlot(sc.name) ? " c-slotfx" : "";
    return '<div class="c-layer c-L-' + def.layer + " c-fx-" + sc.name + slotCls + step + '" data-cfx="' + sc.name + '" data-s="' + (sc.s > 0 ? sc.s : 0) + '"' + gone +
      (def.layer === "over" || def.layer === "photo" ? ' aria-hidden="true"' : "") + ">" + inner + "</div>";
  }

  function Ctx(slide, deck, opts) {
    this.slide = slide;
    this.edit = !!opts.edit;
    this.a = M.cleanAnim(isObj(slide.anim) ? slide.anim : {}, { hasPic: M.slideHasPic(slide) || undefined, type: slide.type });
    /* 발표 화면에서만: 덮는 장면 효과에 제 클릭을 따로 준다(편집 화면은 마지막 모습만 보이므로 그대로) */
    this.slot = this.edit ? -1 : M.slotOf(this.a);
    if (this.slot >= 0) this.a = M.shiftAnim(this.a, this.slot);
    this.quiet = this.a.quiet === true;
    this.blur = !this.edit && !this.quiet && this.a.blurText === true;
    this.until = Array.isArray(this.a.until) ? this.a.until : [];
  }
  Ctx.prototype.uAttr = function (n) {
    var u = this.edit ? 0 : +this.until[n - 1] || 0;
    return u > 0 ? ' data-u="' + u + '"' : "";
  };
  Ctx.prototype.letters = function (html) { return letters(html, 0); };
  /* 내용(글·카드·그림·도형) HTML 의 클릭 차례를 장면 효과 자리만큼 뒤로 민다 */
  Ctx.prototype.shiftHTML = function (html) {
    var k = this.slot;
    if (k < 0 || !html) return html;
    return String(html).replace(/(\sdata-s=")(\d+)"/g, function (m, pre, n) { return pre + (+n >= k ? +n + 1 : +n) + '"'; });
  };
  Ctx.prototype.section = function () {
    var a = this.a, s = this.slide;
    if (this.edit) {
      var name = a.scene && M.SCENE[a.scene.name] ? M.SCENE[a.scene.name].label : "";
      return { cls: " c-edit", attr: "", html: name ? '<div class="c-chip" title="시네마틱 장면 효과 (발표 화면에서 움직여요)">시네마틱 · ' + esc(name) + "</div>" : "" };
    }
    var cls = " c-on" + (this.quiet ? " c-quiet" : "");
    var attr = "";
    var html = "";
    /* 제 클릭 효과로 단계가 한 칸 밀렸으면 상한도 한 칸 늘린다(12단계 설정이 13단계로 밀려도 닿게) */
    var n = M.stepsUsed(a, this.slot >= 0 ? 13 : 0);
    for (var k = 1; k <= n; k++) html += '<i class="f c-mark" data-s="' + k + '" aria-hidden="true"></i>';
    /* 효과 뒤에 클릭이 하나 더 있어야 효과가 빠지고 내용이 돌아온다. 이 '빠지는 클릭'(c-exit)은
       질문 답·정답 공개가 있으면 그 첫 클릭이 대신한다(player.js stepsOf) — 답이 두 클릭 밀리지 않게 */
    if (this.slot >= 0) {
      cls += " c-slot";
      attr += ' data-cslot="' + this.slot + '"';
      if (this.slot + 1 > n) html += '<i class="f c-mark c-exit" data-s="' + (this.slot + 1) + '" aria-hidden="true"></i>';
    }
    if (a.focus) attr += " data-cfocus='" + esc(JSON.stringify(a.focus)) + "'";
    if (a.picMood) attr += ' data-cmood="' + esc(a.picMood.join("|")) + '"';
    if (a.stamp) html += '<b class="c-stamp' + (a.stamp.s > 0 ? " f" : " c-now") + '" data-s="' + a.stamp.s + '">' + esc(a.stamp.t) + "</b>";
    if (a.scene) {
      var def = M.SCENE[a.scene.name];
      cls += " c-sc-" + a.scene.name + " c-has-" + def.layer;
      html += sceneHTML(s, a.scene);
    }
    return { cls: cls, attr: attr, html: html };
  };

  function ctx(slide, deck, opts) {
    if (!M || !M.isOn(deck) || !slide) return null;
    return new Ctx(slide, deck, opts || {});
  }

  g.CineRender = { ctx: ctx, letters: letters, helpers: helpers, kNum: kNum, fmtNum: fmtNum };
})(typeof window !== "undefined" ? window : globalThis);

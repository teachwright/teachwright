/* 장면 그리기: 덱 JSON의 장면 하나를 1600×900 HTML로 바꾼다.
   편집기 미리보기, 발표 화면, 내보낸 HTML이 모두 이 파일을 쓴다. */
(function (g) {
  "use strict";

  /* 틀을 쓰지 않는 표지형 장면 */
  var FRAMELESS = ["cover", "section", "finale", "kinetic"];
  var TYPES = {
    cover: "표지", goals: "학습 목표", question: "핵심 질문", section: "장 표지",
    content: "설명", timeline: "연표", cards: "카드", compare: "비교", flow: "흐름",
    image: "사진 자료", embed: "영상·웹", table: "표", options: "선택지 비교", chart: "차트", source: "자료 읽기", vocab: "핵심어",
    numbers: "핵심 수치", map: "지도", quiz: "확인 문제", order: "순서 맞히기",
    think: "생각 나누기", activity: "활동", summary: "정리", finale: "마무리", kinetic: "타이포그래피",
    solve: "풀이 단계", lab: "실험 기록", ask: "결정 요청", free: "자유 편성", sentence: "문장 분석"
  };

  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c];
    });
  }

  /* **굵게**, ==형광펜==, [글](https://주소) 링크, 줄바꿈만 쓰는 간단한 표기 */
  var NB = " ";
  /* 숫자와 단위, 날짜 조각이 줄바꿈으로 갈라지지 않게 붙인다 */
  function keepTogether(s) {
    return s
      .replace(/(\d+년)\s+(?=\d+월)/g, "$1" + NB).replace(/(\d+월)\s+(?=\d+일)/g, "$1" + NB)
      .replace(/(\d+\.)\s(?=\d)/g, "$1" + NB)
      .replace(/(^|\s)(약|총|제|단|첫)\s(?=\d)/g, "$1$2" + NB)
      .replace(/(\d[\d,.]*)\s(?=(만|억|천|명|개|곳|원|배|%|km|kg|쪽|차시|차|분|초|시간|년|월|일)(?![가-힣]{2}))/g, "$1" + NB);
  }
  /* <보기> · <자료 1> 같은 짧은 꺾쇠 묶음은 꺾쇠와 글이 줄바꿈으로 갈라지지 않게 한 조각으로 */
  function keepBrackets(s) { return s.replace(/&lt;([^&<>\s][^&<>]{0,7})&gt;/g, '<span class="nb">&lt;$1&gt;</span>'); }
  function md(s) {
    return keepBrackets(keepTogether(esc(s)))
      .replace(/\*\*(.+?)\*\*/g, "<b>$1</b>")
      .replace(/==(.+?)==/g, '<em class="k">$1</em>')
      .replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>')
      .replace(RT_RE, function (m0, spec, inner) { var st = rtStyle(spec); return st ? '<span class="rt" style="' + st + '">' + inner + "</span>" : inner; })
      .replace(/\n/g, "<br>");
  }

  /* 글자 조각 서식: {{c:#d23a2c;s:1.3|글자}} → 색과 크기(앞 글자의 배수)를 바꾼 글자 */
  var RT_RE = /\{\{((?:[cs]:[#\w.]{1,9};?){1,2})\|([\s\S]+?)\}\}/g;
  function rtStyle(spec) {
    var out = "";
    spec.split(";").forEach(function (kv) {
      var k = kv.slice(0, 2), v = kv.slice(2);
      if (k === "c:" && /^#[0-9a-fA-F]{3,6}$/.test(v)) out += "color:" + v + ";";
      if (k === "s:" && +v >= 0.3 && +v <= 5) out += "font-size:" + (+v) + "em;";
    });
    return out;
  }
  function plain(s) { return String(s == null ? "" : s).replace(RT_RE, "$2"); }

  /* 장면 위 상자 덮어쓰기(옮기기·크기·글자 크기·색): 장면 안에서만 듣는 CSS로 바꾼다.
     열쇠 "p:경로|n" = 그 글 칸(data-p)에서 n칸 위 상자, "i:경로|n" = 사진 칸(data-pic)에서 n칸 위 */
  var HEX = /^#[0-9a-fA-F]{3,6}$/;
  function num(v, lo, hi) { v = +v; return isFinite(v) ? Math.max(lo, Math.min(hi, v)) : null; }
  function laySel(sid, key) {
    var m = /^([pi]):([\w.]{1,80})\|(\d)$/.exec(key);
    if (!m) return "";
    var anchor = "[" + (m[1] === "p" ? "data-p" : "data-pic") + '="' + m[2] + '"]';
    var up = +m[3];
    var scope = '.slide[data-sid="' + sid + '"] .fit ';
    if (!up) return scope + anchor;
    return scope + ":has(> " + new Array(up).join("* > ") + anchor + ")";
  }
  function layCss(s, sid) {
    var lay = s.lay && typeof s.lay === "object" ? s.lay : null;
    if (!lay) return "";
    var css = "";
    Object.keys(lay).forEach(function (key) {
      var o = lay[key] || {}, sel = laySel(sid, key);
      if (!sel) return;
      var z = num(o.z, 0.3, 5) || 1, st = "";
      var dx = num(o.dx, -1600, 1600), dy = num(o.dy, -900, 900), w = num(o.w, 20, 1600), hh = num(o.h, 20, 900);
      if (dx || dy) st += "translate:" + ((dx || 0) / z) + "px " + ((dy || 0) / z) + "px;";
      if (z !== 1) st += "zoom:" + z + ";";
      if (w) st += "width:" + (w / z) + "px;max-width:none;flex:none;";
      if (hh) st += "height:" + (hh / z) + "px;max-height:none;";
      if (HEX.test(o.c || "")) st += "color:" + o.c + ";--ink:" + o.c + ";--muted:" + o.c + ";";
      if (/^(left|center|right)$/.test(o.al || "")) st += "text-align:" + o.al + ";";
      if (o.hide) st += "display:none;";
      if (!st) return;
      css += sel + "{" + st + "position:relative;z-index:3}";
      /* 글 칸 자체의 폭을 바꾼 경우(2026-12-03): 줄 안 글 조각(span·b 등)도 그 폭 안에서 줄이 바뀌게 inline-block으로 */
      if (w && /^p:[\w.]+\|0$/.test(key)) css += sel + ":is(span,b,strong,em,small,i,a,label){display:inline-block;vertical-align:top}";
      /* 상자 글자 색: 안쪽 글자에 따로 정한 색(강조색 등)보다 앞선다. 고른 글자 조각(.rt)의 색은 그대로 */
      if (HEX.test(o.c || "")) css += sel + " :not(.rt){color:inherit}";
      if (hh && key.charAt(0) === "i") {
        /* 사진 칸을 싼 칸(단 전체 등)을 고른 경우: 그 칸을 세로 flex로 만들어 사진 칸이 남은 높이를 갖게 한다 */
        if (+key.split("|")[1] > 0) {
          css += sel + "{display:flex;flex-direction:column}" + sel + " figure.ph{flex:1 1 0;min-height:0}";
          sel = sel + " figure.ph";
        }
        css += sel + ">img{flex:1 1 0;min-height:0;max-height:none;height:0;object-fit:var(--pic-fit,cover)}";
        /* 번호 붙은 사진(.hot-in 안의 그림): 그림을 감싼 칸이 높이를 나눠 갖고, 그림은 비율을 지켜 그 높이에 맞춘다.
           예전에는 안쪽 그림에 height:0이 걸려 크기를 바꾸면 사진이 사라졌다 (2026-11-30 사용자 신고) */
        css += sel + ">.hot-in{flex:1 1 0;min-height:0;width:fit-content;max-width:100%;align-self:center}" +
          sel + ">.hot-in>img{height:100%;width:auto;max-width:100%;max-height:none;object-fit:contain}" +
          sel + ">.sim-box{flex:1 1 0;min-height:0;max-height:none;aspect-ratio:auto}";
      }
    });
    return css ? "<style>" + css + "</style>" : "";
  }

  /* 도형 그림: 상자 크기에 맞춰 늘어나는 SVG (선 굵기는 늘어나지 않게) */
  function svgWrap(inner) { return '<svg class="shape-g" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">' + inner + "</svg>"; }
  function paint(fill, stroke, sw) { return ' fill="' + fill + '" stroke="' + stroke + '" stroke-width="' + sw + '" vector-effect="non-scaling-stroke"'; }
  var SHAPES = {
    rect: function (f, s, w) { return svgWrap('<rect x="1" y="1" width="98" height="98"' + paint(f, s, w) + "/>"); },
    round: function (f, s, w) { return svgWrap('<rect x="1" y="1" width="98" height="98" rx="12" ry="12"' + paint(f, s, w) + "/>"); },
    ellipse: function (f, s, w) { return svgWrap('<ellipse cx="50" cy="50" rx="49" ry="49"' + paint(f, s, w) + "/>"); },
    line: function (f, s, w) { return svgWrap('<line x1="0" y1="50" x2="100" y2="50"' + paint("none", s, w) + "/>"); },
    arrow: function (f, s, w) {
      return svgWrap('<line x1="0" y1="50" x2="92" y2="50"' + paint("none", s, w) + '/><path d="M80 20 L100 50 L80 80"' + paint("none", s, w) + ' stroke-linejoin="round" stroke-linecap="round"/>');
    }
  };

  /* 자유 글상자·그림·동영상·도형: 장면 어디에나 놓는 상자 (PPT의 텍스트 상자·그림·동영상·도형 삽입) */
  function objsHTML(c, s) {
    var list = arr(s.objs);
    if (!list.length) return "";
    var html = list.map(function (o, i) {
      if (!o || typeof o !== "object") return "";
      var an = c.objAnim(i);
      if (simOK(o.sim)) {
        var sx = num(o.x, -400, 1600), sy = num(o.y, -300, 900), sw2 = num(o.w, 120, 1600) || 760, sh = num(o.h, 80, 900) || 475;
        return '<div class="obj obj-sim' + an.cls + '" data-o="' + i + '"' + an.attr + ' style="left:' + (sx == null ? 760 : sx) + "px;top:" + (sy == null ? 240 : sy) + "px;width:" + sw2 + "px;height:" + sh + 'px">' + simHTML(o.sim) + "</div>";
      }
      var isImg = !!o.src;
      var x = num(o.x, -400, 1600), y = num(o.y, -300, 900);
      var w = num(o.w, 20, 1600) || (isImg ? 600 : 520), hh = num(o.h, 20, 900);
      if (x == null) x = isImg ? 500 : 540;
      if (y == null) y = isImg ? 220 : 380;
      var isVid = !!(o.vid || o.file), shape = SHAPES[o.shape] ? o.shape : "";
      if (isVid && !hh) hh = Math.round(w * 9 / 16);
      if (shape && !hh) hh = shape === "line" ? 40 : 240;
      var st = "left:" + x + "px;top:" + y + "px;width:" + w + "px;" + (hh || isImg ? "height:" + (hh || 420) + "px;" : "");
      if (isImg) return '<div class="obj obj-i' + an.cls + '" data-o="' + i + '"' + an.attr + ' style="' + st + '"><img src="' + esc(o.src) + '" alt="' + esc(o.alt || "") + '"></div>';
      /* 동영상: 앱 안에서는 올린 파일(o.vid), 내보낸 HTML에서는 같은 폴더의 파일 이름(o.file)으로 재생한다 */
      if (isVid) {
        return '<div class="obj obj-v' + an.cls + '" data-o="' + i + '"' + an.attr + ' style="' + st + '" data-file="' + esc(o.file || "") + '"><video src="' + esc(o.vid || o.file) + '" controls playsinline preload="metadata"' +
          (o.poster ? ' poster="' + esc(o.poster) + '"' : "") + '></video><div class="v-miss"><b>동영상을 찾지 못했습니다</b><span>' + esc(o.file || "") + " 파일을 이 HTML 파일과 같은 폴더에 두세요.</span></div></div>";
      }
      /* 도형: 사각형·둥근 사각형·원·화살표·선. 안에 글을 쓸 수 있다 */
      if (shape) {
        var fill = HEX.test(o.fill || "") || o.fill === "none" ? o.fill : (shape === "line" || shape === "arrow" ? "none" : "var(--accent-soft)");
        var stroke = HEX.test(o.stroke || "") ? o.stroke : "var(--accent)";
        var sw = num(o.sw, 0, 30); if (sw == null) sw = 4;
        var tst = "font-size:" + (num(o.fs, 10, 300) || 32) + "px;" + (HEX.test(o.color || "") ? "color:" + o.color + ";" : "") + (o.bold ? "font-weight:800;" : "");
        var txt = shape === "line" || shape === "arrow" ? "" : (o.text || c.edit ? '<div class="shape-t" style="' + tst + '">' + c.t("div", "objs." + i + ".text", o.text, "obj-text", "") + "</div>" : "");
        return '<div class="obj obj-s s-' + shape + an.cls + '" data-o="' + i + '"' + an.attr + ' style="' + st + '">' + SHAPES[shape](fill, stroke, sw) + txt + "</div>";
      }
      if (!c.edit && !o.text) return "";
      st += "font-size:" + (num(o.fs, 10, 300) || 36) + "px;" + (HEX.test(o.color || "") ? "color:" + o.color + ";" : "") +
        (/^(left|center|right)$/.test(o.al || "") ? "text-align:" + o.al + ";" : "") + (o.bold ? "font-weight:800;" : "");
      return '<div class="obj obj-t' + an.cls + '" data-o="' + i + '"' + an.attr + ' style="' + st + '">' + c.t("div", "objs." + i + ".text", o.text, "obj-text", "글을 입력하세요") + "</div>";
    }).join("");
    return '<div class="objs">' + html + "</div>";
  }

  /* 영상·웹 주소를 장면 안에 넣을 수 있는 주소로 바꾼다 */
  function embedUrl(u) {
    u = String(u || "").trim();
    if (!/^https?:\/\//.test(u)) return "";
    var yt = /(?:youtube\.com\/watch\?v=|youtu\.be\/|youtube\.com\/shorts\/)([\w-]{6,})/.exec(u);
    if (yt) {
      var t = /[?&]t=(\d+)/.exec(u);
      return "https://www.youtube-nocookie.com/embed/" + yt[1] + "?rel=0&cc_load_policy=1&cc_lang_pref=ko" + (t ? "&start=" + t[1] : "");
    }
    return u;
  }

  function arr(v) { return Array.isArray(v) ? v : []; }

  /* 함께 견주거나 활동 내내 봐야 하는 장면은 처음부터 모두 보인다 (분절 원리) */
  var NO_REVEAL = ["compare", "activity", "think", "table", "options", "vocab", "cover", "finale"];
  function Ctx(opts, slide) {
    this.edit = !!opts.edit;
    this.student = !!opts.student;
    var def = NO_REVEAL.indexOf(slide.type) < 0;
    this.reveal = (slide.reveal == null ? def : slide.reveal !== false) && !opts.edit;
    this.n = 0;
    /* 애니메이션 편성(s.anim): 요소마다 몇 번째 클릭에 나올지(map, 0 = 처음부터 보임)와 등장 방식(fx, fxs) */
    var a = slide.anim && typeof slide.anim === "object" ? slide.anim : null;
    this.anim = a;
    this.mapMax = a && Array.isArray(a.map) ? a.map.reduce(function (m, v) { return Math.max(m, +v || 0); }, 0) : 0;
    /* 장면이 나타나는 순간 함께 움직이는 것 (클릭 단계와 따로): 제목 타이포그래피(kt) · 사진 등장(pic) · 사진 모션(picMove) */
    /* 타이포그래피 장면(kinetic)은 자기 글자 움직임이 따로 있어 제목 움직임을 겹쳐 걸지 않는다 */
    this.kts = a && a.kts && typeof a.kts === "object" ? a.kts : {};
    this.mos = a && a.mo && typeof a.mo === "object" ? a.mo : {};
    var tk = this.kts.title || (a && a.kt);
    this.ktTitle = a && slide.type !== "kinetic" && KT_STYLES.indexOf(tk) >= 0 ? tk : "";
    this.skip = 0;
    this.picFx = a && PIC_FX.indexOf(a.pic) >= 0 ? a.pic : "";
    this.picMove = a && a.picMove === "drift" ? "drift" : "";
    this.deck = opts.deck || null;
    this.head = "";
    this.band = "";
    /* 시네마틱 덱(d.cine.on)이면 장면의 시네마틱 도우미(engine/cine/cine-render.js), 아니면 null */
    this.cine = g.CineRender ? g.CineRender.ctx(slide, opts.deck, opts) : null;
  }
  /* 시네마틱 '몇 단계까지 보이기'(data-u): n번째 단계 요소 */
  Ctx.prototype.uA = function (n) { return this.cine ? this.cine.uAttr(n) : ""; };
  var PIC_FX = ["fade", "zoom", "left", "right", "rise", "wipe", "blur", "pop"];
  /* 장면 틀에 붙는 움직임 표시: 실제 움직임은 deck.css가 발표 중(.pl-slide.cur)에만 건다 */
  function motionClass(c) {
    return (c.ktTitle ? " has-kt" : "") + (c.picFx ? " pic-" + c.picFx : "") + (c.picMove ? " pic-drift" : "") + (c.picFx || c.picMove ? " mo-pic" : "");
  }
  /* 등장 방식: 위로 떠오르기(rise, 기본), 서서히, 왼쪽·오른쪽·위에서, 튀어나오기, 확대, 흐림에서 선명, 펼치기, 뒤집기, 통통 */
  var FX = ["rise", "fade", "left", "right", "down", "pop", "zoom", "blur", "wipe", "flip", "bounce"];
  function fxClass(name) { return name && name !== "rise" && FX.indexOf(name) >= 0 ? " fx-" + name : ""; }
  /* 단계 공개: 다음 버튼을 누를 때마다 하나씩 나타나는 요소 */
  Ctx.prototype.f = function (extra, quiet) {
    var cls = extra ? " " + extra : "";
    /* 편집 화면: 나타나기는 하지 않지만 몇 번째 칸인지(data-k)는 붙인다 (애니메이션 편집에서 장면 위 요소를 찾을 때 쓴다) */
    if (!this.reveal && this.edit) { this.n += 1; return 'class="' + cls.trim() + '" data-k="' + this.n + '"'; }
    if (!this.reveal) return 'class="' + cls.trim() + '"';
    this.n += 1;
    cls += this.edit ? "" : moClass(this.mos["item:" + this.n]);
    /* 번호만 차지하고 클릭을 기다리지 않는 칸 (장면과 함께 나오는 사진): 뒤 칸들의 단계가 밀리지 않게 skip을 센다 */
    if (quiet) { this.skip += 1; return 'class="' + cls.trim() + '" data-k="' + this.n + '"' + this.uA(this.n); }
    var a = this.anim, step = this.n - this.skip, fx = a ? a.fx : "";
    if (a && Array.isArray(a.map)) {
      var m = a.map[this.n - 1];
      if (m === 0) return 'class="' + cls.trim() + '" data-k="' + this.n + '"' + this.uA(this.n);
      step = m > 0 ? +m : this.mapMax + (this.n - a.map.length);
    }
    if (a && Array.isArray(a.fxs) && a.fxs[this.n - 1]) fx = a.fxs[this.n - 1];
    return 'class="f' + fxClass(fx) + cls + '" data-s="' + step + '" data-k="' + this.n + '"' + this.uA(this.n);
  };
  /* 자유 상자(글상자·그림·도형)도 클릭하면 나타나게 할 수 있다: s.anim.objs[i] = { s: 단계, fx: 방식 } */
  Ctx.prototype.objAnim = function (i) {
    var a = this.anim, o = a && Array.isArray(a.objs) ? a.objs[i] : null;
    var mo = this.edit ? "" : moClass(this.mos["obj:" + i]);
    if (this.edit || !o || !(+o.s > 0)) return { cls: mo, attr: "" };
    return { cls: " f" + fxClass(o.fx || a.fx) + mo, attr: ' data-s="' + (+o.s) + '"' };
  };
  /* 계속 움직이기 (모션그래픽): 나타난 뒤 은은하게 계속 움직인다. 고르지 않으면 없음 */
  var MO_FX = ["float", "pulse", "wiggle", "glow", "drift"];
  function moClass(v) { return MO_FX.indexOf(v) >= 0 ? " mo-" + v : ""; }
  /* 제목·머리글·핵심 줄 같은 낱개 글도 클릭하면 나타나게 할 수 있다: s.anim.parts["글 위치"] = { s: 단계, fx: 방식 } */
  Ctx.prototype.partAnim = function (path) {
    var a = this.anim, ps = a && a.parts && typeof a.parts === "object" ? a.parts : null;
    var o = ps && Object.prototype.hasOwnProperty.call(ps, path) ? ps[path] : null;
    if (this.edit || !o || !(+o.s > 0)) return null;
    return { cls: "f" + fxClass(o.fx || a.fx), s: +o.s };
  };
  /* 고칠 수 있는 글: 편집 모드에서는 화면에서 바로 고친다 */
  Ctx.prototype.t = function (tag, path, value, cls, ph) {
    var pa = this.partAnim(path);
    var kt = this.edit ? "" : (path === "title" ? this.ktTitle : (KT_STYLES.indexOf(this.kts[path]) >= 0 ? this.kts[path] : ""));
    var mo = this.edit ? "" : moClass(this.mos["part:" + path]).trim();
    var allCls = [cls, pa && pa.cls, kt ? "kt-" + kt + " kt-el" : "", mo].filter(Boolean).join(" ");
    var attrs = allCls ? ' class="' + allCls + '"' : "";
    /* data-p는 발표·내보내기에도 남긴다: 상자 옮기기·크기 덮어쓰기가 이 표시로 상자를 찾는다 */
    attrs += ' data-p="' + path + '"';
    if (pa) attrs += ' data-s="' + pa.s + '"';
    if (this.edit) {
      attrs += ' contenteditable="true" spellcheck="false"';
      if (ph) attrs += ' data-ph="' + esc(ph) + '"';
    }
    if (!this.edit && (value == null || value === "")) return "";
    /* 제목 타이포그래피(anim.kt): 발표 화면에서 제목 낱말이 차례로 움직이며 나온다 (클릭 단계로 나오는 제목은 그대로) */
    if (kt) {
      var gap = KT_GAP[kt] || 0.1, d = 0.15;
      var words = ktWords(md(value)).map(function (w) {
        if (w.br) return "<br>";
        var x = '<span class="kt-w" style="--d:' + d.toFixed(2) + 's">' + w.h + "</span>";
        d += gap;
        return x;
      }).join(" ");
      return "<" + tag + attrs + ">" + words + "</" + tag + ">";
    }
    /* 시네마틱 제목: 한 글자씩 흐릿하게 (anim.blurText) */
    if (path === "title" && this.cine && this.cine.blur) return "<" + tag + attrs + '><span class="c-letters">' + this.cine.letters(md(value)) + "</span></" + tag + ">";
    return "<" + tag + attrs + ">" + md(value) + "</" + tag + ">";
  };

  /* 장면 틀 (2026-12-01 디자인 규칙 2장): 머리글 줄·제목은 머리 자리(c.head), 핵심·안전·승인 띠는 띠 자리(c.band)에 담고
     빈 글을 돌려준다. slideHTML이 [머리 자리][내용 칸 .zone][띠 자리] 순서로 조립하므로 제목과 띠는 모든 장면에서 같은 자리에 놓인다.
     장면 종류별 함수는 예전처럼 eyebrow(…) + title(…) + … + key(…)를 이어 붙이면 된다 */
  function goalNo(s) { var n = Math.floor(+(s && s.goal) || 0); return n >= 1 && n <= 9 ? n : 0; }
  function eyebrow(c, s, deck) {
    var ch = arr(deck.chapters)[s.ch] || "";
    var label = s.eyebrow || ch;
    var src = s.src || c.edit ? c.t("span", "src", s.src, "src", "출처 (교과서 쪽)") : "";
    /* 어느 학습 목표의 장면인지(선택 칸 goal: 1·2…). 없으면 표시하지 않는다 */
    var goal = goalNo(s) ? '<span class="eb-goal">목표 ' + goalNo(s) + "</span>" : "";
    /* 머리글이 없어도 줄은 남긴다: 제목 윗선이 장면마다 같아야 한다 */
    c.head += '<div class="eyebrow' + (label || src || goal || c.edit ? "" : " eb-none") + '">' + c.t("span", "eyebrow", label, "eb", "머리글") + goal + src + "</div>";
    return "";
  }
  function titleHTML(c, s, tag) {
    var stamp = s.stamp ? '<div class="stamp">' + esc(s.stamp) + "</div>" : "";
    return stamp + c.t(tag || "h2", "title", s.title, "title", "제목");
  }
  function title(c, s, tag) { c.head += titleHTML(c, s, tag); return ""; }

  /* 띠 자리(장면 아래 같은 자리 하나): 수업 덱은 '핵심' 색 띠, 발표 덱은 가벼운 결론 줄(.key-line, 요약 장면만 '결론' 꼬리표).
     덱에 적힌 핵심 글은 덱 종류와 상관없이 화면에 보인다 (DeckLayout.bandFor) */
  function key(c, s) {
    var b = g.DeckLayout ? g.DeckLayout.bandFor(s, c.deck) : { show: true, chip: "핵심", line: false };
    if (!b.show || (!s.key && !c.edit)) return "";
    var chip = b.chip ? '<span class="key-chip">' + b.chip + "</span>" : "";
    c.band += "<div " + c.f("key band" + (b.line ? " key-line" : "")) + ">" + chip + c.t("span", "key", s.key, "key-t", (b.chip || "결론") + " 한 줄") + "</div>";
    return "";
  }

  function question(c, s, path) {
    var q = s[path] || {};
    if (!q.q && !c.edit) return "";
    var a = q.a && !c.student ? ' data-a="' + esc(q.a) + '"' : "";
    var html = "<div " + c.f("qwrap") + a + ">" + c.t("p", path + ".q", q.q, "q", "학생에게 던질 질문") + "</div>";
    if (c.edit) html += c.t("p", path + ".a", q.a, "q-ans", "예상 답 (발표 때 누르면 나타남)");
    return html;
  }

  /* ---------- 움직이는 그림 (sims.js) ----------
     sim = { kind: "particles"|"circuit"|…, cfg: {…} }. 편집 화면·PPT·인쇄에는 정지 그림, 발표 화면에서는 움직인다 */
  function simOK(sim) { return !!(sim && typeof sim === "object" && /^[a-z]{2,20}$/.test(String(sim.kind || ""))); }
  function simHTML(sim) {
    var S = g.TeachwrightSims, cfg = sim.cfg && typeof sim.cfg === "object" ? sim.cfg : {};
    var known = S && S.kinds && S.kinds.some(function (k) { return k.id === sim.kind; });
    var poster = "";
    /* sim.clear: 판 바탕 없이(투명하게) 그린다 — sims.js 가 data-clear 를 읽고, deck.css 가 그림 칸 바탕을 뺀다 */
    var clear = sim.clear === true;
    if (known) { try { poster = S.poster(sim.kind, cfg, { clear: clear }); } catch (e) { poster = ""; } }
    if (!poster) poster = '<div class="sim-miss"><b>움직이는 그림</b><span>' + esc(sim.kind) + "</span></div>";
    return '<div class="sim" data-sim="' + esc(sim.kind) + '" data-cfg="' + esc(JSON.stringify(cfg)) + '"' + (clear ? ' data-clear="1"' : "") + ">" + poster + "</div>";
  }

  /* ---------- 지도 (maps.js · maps-draw.js) ----------
     map = { view, borders, regions, points, routes, lines, … }. 지도 칸(.map-box)에 설정을 함께 적어 두면
     layout.js(fitMaps)가 칸의 실제 크기를 재서 그 크기로 다시 그린다 — 지도 속 글자가 줄어들지 않는다 */
  function mapOK(m) { return !!(m && typeof m === "object" && !Array.isArray(m) && (Array.isArray(m.points) || Array.isArray(m.regions) || Array.isArray(m.routes) || m.view)); }
  function mapBox(spec, mode, stepBase, w, h) {
    var M = g.TeachwrightMaps, res = null;
    if (M && M.render) { try { res = M.render(spec, { w: w, h: h, mode: mode, stepBase: stepBase }); } catch (e) { res = null; } }
    var inner = res && res.svg ? res.svg : '<div class="sim-miss"><b>지도</b><span>' + (res && res.warnings[0] ? esc(res.warnings[0]) : "지도를 그리지 못했습니다") + "</span></div>";
    return { res: res, html: '<div class="map-box" data-map="' + esc(JSON.stringify(spec)) + '" data-mode="' + mode + '" data-sb="' + stepBase + '">' + inner + "</div>" };
  }

  /* 그림 칸에 실제로 무엇이 들어 있나: "sim"(움직이는 그림) | "src"(사진) | ""(없음).
     둘 다 있는 예전 자료는 움직이는 그림을 먼저 그린다. 표지·장 표지·사진 칸·설명 표시가 모두 이 답 하나를 쓴다
     (2026-11-30: 표지만 움직이는 그림을 그리지 않아 "넣었는데 안 보이고 설명만 남는" 일이 있었다) */
  function picKind(img) {
    if (!img || typeof img !== "object") return "";
    return simOK(img.sim) ? "sim" : img.src ? "src" : mapOK(img.map) ? "map" : "";
  }
  /* 지금 그림에 붙일 설명. 그림이 없으면 설명도 없다. 움직이는 그림인데 AI 그림·인터넷 사진 표시(ai·web)가 남아 있으면
     그 설명은 지워진 예전 사진의 출처이므로 그리지 않는다 (예전에 깨진 자료를 안전하게) */
  function capOf(img) {
    var k = picKind(img);
    if (!k || (k === "sim" && (img.ai || img.web))) return "";
    return img.caption || "";
  }
  /* 표지·장 표지 바탕 그림 (cls: cover-img | sec-img, pos: 표지 자리 값) */
  function bgPic(img, cls, pos) {
    var k = picKind(img);
    if (k === "sim") return '<div class="' + cls + " " + cls.replace("-img", "-sim") + '"' + (pos ? ' style="' + pos + '"' : "") + ">" + simHTML(img.sim) + "</div>";
    /* AI가 만든 그림·도형 그림(SVG)은 자르지 않는다: 그림 전체가 보이게 크기만 맞춘다(.ai-fit, 2026-12-01 사용자 지시).
       표지 사진 판은 layout.js(coverRoom)가 그림 비율에 맞춰 판 크기를 다시 잡는다 */
    var whole = k === "src" && (img.ai || /\.svg(\?|$)/i.test(String(img.src))) ? " ai-fit" : "";
    if (k === "src") return '<div class="' + cls + whole + '" style="' + (pos || "") + "background-image:url('" + esc(img.src) + "')\"" + (pos ? ' data-placed="1"' : "") + "></div>";
    return "";
  }

  function figure(c, img, path, cls) {
    img = img || {};
    var cap = c.t("figcaption", path + ".caption", capOf(img), "", "사진 설명 · 출처");
    /* 그림 칸에 넣은 지도: 움직이는 그림과 같은 칸(.sim-box)을 써서 배치 규칙을 그대로 따른다. 발표 화면에서는 위치가 저절로 차례로 나타난다 */
    if (picKind(img) === "map") {
      var ma = c.f("ph ph-sim ph-map " + (cls || ""), c.picFx && path === "image" && !c.edit);
      return "<figure " + ma + ' data-pic="' + path + '"' + (c.edit ? ' data-img="' + path + '"' : "") + '><div class="sim-box">' + mapBox(img.map, c.edit ? "static" : "auto", 0, 680, 425).html + "</div>" + cap + "</figure>";
    }
    if (simOK(img.sim)) {
      var sa = c.f("ph ph-sim " + (cls || ""), c.picFx && path === "image" && !c.edit);
      return "<figure " + sa + ' data-pic="' + path + '"' + (c.edit ? ' data-img="' + path + '"' : "") + '><div class="sim-box">' + simHTML(img.sim) + "</div>" + cap + "</figure>";
    }
    if (img.src) {
      /* 사진 등장 효과(anim.pic)를 정했으면 클릭을 기다리지 않고 장면과 함께 나온다 */
      /* AI 그림·도형 그림(SVG)은 칸 크기를 바꿔도 잘리지 않고 전체가 보이게 (ai-pic, 2026-11-30 사용자 요청) */
      var aiPic = img.ai || /\.svg(\?|$)/i.test(String(img.src)) ? " ai-pic" : "";
      var fa = c.f("ph " + (cls || "") + aiPic, c.picFx && path === "image" && !c.edit);
      return "<figure " + fa + ' data-pic="' + path + '"><img src="' + esc(img.src) + '" alt="' + esc(img.alt || img.caption || "") + '">' + cap + "</figure>";
    }
    if (!c.edit) return "";
    return '<figure class="ph ph-empty ' + (cls || "") + '" data-img="' + path + '" data-pic="' + path + '"><div class="ph-box"><b>사진 자리</b><span>' +
      esc(img.alt || "누르면 사진을 넣을 수 있어요") + "</span></div></figure>";
  }
  /* 사진이 실제로 있는지. 편집 화면도 같은 답을 써서 발표·미리보기와 배치가 같다 (2026-11-30: 빈 사진 자리가 칸을 차지해 모양이 달랐다) */
  function hasImg(c, img) { return !!picKind(img); }
  /* 편집 화면 전용: 빈 사진 자리를 알리는 작은 표시 (장면 배치에 끼지 않고 구석에 뜬다. 누르면 사진 고르기) */
  var PIC_TYPES = { cover: 1, content: 1, timeline: 1, cards: 1, compare: 1, flow: 1, vocab: 1 };
  function picChip(c, s) {
    if (!c.edit || !PIC_TYPES[s.type]) return "";
    var im = s.image && typeof s.image === "object" ? s.image : null;
    if (picKind(im)) return "";
    /* 카드·흐름 같은 장면은 사진 칸을 둔 장면(s.image가 있음)에만 표시한다 */
    if (!im && s.type !== "cover" && s.type !== "content") return "";
    var tip = im && im.alt ? "사진 자리: " + im.alt : "사진을 넣을 수 있어요";
    return '<button type="button" class="pic-chip" data-img="image" title="' + esc(tip) + '"><svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="2"/><circle cx="9" cy="10" r="1.6"/><path d="m4 18 5-5 4 4 3-3 4 4"/></svg>사진 넣기</button>';
  }
  /* 그림 자리를 넣은 장면(카드·비교·흐름·연표·낱말): s.image가 있을 때만 오른쪽에 그림 칸 (없는 덱은 모양이 그대로) */
  function withPic(c, s, body) {
    if (!s.image || typeof s.image !== "object") return body;
    /* 실제 사진(또는 움직이는 그림)이 있을 때만 칸을 나눈다. 편집 화면에서 빈 사진 자리 때문에 칸을 나누면
       목록 미리보기·발표 화면과 모양이 달라지고 글이 넘친다 (2026-11-30 사용자 신고). 빈 칸은 오른쪽 장면 설정 칸에서 넣는다 */
    if (!picKind(s.image)) return body;
    var img = figure(c, s.image, "image");
    return img ? '<div class="split pic-split"><div class="col">' + body + '</div><div class="col">' + img + "</div></div>" : body;
  }

  /* 글 양 한도로 나뉜 "(계속)" 장면은 s.start(앞 장면까지의 항목 수)부터 번호를 잇는다 (server/deck-budget.js, 2026-12-01) */
  function startOf(s) { var n = Math.floor(+(s && s.start) || 0); return n > 0 && n < 1000 ? n : 0; }
  function list(c, path, items, cls, numbered, start) {
    return arr(items).map(function (t, i) {
      return "<li " + c.f(cls) + ">" + (numbered ? "<i>" + ((start || 0) + i + 1) + "</i>" : "") + c.t("span", path + "." + i, t) + "</li>";
    }).join("");
  }

  /* ---------- 장면 종류별 ---------- */
  var R = {};

  R.cover = function (c, s) {
    var tags = arr(s.tags).map(function (t, i) { return c.t("li", "tags." + i, t); }).join("");
    if (!tags && c.edit) tags = c.t("li", "tags.0", "", "", "열쇠말");
    var bg = "";
    /* 표지 사진 자리: 편집기에서 옮기거나 크기를 바꾼 값(s.lay.cover, 장면 좌표)이 있으면 그 자리에 (2026-11-30) */
    var lc = s.lay && s.lay.cover, cpos = "";
    if (lc && +lc.w > 40 && +lc.h > 40) cpos = "left:" + Math.round(+lc.x || 0) + "px;top:" + Math.round(+lc.y || 0) + "px;width:" + Math.round(+lc.w) + "px;height:" + Math.round(+lc.h) + "px;right:auto;bottom:auto;";
    bg = bgPic(s.image, "cover-img", cpos);
    c.bg = bg;
    return '<div class="cover-in">' +
      c.t("div", "kicker", s.kicker, "kicker", "학교급 · 과목 · 단원") +
      c.t("div", "big", s.big, "big", "큰 글자 (연도·핵심어)") +
      c.t("h1", "title", s.title, "title", "수업 제목") +
      c.t("p", "subtitle", s.subtitle, "subtitle", "부제 · 교과서 쪽") +
      "</div>" + (tags ? '<ul class="tags">' + tags + "</ul>" : "") +
      /* 설명 알약은 그림이 있을 때만 그린다 (그림 없이 설명만 남은 예전 자료도 안전하게) */
      (capOf(s.image) ? '<div class="credit" data-cap="image">' + esc(capOf(s.image)) + "</div>" : "");
  };

  R.goals = function (c, s, deck) {
    var st = s.standard || {};
    var std = st.code || st.text || c.edit ? "<div " + c.f("std") + ">" + c.t("b", "standard.code", st.code, "", "[성취기준 코드]") + c.t("span", "standard.text", st.text, "", "성취기준 문장") + "</div>" : "";
    var flow = arr(s.flow).length ? "<ol " + c.f("mini-flow") + ">" + arr(s.flow).map(function (f, i) {
      return "<li>" + c.t("b", "flow." + i + ".h", f.h) + c.t("span", "flow." + i + ".t", f.t) + "</li>";
    }).join("") + "</ol>" : "";
    return eyebrow(c, s, deck) + title(c, s) + std + '<ul class="pts goals">' + list(c, "items", s.items) + "</ul>" + flow;
  };

  R.question = function (c, s, deck) {
    var n = arr(s.nums);
    var nums = n.map(function (x, i) {
      return "<div " + c.f("num") + ">" + c.t("b", "nums." + i + ".v", x.v, "", "날짜·숫자") + c.t("span", "nums." + i + ".t", x.t, "", "설명") + "</div>";
    }).join("");
    var lead = s.lead || c.edit ? "<div " + c.f() + ">" + c.t("p", "lead", s.lead, "lead", "덧붙이는 말") + "</div>" : "";
    return eyebrow(c, s, deck) + title(c, s) + (nums ? '<div class="nums n' + n.length + '">' + nums + "</div>" : "") + lead + question(c, s, "question");
  };

  R.section = function (c, s) {
    var bg = bgPic(s.image, "sec-img", "");
    c.bg = bg;
    return '<div class="sec-in">' + c.t("div", "label", s.label, "sec-label", "1장") + titleHTML(c, s) +
      "<div " + c.f() + ">" + c.t("p", "text", s.text, "sec-text", "이 장에서 볼 것") + "</div></div>";
  };

  R.content = function (c, s, deck) {
    var body = c.t("p", "lead", s.lead, "lead", "") + '<ul class="pts">' + list(c, "items", s.items) + "</ul>";
    var img = hasImg(c, s.image) ? figure(c, s.image, "image") : "";
    /* 발문은 그림 옆 좁은 칸이 아니라 내용 칸 아래에 장면 폭 전체로 놓는다 (디자인 규칙 6-2) */
    return eyebrow(c, s, deck) + title(c, s) +
      (img ? '<div class="split pic-split"><div class="col">' + body + '</div><div class="col">' + img + "</div></div>" : body) + question(c, s, "question") + key(c, s);
  };

  R.timeline = function (c, s, deck) {
    var rows = arr(s.rows).map(function (r, i) {
      return "<div " + c.f("row" + (r.hl ? " hl" : "")) + ">" + c.t("b", "rows." + i + ".date", r.date, "cnt", "날짜") + c.t("p", "rows." + i + ".text", r.text, "", "내용") + "</div>";
    }).join("");
    return eyebrow(c, s, deck) + title(c, s) + withPic(c, s, '<div class="tline n' + arr(s.rows).length + '">' + rows + "</div>") + question(c, s, "question") + key(c, s);
  };

  R.cards = function (c, s, deck) {
    var l = arr(s.cards);
    var cards = l.map(function (k, i) {
      var p = "cards." + i, back = "";
      if (c.edit) back = c.t("div", p + ".back", k.back, "card-back-edit", "뒷면 (누르면 뒤집힘, 비워도 됨)");
      else if (k.back) back = '<span class="bk">' + md(k.back) + "</span>";
      return "<div " + c.f("card" + (k.back && !c.edit ? " flip" : "")) + ' tabindex="0"><span class="fr">' +
        c.t("b", p + ".h", k.h, "", "카드 제목") + c.t("span", p + ".t", k.t, "", "설명") + "</span>" + back + "</div>";
    }).join("");
    return eyebrow(c, s, deck) + title(c, s) + withPic(c, s, c.t("p", "lead", s.lead, "lead", "") + '<div class="cards n' + l.length + '">' + cards + "</div>") + key(c, s);
  };

  R.compare = function (c, s, deck) {
    function side(k) {
      var d = s[k] || {};
      return "<div " + c.f("side " + k) + ">" + c.t("h3", k + ".h", d.h, "", "제목") + '<ul class="pts">' +
        arr(d.items).map(function (t, i) { return "<li>" + c.t("span", k + ".items." + i, t) + "</li>"; }).join("") + "</ul></div>";
    }
    return eyebrow(c, s, deck) + title(c, s) + withPic(c, s, '<div class="compare">' + side("left") + '<div class="vs">' + esc(s.vs || "vs") + "</div>" + side("right") + "</div>") + key(c, s);
  };

  R.flow = function (c, s, deck) {
    var l = arr(s.steps);
    var steps = l.map(function (k, i) {
      return "<li " + c.f() + "><i>" + (startOf(s) + i + 1) + "</i>" + c.t("b", "steps." + i + ".h", k.h, "", "단계") + c.t("span", "steps." + i + ".t", k.t, "", "설명") + "</li>";
    }).join("");
    return eyebrow(c, s, deck) + title(c, s) + withPic(c, s, c.t("p", "lead", s.lead, "lead", "") + '<ol class="flow n' + l.length + '">' + steps + "</ol>") + key(c, s);
  };

  R.image = function (c, s, deck) {
    var spots = arr(s.spots).map(function (p, i) {
      return '<button type="button" ' + c.f("spot pop") + ' style="left:' + (+p.x || 50) + "%;top:" + (+p.y || 50) + '%" data-i="' + i + '" data-h="' + esc(p.h) + '" data-t="' + esc(p.t) + '">' + (i + 1) + "</button>";
    }).join("");
    var img = picKind(s.image) === "src" ? '<figure class="ph hot" data-pic="image"><div class="hot-in"><img src="' + esc(s.image.src) + '" alt="' + esc(s.image.alt || "") + '">' + spots + "</div>" +
      c.t("figcaption", "image.caption", s.image.caption, "", "사진 설명 · 출처") + "</figure>" : figure(c, s.image, "image");
    var boxes = arr(s.boxes).map(function (b, i) {
      return "<div " + c.f("box") + ">" + c.t("h3", "boxes." + i + ".h", b.h, "", "제목") + c.t("p", "boxes." + i + ".t", b.t, "", "설명") + "</div>";
    }).join("");
    return eyebrow(c, s, deck) + title(c, s) + '<div class="split img-split"><div class="col">' + img + '</div><div class="col side-boxes">' + boxes + "</div></div>" + question(c, s, "question");
  };

  R.embed = function (c, s, deck) {
    var src = embedUrl(s.url);
    var frame = src
      ? (c.edit ? '<div class="embed-box edit"><b>영상·웹 자리</b><span>' + esc(s.url) + "</span><small>발표 화면에서 재생됩니다</small></div>"
        : '<div class="embed-box"><iframe src="' + esc(src) + '" title="' + esc(s.title || "영상") + '" loading="lazy" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen referrerpolicy="strict-origin-when-cross-origin"></iframe></div>')
      : (c.edit ? '<div class="embed-box edit"><b>영상·웹 주소를 넣으세요</b><span>오른쪽 칸에 유튜브나 웹 페이지 주소를 붙여 넣습니다</span></div>' : "");
    var link = s.url && !c.edit ? '<a class="embed-link" href="' + esc(s.url) + '" target="_blank" rel="noopener">새 창에서 열기 ↗</a>' : "";
    return eyebrow(c, s, deck) + title(c, s) + '<div class="embed-wrap">' + frame + '<div class="embed-side">' +
      c.t("p", "lead", s.lead, "lead", "보기 전에 던질 질문이나 볼 구간") + question(c, s, "question") + link + "</div></div>";
  };

  /* 표: 개념 정리, 일정·담당·예산 */
  R.table = function (c, s, deck) {
    var cols = arr(s.cols), rows = arr(s.rows);
    /* 학생이 채울 칸: 빈 칸은 점선 밑줄 + 첫 빈 칸에 작은 안내 글(자유 편성의 비교표와 같은 표시 — free-parts.js blankCell) */
    var FP = g.DeckFreeParts, fill = { hint: false };
    var head = "<thead><tr>" + cols.map(function (h, j) { return "<th>" + c.t("span", "cols." + j, h, "", "열 이름") + "</th>"; }).join("") + "</tr></thead>";
    var body = rows.map(function (r, i) {
      return "<tr " + c.f(+s.hl === i + 1 ? "hl" : "") + ">" + cols.map(function (_, j) {
        var hint = FP && FP.blankCell ? FP.blankCell(c, arr(r)[j], fill) : null, blank = hint != null ? ' class="cell-blank"' : "";
        return (j ? "<td" + blank + ">" : '<th scope="row"' + blank + ">") + c.t("span", "rows." + i + "." + j, arr(r)[j], "", "") + (hint || "") + (j ? "</td>" : "</th>");
      }).join("") + "</tr>";
    }).join("");
    return eyebrow(c, s, deck) + title(c, s) + '<div class="tbl-wrap"><table class="tbl c' + cols.length + '">' + head + "<tbody>" + body + "</tbody></table></div>" + key(c, s);
  };

  /* 선택지 비교: 안 2~3개와 추천 */
  R.options = function (c, s, deck) {
    var l = arr(s.columns);
    var cols = l.map(function (o, i) {
      var p = "columns." + i;
      return "<div " + c.f("opt-col" + (o.rec ? " rec" : "")) + ">" + (o.rec ? '<span class="rec-chip">추천</span>' : "") +
        c.t("h3", p + ".h", o.h, "", "안 이름") + '<ul class="pts">' + arr(o.points).map(function (t, j) { return "<li>" + c.t("span", p + ".points." + j, t) + "</li>"; }).join("") + "</ul>" +
        (o.cost || c.edit ? '<div class="cost">' + c.t("span", p + ".cost", o.cost, "", "비용·기간") + "</div>" : "") + "</div>";
    }).join("");
    return eyebrow(c, s, deck) + title(c, s) + '<div class="options n' + l.length + '">' + cols + "</div>" + key(c, s);
  };

  /* 차트: 막대(bar), 선(line), 구성비(stack). 외부 도구 없이 그린다 */
  /* 지도: 왼쪽에 지도, 오른쪽에 설명 목록. 지도 속 점·경로·지역과 목록 줄이 같은 클릭에 함께 나타난다.
     목록은 지도 요소에 적은 설명(text)에서 만든다(따로 적지 않으므로 지도와 어긋날 수 없다). 설명이 하나도 없으면 지도가 칸을 다 쓴다 */
  R.map = function (c, s, deck) {
    var spec = mapOK(s.map) ? s.map : {}, base = c.n - c.skip, steps = c.reveal ? "steps" : "static";
    var mb = mapBox(spec, steps, base, 820, 520), res = mb.res, rows = res ? res.list : [];
    var side = rows.map(function (l) {
      var on = c.reveal && l.step > 0;
      return '<li class="map-li' + (on ? " f" : "") + '"' + (on ? ' data-s="' + (base + l.step) + '"' : "") + '><i class="map-dot' + (l.num ? " map-num" : "") + '" style="background:' + l.color + '">' + (l.num || "") + "</i>" +
        c.t("span", "map." + l.path + ".text", l.text) + "</li>";
    }).join("");
    if (res && c.reveal) c.n += res.steps;
    var cap = c.t("figcaption", "map.caption", spec.caption, "map-cap", "지도 설명 · 출처");
    return eyebrow(c, s, deck) + title(c, s) + '<div class="map-wrap' + (side ? "" : " map-solo") + '"><figure class="map-col">' + mb.html + cap + "</figure>" +
      (side ? '<ul class="map-list">' + side + "</ul>" : "") + "</div>" + question(c, s, "question") + key(c, s);
  };

  R.chart = function (c, s, deck) {
    var data = arr(s.data).filter(function (d) { return d && d.label != null; });
    var vals = data.map(function (d) { return +d.value || 0; });
    var tg = data.map(function (d) { return +d.target || 0; });
    var low = Math.min.apply(null, vals.concat(tg).concat([0]));   /* 음수가 있으면 0을 가운데 두고 한 축으로 그린다 */
    var max = Math.max.apply(null, vals.concat(tg).concat([low < 0 ? 0 : 1]));
    var span = max - low;
    var pos = function (v) { return ((v - low) / span * 100).toFixed(1); };
    var unit = esc(s.unit || "");
    var type = s.chartType || "bar";
    var fmtN = function (v) { return (+v).toLocaleString("ko-KR"); };
    var inner = "";
    if (type === "stack") {
      var sum = vals.reduce(function (a, b) { return a + b; }, 0) || 1;
      inner = '<div class="stack-bar">' + data.map(function (d, i) {
        var pct = (vals[i] / sum * 100);
        return '<div class="sb-seg s' + (i % 6) + '" style="flex:' + vals[i] + " 1 0;--i:" + i + '">' + (pct >= 6 ? "<b>" + Math.round(pct) + "%</b>" : "") + "</div>";   /* 좁은 조각(6% 아래)은 이름표가 이웃과 겹치므로 범례의 값으로 읽는다 */
      }).join("") + '</div><ul class="legend">' + data.map(function (d, i) {
        return '<li><i class="s' + (i % 6) + '"></i>' + c.t("span", "data." + i + ".label", d.label) + " · " + fmtN(vals[i]) + unit + "</li>";
      }).join("") + "</ul>";
    } else if (type === "line") {
      var W = 900, H = 420, floor = H - (low < 0 ? 70 : 40), n = Math.max(1, data.length - 1);
      var pts = vals.map(function (v, i) { return [40 + i * (W - 80) / n, floor - (v - low) / span * (floor - 50)]; });
      inner = '<svg class="line-chart" viewBox="0 0 ' + W + " " + H + '" role="img" aria-label="' + esc(s.title || "") + '">' +
        '<line x1="40" y1="' + (floor + low / span * (floor - 50)) + '" x2="' + (W - 40) + '" y2="' + (floor + low / span * (floor - 50)) + '" class="axis"/>' +
        '<polyline points="' + pts.map(function (p) { return p.join(","); }).join(" ") + '" class="ln" pathLength="1"/>' +
        pts.map(function (p, i) { return '<circle cx="' + p[0] + '" cy="' + p[1] + '" r="9" class="dot" style="--i:' + i + ';--n:' + data.length + '"/><text x="' + p[0] + '" y="' + (p[1] - 22) + '" class="val" style="--i:' + i + ';--n:' + data.length + '">' + fmtN(vals[i]) + "</text>" +
          '<text x="' + p[0] + '" y="' + (H - 8) + '" class="lab">' + esc(data[i].label) + "</text>"; }).join("") + "</svg>";
    } else {
      inner = '<div class="bars">' + data.map(function (d, i) {
        return '<div ' + c.f("bar-row" + (d.hl ? " hl" : "")) + '><span class="bl">' + c.t("span", "data." + i + ".label", d.label) + '</span><span class="bt"><i style="--w:' + (Math.abs(vals[i]) / span * 100).toFixed(1) + "%" + (low < 0 ? ";margin-left:" + pos(Math.min(vals[i], 0)) + "%" : "") + '"></i>' +
          (tg[i] ? '<em class="tgt" style="left:' + pos(tg[i]) + '%" title="목표"></em>' : "") + '</span><b class="bv">' + fmtN(vals[i]) + unit + "</b></div>";
      }).join("") + "</div>";
    }
    return eyebrow(c, s, deck) + title(c, s) + '<div class="chart-wrap"><div class="chart t-' + esc(type) + '">' + inner + "</div>" +
      (s.key || c.edit ? '<div class="chart-note">' + c.t("p", "key", s.key, "", "이 숫자가 말하는 것 한 줄") + "</div>" : "") + "</div>";
  };

  /* 자료 읽기: 사료·지문·기사 원문 일부 + 밑줄 풀이 + 질문 */
  R.source = function (c, s, deck) {
    var src = s.source || {};
    var text = md(src.text);
    var marks = arr(s.marks);
    if (!c.edit) {
      marks.forEach(function (m, i) {
        var ph = esc(m && m.phrase);
        if (ph && text.indexOf(ph) >= 0) text = text.replace(ph, '<mark class="mk f" data-s="' + 0 + '" data-m="' + (i + 1) + '">' + ph + "<sup>" + (i + 1) + "</sup></mark>");
      });
    }
    var doc = c.edit ? c.t("div", "source.text", src.text, "doc-text", "원문 (220자 이내, 자료 그대로)") : '<div class="doc-text">' + text + "</div>";
    var notes = marks.map(function (m, i) { return "<li " + c.f() + "><b>" + (i + 1) + "</b>" + c.t("span", "marks." + i + ".note", m.note, "", "풀이") + "</li>"; }).join("");
    var qs = arr(s.questions).map(function (q, i) {
      var a = q.a && !c.student ? ' data-a="' + esc(q.a) + '"' : "";
      return "<div " + c.f("qwrap") + a + ">" + c.t("p", "questions." + i + ".q", q.q, "q", "질문") + "</div>" + (c.edit ? c.t("p", "questions." + i + ".a", q.a, "q-ans", "예상 답") : "");
    }).join("");
    var html = eyebrow(c, s, deck) + title(c, s) + '<div class="reading"><div class="doc-card"><span class="doc-kind">' + esc(src.kind || "자료") + "</span>" + doc +
      '<div class="doc-from">' + c.t("span", "source.from", src.from, "", "출처") + "</div></div>" +
      /* 풀이는 원문 옆 칸, 질문은 그 아래(.doc-qs). 넘치면 질문을 원문 아래 전폭 두 칸으로 옮긴다(layout.js v-src2) */
      '<div class="doc-side">' + (notes ? '<ol class="mk-notes">' + notes + "</ol>" : "") + "</div>" + (qs ? '<div class="doc-qs n' + Math.min(2, arr(s.questions).length) + '">' + qs + "</div>" : "") + "</div>" + key(c, s);
    /* 밑줄은 풀이와 같은 단계에 나타나게 번호를 맞춘다 */
    return html.replace(/data-s="0" data-m="(\d+)"/g, function (m0, k) {
      var li = new RegExp('<li class="f[^"]*" data-s="(\\d+)"[^>]*><b>' + k + "</b>").exec(html);
      return 'data-s="' + (li ? li[1] : 1) + '" data-m="' + k + '"';
    });
  };

  /* ---------- 영어 문장 분석 (2026-12-07: claude-tutor 문장 카드를 수업 슬라이드로) ----------
     한 장면에 문장 하나. s.chunks [[끊어 읽는 말, "S"|"V"|"O"|"C"|"M"|null]](이어 붙이면 원문), s.lit 덩어리마다 직독직해를 " / "로,
     s.ko 자연스러운 해석, s.grammar ["말: 설명"](말은 본문 글자 그대로).
     누를 때마다 쌓인다: 0 문장만 → 1 성분(뼈대 S·V·O·C만 밑줄과 이름, 꾸밈 M은 표시 없음 — 사용자 "지저분하다")·끊어 읽기 빗금
     → 2 덩어리 아래 뜻(직독직해) → 3 자연스러운 해석 → 4 문법(문장 속 그 말에 번호와 바탕색) */
  var SEN_ROLE = { S: "주어", V: "동사", O: "목적어", C: "보어" };
  function senRole(r) { r = String(r == null ? "" : r).trim().toUpperCase(); return SEN_ROLE[r] ? r : ""; }
  function senChunks(s) {
    return arr(s.chunks).map(function (ch) {
      if (Array.isArray(ch)) return [String(ch[0] == null ? "" : ch[0]), ch[1]];
      return ch && typeof ch === "object" ? [String(ch.t || ch.text || ""), ch.r || ch.role] : [String(ch == null ? "" : ch), null];
    }).filter(function (ch) { return ch[0].trim(); });
  }
  /* 직독직해: 덩어리 수와 같을 때만 쓴다("|"는 긴 덩어리를 나눌 자리 표시라 화면에서는 띄어 쓴다) */
  function senLit(s, n) {
    var raw = Array.isArray(s.lit) ? s.lit.map(String) : null;
    if (!raw) {
      var t = String(s.lit == null ? "" : s.lit);
      raw = t.split(/\s+\/\s+/);
      if (raw.length !== n) raw = t.split(/\s*\/\s*/);
    }
    raw = raw.map(function (x) { return x.replace(/\|/g, " ").trim(); });
    return raw.length === n && raw.some(Boolean) ? raw : [];
  }
  function senWords(t) { return String(t == null ? "" : t).split(/\s+/).filter(Boolean); }
  function senBare(w) { return w.toLowerCase().replace(/[’‘]/g, "'").replace(/^[^a-z0-9']+|[^a-z0-9']+$/g, ""); }
  /* 문법 줄이 가리키는 낱말 자리: "말: 설명"의 말(물결·말줄임 앞까지)을 문장에서 찾고, 못 찾으면 설명 앞쪽 영어 낱말 1~3개로 찾는다
     (claude-tutor parts.grammar_marks 와 같은 생각). 돌려주는 값: words["덩어리.낱말"] = true, first[덩어리] = [문법 줄 번호…] */
  function senMarks(chunks, grammar) {
    var spots = [], out = { words: {}, first: {} };
    chunks.forEach(function (ch, c) { senWords(ch[0]).forEach(function (w, k) { spots.push({ c: c, k: k, b: senBare(w) }); }); });
    function find(want) {
      if (!want.length) return -1;
      for (var i = 0; i + want.length <= spots.length; i++) {
        var ok = true;
        for (var j = 0; j < want.length && ok; j++) ok = spots[i + j].b === want[j];
        if (ok) return i;
      }
      return -1;
    }
    grammar.forEach(function (g, gi) {
      var head = String(g).split(/:\s|：/)[0].split(/[~…(]|\.\.\./)[0];
      var want = senWords(head).map(senBare).filter(Boolean), at = find(want);
      if (at < 0) {
        var run = /[A-Za-z][A-Za-z'\-]*(?:\s+[A-Za-z'\-]+){0,2}/.exec(String(g));
        var ws = run ? senWords(run[0]).map(senBare) : [];
        var tries = ws.length > 1 ? [ws, ws.slice(0, 2)].concat(ws.map(function (w) { return [w]; })) : [ws];
        for (var t = 0; t < tries.length && at < 0; t++) { at = find(tries[t]); if (at >= 0) want = tries[t]; }
      }
      if (at < 0) return;
      for (var i = at; i < at + want.length; i++) out.words[spots[i].c + "." + spots[i].k] = true;
      (out.first[spots[at].c] = out.first[spots[at].c] || []).push(gi);
    });
    return out;
  }
  /* 한 클릭 단계의 속성: 첫 요소에는 c.f 가 준 그대로(data-k·애니메이션 편성), 같은 단계의 나머지 요소는 같은 class·같은 data-s */
  function senStage(c, on) {
    if (!on) return null;
    var a = c.f(""), cls = (/class="([^"]*)"/.exec(a) || ["", ""])[1], st = /data-s="(\d+)"/.exec(a), used = false;
    return function (extra) {
      var all = (cls + " " + extra).trim();
      if (!used) { used = true; return a.replace('class="' + cls + '"', 'class="' + all + '"'); }
      return 'class="' + all + '"' + (st ? ' data-s="' + st[1] + '"' : "");
    };
  }
  /* 문법 줄 보이기: 말은 굵게 (자료 글은 그대로, 발표·내보내기에서만) */
  function senNote(g) {
    var m = /^([^:：]{1,40})[:：]\s*([\s\S]*)$/.exec(String(g));
    return m && /[A-Za-z]/.test(m[1]) ? "**" + m[1].trim() + "**: " + m[2] : String(g);
  }
  R.sentence = function (c, s, deck) {
    var chunks = senChunks(s);
    var grammar = arr(s.grammar).map(function (x) { return String(x == null ? "" : x); }).filter(function (x) { return x.trim() || c.edit; });
    var lit = c.student ? [] : senLit(s, chunks.length);
    var ko = c.student ? "" : String(s.ko == null ? "" : s.ko);
    var hasRole = chunks.length > 1 || chunks.some(function (ch) { return senRole(ch[1]); });
    /* 단계 차례대로 번호를 받는다(내용이 없는 단계는 클릭을 쓰지 않는다) */
    var A1 = senStage(c, hasRole), A2 = senStage(c, lit.length > 0), A3 = senStage(c, !!ko.trim() || (c.edit && !c.student)), A4 = senStage(c, grammar.length > 0);
    var mk = c.edit ? { words: {}, first: senMarks(chunks, grammar).first } : senMarks(chunks, grammar);
    var line = chunks.map(function (ch, i) {
      var role = senRole(ch[1]);
      /* 문법 말에 든 낱말은 이어진 것끼리 한 덩어리로 바탕색을 칠한다(낱말마다 끊기지 않게) */
      var ws = senWords(ch[0]), words = ws.map(function (w, k) {
        var on = mk.words[i + "." + k], before = k > 0 && mk.words[i + "." + (k - 1)], after = k < ws.length - 1 && mk.words[i + "." + (k + 1)];
        return (on && !before ? '<span class="sen-gw">' : "") + esc(w) + (on && !after ? "</span>" : "");
      }).join(" ");
      var text = c.edit ? c.t("span", "chunks." + i + ".0", ch[0], "sen-w") : '<span class="sen-w" data-p="chunks.' + i + '.0">' + words + "</span>";
      var nums = A4 ? arr(mk.first[i]).map(function (gi) { return "<i " + A4("sen-num") + ">" + (gi + 1) + "</i>"; }).join("") : "";
      var top = nums + (role && A1 ? "<b " + A1("sen-role") + ">" + SEN_ROLE[role] + "</b>" : "");
      var slash = A1 && i < chunks.length - 1 ? "<span " + A1("sen-sl") + ' aria-hidden="true">/</span>' : "";
      var gl = A2 ? "<span " + A2("sen-gl") + ">" + esc(lit[i]) + "</span>" : "";
      /* --cw: 덩어리 영어 글자 수. 아래 뜻 줄이 덩어리 글 폭만큼은 꺾이지 않고 쓰게 한다(deck-types.css .sen-gl) */
      return '<span class="sen-c' + (role ? " core r-" + role.toLowerCase() : "") + '" style="--cw:' + ch[0].length + '"><span class="sen-top">' + top + '</span><span class="sen-tx">' + text + slash + "</span>" + gl + "</span>";
    }).join("");
    if (!line && c.edit) line = '<p class="hint-edit">오른쪽 칸의 "끊어 읽기와 성분"에 덩어리를 한 줄에 하나씩 적으세요.</p>';
    var koBox = A3 ? "<div " + A3("sen-ko") + '><b class="sen-h">해석</b>' + c.t("p", "ko", ko, "", "자연스러운 해석") + "</div>" : "";
    var gram = A4 ? "<div " + A4("sen-gram") + '><b class="sen-h">문법</b><ol class="sen-notes">' + grammar.map(function (g, i) {
      return "<li><i>" + (i + 1) + "</i>" + c.t("span", "grammar." + i, c.edit ? g : senNote(g), "", "말: 설명") + "</li>";
    }).join("") + "</ol></div>" : "";
    var foot = koBox || gram ? '<div class="sen-foot n' + ((koBox ? 1 : 0) + (gram ? 1 : 0)) + '">' + koBox + gram + "</div>" : "";
    return eyebrow(c, s, deck) + title(c, s) + '<div class="sentence"><div class="sen-line" lang="en">' + line + "</div>" + foot + "</div>" + key(c, s);
  };

  /* 핵심어: 낱말 3~5개, 뜻은 눌러서 열기 */
  R.vocab = function (c, s, deck) {
    var l = arr(s.words);
    var words = l.map(function (w, i) {
      var p = "words." + i;
      return '<div class="voc" tabindex="0">' + c.t("b", p + ".w", w.w, "", "낱말") +
        '<div class="voc-mean">' + c.t("span", p + ".mean", w.mean, "", "뜻") + (w.ex || c.edit ? c.t("small", p + ".ex", w.ex, "", "예문 (선택)") : "") + "</div></div>";
    }).join("");
    return eyebrow(c, s, deck) + title(c, s) + withPic(c, s, '<div class="vocab n' + l.length + '">' + words + "</div>");
  };

  R.numbers = function (c, s, deck) {
    var l = arr(s.nums);
    var nums = l.map(function (n, i) {
      return "<div " + c.f("num") + ">" + c.t("b", "nums." + i + ".v", n.v, "cnt", "숫자") + c.t("span", "nums." + i + ".t", n.t, "", "무엇의 숫자인지") + "</div>";
    }).join("");
    return eyebrow(c, s, deck) + title(c, s) + '<div class="nums n' + l.length + '">' + nums + "</div>" + c.t("p", "lead", s.lead, "lead", "") + key(c, s);
  };

  R.quiz = function (c, s, deck) {
    var ans = c.student ? -1 : +s.answer;
    var opts = arr(s.options).map(function (o, i) {
      return '<button type="button" class="opt' + (c.edit && i === ans ? " ans" : "") + '" data-i="' + i + '"><i>' + "①②③④⑤"[i] + "</i>" + c.t("span", "options." + i, o) + "</button>";
    }).join("");
    var exp = c.edit ? c.t("div", "explain", s.explain, "exp edit", "해설 한 줄 (정답을 열면 보기 아래에 나타남 · 긴 풀이는 메모에)") : "";
    /* 화면 해설은 한 줄(2026-12-01 사용자: 해설이 보기를 덮으며 길게 뜨지 않게). 예전 덱의 긴 해설은 첫 문장만 싣고 전체는 '자세히'로 연다 */
    var CP = g.DeckCompose, RL = g.DeckRules && g.DeckRules.OTHER_LIMITS;
    var ex = CP ? CP.explainLine(s.explain, s.options, ans, RL && RL.explainChars) : { line: String(s.explain || ""), more: false };
    /* 보기 배치(2×2 · 한 줄씩)는 DeckLayout.pick 이 보기 수와 글 길이로 고른다 (디자인 규칙 6-4) */
    /* <보기> 상자 (2026-12-01 교육과정 전문가 평가: 고등·시험용 문항에 보기가 없었다). ㄱ·ㄴ·ㄷ 문장 2~4개 */
    var bogi = arr(s.bogi).filter(function (b) { return b || c.edit; });
    var bogiHtml = bogi.length ? '<div class="bogi"><span class="bogi-h">보기</span><ol>' + bogi.map(function (b, i) {
      /* 글에 'ㄱ.'이 이미 붙어 있으면 발표·내보내기에서 'ㄱ. ㄱ.'로 겹쳐 보이지 않게 뗀다(자료는 그대로) */
      var mk = "ㄱㄴㄷㄹ"[i];
      if (!c.edit) b = String(b || "").replace(new RegExp("^[ \t]*" + mk + "[ \t]*[.)][ \t]*"), "");
      return "<li><i>" + mk + ".</i>" + c.t("span", "bogi." + i, b, "", "보기 문장") + "</li>";
    }).join("") + "</ol></div>" : "";
    return eyebrow(c, s, deck) + title(c, s) + c.t("p", "q", s.q, "qtitle", "문제") + bogiHtml +
      '<div class="quiz n' + arr(s.options).length + '" data-answer="' + ans + '" data-exp="' + (c.student ? "" : esc(ex.line)) + '"' +
      (!c.student && ex.more ? ' data-exp-full="' + esc(s.explain || "") + '"' : "") + ">" + opts + exp + "</div>";
  };

  R.order = function (c, s, deck) {
    var items = arr(s.items).map(function (o, i) {
      return '<button type="button" class="ord" data-k="' + i + '">' + c.t("span", "items." + i + ".t", o.t, "", "사건") + c.t("small", "items." + i + ".sub", o.sub, "", "때 · 덧말") + "</button>";
    }).join("");
    var tools = c.edit ? '<p class="hint-edit">위에서부터 맞는 순서로 적으세요. 발표 때는 섞여서 나옵니다.</p>' :
      '<div class="ord-tools"><span>맞는 차례대로 누르세요</span><button type="button" class="mini ord-reset">다시 섞기</button></div>';
    return eyebrow(c, s, deck) + title(c, s) + c.t("p", "lead", s.lead, "lead", "") + '<div class="order' + (c.edit ? " edit" : "") + '">' + items + "</div>" + tools;
  };

  R.think = function (c, s, deck) {
    return eyebrow(c, s, deck) + title(c, s) + c.t("p", "lead", s.lead, "lead", "") + '<ul class="think n' + arr(s.items).length + '">' + list(c, "items", s.items, "", true, startOf(s)) + "</ul>";
  };

  /* ---------- 활동 조각: 단계 카드 · 안내 판 ----------
     활동 장면(R.activity)이 쓰고, 다른 장면·자유 편성도 DeckRender.parts 로 불러 쓸 수 있다(겉모양은 deck-types.css 의 ol.act-steps · .act-meta).
     원칙: 값은 꺾이지 않는 꼬리표(칩)로 나눠 한 줄씩, 시간은 큰 숫자 + 나눔 꼬리표. 자료(덱)는 그대로 두고 그릴 때만 나눈다.
     편집 화면에서는 칸마다 고칠 수 있는 글 한 덩이로 둔다(꼬리표로 나누지 않는다). */
  var ACT = {
    rows: ["time", "group", "materials", "output"],      /* 안내 판 순서는 고정 (디자인 규칙 6-3) */
    label: { time: "시간", group: "모둠 · 역할", materials: "준비물", output: "결과물" },
    chipChars: 14,      /* 꼬리표 하나의 글자 수 상한: 안내 판 폭(5열)에서 30px 한 줄에 들어가는 길이 */
    chipMax: 10,        /* 꼬리표 수 상한: 넘으면 나누지 않고 글로 둔다 */
    chipMany: 5,        /* 꼬리표가 이 수 이상이면 한 단계 작게(24, 꼬리표 크기) 놓는다 */
    timeBigChars: 6,    /* 나눌 수 없는 시간 글도 이 길이까지는 큰 숫자로 */
    halfChars: 8,       /* 모둠 글이 이 길이까지면 시간과 한 줄에 나란히 놓을 수 있다 */
    labelChars: 8,      /* 단계 글 머리말("함께: …")로 보는 길이 */
    bigSteps: 3, bigChars: 14   /* 단계가 적고 짧으면 한 단계 크게(44) */
  };
  /* 나열 기호: 쉼표, 그리고 양옆을 띄운 가운뎃점("공책 · 필기구" — 자유 편성의 띠가 쓰는 꼴). 붙여 쓴 가운뎃점("질문·방법")은 한 낱말로 본다 */
  var ACT_ARROWS = ["→", "->", "⇒", "➜"], ACT_COMMAS = [",", "，", "、", " · "];
  /* 서식 표기(굵게·형광펜·링크·글자 조각·줄바꿈)가 든 값은 나누지 않는다 */
  var ACT_RICH = /\{\{|\*\*|==|\]\(|\n/;
  /* 괄호 밖의 구분 기호에서만 나눈다: "계획표(질문, 방법)"의 쉼표나 "1,000원"의 쉼표에서는 나누지 않는다 */
  function splitTop(text, seps) {
    var out = [], cur = "", depth = 0, i = 0;
    while (i < text.length) {
      var ch = text.charAt(i);
      if ("([（〔".indexOf(ch) >= 0) depth += 1;
      else if (")]）〕".indexOf(ch) >= 0) depth = Math.max(0, depth - 1);
      var hit = null;
      if (depth === 0) {
        for (var k = 0; k < seps.length && !hit; k++) if (text.substr(i, seps[k].length) === seps[k]) hit = seps[k];
        if (hit === "," && /\d/.test(text.charAt(i - 1)) && /\d/.test(text.charAt(i + 1))) hit = null;
      }
      if (hit) { out.push(cur); cur = ""; i += hit.length; } else { cur += ch; i += 1; }
    }
    out.push(cur);
    return out.map(function (p) { return p.trim(); }).filter(Boolean);
  }
  /* 값 → 꼬리표 묶음. 차례(→)면 화살표로 잇고, 나열(쉼표)이면 나란히. 나눌 수 없으면 null */
  function actChips(value) {
    if (ACT_RICH.test(String(value == null ? "" : value))) return null;
    var text = plain(value).trim();
    var parts = splitTop(text, ACT_ARROWS), kind = "seq";
    if (parts.length < 2) { parts = splitTop(text, ACT_COMMAS); kind = "set"; }
    if (parts.length < 2 || parts.length > ACT.chipMax) return null;
    if (parts.some(function (p) { return p.length > ACT.chipChars; })) return null;
    return '<span class="am-chips am-' + kind + (parts.length >= ACT.chipMany ? " am-many" : "") + '">' + parts.map(function (p, i) {
      /* 차례 화살표는 뒤 꼬리표와 한 덩이로 묶는다: 줄이 바뀌어도 화살표가 줄 끝에 홀로 남지 않는다 */
      var chip = '<span class="am-chip">' + md(p) + "</span>";
      return kind === "seq" && i ? '<span class="am-pair"><span class="am-sep" aria-hidden="true">→</span>' + chip + "</span>" : chip;
    }).join("") + "</span>";
  }
  /* 고칠 수 있는 글 칸의 겉(data-p·움직임 표시)은 그대로 두고 속만 바꿔 넣는다 */
  var ACT_SLOT = "\u0001";
  function tWith(c, tag, path, value, cls, inner) {
    var shell = c.t(tag, path, ACT_SLOT, cls);
    return shell && value != null && value !== "" ? shell.split(ACT_SLOT).join(inner) : "";
  }
  /* 시간: "11분 (혼자 3분 → 모둠 8분)" → 큰 숫자 "11분" + 나눔 꼬리표. 숫자로 읽히지 않는 긴 글은 다른 줄과 같은 글로 */
  var ACT_TIME = /^((?:약\s*)?\d+(?:\s*[~∼–-]\s*\d+)?\s*(?:분|시간|차시|초))\s*(?:[(（]\s*(.+?)\s*[)）]|[,:·]\s*(.+))?$/;
  function actTimeParts(value) {
    var text = plain(value).trim();
    var m = ACT_RICH.test(String(value == null ? "" : value)) ? null : ACT_TIME.exec(text);
    return { text: text, big: m ? m[1] : (text.length <= ACT.timeBigChars ? text : ""), detail: m ? (m[2] || m[3] || "") : "" };
  }
  function actTime(c, path, value) {
    var p = actTimeParts(value);
    if (c.edit) return c.t("span", path, value, p.text.length <= ACT.timeBigChars ? "am-num" : "am-v", ACT.label.time + " (예: 10분)");
    if (!p.big) return c.t("span", path, value, "am-v");
    var rest = p.detail ? (actChips(p.detail) || '<span class="am-note">' + md(p.detail) + "</span>") : "";
    return tWith(c, "span", path, value, "am-t", '<span class="am-num">' + md(p.big) + "</span>" + rest);
  }
  /* 안내 판의 한 줄: 이름표 아래 값(나열·차례는 꼬리표로). row = { key 줄 종류(class am-<key>), label 이름, value 값, path 값의 자료 경로,
     labelPath 이름도 고칠 수 있을 때 그 경로, ph 편집 화면의 안내 글 }. cls = 줄에 더할 class */
  function actRowHTML(c, row, cls) {
    var v = row.value, body;
    if (row.key === "time") body = actTime(c, row.path, v);
    else if (c.edit) body = c.t("span", row.path, v, "am-v", row.ph || row.label);
    else { var chips = actChips(v); body = chips ? tWith(c, "span", row.path, v, "am-v", chips) : c.t("span", row.path, v, "am-v"); }
    var head = row.labelPath ? c.t("b", row.labelPath, row.label, "", "이름") : "<b>" + esc(row.label) + "</b>";
    return '<div class="am-' + row.key + (cls || "") + '">' + head + body + "</div>";
  }
  /* 줄 목록으로 만드는 안내 판: 자유 편성의 띠(준비물 · 결과물)가 쓴다. rows = 위 row 의 목록, cls = 판에 더할 class("am-strip" 가로 줄 모양) */
  function actRowsHTML(c, rows, cls) {
    var list = arr(rows).filter(function (r) { return r && (c.edit || (r.value != null && r.value !== "")); });
    if (!list.length) return "";
    return '<div class="act-meta am-n' + list.length + (cls ? " " + cls : "") + '">' + list.map(function (r) { return actRowHTML(c, r, ""); }).join("") + "</div>";
  }
  /* 안내 판. src = 값이 든 객체(time · group · materials · output), base = 그 객체의 자료 경로 머리("" 또는 "blocks.2." 처럼 점으로 끝남) */
  function actPanelHTML(c, src, base) {
    src = src && typeof src === "object" ? src : {};
    base = base || "";
    var keys = ACT.rows.filter(function (k) { return c.edit || (src[k] != null && src[k] !== ""); });
    if (!keys.length) return "";
    /* 네 가지가 다 있고 시간(나눔 없음)과 모둠이 짧으면 둘을 한 줄에 나란히 놓는다: 줄 수가 줄어 안전 띠가 있는 장면에도 판이 들어간다 */
    var tp = actTimeParts(src.time);
    var pair = !c.edit && keys.length === ACT.rows.length && !!tp.big && !tp.detail && plain(src.group).trim().length <= ACT.halfChars;
    var last = keys[keys.length - 1];
    var rows = keys.map(function (k) {
      var half = pair && (k === "time" || k === "group");
      var end = k === last || (half && last === "group");
      return actRowHTML(c, { key: k, label: ACT.label[k], value: src[k], path: base + k }, (half ? " am-half" : "") + (end ? " am-end" : ""));
    });
    return '<div class="act-meta am-n' + rows.length + (rows.length === 1 && !c.edit ? " am-solo" : "") + '">' + rows.join("") + "</div>";
  }
  /* 단계 카드. path = 단계 목록의 자료 경로("steps"), start = 앞 장면에서 이어지는 번호.
     opt(선택, 자유 편성의 활동 단계가 쓴다): text(단계) 단계에서 글 꺼내기 · itemPath(i) 글의 자료 경로 · attr(i, class) 카드의 속성 글(공개 순서) ·
     extra(단계, i) 글 뒤에 붙일 꼬리표(있으면 카드에 class has-tag) · ph 편집 화면의 안내 글 · cls 묶음에 더할 class · big:false 면 '적고 짧으면 크게'를 쓰지 않는다 */
  function actStepsHTML(c, path, steps, start, opt) {
    opt = opt || {};
    var l = arr(steps), textOf = opt.text || function (t) { return t; };
    var labelRe = new RegExp("^([^:：*=\\n]{1," + ACT.labelChars + "}?)\\s*[:：]\\s+(?=\\S)");
    var labeled = false;
    var items = l.map(function (it, i) {
      var t = textOf(it), v = t;
      /* "함께: 3x−5=10 풀기"처럼 머리말이 붙은 단계는 머리말을 굵게(자료는 그대로) */
      if (!c.edit && typeof t === "string" && !ACT_RICH.test(t) && labelRe.test(t)) { v = t.replace(labelRe, "**$1:** "); labeled = true; }
      var extra = opt.extra ? opt.extra(it, i) || "" : "";
      var attrs = opt.attr ? opt.attr(i, extra ? "has-tag" : "") : c.f();
      return "<li " + attrs + "><i>" + ((start || 0) + i + 1) + "</i>" + c.t("span", opt.itemPath ? opt.itemPath(i) : path + "." + i, v, "", opt.ph) + extra + "</li>";
    }).join("");
    var longest = l.reduce(function (m, it) { return Math.max(m, plain(textOf(it)).trim().length); }, 0);
    var big = !c.edit && !labeled && opt.big !== false && l.length <= ACT.bigSteps && longest <= ACT.bigChars;
    return '<ol class="act-steps' + (opt.cls ? " " + opt.cls : "") + " n" + Math.min(l.length, 6) + (big ? " as-big" : "") + '">' + items + "</ol>";
  }

  R.activity = function (c, s, deck) {
    /* 안전 수칙 한 줄 (2026-12-01 교육과정 전문가 평가: 실험·실습 안전이 교사 메모에만 있어 학생이 화면에서 못 봤다) */
    /* 안전 수칙은 띠 자리에 (핵심 띠와 같은 자리) */
    if (s.safety || c.edit) c.band += '<div class="act-safe band"><b>안전</b>' + c.t("span", "safety", s.safety, "", "실험·실습이면 지킬 안전 수칙 (선택)") + "</div>";
    /* 왼쪽 단계 카드(7열) + 오른쪽 안내 판(5열). 두 칸의 위·아래 끝선은 내용 칸에 맞춰 같다. 안내 판에 적을 것이 없으면 단계가 전폭을 쓴다 */
    var panel = actPanelHTML(c, s, "");
    return eyebrow(c, s, deck) + title(c, s) + '<div class="act' + (panel ? "" : " act-solo") + '">' + actStepsHTML(c, "steps", s.steps, startOf(s)) + panel + "</div>";
  };

  /* ---------- 새 장면 (2026-12-01 템플릿 평가 → 시안 승인): 풀이 단계 · 실험 기록 · 결정 요청 ---------- */

  /* 식 표기: x^2 · x^{n+1} 은 위첨자, a_1 · a_{n} 은 아래첨자, {a}/{b} 는 세로 분수. 그 밖의 글은 그대로(고칠 수 있는 글) */
  function mathHTML(t) {
    var h = esc(t == null ? "" : t);
    h = h.replace(/\{([^{}]+)\}\/\{([^{}]+)\}/g, '<span class="frac"><span>$1</span><span>$2</span></span>');
    h = h.replace(/\^\{([^{}]+)\}/g, "<sup>$1</sup>").replace(/\^([0-9a-zA-Z+\-]+)/g, "<sup>$1</sup>");
    h = h.replace(/_\{([^{}]+)\}/g, "<sub>$1</sub>").replace(/_([0-9a-zA-Z]+)/g, "<sub>$1</sub>");
    return h;
  }
  /* 편집기에서는 고칠 수 있는 글 칸, 발표·내보내기에서는 식 표기를 살려 그린다 */
  function mathT(c, path, v, cls, ph) {
    return c.edit ? c.t("span", path, v, cls, ph) : '<span class="' + (cls || "") + '">' + mathHTML(v) + "</span>";
  }

  /* 풀이 단계: 왼쪽 문제, 오른쪽에 식을 한 줄씩(누를 때마다), 줄마다 까닭, 끝에 답 */
  R.solve = function (c, s, deck) {
    var steps = arr(s.steps).map(function (st, i) {
      st = st || {};
      return "<li " + c.f() + "><i>" + (startOf(s) + i + 1) + "</i>" + mathT(c, "steps." + i + ".m", st.m, "m", "식") + c.t("small", "steps." + i + ".why", st.why, "", "까닭 (예: 이항)") + "</li>";
    }).join("");
    var ans = s.answer || c.edit ? "<div " + c.f("sv-ans") + "><b>답</b>" + mathT(c, "answer", s.answer, "", "답") + "</div>" : "";
    var prob = '<div class="sv-prob"><span class="sv-h">문제</span>' + c.t("p", "problem", s.problem, "", "문제 글") +
      (s.expr || c.edit ? '<div class="sv-expr">' + mathT(c, "expr", s.expr, "", "식 (x^2, {a}/{b} 표기)") + "</div>" : "") + "</div>";
    return eyebrow(c, s, deck) + title(c, s) + '<div class="solve">' + prob + '<div class="sv-side"><ol class="sv-steps">' + steps + "</ol>" + ans + "</div></div>" + key(c, s);
  };

  /* 실험 기록: 예상 · 준비물 · 과정 · 결과표(학생이 채움) · 결론 틀 · 안전 */
  R.lab = function (c, s, deck) {
    var cols = arr(s.cols).length ? arr(s.cols) : (c.edit ? ["조건", "결과"] : []);
    var rows = arr(s.rows);
    var table = cols.length ? '<table class="lab-t"><thead><tr>' + cols.map(function (h, i) { return "<th>" + c.t("span", "cols." + i, h, "", "열 이름") + "</th>"; }).join("") + "</tr></thead><tbody>" +
      rows.map(function (r, i) { return "<tr>" + cols.map(function (_, j) { return "<td>" + c.t("span", "rows." + i + "." + j, arr(r)[j], "", "") + "</td>"; }).join("") + "</tr>"; }).join("") + "</tbody></table>" : "";
    function box(k, label, body) { return '<div class="lab-b lab-' + k + '"><h3>' + label + "</h3>" + body + "</div>"; }
    var blank = function (v) { return mathHTML(v).replace(/_{3,}/g, '<span class="blank"></span>'); };
    var predict = c.edit ? c.t("p", "predict", s.predict, "", "예상 (빈칸은 ___)") : "<p>" + blank(s.predict) + "</p>";
    var concl = s.conclusion || c.edit ? box("concl", "결론", c.edit ? c.t("p", "conclusion", s.conclusion, "", "결론 문장 틀 (빈칸은 ___)") : "<p>" + blank(s.conclusion) + "</p>") : "";
    /* 안전 수칙은 띠 자리에 (핵심 띠와 같은 자리). 예전에는 결론 아래 한 줄을 더 써서 바닥글을 덮었다 (2026-12-01 sci-10) */
    if (s.safety || c.edit) c.band += '<div class="act-safe band"><b>안전</b>' + c.t("span", "safety", s.safety, "", "안전 수칙 (선택)") + "</div>";
    return eyebrow(c, s, deck) + title(c, s) + '<div class="lab">' +
      box("pred", "예상", predict) + box("mat", "준비물", c.t("p", "materials", s.materials, "", "준비물")) +
      box("proc", "과정", '<ol class="lab-steps">' + list(c, "steps", s.steps, "", true) + "</ol>") +
      box("res", "결과" + (rows.length && !c.edit ? ' <small>(실험하며 채워요)</small>' : ""), table) + concl + "</div>";
  };

  /* 승인 띠 이름표 기본값: 보고·제안(또는 발표 종류를 모를 때)은 "승인 필요", 연수·설명회·특강·수업 나눔은 "안내" */
  var INFO_TALK_TYPES = ["연수", "설명회", "특강", "수업 나눔"];
  function askBadgeDefault(deck) {
    return deck && INFO_TALK_TYPES.indexOf(deck.talkType) >= 0 ? "안내" : "승인 필요";
  }
  /* 결정 요청 (보고·제안): 무엇을 · 누가 · 언제까지 + 승인 띠 */
  R.ask = function (c, s, deck) {
    var cells = [["what", "무엇을"], ["who", "누가"], ["when", "언제까지"]].map(function (p) {
      return "<div " + c.f("ask-c") + "><b>" + p[1] + "</b>" + c.t("p", p[0], s[p[0]], "", p[1]) + "</div>";
    }).join("");
    /* 승인 띠는 띠 자리에 */
    if (s.note || c.edit) c.band += "<div " + c.f("ask-ok band") + "><span>" + esc(s.badge || askBadgeDefault(deck)) + "</span>" + c.t("p", "note", s.note, "", "예산·조건 한 줄 (선택)") + "</div>";
    return eyebrow(c, s, deck) + title(c, s) + '<div class="ask">' + cells + "</div>";
  };

  /* 자유 편성(2026-12-01 사용자: "ai가 마음대로 텍스트 넣고 이미지를 넣고 … 자유도를 줘", 단 템플릿 컨셉은 유지):
     요소 목록 + 12열 격자 자리로 짠 장면. 그리기는 free.js(DeckFree)가 하고, 여기서는 틀(머리글·제목·띠)과 공통 부품을 넘겨준다 */
  var FREE_H = { eyebrow: eyebrow, title: title, key: key, simOK: simOK, simHTML: simHTML, mapOK: mapOK, mapBox: mapBox, md: md, esc: esc };
  R.free = function (c, s, deck) {
    if (g.DeckFree && g.DeckFree.render) return g.DeckFree.render(c, s, deck, FREE_H);
    return eyebrow(c, s, deck) + title(c, s) + '<p class="err">자유 편성 엔진(free.js)을 읽지 못했습니다.</p>' + key(c, s);
  };

  R.summary = function (c, s, deck) {
    return eyebrow(c, s, deck) + title(c, s) + '<ol class="sum">' + list(c, "points", s.points, "", true, startOf(s)) + "</ol>" + question(c, s, "question") + key(c, s);
  };

  /* 타이포그래피: 큰 글자가 낱말마다 움직이며 나타난다. 움직임은 발표 화면에서만(.pl-slide.cur), 편집·인쇄에서는 다 보인다.
     style: rise(떠오르기) · pop(튀어나오기) · type(타자 치듯) · stamp(쾅 찍기). ==형광펜== 낱말은 다 나온 뒤 칠해진다 */
  var KT_STYLES = ["rise", "pop", "type", "stamp"];
  var KT_GAP = { rise: 0.09, pop: 0.11, type: 0.07, stamp: 0.16 };
  /* md() 결과를 낱말 조각으로 나눈다: 서식 태그(<b>·<em>·<a>·<span>)는 통째로 한 조각, <br>은 줄바꿈 */
  /* 제목·문장을 움직일 낱말로 나눈다. 원문의 보통 빈칸(스페이스·줄바꿈)에서만 나누고,
     서식 묶음(==형광펜== 등)과 바로 붙은 조사("광합성은")는 한 낱말로 둔다. 줄바꿈 없는 빈칸(2024년 3월)도 나누지 않는다 */
  function ktWords(html) {
    var re = /(<([a-z]+)\b[^>]*>[\s\S]*?<\/\2>)|(<br\s*\/?>)|([ \t\r\n]+)|([^ \t\r\n<]+|<)/g, m, out = [], cur = "";
    function flush() { if (cur) { out.push({ h: cur }); cur = ""; } }
    while ((m = re.exec(html))) {
      if (m[3]) { flush(); out.push({ br: true }); }
      else if (m[4]) flush();
      else cur += m[1] || m[5];
    }
    flush();
    return out;
  }
  R.kinetic = function (c, s) {
    var st = KT_STYLES.indexOf(s.style) >= 0 ? s.style : "rise";
    var lines = arr(s.lines);
    if (!lines.length && c.edit) lines = [""];
    var gap = KT_GAP[st], t = 0.15, n = 0;
    var last = lines.length - 1;
    var body = lines.map(function (line, i) {
      if (c.edit) return c.t("p", "lines." + i, line, "kt-line", "문장 한 줄 (==형광펜==으로 핵심어)");
      var ws = ktWords(md(line)).map(function (w) {
        if (w.br) return "<br>";
        var d = t; t += gap; n += 1;
        return '<span class="kt-w" style="--d:' + d.toFixed(2) + 's">' + w.h + "</span>";
      }).join(" ");
      t += gap * 2;   /* 줄과 줄 사이 쉼 */
      /* 타자 치듯(type): 마지막 줄 끝에서 커서가 깜박인다 */
      var caret = st === "type" && i === last ? '<i class="kt-caret" style="--d:' + t.toFixed(2) + 's" aria-hidden="true"></i>' : "";
      return '<p class="kt-line" data-p="lines.' + i + '">' + ws + caret + "</p>";
    }).join("");
    return '<div class="kt kt-' + st + " n" + Math.min(lines.length, 4) + '" style="--end:' + t.toFixed(2) + 's">' +
      c.t("p", "kicker", s.kicker, "kt-kicker", "작은 머리 글 (선택)") + '<div class="kt-body">' + body + "</div>" +
      c.t("p", "sub", s.sub, "kt-sub", "아래 작은 글 (선택)") + "</div>";
  };

  R.finale = function (c, s) {
    return '<div class="fin-in">' + c.t("h2", "title", s.title, "title", "마무리 인사") +
      c.t("p", "message", s.message, "msg", "다음 시간 예고") + c.t("p", "sign", s.sign, "sign", "") + "</div>";
  };

  /* 장면 모양(look): 템플릿 안에서 고르는 디자인 선택. 그리기는 템플릿이 하고, 여기서는 class만 붙인다
     accent: "second"(보조 강조색) · pic: "left"(사진 왼쪽) · picSize: "big"(사진 크게) · align: "center"(가운데 정렬) */
  var LOOK = { accent: ["second"], pic: ["left", "right"], picSize: ["big"], align: ["center"] };
  function lookClass(s) {
    var l = s && s.look;
    if (!l || typeof l !== "object") return "";
    var out = "";
    Object.keys(LOOK).forEach(function (k) { if (LOOK[k].indexOf(l[k]) >= 0) out += " look-" + k.toLowerCase() + "-" + l[k]; });
    return out;
  }

  function slideHTML(deck, s, idx, opts) {
    opts = opts || {};
    var c = new Ctx(Object.assign({}, opts, { deck: deck }), s);
    var fn = R[s.type] || R.content;
    var inner;
    try { inner = fn(c, s, deck); } catch (e) { inner = '<p class="err">이 장면을 그리지 못했습니다: ' + esc(e.message) + "</p>"; }
    var total = arr(deck.slides).length;
    var chs = arr(deck.chapters);
    var foot = '<div class="foot"><span class="foot-t">' + esc(deck.short || deck.title || "") + '</span><span class="foot-n">' +
      String(idx + 1).padStart(2, "0") + '</span><i class="prog" style="width:' + (total ? ((idx + 1) / total * 100).toFixed(2) : 0) + '%"></i></div>';
    /* 머리글이 이미 장 이름이면 오른쪽 위 장 표시는 되풀이하지 않는다 */
    var showTab = chs.length > 1 && s.type !== "cover" && s.type !== "finale" && s.type !== "section" && !!s.eyebrow && s.eyebrow !== chs[s.ch];
    var chTag = showTab ? '<div class="ch-tab"><span>' + esc(chs[s.ch] || "") + "</span></div>" : "";
    var noImg = (s.type === "content" || s.type === "image") && !hasImg(c, s.image) ? " no-img" : "";
    /* 장 표지의 움직이는 그림은 글 밑에 까는 바탕이 아니다(sec-side): 그림 속 이름표가 제목과 포개져 둘 다 읽히지 않았다(실제 AI 재평가 N4).
       오른쪽 칸에 따로 그리고(deck.css), 글은 템플릿의 장 표지 색 그대로 왼쪽 칸에 둔다. 사진은 예전처럼 바탕(has-bg) */
    var bgKind = picKind(s.image), secSide = s.type === "section" && bgKind === "sim";
    var hasBg = secSide ? " sec-side" : (s.type === "cover" || s.type === "section") && (bgKind === "sim" || bgKind === "src") ? " has-bg" : "";
    var sid = /^[\w-]{1,40}$/.test(s.id || "") ? s.id : "i" + idx;
    var spd = s.anim && (s.anim.speed === "slow" || s.anim.speed === "fast") ? " fx-" + s.anim.speed : "";
    /* 틀이 있는 장면: [머리 자리(머리글 줄·제목)] [내용 칸] [띠 자리]. 표지형(cover·section·finale·kinetic)은 틀을 쓰지 않는다 */
    var framed = FRAMELESS.indexOf(s.type) < 0 && !!c.head;
    var fitIn = framed ? c.head + '<div class="zone">' + inner + "</div>" + c.band : c.head + inner + c.band;
    /* 배치: 내용(항목 수·글 길이·그림 유무)을 보고 고른다. 덱에 저장하지 않고 그릴 때마다 다시 고른다 */
    var lay = g.DeckLayout ? g.DeckLayout.pick(s, deck) : { v: "", alts: [], kind: deck && deck.kind === "talk" ? "talk" : "lesson" };
    /* lay.main: 이 장면의 주 표현(그림 "pic" · 글 "text") — 편성 판단(DeckCompose.mainOf)을 배치(layout.js 그림 칸 고르기)에 넘긴다 */
    var layCls = " k-" + lay.kind + (lay.v ? " " + lay.v : "") + (lay.main ? " main-" + lay.main : "") + (framed ? " framed" : "") + (framed && c.band ? " has-band" : "");
    var layAttr = ' data-v0="' + lay.v + '" data-variant="' + lay.v + '" data-alts="' + lay.alts.join(",") + '"';
    /* 시네마틱 층(단계 표시·도장·장면 효과)과 section 표시: engine/cine/cine-render.js */
    var cn = c.cine ? c.cine.section() : { cls: "", attr: "", html: "" };
    var objs = objsHTML(c, s);
    if (c.cine && c.cine.shiftHTML) { fitIn = c.cine.shiftHTML(fitIn); objs = c.cine.shiftHTML(objs); }
    return '<section class="slide t-' + esc(s.type) + noImg + hasBg + lookClass(s) + spd + layCls + (c.edit ? "" : motionClass(c)) + cn.cls + '" data-i="' + idx + '" data-sid="' + sid + '" data-ch="' + (+s.ch || 0) + '" data-steps="' + c.n + '"' + layAttr + cn.attr + ">" +
      layCss(s, sid) + (c.bg || "") + '<div class="deco"></div>' + chTag + '<div class="body"><div class="fit">' + fitIn + "</div></div>" + objs + cn.html + foot + picChip(c, s) + "</section>";
  }

  /* 장면 맞춤: 배치 고르기·넘침 처리는 layout.js(DeckLayout.settle)가 한다. 장면 전체를 줄이지 않는다.
     돌려주는 값은 본문을 줄인 비율(줄이지 않았으면 1). 문서에 붙은 장면에서만 잴 수 있다 */
  function fit(slideEl) {
    var z = g.DeckLayout && slideEl ? g.DeckLayout.settle(slideEl) : 1;
    /* 움직이는 그림의 정지 그림을 그림 칸의 실제 크기에 맞춰 다시 그린다(sims.js fitIn): 작은 칸에서도 그림 속 글자가 읽히는 크기를 지킨다 */
    try { if (slideEl && g.TeachwrightSims && g.TeachwrightSims.fitIn) g.TeachwrightSims.fitIn(slideEl); } catch (e) { /* 맞추지 못해도 처음 그린 그림이 남는다 */ }
    return z;
  }

  g.DeckRender = { TYPES: TYPES, FX: FX, slideHTML: slideHTML, md: md, esc: esc, fit: fit, embedUrl: embedUrl, plain: plain, laySel: laySel, picKind: picKind, mapOK: mapOK,
    /* 다른 장면·자유 편성이 불러 쓰는 조각: parts.actSteps(c, 경로, 단계 목록, 시작 번호, 선택) · parts.actPanel(c, 값 객체, 경로 머리) · parts.actRows(c, 줄 목록, class) */
    parts: { actSteps: actStepsHTML, actPanel: actPanelHTML, actRows: actRowsHTML } };
})(typeof window !== "undefined" ? window : globalThis);

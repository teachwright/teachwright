/* 시네마틱 연출 스크립트 (Teachpod public/engine/cine/ 의 10개 파일을 이 차례로 이어 붙였다: cine-model.js, cine-render.js, fx-text.js, fx-number.js, fx-space.js, fx-time.js, fx-photo.js, fx-mood.js, fx-class.js, cine-run.js).
   덱의 cine.on 이 true 일 때만 HTML 에 들어간다. 형식과 효과 표: docs/schema.md "시네마틱 연출". */

/* ===== cine-model.js ===== */
/* 시네마틱 값 모델 (화면 없이 도는 순수 계산: 엔진·서버·검사기가 함께 쓴다).
   설계: docs/schema.md "시네마틱 연출"

   덱:   d.cine = { on: true, mood: "soft" | "off" }
   장면: s.anim 에 더하는 칸 — until · focus · picMood · blurText · stamp · scene · quiet · dur
   장면 효과(scene) = { name, s(나오는 단계, 0 = 장면과 함께), …재료 }. 재료 규칙과 견본은 아래 SCENE 표가 원본이다.
   AI는 이름과 재료(글·숫자)만 고른다. 색·글꼴·자리는 템플릿과 엔진이 정한다.
   모든 함수는 받은 값을 바꾸지 않고 새 값을 돌려준다. */
(function (g) {
  "use strict";

  var STEP_MAX = 12;
  var ELEM_MAX = 60;
  var MOODS = ["", "mono", "dark", "sepia", "blur"];
  var LAYERS = ["panel", "over", "photo", "dock"];

  var GROUPS = [
    { id: "text", name: "글·타이포그래피" },
    { id: "number", name: "수·양" },
    { id: "space", name: "공간·관계" },
    { id: "time", name: "시간·흐름" },
    { id: "photo", name: "사진" },
    { id: "mood", name: "감정·분위기" },
    { id: "class", name: "수업 장치" }
  ];

  /* ---------- 재료 규칙 만들기 ---------- */
  function S(max, req) { return { t: "s", max: max, req: !!req }; }
  function N(min, max, req, def) { return { t: "n", min: min, max: max, req: !!req, def: def }; }
  function L(of, min, max, req) { return { t: "l", of: of, min: min, max: max, req: !!req }; }
  function O(fields) { return { t: "o", f: fields }; }
  function E(list, def) { return { t: "e", list: list, def: def }; }
  function P() { return { t: "p" }; }
  var BIG = 1e12;

  /* name: { g 묶음, label 이름, mean 뜻(언제 쓰나), layer 그리는 자리, need "pic"(사진이 있어야), f 재료, sample 견본 } */
  var SCENE = {
    /* ① 글·타이포그래피 */
    letters: { g: "text", label: "한 글자씩 흐릿하게", mean: "제목·핵심 문장을 또렷하게 새긴다", layer: "panel",
      f: { t: S(40, 1) }, sample: { t: "생각을 바꾼 한 문장" } },
    scramble: { g: "text", label: "글자 섞이다 바뀜", mean: "이름·용어·제도가 바뀌었다", layer: "panel",
      f: { from: S(12, 1), to: S(12, 1) }, sample: { from: "옛 이름", to: "새 이름" } },
    rewrite: { g: "text", label: "지우고 고쳐 쓰기", mean: "잘못 알던 것을 바로잡는다", layer: "panel",
      f: { wrong: S(16, 1), right: S(16, 1) }, sample: { wrong: "흔한 오해", right: "바른 개념" } },
    echo: { g: "text", label: "메아리", mean: "강요·되풀이되는 말", layer: "panel",
      f: { t: S(30, 1) }, sample: { t: "되풀이되는 구호" } },
    typewriter: { g: "text", label: "타자기", mean: "기록·문서·사료를 읽는다", layer: "panel",
      f: { t: S(80, 1), from: S(20) }, sample: { t: "그날의 기록은 이렇게 시작한다.", from: "〈일기〉" } },
    zoomword: { g: "text", label: "낱말 하나만 커짐", mean: "문장 속 핵심어를 짚는다", layer: "panel",
      f: { t: S(40, 1), word: S(8, 1) }, sample: { t: "변화의 중심에는 사람이 있었다", word: "사람" } },
    fillblank: { g: "text", label: "빈칸에 낱말 떨어짐", mean: "정답·개념을 채운다", layer: "panel",
      f: { t: S(40, 1), word: S(10, 1) }, sample: { t: "식물은 ___으로 양분을 만든다", word: "광합성" } },
    ticker: { g: "text", label: "흐르는 글 띠", mean: "구호·뉴스 제목이 지나간다", layer: "dock",
      f: { items: L(S(20), 2, 5, 1) }, sample: { items: ["첫 번째 소식", "두 번째 소식", "세 번째 소식"] } },

    /* ② 수·양 */
    dots: { g: "number", label: "점 그림", mean: "큰 수를 셀 수 있는 점으로", layer: "panel",
      f: { total: N(1, BIG, 1), unit: N(1e-6, BIG, 1), noun: S(6), label: S(16) }, sample: { total: 7500000, unit: 100000, noun: "명", label: "모두 합친 수" } },
    dotgap: { g: "number", label: "두 수 차이", mean: "겉보기 수와 실제 수의 차이", layer: "panel",
      f: { a: N(0, BIG, 1), b: N(0, BIG, 1), unit: N(1e-6, BIG, 1), noun: S(6), la: S(12, 1), lb: S(12, 1) },
      sample: { a: 7500000, b: 2000000, unit: 100000, noun: "명", la: "연인원", lb: "실제 인원" } },
    fill: { g: "number", label: "물 차오름", mean: "비율·채움 정도", layer: "panel",
      f: { pct: N(0, 100, 1), label: S(16) }, sample: { pct: 71, label: "지구 표면의 바다" } },
    stack: { g: "number", label: "쌓이는 블록", mean: "해마다 늘어나는 양", layer: "panel",
      f: { items: L(O({ k: S(8, 1), v: N(0, BIG, 1) }), 2, 6, 1), noun: S(6) },
      sample: { items: [{ k: "2020", v: 12 }, { k: "2021", v: 18 }, { k: "2022", v: 27 }, { k: "2023", v: 41 }], noun: "개" } },
    scale: { g: "number", label: "저울 기울어짐", mean: "두 쪽을 견주고 불균형을 본다", layer: "panel",
      f: { la: S(10, 1), a: N(0, BIG, 1), lb: S(10, 1), b: N(0, BIG, 1), noun: S(6) }, sample: { la: "수입", a: 30, lb: "지출", b: 45, noun: "만 원" } },
    circles: { g: "number", label: "크기 비교 원", mean: "넓이로 크기 차이를 본다", layer: "panel",
      f: { items: L(O({ k: S(10, 1), v: N(1e-6, BIG, 1) }), 2, 3, 1), noun: S(6) },
      sample: { items: [{ k: "가 나라", v: 100 }, { k: "나 나라", v: 25 }], noun: "만 ㎢" } },
    pieout: { g: "number", label: "조각 벌어지는 원그래프", mean: "전체 가운데 한 부분을 강조", layer: "panel",
      f: { items: L(O({ k: S(10, 1), v: N(1e-6, BIG, 1) }), 2, 5, 1), pick: N(0, 5, 0, 0) },
      sample: { items: [{ k: "농업", v: 62 }, { k: "공업", v: 23 }, { k: "서비스", v: 15 }], pick: 1 } },
    countdown: { g: "number", label: "줄어드는 수", mean: "감소·남은 양", layer: "panel",
      f: { from: N(0, BIG, 1), to: N(0, BIG, 1), noun: S(6), label: S(16) }, sample: { from: 1200, to: 300, noun: "마리", label: "남은 수" } },

    /* ③ 공간·관계 */
    draw: { g: "space", label: "선·화살표 그려짐", mean: "이동·연결·경로", layer: "panel",
      f: { nodes: L(S(10), 2, 5, 1) }, sample: { nodes: ["출발", "거쳐 감", "도착"] } },
    travel: { g: "space", label: "경로 따라 움직이는 점", mean: "이동·전파되는 길", layer: "panel",
      f: { nodes: L(S(10), 2, 5, 1) }, sample: { nodes: ["시작한 곳", "중간", "퍼진 곳"] } },
    ripple: { g: "space", label: "퍼지는 원", mean: "영향·범위가 넓어진다", layer: "panel",
      f: { steps: L(S(12), 2, 3, 1) }, sample: { steps: ["처음", "넓어짐", "가장 넓게"] } },
    network: { g: "space", label: "연결망 이어짐", mean: "관계·협력", layer: "panel",
      f: { center: S(10, 1), items: L(S(10), 3, 6, 1) }, sample: { center: "중심", items: ["하나", "둘", "셋", "넷"] } },
    gather: { g: "space", label: "흩어진 것이 모임", mean: "조직·통제·통합", layer: "panel",
      f: { item: S(8, 1), n: N(4, 16, 0, 10), label: S(16) }, sample: { item: "집", n: 10, label: "열 집이 한 묶음" } },
    scatter: { g: "space", label: "모인 것이 흩어짐", mean: "해체·확산·이주", layer: "panel",
      f: { item: S(8, 1), n: N(4, 16, 0, 10), label: S(16) }, sample: { item: "사람", n: 12, label: "여러 곳으로 흩어짐" } },
    pull: { g: "space", label: "가운데로 빨려 들어감", mean: "수탈·집중", layer: "panel",
      f: { center: S(10, 1), items: L(S(8), 3, 8, 1) }, sample: { center: "한곳으로", items: ["쌀", "쇠", "나무", "사람"] } },
    burst: { g: "space", label: "밖으로 퍼져 나감", mean: "전파·수출", layer: "panel",
      f: { center: S(10, 1), items: L(S(8), 3, 8, 1) }, sample: { center: "시작점", items: ["동쪽", "서쪽", "남쪽", "북쪽"] } },
    split: { g: "space", label: "하나가 둘로 갈라짐", mean: "분열·분화", layer: "panel",
      f: { from: S(10, 1), a: S(10, 1), b: S(10, 1) }, sample: { from: "하나", a: "갈래 가", b: "갈래 나" } },

    /* ④ 시간·흐름 */
    playhead: { g: "time", label: "연표 위 빛나는 점", mean: "시대 흐름과 중요한 구간", layer: "panel",
      f: { marks: L(O({ when: S(10, 1), t: S(12, 1) }), 2, 6, 1), hi: N(0, 6, 0, 0) },
      sample: { marks: [{ when: "1910", t: "시작" }, { when: "1919", t: "전환" }, { when: "1945", t: "끝" }], hi: 2 } },
    clock: { g: "time", label: "시계 바늘 돌기", mean: "시간이 흐른다", layer: "panel",
      f: { from: S(8, 1), to: S(8, 1), label: S(16) }, sample: { from: "아침", to: "저녁", label: "하루 동안" } },
    calendar: { g: "time", label: "달력 넘어감", mean: "날짜·기간", layer: "panel",
      f: { dates: L(S(12), 2, 5, 1) }, sample: { dates: ["3월 1일", "4월 11일", "8월 15일"] } },
    beforeafter: { g: "time", label: "밀어서 전/후 비교", mean: "변화 전과 후", layer: "panel",
      f: { before: S(12, 1), after: S(12, 1), src2: P() }, sample: { before: "바뀌기 전", after: "바뀐 뒤" } },
    daynight: { g: "time", label: "색이 바뀌는 바탕", mean: "낮과 밤, 계절의 흐름", layer: "over",
      f: { from: S(8, 1), to: S(8, 1) }, sample: { from: "낮", to: "밤" } },
    cycle: { g: "time", label: "순환 화살표", mean: "되풀이·순환", layer: "panel",
      f: { items: L(S(10), 3, 5, 1), center: S(8) }, sample: { items: ["증발", "응결", "강수", "흐름"], center: "물의 순환" } },

    /* ⑤ 사진 (장면에 사진이 있어야 한다) */
    kenburns: { g: "photo", label: "천천히 다가옴", mean: "사진을 오래 들여다보게", layer: "photo", need: "pic", f: {}, sample: {} },
    slit: { g: "photo", label: "가는 띠에서 열림", mean: "극적인 첫 사진", layer: "photo", need: "pic", f: {}, sample: {} },
    polaroid: { g: "photo", label: "떨어져 놓임", mean: "사람·장소를 기억에 남긴다", layer: "photo", need: "pic",
      f: { cap: S(12) }, sample: { cap: "그날의 사진" } },
    mood: { g: "photo", label: "분위기 바뀜", mean: "흑백·어둡게·옛 사진 색으로 분위기 전환", layer: "photo", need: "pic",
      f: { to: E(["mono", "dark", "sepia"], "mono") }, sample: { to: "mono" } },
    loupe: { g: "photo", label: "돋보기", mean: "사진의 한 곳을 키워 본다", layer: "photo", need: "pic",
      f: { x: N(0, 100, 1), y: N(0, 100, 1), label: S(12) }, sample: { x: 50, y: 50, label: "여기를 보세요" } },
    spotlight: { g: "photo", label: "스포트라이트", mean: "사진의 한 곳만 밝게", layer: "photo", need: "pic",
      f: { x: N(0, 100, 1), y: N(0, 100, 1), label: S(12) }, sample: { x: 50, y: 50, label: "주목" } },
    crossfade: { g: "photo", label: "겹쳐 바뀜", mean: "같은 곳의 전과 후", layer: "photo", need: "pic",
      f: { src2: P(), la: S(10), lb: S(10) }, sample: { la: "그때", lb: "지금" } },
    parallax: { g: "photo", label: "앞뒤 층 깊이", mean: "사진에 깊이를 준다", layer: "photo", need: "pic", f: {}, sample: {} },

    /* ⑥ 감정·분위기 */
    stampbig: { g: "mood", label: "크게 도장 쾅", mean: "장면의 결론 한 마디", layer: "over",
      f: { t: S(8, 1) }, sample: { t: "결론" } },
    bars: { g: "mood", label: "창살 내려옴", mean: "억압·구속", layer: "over",
      f: { label: S(16) }, sample: { label: "갇힌 자유" } },
    crack: { g: "mood", label: "금 가기", mean: "붕괴·균열", layer: "over",
      f: { label: S(16) }, sample: { label: "무너지는 질서" } },
    shake: { g: "mood", label: "흔들림", mean: "충격·지진", layer: "over",
      f: { label: S(16) }, sample: { label: "큰 충격" } },
    glow: { g: "mood", label: "빛이 번짐", mean: "희망·해방", layer: "over",
      f: { label: S(16) }, sample: { label: "새로운 시작" } },
    depth: { g: "mood", label: "깊이 재기", mean: "깊이·높이·규모", layer: "panel",
      f: { to: N(1, BIG, 1), noun: S(4), label: S(16) }, sample: { to: 1000, noun: "m", label: "바다 밑으로" } },

    /* ⑦ 수업 장치 */
    askbox: { g: "class", label: "질문 상자 떠오름", mean: "마지막 단계의 생각할 질문", layer: "dock",
      f: { q: S(44, 1), hint: S(30) }, sample: { q: "여러분이라면 어떻게 했을까요?", hint: "까닭과 함께 말해 보기" } },
    curtain: { g: "class", label: "가림막 열기", mean: "답·사진을 극적으로 공개", layer: "over",
      f: { label: S(12) }, sample: { label: "무엇일까요?" } },
    thinkbar: { g: "class", label: "생각할 시간 막대", mean: "토의·생각 시간을 보여 준다", layer: "dock",
      f: { sec: N(10, 180, 0, 60), label: S(12) }, sample: { sec: 60, label: "짝과 이야기하기" } }
  };

  /* ---------- 작은 도구 ---------- */
  function isObj(v) { return !!v && typeof v === "object" && !Array.isArray(v); }
  function has(o, k) { return Object.prototype.hasOwnProperty.call(o, k); }
  function str(v, max) {
    if (v == null || typeof v === "object") return "";
    var s = String(v).replace(/[\u0000-\u001f]/g, " ").replace(/\s+/g, " ").trim();
    return max ? Array.from(s).slice(0, max).join("") : s;
  }
  function num(v) {
    if (typeof v === "number") return isFinite(v) ? v : null;
    if (typeof v !== "string") return null;
    var n = parseFloat(v.replace(/[,\s]/g, ""));
    return isFinite(n) ? n : null;
  }
  function int(v, lo, hi) {
    var n = num(v);
    if (n == null) return null;
    n = Math.round(n);
    return n < lo || n > hi ? null : n;
  }
  /* 앱 안에서는 /uploads/…, 내보낸 HTML 에서는 그림이 data: 주소로 바뀌어 들어온다 */
  var PIC_RE = /^(\/uploads\/[\w.\-\/%가-힣]{1,300}|data:image\/(png|jpeg|webp|gif);base64,[A-Za-z0-9+\/=]+)$/;

  /* 재료 하나 다듬기. 돌려주는 값: { ok, v } — ok 가 거짓이면 쓸 수 없는 값 */
  function cleanField(spec, v) {
    if (spec.t === "s") { var s = str(v, spec.max); return { ok: !!s, v: s }; }
    if (spec.t === "n") {
      var n = num(v);
      if (n == null) return spec.def != null ? { ok: true, v: spec.def } : { ok: false };
      return { ok: true, v: Math.max(spec.min, Math.min(spec.max, n)) };
    }
    if (spec.t === "e") return { ok: true, v: spec.list.indexOf(v) >= 0 ? v : spec.def };
    if (spec.t === "p") { var p = typeof v === "string" ? v.trim() : ""; return { ok: PIC_RE.test(p), v: p }; }
    if (spec.t === "o") {
      if (!isObj(v)) return { ok: false };
      var r = cleanFields(spec.f, v);
      return r ? { ok: true, v: r } : { ok: false };
    }
    if (spec.t === "l") {
      if (!Array.isArray(v)) return { ok: false };
      var out = [];
      v.forEach(function (it) {
        if (out.length >= spec.max) return;
        var c = cleanField(spec.of, it);
        if (c.ok) out.push(c.v);
      });
      return { ok: out.length >= spec.min, v: out };
    }
    return { ok: false };
  }
  /* 재료 묶음 다듬기: 필수 재료가 하나라도 쓸 수 없으면 null */
  function cleanFields(fields, src) {
    var out = {};
    var keys = Object.keys(fields);
    for (var i = 0; i < keys.length; i++) {
      var k = keys[i], spec = fields[k], c = has(src, k) ? cleanField(spec, src[k]) : (spec.def != null ? { ok: true, v: spec.def } : { ok: false });
      if (c.ok) out[k] = c.v;
      else if (spec.req) return null;
    }
    return out;
  }

  /* 큰 수를 점 2~120개로 나눌 단위: 1·2·5 × 10ⁿ 가운데 점이 60개에 가장 가까운 것 */
  function niceUnit(total) {
    var raw = total / 60, p = Math.pow(10, Math.floor(Math.log10(Math.max(raw, 1e-6))));
    var best = p;
    [1, 2, 5, 10].forEach(function (m) { if (Math.abs(total / (m * p) - 60) < Math.abs(total / best - 60)) best = m * p; });
    return best;
  }
  var DOT_MIN = 2, DOT_MAX = 120;
  function fixDots(o, totalKey) {
    var total = o[totalKey], n = total / o.unit;
    if (n >= DOT_MIN && n <= DOT_MAX) return o;
    return Object.assign({}, o, { unit: niceUnit(total) });
  }

  /* 효과마다 재료 사이의 약속을 맞춘다(고칠 수 없으면 null) */
  var FIX = {
    zoomword: function (o) { return o.t.indexOf(o.word) >= 0 ? o : null; },
    fillblank: function (o) {
      if (o.t.indexOf("___") >= 0) return o;
      return o.t.indexOf(o.word) >= 0 ? Object.assign({}, o, { t: o.t.replace(o.word, "___") }) : null;
    },
    dots: function (o) { return o.total > 0 ? fixDots(o, "total") : null; },
    dotgap: function (o) {
      var swap = o.b > o.a ? { a: o.b, b: o.a, la: o.lb, lb: o.la } : {};
      var x = Object.assign({}, o, swap);
      return x.a > 0 ? fixDots(x, "a") : null;
    },
    countdown: function (o) { return o.from === o.to ? null : (o.from < o.to ? Object.assign({}, o, { from: o.to, to: o.from }) : o); },
    pieout: function (o) { var p = Math.round(o.pick || 0); return Object.assign({}, o, { pick: p >= 1 && p <= o.items.length ? p : 0 }); },
    playhead: function (o) { return Object.assign({}, o, { hi: o.hi >= 1 && o.hi <= o.marks.length ? Math.round(o.hi) : 0 }); },
    gather: function (o) { return Object.assign({}, o, { n: Math.round(o.n) }); },
    scatter: function (o) { return Object.assign({}, o, { n: Math.round(o.n) }); },
    thinkbar: function (o) { return Object.assign({}, o, { sec: Math.round(o.sec) }); }
  };

  /* 장면 효과 하나 다듬기. ctx = { hasPic: true|false|undefined } (모르면 undefined: 사진 효과를 남긴다) */
  function cleanScene(sc, ctx) {
    if (!isObj(sc)) return null;
    var name = str(sc.name, 20), def = has(SCENE, name) ? SCENE[name] : null;
    if (!def) return null;
    if (def.need === "pic" && ctx && ctx.hasPic === false) return null;
    var body = cleanFields(def.f, sc);
    if (!body) return null;
    if (FIX[name]) body = FIX[name](body);
    if (!body) return null;
    var s = int(sc.s, 0, STEP_MAX);
    return Object.assign({ name: name, s: s == null ? 1 : s }, body);
  }

  /* 편집 중인 효과: 다듬기에 실패해도(필수 칸이 비었거나 낱말이 글에 없음) 이름이 맞으면 재료를 그대로 남긴다.
     편집기 저장에서만 쓴다 — 발표 화면은 cleanAnim 을 다시 거쳐 덜 채운 효과를 그리지 않는다. */
  function draftScene(sc, ctx) {
    var ok = cleanScene(sc, ctx);
    if (ok) {
      /* [+ 항목 더하기]로 막 넣은 빈 항목은 글이 들어올 때까지 목록에 남긴다 */
      Object.keys(SCENE[ok.name].f).forEach(function (k) {
        var spec = SCENE[ok.name].f[k];
        if (spec.t === "l" && Array.isArray(sc[k]) && sc[k].length > (ok[k] || []).length) ok[k] = sc[k].slice(0, spec.max);
      });
      return ok;
    }
    if (!isObj(sc)) return null;
    var name = str(sc.name, 20), def = has(SCENE, name) ? SCENE[name] : null;
    if (!def || (def.need === "pic" && ctx && ctx.hasPic === false)) return null;
    var s = int(sc.s, 0, STEP_MAX), out = { name: name, s: s == null ? 1 : s };
    Object.keys(def.f).forEach(function (k) { if (has(sc, k)) out[k] = sc[k]; });
    return out;
  }
  function sceneReady(sc, ctx) { return !!cleanScene(sc, ctx); }

  /* 시네마틱 칸만 다듬고, 나머지 애니메이션 값(map·fxs·parts·objs·kt…)은 그대로 둔다 */
  var CINE_KEYS = ["until", "focus", "picMood", "blurText", "stamp", "scene", "quiet", "dur"];
  function cleanAnim(a, ctx) {
    if (!isObj(a)) return a;
    var out = {};
    Object.keys(a).forEach(function (k) { if (CINE_KEYS.indexOf(k) < 0) out[k] = a[k]; });
    var quiet = a.quiet === true || a.quiet === "true";
    if (quiet) out.quiet = true;
    if (Array.isArray(a.until)) {
      var u = a.until.slice(0, ELEM_MAX).map(function (v) { var n = int(v, 0, STEP_MAX); return n == null ? 0 : n; });
      if (u.some(function (v) { return v > 0; })) out.until = u;
    }
    if (Array.isArray(a.focus)) {
      var fo = [];
      a.focus.slice(0, 4).forEach(function (f) {
        if (!isObj(f)) return;
        var s = int(f.s, 1, STEP_MAX), keep = Array.isArray(f.keep) ? f.keep.map(function (v) { return int(v, 1, ELEM_MAX); }).filter(function (v) { return v != null; }) : [];
        if (s != null && keep.length) fo.push({ s: s, keep: keep.slice(0, ELEM_MAX) });
      });
      if (fo.length) out.focus = fo.sort(function (x, y) { return x.s - y.s; });
    }
    var d = int(a.dur, 2000, 60000);
    if (d != null) out.dur = d;
    if (!quiet) {
      if (Array.isArray(a.picMood)) {
        var pm = a.picMood.slice(0, STEP_MAX + 1).map(function (v) { return MOODS.indexOf(v) >= 0 ? v : ""; });
        while (pm.length && !pm[pm.length - 1]) pm.pop();
        if (pm.length && !(ctx && ctx.hasPic === false)) out.picMood = pm;
      }
      if (a.blurText === true || a.blurText === "true") out.blurText = true;
      if (isObj(a.stamp)) {
        var st = str(a.stamp.t, 8), ss = int(a.stamp.s, 0, STEP_MAX);
        if (st) out.stamp = { t: st, s: ss == null ? 1 : ss };
      }
      var sc = cleanScene(a.scene, ctx);
      /* 표지·장 표지·마무리·키네틱 장면은 자체가 큰 제목 화면이다: 화면 전체를 덮는 효과(panel)는 쓰지 않는다.
         '한 글자씩 흐릿하게'는 제목 글자 흐림(blurText)으로 바꿔 제자리에서 움직인다 (2026-12-07 사용자: 표지가 베이지 판에 덮임) */
      /* 가리는 효과(큰 도장·창살·금 가기·질문 상자)도 표지형에서는 뺀다: 비켜 줄 내용 칸이 없어 제목 위에 겹친다 (Codex 검토) */
      if (sc && needsSlot(sc.name) && ctx && noPanel(ctx.type)) {
        if (sc.name === "letters") out.blurText = true;
        sc = null;
      }
      if (sc) out.scene = sc;
    }
    return out;
  }

  function cleanDeckCine(c) {
    if (c === true) return { on: true, mood: "soft" };
    if (!isObj(c)) return null;
    var out = { on: c.on === true || c.on === "true", mood: c.mood === "off" ? "off" : "soft" };
    if (c.auto === true || c.auto === "true") out.auto = true;   /* Teachwright: 자동 재생을 덱 옵션으로 */
    return out;
  }
  var NO_PANEL_TYPES = ["cover", "section", "finale", "kinetic"];
  function noPanel(type) { return NO_PANEL_TYPES.indexOf(type) >= 0; }
  /* 시네마틱 자리(2026-12-07 사용자: '애니메이션과 시네마틱이 소통'): 내용 칸을 쓰는 장면 효과(panel)는 내용과 같은 클릭을 나눠 쓰지 않고
     제 클릭 하나를 따로 갖는다. 그 클릭부터 뒤의 내용·도장·강조·사라지기는 한 클릭씩 뒤로 밀린다 → 내용이 빠짐 → 효과 → 효과 빠짐·내용 다시 */
  /* 제 클릭을 따로 갖는 효과: 내용 칸을 쓰는 것(panel)과 장면을 가리는 것(큰 도장·창살·금 가기·질문 상자).
     빛·낮밤·흔들림·가림막은 내용과 함께 나오는 분위기라 그대로 둔다 */
  var SLOT_NAMES = ["stampbig", "bars", "crack", "askbox"];
  function needsSlot(name) { return !!SCENE[name] && (SCENE[name].layer === "panel" || SLOT_NAMES.indexOf(name) >= 0); }
  function slotOf(a) {
    if (!isObj(a) || !isObj(a.scene) || !needsSlot(a.scene.name)) return -1;
    return +a.scene.s > 0 ? +a.scene.s : 0;
  }
  function shiftAnim(a, k) {
    if (k < 0 || !isObj(a)) return a;
    var up = function (v) { return +v >= k ? +v + 1 : +v; };
    var out = Object.assign({}, a);
    if (isObj(a.stamp)) out.stamp = Object.assign({}, a.stamp, { s: a.stamp.s > 0 ? up(a.stamp.s) : a.stamp.s });
    if (Array.isArray(a.focus)) out.focus = a.focus.map(function (f) { return Object.assign({}, f, { s: up(f.s) }); });
    if (Array.isArray(a.until)) out.until = a.until.map(function (v) { return +v > 0 ? up(v) : v; });
    if (Array.isArray(a.picMood) && a.picMood.length) {
      var m = a.picMood, keep = m[Math.max(0, Math.min(k, m.length) - 1)] || "";
      out.picMood = m.slice(0, k).concat([k === 0 ? m[0] : keep]).concat(m.slice(k));
    }
    return out;
  }
  function isOn(deck) { return !!(deck && isObj(deck.cine) && deck.cine.on === true); }
  function slideHasPic(s) { return !!(s && isObj(s.image) && typeof s.image.src === "string" && s.image.src); }

  /* 시네마틱 칸이 쓰는 가장 큰 단계(단계 표시를 얼마나 만들지) */
  function stepsUsed(a, max) {
    if (!isObj(a)) return 0;
    var m = 0;
    if (Array.isArray(a.until)) a.until.forEach(function (v) { if (+v > 0) m = Math.max(m, +v + 1); });
    if (Array.isArray(a.focus)) a.focus.forEach(function (f) { m = Math.max(m, +f.s || 0); });
    if (Array.isArray(a.picMood)) m = Math.max(m, a.picMood.length - 1);
    if (isObj(a.stamp)) m = Math.max(m, +a.stamp.s || 0);
    if (isObj(a.scene)) m = Math.max(m, +a.scene.s || 0);
    return Math.min(max > 0 ? max : STEP_MAX, m);
  }

  /* AI 지시문에 넣을 효과 표: "이름 — 효과(뜻) {재료}" 한 줄씩 */
  function fieldText(k, spec) {
    if (spec.t === "s") return k + (spec.req ? "" : "?") + ":글" + spec.max;
    if (spec.t === "n") return k + (spec.req ? "" : "?") + ":수";
    if (spec.t === "e") return k + "?:" + spec.list.join("|");
    if (spec.t === "p") return "";
    if (spec.t === "l") return k + ":[" + (spec.of.t === "o" ? "{" + Object.keys(spec.of.f).map(function (kk) { return fieldText(kk, spec.of.f[kk]); }).join(",") + "}" : (spec.of.t === "s" ? "글" + spec.of.max : "수")) + " " + spec.min + "~" + spec.max + "개]";
    return k;
  }
  function ruleTable() {
    return GROUPS.map(function (gr) {
      var rows = Object.keys(SCENE).filter(function (n) { return SCENE[n].g === gr.id; }).map(function (n) {
        var d = SCENE[n], fs = Object.keys(d.f).map(function (k) { return fieldText(k, d.f[k]); }).filter(Boolean).join(", ");
        return "  - " + n + " — " + d.label + " (" + d.mean + ")" + (d.need === "pic" ? " [사진 장면만]" : "") + (fs ? " {" + fs + "}" : "");
      });
      return "· " + gr.name + "\n" + rows.join("\n");
    }).join("\n");
  }

  var api = {
    STEP_MAX: STEP_MAX, MOODS: MOODS, LAYERS: LAYERS, GROUPS: GROUPS, SCENE: SCENE, CINE_KEYS: CINE_KEYS,
    noPanel: noPanel, slotOf: slotOf, needsSlot: needsSlot, shiftAnim: shiftAnim, cleanScene: cleanScene, draftScene: draftScene, sceneReady: sceneReady, cleanAnim: cleanAnim, cleanDeckCine: cleanDeckCine, isOn: isOn, slideHasPic: slideHasPic,
    stepsUsed: stepsUsed, ruleTable: ruleTable, niceUnit: niceUnit
  };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  g.CineModel = api;
})(typeof window !== "undefined" ? window : globalThis);

/* ===== cine-render.js ===== */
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

/* ===== fx-text.js ===== */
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

/* ===== fx-number.js ===== */
/* 시네마틱 장면 효과 ② 수·양 묶음: dots · dotgap · fill · stack · scale · circles · pieout · countdown
   build(p, h) 는 "끝난 모습"을 돌려준다(숫자는 최종값, 막대는 다 찬 상태).
   움직임은 층에 .c-run 이 붙었을 때만 CSS(fx-number.css)가 낸다. 숫자 올리기는 enter 의 api.countTo.
   글은 모두 h.esc 를 거치고, 숫자는 유한한 값만 쓴다(NaN·Infinity 방지). */
(function (g) {
  "use strict";
  var FX = g.CineFX || (g.CineFX = {});
  var uid = 0;

  /* ---------- 작은 도구 ---------- */
  function fin(v) { v = +v; return isFinite(v) ? v : 0; }
  function pos(v) { v = fin(v); return v > 0 ? v : 0; }
  function clamp(v, lo, hi) { return Math.max(lo, Math.min(hi, v)); }
  function r1(v) { return Math.round(v * 10) / 10; }
  function pctStr(v) { return r1(fin(v)) + "%"; }
  function pt(v) { return Math.round(fin(v) * 100) / 100; }
  function kn(h, v) { return h.kNum(fin(v)); }

  /* 올라가는 숫자 칸: data-k(k=우리말 단위 · p=퍼센트) · data-to(끝값) · data-from · data-dec(퍼센트 소수 자리) */
  function numNode(cls, kind, to, text, from) {
    var dec = kind === "p" && Math.round(pos(to) * 10) % 10 ? 1 : 0;
    return '<b class="' + cls + '" data-k="' + kind + '" data-to="' + fin(to) + '"' +
      (from != null ? ' data-from="' + fin(from) + '"' : "") + ' data-dec="' + dec + '">' + text + "</b>";
  }
  function fmtFor(node) {
    var R = g.CineRender || {};
    if (node.dataset.k === "p") {
      var m = +node.dataset.dec ? 10 : 1;
      return function (v) { return Math.round(v * m) / m + "%"; };
    }
    return R.kNum || function (v) { return String(Math.round(v)); };
  }
  function enterCount(el, api, ms) {
    [].forEach.call(el.querySelectorAll("[data-to]"), function (n) {
      api.countTo(n, +n.dataset.to, { from: +n.dataset.from || 0, ms: ms || 1500, fmt: fmtFor(n) });
    });
  }
  function leaveCount(el) {
    [].forEach.call(el.querySelectorAll("[data-to]"), function (n) { n.textContent = fmtFor(n)(+n.dataset.to); });
  }
  var COUNT = { enter: function (el, api) { enterCount(el, api); }, leave: leaveCount };

  function unitText(h, noun) { return noun ? '<i class="c-nm-u">' + h.esc(noun) + "</i>" : ""; }

  /* ---------- 점 격자(dots·dotgap 공용) ----------
     n 개 점을 가로로 넓은 격자에 놓는다. 앞의 hi 개는 기본색, 나머지는 차이 색 */
  function dotSvg(n, hi) {
    var cols = clamp(Math.ceil(Math.sqrt(n * 4)), 1, n), rows = Math.ceil(n / cols), C = 24, step = Math.min(0.035, 1.5 / n), out = [];
    for (var i = 0; i < n; i++) {
      var cx = (i % cols) * C + C / 2, cy = Math.floor(i / cols) * C + C / 2;
      out.push('<circle class="c-nm-dot ' + (i < hi ? "c-nm-d-a" : "c-nm-d-gap") + '" cx="' + cx + '" cy="' + cy + '" r="9" style="--d:' + pt(i * step) + 's"/>');
    }
    return '<svg class="c-nm-grid" viewBox="0 0 ' + cols * C + " " + rows * C + '" style="--cols:' + cols + '" aria-hidden="true">' + out.join("") + "</svg>";
  }
  function dotN(v, unit) {
    var u = pos(unit) || 1;
    return clamp(Math.round(pos(v) / u), 2, 120);
  }

  /* 1) dots: 큰 수 = 점 여러 개 */
  FX.dots = {
    build: function (p, h) {
      var n = dotN(p.total, p.unit);
      return '<div class="c-nm c-nm-dots">' +
        (p.label ? '<div class="c-nm-cap">' + h.esc(p.label) + "</div>" : "") +
        '<div class="c-nm-big">' + numNode("c-nm-n", "k", p.total, kn(h, p.total)) + unitText(h, p.noun) + "</div>" +
        dotSvg(n, n) +
        '<div class="c-nm-leg"><div class="c-nm-chip c-nm-d-a"></div>점 하나 = <b>' + kn(h, p.unit) + "</b>" + (p.noun ? " " + h.esc(p.noun) : "") + "</div></div>";
    },
    enter: COUNT.enter, leave: COUNT.leave
  };

  /* 2) dotgap: 두 무리의 점, 차이 나는 부분은 강조색 */
  function stat(cls, label, to, h, noun) {
    return '<div class="c-nm-stat ' + cls + '"><div class="c-nm-sl"><div class="c-nm-chip"></div>' + label + "</div>" +
      '<div class="c-nm-sn">' + numNode("c-nm-n", "k", to, kn(h, to)) + unitText(h, noun) + "</div></div>";
  }
  FX.dotgap = {
    build: function (p, h) {
      var a = pos(p.a), b = Math.min(pos(p.b), a), n = dotN(a, p.unit), nb = clamp(Math.round(b / (pos(p.unit) || 1)), 0, n);
      var note = '<div class="c-nm-leg">점 하나 = <b>' + kn(h, p.unit) + "</b>" + (p.noun ? " " + h.esc(p.noun) : "") + "</div>";
      return '<div class="c-nm c-nm-gap">' +
        '<div class="c-nm-stats">' +
        stat("c-nm-s-a", h.esc(p.la), a, h, p.noun) + stat("c-nm-s-b", h.esc(p.lb), b, h, p.noun) +
        stat("c-nm-s-gap", "차이", a - b, h, p.noun) + "</div>" +
        dotSvg(n, nb) + note + "</div>";
    },
    enter: COUNT.enter, leave: COUNT.leave
  };

  /* 3) fill: 그릇에 물이 pct% 까지 차오름 */
  FX.fill = {
    build: function (p, h) {
      var pc = clamp(fin(p.pct), 0, 100), id = "cNmClip" + (++uid), top = pt(22 + 316 * (1 - pc / 100)), water = "", ticks = [];
      [0.25, 0.5, 0.75].forEach(function (t) {
        var y = pt(22 + 316 * t);
        ticks.push('<line class="c-nm-tick" x1="22" x2="218" y1="' + y + '" y2="' + y + '"/>');
      });
      if (pc > 0) {
        water = '<g class="c-nm-water"><path class="c-nm-wv" d="M-20 ' + top + " q25 -9 50 0 t50 0 t50 0 t50 0 t50 0 t50 0 V400 H-20 Z\"/></g>";
      }
      return '<div class="c-nm c-nm-fill">' +
        '<svg class="c-nm-tankwrap" viewBox="0 0 240 360" aria-hidden="true">' +
        '<defs><clipPath id="' + id + '"><rect x="22" y="22" width="196" height="316" rx="18"/></clipPath></defs>' +
        '<g clip-path="url(#' + id + ')"><rect class="c-nm-tankbg" x="22" y="22" width="196" height="316"/>' + ticks.join("") + water + "</g>" +
        '<rect class="c-nm-tank" x="20" y="20" width="200" height="320" rx="20"/></svg>' +
        '<div class="c-nm-side">' + numNode("c-nm-pct", "p", pc, pctStr(pc)) +
        (p.label ? '<div class="c-nm-cap">' + h.esc(p.label) + "</div>" : "") + "</div></div>";
    },
    enter: COUNT.enter, leave: COUNT.leave
  };

  /* 4) stack: 해마다 늘어나는 막대가 차례로 올라옴 */
  FX.stack = {
    build: function (p, h) {
      var items = (p.items || []).slice(0, 6), mx = 0;
      items.forEach(function (it) { mx = Math.max(mx, pos(it.v)); });
      var cols = items.map(function (it, i) {
        var pc = mx > 0 ? pt(pos(it.v) / mx * 100) : 0, last = i === items.length - 1;
        return '<div class="c-nm-col' + (last ? " c-nm-last" : "") + '" style="--i:' + i + ';--h:' + pc + '">' +
          '<div class="c-nm-area"><div class="c-nm-bar"><div class="c-nm-fillbar"></div>' +
          '<div class="c-nm-val"><b>' + kn(h, it.v) + "</b>" + (p.noun ? '<i class="c-nm-u">' + h.esc(p.noun) + "</i>" : "") + "</div></div></div>" +
          '<div class="c-nm-k">' + h.esc(it.k) + "</div></div>";
      });
      return '<div class="c-nm c-nm-stack">' + cols.join("") + "</div>";
    }
  };

  /* 5) scale: 저울이 두 값의 비율만큼 기울어짐(최대 ±16도) */
  var SC = { px: 650, py: 135, r: 380, max: 16 };
  function pan(side, x, dx, dy, name, v, h, noun) {
    return '<g class="c-nm-pan c-nm-pan-' + side + '" style="--dx:' + pt(dx) + "px;--dy:" + pt(dy) + 'px"><g transform="translate(' + x + " " + SC.py + ')">' +
      '<path class="c-nm-str" d="M0 0 L-100 112 M0 0 L100 112"/>' +
      '<path class="c-nm-bowl" d="M-115 108 H115 C105 168 -105 168 -115 108 Z"/>' +
      '<text class="c-nm-sname" y="212" text-anchor="middle">' + h.esc(name) + "</text>" +
      '<text class="c-nm-sval" y="278" text-anchor="middle">' + kn(h, v) + (noun ? '<tspan class="c-nm-sun" dx="8">' + h.esc(noun) + "</tspan>" : "") + "</text></g></g>";
  }
  FX.scale = {
    build: function (p, h) {
      var a = pos(p.a), b = pos(p.b), mx = Math.max(a, b), diff = mx > 0 ? (a - b) / mx : 0;
      var ang = -diff * SC.max, rad = ang * Math.PI / 180, dyR = SC.r * Math.sin(rad), dxL = SC.r * (1 - Math.cos(rad));
      return '<svg class="c-nm c-nm-sc" viewBox="0 0 1300 560" role="img">' +
        '<path class="c-nm-base" d="M550 545 H750 L706 508 H594 Z"/><rect class="c-nm-post" x="642" y="' + SC.py + '" width="16" height="380" rx="8"/>' +
        '<g class="c-nm-beam" style="--ang:' + pt(ang) + 'deg"><rect class="c-nm-bm" x="' + (SC.px - SC.r - 10) + '" y="' + (SC.py - 8) + '" width="' + (SC.r * 2 + 20) + '" height="16" rx="8"/></g>' +
        '<circle class="c-nm-pivot" cx="' + SC.px + '" cy="' + SC.py + '" r="20"/>' +
        pan("a", SC.px - SC.r, dxL, -dyR, p.la, a, h, p.noun) + pan("b", SC.px + SC.r, -dxL, dyR, p.lb, b, h, p.noun) + "</svg>";
    }
  };

  /* 6) circles: 넓이가 값에 비례하는 원(반지름 = √값) */
  FX.circles = {
    build: function (p, h) {
      var items = (p.items || []).slice(0, 3), mx = 0, MAXR = 175, BASE = 360;
      items.forEach(function (it) { mx = Math.max(mx, pos(it.v)); });
      var rs = items.map(function (it) { return mx > 0 ? Math.max(3, MAXR * Math.sqrt(pos(it.v) / mx)) : 3; });
      var xs = [0], total;
      for (var i = 1; i < items.length; i++) xs.push(xs[i - 1] + Math.max(rs[i - 1] + rs[i] + 90, 330));
      total = xs[xs.length - 1] + rs[rs.length - 1] + rs[0];
      var x0 = (1300 - total) / 2 + rs[0];
      var gs = items.map(function (it, i) {
        var cx = pt(x0 + xs[i]), r = pt(rs[i]);
        return '<g class="c-nm-cg c-nm-cg' + i + '" style="--i:' + i + '"><circle class="c-nm-circ" cx="' + cx + '" cy="' + pt(BASE - rs[i]) + '" r="' + r + '"/>' +
          '<text class="c-nm-cname" x="' + cx + '" y="428" text-anchor="middle">' + h.esc(it.k) + "</text>" +
          '<text class="c-nm-cval" x="' + cx + '" y="496" text-anchor="middle">' + kn(h, it.v) + (p.noun ? '<tspan class="c-nm-sun" dx="8">' + h.esc(p.noun) + "</tspan>" : "") + "</text></g>";
      });
      return '<svg class="c-nm c-nm-cs" viewBox="0 0 1300 560" role="img"><line class="c-nm-ground" x1="60" x2="1240" y1="' + BASE + '" y2="' + BASE + '"/>' + gs.join("") + "</svg>";
    }
  };

  /* 7) pieout: 원그래프, 고른 조각이 밖으로 벌어짐. pick 은 1부터(없으면 가장 큰 조각) */
  var PIE = { c: 260, r: 190, out: 34 };
  function slicePath(a0, a1) {
    var x0 = PIE.c + PIE.r * Math.cos(a0), y0 = PIE.c + PIE.r * Math.sin(a0), x1 = PIE.c + PIE.r * Math.cos(a1), y1 = PIE.c + PIE.r * Math.sin(a1);
    return "M" + PIE.c + " " + PIE.c + " L" + pt(x0) + " " + pt(y0) + " A" + PIE.r + " " + PIE.r + " 0 " + (a1 - a0 > Math.PI ? 1 : 0) + " 1 " + pt(x1) + " " + pt(y1) + " Z";
  }
  FX.pieout = {
    build: function (p, h) {
      var items = (p.items || []).slice(0, 5), vs = items.map(function (it) { return pos(it.v); }), total = 0, big = 0;
      vs.forEach(function (v, i) { total += v; if (v > vs[big]) big = i; });
      var pick = +p.pick >= 1 ? clamp(Math.round(+p.pick) - 1, 0, items.length - 1) : big;
      var ang = -Math.PI / 2, tint = 0, slices = [], rows = [];
      items.forEach(function (it, i) {
        var frac = total > 0 ? vs[i] / total : 0, a1 = ang + frac * Math.PI * 2, mid = (ang + a1) / 2;
        var cls = i === pick ? "c-nm-hot" : "c-nm-t" + Math.min(tint++, 3);
        if (frac > 0) {
          var shape = frac >= 0.9999 ? '<circle cx="' + PIE.c + '" cy="' + PIE.c + '" r="' + PIE.r + '" class="c-nm-sp ' + cls + '"/>' : '<path d="' + slicePath(ang, a1) + '" class="c-nm-sp ' + cls + '"/>';
          var off = i === pick && frac < 0.9999 ? ' c-nm-out" style="--dx:' + pt(Math.cos(mid) * PIE.out) + "px;--dy:" + pt(Math.sin(mid) * PIE.out) + 'px' : "";
          slices.push('<g class="c-nm-sl" style="--i:' + i + '"><g class="c-nm-in' + off + '">' + shape + "</g></g>");
        }
        rows.push('<div class="c-nm-row' + (i === pick ? " c-nm-pickrow" : "") + '"><div class="c-nm-chip ' + cls + '"></div><div class="c-nm-rk">' + h.esc(it.k) + '</div><b class="c-nm-rp">' + pctStr(frac * 100) + "</b></div>");
        ang = a1;
      });
      return '<div class="c-nm c-nm-pie"><svg class="c-nm-piesvg" viewBox="0 0 520 520" aria-hidden="true">' + slices.join("") + '</svg><div class="c-nm-legend">' + rows.join("") + "</div></div>";
    }
  };

  /* 8) countdown: from 에서 to 로 줄어드는 수, 아래 막대도 함께 줄어듦 */
  FX.countdown = {
    build: function (p, h) {
      var from = pos(p.from), to = Math.min(pos(p.to), from || pos(p.to)), ratio = from > 0 ? clamp(to / from, 0, 1) : 0;
      return '<div class="c-nm c-nm-cd">' +
        (p.label ? '<div class="c-nm-cap">' + h.esc(p.label) + "</div>" : "") +
        '<div class="c-nm-big">' + numNode("c-nm-n", "k", to, kn(h, to), from) + unitText(h, p.noun) + "</div>" +
        '<div class="c-nm-track"><div class="c-nm-cfill" style="--r:' + pt(ratio) + '"></div></div>' +
        '<div class="c-nm-cdfoot"><div>처음 <b>' + kn(h, from) + "</b>" + (p.noun ? " " + h.esc(p.noun) : "") + "</div><div>처음의 <b>" + pctStr(ratio * 100) + "</b> 남음</div></div></div>";
    },
    enter: function (el, api) { enterCount(el, api, 1500); },
    leave: leaveCount
  };
})(typeof window !== "undefined" ? window : globalThis);

/* ===== fx-space.js ===== */
/* 시네마틱 장면 효과 · 공간·관계 묶음 9가지
   draw travel ripple network gather scatter pull burst split
   - build(p, h): 끝난 모습 HTML. 층 안쪽만 돌려준다(층 div는 엔진이 감싼다).
   - 움직임은 fx-space.css 의 `.c-run` 아래 CSS만으로 한다. travel 의 움직이는 점만 enter 에서 옮긴다.
   - 좌표는 1300×560 짜리 도화지(SVG viewBox)에 맞추고, 이름표는 같은 도화지 위 % 위치의 HTML로 얹는다.
   - 글은 모두 h.esc 를 거친다. */
(function (g) {
  "use strict";
  var FX = g.CineFX || (g.CineFX = {});

  var VW = 1300, VH = 560, CX = 650, CY = 280;
  var K = 13;              /* 도화지 너비 1cqw = 13칸 */
  var TRV_D = 0.5, TRV_T = 2.4;   /* travel: 점이 출발하는 때 · 걸리는 시간(초) */

  /* ---------- 작은 도구 ---------- */
  function n2(v) { v = +v; return isFinite(v) ? Math.round(v * 100) / 100 : 0; }
  function clamp(v, a, b) { v = +v; return isFinite(v) ? Math.max(a, Math.min(b, v)) : a; }
  function sec(v) { return n2(v) + "s"; }
  function px(x) { return n2(x / VW * 100) + "%"; }
  function py(y) { return n2(y / VH * 100) + "%"; }
  function text(v) { return v == null ? "" : String(v); }
  function list(a, max) { return (Array.isArray(a) ? a : []).slice(0, max).map(text); }

  /* 글 너비 어림: 한글·한자는 1칸, 그 밖은 0.6칸 */
  function tw(t, f) {
    var w = 0, i, c;
    for (i = 0; i < t.length; i++) { c = t.charCodeAt(i); w += c > 0x2e7f ? 1 : (c === 32 ? 0.3 : 0.6); }
    return w * f;
  }
  /* 이름표 상자 크기 어림(칸). f = 글자 크기, mw = 최대 너비. 화살촉 자리 계산에만 쓴다 */
  function box(t, f, mw) {
    var ex = f * 1.4 + 6, tx = tw(t, f), av = Math.max(f, mw - ex), ln = Math.max(1, Math.ceil(tx / av));
    return { w: ln > 1 ? mw : Math.min(mw, tx + ex), h: ln * f * 1.2 + f * 0.6 + 6 };
  }
  /* 가운데에서 방향(ux,uy)으로 나가며 반폭 hw · 반높이 hh 상자를 벗어나는 거리 */
  function exitT(hw, hh, ux, uy) {
    var a = Math.abs(ux) < 1e-6 ? 1e9 : hw / Math.abs(ux), b = Math.abs(uy) < 1e-6 ? 1e9 : hh / Math.abs(uy);
    return Math.min(a, b);
  }
  /* 타원 둘레에 n개를 위(-90도)부터 고르게 */
  function ringPts(n, rx, ry) {
    var out = [], i, a;
    for (i = 0; i < n; i++) { a = (-90 + i * 360 / n) * Math.PI / 180; out.push([CX + rx * Math.cos(a), CY + ry * Math.sin(a)]); }
    return out;
  }
  /* 두 점을 잇되 양쪽을 r1, r2 만큼 비운다 → [시작x, 시작y, 끝x, 끝y] */
  function trim(a, b, r1, r2) {
    var dx = b[0] - a[0], dy = b[1] - a[1], L = Math.hypot(dx, dy) || 1, ux = dx / L, uy = dy / L;
    return [a[0] + ux * r1, a[1] + uy * r1, b[0] - ux * r2, b[1] - uy * r2];
  }
  /* 왼→오로 살짝 지그재그 놓이는 마디 자리 */
  function zig(n) {
    var x0 = n < 3 ? 26 : 11, x1 = n < 3 ? 74 : 89, a = [], i, x, y;
    for (i = 0; i < n; i++) {
      x = (n > 1 ? x0 + (x1 - x0) * i / (n - 1) : 50) / 100 * VW;
      y = (n === 2 ? (i ? 62 : 40) : (i % 2 ? 64 : 38)) / 100 * VH;
      a.push([x, y]);
    }
    return a;
  }
  /* 씨앗이 같으면 늘 같은 수열(찍을 때마다 같은 모습) */
  function hash(str) { var x = 2166136261, i; for (i = 0; i < str.length; i++) { x ^= str.charCodeAt(i); x = Math.imul(x, 16777619); } return x >>> 0; }
  function rng(seed) {
    var s = seed >>> 0;
    return function () {
      var t; s = (s + 0x6D2B79F5) >>> 0; t = s;
      t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  /* ---------- 조각 만들기 ---------- */
  function stage(inner) { return '<div class="c-sp-stage"><div class="c-sp-box">' + inner + "</div></div>"; }
  function svg(inner) { return '<svg class="c-sp-svg" viewBox="0 0 1300 560" preserveAspectRatio="xMidYMid meet" aria-hidden="true">' + inner + "</svg>"; }
  function pt(x, y) { return n2(x) + " " + n2(y); }

  /* 이름표. o = { cls, fs(글자 크기 cqw), mw(최대 너비 cqw), d(늦춤 초), st(덧붙일 style) } */
  function pill(h, t, x, y, o) {
    return '<div class="c-sp-pill' + (o.cls ? " " + o.cls : "") + '" style="left:' + px(x) + ";top:" + py(y) + ";--fs:" + o.fs + ";--mw:" + o.mw +
      ";--d:" + sec(o.d || 0) + (o.st || "") + '">' + h.esc(t) + "</div>";
  }
  function headEl(tx, ty, ux, uy, cls, d) {
    var bx = tx - ux * 24, by = ty - uy * 24, qx = -uy * 11, qy = ux * 11;
    return '<polygon class="c-sp-head ' + cls + '" points="' + pt(tx, ty).replace(" ", ",") + " " + pt(bx + qx, by + qy).replace(" ", ",") + " " +
      pt(bx - qx, by - qy).replace(" ", ",") + '" style="--d:' + sec(d) + '"/>';
  }
  /* 선 하나(머리 없음) */
  function plain(x1, y1, x2, y2, cls, d, t) {
    return '<path class="c-sp-line ' + cls + '" pathLength="1" d="M' + pt(x1, y1) + "L" + pt(x2, y2) + '" style="--d:' + sec(d) + ";--t:" + sec(t) + '"/>';
  }
  /* 화살표: (x1,y1)에서 화살촉 끝 (tx,ty)까지. 너무 짧으면 그리지 않는다 */
  function arrow(x1, y1, tx, ty, cls, d, t, hd) {
    var dx = tx - x1, dy = ty - y1, L = Math.hypot(dx, dy), ux, uy;
    if (!(L > 30)) return "";
    ux = dx / L; uy = dy / L;
    return plain(x1, y1, tx - ux * 14, ty - uy * 14, cls, d, t) + headEl(tx, ty, ux, uy, cls, hd);
  }
  /* 마디(점 + 둘레 빛) */
  function nodeSvg(x, y, r, o) {
    var d = sec(o.d || 0);
    return '<circle class="c-sp-halo' + (o.end ? " c-sp-hend" : "") + '" cx="' + n2(x) + '" cy="' + n2(y) + '" r="' + (r + 11) + '" style="--d:' + d + '"/>' +
      '<circle class="c-sp-dot' + (o.end ? " c-sp-end" : "") + (o.on ? " c-sp-on" : "") + '" cx="' + n2(x) + '" cy="' + n2(y) + '" r="' + r + '" style="--d:' + d + '"/>';
  }

  /* ---------- 1. draw : 마디가 놓이고 화살표가 차례로 그려진다 ---------- */
  FX.draw = {
    build: function (p, h) {
      var nodes = list(p.nodes, 5), n = nodes.length, P = zig(n), s = "", lab = "";
      var mw = n2(Math.min(24, 80 / Math.max(1, n - 1) - 1.5)), fs = n >= 5 ? 2.3 : 2.6, i, d, nd, t;
      for (i = 0; i < n - 1; i++) {
        t = trim(P[i], P[i + 1], 26, 30); d = 0.35 + i * 0.5;
        s += arrow(t[0], t[1], t[2], t[3], "", d, 0.45, d + 0.35);
      }
      for (i = 0; i < n; i++) {
        nd = i === 0 ? 0.1 : 0.75 + (i - 1) * 0.5;
        s += nodeSvg(P[i][0], P[i][1], i === n - 1 && n > 1 ? 18 : 14, { d: nd, end: i === n - 1 && n > 1 });
        lab += pill(h, nodes[i], P[i][0], P[i][1] + (i % 2 ? 34 : -34), { cls: i % 2 ? "c-sp-dn" : "c-sp-up", fs: fs, mw: mw, d: nd + 0.1 });
      }
      return stage(svg(s) + lab);
    }
  };

  /* ---------- 2. travel : 같은 길 위를 점이 따라가며 지나간 마디가 켜진다 ---------- */
  FX.travel = {
    build: function (p, h) {
      var nodes = list(p.nodes, 5), n = nodes.length, P = zig(n), s = "", lab = "", len = [], cum = [0], tot = 0, i, t, d, du, nd, pts = [];
      var mw = n2(Math.min(24, 80 / Math.max(1, n - 1) - 1.5)), fs = n >= 5 ? 2.3 : 2.6, last = n - 1;
      for (i = 0; i < n - 1; i++) { len.push(Math.hypot(P[i + 1][0] - P[i][0], P[i + 1][1] - P[i][1])); tot += len[i]; cum.push(tot); }
      tot = tot || 1;
      for (i = 0; i < n - 1; i++) {   /* 길(옅게) 위에 지나간 만큼 진하게 */
        t = trim(P[i], P[i + 1], 26, 30); d = TRV_D + TRV_T * cum[i] / tot; du = TRV_T * len[i] / tot;
        s += arrow(t[0], t[1], t[2], t[3], "c-sp-track", 0, 0, 0);
        s += arrow(t[0], t[1], t[2], t[3], "c-sp-lit", d, du, d + du - 0.1);
      }
      for (i = 0; i < n; i++) {
        nd = i === 0 ? 0.2 : TRV_D + TRV_T * cum[i] / tot - 0.05;
        s += nodeSvg(P[i][0], P[i][1], i === last && n > 1 ? 18 : 14, { d: nd, end: i === last && n > 1, on: true });
        lab += pill(h, nodes[i], P[i][0], P[i][1] + (i % 2 ? 34 : -34), { cls: (i % 2 ? "c-sp-dn" : "c-sp-up") + " c-sp-labon", fs: fs, mw: mw, d: nd });
        pts.push(n2(P[i][0]) + "," + n2(P[i][1]));
      }
      if (n > 1) {
        s += '<circle class="c-sp-pulse" cx="' + n2(P[last][0]) + '" cy="' + n2(P[last][1]) + '" r="20" style="--d:' + sec(TRV_D + TRV_T) + '"/>';
        s += '<circle class="c-sp-tdot" r="12" cx="0" cy="0" data-pts="' + pts.join(" ") + '"/>';
      }
      return stage(svg(s) + lab);
    },
    enter: function (el, api) {
      var dot = el.querySelector(".c-sp-tdot"), raw, pts, segs = [], tot = 0, t0 = 0, i;
      if (!dot) return;
      raw = String(dot.getAttribute("data-pts") || "").split(" ");
      pts = raw.map(function (q) { var a = q.split(","); return [+a[0] || 0, +a[1] || 0]; });
      for (i = 0; i < pts.length - 1; i++) { segs.push(Math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1])); tot += segs[i]; }
      if (!pts.length || !(tot > 0)) return;
      function place(f) {
        var at = f * tot, k = 0, q;
        while (k < segs.length - 1 && at > segs[k]) { at -= segs[k]; k++; }
        q = segs[k] > 0 ? Math.min(1, at / segs[k]) : 0;
        dot.setAttribute("transform", "translate(" + n2(pts[k][0] + (pts[k + 1][0] - pts[k][0]) * q) + " " + n2(pts[k][1] + (pts[k + 1][1] - pts[k][1]) * q) + ")");
      }
      place(0);
      dot.style.opacity = "1";
      api.frame(function (now) {
        var f;
        if (!t0) t0 = now;
        f = Math.min(1, Math.max(0, (now - t0 - TRV_D * 1000) / (TRV_T * 1000)));
        place(f);
        if (f >= 1) { dot.style.opacity = "0"; return false; }
        return true;
      });
    },
    leave: function (el) {
      var dot = el.querySelector(".c-sp-tdot");
      if (!dot) return;
      dot.removeAttribute("transform");
      dot.style.opacity = "";
    }
  };

  /* ---------- 3. ripple : 한 점에서 원이 차례로 퍼진다(바닥 한 점에서 맞닿은 겹원) ---------- */
  FX.ripple = {
    build: function (p, h) {
      var steps = list(p.steps, 3), n = steps.length, R = n >= 3 ? [118, 190, 265] : (n === 2 ? [150, 265] : [265]), s = "", lab = "", i, top, prev, y, mw, d;
      for (i = n - 1; i >= 0; i--) {
        s += '<circle class="c-sp-ring c-sp-r' + i + '" cx="' + CX + '" cy="' + n2(545 - R[i]) + '" r="' + R[i] + '" style="--d:' + sec(0.1 + i * 0.6) + '"/>';
      }
      for (i = 0; i < n; i++) {
        top = 545 - 2 * R[i];
        prev = i === 0 ? 545 : 545 - 2 * R[i - 1];
        y = i === 0 ? 545 - R[0] : (top + prev) / 2;
        mw = i === 0 && n > 1 ? n2(R[0] * 1.5 / K) : 38;
        d = 0.1 + i * 0.6 + 0.45;
        lab += '<div class="c-sp-txt" style="left:' + px(CX) + ";top:" + py(y) + ";--fs:" + (i === 0 && n > 1 ? 2.3 : 2.9) + ";--mw:" + mw + ";--d:" + sec(d) + '">' + h.esc(steps[i]) + "</div>";
      }
      return stage(svg(s) + lab);
    }
  };

  /* ---------- 4. network : 가운데와 둘레가 선으로, 둘레끼리는 옅게 ---------- */
  FX.network = {
    build: function (p, h) {
      var items = list(p.items, 6), n = items.length, P = ringPts(n, 470, 180), s = "", pills = "", i, j, d;
      for (i = 0; i < n; i++) s += plain(CX, CY, P[i][0], P[i][1], "", 0.45 + i * 0.15, 0.45);
      if (n >= 3) for (i = 0; i < n; i++) { j = (i + 1) % n; s += plain(P[i][0], P[i][1], P[j][0], P[j][1], "c-sp-faint", 0.45 + n * 0.15 + 0.3 + i * 0.1, 0.5); }
      pills += pill(h, p.center, CX, CY, { cls: "c-sp-core", fs: 3.5, mw: 20, d: 0.1 });
      for (i = 0; i < n; i++) {
        d = 0.45 + i * 0.15 + 0.3;
        pills += pill(h, items[i], P[i][0], P[i][1], { fs: 2.3, mw: 18, d: d });
      }
      return stage(svg(s) + pills);
    }
  };

  /* ---------- 5·6. gather / scatter : 같은 조각 n개의 흩어진 자리와 모인 자리 ---------- */
  function spreadLayout(p, mode) {
    var item = text(p.item), nn = +p.n, n = isFinite(nn) ? clamp(Math.round(nn), 4, 16) : 10;
    var f = 2.4 * K, w1 = tw(item, f) + f * 1.4 + 6, h1 = f * 1.8 + 6;
    var AX = 70, AW = 1160, AY = 28, AH = 415, best = null, s, k, c, rows, sc, i, r, cnt;
    for (s = 20; s >= 10 && !best; s--) {            /* 크기를 줄여 가며 모아 놓을 격자 찾기 */
      k = s / 20;
      for (c = 1; c <= n; c++) {
        rows = Math.ceil(n / c);
        if (c * (w1 + 14) * k <= AW && rows * (h1 + 14) * k <= AH) {
          sc = Math.abs(c * (w1 + 14) / (rows * (h1 + 14)) - 2.4);
          if (!best || sc < best.sc) best = { k: k, cols: c, rows: rows, sc: sc };
        }
      }
    }
    if (!best) { c = Math.ceil(Math.sqrt(n * 2.4)); best = { k: 0.5, cols: c, rows: Math.ceil(n / c) }; }
    var gc = Math.max(1, Math.ceil(Math.sqrt(n * AW / AH))), gr = Math.ceil(n / gc), cwid = AW / gc, chei = AH / gr;
    k = best.k;
    if (mode === "scatter") k = Math.max(0.5, Math.min(k, Math.floor(Math.min(1, 0.92 * cwid / w1, 0.92 * chei / h1) * 20) / 20));
    var cw = (w1 + 14) * k, ch = (h1 + 14) * k, y0 = AY + (AH - best.rows * ch) / 2 + ch / 2, grid = [];
    for (r = 0; r < best.rows; r++) {
      cnt = Math.min(best.cols, n - r * best.cols);
      for (c = 0; c < cnt; c++) grid.push({ x: CX + (c - (cnt - 1) / 2) * cw, y: y0 + r * ch, rot: 0 });
    }
    var rnd = rng(hash(item + "|" + n + "|" + text(p.label))), cells = [], j, tmp, scat = [], cc, rr, jx, jy;
    for (i = 0; i < gc * gr; i++) cells.push(i);
    for (i = cells.length - 1; i > 0; i--) { j = Math.floor(rnd() * (i + 1)); tmp = cells[i]; cells[i] = cells[j]; cells[j] = tmp; }
    jx = Math.max(0, cwid - w1 * k) * 0.8; jy = Math.max(0, chei - h1 * k) * 0.8;
    for (i = 0; i < n; i++) {
      cc = cells[i] % gc; rr = Math.floor(cells[i] / gc);
      scat.push({ x: AX + (cc + 0.5) * cwid + (rnd() - 0.5) * jx, y: AY + (rr + 0.5) * chei + (rnd() - 0.5) * jy, rot: (rnd() - 0.5) * 26 });
    }
    return { item: item, n: n, k: k, grid: grid, scat: scat, blockW: best.cols * cw, blockH: best.rows * ch, top: y0 - ch / 2 };
  }
  function spreadBuild(p, h, mode) {
    var L = spreadLayout(p, mode), gather = mode === "gather", s = "", html = "", i, fin, ini, label = text(p.label), step = gather ? 0.06 : 0.045, endAt;
    for (i = 0; i < L.n; i++) {
      fin = gather ? L.grid[i] : L.scat[i]; ini = gather ? L.scat[i] : L.grid[i];
      html += pill(h, L.item, fin.x, fin.y, { cls: "c-sp-pc", fs: n2(2.4 * L.k), mw: 60, d: 0.1 + i * step,
        st: ";--sx:" + n2((ini.x - fin.x) / K) + ";--sy:" + n2((ini.y - fin.y) / K) + ";--ir:" + n2(ini.rot) + "deg;--fr:" + n2(fin.rot) + "deg" });
    }
    endAt = 0.1 + L.n * step + (gather ? 0.9 : 0.5);
    if (gather) s += '<rect class="c-sp-brk" x="' + n2(CX - L.blockW / 2 - 18) + '" y="' + n2(L.top - 14) + '" width="' + n2(L.blockW + 36) + '" height="' + n2(L.blockH + 28) + '" rx="24" style="--d:' + sec(endAt) + '"/>';
    if (label) html += '<div class="c-sp-cap" style="left:' + px(CX) + ";top:" + py(505) + ";--fs:3.6;--d:" + sec(endAt + (gather ? 0.2 : 0)) + '">' + h.esc(label) + "</div>";
    return stage(svg(s) + html);
  }
  FX.gather = { build: function (p, h) { return spreadBuild(p, h, "gather"); } };
  FX.scatter = { build: function (p, h) { return spreadBuild(p, h, "scatter"); } };

  /* ---------- 7. pull : 둘레 항목이 화살표와 함께 가운데로 빨려 든다 ---------- */
  FX.pull = {
    build: function (p, h) {
      var items = list(p.items, 8), n = items.length, O = ringPts(n, 470, 205), rxI = n >= 7 ? 335 : 300, ryI = n >= 7 ? 135 : 125, I = ringPts(n, rxI, ryI);
      var FO = 2.3, FI = 1.85, MI = 13.7, DUR = 1.1, D0 = 0.3, ST = 0.1, s = "", pills = "", i, o, q, dx, dy, L, ux, uy, b, te, d;
      for (i = 0; i < n; i++) {
        o = O[i]; q = I[i]; dx = q[0] - o[0]; dy = q[1] - o[1]; L = Math.hypot(dx, dy) || 1; ux = dx / L; uy = dy / L;
        b = box(items[i], FI * K, MI * K); te = exitT(b.w / 2 + 10, b.h / 2 + 10, ux, uy); d = D0 + i * ST;
        s += '<circle class="c-sp-origin" cx="' + n2(o[0]) + '" cy="' + n2(o[1]) + '" r="7"/>';
        s += arrow(o[0], o[1], q[0] - ux * te, q[1] - uy * te, "c-sp-trail", d, DUR, d + DUR - 0.15);
        pills += pill(h, items[i], q[0], q[1], { cls: "c-sp-fly", fs: FI, mw: MI, d: d,
          st: ";--t:" + sec(DUR) + ";--sx:" + n2((o[0] - q[0]) / K) + ";--sy:" + n2((o[1] - q[1]) / K) + ";--ss:" + n2(FO / FI) + ";--o0:1" });
      }
      pills += pill(h, p.center, CX, CY, { cls: "c-sp-core c-sp-beat", fs: 3.2, mw: 20, d: 0, st: ";--d2:" + sec(D0 + n * ST + DUR - 0.3) });
      return stage(svg(s) + pills);
    }
  };

  /* ---------- 8. burst : 가운데에서 바깥으로 퍼져 나간다 ---------- */
  FX.burst = {
    build: function (p, h) {
      var items = list(p.items, 8), n = items.length, O = ringPts(n, 470, 212), center = text(p.center), cb = box(center, 3.2 * K, 20 * K);
      var DUR = 0.9, D0 = 0.45, ST = 0.1, s = "", pills = "", i, o, dx, dy, L, ux, uy, pb, tc, tp, d;
      s += '<circle class="c-sp-wave" cx="' + CX + '" cy="' + CY + '" r="170" style="--d:0.05s"/><circle class="c-sp-wave" cx="' + CX + '" cy="' + CY + '" r="170" style="--d:0.35s"/>';
      for (i = 0; i < n; i++) {
        o = O[i]; dx = o[0] - CX; dy = o[1] - CY; L = Math.hypot(dx, dy) || 1; ux = dx / L; uy = dy / L;
        pb = box(items[i], 2.3 * K, 17 * K);
        tc = exitT(cb.w / 2 + 12, cb.h / 2 + 12, ux, uy); tp = exitT(pb.w / 2 + 10, pb.h / 2 + 10, ux, uy); d = D0 + i * ST;
        s += arrow(CX + ux * tc, CY + uy * tc, o[0] - ux * tp, o[1] - uy * tp, "c-sp-out", d, DUR, d + DUR - 0.15);
        pills += pill(h, items[i], o[0], o[1], { cls: "c-sp-fly", fs: 2.3, mw: 17, d: d,
          st: ";--t:" + sec(DUR) + ";--sx:" + n2((CX - o[0]) / K) + ";--sy:" + n2((CY - o[1]) / K) + ";--ss:0.4;--o0:0" });
      }
      pills += pill(h, center, CX, CY, { cls: "c-sp-core c-sp-beat", fs: 3.2, mw: 20, d: 0, st: ";--d2:0.05s" });
      return stage(svg(s) + pills);
    }
  };

  /* ---------- 9. split : 하나가 가운데에서 갈라져 두 갈래로(Y자) ---------- */
  FX.split = {
    build: function (p, h) {
      var from = text(p.from), a = text(p.a), b = text(p.b), s = "", pills = "", fb = box(from, 3.3 * K, 24 * K), FORK = 250, AXs = 330, BXs = 970, PY = 472;
      var y0 = Math.min(FORK - 20, 80 + fb.h / 2 + 8), pbA = box(a, 2.8 * K, 22 * K), pbB = box(b, 2.8 * K, 22 * K);
      function branch(bx, pb, d) {
        var tipY = PY - pb.h / 2 - 12, endY = tipY - 14, dy = Math.max(10, endY - FORK);
        return '<path class="c-sp-line" pathLength="1" d="M' + CX + " " + FORK + " C" + CX + " " + n2(FORK + 0.45 * dy) + " " + bx + " " + n2(endY - 0.45 * dy) + " " + bx + " " + n2(endY) +
          '" style="--d:' + sec(d) + ";--t:0.7s" + '"/>' + headEl(bx, tipY, 0, 1, "", d + 0.6);
      }
      s += plain(CX, y0, CX, FORK, "", 0.25, 0.5);
      s += nodeSvg(CX, FORK, 11, { d: 0.7 });
      s += branch(AXs, pbA, 0.85) + branch(BXs, pbB, 0.85);
      pills += pill(h, from, CX, 80, { cls: "c-sp-core", fs: 3.3, mw: 24, d: 0 });
      pills += pill(h, a, AXs, PY, { fs: 2.8, mw: 22, d: 1.35 });
      pills += pill(h, b, BXs, PY, { fs: 2.8, mw: 22, d: 1.35 });
      return stage(svg(s) + pills);
    }
  };
})(typeof window !== "undefined" ? window : globalThis);

/* ===== fx-time.js ===== */
/* 시네마틱 장면 효과 — 시간 묶음 6가지: playhead · clock · calendar · beforeafter · daynight · cycle
   모양과 움직임은 fx-time.css 가 맡는다(움직임은 층에 .c-run 이 붙을 때만).
   build(p, h) 는 '끝난 모습' HTML 을 돌려준다. 글은 모두 h.esc 를 거친다. 숫자·각도는 이 파일에서 계산한 값만 style 에 넣는다.
   이 묶음은 enter/leave 가 필요 없다(CSS 만으로 움직이고 끝 모습에서 멈춘다). */
(function (g) {
  "use strict";
  var FX = g.CineFX || (g.CineFX = {});

  /* 소수 둘째 자리까지 줄인 수(style 에 넣을 값) */
  function r2(n) { return Math.round(n * 100) / 100; }
  function rad(deg) { return deg * Math.PI / 180; }

  /* ---------- playhead: 연표 위 빛나는 점 ---------- */
  FX.playhead = {
    build: function (p, h) {
      var marks = p.marks || [], n = marks.length || 1;
      /* hi: 1~n 이면 그 눈금에서 끝나는 구간, 0(없음)이면 마지막 구간 */
      var hiIdx = p.hi >= 1 && p.hi <= n ? Math.round(p.hi) - 1 : n - 1;
      var segFrom = Math.max(0, hiIdx - 1);
      var colW = 100 / n;
      var lineL = r2(colW / 2), lineW = r2(100 - colW);
      var segL = r2(segFrom * colW + colW / 2), segW = hiIdx === 0 ? 0 : r2(colW);
      var step = n > 1 ? 1.8 / (n - 1) : 0;
      var cols = marks.map(function (m, i) {
        return '<div class="c-tm-pl-col' + (i === hiIdx ? " c-tm-pl-hi" : "") + '" style="--d:' + r2(i * step) + 's">' +
          '<div class="c-tm-pl-when">' + h.esc(m.when) + "</div>" +
          '<div class="c-tm-pl-dot"></div>' +
          '<div class="c-tm-pl-t">' + h.esc(m.t) + "</div></div>";
      }).join("");
      return '<div class="c-tm-pl" style="--n:' + n + '">' +
        '<div class="c-tm-pl-line" style="left:' + lineL + "%;width:" + lineW + '%"></div>' +
        '<div class="c-tm-pl-seg" style="left:' + segL + "%;width:" + segW + "%;--d:" + r2(hiIdx * step) + 's"></div>' +
        '<div class="c-tm-pl-sweep" style="left:' + lineL + "%;width:" + lineW + '%"><div class="c-tm-pl-run"><i class="c-tm-pl-head"></i></div></div>' +
        cols + "</div>";
    }
  };

  /* ---------- clock: 시계 바늘 돌기 ---------- */
  var WORD_HOUR = { "자정": 0, "새벽": 5, "아침": 8, "오전": 9, "정오": 12, "점심": 12, "낮": 13, "오후": 15, "저녁": 18, "밤": 22 };
  /* "8:00" "8시 30분" 같은 글이면 { h, m }, 시간 낱말(아침·저녁…)이면 그 무렵, 아니면 null */
  function parseTime(s) {
    var t = /(\d{1,2})\s*(?::|시)\s*(\d{1,2})?/.exec(String(s));
    if (t) {
      var hh = +t[1], mm = t[2] ? +t[2] : 0;
      if (hh <= 24 && mm < 60) return { h: hh % 12, m: mm };
    }
    var keys = Object.keys(WORD_HOUR);
    for (var i = 0; i < keys.length; i++) if (String(s).indexOf(keys[i]) >= 0) return { h: WORD_HOUR[keys[i]] % 12, m: 0 };
    return null;
  }
  function hourDeg(t) { return t.h * 30 + t.m * 0.5; }
  /* 시작·끝 각도(시침·분침). 시간 글이 아니면 한 바퀴 돌고 멈춘다 */
  function clockAngles(from, to) {
    var a = parseTime(from), b = parseTime(to);
    if (!a && !b) return { h0: 0, h1: 30, m0: 0, m1: 360 };
    if (!a) a = { h: 0, m: 0 };
    if (!b) b = { h: (a.h + 1) % 12, m: a.m };
    var h0 = hourDeg(a), dh = ((hourDeg(b) - h0) % 360 + 360) % 360;
    if (dh < 1) dh = 360;
    var m0 = a.m * 6, dm = ((b.m * 6 - m0) % 360 + 360) % 360;
    var turns = Math.min(3, Math.round(dh / 30));
    return { h0: h0, h1: h0 + dh, m0: m0, m1: m0 + dm + 360 * turns };
  }
  function clockFace() {
    var out = "";
    for (var i = 0; i < 60; i++) {
      var big = i % 5 === 0, a = rad(i * 6), r1 = big ? 142 : 152, r2v = 162;
      out += '<line class="' + (big ? "c-tm-ck-tk big" : "c-tm-ck-tk") + '" x1="' + r2(200 + r1 * Math.sin(a)) + '" y1="' + r2(200 - r1 * Math.cos(a)) +
        '" x2="' + r2(200 + r2v * Math.sin(a)) + '" y2="' + r2(200 - r2v * Math.cos(a)) + '"/>';
    }
    [12, 3, 6, 9].forEach(function (n, k) {
      var a = rad(k * 90);
      out += '<text class="c-tm-ck-num" x="' + r2(200 + 118 * Math.sin(a)) + '" y="' + r2(200 - 118 * Math.cos(a) + 13) + '" text-anchor="middle">' + n + "</text>";
    });
    return out;
  }
  FX.clock = {
    build: function (p, h) {
      var A = clockAngles(p.from, p.to);
      var hand = function (cls, s, e) {
        return '<g class="c-tm-ck-hand ' + cls + '" style="--s:' + r2(s) + "deg;--e:" + r2(e) + "deg;transform:rotate(" + r2(e) + 'deg)">' +
          '<line x1="200" y1="' + (cls === "c-tm-ck-hh" ? 216 : 222) + '" x2="200" y2="' + (cls === "c-tm-ck-hh" ? 128 : 78) + '"/></g>';
      };
      return '<div class="c-tm-ck">' +
        '<svg class="c-tm-ck-svg" viewBox="0 0 400 400" aria-hidden="true"><circle class="c-tm-ck-face" cx="200" cy="200" r="176"/>' +
        clockFace() + hand("c-tm-ck-mh", A.m0, A.m1) + hand("c-tm-ck-hh", A.h0, A.h1) + '<circle class="c-tm-ck-pin" cx="200" cy="200" r="11"/></svg>' +
        '<div class="c-tm-ck-text"><b class="c-tm-ck-range">' + h.esc(p.from) + ' <i class="c-tm-ck-arrow">→</i> ' + h.esc(p.to) + "</b>" +
        (p.label ? '<div class="c-tm-ck-label">' + h.esc(p.label) + "</div>" : "") + "</div></div>";
    }
  };

  /* ---------- calendar: 달력 넘어감 ---------- */
  FX.calendar = {
    build: function (p, h) {
      var dates = p.dates || [], n = dates.length;
      var sheets = dates.map(function (d, i) {
        return '<div class="c-tm-cal-sheet" style="--i:' + i + ";--k:" + (n - 1 - i) + ";z-index:" + (i + 1) + '">' +
          '<div class="c-tm-cal-band"><i class="c-tm-cal-ring"></i><i class="c-tm-cal-ring"></i><b class="c-tm-cal-no">' + (i + 1) + " / " + n + "</b></div>" +
          '<div class="c-tm-cal-date">' + h.esc(d) + "</div></div>";
      }).join("");
      return '<div class="c-tm-cal" style="--n:' + n + '">' + sheets + "</div>";
    }
  };

  /* ---------- beforeafter: 밀어서 전/후 비교 ---------- */
  FX.beforeafter = {
    build: function (p, h) {
      var photo = !!(h.pic && p.src2);
      var bef, aft;
      if (photo) {
        bef = '<img class="c-tm-ba-img" src="' + h.esc(h.pic) + '" alt="">';
        aft = '<img class="c-tm-ba-img" src="' + h.esc(p.src2) + '" alt="">';
      } else {
        bef = '<div class="c-tm-ba-card c-tm-ba-l"><b class="c-tm-ba-txt">' + h.esc(p.before) + "</b></div>";
        aft = '<div class="c-tm-ba-card c-tm-ba-r"><b class="c-tm-ba-txt">' + h.esc(p.after) + "</b></div>";
      }
      var tagB = photo ? p.before : "전", tagA = photo ? p.after : "후";
      return '<div class="c-tm-ba' + (photo ? " c-tm-ba-photo" : "") + '">' +
        '<div class="c-tm-ba-side c-tm-ba-before">' + bef + '<span class="c-tm-ba-tag c-tm-ba-tl">' + h.esc(tagB) + "</span></div>" +
        '<div class="c-tm-ba-side c-tm-ba-after">' + aft + '<span class="c-tm-ba-tag c-tm-ba-tr">' + h.esc(tagA) + "</span></div>" +
        '<div class="c-tm-ba-bar"><i class="c-tm-ba-line"></i><i class="c-tm-ba-knob"></i></div></div>';
    }
  };

  /* ---------- daynight: 색이 바뀌는 바탕 ---------- */
  var NIGHT_RE = /밤|저녁|새벽|겨울|어둠|해질|황혼|달/;
  var WARM_RE = /낮|아침|한낮|여름|봄|해|맑|밝/;
  /* 분위기 낱말 → 색 덮개 종류(밤·낮·그 밖) */
  function tone(s) {
    s = String(s);
    if (NIGHT_RE.test(s)) return "night";
    if (WARM_RE.test(s)) return "day";
    return "mid";
  }
  FX.daynight = {
    build: function (p, h) {
      return '<i class="c-tm-dn-veil c-tm-dn-from c-tm-dn-' + tone(p.from) + '"></i>' +
        '<i class="c-tm-dn-veil c-tm-dn-to c-tm-dn-' + tone(p.to) + '"></i>' +
        '<div class="c-tm-dn-chip"><i class="c-tm-dn-dot c-tm-dn-' + tone(p.from) + '"></i>' + h.esc(p.from) +
        ' <i class="c-tm-dn-arrow">→</i> <i class="c-tm-dn-dot c-tm-dn-' + tone(p.to) + '"></i>' + h.esc(p.to) + "</div>";
    }
  };

  /* ---------- cycle: 순환 화살표 ---------- */
  var CY_W = 900, CY_H = 500, CY_CX = 450, CY_CY = 250;
  var CY_RX = 340, CY_RY = 190, CY_IRX = 250, CY_IRY = 128, CY_GAP = 20;
  function ellipsePt(rx, ry, deg) { return { x: CY_CX + rx * Math.cos(rad(deg)), y: CY_CY + ry * Math.sin(rad(deg)) }; }
  /* 안쪽 타원 위에서 deg1 → deg2 로 시계 방향 호 + 끝 화살촉 */
  function cycleArrow(deg1, deg2, i) {
    var a = ellipsePt(CY_IRX, CY_IRY, deg1), b = ellipsePt(CY_IRX, CY_IRY, deg2);
    var tx = -CY_IRX * Math.sin(rad(deg2)), ty = CY_IRY * Math.cos(rad(deg2)), len = Math.sqrt(tx * tx + ty * ty) || 1;
    tx /= len; ty /= len;
    var nx = -ty, ny = tx, s = 17;
    var p1 = (b.x - tx * s + nx * s * 0.6), q1 = (b.y - ty * s + ny * s * 0.6), p2 = (b.x - tx * s - nx * s * 0.6), q2 = (b.y - ty * s - ny * s * 0.6);
    return '<path class="c-tm-cy-arc" pathLength="1" style="--d:' + r2(i * 0.55) + 's" d="M' + r2(a.x) + " " + r2(a.y) + " A" + CY_IRX + " " + CY_IRY + " 0 0 1 " + r2(b.x) + " " + r2(b.y) + '"/>' +
      '<path class="c-tm-cy-head" style="--d:' + r2(i * 0.55 + 0.45) + 's" d="M' + r2(b.x + tx * 4) + " " + r2(b.y + ty * 4) + " L" + r2(p1) + " " + r2(q1) + " L" + r2(p2) + " " + r2(q2) + ' Z"/>';
  }
  FX.cycle = {
    build: function (p, h) {
      var items = p.items || [], n = items.length, step = 360 / n, arrows = "", pills = "";
      items.forEach(function (it, i) {
        var deg = -90 + i * step, pt = ellipsePt(CY_RX, CY_RY, deg);
        pills += '<div class="c-tm-cy-item' + (i === 0 ? " c-tm-cy-first" : "") + '" style="left:' + r2(pt.x / CY_W * 100) + "%;top:" + r2(pt.y / CY_H * 100) + "%;--d:" + r2(i * 0.55) + 's">' +
          '<b class="c-tm-cy-no">' + (i + 1) + "</b>" + h.esc(it) + "</div>";
        arrows += cycleArrow(deg + CY_GAP, deg + step - CY_GAP, i);
      });
      return '<div class="c-tm-cy"><svg class="c-tm-cy-svg" viewBox="0 0 ' + CY_W + " " + CY_H + '" aria-hidden="true">' + arrows + "</svg>" + pills +
        (p.center ? '<div class="c-tm-cy-center">' + h.esc(p.center) + "</div>" : "") + "</div>";
    }
  };
})(typeof window !== "undefined" ? window : globalThis);

/* ===== fx-photo.js ===== */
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

/* ===== fx-mood.js ===== */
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

/* ===== fx-class.js ===== */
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

/* ===== cine-run.js ===== */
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

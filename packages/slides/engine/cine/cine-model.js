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

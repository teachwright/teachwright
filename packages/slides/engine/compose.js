/* 장면 편성 도우미: 한 장면에 놓인 글·그림이 '같은 말을 되풀이하는지'를 판단하고, 화면에 둘 한 줄을 고른다.
   장면 종류와 무관한 순수 함수라서 고정 틀 장면에도, 자유 편성 장면(요소 목록)에도 그대로 쓴다.

   쓰는 곳
   - 서버 정리 단계(server/compose.js): AI가 낸 장면에서 되풀이를 걷어 내고 긴 해설·답을 화면 한 줄 + 메모로 나눈다
   - 그리기(render.js): 확인 문제의 화면 해설 한 줄(explainLine), 장면 의도(intentOf·mainOf)로 배치 고르기
   - 검사기(scripts/lint/checks-compose.js): 그려진 장면의 글 덩이로 되풀이를 찾는다(repeatsAmong)

   근거: 다중 매체 학습의 중복 원리(같은 말을 그림 속 글과 본문에 두 번 두면 학습이 떨어진다)·응집 원리(전하는 데 필요 없는 것은 뺀다)·
   신호 원리(무엇을 먼저 볼지 하나만 세운다). 참고\분석\*.md, docs\Teachpod_슬라이드_디자인규칙.md 덧붙임 "장면 편성" */
(function (g) {
  "use strict";

  /* 장면의 의도: 이 장면이 학생에게 시키는 일. AI가 장면마다 적고(없으면 종류에서 짐작), 엔진이 주 표현을 고르는 데 쓴다 */
  var INTENTS = ["설명", "순서", "비교", "확인", "활동", "질문", "자료", "정리", "표지"];
  var INTENT_BY_TYPE = {
    flow: "순서", timeline: "순서", order: "순서", solve: "순서", lab: "순서",
    compare: "비교", options: "비교", table: "비교",
    quiz: "확인", activity: "활동", think: "활동", question: "질문", ask: "질문",
    source: "자료", image: "자료", map: "자료", chart: "자료", numbers: "자료", embed: "자료", sentence: "자료",
    summary: "정리", goals: "정리", cover: "표지", section: "표지", finale: "표지", kinetic: "표지"
  };
  var SAME = 0.85;       /* 두 글의 닮음(0~1)이 이 값 이상이면 같은 말로 본다 */
  var SAME_ORDER = 0.6;  /* 세 글자 조각의 닮음 하한: 낱말 차례까지 같아야 한다 */
  var COVER = 0.75;      /* 한 글의 낱말 조각 가운데 이 비율 이상이 다른 글에 이미 있으면 '새 정보 없음' */
  var MIN_CHARS = 4;     /* 이보다 짧은 글은 글자가 모두 같을 때만 같은 말로 본다(짧은 낱말끼리 우연히 닮는 일을 막는다) */
  var SHORT_CHARS = 6;   /* 이보다 짧은 글(이름표·낱말·짧은 식)은 '거의 같은 말' 판단(nearText)에서 뺀다: 문장이 아니라 이름이다 */
  /* 제목과 핵심 줄의 두 글자 조각 겹침이 이 값 이상이면 '거의 같은 말'(같은 문장을 말끝만 바꾼 것).
     평가 문서의 제안은 0.4 였으나 실제 덱으로 재 보니 0.40~0.51 은 '질문 제목 + 답하는 핵심', '주제 제목 + 결론 핵심'처럼 바른 짝이었고,
     말끝만 바꾼 되풀이는 0.57~0.80 이었다(평가 덱 ① 6번 0.67 · ① 13번 0.74 · ③ 13번 0.62). 그 사이인 0.55 로 둔다 */
  var NEAR = 0.55;
  var EXPLAIN_CHARS = 40;   /* 화면 해설 한 줄(디자인 규칙 OTHER_LIMITS.explainChars 와 같은 값. 규칙 파일이 있으면 그 값을 쓴다) */

  function arr(v) { return Array.isArray(v) ? v : []; }
  function str(v) { return v == null ? "" : String(v); }
  /* 꾸밈 표시({{읽기|글}} · ** == ~ `)를 뗀 글 */
  function plain(v) { return str(v).replace(/\{\{[^|}]*\|([\s\S]+?)\}\}/g, "$1").replace(/\*\*|==|~~|`/g, "").replace(/\s+/g, " ").trim(); }
  /* 견줄 때 쓰는 글: 글자·숫자만 남긴다(띄어쓰기·문장 부호·화살표를 뺀다) */
  function norm(v) { return plain(v).toLowerCase().replace(/[^\p{L}\p{N}]/gu, ""); }
  /* 글자 n개씩(기본 2) 묶은 조각 */
  function grams(t, n) {
    var out = [], i;
    n = n || 2;
    if (t.length < n) return t ? [t] : out;
    for (i = 0; i <= t.length - n; i++) out.push(t.slice(i, i + n));
    return out;
  }
  /* 두 글의 닮음 0~1 (글자 n개 조각의 겹침, Dice 계수. 기본은 두 글자 조각) */
  function similarity(a, b, n) {
    var x = grams(norm(a), n), y = grams(norm(b), n);
    if (!x.length || !y.length) return 0;
    var pool = {}, hit = 0;
    y.forEach(function (k) { pool[k] = (pool[k] || 0) + 1; });
    x.forEach(function (k) { if (pool[k] > 0) { pool[k] -= 1; hit += 1; } });
    return 2 * hit / (x.length + y.length);
  }
  /* 같은 말인가: 글자가 같거나, 많이 닮았거나, 짧은 쪽이 긴 쪽에 통째로 들어 있고 긴 쪽의 60% 이상일 때 */
  /* 자리 표시('[확인 필요: 무엇]'): 자료가 없어 비워 둔 곳의 알림. 같은 글이 여러 자리에 있어도 되풀이가 아니다 */
  function isPlaceholder(v) { return /\[\s*확인\s*필요/.test(str(v)); }
  function sameText(a, b) {
    var x = norm(a), y = norm(b);
    if (!x || !y) return false;
    /* 실제 AI 평가 M4: 자리 표시가 '같은 말'로 지워져 카드에 제목만 남았다.
       (6자 미만의 짧은 글은 여기서 막지 않는다: 그림 속 단계 이름과 항목 머리를 잇는 데 짧은 이름끼리 견줘야 한다.
        되풀이로 걷어 낼 때 짧은 글을 빼는 일은 걷어 내는 쪽 — free-model.js repeatsOf · nearText — 이 한다) */
    if (isPlaceholder(a) || isPlaceholder(b)) return false;
    if (x === y) return true;
    var lo = x.length <= y.length ? x : y, hi = lo === x ? y : x;
    if (lo.length < MIN_CHARS) return false;
    if (hi.indexOf(lo) >= 0 && lo.length >= hi.length * 0.6) return true;
    /* 두 글자 조각만 보면 낱말 차례가 바뀐 다른 문장(고체가 액체로 / 액체가 고체로)도 닮게 나온다: 세 글자 조각도 함께 닮아야 같은 말 */
    return similarity(a, b) >= SAME && similarity(a, b, 3) >= SAME_ORDER;
  }
  /* 거의 같은 말인가(제목과 핵심 줄을 견줄 때): 같은 말이거나 두 글자 조각의 겹침이 NEAR 이상.
     '문화유산은 옛날과 오늘을 잇는 자료예요' / '문화유산은 옛날과 오늘을 이어 줘요'처럼 말끝만 바꾼 문장을 잡는다(실제 AI 평가 M5) */
  function nearText(a, b) {
    if (isPlaceholder(a) || isPlaceholder(b)) return false;
    if (norm(a).length < SHORT_CHARS || norm(b).length < SHORT_CHARS) return false;
    return sameText(a, b) || similarity(a, b) >= NEAR;
  }
  /* 글을 뜻 덩이로 나눈다(화살표·쉼표·가운뎃점·빗금·줄바꿈). '질문 → 방법 → 할 일' 같은 줄을 조각마다 견주려는 것 */
  function chunks(v) { return plain(v).split(/\s*(?:→|->|⇒|,|，|·|\/|\n|;|:)\s*/).map(norm).filter(Boolean); }
  /* text 의 조각 가운데 others(글 목록)에 이미 있는 비율 0~1 */
  function coverage(text, others) {
    var pool = {}, total = 0, hit = 0;
    arr(others).forEach(function (o) { grams(norm(o)).forEach(function (k) { pool[k] = true; }); });
    chunks(text).forEach(function (c) { grams(c).forEach(function (k) { total += 1; if (pool[k]) hit += 1; }); });
    return total ? hit / total : 0;
  }
  /* 새 정보가 없는 글인가: 다른 글들에 이미 있는 말로만 이루어졌다 */
  function addsNothing(text, others) { return norm(text).length >= 2 && coverage(text, others) >= COVER; }

  /* ---------- 움직이는 그림 속 글 ---------- */
  /* 단계 이름·설명을 가진 그림(과정·순환)의 단계 목록 [{ label, note }]. 다른 그림은 빈 목록 */
  function simSteps(sim) {
    if (!sim || typeof sim !== "object" || (sim.kind !== "process" && sim.kind !== "cycle")) return [];
    var raw = sim.cfg && sim.cfg.steps, lines = Array.isArray(raw) ? raw : str(raw).split(/\r?\n/);
    return lines.map(function (it) {
      if (it && typeof it === "object") return { label: str(it.label || it.name).trim(), note: str(it.note || it.desc).trim() };
      var t = str(it), p = t.indexOf("|");
      return { label: (p < 0 ? t : t.slice(0, p)).trim(), note: p < 0 ? "" : t.slice(p + 1).trim() };
    }).filter(function (x) { return x.label; });
  }
  /* 단계 목록을 그림 설정 글("이름|설명\n…")로 되돌린다 */
  function simStepsText(steps) { return arr(steps).map(function (x) { return x.note ? x.label + "|" + x.note : x.label; }).join("\n"); }

  /* ---------- 장면의 글 덩이 ---------- */
  /* 종류마다 글 목록이 든 칸과 그 안의 머리·글 칸 이름 */
  var LISTS = {
    flow: { f: "steps", h: "h", t: "t" }, cards: { f: "cards", h: "h", t: "t" }, content: { f: "items" }, timeline: { f: "rows", h: "date", t: "text" },
    vocab: { f: "words", h: "w", t: "mean" }, summary: { f: "points" }, think: { f: "items" }, activity: { f: "steps" }, order: { f: "items", t: "t" },
    numbers: { f: "nums", h: "v", t: "t" }, image: { f: "boxes", h: "h", t: "t" }
  };
  function listSpec(s) { return (s && LISTS[s.type]) || null; }
  /* 장면에서 화면에 보이는 글 덩이 [{ role, path, text, group }].
     role: title 제목 · lead 이끄는 글 · key 핵심 · head 항목 머리 · item 항목 글 · caption 그림 설명 · simLabel 그림 속 이름 · simNote 그림 속 설명 · question 발문.
     group: 같은 항목에 딸린 머리와 글은 같은 값(서로는 견주지 않는다).
     set: 같은 목록에 든 덩이는 같은 값 — 목록의 항목끼리는 문장 틀이 같아 닮게 마련이라(고체가 액체로… / 액체가 기체로…) 글자가 똑같을 때만 되풀이로 본다 */
  function partsOf(s) {
    var out = [];
    function add(role, path, text, group, set) { if (norm(text)) out.push({ role: role, path: path, text: plain(text), group: group || path, set: set || "" }); }
    if (!s || typeof s !== "object") return out;
    add("title", "title", s.title); add("lead", "lead", s.lead); add("key", "key", s.key); add("lead", "subtitle", s.subtitle); add("lead", "text", s.text);
    var spec = listSpec(s);
    if (spec) arr(s[spec.f]).forEach(function (it, i) {
      var p = spec.f + "." + i;
      if (typeof it === "string") { add("item", p, it, p, "list"); return; }
      if (!it || typeof it !== "object") return;
      if (spec.h) add("head", p + "." + spec.h, it[spec.h], p, "list");
      if (spec.t) add("item", p + "." + spec.t, it[spec.t], p, "list");
    });
    ["left", "right"].forEach(function (k) {
      var d = s[k];
      if (!d || typeof d !== "object") return;
      add("head", k + ".h", d.h, k, "list");
      arr(d.items).forEach(function (t, i) { add("item", k + ".items." + i, t, k + "." + i, "list"); });
    });
    if (s.question && typeof s.question === "object") add("question", "question.q", s.question.q);
    var im = s.image && typeof s.image === "object" ? s.image : null;
    if (im) {
      add("caption", "image.caption", im.caption);
      simSteps(im.sim).forEach(function (st, i) {
        add("simLabel", "image.sim." + i + ".label", st.label, "sim." + i, "sim");
        add("simNote", "image.sim." + i + ".note", st.note, "sim." + i, "sim");
      });
    }
    return out;
  }
  /* 글 덩이 목록에서 되풀이를 찾는다. 장면 자료에서 뽑은 덩이(partsOf)에도, 화면에서 잰 덩이(검사기)에도, 자유 편성의 요소 목록에도 쓴다.
     돌려주는 값 [{ kind, a, b, score }]
     - kind "same": 두 덩이가 같은 말
     - kind "covered": 그림 설명·핵심 줄이 다른 덩이에 이미 있는 말로만 이루어짐(새 정보 없음)
     항목 머리와 그림 속 단계 이름이 같은 것은 되풀이로 치지 않는다(글과 그림을 잇는 이름표, 신호 원리) */
  function repeatsAmong(parts) {
    var list = arr(parts).filter(function (p) { return p && norm(p.text); }), out = [], i, j, a, b;
    function anchor(x, y) { return (x.role === "head" && y.role === "simLabel") || (x.role === "simLabel" && y.role === "head"); }
    for (i = 0; i < list.length; i++) for (j = i + 1; j < list.length; j++) {
      a = list[i]; b = list[j];
      if (a.group === b.group || anchor(a, b)) continue;
      if (a.set && a.set === b.set) {
        /* 같은 목록 안: 글자가 똑같은 항목만 */
        if (a.role === b.role && norm(a.text) === norm(b.text)) out.push({ kind: "same", a: a, b: b, score: 1 });
        continue;
      }
      /* 그림 속 단계 설명과 옆 글: 낱말만 조금 바꾼 것도 같은 말이다(준비물·역할 / 준비물과 역할) */
      var note = a.role === "simNote" ? a : b.role === "simNote" ? b : null, other = note === a ? b : a;
      if (sameText(a.text, b.text) || (note && other.role === "item" && addsNothing(note.text, [other.text])))
        out.push({ kind: "same", a: a, b: b, score: Math.round(similarity(a.text, b.text) * 100) / 100 });
    }
    /* 그림 설명은 다른 글의 낱말만 늘어놓았으면 새 정보가 없다(핵심 줄은 한 문장이 통째로 되풀이될 때만 — 위 same) */
    list.forEach(function (p) {
      if (p.role !== "caption" || out.some(function (r) { return r.a === p || r.b === p; })) return;
      var others = list.filter(function (q) { return q !== p; }).map(function (q) { return q.text; });
      if (addsNothing(p.text, others)) out.push({ kind: "covered", a: p, b: null, score: Math.round(coverage(p.text, others) * 100) / 100 });
    });
    return out;
  }
  function findRepeats(s) { return repeatsAmong(partsOf(s)); }

  /* ---------- 화면에 둘 한 줄 ---------- */
  /* 문장 끝 찾기: 따옴표 짝이 닫힌 바깥의 . ! ? 。만 끝으로 본다(서버 글 줄이기도 DeckCompose.sentenceEnds를 쓴다).
     "와! 정말요?" 같은 따옴표 안 부호는 끝이 아니다. 단 따옴표가 문장 첫머리에서 열려 부호 바로 뒤에서 닫히면(문장 전체가 인용) 끝이다.
     돌려주는 값: 자를 자리(부호와 바로 뒤 닫는 따옴표·괄호까지 넣은 끝 위치)의 목록. 따옴표 짝이 끝내 안 맞으면 따옴표를 무시한다 */
  var OPEN_Q = "“‘「『", CLOSE_Q = "”’」』", TERMS = ".!?。", CLOSERS = "\"')]" + CLOSE_Q;
  function isBreak(ch) { return !ch || /\s/.test(ch); }
  function isWordChar(ch) { return !!ch && /[0-9A-Za-z가-힣]/.test(ch); }
  /* 따옴표 한 글자의 몫: +1 열기 · -1 닫기 · 0 따옴표 아님(낱말 사이 아포스트로피 포함) */
  function quoteStep(t, i, depth) {
    var ch = t.charAt(i);
    if (OPEN_Q.indexOf(ch) >= 0) return 1;
    if (CLOSE_Q.indexOf(ch) >= 0) return -1;
    if (ch !== '"' && ch !== "'") return 0;
    if (ch === "'" && isWordChar(t.charAt(i - 1)) && isWordChar(t.charAt(i + 1))) return 0;
    return depth > 0 ? -1 : 1;
  }
  function plainEnds(t) {
    var ends = [], re = /[.!?。][\"')\]”’」』]?(?=\s|$)/g, m;
    while ((m = re.exec(t))) ends.push(m.index + m[0].length);
    return ends;
  }
  function sentenceEnds(text) {
    var t = str(text), ends = [], depth = 0, openAt = 0, last = 0, i, j, step;
    for (i = 0; i < t.length; i++) {
      step = quoteStep(t, i, depth);
      if (step) { if (depth === 0) openAt = i; depth = Math.max(0, depth + step); continue; }
      if (TERMS.indexOf(t.charAt(i)) < 0) continue;
      j = i + 1;
      if (j < t.length && CLOSERS.indexOf(t.charAt(j)) >= 0) j++;
      if (!isBreak(t.charAt(j))) continue;
      if (depth > 0) {
        var wholeQuote = depth === 1 && j > i + 1 && quoteStep(t, i + 1, depth) < 0 && !t.slice(last, openAt).trim();
        if (!wholeQuote) continue;
        depth = 0;
      }
      ends.push(j); last = j; i = j - 1;
    }
    return depth === 0 ? ends : plainEnds(t);
  }
  /* 글을 max 자 안쪽의 한 줄로: 첫 문장이 들어가면 첫 문장, 아니면 낱말 경계에서 끊고 말줄임표 */
  function oneLine(text, max) {
    var t = str(text).replace(/\s+/g, " ").trim();
    if (!t) return "";
    var ends = sentenceEnds(t), first = ends.length ? t.slice(0, ends[0]) : t;
    if (first.length <= max) return first;
    var head = first.slice(0, max - 1), cut = Math.max(head.lastIndexOf(", "), head.lastIndexOf(" "));
    if (cut < max * 0.5) cut = head.length;
    return head.slice(0, cut).replace(/[,，·\s]+$/, "") + "…";
  }
  /* 확인 문제의 해설을 화면 한 줄과 나머지로 나눈다.
     '정답 ③ 답사: …'처럼 정답 번호·보기 글로 시작하는 머리는 뗀다(정답은 보기 자리에 표시되므로 되풀이).
     돌려주는 값 { line: 화면 한 줄, more: 화면에 다 싣지 못했는가 } */
  function explainLine(explain, options, answer, max) {
    var full = str(explain).replace(/\s+/g, " ").trim();
    if (!full) return { line: "", more: false };
    var marks = "①②③④⑤", ans = +answer, opt = plain(arr(options)[ans]);
    var t = full.replace(/^정답\s*(?:은|는)?\s*(?:[①②③④⑤1-5]\s*번?\s*[:：.)]?|[:：])\s*/, "");
    if (marks[ans] && t.indexOf(marks[ans]) === 0) t = t.slice(1).replace(/^\s*번?\s*[:：.)]?\s*/, "");
    if (opt && plain(t).indexOf(opt) === 0) { var rest = t.slice(t.indexOf(opt) + opt.length); if (/^\s*[:：]/.test(rest)) t = rest.replace(/^\s*[:：]\s*/, ""); }
    var line = oneLine(t, max || EXPLAIN_CHARS);
    return { line: line, more: norm(line) !== norm(full) };
  }

  /* ---------- 의도와 주 표현 ---------- */
  function hasSim(s) { var im = s && s.image; return !!(im && typeof im === "object" && im.sim && typeof im.sim === "object" && im.sim.kind); }
  function hasPhoto(s) { var im = s && s.image; return !!(im && typeof im === "object" && im.src); }
  /* 장면의 의도: 적힌 값이 있으면 그 값, 없으면 종류·그림에서 짐작 */
  function intentOf(s) {
    if (!s || typeof s !== "object") return "설명";
    if (INTENTS.indexOf(s.intent) >= 0) return s.intent;
    if (INTENT_BY_TYPE[s.type]) return INTENT_BY_TYPE[s.type];
    if (hasSim(s) && simSteps(s.image.sim).length) return "순서";
    return "설명";
  }
  /* 이 장면의 주 표현: "pic" 그림이 메시지를 싣는다(그림을 크게) · "text" 글이 싣는다 · "" 정하지 않음.
     - 글 목록이 비고 그림만 있으면 그림
     - 순서·자료 의도에 움직이는 그림이 있으면 그림(구조·변화는 그림이, 자세한 말은 글이 맡는다)
     - 자료 의도에 사진이 있으면 그림(사진이 읽을 자료) */
  function mainOf(s) {
    if (!s || typeof s !== "object") return "";
    var spec = listSpec(s), n = spec ? arr(s[spec.f]).length : 0, intent = intentOf(s);
    if (!hasSim(s) && !hasPhoto(s)) return "";
    if (s.type === "image") return "pic";
    if (spec && !n) return "pic";
    if (hasSim(s) && (intent === "순서" || intent === "자료")) return "pic";
    if (hasPhoto(s) && intent === "자료") return "pic";
    return "text";
  }

  var API = {
    INTENTS: INTENTS, SAME: SAME, COVER: COVER, NEAR: NEAR, SHORT_CHARS: SHORT_CHARS, EXPLAIN_CHARS: EXPLAIN_CHARS, LISTS: LISTS,
    plain: plain, norm: norm, similarity: similarity, sameText: sameText, nearText: nearText, isPlaceholder: isPlaceholder, coverage: coverage, addsNothing: addsNothing,
    simSteps: simSteps, simStepsText: simStepsText, listSpec: listSpec, partsOf: partsOf, repeatsAmong: repeatsAmong, findRepeats: findRepeats,
    sentenceEnds: sentenceEnds, oneLine: oneLine, explainLine: explainLine, intentOf: intentOf, mainOf: mainOf
  };
  if (typeof module !== "undefined" && module.exports) module.exports = API;
  else g.DeckCompose = API;
})(typeof window !== "undefined" ? window : globalThis);

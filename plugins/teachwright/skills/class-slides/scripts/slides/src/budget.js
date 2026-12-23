/* 장면별 글 양 한도 검사 (validate 의 알림). Teachpod server/deck-budget.js 의 한도 규칙을 옮겼다.
   Teachpod 는 넘친 글을 화면에서 줄이고 전체를 메모로 옮기거나 "(계속)" 장면으로 나눴다. 여기서는 덱을 바꾸지 않는다(자동 절단 없음):
   어느 칸이 몇 자·몇 개 넘쳤는지와 고치는 법("(계속) 장면으로 나누기", "전체 문장은 notes 로 옮기기")만 알린다.
   숫자는 모두 engine/design-rules.js(DeckRules) 한 곳에서 읽는다. 규칙 설명은 docs/authoring.md 8절, docs/design-rules.md. */
import { loadEngine } from "./engine.js";

const arr = (v) => (Array.isArray(v) ? v : []);
const str = (v) => (v == null ? "" : String(v));
const isObj = (v) => !!v && typeof v === "object" && !Array.isArray(v);
/* 화면에 보이는 글자 수: 강조 표기(** ==)와 띄어쓰기는 세지 않는다 */
const vlen = (s) => [...str(s).replace(/\*\*|==|\s/g, "")].length;
/* 한 줄 글 칸 길이: 띄어쓰기는 세고 강조 표기만 뺀다 */
const llen = (s) => [...str(s).replace(/\*\*|==/g, "")].length;

/* 목록 하나를 가진 장면: f 목록 칸, fields 항목의 글 칸(비면 항목 자체가 글) */
const LIST = {
  content: { f: "items", fields: [] }, think: { f: "items", fields: [] }, activity: { f: "steps", fields: [] }, summary: { f: "points", fields: [] },
  flow: { f: "steps", fields: [["t", "설명"]] }, cards: { f: "cards", fields: [["t", "설명"]] }, timeline: { f: "rows", fields: [["text", "내용"]] },
  vocab: { f: "words", fields: [["mean", "뜻"], ["ex", "예문"]] }, order: { f: "items", fields: [["t", "내용"]] }, numbers: { f: "nums", fields: [["t", "설명"]] },
  kinetic: { f: "lines", fields: [] }, solve: { f: "steps", fields: [] }, quiz: { f: "options", fields: [] }
};
/* 항목이 한도보다 적으면 항목당 글자를 늘려 준다(하나 적을 때마다 +40%, 많아도 2배) — deck-budget.js SCALE_* 와 같다 */
const SCALE_TYPES = ["content", "timeline", "think", "activity", "summary", "order", "flow"];
const SCALE_STEP = 0.4, SCALE_MAX = 2;
const CARD_BACK_CHARS = 70;
/* 발표 덱에서 더 짧게 쓰는 글 목록 장면 */
const TALK_LIST_TYPES = ["content", "timeline", "cards", "compare", "flow", "image", "vocab", "think", "activity", "summary"];
/* 장면 글자 수 상한에서 빼는 종류(종류별 한도를 따른다) */
const CAP_EXEMPT = ["source", "table", "lab", "sentence", "free", "cover", "section", "finale", "kinetic", "chart", "map"];
/* 화면 글자 수에 넣지 않는 칸: 메모·근거·설정·눌러야 보이는 글(답·해설·카드 뒷면) */
const UNSEEN = new Set(["id", "type", "notes", "src", "anim", "look", "lay", "cat", "reveal", "appendix", "style", "trans", "back", "a", "explain", "answer", "url", "kind", "chartType", "ch", "sec", "start", "hl", "intent", "map", "sim"]);

const MOVE = "전체 문장은 notes 로 옮기고 화면에는 핵심어만 남기세요";
const SPLIT = "넘는 항목은 같은 종류의 이어지는 장면(제목 끝에 \"(계속)\")으로 나누세요";

function rules() { return loadEngine().DeckRules; }

/** 디자인 id → 한도 단계: "low"(저학년 fm-low-*, 글자 13% 큼) · "upper"(고학년 fm-upper-*) · "" */
export function tierOf(design) {
  const id = str(design);
  return /^fm-low-/.test(id) ? "low" : /^fm-upper-/.test(id) ? "upper" : "";
}
function cutOf(tier, type) {
  const R = rules();
  const base = tier === "low" ? R.TIGHT : tier === "upper" ? R.MID : null;
  if (!base) return null;
  return { ...base, ...((base.types || {})[type] || {}) };
}
export function hasPic(s) {
  if (s && s.type === "image") return true;
  const im = s && s.image;
  return isObj(im) && !!(im.src || im.sim || im.map);
}
const hasQuestion = (s) => isObj(s && s.question) && !!(s.question.q || s.question.a);

/** 장면 종류·그림·발문·한도 단계·덱 종류에 따른 { items, chars, soft } (표에 없으면 null). deck-budget.js limitsOf 와 같다 */
export function limitsOf(type, pic, question, tier, talk) {
  const R = rules(), b = R.BUDGET[type];
  if (!b) return null;
  const pair = pic && b.pic ? b.pic : (b.none || b.pic);
  const n = question && b.picQ ? Math.min(pair[0], b.picQ) : pair[0];
  const cut = cutOf(tier, type);
  const base = cut ? { items: Math.max(Math.min(2, n), n - cut.items), chars: Math.floor(pair[1] * cut.chars), soft: !!b.soft } : { items: n, chars: pair[1], soft: !!b.soft };
  if (!talk || base.soft || !TALK_LIST_TYPES.includes(type)) return base;
  return { items: Math.min(base.items, R.PROFILE.talk.items), chars: base.chars ? Math.min(base.chars, R.PROFILE.talk.itemChars) : base.chars, soft: false };
}

/** 화면에 보이는 글자 수(바닥글·근거 줄·메모·눌러야 보이는 글 제외) */
export function visibleChars(s) {
  let n = 0;
  (function walk(v, key) {
    if (UNSEEN.has(key)) return;
    if (typeof v === "string") { n += vlen(v); return; }
    if (Array.isArray(v)) { v.forEach((x) => walk(x, "")); return; }
    if (!isObj(v)) return;
    if (key === "image") { walk(v.caption, "caption"); return; }
    Object.keys(v).forEach((k) => walk(v[k], k));
  })(s, "");
  return n;
}

/* 목록 장면: 개수와 항목 글자 */
function listCheck(s, spec, lim, w) {
  const items = arr(s[spec.f]);
  if (!items.length) return;
  if (items.length > lim.items) w(spec.f + "가 " + items.length + "개입니다(한도 " + lim.items + "개). " + SPLIT + ".");
  if (lim.soft || !lim.chars) return;
  const scale = SCALE_TYPES.includes(s.type) && items.length < lim.items ? Math.min(SCALE_MAX, 1 + SCALE_STEP * (lim.items - items.length)) : 1;
  const max = Math.floor(lim.chars * scale);
  items.forEach((it, i) => {
    if (!spec.fields.length) { if (typeof it === "string" && llen(it) > max) w(spec.f + "[" + i + "] 글이 " + llen(it) + "자입니다(한도 " + max + "자, " + (llen(it) - max) + "자 넘침). " + MOVE + "."); return; }
    if (!isObj(it)) return;
    spec.fields.forEach(([k, name]) => { const v = it[k]; if (typeof v === "string" && llen(v) > max) w(spec.f + "[" + i + "]." + k + "(" + name + ")가 " + llen(v) + "자입니다(한도 " + max + "자, " + (llen(v) - max) + "자 넘침). " + MOVE + "."); });
    if (s.type === "cards" && typeof it.back === "string" && llen(it.back) > CARD_BACK_CHARS) w("cards[" + i + "].back(뒷면)이 " + llen(it.back) + "자입니다(한도 " + CARD_BACK_CHARS + "자). 긴 설명은 notes 로 옮기세요.");
  });
}
function compareCheck(s, lim, w) {
  ["left", "right"].forEach((k) => {
    const items = arr(isObj(s[k]) ? s[k].items : null);
    if (items.length > lim.items) w(k + ".items가 " + items.length + "개입니다(한도 " + lim.items + "개). 두 쪽을 같은 자리끼리 나눠 이어지는 compare 장면으로 옮기세요.");
    items.forEach((t, i) => { if (typeof t === "string" && llen(t) > lim.chars) w(k + ".items[" + i + "]가 " + llen(t) + "자입니다(한도 " + lim.chars + "자). " + MOVE + "."); });
  });
}
function tableCheck(s, tier, w) {
  const R = rules(), T = R.TABLE, cut = cutOf(tier, "table"), less = cut ? cut.rows || 0 : 0;
  const rows = arr(s.rows), cols = Math.min(5, Math.max(2, arr(s.cols).length || 2));
  const maxRows = (str(s.key) ? T.rowsWithBand : T.rows) - less;
  if (rows.length > maxRows) w("rows가 " + rows.length + "행입니다(한도 " + maxRows + "행" + (str(s.key) ? ", key가 있을 때" : "") + "). 머리 줄(cols)을 되풀이한 이어지는 table 장면으로 나누세요.");
  const wide = rows.length <= T.wideRows - less;
  const f = cut ? (wide ? cut.wideChars || cut.chars : cut.chars) : 1;
  const max = Math.floor((wide ? T.wide : T.narrow)[cols] * f);
  rows.forEach((r, i) => arr(r).forEach((c, j) => { if (typeof c === "string" && llen(c) > max) w("rows[" + i + "][" + j + "] 칸이 " + llen(c) + "자입니다(" + cols + "열 표 한도 " + max + "자). 칸에는 핵심어만 두고 설명은 notes 로 옮기세요."); }));
}
function sourceCheck(s, lim, w) {
  const O = rules().OTHER_LIMITS, key = !!str(s.key);
  const text = isObj(s.source) ? str(s.source.text) : "";
  const maxText = key ? O.sourceTextMaxWithKey : O.sourceTextMax;
  if (llen(text) > maxText) w("source.text(원문)가 " + llen(text) + "자입니다(한도 " + maxText + "자" + (key ? ", key가 있을 때" : "") + "). 원문을 문장 끝에서 끊어 두 장면으로 나누거나 나머지를 notes 로 옮기세요.");
  const marks = arr(s.marks), maxMarks = key || llen(text) > O.sourceLongText ? O.sourceMarksWhenLong : lim.items;
  if (marks.length > maxMarks) w("marks가 " + marks.length + "개입니다(한도 " + maxMarks + "개). 넘는 풀이는 notes 로 옮기세요.");
  marks.forEach((m, i) => { if (isObj(m) && llen(m.note) > lim.chars) w("marks[" + i + "].note가 " + llen(m.note) + "자입니다(한도 " + lim.chars + "자). " + MOVE + "."); });
  const qs = arr(s.questions), maxQ = key ? O.sourceQuestionsWithKey : O.sourceQuestions;
  if (qs.length > maxQ) w("questions가 " + qs.length + "개입니다(한도 " + maxQ + "개). 넘는 질문은 notes 의 [발문] 줄로 옮기세요.");
}
function otherCheck(s, lim, ctx, w) {
  const O = rules().OTHER_LIMITS;
  if (s.type === "image" && lim) {
    const boxes = arr(s.boxes);
    if (boxes.length > lim.items) w("boxes가 " + boxes.length + "개입니다(한도 " + lim.items + "개). 넘는 상자는 notes 로 옮기세요.");
    boxes.forEach((b, i) => { if (isObj(b) && llen(b.t) > lim.chars) w("boxes[" + i + "].t가 " + llen(b.t) + "자입니다(한도 " + lim.chars + "자). " + MOVE + "."); });
  }
  if (s.type === "options" && lim) arr(s.columns).forEach((c, i) => arr(isObj(c) ? c.points : null).forEach((p, j) => { if (llen(p) > lim.chars) w("columns[" + i + "].points[" + j + "]가 " + llen(p) + "자입니다(한도 " + lim.chars + "자). " + MOVE + "."); }));
  if (s.type === "lab") {
    if (arr(s.rows).length > O.labRows) w("rows(결과표)가 " + arr(s.rows).length + "행입니다(한도 " + O.labRows + "행). 넘는 조건은 다음 장면으로 나누세요.");
    if (str(s.safety) && arr(s.steps).length > O.labStepsWithBand) w("safety(안전 수칙)가 있으면 steps는 " + O.labStepsWithBand + "개까지입니다(지금 " + arr(s.steps).length + "개). 과정을 나누거나 안전 수칙을 notes 로 옮기세요.");
  }
  if (s.type === "ask") Object.keys(O.ask).forEach((k) => { if (llen(s[k]) > O.ask[k]) w(k + "가 " + llen(s[k]) + "자입니다(한도 " + O.ask[k] + "자). 자세한 조건은 notes 로 옮기세요."); });
  if (s.type === "cover" && arr(s.tags).length > O.coverTags) w("tags가 " + arr(s.tags).length + "개입니다(한도 " + O.coverTags + "개). 나머지는 notes 로 옮기세요.");
  if (s.type === "quiz" && llen(s.explain) > O.explainChars) w("explain(해설)이 " + llen(s.explain) + "자입니다(화면 한 줄 " + O.explainChars + "자). 정답 근거 한 줄만 두고 보기마다 틀린 까닭은 notes 의 [해설] 줄로 옮기세요.");
  if (s.type === "map" && isObj(s.map)) mapCheck(s, ctx, w);
}
/* 지도 장면 옆 목록: 줄 수·한 줄 글자·위치 수 (deck-budget.js mapSlide 와 같은 계산) */
function mapCheck(s, ctx, w) {
  const MAP = rules().OTHER_LIMITS.map, m = s.map, cut = cutOf(ctx.tier, "map");
  const key = str(s.key) ? 1 : 0, q = hasQuestion(s) ? 1 : 0;
  const maxRows = Math.max(2, MAP.rows - key - q - (cut ? cut.items : 0));
  const maxText = cut ? Math.floor(MAP.text * cut.chars) : MAP.text;
  const maxPoints = Math.max(4, MAP.points - MAP.pointsLess * (key + q + (cut && cut.items ? 1 : 0)));
  if (arr(m.points).length > maxPoints) w("map.points가 " + arr(m.points).length + "곳입니다(한도 " + maxPoints + "곳" + (key || q ? ", key·question이 있을 때" : "") + "). 지도를 두 장면으로 나누세요.");
  if (arr(m.routes).length > MAP.routes) w("map.routes가 " + arr(m.routes).length + "개입니다(한도 " + MAP.routes + "개). 지도를 두 장면으로 나누세요.");
  const texts = [];
  ["regions", "points", "routes"].forEach((k) => arr(m[k]).forEach((e, i) => { if (isObj(e) && str(e.text)) texts.push(["map." + k + "[" + i + "].text", str(e.text)]); }));
  if (texts.length > maxRows) w("지도 옆 목록(text가 있는 요소)이 " + texts.length + "줄입니다(한도 " + maxRows + "줄" + (key || q ? ", key·question이 있을 때" : "") + "). 단계마다 한 요소에만 text를 적고 나머지 설명은 notes 로 옮기세요.");
  texts.forEach(([p, t]) => { if (llen(t) > maxText) w(p + "가 " + llen(t) + "자입니다(한도 " + maxText + "자). 날짜와 일어난 일만 남기고 나머지는 notes 로 옮기세요."); });
  arr(m.points).forEach((e, i) => { if (isObj(e) && typeof e.label === "string" && llen(e.label) > MAP.label) w("map.points[" + i + "].label이 " + llen(e.label) + "자입니다(이름표 " + MAP.label + "자). name 에 지명, 긴 설명은 text·notes 로 옮기세요."); });
}

/* 확인 문항(quiz)의 유형. 참·거짓 → 틀린 말 찾기 → 하나 고르기 순으로 본다 */
const TRUE_FALSE = /^(참|거짓|맞다|틀리다|옳다|그르다|[OX○×])(?![가-힣A-Za-z])/;
const FIND_WRONG = /틀린|잘못|(옳|맞|알맞|바르|적절하)지 않은|아닌 것/;
function quizKind(s) {
  const options = arr(s.options).map(str);
  if (options.length && options.every((o) => TRUE_FALSE.test(o.trim()))) return "참·거짓";
  return FIND_WRONG.test(str(s.q)) ? "틀린 말 찾기" : "하나 고르기";
}
const MIN_QUIZ_TO_MIX = 2;
function quizWarnings(slides) {
  const quizzes = slides.filter((s) => isObj(s) && s.type === "quiz");
  if (quizzes.length < MIN_QUIZ_TO_MIX || quizzes.some((s) => quizKind(s) !== "하나 고르기")) return [];
  return ["확인 문항(quiz) " + quizzes.length + "개가 모두 하나 고르기입니다. 하나는 참·거짓 + 근거나 틀린 말 찾기로 바꾸세요."];
}

/* 초등 수업의 설명 장: 항목 3개 이하 (class-slides 스킬의 학교급별 기준) */
const ELEMENTARY = /초등|초\s?[1-6](?!\d)/;
const ELEMENTARY_ITEMS = 3;
const EXPLAIN_LISTS = { content: "items", cards: "cards", timeline: "rows", flow: "steps", table: "rows", order: "items", numbers: "nums" };
const EXPLAIN_INTENTS = ["설명", "비교", "순서"];
function elementaryWarnings(deck, slides) {
  const cover = slides.find((s) => isObj(s) && s.type === "cover") || {};
  if (![deck.title, deck.short, cover.kicker, cover.subtitle].some((t) => ELEMENTARY.test(str(t)))) return [];
  return slides.flatMap((s, i) => {
    const key = isObj(s) && EXPLAIN_INTENTS.includes(str(s.intent)) ? EXPLAIN_LISTS[s.type] : "";
    const n = key ? arr(s[key]).length : 0;
    return n > ELEMENTARY_ITEMS ? [(i + 1) + "번째 장면(" + s.type + "): 초등 설명 장의 " + key + "가 " + n + "개입니다(" + ELEMENTARY_ITEMS + "개까지). 3개씩 묶어 장을 나누거나 그림으로 보이세요."] : [];
  });
}

/**
 * 수업 덱 전체를 보는 알림: 확인 문항의 유형, 초등 설명 장의 항목 수.
 * @param {object} deck 덱
 * @returns {string[]}
 */
export function lessonWarnings(deck) {
  if (deck.kind === "talk") return [];
  const slides = arr(deck.slides);
  return [...quizWarnings(slides), ...elementaryWarnings(deck, slides)];
}

/**
 * 장면 하나의 글 양 알림. 덱을 바꾸지 않는다.
 * @param {object} s 장면
 * @param {{kind?:string, tier?:string}} ctx kind "talk"이면 발표 한도, tier "low"|"upper"이면 학년 양식 한도
 * @returns {string[]}
 */
export function budgetWarnings(s, ctx = {}) {
  const R = rules(), out = [], w = (m) => out.push(m);
  const talk = ctx.kind === "talk";
  const lim = limitsOf(s.type, hasPic(s), hasQuestion(s), ctx.tier, talk);
  if (LIST[s.type] && lim) listCheck(s, LIST[s.type], lim, w);
  else if (s.type === "compare" && lim) compareCheck(s, lim, w);
  else if (s.type === "table") tableCheck(s, ctx.tier, w);
  else if (s.type === "source" && lim) sourceCheck(s, lim, w);
  otherCheck(s, lim, ctx, w);
  const O = R.OTHER_LIMITS;
  const ans = (q, p) => { if (isObj(q) && llen(q.a) > O.answerCharsMax) w(p + ".a(예상 답)가 " + llen(q.a) + "자입니다(한도 " + O.answerCharsMax + "자, " + O.answerChars + "자 안팎 권장). 긴 답은 notes 의 [발문] 줄로 옮기세요."); };
  ans(s.question, "question");
  arr(s.questions).forEach((q, i) => ans(q, "questions[" + i + "]"));
  if (!CAP_EXEMPT.includes(s.type)) {
    const P = talk ? R.PROFILE.talk : R.PROFILE.lesson, n = visibleChars(s);
    if (n > P.charsMax) w("화면에 보이는 글이 " + n + "자입니다(" + P.name + " 상한 " + P.charsMax + "자, 권장 " + P.charsRec + "자). 장면을 나누거나 설명 문장을 notes 로 옮기세요.");
  }
  return out;
}

/* 덱 JSON 검사. 사람이 읽을 수 있는 한국어 오류(errors)와 알림(warnings)을 돌려준다.
   errors: 그리면 장면이 깨지거나 비는 문제 → render 가 멈춘다.
   warnings: 그려지지만 고치면 좋은 것(글 양 한도, 인터넷이 필요한 자료 등).
   형식은 docs/schema.md (Teachpod server/prompt.js 의 장면 형식과 cleanKind 한도를 옮겼다). */
import { isDesign, suggestDesigns } from "./designs.js";

export const TYPES = ["cover", "goals", "question", "section", "content", "timeline", "cards", "compare", "flow", "image", "embed", "numbers",
  "quiz", "order", "think", "activity", "summary", "finale", "table", "options", "chart", "source", "vocab", "kinetic", "solve", "lab", "ask", "free", "sentence"];
/* v0.1에서 그리지 않는 장면 종류 */
export const UNSUPPORTED = { map: "지도(map) 장면은 이 버전에서 그리지 않습니다. image 장면이나 free 장면으로 바꾸세요." };
export const INTENTS = ["설명", "순서", "비교", "확인", "활동", "질문", "자료", "정리", "표지"];
const CATS = ["지식·이해", "과정·기능", "가치·태도"];
const TRANS = ["slide", "fade", "zoom", "push", "morph", "none"];
const KT = ["rise", "pop", "type", "stamp"];
const PIC_FX = ["fade", "zoom", "left", "right", "rise", "wipe", "blur", "pop"];
const SOURCE_KINDS = ["사료", "지문", "기사", "통계", "본문", "대화문", "작품", "예문"];
const FREE_KINDS = ["text", "pic", "cards", "diagram", "quiz", "steps", "strip", "sim", "map", "gallery", "choice", "sources", "lanes", "quiz2", "people"];
const SIM_KINDS = ["cycle", "process", "route", "graph", "bars", "numberline", "balance", "particles", "circuit", "wave", "orbit", "diffusion", "watercycle"];
/* 시네마틱 칸 (이 버전에서는 무시) */
const CINE_KEYS = ["scene", "focus", "until", "picMood", "blurText", "quiet", "dur"];
export const LIMITS = { title: 28, key: 28, src: 40 };

const isObj = (v) => !!v && typeof v === "object" && !Array.isArray(v);
const isStr = (v) => typeof v === "string";
const nonEmpty = (v) => isStr(v) && v.trim() !== "";
const len = (s) => [...String(s || "")].length;

/* 장면 종류마다: 꼭 있어야 할 칸 검사(errors)와 한도 알림(warnings) */
const RULES = {
  cover: (s, e) => { need(s, "title", e); },
  goals: (s, e, w) => { need(s, "title", e); list(s, "items", e, { min: 1, str: true }); if (Array.isArray(s.items) && s.items.length > 2) w("학습 목표는 2개 이내를 권합니다."); },
  question: (s, e) => { need(s, "title", e); },
  section: (s, e) => { need(s, "title", e); },
  content: (s, e, w) => { need(s, "title", e); if (s.items != null) list(s, "items", e, { str: true }); if (Array.isArray(s.items) && s.items.length > 4) w("items는 4개 이내를 권합니다(넘치면 글이 줄어듭니다)."); },
  timeline: (s, e) => { need(s, "title", e); list(s, "rows", e, { min: 1, max: 6, fields: ["date", "text"] }); },
  cards: (s, e) => { need(s, "title", e); list(s, "cards", e, { min: 1, max: 6, fields: ["h"] }); },
  compare: (s, e) => {
    need(s, "title", e);
    ["left", "right"].forEach((k) => { if (!isObj(s[k])) e(k + "{h, items[]}가 필요합니다."); else if (!Array.isArray(s[k].items)) e(k + ".items는 배열이어야 합니다."); });
  },
  flow: (s, e) => { need(s, "title", e); list(s, "steps", e, { min: 2, max: 6, fields: ["h"] }); },
  image: (s, e) => { need(s, "title", e); if (!isObj(s.image)) e("image{src 또는 sim, alt, caption}가 필요합니다."); },
  embed: (s, e, w) => { need(s, "title", e); if (s.url != null && s.url !== "" && !/^https?:\/\//.test(String(s.url))) e("url은 http:// 또는 https:// 로 시작해야 합니다."); },
  numbers: (s, e) => { need(s, "title", e); list(s, "nums", e, { min: 1, max: 4, fields: ["v"] }); },
  quiz: (s, e) => {
    need(s, "q", e); list(s, "options", e, { min: 2, max: 5, str: true });
    if (Array.isArray(s.options) && !(Number.isInteger(s.answer) && s.answer >= 0 && s.answer < s.options.length)) e("answer는 정답 보기 번호(0부터 " + (s.options.length - 1) + "까지 정수)여야 합니다.");
  },
  order: (s, e) => { need(s, "title", e); list(s, "items", e, { min: 2, max: 6, fields: ["t"] }); },
  think: (s, e) => { need(s, "title", e); list(s, "items", e, { min: 1, max: 4, str: true }); },
  activity: (s, e) => { need(s, "title", e); list(s, "steps", e, { min: 1, max: 5, str: true }); },
  summary: (s, e) => { need(s, "title", e); list(s, "points", e, { min: 1, max: 4, str: true }); },
  finale: (s, e) => { if (!nonEmpty(s.title) && !nonEmpty(s.message)) e("title이나 message 가운데 하나는 있어야 합니다."); },
  table: (s, e) => {
    need(s, "title", e); list(s, "cols", e, { min: 2, max: 5, str: true }); list(s, "rows", e, { min: 1, max: 8 });
    if (Array.isArray(s.rows)) s.rows.forEach((r, i) => { if (!Array.isArray(r)) e("rows[" + i + "]는 칸 배열이어야 합니다."); else if (Array.isArray(s.cols) && r.length > s.cols.length) e("rows[" + i + "]의 칸 수(" + r.length + ")가 열 수(" + s.cols.length + ")보다 많습니다."); });
  },
  options: (s, e) => { need(s, "title", e); list(s, "columns", e, { min: 2, max: 3, fields: ["h"] }); },
  chart: (s, e) => {
    need(s, "title", e); list(s, "data", e, { min: 2, max: 8, fields: ["label"] });
    if (s.chartType != null && !["bar", "line", "stack"].includes(s.chartType)) e("chartType은 \"bar\"|\"line\"|\"stack\" 가운데 하나여야 합니다.");
    if (Array.isArray(s.data)) s.data.forEach((d, i) => { if (isObj(d) && !Number.isFinite(Number(d.value))) e("data[" + i + "].value는 숫자여야 합니다."); });
  },
  source: (s, e) => {
    need(s, "title", e);
    if (!isObj(s.source) || !nonEmpty(s.source.text)) e("source{text, from, kind}가 필요합니다(text는 원문).");
    else if (s.source.kind != null && !SOURCE_KINDS.includes(s.source.kind)) e("source.kind는 " + SOURCE_KINDS.join("|") + " 가운데 하나여야 합니다.");
    if (s.marks != null) list(s, "marks", e, { max: 5, fields: ["phrase"] });
    if (isObj(s.source) && Array.isArray(s.marks)) s.marks.forEach((m, i) => { if (isObj(m) && nonEmpty(m.phrase) && !String(s.source.text).includes(m.phrase)) e("marks[" + i + "].phrase \"" + m.phrase + "\"가 원문에 없습니다(원문 글자 그대로 써야 밑줄이 그어집니다)."); });
  },
  vocab: (s, e) => { need(s, "title", e); list(s, "words", e, { min: 1, max: 5, fields: ["w", "mean"] }); },
  kinetic: (s, e) => { list(s, "lines", e, { min: 1, max: 5, str: true }); if (s.style != null && !KT.includes(s.style)) e("style은 " + KT.join("|") + " 가운데 하나여야 합니다."); },
  solve: (s, e) => { need(s, "title", e); need(s, "problem", e); list(s, "steps", e, { min: 1, max: 6, fields: ["m"] }); },
  lab: (s, e) => { need(s, "title", e); list(s, "steps", e, { min: 1, max: 5, str: true }); if (s.cols != null) list(s, "cols", e, { max: 4, str: true }); },
  ask: (s, e) => { need(s, "title", e); need(s, "what", e); },
  sentence: (s, e) => {
    need(s, "title", e); list(s, "chunks", e, { min: 1, max: 20 });
    if (Array.isArray(s.chunks)) s.chunks.forEach((c, i) => { if (!Array.isArray(c) || !isStr(c[0])) e("chunks[" + i + "]는 [\"끊어 읽는 말\", 성분] 꼴이어야 합니다."); else if (c[1] != null && !["S", "V", "O", "C", "M"].includes(c[1])) e("chunks[" + i + "]의 성분은 \"S\"|\"V\"|\"O\"|\"C\"|\"M\"|null 가운데 하나여야 합니다."); });
  },
  free: (s, e) => {
    need(s, "title", e); list(s, "blocks", e, { min: 1, max: 6 });
    if (!Array.isArray(s.blocks)) return;
    s.blocks.forEach((b, i) => {
      const p = "blocks[" + i + "]";
      if (!isObj(b)) { e(p + "는 객체여야 합니다."); return; }
      if (!FREE_KINDS.includes(b.kind)) { e(p + ".kind \"" + b.kind + "\"는 쓸 수 없습니다. " + FREE_KINDS.join("|") + " 가운데 하나여야 합니다."); return; }
      if (b.kind === "map") e(p + ": " + UNSUPPORTED.map);
      if (b.at != null) {
        const a = b.at;
        if (!isObj(a) || !Number.isInteger(a.c) || !Number.isInteger(a.w) || a.c < 1 || a.c > 12 || a.w < 1 || a.c + a.w - 1 > 12) e(p + ".at는 {c(1~12), w, r(1~4), h} 꼴이고 c+w-1이 12를 넘지 않아야 합니다.");
      }
      if (b.kind === "quiz" && (!Array.isArray(b.options) || !Number.isInteger(b.answer) || b.answer < 0 || b.answer >= b.options.length)) e(p + "(quiz): options[2~5]와 그 안의 정답 번호 answer(0부터)가 필요합니다.");
      if (b.kind === "sim") simCheck(b.sim, p + ".sim", e);
    });
  }
};

function need(s, k, e) { if (!nonEmpty(s[k])) e(k + " 칸(글)이 필요합니다."); }
function list(s, k, e, o = {}) {
  const v = s[k];
  if (!Array.isArray(v)) { e(k + "는 배열이어야 합니다" + (o.min ? " (" + o.min + "개 이상)" : "") + "."); return; }
  if (o.min && v.length < o.min) e(k + "가 " + o.min + "개 이상이어야 합니다 (지금 " + v.length + "개).");
  if (o.max && v.length > o.max) e(k + "가 " + o.max + "개를 넘습니다 (지금 " + v.length + "개). 장면을 나누세요.");
  v.forEach((x, i) => {
    if (o.str && !isStr(x)) e(k + "[" + i + "]는 글(문자열)이어야 합니다.");
    if (o.fields) {
      if (!isObj(x)) e(k + "[" + i + "]는 {" + o.fields.join(", ") + " …} 꼴의 객체여야 합니다.");
      else o.fields.forEach((f) => { if (x[f] == null || x[f] === "") e(k + "[" + i + "]." + f + " 칸이 비었습니다."); });
    }
  });
}
function simCheck(sim, p, e) {
  if (!isObj(sim)) { e(p + "는 {kind, cfg} 꼴이어야 합니다."); return; }
  if (!SIM_KINDS.includes(sim.kind)) e(p + ".kind \"" + sim.kind + "\"는 없는 움직이는 그림입니다. " + SIM_KINDS.join("|") + " 가운데 하나여야 합니다.");
  if (sim.cfg != null && !isObj(sim.cfg)) e(p + ".cfg는 객체여야 합니다.");
}

/* 모든 장면에 공통인 칸 */
function common(s, chapters, e, w) {
  if (s.ch != null && (!Number.isInteger(s.ch) || s.ch < 0 || (chapters && s.ch >= chapters))) e("ch(장 번호)는 0부터 " + ((chapters || 1) - 1) + "까지 정수여야 합니다.");
  if (s.sec != null && !(Number.isFinite(Number(s.sec)) && Number(s.sec) > 0)) e("sec(목표 시간)는 초 단위 양수여야 합니다.");
  if (s.cat != null && !CATS.includes(s.cat)) w("cat은 " + CATS.join("|") + " 가운데 하나를 씁니다.");
  if (s.intent != null && !INTENTS.includes(s.intent)) w("intent는 " + INTENTS.join("|") + " 가운데 하나를 씁니다(모르는 값은 무시됩니다).");
  if (s.trans != null && !TRANS.includes(s.trans)) e("trans는 " + TRANS.join("|") + " 가운데 하나여야 합니다.");
  if (s.reveal != null && typeof s.reveal !== "boolean") e("reveal은 true나 false여야 합니다.");
  if (s.notes != null && !isStr(s.notes)) e("notes(교사 메모)는 글이어야 합니다.");
  if (s.question != null && (!isObj(s.question) || !isStr(s.question.q))) e("question은 {q(발문), a(예상 답)} 꼴이어야 합니다.");
  if (s.image != null) {
    if (!isObj(s.image)) e("image는 {src, alt, caption} 또는 {sim} 꼴의 객체여야 합니다.");
    else {
      if (s.image.sim != null) simCheck(s.image.sim, "image.sim", e);
      if (s.image.map != null) e("image.map: " + UNSUPPORTED.map);
      if (s.image.src != null && !isStr(s.image.src)) e("image.src는 그림 파일 경로나 주소(글)여야 합니다.");
    }
  }
  if (s.anim != null) {
    if (!isObj(s.anim)) e("anim은 {kt, pic, picMove} 꼴이어야 합니다.");
    else {
      if (s.anim.kt != null && !KT.includes(s.anim.kt)) e("anim.kt는 " + KT.join("|") + " 가운데 하나여야 합니다.");
      if (s.anim.pic != null && !PIC_FX.includes(s.anim.pic)) e("anim.pic은 " + PIC_FX.join("|") + " 가운데 하나여야 합니다.");
      if (s.anim.picMove != null && s.anim.picMove !== "drift") e("anim.picMove는 \"drift\"만 쓸 수 있습니다.");
      if (CINE_KEYS.some((k) => s.anim[k] != null)) w("anim의 시네마틱 칸(" + CINE_KEYS.filter((k) => s.anim[k] != null).join(", ") + ")은 이 버전에서 무시됩니다.");
    }
  }
  if (isStr(s.title) && len(s.title) > LIMITS.title) w("제목이 " + len(s.title) + "자입니다(" + LIMITS.title + "자 이내 권장, 넘치면 글자가 작아집니다).");
  if (isStr(s.key) && len(s.key) > LIMITS.key) w("key가 " + len(s.key) + "자입니다(" + LIMITS.key + "자 이내 권장).");
  if (isStr(s.src) && len(s.src) > LIMITS.src) w("src(근거 줄)가 " + len(s.src) + "자입니다(" + LIMITS.src + "자 이내 권장).");
}

/**
 * @param {unknown} deck
 * @param {{design?:string}} [opts]
 * @returns {{ok:boolean, errors:string[], warnings:string[]}}
 */
export function validateDeck(deck, opts = {}) {
  const errors = [], warnings = [];
  if (!isObj(deck)) return { ok: false, errors: ["덱은 { \"title\": …, \"slides\": [ … ] } 꼴의 JSON 객체여야 합니다."], warnings };
  if (!nonEmpty(deck.title)) errors.push("덱: title(덱 제목)이 필요합니다.");
  if (deck.kind != null && !["lesson", "talk"].includes(deck.kind)) errors.push("덱: kind는 \"lesson\"(수업) 또는 \"talk\"(발표)여야 합니다.");
  let chapters = null;
  if (deck.chapters != null) {
    if (!Array.isArray(deck.chapters) || deck.chapters.some((c) => !isStr(c))) errors.push("덱: chapters는 장 이름(글)의 배열이어야 합니다.");
    else chapters = deck.chapters.length || null;
  }
  const design = opts.design || deck.theme;
  if (design != null && !isDesign(design)) errors.push("덱: 모르는 디자인 \"" + design + "\"입니다. 비슷한 것: " + suggestDesigns(design).join(", ") + " ('teachwright-slides designs'로 목록 보기)");
  if (!Array.isArray(deck.slides) || !deck.slides.length) {
    errors.push("덱: slides(장면 배열)가 비었거나 없습니다.");
    return { ok: false, errors, warnings };
  }
  deck.slides.forEach((s, i) => {
    const where = (i + 1) + "번째 장면" + (isObj(s) && isStr(s.type) ? "(" + s.type + ")" : "");
    const e = (m) => errors.push(where + ": " + m), w = (m) => warnings.push(where + ": " + m);
    if (!isObj(s)) { e("장면은 객체여야 합니다."); return; }
    if (UNSUPPORTED[s.type]) { e(UNSUPPORTED[s.type]); return; }
    if (!TYPES.includes(s.type)) { e("type \"" + s.type + "\"는 없는 장면 종류입니다. " + TYPES.join(", ") + " 가운데 하나여야 합니다."); return; }
    common(s, chapters, e, w);
    RULES[s.type](s, e, w);
  });
  if (deck.cine != null) warnings.push("덱: cine(시네마틱 연출)은 이 버전에서 무시됩니다.");
  return { ok: errors.length === 0, errors, warnings };
}

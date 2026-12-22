/* 덱 JSON 검사. 사람이 읽을 수 있는 한국어 오류(errors)와 알림(warnings)을 돌려준다.
   errors: 그리면 장면이 깨지거나 비는 문제 → render 가 멈춘다.
   warnings: 그려지지만 고치면 좋은 것(글 양 한도, 인터넷이 필요한 자료 등).
   형식은 docs/schema.md (Teachpod server/prompt.js 의 장면 형식과 cleanKind 한도를 옮겼다).
   글 양 한도는 src/budget.js, 지도는 src/maps.js, 영어 문장은 src/sentence.js, 시네마틱은 src/cine.js 가 맡는다. */
import { chooseDesign, designChoiceMessage } from "./designs.js";
import { budgetWarnings, lessonWarnings, tierOf } from "./budget.js";
import { check as sentenceCheck } from "./sentence.js";
import { MAP_COLORS, MAP_BORDERS, mapWarnings, placeFinder } from "./maps.js";
import { cineOn, deckCineErrors, slideCineCheck } from "./cine.js";

export const TYPES = ["cover", "goals", "question", "section", "content", "timeline", "cards", "compare", "flow", "image", "embed", "numbers",
  "quiz", "order", "think", "activity", "summary", "finale", "table", "options", "chart", "source", "vocab", "kinetic", "solve", "lab", "ask", "map", "free", "sentence"];
/* 그리지 않는 장면 종류 (지금은 없다. 예전 버전과 이름을 맞추려고 남긴다) */
export const UNSUPPORTED = {};
export const INTENTS = ["설명", "순서", "비교", "확인", "활동", "질문", "자료", "정리", "표지"];
const CATS = ["지식·이해", "과정·기능", "가치·태도"];
const TRANS = ["slide", "fade", "zoom", "push", "morph", "none"];
const KT = ["rise", "pop", "type", "stamp"];
const PIC_FX = ["fade", "zoom", "left", "right", "rise", "wipe", "blur", "pop"];
const SOURCE_KINDS = ["사료", "지문", "기사", "통계", "본문", "대화문", "작품", "예문"];
const FREE_KINDS = ["text", "pic", "cards", "diagram", "quiz", "steps", "strip", "sim", "map", "gallery", "choice", "sources", "lanes", "quiz2", "people"];
const SIM_KINDS = ["cycle", "process", "route", "graph", "bars", "numberline", "balance", "particles", "circuit", "wave", "orbit", "diffusion", "watercycle"];
export const LIMITS = { title: 28, key: 28, src: 40 };

const isObj = (v) => !!v && typeof v === "object" && !Array.isArray(v);
const isStr = (v) => typeof v === "string";
const nonEmpty = (v) => isStr(v) && v.trim() !== "";
const len = (s) => [...String(s || "")].length;

/* 장면 종류마다: 꼭 있어야 할 칸 검사(errors)와 한도 알림(warnings) */
const RULES = {
  cover: (s, e) => { need(s, "title", e); },
  goals: (s, e, w) => { need(s, "title", e); list(s, "items", e, { min: 1, str: true }); if (Array.isArray(s.items) && s.items.length > 2) w("학습 목표는 2개 이내를 권합니다."); sub(s.flow, "flow", "h", e, w); },
  question: (s, e, w) => { need(s, "title", e); sub(s.nums, "nums", "v", e, w); },
  section: (s, e) => { need(s, "title", e); },
  content: (s, e) => { need(s, "title", e); if (s.items != null) list(s, "items", e, { str: true }); },
  timeline: (s, e) => { need(s, "title", e); list(s, "rows", e, { min: 1, max: 6, fields: ["date", "text"] }); },
  cards: (s, e) => { need(s, "title", e); list(s, "cards", e, { min: 1, max: 6, fields: ["h"] }); },
  compare: (s, e) => {
    need(s, "title", e);
    ["left", "right"].forEach((k) => { if (!isObj(s[k])) e(k + "{h, items[]}가 필요합니다."); else if (!Array.isArray(s[k].items)) e(k + ".items는 배열이어야 합니다."); });
  },
  flow: (s, e) => { need(s, "title", e); list(s, "steps", e, { min: 2, max: 6, fields: ["h"] }); },
  image: (s, e, w) => { need(s, "title", e); if (!isObj(s.image)) e("image{src 또는 sim, alt, caption}가 필요합니다."); sub(s.spots, "spots", "h", e, w); sub(s.boxes, "boxes", "t", e, w); },
  embed: (s, e, w) => { need(s, "title", e); if (s.url != null && s.url !== "" && !/^https?:\/\//.test(String(s.url))) e("url은 http:// 또는 https:// 로 시작해야 합니다."); },
  numbers: (s, e) => { need(s, "title", e); list(s, "nums", e, { min: 1, max: 4, fields: ["v"] }); },
  quiz: (s, e, w) => {
    need(s, "q", e); list(s, "options", e, { min: 2, max: 5, str: true });
    if (Array.isArray(s.options) && !(Number.isInteger(s.answer) && s.answer >= 0 && s.answer < s.options.length)) e("answer는 정답 보기 번호(0부터 " + (s.options.length - 1) + "까지 정수)여야 합니다.");
    answerWarning(s, w);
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
  source: (s, e, w) => {
    need(s, "title", e);
    if (!isObj(s.source) || !nonEmpty(s.source.text)) e("source{text, from, kind}가 필요합니다(text는 원문).");
    else if (s.source.kind != null && !SOURCE_KINDS.includes(s.source.kind)) e("source.kind는 " + SOURCE_KINDS.join("|") + " 가운데 하나여야 합니다.");
    if (s.marks != null) list(s, "marks", e, { max: 5, fields: ["phrase"] });
    sub(s.questions, "questions", "q", e, w);
    if (isObj(s.source) && Array.isArray(s.marks)) s.marks.forEach((m, i) => { if (isObj(m) && nonEmpty(m.phrase) && !String(s.source.text).includes(m.phrase)) e("marks[" + i + "].phrase \"" + m.phrase + "\"가 원문에 없습니다(원문 글자 그대로 써야 밑줄이 그어집니다)."); });
  },
  vocab: (s, e) => { need(s, "title", e); list(s, "words", e, { min: 1, max: 5, fields: ["w", "mean"] }); },
  kinetic: (s, e) => { list(s, "lines", e, { min: 1, max: 5, str: true }); if (s.style != null && !KT.includes(s.style)) e("style은 " + KT.join("|") + " 가운데 하나여야 합니다."); },
  solve: (s, e) => { need(s, "title", e); need(s, "problem", e); list(s, "steps", e, { min: 1, max: 6, fields: ["m"] }); },
  lab: (s, e) => { need(s, "title", e); list(s, "steps", e, { min: 1, max: 5, str: true }); if (s.cols != null) list(s, "cols", e, { max: 4, str: true }); },
  ask: (s, e) => { need(s, "title", e); need(s, "what", e); },
  sentence: (s, e, w) => {
    need(s, "title", e);
    const r = sentenceCheck(s);
    r.errors.forEach(e); r.warnings.forEach(w);
  },
  map: (s, e, w) => { need(s, "title", e); if (s.map == null) e("map{view, points, routes, regions …}가 필요합니다."); else mapSpec(s.map, "map", e, w); },
  free: (s, e, w) => {
    need(s, "title", e); list(s, "blocks", e, { min: 1, max: 6 });
    if (!Array.isArray(s.blocks)) return;
    s.blocks.forEach((b, i) => {
      const p = "blocks[" + i + "]";
      if (!isObj(b)) { e(p + "는 객체여야 합니다."); return; }
      if (!FREE_KINDS.includes(b.kind)) { e(p + ".kind \"" + b.kind + "\"는 쓸 수 없습니다. " + FREE_KINDS.join("|") + " 가운데 하나여야 합니다."); return; }
      if (b.kind === "map") { if (b.map == null) e(p + "(map): map{view, points …}가 필요합니다."); else mapSpec(b.map, p + ".map", e, w); }
      if (b.at != null) {
        const a = b.at;
        if (!isObj(a) || !Number.isInteger(a.c) || !Number.isInteger(a.w) || a.c < 1 || a.c > 12 || a.w < 1 || a.c + a.w - 1 > 12) e(p + ".at는 {c(1~12), w, r(1~4), h} 꼴이고 c+w-1이 12를 넘지 않아야 합니다.");
      }
      if (b.kind === "quiz" && (!Array.isArray(b.options) || !Number.isInteger(b.answer) || b.answer < 0 || b.answer >= b.options.length)) e(p + "(quiz): options[2~5]와 그 안의 정답 번호 answer(0부터)가 필요합니다.");
      if (b.kind === "quiz") answerWarning(b, w);
      if (b.kind === "quiz2" && Array.isArray(b.items)) b.items.filter(isObj).forEach((x) => answerWarning(x, w));
      if (b.kind === "sim") simCheck(b.sim, p + ".sim", e);
      blockParts(b, p, e, w);
    });
  }
};

/* 해설에 정답 보기의 글은 없고 다른 보기 하나의 글만 있으면 알린다. 학습지·시험지는 1부터, 슬라이드는 0부터 세어 섞이기 쉽다. */
function answerWarning(b, w) {
  if (!Array.isArray(b.options) || !b.options.every(isStr) || !nonEmpty(b.explain) || !Number.isInteger(b.answer) || !b.options[b.answer]) return;
  const bare = (t) => t.replace(/\*\*|\s/g, "");
  let rest = bare(b.explain);
  const found = b.options.map((t, i) => [bare(t), i]).sort((x, y) => y[0].length - x[0].length).filter(([t]) => {
    const find = new RegExp("(?<![A-Za-z0-9])(?<![0-9]\\.)" + t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + "(?![A-Za-z0-9]|\\.[0-9])", "g");
    if (t.length < 2 || rest.search(find) < 0) return false;
    rest = rest.replace(find, "\n");
    return true;
  });
  if (found.length !== 1 || found[0][1] === b.answer) return;
  const named = (i) => "①②③④⑤"[i] + " " + b.options[i];
  w("정답 번호와 해설이 다를 수 있습니다. 정답은 " + named(b.answer) + "인데 해설에는 " + named(found[0][1]) + "의 말만 나옵니다. answer는 첫 보기가 0인 번호입니다. 다시 풀어 맞는 쪽으로 고치세요.");
}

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
/* 하위 배열(있으면): 항목은 객체여야 한다. 글·숫자는 {key: 글}로 받아 그리므로 알림, null·참거짓·배열은 그릴 수 없어 오류 */
function sub(v, p, key, e, w) {
  if (v == null) return;
  if (!Array.isArray(v)) { e(p + "는 배열이어야 합니다."); return; }
  v.forEach((x, i) => {
    if (isObj(x)) return;
    if (isStr(x) || (typeof x === "number" && Number.isFinite(x))) w(p + "[" + i + "]가 글이라 {" + key + ": 글}로 받아 그립니다. 객체로 적으세요.");
    else e(p + "[" + i + "]는 객체여야 합니다(지금 " + (x === null ? "null" : Array.isArray(x) ? "배열" : typeof x) + ").");
  });
}
/* free 요소의 하위 배열 꼴 (요소 종류·도식 모양마다 항목의 대표 칸) */
const BLOCK_PARTS = { cards: [["items", "h"]], steps: [["items", "t"]], strip: [["items", "t"]], gallery: [["items", "cap"]], choice: [["options", "h"]],
  lanes: [["cols", "when"]], quiz2: [["items", "q"]], people: [["items", "name"]] };
const SHAPE_PARTS = { route: [["stops", "h"]], hub: [["around", "h"]], tree: [["branches", "h"]], pie: [["parts", "label"]], dial: [["parts", "label"]] };
function blockParts(b, p, e, w) {
  const parts = b.kind === "diagram" ? SHAPE_PARTS[b.shape] || [] : BLOCK_PARTS[b.kind] || [];
  parts.forEach(([k, key]) => sub(b[k], p + "." + k, key, e, w));
  if (b.kind === "sources") ["left", "right"].forEach((k) => { if (b[k] != null && !isObj(b[k])) e(p + "." + k + "는 {label, t, from} 꼴의 객체여야 합니다."); });
  if (b.kind === "diagram" && b.shape === "matrix") {
    const cols = Array.isArray(b.cols) ? b.cols.length : 0;
    if (b.rows != null && !Array.isArray(b.rows)) e(p + "(matrix).rows는 줄 배열이어야 합니다.");
    const rowsList = Array.isArray(b.rows) ? b.rows : [];
    rowsList.forEach((r, i) => { if (!Array.isArray(r)) e(p + "(matrix).rows[" + i + "]는 칸 배열이어야 합니다."); });
    const widest = Math.max(0, ...rowsList.map((r) => (Array.isArray(r) ? r.length : 0)));
    if (!cols && !widest) e(p + "(matrix): 열이 없습니다. cols[열 이름]이나 칸이 있는 rows[[…]]가 필요합니다.");
  }
}
function simCheck(sim, p, e) {
  if (!isObj(sim)) { e(p + "는 {kind, cfg} 꼴이어야 합니다."); return; }
  if (!SIM_KINDS.includes(sim.kind)) e(p + ".kind \"" + sim.kind + "\"는 없는 움직이는 그림입니다. " + SIM_KINDS.join("|") + " 가운데 하나여야 합니다.");
  if (sim.cfg != null && !isObj(sim.cfg)) e(p + ".cfg는 객체여야 합니다.");
}

/* 지도 설정 검사 (map 장면, image.map, free 의 map 요소). 꼴이 틀리면 오류, 지명을 찾지 못하거나 이름표가 겹치면 알림.
   위치를 지어내지 않는다: 지명 표에 없는 곳은 그리지 않으므로 이름을 고치거나 경도·위도(at: [경도, 위도])를 적게 한다 */
const MAP_ARRAYS = ["points", "routes", "regions", "lines", "rivers"];
function mapSpec(m, p, e, w) {
  if (!isObj(m)) { e(p + "는 {view, points, routes, regions …} 꼴의 객체여야 합니다."); return; }
  const find = placeFinder(m);
  if (m.view != null) {
    if (isStr(m.view)) { if (!find.viewOk(m.view)) e(p + ".view \"" + m.view + "\"는 모르는 보기입니다. 한반도·남한·북한·한반도와 주변·동아시아·동북아시아·동남아시아·남아시아·서아시아·중앙아시아·아시아·유럽·유라시아·아프리카·북아메리카·남아메리카·오세아니아·세계 가운데 하나를 쓰거나 {lon:[서,동], lat:[남,북]}로 적으세요."); }
    else if (!isObj(m.view) || !Array.isArray(m.view.lon) || !Array.isArray(m.view.lat)) e(p + ".view는 보기 이름(글) 또는 {lon:[서,동], lat:[남,북]}이어야 합니다.");
  }
  if (m.base != null && !["korea", "world"].includes(m.base)) e(p + ".base는 \"korea\" 또는 \"world\"여야 합니다.");
  if (m.borders != null && !MAP_BORDERS.includes(m.borders)) e(p + ".borders는 " + MAP_BORDERS.map((x) => "\"" + x + "\"").join("|") + " 가운데 하나여야 합니다.");
  MAP_ARRAYS.forEach((k) => { if (m[k] != null && !Array.isArray(m[k])) e(p + "." + k + "는 배열이어야 합니다."); });
  const each = (k, fn) => (Array.isArray(m[k]) ? m[k] : []).forEach((x, i) => fn(x, p + "." + k + "[" + i + "]"));
  const elem = (x, q) => {
    if (x.color != null && !MAP_COLORS.includes(x.color)) e(q + ".color는 " + MAP_COLORS.join("|") + " 가운데 하나여야 합니다.");
    if (x.step != null && !(Number.isInteger(x.step) && x.step >= 0 && x.step <= 30)) e(q + ".step은 0~30 정수(몇 번째 클릭에 나타날지)여야 합니다.");
  };
  each("points", (x, q) => {
    if (isStr(x)) return;
    if (!isObj(x)) { e(q + "는 {name, label, step, text …} 꼴이어야 합니다."); return; }
    if (!nonEmpty(x.name) && x.at == null && x.lon == null) e(q + ": name(지명)이나 at([경도, 위도])이 필요합니다.");
    if (x.kind != null && !["dot", "num", "star"].includes(x.kind)) e(q + ".kind는 \"dot\"|\"num\"|\"star\" 가운데 하나여야 합니다.");
    elem(x, q);
  });
  each("routes", (x, q) => {
    if (!isObj(x) || !Array.isArray(x.via) || x.via.length < 2) { e(q + "는 via[지나는 지명 2개 이상] 가 있는 객체여야 합니다."); return; }
    elem(x, q);
  });
  each("regions", (x, q) => { if (isStr(x)) return; if (!isObj(x) || !nonEmpty(x.name)) { e(q + "는 {name(시도·나라 이름), color, step, text} 꼴이어야 합니다."); return; } elem(x, q); });
  each("lines", (x, q) => { if (!isObj(x) || !Number.isFinite(Number(x.lat))) e(q + "는 {lat(위도 숫자), label} 꼴이어야 합니다."); });
  const drawable = ["points", "routes", "regions"].some((k) => Array.isArray(m[k]) && m[k].length);
  if (!drawable && m.view == null) { e(p + ": 그릴 것이 없습니다(points·routes·regions 가운데 하나 이상, 또는 view)."); return; }
  mapWarnings(m).forEach((x) => w(p + ": " + x));
}

/* 모든 장면에 공통인 칸 */
function common(s, chapters, cine, e, w) {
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
      if (s.image.map != null) mapSpec(s.image.map, "image.map", e, w);
      if (s.image.src != null && !isStr(s.image.src)) e("image.src는 그림 파일 경로나 주소(글)여야 합니다.");
    }
  }
  if (s.anim != null) {
    if (!isObj(s.anim)) e("anim은 {kt, pic, picMove} 꼴이어야 합니다.");
    else {
      if (s.anim.kt != null && !KT.includes(s.anim.kt)) e("anim.kt는 " + KT.join("|") + " 가운데 하나여야 합니다.");
      if (s.anim.pic != null && !PIC_FX.includes(s.anim.pic)) e("anim.pic은 " + PIC_FX.join("|") + " 가운데 하나여야 합니다.");
      if (s.anim.picMove != null && s.anim.picMove !== "drift") e("anim.picMove는 \"drift\"만 쓸 수 있습니다.");
      slideCineCheck(s, cine, e, w);
    }
  }
  /* 한 줄 글: 넘치면 제목은 두 줄이 되고, key·src 는 줄여 쓰고 전체는 notes 로 (자동으로 자르지 않는다) */
  const vis = (t) => len(String(t).replace(/\*\*|==/g, ""));
  if (isStr(s.title) && vis(s.title) > LIMITS.title) w("제목이 " + vis(s.title) + "자입니다(한 줄 " + LIMITS.title + "자, 권장 22자). 결론만 남기고 설명은 lead·notes 로 옮기세요.");
  if (isStr(s.key) && vis(s.key) > LIMITS.key) w("key가 " + vis(s.key) + "자입니다(한 줄 " + LIMITS.key + "자). 한 문장으로 줄이고 전체 문장은 notes 로 옮기세요.");
  if (isStr(s.src) && vis(s.src) > LIMITS.src) w("src(근거 줄)가 " + vis(s.src) + "자입니다(" + LIMITS.src + "자 이내). 자료 이름과 쪽만 남기세요.");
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
  if (design != null) {
    const pick = chooseDesign(design);        /* id나 한글 이름 */
    if (!pick.id) errors.push("덱: " + designChoiceMessage(String(design), pick));
  }
  if (!Array.isArray(deck.slides) || !deck.slides.length) {
    errors.push("덱: slides(장면 배열)가 비었거나 없습니다.");
    return { ok: false, errors, warnings };
  }
  deckCineErrors(deck.cine).forEach((m) => errors.push("덱: " + m));
  const cine = cineOn(deck);
  /* 글 양 한도: 덱 종류(수업·발표)와 학년 양식(fm-low-* 저학년, fm-upper-* 고학년) */
  const budgetCtx = { kind: deck.kind === "talk" ? "talk" : "lesson", tier: isStr(design) ? tierOf(design) : "" };
  deck.slides.forEach((s, i) => {
    const where = (i + 1) + "번째 장면" + (isObj(s) && isStr(s.type) ? "(" + s.type + ")" : "");
    const e = (m) => errors.push(where + ": " + m), w = (m) => warnings.push(where + ": " + m);
    if (!isObj(s)) { e("장면은 객체여야 합니다."); return; }
    if (UNSUPPORTED[s.type]) { e(UNSUPPORTED[s.type]); return; }
    if (!TYPES.includes(s.type)) { e("type \"" + s.type + "\"는 없는 장면 종류입니다. " + TYPES.join(", ") + " 가운데 하나여야 합니다."); return; }
    const before = errors.length;
    common(s, chapters, cine, e, w);
    RULES[s.type](s, e, w);
    /* 꼴이 맞는 장면만 글 양을 잰다 (꼴이 틀리면 그 오류부터 고친다) */
    if (errors.length === before) budgetWarnings(s, budgetCtx).forEach(w);
  });
  lessonWarnings(deck).forEach((m) => warnings.push(m));
  return { ok: errors.length === 0, errors, warnings };
}

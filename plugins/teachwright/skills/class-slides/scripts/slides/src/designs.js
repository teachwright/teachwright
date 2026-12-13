/* 디자인(테마) 목록과 id → 테마 객체.
   - 기본 테마: classroom, archive, board … (engine/themes.js BUILTIN)
   - 디자인 묶음: "fm-<분류>-<번호>-c<색 번호>" (engine/families/pack-*.js, 색마다 하나씩, 약 980개)
   - 옛 id "v-<분류>-<색><틀>" 도 읽는다(목록에는 없다) */
import { loadEngine } from "./engine.js";

export const DEFAULT_DESIGN = "classroom";

/**
 * 고를 수 있는 디자인 목록
 * @returns {{id:string,name:string,group:string,groupLabel:string,sub:string,subLabel:string,family:string,desc:string,builtin:boolean}[]}
 */
export function listDesigns() {
  const E = loadEngine();
  const C = E.DeckCatalog, T = E.DeckThemes;
  const groupLabel = Object.fromEntries(C.GROUPS.map((g) => [g.key, g.label]));
  const builtin = T.BUILTIN.filter((b) => !C.HIDDEN_BUILTIN[b.id]).map((b) => ({
    id: b.id, name: b.name, group: "basic", groupLabel: groupLabel.basic || "기본", sub: "", subLabel: "",
    family: b.id, desc: b.desc || "", builtin: true
  }));
  const fams = C.list().map((m) => ({
    id: m.id, name: m.name, group: m.group, groupLabel: groupLabel[m.group] || m.group, sub: m.sub || "", subLabel: m.subLabel || "",
    family: m.family || m.base, desc: m.desc || "", builtin: false
  }));
  return [...builtin, ...fams];
}

/** id가 그릴 수 있는 디자인인가 */
export function isDesign(id) {
  const E = loadEngine();
  if (typeof id !== "string" || !id) return false;
  return E.DeckThemes.BUILTIN.some((b) => b.id === id) || E.DeckCatalog.isCatalog(id);
}

/**
 * 디자인 id → player.js 가 받는 테마 객체 ({id} 또는 {id, base, vars, fonts})
 * @param {string} id
 * @returns {object|null} 모르는 id면 null
 */
export function resolveDesign(id) {
  const E = loadEngine();
  if (E.DeckThemes.BUILTIN.some((b) => b.id === id)) return { id };
  const t = E.DeckCatalog.get(id);
  return t ? JSON.parse(JSON.stringify(t)) : null;
}

/** 디자인 묶음 정의(HTML에 하나만 넣는다). 기본 테마면 null */
export function familyDef(theme) {
  if (!theme || !theme.base) return null;
  const f = loadEngine().DeckCatalog.family(theme.base);
  return f ? JSON.parse(JSON.stringify(f)) : null;
}

/** 이 테마가 쓰는 글꼴 열쇠 { display, body } */
export function themeFonts(theme) {
  const T = loadEngine().DeckThemes;
  const base = T.byId((theme && (theme.base || theme.id)) || DEFAULT_DESIGN);
  return Object.assign({}, base.fonts || {}, (theme && theme.fonts) || {});
}

/** 비슷한 id 몇 개 (모르는 id를 받았을 때 안내용) */
export function suggestDesigns(id, max = 5) {
  const want = String(id || "").toLowerCase();
  const all = listDesigns();
  const prefix = want.replace(/-c\d$/, "");
  const hits = all.filter((d) => d.id.startsWith(prefix) || d.id.includes(want) || d.name.includes(id));
  return (hits.length ? hits : all.filter((d) => d.builtin)).slice(0, max).map((d) => d.id);
}

/* ---------- 한글 이름으로 고르기 ----------
   교사가 "칠판", "원고지", "원고지 · 쪽빛"처럼 말한 이름을 디자인 id로 바꾼다.
   - id를 그대로 주면 그 id
   - 이름이 꼭 맞으면(띄어쓰기·가운뎃점·대소문자 무시) 그 디자인. 묶음 이름만 주면 그 묶음의 첫 색(c0)
   - 꼭 맞는 것이 여럿이거나, 꼭 맞는 것은 없고 비슷한 것만 있으면 고르지 않고 후보를 돌려준다 */

const MAX_CANDIDATES = 8;

/** 이름 비교용: 띄어쓰기·가운뎃점·붙임표·괄호를 빼고 소문자로 */
export function normName(s) {
  return String(s == null ? "" : s).normalize("NFC").toLowerCase().replace(/[\s·・‧∙\-_,./()[\]'"]+/g, "");
}

/** 묶음 이름: 기본 테마는 이름 그대로, 묶음은 " · " 앞(색 이름 뺌) */
function familyName(d) { return d.builtin ? d.name : d.name.split(" · ")[0]; }
function colorName(d) { return d.builtin ? "" : d.name.split(" · ").slice(1).join(" · "); }

/** 후보 한 줄: { id, name, label } (label 은 분류·묶음을 붙인 사람이 읽는 글) */
function candidate(d, wholeFamily) {
  const kind = d.builtin ? "기본" : (d.subLabel || d.groupLabel);
  const name = wholeFamily && !d.builtin ? familyName(d) : d.name;
  return { id: d.id, name, label: name + " [" + kind + "]" };
}

/** 묶음마다 하나(첫 색)만 남긴다 */
function onePerFamily(list) {
  const seen = new Set();
  return list.filter((d) => (seen.has(d.family) ? false : (seen.add(d.family), true)));
}

/**
 * 이름(또는 id) → 디자인 고르기
 * @param {string} query 교사가 말한 이름이나 id
 * @returns {{id:string|null, via:"id"|"name"|"family"|null, candidates:{id:string,name:string,label:string}[], reason:""|"same"|"similar"|"none"}}
 *   id 가 null 이면 reason: same(같은 이름이 여럿) · similar(비슷한 것만 있음) · none(없음)
 */
export function chooseDesign(query) {
  const raw = String(query == null ? "" : query).trim();
  if (isDesign(raw)) return { id: raw, via: "id", candidates: [], reason: "" };
  const q = normName(raw);
  if (!q) return { id: null, via: null, candidates: [], reason: "none" };
  const all = listDesigns();
  const exact = all.filter((d) => normName(d.name) === q);
  if (exact.length === 1) return { id: exact[0].id, via: "name", candidates: [], reason: "" };
  const famExact = onePerFamily(all.filter((d) => normName(familyName(d)) === q));
  if (exact.length > 1 || famExact.length > 1) {
    const list = exact.length > 1 ? exact.map((d) => candidate(d, false)) : famExact.map((d) => candidate(d, true));
    return { id: null, via: null, candidates: list.slice(0, MAX_CANDIDATES), reason: "same" };
  }
  if (famExact.length === 1) return { id: famExact[0].id, via: "family", candidates: [], reason: "" };
  const similar = findDesigns(raw);
  return { id: null, via: null, candidates: similar, reason: similar.length ? "similar" : "none" };
}

/**
 * 이름 일부로 찾기 (꼭 맞지 않아도). 묶음 이름·색 이름·분류 이름에 들어 있는 것
 * @returns {{id:string,name:string,label:string}[]}
 */
export function findDesigns(query, max = MAX_CANDIDATES) {
  const q = normName(query);
  if (!q) return [];
  const all = listDesigns();
  /* [점수, 묶음 전체인가]: 묶음 이름·분류로 걸리면 묶음당 하나, 색 이름으로 걸리면 색마다 */
  const score = (d) => {
    const fam = normName(familyName(d)), col = normName(colorName(d)), full = normName(d.name);
    if (fam.includes(q) || (fam.length >= 2 && q.includes(fam) && !(col && q.includes(col)))) return [3, true];
    if (full.includes(q) || (fam.length >= 2 && q.includes(fam))) return [3, false];
    if (col && (col.includes(q) || (col.length >= 2 && q.includes(col)))) return [2, false];
    if (normName(d.subLabel).includes(q) || normName(d.groupLabel) === q) return [1, true];
    return [0, false];
  };
  const hits = all.map((d) => [...score(d), d]).filter(([s]) => s > 0);
  hits.sort((a, b) => b[0] - a[0]);
  const out = [], seenFam = new Set(), seenId = new Set();
  for (const [, whole, d] of hits) {
    if (whole ? seenFam.has(d.family) : seenId.has(d.id)) continue;
    if (whole) seenFam.add(d.family); else seenId.add(d.id);
    out.push(candidate(d, whole));
    if (out.length >= max) break;
  }
  return out;
}

/** 고르지 못했을 때의 한국어 문구 */
export function designChoiceMessage(query, res) {
  const list = res.candidates.map((c) => c.id + " (" + c.label + ")").join(", ");
  if (res.reason === "same") return "디자인 \"" + query + "\" 이름이 여럿에 맞습니다. 하나를 id로 고르세요: " + list;
  if (res.reason === "similar") return "디자인 \"" + query + "\"과 꼭 맞는 이름은 없습니다. 비슷한 것: " + list + ". 하나를 골라 이름이나 id로 다시 주세요.";
  return "모르는 디자인입니다: " + query + " (비슷한 것: " + suggestDesigns(query).join(", ") + "). 'teachwright-slides designs'로 목록을 보세요.";
}

/** 이름이나 id → id. 하나로 정하지 못하면 후보를 담은 오류 */
export function designIdOrThrow(query) {
  const res = chooseDesign(query);
  if (res.id) return res.id;
  const e = new Error(designChoiceMessage(query, res));
  e.candidates = res.candidates;
  throw e;
}

/* ---------- 디자인을 말하지 않았을 때: 교과·주제로 고르기 ---------- */

/**
 * 교과·주제·학교급에 맞는 디자인 (교사에게 묻지 않고 고를 때). 늘 같은 입력이면 같은 답
 * @param {{subject?:string, topic?:string, level?:string, count?:number}} o
 * @returns {{id:string,name:string,label:string,why:string}[]}
 */
export function pickDesigns(o = {}) {
  const all = onePerFamily(listDesigns());
  const subj = normName(o.subject), topic = normName(o.topic), level = normName(o.level);
  const words = String(o.topic || "").split(/[\s,·]+/).map(normName).filter((w) => w.length >= 2);
  const rows = all.map((d, i) => {
    let s = 0; const why = [];
    if (subj && normName(d.subLabel) === subj) { s += 10; why.push("교과 " + d.subLabel); }
    if (level && d.group === "level" && normName(d.subLabel).includes(level)) { s += 6; why.push(d.subLabel); }
    const text = normName(d.name + " " + d.desc);
    const hit = words.filter((w) => text.includes(w));
    if (topic && hit.length) { s += 3 * hit.length; why.push("주제어 " + hit.length + "개"); }
    if (d.group === "projector") s -= 2;           /* 교실 투사용은 교사가 말할 때만 */
    return { d, s, i, why };
  });
  rows.sort((a, b) => b.s - a.s || a.i - b.i);
  const n = Math.max(1, Math.min(20, o.count || 1));
  const top = rows.filter((r) => r.s > 0).slice(0, n);
  const picked = top.length ? top : [{ d: all.find((d) => d.id === DEFAULT_DESIGN) || all[0], why: ["기본"] }];
  return picked.map((r) => Object.assign(candidate(r.d, true), { why: r.why.join(", ") || "기본" }));
}

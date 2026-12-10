/* 영어 문장 분석 장면(type "sentence") 정리. Teachpod server/sentence.js 를 옮겼다.
   형식:
     chunks [[끊어 읽는 말, "S"|"V"|"O"|"C"|"M"|null]] — 띄어쓰기로 이어 붙이면 원문과 같다. 동사만 V.
     lit    덩어리마다 직독직해를 " / "로 — 덩어리 수와 같아야 한다.
     ko     자연스러운 해석.  grammar ["말: 설명"] — 말은 본문 글자 그대로.
   clean: 고칠 수 있는 것은 고쳐 쓰고(성분 이름의 다른 꼴 IO·DO·SC·OC·ADV, {t,r} 객체 덩어리, lit 배열, 글 하나인 grammar),
          그릴 수 없으면(덩어리가 원문과 다름·덩어리 없음·너무 긴 문장) 자료 읽기(source) 장면으로 낮춘다. 고친 까닭은 notes 의 [확인] 줄에.
   check: validate 가 쓰는 검사(오류·알림). 한도 숫자는 engine/design-rules.js OTHER_LIMITS.sentence.
   모든 함수는 받은 장면을 바꾸지 않고 새 값을 돌려준다. */
import { loadEngine } from "./engine.js";

export const ROLES = ["S", "V", "O", "C", "M"];
/* 성분 이름의 다른 꼴: 간접·직접 목적어는 목적어, 주격·목적격 보어는 보어, 부사(구·절)는 꾸밈 */
export const ROLE_ALIAS = { IO: "O", DO: "O", SC: "C", OC: "C", A: "M", ADV: "M", MOD: "M" };
const CHECK_TAG = "[확인]";

const arr = (v) => (Array.isArray(v) ? v : []);
const str = (v) => (v == null ? "" : String(v));
const squash = (t) => str(t).replace(/\s+/g, " ").trim();
const len = (s) => [...str(s)].length;
const plainQuotes = (t) => squash(t).replace(/[’‘]/g, "'").replace(/[“”]/g, "\"").replace(/\s+/g, "");

/** 문장 장면 한도 { grammar, grammarChars, ko, chunks, enChars } */
export function sentenceLimits() { return loadEngine().DeckRules.OTHER_LIMITS.sentence; }

/** 원문 견주기: 띄어쓰기와 굽은 따옴표 차이는 같은 글로 본다 */
export function sameText(a, b) { return plainQuotes(a) === plainQuotes(b); }

/** 성분 값: S V O C M 중 하나, 아니면 null(표시 없음) */
export function role(r) {
  if (r == null) return null;
  const t = str(r).trim().toUpperCase().replace(/[^A-Z]/g, "");
  if (!t || t === "NULL" || t === "NONE") return null;
  if (ROLES.includes(t)) return t;
  return ROLE_ALIAS[t] || null;
}
/* 덩어리 하나의 성분 원래 값 */
function rawRole(ch) {
  if (Array.isArray(ch)) return ch[1];
  if (ch && typeof ch === "object") return ch.r != null ? ch.r : ch.role;
  return null;
}
/* 성분 값이 적혀 있는데 알 수 없는 값인가 */
function badRole(r) { return r != null && str(r).trim() !== "" && !/^(null|none)$/i.test(str(r).trim()) && !role(r); }

/** 덩어리: [글, 성분] 배열이나 {t|text, r|role} 객체를 [글, 성분]으로. 빈 덩어리는 버린다 */
export function chunksOf(raw) {
  return arr(raw).map((ch) => {
    if (Array.isArray(ch)) return [squash(ch[0]), role(ch[1])];
    if (ch && typeof ch === "object") return [squash(ch.t != null ? ch.t : ch.text), role(rawRole(ch))];
    return [squash(ch), null];
  }).filter((ch) => ch[0]);
}
/** 직독직해 조각: 글이면 " / "로 나누고(그래도 수가 안 맞으면 "/"로), 배열이면 그대로 */
export function litParts(lit, n) {
  if (Array.isArray(lit)) return lit.map(squash);
  const t = str(lit);
  if (!t.trim()) return [];
  let parts = t.split(/\s+\/\s+/);
  if (parts.length !== n) parts = t.split(/\s*\/\s*/);
  return parts.map(squash);
}
/* 원문: en 칸, 또는 글로 적은 text 칸 */
function givenText(s) { return squash(s.en != null ? s.en : typeof s.text === "string" ? s.text : ""); }

function withNote(s, lines) {
  if (!lines.length) return s;
  return { ...s, notes: (str(s.notes) ? str(s.notes) + "\n" : "") + lines.join("\n") };
}
/* 문장 분석을 그릴 수 없을 때: 원문이 있으면 자료 읽기(본문) 장면, 없으면 설명 장면으로 낮춘다(해석은 질문의 답으로 남긴다) */
function downgrade(s, text, why) {
  const keep = { id: s.id, ch: s.ch, title: str(s.title) || "본문 읽기", eyebrow: s.eyebrow, src: s.src, notes: s.notes, sec: s.sec, cat: s.cat, intent: s.intent, key: s.key, appendix: s.appendix };
  Object.keys(keep).forEach((k) => { if (keep[k] == null || keep[k] === "") delete keep[k]; });
  const ko = squash(s.ko), lines = [CHECK_TAG + " 문장 분석 장면으로 그릴 수 없어(" + why + ") 바꿨습니다. 덩어리·성분·직독직해를 확인해 다시 넣으세요."];
  arr(s.grammar).map(squash).filter(Boolean).forEach((g) => lines.push("[문법] " + g));
  if (squash(s.lit)) lines.push("[직독직해] " + squash(Array.isArray(s.lit) ? s.lit.join(" / ") : s.lit));
  if (text) {
    return withNote({ ...keep, type: "source", source: { text, from: str(s.src), kind: "본문" }, marks: [],
      questions: ko ? [{ q: "문장 전체를 해석해 보세요", a: ko }] : [] }, lines);
  }
  return withNote({ ...keep, type: "content", items: ko ? [ko] : [] }, lines);
}

/**
 * 장면 다듬기 (render 가 그리기 전에 부른다).
 * @param {object} s0 sentence 장면
 * @returns {object} 새 장면 (그릴 수 없으면 source·content 장면)
 */
export function clean(s0) {
  const LIM = sentenceLimits();
  const s = s0 && typeof s0 === "object" ? s0 : {};
  const given = givenText(s);
  const chunks = chunksOf(s.chunks);
  if (!chunks.length) return downgrade(s, given, "끊어 읽은 덩어리가 없음");
  const joined = chunks.map((c) => c[0]).join(" ");
  if (given && !sameText(given, joined)) return downgrade(s, given, "덩어리를 이어 붙인 글이 원문과 다름");
  if (chunks.length > LIM.chunks || joined.length > LIM.enChars) return downgrade(s, joined, "문장이 한 장면에 담기에 너무 김");
  const lines = [];
  const out = { ...s, type: "sentence", chunks };
  delete out.en;
  if (typeof out.text === "string") delete out.text;
  const bad = arr(s.chunks).filter((ch) => badRole(rawRole(ch))).length;
  if (bad) lines.push(CHECK_TAG + " 성분 이름을 알 수 없는 덩어리 " + bad + "개는 표시 없이 두었습니다(쓸 수 있는 값: S V O C M).");
  const lit = litParts(s.lit, chunks.length);
  if (lit.length === chunks.length && lit.some(Boolean)) out.lit = lit.join(" / ");
  else {
    delete out.lit;
    if (lit.some(Boolean)) lines.push(CHECK_TAG + " 직독직해 뜻이 " + lit.length + "개라 덩어리 " + chunks.length + "개와 맞지 않아 화면에서 뺐습니다: " + lit.join(" / "));
  }
  out.ko = squash(s.ko);
  if (!out.ko) delete out.ko;
  const grammar = (Array.isArray(s.grammar) ? s.grammar : str(s.grammar) ? [s.grammar] : []).map(squash).filter(Boolean);
  if (grammar.length) out.grammar = grammar.slice(0, 6); else delete out.grammar;
  ["vocab", "writing", "tags", "check", "flow", "n"].forEach((k) => delete out[k]);
  return withNote(out, lines);
}

/**
 * validate 용 검사. 장면을 바꾸지 않는다.
 * errors: 그리면 문장 분석이 아니라 자료 읽기 장면으로 바뀌는 문제(덩어리 없음·원문과 다름·너무 김·성분 값 오류)
 * warnings: 그려지지만 화면에서 빠지거나 넘치는 것(직독직해 수, 문법 줄 수·길이, 해석 길이, 성분 이름의 다른 꼴)
 * @param {object} s
 * @returns {{errors:string[], warnings:string[]}}
 */
export function check(s) {
  const LIM = sentenceLimits();
  const errors = [], warnings = [];
  if (!Array.isArray(s.chunks)) { errors.push("chunks는 [[\"끊어 읽는 말\", 성분], …] 배열이어야 합니다."); return { errors, warnings }; }
  s.chunks.forEach((c, i) => {
    const ok = (Array.isArray(c) && typeof c[0] === "string") || (c && typeof c === "object" && !Array.isArray(c) && typeof (c.t != null ? c.t : c.text) === "string");
    if (!ok) { errors.push("chunks[" + i + "]는 [\"끊어 읽는 말\", 성분] 꼴이어야 합니다."); return; }
    const r = rawRole(c);
    if (badRole(r)) errors.push("chunks[" + i + "]의 성분 \"" + r + "\"는 쓸 수 없습니다. \"S\"|\"V\"|\"O\"|\"C\"|\"M\"|null 가운데 하나여야 합니다.");
    else if (r != null && role(r) && !ROLES.includes(str(r).trim().toUpperCase())) warnings.push("chunks[" + i + "]의 성분 \"" + r + "\"는 \"" + role(r) + "\"로 그립니다(S V O C M 으로 적으세요).");
  });
  if (errors.length) return { errors, warnings };
  const chunks = chunksOf(s.chunks);
  if (!chunks.length) { errors.push("chunks가 비었습니다(끊어 읽은 덩어리가 1개 이상 있어야 합니다)."); return { errors, warnings }; }
  const joined = chunks.map((c) => c[0]).join(" ");
  const given = givenText(s);
  if (given && !sameText(given, joined)) errors.push("chunks를 이어 붙인 글이 원문(en)과 다릅니다. 덩어리를 원문 글자 그대로 나눠 적으세요.");
  if (chunks.length > LIM.chunks) errors.push("덩어리가 " + chunks.length + "개입니다(" + LIM.chunks + "개 이내). 문장을 두 장면으로 나누거나 source 장면으로 바꾸세요.");
  if (joined.length > LIM.enChars) errors.push("영어 문장이 " + joined.length + "자입니다(" + LIM.enChars + "자 이내). 문장을 나누거나 source 장면으로 바꾸세요.");
  const lit = litParts(s.lit, chunks.length);
  if (lit.some(Boolean) && lit.length !== chunks.length) warnings.push("lit(직독직해) 뜻이 " + lit.length + "개라 덩어리 " + chunks.length + "개와 맞지 않습니다. 맞지 않으면 화면에서 빠지니 덩어리마다 하나씩 \" / \"로 나눠 적으세요.");
  const grammar = Array.isArray(s.grammar) ? s.grammar : str(s.grammar) ? [s.grammar] : [];
  if (grammar.length > LIM.grammar) warnings.push("grammar가 " + grammar.length + "줄입니다(화면에는 " + LIM.grammar + "줄 이내). " + (LIM.grammar + 1) + "번째 줄부터는 notes의 [문법] 줄로 옮기세요.");
  grammar.forEach((g, i) => { if (len(g) > LIM.grammarChars) warnings.push("grammar[" + i + "]가 " + len(g) + "자입니다(" + LIM.grammarChars + "자 이내). 설명을 줄이고 긴 풀이는 notes로 옮기세요."); });
  if (len(s.ko) > LIM.ko) warnings.push("ko(해석)가 " + len(s.ko) + "자입니다(" + LIM.ko + "자 안팎). 해석을 줄이세요.");
  return { errors, warnings };
}

/* 학생용 사본: 교사 전용 칸(메모, 예상 답, 정답·풀이, 카드 뒷면, 자료 읽기 답, 요청 정보, 성취기준 해설)을 뺀다.
   Teachpod server/export.js 의 studentCopy 를 옮겼다. sec(목표 시간)와 order 장면(스스로 점검할 정답 순서)은 그대로 둔다. */
import { loadEngine } from "./engine.js";

const CHECK_RE = /\s*\[확인 필요[^\]]*\]/g;
function hideChecks(v) {
  if (typeof v === "string") return v.replace(CHECK_RE, "");
  if (Array.isArray(v)) return v.map(hideChecks);
  if (v && typeof v === "object") { const o = {}; Object.keys(v).forEach((k) => { o[k] = hideChecks(v[k]); }); return o; }
  return v;
}
const TEACHER_META = ["request", "sourcePaths", "direction", "generatedBy", "contentMode", "imageMode", "textbookRange"];

/** @param {object} deck @returns {object} 새 덱 (원래 덱은 바꾸지 않는다) */
export function studentCopy(deck) {
  const freeLesson = loadEngine().DeckFreeLesson;
  const meta = { ...(deck.meta || {}) };
  TEACHER_META.forEach((k) => delete meta[k]);
  return {
    ...deck,
    meta,
    standards: (deck.standards || []).map((x) => ({ code: x.code, text: x.text, ...(x.subject ? { subject: x.subject } : {}) })),
    slides: (deck.slides || []).map((s) => {
      const c = { ...s, notes: "" };
      if (c.question) c.question = { ...c.question, a: "" };
      if (c.type === "quiz") { c.answer = -1; c.explain = ""; }
      if (c.type === "source" && Array.isArray(c.questions)) c.questions = c.questions.map((x) => ({ ...x, a: "" }));
      if (c.type === "solve") c.answer = "";
      if (c.type === "cards" && Array.isArray(c.cards)) c.cards = c.cards.map((x) => { if (!x || typeof x !== "object") return x; const { back, ...front } = x; return front; });   /* 뒷면에 답을 적은 카드가 있다 */
      if (c.type === "sentence") { delete c.lit; delete c.ko; }
      if (c.type === "free" && Array.isArray(c.blocks)) {
        c.blocks = c.blocks.map((b) => (b && b.kind === "quiz" ? { ...b, answer: -1, explain: "" }
          : b && b.kind === "text" && b.a ? { ...b, a: "" } : b ? JSON.parse(JSON.stringify(freeLesson.student(b))) : b));
      }
      if (c.standard) c.standard = { code: c.standard.code, text: c.standard.text };
      return hideChecks(c);
    })
  };
}

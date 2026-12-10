/* 덱 JSON → PowerPoint 파일(.pptx). 외부 패키지 없이 Node 내장 모듈(zlib·crypto)만 쓴다.
   장면 배치는 pptx-scenes.js(장면 종류마다), 파일 묶기는 pptx-xml.js(Teachpod pptx-build·pptx-anim 이식).
   HTML 엔진처럼 브라우저로 글을 재지 않으므로 글 크기는 어림으로 맞춘다: PowerPoint에서 열어 넘치는 곳이 없는지 보고 고친다.
   글꼴은 넣지 않는다(맑은 고딕). 색은 고른 디자인(교과 디자인 포함)의 색을 쓴다. */
import { packPptx, paletteOf } from "./pptx-xml.js";
import { buildScene } from "./pptx-scenes.js";
import { DEFAULT_DESIGN, resolveDesign, isDesign, suggestDesigns, listDesigns } from "./designs.js";
import { loadEngine } from "./engine.js";
import { prepareDeck } from "./html.js";
import { studentCopy } from "./student.js";

/** 교과 이름(국어·수학 …, 또는 kor·math …) → 그 교과의 첫 디자인 id. 모르면 null */
export function subjectDesign(subject) {
  const want = String(subject || "").trim();
  if (!want) return null;
  const hit = listDesigns().find((d) => d.group === "subject" && (d.subLabel === want || d.sub === want));
  return hit ? hit.id : null;
}
/** 교과 이름 목록 (도움말·오류 문구용) */
export function subjectNames() {
  return [...new Set(listDesigns().filter((d) => d.group === "subject").map((d) => d.subLabel))];
}

/** 디자인 id → PPTX 색 모음 */
export function designPalette(id) {
  const t = resolveDesign(id);
  const base = loadEngine().DeckThemes.byId(t.base || t.id);
  return paletteOf(Object.assign({}, base.vars, t.vars || {}));
}

const NUM = ["①", "②", "③", "④", "⑤"];
/** 발표자 노트: 장면 notes + 정답·예상 답 한 줄 (학생용은 studentCopy 가 이미 비웠다) */
function notesFor(s) {
  const lines = [];
  const raw = Array.isArray(s.notes) ? s.notes.join("\n") : String(s.notes || "");
  if (raw.trim()) lines.push(raw.trim());
  if (s.type === "quiz" && Number.isInteger(s.answer) && s.answer >= 0) {
    lines.push("[정답] " + (NUM[s.answer] || s.answer + 1) + " " + String((s.options || [])[s.answer] || "") + (s.explain ? " — " + s.explain : ""));
  }
  if (s.question && s.question.q && s.question.a) lines.push("[예상 답] " + s.question.a);
  if (s.type === "solve" && s.answer) lines.push("[답] " + s.answer);
  return lines.join("\n");
}

/**
 * @param {object} deck 덱 JSON
 * @param {{design?:string, subject?:string, student?:boolean, baseDir?:string, date?:Date}} [opts]
 * @returns {{buffer:Buffer, warnings:string[], design:string, slides:number}}
 */
export function buildPptx(deck, opts = {}) {
  const warnings = [];
  let design = opts.design || deck.theme || null;
  if (!design && opts.subject) {
    design = subjectDesign(opts.subject);
    if (!design) throw new Error("모르는 교과입니다: " + opts.subject + " (" + subjectNames().join(", ") + ")");
  }
  design = design || DEFAULT_DESIGN;
  if (!isDesign(design)) {
    throw new Error("모르는 디자인입니다: " + design + " (비슷한 것: " + suggestDesigns(design).join(", ") + "). 'teachwright-slides designs'로 목록을 보세요.");
  }
  const base = prepareDeck(deck);
  const d = opts.student ? studentCopy(base) : base;
  const pal = designPalette(design);
  const ctx = { pal, deck: d, n: d.slides.length, baseDir: opts.baseDir || process.cwd(), warnings, notesFor, student: !!opts.student };
  const slides = d.slides.map((s, i) => buildScene(ctx, s, i));
  if (d.slides.some((s) => s && s.type === "embed")) warnings.push("영상·웹(embed) 장면은 주소 링크로 넣었습니다. 발표 때 인터넷이 있어야 열립니다.");
  if (d.cine === true || (d.cine && d.cine.on)) warnings.push("시네마틱 연출(cine: 장면 효과·도장·흐림·자동 재생)은 HTML에서만 보입니다. PPTX에는 장면 내용만 넣었습니다.");
  if (JSON.stringify(d.slides).includes("\"sim\":{")) warnings.push("움직이는 그림(sim)은 PPTX에서 움직이지 않습니다(순환·과정은 단계 도식, 나머지는 자리 표시).");
  const buffer = packPptx({ title: (d.title || "슬라이드") + (opts.student ? " (학생용)" : ""), theme: pal, slides, date: opts.date });
  return { buffer, warnings, design, slides: slides.length };
}

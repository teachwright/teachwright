/* 자유 편성(free) 장면 → PPTX 조각. 요소를 본문 칸의 12열 × 4줄 격자(열 80 + 사이 40, engine/design-rules.js GRID)에 놓는다.
   요소 종류마다 단순한 모양으로 옮긴다: 글·그림·카드·도식(경로·중심·나무·벤·원인·표·원 그래프·시간 원)·퀴즈·단계·띠·
   움직이는 그림·수업 장치(그림 여러 장·고르기·두 자료·두 줄 흐름·퀴즈 두 문항·인물). */
import { TYPE, plain } from "./pptx-layout.js";

const arr = (v) => (Array.isArray(v) ? v : []);
const str = (v) => (v == null ? "" : String(v));
const COL = 120, ROWS = 4, GAP = 24;

/** at{c,w,r,h} → 장면 px 칸 */
function cell(area, at) {
  const a = at || {};
  const c = Math.max(1, Math.min(12, +a.c || 1)), w = Math.max(1, Math.min(13 - c, +a.w || 12));
  const r = Math.max(1, Math.min(ROWS, +a.r || 1)), h = Math.max(1, Math.min(ROWS + 1 - r, +a.h || 1));
  const rowH = (area.h - GAP * (ROWS - 1)) / ROWS;
  return { x: area.x + (c - 1) * COL, y: area.y + (r - 1) * (rowH + GAP), w: w * COL - 40, h: h * rowH + (h - 1) * GAP };
}
const across = (box, n, gap = 24) => {
  const w = (box.w - gap * (n - 1)) / n;
  return Array.from({ length: n }, (_, i) => ({ x: box.x + i * (w + gap), y: box.y, w, h: box.h }));
};
const down = (box, n, gap = 12) => {
  const h = (box.h - gap * (n - 1)) / n;
  return Array.from({ length: n }, (_, i) => ({ x: box.x, y: box.y + i * (h + gap), w: box.w, h }));
};
const hT = (h, t, pal) => [{ text: h, fs: TYPE.body - 4, b: true, c: pal.accentOnCard }, { text: t, fs: TYPE.label + 2, before: 6 }];

function textBlock(sl, b, box, an) {
  const pal = sl.pal, role = b.role || "body";
  const items = arr(b.items).map((x) => "· " + str(x)).join("\n");
  const parts = [{ text: b.h, fs: TYPE.body - 2, b: true, c: pal.accentOnCard }, { text: b.t, fs: role === "lead" ? TYPE.lead : role === "tip" || role === "note" ? TYPE.small - 4 : TYPE.body - 4, b: role === "lead" || role === "question", before: b.h ? 8 : 0 },
    { text: items, fs: TYPE.small - 2, before: 8 }];
  const look = role === "question" ? { fill: pal.card, line: { c: pal.accent, w: 3 }, geom: "roundRect", adj: 8000 }
    : role === "example" ? { fill: pal.soft, geom: "roundRect", adj: 8000 }
      : role === "tip" ? { fill: pal.mark, c: pal.markText, geom: "roundRect", adj: 12000 }
        : role === "note" ? { c: pal.muted } : {};
  const ah = role === "question" && plain(b.a).trim() ? Math.min(110, box.h * 0.35) : 0;
  sl.text(box.x, box.y, box.w, box.h - (ah ? ah + 8 : 0), parts, { valign: "ctr", c: pal.ink, ...look, an });
  if (ah) sl.text(box.x, box.y + box.h - ah, box.w, ah, "예상 답: " + b.a, { fill: pal.soft, geom: "roundRect", adj: 12000, fs: TYPE.small - 4, valign: "ctr", an: { s: sl.step(), fx: "fade" } });
}
function quizBlock(sl, q, box) {
  const pal = sl.pal, opts = arr(q.options).slice(0, 5);
  const qh = Math.min(120, box.h * 0.3);
  sl.text(box.x, box.y, box.w, qh, q.q, { fs: TYPE.body - 4, b: true, valign: "ctr" });
  const exH = plain(q.explain).trim() ? Math.min(80, box.h * 0.2) : 0;
  const list = down({ x: box.x, y: box.y + qh + 8, w: box.w, h: box.h - qh - 8 - (exH ? exH + 8 : 0) }, Math.max(1, opts.length), 8);
  const step = Number.isInteger(q.answer) && q.answer >= 0 && opts[q.answer] ? sl.step() : 0;
  opts.forEach((o, i) => {
    const r = list[i];
    sl.text(r.x, r.y, r.w, r.h, (i + 1) + ". " + str(o), { fill: pal.card, line: { c: pal.line, w: 2 }, geom: "roundRect", adj: 12000, fs: TYPE.small - 2, valign: "ctr", c: pal.inkOnCard });
    if (step && i === q.answer) sl.shape(r.x - 4, r.y - 4, r.w + 8, r.h + 8, { geom: "roundRect", adj: 12000, fill: null, line: { c: pal.accent2, w: 7 }, an: { s: step, fx: "pop" }, name: "정답 표시" });
  });
  if (step && exH) sl.text(box.x, box.y + box.h - exH, box.w, exH, "정답 " + (q.answer + 1) + "번 — " + q.explain, { fill: pal.soft, geom: "roundRect", adj: 16000, fs: TYPE.label, b: true, valign: "ctr", an: { s: step, fx: "fade" } });
}
function diagram(sl, b, box) {
  const pal = sl.pal;
  switch (b.shape) {
    case "route": {
      const stops = arr(b.stops).slice(0, 5);
      across(box, Math.max(1, stops.length), 8).forEach((c, i) => sl.text(c.x, c.y, c.w, c.h, [{ text: stops[i].h, fs: TYPE.body - 6, b: true }, { text: stops[i].t, fs: TYPE.label },
        { text: stops[i].ex, fs: TYPE.label - 4, c: pal.muted }], { geom: i ? "chevron" : "homePlate", adj: 15000, fill: i % 2 ? pal.soft : pal.card, line: { c: pal.accent, w: 2 }, align: "ctr", valign: "ctr", pad: 36, an: sl.reveal ? { s: sl.step(), fx: "rise" } : undefined }));
      return;
    }
    case "hub": {
      const around = arr(b.around).slice(0, 6), d = Math.min(box.w, box.h) * 0.42;
      const cx = box.x + box.w / 2, cy = box.y + box.h / 2;
      const pos = around.map((_, i) => { const t = -Math.PI / 2 + i * 2 * Math.PI / around.length; return { x: cx + Math.cos(t) * box.w * 0.34, y: cy + Math.sin(t) * box.h * 0.36 }; });
      pos.forEach((p) => sl.line(cx, cy, p.x, p.y, { c: pal.accent, w: 3 }));
      sl.text(cx - d / 2, cy - d / 2, d, d, b.center, { geom: "ellipse", fill: pal.accent, c: pal.accentInk, b: true, fs: TYPE.body, align: "ctr", valign: "ctr" });
      const cw = Math.min(300, box.w * 0.3), chh = Math.min(130, box.h * 0.28);
      around.forEach((it, i) => sl.text(pos[i].x - cw / 2, pos[i].y - chh / 2, cw, chh, hT(it.h, it.t, pal), { fill: pal.card, line: { c: pal.line, w: 2 }, geom: "roundRect", adj: 12000, align: "ctr", valign: "ctr", c: pal.inkOnCard }));
      return;
    }
    case "tree": {
      sl.text(box.x, box.y, box.w, 70, b.root, { fill: pal.accent, c: pal.accentInk, b: true, fs: TYPE.body, geom: "roundRect", adj: 16000, align: "ctr", valign: "ctr" });
      const br = arr(b.branches).slice(0, 4);
      across({ x: box.x, y: box.y + 90, w: box.w, h: box.h - 90 }, Math.max(1, br.length)).forEach((c, i) => {
        sl.line(box.x + box.w / 2, box.y + 70, c.x + c.w / 2, c.y, { c: pal.accent, w: 3 });
        sl.text(c.x, c.y, c.w, c.h, [{ text: br[i].h, fs: TYPE.body - 6, b: true, c: pal.accentOnCard }, ...arr(br[i].items).slice(0, 3).map((t) => ({ text: "· " + str(t), fs: TYPE.label }))],
          { fill: pal.card, line: { c: pal.line, w: 2 }, geom: "roundRect", adj: 8000, c: pal.inkOnCard });
      });
      return;
    }
    case "venn": {
      const w = box.w * 0.58;
      sl.shape(box.x, box.y, w, box.h, { geom: "ellipse", fill: { ...pal.accent, a: 0.18 }, line: { c: pal.accent, w: 3 } });
      sl.shape(box.x + box.w - w, box.y, w, box.h, { geom: "ellipse", fill: { ...pal.accent2, a: 0.18 }, line: { c: pal.accent2, w: 3 } });
      const list = (side) => [{ text: side && side.h, fs: TYPE.body - 6, b: true }, ...arr(side && side.items).slice(0, 3).map((t) => ({ text: str(t), fs: TYPE.label }))];
      sl.text(box.x + w * 0.12, box.y + box.h * 0.2, box.w - w - 20, box.h * 0.6, list(b.left), { align: "ctr", valign: "ctr" });
      sl.text(box.x + box.w - w * 0.12 - (box.w - w - 20), box.y + box.h * 0.2, box.w - w - 20, box.h * 0.6, list(b.right), { align: "ctr", valign: "ctr" });
      sl.text(box.x + box.w - w, box.y + box.h * 0.25, 2 * w - box.w, box.h * 0.5, [{ text: "공통", fs: TYPE.label, b: true }, ...arr(b.both).slice(0, 3).map((t) => ({ text: str(t), fs: TYPE.label }))], { align: "ctr", valign: "ctr" });
      return;
    }
    case "cause": {
      const causes = arr(b.causes).slice(0, 3), effects = arr(b.effects).slice(0, 3);
      const cols = across(box, effects.length ? 3 : 2, 60);
      down(cols[0], Math.max(1, causes.length)).forEach((r, i) => sl.text(r.x, r.y, r.w, r.h, causes[i], { fill: pal.card, line: { c: pal.line, w: 2 }, geom: "roundRect", adj: 12000, fs: TYPE.small - 2, align: "ctr", valign: "ctr", c: pal.inkOnCard }));
      sl.line(cols[0].x + cols[0].w, box.y + box.h / 2, cols[1].x, box.y + box.h / 2, { c: pal.accent, w: 5, head: true });
      sl.text(cols[1].x, box.y + box.h * 0.25, cols[1].w, box.h * 0.5, b.result, { fill: pal.accent, c: pal.accentInk, b: true, fs: TYPE.body - 4, geom: "roundRect", adj: 12000, align: "ctr", valign: "ctr" });
      if (effects.length) {
        sl.line(cols[1].x + cols[1].w, box.y + box.h / 2, cols[2].x, box.y + box.h / 2, { c: pal.accent, w: 5, head: true });
        down(cols[2], effects.length).forEach((r, i) => sl.text(r.x, r.y, r.w, r.h, effects[i], { fill: pal.soft, geom: "roundRect", adj: 12000, fs: TYPE.small - 2, align: "ctr", valign: "ctr" }));
      }
      return;
    }
    case "matrix": {
      const head = arr(b.cols).map(str), body = arr(b.rows).slice(0, 5).map((r) => arr(r).map(str));
      if (head.length || body.length) sl.table(box.x, box.y, box.w, [head.length ? head : body[0].map(() => ""), ...body], { hl: Number.isInteger(b.hl) ? b.hl : undefined, maxH: box.h });
      return;
    }
    case "pie": case "dial": {
      const parts = arr(b.parts).slice(0, 6);
      const total = parts.reduce((s, p) => s + (+(p.value != null ? p.value : p.min) || 0), 0) || 1;
      const unit = b.shape === "dial" ? "분" : str(b.unit);
      const lines = parts.map((p) => { const v = +(p.value != null ? p.value : p.min) || 0; return str(p.label) + "  " + v + unit + " (" + Math.round(v * 100 / total) + "%)"; });
      sl.text(box.x, box.y, box.w, box.h, [{ text: b.center || (b.shape === "dial" ? "시간 나누기" : "비율"), fs: TYPE.body - 4, b: true, c: pal.accentOnCard }, ...lines.map((t) => ({ text: t, fs: TYPE.small - 2 }))],
        { fill: pal.card, line: { c: pal.line, w: 2 }, geom: "roundRect", adj: 6000, valign: "ctr", c: pal.inkOnCard });
      return;
    }
    default:
      sl.text(box.x, box.y, box.w, box.h, "[도식: " + str(b.shape) + "]", { fill: pal.soft, align: "ctr", valign: "ctr", c: pal.muted, fs: TYPE.label });
  }
}
function itemsGrid(sl, list, box, render) {
  across(box, Math.max(1, list.length)).forEach((c, i) => render(list[i], c, i));
}

function block(sl, b, box) {
  const pal = sl.pal;
  const an = Number.isInteger(b.step) && b.step > 0 ? { s: b.step, fx: "rise" } : undefined;
  switch (b.kind) {
    case "text": return textBlock(sl, b, box, an);
    case "pic": return sl.picture(box, b.image, { an });
    case "sim": return sl.simBox(box, b.sim || {}, b.caption);
    case "quiz": return quizBlock(sl, b, box);
    case "diagram": return diagram(sl, b, box);
    case "cards":
      return itemsGrid(sl, arr(b.items).slice(0, 4), box, (it, c) => {
        const ph = it.image && it.image.src ? c.h * 0.45 : 0;
        if (ph) sl.picture({ x: c.x, y: c.y, w: c.w, h: ph }, it.image);
        sl.text(c.x, c.y + ph, c.w, c.h - ph, [...hT(it.h, it.t, pal), { text: it.tip, fs: TYPE.label - 2, c: pal.muted, before: 6 }],
          { fill: pal.card, line: { c: pal.line, w: 2 }, geom: "roundRect", adj: 8000, align: "ctr", valign: "ctr", c: pal.inkOnCard, an });
      });
    case "steps":
      return down(box, Math.max(1, arr(b.items).slice(0, 5).length)).forEach((r, i) => {
        const it = arr(b.items)[i];
        sl.badge(r.x, r.y + (r.h - 48) / 2, 48, i + 1, { fs: 22 });
        sl.text(r.x + 64, r.y, r.w - 64, r.h, [{ text: it.t, fs: TYPE.small }, { text: it.who, fs: TYPE.label - 2, c: pal.muted }], { valign: "ctr", an: b.each ? { s: sl.step(), fx: "rise" } : an });
      });
    case "strip":
      return itemsGrid(sl, arr(b.items).slice(0, 3), box, (it, c) => sl.text(c.x, c.y, c.w, c.h, [{ text: it.label, fs: TYPE.label, b: true, c: pal.accentInk }, { text: it.t, fs: TYPE.small - 4, c: pal.accentInk }],
        { fill: pal.accent, geom: "roundRect", adj: 12000, valign: "ctr", align: "ctr" }));
    case "gallery":
      return itemsGrid(sl, arr(b.items).slice(0, 4), box, (it, c) => sl.picture(c, { ...(it.image || {}), caption: it.cap || (it.image && it.image.caption) }));
    case "choice": {
      const opts = arr(b.options).slice(0, 3);
      sl.text(box.x, box.y, box.w, 80, b.q, { fs: TYPE.body, b: true, valign: "ctr" });
      const actH = plain(b.actual).trim() ? 90 : 0;
      itemsGrid(sl, opts, { x: box.x, y: box.y + 96, w: box.w, h: box.h - 96 - (actH ? actH + 12 : 0) }, (o, c) => sl.text(c.x, c.y, c.w, c.h, hT(o.h, o.t, pal),
        { fill: pal.card, line: { c: pal.accent, w: 3 }, geom: "roundRect", adj: 8000, align: "ctr", valign: "ctr", c: pal.inkOnCard }));
      if (actH) sl.text(box.x, box.y + box.h - actH, box.w, actH, "실제로는: " + b.actual, { fill: pal.soft, geom: "roundRect", adj: 12000, fs: TYPE.small - 2, valign: "ctr", an: { s: sl.step(), fx: "fade" } });
      return;
    }
    case "sources": {
      const qh = plain(b.q).trim() ? 140 : 0;
      itemsGrid(sl, [b.left || {}, b.right || {}], { ...box, h: box.h - (qh ? qh + 12 : 0) }, (it, c) => sl.text(c.x, c.y, c.w, c.h,
        [{ text: it.label, fs: TYPE.label, b: true, c: pal.accentOnCard }, { text: it.t, fs: TYPE.small - 2, before: 6 }, { text: it.from ? "— " + it.from : "", fs: TYPE.label - 4, c: pal.muted, align: "r" }],
        { fill: pal.card, line: { c: pal.line, w: 2 }, geom: "roundRect", adj: 6000, c: pal.inkOnCard }));
      if (qh) sl.question(box.x, box.y + box.h - qh, box.w, qh, { q: b.q, a: b.a });
      return;
    }
    case "lanes": {
      const cols = arr(b.cols).slice(0, 5);
      const lab = 150;
      sl.text(box.x, box.y + 70, lab - 12, (box.h - 70) / 2 - 6, b.top, { fill: pal.accent, c: pal.accentInk, b: true, fs: TYPE.label, align: "ctr", valign: "ctr", geom: "roundRect", adj: 12000 });
      sl.text(box.x, box.y + 70 + (box.h - 70) / 2, lab - 12, (box.h - 70) / 2 - 6, b.bottom, { fill: pal.accent2, c: pal.accentInk, b: true, fs: TYPE.label, align: "ctr", valign: "ctr", geom: "roundRect", adj: 12000 });
      itemsGrid(sl, cols, { x: box.x + lab, y: box.y, w: box.w - lab, h: box.h }, (c0, c, i) => {
        sl.text(c.x, c.y, c.w, 60, c0.when, { fs: TYPE.label, b: true, align: "ctr", valign: "ctr", c: pal.accentText });
        const hh = (c.h - 70) / 2 - 6;
        sl.text(c.x, c.y + 70, c.w, hh, c0.top, { fill: pal.card, line: { c: pal.line, w: 2 }, fs: TYPE.label, align: "ctr", valign: "ctr", c: pal.inkOnCard, an: sl.reveal ? { s: sl.step(), fx: "rise" } : undefined });
        sl.text(c.x, c.y + 76 + hh, c.w, hh, c0.bottom, { fill: pal.soft, fs: TYPE.label, align: "ctr", valign: "ctr" });
      });
      return;
    }
    case "quiz2":
      return itemsGrid(sl, arr(b.items).slice(0, 2), box, (q, c) => quizBlock(sl, q, c));
    case "people":
      return itemsGrid(sl, arr(b.items).slice(0, 3), box, (p, c) => {
        const ph = p.image && p.image.src ? c.h * 0.5 : 0;
        if (ph) sl.picture({ x: c.x, y: c.y, w: c.w, h: ph }, p.image);
        sl.text(c.x, c.y + ph, c.w, c.h - ph, [{ text: p.name, fs: TYPE.body - 2, b: true, c: pal.accentOnCard }, { text: p.years, fs: TYPE.label - 2, c: pal.muted }, { text: p.feat, fs: TYPE.small - 4, before: 8 }],
          { fill: pal.card, line: { c: pal.line, w: 2 }, geom: "roundRect", adj: 8000, align: "ctr", valign: "ctr", c: pal.inkOnCard });
      });
    case "map":
      return sl.text(box.x, box.y, box.w, box.h, "[지도는 이 버전에서 그리지 않습니다]", { fill: pal.soft, align: "ctr", valign: "ctr", c: pal.muted, fs: TYPE.label });
    default:
      sl.warn("free 요소 '" + str(b.kind) + "'는 PPTX로 옮기지 못해 뺐습니다.");
  }
}

/** free 장면: 공통 틀 + 격자 위 요소들 */
export function freeScene(sl) {
  const area = sl.frame();
  /* 요소의 step(클릭 공개 순서) 다음에 정답·예상 답이 나오게 클릭 번호를 그 뒤에서 센다 */
  sl.clicks = Math.max(0, ...arr(sl.s.blocks).map((b) => (b && Number.isInteger(b.step) ? b.step : 0)));
  arr(sl.s.blocks).slice(0, 6).forEach((b) => { if (b && typeof b === "object") block(sl, b, cell(area, b.at)); });
}

/* 덱 JSON 장면 → PPTX 조각. 장면 종류(docs/schema.md)마다 엔진의 고정 자리(design-rules.js FRAME)와 글자 단계(TYPE)를 따라
   글 상자·도형·그림·표를 놓는다. 정답·예상 답·카드 뒷면·풀이 단계는 클릭하면 나오게 한다(PowerPoint 애니메이션). */
import { SlideBuilder, GAP, SW, SH } from "./pptx-slide.js";
import { SAFE, CONTENT_W, TYPE, plain, linesFor } from "./pptx-layout.js";
import { freeScene } from "./pptx-free.js";

const arr = (v) => (Array.isArray(v) ? v : []);
const str = (v) => (v == null ? "" : String(v));
const NUM = ["①", "②", "③", "④", "⑤", "⑥", "⑦", "⑧"];
/** 여러 칸을 같은 너비로 나란히 */
export function columns(area, n, gap = 40) {
  const w = (area.w - gap * (n - 1)) / n;
  return Array.from({ length: n }, (_, i) => ({ x: area.x + i * (w + gap), y: area.y, w, h: area.h }));
}
/** 여러 줄을 같은 높이로 */
export function rows(area, n, gap = GAP, maxH = 9999) {
  const h = Math.min(maxH, (area.h - gap * (n - 1)) / n);
  return Array.from({ length: n }, (_, i) => ({ x: area.x, y: area.y + i * (h + gap), w: area.w, h }));
}
const revealAn = (sl) => (sl.reveal ? { s: sl.step(), fx: "rise" } : undefined);

/* ---------- 표지형 (틀 없음) ---------- */
function cover(sl) {
  const s = sl.s, pal = sl.pal;
  sl.bg = pal.accent;
  const hasPic = s.image && (s.image.src || (s.image.sim && s.image.sim.kind));
  const w = hasPic ? 760 : 1360, x = 120;
  if (hasPic) sl.picture({ x: 940, y: 110, w: 560, h: 680 }, s.image);
  sl.text(x, 110, w, 48, s.kicker, { fs: TYPE.label + 4, c: pal.accentInk, b: true });
  const kt = s.anim && s.anim.kt ? { s: 0, auto: true, fx: "kt-" + s.anim.kt, dur: 800 } : undefined;
  sl.text(x, 170, w, 220, s.big, { fs: TYPE.hero, c: pal.pop, b: true, lh: 1.05, an: kt, min: 80 });
  sl.text(x, 410, w, 200, s.title, { fs: 72, c: pal.accentInk, b: true, lh: 1.15, title: true, min: 40, strongC: pal.pop });
  sl.text(x, 620, w, 100, s.subtitle, { fs: TYPE.body, c: pal.accentInk });
  arr(s.tags).slice(0, 3).forEach((t, i) => sl.text(x + i * 230, 750, 210, 56, t, { fs: TYPE.label, b: true, c: pal.accentInk, line: { c: pal.accentInk, w: 2 }, geom: "roundRect", adj: 50000, align: "ctr", valign: "ctr", pad: 4 }));
}
function section(sl) {
  const s = sl.s, pal = sl.pal;
  sl.bg = pal.accent;
  const hasPic = s.image && (s.image.src || (s.image.sim && s.image.sim.kind));
  const w = hasPic ? 760 : 1360;
  if (hasPic) sl.picture({ x: 940, y: 140, w: 560, h: 620 }, s.image);
  sl.text(120, 230, w, 56, s.label, { fs: TYPE.lead - 8, c: pal.pop, b: true });
  sl.text(120, 300, w, 260, s.title, { fs: TYPE.display, c: pal.accentInk, b: true, lh: 1.1, title: true, min: 48 });
  sl.text(120, 590, w, 140, s.text, { fs: TYPE.body, c: pal.accentInk });
}
function finale(sl) {
  const s = sl.s, pal = sl.pal;
  sl.bg = pal.accent;
  sl.text(120, 220, 1360, 200, s.title, { fs: 80, c: pal.accentInk, b: true, align: "ctr", valign: "b", title: true, min: 44 });
  sl.text(170, 450, 1260, 180, s.message, { fs: TYPE.lead, c: pal.accentInk, align: "ctr" });
  sl.text(120, 700, 1360, 60, s.sign, { fs: TYPE.body - 4, c: pal.pop, b: true, align: "ctr" });
}
function kinetic(sl) {
  const s = sl.s, pal = sl.pal;
  const lines = arr(s.lines).slice(0, 4).map(str);
  const fs = lines.length <= 2 ? TYPE.display : lines.length === 3 ? 80 : TYPE.title;
  sl.text(120, 150, 1360, 50, s.kicker, { fs: TYPE.label + 4, c: pal.accentText, b: true, align: "ctr" });
  const lh = fs * 1.35, top = (SH - lh * lines.length) / 2;
  const fx = "kt-" + (["rise", "pop", "type", "stamp"].includes(s.style) ? s.style : "rise");
  lines.forEach((t, i) => sl.text(100, top + i * lh, 1400, lh, t, { fs, b: true, c: pal.ink, align: "ctr", valign: "ctr", title: i === 0, min: 40,
    an: { s: 0, auto: true, fx, delay: i * 450, dur: 600 } }));
  sl.text(120, top + lh * lines.length + 24, 1360, 60, s.sub, { fs: TYPE.body, c: pal.muted, align: "ctr" });
}

/* ---------- 본문 장면 ---------- */
function goals(sl) {
  const s = sl.s, pal = sl.pal, a = sl.frame();
  let y = a.y;
  if (s.standard && (s.standard.code || s.standard.text)) {
    sl.text(a.x, y, a.w, 80, "[" + str(s.standard.code) + "] " + str(s.standard.text), { fs: TYPE.label, c: pal.muted, fill: pal.soft, geom: "roundRect", adj: 12000, valign: "ctr" });
    y += 96;
  }
  const flow = arr(s.flow).slice(0, 5);
  const itemsArea = { x: a.x, y, w: a.w, h: a.y + a.h - y - (flow.length ? 190 : 0) };
  rows(itemsArea, Math.max(1, arr(s.items).length), GAP, 120).forEach((r, i) => {
    const t = arr(s.items)[i]; if (!t) return;
    sl.badge(r.x, r.y + (r.h - 64) / 2, 64, i + 1);
    sl.text(r.x + 88, r.y, r.w - 88, r.h, t, { fs: TYPE.lead, b: true, valign: "ctr" });
  });
  if (flow.length) {
    columns({ x: a.x, y: a.y + a.h - 160, w: a.w, h: 160 }, flow.length, 12).forEach((c, i) => {
      sl.text(c.x, c.y, c.w, c.h, [{ text: flow[i].h, fs: TYPE.body - 4, b: true }, { text: flow[i].t, fs: TYPE.label }],
        { geom: i ? "chevron" : "homePlate", adj: 18000, fill: i % 2 ? pal.soft : pal.card, line: { c: pal.accent, w: 2 }, align: "ctr", valign: "ctr", pad: 40 });
    });
  }
}
function question(sl) {
  const s = sl.s, pal = sl.pal, a = sl.frame();
  let y = a.y;
  const nums = arr(s.nums).slice(0, 3);
  if (nums.length) {
    columns({ x: a.x, y, w: a.w, h: 190 }, nums.length).forEach((c, i) => sl.card(c.x, c.y, c.w, c.h,
      [{ text: nums[i].v, fs: TYPE.q + 10, b: true, c: pal.accentOnCard }, { text: nums[i].t, fs: TYPE.label }], { align: "ctr", valign: "ctr" }));
    y += 214;
  }
  if (s.lead) { sl.text(a.x, y, a.w, 90, s.lead, { fs: TYPE.body, c: pal.muted }); y += 100; }
  sl.question(a.x, y, a.w, a.y + a.h - y, s.question);
}
function content(sl) {
  const s = sl.s, a = sl.frame();
  const split = sl.splitForImage(a, s.image);
  const t = split.text;
  let y = t.y;
  if (s.lead) { sl.text(t.x, y, t.w, 70, s.lead, { fs: TYPE.body - 2, c: sl.pal.muted }); y += 84; }
  const qH = s.question && s.question.q ? 190 : 0;
  const items = arr(s.items).slice(0, 6);
  rows({ x: t.x, y, w: t.w, h: t.y + t.h - y - (qH ? qH + GAP : 0) }, Math.max(1, items.length), 16, 130).forEach((r, i) => {
    if (!items[i]) return;
    const an = revealAn(sl);
    sl.shape(r.x, r.y + r.h / 2 - 8, 16, 16, { fill: sl.pal.accent, an });
    sl.text(r.x + 36, r.y, r.w - 36, r.h, items[i], { fs: TYPE.body, valign: "ctr", an });
  });
  if (qH) sl.question(t.x, t.y + t.h - qH, t.w, qH, s.question);
  if (split.pic) sl.picture(split.pic, s.image);
}
function timeline(sl) {
  const s = sl.s, pal = sl.pal, a = sl.frame();
  const split = sl.splitForImage(a, s.image, 0.34);
  const t = split.text, list = arr(s.rows).slice(0, 6);
  const qH = s.question && s.question.q ? 170 : 0;
  const lineY = t.y + 90;
  sl.line(t.x, lineY, t.x + t.w, lineY, { c: pal.accent, w: 6 });
  columns({ x: t.x, y: t.y, w: t.w, h: t.h - qH }, Math.max(1, list.length), 24).forEach((c, i) => {
    const r = list[i]; if (!r) return;
    const an = revealAn(sl), hl = !!r.hl;
    sl.text(c.x, t.y, c.w, 56, r.date, { fs: TYPE.body - 4, b: true, c: hl ? pal.accent2 : pal.accentText, align: "ctr", an });
    sl.shape(c.x + c.w / 2 - 16, lineY - 16, 32, 32, { geom: "ellipse", fill: hl ? pal.accent2 : pal.accent, line: { c: pal.sheet, w: 4 }, an });
    sl.card(c.x, lineY + 40, c.w, c.h - 130, r.text, { fs: TYPE.small, align: "ctr", valign: "ctr", b: hl, line: { c: hl ? pal.accent2 : pal.line, w: hl ? 4 : 2 }, an });
  });
  if (qH) sl.question(t.x, t.y + t.h - qH, t.w, qH, s.question);
  if (split.pic) sl.picture(split.pic, s.image);
}
function cards(sl) {
  const s = sl.s, pal = sl.pal, a = sl.frame();
  const split = sl.splitForImage(a, s.image, 0.34);
  const t = split.text;
  let y = t.y;
  if (s.lead) { sl.text(t.x, y, t.w, 64, s.lead, { fs: TYPE.body - 4, c: pal.muted }); y += 76; }
  const list = arr(s.cards).slice(0, 4);
  columns({ x: t.x, y, w: t.w, h: t.y + t.h - y }, Math.max(1, list.length), 32).forEach((c, i) => {
    const cd = list[i]; if (!cd) return;
    const backH = cd.back ? Math.round(c.h * 0.36) : 0;
    sl.card(c.x, c.y, c.w, c.h - backH - (backH ? 12 : 0), [{ text: cd.h, fs: TYPE.lead - 4, b: true, c: pal.accentOnCard }, { text: cd.t, fs: TYPE.small, before: 12 }],
      { align: "ctr", valign: "ctr", line: { c: pal.accent, w: 3 } });
    if (cd.back) sl.text(c.x, c.y + c.h - backH, c.w, backH, cd.back, { fill: pal.accent, c: pal.accentInk, geom: "roundRect", adj: 10000, fs: TYPE.small - 2, b: true,
      align: "ctr", valign: "ctr", an: { s: sl.step(), fx: "fade" } });
  });
  if (split.pic) sl.picture(split.pic, s.image);
}
function compare(sl) {
  const s = sl.s, pal = sl.pal, a = sl.frame();
  const split = sl.splitForImage(a, s.image, 0.3);
  const t = split.text;
  const [L, R] = columns(t, 2, 120);
  [[L, s.left, pal.accent], [R, s.right, pal.accent2]].forEach(([c, side, col]) => {
    if (!side) return;
    sl.text(c.x, c.y, c.w, 84, side.h, { fill: col, c: sl.pal.accentInk, b: true, fs: TYPE.lead, geom: "roundRect", adj: 16000, align: "ctr", valign: "ctr" });
    sl.shape(c.x, c.y + 96, c.w, c.h - 96, { geom: "roundRect", adj: 6000, line: { c: col, w: 3 } });
    const items = arr(side.items).slice(0, 5);
    rows({ x: c.x + 24, y: c.y + 116, w: c.w - 48, h: c.h - 136 }, Math.max(1, items.length), 12, 110).forEach((r, i) => {
      if (items[i]) sl.text(r.x, r.y, r.w, r.h, items[i], { fs: TYPE.body - 2, valign: "ctr", align: "ctr", c: pal.inkOnCard });
    });
  });
  sl.text(L.x + L.w + 20, t.y + t.h / 2 - 40, 80, 80, s.vs || "vs", { geom: "ellipse", fill: pal.ink, c: pal.sheet, b: true, fs: TYPE.label, align: "ctr", valign: "ctr", pad: 0 });
  if (split.pic) sl.picture(split.pic, s.image);
}
function flow(sl) {
  const s = sl.s, pal = sl.pal, a = sl.frame();
  const split = sl.splitForImage(a, s.image, 0.3);
  const t = split.text;
  let y = t.y;
  if (s.lead) { sl.text(t.x, y, t.w, 64, s.lead, { fs: TYPE.body - 4, c: pal.muted }); y += 76; }
  const list = arr(s.steps).slice(0, 5);
  columns({ x: t.x, y, w: t.w, h: t.y + t.h - y }, Math.max(1, list.length), 8).forEach((c, i) => {
    const st = list[i]; if (!st) return;
    const an = revealAn(sl);
    sl.text(c.x, c.y, c.w, 120, st.h, { geom: i ? "chevron" : "homePlate", adj: 22000, fill: i % 2 ? pal.accent2 : pal.accent, c: pal.accentInk, b: true,
      fs: TYPE.body - 2, align: "ctr", valign: "ctr", pad: 44, an });
    sl.card(c.x + 10, c.y + 140, c.w - 30, Math.min(260, c.h - 140), st.t, { fs: TYPE.small, align: "ctr", valign: "ctr", an });
  });
  if (split.pic) sl.picture(split.pic, s.image);
}
function image(sl) {
  const s = sl.s, pal = sl.pal, a = sl.frame();
  const side = arr(s.boxes).length || (s.question && s.question.q) ? 460 : 0;
  const pic = { x: a.x, y: a.y, w: a.w - (side ? side + 40 : 0), h: a.h };
  const placed = sl.picture(pic, s.image);
  /* 사진 위 번호(spots): 그린 그림 자리 기준 % */
  const box = placed && placed.t === "pic" ? placed : null;
  arr(s.spots).slice(0, 6).forEach((sp, i) => {
    if (!box) return;
    sl.badge(box.x + box.w * (+sp.x || 0) / 100 - 26, box.y + box.h * (+sp.y || 0) / 100 - 26, 52, i + 1, { fill: pal.accent2, an: revealAn(sl) });
  });
  if (!side) return;
  const sx = a.x + a.w - side;
  let y = a.y;
  const spotText = arr(s.spots).map((sp, i) => NUM[i] + " " + str(sp.h) + (sp.t ? ": " + sp.t : "")).join("\n");
  const boxes = arr(s.boxes).slice(0, 2).map((b) => ({ text: (b.h ? "**" + b.h + "**\n" : "") + str(b.t) }));
  if (spotText) boxes.unshift({ text: spotText });
  const qH = s.question && s.question.q ? 240 : 0;
  rows({ x: sx, y, w: side, h: a.h - (qH ? qH + GAP : 0) }, Math.max(1, boxes.length), GAP, 260).forEach((r, i) => {
    if (boxes[i]) sl.card(r.x, r.y, r.w, r.h, boxes[i].text, { fs: TYPE.small, valign: "ctr" });
  });
  if (qH) sl.question(sx, a.y + a.h - qH, side, qH, s.question);
}
function embed(sl) {
  const s = sl.s, pal = sl.pal, a = sl.frame();
  let y = a.y;
  if (s.lead) { sl.text(a.x, y, a.w, 90, s.lead, { fs: TYPE.body, c: pal.muted }); y += 104; }
  const qH = s.question && s.question.q ? 200 : 0;
  const url = str(s.url);
  sl.text(a.x, y, a.w, a.y + a.h - y - (qH ? qH + GAP : 0), [{ text: "▶ 영상·웹 자료", fs: TYPE.lead, b: true, c: pal.accentOnCard },
    { text: url ? "[" + url + "](" + url + ")" : "(주소 없음)", fs: TYPE.small, before: 16 }, { text: "누르면 인터넷 창에서 열립니다(인터넷 연결 필요).", fs: TYPE.label, c: pal.muted, before: 12 }],
  { fill: pal.card, line: { c: pal.line, w: 2 }, geom: "roundRect", adj: 6000, align: "ctr", valign: "ctr", c: pal.inkOnCard });
  if (qH) sl.question(a.x, a.y + a.h - qH, a.w, qH, s.question);
}
function numbers(sl) {
  const s = sl.s, pal = sl.pal, a = sl.frame();
  let y = a.y;
  if (s.lead) { sl.text(a.x, y, a.w, 64, s.lead, { fs: TYPE.body - 4, c: pal.muted }); y += 80; }
  const list = arr(s.nums).slice(0, 4);
  columns({ x: a.x, y, w: a.w, h: Math.min(420, a.y + a.h - y) }, Math.max(1, list.length), 32).forEach((c, i) => {
    const n = list[i]; if (!n) return;
    sl.card(c.x, c.y, c.w, c.h, [{ text: n.v, fs: TYPE.hero - 40, b: true, c: pal.accentOnCard }, { text: n.t, fs: TYPE.small, before: 16 }],
      { align: "ctr", valign: "ctr", an: { s: 0, auto: true, fx: "pop", delay: i * 250, dur: 500 } });
  });
}
function chart(sl) {
  const s = sl.s, pal = sl.pal, a = sl.frame();
  const data = arr(s.data).filter((d) => d && isFinite(+d.value)).slice(0, 8);
  if (!data.length) return;
  const max = Math.max(...data.map((d) => Math.max(+d.value, +d.target || 0)), 1);
  const base = a.y + a.h - 60, top = a.y + 60, hMax = base - top;
  const unit = str(s.unit);
  sl.line(a.x, base, a.x + a.w, base, { c: pal.ink, w: 3 });
  const cols = columns({ x: a.x + 40, y: a.y, w: a.w - 80, h: a.h }, data.length, 40);
  const pts = [];
  data.forEach((d, i) => {
    const c = cols[i], h = Math.max(4, hMax * (+d.value) / max);
    const bw = Math.min(160, c.w), bx = c.x + (c.w - bw) / 2;
    const val = String(d.value) + unit;
    if (s.chartType === "line") {
      pts.push({ x: c.x + c.w / 2, y: base - h });
      sl.shape(c.x + c.w / 2 - 14, base - h - 14, 28, 28, { geom: "ellipse", fill: pal.accent });
    } else {
      sl.shape(bx, base - h, bw, h, { fill: d.target ? pal.accent2 : pal.accent, an: { s: 0, auto: true, fx: "grow", delay: i * 200, dur: 700 } });
    }
    sl.text(c.x - 20, base - h - 56, c.w + 40, 48, val, { fs: TYPE.label + 4, b: true, align: "ctr", c: pal.ink });
    sl.text(c.x - 20, base + 8, c.w + 40, 48, d.label, { fs: TYPE.label, align: "ctr", c: pal.muted });
    if (+d.target) sl.line(bx - 10, base - hMax * (+d.target) / max, bx + bw + 10, base - hMax * (+d.target) / max, { c: pal.ink, w: 3, dash: "dash" });
  });
  for (let i = 1; i < pts.length; i++) sl.line(pts[i - 1].x, pts[i - 1].y, pts[i].x, pts[i].y, { c: pal.accent, w: 6 });
}
function table(sl) {
  const s = sl.s, a = sl.frame();
  const head = arr(s.cols).map(str);
  const body = arr(s.rows).slice(0, 8).map((r) => arr(r).map(str));
  if (!head.length && !body.length) return;
  sl.table(a.x, a.y, a.w, [head.length ? head : body[0].map(() => ""), ...body], { hl: Number.isInteger(s.hl) ? s.hl : undefined, maxH: a.h });
}
function options(sl) {
  const s = sl.s, pal = sl.pal, a = sl.frame();
  const list = arr(s.columns).slice(0, 3);
  columns(a, Math.max(1, list.length), 32).forEach((c, i) => {
    const o = list[i]; if (!o) return;
    const rec = !!o.rec;
    sl.shape(c.x, c.y, c.w, c.h, { geom: "roundRect", adj: 6000, fill: pal.card, line: { c: rec ? pal.accent : pal.line, w: rec ? 8 : 2 } });
    sl.text(c.x + 20, c.y + 20, c.w - 40, 90, o.h, { fs: TYPE.lead - 4, b: true, c: pal.accentOnCard, align: "ctr", valign: "ctr" });
    if (rec) sl.text(c.x + c.w - 130, c.y - 24, 110, 48, "추천", { fill: pal.accent, c: pal.accentInk, b: true, fs: TYPE.label, geom: "roundRect", adj: 50000, align: "ctr", valign: "ctr", pad: 0 });
    const pts = arr(o.points).slice(0, 4).map((p) => "· " + str(p)).join("\n");
    sl.text(c.x + 28, c.y + 124, c.w - 56, c.h - 124 - (o.cost ? 90 : 20), pts, { fs: TYPE.small, c: pal.inkOnCard });
    if (o.cost) sl.text(c.x + 20, c.y + c.h - 84, c.w - 40, 64, o.cost, { fs: TYPE.label, b: true, fill: pal.soft, align: "ctr", valign: "ctr", geom: "roundRect", adj: 20000 });
  });
}
function source(sl) {
  const s = sl.s, pal = sl.pal, a = sl.frame();
  const src = s.source || {};
  const marks = arr(s.marks).slice(0, 3);
  /* 원문 속 구절을 형광펜으로: 구절이 원문에 그대로 있을 때만 */
  let text = str(src.text);
  marks.forEach((m) => { const p = str(m.phrase); if (p && text.includes(p) && !text.includes("==" + p)) text = text.replace(p, "==" + p + "=="); });
  const [L, R] = columns(a, 2, 40).map((c, i) => (i === 0 ? { ...c, w: a.w * 0.58 } : { ...c, x: a.x + a.w * 0.58 + 40, w: a.w * 0.42 - 40 }));
  sl.text(L.x, L.y, L.w, L.h, [{ text: src.kind ? "〈" + src.kind + "〉" : "", fs: TYPE.label, b: true, c: pal.accentOnCard }, { text, fs: TYPE.body - 2, before: 8 },
    { text: src.from ? "— " + src.from : "", fs: TYPE.label, c: pal.muted, before: 16, align: "r" }],
  { fill: pal.card, line: { c: pal.line, w: 2 }, geom: "roundRect", adj: 4000, lh: 1.5, c: pal.inkOnCard });
  const qs = arr(s.questions).slice(0, 2);
  const parts = marks.length + qs.length;
  if (!parts) return;
  rows(R, parts, 16, 220).forEach((r, i) => {
    if (i < marks.length) {
      const m = marks[i];
      sl.text(r.x, r.y, r.w, r.h, [{ text: "“" + str(m.phrase) + "”", fs: TYPE.label + 2, b: true, c: pal.accentOnCard }, { text: m.note, fs: TYPE.label + 2, before: 6 }],
        { fill: pal.card, line: { c: pal.mark, w: 4 }, geom: "roundRect", adj: 10000, valign: "ctr", c: pal.inkOnCard, an: revealAn(sl) });
    } else {
      const q = qs[i - marks.length];
      sl.question(r.x, r.y, r.w, r.h, { q: q.q, a: q.a });
    }
  });
}
function vocab(sl) {
  const s = sl.s, pal = sl.pal, a = sl.frame();
  const split = sl.splitForImage(a, s.image, 0.32);
  const t = split.text, list = arr(s.words).slice(0, 5);
  rows(t, Math.max(1, list.length), GAP, 190).forEach((r, i) => {
    const w = list[i]; if (!w) return;
    sl.text(r.x, r.y, 300, r.h, w.w, { fill: pal.accent, c: pal.accentInk, b: true, fs: TYPE.lead, geom: "roundRect", adj: 12000, align: "ctr", valign: "ctr" });
    sl.card(r.x + 320, r.y, r.w - 320, r.h, [{ text: w.mean, fs: TYPE.body - 2, b: true }, { text: w.ex ? "예) " + w.ex : "", fs: TYPE.label + 2, c: pal.muted, before: 8 }],
      { valign: "ctr", an: revealAn(sl) });
  });
  if (split.pic) sl.picture(split.pic, s.image);
}
function quiz(sl) {
  const s = sl.s, pal = sl.pal, a = sl.frame();
  let y = a.y;
  const qH = Math.min(150, Math.max(70, linesFor(plain(s.q), a.w, TYPE.lead - 4) * 60));
  sl.text(a.x, y, a.w, qH, s.q, { fs: TYPE.lead - 4, b: true, valign: "ctr" });
  y += qH + 16;
  const bogi = arr(s.bogi).slice(0, 4);
  if (bogi.length) {
    const h = 40 + bogi.length * 46;
    sl.text(a.x, y, a.w, h, [{ text: "〈보기〉", fs: TYPE.label, b: true, align: "ctr" }, ...bogi.map((b, i) => ({ text: "ㄱㄴㄷㄹ"[i] + ". " + str(b), fs: TYPE.small - 2 }))],
      { line: { c: pal.ink, w: 2 }, fill: pal.card, c: pal.inkOnCard });
    y += h + 16;
  }
  const opts = arr(s.options).slice(0, 5);
  const ansH = s.explain || s.answer >= 0 ? 76 : 0;
  const area = { x: a.x, y, w: a.w, h: a.y + a.h - y - (ansH ? ansH + 16 : 0) };
  const two = opts.length >= 4 && opts.every((o) => plain(o).length <= 16);
  const cells = two
    ? rows(area, Math.ceil(opts.length / 2), 16, 110).flatMap((r) => columns(r, 2, 24))
    : rows(area, Math.max(1, opts.length), 12, 96);
  const answer = Number.isInteger(s.answer) ? s.answer : -1;
  opts.forEach((o, i) => {
    const c = cells[i];
    sl.shape(c.x, c.y, c.w, c.h, { geom: "roundRect", adj: 8000, fill: pal.card, line: { c: pal.line, w: 2 } });
    sl.badge(c.x + 12, c.y + (c.h - 52) / 2, 52, i + 1, { fill: pal.soft, c: pal.ink });
    sl.text(c.x + 76, c.y, c.w - 88, c.h, o, { fs: TYPE.body - 4, valign: "ctr", c: pal.inkOnCard });
  });
  if (answer >= 0 && cells[answer]) {
    const c = cells[answer], step = sl.step();
    sl.shape(c.x - 6, c.y - 6, c.w + 12, c.h + 12, { geom: "roundRect", adj: 8000, fill: null, line: { c: pal.accent2, w: 8 }, an: { s: step, fx: "pop" }, name: "정답 표시" });
    sl.text(c.x + c.w - 120, c.y - 22, 110, 44, "정답", { fill: pal.accent2, c: { hex: "FFFFFF", a: 1 }, b: true, fs: TYPE.label, geom: "roundRect", adj: 50000, align: "ctr", valign: "ctr", pad: 0, an: { s: step, fx: "pop" } });
    sl.text(a.x, a.y + a.h - ansH, a.w, ansH, (NUM[answer] || "") + " 정답" + (s.explain ? " — " + s.explain : ""), { fill: pal.soft, geom: "roundRect", adj: 16000, fs: TYPE.small, b: true, valign: "ctr", an: { s: step, fx: "fade" } });
  }
}
function order(sl) {
  const s = sl.s, pal = sl.pal, a = sl.frame();
  let y = a.y;
  if (s.lead) { sl.text(a.x, y, a.w, 60, s.lead, { fs: TYPE.body - 4, c: pal.muted }); y += 72; }
  const items = arr(s.items).slice(0, 6).map((it, i) => ({ ...it, i }));
  /* 섞어서 보여 준다(같은 덱이면 늘 같은 순서): 한 칸씩 밀고 뒤집기 */
  const mixed = items.length > 1 ? items.slice(1).concat(items.slice(0, 1)).reverse() : items;
  const [L, R] = columns({ x: a.x, y, w: a.w, h: a.y + a.h - y }, 2, 60);
  rows(L, Math.max(1, mixed.length), 12, 100).forEach((r, k) => {
    const it = mixed[k]; if (!it) return;
    sl.card(r.x, r.y, r.w, r.h, [{ text: it.t, fs: TYPE.body - 4, b: true }, { text: it.sub || "", fs: TYPE.label, c: pal.muted }], { valign: "ctr" });
  });
  sl.text(R.x, R.y, R.w, 50, "맞는 차례", { fs: TYPE.label + 2, b: true, c: pal.accentText });
  rows({ ...R, y: R.y + 60, h: R.h - 60 }, Math.max(1, items.length), 12, 90).forEach((r, k) => {
    const it = items[k]; if (!it) return;
    const an = { s: sl.step(), fx: "rise" };
    sl.badge(r.x, r.y + (r.h - 52) / 2, 52, k + 1, { an });
    sl.text(r.x + 68, r.y, r.w - 68, r.h, it.t, { fs: TYPE.body - 4, valign: "ctr", fill: pal.soft, geom: "roundRect", adj: 12000, an });
  });
}
function think(sl) {
  const s = sl.s, pal = sl.pal, a = sl.frame();
  let y = a.y;
  if (s.lead) { sl.text(a.x, y, a.w, 80, s.lead, { fs: TYPE.body - 4, b: true, fill: pal.soft, geom: "roundRect", adj: 16000, valign: "ctr", align: "ctr" }); y += 104; }
  const items = arr(s.items).slice(0, 3);
  rows({ x: a.x, y, w: a.w, h: a.y + a.h - y }, Math.max(1, items.length), GAP, 170).forEach((r, i) => {
    if (!items[i]) return;
    sl.badge(r.x, r.y + (r.h - 72) / 2, 72, "Q" + (i + 1), { fs: 28 });
    sl.card(r.x + 96, r.y, r.w - 96, r.h, items[i], { fs: TYPE.lead - 4, b: true, valign: "ctr" });
  });
}
function activity(sl) {
  const s = sl.s, pal = sl.pal, a = sl.frame();
  const info = [["시간", s.time], ["모둠", s.group], ["결과물", s.output], ["준비물", s.materials]].filter((x) => plain(x[1]).trim());
  const sideW = info.length ? 470 : 0;
  const safeH = s.safety ? 80 : 0;
  const L = { x: a.x, y: a.y, w: a.w - (sideW ? sideW + 40 : 0), h: a.h - (safeH ? safeH + 16 : 0) };
  const steps = arr(s.steps).slice(0, 5);
  rows(L, Math.max(1, steps.length), 16, 130).forEach((r, i) => {
    if (!steps[i]) return;
    sl.badge(r.x, r.y + (r.h - 60) / 2, 60, i + 1);
    sl.card(r.x + 80, r.y, r.w - 80, r.h, steps[i], { fs: TYPE.body - 2, valign: "ctr" });
  });
  if (sideW) {
    sl.text(a.x + a.w - sideW, a.y, sideW, L.h, info.flatMap(([k, v], i) => [{ text: k, fs: TYPE.label, b: true, c: pal.accentOnCard, before: i ? 20 : 0 }, { text: v, fs: TYPE.small - 2 }]),
      { fill: pal.card, line: { c: pal.accent, w: 3 }, geom: "roundRect", adj: 6000, c: pal.inkOnCard, valign: "ctr" });
  }
  if (safeH) sl.text(a.x, a.y + a.h - safeH, a.w, safeH, "안전: " + s.safety, { fill: pal.mark, c: pal.markText, b: true, fs: TYPE.small, geom: "roundRect", adj: 20000, valign: "ctr" });
}
function summary(sl) {
  const s = sl.s, a = sl.frame();
  const qH = s.question && s.question.q ? 200 : 0;
  const pts = arr(s.points).slice(0, 4);
  rows({ ...a, h: a.h - (qH ? qH + GAP : 0) }, Math.max(1, pts.length), GAP, 150).forEach((r, i) => {
    if (!pts[i]) return;
    const an = revealAn(sl);
    sl.badge(r.x, r.y + (r.h - 72) / 2, 72, i + 1, { an });
    sl.card(r.x + 96, r.y, r.w - 96, r.h, pts[i], { fs: TYPE.body, valign: "ctr", an });
  });
  if (qH) sl.question(a.x, a.y + a.h - qH, a.w, qH, s.question);
}
function solve(sl) {
  const s = sl.s, pal = sl.pal, a = sl.frame();
  let y = a.y;
  const prob = [s.problem, s.expr].filter((x) => plain(x).trim()).join("\n");
  if (prob) { sl.text(a.x, y, a.w, 120, prob, { fill: pal.card, line: { c: pal.line, w: 2 }, geom: "roundRect", adj: 10000, fs: TYPE.body - 2, valign: "ctr", c: pal.inkOnCard }); y += 140; }
  const ansH = plain(s.answer).trim() ? 84 : 0;
  const steps = arr(s.steps).slice(0, 6);
  rows({ x: a.x + 40, y, w: a.w - 80, h: a.y + a.h - y - (ansH ? ansH + 16 : 0) }, Math.max(1, steps.length), 12, 96).forEach((r, i) => {
    const st = steps[i]; if (!st) return;
    const an = { s: sl.step(), fx: "rise" };
    sl.text(r.x, r.y, r.w - 260, r.h, st.m, { fs: TYPE.lead, b: true, valign: "ctr", an });
    sl.text(r.x + r.w - 240, r.y + (r.h - 56) / 2, 240, 56, st.why, { fill: pal.soft, geom: "roundRect", adj: 50000, fs: TYPE.label, align: "ctr", valign: "ctr", pad: 4, an });
  });
  if (ansH) sl.text(a.x, a.y + a.h - ansH, a.w, ansH, "답: " + s.answer, { fill: pal.accent, c: pal.accentInk, b: true, fs: TYPE.lead - 4, geom: "roundRect", adj: 16000, valign: "ctr", align: "ctr", an: { s: sl.step(), fx: "pop" } });
}
function lab(sl) {
  const s = sl.s, pal = sl.pal, a = sl.frame();
  const safeH = s.safety ? 70 : 0;
  const body = { ...a, h: a.h - (safeH ? safeH + 16 : 0) };
  const L = { ...body, w: body.w * 0.44 }, R = { ...body, x: body.x + body.w * 0.44 + 40, w: body.w * 0.56 - 40 };
  const left = [];
  if (s.predict) left.push({ text: "예상", fs: TYPE.label, b: true, c: pal.accentOnCard }, { text: s.predict, fs: TYPE.small - 2 });
  if (s.materials) left.push({ text: "준비물", fs: TYPE.label, b: true, c: pal.accentOnCard, before: 16 }, { text: s.materials, fs: TYPE.small - 2 });
  const steps = arr(s.steps).slice(0, 5);
  if (steps.length) left.push({ text: "과정", fs: TYPE.label, b: true, c: pal.accentOnCard, before: 16 }, ...steps.map((t, i) => ({ text: (i + 1) + ". " + str(t), fs: TYPE.small - 2 })));
  sl.text(L.x, L.y, L.w, L.h, left, { fill: pal.card, line: { c: pal.line, w: 2 }, geom: "roundRect", adj: 4000, c: pal.inkOnCard });
  const head = arr(s.cols).map(str), rowsData = arr(s.rows).slice(0, 5).map((r) => arr(r).map(str));
  const concH = s.conclusion ? 110 : 0;
  if (head.length) sl.table(R.x, R.y, R.w, [head, ...rowsData], { maxH: R.h - concH - 24 });
  if (concH) sl.text(R.x, R.y + R.h - concH, R.w, concH, [{ text: "결론", fs: TYPE.label, b: true, c: pal.accentText }, { text: s.conclusion, fs: TYPE.small - 2 }],
    { fill: pal.soft, geom: "roundRect", adj: 10000, valign: "ctr" });
  if (safeH) sl.text(a.x, a.y + a.h - safeH, a.w, safeH, "안전: " + s.safety, { fill: pal.mark, c: pal.markText, b: true, fs: TYPE.small - 2, geom: "roundRect", adj: 20000, valign: "ctr" });
}
const ROLE = { S: "주어", V: "동사", O: "목적어", C: "보어" };
function sentence(sl) {
  const s = sl.s, pal = sl.pal, a = sl.frame();
  const chunks = arr(s.chunks).filter(Array.isArray).slice(0, 20);
  /* 덩어리를 줄에 채워 놓는다(글 폭 어림) */
  const fs = TYPE.lead;
  let x = a.x, y = a.y;
  const rowH = 120, step1 = chunks.some((c) => ROLE[c[1]]) ? sl.step() : 0;
  chunks.forEach((c) => {
    const t = str(c[0]), w = Math.max(80, plain(t).length * fs * 0.6 + 40);
    if (x + w > a.x + a.w && x > a.x) { x = a.x; y += rowH; }
    sl.text(x, y, w, 70, t, { fs, b: true, align: "ctr", valign: "ctr", pad: 4 });
    if (ROLE[c[1]]) {
      sl.shape(x + 8, y + 70, w - 16, 5, { fill: pal.accent, an: { s: step1, fx: "wipe" } });
      sl.text(x, y + 78, w, 36, c[1] + " " + ROLE[c[1]], { fs: TYPE.label - 2, c: pal.accentText, b: true, align: "ctr", pad: 0, an: { s: step1, fx: "fade" } });
    }
    x += w + 8;
  });
  y += rowH + 16;
  const layers = [["직독직해", s.lit], ["해석", s.ko], ["문법", arr(s.grammar).join("\n")]].filter((l) => plain(l[1]).trim());
  rows({ x: a.x, y, w: a.w, h: a.y + a.h - y }, Math.max(1, layers.length), 16, 140).forEach((r, i) => {
    const l = layers[i]; if (!l) return;
    const an = { s: sl.step(), fx: "fade" };
    sl.text(r.x, r.y, 200, r.h, l[0], { fill: pal.accent, c: pal.accentInk, b: true, fs: TYPE.label + 2, geom: "roundRect", adj: 12000, align: "ctr", valign: "ctr", an });
    sl.card(r.x + 220, r.y, r.w - 220, r.h, l[1], { fs: TYPE.small, valign: "ctr", an });
  });
}
function ask(sl) {
  const s = sl.s, pal = sl.pal, a = sl.frame();
  const list = [["무엇을", s.what], ["누가", s.who], ["언제까지", s.when]].filter((x) => plain(x[1]).trim());
  const noteH = s.note ? 90 : 0;
  rows({ ...a, h: a.h - (noteH ? noteH + GAP : 0) }, Math.max(1, list.length), GAP, 140).forEach((r, i) => {
    const [k, v] = list[i] || []; if (!k) return;
    sl.text(r.x, r.y, 260, r.h, k, { fill: pal.accent, c: pal.accentInk, b: true, fs: TYPE.lead - 4, geom: "roundRect", adj: 12000, align: "ctr", valign: "ctr" });
    sl.card(r.x + 280, r.y, r.w - 280, r.h, v, { fs: TYPE.lead - 4, b: true, valign: "ctr" });
  });
  if (noteH) sl.text(a.x, a.y + a.h - noteH, a.w, noteH, s.note, { fill: pal.soft, geom: "roundRect", adj: 16000, fs: TYPE.small, valign: "ctr" });
}
function mapScene(sl) {
  const a = sl.frame();
  sl.text(a.x, a.y, a.w, a.h, "[지도: 이 버전에서는 지도를 그리지 않습니다. 지도 그림 파일을 image로 넣어 주세요.]",
    { fill: sl.pal.soft, line: { c: sl.pal.line, w: 2, dash: "dash" }, align: "ctr", valign: "ctr", c: sl.pal.muted, fs: TYPE.body });
}

export const SCENES = { cover, section, finale, kinetic, goals, question, content, timeline, cards, compare, flow, image, embed, numbers, chart, table,
  options, source, vocab, quiz, order, think, activity, summary, solve, lab, sentence, ask, free: freeScene, map: mapScene };

/** 장면 하나 → packPptx 용 장면 */
export function buildScene(ctx, s, index) {
  const sl = new SlideBuilder(ctx, s, index);
  const fn = SCENES[s && s.type];
  if (fn) fn(sl);
  else { sl.warn("모르는 장면 종류라 제목만 넣었습니다."); sl.frame(); }
  return sl.done();
}
export { SW, SH, SAFE, CONTENT_W };

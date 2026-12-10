/* PPTX 장면 하나를 짓는 도구: 조각(글 상자·도형·선·그림·표)을 모으고, 공통 틀(바탕·머리글·제목·핵심 띠·바닥글)을 놓는다.
   글 크기는 브라우저처럼 재지 못하므로 pptx-layout.js 의 어림(fitFs)으로 칸에 맞춘다. */
import { SW, SH } from "./pptx-xml.js";
import { SAFE, CONTENT_W, FRAME, TYPE, parseMarkup, fitFs, linesFor, loadImage, containIn, plain } from "./pptx-layout.js";

const SIM_NAMES = { cycle: "순환", process: "과정", route: "이동 경로", graph: "그래프", bars: "변하는 막대", numberline: "수직선", balance: "양팔 저울",
  particles: "입자 운동", circuit: "전자의 흐름", wave: "파동", orbit: "공전과 달의 모양", diffusion: "확산", watercycle: "물의 순환" };
const KT = { rise: "kt-rise", pop: "kt-pop", type: "kt-type", stamp: "kt-stamp" };
const PIC = { fade: "pic-fade", zoom: "pic-zoom", left: "pic-left", right: "pic-right", rise: "pic-rise", wipe: "pic-wipe", blur: "pic-blur", pop: "pic-pop" };
export const GAP = 24;

export class SlideBuilder {
  /** @param {object} ctx { pal, baseDir, warnings, deck, n } @param {object} s 장면 @param {number} index */
  constructor(ctx, s, index) {
    this.ctx = ctx; this.s = s; this.index = index; this.pal = ctx.pal;
    this.items = []; this.links = []; this.clicks = 0;
    this.bg = ctx.pal.sheet;
  }
  /** 다음 클릭 번호 */
  step() { return ++this.clicks; }
  /** 이 장면이 하나씩 공개하는가 (reveal:false 면 한꺼번에) */
  get reveal() { return this.s.reveal !== false; }
  warn(m) { this.ctx.warnings.push((this.index + 1) + "번째 장면(" + this.s.type + "): " + m); }

  add(it) { this.items.push(it); return it; }
  /** 도형 (글 없이) */
  shape(x, y, w, h, o = {}) {
    return this.add({ t: "box", x, y, w, h, geom: o.geom || "rect", adj: o.adj, fill: o.fill === undefined ? this.pal.card : o.fill, line: o.line, an: o.an, name: o.name });
  }
  line(x1, y1, x2, y2, o = {}) { return this.add({ t: "line", x1, y1, x2, y2, c: o.c || this.pal.line, w: o.w || 3, dash: o.dash, head: o.head, an: o.an }); }
  /**
   * 글 상자. parts: 글 하나 또는 [{text, fs, c, b, before}] (한 상자 안 여러 문단, 크기가 달라도 된다).
   * o: { fs, c, b, align("l"|"ctr"|"r"), valign("t"|"ctr"|"b"), lh, fill, line, geom, adj, pad, an, title, min, nofit }
   */
  text(x, y, w, h, parts, o = {}) {
    const list = (Array.isArray(parts) ? parts : [{ text: parts }]).filter((p) => p && plain(p.text).trim());
    if (!list.length) return null;
    const pad = o.pad == null ? (o.fill || o.line ? 16 : 4) : o.pad;
    const base = o.fs || TYPE.body, lh = o.lh || 1.25;
    /* 원·갈매기 모양은 글 자리가 도형보다 좁다(원은 안에 그린 네모, 약 70%) */
    const inner = (o.geom === "ellipse" ? w * 0.7 : o.geom === "chevron" || o.geom === "homePlate" ? w * 0.8 : w) - pad * 2;
    /* 문단마다 크기 비율을 지키며 함께 줄인다 */
    const est = (k) => list.reduce((sum, p) => sum + linesFor(plain(p.text), inner, (p.fs || base) * k) * (p.fs || base) * k * lh + (p.before || 0), 0);
    let k = 1;
    const min = o.min || 20;
    if (!o.nofit) while (k > 0.3 && est(k) > h - pad * 2 && Math.min(...list.map((p) => (p.fs || base) * k)) > min) k -= 0.04;
    const paras = [];
    for (const p of list) {
      const fs = Math.max(min, Math.round((p.fs || base) * k));
      parseMarkup(p.text, this.links).forEach((runs, i) => {
        paras.push({
          runs: runs.map((r) => ({ t: r.t, b: r.b, link: r.link, c: r.strong ? (o.strongC || this.pal.accentText) : r.link ? this.pal.accentText : undefined, hl: r.mark ? this.pal.mark : undefined })),
          fs, c: p.c || o.c || this.pal.ink, b: p.b != null ? p.b : !!o.b, align: p.align || o.align || "l", lh, before: i === 0 ? (p.before || 0) : 0
        });
      });
    }
    return this.add({ t: "box", x, y, w, h, geom: o.geom || "rect", adj: o.adj, fill: o.fill || null, line: o.line, title: o.title, an: o.an, name: o.name,
      text: { paras, valign: o.valign || "t", pad } });
  }
  /** 둥근 카드(바탕 + 테두리) 위에 글 */
  card(x, y, w, h, parts, o = {}) {
    return this.text(x, y, w, h, parts, { fill: this.pal.card, line: { c: this.pal.line, w: 2 }, geom: "roundRect", adj: 8000, c: this.pal.inkOnCard, ...o });
  }
  /** 동그라미 번호 */
  badge(x, y, d, label, o = {}) {
    return this.text(x, y, d, d, String(label), { geom: "ellipse", fill: o.fill || this.pal.accent, c: o.c || this.pal.accentInk, b: true, fs: o.fs || Math.round(d * 0.5),
      align: "ctr", valign: "ctr", pad: 0, nofit: true, an: o.an });
  }
  /** 표. rows[0] 이 머리 줄. o: { hl(강조할 줄 번호, 머리 줄 제외 0부터), fs } */
  table(x, y, w, rows, o = {}) {
    const pal = this.pal, nCols = Math.max(...rows.map((r) => r.length));
    const longest = Math.max(...rows.flat().map((c) => plain(c).length), 1);
    const fs = o.fs || (nCols >= 5 || longest > 18 ? TYPE.small - 4 : TYPE.small);
    const rowH = o.rowH || Math.max(56, Math.min(110, Math.round((o.maxH || 480) / rows.length)));
    const colW = Array(nCols).fill(w / nCols);
    const cells = rows.map((r, ri) => Array.from({ length: nCols }, (_, ci) => {
      const raw = r[ci] == null ? "" : String(r[ci]);
      const head = ri === 0, hl = !head && o.hl === ri - 1, empty = !head && !raw.trim();
      const fill = head ? pal.accent : hl ? pal.mark : empty ? pal.soft : ri % 2 ? pal.card : pal.sheet;
      const c = head ? pal.accentInk : hl ? pal.markText : pal.ink;
      const runs = parseMarkup(raw, this.links).flat().map((x) => ({ t: x.t, b: x.b || head, hl: x.mark ? pal.mark : undefined }));
      return { fill, paras: [{ runs, fs, c, b: head, align: "ctr", lh: 1.15 }] };
    }));
    return this.add({ t: "table", x, y, w, colW, rowH, rows: cells, border: pal.line });
  }
  /** 그림 칸: 파일이 있으면 그림, 움직이는 그림(sim)이면 도식·자리 표시, 없으면 자리 표시 */
  picture(box, image, o = {}) {
    if (!image) return null;
    if (image.sim && image.sim.kind) return this.simBox(box, image.sim, image.caption);
    const capH = image.caption ? 40 : 0;
    const slot = { x: box.x, y: box.y, w: box.w, h: box.h - capH };
    const got = loadImage(image.src, this.ctx.baseDir);
    let placed;
    if (got.missing != null) {
      if (got.missing) this.warn(got.missing);
      const label = "[그림: " + (image.alt || image.caption || "그림 자리") + "]";
      placed = this.text(slot.x, slot.y, slot.w, slot.h, label, { fill: this.pal.soft, line: { c: this.pal.line, w: 2, dash: "dash" }, align: "ctr", valign: "ctr", c: this.pal.muted, fs: TYPE.label });
    } else {
      const fit = containIn(slot, got.w, got.h);
      const anim = this.s.anim && PIC[this.s.anim.pic] ? { s: 0, auto: true, fx: PIC[this.s.anim.pic], dur: 700 } : o.an;
      placed = this.add({ t: "pic", ...fit, buf: got.buf, ext: got.ext, alt: image.alt || "", an: anim });
    }
    if (image.caption) this.text(box.x, box.y + box.h - capH, box.w, capH, image.caption, { fs: TYPE.label - 2, c: this.pal.muted, align: "ctr", valign: "ctr", min: 16 });
    return placed;
  }
  /** 움직이는 그림: 순환·과정은 단계 도식으로, 나머지는 "HTML에서 움직인다"는 자리 표시로 */
  simBox(box, sim, caption) {
    const cfg = sim.cfg || {};
    const steps = String(cfg.steps || "").split("\n").map((x) => x.split("|")[0].trim()).filter(Boolean);
    const capH = caption ? 40 : 0;
    const area = { ...box, h: box.h - capH };
    if ((sim.kind === "cycle" || sim.kind === "process") && steps.length >= 2) {
      const n = steps.length, gap = 16, h = Math.min(96, (area.h - gap * (n - 1)) / n);
      const top = area.y + (area.h - (h * n + gap * (n - 1))) / 2;
      if (cfg.center) this.text(area.x, top - 52, area.w, 44, cfg.center, { fs: TYPE.label + 4, b: true, c: this.pal.accentText, align: "ctr" });
      steps.forEach((t, i) => {
        const y = top + i * (h + gap);
        this.text(area.x + 40, y, area.w - 80, h, t, { fill: i % 2 ? this.pal.soft : this.pal.card, line: { c: this.pal.accent, w: 3 }, geom: "roundRect", adj: 20000,
          align: "ctr", valign: "ctr", b: true, fs: TYPE.body, c: this.pal.ink });
        if (i < n - 1) this.line(area.x + area.w / 2, y + h, area.x + area.w / 2, y + h + gap, { c: this.pal.accent, w: 4, head: true });
      });
      if (sim.kind === "cycle") this.text(area.x + area.w - 40, top, 40, h * n + gap * (n - 1), "↺", { fs: TYPE.lead, c: this.pal.accent, align: "ctr", valign: "ctr", pad: 0 });
    } else {
      this.text(area.x, area.y, area.w, area.h, [{ text: "움직이는 그림: " + (SIM_NAMES[sim.kind] || sim.kind), fs: TYPE.lead, b: true, c: this.pal.accentText },
        { text: "HTML 발표 자료에서 움직입니다. PPT에서는 교과서 그림이나 판서로 보여 주세요.", fs: TYPE.label, c: this.pal.muted, before: 16 }],
      { fill: this.pal.soft, line: { c: this.pal.line, w: 2, dash: "dash" }, align: "ctr", valign: "ctr" });
    }
    if (caption) this.text(box.x, box.y + box.h - capH, box.w, capH, caption, { fs: TYPE.label - 2, c: this.pal.muted, align: "ctr", valign: "ctr", min: 16 });
    return true;
  }
  /** 발문 상자: q 는 늘 보이고, 예상 답 a 는 클릭하면 나온다 */
  question(x, y, w, h, q) {
    if (!q || !plain(q.q).trim()) return;
    const hasA = !!plain(q.a).trim();
    const qh = hasA ? Math.round(h * 0.55) : h;
    this.text(x, y, w, qh, [{ text: "질문", fs: TYPE.label, b: true, c: this.pal.accentOnCard }, { text: q.q, fs: TYPE.lead - 4, b: true }],
      { fill: this.pal.card, line: { c: this.pal.accent, w: 3 }, geom: "roundRect", adj: 10000, valign: "ctr", c: this.pal.inkOnCard });
    if (hasA) this.text(x, y + qh + 8, w, h - qh - 8, "예상 답: " + q.a, { fill: this.pal.soft, geom: "roundRect", adj: 10000, valign: "ctr", fs: TYPE.small, c: this.pal.ink,
      an: { s: this.step(), fx: "fade" } });
  }

  /* ---------- 공통 틀 ---------- */
  /** 바탕·장 이름·머리글·근거·제목·핵심 띠·바닥글을 놓고 본문 칸 { x, y, w, h } 을 돌려준다 */
  frame(o = {}) {
    const s = this.s, pal = this.pal, deck = this.ctx.deck;
    const ch = (deck.chapters || [])[s.ch];
    if (ch) this.text(SW - SAFE.r - 600, 24, 600, 32, ch, { fs: TYPE.chrome, c: pal.muted, b: true, align: "r", pad: 0 });
    if (s.eyebrow) this.text(SAFE.l, FRAME.eyebrowY, 800, 36, s.eyebrow, { fs: TYPE.label, c: pal.accentText, b: true, pad: 0 });
    if (s.src) this.text(SW - SAFE.r - 560, FRAME.eyebrowY, 560, 36, s.src, { fs: TYPE.chrome, c: pal.muted, align: "r", pad: 0 });
    const title = o.title != null ? o.title : s.title;
    let top = FRAME.contentTop1;
    if (title) {
      const two = linesFor(plain(title), 1300, TYPE.title) > 1;
      const h = two ? FRAME.titleLine * 2 : FRAME.titleLine;
      const kt = s.anim && KT[s.anim.kt] ? { s: 0, auto: true, fx: KT[s.anim.kt], dur: 700 } : undefined;
      this.text(SAFE.l, FRAME.titleY, 1300, h + 8, title, { fs: TYPE.title, b: true, c: pal.ink, title: true, lh: 1.1, pad: 0, min: 40, an: kt });
      this.shape(SAFE.l, FRAME.titleY + h + 14, 72, 8, { fill: pal.accent, geom: "roundRect", adj: 50000 });
      top = two ? FRAME.contentTop2 : FRAME.contentTop1;
    }
    let bottom = FRAME.bottom;
    if (s.key && plain(s.key).trim()) {
      bottom = FRAME.bandTop - GAP;
      this.shape(SAFE.l, FRAME.bandTop, CONTENT_W, 96, { fill: pal.accent, geom: "roundRect", adj: 12000 });
      this.text(SAFE.l + 24, FRAME.bandTop + 24, 96, 48, "핵심", { fill: pal.mark, c: pal.markText, b: true, fs: TYPE.label, geom: "roundRect", adj: 30000, align: "ctr", valign: "ctr", pad: 0 });
      this.text(SAFE.l + 140, FRAME.bandTop, CONTENT_W - 164, 96, s.key, { fs: TYPE.lead - 4, b: true, c: pal.accentInk, valign: "ctr", strongC: pal.accentInk });
    }
    this.footer();
    return { x: SAFE.l, y: top, w: CONTENT_W, h: bottom - top };
  }
  footer() {
    const deck = this.ctx.deck, pal = this.pal;
    this.text(SAFE.l, FRAME.footY, 900, 28, deck.short || deck.title || "", { fs: TYPE.chrome, c: pal.muted, pad: 0 });
    this.text(SW - SAFE.r - 200, FRAME.footY, 200, 28, (this.index + 1) + " / " + this.ctx.n, { fs: TYPE.chrome, c: pal.muted, align: "r", pad: 0 });
    this.shape(SAFE.l, 877, CONTENT_W, 3, { fill: pal.line });
    this.shape(SAFE.l, 877, Math.max(4, CONTENT_W * (this.index + 1) / this.ctx.n), 3, { fill: pal.accent });
  }
  /** 그림이 있으면 본문 칸을 글(왼쪽)·그림(오른쪽)으로 나눈다 */
  splitForImage(area, image, ratio = 0.4) {
    if (!image || !(image.src || (image.sim && image.sim.kind))) return { text: area, pic: null };
    const pw = Math.round(area.w * ratio);
    return { text: { ...area, w: area.w - pw - 40 }, pic: { x: area.x + area.w - pw, y: area.y, w: pw, h: area.h } };
  }
  /** pptx-xml.js packPptx 에 넘길 장면 */
  done() {
    const notes = this.ctx.notesFor(this.s);
    return { name: plain(this.s.title || this.s.big || this.s.label || (this.s.lines || [])[0] || "") .slice(0, 120) || "장면 " + (this.index + 1),
      bg: this.bg, items: this.items, notes, trans: this.s.trans, links: this.links };
  }
}

export { SW, SH };

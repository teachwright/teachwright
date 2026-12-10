/* PPTX 장면 하나를 짓는 도구: 조각(글 상자·도형·선·그림·표)을 모으고, 공통 틀(바탕·머리글·제목·핵심 띠·바닥글)을 놓는다.
   글 크기는 브라우저처럼 재지 못하므로 pptx-xml.js 의 배치 도우미(fitFs)으로 칸에 맞춘다. */
import { SW, SH, SAFE, CONTENT_W, FRAME, TYPE, parseMarkup, fitFs, linesFor, loadImage, containIn, plain, mix } from "./pptx-xml.js";
import { loadMaps } from "./engine.js";
import { cleanMap } from "./maps.js";

const SIM_NAMES = { cycle: "순환", process: "과정", route: "이동 경로", graph: "그래프", bars: "변하는 막대", numberline: "수직선", balance: "양팔 저울",
  particles: "입자 운동", circuit: "전자의 흐름", wave: "파동", orbit: "공전과 달의 모양", diffusion: "확산", watercycle: "물의 순환" };
const KT = { rise: "kt-rise", pop: "kt-pop", type: "kt-type", stamp: "kt-stamp" };
const PIC = { fade: "pic-fade", zoom: "pic-zoom", left: "pic-left", right: "pic-right", rise: "pic-rise", wipe: "pic-wipe", blur: "pic-blur", pop: "pic-pop" };
export const GAP = 24;
/** 그림 칸에 그릴 것이 있는가: 그림 파일, 움직이는 그림, 지도 */
export const hasImage = (im) => !!(im && (im.src || (im.sim && im.sim.kind) || (im.map && typeof im.map === "object")));

export class SlideBuilder {
  /** @param {object} ctx { pal, baseDir, warnings, deck, n } @param {object} s 장면 @param {number} index */
  constructor(ctx, s, index) {
    this.ctx = ctx; this.s = s; this.index = index; this.pal = ctx.pal;
    this.items = []; this.links = []; this.clicks = 0; this.notesExtra = [];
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
    const pal = this.pal, nCols = Math.max(0, ...rows.map((r) => r.length));
    /* 열이 하나도 없으면 PowerPoint 가 열지 못하는 표가 되므로 그리지 않는다 */
    if (!nCols) { this.warn("열이 없는 표라 뺐습니다(cols 나 칸이 있는 rows 가 필요합니다)."); return null; }
    const longest = Math.max(...rows.flat().map((c) => plain(c).length), 1);
    const fs = o.fs || (nCols >= 5 || longest > 18 ? TYPE.small - 4 : TYPE.small);
    const rowH = o.rowH || Math.max(56, Math.min(110, Math.round((o.maxH || 480) / rows.length)));
    const colW = Array(nCols).fill(w / nCols);
    const cells = rows.map((r, ri) => Array.from({ length: nCols }, (_, ci) => {
      const raw = r[ci] == null ? "" : String(r[ci]);
      const head = ri === 0, hl = !head && o.hl === ri - 1, empty = !head && !raw.trim();
      const fill = head ? pal.accent : hl ? pal.mark : empty ? pal.soft : ri % 2 ? pal.card : pal.sheet;
      const c = head ? pal.accentInk : hl ? pal.markText : pal.ink;
      const runs = parseMarkup(raw, this.links).flat().map((x) => ({ t: x.t, b: x.b || head, link: x.link, hl: x.mark ? pal.mark : undefined }));
      return { fill, paras: [{ runs, fs, c, b: head, align: "ctr", lh: 1.15 }] };
    }));
    return this.add({ t: "table", x, y, w, colW, rowH, rows: cells, border: pal.line });
  }
  /** 그림 칸: 파일이 있으면 그림, 움직이는 그림(sim)이면 도식·자리 표시, 없으면 자리 표시 */
  picture(box, image, o = {}) {
    if (!image) return null;
    if (image.sim && image.sim.kind) return this.simBox(box, image.sim, image.caption);
    if (image.map && typeof image.map === "object" && !image.src) return this.mapBox(box, { alt: image.alt, caption: image.caption, ...image.map });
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
    if (!hasImage(image)) return { text: area, pic: null };
    const pw = Math.round(area.w * ratio);
    return { text: { ...area, w: area.w - pw - 40 }, pic: { x: area.x + area.w - pw, y: area.y, w: pw, h: area.h } };
  }
  /** pptx-xml.js packPptx 에 넘길 장면 */
  /**
   * 지도: 엔진이 그린 실제 지도(SVG 그림). o.steps 면 단계마다 층을 클릭으로 보이고, o.side 면 설명(text) 목록을 오른쪽에 둔다.
   * 그리지 못하면 제목 자리 + 교사 메모 안내로 대신한다.
   */
  mapBox(box, map, o = {}) {
    const capH = map.caption ? 40 : 0;
    const texts = [].concat(map.points || [], map.routes || [], map.regions || []).filter((e) => e && e.text);
    const side = o.side && texts.length ? Math.min(460, box.w * 0.36) : 0;
    const area = { x: box.x, y: box.y, w: box.w - (side ? side + GAP : 0), h: box.h - capH };
    const spec = o.steps ? map : { ...map, reveal: false };
    const got = mapPictures(spec, area.w, area.h, this.pal);
    got.notes.forEach((n) => this.notesExtra.push(n));
    if (got.missing) {
      this.warn(got.missing);
      this.notesExtra.push("- 지도: PPTX에 지도를 그리지 못해 자리만 두었습니다. HTML 발표 자료에서 지도를 보거나 지도 그림 파일(image.src)을 넣어 주세요.");
      return this.text(area.x, area.y, area.w, area.h, "[지도: " + (map.alt || map.caption || "지도 자리") + "]",
        { fill: this.pal.soft, line: { c: this.pal.line, w: 2, dash: "dash" }, align: "ctr", valign: "ctr", c: this.pal.muted, fs: TYPE.label });
    }
    const placed = this.add({ t: "pic", ...area, buf: got.base, ext: "svg", alt: map.alt || "지도" });
    /* 단계 번호 → 이 장면의 클릭 번호 (지도 층과 옆 목록 줄이 같은 클릭에 함께 나온다) */
    const steps = [...new Set(got.layers.map((l) => l.step).concat(got.list.map((l) => l.step)).filter((n) => n > 0))].sort((a, b) => a - b);
    const click = new Map(steps.map((n) => [n, this.step()]));
    got.layers.forEach((l) => this.add({ t: "pic", ...area, buf: l.buf, ext: "svg", alt: "지도 " + l.step + "단계", an: { s: click.get(l.step), fx: "fade", dur: 500 } }));
    if (side) {
      const list = got.list.slice(0, 4);
      const h = Math.min(130, (area.h - GAP * (list.length - 1)) / Math.max(1, list.length));
      list.forEach((l, i) => this.text(area.x + area.w + GAP, area.y + i * (h + GAP), side, h, l.text,
        { fill: this.pal.card, line: { c: this.pal.line, w: 2 }, geom: "roundRect", adj: 10000, fs: TYPE.small, valign: "ctr", c: this.pal.inkOnCard,
          an: l.step > 0 ? { s: click.get(l.step), fx: "fade" } : undefined }));
    }
    if (map.caption) this.text(box.x, box.y + box.h - capH, box.w, capH, map.caption, { fs: TYPE.label - 2, c: this.pal.muted, align: "ctr", valign: "ctr", min: 16 });
    return placed;
  }
  done() {
    const base = this.ctx.notesFor(this.s);
    const notes = this.notesExtra.length && !this.ctx.student ? [base, ...this.notesExtra].filter(Boolean).join("\n") : base;
    return { name: plain(this.s.title || this.s.big || this.s.label || (this.s.lines || [])[0] || "") .slice(0, 120) || "장면 " + (this.index + 1),
      bg: this.bg, items: this.items, notes, trans: this.s.trans, links: this.links };
  }
}

export { SW, SH };

/* ===== 지도 =====
PPTX 지도: 엔진의 지도 그리기(TeachwrightMaps.render)가 만든 SVG를 그대로 그림으로 넣는다.
   - 엔진 SVG는 HTML의 CSS(클래스·var())로 색을 입히므로, 같은 값을 속성(fill·stroke 등)으로 바꿔 넣어 PowerPoint가 읽게 한다.
   - 단계(step)가 있는 요소는 같은 크기의 투명한 층 SVG로 떼어 내 클릭마다 나타나게 한다(좌표가 같아 바탕과 꼭 겹친다).
   - 지명 표에 없는 곳은 cleanMap 이 빼고 그 사실을 교사 메모 줄로 돌려준다(위치를 지어내지 않는다). */

const BLUE = { hex: "4F97D8", a: 1 };
const WHITE = { hex: "FFFFFF", a: 1 };
const FONT = "Malgun Gothic";
const hex = (c) => "#" + c.hex;

/* deck-types.css 의 .tp-map 규칙을 속성으로 (CSS 변수는 디자인 색으로 미리 계산) */
function styleTable(pal) {
  const card = pal.card || WHITE, ink = pal.ink;
  const v = {
    sea: hex(mix(card, BLUE, 0.16)), land: hex(mix(card, ink, 0.15)), ctx: hex(mix(card, ink, 0.07)), line: hex(mix(card, ink, 0.46)),
    soft: hex(mix(card, ink, 0.52)), water: hex(mix(ink, BLUE, 0.58)), tag: "#FFFFFF", tagInk: "#18202C"
  };
  const stroke = (c, w, extra) => ({ fill: "none", "stroke-linejoin": "round", "stroke-linecap": "round", stroke: c, "stroke-width": w, ...extra });
  const text = { "font-weight": "700", "text-anchor": "middle", "dominant-baseline": "central", "font-family": FONT };
  return {
    "mp-sea": { fill: v.sea }, "mp-land": { fill: v.land }, "mp-ctx": { fill: v.ctx },
    "mp-coast": stroke(v.line, "1.4"), "mp-border": stroke(v.line, "1.2", { "stroke-opacity": ".8" }),
    "mp-prov": stroke(v.line, "1", { "stroke-opacity": ".42" }), "mp-mdl": stroke(v.line, "2.4", { "stroke-dasharray": "9 7" }),
    "mp-river": stroke("#4F97D8", "1.8", { "stroke-opacity": ".75" }), "mp-par": stroke(hex(ink), "2.2", { "stroke-dasharray": "3 8", "stroke-opacity": ".7" }),
    "mp-lead": stroke(v.tagInk, "1.6", { "stroke-opacity": ".6" }), "mp-islet": { fill: v.land, stroke: v.line, "stroke-width": "1.4" },
    "mp-rg": { "fill-opacity": ".58" }, "mp-tag": { fill: v.tag, stroke: "#18202C", "stroke-opacity": ".22", "stroke-width": "1" },
    "mp-tag-t": { ...text, fill: v.tagInk }, "mp-legend-t": { ...text, fill: v.tagInk, "text-anchor": "start", "font-weight": "600" },
    "mp-legend-bg": { fill: v.tag, "fill-opacity": ".94", stroke: "#18202C", "stroke-opacity": ".18", "stroke-width": "1" },
    "mp-rg-t": { ...text, fill: hex(ink), stroke: hex(card), "stroke-width": "5", "stroke-linejoin": "round", "paint-order": "stroke" },
    "mp-par-t": { ...text, fill: hex(ink), stroke: hex(card), "stroke-width": "5", "stroke-linejoin": "round", "paint-order": "stroke" },
    "mp-ctx-t": { ...text, fill: v.soft, "font-weight": "600" },
    "mp-sea-t": { ...text, fill: v.water, "fill-opacity": ".8", "font-weight": "600", "font-style": "italic" },
    "mp-river-t": { ...text, fill: v.water, "font-weight": "600", stroke: v.land, "stroke-width": "4", "stroke-linejoin": "round", "paint-order": "stroke" },
    "mp-anchor": { fill: v.tagInk }, "mp-mk": { stroke: "#FFFFFF", "stroke-width": "3" }, "mp-num": { ...text, fill: "#FFFFFF" },
    "mp-pulse": { opacity: "0" }, "mp-rt": { fill: "none", "stroke-width": "6", "stroke-linecap": "round", "stroke-linejoin": "round" },
    "mp-rt-halo": { fill: "none", stroke: v.tag, "stroke-width": "11", "stroke-linecap": "round", "stroke-linejoin": "round", "stroke-opacity": ".82" },
    "mp-rt-head": { stroke: v.tag, "stroke-width": "2", "stroke-linejoin": "round" }
  };
}

/** 엔진 SVG의 class·var() 를 PowerPoint가 읽는 속성으로 바꾼다 */
export function inlineMapStyles(svg, pal) {
  const table = styleTable(pal);
  const accent = hex(pal.accent), accent2 = hex(pal.accent2 || pal.accent), gray = hex(mix(pal.card || WHITE, pal.ink, 0.58));
  let out = svg.replace(/var\(--accent2,[^)]*\)/g, accent2).replace(/var\(--accent,[^)]*\)/g, accent).replace(/var\(--map-gray,[^)]*\)/g, gray)
    .replace(/var\(--[\w-]+,\s*(#[0-9a-fA-F]{3,8})\)/g, "$1");
  out = out.replace(/<(\w+)([^<>]*?)\sclass="([^"]*)"([^<>]*?)(\/?)>/g, (all, tag, before, cls, after, self) => {
    const have = new Set([...(before + after).matchAll(/\s([\w:-]+)=/g)].map((m) => m[1]));
    const add = {};
    cls.split(/\s+/).forEach((c) => Object.entries(table[c] || {}).forEach(([k, val]) => { if (!have.has(k)) add[k] = val; }));
    const attrs = Object.entries(add).map(([k, val]) => " " + k + '="' + val + '"').join("");
    return "<" + tag + before + ' class="' + cls + '"' + attrs + after + self + ">";
  });
  /* 바깥 svg 에 글꼴을 정해 두고, 끝이 둥근 바탕(rounded)은 PPTX 그림 모서리와 맞지 않으니 그대로 둔다 */
  return out.replace(/<svg /, '<svg font-family="' + FONT + '" ');
}

/* <g class="mp-el … f" data-s="n"> … </g> 묶음을 짝을 맞춰 떼어 낸다 → { rest, layers: Map(n → 글) } */
function splitSteps(svg) {
  const layers = new Map();
  let rest = "", i = 0;
  const open = /<g class="mp-el[^"]*\bf" data-s="(\d+)">/g;
  for (let m; (m = open.exec(svg));) {
    let depth = 0, j = m.index;
    const tag = /<g[\s>]|<\/g>/g;
    tag.lastIndex = j;
    for (let t; (t = tag.exec(svg));) {
      depth += t[0] === "</g>" ? -1 : 1;
      if (!depth) { j = t.index + 4; break; }
    }
    rest += svg.slice(i, m.index);
    const n = +m[1];
    layers.set(n, (layers.get(n) || "") + svg.slice(m.index, j));
    i = j;
    open.lastIndex = j;
  }
  return { rest: rest + svg.slice(i), layers };
}

/**
 * 지도 하나를 그림 조각으로.
 * @returns {{base: Buffer, layers: {step:number, buf:Buffer}[], list: {step:number,text:string}[], notes: string[]} | {missing: string, notes: string[]}}
 */
export function mapPictures(map, w, h, pal) {
  const { map: clean, notes } = cleanMap(map);
  if (!clean) return { missing: "지도에 그릴 위치가 없습니다(지명을 확인해 주세요)", notes };
  let r;
  try {
    r = loadMaps().render(clean, { w: Math.round(w), h: Math.round(h), mode: map.reveal === false ? "static" : "steps" });
  } catch (e) {
    return { missing: "지도를 그리지 못했습니다: " + e.message, notes };
  }
  const svg = inlineMapStyles(r.svg, pal);
  const { rest, layers } = splitSteps(svg);
  const headMatch = /^<svg[^>]*>/.exec(svg);
  if (!headMatch) return { missing: "지도를 그리지 못했습니다(그림 머리가 없습니다)", notes };
  const head = headMatch[0];
  return {
    base: Buffer.from(rest, "utf8"),
    layers: [...layers.keys()].sort((a, b) => a - b).map((step) => ({ step, buf: Buffer.from(head + layers.get(step) + "</svg>", "utf8") })),
    list: (r.list || []).map((x) => ({ step: x.step || 0, text: String(x.text || "") })),
    notes: notes.concat((r.warnings || []).map((x) => "- 지도: " + x))
  };
}

/* PPTX 내보내기 시험 (node:test, PowerPoint 없이). 만든 .pptx 를 이 파일 안의 작은 zip 읽기와 XML 검사로 연다:
   - zip 구조(중앙 목록·CRC), [Content_Types].xml 의 부품 목록, 관계(rels)가 가리키는 부품이 모두 있음
   - 모든 XML 부품이 잘 짜였음(태그 짝·속성 따옴표·엔티티)
   - 슬라이드 수 = 장면 수, 노트, 정답 클릭 등장(p:timing), 디자인 색 테마, 학생용 사본, 그림·링크, 명령줄 */
import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import zlib from "node:zlib";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { studentCopy } from "../src/student.js";
import { buildPptx, subjectDesign, designPalette } from "../src/pptx.js";
import { crc32, writeZip, parseColor, paletteOf, parseMarkup, sniffSize, fitFs, contrast } from "../src/pptx-xml.js";
import { TYPES } from "../src/validate.js";

const ROOT = path.join(path.dirname(fileURLToPath(import.meta.url)), "..");
const EX = path.join(ROOT, "examples");
const BIN = path.join(ROOT, "bin", "teachwright-slides.js");
const examples = fs.readdirSync(EX).filter((n) => n.endsWith(".json"));
const load = (n) => JSON.parse(fs.readFileSync(path.join(EX, n), "utf8"));

/* ---------- 작은 zip 읽기 ---------- */
function readZip(buf) {
  const eocd = buf.lastIndexOf(Buffer.from([0x50, 0x4b, 0x05, 0x06]));
  assert.ok(eocd >= 0, "zip 끝 표시가 있다");
  const count = buf.readUInt16LE(eocd + 10), cdOff = buf.readUInt32LE(eocd + 16);
  const files = new Map();
  let p = cdOff;
  for (let i = 0; i < count; i++) {
    assert.equal(buf.readUInt32LE(p), 0x02014b50, "중앙 목록 표시");
    const method = buf.readUInt16LE(p + 10), crc = buf.readUInt32LE(p + 16), csize = buf.readUInt32LE(p + 20), usize = buf.readUInt32LE(p + 24);
    const nlen = buf.readUInt16LE(p + 28), elen = buf.readUInt16LE(p + 30), clen = buf.readUInt16LE(p + 32), loc = buf.readUInt32LE(p + 42);
    const name = buf.toString("utf8", p + 46, p + 46 + nlen);
    assert.equal(buf.readUInt32LE(loc), 0x04034b50, "파일 머리 표시: " + name);
    const start = loc + 30 + buf.readUInt16LE(loc + 26) + buf.readUInt16LE(loc + 28);
    const body = buf.subarray(start, start + csize);
    const data = method === 0 ? Buffer.from(body) : zlib.inflateRawSync(body);
    assert.equal(data.length, usize, "풀린 크기: " + name);
    assert.equal(crc32(data), crc, "CRC: " + name);
    assert.ok(!files.has(name), "같은 이름 두 번: " + name);
    files.set(name, data);
    p += 46 + nlen + elen + clen;
  }
  return files;
}
/* ---------- 작은 XML 검사: 잘 짜였는지 (태그 짝, 속성, 엔티티) ---------- */
function checkXml(text, name) {
  assert.ok(text.startsWith("<?xml"), name + ": XML 선언");
  const body = text.replace(/^<\?xml[^>]*\?>\s*/, "");
  const stack = [];
  const re = /<(\/?)([A-Za-z_][\w.:-]*)((?:\s+[\w.:-]+\s*=\s*(?:"[^"<]*"|'[^'<]*'))*)\s*(\/?)>|([^<]+)|(<)/g;
  let m, roots = 0;
  while ((m = re.exec(body))) {
    if (m[6]) assert.fail(name + ": 잘못된 '<' (" + body.slice(m.index, m.index + 40) + ")");
    if (m[5] != null) {
      assert.ok(!/&(?!(amp|lt|gt|quot|apos|#\d+|#x[0-9a-f]+);)/i.test(m[5]), name + ": 잘못된 & (" + m[5].slice(0, 40) + ")");
      if (!stack.length) assert.ok(!m[5].trim(), name + ": 뿌리 밖 글");
      continue;
    }
    const [, close, tag, attrs, self] = m;
    if (attrs) {
      const keys = [...attrs.matchAll(/([\w.:-]+)\s*=/g)].map((x) => x[1]);
      assert.equal(new Set(keys).size, keys.length, name + ": 같은 속성 두 번 <" + tag + ">");
      assert.ok(!/&(?!(amp|lt|gt|quot|apos|#\d+|#x[0-9a-f]+);)/i.test(attrs), name + ": 속성 속 잘못된 &");
    }
    if (close) assert.equal(stack.pop(), tag, name + ": 닫는 태그 짝 </" + tag + ">");
    else if (!self) { if (!stack.length) roots++; stack.push(tag); }
    else if (!stack.length) roots++;
  }
  assert.equal(stack.length, 0, name + ": 닫히지 않은 태그 " + stack.join(">"));
  assert.equal(roots, 1, name + ": 뿌리 요소 하나");
}
/** 만든 pptx 를 열어 구조를 모두 검사하고 부품 목록을 돌려준다 */
function openPptx(buf) {
  const files = readZip(buf);
  const text = (n) => files.get(n).toString("utf8");
  for (const [n] of files) if (/\.(xml|rels)$/.test(n)) checkXml(text(n), n);
  const ct = text("[Content_Types].xml");
  /* 모든 부품의 형식이 정해져 있다: 재정의(Override) 또는 확장자 기본값(Default) */
  const defaults = new Set([...ct.matchAll(/<Default Extension="(\w+)"/g)].map((x) => x[1]));
  const overrides = new Set([...ct.matchAll(/<Override PartName="([^"]+)"/g)].map((x) => x[1]));
  for (const n of files.keys()) {
    if (n === "[Content_Types].xml") continue;
    assert.ok(overrides.has("/" + n) || defaults.has(n.split(".").pop()), "형식이 없는 부품: " + n);
  }
  for (const o of overrides) assert.ok(files.has(o.slice(1)), "목록에만 있는 부품: " + o);
  /* 관계가 가리키는 부품이 모두 있다 (밖으로 가는 링크는 TargetMode="External") */
  for (const [n] of files) {
    if (!n.endsWith(".rels")) continue;
    const dir = path.posix.dirname(path.posix.dirname(n));
    for (const r of text(n).matchAll(/<Relationship ([^>]*)\/>/g)) {
      const target = /Target="([^"]+)"/.exec(r[1])[1];
      if (/TargetMode="External"/.test(r[1])) { assert.match(target, /^https?:\/\//); continue; }
      const full = path.posix.normalize(path.posix.join(dir === "." ? "" : dir, target));
      assert.ok(files.has(full), n + " → 없는 부품 " + full);
    }
  }
  return { files, text };
}
const slideNames = (files) => [...files.keys()].filter((n) => /^ppt\/slides\/slide\d+\.xml$/.test(n)).sort((a, b) => +a.match(/\d+/)[0] - +b.match(/\d+/)[0]);
const notesText = (xml) => [...xml.matchAll(/<a:t>([^<]*)<\/a:t>/g)].map((x) => x[1]).join("\n");

/* 모든 장면 종류와 free 요소 종류를 한 번씩 쓰는 덱 (검사 오류는 상관하지 않고 그리기만 본다) */
function everyTypeDeck() {
  const img = { src: "assets/island.svg", alt: "섬" };
  const S = {
    cover: { kicker: "시험", big: "모두", title: "모든 장면", subtitle: "부제", tags: ["가", "나"], image: img },
    goals: { title: "목표", standard: { code: "[6사01-01]", text: "성취기준 문장" }, items: ["하나", "둘"], flow: [{ h: "가", t: "나" }, { h: "다", t: "라" }, { h: "마", t: "바" }] },
    question: { title: "질문", nums: [{ v: "3", t: "셋" }], lead: "이끄는 글", question: { q: "왜?", a: "그래서" } },
    section: { label: "1장", title: "장 표지", text: "설명" },
    content: { title: "설명", lead: "이끄는 글", items: ["**가**", "==나==", "[링크](https://example.org/a?b=1&c=2)"], question: { q: "물음", a: "답" }, key: "핵심" },
    timeline: { title: "연표", rows: [{ date: "1", text: "가" }, { date: "2", text: "나", hl: true }, { date: "3", text: "다" }] },
    cards: { title: "카드", cards: [{ h: "가", t: "나", back: "뒷면" }, { h: "다", t: "라" }] },
    compare: { title: "비교", left: { h: "왼", items: ["가"] }, right: { h: "오", items: ["나"] } },
    flow: { title: "흐름", steps: [{ h: "1", t: "가" }, { h: "2", t: "나" }, { h: "3", t: "다" }] },
    image: { title: "그림", image: { ...img, caption: "출처: 가상" }, spots: [{ x: 30, y: 40, h: "곳", t: "설명" }], boxes: [{ h: "볼 곳", t: "여기" }], question: { q: "무엇?", a: "섬" } },
    embed: { title: "영상", url: "https://www.youtube.com/watch?v=x", lead: "보기 전에", question: { q: "무엇?", a: "가" } },
    numbers: { title: "숫자", nums: [{ v: "10", t: "가" }, { v: "20", t: "나" }] },
    chart: { title: "막대", chartType: "bar", unit: "명", data: [{ label: "가", value: 3 }, { label: "나", value: 5, target: 6 }, { label: "다", value: 4 }] },
    table: { title: "표", cols: ["가", "나"], rows: [["1", ""], ["3", "4"]], hl: 1 },
    options: { title: "안", columns: [{ h: "1안", points: ["가"] }, { h: "2안", points: ["나"], rec: true, cost: "0원" }] },
    source: { title: "자료", source: { text: "원문 <꺾쇠> & 기호가 든 글", from: "가상", kind: "지문" }, marks: [{ phrase: "원문", note: "풀이" }], questions: [{ q: "물음", a: "답" }] },
    vocab: { title: "낱말", words: [{ w: "가", mean: "나", ex: "다" }] },
    quiz: { title: "퀴즈", q: "고르시오", bogi: ["ㄱ 문장", "ㄴ 문장"], options: ["가", "나", "다", "라"], answer: 2, explain: "다가 맞다" },
    order: { title: "순서", items: [{ t: "가" }, { t: "나" }, { t: "다" }, { t: "라" }] },
    think: { title: "생각", lead: "혼자 1분", items: ["물음"] },
    activity: { title: "활동", steps: ["가", "나", "다"], time: "10분", group: "모둠", output: "지도", materials: "종이", safety: "조심" },
    summary: { title: "정리", points: ["가", "나"], question: { q: "다시?", a: "응" } },
    finale: { title: "끝", message: "다음에", sign: "교사" },
    kinetic: { kicker: "질문", lines: ["물은", "==어디로== 갈까"], style: "stamp" },
    solve: { title: "풀이", problem: "x+1=3", steps: [{ m: "x=3-1", why: "이항" }, { m: "x=2", why: "계산" }], answer: "2" },
    lab: { title: "실험", predict: "___", materials: "컵", steps: ["붓기", "재기"], cols: ["조건", "결과"], rows: [["가", ""]], conclusion: "___", safety: "유리" },
    sentence: { title: "문장", chunks: [["I", "S"], ["run", "V"], ["fast", "M"]], lit: "나는 / 달린다 / 빨리", ko: "나는 빨리 달린다.", grammar: ["run: 동사"] },
    ask: { title: "요청", what: "가", who: "나", when: "다", note: "라" },
    free: { title: "자유", key: "핵심", blocks: [
      { kind: "text", role: "question", t: "물음", a: "답", at: { c: 1, w: 6, r: 1 } },
      { kind: "pic", image: img, at: { c: 7, w: 6, r: 1 } },
      { kind: "cards", items: [{ h: "가", t: "나" }, { h: "다", t: "라" }], at: { c: 1, w: 12, r: 2 }, step: 1 },
      { kind: "quiz", q: "고르기", options: ["가", "나"], answer: 0, explain: "가", at: { c: 1, w: 6, r: 3, h: 2 } },
      { kind: "steps", items: [{ t: "하기", who: "모두" }], at: { c: 7, w: 6, r: 3 } },
      { kind: "strip", items: [{ label: "준비물", t: "종이" }], at: { c: 7, w: 6, r: 4 } }] }
  };
  const slides = TYPES.filter((t) => t !== "map").map((t) => ({ type: t, notes: "[말] " + t + " 장면 메모", ...(S[t] || { title: t }) }));
  const kinds = [
    { kind: "diagram", shape: "route", stops: [{ h: "가", t: "나" }, { h: "다", t: "라" }] },
    { kind: "diagram", shape: "hub", center: "가운데", around: [{ h: "가", t: "나" }, { h: "다", t: "라" }, { h: "마", t: "바" }] },
    { kind: "diagram", shape: "tree", root: "뿌리", branches: [{ h: "가", items: ["나"] }, { h: "다", items: ["라"] }] },
    { kind: "diagram", shape: "venn", left: { h: "왼", items: ["가"] }, right: { h: "오", items: ["나"] }, both: ["다"] },
    { kind: "diagram", shape: "cause", causes: ["가"], result: "나", effects: ["다"] },
    { kind: "diagram", shape: "matrix", cols: ["가", "나"], rows: [["1", "2"]] },
    { kind: "diagram", shape: "pie", parts: [{ label: "가", value: 1 }, { label: "나", value: 3 }] },
    { kind: "diagram", shape: "dial", parts: [{ label: "가", min: 10 }, { label: "나", min: 30 }] },
    { kind: "sim", sim: { kind: "particles", cfg: { state: "gas" } }, caption: "입자" },
    { kind: "gallery", items: [{ image: img, cap: "가" }, { image: { src: "없는/그림.png" }, cap: "나" }] },
    { kind: "choice", q: "무엇?", options: [{ h: "가", t: "나" }, { h: "다", t: "라" }], actual: "실제" },
    { kind: "sources", left: { label: "가", t: "원문", from: "어디" }, right: { label: "나", t: "원문" }, q: "견주면?", a: "답" },
    { kind: "lanes", top: "위", bottom: "아래", cols: [{ when: "1", top: "가", bottom: "나" }, { when: "2", top: "다", bottom: "라" }] },
    { kind: "quiz2", items: [{ q: "가?", options: ["예", "아니오"], answer: 0, explain: "예" }, { q: "나?", options: ["예", "아니오"], answer: 1, explain: "아니오" }] },
    { kind: "people", items: [{ name: "가", years: "1900~", feat: "한 일" }] }
  ];
  kinds.forEach((b) => slides.push({ type: "free", title: "free " + (b.shape || b.kind), blocks: [{ ...b, at: { c: 1, w: 12, r: 1, h: 4 } }] }));
  slides.push({ type: "map", title: "지도" });
  slides.push({ type: "image", title: "움직이는 그림", image: { sim: { kind: "cycle", cfg: { steps: "가\n나\n다", center: "순환" } } } });
  return { title: "모든 장면 <시험> & 확인", short: "시험", chapters: ["시작", "본론", "끝"], slides };
}

for (const n of examples) {
  test("PPTX: " + n + " — zip·형식 목록·관계·XML 이 맞고 슬라이드 수가 장면 수와 같다", () => {
    const deck = load(n);
    const r = buildPptx(deck, { baseDir: EX });
    assert.equal(r.slides, deck.slides.length);
    const { files, text } = openPptx(r.buffer);
    assert.equal(slideNames(files).length, deck.slides.length);
    assert.match(text("ppt/presentation.xml"), /<p:sldSz cx="12192000" cy="6858000"\/>/, "16:9");
    assert.equal((text("ppt/presentation.xml").match(/<p:sldId /g) || []).length, deck.slides.length);
    /* 노트: 장면 notes 의 줄이 그 장면 노트에 있다 */
    deck.slides.forEach((s, i) => {
      const nt = notesText(text("ppt/notesSlides/notesSlide" + (i + 1) + ".xml"));
      const first = String(s.notes || "").split("\n")[0].replace(/\*\*|==/g, "").trim();
      if (first) assert.ok(nt.includes(first.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;")), n + " " + (i + 1) + "번 노트");
    });
    assert.match(text("docProps/core.xml"), /<dc:title>/);
  });
}

test("PPTX: 확인 문제 정답은 클릭하면 나오고(p:timing), 노트에 정답 줄이 붙는다", () => {
  const deck = load("lesson-basic.json");
  const qi = deck.slides.findIndex((s) => s.type === "quiz");
  const { text } = openPptx(buildPptx(deck, { baseDir: EX }).buffer);
  const xml = text("ppt/slides/slide" + (qi + 1) + ".xml");
  assert.match(xml, /<p:timing>.*nodeType="clickEffect"/s);
  assert.match(xml, /name="정답 표시"/);
  const ids = [...xml.matchAll(/<p:spTgt spid="(\d+)"\/>/g)].map((x) => x[1]);
  for (const id of ids) assert.match(xml, new RegExp('<p:cNvPr id="' + id + '" '), "움직임 대상 " + id + " 이 있다");
  const quiz = deck.slides[qi];
  assert.ok(notesText(text("ppt/notesSlides/notesSlide" + (qi + 1) + ".xml")).includes("[정답] ② " + quiz.options[quiz.answer]));
});

test("PPTX: 학생용은 노트·정답 표시·예상 답이 빠진다", () => {
  const deck = load("lesson-basic.json");
  const { files, text } = openPptx(buildPptx(deck, { baseDir: EX, student: true }).buffer);
  for (const n of files.keys()) if (/notesSlide\d+\.xml$/.test(n)) assert.equal(notesText(text(n)).replace(/슬라이드|메모/g, "").trim(), "", n);
  const all = slideNames(files).map(text).join("");
  assert.ok(!all.includes("정답 표시"));
  assert.ok(!all.includes("예상 답"));
  assert.match(text("docProps/core.xml"), /학생용/);
});

test("PPTX: 디자인 색이 테마(clrScheme)와 바탕에 들어가고, --subject 는 교과 디자인을 고른다", () => {
  const deck = load("lesson-basic.json");
  const pal = designPalette("classroom");
  const { text } = openPptx(buildPptx(deck, { baseDir: EX, design: "classroom" }).buffer);
  assert.match(text("ppt/theme/theme1.xml"), new RegExp('<a:accent1><a:srgbClr val="' + pal.accent.hex + '"/>'));
  assert.match(text("ppt/slides/slide2.xml"), new RegExp('<p:bg><p:bgPr><a:solidFill><a:srgbClr val="' + pal.sheet.hex + '"'));
  assert.equal(subjectDesign("국어"), "fm-kor-1-c0");
  assert.equal(subjectDesign("math"), "fm-math-1-c0");
  assert.equal(subjectDesign("없는교과"), null);
  const noTheme = { ...deck, theme: undefined };
  const r = buildPptx(noTheme, { baseDir: EX, subject: "과학" });
  assert.match(r.design, /^fm-sci-/);
  assert.notEqual(designPalette(r.design).accent.hex, pal.accent.hex);
  assert.throws(() => buildPptx(noTheme, { subject: "없는교과" }), /모르는 교과/);
  assert.throws(() => buildPptx(deck, { design: "nope" }), /모르는 디자인/);
});

test("PPTX: 모든 장면 종류와 free 요소를 그리고, 그림(svg)·링크·특수 문자를 바르게 넣는다", () => {
  const deck = everyTypeDeck();
  const r = buildPptx(deck, { baseDir: EX });
  const { files, text } = openPptx(r.buffer);
  assert.equal(slideNames(files).length, deck.slides.length);
  /* svg 그림은 svgBlip 으로, 대신 볼 png 와 함께 */
  assert.ok([...files.keys()].some((n) => n.endsWith(".svg")));
  const all = slideNames(files).map(text).join("\n");
  assert.match(all, /<asvg:svgBlip /);
  /* 링크는 밖으로 가는 관계로 */
  const rels = [...files.keys()].filter((n) => /slides\/_rels\//.test(n)).map(text).join("");
  assert.match(rels, /Target="https:\/\/example\.org\/a\?b=1&amp;c=2" TargetMode="External"/);
  assert.match(all, /<a:hlinkClick r:id="rIdL1"\/>/);
  /* 꺾쇠·& 는 이스케이프된다 */
  assert.ok(all.includes(" &lt;꺾쇠&gt; &amp; 기호가 든 글"));
  assert.ok(all.includes("모든 장면 &lt;시험&gt; &amp; 확인") || text("docProps/core.xml").includes("모든 장면 &lt;시험&gt; &amp; 확인"));
  assert.ok(!all.includes("**") && !all.includes("=="), "표기 기호가 남지 않는다");
  /* 장면마다 노트가 있다 */
  for (let i = 0; i < TYPES.length - 1; i++) assert.ok(notesText(text("ppt/notesSlides/notesSlide" + (i + 1) + ".xml")).includes("장면 메모"));
  /* 없는 그림 파일은 알림을 남기고 자리 표시로 */
  assert.ok(r.warnings.some((w) => w.includes("그림 파일이 없어")));
  assert.ok(all.includes("[그림: "));
  /* 표(a:tbl)와 막대 자라기(grow) 움직임 */
  assert.match(all, /<a:tbl>/);
  assert.match(all, /filter="wipe\(down\)"/);
});

test("PPTX: 지도 장면은 실제 지도(svg)로, 단계는 클릭 층으로, 시네마틱은 알림만 남긴다", () => {
  const deck = load("lesson-map.json");
  const r = buildPptx(deck, { baseDir: EX });
  const { files, text } = openPptx(r.buffer);
  const mi = deck.slides.findIndex((s) => s.type === "map");
  const xml = text("ppt/slides/slide" + (mi + 1) + ".xml");
  const svgs = [...files.keys()].filter((n) => n.endsWith(".svg")).map((n) => files.get(n).toString("utf8"));
  assert.ok(svgs.length >= 4, "바탕 + 단계 층 3개 + 설명 장면의 지도");
  for (const svg of svgs) {
    assert.ok(!/var\(--|class="mp-sea"(?![^>]*fill=)/.test(svg), "CSS 변수 없이 색이 속성으로 들어간다");
    assert.match(svg, /^<svg [^>]*xmlns="http:\/\/www\.w3\.org\/2000\/svg"/);
  }
  assert.ok(svgs.join("").includes(">서울<") && svgs.join("").includes(">부산<"), "지명 이름표");
  assert.match(xml, /<p:timing>.*clickEffect/s, "단계 층이 클릭으로 나온다");
  assert.ok(xml.includes("대전 · 나라의 가운데쯤"), "지도 옆 목록");
  /* 설명 장면의 image.map 도 그림이 된다 */
  const ci = deck.slides.findIndex((s) => s.type === "content" && s.image && s.image.map);
  assert.match(text("ppt/slides/slide" + (ci + 1) + ".xml"), /<asvg:svgBlip /);
  /* 없는 지명은 빼고 노트에 남긴다, 그릴 것이 없으면 자리 + 안내 */
  const odd = { title: "t", slides: [{ type: "map", title: "지도", map: { view: "남한", points: [{ name: "서울" }, { name: "없는마을" }] } },
    { type: "map", title: "빈 지도", map: { points: [{ name: "없는마을" }] } }] };
  const o = openPptx(buildPptx(odd).buffer);
  assert.match(notesText(o.text("ppt/notesSlides/notesSlide1.xml")), /없는마을/);
  assert.match(notesText(o.text("ppt/notesSlides/notesSlide2.xml")), /지도를 그리지 못해/);
  assert.ok(o.text("ppt/slides/slide2.xml").includes("[지도: "));
  /* 시네마틱 덱은 깨지지 않고 알림만 */
  const cine = buildPptx(load("lesson-cine.json"), { baseDir: EX });
  assert.ok(cine.warnings.some((w) => w.includes("시네마틱")));
  openPptx(cine.buffer);
});

test("PPTX: 같은 덱과 날짜면 같은 파일이 나온다(그림은 한 번만 넣는다)", () => {
  const deck = load("lesson-scenes.json");
  const date = new Date("2026-01-01T00:00:00Z");
  const a = buildPptx(deck, { baseDir: EX, date }).buffer, b = buildPptx(deck, { baseDir: EX, date }).buffer;
  assert.ok(a.equals(b));
  const twice = { ...deck, slides: [deck.slides[0], { ...deck.slides[0] }] };
  const { files } = openPptx(buildPptx(twice, { baseDir: EX }).buffer);
  assert.equal([...files.keys()].filter((n) => n.endsWith(".svg")).length, 1);
});

test("PPTX 도우미: 색 읽기·대비, 글 표기, 그림 크기, 글 크기 맞추기, zip", () => {
  assert.deepEqual(parseColor("#abc"), { hex: "AABBCC", a: 1 });
  assert.deepEqual(parseColor("rgba(28,63,148,.5)"), { hex: "1C3F94", a: 0.5 });
  assert.equal(parseColor("color-mix(in srgb,red 10%,blue)"), null);
  const pal = paletteOf({ sheet: "#1f3a31", ink: "#f0f2ea", accent: "#f5d15a", "accent-ink": "#1f3a31", mark: "rgba(245,209,90,.5)" });
  assert.ok(contrast(pal.accentInk, pal.accent) >= 4.5);
  assert.ok(contrast(pal.ink, pal.sheet) >= 4.5);
  assert.equal(pal.mark.a, 1, "반투명 색은 바탕 위에 칠한 불투명 색으로");
  const runs = parseMarkup("가 **굵게** ==형광== [글](https://a.b/c)\n둘째", []);
  assert.equal(runs.length, 2);
  assert.deepEqual(runs[0].map((r) => r.t), ["가 ", "굵게", " ", "형광", " ", "글"]);
  assert.ok(runs[0][1].b && runs[0][3].mark && runs[0][5].link === "rIdL1");
  const png = Buffer.alloc(24); png.writeUInt32BE(0x89504e47, 0); png.writeUInt32BE(640, 16); png.writeUInt32BE(480, 20);
  assert.deepEqual(sniffSize(png), { ext: "png", w: 640, h: 480 });
  assert.equal(sniffSize(Buffer.from('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 450"></svg>')).w, 800);
  assert.ok(fitFs("가".repeat(200), 400, 100, 36) < 36);
  assert.equal(fitFs("짧은 글", 800, 100, 36), 36);
  const z = readZip(writeZip([{ name: "a.txt", data: Buffer.from("가나다") }, { name: "b.bin", data: Buffer.from([1, 2, 3]), store: true }]));
  assert.equal(z.get("a.txt").toString("utf8"), "가나다");
});

test("명령줄: pptx 명령과 render --format pptx, 잘못 쓰면 끝 코드 2", () => {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "tw-pptx-"));
  const run = (...args) => spawnSync(process.execPath, [BIN, ...args], { encoding: "utf8" });
  try {
    const out = path.join(tmp, "수업.pptx");
    const r = run("pptx", path.join(EX, "lesson-basic.json"), "-o", out, "--subject", "사회");
    assert.equal(r.status, 0, r.stderr);
    assert.match(r.stdout, /저장했습니다/);
    openPptx(fs.readFileSync(out));
    const r2 = run("render", path.join(EX, "lesson-scenes.json"), "-o", path.join(tmp, "b.pptx"), "--format", "pptx", "--student");
    assert.equal(r2.status, 0, r2.stderr);
    assert.match(r2.stdout, /학생용/);
    assert.equal(run("pptx", path.join(EX, "lesson-basic.json")).status, 2, "-o 없음");
    assert.equal(run("pptx", path.join(EX, "lesson-basic.json"), "-o", path.join(tmp, "x.html")).status, 2, ".pptx 아님");
    assert.equal(run("pptx", path.join(EX, "lesson-basic.json"), "-o", out, "--subject", "없는교과").status, 2);
    fs.writeFileSync(path.join(tmp, "bad.json"), JSON.stringify({ title: "t", slides: [{ type: "nope" }] }));
    assert.equal(run("pptx", path.join(tmp, "bad.json"), "-o", path.join(tmp, "bad.pptx")).status, 1);
    assert.ok(!fs.existsSync(path.join(tmp, "bad.pptx")));
    assert.match(run("help").stdout, /pptx <deck\.json>/);
  } finally {
    fs.rmSync(tmp, { recursive: true, force: true });
  }
});

test("PPTX: 음수가 든 그래프는 0을 기준으로 한 축에 놓이고, 성취기준 대괄호는 한 겹이다", () => {
  const deck = load("lesson-basic.json");
  const line = { type: "chart", title: "기온", chartType: "line", unit: "℃", data: [{ label: "월", value: -8 }, { label: "화", value: -2 }, { label: "수", value: 4 }] };
  const goals = { type: "goals", title: "목표", standard: { code: "[9수01-03]", text: "정수를 안다." }, items: ["읽는다."] };
  const { files, text } = openPptx(buildPptx({ ...deck, slides: [line, { ...line, chartType: "bar" }, goals] }, { baseDir: EX }).buffer);
  const xml = slideNames(files).map(text);
  const dots = [...xml[0].matchAll(/<a:off x="\d+" y="(\d+)"\/><a:ext [^>]*\/><\/a:xfrm><a:prstGeom prst="ellipse"/g)].map((m) => +m[1]);
  assert.equal(dots.length, 3);
  assert.ok(Math.abs((dots[0] - dots[1]) - (dots[1] - dots[2])) < 20, "6도씩 오른 간격이 같다: " + dots);
  assert.ok(dots[0] > dots[1]);
  assert.ok(xml.join("").includes("[9수01-03]") && !xml.join("").includes("[[9수01-03]"));
});

test("학생용에는 카드 뒷면이 없고 교사용에는 있다 (PPTX, HTML)", () => {
  const deck = load("lesson-basic.json");
  const cards = { type: "cards", title: "확인", cards: [{ h: "월요일", t: "기온은?", back: "영하 팔 도이다" }, { h: "화요일", t: "기온은?" }] };
  const body = (student) => { const { files, text } = openPptx(buildPptx({ ...deck, slides: [cards] }, { baseDir: EX, student }).buffer); return [...files.keys()].filter((n) => n.endsWith(".xml")).map(text).join(""); };
  assert.ok(body(false).includes("영하 팔 도이다"));
  assert.ok(!body(true).includes("영하 팔 도이다"));
  assert.ok(body(true).includes("월요일"));
  assert.ok(!JSON.stringify(studentCopy({ ...deck, slides: [cards] })).includes("영하 팔 도"));
  assert.equal(cards.cards[0].back, "영하 팔 도이다", "원래 덱은 그대로다");
});

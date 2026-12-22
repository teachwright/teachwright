/* 이상한 입력 시험: 장면·free 요소의 하위 배열에 null·글·숫자가 섞여도 buildPptx·buildHtml 이 멈추지 않고,
   validateDeck 은 그 칸을 짚어 준다. 지명 'constructor'·'toString' 같은 객체 기본 속성 이름, 열 0개 표, 표 안 링크도 본다. */
import test from "node:test";
import assert from "node:assert/strict";
import zlib from "node:zlib";
import { buildPptx } from "../src/pptx.js";
import { buildHtml } from "../src/html.js";
import { validateDeck, TYPES } from "../src/validate.js";

const JUNK = [null, "글", 7, undefined, [], true];
/* 장면 칸 가운데 배열로 받는 것 (docs/schema.md) */
const ARRAY_KEYS = ["items", "flow", "nums", "rows", "cards", "steps", "columns", "data", "cols", "marks", "questions", "words", "options",
  "bogi", "lines", "points", "chunks", "grammar", "spots", "boxes", "tags", "blocks"];
const FREE_KINDS = ["text", "pic", "cards", "diagram", "quiz", "steps", "strip", "sim", "map", "gallery", "choice", "sources", "lanes", "quiz2", "people"];
const SHAPES = ["route", "hub", "tree", "venn", "cause", "matrix", "pie", "dial"];
const BLOCK_ARRAYS = ["items", "options", "stops", "around", "branches", "rows", "cols", "causes", "effects", "parts", "both"];

/* only: 항목이 모두 이상한 값 (아니면 정상 항목 하나를 섞는다) */
const junkList = (j, only) => (only ? [j] : [j, j, { h: "h", t: "t" }]);
function junkScene(type, j, only) {
  const s = { type, title: "t", q: "q", answer: 0, source: { text: "원문" }, image: { src: "" } };
  ARRAY_KEYS.forEach((k) => { s[k] = junkList(j, only); });
  s.left = { h: "L", items: [j] }; s.right = { h: "R", items: [j] };
  return s;
}
function junkBlock(kind, j, shape, only) {
  const b = { kind, shape, q: "q", answer: 0, center: "c", root: "r", result: "r", left: { items: [j] }, right: { items: [j] } };
  BLOCK_ARRAYS.forEach((k) => { b[k] = junkList(j, only); });
  if (shape === "tree" && !only) b.branches = [j, { h: "h", items: [j] }];
  return b;
}
function decks() {
  const out = [];
  for (const j of JUNK) for (const only of [false, true]) {
    const tag = " " + JSON.stringify(j) + (only ? " 만" : "");
    for (const type of TYPES) out.push([type + tag, { title: "d", slides: [junkScene(type, j, only)] }]);
    for (const kind of FREE_KINDS) {
      const shapes = kind === "diagram" ? SHAPES : [undefined];
      for (const shape of shapes) {
        out.push(["free " + kind + (shape ? "/" + shape : "") + tag, { title: "d", slides: [{ type: "free", title: "t", blocks: [junkBlock(kind, j, shape, only)] }] }]);
      }
    }
    /* 항목 자체가 null·글인 경우 (블록 배열·하위 배열 전체) */
    out.push(["free blocks" + tag, { title: "d", slides: [{ type: "free", title: "t", blocks: [j, { kind: "steps", items: j }] }] }]);
  }
  return out;
}

test("하위 배열에 null·글·숫자가 섞여도 PPTX·HTML 이 멈추지 않는다 (모든 장면·free 요소 종류)", () => {
  for (const [name, deck] of decks()) {
    assert.doesNotThrow(() => validateDeck(deck), "validate: " + name);
    assert.doesNotThrow(() => buildPptx(deck, { date: new Date(0) }), "pptx: " + name);
    assert.doesNotThrow(() => buildHtml(deck, { fonts: "none" }), "html: " + name);
  }
});

test("검토에서 짚은 null 입력 재현: 예외 없이 만들고 검사는 그 칸을 짚는다", () => {
  const cases = [
    ["nums", { type: "question", title: "t", nums: [null] }],
    ["flow", { type: "goals", title: "t", items: ["a"], flow: [null] }],
    ["spots", { type: "image", title: "t", image: { src: "" }, spots: [null] }],
    ["questions", { type: "source", title: "t", source: { text: "x" }, questions: [null] }],
    ["stops", { type: "free", title: "t", blocks: [{ kind: "diagram", shape: "route", stops: [null] }] }],
    ["items", { type: "free", title: "t", blocks: [{ kind: "steps", items: [null] }] }],
    ["items", { type: "free", title: "t", blocks: [{ kind: "cards", items: [null] }] }],
    ["options", { type: "free", title: "t", blocks: [{ kind: "choice", q: "q", options: [null] }] }],
    ["around", { type: "free", title: "t", blocks: [{ kind: "diagram", shape: "hub", center: "c", around: ["a", null] }] }],
    ["branches", { type: "free", title: "t", blocks: [{ kind: "diagram", shape: "tree", root: "r", branches: [null] }] }],
    ["items", { type: "free", title: "t", blocks: [{ kind: "people", items: [null] }] }],
    ["items", { type: "free", title: "t", blocks: [{ kind: "quiz2", items: [null] }] }],
  ];
  for (const [key, s] of cases) {
    const deck = { title: "d", slides: [s] };
    assert.doesNotThrow(() => buildPptx(deck), JSON.stringify(s));
    const v = validateDeck(deck);
    assert.equal(v.ok, false, "검사가 막는다: " + JSON.stringify(s));
    assert.ok(v.errors.some((m) => m.includes(key + "[")), "칸 이름을 짚는다(" + key + "): " + v.errors.join(" / "));
  }
});

test("글로 쓴 항목은 {t: 글} 로 받아 그린다 (free steps·hub)", () => {
  const deck = { title: "d", slides: [{ type: "free", title: "t", blocks: [
    { kind: "steps", items: ["첫 단계"], at: { c: 1, w: 6 } },
    { kind: "diagram", shape: "hub", center: "가운데", around: ["둘레 글"], at: { c: 7, w: 6 } }] }] };
  const xml = slideXml(buildPptx(deck).buffer);
  assert.ok(xml.includes("첫 단계") && xml.includes("둘레 글"), "글 항목이 슬라이드에 들어간다");
});

test("지명 'constructor'·'toString'·'__proto__' 는 모르는 지명으로 다룬다", () => {
  for (const map of [{ regions: [{ name: "__proto__" }] }, { points: ["constructor"] }, { points: ["toString"] }, { view: "한반도", points: ["hasOwnProperty"] },
    { view: "constructor", points: ["서울"] }, { view: "toString" }]) {
    const deck = { title: "d", slides: [{ type: "map", title: "t", map }] };
    assert.doesNotThrow(() => validateDeck(deck), JSON.stringify(map));
    assert.doesNotThrow(() => buildPptx(deck), "pptx " + JSON.stringify(map));
    assert.doesNotThrow(() => buildHtml(deck, { fonts: "none" }), "html " + JSON.stringify(map));
  }
  const v = validateDeck({ title: "d", slides: [{ type: "map", title: "t", map: { view: "constructor" } }] });
  assert.equal(v.ok, false, "모르는 보기 이름");
  const w = validateDeck({ title: "d", slides: [{ type: "map", title: "t", map: { view: "한반도", points: ["toString"] } }] });
  assert.ok(w.warnings.some((m) => m.includes("toString")), "모르는 지명 알림: " + w.warnings.join(" / "));
});

test("열 0개 표(matrix rows [[]])는 그리지 않고 알린다, 검사는 오류", () => {
  const deck = { title: "d", slides: [{ type: "free", title: "t", blocks: [{ kind: "diagram", shape: "matrix", rows: [[]] }] }] };
  const r = buildPptx(deck);
  assert.ok(!slideXml(r.buffer).includes("<a:tbl>"), "표가 없다");
  assert.ok(r.warnings.some((m) => m.includes("표")), "알림: " + r.warnings.join(" / "));
  const v = validateDeck(deck);
  assert.equal(v.ok, false);
  assert.ok(v.errors.some((m) => m.includes("matrix")), v.errors.join(" / "));
  const t = buildPptx({ title: "d", slides: [{ type: "table", title: "t", cols: [], rows: [[]] }] });
  assert.ok(!slideXml(t.buffer).includes("<a:tbl>"), "table 장면도 열 0개면 그리지 않는다");
});

test("표 안 링크는 하이퍼링크 관계와 짝이 맞는다", () => {
  const r = buildPptx({ title: "d", slides: [{ type: "table", title: "t", cols: ["a", "b"], rows: [["[링크](https://example.com/a)", "x"]] }] });
  const files = unzip(r.buffer);
  const xml = files.get("ppt/slides/slide1.xml"), rels = files.get("ppt/slides/_rels/slide1.xml.rels");
  const used = new Set([...xml.matchAll(/r:id="([^"]+)"/g)].map((m) => m[1]));
  const declared = [...rels.matchAll(/<Relationship [^>]*Id="([^"]+)"[^>]*hyperlink[^>]*>/g)].map((m) => m[1]);
  declared.forEach((id) => assert.ok(used.has(id), "등록한 링크 관계 " + id + " 를 쓴다"));
  assert.ok(declared.length >= 1 && xml.includes("hlinkClick"), "표 안 링크가 눌린다");
});

/* ---------- 작은 zip 읽기 ---------- */
function unzip(buf) {
  const eocd = buf.lastIndexOf(Buffer.from([0x50, 0x4b, 0x05, 0x06]));
  const count = buf.readUInt16LE(eocd + 10);
  let p = buf.readUInt32LE(eocd + 16);
  const files = new Map();
  for (let i = 0; i < count; i++) {
    const method = buf.readUInt16LE(p + 10), csize = buf.readUInt32LE(p + 20);
    const nlen = buf.readUInt16LE(p + 28), elen = buf.readUInt16LE(p + 30), clen = buf.readUInt16LE(p + 32), loc = buf.readUInt32LE(p + 42);
    const name = buf.toString("utf8", p + 46, p + 46 + nlen);
    const start = loc + 30 + buf.readUInt16LE(loc + 26) + buf.readUInt16LE(loc + 28);
    const body = buf.subarray(start, start + csize);
    files.set(name, (method === 0 ? Buffer.from(body) : zlib.inflateRawSync(body)).toString("utf8"));
    p += 46 + nlen + elen + clen;
  }
  return files;
}
const slideXml = (buf) => unzip(buf).get("ppt/slides/slide1.xml");

test("정답을 1부터 세어 해설과 어긋난 확인 문제는 알림으로 짚는다", () => {
  const quiz = (answer, explain = "엽록체에 광합성 색소가 있다.") => ({ type: "quiz", q: "광합성이 일어나는 곳은?", options: ["핵", "엽록체", "세포막", "액포"], answer, explain });
  const told = (scene) => validateDeck({ title: "t", slides: [scene] }).warnings.filter((m) => m.includes("정답 번호"));
  assert.equal(told(quiz(2)).length, 1);
  assert.match(told(quiz(2))[0], /③ 세포막.*② 엽록체.*첫 보기가 0/);
  assert.equal(told(quiz(1)).length, 0);
  assert.equal(told(quiz(2, "세포막이 아니라 엽록체에서 일어난다.")).length, 0);
  assert.equal(told({ type: "free", title: "t", blocks: [{ kind: "quiz", ...quiz(2), type: undefined }] }).length, 1);
  assert.equal(told({ type: "free", title: "t", blocks: [{ kind: "quiz2", items: [quiz(2), quiz(1)] }] }).length, 1);
  assert.equal(told(quiz("1")).length, 0);
});

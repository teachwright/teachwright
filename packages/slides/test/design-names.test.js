/* 한글 이름으로 디자인 고르기 (designs.js chooseDesign · findDesigns · pickDesigns, render·pptx·validate·CLI) */
import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { chooseDesign, findDesigns, pickDesigns, listDesigns, normName } from "../src/designs.js";
import { buildHtml } from "../src/html.js";
import { buildPptx } from "../src/pptx.js";
import { validateDeck } from "../src/validate.js";
import { run } from "../src/cli.js";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const deck = () => JSON.parse(fs.readFileSync(path.join(HERE, "..", "examples", "lesson-basic.json"), "utf8"));
const capture = () => { const o = [], e = []; return { io: { out: (s) => o.push(s), err: (s) => e.push(s) }, o, e }; };

test("id는 그대로, 기본 테마 이름은 그 테마", () => {
  assert.deepEqual([chooseDesign("board").id, chooseDesign("board").via], ["board", "id"]);
  assert.equal(chooseDesign("칠판").id, "board");
  assert.equal(chooseDesign("교실 라이트").id, "classroom");
});

test("띄어쓰기·가운뎃점·대소문자를 무시하고 꼭 맞는 이름을 고른다", () => {
  assert.equal(chooseDesign("원고지 · 쪽빛").id, "fm-kor-1-c1");
  assert.equal(chooseDesign("원고지쪽빛").id, "fm-kor-1-c1");
  assert.equal(chooseDesign("  원고지   쪽빛 ").id, "fm-kor-1-c1");
  assert.equal(normName("A · b-C"), "abc");
});

test("묶음 이름만 주면 그 묶음의 첫 색", () => {
  const r = chooseDesign("원고지");
  assert.deepEqual([r.id, r.via], ["fm-kor-1-c0", "family"]);
});

test("모든 디자인이 자기 이름으로 고르기 된다(이름 990개 겹침 없음)", () => {
  const all = listDesigns();
  assert.equal(all.length, 990);
  const wrong = all.filter((d) => chooseDesign(d.name).id !== d.id);
  assert.deepEqual(wrong.map((d) => d.id), []);
});

test("모든 묶음(108개)이 묶음 이름으로 고르기 된다", () => {
  const fams = new Map();
  listDesigns().forEach((d) => { if (!fams.has(d.family)) fams.set(d.family, d); });
  assert.equal(fams.size, 108);
  const wrong = [...fams.values()].filter((d) => chooseDesign(d.builtin ? d.name : d.name.split(" · ")[0]).id !== d.id);
  assert.deepEqual(wrong.map((d) => d.id), []);
});

test("비슷한 것만 있으면 고르지 않고 후보를 준다", () => {
  const r = chooseDesign("달빛");
  assert.equal(r.id, null);
  assert.equal(r.reason, "similar");
  assert.ok(r.candidates.length >= 2);
  assert.ok(r.candidates.some((c) => c.id === "fm-kor-1-c8"));
  const pen = chooseDesign("펜팔");
  assert.deepEqual(pen.candidates.map((c) => c.id), ["fm-eng-1-c0"]);       /* 같은 묶음은 한 번만 */
});

test("이름이 여럿에 꼭 맞으면 후보를 준다", () => {
  /* 실제 목록에는 겹치는 이름이 없으므로, 같은 정규화 이름을 가진 경우를 묶음 이름 대신 분류로 확인 */
  const r = chooseDesign("과학");
  assert.equal(r.id, null);
  assert.deepEqual(r.candidates.map((c) => c.id), ["fm-sci-1-c0", "fm-sci-2-c0", "fm-sci-3-c0"]);
});

test("없는 이름은 none, 빈 이름도 none", () => {
  assert.equal(chooseDesign("zzz없는이름").reason, "none");
  assert.equal(chooseDesign("").reason, "none");
  assert.deepEqual(findDesigns(""), []);
});

test("render: 한글 이름으로 그리면 그 디자인이 들어가고, 모호하면 후보를 담은 오류", () => {
  const out = buildHtml(deck(), { design: "칠판", fonts: "none" });
  assert.equal(out.design, "board");
  assert.throws(() => buildHtml(deck(), { design: "달빛", fonts: "none" }), (e) => /비슷한 것: fm-kor-1-c8/.test(e.message) && e.candidates.length > 0);
  assert.equal(buildHtml({ ...deck(), theme: "원고지 · 쪽빛" }, { fonts: "none" }).design, "fm-kor-1-c1");
});

test("pptx: 교사가 고른 디자인(이름)이 PPTX 색에 들어간다", () => {
  const a = buildPptx(deck(), { design: "칠판", date: new Date(0) });
  const b = buildPptx(deck(), { design: "board", date: new Date(0) });
  assert.equal(a.design, "board");
  assert.ok(a.buffer.equals(b.buffer));
  const c = buildPptx(deck(), { design: "교실 라이트", date: new Date(0) });
  assert.ok(!a.buffer.equals(c.buffer));
  assert.equal(buildPptx({ ...deck(), theme: "원고지" }, { date: new Date(0) }).design, "fm-kor-1-c0");
  assert.throws(() => buildPptx(deck(), { design: "달빛" }), /비슷한 것/);
});

test("validate: 이름은 통과, 모호하면 후보가 든 오류", () => {
  assert.equal(validateDeck(deck(), { design: "칠판" }).ok, true);
  const v = validateDeck(deck(), { design: "달빛" });
  assert.equal(v.ok, false);
  assert.match(v.errors.join("\n"), /fm-kor-1-c8/);
});

test("pickDesigns: 교과·주제로 고르고, 같은 입력이면 같은 답", () => {
  const p = pickDesigns({ subject: "과학", topic: "광합성", count: 3 });
  assert.equal(p.length, 3);
  assert.ok(p.every((c) => c.id.startsWith("fm-sci-")));
  assert.deepEqual(pickDesigns({ subject: "과학", topic: "광합성", count: 3 }), p);
  assert.equal(pickDesigns({ subject: "국어" })[0].id.startsWith("fm-kor-"), true);
  assert.equal(pickDesigns({ level: "초등 저학년" })[0].id.startsWith("fm-low-"), true);
  assert.equal(pickDesigns({})[0].id, "classroom");
  assert.ok(pickDesigns({ subject: "과학", count: 99 }).length <= 20);
});

test("CLI designs --find / --pick, render --design 이름", () => {
  let c = capture();
  assert.equal(run(["designs", "--find", "칠판"], c.io), 0);
  assert.match(c.o[0], /^board/);
  c = capture();
  assert.equal(run(["designs", "--find", "달빛"], c.io), 1);
  assert.match(c.e[0], /비슷한 것/);
  assert.ok(c.o.some((s) => s.startsWith("fm-kor-1-c8")));
  c = capture();
  assert.equal(run(["designs", "--pick", "--subject", "과학", "--topic", "광합성", "--count", "2", "--json"], c.io), 0);
  assert.equal(JSON.parse(c.o[0]).length, 2);
  c = capture();
  assert.equal(run(["designs", "--pick", "--count", "0"], c.io), 2);
  const dir = fs.mkdtempSync(path.join(HERE, ".tmp-names-"));
  try {
    const src = path.join(HERE, "..", "examples", "lesson-basic.json");
    c = capture();
    assert.equal(run(["pptx", src, "-o", path.join(dir, "a.pptx"), "--design", "칠판"], c.io), 0);
    assert.ok(fs.statSync(path.join(dir, "a.pptx")).size > 1000);
    c = capture();
    assert.equal(run(["pptx", src, "-o", path.join(dir, "b.pptx"), "--design", "달빛"], c.io), 1);
    assert.ok(!fs.existsSync(path.join(dir, "b.pptx")));
  } finally { fs.rmSync(dir, { recursive: true, force: true }); }
});

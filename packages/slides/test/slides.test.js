/* @teachwright/slides 시험 (node:test, Node 18 이상). 브라우저 없이 확인할 수 있는 데까지 본다:
   - 예시 덱 검사·렌더, HTML 구조, 덱 JSON 왕복, 외부 주소 없음
   - 엔진을 node:vm 에 실어 장면마다 slideHTML 이 오류 없이 HTML을 내는지
   - 디자인 목록·id 해석, 학생용 사본, 검사 오류 문구, 명령줄 끝 코드, WOFF 감싸기 */
import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import zlib from "node:zlib";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { buildHtml, prepareDeck } from "../src/html.js";
import { validateDeck } from "../src/validate.js";
import { listDesigns, resolveDesign, isDesign } from "../src/designs.js";
import { loadEngine, loadMaps } from "../src/engine.js";
import { studentCopy } from "../src/student.js";
import { bundledFonts, FONTS_DIR } from "../src/fonts.js";
import { sfntToWoff } from "../scripts/build-fonts.mjs";

const ROOT = path.join(path.dirname(fileURLToPath(import.meta.url)), "..");
const EX = path.join(ROOT, "examples");
const BIN = path.join(ROOT, "bin", "teachwright-slides.js");
const examples = fs.readdirSync(EX).filter((n) => n.endsWith(".json"));
const load = (n) => JSON.parse(fs.readFileSync(path.join(EX, n), "utf8"));
const deckData = (html) => JSON.parse(/<script type="application\/json" id="deck-data">([\s\S]*?)<\/script>/.exec(html)[1]);

test("예시 덱이 3개 이상 있고 모두 검사를 통과한다", () => {
  assert.ok(examples.length >= 3);
  for (const n of examples) {
    const r = validateDeck(load(n));
    assert.deepEqual(r.errors, [], n + " 오류: " + r.errors.join(" / "));
  }
});

for (const n of examples) {
  test("렌더: " + n, () => {
    const deck = load(n);
    const res = buildHtml(deck, { baseDir: EX, fonts: "none" });
    const html = res.html;
    assert.match(html, /^<!doctype html>/);
    assert.ok(html.includes("DeckPlayer.mount("), "발표 엔진 시작 코드");
    assert.ok(html.includes("g.DeckRender ="), "그리기 엔진");
    assert.ok(html.includes("g.DeckPlayer ="), "발표 엔진");
    assert.ok(html.trimEnd().endsWith("</html>"));
    /* 덱 JSON이 그대로 들어 있다 (</script> 로 끊기지 않게 < 를 숨김) */
    const d = deckData(html);
    assert.equal(d.slides.length, deck.slides.length);
    assert.equal(d.title, deck.title);
    d.slides.forEach((s, i) => assert.equal(s.type, deck.slides[i].type));
    /* 서버·외부로 가는 요청이 없다: 스크립트·스타일·링크에 http 주소가 없다(SVG 이름공간 w3.org 와 render.js 의 유튜브 변환 규칙만 허용) */
    const urls = (html.match(/https?:\/\/[^\s"'()<>\\]+/g) || []).filter((u) => !/^http:\/\/www\.w3\.org\//.test(u) && !/^https:\/\/www\.youtube-nocookie\.com\/embed\/$/.test(u) && u !== "https://주소");
    assert.deepEqual(urls, []);
    for (const bad of ["/api/", "fetch(", "XMLHttpRequest", "sendBeacon", "/fonts/fonts.css"]) assert.ok(!html.includes(bad), "들어 있으면 안 되는 것: " + bad);
    /* 지도·시네마틱 엔진은 쓰는 덱에만 넣는다 */
    const usesMap = JSON.stringify(deck.slides).includes("\"map\":{");
    assert.equal(html.includes("g.TeachwrightMaps = {"), usesMap, "지도 엔진은 지도를 쓴 덱에만");
    assert.equal(/g\.CineRun\s*=[^=]/.test(html), !!(deck.cine && deck.cine.on), "시네마틱 엔진은 cine.on 인 덱에만");
  });
}

test("로컬 그림 파일은 data 주소로 들어가고, 없는 파일은 알림을 남긴다", () => {
  const deck = load("lesson-scenes.json");
  const res = buildHtml(deck, { baseDir: EX, fonts: "none" });
  assert.match(deckData(res.html).slides[0].image.src, /^data:image\/svg\+xml;base64,/);
  const broken = { ...deck, slides: [{ type: "image", title: "없는 그림", image: { src: "nope/none.png" } }] };
  const r2 = buildHtml(broken, { baseDir: EX, fonts: "none" });
  assert.equal(deckData(r2.html).slides[0].image.src, "");
  assert.ok(r2.warnings.some((w) => w.includes("그림 파일이 없어")));
  /* 장면의 src(근거 줄)는 그림이 아니므로 그대로 */
  const withSrc = { title: "t", slides: [{ type: "content", title: "a", items: ["b"], src: "교과서 104쪽" }] };
  assert.equal(deckData(buildHtml(withSrc, { fonts: "none" }).html).slides[0].src, "교과서 104쪽");
});

test("글꼴: 넣은 글꼴은 @font-face 로 들어가고, 넣지 않은 글꼴은 대신 쓸 글꼴을 끼운다", () => {
  const deck = load("lesson-basic.json");
  const a = buildHtml(deck, { design: "classroom" });
  assert.deepEqual(a.fontKeys, ["pretendard"]);
  assert.ok(a.html.includes("@font-face{font-family:\"Pretendard Variable\""));
  /* textbook 은 kopubbatang + noto(넣지 않음) → myeongjo·pretendard 로 */
  const b = buildHtml(deck, { design: "textbook" });
  assert.equal(b.swaps.kopubbatang, "myeongjo");
  assert.equal(b.swaps.noto, "pretendard");
  assert.ok(b.html.includes("DeckThemes.FONTS,{"));
  const c = buildHtml(deck, { design: "classroom", fonts: "none" });
  assert.ok(!c.html.includes("id=\"deck-fonts\"") && !c.html.includes("data:font/"));
});

test("글꼴 묶음: 15MB 이하이고 글꼴마다 LICENSE.txt(OFL)가 있다", () => {
  let sum = 0;
  for (const f of bundledFonts()) {
    const lic = fs.readFileSync(path.join(FONTS_DIR, f.key, "LICENSE.txt"), "utf8");
    assert.match(lic, /SIL Open Font License/i, f.key);
    for (const file of f.files) {
      const buf = fs.readFileSync(path.join(FONTS_DIR, file.file));
      sum += buf.length;
      assert.equal(buf.toString("latin1", 0, 4), file.format === "woff2" ? "wOF2" : "wOFF", file.file);
    }
  }
  assert.ok(sum <= 15 * 1024 * 1024, "글꼴 합계 " + sum);
});

test("WOFF 감싸기: 표를 풀면 원래 sfnt 표와 같다", () => {
  /* 표 두 개짜리 작은 sfnt 를 만든다 */
  const t1 = Buffer.from("A".repeat(400)), t2 = Buffer.from([1, 2, 3, 4, 5]);
  const sfnt = Buffer.alloc(12 + 32 + 400 + 8);
  sfnt.writeUInt32BE(0x00010000, 0); sfnt.writeUInt16BE(2, 4);
  [["head", t2, 44 + 400], ["glyf", t1, 44]].forEach(([tag, data, off], i) => {
    const p = 12 + i * 16; sfnt.write(tag, p, "latin1"); sfnt.writeUInt32BE(7, p + 4); sfnt.writeUInt32BE(off, p + 8); sfnt.writeUInt32BE(data.length, p + 12); data.copy(sfnt, off);
  });
  const woff = sfntToWoff(sfnt);
  assert.equal(woff.toString("latin1", 0, 4), "wOFF");
  assert.equal(woff.readUInt32BE(8), woff.length);
  const n = woff.readUInt16BE(12);
  const got = {};
  for (let i = 0; i < n; i++) {
    const p = 44 + i * 20, tag = woff.toString("latin1", p, p + 4);
    const off = woff.readUInt32BE(p + 4), comp = woff.readUInt32BE(p + 8), orig = woff.readUInt32BE(p + 12);
    const raw = woff.subarray(off, off + comp);
    got[tag] = comp < orig ? zlib.inflateSync(raw) : raw;
  }
  assert.deepEqual([...Object.keys(got)], ["glyf", "head"], "표 이름 차례");
  assert.ok(got.glyf.equals(t1) && got.head.equals(t2));
});

test("엔진: 장면마다 slideHTML 이 오류 없이 그려진다 (Node vm, DOM 없이 글로 만드는 단계까지)", () => {
  const E = loadEngine();
  loadMaps();   /* 지도 장면도 vm 안에서 SVG 까지 그려 본다 */
  for (const n of examples) {
    const deck = prepareDeck(load(n));
    deck.slides.forEach((s, i) => {
      const h = E.DeckRender.slideHTML(deck, s, i, {});
      assert.match(h, new RegExp("^<section class=\"slide t-" + s.type), n + " " + (i + 1));
      assert.ok(!h.includes("이 장면을 그리지 못했습니다"), n + " " + (i + 1) + "번째 장면 그리기 실패");
      /* 시네마틱 blurText 는 제목을 글자마다 쪼개 그리므로 제목 글 견주기에서 뺀다 */
      if (s.title && s.type !== "free" && !(deck.cine && s.anim && s.anim.blurText)) assert.ok(h.includes(E.DeckRender.esc(s.title.split("==").join("").split(" ")[0])), n + " " + (i + 1) + " 제목");
    });
  }
});

test("디자인: 기본 테마와 디자인 묶음이 모두 id로 풀린다", () => {
  const list = listDesigns();
  assert.ok(list.length > 900, "디자인 수 " + list.length);
  assert.ok(list.some((d) => d.id === "classroom" && d.builtin));
  assert.ok(list.some((d) => d.id === "fm-kor-1-c0"));
  for (const d of list) assert.ok(resolveDesign(d.id), d.id);
  assert.equal(isDesign("없는-디자인"), false);
  assert.throws(() => buildHtml(load("lesson-basic.json"), { design: "없는-디자인" }), /모르는 디자인/);
  /* 디자인 묶음은 그 정의 하나만 넣는다 */
  const h = buildHtml(load("lesson-basic.json"), { design: "fm-kor-1-c3", fonts: "none" }).html;
  assert.ok(h.includes("var DeckFamilies=[{"));
  assert.ok(h.includes("<meta name=\"deck-design\" content=\"fm-kor-1-c3\">"));
});

test("여러 디자인으로 렌더해도 HTML이 만들어진다 (표본 40개)", () => {
  const list = listDesigns();
  const step = Math.max(1, Math.floor(list.length / 40));
  const deck = load("lesson-basic.json");
  for (let i = 0; i < list.length; i += step) {
    const r = buildHtml(deck, { design: list[i].id, fonts: "none" });
    assert.ok(r.html.includes("DeckPlayer.mount("), list[i].id);
  }
});

test("학생용 사본: 메모·정답·예상 답이 빠진다", () => {
  const deck = load("lesson-scenes.json");
  const s = studentCopy(load("lesson-basic.json"));
  assert.ok(s.slides.every((x) => x.notes === ""));
  const quiz = s.slides.find((x) => x.type === "quiz");
  assert.equal(quiz.answer, -1);
  assert.equal(quiz.explain, "");
  const q = s.slides.find((x) => x.question);
  assert.equal(q.question.a, "");
  const sc = studentCopy(deck);
  const free = sc.slides.find((x) => x.type === "free");
  assert.equal(free.blocks.find((b) => b.kind === "quiz").answer, -1);
  assert.equal(free.blocks.find((b) => b.kind === "text").a, "");
  assert.equal(sc.slides.find((x) => x.type === "source").questions[0].a, "");
  assert.ok(!("ko" in sc.slides.find((x) => x.type === "sentence")));
  const html = buildHtml(load("lesson-basic.json"), { student: true, fonts: "none" }).html;
  assert.ok(html.includes("(학생용)</title>"));
  assert.ok(!html.includes("재료를 사고, 일한 사람에게 주고"), "예상 답이 HTML에 남지 않는다");
});

test("검사: 잘못된 덱에 한국어 오류를 낸다", () => {
  const r = validateDeck({
    title: "시험", chapters: ["가"],
    slides: [
      { type: "quiz", q: "문제", options: ["a"], answer: 3 },
      { type: "nope" },
      { type: "map", title: "지도" },
      { type: "content", ch: 5, title: "가".repeat(40), items: "글" },
      { type: "free", title: "자유", blocks: [{ kind: "zzz" }, { kind: "text", at: { c: 10, w: 6, r: 1 } }] },
      { type: "source", title: "자료", source: { text: "원문입니다" }, marks: [{ phrase: "없는 구절" }] }
    ]
  });
  assert.equal(r.ok, false);
  const all = r.errors.join("\n");
  assert.match(all, /1번째 장면\(quiz\): options가 2개 이상이어야 합니다/);
  assert.match(all, /1번째 장면\(quiz\): answer는 정답 보기 번호/);
  assert.match(all, /2번째 장면\(nope\): type "nope"는 없는 장면 종류입니다/);
  assert.match(all, /3번째 장면\(map\): map\{view, points, routes, regions …\}가 필요합니다/);
  assert.match(all, /4번째 장면\(content\): ch\(장 번호\)는 0부터 0까지/);
  assert.match(all, /4번째 장면\(content\): items는 배열이어야 합니다/);
  assert.match(all, /blocks\[0\]\.kind "zzz"는 쓸 수 없습니다/);
  assert.match(all, /blocks\[1\]\.at는/);
  assert.match(all, /원문에 없습니다/);
  assert.ok(r.warnings.some((w) => w.includes("제목이 40자입니다")));
  assert.deepEqual(validateDeck(null).ok, false);
  assert.match(validateDeck({ title: "a", slides: [] }).errors[0], /slides/);
  assert.match(validateDeck({ title: "a", theme: "fm-zzz", slides: [{ type: "finale", title: "끝" }] }).errors[0], /모르는 디자인/);
});

test("명령줄: render·validate·schema·designs 와 끝 코드", () => {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "tw-slides-"));
  const run = (...args) => spawnSync(process.execPath, [BIN, ...args], { encoding: "utf8" });
  try {
    const out = path.join(tmp, "a.html");
    const r = run("render", path.join(EX, "lesson-basic.json"), "-o", out, "--design", "board");
    assert.equal(r.status, 0, r.stderr);
    assert.match(r.stdout, /저장했습니다/);
    assert.ok(fs.statSync(out).size > 100000);
    assert.equal(run("validate", path.join(EX, "talk-briefing.json")).status, 0);
    const bad = path.join(tmp, "bad.json");
    fs.writeFileSync(bad, JSON.stringify({ title: "x", slides: [{ type: "quiz" }] }));
    const v = run("validate", bad);
    assert.equal(v.status, 1);
    assert.match(v.stderr, /오류/);
    assert.equal(run("render", bad, "-o", path.join(tmp, "b.html")).status, 1);
    assert.ok(!fs.existsSync(path.join(tmp, "b.html")));
    fs.writeFileSync(path.join(tmp, "broken.json"), "{ title: ");
    const j = run("validate", path.join(tmp, "broken.json"));
    assert.equal(j.status, 1);
    assert.match(j.stderr, /JSON을 읽지 못했습니다/);
    const s = run("schema");
    assert.equal(s.status, 0);
    assert.match(s.stdout, /덱 JSON 형식/);
    assert.match(run("schema", "--rules").stdout, /작성 안내/);
    const d = run("designs", "--json");
    assert.ok(JSON.parse(d.stdout).length > 900);
    assert.equal(run("nope").status, 2);
    assert.equal(run("render", path.join(EX, "lesson-basic.json")).status, 2, "-o 없음");
    assert.equal(run("render", path.join(EX, "lesson-basic.json"), "-o", out, "--format", "gif").status, 2, "모르는 --format");
  } finally {
    fs.rmSync(tmp, { recursive: true, force: true });
  }
});

test("엔진: 옛 앱 이름(TeachpodSims 등)과 이 저장소에 없는 Teachpod 문서 경로가 남지 않는다", () => {
  const dirs = ["engine", "src", "bin", "docs"];
  const walk = (dir) => fs.readdirSync(dir, { withFileTypes: true })   // recursive 선택은 Node 18.17부터라 직접 돈다
    .flatMap((e) => (e.isDirectory() ? walk(path.join(dir, e.name)) : [path.join(dir, e.name)]));
  const files = dirs.flatMap((d) => walk(path.join(ROOT, d)));
  for (const file of files) {
    const text = fs.readFileSync(file, "utf8");
    assert.ok(!/Teachpod(Sims|Maps)/.test(text), path.relative(ROOT, file) + ": 옛 전역 이름");
    assert.ok(!/Teachpod_[^\s`]*\.md/.test(text), path.relative(ROOT, file) + ": 없는 Teachpod 문서 경로");
  }
});

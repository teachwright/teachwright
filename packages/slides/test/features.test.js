/* Teachpod 에서 옮긴 기능 시험: 지도 장면, 시네마틱 연출, 영어 문장 정리, 글 양 한도 알림 (node:test, 브라우저 없이) */
import test from "node:test";
import assert from "node:assert/strict";
import { buildHtml, prepareDeck } from "../src/html.js";
import { validateDeck } from "../src/validate.js";
import { loadEngine, loadMaps } from "../src/engine.js";
import { cleanMap, dateKey, koreaOnly, mapsOf } from "../src/maps.js";
import { clean as cleanSentence, check as checkSentence, role, litParts, chunksOf } from "../src/sentence.js";
import { budgetWarnings, limitsOf, tierOf, visibleChars } from "../src/budget.js";

const deck = (slides, extra = {}) => ({ title: "시험", chapters: ["가"], slides, ...extra });
const warn = (r, re) => r.warnings.some((w) => re.test(w));

/* ---------- 지도 ---------- */
test("지도: 한반도 지도만 쓴 덱에는 세계 바탕 자료를 넣지 않고, 세계 지도를 쓰면 넣는다", () => {
  const k = buildHtml(deck([{ type: "map", title: "도시", map: { view: "남한", points: [{ name: "서울" }, { name: "부산" }] } }]), { fonts: "none" });
  assert.ok(k.html.includes("g.TeachwrightMaps = {"));
  assert.ok(k.html.includes(".korea = {"));
  assert.ok(!k.html.includes(".world = {"), "세계 자료 없음");
  const w = buildHtml(deck([{ type: "content", title: "이웃", items: ["가"], image: { map: { view: "동아시아", points: [{ name: "도쿄" }] } } }]), { fonts: "none" });
  assert.ok(w.html.includes(".world = {"));
  assert.equal(koreaOnly([{ view: "한반도" }, { base: "korea" }]), true);
  assert.equal(koreaOnly([{ view: "세계" }]), false);
  assert.equal(mapsOf(deck([{ type: "free", title: "a", blocks: [{ kind: "map", map: { view: "세계" } }] }])).length, 1);
});

test("지도: 검사는 꼴 오류와 모르는 지명 알림을 낸다", () => {
  const r = validateDeck(deck([
    { type: "map", title: "a", map: { view: "화성", points: [{ name: "서울", color: "pink", step: -1 }] } },
    { type: "map", title: "b", map: { view: "한반도", points: [{ name: "서울" }, { name: "없는마을" }] } },
    { type: "map", title: "c", map: {} },
    { type: "free", title: "d", blocks: [{ kind: "map", map: { routes: [{ via: ["서울"] }] } }] }
  ]));
  const all = r.errors.join("\n");
  assert.match(all, /1번째 장면\(map\): map\.view "화성"는 모르는 보기입니다/);
  assert.match(all, /map\.points\[0\]\.color는/);
  assert.match(all, /map\.points\[0\]\.step은/);
  assert.match(all, /3번째 장면\(map\): map: 그릴 것이 없습니다/);
  assert.match(all, /blocks\[0\]\.map\.routes\[0\]는 via/);
  assert.ok(warn(r, /2번째 장면\(map\): map: 지명을 찾지 못해 표시하지 않았습니다: 없는마을/), r.warnings.join("\n"));
  assert.ok(!r.errors.some((e) => e.startsWith("2번째")), "모르는 지명은 오류가 아니라 알림");
});

test("지도: cleanMap 은 지명 표에 없는 곳을 빼고 메모 줄로 돌려주며, 날짜 순서로 단계를 바로잡는다", () => {
  const src = { view: "한반도", points: [{ name: "서울", step: 2, text: "1919년 3월 1일 서울" }, { name: "평양", step: 1, text: "1919년 3월 5일 평양" }, { name: "없는마을" }] };
  const frozen = JSON.stringify(src);
  const { map, notes } = cleanMap(src);
  assert.equal(JSON.stringify(src), frozen, "받은 값은 바꾸지 않는다");
  assert.deepEqual(map.points.map((p) => p.name), ["서울", "평양"]);
  assert.equal(map.points[0].step, 1, "이른 날짜가 앞 단계");
  assert.ok(notes.some((n) => n.includes("없는마을")));
  assert.ok(notes.some((n) => n.includes("날짜 순서")));
  assert.equal(cleanMap({ points: [{ name: "없는마을" }] }).map, null);
  assert.equal(dateKey("3월 1일"), 301);
  assert.equal(dateKey("그날"), null);
});

test("지도: vm 안에서 지도 장면이 SVG 로 그려진다", () => {
  const E = loadEngine();
  loadMaps();
  const d = prepareDeck(deck([{ type: "map", title: "도시", map: { view: "남한", points: [{ name: "서울", step: 1, text: "서울" }] } }]));
  const h = E.DeckRender.slideHTML(d, d.slides[0], 0, {});
  assert.match(h, /class="map-box"/);
  assert.match(h, /<svg[^>]*tp-map/);
  assert.ok(h.includes("map-list"));
});

/* ---------- 시네마틱 ---------- */
test("시네마틱: 기본은 꺼짐 — 칸이 있어도 덱이 켜지 않으면 엔진을 넣지 않고 알린다", () => {
  const slides = [{ type: "content", title: "가", items: ["나"], anim: { scene: { name: "stampbig", s: 1, t: "결론" } } }];
  const off = buildHtml(deck(slides), { fonts: "none" });
  assert.ok(!/g\.CineRun\s*=[^=]/.test(off.html));
  assert.ok(warn(validateDeck(deck(slides)), /"cine": \{"on": true\}가 없어 무시/));
  const on = buildHtml(deck(slides, { cine: { on: true, auto: true } }), { fonts: "none" });
  assert.ok(/g\.CineRun\s*=[^=]/.test(on.html));
  assert.ok(on.html.includes(".c-layer"), "시네마틱 CSS");
  const data = JSON.parse(/id="deck-data">([\s\S]*?)<\/script>/.exec(on.html)[1]);
  assert.deepEqual(data.cine, { on: true, mood: "soft", auto: true });
  const notOn = prepareDeck(deck(slides, { cine: { on: false } }));
  assert.equal(notOn.cine, undefined);
});

test("시네마틱: 효과 이름·재료·덱 설정을 검사한다", () => {
  const r = validateDeck(deck([
    { type: "content", title: "가", items: ["나"], anim: { scene: { name: "nope" } } },
    { type: "content", title: "가", items: ["나"], anim: { scene: { name: "zoomword", t: "변화의 중심", word: "사람" } } },
    { type: "content", title: "가", items: ["나"], anim: { scene: { name: "kenburns" } } },
    { type: "cover", title: "표지", anim: { scene: { name: "letters", t: "제목" } } }
  ], { cine: { on: true, mood: "loud" } }));
  assert.ok(r.errors.some((e) => /cine\.mood/.test(e)));
  assert.ok(r.errors.some((e) => /1번째 장면.*없는 장면 효과/.test(e)));
  assert.ok(warn(r, /2번째 장면.*zoomword.*재료가 모자라거나 맞지 않아/));
  assert.ok(warn(r, /3번째 장면.*사진\(image\.src\)이 있는 장면에만/));
  assert.ok(warn(r, /4번째 장면.*blurText로 바뀝니다/));
});

test("시네마틱: vm 안에서 장면 효과 층이 그려진다", () => {
  const E = loadEngine();
  const d = prepareDeck(deck([{ type: "content", title: "가", items: ["나"], anim: { scene: { name: "dots", s: 1, total: 100, unit: 10 } } }], { cine: { on: true } }));
  const h = E.DeckRender.slideHTML(d, d.slides[0], 0, {});
  assert.match(h, /c-layer c-L-panel c-fx-dots/);
});

/* ---------- 영어 문장 ---------- */
test("문장: 성분 이름의 다른 꼴·객체 덩어리·lit 배열을 그릴 꼴로 맞추고 원본은 바꾸지 않는다", () => {
  const s = { type: "sentence", title: "4형식", chunks: [{ t: "She", r: "S" }, ["gave", "V"], ["me", "IO"], ["a book", "DO"]], lit: ["그녀는", "주었다", "나에게", "책을"], grammar: "gave A B: A에게 B를 주다" };
  const frozen = JSON.stringify(s);
  const out = cleanSentence(s);
  assert.equal(JSON.stringify(s), frozen);
  assert.deepEqual(out.chunks, [["She", "S"], ["gave", "V"], ["me", "O"], ["a book", "O"]]);
  assert.equal(out.lit, "그녀는 / 주었다 / 나에게 / 책을");
  assert.deepEqual(out.grammar, ["gave A B: A에게 B를 주다"]);
  assert.equal(role("adv"), "M");
  assert.equal(role("X"), null);
  assert.deepEqual(litParts("a/b/c", 3), ["a", "b", "c"]);
  assert.deepEqual(chunksOf([["  ", "S"], "go"]), [["go", null]]);
});

test("문장: 원문과 다른 덩어리는 오류, 그리면 자료 읽기 장면으로 낮추고 까닭을 메모에 남긴다", () => {
  const s = { type: "sentence", title: "a", en: "I like apples.", chunks: [["I", "S"], ["love", "V"], ["apples.", "O"]], ko: "나는 사과를 좋아한다" };
  const c = checkSentence(s);
  assert.ok(c.errors.some((e) => e.includes("원문(en)과 다릅니다")));
  assert.ok(validateDeck(deck([s])).errors.some((e) => e.includes("원문(en)과 다릅니다")));
  const out = cleanSentence(s);
  assert.equal(out.type, "source");
  assert.equal(out.source.text, "I like apples.");
  assert.match(out.notes, /\[확인\] 문장 분석 장면으로 그릴 수 없어/);
  /* render(--force) 도 같은 길을 지난다 */
  const html = buildHtml(deck([s]), { fonts: "none" }).html;
  assert.ok(html.includes("\"type\":\"source\""));
});

test("문장: 직독직해 수·문법 줄 수·해석 길이는 알림", () => {
  const s = { type: "sentence", title: "a", chunks: [["I", "S"], ["like", "V"], ["apples", "O"]], lit: "나는 / 좋아한다", grammar: ["a", "b", "c", "d"], ko: "가".repeat(100) };
  const r = validateDeck(deck([s]));
  assert.equal(r.ok, true);
  assert.ok(warn(r, /lit\(직독직해\) 뜻이 2개라 덩어리 3개와/));
  assert.ok(warn(r, /grammar가 4줄입니다/));
  assert.ok(warn(r, /ko\(해석\)가 100자입니다/));
  assert.ok(warn(validateDeck(deck([{ ...s, chunks: [["I", "IO"]], lit: "", grammar: [], ko: "" }])), /"O"로 그립니다/));
});

/* ---------- 글 양 한도 ---------- */
test("글 양: 넘친 칸과 글자 수·고치는 법을 알리고 덱은 자르지 않는다", () => {
  const long = "가".repeat(50);
  const d = deck([{ type: "content", title: "목록", items: [long, "나", "다", "라", "마"] }]);
  const frozen = JSON.stringify(d);
  const r = validateDeck(d);
  assert.equal(JSON.stringify(d), frozen, "검사는 덱을 바꾸지 않는다");
  assert.ok(warn(r, /items가 5개입니다\(한도 4개\).*"\(계속\)"/), r.warnings.join("\n"));
  assert.ok(warn(r, /items\[0\] 글이 50자입니다\(한도 44자, 6자 넘침\).*notes 로 옮기고/));
  /* render 도 자르지 않는다 */
  const html = buildHtml(d, { fonts: "none" }).html;
  assert.ok(html.includes(long));
});

test("글 양: 발표 덱·학년 양식·그림·표·자료 읽기·확인 문제·발문 한도", () => {
  assert.deepEqual(limitsOf("content", false, false, "", true), { items: 3, chars: 20, soft: false });
  assert.deepEqual(limitsOf("content", true, false, "", false), { items: 4, chars: 28, soft: false });
  assert.equal(limitsOf("content", false, false, "low", false).chars, Math.floor(44 * 0.8));
  assert.equal(tierOf("fm-low-1-c0"), "low");
  assert.equal(tierOf("fm-upper-2-c3"), "upper");
  assert.equal(tierOf("classroom"), "");
  const talk = validateDeck(deck([{ type: "content", title: "가", items: ["가".repeat(25), "나", "다"] }], { kind: "talk" }));
  assert.ok(warn(talk, /한도 20자/), talk.warnings.join("\n"));
  const w = (s) => budgetWarnings(s, { kind: "lesson", tier: "" });
  assert.ok(w({ type: "table", title: "t", cols: ["a", "b", "c"], rows: [["가".repeat(20), "", ""], ["", "", ""], ["", "", ""], ["", "", ""]] }).some((x) => /rows\[0\]\[0\] 칸이 20자입니다\(3열 표 한도 15자\)/.test(x)));
  assert.ok(w({ type: "source", title: "s", key: "k", source: { text: "가".repeat(160) } }).some((x) => /원문\)가 160자입니다\(한도 150자, key가 있을 때\)/.test(x)));
  assert.ok(w({ type: "quiz", q: "q", options: ["a", "b"], answer: 0, explain: "가".repeat(45) }).some((x) => /\[해설\] 줄로/.test(x)));
  assert.ok(w({ type: "content", title: "t", items: ["a"], question: { q: "왜?", a: "가".repeat(90) } }).some((x) => /예상 답\)가 90자/.test(x)));
  assert.ok(w({ type: "cover", title: "t", tags: ["a", "b", "c", "d"] }).some((x) => /tags가 4개/.test(x)));
  assert.ok(w({ type: "summary", title: "t", points: ["가".repeat(80), "가".repeat(80), "가".repeat(80)] }).some((x) => /화면에 보이는 글이 \d+자입니다\(수업용 상한 220자/.test(x)));
  assert.equal(visibleChars({ type: "content", title: "가 나", notes: "메모는 세지 않음", items: ["**다**"] }), 3);
  /* 항목이 적으면 글자 한도가 늘어난다(3개면 44 × 1.4 = 61자) */
  assert.equal(w({ type: "content", title: "t", items: ["가".repeat(60), "a", "b"] }).length, 0);
});

test("확인 문항이 모두 하나 고르기이면 유형을 섞으라고 알린다", () => {
  const quiz = (q, options) => ({ type: "quiz", title: "확인", q, options, answer: 0, explain: "까닭" });
  const pick = quiz("달은 무엇에 속할까요?", ["위성", "행성", "별", "태양"]);
  const deck = (...slides) => ({ title: "t", slides });
  const mixed = (second) => !warn(validateDeck(deck(pick, second)), /모두 하나 고르기/);
  assert.ok(warn(validateDeck(deck(pick, pick)), /quiz\) 2개가 모두 하나 고르기/));
  assert.ok(mixed(quiz("알맞지 않은 것은?", ["가", "나", "다", "라"])));
  assert.ok(mixed(quiz("달은 행성이다.", ["거짓, 지구를 돌기 때문이다", "참, 둥글기 때문이다"])));
  assert.ok(!warn(validateDeck(deck(pick)), /모두 하나 고르기/));
  assert.ok(!warn(validateDeck({ ...deck(pick, pick), kind: "talk" }), /모두 하나 고르기/));
});

test("초등 설명 장의 항목이 3개를 넘으면 알린다", () => {
  const table = (n, intent = "설명") => ({ type: "table", intent, title: "행성", cols: ["순서", "이름"], rows: Array.from({ length: n }, (_, i) => [String(i + 1), "행성"]) });
  const deck = (kicker, scene) => ({ title: "태양계", slides: [{ type: "cover", title: "태양계", kicker }, scene] });
  const told = (d) => warn(validateDeck(d), /2번째 장면\(table\): 초등 설명 장의 rows가 4개/);
  assert.ok(told(deck("초등학교 5학년 과학", table(4))));
  assert.ok(told(deck("초5 과학", table(4))));
  assert.ok(!told(deck("초등학교 5학년 과학", table(3))));
  assert.ok(!told(deck("초등학교 5학년 과학", table(4, "활동"))));
  assert.ok(!told(deck("중학교 1학년 과학", table(4))));
});

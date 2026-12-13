/* teachwright-slides 명령줄. 화면·서버 없이 돈다. 출력과 오류는 한국어.
   끝 코드: 0 성공 · 1 덱 검사 실패/그리기 실패 · 2 명령을 잘못 씀 */
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { buildHtml, deckDir } from "./html.js";
import { validateDeck } from "./validate.js";
import { listDesigns, chooseDesign, findDesigns, pickDesigns, designChoiceMessage } from "./designs.js";
import { buildPptx, subjectNames } from "./pptx.js";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const DOCS = path.join(HERE, "..", "docs");

const HELP = `teachwright-slides — 덱 JSON을 발표용 HTML 한 파일로 그린다

쓰는 법:
  teachwright-slides render <deck.json> -o <out.html> [--design <id>] [--student] [--fonts embed|none] [--force]
  teachwright-slides pptx <deck.json> -o <out.pptx> [--design <id> | --subject <교과>] [--student] [--force]
  teachwright-slides validate <deck.json> [--design <id>] [--json]
  teachwright-slides schema [--rules] [--all]
  teachwright-slides designs [--all] [--group <분류>] [--json]
  teachwright-slides designs --find <이름>
  teachwright-slides designs --pick [--subject <교과>] [--topic <주제>] [--level <학교급>] [--count <n>]
  teachwright-slides help

render   덱을 HTML로. 발표 넘기기(방향키·스페이스·클릭), 교사 메모(N), 발표자 화면(P)이 들어 있고 인터넷 없이 열린다.
         --design  디자인 id나 한글 이름(예: 칠판, 원고지 · 쪽빛). 없으면 덱의 theme, 그것도 없으면 classroom.
                   이름이 여럿에 맞거나 비슷한 것만 있으면 만들지 않고 후보를 보여 준다
         --student 학생용 사본(교사 메모·정답·예상 답을 뺀다)
         --fonts   embed(기본: 글꼴을 파일 안에) | none(PC 글꼴로, 파일이 작다)
         --force   검사 오류가 있어도 그린다
pptx     덱을 PowerPoint 파일(.pptx)로. 발표자 노트, 정답·예상 답 클릭 등장, 디자인(교과) 색이 들어간다. 글꼴은 맑은 고딕.
         --subject 국어·수학처럼 교과 이름을 주면 그 교과 디자인의 색을 쓴다(--design 이 앞선다)
         render 에 --format pptx 를 붙여도 같다
validate 덱 형식 검사. 오류가 있으면 끝 코드 1
schema   덱 JSON 형식(docs/schema.md). --rules 는 작성 안내(docs/authoring.md), --all 은 둘 다
designs  고를 수 있는 디자인. 기본은 디자인 묶음별 한 줄, --all 은 색마다 한 줄(약 1,000개)
         --find 이름   한글 이름으로 찾기(꼭 맞으면 그 id, 아니면 후보)
         --pick        교과·주제·학교급에 맞는 디자인 고르기(교사가 디자인을 말하지 않았을 때)`;

class UsageError extends Error {}

function parseArgs(argv) {
  const out = { _: [] };
  const flags = new Set(["student", "force", "json", "all", "rules", "help", "pick"]);
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === "-o") { out.out = argv[++i]; continue; }
    if (a.startsWith("--")) {
      const [k, v] = a.slice(2).split("=");
      if (flags.has(k)) out[k] = true;
      else if (["design", "fonts", "group", "out", "format", "subject", "find", "topic", "level", "count"].includes(k)) {
        const val = v != null ? v : argv[++i];
        if (val == null) throw new UsageError("--" + k + " 뒤에 값이 필요합니다.");
        out[k] = val;
      } else throw new UsageError("모르는 옵션입니다: " + a);
      continue;
    }
    out._.push(a);
  }
  return out;
}

function readDeck(file) {
  if (!file) throw new UsageError("덱 JSON 파일 경로가 필요합니다.");
  if (!fs.existsSync(file)) throw new UsageError("파일이 없습니다: " + file);
  const text = fs.readFileSync(file, "utf8").replace(/^﻿/, "");
  try { return JSON.parse(text); }
  catch (e) { const err = new Error("JSON을 읽지 못했습니다(" + file + "): " + e.message + ". 따옴표·쉼표·괄호를 확인하세요."); err.code = 1; throw err; }
}

function printReport(r, io) {
  r.errors.forEach((m) => io.err("오류  " + m));
  r.warnings.forEach((m) => io.err("알림  " + m));
}

function cmdValidate(a, io) {
  const deck = readDeck(a._[1]);
  const r = validateDeck(deck, { design: a.design });
  if (a.json) { io.out(JSON.stringify(r, null, 2)); return r.ok ? 0 : 1; }
  printReport(r, io);
  io.out(r.ok ? "검사 통과: 장면 " + deck.slides.length + "개" + (r.warnings.length ? ", 알림 " + r.warnings.length + "개" : "") : "검사 실패: 오류 " + r.errors.length + "개");
  return r.ok ? 0 : 1;
}

function cmdRender(a, io) {
  const file = a._[1];
  const out = a.out;
  if (!out) throw new UsageError("-o <out.html> 로 저장할 파일을 정해 주세요.");
  if (a.format === "pptx") return cmdPptx(a, io);
  if (a.format && a.format !== "html") throw new UsageError("--format 은 html 또는 pptx 입니다.");
  if (a.fonts && !["embed", "none"].includes(a.fonts)) throw new UsageError("--fonts 는 embed 또는 none 입니다.");
  const deck = readDeck(file);
  const r = validateDeck(deck, { design: a.design });
  printReport(r, io);
  if (!r.ok && !a.force) { io.err("검사 오류가 있어 그리지 않았습니다. 고친 뒤 다시 하거나 --force 를 붙이세요."); return 1; }
  const res = buildHtml(deck, { design: a.design, fonts: a.fonts, student: !!a.student, baseDir: deckDir(file) });
  res.warnings.forEach((m) => io.err("알림  " + m));
  fs.mkdirSync(path.dirname(path.resolve(out)), { recursive: true });
  fs.writeFileSync(out, res.html, "utf8");
  const kb = Math.round(Buffer.byteLength(res.html) / 1024);
  io.out("저장했습니다: " + out + " (장면 " + deck.slides.length + "개, 디자인 " + res.design + ", " + kb + "KB" +
    (res.fontKeys.length ? ", 글꼴 " + res.fontKeys.join("·") : "") + ")");
  return 0;
}

function cmdPptx(a, io) {
  const file = a._[1];
  const out = a.out;
  if (!out) throw new UsageError("-o <out.pptx> 로 저장할 파일을 정해 주세요.");
  if (!/\.pptx$/i.test(out)) throw new UsageError("저장할 파일 이름은 .pptx 로 끝나야 합니다: " + out);
  if (a.fonts) throw new UsageError("--fonts 는 HTML(render)에만 씁니다. PPTX는 글꼴을 넣지 않습니다(맑은 고딕).");
  if (a.subject && !subjectNames().includes(a.subject)) throw new UsageError("모르는 교과입니다: " + a.subject + " (" + subjectNames().join(", ") + ")");
  const deck = readDeck(file);
  const r = validateDeck(deck, { design: a.design });
  printReport(r, io);
  if (!r.ok && !a.force) { io.err("검사 오류가 있어 만들지 않았습니다. 고친 뒤 다시 하거나 --force 를 붙이세요."); return 1; }
  const res = buildPptx(deck, { design: a.design, subject: a.subject, student: !!a.student, baseDir: deckDir(file) });
  res.warnings.forEach((m) => io.err("알림  " + m));
  fs.mkdirSync(path.dirname(path.resolve(out)), { recursive: true });
  fs.writeFileSync(out, res.buffer);
  io.out("저장했습니다: " + out + " (장면 " + res.slides + "개, 디자인 " + res.design + ", " + Math.round(res.buffer.length / 1024) + "KB" + (a.student ? ", 학생용" : "") + ")");
  return 0;
}

function cmdSchema(a, io) {
  const parts = a.all ? ["schema.md", "authoring.md"] : a.rules ? ["authoring.md"] : ["schema.md"];
  io.out(parts.map((p) => fs.readFileSync(path.join(DOCS, p), "utf8")).join("\n\n"));
  return 0;
}

function cmdDesigns(a, io) {
  if (a.find != null) {
    const res = chooseDesign(a.find);
    if (a.json) { io.out(JSON.stringify(res, null, 2)); return res.id ? 0 : 1; }
    if (res.id) { const d = listDesigns().find((x) => x.id === res.id); io.out(res.id + "  " + d.name + " — " + (d.subLabel || d.groupLabel)); return 0; }
    io.err(designChoiceMessage(a.find, res));
    res.candidates.forEach((c) => io.out(c.id.padEnd(16) + " " + c.label));
    return 1;
  }
  if (a.pick) {
    const count = a.count != null ? Number(a.count) : 1;
    if (!Number.isInteger(count) || count < 1) throw new UsageError("--count 는 1 이상의 정수여야 합니다.");
    const picked = pickDesigns({ subject: a.subject, topic: a.topic, level: a.level, count });
    if (a.json) { io.out(JSON.stringify(picked, null, 2)); return 0; }
    picked.forEach((c) => io.out(c.id.padEnd(16) + " " + c.label + " — " + c.why));
    return 0;
  }
  let list = listDesigns();
  if (a.group) {
    list = list.filter((d) => d.group === a.group || d.sub === a.group || d.groupLabel === a.group || d.subLabel === a.group);
    if (!list.length) throw new UsageError("그런 분류가 없습니다: " + a.group + ". 분류: " + [...new Set(listDesigns().map((d) => d.group + "(" + d.groupLabel + ")"))].join(", "));
  }
  if (a.json) { io.out(JSON.stringify(list, null, 2)); return 0; }
  if (a.all) { list.forEach((d) => io.out(d.id.padEnd(16) + " " + d.name + " — " + (d.subLabel || d.groupLabel))); return 0; }
  /* 묶음별 한 줄: 같은 디자인의 색 갈래는 -c0 … -c9 */
  const fams = new Map();
  list.forEach((d) => { if (!fams.has(d.family)) fams.set(d.family, []); fams.get(d.family).push(d); });
  io.out("디자인 " + list.length + "개 (묶음 " + fams.size + "개). id를 --design 이나 덱의 \"theme\"에 씁니다.");
  for (const [fam, ds] of fams) {
    const d0 = ds[0];
    if (d0.builtin) { io.out(d0.id.padEnd(16) + " [기본] " + d0.name + " — " + d0.desc); continue; }
    const colors = ds.map((d) => d.id.slice(fam.length + 1) + " " + d.name.split(" · ").pop()).join(", ");
    io.out((fam + "-c0").padEnd(16) + " [" + (d0.subLabel || d0.groupLabel) + "] " + d0.name.split(" · ")[0] + " — 색: " + colors);
  }
  return 0;
}

/**
 * @param {string[]} argv 명령 뒤 인자들
 * @param {{out:(s:string)=>void, err:(s:string)=>void}} [io]
 * @returns {number} 끝 코드
 */
export function run(argv, io = { out: (s) => process.stdout.write(s + "\n"), err: (s) => process.stderr.write(s + "\n") }) {
  try {
    const a = parseArgs(argv);
    const cmd = a._[0];
    if (!cmd || cmd === "help" || a.help) { io.out(HELP); return cmd ? 0 : 2; }
    if (cmd === "render") return cmdRender(a, io);
    if (cmd === "pptx") return cmdPptx(a, io);
    if (cmd === "validate") return cmdValidate(a, io);
    if (cmd === "schema") return cmdSchema(a, io);
    if (cmd === "designs") return cmdDesigns(a, io);
    throw new UsageError("모르는 명령입니다: " + cmd);
  } catch (e) {
    if (e instanceof UsageError) { io.err("명령 오류: " + e.message); io.err("도움말: teachwright-slides help"); return 2; }
    io.err("실패: " + (e && e.message ? e.message : String(e)));
    return 1;
  }
}

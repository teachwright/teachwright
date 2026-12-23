#!/usr/bin/env node
/* 글꼴 묶음 만들기 (패키지를 준비하는 사람만 쓴다. 사용자는 부르지 않는다).

   하는 일: Teachpod 글꼴 폴더(public/fonts)에서 고른 글꼴만 packages/slides/fonts/ 로 옮긴다.
   - woff2 파일은 그대로 복사한다.
   - ttf 파일은 WOFF 1.0으로 감싼다(표마다 zlib 압축). 글리프·이름·메타데이터는 바꾸지 않는다.
     SIL OFL FAQ 2.4: 원래 글꼴 자료를 WOFF 압축 말고는 바꾸지 않고 WOFF 메타데이터를 넣지 않으면
     수정본(Modified Version)이 아니므로 예약 글꼴 이름을 그대로 쓸 수 있다.
   - 글꼴마다 LICENSE.txt를 함께 복사하고, fonts/fonts.json 목록을 쓴다.

   쓰는 법: node scripts/build-fonts.mjs "<Teachpod 폴더>/public/fonts"
   원본 폴더는 읽기만 한다. */
import fs from "node:fs";
import path from "node:path";
import zlib from "node:zlib";
import { fileURLToPath } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const OUT = path.join(HERE, "..", "fonts");

/* 넣을 글꼴 (열쇠 = Teachpod fonts.json 의 key). 고른 까닭은 README "글꼴" 절 */
export const BUNDLE = ["pretendard", "suit", "wanted", "plex", "jua", "dohyeon", "blackhan", "gowun", "myeongjo", "sunflower", "hahmlet", "plexmono", "gugi", "orbit", "hanna", "singleday"];
/* 굵기를 덜어 넣는 글꼴 (용량을 줄이려고). 빠진 굵기는 브라우저가 가까운 굵기로 그린다 */
const ONLY_WEIGHTS = { myeongjo: ["400", "700"] };

const align4 = (n) => (n + 3) & ~3;

/* sfnt(ttf/otf) → WOFF 1.0 */
export function sfntToWoff(buf) {
  const flavor = buf.readUInt32BE(0);
  if (flavor === 0x74746366) throw new Error("ttc(글꼴 모음)은 지원하지 않습니다");
  const num = buf.readUInt16BE(4);
  const tables = [];
  for (let i = 0; i < num; i++) {
    const p = 12 + i * 16;
    const tag = buf.toString("latin1", p, p + 4);
    const checksum = buf.readUInt32BE(p + 4), offset = buf.readUInt32BE(p + 8), length = buf.readUInt32BE(p + 12);
    const data = buf.subarray(offset, offset + length);
    const z = zlib.deflateSync(data, { level: 9 });
    tables.push({ tag, checksum, origLength: length, data: z.length < length ? z : data });
  }
  tables.sort((a, b) => (a.tag < b.tag ? -1 : a.tag > b.tag ? 1 : 0));
  const headerLen = 44 + 20 * num;
  let off = headerLen;
  const placed = tables.map((t) => { const o = off; off = align4(off + t.data.length); return { ...t, offset: o }; });
  const total = off;
  const sfntSize = 12 + 16 * num + tables.reduce((a, t) => a + align4(t.origLength), 0);
  const out = Buffer.alloc(total);
  out.writeUInt32BE(0x774f4646, 0);
  out.writeUInt32BE(flavor, 4);
  out.writeUInt32BE(total, 8);
  out.writeUInt16BE(num, 12);
  out.writeUInt16BE(0, 14);
  out.writeUInt32BE(sfntSize, 16);
  out.writeUInt16BE(1, 20);
  out.writeUInt16BE(0, 22);
  /* 24~43: 메타데이터·개인 자료 없음(0) */
  placed.forEach((t, i) => {
    const p = 44 + i * 20;
    out.write(t.tag, p, 4, "latin1");
    out.writeUInt32BE(t.offset, p + 4);
    out.writeUInt32BE(t.data.length, p + 8);
    out.writeUInt32BE(t.origLength, p + 12);
    out.writeUInt32BE(t.checksum, p + 16);
    t.data.copy(out, t.offset);
  });
  return out;
}

function main(src) {
  const manifest = JSON.parse(fs.readFileSync(path.join(src, "fonts.json"), "utf8"));
  fs.mkdirSync(OUT, { recursive: true });
  const list = [];
  const licenses = [...BUNDLE].sort().map((key) => `===== fonts/${key} =====\n\n${fs.readFileSync(path.join(src, key, "LICENSE.txt"), "utf8").trimEnd()}\n`);
  fs.writeFileSync(path.join(OUT, "LICENSES.txt"), licenses.join("\n"));
  for (const key of BUNDLE) {
    const f = manifest.find((x) => x.key === key);
    if (!f) throw new Error("원본 목록에 없는 글꼴: " + key);
    const dir = path.join(OUT, key);
    fs.mkdirSync(dir, { recursive: true });
    fs.copyFileSync(path.join(src, key, "LICENSE.txt"), path.join(dir, "LICENSE.txt"));
    const files = [];
    for (const file of f.files.filter((x) => !ONLY_WEIGHTS[key] || ONLY_WEIGHTS[key].includes(String(x.weight)))) {
      const from = path.join(src, file.path.replace(/^\/fonts\//, ""));
      const base = path.basename(from);
      let name, data;
      if (file.format === "woff2") { name = base; data = fs.readFileSync(from); }
      else { name = base.replace(/\.(ttf|otf)$/i, ".woff"); data = sfntToWoff(fs.readFileSync(from)); }
      fs.writeFileSync(path.join(dir, name), data);
      files.push({ file: key + "/" + name, format: file.format === "woff2" ? "woff2" : "woff", weight: String(file.range || file.weight || 400), style: file.style || "normal", bytes: data.length });
    }
    list.push({ key, name: f.name, family: f.family, license: f.license, source: f.source, copyright: f.copyright, files });
    console.log(key.padEnd(12), files.map((x) => x.file + " " + Math.round(x.bytes / 1024) + "KB").join(", "));
  }
  fs.writeFileSync(path.join(OUT, "fonts.json"), JSON.stringify(list, null, 2) + "\n");
  const sum = list.reduce((a, f) => a + f.files.reduce((b, x) => b + x.bytes, 0), 0);
  console.log("합계", (sum / 1048576).toFixed(2) + "MB");
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const src = process.argv[2];
  if (!src) { console.error("쓰는 법: node scripts/build-fonts.mjs <Teachpod public/fonts 폴더>"); process.exit(2); }
  main(src);
}

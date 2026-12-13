/**
 * hwpx 묶음(zip)을 웹 표준만으로 만든다 (Workers·Node 18+ 공통).
 * 첫 항목 mimetype 은 압축하지 않고(한글이 형식을 알아보는 자리), 나머지는 CompressionStream('deflate-raw') 로 줄인다.
 */

export interface ZipEntry {
  name: string;
  data: Uint8Array;
  /** true 면 압축하지 않고 그대로 넣는다 (mimetype). */
  stored?: boolean;
}

/** 미리 줄여 둔 항목 (바뀌지 않는 서식 파일). data 는 raw deflate, crc·size 는 원래 내용의 값. */
export interface DeflatedEntry {
  name: string;
  deflated: Uint8Array;
  crc: number;
  size: number;
}

const isDeflated = (entry: ZipEntry | DeflatedEntry): entry is DeflatedEntry => 'deflated' in entry;

// 8바이트씩 읽는 CRC-32 표 (slice-by-8). 한 바이트씩 읽을 때보다 몇 배 빨라, 큰 본문(시험지 약 300KB)도 CPU 한도 안에 든다
const CRC_TABLES = (() => {
  const tables = new Int32Array(256 * 8);
  for (let n = 0; n < 256; n += 1) {
    let c = n;
    for (let k = 0; k < 8; k += 1) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
    tables[n] = c;
  }
  for (let n = 0; n < 256; n += 1) {
    for (let t = 1; t < 8; t += 1) {
      const prev = tables[(t - 1) * 256 + n] as number;
      tables[t * 256 + n] = (tables[prev & 0xff] as number) ^ (prev >>> 8);
    }
  }
  return tables;
})();

export function crc32(data: Uint8Array): number {
  const t = CRC_TABLES;
  let crc = -1;
  let i = 0;
  const end8 = data.length - (data.length % 8);
  for (; i < end8; i += 8) {
    const a = (crc ^ (data[i]! | (data[i + 1]! << 8) | (data[i + 2]! << 16) | (data[i + 3]! << 24)));
    crc = t[1792 + (a & 0xff)]! ^ t[1536 + ((a >>> 8) & 0xff)]! ^ t[1280 + ((a >>> 16) & 0xff)]! ^ t[1024 + (a >>> 24)]!
      ^ t[768 + data[i + 4]!]! ^ t[512 + data[i + 5]!]! ^ t[256 + data[i + 6]!]! ^ t[data[i + 7]!]!;
  }
  for (; i < data.length; i += 1) crc = t[(crc ^ data[i]!) & 0xff]! ^ (crc >>> 8);
  return (crc ^ -1) >>> 0;
}

async function deflateRaw(data: Uint8Array): Promise<Uint8Array> {
  const stream = new Blob([data]).stream().pipeThrough(new CompressionStream('deflate-raw'));
  return new Uint8Array(await new Response(stream).arrayBuffer());
}

/** zip 의 날짜·시각 (MS-DOS 형식, 2초 단위). */
function dosStamp(moment: Date): { time: number; date: number } {
  return {
    time: (moment.getUTCHours() << 11) | (moment.getUTCMinutes() << 5) | Math.floor(moment.getUTCSeconds() / 2),
    date: ((moment.getUTCFullYear() - 1980) << 9) | ((moment.getUTCMonth() + 1) << 5) | moment.getUTCDate(),
  };
}

const encoder = new TextEncoder();

export async function buildZip(entries: readonly (ZipEntry | DeflatedEntry)[], moment: Date = new Date()): Promise<Uint8Array> {
  const { time, date } = dosStamp(moment);
  const locals: Uint8Array[] = [];
  const centrals: Uint8Array[] = [];
  let offset = 0;
  for (const entry of entries) {
    const name = encoder.encode(entry.name);
    const stored = !isDeflated(entry) && entry.stored === true;
    const body = isDeflated(entry) ? entry.deflated : stored ? entry.data : await deflateRaw(entry.data);
    const method = stored ? 0 : 8;
    const crc = isDeflated(entry) ? entry.crc : crc32(entry.data);
    const size = isDeflated(entry) ? entry.size : entry.data.length;
    const local = new Uint8Array(30 + name.length);
    const lv = new DataView(local.buffer);
    lv.setUint32(0, 0x04034b50, true);
    lv.setUint16(4, 20, true);
    lv.setUint16(6, 0x0800, true);          // 이름은 UTF-8
    lv.setUint16(8, method, true);
    lv.setUint16(10, time, true);
    lv.setUint16(12, date, true);
    lv.setUint32(14, crc, true);
    lv.setUint32(18, body.length, true);
    lv.setUint32(22, size, true);
    lv.setUint16(26, name.length, true);
    local.set(name, 30);
    const central = new Uint8Array(46 + name.length);
    const cv = new DataView(central.buffer);
    cv.setUint32(0, 0x02014b50, true);
    cv.setUint16(4, 20, true);
    cv.setUint16(6, 20, true);
    cv.setUint16(8, 0x0800, true);
    cv.setUint16(10, method, true);
    cv.setUint16(12, time, true);
    cv.setUint16(14, date, true);
    cv.setUint32(16, crc, true);
    cv.setUint32(20, body.length, true);
    cv.setUint32(24, size, true);
    cv.setUint16(28, name.length, true);
    cv.setUint32(42, offset, true);
    central.set(name, 46);
    locals.push(local, body);
    centrals.push(central);
    offset += local.length + body.length;
  }
  const centralSize = centrals.reduce((sum, part) => sum + part.length, 0);
  const end = new Uint8Array(22);
  const ev = new DataView(end.buffer);
  ev.setUint32(0, 0x06054b50, true);
  ev.setUint16(8, entries.length, true);
  ev.setUint16(10, entries.length, true);
  ev.setUint32(12, centralSize, true);
  ev.setUint32(16, offset, true);
  const parts = [...locals, ...centrals, end];
  const out = new Uint8Array(parts.reduce((sum, part) => sum + part.length, 0));
  let at = 0;
  for (const part of parts) {
    out.set(part, at);
    at += part.length;
  }
  return out;
}

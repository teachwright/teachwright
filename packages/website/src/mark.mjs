/**
 * Teachwright 마크의 하나뿐인 원본. 로고·배너·서버 아이콘은 모두 여기서 만든다 (sync-mark.mjs).
 * 모양: 중심 (60,60)인 닫힌 곡선 두 개를 evenodd 로 채운다. 배경은 투명하다.
 */
import { deflateSync } from 'node:zlib';

const CENTER = 60;
const SEGMENTS = 24;
/** r = base + swing·cos(6t), 점의 각도는 t + turn */
export const CURVES = [
  { base: 42, swing: 8, turn: 0 },
  { base: 17, swing: 7, turn: Math.PI / 6 },
];
const GRADIENT = { from: 15, to: 105, stops: [[0, '#ffb02e'], [0.5, '#ff4d4d'], [1, '#d92b9c']] };
const SIZE = 120;

export function pointAt({ base, swing, turn }, t) {
  const r = base + swing * Math.cos(6 * t);
  return [CENTER + r * Math.cos(t + turn), CENTER + r * Math.sin(t + turn)];
}

function slopeAt({ base, swing, turn }, t) {
  const r = base + swing * Math.cos(6 * t);
  const dr = -6 * swing * Math.sin(6 * t);
  const [cos, sin] = [Math.cos(t + turn), Math.sin(t + turn)];
  return [dr * cos - r * sin, dr * sin + r * cos];
}

const round = (value) => Math.round(value * 100) / 100 || 0;

/** 곡선 하나의 베지어 구간들: [시작점, 조절점1, 조절점2, 끝점]. 구간 끝의 기울기를 맞춰 매끄럽다. */
export function segments(curve) {
  const step = (2 * Math.PI) / SEGMENTS;
  return Array.from({ length: SEGMENTS }, (_, i) => {
    const [t0, t1] = [i * step, ((i + 1) % SEGMENTS) * step];
    const [p0, p1, d0, d1] = [pointAt(curve, t0), pointAt(curve, t1), slopeAt(curve, t0), slopeAt(curve, t1)];
    return [
      p0,
      p0.map((v, k) => v + (d0[k] * step) / 3),
      p1.map((v, k) => v - (d1[k] * step) / 3),
      p1,
    ].map((point) => point.map(round));
  });
}

export const MARK_PATH = CURVES.map((curve) => {
  const parts = segments(curve);
  return `M${parts[0][0].join(' ')}${parts.map(([, a, b, end]) => `C${[...a, ...b, ...end].join(' ')}`).join('')}Z`;
}).join('');

/** svg 안에 넣는 조각. id 는 한 문서 안에서 겹치지 않게 부르는 쪽이 정한다. */
export function markFragment(id) {
  const stops = GRADIENT.stops.map(([offset, color]) => `<stop offset="${offset}" stop-color="${color}"/>`).join('');
  return `<defs><linearGradient id="${id}" gradientUnits="userSpaceOnUse" x1="${GRADIENT.from}" y1="${GRADIENT.from}" x2="${GRADIENT.to}" y2="${GRADIENT.to}">${stops}</linearGradient></defs>`
    + `<path fill="url(#${id})" fill-rule="evenodd" d="${MARK_PATH}"/>`;
}

export const logoSvg = () => `<svg xmlns="http://www.w3.org/2000/svg" width="${SIZE}" height="${SIZE}" viewBox="0 0 ${SIZE} ${SIZE}" role="img" aria-label="Teachwright 로고">
<title>Teachwright 로고</title>
${markFragment('mark')}
</svg>
`;

const MARK_BLOCK = /( *)<!-- 마크 시작[^>]*-->[\s\S]*?<!-- 마크 끝 -->/;

/** 배너의 표시 사이를 지금 마크로 바꾼다. */
export function replaceBannerMark(svg) {
  if (!MARK_BLOCK.test(svg)) throw new Error('배너에 「마크 시작」「마크 끝」 표시가 없습니다.');
  return svg.replace(MARK_BLOCK, (_, indent) => [
    '<!-- 마크 시작 (npm run mark:sync 가 만든다) -->',
    `<g transform="translate(72 84)">${markFragment('mark')}</g>`,
    '<!-- 마크 끝 -->',
  ].map((line) => indent + line).join('\n'));
}

// ---------------------------------------------------------------- PNG (서버 아이콘)
const CURVE_STEPS = 16;
const SAMPLES = 4;

function polygon(curve) {
  return segments(curve).flatMap(([p0, a, b, p1]) => Array.from({ length: CURVE_STEPS }, (_, i) => {
    const t = i / CURVE_STEPS;
    const u = 1 - t;
    return [0, 1].map((k) => u ** 3 * p0[k] + 3 * u * u * t * a[k] + 3 * u * t * t * b[k] + t ** 3 * p1[k]);
  }));
}

/** 가로줄 y 가 도형의 가장자리와 만나는 x 들 (작은 것부터). 짝수 번째와 홀수 번째 사이가 안쪽이다. */
function crossings(polygons, y) {
  return polygons.flatMap((points) => points.flatMap((p, i) => {
    const q = points[(i + 1) % points.length];
    return (p[1] <= y) === (q[1] <= y) ? [] : [p[0] + ((y - p[1]) * (q[0] - p[0])) / (q[1] - p[1])];
  })).sort((a, b) => a - b);
}

function colorAt(x, y) {
  const at = Math.min(1, Math.max(0, (x + y - 2 * GRADIENT.from) / (2 * (GRADIENT.to - GRADIENT.from))));
  const index = at < GRADIENT.stops[1][0] ? 0 : 1;
  const [[o0, c0], [o1, c1]] = GRADIENT.stops.slice(index, index + 2);
  const part = (at - o0) / (o1 - o0);
  return [1, 3, 5].map((k) => {
    const [a, b] = [c0, c1].map((color) => parseInt(color.slice(k, k + 2), 16));
    return Math.round(a + (b - a) * part);
  });
}

/** 투명 배경 RGBA 화소 (size × size × 4). */
export function markPixels(size) {
  const polygons = CURVES.map(polygon);
  const unit = SIZE / size;
  const pixels = Buffer.alloc(size * size * 4);
  for (let row = 0; row < size; row += 1) {
    const lines = Array.from({ length: SAMPLES }, (_, s) => crossings(polygons, (row + (s + 0.5) / SAMPLES) * unit));
    for (let col = 0; col < size; col += 1) {
      let hits = 0;
      for (const line of lines) {
        for (let s = 0; s < SAMPLES; s += 1) {
          const x = (col + (s + 0.5) / SAMPLES) * unit;
          hits += line.filter((edge) => edge <= x).length % 2;
        }
      }
      if (hits) pixels.set([...colorAt((col + 0.5) * unit, (row + 0.5) * unit), Math.round((hits * 255) / SAMPLES ** 2)], (row * size + col) * 4);
    }
  }
  return pixels;
}

function crc32(bytes) {
  let crc = ~0;
  for (const byte of bytes) {
    crc ^= byte;
    for (let k = 0; k < 8; k += 1) crc = (crc >>> 1) ^ (crc & 1 ? 0xedb88320 : 0);
  }
  return ~crc >>> 0;
}

function chunk(type, data) {
  const body = Buffer.concat([Buffer.from(type, 'latin1'), data]);
  const [length, crc] = [Buffer.alloc(4), Buffer.alloc(4)];
  length.writeUInt32BE(data.length);
  crc.writeUInt32BE(crc32(body));
  return Buffer.concat([length, body, crc]);
}

/** 압축하기 전의 줄들: 줄마다 필터 바이트 1(왼쪽과의 차이)을 앞에 둔다. */
export function pngLines(size) {
  const pixels = markPixels(size);
  return Buffer.concat(Array.from({ length: size }, (_, row) => {
    const line = pixels.subarray(row * size * 4, (row + 1) * size * 4);
    return Buffer.from([1, ...line.map((value, i) => value - (i >= 4 ? line[i - 4] : 0))]);
  }));
}

export function markPng(size) {
  const header = Buffer.alloc(13);
  header.writeUInt32BE(size, 0);
  header.writeUInt32BE(size, 4);
  header.set([8, 6, 0, 0, 0], 8);
  return Buffer.concat([
    Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]),
    chunk('IHDR', header),
    chunk('IDAT', deflateSync(pngLines(size), { level: 9 })),
    chunk('IEND', Buffer.alloc(0)),
  ]);
}

export const SERVER_ICON_SIZE = 96;

/** packages/mcp/src/mark.ts 의 글. png 는 base64 로 적은 PNG 파일이다. */
export const serverMarkSource = (png) => `// 자동으로 만든 파일. 고치지 말고 packages/website/src/mark.mjs 를 고친 뒤 npm run mark:sync -w packages/website 를 돌린다.

/** Teachwright 마크의 svg 조각 (viewBox 0 0 ${SIZE} ${SIZE}, 배경 투명). */
export const MARK_SVG = '${markFragment('mark')}';

/** 연결한 앱에 알리는 아이콘 (MCP serverInfo.icons). 모든 앱이 읽어야 하는 형식인 PNG 를 주소 없이 그대로 담는다. */
export const SERVER_ICONS = [{
  src: 'data:image/png;base64,${png}',
  mimeType: 'image/png',
  sizes: ['${SERVER_ICON_SIZE}x${SERVER_ICON_SIZE}'],
}];
`;

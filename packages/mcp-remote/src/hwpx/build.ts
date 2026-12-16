/**
 * 학습지 한글(hwpx) 파일을 만든다. 원격 MCP(Worker)용 시제품.
 *
 * 글자·문단 모양과 쪽 설정은 shared/scripts/make_hwpx.py 가 원본이다. tools/export_hwpx_template.py 가 그 생성기로
 * 만든 header.xml·쪽 설정을 template.json 에 담고, 여기서는 본문(section0.xml)만 같은 규칙으로 만든다.
 * 받는 블록은 파이썬 생성기의 일부(제목·소제목·문단·글머리·번호·표·답 칸·빈 줄·쪽 나눔)이고 이름과 뜻이 같다.
 */
import TEMPLATE_JSON from './template.json' with { type: 'json' };
import { buildZip, type DeflatedEntry, type ZipEntry } from './zip.js';

export type CharName = 'body' | 'bold' | 'body_ul' | 'title' | 'h1' | 'h2' | 'cell' | 'cell_bold' | 'cell_ul' | 'spacer';
export type ParaName = 'body' | 'left' | 'center' | 'right' | 'body_keep' | 'left_keep' | 'center_keep' | 'right_keep' | 'title' | 'heading' | 'item' | 'item_num1' | 'item_num2'
  | 'spacer' | 'cell' | 'cell_center' | 'cell_right'
  | 'stem' | 'stem_free' | 'choice_cell' | 'choice_anchor' | 'choice_anchor_keep' | 'box_anchor' | 'box_anchor_keep' | 'box_text' | 'box_item' | 'box_label';

/** tools/export_hwpx_template.py 가 쓰는 template.json 의 꼴. */
export interface HwpxTemplate {
  order: string[];
  entries: Record<string, { text?: string; deflated?: string; crc?: number; size?: number }>;
  sectionOpening: string;
  sectionRun: string;
  sheetSectionRun: string;
  bodyWidth: number;
  sheetBodyWidth: number;
  char: Record<CharName, number>;
  para: Record<ParaName, number>;
  border: number;
  headerBorder: number;
  noBorder: number;
  numbers: {
    rowHeight: number; answerLineHeight: number; cellMarginX: number; cellMarginY: number;
    tableOutMargin: number; tableOutMarginV: number; inlineTableMaxHeight: number; previewLimit: number;
    inlineOneRowMaxHeight: number; inlineHeadedTableMaxHeight: number; rowSplitLimit: number; columnGap: number; footerHeight: number;
  };
  columnLine: string;
  mimetype: string;
}

export const TEMPLATE = TEMPLATE_JSON as HwpxTemplate;

export const HWPX_LIMITS = {
  blocks: 120,
  textChars: 1_000,
  totalChars: 20_000,
  items: 30,
  tableRows: 40,
  tableCols: 8,
  answerLines: 20,
} as const;

export type Align = 'justify' | 'left' | 'center' | 'right';
export type WorksheetBlock =
  | { type: 'heading'; text: string; level?: number | undefined }
  | { type: 'paragraph'; text: string; align?: Align | undefined; keepWithNext?: boolean | undefined }
  | { type: 'bullets'; items: string[] }
  | { type: 'numbered'; items: string[]; start?: number | undefined }
  | { type: 'table'; header?: string[] | undefined; rows: string[][]; widths?: number[] | undefined }
  | { type: 'answer_box'; lines?: number | undefined }
  | { type: 'blank' }
  | { type: 'page_break' };

export interface WorksheetSpec {
  title?: string | undefined;
  blocks: WorksheetBlock[];
}

export class HwpxInputError extends Error {}

const BLOCK_TYPES = ['heading', 'paragraph', 'bullets', 'numbered', 'table', 'answer_box', 'blank', 'page_break'];
const ALIGN_TO_PARA: Record<Align, ParaName> = { justify: 'body', left: 'left', center: 'center', right: 'right' };
const KEEP_TARGETS: readonly string[] = ['table', 'answer_box'];
/**
 * **굵게**·__밑줄__ 표기 (make_hwpx.MARKUP 과 같다). 영문·숫자에 붙은 짝(2**3**4)은 표기가 아니다.
 * 밑줄은 정확히 두 개짜리 짝만 표기다. 세 개 이상 이어지면 손으로 쓰는 빈칸("이름 ____")이라 글자 그대로 둔다.
 */
export const MARKUP = /(?<![A-Za-z0-9])\*\*(.+?)\*\*(?![A-Za-z0-9])|(?<![A-Za-z0-9])(?<!_)__(?!_)(.+?)(?<!_)__(?!_)(?![A-Za-z0-9])/gsu;
const N = TEMPLATE.numbers;
const TABLE_WIDTH = TEMPLATE.bodyWidth - 2 * N.tableOutMargin;

// ---------------------------------------------------------------- 입력 검사

const isRecord = (value: unknown): value is Record<string, unknown> => typeof value === 'object' && value !== null && !Array.isArray(value);

function text(value: unknown, where: string, counter: { chars: number }): string {
  if (value === undefined || value === null) return '';
  if (typeof value !== 'string' && typeof value !== 'number') throw new HwpxInputError(`${where}: 글자여야 합니다`);
  const out = String(value);
  if (out.length > HWPX_LIMITS.textChars) throw new HwpxInputError(`${where}: 글이 너무 깁니다 (${HWPX_LIMITS.textChars}자까지)`);
  counter.chars += out.length;
  if (counter.chars > HWPX_LIMITS.totalChars) throw new HwpxInputError(`문서 전체 글이 너무 깁니다 (${HWPX_LIMITS.totalChars}자까지)`);
  return out;
}

function list(value: unknown, where: string, max: number): unknown[] {
  if (!Array.isArray(value) || value.length === 0) throw new HwpxInputError(`${where}: 하나 이상인 목록이어야 합니다`);
  if (value.length > max) throw new HwpxInputError(`${where}: ${max}개까지 받습니다`);
  return value;
}

function int(value: unknown, where: string, min: number, max: number, fallback: number): number {
  if (value === undefined || value === null) return fallback;
  if (typeof value !== 'number' || !Number.isInteger(value) || value < min || value > max) {
    throw new HwpxInputError(`${where}: ${min}~${max} 사이 정수여야 합니다`);
  }
  return value;
}

function checkBlock(raw: unknown, index: number, counter: { chars: number }): WorksheetBlock {
  const where = `${index + 1}번째 블록`;
  if (!isRecord(raw) || typeof raw.type !== 'string' || !BLOCK_TYPES.includes(raw.type)) {
    throw new HwpxInputError(`${where}: type 은 ${BLOCK_TYPES.join(', ')} 가운데 하나여야 합니다`);
  }
  const at = `${where}(${raw.type})`;
  switch (raw.type) {
    case 'heading':
      return { type: 'heading', text: text(raw.text, at, counter), level: int(raw.level, `${at} level`, 1, 6, 1) };
    case 'paragraph': {
      const align = raw.align ?? 'justify';
      if (typeof align !== 'string' || !(align in ALIGN_TO_PARA)) throw new HwpxInputError(`${at}: align 은 justify, left, center, right`);
      return { type: 'paragraph', text: text(raw.text, at, counter), align: align as Align };
    }
    case 'bullets':
    case 'numbered': {
      const items = list(raw.items, `${at} items`, HWPX_LIMITS.items).map((item, i) => text(item, `${at} ${i + 1}번째 항목`, counter));
      return raw.type === 'bullets' ? { type: 'bullets', items } : { type: 'numbered', items, start: int(raw.start, `${at} start`, 1, 99, 1) };
    }
    case 'table': {
      const header = raw.header === undefined || raw.header === null ? undefined
        : list(raw.header, `${at} header`, HWPX_LIMITS.tableCols).map((cell, i) => text(cell, `${at} 머리 ${i + 1}칸`, counter));
      const rows = list(raw.rows, `${at} rows`, HWPX_LIMITS.tableRows).map((row, r) => (
        list(row, `${at} ${r + 1}행`, HWPX_LIMITS.tableCols).map((cell, c) => text(cell, `${at} ${r + 1}행 ${c + 1}칸`, counter))));
      const cols = header?.length ?? rows[0]?.length ?? 0;
      if ([...(header ? [header] : []), ...rows].some((row) => row.length !== cols)) {
        throw new HwpxInputError(`${at}: 모든 행의 칸 수가 ${cols}개로 같아야 합니다`);
      }
      let widths: number[] | undefined;
      if (raw.widths !== undefined && raw.widths !== null) {
        widths = list(raw.widths, `${at} widths`, HWPX_LIMITS.tableCols) as number[];
        if (widths.length !== cols || widths.some((w) => typeof w !== 'number' || !Number.isFinite(w) || w <= 0 || w > 100)) {
          throw new HwpxInputError(`${at}: widths 는 열 수(${cols})와 같은 개수의 양수(100 이하) 목록이어야 합니다`);
        }
      }
      return { type: 'table', header, rows, widths };
    }
    case 'answer_box':
      return { type: 'answer_box', lines: int(raw.lines, `${at} lines`, 1, HWPX_LIMITS.answerLines, 3) };
    default:
      return { type: raw.type as 'blank' | 'page_break' };
  }
}

/** 받은 값을 검사해 학습지 명세로 돌려준다. 잘못되면 교사에게 그대로 보여 줄 수 있는 HwpxInputError. */
export function parseWorksheetSpec(raw: unknown): WorksheetSpec {
  if (!isRecord(raw)) throw new HwpxInputError('학습지 내용은 { title, blocks } 꼴이어야 합니다');
  const counter = { chars: 0 };
  const title = text(raw.title, 'title', counter);
  const blocks = list(raw.blocks, 'blocks', HWPX_LIMITS.blocks).map((block, i) => checkBlock(block, i, counter));
  return { title: title || undefined, blocks };
}

// ---------------------------------------------------------------- 본문 XML

/** XML 에 넣을 수 없는 제어 문자·짝 없는 대리 문자를 지운다 (줄바꿈은 남김). make_hwpx_text._clean 과 같다. */
export function clean(value: string): string {
  let out = '';
  for (const ch of value.replace(/\t/g, ' ')) {
    const code = ch.codePointAt(0) ?? 0;
    if ((ch === '\n' || code >= 0x20) && !(code >= 0xd800 && code <= 0xdfff) && code !== 0xfffe && code !== 0xffff) out += ch;
  }
  return out;
}

export const escapeXml = (value: string): string => value.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const xmlText = (value: string): string => escapeXml(clean(value).replace(/\\/g, '＼')).replace(/\n/g, '<hp:lineBreak/>');
const plain = (value: string): string => clean(value.replace(MARKUP, (_, bold, under) => bold ?? under));

const BOLD_OF: Partial<Record<CharName, CharName>> = { body: 'bold', cell: 'cell_bold' };
const UNDERLINE_OF: Partial<Record<CharName, CharName>> = { body: 'body_ul', cell: 'cell_bold' };

function splitWidths(total: number, ratios: readonly number[]): number[] {
  const sum = ratios.reduce((a, b) => a + b, 0);
  const widths = ratios.map((r) => Math.floor((total * r) / sum));
  const last = widths.length - 1;
  widths[last] = (widths[last] ?? 0) + total - widths.reduce((a, b) => a + b, 0);
  return widths;
}

class SectionWriter {
  private paraId = 0;
  private tableId = 0;
  private pageBreakPending = false;
  readonly preview: string[] = [];

  runs(value: string, char: CharName): string {
    const pieces: [string, CharName][] = [];
    let position = 0;
    for (const match of value.matchAll(MARKUP)) {
      pieces.push([value.slice(position, match.index), char]);
      pieces.push(match[1] !== undefined ? [match[1], BOLD_OF[char] ?? char] : [match[2] ?? '', UNDERLINE_OF[char] ?? BOLD_OF[char] ?? char]);
      position = (match.index ?? 0) + match[0].length;
    }
    pieces.push([value.slice(position), char]);
    const runs = pieces.filter(([part]) => part).map(([part, style]) => `<hp:run charPrIDRef="${TEMPLATE.char[style]}"><hp:t>${xmlText(part)}</hp:t></hp:run>`);
    return runs.join('') || `<hp:run charPrIDRef="${TEMPLATE.char[char]}"><hp:t/></hp:run>`;
  }

  paragraph(runs: string, para: ParaName, inCell = false): string {
    const pageBreak = this.pageBreakPending && !inCell;
    if (!inCell) this.pageBreakPending = false;
    this.paraId += 1;
    return `<hp:p id="${this.paraId}" paraPrIDRef="${TEMPLATE.para[para]}" styleIDRef="0" pageBreak="${Number(pageBreak)}" columnBreak="0" merged="0">${runs}</hp:p>`;
  }

  textParagraph(value: string, para: ParaName, char: CharName = 'body'): string {
    this.preview.push(plain(value));
    return this.paragraph(this.runs(value, char), para);
  }

  private cell(value: string, col: number, row: number, width: number, height: number, header: boolean, valign: string): string {
    const content = this.paragraph(this.runs(value, header ? 'cell_bold' : 'cell'), header ? 'cell_center' : 'cell', true);
    return `<hp:tc name="" header="${Number(header)}" hasMargin="0" protect="0" editable="0" dirty="0" borderFillIDRef="${header ? TEMPLATE.headerBorder : TEMPLATE.border}">`
      + `<hp:subList id="" textDirection="HORIZONTAL" lineWrap="BREAK" vertAlign="${valign}" linkListIDRef="0" linkListNextIDRef="0" textWidth="0" textHeight="0" hasTextRef="0" hasNumRef="0">${content}</hp:subList>`
      + `<hp:cellAddr colAddr="${col}" rowAddr="${row}"/><hp:cellSpan colSpan="1" rowSpan="1"/>`
      + `<hp:cellSz width="${width}" height="${height}"/>`
      + `<hp:cellMargin left="${N.cellMarginX}" right="${N.cellMarginX}" top="${N.cellMarginY}" bottom="${N.cellMarginY}"/></hp:tc>`;
  }

  table(header: string[] | undefined, rows: string[][], widths?: number[], rowHeight = N.rowHeight, valign = 'CENTER', splittable = true): string {
    const all = [...(header ? [header] : []), ...rows];
    const cols = all[0]?.length ?? 1;
    const colWidths = splitWidths(TABLE_WIDTH, widths ?? Array(cols).fill(1));
    // 칸 안 줄바꿈만큼 행을 높인다 (파이썬 생성기는 글 길이로도 어림한다. 시제품은 줄바꿈만 센다)
    const heights = all.map((row) => Math.max(rowHeight, ...row.map((cell) => (cell.split('\n').length) * N.rowHeight)));
    const total = heights.reduce((a, b) => a + b, 0);
    const trs = all.map((row, r) => `<hp:tr>${row.map((value, c) => this.cell(value, c, r, colWidths[c] ?? 0, heights[r] ?? N.rowHeight, Boolean(header) && r === 0, valign)).join('')}</hp:tr>`).join('');
    for (const row of all) this.preview.push(row.map(plain).join(' | '));
    const inline = !splittable || total <= N.inlineTableMaxHeight;
    this.tableId += 1;
    const table = `<hp:tbl id="${this.tableId}" zOrder="0" numberingType="TABLE" textWrap="TOP_AND_BOTTOM" textFlow="BOTH_SIDES" lock="0" dropcapstyle="None" pageBreak="${inline ? 'NONE' : 'TABLE'}" repeatHeader="${Number(Boolean(header))}" rowCnt="${all.length}" colCnt="${cols}" cellSpacing="0" borderFillIDRef="${TEMPLATE.border}" noAdjust="0">`
      + `<hp:sz width="${TABLE_WIDTH}" widthRelTo="ABSOLUTE" height="${total}" heightRelTo="ABSOLUTE" protect="0"/>`
      + `<hp:pos treatAsChar="${Number(inline)}" affectLSpacing="0" flowWithText="1" allowOverlap="0" holdAnchorAndSO="0" vertRelTo="PARA" horzRelTo="COLUMN" vertAlign="TOP" horzAlign="LEFT" vertOffset="0" horzOffset="0"/>`
      + `<hp:outMargin left="${N.tableOutMargin}" right="${N.tableOutMargin}" top="${N.tableOutMarginV}" bottom="${N.tableOutMarginV}"/>`
      + `<hp:inMargin left="${N.cellMarginX}" right="${N.cellMarginX}" top="${N.cellMarginY}" bottom="${N.cellMarginY}"/>${trs}</hp:tbl>`;
    const anchor = this.paragraph(`<hp:run charPrIDRef="${TEMPLATE.char.body}">${table}<hp:t/></hp:run>`, 'left');
    // 쪽을 넘어 나뉘는 표 뒤에는 1pt 빈 문단을 둔다 (파이썬 생성기 _spacer 와 같은 까닭)
    return inline ? anchor : anchor + this.paragraph(this.runs('', 'spacer'), 'spacer');
  }

  block(block: WorksheetBlock): string {
    switch (block.type) {
      case 'heading':
        return this.textParagraph(block.text, 'heading', (block.level ?? 1) === 1 ? 'h1' : 'h2');
      case 'paragraph': {
        const para = ALIGN_TO_PARA[block.align ?? 'justify'];
        return this.textParagraph(block.text, block.keepWithNext ? `${para}_keep` as ParaName : para);
      }
      case 'bullets':
        return block.items.map((item) => this.textParagraph(`• ${item}`, 'item')).join('');
      case 'numbered': {
        const start = block.start ?? 1;
        const para: ParaName = start + block.items.length - 1 < 10 ? 'item_num1' : 'item_num2';
        return block.items.map((item, i) => this.textParagraph(`${start + i}. ${item}`, para)).join('');
      }
      case 'table':
        return this.table(block.header, block.rows, block.widths);
      case 'answer_box':
        return this.table(undefined, [['']], undefined, N.answerLineHeight * (block.lines ?? 3), 'TOP', false);
      case 'blank':
        return this.paragraph(this.runs('', 'body'), 'body');
      case 'page_break':
        this.pageBreakPending = true;
        return '';
    }
  }
}

/** 표·답 칸 바로 앞 문단은 다음 블록과 같은 쪽에 둔다 (make_hwpx_lint.with_auto_keep 과 같다). */
function withAutoKeep(blocks: readonly WorksheetBlock[]): WorksheetBlock[] {
  return blocks.map((block, i) => {
    const next = blocks[i + 1];
    return block.type === 'paragraph' && next !== undefined && KEEP_TARGETS.includes(next.type) ? { ...block, keepWithNext: true } : block;
  });
}

export function buildSection(spec: WorksheetSpec): { section: string; preview: string } {
  const writer = new SectionWriter();
  const title = spec.title ?? '';
  if (title) writer.preview.push(clean(title));
  const first = `<hp:p id="0" paraPrIDRef="${TEMPLATE.para[title ? 'title' : 'body']}" styleIDRef="0" pageBreak="0" columnBreak="0" merged="0">`
    + `${TEMPLATE.sectionRun}${writer.runs(title, title ? 'title' : 'body')}</hp:p>`;
  const body = withAutoKeep(spec.blocks).map((block) => writer.block(block)).join('');
  return {
    section: `${TEMPLATE.sectionOpening}${first}${body}</hs:sec>`,
    preview: writer.preview.join('\r\n').slice(0, N.previewLimit),
  };
}

// ---------------------------------------------------------------- 묶음

/** 한국 시각(UTC+9) 날짜 글: "2026년 12월 13일 일요일 오후 6:02:29" (make_hwpx_text.korean_date 와 같은 꼴). */
function koreanDate(moment: Date): string {
  const local = new Date(moment.getTime() + 9 * 3_600_000);
  const hours = local.getUTCHours();
  const pad = (value: number): string => String(value).padStart(2, '0');
  const days = ['일', '월', '화', '수', '목', '금', '토'];
  return `${local.getUTCFullYear()}년 ${local.getUTCMonth() + 1}월 ${local.getUTCDate()}일 ${days[local.getUTCDay()]}요일 `
    + `${hours < 12 ? '오전' : '오후'} ${hours % 12 || 12}:${pad(local.getUTCMinutes())}:${pad(local.getUTCSeconds())}`;
}

function metadata(contentHpf: string, title: string, moment: Date): string {
  const stamp = `${moment.toISOString().slice(0, 19)}Z`;
  return contentHpf
    .replace('<opf:title/>', `<opf:title>${escapeXml(title)}</opf:title>`)
    .replace(/synthetic-fixture-author/g, 'teachwright')
    .replace(/(<opf:meta name="(?:CreatedDate|ModifiedDate)" content="text">)[^<]*/g, `$1${stamp}`)
    .replace(/(<opf:meta name="date" content="text">)[^<]*/, `$1${koreanDate(moment)}`);
}

function docTitle(spec: WorksheetSpec): string {
  if (spec.title) return plain(spec.title);
  const heading = spec.blocks.find((block) => block.type === 'heading');
  return heading && 'text' in heading ? plain(heading.text) : '';
}

const encoder = new TextEncoder();

/** 미리 줄인 서식 항목은 한 번만 풀어 둔다 (요청마다 base64 를 풀지 않게: 무료 요금제 CPU 10ms). */
const DECODED = new Map<string, Uint8Array>();
const decodedEntry = (name: string, value: string): Uint8Array => {
  let bytes = DECODED.get(name);
  if (!bytes) {
    bytes = decodeBase64(value);
    DECODED.set(name, bytes);
  }
  return bytes;
};

function decodeBase64(value: string): Uint8Array {
  const binary = atob(value);
  return Uint8Array.from(binary, (ch) => ch.charCodeAt(0));
}

/** 학습지 명세로 hwpx 파일 바이트를 만든다. spec 은 parseWorksheetSpec 을 거친 값이어야 한다. */
export async function buildWorksheetHwpx(spec: WorksheetSpec, moment: Date = new Date()): Promise<Uint8Array> {
  const { section, preview } = buildSection(spec);
  return packageHwpx(section, preview, docTitle(spec), moment);
}

/** 본문(section0.xml)·미리 보기 글·문서 제목으로 hwpx 묶음을 만든다 (나머지 항목은 template.json 의 미리 줄인 것). */
export async function packageHwpx(section: string, preview: string, title: string, moment: Date): Promise<Uint8Array> {
  const { entries } = TEMPLATE;
  const files: (ZipEntry | DeflatedEntry)[] = TEMPLATE.order.map((name) => {
    if (name === 'mimetype') return { name, data: encoder.encode(TEMPLATE.mimetype), stored: true };
    if (name === 'Contents/section0.xml') return { name, data: encoder.encode(section) };
    if (name === 'Preview/PrvText.txt') return { name, data: encoder.encode(`${preview}\r\n`) };
    if (name === 'Contents/content.hpf') return { name, data: encoder.encode(metadata(entries[name]?.text ?? '', title, moment)) };
    const entry = entries[name];
    if (entry?.deflated === undefined || entry.crc === undefined || entry.size === undefined) throw new Error(`template.json 에 ${name} 이 없음`);
    return { name, deflated: decodedEntry(name, entry.deflated), crc: entry.crc, size: entry.size };
  });
  return buildZip(files, moment);
}

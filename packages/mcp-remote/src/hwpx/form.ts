/**
 * 양식 문서(수행평가 채점 기준표·수업지도안)를 만드는 JS 판이 함께 쓰는 도구.
 *
 * 파이썬 스킬 스크립트(make_rubric_form.py·make_lesson_form.py)를 그대로 옮기므로, 파이썬 정규식·문자열 함수와
 * 결과가 같도록 맞춘 작은 함수들을 둔다. 바꿀 글은 늘 함수로 넘긴다 (JS 의 바꿀 글에서 $ 가 특수 문자라서).
 */
import { buildZip, type DeflatedEntry, type ZipEntry } from './zip.js';
import { HwpxInputError, clean } from './build.js';

/** tools/export_hwpx_forms.py 가 쓰는 양식 JSON 의 꼴. */
export interface FormPackage {
  order: string[];
  entries: Record<string, { text?: string; stored?: boolean; deflated?: string; crc?: number; size?: number }>;
}

export const SECTION = 'Contents/section0.xml';
export const HEADER = 'Contents/header.xml';
export const PREVIEW = 'Preview/PrvText.txt';

/** 입력 오류 (파이썬의 FormError). 교사에게 그대로 보여 준다. */
export class FormError extends HwpxInputError {}

export const escapeXml = (value: string): string => value.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
/** 파이썬 escape(_clean(text)). */
export const xml = (value: string): string => escapeXml(clean(value));

/** 양식이 바뀌어 찾을 자리가 없을 때 (입력 탓이 아님). */
function missing(what: string): never {
  throw new Error(`양식에서 ${what} 을(를) 찾지 못함`);
}

/** re.search(pattern, text).group(n) */
export function group(pattern: RegExp, value: string, n = 0): string {
  const out = pattern.exec(value)?.[n];
  if (out === undefined) missing(String(pattern));
  return out;
}

/** re.findall (그룹 없는 패턴): 겹치지 않는 모든 맞음. */
export function findAll(pattern: RegExp, value: string): string[] {
  const flags = pattern.flags.includes('g') ? pattern.flags : `${pattern.flags}g`;
  return Array.from(value.matchAll(new RegExp(pattern.source, flags)), (found) => found[0]);
}

const groupsOf = (args: unknown[]): string[] => {
  // replace 콜백 인자: (맞은 글, 그룹들..., 위치, 원문[, 이름 그룹]) → 맞은 글과 그룹만
  const at = args.findIndex((arg) => typeof arg === 'number');
  return args.slice(0, at) as string[];
};

/** re.sub(pattern, 함수, text, count=1): 첫 맞음만 바꾼다. */
export function subFirst(value: string, pattern: RegExp, replace: (...groups: string[]) => string): string {
  const once = new RegExp(pattern.source, pattern.flags.replace('g', ''));
  return value.replace(once, (...args: unknown[]) => replace(...groupsOf(args)));
}

/** re.sub(pattern, 함수, text): 모든 맞음을 바꾼다. */
export function subAll(value: string, pattern: RegExp, replace: (...groups: string[]) => string): string {
  const flags = pattern.flags.includes('g') ? pattern.flags : `${pattern.flags}g`;
  return value.replace(new RegExp(pattern.source, flags), (...args: unknown[]) => replace(...groupsOf(args)));
}

/** str.replace(old, new, 1) */
export function replaceOnce(value: string, find: string, replacement: string): string {
  const at = value.indexOf(find);
  return at < 0 ? value : value.slice(0, at) + replacement + value.slice(at + find.length);
}

/** str.replace(old, new): 모두 바꾼다. */
export const replaceEvery = (value: string, find: string, replacement: string): string => value.split(find).join(replacement);

/** str.rfind(sub, 0, end) */
export const rfind = (value: string, find: string, end: number): number => (end - find.length < 0 ? -1 : value.lastIndexOf(find, end - find.length));

/** str.index(sub, start): 없으면 양식 오류. */
export function indexOf(value: string, find: string, start = 0): number {
  const at = value.indexOf(find, start);
  if (at < 0) missing(find);
  return at;
}

/** 파이썬 str(value): None → "None", 참·거짓 → True·False. */
export function pyStr(value: unknown): string {
  if (value === undefined || value === null) return 'None';
  if (typeof value === 'boolean') return value ? 'True' : 'False';
  if (typeof value === 'string') return value;
  return typeof value === 'object' ? JSON.stringify(value) : String(value);
}

/** 파이썬의 참·거짓 판단 (빈 글·0·빈 목록·빈 객체·None 은 거짓). */
export function truthy(value: unknown): boolean {
  if (value === undefined || value === null || value === false || value === 0 || value === '') return false;
  if (Array.isArray(value)) return value.length > 0;
  if (typeof value === 'object') return Object.keys(value).length > 0;
  return true;
}

/** 파이썬 value or fallback */
export const or = (value: unknown, fallback: unknown): unknown => (truthy(value) ? value : fallback);

export const isRecord = (value: unknown): value is Record<string, unknown> => typeof value === 'object' && value !== null && !Array.isArray(value);

/** dict.get(key, fallback) (객체가 아니면 fallback). */
export const get = (record: unknown, key: string, fallback: unknown = undefined): unknown => (isRecord(record) && key in record ? record[key] : fallback);

/** 파이썬 str.strip() */
export const strip = (value: string): string => value.replace(/^\s+|\s+$/gu, '');

/** 글자 수 (파이썬 len: 코드 포인트). */
export const codeLength = (value: string): number => Array.from(value).length;

/** 칸 너비에 글이 몇 줄로 들어갈지 어림할 때 쓰는 글자 폭 (10pt: 한글 1000, 그 밖 520). */
export function textUnits(value: string): number {
  let units = 0;
  for (const ch of value) units += (ch.codePointAt(0) ?? 0) > 0x2e7f ? 1000 : 520;
  return units;
}

/** 입력 크기 상한: 글자 수와 값 개수를 세어, Worker 의 짧은 CPU 시간 안에 끝나게 한다. */
export const FORM_LIMITS = { totalChars: 20_000, values: 3_000, depth: 12 } as const;

export function checkSize(input: unknown): void {
  let chars = 0;
  let values = 0;
  const walk = (value: unknown, depth: number): void => {
    values += 1;
    if (values > FORM_LIMITS.values) throw new FormError(`입력 값이 너무 많습니다 (${FORM_LIMITS.values}개까지)`);
    if (depth > FORM_LIMITS.depth) throw new FormError('입력이 너무 깊게 겹쳐 있습니다');
    if (typeof value === 'string') {
      chars += value.length;
      if (chars > FORM_LIMITS.totalChars) throw new FormError(`문서 전체 글이 너무 깁니다 (${FORM_LIMITS.totalChars}자까지)`);
    } else if (Array.isArray(value)) {
      for (const item of value) walk(item, depth + 1);
    } else if (isRecord(value)) {
      for (const item of Object.values(value)) walk(item, depth + 1);
    }
  };
  walk(input, 0);
}

/** 목록 길이 상한. 빈 객체 여럿으로 큰 표를 만들게 하지 않는다 (CPU 시간). */
export function checkCount(list: readonly unknown[], max: number, label: string): void {
  if (list.length > max) throw new FormError(`${label}은(는) ${max}개까지입니다 (받은 수: ${list.length})`);
}

/** 입력 안 모든 글 (수식 표시 세기 등). */
export function stringsIn(value: unknown): string[] {
  if (typeof value === 'string') return [value];
  if (Array.isArray(value)) return value.flatMap(stringsIn);
  if (isRecord(value)) return Object.values(value).flatMap(stringsIn);
  return [];
}

const encoder = new TextEncoder();

const decodeBase64 = (value: string): Uint8Array => Uint8Array.from(atob(value), (ch) => ch.charCodeAt(0));

/** 양식 항목 순서대로 묶는다. texts 에 있는 항목은 그 글로 바꾼다 (파이썬 write_zip 과 같은 순서·압축 방식). */
export async function packForm(form: FormPackage, texts: Partial<Record<string, string>>, moment: Date): Promise<Uint8Array> {
  const files: (ZipEntry | DeflatedEntry)[] = form.order.map((name) => {
    const entry = form.entries[name];
    const replaced = texts[name];
    if (replaced !== undefined || entry?.text !== undefined) {
      return { name, data: encoder.encode(replaced ?? entry?.text ?? ''), stored: entry?.stored === true };
    }
    if (entry?.deflated === undefined || entry.crc === undefined || entry.size === undefined) throw new Error(`양식 JSON 에 ${name} 이 없음`);
    return { name, deflated: decodeBase64(entry.deflated), crc: entry.crc, size: entry.size };
  });
  return buildZip(files, moment);
}

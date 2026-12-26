import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

import { describe, expect, it } from 'vitest';

import { CALL_WORDS, callWordInstructions, callWordNote } from '../src/call-words.js';
import { TOOLS } from '../src/server.js';

const FILE_TOOLS = ['make_worksheet_hwpx', 'make_rubric_hwpx', 'make_lesson_plan_hwpx', 'make_exam_hwpx'];
const LOCAL = new Set(TOOLS.map((tool) => tool.name));
const REMOTE = new Set([...LOCAL, ...FILE_TOOLS]);
/** 안내문을 뒤에서 자르는 앱이 있어(2,048자) 부르는 말은 그 앞쪽에 넉넉히 들어가야 한다. */
const MAX_CHARS = 900;

describe('부르는 말', () => {
  it('부르는 말과 도구가 겹치지 않고, 도구가 모두 실제로 있다', () => {
    expect(new Set(CALL_WORDS.map((item) => item.word)).size).toBe(CALL_WORDS.length);
    expect(new Set(CALL_WORDS.map((item) => item.tools[0])).size).toBe(CALL_WORDS.length);
    for (const item of CALL_WORDS) {
      expect(item.example.startsWith(`${item.word}:`)).toBe(true);
      for (const tool of item.tools) expect(REMOTE.has(tool), tool).toBe(true);
    }
  });

  it('한글 파일 도구가 없는 서버에서는 조회·점검 말만 안내한다', () => {
    const local = callWordInstructions(LOCAL);
    expect(local).toContain('"성취기준:"');
    expect(local).toContain('"점검:"');
    for (const name of FILE_TOOLS) expect(local).not.toContain(name);
    expect(callWordInstructions(new Set())).toBe('');
  });

  it('원격 서버에서는 일곱 가지를 모두 짧게 안내하고 스킬을 먼저 쓰라고 한다', () => {
    const remote = callWordInstructions(REMOTE);
    for (const item of CALL_WORDS) expect(remote).toContain(`"${item.word}:"`);
    expect(remote).toContain('스킬이 먼저');
    expect(remote.length).toBeLessThan(MAX_CHARS);
  });

  it('스킬과 같은 말이면 그 스킬의 설명에도 그 말이 있다', () => {
    for (const item of CALL_WORDS.filter((word) => word.skill)) {
      const skill = readFileSync(fileURLToPath(new URL(`../../../skills/${item.skill}/SKILL.md`, import.meta.url)), 'utf8');
      expect(skill.split('\n').slice(0, 6).join('\n'), item.word).toContain(`"${item.word}:"`);
      expect(callWordNote(item.tools[0] ?? '')).toContain('스킬을 먼저');
    }
  });
});

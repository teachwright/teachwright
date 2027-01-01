import assert from 'node:assert/strict';
import { mkdtempSync, readFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { describe, it } from 'node:test';

import { ROOT, buildSite } from '../build.mjs';
import { CALL_DOC_URL, RECORD_SAMPLE, SKILLS } from '../src/content.mjs';
import { GUIDES } from '../src/install-guide.mjs';
import { CALL_APPS } from '../src/skill-call.mjs';

const outDir = mkdtempSync(join(tmpdir(), 'teachwright-call-'));
buildSite(outDir);
const read = (path) => readFileSync(join(ROOT, path), 'utf8').replace(/\r\n/g, '\n');
const page = (name) => readFileSync(join(outDir, name), 'utf8');
const DOCS = ['docs/guide/call-skills.md', 'docs/guide/call-skills.en.md'];

describe('스킬 부르는 법', () => {
  it('첫 화면에 앱마다 한 줄씩 있고, 설치 안내의 앱마다 그 앱의 고르는 법과 설명서 링크가 있다', () => {
    for (const app of CALL_APPS) assert.ok(page('index.html').includes(app.how), app.name);
    for (const guide of GUIDES) {
      const apps = CALL_APPS.filter((app) => app.guides.includes(guide.id));
      assert.equal(apps.length, 1, guide.id);
      const start = page('install.html').indexOf(`<section id="${guide.id}"`);
      const section = page('install.html').slice(start, page('install.html').indexOf('</section>', start));
      assert.ok(section.includes(apps[0].how) && section.includes(apps[0].state) && section.includes(CALL_DOC_URL), guide.id);
    }
  });

  it('해 본 날짜는 시험 기록에 있다', () => {
    const records = read('docs/research/agent-compat.md');
    for (const text of [...CALL_APPS.map((app) => app.state), ...DOCS.map(read)]) {
      for (const [date] of text.matchAll(/\d{4}-\d{2}-\d{2}/g)) assert.ok(records.includes(date), date);
    }
  });

  it('설명서에 스킬 10개가 모두 있고, 한국어판과 영문판의 복사할 문장이 같다', () => {
    const [korean, english] = DOCS.map(read);
    for (const skill of SKILLS) assert.ok(korean.includes(`| \`${skill.id}\` |`), skill.id);
    const blocks = (text) => [...text.matchAll(/```\n([\s\S]*?)```/g)].map((match) => match[1]);
    const requests = (text) => [...text.matchAll(/^\| [^|]+ \| (`[a-z-]+`) \| (`[^`]+`) \|$/gm)].map((match) => match.slice(1));
    assert.equal(requests(korean).length, 13, '수업과 평가 7개, 생기부 6개');
    assert.deepEqual(requests(english), requests(korean));
    assert.deepEqual(blocks(english), blocks(korean));
  });
});

describe('생기부 예시', () => {
  it('첫 화면과 README 의 글이 같고, 적힌 글자 수와 바이트가 맞다', () => {
    for (const text of [RECORD_SAMPLE.before, RECORD_SAMPLE.after, ...RECORD_SAMPLE.changes.flat(), RECORD_SAMPLE.caption, RECORD_SAMPLE.note]) {
      assert.ok(read('README.md').includes(text), text);
      assert.ok(page('index.html').includes(text), text);
    }
    const count = (text) => `${text.length}자(${[...text].reduce((sum, letter) => sum + (letter.charCodeAt(0) > 127 ? 3 : 1), 0)}바이트)`;
    for (const text of [RECORD_SAMPLE.before, RECORD_SAMPLE.after]) assert.ok(RECORD_SAMPLE.caption.includes(count(text)), count(text));
  });
});

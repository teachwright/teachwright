import assert from 'node:assert/strict';
import { mkdtempSync, readFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { describe, it } from 'node:test';

import { ROOT, buildSite } from '../build.mjs';
import {
  GET_KINDS, GET_LEVELS, GUIDES, RELEASE_ASSETS, RELEASE_TAG, getText, releaseFile,
} from '../src/install-guide.mjs';
import { TEACHER_KIT, TEACHER_KIT_COPY_COUNT } from '../src/teacher-kit-guide.mjs';
import {
  DOC_SECTIONS, INSTALL_DOC, SUMMARY_END, htmlToMarkdown, installSummaryMarkdown, replaceSummary, supportMarkdown,
} from '../src/install-summary.mjs';
import { SUPPORT_LEGEND, SUPPORT_NOTES, SUPPORT_ROWS } from '../src/support-matrix.mjs';
import { SUMMARY_FILES, syncSummaries } from '../sync-guide.mjs';

const outDir = mkdtempSync(join(tmpdir(), 'teachwright-install-'));
buildSite(outDir);
const page = readFileSync(join(outDir, 'install.html'), 'utf8');
const home = readFileSync(join(outDir, 'index.html'), 'utf8');
const read = (path) => readFileSync(join(ROOT, path), 'utf8');
const sectionOf = (id) => {
  const start = page.indexOf(`<section id="${id}"`);
  return page.slice(start, page.indexOf('</section>', start));
};
const allItems = (guide) => [...guide.update, ...guide.remove, ...(guide.optional ? [guide.optional] : [])];

describe('설치 안내: 앱 고르기', () => {
  it('「어떤 앱을 쓰세요?」의 칸이 앱마다 하나이고, 누르면 그 앱의 설치 순서로 간다', () => {
    const choose = sectionOf('choose');
    assert.ok(choose.includes('어떤 앱을 쓰세요?'));
    assert.equal([...choose.matchAll(/class="pick /g)].length, GUIDES.length);
    for (const guide of GUIDES) {
      assert.ok(choose.includes(`href="#${guide.id}"`), guide.id);
      assert.equal(page.split(`<section id="${guide.id}"`).length - 1, 1, `${guide.id} 절은 하나`);
    }
  });

  it('다섯 회사 앱(Claude·ChatGPT·Codex·Gemini·agy)이 모두 있다', () => {
    const names = GUIDES.map((guide) => guide.name);
    for (const name of ['Claude', 'ChatGPT', 'Codex', 'Gemini', 'Antigravity']) assert.ok(names.includes(name), name);
    assert.ok(page.includes('agy'));
  });

  it('받는 것(데이터 도구·스킬·한글 파일)이 앱마다의 절에 글자로 나오고, 뜻 설명이 있다', () => {
    for (const guide of GUIDES) {
      for (const kind of GET_KINDS) assert.ok(GET_LEVELS[guide.gets[kind.key]], `${guide.id} ${kind.key}`);
      const section = sectionOf(guide.id);
      assert.ok(section.includes('받는 것'));
      for (const kind of GET_KINDS) assert.ok(section.includes(`<span class="get-level">${getText(guide.gets[kind.key])}</span>`), `${guide.id} ${kind.key}`);
    }
    for (const kind of GET_KINDS) assert.ok(sectionOf('kinds').includes(kind.line), kind.key);
  });

  it('ChatGPT 칸: 이미 연결한 사람은 「도구 새로 고침」을 눌러야 한다는 것과 하루 한도, 자체 hwpx 가 안 열린 기록을 알린다', () => {
    const chatgpt = sectionOf('chatgpt');
    assert.ok(chatgpt.includes('도구 새로 고침'));
    assert.ok(chatgpt.includes('make_worksheet_hwpx 도구가 보이지 않습니다'));
    // 2026-12-13 더한 채점 기준표·수업지도안·시험지 도구. 원안지 양식은 플러그인에서만
    assert.ok(chatgpt.includes('make_rubric_hwpx') && chatgpt.includes('make_lesson_plan_hwpx') && chatgpt.includes('make_exam_hwpx'));
    assert.ok(chatgpt.includes('원안지 양식') && chatgpt.includes('플러그인에서만'));
    assert.ok(chatgpt.includes('한도가 찼습니다'));
    assert.ok(chatgpt.includes('한글 2024에서 열리지 않았습니다'));
    assert.ok(chatgpt.includes('2026-12-13'));
  });

  it('한글 파일 칸에 데이터 도구 주소로 받는 링크는 하루 한도가 있고, 플러그인은 자기 PC에서 만든다고 짧게 적는다', () => {
    const hwpx = GET_KINDS.find((kind) => kind.key === 'hwpx');
    assert.match(hwpx.line, /하루 한도/);
    assert.match(hwpx.line, /자기 PC에서 만들어 한도가 없/);
    assert.ok(hwpx.line.length <= 140, '짧게');
    assert.ok(page.includes(hwpx.line));
  });

  it('받는 것이 시험 기록과 맞다: ChatGPT 는 데이터 도구와 한글 파일 링크(2026-12-13), 스킬(2026-12-26, Work), Gemini 는 데이터 도구로 한글 파일(2026-12-26), CLI 셋은 모두 됨', () => {
    const byId = Object.fromEntries(GUIDES.map((guide) => [guide.id, guide.gets]));
    assert.deepEqual(byId.chatgpt, { data: 'yes', skills: 'yes', hwpx: 'yes' });
    assert.ok(sectionOf('chatgpt').includes('Work') && sectionOf('chatgpt').includes('Instant'), '스킬은 Work 에서만 된 것을 밝힌다');
    assert.deepEqual(byId['claude-web'], { data: 'yes', skills: 'yes', hwpx: 'yes' });
    assert.ok(sectionOf('codex').includes('저절로 연결') && sectionOf('codex').includes('codex plugin marketplace upgrade'), '데이터 도구가 함께 연결되고 업데이트 방법이 있다');
    assert.ok(!/까지 (받은|1\.1\.0을 설치)|already at the latest|0\.1\.1을 쓰/.test(page), '예전 파일을 받은 사람을 위한 안내를 두지 않는다');
    assert.equal(byId.gemini.hwpx, 'yes');
    assert.ok(sectionOf('gemini').includes('@Teach') && sectionOf('gemini').includes('빈 파일'), '먼저 고르라고 알리고 빈 파일을 주의시킨다');
    assert.ok(sectionOf('gemini').includes('웹에서 학습지·지도안·채점 기준표·시험지'), '확인한 한글 파일을 밝힌다');
    assert.ok(sectionOf('gemini').includes('표로만 답하면'), '표로만 답할 때 할 일을 밝힌다');
    assert.equal(byId.gemini.skills, 'yes');
    assert.ok(sectionOf('gemini').includes('먼저 호출하고 일을 시킵니다') && sectionOf('gemini').includes('@rubric'), '스킬을 고르고 도구를 고르는 순서를 알린다');
    assert.doesNotMatch(sectionOf('gemini'), /스킬 없이|스킬은 고르지/, '평가 문항도 스킬을 고른다');
    for (const id of ['claude-code', 'codex', 'antigravity']) assert.deepEqual(byId[id], { data: 'yes', skills: 'yes', hwpx: 'yes' }, id);
  });
});

describe('설치 안내: 앱마다 같은 틀', () => {
  it('앱마다 필요한 것 · 설치 순서 · 설치 확인 · 자주 막히는 곳 · 업데이트 · 지우기가 있다', () => {
    for (const guide of GUIDES) {
      const section = sectionOf(guide.id);
      for (const part of ['필요한 것', '설치 순서', '설치 확인', '자주 막히는 곳', '업데이트', '지우기']) {
        assert.ok(section.includes(part), `${guide.id} ${part}`);
      }
      assert.ok(guide.needs.length > 0 && guide.steps.length >= 2 && guide.troubles.length > 0, guide.id);
      assert.ok(guide.update.length > 0 && guide.remove.length > 0, guide.id);
      assert.equal([...section.matchAll(/<span class="no"/g)].length, guide.steps.length, `${guide.id} 번호 붙은 단계`);
      assert.ok(section.includes('이렇게 물어보면') && section.includes('이런 답이 나옵니다'), `${guide.id} 확인 질문과 답`);
    }
  });

  it('붙여넣을 주소·명령·확인 질문마다 복사 단추가 있고, 단추가 가리키는 글이 같다', () => {
    const boxes = [...page.matchAll(/<code id="([^"]+)">([^<]*)<\/code><button type="button" data-copy="([^"]*)" data-target="([^"]+)"/g)];
    const expected = GUIDES.reduce((total, guide) => total + 1
      + guide.steps.filter((step) => step.copy).length
      + guide.troubles.filter((item) => item.copy).length
      + (guide.optional?.copy ? 1 : 0), 0) + TEACHER_KIT_COPY_COUNT;
    assert.equal(boxes.length, expected);
    const ids = boxes.map((box) => box[1]);
    assert.equal(new Set(ids).size, ids.length, '복사 상자 id 는 하나씩');
    for (const [, id, shown, value, target] of boxes) {
      assert.equal(id, target);
      assert.equal(shown, value, id);
    }
    assert.ok(page.includes('https://mcp.teachwright.dev/mcp'));
    assert.ok(page.includes('claude plugin install teachwright@teachwright'));
    assert.ok(page.includes('codex plugin add teachwright@teachwright'));
    assert.ok(page.includes('agy plugin install ./teachwright'));
  });

  it('내려받기는 모두 RELEASE_TAG 릴리스 파일이다', () => {
    const links = [...page.matchAll(/href="(https:\/\/github\.com\/teachwright\/teachwright\/releases\/download\/[^"]+)"/g)].map((match) => match[1]);
    assert.ok(links.length >= 12);
    for (const link of links) {
      const file = link.split('/').pop();
      assert.equal(link, releaseFile(file));
      assert.ok(link.includes(`/download/${RELEASE_TAG}/`), link);
      assert.ok(RELEASE_ASSETS.includes(file), file);
    }
    assert.doesNotMatch(page, /releases\/latest/);
  });
});

describe('설치 안내: teacher-kit에서 옮겨 오기', () => {
  const section = sectionOf('teacher-kit');

  it('앱 고르기 아래에서 옮겨 오기 절로 가고, 웹의 교체는 시험 전·Claude Code 는 시험함으로 나온다', () => {
    assert.ok(sectionOf('choose').includes('href="#teacher-kit"'));
    assert.equal((section.match(/시험 전<\/span>/g) ?? []).length, 1);
    assert.ok(section.includes(`시험함 · ${TEACHER_KIT.code.tested}`));
  });

  it('옛 것을 먼저 지우고 새 것을 설치하는 순서이고, 문서(teacher-kit.md, 영문판)와 명령이 같다', () => {
    const commands = TEACHER_KIT.code.steps.map((step) => step.copy.value);
    assert.deepEqual(commands, [
      'claude plugin uninstall teacher-kit@claude-teacher', 'claude plugin marketplace remove claude-teacher',
      'claude plugin marketplace add teachwright/teachwright', 'claude plugin install teachwright@teachwright',
    ]);
    const blocks = (path) => [...read(path).replace(/\r\n/g, '\n').matchAll(/```\n([\s\S]*?)```/g)].map((match) => match[1]);
    const korean = blocks('docs/guide/teacher-kit.md');
    assert.ok(korean.includes(`${commands.join('\n')}\n`));
    assert.deepEqual(blocks('docs/guide/teacher-kit.en.md'), korean, '영문판 명령');
  });

  it('그대로 쓰는 것과 라이선스가 바뀐 점을 알린다', () => {
    for (const text of ['[교사 프로필]', '부르는 말', 'CC BY-NC 4.0', 'MIT']) assert.ok(section.includes(text), text);
  });
});

describe('설치 안내: 근거', () => {
  const records = ['docs/guide/install.md', 'docs/research/agent-compat.md'].map(read).join('\n');

  it('시험 날짜는 모두 저장소 시험 기록에 있다', () => {
    for (const guide of GUIDES.filter((one) => !one.official)) {
      assert.match(guide.tested, /^\d{4}-\d{2}-\d{2}$/);
      assert.ok(records.includes(guide.tested), `${guide.id} ${guide.tested}`);
      for (const item of allItems(guide)) if (item.tested) assert.ok(records.includes(item.tested), `${guide.id} ${item.tested}`);
      assert.ok(sectionOf(guide.id).includes(`시험함 · ${guide.tested}`));
    }
  });

  it('Claude·ChatGPT 데스크톱 앱은 시험 기록이 있어 세 칸 모두 됨이고, 지도안 한 가지로 확인한 것을 기록에 밝힌다', () => {
    const guide = GUIDES.find((one) => one.id === 'chatgpt-desktop');
    assert.deepEqual(guide.gets, { data: 'yes', skills: 'yes', hwpx: 'yes' });
    assert.ok(sectionOf(guide.id).includes('웹에서 연결한'));
    const records = read('docs/research/agent-compat.md');
    assert.match(records, /ChatGPT 데스크톱 앱: 데이터 도구 \| 됨/);
    assert.match(records, /ChatGPT 데스크톱 앱: 스킬, 한글 파일 \| 됨 \|.*지도안 한 가지/);
    assert.match(records, /Claude 데스크톱 앱: 데이터 도구, 스킬, 한글 파일 \| 됨 \|.*지도안 한 가지/);
    assert.ok(GUIDES.every((one) => one.tested), '모든 앱에 시험 날짜가 있다');
  });

  it('시험하지 않은 것은 「시험 전」으로 밝힌다', () => {
    let untested = 0;
    for (const guide of GUIDES) {
      const section = sectionOf(guide.id);
      const count = allItems(guide).filter((item) => item.untested).length;
      untested += count;
      if (count) assert.ok((section.match(/class="tag-untested">시험 전/g) ?? []).length >= count, guide.id);
      for (const item of allItems(guide)) assert.ok(!(item.tested && item.untested), `${guide.id} 둘 다 표시`);
    }
    assert.ok(untested >= 5);
    for (const [key, guide] of GUIDES.flatMap((one) => GET_KINDS.map((kind) => [one.gets[kind.key], one]))) {
      if (key === 'untested') assert.ok(sectionOf(guide.id).includes('- 아직 확인 전'));
    }
  });

  it('공식 도움말은 회사 도움말 주소만, 시험 기록은 저장소 문서로 잇는다', () => {
    const official = /^https:\/\/(support\.claude\.com|help\.openai\.com|learn\.chatgpt\.com|support\.google\.com)\//;
    const repoDoc = /^https:\/\/github\.com\/teachwright\/teachwright\/blob\/main\/docs\//;
    for (const guide of GUIDES) {
      assert.ok(guide.sources.length > 0, guide.id);
      for (const source of guide.sources) assert.ok(official.test(source.url) || repoDoc.test(source.url), source.url);
    }
  });

  it('회사 로고·아이콘 그림을 쓰지 않는다 (Teachwright 로고만)', () => {
    const images = [...page.matchAll(/<img\b[^>]*src="([^"]+)"/g)].map((match) => match[1]);
    assert.deepEqual([...new Set(images)], ['/img/logo.svg'], '메뉴의 Teachwright 로고만');
    const main = page.slice(page.indexOf('<main'), page.indexOf('</main>'));
    assert.doesNotMatch(main, /<(img|picture|object|embed|canvas|svg)\b/i);
    assert.doesNotMatch(page, /url\(/i);
  });
});

describe('앱마다 되는 것 표: README·첫 화면·설치 페이지가 같은 자료', () => {
  const MARKS = ['O', '△', 'X', '-'];
  const expected = SUPPORT_ROWS.map((row) => [row.name, ...GET_KINDS.map((kind) => GET_LEVELS[row.gets[kind.key]].mark)]);
  const tableOf = (html) => html.slice(html.indexOf('<table class="support">'), html.indexOf('</table>', html.indexOf('<table class="support">')));

  it('한 줄에 앱 하나씩 아홉 앱이고, 모바일 앱은 없다', () => {
    assert.deepEqual(SUPPORT_ROWS.map((row) => row.name), [
      'Claude 웹', 'Claude 데스크톱 앱', 'Claude Code', 'ChatGPT 웹', 'ChatGPT 데스크톱 앱', 'Codex', 'Gemini 웹', 'Gemini 데스크톱 앱', 'Antigravity',
    ]);
    for (const text of [supportMarkdown().join('\n'), tableOf(home), tableOf(page)]) assert.doesNotMatch(text, /모바일|휴대폰/);
  });

  it('네 곳의 칸마다 기호가 같고, 칸에는 기호 하나만 있다', () => {
    for (const html of [home, page]) {
      const rows = [...tableOf(html).matchAll(/<tr><th scope="row">(.*?)<\/th>(.*?)<\/tr>/g)];
      assert.deepEqual(rows.map(([, name, body]) => [name, ...[...body.matchAll(/<td[^>]*>(.*?)<\/td>/g)].map((m) => m[1])].map((text) => text.replace(/<[^>]+>/g, ''))), expected);
    }
    for (const path of SUMMARY_FILES) {
      const lines = read(path).split('\n');
      const start = lines.indexOf('| 앱 | 데이터 도구 | 스킬 | 한글 파일 |') + 2;
      assert.ok(start > 1, path);
      assert.deepEqual(lines.slice(start, start + expected.length).map((line) => line.slice(2, -2).split(' | ')), expected, path);
    }
    for (const [name, ...marks] of expected) assert.ok(marks.every((mark) => MARKS.includes(mark)), name);
  });

  it('README 설치 절과 설치 페이지의 맨 위에 있고, 기호 뜻과 짧은 설명이 함께 나온다', () => {
    const readme = read('README.md');
    assert.ok(readme.indexOf('## 설치') < readme.indexOf('내 앱에서 무엇이 되나요?') && readme.indexOf('내 앱에서 무엇이 되나요?') < readme.indexOf('어떤 앱을 쓰세요?'));
    assert.ok(page.indexOf('id="support"') < page.indexOf('id="choose"') && home.includes('id="support"'));
    assert.ok(readme.includes(SUPPORT_LEGEND));
    for (const html of [home, page]) for (const text of [SUPPORT_LEGEND, ...SUPPORT_NOTES]) assert.ok(html.includes(text), text);
  });

  it('설치 순서가 있는 앱은 그 앱의 표시와 같고, 없는 앱은 시험한 것처럼 쓰지 않는다', () => {
    for (const row of SUPPORT_ROWS) {
      const guide = GUIDES.find((one) => one.id === row.guide);
      if (guide) {
        assert.ok(guide.tested, row.name);
        const levels = Object.entries(guide.gets).map(([kind, level]) => [kind, row.untested?.includes(kind) ? 'untested' : level]);
        assert.deepEqual(row.gets, Object.fromEntries(levels), row.name);
        continue;
      }
      assert.equal(row.guide, undefined, row.name);
      const levels = Object.values(row.gets);
      assert.ok(levels.every((level) => ['untested', 'no'].includes(level)), row.name);
      if (levels.includes('no')) assert.match(row.source, /^https:\/\/support\.google\.com\//, row.name);
    }
  });

  it('Gemini 는 웹과 데스크톱 앱 모두 됨이고, 글과 표로 나오는 두 가지와 앱에서 확인한 것을 밝힌다', () => {
    for (const name of ['Gemini 웹', 'Gemini 데스크톱 앱']) assert.deepEqual(SUPPORT_ROWS.find((one) => one.name === name).gets, { data: 'yes', skills: 'yes', hwpx: 'yes' }, name);
    assert.equal(SUPPORT_NOTES[0], 'Gemini에서 교과진도평가계획과 단원 설계는 한글 파일 대신 글과 표로 나옵니다.');
    assert.ok(SUPPORT_NOTES.some((note) => note.includes('Gemini 데스크톱 앱') && note.includes('지도안과 채점 기준표로 확인')));
    assert.match(read('docs/research/agent-compat.md'), /Gemini 데스크톱 앱\(Windows\): 데이터 도구, 스킬, 한글 파일 \| 됨 \|.*지도안과 채점 기준표/);
  });

  it('기호 뜻에는 표에 나온 기호만 적는다', () => {
    const used = new Set(expected.flatMap(([, ...marks]) => marks));
    assert.deepEqual(SUPPORT_LEGEND.split(' · ').map((part) => part.split(' ')[0]), MARKS.filter((mark) => used.has(mark)));
  });

  it('회사 로고나 그림을 쓰지 않는다', () => {
    for (const html of [home, page]) assert.doesNotMatch(tableOf(html), /<(img|svg|picture)/);
  });
});

describe('설치 안내: README·문서와 같은 자료', () => {
  it('README.md 와 docs/guide/install.md 의 요약이 자료에서 만든 것과 같다', () => {
    assert.deepEqual(syncSummaries({ write: false }), []);
    for (const path of SUMMARY_FILES) assert.ok(read(path).includes(installSummaryMarkdown(path)), path);
  });

  it('요약은 앱마다 install.md 의 그 앱 절로 잇고(영문 README 는 영문 사이트로), 받는 것·업데이트·지우기를 담는다', () => {
    const summary = installSummaryMarkdown();
    assert.ok(summary.includes('| 쓰는 앱 | 설치 방법 |\n'), '되는지 여부는 위 표에만');
    for (const guide of GUIDES) {
      const anchor = DOC_SECTIONS[guide.id];
      assert.ok(summary.includes(`](${INSTALL_DOC}#${anchor})`), guide.id);
      assert.ok(installSummaryMarkdown(INSTALL_DOC).includes(`](#${anchor})`), guide.id);
      assert.ok(read('README.en.md').includes(`](https://teachwright.dev/en/install#${guide.id})`), guide.id);
      for (const item of [...guide.update, ...guide.remove]) assert.ok(summary.includes(htmlToMarkdown(item.html)), guide.id);
    }
    assert.ok(summary.includes('어떤 앱을 쓰세요?'));
    assert.doesNotMatch(summary, /<(?!br>|details>|\/details>|summary>|\/summary>|b>|\/b>|sup>|\/sup>|!--)/);
  });

  it('install.md 의 앱 절마다 필요한 것·설치 순서·설치 확인·자주 막히는 곳이 있다', () => {
    const lines = read(INSTALL_DOC).replace(/\r\n/g, '\n').split('\n');
    const slug = (title) => title.toLowerCase().replace(/[^\p{L}\p{N}_ -]/gu, '').replaceAll(' ', '-');
    const level = (line) => /^(#{2,3}) /.exec(line)?.[1].length ?? 9;
    for (const [id, anchor] of Object.entries(DOC_SECTIONS)) {
      const start = lines.findIndex((line) => level(line) < 9 && slug(line.replace(/^#+ /, '')) === anchor);
      assert.ok(start >= 0, `${id}: 제목 ${anchor}`);
      const after = lines.slice(start + 1);
      const end = after.findIndex((line) => level(line) <= level(lines[start]));
      const section = after.slice(0, end).join('\n');
      for (const part of ['필요한 것', '설치 순서', '자주 막히는 곳']) assert.ok(section.includes(part), `${id}: ${part}`);
      assert.match(section, /설치 확인|잘 설치됐는지 확인/, id);
    }
  });

  it('표시가 한 쌍이 아니면 고치지 않고 오류를 낸다', () => {
    assert.throws(() => replaceSummary('표시 없음'));
    assert.throws(() => replaceSummary(`${SUMMARY_END}\n<!-- install-guide:start -->`));
    const once = replaceSummary('앞\n<!-- install-guide:start -->\n옛 글\n<!-- install-guide:end -->\n뒤');
    assert.ok(once.startsWith('앞\n') && once.endsWith('\n뒤') && !once.includes('옛 글'));
    assert.equal(replaceSummary(once), once);
  });

  it('첫 화면의 설치 단추와 메뉴가 설치 안내 페이지로 간다', () => {
    assert.ok(home.includes('href="/install"'));
    assert.ok(home.includes('내 AI 앱에 설치하기') || home.includes('내 앱에 설치하기'));
    assert.ok(page.includes('<a href="/install" aria-current="page">설치</a>'));
    assert.ok(page.includes('<link rel="canonical" href="https://teachwright.dev/install">'));
  });

  it('라이트·다크와 휴대폰 폭을 다룬다', () => {
    assert.ok(page.includes('prefers-color-scheme:dark'));
    assert.ok(page.includes('@media (max-width:640px)'));
    assert.ok(page.includes('name="viewport"'));
  });
});

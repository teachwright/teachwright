import { spawnSync } from 'node:child_process';
import { mkdtempSync, rmSync } from 'node:fs';
import { createRequire } from 'node:module';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

import { describe, expect, it } from 'vitest';

import { bundledCurriculum } from '../src/data.js';

/**
 * 시작 시간 예산 시험.
 *
 * 원격 Worker 는 시작할 때(전역 범위 실행) 교육과정 JSON 을 읽고 검색 색인을 만든다. Cloudflare 는 시작 시간을 1초로 막고,
 * 데이터가 늘 때마다 시작 시간이 늘었다 (2026-12-11 측정: 9c7b19a 652 ms, 글 모듈로 바꾼 뒤 320 ms).
 * 이 시험은 그 값이 다시 크게 늘면 알리려는 안전망이다. 절대값을 빠듯하게 맞추지 않는다.
 *
 * 흔들림을 줄이는 방법 (packages/curriculum/tests/document-check-perf.test.ts 의 50 ms 시험이 부하 때 떨어진 일을 되풀이하지 않으려고):
 * - 첫 한 번은 버린다 (JIT·디스크 캐시 데우기).
 * - 여러 번 재서 중앙값만 본다. 한 번 튄 값은 무시한다.
 * - 예산은 이 PC 측정값의 3배 이상으로 넉넉하게 잡고, Cloudflare 한도(1초)보다 높게는 잡지 않는다.
 */
const WARMUP_RUNS = 1;
const MEASURED_RUNS = 5;

/** 엔진 만들기(JSON 객체 → 색인) 중앙값 예산. 이 PC 약 50~80 ms (예산은 6배 이상). */
const ENGINE_BUILD_BUDGET_MS = 500;
/** workerd 가 번들을 올려 전역 범위를 실행한 시간(wrangler check startup 의 Profile window) 중앙값 예산. 이 PC 약 230~260 ms (예산은 3배). */
const WORKER_STARTUP_BUDGET_MS = 800;
/** wrangler check startup 한 번의 제한 시간. */
const WRANGLER_TIMEOUT_MS = 90_000;

const PACKAGE_DIR = fileURLToPath(new URL('..', import.meta.url));
const require = createRequire(import.meta.url);
const WRANGLER = join(dirname(require.resolve('wrangler/package.json')), 'bin', 'wrangler.js');

const median = (values: number[]): number => [...values].sort((a, b) => a - b)[Math.floor(values.length / 2)]!;

/** wrangler check startup 을 한 번 돌려 Profile window(ms)를 읽는다. */
function workerStartupMs(outfile: string): number {
  const run = spawnSync(process.execPath, [WRANGLER, 'check', 'startup', '--outfile', outfile], {
    cwd: PACKAGE_DIR,
    encoding: 'utf8',
    timeout: WRANGLER_TIMEOUT_MS,
    stdio: ['ignore', 'pipe', 'pipe'],
    env: { ...process.env, WRANGLER_SEND_METRICS: 'false' },
  });
  const match = /Profile window:\s*([\d.]+)\s*ms/.exec(`${run.stdout}\n${run.stderr}`);
  if (!match) throw new Error(`wrangler check startup 의 시작 시간을 읽지 못했습니다 (종료 코드 ${run.status}).\n${run.stdout}\n${run.stderr}`);
  return Number(match[1]);
}

describe('시작 시간 예산', () => {
  it(`엔진 만들기 중앙값이 ${ENGINE_BUILD_BUDGET_MS} ms 안이다`, () => {
    for (let run = 0; run < WARMUP_RUNS; run += 1) bundledCurriculum();
    const times: number[] = [];
    for (let run = 0; run < MEASURED_RUNS; run += 1) {
      const started = performance.now();
      bundledCurriculum();
      times.push(performance.now() - started);
    }
    expect(median(times), `측정값(ms): ${times.map((time) => time.toFixed(0)).join(', ')}`).toBeLessThan(ENGINE_BUILD_BUDGET_MS);
  });

  it(`Worker 시작 시간(wrangler check startup) 중앙값이 ${WORKER_STARTUP_BUDGET_MS} ms 안이다`, () => {
    const dir = mkdtempSync(join(tmpdir(), 'tw-startup-'));
    try {
      const outfile = join(dir, 'worker-startup.cpuprofile');
      for (let run = 0; run < WARMUP_RUNS; run += 1) workerStartupMs(outfile);
      const times: number[] = [];
      for (let run = 0; run < 3; run += 1) times.push(workerStartupMs(outfile));
      expect(median(times), `측정값(ms): ${times.join(', ')}`).toBeLessThan(WORKER_STARTUP_BUDGET_MS);
    } finally {
      rmSync(dir, { recursive: true, force: true });
    }
  }, 5 * WRANGLER_TIMEOUT_MS);
});

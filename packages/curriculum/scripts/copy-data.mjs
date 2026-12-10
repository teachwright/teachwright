#!/usr/bin/env node
// 저장소 루트의 data/<나라>/<판>/*.json 을 이 패키지의 data/ 로 복사한다.
// npm 에 올릴 때 데이터가 패키지 안에 함께 실리게 하기 위해서다. 원본은 루트의 data/ 이다.

import { cpSync, existsSync, mkdirSync, readdirSync, rmSync, statSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const source = resolve(here, '..', '..', '..', 'data');
const target = resolve(here, '..', 'data');

if (!existsSync(source)) {
  // npm 에서 받은 패키지 안에서는 루트 data/ 가 없다. 이미 실린 사본을 그대로 쓴다.
  if (existsSync(target)) process.exit(0);
  process.stderr.write(`데이터 폴더가 없습니다: ${source}\n`);
  process.exit(1);
}

rmSync(target, { recursive: true, force: true });
let copied = 0;
for (const country of readdirSync(source)) {
  const countryDir = join(source, country);
  if (!statSync(countryDir).isDirectory()) continue;
  for (const version of readdirSync(countryDir)) {
    const versionDir = join(countryDir, version);
    if (!statSync(versionDir).isDirectory() || !existsSync(join(versionDir, 'framework.json'))) continue;
    mkdirSync(join(target, country, version), { recursive: true });
    for (const file of readdirSync(versionDir).filter((name) => name.endsWith('.json'))) {
      cpSync(join(versionDir, file), join(target, country, version, file));
      copied += 1;
    }
  }
}
if (copied === 0) {
  process.stderr.write(`복사할 데이터가 없습니다: ${source}\n`);
  process.exit(1);
}
process.stdout.write(`데이터 ${copied}개 파일을 복사했습니다: ${target}\n`);

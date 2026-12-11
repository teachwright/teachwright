#!/usr/bin/env node
// 저장소 루트의 data/<나라>/<판>/*.json 을 이 패키지의 data/ 로 복사한다.
// npm 에 올릴 때 데이터가 패키지 안에 함께 실리게 하기 위해서다. 원본은 루트의 data/ 이다.
// 판 폴더 바로 아래의 *.json 은 모두 복사한다 (선택 묶음인 교수⋅학습 및 평가 teaching-assessment.json 포함. 고시 원문이라 원격 Worker 도 묶는다).
// 선택 묶음 폴더(성취수준: achievement-levels/, 선수학습 그래프: graph/)는 이용 조건(README.md)과 함께 폴더째 복사한다.
// 로컬 stdio 서버가 기본으로 성취수준을 쓰게 하기 위해서다. 원격 Worker(packages/mcp-remote)는 이 폴더를 묶지 않는다.

import { cpSync, existsSync, mkdirSync, readdirSync, rmSync, statSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const source = resolve(here, '..', '..', '..', 'data');
const target = resolve(here, '..', 'data');
/** 판 폴더 안의 선택 묶음 폴더와 함께 복사할 파일 (데이터, 형식, 이용 조건). */
const OPTIONAL_BUNDLES = { 'achievement-levels': ['levels.json', 'schema.json', 'README.md'], graph: ['prerequisites.json'] };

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
    for (const [bundle, files] of Object.entries(OPTIONAL_BUNDLES)) {
      if (!existsSync(join(versionDir, bundle, files[0]))) continue;
      mkdirSync(join(target, country, version, bundle), { recursive: true });
      for (const file of files.filter((name) => existsSync(join(versionDir, bundle, name)))) {
        cpSync(join(versionDir, bundle, file), join(target, country, version, bundle, file));
        copied += 1;
      }
    }
  }
}
if (copied === 0) {
  process.stderr.write(`복사할 데이터가 없습니다: ${source}\n`);
  process.exit(1);
}
process.stdout.write(`데이터 ${copied}개 파일을 복사했습니다: ${target}\n`);

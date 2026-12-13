/**
 * 공식 사이트에 싣는 숫자를 저장소 데이터에서 센다. 손으로 적은 숫자는 없다.
 * - 교육과정: data/kr/2022 (성취기준·과목·핵심 아이디어·성취수준·교수⋅학습 및 평가·선수학습 그래프)
 * - 양식: packages/slides 의 디자인 목록, docs/gallery/img 의 학습지 틀·컬러 디자인 그림
 */
import { readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';

const LEVELS = ['elementary', 'middle', 'high'];

const readJson = (path) => JSON.parse(readFileSync(path, 'utf8'));
const itemsOf = (file) => (Array.isArray(file?.items) ? file.items : []);
const listOf = (value) => (Array.isArray(value) ? value : []);
const countFiles = (dir, ext) => readdirSync(dir).filter((name) => name.endsWith(ext)).length;

/** 교육과정 데이터의 숫자. dataDir 는 data/kr/2022. */
export function curriculumStats(dataDir) {
  const standards = itemsOf(readJson(join(dataDir, 'standards.json')));
  const subjects = itemsOf(readJson(join(dataDir, 'subjects.json')));
  const levelsFile = readJson(join(dataDir, 'achievement-levels', 'levels.json'));
  const leveled = new Set(itemsOf(levelsFile).filter((item) => item.type === 'standardLevels').map((item) => item.standardCode));
  const subjectIds = new Set(subjects.map((subject) => subject.id));
  const taSubjects = new Set();
  for (const entry of itemsOf(readJson(join(dataDir, 'teaching-assessment.json')))) {
    for (const id of listOf(entry.subjectIds)) if (subjectIds.has(id)) taSubjects.add(id);
  }
  const graph = readJson(join(dataDir, 'graph', 'prerequisites.json'));
  const levels = Object.fromEntries(LEVELS.map((key) => {
    const inLevel = standards.filter((standard) => standard.schoolLevel === key);
    return [key, {
      subjects: subjects.filter((subject) => subject.schoolLevel === key).length,
      standards: inLevel.length,
      withLevels: inLevel.filter((standard) => leveled.has(standard.code)).length,
    }];
  }));
  return {
    levels,
    standards: standards.length,
    subjects: subjects.length,
    coreIdeas: itemsOf(readJson(join(dataDir, 'core-ideas.json'))).length,
    withLevels: standards.filter((standard) => leveled.has(standard.code)).length,
    levelStatements: typeof levelsFile.counts?.statements === 'number' ? levelsFile.counts.statements : 0,
    teachingAssessmentSubjects: taSubjects.size,
    graphLinks: listOf(graph.edges).length + listOf(graph.crossSubjectEdges).length,
    graphSubjectGroups: listOf(graph.subjectGroups).length,
  };
}

/** 양식 숫자: 슬라이드 디자인 수(엔진 목록), 학습지 틀·컬러 디자인·4세대 디자인 수(갤러리 그림). */
export function templateStats(slideDesigns, galleryImgDir) {
  return {
    slideDesigns: slideDesigns.length,
    worksheetFrames: countFiles(join(galleryImgDir, 'frames'), '.webp'),
    colorDesigns: countFiles(join(galleryImgDir, 'designs'), '.webp'),
    gen4Designs: countFiles(join(galleryImgDir, 'd4'), '.webp'),
  };
}

/** 비율(%)을 소수 첫째 자리로 반올림한다. 다 차지 않았으면 99.9% 를 넘기지 않는다 (README·MCP 소개 페이지와 같은 규칙). */
export function percent(part, whole) {
  if (whole <= 0) return '0%';
  if (part >= whole) return '100%';
  return `${Math.min(99.9, Math.round((part / whole) * 1000) / 10).toFixed(1)}%`;
}

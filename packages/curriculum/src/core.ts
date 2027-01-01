/**
 * 파일 시스템 없이 쓰는 진입점 (`@teachwright/curriculum/core`).
 * node:fs·node:path 를 불러오지 않으므로 Cloudflare Workers, 브라우저 등에서 nodejs_compat 없이 쓸 수 있다.
 * 데이터는 부르는 쪽이 JSON 값으로 넘긴다 (curriculumFromData). 디스크에서 읽으려면 기본 진입점의 loadCurriculum 을 쓴다.
 */
import { Curriculum } from './curriculum.js';
import { packFromData, type DescribeLocation, type PackData } from './pack-data.js';

export { Curriculum, editionOf, DEFAULT_SEARCH_LIMIT, MAX_SEARCH_LIMIT, MAX_SEARCH_TERMS } from './curriculum.js';
export { ACHIEVEMENT_LEVELS_FILE } from './achievement-levels.js';
export { TEACHING_ASSESSMENT_FILE } from './teaching-assessment.js';
export { ALIGNMENT_KINDS, MAX_ALIGNMENT_CODES, MAX_ALIGNMENT_TEXT_CHARS, checkAlignment } from './alignment.js';
export type { AlignmentInput, AlignmentKind, AlignmentResult, AlignmentSignal, KeywordOverlap, StandardAlignment } from './alignment.js';
export { MAX_DOCUMENT_TEXT_CHARS, checkDocument, diffWords, looksLikeOtherEditionCode } from './document-check.js';
export type {
  DocumentCheckInput, DocumentCheckResult, DocumentFinding, DocumentFindingKind, WordDiff,
} from './document-check.js';
export { MAX_EVIDENCE_CHARS, findLevelEvidence } from './level-evidence.js';
export type { LevelEvidence, LevelEvidenceInput, LevelEvidenceResult } from './level-evidence.js';
export { extractKeywords } from './alignment-keywords.js';
export { findVerbs, statementVerbs, verbTableView } from './alignment-verbs.js';
export type { FoundVerb, StatementVerbs, VerbLevel } from './alignment-verbs.js';
export { FORMER_GRADE_GROUPS, GRADE_GROUPS, currentGradeGroup } from './former-names.js';
export type { AchievementLevelItem, DeferredAchievementLevels, DeferredBundles, DeferredTeachingAssessment } from './deferred.js';
export { CurriculumDataError, CurriculumInputError } from './errors.js';
export { SUPPORTED_SCHEMA_VERSION, packFromData } from './pack-data.js';
export type { CurriculumPack, DescribeLocation, PackData } from './pack-data.js';
export type { CurriculumEdition, ExpandableSearchOptions } from './curriculum.js';
export { normalizeCode, normalizeText, romanHyphenFreeCode, splitTerms, squash } from './text.js';
export type * from './types.js';

/** 메모리에 있는 JSON 값으로 엔진을 만든다. 형식이 맞지 않으면 CurriculumDataError 를 낸다. */
export function curriculumFromData(input: PackData, describe?: DescribeLocation): Curriculum {
  return new Curriculum(packFromData(input, describe));
}

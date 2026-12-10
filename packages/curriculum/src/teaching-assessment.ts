/**
 * 교수⋅학습 및 평가 선택 묶음 (data/<나라>/<판>/teaching-assessment.json).
 * 과목별 '성취기준 적용 시 고려 사항'과 '교수⋅학습 및 평가' 고시 원문이다. 없어도 엔진은 그대로 돈다.
 */
import { CurriculumDataError } from './errors.js';
import type { TeachingAssessment } from './types.js';

/** 판 폴더 안에서 교수⋅학습 및 평가 묶음의 자리. */
export const TEACHING_ASSESSMENT_FILE = 'teaching-assessment.json';

interface TeachingFile { schemaVersion?: unknown; frameworkId?: unknown; kind?: unknown; count?: unknown; items?: unknown }

const isGroup = (value: unknown): boolean => (
  typeof value === 'object' && value !== null && Array.isArray((value as { sections?: unknown }).sections)
);

/**
 * 교수⋅학습 및 평가 JSON 값을 검사해 읽는다. 형식 판·종류·개수가 맞지 않거나,
 * 항목이 없는 과목을 가리키면 CurriculumDataError 를 낸다.
 */
export function readTeachingAssessment(
  data: unknown, frameworkId: string, subjectIds: ReadonlySet<string>, where: string,
): TeachingAssessment[] {
  const file = data as TeachingFile | null | undefined;
  if (file === null || typeof file !== 'object' || !Array.isArray(file.items)) {
    throw new CurriculumDataError(`교수⋅학습 및 평가 파일에 items 배열이 없습니다: ${where}`);
  }
  if (file.schemaVersion !== 1 || file.kind !== 'teachingAssessment' || file.frameworkId !== frameworkId) {
    throw new CurriculumDataError(`교수⋅학습 및 평가 파일의 판이나 종류가 맞지 않습니다: ${where}`);
  }
  if (file.count !== file.items.length) {
    throw new CurriculumDataError(`교수⋅학습 및 평가 파일에 적힌 개수(${String(file.count)})와 실제 개수(${file.items.length})가 다릅니다: ${where}`);
  }
  for (const item of file.items as Array<Partial<TeachingAssessment> | null>) {
    if (item?.type !== 'teachingAssessment' || !Array.isArray(item.subjectIds) || !Array.isArray(item.considerations)
      || !isGroup(item.teachingLearning) || !isGroup(item.assessment)) {
      throw new CurriculumDataError(`교수⋅학습 및 평가 항목의 형식이 맞지 않습니다 (${String(item?.id)}): ${where}`);
    }
    const missing = item.subjectIds.find((id) => !subjectIds.has(id));
    if (missing !== undefined) {
      throw new CurriculumDataError(`교수⋅학습 및 평가 '${String(item.id)}'이(가) 가리키는 과목(${missing})이 없습니다: ${where}`);
    }
  }
  return file.items as TeachingAssessment[];
}

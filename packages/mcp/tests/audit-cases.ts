/**
 * 도구 12개를 두들겨 보는 입력 목록 (2026-12-11 도구 전수 점검). 도구마다 정상 입력(학교급·교과별), 빈 값·빠진 인자, 잘못된 코드
 * (형식 오류·없는 코드·공백·전각·괄호 변형), 옛 개정(2015) 코드, 큰 결과(과목 전체)를 넣는다.
 * tool-audit.test.ts (로컬)와 mcp-remote 의 parity.test.ts (로컬과 원격 비교)가 함께 쓴다.
 */
export interface AuditCase { tool: string; cat: string; input: unknown }
const CODE_VARIANTS = (code: string): string[] => [code, code.replace(/[\[\]]/g, ''), ` ${code} `, code.replace('[', '［').replace(']', '］'), code.replace(/-/g, '－'), code.replace('[', '(').replace(']', ')'), code.replace(/[\[\]]/g,'').toLowerCase(), code.replace('-', '‐')];
const BAD_CODES: string[] = ['', '   ', 'abc', '[9과99-99]', '[99과01-01]', '9과01', '[10수01-01]', '[12영Ⅰ01-01]', '[12영I01-01]', '10수학01-01', '[9과01-01', '9과01-01]', '[9과01-01][9과01-02]', '[9과01-01]|없는과목', '|과학', '[9과01-01]|', '한국사', '[2국01-01]|국어|x', '\u0000', '😀', 'x'.repeat(201), '[9과01-01]'.repeat(30)];
export const SAMPLES: Record<string, string | null> = { elem: '[4수01-04]', elemKo: '[2국01-01]', mid: '[9과01-01]', midMath: '[9수01-02]', high: '[10한사1-01-03]', highMath: '[10공수1-01-01]', dual: null };
export function buildCases(): AuditCase[] {
  const cases: AuditCase[] = [];
  const add = (tool: string, cat: string, input: unknown): void => { cases.push({ tool, cat, input }); };
  // search_curriculum
  for (const q of ['광합성', '분수 덧셈', '기후 변화', '[9과01-01]', '9과01-01']) add('search_curriculum', 'normal', { query: q });
  for (const lv of ['초등학교', '중학교', '고등학교', 'elementary', 'middle', 'high', '초', '중', '고']) add('search_curriculum', 'level', { query: '수', school_level: lv });
  for (const g of ['초등학교 1~2학년', '초등학교 3~4학년', '초등학교 5~6학년', '중학교 1~3학년', '고등학교 공통 과목', '고등학교 선택 과목']) add('search_curriculum', 'grade', { query: '수', grade_group: g });
  for (const sg of ['국어', '수학', '과학', '사회', '영어', '음악', '미술', '체육', '도덕', '실과', '통합교과', '제2외국어', '한문', '정보', '기술·가정', '교양']) add('search_curriculum', 'group', { query: '이해', subject_group: sg });
  for (const q of ['', '   ', '·', '的', 'a b c d e f g h i j k l m n o p', 'x'.repeat(201), '😀']) add('search_curriculum', 'badquery', { query: q });
  add('search_curriculum', 'missing', {}); add('search_curriculum', 'missing', undefined); add('search_curriculum', 'missing', null); add('search_curriculum', 'badtype', 'text'); add('search_curriculum', 'badtype', []);
  add('search_curriculum', 'badtype', { query: 1 }); add('search_curriculum', 'badtype', { query: ['a'] });
  add('search_curriculum', 'badargs', { query: '수', limit: 0 }); add('search_curriculum', 'badargs', { query: '수', limit: 1000 }); add('search_curriculum', 'badargs', { query: '수', limit: '5' }); add('search_curriculum', 'badargs', { query: '수', offset: -1 }); add('search_curriculum', 'badargs', { query: '수', offset: 99999 });
  add('search_curriculum', 'badargs', { query: '수', school_level: '대학교' }); add('search_curriculum', 'badargs', { query: '수', grade_group: '초7' }); add('search_curriculum', 'badargs', { query: '수', category: '필수' }); add('search_curriculum', 'badargs', { query: '수', foo: 1 });
  add('search_curriculum', 'badargs', { query: '수', subject: '없는과목' }); add('search_curriculum', 'badargs', { query: '수', school_level: '초등학교', grade_group: '고등학교 공통 과목' });
  add('search_curriculum', 'large', { query: '이해', limit: 50, include_explanation: true }); add('search_curriculum', 'large', { query: '수', limit: 50, include_explanation: true });
  add('search_curriculum', 'legacy', { query: '10수학01-01' }); add('search_curriculum', 'legacy', { query: '12영Ⅰ01-01' });
  // get_standard
  for (const [k, code] of Object.entries(SAMPLES)) { if (!code) continue; for (const v of CODE_VARIANTS(code)) add('get_standard', 'variant-' + k, { code: v }); }
  for (const b of BAD_CODES) add('get_standard', 'badcode', { code: b });
  add('get_standard', 'missing', {}); add('get_standard', 'badtype', { code: 5 }); add('get_standard', 'badtype', { code: ['[9과01-01]'] });
  add('get_standard', 'legacy', { code: '[10수학01-01]' }); add('get_standard', 'legacy', { code: '[12영Ⅰ01-01]' }); add('get_standard', 'legacy', { code: '[9국01-01]' });
  add('get_standard', 'opts', { code: '[9과01-01]', include_core_ideas: false, include_achievement_levels: false });
  // list_subjects
  add('list_subjects', 'none', {}); add('list_subjects', 'none', undefined);
  for (const lv of ['초등학교', '중학교', '고등학교', 'elementary', 'middle', 'high', '초', '대학교']) add('list_subjects', 'level', { school_level: lv });
  for (const sg of ['국어', '수학', '과학', '사회', '영어', '음악', '미술', '체육', '도덕', '실과', '통합교과', '제2외국어', '한문', '정보', '기술·가정', '교양', '과학계열전문', '없는교과']) add('list_subjects', 'group', { subject_group: sg });
  for (const cat of ['공통', '선택', '일반선택', '진로선택', '융합선택', '전문', '']) add('list_subjects', 'category', { category: cat });
  for (const g of ['초등학교 1~2학년', '초등학교 3~4학년', '초등학교 5~6학년', '중학교 1~3학년', '고등학교 공통 과목', '고등학교 선택 과목', '초9']) add('list_subjects', 'grade', { grade_group: g });
  add('list_subjects', 'combo', { school_level: '고등학교', category: '공통' }); add('list_subjects', 'combo', { school_level: '초등학교', category: '진로선택' });
  // get_subject / get_core_ideas / get_unit_context / get_course_plan_context
  const NAMES: Array<[string | undefined, string]> = [['초등학교', '수학'], ['초등학교', '국어'], ['초등학교', '과학'], ['초등학교', '통합교과'], [undefined, '과학'], ['중학교', '과학'], ['중학교', '수학'], ['중학교', '영어'], ['고등학교', '공통수학1'], ['고등학교', '한국사1'], ['고등학교', '통합사회'], ['고등학교', '통합사회1'], ['고등학교', '물리학'], [undefined, '수학'], [undefined, '영어'], [undefined, '국어'], [undefined, '독일어'], [undefined, '한문'], [undefined, '체육'], [undefined, '음악'], [undefined, '미술'], [undefined, '정보'], [undefined, '도덕'], [undefined, '기술'], [undefined, '심화 영어'], [undefined, '없는과목'], [undefined, ' 수학 '], [undefined, '공통 수학1'], [undefined, '공통수학１'], [undefined, '과'], [undefined, '']];
  for (const tool of ['get_subject', 'get_core_ideas', 'get_unit_context', 'get_course_plan_context']) {
    for (const [lv, name] of NAMES) add(tool, 'byname', { subject: name, ...(lv ? { school_level: lv } : {}) });
    add(tool, 'missing', {}); add(tool, 'missing', { school_level: '중학교' });
    add(tool, 'badid', { subject_id: 'nope' }); add(tool, 'badid', { subject_id: 'middle:과학:과학', school_level: '고등학교' }); add(tool, 'badid', { subject_id: '' });
    add(tool, 'id', { subject_id: 'middle:과학:과학', subject: '수학' });
    add(tool, 'badtype', { subject: 3 }); add(tool, 'badtype', 'x');
    add(tool, 'badargs', { subject: '과학', school_level: '대학' }); add(tool, 'badargs', { subject: '과학', foo: 1 });
  }
  add('get_subject', 'area', { subject: '과학', school_level: '중학교', area: '생물' }); add('get_subject', 'area', { subject: '과학', school_level: '중학교', area: '없는영역' }); add('get_subject', 'area', { subject: '과학', school_level: '중학교', area: '·' }); add('get_subject', 'area', { subject: '과학', school_level: '중학교', area: ' ' });
  add('get_subject', 'large', { subject: '수학', school_level: '초등학교', include_explanation: true }); add('get_subject', 'large', { subject: '과학', school_level: '초등학교', include_explanation: true });
  add('get_core_ideas', 'domain', { subject: '수학', school_level: '초등학교', domain: '수와 연산' }); add('get_core_ideas', 'domain', { subject: '수학', school_level: '초등학교', domain: '없는영역' }); add('get_core_ideas', 'domain', { subject: '수학', school_level: '초등학교', domain: ' ' });
  add('get_unit_context', 'area', { subject: '과학', school_level: '중학교', area: '생물' }); add('get_unit_context', 'area', { subject: '수학', school_level: '초등학교', area: '수와 연산' }); add('get_unit_context', 'area', { subject: '수학', school_level: '초등학교', area: '도형과 측정', include_explanation: true });
  add('get_unit_context', 'codes', { codes: ['[9과01-01]', '[9과01-02]'] }); add('get_unit_context', 'codes', { codes: ['9과01-01', '[9과01-01]'] }); add('get_unit_context', 'codes', { codes: ['[9과01-01]', '[9수01-02]'] }); add('get_unit_context', 'codes', { codes: ['[10수학01-01]'] }); add('get_unit_context', 'codes', { codes: [] }); add('get_unit_context', 'codes', { codes: ['[9과01-01]', ''] });
  add('get_unit_context', 'codes', { codes: Array.from({ length: 11 }, (_: unknown, i: number) => `[9과01-0${i}]`) }); add('get_unit_context', 'codes', { subject: '과학', school_level: '중학교', codes: ['[9수01-02]'] }); add('get_unit_context', 'codes', { codes: '[9과01-01]' });
  add('get_course_plan_context', 'sections', { subject: '수학', school_level: '초등학교', sections: ['standards'] }); add('get_course_plan_context', 'sections', { subject: '수학', school_level: '초등학교', sections: ['teaching', 'assessment'] }); add('get_course_plan_context', 'sections', { subject: '수학', school_level: '초등학교', sections: ['x'] }); add('get_course_plan_context', 'sections', { subject: '수학', school_level: '초등학교', sections: [] });
  add('get_course_plan_context', 'large', { subject: '과학', school_level: '초등학교', include_explanation: true }); add('get_course_plan_context', 'large', { subject: '수학', school_level: '초등학교', include_explanation: true });
  add('get_course_plan_context', 'sections', { subject: '수학', school_level: '초등학교', sections: ['standards', 'standards'] });
  // get_achievement_levels
  for (const [k, code] of Object.entries(SAMPLES)) { if (!code) continue; for (const v of CODE_VARIANTS(code)) add('get_achievement_levels', 'variant-' + k, { code: v }); }
  for (const b of BAD_CODES) add('get_achievement_levels', 'badcode', { code: b });
  add('get_achievement_levels', 'legacy', { code: '[12영Ⅰ01-01]' }); add('get_achievement_levels', 'legacy', { codes: ['[10수학01-01]', '[12영Ⅰ01-01]'] });
  add('get_achievement_levels', 'missing', {}); add('get_achievement_levels', 'codes', { codes: [] }); add('get_achievement_levels', 'codes', { codes: ['[9과01-01]', '[9과01-01]'] }); add('get_achievement_levels', 'codes', { code: '[9과01-01]', codes: ['[9과01-02]'] });
  add('get_achievement_levels', 'both', { code: '[9과01-01]', subject: '과학' }); add('get_achievement_levels', 'both', { code: '[9과01-01]', school_level: '중학교' }); add('get_achievement_levels', 'both', { code: '[9과01-01]', area: '생물' });
  add('get_achievement_levels', 'codes', { codes: Array.from({ length: 11 }, (_: unknown, i: number) => `[9과01-0${i}]`) });
  for (const [lv, name] of NAMES) add('get_achievement_levels', 'byname', { subject: name, ...(lv ? { school_level: lv } : {}) });
  add('get_achievement_levels', 'subjectOnly', { school_level: '중학교' }); add('get_achievement_levels', 'subjectOnly', { grade_group: '초등학교 3~4학년' }); add('get_achievement_levels', 'subjectOnly', { area: '생물' });
  add('get_achievement_levels', 'large', { subject: '수학', school_level: '초등학교' }); add('get_achievement_levels', 'large', { subject: '수학', school_level: '초등학교', include_area_levels: true });
  add('get_achievement_levels', 'large', { subject: '수학', school_level: '초등학교', area: '도형과 측정', grade_group: '초등학교 3~4학년' });
  add('get_achievement_levels', 'scope', { subject: '과학', school_level: '중학교', grade_group: '초등학교 3~4학년' }); add('get_achievement_levels', 'scope', { subject: '과학', grade_group: '초등학교 3~4학년' }); add('get_achievement_levels', 'scope', { subject: '수학', school_level: '초등학교', grade_group: '고등학교 공통 과목' }); add('get_achievement_levels', 'scope', { subject: '수학', school_level: '초등학교', grade_group: '초7' });
  add('get_achievement_levels', 'scope', { subject: '수학', school_level: '초등학교', area: '없는영역' }); add('get_achievement_levels', 'scope', { subject: '수학', school_level: '초등학교', area: ' ' });
  add('get_achievement_levels', 'scope', { subject_id: 'nope' }); add('get_achievement_levels', 'scope', { subject: '없는과목' });
  // check_alignment
  const TXT = '학생들은 광합성의 과정을 탐구하고 설명한다. [9과01-01]';
  add('check_alignment', 'normal', { text: TXT }); add('check_alignment', 'normal', { text: TXT, kind: 'lesson' }); add('check_alignment', 'normal', { text: '식물의 광합성을 설명하시오.', codes: ['[9과01-01]'], kind: 'items' }); add('check_alignment', 'normal', { text: '분수의 덧셈을 계산한다.', codes: ['[4수01-04]'], kind: 'rubric' });
  add('check_alignment', 'normal', { text: '한국사 근대 이전을 설명한다.', codes: ['[10한사1-01-03]'], kind: 'record' });
  add('check_alignment', 'missing', {}); add('check_alignment', 'missing', { text: '' }); add('check_alignment', 'missing', { text: '   ' }); add('check_alignment', 'badargs', { text: TXT, kind: '지도안' }); add('check_alignment', 'badargs', { text: TXT, codes: [] }); add('check_alignment', 'badargs', { text: TXT, codes: ['', 'x'] });
  add('check_alignment', 'badargs', { text: TXT, codes: Array.from({ length: 12 }, () => '[9과01-01]') }); add('check_alignment', 'badargs', { text: 'x'.repeat(20001) }); add('check_alignment', 'badargs', { text: TXT, codes: ['[9과99-99]'] }); add('check_alignment', 'badargs', { text: TXT, codes: ['[10수학01-01]'] }); add('check_alignment', 'badargs', { text: TXT, codes: ['[12영Ⅰ01-01]'] });
  add('check_alignment', 'badargs', { text: 5 }); add('check_alignment', 'badargs', { text: TXT, codes: '[9과01-01]' }); add('check_alignment', 'badargs', { text: '글에 코드 [10수학01-01] 가 있다.' });
  add('check_alignment', 'large', { text: '설명한다 '.repeat(3000), codes: ['[9과01-01]'] }); add('check_alignment', 'large', { text: '[9과01-01] '.repeat(1800) });
  // check_document
  const DOC = '1. [9과01-01] 과학적 문제를 인식하고 탐구한다.\n2. [9과99-99] 없는 코드\n3. [10수학01-01] 옛 코드';
  add('check_document', 'normal', { text: DOC }); add('check_document', 'normal', { text: DOC, subject: '과학', school_level: '중학교' }); add('check_document', 'normal', { text: DOC, subject: '과학', school_level: '중학교', coverage: true });
  add('check_document', 'normal', { text: '[4수01-04] 분수의 덧셈', subject: '수학', school_level: '초등학교', coverage: true }); add('check_document', 'normal', { text: '코드 없는 글입니다.' }); add('check_document', 'normal', { text: '[12영Ⅰ01-01] 옛 코드 [12영Ⅱ02-03]' });
  add('check_document', 'missing', {}); add('check_document', 'missing', { text: '' }); add('check_document', 'missing', { text: '   ' });
  add('check_document', 'badargs', { text: DOC, coverage: true }); add('check_document', 'badargs', { text: DOC, subject: '없는과목' }); add('check_document', 'badargs', { text: DOC, subject: '과학', coverage: true }); add('check_document', 'badargs', { text: DOC, school_level: '대학교' }); add('check_document', 'badargs', { text: DOC, subject: '수학', school_level: '초등학교', coverage: true });
  add('check_document', 'badargs', { text: DOC, subject: '' }); add('check_document', 'badargs', { text: 'x'.repeat(60001) }); add('check_document', 'badargs', { text: 7 }); add('check_document', 'badargs', { text: DOC, coverage: 'yes' });
  add('check_document', 'large', { text: '[9과99-99] 없는 코드\n'.repeat(2500) }); add('check_document', 'large', { text: '[9과01-01] 과학\n'.repeat(3000) });
  add('check_document', 'large', { text: '[4수01-04] 분수의 덧셈\n'.repeat(2500), subject: '수학', school_level: '초등학교', coverage: true });
  // find_level_evidence
  const EV = '학생은 광합성의 과정을 그림으로 나타내고 빛의 세기에 따른 변화를 실험으로 확인하여 설명하였다.';
  add('find_level_evidence', 'normal', { code: '[9과01-01]', evidence: EV }); add('find_level_evidence', 'normal', { code: '[4수01-04]', evidence: '분수의 덧셈을 정확하게 계산하고 방법을 설명함.' }); add('find_level_evidence', 'normal', { code: '[10한사1-01-03]', evidence: '근대 이전 한국사의 변화를 자료로 설명함' }); add('find_level_evidence', 'normal', { code: '[10공수1-01-01]', evidence: '다항식의 연산을 계산함' });
  for (const v of CODE_VARIANTS('[9과01-01]')) add('find_level_evidence', 'variant', { code: v, evidence: EV });
  for (const b of BAD_CODES) add('find_level_evidence', 'badcode', { code: b, evidence: EV });
  add('find_level_evidence', 'legacy', { code: '[12영Ⅰ01-01]', evidence: EV });
  add('find_level_evidence', 'missing', {}); add('find_level_evidence', 'missing', { code: '[9과01-01]' }); add('find_level_evidence', 'missing', { evidence: EV }); add('find_level_evidence', 'missing', { code: '[9과01-01]', evidence: '' }); add('find_level_evidence', 'missing', { code: '[9과01-01]', evidence: '   ' });
  add('find_level_evidence', 'badargs', { code: '[9과01-01]', evidence: EV, subject: '없는과목' }); add('find_level_evidence', 'badargs', { code: '[9과01-01]', evidence: 'x'.repeat(5001) }); add('find_level_evidence', 'badargs', { code: '[9과01-01]', evidence: 5 }); add('find_level_evidence', 'badargs', { code: '[9과01-01]', evidence: EV, subject: '수학' });
  add('find_level_evidence', 'dual', { code: '[12심독01-01]', evidence: EV }); 
  // find_prerequisites
  for (const [k, code] of Object.entries(SAMPLES)) { if (!code) continue; for (const v of CODE_VARIANTS(code)) add('find_prerequisites', 'variant-' + k, { code: v }); }
  for (const b of BAD_CODES) add('find_prerequisites', 'badcode', { code: b });
  add('find_prerequisites', 'legacy', { code: '[10수학01-01]' }); add('find_prerequisites', 'legacy', { code: '[12영Ⅰ01-01]' });
  add('find_prerequisites', 'missing', {}); add('find_prerequisites', 'badargs', { code: '[9수01-02]', direction: 'up' }); add('find_prerequisites', 'badargs', { code: '[9수01-02]', depth: 0 }); add('find_prerequisites', 'badargs', { code: '[9수01-02]', depth: 4 }); add('find_prerequisites', 'badargs', { code: '[9수01-02]', depth: '2' }); add('find_prerequisites', 'badargs', { code: '[9수01-02]', include_needs_review: 'no' });
  for (const d of ['prerequisites', 'successors', 'both']) for (const depth of [1, 2, 3]) add('find_prerequisites', 'dir', { code: '[9수01-02]', direction: d, depth });
  add('find_prerequisites', 'dir', { code: '[9수01-02]', include_needs_review: false }); add('find_prerequisites', 'dir', { code: '[9수01-02]', include_cross_subject: false });
  for (const code of ['[4수01-04]', '[2국01-01]', '[9과01-01]', '[10공수1-01-01]', '[10한사1-01-03]', '[4영01-01]', '[6사01-01]', '[9음01-01]', '[9체01-01]']) add('find_prerequisites', 'groups', { code, direction: 'both', depth: 3 });
  add('find_prerequisites', 'dual', { code: '[12심독01-01]' }); add('find_prerequisites', 'dual', { code: '[12심독01-01]|심화 독일어' });
  return cases;
}

/**
 * find_level_evidence: 학생 활동 기록·관찰 메모에서 성취기준 하나의 성취수준(A~E) 문장과 맞는 표현을 찾아 근거로 보이는 도구.
 * 판단은 엔진(@teachwright/curriculum 의 findLevelEvidence)이 하고, 여기서는 입력을 넘기고 출처를 붙여 돌려준다.
 * 성취수준 묶음이 실렸을 때만 tools/list 에 나온다 (requires).
 */
import { MAX_EVIDENCE_CHARS, findLevelEvidence } from '@teachwright/curriculum/core';

import { levelsSource } from './achievement-tool.js';
import { schema, text, unknownCodeMessage, type ToolDefinition } from './tools.js';
import { ToolInputError } from './validate.js';

export const LEVEL_EVIDENCE_TOOL: ToolDefinition = {
  name: 'find_level_evidence',
  title: '성취수준 근거 찾기',
  requires: 'achievementLevels',
  description: [
    '학생 활동 기록·관찰 메모에서 성취기준 하나의 성취수준(A~E, 초등학교와 일부 과목 A~C) 문장과 맞는 표현을 규칙으로 찾아 근거로 보인다 (LLM 없이, 같은 입력에는 같은 결과). 학생부 기록의 근거를 정리할 때 쓴다.',
    '수준마다 그 수준을 아래 수준과 가르는 표현(distinctive), 기록에서 찾은 표현(matched), 근거가 된 기록 문장(evidence), 점수(0~1)를 주고, 가장 가까운 수준 후보 1~2개(closest)를 낸다. 맞은 것이 적으면 insufficient: true 로 "근거 부족"이라 답하고 수준을 고르지 않는다.',
    '등급을 정해 주지 않는다. 성취수준 판정은 교사가 하며, 학생부 문장에 A~E 같은 등급을 쓰지 않는다. 답의 notice 를 교사에게 함께 전한다.',
    '성취수준 데이터는 2022 개정 초등학교·중학교·고등학교(공통·선택과목, 외국어·국제 계열 포함) 모든 과목에 있다 (원 자료에 없는 성취기준 몇 개는 없음). 없는 성취기준이면 status: "no_levels" 로 없다고 답하니 수준을 지어내지 않는다.',
    `기록은 ${MAX_EVIDENCE_CHARS.toLocaleString('ko-KR')}자까지. 학생 이름 등 개인정보는 넣지 않고 이름은 가명(학생A)으로 바꿔 보낸다. 서버는 받은 글을 저장하지 않는다.`,
    'Find evidence (deterministically, not a grade) in a student activity record for each achievement level of a Korean 2022 elementary, middle or high school standard.',
  ].join('\n'),
  inputSchema: schema({
    code: text('성취기준 코드 하나 (예: [4과01-01], [9국01-01], [10한사1-01-01], 대괄호 없어도 됨). 두 과목에 쓰이는 코드는 "코드|과목"'),
    evidence: text(`학생 활동 기록·관찰 메모 (최대 ${MAX_EVIDENCE_CHARS.toLocaleString('ko-KR')}자). 학생 이름은 가명으로 바꿔서 넣는다`, { maxLength: MAX_EVIDENCE_CHARS }),
    subject: text('과목 이름 (선택). 한 코드가 두 과목에 쓰일 때 어느 과목인지 고른다'),
  }, ['code', 'evidence']),
  run(curriculum, args) {
    // 없는 코드의 안내는 다른 코드 도구와 같은 문구로 한다 (비슷한 코드, 2015 개정 코드 가능성, 다음에 할 일).
    if (curriculum.getStandard(String(args.code)).length === 0) throw new ToolInputError(unknownCodeMessage(curriculum, String(args.code)));
    const { levelsSource: used, ...result } = findLevelEvidence(curriculum, {
      code: String(args.code),
      evidence: String(args.evidence),
      ...(args.subject === undefined ? {} : { subject: String(args.subject) }),
    });
    return { ...result, achievementLevelsSource: levelsSource(curriculum, used ? [used] : []) };
  },
};

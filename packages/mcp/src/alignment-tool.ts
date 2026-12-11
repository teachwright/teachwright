/**
 * check_alignment: 교사가 만든 글과 성취기준의 정렬을 규칙으로 점검하는 도구.
 * 점검은 엔진(@teachwright/curriculum 의 checkAlignment)이 하고, 여기서는 입력을 넘기고 결과를 그대로 돌려준다.
 * 성취수준과 견주는 부분은 엔진에 성취수준 묶음이 있을 때만 돈다 (로컬 서버와 원격 Worker 모두 이 묶음을 싣는다).
 */
import { ALIGNMENT_KINDS, MAX_ALIGNMENT_CODES, MAX_ALIGNMENT_TEXT_CHARS, checkAlignment, type AlignmentKind } from '@teachwright/curriculum/core';

import { capResponse, schema, text, type ToolDefinition } from './tools.js';

/** 답(실제로 내보내는 글자 수: 출처 포함, 들여쓴 JSON) 상한. 넘으면 내용 대신 나눠 부르라는 안내를 준다 (다른 도구와 같은 방식). */
export const MAX_ALIGNMENT_RESPONSE_CHARS = 40_000;

export const ALIGNMENT_TOOL: ToolDefinition = {
  name: 'check_alignment',
  title: '정렬 점검',
  description: [
    '교사가 만든 글(지도안, 학습지·시험 문항, 루브릭, 세특 초안 등)이 겨냥한 성취기준과 이어져 있는지 규칙으로 점검한다 (LLM 없이, 같은 입력에는 같은 결과).',
    '보는 것: 코드가 실제로 있는지와 과목·학교급이 섞였는지, 글에 적힌 코드와 codes 의 차이, 성취기준 문장의 핵심 낱말이 글에 나오는 비율(나온 낱말·빠진 낱말), ' +
      '성취기준 끝 동사와 글의 활동·문항 동사의 인지 수준 묶음(낮음·중간·높음, 해석인 표), 이어진 핵심 아이디어와 영역, 그리고 성취수준 데이터가 있고 kind 가 rubric 이면 루브릭의 수준 구분.',
    '결과는 참고용 신호다. 신호가 있어도 문서가 틀렸다는 뜻이 아니며 판단은 교사가 한다. 답의 notice·limits 를 교사에게 함께 전한다. 초안을 다 쓴 뒤나 고친 뒤에 한 번 부른다.',
    `글은 ${MAX_ALIGNMENT_TEXT_CHARS.toLocaleString('ko-KR')}자까지, 코드는 ${MAX_ALIGNMENT_CODES}개까지. codes 를 안 주면 글 안의 성취기준 코드를 찾아 쓴다.`,
    '학생 이름 등 개인정보는 넣지 않는다. 세특 초안처럼 학생이 드러나는 글은 이름을 가명(학생A)으로 바꿔 보낸다. 서버는 받은 글을 저장하지 않는다.',
    'Check (deterministically, as advisory signals) whether a teacher-written document aligns with Korean 2022 curriculum standards.',
  ].join('\n'),
  inputSchema: schema({
    text: text(`점검할 글 (최대 ${MAX_ALIGNMENT_TEXT_CHARS.toLocaleString('ko-KR')}자). 학생 이름은 가명으로 바꿔서 넣는다`, { maxLength: MAX_ALIGNMENT_TEXT_CHARS }),
    codes: {
      type: 'array',
      description: `이 글이 겨냥한 성취기준 코드 (최대 ${MAX_ALIGNMENT_CODES}개, 예: ["[10한사1-01-03]"]). 안 주면 글 안의 코드를 찾아 쓴다. 두 과목에 쓰이는 코드는 "코드|과목"`,
      items: { type: 'string', minLength: 1, maxLength: 200 },
      minItems: 1,
      maxItems: MAX_ALIGNMENT_CODES,
    },
    kind: text('글의 종류: lesson(지도안), items(문항·학습지), rubric(루브릭·채점 기준), record(세특 등 기록), other', { enum: ALIGNMENT_KINDS, default: 'other' }),
  }, ['text']),
  run(curriculum, args) {
    const result = checkAlignment(curriculum, {
      text: String(args.text),
      kind: String(args.kind) as AlignmentKind,
      ...(args.codes === undefined ? {} : { codes: args.codes as string[] }),
    });
    // 목록마다 상한이 있어 보통은 넘지 않는다. 두 과목에 쓰이는 코드가 많을 때처럼 넘으면 요약만 남긴다.
    return capResponse(curriculum, { ...result }, MAX_ALIGNMENT_RESPONSE_CHARS, 'codes 를 나눠(예: 다섯 개씩) 다시 불러 주세요.', {
      kind: result.kind,
      advisory: result.notice,
      summary: result.summary,
    });
  },
};

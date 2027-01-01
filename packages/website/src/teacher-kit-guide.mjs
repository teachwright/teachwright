/**
 * teacher-kit(AKAZ01/claude-teacher, 마지막 판 0.6.1)에서 옮겨 오는 안내의 자료. install-view.mjs 가 설치 페이지의 #teacher-kit 절로 그린다.
 * 자세한 글은 docs/guide/teacher-kit.md(영문 teacher-kit.en.md)에 있다. 근거: 2026-12-26 두 저장소를 견주고 임시 설정에서 옮겨 본 기록(docs/research/agent-compat.md).
 */
import { REMOTE_MCP_URL } from './content.mjs';

const command = (value) => ({ label: '명령', value });

export const TEACHER_KIT = {
  id: 'teacher-kit',
  title: 'teacher-kit에서 옮겨 오기',
  lead: 'teacher-kit의 스킬 10개가 <b>같은 이름으로 모두</b> 들어 있고, 교육과정 데이터 도구와 ChatGPT·Codex 같은 다른 앱에서 쓰는 길이 더해졌습니다.',
  web: {
    title: 'Claude 웹 · 데스크톱 앱',
    untested: true,
    steps: [
      { html: '쓰시던 스킬의 zip을 <a href="#claude-web">1.2.0에서 내려받습니다</a>. 압축은 풀지 않습니다.' },
      { html: '설정 → <b>Skills</b>에서 <b>같은 이름</b>의 스킬을 열고 <b>⋯ → 교체</b>로 새 zip을 올립니다. 스킬마다 되풀이합니다. 새로 「추가」하면 같은 스킬이 겹칠 수 있습니다.' },
      { html: '교육과정 데이터 도구도 쓰려면 커넥터에 이 주소를 더합니다(선택).', copy: { label: 'MCP 주소', value: REMOTE_MCP_URL } },
    ],
  },
  code: {
    title: 'Claude Code',
    tested: '2026-12-26',
    steps: [
      { html: '터미널에서 teacher-kit을 지웁니다. 둘을 함께 두면 같은 이름의 스킬이 두 벌씩 보입니다.', copy: command('claude plugin uninstall teacher-kit@claude-teacher') },
      { html: '옛 마켓플레이스를 뺍니다.', copy: command('claude plugin marketplace remove claude-teacher') },
      { html: 'Teachwright 마켓플레이스를 더합니다.', copy: command('claude plugin marketplace add teachwright/teachwright') },
      { html: 'Teachwright를 설치하고 Claude Code를 다시 시작합니다.', copy: command('claude plugin install teachwright@teachwright') },
    ],
  },
  same: [
    '<b>[교사 프로필] 블록</b>: 형식이 같습니다. 저장해 둔 것을 그대로 쓰세요.',
    '<b>부르는 말</b>: <code>지도안:</code>, <code>학습지:</code>, <code>생기부:</code> 등이 그대로입니다.',
    '<b>만들어 둔 파일</b>: 한글·PPT 파일은 그대로 쓰시면 됩니다.',
    '<b>계정에 저장된 「teacher-kit 수업 디자인」</b>: 새로 만들지 않고 그것을 이어 씁니다.',
  ],
  changed: [
    '<b>데이터 도구</b>: teacher-kit에는 없던 기능입니다. 도구를 쓰면 물어본 내용이 Teachwright 서버로 갑니다. 학생 정보는 넣지 마세요. <a href="https://github.com/teachwright/teachwright/blob/main/docs/guide/privacy.md">개인정보 설명서</a>',
    '<b>라이선스</b>: teacher-kit은 CC BY-NC 4.0(비영리)이고, Teachwright의 코드와 스킬은 MIT입니다. 교육과정 데이터에는 <a href="https://github.com/teachwright/teachwright/blob/main/NOTICE.md">따로 정한 조건</a>이 있습니다.',
  ],
};

export const TEACHER_KIT_COPY_COUNT = [...TEACHER_KIT.web.steps, ...TEACHER_KIT.code.steps].filter((step) => step.copy).length;

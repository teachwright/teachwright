# 에이전트별 스킬 실행 환경 조사

- 조사한 날: 2026-12-10
- 질문: Teachwright 스킬은 Python 스크립트(hwpx 생성)와 Node 스크립트(HTML 슬라이드)를 실행한다. 어느 제품에서 무엇이 되고 안 되는가.
- 표기: **공식** = 제품 공식 문서에서 확인 / **비공식** = 외부 관찰 기록(블로그) / **확인 못 함** = 찾지 못함.
- 주의: 공식 주소 일부가 바뀌었다. docs.claude.com → platform.claude.com, code.claude.com. platform.openai.com → developers.openai.com. developers.openai.com/codex → learn.chatgpt.com.

## 한눈에 보기

| 환경 | 스킬(SKILL.md) | Python 스크립트 | Node 스크립트 | 미리 깔린 패키지 | 인터넷 / 패키지 설치 |
|---|---|---|---|---|---|
| claude.ai (웹·데스크톱·모바일) | **됨** (공식). 코드 실행을 켜야 함. ZIP 업로드 | **됨** (공식). 버전은 문서에 없음 | **아마 됨**. 공식 문서 구조도에 "Nodejs"가 있으나 버전 없음. 비공식 관찰: Node v18 (2025-09) | claude.ai 전용 목록은 문서에 없음 | 개인 요금제(Free·Pro·Max·Ultra): 승인된 출처(pypi, npm, github 등)만 켜짐. Team: 기본 "패키지 관리자만". Enterprise: **기본 꺼짐** (공식) |
| Claude API (코드 실행 도구 + Skills) | **됨** (공식, `/v1/skills`) | **됨**. Python 3.11 (공식) | 문서에 없음 (구조도에만 "Nodejs") | python-pptx, python-docx, openpyxl, pypdf, pdfplumber, reportlab, pandas 등 (공식). lxml은 목록에 없음 | **완전 차단**. 실행 중 설치 불가 (공식) |
| Claude Code | **됨** (공식). `~/.claude/skills/`, `.claude/skills/`, 플러그인 | 사용자 PC의 Python | 사용자 PC의 Node | 사용자 PC에 깔린 것 | 사용자 PC와 같음 (공식) |
| ChatGPT (채팅) | **됨** (공식). 플러그인(스킬 묶음)은 웹·데스크톱·모바일. 단독 스킬은 **데스크톱 앱만**. 웹에서 SKILL.md 직접 올리는 절차는 확인 못 함 | 됨 (코드 실행 도구). 버전 문서에 없음 | 비공식: Node 실행 가능 (2026-01 관찰) | 문서에 없음 | 비공식: 일반 인터넷 차단, pip·npm은 내부 프록시로 설치 가능 (2026-01 관찰) |
| Codex CLI·IDE·앱 (로컬) | **됨** (공식). `$HOME/.agents/skills`, `$REPO_ROOT/.agents/skills` | 사용자 PC의 Python | 사용자 PC의 Node | 사용자 PC에 깔린 것 | 기본 샌드박스 `workspace-write`. 네트워크 기본값은 읽은 문서에 없음 |
| Codex 클라우드 | 클라우드에서의 스킬 지원 여부 문서에 없음 (저장소의 `.agents/skills`는 읽힐 것으로 보이나 확인 못 함) | Python 3.10~3.14 중 선택 (공식) | Node 18 / 20 / 22 중 선택 (공식) | Python 라이브러리 목록은 문서에 없음 | 설치 스크립트 단계는 인터넷 됨. 에이전트 단계는 **기본 꺼짐** (공식, 구 문서) |

## Teachwright 스킬별 판단

| 환경 | hwpx (Python) | HTML 슬라이드 (Node) |
|---|---|---|
| claude.ai 개인 요금제 | 됨 | 아마 됨 (Node 버전 확인 필요) |
| claude.ai Enterprise (네트워크 꺼짐) | 표준 라이브러리만 쓰면 됨 | 외부 npm 패키지가 필요하면 안 됨. 의존성 없는 단일 파일이면 Node가 있을 때만 됨 |
| Claude API | 표준 라이브러리 + 미리 깔린 것만 | 확인 못 함 |
| Claude Code, Codex 로컬 | 됨 (교사 PC에 Python 필요) | 됨 (교사 PC에 Node 필요) |
| ChatGPT | 아마 됨 | 아마 됨 (비공식 근거만) |
| Codex 클라우드 | 됨 | 됨 |

## 설계에 주는 시사점

1. **hwpx 스크립트는 표준 라이브러리만** 쓴다(`zipfile`, `xml.etree`). lxml은 Claude API 목록에 없다. 다만 python-docx·python-pptx가 lxml에 의존하므로 실제로는 깔려 있을 가능성이 높다(추론, 미확인). 기대지 않는 것이 안전하다.
2. **슬라이드 스크립트는 npm 의존성 없이** 한 파일로 묶고 Node 18에서 돌게 한다. 네트워크가 막힌 환경(Enterprise, Claude API)에서도 돌게 하기 위해서다.
3. **Node가 없을 때의 대안**을 둔다: 같은 덱 JSON → HTML 변환을 Python으로도 할 수 있게 하거나, 스킬이 "Node 없음"을 알아채고 HTML 템플릿에 JSON을 끼워 넣는 방식으로 물러선다. design.md 5절의 확인 필요 항목은 "구조도로는 있음, 버전·보장은 확인 못 함"으로 적어 둔다.
4. 로컬 에이전트(Claude Code, Codex)는 교사 PC에 Python·Node가 있어야 한다. 설치 안내와 "버전 확인" 단계를 스킬 앞부분에 둔다.
5. 각 환경에서 직접 `python --version`, `node --version`, `pip list` 를 실행해 보는 시험 스킬을 evals/에 두면, 문서에 없는 부분을 실제로 확인할 수 있다.

## 근거 (제품별)

### claude.ai
- 코드 실행·파일 만들기, 요금제별 네트워크 기본값, 허용 도메인(pypi.org, files.pythonhosted.org, registry.npmjs.org, npmjs.com, github.com 등), 파일당 30MB: https://support.claude.com/en/articles/12111783-create-and-edit-files-with-claude
- 스킬 사용 요금제(Free·Pro·Max·Ultra·Team·Enterprise, 코드 실행 필요), ZIP 업로드: https://support.claude.com/en/articles/12512180-using-skills-in-claude
  - 문서끼리 다름: Agent Skills 개요는 사용자 스킬을 Pro 이상으로 적어 Free를 뺀다.
- 구조도의 "Bash / Python / Nodejs", 제품별 런타임 차이: https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview
- 비공식: Node.js v18, Python과 Node가 함께 있는 컨테이너 관찰(2025-09): https://simonwillison.net/2025/Sep/9/claude-code-interpreter

### Claude API
- Python 3.11, 미리 깔린 라이브러리 목록, 인터넷 없음, 메모리·디스크 5GiB: https://platform.claude.com/docs/en/agents-and-tools/tool-use/code-execution-tool
- Skills(`container.skills`, `/v1/skills`, 이름 규칙): https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview

### Claude Code
- 스킬 위치, Agent Skills 공개 표준, 사용자 PC에서 실행, "Skills have the same network access as any other program on the user's computer": https://code.claude.com/docs/en/skills
- claude.ai와 스킬이 공유되지 않음(로그인 시 `~/.claude/skills/synced/` 동기화는 있음): 위 두 문서

### ChatGPT
- 스킬·플러그인 지원, 단독 스킬은 데스크톱 앱·Codex CLI·IDE: https://learn.chatgpt.com/docs/build-skills , https://learn.chatgpt.com/codex/skills-and-plugins
- 코드 실행 환경의 Python·Node 버전, 패키지, 인터넷: **공식 문서 확인 못 함** (help.openai.com 도움말 미확인)
- 비공식: Node·Bash 실행, pip·npm 프록시 설치, 일반 인터넷 차단(2026-01): https://simonwillison.net/2026/Jan/26/chatgpt-containers
- 비공식: 코드 실행 환경 안 `/home/oai/skills` 폴더(2025-12): https://simonwillison.net/2025/Dec/12/openai-skills/
- OpenAI API 코드 실행 도구(메모리 1g~64g, 20분 미사용 시 만료): https://developers.openai.com/api/docs/guides/tools-code-interpreter

### Codex
- 스킬 위치와 형식(`SKILL.md`, `scripts/`, `agents/openai.yaml`): https://learn.chatgpt.com/docs/build-skills
- 로컬 샌드박스 기본 `workspace-write`, Windows 기본 샌드박스: https://learn.chatgpt.com/codex/sandboxing
- 클라우드 기본 이미지 `universal`, 언어 버전 고정: https://learn.chatgpt.com/docs/environments/cloud-environment , https://learn.chatgpt.com/codex/environments/cloud-environments
- 이미지 지원 버전(Python 3.10·3.11.12·3.12·3.13·3.14.0, Node 18·20·22): https://github.com/openai/codex-universal
- 에이전트 인터넷 기본 꺼짐, 도메인 허용 목록(pypi, npm, github 등): https://learn.chatgpt.com/codex/cloud/internet-access
- 작업당 VM: Plus 2 vCPU·8GiB, Pro·Business·Enterprise 4 vCPU·16GiB (위 cloud-environments 문서)

## 확인 못 함

- claude.ai 코드 실행의 Python·Node 정확한 버전과 미리 깔린 패키지 목록
- ChatGPT 코드 실행 환경의 공식 사양(버전, 패키지, 인터넷)과 웹에서 SKILL.md를 직접 올리는 방법
- Codex 클라우드에서 스킬이 쓰이는지, `universal` 이미지의 Python 라이브러리 목록과 기본 버전
- Codex CLI 로컬 샌드박스의 네트워크 기본값
- Claude Code 샌드박스를 켰을 때의 네트워크 규칙

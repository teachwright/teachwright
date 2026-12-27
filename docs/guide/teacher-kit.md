# teacher-kit에서 옮겨 오기

**한국어** · [English](teacher-kit.en.md)

teacher-kit을 쓰시던 선생님이 Teachwright 1.1.0으로 옮기는 방법을 처음부터 끝까지 적었습니다.

## 목차

- [누구를 위한 안내인가요](#누구를-위한-안내인가요)
- [1. 어디에 설치했는지 보기](#1-어디에-설치했는지-보기)
- [2. Claude 웹·데스크톱 앱에서 옮기기](#2-claude-웹데스크톱-앱에서-옮기기)
- [3. Claude Code에서 옮기기](#3-claude-code에서-옮기기)
- [4. 잘 옮겨졌는지 확인하기](#4-잘-옮겨졌는지-확인하기)
- [5. 막힐 때](#5-막힐-때)
- [6. teacher-kit으로 되돌리기](#6-teacher-kit으로-되돌리기)
- [7. 그대로 쓰는 것과 달라진 점](#7-그대로-쓰는-것과-달라진-점)

## 누구를 위한 안내인가요

Claude 웹이나 데스크톱 앱, Claude Code에 teacher-kit([AKAZ01/claude-teacher](https://github.com/AKAZ01/claude-teacher))을 설치해 쓰시던 선생님을 위한 안내입니다. 처음 설치하신다면 [5분 설치 안내](quick-start.md)를 보세요.

teacher-kit은 같은 저작자가 먼저 낸 Claude용 교사 스킬이고, 마지막 판은 0.6.1입니다. Teachwright는 이것을 이어받았습니다. 스킬 10개가 **같은 이름으로 모두** 들어 있고, 교육과정 도구와 ChatGPT·Codex 같은 다른 앱에서 쓰는 길이 더해졌습니다. 새 기능과 고침은 Teachwright에 올립니다.

## 1. 어디에 설치했는지 보기

| 쓰는 곳 | 보는 법 | teacher-kit이 있으면 |
|---|---|---|
| Claude 웹·데스크톱 앱 | 설정 → **Skills** | `lesson-plan`, `worksheet`처럼 아래 표의 스킬 이름이 보입니다 |
| Claude Code | 터미널에 `claude plugin list` 입력 | `teacher-kit@claude-teacher`가 보입니다 |

- 두 곳 모두 설치하셨다면 2절과 3절을 모두 하세요.
- 새 스킬도 이름이 같아서, 웹에서는 이름만으로 옛 것인지 알 수 없습니다. [4절](#4-잘-옮겨졌는지-확인하기)의 표로 가려 보세요.

## 2. Claude 웹·데스크톱 앱에서 옮기기

> **시험 전**: teacher-kit 스킬을 "교체"로 Teachwright 스킬로 바꾸는 것은 아직 해 보지 않았습니다. 메뉴 이름은 화면이 바뀌면 달라질 수 있습니다.

### 2-1. 스킬 파일 내려받기

1. [Teachwright 1.1.0 릴리스](https://github.com/teachwright/teachwright/releases/tag/v1.1.0)를 엽니다. GitHub 로그인은 필요 없습니다.
2. 화면을 내려 **Assets** 목록을 찾습니다. 접혀 있으면 눌러 펼칩니다.
3. 아래 표에서 **쓰시던 스킬**의 zip을 내려받습니다. **압축은 풀지 않습니다.**

| 받을 파일 | 하는 일 | 부르는 말 |
|---|---|---|
| `unit-design.zip` | 단원 설계 | `단원:` |
| `lesson-plan.zip` | 수업지도안, 교사 프로필 만들기 | `지도안:` |
| `class-slides.zip` | 수업 PPT | `PPT:` |
| `worksheet.zip` | 학습지·활동지 | `학습지:` |
| `rubric.zip` | 수행평가 채점기준표 | `수행평가:` |
| `assessment-items.zip` | 시험·평가 문항 | `문항:` |
| `course-plan.zip` | 교과진도평가계획 | `교과진도:` |
| `subject-record.zip` | 교과세특 | `세특:` |
| `activity-record.zip` | 창체 특기사항 | `창체:` |
| `behavior-record.zip` | 행동특성 및 종합의견 | `행특:` |

`teachwright-`로 시작하는 묶음은 다른 앱에서 쓰는 파일이고, `Source code`는 개발용 원본입니다. 받지 않습니다.

![릴리스 페이지의 Assets 목록: 받을 파일과 받지 않을 파일 (이전 이름 teacher-kit 때의 화면)](images/install-1-release.png)

> 그림은 teacher-kit 때의 화면입니다. `unit-design.zip`과 `course-plan.zip`이 보이지 않고, 받지 않을 묶음의 이름도 지금과 다릅니다. 받을 파일은 위 표를 보세요.

### 2-2. 같은 이름의 스킬에 "교체"로 올리기

1. 설정 → **Skills**에서 바꿀 스킬의 **① 이름**을 눌러 상세 화면을 엽니다.
2. 오른쪽 위 **② ⋯**를 누르고 **③ 교체**를 고릅니다.
3. **같은 이름**의 새 zip을 고릅니다. 예를 들어 `class-slides` 스킬에는 `class-slides.zip`을 올립니다.
4. 쓰시던 스킬마다 되풀이합니다.

![Skills > 스킬 이름 > ⋯ > 교체](images/install-4-replace.png)

새로 **추가**하면 같은 이름의 스킬이 겹칠 수 있습니다. 이미 있는 스킬은 "교체"로 올리세요. 쓰지 않던 스킬을 새로 더할 때만 [+ 추가](install.md#1-3-skills-메뉴에서-올리기)를 씁니다.

### 2-3. 교육과정 도구 붙이기 (선택)

성취기준을 원문과 출처로 찾는 도구입니다. teacher-kit에는 없던 것이라 따로 붙입니다. 사용자 지정 커넥터로 아래 주소를 로그인 없이 더합니다. 자세한 것은 [설치와 업데이트 1-6절](install.md#1-6-교육과정-도구-붙이기-선택)에 있습니다.

```
https://mcp.teachwright.dev/mcp
```

## 3. Claude Code에서 옮기기

터미널에서 한 줄씩 차례로 입력합니다.

```
claude plugin uninstall teacher-kit@claude-teacher
claude plugin marketplace remove claude-teacher
claude plugin marketplace add teachwright/teachwright
claude plugin install teachwright@teachwright
```

1. 첫 줄은 옛 플러그인을 지웁니다.
2. 둘째 줄은 옛 플러그인을 받아 오던 곳(마켓플레이스)을 뺍니다.
3. 셋째 줄은 Teachwright를 받아 올 곳을 더합니다.
4. 넷째 줄은 Teachwright를 설치합니다. 끝나면 Claude Code를 다시 시작합니다.

스킬 10개와 교육과정 도구가 함께 들어옵니다. 도구를 따로 붙이지 않아도 됩니다.

**확인함 (2026-12-27, Claude Code 2.1.358, 임시 설정)**: teacher-kit 0.6.1에서 Teachwright 1.1.0으로 옮겼습니다. 옛 플러그인이 목록에서 사라졌고, 스킬 10개가 한 번씩만 나왔으며, 교육과정 도구가 연결됐습니다.

## 4. 잘 옮겨졌는지 확인하기

### Claude Code

```
claude plugin list
claude plugin details teachwright@teachwright
claude mcp list
```

- 첫 줄: `teachwright@teachwright`와 `Version: 1.1.0`이 보이고, `teacher-kit@claude-teacher`는 보이지 않아야 합니다.
- 둘째 줄: `Skills (10)` 옆에 스킬 이름 10개가 나옵니다.
- 셋째 줄: `https://mcp.teachwright.dev/mcp` 줄에 `Connected`가 나옵니다.

### Claude 웹·데스크톱 앱

설정 → **Skills**에서 스킬 이름을 누르면 **설명**이 나옵니다. 스킬 이름은 같지만 설명의 첫머리가 다릅니다. 아래 글은 두 판의 zip 파일에 든 설명을 견준 것이고, 옮긴 뒤의 화면은 시험 전입니다.

| 스킬 | teacher-kit 0.6.1 | Teachwright 1.1.0 |
|---|---|---|
| `unit-design` | 초·중·고 모든 교과의 단원 설계서를… | 백워드 설계(UbD)와 개념기반 탐구를… |
| `lesson-plan` | 초·중·고 모든 교과의 수업지도안… | 초·중·고 수업지도안(약안·세안, 공개수업용)을… |
| `class-slides` | 수업용 PPT를 만든다. claude.ai에서는… | 지도안이나 교과서 자료로 수업용 PPT를… |
| `worksheet` | 수업용 학습지·활동지를 만든다… | 수업용 학습지·활동지(빈칸형 개념 정리… |
| `rubric` | 수행평가 채점 기준표(루브릭)를… | 이미 정한 수행평가 과제의… |
| `assessment-items` | 형성평가, 단원평가, 정기시험(지필평가… | 형성평가·단원평가·정기시험 문항을… |
| `course-plan` | 초·중·고 교과진도평가계획… | 한 과목 한 학기의 교과진도평가계획… |
| `subject-record` | 학교생활기록부 교과 세부능력… | 학생부 교과 세부능력… |
| `activity-record` | 학교생활기록부 창의적 체험활동… | 학생부 창의적 체험활동… |
| `behavior-record` | 학교생활기록부 행동특성… | 학생부 행동특성… |

### 어느 앱이든

새 대화를 열고 한 줄 써 보세요. 스킬이 학교급이나 차시를 묻거나 바로 지도안을 만들기 시작하면 됩니다.

```
지도안: 초5 사회 국토의 위치 1차시
```

## 5. 막힐 때

### 스킬이 두 벌씩 보여요

- **Claude Code**: 두 플러그인이 함께 설치된 것입니다. 스킬 이름 10개가 두 벌씩, 모두 20개가 보입니다. 아래 두 줄로 옛 것을 빼고 다시 시작하세요. Teachwright를 먼저 설치하셨어도 됩니다(확인함, 2026-12-27).

  ```
  claude plugin uninstall teacher-kit@claude-teacher
  claude plugin marketplace remove claude-teacher
  ```

- **Claude 웹·데스크톱 앱**: "교체" 대신 "추가"로 올렸을 수 있습니다. 4절의 표로 옛 스킬을 찾아, 상세 화면의 **⋯ → 제거**로 옛 것만 뺍니다(시험 전). 지우기가 망설여지면 스킬 이름 오른쪽 스위치를 꺼 두세요.

### "교체"가 보이지 않아요

- 스킬 목록이 아니라, 스킬 **이름을 눌러 들어간 상세 화면**의 오른쪽 위 **⋯** 안에 있습니다.
- 그래도 없으면 같은 메뉴의 **다운로드**로 옛 스킬을 내려받아 두고, **제거**한 뒤 **+ 추가 → Skill 업로드**로 새 zip을 올리는 방법이 있습니다(시험 전).
- Skills 메뉴가 안 보이면 설정 창의 검색칸에 "Skills"를 입력해 보세요.

### 올릴 때 오류가 나요

zip을 풀지 않았는지, 파일 이름이 `lesson-plan.zip`처럼 스킬 이름인지 보세요. 나머지는 [자주 묻는 질문](faq.md#업로드가-안-돼요)에 있습니다.

### Claude Code에 "not found"가 나와요

- `Plugin … not found in installed plugins`: 그 플러그인이 설치되어 있지 않다는 뜻입니다. `claude plugin list`로 이름을 보고, 목록에 없으면 다음 줄로 넘어가세요.
- `Marketplace … not found`: 이미 빠져 있다는 뜻입니다. 다음 줄로 넘어가세요.
- 목록에 teacher-kit이 있는데 지워지지 않으면 `Scope`를 보세요. `project`나 `local`이면 첫 줄 끝에 `--scope project`나 `--scope local`을 붙입니다(시험 전).

그래도 안 되면 [문의처](https://github.com/teachwright/teachwright/issues)에 알려 주세요. 학생 정보는 적지 마세요.

## 6. teacher-kit으로 되돌리기

teacher-kit 0.6.1은 지금도 받을 수 있습니다. 새 기능과 고침은 올라오지 않습니다.

### Claude Code

```
claude plugin uninstall teachwright@teachwright
claude plugin marketplace remove teachwright
claude plugin marketplace add AKAZ01/claude-teacher
claude plugin install teacher-kit@claude-teacher
```

끝나면 Claude Code를 다시 시작합니다. Teachwright와 함께 들어온 교육과정 도구도 빠집니다.

**확인함 (2026-12-27, Claude Code 2.1.358, 임시 설정)**: teacher-kit 0.6.1의 스킬 10개만 남았습니다.

### Claude 웹·데스크톱 앱 (시험 전)

1. [teacher-kit 0.6.1 릴리스](https://github.com/AKAZ01/claude-teacher/releases/tag/v0.6.1)에서 되돌릴 스킬의 zip을 내려받습니다. 파일 이름은 2절의 표와 같습니다.
2. [2-2](#2-2-같은-이름의-스킬에-교체로-올리기)와 같은 순서로, 같은 이름의 스킬에 "교체"로 올립니다.
3. 교육과정 도구를 붙이셨다면 커넥터에서 끊습니다.

## 7. 그대로 쓰는 것과 달라진 점

### 그대로 쓰는 것

- **[교사 프로필] 블록**: 형식이 같습니다. 프로젝트 지침이나 개인 설정에 저장해 둔 것을 그대로 쓰세요.
- **부르는 말**: `지도안:`, `학습지:`, `생기부:` 등이 그대로입니다.
- **만들어 둔 파일**: 한글·PPT 파일은 그대로 쓰시면 됩니다.
- **계정에 저장된 "teacher-kit 수업 디자인"**: 새로 만들지 않고 그것을 이어 씁니다.

### 달라진 점

- **교육과정 도구**: teacher-kit에는 없던 기능입니다. 도구를 쓰면 물어본 내용이 Teachwright 서버로 갑니다. 학생 정보는 넣지 마세요([개인정보 설명서](privacy.md)).
- **답변 확인 기능**: Claude Code 플러그인은 마지막 답이 도구가 만든 완성본과 같은지 확인합니다([설치와 업데이트 2절](install.md#2-claude-code-플러그인)).
- **쓸 수 있는 앱**: ChatGPT, Codex, Gemini, Antigravity에서도 쓰는 길이 있습니다. 앱마다 되는 것이 다르니 [설치와 업데이트](install.md)를 보세요.
- 스킬마다 바뀐 점은 [바뀐 점](../../CHANGELOG.md)에 있습니다.

### 라이선스

| | teacher-kit 0.6.1 | Teachwright |
|---|---|---|
| 코드와 스킬 | CC BY-NC 4.0. 출처를 표시하고 비영리로 씁니다. 영리 목적은 허락을 받아야 합니다 | MIT. 저작권과 허락 문구를 남기면 영리 목적으로도 쓸 수 있습니다 |
| 교육과정 데이터 | | 자료마다 조건이 따로 있습니다 |

자세한 조건은 [LICENSE](../../LICENSE)와 [NOTICE](../../NOTICE.md)에 있습니다.

---

같은 순서를 짧게 적은 화면은 [teachwright.dev](https://teachwright.dev/install#teacher-kit)에도 있습니다.

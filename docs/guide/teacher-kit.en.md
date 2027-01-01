# Moving over from teacher-kit

[한국어](teacher-kit.md) · **English**

This guide takes you from teacher-kit to Teachwright 1.2.0, from start to finish. The menu names, call words and pictures are in Korean, because that is what you see on screen.

## Contents

- [Who this guide is for](#who-this-guide-is-for)
- [1. Check where you installed it](#1-check-where-you-installed-it)
- [2. Move over on Claude web and the desktop app](#2-move-over-on-claude-web-and-the-desktop-app)
- [3. Move over in Claude Code](#3-move-over-in-claude-code)
- [4. Check that the move worked](#4-check-that-the-move-worked)
- [5. If you get stuck](#5-if-you-get-stuck)
- [6. Go back to teacher-kit](#6-go-back-to-teacher-kit)
- [7. What stays the same and what changed](#7-what-stays-the-same-and-what-changed)

## Who this guide is for

This guide is for teachers who installed teacher-kit ([AKAZ01/claude-teacher](https://github.com/AKAZ01/claude-teacher)) on Claude web, in the Claude desktop app or in Claude Code. If you are installing for the first time, see the [5-minute install guide (in Korean)](quick-start.md).

teacher-kit is an earlier set of teacher skills for Claude by the same author. Its last version is 0.6.1. Teachwright continues from it. All 10 skills are included **under the same names**, plus the curriculum tools and ways to use them in other apps such as ChatGPT and Codex. New features and fixes go into Teachwright.

## 1. Check where you installed it

| Where you use it | How to check | If teacher-kit is there |
|---|---|---|
| Claude web · desktop app | Settings (설정) → **Skills** | You see skill names from the table below, such as `lesson-plan` and `worksheet` |
| Claude Code | Type `claude plugin list` in a terminal | You see `teacher-kit@claude-teacher` |

- If you installed it in both places, follow both section 2 and section 3.
- The new skills have the same names, so on the web the name alone doesn't tell you which version you have. Use the table in [section 4](#4-check-that-the-move-worked).

## 2. Move over on Claude web and the desktop app

> **Not yet tested**: we have not yet tried replacing a teacher-kit skill with a Teachwright skill through "교체" (Replace). Menu names may differ if the screen changes.

### 2-1. Download the skill files

1. Open the [Teachwright 1.2.0 release](https://github.com/teachwright/teachwright/releases/tag/v1.2.0). You don't need to sign in to GitHub.
2. Scroll down to the **Assets** list. If it is folded, select it to open it.
3. Download the zips for **the skills you were using** from the table below. **Don't unzip them.**

| File | What it does | Call word |
|---|---|---|
| `unit-design.zip` | Unit design | `단원:` |
| `lesson-plan.zip` | Lesson plans, and setting up your teacher profile | `지도안:` |
| `class-slides.zip` | Lesson slides | `PPT:` |
| `worksheet.zip` | Worksheets and activity sheets | `학습지:` |
| `rubric.zip` | Performance assessment rubrics | `수행평가:` |
| `assessment-items.zip` | Test and assessment items | `문항:` |
| `course-plan.zip` | Course progress and assessment plan | `교과진도:` |
| `subject-record.zip` | Subject record (세특) | `세특:` |
| `activity-record.zip` | Activity record (창체) | `창체:` |
| `behavior-record.zip` | Behavior record (행특) | `행특:` |

Packages that start with `teachwright-` are for other apps, and `Source code` is the source for developers. Don't download them.

![The Assets list on the release page: files to download and files to skip (a screen from the teacher-kit days)](images/install-1-release.png)

> The picture is from the teacher-kit days. It doesn't show `unit-design.zip` or `course-plan.zip`, and the packages to skip had different names. Use the table above for the files to download.

### 2-2. Upload each zip with "교체" (Replace)

1. In Settings (설정) → **Skills**, select the **① name** of the skill to open its page.
2. Select **② ⋯** at the top right, then **③ 교체 (Replace)**.
3. Choose the new zip with **the same name**. For example, upload `class-slides.zip` to the `class-slides` skill.
4. Repeat for each skill you were using.

![Skills > skill name > ⋯ > 교체 (Replace)](images/install-4-replace.png)

If you **add** it as a new skill instead, you may end up with two skills of the same name. Use Replace for skills you already have. Use [+ 추가 (Add) (in Korean)](install.md#1-3-skills-메뉴에서-올리기) only for skills you didn't have before.

### 2-3. Connect the curriculum tools (optional)

These tools find achievement standards with the original text and its source. teacher-kit didn't have them, so you connect them separately. Add this address as a custom connector, without signing in. For details, see [section 1-6 of Install and update (in Korean)](install.md#1-6-교육과정-도구-붙이기-선택).

```
https://mcp.teachwright.dev/mcp
```

## 3. Move over in Claude Code

Type these lines in a terminal, one at a time and in order.

```
claude plugin uninstall teacher-kit@claude-teacher
claude plugin marketplace remove claude-teacher
claude plugin marketplace add teachwright/teachwright
claude plugin install teachwright@teachwright
```

1. The first line removes the old plugin.
2. The second line removes the place the old plugin came from (its marketplace).
3. The third line adds the place Teachwright comes from.
4. The fourth line installs Teachwright. When it finishes, restart Claude Code.

This brings in the 10 skills and the curriculum tools together. You don't need to connect the tools separately.

**Confirmed (2026-12-27, Claude Code 2.1.358, temporary settings)**: we moved from teacher-kit 0.6.1 to Teachwright 1.1.0. The old plugin was gone from the list, the 10 skills appeared once each, and the curriculum tools were connected.

## 4. Check that the move worked

### Claude Code

```
claude plugin list
claude plugin details teachwright@teachwright
claude mcp list
```

- First line: you should see `teachwright@teachwright` with `Version: 1.2.0`, and no `teacher-kit@claude-teacher`.
- Second line: the 10 skill names appear next to `Skills (10)`.
- Third line: the `https://mcp.teachwright.dev/mcp` line says `Connected`.

### Claude web · desktop app

In Settings (설정) → **Skills**, select a skill name to see its description (설명). The skill names are the same, but the descriptions start differently. The text below compares the descriptions inside the zip files of the two versions. The screen after the move is not yet tested.

| Skill | teacher-kit 0.6.1 | Teachwright 1.2.0 |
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

### In any app

Open a new chat and type one line. If the skill asks for the school level or lesson number, or starts making a lesson plan, it works. (The line asks for a Grade 5 social studies lesson plan on the location of Korea's territory, lesson 1.)

```
지도안: 초5 사회 국토의 위치 1차시
```

## 5. If you get stuck

### I see two of every skill

- **Claude Code**: both plugins are installed. The 10 skill names appear twice, 20 in all. Remove the old one with these two lines and restart. This also works if you installed Teachwright first (confirmed, 2026-12-27).

  ```
  claude plugin uninstall teacher-kit@claude-teacher
  claude plugin marketplace remove claude-teacher
  ```

- **Claude web · desktop app**: you may have used Add instead of Replace. Find the old skill with the table in section 4, then remove only that one with **⋯ → 제거 (Remove)** on its page (not yet tested). If you would rather not remove it, turn off the switch to the right of the skill name.

### I can't find "교체" (Replace)

- It is not in the skill list. **Select the skill name to open its page**, then look inside **⋯** at the top right.
- If it still isn't there, you can save the old skill with **다운로드 (Download)** in the same menu, **제거 (Remove)** it, and upload the new zip with **+ 추가 (Add) → Skill 업로드 (Upload skill)** (not yet tested).
- If you can't see the Skills menu, type "Skills" in the search box of the settings window.

### I get an error when uploading

Check that you didn't unzip the file and that its name is a skill name, such as `lesson-plan.zip`. For other causes, see the [FAQ (in Korean)](faq.md#업로드가-안-돼요).

### Claude Code says "not found"

- `Plugin … not found in installed plugins`: that plugin is not installed. Check the name with `claude plugin list`. If it isn't in the list, go on to the next line.
- `Marketplace … not found`: it has already been removed. Go on to the next line.
- If teacher-kit is in the list but can't be removed, look at its `Scope`. If it is `project` or `local`, add `--scope project` or `--scope local` to the end of the first line (not yet tested).

If it still doesn't work, tell us on the [issues page](https://github.com/teachwright/teachwright/issues). Don't include student information.

## 6. Go back to teacher-kit

You can still get teacher-kit 0.6.1. It won't receive new features or fixes.

### Claude Code

```
claude plugin uninstall teachwright@teachwright
claude plugin marketplace remove teachwright
claude plugin marketplace add AKAZ01/claude-teacher
claude plugin install teacher-kit@claude-teacher
```

When it finishes, restart Claude Code. The curriculum tools that came with Teachwright are removed too.

**Confirmed (2026-12-27, Claude Code 2.1.358, temporary settings)**: only the 10 skills of teacher-kit 0.6.1 were left.

### Claude web · desktop app (not yet tested)

1. Download the zips for the skills you want to go back to from the [teacher-kit 0.6.1 release](https://github.com/AKAZ01/claude-teacher/releases/tag/v0.6.1). The file names are the same as in the table in section 2.
2. Follow the steps in [2-2](#2-2-upload-each-zip-with-교체-replace) and upload each zip to the skill with the same name with Replace.
3. If you connected the curriculum tools, disconnect them under Connectors.

## 7. What stays the same and what changed

### What stays the same

- **[교사 프로필] (teacher profile) block**: the format is the same. Keep using the one you saved in your project instructions or personal settings.
- **Call words**: `지도안:` (lesson plan), `학습지:` (worksheet), `생기부:` (student record) and the others are unchanged.
- **Files you already made**: keep using your Hangul and PowerPoint files.
- **The "teacher-kit 수업 디자인" (lesson design) saved in your account**: it is used as before instead of being created again.

### What changed

- **Curriculum tools**: teacher-kit didn't have these. When you use the tools, what you ask is sent to the Teachwright server. Don't include student information ([privacy guide, in Korean](privacy.md)).
- **Answer check**: the Claude Code plugin checks that the final answer matches the finished version its tools made ([section 2 of Install and update, in Korean](install.md#2-claude-code-플러그인)).
- **Apps you can use**: there are also ways to use it in ChatGPT, Codex, Gemini and Antigravity. What works differs by app, so see [Install and update (in Korean)](install.md).
- For changes to each skill, see the [changelog (in Korean)](../../CHANGELOG.md).

### License

| | teacher-kit 0.6.1 | Teachwright |
|---|---|---|
| Code and skills | CC BY-NC 4.0. Non-commercial use with attribution. Commercial use needs permission | MIT. Commercial use is allowed if you keep the copyright and permission notice |
| Curriculum data | | Terms differ by source |

For the full terms, see [LICENSE](../../LICENSE) and [NOTICE (in Korean)](../../NOTICE.md).

---

A shorter version of these steps is also on [teachwright.dev](https://teachwright.dev/en/install#teacher-kit).

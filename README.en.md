<!-- Generated from README.md and packages/website/src/en by "npm run guide:sync -w packages/website". Do not edit by hand. -->
<p align="center">
  <img src="docs/assets/readme/logo.svg" width="88" height="88" alt="Teachwright logo">
</p>

<h1 align="center">Teachwright</h1>

<p align="center">
  <a href="README.md">한국어</a> &nbsp;·&nbsp; <b>English</b>
</p>

<h3 align="center">Built for Korean school teachers</h3>

<p align="center">
  An open-source toolkit that brings the curriculum MCP server and teacher skills to AI agents such as Claude, ChatGPT, Gemini and Codex, and makes them work the same way in each. The files it makes and the detailed guides are in Korean. <a href="#korean-school-terms">Korean school terms explained</a>
</p>

<p align="center">
  <a href="#installation"><b>Installation</b></a> &nbsp;·&nbsp;
  <a href="docs/guide/call-skills.en.md"><b>How to call a skill</b></a> &nbsp;·&nbsp;
  <a href="docs/gallery/README.md"><b>Template gallery (in Korean)</b></a> &nbsp;·&nbsp;
  <a href="#documentation"><b>Documentation</b></a> &nbsp;·&nbsp;
  <a href="#curriculum-mcp"><b>MCP</b></a>
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/code-MIT-2f5bd3" alt="Code license MIT"></a>
  <a href="NOTICE.md"><img src="https://img.shields.io/badge/data-CC%20BY%204.0-2f5bd3" alt="Data license CC BY 4.0"></a>
  <a href="https://github.com/teachwright/teachwright/actions/workflows/test.yml"><img src="https://github.com/teachwright/teachwright/actions/workflows/test.yml/badge.svg?branch=main" alt="Test (CI) status"></a>
  <img src="https://img.shields.io/badge/release-v1.2.1-e07a2f" alt="Release v1.2.1">
</p>

<br>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/readme/showcase-dark.webp">
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/readme/showcase-light.webp">
  <img src="docs/assets/readme/showcase-light.webp" width="100%" alt="3 sets of lesson slides and 4 worksheets made for the same lesson (Grade 8 science, photosynthesis)">
</picture>

<p align="center"><sub>3 sets of lesson slides and 4 worksheets made for the same lesson (Grade 8 science, photosynthesis). See the <a href="docs/gallery/README.md">template gallery (in Korean)</a> for more.</sub></p>

<br>

> Open-source curriculum MCP server and teacher skills that work across AI agents (Claude, Codex, and any agent supporting MCP or Agent Skills). Korea is the first country pack.

- Status: v1.2.1 ([release notes, in Korean](https://github.com/teachwright/teachwright/releases/tag/v1.2.1))
- If you used teacher-kit: [moving over from teacher-kit](docs/guide/teacher-kit.en.md) · [see it on the site](https://teachwright.dev/en/install#teacher-kit)
- License: code MIT, curriculum data CC BY 4.0 (`NOTICE.md`)

## Korean school terms

Teachwright is built for Korean school teachers and follows Korea's national curriculum. The files and texts the skills make, the call words and example prompts, and the detailed guides are in Korean. The tools answer with the original Korean curriculum text.

- **2022 Revised National Curriculum (2022 개정 교육과정)**: the national curriculum set by the Korean Ministry of Education for elementary, middle and high schools.
- **Achievement standards (성취기준)**: statements in the national curriculum of what students should learn and be able to do. Each has a code, such as [9과12-01].
- **Achievement levels (성취수준)**: descriptions of how well a student has met a standard, for example from A to E.
- **Hangul files (한글, hwpx)**: documents for Hangul, the Korean word processor by Hancom that Korean schools use for official documents. In this guide, “Hangul” means this program.
- **Subject record (세특)**: the notes a subject teacher writes on each student's abilities and learning in class, part of the official school record.
- **Activity record (창체)**: the notes on creative experiential activities, such as clubs and career activities, in the school record.
- **Behavior record (행특)**: the homeroom teacher's overall comments on a student's behavior and growth in the school record.

We tested the web apps with a Korean interface. When a Korean menu name comes first, as in “맞춤설정 (Customize)”, the English in parentheses is our translation and your screen may show a different name. The website is also available in English: [teachwright.dev/en](https://teachwright.dev/en) and the [install guide](https://teachwright.dev/en/install).

## What it does

<table>
  <tr>
    <td width="50%" valign="top"><b>Curriculum MCP</b><br>Finds and checks achievement standards and achievement levels from the 2022 Revised National Curriculum. Every answer cites the official notice.<br><sub><code>packages/mcp</code> · <code>packages/curriculum</code> · <code>data/kr</code></sub></td>
    <td width="50%" valign="top"><b>Slide engine</b><br>Turns deck JSON into an HTML slide show in one of 990 designs. It runs without the internet.<br><sub><code>packages/slides</code></sub></td>
  </tr>
</table>

**10 teacher skills.** They make Hangul (hwpx) files (lesson slides are .pptx and HTML; the subject, activity and behavior records are text in the chat). <sub>`skills/` · `shared/`</sub>

<table>
  <tr>
    <td width="50%" valign="top"><b>Unit design</b><br><sub>Unit design documents based on backward design · <code>unit-design</code></sub></td>
    <td width="50%" valign="top"><b>Lesson plan</b><br><sub>Short and detailed plans, including plans for open classes · <code>lesson-plan</code></sub></td>
  </tr>
  <tr>
    <td valign="top"><b>Lesson slides</b><br><sub>Lesson slides that move from explanation to checks to practice · <code>class-slides</code></sub></td>
    <td valign="top"><b>Worksheet</b><br><sub>Worksheets and activity sheets in student and teacher versions · <code>worksheet</code></sub></td>
  </tr>
  <tr>
    <td valign="top"><b>Performance assessment rubric</b><br><sub>Scoring criteria for a task · <code>rubric</code></sub></td>
    <td valign="top"><b>Test items</b><br><sub>Items, answers with explanations, and an item information table · <code>assessment-items</code></sub></td>
  </tr>
  <tr>
    <td valign="top"><b>Course progress and assessment plan</b><br><sub>One subject's teaching schedule and assessment plan for one semester · <code>course-plan</code></sub></td>
    <td valign="top"><b>Subject record (세특)</b><br><sub>Writing and revising subject-specific abilities and notes for the student record · <code>subject-record</code></sub></td>
  </tr>
  <tr>
    <td valign="top"><b>Activity record (창체)</b><br><sub>Writing and revising notes on creative experiential activities for the student record · <code>activity-record</code></sub></td>
    <td valign="top"><b>Behavior record (행특)</b><br><sub>Writing and revising behavioral characteristics and overall comments for the student record · <code>behavior-record</code></sub></td>
  </tr>
</table>

**Pick the skill first.** If you only ask briefly, the AI may skip the skill. See [How to call a skill](docs/guide/call-skills.en.md) for the steps in each app and requests to copy.

### Sample exam paper

School exam questions are written in the style of the CSAT (수능, Korea's college entrance exam), with source materials and pictures. The paper itself keeps the look of a standard Korean school exam paper (원안지).

<table>
  <tr>
    <td width="50%"><img src="docs/assets/readme/exam-1.webp" width="100%" alt="Sample exam paper, page 1: under the school exam header table, questions with a lecture scene, a letter, and a guide with a bulletin board"></td>
    <td width="50%"><img src="docs/assets/readme/exam-2.webp" width="100%" alt="Sample exam paper, page 2: questions with a discussion in front of a chalkboard, a newspaper, a table, and a dialogue between two students"></td>
  </tr>
</table>

<p align="center"><sub>Pages 1 and 2 of a sample 13-question Integrated Social Studies exam, exported from Hangul 2014. The questions are in Korean.</sub></p>

- **13 material frames.** Materials are set in these shapes: chalkboard, electronic board, projector screen, newspaper, poster, letter, notice, report, search page, phone, bulletin board, cards and book.
- **Scenes and 155 pictures.** Explanation, discussion and lecture scenes come with speech bubbles. The pictures include teachers, students, historical figures, lab equipment and props.
- **Asks for the difficulty first.** Before making a school exam, it asks you to choose easy, medium, hard, or your own setting.
- **Edit directly in Hangul.** When you edit the text, the boxes and speech bubbles grow with it.
- **No repeats within one exam.** If the same person, scene or frame appears twice, no exam file is made and the question numbers are reported. Those questions are then changed and the exam is made again.

The pictures and frames work in apps that can run scripts. We made an exam in Claude Code, then opened and edited it in Hangul 2014. Other apps and other versions of Hangul are not yet tested. The Gemini web app and exam papers made with the curriculum tools don't have them yet.

### Sample student record

It writes new subject, activity and behavior records, and also revises drafts you have already written. It uses only the facts the teacher provides.

- **Revising a draft.** Paste your text and ask for it to be polished. The facts stay the same and only the sentences are revised.
- **Closing the behavior record.** It brings several scenes together and ends by saying what kind of student this is, without repeating what was already said.
- **Evidence and a table of changes.** It shows the phrases that support each evaluative remark, and lists every change, even wording-only ones, and why in a table.
- **Joint courses stay as written.** It does not edit what you wrote about joint courses between schools (공동교육과정) or learning outside school. If something may need fixing, it only tells you.

**Before**

> A calm and thoughtful student who, when opinions split in class discussions, listens to both sides to the end and writes what they have in common in a corner of the board, and who has a warm heart, drawing a room-change timetable for a friend who had transferred in and walking with them for the first week. When a science experiment turns out differently from what was expected, tries again changing one condition at a time, and records the changed conditions in a table in the lab notebook. When the lettuce in the class garden wilted, suggested moving the watering time to the morning and made a new duty roster, and came in once a week during the vacation to look after the garden.

**After**

> When opinions split in class discussions, calmly listens to both sides to the end and writes what they have in common in a corner of the board. Showed a warm heart by drawing a room-change timetable for a friend and walking with them for the first week. When a science experiment turns out differently from what was expected, repeats it changing one condition at a time and records the changed conditions in a table in the lab notebook. When the lettuce in the class garden wilted, proposed moving the watering time to the morning and made a new duty roster. Came in once a week during the vacation to look after the garden. A thoughtful student who looks carefully at the surroundings, finds what needs to be done and does it.

**What changed**

| Draft | Revised text | Reason |
|---|---|---|
| listens to both sides to the end | calmly listens to both sides to the end | Puts the calm attitude into the discussion scene |
| tries again changing one condition at a time | repeats the experiment changing one condition at a time | Makes the repeated action clear |
| suggested moving it to the morning | proposed moving it to the morning | Makes the student's proposal clear |
| for (words describing another student) | for a friend | Removes words that reveal the friend's background |
| A calm and thoughtful student who | (moved to another place) | Wording only |
| and writes … , and | and writes … . | Wording only |
| walking with them, among other things | walking with them | Wording only |
| has (a warm heart) | showed (a warm heart) | Found by the tool. Please check that the meaning is the same |
| made …, and | made … . | Wording only |
| (none) | A thoughtful student who looks carefully at the surroundings, finds what needs to be done and does it | Found by the tool. Please check that the added text is right |

A made-up student's draft, revised in Codex with the behavior record skill (2027-01-01). It went from 264 to 282 characters (638 to 684 bytes). The table comes from checking the same text again with the 1.2.1 tool. The skill writes in Korean. This is an English translation. The revised text is still a draft. Check that it matches what you saw, and edit it before you enter it.

## Installation

<!-- install-guide:start -->
**What works in my app?**

| App | Data tools | Skills | Hangul files |
|---|:---:|:---:|:---:|
| Claude web | O | O | O |
| Claude desktop app | O | O | O |
| Claude Code | O | O | O |
| ChatGPT web | O | O | O |
| ChatGPT desktop app | O | O | O |
| Codex | O | O | O |
| Gemini web | O | O | O |
| Gemini desktop app | O | O | O |
| Antigravity | O | O | O |

O Yes

- In Gemini, course plans and unit designs come out as text and tables instead of Hangul files.
- **ChatGPT web**: pick the skill first. Type `@` and a skill name (for example `@behavior`), pick it from the list, then make your request. If you do not pick it, ChatGPT may skip the skill. Skills do not run properly with “Instant”. We tested 3 of the 10 skills.
- **Hangul files in Claude, ChatGPT and Gemini on the web**: connect the data tools and you get the file as a link.
- **Gemini**: call the tools first, then ask. In a new chat, type `@` and a skill name (for example `@rubric`) and pick the skill from the list. Then type `@Teach`, pick **Teachwright**, and make your request. If you skip this, you may get an empty file or wrong achievement standards.
- **Gemini desktop app**: checked with a lesson plan and a scoring rubric.

**Pick the skill first.** See [How to call a skill](docs/guide/call-skills.en.md) for the steps in each app and requests to copy.

**Which app do you use?** Select an app name to go to its install steps in the [teachwright.dev install guide](https://teachwright.dev/en/install). Every app follows the same layout: **What you need → Install steps (with copy buttons) → Check that it works → Common problems**.

| Your app | How to install |
|---|---|
| [Claude](https://teachwright.dev/en/install#claude-web) · claude.ai web · desktop app | Upload skill zips under Skills in settings · Add the data tools address as a connector |
| [ChatGPT](https://teachwright.dev/en/install#chatgpt) · Web (chatgpt.com) | Paste the data tools address in settings · (Optional) Upload skill zips |
| [ChatGPT](https://teachwright.dev/en/install#chatgpt-desktop) · Desktop app (Windows · macOS) | Connect the data tools on the web, then use them in the app |
| [Gemini](https://teachwright.dev/en/install#gemini) · Web (gemini.google.com) | Add the address as a connector + upload the lighter skill zips |
| [Claude Code](https://teachwright.dev/en/install#claude-code) · Terminal | Install the plugin with two commands |
| [Codex](https://teachwright.dev/en/install#codex) · Terminal (Codex CLI) | Install the plugin with two commands |
| [Antigravity](https://teachwright.dev/en/install#antigravity) · Terminal (agy CLI) | Unzip and install the folder as a plugin |

Downloads are on the [v1.2.1 release](https://github.com/teachwright/teachwright/releases/tag/v1.2.1) page.

<details>
<summary><b>Update and remove</b></summary>

| App | Update | Remove |
|---|---|---|
| Claude | Download the new zip and upload the zip with the same name at **Settings (설정) → Skills → skill name → ⋯ → 교체 (Replace)**. | Turn off the switch in the **Skills** list to stop using a skill. We have not tested the menu that removes it completely. (Not yet tested) |
| ChatGPT | The data tools are updated on the server. When new tools are added (for example, Hangul files for worksheets, scoring rubrics, lesson plans and test papers on 2026-12-13), select **Settings (설정) → Plugins (플러그인) → Teachwright → 도구 새로 고침 (Refresh tools)** once to see them. | Remove Teachwright from the plugin list. (Not yet tested) |
| ChatGPT | The data tools are updated on the server. The help pages don't say whether you need to do anything in the desktop app. (Not yet tested) | The help pages don't describe how to remove the connection in the desktop app. (Not yet tested) |
| Gemini | Skills: upload the new zip with **기능 바꾸기 (replace)** in the skill card menu. You do not need to delete the old one. (Tested 2027-01-01)<br>Data tools: nothing to do. They are updated on the server. | Skills: delete them from the card menu at **맞춤설정 (Customize) → Skills (스킬)**. (Tested 2026-12-12)<br>Data tools: remove the custom app at **맞춤설정 (Customize) → 커넥터 (Connectors)**. (Not yet tested) |
| Claude Code | Run `claude plugin marketplace update teachwright`, then `claude plugin update teachwright@teachwright`, and restart. (Tested 2027-01-01) | In a terminal, run `claude plugin uninstall teachwright@teachwright`. (Tested 2026-12-26) |
| Codex | Run `codex plugin marketplace upgrade` and open a new session. (Tested 2027-01-01) | First run `codex plugin remove teachwright@teachwright`, then `codex plugin marketplace remove teachwright`. If you connected the data tools separately, also run `codex mcp remove teachwright`. If you run only the second command, the plugin files and settings remain. (Tested 2026-12-26) |
| Antigravity | Unzip the new zip and run the same `agy plugin install` again. (Tested 2026-12-26) | `agy plugin uninstall teachwright` (Tested 2026-12-10) |

</details>
<!-- install-guide:end -->

The shortest way (if you use developer tools):

```text
# Connect the curriculum data tools to a web app (ChatGPT, Gemini): enter this address as a connector
https://mcp.teachwright.dev/mcp

# Install the 10 skills and the data tools in Claude Code
claude plugin marketplace add teachwright/teachwright
claude plugin install teachwright@teachwright
```

For step-by-step records with pictures and other routes, such as the Codex skills folder and the local server, see [Install and update (in Korean)](docs/guide/install.md).

## Curriculum MCP

This MCP server gives AI the original text of the 2022 Revised National Curriculum as tools, so that it doesn't make up achievement standards. It is read-only, every answer carries its source (official notice number, data source, license), and it says so when something isn't in the data.

### Connecting

```text
https://mcp.teachwright.dev/mcp
```

This is a remote address that needs no authentication. Only the place where you enter it differs by app.

| App | How to connect | Checked |
|---|---|---|
| Claude (web · desktop app) | In settings, add the address as a custom connector under Connectors | Confirmed on the web and in the desktop app (2026-12-26) |
| Claude Code | Connected when you install the plugin. Check with `/mcp` | Connection confirmed (2026-12-26) |
| ChatGPT (web) | **Plugins (플러그인) → Add (추가) → Add custom MCP server (사용자 지정 MCP 서버 추가)**, authentication **없음 (None)** | Confirmed (2026-12-10; Hangul file tools 2026-12-13) |
| ChatGPT (desktop app) | Connect on the web first, then use it in the app | Finding achievement standards and making a Hangul lesson plan file confirmed (2026-12-26) |
| Gemini web | **맞춤설정 (Customize) → 커넥터 (Connectors) → + 맞춤 (Custom)**. **Call the tools first, then ask.** If you uploaded skills, pick a skill with `@`, then pick Teachwright with `@Teach`. If you skip this, Gemini may make the Hangul file itself and give you an empty file | Hangul files confirmed for worksheets, lesson plans, scoring rubrics and test papers on the web, and for lesson plans and scoring rubrics in the desktop app (2026-12-26) |
| Codex | Connected when you install the plugin | 16 tools confirmed (2026-12-26) |

<details>
<summary><b>Connect with a local server</b> (Claude Code and Codex, tested 2026-12-10)</summary>

<br>

Get the repository, run `npm install && npm run build`, and replace `/absolute/path` with the location of the repository.

```bash
# Claude Code
claude mcp add --transport stdio --scope user teachwright -- node /absolute/path/packages/mcp/dist/cli.js

# Codex
codex mcp add teachwright -- node /absolute/path/packages/mcp/dist/cli.js
```

</details>

Menu names can differ by app version and plan. For step-by-step pictures, updating and removing, see [Install and update (in Korean)](docs/guide/install.md). For local server settings, see [MCP connection settings (in Korean)](packages/mcp/README.md).

### How to call the tools

<!-- call-words:start -->
Start your message with one of these Korean call words and the right tool is called. If you installed the skills, they answer first for 학습지 (worksheet), 수행평가 (performance assessment), 지도안 (lesson plan) and 문항 (test items).

| Call word | Example | Result |
|---|---|---|
| `성취기준:` (Standard) | 성취기준: 중2 과학 광합성 (Grade 8 science, photosynthesis) | Standard codes, original text and source |
| `성취수준:` (Achievement level) | 성취수준: [9과12-01] (Achievement levels for this standard) | Statements for each level (A–E) and source |
| `점검:` (Check) | 점검: (paste the text of a lesson plan or assessment plan) | Wrong codes and places where the wording differs from the original |
| `학습지:` (Worksheet) | 학습지: 중2 과학 광합성 1차시 (Grade 8 science, photosynthesis, lesson 1) | Link to a Hangul worksheet file |
| `수행평가:` (Performance assessment) | 수행평가: 중2 과학 광합성 탐구 보고서 (Grade 8 science, photosynthesis inquiry report) | Link to a Hangul scoring rubric file |
| `지도안:` (Lesson plan) | 지도안: 중2 과학 광합성 1차시 (Grade 8 science, photosynthesis, lesson 1) | Link to a Hangul lesson plan file |
| `문항:` (Test items) | 문항: 중2 과학 광합성 형성평가 5문항 (Grade 8 science, photosynthesis, 5 formative assessment items) | Links to Hangul files for the test paper and the answers with explanations |

Tested in Claude Code and Codex. Not yet tested in ChatGPT.
<!-- call-words:end -->

### What's in the data

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/readme/data-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/readme/data-light.svg">
  <img src="docs/assets/readme/data-light.svg" width="640" alt="Curriculum MCP data: 5,167 achievement standards (elementary 611, middle 714, high 3,842), 99.9% linked to achievement levels">
</picture>

| Data | Coverage |
|---|---|
| Achievement standards | 5,167 · 327 subjects (elementary 13, middle 24, high 290) · 2,670 standards with commentary |
| Achievement levels | Linked to 5,161 achievement standards (99.9%) · 35,619 level statements · 927 achievement levels by domain |
| Core ideas | 1,133 (statements from the curriculum content tables) |
| Teaching, learning and assessment | “Considerations when applying the achievement standards”, teaching and learning methods, and assessment methods for 268 subjects (original text of the official notice) |
| Prerequisite and follow-up standards | 1,757 links (1,694 within the same subject group, 63 across subjects) · math, science, Korean, English, social studies · rule-based, for reference |

The numbers are counted from `data/kr/2022`. The achievement standards come from Ministry of Education notices and the achievement levels from the Korea Institute for Curriculum and Evaluation (KICE), and they are licensed separately (see [License](#license) below).

### 12 tools

These curriculum tools are in both the local server ([get the repository and build it](#connecting)) and the remote address. The remote address (`https://mcp.teachwright.dev/mcp`) has 4 more tools that make worksheets, scoring rubrics, lesson plans and test papers as Hangul files, 16 in all.

| What it does | Try asking (in Korean) |
|---|---|
| Find achievement standards by keyword<br><sub><code>search_curriculum</code></sub> | "중학교 과학 광합성 성취기준 찾아 줘" (Find the middle school science standards on photosynthesis) |
| See the original text, commentary and core ideas by code<br><sub><code>get_standard</code></sub> | "[9과12-03] 원문과 해설 보여 줘" (Show the original text and commentary) |
| List subjects<br><sub><code>list_subjects</code></sub> | "고등학교 사회 교과 과목 목록 알려 줘" (List the high school social studies subjects) |
| One subject's achievement standards by domain<br><sub><code>get_subject</code></sub> | "중학교 수학 성취기준을 영역별로 정리해 줘" (Organize the middle school math standards by domain) |
| A subject's core ideas<br><sub><code>get_core_ideas</code></sub> | "초등 사회 핵심 아이디어가 뭐야?" (What are the core ideas in elementary social studies?) |
| All the context for a unit design at once<br><sub><code>get_unit_context</code></sub> | "중학교 과학 '식물과 에너지' 단원 설계 자료 모아 줘" (Gather material for designing the middle school science unit “Plants and Energy”) |
| The whole-subject context for a course progress and assessment plan<br><sub><code>get_course_plan_context</code></sub> | "공통수학1 진도·평가 계획에 쓸 자료 정리해 줘" (Organize material for a Common Mathematics 1 teaching and assessment plan) |
| Check whether your text aligns with an achievement standard<br><sub><code>check_alignment</code></sub> | "이 지도안이 [9과12-01]과 맞는지 봐 줘" (Check whether this lesson plan matches the standard) |
| Achievement level statements (A–E)<br><sub><code>get_achievement_levels</code></sub> | "[9과04-03]의 성취수준을 수준별로 보여 줘" (Show the achievement levels for this standard, level by level) |
| Compare the codes and sentences in a document with the original<br><sub><code>check_document</code></sub> | "이 평가계획서에 틀린 성취기준 코드 있어?" (Are there any wrong standard codes in this assessment plan?) |
| Find evidence of achievement levels in activity records (it doesn't assign grades)<br><sub><code>find_level_evidence</code></sub> | "이 관찰 기록이 어느 수준 문장과 가까워?" (Which level statement is this observation record closest to?) |
| Prerequisite and follow-up standards<br><sub><code>find_prerequisites</code></sub> | "[9과04-03]을 배우기 전에 무엇을 배웠어?" (What did students learn before this standard?) |

### Architecture

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/readme/architecture-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/readme/architecture-light.svg">
  <img src="docs/assets/readme/architecture-light.svg" width="640" alt="Architecture: a teacher asks an AI app, the app looks up curriculum data through the remote (mcp.teachwright.dev, Cloudflare Worker) or local curriculum MCP, and the skills use that original text to make hwpx and pptx files">
</picture>

## Choosing a template

You can choose by name from 990 slide designs (108 groups), 25 worksheet frames, 12 color designs and 244 fourth-generation designs. Put the name in your request, as in "디자인은 \"칠판\"으로" (use the “Chalkboard” design) or "틀은 \"개념 정리 노트형\"으로" (use the “Concept notes” frame). If you don't name one, it picks one that fits the subject and topic, then tells you the name it used and 3 other candidates. To see them as pictures, open the [template gallery (in Korean)](docs/gallery/README.md).

## Documentation

| Topic | Documentation |
|---|---|
| First installation | [5-minute install guide](docs/guide/quick-start.md) · [Install and update](docs/guide/install.md) |
| Calling a skill | [How to call a skill](docs/guide/call-skills.en.md) |
| Guide for teachers | [Guide for teachers](docs/guide/README.md) · [How to use](docs/guide/usage.md) |
| Student information | [One-page privacy guide](docs/guide/privacy.md) |
| School forms | [Examples of filling in school forms](docs/examples/school-forms/README.md) |
| MCP connection | [MCP connection settings](packages/mcp/README.md) |
| Tests and research | [Test results by agent](docs/research/agent-compat.md) · [Packaging research](docs/research/agent-packaging.md) |
| Development | [Architecture and design decisions](docs/design.md) · [How to contribute](CONTRIBUTING.md) |

## Principles

- **It shows its sources.** Every time it quotes an achievement standard, it gives the official notice number and the data source.
- **It keeps original text and interpretation apart.** Interpretations made by AI are marked as separate from the original text, and it says whether a teacher has reviewed them.
- **It doesn't handle students' personal information.** If it receives material with real names or contact details, it stops and asks you to remove them.
- **What AI makes is a draft.** Teachers do the review and the final submission.

<details>
<summary><b>Development</b></summary>

<br>

```bash
# Curriculum MCP and slide engine (Node 20 or later; Node 18 or later to run the slide engine)
npm install
npm run build
npm test

# Skills and hwpx scripts (Python 3.11 or later)
pip install -r requirements-dev.txt
python -m pytest -q
python tools/build.py        # Builds the claude.ai zips, the Claude, Codex and Antigravity plugins, the ChatGPT plugin zip, the Gemini web skill zips and the Agent Skills folder under dist/
```

The architecture and design decisions are in [docs/design.md](docs/design.md) and the contribution guide is in [CONTRIBUTING.md](CONTRIBUTING.md) (both in Korean).

</details>

## Origins

Teachwright is a fresh start that combines teacher-kit (teacher skills for Claude) and Teachpod (an HTML slide app) by the same author.

## License

The code is [MIT](LICENSE) and the curriculum data is CC BY 4.0. Neither applies to the achievement level data. See [NOTICE.md](NOTICE.md) (in Korean) for the data sources, this exception, the authors of the picture packs and design files, and the font licenses.

# How to call a skill

[한국어](call-skills.md) · **English**

If you only ask briefly, as in “다듬어 줘” (polish this), the AI may answer directly without using the skill. This happens far less when you **pick the skill first, then make your request**.

The skills work in Korean, so the requests below are in Korean for you to copy. The English next to them tells you what they say.

- [Picking a skill in each app](#picking-a-skill-in-each-app)
- [Requests to copy](#requests-to-copy)
- [Checking that the skill was used](#checking-that-the-skill-was-used)
- [Asking again when it was skipped](#asking-again-when-it-was-skipped)
- [What we have and have not tried](#what-we-have-and-have-not-tried)

Replace student names with `학생A` (Student A) before you ask. A skill stops working if it sees a real name.

## Picking a skill in each app

If you have not added the skills yet, see the [install guide](https://teachwright.dev/en/install) first. Put your own text where the examples say `(초안 붙여 넣기)` (paste your draft).

### Claude (web and desktop app)

1. Open a new chat.
2. Start your message with a call word such as `행특:`.
3. Say what you want and send it.

```
행특 스킬로 이 초안을 다듬어 줘.
(초안 붙여 넣기)
```

Instead of a call word you can name the skill, as in this example: “행특 스킬로” (with the behavior record skill).

### Claude Code

1. Open a new chat.
2. Start with `/teachwright:` and the skill name.
3. Add a space, say what you want and send it.

```
/teachwright:behavior-record 이 초안을 다듬어 줘.
(초안 붙여 넣기)
```

### ChatGPT (web)

1. Open a new chat.
2. In the message box, type `@` and the first part of the skill name, such as `@behavior`.
3. **Click** the skill in the list. Typing the name without clicking does not pick it.
4. Say what you want and send it.

```
이 행특 초안을 다듬어 줘.
(초안 붙여 넣기)
```

Skills do not run properly when the model is set to “Instant”. Choose a setting that thinks longer.

### Codex

1. Open a new chat.
2. Start with `$` and the skill name.
3. Add a space, say what you want and send it.

```
$behavior-record 이 초안을 다듬어 줘.
(초안 붙여 넣기)
```

The official documentation says `/skills` shows a list of skills. We have not tried that list.

### Gemini (web)

1. Open a new chat.
2. In the message box, type `@` and the skill name, such as `@behavior`.
3. **Click** the skill in the list. A similar name may come first, so read the name before you click.
4. If you need a Hangul file or achievement standards, type `@Teach` and pick **Teachwright** too. You do not need it when you only revise a student record.
5. Say what you want and send it.

```
이 행특 초안을 다듬어 줘.
(초안 붙여 넣기)
```

When you ask for a Hangul file, add this at the end: "파일은 직접 만들지 말고 Teachwright 도구로 만들어서 받기 링크를 줘" (do not make the file yourself; use the Teachwright tool and give me the download link).

### Antigravity

1. Open a new chat.
2. Put the skill name in your request.
3. If it asks whether it may run a command, read the command and allow it.

```
행특 스킬로 이 초안을 다듬어 줘.
(초안 붙여 넣기)
```

## Requests to copy

In ChatGPT and Gemini, pick the skill first and then paste the request. In the other apps you can paste it as it is. Change the grade, subject and unit to your own.

### Lessons and assessment

| Task | Skill name | Request |
|---|---|---|
| Unit design | `unit-design` | `단원: 고1 통합사회 인권 단원을 8차시로 설계해 줘` |
| Lesson plan | `lesson-plan` | `지도안: 중2 과학 광합성 1차시, 약안으로 써 줘` |
| Lesson slides | `class-slides` | `PPT: 중2 과학 광합성 1차시 수업 자료 만들어 줘` |
| Worksheet | `worksheet` | `학습지: 중2 과학 광합성 1차시, 빈칸 채우기로 만들어 줘` |
| Test questions | `assessment-items` | `문항: 중2 과학 광합성 형성평가 5문항 내 줘` |
| Performance assessment rubric | `rubric` | `수행평가: 중2 과학 광합성 탐구 보고서 채점 기준표 만들어 줘` |
| Course progress and assessment plan | `course-plan` | `교과진도: 고1 통합사회1 1학기, 학사일정 파일을 올릴게` |

### Student records

| Task | Skill name | Request |
|---|---|---|
| Write a new subject record | `subject-record` | `세특: 고1 통합과학, 아래 학생A 관찰 메모로 써 줘` |
| Revise a subject record draft | `subject-record` | `세특: 아래 초안을 다듬어 줘. 사실은 바꾸지 마` |
| Write a new activity record | `activity-record` | `창체: 고2 자율활동, 아래 학생A 활동 메모로 써 줘` |
| Revise an activity record draft | `activity-record` | `창체: 아래 동아리 초안을 다듬어 줘. 사실은 바꾸지 마` |
| Write a new behavior record | `behavior-record` | `행특: 중3 학생A, 아래 누가기록으로 써 줘` |
| Revise a behavior record draft | `behavior-record` | `행특: 아래 초안을 다듬어 줘. 사실은 바꾸지 마` |

You can write `행발:` instead of `행특:`. Other call words are in the [user guide (in Korean)](usage.md).

## Checking that the skill was used

For **student records**, the skill was used if the answer has these three things.

1. A notice at the top that starts with "AI가 만드는 것은 초안입니다" (what AI makes is a draft).
2. The number of characters and bytes, for example `(282자 / 684바이트, 한도 300자 / 900바이트)`.
3. A **바꾼 곳** (what changed) table, if you asked for a draft to be revised.

If you get only the revised sentences, the skill was skipped or the text was not fully checked. Character counts in Gemini are estimates, so check them again in the NEIS input box.

For **lessons and assessment**, the skill asks for missing details or makes a file. If you get only a long text with no question and no file, the skill was skipped. In Gemini, course plans and unit designs always come out as text and tables.

## Asking again when it was skipped

It is best to open a new chat, pick the skill and ask again. To continue in the same chat, write this.

Student records (open the behavior record skill and start over; show the checked answer as it is, with the notice, the character count and the table of changes):

```
행특 스킬을 열어서 처음부터 다시 해 줘. 점검까지 마친 답을 안내, 글자 수, 바꾼 곳 표와 함께 그대로 보여 줘.
```

Lessons and assessment (open the lesson plan skill and start over; give me a Hangul file):

```
지도안 스킬을 열어서 처음부터 다시 해 줘. 결과는 한글 파일로 줘.
```

Replace `행특` or `지도안` with the skill you want. If it still does not work, see the [FAQ (in Korean)](faq.md#스킬이-불리지-않아요).

## What we have and have not tried

All tests used writing about made-up students.

### Tried

| App | How we called it | Result |
|---|---|---|
| Claude Code | `/teachwright:behavior-record` | Worked 2 out of 2 times (2027-01-01) |
| ChatGPT web | Typed `@behavior` and picked it from the list | Worked 1 out of 1 time (2027-01-01). When we only said “다듬어 줘” without picking it, the skill was skipped (1 time) |
| Codex | `$behavior-record` | Worked 9 out of 9 times (2027-01-01). When we only said “다듬어 줘”, the checked answer came out unchanged only 12 out of 18 times. We tested with the skill folder added |
| Gemini web | Typed `@behavior` and picked it from the list | Worked 1 out of 1 time (2027-01-01) |
| Antigravity | “행특 스킬로 다듬어 줘” | Worked 2 out of 2 times (2027-01-01) |

All of these tests revised a behavior record draft. The other skills are called the same way, but we have not called all ten in every app.

### Not tried yet

- **Claude web and desktop app**: we have not called a student record skill by name. A request starting with `지도안:` worked in the desktop app (2026-12-26).
- **ChatGPT desktop app, Gemini desktop app**: we have not picked a student record skill there.
- **Codex**: we have not tried `$` with the plugin installed, or the `/skills` list. If you see a different name after typing `$`, pick the name in the list.
- **Antigravity**: the official documentation describes calling with `/`, as in `/behavior-record`, but we have not tried it.

App screens and menu names may change.

Sources: [Claude Help](https://support.claude.com/en/articles/12512180) · [Claude Code docs](https://code.claude.com/docs/en/skills) · [ChatGPT and Codex docs](https://learn.chatgpt.com/docs/build-skills) · [Gemini Help](https://support.google.com/gemini/answer/17094296) · [Antigravity docs](https://antigravity.google/docs/skills) · [test records (in Korean)](../research/agent-compat.md)

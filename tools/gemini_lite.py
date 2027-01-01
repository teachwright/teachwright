"""Gemini 웹 앱용 가벼운 스킬 zip (tools/build_agents.py 가 부른다).

Gemini 웹 앱 스킬 업로드 한도 (support.google.com/gemini/answer/18977944, 2026-12-10 확인):
파일 100개 이하, 폴더 100MB 미만, SKILL.md 10MB 미만, zip 으로 올릴 수 있지만 그 안에 든 압축 파일(.zip, .hwpx)은 안 된다.
SKILL.md 는 zip 맨 위에 있어야 한다. .py·.sh·.js 는 올릴 수 있으나 인터넷·외부 API 가 필요하면 막힌다.
실제로 올려 보니(2026-12-12) 스크립트가 든 스킬은 채팅에서 "실행 코드가 포함되어 있어 직접 실행할 수 없다"며
불러오지 못했고, privacy_map.py 는 업로드 때 보안 검사도 통과하지 못했다. 스크립트가 없는 스킬은 잘 불러왔다.

그래서 스킬마다 원본에서 다음을 뺀 가벼운 판을 만든다. 원본 SKILL.md 는 건드리지 않고 zip 안의 SKILL.md 에만 환경 안내를 붙인다.

  1. 올릴 수 없는 형식 (압축 파일·.hwpx·.ps1·글꼴·그림 원본 등)과 1MB 넘는 파일
  2. 이 환경에서 쓸 수 없는 파일 (LITE_ALWAYS_DROP: 스크립트 전부, 근거 사슬 보고서 안내)
  3. 그래도 100개를 넘으면 쓸모가 낮은 순서(LITE_TIERS)로 파일 수가 맞을 때까지 더 뺀다

무엇을 왜 뺐는지는 dist/gemini-web/README.md 에 자동으로 적는다.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from build import _write_zip

GEMINI_MAX_FILES = 100                 # 이하여야 한다 (문서: no more than 100)
LITE_MAX_FILES = GEMINI_MAX_FILES - 1  # 100개 미만으로 만든다 (여유 1개)
GEMINI_MAX_BYTES = 100 * 1024 * 1024
LITE_MAX_FILE_BYTES = 1024 * 1024      # 큰 자산 기준
# 문서가 막는 형식: 압축 파일(.hwpx 와 그림 묶음 .pack 도 zip), 구형 Office, 오디오·비디오, 일부 코드, 그림 원본. 글꼴·ps1 은 쓸 곳이 없어 뺀다
GEMINI_UNSUPPORTED_SUFFIXES = (".hwpx", ".zip", ".pack", ".tar", ".gz", ".7z", ".rar", ".skill", ".ps1",
                               ".woff", ".woff2", ".ttf", ".otf", ".eot", ".ts", ".tsx", ".jsx", ".sql",
                               ".cs", ".kt", ".kts", ".php", ".r", ".rb", ".scala", ".swift",
                               ".doc", ".xls", ".ppt", ".mp3", ".mp4", ".wav", ".pyc",
                               ".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".tif", ".tiff", ".ico")
SKILL_MD = "SKILL.md"
LICENSE_NAME, LICENSE_TXT = "LICENSE", "LICENSE.txt"   # 확장자 없는 파일은 올릴 때 거부될 수 있어 .txt 로 바꾼다

LITE_NOTE_MARK = "Gemini 웹 앱 가벼운 판"   # 환경 안내가 들어갔는지 알아보는 표지
CONNECTOR_NAME = "Teachwright"
# 데이터 도구(커넥터)로 한글 파일을 만들 수 있는 스킬 {스킬: (도구, 만드는 것)}. 도구는 packages/mcp-remote 에 있다
LITE_HWPX_TOOLS = {
    "worksheet": ("make_worksheet_hwpx", "학습지"),
    "rubric": ("make_rubric_hwpx", "채점 기준표"),
    "lesson-plan": ("make_lesson_plan_hwpx", "수업지도안"),
    "assessment-items": ("make_exam_hwpx", "시험지와 정답·해설"),
}
LITE_PICK_TOOL = (
    f"한글 파일을 만들 도구를 부를 수 없습니다. 새 대화의 입력칸에 @Teach를 쳐서 {CONNECTOR_NAME}를 고른 뒤 다시 부탁해 주세요."
)
# 원본에서 "스크립트로만 파일을 만들라"는 지시와 바꿀 말. 네 스킬에 똑같이 한 번씩 있다
LITE_SCRIPT_RULES = (
    (r"the deliverable is (?:the result file|\.hwpx files).*?building the file another way;",
     "the deliverable is the hwpx file made with the `{tool}` tool; if the tool cannot be called or fails, say so and stop;"),
    (r"^\*\*스크립트가 실행되지 않거나 실패하면 다른 방법으로 파일을 만들지 않는다\.\*\*.*$",
     "**`{tool}` 도구를 부를 수 없거나 실패하면 다른 방법으로 파일을 만들지 않는다.** 위 안내 4번대로 답하고 멈춘다."),
    (r"^\*\*답변 순서는 `references/answer-order\.md`를 따른다\.\*\*.*$",
     "**답변 순서는 `references/answer-order.md`를 따르고, 답변은 직접 쓴다.**"),
)
# 평가 문항 6절은 "지시.json 하나로 파일 서너 개를 한 번에" 만드는 스크립트 절차라, 칸 이름도 부르는 횟수도 도구와 다르다.
# 스킬과 도구를 함께 고르면 Gemini 가 답을 만들다 오류로 끝난 적이 있어(2026-12-26, 두 번) 도구에 맞는 절차로 통째로 바꾼다
LITE_SECTIONS = {
    "assessment-items": (r"^## 6\. 파일 만들기$.*?(?=^## 7\. )", """## 6. 파일 만들기

`make_exam_hwpx` 도구를 **두 번 차례로** 부른다. 한 번에 파일 하나만 나온다. 지시 파일(JSON)을 쓰거나 코드를 돌리지 않는다.

1. `part`를 `exam`으로 부른다 (학생용 문제지).
2. 링크를 받은 뒤 같은 `items`를 그대로 넣고 `part`만 `answers`로 바꾸어 부른다 (정답·해설).

- `title`(시험 이름), `subject`(과목), `kind`(형성평가·단원평가는 `quiz`, 정기시험은 `regular`), `unit`(단원)
- `items`의 문항마다 `stem`(문두), `points`(배점). 선택형은 `choices`(번호 없이 글만), `answer`(정답 선지 번호, 첫 선지가 1), `answer_text`(정답 선지의 글 그대로), `explanation`(해설). 서답형은 `choices`를 빼고 `answer`에 모범 답안을 적는다.
- 선택형의 자료 상자는 `box`, <보기>는 `bogi`에 줄마다 하나씩 적는다. 서답형에는 이 두 칸을 쓸 수 없으므로 자료 글을 `stem` 안에 줄을 바꾸어 넣는다. 쓰지 않는 칸은 빈 값으로 채우지 말고 뺀다.
- 도구가 고칠 곳을 알리면 그 칸만 고쳐 다시 부른다.
- 문항정보표는 이 도구로 만들 수 없다. 단원평가·정기시험이면 답에 표로 적는다. 학교 원안지 양식이 필요하면 Claude나 Codex의 Teachwright 스킬에서 만들 수 있다고 알린다.

"""),
}
LITE_TEXT_ONLY = (
    "내용을 표와 글로 답에 내고 교사가 한글에 옮겨 붙이도록 안내한다. "
)
LITE_NO_FILE_NOTE = (
    "이 환경에서는 한글(hwpx) 파일을 만들 수 없다. 아래 지침이 한글·엑셀·파워포인트 파일을 만들라고 해도 파일을 만들려 하지 말고, "
    + LITE_TEXT_ONLY
)
LITE_HEAD = f"> **{LITE_NOTE_MARK}**: 이 판은 Gemini 웹 앱의 스킬 업로드 한도(파일 100개, 100MB, 압축 파일 금지)에 맞춰 줄였다. "
LITE_TAIL = (
    "이 판에는 스크립트가 들어 있지 않다. 아래 지침이 스크립트를 돌리라고 하면 돌린 척하지 말고, 그 스크립트가 보는 규칙"
    "(글자 수·바이트 한도, 메모에 없는 말 금지, 금지 표현 등)을 지침과 참고 자료대로 직접 지키고, "
    "첫 질문은 references/ask-text.md의 \"직접 쓸 때\"를 따라 쓴다. "
    "글자 수·바이트는 정확히 셀 수 없으니 어림값이라고 밝히고 교사가 NEIS 에서 확인하도록 안내한다. "
    "지침이 첫 응답 맨 위에 쓰라는 안내 문구가 있으면 질문 없이 진행할 때도 줄이지 않고 그대로 맨 위에 쓴다. "
    "학생부 글에는 메모에 없는 성품·태도 낱말(성실, 책임감, 태도, 체계적, 논리적, 적극적 등)과 메모에 없는 종합·평가 문장을 "
    "넣지 않는다. 내기 전에 초안의 낱말을 하나씩 메모와 대조해 근거가 없는 말을 뺀다. "
    "교사가 이미 쓴 글을 고칠 때는 그 글이 메모다. 초안의 칭찬은 받치는 장면이 글에 있으면 빼지 말고 알맞은 크기의 말로 살리고, "
    "행사 이름은 초안 그대로 쓴다. '친구들이 그래프를 어려워하자', '부원들이 당황하자'처럼 다음 행동의 까닭이 된 장면은 빼지 않고, "
    "말을 다듬다가 초안에 없던 동작을 더하지 않는다. 고친 답에는 '바꾼 곳' 표(초안, 고친 글, 까닭)를 두고 말만 다듬은 곳까지 모두 적으며, "
    "내기 전에 초안과 고친 글을 문장마다 견주어 표에 빠진 줄을 채운다. 행특은 글 안의 행동에서 읽히는 종합 의견 한 문장으로 맺으며, 이 문장은 위의 금지에 걸리지 않는다. "
    "양식 파일·글꼴과 일부 참고 자료도 이 판에 들어 있지 않다. 지침이 언급한 파일이 없으면 있는 자료만으로 진행하고, "
    "없는 파일의 내용을 지어내지 않는다.\n\n"
)


@dataclass(frozen=True)
class Tier:
    reason: str
    pattern: re.Pattern


# 파일 수와 상관없이 늘 빼는 것. Gemini 채팅은 스크립트가 든 스킬을 불러오지 못한다 (2026-12-12 시험: 세특·행특 거부,
# 스크립트 없는 채점기준표·지도안·문항·단원 설계는 불러옴). 근거 사슬 안내 문서는 그 스크립트로 한글 보고서를 만드는 일이 전부다
LITE_ALWAYS_DROP = (
    Tier("스크립트(Gemini 채팅은 스크립트가 든 스킬을 불러오지 못함)", re.compile(r"^scripts/")),
    Tier("근거 사슬 보고서 안내(한글 보고서를 만드는 스크립트의 안내라 이 환경에서 쓸 수 없음)",
         re.compile(r"^references/evidence-chain\.md$")),
    # 남겨 두었더니(학습지 99개) Gemini 웹이 저장 단계에서 아무 말 없이 저장하지 않았다 (2026-12-12)
    Tier("한글 학습지 생성기가 읽는 틀·디자인 데이터(생성기 스크립트가 빠져 쓸 곳이 없음)",
         re.compile(r"^assets/templates/[^/]+\.json$")),
)

# 100개를 넘을 때만, 앞에서부터 하나씩 더 뺀다 (쓸모가 낮은 것부터)
LITE_TIERS = (
    Tier("교육과정 보조 자료(핵심 아이디어·내용 요소·교수학습 및 평가 원문)",
         re.compile(r"^references/curriculum/(core-ideas|content-elements|teaching-assessment)/")),
)


@dataclass(frozen=True)
class LiteSkill:
    files: dict[str, Path]                   # 가벼운 판에 들어갈 파일 {zip 안 경로: 원본}
    removed: dict[str, list[str]]            # {뺀 이유: [스킬 안 경로]}
    original_count: int


def _unsupported_reason(path: str, source: Path) -> str | None:
    if path.lower().endswith(GEMINI_UNSUPPORTED_SUFFIXES):
        return "Gemini 웹이 받지 않는 형식(압축 파일·한글 양식·글꼴·그림 원본·ps1 등)"
    if source.stat().st_size >= LITE_MAX_FILE_BYTES:
        return "큰 자산(1MB 이상)"
    if "." not in Path(path).name and path != LICENSE_NAME:
        return "확장자 없는 파일"
    return None


def _drop(files: dict[str, Path], removed: dict[str, Path], reason: str, paths, log: dict[str, list[str]]) -> None:
    for path in sorted(paths):
        if path in files:
            removed[path] = files.pop(path)
            log.setdefault(reason, []).append(path)


def make_lite(files: dict[str, Path]) -> LiteSkill:
    """원본 파일 목록에서 Gemini 웹 가벼운 판 파일 목록을 만든다."""
    kept = dict(files)
    removed: dict[str, Path] = {}
    log: dict[str, list[str]] = {}
    for path, source in sorted(files.items()):
        reason = _unsupported_reason(path, source)
        if reason and path != SKILL_MD:
            _drop(kept, removed, reason, [path], log)
    for tier in LITE_ALWAYS_DROP:
        _drop(kept, removed, tier.reason, [p for p in kept if tier.pattern.match(p)], log)
    for tier in LITE_TIERS:
        if len(kept) <= LITE_MAX_FILES:
            break
        _drop(kept, removed, tier.reason, [p for p in kept if tier.pattern.match(p)], log)
    renamed = {(LICENSE_TXT if path == LICENSE_NAME else path): source for path, source in kept.items()}
    return LiteSkill(renamed, log, len(files))


# 스킬 하나에만 더하는 안내. 도구에 넘기는 값과 답에서 물을 것
LITE_EXTRA = {
    "rubric": (
        "만점은 교사가 말한 점수를 그대로 쓰고, 말하지 않으면 30점으로 만든 뒤 답에서 \"만점을 30점으로 만들었습니다. 30점이 맞나요?\"라고 묻는다"
        "(점수를 쓰지 않는 초등 표는 단계 이름만). 평가 척도는 도구가 실제로 나올 수 있는 합을 모두 적으므로 `scale`은 학교가 정한 척도가 있을 때만 넣고, "
        "답에도 구간(\"30~25\")으로 묶어 쓰지 않는다. 도구가 \"확인 필요\"로 준 말은 답에 옮긴다.\n>\n> "
    ),
}


def lite_note(name: str) -> str:
    """스킬 이름에 맞는 환경 안내. 데이터 도구로 한글 파일을 만들 수 있는 스킬은 그 도구를 부르게 한다."""
    if name not in LITE_HWPX_TOOLS:
        return LITE_HEAD + LITE_NO_FILE_NOTE + LITE_TAIL
    tool, what = LITE_HWPX_TOOLS[name]
    file_note = (
        "스크립트는 들어 있지 않다. **아래 지침보다 이 네 가지를 먼저 지킨다.**\n"
        f"> 1. 한글(hwpx) 파일은 \"{CONNECTOR_NAME}\" 커넥터의 `{tool}` 도구로만 만든다. 코드를 짜서 hwpx를 직접 만들지 않는다.\n"
        f"> 2. 먼저 `search_curriculum` 도구를 불러 성취기준 원문을 찾는다. 코드와 문장은 도구가 준 글자 그대로 쓰고, 기억으로 쓰거나 줄이거나 바꾸지 않는다.\n"
        f"> 3. 내용을 다 정했으면 `{tool}` 도구를 불러 {what} 한글 파일을 만들고, 도구가 준 받기 링크를 그대로 답에 넣는다. 받지 못한 링크를 지어내지 않는다.\n"
        "> 4. 두 도구 가운데 하나라도 부를 수 없거나 실패하면, 성취기준이나 결과물을 기억으로 쓰지 말고 다음처럼만 답하고 멈춘다: "
        f"\"{LITE_PICK_TOOL}\" 교사가 글만 원한다고 하면 그때 표와 글로 쓰되, 성취기준은 references/curriculum/ 파일의 원문을 그대로 옮기고 "
        "찾지 못하면 [확인 필요]로 둔다.\n>\n> "
    )
    return LITE_HEAD + file_note + LITE_EXTRA.get(name, "") + LITE_TAIL


def _replace_script_rules(name: str, body: str) -> str:
    """파일을 스크립트로만 만들라는 원본 지시를 데이터 도구 지시로 바꾼다. 남겨 두면 도구를 부르지 않고 멈춘다 (2026-12-26 시험)."""
    tool, _ = LITE_HWPX_TOOLS[name]
    for pattern, replacement in LITE_SCRIPT_RULES:
        body, count = re.subn(pattern, lambda _: replacement.format(tool=tool), body, flags=re.M)
        if count != 1:
            raise ValueError(f"{name}: 가벼운 판에서 바꿀 지시를 {count}번 찾음 (한 번이어야 함): {pattern}")
    if name in LITE_SECTIONS:
        pattern, section = LITE_SECTIONS[name]
        body, count = re.subn(pattern, lambda _: section, body, flags=re.M | re.S)
        if count != 1:
            raise ValueError(f"{name}: 가벼운 판에서 바꿀 절을 {count}번 찾음 (한 번이어야 함): {pattern}")
    return body


def lite_skill_md(name: str, text: str) -> str:
    """원본 SKILL.md 의 frontmatter 는 그대로 두고, 그 바로 뒤(본문 맨 앞)에 환경 안내를 붙인다."""
    lines = text.lstrip("\ufeff").splitlines(keepends=True)
    end = next(i for i, line in enumerate(lines[1:], 1) if line.strip() == "---")
    body = "".join(lines[end + 1:])
    if name in LITE_HWPX_TOOLS:
        body = _replace_script_rules(name, body)
    return "".join([*lines[:end + 1], "\n", lite_note(name), body])


def lite_errors(name: str, lite: LiteSkill) -> list[str]:
    """한도를 지키는지 본다 (못 지키면 빌드를 멈춘다)."""
    errors: list[str] = []
    if len(lite.files) > LITE_MAX_FILES:
        errors.append(f"{name}: Gemini 웹 가벼운 판이 파일 {len(lite.files)}개 (한도 {LITE_MAX_FILES}개 이하: Gemini 업로드 한도 {GEMINI_MAX_FILES}개에서 여유 1개). 줄일 단계(LITE_TIERS)를 더해야 함")
    if sum(p.stat().st_size for p in lite.files.values()) >= GEMINI_MAX_BYTES:
        errors.append(f"{name}: Gemini 웹 가벼운 판이 100MB 이상")
    return errors


def write_lite_zip(path: Path, lite: LiteSkill) -> None:
    """파일 이름이 스킬 이름이다. zip 맨 위에 SKILL.md 를 두고 (폴더 없음) 환경 안내를 붙여 쓴다."""
    note = lite_skill_md(path.stem, lite.files[SKILL_MD].read_text(encoding="utf-8"))
    _write_zip(path, "", lite.files, {SKILL_MD: note.encode("utf-8")})


def lite_readme_lines(lites: dict[str, LiteSkill]) -> list[str]:
    """dist/gemini-web/README.md 에 덧붙일 줄: 스킬마다 몇 개가 남았고 무엇을 왜 뺐는지."""
    lines = ["", "## 가벼운 판에서 뺀 것 (자동 기록)", "",
             f"Gemini 웹 한도(파일 {GEMINI_MAX_FILES}개 이하)에 맞추려고 원본 스킬에서 아래를 뺐습니다. "
             "원본(claude.ai 판·플러그인)에는 모두 들어 있습니다.", ""]
    for name, lite in lites.items():
        size = sum(p.stat().st_size for p in lite.files.values()) / (1024 * 1024)
        lines.append(f"### `{name}`: 파일 {lite.original_count}개 → {len(lite.files)}개 ({size:.1f}MB)")
        if not lite.removed:
            lines.append("- 뺀 것 없음 (SKILL.md 앞에 환경 안내만 붙임)")
        for reason, paths in lite.removed.items():
            shown = ", ".join(f"`{p}`" for p in paths[:3])
            lines.append(f"- {reason}: {len(paths)}개 ({shown}{' 등' if len(paths) > 3 else ''})")
        lines.append("")
    return lines

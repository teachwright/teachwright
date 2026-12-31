"""묶음 안의 make_answer.py: 열 스킬 모두에서 저장소 없이 돈다 (2026-12-17).

학생부 부분은 쓸 때만 불러오므로(answer_build.RECORD_MODULE) 빌드의 import 검사에 걸리지 않는다. 여기서 실제로 돌려 본다."""

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import build  # noqa: E402

RECORDS = ("subject-record", "activity-record", "behavior-record")
# 여러 항목 번호는 맡긴 말("나머지는 알아서")로 지나지 못한다 (r50 바129): 요청에 항목마다 표지가 든 말을 더하고, 그 말을 옮긴 항목마다의 --said-note를 준다.
# 진도계획은 세 번호가 다 필요 없다는 말이라 번호 이름의 note로 지난다.
TOLD = {"assessment-items": ("총 20문항, 선택형 15문항, 서답형 3문항, 서술형 2문항, 문항마다 5점", ["총 문항 수: 총 20문항", "선택형 문항 수: 선택형 15문항", "서답형 문항 수: 서답형 3문항",
                                                                     "서술형 문항 수: 서술형 2문항", "배점 또는 총점: 문항마다 5점"]),
        "rubric": ("총점 30점, 3개 영역, 영역별 10점씩, 미제출은 6점", ["총점: 총점 30점", "평가 영역 수: 3개 영역", "영역별 점수: 영역별 10점씩", "참여하지 않은 학생의 점수: 미제출은 6점"]),
        "unit-design": ("단원 12차시, 한 학기 68차시", ["단원 차시 수: 단원 12차시", "한 학기 차시 기준: 한 학기 68차시"]),
        "course-plan": ("정기시험 없음, 배정 교육 없음, 수행평가 없음", ["정기시험 날짜와 범위: 정기시험 없음", "학교에서 이 과목에 배정해 안내한 교육: 배정 교육 없음",
                                                       "수행평가 과제 이름과 시기: 수행평가 없음"])}
SKILLS = sorted(path.parent.name for path in (ROOT / "skills").glob("*/SKILL.md"))
MEMO = "학생A: 모둠 활동에서 자료의 단위를 하나씩 확인함."
RECORD = """== 종류 ==
결과
== 받은 자료 ==
교사 메모
== 뼈대 ==
| 한 일 | 자료의 단위를 하나씩 확인함 | 학생 | 1 |
== 문장 ==
[학생A]
모둠 활동에서 자료의 단위를 하나씩 확인하는 등 자료를 세심하게 살피는 태도가 돋보임.
== 교사의 말 ==
- 학생A: 자료를 세심하게 살피는 태도가 돋보임 = 자료의 단위를 하나씩 확인함
== 근거 표 ==
| 문장 | 근거 자료 | 확인 방식 |
|---|---|---|
| 1 | 교사 메모(자료의 단위를 하나씩 확인함) | 교사 관찰 |
== 확인 필요 ==
- 활동한 날짜를 알려 주시면 넣겠습니다.
"""
USES = {"assessment-items": "== 용도 ==\n단원평가\n", "rubric": "== 용도 ==\n채점기준표\n"}      # 이 두 스킬에만 있는 칸
DOCUMENT = "== 종류 ==\n결과\n== 기본값 ==\n- 분량: 1차시\n== 본문 ==\n초안 구성입니다.\n== 확인 필요 ==\n- 학교 이름을 알려 주세요.\n"


@pytest.fixture(scope="module")
def manifests():
    found, errors = build.check(ROOT)
    assert errors == []
    return found


def run(folder: Path, *args: str) -> str:
    done = subprocess.run([sys.executable, "-X", "utf8", "-B", "scripts/make_answer.py", *args], cwd=folder, capture_output=True, timeout=60)
    assert done.returncode == 0, done.stdout.decode("utf-8") + done.stderr.decode("utf-8")
    return done.stdout.decode("utf-8")


@pytest.mark.parametrize("name", SKILLS)
def test_tool_runs_inside_each_skill_bundle(name, manifests, tmp_path):
    for path, source in manifests[name].items():
        if path.endswith((".py", ".md")):
            (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, tmp_path / path)
    (tmp_path / "메모.txt").write_text(MEMO, encoding="utf-8")
    (tmp_path / "답변.txt").write_text(RECORD if name in RECORDS else USES.get(name, "") + DOCUMENT, encoding="utf-8")
    memo = ["--memo", "메모.txt"] if name in RECORDS else []
    out = run(tmp_path, "--skill", name, "답변.txt", "--today", "2026-05-12", *memo)
    assert "===== 완성본 시작 =====" in out
    asked = run(tmp_path, "--skill", name, "--ask", *(["자료"] if name in RECORDS else ["1", "--said", "단원평가 자료를 만들어 줘. 나머지는 알아서. " + TOLD.get(name, ("",))[0]]), "--today", "2026-05-12",
                *(["--use", USES[name].split("\n")[1]] if name in USES else []),
                *(["--said-note", *TOLD[name][1]] if name in TOLD else []))
    assert "===== 완성본 시작 =====" in asked
    if name not in RECORDS:
        return
    stopped = run(tmp_path, "--skill", name, "--stop", "학생 이름", "--where", "대화 글")
    assert "학생 개인정보가 들어 있어 작업을 멈췄습니다" in stopped


def test_document_skills_carry_no_record_module(manifests):
    for name in set(SKILLS) - set(RECORDS):
        assert "scripts/answer_record_build.py" not in manifests[name], name

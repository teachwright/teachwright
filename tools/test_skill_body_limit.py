"""SKILL.md 본문 바이트 상한 시험.

Antigravity(agy)는 SKILL.md 본문을 24,000바이트까지만 읽는다(`agy plugin validate` 경고). 그보다 긴 본문은
뒷부분 규칙이 빠질 수 있고, 다른 에이전트에서도 짧은 SKILL.md가 규칙을 더 잘 지킨다.
긴 예시·표·세부 절차는 스킬의 references/ 문서로 옮기고 SKILL.md에는 흐름과 반드시 지킬 규칙만 둔다.
본문 = frontmatter(맨 앞 --- 블록)를 뺀 나머지의 UTF-8 바이트다.
"""

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skill_rules import ALL_SKILLS, ROOT  # noqa: E402

MAX_BODY_BYTES = 24_000

# 다른 담당이 줄이는 중인 스킬. 본문이 지금 상한을 넘어도 허용한다. 줄이고 나면 이 목록에서 뺀다.
ALLOWED_OVER_LIMIT = frozenset({"worksheet"})

FRONTMATTER = re.compile(r"\A---\n.*?\n---\n", re.S)


def body_bytes(name: str) -> int:
    text = (ROOT / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
    match = FRONTMATTER.match(text)
    return len((text[match.end():] if match else text).encode("utf-8"))


class SkillBodyLimitTest(unittest.TestCase):
    def test_every_skill_body_fits_the_limit(self):
        for name in ALL_SKILLS:
            if name in ALLOWED_OVER_LIMIT:
                continue
            with self.subTest(skill=name):
                self.assertLessEqual(body_bytes(name), MAX_BODY_BYTES,
                                     f"{name}: SKILL.md 본문이 {MAX_BODY_BYTES}바이트를 넘음. 세부는 references/ 로 옮긴다")

    def test_allowed_list_names_real_skills_only(self):
        self.assertLessEqual(ALLOWED_OVER_LIMIT, set(ALL_SKILLS))


if __name__ == "__main__":
    unittest.main()

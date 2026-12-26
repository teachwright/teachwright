"""NOTICE.md 의 글꼴 저작권 줄이 각 글꼴 LICENSE.txt 첫머리와 똑같은지, 본인 제작 고지가 빠지지 않았는지 본다."""
from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FONTS = ROOT / "packages" / "slides" / "fonts"
NOTICE = (ROOT / "NOTICE.md").read_text(encoding="utf-8")


def copyright_line(folder: Path) -> str:
    text = (folder / "LICENSE.txt").read_text(encoding="utf-8-sig")
    head = text.split("This Font Software is licensed")[0]
    return " ".join(line.strip() for line in head.splitlines() if line.strip())


class NoticeFontTest(unittest.TestCase):
    def test_every_font_folder_has_its_exact_copyright_line(self):
        folders = sorted(p for p in FONTS.iterdir() if p.is_dir())
        self.assertEqual(len(folders), 16)
        for folder in folders:
            with self.subTest(font=folder.name):
                line = copyright_line(folder)
                self.assertTrue(line.startswith("Copyright"))
                self.assertIn("SIL Open Font License, Version 1.1", (folder / "LICENSE.txt").read_text(encoding="utf-8-sig"))
                self.assertIn(f"| `{folder.name}` |", NOTICE)
                self.assertIn(line.replace("|", "\\|"), NOTICE)

    def test_own_work_is_declared_mit(self):
        section = NOTICE.split("## 저작자 본인 제작")[1].split("\n## ")[0]
        for name in ("d4.pack", "scenes.pack", "mascot.pack", "d4-thumbs.pack", "themes.js", "families/*.js",
                     "parts.js", "ws-d4.css", "MIT"):
            with self.subTest(name=name):
                self.assertIn(name, section)
        self.assertIn("평가계획 예시", section)

    def test_own_work_files_exist(self):
        for rel in ("skills/worksheet/assets/packs/d4.pack", "skills/worksheet/assets/packs/scenes.pack",
                    "skills/worksheet/assets/packs/mascot.pack", "extras/worksheet-packs/d4-thumbs.pack",
                    "extras/worksheet-packs/art.pack", "packages/slides/engine/themes.js",
                    "skills/worksheet/assets/templates/parts.json"):
            with self.subTest(path=rel):
                self.assertTrue((ROOT / rel).exists())
        self.assertTrue(list((ROOT / "packages/slides/engine/families").glob("pack-*.js")))


if __name__ == "__main__":
    unittest.main()

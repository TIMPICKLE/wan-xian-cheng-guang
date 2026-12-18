#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Unit tests for manga/03_art/kit/make_page_prompt.py

Run:
    python manga/03_art/kit/tests/test_make_page_prompt.py -v
or:
    python -m unittest discover -s manga/03_art/kit/tests -p "test_*.py" -v
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

KIT_DIR = Path(__file__).resolve().parent.parent
ART_DIR = KIT_DIR.parent
SCRIPT = KIT_DIR / "make_page_prompt.py"
sys.path.insert(0, str(KIT_DIR))
import make_page_prompt as mpp  # noqa: E402


def minimal_spec(**over):
    spec = {
        "page": 7,
        "title": "unit test",
        "panels": [
            {"position": "top, wide panel", "shot": "wide shot", "beat": "A quiet desk at night.", "cast": [], "bubble": 0},
            {"position": "bottom, large panel", "shot": "close-up", "beat": "He looks up.", "cast": ["shendu"], "bubble": 0},
        ],
    }
    spec.update(over)
    return spec


def run_cli(*args, cwd=None):
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=cwd or str(KIT_DIR),
    )


class TestFrozenBlocks(unittest.TestCase):
    def test_blocks_match_style_pilot_verbatim(self):
        pilot = (ART_DIR / "style_pilot.md").read_text(encoding="utf-8-sig")
        for name in ("STYLE_BW_PAGE", "ANCHOR_SHENDU", "ANCHOR_LUO", "ANCHOR_CAT"):
            block = getattr(mpp, name)
            self.assertIn(block, pilot, f"{name} drifted from style_pilot.md")

    def test_anchor_content_sanity(self):
        # v1.1（t7 隐私修订）：虚构姓名 Shen Du + late twenties 身份句
        self.assertTrue(mpp.ANCHOR_SHENDU.startswith("a young Chinese man in his late twenties named Shen Du, a software developer"))
        self.assertNotIn("male", mpp.ANCHOR_SHENDU)
        # 全部外形锚点保留
        for phrase in (
            "lean build",
            "slightly slumped relaxed posture",
            "messy short black hair with long uneven fringe falling over his forehead and one small cowlick",
            "thin round wire-rimmed glasses",
            "calm gentle dark eyes",
            "a tiny mole below his left eye",
            "oversized charcoal-black pullover hoodie with the sleeves pushed up to the forearms and two drawstrings hanging",
            "straight dark loose trousers",
            "plain white canvas sneakers",
            "a thin woven thread bracelet tied around his left wrist with a tiny knot",
        ):
            self.assertIn(phrase, mpp.ANCHOR_SHENDU)
        self.assertIn("four-pointed star", mpp.ANCHOR_LUO)
        self.assertIn("woven", mpp.ANCHOR_LUO)
        self.assertIn("orange tabby cat", mpp.ANCHOR_CAT)
        self.assertNotIn("floral", mpp.ANCHOR_LUO.split(",")[0])

    def test_name_aliases_and_prompt_name(self):
        for alias in ("shendu", "Shen Du", "shen-du", "shen_du", "SHENDU", "沈渡"):
            spec = minimal_spec()
            spec["panels"][1]["cast"] = [alias]
            norm = mpp.normalize_spec(spec)
            prompt, details = mpp.assemble_prompt(norm)
            self.assertEqual(details["cast_page"], ["shendu"], f"alias failed: {alias}")
            self.assertIn("Shen Du (the protagonist): " + mpp.ANCHOR_SHENDU, prompt)
            # 姓名只作身份锚定，零文字条款仍必须存在
            self.assertIn("named Shen Du", prompt)
            self.assertIn("absolutely NO text of any kind anywhere in the image", prompt)
        self.assertEqual(mpp.CAST["shendu"]["cn"], "沈渡")
        self.assertEqual(mpp.CAST["luo"]["cn"], "络")
        self.assertEqual(mpp.CAST["cat"]["cn"], "橘子")


class TestNormalization(unittest.TestCase):
    def test_minimal_ok(self):
        norm = mpp.normalize_spec(minimal_spec())
        self.assertEqual(norm["page"], 7)
        self.assertEqual(len(norm["panels"]), 2)
        self.assertEqual(norm["total_bubbles"], 0)

    def test_unknown_character(self):
        spec = minimal_spec()
        spec["panels"][1]["cast"] = ["robot"]
        with self.assertRaises(mpp.SpecError) as ctx:
            mpp.normalize_spec(spec)
        self.assertIn("unknown character", str(ctx.exception))
        self.assertIn("shendu", str(ctx.exception))

    def test_duplicate_cast(self):
        spec = minimal_spec()
        spec["panels"][1]["cast"] = ["shendu", {"who": "沈渡", "action": "smiling"}]
        with self.assertRaises(mpp.SpecError) as ctx:
            mpp.normalize_spec(spec)
        self.assertIn("more than once", str(ctx.exception))

    def test_placeholders_rejected(self):
        spec = minimal_spec()
        spec["panels"][0]["beat"] = "{{FILL_ME}}"
        with self.assertRaises(mpp.SpecError) as ctx:
            mpp.normalize_spec(spec)
        self.assertIn("placeholder", str(ctx.exception))

    def test_bubble_total_mismatch(self):
        spec = minimal_spec(expected_bubble_total=2)
        with self.assertRaises(mpp.SpecError) as ctx:
            mpp.normalize_spec(spec)
        self.assertIn("expected_bubble_total", str(ctx.exception))

    def test_bad_numeral_rejected(self):
        for bad in (["24h"], ["二四"], ["1234"], [24]):
            with self.assertRaises(mpp.SpecError):
                mpp.normalize_spec(minimal_spec(allow_numerals=bad))

    def test_panels_bounds(self):
        spec = minimal_spec(panels=[minimal_spec()["panels"][0]] * 7)
        with self.assertRaises(mpp.SpecError):
            mpp.normalize_spec(spec)

    def test_bad_page(self):
        with self.assertRaises(mpp.SpecError):
            mpp.normalize_spec(minimal_spec(page=0))
        with self.assertRaises(mpp.SpecError):
            mpp.normalize_spec(minimal_spec(page="7"))

    def test_unknown_top_field(self):
        with self.assertRaises(mpp.SpecError) as ctx:
            mpp.normalize_spec(minimal_spec(pannelz=[]))
        self.assertIn("unknown field", str(ctx.exception))

    def test_bubble_object_defaults(self):
        spec = minimal_spec()
        spec["panels"][0]["bubble"] = {"position": "upper left", "tail": "pointing toward Shen Du"}
        norm = mpp.normalize_spec(spec)
        self.assertEqual(norm["total_bubbles"], 1)
        self.assertEqual(norm["panels"][0]["bubble"]["count"], 1)


class TestAssembly(unittest.TestCase):
    def test_anchors_and_lock_injected(self):
        spec = minimal_spec()
        spec["panels"][1]["cast"] = [{"who": "shendu", "action": "smiling"}, "络", "橘子"]
        prompt, details = mpp.assemble_prompt(mpp.normalize_spec(spec))
        self.assertIn(mpp.ANCHOR_SHENDU, prompt)
        self.assertIn("smiling.", prompt)
        self.assertIn(mpp.ANCHOR_LUO, prompt)
        self.assertIn(mpp.ANCHOR_CAT, prompt)
        self.assertIn(mpp.LUO_BW_LOCK, prompt)
        self.assertEqual(details["cast_page"], ["shendu", "luo", "cat"])

    def test_luo_lock_only_when_luo_present(self):
        prompt, _ = mpp.assemble_prompt(mpp.normalize_spec(minimal_spec()))
        self.assertNotIn("wireframe-woven", prompt)
        self.assertIn(mpp.ANCHOR_SHENDU, prompt)

    def test_style_and_harness(self):
        prompt, _ = mpp.assemble_prompt(mpp.normalize_spec(minimal_spec(layout="one wide top panel and one large bottom panel")))
        self.assertTrue(prompt.startswith(mpp.STYLE_BW_PAGE))
        self.assertIn("2 panels in an irregular dynamic layout with clean white gutters and thin black panel borders", prompt)
        self.assertIn("Japanese manga reading order: right to left, top to bottom.", prompt)
        self.assertIn("— first in reading order", prompt)
        self.assertIn(mpp.MARGIN_CLAUSE, prompt)
        self.assertIn("absolutely NO text of any kind anywhere in the image", prompt)
        self.assertIn("Do not draw any speech bubbles", prompt)
        self.assertTrue(prompt.endswith("\n"))

    def test_bubbles_sentence(self):
        spec = minimal_spec()
        spec["panels"][0]["bubble"] = {"count": 1, "position": "upper left of the panel", "tail": "toward Shen Du"}
        spec["panels"][1]["bubble"] = {"count": 2, "tail": "pointing toward Luo"}
        norm = mpp.normalize_spec(spec)
        prompt, details = mpp.assemble_prompt(norm)
        self.assertEqual(norm["total_bubbles"], 3)
        self.assertIn(
            "Include three completely EMPTY blank speech bubbles with clean white interiors, black outlines and pointed tails — "
            "one in panel 1 (located at the upper left of the panel; with its tail pointing toward Shen Du); "
            "two in panel 2 (with its tail pointing toward Luo).",
            prompt,
        )
        self.assertIn("The bubbles must be absolutely blank with nothing written inside.", prompt)
        self.assertEqual(len(details["bubble_placements"]), 2)

    def test_numerals_switch(self):
        prompt, _ = mpp.assemble_prompt(mpp.normalize_spec(minimal_spec()))
        self.assertIn("no numbers, no captions", prompt)
        p2, _ = mpp.assemble_prompt(mpp.normalize_spec(minimal_spec(allow_numerals=["24", "48"])))
        self.assertIn('The ONLY permitted numerals are "24" and "48"', p2)
        self.assertNotIn("no numbers, no captions", p2)

    def test_splash_and_warnings(self):
        spec = minimal_spec()
        spec["panels"] = [spec["panels"][0]]
        norm = mpp.normalize_spec(spec)
        prompt, _ = mpp.assemble_prompt(norm)
        self.assertIn("a single full-page splash panel", prompt)
        self.assertNotIn("reading order: right to left", prompt)
        warns = mpp.build_warnings(norm)
        self.assertTrue(any("splash" in w for w in warns))

    def test_five_panels_warn(self):
        spec = minimal_spec()
        p = spec["panels"][0]
        spec["panels"] = [dict(p) for _ in range(5)]
        norm = mpp.normalize_spec(spec)
        self.assertTrue(any("5–6" in w for w in mpp.build_warnings(norm)))

    def test_deterministic(self):
        spec = minimal_spec()
        spec["panels"][1]["cast"] = [{"who": "shendu", "action": "typing"}]
        spec["panels"][1]["bubble"] = {"count": 1, "tail": "toward Shen Du"}
        a, _ = mpp.assemble_prompt(mpp.normalize_spec(spec))
        b, _ = mpp.assemble_prompt(mpp.normalize_spec(spec))
        self.assertEqual(a, b)


class TestExamples(unittest.TestCase):
    def test_example_page_04(self):
        norm, warnings, prompt, details = mpp.prepare(KIT_DIR / "examples" / "example_page_04.json")
        self.assertEqual(len(norm["panels"]), 4)
        self.assertEqual(norm["total_bubbles"], 3)
        self.assertEqual(details["cast_page"], ["shendu", "luo", "cat"])
        self.assertIn("Include three completely EMPTY blank speech bubbles", prompt)
        self.assertIn("one in panel 1", prompt)
        self.assertIn("one in panel 2", prompt)
        self.assertIn("one in panel 4", prompt)
        self.assertNotIn("one in panel 3", prompt)
        self.assertEqual(prompt.count(mpp.LUO_BW_LOCK), 2)
        self.assertEqual(warnings, [])

    def test_example_page_05(self):
        norm, warnings, prompt, details = mpp.prepare(KIT_DIR / "examples" / "example_page_05.json")
        self.assertEqual(len(norm["panels"]), 3)
        self.assertEqual(norm["total_bubbles"], 0)
        self.assertEqual(details["cast_page"], ["luo"])
        self.assertIn("Do not draw any speech bubbles", prompt)
        self.assertIn('The ONLY permitted numerals are "24" and "48"', prompt)
        self.assertTrue(any("24、48" in w for w in warnings))

    def test_template_is_rejected_until_filled(self):
        with self.assertRaises(mpp.SpecError) as ctx:
            mpp.prepare(KIT_DIR / "templates" / "page_spec.template.json")
        self.assertIn("placeholder", str(ctx.exception))


class TestCliAndMarkdown(unittest.TestCase):
    def test_build_refuses_overwrite_then_force(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "out"
            r1 = run_cli("build", str(KIT_DIR / "examples" / "example_page_04.json"), "--out-dir", str(out))
            self.assertEqual(r1.returncode, 0, r1.stderr)
            txt = out / "page_004.txt"
            md = out / "page_004.md"
            self.assertTrue(txt.is_file() and md.is_file())
            first = txt.read_text(encoding="utf-8")
            r2 = run_cli("build", str(KIT_DIR / "examples" / "example_page_04.json"), "--out-dir", str(out))
            self.assertNotEqual(r2.returncode, 0)
            self.assertIn("refusing to overwrite", r2.stderr)
            self.assertEqual(txt.read_text(encoding="utf-8"), first)
            r3 = run_cli("build", str(KIT_DIR / "examples" / "example_page_04.json"), "--out-dir", str(out), "--force")
            self.assertEqual(r3.returncode, 0, r3.stderr)

    def test_no_files_stdout(self):
        with tempfile.TemporaryDirectory() as td:
            r = run_cli("build", str(KIT_DIR / "examples" / "example_page_05.json"), "--out-dir", td,
                        "--stdout", "--no-files")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("Black-and-white Japanese seinen manga page", r.stdout)
            self.assertEqual(list(Path(td).iterdir()), [])

    def test_validate_exit_codes(self):
        ok = run_cli("validate", str(KIT_DIR / "examples" / "example_page_04.json"))
        self.assertEqual(ok.returncode, 0, ok.stderr)
        bad = run_cli("validate", str(KIT_DIR / "templates" / "page_spec.template.json"))
        self.assertEqual(bad.returncode, 2)

    def test_markdown_contains_checklist(self):
        spec = minimal_spec()
        spec["panels"][1]["cast"] = [{"who": "shendu", "action": "typing"}, "luo", "cat"]
        spec["panels"][1]["bubble"] = {"count": 1, "position": "upper right", "tail": "toward Shen Du"}
        spec["allow_numerals"] = ["24"]
        norm = mpp.normalize_spec(spec)
        warnings = mpp.build_warnings(norm)
        prompt, details = mpp.assemble_prompt(norm)
        md = mpp.render_markdown(norm, prompt, details, warnings, Path("unit.json"))
        for needle in ("## 1. 生成参数", "## 2. 本页结构化清单", "## 3. 提示词", "## 4. 本页专属质检清单",
                       "全图 100% 无可读文字", "沈渡（Shen Du）：蓬乱短黑发", "络（正文内页唯一版本 = 线框织网版发光折纸鹤）",
                       "橘子（橘猫）", "阅读顺序：日漫右起", "景别 = close-up", "气泡总数 | 1",
                       "P2 ×1", "许可数字 24", "unit.json"):
            self.assertIn(needle, md, f"missing in md: {needle}")
        self.assertIn(prompt.rstrip("\n"), md)

    def test_blocks_subcommand(self):
        r = run_cli("blocks")
        self.assertEqual(r.returncode, 0)
        self.assertIn(mpp.ANCHOR_SHENDU, r.stdout)
        self.assertIn(mpp.STYLE_BW_PAGE, r.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)

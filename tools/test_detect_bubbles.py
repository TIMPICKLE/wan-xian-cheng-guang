#!/usr/bin/env python3
"""Unit + regression tests for tools/detect_bubbles.py (stdlib unittest; no extra deps).

Run from manga/04_production:
    python tools/test_detect_bubbles.py -v
    python -m unittest discover -s tools -p "test_detect_bubbles.py" -v
"""
from __future__ import annotations

import ast
import math
import sys
import unittest
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import detect_bubbles as db  # noqa: E402

WORKSPACE = HERE.parents[2]


def params(**over):
    p = dict(max_dim=1400, white_thresh=236.0, ring_thresh=165.0, min_area_frac=0.0022, max_area_frac=0.060,
             min_confidence=0.62, min_occupancy=0.88, min_fill_ratio=0.74, min_ring_dark=0.14, min_aspect=0.42,
             ink_thresh=205.0, max_ink_frac=0.004, max_bbox_fill=0.90)
    p.update(over)
    return p


def canvas(w=800, h=1100, bg=70):
    im = Image.new("L", (w, h), bg)
    return im, ImageDraw.Draw(im)


def centers(res):
    return [c["center_norm"] for c in res["candidates"]]


class TestDependencyPurity(unittest.TestCase):
    def test_only_allowed_imports(self):
        src = (HERE / "detect_bubbles.py").read_text(encoding="utf-8")
        tree = ast.parse(src)
        mods = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for a in node.names:
                    mods.add(a.name.split(".")[0])
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    mods.add(node.module.split(".")[0])
        allowed = {"__future__", "argparse", "base64", "hashlib", "io", "json", "math", "sys", "time", "pathlib", "numpy", "PIL"}
        self.assertTrue(mods <= allowed, f"unexpected imports: {sorted(mods - allowed)}")
        self.assertFalse({"cv2", "scipy", "skimage", "sklearn", "torch", "onnxruntime"} & mods)

    def test_no_python_binary_writes(self):
        src = (HERE / "detect_bubbles.py").read_text(encoding="utf-8")
        # in --emit-stdout mode nothing is written by Python; direct mode only writes if user asks explicitly
        self.assertIn("@@MANGAFILE@@", src)
        self.assertIn("def emit_frame", src)


class TestSynthetic(unittest.TestCase):
    def test_blank_ellipse_detected(self):
        im, d = canvas()
        d.ellipse([130, 120, 390, 340], fill=255, outline=0, width=6)
        res = db.detect(im, params())
        self.assertEqual(len(res["candidates"]), 1, res)
        c = res["candidates"][0]
        self.assertAlmostEqual(c["center_norm"][0], 260 / 800, delta=0.01)
        self.assertAlmostEqual(c["center_norm"][1], 230 / 1100, delta=0.01)
        self.assertGreater(c["confidence"], 0.9)
        self.assertLess(c["confidence"], 0.985)
        self.assertGreater(c["features"]["ellipse_occupancy"], 0.98)
        self.assertLess(c["features"]["inner_ink_frac"], 0.001)

    def test_lettered_ellipse_rejected(self):
        im, d = canvas()
        d.ellipse([130, 120, 390, 340], fill=255, outline=0, width=6)
        for x in (215, 250, 285):
            d.rectangle([x, 155, x + 9, 305], fill=20)
        res = db.detect(im, params())
        self.assertEqual(len(res["candidates"]), 0, res)

    def test_rounded_rectangle_rejected(self):
        im, d = canvas()
        d.rounded_rectangle([180, 160, 420, 320], radius=14, fill=255, outline=0, width=6)
        res = db.detect(im, params())
        self.assertEqual(len(res["candidates"]), 0, res)

    def test_border_touching_white_region_rejected(self):
        im, d = canvas()
        d.rectangle([0, 100, 320, 620], fill=255, outline=0, width=6)
        res = db.detect(im, params())
        self.assertEqual(len(res["candidates"]), 0, res)

    def test_multiple_ellipses_and_glow_noise(self):
        im, d = canvas(1000, 1500, bg=40)
        d.ellipse([110, 90, 370, 320], fill=255, outline=0, width=6)
        d.ellipse([680, 1050, 900, 1270], fill=255, outline=0, width=6)
        rng = np.random.default_rng(3)
        arr = np.asarray(im).astype(np.float32)
        # many small bright dots / thin bright lines (glow / sparkles / speed lines)
        for _ in range(140):
            x, y = int(rng.integers(10, 990)), int(rng.integers(10, 1490))
            r = int(rng.integers(1, 4))
            arr[y - r:y + r + 1, x - r:x + r + 1] = 250
        for y in range(400, 1000, 9):
            arr[y:y + 2, 400:700] = 220
        noisy = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "L")
        res = db.detect(noisy, params())
        self.assertEqual(len(res["candidates"]), 2, res)
        got = sorted(centers(res))
        self.assertAlmostEqual(got[0][0], 240 / 1000, delta=0.012)
        self.assertAlmostEqual(got[1][0], 790 / 1000, delta=0.012)


class TestRealPages(unittest.TestCase):
    PILOT = "manga/00_captain/pilot/page-bubbles-test.png"
    STYLE = "manga/03_art/pages/test_page_v1.png"
    LETTERED = "manga/00_captain/pilot/page-bubbles-letter-test.png"
    PILOT_A = "manga/04_production/samples/demo/assets/pilot_page_a.png"

    def _run(self, rel):
        path = WORKSPACE / rel
        if not path.exists():
            self.skipTest(f"missing fixture {path}")
        return db.detect(Image.open(path).convert("L"), params())

    def _match(self, res, expected, tol=0.05):
        cs = res["candidates"]
        for ex, ey in expected:
            best = min(cs, key=lambda c: math.hypot(c["center_norm"][0] - ex, c["center_norm"][1] - ey))
            d = math.hypot(best["center_norm"][0] - ex, best["center_norm"][1] - ey)
            self.assertLessEqual(d, tol, f"no candidate near {ex},{ey}: best {best['center_norm']} d={d:.4f}")

    def test_pilot_page_bubbles_4of4_no_fp(self):
        res = self._run(self.PILOT)
        self.assertEqual(len(res["candidates"]), 4, [(c["center_norm"], c["confidence"]) for c in res["candidates"]])
        self._match(res, [(0.1543, 0.0730), (0.8882, 0.0734), (0.8610, 0.4626), (0.8413, 0.6864)])
        for c in res["candidates"]:
            self.assertTrue(0.9 <= c["confidence"] <= 0.985, c["confidence"])

    def test_style_page_bubbles_3of3_no_fp(self):
        res = self._run(self.STYLE)
        self.assertEqual(len(res["candidates"]), 3, [(c["center_norm"], c["confidence"]) for c in res["candidates"]])
        self._match(res, [(0.1861, 0.0671), (0.8949, 0.3078), (0.8873, 0.6548)])

    def test_lettered_negative(self):
        res = self._run(self.LETTERED)
        self.assertEqual(len(res["candidates"]), 0, [(c["center_norm"], c["confidence"]) for c in res["candidates"]])

    def test_art_without_balloons_negative(self):
        res = self._run(self.PILOT_A)
        self.assertEqual(len(res["candidates"]), 0, [(c["center_norm"], c["confidence"]) for c in res["candidates"]])


if __name__ == "__main__":
    unittest.main(verbosity=2)

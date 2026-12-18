"""Unit / smoke tests for the b6duel engine prototype.

Run from manga/04_production:
    python -m unittest discover -s tests -v
"""
from __future__ import annotations

import io
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from b6duel.balloons import burst_polygon
from b6duel.effects import add_screentone, apply_crop, apply_effects, fit_to_box, halftone, speedlines_rgb
from b6duel.emit import Emitter
from b6duel.geometry import polygon_gap, polygons_overlap, shape_polygon
from b6duel.pdf import build_bleed_pdf, build_trim_pdf
from b6duel.renderer import PageRenderer, RenderContext
from b6duel.typography import (VERT_MAP, EllipseRegion, RectRegion, draw_placements, fit_text_in_region,
                                get_cmap, layout_in_ellipse, layout_in_rect, layout_vertical_flow)
from b6duel.util import color_rgba
from b6duel.validate import validate_project

SAMPLE = ROOT / "samples" / "demo"


class GeometryTests(unittest.TestCase):
    def test_canvas_sizes(self):
        page = {"kind": "story"}
        ctx = RenderContext(SAMPLE, {"trim_mm": [128, 182], "dpi": 300}, page, "t", bleed_mm=0)
        self.assertEqual((ctx.width, ctx.height), (1512, 2150))
        ctxb = RenderContext(SAMPLE, {"trim_mm": [128, 182], "dpi": 300}, page, "t", bleed_mm=3)
        self.assertEqual((ctxb.width, ctxb.height), (1583, 2220))
        self.assertAlmostEqual(ctx.to_px(128, 182)[0], 1512, places=3)
        self.assertAlmostEqual(ctx.to_px(128, 182)[1], 2150, places=3)

    def test_shape_polygon_cut_rect_and_bleed(self):
        rect = {"type": "rect", "x": 0, "y": 10, "w": 128, "h": 40, "cut": {"br": 10}}
        pts = shape_polygon(rect, bleed=0)
        self.assertEqual(len(pts), 5)
        self.assertIn((118.0, 50.0), pts)   # diagonal cut removes the (128, 50) corner
        self.assertIn((128.0, 40.0), pts)
        pts_b = shape_polygon(rect, bleed=3)
        xs = [p[0] for p in pts_b]
        self.assertIn(-3, xs)
        self.assertIn(131, xs)
        poly = {"type": "polygon", "points": [[7, 10], [100, 10], [100, 50]]}
        self.assertAlmostEqual(polygon_gap(poly["points"], [[7, 54], [100, 54], [100, 80]]), 4.0, places=3)
        self.assertGreater(polygons_overlap([[0, 0], [10, 0], [10, 10], [0, 10]], [[5, 5], [15, 5], [15, 15], [5, 15]]), 20.0)


class TypographyTests(unittest.TestCase):
    def test_vertical_forms_available_in_body_font(self):
        cmap = get_cmap("serif-bold")
        for ch in "、。，！？…「」（）《》【】—":
            mapped = VERT_MAP.get(ch, ch)
            self.assertIn(ord(mapped), cmap, f"missing vertical form for {ch}")

    def test_vertical_flow_order_and_punctuation(self):
        placements = layout_vertical_flow("雨还在下。", "serif-bold", 48, right_px=600, top_px=0)
        self.assertEqual(len(placements), 5)
        # first column is the right-most, first glyph is at the top
        xs = [p["x"] for p in placements]
        self.assertTrue(all(abs(x - xs[0]) < 1e-6 for x in xs))
        ys = [p["y"] for p in placements]
        self.assertEqual(ys, sorted(ys))
        self.assertEqual(placements[-1]["ch"], "。")

    def test_kinsoku_no_closing_punct_at_column_start(self):
        # one column fits 5 glyphs; closing punctuation must not start a column
        region = RectRegion(0, 0, 48 * 3, 5 * 48)
        fits = fit_text_in_region("一二三四五。」六", "serif-bold", 48, 48, region, "vertical", line_spacing=1.0)
        self.assertIsNotNone(fits)
        cols = {}
        for p in fits.placements:
            cols.setdefault(round(p["x"], 1), []).append(p)
        for x, items in cols.items():
            top = min(items, key=lambda p: p["y"])["ch"]
            self.assertNotIn(top, "。，、」』）】！？", f"bad kinsoku at column {x}: top={top}")

    def test_leading_ellipsis_allowed_in_ellipse(self):
        font_px = 48
        region = EllipseRegion(300, 300, 150, 95)
        pl = layout_in_ellipse("……光，在回应我？", __import__("b6duel.fonts", fromlist=["get_font"]).get_font("serif-bold", font_px),
                               font_px, region, vertical=True, line_spacing=1.15)
        self.assertIsNotNone(pl)
        self.assertGreaterEqual(len(pl), 8)

    def test_short_burst_punctuation_fits(self):
        font = __import__("b6duel.fonts", fromlist=["get_font"]).get_font("sans-heavy", 48)
        region = EllipseRegion(300, 300, 78, 58)
        pl = layout_in_ellipse("！？", font, 48, region, vertical=True, line_spacing=1.1)
        self.assertIsNotNone(pl)
        self.assertEqual([p["ch"] for p in pl], ["！", "？"])

    def test_auto_shrink_and_overflow_error(self):
        region = EllipseRegion(300, 300, 110, 80)
        fit = fit_text_in_region("第三十七次了……还是不行吗？再试一次，也许就可以。", "serif-bold", 60, 20, region)
        self.assertIsNotNone(fit)
        self.assertLess(fit.size_px, 60.0)
        # a region too small for even one glyph returns None; the balloon layer turns that into TextOverflowError
        self.assertIsNone(fit_text_in_region("这是一段绝不可能塞进这个极小气泡里的很长很长的台词文字", "serif-bold", 60, 55,
                                             EllipseRegion(20, 20, 5, 5)))
        from b6duel.balloons import draw_balloon
        from b6duel.typography import TextOverflowError
        layer = Image.new("RGBA", (300, 300), (0, 0, 0, 0))
        ctx = RenderContext(SAMPLE, {"trim_mm": [128, 182], "dpi": 300}, {}, "t")
        with self.assertRaises(TextOverflowError):
            draw_balloon(layer, {"style": "speech", "cx_mm": 10, "cy_mm": 10, "r_mm": 3, "font_size_mm": 8,
                                 "text": "绝不可能塞进极小气泡里的很长很长的台词文字"}, ctx)

    def test_draw_vertical_without_error(self):
        from b6duel.fonts import get_font
        layer = Image.new("RGBA", (300, 400), (0, 0, 0, 0))
        pl = layout_vertical_flow("二〇二六年，冬。雨还在下。", "serif-bold", 36, right_px=280, top_px=10, max_height_px=200)
        self.assertIsNotNone(pl)
        draw_placements(layer, pl, get_font("serif-bold", 36), 36, "serif-bold", "#111111", vertical=True)
        self.assertIsNotNone(layer.getbbox())


class EffectsTests(unittest.TestCase):
    def test_fit_modes_and_crop(self):
        im = Image.new("RGB", (400, 200), "#808080")
        Image.new("RGB", (50, 50), "#000000")
        cv = fit_to_box(im, 100, 100, "cover")
        self.assertEqual(cv.size, (100, 100))
        ct = fit_to_box(im, 100, 100, "contain", bg=(255, 255, 255))
        self.assertEqual(ct.size, (100, 100))
        self.assertEqual(ct.getpixel((50, 2)), (255, 255, 255))
        self.assertEqual(ct.getpixel((50, 50)), (128, 128, 128))
        cr = apply_crop(im, [0.0, 0.0, 0.5, 0.5])
        self.assertEqual(cr.size, (200, 100))

    def test_halftone_and_screentone(self):
        y, x = np.mgrid[0:120, 0:120]
        g = np.tile(np.linspace(20, 240, 120, dtype=np.float32), (120, 1))
        ht = halftone(g, {"pitch_px": 6, "angle": 45, "softness": 0.5})
        self.assertEqual(ht.shape, g.shape)
        self.assertGreaterEqual(float(ht.min()), 0.0)
        self.assertLessEqual(float(ht.max()), 255.0)
        self.assertLess(float(ht.mean()), float(g.mean()))  # dots add ink
        mid = np.full((80, 80), 180.0, np.float32)
        st = add_screentone(mid, {"pitch_px": 6, "angle": 45, "strength": 0.3})
        self.assertLess(float(st.mean()), 180.0)
        self.assertGreaterEqual(float(st.min()), 0.0)

    def test_speedlines_and_duotone(self):
        im = Image.new("RGB", (240, 180), "#303030")
        out = speedlines_rgb(im, {"center": [0.5, 0.5], "inner": 0.3, "count": 40, "color": "#ffffff", "opacity": 0.9})
        arr = np.asarray(out)
        self.assertGreater(float(arr.mean()), 48.0)  # white lines brighten the dark base
        duo = apply_effects(Image.new("RGB", (32, 32), "#808080"), {"mode": "color", "duotone": {"dark": "#402010", "light": "#fff0d0"}})
        r, g, b = duo.getpixel((5, 5))
        self.assertGreater(r, b)


class RenderAndPdfTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.book, cls.pages, cls.errors, cls.warnings = validate_project(SAMPLE)
        cls.renderer = PageRenderer(SAMPLE, cls.book)

    def test_demo_project_valid(self):
        self.assertEqual(self.errors, [])
        self.assertEqual([p["id"] for p in self.pages], ["cover", "sample_p01", "sample_p02", "sample_p03"])

    def test_overlay_render_grayscale_and_bleed(self):
        p = next(x for x in self.pages if x["id"] == "sample_p01")
        ctx = RenderContext(SAMPLE, self.book, p["page"], p["id"], number=p["number"], role=p["role"], color=p["color"])
        img = self.renderer.render(p["page"], ctx)
        self.assertEqual(img.size, (1512, 2150))
        arr = np.asarray(img)
        # overlay interior is pure grayscale
        self.assertTrue(np.array_equal(arr[..., 0], arr[..., 1]) and np.array_equal(arr[..., 1], arr[..., 2]))
        # the generated page was actually placed (not blank) with white margins for the running head / folio
        self.assertLess(float(arr.mean()), 235.0)
        self.assertGreater(float(arr[5, 700, 0]), 245.0)
        ctxb = RenderContext(SAMPLE, self.book, p["page"], p["id"], number=p["number"], role=p["role"], color=p["color"], bleed_mm=3)
        bimg = self.renderer.render(p["page"], ctxb)
        self.assertEqual(bimg.size, (1583, 2220))

    def test_cover_render_is_colour(self):
        p = next(x for x in self.pages if x["id"] == "cover")
        ctx = RenderContext(SAMPLE, self.book, p["page"], p["id"], number=p["number"], role=p["role"], color=p["color"])
        img = self.renderer.render(p["page"], ctx)
        arr = np.asarray(img)
        self.assertEqual(img.size, (1512, 2150))
        self.assertGreater(int(np.abs(arr[..., 0].astype(int) - arr[..., 2].astype(int)).max()), 40)

    def test_pdf_box_geometry(self):
        import fitz
        tile = Image.new("L", (1512, 2150), 230)
        buf = io.BytesIO(); tile.save(buf, "PNG"); data = buf.getvalue()
        trim = build_trim_pdf([("a", data), ("b", data)], 128.0, 182.0, {"title": "t"})
        doc = fitz.open(stream=trim, filetype="pdf")
        self.assertEqual(len(doc), 2)
        r = doc[0].rect
        self.assertAlmostEqual(r.width * 25.4 / 72, 128.0, places=2)
        self.assertAlmostEqual(r.height * 25.4 / 72, 182.0, places=2)
        bleed = build_bleed_pdf([("a", data)], 128.0, 182.0, 3.0, {"title": "t"}, marks=False)
        doc = fitz.open(stream=bleed, filetype="pdf")
        r = doc[0].rect
        self.assertAlmostEqual(r.width * 25.4 / 72, 134.0, places=2)
        self.assertAlmostEqual(r.height * 25.4 / 72, 188.0, places=2)
        tb = doc[0].trimbox
        self.assertAlmostEqual(tb.x0 * 25.4 / 72, 3.0, places=2)
        self.assertAlmostEqual(tb.x1 * 25.4 / 72, 131.0, places=2)
        marked = build_bleed_pdf([("a", data)], 128.0, 182.0, 3.0, {"title": "t"}, marks=True)
        doc = fitz.open(stream=marked, filetype="pdf")
        r = doc[0].rect
        self.assertAlmostEqual(r.width * 25.4 / 72, 146.0, places=2)
        self.assertAlmostEqual(r.height * 25.4 / 72, 200.0, places=2)

    def test_emitter_direct_manifest(self):
        with tempfile.TemporaryDirectory() as td:
            em = Emitter(td, mode="direct")
            e = em.add("sub/a.bin", b"hello")
            self.assertEqual(e["bytes"], 5)
            self.assertEqual((Path(td) / "sub" / "a.bin").read_bytes(), b"hello")
            self.assertEqual(len(e["sha256"]), 64)


if __name__ == "__main__":
    unittest.main(verbosity=2)

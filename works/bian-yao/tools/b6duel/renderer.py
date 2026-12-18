"""Page composition: whole-page overlay mode (post-processing generated art)
and multi-panel layout mode (rect / cut-corner / polygon panels + effects)."""
from __future__ import annotations

import math
import zlib
from pathlib import Path
from typing import Dict, Optional

import numpy as np
from PIL import Image, ImageDraw

from .effects import (add_screentone, apply_crop, apply_effects, fit_to_box, load_image)
from .elements import draw_element, draw_furniture
from .geometry import shape_polygon
from .util import alpha_paste, color_rgb


class RenderContext:
    """Geometry / metadata for rendering one page at a given bleed and colour mode."""

    def __init__(self, project_dir, book: dict, page: dict, page_id: str, index: int = 0,
                 number: Optional[int] = None, role: Optional[str] = None,
                 color: Optional[bool] = None, bleed_mm: float = 0.0, dpi: Optional[int] = None):
        self.project_dir = Path(project_dir)
        self.book = book or {}
        self.page = page or {}
        self.page_id = page_id
        self.index = index
        self.number = number
        trim = self.book.get("trim_mm", [128.0, 182.0])
        self.trim_w_mm = float(self.book.get("trim_w_mm", trim[0]))
        self.trim_h_mm = float(self.book.get("trim_h_mm", trim[1]))
        self.dpi = int(dpi or self.book.get("dpi", 300))
        self.bleed_mm = float(bleed_mm or 0.0)
        self.role = role or page.get("kind") or page.get("role") or "story"
        if color is None:
            color = bool(page.get("color", self.role in ("cover",)))
        self.color = bool(color)
        self.world_w = self.trim_w_mm + 2.0 * self.bleed_mm
        self.world_h = self.trim_h_mm + 2.0 * self.bleed_mm
        self.width = int(round(self.world_w / 25.4 * self.dpi))
        self.height = int(round(self.world_h / 25.4 * self.dpi))
        self.sx = self.width / self.world_w
        self.sy = self.height / self.world_h

    def to_px(self, x_mm: float, y_mm: float):
        return ((float(x_mm) + self.bleed_mm) * self.sx, (float(y_mm) + self.bleed_mm) * self.sy)

    def px_to_mm(self, x_px: float, y_px: float):
        return (x_px / self.sx - self.bleed_mm, y_px / self.sy - self.bleed_mm)

    def mm_px(self, v_mm: float) -> float:
        return float(v_mm) * self.dpi / 25.4


def _seed(*parts) -> int:
    return zlib.crc32("|".join(str(p) for p in parts).encode("utf-8")) & 0x7FFFFFFF


class PageRenderer:
    def __init__(self, project_dir, book: dict):
        self.project_dir = Path(project_dir)
        self.book = book or {}
        self._cache: Dict[str, Image.Image] = {}

    # ------------------------------------------------------------------ assets
    def asset(self, src: str) -> Image.Image:
        p = Path(src)
        if not p.is_absolute():
            p = self.project_dir / p
        key = str(p.resolve()) if p.exists() else str(p)
        if key not in self._cache:
            self._cache[key] = load_image(str(p))
        return self._cache[key]

    # ------------------------------------------------------------------ render
    def render(self, page: dict, ctx: RenderContext) -> Image.Image:
        bg = color_rgb(ctx.page.get("background", "#ffffff"))
        canvas = Image.new("RGB", (ctx.width, ctx.height), bg)
        layer = Image.new("RGBA", (ctx.width, ctx.height), (0, 0, 0, 0))

        # 1) optional whole-page base art (post-processing mode)
        if page.get("base_image"):
            self._render_base(canvas, page, ctx)

        # 2) layout-mode panels
        for pi, panel in enumerate(page.get("panels") or []):
            self._render_panel(canvas, layer, panel, ctx, _seed(ctx.page_id, "panel", panel.get("id", pi)))

        # 3) overlay elements (balloons / sfx / titles / text / badges / shapes)
        els = list(enumerate(page.get("elements") or []))
        els.sort(key=lambda t: (float(t[1].get("z", 0)), t[0]))
        for idx, el in els:
            if el.get("enabled", True) is False:
                continue
            try:
                self._draw_with_opacity(layer, el, ctx)
            except Exception as exc:
                raise RuntimeError(f"[{ctx.page_id}] element #{idx} ({el.get('type')}): {exc}") from exc

        # 4) page furniture
        draw_furniture(layer, page, ctx)

        return Image.alpha_composite(canvas.convert("RGBA"), layer).convert("RGB")

    def _draw_with_opacity(self, layer: Image.Image, el: dict, ctx: RenderContext) -> None:
        op = float(el.get("opacity", 1.0))
        if op >= 0.999:
            draw_element(layer, el, ctx)
            return
        temp = Image.new("RGBA", layer.size, (0, 0, 0, 0))
        draw_element(temp, el, ctx)
        r, g, b, a = temp.split()
        a = a.point(lambda v: int(v * max(0.0, min(1.0, op))))
        temp = Image.merge("RGBA", (r, g, b, a))
        layer.alpha_composite(temp)

    # ------------------------------------------------------------------ base art
    def _render_base(self, canvas: Image.Image, page: dict, ctx: RenderContext) -> None:
        base = page["base_image"]
        im = self.asset(base["src"])
        if base.get("crop"):
            im = apply_crop(im, base["crop"])
        bg = color_rgb(page.get("background", "#ffffff"))
        # b6duel preset: 1024x1536 (2:3) full-page art, centred with a white B6 frame.
        # 112 x 168 mm inside 128 x 182 mm keeps the 2:3 aspect exactly, so a centred
        # "cover" placement crops nothing; the white bands carry the running head
        # (top, 5.4 mm) and the folio (bottom, 8.6 mm).
        if base.get("preset") in ("art_2x3_inset", "art_2x3", "b6_2x3"):
            if not base.get("box_mm") and not base.get("margin_mm") and not base.get("margins_mm"):
                base = dict(base)
                base["margin_mm"] = {"top": 5.4, "left": 8.0, "right": 8.0, "bottom": 8.6}
        if base.get("box_mm"):
            x_mm, y_mm, w_mm, h_mm = [float(v) for v in base["box_mm"]]
            x0p, y0p = ctx.to_px(x_mm, y_mm)
            tw, th = round(ctx.mm_px(w_mm)), round(ctx.mm_px(h_mm))
        else:
            m = base.get("margin_mm", base.get("margins_mm", 0.0))
            if isinstance(m, dict):
                ml, mt = float(m.get("left", 0.0)), float(m.get("top", 0.0))
                mr, mb = float(m.get("right", 0.0)), float(m.get("bottom", 0.0))
            else:
                ml = mt = mr = mb = float(m)
            if ml == mt == mr == mb == 0.0:
                if ctx.bleed_mm > 0 and base.get("bleed", True) is not False:
                    x0p, y0p, tw, th = 0, 0, ctx.width, ctx.height
                else:
                    x0p, y0p = ctx.to_px(0.0, 0.0)
                    tw, th = round(ctx.mm_px(ctx.trim_w_mm)), round(ctx.mm_px(ctx.trim_h_mm))
            else:
                x0p, y0p = ctx.to_px(ml, mt)
                tw, th = round(ctx.mm_px(ctx.trim_w_mm - ml - mr)), round(ctx.mm_px(ctx.trim_h_mm - mt - mb))
        tw, th = max(1, int(tw)), max(1, int(th))
        x0p, y0p = max(0, int(round(x0p))), max(0, int(round(y0p)))
        fitted = fit_to_box(im, tw, th, fit=base.get("fit", "cover"),
                            focus=base.get("focus", [0.5, 0.5]), zoom=float(base.get("zoom", 1.0)), bg=bg)
        fitted = apply_effects(fitted, base.get("effects"), color_page=ctx.color,
                               default_mode=("color" if ctx.color else "bw"),
                               seed=_seed(ctx.page_id, "base"))
        canvas.paste(fitted, (x0p, y0p))

    # ------------------------------------------------------------------ panels
    def _render_panel(self, canvas: Image.Image, layer: Image.Image, panel: dict,
                      ctx: RenderContext, seed: int) -> None:
        shape = panel.get("shape")
        if not shape:
            raise ValueError(f"panel {panel.get('id')!r} is missing 'shape'")
        bleed = ctx.bleed_mm if panel.get("bleed", True) is not False else 0.0
        poly_mm = shape_polygon(shape, bleed=bleed, W=ctx.trim_w_mm, H=ctx.trim_h_mm)
        pts = [ctx.to_px(x, y) for x, y in poly_mm]
        x0 = max(0, int(math.floor(min(p[0] for p in pts))))
        y0 = max(0, int(math.floor(min(p[1] for p in pts))))
        x1 = min(ctx.width, int(math.ceil(max(p[0] for p in pts))))
        y1 = min(ctx.height, int(math.ceil(max(p[1] for p in pts))))
        bw, bh = x1 - x0, y1 - y0
        if bw < 1 or bh < 1:
            return
        fill = color_rgb(panel.get("fill", "#ffffff")) if panel.get("fill", "#ffffff") is not None else (255, 255, 255)
        panel_img = Image.new("RGB", (bw, bh), fill)
        ft = panel.get("fill_tone")
        if ft:
            base_luma = float(ft.get("base_luma", 225.0))
            g = np.full((bh, bw), base_luma, dtype=np.float32)
            g = add_screentone(g, ft)
            panel_img = Image.fromarray(np.clip(g, 0, 255).astype(np.uint8), "L").convert("RGB")
        img_spec = panel.get("image")
        if img_spec:
            if isinstance(img_spec, str):
                img_spec = {"src": img_spec}
            im = self.asset(img_spec["src"])
            if img_spec.get("crop"):
                im = apply_crop(im, img_spec["crop"])
            im = fit_to_box(im, bw, bh, fit=img_spec.get("fit", "cover"),
                            focus=img_spec.get("focus", [0.5, 0.5]), zoom=float(img_spec.get("zoom", 1.0)), bg=fill)
            im = apply_effects(im, img_spec.get("effects"), color_page=ctx.color,
                               default_mode=img_spec.get("mode") or ("color" if ctx.color else "bw"),
                               seed=int(img_spec.get("seed", seed)))
            panel_img.paste(im, (0, 0))
        # anti-aliased polygon mask
        S = 3
        big = Image.new("L", (bw * S, bh * S), 0)
        d = ImageDraw.Draw(big)
        d.polygon([((p[0] - x0) * S, (p[1] - y0) * S) for p in pts], fill=255)
        mask = big.resize((bw, bh), Image.Resampling.LANCZOS)
        canvas.paste(panel_img, (x0, y0), mask)
        # ink border
        border = panel.get("border", {"width_mm": 0.85})
        if border is False or border is None:
            return
        if isinstance(border, (int, float)):
            border = {"width_mm": float(border)}
        width_mm = float(border.get("width_mm", 0.85))
        if width_mm <= 0:
            return
        sw = ctx.mm_px(width_mm)
        col = color_rgba_safe(border.get("color", "#111111"))
        pad = int(math.ceil(sw)) + 3
        big = Image.new("L", ((bw + 2 * pad) * S, (bh + 2 * pad) * S), 0)
        d = ImageDraw.Draw(big)
        lp = [((p[0] - x0 + pad) * S, (p[1] - y0 + pad) * S) for p in pts]
        d.line(lp + [lp[0]], fill=255, width=max(1, int(round(sw * S))), joint="curve")
        small = big.resize((bw + 2 * pad, bh + 2 * pad), Image.Resampling.LANCZOS)
        tile = Image.new("RGBA", small.size, (col[0], col[1], col[2], 0))
        tile.putalpha(small.point(lambda v: int(v * col[3] / 255)))
        alpha_paste(layer, tile, x0 - pad, y0 - pad)


def color_rgba_safe(value):
    from .util import color_rgba
    return color_rgba(value)

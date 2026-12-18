"""Page overlay elements: balloons, SFX, titles, free text, badges, shapes and
page furniture (page numbers + running heads)."""
from __future__ import annotations

import math
from typing import List, Tuple

from PIL import Image, ImageDraw

from .balloons import draw_badge, draw_balloon, draw_gradient_rect, draw_rounded_box
from .fonts import get_font
from .typography import (TextOverflowError, draw_placements, draw_tracked_text,
                         layout_horizontal_flow, layout_vertical_flow,
                         measure_tracked, render_display_text)
from .util import alpha_paste, color_rgba, color_rgb


# --------------------------------------------------------------------------
# element dispatcher
# --------------------------------------------------------------------------
def draw_element(layer: Image.Image, el: dict, ctx) -> None:
    t = el.get("type")
    if t == "balloon":
        draw_balloon(layer, el, ctx)
    elif t in ("sfx", "onomatopoeia", "display"):
        spec = {"font": "hupo", "fill": "#ffffff", "direction": "vertical",
                "outline": {"width_mm": 0.9, "color": "#111111"}}
        spec.update(el)
        render_display_text(layer, spec, ctx)
    elif t == "title":
        spec = {"font": "serif-heavy", "fill": "#111111", "direction": "vertical"}
        spec.update(el)
        _draw_title(layer, spec, ctx)
    elif t == "text":
        _draw_free_text(layer, el, ctx)
    elif t == "badge":
        draw_badge(layer, el, ctx)
    elif t == "shape":
        _draw_shape(layer, el, ctx)
    else:
        raise ValueError(f"unknown element type '{t}' "
                         "(balloon / sfx / title / text / badge / shape)")


# --------------------------------------------------------------------------
# title with optional plate (rounded panel behind the lettering)
# --------------------------------------------------------------------------
def _draw_title(layer: Image.Image, el: dict, ctx) -> None:
    plate = el.get("plate")
    if plate:
        text = str(el.get("text", ""))
        alias = el.get("font", "serif-heavy")
        size_px = ctx.mm_px(float(el.get("size_mm", 10.0)))
        direction = el.get("direction", "vertical")
        spacing = float(el.get("spacing_em", 0.02))
        tracking = float(el.get("tracking_em", 0.0))
        outline_px = 0.0
        ol = el.get("outline")
        if ol:
            outline_px = ctx.mm_px(float(ol.get("width_mm", 0.0)))
        elif float(el.get("outline_mm", 0) or 0) > 0:
            outline_px = ctx.mm_px(float(el.get("outline_mm")))
        if direction == "vertical":
            bw = size_px
            bh = (len(text) - 1) * size_px * (1.0 + spacing + tracking) + size_px
        else:
            font = get_font(alias, size_px)
            advs = [(0.5 * size_px if ch.isspace() else max(font.getlength(ch), 0.3 * size_px))
                    + size_px * (tracking + spacing) for ch in text]
            bw = sum(advs) - size_px * (tracking + spacing) if text else 0.0
            bh = size_px
        pad = ctx.mm_px(float(plate.get("padding_mm", 3.0)))
        cx_px, cy_px = ctx.to_px(float(el["cx_mm"]), float(el["cy_mm"]))
        hw = bw / 2.0 + pad + outline_px
        hh = bh / 2.0 + pad + outline_px
        dx_mm = float(plate.get("dx_mm", 0.0)); dy_mm = float(plate.get("dy_mm", 0.0))
        x_mm, y_mm = ctx.px_to_mm(cx_px - hw, cy_px - hh)
        x_mm += dx_mm; y_mm += dy_mm
        w_mm = 2.0 * hw / ctx.mm_px(1.0)
        h_mm = 2.0 * hh / ctx.mm_px(1.0)
        if plate.get("shadow"):
            sh = plate["shadow"]
            draw_rounded_box(layer, ctx, x_mm + float(sh.get("dx_mm", 1.0)), y_mm + float(sh.get("dy_mm", 1.0)),
                             w_mm, h_mm, sh.get("color", "#000000"), None, 0.0,
                             float(plate.get("radius_mm", 0.0)), float(plate.get("rotation", 0.0)))
        draw_rounded_box(layer, ctx, x_mm, y_mm, w_mm, h_mm, plate.get("fill", "#ffffff"),
                         plate.get("stroke", "#111111") if plate.get("stroke", "#111111") is not None else None,
                         float(plate.get("stroke_mm", 0.6)), float(plate.get("radius_mm", 0.0)),
                         float(plate.get("rotation", 0.0)))
    render_display_text(layer, el, ctx)


# --------------------------------------------------------------------------
# free text (vertical flow: anchored right/top; horizontal flow: left/top wrapped)
# --------------------------------------------------------------------------
def _draw_free_text(layer: Image.Image, el: dict, ctx) -> None:
    text = str(el.get("text", ""))
    if not text:
        return
    alias = el.get("font", "serif-medium")
    size_px = ctx.mm_px(float(el.get("size_mm", 4.0)))
    direction = el.get("direction", "vertical")
    color = el.get("color", "#111111")
    outline = el.get("outline") or {}
    sw = int(round(ctx.mm_px(float(outline.get("width_mm", 0.0))))) if outline else 0
    stroke_fill = outline.get("color", "#ffffff") if outline else None
    line_spacing = float(el.get("line_spacing", 1.16))
    hanging = bool(el.get("hanging", True))
    tcy = bool(el.get("tcy", True))
    strict_jp = bool(el.get("strict_jp", False))
    if direction == "vertical":
        if "right_mm" not in el or "top_mm" not in el:
            raise ValueError("vertical free text needs 'right_mm' and 'top_mm'")
        right_px, top_px = ctx.to_px(float(el["right_mm"]), float(el["top_mm"]))
        max_h = ctx.mm_px(float(el["max_height_mm"])) if el.get("max_height_mm") else None
        max_w = ctx.mm_px(float(el["max_width_mm"])) if el.get("max_width_mm") else None
        placements = layout_vertical_flow(text, alias, size_px, right_px, top_px, max_h, max_w,
                                          line_spacing, hanging, tcy, strict_jp)
        if placements is None:
            raise TextOverflowError(f"vertical free text does not fit in its bounds: {text!r}")
        draw_placements(layer, placements, get_font(alias, size_px), size_px, alias, color, sw, stroke_fill, True)
    else:
        if "left_mm" not in el or "top_mm" not in el:
            raise ValueError("horizontal free text needs 'left_mm' and 'top_mm'")
        left_px, top_px = ctx.to_px(float(el["left_mm"]), float(el["top_mm"]))
        width_px = ctx.mm_px(float(el.get("width_mm", 80.0)))
        placements = layout_horizontal_flow(text, alias, size_px, left_px, top_px, width_px,
                                            line_spacing, el.get("align", "left"), hanging, strict_jp)
        if placements is None:
            raise TextOverflowError(f"horizontal free text does not fit in its bounds: {text!r}")
        draw_placements(layer, placements, get_font(alias, size_px), size_px, alias, color, sw, stroke_fill, False)


# --------------------------------------------------------------------------
# decorative shapes
# --------------------------------------------------------------------------
def _draw_shape(layer: Image.Image, el: dict, ctx) -> None:
    kind = el.get("kind", "rect")
    fill = el.get("fill", None)
    stroke = el.get("stroke", None)
    sw_mm = float(el.get("stroke_mm", 0.5)) if stroke is not None else 0.0
    radius = float(el.get("radius_mm", 0.0))
    rotation = float(el.get("rotation", 0.0))
    if kind == "rect":
        if el.get("gradient"):
            draw_gradient_rect(layer, ctx, float(el["x_mm"]), float(el["y_mm"]), float(el["w_mm"]), float(el["h_mm"]),
                               el["gradient"], radius, rotation)
            return
        draw_rounded_box(layer, ctx, float(el["x_mm"]), float(el["y_mm"]), float(el["w_mm"]), float(el["h_mm"]),
                         fill, stroke if sw_mm > 0 else None, sw_mm if stroke is not None else 0.0, radius, rotation)
        return
    if kind == "line":
        x1, y1 = ctx.to_px(float(el["x1_mm"]), float(el["y1_mm"]))
        x2, y2 = ctx.to_px(float(el["x2_mm"]), float(el["y2_mm"]))
        width_px = ctx.mm_px(float(el.get("width_mm", 0.4)))
        col = color_rgba(el.get("color", "#111111"))
        S = 3
        pad = int(math.ceil(width_px / 2.0)) + 3
        x0 = math.floor(min(x1, x2) - pad); y0 = math.floor(min(y1, y2) - pad)
        x3 = math.ceil(max(x1, x2) + pad); y3 = math.ceil(max(y1, y2) + pad)
        patch = Image.new("RGBA", ((x3 - x0) * S, (y3 - y0) * S), (0, 0, 0, 0))
        d = ImageDraw.Draw(patch)
        d.line([((x1 - x0) * S, (y1 - y0) * S), ((x2 - x0) * S, (y2 - y0) * S)], fill=col,
               width=max(1, int(round(width_px * S))))
        # round caps
        r = width_px * S / 2.0
        for (px, py) in ((x1 - x0) * S, (y1 - y0) * S), ((x2 - x0) * S, (y2 - y0) * S):
            d.ellipse([px - r, py - r, px + r, py + r], fill=col)
        small = patch.resize((x3 - x0, y3 - y0), Image.Resampling.LANCZOS)
        alpha_paste(layer, small, x0, y0)
        return
    if kind in ("ellipse", "circle"):
        cx, cy = ctx.to_px(float(el["cx_mm"]), float(el["cy_mm"]))
        rx = ctx.mm_px(float(el.get("rx_mm", el.get("r_mm", 5.0))))
        ry = ctx.mm_px(float(el.get("ry_mm", el.get("r_mm", 5.0))))
        sw = ctx.mm_px(sw_mm)
        S = 3
        pad = int(math.ceil(sw)) + 4
        x0 = math.floor(cx - rx - pad); y0 = math.floor(cy - ry - pad)
        x1 = math.ceil(cx + rx + pad); y1 = math.ceil(cy + ry + pad)
        patch = Image.new("RGBA", ((x1 - x0) * S, (y1 - y0) * S), (0, 0, 0, 0))
        d = ImageDraw.Draw(patch)
        box = [((cx - rx) - x0) * S, ((cy - ry) - y0) * S, ((cx + rx) - x0) * S, ((cy + ry) - y0) * S]
        if fill is not None:
            d.ellipse(box, fill=color_rgba(fill))
        if sw > 0.2:
            d.ellipse(box, outline=color_rgba(stroke), width=max(1, int(round(sw * S))))
        small = patch.resize((x1 - x0, y1 - y0), Image.Resampling.LANCZOS)
        if abs(rotation) > 1e-6:
            small = small.rotate(-rotation, resample=Image.Resampling.BICUBIC, expand=True)
        alpha_paste(layer, small, cx - small.width / 2.0, cy - small.height / 2.0)
        return
    if kind == "polygon":
        pts_mm = el.get("points") or []
        if len(pts_mm) < 3:
            raise ValueError("shape polygon needs >= 3 points")
        pts = [ctx.to_px(float(p[0]), float(p[1])) for p in pts_mm]
        sw = ctx.mm_px(sw_mm)
        S = 3
        pad = int(math.ceil(sw)) + 4
        x0 = math.floor(min(p[0] for p in pts) - pad); y0 = math.floor(min(p[1] for p in pts) - pad)
        x1 = math.ceil(max(p[0] for p in pts) + pad); y1 = math.ceil(max(p[1] for p in pts) + pad)
        patch = Image.new("RGBA", ((x1 - x0) * S, (y1 - y0) * S), (0, 0, 0, 0))
        d = ImageDraw.Draw(patch)
        lp = [((p[0] - x0) * S, (p[1] - y0) * S) for p in pts]
        if fill is not None:
            d.polygon(lp, fill=color_rgba(fill))
        if sw > 0.2:
            d.line(lp + [lp[0]], fill=color_rgba(stroke), width=max(1, int(round(sw * S))), joint="curve")
        small = patch.resize((x1 - x0, y1 - y0), Image.Resampling.LANCZOS)
        alpha_paste(layer, small, x0, y0)
        return
    raise ValueError(f"unknown shape kind '{kind}' (rect / line / ellipse / polygon)")


# --------------------------------------------------------------------------
# furniture: page numbers + running heads
# --------------------------------------------------------------------------
def draw_furniture(layer: Image.Image, page: dict, ctx) -> None:
    W, H = ctx.trim_w_mm, ctx.trim_h_mm
    outer_right = (ctx.number is None) or (ctx.number % 2 == 1)   # right-bound tankobon: odd = recto (right)

    # ---- running head (书眉) ------------------------------------------------
    rh = page.get("running_head")
    if isinstance(rh, str):
        rh = {"text": rh}
    if isinstance(rh, dict) and rh.get("show", True) and rh.get("text"):
        side = rh.get("side", "auto")
        if side == "auto":
            side = "right" if outer_right else "left"
        offset = float(rh.get("offset_mm", 4.8))
        y_mm = float(rh.get("y_mm", 2.65))
        if "x_mm" in rh:
            x_mm = float(rh["x_mm"])
        elif side == "left":
            x_mm = offset
        elif side == "center":
            x_mm = W / 2.0
        else:
            x_mm = W - offset
        align = "center" if side == "center" else ("right" if side == "right" else "left")
        x_px, y_px = ctx.to_px(x_mm, y_mm)
        size_px = ctx.mm_px(float(rh.get("size_mm", 2.25)))
        draw_tracked_text(layer, str(rh["text"]), rh.get("font", "serif-semibold"), size_px, x_px, y_px,
                          rh.get("color", "#1b1b1b"), float(rh.get("tracking_em", 0.16)), align)

    # ---- page number (页码) ------------------------------------------------
    pn = page.get("page_number")
    if "page_number" not in page:
        show = ctx.role in ("story", "page") and ctx.number is not None
        spec = {}
    elif pn is True:
        show, spec = True, {}
    elif not pn:
        show, spec = False, {}
    elif isinstance(pn, dict):
        show, spec = bool(pn.get("show", True)), pn
    else:
        show, spec = False, {}
    if not show or ctx.number is None:
        return
    side = spec.get("side", "auto")
    if side == "auto":
        side = "right" if outer_right else "left"
    offset = float(spec.get("offset_mm", 4.8))
    y_mm = float(spec.get("y_mm", H - float(spec.get("bottom_offset_mm", 3.8))))
    if "x_mm" in spec:
        x_mm = float(spec["x_mm"])
        align = spec.get("align", "center")
    elif side == "left":
        x_mm, align = offset, "left"
    elif side == "center":
        x_mm, align = W / 2.0, "center"
    else:
        x_mm, align = W - offset, "right"
    fmt = spec.get("format", "plain")
    txt = f"{ctx.number:03d}" if fmt == "pad3" else str(ctx.number)
    txt = f"{spec.get('prefix', '')}{txt}{spec.get('suffix', '')}"
    x_px, y_px = ctx.to_px(x_mm, y_mm)
    size_px = ctx.mm_px(float(spec.get("size_mm", 3.2)))
    draw_tracked_text(layer, txt, spec.get("font", "georgia"), size_px, x_px, y_px,
                      spec.get("color", "#1c1c1c"), float(spec.get("tracking_em", 0.06)), align)

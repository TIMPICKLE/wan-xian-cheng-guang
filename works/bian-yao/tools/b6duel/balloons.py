"""Manga balloons: speech ovals/circles with tails, spiky shout bursts, thought
clouds with trailing dots and rectangular narration boxes.

Every balloon is drawn as a supersampled RGBA patch (anti-aliased fill + ink
outline) and then auto-fits vertical (default) or horizontal CJK text inside an
ellipse / rectangle safe region.
"""
from __future__ import annotations

import math
import random
from typing import List, Optional, Sequence, Tuple

from PIL import Image, ImageChops, ImageDraw

from .typography import (EllipseRegion, RectRegion, TextOverflowError, draw_placements,
                         fit_text_in_region)
from .util import alpha_paste, color_rgba

Point = Tuple[float, float]


def _quad(p0: Point, c: Point, p1: Point, n: int = 22) -> List[Point]:
    pts = []
    for i in range(n + 1):
        t = i / n
        mt = 1 - t
        pts.append((mt * mt * p0[0] + 2 * mt * t * c[0] + t * t * p1[0],
                    mt * mt * p0[1] + 2 * mt * t * c[1] + t * t * p1[1]))
    return pts


def _norm(v: Point) -> Point:
    l = math.hypot(v[0], v[1]) or 1.0
    return (v[0] / l, v[1] / l)


def tail_geometry(spec: dict, ctx, cx: float, cy: float, rx: float, ry: float,
                  base_scale: float = 1.0) -> Optional[dict]:
    """Compute a curved pointed tail from the ellipse boundary to its tip."""
    tail = spec.get("tail")
    if not tail:
        return None
    if "tip_mm" in tail:
        tip = ctx.to_px(float(tail["tip_mm"][0]), float(tail["tip_mm"][1]))
    else:
        ang = math.radians(float(tail.get("angle", 90.0)))
        length = ctx.mm_px(float(tail.get("length_mm", 8.0)))
        tip = (cx + math.cos(ang) * (rx * base_scale + length), cy + math.sin(ang) * (ry * base_scale + length))
    dx, dy = tip[0] - cx, tip[1] - cy
    if math.hypot(dx, dy) < 1e-3:
        return None
    phi = math.atan2(dy, dx)
    base = (cx + rx * base_scale * math.cos(phi), cy + ry * base_scale * math.sin(phi))
    bw_px = ctx.mm_px(float(tail["width_mm"])) if "width_mm" in tail else 0.5 * min(rx, ry)
    half = bw_px / 2.0
    tang = _norm((-rx * math.sin(phi), ry * math.cos(phi)))
    b1 = (base[0] + tang[0] * half, base[1] + tang[1] * half)
    b2 = (base[0] - tang[0] * half, base[1] - tang[1] * half)
    ax, ay = tip[0] - base[0], tip[1] - base[1]
    alen = math.hypot(ax, ay)
    curve = float(tail.get("curve", 0.18))
    perp = (-ay / (alen or 1.0), ax / (alen or 1.0))
    off = (perp[0] * curve * alen, perp[1] * curve * alen)
    c1 = ((b1[0] + tip[0]) / 2.0 + off[0], (b1[1] + tip[1]) / 2.0 + off[1])
    c2 = ((b2[0] + tip[0]) / 2.0 + off[0], (b2[1] + tip[1]) / 2.0 + off[1])
    return {"b1": b1, "b2": b2, "c1": c1, "c2": c2, "tip": tip, "phi": phi, "base": base, "half": half}


def _draw_tail_ss(draw: ImageDraw.ImageDraw, tg: dict, ox: float, oy: float, S: float,
                  fill, stroke, sw_ss: int) -> None:
    def L(p):
        return ((p[0] - ox) * S, (p[1] - oy) * S)
    side1 = _quad(L(tg["b1"]), L(tg["c1"]), L(tg["tip"]))
    side2 = _quad(L(tg["b2"]), L(tg["c2"]), L(tg["tip"]))
    poly = side1 + side2[::-1]
    draw.polygon(poly, fill=fill)
    w = max(1, sw_ss)
    draw.line(side1, fill=stroke, width=w, joint="curve")
    draw.line(side2, fill=stroke, width=w, joint="curve")


def _finish_patch(layer: Image.Image, patch: Image.Image, x0: float, y0: float, S: int) -> None:
    w = max(1, int(round(patch.width / S)))
    h = max(1, int(round(patch.height / S)))
    small = patch.resize((w, h), Image.Resampling.LANCZOS)
    alpha_paste(layer, small, x0, y0)


def _bounds(points: Sequence[Point], pad: float) -> Tuple[float, float, float, float]:
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    return (math.floor(min(xs) - pad), math.floor(min(ys) - pad), math.ceil(max(xs) + pad), math.ceil(max(ys) + pad))


def _fit_and_draw_text(layer: Image.Image, spec: dict, ctx, region) -> None:
    text = str(spec.get("text", ""))
    if not text.strip():
        return
    alias = spec.get("font", "serif-bold")
    max_px = ctx.mm_px(float(spec.get("font_size_mm", 4.2)))
    min_px = ctx.mm_px(float(spec.get("min_font_size_mm", float(spec.get("font_size_mm", 4.2)) * 0.68)))
    direction = spec.get("direction", "vertical")
    fit = fit_text_in_region(
        text, alias, max_px, min_px, region, direction,
        line_spacing=float(spec.get("line_spacing", 1.16)),
        hanging=bool(spec.get("hanging", True)),
        tcy=bool(spec.get("tcy", True)),
        strict_jp=bool(spec.get("strict_jp", False)),
        valign=spec.get("valign"), align=spec.get("align"),
    )
    if fit is None:
        raise TextOverflowError(
            f"text does not fit in balloon even at {min_px / ctx.mm_px(1.0):.2f}mm: {text!r} "
            f"(region {type(region).__name__})")
    color = spec.get("text_color", spec.get("color", "#141414"))
    outline = spec.get("text_outline") or {}
    sw = int(round(ctx.mm_px(float(outline.get("width_mm", 0.0))))) if outline else 0
    draw_placements(layer, fit.placements, fit.font, fit.size_px, alias, color, sw,
                    outline.get("color", "#ffffff") if outline else None,
                    vertical=(direction != "horizontal"))
    return fit


def _fit_and_draw_text_measured(layer: Image.Image, spec: dict, ctx, region):
    """Like :func:`_fit_and_draw_text` but returns the TextFit (or None for empty text)."""
    text = str(spec.get("text", ""))
    if not text.strip():
        return None
    return _fit_and_draw_text(layer, spec, ctx, region)


# --------------------------------------------------------------------------
# speech / ellipse / circle
# --------------------------------------------------------------------------
def draw_speech_balloon(layer: Image.Image, spec: dict, ctx) -> None:
    cx, cy = ctx.to_px(float(spec["cx_mm"]), float(spec["cy_mm"]))
    rx = ctx.mm_px(float(spec.get("rx_mm", spec.get("r_mm", 10.0))))
    ry = ctx.mm_px(float(spec.get("ry_mm", spec.get("r_mm", spec.get("rx_mm", 10.0)))))
    bare = spec.get("draw_shape", spec.get("shape", True)) is False
    if bare:
        # b6duel: the balloon outline is already drawn in the generated art —
        # only fit and set the lettering inside (cx/cy/rx/ry describe the safe area).
        pad = ctx.mm_px(float(spec.get("padding_mm", 0.6)))
        _fit_and_draw_text(layer, spec, ctx, EllipseRegion(cx, cy, rx - pad, ry - pad))
        return
    fill = color_rgba(spec.get("fill", "#ffffff"))
    stroke = color_rgba(spec.get("stroke", "#141414"))
    sw = ctx.mm_px(float(spec.get("stroke_mm", 0.6)))
    S = 3
    tg = tail_geometry(spec, ctx, cx, cy, rx, ry, 1.0)
    pts = [(cx - rx, cy - ry), (cx + rx, cy + ry)]
    if tg:
        pts += [tg["b1"], tg["b2"], tg["tip"], tg["c1"], tg["c2"]]
    x0, y0, x1, y1 = _bounds(pts, sw + 4)
    patch = Image.new("RGBA", ((x1 - x0) * S, (y1 - y0) * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(patch)
    if tg:
        _draw_tail_ss(d, tg, x0, y0, S, fill, stroke, int(round(sw * S)))
    box = [((cx - rx) - x0) * S, ((cy - ry) - y0) * S, ((cx + rx) - x0) * S, ((cy + ry) - y0) * S]
    d.ellipse(box, fill=fill)
    d.ellipse(box, outline=stroke, width=max(1, int(round(sw * S))))
    _finish_patch(layer, patch, x0, y0, S)
    pad = ctx.mm_px(float(spec.get("padding_mm", 2.0)))
    region = EllipseRegion(cx, cy, rx - pad, ry - pad)
    _fit_and_draw_text(layer, spec, ctx, region)


def draw_circle_balloon(layer: Image.Image, spec: dict, ctx) -> None:
    spec = dict(spec)
    if "r_mm" in spec:
        spec.setdefault("rx_mm", spec["r_mm"])
        spec.setdefault("ry_mm", spec["r_mm"])
    draw_speech_balloon(layer, spec, ctx)


# --------------------------------------------------------------------------
# shout / spiky burst
# --------------------------------------------------------------------------
def burst_polygon(cx: float, cy: float, rx: float, ry: float, spec: dict, rng: random.Random) -> List[Point]:
    n = max(5, int(spec.get("spikes", 16)))
    inner = float(spec.get("inner", 0.80))
    jitter = float(spec.get("jitter", 0.18)) * 0.7
    rot = math.radians(float(spec.get("rotation", 0.0)))
    extra = float(spec.get("spike_len", 1.0)) - 1.0
    base = 2.0 * math.pi / n
    angles = [rot + i * base + rng.uniform(-0.28, 0.28) * base for i in range(n)]
    pts: List[Point] = []
    for i in range(n):
        a_out = angles[i]
        a_next = angles[(i + 1) % n] + (2.0 * math.pi if i == n - 1 else 0.0)
        a_in = (a_out + a_next) / 2.0
        ro = 1.0 + rng.uniform(-jitter, jitter) + extra
        ri = inner * (1.0 + rng.uniform(-jitter, jitter) * 0.5)
        pts.append((cx + rx * ro * math.cos(a_out), cy + ry * ro * math.sin(a_out)))
        pts.append((cx + rx * ri * math.cos(a_in), cy + ry * ri * math.sin(a_in)))
    return pts


def draw_burst_balloon(layer: Image.Image, spec: dict, ctx) -> None:
    cx, cy = ctx.to_px(float(spec["cx_mm"]), float(spec["cy_mm"]))
    rx = ctx.mm_px(float(spec.get("rx_mm", spec.get("r_mm", 10.0))))
    ry = ctx.mm_px(float(spec.get("ry_mm", spec.get("r_mm", spec.get("rx_mm", 10.0)))))
    inner = float(spec.get("inner", 0.80))
    if spec.get("draw_shape", spec.get("shape", True)) is False:
        pad = ctx.mm_px(float(spec.get("padding_mm", 0.6)))
        scale = inner * 0.86
        _fit_and_draw_text(layer, spec, ctx, EllipseRegion(cx, cy, rx * scale - pad, ry * scale - pad))
        return
    fill = color_rgba(spec.get("fill", "#ffffff"))
    stroke = color_rgba(spec.get("stroke", "#141414"))
    sw = ctx.mm_px(float(spec.get("stroke_mm", 0.65)))
    S = 3
    rng = random.Random(int(spec.get("seed", 7)))
    poly = burst_polygon(cx, cy, rx, ry, spec, rng)
    tg = tail_geometry(spec, ctx, cx, cy, rx, ry, inner)
    pts = list(poly) + [(cx - rx * 1.15, cy - ry * 1.15), (cx + rx * 1.15, cy + ry * 1.15)]
    if tg:
        pts += [tg["b1"], tg["b2"], tg["tip"], tg["c1"], tg["c2"]]
    x0, y0, x1, y1 = _bounds(pts, sw + 5)
    patch = Image.new("RGBA", ((x1 - x0) * S, (y1 - y0) * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(patch)
    if tg:
        _draw_tail_ss(d, tg, x0, y0, S, fill, stroke, int(round(sw * S)))
    lp = [((p[0] - x0) * S, (p[1] - y0) * S) for p in poly]
    d.polygon(lp, fill=fill)
    d.line(lp + [lp[0]], fill=stroke, width=max(1, int(round(sw * S))), joint="curve")
    _finish_patch(layer, patch, x0, y0, S)
    pad = ctx.mm_px(float(spec.get("padding_mm", 2.0)))
    scale = inner * 0.86
    region = EllipseRegion(cx, cy, rx * scale - pad, ry * scale - pad)
    _fit_and_draw_text(layer, spec, ctx, region)


# --------------------------------------------------------------------------
# thought cloud
# --------------------------------------------------------------------------
def _cloud_parts(cx: float, cy: float, rx: float, ry: float, spec: dict, rng: random.Random):
    bump = min(rx, ry) * float(spec.get("bump_scale", 0.26))
    n = max(6, int(spec.get("bumps", 14)))
    rot = math.radians(float(spec.get("rotation", 0.0)))
    circles = []
    for i in range(n):
        a = rot + 2.0 * math.pi * i / n + rng.uniform(-0.08, 0.08) * (2.0 * math.pi / n)
        rr = bump * rng.uniform(0.82, 1.18)
        px = cx + rx * math.cos(a)
        py = cy + ry * math.sin(a)
        circles.append((px, py, rr))
    # a few filler bumps along the tighter axis for a fluffier silhouette
    for i in range(max(0, n // 2 - 3)):
        a = rot + (i + 0.5) * 2.0 * math.pi / max(1, n // 2 - 3)
        rr = bump * 0.9
        circles.append((cx + rx * 0.72 * math.cos(a), cy + ry * 0.72 * math.sin(a), rr))
    return circles, bump


def draw_thought_balloon(layer: Image.Image, spec: dict, ctx) -> None:
    cx, cy = ctx.to_px(float(spec["cx_mm"]), float(spec["cy_mm"]))
    rx = ctx.mm_px(float(spec.get("rx_mm", spec.get("r_mm", 10.0))))
    ry = ctx.mm_px(float(spec.get("ry_mm", spec.get("r_mm", spec.get("rx_mm", 10.0)))))
    if spec.get("draw_shape", spec.get("shape", True)) is False:
        pad = ctx.mm_px(float(spec.get("padding_mm", 0.8)))
        _fit_and_draw_text(layer, spec, ctx, EllipseRegion(cx, cy, rx * 0.84 - pad, ry * 0.84 - pad))
        return
    fill = color_rgba(spec.get("fill", "#ffffff"))
    stroke = color_rgba(spec.get("stroke", "#141414"))
    sw = ctx.mm_px(float(spec.get("stroke_mm", 0.6)))
    S = 3
    rng = random.Random(int(spec.get("seed", 11)))
    circles, bump = _cloud_parts(cx, cy, rx, ry, spec, rng)
    maxb = bump * 1.25
    pts = [(cx - rx - maxb, cy - ry - maxb), (cx + rx + maxb, cy + ry + maxb)]
    # trailing thought dots
    tail = spec.get("tail")
    dots = []
    if tail:
        if "tip_mm" in tail:
            tip = ctx.to_px(float(tail["tip_mm"][0]), float(tail["tip_mm"][1]))
        else:
            ang = math.radians(float(tail.get("angle", 90.0)))
            length = ctx.mm_px(float(tail.get("length_mm", 8.0)))
            tip = (cx + math.cos(ang) * (rx + maxb + length), cy + math.sin(ang) * (ry + maxb + length))
        ux, uy = tip[0] - cx, tip[1] - cy
        dist = math.hypot(ux, uy) or 1.0
        ux, uy = ux / dist, uy / dist
        edge = 1.0 / math.sqrt((ux / rx) ** 2 + (uy / ry) ** 2) + bump * 0.95
        tipdist = max(dist, edge + 2.0 * bump * 0.5)
        sc = min(rx, ry)
        for frac, rr in ((0.30, sc * 0.24), (0.62, sc * 0.155), (0.88, sc * 0.09)):
            dd = edge + (tipdist - edge) * frac
            dots.append((cx + ux * dd, cy + uy * dd, rr))
            pts.append((cx + ux * dd - rr, cy + uy * dd - rr))
            pts.append((cx + ux * dd + rr, cy + uy * dd + rr))
    x0, y0, x1, y1 = _bounds(pts, sw + 4)
    patch = Image.new("RGBA", ((x1 - x0) * S, (y1 - y0) * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(patch)
    sw_ss = max(1, int(round(sw * S)))
    # trail dots: outline then fill (double-width outline, fill covers inner half)
    for (dx, dy, rr) in dots:
        b = [((dx - rr) - x0) * S, ((dy - rr) - y0) * S, ((dx + rr) - x0) * S, ((dy + rr) - y0) * S]
        d.ellipse(b, fill=fill, outline=stroke, width=sw_ss)
    # cloud: outline pass (2x width) then fill pass
    all_c = [(cx, cy, None)] + [(c[0], c[1], c[2]) for c in circles]
    for (px, py, rr) in all_c:
        if rr is None:
            b = [((px - rx) - x0) * S, ((py - ry) - y0) * S, ((px + rx) - x0) * S, ((py + ry) - y0) * S]
        else:
            b = [((px - rr) - x0) * S, ((py - rr) - y0) * S, ((px + rr) - x0) * S, ((py + rr) - y0) * S]
        d.ellipse(b, outline=stroke, width=sw_ss * 2)
    for (px, py, rr) in all_c:
        if rr is None:
            b = [((px - rx) - x0) * S, ((py - ry) - y0) * S, ((px + rx) - x0) * S, ((py + ry) - y0) * S]
        else:
            b = [((px - rr) - x0) * S, ((py - rr) - y0) * S, ((px + rr) - x0) * S, ((py + rr) - y0) * S]
        d.ellipse(b, fill=fill)
    _finish_patch(layer, patch, x0, y0, S)
    pad = ctx.mm_px(float(spec.get("padding_mm", 1.6)))
    region = EllipseRegion(cx, cy, rx * 0.84 - pad, ry * 0.84 - pad)
    _fit_and_draw_text(layer, spec, ctx, region)


# --------------------------------------------------------------------------
# narration / caption box
# --------------------------------------------------------------------------
def draw_rounded_box(layer: Image.Image, ctx, x_mm: float, y_mm: float, w_mm: float, h_mm: float,
                     fill, stroke, stroke_mm: float, radius_mm: float = 0.0, rotation: float = 0.0) -> None:
    x0p, y0p = ctx.to_px(x_mm, y_mm)
    wp, hp = ctx.mm_px(w_mm), ctx.mm_px(h_mm)
    sw = ctx.mm_px(stroke_mm) if stroke is not None else 0.0
    S = 3
    pad = math.ceil(sw + 3)
    pw, ph = math.ceil(wp) + 2 * pad, math.ceil(hp) + 2 * pad
    patch = Image.new("RGBA", (pw * S, ph * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(patch)
    box = [pad * S, pad * S, (pad + wp) * S, (pad + hp) * S]
    rad = ctx.mm_px(radius_mm) * S if radius_mm else 0
    fill_rgba = color_rgba(fill) if fill is not None else None
    if fill is not None and not isinstance(fill, tuple):
        fill_rgba = color_rgba(fill)
    outline_rgba = (color_rgba(stroke) if not isinstance(stroke, tuple) else stroke) if stroke is not None else None
    if rad > 0:
        d.rounded_rectangle(box, radius=rad, fill=fill_rgba, outline=outline_rgba, width=max(1, int(round(sw * S))))
    else:
        d.rectangle(box, fill=fill_rgba, outline=outline_rgba, width=max(1, int(round(sw * S))))
    small = patch.resize((pw, ph), Image.Resampling.LANCZOS)
    if abs(rotation) > 1e-6:
        # pivot around box centre (with padding)
        small = small.rotate(-rotation, resample=Image.Resampling.BICUBIC, expand=True)
    cx = x0p + wp / 2.0
    cy = y0p + hp / 2.0
    alpha_paste(layer, small, cx - small.width / 2.0, cy - small.height / 2.0)


def draw_narration(layer: Image.Image, spec: dict, ctx) -> None:
    x = float(spec["x_mm"]); y = float(spec["y_mm"])
    w = float(spec["w_mm"]); h = float(spec["h_mm"])
    if spec.get("draw_shape", spec.get("shape", True)) is False:
        # narration/caption box already exists in the art; set text only
        x0p, y0p = ctx.to_px(x, y)
        wp, hp = ctx.mm_px(w), ctx.mm_px(h)
        pad = ctx.mm_px(float(spec.get("padding_mm", 0.8)))
        region = RectRegion(x0p + pad, y0p + pad, x0p + wp - pad, y0p + hp - pad)
        _fit_and_draw_text(layer, spec, ctx, region)
        return
    fill = spec.get("fill", "#fffdf6")
    stroke = spec.get("stroke", "#141414")
    sw_mm = float(spec.get("stroke_mm", 0.55))
    radius = float(spec.get("radius_mm", 0.0))
    rotation = float(spec.get("rotation", 0.0))
    if spec.get("shadow"):
        sh = spec["shadow"]
        draw_rounded_box(layer, ctx, x + float(sh.get("dx_mm", 0.8)), y + float(sh.get("dy_mm", 0.8)), w, h,
                         sh.get("color", "#000000"), None, 0.0, radius, rotation)
    draw_rounded_box(layer, ctx, x, y, w, h, fill, stroke, sw_mm if stroke is not None else 0.0, radius, rotation)
    if stroke is None:
        # still allow fill-only boxes (stroke=None misses outline) -> handled above
        pass
    x0p, y0p = ctx.to_px(x, y)
    wp, hp = ctx.mm_px(w), ctx.mm_px(h)
    pad = ctx.mm_px(float(spec.get("padding_mm", 2.0)))
    region = RectRegion(x0p + pad, y0p + pad, x0p + wp - pad, y0p + hp - pad)
    _fit_and_draw_text(layer, spec, ctx, region)


# --------------------------------------------------------------------------
# badge (seal / roundel / label) — small filled shape with fitted text
# --------------------------------------------------------------------------
def draw_badge(layer: Image.Image, spec: dict, ctx) -> None:
    shape = spec.get("shape", "rect")
    fill = spec.get("fill", "#b3261e")
    stroke = spec.get("stroke", fill)
    sw_mm = float(spec.get("stroke_mm", 0.0))
    rotation = float(spec.get("rotation", 0.0))
    pad = ctx.mm_px(float(spec.get("padding_mm", 1.4)))
    if shape == "circle":
        cx, cy = ctx.to_px(float(spec["cx_mm"]), float(spec["cy_mm"]))
        r = ctx.mm_px(float(spec.get("r_mm", spec.get("rx_mm", 6.0))))
        rx = ctx.mm_px(float(spec.get("rx_mm", spec.get("r_mm", 6.0))))
        ry = ctx.mm_px(float(spec.get("ry_mm", spec.get("r_mm", 6.0))))
        tmp = {"cx_mm": spec["cx_mm"], "cy_mm": spec["cy_mm"], "rx_mm": rx / ctx.mm_px(1.0),
               "ry_mm": ry / ctx.mm_px(1.0), "fill": fill, "stroke": stroke if sw_mm > 0 else fill,
               "stroke_mm": sw_mm}
        draw_speech_balloon_shape_only(layer, tmp, ctx)
        region = EllipseRegion(cx, cy, rx - pad, ry - pad)
    else:
        x = float(spec["x_mm"]); y = float(spec["y_mm"]); w = float(spec["w_mm"]); h = float(spec["h_mm"])
        rad = float(spec.get("radius_mm", 1.6 if shape == "seal" else 0.0))
        draw_rounded_box(layer, ctx, x, y, w, h, fill, stroke if sw_mm > 0 else fill, max(sw_mm, 0.01), rad, rotation)
        x0p, y0p = ctx.to_px(x, y); wp, hp = ctx.mm_px(w), ctx.mm_px(h)
        region = RectRegion(x0p + pad, y0p + pad, x0p + wp - pad, y0p + hp - pad)
    _fit_and_draw_text(layer, spec, ctx, region)


def draw_gradient_rect(layer: Image.Image, ctx, x_mm: float, y_mm: float, w_mm: float, h_mm: float,
                       gradient: dict, radius_mm: float = 0.0, rotation: float = 0.0) -> None:
    """Linear gradient rectangle with per-stop alpha (used for cover scrims / sky bands).

    gradient = {"colors": ["#rrggbb[aa]", ...], "direction": "horizontal" | "vertical"}
    """
    import numpy as np
    x0p, y0p = ctx.to_px(x_mm, y_mm)
    pw, ph = max(1, int(round(ctx.mm_px(w_mm)))), max(1, int(round(ctx.mm_px(h_mm))))
    cols = [color_rgba(c) for c in (gradient.get("colors") or ["#00000000", "#00000000"])]
    direction = gradient.get("direction", "vertical")
    n = pw if direction == "horizontal" else ph
    t = np.linspace(0.0, 1.0, n, dtype=np.float32)
    stops = np.linspace(0.0, 1.0, len(cols), dtype=np.float32)
    strip = np.stack([np.interp(t, stops, [c[ch] for c in cols]) for ch in range(4)], axis=-1)  # (n, 4)
    if direction == "horizontal":
        arr = np.broadcast_to(strip[None, :, :], (ph, pw, 4)).astype(np.uint8)
    else:
        arr = np.broadcast_to(strip[:, None, :], (ph, pw, 4)).astype(np.uint8)
    rgba = Image.fromarray(arr, "RGBA")
    if radius_mm > 0:
        mask = Image.new("L", (pw, ph), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, pw - 1, ph - 1], radius=ctx.mm_px(radius_mm), fill=255)
        rgba.putalpha(ImageChops.multiply(rgba.getchannel("A"), mask))
    if abs(rotation) > 1e-6:
        rgba = rgba.rotate(-rotation, resample=Image.Resampling.BICUBIC, expand=True)
        alpha_paste(layer, rgba, x0p + pw / 2.0 - rgba.width / 2.0, y0p + ph / 2.0 - rgba.height / 2.0)
    else:
        alpha_paste(layer, rgba, x0p, y0p)


def draw_speech_balloon_shape_only(layer: Image.Image, spec: dict, ctx) -> None:
    cx, cy = ctx.to_px(float(spec["cx_mm"]), float(spec["cy_mm"]))
    rx = ctx.mm_px(float(spec.get("rx_mm", 10.0)))
    ry = ctx.mm_px(float(spec.get("ry_mm", 10.0)))
    fill = color_rgba(spec.get("fill", "#ffffff"))
    stroke = color_rgba(spec.get("stroke", "#141414"))
    sw = ctx.mm_px(float(spec.get("stroke_mm", 0.6)))
    S = 3
    x0, y0, x1, y1 = _bounds([(cx - rx, cy - ry), (cx + rx, cy + ry)], sw + 4)
    patch = Image.new("RGBA", ((x1 - x0) * S, (y1 - y0) * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(patch)
    box = [((cx - rx) - x0) * S, ((cy - ry) - y0) * S, ((cx + rx) - x0) * S, ((cy + ry) - y0) * S]
    d.ellipse(box, fill=fill)
    if sw > 0.2:
        d.ellipse(box, outline=stroke, width=max(1, int(round(sw * S))))
    _finish_patch(layer, patch, x0, y0, S)


# --------------------------------------------------------------------------
# dispatcher
# --------------------------------------------------------------------------
def draw_balloon(layer: Image.Image, spec: dict, ctx) -> None:
    style = spec.get("style", "speech")
    if style in ("speech", "ellipse", "oval", "whisper"):
        draw_speech_balloon(layer, spec, ctx)
    elif style in ("circle", "round"):
        draw_circle_balloon(layer, spec, ctx)
    elif style in ("shout", "burst", "spiky", "scream"):
        draw_burst_balloon(layer, spec, ctx)
    elif style in ("thought", "cloud", "think"):
        draw_thought_balloon(layer, spec, ctx)
    elif style in ("narration", "caption", "box", "note"):
        draw_narration(layer, spec, ctx)
    else:
        raise ValueError(f"unknown balloon style '{style}' (use speech/circle/shout/thought/narration)")

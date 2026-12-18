"""Overlay FX for card-duel manga (b6duel extension).

Element types handled here (dispatched from :mod:`b6duel.elements`):

``focus_lines``
    Concentration lines (集中線, ``mode:"radial"``) radiating from a focal point
    with a clear centre, or parallel speed streaks (流線, ``mode:"parallel"``).
    Drawn as anti-aliased wedges onto the page layer in page-mm coordinates.

``impact``
    Stylised action flashes that sit *behind* lettering or over a hit:
    ``shape:"burst"`` (starburst), ``"ring"`` (shock-wave ring, optional dashes)
    or ``"flash"`` (soft radial glow). Supports solid colours or linear gradients.

Everything here is pure Pillow/numpy and deterministic for a given ``seed``.
"""
from __future__ import annotations

import math
import random
from typing import List, Optional, Sequence, Tuple

import numpy as np
from PIL import Image, ImageChops, ImageDraw

from .util import alpha_paste, alpha_paste_center, clamp, color_rgba, gradient_stops

Point = Tuple[float, float]


# --------------------------------------------------------------------------
# small shared helpers
# --------------------------------------------------------------------------
def _linear_gradient_rgba(w: int, h: int, gradient: dict) -> Image.Image:
    """RGBA linear gradient tile (``gradient = {colors:[...], direction}``)."""
    cols = [color_rgba(c) for c in (gradient.get("colors") or ["#ffffff", "#cccccc"])]
    direction = gradient.get("direction", "vertical")
    n = max(1, w if direction == "horizontal" else h)
    t = np.linspace(0.0, 1.0, n, dtype=np.float32)
    stops = np.linspace(0.0, 1.0, len(cols), dtype=np.float32)
    strip = np.stack([np.interp(t, stops, [c[ch] for c in cols]) for ch in range(4)], axis=-1)  # (n,4)
    if direction == "horizontal":
        arr = np.broadcast_to(strip[None, :, :], (h, w, 4)).astype(np.uint8)
    else:
        arr = np.broadcast_to(strip[:, None, :], (h, w, 4)).astype(np.uint8)
    return Image.fromarray(np.ascontiguousarray(arr), "RGBA")


def _solid_rgba(size: Tuple[int, int], color) -> Image.Image:
    c = color_rgba(color)
    return Image.new("RGBA", size, c)


def _luminance_tint(color: str, alpha: float) -> Tuple[int, int, int, int]:
    c = color_rgba(color, alpha)
    return c


def _finish(patch: Image.Image, layer: Image.Image, x: float, y: float, S: int,
            rotation: float = 0.0, center: Optional[Point] = None) -> None:
    """Down-sample a supersampled RGBA patch, optionally rotate about its centre and paste."""
    w = max(1, int(round(patch.width / S)))
    h = max(1, int(round(patch.height / S)))
    small = patch.resize((w, h), Image.Resampling.LANCZOS)
    if abs(rotation) > 1e-6:
        small = small.rotate(-rotation, resample=Image.Resampling.BICUBIC, expand=True)
        if center is not None:
            alpha_paste_center(layer, small, center[0], center[1])
        else:
            alpha_paste(layer, small, x + (w - small.width) / 2.0, y + (h - small.height) / 2.0)
    else:
        alpha_paste(layer, small, x, y)


# --------------------------------------------------------------------------
# focus_lines (集中線 / 流線)
# --------------------------------------------------------------------------
def draw_focus_lines(layer: Image.Image, spec: dict, ctx) -> None:
    mode = str(spec.get("mode", "radial")).lower()
    if mode in ("parallel", "streak", "streaks", "lines"):
        _draw_parallel_lines(layer, spec, ctx)
        return
    if mode not in ("radial", "concentration", "focus", "burst"):
        raise ValueError(f"unknown focus_lines mode '{mode}' (radial / parallel)")

    W, H = layer.size
    cx, cy = ctx.to_px(float(spec["cx_mm"]), float(spec["cy_mm"]))
    S = 2
    rng = random.Random(int(spec.get("seed", 37)))
    count = max(4, int(spec.get("count", 96)))
    thickness = ctx.mm_px(float(spec.get("thickness_mm", 0.42)))
    inner_w = ctx.mm_px(float(spec.get("inner_width_mm", 0.0)))
    spread = float(spec.get("spread", 0.18))

    outer_mm = spec.get("outer_mm")
    if outer_mm:
        R = ctx.mm_px(float(outer_mm))
    else:
        R = max(math.hypot(cx, cy), math.hypot(W - cx, cy), math.hypot(cx, H - cy), math.hypot(W - cx, H - cy)) * 1.06

    if spec.get("inner_mm") is not None:
        r0 = ctx.mm_px(float(spec["inner_mm"]))
    else:
        r0 = R * float(spec.get("inner_ratio", 0.34))
    r0 = clamp(r0, 0.0, R * 0.92)

    # bounding box for the patch (clip a circular outer_mm footprint when given)
    if outer_mm and not spec.get("full_canvas", False):
        x0 = max(0, int(math.floor(cx - R - 4)))
        y0 = max(0, int(math.floor(cy - R - 4)))
        x1 = min(W, int(math.ceil(cx + R + 4)))
        y1 = min(H, int(math.ceil(cy + R + 4)))
    else:
        x0, y0, x1, y1 = 0, 0, W, H
    pw, ph = x1 - x0, y1 - y0
    if pw < 2 or ph < 2:
        return
    col = color_rgba(spec.get("color", "#111111"), float(spec.get("opacity", 1.0)))
    patch = Image.new("RGBA", (pw * S, ph * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(patch)
    lcx, lcy = (cx - x0) * S, (cy - y0) * S
    RS = R * S
    for i in range(count):
        a = 2.0 * math.pi * (i + rng.uniform(-0.42, 0.42)) / count
        start = r0 + rng.uniform(0.0, 1.0) * spread * max(1.0, R - r0)
        if start >= R:
            start = r0
        bw_out = thickness * (0.28 + (rng.random() ** 2) * 2.7) * S
        bw_in = inner_w * rng.uniform(0.35, 1.25) * S if inner_w > 0 else 0.0
        ca, sa = math.cos(a), math.sin(a)
        px, py = -sa, ca  # perpendicular
        ix, iy = lcx + ca * start * S, lcy + sa * start * S
        ox, oy = lcx + ca * RS, lcy + sa * RS
        if bw_in > 0.01:
            poly = [(ix - px * bw_in / 2.0, iy - py * bw_in / 2.0), (ox - px * bw_out / 2.0, oy - py * bw_out / 2.0),
                    (ox + px * bw_out / 2.0, oy + py * bw_out / 2.0), (ix + px * bw_in / 2.0, iy + py * bw_in / 2.0)]
        else:
            poly = [(ix, iy), (ox - px * bw_out / 2.0, oy - py * bw_out / 2.0), (ox + px * bw_out / 2.0, oy + py * bw_out / 2.0)]
        d.polygon(poly, fill=col)
    small = patch.resize((pw, ph), Image.Resampling.LANCZOS)
    alpha_paste(layer, small, x0, y0)


def _draw_parallel_lines(layer: Image.Image, spec: dict, ctx) -> None:
    W, H = layer.size
    angle = math.radians(float(spec.get("angle", 0.0)))
    S = 2
    rng = random.Random(int(spec.get("seed", 53)))
    count = max(2, int(spec.get("count", 46)))
    thickness = ctx.mm_px(float(spec.get("thickness_mm", 0.38)))
    col = color_rgba(spec.get("color", "#111111"), float(spec.get("opacity", 1.0)))
    if all(k in spec for k in ("x_mm", "y_mm", "w_mm", "h_mm")):
        rx0, ry0 = ctx.to_px(float(spec["x_mm"]), float(spec["y_mm"]))
        rx1, ry1 = ctx.to_px(float(spec["x_mm"]) + float(spec["w_mm"]), float(spec["y_mm"]) + float(spec["h_mm"]))
        x0, y0 = max(0, int(math.floor(rx0))), max(0, int(math.floor(ry0)))
        x1, y1 = min(W, int(math.ceil(rx1))), min(H, int(math.ceil(ry1)))
    else:
        x0, y0, x1, y1 = 0, 0, W, H
    pw, ph = x1 - x0, y1 - y0
    if pw < 2 or ph < 2:
        return
    # region centre + extents in the rotated frame; streaks are clipped to the region rect
    rcx, rcy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    ux, uy = math.cos(angle), math.sin(angle)       # along streak direction
    vx, vy = -uy, ux                                 # across
    half_diag = math.hypot(pw, ph) / 2.0
    patch = Image.new("RGBA", (pw * S, ph * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(patch)
    # optional clip: draw streaks on a region-sized tile
    tile = Image.new("RGBA", (pw * S, ph * S), (0, 0, 0, 0))
    td = ImageDraw.Draw(tile)
    tcx, tcy = (rcx - x0) * S, (rcy - y0) * S
    L = half_diag * 2.05
    for i in range(count):
        cross = ((i + rng.uniform(0.15, 0.85)) / count - 0.5) * 2.0 * L * float(spec.get("cover", 0.72))
        w = thickness * (0.25 + (rng.random() ** 2) * 3.0) * S
        # each streak covers a random span along the travel axis; taper to points at both ends
        s_a = rng.uniform(-1.0, 0.55) * half_diag
        s_b = rng.uniform(0.05, 1.0) * half_diag
        if s_b - s_a < 12:
            s_b = s_a + 12
        tilt = rng.uniform(-1.0, 1.0) * math.radians(float(spec.get("tilt_deg", 1.2)))
        ca, sa = math.cos(angle + tilt), math.sin(angle + tilt)
        ax, ay = ca, sa
        bx, by = -uy, ux
        p_a = (tcx + ux * s_a + vx * cross, tcy + uy * s_a + vy * cross)
        p_b = (tcx + ux * s_b + vx * cross, tcy + uy * s_b + vy * cross)
        # slight direction tilt rotates the end point around the start
        ex = p_a[0] + (p_b[0] - p_a[0]) * math.cos(tilt) - (p_b[1] - p_a[1]) * math.sin(tilt)
        ey = p_a[1] + (p_b[0] - p_a[0]) * math.sin(tilt) + (p_b[1] - p_a[1]) * math.cos(tilt)
        mid_s = rng.uniform(0.35, 0.65)
        mx, my = p_a[0] + (ex - p_a[0]) * mid_s, p_a[1] + (ey - p_a[1]) * mid_s
        poly = [(p_a[0], p_a[1]), (mx + bx * w / 2.0, my + by * w / 2.0), (ex, ey), (mx - bx * w / 2.0, my - by * w / 2.0)]
        td.polygon(poly, fill=col)
    # clip tile to region rectangle (in local coords) to respect x/y/w/h
    mask = Image.new("L", tile.size, 0)
    ImageDraw.Draw(mask).rectangle([0, 0, pw * S - 1, ph * S - 1], fill=255)
    r, g, b, a = tile.split()
    a = ImageChops.multiply(a, mask)
    tile = Image.merge("RGBA", (r, g, b, a))
    del patch, d
    small = tile.resize((pw, ph), Image.Resampling.LANCZOS)
    alpha_paste(layer, small, x0, y0)


# --------------------------------------------------------------------------
# impact (burst / ring / flash)
# --------------------------------------------------------------------------
def _burst_points(rx: float, ry: float, spec: dict, rng: random.Random) -> List[Point]:
    n = max(5, int(spec.get("points", spec.get("spikes", 24))))
    inner = float(spec.get("inner", 0.62))
    jitter = float(spec.get("jitter", 0.16))
    extra = float(spec.get("spike_len", 1.0)) - 1.0
    rot = math.radians(float(spec.get("rotation", 0.0)))
    step = 2.0 * math.pi / n
    pts: List[Point] = []
    for i in range(n):
        a_out = rot + i * step + rng.uniform(-0.30, 0.30) * step
        a_next = rot + (i + 1) * step + rng.uniform(-0.30, 0.30) * step
        if i == n - 1:
            a_next = rot + n * step
        a_in = (a_out + a_next) / 2.0
        ro = 1.0 + rng.uniform(-jitter, jitter) + extra
        ri = inner * (1.0 + rng.uniform(-jitter, jitter) * 0.55)
        pts.append((rx * ro * math.cos(a_out), ry * ro * math.sin(a_out)))
        pts.append((rx * ri * math.cos(a_in), ry * ri * math.sin(a_in)))
    return pts


def draw_impact(layer: Image.Image, spec: dict, ctx) -> None:
    shape = str(spec.get("shape", "burst")).lower()
    cx, cy = ctx.to_px(float(spec["cx_mm"]), float(spec["cy_mm"]))
    rx = ctx.mm_px(float(spec.get("rx_mm", spec.get("r_mm", 14.0))))
    ry = ctx.mm_px(float(spec.get("ry_mm", spec.get("r_mm", spec.get("rx_mm", 14.0)))))
    opacity = float(spec.get("opacity", 1.0))
    rotation = float(spec.get("rotation", 0.0))
    if shape in ("flash", "glow"):
        _draw_flash(layer, spec, ctx, cx, cy, rx, ry, opacity)
        return
    if shape in ("ring", "shockwave", "wave"):
        _draw_ring(layer, spec, ctx, cx, cy, rx, ry, opacity, rotation)
        return
    if shape not in ("burst", "star", "starburst"):
        raise ValueError(f"unknown impact shape '{shape}' (burst / ring / flash)")

    S = 2
    rng = random.Random(int(spec.get("seed", 5)))
    pts_rel = _burst_points(rx, ry, spec, rng)
    sw = ctx.mm_px(float(spec.get("stroke_mm", 0.6))) if spec.get("stroke") is not None else 0.0
    ext = max(max(abs(p[0]) for p in pts_rel), max(abs(p[1]) for p in pts_rel)) + 2
    pw = int(math.ceil(2 * ext)) + 4
    ph = int(math.ceil(2 * ext)) + 4
    lc = (pw / 2.0, ph / 2.0)
    # the polygon is generated in screen orientation; rotation is applied afterwards
    pts = [(lc[0] + p[0], lc[1] + p[1]) for p in pts_rel]
    pts_s = [(p[0] * S, p[1] * S) for p in pts]
    mask = Image.new("L", (pw * S, ph * S), 0)
    ImageDraw.Draw(mask).polygon(pts_s, fill=255)
    patch = Image.new("RGBA", (pw * S, ph * S), (0, 0, 0, 0))
    fill = spec.get("fill", "#ffe14a")
    gradient = spec.get("gradient")
    if fill is not None or gradient:
        if gradient:
            fill_img = _linear_gradient_rgba(pw * S, ph * S, gradient)
            fa = fill_img.getchannel("A").point(lambda v: int(v * opacity))
            fill_img.putalpha(ImageChops.multiply(fa, mask))
        else:
            fc = color_rgba(fill, opacity)
            fill_img = Image.new("RGBA", (pw * S, ph * S), (fc[0], fc[1], fc[2], 0))
            fill_img.putalpha(ImageChops.multiply(mask, Image.new("L", mask.size, fc[3])))
        patch.alpha_composite(fill_img)
    if spec.get("stroke") is not None and sw > 0:
        sm = Image.new("L", (pw * S, ph * S), 0)
        ImageDraw.Draw(sm).line(pts_s + [pts_s[0]], fill=255, width=max(1, int(round(sw * S))), joint="curve")
        sc = color_rgba(spec.get("stroke", "#141414"), opacity)
        stroke_img = Image.new("RGBA", (pw * S, ph * S), (sc[0], sc[1], sc[2], 0))
        stroke_img.putalpha(ImageChops.multiply(sm, Image.new("L", sm.size, sc[3])))
        patch.alpha_composite(stroke_img)
    _finish(patch, layer, cx - pw / 2.0, cy - ph / 2.0, S, rotation=rotation, center=(cx, cy))


def _draw_ring(layer: Image.Image, spec: dict, ctx, cx: float, cy: float, rx: float, ry: float,
               opacity: float, rotation: float) -> None:
    S = 2
    if spec.get("inner_rx_mm") is not None:
        irx = ctx.mm_px(float(spec["inner_rx_mm"]))
        iry = ctx.mm_px(float(spec["inner_ry_mm"])) if spec.get("inner_ry_mm") is not None else irx
    else:
        rw_mm = spec.get("ring_width_mm", spec.get("width_mm", 1.4))
        rw = ctx.mm_px(float(rw_mm))
        irx, iry = rx - rw, ry - rw * (ry / max(rx, 1.0))
    pad = 6
    pw = int(math.ceil(2 * (rx + pad)))
    ph = int(math.ceil(2 * (ry + pad)))
    lc = (pw / 2.0, ph / 2.0)
    box = [(lc[0] - rx, lc[1] - ry), (lc[0] + rx, lc[1] + ry)]
    box_s = [box[0][0] * S, box[0][1] * S, box[1][0] * S, box[1][1] * S]
    mask = Image.new("L", (pw * S, ph * S), 0)
    d = ImageDraw.Draw(mask)
    segments = int(spec.get("segments", 0) or 0)
    if segments > 0:
        gap = float(spec.get("gap", 0.28))
        sweep = 360.0 / segments * (1.0 - gap)
        w_px = max(1, int(round((rx - irx) * S)))
        start0 = float(spec.get("rotation", 0.0))
        for k in range(segments):
            a0 = start0 + k * 360.0 / segments
            d.arc(box_s, start=a0, end=a0 + sweep, fill=255, width=w_px)
    else:
        d.ellipse(box_s, fill=255)
        ibox = [(lc[0] - irx) * S, (lc[1] - iry) * S, (lc[0] + irx) * S, (lc[1] + iry) * S]
        if irx > 1 and iry > 1:
            d.ellipse(ibox, fill=0)
    small_mask = mask.resize((pw, ph), Image.Resampling.LANCZOS)
    col = color_rgba(spec.get("fill", spec.get("color", "#ffffff")), opacity)
    tile = Image.new("RGBA", (pw, ph), (col[0], col[1], col[2], 0))
    tile.putalpha(small_mask.point(lambda v: int(v * col[3] / 255)))
    if abs(rotation) > 1e-6:
        tile = tile.rotate(-rotation, resample=Image.Resampling.BICUBIC, expand=True)
    alpha_paste_center(layer, tile, cx, cy)


def _draw_flash(layer: Image.Image, spec: dict, ctx, cx: float, cy: float, rx: float, ry: float,
                opacity: float) -> None:
    W, H = layer.size
    x0 = max(0, int(math.floor(cx - rx)))
    y0 = max(0, int(math.floor(cy - ry)))
    x1 = min(W, int(math.ceil(cx + rx)))
    y1 = min(H, int(math.ceil(cy + ry)))
    if x1 <= x0 or y1 <= y0:
        return
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    rr = np.sqrt(((xx - cx) / max(rx, 1.0)) ** 2 + ((yy - cy) / max(ry, 1.0)) ** 2)
    rr = np.clip(rr, 0.0, 1.0)
    falloff = max(0.2, float(spec.get("falloff", 1.8)))
    a = np.power(1.0 - rr, falloff)
    core = color_rgba(spec.get("core_color", spec.get("fill", "#ffffff")))
    edge = color_rgba(spec.get("edge_color", spec.get("fill", "#ffffff")))
    # tint edge → core by radius
    r = edge[0] + (core[0] - edge[0]) * a
    g = edge[1] + (core[1] - edge[1]) * a
    b = edge[2] + (core[2] - edge[2]) * a
    alpha = (a * opacity * (core[3] / 255.0) * 255.0)
    arr = np.stack([r, g, b, alpha], axis=-1)
    tile = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
    alpha_paste(layer, tile, x0, y0)

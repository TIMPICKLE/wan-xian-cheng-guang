"""Image placement and manga-grade filters (numpy + Pillow).

Placement:  crop (normalised source rect) → contain / cover / stretch fit with
focus & zoom → effects.

Effects:    grayscale/mono or colour, autocontrast percentiles, brightness,
contrast, gamma, unsharp mask, threshold, duotone gradient map, mottled
screentone overlay (dots / lines / cross), true amplitude-modulated halftone
(AM screen), radial focus speedlines (集中線).
"""
from __future__ import annotations

import math
import os
import random
from typing import Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps

from .util import clamp, color_rgb


# --------------------------------------------------------------------------
# loading / placement
# --------------------------------------------------------------------------
def load_image(path: str) -> Image.Image:
    if not os.path.exists(path):
        raise FileNotFoundError(f"image not found: {path}")
    im = Image.open(path)
    im = ImageOps.exif_transpose(im)
    if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
        im = im.convert("RGBA")
        bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
        bg.alpha_composite(im)
        im = bg.convert("RGB")
    elif im.mode != "RGB":
        im = im.convert("RGB")
    return im


def apply_crop(im: Image.Image, crop) -> Image.Image:
    """crop = [x0, y0, x1, y1] normalised (0..1) source rectangle."""
    if not crop:
        return im
    if len(crop) != 4:
        raise ValueError("crop must be [x0, y0, x1, y1] normalised")
    x0, y0, x1, y1 = [float(v) for v in crop]
    w, h = im.size
    px0, py0 = int(round(clamp(x0, 0, 1) * w)), int(round(clamp(y0, 0, 1) * h))
    px1, py1 = int(round(clamp(x1, 0, 1) * w)), int(round(clamp(y1, 0, 1) * h))
    if px1 - px0 < 1 or py1 - py0 < 1:
        raise ValueError(f"empty crop rectangle: {crop}")
    return im.crop((px0, py0, px1, py1))


def fit_to_box(im: Image.Image, tw: int, th: int, fit: str = "cover", focus=(0.5, 0.5),
               zoom: float = 1.0, bg=(255, 255, 255)) -> Image.Image:
    tw, th = max(1, int(tw)), max(1, int(th))
    iw, ih = im.size
    z = max(float(zoom), 0.01)
    fx = clamp(float(focus[0]), 0.0, 1.0)
    fy = clamp(float(focus[1]), 0.0, 1.0)
    if fit in ("cover", "crop", "fill"):
        scale = max(tw / iw, th / ih) * z
        nw, nh = max(tw, int(round(iw * scale))), max(th, int(round(ih * scale)))
        im2 = im.resize((nw, nh), Image.Resampling.LANCZOS)
        left = int(round((nw - tw) * fx))
        top = int(round((nh - th) * fy))
        return im2.crop((left, top, left + tw, top + th))
    if fit in ("contain", "fit"):
        scale = min(tw / iw, th / ih) * z
        nw, nh = max(1, min(tw, int(round(iw * scale)))), max(1, min(th, int(round(ih * scale))))
        im2 = im.resize((nw, nh), Image.Resampling.LANCZOS)
        canvas = Image.new("RGB", (tw, th), bg[:3])
        canvas.paste(im2, (int(round((tw - nw) * fx)), int(round((th - nh) * fy))))
        return canvas
    if fit == "stretch":
        return im.resize((tw, th), Image.Resampling.LANCZOS)
    raise ValueError(f"unknown fit mode '{fit}' (cover / contain / stretch)")


# --------------------------------------------------------------------------
# tonal helpers
# --------------------------------------------------------------------------
def _enhance_gray(g: np.ndarray, params: dict) -> np.ndarray:
    g = g.astype(np.float32)
    if params.get("autocontrast", True):
        lo_p = float(params.get("autocontrast_low", 0.5))
        hi_p = float(params.get("autocontrast_high", 99.5))
        lo, hi = np.percentile(g, lo_p), np.percentile(g, hi_p)
        if hi - lo > 1.0:
            g = (g - lo) * (255.0 / (hi - lo))
    g = np.clip(g, 0, 255)
    gamma = float(params.get("gamma", 1.0))
    if gamma != 1.0:
        g = 255.0 * np.power(np.clip(g / 255.0, 0, 1), 1.0 / gamma)
    brightness = float(params.get("brightness", 1.0))
    if brightness != 1.0:
        g = g * brightness
    contrast = float(params.get("contrast", 1.0))
    if contrast != 1.0:
        g = (g - 127.5) * contrast + 127.5
    g = np.clip(g, 0, 255)
    unsharp = float(params.get("unsharp", 0.0))
    if unsharp > 0:
        img = Image.fromarray(g.astype(np.uint8), "L")
        img = img.filter(ImageFilter.UnsharpMask(radius=float(params.get("unsharp_radius", 1.4)),
                                                 percent=int(unsharp * 100), threshold=2))
        g = np.asarray(img).astype(np.float32)
    if params.get("invert"):
        g = 255.0 - g
    return g


def add_screentone(g: np.ndarray, params: dict) -> np.ndarray:
    """Subtle manga tone lattice weighted to midtones (patterns: dots/lines/cross)."""
    pitch = max(2.0, float(params.get("pitch_px", 6.0)))
    angle = math.radians(float(params.get("angle", 45.0)))
    strength = float(params.get("strength", params.get("opacity", 0.28)))
    pattern = params.get("pattern", "dots")
    h, w = g.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    cs, sn = math.cos(angle), math.sin(angle)
    u = xx * cs + yy * sn
    v = -xx * sn + yy * cs
    cu = 0.5 + 0.5 * np.cos(2.0 * math.pi * u / pitch)
    cv = 0.5 + 0.5 * np.cos(2.0 * math.pi * v / pitch)
    if pattern == "lines":
        n = cv
    elif pattern == "cross":
        n = np.clip(cu + cv - 0.5, 0, 1)
    else:
        n = cu * cv * 1.6
    t = np.clip(g / 255.0, 0, 1)
    weight = 4.0 * t * (1.0 - t)
    lo = float(params.get("shadow_floor", 0.0))
    weight = weight * (1.0 - lo) + lo
    return g - 255.0 * strength * weight * n


def halftone(g: np.ndarray, params: dict) -> np.ndarray:
    """Amplitude-modulated halftone screen: dot radius ∝ darkness."""
    pitch = max(2.0, float(params.get("pitch_px", 5.5)))
    angle = math.radians(float(params.get("angle", 45.0)))
    softness = float(params.get("softness", 0.55))
    h, w = g.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    cs, sn = math.cos(angle), math.sin(angle)
    u = xx * cs + yy * sn
    v = -xx * sn + yy * cs
    fu = (u / pitch) % 1.0 - 0.5
    fv = (v / pitch) % 1.0 - 0.5
    r = np.sqrt(fu * fu + fv * fv)
    d = np.clip((255.0 - g) / 255.0, 0.0, 1.0)
    rad = np.sqrt(d / math.pi)
    rad = np.where(d > 0.86, 0.76, rad)
    aa = max(softness / pitch, 1e-3)
    out = 255.0 / (1.0 + np.exp(-(r - rad) / aa))
    out = np.where(d < 0.004, 255.0, out)
    return out


def apply_duotone(im: Image.Image, spec: dict) -> Image.Image:
    lum = np.asarray(im.convert("L")).astype(np.float32) / 255.0
    if "colors" in spec:
        colors = list(spec["colors"])
        positions = spec.get("positions") or [i / max(1, len(colors) - 1) for i in range(len(colors))]
    elif "dark" in spec:
        colors = [spec["dark"]]
        positions = [0.0]
        if "mid" in spec:
            colors.append(spec["mid"]); positions.append(float(spec.get("mid_pos", 0.5)))
        colors.append(spec.get("light", "#ffffff")); positions.append(1.0)
    else:
        raise ValueError("duotone needs 'colors' or 'dark'/'light' stops")
    rgbs = [color_rgb(c) for c in colors]
    out = np.zeros(lum.shape + (3,), dtype=np.float32)
    for c in range(3):
        out[..., c] = np.interp(lum, positions, [rgb[c] for rgb in rgbs])
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB")


def speedlines_rgb(img: Image.Image, spec: dict, seed: int = 0) -> Image.Image:
    """Radial focus lines (集中線). Drawn as anti-aliased wedges over the image."""
    rng = random.Random(int(spec.get("seed", seed or 1)))
    w, h = img.size
    cx = float(spec.get("center", [0.5, 0.5])[0]) * w
    cy = float(spec.get("center", [0.5, 0.5])[1]) * h
    inner = clamp(float(spec.get("inner", 0.42)), 0.0, 0.95)
    count = max(4, int(spec.get("count", 90)))
    color = color_rgb(spec.get("color", "#ffffff"))
    opacity = float(spec.get("opacity", 0.92))
    thickness = max(0.5, float(spec.get("thickness_px", 1.8)))
    spread = float(spec.get("spread", 0.18))
    S = 2
    R = math.hypot(max(cx, w - cx), max(cy, h - cy)) * 1.08
    patch = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0))  # transparent
    d = ImageDraw.Draw(patch)
    rgba = (color[0], color[1], color[2], 255)
    for i in range(count):
        a = 2.0 * math.pi * (i + rng.uniform(-0.4, 0.4)) / count
        r0 = R * (inner + rng.uniform(0.0, spread) * (1.0 - inner))
        bw = thickness * (0.35 + (rng.random() ** 2) * 2.4)
        ca, sa = math.cos(a), math.sin(a)
        apex = ((cx + ca * r0) * S, (cy + sa * r0) * S)
        ox, oy = cx + ca * R, cy + sa * R
        b1 = ((ox - sa * bw / 2.0) * S, (oy + ca * bw / 2.0) * S)
        b2 = ((ox + sa * bw / 2.0) * S, (oy - ca * bw / 2.0) * S)
        d.polygon([apex, b1, b2], fill=rgba)
    overlay = patch.resize((w, h), Image.Resampling.LANCZOS)
    if opacity < 0.999:
        r, g, b, a = overlay.split()
        a = a.point(lambda v: int(v * opacity))
        overlay = Image.merge("RGBA", (r, g, b, a))
    base = img.convert("RGBA")
    base.alpha_composite(overlay)
    return base.convert("RGB")


# --------------------------------------------------------------------------
# main entry
# --------------------------------------------------------------------------
def apply_effects(im: Image.Image, params: Optional[dict] = None, color_page: bool = False,
                  default_mode: Optional[str] = None, seed: int = 0) -> Image.Image:
    params = dict(params or {})
    mode = params.get("mode") or default_mode or ("color" if color_page else "bw")
    if mode in ("bw", "gray", "grayscale", "mono", "blackwhite"):
        g = np.asarray(im.convert("L")).astype(np.float32)
        g = _enhance_gray(g, params)
        if params.get("screentone"):
            g = add_screentone(g, params["screentone"])
        if params.get("halftone"):
            g = halftone(g, params["halftone"])
        if params.get("threshold") is not None:
            g = np.where(g >= float(params["threshold"]), 255.0, 0.0)
        out = Image.fromarray(np.clip(g, 0, 255).astype(np.uint8), "L").convert("RGB")
        if params.get("duotone"):
            out = apply_duotone(out, params["duotone"])
    elif mode in ("color", "colour", "rgb", "none"):
        out = im.convert("RGB")
        if params.get("duotone"):
            out = apply_duotone(out, params["duotone"])
        arr = np.asarray(out).astype(np.float32)
        brightness = float(params.get("brightness", 1.0))
        contrast = float(params.get("contrast", 1.0))
        if brightness != 1.0:
            arr = arr * brightness
        if contrast != 1.0:
            arr = (arr - 127.5) * contrast + 127.5
        out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
        sat = float(params.get("saturation", 1.0))
        if sat != 1.0:
            out = ImageEnhance.Color(out).enhance(sat)
        unsharp = float(params.get("unsharp", 0.0))
        if unsharp > 0:
            out = out.filter(ImageFilter.UnsharpMask(radius=float(params.get("unsharp_radius", 1.2)),
                                                     percent=int(unsharp * 100), threshold=2))
        if params.get("screentone"):
            g = np.asarray(out.convert("L")).astype(np.float32)
            g2 = add_screentone(g, params["screentone"])
            arr = np.clip(np.asarray(out).astype(np.float32) + (g2 - g)[..., None], 0, 255)
            out = Image.fromarray(arr.astype(np.uint8), "RGB")
    else:
        raise ValueError(f"unknown effect mode '{mode}' (bw / color)")
    if params.get("speedlines"):
        out = speedlines_rgb(out, params["speedlines"], seed)
    return out

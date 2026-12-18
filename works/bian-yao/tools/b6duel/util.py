"""Small shared helpers: colours, alpha compositing, misc."""
from __future__ import annotations

import math
from typing import Iterable, Sequence, Tuple

from PIL import Image

RGBA = Tuple[int, int, int, int]
RGB = Tuple[int, int, int]

_NAMED = {
    "white": (255, 255, 255),
    "black": (0, 0, 0),
    "ink": (17, 17, 17),
    "paper": (255, 253, 246),
}


def color_rgba(value, alpha: float = 1.0) -> RGBA:
    """Parse #rgb / #rrggbb / #rrggbbaa / (r,g,b[,a]) / named colours."""
    if value is None:
        return (0, 0, 0, 255)
    if isinstance(value, (tuple, list)):
        vals = list(value)
        if len(vals) == 3:
            return (int(vals[0]) & 255, int(vals[1]) & 255, int(vals[2]) & 255, 255)
        if len(vals) == 4:
            if vals[3] <= 1.0 and isinstance(vals[3], float):
                a = int(round(vals[3] * 255))
            else:
                a = int(vals[3]) & 255
            return (int(vals[0]) & 255, int(vals[1]) & 255, int(vals[2]) & 255, a)
        raise ValueError(f"bad colour tuple: {value!r}")
    s = str(value).strip()
    if s.lower() in _NAMED:
        r, g, b = _NAMED[s.lower()]
        return (r, g, b, int(round(alpha * 255)))
    if not s.startswith("#"):
        raise ValueError(f"unsupported colour: {value!r}")
    h = s[1:]
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    if len(h) == 6:
        r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
        return (r, g, b, int(round(alpha * 255)))
    if len(h) == 8:
        r, g, b, a = (int(h[i:i + 2], 16) for i in (0, 2, 4, 6))
        return (r, g, b, int(round(a * alpha)))
    raise ValueError(f"unsupported colour: {value!r}")


def color_rgb(value) -> RGB:
    return color_rgba(value)[:3]


def with_opacity(color: RGBA, opacity: float) -> RGBA:
    return (color[0], color[1], color[2], int(max(0, min(255, round(color[3] * opacity)))))


def alpha_paste(layer: Image.Image, tile: Image.Image, x: float, y: float) -> None:
    """Alpha-composite ``tile`` onto an RGBA ``layer`` at float position, clipping safely."""
    x = int(round(x))
    y = int(round(y))
    W, H = layer.size
    w, h = tile.size
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0:
        return
    if (x0, y0, x1, y1) != (x, y, x + w, y + h):
        tile = tile.crop((x0 - x, y0 - y, x1 - x, y1 - y))
    if tile.mode != "RGBA":
        tile = tile.convert("RGBA")
    layer.alpha_composite(tile, (x0, y0))


def alpha_paste_center(layer: Image.Image, tile: Image.Image, cx: float, cy: float) -> None:
    alpha_paste(layer, tile, cx - tile.width / 2.0, cy - tile.height / 2.0)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else hi if v > hi else v


def gradient_stops(colors: Sequence[str], n: int) -> list:
    """Evenly spaced vertical gradient colours (list of RGB tuples), length n."""
    rgbs = [color_rgb(c) for c in colors]
    if len(rgbs) == 1:
        return [rgbs[0]] * n
    out = []
    segs = len(rgbs) - 1
    for i in range(n):
        t = i / max(1, n - 1) * segs
        k = min(int(t), segs - 1)
        f = t - k
        a, b = rgbs[k], rgbs[k + 1]
        out.append((int(a[0] + (b[0] - a[0]) * f), int(a[1] + (b[1] - a[1]) * f), int(a[2] + (b[2] - a[2]) * f)))
    return out

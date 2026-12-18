"""Panel geometry helpers (rect with optional diagonal corner cuts, polygons),
bleed extension and validation utilities (overlap / gutter / distance)."""
from __future__ import annotations

import math
from typing import List, Sequence, Tuple

Point = Tuple[float, float]


def shape_polygon(shape: dict, bleed: float = 0.0, W: float = 128.0, H: float = 182.0) -> List[Point]:
    """Return the panel outline in page-mm (origin top-left of the trim page).

    ``shape`` is either
      {"type": "rect", "x", "y", "w", "h", "cut": {"tr": 12, ...}}
    or
      {"type": "polygon", "points": [[x, y], ...]}
    Vertices lying on a trim edge are pushed outward by ``bleed`` mm so the
    same layout renders cleanly to a 3 mm bleed canvas (disable with "bleed": false).
    """
    if not isinstance(shape, dict):
        raise ValueError("panel 'shape' must be an object")
    typ = shape.get("type", "rect")
    if typ == "rect":
        x, y, w, h = (float(shape[k]) for k in ("x", "y", "w", "h"))
        if w <= 0 or h <= 0:
            raise ValueError(f"rect panel needs positive w/h: {shape}")
        cuts = shape.get("cut") or {}
        if isinstance(cuts, (int, float)):
            cuts = {"tr": float(cuts)}
        tl, tr, br, bl = (max(0.0, float(cuts.get(k, 0.0))) for k in ("tl", "tr", "br", "bl"))
        if tl + tr > w or bl + br > w or tl + bl > h or tr + br > h:
            raise ValueError(f"corner cuts too large for rect: {shape}")
        pts: List[Point] = []
        if tl > 0:
            pts += [(x, y + tl), (x + tl, y)]
        else:
            pts += [(x, y)]
        if tr > 0:
            pts += [(x + w - tr, y), (x + w, y + tr)]
        else:
            pts += [(x + w, y)]
        if br > 0:
            pts += [(x + w, y + h - br), (x + w - br, y + h)]
        else:
            pts += [(x + w, y + h)]
        if bl > 0:
            pts += [(x + bl, y + h), (x, y + h - bl)]
        else:
            pts += [(x, y + h)]
    elif typ == "polygon":
        raw = shape.get("points") or []
        if len(raw) < 3:
            raise ValueError("polygon panel needs at least 3 points")
        pts = [(float(p[0]), float(p[1])) for p in raw]
    else:
        raise ValueError(f"unknown panel shape type '{typ}' (rect / polygon)")
    if bleed > 0 and shape.get("bleed", True) is not False:
        eps = 0.05
        ext = []
        for px, py in pts:
            nx = -bleed if px <= eps else (W + bleed if px >= W - eps else px)
            ny = -bleed if py <= eps else (H + bleed if py >= H - eps else py)
            ext.append((nx, ny))
        pts = ext
    return pts


def polygon_area(poly: Sequence[Point]) -> float:
    s = 0.0
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        s += x1 * y2 - x2 * y1
    return abs(s) / 2.0


def polygon_centroid(poly: Sequence[Point]) -> Point:
    a = 0.0
    cx = cy = 0.0
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        cr = x1 * y2 - x2 * y1
        a += cr
        cx += (x1 + x2) * cr
        cy += (y1 + y2) * cr
    if abs(a) < 1e-9:
        xs = [p[0] for p in poly]; ys = [p[1] for p in poly]
        return (sum(xs) / len(xs), sum(ys) / len(ys))
    return (cx / (3 * a), cy / (3 * a))


def _signed_area(poly: Sequence[Point]) -> float:
    s = 0.0
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        s += x1 * y2 - x2 * y1
    return s / 2.0


def clip_polygon(subject: Sequence[Point], clip: Sequence[Point]) -> List[Point]:
    """Sutherland–Hodgman clipping of subject by (convex) clip polygon."""
    sign = 1.0 if _signed_area(clip) >= 0 else -1.0
    output = list(subject)

    def inside(p, a, b):
        return sign * ((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])) >= -1e-9

    def intersect(p, q, a, b):
        x1, y1 = p; x2, y2 = q; x3, y3 = a; x4, y4 = b
        den = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
        if abs(den) < 1e-12:
            return q
        t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / den
        return (x1 + t * (x2 - x1), y1 + t * (y2 - y1))

    n = len(clip)
    for i in range(n):
        a = clip[i]
        b = clip[(i + 1) % n]
        inp = output
        output = []
        if not inp:
            break
        s = inp[-1]
        for e in inp:
            if inside(e, a, b):
                if not inside(s, a, b):
                    output.append(intersect(s, e, a, b))
                output.append(e)
            elif inside(s, a, b):
                output.append(intersect(s, e, a, b))
            s = e
    return output


def polygons_overlap(a: Sequence[Point], b: Sequence[Point]) -> float:
    inter = clip_polygon(a, b)
    if len(inter) < 3:
        return 0.0
    return polygon_area(inter)


def _seg_dist(p1: Point, p2: Point, q1: Point, q2: Point) -> float:
    def pt_seg(p, a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]
        l2 = dx * dx + dy * dy
        if l2 < 1e-12:
            return math.hypot(p[0] - a[0], p[1] - a[1])
        t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l2))
        return math.hypot(p[0] - (a[0] + t * dx), p[1] - (a[1] + t * dy))
    return min(pt_seg(p1, q1, q2), pt_seg(p2, q1, q2), pt_seg(q1, p1, p2), pt_seg(q2, p1, p2))


def polygon_gap(a: Sequence[Point], b: Sequence[Point]) -> float:
    """Minimum distance between two panel outlines (0 if they overlap)."""
    if polygons_overlap(a, b) > 1e-3:
        return 0.0
    best = float("inf")
    na, nb = len(a), len(b)
    for i in range(na):
        p1, p2 = a[i], a[(i + 1) % na]
        for j in range(nb):
            q1, q2 = b[j], b[(j + 1) % nb]
            d = _seg_dist(p1, p2, q1, q2)
            if d < best:
                best = d
    return best


def polygon_bbox(poly: Sequence[Point]) -> Tuple[float, float, float, float]:
    xs = [p[0] for p in poly]; ys = [p[1] for p in poly]
    return (min(xs), min(ys), max(xs), max(ys))

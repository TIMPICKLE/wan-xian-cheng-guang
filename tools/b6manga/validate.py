"""Lightweight structural validation for book projects (no rendering)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Tuple

from .fonts import ALIASES
from .geometry import polygon_gap, polygons_overlap, shape_polygon

ELEMENT_TYPES = {"balloon", "sfx", "onomatopoeia", "display", "title", "text", "badge", "shape"}
BALLOON_STYLES = {"speech", "ellipse", "oval", "whisper", "circle", "round", "shout", "burst", "spiky", "scream",
                  "thought", "cloud", "think", "narration", "caption", "box", "note"}


def load_book(project_dir) -> Tuple[dict, List[dict]]:
    project_dir = Path(project_dir)
    bp = project_dir / "book.json"
    if not bp.exists():
        raise FileNotFoundError(f"book.json not found in {project_dir}")
    book = json.loads(bp.read_text(encoding="utf-8"))
    pages: List[dict] = []
    counter = 0
    ids = set()
    for i, entry in enumerate(book.get("pages") or []):
        if isinstance(entry, str):
            entry = {"layout": entry}
        lp = project_dir / entry["layout"]
        if not lp.exists():
            raise FileNotFoundError(f"layout not found: {lp}")
        page = json.loads(lp.read_text(encoding="utf-8"))
        pid = entry.get("id") or page.get("id") or f"p{i + 1:02d}"
        if pid in ids:
            raise ValueError(f"duplicate page id '{pid}'")
        ids.add(pid)
        role = entry.get("role") or page.get("kind") or "story"
        color = bool(entry.get("color", page.get("color", role == "cover")))
        number = entry.get("number", page.get("number"))
        if number is None and role not in ("cover", "blank"):
            counter += 1
            number = counter
        elif isinstance(number, int):
            counter = max(counter, number)
        pages.append({"id": pid, "role": role, "color": color, "number": number,
                      "entry": entry, "page": page, "layout": entry["layout"]})
    return book, pages


def validate_page(project_dir: Path, page: dict, pid: str, book: dict, errors: List[str], warnings: List[str]) -> None:
    def err(msg):
        errors.append(f"[{pid}] {msg}")

    def warn(msg):
        warnings.append(f"[{pid}] {msg}")

    W, H = [float(v) for v in book.get("trim_mm", [128, 182])]
    if not page.get("base_image") and not page.get("panels"):
        warn("page has neither base_image nor panels (blank page?)")
    base = page.get("base_image")
    if base:
        if not base.get("src"):
            err("base_image.src is required")
        elif not (project_dir / base["src"]).exists():
            err(f"base_image asset missing: {base['src']}")
    els = page.get("elements") or []
    if not isinstance(els, list):
        err("elements must be a list")
        els = []
    for i, el in enumerate(els):
        if not isinstance(el, dict):
            err(f"element #{i} must be an object")
            continue
        t = el.get("type")
        if t not in ELEMENT_TYPES:
            err(f"element #{i}: unknown type '{t}'")
            continue
        font = el.get("font")
        if font is not None and font not in ALIASES:
            err(f"element #{i}: unknown font alias '{font}'")
        if t == "balloon":
            style = el.get("style", "speech")
            if style not in BALLOON_STYLES:
                err(f"element #{i}: unknown balloon style '{style}'")
            if style in ("narration", "caption", "box", "note"):
                for k in ("x_mm", "y_mm", "w_mm", "h_mm"):
                    if k not in el:
                        err(f"element #{i}: narration box needs '{k}'")
            else:
                for k in ("cx_mm", "cy_mm"):
                    if k not in el:
                        err(f"element #{i}: balloon needs '{k}'")
                if not any(k in el for k in ("rx_mm", "ry_mm", "r_mm")):
                    err(f"element #{i}: balloon needs rx_mm/ry_mm or r_mm")
        elif t == "title":
            if not el.get("text"):
                err(f"element #{i}: title needs text")
            for k in ("cx_mm", "cy_mm"):
                if k not in el:
                    err(f"element #{i}: title needs '{k}'")
        elif t == "text":
            if not el.get("text"):
                err(f"element #{i}: text needs text")
            if el.get("direction", "vertical") == "vertical":
                for k in ("right_mm", "top_mm"):
                    if k not in el:
                        err(f"element #{i}: vertical text needs '{k}'")
            else:
                for k in ("left_mm", "top_mm"):
                    if k not in el:
                        err(f"element #{i}: horizontal text needs '{k}'")
        elif t in ("sfx", "onomatopoeia", "display"):
            if not el.get("text"):
                err(f"element #{i}: sfx needs text")
            for k in ("cx_mm", "cy_mm"):
                if k not in el:
                    err(f"element #{i}: sfx needs '{k}'")
        elif t == "shape":
            kind = el.get("kind", "rect")
            if kind not in ("rect", "line", "ellipse", "circle", "polygon"):
                err(f"element #{i}: unknown shape kind '{kind}'")
    # panel geometry checks (layout mode)
    panels = page.get("panels") or []
    polys = []
    for i, panel in enumerate(panels):
        try:
            poly = shape_polygon(panel.get("shape"), 0.0, W, H)
            polys.append(poly)
        except Exception as exc:
            err(f"panel #{i}: {exc}")
            polys.append(None)
            continue
        xs = [p[0] for p in poly]; ys = [p[1] for p in poly]
        if min(xs) < -0.01 or max(xs) > W + 0.01 or min(ys) < -0.01 or max(ys) > H + 0.01:
            warn(f"panel #{i} extends outside trim ({min(xs):.2f},{min(ys):.2f})-({max(xs):.2f},{max(ys):.2f})")
        img = panel.get("image")
        if img:
            src = img.get("src") if isinstance(img, dict) else img
            if not src or not (project_dir / src).exists():
                err(f"panel #{i}: image asset missing: {src}")
    allow_overlap = bool(page.get("allow_overlap", False))
    min_gutter = float(page.get("min_gutter_mm", 0.0))
    for i in range(len(polys)):
        if polys[i] is None:
            continue
        for j in range(i + 1, len(polys)):
            if polys[j] is None:
                continue
            overlap = polygons_overlap(polys[i], polys[j])
            if overlap > 0.05 and not allow_overlap:
                err(f"panels #{i} and #{j} overlap ({overlap:.1f} mm²); set allow_overlap=true to permit")
            elif overlap <= 0.05 and min_gutter > 0:
                gap = polygon_gap(polys[i], polys[j])
                if gap < min_gutter - 1e-6:
                    err(f"panels #{i} and #{j} gutter {gap:.2f}mm < min_gutter_mm {min_gutter}")


def validate_project(project_dir) -> Tuple[dict, List[dict], List[str], List[str]]:
    project_dir = Path(project_dir)
    errors: List[str] = []
    warnings: List[str] = []
    book, pages = load_book(project_dir)
    for p in pages:
        validate_page(project_dir, p["page"], p["id"], book, errors, warnings)
    return book, pages, errors, warnings

#!/usr/bin/env python3
"""detect_bubbles.py — blank manga speech-bubble candidate detector.

Pure Python + Pillow + numpy (no OpenCV / scipy / ML models).

Input : one whole-page black-and-white manga raw PNG (blank balloons, no text yet).
Output: JSON with normalized center / radii / bbox / area / confidence per candidate
        (+ engine_hint_mm for B6 128x182 mm placement) and an annotated JPEG preview.

Method
------
1. Threshold near-white pixels and extract 8-connected components with a run-length
   union-find (fast in pure Python).
2. Reject components touching the page border (paper margins / gutters), too small
   (< min_area_frac) or too large (> max_area_frac).
3. For each component fit the inertia ellipse (2*sqrt of covariance eigenvalues).
   Blank dialogue balloons are almost solid white ellipses, so:
     * ellipse_occupancy  = fraction of near-white pixels inside the shrunk fitted ellipse
     * fill_ratio         = component area / (pi*a*b)  (~1.0 for an ellipse; tails add a bit)
     * ring_dark          = fraction of dark ink sampled on an elliptical ring just
                            outside the fitted ellipse (the balloon outline)
     * aspect             = minor/major axis ratio
   are combined into a confidence in [0,1]. Candidates below --min-confidence are dropped.
4. Preview draws fitted ellipse (green), component bbox (cyan), center cross and id/confidence.

CLI
---
  python tools/detect_bubbles.py PAGE.png --out-json result.json --out-preview preview.jpg
  python tools/detect_bubbles.py PAGE.png --emit-stdout      # base64 frames for tools/safe_run.ps1

Known limitations: elliptical / circular / cloud / spiky blank balloons are the target;
rectangular narration boxes, text-filled balloons, balloons touching the trim edge, and
bubbles partly occluded by art are not reliably detected. Always review the annotation.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import io
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

VERSION = "0.1.0"
FileFrameHeader = "@@MANGAFILE@@"
FileFrameEnd = "@@MANGAEND@@"
DoneMarker = "@@MANGADONE@@"


# --------------------------------------------------------------------------
# connected components on binary mask (8-connectivity, row runs + union-find)
# --------------------------------------------------------------------------
def connected_components(mask: np.ndarray):
    H, W = mask.shape
    parent = []

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    all_runs = []          # (y, start, end, label)
    prev = []              # (start, end, label)
    m8 = mask.astype(np.uint8)
    for y in range(H):
        row = m8[y]
        if not row.any():
            prev = []
            continue
        d = np.diff(np.concatenate((np.zeros(1, np.int16), row.astype(np.int16), np.zeros(1, np.int16))))
        starts = np.flatnonzero(d == 1).tolist()
        ends = (np.flatnonzero(d == -1) - 1).tolist()
        cur = []
        for st, en in zip(starts, ends):
            lbl = len(parent)
            parent.append(lbl)
            # union with overlapping / touching runs of the previous row (8-connectivity)
            for ps, pe, pl in prev:
                if ps > en + 1:
                    break
                if pe >= st - 1:
                    ra, rb = find(lbl), find(pl)
                    if ra != rb:
                        parent[ra] = rb
            cur.append((st, en, lbl))
            all_runs.append((y, st, en, lbl))
        prev = cur

    comps = {}
    for y, st, en, lbl in all_runs:
        r = find(lbl)
        c = comps.get(r)
        n = en - st + 1
        if c is None:
            c = {"area": 0, "x0": W, "x1": -1, "y0": H, "y1": -1, "sx": 0.0, "sy": 0.0,
                 "sxx": 0.0, "syy": 0.0, "sxy": 0.0}
            comps[r] = c
        c["area"] += n
        c["x0"] = min(c["x0"], st); c["x1"] = max(c["x1"], en)
        c["y0"] = min(c["y0"], y); c["y1"] = max(c["y1"], y)
        sum_x = (st + en) * n / 2.0
        sum_x2 = (en * (en + 1) * (2 * en + 1) - (st - 1) * st * (2 * st - 1)) / 6.0
        c["sx"] += sum_x
        c["sy"] += y * n
        c["sxx"] += sum_x2
        c["syy"] += y * y * n
        c["sxy"] += sum_x * y
    return list(comps.values())


def _smoothstep(x: float, a: float, b: float) -> float:
    if b <= a:
        return 1.0 if x >= b else 0.0
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3.0 - 2.0 * t)


def _zone(cx_norm: float, cy_norm: float) -> str:
    col = "left" if cx_norm < 1 / 3 else ("center" if cx_norm < 2 / 3 else "right")
    row = "top" if cy_norm < 1 / 3 else ("middle" if cy_norm < 2 / 3 else "bottom")
    return f"{row}-{col}"


# --------------------------------------------------------------------------
# detection
# --------------------------------------------------------------------------
def detect(gray_img: Image.Image, params: dict):
    W0, H0 = gray_img.size
    scale = min(1.0, float(params["max_dim"]) / max(W0, H0))
    if scale < 1.0:
        w, h = max(1, int(round(W0 * scale))), max(1, int(round(H0 * scale)))
        im = gray_img.resize((w, h), Image.Resampling.LANCZOS)
    else:
        im = gray_img
    W, H = im.size
    gray = np.asarray(im, dtype=np.uint8)
    white_thr = float(params["white_thresh"])
    ring_thr = float(params["ring_thresh"])
    mask = gray >= white_thr
    comps = connected_components(mask)
    min_area = float(params["min_area_frac"]) * W * H
    max_area = float(params["max_area_frac"]) * W * H
    cands = []
    rejected = {"border": 0, "area": 0, "shape": 0, "low_conf": 0}
    for comp in comps:
        area = comp["area"]
        if area < min_area or area > max_area:
            rejected["area"] += 1
            continue
        x0, x1, y0, y1 = comp["x0"], comp["x1"], comp["y0"], comp["y1"]
        if x0 <= 1 or y0 <= 1 or x1 >= W - 2 or y1 >= H - 2:
            rejected["border"] += 1
            continue
        cx, cy = comp["sx"] / area, comp["sy"] / area
        mxx = max(1e-6, comp["sxx"] / area - cx * cx)
        myy = max(1e-6, comp["syy"] / area - cy * cy)
        mxy = comp["sxy"] / area - cx * cy
        tr = mxx + myy
        disc = math.sqrt(max(0.0, tr * tr / 4.0 - (mxx * myy - mxy * mxy)))
        l1, l2 = tr / 2.0 + disc, max(1e-6, tr / 2.0 - disc)
        a, b = 2.0 * math.sqrt(l1), 2.0 * math.sqrt(l2)
        if a < b:
            a, b = b, a
        aspect = b / max(a, 1e-6)
        # --- occupancy inside shrunk fitted ellipse
        bx0 = max(0, int(math.floor(cx - a))); bx1 = min(W, int(math.ceil(cx + a)) + 1)
        by0 = max(0, int(math.floor(cy - b))); by1 = min(H, int(math.ceil(cy + b)) + 1)
        if bx1 - bx0 < 8 or by1 - by0 < 8:
            rejected["shape"] += 1
            continue
        sub = gray[by0:by1, bx0:bx1].astype(np.float32)
        yy, xx = np.mgrid[by0:by1, bx0:bx1].astype(np.float32)
        rr = ((xx - cx) / max(a, 1.0)) ** 2 + ((yy - cy) / max(b, 1.0)) ** 2
        inner = rr <= 0.86 ** 2
        if int(inner.sum()) < 40:
            rejected["shape"] += 1
            continue
        vals = sub[inner]
        occ = float((vals >= white_thr).mean())
        mean_luma = float(vals.mean())
        # blankness: already-lettered balloons keep large white areas around the glyphs,
        # so any substantial dark ink inside the fitted ellipse disqualifies the candidate.
        ink_frac = float((vals <= params["ink_thresh"]).mean())
        # --- ink ring just outside the fitted ellipse (balloon outline)
        ang = np.linspace(0.0, 2.0 * math.pi, 256, endpoint=False)
        ca, sa = np.cos(ang), np.sin(ang)
        ring_vals = []
        for k in (1.045, 1.075, 1.105):
            xs = np.clip(np.round(cx + a * k * ca).astype(int), 0, W - 1)
            ys = np.clip(np.round(cy + b * k * sa).astype(int), 0, H - 1)
            ring_vals.append(gray[ys, xs].astype(np.float32))
        ring = np.concatenate(ring_vals)
        ring_dark = float((ring <= ring_thr).mean())
        fill_ratio = area / (math.pi * a * b)
        # ellipse fills only pi/4 (~0.785) of its bounding box; rectangles fill ~1.0
        bbox_fill = area / max(1.0, float((x1 - x0 + 1) * (y1 - y0 + 1)))
        s_occ = _smoothstep(occ, 0.84, 0.99)
        s_fill = _smoothstep(min(fill_ratio, 1.0), 0.74, 0.985)
        s_ring = _smoothstep(ring_dark, 0.20, 0.80)
        s_asp = _smoothstep(aspect, 0.42, 0.72)
        s_round = 1.0 - _smoothstep(bbox_fill, 0.86, 0.985)
        s_luma = _smoothstep(mean_luma, white_thr - 4.0, 250.0)
        s_blank = 1.0 - _smoothstep(ink_frac, 0.0006, 0.010)
        # weights sum to 0.98 so the confidence of a clean, crisp blank balloon tops out near 0.98
        conf = (0.31 * s_occ + 0.14 * s_fill + 0.21 * s_ring + 0.10 * s_asp + 0.10 * s_round
                + 0.02 * s_luma + 0.10 * s_blank)
        accepted = (conf >= float(params["min_confidence"]) and occ >= float(params["min_occupancy"])
                    and fill_ratio >= float(params["min_fill_ratio"]) and ring_dark >= float(params["min_ring_dark"])
                    and aspect >= float(params["min_aspect"]) and ink_frac <= float(params["max_ink_frac"])
                    and bbox_fill <= float(params["max_bbox_fill"]))
        if not accepted:
            rejected["low_conf"] += 1
            continue
        # back to original image pixel coordinates
        a0, b0 = a / scale, b / scale
        cx0, cy0 = cx / scale, cy / scale
        area0 = area / (scale * scale)
        cands.append({
            "confidence": round(float(conf), 4),
            "center_px": [round(cx0, 1), round(cy0, 1)],
            "center_norm": [round(cx0 / W0, 5), round(cy0 / H0, 5)],
            "rx_px": round(a0, 1), "ry_px": round(b0, 1),
            "radius_px": round(math.sqrt(area0 / math.pi), 1),
            "rx_norm": round(a0 / W0, 5), "ry_norm": round(b0 / H0, 5),
            "radius_norm": round(math.sqrt(area0 / math.pi) / W0, 5),
            "bbox_px": [round(x0 / scale, 1), round(y0 / scale, 1), round((x1 + 1) / scale, 1), round((y1 + 1) / scale, 1)],
            "bbox_norm": [round(x0 / scale / W0, 5), round(y0 / scale / H0, 5), round((x1 + 1) / scale / W0, 5), round((y1 + 1) / scale / H0, 5)],
            "area_px": round(area0, 1),
            "area_norm": round(area0 / (W0 * H0), 6),
            "aspect": round(aspect, 4),
            "features": {"ellipse_occupancy": round(occ, 4), "fill_ratio": round(fill_ratio, 4),
                         "ring_dark": round(ring_dark, 4), "bbox_fill": round(bbox_fill, 4),
                         "inner_ink_frac": round(ink_frac, 5), "mean_luma": round(mean_luma, 1)},
            "engine_hint_mm": {"cx_mm": round(cx0 / W0 * 128.0, 2), "cy_mm": round(cy0 / H0 * 182.0, 2),
                               "rx_mm": round(a0 / W0 * 128.0, 2), "ry_mm": round(b0 / H0 * 182.0, 2)},
            "engine_hint_note": "valid when the raw art is placed full-trim B6 128x182mm (fit=stretch) or for relative placement; for cover-cropped art recompute with the actual art box",
        })
    # reading order: top-to-bottom bands (half page), then left-to-right
    cands.sort(key=lambda c: (int(c["center_norm"][1] * 3), c["center_norm"][0]))
    for i, c in enumerate(cands, 1):
        c["id"] = i
        c["zone"] = _zone(c["center_norm"][0], c["center_norm"][1])
        c["ellipse_bbox_px"] = [round(c["center_px"][0] - c["rx_px"], 1), round(c["center_px"][1] - c["ry_px"], 1),
                                round(c["center_px"][0] + c["rx_px"], 1), round(c["center_px"][1] + c["ry_px"], 1)]
    return {"processed_size_px": [W, H], "scale": round(scale, 5), "component_count": len(comps),
            "rejected": rejected, "candidates": cands}


# --------------------------------------------------------------------------
# preview
# --------------------------------------------------------------------------
def _font(size: int, bold: bool = True):
    font_dir = Path("C:" + "/Windows/Fonts")
    names = ["arialbd.ttf", "arial.ttf"] if bold else ["arial.ttf"]
    for c in [font_dir / n for n in names]:
        if not c.is_file():
            continue
        try:
            return ImageFont.truetype(str(c), size)
        except Exception:
            continue
    return ImageFont.load_default()


def make_preview(gray_src_path: str, gray_img: Image.Image, result: dict, params: dict) -> Image.Image:
    W0, H0 = gray_img.size
    base = Image.open(gray_src_path).convert("RGB")
    overlay = Image.new("RGBA", (W0, H0), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    unit = max(1.0, W0 / 1000.0)
    lw_e = max(3, int(round(3.2 * unit)))
    lw_b = max(2, int(round(1.8 * unit)))
    f = _font(max(15, int(round(19 * unit))), True)
    fs = _font(max(12, int(round(14 * unit))), False)
    for c in result["candidates"]:
        cx, cy = c["center_px"]; a, b = c["rx_px"], c["ry_px"]
        col = (86, 232, 142, 255)
        d.ellipse([cx - a, cy - b, cx + a, cy + b], outline=col, width=lw_e)
        x0, y0, x1, y1 = c["bbox_px"]
        d.rectangle([x0, y0, x1, y1], outline=(82, 196, 255, 220), width=lw_b)
        r = 13 * unit
        d.line([(cx - r, cy), (cx + r, cy)], fill=col, width=lw_e)
        d.line([(cx, cy - r), (cx, cy + r)], fill=col, width=lw_e)
        label = f"B{c['id']}  conf {c['confidence']:.2f}"
        tw = d.textlength(label, font=f)
        bh = 32 * unit
        lx = max(4.0, min(W0 - tw - 20 * unit, cx - tw / 2.0 - 9 * unit))
        ly = cy - b - bh - 9 * unit
        if ly < 4:
            ly = min(H0 - bh - 4, cy + b + 9 * unit)
        d.rounded_rectangle([lx, ly, lx + tw + 18 * unit, ly + bh], radius=8 * unit, fill=(8, 22, 18, 228), outline=col, width=lw_b)
        d.text((lx + 9 * unit, ly + 5 * unit), label, fill=(236, 255, 242, 255), font=f)
    annotated = Image.alpha_composite(base.convert("RGBA"), overlay).convert("RGB")
    bar_h = 78
    out = Image.new("RGB", (W0, H0 + bar_h), (11, 17, 29))
    out.paste(annotated, (0, 0))
    bd = ImageDraw.Draw(out)
    fb = _font(17, True); fbs = _font(13, False)
    line1 = f"detect_bubbles.py v{VERSION}  |  candidates: {len(result['candidates'])}  |  green = fitted blank-bubble ellipse  |  cyan = component bbox  |  cross = center"
    line2 = (f"input: {Path(gray_src_path).name}  {W0}x{H0}px  |  white>={params['white_thresh']}  ring<={params['ring_thresh']}  "
             f"min_area={params['min_area_frac']:.4f}  min_conf={params['min_confidence']:.2f}  |  pure Pillow/numpy/stdlib")
    bd.text((14, H0 + 10), line1, fill=(224, 232, 244), font=fb)
    bd.text((14, H0 + 44), line2, fill=(150, 170, 198), font=fbs)
    return out


# --------------------------------------------------------------------------
# emit helpers
# --------------------------------------------------------------------------
def emit_frame(name: str, data: bytes) -> None:
    """Same stdout protocol as b6manga.emit (for PowerShell safe writing)."""
    rel = name.replace("\\", "/")
    digest = hashlib.sha256(data).hexdigest()
    name_b64 = base64.b64encode(rel.encode("utf-8")).decode("ascii")
    out = sys.stdout
    out.write(f"{FileFrameHeader} {name_b64} {len(data)} {digest}\n")
    b64 = base64.b64encode(data).decode("ascii")
    for i in range(0, len(b64), 76):
        out.write(b64[i:i + 76] + "\n")
    out.write(FileFrameEnd + "\n")
    out.flush()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Detect blank speech-bubble candidates in a B&W manga page (Pillow/numpy/stdlib only).")
    ap.add_argument("image", help="input page PNG/JPG")
    ap.add_argument("--out-json", default=None)
    ap.add_argument("--out-preview", default=None)
    ap.add_argument("--emit-stdout", action="store_true", help="stream outputs as base64 frames on stdout (use tools/safe_run.ps1)")
    ap.add_argument("--json-name", default=None)
    ap.add_argument("--preview-name", default=None)
    ap.add_argument("--max-dim", type=int, default=1400)
    ap.add_argument("--white-thresh", type=float, default=236.0)
    ap.add_argument("--ring-thresh", type=float, default=165.0)
    ap.add_argument("--min-area-frac", type=float, default=0.0022)
    ap.add_argument("--max-area-frac", type=float, default=0.060)
    ap.add_argument("--min-confidence", type=float, default=0.62)
    ap.add_argument("--min-occupancy", type=float, default=0.88)
    ap.add_argument("--min-fill-ratio", type=float, default=0.74)
    ap.add_argument("--min-ring-dark", type=float, default=0.14)
    ap.add_argument("--min-aspect", type=float, default=0.42)
    ap.add_argument("--ink-thresh", type=float, default=205.0)
    ap.add_argument("--max-ink-frac", type=float, default=0.004, help="max fraction of dark ink inside the fitted ellipse (blankness gate)")
    ap.add_argument("--max-bbox-fill", type=float, default=0.90, help="max area / bbox area; ellipses ~0.785, rectangles ~1.0 are rejected")
    args = ap.parse_args(argv)

    t0 = time.time()
    src = Path(args.image)
    if not src.exists():
        print(f"[error] input not found: {src}", file=sys.stderr)
        return 2
    img = Image.open(src)
    if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
        rgba = img.convert("RGBA")
        bg = Image.new("RGBA", rgba.size, (255, 255, 255, 255)); bg.alpha_composite(rgba)
        gray = bg.convert("L")
    else:
        gray = img.convert("L")
    params = {
        "max_dim": args.max_dim, "white_thresh": args.white_thresh, "ring_thresh": args.ring_thresh,
        "min_area_frac": args.min_area_frac, "max_area_frac": args.max_area_frac,
        "min_confidence": args.min_confidence, "min_occupancy": args.min_occupancy,
        "min_fill_ratio": args.min_fill_ratio, "min_ring_dark": args.min_ring_dark, "min_aspect": args.min_aspect,
        "ink_thresh": args.ink_thresh, "max_ink_frac": args.max_ink_frac, "max_bbox_fill": args.max_bbox_fill,
    }
    res = detect(gray, params)
    W0, H0 = gray.size
    out = {
        "tool": "detect_bubbles.py", "version": VERSION,
        "input": str(src).replace("\\", "/"), "image_size_px": [W0, H0],
        "processed_size_px": res["processed_size_px"], "scale": res["scale"],
        "params": params, "count": len(res["candidates"]),
        "component_count": res["component_count"], "rejected_components": res["rejected"],
        "candidates": res["candidates"],
        "normalization": {
            "center_norm": "[x/W, y/H]", "rx_norm": "rx_px/W", "ry_norm": "ry_px/H",
            "radius_norm": "sqrt(area/pi)/W", "bbox_norm": "[x0/W, y0/H, x1/W, y1/H]", "area_norm": "area_px/(W*H)",
            "engine_hint_mm": "B6 128x182mm mapping: cx_norm*128, cy_norm*182, rx_norm*128, ry_norm*182",
        },
        "elapsed_s": round(time.time() - t0, 2),
    }
    preview = make_preview(str(src), gray, {**res, "candidates": res["candidates"]}, params)
    jb = io.BytesIO(); preview.save(jb, format="JPEG", quality=88, optimize=True)
    preview_bytes = jb.getvalue()
    json_bytes = json.dumps(out, ensure_ascii=False, indent=2).encode("utf-8")

    if args.emit_stdout:
        stem = src.stem
        emit_frame(args.json_name or f"{stem}.detect.json", json_bytes)
        emit_frame(args.preview_name or f"{stem}.annotated.jpg", preview_bytes)
        sys.stdout.write(f"{DoneMarker} 2\n"); sys.stdout.flush()
    else:
        if args.out_json:
            Path(args.out_json).write_bytes(json_bytes)
        if args.out_preview:
            Path(args.out_preview).write_bytes(preview_bytes)
        if not args.out_json and not args.out_preview:
            print(json.dumps(out, ensure_ascii=False, indent=2))
    print(f"[detect] {src.name}: {out['count']} candidate(s) from {out['component_count']} white components "
          f"in {out['elapsed_s']}s", file=sys.stderr)
    for c in out["candidates"]:
        print(f"  B{c['id']} conf={c['confidence']:.3f} center_norm=({c['center_norm'][0]:.4f},{c['center_norm'][1]:.4f}) "
              f"rx={c['rx_norm']:.4f} ry={c['ry_norm']:.4f} bbox_norm={c['bbox_norm']}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())

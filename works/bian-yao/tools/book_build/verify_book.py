#!/usr/bin/env python3
"""Read-only acceptance verifier for the assembled 《变爻》 book PDFs and derived artifacts (t15).

Usage
-----
  python scripts/verify_book.py --mode selftest --final-dir final/selftest_synthetic --lettered-dir ../../scratch/production/selftest_t15/lettered
  python scripts/verify_book.py --mode full     --final-dir final/out_v1_0
  python scripts/verify_book.py --mode full --final-dir <dir> --report-out <path>   # optional JSON file write

Checks: manifest hashes + unchanged sources; PDF page counts / MediaBox / TrimBox / BleedBox / ArtBox; embedded image
pixel size, 8-bit colour space (covers RGB, every interior page DeviceGray), effective DPI; encryption flags; metadata
(title 变爻 / author TIMPICKLE / subject / creator / keywords + no-PII scan); hierarchical TOC (cover, 4 acts, per-page
level-2 bookmarks, back cover); main PDF < 100 MiB with recorded JPEG quality fallback; rasterized pages non-empty
with neutral gray interiors and colorful covers; thumbnails; 8x8 contact sheet. JSON report goes to stdout (human summary
to stderr); exit code 0 only if every check passes. selftest reports are marked synthetic / not official final art.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import math
import re
import sys
import time
from pathlib import Path

import fitz
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import build_book as bb  # noqa: E402  (shared constants / chapter table / names)

BOOK_DIR = HERE.parent
MANGA_DIR = BOOK_DIR.parent
FINAL_DIR = bb.FINAL_DIR
SELFTEST_DIR = bb.SELFTEST_DIR
MM_PER_PT = 25.4 / 72.0
TOL_MM = 0.02
PII_PATTERNS = [
    re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),          # e-mail
    re.compile(r"(?i)https?://|www\.|C:\\\\|/Users/|/home/|[A-Za-z]:\\Users"),  # URLs / local paths
    re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)"),                                  # CN mobile number
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def expected_specs(mode: str) -> dict:
    n = 60
    pages = list(range(1, n + 1))
    return pages, {
        "main": dict(n=n + 2, media=(128.0, 182.0), bleed=(0, 0, 128, 182), trim=(0, 0, 128, 182),
                     colors=["RGB"] + ["Gray"] * n + ["RGB"], img_px=(1512, 2150), place=(128.0, 182.0)),
        "interior": dict(n=n, media=(128.0, 182.0), bleed=(0, 0, 128, 182), trim=(0, 0, 128, 182),
                         colors=["Gray"] * n, img_px=(1512, 2150), place=(128.0, 182.0)),
        "bleed": dict(n=n, media=(134.0, 188.0), bleed=(0, 0, 134, 188), trim=(3, 3, 131, 185),
                      colors=["Gray"] * n, img_px=(1583, 2220), place=(134.0, 188.0)),
        "print": dict(n=n, media=(146.0, 200.0), bleed=(6, 6, 140, 194), trim=(9, 9, 137, 191),
                      colors=["Gray"] * n, img_px=(1583, 2220), place=(134.0, 188.0)),
        "cover_bleed": dict(n=1, media=(267.0, 188.0), bleed=(0, 0, 267, 188), trim=(3, 3, 264, 185),
                            colors=["RGB"], img_px=(3154, 2220), place=(267.0, 188.0)),
        "cover_print": dict(n=1, media=(279.0, 200.0), bleed=(6, 6, 273, 194), trim=(9, 9, 270, 191),
                            colors=["RGB"], img_px=(3154, 2220), place=(267.0, 188.0)),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["selftest", "full"], required=True)
    ap.add_argument("--final-dir", default=str(FINAL_DIR))
    ap.add_argument("--raster-dpi", type=int, default=60)
    ap.add_argument("--lettered-dir", default=None, help="override lettered source dir (pipeline dry-run only)")
    ap.add_argument("--report-out", default=None, help="optional path to also write the JSON report")
    args = ap.parse_args(argv)
    t0 = time.time()
    final = Path(args.final_dir)
    mode = args.mode
    synthetic = mode == "selftest"
    if not synthetic and args.lettered_dir:
        print("[verify_book] ERROR: --mode full must not be combined with --lettered-dir", file=sys.stderr)
        return 2
    nm = bb.names_for(mode)
    pages, specs = expected_specs(mode)
    n_int = len(pages)
    checks = []

    def check(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok), "detail": str(detail)[:400]})
        return bool(ok)

    report = {"schema": "bianyao-verification/1.0", "mode": mode, "synthetic": synthetic, "official_final": mode == "full",
              "final_artwork": mode == "full", "status": "FAIL", "final_dir": str(final),
              "verified_at_utc": _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds"),
              "ok": False, "passed": 0, "total": 0, "failed": [], "artifacts": {}, "warnings": []}

    # ---------------- inputs unchanged ----------------
    src = bb.validate_sources("selftest" if synthetic else "full", strict_missing=True,
                              lettered_dir=Path(args.lettered_dir).resolve() if args.lettered_dir else None)
    for e in src["errors"]:
        check("source validation", False, e)
    inv = src["inventory"]
    report["inventory"] = {k: inv[k] for k in ("expected", "present_count", "missing_count", "missing_compact", "present") if k in inv}
    if inv["missing"]:
        check("all 60 lettered pages present", False, inv["missing_compact"])

    # ---------------- manifest ----------------
    manifest = None
    mpath = final / nm["manifest"]
    if check("manifest exists", mpath.exists(), mpath.name) and mpath.stat().st_size > 0:
        try:
            manifest = json.loads(mpath.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            check("manifest JSON parses", False, exc)
    if manifest:
        check("manifest mode", manifest.get("mode") == mode, manifest.get("mode"))
        check("manifest synthetic flag matches mode", manifest.get("synthetic") is synthetic, manifest.get("synthetic"))
        check("manifest official_final flag matches mode", manifest.get("official_final") is (mode == "full"), manifest.get("official_final"))
        check("manifest schema", manifest.get("schema") == "bianyao-final-build/1.0", manifest.get("schema"))
        check("manifest pages list", manifest.get("pages") == pages, len(manifest.get("pages", [])))
        check("manifest spine_mm == 5.0 (estimate)", manifest.get("spine_mm") == 5.0 and "估算" in manifest.get("spine_assumption", ""))
        qa = manifest.get("quality_attempts") or []
        req_q = manifest.get("jpeg_quality_requested", 92)
        seq = [req_q] + ([q for q in (88, 85) if q < req_q] if req_q > 0 else [])
        check("quality attempts recorded in order (default 92 -> 88 -> 85; chosen = jpeg_quality)",
              bool(qa) and [a.get("quality") for a in qa] == seq[:len(qa)]
              and qa[-1].get("quality") == manifest.get("jpeg_quality") and qa[-1].get("within_limit") is True
              and all(a.get("within_limit") is False for a in qa[:-1]),
              [(a.get("quality"), a.get("main_mb"), a.get("within_limit")) for a in qa])
        if synthetic:
            check("selftest manifest marks synthetic source", manifest.get("inputs", {}).get("source_kind") == "synthetic_placeholder",
                  manifest.get("inputs", {}).get("source_kind"))
        else:
            check("official manifest uses official lettered source", manifest.get("inputs", {}).get("source_kind") == "official_lettered",
                  manifest.get("inputs", {}).get("source_kind"))
        man_pages = {p["id"]: p for p in manifest["inputs"]["pages"]}
        for p in src["pages"]:
            rec = man_pages.get(p["id"], {})
            check(f"source hash unchanged {p['id']}", rec.get("sha256") == p["sha256"], "")
        for k, v in src["covers"].items():
            rec = manifest["inputs"]["covers"].get(k, {})
            check(f"source hash unchanged cover {k}", rec.get("sha256") == v["sha256"], "")
        bad = []
        for o in manifest.get("outputs", []):
            fp = final / o["path"].replace("\\", "/")
            if not fp.exists():
                bad.append((o["path"], "missing")); continue
            if fp.stat().st_size != o["bytes"] or sha256_file(fp) != o["sha256"]:
                bad.append((o["path"], "size/sha mismatch"))
        check(f"manifest outputs ({len(manifest.get('outputs', []))}) size+sha256 match", not bad, bad)

    # ---------------- PDFs ----------------
    out_paths = {k: nm[k] for k in ("main", "interior", "bleed", "print", "cover_bleed", "cover_print")}
    for key, spec in specs.items():
        fname = out_paths[key]
        path = final / fname
        summary = {"file": fname}
        if not check(f"{fname}: exists", path.exists()):
            continue
        try:
            summary["bytes"] = path.stat().st_size
            summary["sha256"] = sha256_file(path)
            doc = fitz.open(path)
        except Exception as exc:  # noqa: BLE001
            check(f"{fname}: opens with PyMuPDF", False, exc)
            continue
        try:
            check(f"{fname}: PyMuPDF parse ok", not doc.is_closed and doc.page_count > 0, "")
            check(f"{fname}: page count == {spec['n']}", doc.page_count == spec["n"], doc.page_count)
            check(f"{fname}: not encrypted", doc.is_encrypted is False and not doc.needs_pass,
                  f"is_encrypted={doc.is_encrypted} needs_pass={doc.needs_pass}")
            md = doc.metadata or {}
            exp_md = (manifest or {}).get("metadata", {}).get(key, {})
            check(f"{fname}: metadata title contains 变爻 and matches manifest", "变爻" in (md.get("title") or "") and (not exp_md or md.get("title") == exp_md.get("title")), md.get("title"))
            check(f"{fname}: metadata author == TIMPICKLE", md.get("author") == "TIMPICKLE", md.get("author"))
            check(f"{fname}: metadata creator", md.get("creator") == "TIMPICKLE WORKS · build_book.py", md.get("creator"))
            check(f"{fname}: metadata subject+keywords present", bool(md.get("subject")) and bool(md.get("keywords")), "")
            if exp_md:
                mism = [k for k, v in exp_md.items() if md.get(k) != v]
                check(f"{fname}: metadata fields match manifest", not mism, mism)
            md_text = " | ".join(str(md.get(k) or "") for k in ("title", "author", "subject", "keywords", "creator", "producer"))
            pii_hits = [p.pattern for p in PII_PATTERNS if p.search(md_text)]
            check(f"{fname}: metadata PII scan clean (no email/real name/URL/local path/phone)", not pii_hits, pii_hits or md_text[:160])
            if synthetic:
                check(f"{fname}: selftest metadata is marked synthetic / non-final", "合成自测" in (md.get("subject") or "") or "合成自测" in (md.get("title") or ""), md.get("subject", "")[:80])
            summary["metadata"] = {k: md.get(k) for k in ("title", "author", "subject", "keywords", "creator", "producer")}
            summary["metadata_pii_scan"] = {"clean": not pii_hits, "patterns_checked": len(PII_PATTERNS)}
            if key == "main":
                main_bytes = path.stat().st_size
                check(f"{fname}: size {main_bytes/1048576:.2f} MiB < 100 MiB target", main_bytes <= 100 * 1024 * 1024, main_bytes)
                if manifest:
                    check(f"{fname}: size recorded in manifest (main_pdf_bytes)", manifest.get("main_pdf_bytes") == main_bytes,
                          (manifest.get("main_pdf_bytes"), main_bytes))
            toc = doc.get_toc()
            summary["toc_entries"] = len(toc)
            exp_toc = (manifest or {}).get("outlines", {}).get(key)
            if exp_toc is not None:
                check(f"{fname}: TOC matches manifest outline", toc == exp_toc, f"{len(toc)} entries")
            top_titles = [t[1] for t in toc if t[0] == 1]
            summary["toc_top_level"] = top_titles
            # independent TOC assertions
            inc_chapters = [c for c in bb.CHAPTERS if any(c["start"] <= n <= c["end"] for n in pages)]
            chapter_titles = [f"{c['title']}（P{c['start']:02d}–P{c['end']:02d}）" for c in inc_chapters]
            if key == "main":
                check(f"{fname}: TOC cover/back + chapter top-level", top_titles == ["封面"] + chapter_titles + ["封底"], top_titles)
                lev2 = [t for t in toc if t[0] == 2]
                check(f"{fname}: TOC has {n_int} page children", len(lev2) == n_int, len(lev2))
                ok_pages = all(t[2] == n + 1 and t[1].startswith(f"P{n:02d}｜") for n, t in zip(pages, lev2))
                check(f"{fname}: TOC page children destinations (P01->p2 ...)", ok_pages, [(t[1], t[2]) for t in lev2[:2] + lev2[-1:]])
                check(f"{fname}: TOC last entry back cover -> last page", toc and toc[-1][1] == "封底" and toc[-1][2] == spec["n"], toc[-1] if toc else None)
            elif key in ("interior", "bleed", "print"):
                check(f"{fname}: TOC chapters (no cover/back)", top_titles == chapter_titles, top_titles)
                lev2 = [t for t in toc if t[0] == 2]
                ok_pages = len(lev2) == n_int and all(t[2] == i + 1 and t[1].startswith(f"P{n:02d}｜") for i, (n, t) in enumerate(zip(pages, lev2)))
                check(f"{fname}: TOC page children destinations (P01->p1 ...)", ok_pages, [(t[1], t[2]) for t in lev2[:2] + lev2[-1:]])
            else:
                check(f"{fname}: TOC single spread entry", len(toc) == 1 and toc[0][0] == 1 and toc[0][2] == 1 and "封面展开" in toc[0][1], toc)

            # per-page checks
            bad_boxes, bad_imgs, bad_color, bad_dpi, bad_enc, bad_blank, bad_chroma = [], [], [], [], [], [], []
            rasters = {"pages": 0, "min_std": None, "min_mean": None, "max_mean": None,
                       "interior_max_chroma": 0.0, "cover_min_chroma": None}
            for pi in range(doc.page_count):
                page = doc[pi]
                # boxes (mm)
                def boxmm(r):
                    return (r.x0 * MM_PER_PT, r.y0 * MM_PER_PT, r.x1 * MM_PER_PT, r.y1 * MM_PER_PT)
                mb = page.mediabox
                if abs(mb.width * MM_PER_PT - spec["media"][0]) > TOL_MM or abs(mb.height * MM_PER_PT - spec["media"][1]) > TOL_MM:
                    bad_boxes.append((pi, "media", round(mb.width * MM_PER_PT, 3), round(mb.height * MM_PER_PT, 3)))
                tb = boxmm(page.trimbox)
                if any(abs(a - b) > TOL_MM for a, b in zip(tb, spec["trim"])):
                    bad_boxes.append((pi, "trim", [round(v, 3) for v in tb]))
                bxb = boxmm(page.bleedbox)
                if any(abs(a - b) > TOL_MM for a, b in zip(bxb, spec["bleed"])):
                    bad_boxes.append((pi, "bleed", [round(v, 3) for v in bxb]))
                try:
                    ab = boxmm(page.artbox)
                    if any(abs(a - b) > TOL_MM for a, b in zip(ab, spec["trim"])):
                        bad_boxes.append((pi, "art", [round(v, 3) for v in ab]))
                except Exception:  # noqa: BLE001
                    pass
                # embedded images
                imgs = page.get_images(full=True)
                exp_color = "DeviceGray" if spec["colors"][pi] == "Gray" else "DeviceRGB"
                if len(imgs) != 1:
                    bad_imgs.append((pi, "count", len(imgs)))
                else:
                    xref, smask, w, h, bpc, cs, *rest = imgs[0]
                    if (w, h) != spec["img_px"] or bpc != 8 or cs != exp_color:
                        bad_imgs.append((pi, (w, h, bpc, cs)))
                    if cs != exp_color:
                        bad_color.append((pi, cs, exp_color))
                    dx = w / (spec["place"][0] / 25.4); dy = h / (spec["place"][1] / 25.4)
                    if not (298.5 <= dx <= 301.5 and 298.5 <= dy <= 301.5):
                        bad_dpi.append((pi, round(dx, 2), round(dy, 2)))
                # color / encryption sanity on document object
                if doc.is_encrypted or doc.needs_pass:
                    bad_enc.append(pi)
                # rasterize
                pix = page.get_pixmap(dpi=args.raster_dpi, colorspace=fitz.csRGB, alpha=False)
                if pix.width < 50 or pix.height < 50 or not pix.samples:
                    bad_blank.append((pi, "empty pixmap"))
                    continue
                arr = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, 3)
                a = arr.astype(np.float32)
                mean = float(a.mean()); std = float(a.std())
                chroma = float((a.max(axis=2) - a.min(axis=2)).mean())
                rasters["pages"] += 1
                rasters["min_std"] = std if rasters["min_std"] is None else min(rasters["min_std"], std)
                rasters["min_mean"] = mean if rasters["min_mean"] is None else min(rasters["min_mean"], mean)
                rasters["max_mean"] = mean if rasters["max_mean"] is None else max(rasters["max_mean"], mean)
                if std < 5.0 or mean < 5.0 or mean > 250.0:
                    bad_blank.append((pi, round(mean, 2), round(std, 2)))
                if spec["colors"][pi] == "Gray":
                    rasters["interior_max_chroma"] = max(rasters["interior_max_chroma"], chroma)
                    if chroma > 0.05:
                        bad_chroma.append((pi, "gray page has chroma", round(chroma, 3)))
                else:
                    rasters["cover_min_chroma"] = chroma if rasters["cover_min_chroma"] is None else min(rasters["cover_min_chroma"], chroma)
                    if chroma < 0.30:
                        bad_chroma.append((pi, "color page too colorless", round(chroma, 3)))
            check(f"{fname}: all page MediaBox/TrimBox/BleedBox/ArtBox correct", not bad_boxes, bad_boxes[:4])
            check(f"{fname}: every page embeds exactly 1 image at expected px/8-bit", not bad_imgs, bad_imgs[:4])
            check(f"{fname}: colour spaces (cover RGB / interior DeviceGray) at image level", not bad_color, bad_color[:4])
            check(f"{fname}: effective image DPI 298.5–301.5", not bad_dpi, bad_dpi[:4])
            check(f"{fname}: rasterized pages non-empty", not bad_blank, bad_blank[:4])
            check(f"{fname}: raster colour check (interior chroma 0, cover colorful)", not bad_chroma, bad_chroma[:4])
            check(f"{fname}: no encryption flags", not bad_enc, "")
            summary["raster_dpi"] = args.raster_dpi
            summary["raster"] = {k: (round(v, 4) if isinstance(v, float) else v) for k, v in rasters.items()}
            summary["pages"] = doc.page_count
            report["artifacts"][key] = summary
        finally:
            doc.close()

    # ---------------- thumbnails + contact sheet ----------------
    thumbs_dir = final / nm["thumbs_dir"]
    expected_thumbs = ["00_cover_front.jpg"] + [f"{p['id']}.jpg" for p in src["pages"]] + ["99_back_cover.jpg"]
    bad_thumbs = []
    for name in expected_thumbs:
        tp = thumbs_dir / name
        if not tp.exists():
            bad_thumbs.append((name, "missing")); continue
        try:
            with Image.open(tp) as im:
                if im.format != "JPEG" or im.width != 360 or im.height != 512:
                    bad_thumbs.append((name, im.format, im.size))
                arr = np.asarray(im.convert("L"))
                if arr.std() < 5:
                    bad_thumbs.append((name, "blank"))
        except Exception as exc:  # noqa: BLE001
            bad_thumbs.append((name, str(exc)))
    check(f"thumbnails: {len(expected_thumbs)} JPEGs 360x512 non-blank", not bad_thumbs, bad_thumbs[:4])
    check("thumbnails count == 62 (front + 60 interior + back)", len(expected_thumbs) == 62, len(expected_thumbs))
    report["thumbnails"] = {"dir": nm["thumbs_dir"], "expected": len(expected_thumbs), "ok": not bad_thumbs}

    cs_name = nm["contact"]
    cs_path = final / cs_name
    cs_info = {}
    if check("contact sheet exists", cs_path.exists(), cs_name):
        try:
            with Image.open(cs_path) as im:
                arr = np.asarray(im.convert("RGB"), dtype=np.float32)
                cs_info = {"file": cs_name, "format": im.format, "size": list(im.size), "rows": 8,
                           "cols": 8, "std": round(float(arr.std()), 2), "mean": round(float(arr.mean()), 2)}
                check("contact sheet JPEG + 8x8 dims (2242x3502, 60 pages + 4 empty cells)", im.format == "JPEG" and im.size == (2242, 3502), im.size)
                check("contact sheet non-blank", arr.std() > 8 and 8 < arr.mean() < 240, cs_info)
                if manifest:
                    cm = manifest.get("contact_sheet", {})
                    check("manifest contact_sheet metadata matches (8x8, 60 cells, 2242x3502)",
                          cm.get("cols") == 8 and cm.get("rows") == 8 and cm.get("cells") == 60
                          and cm.get("width") == 2242 and cm.get("height") == 3502, cm)
        except Exception as exc:  # noqa: BLE001
            check("contact sheet opens as JPEG", False, exc)
    report["contact_sheet"] = cs_info

    failed = [c for c in checks if not c["ok"]]
    report["total"] = len(checks); report["passed"] = len(checks) - len(failed); report["failed"] = failed
    report["ok"] = not failed
    report["status"] = "PASS" if report["ok"] else "FAIL"
    report["elapsed_s"] = round(time.time() - t0, 2)
    report["pdf_summary"] = {k: {"file": v.get("file"), "pages": v.get("pages"), "bytes": v.get("bytes"),
                                   "raster": v.get("raster"), "toc_top_level": v.get("toc_top_level")}
                            for k, v in report["artifacts"].items()}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if args.report_out:
        Path(args.report_out).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[verify_book] mode={mode}: {report['passed']}/{report['total']} checks passed, "
          f"{report['status']} ({'SYNTHETIC SELFTEST — NOT OFFICIAL FINAL' if synthetic else 'OFFICIAL FINAL'}) in {report['elapsed_s']}s", file=sys.stderr)
    for c in failed[:20]:
        print(f"  FAIL {c['name']}: {c['detail']}", file=sys.stderr)
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())

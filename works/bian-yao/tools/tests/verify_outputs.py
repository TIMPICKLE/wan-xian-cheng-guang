"""Read-only verification of rendered outputs (PNG specs, PDF geometry & order).

Run from manga/04_production:
    python tests/verify_outputs.py out
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import fitz
import numpy as np
from PIL import Image

FAILS = []
CHECKS = 0


def check(cond, msg):
    global CHECKS
    CHECKS += 1
    if not cond:
        FAILS.append(msg)
        print(f"FAIL  {msg}")


def mm(v):
    return v * 25.4 / 72.0


def pdf_pages(path):
    doc = fitz.open(path)
    out = []
    for page in doc:
        r = page.rect
        imgs = page.get_images(full=True)
        entry = {"w_mm": mm(r.width), "h_mm": mm(r.height), "trim": [mm(v) for v in (page.trimbox.x0, page.trimbox.y0, page.trimbox.x1, page.trimbox.y1)],
                 "bleed": [mm(v) for v in (page.bleedbox.x0, page.bleedbox.y0, page.bleedbox.x1, page.bleedbox.y1)], "n_images": len(imgs)}
        if imgs:
            xref = imgs[0][0]
            d = doc.extract_image(xref)
            entry["img_px"] = (d["width"], d["height"])
            bb = page.get_image_bbox(imgs[0])
            entry["eff_dpi"] = (d["width"] / (bb.width / 72.0), d["height"] / (bb.height / 72.0))
            entry["image_ext"] = d["ext"]
            entry["colorspace"] = d.get("colorspace")
        # rasterise with MuPDF to prove another engine can decode the page
        pix = page.get_pixmap(matrix=fitz.Matrix(0.25, 0.25), colorspace=fitz.csRGB, alpha=False)
        arr = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
        entry["render_std"] = float(arr.std())
        out.append(entry)
    meta = doc.metadata or {}
    return out, meta


def main(out_dir: str) -> int:
    out = Path(out_dir)
    rep = json.loads((out / "report.json").read_text(encoding="utf-8"))
    check(rep["dpi"] == 300, "report dpi must be 300")
    check(tuple(rep["trim_mm"]) == (128.0, 182.0), "report trim_mm must be 128x182")
    ids = [p["id"] for p in rep["pages"]]
    check(ids == ["cover", "sample_p01", "sample_p02", "sample_p03"], f"unexpected page order {ids}")

    # report manifest hashes
    for item in rep["outputs"]:
        fp = out / item["path"]
        check(fp.exists(), f"missing output {item['path']}")
        if fp.exists():
            data = fp.read_bytes()
            check(len(data) == item["bytes"], f"size mismatch {item['path']}")
            check(hashlib.sha256(data).hexdigest() == item["sha256"], f"sha mismatch {item['path']}")

    # ---- PNG deliverables
    for p in rep["pages"]:
        im = Image.open(out / p["trim"]["file"])
        check(im.size == (1512, 2150), f"{p['id']} trim PNG size {im.size} != (1512,2150)")
        dpi = im.info.get("dpi", (0, 0))
        check(abs(dpi[0] - 300) < 0.6 and abs(dpi[1] - 300) < 0.6, f"{p['id']} PNG dpi metadata {dpi}")
        want_mode = "RGB" if p["color"] else "L"
        check(im.mode == want_mode, f"{p['id']} PNG mode {im.mode} != {want_mode}")
        arr = np.asarray(im)
        check(float(arr.std()) > 20.0, f"{p['id']} PNG looks blank (std {arr.std():.1f})")
        bim = Image.open(out / p["bleed"]["file"])
        check(bim.size == (1583, 2220), f"{p['id']} bleed PNG size {bim.size} != (1583,2220)")
        dpi_b = bim.info.get("dpi", (0, 0))
        check(abs(dpi_b[0] - 300) < 0.6, f"{p['id']} bleed PNG dpi metadata {dpi_b}")

    # ---- PDFs
    book, meta = pdf_pages(out / "pdf" / "wanxian_sample_book.pdf")
    check(len(book) == 4, f"book.pdf page count {len(book)} != 4")
    check(meta.get("title") == "万线成光", f"book.pdf title metadata {meta.get('title')!r}")
    for i, pg in enumerate(book):
        check(abs(pg["w_mm"] - 128.0) < 0.02 and abs(pg["h_mm"] - 182.0) < 0.02, f"book.pdf p{i+1} page size {pg['w_mm']:.3f}x{pg['h_mm']:.3f} mm")
        check(pg["img_px"] == (1512, 2150), f"book.pdf p{i+1} embedded image {pg['img_px']}")
        check(299.0 <= pg["eff_dpi"][0] <= 301.0 and 299.0 <= pg["eff_dpi"][1] <= 301.0, f"book.pdf p{i+1} effective dpi {pg['eff_dpi']}")
        check(pg["render_std"] > 15.0, f"book.pdf p{i+1} rasterised blank (std {pg['render_std']:.1f})")
    check(book[0]["colorspace"] == 3, "book.pdf page 1 should be the colour cover (RGB)")
    check(all(pg["colorspace"] == 1 for pg in book[1:]), "book.pdf pages 2-4 should be grayscale interior (cover→interior order)")

    interior, _ = pdf_pages(out / "pdf" / "wanxian_sample_interior.pdf")
    check(len(interior) == 3, f"interior.pdf page count {len(interior)} != 3")
    check(all(pg["colorspace"] == 1 for pg in interior), "interior.pdf must be grayscale")
    cover, _ = pdf_pages(out / "pdf" / "wanxian_sample_cover.pdf")
    check(len(cover) == 1 and cover[0]["colorspace"] == 3, "cover.pdf must be 1 RGB page")

    ib, _ = pdf_pages(out / "pdf" / "wanxian_sample_interior_bleed.pdf")
    check(len(ib) == 3, f"interior_bleed.pdf page count {len(ib)} != 3")
    for i, pg in enumerate(ib):
        check(abs(pg["w_mm"] - 134.0) < 0.02 and abs(pg["h_mm"] - 188.0) < 0.02, f"interior_bleed.pdf p{i+1} page size {pg['w_mm']:.3f}x{pg['h_mm']:.3f}")
        check(all(abs(a - b) < 0.03 for a, b in zip(pg["trim"], [3.0, 3.0, 131.0, 185.0])), f"interior_bleed.pdf p{i+1} TrimBox {pg['trim']}")
        check(all(abs(a - b) < 0.03 for a, b in zip(pg["bleed"], [0.0, 0.0, 134.0, 188.0])), f"interior_bleed.pdf p{i+1} BleedBox {pg['bleed']}")
        check(pg["img_px"] == (1583, 2220), f"interior_bleed.pdf p{i+1} embedded image {pg['img_px']}")
        check(abs(pg["eff_dpi"][0] - 300) < 1.0 and abs(pg["eff_dpi"][1] - 300) < 1.0, f"interior_bleed.pdf p{i+1} effective dpi {pg['eff_dpi']}")

    if (out / "pdf" / "wanxian_sample_interior_bleed_marks.pdf").exists():
        mb, _ = pdf_pages(out / "pdf" / "wanxian_sample_interior_bleed_marks.pdf")
        check(len(mb) == 3, f"bleed_marks.pdf page count {len(mb)} != 3")
        for i, pg in enumerate(mb):
            check(abs(pg["w_mm"] - 146.0) < 0.03 and abs(pg["h_mm"] - 200.0) < 0.03, f"bleed_marks.pdf p{i+1} page size {pg['w_mm']:.3f}x{pg['h_mm']:.3f}")
            check(all(abs(a - b) < 0.04 for a, b in zip(pg["trim"], [9.0, 9.0, 137.0, 191.0])), f"bleed_marks.pdf p{i+1} TrimBox {pg['trim']}")
            check(all(abs(a - b) < 0.04 for a, b in zip(pg["bleed"], [6.0, 6.0, 140.0, 194.0])), f"bleed_marks.pdf p{i+1} BleedBox {pg['bleed']}")

    cb, _ = pdf_pages(out / "pdf" / "wanxian_sample_cover_bleed.pdf")
    check(len(cb) == 1 and abs(cb[0]["w_mm"] - 134.0) < 0.02, "cover_bleed.pdf must be one 134mm wide page")

    # ---- previews exist
    for name in ["preview/contact_sheet.jpg"] + [f"preview/{i}.jpg" for i in ids]:
        check((out / name).exists(), f"missing preview {name}")

    print(f"\n{CHECKS - len(FAILS)}/{CHECKS} checks passed")
    if FAILS:
        print("FAILED:")
        for f in FAILS:
            print(" -", f)
        return 1
    print("ALL OUTPUT CHECKS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "out"))

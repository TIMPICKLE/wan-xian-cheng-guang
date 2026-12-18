"""Command line interface for the b6manga engine.

    python -m b6manga validate  --project samples/demo
    python -m b6manga build     --project samples/demo --out out [--emit-stdout]
    python -m b6manga inspect-pdf out/pdf/wanxian_sample_book.pdf
    python -m b6manga fonts
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import io
import json
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional

from PIL import Image, ImageDraw, ImageFont

from . import __version__
from .emit import DONE, Emitter, FOOTER, HEADER
from .fonts import ALIASES
from .pdf import build_bleed_pdf, build_trim_pdf
from .renderer import PageRenderer, RenderContext
from .validate import validate_project


# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------
def log(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)


def _normalise_image(img: Image.Image, color: bool) -> Image.Image:
    if not color:
        r, g, b = img.convert("RGB").split()
        from PIL import ImageChops
        if ImageChops.difference(r, g).getbbox() is None and ImageChops.difference(g, b).getbbox() is None:
            return r
    return img.convert("RGB")


def _png_bytes(img: Image.Image, dpi: int) -> bytes:
    buf = io.BytesIO()
    kw = dict(format="PNG", dpi=(dpi, dpi), compress_level=6)
    img.save(buf, **kw)
    return buf.getvalue()


def _jpeg_bytes(img: Image.Image, quality: int = 86) -> bytes:
    buf = io.BytesIO()
    img.convert("RGB").save(buf, format="JPEG", quality=quality, optimize=True)
    return buf.getvalue()


def _preview_image(img: Image.Image, max_h: int = 1000) -> Image.Image:
    im = img.convert("RGB")
    if im.height > max_h:
        w = max(1, round(im.width * max_h / im.height))
        im = im.resize((w, max_h), Image.Resampling.LANCZOS)
    return im


def _contact_sheet(thumbs: List[tuple], gap: int = 28, pad: int = 32) -> Image.Image:
    """thumbs = [(label, PIL preview)] → single JPEG-able contact sheet."""
    if not thumbs:
        return Image.new("RGB", (400, 120), "#e9e6df")
    h = max(im.height for _, im in thumbs)
    widths = [im.width for _, im in thumbs]
    W = pad * 2 + sum(widths) + gap * (len(thumbs) - 1)
    Hh = pad * 2 + h + 40
    sheet = Image.new("RGB", (W, Hh), "#e9e6df")
    d = ImageDraw.Draw(sheet)
    try:
        import os
        font_path = os.path.join(os.environ.get("WINDIR", ""), "Fonts", "arial.ttf")
        f = ImageFont.truetype(font_path, 20) if os.path.isfile(font_path) else ImageFont.load_default()
    except Exception:
        f = ImageFont.load_default()
    x = pad
    for label, im in thumbs:
        # soft frame
        d.rectangle([x - 1, pad - 1, x + im.width + 1, pad + im.height + 1], outline="#b9b4a8")
        sheet.paste(im, (x, pad))
        d.text((x, pad + h + 10), label, fill="#333333", font=f)
        x += im.width + gap
    return sheet


# --------------------------------------------------------------------------
# build
# --------------------------------------------------------------------------
def cmd_build(args) -> int:
    t0 = time.time()
    project_dir = Path(args.project).resolve()
    book, pages, errors, warnings = validate_project(project_dir)
    for w in warnings:
        log(f"[warn] {w}")
    if errors:
        for e in errors:
            log(f"[error] {e}")
        log(f"validation failed: {len(errors)} error(s)")
        return 2
    for w in warnings:
        pass
    only = None
    if args.only:
        only = {s.strip() for s in args.only.split(",") if s.strip()}
        unknown = only - {p["id"] for p in pages}
        if unknown:
            log(f"[error] --only refers to unknown page id(s): {sorted(unknown)}")
            return 2
        pages = [p for p in pages if p["id"] in only]

    emit_stdout = bool(args.emit_stdout)
    out_dir = Path(args.out or "out")
    emitter = Emitter(out_dir, mode="stdout" if emit_stdout else "direct")
    dpi = int(book.get("dpi", 300))
    bleed_mm = float(book.get("bleed_mm", 3.0))
    prefix = book.get("output_prefix", "manga_sample")
    do_png = not args.no_png
    bleed_on = (not args.no_bleed) and (not args.no_png)
    do_pdf = not args.no_pdf
    do_preview = not args.no_preview
    renderer = PageRenderer(project_dir, book)
    meta_base = {
        "title": args.title or book.get("title", ""),
        "author": book.get("author", "manga-studio"),
        "subject": book.get("subtitle", ""),
        "creator": f"b6manga {__version__}",
        "keywords": book.get("keywords", "manga, B6, tankobon, 300dpi"),
    }

    rendered: List[dict] = []
    for i, p in enumerate(pages):
        page = p["page"]
        role = p["role"]
        ctx = RenderContext(project_dir, book, page, p["id"], index=i, number=p["number"], role=role,
                            color=p["color"], bleed_mm=0.0, dpi=dpi)
        t1 = time.time()
        img = renderer.render(page, ctx)
        out_img = _normalise_image(img, ctx.color)
        png = _png_bytes(out_img, dpi)
        rec = {"id": p["id"], "role": role, "number": p["number"], "color": ctx.color, "layout": p["layout"],
               "trim": {"file": f"png/{p['id']}.png", "px": [out_img.width, out_img.height], "mode": out_img.mode, "bytes": len(png)},
               "png": png, "img": out_img}
        if bleed_on:
            ctx_b = RenderContext(project_dir, book, page, p["id"], index=i, number=p["number"], role=role,
                                  color=p["color"], bleed_mm=bleed_mm, dpi=dpi)
            bimg = renderer.render(page, ctx_b)
            bout = _normalise_image(bimg, ctx_b.color)
            bpng = _png_bytes(bout, dpi)
            rec["bleed"] = {"file": f"print/bleed/{p['id']}.png", "px": [bout.width, bout.height], "mode": bout.mode,
                            "bytes": len(bpng), "bleed_mm": bleed_mm}
            rec["bleed_png"] = bpng
            rec["bleed_img"] = bout
        if do_preview:
            pv = _preview_image(out_img, 1000)
            rec["preview"] = _jpeg_bytes(pv, 86)
            rec["preview_img"] = pv
        rendered.append(rec)
        log(f"[render] {p['id']} ({role}) {out_img.width}x{out_img.height} {out_img.mode} in {time.time() - t1:.2f}s")

    # ---------------- PNG outputs
    if do_png:
        for rec in rendered:
            emitter.add(rec["trim"]["file"], rec["png"])
        if bleed_on:
            for rec in rendered:
                emitter.add(rec["bleed"]["file"], rec["bleed_png"])

    # ---------------- previews + contact sheet
    if do_preview:
        thumbs = []
        for rec in rendered:
            emitter.add(f"preview/{rec['id']}.jpg", rec["preview"])
            label = f"{rec['id']} · {rec['role']}"
            thumbs.append((label, rec["preview_img"]))
        sheet = _contact_sheet(thumbs)
        emitter.add("preview/contact_sheet.jpg", _jpeg_bytes(sheet, 88))

    # ---------------- PDFs
    pdfs_info = []
    if do_pdf:
        jpeg_q = int(args.pdf_jpeg) if args.pdf_jpeg else 0
        def pdf_bytes(rec, bleed=False):
            if jpeg_q and jpeg_q > 0:
                im = rec["bleed_img"] if bleed else rec["img"]
                buf = io.BytesIO()
                if im.mode == "L":
                    im.save(buf, format="JPEG", quality=jpeg_q, optimize=True)
                else:
                    im.save(buf, format="JPEG", quality=jpeg_q, subsampling=0, optimize=True)
                return buf.getvalue()
            return rec["bleed_png"] if bleed else rec["png"]

        cover_recs = [r for r in rendered if r["role"] == "cover"]
        interior_recs = [r for r in rendered if r["role"] != "cover" and next(p for p in pages if p["id"] == r["id"])["entry"].get("interior", True) is not False]
        all_items = [(r["id"], pdf_bytes(r, False)) for r in rendered]
        trim_w, trim_h = ctx.trim_w_mm, ctx.trim_h_mm
        if len(rendered) >= 1:
            data = build_trim_pdf(all_items, trim_w, trim_h, meta_base)
            name = f"{prefix}_book.pdf"
            emitter.add(f"pdf/{name}", data)
            pdfs_info.append({"file": f"pdf/{name}", "pages": [r["id"] for r in rendered], "kind": "book (cover→interior order)"})
        if interior_recs:
            data = build_trim_pdf([(r["id"], pdf_bytes(r, False)) for r in interior_recs], trim_w, trim_h,
                                  dict(meta_base, subject=(meta_base["subject"] + " · interior").strip(" ·")))
            name = f"{prefix}_interior.pdf"
            emitter.add(f"pdf/{name}", data)
            pdfs_info.append({"file": f"pdf/{name}", "pages": [r["id"] for r in interior_recs], "kind": "interior"})
        if cover_recs:
            data = build_trim_pdf([(r["id"], pdf_bytes(r, False)) for r in cover_recs], trim_w, trim_h,
                                  dict(meta_base, subject=(meta_base["subject"] + " · cover").strip(" ·")))
            name = f"{prefix}_cover.pdf"
            emitter.add(f"pdf/{name}", data)
            pdfs_info.append({"file": f"pdf/{name}", "pages": [r["id"] for r in cover_recs], "kind": "cover"})
        if bleed_on and interior_recs:
            data = build_bleed_pdf([(r["id"], pdf_bytes(r, True)) for r in interior_recs], trim_w, trim_h, bleed_mm, meta_base, marks=False)
            name = f"{prefix}_interior_bleed.pdf"
            emitter.add(f"pdf/{name}", data)
            pdfs_info.append({"file": f"pdf/{name}", "pages": [r["id"] for r in interior_recs], "kind": "interior bleed (trim+3mm)"})
            if args.marks:
                data = build_bleed_pdf([(r["id"], pdf_bytes(r, True)) for r in interior_recs], trim_w, trim_h, bleed_mm, meta_base, marks=True)
                name = f"{prefix}_interior_bleed_marks.pdf"
                emitter.add(f"pdf/{name}", data)
                pdfs_info.append({"file": f"pdf/{name}", "pages": [r["id"] for r in interior_recs], "kind": "interior bleed + crop marks"})
        if bleed_on and cover_recs:
            data = build_bleed_pdf([(r["id"], pdf_bytes(r, True)) for r in cover_recs], trim_w, trim_h, bleed_mm, meta_base, marks=False)
            name = f"{prefix}_cover_bleed.pdf"
            emitter.add(f"pdf/{name}", data)
            pdfs_info.append({"file": f"pdf/{name}", "pages": [r["id"] for r in cover_recs], "kind": "cover bleed (trim+3mm)"})

    # ---------------- report
    report = {
        "engine": f"b6manga {__version__}",
        "generated_at": _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds"),
        "project": str(project_dir),
        "title": meta_base["title"],
        "dpi": dpi,
        "trim_mm": [ctx.trim_w_mm, ctx.trim_h_mm],
        "bleed_mm": bleed_mm,
        "elapsed_s": round(time.time() - t0, 2),
        "pages": [{k: v for k, v in rec.items() if k not in ("png", "img", "bleed_png", "bleed_img", "preview", "preview_img")} for rec in rendered],
        "pdfs": pdfs_info,
    }
    for rec in rendered:
        rec.pop("img", None); rec.pop("bleed_img", None); rec.pop("preview_img", None)
    # outputs lists every artifact emitted before the report itself
    report["outputs"] = list(emitter.manifest)
    data = json.dumps(report, ensure_ascii=False, indent=2).encode("utf-8")
    emitter.add("report.json", data)
    emitter.finish()
    log(f"[done] {len(rendered)} page(s), {len(emitter.manifest)} file(s), {time.time() - t0:.2f}s → {out_dir}")
    return 0


# --------------------------------------------------------------------------
# validate / inspect / fonts / version
# --------------------------------------------------------------------------
def cmd_validate(args) -> int:
    project_dir = Path(args.project).resolve()
    try:
        book, pages, errors, warnings = validate_project(project_dir)
    except Exception as exc:
        log(f"[error] {exc}")
        return 2
    for w in warnings:
        log(f"[warn] {w}")
    for e in errors:
        log(f"[error] {e}")
    summary = {"project": str(project_dir), "title": book.get("title"), "pages": len(pages),
               "page_ids": [p["id"] for p in pages], "errors": errors, "warnings": warnings}
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if not errors else 1


def cmd_inspect_pdf(args) -> int:
    import fitz
    infos = []
    for path in args.pdfs:
        doc = fitz.open(path)
        info = {"file": str(path), "pages": len(doc), "metadata": {k: v for k, v in (doc.metadata or {}).items() if v}, "page_info": []}
        for i, page in enumerate(doc):
            r = page.rect
            entry = {"index": i + 1, "page_mm": [round(r.width * 25.4 / 72, 3), round(r.height * 25.4 / 72, 3)]}
            for name in ("mediabox", "cropbox", "trimbox", "bleedbox", "artbox"):
                try:
                    b = getattr(page, name)
                    entry[name + "_mm"] = [round(v * 25.4 / 72, 3) for v in (b.x0, b.y0, b.x1, b.y1)]
                except Exception:
                    pass
            imgs = page.get_images(full=True)
            entry["images"] = len(imgs)
            if imgs:
                xref = imgs[0][0]
                d = doc.extract_image(xref)
                entry["image_px"] = [d["width"], d["height"]]
                entry["image_ext"] = d["ext"]
                try:
                    bb = page.get_image_bbox(imgs[0])
                    bw_pt, bh_pt = float(bb.width), float(bb.height)
                    entry["image_bbox_mm"] = [round(bb.x0 * 25.4 / 72, 3), round(bb.y0 * 25.4 / 72, 3), round(bb.x1 * 25.4 / 72, 3), round(bb.y1 * 25.4 / 72, 3)]
                    if bw_pt > 0 and bh_pt > 0:
                        entry["effective_dpi"] = [round(d["width"] / (bw_pt / 72.0), 1), round(d["height"] / (bh_pt / 72.0), 1)]
                except Exception:
                    pass
            info["page_info"].append(entry)
        infos.append(info)
    print(json.dumps(infos, ensure_ascii=False, indent=2))
    return 0


def cmd_fonts(args) -> int:
    from .fonts import font_path, FontError
    rows = []
    for a in ALIASES:
        try:
            p, idx = font_path(a)
            rows.append({"alias": a, "path": p, "index": idx, "ok": True})
        except FontError as exc:
            rows.append({"alias": a, "ok": False, "error": str(exc)})
    print(json.dumps(rows, ensure_ascii=False, indent=2))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="b6manga", description="B6 tankobon manga layout & binding engine (prototype)")
    ap.add_argument("--version", action="version", version=f"b6manga {__version__}")
    sub = ap.add_subparsers(dest="cmd", required=True)

    b = sub.add_parser("build", help="render PNG pages, previews, PDFs and a report")
    b.add_argument("--project", required=True, help="project directory containing book.json")
    b.add_argument("--out", default="out", help="output directory (written by PowerShell when --emit-stdout is used)")
    b.add_argument("--emit-stdout", action="store_true", help="stream files as base64 frames on stdout instead of writing them")
    b.add_argument("--only", default=None, help="comma separated page ids (subset)")
    b.add_argument("--no-png", action="store_true")
    b.add_argument("--no-bleed", action="store_true")
    b.add_argument("--no-pdf", action="store_true")
    b.add_argument("--no-preview", action="store_true")
    b.add_argument("--marks", action="store_true", help="also produce crop-mark sheet PDF")
    b.add_argument("--pdf-jpeg", type=int, default=0, metavar="Q", help="re-encode PDF images as JPEG at quality Q (e.g. 92) to shrink 50-page books")
    b.add_argument("--title", default=None, help="override PDF title metadata")
    b.set_defaults(func=cmd_build)

    v = sub.add_parser("validate", help="validate a project JSON")
    v.add_argument("--project", required=True)
    v.set_defaults(func=cmd_validate)

    ip = sub.add_parser("inspect-pdf", help="print PDF page sizes / boxes / image DPI as JSON")
    ip.add_argument("pdfs", nargs="+")
    ip.set_defaults(func=cmd_inspect_pdf)

    f = sub.add_parser("fonts", help="list font aliases and their resolved files")
    f.set_defaults(func=cmd_fonts)

    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())

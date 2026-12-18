"""PDF assembly with ReportLab: exact B6 trim size, cover→interior order,
optional 3 mm bleed with TrimBox/BleedBox and optional crop marks."""
from __future__ import annotations

import io
from typing import Iterable, List, Optional, Sequence, Tuple

from reportlab.lib.units import mm as MM
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas as rl_canvas


def _set_meta(c, meta: dict) -> None:
    meta = meta or {}
    c.setTitle(meta.get("title", ""))
    c.setAuthor(meta.get("author", ""))
    c.setSubject(meta.get("subject", ""))
    c.setCreator(meta.get("creator", "b6manga"))
    c.setKeywords(meta.get("keywords", "manga, B6, tankobon, 300dpi"))


def _draw(c, data: bytes, x_pt: float, y_pt: float, w_pt: float, h_pt: float) -> None:
    img = ImageReader(io.BytesIO(data))
    c.drawImage(img, x_pt, y_pt, width=w_pt, height=h_pt, preserveAspectRatio=False, mask=None)


def build_trim_pdf(items: Sequence[Tuple[str, bytes]], trim_w_mm: float, trim_h_mm: float,
                   meta: Optional[dict] = None) -> bytes:
    """items = [(page_id, image_bytes), ...] in final reading order."""
    buf = io.BytesIO()
    pw, ph = trim_w_mm * MM, trim_h_mm * MM
    c = rl_canvas.Canvas(buf, pagesize=(pw, ph), pageCompression=1)
    _set_meta(c, meta or {})
    for _pid, data in items:
        _draw(c, data, 0.0, 0.0, pw, ph)
        c.setTrimBox([0, 0, pw, ph])
        c.setArtBox([0, 0, pw, ph])
        c.setBleedBox([0, 0, pw, ph])
        c.showPage()
    c.save()
    return buf.getvalue()


def build_bleed_pdf(items: Sequence[Tuple[str, bytes]], trim_w_mm: float, trim_h_mm: float,
                    bleed_mm: float = 3.0, meta: Optional[dict] = None,
                    marks: bool = False, slug_mm: float = 6.0,
                    jpeg_quality: Optional[int] = None) -> bytes:
    """Print version: every image is a bleed-rendered page.

    Without marks: page = trim + 2×bleed, TrimBox inset by bleed, BleedBox = page.
    With marks:    page = trim + 2×(bleed + slug); crop marks drawn in the slug
                   area, TrimBox/BleedBox set accordingly.
    """
    buf = io.BytesIO()
    bleed = bleed_mm * MM
    if marks:
        slug = slug_mm * MM
        pw = trim_w_mm * MM + 2 * (bleed + slug)
        ph = trim_h_mm * MM + 2 * (bleed + slug)
        iw = trim_w_mm * MM + 2 * bleed
        ih = trim_h_mm * MM + 2 * bleed
        img_x = img_y = slug
    else:
        slug = 0.0
        pw = trim_w_mm * MM + 2 * bleed
        ph = trim_h_mm * MM + 2 * bleed
        iw, ih = pw, ph
        img_x = img_y = 0.0
    c = rl_canvas.Canvas(buf, pagesize=(pw, ph), pageCompression=1)
    _set_meta(c, meta or {})
    tx0, ty0 = img_x + bleed, img_y + bleed
    tx1, ty1 = tx0 + trim_w_mm * MM, ty0 + trim_h_mm * MM
    bx0, by0 = img_x, img_y
    bx1, by1 = img_x + iw, img_y + ih
    for _pid, data in items:
        if jpeg_quality:
            from PIL import Image
            im = Image.open(io.BytesIO(data))
            if im.mode not in ("L", "RGB"):
                im = im.convert("RGB")
            jb = io.BytesIO()
            im.save(jb, "JPEG", quality=int(jpeg_quality), subsampling=0 if im.mode == "RGB" else 2, optimize=True)
            data = jb.getvalue()
        _draw(c, data, img_x, img_y, iw, ih)
        c.setTrimBox([tx0, ty0, tx1, ty1])
        c.setArtBox([tx0, ty0, tx1, ty1])
        c.setBleedBox([bx0, by0, bx1, by1])
        if marks:
            c.setLineWidth(0.25)
            c.setStrokeColorRGB(0, 0, 0)
            off = 1.0 * MM
            ln = 4.5 * MM
            gap = bleed
            # crop marks sit in the slug area, 1mm outside the bleed edge
            for y in (ty0, ty1):
                c.line(tx0 - gap - off, y, tx0 - gap - off - ln, y)
                c.line(tx1 + gap + off, y, tx1 + gap + off + ln, y)
            for x in (tx0, tx1):
                c.line(x, ty0 - gap - off, x, ty0 - gap - off - ln)
                c.line(x, ty1 + gap + off, x, ty1 + gap + off + ln)
        c.showPage()
    c.save()
    return buf.getvalue()

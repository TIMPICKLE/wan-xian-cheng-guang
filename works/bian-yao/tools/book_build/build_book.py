#!/usr/bin/env python3
"""《变爻》CHANGING LINES final book assembly (B6 128x182 mm, 300 dpi, 60 interior pages).

Modes
-----
  --mode check     inventory / validation only (read-only; prints JSON)
  --mode selftest  60 SYNTHETIC placeholder pages via --lettered-dir (must live under scratch/);
                   outputs MUST go to a non-official dir (default wrapper: 07_book/final/selftest_synthetic/)
  --mode full      OFFICIAL build: requires all 60 pages at duel_manga/06_pages/lettered/p01..p60.png
                   default output: duel_manga/07_book/final/out_v1_0/

Artifacts
---------
  bianyao_book_full.pdf (62 = front RGB + P01..P60 Gray + back RGB)
  bianyao_interior.pdf (60 Gray) / bianyao_interior_bleed.pdf (134x188, trim 128x182 inset 3)
  bianyao_interior_print.pdf (146x200, crop marks + slug)
  bianyao_cover_spread_bleed.pdf (267x188 RGB, TrimBox 261x182)
  bianyao_cover_spread_print.pdf (279x200 RGB, crop/fold ticks + slug SPINE 5.0mm ESTIMATE)
  contact_sheet_8x8.jpg (2242x3502), thumbs/ (front + 60 + back), manifest.json
Main book target < 100MB: starts at --jpeg-quality (default 92) and retries 88 / 85 automatically;
attempts and chosen quality are logged and recorded in manifest.json. Interior images are converted
to 8-bit DeviceGray (Pillow L / ITU-R 601); front/back/spread stay DeviceRGB. Metadata uses only the
public pen name TIMPICKLE (no e-mail / personal name / local paths). TOC: 封面 → 四幕 → 每页二级书签 → 封底.
--emit-stdout streams @@MANGAFILE@@ frames for build_book.ps1 (safe non-EFS writes + SHA-256).
Adapted from the verified manga/07_book/scripts/build_book.py (old work untouched).
"""
from __future__ import annotations

import argparse
import base64
import datetime as _dt
import hashlib
import io
import json
import math
import re
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from reportlab.lib.units import mm as RL_MM
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas as rl_canvas

import fitz  # PyMuPDF (read metadata / TOC / raster verification helper; also used to finalize metadata+TOC)

HERE = Path(__file__).resolve().parent          # duel_manga/07_book/scripts
BOOK_DIR = HERE.parent                           # duel_manga/07_book
DUEL_DIR = BOOK_DIR.parent                       # duel_manga
MANGA_DIR = DUEL_DIR                             # workspace-relative path helper alias
LETTERED_DIR = DUEL_DIR / "06_pages" / "lettered"
COVER_OUT_DIR = BOOK_DIR / "cover" / "out"
STORY_DIR = DUEL_DIR / "02_story"
FINAL_DIR = BOOK_DIR / "final" / "out_v1_0"
SELFTEST_DIR = BOOK_DIR / "final" / "selftest_synthetic"
PROD_DIR = DUEL_DIR / "04_production"
N_PAGES = 60
MAX_MAIN_MB = 100.0

TRIM_W, TRIM_H = 128.0, 182.0
DPI = 300
TRIM_PX = (1512, 2150)
FRONT_PX = (1512, 2150)
BACK_PX = (1512, 2150)
SPREAD_PX = (3083, 2150)
BLEED_MM = 3.0
OUTER_MM = 6.0                    # marks version: page edge -> bleed edge (bleed 3 + slug 3)
SPINE_MM = 5.0
SPINE_PX = 59
PRINT_MEDIA_INTERIOR_MM = (146.0, 200.0)
PRINT_MEDIA_SPREAD_MM = (279.0, 200.0)
SPINE_ASSUMPTION = ("书脊 5.0 mm 为估算值：60页内文=30张纸，假设80g/m²胶版/轻型纸单张约0.10–0.12 mm（书芯约3.0–3.6 mm），"
                    "250g铜卡封面+覆膜包边及胶层约0.6–1.2 mm，合计约3.6–4.8 mm，向上取整并预留余量按5.0 mm（59px）计；"
                    "实际书脊须以待印纸张与印厂打样实测为准。展开折线位于成品 x=128 mm 与 x=133 mm（自成品左缘），"
                    "即在 279×200 mm 印刷标记版页面 x=137 mm 与 x=142 mm。")
FRONT_COVER = "front_A.png"
BACK_COVER = "back.png"
SPREAD_COVER = "spread_A.png"
EMIT_CHUNK = 57344                # base64 chars per stdout line (must be a multiple of 4 for PowerShell)

CHAPTERS = [
    {"key": "act1", "title": "第一幕 入界", "start": 1, "end": 12},
    {"key": "act2", "title": "第二幕 白页战", "start": 13, "end": 26},
    {"key": "act3", "title": "第三幕 借来的王座", "start": 27, "end": 42},
    {"key": "act4", "title": "第四幕 树心", "start": 43, "end": 60},
]

BASE_META = {
    "author": "TIMPICKLE",
    "creator": "TIMPICKLE WORKS · build_book.py",
    "producer": "ReportLab + PyMuPDF",
    "keywords": "变爻, CHANGING LINES, TIMPICKLE, 原创漫画, 卡牌决斗, B6, 单行本, 竖排, 虚构作品, AI ART WORKS 02",
}


def log(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)


class BuildError(Exception):
    def __init__(self, errors):
        self.errors = list(errors)
        super().__init__("; ".join(self.errors))


# ---------------------------------------------------------------------------
# naming / metadata helpers
# ---------------------------------------------------------------------------
def names_for(mode: str) -> dict:
    return {
        "main": "bianyao_book_full.pdf",
        "interior": "bianyao_interior.pdf",
        "bleed": "bianyao_interior_bleed.pdf",
        "print": "bianyao_interior_print.pdf",
        "cover_bleed": "bianyao_cover_spread_bleed.pdf",
        "cover_print": "bianyao_cover_spread_print.pdf",
        "contact": "contact_sheet_8x8.jpg",
        "contact_alias": None,
        "thumbs_dir": "thumbs",
        "manifest": "manifest.json",
        "report": "verification_report.json",
        "pdf_tag": "BIANYAO V1.0 FINAL | P01-P60" if mode == "full" else "SYNTHETIC SELFTEST - NOT FINAL ART | P01-P60",
    }


def metadata_for(mode: str, tag: str) -> dict:
    synthetic = mode != "full"
    mark = "【合成自测·占位页·非成稿】" if synthetic else ""
    pages_txt = "P01–P60"
    sub = "六十四种我，一个都不删"
    n_pages = 62
    out = {}
    out["main"] = dict(BASE_META, title="变爻",
                       subject=f"{sub}｜终装定稿 V1.0{mark}｜封面＋{pages_txt}＋封底（共{n_pages}页）｜B6 128×182 mm｜300 dpi｜封面封底 DeviceRGB / 内文 DeviceGray")
    out["interior"] = dict(BASE_META, title="变爻 · 内文（全60页）" + mark,
                           subject=f"{sub}｜内文 {pages_txt}（60页）{mark}｜B6 128×182 mm｜300 dpi｜8-bit DeviceGray")
    out["bleed"] = dict(BASE_META, title="变爻 · 内文印刷版（3mm出血）" + mark,
                        subject=f"内文 {pages_txt}（60页）{mark}｜MediaBox/BleedBox 134×188 mm｜TrimBox 128×182 mm（3 mm出血）｜300 dpi｜DeviceGray")
    out["print"] = dict(BASE_META, title="变爻 · 内文印刷版（3mm出血＋裁切标记）" + mark,
                        subject=f"内文 {pages_txt}（60页）{mark}｜MediaBox 146×200 mm｜BleedBox 134×188｜TrimBox 128×182｜300 dpi｜DeviceGray｜裁切标记")
    out["cover_bleed"] = dict(BASE_META, title="变爻 · 封面展开印刷版（3mm出血）" + mark,
                              subject=f"封面展开｜MediaBox/BleedBox 267×188 mm｜TrimBox 261×182 mm（封底128＋书脊5.0mm估算＋前封128）｜300 dpi｜DeviceRGB{mark}")
    out["cover_print"] = dict(BASE_META, title="变爻 · 封面展开印刷版（3mm出血＋裁切/折线标记）" + mark,
                              subject=f"封面展开｜MediaBox 279×200 mm｜BleedBox 267×188｜TrimBox 261×182｜书脊5.0mm为估算，以印厂打样为准｜300 dpi｜DeviceRGB{mark}")
    return out


# ---------------------------------------------------------------------------
# source validation
# ---------------------------------------------------------------------------
def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def compress_ids(nums):
    nums = sorted(nums)
    out = []
    i = 0
    while i < len(nums):
        j = i
        while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1:
            j += 1
        out.append(f"p{nums[i]:02d}" if i == j else f"p{nums[i]:02d}–p{nums[j]:02d}")
        i = j + 1
    return ", ".join(out)


def load_page_types():
    types = {}
    for sp in sorted(STORY_DIR.glob("script_act*.md")) if STORY_DIR.exists() else []:
        for line in sp.read_text(encoding="utf-8", errors="ignore").splitlines():
            m = re.match(r"^##\s*P(\d{1,2})\s*[｜|]\s*(.+?)\s*$", line.strip())
            if m:
                n = int(m.group(1))
                t = re.sub(r"[（(].*?[）)]", "", m.group(2)).strip()
                if t and 1 <= n <= N_PAGES:
                    types[n] = t[:18]
    return types


def page_bookmark_title(n: int, types: dict) -> str:
    t = types.get(n, "正文")
    return f"P{n:02d}｜{t}"


def _rel_path(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(MANGA_DIR.parent)).replace("\\", "/")
    except Exception:  # noqa: BLE001
        return str(path.resolve()).replace("\\", "/")


def _inspect_page(path: Path, n: int) -> dict:
    info = {"n": n, "id": f"p{n:02d}", "path": _rel_path(path),
            "abs_path": str(path.resolve())}
    with Image.open(path) as im:
        info["format"] = im.format
        info["width"], info["height"] = im.size
        info["source_mode"] = im.mode
        dpi = im.info.get("dpi")
        info["source_dpi"] = [round(float(v), 4) if v is not None else None for v in (dpi or (None, None))]
        im.load()
        if im.mode not in ("RGB", "L"):
            raise ValueError(f"不支持的源模式 {im.mode}（仅接受 RGB 或 L 灰度）")
        rgb = im.convert("RGB")
        arr = np.asarray(rgb, dtype=np.int16)
        if im.mode == "RGB":
            d1 = np.abs(arr[..., 0] - arr[..., 1]); d2 = np.abs(arr[..., 1] - arr[..., 2])
            info["chroma_mean_absdiff"] = round(float((d1.mean() + d2.mean()) / 2.0), 4)
            info["chroma_max_absdiff"] = int(max(d1.max(), d2.max()))
            info["chroma_note"] = ("源为 RGB 但仅轻微色调/纸色（近灰度）；按内文规范以 ITU-R 601 luma 转 8-bit DeviceGray 输出"
                                   if info["chroma_mean_absdiff"] < 8.0 else
                                   "源 RGB 具有较强彩色分量；仍按要求转为内文灰度，请人工确认该页是否本应为彩页")
        gray = rgb.convert("L")
        g = np.asarray(gray, dtype=np.uint8)
        info["gray_stats"] = {"min": int(g.min()), "max": int(g.max()), "mean": round(float(g.mean()), 2),
                              "std": round(float(g.std()), 2)}
    info["bytes"] = path.stat().st_size
    info["sha256"] = file_sha256(path)
    return info


def _inspect_cover(path: Path, key: str, expected_px) -> dict:
    info = {"key": key, "path": str(path.relative_to(MANGA_DIR.parent)).replace("\\", "/"),
            "abs_path": str(path.resolve())}
    with Image.open(path) as im:
        info.update(format=im.format, width=im.width, height=im.height, source_mode=im.mode)
        dpi = im.info.get("dpi")
        info["source_dpi"] = [round(float(v), 4) if v is not None else None for v in (dpi or (None, None))]
        im.load()
        rgb = im.convert("RGB")
        arr = np.asarray(rgb, dtype=np.int16)
        info["chroma_mean"] = round(float((arr.max(axis=2) - arr.min(axis=2)).mean()), 3)
    info["bytes"] = path.stat().st_size
    info["sha256"] = file_sha256(path)
    return info


def validate_sources(mode: str, strict_missing: bool = True, lettered_dir=None) -> dict:
    """Validate cover assets + lettered pages. mode in check/selftest/full.

    lettered_dir overrides the official duel_manga/06_pages/lettered ONLY for check/selftest dry-runs;
    production full builds must use the official directory.
    """
    errors, warnings = [], []
    ldir = Path(lettered_dir).resolve() if lettered_dir else LETTERED_DIR
    present = [n for n in range(1, N_PAGES + 1) if (ldir / f"p{n:02d}.png").exists()]
    missing = [n for n in range(1, N_PAGES + 1) if n not in present]
    inventory = {"expected": N_PAGES, "present": present, "present_count": len(present), "missing": missing,
                 "missing_count": len(missing), "missing_compact": compress_ids(missing),
                 "lettered_dir": _rel_path(ldir), "official_lettered_dir": _rel_path(LETTERED_DIR),
                 "source_kind": "official_lettered" if ldir == LETTERED_DIR.resolve() else "external_override"}
    if mode == "check":
        targets = present
    elif mode == "selftest":
        targets = list(range(1, N_PAGES + 1))
        if missing:
            errors.append(f"合成自测需要 60 张占位页：{len(present)}/60 在库，缺 {compress_ids(missing)}（{ldir}）")
    else:  # full (official)
        targets = list(range(1, N_PAGES + 1))
        if missing:
            msg = f"字艺成稿未齐全：{len(present)}/60 页在库，缺 {len(missing)} 页（{compress_ids(missing)}）；full 模式拒绝生成不完整定稿 PDF（官方目录 {ldir}）"
            if strict_missing:
                errors.append(msg)
            else:
                warnings.append(msg)

    pages = []
    for n in targets:
        path = ldir / f"p{n:02d}.png"
        if not path.exists():
            continue
        local = []
        try:
            info = _inspect_page(path, n)
            if info["format"] != "PNG":
                local.append(f"格式应为 PNG，实为 {info['format']}")
            if (info["width"], info["height"]) != TRIM_PX:
                local.append(f"尺寸应为 {TRIM_PX[0]}×{TRIM_PX[1]} px，实为 {info['width']}×{info['height']}")
            if info["source_mode"] not in ("RGB", "L"):
                local.append(f"模式应为 RGB/L，实为 {info['source_mode']}")
            dx, dy = info["source_dpi"]
            if dx is None or dy is None or abs(dx - DPI) > 0.5 or abs(dy - DPI) > 0.5:
                local.append(f"300 dpi 元数据缺失或超差：{info['source_dpi']}")
            gs = info["gray_stats"]
            if gs["std"] < 8.0 or gs["max"] < 200 or gs["min"] > 80:
                local.append(f"内容疑似空白/异常：{gs}")
            pages.append(info)
        except Exception as exc:  # noqa: BLE001
            local.append(f"无法读取或校验失败：{exc}")
        for m in local:
            errors.append(f"{info.get('id', f'p{n:02d}')}: {m}")
        if local:
            warnings.append(f"{info.get('id', f'p{n:02d}')}: 校验失败（详见 errors）")

    covers = {}
    for key, name, expected_px, expected_mode in (("front", FRONT_COVER, FRONT_PX, "RGB"),
                                                  ("back", BACK_COVER, BACK_PX, "RGB"),
                                                  ("spread", SPREAD_COVER, SPREAD_PX, "RGB")):
        path = COVER_OUT_DIR / name
        if not path.exists():
            errors.append(f"封面资产缺失: {path}")
            continue
        try:
            ci = _inspect_cover(path, key, expected_px)
            if ci["format"] != "PNG":
                errors.append(f"封面 {name}: 格式应为 PNG，实为 {ci['format']}")
            if (ci["width"], ci["height"]) != expected_px:
                errors.append(f"封面 {name}: 尺寸应为 {expected_px[0]}×{expected_px[1]}，实为 {ci['width']}×{ci['height']}")
            if ci["source_mode"] != expected_mode:
                errors.append(f"封面 {name}: 模式应为 {expected_mode}，实为 {ci['source_mode']}")
            dx, dy = ci["source_dpi"]
            if dx is None or dy is None or abs(dx - DPI) > 0.5 or abs(dy - DPI) > 0.5:
                errors.append(f"封面 {name}: 300 dpi 元数据缺失或超差：{ci['source_dpi']}")
            if ci["chroma_mean"] < 1.0:
                errors.append(f"封面 {name}: 几乎无彩色（chroma_mean={ci['chroma_mean']}），请确认是否误用了灰度文件")
            covers[key] = ci
        except Exception as exc:  # noqa: BLE001
            errors.append(f"封面 {name}: 无法读取或校验失败：{exc}")
    if "front" in covers and "back" in covers and "spread" in covers:
        if covers["spread"]["width"] != covers["front"]["width"] + SPINE_PX + covers["back"]["width"]:
            errors.append("封面展开宽度与本稿 128+5+128 mm（1512+59+1512=3083 px）不一致，请确认书脊估算是否改动")
    inventory["covers_present"] = sorted(covers)
    src = {"mode": mode, "synthetic": mode == "selftest", "inventory": inventory, "pages": pages, "covers": covers,
           "errors": errors, "warnings": warnings, "page_types": load_page_types()}
    src["ready_for_full"] = (not missing) and (ldir == LETTERED_DIR.resolve()) and (
        not any(e for e in errors if not e.startswith("字艺成稿未齐全")))
    return src


# ---------------------------------------------------------------------------
# raster preparation
# ---------------------------------------------------------------------------
def pad_bleed_image(im: Image.Image, target_w: int, target_h: int, mode: str = "reflect") -> Image.Image:
    """Pad trim raster to the bleed canvas; trim stays 1:1.

    mode="edge"    : replicate the border pixels (used for interior pages whose outer 3 mm are white
                     paper margins with running heads / folios - mirroring would ghost reversed text).
    mode="reflect" : mirror outer 3 mm (used for the full-bleed colour cover spread).
    """
    arr = np.asarray(im)
    pl = (target_w - arr.shape[1]) // 2
    pr = target_w - arr.shape[1] - pl
    pt = (target_h - arr.shape[0]) // 2
    pb = target_h - arr.shape[0] - pt
    if arr.ndim == 2:
        padded = np.pad(arr, ((pt, pb), (pl, pr)), mode=mode)
    else:
        padded = np.pad(arr, ((pt, pb), (pl, pr), (0, 0)), mode=mode)
    return Image.fromarray(padded)


def encode_for_pdf(im: Image.Image, quality: int) -> bytes:
    buf = io.BytesIO()
    if quality and quality > 0:
        im.save(buf, format="JPEG", quality=int(quality), optimize=True, subsampling=0, dpi=(DPI, DPI))
    else:
        im.save(buf, format="PNG", optimize=False, compress_level=6, dpi=(DPI, DPI))
    return buf.getvalue()


def encode_thumb(im: Image.Image, quality: int = 86) -> bytes:
    buf = io.BytesIO()
    im.convert("RGB").save(buf, format="JPEG", quality=quality, optimize=True, subsampling=0)
    return buf.getvalue()


def make_thumb(im: Image.Image, width: int) -> Image.Image:
    rgb = im.convert("RGB")
    h = max(1, round(rgb.height * width / rgb.width))
    return rgb.resize((width, h), Image.Resampling.LANCZOS)


def prepare_payloads(src: dict, quality: int, thumb_w: int = 360) -> dict:
    bleed_w = round((TRIM_W + 2 * BLEED_MM) / 25.4 * DPI)      # 1583
    bleed_h = round((TRIM_H + 2 * BLEED_MM) / 25.4 * DPI)      # 2220
    spread_bleed_w = round((TRIM_W * 2 + SPINE_MM + 2 * BLEED_MM) / 25.4 * DPI)  # 3154
    spread_bleed_h = bleed_h
    pages = []
    for info in src["pages"]:
        with Image.open(info["abs_path"]) as im:
            gray = im.convert("L")
        trim_bytes = encode_for_pdf(gray, quality)
        padded = pad_bleed_image(gray, bleed_w, bleed_h, mode="edge")
        bleed_bytes = encode_for_pdf(padded, quality)
        del padded
        thumb_img = make_thumb(gray, thumb_w)
        thumb_bytes = encode_thumb(thumb_img)
        pages.append({**info, "trim_bytes": trim_bytes, "bleed_bytes": bleed_bytes,
                      "thumb_img": thumb_img, "thumb_bytes": thumb_bytes})
        del gray
    covers = {}
    for key in ("front", "back", "spread"):
        ci = src["covers"][key]
        with Image.open(ci["abs_path"]) as im:
            rgb = im.convert("RGB")
        if key == "spread":
            padded = pad_bleed_image(rgb, spread_bleed_w, spread_bleed_h, mode="reflect")
            covers["spread_bleed_bytes"] = encode_for_pdf(padded, quality)
            del padded
            covers["spread_source_size"] = [rgb.width, rgb.height]
        else:
            covers[key + "_bytes"] = encode_for_pdf(rgb, quality)
            covers[key + "_thumb_img"] = make_thumb(rgb, thumb_w)
            covers[key + "_thumb_bytes"] = encode_thumb(covers[key + "_thumb_img"])
        del rgb
    return {"pages": pages, "covers": covers, "bleed_px": [bleed_w, bleed_h],
            "spread_bleed_px": [spread_bleed_w, spread_bleed_h]}


# ---------------------------------------------------------------------------
# outline + PDF builders
# ---------------------------------------------------------------------------
def build_outline(items, type_map):
    entries = []
    if any(it["kind"] == "front" for it in items):
        entries.append([1, "封面", next(i for i, it in enumerate(items, 1) if it["kind"] == "front")])
    for ch in CHAPTERS:
        inc = [(i, it) for i, it in enumerate(items, 1) if it["kind"] == "interior" and ch["start"] <= it["n"] <= ch["end"]]
        if not inc:
            continue
        ctitle = f"{ch['title']}（P{ch['start']:02d}–P{ch['end']:02d}）"
        entries.append([1, ctitle, inc[0][0]])
        for page_no, it in inc:
            entries.append([2, page_bookmark_title(it["n"], type_map), page_no])
    if any(it["kind"] == "back" for it in items):
        entries.append([1, "封底", next(i for i, it in enumerate(items, 1) if it["kind"] == "back")])
    return entries


def finalize_pdf(raw: bytes, meta: dict, toc) -> bytes:
    doc = fitz.open(stream=raw, filetype="pdf")
    try:
        if toc:
            doc.set_toc(toc)
        doc.set_metadata(meta)
        out = doc.tobytes(garbage=3, deflate=True, encryption=fitz.PDF_ENCRYPT_NONE)
    finally:
        doc.close()
    return out


def _draw(c, data: bytes, x_pt: float, y_pt: float, w_pt: float, h_pt: float) -> None:
    c.drawImage(ImageReader(io.BytesIO(data)), x_pt, y_pt, width=w_pt, height=h_pt,
                preserveAspectRatio=False, mask=None)


def _set_boxes(c, media_w_pt, media_h_pt, trim_rect_pt, bleed_rect_pt):
    c.setTrimBox(trim_rect_pt)
    c.setArtBox(trim_rect_pt)
    c.setBleedBox(bleed_rect_pt)


def build_trim_pdf(items, meta: dict, toc) -> bytes:
    pw, ph = TRIM_W * RL_MM, TRIM_H * RL_MM
    buf = io.BytesIO()
    c = rl_canvas.Canvas(buf, pagesize=(pw, ph), pageCompression=1)
    c.setTitle(meta.get("title", "")); c.setAuthor(meta.get("author", ""))
    for it in items:
        _draw(c, it["data"], 0.0, 0.0, pw, ph)
        _set_boxes(c, pw, ph, [0, 0, pw, ph], [0, 0, pw, ph])
        c.showPage()
    c.save()
    return finalize_pdf(buf.getvalue(), meta, toc)


def build_bleed_pdf(bleed_items, trim_w: float, trim_h: float, meta: dict, toc) -> bytes:
    bleed = BLEED_MM * RL_MM
    pw = trim_w * RL_MM + 2 * bleed
    ph = trim_h * RL_MM + 2 * bleed
    buf = io.BytesIO()
    c = rl_canvas.Canvas(buf, pagesize=(pw, ph), pageCompression=1)
    c.setTitle(meta.get("title", "")); c.setAuthor(meta.get("author", ""))
    tx0, ty0 = bleed, bleed
    tx1, ty1 = tx0 + trim_w * RL_MM, ty0 + trim_h * RL_MM
    for it in bleed_items:
        _draw(c, it["bleed_bytes"], 0.0, 0.0, pw, ph)
        _set_boxes(c, pw, ph, [tx0, ty0, tx1, ty1], [0, 0, pw, ph])
        c.showPage()
    c.save()
    return finalize_pdf(buf.getvalue(), meta, toc)


def _draw_marks(c, tx0, ty0, tx1, ty1, bleed_pt, ln_pt=4 * RL_MM, off_pt=1 * RL_MM, lw=0.3):
    c.saveState()
    c.setLineWidth(lw)
    c.setStrokeColorRGB(0, 0, 0)
    c.setLineCap(0)
    gap = bleed_pt
    for y in (ty0, ty1):
        c.line(tx0 - gap - off_pt, y, tx0 - gap - off_pt - ln_pt, y)
        c.line(tx1 + gap + off_pt, y, tx1 + gap + off_pt + ln_pt, y)
    for x in (tx0, tx1):
        c.line(x, ty0 - gap - off_pt, x, ty0 - gap - off_pt - ln_pt)
        c.line(x, ty1 + gap + off_pt, x, ty1 + gap + off_pt + ln_pt)
    c.restoreState()


def build_marks_pdf(bleed_items, trim_w: float, trim_h: float, meta: dict, toc, *,
                    slug_tag: str, spread: bool = False) -> bytes:
    """3 mm bleed + crop marks + slug line. Page = trim + 2*(OUTER+BLEED) = trim + 18 mm each side."""
    bleed = BLEED_MM * RL_MM
    outer = OUTER_MM * RL_MM
    pw = trim_w * RL_MM + 2 * (outer + bleed)
    ph = trim_h * RL_MM + 2 * (outer + bleed)
    iw = trim_w * RL_MM + 2 * bleed
    ih = trim_h * RL_MM + 2 * bleed
    ix = iy = outer
    tx0 = ix + bleed; ty0 = iy + bleed
    tx1 = tx0 + trim_w * RL_MM; ty1 = ty0 + trim_h * RL_MM
    bx0, by0, bx1, by1 = ix, iy, ix + iw, iy + ih
    buf = io.BytesIO()
    c = rl_canvas.Canvas(buf, pagesize=(pw, ph), pageCompression=1)
    c.setTitle(meta.get("title", "")); c.setAuthor(meta.get("author", ""))
    if spread:
        slug_top = f"BIANYAO / CHANGING LINES  |  COVER SPREAD PRINT PROOF  |  {slug_tag}"
        slug_bottom = ("TRIM 261x182 mm = BACK 128 + SPINE 5.0 mm ESTIMATE (CONFIRM PAPER THICKNESS WITH PRINTER) + FRONT 128  |  "
                       "BLEED 3 mm  |  FOLD TICKS at x=137 & 142 mm from page left  |  MEDIA 279x200 mm  |  300 dpi  |  SPINE 5.0mm ESTIMATE")
    else:
        slug_top = f"BIANYAO / CHANGING LINES  |  INTERIOR PRINT PROOF  |  {slug_tag}"
        slug_bottom = ("TRIM 128x182 mm  |  BLEED 3 mm  |  MEDIA 146x200 mm  |  TRIMBOX 9,9,137,191 mm  |  "
                       "BLEEDBOX 6,6,140,194 mm  |  DEVICEGRAY 300 dpi")
    for it in bleed_items:
        _draw(c, it["bleed_bytes"], ix, iy, iw, ih)
        _set_boxes(c, pw, ph, [tx0, ty0, tx1, ty1], [bx0, by0, bx1, by1])
        _draw_marks(c, tx0, ty0, tx1, ty1, bleed)
        if spread:
            c.saveState()
            c.setLineWidth(0.4); c.setStrokeColorRGB(0, 0, 0); c.setLineCap(0)
            for dx_mm in (128.0, 128.0 + SPINE_MM):   # fold A (back|spine) and fold B (spine|front)
                x = tx0 + dx_mm * RL_MM
                c.line(x, 1.0 * RL_MM, x, 5.0 * RL_MM)
                c.line(x, ph - 1.0 * RL_MM, x, ph - 5.0 * RL_MM)
            c.restoreState()
        c.saveState()
        c.setFillColorRGB(0, 0, 0)
        c.setFont("Helvetica", 5.0)
        c.drawString(ix, ph - 3.4 * RL_MM, slug_top)
        c.setFont("Helvetica", 4.8)
        c.drawString(ix, 2.1 * RL_MM, slug_bottom)
        c.restoreState()
        c.showPage()
    c.save()
    return finalize_pdf(buf.getvalue(), meta, toc)


# ---------------------------------------------------------------------------
# contact sheet
# ---------------------------------------------------------------------------
def _font(size: int, bold: bool = False):
    for p in ([r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\arialbd.ttf"] if bold else
              [r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\arial.ttf"]):
        try:
            return ImageFont.truetype(p, size)
        except Exception:  # noqa: BLE001
            continue
    return ImageFont.load_default()


CONTACT_HEADER_H = 96
CONTACT_FOOTER_H = 46
CONTACT_LABEL_H = 32
CONTACT_GAP = 18
CONTACT_PAD = 18


def build_contact_sheet(cells, cols: int, title: str, subtitle: str, footer: str, cell_w: int) -> Image.Image:
    """cells = [(label, RGB PIL image)] in reading order."""
    rows = math.ceil(len(cells) / cols)
    cell_h = round(cell_w * TRIM_PX[1] / TRIM_PX[0])
    W = CONTACT_PAD * 2 + cols * cell_w + (cols - 1) * CONTACT_GAP
    H = (CONTACT_HEADER_H + rows * (cell_h + CONTACT_LABEL_H) + (rows - 1) * CONTACT_GAP
         + CONTACT_FOOTER_H + CONTACT_PAD)
    bg = (12, 18, 34); cream = (244, 232, 210); gold = (232, 199, 138); dim = (160, 172, 198)
    sheet = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(sheet)
    f_title = _font(30, True); f_sub = _font(17); f_label = _font(19, True); f_foot = _font(15)
    d.text((CONTACT_PAD, 15), title, fill=cream, font=f_title)
    d.text((CONTACT_PAD, 57), subtitle, fill=dim, font=f_sub)
    d.line([(CONTACT_PAD, CONTACT_HEADER_H - 7), (W - CONTACT_PAD, CONTACT_HEADER_H - 7)], fill=(112, 96, 62), width=1)
    for idx, (label, img) in enumerate(cells):
        r, cidx = divmod(idx, cols)
        x = CONTACT_PAD + cidx * (cell_w + CONTACT_GAP)
        y = CONTACT_HEADER_H + r * (cell_h + CONTACT_LABEL_H + CONTACT_GAP)
        thumb = img.convert("RGB").resize((cell_w, cell_h), Image.Resampling.LANCZOS)
        sheet.paste(thumb, (x, y))
        d.rectangle([x - 1, y - 1, x + cell_w, y + cell_h], outline=(92, 104, 128), width=1)
        tw = d.textlength(label, font=f_label)
        d.text((x + (cell_w - tw) / 2, y + cell_h + 6), label, fill=cream, font=f_label)
    d.text((CONTACT_PAD, H - CONTACT_PAD - 14), footer, fill=dim, font=f_foot)
    return sheet


# ---------------------------------------------------------------------------
# emitter
# ---------------------------------------------------------------------------
class BookEmitter:
    def __init__(self, out_dir: Path, mode: str):
        self.out_dir = Path(out_dir)
        self.mode = mode
        self.entries = []

    def add(self, rel: str, data: bytes) -> dict:
        rel = rel.replace("\\", "/")
        digest = hashlib.sha256(data).hexdigest()
        entry = {"path": rel, "bytes": len(data), "sha256": digest}
        if self.mode == "stdout":
            name_b64 = base64.b64encode(rel.encode("utf-8")).decode("ascii")
            out = sys.stdout
            out.write(f"@@MANGAFILE@@ {name_b64} {len(data)} {digest}\n")
            b64 = base64.b64encode(data)
            for i in range(0, len(b64), EMIT_CHUNK):
                out.write(b64[i:i + EMIT_CHUNK].decode("ascii"))
                out.write("\n")
            out.write("@@MANGAEND@@\n")
            out.flush()
        else:
            p = self.out_dir / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            with open(p, "wb") as fh:
                fh.write(data)
            log(f"[write] {rel} ({len(data):,} bytes)")
        self.entries.append(entry)
        log(f"[emit] {rel} {len(data):,} bytes sha256={digest[:12]}")
        return entry

    def finish(self):
        if self.mode == "stdout":
            sys.stdout.write(f"@@MANGADONE@@ {len(self.entries)}\n")
            sys.stdout.flush()


# ---------------------------------------------------------------------------
# main build
# ---------------------------------------------------------------------------
def run_check(lettered_dir=None) -> int:
    src = validate_sources("check", strict_missing=False, lettered_dir=lettered_dir)
    out = {"mode": "check", "ready_for_full": src["ready_for_full"], "inventory": src["inventory"],
           "covers": {k: {"path": v["path"], "width": v["width"], "height": v["height"], "mode": v["source_mode"],
                          "dpi": v["source_dpi"], "sha256": v["sha256"][:16]} for k, v in src["covers"].items()},
           "pages_validated": len(src["pages"]),
           "pages": [{"id": p["id"], "mode": p["source_mode"], "dpi": p["source_dpi"], "gray_stats": p["gray_stats"], "sha256_16": p["sha256"][:16]} for p in src["pages"]],
           "errors": src["errors"], "warnings": src["warnings"]}
    print(json.dumps(out, ensure_ascii=False, indent=2))
    log(f"[check] present {src['inventory']['present_count']}/60, missing {src['inventory']['missing_count']} "
        f"({src['inventory']['missing_compact']}); ready_for_full={src['ready_for_full']}; errors={len(src['errors'])}")
    return 0 if not src["errors"] else 1


def build(mode: str, quality: int, out_dir: Path, emit_stdout: bool, lettered_dir=None,
          max_main_mb: float = MAX_MAIN_MB, auto_quality: bool = True) -> int:
    t0 = time.time()
    if mode not in ("selftest", "full"):
        raise BuildError([f"unsupported build mode: {mode}"])
    out_res = Path(out_dir).resolve()
    if mode == "selftest":
        if not lettered_dir:
            raise BuildError(["--mode selftest 必须显式提供 --lettered-dir（位于 scratch/ 下的合成占位页目录）"])
        ldir = Path(lettered_dir).resolve()
        if ldir == LETTERED_DIR.resolve() or "scratch" not in [p.lower() for p in ldir.parts]:
            raise BuildError([f"selftest 的 --lettered-dir 必须位于 scratch/ 下且不得指向官方 lettered：{ldir}"])
        if out_res == FINAL_DIR.resolve() or str(out_res).lower().startswith(str(FINAL_DIR.resolve()).lower() + "\\"):
            raise BuildError(["selftest 输出不得写入官方 out_v1_0；请用 selftest_synthetic/ 等独立目录"])
    else:
        if lettered_dir:
            raise BuildError(["full 正式构建只读取官方 06_pages/lettered/，不接受 --lettered-dir 覆盖"])
        lettered_dir = None
    nm = names_for(mode)
    src = validate_sources(mode, strict_missing=True, lettered_dir=lettered_dir)
    if src["errors"]:
        raise BuildError(src["errors"])
    pages = src["pages"]
    log(f"[validate] mode={mode} pages={len(pages)} ({pages[0]['id']}..{pages[-1]['id']}); covers OK; "
        f"inventory {src['inventory']['present_count']}/60 present; source={src['inventory']['source_kind']}")
    for w in src["warnings"]:
        log(f"[warn] {w}")

    type_map = src["page_types"]
    metas = metadata_for(mode, nm["pdf_tag"])
    outline_spread = [[1, "封面展开（封底＋书脊 5.0mm 估算＋前封 front_A）", 1]]

    # ----- pick JPEG quality: default 92 -> 88 -> 85 until main book <= max_main_mb -----
    try_q = [quality] + ([q for q in (88, 85) if q < quality] if auto_quality and quality > 0 else [])
    max_bytes = int(max_main_mb * 1024 * 1024)
    attempts, payload, main_pdf, chosen_q = [], None, None, None
    for q in try_q:
        ts = time.time()
        cand = prepare_payloads(src, q)
        cov, pg = cand["covers"], cand["pages"]
        fit = {"kind": "front", "key": "front_cover", "data": cov["front_bytes"]}
        bit = {"kind": "back", "key": "back_cover", "data": cov["back_bytes"]}
        iits = [{"kind": "interior", "key": p["id"], "n": p["n"], "data": p["trim_bytes"],
                 "bleed_bytes": p["bleed_bytes"]} for p in pg]
        trial_main = build_trim_pdf([fit] + iits + [bit], metas["main"], build_outline([fit] + iits + [bit], type_map))
        ok = len(trial_main) <= max_bytes
        attempts.append({"quality": q, "main_bytes": len(trial_main), "main_mb": round(len(trial_main) / 1048576, 2),
                         "within_limit": ok, "prepare_and_main_s": round(time.time() - ts, 2)})
        log(f"[quality] q{q}: main book {len(trial_main):,} bytes ({len(trial_main)/1048576:.2f} MB) -> "
            f"{'ACCEPT' if ok else 'over limit'}")
        if ok or q == try_q[-1]:
            chosen_q, payload, main_pdf = q, cand, trial_main
            break
        del cand, trial_main
        log("[quality] retry with lower JPEG quality ...")
    if main_pdf is None or len(main_pdf) > max_bytes:
        raise BuildError([f"主书 PDF 在 q{chosen_q} 下仍 {len(main_pdf or b'')/1048576:.2f} MB > 目标 {max_main_mb} MB；"
                          "请压缩源图或调整规格"])
    quality = chosen_q
    page_payload = payload["pages"]
    covers = payload["covers"]

    # ----- items (from accepted payload) -----
    front_item = {"kind": "front", "key": "front_cover", "data": covers["front_bytes"]}
    back_item = {"kind": "back", "key": "back_cover", "data": covers["back_bytes"]}
    int_items = [{"kind": "interior", "key": p["id"], "n": p["n"], "data": p["trim_bytes"],
                  "bleed_bytes": p["bleed_bytes"]} for p in page_payload]
    main_items = [front_item] + int_items + [back_item]
    spread_items = [{"bleed_bytes": covers["spread_bleed_bytes"]}]
    outline_main = build_outline(main_items, type_map)
    outline_int = build_outline(int_items, type_map)
    outlines = {"main": outline_main, "interior": outline_int, "bleed": outline_int, "print": outline_int,
                "cover_bleed": outline_spread, "cover_print": outline_spread}

    emitter = BookEmitter(out_dir, mode="stdout" if emit_stdout else "direct")
    built = {}
    timings = {}

    def timed(key, fn):
        ts = time.time()
        data = fn()
        timings[key] = round(time.time() - ts, 2)
        built[key] = len(data)
        log(f"[pdf] {key}: {len(data):,} bytes in {timings[key]}s")
        return data

    # 1) main trim book: front_A -> P01..P60 -> back (already built during quality selection)
    built["main"] = len(main_pdf); timings["main"] = attempts[-1]["prepare_and_main_s"]
    log(f"[pdf] main: {len(main_pdf):,} bytes ({len(main_pdf)/1048576:.2f} MB) at q{chosen_q}")
    emitter.add(nm["main"], main_pdf); del main_pdf

    # 2) interior trim only
    pdf = timed("interior", lambda: build_trim_pdf(int_items, metas["interior"], outline_int))
    emitter.add(nm["interior"], pdf); del pdf

    # 3) interior 3 mm bleed, no marks: 134x188 mm, TrimBox inset 3 mm
    pdf = timed("bleed", lambda: build_bleed_pdf(int_items, TRIM_W, TRIM_H, metas["bleed"], outline_int))
    emitter.add(nm["bleed"], pdf); del pdf

    # 4) interior 3 mm bleed + crop marks: 146x200 mm
    pdf = timed("print", lambda: build_marks_pdf(int_items, TRIM_W, TRIM_H, metas["print"], outline_int,
                                                 slug_tag=nm["pdf_tag"]))
    emitter.add(nm["print"], pdf); del pdf

    # 5) cover spread bleed clean: 267x188 mm
    pdf = timed("cover_bleed", lambda: build_bleed_pdf(spread_items, TRIM_W * 2 + SPINE_MM, TRIM_H,
                                                       metas["cover_bleed"], outline_spread))
    emitter.add(nm["cover_bleed"], pdf); del pdf

    # 6) cover spread bleed + crop/fold marks: 279x200 mm
    pdf = timed("cover_print", lambda: build_marks_pdf(spread_items, TRIM_W * 2 + SPINE_MM, TRIM_H,
                                                       metas["cover_print"], outline_spread, slug_tag=nm["pdf_tag"], spread=True))
    emitter.add(nm["cover_print"], pdf); del pdf

    # 7) per-page thumbnails
    thumbs_dir = nm["thumbs_dir"]
    emitter.add(f"{thumbs_dir}/00_cover_front.jpg", covers["front_thumb_bytes"])
    for p in page_payload:
        emitter.add(f"{thumbs_dir}/{p['id']}.jpg", p["thumb_bytes"])
    emitter.add(f"{thumbs_dir}/99_back_cover.jpg", covers["back_thumb_bytes"])

    # 8) contact sheet
    cells = [(f"P{p['n']:02d}", p["thumb_img"]) for p in page_payload]
    cols = 8; cell_w = 260
    if mode == "selftest":
        title = "《变爻》内文 60 页 · 合成自测占位联系表（8×8）【合成自测·未含成稿】"
        subtitle = "SYNTHETIC PLACEHOLDER PAGES — NOT FINAL ART｜装配：front_A → P01…P60 → back｜B6 128×182 mm｜300 dpi｜内文 8-bit Gray｜mode selftest"
        footer = "合成自测占位页仅用于验证终装管线，未含成稿；正式构建须待 06_pages/lettered/ 齐备后以 full 模式输出 out_v1_0。"
    else:
        title = "《变爻》CHANGING LINES 内文 60 页 · 联系表（8×8）"
        subtitle = "装配顺序：前封 front_A → P01…P60 → 封底 back｜B6 128×182 mm｜300 dpi｜内文 8-bit Gray｜构建模式 full｜定稿 V1.0"
        footer = "TIMPICKLE 著 · AI ART WORKS 02｜build_book.py｜缩略图/联系表取自最终 PDF 同一灰度底图｜出自 06_pages/lettered/"
    sheet = build_contact_sheet(cells, cols, title, subtitle, footer, cell_w)
    rows = math.ceil(len(cells) / cols)
    sbuf = io.BytesIO(); sheet.save(sbuf, format="JPEG", quality=88, optimize=True)
    sheet_bytes = sbuf.getvalue()
    emitter.add(nm["contact"], sheet_bytes)
    if nm["contact_alias"]:
        emitter.add(nm["contact_alias"], sheet_bytes)
    contact_meta = {"name": nm["contact"], "cols": cols, "rows": rows, "width": sheet.width, "height": sheet.height,
                    "cell_w": cell_w, "cell_h": round(cell_w * TRIM_PX[1] / TRIM_PX[0]), "cells": len(cells)}

    # 9) manifest (last)
    built_at = _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")
    manifest = {
        "schema": "bianyao-final-build/1.0",
        "mode": mode,
        "synthetic": mode == "selftest",
        "official_final": mode == "full",
        "title": "变爻 CHANGING LINES",
        "author": "TIMPICKLE",
        "built_at_utc": built_at,
        "builder": "duel_manga/07_book/scripts/build_book.py",
        "jpeg_quality": quality,
        "jpeg_quality_requested": try_q[0],
        "quality_attempts": attempts,
        "max_main_mb": max_main_mb,
        "main_pdf_bytes": attempts[-1]["main_bytes"],
        "lossless": quality <= 0,
        "pages": [p["n"] for p in page_payload],
        "page_count_interior": len(page_payload),
        "page_count_book": len(page_payload) + 2,
        "spine_mm": SPINE_MM,
        "spine_assumption": SPINE_ASSUMPTION,
        "trim_mm": [TRIM_W, TRIM_H],
        "dpi": DPI,
        "inputs": {
            "source_kind": "synthetic_placeholder" if mode == "selftest" else "official_lettered",
            "lettered_dir": src["inventory"]["lettered_dir"],
            "pages": [{k: p[k] for k in ("n", "id", "path", "sha256", "bytes", "source_mode", "source_dpi",
                                          "chroma_mean_absdiff", "chroma_max_absdiff", "gray_stats") if k in p}
                      for p in src["pages"]],
            "covers": {k: {kk: v[kk] for kk in ("key", "path", "sha256", "bytes", "width", "height", "source_mode", "source_dpi", "chroma_mean") if kk in v}
                       for k, v in src["covers"].items()},
        },
        "pdf_settings": {
            "interior_color": "DeviceGray 8-bit (Pillow L / ITU-R 601 luma from RGB lettered sources)",
            "cover_color": "DeviceRGB 8-bit",
            "encoding": ("JPEG q" + str(quality) + " (subsampling 0)") if quality > 0 else "lossless PNG/Flate",
            "trim_px": list(TRIM_PX),
            "bleed_px": {"interior": payload["bleed_px"], "cover_spread": payload["spread_bleed_px"]},
            "boxes_mm": {
                "main_and_interior": {"media":[128,182], "bleed":[128,182], "trim":[128,182]},
                "interior_bleed": {"media":[134,188], "bleed":[134,188], "trim":[128,182], "trim_origin":[3,3]},
                "interior_print": {"media":[146,200], "bleed":[134,188], "trim":[128,182], "bleed_origin":[6,6], "trim_origin":[9,9]},
                "cover_bleed": {"media":[267,188], "bleed":[267,188], "trim":[261,182], "trim_origin":[3,3]},
                "cover_print": {"media":[279,200], "bleed":[267,188], "trim":[261,182], "bleed_origin":[6,6], "trim_origin":[9,9],
                                "folds_page_x_mm":[137.0, 142.0]},
            },
            "bleed_derivation": ("interior pages: edge-extend outer 3 mm of trim raster (border paper white; avoids mirroring running heads/folios); "
                                 "cover spread: reflect-pad outer 3 mm of trim raster; trim pixels are never scaled/cropped and stay 1:1"),
        },
        "files": {k: nm[k] for k in ("main", "interior", "bleed", "print", "cover_bleed", "cover_print", "contact", "contact_alias", "thumbs_dir", "manifest")},
        "thumbs": {"dir": thumbs_dir, "count": 2 + len(page_payload),
                   "pattern": {"front": f"{thumbs_dir}/00_cover_front.jpg", "interior": f"{thumbs_dir}/pNN.jpg", "back": f"{thumbs_dir}/99_back_cover.jpg"}},
        "contact_sheet": contact_meta,
        "metadata": metas,
        "outlines": outlines,
        "timings_s": timings,
        "outputs": emitter.entries,
    }
    manifest_bytes = (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    emitter.add(nm["manifest"], manifest_bytes)
    emitter.finish()
    log(f"[done] mode={mode} pages={len(page_payload)} outputs={len(emitter.entries)} total={time.time() - t0:.1f}s")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="《变爻》final book builder (60p B6)")
    ap.add_argument("--mode", choices=["check", "selftest", "full"], default="check")
    ap.add_argument("--jpeg-quality", type=int, default=92, help="JPEG quality for PDF rasters (0 = lossless PNG/Flate)")
    ap.add_argument("--max-main-mb", type=float, default=MAX_MAIN_MB, help="main book PDF size target in MB (default 100)")
    ap.add_argument("--no-auto-quality", action="store_true", help="disable automatic 92->88->85 fallback")
    ap.add_argument("--out-dir", default=str(FINAL_DIR))
    ap.add_argument("--emit-stdout", action="store_true", help="stream artifacts as base64 frames (use build_book.ps1)")
    ap.add_argument("--lettered-dir", default=None, help="selftest/check only: scratch synthetic page dir; official full ignores overrides and refuses it")
    args = ap.parse_args(argv)
    if args.mode == "check":
        return run_check(args.lettered_dir)
    if args.emit_stdout and args.out_dir == str(FINAL_DIR) and not FINAL_DIR.exists():
        pass  # PowerShell wrapper creates the directory
    try:
        return build(args.mode, args.jpeg_quality, Path(args.out_dir), args.emit_stdout, args.lettered_dir,
                     max_main_mb=args.max_main_mb, auto_quality=not args.no_auto_quality)
    except BuildError as exc:
        log("[build-error] " + str(exc))
        print(json.dumps({"ok": False, "mode": args.mode, "errors": exc.errors}, ensure_ascii=False, indent=2), file=sys.stderr)
        return 2
    except Exception as exc:  # noqa: BLE001
        import traceback
        traceback.print_exc()
        log(f"[fatal] {type(exc).__name__}: {exc}")
        return 3


if __name__ == "__main__":
    sys.exit(main())

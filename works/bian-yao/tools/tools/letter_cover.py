#!/usr/bin/env python3
"""《变爻》CHANGING LINES — 彩封字艺与装帧底稿（t8，纯 Pillow，无网络）.

在 1512x2150 (B6 128x182mm @300dpi RGB) 上制作:
  front_A : 前封 — 巨幅「变爻」行楷/新魏金箔渐变题字 + CHANGING LINES + 副题 + TIMPICKLE 著 + 朱印
  back    : 封底 — 象牙白/金色九行原文排版 + 六杠金线装饰 + 底部出版信息 + NO ISBN 条码占位
  spine   : 书脊 — 60 页估算 5.0mm = 59px；深紫底/金线/六杠徽记/竖排「变爻」/TIMPICKLE
  spread_A: 封底(1512) + 书脊(59) + 前封(1512) = 3083x2150
  preview.jpg (1024x1536 前封预览), contact_sheet_cover.jpg (前封+封底+书脊放大)

用法: pwsh -NoProfile -File tools/letter_cover.ps1   （安全落盘；python 直写可能被 EFS 加密）
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import io
import json
import math
import random
import sys
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent                                  # duel_manga/04_production
WORKSPACE = ROOT.parents[1]
ART = WORKSPACE / "duel_manga" / "03_art" / "cover"
BOOK = WORKSPACE / "duel_manga" / "07_book" / "cover"
DRAFT = WORKSPACE / "duel_manga" / "scratch" / "production" / "cover_draft"
W, H, DPI = 1512, 2150, 300
SPINE_PX = 59                                        # 5.0mm @300dpi = 59.06px (估算)
SPREAD_W = W + SPINE_PX + W                          # 3083

FONT_FILES = {
    "xinwei": "STXINWEI.TTF", "xingkai": "STXINGKA.TTF", "kai": "STKAITI.TTF",
    "serif_heavy": "SourceHanSerifSC-Heavy.otf", "serif_bold": "SourceHanSerifSC-Bold.otf",
    "serif_semibold": "SourceHanSerifSC-SemiBold.otf", "serif_medium": "SourceHanSerifSC-Medium.otf",
    "serif_regular": "SourceHanSerifSC-Regular.otf", "sans_bold": "SourceHanSansCN-Bold.otf",
    "sans_medium": "SourceHanSansCN-Medium.otf", "georgia": "georgiab.ttf", "georgia_i": "georgiai.ttf",
}
FONT_DIR = Path("C:/Windows/Fonts")

IVORY = (255, 244, 224, 255)
CREAM = (255, 246, 226, 255)
GOLD = (255, 213, 106, 255)
GOLD_DEEP = (232, 176, 70, 255)
GOLD_LIGHT = (246, 222, 150, 255)
LAVENDER = (241, 234, 255, 255)
INK = (18, 8, 46, 255)


@lru_cache(maxsize=None)
def F(alias: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONT_DIR / FONT_FILES[alias]), size)


def rgba(hexstr: str, a: int = 255):
    s = hexstr.lstrip("#")
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), a)


def new_rgba(size=(W, H)):
    return Image.new("RGBA", size, (0, 0, 0, 0))


def diamond(d: ImageDraw.ImageDraw, x, y, rx, ry, fill):
    d.polygon([(x, y - ry), (x + rx, y), (x, y + ry), (x - rx, y)], fill=fill)


def six_bars(d: ImageDraw.ImageDraw, cx, cy, w, h, fill, pattern=(1, 0, 1, 1, 0, 1)):
    """原创六杠（六爻）徽记：1=实杠，0=断杠。"""
    gap = h * 0.115
    bh = (h - 5 * gap) / 6.0
    x0, x1 = cx - w / 2, cx + w / 2
    for i in range(6):
        y0 = cy - h / 2 + i * (bh + gap)
        y1 = y0 + bh
        if pattern[i]:
            d.rounded_rectangle([x0, y0, x1, y1], radius=bh / 2, fill=fill)
        else:
            mid = (x1 - x0) * 0.085
            d.rounded_rectangle([x0, y0, cx - mid, y1], radius=bh / 2, fill=fill)
            d.rounded_rectangle([cx + mid, y0, x1, y1], radius=bh / 2, fill=fill)


def tracked_width(text, font, tracking):
    return sum(font.getlength(c) for c in text) + tracking * max(0, len(text) - 1)


def draw_tracked(d: ImageDraw.ImageDraw, text, font, tracking, x_center, y_center, fill):
    """逐字居中排布（宽字距拉丁/小字）。返回总宽。"""
    widths = [font.getlength(c) for c in text]
    total = sum(widths) + tracking * max(0, len(text) - 1)
    cx = x_center - total / 2
    for ch, w in zip(text, widths):
        if ch != " ":
            d.text((cx + w / 2, y_center), ch, font=font, fill=fill, anchor="mm")
        cx += w + tracking
    return total


def vgrad_rgb(w, h, stops):
    """竖向多段渐变；stops=[(t, (r,g,b)), ...] t∈[0,1]。"""
    img = Image.new("RGB", (w, h))
    px = img.load()
    for y in range(h):
        t = y / max(1, h - 1)
        for i in range(len(stops) - 1):
            t0, c0 = stops[i]; t1, c1 = stops[i + 1]
            if t0 <= t <= t1:
                k = (t - t0) / max(1e-9, t1 - t0)
                col = tuple(int(round(c0[j] + (c1[j] - c0[j]) * k)) for j in range(3))
                break
        else:
            col = stops[-1][1]
        for x in range(w):
            px[x, y] = col
    return img


def alpha_grad_overlay(size, stops, y0=0, height=None):
    """在透明图层上画从 y0 起、高 height 的竖向 alpha 渐变；stops=[(t,(r,g,b,a))...]."""
    w, hh = size
    height = hh - y0 if height is None else height
    out = Image.new("RGBA", (w, hh), (0, 0, 0, 0))
    strip = Image.new("RGBA", (w, height))
    d = ImageDraw.Draw(strip)
    for y in range(height):
        t = y / max(1, height - 1)
        for i in range(len(stops) - 1):
            t0, c0 = stops[i]; t1, c1 = stops[i + 1]
            if t0 <= t <= t1:
                k = (t - t0) / max(1e-9, t1 - t0)
                col = tuple(int(round(c0[j] + (c1[j] - c0[j]) * k)) for j in range(4))
                break
        else:
            col = stops[-1][1]
        d.line([(0, y), (w, y)], fill=col)
    out.paste(strip, (0, y0))
    return out


def load_cover_bg(path: Path) -> Image.Image:
    """1024x1536 raw -> 1512x2150 居中 cover（上下各裁约 59px），轻微锐化。"""
    im = Image.open(path).convert("RGB")
    if im.size != (1024, 1536):
        raise SystemExit(f"cover art must be 1024x1536: {path} -> {im.size}")
    fitted = ImageOps.fit(im, (W, H), method=Image.Resampling.LANCZOS, centering=(0.5, 0.5))
    return fitted.filter(ImageFilter.UnsharpMask(radius=1.1, percent=38, threshold=3))


# ===========================================================================
# 金箔标题（深靛粗描边 + 古铜内沿 + 象牙→琥珀多段渐变 + 斜向金粉高光 + 软阴影）
# ===========================================================================
GOLD_STOPS = [(0.0, (255, 251, 238)), (0.24, (255, 234, 156)), (0.50, (255, 206, 86)),
              (0.78, (246, 166, 36)), (1.0, (222, 128, 16))]


def render_gold_title(canvas: Image.Image, text="变爻", font_alias="xinwei", size=350, tracking=96,
                      cx=756.0, cy=190.0, outer_px=24, rim_px=10, shadow=True):
    """在 RGBA 画布上绘制金箔大字；返回墨迹范围 (x0,y0,x1,y1)。"""
    f = F(font_alias, size)
    adv = [f.getlength(ch) for ch in text]
    total = sum(adv) + tracking * (len(text) - 1)
    cur = cx - total / 2
    centers = []
    for w in adv:
        centers.append((cur + w / 2, cy)); cur += w + tracking
    ink = [1e9, 1e9, -1e9, -1e9]
    for ch, (px, py) in zip(text, centers):
        bb = f.getbbox(ch, anchor="mm")
        ink[0] = min(ink[0], px + bb[0]); ink[1] = min(ink[1], py + bb[1])
        ink[2] = max(ink[2], px + bb[2]); ink[3] = max(ink[3], py + bb[3])
    margin = int(outer_px + 14)
    rx0, ry0 = int(math.floor(ink[0] - margin)), int(math.floor(ink[1] - margin))
    rw, rh = int(math.ceil(ink[2] - ink[0] + 2 * margin)), int(math.ceil(ink[3] - ink[1] + 2 * margin))

    def local_mask(stroke):
        m = Image.new("L", (rw, rh), 0)
        md = ImageDraw.Draw(m)
        for ch, (px, py) in zip(text, centers):
            if stroke > 0:
                md.text((px - rx0, py - ry0), ch, font=f, anchor="mm", fill=255,
                        stroke_width=stroke, stroke_fill=255)
            else:
                md.text((px - rx0, py - ry0), ch, font=f, anchor="mm", fill=255)
        return m

    outer = local_mask(outer_px)
    rim = local_mask(rim_px)
    glyph = local_mask(0)
    if shadow:
        sh = Image.new("RGBA", (rw, rh), (7, 3, 19, 0))
        sh.putalpha(outer.filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * 0.80)))
        canvas.alpha_composite(sh, (rx0 + 7, ry0 + 12))
    ink_layer = Image.new("RGBA", (rw, rh), INK[:3] + (0,)); ink_layer.putalpha(outer)
    canvas.alpha_composite(ink_layer, (rx0, ry0))
    rim_layer = Image.new("RGBA", (rw, rh), (108, 52, 8, 0)); rim_layer.putalpha(rim)
    canvas.alpha_composite(rim_layer, (rx0, ry0))

    top, bot = ry0, ry0 + rh - 1
    grad = vgrad_rgb(rw, rh, GOLD_STOPS)
    grad = grad.convert("RGBA")
    sheen = Image.new("L", (rw, rh), 0)
    sd = ImageDraw.Draw(sheen)
    for c in (0.30 * rw, 0.62 * rw):
        bw = 26
        pts = [(c - bw - 0.42 * rh, 0), (c + bw - 0.42 * rh, 0), (c + bw + 0.42 * rh, rh), (c - bw + 0.42 * rh, rh)]
        sd.polygon(pts, fill=255)
    sheen = sheen.filter(ImageFilter.GaussianBlur(7)).point(lambda v: int(v * 0.34))
    sheen_rgba = Image.new("RGBA", (rw, rh), (255, 253, 235, 0)); sheen_rgba.putalpha(sheen)
    grad = Image.alpha_composite(grad, sheen_rgba)
    grad.putalpha(glyph)
    canvas.alpha_composite(grad, (rx0, ry0))
    return tuple(int(round(v)) for v in ink)


def star4(d: ImageDraw.ImageDraw, x, y, r, fill, ratio=0.30):
    pts = []
    for i in range(8):
        ang = math.pi / 2 * (i // 2) + (0 if i == 0 else 0)
        rad = r if i % 2 == 0 else r * ratio
        a = -math.pi / 2 + i * math.pi / 4
        pts.append((x + rad * math.cos(a), y + rad * math.sin(a)))
    d.polygon(pts, fill=fill)


def draw_front_sparkles(layer, seed=20261217):
    d = ImageDraw.Draw(layer)
    rng = random.Random(seed)
    n = 0
    while n < 42:
        x, y = rng.randint(112, 1400), rng.randint(26, 438)
        if 286 < x < 1226 and 20 < y < 375:
            continue
        if 392 < x < 1120 and 374 < y < 430:
            continue
        n += 1
        a = rng.randint(70, 205)
        col = (255, rng.randint(220, 244), rng.randint(140, 190), a)
        if n % 4 == 0:
            star4(d, x, y, rng.uniform(3.2, 7.0), col)
        elif n % 3 == 0:
            d.ellipse([x - 2.2, y - 2.2, x + 2.2, y + 2.2], fill=col)
        else:
            r = rng.uniform(1.2, 2.8)
            diamond(d, x, y, r * 0.62, r * 1.45, col)


def draw_seal(layer: Image.Image, cx, cy, size=34, ch="爻"):
    """朱文小印（原创印记，非任何既有出版社/商标）。"""
    k = 3
    s = size * k
    tmp = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    td = ImageDraw.Draw(tmp)
    td.rounded_rectangle([0, 0, s - 1, s - 1], radius=5 * k, fill=(178, 30, 46, 245))
    td.rounded_rectangle([3 * k, 3 * k, s - 3 * k - 1, s - 3 * k - 1], radius=3 * k,
                         outline=(255, 224, 196, 210), width=max(1, k))
    f = F("serif_heavy", size * 0.69 * k)
    td.text((s / 2, s / 2 - 1 * k), ch, font=f, fill=(255, 242, 222, 255), anchor="mm")
    tmp = tmp.rotate(4, resample=Image.Resampling.BICUBIC, expand=False).resize((size, size), Image.Resampling.LANCZOS)
    layer.alpha_composite(tmp, (int(round(cx - size / 2)), int(round(cy - size / 2))))


def draw_front_bottom(layer: Image.Image, cx=756):
    """底部暗带：副题（宋体宽字距）+ 金线菱饰 + 「TIMPICKLE 著」+ 朱印；全部落在 page y≈2050–2140。"""
    d = ImageDraw.Draw(layer)
    sub = "六十四种我，一个都不删"
    fs = F("serif_semibold", 34)
    draw_tracked(d, sub, fs, 3.4, cx, 2070, (8, 4, 22, 170))
    draw_tracked(d, sub, fs, 3.4, cx, 2068, (250, 228, 170, 255))
    # 细金线 + 中心菱形
    y = 2091
    for sgn in (-1, 1):
        d.line([(cx + sgn * 20, y), (cx + sgn * 132, y)], fill=(244, 200, 110, 200), width=2)
        diamond(d, cx + sgn * 137, y, 3.2, 4.2, (244, 200, 110, 220))
    diamond(d, cx, y, 7.5, 7.5, (255, 220, 128, 255))
    diamond(d, cx, y, 3.0, 3.0, (70, 32, 86, 255))
    # 作者行
    latin = "TIMPICKLE"
    fa, fz = F("georgia", 38), F("serif_bold", 32)
    tr = 3.2
    lw = tracked_width(latin, fa, tr)
    zw = fz.getlength("著")
    gap, sg, seal = 14, 18, 34
    total = lw + gap + zw + sg + seal
    sx = cx - total / 2
    draw_tracked(d, latin, fa, tr, sx + lw / 2, 2114, IVORY)
    d.text((sx + lw + gap + zw / 2, 2115), "著", font=fz, fill=GOLD_LIGHT, anchor="mm")
    draw_seal(layer, sx + lw + gap + zw + sg + seal / 2, 2115, size=seal, ch="爻")


def build_front():
    bg = load_cover_bg(ART / "cover_front_base_final.png").convert("RGBA")
    dark = alpha_grad_overlay((W, H), [(0.0, (9, 4, 24, 0)), (0.35, (9, 4, 24, 50)),
                                       (0.72, (9, 4, 24, 118)), (1.0, (9, 4, 24, 165))], y0=1930)
    bg = Image.alpha_composite(bg, dark)
    spark = new_rgba(); draw_front_sparkles(spark); bg = Image.alpha_composite(bg, spark)

    # 安全区：墨迹外沿+粗描边保持在 page y≥32px（约2.7mm），上方裁切容差内不丢笔画；下沿距拉丁 ≥15px
    ink = render_gold_title(bg, "变爻", "xinwei", size=332, tracking=108, cx=756, cy=208,
                            outer_px=24, rim_px=10)
    deco = new_rgba(); d = ImageDraw.Draw(deco)
    mid_y = round((ink[1] + ink[3]) / 2)
    for sgn, edge in ((-1, ink[0] - 26), (1, ink[2] + 26)):
        x_in = edge + sgn * 26
        x_out = max(128, x_in - 150) if sgn < 0 else min(W - 128, x_in + 150)
        d.line([(x_in, mid_y), (x_out, mid_y)], fill=(246, 210, 132, 190), width=2)
        diamond(d, x_in, mid_y, 6.5, 9.5, (255, 222, 138, 240))
        diamond(d, x_out, mid_y, 3.8, 5.2, (255, 222, 138, 210))
        if sgn < 0:
            d.line([(x_out - 34, mid_y - 11), (x_out - 34, mid_y + 11)], fill=(246, 210, 132, 170), width=2)
        else:
            d.line([(x_out + 34, mid_y - 11), (x_out + 34, mid_y + 11)], fill=(246, 210, 132, 170), width=2)

    # 拉丁题名：宽字距 + 两侧细金线菱形
    latin = "CHANGING LINES"
    fl = F("georgia", 43)
    tr = 12.0
    ly = 399
    lw = tracked_width(latin, fl, tr)
    draw_tracked(d, latin, fl, tr, 756, ly + 3, (8, 4, 24, 190))
    draw_tracked(d, latin, fl, tr, 756, ly, (255, 240, 204, 255))
    for sgn in (-1, 1):
        xa = 756 + sgn * (lw / 2 + 28)
        xb = xa + sgn * 104
        d.line([(xa, ly), (xb, ly)], fill=(246, 210, 132, 200), width=2)
        diamond(d, xa, ly, 5.0, 7.2, (255, 222, 138, 235))
        diamond(d, xb + sgn * 8, ly, 3.2, 4.6, (255, 222, 138, 210))
    bg = Image.alpha_composite(bg, deco)
    bottom = new_rgba(); draw_front_bottom(bottom); bg = Image.alpha_composite(bg, bottom)
    return bg.convert("RGB"), {"title_ink_bbox": ink, "latin_width": round(lw, 1)}


# ===========================================================================
# 封底：原文九行（不改字，仅按句读折行）+ 金色/象牙白层级 + 六杠金线 + NO ISBN 占位
# ===========================================================================
BACK_LINES = [
    ("quote", "「“没星的东西，留着干嘛？”"),
    ("quote", "“——留着。那是我写的。”"),
    ("body", "2021年情人节，我注册了这个账号。"),
    ("body", "五年，64个公开仓库：35个自己写的，29个fork来的。"),
    ("body", "bug没修完，build忘了多少次，0颗星的仓库一大把。"),
    ("body", "现在有个穿白衣服的神，要把它们统统删掉。"),
    ("lead", "行啊。那就按规矩来——"),
    ("punch", "你把牌亮出来。"),
    ("punch", "我把这五年，一张一张翻给你看。」"),
]
NO_START = set("，。、；：？！）】》」』”’…—")
NO_END = set("（【《「『“‘")
BREAK_AFTER = set("，。、；：？！—")
BACK_X, BACK_MAXW = 384, 774


def wrap_copy(text: str, font, maxw: float):
    """按宽度折行：不在行首落句读/闭引号，不拆 ASCII 单词，优先在句读后断行。"""
    lines, rem = [], text
    while rem:
        if font.getlength(rem) <= maxw:
            lines.append(rem); break
        k = len(rem)
        while k > 1 and font.getlength(rem[:k]) > maxw:
            k -= 1
        while 1 < k < len(rem) and rem[k - 1].isascii() and rem[k].isascii() \
                and rem[k - 1].isalnum() and rem[k].isalnum():
            k -= 1
        while k > 1 and rem[k - 1] in NO_END:
            k -= 1
        while k > 1 and k < len(rem) and rem[k] in NO_START:
            k -= 1
        for j in range(k, max(1, k - 9) - 1, -1):
            if rem[j - 1] in BREAK_AFTER:
                k = j; break
        lines.append(rem[:k]); rem = rem[k:]
    return lines


def layout_back(body_size=37):
    specs = {
        "quote": (F("serif_bold", 44), (247, 221, 156, 255), 70),
        "body": (F("serif_medium", body_size), (242, 235, 255, 255), round(body_size * 1.78)),
        "lead": (F("serif_semibold", 40), (255, 246, 228, 255), 70),
        "punch": (F("serif_bold", 46), (255, 246, 228, 255), 76),
    }
    gaps = {"quote": 0, "body": 26, "lead": 24, "punch": 8}
    rows, prev = [], None
    for kind, text in BACK_LINES:
        font, color, lh = specs[kind]
        if kind == "punch" and text.startswith("我把这五年"):
            color = (255, 224, 132, 255)
        for i, seg in enumerate(wrap_copy(text, font, BACK_MAXW)):
            rows.append({"text": seg, "font": font, "color": color, "lh": lh,
                         "gap": gaps[kind] if (prev != kind or kind == "punch") and i == 0 else 0,
                         "kind": kind, "para_start": i == 0})
        prev = kind
    return rows, specs


def draw_back_top_ornament(d: ImageDraw.ImageDraw, cx: int, y: int = 1044):
    for sgn in (-1, 1):
        d.line([(cx + sgn * 20, y), (cx + sgn * 186, y)], fill=(238, 202, 122, 175), width=2)
        diamond(d, cx + sgn * 194, y, 3.6, 4.8, (246, 214, 140, 220))
        d.line([(cx + sgn * 30, y - 6), (cx + sgn * 30, y + 6)], fill=(238, 202, 122, 150), width=2)
    six_bars(d, cx, y, 17, 23, (244, 210, 132, 245))


def draw_bottom_info(d: ImageDraw.ImageDraw, layer: Image.Image):
    # 细金线分隔底部暗带
    d.line([(122, 2052), (1390, 2052)], fill=(238, 202, 122, 150), width=1)
    diamond(d, 122, 2052, 3.0, 4.2, (246, 214, 140, 220))
    diamond(d, 1390, 2052, 3.0, 4.2, (246, 214, 140, 220))
    six_bars(d, 142, 2090, 18, 25, (244, 210, 132, 245))
    f1 = F("serif_semibold", 26)
    line1 = "变爻 CHANGING LINES｜TIMPICKLE 著｜AI ART WORKS · 02"
    d.text((170, 2089), line1, font=f1, fill=(245, 231, 199, 255), anchor="lm")
    f2 = F("serif_regular", 22)
    line2 = "虚构作品 · AI 协作原创漫画"
    d.text((170, 2125), line2, font=f2, fill=(203, 190, 236, 255), anchor="lm")
    # 条码占位（明确 NO ISBN，不画真实条码/价格/出版社）
    bx, by, bw, bh = 1108, 2064, 278, 74
    box = new_rgba((bw, bh))
    bd = ImageDraw.Draw(box)
    bd.rounded_rectangle([0, 0, bw - 1, bh - 1], radius=9, fill=(10, 6, 26, 185),
                         outline=(232, 196, 120, 190), width=2)
    layer.alpha_composite(box, (bx, by))
    draw_tracked(d, "NO ISBN", F("georgia", 24), 4.0, bx + bw / 2, by + 27, (250, 226, 168, 255))
    draw_tracked(d, "条码占位 · 不设 ISBN · 非卖品", F("sans_medium", 15), 1.2, bx + bw / 2, by + 54,
                 (214, 202, 240, 235))


def build_back():
    bg = load_cover_bg(ART / "back_cover_base.png").convert("RGBA")
    dark = alpha_grad_overlay((W, H), [(0.0, (8, 4, 22, 0)), (0.45, (8, 4, 22, 95)),
                                       (1.0, (8, 4, 22, 175))], y0=1980)
    bg = Image.alpha_composite(bg, dark)
    final_body = None
    for bs in range(37, 32, -1):
        rows, specs = layout_back(bs)
        y, placed = 1088, []
        for r in rows:
            y += r["gap"]
            placed.append((r, y))
            y += r["lh"]
        if y <= 1905:
            final_body, chosen = bs, placed
            break
    if final_body is None:
        raise RuntimeError("back cover copy does not fit safe area; reduce body font")
    layer = new_rgba(); d = ImageDraw.Draw(layer)
    cx = BACK_X + BACK_MAXW // 2
    draw_back_top_ornament(d, cx, 1044)
    # 引言左侧细金竖线（只覆盖前两行）
    q_top = placed[0][1] + 6
    q_bot = placed[1][1] + placed[1][0]["lh"] - 6
    d.line([(366, q_top), (366, q_bot)], fill=(238, 202, 122, 210), width=3)
    diamond(d, 366, q_top - 6, 4.0, 5.5, (246, 214, 140, 230))
    diamond(d, 366, q_bot + 6, 4.0, 5.5, (246, 214, 140, 230))
    for r, top in placed:
        yy = top + r["lh"] / 2
        d.text((BACK_X, yy + 2), r["text"], font=r["font"], fill=(8, 4, 22, 150), anchor="lm")
        d.text((BACK_X, yy), r["text"], font=r["font"], fill=r["color"], anchor="lm")
    draw_bottom_info(d, layer)
    bg = Image.alpha_composite(bg, layer)
    widths = [round(r["font"].getlength(r["text"]), 1) for r, _ in placed]
    info = {"body_size": final_body, "rows": len(placed), "text_top": placed[0][1],
            "text_bottom": placed[-1][1] + placed[-1][0]["lh"], "max_line_w": max(widths),
            "lines": [r["text"] for r, _ in placed]}
    return bg.convert("RGB"), info


# ===========================================================================
# 书脊（60 页估算 5.0mm = 59px）+ 拼版 spread + 预览 / 联系表 + 输出协议
# ===========================================================================
def build_spine():
    cx = SPINE_PX / 2
    sp = Image.new("RGB", (SPINE_PX, H))
    px = sp.load()
    top, bot = (36, 19, 80), (10, 5, 28)
    for y in range(H):
        t = y / (H - 1)
        base = [top[i] + (bot[i] - top[i]) * t for i in range(3)]
        for x in range(SPINE_PX):
            f = 0.82 + 0.30 * math.sin(math.pi * x / (SPINE_PX - 1))
            px[x, y] = tuple(max(0, min(255, int(base[i] * f))) for i in range(3))
    sp = sp.convert("RGBA")
    layer = new_rgba((SPINE_PX, H)); d = ImageDraw.Draw(layer)
    for x in (5, SPINE_PX - 6):
        d.line([(x, 34), (x, H - 34)], fill=(238, 202, 122, 175), width=1)
    for y in (62, H - 62):
        diamond(d, cx, y, 5.5, 7.0, (255, 222, 138, 235))
    six_bars(d, cx, 196, 21, 31, (255, 222, 138, 248))
    sp = Image.alpha_composite(sp, layer)
    # 竖排「变爻」：新魏金箔渐变（复用标题渲染），两字上下居中
    ink1 = render_gold_title(sp, "变", "xinwei", size=46, tracking=0, cx=cx, cy=300,
                             outer_px=3, rim_px=1, shadow=False)
    ink2 = render_gold_title(sp, "爻", "xinwei", size=46, tracking=0, cx=cx, cy=372,
                             outer_px=3, rim_px=1, shadow=False)
    layer = new_rgba((SPINE_PX, H)); d = ImageDraw.Draw(layer)
    d.line([(cx, 432), (cx, 466)], fill=(238, 202, 122, 190), width=2)
    diamond(d, cx, 476, 5.0, 6.5, (255, 222, 138, 235))
    # 顺时针旋转 90° 的 TIMPICKLE
    f = F("georgia", 19)
    tr = 3.2
    tw = tracked_width("TIMPICKLE", f, tr)
    tmp = Image.new("RGBA", (int(tw + 20), 34), (0, 0, 0, 0))
    td = ImageDraw.Draw(tmp)
    draw_tracked(td, "TIMPICKLE", f, tr, tmp.width / 2, tmp.height / 2, (255, 234, 190, 255))
    rot = tmp.rotate(-90, resample=Image.Resampling.BICUBIC, expand=True)
    layer.alpha_composite(rot, (int(round(cx - rot.width / 2)), 560 - rot.height // 2))
    # 下端小卷号 02 与收尾菱形
    d.line([(cx, H - 190), (cx, H - 138)], fill=(238, 202, 122, 175), width=2)
    diamond(d, cx, H - 128, 4.0, 5.2, (238, 202, 122, 220))
    draw_tracked(d, "02", F("georgia", 17), 2.0, cx, H - 100, (255, 232, 188, 235))
    sp = Image.alpha_composite(sp, layer).convert("RGB")
    return sp, {"width_px": SPINE_PX, "mm": round(SPINE_PX / DPI * 25.4, 2),
                "estimate": "60页×80g胶版纸估算约5.0mm；打样前按实际纸厚/印厂公式复核"}


def build_contact_sheet(front, back, spine):
    CW, CH = 1500, 1040
    sheet = Image.new("RGB", (CW, CH), (12, 8, 24))
    d = ImageDraw.Draw(sheet)
    d.text((70, 52), "《变爻》CHANGING LINES — 彩封字艺与装帧小样", font=F("serif_bold", 34), fill=IVORY, anchor="lm")
    d.text((70, 102), "B6 128×182mm @300dpi · 前封 / 封底 1512×2150 · 书脊估算 5.0mm=59px（60页，打样前按纸厚复核）· spread 3083×2150",
           font=F("sans_medium", 20), fill=(208, 196, 238, 255), anchor="lm")
    d.line([(70, 132), (CW - 70, 132)], fill=(236, 199, 118, 150), width=1)
    th = 740
    fw = round(th * W / H)
    y = 164
    xf = 70
    xb = xf + fw + 46
    xsp = xb + fw + 56
    for im, x in ((front, xf), (back, xb)):
        th_im = im.resize((fw, th), Image.Resampling.LANCZOS)
        sheet.paste(th_im, (x, y))
        d.rectangle([x - 2, y - 2, x + fw + 1, y + th + 1], outline=(214, 178, 104, 220), width=2)
    # 书脊：上段（含六杠徽记、竖排「变爻」、TIMPICKLE）放大 1.32×
    crop = spine.crop((0, 110, SPINE_PX, 670))
    zh = th
    zw = round(crop.width * zh / crop.height)
    zoom = crop.resize((zw, zh), Image.Resampling.LANCZOS)
    sheet.paste(zoom, (xsp, y))
    d.rectangle([xsp - 2, y - 2, xsp + zw + 1, y + zh + 1], outline=(214, 178, 104, 220), width=2)
    f_lab = F("sans_bold", 22)
    for x, w, txt in ((xf, fw, "FRONT 前封 · front_A"), (xb, fw, "BACK 封底 · back"), (xsp, zw, "SPINE 书脊放大")):
        d.text((x + w / 2, 936), txt, font=f_lab, fill=IVORY, anchor="mm")
    d.text((xsp + zw / 2, 966), "估算 5.0mm / 59px", font=F("sans_medium", 17), fill=(218, 200, 160, 255), anchor="mm")
    d.line([(70, 990), (CW - 70, 990)], fill=(90, 74, 130, 200), width=1)
    d.text((70, 1012), "TIMPICKLE 著 · AI ART WORKS 02 ｜ 题字 STXINWEI 金箔渐变 · 拉丁 Georgia · 正文思源宋体 ｜ 原创六杠徽记/朱印 · NO ISBN · 无真实条码",
           font=F("sans_medium", 18), fill=(196, 184, 224, 255), anchor="lm")
    return sheet


def encode_png(img):
    buf = io.BytesIO(); img.save(buf, "PNG", dpi=(DPI, DPI), compress_level=6); return buf.getvalue()


def encode_jpg(img, quality=94):
    buf = io.BytesIO(); img.save(buf, "JPEG", quality=quality, subsampling=0, dpi=(DPI, DPI), optimize=True); return buf.getvalue()


def build_all(out_dir: Path, preview_only=False):
    out_dir.mkdir(parents=True, exist_ok=True)
    if preview_only:
        front, _ = build_front()
        prev = ImageOps.fit(front, (1024, 1536), method=Image.Resampling.LANCZOS, centering=(0.5, 0.5))
        return {"preview.jpg": encode_jpg(prev, 91)}
    front, fi = build_front()
    back, bi = build_back()
    spine, si = build_spine()
    spread = Image.new("RGB", (SPREAD_W, H))
    spread.paste(back, (0, 0)); spread.paste(spine, (W, 0)); spread.paste(front, (W + SPINE_PX, 0))
    contact = build_contact_sheet(front, back, spine)
    prev = ImageOps.fit(front, (1024, 1536), method=Image.Resampling.LANCZOS, centering=(0.5, 0.5))
    files = {
        "front_A.png": encode_png(front), "front_A.jpg": encode_jpg(front),
        "back.png": encode_png(back), "back.jpg": encode_jpg(back),
        "spread_A.png": encode_png(spread), "spread_A.jpg": encode_jpg(spread),
        "preview.jpg": encode_jpg(prev, 91), "contact_sheet_cover.jpg": encode_jpg(contact, 92),
    }
    report = {
        "title": "变爻 CHANGING LINES", "volume": "02 / AI ART WORKS", "author": "TIMPICKLE 著",
        "trim_mm": [128, 182], "dpi": DPI, "colour": "RGB",
        "front": {"size": [W, H], "title_ink_bbox": fi["title_ink_bbox"], "latin_width": fi["latin_width"],
                  "fonts": {"title": "STXINWEI.TTF", "latin": "georgiab.ttf", "subtitle_author": "SourceHanSerifSC-SemiBold/Bold + georgia"}},
        "back": {"size": [W, H], "body_size_px": bi["body_size"], "rows": bi["rows"], "text_top": bi["text_top"],
                 "text_bottom": bi["text_bottom"], "max_line_w": bi["max_line_w"], "copy_lines": bi["lines"],
                 "fonts": "SourceHanSerifSC-Bold/Medium/SemiBold/Regular", "barcode_placeholder": "NO ISBN (no real barcode/price/publisher)"},
        "spine": {"size": [SPINE_PX, H], "estimate": si},
        "spread": {"size": [SPREAD_W, H], "order_left_to_right": ["back", "spine(59px)", "front"]},
        "outputs": {k: {"bytes": len(v), "sha256": hashlib.sha256(v).hexdigest()} for k, v in files.items()},
    }
    files["cover_report.json"] = (json.dumps(report, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    return files


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="《变爻》彩封字艺与装帧（Pillow）")
    ap.add_argument("--out-dir", type=Path, default=None)
    ap.add_argument("--preview-only", action="store_true")
    ap.add_argument("--emit-stdout", action="store_true", help="协议模式：COVERFILE 帧交 letter_cover.ps1 安全写盘")
    a = ap.parse_args(argv)
    out_dir = a.out_dir.resolve() if a.out_dir else (DRAFT if a.preview_only else BOOK / "out")
    files = build_all(out_dir, a.preview_only)
    if a.emit_stdout:
        out = sys.stdout
        for name, data in files.items():
            dest = str((out_dir / name).resolve())
            sha = hashlib.sha256(data).hexdigest()
            nb = base64.b64encode(dest.encode("utf-8")).decode("ascii")
            out.write(f"@@COVERFILE@@ {nb} {len(data)} {sha}\n")
            b64 = base64.b64encode(data).decode("ascii")
            for i in range(0, len(b64), 4096):
                out.write(b64[i:i + 4096] + "\n")
            out.write("@@COVEREND@@\n")
        out.write(f"@@COVERDONE@@ {len(files)}\n")
        out.flush()
        print(json.dumps({"out_dir": str(out_dir), "files": [{ "name": k, "bytes": len(v) } for k, v in files.items()]}, ensure_ascii=False), file=sys.stderr)
    else:
        out_dir.mkdir(parents=True, exist_ok=True)
        for name, data in files.items():
            (out_dir / name).write_bytes(data)
            print(f"[cover] {name}: {len(data)} bytes (direct Python write; prefer letter_cover.ps1)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

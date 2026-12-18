#!/usr/bin/env python3
"""《变爻》CHANGING LINES — B6 决斗漫画「可配置整页字艺 + 决斗 UI」渲染器（二期）.

输入: 一个页面 JSON + 一张 1024x1536 空白气泡原画（raw）
输出: 1512x2150 RGB 300dpi 普通 PNG 或 JPG（经 render_page.ps1 安全落盘）

用法:
    pwsh -NoProfile -File tools/render_page.ps1 -Spec samples/selftest_duel/page.json
    pwsh -NoProfile -File tools/render_page.ps1 -Spec samples/selftest_duel/page.json -Out out/x.png
    python tools/render_page.py --spec ... --emit-stdout   (由包装器写字节)

纯 Pillow、无网络、无第三方服务。字段与坐标约定见 docs/PAGE_SPEC.md。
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

ROOT = Path(__file__).resolve().parents[1]          # duel_manga/04_production
PAGE_W, PAGE_H, DPI, S = 1512, 2150, 300, 3          # B6 128x182mm @300dpi, 3x supersample
RAW_W, RAW_H = 1024, 1536


def mm_px(v: float) -> float:
    return v * DPI / 25.4


ART_BOX = tuple(mm_px(v) for v in (8.0, 5.4, 112.0, 168.0))   # x,y,w,h in page px (2:3)
INK = (18, 16, 24, 255)
GOLD = (244, 196, 84, 255)
CYAN = (112, 216, 255, 255)
HOT = (255, 77, 109, 255)

FONT_FILES = {
    "dialogue": "msyhbd.ttc", "body": "msyhbd.ttc", "number": "impact.ttf",
    "latin": "georgiab.ttf", "xingkai": "STXINGKA.TTF", "kai": "STKAITI.TTF",
    "song": "simsun.ttc", "hei": "simhei.ttf",
}
FONT_DIR = Path("C:/Windows/Fonts")


class PageSpecError(ValueError):
    """页面 JSON 字段缺失/非法时抛出，消息带字段路径。"""


@lru_cache(maxsize=None)
def F(alias: str, size: float) -> ImageFont.FreeTypeFont:
    if alias not in FONT_FILES:
        raise PageSpecError(f"unknown font alias {alias!r}; allowed: {', '.join(FONT_FILES)}")
    path = FONT_DIR / FONT_FILES[alias]
    if not path.exists():
        raise PageSpecError(f"font file missing for alias {alias!r}: {path}")
    return ImageFont.truetype(str(path), max(1, int(round(size * S))))


def rgba(color, default=(0, 0, 0, 255)):
    """'#RRGGBB' / '#RRGGBBAA' / [r,g,b(,a)] -> RGBA tuple."""
    if color is None:
        return default
    if isinstance(color, (list, tuple)):
        vals = list(color) + [255] * (4 - len(color))
        return tuple(int(v) for v in vals[:4])
    if isinstance(color, str):
        s = color.strip().lstrip("#")
        if len(s) == 6:
            s += "FF"
        if len(s) == 8:
            try:
                return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4, 6))
            except ValueError:
                pass
    raise PageSpecError(f"bad colour {color!r}; use '#RRGGBB' or '#RRGGBBAA'")


class Overlay:
    """3x 超采样 RGBA 叠加层；方法接收 1512x2150 页面像素坐标。"""

    def __init__(self) -> None:
        self.size = (PAGE_W * S, PAGE_H * S)
        self.layer = Image.new("RGBA", self.size, (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.layer)

    def hexagon(self, cx, cy, r, fill=None, outline=None, width=1.0, rot=30.0):
        pts = [((cx + r * math.cos(math.radians(60 * i + rot))) * S,
                (cy + r * math.sin(math.radians(60 * i + rot))) * S) for i in range(6)]
        if fill:
            self.d.polygon(pts, fill=fill)
        if outline:
            self.d.line(pts + [pts[0]], fill=outline, width=max(1, round(width * S)), joint="curve")

    def polygon(self, pts, fill=None, outline=None, width=1.0):
        sp = [(x * S, y * S) for x, y in pts]
        if fill:
            self.d.polygon(sp, fill=fill)
        if outline:
            self.d.line(sp + [sp[0]], fill=outline, width=max(1, round(width * S)), joint="curve")

    def circle(self, cx, cy, r, fill=None, outline=None, width=1.0):
        self.d.ellipse([(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S],
                       fill=fill, outline=outline, width=max(1, round(width * S)))

    def line(self, pts, fill, width=1.0):
        self.d.line([(x * S, y * S) for x, y in pts], fill=fill,
                    width=max(1, round(width * S)), joint="curve")

    def rrect(self, box, radius, fill=None, outline=None, width=1.0):
        x, y, w, h = box
        self.d.rounded_rectangle([x * S, y * S, (x + w) * S - 1, (y + h) * S - 1],
                                 radius=radius * S, fill=fill, outline=outline,
                                 width=max(1, round(width * S)))

    def grad_rrect(self, box, radius, top, bottom, outline=None, width=1.0):
        """竖向渐变圆角面板（LP 牌 / 卡牌名牌 / 徽章共用）。"""
        x, y, w, h = [int(round(v * S)) for v in box]
        grad = Image.new("RGBA", (w, h))
        gd = ImageDraw.Draw(grad)
        for i in range(h):
            t = i / max(1, h - 1)
            gd.line([(0, i), (w, i)], fill=tuple(int(top[k] + (bottom[k] - top[k]) * t) for k in range(3)) + (255,))
        mask = Image.new("L", (w, h), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], radius=round(radius * S), fill=255)
        self.layer.paste(grad, (x, y), mask)
        if outline:
            self.rrect(box, radius, outline=outline, width=width)

    def stamp_mask(self, mask: Image.Image, fill) -> None:
        """用超采样 L 蒙版把纯色合成到 RGBA 叠加层。"""
        color = Image.new("RGBA", self.size, fill if len(fill) == 4 else tuple(fill) + (255,))
        self.layer.paste(color, (0, 0), mask)

    # ---- text -------------------------------------------------------------
    def text_w(self, s, alias, size):
        return self.d.textlength(s, font=F(alias, size)) / S

    def text(self, xy, s, alias, size, fill, anchor="la", stroke=0.0, stroke_fill=None):
        self.d.text((xy[0] * S, xy[1] * S), s, font=F(alias, size), fill=fill, anchor=anchor,
                    stroke_width=round(stroke * S), stroke_fill=stroke_fill)

    def rotated_glyph(self, ch, xy, alias, size, fill):
        f = F(alias, size)
        box = int(size * S * 1.8)
        tmp = Image.new("RGBA", (box, box), (0, 0, 0, 0))
        ImageDraw.Draw(tmp).text((box / 2, box / 2), ch, font=f, fill=fill, anchor="mm")
        tmp = tmp.rotate(-90, resample=Image.BICUBIC)
        self.layer.alpha_composite(tmp, (int(xy[0] * S - box / 2), int(xy[1] * S - box / 2)))

    def composite_onto(self, base: Image.Image) -> Image.Image:
        small = self.layer.resize(base.size, Image.LANCZOS)
        base.paste(small, (0, 0), small)
        return base


# ===========================================================================
# 坐标系统 / 通用校验
# ===========================================================================
def _art_map():
    """raw 1024x1536 以居中 cover 入 ART_BOX；返回 (kx, ky, off_x, off_y)。"""
    k = max(ART_BOX[2] / RAW_W, ART_BOX[3] / RAW_H)
    dw, dh = RAW_W * k, RAW_H * k
    return k, k, ART_BOX[0] + (ART_BOX[2] - dw) / 2, ART_BOX[1] + (ART_BOX[3] - dh) / 2


KX, KY, OFF_X, OFF_Y = _art_map()


def check_unit(unit, where):
    if unit not in ("raw", "page"):
        raise PageSpecError(f"{where}.unit must be 'raw' or 'page', got {unit!r}")
    return unit


def to_xy(unit, x, y):
    """页面像素坐标（raw 单位时映射自 1024x1536 原画）。"""
    if unit == "raw":
        return OFF_X + float(x) * KX, OFF_Y + float(y) * KY
    return float(x), float(y)


def to_len(unit, v):
    return float(v) * (KX if unit == "raw" else 1.0)


def need(d, key, where):
    if not isinstance(d, dict):
        raise PageSpecError(f"{where} must be an object")
    if key not in d or d[key] is None or d[key] == "":
        raise PageSpecError(f"{where}: missing required field '{key}'")
    return d[key]


def fnum(v, where, key="value"):
    try:
        return float(v)
    except (TypeError, ValueError):
        raise PageSpecError(f"{where}.{key} must be a number, got {v!r}") from None


def get_font(alias, where):
    if alias not in FONT_FILES:
        raise PageSpecError(f"{where}.font: unknown alias {alias!r}; allowed: {', '.join(FONT_FILES)}")
    return alias


# ===========================================================================
# 中文竖排：禁则 + 自动分列 + 椭圆/矩形内自动缩小适配
# ===========================================================================
ROTATE_GLYPHS = set("…—―─～")
SHIFT_PUNCT = {"，": (0.30, -0.28), "、": (0.30, -0.28), "。": (0.30, -0.28),
               "：": (0.30, -0.20), "；": (0.30, -0.20)}
CLOSING = set("、。，．！？：；」』）】》〉”’")
OPENING = set("「『（【《〈“‘")


def wrap_vertical(text: str, rows: int):
    """横排文本 → 自右向左竖列；行首禁则(。、！？等)与行尾禁则(「『（等)按中文习惯处理。"""
    rows = max(1, int(rows))
    cols, cur = [], []
    for ch in text:
        if ch == "\n":
            if cur:
                cols.append("".join(cur)); cur = []
            continue
        if len(cur) < rows:
            cur.append(ch)
            continue
        if ch in CLOSING and cur and cur[-1] not in OPENING:
            if len(cur) > 1:
                carry = cur.pop(); cols.append("".join(cur)); cur = [carry, ch]
            else:
                cur.append(ch)                       # 单字列允许标点悬挂
        elif cur and cur[-1] in OPENING:
            carry = cur.pop(); cols.append("".join(cur)); cur = [carry, ch]
        else:
            cols.append("".join(cur)); cur = [ch]
    while len(cur) > 1 and cur[-1] in OPENING:      # 开引号/括号不留在列尾
        op = cur.pop(); cols.append("".join(cur)); cur = [op]
    if cur:
        cols.append("".join(cur))
    return [c for c in cols if c.strip() != ""]


def normalize_text(text: str) -> str:
    return str(text).replace("\r\n", "\n").replace("\r", "\n").replace("\t", "　")


def _fits(cols, size, pitch_em, gap_em, cx, cy, rx, ry, shape, inset):
    n = len(cols)
    pitch, gap, half = size * pitch_em, size * gap_em, size * 0.48
    ex, ey = rx * inset, ry * inset
    if ex <= 0 or ey <= 0:
        return False
    for ci, col in enumerate(cols):
        gx = cx + (n - 1) * gap / 2 - ci * gap
        for j, ch in enumerate(col):
            if ch in " 　":
                continue
            gy = cy - (len(col) - 1) * pitch / 2 + j * pitch
            for sx in (-half, half):
                for sy in (-half, half):
                    dx, dy = gx + sx - cx, gy + sy - cy
                    if shape in ("ellipse", "cloud", "torn"):
                        if (dx / ex) ** 2 + (dy / ey) ** 2 > 1.0:
                            return False
                    elif abs(dx) > ex or abs(dy) > ey:
                        return False
    return True


def draw_columns(o: Overlay, cols, center, size, fill, font="dialogue", pitch_em=1.06, gap_em=1.10):
    """把已分好的竖列自右向左画到 center；……—～ 自动旋转，句读移位，空格留格不画。"""
    cx, cy = center
    pitch, gap = size * pitch_em, size * gap_em
    n = len(cols)
    for ci, col in enumerate(cols):
        x = cx + (n - 1) * gap / 2 - ci * gap
        for j, ch in enumerate(col):
            if ch in " 　":
                continue
            y = cy - (len(col) - 1) * pitch / 2 + j * pitch
            if ch in ROTATE_GLYPHS:
                o.rotated_glyph(ch, (x, y), font, size, fill)
            else:
                dx, dy = SHIFT_PUNCT.get(ch, (0.0, 0.0))
                o.text((x + dx * size, y + dy * size), ch, font, size, fill, anchor="mm")


def fit_and_draw_vertical(o: Overlay, text, columns, center, rx, ry, *, shape="ellipse", inset=0.90,
                          size=44.0, min_size=20.0, font="dialogue", fill=INK, pitch_em=1.06, gap_em=1.10,
                          rows_hint=None, where="text"):
    """从 size 递减尝试，自动选列数/缩小字号直到整块文字的四角都在适配区域内。返回实际字号。"""
    if font not in FONT_FILES:
        raise PageSpecError(f"{where}.font: unknown alias {font!r}")
    size0, sz_min = float(size), float(min_size)
    if size0 <= 0 or sz_min <= 0 or sz_min > size0:
        raise PageSpecError(f"{where}: require 0 < min_size <= size, got size={size}, min_size={min_size}")
    text = normalize_text(text) if text is not None else ""
    if columns is not None:
        if not isinstance(columns, list) or not columns or not all(isinstance(c, str) for c in columns):
            raise PageSpecError(f"{where}.columns must be a non-empty array of strings")
        cols_opts = [columns]
    elif rows_hint is not None:
        if int(rows_hint) < 1:
            raise PageSpecError(f"{where}.rows must be >= 1")
        cols_opts = [wrap_vertical(text, int(rows_hint))]
    else:
        if not text.strip():
            raise PageSpecError(f"{where}: empty text and no columns")
        cols_opts = [wrap_vertical(text, r) for r in range(1, len(text.replace("\n", "")) + 1)]
    eff = min(inset, 0.70) if shape in ("cloud", "torn") else inset
    sz = size0
    while sz >= sz_min - 1e-6:
        if columns is None and rows_hint is None:
            chosen = None
            for r in range(len(cols_opts), 0, -1):          # 先试更少列/更满的行数
                cand = cols_opts[r - 1]
                if cand and _fits(cand, sz, pitch_em, gap_em, center[0], center[1], rx, ry, shape, eff):
                    chosen = cand
                    break
            if chosen is not None:
                draw_columns(o, chosen, center, sz, fill, font, pitch_em, gap_em)
                return sz
        else:
            cand = cols_opts[0]
            if cand and _fits(cand, sz, pitch_em, gap_em, center[0], center[1], rx, ry, shape, eff):
                draw_columns(o, cand, center, sz, fill, font, pitch_em, gap_em)
                return sz
        sz -= 1.5
    raise PageSpecError(f"{where}: text cannot fit (rx={rx:.1f}, ry={ry:.1f}, font={font}, min_size={min_size}); "
                        f"shorten text, enlarge bubble, lower min_size or fit")


# ===========================================================================
# 气泡（默认不画轮廓，只往 raw 已画好的空白泡里填字；draw_bubble:true 才手绘）
# ===========================================================================
SHAPES = ("ellipse", "rect", "cloud", "torn")


def bubble_geometry(spec, unit, where):
    if spec.get("bbox") is not None:
        bb = spec["bbox"]
        if not isinstance(bb, (list, tuple)) or len(bb) != 4:
            raise PageSpecError(f"{where}.bbox must be [x0,y0,x1,y1]")
        x0, y0 = to_xy(unit, bb[0], bb[1]); x1, y1 = to_xy(unit, bb[2], bb[3])
        rx, ry, cx, cy = (x1 - x0) / 2, (y1 - y0) / 2, (x0 + x1) / 2, (y0 + y1) / 2
    else:
        cx, cy = to_xy(unit, fnum(need(spec, "cx", where), where, "cx"), fnum(need(spec, "cy", where), where, "cy"))
        rx, ry = to_len(unit, fnum(need(spec, "rx", where), where, "rx")), to_len(unit, fnum(need(spec, "ry", where), where, "ry"))
    if rx <= 2 or ry <= 2:
        raise PageSpecError(f"{where}: bubble radii too small (rx={rx:.1f}, ry={ry:.1f})")
    return cx, cy, rx, ry


def _tail_tip(spec, unit, where, cx, cy, rx, ry, shape, fill, outline, stroke, bump):
    tail = spec.get("tail")
    if not tail:
        return
    if not isinstance(tail, dict) or not isinstance(tail.get("to"), (list, tuple)) or len(tail["to"]) != 2:
        raise PageSpecError(f"{where}.tail must be an object like {{'to':[x,y],'spread':0.2}}")
    tx, ty = to_xy(unit, tail["to"][0], tail["to"][1])
    ang = math.atan2(ty - cy, tx - cx)
    if shape == "cloud":
        edge_rx, edge_ry = rx * 0.96, ry * 0.96
        for i, f in enumerate((1.0, 0.62, 0.36, 0.18)):
            ex = cx + (tx - cx) * (0.55 + 0.15 * i)
            ey = cy + (ty - cy) * (0.55 + 0.15 * i)
            r = bump * f
            o = spec["_o"]
            o.circle(ex, ey, r + stroke, fill=outline)
            o.circle(ex, ey, r, fill=fill)
        return
    spread = fnum(tail.get("spread", 0.22), where, "tail.spread")
    if not (0.01 <= spread <= 1.3):
        raise PageSpecError(f"{where}.tail.spread must be within 0.01..1.3")
    a1, a2 = ang - spread, ang + spread
    p1 = (cx + rx * math.cos(a1), cy + ry * math.sin(a1))
    p2 = (cx + rx * math.cos(a2), cy + ry * math.sin(a2))
    o = spec["_o"]
    o.polygon([p1, (tx, ty), p2], fill=fill)
    o.line([p1, (tx, ty), p2], outline, stroke)


def draw_bubble_shape(o: Overlay, spec, unit, cx, cy, rx, ry, where):
    shape = spec.get("shape", "ellipse")
    if shape not in SHAPES:
        raise PageSpecError(f"{where}.shape must be one of {SHAPES}, got {shape!r}")
    fill = rgba(spec.get("bubble_fill"), (255, 255, 255, 255))
    outline = rgba(spec.get("bubble_outline"), INK)
    stroke = float(spec.get("stroke", 4.6))
    bump = min(rx, ry) * 0.24
    spec["_o"] = o
    _tail_tip(spec, unit, where, cx, cy, rx, ry, shape, fill, outline, stroke, bump)
    if shape == "ellipse":
        o.d.ellipse([(cx - rx) * S, (cy - ry) * S, (cx + rx) * S, (cy + ry) * S],
                    fill=fill, outline=outline, width=max(1, round(stroke * S)))
    elif shape == "rect":
        o.rrect((cx - rx, cy - ry, 2 * rx, 2 * ry), float(spec.get("radius", 14)),
                fill=fill, outline=outline, width=stroke)
    elif shape == "cloud":
        bumps = []
        n = max(12, int(round((rx + ry) * math.pi / (bump * 2.05))))
        for i in range(n):
            a = 2 * math.pi * i / n + 0.13
            r = bump * (0.82 + 0.34 * (((i * 37) % 11) / 10.0))
            bumps.append((cx + math.cos(a) * rx * 0.80, cy + math.sin(a) * ry * 0.80, r))
        for ex, ey, r in bumps:
            o.circle(ex, ey, r + stroke, fill=outline)
        o.d.ellipse([(cx - rx * 0.86 - stroke) * S, (cy - ry * 0.86 - stroke) * S,
                     (cx + rx * 0.86 + stroke) * S, (cy + ry * 0.86 + stroke) * S], fill=outline)
        for ex, ey, r in bumps:
            o.circle(ex, ey, r, fill=fill)
        o.d.ellipse([(cx - rx * 0.86) * S, (cy - ry * 0.86) * S, (cx + rx * 0.86) * S, (cy + ry * 0.86) * S], fill=fill)
    else:  # torn / shout bubble
        rng = random.Random(int(spec.get("seed", 7)))
        n = max(8, int(spec.get("spikes", 15)))
        pts = []
        for i in range(n * 2):
            a = 2 * math.pi * i / (n * 2) + 0.11
            outer = (i % 2 == 0)
            f = (1.10 if outer else 0.84) * (1 + (rng.random() - 0.5) * (0.16 if outer else 0.05))
            pts.append((cx + rx * f * math.cos(a), cy + ry * f * math.sin(a)))
        o.polygon(pts, fill=fill, outline=outline, width=stroke)


def render_bubble(o: Overlay, spec: dict, default_unit: str, idx: int):
    where = f"bubbles[{idx}]" + (f"({spec.get('id')})" if isinstance(spec, dict) and spec.get("id") else "")
    if not isinstance(spec, dict):
        raise PageSpecError(f"{where} must be an object")
    unit = check_unit(spec.get("unit", default_unit), where)
    cx, cy, rx, ry = bubble_geometry(spec, unit, where)
    shape = spec.get("shape", "ellipse")
    if shape not in SHAPES:
        raise PageSpecError(f"{where}.shape must be one of {SHAPES}, got {shape!r}")
    if spec.get("draw_bubble", False):
        draw_bubble_shape(o, spec, unit, cx, cy, rx, ry, where)
    text, columns = spec.get("text"), spec.get("columns")
    if text is None and columns is None:
        raise PageSpecError(f"{where}: needs 'text' or 'columns'")
    return fit_and_draw_vertical(
        o, text, columns, (cx, cy), rx, ry, shape=shape,
        inset=float(spec.get("fit", 0.90)), size=float(spec.get("size", 44)),
        min_size=float(spec.get("min_size", 20)), font=get_font(spec.get("font", "dialogue"), where),
        fill=rgba(spec.get("color"), (18, 18, 24, 255)), pitch_em=float(spec.get("pitch_em", 1.06)),
        gap_em=float(spec.get("gap_em", 1.10)), rows_hint=spec.get("rows"), where=where)


# ===========================================================================
# 旁白 / 说明框：white | black | plain，竖排(默认)或横排，可细边框
# ===========================================================================
def wrap_horizontal(o: Overlay, text: str, font: str, size: float, max_w: float):
    lines, cur = [], ""
    for ch in text:
        if ch == "\n":
            lines.append(cur); cur = ""; continue
        if cur and o.text_w(cur + ch, font, size) > max_w:
            if ch in CLOSING and len(cur) > 1:
                carry = cur[-1]; lines.append(cur[:-1]); cur = carry + ch
            elif cur[-1] in OPENING and len(cur) > 1:
                carry = cur[-1]; lines.append(cur[:-1]); cur = carry + ch
            else:
                lines.append(cur); cur = ch
        else:
            cur += ch
    if cur or not lines:
        lines.append(cur)
    return lines


def render_narration(o: Overlay, spec: dict, default_unit: str, idx: int):
    where = f"narration[{idx}]" + (f"({spec.get('id')})" if isinstance(spec, dict) and spec.get("id") else "")
    if not isinstance(spec, dict):
        raise PageSpecError(f"{where} must be an object")
    unit = check_unit(spec.get("unit", default_unit), where)
    bb = need(spec, "bbox", where)
    if not isinstance(bb, (list, tuple)) or len(bb) != 4:
        raise PageSpecError(f"{where}.bbox must be [x0,y0,x1,y1]")
    x0, y0 = to_xy(unit, bb[0], bb[1]); x1, y1 = to_xy(unit, bb[2], bb[3])
    w, h = x1 - x0, y1 - y0
    if w <= 8 or h <= 8:
        raise PageSpecError(f"{where}.bbox too small after unit conversion (w={w:.1f}, h={h:.1f})")
    direction = spec.get("direction", "vertical")
    if direction not in ("vertical", "horizontal"):
        raise PageSpecError(f"{where}.direction must be 'vertical' or 'horizontal'")
    style = spec.get("style", "white")
    if style not in ("white", "black", "plain"):
        raise PageSpecError(f"{where}.style must be white/black/plain, got {style!r}")
    font = get_font(spec.get("font", "body"), where)
    size = float(spec.get("size", 34)); min_size = float(spec.get("min_size", 18))
    if size <= 0 or min_size <= 0 or min_size > size:
        raise PageSpecError(f"{where}: require 0 < min_size <= size")
    pad = float(spec.get("padding", 12))
    if style == "white":
        bg, fg = rgba(spec.get("bg"), (255, 255, 255, 255)), rgba(spec.get("color"), (20, 20, 28, 255))
    elif style == "black":
        bg, fg = rgba(spec.get("bg"), (21, 19, 31, 255)), rgba(spec.get("color"), (255, 248, 234, 255))
    else:
        bg, fg = None, rgba(spec.get("color"), (20, 20, 28, 255))
    if style != "plain":
        radius = float(spec.get("radius", 4))
        if spec.get("shadow", False):
            o.rrect((x0 + 3, y0 + 4, w, h), radius, fill=(0, 0, 0, 90))
        border = bool(spec.get("border", True))
        bc = rgba(spec.get("border_color"), (20, 20, 28, 255) if style == "white" else (244, 196, 84, 220))
        o.rrect((x0, y0, w, h), radius, fill=bg, outline=bc if border else None,
                width=float(spec.get("border_width", 2.2)))
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    if direction == "horizontal":
        text = normalize_text(need(spec, "text", where))
        line_em = float(spec.get("line_em", 1.42))
        align = spec.get("align", "left")
        if align not in ("left", "center", "right"):
            raise PageSpecError(f"{where}.align must be left/center/right")
        sz = size
        while sz >= min_size - 1e-6:
            lines = wrap_horizontal(o, text, font, sz, w - 2 * pad)
            if lines and len(lines) * sz * line_em <= h - 2 * pad and all(o.text_w(ln, font, sz) <= w - 2 * pad for ln in lines):
                break
            sz -= 1.5
        else:
            raise PageSpecError(f"{where}: text cannot fit horizontally in bbox {w:.0f}x{h:.0f} at min_size {min_size}")
        block_h = len(lines) * sz * line_em
        top = cy - block_h / 2 + sz * line_em / 2
        for i, ln in enumerate(lines):
            yy = top + i * sz * line_em
            if align == "left":
                o.text((x0 + pad, yy), ln, font, sz, fg, anchor="lm")
            elif align == "right":
                o.text((x1 - pad, yy), ln, font, sz, fg, anchor="rm")
            else:
                o.text((cx, yy), ln, font, sz, fg, anchor="mm")
        return sz
    text, columns = spec.get("text"), spec.get("columns")
    if text is None and columns is None:
        raise PageSpecError(f"{where}: needs 'text' or 'columns' for vertical narration")
    inset = 1.0 - pad / max(1.0, min(w, h) / 2)
    if inset <= 0.05:
        raise PageSpecError(f"{where}.padding {pad} is too large for bbox")
    return fit_and_draw_vertical(
        o, text, columns, (cx, cy), w / 2, h / 2, shape="rect", inset=inset,
        size=size, min_size=min_size, font=font, fill=fg, pitch_em=float(spec.get("pitch_em", 1.08)),
        gap_em=float(spec.get("gap_em", 1.22)), rows_hint=spec.get("rows"), where=where)


# ===========================================================================
# 原创「六杠」徽记（六爻：阳爻实杠 / 阴爻断杠）+ 大效果字 / 拟声（双层描边+旋转）
# ===========================================================================
def six_bars(o: Overlay, cx, cy, w, h, fill, pattern=(1, 0, 1, 1, 0, 1)):
    """六根横杠自上而下排列，1=实杠 0=中断杠；靛紫/金色 UI 的原创识别纹样。"""
    gap = h * 0.115
    bh = (h - 5 * gap) / 6.0
    x0, x1 = cx - w / 2, cx + w / 2
    for i in range(6):
        y0 = cy - h / 2 + i * (bh + gap)
        box_y1 = y0 + bh
        if pattern[i % len(pattern)]:
            o.d.rounded_rectangle([x0 * S, y0 * S, x1 * S, box_y1 * S], radius=bh * S / 2, fill=fill)
        else:
            mid = (x1 - x0) * 0.085
            o.d.rounded_rectangle([x0 * S, y0 * S, (cx - mid) * S, box_y1 * S], radius=bh * S / 2, fill=fill)
            o.d.rounded_rectangle([(cx + mid) * S, y0 * S, x1 * S, box_y1 * S], radius=bh * S / 2, fill=fill)


def _display_layers(draw, xy, text, font, center_xy, fill, gradient, outline_color, outline_px,
                    outer_color, outer_px, shadow):
    """在 RGBA 临时画布上依次画: 落影 → 外白边 → 内黑边 → 填充(纯色或竖向渐变)。"""
    sw_out, sw_in = int(round(outer_px * S)), int(round(outline_px * S))
    if shadow:
        draw.text((center_xy[0] + font.size * 0.035, center_xy[1] + font.size * 0.055), text, font=font,
                  fill=(0, 0, 0, 120), anchor=center_xy[2], stroke_width=sw_out, stroke_fill=(0, 0, 0, 120))
    if sw_out > 0:
        draw.text(center_xy[:2], text, font=font, fill=outer_color, anchor=center_xy[2],
                  stroke_width=sw_out, stroke_fill=outer_color)
    if sw_in > 0:
        draw.text(center_xy[:2], text, font=font, fill=outline_color, anchor=center_xy[2],
                  stroke_width=sw_in, stroke_fill=outline_color)
    if not gradient:
        draw.text(center_xy[:2], text, font=font, fill=fill, anchor=center_xy[2])
        return None
    return True


def display_block(text: str, font_alias: str, size: float, fill, gradient=None, outline_color=INK,
                  outline_px=0.0, outer_color=(255, 255, 255, 255), outer_px=0.0, direction="horizontal",
                  shadow=False, pitch_em=1.02):
    """把一行/一列展示字渲染为超采样 RGBA 块（含全部描边与渐变），调用方负责旋转/定位。"""
    if direction not in ("horizontal", "vertical"):
        raise PageSpecError(f"bigtext.direction must be horizontal/vertical, got {direction!r}")
    f = F(font_alias, size)
    pad = int(size * S * 0.24 + max(outline_px, outer_px) * S + 10)
    if direction == "horizontal":
        tw = max(1, int(f.getlength(text)))
        bw, bh = tw + 2 * pad, int(size * S * 1.42) + 2 * pad
    else:
        chars = [c for c in text if c not in " 　"]
        adv = size * S * pitch_em
        bw, bh = int(size * S * 1.45) + 2 * pad, int(len(chars) * adv) + 2 * pad
    block = Image.new("RGBA", (max(1, bw), max(1, bh)), (0, 0, 0, 0))
    d = ImageDraw.Draw(block)
    if gradient:
        mask = Image.new("L", block.size, 0)
        md = ImageDraw.Draw(mask)
        layers = Image.new("RGBA", block.size, (0, 0, 0, 0))
        ld = ImageDraw.Draw(layers)
    else:
        md = ld = None
    def emit(s, pos, anchor):
        if gradient:
            if shadow:
                for dr, tgt in ((ld, True),):
                    ImageDraw.Draw(layers).text((pos[0] + f.size * 0.035, pos[1] + f.size * 0.055), s, font=f,
                                                fill=(0, 0, 0, 120), anchor=anchor,
                                                stroke_width=int(round(outer_px * S)), stroke_fill=(0, 0, 0, 120))
            if outer_px > 0:
                ld.text(pos, s, font=f, fill=outer_color, anchor=anchor,
                        stroke_width=int(round(outer_px * S)), stroke_fill=outer_color)
            if outline_px > 0:
                ld.text(pos, s, font=f, fill=outline_color, anchor=anchor,
                        stroke_width=int(round(outline_px * S)), stroke_fill=outline_color)
            md.text(pos, s, font=f, fill=255, anchor=anchor)
        else:
            _display_layers(d, pos, s, f, (pos[0], pos[1], anchor), fill, None, outline_color, outline_px,
                            outer_color, outer_px, shadow)
    if direction == "horizontal":
        emit(text, (block.width / 2, block.height / 2), "mm")
    else:
        adv = size * S * pitch_em
        chars = [c for c in text if c not in " 　"]
        y0 = pad + adv / 2
        for i, ch in enumerate(chars):
            emit(ch, (block.width / 2, y0 + i * adv), "mm")
    if gradient:
        block.alpha_composite(layers)
        top, bottom = rgba(gradient[0]), rgba(gradient[1])
        grad = Image.new("RGBA", block.size, (0, 0, 0, 0))
        gd = ImageDraw.Draw(grad)
        for yy in range(block.height):
            t = yy / max(1, block.height - 1)
            gd.line([(0, yy), (block.width, yy)], fill=tuple(int(top[k] + (bottom[k] - top[k]) * t) for k in range(4)))
        grad.putalpha(ImageChops.multiply(mask, grad.getchannel("A")))
        block.alpha_composite(grad)
    return block


def render_bigtext(o: Overlay, spec: dict, default_unit: str, idx: int, kind="bigtext"):
    where = f"{kind}[{idx}]" + (f"({spec.get('id')})" if isinstance(spec, dict) and spec.get("id") else "")
    if not isinstance(spec, dict):
        raise PageSpecError(f"{where} must be an object")
    unit = check_unit(spec.get("unit", default_unit), where)
    text = normalize_text(need(spec, "text", where))
    cx, cy = to_xy(unit, fnum(need(spec, "cx", where), where, "cx"), fnum(need(spec, "cy", where), where, "cy"))
    size = float(spec.get("size", 140))
    if size <= 0:
        raise PageSpecError(f"{where}.size must be > 0")
    font = get_font(spec.get("font", "xingkai"), where)
    gradient = spec.get("gradient")
    if gradient is not None and (not isinstance(gradient, (list, tuple)) or len(gradient) != 2):
        raise PageSpecError(f"{where}.gradient must be ['#top','#bottom']")
    block = display_block(
        text, font, size, rgba(spec.get("fill"), (255, 212, 71, 255)), gradient,
        outline_color=rgba(spec.get("outline_color"), INK), outline_px=float(spec.get("outline_px", size * 0.055)),
        outer_color=rgba(spec.get("outer_outline_color"), (255, 255, 255, 255)),
        outer_px=float(spec.get("outer_outline_px", size * 0.13)),
        direction=spec.get("direction", "horizontal"), shadow=bool(spec.get("shadow", False)),
        pitch_em=float(spec.get("pitch_em", 1.02)))
    rot = float(spec.get("rotation", 0.0))
    if rot:
        block = block.rotate(-rot, resample=Image.BICUBIC, expand=True)
    o.layer.alpha_composite(block, (int(round(cx * S - block.width / 2)), int(round(cy * S - block.height / 2))))


# ===========================================================================
# 书眉 / 页码 / 章扉题字（白带内或指定框）
# ===========================================================================
HEAD_GOLD = (201, 148, 46, 255)


def _diamond(o: Overlay, x, y, rx, ry, fill):
    o.polygon([(x, y - ry), (x + rx, y), (x, y + ry), (x - rx, y)], fill=fill)


def _head_side(o: Overlay, text: str, side: str, y: float, size: float, color, decor: str, line_len=110.0):
    margin = 96.0
    alias = "body"
    if side == "right":
        x = PAGE_W - margin
        o.text((x, y), text, alias, size, color, anchor="rm")
        cur = x - o.text_w(text, alias, size)
        if decor in ("both", "diamond"):
            _diamond(o, cur - 17, y, 6.5, 8.0, HEAD_GOLD)
            cur -= 36
        if decor in ("both", "line"):
            o.line([(cur - 4, y), (cur - 4 - line_len, y)], HEAD_GOLD, 1.5)
            _diamond(o, cur - 4 - line_len - 8, y, 3.6, 5.0, HEAD_GOLD)
    else:
        x = margin
        o.text((x, y), text, alias, size, color, anchor="lm")
        cur = x + o.text_w(text, alias, size)
        if decor in ("both", "diamond"):
            _diamond(o, cur + 17, y, 6.5, 8.0, HEAD_GOLD)
            cur += 36
        if decor in ("both", "line"):
            o.line([(cur + 4, y), (cur + 4 + line_len, y)], HEAD_GOLD, 1.5)
            _diamond(o, cur + 4 + line_len + 8, y, 3.6, 5.0, HEAD_GOLD)


def render_header(o: Overlay, spec: dict, recto: bool):
    h = spec.get("header")
    if h is None or h is False:
        return
    if h is True:
        h = {}
    if not isinstance(h, dict):
        raise PageSpecError("header must be an object, true or false")
    if not h.get("show", True):
        return
    decor = h.get("decor", "both")
    if decor not in ("none", "diamond", "line", "both"):
        raise PageSpecError("header.decor must be none/diamond/line/both")
    y = float(h.get("y", 31.0)); size = float(h.get("size", 24))
    color = rgba(h.get("color"), (26, 26, 36, 255))
    line_len = float(h.get("line_len", 110))
    if h.get("left") or h.get("right"):
        if h.get("left"):
            _head_side(o, str(h["left"]), "left", y, size, color, decor, line_len)
        if h.get("right"):
            _head_side(o, str(h["right"]), "right", y, size, color, decor, line_len)
        return
    text = h.get("text")
    if not text:
        return
    outer = h.get("outer", "auto")
    if outer == "auto":
        side = "right" if recto else "left"
    elif outer in ("left", "right"):
        side = outer
    else:
        raise PageSpecError("header.outer must be auto/left/right")
    _head_side(o, str(text), side, y, size, color, decor, line_len)
    note = h.get("note")
    if note:
        other = "left" if side == "right" else "right"
        _head_side(o, str(note), other, y, size * 0.84, rgba(h.get("note_color"), (92, 88, 100, 255)), "none")


def render_folio(o: Overlay, spec: dict, page: int, recto: bool):
    f = spec.get("folio", {})
    if f is False:
        return
    if f is None or f is True:
        f = {}
    if not isinstance(f, dict):
        raise PageSpecError("folio must be an object, true or false")
    if not f.get("show", True):
        return
    side = f.get("side", "auto")
    if side == "auto":
        side = "right" if recto else "left"
    if side not in ("left", "right"):
        raise PageSpecError("folio.side must be auto/left/right")
    fmt = f.get("format", "plain")
    if fmt not in ("plain", "number"):
        raise PageSpecError("folio.format must be plain(001) or number(1)")
    s = f.get("prefix", "") + (f"{page:03d}" if fmt == "plain" else str(page))
    y = float(f.get("y", 2099.0)); size = float(f.get("size", 34))
    color = rgba(f.get("color"), (24, 24, 32, 255)); alias = get_font(f.get("font", "number"), "folio")
    x = PAGE_W - 96.0 if side == "right" else 96.0
    anchor = "rm" if side == "right" else "lm"
    o.text((x, y), s, alias, size, color, anchor=anchor)
    tw = o.text_w(s, alias, size)
    hx = x - tw - 17 if side == "right" else x + tw + 17
    if f.get("decor", "diamond") != "none":
        _diamond(o, hx, y, 6.0, 7.5, HEAD_GOLD)


def render_chapter_title(o: Overlay, spec: dict):
    """chapter_title: 无坐标为天头白带小标题+金线；给 bbox 或 cx,cy 则为大号行楷展示字（金色渐变+白/黑双层描边+金线+副题）。"""
    if not spec:
        return
    if not isinstance(spec, dict):
        raise PageSpecError("chapter_title must be an object")
    where = "chapter_title"
    text = normalize_text(need(spec, "text", where))
    font = get_font(spec.get("font", "xingkai"), where)
    gold = rgba(spec.get("gold"), HEAD_GOLD)
    positioned = spec.get("bbox") is not None or spec.get("cx") is not None or spec.get("cy") is not None
    if not positioned:
        size = float(spec.get("size", 42))
        if size > 52:
            raise PageSpecError("chapter_title in header band requires size <= 52; give bbox or cx,cy for a large title")
        cx, cy = PAGE_W / 2.0, 32.0
        o.text((cx, cy), text, font, size, rgba(spec.get("color"), (23, 21, 31, 255)), anchor="mm")
        tw = o.text_w(text, font, size)
        ln = float(spec.get("line_len", 150)); gap = 20.0
        for sgn in (-1, 1):
            a = cx + sgn * (tw / 2 + gap); b = a + sgn * ln
            o.line([(a, cy + 1), (b, cy + 1)], gold, 1.6)
            _diamond(o, b + sgn * 7, cy + 1, 4.2, 5.5, gold)
            _diamond(o, a, cy + 1, 3.0, 4.0, gold)
        return
    unit = check_unit(spec.get("unit", "page"), where)
    if spec.get("bbox") is not None:
        bb = spec["bbox"]
        if not isinstance(bb, (list, tuple)) or len(bb) != 4:
            raise PageSpecError("chapter_title.bbox must be [x0,y0,x1,y1]")
        x0, y0 = to_xy(unit, bb[0], bb[1]); x1, y1 = to_xy(unit, bb[2], bb[3])
        cx, cy, bw, bh = (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0
        default_size = min(bh * 0.58, bw * 0.86 / max(1, len(text)))
    else:
        cx, cy = to_xy(unit, fnum(need(spec, "cx", where), where, "cx"), fnum(need(spec, "cy", where), where, "cy"))
        default_size = 112.0
    size = float(spec.get("size", default_size))
    if size <= 0:
        raise PageSpecError("chapter_title.size must be > 0")
    grad = spec.get("gradient", ["#FFF1A8", "#FFB81F"])
    block = display_block(text, font, size, rgba(spec.get("fill"), (255, 212, 71, 255)), grad,
                          outline_color=rgba(spec.get("outline_color"), INK),
                          outline_px=float(spec.get("outline_px", size * 0.045)),
                          outer_color=rgba(spec.get("outer_outline_color"), (255, 255, 255, 255)),
                          outer_px=float(spec.get("outer_outline_px", size * 0.11)), shadow=bool(spec.get("shadow", True)))
    o.layer.alpha_composite(block, (int(round(cx * S - block.width / 2)), int(round(cy * S - block.height / 2))))
    tw = o.text_w(text, font, size)
    half = float(spec.get("line_width", max(tw * 0.62, size * 1.25)))
    ry = cy + size * 0.62
    for sgn in (-1, 1):
        a, b = cx + sgn * 22, cx + sgn * half
        o.line([(a, ry), (b, ry)], gold, 2.4)
        _diamond(o, b + sgn * 8, ry, 5.5, 6.5, gold)
    _diamond(o, cx, ry, 7.0, 7.0, gold)
    sub = spec.get("subtitle")
    if sub:
        o.text((cx, ry + size * 0.24 + 22), str(sub), "body", float(spec.get("subtitle_size", 27)),
               rgba(spec.get("subtitle_color"), (90, 68, 28, 255)), anchor="mm")


# ===========================================================================
# 决斗专用 UI：card_plate / lp / phase / chain（靛紫底 + 金线脚 + 青/热红强调）
# ===========================================================================
CREAM = (255, 248, 232, 255)


def ui_box(spec, dw, dh, dx, dy, unit, where):
    """UI 框：默认值是页面像素；显式 w/h/x/y 按 unit 换算，或给 cx,cy 居中。"""
    w = to_len(unit, fnum(spec["w"], where, "w")) if spec.get("w") is not None else float(dw)
    h = to_len(unit, fnum(spec["h"], where, "h")) if spec.get("h") is not None else float(dh)
    if w <= 4 or h <= 4:
        raise PageSpecError(f"{where}: w/h must be positive (got {w:.1f}x{h:.1f})")
    if spec.get("cx") is not None or spec.get("cy") is not None:
        cx, cy = to_xy(unit, fnum(need(spec, "cx", where), where, "cx"), fnum(need(spec, "cy", where), where, "cy"))
        return cx - w / 2, cy - h / 2, w, h
    x = to_xy(unit, spec["x"], 0)[0] if spec.get("x") is not None else float(dx)
    y = to_xy(unit, 0, spec["y"])[1] if spec.get("y") is not None else float(dy)
    return x, y, w, h


def _num_str(v):
    if isinstance(v, str):
        return v
    if float(v).is_integer():
        return str(int(v))
    return f"{v:g}"


def draw_card_plate(o: Overlay, s: dict, x, y, w, h):
    name = str(need(s, "name", "ui.card_plate"))
    latin = str(s.get("latin", ""))
    atk = _num_str(need(s, "atk", "ui.card_plate")); defence = _num_str(s.get("def", s.get("defence")))
    if defence is None:
        raise PageSpecError("ui.card_plate: missing required field 'def' (or 'defence')")
    fs = h / 150.0
    atk_label = str(s.get("atk_label", "ATK")); def_label = str(s.get("def_label", "DEF"))
    c_top = rgba((s.get("colors") or {}).get("top"), (12, 22, 48, 255))
    c_bot = rgba((s.get("colors") or {}).get("bottom"), (27, 42, 88, 255))
    o.rrect((x - 2, y, w + 8, h + 10), 24 * fs, fill=(0, 0, 0, 100))
    o.grad_rrect((x, y, w, h), 20 * fs, c_top[:3], c_bot[:3], outline=GOLD, width=3.2 * fs)
    o.rrect((x + 7 * fs, y + 7 * fs, w - 14 * fs, h - 14 * fs), 14 * fs, outline=(244, 196, 84, 120), width=1.2 * fs)
    ex, ey = x + 46 * fs, y + h * 0.273
    o.hexagon(ex, ey, 17 * fs, fill=GOLD)
    o.hexagon(ex, ey, 11.5 * fs, fill=(14, 24, 54, 255))
    six_bars(o, ex, ey, 15.5 * fs, 16 * fs, GOLD)
    left = x + 77 * fs; right = x + w - 26 * fs
    n_size, l_size = 46 * fs, 34 * fs
    gap_nl = 14 * fs
    need_w = o.text_w(name, "body", n_size) + (gap_nl + o.text_w(latin, "latin", l_size) if latin else 0)
    if need_w > right - left:
        r = (right - left) / max(1.0, need_w)
        n_size *= r; l_size *= r; gap_nl *= r
    o.text((left, y + h * 0.273), name, "body", n_size, CREAM, anchor="lm")
    if latin:
        nx = left + o.text_w(name, "body", n_size) + gap_nl
        o.text((nx, y + h * 0.278), latin, "latin", l_size, (255, 215, 106, 255), anchor="lm")
    o.line([(x + 26 * fs, y + h * 0.513), (x + w - 26 * fs, y + h * 0.513)], (244, 196, 84, 125), 1.4 * fs)
    parts = [(atk_label, "body", 28 * fs, (255, 146, 116, 255)), (atk, "number", 45 * fs, (255, 250, 240, 255)),
             ("/", "body", 27 * fs, (244, 196, 84, 255)), (def_label, "body", 28 * fs, (112, 216, 255, 255)),
             (defence, "number", 45 * fs, (255, 250, 240, 255))]
    gaps = [9 * fs, 13 * fs, 13 * fs, 9 * fs]
    total = sum(o.text_w(t, a, sz) for t, a, sz, _ in parts) + sum(gaps)
    if total > right - (x + 26 * fs):
        r = (right - (x + 26 * fs)) / total
        parts = [(t, a, sz * r, c) for t, a, sz, c in parts]; gaps = [g * r for g in gaps]; total *= r
    cx, cy = right - total, y + h * 0.747
    for i, (t, a, sz, c) in enumerate(parts):
        o.text((cx, cy), t, a, sz, c, anchor="lm")
        cx += o.text_w(t, a, sz) + (gaps[i] if i < len(gaps) else 0)


def draw_lp(o: Overlay, s: dict, x, y, w, h):
    if s.get("old") is None or s.get("new") is None:
        raise PageSpecError("ui.lp: requires 'old' and 'new'")
    old_v, new_v = fnum(s["old"], "ui.lp", "old"), fnum(s["new"], "ui.lp", "new")
    old_s, new_s = _num_str(s["old"]), _num_str(s["new"])
    delta = float(s["delta"]) if s.get("delta") is not None else new_v - old_v
    mode = s.get("mode", "auto")
    if mode == "auto":
        mode = "damage" if delta < 0 else "gain"
    if mode not in ("damage", "gain"):
        raise PageSpecError("ui.lp.mode must be auto/damage/gain")
    fs = h / 150.0
    accent = rgba(s.get("accent"), HOT if mode == "damage" else (41, 224, 255, 255))
    top, bot = ((46, 18, 66), (94, 14, 38)) if mode == "damage" else ((10, 36, 66), (8, 86, 96))
    o.rrect((x - 2, y, w + 8, h + 10), 28 * fs, fill=(0, 0, 0, 100))
    o.grad_rrect((x, y, w, h), 24 * fs, rgba(s.get("top"), top + (255,))[:3], rgba(s.get("bottom"), bot + (255,))[:3],
                 outline=accent, width=3.4 * fs)
    o.line([(x + 28 * fs, y + 6 * fs), (x + w - 28 * fs, y + 6 * fs)], (255, 255, 255, 45), 1.5 * fs)
    who = str(s.get("who", "") or "")
    pad, arr, g0, g1, g2, g3 = 24 * fs, 36 * fs, 12 * fs, 15 * fs, 14 * fs, 14 * fs
    lp_size, old_size, who_size, new_size = 50 * fs, 48 * fs, 26 * fs, 86 * fs
    def widths():
        wl, wo, wn = o.text_w("LP", "number", lp_size), o.text_w(old_s, "number", old_size), o.text_w(new_s, "number", new_size)
        ww = (o.text_w(who, "body", who_size) + g0 + 2 + g0) if who else 0.0
        return ww, wl, wo, wn
    while True:
        ww, wl, wo, wn = widths()
        total = ww + wl + g1 + wo + g2 + arr + g3 + wn
        if total <= w - 2 * pad:
            break
        if new_size > 62 * fs:
            new_size -= 2 * fs
        elif who and who_size > 15 * fs:
            who_size -= 1 * fs
        else:
            raise PageSpecError(f"ui.lp: badge width {w:.0f} too narrow for content (need {total + 2 * pad:.0f})")
    cx, cy = x + (w - total) / 2, y + h / 2
    if who:
        o.text((cx, cy + 1 * fs), who, "body", who_size, (255, 215, 106, 255), anchor="lm")
        cx += o.text_w(who, "body", who_size) + g0
        o.line([(cx, cy - 18 * fs), (cx, cy + 18 * fs)], (244, 196, 84, 165), 1.6 * fs)
        cx += 2 + g0
    o.text((cx, cy + 1 * fs), "LP", "number", lp_size, (255, 212, 71, 255), anchor="lm")
    cx += wl + g1
    ox = cx
    o.text((ox, cy + 1 * fs), old_s, "number", old_size, (226, 208, 220, 255), anchor="lm")
    if mode == "damage":
        o.line([(ox - 6 * fs, cy + 2 * fs), (ox + wo + 6 * fs, cy + 2 * fs)], accent[:3] + (255,), 5.0 * fs)
    cx = ox + wo + g2
    o.line([(cx, cy + 1 * fs), (cx + arr - 10 * fs, cy + 1 * fs)], (255, 212, 71, 255), 5.5 * fs)
    o.d.polygon([((cx + arr) * S, (cy + 1 * fs) * S), ((cx + arr - 14 * fs) * S, (cy - 9 * fs) * S),
                 ((cx + arr - 14 * fs) * S, (cy + 11 * fs) * S)], fill=(255, 212, 71, 255))
    nx = cx + arr + g3
    nf = rgba(s.get("value_color"), (255, 244, 236, 255))
    o.text((nx, cy + 2 * fs), new_s, "number", new_size, nf, anchor="lm",
           stroke=2.0 * fs, stroke_fill=accent)
    show_delta = s.get("show_delta", s.get("delta") is not None)
    if show_delta and abs(delta) > 1e-9:
        txt = ("+" if delta > 0 else "−") + f"{abs(delta):g}"
        ds = 30 * fs
        tw = o.text_w(txt, "number", ds) + 24 * fs
        th = 34 * fs
        tx, ty = x + w - tw - 20 * fs, y - th * 0.56
        o.rrect((tx + 1, ty + 2, tw, th), th / 2, fill=(0, 0, 0, 110))
        o.rrect((tx, ty, tw, th), th / 2, fill=accent, outline=(255, 255, 255, 235), width=1.6 * fs)
        o.text((tx + tw / 2, ty + th / 2 + 1), txt, "number", ds, (255, 255, 255, 255), anchor="mm")


def _phase_texts(s: dict):
    main = s.get("text")
    if main is None:
        turn = s.get("turn")
        if turn is None:
            main = ""
        elif isinstance(turn, (int, float)) or (isinstance(turn, str) and turn.strip().isdigit()):
            main = f"{s.get('turn_label', '回合')} {int(turn)}"
        else:
            main = str(turn)
    return str(main), (str(s["phase"]) if s.get("phase") else "")


def phase_natural(s: dict, h: float) -> float:
    fs = h / 62.0
    main, phase = _phase_texts(s)
    if not main and not phase:
        raise PageSpecError("ui.phase needs 'turn', 'phase' or 'text'")
    tw = 74 * fs
    if main:
        tw += F("body", 28 * fs).getlength(main) / S
    if phase:
        tw += (34 * fs if main else 0) + F("body", 27 * fs).getlength(phase) / S
    return tw + 24 * fs


def draw_phase(o: Overlay, s: dict, x, y, w, h):
    fs = h / 62.0
    main, phase = _phase_texts(s)
    if not main and not phase:
        raise PageSpecError("ui.phase needs 'turn', 'phase' or 'text'")
    tx = x + 74 * fs
    avail = w - 74 * fs - 24 * fs
    def measure(k):
        mw = F("body", 28 * fs * k).getlength(main) / S if main else 0.0
        pw = F("body", 27 * fs * k).getlength(phase) / S if phase else 0.0
        return mw + ((34 * fs * k if main else 0) + pw if phase else 0)
    k = 1.0
    while measure(k) > avail and k > 0.5:
        k -= 0.04
    if measure(k) > avail:
        raise PageSpecError(f"ui.phase: w={w:.0f} too narrow for text (need {measure(1) + 98 * fs:.0f})")
    accent = rgba(s.get("accent"), GOLD)
    top = rgba(s.get("top"), (20, 22, 66, 255)); bot = rgba(s.get("bottom"), (44, 26, 96, 255))
    rad = min(h * 0.34, 22 * fs)
    o.rrect((x - 2, y, w + 6, h + 8), rad + 2, fill=(0, 0, 0, 95))
    o.grad_rrect((x, y, w, h), rad, top[:3], bot[:3], outline=accent, width=2.4 * fs)
    o.rrect((x + 5 * fs, y + 5 * fs, w - 10 * fs, h - 10 * fs), max(2.0, rad - 4 * fs), outline=(244, 196, 84, 115), width=1.1 * fs)
    ex, cy = x + 22 * fs + 19 * fs, y + h / 2
    o.hexagon(ex, cy, 19 * fs, fill=accent)
    o.hexagon(ex, cy, 13.5 * fs, fill=(16, 18, 56, 255))
    six_bars(o, ex, cy, 14.5 * fs, 18 * fs, accent)
    if main:
        o.text((tx, cy + 1), main, "body", 28 * fs * k, rgba(s.get("fill"), (255, 226, 128, 255)), anchor="lm")
        tx += F("body", 28 * fs * k).getlength(main) / S
    if phase:
        if main:
            _diamond(o, tx + 17 * fs * k, cy, 4.2 * fs, 5.5 * fs, accent)
            tx += 34 * fs * k
        o.text((tx, cy + 1), phase, "body", 27 * fs * k, rgba(s.get("sub_color"), (226, 244, 255, 255)), anchor="lm")


CIRCLED = "①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳"


def _chain_texts(s: dict):
    kind = s.get("kind")
    if kind is None:
        kind = "chain" if (s.get("count") is not None or s.get("n") is not None) else "activation"
    if kind not in ("chain", "activation", "effect"):
        raise PageSpecError("ui.chain.kind must be chain/activation/effect")
    label, card, text = s.get("label"), s.get("card"), s.get("text")
    if kind == "chain":
        n = s.get("count", s.get("n", 1))
        try:
            n = int(n)
        except (TypeError, ValueError):
            raise PageSpecError(f"ui.chain.count must be an integer, got {n!r}") from None
        if n < 0:
            raise PageSpecError("ui.chain.count must be >= 0")
        main = str(text) if text is not None else f"连锁{CIRCLED[n - 1] if 1 <= n <= 20 else f'({n})'}"
        sub = " · ".join(str(v) for v in (label, card) if v)
    elif kind == "effect":
        main = str(text) if text is not None else str(label or "效果发动")
        sub = str(card) if card else ""
    else:
        main = str(text) if text is not None else str(label or "卡牌发动")
        sub = str(card) if card else ""
    return kind, main, sub


def _chain_widths(o, main, sub, fs, k=1.0):
    ms, ss = 36 * fs * k, 26 * fs * k
    mw = o.text_w(main, "body", ms) if main else 0.0
    sw = o.text_w(sub, "body", ss) if sub else 0.0
    mid = (24 * fs + sw) if sub else 0.0
    return mw, sw, mid, ms, ss


def chain_natural(s: dict, h: float) -> float:
    kind, main, sub = _chain_texts(s)
    fs = h / 66.0
    ms, ss = 36 * fs, 26 * fs
    mw = F("body", ms).getlength(main) / S if main else 0.0
    sw = F("body", ss).getlength(sub) / S if sub else 0.0
    decor = 0.0 if s.get("decor", "speed") == "none" else (14 * fs + 22 * fs)
    return 75 * fs + mw + ((12 * fs + 2 + 12 * fs + sw) if sub else 0.0) + decor + 24 * fs


def draw_chain(o: Overlay, s: dict, x, y, w, h):
    kind, main, sub = _chain_texts(s)
    fs = h / 66.0
    decor = s.get("decor", "speed")
    if decor not in ("speed", "none"):
        raise PageSpecError("ui.chain.decor must be speed or none")
    tx = x + 75 * fs
    decor_w = 0.0 if decor == "none" else (12 * fs + 22 * fs)
    avail = w - 75 * fs - decor_w - 24 * fs
    k = 1.0
    def need(k):
        return o.text_w(main, "body", 36 * fs * k) + ((24 * fs * k + o.text_w(sub, "body", 26 * fs * k)) if sub else 0.0)
    while need(k) > avail and k > 0.5:
        k -= 0.04
    if need(k) > avail:
        raise PageSpecError(f"ui.chain: w={w:.0f} too narrow for text (need {need(1) + 75 * fs + decor_w + 24 * fs:.0f})")
    accent = rgba(s.get("accent"), GOLD)
    if kind == "chain":
        dtop, dbot = rgba(s.get("top"), (38, 16, 86, 255)), rgba(s.get("bottom"), (104, 16, 92, 255))
        mcol = rgba(s.get("fill"), (255, 224, 120, 255))
    else:
        dtop, dbot = rgba(s.get("top"), (16, 30, 84, 255)), rgba(s.get("bottom"), (12, 64, 108, 255))
        mcol = rgba(s.get("fill"), (255, 246, 228, 255))
    rad = min(h * 0.34, 24 * fs)
    o.rrect((x - 2, y, w + 6, h + 9), rad + 2, fill=(0, 0, 0, 105))
    o.grad_rrect((x, y, w, h), rad, dtop[:3], dbot[:3], outline=accent, width=3.0 * fs)
    o.rrect((x + 5 * fs, y + 5 * fs, w - 10 * fs, h - 10 * fs), max(2.0, rad - 4 * fs), outline=(244, 196, 84, 115), width=1.2 * fs)
    ex, cy = x + 22 * fs + 20 * fs, y + h / 2
    o.hexagon(ex, cy, 20 * fs, fill=accent)
    o.hexagon(ex, cy, 14.5 * fs, fill=(18, 14, 52, 255))
    six_bars(o, ex, cy, 15.5 * fs, 19 * fs, accent)
    ms, ss = 36 * fs * k, 26 * fs * k
    if main:
        o.text((tx, cy + 1), main, "body", ms, mcol, anchor="lm")
        tx += o.text_w(main, "body", ms)
    if sub:
        tx += 12 * fs * k
        o.line([(tx, cy - 16 * fs), (tx, cy + 16 * fs)], (244, 196, 84, 160), 1.6 * fs)
        tx += 2 + 12 * fs * k
        o.text((tx, cy + 1), sub, "body", ss, rgba(s.get("sub_color"), (170, 232, 255, 255)), anchor="lm")
    if decor == "speed":
        xr = x + w - 24 * fs
        for i in range(3):
            xb = xr - 4 * fs - i * 7 * fs
            o.line([(xb - 3 * fs, cy + 11 * fs), (xb + 4 * fs, cy - 11 * fs)], (244, 196, 84, 230), 2.2 * fs)


UI_TYPES = ("card_plate", "lp", "phase", "chain")


def render_ui(o: Overlay, spec: dict, idx: int):
    where = f"ui[{idx}]" + (f"({spec.get('id')})" if isinstance(spec, dict) and spec.get("id") else "")
    if not isinstance(spec, dict):
        raise PageSpecError(f"{where} must be an object")
    typ = need(spec, "type", where)
    if typ not in UI_TYPES:
        raise PageSpecError(f"{where}.type must be one of {UI_TYPES}, got {typ!r}")
    unit = check_unit(spec.get("unit", "page"), where)
    if typ == "card_plate":
        x, y, w, h = ui_box(spec, 528, 150, 118, 1868, unit, where)
        draw_card_plate(o, spec, x, y, w, h)
    elif typ == "lp":
        x, y, w, h = ui_box(spec, 514, 150, 900, 1868, unit, where)
        draw_lp(o, spec, x, y, w, h)
    else:
        dh, dw, dx, dy = (62, None, 118, 86) if typ == "phase" else (66, None, 118, 1782)
        h_px = to_len(unit, float(spec["h"])) if spec.get("h") is not None else float(dh)
        if spec.get("w") is None:
            nw = phase_natural(spec, h_px) if typ == "phase" else chain_natural(spec, h_px)
            spec = dict(spec, w=nw / (KX if unit == "raw" else 1.0))
        x, y, w, h = ui_box(spec, dw, dh, dx, dy, unit, where)
        (draw_phase if typ == "phase" else draw_chain)(o, spec, x, y, w, h)


# ===========================================================================
# 入口：解析 JSON → 合成 → 输出 PNG/JPG 字节；--emit-stdout 交给 PowerShell 安全落盘
# ===========================================================================
def load_spec(spec_path):
    p = Path(spec_path)
    if not p.is_file():
        raise PageSpecError(f"spec file not found: {p}")
    try:
        data = json.loads(p.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as e:
        raise PageSpecError(f"invalid JSON in {p}: line {e.lineno} col {e.colno}: {e.msg}") from None
    if not isinstance(data, dict):
        raise PageSpecError("page spec must be a JSON object")
    return data, p.resolve()


def resolve_raw(data, spec_path):
    raw = str(need(data, "raw", "page"))
    rp = Path(raw)
    cands = [rp] if rp.is_absolute() else [spec_path.parent / rp, ROOT / rp, Path.cwd() / rp]
    for c in cands:
        if c.is_file():
            return c.resolve()
    raise PageSpecError(f"raw image not found: {raw!r}; tried: " + " | ".join(str(c) for c in cands))


def resolve_out(data, spec_path, cli_out, page):
    if cli_out:
        p = Path(cli_out)
        return (p if p.is_absolute() else Path.cwd() / p).resolve()
    cfg = data.get("out")
    if cfg:
        p = Path(cfg)
        return (p if p.is_absolute() else ROOT / p).resolve()
    return (ROOT / "out" / f"page_{page:03d}.jpg").resolve()


def _seq(data, key):
    v = data.get(key, [])
    if v is None:
        return []
    if not isinstance(v, list):
        raise PageSpecError(f"'{key}' must be an array")
    return v


def place_art(raw_img: Image.Image) -> Image.Image:
    base = Image.new("RGB", (PAGE_W, PAGE_H), (255, 255, 255))
    x, y, w, h = ART_BOX
    box = (round(x), round(y), round(w), round(h))
    fitted = ImageOps.fit(raw_img.convert("RGB"), (box[2], box[3]), method=Image.Resampling.LANCZOS, centering=(0.5, 0.5))
    fitted = fitted.filter(ImageFilter.UnsharpMask(radius=1.1, percent=45, threshold=3))
    base.paste(fitted, (box[0], box[1]))
    return base


def render_spec(spec_path, cli_out=None):
    data, sp = load_spec(spec_path)
    try:
        page = int(data.get("page", 1))
    except (TypeError, ValueError):
        raise PageSpecError(f"page must be an integer, got {data.get('page')!r}") from None
    if page < 1:
        raise PageSpecError("page must be >= 1")
    raw_path = resolve_raw(data, sp)
    with Image.open(raw_path) as im:
        if im.size != (RAW_W, RAW_H):
            raise PageSpecError(f"raw must be {RAW_W}x{RAW_H} (portrait 2:3), got {im.size[0]}x{im.size[1]}: {raw_path}")
        raw_img = im.convert("RGB")
    default_unit = check_unit(data.get("unit", "raw"), "page.unit")
    out = resolve_out(data, sp, cli_out, page)
    fmt = out.suffix.lower()
    if fmt not in (".png", ".jpg", ".jpeg"):
        raise PageSpecError(f"output must end with .png/.jpg/.jpeg, got {out.name!r}")
    recto = bool(data.get("recto", page % 2 == 1))              # 右翻：奇数页 = 右页(recto)
    base = place_art(raw_img)
    o = Overlay()
    info = {"page": page, "recto": recto, "raw": str(raw_path), "bubbles": [], "narration": [], "bigtext": [], "ui": []}
    for i, sp_n in enumerate(_seq(data, "narration")):
        info["narration"].append(round(render_narration(o, sp_n, default_unit, i), 1))
    for i, sp_b in enumerate(_seq(data, "bubbles")):
        info["bubbles"].append(round(render_bubble(o, sp_b, default_unit, i), 1))
    for i, sp_t in enumerate(_seq(data, "bigtext")):
        render_bigtext(o, sp_t, default_unit, i, "bigtext"); info["bigtext"].append(sp_t.get("id", i))
    for i, sp_t in enumerate(_seq(data, "sfx")):
        render_bigtext(o, sp_t, default_unit, i, "sfx"); info["bigtext"].append(sp_t.get("id", f"sfx{i}"))
    render_chapter_title(o, data.get("chapter_title"))
    render_header(o, data, recto)
    render_folio(o, data, page, recto)
    for i, sp_u in enumerate(_seq(data, "ui")):
        render_ui(o, sp_u, i); info["ui"].append(sp_u.get("type") if isinstance(sp_u, dict) else "?")
    page_img = o.composite_onto(base)
    buf = io.BytesIO()
    quality = int(data.get("jpeg_quality", 94))
    if fmt == ".png":
        page_img.save(buf, "PNG", dpi=(DPI, DPI), compress_level=6)
    else:
        if not (1 <= quality <= 100):
            raise PageSpecError("jpeg_quality must be within 1..100")
        page_img.save(buf, "JPEG", quality=quality, subsampling=0, dpi=(DPI, DPI), optimize=True)
    payload = buf.getvalue()
    info.update(out=str(out), format=fmt[1:], bytes=len(payload), sha256=hashlib.sha256(payload).hexdigest())
    return payload, out, info


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="《变爻》B6 可配置整页字艺/决斗 UI 渲染器")
    ap.add_argument("--spec", required=True, type=Path, help="页面 JSON 路径")
    ap.add_argument("--out", type=Path, default=None, help="覆盖输出路径（.png/.jpg；JSON 中的 out 相对 04_production/）")
    ap.add_argument("--emit-stdout", action="store_true", help="协议模式：stdout 输出 PAGEFILE 行 + base64，由 render_page.ps1 写盘")
    a = ap.parse_args(argv)
    try:
        payload, out, info = render_spec(a.spec, a.out)
    except PageSpecError as e:
        print(f"[render_page] SPEC ERROR: {e}", file=sys.stderr)
        return 2
    except (OSError, ValueError) as e:
        print(f"[render_page] ERROR: {type(e).__name__}: {e}", file=sys.stderr)
        return 1
    if a.emit_stdout:
        name_b64 = base64.b64encode(str(out).encode("utf-8")).decode("ascii")
        sys.stdout.write(f"PAGEFILE {name_b64} {len(payload)} {info['sha256']}\n")
        sys.stdout.write(base64.b64encode(payload).decode("ascii") + "\n")
        print(json.dumps(info, ensure_ascii=False), file=sys.stderr)
    else:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(payload)
        print(f"[render_page] page {info['page']} -> {out} | {PAGE_W}x{PAGE_H} RGB {DPI}dpi | {info['format']} | "
              f"{len(payload)} bytes | sha256 {info['sha256'][:16]} | bubbles {info['bubbles']} (direct Python write; prefer ps1)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

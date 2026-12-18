#!/usr/bin/env python3
"""《变爻》CHANGING LINES — B6 决斗漫画「字艺 + 决斗 UI」最小自检渲染器.

输入: 1024x1536 的空白气泡整页原画（默认 pilot_p1_..._v1.png，源画不含任何文字）
输出: 128x182mm @300dpi 的 1512x2150 右翻内文页（out/selftest.jpg）

本脚本只依赖 Pillow，是字艺师可直接改写坐标/文案的参考实现:
  (1) 原画以居中 cover 放入 B6 白边内的 112x168mm 精确 2:3 画框
      (上 5.4mm 书眉带 / 下 8.6mm 页码带 / 左右各 8.0mm 白边)
  (2) 中文竖排对白（自右向左分列，逐字居中；……—～ 自动旋转为竖排字形）
  (3) 决斗专用 UI: 卡牌名牌（卡名 + ATK/DEF）、LP 计分徽章（旧值划除 → 新值）
  (4) 书眉（天头外侧）与页码（地脚外侧，奇数页=右）

3x 超采样绘制叠加层后 LANCZOS 缩回 1512x2150。样例文案与卡牌数值仅作自检，
正式页应写入 pages/*.json（见 README 的页面工程 schema 规划）后由整书管线渲染。
"""
from __future__ import annotations

import argparse
import base64
import io
import math
import sys
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]          # duel_manga/04_production
DEFAULT_SRC = ROOT.parent / "03_art" / "pilot" / "pilot_p1_source_street_yao_awakening_v1.png"
DEFAULT_OUT = ROOT / "out" / "selftest.jpg"

DPI = 300
TRIM_MM = (128.0, 182.0)
W, H = 1512, 2150                                   # round(mm * 300 / 25.4)
ART_BOX_MM = (8.0, 5.4, 112.0, 168.0)               # x, y, w, h — 精确 2:3，不裁原画
S = 3                                               # 超采样倍率
INK = (18, 16, 24, 255)
GOLD = (244, 196, 84, 255)

FONT_FILES = {
    "dialogue": "msyhbd.ttc",   # 微软雅黑 Bold — 对白
    "body": "msyhbd.ttc",       # UI 标签
    "number": "impact.ttf",     # LP / ATK / DEF 数字
    "latin": "georgiab.ttf",    # 拉丁装饰
}
FONT_DIR = Path("C:/Windows/Fonts")


def mm_px(v: float) -> float:
    return v * DPI / 25.4


ART_BOX = tuple(mm_px(v) for v in ART_BOX_MM)       # (94.5, 63.8, 1322.8, 1984.3)


@lru_cache(maxsize=None)
def F(alias: str, size: float) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONT_DIR / FONT_FILES[alias]), int(round(size * S)))


class Overlay:
    """超采样 RGBA 叠加层；所有公开方法接收 1512x2150 页面像素坐标。"""

    def __init__(self) -> None:
        self.layer = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.layer)

    # ---- geometry ---------------------------------------------------------
    def hexagon(self, cx, cy, r, fill=None, outline=None, width=1.0, rot=30.0):
        pts = [((cx + r * math.cos(math.radians(60 * i + rot))) * S,
                (cy + r * math.sin(math.radians(60 * i + rot))) * S) for i in range(6)]
        if fill:
            self.d.polygon(pts, fill=fill)
        if outline:
            self.d.line(pts + [pts[0]], fill=outline, width=max(1, round(width * S)), joint="curve")

    def line(self, pts, fill, width=1.0):
        self.d.line([(x * S, y * S) for x, y in pts], fill=fill,
                    width=max(1, round(width * S)), joint="curve")

    def rrect(self, box, radius, fill=None, outline=None, width=1.0):
        x, y, w, h = box
        self.d.rounded_rectangle([x * S, y * S, (x + w) * S - 1, (y + h) * S - 1],
                                 radius=radius * S, fill=fill, outline=outline,
                                 width=max(1, round(width * S)))

    def grad_rrect(self, box, radius, top, bottom, outline=None, width=1.0):
        """竖向渐变圆角面板（历史值→新值的 LP 牌与卡牌名牌共用的底）。"""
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
# (a) 中文竖排对白 / 书眉 / 页码
# ===========================================================================
# 竖排中需要顺时针旋转 90° 的横排符号；句读按中文竖排习惯移到字格右上。
ROTATE_GLYPHS = set("…—―─～")
SHIFT_PUNCT = {"，": (0.30, -0.28), "、": (0.30, -0.28), "。": (0.30, -0.28), "：": (0.30, -0.20)}


def draw_vertical(o: Overlay, columns, center, size, fill=INK, alias="dialogue", pitch=None, gap=None):
    """在已画好的空白气泡内排竖排中文。

    columns: 自右向左的列文本列表，例如 ["听到了", "……卡", "牌在呼", "唤我！"]。
    center:  椭圆气泡的光学中心（页面像素）。每列绕 center 垂直居中。
    size:    字号(px)；pitch=字距(默认 1.04em)；gap=列距(默认 1.10em)。
    """
    pitch = pitch or size * 1.04
    gap = gap or size * 1.10
    cx, cy = center
    n = len(columns)
    for ci, col in enumerate(columns):
        x = cx + (n - 1) * gap / 2 - ci * gap
        m = len(col)
        for j, ch in enumerate(col):
            y = cy - (m - 1) * pitch / 2 + j * pitch
            if ch in ROTATE_GLYPHS:
                o.rotated_glyph(ch, (x, y), alias, size, fill)
            else:
                dx, dy = SHIFT_PUNCT.get(ch, (0.0, 0.0))
                o.text((x + dx * size, y + dy * size), ch, alias, size, fill, anchor="mm")


def draw_running_head(o: Overlay, title="变爻", latin="CHANGING LINES", chapter="第一话", color=(26, 26, 36, 255)):
    """书眉：天头白带（y 0..64px）外侧对齐；奇数页（右页）靠右。"""
    cy, x = 31.0, W - 96.0
    cw = o.text_w(chapter, "body", 23)
    o.text((x, cy), chapter, "body", 23, color, anchor="rm")
    o.text((x - cw - 16, cy), "·", "body", 24, GOLD, anchor="mm")
    lw = o.text_w(latin, "latin", 20)
    o.text((x - cw - 34, cy), latin, "latin", 20, color, anchor="rm")
    rule_x = x - cw - 34 - lw - 16
    o.line([(rule_x, cy - 11), (rule_x, cy + 11)], GOLD, 1.6)
    title_right = rule_x - 14
    o.text((title_right, cy), title, "body", 27, color, anchor="rm")
    hx = title_right - o.text_w(title, "body", 27) - 17      # 左侧金色六爻徽记
    o.hexagon(hx, cy, 8.5, fill=GOLD)
    o.hexagon(hx, cy, 4.0, fill=(26, 26, 36, 255))


def draw_folio(o: Overlay, number: int, recto: bool = True, color=(24, 24, 32, 255)):
    """页码：地脚白带（y 2048..2150px）外侧；recto=True 为奇数页/右页，页码靠右。"""
    x = W - 96.0 if recto else 96.0
    cy = 2099.0
    s = f"{number:03d}"
    anchor = "rm" if recto else "lm"
    o.text((x, cy), s, "number", 34, color, anchor=anchor)
    tw = o.text_w(s, "number", 34)
    hx = x - tw - 16 if recto else x + tw + 16
    o.hexagon(hx, cy, 6.5, fill=GOLD)


# ===========================================================================
# (c) 决斗专用 UI — 卡牌名牌 / LP 计分徽章
# ===========================================================================
def draw_card_plate(o: Overlay, x=118.0, y=1868.0, w=528.0, h=150.0,
                    name="六臂机神", latin="HEXARCH", atk=2400, defence=1800):
    """卡牌名牌条：上行「六角徽记 + 卡名 + 拉丁名」，下行右对齐「ATK 2400 / DEF 1800」。
    深蓝→靛紫渐变底 + 金色双线框，呼应游戏王式卡框气质而不复刻任何既有卡框/商标。"""
    o.rrect((x - 2, y, w + 8, h + 10), 24, fill=(0, 0, 0, 100))            # 落影
    o.grad_rrect((x, y, w, h), 20, (12, 22, 48), (27, 42, 88), outline=GOLD, width=3.2)
    o.rrect((x + 7, y + 7, w - 14, h - 14), 14, outline=(244, 196, 84, 120), width=1.2)
    ex, ey = x + 46, y + 41
    o.hexagon(ex, ey, 17, fill=GOLD)
    o.hexagon(ex, ey, 11.5, fill=(14, 24, 54, 255))
    o.hexagon(ex, ey, 4.2, fill=GOLD)
    o.text((x + 76, y + 41), name, "body", 46, (255, 248, 232, 255), anchor="lm")
    o.text((x + 76 + o.text_w(name, "body", 46) + 14, y + 42), latin, "latin", 34,
           (255, 215, 106, 255), anchor="lm")
    o.line([(x + 26, y + 77), (x + w - 26, y + 77)], (244, 196, 84, 125), 1.4)
    parts = [("ATK", "body", 28, (255, 146, 116, 255)), (str(atk), "number", 45, (255, 250, 240, 255)),
             ("/", "body", 27, (244, 196, 84, 255)), ("DEF", "body", 28, (112, 216, 255, 255)),
             (str(defence), "number", 45, (255, 250, 240, 255))]
    gaps = [9, 13, 13, 9]
    total = sum(o.text_w(t, a, s) for t, a, s, _ in parts) + sum(gaps)
    cx, cy = x + w - 26 - total, y + 112
    for i, (t, a, s, c) in enumerate(parts):
        o.text((cx, cy), t, a, s, c, anchor="lm")
        cx += o.text_w(t, a, s) + (gaps[i] if i < len(gaps) else 0)


def draw_lp_badge(o: Overlay, x=900.0, y=1868.0, w=514.0, h=150.0, old=4000, new=2900):
    """LP 计分徽章：金色 LP · 旧值(灰白+红划除) → 金色箭头 · 新值(热红描边大字)。
    深紫→暗红渐变底，红霓虹描边，用于「4000 → 2900」受击瞬间。"""
    o.rrect((x - 2, y, w + 8, h + 10), 28, fill=(0, 0, 0, 100))
    o.grad_rrect((x, y, w, h), 24, (46, 18, 66), (94, 14, 38), outline=(255, 77, 109, 255), width=3.4)
    o.line([(x + 28, y + 6), (x + w - 28, y + 6)], (255, 255, 255, 45), 1.5)
    pad, arr, new_size = 24.0, 36.0, 86.0
    g1, g2, g3 = 16.0, 14.0, 14.0
    while True:
        wl = o.text_w("LP", "number", 50)
        wo = o.text_w(str(old), "number", 48)
        wn = o.text_w(str(new), "number", new_size)
        total = wl + g1 + wo + g2 + arr + g3 + wn
        if total <= w - 2 * pad or new_size <= 62:
            break
        new_size -= 2
    cx, cy = x + (w - total) / 2, y + h / 2
    o.text((cx, cy + 1), "LP", "number", 50, (255, 212, 71, 255), anchor="lm")
    ox = cx + wl + g1
    o.text((ox, cy + 1), str(old), "number", 48, (226, 208, 220, 255), anchor="lm")
    o.line([(ox - 6, cy + 2), (ox + wo + 6, cy + 2)], (255, 66, 102, 255), 5.0)   # 划除旧 LP
    ax = ox + wo + g2 + 4
    o.line([(ax, cy + 1), (ax + arr - 10, cy + 1)], (255, 212, 71, 255), 5.5)     # 金色伤害箭头
    o.d.polygon([((ax + arr) * S, (cy + 1) * S), ((ax + arr - 14) * S, (cy - 9) * S),
                 ((ax + arr - 14) * S, (cy + 11) * S)], fill=(255, 212, 71, 255))
    o.text((ax + arr + g3, cy + 2), str(new), "number", new_size, (255, 244, 236, 255), anchor="lm",
           stroke=2.0, stroke_fill=(255, 48, 86, 255))


# ===========================================================================
# (b) 原画入框 + 自检样例装配
# ===========================================================================
# 在 1024x1536 源画空白气泡中实测的椭圆中心与竖排文案（自右向左分列）。
# (u, v) = 源画像素；size/pitch/gap 为 B6 成品页像素。
PILOT_BUBBLES = [
    dict(uv=(889, 85), cols=["快看上", "面！"], size=40, pitch=42, gap=46),
    dict(uv=(527, 464), cols=["来了！"], size=37, pitch=39, gap=44),
    dict(uv=(851, 1078), cols=["听到了", "……卡", "牌在呼", "唤我！"], size=46, pitch=47, gap=51),
]


def place_art(src: Path):
    """白纸 1512x2150；原画居中 cover 入 112x168mm 的 2:3 画框（比例一致，实际不裁切）。"""
    base = Image.new("RGB", (W, H), (255, 255, 255))
    art = Image.open(src).convert("RGB")
    if art.size != (1024, 1536):
        raise SystemExit(f"pilot source must be 1024x1536, got {art.size}: {src}")
    x, y, w, h = ART_BOX
    box = (round(x), round(y), round(w), round(h))
    fitted = ImageOps.fit(art, (box[2], box[3]), method=Image.Resampling.LANCZOS, centering=(0.5, 0.5))
    fitted = fitted.filter(ImageFilter.UnsharpMask(radius=1.1, percent=45, threshold=3))
    base.paste(fitted, (box[0], box[1]))
    return base, box


def render_bytes(src: Path = DEFAULT_SRC) -> bytes:
    base, box = place_art(src)
    o = Overlay()
    k = box[2] / 1024.0
    for b in PILOT_BUBBLES:
        center = (box[0] + b["uv"][0] * k, box[1] + b["uv"][1] * k)
        draw_vertical(o, b["cols"], center, size=b["size"], pitch=b["pitch"], gap=b["gap"])
    draw_running_head(o)
    draw_folio(o, 1, recto=True)
    draw_card_plate(o)
    draw_lp_badge(o)
    page = o.composite_onto(base)
    buf = io.BytesIO()
    page.save(buf, "JPEG", quality=94, subsampling=0, dpi=(DPI, DPI), optimize=True)
    return buf.getvalue()


def main() -> None:
    ap = argparse.ArgumentParser(description="《变爻》B6 决斗漫画字艺/UI 最小自检渲染器")
    ap.add_argument("--src", type=Path, default=DEFAULT_SRC, help="1024x1536 空白气泡整页原画")
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT, help="输出 JPEG（默认 out/selftest.jpg）")
    ap.add_argument("--emit-stdout", action="store_true",
                    help="只把 JPEG 以 base64 打到 stdout，由 tools/render_duel_pilot.ps1 安全落盘（避免 Python 直写被 EFS 加密）")
    a = ap.parse_args()
    data = render_bytes(a.src)
    if a.emit_stdout:
        sys.stdout.write(base64.b64encode(data).decode("ascii"))
        return
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_bytes(data)
    print(f"selftest page -> {a.out} | 1512x2150 | {len(data)} bytes (direct Python write; prefer render_duel_pilot.ps1)")


if __name__ == "__main__":
    main()

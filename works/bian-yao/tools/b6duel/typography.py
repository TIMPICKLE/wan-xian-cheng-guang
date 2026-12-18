"""CJK typography: vertical (tategaki) layout, kinsoku, balloon auto-wrap,
free text and display lettering (titles / SFX).

Coordinate conventions
----------------------
* All functions here work in **canvas pixels** (top-left origin, y down).
* ``vertical=True`` columns run right-to-left, glyphs top-to-bottom.
* Punctuation uses the font's vertical presentation forms (U+FE10..U+FE44
  etc.); when a display font lacks them the engine falls back to shifting or
  rotating the base glyph.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Set, Tuple

from PIL import Image, ImageDraw, ImageFilter

from .fonts import get_cmap, get_font, has_glyph
from .util import alpha_paste, alpha_paste_center, color_rgba, gradient_stops

# --------------------------------------------------------------------------
# punctuation tables
# --------------------------------------------------------------------------
# horizontal/ASCII form -> vertical presentation form
VERT_MAP: Dict[str, str] = {
    "、": "︑", "。": "︒", "，": "︐", "．": "︒", "：": "︓", "；": "︔",
    "！": "︕", "？": "︖", "…": "︙", "—": "︱", "–": "︲",
    "（": "︵", "）": "︶", "｛": "︷", "｝": "︸", "〔": "︹", "〕": "︺",
    "【": "︻", "】": "︼", "《": "︽", "》": "︾", "〈": "︿", "〉": "﹀",
    "「": "﹁", "」": "﹂", "『": "﹃", "』": "﹄",
    "(": "︵", ")": "︶", "[": "︹", "]": "︺", "{": "︷", "}": "︸",
}
# glyphs that should be rotated 90° clockwise when set vertically
ROTATE_GLYPHS: Set[str] = set("ー～~-—–―−")
# manual fallbacks for fonts lacking vertical presentation forms
FALLBACK_SHIFT: Dict[str, Tuple[float, float]] = {
    "、": (0.26, -0.26), "。": (0.26, -0.26), "，": (0.26, -0.26), "．": (0.26, -0.26),
}
FALLBACK_ROTATE: Set[str] = set("：；…")
FALLBACK_UP: Set[str] = set("！？")

# kinsoku (禁则): may not start a line / may not end a line.
# NOTE: ellipsis / dashes are deliberately allowed at line start (common in
# manga balloons, e.g. a column opening with "……"); closing brackets and
# sentence punctuation are kept out of line starts, opening brackets out of line ends.
NO_LINE_START: Set[str] = set("、。，．,.：；:;！？!?）)］]｝}」』】〕〉》〙〗〟")
NO_LINE_END: Set[str] = set("（(［[｛{「『【〔〈《〘〖〝")
HANG_PUNCT: Set[str] = set("、。，．,.")
SMALL_KANA: Set[str] = set("ぁぃぅぇぉっゃゅょゎァィゥェォッャュョヮヵヶー")


class TextOverflowError(Exception):
    pass


# --------------------------------------------------------------------------
# atoms
# --------------------------------------------------------------------------
@dataclass
class Atom:
    kind: str            # char | break | space | latin | tcy
    text: str
    adv_em: float = 1.0
    no_start: bool = False
    no_end: bool = False
    hang: bool = False
    width_em: float = 0.0


def _is_ascii_alnum(ch: str) -> bool:
    return ch.isascii() and ch.isalnum()


def parse_atoms(text: str, font, size_px: float, vertical: bool, tcy: bool = True,
                strict_jp: bool = False) -> List[Atom]:
    no_start = set(NO_LINE_START)
    if strict_jp:
        no_start |= SMALL_KANA
    atoms: List[Atom] = []
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        if ch == "\r":
            i += 1
            continue
        if ch == "\n":
            atoms.append(Atom("break", "\n", 0.0))
            i += 1
            continue
        if ch == "\u3000":
            atoms.append(Atom("space", ch, 1.0))
            i += 1
            continue
        if ch in " \t":
            atoms.append(Atom("space", " ", 0.5))
            i += 1
            continue
        if _is_ascii_alnum(ch):
            j = i
            while j < n and _is_ascii_alnum(text[j]):
                j += 1
            run = text[i:j]
            i = j
            if vertical and tcy and run.isdigit() and len(run) <= 2:
                atoms.append(Atom("tcy", run, 1.0, width_em=font.getlength(run) / size_px))
            else:
                w = font.getlength(run) / size_px
                atoms.append(Atom("latin", run, w + (0.08 if vertical else 0.0), width_em=w))
            continue
        atoms.append(Atom(
            "char", ch, 1.0,
            no_start=ch in no_start,
            no_end=ch in NO_LINE_END,
            hang=ch in HANG_PUNCT,
        ))
        i += 1
    return atoms


# --------------------------------------------------------------------------
# regions
# --------------------------------------------------------------------------
@dataclass
class EllipseRegion:
    cx: float
    cy: float
    rx: float
    ry: float


@dataclass
class RectRegion:
    x0: float
    y0: float
    x1: float
    y1: float


@dataclass
class TextFit:
    placements: List[dict]
    font: object
    font_alias: str
    size_px: float
    direction: str
    font_name: str = ""


# --------------------------------------------------------------------------
# line filling with kinsoku + hanging punctuation
# --------------------------------------------------------------------------
def _fill_lines(atoms: List[Atom], caps: Sequence[float], size_px: float,
                hanging: bool = True, max_hang: float = 0.38):
    i, n = 0, len(atoms)
    lines: List[list] = []
    ncaps = len(caps)
    for ci in range(ncaps):
        if i >= n:
            break
        cap = caps[ci]
        if atoms[i].kind == "break":
            i += 1
            lines.append([])
            continue
        col: list = []
        used = 0.0
        while i < n:
            a = atoms[i]
            if a.kind == "break":
                i += 1
                break
            if a.kind == "space" and not col:
                i += 1
                continue
            adv = a.adv_em * size_px
            if used + adv <= cap + 0.01:
                col.append((a, used))
                used += adv
                i += 1
                continue
            if hanging and a.kind == "char" and a.hang and col:
                over = used + adv - cap
                if over <= max_hang * size_px + 0.01:
                    col.append((a, used))
                    used += adv
                    i += 1
                break
            break
        # opening brackets must not end a line -> push back to the next line
        while col and col[-1][0].no_end:
            a, _ = col.pop()
            i -= 1
            used -= a.adv_em * size_px
        # closing punctuation must not start the next line: carry preceding chars
        if i < n and atoms[i].kind not in ("break", "space") and atoms[i].no_start and col and ci < ncaps - 1:
            col_before, i_before, used_before = list(col), i, used
            guard = 0
            while col and guard < 4:
                a, _ = col.pop()
                i -= 1
                used -= a.adv_em * size_px
                guard += 1
                if not a.no_start:
                    break
            if not col and atoms[i_before].kind == "char":
                # pulling back would empty the line (e.g. a single "！" or "？" column):
                # keep the punctuation in this line instead of failing the whole layout
                col, i, used = col_before, i_before, used_before
        while col and col[-1][0].kind == "space":
            col.pop()
            i -= 1
        if not col:
            if i >= n:
                lines.append([])
                break
            if atoms[i].kind == "break":
                i += 1
                lines.append([])
                continue
            if atoms[i].kind == "space":
                i += 1
                lines.append([])
                continue
            return None
        lines.append(col)
    while i < n and atoms[i].kind in ("break", "space"):
        i += 1
    if i < n:
        return None
    while lines and not lines[-1]:
        lines.pop()
    return lines


def _placements_from_lines(lines: List[list], size_px: float, vertical: bool,
                           centers: Sequence[float], primary_center: float,
                           anchor: str = "center") -> List[dict]:
    out: List[dict] = []
    for line, cross in zip(lines, centers):
        if not line:
            continue
        last_atom, last_off = line[-1]
        used = last_off + last_atom.adv_em * size_px
        if anchor == "center":
            start = primary_center - used / 2.0
        elif anchor == "end":
            start = primary_center - used
        else:
            start = primary_center
        for a, off in line:
            mid = start + off + a.adv_em * size_px / 2.0
            if a.kind == "space":
                continue
            if vertical:
                if a.kind == "char":
                    out.append({"kind": "char", "ch": a.text, "x": cross, "y": mid, "size": size_px})
                elif a.kind == "latin":
                    out.append({"kind": "latin_v", "text": a.text, "x": cross, "y": mid,
                                "size": size_px, "width_px": a.width_em * size_px})
                elif a.kind == "tcy":
                    out.append({"kind": "tcy", "text": a.text, "x": cross, "y": mid, "size": size_px})
            else:
                if a.kind == "char":
                    out.append({"kind": "char", "ch": a.text, "x": mid, "y": cross, "size": size_px})
                elif a.kind in ("latin", "tcy"):
                    out.append({"kind": "latin_h", "text": a.text, "x": start + off, "y": cross, "size": size_px})
    return out


# --------------------------------------------------------------------------
# layout in ellipse / rect
# --------------------------------------------------------------------------
def layout_in_ellipse(text: str, font, size_px: float, region: EllipseRegion,
                      vertical: bool = True, line_spacing: float = 1.16,
                      hanging: bool = True, tcy: bool = True,
                      strict_jp: bool = False) -> Optional[List[dict]]:
    atoms = parse_atoms(text, font, size_px, vertical, tcy, strict_jp)
    if not atoms:
        return []
    if all(a.kind in ("break", "space") for a in atoms):
        return []
    pitch = size_px * line_spacing
    rx_eff = region.rx - 0.45 * size_px
    ry_eff = region.ry - 0.45 * size_px
    if rx_eff <= 0 or ry_eff <= 0:
        return None
    if vertical:
        span, cross_eff = rx_eff, ry_eff
        max_lines = max(1, int(2 * span / pitch) + 1)
    else:
        span, cross_eff = ry_eff, rx_eff
        max_lines = max(1, int(2 * span / pitch) + 1)
    for nlines in range(1, max_lines + 1):
        if vertical:
            offs = [((nlines - 1) / 2.0 - k) * pitch for k in range(nlines)]  # rightmost first
        else:
            offs = [(k - (nlines - 1) / 2.0) * pitch for k in range(nlines)]  # top first
        caps = []
        ok = True
        for off in offs:
            v = 1.0 - (off / span) ** 2
            if v <= 0:
                ok = False
                break
            cap = 2.0 * cross_eff * math.sqrt(v)
            if cap < size_px * 0.92:
                ok = False
                break
            caps.append(cap)
        if not ok:
            continue
        lines = _fill_lines(atoms, caps, size_px, hanging=hanging, max_hang=0.32)
        if lines is None:
            continue
        if len(lines) > nlines:
            continue
        if vertical:
            centers = [region.cx + off for off in offs[:len(lines)]]
            return _placements_from_lines(lines, size_px, True, centers, region.cy, "center")
        centers = [region.cy + off for off in offs[:len(lines)]]
        return _placements_from_lines(lines, size_px, False, centers, region.cx, "center")
    return None


def layout_in_rect(text: str, font, size_px: float, region: RectRegion,
                   vertical: bool = True, line_spacing: float = 1.16,
                   hanging: bool = True, tcy: bool = True,
                   valign: Optional[str] = None, align: Optional[str] = None,
                   strict_jp: bool = False, max_cols: Optional[int] = None) -> Optional[List[dict]]:
    atoms = parse_atoms(text, font, size_px, vertical, tcy, strict_jp)
    if not atoms or all(a.kind in ("break", "space") for a in atoms):
        return []
    pitch = size_px * line_spacing
    if vertical:
        width = region.x1 - region.x0
        need = width - size_px
        if need < -0.01:
            return None
        ncols = int(need / pitch + 1e-6) + 1
        if max_cols is not None:
            ncols = min(ncols, max_cols)
        if ncols < 1:
            return None
        caps = [region.y1 - region.y0] * ncols
        lines = _fill_lines(atoms, caps, size_px, hanging=hanging, max_hang=0.38)
        if lines is None:
            return None
        centers = [region.x1 - 0.5 * size_px - k * pitch for k in range(len(lines))]
        mode = valign or "top"
        if mode == "center":
            return _placements_from_lines(lines, size_px, True, centers, (region.y0 + region.y1) / 2.0, "center")
        if mode == "bottom":
            return _placements_from_lines(lines, size_px, True, centers, region.y1, "end")
        return _placements_from_lines(lines, size_px, True, centers, region.y0, "start")
    # horizontal
    height = region.y1 - region.y0
    need = height - size_px
    if need < -0.01:
        return None
    nrows = int(need / pitch + 1e-6) + 1
    if nrows < 1:
        return None
    caps = [region.x1 - region.x0] * nrows
    lines = _fill_lines(atoms, caps, size_px, hanging=hanging, max_hang=0.38)
    if lines is None:
        return None
    centers = [region.y0 + 0.5 * size_px + k * pitch for k in range(len(lines))]
    mode = align or "left"
    if mode == "center":
        return _placements_from_lines(lines, size_px, False, centers, (region.x0 + region.x1) / 2.0, "center")
    if mode == "right":
        return _placements_from_lines(lines, size_px, False, centers, region.x1, "end")
    return _placements_from_lines(lines, size_px, False, centers, region.x0, "start")


def fit_text_in_region(text: str, font_alias: str, max_px: float, min_px: float,
                       region, direction: str = "vertical", line_spacing: float = 1.16,
                       hanging: bool = True, tcy: bool = True, strict_jp: bool = False,
                       valign: Optional[str] = None, align: Optional[str] = None) -> Optional[TextFit]:
    """Find the largest font size in [min_px, max_px] for which ``text`` fits."""
    max_px = float(max_px)
    min_px = float(min(min_px, max_px))
    size = max_px
    vertical = direction != "horizontal"
    while size >= min_px - 0.01:
        px = max(1, int(round(size)))
        font = get_font(font_alias, px)
        if isinstance(region, EllipseRegion):
            placements = layout_in_ellipse(text, font, px, region, vertical, line_spacing, hanging, tcy, strict_jp)
        else:
            placements = layout_in_rect(text, font, px, region, vertical, line_spacing, hanging, tcy,
                                        valign=valign, align=align, strict_jp=strict_jp)
        if placements is not None:
            return TextFit(placements, font, font_alias, float(px), direction, font.getname()[0] if font.getname() else "")
        size -= max(1.0, max_px * 0.025)
    return None


# --------------------------------------------------------------------------
# free-flow text (no enclosing balloon)
# --------------------------------------------------------------------------
def layout_vertical_flow(text: str, font_alias: str, size_px: float, right_px: float, top_px: float,
                         max_height_px: Optional[float] = None, max_width_px: Optional[float] = None,
                         line_spacing: float = 1.16, hanging: bool = True, tcy: bool = True,
                         strict_jp: bool = False) -> Optional[List[dict]]:
    font = get_font(font_alias, size_px)
    atoms = parse_atoms(text, font, size_px, True, tcy, strict_jp)
    if not atoms or all(a.kind in ("break", "space") for a in atoms):
        return []
    pitch = size_px * line_spacing
    cap = max_height_px if max_height_px else 1e9
    if max_width_px:
        ncols = max(1, int((max_width_px - size_px) / pitch + 1e-6) + 1)
    else:
        ncols = max(8, sum(1 for a in atoms if a.kind == "break") + 1)
    lines = _fill_lines(atoms, [cap] * ncols, size_px, hanging=hanging, max_hang=0.38)
    if lines is None:
        return None
    centers = [right_px - 0.5 * size_px - k * pitch for k in range(len(lines))]
    return _placements_from_lines(lines, size_px, True, centers, top_px, "start")


def layout_horizontal_flow(text: str, font_alias: str, size_px: float, left_px: float, top_px: float,
                           width_px: float, line_spacing: float = 1.16, align: str = "left",
                           hanging: bool = True, strict_jp: bool = False) -> Optional[List[dict]]:
    font = get_font(font_alias, size_px)
    atoms = parse_atoms(text, font, size_px, False, False, strict_jp)
    if not atoms or all(a.kind in ("break", "space") for a in atoms):
        return []
    pitch = size_px * line_spacing
    nrows = max(8, sum(1 for a in atoms if a.kind == "break") + 2)
    lines = _fill_lines(atoms, [width_px] * nrows, size_px, hanging=hanging, max_hang=0.38)
    if lines is None:
        return None
    centers = [top_px + 0.5 * size_px + k * pitch for k in range(len(lines))]
    if align == "center":
        return _placements_from_lines(lines, size_px, False, centers, left_px + width_px / 2.0, "center")
    if align == "right":
        return _placements_from_lines(lines, size_px, False, centers, left_px + width_px, "end")
    return _placements_from_lines(lines, size_px, False, centers, left_px, "start")


# --------------------------------------------------------------------------
# drawing placed glyphs (vertical / horizontal)
# --------------------------------------------------------------------------
def _rotated_tile(text: str, font, size_px: float, fill, stroke_width: int = 0, stroke_fill=None,
                  angle_cw: float = 90.0) -> Image.Image:
    pad = int(size_px * 0.55 + stroke_width + 4)
    tw = int(font.getlength(text)) + 2 * pad + int(size_px * 0.2)
    th = int(size_px * 1.45) + 2 * pad
    tile = Image.new("RGBA", (max(tw, 4), max(th, 4)), (0, 0, 0, 0))
    d = ImageDraw.Draw(tile)
    d.text((tile.width / 2.0, tile.height / 2.0), text, font=font, fill=color_rgba(fill),
           anchor="mm", stroke_width=int(stroke_width), stroke_fill=color_rgba(stroke_fill) if stroke_fill else None)
    return tile.rotate(-angle_cw, resample=Image.Resampling.BICUBIC, expand=True)


def draw_placements(layer: Image.Image, placements: Sequence[dict], font, size_px: float,
                    font_alias: str, fill="#111111", stroke_width: int = 0, stroke_fill=None,
                    vertical: bool = True) -> None:
    d = ImageDraw.Draw(layer)
    fill_rgba = color_rgba(fill) if not isinstance(fill, tuple) else fill
    stroke_rgba = color_rgba(stroke_fill) if stroke_fill is not None and not isinstance(stroke_fill, tuple) else stroke_fill
    cmap = get_cmap(font_alias)
    for it in placements:
        kind = it["kind"]
        if kind == "char":
            ch = it["ch"]
            if not vertical:
                d.text((it["x"], it["y"]), ch, font=font, fill=fill_rgba, anchor="mm",
                       stroke_width=int(stroke_width), stroke_fill=stroke_rgba)
                continue
            mapped = VERT_MAP.get(ch)
            if mapped is not None and (cmap is None or ord(mapped) in cmap):
                d.text((it["x"], it["y"]), mapped, font=font, fill=fill_rgba, anchor="mm",
                       stroke_width=int(stroke_width), stroke_fill=stroke_rgba)
            elif ch in ROTATE_GLYPHS:
                tile = _rotated_tile(ch, font, size_px, fill_rgba, int(stroke_width), stroke_rgba, angle_cw=90)
                alpha_paste_center(layer, tile, it["x"], it["y"])
            elif ch in FALLBACK_SHIFT:
                dx, dy = FALLBACK_SHIFT[ch]
                d.text((it["x"] + dx * size_px, it["y"] + dy * size_px), ch, font=font, fill=fill_rgba, anchor="mm",
                       stroke_width=int(stroke_width), stroke_fill=stroke_rgba)
            elif ch in FALLBACK_ROTATE:
                tile = _rotated_tile(ch, font, size_px, fill_rgba, int(stroke_width), stroke_rgba, angle_cw=90)
                alpha_paste_center(layer, tile, it["x"], it["y"])
            elif ch in FALLBACK_UP:
                d.text((it["x"], it["y"] - 0.05 * size_px), ch, font=font, fill=fill_rgba, anchor="mm",
                       stroke_width=int(stroke_width), stroke_fill=stroke_rgba)
            elif ch in ("・", "·"):
                d.text((it["x"], it["y"]), "·", font=font, fill=fill_rgba, anchor="mm",
                       stroke_width=int(stroke_width), stroke_fill=stroke_rgba)
            else:
                d.text((it["x"], it["y"]), ch, font=font, fill=fill_rgba, anchor="mm",
                       stroke_width=int(stroke_width), stroke_fill=stroke_rgba)
        elif kind == "tcy":
            d.text((it["x"], it["y"]), it["text"], font=font, fill=fill_rgba, anchor="mm",
                   stroke_width=int(stroke_width), stroke_fill=stroke_rgba)
        elif kind == "latin_h":
            d.text((it["x"], it["y"] + 0.36 * size_px), it["text"], font=font, fill=fill_rgba, anchor="ls",
                   stroke_width=int(stroke_width), stroke_fill=stroke_rgba)
        elif kind == "latin_v":
            tile = _rotated_tile(it["text"], font, size_px, fill_rgba, int(stroke_width), stroke_rgba, angle_cw=90)
            alpha_paste_center(layer, tile, it["x"], it["y"])


# --------------------------------------------------------------------------
# simple tracked horizontal text (running heads, page numbers, obi copy)
# --------------------------------------------------------------------------
def measure_tracked(text: str, font_alias: str, size_px: float, tracking_em: float = 0.0) -> float:
    font = get_font(font_alias, size_px)
    total = 0.0
    for ch in text:
        w = font.getlength(" ") if ch in (" ", "\u3000") else font.getlength(ch)
        total += w + size_px * tracking_em
    if text:
        total -= size_px * tracking_em
    return total


def draw_tracked_text(layer: Image.Image, text: str, font_alias: str, size_px: float,
                      x_px: float, y_center_px: float, color="#111111", tracking_em: float = 0.0,
                      align: str = "left", stroke_width: int = 0, stroke_fill=None,
                      opacity: float = 1.0) -> float:
    font = get_font(font_alias, size_px)
    total = measure_tracked(text, font_alias, size_px, tracking_em)
    if align == "center":
        pen = x_px - total / 2.0
    elif align == "right":
        pen = x_px - total
    else:
        pen = x_px
    rgba = color_rgba(color, opacity)
    srgba = color_rgba(stroke_fill, opacity) if stroke_fill else None
    d = ImageDraw.Draw(layer)
    baseline = y_center_px + 0.35 * size_px
    for ch in text:
        w = font.getlength(" ") if ch in (" ", "\u3000") else font.getlength(ch)
        if ch not in (" ", "\u3000"):
            d.text((pen, baseline), ch, font=font, fill=rgba, anchor="ls",
                   stroke_width=int(stroke_width), stroke_fill=srgba)
        pen += w + size_px * tracking_em
    return total


# --------------------------------------------------------------------------
# display lettering (titles, SFX): gradient fill, outline, shadow, wave, jitter
# --------------------------------------------------------------------------
def _fill_layer(mask: Image.Image, dim: int, fill, gradient) -> Image.Image:
    if gradient:
        colors = gradient.get("colors") or ["#ffffff", "#bbbbbb"]
        direction = gradient.get("direction", "vertical")
        rgbs = gradient_stops(colors, dim)
        strip = Image.new("RGB", (1, dim))
        strip.putdata([rgbs[i] for i in range(dim)])
        if direction == "horizontal":
            grad = strip.transpose(Image.Transpose.ROTATE_90).resize((dim, dim), Image.Resampling.NEAREST)
        else:
            grad = strip.resize((dim, dim), Image.Resampling.NEAREST)
        out = grad.convert("RGBA")
        out.putalpha(mask)
        return out
    rgba = color_rgba(fill)
    out = Image.new("RGBA", (dim, dim), (rgba[0], rgba[1], rgba[2], 0))
    alpha = mask.point(lambda v: int(v * rgba[3] / 255))
    out.putalpha(alpha)
    return out


def render_glyph_tile(ch: str, font, size_px: float, fill="#111111", gradient=None,
                      outline_px: float = 0.0, outline_color="#111111",
                      shadow: Optional[dict] = None, angle_cw: float = 0.0,
                      shadow_px: Optional[dict] = None,
                      outer_outline_px: float = 0.0, outer_outline_color="#ffffff") -> Image.Image:
    """Render one display glyph with optional gradient fill, (double) outline, shadow and rotation.

    ``outer_outline_px`` (b6duel extension) draws a second, wider stroke behind the
    regular outline so SFX / covers can use the classic white-outer + black-inner
    keyline (or the reverse) without halo artefacts.
    """
    sh = shadow_px or None
    sh_dx = float(sh.get("dx", 0.0)) if sh else 0.0
    sh_dy = float(sh.get("dy", 0.0)) if sh else 0.0
    sh_pad = int(max(abs(sh_dx), abs(sh_dy)) + (3 * float(sh.get("blur_px", 0.0)) if sh else 0) + 2)
    pad = int(size_px * 0.35 + max(outline_px, outer_outline_px) + sh_pad + 6)
    dim = int(size_px * 1.5) + 2 * pad
    dim = max(dim, 8)
    center = dim / 2.0
    mask = Image.new("L", (dim, dim), 0)
    ImageDraw.Draw(mask).text((center, center), ch, font=font, fill=255, anchor="mm")
    if mask.getbbox() is None:
        return Image.new("RGBA", (1, 1), (0, 0, 0, 0))
    sw = int(round(outline_px))
    osw = int(round(outer_outline_px))
    if sw > 0:
        stroke_mask = Image.new("L", (dim, dim), 0)
        ImageDraw.Draw(stroke_mask).text((center, center), ch, font=font, fill=255,
                                         stroke_width=sw, stroke_fill=255, anchor="mm")
    else:
        stroke_mask = mask
    if osw > sw:
        outer_mask = Image.new("L", (dim, dim), 0)
        ImageDraw.Draw(outer_mask).text((center, center), ch, font=font, fill=255,
                                        stroke_width=osw, stroke_fill=255, anchor="mm")
    else:
        outer_mask = stroke_mask
    out = Image.new("RGBA", (dim, dim), (0, 0, 0, 0))
    if sh:
        shifted = Image.new("L", (dim, dim), 0)
        shifted.paste(outer_mask, (int(round(sh_dx)), int(round(sh_dy))))
        blur = float(sh.get("blur_px", 0.0))
        if blur > 0:
            shifted = shifted.filter(ImageFilter.GaussianBlur(blur))
        op = float(sh.get("opacity", 0.6))
        shifted = shifted.point(lambda v: int(v * op))
        sc = color_rgba(sh.get("color", "#000000"))
        shadow_layer = Image.new("RGBA", (dim, dim), (sc[0], sc[1], sc[2], 0))
        shadow_layer.putalpha(shifted)
        out.alpha_composite(shadow_layer)
    if osw > sw:
        oc2 = color_rgba(outer_outline_color)
        outer_layer = Image.new("RGBA", (dim, dim), (oc2[0], oc2[1], oc2[2], 0))
        outer_layer.putalpha(outer_mask)
        out.alpha_composite(outer_layer)
    if sw > 0:
        oc = color_rgba(outline_color)
        outline_layer = Image.new("RGBA", (dim, dim), (oc[0], oc[1], oc[2], 0))
        outline_layer.putalpha(stroke_mask)
        out.alpha_composite(outline_layer)
    out.alpha_composite(_fill_layer(mask, dim, fill, gradient))
    if angle_cw:
        out = out.rotate(-angle_cw, resample=Image.Resampling.BICUBIC, expand=True)
    return out


def render_display_text(layer: Image.Image, spec: dict, ctx, rng=None) -> Tuple[float, float, float, float]:
    """Draw vertical/horizontal display lettering centred on (cx_mm, cy_mm).

    Returns the nominal bounding box (x0, y0, x1, y1) in canvas pixels.
    """
    text = str(spec.get("text", ""))
    if not text:
        return (0.0, 0.0, 0.0, 0.0)
    alias = spec.get("font", "serif-heavy")
    size_px = ctx.mm_px(float(spec.get("size_mm", 10.0)))
    direction = spec.get("direction", "vertical")
    vertical = direction != "horizontal"
    spacing = float(spec.get("spacing_em", 0.02))
    tracking = float(spec.get("tracking_em", 0.0))
    angle = float(spec.get("rotation", 0.0))
    cx, cy = ctx.to_px(float(spec["cx_mm"]), float(spec["cy_mm"]))
    fill = spec.get("fill", "#111111")
    gradient = spec.get("gradient")
    if isinstance(gradient, (list, tuple)):
        gradient = {"colors": list(gradient)}
    outline = spec.get("outline")
    if outline is None and float(spec.get("outline_mm", 0) or 0) > 0:
        outline = {"width_mm": spec.get("outline_mm"), "color": spec.get("outline_color", "#111111")}
    outline_px = ctx.mm_px(float(outline.get("width_mm", 0.0))) if outline else 0.0
    outline_color = outline.get("color", "#111111") if outline else "#111111"
    # b6duel: optional second, wider outline behind the first (white keyline / black rim …)
    outer = spec.get("outline_outer")
    outer_px = ctx.mm_px(float(outer.get("width_mm", 0.0))) if outer else 0.0
    outer_color = outer.get("color", "#ffffff") if outer else "#ffffff"
    shadow = spec.get("shadow")
    shadow_px = None
    if shadow:
        shadow_px = {
            "dx": ctx.mm_px(float(shadow.get("dx_mm", 0.5))),
            "dy": ctx.mm_px(float(shadow.get("dy_mm", 0.5))),
            "blur_px": ctx.mm_px(float(shadow.get("blur_mm", 0.0))),
            "color": shadow.get("color", "#000000"),
            "opacity": float(shadow.get("opacity", 0.6)),
        }
    wave = spec.get("wave")
    jitter = spec.get("jitter") or {}
    rng = random.Random(spec.get("seed", 20261217)) if rng is None else rng
    opacity = float(spec.get("opacity", 1.0))
    fill_rgba = color_rgba(fill, opacity)
    if gradient:
        gradient = dict(gradient)
    chars = list(text)
    n = len(chars)
    font = get_font(alias, size_px)

    # relative positions (before whole-block rotation)
    rel: List[Tuple[float, float, float]] = []  # x, y, base rotation
    if vertical:
        pitch = size_px * (1.0 + spacing + tracking)
        for i in range(n):
            rel.append((0.0, (i - (n - 1) / 2.0) * pitch, 0.0))
        block_w = size_px
        block_h = (n - 1) * pitch + size_px
        s_list = [i * pitch for i in range(n)]
    else:
        centers = []
        cursor = 0.0
        for ch in chars:
            w = 0.5 * size_px if ch.isspace() else max(font.getlength(ch), size_px * 0.3)
            adv = w + size_px * (tracking + spacing)
            centers.append((cursor + w / 2.0, w))
            cursor += adv
        total = cursor - size_px * (tracking + spacing) if chars else 0.0
        for c, _w in centers:
            rel.append((c - total / 2.0, 0.0, 0.0))
        block_w = total
        block_h = size_px
        s_list = [c - total / 2.0 + total / 2.0 for c, _ in centers]

    # wave displacement
    if wave:
        A = ctx.mm_px(float(wave.get("amplitude_mm", 1.0)))
        lam = max(1e-3, ctx.mm_px(float(wave.get("wavelength_mm", 12.0))))
        ph = math.radians(float(wave.get("phase_deg", 0.0)))
        tilt = float(wave.get("tilt", 1.0))
        k = 2.0 * math.pi / lam
        new_rel = []
        for (x, y, rot), s in zip(rel, s_list):
            if vertical:
                off = A * math.sin(k * s + ph)
                slope = A * k * math.cos(k * s + ph)
                new_rel.append((x + off, y, rot + math.degrees(math.atan(slope)) * tilt))
            else:
                off = A * math.sin(k * s + ph)
                slope = A * k * math.cos(k * s + ph)
                new_rel.append((x, y + off, rot + math.degrees(math.atan(slope)) * tilt))
        rel = new_rel

    # whole-block rotation about centre (clockwise degrees in screen coords)
    th = math.radians(angle)
    cos_t, sin_t = math.cos(th), math.sin(th)

    drawn = 0
    for ch, (x, y, rot) in zip(chars, rel):
        scale = 1.0 + rng.uniform(-1.0, 1.0) * float(jitter.get("scale", 0.0))
        rot_j = rng.uniform(-1.0, 1.0) * float(jitter.get("rotation_deg", 0.0))
        jx = rng.uniform(-1.0, 1.0) * ctx.mm_px(float(jitter.get("offset_mm", 0.0)))
        jy = rng.uniform(-1.0, 1.0) * ctx.mm_px(float(jitter.get("offset_mm", 0.0)))
        if ch.isspace():
            continue
        xr = x * cos_t - y * sin_t
        yr = x * sin_t + y * cos_t
        cangle = angle + rot + rot_j + (90.0 if (vertical and ch.isascii()) else 0.0)
        fnt = get_font(alias, size_px * scale)
        tile = render_glyph_tile(ch, fnt, size_px * scale, fill=fill_rgba, gradient=gradient,
                                 outline_px=outline_px * (1.0 if scale <= 1.0 else scale), outline_color=outline_color,
                                 shadow_px=shadow_px, angle_cw=cangle,
                                 outer_outline_px=outer_px * (1.0 if scale <= 1.0 else scale),
                                 outer_outline_color=outer_color)
        alpha_paste_center(layer, tile, cx + xr + jx, cy + yr + jy)
        drawn += 1
    # nominal bounds (with rotation, outline and shadow allowance)
    hw = block_w / 2.0 + max(outline_px, outer_px) + (abs(shadow_px["dx"]) if shadow_px else 0) + 2
    hh = block_h / 2.0 + max(outline_px, outer_px) + (abs(shadow_px["dy"]) if shadow_px else 0) + 2
    corners = [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)]
    xs = [cx + px * cos_t - py * sin_t for px, py in corners]
    ys = [cy + px * sin_t + py * cos_t for px, py in corners]
    return (min(xs), min(ys), max(xs), max(ys))

"""Font registry for the B6 manga engine.

All fonts are resolved from the local Windows font directory (override with the
``MANGATOOL_FONT_DIR`` environment variable).  Body fonts are Source Han
Serif/Sans (OFL) which carry the full CJK vertical presentation forms; display
fonts (STXingkai, STKaiti, FZShuTi, ...) are used for titles and SFX and fall
back to rotated / shifted glyph placement where vertical forms are missing.
"""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Dict, Optional, Set, Tuple

from PIL import ImageFont

# alias -> (filename, ttc index)
_REGISTRY: Dict[str, Tuple[str, int]] = {
    # --- Source Han Serif (思源宋体) : full vertical punctuation coverage
    "serif": ("SourceHanSerifSC-Regular.otf", 0),
    "serif-medium": ("SourceHanSerifSC-Medium.otf", 0),
    "serif-semibold": ("SourceHanSerifSC-SemiBold.otf", 0),
    "serif-bold": ("SourceHanSerifSC-Bold.otf", 0),
    "serif-heavy": ("SourceHanSerifSC-Heavy.otf", 0),
    "serif-light": ("SourceHanSerifSC-Light.otf", 0),
    # --- Source Han Sans (思源黑体)
    "sans": ("SourceHanSansCN-Regular.otf", 0),
    "sans-medium": ("SourceHanSansCN-Medium.otf", 0),
    "sans-bold": ("SourceHanSansCN-Bold.otf", 0),
    "sans-heavy": ("SourceHanSansCN-Heavy.otf", 0),
    "sans-light": ("SourceHanSansCN-Light.otf", 0),
    "sans-extralight": ("SourceHanSansCN-ExtraLight.otf", 0),
    # --- Chinese display fonts
    "brush": ("STXINGKA.TTF", 0),      # 华文行楷
    "kai": ("STKAITI.TTF", 0),          # 华文楷体
    "shuti": ("FZSTK.TTF", 0),          # 方正舒体
    "yaoti": ("FZYTK.TTF", 0),          # 方正姚体
    "lishu": ("STLITI.TTF", 0),         # 华文隶书
    "hupo": ("STHUPO.TTF", 0),          # 华文琥珀 (inflated display, good for SFX)
    "song": ("STSONG.TTF", 0),          # 华文宋体
    "hei": ("simhei.ttf", 0),
    "zhongs": ("STZHONGS.TTF", 0),
    "xinwei": ("STXINWEI.TTF", 0),
    "caiyun": ("STCAIYUN.TTF", 0),
    "simsun": ("simsun.ttc", 0),
    "fangsong": ("simfang.ttf", 0),
    "kaiti": ("simkai.ttf", 0),
    "msyh": ("msyh.ttc", 0),
    "msyh-bold": ("msyhbd.ttc", 0),
    "deng": ("Deng.ttf", 0),
    "deng-bold": ("Dengb.ttf", 0),
    "alibaba": ("Alibaba-PuHuiTi-Regular.otf", 0),
    # --- Japanese
    "yu": ("YuGothR.ttc", 0),
    "yu-medium": ("YuGothM.ttc", 0),
    "yu-bold": ("YuGothB.ttc", 0),
    "yu-light": ("YuGothL.ttc", 0),
    "gothic": ("msgothic.ttc", 0),
    # --- Latin
    "latin": ("arial.ttf", 0),
    "latin-bold": ("arialbd.ttf", 0),
    "latin-italic": ("ariali.ttf", 0),
    "georgia": ("georgia.ttf", 0),
    "georgia-bold": ("georgiab.ttf", 0),
    "georgia-italic": ("georgiai.ttf", 0),
    "times-bold": ("timesbd.ttf", 0),
    "impact": ("impact.ttf", 0),
    "open": ("OpenSans-Regular.ttf", 0),
    "open-semibold": ("OpenSans-SemiBold.ttf", 0),
    "open-bold": ("OpenSans-Bold.ttf", 0),
    "open-light": ("OpenSans-Light.ttf", 0),
    "mono": ("consola.ttf", 0),
}

ALIASES = tuple(sorted(_REGISTRY))


class FontError(Exception):
    pass


def _font_dirs() -> list:
    dirs = []
    env = os.environ.get("MANGATOOL_FONT_DIR")
    if env:
        dirs.extend(p for p in env.split(os.pathsep) if p)
    win = os.environ.get("WINDIR")
    if win:
        dirs.append(os.path.join(win, "Fonts"))
    local = os.environ.get("LOCALAPPDATA")
    if local:
        dirs.append(os.path.join(local, "Microsoft", "Windows", "Fonts"))
    return dirs


@lru_cache(maxsize=None)
def font_path(alias: str) -> Tuple[str, int]:
    if alias in _REGISTRY:
        fname, idx = _REGISTRY[alias]
    elif os.path.isabs(alias) and os.path.exists(alias):
        return (alias, 0)
    else:
        raise FontError(f"unknown font alias '{alias}'. Available: {', '.join(ALIASES)}")
    for d in _font_dirs():
        p = os.path.join(d, fname)
        if os.path.exists(p):
            return (p, idx)
    raise FontError(f"font '{alias}' not found ({fname}) in {_font_dirs()}; set MANGATOOL_FONT_DIR")


@lru_cache(maxsize=512)
def get_font(alias: str, px: float) -> ImageFont.FreeTypeFont:
    path, idx = font_path(alias)
    px = int(max(1, round(px)))
    try:
        return ImageFont.truetype(path, px, index=idx)
    except Exception as exc:  # pragma: no cover - environment specific
        raise FontError(f"cannot load font '{alias}' from {path}: {exc}") from exc


@lru_cache(maxsize=None)
def get_cmap(alias: str) -> Optional[Set[int]]:
    """Return the set of code points supported by the font (None if unreadable)."""
    try:
        from fontTools.ttLib import TTFont
        path, idx = font_path(alias)
        tt = TTFont(path, fontNumber=idx, lazy=True)
        cmap = set(tt.getBestCmap().keys())
        tt.close()
        return cmap
    except Exception:
        return None


def has_glyph(alias: str, ch: str) -> bool:
    cmap = get_cmap(alias)
    if cmap is None:
        return True
    return ord(ch) in cmap

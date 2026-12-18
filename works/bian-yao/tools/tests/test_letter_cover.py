"""Regression tests for the colour cover lettering / binding draft (tools/letter_cover.py)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import letter_cover as lc  # noqa: E402

EXPECTED_COPY = (
    "「“没星的东西，留着干嘛？”"
    "“——留着。那是我写的。”"
    "2021年情人节，我注册了这个账号。"
    "五年，64个公开仓库：35个自己写的，29个fork来的。"
    "bug没修完，build忘了多少次，0颗星的仓库一大把。"
    "现在有个穿白衣服的神，要把它们统统删掉。"
    "行啊。那就按规矩来——"
    "你把牌亮出来。"
    "我把这五年，一张一张翻给你看。」"
)


def test_back_cover_copy_is_verbatim():
    assert "".join(text for _, text in lc.BACK_LINES) == EXPECTED_COPY
    rows, _ = lc.layout_back(36)
    assert "".join(r["text"] for r in rows) == EXPECTED_COPY     # only line breaks added, not one char changed
    assert all(r["text"][0] not in lc.NO_START for r in rows)  # no closing punctuation at line start
    assert all(len(r["text"]) > 0 for r in rows)


def test_back_layout_fits_safe_area():
    for bs in range(37, 32, -1):
        rows, _ = lc.layout_back(bs)
        height = sum(r["lh"] + r["gap"] for r in rows)
        if height + 1088 <= 1905:
            break
    assert height + 1088 <= 1905                  # ends inside raw-safe y≤1340 -> page≈1920
    assert max(r["font"].getlength(r["text"]) for r in rows) <= lc.BACK_MAXW
    assert len(rows) == 11                        # 9 original lines; two wrapped at punctuation
    assert lc.SPINE_PX == 59 and lc.SPREAD_W == 3083


def test_cover_outputs_specs_and_report():
    out = lc.BOOK / "out"
    if not (out / "front_A.png").exists():
        pytest.skip("run tools/letter_cover.ps1 first")
    expect = {"front_A.png": (1512, 2150), "front_A.jpg": (1512, 2150), "back.png": (1512, 2150),
              "back.jpg": (1512, 2150), "spread_A.png": (3083, 2150), "spread_A.jpg": (3083, 2150),
              "preview.jpg": (1024, 1536), "contact_sheet_cover.jpg": (1500, 1040)}
    for name, size in expect.items():
        with Image.open(out / name) as im:
            assert im.size == size and im.mode == "RGB", name
            if name != "contact_sheet_cover.jpg":
                assert round(im.info["dpi"][0]) == 300, name
    rep = json.loads((out / "cover_report.json").read_text(encoding="utf-8"))
    assert rep["spread"]["size"] == [3083, 2150] and rep["spine"]["estimate"]["mm"] == 5.0
    assert "".join(rep["back"]["copy_lines"]) == EXPECTED_COPY
    assert rep["back"]["text_bottom"] <= 1905 and rep["back"]["max_line_w"] <= 774
    x0, y0, x1, y1 = rep["front"]["title_ink_bbox"]
    assert 280 <= x0 < x1 <= 1232 and 45 <= y0 and y1 <= 360

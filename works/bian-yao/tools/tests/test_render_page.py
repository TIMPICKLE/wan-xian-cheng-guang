"""Regression tests for the configurable lettering/UI renderer (tools/render_page.py)."""
from __future__ import annotations

import io
import json
import sys
from pathlib import Path

import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import render_page as rp  # noqa: E402


def test_vertical_wrap_kinsoku_rules():
    cols = rp.wrap_vertical("一二三。四五六", 3)
    assert all(c[0] not in rp.CLOSING for c in cols)
    assert "".join(cols) == "一二三。四五六"
    cols2 = rp.wrap_vertical("一二「三四", 4)
    assert all(c[-1] not in rp.OPENING for c in cols2)
    assert "".join(cols2) == "一二「三四"
    cols3 = rp.wrap_vertical("听到了……卡牌在呼唤我！", 4)
    assert len(cols3) == 3 and all(len(c) <= 4 for c in cols3)


def test_colour_parser_and_errors():
    assert rp.rgba("#ff0000") == (255, 0, 0, 255)
    assert rp.rgba("#01020380") == (1, 2, 3, 128)
    with pytest.raises(rp.PageSpecError):
        rp.rgba("red-ish")
    with pytest.raises(rp.PageSpecError):
        rp.check_unit("mm", "bubbles[0]")


def test_text_overflow_raises_clear_error():
    o = rp.Overlay()
    with pytest.raises(rp.PageSpecError, match="cannot fit"):
        rp.fit_and_draw_vertical(o, "一二三四五六七八九十", None, (700, 600), 30, 30,
                                 size=40, min_size=38, where="bubbles[9](tiny)")


def test_full_render_png_and_meta(tmp_path):
    raw = Image.new("RGB", (1024, 1536), (225, 227, 232))
    raw.save(tmp_path / "raw.png")
    spec = {
        "page": 2, "raw": "raw.png", "unit": "raw", "out": "ignored.jpg",
        "header": {"text": "变爻　CHANGING LINES", "note": "第一话", "decor": "both"},
        "folio": {"show": True},
        "chapter_title": {"text": "变爻", "size": 42},
        "narration": [{"bbox": [40, 120, 300, 300], "text": "旁白测试：墨底白字，细金框。", "style": "black"}],
        "bubbles": [
            {"id": "b1", "cx": 330, "cy": 700, "rx": 110, "ry": 76, "text": "这里会自动缩小……", "size": 64, "min_size": 18},
            {"id": "b2", "cx": 660, "cy": 700, "rx": 120, "ry": 80, "shape": "torn", "text": "爆发！", "draw_bubble": True, "tail": {"to": [760, 800]}},
            {"id": "b3", "cx": 880, "cy": 950, "rx": 100, "ry": 70, "shape": "cloud", "text": "思考……", "columns": ["思考", "……"], "draw_bubble": True, "tail": {"to": [940, 1060]}},
        ],
        "bigtext": [{"text": "轰！！", "cx": 520, "cy": 1000, "size": 90, "font": "hei", "rotation": 8, "gradient": ["#FFF1A8", "#FF9D1F"], "shadow": True}],
        "sfx": [{"text": "咔", "cx": 760, "cy": 1180, "size": 80, "direction": "vertical"}],
        "ui": [
            {"type": "phase", "turn": 2, "phase": "主要阶段１"},
            {"type": "chain", "count": 2, "label": "效果发动", "card": "测试卡"},
            {"type": "chain", "kind": "activation", "label": "卡牌发动", "x": 1100, "y": 1790},
            {"type": "card_plate", "name": "测试机神", "latin": "TESTAX", "atk": 2000, "def": 1500},
            {"type": "lp", "who": "T", "old": 4000, "new": 3100, "delta": -900},
        ],
    }
    (tmp_path / "page.json").write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    out = tmp_path / "page.png"
    payload, out_res, info = rp.render_spec(tmp_path / "page.json", cli_out=out)
    assert out_res == out.resolve()
    assert payload[:8] == b"\x89PNG\r\n\x1a\n"
    with Image.open(io.BytesIO(payload)) as im:
        assert im.size == (1512, 2150) and im.mode == "RGB"
        assert round(im.info["dpi"][0]) == 300
    assert info["page"] == 2 and info["recto"] is False
    assert info["bubbles"][0] < 64 and len(info["ui"]) == 5
    assert not out.exists()          # render_spec only returns bytes; wrapper writes file


def test_spec_errors_are_clear(tmp_path):
    raw = Image.new("RGB", (1000, 1500), (255, 255, 255))
    raw.save(tmp_path / "raw.png")
    bad = {"raw": "raw.png", "bubbles": [{"id": "x", "cx": 1, "cy": 2, "rx": 3, "ry": 3, "text": "坏单位", "unit": "mm"}]}
    (tmp_path / "bad.json").write_text(json.dumps(bad, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(rp.PageSpecError, match="raw must be 1024x1536"):
        rp.render_spec(tmp_path / "bad.json", tmp_path / "o.png")
    raw2 = Image.new("RGB", (1024, 1536), (255, 255, 255))
    raw2.save(tmp_path / "raw.png")
    with pytest.raises(rp.PageSpecError, match=r"bubbles\[0\]\(x\)\.unit must be 'raw' or 'page'"):
        rp.render_spec(tmp_path / "bad.json", tmp_path / "o.png")

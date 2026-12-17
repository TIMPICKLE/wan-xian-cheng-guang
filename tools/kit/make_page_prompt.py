#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_page_prompt.py — 《万线成光》每页提示词装配器 (t7 kit v1.1 · 隐私修订版)

把一份结构化的页面 JSON（页号 / 格数 / 每格位置·景别·画面节拍 / 角色与猫姿态 / 气泡数量与所在格）
装配成一段可直接传给 generate_image 的英文提示词，并写出：
  - <out-dir>/page_NNN.txt   纯提示词（整段复制给 generate_image）
  - <out-dir>/page_NNN.md    人读版：生成参数 + 结构化清单 + 提示词 + 本页专属质检清单

冻结依据：manga/03_art/style_pilot.md v1.1（t3 定稿 + t7 隐私修订）§4.1–4.5。
主角正式定名：沈渡（英文 Shen Du，完全虚构角色名）；ANCHOR_SHENDU 开头身份句含虚构姓名，
其后全部外形锚点不变。姓名只用于提示词身份锚定，画面内仍禁止任何文字（含姓名）。
队长 t5 裁定：伙伴「络」正文内页只用线框织网版；花纹/水晶变体仅限彩封与宣发图。
本工具只写 --out-dir 下的文件，不修改 style_pilot.md 与既有图片资产。

只用 Python 标准库；已在 Python 3.12 验证。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

KIT_VERSION = "t7-kit-v1.1"
FROZEN_SOURCE = "manga/03_art/style_pilot.md v1.1 (t3 + t7 隐私修订) + t5 队长裁定"
KIT_DIR = Path(__file__).resolve().parent
ART_DIR = KIT_DIR.parent

# ---------------------------------------------------------------------------
# 冻结提示词块（与 style_pilot.md §4.1–4.5 逐字一致；tests 会逐字比对）
# ---------------------------------------------------------------------------

STYLE_BW_PAGE = (
    "Black-and-white Japanese seinen manga page, drawn with G-pen ink linework, "
    "fine cross-hatching, gray screentone and deep solid blacks, realistic young-adult "
    "proportions, expressive faces, cinematic lighting and atmosphere, high contrast "
    "monochrome, absolutely no color."
)

ANCHOR_SHENDU = (
    "a young Chinese man in his late twenties named Shen Du, a software developer, lean "
    "build, slightly slumped relaxed posture, messy short black hair with long uneven fringe "
    "falling over his forehead and one small cowlick, thin round wire-rimmed glasses, calm "
    "gentle dark eyes, a tiny mole below his left eye, oversized charcoal-black pullover "
    "hoodie with the sleeves pushed up to the forearms and two drawstrings hanging, straight "
    "dark loose trousers, plain white canvas sneakers, a thin woven thread bracelet tied "
    "around his left wrist with a tiny knot"
)

ANCHOR_LUO = (
    "a small magical origami paper crane spirit woven from light and thread, classic folded "
    "paper crane silhouette with folded neck and pointed beak, semi-translucent folded paper "
    "wings made of fine woven luminous threads with delicate lattice filigree, two tiny "
    "bright four-pointed star eyes, a brilliant four-pointed star glowing at the center of "
    "its chest, long glowing ribbon-like threads streaming from its tail and wingtips and "
    "unraveling into constellations, a small crown of three thread loops on its head, "
    "sparkling light dust"
)

ANCHOR_CAT = (
    "an orange tabby cat with a round face and clear mackerel stripes, soft fluffy fur"
)

# t5 队长裁定：内页只用线框织网版。附加在 ANCHOR_LUO 之后作为渲染约束（不改写锚点原文）。
LUO_BW_LOCK = (
    "In this black-and-white page Luo must appear strictly in the luminous wireframe-woven "
    "origami form: pure white glowing thread lattice, no floral patterns, no crystal or "
    "glass facets, no color."
)

MARGIN_CLAUSE = (
    "Leave a clean white outer margin of about 5% of the page height around the panel "
    "borders, and keep the bottom outer corner free of important details for the page number."
)

# ---------------------------------------------------------------------------
# 角色表
# ---------------------------------------------------------------------------

CAST = {
    "shendu": {
        "label": "Shen Du (the protagonist)",
        "cn": "沈渡",
        "prompt": ANCHOR_SHENDU,
        "aliases": ["shendu", "shen du", "shen-du", "shen_du", "沈渡"],
        "qa": [
            "沈渡（Shen Du）：蓬乱短黑发 + 长刘海 + 呆毛；细金属圆框眼镜；宽大深炭黑连帽衫（推袖、两根抽绳）；近景可见左眼下小痣、左腕亮色编织手绳；脸型/年龄与设定表一致，未变成另一人；画面内不得出现角色姓名文字、姓名牌或屏幕字样（零文字 QA 不变）。",
        ],
    },
    "luo": {
        "label": "Luo (the AI companion spirit)",
        "cn": "络",
        "prompt": ANCHOR_LUO,
        "lock": LUO_BW_LOCK,
        "aliases": ["luo", "小络", "小絡", "络", "絡", "crane", "paper crane", "织灵", "紙鶴", "纸鹤"],
        "qa": [
            "络（正文内页唯一版本 = 线框织网版发光折纸鹤）：折纸鹤剪影 + 纯白发光织网/线框翼 + 星形双眼 + 胸口四芒星核 + 丝带尾翼；不得出现花纹/樱花/水晶棱面/彩色/人形/机械关节。",
        ],
    },
    "cat": {
        "label": "Juzi the cat",
        "cn": "橘子",
        "prompt": ANCHOR_CAT,
        "aliases": ["cat", "juzi", "ju-zi", "橘子", "橘猫", "猫"],
        "qa": [
            "橘子（橘猫）：圆脸虎斑/鲭鱼纹清晰（黑白页呈浅灰虎斑属正常）；姿态与本页分镜一致；不变异成别种动物、不缺失。",
        ],
    },
}
ALIAS_TO_KEY = {}
for _key, _info in CAST.items():
    for _a in _info["aliases"]:
        ALIAS_TO_KEY.setdefault(_a.strip().casefold(), _key)

NUM_WORDS = {
    0: "zero", 1: "one", 2: "two", 3: "three", 4: "four", 5: "five",
    6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten",
}

TOP_KEYS = {"page", "title", "layout", "reading_note", "panels", "extra_constraints",
            "allow_numerals", "expected_bubble_total", "notes_zh"}
PANEL_KEYS = {"position", "shot", "beat", "cast", "bubble", "notes_zh"}
CAST_KEYS = {"who", "action"}
BUBBLE_KEYS = {"count", "position", "tail"}


class SpecError(Exception):
    """Raised when a page spec is invalid. Message may contain multiple bullet points."""


# ---------------------------------------------------------------------------
# 校验与规范化
# ---------------------------------------------------------------------------

def _err(errors, msg):
    errors.append(msg)


def _check_unknown(errors, obj, allowed, where):
    extra = sorted(set(obj) - allowed)
    if extra:
        _err(errors, f"{where}: unknown field(s) {extra}; allowed: {sorted(allowed)}")


def _req_str(errors, obj, key, where, allow_empty=False):
    val = obj.get(key)
    if not isinstance(val, str) or (not allow_empty and not val.strip()):
        _err(errors, f"{where}.{key}: required non-empty string")
        return ""
    return val.strip()


def _optional_str(errors, obj, key, where):
    if key not in obj or obj[key] is None:
        return ""
    val = obj[key]
    if not isinstance(val, str):
        _err(errors, f"{where}.{key}: must be a string")
        return ""
    return val.strip()


def _check_placeholders(errors, text, where):
    if "{{" in text or "}}" in text:
        _err(errors, f"{where}: unreplaced template placeholder '{{{{...}}}}' found")


def normalize_spec(spec):
    """Validate a raw dict and return a normalized dict. Collects all errors at once."""
    errors = []
    if not isinstance(spec, dict):
        raise SpecError("spec root must be a JSON object")
    _check_unknown(errors, spec, TOP_KEYS, "root")

    page = spec.get("page")
    if not isinstance(page, int) or isinstance(page, bool) or page < 1:
        _err(errors, "root.page: required integer >= 1")
        page = 0

    title = _optional_str(errors, spec, "title", "root")
    layout = _optional_str(errors, spec, "layout", "root")
    reading_note = _optional_str(errors, spec, "reading_note", "root")
    for val, key in ((title, "title"), (layout, "layout"), (reading_note, "reading_note")):
        _check_placeholders(errors, val, f"root.{key}")

    panels_raw = spec.get("panels")
    if not isinstance(panels_raw, list) or not (1 <= len(panels_raw) <= 6):
        _err(errors, "root.panels: required list of 1–6 panel objects (3–4 verified; 5–6 allowed with warning)")
        panels_raw = panels_raw if isinstance(panels_raw, list) else []
    if len(panels_raw) > 6:
        _err(errors, "root.panels: more than 6 panels is not supported by this kit")

    panels = []
    for idx, pr in enumerate(panels_raw, start=1):
        where = f"panels[{idx}]"
        if not isinstance(pr, dict):
            _err(errors, f"{where}: must be an object")
            continue
        _check_unknown(errors, pr, PANEL_KEYS, where)
        position = _req_str(errors, pr, "position", where)
        beat = _req_str(errors, pr, "beat", where)
        shot = _optional_str(errors, pr, "shot", where)
        for val, key in ((position, "position"), (beat, "beat"), (shot, "shot")):
            _check_placeholders(errors, val, f"{where}.{key}")

        # cast
        cast_norm = []
        cast_raw = pr.get("cast", [])
        if cast_raw is None:
            cast_raw = []
        if not isinstance(cast_raw, list):
            _err(errors, f"{where}.cast: must be a list")
            cast_raw = []
        seen = set()
        for cidx, cr in enumerate(cast_raw, start=1):
            cwhere = f"{where}.cast[{cidx}]"
            if isinstance(cr, str):
                who_raw, action = cr, ""
            elif isinstance(cr, dict):
                _check_unknown(errors, cr, CAST_KEYS, cwhere)
                who_raw = cr.get("who")
                action = cr.get("action", "")
                if not isinstance(who_raw, str) or not who_raw.strip():
                    _err(errors, f"{cwhere}.who: required string (shendu / luo / cat or alias)")
                    continue
                if not isinstance(action, str):
                    _err(errors, f"{cwhere}.action: must be a string")
                    action = ""
                action = action.strip()
            else:
                _err(errors, f"{cwhere}: must be a string or an object {{who, action}}")
                continue
            _check_placeholders(errors, action, cwhere)
            key = ALIAS_TO_KEY.get(who_raw.strip().casefold())
            if key is None:
                _err(errors, f"{cwhere}.who: unknown character '{who_raw}'. Use one of: shendu (沈渡), luo (络), cat (橘子)")
                continue
            if key in seen:
                _err(errors, f"{where}.cast: character '{key}' listed more than once in the same panel")
                continue
            seen.add(key)
            cast_norm.append({"key": key, "action": action})

        # bubble
        bubble = {"count": 0, "position": "", "tail": ""}
        braw = pr.get("bubble", 0)
        if braw is None:
            braw = 0
        if isinstance(braw, bool):
            _err(errors, f"{where}.bubble: must be an integer count or object {{count, position, tail}}")
        elif isinstance(braw, int):
            bubble["count"] = braw
        elif isinstance(braw, dict):
            _check_unknown(errors, braw, BUBBLE_KEYS, f"{where}.bubble")
            cnt = braw.get("count", 1)
            if not isinstance(cnt, int) or isinstance(cnt, bool):
                _err(errors, f"{where}.bubble.count: must be an integer")
                cnt = 0
            bubble["count"] = cnt
            bubble["position"] = _optional_str(errors, braw, "position", f"{where}.bubble")
            bubble["tail"] = _optional_str(errors, braw, "tail", f"{where}.bubble")
            _check_placeholders(errors, bubble["position"], f"{where}.bubble.position")
            _check_placeholders(errors, bubble["tail"], f"{where}.bubble.tail")
        else:
            _err(errors, f"{where}.bubble: must be an integer count or object {{count, position, tail}}")
        if not isinstance(bubble["count"], int) or bubble["count"] < 0 or bubble["count"] > 4:
            _err(errors, f"{where}.bubble.count: must be an integer between 0 and 4")
            bubble["count"] = 0

        panels.append({"index": idx, "position": position, "shot": shot, "beat": beat,
                       "cast": cast_norm, "bubble": bubble})

    # extra constraints
    extras = []
    eraw = spec.get("extra_constraints", [])
    if eraw is None:
        eraw = []
    if isinstance(eraw, str):
        eraw = [eraw]
    if not isinstance(eraw, list) or any(not isinstance(x, str) or not x.strip() for x in eraw):
        _err(errors, "root.extra_constraints: must be a list of non-empty strings")
    else:
        extras = [x.strip() for x in eraw]
        for i, x in enumerate(extras, start=1):
            _check_placeholders(errors, x, f"root.extra_constraints[{i}]")

    # numerals opt-in
    numerals = []
    nraw = spec.get("allow_numerals", [])
    if nraw is None:
        nraw = []
    if not isinstance(nraw, list) or any(not isinstance(x, str) for x in nraw):
        _err(errors, "root.allow_numerals: must be a list of digit strings, e.g. [\"24\", \"48\"]")
    else:
        for x in nraw:
            if not re.fullmatch(r"\d{1,3}", x):
                _err(errors, f"root.allow_numerals: '{x}' is not a 1–3 digit numeral")
            elif x not in numerals:
                numerals.append(x)

    # bubble total check
    total_bubbles = sum(p["bubble"]["count"] for p in panels)
    exp = spec.get("expected_bubble_total")
    if exp is not None:
        if not isinstance(exp, int) or isinstance(exp, bool) or exp < 0:
            _err(errors, "root.expected_bubble_total: must be a non-negative integer")
        elif exp != total_bubbles:
            _err(errors, f"root.expected_bubble_total={exp} but panels contain {total_bubbles} bubbles")

    notes_zh = _optional_str(errors, spec, "notes_zh", "root")
    for p in panels:
        _ = p.pop("notes_zh", None)

    if errors:
        raise SpecError("\n".join(f"- {e}" for e in errors))

    return {
        "page": page, "title": title, "layout": layout, "reading_note": reading_note,
        "panels": panels, "extra_constraints": extras, "allow_numerals": numerals,
        "total_bubbles": total_bubbles, "notes_zh": notes_zh,
    }


# ---------------------------------------------------------------------------
# 提示词装配
# ---------------------------------------------------------------------------

def _sentence(text):
    text = text.strip()
    if not text:
        return ""
    if text[-1] not in ".!?…。！？":
        text += "."
    return text


def _cap_first(text):
    return text[:1].upper() + text[1:] if text else text


def build_warnings(norm):
    warns = []
    n = len(norm["panels"])
    if n == 1:
        warns.append("单格整页（splash）未实测：请先出小样确认整页构图与边框。")
    if n >= 5:
        warns.append(f"本页 {n} 格：量产只验证过 3–4 格 / 页；5–6 格请务必先小样，必要时拆页。")
    if norm["total_bubbles"] > 4:
        warns.append(f"本页气泡总数 {norm['total_bubbles']}：已验证范围为每页 2–4 个，建议先小样并逐泡核对。")
    if norm["allow_numerals"]:
        warns.append("已开启数字许可（仅 " + "、".join(norm["allow_numerals"]) +
                     "）：出图后必须放大逐个核对数字字形与个数，其余任何文字/数字仍为零容忍。")
    return warns


def assemble_prompt(norm):
    """Return (prompt_text, details dict). norm must come from normalize_spec()."""
    panels = norm["panels"]
    n = len(panels)
    details = {"panels": [], "bubble_placements": []}

    # --- harness paragraph ---
    if n == 1:
        harness = ("One complete black-and-white Japanese seinen manga page, full page, "
                   "a single full-page splash panel with a thin black border and clean white outer gutter.")
    else:
        harness = ("One complete black-and-white Japanese seinen manga page, full page, "
                   f"{n} panels in an irregular dynamic layout with clean white gutters and thin black panel borders.")
        if norm["layout"]:
            harness += f" Layout: {_sentence(norm['layout'])}"
        harness += " Japanese manga reading order: right to left, top to bottom."
        if norm["reading_note"]:
            harness += f" {_sentence(norm['reading_note'])}"

    # --- panels ---
    panel_blocks = []
    cast_page = set()
    for p in panels:
        pos = p["position"]
        marker = " — first in reading order" if (p["index"] == 1 and n >= 2) else ""
        head = f"Panel {p['index']} ({pos}{marker}):"
        body = ""
        if p["shot"]:
            body = f"{_cap_first(_sentence(p['shot']))} "
        body += _sentence(p["beat"])
        cast_sentences = []
        for c in p["cast"]:
            info = CAST[c["key"]]
            cast_page.add(c["key"])
            s = f"{info['label']}: {info['prompt']}"
            if c["action"]:
                s += f", {_sentence(c['action'])[:-1]}"
            cast_sentences.append(s + ".")
            if c["key"] == "luo":
                cast_sentences.append(LUO_BW_LOCK)
        line = f"{head} {body}"
        if cast_sentences:
            line += " " + " ".join(cast_sentences)
        panel_blocks.append(line)
        details["panels"].append({
            "index": p["index"], "position": pos, "shot": p["shot"], "beat": p["beat"],
            "cast": [c["key"] for c in p["cast"]],
            "cast_actions": {c["key"]: c["action"] for c in p["cast"]},
            "bubble": p["bubble"],
        })

    # --- bubbles ---
    placements = []
    for p in panels:
        b = p["bubble"]
        if b["count"] > 0:
            placements.append({"panel": p["index"], **b})
    details["bubble_placements"] = placements
    total = norm["total_bubbles"]
    if total > 0:
        parts = []
        for pl in placements:
            c = pl["count"]
            word = NUM_WORDS.get(c, str(c))
            detail_bits = []
            if pl["position"]:
                detail_bits.append(f"located at the {pl['position'].rstrip('.')}")
            if pl["tail"]:
                tail = pl["tail"].strip().rstrip(".")
                if not tail.lower().startswith(("pointing", "aimed")):
                    tail = "pointing " + tail
                detail_bits.append(f"with its tail {tail}")
            det = (" (" + "; ".join(detail_bits) + ")") if detail_bits else ""
            parts.append(f"{word} in panel {pl['panel']}{det}")
        if total == 1:
            bubble_para = (
                "Include one completely EMPTY blank speech bubble with a clean white interior, a black outline "
                "and a pointed tail — " + "; ".join(parts) +
                ". The bubble must be absolutely blank with nothing written inside."
            )
        else:
            bubble_para = (
                f"Include {NUM_WORDS.get(total, str(total))} completely EMPTY blank speech bubbles with clean white "
                "interiors, black outlines and pointed tails — " + "; ".join(parts) +
                ". The bubbles must be absolutely blank with nothing written inside."
            )
    else:
        bubble_para = ("Do not draw any speech bubbles, caption boxes, sound effects or lettering anywhere on this page.")

    # --- extras ---
    extra_para = ""
    if norm["extra_constraints"]:
        extra_para = "ADDITIONAL DIRECTION: " + " ".join(_sentence(x) for x in norm["extra_constraints"])

    # --- zero text / numerals ---
    if norm["allow_numerals"]:
        num_list = " and ".join(f'"{x}"' for x in norm["allow_numerals"])
        critical = (
            "CRITICAL: absolutely NO text of any kind anywhere in the image — no letters, no words, "
            "no captions, no sound effects, no signatures, no watermarks. The ONLY permitted numerals are "
            f"{num_list}, engraved clearly and exactly as written on the matching props; no other numerals anywhere. "
            "All computer screens show only abstract glowing horizontal lines and rectangles, not readable characters."
        )
    else:
        critical = (
            "CRITICAL: absolutely NO text of any kind anywhere in the image — no letters, no words, "
            "no numbers, no captions, no sound effects, no signatures, no watermarks. All computer screens "
            "show only abstract glowing horizontal lines and rectangles, not readable characters."
        )

    parts = [STYLE_BW_PAGE, harness] + panel_blocks + [bubble_para]
    if extra_para:
        parts.append(extra_para)
    parts += [critical, MARGIN_CLAUSE]
    prompt = "\n\n".join(parts) + "\n"

    details["cast_page"] = sorted(cast_page, key=lambda k: ["shendu", "luo", "cat"].index(k))
    return prompt, details


# ---------------------------------------------------------------------------
# 人读版 .md 输出
# ---------------------------------------------------------------------------

def _bubble_summary(placements):
    if not placements:
        return "无（本页不生成任何气泡）"
    bits = []
    for pl in placements:
        s = f"P{pl['panel']} ×{pl['count']}"
        meta = []
        if pl["position"]:
            meta.append(pl["position"])
        if pl["tail"]:
            meta.append("tail " + pl["tail"])
        if meta:
            s += "（" + "；".join(meta) + "）"
        bits.append(s)
    return "；".join(bits)


def _cast_cn(keys):
    return "、".join(f"{CAST[k]['cn']}（{k}）" for k in keys) if keys else "无（纯景物/符号页）"


def render_markdown(norm, prompt, details, warnings, spec_path):
    page = norm["page"]
    n = len(norm["panels"])
    total = norm["total_bubbles"]
    title = norm["title"] or f"Page {page:03d}"
    lines = []
    A = lines.append
    A(f"# Page {page:03d} — {title}")
    A("")
    A(f"> 由 `manga/03_art/kit/make_page_prompt.py`（{KIT_VERSION}）自动生成 · 输入：`{spec_path.name}`  ")
    A(f"> 冻结依据：{FROZEN_SOURCE} · 请勿手改提示词里的锚点句；如需改动请改输入 JSON 后重新生成。")
    A("")
    A("## 1. 生成参数")
    A("")
    A("| 项 | 值 |")
    A("|---|---|")
    A("| 工具 / 模型 | `generate_image` / `uih-oi-2` |")
    A("| quality | **high** |")
    A("| size（请求） | **1024x1536**（竖构图；若实际返回其他尺寸，见 `kit/motif_tests.md` 失败经验 F1/F2） |")
    A("| n | 1 |")
    A("| 建议成图路径 | `manga/03_art/pages/page_%03d.png`（或制作工程师约定的成稿目录） |" % page)
    A("| 模式 | 正文黑白内页 · 线框织网版络（t5 队长裁定） |")
    A("")
    A("## 2. 本页结构化清单")
    A("")
    A("| 项 | 值 |")
    A("|---|---|")
    A(f"| 页号 | {page} |")
    A(f"| 格数 | {n} |")
    A(f"| 气泡总数 | {total} |")
    A(f"| 气泡分布 | {_bubble_summary(details['bubble_placements'])} |")
    A(f"| 本页出场 | {_cast_cn(details['cast_page'])} |")
    num_txt = "无（默认：全图零文字、零数字）" if not norm["allow_numerals"] else (
        "仅允许数字 " + "、".join(norm["allow_numerals"]) + "（须放大逐字核对，其余仍为零文字）")
    A(f"| 数字许可 | {num_txt} |")
    A(f"| 警告 | {'；'.join(warnings) if warnings else '无'} |")
    if norm["notes_zh"]:
        A(f"| 内部备注（不进入提示词） | {norm['notes_zh']} |")
    A("")
    A("### 逐格卡片")
    A("")
    A("| 格 | 位置 | 景别 | 画面节拍 | 出场（姿态/动作） | 气泡 |")
    A("|---|---|---|---|---|---|")
    for p in details["panels"]:
        cast_txt = "；".join(f"{CAST[k]['cn']}：{p['cast_actions'][k] or '（仅锚点，无额外动作）'}" for k in p["cast"]) or "—"
        b = p["bubble"]
        if b["count"] > 0:
            btxt = f"×{b['count']}"
            extras = []
            if b["position"]:
                extras.append(b["position"])
            if b["tail"]:
                extras.append("尾：" + b["tail"])
            if extras:
                btxt += "（" + "；".join(extras) + "）"
        else:
            btxt = "—"
        beat = p["beat"].replace("|", "\\|")
        A(f"| {p['index']} | {p['position']} | {p['shot'] or '—'} | {beat} | {cast_txt.replace('|', '/')} | {btxt} |")
    A("")
    A("> 格号 = 日漫阅读顺序（右→左、上→下）。每格先读右格再读左格；本工具按输入顺序编号，请在输入时就把 panel 1 设为最先阅读的一格。")
    A("")
    A("## 3. 提示词（整段复制给 `generate_image`）")
    A("")
    A("```text")
    A(prompt.rstrip("\n"))
    A("```")
    A("")
    A("## 4. 本页专属质检清单（逐项打勾，未过不得进入成稿）")
    A("")
    A("### 4.1 技术")
    A(f"- [ ] 读回真实像素尺寸并记录：____ × ____（期望竖构图；1024×1536 或 B6 比例 ≈0.70）；PNG 可正常解码。")
    A("- [ ] 确为黑白：平均通道饱和度 mean_chroma 参考 < 3/255（`explore` 级点色只允许出现在彩封/彩页；正文页若出现彩色需重出或后期去色并登记）。")
    A("- [ ] 非异常尺寸（若返回 1199×1312 / 887×1774 / 横图等：见 `motif_tests.md` F1–F2 的处置，整页须重出）。")
    A("")
    A("### 4.2 无乱码文字 & 气泡")
    txt = "全图 100% 无可读文字、数字、拟声字、签名、水印、页码；屏幕/书脊/海报/杯身/纸箱/标牌逐处放大检查，只允许抽象横条或不可辨色块。"
    if norm["allow_numerals"]:
        txt = ("全图 100% 无可读文字、拟声字、签名、水印、页码；唯一例外为许可数字 " + "、".join(norm["allow_numerals"]) +
               "（须字形正确、个数正确、出现在指定道具上）；其余屏幕/书脊/海报/杯身只允许抽象横条。")
    A(f"- [ ] {txt}")
    if total > 0:
        A(f"- [ ] 气泡数量 = **{total}**，分布：{_bubble_summary(details['bubble_placements'])}；无漏泡、无多泡。")
        A("- [ ] 每个气泡内部纯白、完全空白（无任何笔迹/乱码/标点）；黑描边清楚、带尾巴；尾巴大致指向本页指定说话者/方向。")
        A("- [ ] 气泡未遮挡关键部位（眼睛/星核/手/玫瑰/书页勾选等）；内径足够叠后期竖排中文（参考：160–200px 直径约容 12–24 字）。")
    else:
        A("- [ ] 本页无任何气泡、无旁白框、无拟声字（全部留给后期叠加）；若画面自行出现气泡/文字 → 重出。")
    A("")
    A("### 4.3 角色一致性（对照 t3 冻结锚点）")
    if details["cast_page"]:
        for k in details["cast_page"]:
            for item in CAST[k]["qa"]:
                A(f"- [ ] {item}")
            if k == "shendu":
                A("- [ ] 手部：五指数量/指向合理、不粘连；特写手握玫瑰/杯子/鼠标等优先放大核查，畸形则重出该页。")
    else:
        A("- [ ] 本页无主要角色：确认画面没有混入陌生人形/机器人/多余角色。")
    if "luo" not in details["cast_page"]:
        A("- [ ] 本页未要求络出场：确认画面没有意外出现纸鹤/光鸟等干扰元素（若有且非脚本需要 → 重出）。")
    A("")
    A("### 4.4 景别可读性与分镜")
    for p in details["panels"]:
        shot = p["shot"] or "（未指定景别）"
        A(f"- [ ] P{p['index']}：景别 = {shot}；主体一眼可辨、构图与节拍一致；剪影在缩略图尺寸下仍可读。")
    A("- [ ] 阅读顺序：日漫右起（上→下、右→左）；格序与上述 P1→P" + str(n) + " 一致，无跨格误读。")
    A("- [ ] 格线：白缝干净、分隔清楚、无缺边/错位/多余碎格；每格有明确焦点，主视觉格成立。")
    A("- [ ] 光源与情绪：冷白屏幕/星核光与暖台灯统一自洽；人物表情气质与本页节拍一致（不崩坏、不油腻、不夸张颜艺）。")
    A("- [ ] 无世界观冲突元素：真实品牌 logo、现代手机可读界面、西式奇幻盔甲等不得出现。")
    A("")
    A("### 4.5 后期接口 & 归档")
    A("- [ ] 气泡内径/位置已登记给叠字；需要重绘尾巴或微移气泡处已记坐标（属正常后期工序）。")
    A("- [ ] 结论（通过 / 重出及原因 / 实际重试次数）已记入 `manga/03_art/kit/qa_log_template.csv` 或制作流水账；本页实际提示词版本与最终图路径已登记。")
    A("")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# 文件与 CLI
# ---------------------------------------------------------------------------

def load_spec(path):
    try:
        text = Path(path).read_text(encoding="utf-8-sig")
    except OSError as exc:
        raise SpecError(f"cannot read spec file: {exc}") from exc
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise SpecError(f"invalid JSON: {exc}") from exc


def prepare(spec_path):
    raw = load_spec(spec_path)
    norm = normalize_spec(raw)
    warnings = build_warnings(norm)
    prompt, details = assemble_prompt(norm)
    return norm, warnings, prompt, details


def write_outputs(norm, warnings, prompt, details, spec_path, out_dir, force):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = f"page_{norm['page']:03d}"
    txt_path = out_dir / f"{stem}.txt"
    md_path = out_dir / f"{stem}.md"
    existing = [p for p in (txt_path, md_path) if p.exists()]
    if existing and not force:
        raise SpecError("refusing to overwrite existing file(s) " + ", ".join(str(p) for p in existing) +
                        " — choose another --out-dir or pass --force")
    txt_path.write_text(prompt, encoding="utf-8", newline="\n")
    md = render_markdown(norm, prompt, details, warnings, Path(spec_path))
    md_path.write_text(md, encoding="utf-8", newline="\n")
    return txt_path, md_path


def _print_blocks():
    blocks = [
        ("STYLE_BW_PAGE", STYLE_BW_PAGE),
        ("ANCHOR_SHENDU", ANCHOR_SHENDU),
        ("ANCHOR_LUO", ANCHOR_LUO),
        ("LUO_BW_LOCK", LUO_BW_LOCK),
        ("ANCHOR_CAT", ANCHOR_CAT),
        ("MARGIN_CLAUSE", MARGIN_CLAUSE),
    ]
    for name, text in blocks:
        print(f"=== {name} ===")
        print(text)
        print()


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    parser = argparse.ArgumentParser(
        prog="make_page_prompt.py",
        description="《万线成光》每页提示词装配器：页面 JSON -> 冻结锚点的英文 prompt (.txt) + 人读质检版 (.md)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    pb = sub.add_parser("build", help="装配并写出 page_NNN.txt / page_NNN.md")
    pb.add_argument("specs", nargs="+", help="页面 JSON 规格文件（可多个）")
    pb.add_argument("--out-dir", default=None, help="输出目录（默认 manga/03_art/prompts）")
    pb.add_argument("--force", action="store_true", help="允许覆盖已存在的 page_NNN.txt/.md")
    pb.add_argument("--stdout", action="store_true", help="同时把纯提示词打印到标准输出")
    pb.add_argument("--no-files", action="store_true", help="只在内存装配/打印，不写文件")

    pv = sub.add_parser("validate", help="只校验规格并打印摘要，不写文件")
    pv.add_argument("specs", nargs="+")

    sub.add_parser("blocks", help="打印全部冻结提示词块（供人工核对）")

    args = parser.parse_args(argv)

    if args.cmd == "blocks":
        _print_blocks()
        return 0

    if args.cmd == "validate":
        failed = False
        for path in args.specs:
            try:
                norm, warnings, prompt, details = prepare(path)
            except SpecError as exc:
                failed = True
                print(f"[INVALID] {path}: {exc}", file=sys.stderr)
                continue
            print(f"[VALID] {path}: page {norm['page']:03d}, {len(norm['panels'])} panels, "
                  f"{norm['total_bubbles']} bubbles, cast={details['cast_page']}, prompt_chars={len(prompt)}")
            for w in warnings:
                print(f"  [warn] {w}")
        return 2 if failed else 0

    # build
    out_dir = Path(args.out_dir) if args.out_dir else (ART_DIR / "prompts")
    failed = False
    for path in args.specs:
        try:
            norm, warnings, prompt, details = prepare(path)
            if not args.no_files:
                txt_path, md_path = write_outputs(norm, warnings, prompt, details, path, out_dir, args.force)
                print(f"[OK] page {norm['page']:03d}: {txt_path} | {md_path} "
                      f"({len(norm['panels'])} panels, {norm['total_bubbles']} bubbles)")
            else:
                print(f"[OK] page {norm['page']:03d}: assembled in memory "
                      f"({len(norm['panels'])} panels, {norm['total_bubbles']} bubbles)")
            for w in warnings:
                print(f"  [warn] {w}", file=sys.stderr)
            if args.stdout:
                print(prompt, end="" if prompt.endswith("\n") else "\n")
        except SpecError as exc:
            failed = True
            print(f"[ERROR] {path}: {exc}", file=sys.stderr)
    return 2 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

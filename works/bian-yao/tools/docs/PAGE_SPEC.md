# PAGE_SPEC — 整页字艺 / 决斗 UI 页面 JSON 规格（二期）

`tools/render_page.py` 的输入是一个 UTF-8 JSON + 一张 **1024×1536** 空白气泡整页原画（raw）。输出 **1512×2150 RGB 300dpi** 的 `PNG` 或 `JPG`（按输出扩展名）。纯 Pillow，无网络。

```powershell
cd duel_manga/04_production
pwsh -NoProfile -File tools/render_page.ps1 -Spec samples/selftest_duel/page.json
pwsh -NoProfile -File tools/render_page.ps1 -Spec <page.json> -Out out/p010.png
```
必须经 `.ps1` 落盘（Python 直写在本机会被透明 EFS 加密）；`-Out` 相对当前目录，省略时用 JSON `out`（相对 `04_production/`），再省为 `out/page_NNN.jpg`。失败退出码 2 并在 stderr 打印 `[render_page] SPEC ERROR: 字段路径+原因`。

## 1. 坐标与单位

* **page 坐标**：成品页像素，原点左上，1512×2150。**raw 坐标**：原画源像素，1024×1536。每个定位元素可写 `"unit":"raw"|"page"`；顶层 `"unit"` 是默认值（`raw`）。`ui` 默认 `page`，`chapter_title` 默认 `page`，其余默认继承顶层。
* raw→page：原画居中 cover 入 112×168mm 精确 2:3 画框（x=94.49, y=63.78, k≈1.2918）：`page_x = 94.49 + raw_x*1.2918`，`page_y = 63.78 + raw_y*1.2918`。`cx,cy,rx,ry,bbox,to` 都用本元素单位换算。
* **字号 `size`、描边像素、`pitch_em/gap_em` 永远是成品页像素/em 倍数**，不随 unit 换算。颜色 `"#RRGGBB"` 或 `"#RRGGBBAA"`。
* 右翻：`recto = page 为奇数`（可顶层 `"recto"` 覆盖）；书眉/页码 `auto` 时奇数页靠右外侧、偶数页靠左外侧。

## 2. 顶层字段

| 字段 | 缺省 | 说明 |
|---|---|---|
| `page` | `1` | 整数 ≥1；决定页码与奇偶外侧。 |
| `recto` | 奇偶自动 | 可选布尔，强制本页为右页/左页。 |
| `raw` | 必填 | 原画路径；相对 JSON 所在目录 → `04_production/` → cwd 查找。必须 1024×1536。 |
| `out` | `out/page_NNN.jpg` | 输出路径（相对 `04_production/`）；后缀 `.jpg/.jpeg/.png`。 |
| `jpeg_quality` | `94` | JPEG 质量 1–100（4:4:4）。 |
| `unit` | `"raw"` | 顶层默认坐标单位。 |
| `header` `folio` `chapter_title` `bubbles` `narration` `bigtext` `sfx` `ui` | 空 | 见下；除 header/folio 外均为数组。 |

## 3. 标题与页眉页脚

| 元素 | 字段（★=必填） |
|---|---|
| `header` | `show`(true) `text`(主书眉) `note`(对侧小字) `left`/`right`(显式左右，写了则不用 text/note) `outer`(auto/left/right) `decor`(both/diamond/line/none) `size`(24) `color`(#1a1a24) `note_color` `y`(31) `line_len`(110)。白带内画细金线+小菱形+文字。 |
| `folio` | `show`(true) `side`(auto/left/right) `format`(plain=001, number=1) `prefix` `y`(2099) `size`(34) `font`(number) `color` `decor`(diamond/none)。设为 `false` 隐藏。 |
| `chapter_title` | `text`★ `font`(xingkai；kai/song/hei…) `size`。**白边模式**（无坐标）：居中于天头 y=32，默认 42、上限 52，深色行楷 + 两侧金线/菱形，`line_len`(150) `color`。**指定框**：`bbox:[x0,y0,x1,y1]` 或 `cx,cy`（unit）→ 大号金色渐变展示字+白外黑内描边，下方金线、菱形与可选 `subtitle`/`subtitle_size`/`subtitle_color`；`gradient`(["#FFF1A8","#FFB81F"]) `fill` `outline_px` `outer_outline_px` `outline_color` `outer_outline_color` `shadow`(true) `line_width` `gold`。 |

## 4. `bubbles[]` — 往已画好的空白泡里填竖排中文（默认不画气泡）

| 字段 | 缺省 | 说明 |
|---|---|---|
| `id` | — | 仅用于报错/日志定位。 |
| 几何 | 必填 | `cx,cy,rx,ry` 或 `bbox:[x0,y0,x1,y1]`（椭圆即内切；rect/cloud/torn 为外接框）。`unit` 可覆盖。 |
| `text` / `columns` | 二选一 | `text` 自动分列；`columns:["听到了","……卡"]` 显式指定（自右向左，不再换行）。`rows` 可强制每列字数。 |
| `size` `min_size` | 44 / 20 | 初始字号与自动缩小下限；放不下报错（不会溢出气泡）。 |
| `font` `color` | dialogue / #121218 | 可用 xingkai/kai/song/hei/body 等；每字格居中。 |
| `pitch_em` `gap_em` | 1.06 / 1.10 | 字距、列距。竖排右起；`…—―─～` 自动转 90°，句读移到右上。 |
| `fit` | 0.90 | 适配内缩系数；`cloud/torn` 自动取 ≤0.70 内切椭圆。四角全部落入区域才算适配。 |
| `shape` | ellipse | ellipse / rect / cloud / torn。**即使写 shape，默认也不画轮廓**（raw 已有泡）；只影响适配区域。 |
| `draw_bubble` | false | `true` 时手绘气泡（无气泡格用）：`bubble_fill`(#fff) `bubble_outline`(#121218) `stroke`(4.6) `radius`(14,rect) `spikes`(15,torn) `seed`(7)。 |
| `tail` | 无 | 仅 `draw_bubble:true` 生效：`{"to":[x,y],"spread":0.22}`（to 用本元素单位；spread 弧度 0.01–1.3）。ellipse/rect/torn 画实心尾巴；cloud 画递减思考小圆。 |

**禁则实现**：句读 `、。，．！？：；」』）】》〉”’` 不落列首（单字列可悬挂）；开引号/括号 `「『（【《〈“‘` 不落列尾，自动回拉上一字同移。`……` 允许列首。自动排版先按大行数→小行数找可行分列，再从 `size` 每步 −1.5px 缩到 `min_size`。

## 5. `narration[]` — 旁白 / 说明框

| 字段 | 缺省 | 说明 |
|---|---|---|
| `id` `bbox`★ | — | `bbox:[x0,y0,x1,y1]`（unit 默认继承）。 |
| `direction` | vertical | `vertical` 竖排（右起，自动分列/缩小，可给 `columns`/`rows`）或 `horizontal` 横排（按宽度折行，`align`: left/center/right，`line_em`:1.42）。 |
| `style` | white | `white` 白底黑字黑细框；`black` 墨底米白字金细框；`plain` 无底无框。 |
| `font` `size` `min_size` | body / 34 / 18 | 放不下报错。 |
| `padding` `border` `border_width` `radius` `shadow` | 12 / true / 2.2 / 4 / false | 圆角矩形底与细边框；`bg` `color` `border_color` 可覆盖。 |

## 6. `bigtext[]` / `sfx[]` — 大效果字 / 拟声

字段相同：`text`★ `cx,cy`★（unit）`size`(140) `font`(xingkai；hei/song/kai/number/latin…) `direction`(horizontal/vertical) `rotation`(0，顺时针度数) `fill`(#FFD447) `gradient`(可选 `["#顶","#底"]` 覆盖 fill) `outline_color`(#121218) `outline_px`(0.055×size，内黑边) `outer_outline_color`(#ffffff) `outer_outline_px`(0.13×size，外白边) `shadow`(false) `pitch_em`(1.02，竖排)。三层叠加顺序：落影→外描边→内描边→填充/渐变；整块绕 (cx,cy) 旋转。`id` 仅日志用。

## 7. `ui[]` — 决斗专用 UI（原创六杠徽记 + 靛紫底 + 金色线脚 + 青/热红强调）

公共：`type`★(card_plate/lp/phase/chain) `unit`(默认 **page**) `x,y` 左上或 `cx,cy` 中心；`w,h` 缺省见各型。默认坐标均为 selftest 版式（左下名牌、右下 LP、左上阶段、左下名牌上方连锁）。

| type | 字段与缺省 |
|---|---|
| `card_plate` | `name`★ `latin` `atk`★ `def`★(或 defence) `atk_label`(ATK) `def_label`(DEF) `colors.top/bottom`。缺省 x=118,y=1868,w=528,h=150。上行：金框六角内六杠徽记+卡名(米白)+英文名(金)；分割线；下行右对齐 `ATK 2400 / DEF 1800`（ATK 暖橙、DEF 青、斜杠金）。过长自动缩字。 |
| `lp` | `old`★ `new`★ `delta`(缺省 new−old) `show_delta`(仅当显式给 delta 时默认 true) `who`(如 "T"，金标记+竖线) `mode`(auto/damage/gain；auto: delta<0 伤害) `accent` `top` `bottom` `value_color`。缺省 x=900,y=1868,w=514,h=150。伤害：深紫→暗红底+热红霓虹边、旧值灰白加红划除线、金色箭头、新值大字热红描边；增益：靛青底+青边、不划除。`delta` 渲染为右上角浮动小牌（−1100 / +500）。 |
| `phase` | `turn`(数字→“回合 3”，字符串原样) `turn_label`(回合) `phase`(如“抽牌阶段”) `text`(完全自定义主文) `top` `bottom` `accent` `fill` `sub_color`。缺省 x=118,y=86,h=62，**w 自动**；显式 w 防溢出自动缩字。左端金框六角+六杠，主文金、小菱形分隔、阶段青白。 |
| `chain` | `kind`(chain/activation/effect；有 count 时默认 chain，否则 activation) `count`/`n`(默认 1，连锁显示 连锁①…⑳，>20 为 连锁(21)) `label` `card` `text` `decor`(speed 三斜杠/none) `top` `bottom` `accent` `fill` `sub_color`。缺省 x=118,y=1782,h=66，**w 自动**。chain：靛紫→洋红底，金“连锁①”，副文青字“卡牌发动 · 卡名”；activation/effect：靛→深青蓝底，主文“卡牌发动”/“效果发动”（`label` 可覆盖），`card` 为副文。 |

## 8. 完整示例（可直接运行；与 `samples/selftest_duel/page.json` 一致的精简版）

```json
{
  "page": 1, "raw": "../../../03_art/pilot/pilot_p1_source_street_yao_awakening_v2.png",
  "out": "out/selftest_full.jpg", "unit": "raw",
  "header": {"text": "变爻　CHANGING LINES", "note": "第一话　觉醒", "outer": "auto", "decor": "both"},
  "folio": {"show": true, "format": "plain"},
  "bubbles": [
    {"id": "b1", "cx": 891, "cy": 84, "rx": 82, "ry": 67, "text": "快看上面！", "size": 40},
    {"id": "b2", "cx": 523, "cy": 465, "rx": 60, "ry": 57, "text": "来了！", "size": 38},
    {"id": "b3", "cx": 168, "cy": 1038, "rx": 116, "ry": 95, "text": "听到了……卡牌在呼唤我！", "size": 46}
  ],
  "bigtext": [
    {"text": "觉醒吧——！", "cx": 720, "cy": 925, "size": 126, "font": "xingkai", "rotation": -6,
     "gradient": ["#FFF1A8", "#FFB81F"], "shadow": true}
  ],
  "ui": [
    {"type": "phase", "turn": 3, "phase": "抽牌阶段", "x": 118, "y": 86, "unit": "page"},
    {"type": "chain", "count": 1, "label": "卡牌发动", "card": "六臂机神", "x": 118, "y": 1782, "unit": "page"},
    {"type": "card_plate", "name": "六臂机神", "latin": "HEXARCH", "atk": 2400, "def": 1800},
    {"type": "lp", "who": "T", "old": 4000, "new": 2900, "delta": -1100}
  ]
}
```

完整版另含 `recto:true, jpeg_quality:94, header.size:24`。自检数值/台词仅为样例，正式页以分镜脚本与卡牌词典为准；渲染器不硬编码任何剧情文案。

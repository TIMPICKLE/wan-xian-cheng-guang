# 《变爻》CHANGING LINES — 04_production 制作管线（一期 + 二期字艺渲染器）

新作卡牌决斗漫画的 B6 单行本排版 / 字艺叠字 / 装帧工作区：**128×182mm、300dpi、内文 1512×2150px、右翻竖排**。
旧作 `manga/04_production/` 全程只读复用，未改动；本目录是独立分叉。新作默认私有，不上传。

## 1. 现有资产与实测状态（t3 一期 + t7 二期）

| 路径 | 状态 |
|---|---|
| `b6duel/` v0.2.0 | 旧 `b6manga` 分叉（PDF/出血/裁切标记引擎，保留）。沿用竖排/禁则、气泡、置图滤镜、`renderer`（整页叠加 + 分镜）、`pdf`、`emit`。分叉增量：`balloons.draw_shape=false`、`renderer` 的 `base_image.preset="art_2x3_inset"`（112×168mm 精确 2:3 画框，天头 5.4mm、地脚 8.6mm、左右 8mm 白边）、`typography.outer_outline_px`；`fx.py` 仍未接入 renderer/CLI。字艺/决斗 UI 由下方独立渲染器实现，未回写 b6duel。 |
| `tests/` | `test_engine.py`（引擎，import 已改 `b6duel`）+ `test_render_page.py`（二期字艺：禁则/自动缩小/错误信息/整页合成 PNG）共 **22 passed**。`verify_outputs.py` 为只读验收器。 |
| `samples/demo/` | 旧作 4 页夹具（cover + 3 内文）。`render.ps1` 默认值已改为 `samples/demo`；**已实测出 19 个产物，验收 126/126 通过**（PDF 名仍为夹具的 `wanxian_sample_*`，新工程由 `book.json.output_prefix` 决定）。 |
| `tools/render_page.py` + `render_page.ps1` | **二期可配置整页字艺/决斗 UI 渲染器**（仅 Pillow，3× 超采样）：输入一个页面 JSON + 1024×1536 raw，输出 1512×2150 RGB 300dpi PNG/JPG（base64→PowerShell 安全落盘，校验字节数与 SHA-256）。规格见 `docs/PAGE_SPEC.md`，自检工程 `samples/selftest_duel/page.json`。 |
| `docs/PAGE_SPEC.md` | 107 行字段/坐标规格 + 可直接运行的完整示例：book 坐标 raw/page、`bubbles`（竖排右起、禁则、自动缩字、ellipse/rect/cloud/torn 手绘+tail）、`narration`（白/黑/plain、竖/横排）、`bigtext`/`sfx`（行楷/黑体、金渐变、白外黑内双层描边、旋转）、`ui`（card_plate / lp 伤害·增益 / phase / chain·activation·effect）、`header`、`folio`、`chapter_title`。 |
| `samples/selftest_duel/page.json` → `out/selftest_full.jpg` | 二期多元素自检（pilot v2 raw）：3 竖排气泡（「快看上面！」「来了！」「听到了……卡牌在呼唤我！」）+ 书眉/页码 + 阶段徽章「回合 3 · 抽牌阶段」+ 连锁徽章「连锁①｜卡牌发动 · 六臂机神」+ 卡牌名牌「六臂机神 HEXARCH / ATK 2400 / DEF 1800」+ LP「T｜LP 4000(划除)→2900，−1100」+ 行楷金渐变大效果字「觉醒吧——！」（−6°，白外黑内双描边）。已 `read_image` 目检：无溢出、不裁气泡、未挡人脸。样例台词/数值仅自检，不写入渲染器。 |
| `tools/render_duel_pilot.py` + `.ps1` | 一期硬编码最小样例（保留，仅作对照）：`out/selftest.jpg`。新页面请改用 `render_page`。 |
| `out/selftest.jpg` | 1512×2150 RGB JPEG，300dpi，1.59MB；自检样例，卡名「六臂机神 HEXARCH / ATK 2400 / DEF 1800」与 LP 4000→2900 为样例数值，正式以 `02_story` 卡牌词典为准。 |
| `out/demo_check/` | 引擎回归产物（4 PNG、5 PDF、预览、联系表、出血 PNG、`report.json`）。 |

## 2. 字艺渲染器用法与自检

```powershell
cd duel_manga/04_production
pwsh -NoProfile -File tools/render_page.ps1 -Spec samples/selftest_duel/page.json   # → out/selftest_full.jpg
pwsh -NoProfile -File tools/render_page.ps1 -Spec <page.json> -Out out/p010.png     # 输出 PNG 或 JPG
python -m pytest tests -q                                                           # 22 passed
pwsh -NoProfile -File tools/render_duel_pilot.ps1                                   # 一期对照 → out/selftest.jpg
```

* **必须走 `.ps1` 包装器**：本机 Python 直写文件会被透明 EFS 加密，`read_image`/浏览器读不了。Python 在内存渲染后把 JPEG 以 base64 打到 stdout，PowerShell 用 `[IO.File]::WriteAllBytes` 写普通文件并打印 SHA-256。引擎的 `tools/render.ps1` 同理解码 `@@MANGAFILE@@` 帧并逐文件校验 SHA-256。
* **letterer 工作流**：每页写一份 `page.json`（从 `samples/selftest_duel/page.json` 复制改文案/坐标即可），`raw` 指向该页 1024×1536 空白气泡原画；气泡默认只填字不描边（raw 已有泡），无泡格可加 `"shape":"torn"|"cloud"|"rect"|"ellipse","draw_bubble":true,"tail":{...}` 手绘。`text` 自动竖排右起+禁则+在椭圆内缩到合适字号，放不下会报 `SPEC ERROR: bubbles[i](id): text cannot fit ...` 而不是溢出。`columns` 可手动分列，`rows` 可限定每列字数。`bigtext`/`sfx` 的大效果字、`narration` 旁白与 `ui` 各型详见 `docs/PAGE_SPEC.md`。
* **坐标**：raw=1024×1536 原画像素（`page_x=94.49+raw_x*1.2918` 等，自动入 112×168mm 画框）；page=1512×2150 成品像素。顶层 `unit` 缺省 `raw`；`ui`/`chapter_title` 缺省 `page`；每个元素可单独写 `unit` 覆盖。`size` 一律是成品页像素。
* **落盘**：`render_page.ps1` 读 Python stdout 的 `PAGEFILE <base64路径> <字节> <sha256>` + base64 图像，用 `[IO.File]::WriteAllBytes` 写普通文件并复验哈希；不要直接 `python tools/render_page.py` 写最终图（EFS 透明加密）。
* **样式自检**（`duel_manga/scratch/production/styles_check/`）：在灰阶占位 raw 上验证了偶数页左外侧书眉/页码、`chapter_title` 指定框金渐变+金线+副题、白/黑/横/竖旁白、手绘 ellipse/rect/cloud/torn + tail、竖排行楷/旋转黑体双描边 SFX、activation 徽章与增益 LP。正式页仍以真实分镜为准。

## 3. 引擎回归与整书 PDF

```powershell
python -m b6duel --help
pwsh -NoProfile -File tools/render.ps1 -Project samples/demo -OutDir out/demo_check   # 或 -ExtraArgs @('--marks','--only','sample_p01')
python tests/verify_outputs.py out/demo_check        # 126/126 checks passed
python -m b6duel inspect-pdf out/demo_check/pdf/wanxian_sample_book.pdf
```

依赖：Windows + PowerShell 7；Python 3.12、Pillow 11、numpy 2、ReportLab 4.4、PyMuPDF 1.26、fontTools 4.6、pytest；字体取 `C:\Windows\Fonts`（`msyhbd.ttc`/`impact.ttf`/`georgiab.ttf`；引擎可用 `MANGATOOL_FONT_DIR` 追加目录）。

**当前可从 lettered 页出整书 PDF 的路径（v0.2 引擎）**：每个 lettered 页是一份 `pages/*.json` 整页叠加工程（`base_image.src` 指向成品灰度/彩色底图，`elements` 留空或只放尾巴/补字），在 `book.json` 的 `pages` 数组按 **封面→内文、右翻阅读顺序** 登记（`role:"cover"` 彩色且 `interior:false`；内文 `interior:true` 且给 `number`），运行 `tools/render.ps1 -Project <工程目录> -OutDir <输出目录> -ExtraArgs @('--marks')`，即得 PNG、预览、联系表、`*_book.pdf`、`*_interior.pdf`、`*_cover.pdf`、`*_bleed.pdf`、`*_bleed_marks.pdf` 与 `report.json`，再跑 `verify_outputs.py` 验收。**待建（t8，lettered 齐后）**：`tools/build_lettered_book.py`——直接把 `06_pages/lettered/pNNN.png`（1512×2150，内文灰度 L、封面 RGB）按 `book.json` 组装成整书 PDF、纯内文、出血/裁切标记版、联系表；**本任务不做整书 PDF**。字艺层以 `docs/PAGE_SPEC.md` + `tools/render_page.py` 为准，不再单独做 `b6duel/duel_ui.py`。

## 4. 页面工程约定（字艺层 PAGE_SPEC ↔ 装帧层 b6duel）

* `book.json`：`title/subtitle/author:"TIMPICKLE"/language:"zh-CN"/keywords/output_prefix/trim_mm:[128,182]/dpi:300/bleed_mm:3.0/pages:[{id,layout,role,interior,number}]`。
* 字艺层：`samples/selftest_duel/page.json`（JSON，raw/page px）→ `tools/render_page.ps1` → `out/<page>.jpg|png`（1512×2150 RGB 300dpi）。装帧层 `b6duel` 页面坐标仍为 mm、原点=成品左上角；两层通过成品 lettered 图对接（t8）。决斗 UI 统一六杠徽记/金色线脚/靛紫金青：金=ATK 与强调、青=DEF/阶段、热红=LP 伤害，卡牌名牌左下、LP 徽章右下（正式页用 `ui[].x/y` 按分镜避让人脸）。
* 源画严禁直出文字/数字/商标；所有字艺、卡名、ATK/DEF、LP、回合/阶段、发动/连锁徽章均由叠字层输出。

## 5. 封面规划（彩封，待最终画稿）

* 参考游戏王单行本的高饱和冲击力，但构图/角色/标志全部原创：主色 **皇家紫 #3A1B8C × 电光青 #00C8FF × 炽金 #FFC72C** + 墨黑；主角 T（深蓝黑尖刺发+呆毛、金瞳、深色风衣、金色爻盘）与王牌 Hexarch 剪影，六边形/六爻光阵由 64 个光点组成（64 仓库母题），不用任何既有版权符号/怪兽/卡框。
* 版式：满版彩图铺底；上方巨型书名「变爻」金箔渐变+紫黑内描边+白外描边（用 `typography.outer_outline_px`），副题竖排「CHANGING LINES」；右上卷号徽章「第 1 卷」；下方作者「TIMPICKLE 著」；底部六角金线框与青色能量边。输出封面 RGB 1512×2150（300dpi），另留 3mm 出血版；书脊/封底待页数与印厂参数确定后另排。

## 6. 最终整书输出清单（约定路径 `07_book/`，命名前缀 `bianyao_v1_`）

| 交付物 | 文件 | 验收要点 |
|---|---|---|
| 主书 | `bianyao_v1_book.pdf` | 封面 RGB + 全内文，按右翻顺序，约 60 页；每页 128×182mm，内文 300dpi |
| 纯内文 | `bianyao_v1_interior.pdf` | 不含封面；灰度/黑白，1512×2150px@300dpi，奇数页页码在右 |
| 封面 | `bianyao_v1_cover.pdf` / `cover.png` | RGB 彩封 128×182mm；作者 TIMPICKLE、卷号、书名清晰 |
| 出血版 | `bianyao_v1_interior_bleed.pdf` | 134×188mm（四边 3mm），TrimBox/BleedBox 正确；`print/bleed/*.png` 1583×2220 |
| 裁切标记版 | `bianyao_v1_interior_bleed_marks.pdf` | 146×200mm，含 6mm slug 与角线，不压字 |
| 联系表 | `contact_sheet.jpg` | 全页缩略联排，页序/页码/气泡错位一眼可查 |
| 预览 | `preview/*.jpg` + `cover.jpg` | 审稿压缩图，可被 `read_image` 读取 |
| 元数据/验收 | `report.json`、`verify_report.txt`、SHA-256 清单 | 每页尺寸/色彩/字节/哈希；`verify_outputs.py` 全通过；无缺页、无源画残字、无重叠遮挡 |

## 7. 同仓 AI 艺术档案库迁移建议（草案；未动 `manga/09_release` 与远程）

目标：把私有仓库 `TIMPICKLE/wan-xian-cheng-guang` 从单一旧作仓库整理为作品档案库，保留旧作历史与链接。

```
README.md                         # 档案库总索引：作品表（题名/年份/规格/状态/入口）、制作管线说明、隐私声明
works/wan-xian-cheng-guang/       # 旧作：现 manga/ 全量迁入（00_captain…09_release 保持原名）
works/bian-yao/                   # 新作：现 duel_manga/（slug 候选 bian-yao；全小写连字符）
  README.md 01_research/ 02_story/ 03_art/ 04_production/ 06_pages/ 07_book/ scratch/
shared/                           # 可复用字体清单/许可证、校验脚本、风格模板（可选）
```

* 步骤建议：①先在本地 `git tag archive/pre-archive` 留档并清点大文件；②经单独 PR 用 `git mv` 把 `manga/` → `works/wan-xian-cheng-guang/`，新作写入 `works/bian-yao/`，根 `README.md` 改为索引；③修正脚本里的相对路径（旧 README/命令中的 `manga/04_production`、`duel_manga` 前缀、字体与素材引用），`09_release` 的发布产物原样保留；④LFS/Release 承载 PDF/PNG 大二进制，避免仓库膨胀；⑤新作完成并获用户明示前不公开、不 push 远程。当前仅在 `duel_manga/04_production/README.md` 记录方案，旧目录与远程保持原状。

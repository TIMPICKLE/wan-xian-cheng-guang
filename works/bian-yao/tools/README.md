# 《变爻》制作工具（代码归档）

本目录是制作本书时使用的通用排版/构建脚本与说明，供复现参考。**工具代码按仓库根 `LICENSE`（MIT）授权；工具不包含也不授予任何作品图像、文本、角色或版权的使用许可。**

- `tools/render_page.py` + `tools/render_page.ps1`：将整页 JSON + 1024×1536 空白气泡原画渲染为 1512×2150、300dpi 的B6成品页（Pillow；经PowerShell base64分块安全写盘）。说明见 `docs/PAGE_SPEC.md`。调用示例（在 `tools/` 目录）：
  `pwsh -NoProfile -File tools/render_page.ps1 -Spec <page.json> -Out <out.png>`（原工程路径为 `duel_manga/04_production`，此处目录为归档整理后的结构）。
- `tools/letter_cover.py/.ps1`：彩封字艺排版；
- `tools/book_build/build_book.py/.ps1`、`verify_book.py`：终装构建与自动验收脚本。这些脚本按原工程 `duel_manga/` 目录布局编写（输入 `06_pages/lettered/`、封面成品 `07_book/cover/out/`、输出 `07_book/final/out_v1_0/`），归档后如需运行请先按目标目录调整相对路径/复制成原布局；本目录不保证开箱即跑。
- `b6duel/`、`tests/`、`schema/`、`templates/`、`docs/`、`selftest_sample/`、`PRODUCTION_README.md`：排版引擎、测试、页面规格、样例 JSON 与制作说明。

制作环境：Windows、Python 3.12、Pillow、PyMuPDF 等；详见本地原工程 `duel_manga/04_production/README.md` 与 `duel_manga/07_book/README.md`（成品报告见 `docs/PRODUCTION_REPORT.md`）。归档版移除了 `__pycache__`、大体积中间输出与含本机路径的机器报告。

# 《变爻》成书验收摘要（脱敏）

- 验收日期：2026-12-18；模式：正式成稿（official_final）；构建器 `verify_book.py`。
- 结果：**PASS — 201/201 checks passed**；`synthetic: false`，`official_final: true`；无失败项。
- 主书 `bianyao_book_full.pdf`：62页（彩封前封 + P01–P60 + 彩封封底），96,387,988 bytes（91.92 MiB，JPEG q92，一次通过<100 MiB）；B6 128×182mm；title=变爻，author=TIMPICKLE；内文 60页 8-bit DeviceGray，封面/封底 DeviceRGB；无加密；元数据PII扫描通过；书签=封面+四幕+60个逐页二级书签+封底。
- 其他正式PDF：`bianyao_interior.pdf` 60页；`bianyao_interior_bleed.pdf` 60页（TrimBox 128×182mm，3mm出血）；`bianyao_interior_print.pdf` 60页（146×200mm，裁切标记+slug）；`bianyao_cover_spread_bleed.pdf`（267×188mm，TrimBox 261×182mm）；`bianyao_cover_spread_print.pdf`（279×200mm，折线刻度+slug：SPINE 5.0 mm ESTIMATE）。以上完整PDF留在本地工作工程 `duel_manga/07_book/final/out_v1_0/`；归档仓只存主书阅读本。
- 图像：60/60 lettered页为1512×2150、RGB、300dpi；contact_sheet 2242×3502，60页齐全；thumbs 62张（封面/封底/内文）。
- 构建备注：首轮构建因P51、P52在构建过程中最终保存，source-hash两项失败；文件稳定后复跑通过。书脊5.0mm为估算，付印前请按实际纸张确认。
- 完整机器报告与manifest（含本机路径/哈希明细）留在本地 `duel_manga/07_book/final/out_v1_0/`，不纳入本脱敏归档。

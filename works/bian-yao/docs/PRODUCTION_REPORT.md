# 《变爻》CHANGING LINES v1.0 成书交付报告

- 状态：**完成（正式成稿）**｜日期：2026-12-18｜作者：TIMPICKLE
- 作品：原创黑白卡牌决斗漫画，60页正文（P01–P60，四幕）＋彩封前封/封底；B6 128×182mm，300dpi，右翻。
- 主书：`final/out_v1_0/bianyao_book_full.pdf` — **62页**（前封+P01–60+封底），96,387,988 bytes（91.92 MiB，JPEG q92），<100 MiB；title=`变爻`，author=`TIMPICKLE`；书签=封面→四幕→60个逐页二级书签→封底。
- 印刷/存档附件：`bianyao_interior.pdf`（60页 88.91MB）、`bianyao_interior_bleed.pdf`（60页 89.19MB）、`bianyao_interior_print.pdf`（60页 89.21MB）、`bianyao_cover_spread_bleed.pdf`（3.2MB）、`bianyao_cover_spread_print.pdf`（3.2MB）；`contact_sheet_8x8.jpg`（2242×3502，60页全部）；`thumbs/`（62张360×512）；`manifest.json`（含输入/输出哈希）；`verification_report.json`。
- 自动验收：**201/201 checks PASS**，`status: PASS`，`official_final: true`，`synthetic: false`；逐页 DeviceGray/封面 DeviceRGB、有效DPI约300、无加密、元数据无真实姓名/邮箱/本机路径等PII、TOC/书签/缩略图/联系表齐全。首轮构建曾因P51/P52文件在构建中完成最终保存导致 source-hash 两项失败；稳定后复跑全部通过。
- 内容校验：60/60 lettered PNG 实测 1512×2150 RGB 300dpi；60个raw源图与60个lettered页一一对应；剧本60页/186条气泡在字艺中按页落实（整页大图2–4泡；唯一特别处理：P31按剧本4个对白泡＋T的「现在它借我坐一会儿」为无泡金色大字，并在剧本/审计注释中记录）。P41–P43在画师最终重生成新画面后已按最新raw重排并复验。P44沿用同版画面（raw仅灰阶规范重存，气泡位置未变）。
- 规则：规则书、卡牌词典与`02_story/duel_audit.md`三场逐回合审计一致；终局T LP4000→600→100、归零者LP4000→2200→0、归零区0→1→3→0，初爻③改写大合并。世界观/角色/怪兽/卡牌均为原创；画风致敬经典卡牌决斗少年漫，不含既有作品角色/怪兽/卡标/卡框。
- 已知边界：封面书脊5.0mm为估算值，付印前请按实际纸张厚度确认；主书为阅读用RGB封面/灰度内文，印刷厂若要求PDF/X、CMYK或本社裁切规格，请在`bianyao_interior_print.pdf`等基础上另行制作；无ISBN，非卖品；AI协作生成，非人类手绘原稿。
- 工作产物：`06_pages/raw/`原画、`06_pages/lettering/`页JSON与日志、`06_pages/lettered/`成品页、`02_story/script.md`定稿剧本、`04_production/`排版工具、`07_book/cover/out/`彩封字艺、本目录`final/out_v1_0/`。归档仓库只收录脱敏精选（见根README）。

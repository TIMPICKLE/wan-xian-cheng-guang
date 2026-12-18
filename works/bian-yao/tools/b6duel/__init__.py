"""b6duel — B6 单行本「卡牌决斗漫画」排版 / 装帧引擎.

由旧作引擎 ``manga/04_production/b6manga`` v0.1.0 只读分叉并扩展（原目录未改动）。

基础能力（沿用）:
  typography  中文竖排、禁则处理、气泡内自动换行、标题/SFX 展示字
  balloons    对话气泡(圆/椭圆/尾巴/尖刺/思考泡/旁白框)
  effects     置图滤镜(灰度/对比/网点/半调/集中线/双色调)
  renderer    页面合成(整页叠加模式 / 分镜布局模式)
  pdf         ReportLab 精确 B6 PDF(封面→内文顺序、可选 3mm 出血与裁切标记)
  emit        经 stdout base64 → PowerShell 写普通文件的防透明加密管道

决斗漫画扩展（v0.2.0 新增）:
  fx          独立叠加特效: focus_lines 集中线/流线, impact 爆发星/冲击环/闪白
  duel_ui     决斗专用 UI: lp_counter / turn_phase / chain_badge / card_plate / card_overlay
  base_image.preset="art_2x3_inset"  1024×1536 整页原画居中铺入 B6 白边(2:3 精确框)
  balloon.draw_shape=false            只把竖排文字精确填进原画里已画好的空白气泡
  outline_outer                       展示字双层描边(外白内黑/外黑内白)
"""
__version__ = "0.2.0"

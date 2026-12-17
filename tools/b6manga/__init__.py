"""b6manga — B6 单行本漫画排版 / 装帧引擎原型.

主要模块:
  typography  中文竖排、禁则处理、气泡内自动换行、标题/SFX 展示字
  balloons    对话气泡(圆/椭圆/尾巴/尖刺/思考泡/旁白框)
  effects     置图滤镜(灰度/对比/网点/半调/集中线/双色调)
  renderer    页面合成(整页叠加模式 / 分镜布局模式)
  pdf         ReportLab 精确 B6 PDF(封面→内文顺序、可选 3mm 出血与裁切标记)
  emit        经 stdout base64 → PowerShell 写普通文件的防透明加密管道
"""
__version__ = "0.1.0"

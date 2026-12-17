# 工具说明

本目录收录《万线成光》制作过程中可复用的开源代码。**代码适用根目录 MIT License；漫画内容与设定不适用。**

> 公开仓库只收录核心可复用模块，未附带私有提示词、原始会话、内部工作底稿、扫描用私有词表或全部生产工程；下列工具不能单独重新生成整本漫画，但可用于新的 B6 单行本项目、版式实验与气泡检测。

## 目录

| 路径 | 用途 |
|---|---|
| `b6manga/` | B6（128×182 mm）竖排漫画／单行本排版引擎核心：页面元素、旁白框、对话框、竖排文字、网点、合并输出、PDF 与 PNG |
| `render.ps1` | Windows PowerShell 安全写入包装：Python 在内存渲染，base64 流式交给 PowerShell 写普通文件并校验 SHA-256；适用于某些透明加密环境的文件落盘 |
| `detect_bubbles.py` | 只依赖 Pillow / NumPy 的空白对话气泡候选检测器（阈值、连通域、内切与置信度评分），并输出标注预览 |
| `test_detect_bubbles.py` | 检测器的自测 |
| `kit/make_page_prompt.py` | 把结构化页面 spec（JSON）装配成英文整页插画提示词；附模板与测试 |
| `kit/templates/` `kit/tests/` | 页面 spec 模板与单元测试 |
| `scan_sensitive.py` | 纯标准库的本地敏感信息闸门示例：凭据、账号、路径、私有词表（词表需自备，不应提交到仓库） |

## b6manga 快速开始

环境：Python 3.10+、Pillow、NumPy、ReportLab（PDF 导出时需要）、PyMuPDF（仅验收示例需要）。Windows 下建议 PowerShell 7。

```powershell
# 从仓库根目录（tools 的上一级）运行
cd tools
pwsh -NoProfile -File .\render.ps1 -Project ..\path\to\your_project -OutDir ..\path\to\out

# 也可直接调用 Python（Linux/macOS/普通 Windows 环境）
cd tools
python -m b6manga validate --project ..\path\to\your_project
python -m b6manga build --project ..\path\to\your_project --out ..\path\to\out
python -m b6manga --help
```

一个项目是含 `book.json` 的目录。`book.json` 记录书名、作者、成品尺寸、DPI、出血与页面清单；每页是一个 JSON，可包含：

- `base_image`：已有整页底图（例如 AI 生成的空白气泡原画），后续元素叠加在其上；
- `panels`：自定义分镜框与裁切；
- `balloons`：椭圆／云朵／矩形旁白框、尖尾、竖排文本与字号自适应；
- `elements`：文本、线条、装饰、渐变、网点等；
- `pdf` / PNG 输出：按 B6 300 dpi 栅格化，并可选 JPG 压缩、角线与出血。

本仓库不附完整示例工程（避免体积膨胀）；最直接的字段参考是 `b6manga/elements.py`、`renderer.py`、`pdf.py` 与 `cli.py`，以及仓库 PDF 的构建脚本（公开版不附私有生产工程）。建议先阅读代码中的类型与校验错误信息，再建立自己的 `book.json`。

## make_page_prompt.py

```powershell
cd tools\kit
python .\make_page_prompt.py --help
python -m unittest discover -s tests -v
```

它接受“页号、镜头、人物、道具、空白气泡数量、必须避免的内容”等结构化字段，输出可直接交给图像模型的黑白整页漫画提示词。设计目标是：**只生成画面与空白气泡，不直接生成任何可读文字**——文字应由设计与字艺流程控制。

公开版保留模板与测试，但未附本作 64 页的生产 spec 与提示词原稿。

## detect_bubbles.py

```powershell
python .\detect_bubbles.py path\to\page.png --out-json out\page.detect.json --out-preview out\page.annotated.jpg
python -m unittest .\test_detect_bubbles.py -v
```

检测器只负责找出“纯白内部＋明显暗环＋接近椭圆”的空白气泡候选，**最终坐标必须逐页目检**：粘连气泡、尖刺、云朵、触边气泡或矩形旁白可能漏检或边界偏移。生产流程中，每条对白由字艺师按实际画面语境映射并校验。

## scan_sensitive.py

```powershell
python .\scan_sensitive.py --help
python .\scan_sensitive.py --fail-on medium path\to\release
# 若要启用真实个人/内部词表（绝不要把该词表放进公开仓库）：
python .\scan_sensitive.py --require-denylist --denylist path\to\private_denylist.json --quiet path\to\release
```

它是纯标准库、只读、无网络的本地检查器，输出只报告类别、文件、行号与计数，不回显敏感命中值。请将它放在 CI 或发布前手动运行。

## 许可

MIT License（见仓库根目录 [LICENSE](../LICENSE)）。工具按“现状”提供，不作任何明示或默示担保；用于重要出版、印刷或生产场景前请自行验证。

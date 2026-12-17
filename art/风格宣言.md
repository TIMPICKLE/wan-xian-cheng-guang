# 《万线成光》画风与角色试画定稿 · style_pilot.md

| 项 | 内容 |
|---|---|
| 版本 | **v1.1 · 已冻结（FROZEN；t7 隐私修订：主角正式定名沈渡 Shen Du）** |
| 负责 | art-director（角色设计与分镜导演） |
| 任务 | t3 [t-style-pilot] 画风与角色试画：建立统一漫画视觉识别；t7 隐私修订：主角定名沈渡（Shen Du）并全量替换美术规范与提示词工具中的命名 |
| 固化日期 | 2026-12-17 |
| 修订记录 | v1.1 / t7（2026-12-17）：主角正式定名**沈渡（Shen Du）**；`ANCHOR_SHENDU` 提示词加入虚构姓名与 late twenties 措辞并保留全部外形锚点；常量/别名/文档/文件名同步，图片资产不重画。另同步 t5 队长裁定与母题验证状态（§3.2、§3.3、§9）。 |
| 出图工具 | `generate_image`（单模型 `uih-oi-2`，网关无 seed / negative_prompt / 参考图入参，全部约束必须写进正向提示词） |
| 写入范围 | 仅 `manga/03_art/**`；未改动 captain 的 `manga/00_captain/**` 及任何他人文件 |
| 适用 | 全书约 50 页黑白正文、角色设定、彩色封面与宣传图；后续全书分镜/每页提示词以本文件为唯一画风依据 |

> **一句话结论**：采用「**青年向写实日漫 · G 笔墨线 + 细排线 + 灰网点 + 高对比黑白**」为全书正文画风；**每页直接生成完整黑白漫画页（含空白气泡、零文字、日漫右起阅读顺序）→ 后期统一叠中文竖排文字/页码/拟声字**。主角、AI 伙伴、橘猫的锚点与提示词块在本文件 §3–§4 冻结，后续每页提示词原样拼接，不得改写锚点形容。

---

## 0. 冻结要点速查（给制作/分镜直接引用）

1. **画风**：`detailed seinen manga` 路线（日式青年/青年向写实漫画）。G 笔线稿有粗细变化、暗部用交叉排线 + 灰网点、大面积实黑、电影感明暗与光源；不要纯白平涂的少女漫/简笔少年漫，也不要全彩/水彩/3D 渲染。
2. **正文页面**：`quality=high`，`size=1024x1536` 竖构图，一次出一整页，3–4 格已验证；气泡写“完全空白、黑描边白底、带尾巴”，正文写“**绝不出现任何文字**”；屏幕只画抽象发光横条，不画可读字符。
3. **主角沈渡（Shen Du）**：20 多岁后期（近三十岁）中国青年开发者**沈渡**（英文 **Shen Du**，完全虚构角色名）；蓬乱短黑发 + 长刘海 + 一撮呆毛；细圆框金属眼镜；左眼下方小痣；宽大深炭黑连帽衫（袖口推到前臂、两根抽绳）；深色直筒长裤 + 白色帆布鞋；左腕细编织线手绳（彩图正红，黑白图为亮色细线）。姓名只用于提示词身份锚定，**不得作为画面文字/姓名牌/屏幕字样出现**。
4. **AI 伙伴「络」**（正式角色名）：**织线光灵 · 折纸鹤形态**——半透明折纸翼带细密织线/麻叶纹镂空，**星形双眼**、**胸口四芒星光核**、**尾翼散开为发光丝带**，可有三环线冠；光体为月白暖金，夜晚黑底以白线为主；**不是人形、不是机器人**。正文内页只用**线框织网版**（见 §3.2、§9 R1）。
5. **橘猫「橘子」**：橘色虎斑猫（圆脸、鲭鱼纹）；黑白页中模型自然画成浅灰虎斑，属预期，不必强求“橘色”。
6. **彩色**：只用于封面/彩页/宣发。色调 = 午夜靛蓝夜空 + 暖琥珀台灯 + 月白星辉 + **正红玫瑰/手绳作唯一高饱和暖色焦点** + 八色光丝。

---

## 1. 定稿资产清单（官方引用路径）

| 用途 | 路径（相对工作区根） | 实测尺寸 | 生成参数 | 验收结论 |
|---|---|---|---|---|
| **主角设定参考图（定稿）** | `manga/03_art/chars/shendu_sheet_v1.png` | 1536×1024 | uih-oi-2 / high / size=1536x1024 | **通过**。白底四视图（正面、3/4、侧面、背面）+ 右侧三表情（平静、微笑、坚定）。发型、圆框眼镜、连帽衫抽绳、左眼下小痣、左腕手绳均可辨；后背视图手绳出现在另一侧，属小瑕疵，见 §6 容差 |
| **AI 伙伴设定参考图（定稿）** | `manga/03_art/chars/luo_companion_ref_v1.png` | 1536×1024 | uih-oi-2 / high / size=1024x1536（模型自动改为横构图，原件同 `explore/companion_concept_crane.png`，sha256 相同） | **通过（推荐）**。织线网格折纸鹤：星形眼、胸口四芒星光核、三环线冠、尾后丝带解卷为星座连线；黑底白线发光质感极佳。窗外满月、键盘笔记本、绿植、马克杯、书堆俱全 |
| **黑白漫画试页（定稿）** | `manga/03_art/pages/test_page_v1.png` | 1024×1536 | uih-oi-2 / high / size=1024x1536 | **通过**。4 格不规则布局（顶部横格→中左特写＋中右发光鹤→底部大格）；**3 个全空白气泡（含尾巴、位置符合指定格）**；**全图零可读文字**；屏幕为抽象发光横条；沈渡跨格可辨；橘猫在末格抬头望鹤；伸出的手掌结构可接受 |
| **彩色封面气氛图（定稿方向）** | `manga/03_art/cover/cover_color_v1.png` | 1024×1536 | uih-oi-2 / high / size=1024x1536 | **通过**。沈渡半身（乱黑发、细圆框眼镜、深色连帽衫、腕上红绳）、熟睡橘猫、玻璃瓶红玫瑰与落瓣、窗外雪山、夜空星图、远处六边形网关拱桥、八色光丝汇成折纸鹤、胸口四芒星；无文字。标题区见 §5.4 |
| 探索：A 风（精细排线·高） | `manga/03_art/explore/shendu_A_seinen_ink_hi.png` | 1024×1536 | high / 1024x1536 | 精致铅笔/铜版画感插画，排线极细但偏“插画/同人封面”，网点和漫画分镜感弱于主推方案 |
| 探索：A 风（中） | `manga/03_art/explore/shendu_A_seinen_ink_med.png` | **887×1774** | medium / 请求 1024x1536 | 构图相似略瘦长，线条更稀；**medium 返回了非标准长宽比**，不用于量产 |
| 探索：B 风（干净 G 笔·高） | `manga/03_art/explore/shendu_B_clean_line_hi.png` | 1024×1536 | high / 1024x1536 | 干净利落、平涂网点、最“标准日漫”；黑白对比清爽，但暗部氛围与电影感弱于主推的 A×B 混合（见 §2.1） |
| 探索：B 风（低） | `manga/03_art/explore/shendu_B_clean_line_low.png` | 1024×1536 | low / 1024x1536 | 与 B 高在 2× 放大下几乎不可分（构图/姿态/五官/小痣全部保留），仅线条与布料纹理略软、文件小约 21%。**low 可作白底单人草图/试构图，不用于成稿页** |
| 探索：伙伴概念原图 | `manga/03_art/explore/companion_concept_crane.png` | 1536×1024 | high | 与定稿 `chars/luo_companion_ref_v1.png` 为同一文件副本 |
| 放大质检切片（证据） | `manga/03_art/explore/crops/*.png` | — | 由定稿图裁切，未重绘 | `testpage_panel1/3/4`、`B_hi_face_x2` vs `B_low_face_x2`、`A_hi_face_x2`、`cover_face_cat`、`cover_crane` 等 |
| 参考：队长风格 pilot | `manga/00_captain/pilot/page-style-a.png`、`panel-style-b.png`、`page-bubbles-test.png`、`page-style-b.png` | 约 1052×1494 等 | 队长产出，非本任务写入 | 与本文档互相印证：完整页直出可行；其纸鹤偏“花纹和纸折纸＋星形眼＋丝带尾”，与本文件 §3.2 的锚点合并冻结 |

---

## 2. 模型输出质量对比（实测记录）

> 全部为 `uih-oi-2` 经 `generate_image` 单次文生图，无参考图/无 seed。以下判断基于整图目视 + 原尺寸/2× 切片检查；Laplacian 方差仅作锐度旁证，不等于画质评分。黑白图平均通道饱和度（0–255）0.3–1.4，确认为中性灰阶；彩封 58.8，确为全彩。

### 2.1 画风方向 A vs B vs 主推（A×B 混合）

| 维度 | A：精细排线写实（`shendu_A_*`） | B：干净 G 笔平涂（`shendu_B_*`） | **主推：A×B 混合（`test_page_v1` 实际风格）** |
|---|---|---|---|
| 线条 | 极细钢笔/铅笔式排线，几乎无粗墨线 | 明确 G 笔粗线、粗细变化强、少量排线 | G 笔轮廓 + 细排线塑体积，粗细兼备 |
| 暗部 | 密集交叉排线，灰阶细腻，偏插画 | 平涂灰网点 + 实黑，简洁 | 交叉排线 + 灰网点 + 深实黑，电影感 |
| 第一眼气质 | 精致、温柔、偏轻小说插画/封面 | 清爽、标准周刊漫画 | **青年向写实日漫（seinen）**，既有墨线力量也有光影氛围 |
| 跨格/跨页稳定性 | 排线密度易随光线漂移 | 最稳定、最易保持干净 | 已在一页 4 格内保持统一；依赖 §4 固定提示词块 |
| 与队长 pilot 的连续性 | 接近 `panel-style-b` 的细腻 | 接近 `page-style-a` 的墨线 | **与 `page-style-a` / `page-bubbles-test` 同气气质，可直接混编** |
| 结论 | 适合作为单幅插画/角色设定图风格（官方设定图 `shendu_sheet_v1` 即此路线） | 适合需要极干净线稿的说明页/Q 版附录 | **正文 50 页统一采用此混合风格，提示词见 `STYLE_BW_PAGE`** |

- A 风高图 Laplacian 方差 1421.8 高于 B 高 876.4，说明排线细节多；但“细节多”不等于适合分镜——A 风单人图好看，用来画夜戏/发光线时会损失“漫画墨线”辨识度。
- 官方角色表 `shendu_sheet_v1.png` 用的是“seinen 墨线 + 网点 + 克制排线”的设定图提示词（见 §4.6），成品是**设定图与正文都能衔接**的折中；正文页仍以 `STYLE_BW_PAGE` 的句式为唯一标准。

### 2.2 质量档位（quality）对比

| 档位 | 测试 | 实测尺寸 | 观察 | 用途建议 |
|---|---|---|---|---|
| `high` | A_hi、B_hi、设定表、伙伴、试页、封面（6 次） | 5 次精确匹配请求宽高（1024×1536 或 1536×1024）；**1 次（伙伴）请求竖图却返回 1536×1024 横图** | 线条、网点、光效最完整；页面结构（格线、气泡、留白）最可靠 | **正文页、封面、设定图一律 high** |
| `medium` | A_med | **887×1774**（请求 1024×1536） | 画质仍不错但长宽比变为 ≈1:2 窄长条，排线变稀 | **不用于量产**：尺寸不可控会破坏版式 |
| `low` | B_low | 1024×1536（匹配） | 2× 放大下与 B_hi 几乎难分；发丝高光、衣褶纹理略软；平均饱和度更低（0.28） | 可用于白底单人草稿/试构图/内部比稿；**成稿页不用 low**（未测 low 出完整页的气泡/格线稳定性，不冒险） |

**强制动作**：每次生成后用程序读回真实宽高与饱和度并存档（本任务已用 System.Drawing + Pillow 双重复核）；不假设请求尺寸一定生效。

### 2.3 专项验证结果（对应队长四点要求）

1. **空白气泡与不规则多格布局——可控（高置信）**
   - 本任务 `test_page_v1.png`：请求“4 格不规则布局 + 3 个完全空白气泡（指定在第 1、3、4 格）” → 实际正好 4 格（顶横、中左高窄、中右高窄、底大横格，中缝带斜切动感）、正好 3 个气泡、全部纯白无字、黑描边、各带指向尾巴、分别位于指定格；无多画/漏画。
   - 队长 `page-bubbles-test.png`：请求 3 格 + 4 个空白气泡 → 同样精确满足。
   - 位置与尾巴：气泡在指定格内，但**格内精确坐标、尾巴指向哪位说话者只能“大致正确”**（试页顶部气泡尾巴朝沈渡方向，合理；尺寸偏大）。后期叠字时如需调整气泡位置，建议在生图提示词里写清“气泡位于该格左上/右下、尾巴指向谁”。
   - 已验证 3–4 格/页；**5 格及以上、斜格/出血格/跨页大构图尚未验证**，首次使用须单独 QA。
2. **角色跨页一致性——强，但非像素级（需固定锚点 + 逐页 QA）**
   - 证据：同一段英文锚点先后生成了 A_hi、A_med、B_hi、B_low、`shendu_sheet_v1`、`test_page_v1`、`cover_color_v1`：无论写实排线、干净线稿还是全彩，都能稳定得到“蓬乱短黑发 + 细圆框眼镜 + 深色宽大连帽衫”的同一位青年；`test_page_v1` 的中左特写与底格仰视、封面半身均一眼可辨同一人。
   - 已知漂移：底格仰视时发量更蓬松卷曲；部分图手绳从设定图的左腕漂到画面另一侧；眼镜框粗细在高光/逆光下变细；抽绳偶尔省略；小痣在远景/侧脸常不显示。**应对**：每页重复完整 `ANCHOR_SHENDU`；手绳/小痣只作“近景加分项”，不承担剧情关键；每页出图后人工比对。
   - 局限：本任务只定稿了 1 张完整试页（其余为单人/封面/设定），**全书 50 页的逐页一致性必须在每页生成时按 §6 QA 表逐项验收**。队长 pilot 的 `page-style-a` 与 `page-bubbles-test` 已显示跨页一致性良好，可作正例。
3. **彩色封面同角色还原度——高**
   - `cover_color_v1.png`：主角保留乱黑发、细圆框眼镜、深色连帽衫、腕上红绳；橘猫在彩图中自然恢复橘白毛色；画风自动切到“动画电影 key visual”级厚涂绘本感（不是黑白墨线上色），用作封面成立。
   - 彩色伙伴与黑白稿的差异：彩图鹤为**多面切割水晶质感折纸 + 樱花/花纹镂空**（与队长 pilot 的“花纹和纸折纸鹤”不谋而合），而非设定图的线框网格；已统一解释见 §3.2“材质变体规则”。
4. **输出尺寸与 B6 适配——可控但需规范化**
   - 日本单行本 B6 成品 128×182 mm，宽高比 **0.703**；队长 pilot 实测 1052×1494、1054×1492（≈0.704–0.706）已接近 B6；本任务竖图母版 1024×1536（0.667）更窄长，**不能直接拉伸**，须按 §5.2 规范适配。
   - 目录与版式规范见 §5。

---

## 3. 角色与色彩锚点（冻结）

### 3.1 沈渡（Shen Du）— 主角（青年开发者）

**设计定位**：20 多岁后期（近三十岁）的中国青年软件开发者，正式定名**沈渡**（英文 **Shen Du**，完全虚构角色名；仅用于提示词身份锚定，不得画成画面内的姓名文字/工牌/屏幕字样）。清瘦、安静、略带疲惫的温柔；不是热血少年，也不是油滑精英。日常状态：松垮连帽衫、手插兜、微驼背；被光吸引时会抬头、微张嘴、眼睛发亮。

| # | 锚点 | 冻结描述（中文） | 英文提示词用词 | 必需场景 | 容差/备注 |
|---|---|---|---|---|---|
| A0 | 姓名（仅提示词） | 沈渡（英文 Shen Du，完全虚构） | named Shen Du, a software developer | 所有页锚点 | 仅用于提示词身份锚定；画面内不得出现姓名文字、姓名牌或屏幕字样（零文字 QA 不变） |
| A1 | 年龄气质 | 20 多岁后期（近三十岁）中国青年，清瘦，书卷气，温和内敛 | a young Chinese man in his late twenties named Shen Du, a software developer, lean build, calm gentle dark eyes | 所有 | 不画成少年或中年大叔 |
| A2 | 发型 | 蓬乱短黑发，长而不齐的刘海垂过额头，头顶一撮翘起的呆毛 | messy short black hair with long uneven fringe falling over forehead, one small cowlick | 所有 | 仰视/逆光时发量可略蓬；黑白图实黑发块 + 白色高光带 |
| A3 | 眼镜 | 细金属圆框眼镜（银色细边） | thin round wire-rimmed glasses | 所有露脸镜头 | 框不可变粗黑方框或墨镜；侧后视角可只见镜腿 |
| A4 | 面部记号 | 左眼下方、颧骨上方一颗小痣 | a tiny mole below his left eye | 正/侧脸近景 | 远景可无；不要强求成“泪痣妆容” |
| A5 | 上装 | 宽大深炭黑/炭灰色套头连帽衫，袖子推到前臂，两根抽绳垂在胸前 | oversized charcoal-black pullover hoodie, sleeves pushed up to the forearms, two drawstrings hanging | 所有 | 主色为深炭黑，靠排线/网点显褶皱；抽绳常保留 |
| A6 | 下装鞋 | 深色宽松直筒长裤、素白帆布鞋 | straight dark loose trousers, plain white canvas sneakers | 全身镜头 | 裤脚可有堆叠褶皱 |
| A7 | 腕上信物 | 左腕一根细编织线手绳，末端小绳结；彩图为**正红色**，黑白图表现为亮色细线/浅灰细带 | a thin woven thread bracelet tied around his left wrist with a tiny knot (red in color art) | 手部特写/半身/全身 | 设定表背影与个别图会漂到另一腕——不承担左右手剧情；黑白图不强调“红色” |
| A8 | 表演基调 | 专注时安静屏息；惊叹时眼神柔和、嘴唇微张；对孩子/猫/玫瑰温柔；面对告警时眉心收紧但克制 | quiet wonder, gentle tired eyes, restrained determination | 表演提示 | 避免夸张颜艺；情绪靠眼神、手部与光影 |

**黑白表现**：皮肤留白 + 轻网点/排线阴影；头发、连帽衫、长裤为大面积实黑/深灰网点，用白色高光带与褶皱排线透气；眼镜框用细亮线，镜片反光可映出屏幕横条或星点。  
**彩色表现（仅封面/彩页）**：肤色暖杏；发色乌黑带暖棕环境高光；连帽衫为带环境色的深炭蓝灰；眼镜细金/银边；手绳正红（#E2493F）。

### 3.2 AI 伙伴「络」— 织线光灵 · 折纸鹤形态

> **正式角色名「络」**（取“联络/脉络/织络”之意；已由队长/剧本采纳，提示词中只用外观描述，不要求模型生成名字）。  
> **定位**：不是人形少女、不是金属机器人、不是普通宠物——是沈渡的 AI 伙伴，由代码与光丝折成的**纸鹤形光之织灵**：白天像一只安静的折纸鹤，夜里醒来时通体透光、以丝带为尾、把散落的线织成星图。

**五条核心视觉锚点**：

| # | 锚点 | 冻结描述（中文） | 英文提示词用词 | 容差/备注 |
|---|---|---|---|---|
| L1 | 轮廓 | 经典日本折纸鹤（orizuru）剪影：尖喙、折颈、三角折翼、折尾；悬浮/振翅/栖落 | classic Japanese origami paper crane (orizuru) silhouette, folded neck, pointed beak, triangular folded wings | 任何状态都必须一眼是折纸鹤，不能变成真鸟或昆虫 |
| L2 | 材质 | 半透明折纸/丝纱质感，翼面与体内有细密**织线网格/麻叶纹镂空**，翼缘有发光线股抽丝 | semi-translucent folded paper wings woven from fine luminous threads, delicate thread lattice / asanoha filigree, loose thread fibers at wing edges | **材质变体规则**：夜间发光近景可呈线框/棱面水晶质感（`test_page_v1`、`cover_color_v1`）；线框网格为设定图标准，花纹/花瓣镂空为允许的装饰变体，同一页内保持一致即可 |
| L3 | 眼神 | **两只四芒星形状的亮眼**（有时可闭眼成弯线）；不是圆点豆豆眼 | two tiny four-pointed star eyes | 近景必显；远景可退化为一对亮点 |
| L4 | 星核 | 胸口折缝处一颗明亮的**四芒星光核**，像呼吸一样明暗 | a brilliant four-pointed star glowing at the center of its folded chest | 发光状态下必显；它是“光”的来源 |
| L5 | 丝带尾翼 | 从尾尖/翼缘散开数条发光**丝带光缕**，可解卷成线、织成星座/星图；彩色时呈八色虹彩 | long glowing ribbon-like threads streaming from its tail and wingtips, unraveling into constellations and a star map | 条数不固定，2–8 条皆可；不画成实心电线或金属链条 |
| L6 | 可选识别符 | 头顶三环线结小冠（设定图/概念图出现）；光晕、微尘星点 | a small crown of three thread loops on its head, sparkling dust motes | **可选**：不出现不算错；出现时增强“织灵”辨识度 |

**状态谱**：
- **休眠态**：普通的、微微发暖白光的小折纸鹤，掌心可托，星核暗到只剩一点微光；可被放在键盘边、书架、猫背上。
- **苏醒/夜光态**（主用）：通体月白—暖金发光，星眼与星核点亮，丝带流光；黑底白线/暗底强对比是它的最佳舞台。
- **织造态**（剧情高潮，待分镜展开时验证）：展开为多股光丝，与八色织线/织机/星图结合；仍保留纸鹤头颈轮廓或星核作视觉锚。
- **尺寸**：掌心大小（约 10–15 cm）到一只大鸟的翼展（约 60–80 cm，情感高潮可更夸张）；默认悬于沈渡右肩/键盘上方约一臂高处。

**黑白页画法**：暗背景用深黑渐变/星尘颗粒；鹤体以白色发光线为主，翼面叠加细密交叉线网，星核与四芒星眼用最亮的纯白 + 小十字光晕；丝带是亮白流畅曲线。若在亮背景，则以灰网点纸张 + 白色光晕表现。  
**彩色画法**：月白/珍珠白半透明折纸，暖金星核，边缘粉青虹彩折射；丝带为八色光丝（见 §3.4）。

### 3.3 橘猫「橘子」— 情感锚点

> 正式名「橘子」（英文 **Juzi**）；提示词锚点仍为 `ANCHOR_CAT`（外形描述，不含名字）。

| 锚点 | 描述 | 英文提示词 | 说明 |
|---|---|---|---|
| 外形 | 橘色虎斑猫（橘白相间），圆脸、鲭鱼纹、耳尖略圆、毛茸茸 | orange tabby cat, round face, clear mackerel stripes, soft fluffy fur | 彩图毛色为暖橘 + 奶白 |
| 黑白呈现 | 浅灰虎斑、条纹清晰、眼睛明亮；常蜷睡在键盘旁或抬头看鹤 | — | 模型在黑白色调下自然去色成灰虎斑，属正确表现；不要写成“gray cat”（彩图会丢橘色） |
| 行为 | 团在桌角/沈渡肘边/书堆旁睡觉；重要时刻抬头望鹤或蹭手；安静、不抢戏 | curled up asleep beside the laptop, or sitting awake looking up at the crane | 由剧本决定每次入镜，提示词按页指定姿态 |

### 3.4 八色织线色谱（美术提案；与剧本主题映射待队长/剧本确认）

| 序号 | 名称 | HEX | 建议意象（提案） |
|---|---|---|---|
| 1 | 靛蓝 | `#2A3F8F` | 代码/逻辑的深海 |
| 2 | 青碧 | `#18A6A6` | 数据流·网关 |
| 3 | 翠绿 | `#3FB36B` | 模型生长·新芽 |
| 4 | 琥珀金 | `#F5B432` | 报表洞察·灯火 |
| 5 | 朱红 | `#E2493F` | 告警·心跳·玫瑰 |
| 6 | 紫藤 | `#8B6FD6` | 记忆·上下文 |
| 7 | 桃粉 | `#F58C9B` | 共情·照护·医疗温度 |
| 8 | 月白 | `#F4F1E4` | 光本身·AI 伙伴与星辉 |

**主色关系**：夜 `#0C1633`–`#101B3D`（午夜靛蓝）｜星辉/光丝高光 `#FFF4D6`–`#FFFFFF`｜台灯暖光 `#FFB45C`–`#F5B432`｜玫瑰/手绳 `#D7263D`–`#E2493F`（唯一高饱和暖色焦点）｜雪 `#DCE7F5` 受月光。八色丝线建议以细丝带/半透明丝束呈现，可辨色但**不要平涂成八条纯色塑料管**。

---

## 4. 固定提示词规范（copy-paste 原文，英文，禁止改写锚点句）

> 模型无独立 negative prompt 字段：禁止项以 `No ...` / `CRITICAL:` 句子放提示词末尾。每页调用 `generate_image` 时把下列积木按顺序拼成一条自包含英文提示词。

### 4.1 `ANCHOR_SHENDU`（主角沈渡 · 命名锚点，v1.1 冻结）

```text
a young Chinese man in his late twenties named Shen Du, a software developer, lean build, slightly slumped relaxed posture, messy short black hair with long uneven fringe falling over his forehead and one small cowlick, thin round wire-rimmed glasses, calm gentle dark eyes, a tiny mole below his left eye, oversized charcoal-black pullover hoodie with the sleeves pushed up to the forearms and two drawstrings hanging, straight dark loose trousers, plain white canvas sneakers, a thin woven thread bracelet tied around his left wrist with a tiny knot
```

（仅把开头身份句更新为 “a young Chinese man in his late twenties named Shen Du, a software developer”，其后全部外形锚点与 v1.0 逐字相同。姓名只作身份锚定；**画面内不得出现 “Shen Du” 或任何姓名文字/姓名牌/屏幕字样**，零文字条款照旧。）

### 4.2 `ANCHOR_LUO`（AI 伙伴·织线光灵折纸鹤）

```text
a small magical origami paper crane spirit woven from light and thread, classic folded paper crane silhouette with folded neck and pointed beak, semi-translucent folded paper wings made of fine woven luminous threads with delicate lattice filigree, two tiny bright four-pointed star eyes, a brilliant four-pointed star glowing at the center of its chest, long glowing ribbon-like threads streaming from its tail and wingtips and unraveling into constellations, a small crown of three thread loops on its head, sparkling light dust
```

（非发光/休眠场景把开头改为 `a small plain white folded origami paper crane with a faint warm glow at the center of its chest and tiny star-shaped eyes`。彩页可加 `shimmering pearl-white translucent paper, iridescent edges, warm golden star core, ribbons in eight jewel colors`。）

### 4.3 `ANCHOR_CAT`

```text
an orange tabby cat with a round face and clear mackerel stripes, soft fluffy fur
```

（黑白页保持 `orange tabby` 措辞，模型会自动灰阶化为浅灰虎斑；姿态按页另行指定，如 `curled up asleep on the desk beside the laptop` / `sitting awake, looking up at the crane`。）

### 4.4 `STYLE_BW_PAGE`（正文黑白页主风格，冻结）

```text
Black-and-white Japanese seinen manga page, drawn with G-pen ink linework, fine cross-hatching, gray screentone and deep solid blacks, realistic young-adult proportions, expressive faces, cinematic lighting and atmosphere, high contrast monochrome, absolutely no color.
```

### 4.5 `PAGE_HARNESS`（整页生成规范句，冻结）

```text
One complete black-and-white Japanese seinen manga page, full page, [N] panels in an irregular dynamic layout with clean white gutters and thin black panel borders. Japanese manga reading order: right to left, top to bottom. [PANEL DESCRIPTIONS: for each panel state position/size, shot type, who and what, light source, and which character speaks if a bubble is placed there.] Include [K] completely EMPTY blank speech bubbles with clean white interiors and black outlines and pointed tails — one in [panel X], one in [panel Y] ... The bubbles must be absolutely blank with nothing written inside. CRITICAL: absolutely NO text of any kind anywhere in the image — no letters, no words, no numbers, no captions, no sound effects, no signatures, no watermarks. All computer screens show only abstract glowing horizontal lines and rectangles, not readable characters. Leave a clean white outer margin of about 5% of the page height around the panel borders, and keep the bottom outer corner free of important details for the page number.
```

（中括号处为每页变量；已验证的 v1 没有写“reading order / 5% margin / 页码留白”三句仍然成功，自 v2 起作为标准条款加入。）

### 4.6 官方设定图提示词（`chars/shendu_sheet_v1.png` · v1.1 命名锚点版，供重出或追加表情/服装用）

```text
Black-and-white Japanese seinen manga character design reference sheet on a pure white background, clean layout with no text labels. The SAME young Chinese man in his late twenties named Shen Du, a software developer, shown in multiple views side by side: full-body standing front view, full-body three-quarter view, full-body side view, and back view, plus a row of three head-and-shoulder expression portraits (calm neutral, gentle warm smile, determined serious). He has a lean build, slightly slumped relaxed posture, messy short black hair with a long uneven fringe over his forehead and one small cowlick, thin round wire-rimmed glasses, calm dark eyes, a tiny mole below his left eye. He wears an oversized charcoal-black pullover hoodie with sleeves pushed up to the forearms and drawstrings hanging, straight dark trousers and plain sneakers. A thin woven thread bracelet tied around his left wrist. STYLE: detailed seinen manga ink drawing, G-pen linework with varied weight, gray screentone shading, restrained cross-hatching, crisp solid blacks, realistic young-adult proportions, consistent face across every view. Monochrome black and white only. NO text, no letters, no numbers, no labels, no watermark.
```
参数：`quality=high`, `size=1536x1024`。

> 注：`chars/shendu_sheet_v1.png` 为 t3 已验收成图，t7 仅做文件名与文档脱敏，**不重画**；上方提示词已同步虚构姓名 “Shen Du” 与 late twenties 措辞并保留全部外形锚点，供今后重出或追加表情/服装使用。画面内仍禁止任何姓名文字或标签。

### 4.7 AI 伙伴设定图提示词（`chars/luo_companion_ref_v1.png` 原文）

```text
Black-and-white Japanese manga concept illustration: a magical AI companion spirit, a small luminous origami paper crane woven from light and thread, hovering above an open laptop keyboard in a dark room at night. Its folded paper wings are semi-translucent, made of fine woven luminous threads like silk gauze, with visible loom-warp lines. Inside its folded chest glows a small four-pointed star. Its eyes are two tiny bright star shapes. Its neck is folded like classic origami, on its head sits a small crown-like crest of three thread loops. From its tail trail several long glowing ribbons of light thread that unravel and curl through the air, beginning to weave into a delicate star map. Fine detailed seinen manga ink drawing, G-pen linework, cross-hatching in the shadows, screentone, deep black background with white glow, sparkling dust motes. Monochrome only, black and white. No text, no letters, no watermark.
```
参数：`quality=high`, `size=1024x1536`（实际输出 1536×1024，横构图可用；若必须竖构图，需在提示词开头强调 `vertical portrait composition` 并预留重试）。

### 4.8 彩色封面提示词（`cover/cover_color_v1.png` · v1.1 命名锚点版，封面 v2 可在此基础微调标题留白与“织线感”）

```text
Luminous full-color Japanese anime film key visual, vertical portrait book cover illustration, no text. A young Chinese man in his late twenties named Shen Du, a software developer, sits at a wooden desk by a large window at night: messy short black hair with long fringe, thin round wire-rimmed glasses glinting with light, gentle awe in his eyes, oversized charcoal hoodie with sleeves pushed up to the forearms, a thin red thread bracelet on his left wrist. An orange tabby cat sleeps curled at his elbow. From his open laptop, hundreds of glowing threads in eight jewel colors — indigo, teal, gold, vermilion red, violet, sky blue, coral pink and luminous white — pour upward like a river of light, swirl across the room and weave into a gigantic translucent origami paper crane made of light hovering above him, its breast a brilliant four-pointed star, its trailing ribbons turning into constellations and a swirling star map. Through the window, a majestic snow-capped mountain under a deep midnight-blue starry sky. On the desk a single deep red rose stands in a glass vase with dew and one falling petal; books, mug, plants. Subtle hexagonal gateway arch bridge silhouette far in the starry distance among the threads. Upper area kept as calm dark indigo night sky with small stars, room for title typography. Rich painterly anime style with refined ink lineart, glowing rim light, deep indigo and warm amber palette, crimson accent, cinematic composition, extremely detailed. Absolutely no text, no letters, no title, no watermark, no logo.
```
参数：`quality=high`, `size=1024x1536`。

> 注：`cover/cover_color_v1.png` 为 t3 成图，不重画；上方提示词已同步虚构姓名 “Shen Du” 与 late twenties 措辞并保留全部外形锚点，供封面 v2 使用。

### 4.9 试页 `pages/test_page_v1.png` 完整原文（**页面提示词的黄金范例**，已实测通过）

```text
One complete black-and-white Japanese seinen manga page, full page, 4 panels in an irregular dynamic layout with clean white gutters and thin black panel borders, drawn with G-pen ink, fine cross-hatching, gray screentone and deep solid blacks. 
Panel 1 (top, wide horizontal band): night interior of a small cluttered apartment, rain streaking the window with blurred city lights; a young Chinese man in his early twenties with messy short black hair and thin round wire-rimmed glasses, wearing an oversized charcoal hoodie, seen from behind sitting at a desk typing on a laptop; an orange tabby cat curled asleep on the desk beside stacked books and a ceramic mug; warm desk lamp glow. 
Panel 2 (middle left, tall narrow panel): close-up of his face in three-quarter profile, eyes focused, round glasses reflecting horizontal lines of light from the laptop screen. 
Panel 3 (middle right, tall panel): a luminous white origami paper crane woven from glowing threads rising out of the laptop screen, a tiny four-pointed star glowing in its chest, long ribbon-like threads trailing behind it like a comet tail. 
Panel 4 (bottom, large wide panel): the glowing woven-paper crane hovering above his open upturned hand, trailing threads that weave a small star map in the dark air; he gazes up in quiet wonder, the tabby cat awake beside the laptop watching too. 
Include three completely EMPTY blank speech bubbles with clean white interiors and black outlines — one in panel 1, one in panel 3, one in panel 4. The bubbles must be absolutely blank with nothing written inside. 
CRITICAL: absolutely NO text of any kind anywhere in the image — no letters, no words, no numbers, no captions, no sound effects, no signatures, no watermarks. Laptop screen shows only abstract glowing lines and rectangles, not readable characters.
```
参数：`quality=high`, `size=1024x1536`。  
**注**：v1 中“中左=沈渡特写、中右=纸鹤”按日漫右起顺序应先读中右再读中左；v1 两格皆可独立成景故不影响阅读。后续页面须**按日漫右起顺序书写 panel 1→N**，并在 `PAGE_HARNESS` 明示 `Japanese manga reading order: right to left, top to bottom`。

> 存档说明：§4.9 为 t3 原始试页提示词原文（当时尚未写入角色名与阅读顺序条款），成品 `pages/test_page_v1.png` 已验收、不重画；**自 v1.1 起所有新页面一律由 `kit/make_page_prompt.py` 注入 `ANCHOR_SHENDU` 命名锚点**，不得沿用这里的“unnamed / early twenties”旧写法。

### 4.10 提示词拼装顺序（每页照抄）

```text
[STYLE_BW_PAGE]
[PAGE_HARNESS：页型 + 阅读顺序 + 逐格描述（人物格内直接嵌入 ANCHOR_SHENDU / ANCHOR_LUO / ANCHOR_CAT 原文）+ 气泡数量与所在格]
```

- 对白文本**不要**写进生图提示词（模型会试图画字）；只写“谁在这一格说话/气泡在哪一格”。
- 每页必须重新完整粘贴锚点，不能写“same man as before”。
- 一页只聚焦 1 个主视觉大格 + 2–3 个叙事小格；人物近景与远景交替。

---

## 5. 页面生成与 B6 成书规范

### 5.1 已验证的页面规格
- **母版**：竖构图 `size=1024x1536`、`quality=high`、`n=1`，PNG。实测高 fidelity 出图 6 次中 5 次严格匹配请求尺寸。
- **验证范围**：黑白整页、3–4 格、每页 2–4 个空白气泡、含空白气泡的指定格、屏幕抽象化、零文字。队长侧 3 格 4 气泡同样通过。
- **未验证、量产时需先小样测试**：5 格以上/跨页/斜切格/无格线出血页；思考气泡、旁白框、拟声字（建议全部后期叠加或避开）；单页出现 3 位以上角色；直出中文标题/对白（**不依赖模型排字**）。

### 5.2 B6 适配（128×182 mm，比例 0.703）
| 方案 | 步骤 | 效果 | 建议 |
|---|---|---|---|
| **A. 安全默认（无裁切）** | 母版 1024×1536 等比缩放至高 1494 → 996×1494；居中放入 1052×1494（≈B6 像素）白底画布，左右各留 28 px 白边 | 不裁任何画面，左右出现约 2.7% 的干净白页边 | **v1 试页及未按 5% 外白边规范生成的页面一律用 A** |
| B. 满版（需按规范提示词生成） | 生图时要求四周约 5% 外白边；母版放大到宽 1052（高 1578）后上下各裁 42 px → 1052×1494 | 满版无白条 | 自 v2 起按 §4.5 生成时可用；裁前检查边框/气泡未进入上下 42 px |
| C. 直接请求 B6 比例尺寸 | 请求 `1052x1494` 等；队长 pilot 已见 1052×1494、1054×1492 输出 | 若命中可省去缩放 | **本任务未测，待验证**；每次仍须读回实测尺寸，非 0.70 比例就走 A/B |
- **印刷分辨率**：B6@300dpi = 1512×2150 px。AI 母版 1024×1536 在 B6 上约 203 dpi，电子版/PDF 足够；若交付印刷，建议统一 Lanczos 放大 1.44× 或先试 `size=1512x2150`（**未验证，待定**）。不要拉伸变形。
- **禁止**：非等比缩放、把 1024×1536 直接硬塞进 128×182、对 medium 档 887×1774 结果做版式。

### 5.3 全页成稿流程（50 页路线）
1. **分镜/页提示词**：按本文件锚点与拼装顺序落成每页英文提示词（含格数、每格景别/主体/光/气泡）。
2. **生图**：`generate_image(prompt, size="1024x1536", quality="high")` → 输出至 `manga/03_art/pages/`（或制作工程师约定的成稿目录）。
3. **逐页 QA**（§6 清单）：读回尺寸/饱和度 → 目视 + 放大检查气泡与文字残留 → 核角色锚点/手部/格序。
4. **重试**：仅对不合格页重出，把缺陷写进提示词（如“the cat is missing in panel 4 — show the orange tabby cat clearly sitting at bottom right”；“no lettering on the laptop screen”）。建议单页最多 2 次重试，仍不合格则降级为“简化构图/减少一格/拆页”。
5. **选片归档**：保留 final 与备选；记录每页实际尺寸与提示词版本。
6. **后期**（统一在此阶段加字）：叠中文竖排对白、旁白、页码、拟声字；按 §5.2 规整为 B6 画布。

### 5.4 后期叠字与封面标题
- **对白**：竖排中文，列从右向左；字体建议（后期选型，待制作工程师确认可用字体）：对白用思源宋体/明体风格或手写感圆体，旁白用宋体加细框；字号按气泡内径适配。试页三枚气泡在 1024×1536 母版上直径约 **160–200 px**，建议每泡竖排 **不超过 3 列、每列 5–7 字（约 12–24 字）**；长对白拆成两泡或跨格，叠字前逐泡量内径。气泡尾部只作“说话者归属”的粗略线索，如与台词说话人不符，可在后期重绘尾巴/移动气泡（属正常工序）。
- **页码**：母版不生成页码；后期统一放在下方外侧角（右起订口在右时，页码在底外角，具体由版式规范定）。§4.5 已要求留出底部外角。
- **拟声字/效果字**：由后期美术字/手写绘制，不要求模型生成。
- **封面标题**：`cover_color_v1.png` 上方已有深靛蓝夜空，但折纸鹤左翼尖与右翼上缘伸入上部区域（约画面高度 10%–34%），左上角与最顶部约 0–9% 高度、左侧 0–30% 宽度相对干净。建议：**书名《万线成光》用后期竖排大字叠在左上/右上夜空格，必要时在标题后加轻微暗色渐变或描边保证可读**；不要依赖模型直出中文标题（未验证）。若需要更宽标题区，可在封面 v2 提示词强化 `keep the top quarter as calm dark indigo night sky with only small stars and no crane parts, reserved for title typography` 并重出。

---

## 6. 母题视觉词表（统一描述，供分镜/每页提示词调用）

| 母题 | 已验证情况 | 统一英文描述（建议原样使用） |
|---|---|---|
| 猫 | ✅ 多图验证（设定外：伙伴图、试页、封面） | `an orange tabby cat with a round face and clear mackerel stripes`（黑白下自动成浅灰虎斑） |
| 雪山 | ✅ 彩封背景 | `a majestic snow-capped mountain under a deep midnight-blue starry sky` |
| 红玫瑰 | ✅ 彩封玻璃瓶玫瑰与落瓣 | `a single deep red rose with dew and one falling petal standing in a clear glass vase` |
| 折纸鹤光灵 | ✅ 多次验证 | 见 `ANCHOR_LUO` |
| 六边形网关拱桥 | ⚠️ 仅彩封远景中出现“发光六边形 + 高架拱桥剪影”（小比例、待大图专项验证） | `a colossal gateway arch bridge built from interlocking glowing hexagonal segments spanning the horizon, each hexagon a luminous portal node` |
| 医疗影像圆环灯塔 | ❌ 本任务未单独试画 | `a lighthouse shaped like a giant medical imaging scanner gantry: a huge luminous ring standing on a tower by the sea, warm white light inside the ring, scanning rings pulsing outward like a beacon` |
| 织机 | ❌ 本任务未单独试画（黑白稿/织造态待首次页面验证） | `a giant old wooden loom with thousands of taut warp threads, shuttles flying, the woven cloth turning into glowing stars` |
| 八色织线 | ✅ 彩封以八色光丝/丝带形式呈现（个别色被光晕混合） | `eight jewel-colored luminous threads — indigo, teal, emerald green, amber gold, vermilion red, violet, coral pink and moon white` |
| 四路模型光河 | ❌ 未试画 | `four great rivers of light, each a different hue, flowing from four distant glowing sources across a starry sky and converging into one weaving loom / sea of stars` |
| 自动机械手 | ❌ 未试画 | `an elegant articulated robotic hand made of matte white and brushed metal with thin glowing seams at the joints, moving with gentle precision` |
| 笔记本电脑 | ✅ 试页/伙伴图/彩封 | `an open laptop`；屏幕永远只画 `abstract glowing horizontal lines and rectangles` |
| 星图 | ✅ 伙伴图、试页底格、彩封 | `a delicate star map woven from glowing threads, constellation lines linking small bright stars` |
| 书桌夜窗雨 | ✅ 试页顶格 | `night interior of a small cluttered apartment, rain streaking the window with blurred city lights, a warm desk lamp` |
| 笔筒/马克杯/书堆/绿萝 | ✅ 多图自然出现 | `stacked books, a ceramic mug, a pencil cup, a trailing pothos plant on the shelf` |

> 标 ❌/⚠️ 的母题在首次进入分镜页时，建议先各出一张单图测试并回填本表（可纳入后续分镜/每页提示词任务的验证项）。

---

## 7. 逐页 QA 清单（成稿页必须全部通过）

**技术**
- [ ] 读回真实宽高 = 请求竖图（非 887×1774 之类的变形尺寸）；PNG 可正常解码。
- [ ] 确为黑白：平均通道饱和度低（参考 < 3/255），无偏蓝/偏棕色偏；仅墨线、网点、灰阶。
- [ ] 分辨率满足目标画布（1024×1536 或按约定放大图）。

**零文字 & 气泡**
- [ ] 全图 100% 无可读文字：气泡内空白、无拟声字/签名/水印/页码；放大检查电脑屏、书脊、海报、纸箱、标牌、T 恤、杯身——只允许不可辨认的抽象横条或纯色块。
- [ ] 气泡数量与所在格符合本页脚本；形状为黑描边白底 + 尾巴；无重叠遮挡重要面部/玫瑰/星核；内径够放台词（§5.4）。
- [ ] 气泡位置若与说话者不符，已在提示词或后期处理。

**版式**
- [ ] 格数正确、分隔白缝干净、无错位/缺边/多余碎格；阅读顺序符合日漫右起（右格→左格，上→下）且与分镜叙事一致。
- [ ] 无重要细节贴近裁切/页码区（底部外角留白或低信息）。

**角色锚点（对照 §3）**
- [ ] 沈渡：乱黑发长刘海、细圆框眼镜、深炭黑连帽衫（抽绳/推袖）；近景有左眼下小痣与左腕亮色手绳；脸型/年龄与设定表一致、不失真成另一人；**画面内没有出现“Shen Du/沈渡”姓名文字、姓名牌或屏幕字样**（模型可能把提示词里的名字误画成字，见即重出或后期清理）。
- [ ] 织灵：折纸鹤剪影 + 星形眼 + 胸口四芒星核 + 丝带尾/星图；同一页内材质变体统一；不出现机器人关节/人形。
- [ ] 橘猫（若入镜）：虎斑条纹、姿态符合本页、不缺失不变异成别种动物。

**画面质量**
- [ ] 手部：五指数量与指向合理、不粘连成团；特写镜头优先重出。
- [ ] 透视/格内构图可信；人物剪影在格内可读；光源方向自洽（屏幕光冷白、台灯暖亮、星核光白）。
- [ ] 情绪与分镜意图一致（温柔惊叹 / 专注 / 克制坚定），无夸张崩坏颜艺。
- [ ] 未引入与世界观冲突的元素（真实品牌 logo、现代手机界面文字、西式奇幻盔甲等）。

**后期接口**
- [ ] 气泡内径、位置已登记，供叠字；需要重绘尾巴/移动气泡的坐标已标注。
- [ ] 若为封面/彩页：色彩符合 §3.4 主色关系；标题留白区已确认；无直出乱码。

---

## 8. 推荐风格参数（最终交付参数卡）

| 项目 | 正文黑白页 | 角色设定表 | 彩色封面/彩页 | 低成本草图（仅内部） |
|---|---|---|---|---|
| 工具/模型 | `generate_image` / `uih-oi-2` | 同左 | 同左 | 同左 |
| `quality` | **high** | **high** | **high** | low（仅白底单人/试构图） |
| `size`（请求） | **1024x1536** | **1536x1024** | **1024x1536** | 1024x1536 |
| 实测输出 | 1024×1536（高置信） | 1536×1024 | 1024×1536 | 1024×1536 |
| `n` | 1 | 1 | 1 | 1 |
| 画风块 | `STYLE_BW_PAGE` + `PAGE_HARNESS` | §4.6 | §4.8 | B 干净线稿或 A 排线单人 |
| 色彩 | 纯黑白灰 | 纯黑白灰 | 全彩（§3.4） | 黑白 |
| 文字 | 0 字；气泡全空白；后期叠中文 | 无标签 | 无字；后期叠标题 | 无字 |
| 格数 | 已验证 3–4 格；5+ 需先测 | — | — | — |
| 成书规格 | B6 128×182mm；画布 1052×1494（电子）或 1512×2150（300dpi 印刷） | — | 同左（封底另议） | — |

**固定角色锚点 = `ANCHOR_SHENDU` + `ANCHOR_LUO` + `ANCHOR_CAT`（§4.1–4.3 原文）；固定画风 = `STYLE_BW_PAGE` + `PAGE_HARNESS`（§4.4–4.5 原文）。**

---

## 9. 未决事项与风险登记

| 编号 | 事项 | 现状/建议 | 责任 |
|---|---|---|---|
| R1 | AI 伙伴材质两派：线框织网（设定图、试页、m1） vs 花纹/花瓣镂空折纸（彩封、队长 pilot） | **t5 队长已裁定**：正文内页统一锁定「线框织网版」发光折纸鹤（`ANCHOR_LUO` 单一版本）；花纹/水晶变体只用于彩色封面与宣传图。`kit/make_page_prompt.py` 已在络出场时自动追加 `LUO_BW_LOCK` 锁定句；§3.2 L2 的“变体规则”仅适用于彩封/宣发，内页按本裁定执行 | 已裁定（队长 t5） |
| R2 | 角色命名与八色丝线主题映射 | **已定名**：主角沈渡（Shen Du，完全虚构）、AI 伙伴络、橘猫橘子；八色丝线主题映射仍为美术提案，待剧本定主题后回填词表，不改外观锚点 | 命名已定；配色映射待剧本 |
| R3 | 四路模型光河、医疗影像圆环灯塔、织机、自动机械手等母题验证 | **t5 已完成**：织机+发光报表卡（m1）、圆环扫描灯塔+橙/红双告警灯+24/48 沙漏（m2）、四路灰阶光河+六边形石拱门/棱镜+宝石卡+星轨（m3）、铜色发条机械手+打勾的书+月牙沙漏+小台灯（m4）均已试画并通过；推荐英文描述与失败经验见 `kit/motif_tests.md`。仍未试画：彩页四色光河配色、严格灰度版橙红灯等 | 已验证（art-director t5）；余项首次入页前小样 |
| R4 | 5 格以上/跨页/斜格出血/旁白框/思考泡/拟声字未测 | 正文先按 3–4 格稳产；特殊页型先小样再批量 | art-director / production-designer |
| R5 | 中文标题/对白直出未测 | 路线已定为后期统一叠字，不依赖模型排字；字体与排版由制作工程师执行 | production-designer |
| R6 | 1024×1536 母版分辨率对 300dpi 印刷偏低；大尺寸请求/直接请求 B6 比例未验证 | 电子版直接用；印刷先试大尺寸或统一放大；绝不能拉伸 | production-designer / 队长 |
| R7 | 手绳左右腕、小痣、抽绳、发量蓬松度存在小幅漂移 | 已在 §2.3 记录为容差项，不承担剧情关键；近景每页强制 QA；必要时局部重出 | art-director 后续任务 |
| R8 | 试页 v1 是按“中左/中右”叙述生成，未显式写日漫右起阅读顺序 | v1 两中格各自独立成景，不影响阅读，保留为定稿；自 v2 起按 §4.5 强制写阅读顺序/安全边距/页码留白 | art-director 后续任务 |

---

*本文件 v1.1 为 t3 定稿经 t7 隐私修订后的版本；`manga/03_art/` 下图片资产为 t3/t5 定稿（t7 仅重命名文件，不重画）。任何人不得覆盖；如需 v2 请在 `manga/03_art/` 下用新文件名追加并在本文件登记。*

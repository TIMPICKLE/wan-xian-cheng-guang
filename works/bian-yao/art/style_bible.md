# 《变爻》CHANGING LINES｜美术圣经 v1.0

> 第一阶段美术交付｜2026-12-17｜美术总监 art-director  
> 作品名按工作区 README：《变爻》CHANGING LINES；新作默认私有。  
> 适用：B6 日本单行本规格（128×182 mm）约 60 页原创卡牌决斗漫画  
> 本文件是全组美术单一事实来源（Single Source of Truth）。文中角色名、怪兽名、装置名除「TIMPICKLE／T」「归零者」外均为**美术工作名**，最终以编剧定稿为准；定稿后只做全局替换，不改视觉锚点。

---

## 0. 美术宣言

**「用最热血的少年漫墨线，画最冷静的二进制宿命；让每一次分叉都长成自己的树。」**

- **不是**复刻《游戏王》的任何角色、怪兽、卡框、标志或名场面；**是**继承 1990 年代末—2000 年代初日本卡牌决斗少年漫的叙事体温：锐利大眼、夸张尖刺发型、强透视、大黑大白、夸张召唤演出、王牌登场的窒息感。
- 世界观视觉核心按任务给定口径开发：开发者 **T／TIMPICKLE**（2021 年、64 个公开仓库）的原创化身；**64 仓库 ＝ 六十四卦 ＝ 6 位二进制 ＝ 64 种可能**；源界／归档之海；卡牌决斗盘为原创的**「爻盘」**。最终设定与数值以档案研究与编剧定稿为准。
- 主题视觉化的总原则：**主角方＝生长、分叉、叠色、保留痕迹；归零者方＝留白、抹平、无面、删除细节。** 同一画面中，主角侧可有密集的枝根、网点、卡片残影；归零者侧用大面积白与整块黑、极少的线，形成「繁盛 vs 空白」的视觉对撞。

---

## 1. 风格定位与原创边界

### 1.1 可继承的高层气质

1. **手绘墨线的力度**：粗细变化明显；角色轮廓比背景粗一档；阴影用整块黑，不靠灰糊。
2. **少年漫的「脸」**：大而锐的眼、强烈的眉线、张口大喊的夸张口型、冷汗与青筋、决斗中的颜艺；但每个角色有独立的眼型、发型轮廓和服饰符号。
3. **卡牌决斗的仪式感**：抽卡／举卡／发动／连锁的固定镜头语法；卡片悬停、翻转、展开召唤环；怪兽自卡面「实体化」时有重量、冲击波、环境反馈。
4. **跨页与单格大图**：王牌降临、最后一击、转折台词使用整页单格或跨页大图；日常与说明页用稳定矩形格。
5. **背景的信息密度**：街道、室内、召唤空间都要有可读的空间层次与生活痕迹；但不能用乱码招牌或假文字凑细节。

### 1.2 禁止的「借形」

- 不描摹、不重绘、不微调任何既有作品的角色姿势、分镜、怪兽、卡框、Logo、标题字。
- 生成提示词与线稿比稿中**不写**受版权保护作品名、角色名、怪兽名；用「90 年代末少年漫卡牌决斗的墨线与演出能量」描述所需气质。
- 交稿前做「剪影测试」：角色／怪兽缩到 64 px 仍成立，且无法被认成任何既有 IP 角色。

---

## 2. 世界视觉语法：爻、比特、分叉、合并

### 2.1 「六爻 = 6-bit」的可视规则

- 一卦六画，自下而上为初爻→上爻；**实杠 ⚊ = 1（阳）**，**断杠 ⚋ = 0（阴）**。六位共 `2^6 = 64` 态，与 64 个公开仓库、六十四卦互为映射（具体映射由编剧与规则设计定稿）。
- 美术只使用**视觉语法**，不在画面里写二进制、卦名或数字：
  - 一道**断杠／实杠**是最小图形单位（UI、阵纹、卡背、怪兽胸口共用）。
  - **变爻**：一根杠从中间断开或由断合拢，伴随闪光、错位残影、纸片翻转。
  - **分叉**：一根光脉／线缆分成两股，形成树枝或代码分支的形状。
  - **合并**：两股枝脉在半空交织成一股更粗的螺旋。
- 每场关键决斗的重点格，应让读者肉眼看出「哪一爻变了」；美术负责在特写格与 UI 区留出爻位，字艺师负责叠加说明。

### 2.2 爻盘（Yao Dial）

- **形制**：左前臂上的原创机械护臂，不是卡盒，不是刃状决斗盘。六节黑白相间的叠环／杠节沿前臂纵向排列，中央可露出琥珀色光缝；腕侧有一枚圆形旋钮／爻轴；必要时六节可旋开成一道短圆环。
- **状态**：
  1. **封存**：炭黑＋象牙白哑光，只有金属反光，无发光。
  2. **启动**：六节依次亮起暖琥珀／金白缝隙，纸卡受磁吸悬浮半圈，旋钮发光。
  3. **变爻／超频**：杠节错位半格，断杠物理分开，电光青迸出，衣摆与发梢上扬；不能变成机甲翅膀或替换手臂。
- **连续性锁定**：始终在**左前臂**。正面看它在画面右侧；背面看它在画面左侧。AI 生成常把左右手画反，出图后必须检查或在交稿前镜像修正。

### 2.3 枝码卡背与卡片

- **卡背**：象牙白／暖白底，细金线（黑白页为细黑线）绘一棵「根—干—枝」树形纹章，根部有六道短杠／六个节点；不画漩涡、不使用棕橙卡框、不出现等级星。
- **卡面**：原始画稿中一律**留白或仅几何边框**。卡名、ATK/DEF、星数、效果文本、发动标识全部由字艺师后期以原创卡牌 UI 叠加。任何生成图里的乱码卡面都不可直接入书。
- **卡框**（后期）：原创细双线细框＋角部断杠／实杠记号；不复刻任何既有卡框的配色、底纹、等级星或排版。

### 2.4 源界街区（Source City）

- 一座建在「归档之海」上的**复古未来主义档案都市**：高耸的图书馆式档案塔、盘旋而上的巨型线缆榕树、高架轨道与拱桥、层叠阳台、暖色灯笼／节点灯、雨后反光的路面、漂浮的纸页与方块光粒。
- 气质偏「旧书店 × 机房 × 港町」的混合，不是霓虹赛博朋克。白天可热闹生活化，傍晚多云的天空适合大黑块与留白。
- 所有招牌、路牌、终端屏幕**不得出现可读文字**：用留白板、树形／环形／杠形几何徽记、路线图、点阵图代替。人群作为剪影与网点层次，不抢主角。

---

## 3. 黑白／彩色分工

### 3.1 分工表

| 载体 | 色彩 | 规则 |
|---|---|---|
| 60 页正文漫画 | **纯黑白墨线＋网点** | 全部日常、决斗、回忆、召唤。禁止在正文页出现彩色（除特别规定的 1–2 页卷首彩页）。 |
| 卷首彩页／彩插（如预算保留） | 彩色 | 只用于开篇或终章的情绪高点；全彩页 ≤ 2 页，需另立色指定。 |
| 单行本封面（前封／书脊／后封） | 彩色 | 高饱和、强对比；主角墨蓝／琥珀／青对归零者白／金／黑；书名与卷号由字艺师叠加。 |
| 角色／怪兽设定图 | 彩色 | 本阶段资产用途；用于统一色指定与材质，不直接当正文页。 |
| 内封／扉页／目录 | 双色或黑白 | 以六杠、树形纹章、爻盘线稿为装饰，不写乱码。 |

### 3.2 色指定（彩图与彩页用，近似值）

| 对象 | 主色 | 辅色 | 强调／发光 | 气质 |
|---|---|---|---|---|
| T／TIMPICKLE | 墨蓝 `#172643`、炭黑 `#20242C` | 象牙 `#F3EBDD`、青瓷 `#1E5962`、暗金内衬 `#C3923D` | 琥珀 `#F2B84B`、电光青 `#28D4D2` | 夜行开发者；冷色外轮廓里包着暖光 |
| 爻灵·枝星 | 深青 `#15515B`、墨黑 `#1B1F24` | 乳白 `#F4EEDC` | 琥珀 `#F4A91F`、浅青 `#4AD5DC` | 玻璃种子里的星火；轻、亮、弹 |
| 满星天才·朔 | 夜靛 `#1B1C50`、银紫 `#B6B2D8` | 象牙白 `#F4F0E6` | 冰蓝 `#9AD8F0`、古金 `#C9A55C` | 无尘、精确、略带距离感的华丽 |
| 归零者 | 骨白 `#F2EFE7`、玄黑 `#111113` | 暖灰阴影 `#D9D0C1` | 古金 `#C6A14B` | 安静、礼貌、不可谈判的空无 |
| 爻树机神·六臂编年 | 象牙白 `#EFE8D8`、玄黑 `#161616` | 古金 `#D8A84E` | 琥珀 `#FFB547`、青焰 `#4ED9D2` | 温厚而磅礴的生命机械神 |
| 归零枢机·空环炽天 | 骨白 `#F4F1EA`、玄黑 `#0C0C0E` | 古金 `#C7A24A` | 微金 `#FFF1C4` | 无面、无欲、以留白为武器 |

### 3.3 黑白页里的「色彩转译」

| 彩色概念 | 黑白正文画法 |
|---|---|
| 琥珀／金色发光 | 纯白核心＋细密网点光晕＋黑色速度线反衬；必要时白留边「爆白」。 |
| 电光青 | 白芯细黑双线闪电／断杠粒子；不用灰蓝平涂。 |
| 墨蓝头发 | 大面积实黑，保留 2–3 条锐利白色高光带与发梢留白。 |
| 金色线脚／金属 | 白底＋平行细线或平网点灰；高光用留白。 |
| 归零者的白与金 | 白底仅用极细黑线勾轮廓＋少量平网点；背景大黑块衬白形。 |
| 空间层次 | 前景实黑、中景网点、远景细线／留白，最多 3 个灰度层；禁止灰雾糊成一片。 |

---

## 4. 墨线、网点、速度线与实体化演出

### 4.1 线稿规格（以最终 1024×1536 源画为基准，等比放大到 1512×2150）

- **角色外轮廓**：粗而有顿挫的墨线；可到 4–6 px；内轮廓 2–3 px；衣褶用锐角折线，不要软塌塌的圆弧。
- **背景**：1.2–2.5 px 细线；近景可加粗；建筑透视线必须收敛，宁少勿乱。
- **黑色**：实黑占比约角色的 15%–25%；集中在发根、下颌投影、外套内侧、腋下与衣摆背面。不要整张全黑。
- **网点**：全页不超过 3 种主灰阶；阴影网点与材质网点分开；避免纸纹叠加过密造成印刷摩尔纹（B6 成品实际尺寸小，缩印后细点会糊）。
- **白**：留白是最高级的光。眼睛高光、卡片边、召唤环、怪兽甲片、归零者衣面都需要干净的白。

### 4.2 速度线与冲击

- 集中线必须指向**视觉焦点**（眼、拳头、卡、怪兽胸口或召唤阵中心）；中心细、外缘粗；避免整格乱线把角色淹没。
- 每页最多 **1–2 个爆发冲击格**；爆发前放一个相对安静的格／留白，形成节奏反差。
- 冲击格处理：白爆底＋黑闪电断裂＋碎片（卡纸片、纸屑、六边块、尘烟）＋外框线被冲破；震撼感来自**尺度对比**（巨大怪兽 vs 底下极小的人）。
- 禁止用无意义的彩色光污染式堆叠；黑白稿以「实黑—留白—网点」三值读清。

### 4.3 怪兽从卡中实体化的四拍

1. **起**：卡面／卡背特写，边缘先亮；空气中出现断杠／实杠的光粒。
2. **裂**：卡框被光撑开，纸片状碎片外翻；主角的臂、衣摆、瞳孔反射高光。
3. **临**：先给局部巨大特写（一只手、独眼缝、树冠），再拉远成全身；背景建筑被气浪压低。
4. **落**：落地的重量——气浪环、地面裂、尘浪、衣摆与路人的反应；不要只画一圈发光就结束。

### 4.4 「一页一主格」

- 每页只允许一个绝对视觉中心；其余格为它服务。
- 角色特写时，背景可用网点或速度线省略，但不留无意义空白。
- 日常页背景信息量为决斗页的 60%–70%，保证生活感与呼吸；进入决斗／召唤后，画面密度、黑度与速度线逐格升级。

---

## 5. 页面规格与分镜节奏

### 5.1 开本与安全区

- 成品：B6 单行本 128×182 mm；300 dpi 内文 1512×2150 px，右翻、右起阅读。
- 本阶段 AI 试稿：**1024×1536 px（2:3）**，纯黑白。与 B6 比例（约 0.703）有 5.2% 差异：若 production 直接居中 cover 到 1512×2150，上下各裁约 40 px（约 2.6%）。
- **后续源画安全区**：关键内容、气泡、对话框距上／下边 ≥ 60 px，距左／右边 ≥ 24 px（1024×1536 基准），保证 cover 裁切后不切字、不切气泡。已有试稿的例外见 `style_sheets_index.md` 交接说明。
- 原始画稿一律不加页码、书眉、章节字、拟声词、旁白框；全部交给字艺师后期。

### 5.2 阅读方向与气泡铁律

- **右起、自上而下**：先右上，再左上；同一行先右格后左格。
- **每页 2–4 个空白气泡**，默认 3 个。气泡：
  - 纯白填充、干净黑描边，内部绝对空白；气泡尾指向说话者，不跨格、不压脸、不压关键卡牌／爻盘。
  - 气泡椭圆／竖椭圆；喊话可略方或爆裂边形，低语可小椭圆；思考泡用云朵边＋空白小圆尾。任何气泡内不得有文字、拟声、乱码、符号或淡字。
  - 不用旁白框（源画阶段）；旁白由字艺师排成独立矩形白底黑边款。
- **每页最多 1–2 个爆发冲击格**。其余格型保持稳定，尤其是日常页。
- 对白量暗示（给字艺师）：普通气泡中文竖排约 8–26 字；大喊气泡 3–10 字；单页总量约 40–90 字，避免把分镜塞成说明墙。

### 5.3 四种标准页型

**P1｜四格启动页（本次 pilot-01 采用）**

| 格位 | 阅读顺序 | 内容 | 气泡 |
|---|---|---|---|
| 顶部通栏 | 1 | 源界街区大远景／建立镜头，主角背影视作引导 | 右上 1 个 |
| 中右 | 2 | 主角脸部／半身反应（好奇→兴奋） | 1 个 |
| 中左 | 3 | 道具／手部／卡牌极大特写 | 0 个（可留白） |
| 底部通栏大格 | 4 | 低角度全身＋召唤纹／事件爆发，占版面约 50% | 1 个 |

**P2｜三格交锋页**：顶部通栏大格（攻击／召唤，约 55% 高）→ 右下小格（对手反应）→ 左下斜切格（反击／悬念）。2–3 个气泡；1 个爆发格。

**P3｜斜切双格冲突页**：右上大斜格（攻方王牌）／左下大斜格（守方王牌），两格之间以白色斜向裂口或冲击带分隔；2 个气泡；整页作为高潮跨页的一侧。

**P4｜整页单格降临（本次 pilot-02 采用）**：全页一个细黑框大格；中心巨物＋底部 10%–18% 高度的小人影建立尺度；右上、左上各 1 个空白气泡（一喊一静，右先左后）；六臂、胸口爻环、巨卡轮廓一次读清。整本 60 页中建议只用 3–4 次，留给王牌首次降临、最终王牌、终局一击。

### 5.4 翻页与情绪曲线

- 右页先读、左页后读；左页末格（左下）留给翻页钩子：一张翻开的卡、对手瞳孔、巨影遮天；翻页后的新右页首格给出大格回收。
- 一场决斗的页型节奏建议：日常 2–3 页（P1 变体）→ 规则／立回 2–3 页（矩形四格为主）→ 小爆发 1 页（P2）→ 喘息／转折 1 页（安静大留白）→ 王牌降临 1 页（P4）→ 连锁／反击 2 页（P2/P3 交替）→ 终局单格／跨页。
- **静—动—静—爆**：连续两页高密度冲击会疲劳；爆发前一页至少有一格安静留白或空镜。

---

## 6. 固定角色设定锁

> 设定图为本阶段最终视觉依据：`chars/` 下四名角色各一张（见 `style_sheets_index.md`）。线稿师不得随意改动下列识别锚点。

### 6.1 主角 T／TIMPICKLE

- **定位**：约 21 岁的青年开发者／决斗者，TIMPICKLE 的原创化身。不是高中生，不是法老王转世，不背负古代神器；他的力量来自当下的创造与选择。
- **轮廓锚点**：高挑精瘦；**墨蓝黑尖刺乱发**＋头顶**粗长分叉呆毛**（像树枝／天线，左右不完全对称）；穿及小腿的**深炭黑连帽长风衣**，兜帽内衬暗金／暖赭，前襟大拉链半开、衣摆分叉成尖角；内搭青瓷色技术衫（胸口有细枝状走线）；深色工装裤、厚底系带靴。整体剪影＝「乱发双叉＋被风鼓起的尖角长风衣」。
- **脸与眼**：锐利大眼、琥珀金虹膜、上挑眼尾、浓眉；自信的歪嘴笑／兴奋时露齿大笑；紧张时瞳孔缩小、下颌线绷紧。不要变成温柔的圆眼少年，也不要画成冷漠美型男。
- **左前臂爻盘**：见 §2.2；正面看在画面右侧，背面看在左侧。启动时六节从下往上逐一亮起；战斗高潮可由六节投射出六道杠形光片或展开的短环。
- **随身物**：右手可持三张扇形**空白卡**（卡背为金线枝码树）；左肩侧漂浮一台**折叠式青色全息终端**，屏幕只显示路线图／节点／六杠图形，绝无文字代码。终端不是手机品牌产品，不画 Apple／Android 等标志。
- **表情与动作库**：兴奋亮眼、「交给我吧」的拇指／掌心向己、抓住卡片边缘、抬头直视巨兽、全力前倾挥臂；受挫时不哭嚎，而是咬牙、眼神重新聚焦。
- **禁止**：三色／红黑金星爆发、金色闪电刘海、三千年前法老饰品、校服立领＋链条、刃状卡组臂甲、任何既有主角的招牌姿势。**不要参考游戏王的武藤游戏／暗游戏造型。**

### 6.2 伙伴／见证者：爻灵·枝星（Forkling，工作名）

- **定位**：源界／归档之海的见证者与吐槽役、主角的共斗小精灵；不是宠物，不是第二主角。会先害怕、再嘴硬、最后鼓起勇气。
- **造型**：手掌大小的**深青色半透明水滴／种子舱**；体内悬一枚琥珀金四芒星核；大而亮的白底黑瞳眼睛带星点高光；头顶两根**细树枝状天线**，末端各挂一颗小金／白星形灯；身周悬浮一圈**六枚象牙白与炭黑相间的短杠**（三实三断，组成断开的六爻环）；两只小圆环形机械手；身后/脚下偶尔飘小方块光粒。
- **表情**：眯眼大笑、鼓脸不服、惊恐大眼、星星眼崇拜——以眼睛与天线倾角为主，身体保持种子状，不要加猫耳、猫尾、鸟喙、翅膀或纸鹤折纸感。
- **黑白页简化**：身体用 1 个平网点＋实黑边，眼睛纯白底＋黑瞳；星核与天线灯白留；六杠用白杠黑边，不要细到缩印糊掉。
- **禁止**：不要变成仓鼠、猫、纸鹤、羽毛团子、球形电气鼠；不要长出手脚人形身体。

### 6.3 对手：满星天才·朔（Fullstar "Suo"，工作名）

- **定位**：约 18 岁的天才型对手，非最终反派。全胜、全星、精确到冷酷；与主角互为镜像：他相信「没有杂音的完美历史」，后期被主角的「分叉也有价值」动摇。
- **轮廓锚点**：银紫／淡银灰短发，侧后方干净 undercut，**一缕长而优美的彗星状前发**扫过眉眼；冷白肤色、冰蓝细长眼、长睫、淡淡居高临下的笑。身形修长挺拔，仪态端正。
- **服装**：夜靛蓝**短款高领制服外套**（不到大腿），白与古金细滚边，斜披一条白色短肩披／单肩斗篷，胸口扣**六节点星扣**（六颗小金珠围成星环／六杠阵，中心冰蓝晶石），白色手套，白色长裤塞进深靛短靴。不要长风衣、不要棕色刺发、不要龙形肩甲。
- **道具**：六张金边象牙白卡呈完美扇形（背面是六个圆点连成的星环，不是宗教六芒星）；掌心悬浮由六个光点连成的星座阵；腰间可悬浮星形卡座。所有卡面留白。
- **动作**：手指夹卡、侧脸俯视、闭眼微笑、以卡片边缘敲桌；破防时前发遮眼、星扣裂开、首次露出认真的正眼。
- **禁止**：不要复制海马濑人的棕发、长白风衣、龙卡执念；不要宗教／共济会式符号；保持「校园贵公子＋星象几何」的原创体系。

### 6.4 最终反派：归零者（The Nullifier）

- **定位**：不是咆哮型狂人，而是**安静、礼貌、洁净的归档清算者**。他没有恶意，只有「把无法收纳的差异清空，让世界回到零」的慈悲式恐怖。说话越轻，越可怕。
- **轮廓锚点**：高挑修长、略中性；及腰**墨黑长直发**如墨瀑垂在身后；面部是一整块**无眼、无鼻、无口的骨白瓷质椭圆面具**，仅中央一条**极细的竖直金缝**；头顶后方斜悬一枚**细金零环**（Zero Ring）。穿及地**纯白不对称建筑感长外套**：高立领、锐利几何肩线、斜向交叠门襟、开衩处露黑色高领内搭，极细古金滚边；黑手套、白色尖头鞋。不要翅膀、不要王冠、不要铠甲、不要埃及风。
- **道具**：
  - 右手两指夹一张**纯白空白卡**（无边框都行，完全留白，代表「被归零的可能」）。
  - 左手持**归零仪（空环笔）**：细长黑金手杖，杖首为两枚相套的金色圆环，杖尖如细笔；挥动时释放同心圆波纹，把周围物体擦成**空白方块／空白卡片**，飘散消逝。不是法杖、不是权杖、不是千年锡杖。
- **配色**：白、黑、古金三色；几乎不出现其他彩色。暖灰阴影只作体积。
- **表演**：偏头、垂手、轻轻递出空白卡、用笔尖点向对手；面具永远不会「睁眼／张嘴」，所有情绪由**头部倾角、金环转速、黑发与衣摆的流向、周围被擦除的面积**表达。不要大笑、不要颜艺、不要癫狂。
- **禁止**：不要蓝眼白龙、不要紫袍黑魔导、不要马利克式的金发埃及眼纹与狂笑、不要任何埃及千年神器／荷鲁斯之眼／翅膀羽翼。他和王牌都必须是「无面、留白、几何」。黑白页中白大衣要靠实黑背景与细线边界立住，不能糊成一片白。

---

## 7. 王牌怪兽设定锁

### 7.1 主角王牌：爻树机神·六臂编年（HEXARCH, THE SIX-ARMED CHRONICLE，工作名）

- **一句话**：一棵被编成神明的活档案树——六条手臂各执一件「记录／修枝／分叉／结果」的工具，从卡中降临的温厚巨神。
- **比例**：约 8–10 层楼高；登场时以底部小小的人影、楼宇与飞散卡片建立尺度。
- **识别锚点**：
  1. **六臂**：每一条都要在宣告格看清。左上为**巨毫笔枪**；右上为**编梭战斧（织机斧）**；左中为**分叉音叉剑**；右中为**修枝剪镰**；左下／侧为**枝形钥匙权杖**；正前伸出的巨掌托着一粒**发光种子**。（不同侧略可镜像，但六件工具与数量不变；设定图里音叉臂部分被肩甲遮住，线稿必须把手补清。）
  2. **头**：无五官的象牙白长面甲，只留一道细长竖缝；头顶长出**双向分叉的白色树枝冠**，如鹿角又像年轮。不是龙首、不是鸟喙、不是人脸。
  3. **胸**：巨大圆形**年轮日轮**核心；周围悬浮六道**琥珀／白色发光爻杠**（三实三断节奏），组成断开的六爻环。它是全身最亮的焦点，不能省。
  4. **躯干**：象牙白瓷质装甲片覆盖在黑亮的**编织线缆肌肉**上；缝隙嵌金；下身为树根／线缆束，扎入地面或召唤环。
  5. **背景**：深墨底、金色枝根、巨卡轮廓、漂浮的空白档案页片、六重同心召环。
- **色彩**：象牙白、玄黑、古金、琥珀、少量青焰。整体是「暖」的。
- **性格／演出**：动作慢而稳，如古树；六臂可同时落下形成节拍；巨掌靠近主角时小心收指。不咆哮、不邪笑。
- **黑白转译**：放弃概念图里 70% 的金色细雕花，只保留甲片大形＋黑色线缆肌肉＋白底核心＋六道白杠；用大块黑背景衬白神。
- **禁止**：dragon／青眼白龙式西方龙、黑魔导式尖帽法师、艾克索迪亚式被封印的肌肉巨神（无锁链、无石板、无绷带）；六臂不是「六把刀」的武士拼贴。必须是树／年轮／工具／种子。

### 7.2 反派王牌：归零枢机·空环炽天（NULL SERAPH, THE HOLLOW ORBIT，工作名）

- **一句话**：一座会降临的空白圣所——无面的瓷白钟形躯干、空白卡组成的哥特窗式翼列、三重金环围着一轮吞噬光的黑日。
- **识别锚点**：
  1. **无面头部**：光滑骨白椭圆，中央一条竖直细缝；没有眼睛、没有嘴。
  2. **空环黑日**：脑后/头顶斜悬巨大的纯黑圆盘；外绕**三圈刻金细环**，缓慢旋转；黑日中不画瞳孔或纹章。
  3. **卡页翼**：左右展开 **8 条**细长机械翼带，每条由一排**空白象牙白卡片／窗格**拼接而成，金线包边；不是羽毛、不是龙翼、不是天使羽翼。
  4. **四臂**：上方一对瓷白手臂向两侧摊开，作「赦免／收纳」手势；下方一对手共同握住**巨型归零仪（三环罗盘杖）**，杖端释放同心环，向下把城市／卡牌擦成空白方块与碎片。
  5. **躯干**：钟形／圣龛形纯白瓷甲，金色镂空纹样如建筑花窗；下半身是展开的钟裙／拱廊结构，底端化作空白与马赛克方块；无腿、无肌肉人形躯干。
- **色彩**：骨白 60%＋玄黑 25%＋古金 15%，微金高光只作擦除波。绝对不要蓝眼、不要紫色、不要彩色宝石。
- **性格／演出**：降临过程没有怒吼，只有钟鸣般的静默与缓慢旋转；越靠近越失去细节与颜色；台词由字艺师压成短句。
- **黑白转译**：白翼格用细黑双线勾边，格心全白；黑日实黑；金环用平行细线／白边黑纹表示；擦除区域用纯白方块与消失线，不靠灰雾。
- **禁止**：dragon、羽毛六翼天使、千眼／眼纹、埃及神祇、机器人与高达式关节、艾克索迪亚式肌肉巨神。必须是「空白的圣所」。

### 7.3 配角／群众设计

- 同学、街坊、路人：复古未来 mix 的日常服装（工装夹克、围裙、旧毛衣、邮差包、维修工具）；头身比 6–7，不抢主角。群众可只画剪影／网点，但动作要生动（躲闪、仰头、抱头、举手机拍摄时手机屏也留白）。
- 对手方决斗者：与满星天才同一「精确几何」体系的简洁制服或学院风；归零者侧的手下不画成邪教黑袍，用白／黑／金制服与遮面布／空白面具，保持冷静整齐。

---

## 8. 版权红线与不可出现元素（硬性拒稿清单）

### 8.1 角色与造型

- 任何《游戏王》既有角色、其换装／性转／Q 版／剪影：武藤游戏／暗游戏（三色星爆发、金色闪电刘海、千年积木）、海马濑人（棕发、白色长风衣、青眼白龙肩甲）、城之内克也、孔雀舞、貘良了、马利克·伊修达（金发、埃及眼纹、千年锡杖）、达姿／尤贝尔／游城十代／不动游星／九十九游马／藤木游作等全部禁止借形。
- 不复刻任何既有漫画封面、单行本封面构图、动画名场面、必杀技姿势或分镜。

### 8.2 怪兽与卡牌

- 青眼白龙、黑魔导、黑魔导女孩、真红眼黑龙、艾克索迪亚（被封印者）、召唤神／欧贝利斯克／太阳神／光之创造神、栗子球、时间魔术师、恶魔召唤、人造人念力震慑者、鹰身女妖、融合／同调／超量等任何既有怪兽或其近似轮廓、配色、标志性特征。
- 既有卡牌卡框、卡背漩涡、等级星、属性圆标、ATK/DEF 排版、决斗盘（刃状臂挂式）、决斗学院校徽、KC／KaibaCorp 等任何 Logo。
- 原作标题字、英文名、日文名、角色名、卡名、名台词；任何 “It's time to duel” 式标语。

### 8.3 符号与标志

- 千年积木／千年杖／千年轮／千年眼／千年天秤／千年钥匙／千年首饰、荷鲁斯之眼／瓦吉特之眼、埃及壁画、石棺、法老徽记等全部禁止。
- 现实品牌、平台与机构 Logo：GitHub 章鱼猫、Apple、Android、Windows、Google、QR 码、任何真实公司商标、真实编程语言 Logo、真实国旗／宗教符号（包括把六爻画成犹太六芒星／大卫之星、十字架、五芒星、法轮等）。六爻图形必须是**六道平行杠／圆环节点**，不是宗教星形。
- 真实用户隐私：不出现真实邮箱、公司、住址、私人账号、头像照片、API key、URL、commit SHA 等；画面内不出现真实二维码或可扫描图形。

### 8.4 文字与生成残留

- 禁止：可读文字、字母、数字、日文假名／汉字、英文、乱码、伪文字、AI 伪签名、水印、平台 Logo、页码、拟声字、音效字、对白字、气泡内淡字、卡面伪文字。**原始画稿所有文字位留白，交字艺师后期。**
- 禁止：手机／终端屏幕上的伪代码、数字滚动、真实 IDE 界面、浏览器地址栏；只画抽象节点与几何图。
- 禁止：从既有作品截取的素材、描图、拼贴、AI 参考图直贴。

---

## 9. 给插画模型的可复用提示词块（v1.0）

> 工具说明：工作区 `generate_image` 只有正向 `prompt`，没有独立 negative 字段。将 **NEG-ALWAYS** 的完整英文句直接拼在每个 prompt 末尾。图像模型不擅长绝对精确的左右手、数字与文字，**所有成图必须人工 read_image 审查**；出现文字、乱码、手指数错、手腕左右错，先镜像／裁切修正，修不了则重生成并保留 v1 原件。

### 9.1 `STYLE-BW`｜黑白漫画页总风格块

```text
Authentic black-and-white Japanese shonen manga page, pure monochrome ink on paper, absolutely no color. Bold confident hand-inked brush-pen contours with strong line-weight variation, angular cloth folds, deep solid ink shadows covering 15-25% of figures, crisp clean cel shading, restrained screentone dot patterns with at most three grey values, sharp white highlights, fine hatching for texture, radial concentration speed lines pointing to the focal point, dramatic foreshortening and low-angle perspective, classic late-1990s shonen card-battle energy, master inker quality, extremely detailed anatomy and backgrounds, clean white gutters and crisp black panel borders, high contrast, print-ready.
```

### 9.2 `NEG-ALWAYS`｜无文字／无版权总约束（必须拼接）

```text
Absolutely no text, no letters, no numbers, no Japanese characters, no Chinese characters, no English letters, no sound effects, no captions, no labels, no logos, no signatures, no watermarks, no page numbers, no fake writing, no gibberish glyphs; every speech bubble is completely empty pure white inside; all signboards, cards and screens are blank or carry only simple non-linguistic geometric emblems. Entirely original characters, creatures, costumes, props and card designs; do not resemble or copy any existing copyrighted anime, manga, game, card game, character, monster, card frame, logo or symbol.
```

### 9.3 `CITY-SOURCE`｜源界街区世界观块

```text
The 'Source City', an original retro-futurist archive metropolis built over a sea of records: towering library-like archive spires wrapped in colossal living cable-banyan trees, spiraling root-cables growing from rooftops, elevated rail viaducts and arched bridges, stacked balconies, hanging warm lanterns, wet reflective stone pavement, drifting blank paper pages and tiny square data motes, cloudy dusk sky with dramatic negative space. Vintage bookshop and machine-room atmosphere rather than neon cyberpunk. All shop signs are blank panels or simple tree, ring, and broken-bar emblems only. Bustling background citizens as lively ink silhouettes and screentone layers, never stealing focus from the hero.
```

### 9.4 `COLOR-SHEET`｜彩色概念设定版式块

```text
Professional anime character concept art plate for a high-energy Japanese shonen card-battle manga, clean warm ivory sketchbook background with very faint pale-cyan construction grid, elegant balanced layout. Main full-body dynamic three-quarter pose at center-left; one large expressive bust portrait at upper right; one or two enlarged prop studies at lower right; small plain back-view silhouette; five unlabeled flat color swatches as simple circles or squares; no labels or captions. Crisp high-contrast hand-inked black contours, clean cel shading, restrained screentone, exquisite detail, limited palette, official production model-sheet quality, entirely original character design.
```

### 9.5 角色固定块

**`CHAR-T`｜主角**

```text
An original young adult male developer-duelist, about 21 years old, lean athletic build, sharp confident face, large fierce sharp eyes with bright amber-gold irises and upturned outer corners, messy ink-blue-black spiky hair with layered razor-sharp locks swept upward and back, and one prominent long forked ahoge antenna cowlick at the crown curving like a branching circuit. He wears a long charcoal-black hooded trench coat with an asymmetric front zip and sharp split tail tips, hood lined in muted antique gold, sleeves pushed up to the elbows, a dark teal technical shirt with fine branch-like seams, slim dark cargo trousers and sturdy boots. On his LEFT forearm is an original matte-black and ivory mechanical bracer made of six stacked articulated bar-segments, alternating solid and split, with warm amber light glowing between them and a small rotary dial. In his right hand he fans three blank ivory cards whose backs show a simple thin gold branching-tree emblem with six root bars. A slim folding cyan holographic terminal showing only abstract route nodes floats near his left shoulder. He is not a schoolboy, not an ancient pharaoh, not any existing anime protagonist; no tri-color hair, no Egyptian pendant, no blade-shaped arm duel disk.
```

**`CHAR-FORKLING`｜伙伴·枝星**

```text
'Forkling', an entirely original palm-sized floating mechanical star-seed spirit: a rounded teardrop-shaped translucent deep-teal glass seed pod body with a warm amber four-pointed star core glowing inside its chest; two large bright expressive white oval eyes with ink-black pupils and tiny gold star highlights; a floating broken halo of six short ivory-and-charcoal horizontal bars orbiting its body, three solid and three split; two delicate branching antennae like tiny tree forks ending in amber star-bulbs; two small ring-shaped floating robotic hands; tiny square data-spark motes trailing behind. Cute, curious, brave, non-animal: NOT a cat, NOT a bird, NOT a paper crane, NOT a furry ball, no ears, no beak, no tail, no wings, no humanoid limbs.
```

**`CHAR-FULLSTAR`｜对手·满星天才**

```text
'Fullstar', an original prodigy rival duelist, an androgynous youth about 18 years old, slender and poised with a cool faintly arrogant half-smile: immaculate polished silver-lavender short hair with a clean undercut and one long sweeping comet-shaped forelock curving across the brow; calm piercing pale ice-blue eyes with long fine lashes. Tailored cropped midnight-indigo high-collar jacket with crisp white and antique-gold piping, an asymmetric short white shoulder cape fastened by an original six-node star-ring brooch with a tiny ice-blue crystal, white gloves, fitted white trousers, polished dark navy boots. His right hand displays a perfect symmetrical fan of six blank ivory cards edged in gold, backs bearing only an original six-dot ring pattern; a six-point constellation hologram floats above his open left palm. No dragon motifs, no long brown hair, no long trench coat, no religious star symbol, no text.
```

**`CHAR-NULLIFIER`｜最终反派·归零者**

```text
'The Nullifier', an immaculate minimalist metaphysical archivist, tall slender androgynous, serene and terrifyingly polite. Perfectly straight ink-black hair falls to the waist behind a smooth featureless ivory porcelain oval mask with no eyes, nose or mouth, divided only by one hairline vertical gold seam; a thin tilted antique-gold zero-ring halo floats behind the head. Floor-length tailored pure-white asymmetric architectural coat with razor-clean seams and sharp shoulders, narrow black high-neck inner garment, hairline antique-gold piping, black gloves, sleek white pointed shoes. Right hand delicately holds one pristine completely blank white card between two gloved fingers. Left hand holds a slender black-and-gold zeroing instrument: a fine pen-staff ending in two concentric open gold rings, dissolving nearby fragments of the world into empty white squares and blank card motes. Palette of bone white, obsidian black and antique gold only. No wings, no dragon, no Egyptian motifs, no eye symbols, no crown, no armor, no robes, no giant round halo disc.
```

### 9.6 王牌怪兽固定块

**`ACE-HEXARCH`｜主角王牌·爻树机神**

```text
'Hexarch', a colossal original divine mechanical tree-golem deity, non-human and majestic, eight to ten stories tall: six long elegant asymmetrical arms unfurling behind its shoulders in a radiant fan, each hand holding a different symbolic tool: a giant ink-brush spear, a split tuning-fork blade, a loom-shuttle halberd, a pruning-shears glaive, a branching key-scepter, and one great open palm in foreground cradling a tiny glowing seed. Sculpted ivory-white lacquered armor plates over black braided cable muscles; torso opens at the chest into a huge luminous amber tree-ring sun-core, around which hover six glowing solid-and-broken horizontal bars forming an open hexagram-like halo. Sleek elongated ivory mask with a split branching tree crown like two growing limbs and one narrow vertical amber visor slit; serene, not a dragon, no dragon horns or snout, no wizard hat, no human face. White root-branches and floating blank rectangular archive-leaf tablets emerge from its shoulders; its lower body tapers into massive root-cables plunging into an ornate circular six-ring summoning diagram. Ivory white, ink black, antique gold, warm amber, small cyan accents. Deep charcoal background with gold root filigree and drifting blank cards.
```

**`ACE-NULLSERAPH`｜反派王牌·空环炽天**

```text
'Null Seraph', a colossal terrifyingly serene original seraphic null-entity, abstract and non-human: a tall smooth alabaster-white porcelain torso shaped like a cathedral bell or reliquary, with a faceless oval porcelain head like a flawless blank mirror divided only by one hairline vertical gold seam. Behind the head orbits an enormous tilted halo of three concentric antique-gold rings around a perfectly flat void-black sun disc. Eight long slender mechanical wing-ribbons fan out symmetrically, each built from rows of pristine blank ivory cards fused edge to edge like a cathedral window of empty pages, gold-trimmed, never feathers. Four graceful porcelain arms: upper pair open outward in a gesture of absolution; lower pair hold a giant slender golden null-compass whose concentric rings erase the world below into blank white squares and dissolving card fragments. No eyes, no pupils, no face, no dragon, no feathers, no muscular humanoid body, no Egyptian motifs, no eye symbols. Pure alabaster white, obsidian black, antique gold, faint pale-gold light; pale ivory negative-space background with ink-black erosion in the corners and drifting blank cards.
```

### 9.7 页型块

**`LAYOUT-P1`｜四格启动页（右起；3 个空白气泡）**

```text
A complete black-and-white Japanese manga page, vertical 2:3, read right-to-left and top-to-bottom, clean white gutters, four panels with crisp black borders. TOP PANEL full width (about 26% of page height): a dramatic wide establishing shot of [SETTING], [HERO] seen from behind in the foreground with [PARTNER] beside him; one empty blank oval speech bubble at upper right. MIDDLE-RIGHT PANEL (about 25% height, right half): [HERO REACTION, e.g. medium close-up, sharp eyes widening with excitement and a confident grin]; one empty blank speech bubble. MIDDLE-LEFT PANEL (about 25% height, left half): [PROP EXTREME CLOSE-UP, e.g. six-bar bracer igniting with spark bursts]; no bubble. BOTTOM DOMINANT PANEL full width (about 50% of page height): [CLIMAX, e.g. low-angle hero thrusting left arm toward the sky, coat billowing, cards orbiting, huge luminous six-part glyph and rising spectral tree bursting forth, shockwave, speed lines]; one empty blank speech bubble. Exactly three completely empty pure-white speech bubbles with clean tails; no narration boxes; [append NEG-ALWAYS].
```

**`LAYOUT-P4`｜整页单格降临（2 个空白气泡）**

```text
A complete black-and-white Japanese shonen manga full-page splash, vertical 2:3, one single giant panel framed by a thin clean black border and white page edge. Low-angle worm's-eye perspective: [COLOSSAL MONSTER/BEAT] descends from [GIANT CARD / PORTAL / SKY RUPTURE], surrounded by shockwave rings, spiraling blank card shards, debris and dense radial speed lines. At the bottom center foreground, tiny against the colossus, stands [HERO seen from behind, waist-up or full-body, left arm raised showing the six-bar bracer], with [PARTNER] flying beside him; surrounding city buildings bend inward under the pressure. Exactly two completely empty pure-white speech bubbles with clean tails: one at upper right, one at upper left, no narration boxes, no captions. [Append NEG-ALWAYS].
```

**`LAYOUT-P2/P3`｜三格交锋／斜切双格（按需替换上述格位）**

```text
Three-panel page, right-to-left: top wide panel = attacker's ace / attack in full glory (55% height); bottom-right small panel = defender's wide-eyed reaction; bottom-left slanted panel = counterattack / reversal. OR diagonal two-panel clash: huge upper-right slanted panel = hero's monster, huge lower-left slanted panel = villain's monster, separated by a jagged white shockwave gutter, each fighting toward the other across the diagonal. Two to three completely empty pure-white speech bubbles total; one to two impact bursts maximum; [append NEG-ALWAYS].
```

### 9.8 组装配方

| 产物 | 拼接顺序 | 关键参数 |
|---|---|---|
| 主角彩设 | `COLOR-SHEET` + `CHAR-T` + `NEG-ALWAYS` | 1024×1536，quality=high，n=1 |
| 反派彩设 | `COLOR-SHEET` + `CHAR-NULLIFIER` + `NEG-ALWAYS` | 同上；“no wings / no dragon / only white black gold”必须保留 |
| 伙伴彩设 | `COLOR-SHEET` + `CHAR-FORKLING` + `NEG-ALWAYS` | 同上；加 “NOT a cat, NOT a bird, NOT a paper crane” |
| 对手彩设 | `COLOR-SHEET` + `CHAR-FULLSTAR` + `NEG-ALWAYS` | 同上；星扣保持六节点星环，非宗教六芒星 |
| 主角王牌彩设 | `ACE-HEXARCH` + 竖幅全身召唤阵构图 + `NEG-ALWAYS` | 1024×1536；深墨底、满身金雕、六臂与胸口六杠必须可读 |
| 反派王牌彩设 | `ACE-NULLSERAPH` + 竖幅仰视圣所构图 + `NEG-ALWAYS` | 1024×1536；骨白留白＋黑日＋卡页翼列，禁羽毛与眼睛 |
| 整页 P1 黑白 | `STYLE-BW` + `LAYOUT-P1` + `CITY-SOURCE` + `CHAR-T` + `CHAR-FORKLING` + `NEG-ALWAYS` | 1024×1536；恰好 3 个全空气泡；底部大格占约一半；左腕爻盘 |
| 整页 P4 黑白 | `STYLE-BW` + `LAYOUT-P4` + `ACE-HEXARCH` + `CHAR-T` + `CHAR-FORKLING` + `CITY-SOURCE` + `NEG-ALWAYS` | 1024×1536；恰好 2 个全空气泡；主角背身抬左臂；六臂全显 |

**追加硬约束（每次生成都写进 prompt 末尾）**

```text
Exactly [2/3] empty blank speech bubbles; pure white page gutters; no text anywhere; no signatures or watermarks; 1024x1536 vertical 2:3 page; no caption boxes; no existing copyrighted characters, monsters, card frames, logos or symbols.
```

---

## 10. 试稿审查结论与下游交接

- **本阶段共生成 8 次**（4 角色 + 2 王牌 + 2 整页），全部首轮可用；两张整页各做 1 次无损后期镜像修正左右腕连续性，**未追加生成次数**。
- **最终推荐**：
  - 综合最佳整页：`pilot/pilot_p1_source_street_yao_awakening_v2.png`（4 格、右起、3 个空白气泡；主角左腕已修正；无文字）。
  - 最佳单格降临：`pilot/pilot_p2_hexarch_descent_splash_v2.png`（单格、2 个空白气泡；六臂清楚；主角背身抬左臂已修正；无文字）。
  - 原始 `v1` 保留在 `pilot/` 作可追溯原件，**不得直接入书**（底部大格／主角抬的是右臂，与左腕设定冲突）。
- **已知不足（供线稿师与字艺师）**：
  1. pilot-01 顶部气泡距上缘很近；若 production 采用居中 cover 会切到气泡。建议对这一页采用 fit-height＋左右补白（≈28 px/侧）或先扩白边，不要直接硬裁；下一批源画按 §5.1 的 60 px 安全区执行。
  2. 伙伴在两张黑白 pilot 中被模型画得更圆、更像小星灵；彩设的水滴种子舱、六杠断环与环形手才是定稿锚点，后续线稿以彩设为准。
  3. 主角王牌的彩设金饰极密，黑白页只取大形；音叉臂在彩设中被肩甲遮住一半，pilot-02 已给出六手全显版本，后续以「六手全显」为准。
  4. pilot-02 胸口六杠在缩略图中略挤；后续线稿把六杠做成清晰可数的三实三断节奏，不要增杠。
  5. 所有生成图里的金属反光、纸屑、节点图都必须理解为「非文字」；禁止把类似符文的细纹当文字保留。卡面、招牌、界面由字艺师统一原创 UI 重做。
- **下游可直接做**：按 `style_sheets_index.md` 取用资产与提示词；字艺师可先在两张 `v2` 上叠竖排对白、爆发字与决斗 UI；线稿师按本圣经 §6–§9 开新页；不要重画这 8 张图，全 60 页绘制不在本阶段范围。

---

## 11. 版本与变更规则

- 文档版本：v1.0（2026-12-17）。任何命名变更由编剧/队长确认后，在 `style_sheets_index.md` 同步更新；不改任何视觉锚点。
- 新资产命名：`03_art/chars/<role>_<slug>_concept_vN.png`、`03_art/aces/<side>_ace_<slug>_concept_vN.png`、`03_art/pilot/pilot_p<编号>_<slug>_vN.png`。
- 原始生成件不覆盖；后期版本另存，并在 `style_sheets_index.md` 注明「原件／推荐件／弃用原因」。
- 所有色值为美术近似值，不替代字艺师/装帧最终印刷色样；本书新作默认私有，不上传公开仓库或对外发布。

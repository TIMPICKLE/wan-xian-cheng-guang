# 美术资产索引、审查与复用提示词（v1.0）

> 阶段：t2 美术第一阶段｜2026-12-17｜art-director  
> 范围：`duel_manga/03_art/` 与 `duel_manga/scratch/art-director/`（未改动其他目录）  
> 配套总纲：`style_bible.md`（画风、色指定、版权红线、完整提示词块）

---

## 1. 一页速查

- **图像生成次数：8 次**（全部 `generate_image`，`quality=high`、`size=1024x1536`、`n=1`，全部首轮可用，无重生成）。
  - 角色彩设 4 张：主角、归零者、伙伴·枝星、满星天才。
  - 王牌怪兽彩设 2 张：主角王牌·爻树机神、反派王牌·空环枢机。
  - 黑白整页试稿 2 张：源界街区＋主角首次启动爻盘（四格）；爻树机神自巨卡降临（整页单格）。
- **后期：2 张整页各做 1 次无损镜像修正**（修正主角左腕连续性），另存 `v2`；`v1` 原件保留、不推荐直接入书。未追加生成。
- **最终推荐件**
  - 综合最佳整页：`pilot/pilot_p1_source_street_yao_awakening_v2.png`
  - 最佳单格冲击／王牌降临：`pilot/pilot_p2_hexarch_descent_splash_v2.png`
- **审查方式**：全部 8 张生成件与 2 张 `v2` 修正件均用 `read_image` 逐张目检；另用 Pillow 校验格式、实际像素尺寸、字节数、SHA-256，并验证 `v2` 仅改动指定区域、其余像素完全一致。Pillow 校验脚本由 PowerShell 调用工作区内置 Python 执行；后期修正用 PowerShell + GDI+ 写盘（详见 §6）。
- **重要交接**：两张 pilot 均为 1024×1536（2:3），与 B6（1512×2150，约 0.703）比例不同；**不要直接居中 cover 硬裁**——`pilot-01 v2` 的顶部气泡距上缘很近，硬裁会切气泡。建议 fit-height 后左右补白约 28 px/侧（得 1080×1536，比例正好 0.703125），或先扩白边再排版。详见 §5。

| 编号 | 资产 | 相对路径（相对 `duel_manga/03_art/`） | 实际尺寸 | 字节数 | 结论 |
|---|---|---|---|---|---|
| C1 | 主角 T／TIMPICKLE 彩设 | `chars/hero_T_concept_v1.png` | 1024×1536 PNG RGB | 2,841,059 | 采用 |
| C2 | 最终反派「归零者」彩设 | `chars/villain_nullifier_concept_v1.png` | 1024×1536 PNG RGB | 1,886,263 | 采用 |
| C3 | 伙伴／见证者「爻灵·枝星」彩设 | `chars/partner_forkling_concept_v1.png` | 1199×1312 PNG RGB | 2,440,073 | 采用（注意非 2:3） |
| C4 | 对手「满星天才·朔」彩设 | `chars/rival_fullstar_concept_v1.png` | 1024×1536 PNG RGB | 2,791,964 | 采用 |
| A1 | 主角王牌「爻树机神·六臂编年」彩设 | `aces/hero_ace_hexarch_concept_v1.png` | 1024×1536 PNG RGB | 3,884,468 | 采用（黑白需简化） |
| A2 | 反派王牌「归零枢机·空环炽天」彩设 | `aces/villain_ace_nullseraph_concept_v1.png` | 1024×1536 PNG RGB | 2,824,326 | 采用（黑白需简化） |
| P1-raw | 试稿 01 原始生成件（不推荐入书） | `pilot/pilot_p1_source_street_yao_awakening_v1.png` | 1024×1536 PNG RGB | 4,281,677 | 存档；底部大格右腕错误 |
| P1 | 试稿 01 修正件（综合最佳整页） | `pilot/pilot_p1_source_street_yao_awakening_v2.png` | 1024×1536 PNG RGB | 3,831,395 | **推荐** |
| P2-raw | 试稿 02 原始生成件（不推荐入书） | `pilot/pilot_p2_hexarch_descent_splash_v1.png` | 1024×1536 PNG RGB | 4,178,074 | 存档；主角背身抬右腕错误 |
| P2 | 试稿 02 修正件（最佳单格降临） | `pilot/pilot_p2_hexarch_descent_splash_v2.png` | 1024×1536 PNG RGB | 3,590,864 | **推荐** |

> SHA-256（前 12 位，完整哈希可用 `Get-FileHash -Algorithm SHA256` 复算）：C1 `e10777e5e83a`；C2 `68ff4329d3d2`；C3 `5fb6c039b944`；C4 `61c2acb1c098`；A1 `8f21f2f4b729`；A2 `fb0b057b8bcc`；P1-raw `60178922d56c`；P1-v2 `6620761af57c`；P2-raw `4b87adc2cf61`；P2-v2 `310d75e5b46c`。

---

## 2. 角色设定图审查

### C1｜主角 T／TIMPICKLE
- **路径**：`chars/hero_T_concept_v1.png`｜1024×1536 PNG｜2,841,059 bytes｜SHA-256 前缀 `e10777e5e83a`
- **read_image 审查**：通过（彩色概念设定，非正文页）。全身主立绘在左，大胸像在右上，背后剪影、五枚无字色块、爻盘放大件在右下；无文字、无 Logo、无水印、无既有 IP 角色借形。
- **优点**：墨蓝刺发＋粗长分叉呆毛＋琥珀大眼，少年漫锐气足且是成年青年体态；炭黑长风衣、暗金内衬、青瓷技术衫的配色一眼可记；左前臂爻盘由黑白相间叠环、琥珀光缝、圆形爻轴组成，和「刃状决斗盘」明显区隔；三张卡的树形金纹卡背与青蓝全息终端让「开发者×决斗者」身份同框成立；表情与姿态松弛自信。
- **弱点／注意**：风衣褶皱与拉链细节密度高，缩到正文页需减到 2–3 个大形；概念图里爻盘亮带数量在缩略图中易数糊，后续统一为「六节」；终端屏有抽象路线图但无清晰文字，概念图可用，若做彩插建议字艺师覆盖纯几何 UI；主角正面构图下爻盘在画面右侧（即他的左臂），pilot 须核对。
- **给线稿师**：锁死墨蓝尖刺乱发、分叉呆毛、琥珀锐眼、尖角长风衣、左腕六节爻盘；不要加护目镜、兽耳、披风、法老饰品或三色星发。
- **复用提示词（约 110 词，接 `NEG-ALWAYS`）**：

```text
Official color character concept plate on warm ivory grid paper: original 21-year-old developer-duelist T, lean athletic, sharp confident smile, large fierce amber-gold eyes, messy ink-blue-black spiky hair with a long forked branching ahoge; charcoal-black long hooded trench coat with antique-gold hood lining and sharp split tails, dark teal technical shirt, cargo trousers, boots. On his LEFT forearm: a six-segment black-and-ivory Yao Dial bracer with glowing amber seams and a small rotary dial. Right hand fans three blank cards with thin gold branching-tree backs; a slim cyan folding holo-terminal showing only abstract route nodes floats by his left shoulder. Include a large bust portrait, enlarged bracer prop study, back-view silhouette and five blank color swatches. Bold shonen ink, cel shading, no text.
```

### C2｜最终反派「归零者」
- **路径**：`chars/villain_nullifier_concept_v1.png`｜1024×1536 PNG｜1,886,263 bytes｜SHA-256 前缀 `68ff4329d3d2`
- **read_image 审查**：通过。白、黑、古金三色极简；无面椭圆瓷白面具仅一条竖直金缝，墨黑长直发，斜悬金零环，纯白建筑感长外套＋黑色高领内搭；一手夹纯白空白卡，另一手持同心双环归零仪，杖尖把周围擦成空白方块；含胸像、道具放大、背面与四枚无字色块。无文字、无水印、无翅膀、无龙、无埃及纹样。
- **优点**：完成度最高的原创反派设计之一；「无面、留白、几何」与主角的繁复暖光形成强对位；白大衣的几何折面优雅、冷峻、非咆哮型；零环、金缝、空白卡、擦除方块四个符号互相咬合，叙事性强；可直接做封面／彩插与黑白稿造型依据。
- **弱点／注意**：白底白衣的边界靠浅灰投影与极细线，若直接转黑白需加实黑背景块或细线外轮廓；长黑发＋白袍有滑向通用「圣洁系反派」的风险，须锁死「无面罩＋金缝＋斜零环＋归零仪」四个锚点，禁止加羽翼、王冠、眼纹；归零仪在设定图里是两重金环，王牌才是三重；保持区分。
- **给线稿师**：无面、不张嘴、不狂笑；用头部倾斜与黑发流向演情绪；黑白页用大黑块衬白；不要参考马利克、蓝眼白龙、紫袍法师。
- **复用提示词（约 100 词，接 `NEG-ALWAYS`）**：

```text
Official color character concept plate, ivory background with thin black-gold geometric border: The Nullifier, tall slender androgynous archivist, long straight ink-black hair to the waist, featureless smooth ivory porcelain oval mask with one hairline vertical gold seam, thin tilted antique-gold zero-ring halo floating behind the head. Floor-length architectural pure-white asymmetric high-collar coat with sharp shoulders, hairline gold piping, black high-neck inner garment, black gloves, pointed white shoes. Right hand holds a completely blank white card; left hand holds a slender black-gold pen-staff ending in two concentric open gold rings that dissolve background fragments into empty white squares. White, black and antique gold only. Include bust portrait, enlarged card and ring-staff studies, back-view silhouette and four blank swatches. No wings, no dragon, no eyes, no Egyptian motifs, no text.
```

### C3｜伙伴／见证者「爻灵·枝星」（Forkling）
- **路径**：`chars/partner_forkling_concept_v1.png`｜**1199×1312 PNG**（生成工具未按 2:3 输出，实际可用、未重生成）｜2,440,073 bytes｜SHA-256 前缀 `5fb6c039b944`
- **read_image 审查**：通过（彩色吉祥物设定）。深青半透明水滴种子舱＋胸口琥珀四芒星核；大白眼＋星瞳；头顶分叉树枝天线，端挂星灯；身周悬浮黑白相间短杠断环；小圆环机械手；右侧四枚表情头＋背面图＋五枚无字色块。非猫、非鸟、非纸鹤、非毛球；无文字、无水印。
- **优点**：材料感漂亮（玻璃＋金属＋发光星核），和主角的墨蓝风衣、科技卦象同世界；表情表齐全，能承担吐槽／卖萌／勇敢三档表演；剪影轻巧，不抢主角。
- **弱点／注意**：实际 1199×1312 非 2:3，排版时需 fit／裁白边而非拉伸；「六杠断环」在设定图里更像腰环分段，需在后续统一为清楚的三实三断六杠；两张黑白 pilot 中模型把伙伴画得更圆、更像带环小星灵，未完全遵循种子舱轮廓——**以本彩设为定稿锚点**，黑白页保留水滴轮廓、星核、分支天线、环形手，简化掉细碎高光；避免圆到像电气鼠或仓鼠。
- **复用提示词（约 100 词，接 `NEG-ALWAYS`）**：

```text
Official color mascot concept plate on warm ivory grid paper: Forkling, an original palm-sized floating mechanical star-seed spirit. Rounded teardrop body of translucent deep-teal glass with a glowing amber four-pointed star core in the chest; two huge bright white oval eyes with black pupils and gold star highlights; two delicate branch-like antennae ending in tiny amber star bulbs; a floating broken ring of six short ivory-and-black bars around the body, three solid and three split; two small ring-shaped floating robot hands; tiny square cyan/gold spark motes. Cheerful, waving. Include four small expression heads, a back-view, and five blank color swatch circles. NOT a cat, NOT a bird, NOT a paper crane, no ears, no tail, no wings, no humanoid limbs, no text.
```

### C4｜对手「满星天才·朔」（Fullstar）
- **路径**：`chars/rival_fullstar_concept_v1.png`｜1024×1536 PNG｜2,791,964 bytes｜SHA-256 前缀 `61c2acb1c098`
- **read_image 审查**：通过（彩色概念设定）。银紫短发＋侧后 undercut＋长彗星前发；冰蓝细长眼；夜靛短款高领制服外套、白与古金滚边、白色单肩短披、六节点星扣（中心冰蓝晶石）；右手持六张金边空白卡扇，左掌上悬浮六点星座；另有星形悬浮卡座、背面图、星扣与卡背放大、无字色块。无文字、无水印。
- **优点**：与主角形成「规整精确 vs 粗粝生长」的鲜明对照；色彩高级，星象几何系统完整；表情与姿态有贵公子式的克制傲慢，不油腻；没有龙、没有棕发、没有长白风衣，和既有竞品对手拉开距离。
- **弱点／注意**：短披风＋制服容易滑向泛用「王子系」，务必保留银紫 undercut、长彗星前发、六节点星扣、六卡扇；星扣在图中略接近六芒星轮廓，后续线稿建议画成六颗圆珠围一环的六节点星环，避免任何宗教联想；卡片全部留白，没有数字与卡名。
- **复用提示词（约 100 词，接 `NEG-ALWAYS`）**：

```text
Official color character concept plate on pale ivory with faint indigo construction lines: Fullstar, an original androgynous prodigy rival, age 18, slender, cool arrogant half-smile, polished silver-lavender short hair with undercut and one long comet-shaped forelock, pale ice-blue eyes. Cropped midnight-indigo high-collar jacket with white and antique-gold piping, asymmetric short white shoulder cape with an original six-node golden star-ring brooch set with a tiny ice-blue crystal, white gloves, white trousers, dark navy boots. Right hand fans six blank ivory cards with gold edges and a six-dot ring card-back; a six-point constellation hologram floats over his left palm; a small star-shaped mechanical card holder floats at his hip. Include bust portrait, brooch and card-back studies, back silhouette, five blank color swatches. No dragon motifs, no long brown hair, no long trench coat, no text.
```

---

## 3. 王牌怪兽概念图审查

### A1｜主角王牌「爻树机神·六臂编年」（Hexarch）
- **路径**：`aces/hero_ace_hexarch_concept_v1.png`｜1024×1536 PNG｜3,884,468 bytes｜SHA-256 前缀 `8f21f2f4b729`
- **read_image 审查**：通过（彩色概念图）。深墨底上，象牙白瓷甲＋黑编织线缆肌肉的参天机神；头顶双向枝冠＋竖缝面甲；胸口年轮日轮核心＋六道发光爻杠；六臂分持巨笔、音叉剑、织机战斧、修枝剪、枝形钥匙，正前巨掌托发光种子；下身为根缆束扎入巨型六重金召环；四周漂浮大量空白卡页／纸片。无文字、无水印。
- **优点**：视觉冲击力极强，金白黑暖光体系华丽而不脏；「树—年轮—工具—种子」把 64 仓库、分叉、合并、生长主题全部转成具体造型；不是龙、不是法师、不是被封印的肌肉巨人，完全跳出既有卡牌怪兽的借形路径；正面伸掌的前缩透视和六臂扇形极具王牌格。
- **弱点／注意**：金饰密度极高，AI 生成可作为彩插／封面级精修参考，黑白 60 页线稿必须减到 30% 细节；左中的音叉臂在设定图里部分藏在肩甲后，六手数量不够一眼可数，pilot-02 给出了六手全显方案，后续以「六手全显」为准；召环边缘的细符文样装饰应作为非文字花纹处理，不可写成字；胸口六杠在复杂背景中要保证读清三实三断。
- **给线稿师**：黑底白神；大片留白甲片＋实黑线缆肌肉；六臂、枝冠、胸口年轮＋六杠、巨掌种子为不可省的五锚点。
- **复用提示词（约 110 词，接 `NEG-ALWAYS`）**：

```text
Color concept illustration, vertical 2:3, deep charcoal-ink background with gold root filigree and drifting blank cards: Hexarch, an original colossal divine mechanical tree-golem deity, ivory lacquered armor over black braided cable muscles, lower body merging into massive root-cables anchored in a giant ornate circular six-ring summoning diagram. Six clearly visible elegant arms fan out: giant ink-brush spear, split tuning-fork blade, loom-shuttle halberd, pruning-shears glaive, branching key-scepter, and one huge open palm reaching toward the viewer cradling a tiny glowing seed. Serene elongated ivory mask with vertical amber visor slit and split branching tree crown; chest opens into a radiant amber tree-ring sun surrounded by six floating solid-and-broken glowing bars. Floating blank archive-leaf tablets, gold filigree, warm amber and cyan accents, intricate shonen manga ink and cel rendering, no text.
```

### A2｜反派王牌「归零枢机·空环炽天」（Null Seraph）
- **路径**：`aces/villain_ace_nullseraph_concept_v1.png`｜1024×1536 PNG｜2,824,326 bytes｜SHA-256 前缀 `fb0b057b8bcc`
- **read_image 审查**：通过（彩色概念图）。骨白瓷质钟形圣所躯干＋无面椭圆头（中缝金线）；脑后三重古金环斜绕纯黑日盘；左右共八条由空白卡页拼成的建筑窗格翼带；上两臂摊开，下两手同握三环归零罗盘杖；杖端同心环把下方圣所底部与城市擦成空白方块／纸片碎片。无文字、无水印、无眼睛、无羽毛、无龙。
- **优点**：负空间与几何控制极强；白、黑、古金三色纯度冷峻；「空白卡做的教堂窗」是对归零概念最优雅的具象化；四臂与八翼带形成强烈对称的仪式感；与主角机神的有机生长曲线形成「直线／空白 vs 曲线／繁茂」的终极对决海报感。
- **弱点／注意**：翼带远看像建筑格栅或翅膀，黑白缩略图要保留卡片的细长矩形轮廓与空白格心，避免读成羽毛；大面积白在浅底上对比弱，黑白页要用黑日与背景黑块压阵；金环是三重、与归零者手杖的双环区分；不要给它加眼睛、瞳孔、紫色或彩色宝石。
- **复用提示词（约 110 词，接 `NEG-ALWAYS`）**：

```text
Color concept illustration, vertical 2:3, ivory negative-space background with ink-black erosion in corners and drifting blank cards: Null Seraph, an original colossal abstract seraphic null-entity, a smooth alabaster-white bell-shaped cathedral torso with no legs, and a faceless oval porcelain head like a blank mirror split by one hairline vertical gold seam. Huge tilted halo of three concentric ornate antique-gold rings orbiting a flawless void-black sun disc behind the head. Eight long slender wing-ribbons fan symmetrically, each a grid of blank ivory card panes with gold edges like cathedral windows, never feathers. Four porcelain arms: upper pair open outward; lower pair hold a giant golden null-compass staff emitting concentric rings that erase the lower scene into blank white square fragments. Pure white, obsidian black, antique gold, refined ink and cel fantasy illustration, no eyes, no dragon, no feathers, no Egyptian motifs, no text.
```

---

## 4. 整页黑白试稿审查与选优

### P1｜试稿 01：源界街区＋主角首次启动爻盘（四格右起）
- **推荐件**：`pilot/pilot_p1_source_street_yao_awakening_v2.png`｜1024×1536 PNG RGB｜3,831,395 bytes｜SHA-256 前缀 `6620761af57c`
- **原件**：`pilot/pilot_p1_source_street_yao_awakening_v1.png`｜1024×1536｜4,281,677 bytes｜SHA-256 前缀 `60178922d56c`
- **画面与分镜**：
  - 顶部通栏（约 1/4 页）：源界街区大远景——书塔、盘旋线缆巨树、高架拱桥、雨后反光路面、灯笼与人群；主角背身站在右侧前景，伙伴在肩旁；右上 1 个空白气泡。
  - 中排右格：主角兴奋露齿笑的中近景，眼神发亮，伙伴开心；左上 1 个空白气泡。
  - 中排左格：左前臂六节爻盘启动的极大特写，断杠光片与空白卡环绕，无气泡。
  - 底部大格（约 1/2 页）：低角度仰视，主角举臂，巨大六辐星环与发光树冠／光脉自召唤阵冲上天空，衣摆爆开，空白卡环绕，人群仰头，伙伴在侧；1 个空白气泡。
- **审查结论**：**右起四格阅读顺序成立**（顶栏 → 中右 → 中左 → 底栏）；**共 3 个气泡，全部纯白空白、无淡字**；全页无文字、无字母、数字、乱码、水印、签名、页码；招牌全部留白；柱、树、拱桥三层次清楚。黑白墨线、网点、速度线、整块黑比例优秀，少年漫热血节奏到位。
- **优点**：这是最能证明「可以做成真正多格漫画页」的一页：日常世界观、人物性格、道具启动、伙伴萌点、爆发大格全在一页内完成；底部大格的发光树与六辐环，直接对应「分支／六爻」主题；黑白层次比彩图更能验证线稿可读性。
- **弱点／修正**：`v1` 底部大格里主角举的是**右臂**（面对读者时在画面左侧），与左前臂爻盘设定冲突；`v2` 仅将底部大格（y=787–1531）水平镜像，举臂改到画面右侧＝他的**左臂**，气泡随大格移到左下，其余像素与原件完全一致。镜像后构图略更平衡，无接缝。**另一注意**：顶部气泡距上缘很近，B6 排版不要直接 cover 硬裁（见 §5）。伙伴形象在此页偏圆、偏简化，与彩设略异，可接受为黑白 Q 版折衷，但后续以彩设轮廓为准。底部大格中央召环的六辐星略偏「通用魔法阵」，后续线稿建议把环纹统一为断杠／实杠＋分支年轮，减少普通星阵感。
- **选优**：**综合最佳整页**。理由：四格叙事完整、右起阅读无误、3 个全空气泡、无任何文字、世界观与角色同时立住；镜像修正后核心设定无硬伤。可直接作为字艺师首张叠字底图与后续分镜范式（P1 页型）。

### P2｜试稿 02：爻树机神自巨卡降临（整页单格）
- **推荐件**：`pilot/pilot_p2_hexarch_descent_splash_v2.png`｜1024×1536 PNG RGB｜3,590,864 bytes｜SHA-256 前缀 `310d75e5b46c`
- **原件**：`pilot/pilot_p2_hexarch_descent_splash_v1.png`｜1024×1536｜4,178,074 bytes｜SHA-256 前缀 `4b87adc2cf61`
- **画面与分镜**：全页细黑边框单格；中心上方一张巨卡／卡形光门悬在天空，卡内透出白光；六臂机神自卡中降临：枝冠＋竖缝面甲居中，胸口年轮日轮与六组亮杠为焦点，左右各三条手臂持笔、音叉、织机斧与剪、钥匙等工具，一只巨掌向画面前伸并托发光种子；底部约 15% 处主角背身抬左臂，左腕爻盘发光，伙伴在其身侧，周边是倾颓拱廊、广场与崩裂地面；左右上角各 1 个空白气泡。
- **审查结论**：**单格大图成立**；**共 2 个空白气泡，纯白无字**；全页无文字、无字母、数字、乱码、水印、签名；六臂均可数清；网点、白色爆光、密集速度线、碎纸片、建筑透视与尺度对比全部到位。巨卡轮廓可读，虽更接近一个上方亮框，但结合英雄伸手与卡纸碎片，仍明确是卡片召唤。
- **优点**：完成度与魄力最高的单格；胸口的年轮核心＋六道发光杠成为全页视觉锚点；「小人物 vs 巨神」的尺度感极强；六臂工具全部可辨；黑白反差控制比彩设更适合 B6 小开本。
- **弱点／修正**：`v1` 中主角背对读者，抬起的是画面右侧手臂＝他的**右臂**，与左前臂爻盘冲突；`v2` 将整页水平镜像（像素与水平翻转后的 `v1` 完全一致，maxdiff=0），主角抬起画面左侧手臂＝他的**左臂**，同时机神的笔／种子巨掌换边，气泡左右互换，整体仍平衡；无文字，故镜像不会造成反字。胸口六组爻杠在缩略图中略挤，后续线稿建议简化为更清晰的三实三断；巨卡顶部白框可再加入圆角与卡背枝码纹样，让它更明确读成卡。伙伴在此页为带环小星灵形态，与彩设略异，同上以彩设为最终锚点。
- **选优**：**最佳单格冲击／王牌降临页**，也是整本「整页单格 P4 页型」的定调样张；若只选一张作宣传主视觉，选此页；若只选一张证明漫画叙事能力，选 P1-v2。

### 两版对照结论

| 项目 | P1-v2（四格） | P2-v2（单格） |
|---|---|---|
| 右起阅读 | 四格顺序正确（顶→中右→中左→底） | 单格；气泡右上先、左上后 |
| 空白气泡数 | 3（符合 2–4） | 2（符合 2–4） |
| 可读文字／字母／数字 | 无 | 无 |
| 水印／签名／页码 | 无 | 无 |
| 左腕爻盘连续性 | 已镜像修正，三格均为左腕 | 已整体镜像修正，背身抬左臂 |
| 黑白三值、网点、速度线 | 优秀 | 极佳 |
| 主要风险 | 顶部气泡贴边；C3 形象偏圆；召环略通用 | 巨卡轮廓偏方框；胸口六杠略挤 |

---

## 5. 下游交接（production／line artists／letterer）

1. **B6 排版禁硬裁提醒**：pilot 为 1024×1536；B6 内文 1512×2150。若直接居中 cover：上下各裁约 40 px，`P1-v2` 顶部气泡会被切，`P2-v2` 顶部气泡也偏紧。推荐先用 System.Drawing/Pillow 做「不裁切」适配：在左右各补约 28 px 纯白（成 1080×1536，比例 0.703125），再 cover 到 1512×2150 正好高吻合、仅留白作左右页边；或先扩顶部白边。气泡包围框（1024×1536 基准，连通白区实测近似）：P1-v2 顶部 `[x 818–981, y 22–153]`、中右 `[x 470–617, y 412–537]`、底部左侧 `[x 52–305, y 982–1163]`；P2-v2 右上 `[x 804–997, y 46–233]`、左上 `[x 24–173, y 108–227]`。这些区域不要被裁／被字覆盖。后续新源画按 `style_bible.md` §5.1 的 60 px 上下安全区执行。
2. **字艺师可直接开工**：把 `P1-v2` 作为综合样张、`P2-v2` 作为王牌降临样张，先叠竖排中文对白、爆发字／拟声、生命值 LP、回合阶段、卡名／ATK-DEF 牌与发动／连锁徽章。所有文字只叠在源画上，不改原图。P1 空白气泡建议分布：顶栏 1 句短旁白感感叹（8–14 字）；中右 1 句兴奋台词（6–14 字）；底部大格 1 句喊话（4–10 字）或短咏唱。P2 右上大喊 4–10 字、左上低语 6–14 字。
3. **线稿师开新页**：先读 `style_bible.md` §6–§9；统一角色锚点、六爻断／实杠、爻盘左腕、卡面无字、气泡全空；黑白正文只取彩设的形与色阶关系，不照搬金饰密度；每页 2–4 气泡、1–2 爆发格、一页一主格。
4. **资产用途边界**：彩设用于造型／覆盖／宣传统一，不直接当正文；pilot 为 1024×1536 源画，未叠字、未转 300 dpi B6；`v1` 仅为原件存档。
5. **不要做的事**：不要重生成或重画这 8 张已验收资产；不要把真实 GitHub 名称、用户名详情、邮箱、仓库名写进画面；不要公开上传新作。

---

## 6. 后期、溯源与校验记录

- **生成调用**：`generate_image(prompt=<asset prompt>, quality="high", size="1024x1536", n=1)` × 8。原图落盘在 `duel_manga/03_art/{chars,aces,pilot}/`；其中 C3 返回实际尺寸 1199×1312（工具行为，非后期缩放；已在此注明）。
- **P1 修正（v2）**：PowerShell 7 + `System.Drawing`（GDI+）读取 `P1-v1` PNG；复制整页到 24bpp 新位图；截取底部大格区域 `(x=0, y=787, w=1024, h=745)` 做 `RotateNoneFlipX`；贴回原位；PNG 保存为 `duel_manga/scratch/art-director/pilot_p1_v2_gdi.png`，核对后 `Copy-Item` 到 `pilot/..._v2.png`。校验：与 v1 差异像素全部落在 `x 0–1023, y 787–1531`；区域外 maxdiff=0；v2 底部与「水平翻转后的 v1 底部」maxdiff=0。
- **P2 修正（v2）**：GDI+ 读取 `P2-v1` PNG，整页 `RotateNoneFlipX` 输出 `duel_manga/scratch/art-director/pilot_p2_v2_gdi.png`，核对后 `Copy-Item` 到 `pilot/..._v2.png`。校验：与「水平翻转后的 v1」全页 maxdiff=0。
- **格式与尺寸校验**（PowerShell 调用内置 Python/Pillow 只读检查）：全部 10 张 PNG 文件头 `89504e47`，Pillow 格式 PNG；除 C3 为 1199×1312 外均为 1024×1536，RGB。`v2` 两个文件经 GDI+ 编码后重新由 `read_image` 打开目检通过。
- **原件保留**：`v1` 两张（pilot）、`v2` 两张、彩设六张全部保留；工作副本在 `duel_manga/scratch/art-director/`。可复算命令示例：`Get-FileHash -Algorithm SHA256 duel_manga/03_art/pilot/*.png`。
- **未完成／不在本阶段**：未绘制全 60 页；未做卡牌 UI、气泡叠字、B6 300 dpi 成书排版与 PDF；未修改 `duel_manga` 之外的任何文件；未公开上传。

---

## 7. 一键复用的最小提示词配方（给线稿师）

> 完整块见 `style_bible.md` §9；以下为按资产可直接复制的短配方，全部把对应英文块与 `NEG-ALWAYS` 拼接。

| 目标 | 最小配方 | 首轮验收要点 |
|---|---|---|
| 主角彩设 | `COLOR-SHEET` + `CHAR-T` + `NEG-ALWAYS` | 呆毛分叉；左腕六节；卡背树纹；无字；终端仅几何 |
| 归零者彩设 | `COLOR-SHEET` + `CHAR-NULLIFIER` + `NEG-ALWAYS` | 无面金缝；斜零环；白黑金；右手空卡、左手双环笔；无翼无龙 |
| 伙伴彩设 | `COLOR-SHEET` + `CHAR-FORKLING` + `NEG-ALWAYS` | 水滴种子舱；星核；分叉天线星灯；六杠断环；非猫非鸟非纸鹤 |
| 对手彩设 | `COLOR-SHEET` + `CHAR-FULLSTAR` + `NEG-ALWAYS` | 银紫 undercut＋彗星前发；靛短外套；六节点星扣；六卡全白 |
| 主角王牌彩设 | `ACE-HEXARCH` + 竖幅全身召唤阵 + `NEG-ALWAYS` | 六臂全显、六工具；枝冠竖缝面甲；年轮核心＋六杠；根缆扎召环 |
| 反派王牌彩设 | `ACE-NULLSERAPH` + 竖幅仰视圣所 + `NEG-ALWAYS` | 无面瓷头；三重金环黑日；八条卡页翼带；上二下二共四臂；擦除方块 |
| 四格启动页 | `STYLE-BW` + `LAYOUT-P1` + `CITY-SOURCE` + `CHAR-T` + `CHAR-FORKLING` + `NEG-ALWAYS` | 右起四格；3 个全空气泡；底格占半页；底部主角**举左臂**；招牌无字 |
| 整页单格降临 | `STYLE-BW` + `LAYOUT-P4` + `ACE-HEXARCH` + `CHAR-T` + `CHAR-FORKLING` + `CITY-SOURCE` + `NEG-ALWAYS` | 单格；2 个全空气泡；六臂全显；主角背身**抬左臂**；无字无签名 |
| 后续任意新页 | `STYLE-BW` + 页型块（P1/P2/P3/P4）+ 场景块 + 出场角色块 + `NEG-ALWAYS` | 先查左右腕、气泡数量与空白、手指与道具数、任何伪文字，再入稿 |

**负向约束永远不要省**：本模型会倾向在招牌、卡面、屏幕、衣饰上写伪字；一旦发现任何字母／数字／假字／水印，该图不得直接进入成书，必须清理或重生成。  
**图像模型不擅长精确左右**：生成后 100% 人工核对左腕爻盘与角色数；本次两张 pilot 均靠无损镜像修正，后续优先把左右要求写成显式视角句（如 “when he faces the viewer, the bracer is on the viewer's right arm”）。

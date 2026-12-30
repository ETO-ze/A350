> **历史版本**　此页保存原 Drive 与 Q1-C 资料导航。现用 [Q26.1](mechanical/Interface/Q26/) 和 [首页](README.md)。请勿按旧版清单采购、加工或接线。

# A350 · 桌面六轴视觉分拣工作站

A350 面向桌面电子件分拣。T1 常闭钩指可以提起小件盒、带盖六槽盒，或一块装在托框内的 99 mm 方板。T2 双吸盘拾取轻薄试片。机械臂在两个固定工位自动换工具。上位机负责视觉和任务规划，RoboBridge G4 S2 用两条 CAN 总线分别连接底座至肘和前臂至末轴。

**工程原型 P1，当前新制版本取 Drive 六轴接线、E 光学架、R1 钩指。** 水平工作半径 350 mm、T1 净工件 300 g、T2 平整试片 60 g 是设计目标。装配模型已按关节接口重建。尚无实物装配、负载、精度和安全试验结论。

![A350 Drive 整站机械臂带起 C6 六槽盒](docs/images/DriveHero.png)

[整站分拣与自动换工具 · 109 秒](simulation/A350-Drive.mp4)　[六槽盒装料与四向称量 · 34 秒](simulation/A350-Beam.mp4)　[字幕、时间点与动画源文件](simulation/)

**装配台直接下载**　[离线包，含三套嘉立创工程、整站 STEP、标签和查询工具](https://github.com/ETO-ze/A350/releases/download/drive-assembly-01/A350-C6-Bench.zip) · [580 页合订册](https://github.com/ETO-ze/A350/releases/download/drive-assembly-01/A350-C6-Bench.pdf) · [按线号和工序查图](assembly/Drive/Bench/) · [47 场景 Blender 分解图](https://github.com/ETO-ze/A350/releases/download/drive-assembly-01/A350-Stages.blend) · [六段带章节和中文字幕的影片](https://github.com/ETO-ze/A350/releases/tag/drive-assembly-01)

**先装 S2 和 FIO1**　[翻板支架与备料](hardware/Flip99/) · [加工图与逐脚图](hardware/Flip99/A350-Flip99.pdf) · [510 件定位册](hardware/Flip99/A350-Flip99-Populate.pdf) · [A4 原大核对纸](hardware/Flip99/A350-Flip99-Scale.pdf) · [翻面动画](simulation/A350-Flip99.mp4) · 查背面焊脚用 `python -m a350 pad S2 J6 --face back`。

**在台架上核对输入和先导**　[IO12 三板诊断台](hardware/IO12/) · [28 页加工接线册](hardware/IO12/A350-IO12.pdf) · [嘉立创工程](hardware/IO12/A350-IO12.eprj3) · [装配 STEP](hardware/IO12/Bench/STEP/IO12-Bench.step) · [56 秒接线与逐键动画](simulation/A350-IO12.mp4) · 输入 `python -m a350 io12 --key S11` 查真空先导的回读路径。仅接模拟负载，实机运行前移走全部临时线束。

**装上臂与腕部**　[四点定位架](assembly/Drive/Jig45/) · [23 页加工与装拆册](assembly/Drive/Jig45/A350-J45.pdf) · [296 件试装 STEP](assembly/Drive/Jig45/STEP/J45-F4.step) · [49 秒撤架示范](simulation/A350-J45.mp4) · 输入 `python -m a350 jig45 N5` 查腕托的板边距离。工装用在 H1 至 F4 之间，断能并另行承托各轴，完成后拆净。

**决定是否选装肩轴助力**　[S48 设计与边界](mechanical/Assist/) · [32 页加工装配册](mechanical/Assist/A350-S48.pdf) · [A4 原大核对纸](mechanical/Assist/A350-S48-Scale.pdf) · [改件整站 STEP](mechanical/Assist/A350-S48-Drive.step.zip) · [58 秒开窗与无压试配](simulation/A350-S48.mp4) · `python -m a350 assist --path R350`。R350 净件 299.842 g 的 J2 名义峰值由 13.08 降至 7.62 N·m，尚待实测。此选件替换四件并改变限位，原固件不适用。常规 Drive 的采购表与工序仍保留。

**做第一套线束**　[25 页首件配线册](assembly/Drive/Trial/A350-Drive-FirstFit.pdf) · [六轴端面与 MT4 测孔卡](assembly/Drive/Trial/A350-Drive-Axes.pdf) · [按卷排料、查线和实测复算](assembly/Drive/Trial/) · [八件腕部托架](wiring/Wrist/Gauges/) · [28 秒试配动画](simulation/A350-Wrist-Guides.mp4)

**新制从这里开始**　[按配置下载五个加工包](https://github.com/ETO-ze/A350/releases/tag/drive-make-01) · [16 页六轴工位册](assembly/Drive/A350-Drive.pdf) · [44 页分步装配图](assembly/Drive/Stages/A350-Drive-Stages.pdf) · [按工序领料](assembly/Drive/Stages/) · [197 页加工册](fabrication/Drive/A350-Drive-Make.pdf) · [分工艺提取](fabrication/Drive/) · [全程 Blender](blender/A350-Drive.blend) · [整站 STEP](assembly/Drive/A350-Drive.step.zip) · [逐点接线](assembly/Drive/Lines.csv) · [整站下料](assembly/Drive/Cut.csv) · [采购工作簿](procurement/Drive/A350-Drive.xlsx) · [实测记录](assembly/Drive/CutRecord.csv)

**本次整合**　Drive 在原 Q1-C 上加入四处分接与六轴外部引线，把柜端、台架和机械臂放在同一个 2,054 实体的装配中。先查[五个修订线长](assembly/Drive/Change.csv)和[夹座替换](assembly/Drive/Extras.csv)。M01 快换体仍以轴线定位，T13 两侧各 0.35 mm 为样例。带盖六槽盒 C6 装六条 P14 试重件，合盖前须清点、称量和核对重心。

| 沿线查看 | 资料 |
|---|---|
| 离线查号 | `python -m a350 bench X41.01` 查接线 · `python -m a350 bench P03 --kind part` 查加工图 · `python -m a350 bench ISO-SH3-10 --kind sku` 查单台总用量 |
| 断能装配 | [工位和分解图](assembly/Drive/Stages/) · [腕端与穿台](assembly/Drive/Stages/A350-Drive-Feed.pdf) · [原寸对照](assembly/Drive/Stages/A350-Stage-Scale.pdf) · [工序记录](assembly/Drive/Stages/Record.csv) · `python -m a350 stage H-D1-2` |
| 单台加工 | [170 个图号](fabrication/Drive/Parts.csv) · [868 处孔位](fabrication/Drive/Holes.csv) · [型材锯切](fabrication/Drive/Cut.csv) · `python -m a350 make C6 --lot SLS --group Trial --out build/Nylon.zip` |
| 开盖与逐芯接线 | [41 页接线卡和备料](assembly/Drive/Pins/A350-Drive-Pins.pdf) · [A4 原寸两板图](assembly/Drive/Pins/A350-Tray.pdf) · [端子与线标互查](assembly/Drive/Pins/) · `python -m a350 pin X41.01` |
| 第一条 CAN | [底座 Y11 配装册](wiring/Taps/Y11/A350-Y11.pdf) · [肩部 Y12](wiring/Taps/Y12/) · [肘部 M3](wiring/Taps/M3/) · [第一轴装配短片](simulation/#第一轴分接装配) |
| 第二条 CAN | [第四轴 Y21 护瓦](wiring/Taps/Y21/) · [第五轴固定段和第六轴活动线](wiring/Taps/Y22/) · [五组腕部放样](wiring/Taps/Y22/Jig.csv) |
| 紧固件分袋 | [119 页按孔定位](assembly/Drive/Screws/A350-Drive-Screws.pdf) · [A4 袋签](assembly/Drive/Screws/A350-Drive-Bags.pdf) · [配套、装配先后和遮挡](assembly/Drive/Screws/) · `python -m a350 screw CP01-7` |
| 六轴负载 | [四页载荷与称量册](assembly/Drive/Loads/A350-Drive-Loads.pdf) · [101 个工况](assembly/Drive/Loads/) · [关节对照](assembly/Drive/Loads/Envelope.csv) · `python -m a350 fit-mass --design` |
| 关节断电核线 | [MT4 嘉立创工程、制板与托座](hardware/MT4/) · [8 页图册](hardware/MT4/A350-MT4.pdf) · [端标和记录表](hardware/MT4/Test/) · `python -m a350 loom-check bare --design` |
| 六轴反馈记录 | [S2 独立监听固件与接线](firmware/Trace.md) · [四套虚拟串口数据](verification/Trace/) · `python -m a350 trace --example` 可离线复现 |
| 六轴方向与零位 | [D61 装配和量测图册](mechanical/Datum/A350-D61.pdf) · [F6 保留支架试装](mechanical/Datum/Wrist/) · [配套 STEP、记录表与说明](mechanical/Datum/) · [装拆动画源文件](blender/A350-D61.blend) · `python -m a350 datum --example --touch` |
| 托具装料 | [14 页导柱装料与单秤翻向图册](mechanical/Beam/A350-Beam.pdf) · [加工与离机拍照](mechanical/Beam/) · [称量台 Blender](blender/A350-Beam.blend) · `python -m a350 beam-photo --example` |
| 装配参考 | [主线实测册](wiring/Wrist/A350-Strands.pdf) · [Q1-C 工位册](assembly/Q1C/A350-Q1C.pdf) · [六槽盒图册](mechanical/C6/A350-C6.pdf) · [装盒影片](simulation/A350-C6.mp4) |

<details>
<summary>早期场景、离线观看和通用动作影片</summary>

[小件盒版整机 STEP](mechanical/Options/A350-R1-P11.step.zip) · [电路板托框与整机](mechanical/B99/) · [两档装载 Blender](blender/A350-R1-Station.blend) · [含台架和配气的整站 STEP](support/A350-Workcell.step.zip) · [整站 Blender](blender/A350-Workcell.blend) · [桌面版 Blender](blender/A350-Station-Vision.blend) · [全高清换刀与分拣动画](simulation/A350-studio.mp4) · [三维回放](simulation/A350-cycle.mp4) · [下载离线三维页面](simulation/A350.html) · [桌面版装配 STEP](mechanical/A350-Station.step)

双击下载的 HTML 即可离线看整机、选择零件、拆解、回放和查看六轴角度。两种工具依次作业，完成一次名义循环需要 108.96 秒。动作和载荷来自计算。Blender 影片用 21 个镜头展示 50.48 秒的剪辑，另有 [中文字幕](simulation/A350-studio.zh.srt)和[镜头时间对照](simulation/data/shots.csv)。三维回放版为 37.30 秒。以上视频均由模型生成。早期全站动画保留 462 件安装基准。实际装载用 P11、B99 或 C6 各自图纸。新制腕部、穿台和整站接线先看 [Drive 变更](assembly/Drive/)，共用工序保留 Q1-C 图号。

</details>

在[接线表](assembly/Drive/Lines.csv)可查 273 条连接。要追线，可以在仓库根运行 `python -m a350 wire --drive LS7.4`。输出包括解锁传感器到柜端、经 X51 到压力开关的两段线号、端点、芯色和领料依据。查同名阀口时用 `python -m a350 wire --drive V1.1 --family AIR`。查灯光触发可用 `python -m a350 wire --drive RW4.P2`，从 K4.14 沿 LT-02、LT-06 找到 PD4.T1+，再对照 [CR4 负载与进线](wiring/Cabinet/#cr4-五只继电器的分料)。量好来料后用[样线尺寸命令](wiring/Wrist/#样线尺寸检查)复核前臂和夹口余量。整束试装可运行 `python -m a350 fit-loom --trunk --design` 查看最紧的线对，再按 [27 项表](wiring/Wrist/#从穿台到夹口的整束样线)记录实测外径和偏差。 省略 `--drive` 时查原 Q1-C。

### 先选要搬的工件

| 小件盒与试重条 | S2 与 FIO1 试件 |
|---|---|
| ![P11 与 P14](docs/images/BalancePair.png) | ![双载板](docs/images/B99Pair.png) |
| [P11 小件盒](mechanical/Options/)内腔 21 × 36 × 10.5 mm，左侧配平。独立验证 300 g 时整套换成对称试重条 | [B99 托框](mechanical/B99/)将一块断电样板固定在四角。图中是两种装配，一次运一副 |
| [钩口与配平图册](mechanical/Grip/A350-Grip.pdf) · [分步装配](blender/A350-Balance.blend) | [加工与装配图册](mechanical/B99/A350-B99.pdf) · [装板及搬运影片](simulation/A350-B99.mp4) · [字幕](simulation/A350-B99.zh.srt) |

| 六槽盒 C6 | T2 双吸盘 |
|---|---|
| ![六槽盒](docs/images/Q1Carrier.png) | ![双吸盘](docs/images/Vacuum.png) |
| [六槽盒](mechanical/C6/)每槽净空 70 × 12.8 × 8.65 mm。六条试重件净重约 299.842 g，整副约 402.127 g。与 B99 共用两座，换右侧标签和识别配置 | 64 × 52 mm 平整密封试片，两吸盘间距 30 mm。先确认表面、密封和失压承托。T1 工装变化时 T2 不动 |

P11 与 B99、C6 之间切换须同时更换 T1 载具、两座和空位码。两块控制用 PCB 留在控制盒里。试件板单独准备。

### 先做哪几件

快换主盘的原厂接口是首件依赖。先看 [六页快换图](mechanical/Interface/RFQ/A350-QC11.pdf) 与 [厂家交流包](mechanical/Interface/A350-Q1C-RFQ.zip)。其中只含本机配套的客户侧几何和空白表。收到订单版安装图后，按 [回件说明](mechanical/Interface/) 核对相关孔位和接头，避免提前加工相连的零件。

两把工具共用一套[台架量检工装](mechanical/Interface/Dock/)。[10 页工位图册](mechanical/Interface/Dock/A350-Dock.pdf)和[Blender 取套演示](blender/A350-Dock.blend)说明如何逐颗测量 M5 螺钉、确认定位套的最远伸出、核对两座预接合高度。用 `python -m a350 fit-dock --design` 可以直接看尺寸链。三维文件里的 2.20 mm 是贴平状态，向前移动至名义止点是 2.28 mm。回图要确认装上防尘盖后的实际净深。

[分批试制](procurement/Drive/)从控制板、气爪与钩指、三类 T1 工装开始。用 [Drive 工作簿](procurement/Drive/A350-Drive.xlsx)按台数、配置、样板和库存计算备料。命令行可运行 `python -m a350 quote B99-S2 --drive --samples S2`。KIT 共 465 个料号，含 14 项现场范围。快换供方未签图，分接件待询价。原 [Q1-C 的估价](procurement/)单独保留。

### 设计资料

| 入口 | 内容 |
|---|---|
| [17 组总装](assembly/Drive/) · [Q1-C 共用工序](assembly/Q1C/) · [台上原紧固记录](assembly/Q1C/Fasteners.csv) | 现版采用 W01E、[E 版视觉安装](wiring/Light/)、[六轴分线](wiring/Taps/)和 [六槽盒](mechanical/C6/)。另按 [增减料表](assembly/Drive/Extras.csv) 配新夹具和紧固件 |
| [31 页装配手册](assembly/A350-Assembly.pdf) · [分步 Blender](blender/A350-Assembly.blend) · [实测模板](assembly/Fastener-Record.csv) | 24 组分解图，含工序、图号、批头尺寸与 76 组紧固记录。第 1 页目录可点选 |
| [装配工序与检修](assembly/) · [逐颗紧固件](assembly/arm-tools.csv) | 整站 64 步，控制盒和导轨 9 步。按子装配核对 322 颗螺钉，另查 106 段装入路径 |
| [机械装配](mechanical/A350-Arm.step) · [零件说明](mechanical/README.md) | 肩高 194 mm，上臂 210 mm，前臂 200 mm。底座与前臂交叉滚子支承，六个 CAN 关节，ATI QC-11 快换 |
| [快换订货与接口确认](mechanical/Purchase-QC11.md) | M01 为含位置反馈的原厂配套件，认可图未到。与分离面关联的零件先核图再投料 |
| [Drive 加工册](fabrication/Drive/A350-Drive-Make.pdf) · [数字图号索引](fabrication/Drive/) | 197 页 A3，含 143 种加工件与 27 种型材截段，868 处独立孔位、151 个剖面页。[原 108 页版](mechanical/Drawings/)保留作对照 |
| [分级试重](mechanical/Options/) · [三级装配 STEP](mechanical/Options/Carrier-300g.step) | 四档小件盒配平、三档试重。前后各一至三条。三级净试重约 299.842 g，含工装约 402.554 g |
| [自制件](mechanical/STEP/) · [用料与数量](mechanical/Parts.csv) | 按图号导出 STEP，附孔表、装配变换和螺钉旋入量 |
| [主控 PCB](hardware/README.md) · [S2 原始工程](hardware/S2/) | 99 × 99 × 1.6 mm 双面装件六层板，包含专业版工程、Gerber、物料、贴片、首检与安装资料 |
| [FIO1 接口板](hardware/FIO/) · [原理图](hardware/FIO/Documents/FieldIO.pdf) · [Gerber](hardware/FIO/Fabrication/A350-FIO1-Gerber.zip) | 独立 24 V 现场支路，8 路状态输入、4 路阀和照明输出，已导出专业版工程、BOM、钢网和贴片数据 |
| [控制盒](enclosure/) · [接线底板 STEP](wiring/Rack/A350-Patch.step) | 独立开盖、可更换护套。附钣料切割图、尼龙打印件、金色框与透明观察片 |
| [接线与端接](wiring/) · [逐芯表](wiring/Conductors.csv) | 23 束线、65 根芯线、44 位端子、胶壳料号、下料与断电核对流程 |
| [落地机架选件](support/) · [15 页工艺册](support/A350-Support.pdf) · [加工文件](support/STEP/) | 台面 1200 × 960，机构工作面离地 900 mm。22 根方管逐根下料，面板支座、套管、检修路径及工具次序均有图。早期分八组，Q1-C 分九组，Drive 分十七组 |
| [穿台与台下走线](wiring/Transfer/) · [10 页安装图](wiring/Transfer/A350-Transfer.pdf) · [反面孔位](wiring/Transfer/Taps.csv) | 20 个反面螺孔，分体导向和相机吊夹。21 段线束走到柜槽或机侧预留点。38 个线号逐芯核长。先装理线件再挂柜板 |
| [柜装版](assembly/Drive/Panel/) · [35 页配电与接管册](assembly/Drive/Panel/A350-Drive-Panel.pdf) · [柜装线标](wiring/Cabinet/A350-Cabinet-Tags.pdf) | 台下直流与配气两块背板，123 个孔、109 颗新增螺钉、177 条接线、37 条气路与排气要求。沿用柜装线标。新制长度统一取 [Drive](assembly/Drive/Cut.csv) |
| [现场接线与配气](wiring/Station/) · [26 页接线图册](wiring/Station/A350-Wiring.pdf) · [双端线标](wiring/Station/A350-Tags.pdf) | 从直流配电到关节、快换、喷射器、照明和相机，157 条现场连接、35 项气路、243 对线标 |
| [随臂布线](wiring/Cell/) · [管线 STEP](wiring/Cell/A350-Dress.step) | 早期 29 段管线供对照。现版已合入整站，无需叠加 |
| [Blender 工程](blender/) · [控制盒实装模型](blender/A350-Patch.blend) | 整站 2,725 帧，26 个镜头，85 段引线随姿态变形，控制盒和底板另有 230 帧拆盖动画 |
| [控制固件](firmware/) · [J7 协议](firmware/Protocol.md) · [只读固件](firmware/bin/) | 两路 CAN 六关节、换头反馈和握手流程。可重建。运动版须匹配本机标定与独立保护 |
| [识别与示教](vision/) · [打印标定板](vision/A350-Targets.pdf) · [CLI](a350/__main__.py) | 12 mm 镜头、P1、B99 或 C6 配置，记录出料目标，逐次识别来料，送达后复查。B99 用双标记和四个板面窗口识别空框 |
| [运动学](a350/kinematics.py) · [参数化 CAD](engineering/) | 毫米制刚体变换、末端逆解、装配脚本和实体检查 |
| [仿真与拆解](simulation/) · [原始轨迹](simulation/data/) | 11 个阶段、73 个动作段。视频、交互页面和轨迹来自同一套关节与零件数据 |
| [验证记录](verification/) | 关节原厂 STEP 对比、装配体积、逐点碰撞和负荷估算。详列检查的边界 |
| [最初的概念包](https://github.com/ETO-ze/A350/releases/tag/concept-01) · [五页方案](concept/A350-Design.pdf) | 独立保存原版 30 项资料。概念版的尺寸、预算和轨迹只用于追溯 |

### 控制与接线

![控制盒与端子底板](docs/images/Patch.png)

左侧 S2 保留六层、绿色阻焊和两面装件。右侧 FIO1 为独立的两层现场接口板，接 24 V 阀和传感器。两块板都提供嘉立创 EDA 专业版原始工程。控制盒用两只深红色尼龙上罩，便于分别拆检。端子底板可以单独加工，已接到控制板的一侧可按 [开盖俯视图](docs/images/PatchPlan.png) 逐根核对。

![机座下的配电与气路](docs/images/CabinetPair.png)

按本仓库的工作台位置装机时，采用 [CP01 与 CP02](assembly/Drive/Panel/)。双控制盒留在正面，压力开关、阀组和两条真空管在左侧。可在 [Blender 柜装工程](blender/A350-Cabinet.blend) 查看拆盖和接头方向。按 [Drive 裁线表](assembly/Drive/Cut.csv)的「每根或每对毛坯_mm」列领料，已计入柜内、穿台、随臂和两路固定光学线。使用自备机柜时，按 [功能回路图](wiring/Station/)重测现场线长。F 版台面加工另读 [H 02 的反面盲孔](wiring/Transfer/A350-Transfer.pdf#page=2)。线管先按实际护套和接头试走，核长再裁。

### 桌面和落地两种安装

已有工作台时取[台面孔位模板](wiring/Cell/Bench/)，按原支柱与四个穿线口配作。需要整站时用 [F 选件](support/)替换原台面，采用柜装版接线。框架和台面等新增件约 110.44 kg，地脚、承载、防护与现场保护由集成方按实测条件确认。

![台下配电与配气](docs/images/Chassis.png)

### 350 mm 与 300 g 的含义

[Q1 腕部改件](mechanical/Interface/) 与 [Q1-C 配线](wiring/Wrist/) 增加独立插头支承、十条末端线管与离线检查。新制柜装统一取 [Drive 裁线](assembly/Drive/Cut.csv)，含[五处长度修订](assembly/Drive/Change.csv)。[Q1-C 历史表](wiring/Wrist/Cut.csv)只用于原版复现。要在实物上留出外圈试验位，先看 [R350 四页改孔与动作图](mechanical/Reach/A350-R350.pdf)。沿用原台板时只增加四孔，左入料座移到 (−210, 280)。试验轨迹的装配、间隙与线束另算，未开放现场运行。


T1 拿带提手的专用托片，300 g 指托片以外的工件。T2 用于平整、可密封的轻片，不用吸盘吊运 300 g。350 mm 是特定腕高下的水平可达目标，在这个边界不能沿用循环中的 438 mm 高位通道。装配站将接合位、取件位、放件位都设在更靠内的位置。三级试重件在 [R350 试验](mechanical/Reach/) 中直提 22 mm，再斜向收臂。按 [Drive 随动线束分布](assembly/Drive/Loads/)，C6 六条试重件在外圈刚起提时肩轴峰值约 13.08 N·m，乘 1.4 为 18.31 N·m。若换用总重 409.3 g 的偏心替代体，则为 18.36 N·m。20 N·m 参考值有转速与散热条件，低速保持和失电防坠待实测。早期六点集中质量结果见 [C6](mechanical/C6/Loads/Limits.json) 和 [P1、B99](wiring/Wrist/Loads/)。

| 夹取托片 | 吸取薄片 |
|---|---|
| ![钩指与提手](docs/images/Grip.png) | ![双吸盘](docs/images/Vacuum.png) |
| 常闭气爪从两侧托住提手。小件盒配一对平衡片，空总成约 133.51 g | 吸盘中心距 30 mm。试片需同时盖住两只吸盘 |

### 无硬件试跑

安装 Python、NumPy、OpenCV 4.13 后在仓库根运行 `python -m a350 demo`。它用合成画面示教出料位，识别两种工件，重算路线并检查送达图。输出在 build/demo。板框版执行 `python -m a350 demo --fixture B99-S2` 或 `python -m a350 demo --fixture B99-FIO`。六槽盒用 `python -m a350 demo --fixture C6`。默认读取 E 版合成图，`--head baseline` 复看早期分项示例。用[单秤翻向工装](mechanical/Beam/)时运行 `python -m a350 weigh C6 --design`，已有两台等高秤则按 [balance 命令](mechanical/Grip/#称量命令) 复核重心。原始读数不能混用。真实设备使用单独的站点配置。示教限定在固定料槽内，不支持手拖带电关节。

| 任务 | 数据 |
|---|---|
| [E 版视线](verification/Q1Sight.json) · [识别](verification/Q1Vision.json) · [主机与固件联调](verification/Q1Host.json) | 10 种装载，39,852 条标记视线。4 类图像配置交叉测试 24 次，均拦截。虚拟联调 4 次送达、4 次使能前拒绝、4 次送达复查失败，均与预期一致 |
| [R1 钩指与提手](mechanical/Grip/) | 含偏移、角度和钩指实配误差的 1,728 个局部姿态。另以全开外廓检查 71,481 个整机位置 |
| [载板识别](mechanical/B99/Vision.json) · [主控联调](mechanical/B99/HostLoop.json) | 两种载板、六个仿真场景。入料空框不使能，出料空框报告送达失败 |
| [控制器轨迹与线束复核](verification/ProductionPaths.json) | 4 组运行条件，间隔 10 ms，共 60,584 个状态。包含一次带视觉修正的双工具循环 |
| [主机和六轴联调](verification/HostLoop.json) | 虚拟时间下完成一次双工具作业，含图像识别、串口协议、六轴命令应答与保持后卸力 |
| [软件故障测试](verification/Controller.json) | 4 轮动作、54 种故障和 6 种拒绝启动场景 |
| [固件指令仿真](verification/Cortex.json) | 读取编译后的二进制，检查虚拟寄存器和串口帧。实际时序和板上电平未验证 |
| [视觉验证](verification/Vision.json) | 18 个合成棋盘视角、19 种拒绝场景。另有 [视线检查](verification/Sight.json) 和 [相机模拟器](verification/CameraEmu.json) |

### 查看与修改

完整解压仓库。先打开 [Drive 整站](assembly/Drive/)，按零件代号查材料和工艺。在仓库根目录运行以下命令可检查主要装配关系。CAD 环境使用 Python 3.14、NumPy 与 cadquery-ocp-novtk 7.9.3.1.1。

~~~sh
python -m engineering.validation
python -m engineering.assembly
~~~

### 上电边界

S2 使用独立逻辑电源。关节母线与气动负载走外部电源和保护链。S2 的 J13 不能切断 CAN 关节。首件先在固定夹具和独立防坠条件下分部试装。外部急停、掉电保持、再生能量吸收、围挡和异常停机必须独立验证。

<details>
<summary>早期概念渲染与参考资料</summary>

![早期方案](concept/Preview.png)

[概念版说明](concept/README.md) · [参考来源](concept/References.md) · [交互展示](concept/A350.html)

</details>

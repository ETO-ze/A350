# A350 · 桌面六轴视觉分拣工作站

A350 面向桌面电子件分拣。T1 常闭指钩搬运带标准提手的托片，T2 双吸盘拾取轻薄试片，腕部在两个固定工位自动对接。上位机负责视觉和任务规划，RoboBridge G4 S2 用两条 CAN 总线分别连接底座至肘和前臂至末轴。

**P1 为工程原型。** 水平工作半径 350 mm、T1 净工件 300 g、T2 平整试片 60 g 是设计目标。装配模型已按关节接口重建。尚无实物装配、负载、精度和安全试验结论。

![A350 全站和相机](docs/images/Station.png)

[含台架和配气的整站 STEP](support/A350-Workcell.step.zip) · [整站 Blender](blender/A350-Workcell.blend) · [桌面版 Blender](blender/A350-Station-Vision.blend) · [全高清换刀与分拣动画](simulation/A350-studio.mp4) · [三维回放](simulation/A350-cycle.mp4) · [下载离线三维页面](simulation/A350.html) · [桌面版装配 STEP](mechanical/A350-Station.step)

双击下载的 HTML 即可离线看整机、选择零件、拆解、回放和查看六轴角度。两种工具依次作业，完成一次名义循环需要 108.96 秒。动作和载荷来自计算。Blender 影片用 21 个镜头展示 50.48 秒的剪辑，另有 [中文字幕](simulation/A350-studio.zh.srt)和[镜头时间对照](simulation/data/shots.csv)。三维回放版为 37.30 秒。两部视频均由模型生成。

| 入口 | 内容 |
|---|---|
| [31 页装配手册](assembly/A350-Assembly.pdf) · [分步 Blender](blender/A350-Assembly.blend) · [实测模板](assembly/Fastener-Record.csv) | 24 组分解图，含工序、图号、批头尺寸与 76 组紧固记录。第 1 页目录可点选 |
| [装配工序与检修](assembly/) · [逐颗紧固件](assembly/arm-tools.csv) | 整站 64 步，控制盒和导轨 9 步。按子装配核对 322 颗螺钉，另查 106 段装入路径 |
| [机械装配](mechanical/A350-Arm.step) · [零件说明](mechanical/README.md) | 肩高 194 mm，上臂 210 mm，前臂 200 mm。底座与前臂交叉滚子支承，六个 CAN 关节，ATI QC-11 快换 |
| [快换订货与接口确认](mechanical/Purchase-QC11.md) | M01 为含位置反馈的原厂配套件，认可图未到。与分离面关联的零件先核图再投料 |
| [自制件图册](mechanical/Drawings/A350-Parts.pdf) · [数字图号索引](mechanical/Drawings/) | 106 页 A3，含 98 种零件、523 处独立孔位、77 个断面和 14 份 [1∶1 DXF](mechanical/Profiles/) |
| [分级试重](mechanical/Options/) · [三级装配 STEP](mechanical/Options/Carrier-300g.step) | 空盒替换为 1 至 3 片可称量试片。净试重目标 100、200、300 g，单列四种配置及对应螺钉 |
| [自制件](mechanical/STEP/) · [用料与数量](mechanical/Parts.csv) | 按图号导出 STEP，附孔表、装配变换和螺钉旋入量 |
| [主控 PCB](hardware/README.md) · [S2 原始工程](hardware/S2/) | 99 × 99 × 1.6 mm 双面装件六层板，包含专业版工程、Gerber、物料、贴片、首检与安装资料 |
| [FIO1 接口板](hardware/FIO/) · [原理图](hardware/FIO/Documents/FieldIO.pdf) · [Gerber](hardware/FIO/Fabrication/A350-FIO1-Gerber.zip) | 独立 24 V 现场支路，8 路状态输入、4 路阀和照明输出，已导出专业版工程、BOM、钢网和贴片数据 |
| [控制盒](enclosure/) · [接线底板 STEP](wiring/Rack/A350-Patch.step) | 独立开盖、可更换护套。附钣料切割图、尼龙打印件、金色框与透明观察片 |
| [接线与端接](wiring/) · [逐芯表](wiring/Conductors.csv) | 23 束线、65 根芯线、44 位端子、胶壳料号、下料与断电核对流程 |
| [落地机架选件](support/) · [15 页工艺册](support/A350-Support.pdf) · [加工文件](support/STEP/) | 台面 1200 × 960，机构工作面离地 900 mm。22 根方管逐根下料，面板支座、套管、检修路径及工具次序均有图。整站 STEP 解压后按八组展开 |
| [穿台与台下走线](wiring/Transfer/) · [10 页安装图](wiring/Transfer/A350-Transfer.pdf) · [反面孔位](wiring/Transfer/Taps.csv) | 20 个反面螺孔，分体导向和相机吊夹。21 段线束走到柜槽或机侧预留点。38 个线号逐芯核长。先装理线件再挂柜板 |
| [柜装版](wiring/Cabinet/) · [32 页配电与接管册](wiring/Cabinet/A350-Cabinet.pdf) · [柜装线标](wiring/Cabinet/A350-Cabinet-Tags.pdf) | 台下直流与配气两块背板，123 个孔、109 颗新增螺钉、173 条接线、37 条气路与排气要求。选用柜装版时用本目录的下料表和线标 |
| [现场接线与配气](wiring/Station/) · [26 页接线图册](wiring/Station/A350-Wiring.pdf) · [双端线标](wiring/Station/A350-Tags.pdf) | 从直流配电到关节、快换、喷射器、照明和相机，157 条现场连接、35 项气路、243 对线标 |
| [随臂布线](wiring/Cell/) · [管线 STEP](wiring/Cell/A350-Dress.step) | 29 段外部线束、气路和弯曲空间，与全站 STEP 叠放 |
| [Blender 工程](blender/) · [控制盒实装模型](blender/A350-Patch.blend) | 整站 2,725 帧、10 个镜头，控制盒和底板另有 230 帧拆盖动画 |
| [控制固件](firmware/) · [J7 协议](firmware/Protocol.md) · [只读固件](firmware/bin/) | 两路 CAN 六关节、换头反馈和握手流程。可重建。运动版须匹配本机标定与独立保护 |
| [识别与示教](vision/) · [打印标定板](vision/A350-Targets.pdf) · [CLI](a350/__main__.py) | 12 mm 镜头、10 个 ArUco 标记。记录出料目标，逐次识别来料，送达后复查 |
| [运动学](a350/kinematics.py) · [参数化 CAD](engineering/) | 毫米制刚体变换、末端逆解、装配脚本和实体检查 |
| [仿真与拆解](simulation/) · [原始轨迹](simulation/data/) | 11 个阶段、73 个动作段。视频、交互页面和轨迹来自同一套关节与零件数据 |
| [验证记录](verification/) | 关节原厂 STEP 对比、装配体积、逐点碰撞和负荷估算。详列检查的边界 |
| [最初的概念包](https://github.com/ETO-ze/A350/releases/tag/concept-01) · [五页方案](concept/A350-Design.pdf) | 独立保存原版 30 项资料。概念版的尺寸、预算和轨迹只用于追溯 |

### 控制与接线

![控制盒与端子底板](docs/images/Patch.png)

左侧 S2 保留六层、绿色阻焊和两面装件。右侧 FIO1 为独立的两层现场接口板，接 24 V 阀和传感器。两块板都提供嘉立创 EDA 专业版原始工程。控制盒用两只深红色尼龙上罩，便于分别拆检。端子底板可以单独加工，已接到控制板的一侧可按 [开盖俯视图](docs/images/PatchPlan.png) 逐根核对。

![机座下的配电与气路](docs/images/CabinetPair.png)

按本仓库的工作台位置装机时，采用 [CP01 与 CP02](wiring/Cabinet/)。双控制盒留在正面，压力开关、阀组和两条真空管在左侧。可在 [Blender 柜装工程](blender/A350-Cabinet.blend) 查看拆盖和接头方向。[柜版裁线表](wiring/Cabinet/Cut.csv)已计入柜内转接与穿台段。使用自备机柜时，按 [功能回路图](wiring/Station/)重测现场线长。两套下料表请勿叠加。F 版台面加工另读 [H 02 的反面盲孔](wiring/Transfer/A350-Transfer.pdf#page=2)。线长最紧的 AX-11 先试走再裁。

### 桌面和落地两种安装

已有工作台时取[台面孔位模板](wiring/Cell/Bench/)，按原支柱与四个穿线口配作。需要整站时用 [F 选件](support/)替换原台面，采用柜装版接线。框架和台面等新增件约 110.44 kg，地脚、承载、防护与现场保护由集成方按实测条件确认。

![台下配电与配气](docs/images/Chassis.png)

### 350 mm 与 300 g 的含义

T1 拿带提手的专用托片，300 g 指托片以外的工件。T2 用于平整、可密封的轻片，不用吸盘吊运 300 g。350 mm 是特定腕高下的水平可达目标，在这个边界不能沿用循环中的 438 mm 高位通道。装配站将接合位、取件位、放件位都设在更靠内的位置。详细计算见 [边界位姿](verification/Edge350.csv)。

| 夹取托片 | 吸取薄片 |
|---|---|
| ![钩指与提手](docs/images/Grip.png) | ![双吸盘](docs/images/Vacuum.png) |
| 常闭气爪从提手两侧扣入。小件盒和提手随托片共约 109 g | 吸盘中心距 30 mm。试片需同时盖住两只吸盘 |

### 无硬件试跑

安装 Python、NumPy、OpenCV 4.13 后在仓库根运行 `python -m a350 demo`。它用合成画面示教出料位，识别两种工件，重算路线并检查送达图。输出在 build/demo。真实设备使用单独的站点配置。示教限定在固定料槽内，不支持手拖带电关节。

| 任务 | 数据 |
|---|---|
| [控制器轨迹与线束复核](verification/ProductionPaths.json) | 4 组运行条件，间隔 10 ms，共 60,584 个状态。包含一次带视觉修正的双工具循环 |
| [主机和六轴联调](verification/HostLoop.json) | 虚拟时间下完成一次双工具作业，含图像识别、串口协议、六轴命令应答与保持后卸力 |
| [软件故障测试](verification/Controller.json) | 4 轮动作、54 种故障和 6 种拒绝启动场景 |
| [固件指令仿真](verification/Cortex.json) | 读取编译后的二进制，检查虚拟寄存器和串口帧。实际时序和板上电平未验证 |
| [视觉验证](verification/Vision.json) | 18 个合成棋盘视角、19 种拒绝场景。另有 [视线检查](verification/Sight.json) 和 [相机模拟器](verification/CameraEmu.json) |

### 查看与修改

完整解压仓库。先打开机械装配 STEP，按零件代号查材料和工艺。在仓库根目录运行以下命令可检查主要装配关系。CAD 环境使用 Python 3.14、NumPy 与 cadquery-ocp-novtk 7.9.3.1.1。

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

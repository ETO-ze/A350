> [Q26.1 首件](../../mechanical/Interface/Q26/)　沿用基础结构。快换、停靠、低位走线、端接及相关零件以新图为准。请勿按原版整包下单。

# A350 Drive · 六轴接线与装配

[16 页 A3 接线与试装册](A350-Drive.pdf) · [整站 STEP 压缩包](A350-Drive.step.zip) · [整站影片](../../simulation/A350-Drive.mp4) · [中文字幕](../../simulation/A350-Drive.zh.srt) · [整站动画源工程](../../blender/A350-Drive.blend) · [本版采购工作簿](../../procurement/Drive/A350-Drive.xlsx) · [逐点接线](Lines.csv) · [下料表](Cut.csv) · [现场记录空表](CutRecord.csv)

在 Q1-C 的装配基准上，Drive 将六个电机的外部引线分别画到插头尾套面。主干从柜端穿过台面，经底座、肩、肘和前臂到达腕部。夹具为有盖六槽盒 C6，T1 在取料点上方 32 mm。**这是断能试配和询价用的数字总装。** M01 只标轴线，T13 两侧各 0.35 为计算示例。快换体、压接内部、动力保护和实际摆动仍要用供方资料及样机验证。

![从肩部到腕部的主束与吊挂分接](../../docs/images/DriveLift.png)

[工位册](A350-Drive.pdf)第 2 页看两路拓扑，第 3 页可逐芯核线，第 4 页查 16 个毛坯和两根柜内参考线。第 5 至 12 页给出改版夹座投影、装配方向和放样位置，第 13 页核 22 条主线的收放，第 14 页看台架与穿台。第 15 和 16 页可单独打印记录首件。所有图形均为设计模型。

[离线工位包与 580 页手册](Bench/)将常用图纸、领料表、原寸打印件和板图分组收录。解压后可直接执行 `python bench.py CP02-7`。仓库里用 `python -m a350 bench CP02-7`。

### 腕部合装时怎样定位

[J45 可拆定位架](Jig45/)借用 W01E 上的六个孔，合装时在 A21、A31、A42、A52 下方定位。配套 [加工与装拆册](Jig45/A350-J45.pdf)、[A4 原寸纸](Jig45/A350-J45-Scale-A4.pdf)、[撤架动画](../../simulation/A350-J45.mp4)和[空载复测表](Jig45/Blank.csv)。用 `python -m a350 jig45` 查询板边定位尺寸。只在断能、独立支承下使用，F4 后取净，保留原机零件表。

### 配线先做一段样件

用 `python -m a350 precut C02-B` 核对 Y21 至 Y22 的 24 AWG 双绞段。[试配册第 11 页](Trial/A350-Drive-FirstFit.pdf#page=11)有六条原寸样带，保留两端试配长度，待测量端头和路径后再复核。看 [FF 首件说明](Trial/) 分清毛坯、成品和专用尾线。用 `python -m a350 precut M2` 对照肩轴的独立接口，按[端面卡](Trial/A350-Drive-Axes.pdf)区分两个对插面和 MT4 焊盘号。只测完全脱离设备的无源样束。

## 先按工位排装配顺序

[44 页装配卡](Stages/A350-Drive-Stages.pdf)从钢架开始，列出 114 道工序和 10 张局部详图。点击蓝色编号可以回查预装工位。选 [S 袋](Stages/Bags.csv)，按 [CS 螺钉图](Screws/A350-Drive-Screws.pdf)核每一孔。台下和腕端用 [H 穿线图](Stages/A350-Drive-Feed.pdf)与 [A4 原寸对照](Stages/A350-Stage-Scale.pdf)。临时让位的直段不增加切长。装配、暂放、检验和 Blender 场景的对应关系见[工位说明](Stages/)。

```sh
python -m a350 stage O27
python -m a350 stage CP01-7
python -m a350 stage 07/HA-V3
```

## 一套整机该用哪些资料

有盖六槽盒可先按[独立装料与四向称量图](../../mechanical/Beam/A350-Beam.pdf)在工作台完成。GB8 导柱只在装料时用，进工位前须全部回收。选用的 [GB 系列工装](../../mechanical/Beam/) 单独备料，不占用 Drive 裁线和主机物料。

| 工序 | 用哪份资料 | 应拿到的结果 |
|---|---|---|
| 选托具和备料 | [Drive 工作簿与分批清单](../../procurement/Drive/) | 一台整站选 C6。需三类 T1 托具轮换选 KIT。不要再叠加各分接小套件 |
| 提取图纸 | [197 页加工图册、柜板和型材](../../fabrication/Drive/) · [分配置数量](../../fabrication/Drive/Parts.csv) | 选定一种配置。只打样尼龙件可运行 `python -m a350 make C6 --lot SLS --group Trial --out build/Nylon.zip` |
| 按袋备好紧固件 | [C6 定位册和离线标签查询](Screws/) · [51 行领料](Screws/Picking.csv) · [逐颗记录](Screws/Record.csv) | 519 个螺钉位置，连同配件共 647 件，已计入采购表。先查 [61 袋装配先后](Screws/Sequence.csv) |
| 机架和机构 | [工序与零件](../) · [Q1-C 装配次序](../Q1C/) · [快换询图](../../mechanical/Interface/RFQ/A350-QC11.pdf) | 保留台架、柜板、E 型相机架与 R1 钩指。受快换接口约束的件先按样件核图 |
| 制作支座 | [19 行增减明细](Extras.csv) | 替换 K17-2、K19、K16。保留 K17-1、K15 和原安装螺钉。上盖 K17Z 共 3 件 |
| 领料和做线 | [25 行线材](Stock.csv) · [140 个下料号](Cut.csv) · [32 芯展开](Budget.csv) | 按下料号领一次。动力线红黑各一根，双绞对一对计一次，成品线以外护套长度为准 |
| 控制盒和端子 | [两板落位与 23 束接线](Pins/) · [41 页逐芯图册](Pins/A350-Drive-Pins.pdf) · [59 根盒内线记录](Pins/Bench.csv) | S2 转 90°，FIO 保持原方向。先对针号，44 个托盘端位有 8 个还经过 X51。用 `python -m a350 pin S2.J9` 查整座 |
| 接线与核对 | [273 条连接](Lines.csv) · [35 页柜装、配电与配气](Panel/) · [原端点记录空表](../Q1C/PointCheck.csv) | 线号、端点和原标签都保留。空表只记实测，毛坯长以本目录为准 |
| 分接前后核线 | [MT4 被动测点板](../../hardware/MT4/) · [A4 端标](../../hardware/MT4/Test/Labels.pdf) · [记录表](../../hardware/MT4/Test/) | 断开所有设备和能源，先核 34 条散线。分接后再核 26 条路径和 18 个独立柜端的相互关系 |
| 试摆和放样 | [退让量](Travel.csv) · [腕部活动线](../../wiring/Taps/Y22/Jig.csv) · [第四轴放样](../../wiring/Taps/Y21/Jig.csv) | 在受支撑的断能样件上核对端部、活动余量、擦碰和夹口，记录实际过渡位置 |

下料长度单位为 mm。**Q1-C 图册可继续查装配工序和端点，切线时用本目录的表。** 不要把 273 条端点记录当作 273 根独立备料。盒内短线沿用[盒内资料](../../wiring/Conductors.csv)，保护联结和现场段按实配，并保留[联结清单](../../wiring/Cabinet/Bonding.csv)中的额外现场项。桌面自带支架的配置需要重新量柜端长度。

## 在台面按顺序试装

如需独立测量六轴方向和零偏，先在 A61 背面找 16、17 号孔，将方向标到正面窗口内。离机完成 F5，装好 A62Q 后再用 F6 将 A61 固定到 J6。保留支架，按 [D61 带支架附册](../../mechanical/Datum/Wrist/)和[测量主册](../../mechanical/Datum/)试装。Q61、M01 和腕部线束暂不装。独立支承和读数条件具备后再取数。只撤掉 D61 和四颗临时 M4×14，清点复核后接着装 Q61。

先卸载，隔离电源、气源并释放余压，独立支撑各轴与末端。保持端子、导线和夹件可退回修正，确认走向后再让线束厂按实际端子完成端接。以下按信号路径从柜端查到末端。实物工序依 O01–34，柜板后挂。

1. 按 [P0 穿台与主束](../../wiring/Wrist/) 的线槽号送入各芯。H-D1-1、H-D1-2 先让开 AHLOCK、AHUNLOCK 和 AH3，见[第 94 页](Screws/A350-Drive-Screws.pdf#page=94)。在 [Y11](../../wiring/Taps/Y11/) 用 K17Y 替换第二只下座，留住另一只。对准防反柱，做第一对独立 H/L 三通。M1 取短支线，C01-B 继续上行。
2. [Y12](../../wiring/Taps/Y12/) 贴合 A13，换 K19Y，原两颗 M4×25 保留。M2 的电源接 M2V，信号接 M2D。C01-C 从肩侧直至 [M3](../../wiring/Taps/M3/)，在此核 RT1。
3. [Y21](../../wiring/Taps/Y21/) 三件随动护瓦合在 P3 的公共直段。两道带头须避开出线。保留两端主芯的滑移空间。C02-S1 去 M4，C02-B 通往前臂。
4. [Y22](../../wiring/Taps/Y22/) 换装 K16Y，保留 K15 和两颗 M3×30。两极分槽，固定段沿前臂接 M5，核 RT2。三根活动段从外侧接 M6，按五个 J5 姿态逐根核对。
5. 从 S2.J14 和 J16 对照两条 CAN 总线。两路分别在 M3 和 M5 核对末端，M6 是支线。核查实际内置终端、插头针脚和分接压点。支线从三通到收发器的项目上限为 300，外部长度见 [Spurs.csv](Spurs.csv)。剩余长度还须容纳尾套、端子和电机内部布线。
6. 把实际切长、尾量和工装规格写入 [CutRecord.csv 的副本](CutRecord.csv)。在支具上核完每根活动线的两端，检查压点、标记、应力释放、拉脱、通断和隔离。保留现场接线与保护功能的独立测试记录。

| 第四轴插头与肘后夹座 | 腕端八路收放 |
|---|---|
| ![肘后分接](../../docs/images/DriveElbow.png) | ![工具端](../../docs/images/DriveTool.png) |

## 先称量，再看各轴负担

[四页载荷与称量册](Loads/A350-Drive-Loads.pdf)将整站分拣和 W01E 外圈试验分别绘图。按 636.6 g 分布质量，带六条 P14 的 C6 在 350 mm 处试提时，肩轴峰值约 13.08 N·m。日常工位中相对选型参考最接近上限的是肘轴。首件用 `python -m a350 fit-mass --blank build/lot01.csv` 建表，按[九组线材和十五组散件](Loads/)填写。每米重、增重和合并误差分别记录。电机散热、保持和线束牵引待实测。

## 六轴联动回放

在 [Blender 工程](../../blender/)中选择 Full cycle，相机贯穿取 T1、搬运六槽盒、归还 T1、取 T2、转移薄片和回位。每个整数帧对应 `simulation/data/cycle.csv` 的第 `4 × (帧号 − 1)` 个 tick，从 0 计数。最后一帧的动作时刻为 108.96 s。

[角度取样](Sampling.json)覆盖 691 个角度键，俯仰和翻转交替时分开处理。[播放偏差](Playback.csv)按 10,897 个时刻核对 130 项交接与 18 个尾套入线位置。单芯接到成对护套时保留设计偏心，同时查两芯中点。[独立重开](Blender.json)在 2,725 帧中逐个量取 118 段曲线的截面。检查动画位置时采用插值后的控制点，做线仍用各分接目录的 Knots、Shape、Jig 与本目录下的 Cut。C01-B 现在止于 P1，退让预算保留旧版较大值。

在完整工程环境的独立副本按 [Q1-C 的重建步骤](../Q1C/)生成机架、台下引线和 Q1C 的 Track、Rig、C6 数据后，执行下列命令。重新渲染插图可再运行 `blender/drive_frames.py -- plates`。

~~~sh
python -m engineering.drive_pose
python -m engineering.drive_stage
python -m engineering.drive_match
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P blender/drive_scene.py -- write skip
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P blender/drive_readback.py
~~~

## 与 Q1-C 相比，五对线需要加长

| 下料号 | 端点 | 原长 | 本版每对 | 增加 |
|---|---|---:|---:|---:|
| C01-S2 | Y12 至 M2D | 140 | **195** | 55 |
| C01-C | Y12 至 M3 | 555 | **585** | 30 |
| C02-S1 | Y21 至 M4 | 145 | **195** | 50 |
| C02-B | Y21 至 Y22 | 185 | **245** | 60 |
| C02-S2 | Y22 至 M6 | 205 | **210** | 5 |

Y21 单独试装时给 C02-B 预取 215。此版两端均按分叉实际走向展开，长芯约需 244.62，故取 245。其余 11 个驱动下料号保留原值，详见[差异](Change.csv)。既有卷料计划仍覆盖 24 AWG 总线对 7.05 m 净量及 26 AWG 短支线 0.195 m，分别备 8 m、0.5 m。首件损耗、试压与返工另核。

[展开表](Budget.csv)计入柜侧、P0、成束弧长、分出单芯、每个分接头 7 + 4.2 的试算占用、正向运动增加、10 修形和原维修预留。两芯取长，向上进到 5 的倍数。4.2 不用于设定剥线长度。外露单芯的绝缘外径、线对绞入率、尾套、压接和实际动态弯曲半径须由线束厂核定。C01-C、AX-12 的试装退让目标从 10 提到 **15**。这是允许主芯移动的空间，不能在关节上另绕一圈。

[其余八根芯管复核](Uncut.csv)计入主束角度调整，仍使用原毛坯。[六轴压降](BranchPower.csv)按原电流假设和单程备料估算。随动部分按[材料及支座预算](Moving.csv)合计约 **636.6 g**，距六轴合计预留 690 g 约 53.4 g。须逐轴称重和复核重心。合计余量不能直接换算成额外负载。

## 怎么在 CAD 里看

解压后直接打开 A350-Drive.step。17 个组已按同一原点放好，不用把分件 STEP 重复装入。保留整机参考和线端插头，已撤去重复的七条电机支路包络。第一次查看可隐藏 D-03 至 D-08，随后按需要打开台架和柜内部分。

| 组号 | 内容 |
|---|---|
| D-01 / D-02 | 509 个机构实体及 17 个保留的外部管线包络 |
| D-03 至 D-08 | 台架、直流背板、气动、管路、外部件和穿台导向 |
| D-09 | P0 的其余 21 段 |
| D-10 / D-12 / D-13 | 12 + 6 + 4 段，合计 22 条独立主线 |
| D-11 / D-14 / D-15 / D-16 / D-17 | Y11、Y12、M3、Y21、Y22，含安装件和 43 段外部分线 |

[STEP 回读](Readback.json)按源件核对 2,054 个实体、名称、外包框与体积。[55 段主臂线间检查](Pairs.csv)覆盖 1,485 组和 [29 处交接](Joins.csv)。参考姿态下的最小名义余量下界约 0.078，位于 Y12 的两根短支线单芯。底座分开见 [Y11](../../wiring/Taps/Y11/)。活动检查按各分接目录所列区段和姿态实施，不能据此推定全机任意动作无碰撞。

```powershell
python -m a350 wire M6.H --drive
python -m a350 wire C02-B --drive --direct
python -m a350 quote C6 --drive
python -m unittest engineering.drive_test
```

完整工程环境可运行 `python -m engineering.drive_cell` 重建整站并回读，`python -m engineering.drive_stock` 重算材料，`python -m engineering.drive_procure` 按当前 11 组配置重新汇总。完成插图和下料表后用 `python -m engineering.drive_book` 重建工位册并核对书签、备料号、端点和放样表。重算前把实测和回价记录保存在单独的副本。

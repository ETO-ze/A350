# A350　桌面六轴视觉分拣工作站

> **整机验证结论　暂不放行**　已复现停机请求未送达、真空丢失未报警和工位偏差超界等条件。请先看 [验证报告](verification/Final/A350-Q26-Verification.pdf) · [数据与复核方法](verification/Final/) · [首件验收表](verification/Final/Records/FirstArticle.csv)。

[技术栈与复现路径](docs/TechStack.md) · [分包下载](https://github.com/ETO-ze/A350/releases/tag/q26.1-verification-01) · [台架实测记录包](verification/Final/Records/BenchKit.zip) · [完整复算说明](verification/Final/Methods.md)

**C6 · Q26.1**　[从装配顺序开始](mechanical/Interface/Q26/)　／　[试制图册](mechanical/Interface/Q26/A350-Q26.pdf)　／　[备料工作簿](procurement/Q26/A350-Q26.xlsx)　／　[接线与下料](mechanical/Interface/Q26/Build/A350-Q26-Wires.pdf)

A350 的设计目标是在一张工作台上完成两种搬运。相机从上方定位工件，机械臂先用钩指从两侧托起装有小零件的六槽盒。放下盒子后，它把夹爪还到左座，从右座取出双吸工具，再搬运平整试片。腕部能交换工具，控制盒和相机保持固定。

![A350 六轴机械臂、双工具工位与工作台](docs/images/Q26Hero.png)

[实验室主片 · 约 69 秒](simulation/A350-Lab.mp4) · [中文字幕](simulation/A350-Lab.zh.srt) · [Blender 主片工程](blender/A350-Lab.blend) · [镜头与渲染说明](blender/Lab.md)

[53 秒换具结构与检修动画](simulation/A350-Q26.mp4) · [整站 Blender 动画源文件](blender/A350-Q26-Cell.blend) · [换具拆解工程](blender/A350-Q26.blend) · [六槽盒及视觉工位](mechanical/C6/A350-C6.pdf)

> **试制状态**　可用于报价、散件加工准备和虚拟装配。ATI 定制主盘接口与工具盘外缘定位仍待供应商确认。依赖这些尺寸的配套件先保留加工余量。没有实物负载、制动、气密、温升或安全验收记录。动画和测试结果都来自数字样机。

## 技术栈速览

| 想了解什么 | 实现与入口 |
| --- | --- |
| 如何识别工件、规划运动 | [Python 工作台](a350/workshop.py)和 [OpenCV 视觉定位](a350/vision.py)结合已知载具、ArUco 标记与示教点生成任务。 |
| 如何驱动六轴 | [RoboBridge G4 S2](hardware/S2/) 采用嘉立创 EDA 专业版设计。STM32G474VET6 上的 [C 固件](firmware/)通过两路 CAN 与关节通信。 |
| 如何复核外壳、机构和用料 | [Python 与 Open CASCADE](engineering/geometry.py)生成几何模型，按 [Q26.1 装配资料](mechanical/Interface/Q26/)核对 STEP、DXF 和[选型清单](procurement/Q26/)。 |
| 如何判断验证结果 | [整机验证](verification/Final/)包括几何干涉、动力学、有限元、虚拟控制器和故障注入。Blender 与 Cycles 用于展示动作。 |

在完整仓库根目录运行 `python -B -S -m engineering.final_verify`，仅需 Python 标准库。返回 0 说明归档校验通过。加上 `--require-release` 时本版应返回 2，表示整机仍为 HOLD。工具版本、各模块依赖和示例命令见[技术栈](docs/TechStack.md)。

## 设计指标与适用范围

| 设计目标 | 适用条件 |
| --- | --- |
| 工作半径 350 mm | 腕部竖直，在可达高度和给定姿态下的水平距离。具体工位见[运动计算](mechanical/Interface/Q26/Motion.json)和[底座净空图](mechanical/Interface/Q26/Station/Clearance/A350-Q26-Clearance.pdf) |
| T1 夹取净载 300 g | 六槽盒按规定装料，连盒约 402.3 g。另计工具和腕部质量。[载荷计算](mechanical/Interface/Q26/Loads.json) |
| T2 双吸取 60 g | 目标是轻薄平整试片。漏气、表面粗糙度、误吸和断气保持待实测 |
| 台面 1200 × 960 mm | 整站模型最大约 1200 × 968 × 1810 mm。另留护栏、管路和维修空间 |
| 三板装机元件约 447 元 | 沿用 S2 和 FIO1，新增 YT1。未含裸板、线端、损耗、焊接和运费。[整机费用单独估算](procurement/Q26/) |

## 准备首台样机

**首件先核对基座支柱。** [B02 加工图与实测表](fabrication/Q26/B02/A350-Q26-B02.pdf) · [单件 STEP](mechanical/STEP/B02.step) · [分批备料图](fabrication/Q26/Stock/README.md)。这根支柱独立于快换总成。首根合格后配齐四根，可在空台核两端孔位、有效牙长与贴合。每款整机的快换相关 23 种 37 件归入 Q 批，先询价。

**核对快换接口。** [原厂要求](mechanical/Purchase-QC11.md) · [5 页配合图](mechanical/Interface/Q26/RFQ/A350-Q26-RFQ.pdf) · [70 项回件表](mechanical/Interface/Q26/RFQ/Return.csv) · [Q26 检修与定位基准](mechanical/Interface/Q26/A350-Q26.pdf#page=29)。图中的原厂总成用于留出装配空间。请向供方取得批准图和实际带接头模型。

**选一套机械配置。** 建议首台用 Drive。S48 适合单独验证肩轴助力。整站 STEP 用于检查空间，机加工按单件图与配合表。不要混用两种肩部的结构件和紧固件。

| 配置 | 装配与对照 | 加工与计数 |
| --- | --- | --- |
| Drive | [整站 STEP](mechanical/Interface/Q26/Station/A350-Q26-Drive.step.zip) · [装配索引](mechanical/Interface/Q26/Station/Drive-Index.csv) | [199 页单件图](fabrication/Q26/Drive/A350-Q26-Drive-Shop.pdf) · 169 种，330 件 |
| S48 | [整站 STEP](mechanical/Interface/Q26/Station/A350-Q26-S48.step.zip) · [助力机构](mechanical/Assist/) | [207 页单件图](fabrication/Q26/S48/A350-Q26-S48-Shop.pdf) · 177 种，350 件 |
| 共用工装 | [测量总成](mechanical/Interface/Q26/Gauge/Q26-Setup.step) · [检修托架](mechanical/Interface/Q26/Fit/) | [9 页单件图](fabrication/Q26/Tools/A350-Q26-Tools-Shop.pdf) · 6 种，8 件 |

**做首件。** 先按[加工索引](fabrication/Q26/)核材料和工艺，用[实尺纸样](mechanical/Interface/Q26/A350-Q26-Scale.pdf)检查孔序。按[装配顺序](mechanical/Interface/Q26/)从支承台、底座、关节开始，左工具座下方要预留低位线槽。按[实测表](mechanical/Interface/Q26/Gauge/Record.csv)核环与滑板，再[量双肩与检测头间隙](mechanical/Interface/Q26/Level/A350-Q26-Level.pdf)。T13 两片垫片厚度随实物配作。

## 电控与接线

| 板卡 | 嘉立创 EDA 工程 | 图纸 | 制板文件 |
| --- | --- | --- | --- |
| S2 主控，STM32G474VET6 | [S2](hardware/S2/RoboBridge-G4-S2.eprj3) | [原理图](hardware/S2/Documents/RoboBridge-G4-Schematic.pdf) | [Gerber](hardware/S2/Fabrication/RoboBridge-G4-S2-Gerber.zip) |
| FIO1 现场输入与输出 | [FIO1](hardware/FIO/A350-FIO1.eprj3) | [电气图](hardware/FIO/Documents/FieldIO.pdf) | [Gerber](hardware/FIO/Fabrication/A350-FIO1-Gerber.zip) |
| YT1 夹爪开关和工具编码 | [YT1](hardware/YT1/A350-YT1.eprj3) | [原理图](hardware/YT1/Documents/Circuit.pdf) | [Gerber](hardware/YT1/Fabrication/A350-YT1-Gerber.zip) |

[控制盒与外壳](enclosure/) · [翻板焊接夹具](hardware/Flip99/) · [无执行器诊断台](hardware/IO12/) · [YT1 逐针接线](hardware/YT1/Wiring/A350-YT1.pdf) · [276 条线路](mechanical/Interface/Q26/Build/) · [低位线束原大样板](mechanical/Interface/Q26/Low/Layout/A350-Q26-P0.pdf) · [打印双端标识](mechanical/Interface/Q26/Build/A350-Q26-Tags.pdf)

T1 用八芯主线与两根原装开关线，按实物弯曲半径和插拔空间定长。T2 用密封编码插头。设计要求断电插拔。先核针 1、通断、短路和未用芯隔离，再按控制盒分支逐段核线。

## 离线演练与复核

[无第三方依赖的首件工具](mechanical/Interface/Q26/Offline.md) · [视觉标定与示教](vision/) · [控制器源码及只读固件](firmware/) · [控制回放与故障案例](mechanical/Interface/Q26/Control/) · [命令行入口](a350/__main__.py)

仅查线、量检和备料可运行 `python -S -m a350.workshop --help`。用 `python -S -m a350.workshop new records/P01` 可一次生成 6 张工作副本，已有目录保持原状。以下完整命令行还使用 OpenCV 和 NumPy。用本地 Python 在完整项目根目录运行。前四项可核备料、追线和测试示例。最后两项生成测量空表，保留真实读数与量具信息。自动化助手也可以调用这些命令。演示输出不得写进实测栏。

```sh
python -m a350 supply-q26 Drive --rests 1 --gauges 1
python -m a350 wire --q26 YT1.J2.2
python -m a350 q26 joined --demo
python -m a350 demo --fixture C6
python -m a350 fit-q26 --blank build/tool-pair.csv
python -m a350 level-q26 --blank build/level-pair.csv
```

真实执行器与带电气路须与离线台架分离。现场需独立验证防坠、重力保持、失压、停机、隔离和恢复。只读固件不驱动关节。任何离线测试通过都不意味着现场允许运行。

[原 Drive 资料导航](Drive-Guide.md)保留早期结构和实验记录。现行 Q26A、B、C 取代 M02、M03 及旧 T11、T21。原 273 条配线和 Q1-C 加工包已停用。总装索引中的 T11、T21 是沿用的实例名。

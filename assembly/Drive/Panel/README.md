> [Q26.1 首件](../../../mechanical/Interface/Q26/)　沿用基础结构。快换、停靠、低位走线、端接及相关零件以新图为准。请勿按原版整包下单。

# Drive 配电、配气与柜装

[35 页柜装册](A350-Drive-Panel.pdf) · [柜端 177 条连接](WireList.csv) · [37 项管路与排气记录](TubeList.csv) · [页码表](Pages.csv) · [柜版双端线标](../../../wiring/Cabinet/A350-Cabinet-Tags.pdf)

本册配合 [P 册](../Pins/) 和 [整站试装](../)。CP01 仍在台前，CP02 在左侧。沿用 [CP01 与 CP02 的机械文件、端子、气路和继电器方案](../../../wiring/Cabinet/)。不同版本的裁切和检查用表不可混用。按每页下方的 **Drive 柜装与配气** 识别本册。

**左侧挂板顺序**　离架时从背面锁好 CA7 的 2、4 孔。支承 CP02，先锁 CP02-5，才从正面 1、3 孔装大三通 TE，并接 AE1、AE3、AE4。另将 HA-V3 留到 CP02-7 紧固后再接。见[第 10 页](A350-Drive-Panel.pdf#page=10)和[台架第 14 页](../../../support/A350-Support.pdf#page=14)。

| 要做的工序 | 用本册哪一页 | 另查 |
|---|---|---|
| 备板、定尺、按顺序装背面件和器件 | [3 至 11](A350-Drive-Panel.pdf#page=3) | [孔表](../../../wiring/Cabinet/Panel-Holes.csv) · [背板螺钉](../../../wiring/Cabinet/Panel-Screws.csv) · [袋号与工具](../Screws/) |
| 接管与护套 | [12 至 15](A350-Drive-Panel.pdf#page=12) | [管号、标签和长度](TubeList.csv) · [柜侧管线中心坐标](../../../wiring/Cabinet/TubePath.csv) |
| 分槽、两侧互查和核线 | [16 至 25](A350-Drive-Panel.pdf#page=16) | [两侧逐针图](../Pins/A350-Drive-Pins.pdf#page=16) · [十条线槽占用](../../../wiring/Wrist/Duct-Fill.csv) · [现行压降估计](../BranchPower.csv) |
| 按下料号备一台 | [26 至 31](A350-Drive-Panel.pdf#page=26) | [140 个号](../Cut.csv) · [整站记录](../CutRecord.csv) · [25 项散料](../Stock.csv) · [盒内 59 条短线单独备](../Pins/Bench.csv) |
| 离机交接和继电器排 | [32 至 35](A350-Drive-Panel.pdf#page=32) | [端到端空表](../../../wiring/Cabinet/Continuity.csv) · [保护联结](../../../wiring/Cabinet/Bonding.csv) · [CR4 记录](../../../wiring/Cabinet/CR4-Witness.csv) |

**装机长度已经包含预留。** 与最初柜装表相比，[22 个号](Change.csv)改变。六对关节动力、十对 CAN、T1 尾线和五根随臂气管都在其中。如果已有 Q1-C 材料，只有其中[五对 CAN](../Change.csv)需要增加长度。表内增加值用于识别旧料，不能再加到本版毛坯上。旧料不得在活动段拼接凑长。

[第 14 页](A350-Drive-Panel.pdf#page=14)的 AHLOCK、AHUNLOCK、AH5、AH3、AH4 从柜端连续穿过 P0 到腕部。五根毛坯依次为 4035、4005、4390、4150、4215 mm。柜内图在投影边界截断，实际气管连续。H-D1-1 与 H-D1-2 先装，留出 AHLOCK、AHUNLOCK、AH3 的工具空间，见[定位册第 94 页](../Screws/A350-Drive-Screws.pdf#page=94)。[AH3](../Uncut.csv) 和 [C02-B](../Change.csv) 等项的理论余量很小，首件保留完整样段，结合两端接头、插深和实测走向后再定长。

这些数值采用设计轨迹和线径。电机内部端接、保护器件、气管材质与工作条件、接线端子、余量和拉力都需确认。所有装配记录在卸载、隔离、泄压并独立承托后进行。保护、抱持和失能措施需要现场独立设计和试验。本册没有上电、通气或运行许可。

在完整工程环境中运行 `python -m engineering.drive_panel`。脚本从 Drive 与柜装机械资料生成新版，保持旧 CP 文件不变。它在出图后回读逐芯端点、线色、备料、气动路径和通道栏位。[核对记录](Checks.json)

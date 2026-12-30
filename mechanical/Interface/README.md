> [Q26.1 首件](Q26/)　沿用基础结构。快换、停靠、低位走线、端接及相关零件以新图为准。请勿按原版整包下单。

# Q1　腕部接口与线端支承

供 A350 工程样机比对。改动集中在 A62 和快换主盘周围。现有主盘仍按外形假设建模，配合面、压缩量、出线方向和螺钉伸入量需厂商图及实件确认。禁按干涉检查用的让位体切削承压件。

## 先做散件试配

[10 页量检册](Dock/A350-Dock.pdf)和[独立台架工装](Dock/)包括四件工装、三套装配、激光标识、托座打印件和两张测量单。`python -m a350 fit-dock --design` 可查名义几何。M03 后端贴平时伸出 2.20 mm，向前的名义止点为 2.28 mm。原厂 DUST 答复须覆盖全程并考虑公差。客户侧外部引线、接头和支座另做了[连续退离检查](Dock/Stroke.csv)，不包括原厂零件和接触时序。

## 当前交流包

对外询价取 [A350-Q1C-RFQ.zip](A350-Q1C-RFQ.zip)。包内含 [六页接口图](RFQ/A350-QC11.pdf)、[询价说明](RFQ/Exchange.md)、[空白答复表](RFQ/Return.csv)、[站位](RFQ/Stations.csv)、[156 个实体索引](RFQ/Index-C.csv)、10 个 STEP 和 SHA256SUMS.txt。不要整目录转发，RFQ 还保留早期对照版本。首轮先答复主盘总高、工具侧配合和气电接口三项。

回件在仓库外另存，用工程环境执行以下命令。请用新建结果目录，程序仅在本地读取回件，原件与报价不写入 Git。

```powershell
python -m engineering.qc_return "D:/Incoming/QC11" --out build/return-001
```

- 返回 2 或 HOLD 时查看 Issues.csv。缺项、非数值、错误页码、超出试排条件、缺失文件或模型交叠都要求处理。回件和试排有差别时，按实际图纸调整并复算。
- 返回 0 和 MANUAL_REVIEW 表示结构化资料通过初筛。程序核对页码是否存在，无法鉴定文件内容、签章或供方。先查 PDF 和公差链，再检查实际装配及运动。Result.json 记录输入摘要，Fields.csv、Bodies.csv 和 Witness.csv 给出逐项结果与局部检测体。Common.csv 列出正体积相交超过 0.001 mm³ 的组合，包括可能的密封、螺纹或弹针重合。须逐项判读。
- 检查不自动配准，按 A61 坐标原样读入。工具盘相对腕侧的供应商模型仍仅在轴向六个站位检查相交，另查两个工具盘各自对 M03 的 Ø19 至 Ø24.99、深 2.28 环带包络，不证明偏斜、极限尺寸、磨损、失压或相邻站位安全。所有回件均需重新核对实际重量、重心、气密、原线出口、接头工具空间和订单图。没有依据自动批准制造、采购或运行的流程。

[回件测试](ReturnTests.json) 用临时合成的 9 个简化体和一页测试 PDF。正例止于 MANUAL_REVIEW，27 项故障均检出，其中包括两盘各一项套端移至前止点才发生的干涉。这些测试数据不代表原厂回件。

## 装配关系

1. 用 [A62Q](STEP/A62Q.step) 替换 A62，装配位号沿用 A62。保留 K26。新增两孔在 A62 的 +Y 面，用 [孔表](Drill.csv) 和 STEP 一起核对。
2. 先用两枚 M3×12 固定 [Q61](STEP/Q61.step)，再装主盘和 M8 模块。装完模块后根部工具无法直进。检查 [工具通道](Tools.csv) 和 [紧固件](Fasteners.csv)。
3. LS7、LS8 提案均向 +u 出线，分别在 d = 108.70、124.20 下转。每个接头放两片 [Q63](STEP/Q63.step)，[Q62](STEP/Q62.step) 自 +u 合拢，两枚 M3×22 配 M3 螺母。只支承接头直身。软衬按来料直径调整，图中无压缩，不能由此判定防拔力。
4. 在 [Q1-C 线束](../../wiring/Wrist/) 核对配线。腕部支承改件合计增重 27.24 g，另计两对接头各 10 g。此项质量估计已加入 [36 组负载计算](../../wiring/Wrist/Loads/)。

[改件明细](Changes.csv) · [打印件](STL/) · [模型回读](StepReadback.csv) · [接合间隙](Clearance.csv) · [换装对比](Fit.json)

## 询价边界

[RFQ](RFQ/) 共用右手坐标系，mm。原点为 A61 端面中心，+Y 朝夹具，X = u，Y = d − 99，Z = v。只叠加同一工具号。Robot 固定到腕侧，T1 和 T2 各自对应 Rack1、Rack2。零件身份见 [索引](RFQ/Index.csv)。**Q1-C 以 [Umbilical-C.step](RFQ/Umbilical-C.step) 整组替换 Umbilical.step**，索引中同名的旧组同时替换为 [13 项新索引](../../wiring/Wrist/FanIndex.csv)。[接口站位](RFQ/Stations.csv) 标示孔轴和连接区域。NoGo 给 M01 限界，Gauges 表示局部螺杆通道，均为检查体。多个检查体相交不意味着安装两个实体。

P1 对 M8 模块只有 0.05 mm 名义间隙。Q1 的 M01 让位目标为 1.00 mm，包含 MC-3、MC-4 和 MC-5。MC-5 轴线暂按离接合面 10.50 mm，横移试算不能代替订单尺寸。若厂商无法认可，调整客户侧接口并复算。不可对供应商承压件开槽、扩孔或自行改变气道。

## 复算

在仓库根目录使用工程计算环境，按以下次序运行。运行时间较长。五批可以分别给出编号，全部完成后再 join。

```powershell
python -m engineering.wrist_parts
python -m engineering.wrist_motion 0 1 2 3 4
python -m engineering.wrist_motion join
python -m engineering.wrist_load
# 再按 wiring/Wrist 生成 Q1-C 末段，完成后才能重新打包
python -m engineering.qc_request
python -m engineering.qc_book
python -m engineering.qc_test
python -m engineering.qc_packet
```

[Motion.json](Motion.json) 覆盖 71,481 个时刻。分别对 W11 载具加两排试重包络、WB1 两种板的并集计算刚体接触。每 10 ms 检查随臂段对刚体，每 100 ms 检查支路之间。[Q1-C 末段](../../wiring/Wrist/FanMotion.json) 另覆盖外圈。对 [六种偏移](Offsets.csv) 的 T1、T2 分别检查了贴合、离开 0.5、2、5、10 和 16 mm 的潜在干涉，[检查表](OffsetHits.csv) 无阳性项。偏移是灵敏度试算，未证明连续退离和偏斜接合。P4 最终形状以 [Q1-B 增量复算](../../wiring/Wrist/Flex.json) 为准。装配偏差、柔性变形、插头公差和两帧间隙仍须验证。

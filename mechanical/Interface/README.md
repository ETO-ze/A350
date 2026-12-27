# Q1　腕部接口与线端支承

供 A350 工程样机比对。改动集中在 A62 和快换主盘周围。现有主盘仍按外形假设建模，配合面、压缩量、出线方向和螺钉伸入量需厂商图及实件确认。禁按干涉检查用的让位体切削承压件。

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
```

[Motion.json](Motion.json) 覆盖 71,481 个时刻。分别对 W11 载具加两排试重包络、WB1 两种板的并集计算刚体接触。每 10 ms 检查随臂段对刚体，每 100 ms 检查支路之间。[Q1-C 末段](../../wiring/Wrist/FanMotion.json) 另覆盖外圈。对 [六种偏移](Offsets.csv) 的 T1、T2 分别检查了贴合、离开 0.5、2、5、10 和 16 mm 的潜在干涉，[检查表](OffsetHits.csv) 无阳性项。偏移是灵敏度试算，未证明连续退离和偏斜接合。P4 最终形状以 [Q1-B 增量复算](../../wiring/Wrist/Flex.json) 为准。装配偏差、柔性变形、插头公差和两帧间隙仍须验证。

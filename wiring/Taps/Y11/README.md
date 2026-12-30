# Y11 · 在固定底座分出第一轴的线

> [Q26.1 低位实配](../../../mechanical/Interface/Q26/Low/Layout/)　局部几何沿用。新制下料看 Q26 的 Build/Budget.csv，核算首件使用 `python -m a350 fit-tap --q26 --design`。

[7 页配装与记录表](A350-Y11.pdf) · [Drive 整站](../../../assembly/Drive/) · [仅改第一轴](../../../assembly/Routing/) · [局部装配 STEP](Y11-Installed.step) · [增减料单](Extras.csv) · [Blender](../../../blender/A350-Y11.blend) · [15.8 秒装配动画](../../../simulation/A350-Y11.mp4) · [字幕](../../../simulation/A350-Y11.zh.srt)

Y11 位于穿台后、回转导槽前。H 和 L 各做独立三线分接。A 是 S2 的来线，B 沿主臂去 Y12，S1 接第一轴 M1。两个分接点固定在 K17Y 上，避免把压接件留在回转弯里。动力线由各自支路供电。当前为冷态首件图纸，未做实物验证。

| 对准定位柱 | 合上压盖 |
|---|---|
| ![H 靠定位柱](../../../docs/images/Y11Seat.png) | ![M3 带垫片分次紧固](../../../docs/images/Y11Lid.png) |

## 先按使用场景选文件

- 查整站可直接打开 [Routing](../../../assembly/Routing/A350-Routing.step.zip)。查配线时在模型树找 R-11-Y11、R-10-Trunk、R-09-P0。
- 只做夹具试配用 [Y11-Cradle.step](Y11-Cradle.step)，含 2 个自制件、6 个紧固件和 2 个封护外形。含线路的 [Y11-Installed.step](Y11-Installed.step) 已有这 10 个实体，还加入穿台来线和 10 个分线实体。两者使用 W01 坐标，无需位移，选其一即可。
- 在原 [Q1-C](../../../assembly/Q1C/) 中手工叠合 Installed 文件时，仅隐藏 01-Arm 内 K17-2_K17、02-Dress 内 M1、09-P0 内 C01。保留 01 的 M1_MP-XT22、K03、K18-2 和两颗 M4×80、09 的 AX-01 和 AX-02。若再补主线，另隐藏 02 中 P1 到 P5，再按原点放入 [22 根主线](../../Wrist/A350-Strands.step.zip)。原细分 C01-A 的柜侧走线保留。
- 加工用 [K17Y.step](K17Y.step) 和 [K17Z.step](K17Z.step)。[下座 STL](K17Y.stl) 和 [盖 STL](K17Z.stl) 均按 mm 读入，共用局部原点。切片时各自落台。下座 46 × 48 × 56，盖 8 × 42 × 4.4。按 [尺寸与体积](Printed.csv) 防止英寸导入。两件 PA12 SLS，含定位柱方向，装配前去粉、抛顺槽面、查合缝。原 K17-1 不动，主束上盖衬片保留。
- 装整站选 [Drive 工作簿](../../../procurement/Drive/)，不重复加料。仅改 Y11 的首件按[增减料单](Extras.csv)另外配作。K17 从两件减为一件，新增 K17Y 和 K17Z 各一，原 M3×16 采购量加二。两套锁紧螺母和平垫另计。SITE-WIRE 的压接、封护、衬片与试制报废量需单独询价。

## 从信号源到电机

| 支路 | H | L | 备料 |
|---|---|---|---|
| 来线 | S2.J14.1 经 CN-01 到 Y11H.1 | S2.J14.2 经 CN-06 到 Y11L.1 | C01-A 一对 1595 |
| 主干 | Y11H.2 经 CN-02 到 Y12H.1 | Y11L.2 经 CN-07 到 Y12L.1 | C01-B 一对 815 |
| 第一轴 | Y11H.3 经 CN-04 到 M1.H | Y11L.3 经 CN-09 到 M1.L | C01-S1 一对 170 |

按[逐芯连接表](../../../assembly/Drive/Lines.csv)复核。红色 AX-01 从 FM1.2 到 M1.VBAT+，黑色 AX-02 从 VM0.1 到 M1.GND，48-1 两根各 1645。S2.J14.3 经 CN-11 止于柜内 REF1，外侧封护，禁止接成电机回流。按实物插座视图逐针查线。[M1 所处总线、插座视图与接线说明](../../Cell/)列有主干两端，Y11 不加第三只终端。按本项目的 1 Mbit/s 设计，支线由压接中心一直算到收发器，包含插头和板内部分，目标小于 300 mm。实际反射与共模仍须测量。[TI SLLA486 第 13 节](https://www.ti.com/lit/an/slla486c/slla486c.pdf#page=9)

## 先做样件再决定封护尺寸

1. **核实来料。** 每极三根 24 AWG 裸铜绞线，以实配总铜截面和线厂组合表为准。候选 [TE 41975](https://www.te.com/en/product-41975.html) 镀锡黄铜开口分接件，产品页列 0.51–1.5 mm²。按较窄范围筛查。[产品目录第 28 页](https://www.te.com/content/dam/te-com/documents/appliances/global/machine-applied-terminations-open-barrel-terminals-catalog.pdf#page=28)给出长 3.81、压宽 2.79。最终包胶外形须量实物。
2. **先穿套再压接。** 在 A 侧先穿主封套和短增厚套，远离作业区。加工方按适配工装、供货图和线材截面设压接高度。按 114-2088 第 2.2、2.3 节，初样相对实际金属件长度多剥 1.14–2.16，名义 4.95–5.97。铜丝全穿、绝缘不入压区、多根不预绞。实物若另需剥线长度，由加工方核工艺。压接后查切片、喇叭口、拉脱和所有铜丝。损伤件报废。[TE 114-2088](https://www.te.com/commerce/DocumentDelivery/DDEController?Action=srchrtrv&DocFormat=pdf&DocLang=English&DocNm=114-2088&DocType=Specification+Or+Standard&PartCntxt=41975)
3. **试缩。** 单入端的绝缘芯按最大 1.20 排布。短增厚段候选 [TF21 309-10160](https://www.hellermanntyton.com/products/heat-shrink-tubing/tf21-1.60.8/309-10160)，适用底材外径 0.96–1.44。外层候选 [TA42 318-40400](https://www.hellermanntyton.com/products/heat-shrink-tubing/ta42-41/318-40400)，适用底材外径 1.60–3.40。单入端先增厚，再查金属区、增厚端、双出端和实际异形缝隙。试缩前确认胶料、护套及绝缘温度兼容。长度需用实际工艺试出。包胶后每处须纳入 D5.30 × 14 的包络，露铜、未封住的出口、褶皱和锐边均需返工。
4. **压点放在直段。** W01 机台坐标中 H 中心 (−51.40, −118.70, 40.25)，L 中心 (−46.60, −111.90, 40.25)，轴向错开 4.80。槽中心距 6.80。B 走 +Z 侧，S 走 −Z 侧。槽径 5.90，封护最大外径时名义径向余量 0.30，需分给衬片、偏心和误差。衬片按样件配作，真实封护可能变径。压接区不承拉。若无法同时止移和保护绝缘，需调整承托和封护后复测。
5. **落盖。** H 靠定位柱，M3 自锁螺母从底面入窝。压盖偏置孔正对定位柱，手放到位。两侧各用 [M3 平垫](https://www.accu.co.uk/metric-flat-washers/72482-HPW-M3-A2)、M3×16 和 [M3 自锁螺母](https://www.accu.co.uk/hexagon-nylon-locking-nuts/7944-HNN-M3-A2)。2.5 内六角交替紧固。核对实际自锁部位完全啮合、无挤伤，PA12 蠕变及止退需实测。夹紧量按实际材料与试片决定。动力线从上方经过，再经 K03 至 M1。铺好其余主线后合 K18-2。

![安放定位柱与双槽上盖](../../../docs/images/Y11Key.png)

## 弧长、曲率与余量

六轴新制以 [Drive/Cut.csv](../../../assembly/Drive/Cut.csv) 的 140 行领用一次。下述本段预算沿用 [Wrist/Cut.csv](../../Wrist/Cut.csv) 的原基准，整根毛坯须包含其他分接的消耗。固定段从 P0 的 s 350 放开 C01，动力线到 s 370 再分出。查 [Shape.csv](Shape.csv) 可按弧长每 5 mm 成形，[Knots.csv](Knots.csv) 为 Hermite 结点和对参数的导数，坐标均为 W01。十段长度和半径见 [Lengths.csv](Lengths.csv)。最紧处在拆开的单芯，曲率半径下界 8.65。B 线对的固定引出段约 16.29，动力线约 26.85。分别核对线材静态和运动半径、允许扭转及出口保护。

[逐芯预算](Budget.csv)只扣新局段相对原路径的正差。护套内每端暂计半长 7，加轴向中心到铜线头的试算上限 4.20。后者只用于长度估算。保留原预留和 10 mm 修形。最紧的 C01-A 的 L 芯多约 1.05。C01-B 约余 8.97，远端 Y12 也要从这份余额扣，避免重复用量。下料前先复测实际绞距、端部和成形损耗。短缺则加长整根毛坯，避免从活动段抽线。

## 首件量表与 CLI

在仓库根目录运行。命令离线，不访问串口、设备或网络。

```powershell
python -m a350 wire Y11H.1
python -m a350 fit-tap --design
python -m a350 fit-tap --blank build/y11.json
python -m a350 fit-tap --batch build/y11.json
```

第三行创建空量表，文件已存在时拒绝覆盖。复制一份，填入样件号和每项实测再执行末行。走线复核还要配合 [fit-loom --trunk](../../Wrist/#从穿台到夹口的整束样线)。表中的 drawing_id 对应当前零件、控制点和报告，跨版需重新导出。长度单位 mm，面积单位 mm²。读数取样件的极值。铜截面用供应商给出的极限值。

| 数据项 | 记录方法 |
|---|---|
| bounds | uncertainty_mm 填每个线性读数的绝对不确定度上界。另四项是线芯中心、刚件、压点轴向和槽轴相对封护的位置偏差上界，各自已含测量偏差，禁止用零占位 |
| carrier | 两合槽内径极值、实际节距最小值、定位柱及孔、偏心、柱高和盖厚。螺钉处记两侧最小装配间隙及螺尾露出量。柱径下限 2.5 和螺尾 1.0–2.5 为本样件筛查值，锁止必须另核 |
| routes | 单芯绝缘外径、绞对外径及动力线外径。sleeve_to_M1_max 从 S 侧封护出口量到 M1 交接面，取两芯较长者。inside_M1_max 从该面量到收发器，包括全部连接器和板内走线。缺少厂方数据时保留空白 |
| splices.H 和 splices.L | 分别记总铜截面、金属件全长、剥长、TA42 下全段底材尺寸、包胶后外径与长度、每侧衬片厚度和金属中心到铜线头最长值。数值保留小数，避免按名义取整 |
| extra_take_up_max_mm | 各组毛坯除 Budget.csv 已计项目外的净新增消耗，取两芯中较差者。C01-B 需含 Y12 端新增量，未知则留空。没有新增也需按测量不确定度复核 |

只查看模型得到 nominal_only。实测表通过尺寸筛查返回 within_dimensional_screen。尺寸超出得到 hold，缺项、错误字段和旧图号也返回退出码 2。CLI 不替代压接认证、拉脱报告、端面与软衬检查、绝缘和极性检查、设备总线验证、动力及往复磨损试验。[软件回归](Regression.json)使用虚构尺寸，和首件实测分开。

## 复算边界

| 项目 | 记录 | 结果和限制 |
|---|---|---|
| 支座和压盖 | [Cradle](Cradle.json) · [近邻](ClearRigid.csv) · [零件回读](CradleStep.csv) | 两槽和封护各有 0.30 径向空间。反转上盖 180°，柱提前 3.60 止挡，至封护名义间隙至少 0.95。含装配上方 D6 × 85 工具通路。螺纹及尼龙圈省略 |
| 三维轨迹 | [Installed](Installed.json) · [曲面](Poles.csv) · [分叉面](Joins.csv) · [端部](SolidFaces.csv) | 21 实体。读回 25,232 个分线曲面控制点。把绞对视为圆形外廓，开口处以端面衔接，未建实际绞距、铜丝或压接内部 |
| 固定段 | [逐对](Pairs.csv) · [对刚件](Shell.csv) | 265 对检查。单芯最近处约 0.090。动力与总线最近约 0.128。对刚件及工具 5,494 对，AX-01 到压盖约 0.824。数值均是标称形状的下界，表格的远距列截断 |
| P1 入口 | [Entry](Entry.json) · [200 对](Entry.csv) | J1 在 ±121° 内，分析入口第一个 30° 圆弧等区段。最近 C01-B 对 SL7 约 0.369。共端面忽略细小螺旋倾斜 |
| 运动抽样 | [Motion](Motion.json) · [六组动作](PoseScreen.csv) | 每 10 ms 取样，共 78,702 帧。新增固定体积对 305 个运动刚体和另 27 条折线路径，保守下界分别为 25.19 和 58.07。P0、P1、M1 单独处理，未验证帧间与实物摆动 |

已有 STEP 时用 `python -m engineering.tap_y11` 复查。重建顺序为同名模块 tap_base、tap_y11 write、tap_roll、tap_motion initial、tap_motion 0 1 2 3 4 5、tap_motion join、tap_stock、tap_batch、tap_stage。随后以 Blender 后台依次执行 [tap_scene.py](../../../blender/tap_scene.py) 并在参数分隔符后附 write、[tap_check.py](../../../blender/tap_check.py)、[tap_frames.py](../../../blender/tap_frames.py)。最后运行 engineering.tap_movie、engineering.tap_book 和 engineering.tap_integrated。重建会刷新对应导出件，请另存原始样件记录。

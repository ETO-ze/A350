> [Q26.1 首件](../../mechanical/Interface/Q26/)　沿用基础结构。快换、停靠、低位走线、端接及相关零件以新图为准。请勿按原版整包下单。

# A350 P1 · 柜装版

**新制请打开 [Drive 柜装册](../../assembly/Drive/Panel/A350-Drive-Panel.pdf) 和 [随册线表](../../assembly/Drive/Panel/)。** 本目录初代 CP 方案有 22 个下料号的长度与 Drive 不同，保留给旧机查阅。两版共用端子号、双端线标及安装板。

新制工位用 [Drive 下料](../../assembly/Drive/Cut.csv)及 [34 条电机接线](../../assembly/Drive/A350-Drive.pdf#page=3)。仅复现原 **Q1-C 双尾线腕部** 时，改用 [全站 140 行裁线](../Wrist/Cut.csv)、[散料](../Wrist/Stock.csv)和 [14 芯末端定义](../Wrist/Termination.csv)。本目录保留系统电路、柜端位号和接线号。下文表长及 PDF 中的裁切数值仅供旧 P1 复算。

[按端标找图页](../../assembly/Drive/Pins/) · [柜端 I 与 F 两侧](../../assembly/Drive/Pins/A350-Drive-Pins.pdf#page=18) · [盒内线记录](../../assembly/Drive/Pins/Bench.csv)。第 19 至 33 页逐行标出本柜版线标的页、行、列，新的长度取第 34 至 40 页。

[H 穿台接线册](../Transfer/A350-Transfer.pdf)给出从台面下方到 C81 和 C88 的路径、吊夹、逐芯复算与装入次序。先装 24 颗理线件螺钉再挂柜板。[出口核长](../Transfer/Reserve.csv)与这里的下料长度属于同一批线。

![两块安装板的位置和柜间管线](../../docs/images/CabinetPair.png)

面向操作者的一面放直流分配和双控制盒，左侧放阀组、压力开关和两条独立真空支路。两板安装在工作台下面。柜装版增加 16 位 X51 交接排，拆气动侧线束时保留控制盒内的压接端。

**仅在完整复现早期 P1 时使用本目录下料数值。** 它沿用 P1 的电路和接线板内部连接，替代原版按机柜预留 650 或 700 mm 的线长。这里的材料表补充柜内设备和管线。承重框架及外壳、保护接口、上游供电和气源必须由整机集成方落实。所有验证均为数字模型结果，尚未做实物装配、通电、通气或安全验收。

采用[落地式 F 台架](../../support/)时，按 [F 10 与 F 13–14](../../support/A350-Support.pdf) 装挂背板。CP01-7 避让 C88，配小外径垫圈 FW6N。CP02-5 的面板螺钉先于 TE 三通装入，背面的 CA7 仍先安装。W21 底钉先于两块背板装入。

## 复现初代柜装时拿这五份

| 用途 | 文件 | 看哪里 |
|---|---|---|
| 下料和装配 | [35 页 A3 手册](A350-Cabinet.pdf) · [页码表](CabinetPages.csv) | 03–08 查孔位、螺钉、垫块和开料，09–11 查安装次序，12–15 查气路和护套，16–25 查接线，26–31 勾选下料，32 签收，33–35 查 CR4 负载及进线 |
| 领料 | [采购件](Purchase.csv) · [线材与软管](Stock.csv) · [机加工件](Fabricate.csv) | 每根型材已分组。导轨 2 m 一根，25 宽线槽一根，40 宽两根。定尺件只采购一次。线材已另加 10% 损耗并向上取半米 |
| 开线 | [Cut.csv](Cut.csv) · [管路](TubeList.csv) | 按 140 个下料号备料，成品线不剪断。EX1–8 是排气要求。AA01–04 现场量长 |
| 接线 | [177 条接线](WireList.csv) · [X51 对照](X51.csv) · [端位](Terminals.csv) · [未用端](Unused.csv) | 先查线号，再按下料号找整束线长。所有主电气设备断开后，按端点逐一复核 |
| 贴签和验收 | [4 页 A4 线标](A350-Cabinet-Tags.pdf) · [打印数据](TagData.csv) · [逐芯记录](Continuity.csv) · [保护联结](Bonding.csv) | 100% 原寸，先量 50 mm 标尺。265 对、530 张。小管、极短跳线和密封尾套使用对应的旗签或托盘位标，不能遮住端口和插深标记 |

[控制盒内接线](../Conductors.csv)中 59 条机内接线不变，6 条 CAN 引出线在柜装表使用 CN 正式编号。旧 [Station 回路图](../Station/A350-Wiring.pdf)适合查功能，涉及 X51、熔断座端接、真空过滤器和线长时，以柜装表为准。两种版本的线标不能混用。

## 装配文件如何对齐

世界原点、单位和方向与 [机械总装](../../mechanical/A350-Station.step)一致。逐件导入，保留原坐标。局部装配板另件和下料 DXF 仍用各自加工基准。

| 放入工作台坐标系的文件 | 实体数 | 内容 |
|---|---:|---|
| [A350-DC.step](A350-DC.step) | 960 | CP01、导轨、端子、标称安装外廓、双控制盒与接线底板，已含 R01-V。不要再叠加 A350-Patch |
| [A350-Air.step](A350-Air.step) | 126 | CP02、歧管、阀、开关、真空发生器、滤芯、支架、接头和螺钉 |
| [A350-Tubing.step](A350-Tubing.step) | 22 | 17 条柜侧连接管和 5 条穿台接续管，止于快插口面及 P0 束的穿台出口 |
| [A350-Field.step](A350-Field.step) | 8 | 三阀和五开关，从线封面到 C81 上侧槽口，槽内分芯另查表 |
| [穿台段](../Cell/Bench/A350-Bench.step) · [随臂线束](../Cell/A350-Dress.step) | 分文件 | 五根长管在 P0 束内连续通过，模型分段处没有接头 |

[可编辑 Blender](../../blender/A350-Cabinet.blend)保留 6 个机位和控制盒开盖时间轴，CabinetRelay 看 CR4。设备正面、端子上方短线和颜色用于说明安装关系。单芯线进槽与钳口位置按到货件核实。不得用外购包络加工阀、电源或插座。灰色 SITE 块表示给外部低压许可端预留的空间，不能当成已完成的保护设备。

| 板 | 板宽 × 高 × 厚 | 面向板的左上前角 XYZ | U 向右 | V 向下 | N 朝操作者 |
|---|---|---|---|---|---|
| CP01 | 1080 × 600 × 6 | −540，25，−150 | +X | −Z | −Y |
| CP02 | 480 × 600 × 6 | −310，580，−150 | −Y | −Z | −X |

1. 对照 [加工 STEP](STEP/) 与 [9 份 DXF](DXF/)。两块大板以理论尖角为基准，DXF 中 Y = −V。小垫块和 R01-V 以自身中心为基准。螺纹在 STEP 只画底孔，按图层和螺纹栏攻牙。CA7 两端同一对投影位置各做 M3 盲孔，底孔各深 12。
2. 核查 [123 个孔](Panel-Holes.csv)、[109 颗新增螺钉](Panel-Screws.csv)和[工具空间](Access.csv)。卡装器件与槽盖会挡住 44 个位置。先锁轨和槽底，过滤器支架先于滤芯。翻面时支承工件，压力开关与 CA7 的 12 颗后钉先完成，背后留出拆板和进工具的空间。
3. [原控制盒装配](../../assembly/)用 R01-V 替换 R01。板上新增四个 Ø4.5 孔，X ±136 和 Y ±94。隔套 CR7 长 11，M4×20 旋入 CP01 标称 5。安装后两个上盖各向外直取 85。先把内侧线夹和扎带穿好。
4. 按 [导轨位置](DIN.csv)、[开料表](Linear.csv)和[安装外廓](Panel-Items.csv)由左向右装入。确认电源端子方向、底座卡扣、端盖、预冲孔、散热和线槽盖开合。前面板正式钻孔前必须核 DSR 槽深和螺钉头压边、RD 孔距、实际导轨与扎带座底厚。螺钉长度按夹持、垫片、加工倒角及有效牙实配。

![正面配电与控制盒](../../docs/images/CabinetDC.png)

## 电线按什么顺序接

先移除能源、锁定、确认无压无电并使重力负载有独立机械承托。设备与电子板分开，逐芯查号、端接、轻拉、导通及相邻隔离，最后由集成方按厂家要求恢复连接。不可对仍接有控制板或传感器的回路施加绝缘测试高压。

- **端子规则**　X11 到 X41 共 44 位，外侧 36 位接 TX，另 8 位处理见未用端。I 表示 X51 下侧柜内，F 表示上侧现场。X51.01I 与 .01F 是同一端子的两个夹位。举例，V1.1 经 SA01 到 X51.01F，经 .01I 和 VL-06 接 BU+.2。V1.2 经 SA02 回 .02F。保护芯 EQ-08 直接交到保护系统，不占 X51。
- **保护与参考**　PE 单独交接。VM0.8 与 B0.10 只在 DC-07 有一处工作参考连接。REF1、REF2 的空侧分别封护。外设、主机和仪器接入可能引入新的地通路，实机核查。B0、BD、BP、VM 等同块孔位内部相通。PTFIX 的 IN 是大线口，普通孔的编号是装配索引。空孔也可能有电。
- **直流支路**　48 V 由 FM0 到 PROT，独立预充和受监控切断放在分配之前。DSR、RD 在驱动端。各电机成对独立往返，不串接回线。24 V 的 FU1–5 依次供 S2 逻辑、先导、FIO1、传感和 DDR-15G-12。12 V 供 K4 触发 PD4，灯具另有控制器。候选熔芯尚未做故障电流、直流开断、选择性、导体热耐受和负载浪涌验算。电源限流时熔丝可能不动作。未核前不能装上当作已实现的保护。
- **接续和检修**　[走线长度](Runs.csv)按端口区到槽中心折算，包含外部交接余量。KQ/KOK 每端暂计 250，PROT 650，PD4 触发 760。成品相机线按机侧入口 (390,450,−280)，灯源线按 (250,410,−280) 估算。机柜变化后先量后剪。LACE 是 CR1 下方三个扎带座，BOND 为跨区单点工作参考。端位坐标是布线路径估算点，实际钳口和线槽开槽位置由实物决定。
- **动力与总线**　双绞对整根领用，C01-A、C02-A 已含盒内段。保留 [CAN 三通和活动线规则](../Cell/)。[线槽占用](Duct-Fill.csv)按每槽全部线号和假定外径估算，上界最忙的 C81 约 27.4%。换成 [Q1-C 护套](../Wrist/Duct-Fill.csv)后为 28.5%。槽内预留截面未包含额外保护设施。插头、分岔和转角单独核实。[动力压降](BranchPower.csv)按 65 °C、24 mΩ/m 在 20 °C 的单芯电阻、18 AWG 保守计算。最大约 0.391 V，未计端子、熔断座、保护元件和接触器。本值不证明温升、再生或峰值电流合格。

### CR4 五只继电器的分料

**本版统一使用五只 [PLC-RSC-24DC/21，2966171](https://www.phoenixcontact.com/en-us/products/relay-module-plc-rsc-24dc21-2966171)。** 在 K8、KX 的下游并接 RW8，在 K4 下游并接 RW4。两处电阻给闭合触点提供最小负载。它们不具备限流、短路保护或隔离功能。柜内备料以 [DIN 位号](DIN.csv)、[领料表](Purchase.csv)及 [CP 33–35](A350-Cabinet.pdf#page=33) 为准。

| 功能 | 工作时的路径 | 新增或改线 |
|---|---|---|
| KY1、KY2 解锁许可 | KQ 常开 → KY1 常开 → KY2 常开 → BU+ | 原线号保留。须实测 V1 和 KX 的直流感性开断、抑制与释放延迟 |
| K8、KX 工具供电 | FIO.J3.1 → X41.07 → K8 的 11–14 → KX 的 11–12 → BT.1，BT 分给 MT.1、3、5 | VL-19 从 BT.5 到 RW8.P1，VL-20 从 RW8.M1 回 B0.11。RW8.P2、M2 留空防护 |
| K4 灯光触发 | LT-01 从 DC12.OUT+ 到 K4.11，闭合后从 K4.14 到 RW4.P1，从 RW4.P2 到 PD4.T1+ | LT-02、LT-06 走正侧。LT-03 从 DC12.OUT− 到 RW4.M1，LT-07 从 RW4.M2 到 PD4.T1−。独立回线严禁接 B0 |

正视 CP01，CR4 中心 V 为 127 mm。RW8 和 RW4 中心 U 分别为 917.4 和 941.4 mm。每组独立安装 [3210208 四位端子](https://www.phoenixcontact.com/en-us/products/disconnect-terminal-block-pt-25-quattro-tg-3210208) 和 [3038590 端盖](https://www.phoenixcontact.com/en-us/products/end-cover-d-st-25-quattro-mt-3038590)，按[原厂配套表](https://assets.phoenixcontact.com/file/84cd399d-8abb-4d45-bf2e-bb330ac3dc65/media/original?1505431_Tanshidai.pdf#page=27)核 84 mm 规格。两组分别用 CS10、CS11 的左右止挡夹持。连同邻排，三个名义空隙依次为 5.2、6.2、4.9 mm。

P1、P2 是上侧同电位双孔，M1、M2 是下侧同电位双孔。各侧均从靠线槽的外孔 1 数向内孔 2。中槽仅插带对应电阻的 [P-CO 3036796](https://www.phoenixcontact.com/en-us/products/component-plug-terminal-block-p-co-3036796)。**严禁插入短接片。拔出电阻后，工具和触发支路仍可带电。** 来料先核内连方向、开口侧和插头卡持。插头适配 Ø0.5–0.8 mm 引脚和最大 Ø4.5 mm 本体，按[单只安装额定值](https://assets.phoenixcontact.com/file/efca5f44-62b1-40f4-8837-0e20e29395e9/media/original#page=25)与柜内实测温度降额。[Vishay PR01](https://www.vishay.com/docs/28729/pr010203.pdf#page=16) 为 1 W 轴向件，铜引脚 Ø0.58 ±0.05 mm，本体最大 Ø2.5 × 6.5 mm，两端包封长按 8 mm 核对。常温来料区间含表计不确定度。

| 位置 | 元件与常温来料 | 带载端电压 | 电阻支路估算电流 | 估算最大功耗 |
|---|---|---|---|---|
| RW8 → RP8 → RR8 | PR01000101501FA100，1485–1515 Ω | 20.4–25.2 V | 12.364–18.667 mA | 0.4704 W |
| RW4 → RP4 → RR4 | PR01000101001FA100，990–1010 Ω | 12.0–13.0 V | 10.909–14.444 mA | 0.1878 W |

[计算](CR4.json)给工作电阻留 ±10% 的假设变化范围。原厂列出最小切换电流 10 mA（12 V），须验证实际工作点。继电器 6 A 持续额定值不能用作板卡、导线或支路额定值。FIO1 输入仍须满足 24 V ±5%，20.4 V 仅为 RW8 带载端的设计下界。[DDR-15G-12](https://www.meanwell.com/Upload/PDF/DDR-15/DDR-15-spec.pdf#page=2) 可调 9–13.2 V，设计目标为 K4 接通时 RW4 两端 12.5 V。[PD4](https://www.ccs-grp.com/products/model/4728) 触发电压范围为 5–24 V，实际输入电流另加，须按实物确认公共端、极性、脉宽与抖动。

[静态负载表](Signal.csv)按 FIO 每路两只 1.5 kΩ、1% 串联、25.2 V 且忽略 LED 压降计算，单路最多 8.485 mA。两只 [D-M9P](https://www.smcworld.com/assets/manual/en-jp/files/MHx-OMY0015.pdf#page=16) 各留 10 mA。原双编码与开闭双反馈异常组合已达 53.939 mA，超出[原 2966265 镀金层](https://www.phoenixcontact.com/en-us/products/relay-module-plc-rsc-24dc21au-2966265)的 50 mA 条件。改版计入 RR8 后，T1 编码加单端反馈上界约 55.636 mA，异常组合约 72.606 mA。即使空锁无工具，RR8 也可能有电流，不可据此判断有工具。

传感器支路按八路输入 67.879 mA、两只 D-M9P 合计 20 mA、RR8 最多 18.667 mA、K8 线圈暂留 15 mA、LS7 和 LS8 各暂留 20 mA，合计约 161.545 mA。对照 240 mA 设计分配还剩约 78.455 mA。LS8 输出还须能承担线圈与输入合计约 23.485 mA。按到货版本另核启动峰值、开断、保护配合和温升。稳态估算不覆盖浪涌、粘连或短路。

[进槽样线 STEP](A350-CR4-Leads.step) 保留 [23 根线的 26 个端段](CR4-Entry.csv)，与 [CR4 近景](../../docs/images/CabinetRelay.png) 对照。端段按 Ø2.1 mm、最小中线半径 9.6 mm 布置。[325 对](CR4-Gaps.csv)最小名义表面距 3.3 mm，52 个端点匹配指定面，按新增绕行长度扣除后[剩余备长](CR4-Entry.json)最少 61.32 mm。上下槽分别有 13 处入口。[三维弧段](CR4-Arc.csv)供试弯，端子和槽口按来料复核。线长已计入整根毛坯，不再领料。

复制 [24 项试验记录](CR4-Witness.csv)到本机工单，填写机号、仪表、波形或照片编号。离机先查压接、绝缘和两路插头。触点、断能、气压和工具释放由专业人员按独立保护及试验方案验证。[8 组触点组合](CR4-States.csv)和 39 项拒绝试验只验证模型，不能作为上电许可。

## 气路装配

![气路和阀组](../../docs/images/CabinetAir.png)

1. MAN 由左侧 G3/8 进气，另一端保留随件堵头。四个朝前的出口从右往左按 MAN.1–4 标识，.1 给 PS0，.2–4 去 V1–3。下排四个空口封堵。外部 FR 是调压过滤设备。排气口与未用出气口必须分清，严禁堵排气。
2. V1 按本体编号，1 为供气，2 向 TL 锁紧，4 向 TU 解锁。3 与 5 排气。V2 得电张爪，V3 供两只喷射器。不得仅凭图上左右位置判断口号，先对实物铸字、断电阀位和单体通路。
3. EJ3 和 EJ4 供气共用 TE，吸气侧互相独立。气流由吸盘到 TV，再到 FL 的 IN，经过滤芯 OUT 到 EJ.2，喷射器 3 口消声排气。AV3F 和 AV4F 是新增滤前管。短直段外露 15.9，先将喷射器、两段短管、滤芯、三通比装，再整组装到支座。维护时释放整组固定，勿拉扯短管。
4. 正压开关和负压开关使用随件 A 型插座，1 公共，3 常开，2 留空，保护端依标识。先量插座台阶与 CA4 上边。CA4 的孔线距上缘 2.75，不能倒装挤住插头。气孔转接件、密封和备用气口以实物为准。两组吸附检测触点串联，只表示两侧均达到条件，不能诊断是哪侧失压。
5. HA-V1–3 按 3G0.5，名义 Ø5.1，弯曲半径 25。五个压力开关按 3G0.75，名义 Ø7，弯曲半径 33。各有一根黄绿芯，仅保护用途。线封范围、压线截面、静态弯曲和保护芯截面必须同时满足。不能只按铜截面积换线。按实配插头方向检查可拔性，扎带只压外护套。
6. AH 五根长管从快插到腕部连续走。P0 将五根 Ø4 管并排布置，名义中心距 4.5，管间仅 0.5。管与电线在实际护套中试摆，保留弯曲余量。只能按实测插深加长，垂直方切，插到底后做标记和拉检。不得用力将短管拉到孔位。颜色为识别方案，可用色环实现。[中心线](TubePath.csv)记录圆弧的起、中、终三点以及直线端点，[几何表](TubeGeometry.csv)含离接头第一段直长，[体积](Volumes.csv)不包括阀腔和工具盘内部容积。

## 可重复检查

从仓库根目录依次运行，依赖同 [机构图册](../../mechanical/Drawings/) 与 [Blender 工程](../../blender/)。

```powershell
python -B -m engineering.cabinet
python -B -m engineering.cabinet_air
python -B -m engineering.cabinet_bom
python -B -m engineering.signal_check
python -B -m engineering.relay_leads
python -B -m engineering.cabinet_mesh
# 按 blender 目录说明运行 cabinet_scene.py 和 cabinet_check.py，生成 CabinetRelay.png
python -B -m engineering.cabinet_book
```

以下均为模型验算。实测栏保留空白。

| 记录 | 结果与边界 |
|---|---|
| [安装板](Geometry.json) · [STEP 回读](StepReadback.csv) · [DXF 回读](Profiles.csv) | 对新增件和原接线板做 270 次候选实体求交，未见相交体积。校核 109 处螺钉拔出和扳手通道。原接线板内部沿用 AS 册验证 |
| [管线检查](TubeCheck.json) · [管线 STEP 回读](TubeReadback.csv) | 22 段气管与 8 根护套线对 1108 个固定实体及彼此做包围盒筛选，764 次实体求交未见相交。包含管线间 144 次。未模拟自重、压力、插入深度与长期疲劳 |
| [网络检查](NetTest.json) · [内部连接](Links.csv) · [触点状态](ContactTest.csv) | 比对原 314 个端点的 49,141 对电气关系，插入 X51 前后无差异。34 种状态逻辑相符。CR4 单独核对 8 种状态，拒绝 39 组模拟异常。不能代替真机触点、故障响应或安全功能试验 |
| [Blender 回读](../../blender/A350-Cabinet-Checks.json) | 287 个柜装对象、510 个板上位号、30 条路径 10841 个采样点及 26 处进槽 2334 个采样点与源数据对照。端子面和单芯进槽短线仅示意 |

## 选型资料

- [Phoenix 0801681 导轨](https://www.phoenixcontact.com/us/products/0801681)、[25 宽线槽](https://www.phoenixcontact.com/us/products/3240303)、[40 宽线槽](https://www.phoenixcontact.com/us/products/3240310)。[PT 1.5/S](https://www.phoenixcontact.com/us/products/3208100)、[PTFIX 六口](https://www.phoenixcontact.com/us/products/3273014)、[红色 6/12](https://www.phoenixcontact.com/us/products/3273092)、[黑色 6/12](https://www.phoenixcontact.com/us/products/3273102)、[中间继电器](https://www.phoenixcontact.com/us/products/2966171)。
- [CP20.481](https://products.pulspower.com/chf/mwdownloads/download/link/id/101/) 与 [CP5.241](https://products.pulspower.com/uk/mwdownloads/download/link/id/110/) 以安装说明和散热间距为准。预留上下 40、20，靠热源侧取 15 并复核降额。[DDR-15G-12](https://www.meanwell.com/Upload/PDF/DDR-15/DDR-15-spec.pdf)、[DSR 70/30](https://www.maxongroup.com/medias/sys_master/root/8834319024158/235811-DSR-70-30-Operating-Instructions-En.pdf)、[RH005](https://www.vishay.com/docs/30201/rhnh.pdf)。
- [Eaton CHM1DCU 座第 3 页](https://www.eaton.com/content/dam/eaton/products/electrical-circuit-protection/fuses/data-sheets/bus-ele-ds-10430-chcc-chm-chpv.pdf)和 [KLM 候选](https://www.eaton.com/content/dam/eaton/products/electrical-circuit-protection/fuses/data-sheets/bus-ele-ds-2020-klm.pdf)。接熔断座的细支路采用 18 AWG 方案，按线类和端头查相应力矩。
- Festo [歧管 FR-8 第 4 页](https://ftp.festo.com/Public/PNEUMATIC/SOFTWARE_SERVICE/Documentation/2015/EN/DISTRIBUTOR-FR_EN.PDF)、[VUVS 阀第 135、136 页](https://ftp.festo.com/Public/PNEUMATIC/SOFTWARE_SERVICE/Documentation/2025/EN/VTUS_G_EN.PDF)、[压力开关第 10、14 页](https://ftp.festo.com/Public/PNEUMATIC/SOFTWARE_SERVICE/Documentation/2025/EN/PEV_VPEV_EN.PDF)、[开关接线第 5 页](https://ftp.festo.com/Public/PNEUMATIC/SOFTWARE_SERVICE/Documentation/2023/US/PEV-VPEV_ENUS.PDF)、[真空发生器第 23 页](https://ftp.festo.com/Public/PNEUMATIC/SOFTWARE_SERVICE/Documentation/2026/SK/VN_PNEUMATISCH_EN.PDF)、[SMC ZFC53 第 7 页](https://www.smcworld.com/catalog/BEST-5-4-en/pdf/4-p1107-1117-zfc_en.pdf)。
- [QS 和 QST，页 7、15、39](https://ftp.festo.com/Public/PNEUMATIC/SOFTWARE_SERVICE/Documentation/2023/EN/QS_EN.PDF)给出插深参考和三通安装孔。流量相关半径见 [PUN-H Ø4](https://ftp.festo.com/Public/PNEUMATIC/SOFTWARE_SERVICE/Datasheet/EN_US/197383.pdf) 与 [PUN-H Ø6](https://ftp.festo.com/Public/PNEUMATIC/SOFTWARE_SERVICE/Datasheet/EN_US/197384.pdf)。[C 型阀插座](https://ftp.festo.com/Public/PNEUMATIC/SOFTWARE_SERVICE/Datasheet/EN_US/539712.pdf)配 [LAPP 1119003](https://www.lapp.com/en_US/us/oelflex-classic-110/p/1119003) 候选。压力开关配 [0027591](https://sa.lapp.com/products/olflex-sf-3g0-75) 候选，必须和实际随件线封核对。
- 独立防护、保护联结和危险能量控制的参考入口为 [ISO 10218-2](https://www.iso.org/standard/73934.html)、[IEC 60204-1](https://webstore.iec.ch/en/publication/71256) 与 [能源隔离](https://www.osha.gov/laws-regs/regulations/standardnumber/1910/1910.147)。实际采用的法规和检验方式由使用地的合格责任方确定。本项目没有安全认证。

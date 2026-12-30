> [Q26.1 首件](../../mechanical/Interface/Q26/)　沿用基础结构。快换、停靠、低位走线、端接及相关零件以新图为准。请勿按原版整包下单。

# Q1-C　从台下端子到快换盘

**装六轴分接时** 使用 [Drive 接线册](../../assembly/Drive/A350-Drive.pdf)和 [Drive 新下料表](../../assembly/Drive/Cut.csv)。本页保留九组 Q1-C 的原始长度与截面数据。台下 H-D1-1 和 H-D1-2 均需避让 AHLOCK，见[穿台工具表](Tools.csv)和[独立几何复核](../../assembly/Drive/Screws/Witness.csv)。

[末段八件试配托架](Gauges/) 配有独立 STEP、STL、3MF 排版和 [8 张 A4 原寸图](Gauges/A350-Wrist-Scale.pdf)。建议先核 WG03 开爪管，分别试过单根，再在 K26 合束样件上查夹口和线间距。[28 秒动画](../../simulation/A350-Wrist-Guides.mp4) 演示放入和取出。

[腕部工位册](../../assembly/Q1C/A350-Q1C.pdf) · [逐点查线](../../assembly/Q1C/#离线查线) · [Q1-C 整机 STEP 与装配次序](../../assembly/Q1C/) · [相机与灯 E 版](../Light/) · [逐针与线端](Termination.csv)

**现行 Q26.1**　[低位线托和打点图](../../mechanical/Interface/Q26/Low/Layout/)替换本目录 P0 平段。测量用 `python -m a350 fit-loom --q26 --design` 与 `python -m a350 fit-tap --q26 --design`。原 `--trunk` 保留给旧版。

**第一轴实配**　[独立主线与 Y11 整站](../../assembly/Routing/)已将 M1 的原束径包络换成单独引出路径。见 [Y11 压盖、封护与接线](../Taps/Y11/)、[首件图册](../Taps/Y11/A350-Y11.pdf)、[逐芯余量](../Taps/Y11/Budget.csv)。原 C01 在 s 350 拆对，动力线仍从 s 370 分出。另用 `python -m a350 fit-tap --design` 查看该处间距和毛坯余额。

**仅复现原 Q1-C 时用下列长度。** [140 行整站裁线](Cut.csv)覆盖 H、CP 和机上三段，逐行取「Q1C每根备料」。[25 项变化](Compare.csv)中 22 项改长，三根 5 m 成品保留整长。另将两根固定视觉线改按 V02E 的路径检查，保持整根成品。不要叠加 Cell、Transfer、Cabinet 或 Q1-B 的旧长度。线号、端子和控制逻辑沿用 CP 柜装版。

适用 [Q1 腕部](../../mechanical/Interface/)。继承 [柜侧接线](../Cabinet/) 的端子、联锁和线号。这里的绝对机台坐标与 W01 一致。所有长度单位 mm。冷态布置是假设的可实现形状，使用前必须据实测外径、可用空间、滑移、弯曲要求和拉力调整。

## 配线

- [A350-Q1-Transfer.step](A350-Q1-Transfer.step) 对应台下 74 个导向件和 21 条接续线，[A350-Q1C-Dress.step](A350-Q1C-Dress.step) 对应保留原光轴的机上 30 条路线。新制整站将 V1、V2 换成 [E 的两条路径](../Light/Route.csv)，将原 P0 一段展开为 22 条。现版总装第 02 组有 29 条，第 09 组有 22 条。[末段局部](A350-P6.step) 与机上线束的十条末段相同，只用于单独查看。替换旧 Transfer 和 Dress，严禁重复叠加。电气模型按护套或等效包络，气管按外形。
- [Termination.csv](Termination.csv) 是 EM 与两条 SQ 延长线的 14 芯逐针表。芯色为延长段约定，原端标另列。断电验针，先查针号与端子，再填实际芯色、通断和相邻绝缘。SL7 是解锁确认，SL8 是锁合确认。LS7、LS8 的 PNP 线分别用 1、3、4 针。主盘端和工具端的插头性别相反。
- 两只对接包络为 Ø12 × 48。原线从出线根至近端的自由长各约 78.10，转弯 R17，入插头直段 6。延长线自远端起量，插头本体 48 不算线长。先预成形核对实际直段能否贴合。禁止现场截短原装开关线或把未认可的接头夹成过盈。
- [P0 截面](P0.csv) 台下保留 2.65 和 3.20 的通道。活动段按动力单芯外径不超过 2.30、CAN 对不超过 2.60，M2D 对不超过 2.10。按全长最严约束选线。[分段排布](Sections.csv) 和 [截面余量](Envelope.csv) 采用同一横截面坐标。P0–P6 是位置分段，段界不剪线。
- [柜侧路径](Paths.csv) · [线槽估算](Duct-Fill.csv) · [端子侧长度](Cores.csv)。[早期 29 路](Route.csv)仅沿用 P0–P5、支路 M1–M6、D1/D2 和工具端三路。V1/V2 为旧光轴。Centreline、Breakouts、Plugs、Reserve、Delta、A350-Q1-Dress 供 Q1-B 复算，P6 和各尾线按本版分线。修配余量不得塞回随动段。

## 从台面排到腕部

[7 页 A3 试配册](A350-Strands.pdf) · [22 条主线 STEP](A350-Strands.step.zip) · [独立 Blender](../../blender/A350-Strands.blend) · [手填表](TrunkRecord.csv)

![主线在夹口与肘部之间的走向](../../docs/images/StrandUpper.png)

**装配定位。** T1 携 C6 托盒离开料座 32 mm。站在腕侧朝来线看，截面的 +u 向右、+v 向上。沿线先找 A 至 F 六个截面。B、C、D、E 各有进出两个里程，位置和方向相同。用 [21 个标记](StrandMarks.csv)找到分支、换位区和腕端 205 mm 的起点。表中中心坐标相对 W01，u、v 和 t 是单位方向。第 3 页画五个放大剖面，按 [Sections.csv](Sections.csv) 核对每个线位。

**叠加方法。** 在 [Q1-C 总装](../../assembly/Q1C/)中隐藏第 02 组的 P1 到 P5 五个包络。保留第 09 组穿台线与第 02 组腕部末段。按原点插入解压的 STEP，保持比例、方向和位置。五段内每根气管、动力单芯和每组带外皮信号线或 CAN 绞对各一条路径。动力线中，AX-01 和 AX-02 只到 P0 里程 370，AX-03 和 AX-04 在 P2 分出。P1 入口共 20 路。把 Y12 和 Y21 两处前后两个料号分开，合计 22 个实体。每个实体只到分支投影处，实际压接、保护件和电机引线另行试配。

**整站备料只查 [Cut.csv](Cut.csv)。** [22 条轨迹](StrandList.csv)按 [76 个分段](StrandStations.csv)展开，中轴起止里程沿该段中心轴，线段里程沿当前线号的模型从零起算。弯道内外圈长度不同。这些数字不含全长，切勿另加到柜内、穿台与支线用量。装夹后逐根核对 [82 处交接](StrandSeams.csv)，保留活动段的滑移量。

| 核对项目 | 结果及使用范围 |
|---|---|
| [曲线与截面](Strands.json) · [轴线](StrandAxes.csv) · [节点](StrandNodes.csv) | 采用装配姿态 n=10 的形状设定。两条回弯取圆柱面解析中线。三次 Hermite 曲线在换向处匀顺，曲率半径下界 20.09 mm。与原中线的 0.000333 mm 最大偏差来自采样。 |
| [扫掠积分](StrandSolids.csv) · [STEP 回读](StrandStep.csv) · [曲面核对](StrandFaces.csv) | 22 个有效实体，截面按有理圆的仿射变换生成，逐一回读 182,432 个曲面控制点。 |
| [线间核算](StrandCheck.json) · [231 对](StrandGaps.csv) · [同路交接](StrandInterfaces.csv) | 将每段曲线细分，按控制点凸包投影相减并扣除外径、截面误差和数值余量。最高报 0.60 mm。AH3 与 SL7 计算下界 0.135926 mm。Y12、Y21 在同一路径上端面相接，前后各 12 mm 以共同端面分隔，外段再查净距。 |
| [刚件检查](StrandShell.json) · [靠近列表](StrandShell.csv) · [现场定位坐标](StrandTight.csv) | 11,264 对中有 275 对进入精算。13 对下界不足 1.80 mm。第一处为 AX-06 和 J3S，外皮点相对台面约 (−4.66, 10.14, 362.97)，模型间隙 1.019 至 1.030 mm。夹紧形变、保护层、原厂 M01、支线和动态行程仍需另查。 |

静态 STEP 用于试装定位。下方全主束的姿态计算另按 n=44 的装配曲线求解。两套检查分别覆盖参考构型和离散姿态。实际线材外径、允许弯曲半径、批次变化和运动寿命均须实测或按供应商资料确认。

在仓库根执行以下命令复建。Blender 需要先按 [整站复建](../../assembly/Q1C/#复建)生成网格和路线数据。

```powershell
python -m engineering.strand_cad
python -m engineering.strand_check
python -m engineering.strand_shell
python -m engineering.strand_marks
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python blender/strand_scene.py -- write
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python blender/strand_check.py
python -m engineering.strand_book
```

## 腕部八路散开

以 K26 合孔中心 (u, d, v) = (0, 97, −89) 为基准，沿 +u 出口先走直线 10。成束方向见 [截面](Sections.csv) 的 P6 八行和 [标线](Reclock.csv) 末行。A62Q、K26 的合孔 Ø19.8，设计束径 Ø16.8，先实配衬材。P6 行中的中线 R 只保留为历史基准。出夹后八条曲线各自独立。另一端两根短线 QSL7、QSL8 随快换组件交付。

| 实际动作 | 对照表 |
|---|---|
| 从夹口往各接口做冷态样件，每 10 mm 对标 | [三维坐标](FanJig.csv) · [自由长和弯曲半径下界](FanShape.csv)。SQ 原线从开关量到插头，延长段从 K26 量到插头。气接头插入量另从修配预留中实量 |
| 检查夹口、护套、偏心和椭圆度 | [十条线两两检查](FanGap.csv) 共 45 对。出夹后最小线间净距计算下界 **0.35353 mm**，EM 与 SL7、EM 与 SL8 并列，均在夹口直段。上游另查。勿在合束截面贴标签或强压合盖 |
| 空载支撑腕部检查滚弯 | [P5 扫过区](Ring.csv)覆盖末轴 −116° 至 +103°，扣除共同过渡区后，AHUNLOCK 与回转端最近下界 2.9628 mm。计入数值离散扣减，未计装配偏差、下垂、磨损和接头松动 |
| 核对厂商出图 | [支路几何试算](FanProbe.csv) · [双侧偏移和退离](../../mechanical/Interface/Offsets.csv)。横移 ±10 以及 5 号口两种轴向位置是试算点，均不作为公差。实际位置一变要重做整条校核 |
| 复查作业路径 | [六条路径](FanMotion.json) 合计 78,702 个时刻，末段与异架刚体按 10 ms，其他支路按 100 ms 并补各动作终点。不是连续碰撞证明 |

[FanControl.csv](FanControl.csv) 是三次 Hermite 曲线节点，程序按首尾切向求斜率。[三份 STEP 回读](FanStep.csv)和 [RFQ 分线索引](FanIndex.csv) 用共同名称对照。STEP 文件置于同一参考姿态。RFQ 另用 A61 端面坐标。

### K26 如何进夹

夹口前的八条管线保留 P4 和 P5 开始时的紧凑排布，沿 P5 中线在 s = 360 到 455 之间作半余弦过渡。八路中的最大横移 1.4725。末段出口仍沿 +u，接头轴线不变。固定标线 +56.175° 用于出口圆弧的成形参考，末段之前按端点角差沿线分摊。工位图册第 33 页按每条线的实际弧长从 K26 向上游量。相同的 205 mm 中线中，SL8 约走 216.10 mm，AH4 约走 191.57 mm。

- [末段试装 STEP](../../assembly/Q1C/Bench/K26-Curved.step)采用 J6 局部坐标。它包含八条独立入线、十条出线、两只假插头及试衬。不要把它与整站或直棒样件重叠装入。整站仍以 Ø16.8 包络表示 P5。
- [标位](K26Marks.csv) · [分线弧长](K26Arc.csv) · [计算条件](K26.json)。J6 在 −116° 到 +103° 每整度与运动模型对照，出口 R89 圆弧最短 241.54。末段取 205，检查异站线距时按圆柱坐标分离径向差和圆弧弦长。
- [弧内 28 对](K26Gaps.csv)的计算下界为 0.13497，紧位置在上游。[跨夹口 80 组](K26Join.csv)的最小下界约 0.3385。不同线没有跳过夹口。同一条连续线只排除两侧都在 18 以内的相邻部分。夹口本身的 Ø19.8 合孔宽 11.2，按 Ø16.8 圆束弯入，未加内衬的径向净空下界约 1.305。
- [试衬 L26](../../assembly/Q1C/Bench/L26-Trial.step)与[车削轮廓](../../assembly/Q1C/Bench/L26Turn.csv)为现场护套项 SITE-WIRE 的离机小样建议，非正式装机件。整圈车完后沿直径剖开，单件模型用两次。内半衬、直量棒、外半衬、K26 先后试合。实际防脱、偏斜、磨耗、保持和夹紧必须另验。

### 样线尺寸检查

先运行第一条命令查看名义值。将 [Batch.json](Batch.json) 复制到工单目录，填好再执行第二条。第三条仅在生成图表以后重新建立空白模板并运行合成试验，不能覆盖现场记录。

~~~sh
python -m a350 fit-loom --design
python -m a350 fit-loom --batch build/first-article/Batch.json
python -m engineering.wrist_batch
~~~

按 mm 填写。每个文件对应一件样束，版本和图纸标记原样保留。`job` 填批次或工单。外包层连搭接处的最大径向厚度填 `radial_cover_max_mm`。未包覆时填 0。每路填实测最大外径 `od_max_reading_mm`、直径测量的单侧不确定度 `od_uncertainty_mm` 和相对原曲线的中心位置偏差上界 `centre_error_mm`，后两项要求为正。C02 是 Y21 到 Y22 的 C02-B，QSL7 和 QSL8 是两根原开关线。不能只填几处中心距的平均误差。未知值留空，程序会报缺项。

程序分别查 P3x、P4、P5 和出夹截面，沿用这组线复核弯曲段、弧内、跨口和分线段。两条线各自的偏移按不利方向相加。超过线径或未留正余量时输出 `hold`、返回 2。[合成测试](Screen.json)中所有外径上限恰好等于设计值。K26-3 版保持出口和夹具不变，微调了 P3x、P4 和 P5 上游的排布。取 0.30 mm 包覆，单独给 SL7、SL8、AH3、AHLOCK 或对全部 15 路取 0.06 mm 中心偏差，末段弧内仍余约 0.015 mm。全部 15 路取 0.06 mm 时，P4 和 P5 外缘只余 0.0146 mm。增至 0.08 mm 时两组都被拦截。余量很小，须按实际线径、包覆和重复试弯偏差复测，不能把这些合成值直接写成制造公差。返回 `geometry_only` 只说明给定模型仍有几何余量。它不核实测量本身，也不包含宏观弯形变化、疲劳、磨损、分支接头、压力或外部碰撞。

### 从穿台到夹口的整束样线

整束模式将腕部表扩展为 [27 项记录](TrunkRecord.csv)。12 根动力单芯分别记录。C01-A、B、C 和 C02-A、B 按实际下料段分别量绞对最大外廓。另有五根气管，EM、SL7、SL8 以及两根原开关线。对应的[原始空表](TrunkBatch.json)可用下列命令另存。空表命令拒绝覆盖已有文件。

~~~sh
python -m a350 fit-loom --trunk --design
python -m a350 fit-loom --trunk --blank build/first-article/TrunkBatch.json
python -m a350 fit-loom --trunk --batch build/first-article/TrunkBatch.json
~~~

先执行前两条。填完实测数据后才运行第三条。P0 固定段包覆填 `stationary_cover_max_mm`，其余成束区填 `radial_cover_max_mm`。某段若包含分接前后两种同名线，程序按该段中较不利的误差计。每条线只改测量值，不能改动原图纸标记或套用旧批次。若出现 `hold`，查 `issues` 列出的超径或无余量项。即使 `minimum_mm` 为正，超过原设计外径也须停下核实。

| 对照 | 示例结果 | 使用限制 |
|---|---|---|
| [主束最紧位置](SpanMin.csv) · [轴线形状](SpanAxes.csv) | 六组动作合计 78,702 帧，另补整度姿态。P3 的 EM 与 SL7 计算下界 0.134832 mm | 每个姿态沿线连续估计。姿态之间、分支引出及接头实体另查 |
| [1,028 组段内与段间线距](SpanPairs.csv) · [421 组穿台交接](SpanDesk.csv) · [231 组平段线距](CombPairs.csv) | 量线时合计 1,680 组空间对照，表格再扣 0.00001 mm 取整余量 | 多段含同一对线，不能当线材根数。P0-P1 和相邻主束的接口窗口各取两侧 27 mm |
| [全主束模拟输入](TrunkScreen.json) | 取 P0 包覆 0.20 mm、活动段 0.30 mm、各线中心偏差 0.06 mm，名义外径不超限。P3 约余 0.0148 mm，P4 壁约余 0.0146 mm | 仅将 EM 和 SL7 增至各 0.0675 mm 后，P3 单项被拦截。共测 77 项异常和 5 段 CAN 误差归属。未做实物验证 |

<details>
<summary>弯曲段为何还要查前后错开的两根线</summary>

同一截面上的最小净距未必是空间最小值。例如两根线在换位时，一根稍靠前的外壁可能比同一刻度处更近。[计算轴线](SpanAxes.json)采用圆弧、直线和圆柱面回弯。P2、P3 定长求解的每个弧段取 44 点，再用相切直段反算弧长。对最紧等姿态加倍取点。P5 末端 205 mm 保持与 K26 试样相同的固定标线，余下段承担端部残角。

[线距程序](../../engineering/span_space.py)按两测点在主束中线上的站距分段计算。12 mm 内，沿切向投影取下界，法向偏移扣除弯曲、分摊扭角和换位速度。95 mm 换位段分 48 格，避免把换位中点的最大速度同时算在端点。12–34 mm 用弦在切向的投影。34 mm 以外，按中线采样点先扩展候选范围，再扣去两侧采样误差和线心半径。跨段按两侧共用的切向及角度标线核对。

这些计算要求线序和曲线按图保持。压套、动力支线、接头本体、夹紧压力、管路充压后的形状及反复弯曲寿命需另验。保留[计算范围和各段条件](SpanSpace.json)。同名 CAN 线在分接处只算到中心投影。

</details>

## 下料与材料

[Trim.csv](Trim.csv) 展开 31 个物理分项，红黑成对时按较长值备两根。全长按上下两段中心线、穿台差、弯外增量、原预留和另留修形求和，不扣内弯省线量。柜内按最长芯备料，气管按接头实测插入深度打标再切。T1 上 ET 备 195，保留分接余量。用 [Stock.csv](Stock.csv) 合并散料，含 10% 损耗并朝上取至半米。相对于基准表，24 AWG CAN 120 Ω 对从 7.5 增至 8 m。关节红黑线各 18 m，4 mm 气管 26 m，成品另列。

- EM 候选 CF98.PLUS.01.08，8 × 0.14 mm²，Ø6.5，45 g/m。SL7 和 SL8 候选 CF98.PLUS.01.03，3 × 0.14 mm²，Ø4.5，20 g/m。按 [igus 规格表](https://www.igus.de/flexible-leitungen/news/cf98-plus-cf99-plus) 的 3 倍外径做几何筛查。表中只列电缆，5 m 密封插头线需定制。要求厂商确认压接、温度、复合扭弯和寿命。
- [PT 1,5/S 3208100](https://www.phoenixcontact.com/en-us/products/feed-through-terminal-block-pt-15s-3208100?type=pdf#page=2) 与 [PTFIX 3273014](https://www.phoenixcontact.com/en-gb/products/distributor-terminal-block-ptfix-6x25-ns35-bk-3273014) 分开确认。0.14 mm² 细软芯按 8–10 mm 剥线范围试样，用操作按钮开簧并做拉力试验。不默认允许装管形端头直接推入。
- [Festo 197383](https://www.festo.com/lv/en/a/download-document/datasheet/197383) 按外径 4、资料列内径 2.6、通流弯曲半径 16 和 8.5 g/m 估算。[气管容积](AirVolume.csv) 未加阀腔与接头，不能推导实际到位时间。
- 18 AWG 动力线按 ≤14 g/m，24/26 AWG 对线按 ≤12/8 g/m 建模。这些是选型条件，均待供应商确认。核对动态线径、弯曲、成束温升、绝缘和特性阻抗。[压降估算](BranchPower.csv) 用整根备料长度，不含接头。

## 质量分配

[随动材料](Moving.csv)合计约 605.26 g，含三处 CAN 分岔、两根短尾线和 35 g/m 的活动护套。插头对另在刚体模型计入。T1/T2 的局部线管沿用工具侧预算。原模型给关节架 1–6 的总量为 690 g，差值 84.74 g 属于缺件、护套和估计误差的预留，不能折算为载荷。

[分线重量](Share.csv)按外圈试提峰值时刻 32.96 s 的路径离散为间距不超过 3 mm 的点，再分别按近端、分段、远端刚性支承。见 [各架重心](MassFrames.csv)。将剩余质量任意分配在 [各架局部盒内](MassBoxes.csv)，用二次 Bernstein 控制值估计单位质量最不利扭矩。对 7,221 个采样时刻，三种模型中最紧张的是 J2，按 1.4 倍计 18.819 N·m。继续采用 [原分配较高值](../../mechanical/Reach/Loads/Limits.json) 18.864 N·m。详见 [24 行试算](MassSensitivity.csv)。柔性回弹、软管拖拽、摩擦和制动冲击另测。

## 标线与活动量

从固定侧指向腕部，横截面 u × v 指向前进切向。+v 绕切向按右手定则旋转。P1–P3 参考轴为各端所属关节架的 +Z，P4 从 +Z 转至 +Y，P5 两端取 +Y。[Reclock.csv](Reclock.csv) 给安装标线。第一段入口取 −45°。[Clocking.csv](Clocking.csv) 是求解中间量，末行仅作旧版对比。P4 取 141.10，成形参数按 [五等标位](Form.csv) 所列起点、25%、50%、75%、终点复核，角度域为 J5 = −106° 至 −51°。

[Takeup.csv](Takeup.csv) 列各段最大相对行程。[Slip.csv](Slip.csv) 记录每根线相对中心线的差值，正值代表外弯多用，负值代表内弯少用。检查运动时看两极值之差。P4 的 SL8 约需 6.70 的相对行程。严禁用环氧、热缩管或过紧扎带锁死线束。实际支承、分岔与护套必须允许退让。每段用两道见证线，固定一侧、另一侧实测往返偏移，确认无夹伤、折瘪、滑脱与局部扭结。端部平均扭角估算不保证局部应变或寿命。

## 离线筛查

```powershell
python -m a350 dress --cycle simulation/data/cycle.csv --save build/dress.json
python -m a350 dress --pose 0 70 -75 0 -79 0
python -m a350 dress --pose 0 70 -53 20 -79 0
```

第三条应返回 2。程序检查输入角度和肘部可调余量，同时按 J6 局部系重建十条静态分线，复核直径、长度、采样半径和 209 个成形点。线间和 P5 的间隙下界引用离线计算表。命令不启动设备。单轴范围外、非有限数、缺行和错误列头均拦截。新姿态仍需整机干涉检查。P3 以 474 为目标，用圆弧和粗折线两种口径取保守端。[486 组合](Domain.json) 中 13 组在高密度采样下已经放不下，另 1 组在低密度下余量不足，见 [具体角度](Limits.csv)。[五条既有轨迹](Flex.json) 每条逐帧通过角度与弯形筛查。独立试验路径不可直接当作控制程序。

复算先执行 [腕部运动测试](../../mechanical/Interface/)，再依次执行下列命令。命令均在仓库根目录。
```powershell
python -m engineering.wrist_wire
python -m engineering.flex_motion
python -m engineering.flex_pack
python -m engineering.flex_slip
python -m engineering.flex_test
```

## 穿台过渡与外圈

[A350-P0.step](A350-P0.step) 拆出穿台到 P1 入口的 22 个实体。检查时先隐藏 Through-P0 和原 P0 总包络，保留胶圈。动力 01、02 只到 M1 分岔，其余到 P1。Y11 的压接实体、分支保护和实物变形未包含。P0 护套上部以 s = 0 起算，机台坐标 (−424 + s, −117 + Y偏, 56 + Z偏)。[成形站位](Comb.csv) 给三次 Hermite 曲线各点及切向斜率，孔出口横截面 (u,v) 随 90° 弯变成 (v,−u)。

[逐线数据](CombCheck.csv) · [231 对平段间隙](CombPairs.csv) · [回读](CombStep.csv) · [容积校验](CombVolume.csv)。平段用 0.05 mm 采样并按导数上界扣除离散误差，标称外径下的对线间隙下界为 0.186，平段距护套内边下界为 0.285。曲线弯曲半径下界为 47.60。实际护套壁、线标与胶带也要占空间。成形检查通过后再固定，禁止灌封刚化。

[外圈试验](../../mechanical/Reach/) 仅增加 T1 独立路径。按 [Range](Range.csv)、[分段量](Allowance.csv) 和 [全长最坏累加](Travel.csv) 更新两套工装的退让试装值。SL8 单段差约 6.70，各段差相加 17.45。试装给 25 可退让行程，检查端部是否仍然无拉力。累计行程、线长偏置与修配余量分开核对。

复算命令为 `python -m engineering.comb`、`python -m engineering.comb_step` 和 `python -m engineering.flex_allowance`。

### 末段与下料复算

在上述 Q1-B、外圈和穿台数据之后执行。fan_motion 可按 0–5 逐件计算并用 join 合并，默认全部执行。部分检查需要 Open CASCADE 和 FCL。

```powershell
python -m engineering.fan_geometry
python -m engineering.fan_ring
python -m engineering.wrist_throat
python -m engineering.wrist_throat_step
python -m engineering.span_shape
python -m engineering.span_space
python -m engineering.wrist_batch
python -m engineering.trunk_batch
python -m engineering.fan_step
python -m engineering.fan_fit
python -m engineering.fan_motion
python -m engineering.flex_stock
python -m engineering.fan_load
```

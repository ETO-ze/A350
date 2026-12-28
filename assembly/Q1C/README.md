# A350 Q1-C　工位装配基准

**六轴分接整机见 [Drive](../Drive/)。** 仍可在本册查原端点与工序。夹件、线材长短、工具退让与分接版本按 Drive 目录执行。

[腕部装配与整站线表](A350-Q1C.pdf) · [整站 STEP 压缩包](A350-Q1C.step.zip) · [六轴运动与接线 Blender](../../blender/A350-Q1C.blend) · [采购与分批备料](../../procurement/) · [九组回读](Assembly.json) · [运动工程回读](../../blender/A350-Q1C-Checks.json)

**查分线时可单独打开 [Routing 整站](../Routing/)。** 它把本版主线细化到 22 根，合入第一轴动力线、CAN 分接和防反装压盖。主表中原 K17-2 按 [Y11 增减项](../../wiring/Taps/Y11/Extras.csv)配作。[接线与加工](../../wiring/Taps/Y11/)给出端子号、尺寸和复测方法。下方九组仍指未替换的 Q1-C 基准。

| 操作侧 | 接线侧 |
|---|---|
| ![正面](../../docs/images/Q1Cell.png) | ![背面](../../docs/images/Q1Rear.png) |

按一台落地样机组织。钢架 F、穿台 H、双背板 CP、带外圈孔位的 W01E、光学架 E、Q1-C 双尾线腕部一起使用。图中 T1 带六槽装载盒 C6，T2 留在右座。可换用小件盒或板框。控制盒内的 S2 和 FIO1 始终就位。

**先看三处实物依赖。** [快换询价包](../../mechanical/Interface/A350-Q1C-RFQ.zip)待原厂确认。模型中 M01-AXIS-ONLY 是示意圆柱，仅给轴向起止，省略周边外廓、安装和压力结构。不要按它加工或判定间隙。T1 的两片 T13 在总装里各取 0.35 mm 作示例，须按[钩指图](../../mechanical/Grip/)实配。独立防坠、急停、断能保持和防护尚无整机实测。装配时固定每段重力部件，隔离电源和气源，确认无残压并约束弹簧机构。

## 把图纸放到同一个坐标系

单位为 mm。J1 轴线与 W01E 工作面的交点为原点，向右 +X，向后 +Y，向上 +Z。STEP 保存的是入料正上方 T1 提起 32 mm 的瞬间，Blender 首帧为观察位。整站静态包围盒为 X −600 到 600、Y −330 到 638、Z −900 到 910.15。运动、人员、外部承托和检修空间须另留。

| STEP 分组 | 实体数 | 内容 |
|---|---:|---|
| 01 Arm | 512 | 509 个台上实例，另有相机 USB、I/O 和灯尾插头 3 个占位。含架 E、工具、C6 和两只 WB1 |
| 02 Dress | 29 | P1–P5、各分支、E 光学线和 K26 后十条独立末段。P0 在第 09 组 |
| 03 Support | 193 | F 架、穿台支承等，已排除早期的 Through-P0 整束 |
| 04 DC | 960 | 电气背板、控制盒、板上元件、端子和槽体 |
| 05 Air | 126 | 气路背板、执行和感测部件 |
| 06 Tubes | 22 | 柜内管路和转接 |
| 07 Field | 8 | 柜上现场线 |
| 08 Transfer | 95 | 74 个穿台导向件与 21 条接续线 |
| 09 P0 | 22 | 分开的动力芯、信号对和气管过台路径 |

合计 1,967 个实体。实体包括接插件包络、简化部件和管线路径，采购数量以[物料表](../../procurement/)为准。仅加载这一份整站 STEP，避免重叠导入同原点的单元模型。[台上位置表](Placement.csv)的 T00 到 T23 是局部到世界的 3 × 4 变换，末列为平移。frame 只标识联动组，不要再乘一遍[姿态矩阵](Datum.json)。[逐颗紧固件](Fasteners.csv)列出台上 290 条轴线、夹厚、旋入量和接收件。这里的尺寸是名义值。防松方式、牙深、扭矩、有效预紧与复检按实物材料和供应商要求确定。

### 沿主线找干涉

用 [22 个实体](../../wiring/Wrist/A350-Strands.step.zip)查看 P1 到 P5 的内部排布。先隐藏 02 Dress 中同名的五个束径包络，其余零件、09 P0、支路与腕端保留。按总装坐标放入新实体。原始九组和采购用量保持不变。[试配册](../../wiring/Wrist/A350-Strands.pdf)第 2 页给标记，第 5 页按三维位置查肘部和夹口。另有[静态 Blender](../../blender/A350-Strands.blend)可单独追线。两者在 T1 上升 32 mm 的参考姿态对齐。各分支的投影端与真实三通、接头、引出之间还有工艺距离，见[使用说明](../../wiring/Wrist/#从台面排到腕部)。

## 首件装配次序

| 顺序 | 做什么 | 本版用图与停止条件 |
|---|---|---|
| 1 | 单测 S2 和 FIO1，试装控制盒 | [主控](../../hardware/S2/)和[现场接口](../../hardware/FIO/)分别制板。检查针脚与外壳，双板先各自断电验线，再与[底板](../../wiring/Rack/)试装 |
| 2 | 先在桌上装一副夹具与一只料座 | [T1 配合图](../../mechanical/Grip/)与[六槽盒](../../mechanical/C6/)。治具承托下检查两侧钩入、释放、角部螺钉、称重及防松。实配后重算 T13 旋入长度 |
| 3 | 组钢架和两层台面 | [F 工艺册](../../support/A350-Support.pdf)的 W30-F 厚 12，外加 [H 反面 20 孔](../../wiring/Transfer/Taps.csv)。上层 [W01E](../../mechanical/Reach/W01E.step)厚 16，共 70 个特征。67–70 是试验位，正常取放无需迁座 |
| 4 | 台下先装导向件，再挂两块背板 | [H 安装图](../../wiring/Transfer/A350-Transfer.pdf)和 [CP 册](../../wiring/Cabinet/A350-Cabinet.pdf)给出工具、接线与管口。H 旧导向和柜内线号可查，移动束及长度以 [Q1-C](../../wiring/Wrist/)为准 |
| 5 | 从基座逐节试合至 J6，分段固定与检查 | [基础 31 页](../A350-Assembly.pdf)只沿用共同工序。末端按 [A62Q 与 Q61–63](../../mechanical/Interface/)，M01 未确认前停在端面，禁止改制承压件 |
| 6 | 配管、压线、验针 | 新制用 [Drive 裁线表](../Drive/Cut.csv)。复现 Q1-C 才用 [140 行原表](../../wiring/Wrist/Cut.csv) 的 Q1C每根备料_mm。参照 [14 芯](../../wiring/Wrist/Termination.csv)、[柜端](../../wiring/Cabinet/WireList.csv)和[管号](../../wiring/Cabinet/TubeList.csv)，实际压接前逐一对照 |
| 7 | 固定光学和工装 | [V02E、V03E、三组夹线与两只线托](../../wiring/Light/)。装好检验插头和线身余量。每次改变相机、灯、工装、标签或载板后重做[标定和独立检查](../../vision/) |
| 8 | 检查后移交 | [逐点记录](../../wiring/Cabinet/Continuity.csv)之外另查快换保持、供气、泄漏、独立防护和实际运动余量。现场调试须使用本机标定、限速和外部承托。仓库固件默认只读 |

| 背板至腕部 | K26 后分线 |
|---|---|
| ![穿台](../../docs/images/Q1Comb.png) | ![末端](../../docs/images/Q1Fan.png) |

电气导体在 CAD 中可合并为一条电缆外皮，部分支路用等效包络。Y 接内部、压接芯线、密封和设备外的主机电源不按实物逐件建模。曲线接上只说明中心线位置，不代表供货、导通、绝缘、额定流量或寿命。先用样线复测柜端、穿台和分支处，端部修形、接头插入量必须计入实测。

## 工位上怎样查图

[37 页 A3 工位图册](A350-Q1C.pdf)沿用基础装配册的工序号。点击页首 A350 返回目录，第 18 页按接线类别跳转。第 11 到 14 页的横、纵标尺应分别是 100、50 mm。按实际大小打印，勿选适合纸张。图上两幅投影都以 v 为横轴，分别量 u、d。投影长度不能直接拿来裁线。

| 要做的事 | 页码 | 原始文件 |
|---|---|---|
| 腕端离机试合 | 02–05 | [合装](Bench/Q1-Fit.step) · [分解](Bench/Q1-Exploded.step) · [装入方向](Bench/Approach.csv) · [工具](Bench/Access.csv) |
| 台下穿线、分支与成形 | 06–08 | [穿台](../../wiring/Wrist/P0.csv) · [截面](../../wiring/Wrist/Sections.csv) · [退让](../../wiring/Wrist/Travel.csv) · [27 路测量](../../wiring/Wrist/#从穿台到夹口的整束样线) |
| K26 夹口分线 | 09–14 | [209 处三维标位](../../wiring/Wrist/FanJig.csv) · [曲率与长度](../../wiring/Wrist/FanShape.csv) · [两两净距](../../wiring/Wrist/FanGap.csv) |
| 六关节、腕端 14 芯和两种工具 | 15–18 | [Q1-C 领料表](../../wiring/Wrist/Cut.csv) · [Q1-C 记录](CutRecord.csv) · [新制领料与记录](../Drive/) · [针号和芯色](../../wiring/Wrist/Termination.csv) |
| 按编号追线 | 19–32 | [273 行逐点表](Lines.csv) · [留底表](PointCheck.csv) · [柜装双端标](../../wiring/Cabinet/A350-Cabinet-Tags.pdf) · [数据检查](Lines.json) |
| 八路弯入和离机试衬 | 33–34 | [弯形试合模型](Bench/K26-Curved.step) · [试衬半件](Bench/L26-Trial.step) · [56 处标位](../../wiring/Wrist/K26Marks.csv) · [样线检查](../../wiring/Wrist/#样线尺寸检查) |
| CR4 触点与接线 | 35–37 | [工具与灯控回路](../../wiring/Cabinet/#cr4-五只继电器的分料) · [23 根线的 26 个入口](../../wiring/Cabinet/CR4-Entry.json) · [空白试验表](../../wiring/Cabinet/CR4-Witness.csv) |

**离机件和装机件分开。** [试合包](Bench/)把 A61 固定，带两根 Ø12 × 48 的假插头和 Ø16.8 × 38 的直量棒。13 道操作检查了 532 个采样位置，740 对实体按交叠体积 0.001 mm³ 筛查，另查 10 个工具位置。未检出超限交叠。[检查条件](Bench/Bench.json)只含 22 个简化刚体，不含原厂主盘、J6 本体、真实线缆、公差、预紧和人手。试合后取出三件量样。上机时先完成 F5、F6，在 F7 前固定 Q61。原厂接口未经确认时停在端面。K26 要先穿线再合盖，之后才接 M8。

在仓库根运行 `python -m a350 wire RW4.P2`，可从 LT-06 追到同侧 LT-02。用 `python -m a350 wire RW4.M2` 查独立回线。中间插头只接电阻，禁止短接。另附的 [26 个进槽样线实体](../../wiring/Cabinet/A350-CR4-Leads.step)用于核对元件外表面到槽口的走向，未作为新零件计入整站 STEP。

**按下料键核根数。** 柜装的 [265 对线标](../../wiring/Cabinet/TagData.csv)对应盒内 59 条、柜装电气 162 条、保护联结 15 条和管路 29 条。另有 8 个排气口。六个 CAN 盒内旧号是同线别名。表中一束多芯线会在每个针位重复显示总长。严禁累加长列、按引用数领料或叠加旧版下料。备料前复制空白记录到工单目录。保护芯与 [7 项补充联结](../../wiring/Cabinet/Bonding.csv)另由现场确定。开关反馈、断能、插拔防护及触点电流按 [CP 版](../../wiring/Cabinet/)复核。

### 离线查线

在仓库根执行以下命令。以 LS7.4 为例，VL-17 到 X51.11I，贯通到 X51.11F，再经 SA11 到 PS2.1。X41.03 可以查到外侧留空的处理。V1.1 同时是电气端和气口的名称，建议带上域。

~~~sh
python -m a350 wire LS7.4
python -m a350 wire X51.11 --direct
python -m a350 wire X41.03
python -m a350 wire C01-B
python -m a350 wire V1.1 --family CP
python -m a350 wire V1.1 --family AIR
~~~

输出为 JSON。查线号、端点、设备、别名或料键均可，大小写不敏感。按 `--family IN/CP/PE/AIR` 中的一个值限定直接命中项。`--direct` 只列直接记录。省略时，程序按有记录的直通端子和无源分支展开，到熔断器、开关触点、设备及工具对接面停止。气路和保护联结始终分开查。输出中的 `found` 是直接命中的编号，`routes` 是逐段路径，`unused` 列未用端，`cut_references` 每个备料键只出现一次。程序不接触设备，也不判断实际通断。找不到编号或资料矛盾时返回 2。

## 更换载具

- [C6](../../mechanical/C6/) 和 [B99](../../mechanical/B99/) 共用两只 WB1、入料 33 和出料 23。两枚提手码必须成对。右码 14 为 S2 样板，15 为 FIO1 样板，16 为 C6。
- [P11 与三级试重](../../mechanical/Options/) 改用前后 W11、入料 31 和出料 21，提手码 11。P11 装料和三级试重分开。换工装后重新配平并核对两座。T2 工位不动。
- [R350](../../mechanical/Reach/) 单独将进料座移到 (−210, 280)。正常视觉作业和现场程序不使用外圈轨迹。

## 复建

从仓库根目录执行。先按 [Blender 说明](../../blender/) 准备工程依赖并保留 A350-Cabinet.blend，使用本库内的生成脚本。先建 CAD，再建动画。Blender 命令用本机程序路径替换 blender。在独立副本操作以免覆盖改过的工程。

~~~sh
python -m engineering.stand_mesh
python -m engineering.cabinet_mesh
python -m engineering.wrist_wire
python -m engineering.integrated issue pack
python -m blender.q1_prepare
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python blender/q1_scene.py -- write skip
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python blender/q1_check.py
python -m engineering.q1_sight
python -m engineering.q1_trial
python -m engineering.wrist_throat
python -m engineering.wrist_throat_step
python -m engineering.wrist_batch
python -m engineering.q1_lines
python -m engineering.q1_book
~~~

[Readback.csv](Readback.csv)核对台上物体和线束的体积。[整站回读](Assembly.json)核对九组实例包围盒及体积。光学取样检查覆盖 10 种装载组合。所有几何结果只对应所述模型和采样条件。

# A350 P1 · 可选落地台架 F

**新制用 [Drive 十七组整站 STEP](../assembly/Drive/A350-Drive.step.zip) 和 [装配说明](../assembly/Drive/)。** F 钢架、W30-F 和 H 反面孔位沿用。上层 W01 换 W01E，穿台 P0 的 22 条分列于 D-09 与 D-11，E 光学线在总包内。该模型静止总高 1,810.15 mm，以下八组为原版。

[原整站 STEP 压缩包](A350-Workcell.step.zip) · [可编辑 Blender](../blender/A350-Workcell.blend) · [15 页 A3 工艺册](A350-Support.pdf) · [图页索引](Pages.csv)

桌面臂可以独立使用。F 版在台下加直流和气路背板，给需要整站布置的工位使用。F 版台面 1200 × 960 × 12 mm，机构工作面高 900 mm。地脚伸到台后 8 mm。原版静止模型外包 1200 × 968 × 1768.15 mm，另留运动、人员、防护、隔离与维修空间。

**F 版按额外选件计。** 本目录的 173 件按名义体积合计约 110.44 kg，其中铝台面约 37.15 kg。另计机械臂、装夹板、柜中器件、管线、锚固和防护。已有合适的承重工作台可使用[原 W30 孔位](../wiring/Cell/Bench/)，沿用 W21 和分体护套，背板另设支承。

![F 装机状态](../docs/images/Workcell.png)

## 导入和领料

| 目的 | 文件 | 用法 |
|---|---|---|
| 看全站 | [A350-Workcell.step.zip](A350-Workcell.step.zip) · [分组读回](Workcell.json) | 解压导入一个文件，毫米。整站根结点下分 Arm 462、Dress 29、Support 194、DC 960、Air 126、Tubes 22、Field 8、Transfer 95，共 1896 个实体 |
| 单看支架和接口 | [A350-Support.step](A350-Support.step) | F 版 173 件，另含原有四个护套、十二颗支柱螺钉和五段过台线。含 W30-F。勿再叠原 Bench、W30 或 Frame |
| 装焊放样 | [焊前组合](A350-Frame.step) · [85 处贴合](Interfaces.csv) | 60 个待连接钢件，未画焊道。F16、紧固件和 W30-F 为可拆件 |
| 分件采购 | [25 个料号](Parts.csv) · [单件 STEP](STEP/) · [DXF](DXF/) | F01–18、W30-F 共 19 种自制件，另有六种紧固件。F15 螺纹在 STEP 画 Ø5 底孔，须攻 M6 × 1–6H |
| 方管加工 | [锯切排料](Stock.csv) · [定位与截长](SHS.csv) · [孔表](Drill.csv) · [排气孔](Vents.csv) | 22 段净长 18 019。按 4 mm 锯耗和 20 mm 修端，三根 6 m 料加一段 600 余料。起点按 SHS 表，孔口法向朝外 |
| 钢板与台面 | [平板位置](Locations.csv) · [台面孔表](W30-F.csv) · [地脚协调](Anchors.csv) · [装配矩阵](Transforms.csv) | W30-F 取代 W30，沿用原 16 孔，另加 16 个 Ø9 通孔。底部另做 20 个 M4 盲孔，见 [H 02 反面图](../wiring/Transfer/A350-Transfer.pdf#page=2) 和[独立底孔模板](../wiring/Transfer/W30-F-BACK.dxf)。地脚预留 8 个 Ø14，现场确认锚固方案再加工 |
| 装入和检修 | [M8 台面](Fasteners.csv) · [M6 座位](Seats.csv) · [紧固签收](PanelRecord.csv) · [工具空间](Service.csv) · [抽出行程](Extract.csv) | CP01、CP02 不必重复钻孔。留空栏供实测。若面板改孔、变更垫片或另加防护，须重新检查行程 |

八组总装引用[台面上部](../mechanical/)、[随臂线束](../wiring/Cell/)、[柜装方案](../wiring/Cabinet/)和[台下走线](../wiring/Transfer/)。外购件含简化安装外廓。气管止于所配接头口面，P0 束内不逐芯建模。接线依柜装版线号、端位、下料表和一次一根的导通记录。分组装配的 R01-V 已在 DC 内，原 R01 无需再领。

## 实际装配顺序

1. **先核基础与结构。** 工程图定义零件位置和接口。实测台面与地面，按实际设备质量、偏载、制停反力、地脚和防护方案复核机架，确认搬运、吊装、焊接与检验工艺。只有经独立验收的支承方可加载。
2. **装夹钢架。** 先按 F 05–07 做方管，F 08–09 配平板。前面与左面用 F18 外贴板让出入口，后面及右面用 F11。F14 从左纵梁的 +X 面连接上下两管。零件装夹以坐标和孔位为准。所有空腔在预热、切割及焊接前必须得以排气，44 个 Ø6 孔仅是几何预留。实际通风、排液及防腐工艺由制造方确定。[OSHA 空腔排气要求](https://www.osha.gov/laws-regs/regulations/standardnumber/1910/1910.252)
3. **配作并校面。** F15 焊后清牙，检查八点座面共面及涂层影响。F16 逐孔配磨穿两壁，齐平后编号，不能用压凹薄管壁的办法消除高差。涂装方案为石墨黑管架、深红角板、金色座边，接触面、孔、螺纹与保护联结面按工艺留净。
4. **锁桌面和上部。** M8×65 外六角自下穿入，头下和螺母下都用 FW8，FN8 在上。实际螺纹露出和防松须逐处确认。支承 W01 后先锁 S8-01 至 12，再上柜板。按[上部装配手册](../assembly/A350-Assembly.pdf)完成上部安装。按 [H 10](../wiring/Transfer/A350-Transfer.pdf#page=10) 先装分体导向与吊夹，穿台束端先移出进板路径。
5. **装柜板。** CP01 从正面托入，CP02 从左侧托入，按[柜装手册](../assembly/Drive/Panel/A350-Drive-Panel.pdf)做背后螺钉和预装。各板用八颗 M6×16 和 F15。CP01-7 紧邻 C88，换用小垫圈 FW6N，另十五孔用 FW6。先上 CA7，锁紧 CP02-5 后才把 TE 和 AE1 / AE3 / AE4 装上。确认线尾、软管和壳盖不被压住。
6. **端接和验收。** 按 [Cut](../wiring/Cabinet/Cut.csv)、[接线表](../wiring/Cabinet/WireList.csv)、[接管表](../wiring/Cabinet/TubeList.csv)和[双端标识](../wiring/Cabinet/A350-Cabinet-Tags.pdf)逐项作业。断能、验证无残压、锁定且机械独立承托后检修。撤板前释放所有外线、固定件和挡路管线。不得把开架状态当作可运行设备。

![钢件和螺纹座](../docs/images/Weldment.png)

## 复核结果与边界

- [检查记录](Check.json)从独立 STEP 读取对接件。F 内部及 F 对其余分组共有 207 对候选实体做实体求交，未见交叠体积超过 0.001 mm³。F 检查覆盖 H 加入前的 1801 个实体。H 的 95 个新增实体见[追加检查](../wiring/Transfer/Check.json)。原有分组内部按各自验证记录处理，未在此重复全局两两求交。[切割轮廓](Profiles.csv)核对孔位和面积，[STEP 回读](StepReadback.csv)核对数量、体积和拓扑。
- 84 项工具圆柱与抽出检查中，11 项先处理挡件。CP01 向 −Y 平移 550，CP02 向 −X 平移 530。对每个零件的外接盒沿行程扫掠，再对照固定实体。移除面板紧固件与柜间线管、排除就位接触面后，名义最小间距下界分别约 4.70 和 4.24 mm。另核实焊肉、实际线头、扳手转角、工装和板件翘曲。
- 贴合表用 0.02 mm 微移求相接位置。未计算焊缝强度、热变形、疲劳、振动、抗倾覆、地锚和安全距离，未做实物试装。现场承重、防护外壳、独立保护、等电位联结、上游电气和气源均需落实后验收。

## 规格与复建

方管截面参考 [SSAB Domex Tube](https://www.ssab.com/-/media/8952369CD8E149889C9AE7D6AB8D414D.ashx#page=26)。紧固件外形参考 [Würth 8.8 级 M8×65](https://eshop.wuerth.de/Sechskantschraube-mit-Schaft-ISO-4014-Stahl-88-blank-SHR-6KT-ISO4014-88-SW13-M8X65/00518%20%2065.sku/de/DE/EUR/)、[Fabory ISO 4032 M8](https://www.fabory.com/fr_BE/%C3%89crou-hexagonal-iso-4032-acier-nickel%C3%A9-8-m8/p/01328080001)、[FW8](https://eshop.wuerth.de/Flat-washer-with-large-external-diameter-ISO-7093-1-steel-200-HV-plain-WSH-ISO7093-1-200HV-8/515006008.sku/en/US/EUR/)、[FW6](https://eshop.wuerth.de/Flat-washer-with-large-external-diameter-ISO-7093-1-steel-200-HV-zinc-plated-blue-passivated-A2K-WSH-ISO7093-1-200HV-A2K-6/5150000006.sku/en/US/EUR/) 和 [FW6N](https://eshop.wuerth.de/Flat-washer-without-chamfer-ISO-7089-steel-200-HV-zinc-nickel-black-ZNBH-WSH-ISO7089-200HV-ZNBH-6/46416066.sku/en/US/EUR/)。引用用于几何选型，表面处理、载荷、摩擦系数及防松另核。

在仓库根目录按[工程源码](../engineering/)准备 Python 和已发布的分组 STEP。依次运行下列命令。为保护原文件，建议在工作副本复建，CAD 应用输出可能含当前导出时间。

```shell
python -m engineering.stand_shop
python -m engineering.transfer_shop
python -m engineering.workcell
python -m engineering.stand_mesh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P blender/workcell_scene.py -- write Workcell Chassis Weldment FFront FSide FSlot FClamp HGuide HRoute HPower HVideo
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P blender/workcell_check.py
python -m engineering.stand_book
python -m engineering.transfer_book
```

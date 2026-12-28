# H · 机械臂下方的穿台接线

新制工位用 [Drive 整站](../../assembly/Drive/)的 D-08 穿台导向、D-09 主线和 D-11 的 Y11 入口。样线沿用 [Wrist](../Wrist/) 的参考截面，按 [Drive 下料](../../assembly/Drive/Cut.csv)核长，已计入台下和柜内。光学线另核 [E 版](../Light/)。

[十页 A3 安装图](A350-Transfer.pdf) · [按页查图](Pages.csv) · [95 个实体的 STEP](A350-Transfer.step) · [整站模型](../../support/A350-Workcell.step.zip) · [整站 Blender](../../blender/A350-Workcell.blend)

H 连接 [F 版机架](../../support/)、[穿台口](../Cell/Bench/)和[双柜板](../Cabinet/)。坐标统一取 J1 轴线和 W01 上表面的交点，+X 向右、+Y 向后、+Z 向上。导入全站包时，H 已在第 8 组。单独查看 H 时，保留世界坐标，z = −126 是模型衔接截面。

![台面下的主束、气管、动力线与信号线](../../docs/images/HRoute.png)

## 在车间怎么用

1. **先确认台面版本。** F 11 与 [W30-F.dxf](../../support/DXF/W30-F.dxf) 只有台面轮廓和 32 个通孔。H 02 与 [W30-F-BACK.dxf](W30-F-BACK.dxf) 单列 20 个反面盲孔，按 [Taps.csv](Taps.csv) 对位交检，两份 DXF 都是世界坐标俯视。禁止自动居中，翻面装夹须用基准点验证方向。底面 Z = −98 向 +Z 进刀，Ø3.3 直壁深 8，M4×0.7–6H。控制钻尖最深点，保留实体底。完整几何见 [W30-F.step](../../support/STEP/W30-F.step)。自备桌面须单独核对厚度、支承和紧固方式。
2. **配作导向块。** 按 [Parts](Parts.csv) 领 12 件 POM-C、14 件 TPU 半衬、24 颗 ISO 4762 M4×20 与 24 片 ISO 7089 平垫。逐件 [STEP](STEP/) 与三种归零 [STL](STL/) 已分开。软衬以 [Profile](Profile.csv) 为起点，用实物校准孔径、打印收缩和外皮配合。H06 两侧有止挡面，中央留 0.5。紧固和防松按材料经试件确认。导向块不承受轴向拉力，须另设线端固定。
3. **装上部与穿台。** 先装 S8 支柱底钉。穿成品线前试插头和保护边，穿后侧装分体护套。清点 [P0 截面](P0.csv) 的 5 条管、12 根动力线、两对 CAN、EM、SL7 与 SL8。位置和颜色用于识别。D1、D2 为工具架独立信号，V1、V2 引走相机和灯。软管不在模型分段处截断。
4. **先紧后接。** 机柜未进场时装 4 组导向块与 2 个吊夹。按 [Hangers](Hangers.csv) 定向。九处螺钉在全部接完后会被线槽或管线挡住，详见 [Tools](Tools.csv)。H-D1-1 和 H-D1-2 在直径 9.2 mm 工具下均须避开 AHLOCK。已单独核对[气管与工具的内部重叠点](../../assembly/Drive/Screws/Witness.csv)。用托具保持待接线管退出柜板平移范围。按 F 13–14 装柜。拆柜前先断能、释放残压、承托、标记并完全解开相关线管和独立固定。
5. **按组落槽。** [Leads](Leads.csv) 采用毫米。C88 从上端入，C81 从上侧壁入，H 07 同时画出八根原有柜间线。按实物槽齿调整，保留端部支承和盖扣，修整护边。机侧预留点只标出最后一个受控路径端点。CAM-USB 向 PC 延伸，LDR-24 向 PD4 延伸，接插件另留固定与插拔空间。电磁阀线另标 HA-V1 等。
6. **复核与签收。** 早期 P1 的 [38 行逐芯核长](Cores.csv)与[整组余量](Reserve.csv)复算了台上、穿台、出口至落槽或预留点和槽内路径。按组取最长一芯。AX-11 的净余量最小，扣除 205 预留以后还有 11.23 mm。先用样线复测，再决定裁线。变更位置、外径、弯曲要求或压接量后须重算。**新制只按 [Drive 下料表](../../assembly/Drive/Cut.csv) 领用一次。** [Q1-C](../Wrist/Cut.csv) 和 [CP 原裁线](../Cabinet/Cut.csv)仅留作修订对照。按[接线表](../Cabinet/WireList.csv)、[管表](../Cabinet/TubeList.csv)和[点对点记录](../Cabinet/Continuity.csv)签收。

![两根视觉成品线的中间支撑和机侧预留](../../docs/images/HVideo.png)

## 数据边界

- [Paths](Paths.csv) 的 139 段直线与三点弧构成 21 条台下中心线。STEP 为圆截面扫掠。柜内走向按各线槽中心及端口折算，不描述每根芯线转弯。整站内主束穿板段仍用 Ø23 总包络。将 22 个截面放在出口的几何面积占比 46.028%，不代表可按该比例随意加线。最小邻距 0.15，至包络最小 0.5。实物须用实测尺寸校核，不能压管、扭线或解开双绞凑空间。
- [几何检查](Check.json)在原有 1801 个实体上加入 74 件配件、21 条轨迹。对新增导向件及管线分别检查 136 与 288 对候选实体，含贴合面。抽板和工具检测另计。[OtherAccess](OtherAccess.csv) 记录 H 对支柱与面板工具的新增遮挡，零条时只留表头。抽板检查已移开待拆管线，不能带线抽出。[STEP 读回](StepReadback.csv)比对体积与数量，[STL 读回](PrintReadback.csv)检查闭合性。模型没有反映公差、接头过孔轨迹、弹性、线束扭转、负载、磨损、夹持力和带压状态。
- H 的参数在 [transfer_spec.py](../../a350/transfer_spec.py)。先有完整 F 和 CP 零部件，再按 [F 复建说明](../../support/#规格与复建)依次执行。工作台、导向件或走线修改后重建整站包和两本安装图。
- 槽与垫片外形参考 [Phoenix Contact 3240310](https://www.phoenixcontact.com/en-us/products/wiring-duct-cd-40x60-bu-3240310?type=pdf) 与 [Würth ISO 7089 M4](https://eshop.wuerth.de/Flat-washer-without-chamfer-ISO-7089-steel-300-HV-zinc-plated-blue-passivated-A2K-WSH-ISO7089-300HV-A2K-4/5149984.sku/en/US/EUR/)。相近型号替换前核对槽深、槽盖与壁厚，外径 9、厚 0.8 的垫片不能随意改成加大垫片。

> [Q26.1 首件](../Interface/Q26/)　S48 装配改用 Q26 的 S48 总装和加工清单。此处保留肩部机构的专册。

# S48 · A350 肩轴助力与检修

S48 是一套可选肩部结构，用一支气弹簧减轻远伸时 J2 的持续负担。手臂向前伸时力臂变长，弹簧也被压得更短。回到接近竖直时，助力自然下降。立座外侧有一块酒红色可拆观察窗，透过金色压圈可以看到两端球头。

**当前可做无压几何试配。** 常规 Drive 仍是默认版本。S48 要换四件，机械限位和装配顺序都不同。原固件、行程与轨迹直接用于 S48 有碰挡风险。本目录没有实测推力、供应商确认单、带载成绩或通电许可。

[32 页 A3 加工装配册](A350-S48.pdf) · [8 页 A4 原大核对纸](A350-S48-Scale.pdf) · [58 秒检修与无压试配动画](../../simulation/A350-S48.mp4) · [2,107 件整站 STEP](A350-S48-Drive.step.zip) · [分件与备料表](BOM.csv)

![酒红肩罩、金色压圈和可拆检视窗](../../docs/images/S48Window.png)

## 先决定是否需要改肩部

目标工况为六槽盒装 6 件 P14，净件合计 299.842 g。以下数值由同一套 10 ms 轨迹回放计算，含夹具、线束、零件自重和新增硬件。单位为 N·m，峰值可能出现在不同时间。R350 是独立低提升试算，不能把它当成已经验证的生产动作。

| 路径 | Drive 原版 | 加件但失力 | 85 N 名义助力 | 助力弱侧的峰值 | 助力强侧的最小余量 |
|---|---:|---:|---:|---:|---:|
| [R350 远伸](R350.csv) | 13.082 | 13.123 | 7.617 | 8.710 | 0.681 |
| [T1、T2 顺序分拣](pair.csv) | 9.390 | 9.414 | 5.524 | 6.263 | 0.790 |
| [含偏载在内的 101 组极值](Torque.csv) | 13.118 | 13.159 | 7.653 | 8.746 | 0.681 |

远伸名义峰值下降约 41.8%。改件后[整站净增约 542 g](Mass.csv)，其中固连上臂的增量约 15.48 g，弹簧整支暂估 62.5 g。失压、卡滞、夹爪偏心、驱动低速热平衡和断电承托需要分别评估。[RS03 的产品资料](https://github.com/RobStride/Product_Information/tree/500f0ff470bcde4050efdabd37adabc5b977c3c9/Product%20Literature/CAN2.0)提供额定试验条件，仍缺本机持续保持数据。

[对比各档充力](Compare.csv)时，同时要求各组剩余力矩在 0.50 到 9.00 N·m。80 N 档弱侧约 9.037，90 N 档强侧仅剩 0.513，因此首选询配 85 N 档。若采用较宽的系列散差，回程中可能出现约 −0.648 N·m 的反推。不能仅按印在筒身上的标称力采购。

## 图纸和实物怎么对应

| 要做的事 | 打开的文件 | 关键点 |
|---|---|---|
| 从旧工单扣料 | [BOM](BOM.csv)、[单件](Parts.csv) | A11、A21、K11、K12 改为 A11B、A21B、K11B、K12B。S039 改到 H2s，S040 留在 L3。 |
| 询价与备料 | [12 种自制件 STEP](STEP/)、[106 处孔位](Drill.csv) | 自制 24 件。弹簧拆为四个模型，只订一整支。先核对两只随件螺母。 |
| 切板与打印 | [截面口径](Profiles.csv)、[DXF](DXF/)、[K12B](STL/K12B.stl) | K11B、V、G 是完整薄片。其余为截面或主面通孔。盲孔、牙孔与沉孔见图册 7 至 19 页。 |
| 看位置与夹厚 | [57 件模块](STEP/S48-Module.step)、[安装矩阵](Instances.csv)、[紧固件](Screws.csv) | 耳外面 X53.5，球心在 X62。不要把简化的牙型圆柱当成实际牙径。 |
| 复查装配架 | [326 件托架状态](STEP/S48-J45.step)、[退件顺序](Removal.csv) | 需配合原 J45 装配架。F4 为 0、45、−60、0、−55、0°。窗口提前上机会挡住 N2。 |
| 配接检修工具 | [工具尺寸](Key.json)、[进退摆动](Key.csv)、[近邻复核](KeyNear.csv) | 使用 A4 第 8 页核对实物。由 +Y 进，先退出螺钉槽，再换向取走。 |

整站 STEP 是 W01 静态参考。压缩包解开后可导入常用三维软件。[STEP 读回](Readback.json)与[局部干涉检查](Fit.json)覆盖 S48 内部和相邻原件。虚拟球头、弹簧、关节内部机构和螺纹作了简化。

## 装配中最容易做反的四处

1. **先护甲，后上座。** 下座和低挡柱在 H1 后装。上臂梁的 12 mm 实腹板位于两窗之间，金边和红罩缺口对准 −V 侧，原四颗 M3×10 先装。销两端均进入平底盲孔，螺钉不能替代定位。
2. **分清空架和工作行程。** 两机械挡柱名义 39.5° 与 90.5°。空架无压样规 168 mm 对应约 104.4°，仅供拆去高挡、无前臂、无随动束、独立双向约束的专用试配状态。不能发给伺服。上螺母从梁的 +V 侧送入，起扣后从 +U 换向。下螺母从 −32° 一侧送入。[进件核对](Entry.csv) · [空架示位](Service.csv)
3. **先隔柱，后主束，最后装窗。** J45 退出后、HP 穿线前先装三根隔柱。晚装时第三处长套筒会碰 AX-08。十个等高套、透片与压圈在台面上预装，后续整窗取放。
4. **工具和窗框分别退出。** 窗下 .03 可试配[旭金属 DW0300](https://www.asahi-tool.co.jp/product/dx2000-tools-hexagon-key-wrench/cate-daxkey-ballpoint-short.html)，先量直头、弯角和最大外形。直头朝向螺钉。扳手脱槽后沿 +Y 移 137.5 mm，再向 +X 退出 150 mm。螺钉另沿 +X 位移 16.4 mm，沿 +Y 取出。窗口整组的顺序为 +X 6、+Z 100、+X 125 mm。都以 W01 的立座坐标系为准。[动作路径](Lift.json)与[原工具检查](CoverAccess.csv)记录另一款 7.5 × 80 的假定工具，目录候选使用单独复算的 Key 表。工具握持、扭矩与防松都要实测。

![肩罩与主束相对位置](../../docs/images/S48Side.png)

### 弹簧只做询配，首件只做无压试配

完整型号、双向推力及寿命请供方回复后再决定。几何采用 [ACE GS-12-50 基型](https://www.ace-ace.com/com/products/motion-control/industrial-gas-springs-push-type/gs-8-to-gs-70/gs-12/gs-12-50.html)和两个 C3.5 端头。筒高杆低，外限位与独立防坠分别设置。不得带预压装拆、钻切、放气或自行改装真实弹簧。确认执行器适用性与失效处置前，不接入真实压力件。[ACE 安装与使用说明](https://www.ace-ace.com/media/msimages/pdf/ACE_GS8-GS70_Operating-Mounting_EN_23_24_0189.pdf#page=2)

窗口有开口，只用于观察与挡碎屑。维护前要隔离并核实所有危险能量，另设独立支承、防坠和防意外转动。参阅[机器人系统危险识别](https://www.osha.gov/otm/section-4-safety-hazards/chapter-4)和[储能隔离原则](https://www.osha.gov/laws-regs/regulations/standardnumber/1910/1910.147)，执行当地要求。

## 用离线工具查图、核数

在完整仓库根目录运行。独立包改用 `python a350/assist.py`，后面参数相同。

~~~sh
python -m a350 assist --part S48-U
python -m a350 assist --path pair --setup 6xP14
python -m a350 assist --path T2
python -m a350 assist --example --json
python -m a350 assist --curve curve.json --fixture fixture.json --json
~~~

[记录字段与退出码](Input/README.md) · [供方空表](Input/CurveBlank.json) · [空架空表](Input/FixtureBlank.json) · [合成回归结果](Offline.json)

程序按整段力界和全部路径分组核算，检查序列号、两次自由长度、限位及两端变形预算。范围合格仍返回 `release=false`。程序不连接硬件。重复键、缺段与占位符会报错。

## 哪些已在数字模型里查过

- **轨迹与线束**　[六个循环](Work.csv)共 78,702 个 10 ms 样本。[外侧刚件](External.json)和[回转束](Loom.json)分组查间距。末端 [EM](Tail.json) 在 T1 的 12.53 s 处保守余量约 1.67 mm，实物扎带头和弯曲余量需复核。
- **静力与刚度**　[上下两座](Bend.csv)各算三档网格与两种底面边界，孔周固支的上座球心最大位移约 0.039 mm，下座约 0.059 mm。为支座单独预留上 0.040、下 0.060 mm，再对梁、立座和连接另计。每端冷态、误差、在役变形总和须不超过 0.15 mm。材料弹性常数参考 [NASA 表 II-1](https://ntrs.nasa.gov/api/citations/19750011659/downloads/19750011659.pdf#page=12)。
- **可回看计算场**　[4 组网格](S48-Fields.zip)各含六个视图。用 [Gmsh](https://gmsh.info/doc/texinfo/gmsh.html#MSH-file-format) 打开并逐个勾选。39° 的单元值、全角度上界和[读回记录](Fields.json)分开保留。未求解预紧、滑移、接触、冲击或疲劳。
- **动画**　[整站源场景](../../blender/A350-S48.blend)保留 2,725 帧，杆筒两端分别跟随球销。[检修源场景](../../blender/A350-S48-Fit.blend)分 W01 开窗及 H3 空架两个状态。[逐帧表](../../simulation/data/S48.csv)和[中文字幕](../../simulation/A350-S48.zh.srt)对应 25 fps 视频。W01 演示线束来自相邻帧插值。间距应以 STEP 检查和实物为准。

![A350 助力选件整站参考](../../docs/images/S48Hero.png)

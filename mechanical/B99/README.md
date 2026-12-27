# B99 · 一副夹具搬运两种 PCB

B99 把一块 **断电、无外接线、99 × 99 × 1.6 mm** 的样板固定在四角。机械臂的 T1 只接触提手，受力经横梁传给外框。试件是额外的 S2 或 FIO1。工作站控制盒里的主控和接口板留在原位。

[11 页装配与零件图](A350-B99.pdf) · [2 页 1∶1 标签与定位](A350-B99-Labels.pdf) · [提手局部去角](../Grip/A350-Grip.pdf#page=3) · [首件记录](Record.csv) · [分步装配 Blender](../../blender/A350-B99.blend) · [整站 Blender](../../blender/A350-B99-Station.blend) · [装配与搬运影片](../../simulation/A350-B99.mp4)

![两套装配](../../docs/images/B99Pair.png)

| 样板 | [S2 主控](../../hardware/S2/) | [FIO1 接口](../../hardware/FIO/) |
|---|---|---|
| 从元件面向下看 | ![S2](../../docs/images/B99S2.png) | ![FIO1](../../docs/images/B99FIO.png) |
| 方向、右侧标签 | 相对原 PCB 逆时针 90°，14 | 保持原方向，15 |
| 命令行配置 | B99-S2 | B99-FIO |
| 模型 | [载具](Carrier-S2.step) · [整站 842 件](A350-B99-S2.step.zip) | [载具](Carrier-FIO.step) · [整站 620 件](A350-B99-FIO.step.zip) |
| 元件与上横梁最小间距 | J25，1.40 mm | J10，2.40 mm |
| 元件与工装最近处 | J7 与 PN3，1.13 mm | J1 / J8 与 PN3，0.85 mm |
| 模拟图与标定 | [S2 样图](../../vision/B99-S2/) | [FIO1 样图](../../vision/B99-FIO/) |

## 先安装座，再离机装板

1. 拆下两只标准 W11，换成 [WB1](STEP/WB1.step)。沿用 W01 的孔位和八颗匹配的 M4×22。进料中心 (−56, 217)，出料中心 (−214, 155)，槽底相对 W01 为 13 mm。分别贴 33 与 23。T2 的 32、22 和环形灯均保留。
2. 把 [PB1](STEP/PB1.step) 放进独立支承夹具。四个角垫台各放一片 PN3，装板后上表面各加一片。按图册第 8 页确认方向和外缘，再用四颗 M3×6 交替压紧。接触板的垫圈采用 [Ettinger 003.10.030](https://www.ettinger.de/en/product-datasheet/c5dcdb2d0683185c7b28bd866cf66165/create#page=1)，PA66，内径 3.2、外径 6、厚 0.5 mm。核来料厚度、绝缘、上下面焊点、防静电要求和板弯。
3. 用两颗 M3×8 从 [PB2 横梁](STEP/PB2.step) 底面对 [PB3 提手](STEP/PB3.step) 预装，螺钉头收在沉孔内。横梁放到两侧立柱后，再用四颗 M2.5×10 固定。卸板前先卸横梁。
4. 以提手为中心，左贴 13，右贴对应板型。两片 PB4 中心在 X = −19、+29，Y = 0，表面 Z = 32.8。打印选原尺寸，量标尺并确认黑框 12 mm。先核对真实板型，避免贴错。交接点仍为 Z = 40。
5. [称重与配平](../Grip/#称量命令) 在台外完成。随行工装 23 件，估重 81.850 g。按整块试件上限目标 300 g 估算，总成约 381.850 g。另称线下实物。连接器替换、高元件、背面突起、长引脚、变形或质量分布变化都需要重查。

![装配分层](../../docs/images/B99Motion.png)

表中间距采用名义尺寸和元件包络，不含翘曲、焊锡、引脚、偏位及加工公差。板外缘到侧柱的名义净距只有 1 mm。先用无电、无贵重器件的同尺寸样板试装。0.85 mm 的位置必须重点量测，检查垫圈实际落位。不能按渲染判断压紧力或电气可靠性。

## 识别、示教和拒绝空框

~~~sh
python -m a350 demo --fixture B99-S2
python -m a350 demo --fixture B99-FIO
python -m a350 inspect vision/B99-S2/Synthetic.json vision/B99-S2/OpenInput.png
~~~

前两条用模拟图像回放完整双工具任务。最后一条是故意给的空框，预期退出码 2。两个标签表明有哪种托框。程序还检查四块板面纹理，区分带板框与装好横梁的空框。识别不检查通电、元件焊接质量、板号真伪、夹紧或防坠。生产现场的相机、四组参考图和每站实测按 [视觉说明](../../vision/#b99-载板工装) 单独建立。

![钩指托起已装板的框](../../docs/images/BoardPick.png)

## 文件与验证

- [用量](Parts.csv)、[加工孔表](Drilling.csv)、[螺钉旋入](Fasteners.csv)、[装配工具](Tools.csv)、[位姿](Transforms.csv)和[质量](Mass.csv)。固定端另有 12 件，包含复用的 8 颗螺钉。仅装一副时两种板型清单不要相加。独立载具 STEP 的底面为 Z = 0。变换表中 loadT1 的零点在提手承托面，位于底面上方 27 mm。
- [STEP 回读](Readback.csv)核对 5 个自制件、2 个载具和 2 个整站。WB1 的外径与底部台阶见图册。两套整站均可与原 [随臂管线](../../wiring/Cell/A350-Dress.step) 对正。控制板上的 366 个和接口板上的 144 个元件均为估算外形，详见[逐件间距](ComponentSpace.csv)和[装入检查](Entry.csv)。
- [配合](Fit.json)检查新增件与站内实体在起始和提起姿态的相交。钩口偏差与实际行程另见 [R1](../Grip/)。[路径](Motion.json)把两种板上的元件包络合并到同一载具坐标系，垫片外径按 7 mm 包络检查。五组共 71,481 点、1,094,474 次窄相位求交，未发现非预期相交。带修正量时，整条轨迹靠近两座的最小名义单边余量约 0.825 mm，出现在进料位。出料位的最小单边余量约 1.263 mm，详见[四边计算](../../verification/Seat.csv)。10 ms 采样不覆盖两采样点间连续运动。
- [视线](Sight.json)共 2,916 条，覆盖起始和结束两个位置及两个入瞳假设。另查 [视觉测试](Vision.json)、[模拟相机](CameraEmu.json)、[主控联调](HostLoop.json) 和 [Blender 回读](Blender.json)。每种载板都有正常送达、空框禁止启动和送达时空框拒收三种仿真。日志中的 failed 对应故意模拟的空框送达。

## 复建

~~~sh
python -m engineering.b99_issue
python -m engineering.b99_checks
python -m engineering.b99_sight
python -m engineering.b99_motion
python -m engineering.b99_targets
python -m blender.b99_prepare
~~~

按 [Blender 说明](../../blender/#r1-与-b99) 生成渲染样本。再执行以下命令。先将实测资料另存，交付目录仅保存可复算的模拟和空白模板。

~~~sh
python -m engineering.b99_vision
python -m engineering.pylon_test
python -m engineering.site_test
python -m firmware.tests.session
python -m engineering.b99_book
~~~

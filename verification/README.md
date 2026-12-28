# A350 · 计算与验证的范围

## 六轴分接与动作回放

[Drive 装配](../assembly/Drive/)的 STEP 读回按 17 组核对 2,054 个实体，另查 [55 条线的 1,485 对关系](../assembly/Drive/Pairs.csv)和[参考交接](../assembly/Drive/Joins.csv)。按 `python -m unittest engineering.drive_test` 核对当前版本。Blender 另在 [100 Hz 轨迹](../assembly/Drive/Playback.csv)和[重新打开的 2,725 帧](../assembly/Drive/Blender.json)上检查还原偏差。这些数据不含载荷实测和疲劳寿命。

## 基准 Q1-C 与光学架 E

| 记录 | 核对内容 | 使用边界 |
|---|---|---|
| [细化整站](../assembly/Routing/Readback.json) · [局部分接](../wiring/Taps/Y11/) · [时序](../blender/A350-Y11-Checks.json) | 11 组 2,002 个实体。底座 265 对线间、5,494 对线和刚件、P1 入口 200 对检查、六组动作 78,702 帧。装配动画另查 395 帧 | Y11 的封护为外形上限。材料、压接、绝缘、止移、耐弯和动态待实测。其余支路仍有包络 |
| [主线 STEP](../wiring/Wrist/StrandCheck.json) · [刚件](../wiring/Wrist/StrandShell.json) · [重开](../blender/A350-Strands-Checks.json) | 22 个实体，231 对线间距离，11,264 对刚件比较，7,616 个节点 | 上提 32 mm 的参考姿态。两个同路 CAN 端面按交接处理。无真实分接件、支线引出及包覆压缩 |
| [整站 STEP](../assembly/Q1C/Assembly.json) · [Blender](../blender/A350-Q1C-Checks.json) | 九组 1,967 个实体，512 个台上变换，30 处中心线交接，10,897 个关节样本 | M01 只画轴向基准，实体数含包络和管线。实物接口未确认 |
| [线束](../wiring/Wrist/Domain.json) · [固定分线](../wiring/Wrist/FanShape.csv) | 五条内圈轨迹合计 71,481 点，486 组合下 14 个 P3 拦截。CLI 核对 10 条静态曲线和 209 个成形点 | 采样不含疲劳、磨损、拉拽。P5 扫过区和线间距离取离线表 |
| [P0–P5 主束](../wiring/Wrist/SpanSpace.json) · [试装验线](../wiring/Wrist/#从穿台到夹口的整束样线) | 六条轨迹逐帧提取姿态，主束内及交接处 1,680 组空间线距。27 项表和 15 项表分别拒绝 77、35 个反例 | 线序、外径、弯形及横截面假设须成立。三通只取投影。实测样束尚缺 |
| [视线](Q1Sight.json) | 带完整原始外廓占位的 10 种配置，在观察位检查取件、送达、空槽，各两个入瞳，共 39,852 条射线 | 仅标记与白边，实际焦距、眩光、对焦和灰尘另查 |
| [图像](Q1Vision.json) · [独立验收流程](SiteImages.json) | 4 类图像，24 组错误工装，C6 18 幅外观挑战，其中 5 幅盒内少装仍可能通过。B99、C6 两版各测 19 类异常 | 亮度扰动来自合成图。实机需要标定、参考、独立量具和重新示教 |
| [主机与固件](Q1Host.json) | 虚拟驱动器以及串口报文。4 个正常循环，4 个入料异常的使能数为零，4 个出料异常返回失败 | 支撑确认由测试程序模拟。未接相机、控制板、电机或安全回路 |
| [满载与偏心](../mechanical/C6/Loads/Limits.json) · [四件弹性计算](../mechanical/C6/Elastic.json) | 55 个工况，最紧为外圈起提的 J2。工装分别核刚度与网格收敛 | 热、冲击、转子惯量、真实夹紧与断电防坠待测 |

## 基础版与分项记录

本目录记录 P1 名义几何和指定循环的数值检查。更改材料、孔位、轴距、工具、速度或目标位置后须重新运行。表中 kg、mm、N、N·m、度均采用表头所列单位。

| 记录 | 检查内容 | 未覆盖的项目 |
|---|---|---|
| [回读](../mechanical/StepReadback.csv) | STEP 导出后逐件读回，检查实体数、拓扑和体积 | 实际加工误差、装配基准 |
| [关节接口](ActuatorFits.csv) | 原厂四种 STEP 在六轴两侧与相应连接板、螺钉做 97 组实体求交，含配合侧插头包络，文件版本和 Git blob 一并记录 | 插拔过程、内部插针、螺纹有效长度和深孔钻尖 |
| [关键位姿](SolidPoses.csv) | 在初始状态与 73 个动作段的精确终点，以 0.001 mm³ 为报告阈值检查三维实体体积相交，初始全对，之后跳过同一刚体内固定关系。每次另查螺钉和接收孔 | 配合公差、螺钉工具路径、外购件简化处 |
| [装配工具](../assembly/) · [装入路径](../assembly/Approach.csv) | 拆分工序核对螺钉、批头和 106 组刚体装入终程。详见工序说明 | 制造偏差、作业人员空间、真实插拔力 |
| [控制器时间表](ProductionPaths.json) | T1、T2、双工具、带修正量双工具共四组。按控制核 2 倍时长版本重建，10 ms 采样 60,584 次，三角面窄相位 934,916 次。未列异常接触 | 到位等待、停机后下坠、现场定位误差与机械漂移 |
| [运动扫描](sweep.json) | FCL 在每一轨迹采样点检查三角面相交。列出发生接触的特许零件对，其他接触单列 | 跨采样点连续碰撞、包容体、跟踪误差和软管 |
| [随臂线束](Dress.csv) · [布线扫描](Dress.json) | 29 路，活动外廓与刚性模型每 10 ms 求交。分支间每 100 ms 以不大于 2 mm 的点距扫描，忽略已定义的汇入区 | 轨迹外、管线弹性、重力、摩擦、允许公差、寿命 |
| [分组质量](Mass.csv) · [附件质量](HarnessMass.csv) | 质量、组坐标重心和惯量，含工具预留和偏心假设 | 实物称重、整条拖链牵拉 |
| [关节受力](Forces.csv) · [时间序列](CycleLoads.csv) | 刚体重力和惯性，含一个完整双工具动作。J1 处弯矩由底座支承设计承担。1.4 倍为方案筛选系数 | 驱动热降额、齿隙、齿轮效率、转子反射惯量、刹车和异常碰撞 |
| [真实支承截面](Supports.csv) | 关节原点的弯矩移到支承位置，计算交叉滚子轴承静等效载荷 | 轴承寿命、预紧、轴端允许载荷及底板挠度 |
| [边界位姿](Edge350.csv) | 在半径 350 mm、工具垂直时求两种腕高下的静力 | 不推断整圆均可工作，也不将边界点计入已扫描循环 |

### 关节筛选与实际载具

下面的关节筛选工况按 T1 附加 300 g，沿托片 X 方向偏置 24 mm。连提手、小件盒和紧固件合计约 409.33 g。此假设把总重心推到 X = 18.863 mm，超出钩指支承面，**只用来考察关节力矩，禁止作为装载指示**。T2 连试片 60 g。另计随臂线束、气路和传感器。电机、快换等外购件的重心和惯量用简化几何近似。装机前按来料称重和重心复算。

| 轴 | 循环刚体峰值 N·m | 循环均方根 N·m | 参考额定值 ÷ 峰值 ÷ 1.4 | 350 mm、T1 取件高度的静力矩 N·m |
|---|---:|---:|---:|---:|
| J2 | 9.574 | 7.633 | 1.492 | 13.332 |
| J3 | 6.245 | 4.943 | 1.258 | 6.198 |

半径 350 mm、腕高 304 时，肩轴静力乘 1.4 已到 18.67 N·m。在确认电流、温升、驱动保持、机械防坠和实际挠度前，边界点只用于设计校核。当前布线和实体扫描针对 [完整名义轨迹](../simulation/data/cycle.csv)，没有覆盖任意示教动作。

J4 运动学原点的弯矩峰值为 5.538 N·m，RU42 实际支承中面处为 1.930 N·m。按 [THK 静等效载荷公式](https://www.thk.com/eu/en/products/cross_roller_ring/cross_roller_ring/selection/0002/)，采用各采样时刻的 Fr + 2000 M / dp + 0.44 |Fa|，M 用 N·m，dp 用 mm。RU85、RU42 的计算峰值为 253.2 和 124.5 N。[RU 参数](https://www.thk.com/jp/en/products/cross_roller_ring/cross_roller_ring/ru/ru/) 中的静额定载荷只用于轴承筛选。结构局部刚度、滑块换向冲击和电机允许弯矩须各自确认。

### R1 与板框

| 记录 | 计算范围 |
|---|---|
| [R1 关节计算](../mechanical/Grip/Loads/) · [输入与输出功](../mechanical/Grip/Loads/Energy.csv) | 9 种配平与板件配置，4 条轨迹，含两片 0.35 mm 实配片。J2、J3 最大刚体力矩 9.619、6.294 N·m，见该目录的边界和工况说明 |
| [四边余量](Seat.csv) · [实体交叠对照](SeatBRep.csv) · [边界与拒绝用例](Seat.json) | 三种圆角槽的进出料分别计算。74 次实体求交对照，覆盖四边、角度和实际相交样例。10 个异常输入或越界用例。见[使用方法](../vision/#定位槽四边间隙) |
| [R1 行程](../mechanical/Grip/Travel.json) · [配合](../mechanical/Grip/Fit.json) | 把两指全程扫过空间合成保守长方体，检查外部实体和 29 路管线。P02、PB3、滑指与夹爪本体另行检查 |
| [压力中心](../mechanical/Grip/Pressure.csv) · [摘要](../mechanical/Grip/Support.json) | 对 9 种质量分布、4 条含 T1 的轨迹、每种 9 个相对姿态计算四点载荷。三级工装总重约 402.554 g。X、Y 压力中心最大绝对值为 1.219、0.637 mm。未测真实摩擦和接触刚度 |
| [七种配平工装](../mechanical/Options/Motion.json) · [两种载板](../mechanical/B99/Motion.json) | 分别覆盖 60,584 个控制器状态与 10,897 个名义动画状态。七种工装取共同外包。两种 PCB 取元件包络并集，垫圈按较大的 Ø7 外廓。单件配合另取实际配置 |
| [板面识别](../mechanical/B99/Vision.json) · [采集边界](SiteImages.json) | 两组带几何和板面外观的渲染图，检查正确板面、空框、其他标签与错误纹理。另检重复输入、错误工位、元数据变化和帧不足 |
| [虚拟六轴联调](../mechanical/B99/HostLoop.json) | 每板型各一次送达、一次启动前空框和一次送达空框。故障样例应出现 rejected before enable 和 failed。两次启动前拒绝的使能数为 0 |

此前的 462 件装配与原始动画作为换装前对照，肩缘处理以当前单件及 [R1 局部图](../mechanical/Grip/A350-Grip.pdf#page=3) 为准。实际配平、参考样板质量、夹具误差、站点保护以及不同速度下的完整轨迹都需另验。

### 复算

~~~sh
python -m engineering.assembly
python -m engineering.check_poses
python -m engineering.sweep
python -m engineering.arm_loom
python -m engineering.dress_test
python -m engineering.dynamics
python -m engineering.balance_load
python -m engineering.reactions
python -m engineering.seat_test
python -m engineering.signal_check
python -m engineering.vendor_fit /path/to/vendor_step
~~~

最后一项只读本机的 [原厂资料](https://github.com/RobStride/Product_Information/tree/500f0ff470bcde4050efdabd37adabc5b977c3c9/Product%20Literature/CAN2.0)。按 [脚本](../engineering/vendor_fit.py) 的 FILES 列表放置四个原始 STP，可简命名为 RS00.stp、RS03.stp、RS06.stp 和 RS05.stp，程序会先比较文件标识。

### 现场电源与气路

- [BranchPower.csv](BranchPower.csv) 按六条 48 V 动力支路各自的毛坯长度和分配电流估算含来回的电压损失。不含触点和启动电流。
- [Utilities.json](Utilities.json) 包含再生功率积分、初选耗能阈值和静态放电估算、24 V 线圈负载、气管容积。放电时间不作检修依据。用 `python -m engineering.utilities` 可重算。
- [接点通断](../wiring/Station/ContactTest.csv) 按理想无源网络对照 34 组期望值，不能替代实物测量。用 `python -m engineering.installation` 可重建。

### 控制与感知

[Controller.json](Controller.json) 是 C 控制核驱动六个虚拟关节的测试，包括从机量程、位置跟随、站点信号、错位、真空、允许条件和失联。主机识别和串口往返见 [HostLoop.json](HostLoop.json)。[Cortex.json](Cortex.json) 基于编译后的镜像，核对软硬件接口调用，时钟由测试夹具模拟。

[Vision.json](Vision.json) 用已知坐标、棋盘格、轻度畸变和灰度噪声检查标定与取放估计。[CameraEmu.json](CameraEmu.json) 检查 pypylon 图像传输。[Sight.json](Sight.json) 从观察位投出 1,296 条名义视线，覆盖图案和实际圆角白边，排除镜头内部。检查不代表标记在真实材料上可读、视野无暗角或实物精度达标。

~~~sh
python -m firmware.tests.run
python -m firmware.tests.cortex
python -m firmware.tests.session
python -m engineering.targets
python -m engineering.optical_test
python -m engineering.pylon_test
python -m blender.prepare arm
python -m engineering.sight
~~~

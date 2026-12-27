# A350 · 计算与验证的范围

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

### 当前载荷

T1 假定净载荷 300 g，质心沿托片 X 方向偏置 24 mm。连提手、小件盒和紧固件，合计约 409.33 g。T2 连试片 60 g。另计随臂线束、气路和传感器。电机、快换等外购件的重心和惯量用简化几何近似。装机前按来料称重和重心复算。

| 轴 | 循环刚体峰值 N·m | 循环均方根 N·m | 参考额定值 ÷ 峰值 ÷ 1.4 | 350 mm、T1 取件高度的静力矩 N·m |
|---|---:|---:|---:|---:|
| J2 | 9.574 | 7.633 | 1.492 | 13.332 |
| J3 | 6.245 | 4.943 | 1.258 | 6.198 |

半径 350 mm、腕高 304 时，肩轴静力乘 1.4 已到 18.67 N·m。在确认电流、温升、驱动保持、机械防坠和实际挠度前，边界点只用于设计校核。当前布线和实体扫描针对 [完整名义轨迹](../simulation/data/cycle.csv)，没有覆盖任意示教动作。

J4 运动学原点的弯矩峰值为 5.538 N·m，RU42 实际支承中面处为 1.930 N·m。按 [THK 静等效载荷公式](https://www.thk.com/eu/en/products/cross_roller_ring/cross_roller_ring/selection/0002/)，采用各采样时刻的 Fr + 2000 M / dp + 0.44 |Fa|，M 用 N·m，dp 用 mm。RU85、RU42 的计算峰值为 253.2 和 124.5 N。[RU 参数](https://www.thk.com/jp/en/products/cross_roller_ring/cross_roller_ring/ru/ru/) 中的静额定载荷只用于轴承筛选。结构局部刚度、滑块换向冲击和电机允许弯矩须各自确认。

### 复算

~~~sh
python -m engineering.assembly
python -m engineering.check_poses
python -m engineering.sweep
python -m engineering.arm_loom
python -m engineering.dress_test
python -m engineering.dynamics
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

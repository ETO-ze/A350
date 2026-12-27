# A350 · 计算与验证的范围

本目录记录 P1 名义几何和指定循环的数值检查。更改材料、孔位、轴距、工具、速度或目标位置后须重新运行。表中 kg、mm、N、N·m、度均采用表头所列单位。

| 记录 | 检查内容 | 未覆盖的项目 |
|---|---|---|
| [回读](../mechanical/StepReadback.csv) | STEP 导出后逐件读回，检查实体数、拓扑和体积 | 实际加工误差、装配基准 |
| [关节接口](ActuatorFits.csv) | 原厂四种 STEP 在六轴两侧与相应连接板、螺钉做 82 组实体求交，文件版本和 Git blob 一并记录 | 线束、插头活动空间、螺纹有效长度和深孔钻尖 |
| [关键位姿](SolidPoses.csv) | 在初始状态与 73 个动作段的精确终点，以 0.001 mm³ 为报告阈值检查三维实体体积相交，初始全对，之后跳过同一刚体内固定关系。每次另查螺钉和接收孔 | 配合公差、螺钉工具路径、外购件简化处 |
| [运动扫描](sweep.json) | FCL 在每一轨迹采样点检查三角面相交。列出发生接触的特许零件对，其他接触单列 | 跨采样点连续碰撞、包容体、跟踪误差和软管 |
| [分组质量](Mass.csv) | 质量、组坐标重心和惯量，含工具预留和偏心假设 | 实物称重、整条拖链牵拉 |
| [关节受力](Forces.csv) · [时间序列](CycleLoads.csv) | 刚体重力和惯性，含一个完整双工具动作。J1 处弯矩由底座支承设计承担。1.4 倍为方案筛选系数 | 驱动热降额、齿隙、齿轮效率、转子反射惯量、刹车和异常碰撞 |
| [边界位姿](Edge350.csv) | 在半径 350 mm、工具垂直时求两种腕高下的静力 | 不推断整圆均可工作，也不将边界点计入已扫描循环 |

T1 假定净载荷 300 g，另有托片与提手约 87.6 g。常规动作下 J2、J3 刚体峰值约 6.77、4.31 N·m。半径 350 mm 的 T1 取件高度下 J2 静力约 9.53 N·m。J4 的轴向驱动扭矩较低，但外部弯矩约 3.87 N·m，应向厂商核对输出支承的弯矩和寿命。额定扭矩比值不能代替这项校核。

### 复算

~~~sh
python -m engineering.assembly
python -m engineering.check_poses
python -m engineering.sweep
python -m engineering.dynamics
python -m engineering.vendor_fit /path/to/vendor_step
~~~

最后一项只读本机的 [原厂资料](https://github.com/RobStride/Product_Information/tree/500f0ff470bcde4050efdabd37adabc5b977c3c9/Product%20Literature/CAN2.0)。按 [脚本](../engineering/vendor_fit.py) 的 FILES 列表放置四个原始 STP，可简命名为 RS00.stp、RS03.stp、RS06.stp 和 RS05.stp，程序会先比较文件标识。

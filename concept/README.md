# A350 · 六轴视觉分拣工作站
原始方案 01　/　2026-12-27　/　搭配 RoboBridge G4 S2

打开 **A350.html** 可离线检查 9 个姿态、旋转工作站、查看接口和调节载荷。无 WebGL 时使用 views 里的静态图。**A350-Design.pdf** 为五页选型和设计说明。**A350-Station.step** 是取件姿态的毫米制装配包络。后两种格式均可独立打开。

## 设计边界

- 目标为 350 mm 工作半径、300 g 净载，托片计入搬运质量，快换和工具另按 280 g 预留。以固定高度和规则摆放的桌面零件为第一批对象。
- 机械轴 J1–J6 与控制板 J1–J6 接口编号属于不同对象。六轴采用外置 CAN 一体关节。S2 首检程序仅监听，不能控制本方案。项目不含可运行的运动控制固件、视觉模型或接线施工图。
- 三维图只表达占位关系、关节分工与对接位置。部分电机外壳、安装座和内部零件使用相交的实心体示意。不能用模型体积计算质量或把它交付加工。底座的回转支承、限位、快换锁栓、电气与气路接合、制动及互锁均需出详细图纸并试验。
- 9 个离散姿态已做移动几何体与主要固定工位的静态交叠筛查，排除基座联接区，忽略不超过 0.05 mm³ 的数值残差。未折算装配误差与电缆，也未作运动碰撞保证。8,902 次姿态抽样仅检验竖直工具、设定角度范围和数值反算。不能将任何姿态 CSV 直接导入设备。
- 选型价格与规格来源见 References.md。Budget.csv 含暂估区间；Loads.csv 为静力矩明细；geometry.json 和 poses.csv 记录抽样、约定零位和示意点。现有 S2 与电脑的成本另计。
- 物理样机应从受约束的单关节试验、快换台架和视觉标定分别开始。带载前需验证防坠、急停、再生能量处理、失压掉件保护和围挡。设计目标尚未实测。

## 修改模型

建议复制 source 目录作为独立工作副本。Python 3.11 或更新版本配合 NumPy 可运行 arm.py 生成几何数据和姿态表。step.py 和 clear.py 另需 cadquery-ocp 或 cadquery-ocp-novtk 7.9.3.1.1。先运行 arm.py 再导出 STEP。参数变化后，控制器、夹具、工具架、说明和验算范围均应同步调整。

浏览器源代码为 view.js、front.html、detail.html 与 pack.py。准备 Three.js 0.187.0 的 package/build 目录和 esbuild 0.28.2。依次执行以下命令，输出到副本所在目录的上一级。views 是示例静态图，修改布局后需要重新生成。

~~~sh
python arm.py
python step.py
python clear.py
python data.py
esbuild view.js --bundle --platform=browser --target=es2020 --minify --outfile=view.min.js
python pack.py
~~~

三维展示使用 Three.js，许可见 Three-LICENSE.txt。方案与程序为本地独立设计，不含 Dummy 原项目模型、固件、上位机或厂商模型。

# A350 技术栈与复现路径

A350 是面向桌面分拣的六轴机械臂。当前工程基线为 **C6 托具、Q26.1 版工作站**。上方相机定位载具，T1 钩指托起六槽盒，换上 T2 双吸盘后可搬运轻薄试片。T1 的设计目标为净载 300 g，连盒约 402.3 g，T2 的目标为 60 g 试片。350 mm 指腕部竖直且高度可达时的水平目标距离。主方案为 Drive，S48 气弹簧助力方案另有支承、限位和验证要求。

> **当前结论为 HOLD，整机尚未放行。** [离线验证报告](../verification/Final/A350-Q26-Verification.pdf)记录了模型和程序的结果。[台架记录包](../verification/Final/Records/BenchKit.zip)列出 21 项实测任务，归档时完成 0 项。请先看[验证结论与未决问题](../verification/Final/README.md)。

## 五分钟检查下载内容

在仓库根目录运行下列命令。四条命令都只用 Python 标准库，`-B` 关闭字节码写入，`-S` 跳过第三方包初始化。示例使用 Windows 的 `py`，其他系统可换成 `python3`。这些命令不连接设备。

```powershell
py -B -S -m a350.workshop wire YT1.J2.2
py -B -S -m a350.workshop q26 joined --demo --json
py -B -S -m engineering.final_verify
py -B -S -m engineering.final_verify --require-release
```

| 命令 | 应如何读结果 |
| --- | --- |
| `wire` | 按端子查找信号与对端，配合[线束图](../mechanical/Interface/Q26/Build/A350-Q26-Wires.pdf)核对。 |
| `joined --demo` | 用演示数据查看装配阶段的判定结构。演示结果不能填写到实测记录。 |
| `final_verify` | 对照[文件清单](../verification/Final/Files.csv)核验归档及判定逻辑。退出码 0 表示这项检查通过，1 表示有异常，需检查缺件或内容变化。 |
| `--require-release` | 额外要求整机放行。当前归档应返回 2，代表 HOLD。 |

详细用法见[离线工作台](../mechanical/Interface/Q26/Offline.md)。如需重新计算轨迹、接触或应力，请在独立副本中按照[完整复算顺序](../verification/Final/Methods.md)操作，保留原始结果用于逐项比对。

## 分包下载与重建

[Q26.1 下载页](https://github.com/ETO-ze/A350/releases/tag/q26.1-verification-01)按用途拆分。下载后先按 `SHA256SUMS.txt` 核对相应文件。只想读验证结果，可直接打开[九页报告](../verification/Final/A350-Q26-Verification.pdf)。全部工程源文件请按同一标签检出，避免混用不同日期的图纸与清单。

| 文件 | 适用场景 |
| --- | --- |
| `A350-Q26-Field.zip` | 便携查线、备料和量测准备，解压后打开 `00-Start.md`，用 `python -B -S check_files.py` 核验。 |
| `A350-Q26-Workbench.zip` | 含九个细分包、归档校验脚本及其输入。在解压出的工作包目录可运行上面的四条命令。动画和部分历史资料请从完整仓库查取。 |
| `BenchKit.zip` | 空白台架记录与索引。另建副本填写，保留原始模板。 |

如需从相同提交重建便携包和工作包，先在 Git 工作副本中准备 Python、NumPy 和带 ArUco 的 OpenCV。将以下九个原始压缩包放到 `build/release/Q26/` 下对应子目录，保留文件名和压缩格式。已解压 Workbench 时，可从中直接复制这四个目录。

| 子目录 | 所需文件（均以 `A350-Q26-` 开头） |
| --- | --- |
| `Shop/` | `Drive-Shop.zip`、`S48-Shop.zip`、`Tools-Shop.zip` |
| `Picking/` | `First-Stock.zip`、`Drive-Stock.zip`、`S48-Stock.zip`、`Tools-Stock.zip` |
| `RFQ/` | `RFQ.zip` |
| `First/` | `B02.zip` |

在仓库根目录运行 `python -B package_q26.py`。[打包脚本](../package_q26.py)先检查物料依据、原始包与验证清单，再调用[原打包程序](../engineering/q26_release.py)生成并重新解压两份文件。结果在 `build/release/Q26/Public/`，含 SHA-256 和离线测试摘要。用相同原件检验内容，压缩库版本差异可能影响整个 ZIP 的哈希。

## 从识别到执行

| 环节 | 技术与职责 | 入口 |
| --- | --- | --- |
| 上位机与运动学 | Python CLI 管理作业、几何参数、示教点和动作约束。运动学接口以 mm、度表达位置和角度。 | [CLI](../a350/__main__.py) · [参数](../a350/spec.py) · [运动学](../a350/kinematics.py) · [示教](../a350/teaching.py) · [作业约束](../a350/recipe.py) |
| 视觉定位 | NumPy、OpenCV 与 `cv2.aruco` 识别 `DICT_4X4_50` 标记，通过 `solvePnP` 和标记所在高度求载具位姿。流程依赖已知载具与标记，不能通过盖板标记判断盒内物料。 | [定位实现](../a350/vision.py) · [视觉说明](../vision/README.md) · [C6 合成样本](../vision/E/C6/) · [独立验收样本表](../vision/Holdout.template.csv) |
| 实机接口（可选） | 相机接入依赖 Basler pypylon，串口依赖 pySerial。J7 使用 3.3 V 串口、115200 8N1。协议 v1 为 40 字节命令和 72 字节状态，另有 v2 只读跟踪帧。 | [相机](../a350/camera.py) · [串口](../a350/transport.py) · [联机入口](../a350/live.py) · [协议](../firmware/Protocol.md) · [跟踪](../firmware/Trace.md) |
| 实时控制 | STM32G474VET6 裸机 C。10 ms 控制周期，执行由 CSV 生成的动作序列，检查反馈与互锁，经两路经典 CAN（各 1 Mbit/s）连接六个智能关节。 | [板级驱动](../firmware/board.c) · [控制状态](../firmware/control.c) · [动作逻辑](../firmware/robot.c) · [CAN](../firmware/drive.c) · [配方](../firmware/Recipe.csv) |

安装带 ArUco 的 OpenCV 和 NumPy 后，可用 `py -B -m a350 demo --fixture C6` 查看离线示例。联机前仍需独立实拍样本、相机标定与现场参数。[固件说明](../firmware/README.md)区分只读、跟踪和现场构建。[站点空模板](../firmware/Site.blank.json)不含有效标定，仿真构建不能直接部署。

## 电路、结构与采购

- **嘉立创 EDA 专业版**。打开 [S2 六层主控](../hardware/S2/RoboBridge-G4-S2.eprj3)、[FIO1 现场接口](../hardware/FIO/A350-FIO1.eprj3)、[YT1 工具转接](../hardware/YT1/A350-YT1.eprj3)。S2 为 99 × 99 mm、目标板厚 1.6 mm、双面装配，保留通用脉冲轴和 RS-485 接口。FIO1 提供 8 路 24 V 输入、4 路低边输出。YT1 接入 T1 的两路 PNP 开关与工具识别。T2 采用双吸盘。[板卡目录](../hardware/README.md)按板区分装配、文档和制板资料。
- **机械建模**。Python 经 OCP 调用 Open CASCADE 生成实体，以 STEP 交换三维几何，以 DXF 交换平面轮廓。[几何内核](../engineering/geometry.py)和[整站生成器](../engineering/q26_station.py)对应[Q26 接口与布局](../mechanical/Interface/Q26/README.md)。[整站 STEP](../mechanical/Interface/Q26/Station/)用于检查空间关系。单件试制以各自图纸及修订为准，例如 [B02 图纸](../fabrication/Q26/B02/A350-Q26-B02.pdf)与 [B02 实体](../mechanical/STEP/B02.step)。
- **版本与清单**。[Drive 与 S48 选型说明](../mechanical/Assist/README.md)和[采购工作簿](../procurement/Q26/A350-Q26.xlsx)应按同一方案阅读，勿合并两套用量。定制接口的[询价资料](../mechanical/Interface/Q26/RFQ/)仍需供应商确认。
- **资料生成**。[采购源数据](../engineering/q26_supply.py)经 [XlsxWriter 脚本](../engineering/q26_xlsx.py)形成工作簿。[PyMuPDF 脚本](../engineering/q26_book.py)整合[试制图册](../mechanical/Interface/Q26/A350-Q26.pdf)，[ReportLab 脚本](../engineering/final_report.py)生成验证报告。

## 验证链与依赖

下表按任务列依赖。版本来自[归档环境记录](../verification/Final/Regression/Summary.json)和[方法说明](../verification/Final/Methods.md)，仅表示复算时使用的组合。离线查线与归档校验无需安装整套工具。

| 环节 | 工具与可复核证据 |
| --- | --- |
| 固件 | [构建脚本](../firmware/build.py)使用 Arm GNU 工具链（`arm-none-eabi-gcc`、`objcopy`、`size`）。主机测试用 C 编译器或 Zig。[虚拟节点](../firmware/tests/plant.py)模拟反馈，[Cortex-M 测试](../firmware/tests/cortex.py)使用 Unicorn 与 pyelftools 检查目标程序。 |
| PCB | [原生检查](../engineering/final_native.js)依赖嘉立创专业版编辑器中的工程副本和板 ID，不能单独用 Node.js 运行。[铜层复核](../engineering/final_copper.py)独立比对 Gerber、钻孔和 IPC-D-356 网表。见[原生记录](../verification/Final/Electrical/Native.json)与[铜层结果](../verification/Final/Electrical/Copper.json)。 |
| 干涉与轨迹 | OCP、python-fcl、trimesh 支持几何与碰撞检查。[运动检查](../engineering/q26_motion.py)与[冻结输入](../verification/Final/Inputs/)可追溯姿态和测试条件。 |
| 动力学与接触 | Python 3.14.2、NumPy 2.5.5、SciPy 1.17.1、MuJoCo 4.2.0。由[建模脚本](../engineering/final_model.py)生成 [MJCF](../verification/Final/MJCF/)，分别计算[逆动力学](../engineering/final_inverse.py)、[前向响应](../engineering/final_forward.py)、[移载接触](../engineering/final_transfer.py)与[落放](../engineering/final_landing.py)。 |
| 结构 | [网格划分](../engineering/c6_mesh.py)使用 Gmsh 4.15.2，[结构求解](../engineering/c6_structure.py)使用稀疏求解器 QDLDL。查看[有限元算例](../engineering/final_fem.py)中的载荷和边界条件。 |
| 回归 | [独立复算脚本](../engineering/final_repeat.py)在副本中重算并比对数值结果。对照[复算表](../verification/Final/Regression/Independent.csv)和[诊断清单](../verification/Final/Regression/Diagnostics.csv)阅读，原检查中有 5 项返回非零，需保留诊断结论。 |

## Blender 场景与主片

[Blender 5.0 场景说明](../blender/Lab.md)记录 S48 方案的展示过程。[渲染脚本](../blender/night_render.py)使用 Blender 内置 `bpy` 与 Cycles，[成片脚本](../engineering/night_movie.py)使用 Python、NumPy、SciPy、OpenCV 和外部 FFmpeg、ffprobe。[镜头帧表](../simulation/data/Lab.csv)将 25 fps 画面关联到 [100 Hz 轨迹](../simulation/data/cycle.csv)。画面用于讲解动作，实物间隙、急停、失压和载具落放仍须按台架记录逐项实测。

大型历史场景 [A350-Stages.blend](https://github.com/ETO-ze/A350/releases/download/drive-assembly-01/A350-Stages.blend) 单独存放于早期装配版本。当前主片使用 [A350-Lab.blend](../blender/A350-Lab.blend)，详见[成片与字幕](../blender/Lab.md)。

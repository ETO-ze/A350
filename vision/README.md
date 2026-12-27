# A350 P1 · 视觉分拣与示教

[四页 1∶1 标贴及工装](A350-Targets.pdf) · [标定独立检查表](Holdout.template.csv) · [示例照片](example/) · [识别计算](../a350/vision.py) · [命令行](../a350/__main__.py)

P1 识别两类标准载具。左侧 T1 按标记位置和角度算出托片提手中心，右侧 T2 求平整试片中心和两只吸盘方向。空槽底有另一套 ID。示教时把基准件摆到实际放置目标，软件记录两处位置。每次重放都重新测来料，自动选择 T1、T2 或先 T1 再 T2。适用范围是固定料槽、已知工件和固定工具。没有训练任意散件分类器，也没有在带电状态拖动关节的手引导功能。

## 从离线演示开始

在仓库根目录执行，以下命令只读本地文件。使用 Python 3.14、NumPy、OpenCV 4.13 的 aruco 模块。使用专用虚拟环境，一种 OpenCV Python 发行包即可。

~~~sh
python -m a350 demo
python -m a350 inspect vision/example/Synthetic.json vision/example/Input.png
python -m a350 teach vision/example/Synthetic.json vision/example/Output.png --save build/demo/Targets.json
python -m a350 replay vision/example/Synthetic.json build/demo/Targets.json vision/example/Input.png --scale 2 --out build/replay
python -m a350 inspect vision/example/Synthetic.json vision/example/Output.png --after 3
~~~

`build/replay` 生成取放偏差、关节角、动作段、速度和加速度。轨迹保留开头 0.95 秒的静止曝光示意。实机拍照由状态机独立计时，另有到位等待。空槽时返回 empty，不生成运动。演示标定带有 synthetic 标志，现场执行入口会拒绝。

## 相机和安装

- 机型选 [Basler acA2440-35uc](https://docs.baslerweb.com/aca2440-35uc)，USB 3.0，3.45 µm 像素，保持默认 2448 × 2048 成像区，禁止软件缩放、裁剪及翻转。相机与灯的 V1、V2 线缆分开固定，灯控见 [配电](../wiring/Station/)。头部运动时不作定位。
- 镜头改为 [C23-1228-16M，12 mm](https://docs.baslerweb.com/c23-1228-16m)。原先 16 mm 的覆盖不足以给两个出料槽留出边界。装配图按 Ø39.2、伸出 39 包络。按原厂图螺纹侧伸入 7.6 mm，C 口允许 10.8 mm，须校对 [相机口型和伸入限制](https://docs.baslerweb.com/maximum-allowed-lens-intrusion)。不混用 CS 口。装好后确认锁紧螺钉、对焦环和线缆净空。
- 机身安装法兰中心为 (0, 230, 755)。实际投影中心由内外参求解。用四角 W02 与四个空槽检查画面，尤其是左侧出料时 P01 的标记。全部目标黑框离图像边界至少 26 px。实际视野与焦距、对焦及安装角有关。先正确对准，再锁紧安装板、镜头与曝光。
- 基于 [OpenCV 标记检测](https://docs.opencv.org/4.x/d5/dae/tutorial_aruco_detection.html) 和 [相机标定与三维重建](https://docs.opencv.org/4.x/d9/d0c/group__calib3d.html)。按 16 个已知角点解台面位姿，再把去畸变的射线与各图案高度相交。忽略高度会让靠边工件产生毫米级视差。每个标记还检查方形拟合、身份唯一性、位置、方向和多帧稳定性。

| ID | 贴装位置 | 黑框 / mm | 表面高度 Z / mm |
|---|---|---:|---:|
| 1、2、3、4 | W02 依次左前、右前、右后、左后。X 为 ±130，Y 为 140 或 320 | 24 | 0.20 |
| 11 | P01，距提手中心 X −24、Y 0 | 12 | 18 |
| 12 | P03，距双吸盘中点 X 0、Y +15 | 12 | 26 |
| 31、32 | 两个进料槽 W03 | 12 | 12.95、24.35 |
| 21、22 | 两个出料槽 W03 | 12 | 12.95、24.35 |

所有图案朝向一致。W02、W03 含胶 0.20。W03 的 16 mm 标贴为 R1.8 圆角，沉台 17 mm、R2，深 0.25。出料槽标签必须在取料前同时可见。只缺工件的图案而看不到槽底，或工件和槽底同时可见，都不会下发动作。标记无法证明整个料槽没有异物，装载前需独立检查。

## 现场标定与示教

所有现场图像、设备编号和配置放在未纳入版本管理的 build 目录。用 [Basler pypylon](https://github.com/basler/pypylon) 26.11 和 pylon 运行时采图。相机在独立供电的工位灯下固定好，使用默认 ROI、连续采集、关闭自动增益与自动曝光。板卡控制灯以外的调试照明需按实际照度验证。先隔离关节和气源，保持相机、工装和机械臂的固定位置。

1. 打印并量取 [标定工装](A350-Targets.pdf) 的标尺，确认 14 × 10 格棋盘的 X、Y 节距，标称 18 mm。纸面平放压紧在刚性平板，不能卷曲。13 × 9 是内角点数量。
2. 在不同方位、倾斜和距离拍至少 15 张棋盘图，覆盖四角。每个视角使用新的采集目录。空槽基准另拍至少 3 张，必须看清 4 个台面标记及 4 个空槽。各目录必须保留同机生成的 Camera.json。每次固定棋盘姿态再拍摄，避免运动模糊。
3. 用独立量具分别确定两个载具在四个位置的 X、Y、偏角。按 [模板](Holdout.template.csv) 每个位置重摆至少三次，记录相对路径和测量值。旋转从 +X 向 −Y 为正。参考坐标统一从 W01 基准量，不能抄视觉输出。允许的平面误差为 0.16 mm，角误差 0.22°，这是软件进入门槛。还要把夹具、关节、载荷和镜头漂移纳入总误差。
4. 两个基准件放到各自出料位，进料槽清空。拍至少三张后 teach 保存。更换镜头、移动相机、工装或重做标定后重新示教。执行前清空两个出料槽，再在输入区检查已知试件。该程序不会用上次的来料姿态直接启动。

示例中 SERIAL 是相机序列号。第一条按不同视角重复，更改目录名。校准命令的 checker 选项接收一个或多个目录。PowerShell 中可将目录列表作为数组传入。

~~~powershell
python -m a350 capture SERIAL build/checkers/p01 --frames 1
python -m a350 capture SERIAL build/empty --frames 5
$views = (Get-ChildItem -Directory -LiteralPath build/checkers).FullName
python -m a350 calibrate --checker $views --empty build/empty --pitch 18 --save build/cal.json
python -m a350 holdout build/cal.json build/Holdout.csv --save build/verified.json
python -m a350 capture SERIAL build/placed --frames 5
python -m a350 teach build/verified.json build/placed --save build/teach.json
python -m a350 capture SERIAL build/incoming --frames 5
python -m a350 replay build/verified.json build/teach.json build/incoming --scale 2 --out build/dry-run
~~~

## 现场运行入口

仅适用于完成防护、单轴、耦合器和空载验证的工位。参见 [固件说明](../firmware/) 与 [独立防护边界](../wiring/Station/)。J7 用 pyserial 3.5，先执行 `python -m a350 watch COM7 --count 25`。确认板端为单台版、初始位置已经就位、外部防坠及独立停止装置可用。COM7 和 UNIT.json 要替换为现场端口及单台编译生成的同名 JSON。

~~~sh
python -m a350 run COM7 build/verified.json build/teach.json build/controller/unit/UNIT.json --log build/run-001.jsonl --start-one-cycle
~~~

每次创建新的日志，拒绝覆盖。启动只接受一次明确发起。主机向控制器申请拍照，使用新鲜五帧决定动作，保持心跳，回到观察位后再取五帧核验落位。复查结果无论成功或失败，均保持当前位置等待外部承托。**确认独立承托已经可靠承载，且外部防护允许关节卸力，才在终端输入大写 S。** 退出程序、丢失通信或断电可能导致关节失去主动支承，不能用它们当作正常的卸力顺序。

## 数字验证

[合成场景与标定结果](../verification/Vision.json) · [Basler 虚拟相机逐像素回读](../verification/CameraEmu.json) · [视线遮挡](../verification/Sight.json) · [主机到六个模拟驱动的循环](../verification/HostLoop.json)

`python -m engineering.targets` 回读 PDF 的十张标记和 117 个角点。`python -m engineering.optical_test` 用 18 个棋盘视角、已知姿态、镜头畸变和噪声生成测试图与 19 个拒绝案例。`python -m engineering.pylon_test` 仅选 BaslerCamEmu 设备。先运行 `python -m blender.prepare arm` 后运行 `python -m engineering.sight` 从观察位扫描标记和白边，覆盖 462 个实体中除镜头内部以外的结构，以及 29 段线管。未评估真实反光、镜头透射或标贴脏污。上述结果不代表实物精度。

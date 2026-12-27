# A350 P1 · 视觉分拣与示教

[四页 1∶1 标贴及工装](A350-Targets.pdf) · [标定独立检查表](Holdout.template.csv) · [示例照片](example/) · [识别计算](../a350/vision.py) · [命令行](../a350/__main__.py)

P1 识别两类标准载具。左侧 T1 按标记位置和角度算出托片提手中心，右侧 T2 求平整试片中心和两只吸盘方向。空槽底有另一套 ID。示教时把基准件摆到实际放置目标，软件记录两处位置。每次重放都重新测来料，自动选择 T1、T2 或先 T1 再 T2。适用范围是固定料槽、已知工件和固定工具。没有训练任意散件分类器，也没有在带电状态拖动关节的手引导功能。

**新制光学架用 [E 版](../wiring/Light/)。** 默认离线样本位于 [E](E/)，有 P1、B99-S2、B99-FIO 和 C6 四个独立目录。各目录的 Synthetic.json 与图像配套使用。运行 demo 时可以加 `--head baseline` 复看原分项样本。现场标定使用实机图和 --fixture，不能把 demo 的参数迁移到实机。

## 从离线演示开始

在仓库根目录执行，以下命令只读本地文件。使用 Python 3.14、NumPy、OpenCV 4.13 的 aruco 模块。使用专用虚拟环境，一种 OpenCV Python 发行包即可。

~~~sh
python -m a350 demo
python -m a350 inspect vision/E/P1/Synthetic.json vision/E/P1/Input.png
python -m a350 teach vision/E/P1/Synthetic.json vision/E/P1/Output.png --save build/demo/Targets.json
python -m a350 replay vision/E/P1/Synthetic.json build/demo/Targets.json vision/E/P1/Input.png --scale 2 --out build/replay
python -m a350 inspect vision/E/P1/Synthetic.json vision/E/P1/Output.png --after 3
~~~

`build/replay` 生成取放偏差、关节角、动作段、速度和加速度。轨迹保留开头 0.95 秒的静止曝光示意。实机拍照由状态机独立计时，另有到位等待。空槽时返回 empty，不生成运动。演示标定带有 synthetic 标志，现场执行入口会拒绝。

## 定位槽四边间隙

小件托片在 W11，薄片在 W12，电路板托框及 C6 在 WB1。即使工件中心和偏角各自落在窗口内，旋转后的角也可能碰到槽壁。举例，W11 在 Y 正向偏 0.714 mm、转 0.78° 时，名义外廓超出 0.188 mm。[CAD 实体对照](../verification/SeatBRep.csv)的交叠约 4.43 mm³。

主机对入料和送达的每张图、汇总中位姿态及计划放置位分别做[平面投影](../a350/seating.py)。工件外圆角半径不小于槽内圆角半径，先把两边长度各减掉两倍外圆角半径，投影内矩形，再加回半径。角度误差区间取投影最大值。余量为零或负时拒绝。命令行会报告 pocket clearance 和方向，成功时见 seat_screen。

| [修正示例](../verification/Seat.csv) | 进料名义最小边距 mm | 出料名义最小边距 mm | 进料加观测预留 mm | 出料加搬运预留 mm |
|---|---:|---:|---:|---:|
| W11 | 0.520 | 0.763 | 0.227 | 0.197 |
| W12 | 0.465 | 0.680 | 0.194 | 0.118 |
| WB1 | 0.825 | 1.263 | 0.483 | 0.569 |

观测预留取平面每轴 ±0.16 mm、角度 ±0.22°，沿用独立标定检查的数值。放置动作将偏航指令回正，搬运预留取每轴 ±0.36 mm 和 ±0.40°，与钩指配合分析相同。吸取试片暂用同一预留。两组数均为初筛假设，不能保证实际误差小于该值。机加工、标贴、抓取、安装、跟随、机构间隙和滑移需共同实测。主机增加这项检查，固件协议中的可编码范围不变。直接向串口写数据不会自动获得此项检查。

以下命令离线计算三组数据。前两行分别使用进料的名义位姿和带预留的出料位姿。最后一行展示用实测外长宽和圆角替换默认尺寸的格式。实际测量时工件取最大外廓，槽取最小内廓，圆角和中心误差另按不利组合复核。

~~~sh
python -m a350 seat WB1 --pose 0.080 -0.045 0.715
python -m a350 seat WB1 --pose -0.237 0.199 0 --error 0.36 0.40
python -m a350 seat W11 --part 80 60 5 --pocket 82 62 2.5 --pose 0 0.714 0.78
~~~

最后一行应返回 2。这里的间隙只反映矩形件与圆角槽的水平投影，不能证明槽底贴合、吸盘密封、竖直方向间隙或防坠有效。[边界结果](../verification/Seat.json)还列出整个协议窗口中不满足附加预留的情况。运行 `python -m engineering.seat_test` 可复算。

## 相机和安装

- 机型选 [Basler acA2440-35uc](https://docs.baslerweb.com/aca2440-35uc)，USB 3.0，3.45 µm 像素，保持默认 2448 × 2048 成像区，禁止软件缩放、裁剪及翻转。相机与灯的 V1、V2 线缆分开固定，灯控见 [配电](../wiring/Station/)。头部运动时不作定位。
- 镜头改为 [C23-1228-16M，12 mm](https://docs.baslerweb.com/c23-1228-16m)。原先 16 mm 的覆盖不足以给两个出料槽留出边界。装配图按 Ø39.2、伸出 39 包络。按原厂图螺纹侧伸入 7.6 mm，C 口允许 10.8 mm，须校对 [相机口型和伸入限制](https://docs.baslerweb.com/maximum-allowed-lens-intrusion)。不混用 CS 口。装好后确认锁紧螺钉、对焦环和线缆净空。
- E 版相机安装中心为 (−22.5, 230, 767)，模拟入瞳为 (−22.5, 230, 762)。原版安装中心为 (0, 230, 755)。实际投影中心由内外参求解。用四角 W02 与四个空槽检查画面，尤其是左侧出料时 P01 的标记。全部目标黑框离图像边界至少 26 px。实际视野与焦距、对焦及安装角有关。先正确对准，再锁紧安装板、镜头与曝光。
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

## B99 载板工装

[装板说明](../mechanical/B99/) · [A4 标签](../mechanical/B99/A350-B99-Labels.pdf) · [S2 样图](B99-S2/) · [FIO1 样图](B99-FIO/) · [空框判别代码](../a350/boardcheck.py)

B99 在 T1 的两个座上用 33 和 23 代替 31 和 21，仍在 Z = 12.95 mm。横梁两端各有一个 12 mm 黑框，左码 13 位于 X = −19 mm，右码位于 X = +29 mm。两者相距 48 mm，Y = 0，Z = 32.8 mm。S2 使用 14，FIO1 使用 15。真实板方向按 [装配图第 8 页](../mechanical/B99/A350-B99.pdf#page=8)。其余标记不变。

~~~sh
python -m a350 demo --fixture B99-S2
python -m a350 demo --fixture B99-FIO
python -m a350 inspect vision/E/B99-S2/Synthetic.json vision/E/B99-S2/Input.png
python -m a350 inspect vision/E/B99-FIO/Synthetic.json vision/E/B99-FIO/Output.png --after 3
python -m a350 inspect vision/E/B99-FIO/Synthetic.json vision/E/B99-FIO/OpenInput.png
~~~

前两条分别输出到 build/B99-S2 和 build/B99-FIO。最后一条应返回 2。空框仍然带两个正确的码，单看提手会把空框判作有板。程序在板上表面 Z = 19.6 mm，按相对提手 (±20.5, ±30) 提取四个 35 × 20 mm 区域。每区重采样为 105 × 60，用高通后的归一化相关搜索 ±5 像素。每区有板匹配度至少 0.48，比空框高至少 0.18，纹理标准差至少 4，四区平均匹配度至少 0.62。每帧均须满足。板面遮挡、强反光、换阻焊、换板型、改贴装或换光源时要重新验证。该检查不证明型号、焊接质量或夹紧状态。

现场按上一节拍独立棋盘和空座，然后分四个目录拍 **有板入料、同框拆板后入料、有板出料、同框拆板后出料**。空框参考仍要装回横梁和两枚标签，区别于未放托框的空座。每组至少 3 张，保持同一相机、增益、曝光、ROI。参考不移动到另一工位复用。

~~~powershell
$views = (Get-ChildItem -Directory -LiteralPath build/checkers).FullName
python -m a350 calibrate --fixture B99-S2 --checker $views --empty build/empty --pitch 18 --save build/B99/cal.json
python -m a350 board-reference build/B99/cal.json --pick build/ref-in --empty-pick build/ref-frame-in --drop build/ref-out --empty-drop build/ref-frame-out --save build/B99/ref.json
python -m a350 holdout build/B99/ref.json build/Holdout.csv --save build/B99/verified.json
python -m a350 teach build/B99/verified.json build/placed --save build/B99/teach.json
python -m a350 replay build/B99/verified.json build/B99/teach.json build/incoming --scale 2 --out build/B99/dry-run
~~~

改用 FIO1 时以 B99-FIO 建立独立配置。更新参考图会清除原验证结果，需重新独立测量和示教。现场配置需保留四个阶段的采集记录。程序根据解码后的灰度像素检查重复使用，即使改名或在无损格式间另存也会拒绝。同一张验收照片可同时给 T1、T2 各一条读数。不同阶段、同一工具重复记录、示教和运行五帧组之间不能复用同一帧。软件只检查完全重复，独立摆放及量值溯源仍须实际执行。

参考 [模拟图像测试](../mechanical/B99/Vision.json)、[独立照片回归](../verification/SiteImages.json) 和 [虚拟相机](../mechanical/B99/CameraEmu.json)。两个 profile 各有 19 组采集记录异常测试，全部基于模拟输入。真实标定用现场照片另建。程序会在访问硬件前拒绝模拟配置。

## C6 六槽盒

[工装与装载检查](../mechanical/C6/) · [配套印刷件](../mechanical/C6/A350-C6-Labels.pdf) · [E 版合成图](E/C6/) · [交叉检查结果](../verification/Q1Vision.json)

沿用 WB1 两槽和空位码 33、23，提手用 13、16，T2 保持原配置。装配后沿用上面的 B99 现场流程，将配置名改为 C6，所有文件保存到独立目录。四组参考分别为入料有盖、入料无盖、出料有盖、出料无盖。无盖时卸去四角螺钉，留在固定工作台上采集，禁止起吊。盖面四块贴片位于 Z 26.2，四角螺钉头另取 Z 29.5。程序逐帧检查四块贴片和四个角区。结果字段为 lid_check 和 screw_head_check。定位码、外观、盖上实物清点和锁紧记录分别确认。

~~~sh
python -m a350 demo --fixture C6
python -m a350 inspect vision/E/C6/Synthetic.json vision/E/C6/Input.png
python -m a350 inspect vision/E/C6/Synthetic.json vision/E/C6/Output.png --after 3
python -m a350 inspect vision/E/C6/Synthetic.json vision/E/C6/OpenInput.png
python -m a350 inspect vision/E/C6/Synthetic.json vision/E/C6/InBolt1.png
python -m a350 inspect vision/E/C6/Synthetic.json vision/E/C6/OutBolt4.png --after 3
~~~

最后三行应返回 2。缺盖、盖片异常或螺钉头不匹配时，取件前不发运行命令，送达后报告失败并等待独立承托。**相机无法判断螺纹是否旋紧，也看不到盒内缺料。** 合成测试中少放一条或完全不装仍可能通过外观。每次装盒须按 [C6 记录](../mechanical/C6/Record.csv)核对保持、载荷和重心。称重命令独立运行，不会自动给设备授权。

## 现场运行入口

仅适用于完成防护、单轴、耦合器和空载验证的工位。参见 [固件说明](../firmware/) 与 [独立防护边界](../wiring/Station/)。J7 用 pyserial 3.5，先执行 `python -m a350 watch COM7 --count 25`。确认板端为单台版、初始位置已经就位、外部防坠及独立停止装置可用。COM7 和 UNIT.json 要替换为现场端口及单台编译生成的同名 JSON。

~~~sh
python -m a350 run COM7 build/verified.json build/teach.json build/controller/unit/UNIT.json --log build/run-001.jsonl --start-one-cycle
~~~

每次创建新的日志，拒绝覆盖。启动只接受一次明确发起。主机向控制器申请拍照，使用新鲜五帧决定动作，保持心跳，回到观察位后再取五帧核验落位。复查结果无论成功或失败，均保持当前位置等待外部承托。**确认独立承托已经可靠承载，且外部防护允许关节卸力，才在终端输入大写 S。** 退出程序、丢失通信或断电可能导致关节失去主动支承，不能用它们当作正常的卸力顺序。

## 复算新版模拟相机

在工作副本内先按 [Q1-C](../assembly/Q1C/) 准备场景和数据，再生成控制板贴图与光学样本。原始渲染留在 build/optical-e，不复用现场照片。运行以下命令会更新离线示例和计算记录。

~~~sh
python -m blender.prepare console
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python blender/b99_photo.py -- P11 q1 Input Output Empty
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python blender/b99_photo.py -- S2 q1
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python blender/b99_photo.py -- FIO q1
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python blender/b99_photo.py -- S2 q1 ref Input Output OpenInput OpenOutput
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python blender/b99_photo.py -- FIO q1 ref Input Output OpenInput OpenOutput
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python blender/b99_photo.py -- C6 q1 ref Input Output OpenInput OpenOutput
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python blender/b99_photo.py -- C6 q1
python -m engineering.q1_vision
python -m engineering.site_test
python -m firmware.tests.session
~~~

最后一条需[固件测试环境](../firmware/)。[主机联调记录](../verification/Q1Host.json)中四个出料异常的预期结果为 failed。此处表示复核发现异常，模拟控制器在承托确认后执行 STOP。

## 数字验证

[合成场景与标定结果](../verification/Vision.json) · [Basler 虚拟相机逐像素回读](../verification/CameraEmu.json) · [视线遮挡](../verification/Sight.json) · [主机到六个模拟驱动的循环](../verification/HostLoop.json)

`python -m engineering.targets` 回读 PDF 的十张标记和 117 个角点。`python -m engineering.optical_test` 用 18 个棋盘视角、已知姿态、镜头畸变和噪声生成测试图与 19 个拒绝案例。`python -m engineering.pylon_test` 仅选 BaslerCamEmu 设备。先运行 `python -m blender.prepare arm` 后运行 `python -m engineering.sight` 从观察位扫描标记和白边，覆盖 462 个实体中除镜头内部以外的结构，以及 29 段线管。未评估真实反光、镜头透射或标贴脏污。上述结果不代表实物精度。

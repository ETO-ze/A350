# A350 · 在本机看动作和装配

下载 [A350.html](A350.html)，保存为一个文件后用近期的 Chrome 或 Edge 打开，启用 WebGL 2。462 个装配实体、29 组管线的轨迹、脚本、字体回退和动作数据都在文件内。GitHub 的源码预览页无法执行交互脚本。手机或无 WebGL 的电脑可直接看 [Blender 版](A350-studio.mp4)或[三维回放版](A350-cycle.mp4)。

[Blender 版](A350-studio.mp4)用 21 个镜头跟踪 T1 夹取、交还工具、T2 对接、吸附与落料。1920 × 1080，25 fps，50.48 秒，无声。可在播放器中加载 [中文字幕](A350-studio.zh.srt)。[镜头时间表](data/shots.csv)按段列出起止帧，[逐帧对照](data/edl.csv)给出影片秒数、模型秒数和 Blender 帧。两部影片都是计算动画。原始循环为 108.96 秒，不能从剪辑节奏推算真实节拍。

![从腕部查看安装关系](../docs/images/Exploded.jpg)

- **分拣循环** 从右栏第一项回到开始，逐段跳转，拖动时间线或切换速度。初始镜头选在双吸盘试提附近，便于先看清楚手腕。实时时长按 1× 显示。
- **主臂与全站** 主臂视图隐去相机立柱等遮挡物，全站视图可查看完整安装位置。点零件读取图号、材料、尺寸和质量。姿态表对应 CAD 关节零位。
- **装配拆解** 选择分组，调整展开距离、旋转相机。展开方向为阅读服务，分解时隐藏线束。实际装配以装配顺序和工具可达性为准。
- **三维回放版** 15 个镜头，1600 × 900，30 fps，37.3 s，节奏约三倍速。来自同一个离线三维场景，无实机拍摄、无声音。

## 数据

[cycle.csv](data/cycle.csv) 每 10 ms 一行。tick 从 0 开始，J1–J6 单位度，Xw/Yw/Zw 为腕心世界坐标，单位 mm。tool 是当前工具，carried 是随腕搬运的工件，settled 是放到目的位的工件。jaw_mm 为单侧行程，DO 的低四位依次为解锁、张爪、真空和光源。[events.json](data/events.json) 给出动作段起止 tick。相邻段共用首尾点。

动作为理想联动。演示用时包含空腕的 J4 动作和预设等待，硬件应等传感器确认。线束曲线按每 80 ms 的名义形状插值。没有仿真管路力学、真空泄漏、反馈延迟和断能后的重力运动。网页没有连接或驱动设备的入口。

## 重新生成

从仓库根目录运行。Python 需要工程环境中的 NumPy、OpenCV 和 OCP，网页构建使用 Node.js。重新制作视频还需 FFmpeg 和 Playwright 的 Chromium。

~~~sh
python -m a350.job
npm --prefix simulation install
python -m simulation.prepare
node simulation/check.cjs
node simulation/movie.cjs --proof
node simulation/movie.cjs
~~~

[prepare.py](prepare.py) 直接从 [CAD](../engineering/station.py) 三角化，单独处理各刚体的局部变换。[player.js](player.js) 依据关节角和工具状态逐帧求位姿。前端使用 [Three.js](Three-LICENSE.txt)。

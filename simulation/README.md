# A350 · 在本机看动作和装配

[六槽托盒装配与搬运](A350-C6.mp4) · [字幕](A350-C6.zh.srt) · [可编辑拆装](../blender/A350-C6.blend) · [新制全站](../blender/A350-Drive.blend)。六槽版为 1440 × 1440、25 fps、820 帧，时长 32.80 秒。整站 Blender 保存 108.96 秒的名义动作，采用 E 版光学与 Q1-C 分线。后面的 HTML 和早期影片以原版几何展示通用动作。

下载 [A350.html](A350.html)，保存为一个文件后用近期的 Chrome 或 Edge 打开，启用 WebGL 2。462 个装配实体、29 组管线的轨迹、脚本、字体回退和动作数据都在文件内。GitHub 的源码预览页无法执行交互脚本。手机或无 WebGL 的电脑可直接看 [Blender 版](A350-studio.mp4)或[三维回放版](A350-cycle.mp4)。

[Blender 版](A350-studio.mp4)用 21 个镜头跟踪 T1 夹取、交还工具、T2 对接、吸附与落料。1920 × 1080，25 fps，50.48 秒，无声。可在播放器中加载 [中文字幕](A350-studio.zh.srt)。[镜头时间表](data/shots.csv)按段列出起止帧，[逐帧对照](data/edl.csv)给出影片秒数、模型秒数和 Blender 帧。两部影片都是计算动画。原始循环为 108.96 秒，不能从剪辑节奏推算真实节拍。

![从腕部查看安装关系](../docs/images/Exploded.jpg)

- **分拣循环** 从右栏第一项回到开始，逐段跳转，拖动时间线或切换速度。初始镜头选在双吸盘试提附近，便于先看清楚手腕。实时时长按 1× 显示。
- **主臂与全站** 主臂视图隐去相机立柱等遮挡物，全站视图可查看完整安装位置。点零件读取图号、材料、尺寸和质量。姿态表对应 CAD 关节零位。
- **装配拆解** 选择分组，调整展开距离、旋转相机。展开方向为阅读服务，分解时隐藏线束。实际装配以装配顺序和工具可达性为准。
- **三维回放版** 15 个镜头，1600 × 900，30 fps，37.3 s，节奏约三倍速。来自同一个离线三维场景，无实机拍摄、无声音。

## 第一轴分接装配

[下载 Y11 动画](A350-Y11.mp4) · [中文字幕](A350-Y11.zh.srt) · [镜头数据](data/Y11.csv) · [源工程](../blender/A350-Y11.blend) · [配装册](../wiring/Taps/Y11/A350-Y11.pdf)

1440 × 960，25 fps，395 帧，15.8 秒。第一个镜头隐藏压盖，接着从分解状态看螺母、压盖、平垫与 M3 依次到位。最后切换 M1 引线和主束视图。坐标取自数模。螺钉进给用于展示顺序，紧固力和止退需在首件核实。播放时加载同名 zh.srt 文件。

## B99 装板和整板搬运

[载板影片](A350-B99.mp4) · [字幕](A350-B99.zh.srt) · [逐帧数据](data/B99.csv) · [装配图](../mechanical/B99/A350-B99.pdf)

影片为 1800 × 1440、25 fps、742 帧，共 29.68 秒。前 14.16 秒展示两套托框的安装关系、S2 与 FIO1 的装板方向。剩下 388 帧按名义轨迹从 29.44 秒开始，每帧前进 40 ms，观察 T1 对准、试提、搬运、落座和释放。托框内的样板始终无电、无接线。影片不代表实机运行速度、夹持力或到位精度。

标准动画、离线页面、Workcell 与 B99 影片用于核对机构与动作。实际提手肩缘按 [R1 补图](../mechanical/Grip/A350-Grip.pdf) 局部去角，小件盒实装选用 [可切换的配平版](../blender/A350-R1-Station.blend)。

[影片校验](../verification/Movies.json)包含三部 MP4 逐帧解码、尺寸、时长、文件摘要以及两份字幕的时间检查。[全站关键帧](../verification/Studio.json) 和 [B99 关键帧](../verification/FilmB99.json) 从保存后的 Blender 工程逐轴读取数值，B99 的 388 帧搬运镜头与名义轨迹最大角差约 0.000004°。该差值是动画数据回读误差。现场精度另行测量。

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

> [Q26.1 首件](../mechanical/Interface/Q26/)　当前换具、检修和整站动画使用 Q26 几何。

# Blender 工程

[S48 整站](A350-S48.blend) · [S48 开窗与无压试配](A350-S48-Fit.blend) · [58 秒影片](../simulation/A350-S48.mp4) · [工程条件](../mechanical/Assist/)。整站从 Drive 引入共用动作和线束，杆筒各以另一端为跟踪目标。检修文件分两个场景，窗口在 1 至 599 帧，独立空架在 600 至 1450 帧。两个文件可独立打开，无需启用脚本。相机切换、角度和位移可用[逐帧表](../simulation/data/S48.csv)查对。

重建时先在完整工程编译 `python -m engineering.assist_blender`，再在 Blender 5.0.1 后台依次运行 [assist_scene.py](assist_scene.py) 的 `write skip`、`verify all`，以及 [assist_fit_scene.py](assist_fit_scene.py) 的 `write`、[assist_verify.py](assist_verify.py) 的 `report render`。渲染和编码共用环境变量 `A350_FRAME_CACHE`，若不指定则使用项目下的 build 目录。编码用 `python -m engineering.assist_movie encode`。先备份本地手改场景，生成命令会覆盖同名文件。

[IO12 三板台架](A350-IO12.blend) · [56 秒动画](../simulation/A350-IO12.mp4) · [装配与信号](../hardware/IO12/) · [生成](io12_scene.py) · [逐帧检查](io12_verify.py)。第 901 至 1275 帧对应随包的 375 条虚拟串口记录。选中元件可查看 MPN、1 脚网络和装配提示。`SIM` 显示按键、FIO 与 DI。场景用简化包络，实际尺寸查[加工件 STEP](../hardware/IO12/Bench/STEP/)。

[Drive 整站分拣](../simulation/A350-Drive.mp4) · [Beam 离机装料与称量](../simulation/A350-Beam.mp4) · [字幕与逐帧数据](../simulation/)

**腕部装配与定位架**　[A350-J45.blend](A350-J45.blend) 有 21 个镜头和 1,225 帧。第 436 帧开始送入末轴，第 721 帧抽金色垫片，第 776 帧开始降柱，第 886 帧的 N4 从另一侧退出。模型按 [J45 合装册](../assembly/Drive/Jig45/) 的名义尺寸，图中省略独立支承。对应 [49 秒影片](../simulation/A350-J45.mp4)。

**整站与六轴接线**　直接打开 [A350-Drive.blend](A350-Drive.blend)，按空格播放。初始画面在第 948 帧，T1 带着 C6 跨过台面。回第 1 帧从观察位开始。保存的 Full cycle 相机按原节拍切换 26 个镜头，25 fps，共 2,725 帧。播放不需要脚本和联网。

- 在集合 `Individual drive conductors` 中选择 P1 至 P5，分别跟踪腰部回环到腕端的 75 段线。Y11、Y12、M3、Y21、Y22 包含 37 个安装实体和 43 段外部引线。用对象属性 `line_id`、`OD_mm`、`fitting` 定位线名、外径和安装件。
- 85 段线用原生形态键跟随关节，S21 支座跟随主束，其他固定段跟随所属夹座。P3 的俯仰和翻转分开插值，避免两段动作接替时跳到无关姿态。形态键只涵盖本动作，改轨迹时需要重新求解。
- 想查看单个工位可选固定相机。第 876 帧对应 DriveBase、DriveShoulder、DriveRoll、DriveWrist 和 DriveTool 的取景位置。第 948 帧适合 DriveHero。相关纸图、CAD 和线长见[六轴工位](../assembly/Drive/)。
- [重开网格记录](../assembly/Drive/Blender.json)核对每个整数帧的线缆截面和相机。[逐项位置核对](../assembly/Drive/Playback.csv)在 100 Hz 的轨迹上检查接头偏心、端面与尾套。它们只说明数字场景的还原情况。有效外径、疲劳、干涉和接头工艺仍按试装记录确认。

**装料与称量**　打开 [A350-Beam.blend](A350-Beam.blend)。第 124 帧起看导柱和装料顺序，第 452 帧起看四个摆放方向，第 770 帧起看小托片窄座。850 帧包含停留，便于对照[称量册](../mechanical/Beam/A350-Beam.pdf)。

**早期 Q1-C 全站** 打开 [A350-Q1C.blend](A350-Q1C.blend)。钢架、双柜、穿台导向、22 条 P0、六条随动路径、十条腕端分线和 C6 统一在同一工程。设 25 fps，1–2725 帧。保存时位于第 1017 帧，回到第 1 帧从观察位开始。31 个相机中的 Q1Cell、Q1Bench、Q1Wrist、Q1Fan、Q1Camera、Q1Carrier、Q1Comb、Q1Rear 为新工位细节。[独立重开记录](A350-Q1C-Checks.json) · [STEP 对照与尺寸界限](../assembly/Q1C/)。

**底座双槽与分线**　[A350-Y11.blend](A350-Y11.blend) 在 395 帧内切换 8 个镜头。第 1 帧看拆开的 H、L，第 30 帧看分解图，第 81 帧看定位柱。第 131 帧起两侧分次旋入，第 304 帧看 M1 和 K03，第 345 帧看主线合盖。两螺钉按每转 0.5 mm 进入，实际螺纹、接触力和穿线手势省略，成套线束通过不同视图显示。[重开检查](A350-Y11-Checks.json) · [影片](../simulation/A350-Y11.mp4) · [加工、接线与下料](../wiring/Taps/Y11/)

**主线试装** 打开 [A350-Strands.blend](A350-Strands.blend)。这是 T1 提起 32 mm 的单帧装配。按 `core` 查线号、`cut` 查下料索引。01 是 22 个主线实体对应的曲线，02 和 03 是穿台段与腕端。隐藏 `40 | Reference hardware` 可单看线束，切到 StrandOnly 看全长。电机支线和三通件省略。原机架、停靠座、T2 和光学架有部分物体默认隐藏。外径和曲线以 [STEP 与坐标](../wiring/Wrist/#从台面排到腕部)为准。[独立重开与控制点校验](A350-Strands-Checks.json) · [7 页工位册](../wiring/Wrist/A350-Strands.pdf)

| 组装走向 | 隐藏刚件 |
|---|---|
| ![台面至腕部](../docs/images/StrandArm.png) | ![全长主线](../docs/images/StrandOnly.png) |

[六槽盒装配工程](A350-C6.blend)与[装盒影片](../simulation/A350-C6.mp4)单列拆装、装载和吊起。其余早期文件供查看共同工序，现行外部引线和安装件取 Drive。

![机械臂与腕部布线](../docs/images/Arm.png)

[落地版 A350-Workcell.blend](A350-Workcell.blend)把机架、台面、桌面机械臂、视觉模组、两块柜板和管线放在同一个坐标系。沿用桌面版 2725 帧时间轴，机柜保持闭盖。切到 Cell / Workcell 看全站，FFront 和 FSide 查看控制与配气。整站共 23 个机位。HRoute、HPower、HGuide 展示穿台接线与台下分路，HVideo 展示相机与照明成品线的中段承托。对应[十页装配图](../wiring/Transfer/A350-Transfer.pdf)。内嵌 PCB 贴图，可单独打开。另见[空目录重开检查](A350-Workcell-Checks.json)与[台架尺寸和重建方式](../support/)。装配图里的隐藏件由渲染脚本按机位切换，源场景默认保留全部装机件。

[桌面版 A350-Station-Vision.blend](A350-Station-Vision.blend) 含 462 个机构零件、29 组线束与管线，另含灯光、相机、印记、5 段台面出线和运动坐标系。第 1 帧从观察位开始，第 2,725 帧结束，25 fps。时间轴可跳转至各道工序。按时间 t 秒查看时输入 1 + 25t 帧。六段活动线的控制点随时间变化，刚性段随安装座。10 个镜头从全景到导槽、腕部和视觉支架，按名称排序。

[保存后重新打开的检查](A350-Station-Vision-Checks.json) 核对外部依赖、关键帧变换和线端位置。改动装配或插头位置须同步重新生成机械与线束数据。拆开的控制盒、接线托盘在各自独立文件里。

[台下控制柜](A350-Cabinet.blend)使用实际机座坐标。切到 CabinetDC 看正面分区，CabinetAir 看阀与真空支路，CabinetPair 看台下空间，CabinetControl 看控制盒和指示窗，CabinetRelay 看 CR4 的插头与 26 处线端。两个控制盒沿用开盖动作。[坐标回读](A350-Cabinet-Checks.json)覆盖 287 个柜装对象、30 段接管与护套线和 26 段 CR4 样线的控制点。单芯进线槽的短线和器件面板细节为安装示意。复建先按[柜装资料](../wiring/Cabinet/)生成 CAD 和 cabinet.json.gz，并准备 patch 数据包，再用 Blender 依次运行 cabinet_scene.py 和 cabinet_check.py。

[前一版整站 A350-Station.blend](A350-Station.blend) 保留早期镜头和料槽。加工以 R1、B99 对应的 STEP 和图册为准，接线按现场或柜装配置选一套。两版的六轴循环与腕部管线运动相同。

[独立双仓控制盒](A350-Control.blend) 与 [接线底板版](A350-Patch.blend) 由 Blender 5.0.1 保存。打开工程直接播放 1–230 帧，可以看罩壳与视窗拆合。板侧元件、线束、端子与紧固件分组保留。两块板的 12 张铜箔、表面与高度贴图由制造数据生成并装入工程，文件不需要开启 Python 自动运行。独立版有 [加载验证](A350-Control-Checks.json)，托盘版也有 [加载验证](A350-Patch-Checks.json)。

场景采用公制，1 Blender 单位对应 100 mm。为保证一致性，机械加工按仓库 STEP、孔表和工艺要求，PCB 使用原生工程和独立 Gerber 文件。Blender 中的元件外观、毛坯圆角、端子结构、护套变形和扎带是示意。镜头只显示一段出箱线尾。端子排视图展示的是控制盒一侧，外侧留给装台后接线。

## Flip99 双面装配

[翻板工程](A350-Flip99.blend)把 S2、FIO1 和一套上下同形的支架放在同一时间轴上。第 1 帧看叠装层次，51 帧看单框，101、141 帧看 C65 和 J7，181 帧看 S2 正面。223 至 307 帧翻 S2，353 帧看 J6 屏蔽槽。393 帧换成 FIO1，440 至 524 帧翻面，570 帧看 Q1，611 帧查元件与台面的间隔。

[场景回读](../hardware/Flip99/Assembly/Blender.json)记录 12 张嵌入贴图、510 个器件和 187 个露脚原点。铜面与孔来自各自制板包，机件由 [STEP](../hardware/Flip99/Assembly/) 转网格。指向手柄的试探方向只在[装配册](../hardware/Flip99/A350-Flip99.pdf)里表示。图中的引脚露长、零件外形、脚垫压缩和人手动作需要实物核对。

在仓库根目录用工程 Python 环境和 Blender 5.0 重建。仅查看已保存场景时不必运行命令。重建将覆盖相应派生文件，建议在工程副本执行。

```powershell
python -m engineering.flip_cam
python -m engineering.flip_build
python -m engineering.flip_access
python -m engineering.flip_index
python -m engineering.flip_blender
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python blender/flip_scene.py -- make pictures
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python blender/flip_verify.py -- report frames
python -m engineering.flip_movie encode
python -m engineering.flip_populate
python -m engineering.flip_scale
python -m engineering.flip_book
python -m engineering.flip_readback
python -m engineering.flip_test
python -m engineering.flip_release
```

`flip_scene.py` 用 `pictures` 生成图册视图，`flip_verify.py` 重开保存的场景并按姿态复用静帧。`flip_movie` 需要 FFmpeg 和 ffprobe。位号索引与 PCB 输入记录的摘要锁定在 `a350/pad.py`。板版次或源表变化时先重新核图，再将确认过的 `Access/Files.json` 的 SHA-256 写进 `LOCK`。`flip_release` 的本地产物在 `build/release/Flip99/`。

## K26 末段试配

[八件托架与 K26](A350-Wrist-Guides.blend)包含 41 个 K26 样件零件、8 个独立托架、8 条参考线和 16 件辅助量规。打开时间轴，从 1 帧看合束，51 帧看全套，136 帧看 AH5 竖直落位，211 帧看第 8 托点，261 帧看取出，320 帧看 EM，630 帧回到 K26 夹口。全片 700 帧，25 fps。运动只演示预设形状的样件沿直线放入与抽出。

[成片](../simulation/A350-Wrist-Guides.mp4) · [原始几何](../wiring/Wrist/Gauges/) · [逐帧照相机与位移](../simulation/data/Wrist-Guides.csv) · [重开场景核对](../wiring/Wrist/Gauges/Blender.json)。`image_frame` 指相机、投影、可见几何和位移均未变化时沿用的源帧。

在工程副本中运行以下重建流程。需要本项目的 CAD、PDF、网格和视觉依赖，Blender 5、FFmpeg、ffprobe。重建将重写对应的图纸、场景与影片，单独查看已有文件无需重建。

~~~sh
python -m engineering.first_stock
python -m engineering.wg_check
python -m engineering.wg_plates
python -m engineering.wg_blender
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python blender/wg_scene.py -- make pictures
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python blender/wg_verify.py -- report frames
python -m engineering.wg_movie encode
python -m engineering.first_book
python -m engineering.first_readback
python -m engineering.first_axis
python -m engineering.first_test
python -m engineering.first_release
~~~

[试配册](../assembly/Drive/Trial/)给出每页对应的线号。`first_release` 将离线包写入 `build/release/Trial/`，在临时目录里解压、逐文件回读，并用不加载第三方包的 Python 测试卷料和核线命令。

## R1 与 B99

[小件盒和试重整机](A350-R1-Station.blend)可在右上角 View Layer 下拉列表中选 `300 g   /   P14` 或 `Parts   /   P11`。两层共用六轴、工具、视角与管线，载具互斥。默认只渲染试重层。要输出另一层时，在 View Layer Properties 中仅为目标层打开 Use for Rendering。每层留 468 个装配件，按 77 个关键位置抽查，详见 [7,888 项变换检查](../mechanical/Options/Blender.json)。小件盒实际装载前按 [称重与配平](../mechanical/Grip/) 选片。

[双托片拆装](A350-Balance.blend)为 400 帧。第 1、400 帧合拢，第 200 帧分解。左边为 P11 加一对 P16，右边为 6 条 P14 加两片 P15。分解动作只表示层次与装回顺序，不模拟螺纹。展示用黑台不计入生产 BOM。

[B99 装板](A350-B99.blend)左右各一副，左 S2、右 FIO1。第 220 帧分解，第 440 帧复原。[B99 分拣](A350-B99-Station.blend)为 T1 搬运断电 S2。两个工程已分别打包 12 与 6 张贴图，另见[板件及路径变换回读](../mechanical/B99/Blender.json)。早期 Workcell、Vision、B99 和影片使用提手修边前的外观。肩缘 0.45 mm 局部去角按 [R1 加工补图](../mechanical/Grip/A350-Grip.pdf#page=3) 及当前 STEP 执行。

复建先完成下一节的 arm、console 数据。下面命令在独立后台生成新工程。在副本上执行，避免覆盖自己编辑中的同名文件。

~~~sh
python -m blender.balance_prepare
python -m blender.b99_prepare
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P blender/balance_scene.py -- write skip
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P blender/balance_scene.py -- station both write skip
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P blender/balance_check.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P blender/b99_scene.py -- write skip
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P blender/b99_scene.py -- station write skip
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P blender/b99_check.py
~~~

去掉 skip 可输出图册用静帧。把 b99_scene.py 的末尾参数换成 `-- station fio write skip` 可另建 FIO1 整机。要重建识别数据时，在同一目录生成五张名义图和四张参考图，各板型各一组。拍摄模拟器用独立的曝光、灯光与入瞳偏差。

~~~sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P blender/b99_photo.py -- S2
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P blender/b99_photo.py -- S2 ref Input Output OpenInput OpenOutput
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P blender/b99_photo.py -- FIO
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P blender/b99_photo.py -- FIO ref Input Output OpenInput OpenOutput
python -m engineering.b99_vision
~~~

## 重建

从仓库根目录运行。主机 Python 准备实体、贴图和动作数据，Blender 内置解释器只读取准备好的数据。主机依赖与机械工程一致，另需 OpenCV、SciPy、ezdxf、trimesh、python-fcl 和板面构建依赖。

~~~sh
python -m engineering.console_build
python -m engineering.harness
python -m engineering.loom_cad
python -m engineering.rack
python -m engineering.pinlist
python -m blender.prepare console patch arm
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P blender/arm_scene.py
blender -b --factory-startup --disable-autoexec blender/A350-Station-Vision.blend --python-exit-code 1 -P blender/readback.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P blender/console_scene.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P blender/patch_scene.py
blender -b --factory-startup --disable-autoexec blender/A350-Control.blend --python-exit-code 1 -P blender/readback.py
blender -b --factory-startup --disable-autoexec blender/A350-Patch.blend --python-exit-code 1 -P blender/readback.py
~~~

构建脚本在后台创建新场景。只打包可在渲染命令尾部加 `-- pack`，草图渲染用 `-- proof`。正式渲染使用 Cycles，检测到兼容显卡时优先启用，保存时恢复 CPU，以便其他机器打开。修改 Gerber 后需先用 `python -m engineering.mask` 更新贴图。色样见 [finish.py](finish.py)。

## Drive C6 工位图

[下载 A350-Stages.blend](https://github.com/ETO-ze/A350/releases/download/drive-assembly-01/A350-Stages.blend) · [工序与装配册](../assembly/Drive/Stages/) · [校验值](../assembly/Drive/Stages/Blender.json)

场景 01–34 为工序，35–37 检查穿台与腕端暂放，38–47 为 O35–44 局部放大。选中网格查看自定义属性 STEP、Work 和 Card。紧固件有 Bag。第 1 帧用于辨认，第 2 帧复位。完整坐标和检修空间以 Drive 的 STEP 为准。

## 分组装配工程

打开 [A350-Assembly.blend](A350-Assembly.blend)，用顶部场景选择器选 01 至 24。第 1 帧是分解图，第 2 帧是相同视角的合装关系。图号与[装配手册](../assembly/A350-Assembly.pdf)各组标题相同。手册和 [Views.json](../assembly/Views.json) 可以从视图回查实际装配编号。

本工程供查阅，不要沿两帧之间的插值驱动设备。视图中六轴为几何直伸基准。P14、P15 试重件与日常托片并排摆放。台架板、护套、平衡片与试重件按配置另计。每组零件的分解位移不表示插入方向。实装沿 [顺序与装入路径](../assembly/) 操作，柜内线号和腕部活动束另查专用模型。

[工程读回结果](A350-Assembly-Checks.json)核对了整站 462 个及接线托板 190 个唯一装配实例。算上各图重复出现的基准零件和附加件，两个位置共核对 1,754 次变换。文件无需网络或启用脚本。用下面的命令重建时，先具备前节的 arm、patch 数据、零件 STEP、台下板、护套及试重片。

~~~sh
python -m engineering.illustrate
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P blender/plates.py -- save pack
blender -b --factory-startup --disable-autoexec blender/A350-Assembly.blend --python-exit-code 1 -P blender/plates_check.py
blender -b --factory-startup --disable-autoexec blender/A350-Assembly.blend --python-exit-code 1 -P blender/plates.py -- existing
python -m engineering.buildbook
~~~

第 2 条命令还生成每组零件的可见区域，用于在工序页标注。第 4 条命令在 existing 后加 proof 可出低采样小图，配合最后一条追加 --proof 在 build/blender 下打样。成品按 2000 × 1600 像素输出，PDF 中引线和表格为矢量。

## 从关键帧制作分拣影片

[高清影片](../simulation/A350-studio.mp4)使用 Vision 的 462 件工作站。时间轴按正序采样，以 21 个镜头覆盖从第 1 帧到 2725 帧的整个循环。[F 曲线检验](../verification/Studio.json)重新读取六个关节在剪辑表全部 1262 个时刻的角度，对照 10 ms 参考数据插值，最大差 0.000152° 以内。这个差值只反映关键帧和数值换算，无法推断实体精度。[视频核验](../verification/Movies.json)记录九部 MP4 的解码帧数、尺寸和散列。

~~~powershell
blender -b --factory-startup --disable-autoexec blender/A350-Station-Vision.blend --python-exit-code 1 -P blender/motion.py -- 0 1262
ffmpeg -framerate 25 -start_number 0 -i "build/vision-film/%05d.png" -frames:v 1262 -an -c:v libx264 -crf 19 -preset slow -pix_fmt yuv420p -movflags +faststart -y simulation/A350-studio.mp4
blender -b --factory-startup --disable-autoexec blender/A350-Station-Vision.blend --python-exit-code 1 -P blender/film_check.py
python -B -m simulation.verify_movies
~~~

渲染参数的起始号包含在内，结束号不包含。使用 proof 代替两个数字可为每个镜头试渲一帧。正式渲染会续用目录中的完整 PNG，修改轨迹、颜色或镜头后先把上次输出另存到别处。最后一步也检查仓库的 WebGL 回放影片，要求 OpenCV 能读取 H.264。

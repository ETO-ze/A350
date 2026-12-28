# 上料与离机称量

T1 拿的是带提手的完整托具。用这套工装可以在托具进入机械臂工作范围之前，先查装料、再称重、再确认重心有没有偏离提手。**它放在独立工作台上，不连机械臂，不给出运动许可。** 已有可靠双秤工装的用户可继续用 [balance](../Grip/#称量命令)。两种方法的原始读数不能互换。

[14 页加工、装配和空白记录表](A350-Beam.pdf) · [量座贴片](A350-GB7.pdf) · [相机标定板](A350-GB-Camera.pdf) · [装料及称量影片](../../simulation/A350-Beam.mp4) · [中文字幕](../../simulation/A350-Beam.zh.srt) · [可编辑的 Blender 工程](../../blender/A350-Beam.blend) · [结构件清单](Parts.csv) · [装料件清单](Loading/Parts.csv)

![红色桥板左端用两只脚支在金色定高座上，右端一只脚支在秤盘中心](../../docs/images/BeamHero.png)

## 先选要做的部分

| 用途 | 备料和图纸 | 交付边界 |
|---|---|---|
| 打开 C6，装条或散件 | [GB2 宽座](STEP/GB2.step)、[GB9 底托](Loading/GB9.step)、两根 [GB8 导柱](Loading/GB8.step)，另备 [C6](../C6/) 全套 | 在台面上装。装料不用 GB1、秤或右端贴片 |
| 用一台秤测两个方向 | [GB1 桥板](STEP/GB1.step)、三件 [GB4 球面支脚](STEP/GB4.step)、一件 [GB5 定高座](STEP/GB5.step)、三件 [GB6 承片](STEP/GB6.step)，再选下一行的量座 | [空桥模型](STEP/Beam-Empty.step)内秤是占位外廓。秤、已核定的参考件及独立测量器具自备 |
| 选量座 | C6 和 B99 用 GB2。P11 系列和三级试重托片用 [GB3](STEP/GB3.step) | [C6 装配](STEP/Beam-C6.step)朝 X+， [300 g 试重装配](STEP/Beam-P1.step)朝 Y+。两座一次只装一件 |
| 加拍照检查 | GB1 右端贴 68、69，GB2 四角贴 60–63，GB3 四角贴 64–67。相机与固定架自备 | 尺寸和方向见 [坐标表](Tiles.csv) 和 [印刷页](A350-GB7.pdf)。两座共用时一共十张，不要逐方向重贴 |

全部是**可选台外工装**，未加入 [Drive 的 465 项 KIT](../../procurement/Drive/)。两张清单分别领料，GB2 共用时只取一件。主机工位的 WB1、W11 不变。量座没有承诺静电防护。实装电路板应先核对 ESD 条件、板背元件、引脚和焊点净空，板不带电、不接线。实际增添的衬片及附件都要重新称量和确认支承。

### 配作时最重要的三个尺寸

1. **实秤高度 H**。在同一台面上预加载，测多档原始示值下的实际盘高和下沉量。GB5 总高为 H + 0.80，两个平底窝深 0.80。仓库 STEP 的 H = 50 仅为例子。按下方命令换成实测高度，范围 20–90 mm。命令只生成支座，不会改动整机和秤体外廓。
2. **支点位置**。GB1 中心为零，X 正向指向秤盘，左二脚在 (−120, ±48)，右脚在 (+120, 0)。右承片放秤盘受力中心。三件 GB4 和三片 GB6 分别配组，确认接触斑、台面水平和秤壳不干涉。[孔表](Drill.csv) 给底孔，[图册第 2、5、6 页](A350-Beam.pdf#page=2) 给攻牙、球冠和高度要求。
3. **落座与方向**。GB2、GB3 下凸台 Ø47.98，偏心销 Ø6，都向下 2.60。上面有四处 Ø3 支承，三处圆弧靠点。向本座 +X、+Y 各偏 0.30 落下托具，再轻靠左二点和下方一点。未贴合、受挤或放手会翘起，先查毛刺、翘曲和实配间隙。翻向必须先移走托具，提空座至少 3.6 mm 再转。

```powershell
# 以下 H 为演示值。换成实测数，每次输出到新目录
python -m engineering.beam_shop --pan-mm 43.625 --out build/GB5-43625
```

激光文件分别是 [GB1](GB1-Mark.dxf)、[GB2](GB2-Mark.dxf)、[GB3](GB3-Mark.dxf)。只有 MARK 层按中心线浅标。GB7_OUTLINE 是贴片定位框，REFERENCE 是坐标原点。A4 两份独立 PDF 要按 100% 输出，关闭适应纸张，测量横纵两向。标签白底 15 × 15，黑方 11.2，含胶厚 0.15 mm，哑面，标签顶边统一朝所在零件 +Y。

## 六槽盒怎么装

| [放条，尚未盖](Loading/Load-Open.step) | [先固定 2、3 角](Loading/Load-Pair.step) | [换完两柱再装横梁](Loading/Load-Finished.step) |
|---|---|---|
| ![开盖装条](../../docs/images/BeamOpen.png) | ![两枚临时导柱仍在对角](../../docs/images/BeamPair.png) | ![放预装好的横梁和提手](../../docs/images/BeamFinish.png) |

1. GB9 放在平整台面，放 GB2、PB1。在左下 1 和右上 4 手旋 GB8。核对露高 11.50 ±0.10 mm，检查孔口倒角、根部余量和退刀处，不靠强拧定位。C61 四耳落到 PB1，对准两导柱，底部悬空。
2. 按 −Y 至 +Y 记录 N1 到 N6。P14 长条中央调重窝向上。两条放 3、4，四条再加 2、5，六条最后放 1、6。上述试重布局不等于任意散件的许可，散件须分槽、单独限位、计入内衬质量且不能和试重条叠装。拍照和手工清点都在合盖前进行。
3. 放 C62，四个 C63 图样向上。空角 2、3 先各装一片 PN3 和一颗 M3×12。用 2.5 × 0.5 一字起子先换 1，后换 4，每次退出一柱就补一片 PN3 和一颗 M3×12。**回收两根 GB8**。检查四角贴合、盖板、螺纹啮合和螺钉尾端。C6 不加 B99 的下垫片。
4. 先从 PB2L 下方用两颗 M3×8 安装 PB3。确认头部不突出，左贴 13，右贴 16。横梁两端用四颗 M2.5×10 装在塔面。紧固条件按材料、实物螺纹和试件确认。取下完整托具，GB9 留在工作台。称量时不装 GB8 或 GB9。[旧坐标下的开盖示意](STEP/Beam-Open.step)仅用于看轮廓，实际装料取 Loading 下的三个状态。

## 四向称量

[第 10 页看支承和角度](A350-Beam.pdf#page=10)，[第 12 页看计算](A350-Beam.pdf#page=12)，[第 14 页印记录表](A350-Beam.pdf#page=14)。单秤指称量桥右侧只用一台秤，独立总重、空重和各净件仍要另称。可分时用同一台满足全部误差要求的秤。记录原始值，整组测量期间不对空桥或空座去皮。

```powershell
python -m a350 weigh C6 --design
python -m a350 weigh C6 --blank build/lot01.csv
# 填写各行，不改前四列、文件编码或行序。下面只接受已填写的表
python -m a350 weigh C6 --batch build/lot01.csv --save build/lot01.json
```

- 先用裸桥，取一件独立核定、底面不大于 Ø38 的 100 至 400 g 参考件，依次在 A、B、C、D 位置各记一组“放前、放后、移走后”。每次只放一件。200 g 的居中参考件按刻线分别落位时，右秤理论增量依次为 50、50、150、150 g。额外核对偏载、复位和漂移。四点是本工装的诊断位置，不能代替法定校准。[OIML R 76-1 的偏载试验说明见第 3.6 节和附录 A.4.7](https://www.oiml.org/en/files/pdf_r/r076-1-e06.pdf)。
- 再按 X+、X−、Y+、Y− 把相应边朝向秤。每向测带座空值、完整托具加载值、卸载后空值，三次之间不要移动量座。每个角度有自己的空值。相对 X+ 的座角依次为 0°、180°、−90°、+90°。加上右侧承片后，[124 个名义组合](Reactions.csv)最高示值 757.346 g，建议先考虑有余量的 1 kg 或以上秤。还要核分度、重复性和误差。
- 若总重为 G、右端受力增量为 R，向秤一轴的名义坐标为 240R/G − 120 mm。两次空值分别列入上下界，考虑量程、读数、挠度、定位与总重误差。反向测量取负。两个区间须相交，取覆盖两者的外包区间判定。两个轴都须落入 ±2 mm。任一条件不满足就保留原件重新检查。
- UG、UR、UA 分别覆盖独立单次称量、右秤每次示值、差值额外误差。UP 是每条有效支线的最坏位置误差，UC 是提手相对量座的投影误差，须含偏角、定位和复位偏差。U_REF 和 U_X 分别给参考件质量、位置误差。都填有依据的正上界。总重含误差不超 409.3 g，净件合计不超 300 g，C6 每槽不超 50 g。满盒六条试重 CAD 估计净重 299.842 g，余量仅约 0.158 g，必要时降载。

## 离机拍照

```powershell
# 不接设备即可复算模型中的四向、开盖、斜拍和小座示例
python -m a350 beam-photo --example
```

下面只用本地图片。固定焦距、曝光、光源和分辨率，镜头尽量竖直。使用 8 位原图，短边至少 900 像素，长边至多 6500 像素，至少保证每个角标黑方边长 40 像素。用 12 mm 节距的 [10 × 7 内角点标定板](A350-GB-Camera.pdf)，量两轴节距，并取得 15 至 80 张不同视角和位置的清晰照片。光心和焦距在标定后不能改变。这里的标定只供量座，工位视觉另用大板和工位坐标。

```powershell
$views = Get-ChildItem -LiteralPath build/GB-cal -Filter '*.png' | Select-Object -ExpandProperty FullName
# 把镜头编号、量得的节距和照片路径换成现场值
python -m a350 beam-cal --serial GB-A --pitch 12.00 --checker $views --save build/cam.json
python -m a350 beam-photo C6 --camera build/cam.json --tray build/open.png --empty build/empty.png --full build/full.png
python -m a350 beam-photo C6 --camera build/cam.json --angles build/XP.png build/XM.png build/YP.png build/YM.png --tray build/open.png --empty build/empty.png --full build/full.png --batch build/lot01.csv --save build/lot01-check.json
```

- 开盖只用于已核定的 P14。独立拍摄空槽、六条满槽模板与待查照片。算法分别在槽底 Z17.85 和条顶 Z25.85 取样，检查十六个面区、两个通孔和中央调重窝。P14 试重交叉核对时单条含误差要求 49.95–50.00 g。装普通散件时省略 `--tray`、`--empty`、`--full`，仍可核对四向。若两处镜头不同，用 `--tray-camera` 单列装料台标定。
- 四向检查要求秤端固定两码、量座四码和托具识别码都清楚。C6 同时核对盖上四片 C63。读取完整四向时可以通过 `--batch` 复核同一份原始称量表，报告保留各照片灰度内容和称量文件的摘要。仅凭照片不能断言同一实物、拍摄时间、紧固、真实质量或盖下内容。文件默认不覆盖，[合成结果](Examples/Results.json)不能作为现场记录。
- 程序按 [OpenCV ArUco 角点顺序](https://docs.opencv.org/4.x/d5/dae/tutorial_aruco_detection.html)识别码面，用 [solvePnP](https://docs.opencv.org/4.x/d5/d1f/calib3d_solvePnP.html)估计量座位姿，再按不同标记高度回投。阈值由这套模型的几何和合成样例选定，实机应逐项测试反光、污损、偏移与误判。

## 数字复算范围

| 资料 | 验证到哪里 |
|---|---|
| [十个 STEP](Readback.csv) 与[五个装料 STEP](Loading/Readback.csv) | 模型复读实体数与体积。螺纹简化为底孔或小径，按加工图制牙 |
| [装配配合](Fit.json) · [装料过程](Loading/Fit.json) | 14 种状态、四向、58,536 对候选，660 对精算。另验 34 步导柱、盒体、盖板和工具。没有实切和试插 |
| [桥板挠度](Bending.json) · [对比数据](Bending.csv) | 三档网格，每档 17 个静载工况。下挠最大约 0.01069 mm。只算桥板线弹性，未计支座、接触、实际秤和温度 |
| [镜头复算](Camera.json) · [标签回读](Print.csv) | 棋盘格按两个分辨率回读，20 幅模拟投影重算内参。标签 150、300、600 dpi 回读。均未用实物相机 |
| [Blender](Blender.json) | 850 帧、25 fps，12 个镜头。检查可见性、几何、转动前空座抬起及导柱螺距。紧固件在切换时就位，不模拟拧紧力矩 |

复算从仓库根执行。CAD 脚本会重新生成设计输出，建议在独立副本运行。依次运行 `python -m engineering.beam`、`beam_load`、`beam_fit`、`beam_art`、`beam_camera`、`beam_bend`、`beam_stage`，后续各模块均沿用 `python -m engineering.` 前缀。再用 Blender 5.0.1 执行下列步骤。最后运行 `python -m engineering.beam_book`、`python -m engineering.beam_test` 和 `python -m engineering.beam_photo_test`。

```powershell
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python blender/beam_scene.py -- all
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python blender/beam_check.py
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python blender/beam_oblique.py
```

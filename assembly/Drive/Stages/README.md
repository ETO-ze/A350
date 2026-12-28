# A350 Drive C6 装配工位

[44 页装配卡](A350-Drive-Stages.pdf) · [10 页穿线册](A350-Drive-Feed.pdf) · [A4 原寸对照](A350-Stage-Scale.pdf) · [工序记录空表](Record.csv) · [Blender 原工程](https://github.com/ETO-ze/A350/releases/download/drive-assembly-01/A350-Stages.blend)

适用 W01E、W30-F、C6 六槽盒和两块柜板。按一台领用。装配图与 [Drive 数字总装](../A350-Drive.step.zip) 共用坐标。实物尚未装配验证，图中咬合、吸取与悬挂均是名义位置。现场先隔离能源、释放残压、可靠承托各轴与工件，按实际夹具、工艺及防护条件安排作业。

H1 至 F4 可另用 [J45 四点定位架](../Jig45/)。[图册第 13 页](../Jig45/A350-J45.pdf#page=13)从架板开始，第 17 页说明怎样抽垫和退柱。另行备料，装妥后清点取下，避开后续走线和上料座。

## 直接找工位

| 手上的任务 | 装配卡 | 先判断什么 |
|---|---|---|
| 钢架、两层台面与两个换具座 | [O01–03](A350-Drive-Stages.pdf#page=1) · [右座](A350-Drive-Stages.pdf#page=35) | W22 从 W01E 底部装。右侧 D03 用孔 07、08，左侧用 09、10。柜板后挂。 |
| 主臂与法兰 | [O04–11](A350-Drive-Stages.pdf#page=4) · [基座罩](A350-Drive-Stages.pdf#page=36) | 两片罩离台合装。F5 先从 A61 背侧装支架。选用 D61 时保留 A62Q，量板撤下再装 Q61。 |
| 两路 CAN 和活动束 | [O12–15](A350-Drive-Stages.pdf#page=12) · [入口](A350-Drive-Stages.pdf#page=37) · [护甲](A350-Drive-Stages.pdf#page=38) · [M8](A350-Drive-Stages.pdf#page=39) · [整束](A350-Drive-Stages.pdf#page=44) | 肩端 M2V、M2D 分开。M3、M5 为总线远端。M6 在支线上。 |
| 相机与穿台导向 | [O16–19](A350-Drive-Stages.pdf#page=16) · [吊夹](A350-Drive-Stages.pdf#page=40) | V1 高座 H04，V2 短座 H05。两根成品线均连续。 |
| S2、FIO、CP01 与 CP02 | [O20–29](A350-Drive-Stages.pdf#page=20) · [电缆座](A350-Drive-Stages.pdf#page=41) · [八根柜间线](A350-Drive-Stages.pdf#page=42) | CP01-7 单用 FW6N。CA7 的 2、4 孔先背装，CP02-5 锁好后才由 1、3 孔装 TE。装 HA-V3 前核 CP02-7。 |
| T1、T2 和 C6 | [O30–34](A350-Drive-Stages.pdf#page=30) · [双吸盘](A350-Drive-Stages.pdf#page=43) | T1、T2 独立托住。试片为 64 × 52 × 1.6 FR4。C6 入站前回收装料导柱，另记实测质量和重心。 |

蓝色页号可以跳转。右上角浅色按钮给出前序工位。多个输入表示合并前分别装好的部件。按页前进即可走完一条顺序，独立件在合并前分开放置。**袋号只标领料位置。** 领料后按 O 页工序操作，查 CS 页逐孔核对。深红工序有待快换认可图的袋签，未确认的前序也会影响下游。试配、复核和实测栏由现场填写。

- [装配卡索引](Cards.csv) · [详图索引](Details.csv) · [114 道工序](Operations.csv) · [按工序领袋](Bags.csv) · [空白工位记录](Record.csv)
- [519 颗螺钉与接收件](Fasteners.csv) · [所有 2,054 个实体](Stages.csv) · [成机后工具遮挡](Access.csv) · [分袋与单孔记录](../Screws/)
- [逐针查接线](../Pins/) · [273 条连接](../Lines.csv) · [140 个下料号](../Cut.csv) · [五对改线](../Change.csv) · [接线与配气图](../Panel/)

## 现场查号

在仓库根目录执行。查表不连接设备。加 `--parts` 列出工位新增的 STEP 实体。袋签可直接键入或用裁出的单张本地二维码图片，图片识别依赖 OpenCV 与 Pillow。

```sh
python -m a350 stage O27
python -m a350 stage OP-F5 --parts
python -m a350 stage S110
python -m a350 stage H-D1-2
python -m a350 stage 07/HA-V3
python -m a350 stage --image label.png
python -m a350 screw CP01-7
python -m a350 pin X41.01
```

查 `H-D1-2` 可见 O19、S086 和穿台页 H08，需为 AHLOCK、AHUNLOCK、AH3 让位。查 `07/HA-V3` 可反查装上后影响 CP02-7。查 `S034` 可见 M01 四处轴线，必须等供方提供实际构型和安装顺序。共 27 袋、100 个位置受快换认可图影响。其余也需核到货件和装配工艺。未给出通用锁紧扭矩。

## 穿台和腕端的实物试样

先看 [H05](A350-Drive-Feed.pdf#page=5) 的 P0 截面。再打印 [A4 两页](A350-Stage-Scale.pdf)，关闭缩放，实量两轴校验线均为 50 mm。第一张从台上看，第二张绕水平 X 轴翻面从台下看。右上 K26 始终从出口看。所有彩色圆只用于辨认预留位置，开孔依据加工图。

| 临时状态 | 独立 STEP | 使用边界 |
|---|---|---|
| [H08](A350-Drive-Feed.pdf#page=8) 台下主束和两根检测线 | [底座 72 实体](A350-Stage-Base.step) | P0 出口 22 路，加 D1、D2。台下从 Z = −126 临时直下 130，柜端先不挂入。 |
| [H08](A350-Drive-Feed.pdf#page=8) 视觉口 | [相机口 20 实体](A350-Stage-Vision.step) | V1、V2 同样暂时直下。工具撤离后放弯，装上两只不同高度的吊夹。 |
| [H09](A350-Drive-Feed.pdf#page=9) 腕端 | [腕夹 26 实体](A350-Stage-Wrist.step) | K26 出口八路沿 +u 直出 80。核 K24 和 K26 的杆头通道。正式分线恢复 10 的直段。 |

临时长度取自尚未固定的自由端，**一律不增加下料**。青绿圆柱为留空检查体。三个文件只供试摆，不能据此采购或加工检查体。打印页与 STEP 均未模拟手、工具柄、额外接头、垂落、托架、变形或公差。先试样，核弯曲与实际支承。若线束本身不能这样成形，重新定工艺。

## 几何检验的范围

- [居中与关联](Checks.json)核对了 519 个帽下位置、519 个接收位置和 128 个随钉件。按垫片和轴线修正后在指定件的空间外包内核查。0.015 mm 为计算容差，不能代替螺纹量规、有效牙深或扭矩试验。
- 成机位姿的 654 个工具接触记录涉及 231 处。485 条对应后装件，102 条为独立工位，34 条要在线槽盖未扣时做，29 条要让开软线，4 条属于 M01 供应商装法。接触条数包含同一孔位的不同工具、抽钉和挡件。
- [工序重算](Solids.json)按装入先后打开十段线槽的盖，保留五根连续气管。对 75 mm 直杆与退钉头部做 [1,038 次探查](Trial.csv)，比较 1,893 对实体，剩余 [10 处需要让线](Shift.csv)。
- [直段试摆](Staging.json)再对 20 处螺钉做 60 次检查，另含台下 Ø9.2 × 118 和腕端 Ø6.5 × 90 的检查圆柱。34 段临时线与探针的最小外皮净距为 11.58 mm。这个数只适用于图示直段。P0 两个预留截面之间最小净距只有 0.15 mm，仍应按实际线径试穿。
- [直段坐标](Rests.csv) · [对探针净距](Clearance.csv) · [相邻线净距](Separation.csv) · [端面比对](RouteEnds.csv) · [STEP 回读](Fixtures.csv) · [分解图验证](Blender.json) · [打印文件校验值](Paper.json)

## Blender 与重建

打开文件后用场景选择器切换。01–34 对应 O01–34，35、36 为两张 H08，37 为 H09，38–47 对应 O35–44。第 1 帧方便分辨零件，第 2 帧复位到 STEP 坐标。两帧间的插值不可当作装入或运动轨迹。图中材料用于辨认。47 个场景用到 2,051 个总装实体，省去三处空口与检修留空，另有 34 个直段和 20 个检查圆柱。

下列命令在仓库根目录运行。使用项目 CAD、制图环境及 Blender 5.0。标注程序编译本地 C 文件，需要 `CC` 或 `ZIG`。中文字体见 [paper.py](../../../engineering/paper.py)。完整工程超过 Git 普通文件大小，原版随 Release 提供。

```sh
python -m engineering.screw_mesh
python -m engineering.station_dry
python -m engineering.station_slack
python -m engineering.station_fixtures
python -m engineering.station_views
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P blender/stage_scene.py -- save
blender -b --disable-autoexec blender/A350-Stages.blend --python-exit-code 1 -P blender/stage_verify.py
python -m engineering.stage_labels
python -m engineering.stage_leads
python -m engineering.station_tables
python -m engineering.stage_feed
python -m engineering.stage_book
python -m engineering.stage_test
```

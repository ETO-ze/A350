# MT4 · 六轴断电核线板

MT4 把机械臂线端的小触点引到两排大孔，拿表笔逐芯核对。**只在工作台检查已经与全部设备脱开的无源线束。** 没有供电、驱动、终端电阻或公共负极。测完拔掉。它是可选工装，独立于 S2、FIO1 和 Drive 采购工作簿。

[8 页装配与测量册](A350-MT4.pdf) · [临时端标 A4](Test/Labels.pdf) · [逐芯查线](Test/Terminals.csv) · [断电记录与命令](Test/) · [Blender 分解装配](../../blender/A350-MT4.blend)

![按实际制板文件贴图的 MT4 双区样板和托座](../../docs/images/MT4Bench.png)

## 选一块还是六块

| 使用方式 | 数量与装法 | 对应接口 | 装配 STEP |
|---|---|---|---|
| 单块轮流测 | 1 块 AB，装 J1、J2、J3 | 一次只接一个轴组。空闲区不接任何线 | [双区](Mechanical/MT4-AB.step) |
| 六端同时标识 | 5 块 A，每块只装 J1 | M1、M3、M4、M5、M6 | [A 版](Mechanical/MT4-A.step) |
| 六端中的肩轴 | 再加 1 块 B，只装 J2、J3 | M2V 电源和 M2D 通信独立 | [B 版](Mechanical/MT4-B.step) |

三种装法使用同一裸板。按 [BOM](Assembly/BOM.csv) 和[壳体中心位置](Assembly/Placement.csv)备料。X1、X2 是板上测试孔，两个固定耳也不单买。按 2026-12-28 的 [J1 商城参考](https://item.szlcsc.com/3596557.html) 2.13 元、[J3 商城参考](https://item.szlcsc.com/173071.html) 0.5382 元和 J2 预留 4 元，一块双区约 6.67 元，五 A 加一 B 共约 15.19 元。J2 未取得国内报价。以上只算插座，不含 PCB、托座、紧固件、线束、备件、加工和运费。

## 看准插合面

| ![接口局部](../../docs/images/MT4Contacts.png) | ![俯视测点](../../docs/images/MT4Face.png) |
|---|---|
| 黑座 J1 槽在下，信号在右。黄座 J2 有锁孔，斜边朝左。白座 J3 锁扣在上，尾脚在下 | 从元件面看，两排从左到右都为正、负、H、L。背面已按翻转方向另印标记 |

| 座号与选件 | 直视板座开口 | MT4 焊盘 → 测点 |
|---|---|---|
| J1 · [XT30PB(2+2)-M](https://datasheet.lcsc.com/datasheet/pdf/5f1674fd1db09ec4f5157c5e261dbc08.pdf?productCode=C3040128) | 大脚左正右负。小脚上 L 下 H | 正 1 → X1.1，负 2 → X1.2，H 4 → X1.3，L 3 → X1.4 |
| J2 · [XT30AW-M.G.Y](https://www.china-amass.com/public/upload/20240530/36ee77aa0c19633134b5fdf5179c5a85.pdf) | 斜边朝左，左负右正 | 右 1 → X2.1，左 2 → X2.2 |
| J3 · [BM02B-GHS-TBT](https://datasheet.lcsc.com/datasheet/pdf/6c69dfd9744c15167b2bdb9469440f45.pdf?productCode=C161690#page=2) | 锁扣在上，左 H 右 L | 1 → X2.3，2 → X2.4。3、4 是两个独立焊接固定耳 |

电机端按 [RobStride 261023 中文手册的插座图](../../wiring/Cell/)阅读。尤其是 [RS05 第 11 页](https://github.com/RobStride/Product_Information/blob/500f0ff470bcde4050efdabd37adabc5b977c3c9/%E4%BA%A7%E5%93%81%E8%B5%84%E6%96%99/CAN2.0/RS05/RS05%E4%BD%BF%E7%94%A8%E8%AF%B4%E6%98%8E%E4%B9%A6261023.pdf#page=11)与 [RS03 第 10 页](https://github.com/RobStride/Product_Information/blob/500f0ff470bcde4050efdabd37adabc5b977c3c9/%E4%BA%A7%E5%93%81%E8%B5%84%E6%96%99/CAN2.0/RS03/RS03%E4%BD%BF%E7%94%A8%E8%AF%B4%E6%98%8E%E4%B9%A6261023.pdf#page=10)。J1 采用电机功能编号。焊盘号、塑壳模号与 X 测点号分别核对。直视线端母头时，如保持相同上下方向，左右会互换。见图册第 2 页。

M2V 电机上的座为 XT30APW-M，工装改用直插带锁座，依据艾迈斯 2023V1 的 XT30AW-M 与 XT30UW-F 互配说明。普通 XT30UPB-M 缺锁扣窗。M2D 采用 JST GH 标准键位，焊盘图按安装面旋转 180°。电机手册只指明 GH 类别，**仍需拿原配线核键位、锁扣方向和每芯连续性**。插不进、异常松动或资料不一致时不要硬插或削键。夹具模型里的插座内腔、触点和螺纹只表达方向与包络。

## 制板与托座

- 完整解压本目录，在嘉立创 EDA 专业版 4.1.128 中打开 [A350-MT4.eprj3](A350-MT4.eprj3)，保留同级的 pcb、sch 目录。[单页原理图](Documents/Circuit.pdf) · [原生矢量图](Documents/Circuit.svg) · [制板包](Fabrication/A350-MT4-Gerber.zip) · [IPC-D-356A](Fabrication/A350-MT4.ipc)
- 裸板 72 × 48 mm，厚 1.6 mm，双层，外铜 1 oz。GTL 在上，GBL 在下。无内层、无过孔、无覆铜，4 只 Ø3.2 非金属化安装孔。J1 与 J2 大脚目标成孔 Ø1.90，J1 方形小脚用 Ø1.20 孔。孔位和尺寸先与供方样件、板厂公差比对。白字，图示红油和金色开窗，实际颜色及表面工艺按询价选。没有假定免费券。
- [元件面](Documents/Top.png) · [焊接面](Documents/Bottom.png) · [焊盘坐标](Documents/Pads.csv) · [8 条网络与长度](Documents/Networks.csv)。电气坐标从左上向下量，装配坐标从左下向上量。J3 先定位固定耳，复核壳体后焊两脚。J1 和 J2 从背面手焊，方形孔环为正。**两种电源座的正脚位置相反。**
- 托座 [MTB.step](Mechanical/MTB.step) · [MTB.stl](Mechanical/MTB.stl) · [紧固表](Mechanical/Fasteners.csv) · [焊点净空](Mechanical/Pads.csv)。另备每卡 4 套 M3×12 内六角圆柱头螺钉、3.2×7×0.5 垫片、对边 5.5 厚 2.4 螺母。先用绝缘 PETG 或 PA12 试做，核验翘曲和螺母窝。坐落平整后交叉轻锁，线端单独支撑。
- [装配检查](Mechanical/Check.json)按 2.4 mm 深焊脚包络检查 14 处孔，最小侧隙 1.05 mm。AB 共 28 个实体，378 对包围盒筛查，41 对进入布尔求交，名义无体积重合。四个 STEP 重读通过，STL 封闭。未实测插拔力、焊脚堆高或板挠度。

![MT4 机械分解图，焊接应在固定前完成](../../docs/images/MT4Order.png)

## 复核边界

[原生检查与 Gerber 重建](Documents/Checks.json)显示同步后未移动图元，保存、关闭和重开后 ERC、DRC、飞线各为 0，18 个焊盘与 IPC 一致，8 网无开路或合并。最小铜间隔 0.30 mm，最小孔环 0.25 mm，最近丝印距阻焊开窗约 0.289 mm。仅为数字文件结果。

Blender 第 1 帧看总成，第 36 帧看插座，第 61 帧看拆分，第 96 帧看正视。六张 Gerber 纹理已打包。[重开检查](Mechanical/Scene.json)覆盖六个姿态帧。[重建说明](source/)包括 CAD、制板文件、三维、图册和离线测试。

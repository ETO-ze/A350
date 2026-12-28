# 从两条 CAN 到六个关节

全套取 [Drive 整站](../../assembly/Drive/) · [接线与试装册](../../assembly/Drive/A350-Drive.pdf) · [273 条端点](../../assembly/Drive/Lines.csv) · [140 个备料键](../../assembly/Drive/Cut.csv) · [整站动画](../../blender/A350-Drive.blend)。

S2 的 J14 接 C01，J16 接 C02。两路各有两个 Y 分接。每处 H、L 分开压接并分别绝缘。先核实际接头针位、内置终端和线规，再裁首件。夹座 STEP 与 STL 按毫米。安装件在整站内已有一套。

| 位置 | 从哪来 | 支线或终点 | 去哪 | 夹座和装配图 |
|---|---|---|---|---|
| [Y11](Y11/) | C01-A | C01-S1 去 M1 | C01-B | K17Y 和 K17Z · [底座配装](Y11/A350-Y11.pdf) |
| [Y12](Y12/) | C01-B | C01-S2 去 M2D | C01-C | K19Y 和 K17Z · [肩部](../../assembly/Drive/A350-Drive.pdf#page=7) |
| [肘部](M3/) | C01-C | M3，核 RT1 | 到此结束 | [三条固定尾线](../../assembly/Drive/A350-Drive.pdf#page=8) |
| [Y21](Y21/) | C02-A | C02-S1 去 M4 | C02-B | K23A、B、C · [随动夹](../../assembly/Drive/A350-Drive.pdf#page=9) |
| [Y22](Y22/) | C02-B | C02-S2 去 M6 | C02-C 至 M5，核 RT2 | K16Y 和 K17Z · [前臂](../../assembly/Drive/A350-Drive.pdf#page=11) |

![肘后的随动双槽夹](../../docs/images/DriveRoll.png)

## 先对线，再合盖

- 按 [第 03 页](../../assembly/Drive/A350-Drive.pdf#page=3)逐芯查 AX-01 至 12、CN-01 至 22。动力每轴各走一对，第二轴分别有 M2V 电源和 M2D 信号口。插头内的针脚及压接结构以实物和厂图为准。
- 按 [第 04 页](../../assembly/Drive/A350-Drive.pdf#page=4)查毛坯。C01-S2、C01-C、C02-S1、C02-B 和 C02-S2 比九组 Q1-C 更长。Y11、Bus1 和 Y21 等子目录里的局部增减表只适用于分阶段改装。
- 分支线的 Shape.csv 用本地坐标给出参考弧长站位。Y21 的 [五组姿态](Y21/Datums.csv)与 [放样点](Y21/Jig.csv)使用 S21 坐标。Y22 的 [五组放样](Y22/Jig.csv)使用 L22。区分曲线长、毛坯长和可移动余量。
- Y22 固定在前臂，通往 M6 的 AX-11、AX-12 和 C02-S2 要活动。查验时隔离电源、气源，消除残压，独立托住各轴，在台外工装上先量线径、弯曲与端部位置。

| 肩部 M2V 和 M2D 分开 | 前臂 M5 和 M6 分开 |
|---|---|
| ![Y12 固定夹](../../docs/images/DriveShoulder.png) | ![Y22 活动出口](../../docs/images/DriveWrist.png) |

在仓库根按端点追线，`--direct` 只查直接连接，省略时展开同一网络。

~~~sh
python -m a350 wire --drive M6.H
python -m a350 wire --drive Y12L.3 --direct
python -m a350 wire --drive AX-03 --direct
~~~

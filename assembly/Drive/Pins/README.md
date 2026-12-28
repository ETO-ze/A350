# 从一只插头查到另一端

[41 页 A3 接线册](A350-Drive-Pins.pdf) · [A4 两板原寸图](A350-Tray.pdf) · [四页柜版线标](../../../wiring/Cabinet/A350-Cabinet-Tags.pdf) · [59 根盒内线记录空表](Bench.csv)

以新制的 R01-V 开盖托盘为准。操作者靠近前排端子，纸面上方朝后排。左边 S2 相对原 PCB 图逆时针旋转 90°，右边 FIO 保持原向。A4 横打选原尺寸，量横竖两个 50 mm 校尺。纸样可放在工作台旁比对。红框按器件外形包络绘制，定位焊盘用小红方块找一脚。纸样不用于钻孔。

| 手上有什么 | 从哪页查起 | 电子表 |
|---|---|---|
| 只知道板名或哪个插座 | [S2 第 2 页](A350-Drive-Pins.pdf#page=2)和 [FIO 第 3 页](A350-Drive-Pins.pdf#page=3)按装机朝向排布，点束号进入接线卡 | [26 个口的 77 个焊盘、网络与方向](Pins.csv) |
| 做一根两头带插头的线 | [第 4 至 15 页](A350-Drive-Pins.pdf#page=4)看线入口、对插面、胶壳、端子、芯色和长度。点线号查对应端标 | [盒内线记录](Bench.csv) · [线端配套](../../../wiring/Mates.csv) |
| 端子排已有标号 | [第 16 至 18 页](A350-Drive-Pins.pdf#page=16)分开看托盘 44 位、柜装 X51 的 16 位以及外侧留空位 | [内外侧去向](Through.csv) · [X51](../../../wiring/Cabinet/X51.csv) |
| 手边有线号或标签 | [第 19 至 33 页](A350-Drive-Pins.pdf#page=19)查 273 条线、管与排气要求。柜版标签位置 1-05A 表示第 1 页第 5 行左侧的一对。左签为 A 端，右签为 B 端 | [页码、标号、下料号](Index.csv) · [原始逐芯数据](../Lines.csv) |
| 从卷料开始 | [第 34 至 41 页](A350-Drive-Pins.pdf#page=34)查 140 个下料号和 25 行散料。针脚页的 59 条盒内短线单独备料 | [按号领取](Cut.csv) · [完整下料说明](../Cut.csv) · [现场记录](../CutRecord.csv) |

## 按装配姿态看散胶壳

[H01](A350-Drive-Pins.pdf#page=4) 两端都接 J9。同号直连，左边 SH 间距 1 mm，右边 PH 间距 2 mm。S2 J9 装进托盘后一脚在左，FIO J9 一脚在上。先用实物键位确认散胶壳正对板座，标出朝后排的边。站在胶壳出线面看针序。**保持这条边朝上，绕纸面内的 +Y 轴左右翻面**，看与板座相接的孔口。原来水平的针序左右交换，竖直的针序仍按原上下方向。若改为上下翻转，要重新取向。圆点只标颜色。图中没有画锁扣和弹片结构，SH 两片固定焊片不进胶壳。KF350 螺钉端子只给俯视顺序。

装好一只样头后，用确认过针号的配对件核对方向。拿到的壳体或端子料号有变更时先核制造商图纸。H01 选 28 AWG，绝缘外径 0.70 至 0.75 mm，两端分别用 SSH-003T-P0.2-H 和 SPH-004T-P0.5S。其他 PH 和 XH 使用 24 AWG，项目选线外径 1.05 至 1.14 mm。这些外径由已有走线空间和端子适配范围共同确定。端子资料见 [JST SH 第 2 页](https://www.jst-mfg.com/product/pdf/eng/eSH.pdf#page=2)、[PH 第 2 页](https://www.jst-mfg.com/product/pdf/eng/ePH.pdf#page=2)及 [XH 第 3 页](https://www.jst-mfg.com/product/pdf/eng/eXH.pdf#page=3)。剥线、压接高度、线材结构和拉力用对应的制造商工艺图和首件记录，不能从针距推算。

## 一条线怎么追

在 FIO.J1.1 找到棕色 I01-1，盒内长 140 mm，在 X41.01 内侧落线。外侧 TX-20 长 700 mm，到 X51.09I。过同一端子的 F 侧后，走 SA09 到 PS1.1。SA09 与 SA10 共用 HA-PS1 的 865 mm 护套，黄绿芯 EQ-04 留给现场独立保护联结。三条记录只领一根护套。

有八个托盘端位到原理图终点前还要经过 X51。表中“实际下一端”给当前这根线的对端，“设备端”给过 X51 之后的目标。X51.14I 和 X51.15I 两端出现同一根 VL-18，只取一次。X31.03 和 X41 的七个留空位仍有盒内线。不要擅自跨接。V2.2 同时出现在电气和气路，查 E 与 P 各自的记录。

~~~sh
python -m a350 pin S2.J9
python -m a350 pin X41.01 --page 17 --image build/X41.png
python -m a350 pin TAG-1-05A
python -m a350 pin X51.09F
python -m a350 pin V2.2 --family AIR
python -m a350 pin V2.2 --family CP
python -m a350 pin LINE-25
python -m a350 wire M6.H --drive
~~~

命令只读本地数据。先看 `leads` 直接命中的行，再看 `related` 留出的相邻线段，`through` 和 `x51` 给出端子两侧。针序图中 `entry_towards` 和 `mating_towards` 是针号增加方向。图片只写新 PNG。成品线保留原接头，接线前核对实物标记和逐针通断。机上试装前隔离电气、气源、释放残能并独立承托。离机样线须与设备完全断开，另见 [MT4 无源测试](../../../hardware/MT4/Test/)。保护设计、功能回路和现场安全验收另行记录。

## 复建

完整工程环境运行 `python -m engineering.pin_book`，随后运行 `python -m unittest engineering.pin_test engineering.drive_test`。图册从板上焊盘、封装、引脚表、托盘变换、端子位置和 Drive 线表重新生成。脚本逐格读取旧柜版 PDF 的 530 张标签，复核线号与两端方向，再量原寸图的板间距和一脚位置。[核对记录](Checks.json)只反映电子文件的一致性。

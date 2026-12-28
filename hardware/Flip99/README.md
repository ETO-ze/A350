# Flip99 · S2 与 FIO1 共用的翻板工装

板卡先平放在底框上，检查两处板角。需要翻面时换上长柱和上框。这样不用拿插座当支点，也不用为了夹持改 S2 和 FIO1 的板边。每次只装一块板。**仅供断电装配定位、冷态试走和目检。** 加热台、回流和热风作业前取下工装。它不随机械臂运动，也不替代 B99 搬运框。

![S2 正面装在双框内](../../docs/images/Flip99S2.png)

## 工作台先打开哪份

| 操作 | 文件 | 直接翻到 |
|---|---|---|
| 加工一套框板 | [13 页装配册](A350-Flip99.pdf) · [DXF](Frame/F99-01.dxf) · [STEP](Frame/F99-01.step) | 第 2 页给尺寸，两件同图。第 3 页核轴向尺寸 |
| 装入元件 | [32 页定位册](A350-Flip99-Populate.pdf) · [位号索引](Access/Index.csv) | 第 1 页按区域跳转，末尾按位号反查。第 18、19 页专列 S2 背面电阻 |
| 核实尺寸 | [5 页 A4 原大核对纸](A350-Flip99-Scale.pdf) | 第 1 页框板与脚垫。第 2、3 页 S2。第 4、5 页 FIO1。先量横竖 100 mm 标尺 |
| 查背面哪一脚 | [S2 背视](A350-Flip99.pdf#page=6) · [FIO1 背视](A350-Flip99.pdf#page=7) · [逐脚索引](Access/Through.csv) | 点位号跳到第 10 至 13 页。点红色焊脚编号回到所在板图 |
| 检查真实支承和工具 | [试装空表](A350-Flip99.pdf#page=9) · [两处细节](A350-Flip99.pdf#page=8) | 先试等厚样片。按角复核平面度、脚垫、垫圈、螺纹与周边元件 |
| 看换面路线 | [动画 26 秒](../../simulation/A350-Flip99.mp4) · [中文](../../simulation/A350-Flip99.zh.srt) · [原生场景](../../blender/A350-Flip99.blend) | 8.88 秒起翻 S2，14.08 秒看长槽，17.56 秒起翻 FIO1，22.76 秒看 Q1 |

打印装配册与定位册用 A3 横向。A4 核对纸按原始大小打印，关闭居中缩放和镜像。角位 SW、SE、NE、NW 一直用正面命名。从背面看，纸面左下方的角标是 SE。

## 两种装法

| 组合 | 实体和用量 | 目的 |
|---|---|---|
| [单框](Assembly/F99-Low.step) | 25 件。长柱和上框暂不装，借四颗上螺钉从正面压住垫圈 | 正面空间大。先处理 S2 的 C65.1、J7.4 和 J7.5 |
| [双框](Assembly/F99-Both.step) | 共 34 件。两块相同框板、四短柱、四长柱、八垫圈、八螺钉、八脚垫 | 确认插装件不会脱落后手扶两框，离台绕南北方向翻转 |
| [装 S2](Assembly/F99-S2.step) · [装 FIO1](Assembly/F99-FIO.step) | 双框分别与一块板和 366 或 144 件名义外形组合 | 核干涉。器件采用占位外形，STEP 不含伸出引脚。动画中的引脚只表示位置 |

[备料和原厂链接](Assembly/Parts.csv) · [逐件坐标](Assembly/Instances.csv) · [螺钉旋入量](Assembly/Stack.csv) · [脚垫定位](Frame/Stations.csv)

框板建议 6061-T6 铝、深红阳极氧化。钢色螺钉和金色字沿用整机配色。[顶框字](Mark/F99-Top.svg) 与 [底框字](Mark/F99-Base.svg) 按外侧视图作可选标识，切削时只用 F99-01，不加工脚垫定位圆。框板外缘 138 × 138，厚 3，四孔直径 3.6，中心距 91.8。加工图的原点在毛坯左下，装配 STEP 的原点在 PCB 左下，XY 相差 19.5。装配时板背 Z = 0，正面 Z = 1.6。

- 先把下框与 [12 mm 双内牙柱](https://www.ettinger.de/en/p/standoff-nickel-plated-brass-f-f-af5.5x12-thread-m3-full-length/005.03.123) 空配。两面各放 [0.5 mm 垫圈](https://www.ettinger.de/en/product-datasheet/c5dcdb2d0683185c7b28bd866cf66165/create#page=1)。单框用 [M3 × 8 圆头螺钉](https://www.westfieldfasteners.co.uk/Bolts-Screws-Metric/Socket-Head-Button-Dome-Screw-M3x8-A4-Stainless.html) 从正面压垫圈，短柱两端螺钉间名义余量 1.6。
- 装上框前逐角用 [25 mm 内外牙柱](https://www.ettinger.de/product-datasheet/73d9a7c39b9c346f71cd3ffc1765f952/create#page=1) 换下压板螺钉。外牙向下穿 2.6，标称旋入 3.4。两端共孔余 3.6。上螺钉穿过框板旋入 5，距长柱内牙标称终点余 2。实物另查牙口、倒角、压缩和顶底。四角不能自然对孔时先卸下排查。
- [SJ5003 半球脚垫](https://www.3m.com/3M/sl_SI/p/d/v000057346/) 贴两框外面。双框高 55.8。按名义外形翻面平放，S2 正面元件距台面最小 19.9，FIO1 最小 11.4。实测要含胶层、板翘、所有凸起和脚垫受压量。

![背面方向示例，S2 USB-C 朝北](../../docs/images/Flip99Rear.png)

## 离线查焊盘

在完整工程根目录运行。便携包解压后将 `python -m a350 pad` 换成 `python pad.py`。只查本地文件，无需联网、第三方库或控制器。也可以把 `--json` 输出交给本机 agent 做定位。查询命令不会修改 PCB、发送指令或生成贴片机坐标。

```powershell
python -m a350 pad S2
python -m a350 pad S2 J7.4
python -m a350 pad S2 J6 --face back
python -m a350 pad S2 J6.13 --json
python -m a350 pad S2 R73.1
python -m a350 pad FIO1 --near 89.79 13 --face back
python -m a350 pad FIO1 --net GATE1 --json
```

- 默认按工作面给坐标。通孔默认从背面看。用 `--face front` 或 `--face back` 按面筛选。各面都以所见左下角为原点，X 向右、Y 向上。背面 X 等于 99 减正面 X。每面均保持北端向上。
- 坐标反查必须给面别，按中心距离列三个候选。网络列出该板同名焊盘。`page`、`row` 指定位册，`scale_page` 指 A4 纸。通孔的 `rear_card` 给出背视总图及逐脚页、列、行。`x_mm`、`y_mm` 是所查面中心。`work_face` 和工装间隙始终按选定操作面计算。
- 例如 S2 的 J6.13 属于 GND。顶视 X = 73.325，背视 X = 25.675，Y = 92.71。前端为 0.6 × 1.7 长槽。背视试探点 X = 25.245，距孔心向左 0.43。孔心、焊环试探点和贴片坐标是三类不同数据。
- FIO1 背面 (89.79, 13) 是 Q1.1，接 GATE1。顺着这一排向左依次是 RET1 和 0VF。正面印字方向与漏极金属背板按原图核对。
- 未知板名、错面、坐标越界和索引或输入板文件不匹配均返回退出码 2。`--json` 下查询错误写到标准错误。检索前会核对 [索引摘要](Access/Files.json) 和该板的原始制造数据。

## 制板资料和试装限制

| 单板 | 原理图与 PCB | 制板与备料 |
|---|---|---|
| S2 | [专业版工程](../S2/RoboBridge-G4-S2.eprj3) · [原理图](../S2/sch/RoboBridge/Control.esch2) · [PCB](../S2/pcb/PCB1.epcb2) | [六层 Gerber](../S2/Fabrication/RoboBridge-G4-S2-Gerber.zip) · [BOM](../S2/Assembly/BOM-All.csv) · [贴片坐标](../S2/Assembly/CPL-SMT.csv) |
| FIO1 | [专业版工程](../FIO/A350-FIO1.eprj3) · [原理图](../FIO/sch/FieldIO/Control.esch2) · [PCB](../FIO/pcb/PCB1.epcb2) | [双层 Gerber](../FIO/Fabrication/A350-FIO1-Gerber.zip) · [BOM](../FIO/Assembly/BOM.csv) · [贴片坐标](../FIO/Assembly/JLC-CPL-SMT.csv) |

板厚均为 1.6 mm，板边均为 99 × 99 mm。S2 从上往下为 GTL、G1、G2、G3、G4、GBL。FIO1 只用 GTL、GBL。两个制板包分别使用。S2 的 344 个贴片位置含混装 J6，另有 22 个直插件。FIO1 是 111 个贴片位加 33 个直插位。原生工厂坐标仍采用统一顶视基准。J6 和 15 个 SH 插座对照 [吸取中心记录](../S2/Assembly/Center-Review.csv) 核对吸嘴、料带和底库。U10 为 LGA，装完后另查底部焊点。

[S2 全部焊盘](Access/S2/Pads.csv) · [FIO1 全部焊盘](Access/FIO/Pads.csv) · [S2 背面试探点](Access/S2/Approach.csv) · [FIO1 背面试探点](Access/FIO/Approach.csv)

- [装配计算](Assembly/Checks.json) 检查名义实体。上框与理想垂直量规在 C65.1、J7.5 以及两个独立开窗处冲突，J7.4 余量也仅 0.00468。故正面优先单框，背面用双框。
- [接近计算](Access/Checks.json) 的背面模型按 10 mm 露脚、0.8 mm 焊点占位和七级截面试探，轴线与法线夹角 24°。方位角从背视向右起逆时针量。J6 四槽余量最小，触点距可用铜边余 0.018，距障碍余 0.028。手持误差、热变形、工具轮廓和实际露脚未经验证。需拿实物冷态试走。
- [定位册回读](Access/Print.json) 与 [装配册和实尺寸纸回读](Access/Readback.json) 对照的是文件内的文字、图元、坐标和跳转。打印误差、加工精度和实际能否焊接须实测。

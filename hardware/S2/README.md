# RoboBridge G4 S2 · 六层四轴控制板

这块 99 × 99 mm、成品厚度目标 1.6 mm 的控制板用于实验室机器人或四轴试验台。STM32G474VET6 给四套外置驱动器发指令，接收 ABZ 编码器与限位信号。板上还有两路 CAN、一路 RS-485、数字和模拟 I/O、惯性传感器与 8 MiB Flash。逻辑侧用 12 V 或 24 V 直流供电，接口共地。

**S2 采用双面装配。** 338 件在正面，28 颗 0805 电阻在背面。S1 与 S2 的安装孔、连接器位置和引脚网络一致，可以沿用线束。请把同一版的裸板、钢网、坐标和物料表配套使用。已经投板的 S1 请按 S1 装配。

[看两版局部对照与走线](Compare.html)　·　[查位号和焊接进度](Inspect.html)　·　[查看接线与上电手册](Documents/RoboBridge-G4-Guide.pdf)

![左边为 S1 正面，中间为 S2 正面，右边为 S2 背面](Review/Changes.png)

## 我该打开哪个文件

| 目的 | 文件和用法 |
|---|---|
| 查看整板 | [正面](Review/Top.png) 与 [翻板后的背面](Review/Bottom.png) 均保持 USB-C 朝上。另有 [正面裸板](Review/Bare.png) 与 [背面裸板](Review/Bare-Bottom.png)。图为工程示意 |
| 编辑工程 | 完整解压后，从嘉立创 EDA 专业版打开 [RoboBridge-G4-S2.eprj3](RoboBridge-G4-S2.eprj3)，保留相邻的 pcb、sch 目录。验证使用专业版 4.1.128 |
| 核对电路 | [12 页原理图](Documents/RoboBridge-G4-Schematic.pdf) · [布线与铜层图](Documents/Routing.pdf) · [布局分析与几何复核](Documents/Layout.md) |
| 下单前准备 | [制板参数与层序](Fabrication/README.md) · [仅供制板的 Gerber 压缩包](Fabrication/RoboBridge-G4-S2-Gerber.zip) · [电测网表](Fabrication/RoboBridge-G4-S2.ipc)。整套工程压缩包请勿当作 Gerber 上传 |
| 买料与焊接 | [采购表](outputs/01a2a89d-0098-7660-9391-87e01693b167/RoboBridge-G4-S2-BOM.xlsx) · [装配说明](Assembly/README.md) · [装配图](Assembly/Assembly-Map.pdf) · [背面清点表](Assembly/Back-Checklist.csv) |
| 核对接口 | [针序表](Documents/Connector-Pinout.csv) · [MCU 引脚](Documents/MCU-Pinout.csv) · [线束核对](Assembly/Wire-Checklist.csv) · [双端标签](Assembly/Wire-Labels.pdf) |
| 装入底盘 | [安装图](Mechanical/Mounting-1to1.pdf) · [DXF](Mechanical/Mounting-mm.dxf) · [两面器件 STEP 包络](Mechanical/RBG4-S2-Envelope.step) · [各位号高度](Mechanical/Envelope.csv)。模型不含剪脚、焊锡、插头和线束 |
| 首板验证 | [断电至带载的检查表](Documents/First-Article.csv) · [无动力监测固件](BringUp/README.md) · [离线复核](Checks/README.md) · [文件校验值](SHA256SUMS.txt) |

可在本地浏览器打开 Inspect.html。输入 R73 或 R81 可直接定位背面电阻，输入 U3、J33 或 R82 可回到正面。焊接清单按面分组，手工勾选后请导出进度。Compare.html 提供同位置局部装配图和制造铜层对照，可选择“输出电阻”或“X 轴反馈”联动放大。底层铜图采用正视投影，背面装配图已镜像。

## 选这版的理由

- 电阻焊盘至编码器座外壳的名义间隙从 0.47 mm 增至 3.00 mm。U16 与 U17 之间的 8 颗下拉电阻由 0603 换为 0805。所有接插件、开关、芯片和电容的位置均保持。
- 按 2026-12-25 的参考资料和预留单价，单板 77 个料号共约 351.17 元。未计入 PCB、钢网、贴装、线束、运费和调试设备。双面机器贴装请另询加工费，手焊时可用烙铁处理背面。
- 若希望只做一次顶面贴装，或底部需要紧贴支撑面，S1 更省工。S2 适合可以架空安装且常需调试返修的场合。两版都需要给通孔焊脚留空间。

## 第一次上电

**先断开外部驱动、负载及 J20，J13、J15、J17、J19 全部置 OFF。** 先逐项检查方向、短路与背面安装净空，再从 J1 用限流电源验证 12 V 工况和各电源轨。USB-C 不向主板供电。每轴选一种匹配的外置驱动输入，电机动力线另接驱动器。外部系统需要独立断能，板上逻辑使能与限位不承担急停功能。

工程已做文件级检查，尚未实际打样、焊接、上电、带载或做电磁兼容测试。随包程序只用于首板诊断，运动闭环与通信应用须另行开发。最终用券、阻抗和工艺以板厂审核为准。

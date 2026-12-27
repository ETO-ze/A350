# A350 FIO1 · 气动与状态接口板

![顶面 Gerber 预览](Documents/Top.png)

FIO1 配合 RoboBridge G4 S2，读 8 路 24 V PNP 或干接点信号，驱动 4 路 24 V 直流负载。阀线圈走独立的 J16 供电。光耦两侧在本板保持分网，系统允许共地。该板不具备安全隔离等级，不能接 48 V 关节电源、直接带电机或作为安全控制器。

| 入口 | 用途 |
|---|---|
| [A350-FIO1.eprj3](A350-FIO1.eprj3) · [原理图](sch/FieldIO/) · [PCB](pcb/PCB1.epcb2) | 保持目录完整，嘉立创 EDA 专业版 4.1.128 从 eprj3 打开本地工程 |
| [四页 A3 电路图](Documents/FieldIO.pdf) · [SVG](Documents/FieldIO.svg) | 同一张电气页分成四个功能区，PDF 分页方便手工检查 |
| [Gerber 制板包](Fabrication/A350-FIO1-Gerber.zip) · [IPC 网表](Fabrication/A350-FIO1.ipc) | 两层、99 × 99 mm、板厚 1.6 mm。生产文件与 S2 分开 |
| [全板 BOM](Assembly/BOM.csv) · [全板坐标](Assembly/Placement.csv) | 144 件，按单板用量预留 ¥84.60。单价是备料预算。手焊和实采按 MPN 核对 |
| [SMT BOM](Assembly/JLC-BOM-SMT.csv) · [SMT CPL](Assembly/JLC-CPL-SMT.csv) | 仅顶部 111 个贴片位。另有 33 个直插件。贴装前看预览，特别核对二极管、LED 和 U9 的角度 |
| [端子表](Documents/Connector-Pinout.csv) · [逐引脚网络](Documents/Pin-Net.csv) | 端子表从板左下角量，逐脚网络表的 Y 从板上边量，单位为 mm |
| [反面图](Documents/Bottom.png) · [外形包络](Mechanical/Envelope.csv) · [复核记录](Documents/Checks.json) | 反面图按从背面观察翻转。器件包络不含对插件、线束和拆装余量 |

## 制板与装配

FR-4 双面，外层铜标称 1 oz，成品板厚 1.6 mm，红阻焊白字为选色。图中金色表示开窗。4 个非金属化孔 Ø3.2，中心距两侧各 3.6。GTL、GBL 为上下铜层，GTO、GBO 为上下丝印，GTS、GBS 为上下阻焊，GTP 为顶面钢网，GKO 为板框。通孔 DRL 已含 23 个过孔，原生 CAM 重复输出的过孔子集未放入下单包。无需再加一份钻孔文件。

先焊 U9 和贴片阻容，再焊小信号二极管、指示灯、电源二极管和 TVS。D1–D8、D17–D28、D33、D34 的色带靠近白线，LED 白线为阴极。U1–U8、U10–U13 的 1 脚对应圆点和方焊盘。C3 正极入方孔。Q1–Q4 印字面朝负载接口，背面金属片分别是各路漏极，不接共用金属散热条。最后装接插件和电解，剪脚并检查板底。

## 配线

| 标号 | 引脚顺序 | 接哪里 |
|---|---|---|
| J1–J8 | 1 P24，2 输入，3 0VF | 依次为锁紧气压、解锁气压、T1 编码、T2 编码、爪闭、真空、爪开、独立锁定确认。干接点仅跨接 1、2 |
| J9 | 1 GND，2 VEX，3 载入，4 时钟，5 串入，6 串出 | S2 J9 直序，SH 1.0 转 PH 2.0，线长目标 ≤150 mm。VEX 为 3.3 V |
| J10、J11 | 1 VLOAD，2 低侧 A，3 低侧 B | 分别接 S2 J21、J22，PH 三芯直序。S2 J20 单独接 24 V。勿把 VLOAD 接到 P24 |
| J12–J15 | 1 P24，2 开关负端 | 解锁、张爪、真空、照明使能。PH2，单路 ≤0.2 A，合计 ≤0.8 A。选直流线圈，照明接低功率使能负载 |
| J16 | 1 +24 V，2 0VF | 稳压 24 V ±5%，支路限流并在进板前串外部直流保险。上游保护需匹配导线、负载和短路电流 |

传感器八路供电合计设计不超过 240 mA，含板上输入电流。24 V 输入经过两只 1.5 kΩ、1206、0.25 W 串联电阻，按 25.2 V 和 LED 压降 1.0 V 估算每只约 0.098 W。4.7 kΩ 分流电阻用于抑制漏电误触发。选输出漏电 ≤0.1 mA 的传感器并实测阈值。

[TI SN74HCS165](https://www.ti.com/lit/ds/symlink/sn74hcs165.pdf) 稳态载入为高、时钟为低。拉低载入后恢复高，每次先采样 QH，再给上升沿。依次读 H 到 A，对应 J1 到 J8，低有效。再读八位串入挑战值，交替 0xA5 和 0x5A 检查链路。仍需逐个验证输入。S2 J13 只影响缓冲许可，无法作为 CAN 急停。

四路命令经 [EL816C-F](https://www.lcsc.com/product-detail/C181881.html) 和栅极限压驱动 [FQP30N06L](https://www.onsemi.com/download/data-sheet/pdf/fqp30n06l-d.pdf)。线圈并联续流二极管，关断后需实测释放时间。无逐路电子限流或短路诊断，外部保护必需。禁止 PWM。压力正常、编码接通和机械锁销确实到位是三个不同状态。没有独立确认时禁止自动提走工具。不得短接 J8 模拟锁定。

## 首件

1. 断电测 P24 对 0VF、VEX 对 GND 和各驱动输出。确认在未接线的 FIO1 上，0VF、GND 及两组 VLOAD 相互不短接。
2. 只接逻辑，依次测试时钟、回读和开路状态。限流上电 J16，查 D35 和 C3 两端极性，再用可控信号逐路验证。
3. 不接气源和关节，先用 2.4 kΩ、≥0.5 W 假负载检查 J12–J15。量 VGS，确认灯灭时无导通、通道互不串扰，断开 S2 后输出回到关断。插拔前断电。
4. 真实负载单独测试释放延时、温升、供电跌落和线束抖动。联动前另验外部联锁、保持、防坠和人员防护。

专业版 ERC、DRC 与飞线在保存后重新打开检查。另从 CAM 解析铜、孔和开窗，核对 84 个工作网络、U9.7 空脚、344 个焊盘和 IPC 坐标。见 [Checks.json](Documents/Checks.json)。未实物通电。

[生成源](source/) · [JST XH](https://www.jst-mfg.com/product/pdf/eng/eXH.pdf) · [JST PH](https://www.jst-mfg.com/product/pdf/eng/ePH.pdf) · [C3 外形](https://industrial.panasonic.com/ww/products/pt/aluminum-cap-lead/models/EEUFR1H470)

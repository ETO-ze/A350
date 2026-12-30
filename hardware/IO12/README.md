# IO12 · 给 S2 和 FIO1 配一张按键试验台

装好两块板后，先把它们放到独立台架上。按下 S1，可以从 FIO1 的 D9 一路查到串口报告的第一个输入位。按下 S11，则能沿着第三路先导、模拟负载和光耦回到 S2 的第三个 DI 输入。IO12 只检查这两类通路。它是可复用的调试工具，整机运行前应拆净全部测试线。

[28 页加工与接线册](A350-IO12.pdf) · [A3 原大核对](A350-IO12-Scale.pdf) · [A4 线标和记录](A350-IO12-Wire.pdf) · [装配体 STEP](Bench/STEP/IO12-Bench.step) · [56 秒装配与回读动画](../../simulation/A350-IO12.mp4) · [Blender 源场景](../../blender/A350-IO12.blend)

**试验条件**　台架与整机分开，先隔离并确认电气、机械、气动残余能量已处置。停电换线，移走两路 CAN、所有关节、驱动、阀、气源、灯具和真实工具。下排键可直接触发 FIO1。它的四个输出端只能接本板模拟负载。禁止把按键当成真实联锁，也不能靠本试验判断 S2 输出级、急停、制动、负载能力或工具锁定。

## 先按工序取资料

| 顺序 | 图册 | 做法 |
|---|---|---|
| 1 | 第 2 至 5 页 | 焊三块独立的板。按各板说明检查短路、极性和板上电源。S2 的原始诊断程序只供单板检查，做 IO12 时使用下文的 ReadOnly。 |
| 2 | 第 6 至 9 页 | 取 [B01 至 B05](Bench/STEP/) 的五个单件，按[钻孔表](Bench/Bores.csv)、[投影和方向](Bench/Views.csv)、[DXF](Bench/DXF/)加工。B03 和 B04 各有辅助投影，按件数领料。 |
| 3 | 第 10 至 14 页 | 执行[逐芯表](Wiring/Cores.csv)，[下料](Wiring/Lengths.csv)、[压接](Wiring/Plugs.csv)、贴签、离板测 126 项。核对合格再装到台架。 |
| 4 | 第 15 至 21 页 | [配件表](Bench/Stand-BOM.csv)配[螺钉栈](Bench/Fasteners.csv)。先立架和后板，K12 至 K15 穿四槽并在前方留散端，再垂直放 IO12。接 K09、H01、先导、上排，最后 RX。 |
| 5 | 第 22 至 27 页 | 核三路直流电源，先全松，再按一个、松一个。把真实电压、指示和温升记入 W10、W11，保留原始串口记录。 |
| 6 | 第 28 页 | 断电并复验，拆净并清点 20 套测试线。实际接线另按工作站图，逐个验证真实传感器和联锁。 |

[B01 底板](Bench/STEP/B01.step)为 250 × 226 × 4 mm，[B02 立板](Bench/STEP/B02.step)为 250 × 166 × 4 mm。面对立板时 S2 在左，FIO1 在右，IO12 在前。立板下方用两件 86 mm 角铝，底翼孔距左端 10 和 62 mm，立翼 24 和 76 mm。不要把两个方向做成同一孔距，否则螺栓会相碰。贴[铭牌](Bench/L01-A4.pdf)前检查 100 mm 和 50 mm 两把量尺，误差超过 0.5 mm 重印。装台时在底板前面另留至少 120 mm 放插头。

## 三块 PCB 分三份制板

| 板卡 | 入口 | 工艺与数量 |
|---|---|---|
| [S2](../S2/) | [RoboBridge G4](../S2/RoboBridge-G4-S2.eprj3) · [上电手册](../S2/Documents/RoboBridge-G4-Guide.pdf) | 99 × 99 × 1.6 mm，六层，双面装件，366 位 |
| [FIO1](../FIO/) | [现场板](../FIO/A350-FIO1.eprj3) · [电路](../FIO/Documents/FieldIO.pdf) | 99 × 99 × 1.6 mm，两层，顶面 144 位 |
| IO12 P1.1 | [工程](A350-IO12.eprj3) · [原理图](sch/IO12/) · [板图](pcb/PCB1.epcb2) · [四页电路图](Documents/Circuit.pdf) | 99 × 99 × 1.6 mm，两层，外铜各 35 µm，顶面 121 位 |

嘉立创 EDA 专业版 4.1.128 打开本地工程，保留同级 `pcb` 与 `sch`。S2 用绿油，另两块图示用红色阻焊、白字与金色焊盘。以实际下单工艺为准。IO12 的[制板包](Fabrication/A350-IO12-Gerber.zip)与 [IPC-D-356](Fabrication/A350-IO12.ipc)分开。上下面阻焊开窗内露铜和标称孔壁折合单面板面积约 13.17%，只作几何估算。

![IO12 正面，从导出铜层、阻焊和丝印绘制](Documents/Top.png)

- [合并备料](Assembly/Parts.csv)和[逐件清单](Assembly/BOM.csv)约 **114.99 元**。这是额外工装的单板元件预算，未计裸板、贴装、台架、线束、仪器、电源、运费或 S2、FIO1。价格按设计预留。12 颗银触点按键占 72 元，按实际供货再核。
- 贴片只取 [JLC-BOM-SMT](Assembly/JLC-BOM-SMT.csv) 和 [CPL-SMT](Assembly/CPL-SMT.csv)，共 89 位。52 颗 3.3 kΩ 统一 PS06W2F3301T5E，1206、1%、0.5 W。R39、R46、R53、R60 是较热的分流支路，保留功率和间距。D25 串在 J16.1 与 T24 之间防反接，色带向 D26。LED 和旁边 1N4148WS 的 1 脚极性相反。
- 32 个直插件按[位置表](Assembly/Placement.csv)和[背面图](Documents/Bottom.png)装。KSA0M312 LFS 按钮每颗焊四脚，取对角 1、3，另两脚只作支撑。开关孔距 5.08 × 7.62 mm。EL817(C)-G 缺口、圆点和引脚序按图册第 5 页。实际料带和板端防呆方向先看首件。
- 原生工程保存后重开，ERC、DRC、飞线均为零。另核 [76 个网络](Documents/Networks.csv)、[288 个引脚](Documents/Pads.csv)、110 个镀通孔、4 个非镀孔，无换层过孔。导出图形中不同网络最小间隔 0.26971 mm，最小焊环 0.30 mm。[检查记录](Documents/Checks.json)及[生成方法](source/)随附。

## 做线时重点核对两个六芯口

[采购余量](Wiring/Buy.csv)已把备用胶壳和端子另列。20 套线含 21 个分支、58 芯、34 个胶壳、102 个压接端子。逐芯试剪合计 14.055 m，首件先核实绝缘外径、端口位置、弯曲和剥线长度。外部保险、串口适配器和供电尾端处理单列，见[说明](Wiring/Summary.json)。

* **H01** 从 S2 J9 的 SH6 到 FIO1 J9 的 PH6，1 对 1 顺接，VEX 为 3.3 V。模型出线口间长 128.31 mm，单芯试剪 145 mm，完工线长不超过 150 mm。AWG28，绝缘外径 0.75 mm，SH 用 SSH-003T-P0.2-H，此处 PH 用 SPH-004T-P0.5S。
* **K09** 由 S2 的 J25、J26 两个 PH3 合入 IO12 J9 的 XH6。A 占 1 至 3，B 占 4 至 6。两根蓝线分开压接。装上板后 3 和 6 在两端都相通，单根开路仍可能读到状态。务必拔下所有端头，分别检查两芯的导通和两芯之间的隔开。
* **其余低压信号** 见逐芯表。AWG24 的 PH 用 SPH-002T-P0.5S，XH 用 SXH-001T-P0.6，绝缘外径 1.14 mm。RX 为两根 AWG28，直流支路各两根 AWG20。单芯颜色看 Cores.csv，动画中的整束颜色只用于辨认路径。

把 [Meter-blank.csv](Wiring/Meter-blank.csv) 复制为 `run01.csv`。完全离板且所有端头悬空，先用低压万用表核对量程、短接和开路显示，逐根测量。只填 `Measured`，单位 Ω，保留 UTF-8 与原有编号。58 条 C 去除表笔电阻后应在 0 至 1 Ω，68 条 I 检查同束每一对芯，至少 1,000,000 Ω。只有确认开路量程高于该值才可填 `OL`。数值不用千分位、单位或公式。这个低压检查不能证明绝缘耐压或带载性能。

## 电与信号

1. **DC1** 单独检查 S2，按手册从 12 V 限流开始。J13、J15、J17、J19 置 OFF，J20、J21、J22 断开。查 5 V、3.3 V、5VS 和 VEX，空闲时 PD14、PD15 应为高。工作供电和保护按 S2 规格。调试时先核实目标、镜像、原始备份和选项位。
2. **DC2、DC3** 各用一路独立受保护的 24 V ±5% 直流，分别接 FIO1 J16 和 IO12 J16。三个电源口均为 1 红正、2 黑回路，分路熔断，负端分开。先核电源、电脑、USB 转串口和表笔接地关系，避免跨域。每次改线前断电验电。光耦不提供经认证的安全隔离。
3. **诊断** 仅使用 [A350-ReadOnly.bin](../../firmware/bin/A350-ReadOnly.bin) 及[匹配摘要](../../firmware/bin/A350-ReadOnly.json)，STM32G474VET6，0x08000000，12,904 字节。S2 J2 自上而下为 VTref、SWDIO、GND、SWCLK、NRST，VTref 仅供调试器感知目标电压。S2 J7.1 接串口地，J7.2 的 PD5/TX2 接适配器 3.3 V 兼容 RX，J7.3 留空。115200 8N1，禁接适配器 TX、VCC、RS-232。ReadOnly 会产生移位时钟与测试序列，J7 每 40 ms 报告一次，不执行动作命令。
4. **先全松再逐键**。[上排 S1 至 S8](Wiring/Functions.csv) 对应 8 个输入，观察 FIO1 D9 至 D16 与报告偏移 22 的 FIO 字节。下排 S9 至 S12 用 IO12 代替 S2 触发先导，查 FIO1 D29 至 D32、IO12 D17 至 D20，再查偏移 23 的 DI 字节。保持每个状态至少 6 帧，按提示单键按下再全松，等待确认再进入下一步。遇到异常亮灯、升温、限流或串路先断电。
5. **热与电平**。[640 个端点组合](Documents/Limits.json)按静态假设算得单路模拟负载 11.761 至 14.662 mA，其中 EL817 发光端 5.266 至 6.948 mA。分流电阻最大估算 194.4 mW，占 0.5 W 标称约 39%。实测元件温度、栅压、各级压降及电流传输，尤其检查低温、高温和低电流时是否可靠释放。不得用该估算选择整机保护或推定真实阀线圈可用。

## 查线和记录

在完整仓库根目录运行。如果只解压 IO12 工装包，改用 `python a350/io12.py` 作为命令前缀。离线检查仅需 Python 3 标准库。接收串口另需 pyserial。COM7 是格式示例，必须换成已确认的接收端口。

~~~sh
python -m a350 io12 --example --json
python -m a350 io12 --key S11
python -m a350 io12 --wire IO12.J9.4
python -m a350 io12 --wire K09
python -m a350 io12 --meter run01.csv
python -m a350 io12 --rx COM7 --save run01.j7
python -m a350 io12 --log run01.j7 --json
~~~

查 S11 的预期路径为 J11.2 → FIO1 U12、Q3 → K14 → IO12 D19、U3 → K09B → S2 J26.1，FIO 为 00、DI 为 04。保存用新文件名，程序拒绝覆盖。失败保留原始文件和错误信息。所有命令均可加 `--json`。不要将仿真文件复制为实测记录。

[Virtual.j7](Documents/Virtual.j7) 来自 Cortex-M4 指令仿真，寄存器及时间为测试模型。[固件复测](Documents/Virtual.json)含 375 帧、1,500 次移位读取、72 个起始偏移和 471 组错误，仿真中两路 CAN 零发帧、四路 DO 无请求。[线束测试](Wiring/Checks.json)另覆盖 1,055 个错误输入。静态 [STEP 复读](Bench/STEP.csv)含 822 个实体，[装配检查](Bench/Assembly.json)在标称模型中未见实体穿插。[装板方向](Bench/Ingress.json)以 2 mm 焊脚余长和包络核对，实际导线变形、压接、手指空间与温升还需首件检查。

按键及电阻取值参见 [C&K KSA](https://www.ckswitches.com/media/1456/ksa_ksl_mk2.pdf)、[PS06 型录](https://www.uni-royal.cn/images/upload/UniroyalCatalog2024.06.07.pdf#page=23)、[电阻采购规格](https://www.lcsc.com/product-detail/C2785667.html)。光耦需结合 [EL817-G](https://en.everlight.com/wp-content/plugins/ItemRelationship/product_files/pdf/EL817-G.pdf)、[EL357N-G](https://en.everlight.com/wp-content/plugins/ItemRelationship/product_files/pdf/EL357N-G.pdf) 与[电流传输比测量说明](https://en.everlight.com/wp-content/uploads/2021/07/General-Purpose-Photo-Coupler-CTR-Measurement-and-Calculation-Ver1.0EN.pdf)核对实际工作点。压接前核对 JST 的 [SH](https://www.jst-mfg.com/product/pdf/eng/eSH.pdf)、[PH](https://www.jst-mfg.com/product/pdf/eng/ePH.pdf)和 [XH](https://www.jst-mfg.com/product/pdf/eng/eXH.pdf)配合表。

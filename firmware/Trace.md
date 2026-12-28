# Trace · S2 双 CAN 监听记录

断电时查线序用 [MT4](../hardware/MT4/)。若需要判断**哪条总线、哪一轴、哪一段时间没有新反馈**，用本页的独立监听版。它不发请求，也不会替关节打开主动上报。若总线上没有数据源，输出会正确地报告缺失。

[监听版 BIN](bin/A350-Trace.bin) · [ELF](bin/A350-Trace.elf) · [构建摘要](bin/A350-Trace.json) · [采集程序](../a350/cantrace.py) · [板上汇总](trace.c) · [虚拟外设记录](../verification/Trace/Verification.json)

## 无硬件复现

在仓库根目录用 Python 运行。第一个案例有 5 个窗口、每轴 20 条反馈。后面三个案例故意制造异常，预期退出码为 2。所有自带样例都是编译后的 STM32 指令在虚拟外设上运行得到的字节流，不含实机读数。

~~~sh
python -m a350 trace --example --out build/Trace-01
python -m a350 trace --example loss
python -m a350 trace --example alarm --out build/Trace-02
python -m a350 trace --example wrong
python -m a350 trace --input build/Trace-01/J7.bin
~~~

| 案例与原始日志 | 看哪个位置 | 预期 |
|---|---|---|
| [normal](../verification/Trace/normal.bin) | 第二轴来自类型 24，第一轴来自类型 2 | 6 轴各 5 个窗口。示例显示 synthetic |
| [loss](../verification/Trace/loss.bin) | 第 2 个窗口，tick 8，J6 | 该窗口 J6 为空，下一窗口重新出现。不会拿上次的值补空 |
| [alarm](../verification/Trace/alarm.bin) | 同一窗口 J2 和 J5 | J2 最后 29.7 °C，窗内曾达 81 °C。J5 收到两个类型 21，合并位图为 0320000000100021 |
| [wrong](../verification/Trace/wrong.bin) | Windows.csv 的 CAN1、CAN2 拒收列 | 共 12 帧，含错总线、错目标、错长度等。计入对应窗口的间隔异常 |

`--out` 只创建新目录。**先保留 J7.bin**。Windows.csv 每窗一行，Axes.csv 每窗固定六行，缺失时原始值和物理量均留空。Events.csv 只在看到问题时生成，保留前 512 项。Summary.json 中 issues 是事件次数，rejected_frames 是收到但未采用的帧数，含类型不属于本记录器的报文。计数饱和时只能作下界。observed 表示记录符合给定观察条件。hold 表示记录中有异常或信息不足。两种状态都不授权接电或运动。日志包含原始字节摘要，不能用来证明来源真实性。

## 拟接线和运行条件

- 只在独立防护和断能条件核实后，由现场人员按设备规程进行台架试验。下载 Trace 会替换这块板上的控制程序。不要把运行中机械臂的控制器改成记录器。不要把 MT4 留在台架总线上。
- 使用单独的 S2 和隔离的 3.3 V TTL 接收器。按 [J7 引脚表](../hardware/S2/Documents/Connector-Pinout.csv)，S2 的 J7.2 TX 接接收器 RX，J7.1 接其板侧参考地，J7.3 悬空。接收器 TX、DTR、RTS 和供电脚全部不接，不直连 RS-232。程序关闭流控，部分驱动在打开串口时仍会改变控制线。[pySerial 串口文档](https://pyserial.readthedocs.io/en/latest/pyserial_api.html#serial.Serial.open)
- J14 为 CAN1，轴号 1、2、3。J16 为 CAN2，轴号 4、5、6。两路各 1 H、2 L、3 信号参考。S2 仍用自身逻辑电源，关节动力不得接入信号针。按台架实际端点复核 [J15 / J17 和远端终端](../wiring/Cell/)，旁路观察时不能额外并入第三只终端。原总线需要能正常通信的设备和独立应答节点，监听板不承担 ACK。
- [原只读版](bin/A350-ReadOnly.bin) 与 `watch` 沿用 72 字节协议，其掩码表示自启动以来曾收到。这里的 Trace 固件使用 252 字节协议，CAN 处于监听模式，两路 TX 引脚不切到 CAN 复用。串口只发记录，不接收任何主机命令。PD14、PD15 保持禁用请求，仍需外部隔离。电路工作方式与在机测量结果有待实测。
- 仅 `--port` 会打开指定的本机串口，需 pySerial。下例 COM7 为示意。默认采 250 个 40 ms 窗口，约 10 s。接受 3–15000 窗口。初次开口可能读到半包，最多忽略一段不足 252 字节的前缀，另存为 Leading.bin。中间坏包留在原始日志中，解析器尝试恢复后续边界，同时报告异常。

~~~sh
python -m a350 trace --port COM7 --records 250 --out build/Bench-01
python -m a350 trace --port COM7 --axes 2 --records 500 --out build/Single-J2
~~~

`--axes 2` 只改变预期。看到预期外轴仍会报告。只检查单轴时 FIO 回读和电源状态也会记录，空接 FIO 可能导致 hold。先核实硬件配置，不能短接现场许可来消除提示。

## 怎样理解时间和力矩

取 S2 软件从 FIFO 取出帧的时刻。默认 `--gap-us 18000` 是为约 10 ms 上报周期挑选的观察阈值，可按实际设置选 10000–39000 µs。检查窗内、相邻窗之间和首末边界。一个窗口内完全没有该轴记录，会另报 missing_axis。窗口长度偏离 38–42 ms、时钟跳变、串口积压、计数饱和、保留位错误和板级故障都会报告。时间戳包括软件排队延迟，无法据此分开电机延迟、仲裁与 CPU 延迟。

角、速度、力矩保留电机原始符号，均未减机械零位或换到机器人坐标系。min_Nm、max_Nm、max_C 取窗内极值，pos_rad、speed_rad_s、torque_Nm、last_C 取最后一帧。75 °C 为项目报告阈值。此记录不含相电流、绕组实测温度、外壳温度和秤读数，不能由窗内极值倒推出 RMS、真实净载荷、连续输出能力或散热裕量。型号按工程轴表预设，报文不能证明实际插入的电机型号。

## 供第三方记录器对接

J7 采用 115200、8N1。每 40 ms 发送 252 字节，标称占线 21.875 ms。以下多字节数值除原始 CAN 负载外均为小端。超时计数不回填旧状态。编码实现见 [board.c](board.c) 和 [trace.c](trace.c)。

| 偏移 | 内容 |
|---:|---|
| 0–3 | A6 35 02 FC。版本 2，长度 FC |
| 4–11 | uint32 tick，每 10 ms 加一。uint32 窗末微秒计数，两者按各自 32 位回绕 |
| 12–15 | FIO、DI、标志位、板级故障码。标志位 0–3 分别为移位回读、电源、停止键、CAN 初始化成功 |
| 16–25 | CAN1 再 CAN2，各 5 个单字节计数。依次为帧格式、无关类型、地址越界、错总线、错主机。只记命中的第一类 |
| 26–33 | uint32 窗长 µs、uint16 自启动累计未能按时发出的窗口、反馈存在掩码、类型 21 存在掩码。最低位均为 J1 |
| 34–249 | J1 到 J6，每轴 36 字节，详见下表 |
| 250–251 | 与 [J7 v1](Protocol.md) 相同的 CRC-16，覆盖偏移 0–249 |

| 轴内偏移 | 内容 |
|---:|---|
| 0–7 | 类型 2、24、21 各自数量，反馈故障六位按位或，模式集合，最后类型，最后 ID 的 16–23 位，保留零 |
| 8–15 | 最后反馈的 8 个字节。角、速、矩、温度依次为大端 uint16。前三项用 (2 × raw / 65535 − 1) × 正量程，温度除 10 |
| 16–25 | 首帧距窗末 µs、末帧距窗末 µs、最高温度原码、最小力矩原码、最大力矩原码。5 个 uint16 |
| 26–33 | 类型 21 八字节逐位或，保留传输字节顺序，任一此类帧出现均提示复核 |
| 34–35 | 窗内相邻两次读取最大间隔 µs，uint16。跨窗间隔由主机另算 |

仅按经典 CAN 扩展数据帧 DLC 8、主机 FD、对应物理总线和电机 ID 归类。计数饱和到 255，时间差单项饱和到 65535。只保留各窗摘要，原始 CAN 全流需专用分析仪。类型 24 的命令与应答方向不同。手册中主动上报章节和协议表对类型 2、24 有版本差异，故本监听程序分开计数，**控制程序只按其原有请求和应答匹配**。固件版本、上报方式、主机 ID 和量程须与来料逐台核对。

| 型号 | 类型 2 与 24 参考 PDF 页 | 角 rad | 速 rad/s | 矩 N·m |
|---|---|---:|---:|---:|
| [RS00](https://github.com/RobStride/Product_Information/blob/500f0ff470bcde4050efdabd37adabc5b977c3c9/%E4%BA%A7%E5%93%81%E8%B5%84%E6%96%99/CAN2.0/RS00/RS00%E4%BD%BF%E7%94%A8%E8%AF%B4%E6%98%8E%E4%B9%A6261023.pdf#page=32) | 32、36–37 | ±12.57 | ±33 | ±14 |
| [RS03](https://github.com/RobStride/Product_Information/blob/500f0ff470bcde4050efdabd37adabc5b977c3c9/%E4%BA%A7%E5%93%81%E8%B5%84%E6%96%99/CAN2.0/RS03/RS03%E4%BD%BF%E7%94%A8%E8%AF%B4%E6%98%8E%E4%B9%A6261023.pdf#page=33) | 33、36–37 | ±12.57 | ±20 | ±60 |
| [RS06](https://github.com/RobStride/Product_Information/blob/500f0ff470bcde4050efdabd37adabc5b977c3c9/%E4%BA%A7%E5%93%81%E8%B5%84%E6%96%99/CAN2.0/RS06/RS06%E4%BD%BF%E7%94%A8%E8%AF%B4%E6%98%8E%E4%B9%A6261023.pdf#page=34) | 34、37–38 | ±12.57 | ±50 | ±36 |
| [RS05](https://github.com/RobStride/Product_Information/blob/500f0ff470bcde4050efdabd37adabc5b977c3c9/%E4%BA%A7%E5%93%81%E8%B5%84%E6%96%99/CAN2.0/RS05/RS05%E4%BD%BF%E7%94%A8%E8%AF%B4%E6%98%8E%E4%B9%A6261023.pdf#page=34) | 34、37–38 | ±12.57 | ±50 | ±5.5 |

## 重建和复查

按[构建环境](README.md)从仓库根运行 `python -m firmware.build --trace` 和 `python -m firmware.tests.trace`。Trace 与 --site、--host 和仿真运动配置互斥。测试用 Unicorn 执行成品指令，模拟双 FIFO、J7、板级 I/O、超时、时钟、过载和故障。另检查无 CAN 发送、无 DO 使能、串口 RX 关闭、计数回绕、日志缺损、接收分块和重复输出目录。[用例](tests/trace.py)不接入任何端口。真实总线、物理电平、芯片执行时间和保护功能需单独验证。

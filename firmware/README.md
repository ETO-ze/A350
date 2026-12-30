> [Q26.1 首件](../mechanical/Interface/Q26/)　控制回放与只读固件的现行验证见 Q26 的 Control 目录。

# A350 P1 · S2 六轴控制器

配套 [接线图册](../wiring/Station/A350-Wiring.pdf) 和 [上位机视觉流程](../vision/)。本目录有原只读版、独立监听版和单台控制版三种配置。首次装机先使用 [原 S2 板级自检](../hardware/S2/BringUp/) 测电源、传感器和无源通信。原自检监听 500 kbit/s，本应用针对两路 1 Mbit/s 经典 CAN。

在[IO12 按键台](../hardware/IO12/)上仅用 ReadOnly。S2 J7.2 单向发送每帧 72 字节的状态，J7.1 接地，J7.3 留空。`python -m a350 io12 --example` 重读[375 帧虚拟数据](../hardware/IO12/Documents/Virtual.j7)，`python -m firmware.tests.io12` 在指令模型上重新运行 BIN 和 12 个按键序列。该试验没有给实物驱动发送指令。[图册第 22 至 28 页](../hardware/IO12/A350-IO12.pdf#page=22)说明独立供电、输出断开和接收线。

| 文件或入口 | 用途 |
|---|---|
| [A350-ReadOnly.bin](bin/A350-ReadOnly.bin) · [ELF](bin/A350-ReadOnly.elf) · [校验值](bin/A350-ReadOnly.json) | STM32G474VET6，基址 0x08000000。J7 发状态，J9 驱动移位寄存器，D5 指示。PD14、PD15 保持高，DO 为低，两个 CAN 的 TX 引脚不切到复用。该版本不发送驱动帧 |
| [A350-Trace.bin](bin/A350-Trace.bin) · [协议和用法](Trace.md) · [构建信息](bin/A350-Trace.json) | 只监听两条关节总线，J7 仅发 252 字节记录。每 40 ms 分轴报告新反馈、缺失、时间间隔、力矩范围和温度峰值。不能运行控制命令 |
| [board.c](board.c) · [引脚表](../hardware/S2/BringUp/board_pins.h) | 时钟、GPIO、FIO 串行读入、USART2、FDCAN、看门狗和异常向量 |
| [control.c](control.c) · [drive.c](drive.c) | 会话、上电状态、故障锁存、限流与转矩参数读回、逐轴反馈 |
| [robot.c](robot.c) · [动作表](Recipe.csv) | 逆解、定位治具窗口、姿态到位条件、工具和工件在位判定 |
| [Site.blank.json](Site.blank.json) · [构建程序](build.py) | 单台实测数据模板和固件构建入口。运动版只能在本地生成 |
| [主机通信协议](Protocol.md) · [诊断脚本](../a350/transport.py) | J7 串口，115200、8N1，3.3 V，二进制 |

**运行边界。** 目前是可编译原型，只有数字仿真结果。没有在实体控制板或电机上执行。重力关节失去扭矩后可能下坠，气压和真空消失可能掉件。未具备独立的防坠、停机、防夹、围挡、气路防护和断能验证时，保持执行器隔离。控制器收不到 J13 的物理开关状态。J13 也无法切断关节电源。

## 端口核线

| S2 侧 | 连接和约定 |
|---|---|
| J2 | SWD，VTref 只用来测电压，不反向供电。板已装好后测清电源，再用本地编程器读取器件信息。写入前备份已有固件，确认目标型号和擦写区域 |
| J7 / P04 | 1 黑 GND，2 黄 PD5 → 转换器 RX，3 白 PD6 ← 转换器 TX。只读时可暂不装白线。不能外接 5 V 逻辑、RS-232 或适配器 VCC |
| J9 → FIO J9 | 直序六芯。PA15 低载入，PC10 时钟，PC12 串入挑战，PC11 先读后升沿。每 10 ms 交替移入 A5 与 5A，后八拍检回。低有效的第一位为 J1，最后一位为 J8 |
| J14 / J15 | PD0/1，CAN1，关节 1–3，RS00、RS03、RS06，1 Mbit/s。远端在 M3 |
| J16 / J17 | PB12/13，CAN2，关节 4–6，RS00、RS00、RS05。总线物理分接顺序 4、6、5，远端在 M5 |
| J20–22 | 分路供电。PE3 解锁、PE4 张开、PF10 真空、PD3 拍摄。外部电机动力不经过 S2。J13 闭合且 PD15 低才放行这四路，PD14 始终高 |
| J25、J26 | PC13、PC14 分别是 T1、T2 座到位，PC15 为气源许可，PD4 为外部防护许可。板上输入低有效。PE1 本地停止键只是功能输入 |

**只读测试。** 分离动力、气源与先导，J13 置 OFF。先确认空闲时 PD14、PD15 高且四路负载输出关断。接 FIO 假信号后执行 `python -m a350 watch COM7 --count 50`。替换实际端口。每次只改变一个输入，按 [引脚与阀口对照](../wiring/Station/) 检查顺序。断开移位串入、串出、时钟各线，观察 echo 标志。单个挑战回读只能检出部分线路故障。配线拆插必须断能。

## 三个固定作业

| 号码 | 动作段 | 用途 |
|---|---:|---|
| 1 | 38 | 取 T1、搬运托片、归还 T1、返回观察位 |
| 2 | 34 | 取 T2、负压拾取薄片、归还 T2、返回观察位 |
| 3 | 68 | 同一轮先托片后薄片，两个工具各归原座 |

动作由 [Python 几何程序](../a350/job.py) 生成，固件用腕心的直线或柱坐标圆弧、五次平滑插值和垂直腕解析逆解。关节零位约定见 [运动学](../a350/kinematics.py)。抓取时 J4 保持几何零位，空腕滚转只出现在展示循环。J4 仍需驱动和反馈。现场缩放因子 2–8 延长移动段，等待段用实际反馈延长。在理想跟随、系数 2 和模拟气路延时下，双工具全流程约 201 秒，含启动和位置确认。视频时间不作为设备节拍。

1. **IDLE → PHOTO**　两座均检测到工具，PS0、KOK、PS1、供电和挑战正常，无工具编码或工艺信号，持续至少 400 ms。主机发起一轮，开灯。主盘空锁时允许 LS8 任意。读取六轴机械角，初始位置必须在观察位附近。420 ms 后可取图，最长 20 秒。
2. **CONFIGURE**　关节预先放在已支撑的初始位。发停止，复读角度与母线，限制 44–51 V 之间。写超时、CSP、限矩、限流、限速、初始目标，回读相关参数后使能。0x7028 在不同版本中的可读性不一致，须用台架实际验证。禁止把模式切换用于带重物的悬空关节。
3. **EXECUTE**　两个座都到位才允许解锁。主盘退出前要同时看到解锁位置和气压，锁紧及编码已消失。接合后须有锁紧气压、机械锁止、唯一正确的工具编码及相应工艺状态。试提后自身底座必须变空，对侧始终在座。T2 取件前无负压、取后两吸盘同时达标、放回后释放。T1 开闭反馈互斥。开合位置及串联负压均不能独立证明工件可靠。
4. **HOLD**　回到观察位后继续发位置保持指令。主机短开灯复查出料，最长 4 秒。未通过复查时依旧需要外部机械承托。检查重力轴已由独立措施承托，再允许操作员终止。本程序每次人工发起只执行一轮。
5. **TRIPPED**　中断、超时、丢帧、跟随异常或许可消失会锁存。DO 请求清零，若已进入驱动配置则尝试连发五轮类型 4 停止帧。总线失败可能发不出去。关节超时复位或主动停止可能卸力。排除故障并重新检查机械支撑后才能重新上电自检，没有自动恢复。

运动每 10 ms 更新一次，每条总线同周期各发三帧。必须收齐六轴反馈。通信期间每个 40 ms 状态包由主机应答，超过 18 个完整周期未收到有效主机命令就锁存。上报过温门槛 75 °C 为本版保守设定。每段静止后四次读数要求每轴误差小于 0.055°、速度小于 0.025 rad/s。这些是尝试对接的必要条件。毫米级的实物误差还取决于零位、装配、回差和载荷。对接失败不得扩大窗口强行插入。

## 现场配置

每只关节先独立放在有支撑的试验架。断电核相、逐台确认唯一 ID、固件版本、工作模式、参考零位和编码器多圈行为。先做断电重启和超时卸力试验，再在受防护的小角度试验中核对方向与实际读数。RS05 配套插头引脚、QC-11 的 M01 和独立保护回路尚未获得实物确认。

- 单台数据保存在本机 `build/unit/Site.json`，复制空模板后逐项记录。不要把模拟值、演示姿态或料号额定值充当标定结果。填写设备编号、六个不同序列号、驱动固件版本和四项实际试验结论。每个 drive 的 range_rad 只接受已核实的 ±12.57 rad 版本。
- 传感器角度用弧度，模型关节角用度。模型轴正向依次为局部 −Z、X、X、Y、X、Y。由至少两个用量具建立的姿态算出每轴 sign 为 +1 或 −1，以及 zero_rad = 原厂机械角 − sign × 模型角 × π/180，再用独立姿态核验。不可通过向已装机的关节批量发送置零来代替。
- 有条件做三维计量时，按 [D61 测量方法](../mechanical/Datum/)用 4 个工况建立、2 个独立对照并复测首姿态。`python -m a350 datum --example --touch` 用合成孔壁测点和模拟 Trace 记录演示全流程。输出包含条件误差界，不改写 Site.json。
- current_limit_A 是驱动器电流上限，torque_limit_Nm 是负载端力矩限制。单轴在受支撑夹具上根据散热、实际载荷和停机能力选取，另计减速器与线束。观察位六轴理论角约为 115.701、85.803、−101.896、0、−73.908、−115.701 度。必须验证预写初始目标后使能不会跳转。
- 站点版限制输入槽平移与旋转的合成边界位移 ≤0.75 mm，转角 ≤0.8°，出料修正 ≤0.4 mm。1 mm 单侧料槽间隙还需分配给实际加工和跟随误差。按首件实测收紧范围。

## 构建和验证

使用 Python、NumPy、Arm GNU Toolchain 14.3、Cortex-M4F 硬浮点 ABI。环境变量 ARM_GCC 可指定 arm-none-eabi-gcc 绝对路径。主机回归在 Windows 使用 Zig 0.14.1，环境变量 ZIG 指向 zig.exe。在其他环境也可用 C11 编译器。指令仿真使用 Unicorn 2.1.4 与 pyelftools 0.33。指令、主机回归和 CLI 均从仓库根执行。

~~~sh
python -m firmware.build --tables
python -m firmware.tests.run
python -m firmware.tests.cortex
python -m firmware.tests.trace
python -m firmware.tests.session
~~~

首条只生成只读固件及表格。完成实体标定后，单台构建入口为 `python -m firmware.build --site build/unit/Site.json`。输出在本机 build/controller/unit 下，含有一致标识的 ELF、BIN 和 JSON。构建不会写入开发板。单台固件与测试库、模拟器镜像相互分开。仅向对应实物配置分发经过验证的文件。

| 测试 | 记录 |
|---|---|
| 便携控制核 | [4 轮模拟、54 个故障锁存和 6 个拒绝启动案例](../verification/Controller.json) |
| Cortex-M4 指令级 | [两种构建与 6 个外设场景](../verification/Cortex.json)，包括只读目标、移位错误、晶振未就绪、主动停止、串口中断、六轴中的一轴无反馈 |
| [Trace 台架监听](Trace.md) | [12 个指令场景](../verification/Trace/Verification.json)、27 组日志异常、54 种模拟串口接收分块。使用 `python -m a350 trace --example loss` 复现 J6 缺报 |
| 主机到仿真关节 | [单轮双工具作业](../verification/HostLoop.json)，使用合成图、真实串口编解码、虚拟时间和驱动软件模型 |

指令模拟器用虚拟寄存器模拟响应。真实 CAN 仲裁、寄存器时序、CPU 最坏时间、看门狗窗口、驱动电流和制动均需实测。运行库随附 [Newlib 与 Libgloss 声明](bin/Newlib-notices.txt)。

## 依据

[STM32G4 RM0440](https://www.st.com/resource/en/reference_manual/dm00355726-stm32g4-series-advanced-arm-based-32-bit-mcus-stmicroelectronics.pdf) · [ST G474 寄存器与 IRQ 定义](https://github.com/STMicroelectronics/cmsis-device-g4/blob/master/Include/stm32g474xx.h) · [ST FDCAN 消息 RAM](https://github.com/STMicroelectronics/stm32g4xx-hal-driver/blob/master/Src/stm32g4xx_hal_fdcan.c) · [TI SN74HCS165](https://www.ti.com/lit/ds/symlink/sn74hcs165.pdf) · [RobStride CAN 2.0 手册，固定版本](https://github.com/RobStride/Product_Information/tree/500f0ff470bcde4050efdabd37adabc5b977c3c9/Product%20Literature/CAN2.0)

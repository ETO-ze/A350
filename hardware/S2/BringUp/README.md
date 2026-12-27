# S2 首板诊断 · STM32G474VET6

在无动力、无负载条件下先检查输入、通信和板载传感器。**只用于 RoboBridge G4 S2**。默认不输出运动波形、不开启 DO、不通过现场总线发送指令。板上会驱动 D5 状态灯、J7 串口 TX 和板内传感器总线。此程序没有命令解释器，不能控制电机，也不提供安全保护功能。

## 不接板即可体验

在本目录用 Python 3.10 或更新版本运行。simulated.log 来自软件仿真。

~~~powershell
py -3 decode.py simulated.log
~~~

每行返回一个 JSON 对象。将文件名改为自己的 UTF-8 串口记录，也可从标准输入读取。采样前测得的 VDDA 通过 --vdda 3.29 传入。原始数据无效时退出码为 2，ADS 或 ADC 超时在相应字段返回 null。不要给每行加终端时间戳。

## 实物操作边界

1. 本板未打样。先断开所有驱动、负载、J20 和现场接口，将 J13、J15、J17、J19 全部拨至 OFF。检查电源极性和焊接。按接线手册限流上电，先量 5 V、3.3 V 与 5VS。
2. 使用独立供电的目标板。J2 是 1.0 mm 间距的立式 JST SH，正视自上而下依次为 VTref、SWDIO、GND、SWCLK、NRST。两块固定焊片不可当作接线触点。使用 SWD，禁用 JTAG 和跟踪。调试器只感知电压。不要在已有程序和数据的控制器上直接擦写。确认目标、备份、选项位与启动条件后才能刷写。
3. RBG4-S2-monitor.elf 带地址，RBG4-S2-monitor.bin 的加载地址为 0x08000000。二选一。从硬复位启动，不要从未知时钟和外设状态跳转。只在配套的 G474VE 板上运行。
4. J7 是三针立式 JST SH，正视从左向右数。J7.1 接串口适配器地，J7.2 接适配器 RX，3.3 V TTL，115200 8N1，不接电源或适配器 TX。程序使用 HSI16，约每 250 ms 一行。D5 翻转。USB-C 仅检测 VBUS，无 USB 串口固件。
5. 先确认 ARM_N=11、FLT_N=11，任一异常立即断开外部供能查因。它们显示 MCU 脚状态，读不到 J13、实际缓冲输出或驱动器使能。禁止以软件读回代替硬件断能。上电、复位、失电和断线时，均需实际检查输出。

## 字段解释

| 字段 | 含义 |
|---|---|
| ARM_N、HSE | 依次为 PD14、PD15，均应为 1。HSE 为外部 8 MHz 晶振就绪位，不能表明频率准确。若启动等待超时，CAN 会保持 OFF 至复位 |
| LIM、ENC、IDX | X、Y、Z、A 排列。每轴 MIN、MAX 各一位，接地闭合为 1。ENC 为四倍频 AB 计数器，十六进制，32/16/16/16 位自然回绕。IDX 为反相后 Z 脚瞬时电平，窄脉冲可能漏读 |
| DI_N、FLT_N | 1–4 路光耦输入和 5VS、VEX 两路故障标志，均低有效 |
| KEY_N、VBUS_N | 按下 SW3、接入 USB VBUS 各自显示 0 |
| ADC | 原始十进制 12 位。依次测 VIN_P、5VS、J8 两路。按码值乘 VDDA / 4095，再分别乘 11、3、1、1。VIN_P 是保护二极管之后的电压，未连接的 J8 可能漂移 |
| ADS | J27.1、J27.2、J28.1、J28.2，十六进制有符号码。U11 设为单次转换、±4.096 V、128 SPS。每个报告更新一个通道，首四帧陆续填齐，未就绪为 ERR。每码 0.125 mV，电压输入乘 4，电流输入按 100 Ω 换算为 mA。实际输入仍受电源轨限制 |
| IMU、NOR | U10 的 WHO_AM_I 预期 6A，U9 的 JEDEC 识别码预期 EF4017。仅验证标识读取，未做惯性校准、存储擦写或寿命验证 |
| C1、C2 | 两路经典 CAN 500 kbit/s 监听。计数 / 最后帧头 / FIFO 丢失标志。S 或 E 表示标准或扩展标识符，D 或 R 表示数据或远程帧。需有其他正常节点负责 ACK。本板不回 ACK |
| R485 | 半双工只收，115200 8N1。十六进制累计字节数 / 最后字节 / 异常轮询次数。PD10 始终低 |

仅使用轮询，可能漏帧、漏边沿或错过短时故障。I²C4 采用 GPIO 开漏时序，访问 0x6A 和 0x48，写入 ADS1115 配置与寄存器指针。SPI4 引脚用软件时序读标识。未触碰外部 SPI3、I²C2 的总线协议。供电与模拟量是未校准的名义换算，四个外部通道并非同步采样。

## 构建与复测

板级引脚定义在 board_pins.h。链接脚本为诊断用途，仅在片内 Flash 与 SRAM1 的前 128 KiB 和 16 KiB 中分配空间。使用 Zig 0.14.1 和 Python。将 Zig 放入 PATH 或设置环境变量 ZIG 指向可执行文件。在副本中运行 build.py 会重建本目录的 ELF 与 BIN。

~~~powershell
py -3 build.py
py -3 -m pip install "unicorn>=2.1,<3" pyelftools
py -3 -B test_monitor.py
~~~

test_monitor.py 将已编译程序加载至 Cortex-M4 指令模拟器，以模拟的 GPIO、电源、ADC、CAN、UART、SPI 和 I²C 数据检查软件行为。包括正常、无帧、丢帧、CAN 时钟异常、无 HSE、串口错误、校准超时、ADC 未就绪、转换超时、I²C NACK、ADS 忙、SCL 卡低和异常向量 13 组场景。仿真不能验证寄存器的真实时序、电气电平、上电毛刺、散热及外部驱动器行为。

寄存器和器件协议可对照 [ST 器件定义](https://github.com/STMicroelectronics/cmsis-device-g4/blob/master/Include/stm32g474xx.h)、[ST FDCAN 实现](https://github.com/STMicroelectronics/stm32g4xx-hal-driver/blob/master/Src/stm32g4xx_hal_fdcan.c)、[ST IMU](https://www.st.com/resource/en/datasheet/lsm6ds3tr-c.pdf)、[TI ADS1115](https://www.ti.com/lit/ds/symlink/ads1115.pdf)。Flash 的具体型号和资料链接见 BOM。

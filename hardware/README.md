> [Q26.1 首件](../mechanical/Interface/Q26/)　S2、FIO1 沿用。新制 T1 增加 YT1，按新线号核对。

# A350 电控

## 焊后互连测试

[IO12](IO12/) 将 S2 和 FIO1 接成独立台架。前板 8 个键模拟现场输入，另 4 个键直接触发先导并经模拟负载回到 S2 的 DI。先看[按键板与台架图](IO12/A350-IO12.pdf)、[离板核线表](IO12/Wiring/Meter-blank.csv)与[连接动画](../simulation/A350-IO12.mp4)。用 `python -m a350 io12 --wire K09` 核对两个回路。测试时 J20 至 J22 空置，移除真实负载与关节，结束后全部拆除。测试工装另列预算。

## FIO1 现场板

[A350-FIO1](FIO/) 与 S2 并排安装。增加八路 24 V 状态输入和四路低侧负载输出。详见 [四页图纸](FIO/Documents/FieldIO.pdf)、[引脚表](FIO/Documents/Connector-Pinout.csv) 与 [Gerber](FIO/Fabrication/A350-FIO1-Gerber.zip)。两板都是 99 × 99 × 1.6 mm，开孔相同。FIO1 两层，元件在顶面。

## 控制器 S2

[S2](S2/) 完整保留 [RoboBridge G4 S2](https://github.com/ETO-ze/RoboBridge-G4/tree/1a5470e9bcd1186739f7a87783a68c8c1d6bf64d) 的交付包。板长宽 99 × 99 mm，厚 1.6 mm，六层，双面装件。可独立打开 [嘉立创 EDA 专业版工程](S2/RoboBridge-G4-S2.eprj3)、[贴装坐标](S2/Assembly/Placement.csv)、[Gerber](S2/Fabrication/RoboBridge-G4-S2-Gerber.zip)、[接插件表](S2/Documents/Connector-Pinout.csv)、[安装包络](S2/Mechanical/RBG4-S2-Envelope.step) 和 [逐文件摘要](S2/SHA256SUMS.txt)。有原厂接口和工艺待复核项，详见 [原板说明](S2/README.md)。

控制器独立上电首检保留原版 [BringUp](S2/BringUp/)。该程序只供检查裸板。A350 的关节控制程序与之分开构建，请勿把首检程序用作机器人控制器。

| S2 标号 | A350 任务 | 布线边界 |
|---|---|---|
| J1 | 24 V 逻辑支路 | 48 V 关节母线不得接入 |
| J2 / J7 | SWD、3.3 V 串口 | 不反向供电，J7 使用隔离的 3.3 V 电平接口 |
| J14 / J15 | CAN1 底座、肩、肘 | J15 仅在 S2 为端点时接入 |
| J16 / J17 | CAN2 前臂、腕俯仰、工具旋转 | J17 同理 |
| J18 / J19 | RS-485 现场扩展 | 末端选择终端电阻 |
| J20–J24 | 现场电源和接口 | 只控制低电流信号，不直接接电磁阀、泵或动力电机 |
| J25 / J26 | 四路共端光耦输入 | 输入作状态反馈，不能代替独立保护链 |

J13 影响脉冲和输出缓冲，无法切断 CAN 控制的伺服关节。外部急停、重力轴防坠、围挡和断能必须独立设计。原板资料中出现的轴端口 J31 等是步进或外部脉冲驱动接口。A350 的机械关节在装配文件中按轴号识别，两套编号互不对应。

## MT4 断电核线工装

[MT4](MT4/) 为 72 × 48 × 1.6 mm 双层无源转接板。把关节插头电源与 CAN 两对触点分别引出，便于用万用表查孤立线束。仅供工作台使用，不接电机、S2、FIO1 或电源。包含 [嘉立创工程](MT4/A350-MT4.eprj3)、[Gerber](MT4/Fabrication/A350-MT4-Gerber.zip)、[装配图](MT4/A350-MT4.pdf)、[托座](MT4/Mechanical/MTB.step) 和 [断电测试](MT4/Test/)。

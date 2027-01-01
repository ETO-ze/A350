# 复核与复算

[回到整机结论](README.md)　·　[原始命令记录](Regression/Runs.csv)　·　[输入说明](Inputs/Bodies.json)　·　[现场验收副本来源](Records/Existing.csv)

## 范围与证据

本轮以工作区 C6 / Q26.1 为准。基线提交见 [Regression/Summary.json](Regression/Summary.json)，设计源码保持原状。原有相机回归脚本 [pylon_test.py](../../engineering/pylon_test.py) 的错误文本已过时，现要求工装名、取放位置和实际报错前缀同时匹配，并对误接收显式失败。未降低视觉阈值。另为 [Cortex 仿真夹具](../../firmware/tests/cortex.py) 添加可选的双总线回放入口，原六项测试仍输出相同的 Cortex.json。候选 W12 改动只在临时副本中编译过。

- **可复核的存档**　[Files.csv](Files.csv) 列出相对路径、字节数和 SHA-256，含 [状态](Status.json)、输入源、结果、模型、脚本、原工程计算及原始空表。清单本身不参与计算。这只能检出文件变化，不提供第三方签名、生产许可或审批。
- **只读核对**　在 A350 根目录运行 `py -B -S -m engineering.final_verify`。依赖 Python 3.11 以上的标准库。它读取六个 NPZ 的归档校验和，核对 JSON、CSV、XML、输入哈希、关键计数、反例、候选未安装状态和 14 份空表。附带拒绝重复键、非有限值、越界路径和文件变更的负向测试。修改结果、替换任一受监控源文件或填入实测值都会导致核对失败。保留原始空表，测量副本另存。
- **放行判定**　加 `--require-release` 后，存档一致的本版返回 2。状态机 HOLD 的含义是位置保持，报告 HOLD 的含义是项目暂不放行。没有从测试通过自动推导实机合格的路径。内部 `--seal` 仅用于人工复核后的新计算快照，不能用它来消除文件变更报警。
- **结果口径**　所有“通过”只限所列模型和检查项。统计中的反例故意保留。控制回放未使用真实关节，虚拟电机没有实际看门狗或制动。物理保护必须独立于本工程的状态机和 CAN。不得把程序、MJCF 或结果行直接接入设备。

## 重跑顺序

先用本版工作目录的独立副本。下列命令会重写副本下的数值结果和本地缓存，不能在保存首件记录的目录运行。保留原环境的 [版本表](Regression/Summary.json)，包括 Windows、Python 3.14.2、NumPy 2.5.5、SciPy 1.17.1、MuJoCo 4.2.0 和 ReportLab 4.4.10。几何使用 OCP 7.9.3.1。主机 C 测试需配置 `ZIG` 指向 Zig，或使用兼容的 `CC`。目标机 wire 另需 `ARM_GCC` 指向 arm-none-eabi-gcc 14.3.1、同目录的 objcopy 与 size、Unicorn 2.1.4 和 pyelftools 0.33。不要使用 Python 优化参数关闭原有断言。

可在存档根目录用下列命令建立独立复算目录。目标必须位于仓库之外且尚不存在。程序只在本机复制受监控输入和源码，不会自动执行控制程序。这里以 G 盘为例，目录名可以更换。

```powershell
$source = (Get-Location).Path
$work = 'G:\A350-Recheck-01'
py -B -S -m engineering.final_repeat prepare $work
if ($LASTEXITCODE -ne 0) { throw "Copy failed" }
Set-Location -LiteralPath $work
```

副本带有 [数值输入](Inputs/) 和 [分体质量](Inputs/Partitions.json)，不含计算结果。[结构柔度](Structure/Maps/) 和 [MJCF](MJCF/) 均在副本中重新生成。以下是 PowerShell 的分组命令，每次运行均在副本根目录进行。

```powershell
$env:PYTHONUTF8 = '1'
$env:OPENBLAS_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
function Invoke-A350Check([string]$Module, [string[]]$Options = @()) {
    py -B -m "engineering.final_$Module" @Options
    if ($LASTEXITCODE -ne 0) { throw "Stopped in $Module" }
}
foreach ($name in 'model','inverse','reach','forward','contacts','services','power','tolerance') {
    Invoke-A350Check $name
}
foreach ($name in 'sil','bus','cold','wire','inputs','vac_faults','observation','posegate') {
    Invoke-A350Check $name
}
Invoke-A350Check flex @('loads')
Invoke-A350Check fem
Invoke-A350Check flex @('maps')
Invoke-A350Check stress
Invoke-A350Check coupling
Invoke-A350Check dock
Invoke-A350Check stock
Invoke-A350Check capture
Invoke-A350Check direct
Invoke-A350Check base
Invoke-A350Check section
Invoke-A350Check lips
Invoke-A350Check slide
Invoke-A350Check transfer
Invoke-A350Check landing
foreach ($name in 'copper','network','records','kit','report') {
    Invoke-A350Check $name
}
Set-Location -LiteralPath $source
py -B -S -m engineering.final_repeat compare $work
```

[本次独立复算记录](Regression/Independent.csv)采用相同口径，按字节对比计算产物。核对不包含输入、原生 EDA 记录、原工程回归快照、PDF 和说明文件。PDF 生成需要 Windows 微软雅黑、Arial 和 Consolas。可用 A350_REPORT_FONTS 指向具有相同文件名的字体目录。复算所需的第三方 Python 环境需另备。

若从几何重新生成，中间数据有下列依赖。

1. [final_source](../../engineering/final_source.py) 读取原 Drive 的线束结果缓存、现有装配和质量数据。重做几何输入时先核对原缓存和路径版本，执行 `final_source` 与 `final_flex_source`，再运行上面分组。直接使用随附数值输入可省去这两步。
2. [final_flex](../../engineering/final_flex.py) 的 loads 步骤会在 build/Final 写出力与位姿。在 loads 后、maps 前必须运行 `Invoke-A350Check fem` 重建两档网格。积分点应力读取相同的网格及荷载缓存。换具程序依赖 Q26 的 Gauge/Probe.csv、RFQ/Stations.csv、RFQ/Stroke.csv 和配套 STEP 校验量规版本。网格生成器、求解库和浮点归约次序可能改变局部极值。对照 [网格收敛](Structure/Convergence.csv) 和 [积分点复验](Structure/StressPeak.csv)，保留差异。
3. [原工程回归](../../engineering/final_regress.py)使用独立工作副本、当地已有数值缓存和配套板级诊断脚本。下层命令与每项原始日志指纹见 [Runs.csv](Regression/Runs.csv)。重跑需要仓库之外的暂存目录，内含 sandbox 工程副本及 build/drive_mass 等计算缓存。脚本以 `--replay` 和 `--scripts` 指定重跑和当地工具目录。仅在隔离环境使用。摘要核对无需重建缓存。
4. [原生检查](../../engineering/final_native.js)依赖嘉立创 EDA 专业版的工程上下文。本轮在临时副本运行并关闭，原工程没有被保存改写。回读三板已有 ZIP 与 IPC 的脚本不需要联网，检查结果可与 [Native.json](Electrical/Native.json) 的源文件哈希对照。

## 重点反例如何判断

| 记录 | 对照方法 | 边界 |
|---|---|---|
| [停机时序](Control/BusEvents.csv) · [冷启动](Control/ColdTrace.csv) | Q 是主机请求，R 是节点响应。在第一路，Q1、Q2 先发，R1 比 Q3 优先。第二路相同。对照每轴到达计数，检查第二、三请求的丢失条件。 | 设每个时隙含 3 位间隔，时隙 131–160 μs，在三个请求均已就绪、回复比下一请求优先时，距首个 EOF 后 4–134 μs 回复会赶在 Q3 之前。这里取整微秒，未生成逐位波形或实测时延。[时序边界](Control/TimingBounds.csv) |
| [目标程序停机](Control/Wire.csv) · [逐帧记录](Control/WireEvents.csv) · [入队](Control/WireQueues.csv) | 只编译带硬件防运行条件的 nondeploy 测试版本，在 Unicorn 中读取两路发送寄存器。跟踪命令和响应的扩展标识符、8 字节载荷、位填充、CRC、ACK 与帧间隔。在主机 FIFO 头仲裁，建模已发起后竞争失败时取消，虚拟驱动端正常重试。 | 设无帧错误、1 Mbit/s。早期对照包括所有应答都快和从配置阶段开始所有 STOP 应答都快。其余组在使能后 STOP 阶段改变应答延迟。只在同一批次模拟总线，虚拟应答在下个 10 ms 周期前全部返回。指令计数不代表实测时长。依据 [Bosch CAN 2.0B 第 3、5 节](https://tekeye.uk/downloads/can2spec.pdf#page=44) 与 [CiA CRC](https://www.can-cia.org/can-knowledge/cyclic-redundancy-check-crc-in-can-frames)。 |
| [真空失效](Control/VacuumFaults.csv) | 保持相同观察值，比较吸盘上游开关、堵塞下游和接点粘连。命令完成不能证明实物仍在。 | 端子电气分开也需对照实际负压和工件。开关、电流、气源、管路及发生器实际匹配待测。[Festo 压力开关](https://ftp.festo.com/Public/PNEUMATIC/SOFTWARE_SERVICE/Datasheet/EN_US/150261.pdf) · [发生器](https://ftp.festo.com/Public/PNEUMATIC/SOFTWARE_SERVICE/Datasheet/EN_GB/193508.pdf) |
| [输入组合](Control/InputsByStage.csv) | 从正常轨迹的每个执行态复制 C 控制器，输入一组信号，执行一步即丢弃。对照故障原因、输出和位置阶段。 | 允许过渡或等待时部分输入变化。单比特变化没有立即报错，不等于故障。故障时输出低也不意味着机械安全。[逐位统计](Control/InputBits.csv) |
| [闭合实体](Grip/SolidSummary.csv) · [载荷对照](Structure/Direct.json) | 用三维布尔交集核对闭合时钩指与固定盒柄。另由各刚体重力、平动和转动惯性直接求和，并以虚功复核位移。 | 两种方法共用质量与结构柔度。合拢前的干涉与托起时的预期接触分开判定。图中折线仅供展示。 |
| [合爪滑移](Grip/Slide.csv) · [假设](Grip/Slide.json) | 支架沿夹爪开合方向的等效刚度由六块板的柔度推得，内圈约 2.36 N/mm、外圈约 3.73 N/mm。盒子自由运动，平底与四壁接触。合爪前 50 ms 预稳，按 420 ms 合爪轨迹计算，结束值取额外 100 ms 静置前。 | 支架等效质量 1 kg、每指 25 g、限力 3 N、夹爪摩擦 0.10 均为假设。另扫质量、刚度、限力、底面摩擦 0.05–0.60 和初始偏差。居中五档摩擦下，125 μs 与 62.5 μs 步长的最大滑移差 0.00084 mm 以内。仅验证合拢，不含起吊，平面简化也不反映真实毛刺、圆角和侧壁弹性。 |
| [夹持](Grip/Trials.csv) | 两侧钩指作给定运动，载具自由运动，监测承载、离地间隙、偏航与回到支承面。 | 假设平面支承。设定摩擦 0.035 和 0.040 得到不同结局，不能把它们当成来料摩擦系数判据。 |
| [连续接触](Grip/Transfer.json) · [步长与圆角](Grip/TransferChecks.csv) | 由六块板的柔度合成工具中心六自由度刚度，去掉预施的盒载荷，让载荷只通过接触作用。两指位置驱动，载具自由，夹具与地面固定。比较合爪、确认、试提和释放时刻。以携带段指令高度 ≥47 mm 的连续区间检查竖直冲量和质心动量变化。 | 标称假设支架质量 1 kg、模态阻尼比 0.7、每指上限 3 N、钩指摩擦 0.10、底面摩擦 0.25。等效惯量、刚度和恒定摩擦均需实测。另算两套开爪反例。基准组与前述 91 组托持试验的力学边界不同，峰值不能混用。 |
| [放置终态](Grip/Landing.json) · [实体验证](Grip/Landing.csv) | 在 3 组未落平条件下，各做 6 个变体，另有 2 个居中对照。将接触模型的六自由度终态代回实际 PB1 与 WB1。以 z=13 mm 分割座底和侧壁，虚抬 0.020 mm 排除软接触数值微陷后，检查到两者的距离和最近点。 | 0.050 mm 仅作接近判别。平面余量按水平姿态计算，不能覆盖倾斜。薄框变体含外框底边、圆角、侧塔和两向挡边宽度，省略内孔、标签凹槽和定位座转角。终态用 STEP 实体复核，未证明真实压力、磨耗和运动中所有间隙。 |
| [换具偏差](Structure/DockGauge.csv) | 使用两档网格，取空腕接合前姿态。把偏移、倾斜和角点扰动传递到 [Q26 量规逻辑](../../a350/fit26.py)。 | R70 是检查范围。角点包络可能组合不同极值。D04 按 0.90 mm 名义值，理想逐座校准后再加 ±0.02°，最差上界越过 1.60 mm 项目设定区约 0.020 mm。须量测真实信号。 |
| [放置与换载](Structure/Delivery.csv) · [载荷变化](Structure/LoadShift.csv) | 先区分在工具中心重新定位和相对实际抓取点保持。用空载与带载对照，确认到底哪一部分能通过逐站标定消除。 | 表内最大加载差 0.132 mm 为空间位移，平面值另列。载具到底面先接触时会有反力，不能把自由变形直接写回控制器。 |
| [加工与电气](Electrical/Clearances.csv) | 对照原生规则、具体制造层、孔壁和 [通用工具分类](Regression/Diagnostics.csv)。[未连接脚](Regression/NC.csv) 与 [异面投影](Regression/Projections.csv) 保留到位号。 | 单独复核 [槽孔](Electrical/Slots.csv)、焊盘、阻焊、器件高度、插拔和厂商工艺。线束测量包含端子出线和服务余量。[TI CAN 布线参考](https://www.ti.com/lit/an/slla486c/slla486c.pdf#page=9) |

## 复验顺序

[记录包](Records/BenchKit.zip)的 `00-Start.txt` 说明如何关联机号、量具、时基与原始记录。包内的表格都是副本，不要在工程原件填写实测结果。

以 [21 项验收表](Records/FirstArticle.csv) 的编号为准。建立机号独立目录，冻结物料、固件与工位版本。先处理供应商边界和静态机械支承，再做受隔离的电气、制动与总线验证。确认独立防护后，才进入工具、视觉、低能量联动、载荷和寿命试验。S48 改装单独建档。每项至少留存测量条件、仪器、原始数据、异常及处置、复测和见证人。没有现场依据的项目保持待验。

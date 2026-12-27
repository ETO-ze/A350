# Q1-B　从台下端子到快换盘

适用 [Q1 腕部](../../mechanical/Interface/)。继承 [柜侧接线](../Cabinet/) 的端子、联锁和线号。这里的绝对机台坐标与 W01 一致。所有长度单位 mm。冷态布置是假设的可实现形状，使用前必须据实测外径、可用空间、滑移、弯曲要求和拉力调整。

## 配线

- [A350-Q1-Transfer.step](A350-Q1-Transfer.step) 对应台下 74 个导向件和 21 条接续线，[A350-Q1-Dress.step](A350-Q1-Dress.step) 对应机上 29 条路线。替换旧 Transfer 和 Dress，严禁重复叠加。电气模型按护套或等效包络，气管按外形。
- [Termination.csv](Termination.csv) 是 EM 与两条 SQ 延长线的 14 芯逐针表。芯色为延长段约定，原端标另列。断电验针，先查针号与端子，再填实际芯色、通断和相邻绝缘。SL7 是解锁确认，SL8 是锁合确认。LS7、LS8 的 PNP 线分别用 1、3、4 针。主盘端和工具端的插头性别相反。
- [Plugs.csv](Plugs.csv) 定义两只 Ø12 × 48 的对接包络。原线从出线根至近端约 76.78，预成形后核对下行直段能否贴合支架。禁止现场截短原装开关线或把未认可的接头夹成过盈。
- [P0 截面](P0.csv) 台下保留 2.65 和 3.20 的通道。活动段按动力单芯外径不超过 2.30、CAN 对不超过 2.60，M2D 对不超过 2.10。按全长最严约束选线。[分段排布](Sections.csv) 和 [截面余量](Envelope.csv) 采用同一横截面坐标。P0–P6 是位置分段，段界不剪线。
- [臂上分支](Breakouts.csv) · [主线与支路](Route.csv) · [节点](Centreline.csv) · [柜侧路径](Paths.csv) · [线槽估算](Duct-Fill.csv) · [端子侧长度](Cores.csv)。Reserve、Delta 两张表只比较中心线和旧预留，不含弯内外差。工艺余量不可塞回随动段。

## 标线与活动量

从固定侧指向腕部，横截面 u × v 指向前进切向。+v 绕切向按右手定则旋转。P1–P3 参考轴为各端所属关节架的 +Z，P4 从 +Z 转至 +Y，P5 两端取 +Y。[Reclock.csv](Reclock.csv) 给安装标线。第一段入口取 −45°。[Clocking.csv](Clocking.csv) 是求解中间量，末行仅作旧版对比。P4 取 141.10，成形参数按 [五等标位](Form.csv) 所列起点、25%、50%、75%、终点复核，角度域为 J5 = −106° 至 −51°。

[Takeup.csv](Takeup.csv) 列各段最大相对行程。[Slip.csv](Slip.csv) 记录每根线相对中心线的差值，正值代表外弯多用，负值代表内弯少用。检查运动时看两极值之差。P4 的 SL8 约需 6.66 的相对行程。严禁用环氧、热缩管或过紧扎带锁死线束。实际支承、分岔与护套必须允许退让。每段用两道见证线，固定一侧、另一侧实测往返偏移，确认无夹伤、折瘪、滑脱与局部扭结。端部平均扭角估算不保证局部应变或寿命。

## 离线筛查

```powershell
python -m a350 dress --cycle simulation/data/cycle.csv --save build/dress.json
python -m a350 dress --pose 0 70 -75 0 -79 0
python -m a350 dress --pose 0 70 -53 20 -79 0
```

第三条应返回 2。程序只检查输入角度和肘部可调余量，不启动设备。单轴范围外、非有限数、缺行和错误列头均拦截。新姿态仍需整机干涉检查。P3 以 474 为目标，用圆弧和粗折线两种口径取保守端。[486 组合](Domain.json) 中 13 组在高密度采样下已经放不下，另 1 组在低密度下余量不足，见 [具体角度](Limits.csv)。[五条既有轨迹](Flex.json) 每条逐帧通过角度与弯形筛查。独立试验路径不可直接当作控制程序。

复算先执行 [腕部运动测试](../../mechanical/Interface/)，再依次执行下列命令。命令均在仓库根目录。
```powershell
python -m engineering.wrist_wire
python -m engineering.flex_motion
python -m engineering.flex_pack
python -m engineering.flex_slip
python -m engineering.flex_test
```

## 穿台过渡与外圈

[A350-P0.step](A350-P0.step) 拆出穿台到 P1 入口的 22 个实体。检查时先隐藏 Through-P0 和原 P0 总包络，保留胶圈。动力 01、02 只到 M1 分岔，其余到 P1。Y11 的压接实体、分支保护和实物变形未包含。P0 护套上部以 s = 0 起算，机台坐标 (−424 + s, −117 + Y偏, 56 + Z偏)。[成形站位](Comb.csv) 给三次 Hermite 曲线各点及切向斜率，孔出口横截面 (u,v) 随 90° 弯变成 (v,−u)。

[逐线数据](CombCheck.csv) · [231 对平段间隙](CombPairs.csv) · [回读](CombStep.csv) · [容积校验](CombVolume.csv)。平段用 0.05 mm 采样并按导数上界扣除离散误差，标称外径下的对线间隙下界为 0.186，平段距护套内边下界为 0.285。曲线弯曲半径下界为 47.60。实际护套壁、线标与胶带也要占空间。成形检查通过后再固定，禁止灌封刚化。

[外圈试验](../../mechanical/Reach/) 仅增加 T1 独立路径。按 [Range](Range.csv)、[分段量](Allowance.csv) 和 [全长最坏累加](Travel.csv) 更新两套工装的退让试装值。SL8 单段差约 6.66，各段差相加 17.41。试装给 25 可退让行程，检查端部是否仍然无拉力。累计行程、线长偏置与修配余量分开核对。

复算命令为 `python -m engineering.comb`、`python -m engineering.comb_step` 和 `python -m engineering.flex_allowance`。

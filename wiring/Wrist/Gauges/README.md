# K26 腕部 · 八件独立试配托架

[28 秒试配动画](../../../simulation/A350-Wrist-Guides.mp4) · [逐帧表](../../../simulation/data/Wrist-Guides.csv) · [Blender 工程](../../../blender/A350-Wrist-Guides.blend) · [八张 A4 比形图](A350-Wrist-Scale.pdf) · [首件册第 15–25 页](../../../assembly/Drive/Trial/A350-Drive-FirstFit.pdf#page=15)

![红色试配托架和八根参考样线](../../../docs/images/WristGuides.png)

这套工装只核对 **K26 出口至腕部接口** 的自由段。在独立工作台逐根比形后，取下托架，回到 [K26 合束样件](../../../assembly/Q1C/Bench/K26-Curved.step) 复核相邻线和夹口。托架不装臂，八件不能叠放成定位模。形状已经过数字检查，尚未打印和试夹。

## 先选单件

尺寸单位为 mm。下表自由长沿曲线量取，**不能拿它当整根的裁切尺寸**。成品线按实际护套及插头复核。

| 图号 | 管线与去向 | 外径 | 自由长 | 托点 | 单件 | A3 页 |
|---|---|---:|---:|---:|---|---|
| WG01 | AH3 负压 A | 4 | 362.76 | 19 | [STEP](Print/WG01-AH3.step) · [STL](Print/WG01-AH3.stl) | FF17 |
| WG02 | AH4 负压 B | 4 | 211.67 | 11 | [STEP](Print/WG02-AH4.step) · [STL](Print/WG02-AH4.stl) | FF18 |
| WG03 | AH5 开爪 | 4 | 183.13 | 10 | [STEP](Print/WG03-AH5.step) · [STL](Print/WG03-AH5.stl) | FF19 |
| WG04 | AHLOCK 锁紧 | 4 | 255.28 | 13 | [STEP](Print/WG04-AHLOCK.step) · [STL](Print/WG04-AHLOCK.stl) | FF20 |
| WG05 | AHUNLOCK 解锁 | 4 | 329.19 | 17 | [STEP](Print/WG05-AHUNLOCK.step) · [STL](Print/WG05-AHUNLOCK.stl) | FF21 |
| WG06 | EM 工具电气主线 | 6.5 | 181.75 | 10 | [STEP](Print/WG06-EM.step) · [STL](Print/WG06-EM.stl) | FF22 |
| WG07 | SL7 解锁确认 | 4.5 | 123.83 | 7 | [STEP](Print/WG07-SL7.step) · [STL](Print/WG07-SL7.stl) | FF23 |
| WG08 | SL8 锁合确认 | 4.5 | 136.81 | 7 | [STEP](Print/WG08-SL8.step) · [STL](Print/WG08-SL8.stl) | FF24 |

第一次建议只做 WG03。它含最小的标称净隙，适合先查倾斜槽缘的成形质量。[Print](Print/) 的每件为单个实体。[Reference](Reference/) 每个 STEP 里还带一根参考线，**不要把参考装配送去打印**。

## 试制和比形

1. 以平底面贴台。底板厚 3.2，立柱厚 4，V 槽口 R0.55。冷态比形可先试 PETG、0.4 mm 喷嘴和 0.2 mm 层高。箭头和末两位数字为凸字，单色也能分辨。先核切片中槽口、接地面、支撑和圆角，再量首件翘曲和实际外廓。用图中的横尺、竖尺核对纸张 100% 缩放。
2. 数字和箭头在入口。K26 出口为弧长零点，先走直线 10。首个托点位于 5，最后一个距终点 5。对照 [94 个托点](Posts.csv) 的中心坐标、切向和高度做记号。工作坐标为 `X = u, Y = −v, Z = d − 76`，底面 Z 为 0。用管线中心高度核对，不能用槽底替代中心。
3. 逐根从上方放入，保持自然弯曲。遇局部顶住，记下托号，检查外径、椭圆度、尾套方向、底板翘曲及回弹。槽壁有局部退让，实样自由下落时中心可能略低，不要求每个槽底同时接触。勿靠强压、加热或拉伸对齐。
4. 沿上方整体取出，记录压痕和回弹。再检查组合夹口、实际接头、动态回环、束扎和工具停靠。EM、SL7、SL8 分别为 5 m 成品线，保持原端。对照[针脚表](../Termination.csv)和[独立领用表](../../../assembly/Drive/Trial/Separate.csv)。

## 已排好的三盘

按 220 × 220 平台准备。3MF 只含几何，未绑定打印机、材料或切片工艺。导入时选几何并保留位置。夹具、禁印区、裙边和底边扩展需现场核对。小平台可逐件使用 STL。

| 文件 | 工件 | 最小件间距 | 最小距边 |
|---|---|---:|---:|
| [A · 气路](Beds/WG-A-Air.3mf) | WG01、02、03 | 7.986 | 7.986 |
| [B · 快换](Beds/WG-B-Lock.3mf) | WG04、05 | 10.333 | 10.332 |
| [C · 线缆](Beds/WG-C-Leads.3mf) | WG06、07、08 | 20.357 | 20.358 |

[摆放表](Beds/Placements.csv) 先绕 Z 旋转，再按 X、Y 平移。位置指原模型坐标，平移量可以为负。见 [3MF 几何回读](Beds/Layouts.json) 与 [3MF Core 规范](https://github.com/3MFConsortium/spec_core/blob/master/3MF%20Core%20Specification.md)。

## 验证范围

- [STEP 与网格检查](Verification.json)覆盖八件工装、参考线及上下取放。WG03 第 8 托点位于弧长 136，线轴高度 30.960，局部仰角约 55.41°，参考线外表至工装的最小间隙为 0.257495。STL 校核按理想线形和直径计算，沿 +Z 提起的保守间隙下界为 0.2175。这些是几何值，尚未扣打印误差、表面粗糙或来料公差。
- 入口用 65 长直段，出口用 Ø18 × 35 圆柱检查临时净空。两件量规随参考线一起移动。动画的 68 是离架演示行程。真实插头、旋转止口和操作空间要另核。[Blender 模型核对](Blender.json) 和 [成片逐帧核对](Movie.json) 只确认图形与时序。
- [曲线与半径](../FanShape.csv) 采用 [Festo 197383](https://ftp.festo.com/Public/PNEUMATIC/SOFTWARE_SERVICE/Datasheet/EN_GB/197383.pdf#page=1) 的 Ø4 气管通流弯曲半径 16，以及 [igus CF98.PLUS 规格](https://www.igus.de/flexible-leitungen/news/cf98-plus-cf99-plus) 的 3 倍外径作选型目标。EM 与 SL7、SL8 的参考外径分别为 6.5 和 4.5。成品带插头后的最小弯曲半径、护套、扭转与寿命以订购件为准。

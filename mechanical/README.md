# A350 · P1 机械原型

全站见 [A350-Station.step](A350-Station.step)，含 800 × 600 的台板、两组停靠座、四个料位、相机架和底座护罩。护罩另有 [STL](STL/) 供切片软件读取。

单独检查手臂时，在 CAD 中打开 [A350-Arm.step](A350-Arm.step)，主臂已接合 T1，托片离开原支承面 32 mm。[T1 夹具](A350-T1.step) 和 [T2 吸具](A350-T2.step) 分别以腕心为原点，局部 +Y 沿工具朝工件。全部长度单位为 mm。

| 文件 | 怎样用 |
|---|---|
| [STEP](STEP/) | 每种自制件一份实体，按零件号关联工艺和数量。相同零件不重复导出 |
| [Parts.csv](Parts.csv) | 数量、材料、装配编号、质量和工艺备注。随件为采购总成的分解项，避免重复下单 |
| [Drilling.csv](Drilling.csv) | 孔序和入口坐标均相对该件 STEP 原点。法向指向孔外，沿反法向进刀。末道攻丝栏优先，光孔底径不能代替攻丝 |
| [Fasteners.csv](Fasteners.csv) | 螺钉头所在件、孔序、接收件、螺钉长度、夹持厚度和名义旋入量。供应商自带螺钉按专用图 |
| [Transforms.csv](Transforms.csv) | 每个零件从本地坐标到所属运动坐标系的 3 × 4 齐次变换，行优先，右乘列向量 |
| [StepReadback.csv](StepReadback.csv) | Open CASCADE 重新读回、检查实体和拓扑，并比较导出前后体积 |

### 结构选择

1. B01 至 B06 与 RU85 构成回转底座。径向和倾覆载荷由轴承支承。十字浮动滑盘传递扭矩，实际换向空程、磨损和热胀需实测。回转轴与电机输出轴分别找正。上盘先预装 A11，再接内圈。
2. 肩和肘均采用同侧双孔圈。先装定子外环螺钉，再装输出隔套和下一级连杆。A21 两孔群中心距 210，J3 至 J5 为 200。J4、J6 分别绕前臂和工具轴转动。逐轴校零后才可使用运动学模型。
3. 腕部采用 QC-1。M01 对接主盘，M02 连工具盘。T11 和 T21 装在各自盘下。T1 以常闭指钩住标准提手，托片及提手另计约 88 g。T2 面向轻、平整、无孔的试片。不得将吸具的载荷按 T1 的 300 g 计算。
4. 工作台 +X 向右、+Y 朝来料区、+Z 向上。依次绕 −Z、X、X、Y、X、Y 转动。肩高 194，T1 承托面距腕心 264，T2 唇口距腕心 239，空主盘接合面距腕心 138.9。反算和几何定义见 [a350](../a350/)。

### 技术依据和首件边界

- 关节采用 [RobStride 原厂 CAN 2.0 资料库](https://github.com/RobStride/Product_Information/tree/500f0ff470bcde4050efdabd37adabc5b977c3c9/Product%20Literature/CAN2.0) 的 RS00-20261117、RS03-20261030、RS06-20261223、RS05-20261109 版 STEP 和 261023 中文手册。自建接口模型省略内部结构，前后孔深按手册限制，不能拿 STEP 中的钻底深作为可用螺纹。采购时核对编号尤其是 CAN 模式。
- 查 [THK RU 系列尺寸表](https://www.thk.com/us/en/products/cross_roller_ring/cross_roller_ring/ru/) 与 [RU85UUCC0 产品页](https://store-na.thk.com/Product/ru85uucc0)。外圈向上沉孔、内圈通牙，两节圆分别为 105 和 65。
- [ATI 9630-20-001 Rev 05](https://www.ati-ia.com/app_content/Documents/9630-20-001.auto.pdf) 图 1 提供快换两半的装配面。[ATI 使用手册](https://www.ati-ia.com/app_content/Documents/9610-20-1955.pdf) 第 16、27 页对接距离描述不同，按更小的 1 mm 上限设计，预靠近留 0.5 mm。锁销、内部气路和接头活动范围没有用供应商实体替代，首件用实物配做并核对极性、净空、锁止和失压表现。
- [SMC MHZ2 目录](https://ca01.smcworld.com/catalog/BEST-5-4-en/pdf/4-p0417-0485-mhz_2_en.pdf) PDF 第 30、38 页给出常闭气爪参数和安装尺寸。常闭指的弹簧夹紧力不能套用有气时的内撑力，本设计用指钩承托。滑块、背面孔与 M5 端口方向需按实物确认。[SMC ZP 目录](https://ca01.smcworld.com/catalog/VacuumPad-en/mpv/VPad-p026-130-ZP_en/data/VPad-p026-130-ZP_en.pdf) PDF 第 8 页给出吸盘螺杆和调高范围。
- 紧固件实体按螺纹底径简化。质量为标称值、几何估算或工程预留。名义无干涉不涵盖公差、软线、气管和工具伸入路径。首件按连接对配作，实测孔深、同轴度、预紧、支承刚性和反向空程。未实测承载、防坠、制动与防护前不得带载联动。

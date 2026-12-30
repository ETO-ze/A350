> [Q26.1 首件](../../../mechanical/Interface/Q26/)　沿用基础结构。快换、停靠、低位走线、端接及相关零件以新图为准。请勿按原版整包下单。

# C6 整站紧固定位册

[119 页 A3 定位册](A350-Drive-Screws.pdf) · [8 页 A4 袋签](A350-Drive-Bags.pdf) · [按料号领用](Picking.csv) · [按袋号分拣](Bags.csv) · [519 个安装位置](Places.csv) · [现场记录空表](Record.csv)

适用一台 [Drive](../) 六槽盒 C6 工位。图页和标签为 DR1 版。整站 [STEP](../A350-Drive.step.zip) 中有 519 颗单独建模的螺钉或穿栓，加 128 件配套垫圈与螺母，共 647 件、51 个采购料号。已计入 [Drive 采购清单](../../../procurement/Drive/)，不重复下单。外购组件的自带紧固、锚固、备件及 D61 量具的临时螺钉不在这 647 件内。

**先按版本领料，再按装配顺序使用。** 27 袋、100 处涉及快换认可图，见红头袋签。图上的首件试配也需要实际螺纹、材料等级和配合件。模型未确定扭矩、摩擦系数和锁固工艺。试装须先卸载、隔离电气能源与气源、释放残压，另外承托重力件并约束弹簧机构。

## 在工作台使用

1. 打印第 3、4 页配料表或复制 [Picking.csv](Picking.csv)。每种规格按料号点齐，按右栏分到 S001 至 S111。每袋只装一种螺钉料号，可以带配套垫圈和螺母。实际单价、包装和损耗在采购工作簿处理。
2. [标签册](A350-Drive-Bags.pdf) 以 A4 原尺寸打印，核对底部 50 mm 校验线。单签 64 × 51.5 mm，按细线裁切。P 指向定位册页码。红头袋与其他试配料分开。二维码只含版本、袋号、螺钉料号和数量。
3. [第 1 页](A350-Drive-Screws.pdf#page=1) 按区域跳转，[第 5 至 8 页](A350-Drive-Screws.pdf#page=5) 按工位跳转。左图从螺钉头看向工件，编号与下表对应。右图只移出这一袋的螺钉，用于找配对关系。部分邻件、槽盖和滤芯已隐去，未模拟安装路径。右上回目录，左上回首页。
4. 按[整站装配与核线](../README.md)、[子装配树](../../arm-steps.csv)和 [61 袋先后提示](Sequence.csv)决定工序。各子装配可以在不同夹具上先完成，袋号只负责定位。使用 [Record.csv](Record.csv) 的副本记录机号、批次、实际夹厚、旋入、露端、有效牙、防松和工具设定，附紧固依据与复核人。

| 易混位置 | 做法 |
|---|---|
| [W21 上端](A350-Drive-Screws.pdf#page=12)与下端 | 上端 S004 用 12 颗 M8×30。下端 S005 用 12 颗 M8×25，挂柜板前完成 |
| [S031、S032](A350-Drive-Screws.pdf#page=39) | 在独立夹具上先锁 A62Q 两颗，再把 A61 合到 J6。可在 [F6 留支架测量](../../../mechanical/Datum/Wrist/)，清点撤量具后装 Q61 |
| [M5×16](A350-Drive-Screws.pdf#page=62) | 两副工具盘分别用 4 颗 ATI-M5-16，12.9 级。停放座另取 ISO-SH5-16 共 12 颗。M4×20 和 M6×16 也各有两种用途 |
| [S060](A350-Drive-Screws.pdf#page=68) | T21 先与两支 T22 预装，后合工具盘。长直批杆与 M03 名义仅留 0.0066 mm，不能作为实际工具余量 |
| [六槽盒](A350-Drive-Screws.pdf#page=74) | 独立翻转横梁，用 S066 将 PB3 装到 PB2L。按[装料册](../../../mechanical/Beam/)装盒、合盖用 S067，收齐 GB8 后才用 S065 固定预装横梁 |
| [S086](A350-Drive-Screws.pdf#page=94) | 在柜板尚未挂装时锁分体导向，H-D1-1、H-D1-2 都要让开 AHLOCK、AHUNLOCK 和 AH3。线管须有退让，不能靠工具强压 |
| [S100](A350-Drive-Screws.pdf#page=108) | CP01-7 专用外径 12 的 FW6N。其余七颗和 CP02 八颗均配外径 18 的 FW6 |
| [S102、S110、S111](A350-Drive-Screws.pdf#page=110) | CP02 从背面先装 CA7 的 2、4 孔。挂板后先锁 CP02-5，再装 TE 到 1、3 孔。CP02-7 在 HA-V3 进位前完成 |

## 离线查袋签和挡件

在仓库根目录运行。沿用 A350 Python、NumPy 和 OpenCV 环境。图片解码另用 Pillow。全程只读，输出 JSON，不连接相机或机械臂。

~~~powershell
python -m a350 screw S046
python -m a350 screw CP01-7
python -m a350 screw T1-S.01
python -m a350 screw M5x16
python -m a350 screw FIX-FW6N
python -m a350 screw --where K16Y
python -m a350 screw --where C61
python -m a350 screw --blocks 06/AHLOCK
python -m a350 screw A350/C6/DR1/S046/ISO-SH3-16/Q2
python -m a350 screw --image build/label.png
~~~

读照片时，只保留一个完整二维码和周围白边。文字标签按本版清单全字段比对。吻合只说明编码与本地表一致，袋内料号、等级、数量还要实点。按位号查询时，整袋物料仍列出整袋数量，位置栏只显示对应一颗。用 `--where` 可查图号、装配实例或工位，还会找到只在局部视图出现的垫件。用 `--blocks AHLOCK` 查全段，用上述 06 前缀只查台下段。

## 叠厚与工具检查

- [Axes.csv](Axes.csv) 从整站 STEP 回读螺钉轴、长度、对边、帽下座面和工具朝向。[Places.csv](Places.csv) 把位号接回图孔、接收件和原始记录。夹持加名义旋入再加露端等于头下长度，螺母连接以螺母高度代旋入。342 处核图孔，22 处核螺母座面，另 155 处只核对装配矩阵。外购螺纹仍需来料确认。[Context.csv](Context.csv) 列出局部视图的邻件。
- 取 T1 在取料位上方 32 mm 的静态姿态。从钉头外 0.01 mm 开始，内六角杆按外接圆直径加 0.10、外六角套筒按外径 20，向外量 75 mm。抽钉按头部外包直径加 0.10，量一个头下长度。以体交叠超过 0.0001 mm³ 为一次记录。原始结果见 [Probes.csv](Probes.csv)、[Hits.csv](Hits.csv) 和 [Geometry.json](Geometry.json)。
- 230 处杆件受挡，143 处抽钉受挡，并集 231 处。其余 288 处只通过这两种名义圆柱检查。按 [Blockers.csv](Blockers.csv) 查逐颗挡件和处理方法，按 [Stages.csv](Stages.csv) 查 654 个交叠记录与关联工位。10 处需要把已经穿过半夹的线管在松弛状态下实配让开，见 [Stages.json](Stages.json)。还需考虑反扳手、手柄、走线、真实连接器与公差。
- 对台下 24 处再用 Ø9.2 × 118 的包络核对 [HGuide.csv](HGuide.csv)。[独立边界复算](Surface.json)检查了 8,036 对。发现三处网格与曲面微隙差异、两处大工具求交漏项，见 [Surface.csv](Surface.csv)。后两处在工具和气管公共内部各取一点，到两实体外表面的距离都是 0.55 mm，可容纳半径 0.50 mm 的球。[Witness.csv](Witness.csv) 和 [HPairs.csv](HPairs.csv) 保留内球和原始结果。内球体积是交叠量的下界。本版同时修订了 [H 10 工序图](../../../wiring/Transfer/A350-Transfer.pdf#page=10)。
- [图册回读](Book.json)、[标签校验](Labels.json)、[物料与视图统计](Inventory.json)、[命令测试](Queries.json) 是数字文件检查。打印缩放、实际扫码和来料尚无实测记录。

## 复算入口

只核现有表和 PDF 可用 `python -m engineering.screw_test`。完整制图依赖项目 CAD 环境、PyMuPDF、ReportLab、Pillow、OpenCV 和 C11 编译器。可用环境变量 ZIG 指向 Zig，或 CC 指向兼容编译器。运行下列模块时会重写本目录的生成文件，先备份实测副本。工具轴求交会耗时较长。

~~~powershell
$modules = 'screw_model','screw_mesh','screw_scenes','screw_labels','screw_packs','screw_records','screw_order','screw_pass','screw_screen','screw_book','screw_test'
foreach ($module in $modules) {
    python -m "engineering.$module"
    if ($LASTEXITCODE) { throw $module }
}
~~~

[加工册与零件提取](../../../fabrication/Drive/) · [快换认可图询图包](../../../mechanical/Interface/) · [工位称重](../../../mechanical/Beam/) · [接线与下料](../)

> [Q26.1 首件](../../mechanical/Interface/Q26/)　沿用基础结构。快换、停靠、低位走线、端接及相关零件以新图为准。请勿按原版整包下单。

# A350 Drive 备料与询价

[下载六轴版工作簿](A350-Drive.xlsx) · [按工序领料](Lots.csv) · [六轴接线与整站模型](../../assembly/Drive/) · [逐项来源](Trace.csv) · [机加工、打印和型材分包](../../fabrication/Drive/)

对应带 Y11、Y12、Y21、Y22 四处分接的落地站。主机与 S2、FIO1 各一块同站使用。选 C6 时配六槽盒，关联 451 个料号。选 KIT 时按三类 T1 工装轮换备齐，共 465 个料号，含 14 项现场范围。没有采购单，不含已确认的总价。桌面安装时台架、柜板和线长需要重新核实。

在仓库根目录运行 `python -m a350 make C6` 可按同一配置查加工件数量。型材的 40 个截段取自 8 根母料，不能在工作簿以外再按截段计价。

C6 备料后按[紧固领料表](../../assembly/Drive/Screws/Picking.csv)分出 51 个料号，配成 [111 袋](../../assembly/Drive/Screws/)。647 件都已计入单台清单。用 `python -m a350 screw M5x16` 核对同尺寸不同等级的用途，按袋签分开领用。

1. 将工作簿复制到项目外的工作目录。先在“备料概览”选配置、台数和每台额外搬运样板。控制板和作为工件的板分别计数。样板可选 none、S2、FIO 或 both。
2. 在“采购报价”按 SKU 填可用库存、处理、人民币单价、起订量、包装倍数、一次费及凭据。未确认的报价留空。自备、随附或计价的填写方法见[原表说明](../)。报价未齐时只显示已知合计。
3. 用 [Variants.csv](Variants.csv) 查其余配置，用 [Trace.csv](Trace.csv) 查单件去向，用 [Lots.csv](Lots.csv) 查分批数量。沿用[双板元件](../Boards.csv)、[柜内型材](../Rails.csv)与[目录参考](../Catalogue.csv)。板上元件按原参考合计约 435.77 元，裸板、装联、连接配件及整站设备另计。
4. [19 行差异](../../assembly/Drive/Extras.csv)已计入总表。K17-1 保留，K17-2 换 K17Y，K19、K16 分别换 K19Y 和 K16Y。三套 K17Z 合计多 6 颗 M3×16，另配 6 垫、6 螺母。Y21 使用 K23A、B、C 各一和两条扎带。分接处共有八个独立压点，热缩段按成品数量计，试缩与损耗另核。
5. 线材按 [Stock.csv](../../assembly/Drive/Stock.csv) 领用，切长按 [Cut.csv](../../assembly/Drive/Cut.csv) 的下料号。对照 [Lines.csv](../../assembly/Drive/Lines.csv) 核查线色和端点。施工尺寸、线径、封护材料、压接套和模具要在实物样件上试配。

## 命令行

在仓库根目录执行。第一条计算一套 KIT 的需求，第二条核对两台 B99-S2，每台另备一块 S2 搬运样板。第三条读入已填写的 [RFQ.csv](RFQ.csv) 副本或 Excel 报价页另存的 UTF-8 逗号分隔文件，输出目录须是新目录。

```powershell
python -m a350 quote KIT --drive
python -m a350 quote B99-S2 --drive --samples S2 --cells 2
python -m a350 quote C6 --drive --prices build/prices-drive.csv --out build/c6-drive
```

有 `--drive` 时读本目录。省略它会读 [Q1-C](../) 的 452 行清单。两套表的用量版号不同，导入时会拒绝跨版本套用。原 Q1-C 的粗估区间没有覆盖全部新增定制件。按同一配置及含税口径回填后再比较。

[汇总结果](Check.json)按 11 种配置与各批领料复加。工作簿在 Excel 中复算过六张表、配置切换、排序和试填报价。发布文件不保留测试价格。价格表和端点表都与实际设备控制分开。

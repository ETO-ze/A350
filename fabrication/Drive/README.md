> [Q26.1 首件](../../mechanical/Interface/Q26/)　沿用基础结构。快换、停靠、低位走线、端接及相关零件以新图为准。请勿按原版整包下单。

# Drive 单台加工图与备料分册

[直接下载五个分包](https://github.com/ETO-ze/A350/releases/tag/drive-make-01) · [197 页 A3 加工册](A350-Drive-Make.pdf) · [选配置和查图号](Parts.csv) · [孔位](Holes.csv) · [型材定尺](Cut.csv) · [三维与轮廓原件索引](Files.csv) · [整站装配](../../assembly/Drive/) · [采购](../../procurement/Drive/)

新制采用 Drive 六轴接线、E 版相机架和 R1 钩指。图册覆盖整站采购表中需要加工的零件和需要截取的母料。外购件、紧固件、电子料、板厂文件、线束和选装量具另查对应清单。**每台设备只选一个配置**，先定要搬什么，再分工艺。桌上已有承台时不能直接套用落地台架的尺寸和裁线长度。

| 单台配置 | 加工图号 | 加工件上限 | 型材截段 | 分册页数 |
|---|---:|---:|---:|---:|
| P11、P11-2、P11-3、P11-4 小件盒 | 133 | 271、273、275、277 | 40 | 180 |
| 100g、200g、300g 试重 | 132 | 271、273、275 | 40 | 179 |
| B99-S2 或 B99-FIO 载板 | 131 | 268 | 40 | 178 |
| C6 带盖六槽盒 | 135 | 280 | 40 | 182 |
| KIT 备齐可替换托具 | 143 | 299 | 40 | 190 |

上限含待实测的 T13 至多两件，也含暂停加工的 16 个图号。型材 27 个图号的 40 段从 8 根母料取得，按采购表领一次。柜内线槽的盖、底一起配切。[钢架](../../support/)使用 22 段方管，净长合计 18,019 mm。方管必须按[实物编号](../../support/SHS.csv)与[钻孔方向](../../support/Drill.csv)区分单壁和双壁。**本目录的 Cut.csv 只管型材**，[线束下料表](../../assembly/Drive/Cut.csv)另列 140 个下料号。

### 在工位看图

1. 第 2 页是技术条件。第 3 页查组合，第 4 至 7 页点图号，第 8、9 页点锯号，第 10、11 页对照正反面，第 12 至 197 页看单件。每张图保留本地 STEP 路径或 T13 轮廓、摘要前 16 位和采购号。图纸按 mm 标注，以标注和模型为准。
2. [W01E](DXF/W01E-XY.dxf) 与 [W30-F](DXF/W30-F-XY.dxf) 均沿 +Z 向下看，背面层共用正面 XY 轴，原点为 J1 轴心投影。翻面装夹后再转换机床坐标。W01E 有 70 条轴线，其中四处反面沉孔，共 74 个圆。W30-F 有 32 个通孔和 20 个反面 M4 盲孔。
3. 按孔号查入口面，沿外法向反方向加工。孔径为几何底径，末道另做牙或配合。全径深不含钻尖。名义抽样最薄盲底为 A61 的 1.10 mm，需结合刀形、装夹和公差定工序。模型不含螺纹牙型。
4. 装配时保留 K17-1，K17-2 改用 K17Y，原 K19、K16 改用 K19Y、K16Y，三处共用 K17Z。V07 和 V08 各三件。C6 配 PB2L，B99 配 PB2，KIT 两件都备，P14 只需六条。
5. 选 [C6](../../mechanical/C6/) 时只打印一件 C61M 留量毛坯，按 C61 加工到成品。C63 按 A、B、C、D 各一片。[控制盒](../../enclosure/)的喷涂、透窗、丝印和紧固件另查对应目录，E11 和 E12 各一件。

### 用命令行分包

在完整仓库根目录运行。已使用 Python 3.14、NumPy、OpenCV 4.13 和 PyMuPDF 1.27.2.3 测试。只查询时不需要 PyMuPDF。命令离线执行，不访问设备和供应商。导出与逐字节比对使用同版分册工具。换 PyMuPDF 或压缩库后，PDF 字节可能不同。

~~~sh
python -m a350 make C6
python -m a350 make C6 --out build/C6.zip
python -m a350 make C6 --check build/C6.zip
python -m a350 make C6 --group Trial --lot SLS --out build/Nylon.zip
python -m a350 make C6 --part E11 --part E12 --out build/Covers.zip
python -m a350 make C6 --lot Rail --lot Duct --out build/Cabinet.zip
python -m a350 make KIT --group Hold-ATI --out build/Query.zip
~~~

可以重复使用 `--part`、`--lot`、`--group`。同类取并集，跨类取交集。每个显式选项都必须命中。检查时传入与导出时相同的配置和选项。重复图号、旧图号、无关配置、文件变化或已有同名 ZIP 都会终止。分包的数量以一台为准。

| 分组 | 处理 | 可选工艺 |
|---|---|---|
| Trial | 先确认实际接口、材料和工艺，试配首件 | CNC、Turn、Flat、FDM、SLS、MJF |
| Hold-ATI | 暂停加工，只用于询图，详见[快换交流包](../../mechanical/Interface/) | CNC、Turn、Flat、SLS、FDM |
| Measure | T13 只提供轮廓和选厚表，可不装 | Shim |
| Cut | 保留原母料号、截段位置、锯耗和余料 | Tube、Rail、Duct |

每个 ZIP 内有可跳转的 Drawings.pdf、单配置 Parts.csv、配套 Files.csv、说明和 SHA256SUMS.txt。图纸右下角红字选择当前配置，DM 页号保留原编号。含孔或切料时附对应表。各工艺用统一的图号目录，多个格式只计一次。一个分包中的材料种类可能不同。比如 FDM 有 TPU 和 PETG，应分料。

### 校核与复现

[模型摘要](Checks.json)对应 [177 次 STEP 回读](Step.csv)、[孔壁与盲底取样](Probe.csv)、[49 组 STL 对齐抽样](Mesh.csv)。读回包含七个 T13 厚度样例，均不作默认生产件。网格与参考面共取 28,224 个点，最大样本距离 0.0441 mm 以内。抽样只检验交付文件之间的一致性。首件公差、材料收缩、足够的螺纹长度和整机刚度须实测。

[图册索引](Book.json)有 197 个书签、226 个跳转、151 个剖面页。[输入摘要](Source.json)固定数量表、孔表和原图等输入。[分包测试](Tests.json)列出 11 种配置、19 次完整往返、24 种拒绝情况和预生成包的 SHA-256。厂商未签认的快换、现场工程、安装和安全条件均未由这些软件检查确认。

仅在改过源模型或采购数量的开发副本中重新生成。顺序如下，依赖另含 cadquery-ocp-novtk、ezdxf、trimesh、SciPy、Rtree、ReportLab 和[制图字体](../../engineering/paper.py)。最后一步在 build/release 生成五个互有重叠的便携包，包括 C6、KIT、控制盒 E 系列和两种剔除暂停项的打印分包。它们供不同工位使用，切勿合并计数。

~~~sh
python -m engineering.make_verify
python -m engineering.make_book
python -m engineering.make_test --packs
~~~

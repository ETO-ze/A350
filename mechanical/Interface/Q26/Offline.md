# 没有安装 CAD 和视觉软件时怎样查图、追线、备料

**A350 · Q26.1**　使用本机 Python 3.11 或更新版本。解压到短路径，在含有 `a350` 的目录打开终端。以下命令只读取表格和几何标识，写文件时需要新路径。只用标准库，`-S` 禁用第三方包。工具不会访问 CAN、串口、相机和网络。

## 先选要看的图纸

[装配顺序与尺寸](A350-Q26.pdf)　·　[实尺纸样](A350-Q26-Scale.pdf)　·　[低位主束打点](Low/Layout/A350-Q26-P0.pdf)　·　[快换询价图](RFQ/A350-Q26-RFQ.pdf)　·　[检测头调高](Level/A350-Q26-Level.pdf)

[带跳转的配线册](Build/A350-Q26-Wires.pdf)　·　[双端线标](Build/A350-Q26-Tags.pdf)　·　[夹爪端接](../../../hardware/YT1/Wiring/A350-YT1.pdf)　·　[备料工作簿](../../../procurement/Q26/A350-Q26.xlsx)

```sh
python -S -m a350.workshop --help
python -S -m a350.workshop new records/P01
python -S -m a350.workshop wire YT1.J2.2
python -S -m a350.workshop wire MT1.3
python -S -m a350.workshop wire AHLOCK --family AIR
python -S -m a350.workshop supply-q26 Drive --rests 1 --gauges 1 --out records/P01/Stock.zip
```

- `new` 生成 6 张工作表。已有记录目录会保留。用新目录名建立第二份。01 给原厂填写，02 到 04 在首件上记录，05、06 可由核算程序回读。
- `wire` 的 `found` 是直接命中，`routes` 是能追到的线，`cut_references` 是同键只领一次的备料。`cross_face` 列对应针号，不能作为已接通的证据。检查 `unused` 的绝缘提示。YT1.J2.2 应命中 DSC-2，注意开爪和闭爪的区别。
- `supply-q26` 的 Drive 可换成 S48。只做托架和量检具用 Tools。`--rests` 与 `--gauges` 为整批共享数量。选装 Q26N 和现场条件单列。表中制造文件用完整工程相对路径引用。便携版不带所有加工零件。

## 记录实测值

```sh
python -S -m a350.workshop level-q26 --read records/P01/05-Level.csv --to-fit records/P01/Gap-Pair.csv
python -S -m a350.workshop fit-q26 --read records/P01/06-Pair.csv --bench
python -S -m a350.workshop fit-q26 --read records/P01/06-Pair.csv
python -S -m a350.workshop q26 joined --demo --json
```

请先填表再运行前三条。空白测量值会被拒绝。采用 Q26N 并通过其静距筛选时，第一条生成只带 4 个间隙边界的新表。后两条改读补齐的 Gap-Pair.csv，保留相对独立的 06 空表。`--bench` 仅检查散件与工位。没有执行实测时可省略 `--read` 及其路径，查看版本与名义尺寸。

最后一条在内存中演示工具端无源矩阵。实际测量要按图册分离板、缆、两者组合、T2 编码插头，断电并卸除所有主动器件。先用 `q26 board --help` 查参数。用真实样件号和仪表号配合 `--blank` 生成新的 CSV。逐对填入欧姆数及测量误差，再用相同编号和 `--check` 读回。四个阶段的关键词为 board、cable、joined、t2，四表不可合并。

## 给脚本或本地 Agent 使用

设工作目录为解压根目录。用参数数组启动上面的模块，传入标准输出编码 UTF-8。`wire` 和 `new` 默认输出 JSON，其他子命令加 `--json`。先判断退出码再解析。0 仅表示所选命令完成，需看 `status`、数据来源和筛选范围。2 表示参数、证据或数据有误，3 表示超出筛选范围。禁止把 `--demo` 的结果写入实测栏。初始表单摘要用于辨认版本，与验收签名无关。

**装配边界**　仅用于准备、离线追线和首件复核。供应商接口和实物验证未完成。不能以此批准加工相关配套件、带电插拔、加压或启动机器。

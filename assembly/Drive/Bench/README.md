> [Q26.1 首件](../../../mechanical/Interface/Q26/)　沿用基础结构。快换、停靠、低位走线、端接及相关零件以新图为准。请勿按原版整包下单。

# A350 C6 · 离线工位册

[下载离线包](https://github.com/ETO-ze/A350/releases/download/drive-assembly-01/A350-C6-Bench.zip) · [只下载 580 页 PDF](https://github.com/ETO-ze/A350/releases/download/drive-assembly-01/A350-C6-Bench.pdf) · [47 场景 Blender 原工程](https://github.com/ETO-ze/A350/releases/download/drive-assembly-01/A350-Stages.blend) · [带字幕和章节的六段影片](https://github.com/ETO-ze/A350/releases/tag/drive-assembly-01)

工作台上建议解压离线包，先看 [00-Start.txt](00-Start.txt)。PDF、三套嘉立创工程、Gerber、IPC、整站和控制盒 STEP、临时线位、打印件、实测空表及采购工作簿放在一起。只看图可单独下载 PDF。文件按一台 C6 配置，其他工装单独核用量。实物未装配和带载验证，快换主盘的供应商装法仍待确认。

| 从哪一步开始 | 整册页码 | 实例 |
|---|---:|---|
| 确认分册和选页 | B001 | 20 个分册。页眉右侧为 B 号，中部为原分册号。 |
| 找到装配顺序 | B002 | O01–34 为工位卡，O35–44 为局部详图。蓝色按钮可回到前序。 |
| 领一袋螺钉 | B003 | 点 S110 打开紧固图，点同行的 O27 回到挂柜顺序。 |
| 查连接和切长 | B004 | P19–33 按芯核，P34–40 按毛坯核。盒内短线另列。 |
| 对接快换及试装量具 | B316 | 先看 QC11 问题清单。DCK 为两套工具的散件量规。 |
| 加工图查找 | B387 | 原 DM04。图号可与 [分工艺制造包](https://github.com/ETO-ze/A350/releases/tag/drive-make-01)互查。 |

**版本选择**　五对旧线长不沿用。腕端、钩指、C6 和第一轴分接只收相关页。QW 的封面返回总目录，YT 旧配线页转到 P23，旧下料页转到 P34，C6 原载荷页改看 LD。选页和跳转可查 [Pages.csv](Pages.csv) 和 [Redirect.csv](Redirect.csv)。板图、标签和校验尺保持各自纸张尺寸，见离线包里的独立文件。

## 查号不需要接设备

仓库根目录运行 `python -m a350 bench`。离线包的 `bench.py` 仅使用 Python 标准库，可用 Python 3.10 或更新版本。

```sh
python bench.py --verify
python bench.py H-D1-2
python bench.py X41.01
python bench.py CP02-7
python bench.py 07/HA-V3
python bench.py P03 --kind part
python bench.py ISO-SH3-10 --kind sku
python bench.py S086 --json
```

查 X41.01 可以沿 FIO.J1.1、I01-1、TX-20、X51.09 和 SA09 查到 PS1.1。HA-PS1 只领一根三芯毛坯。P03 同时是端号、试片和分册页。默认保留多个含义，用 `--kind` 限定。B580 表示整册第 580 页。支持原始袋签字符串，图片识别仍用仓库里的 `python -m a350 stage --image label.png`。

原件留在包中，把要填写的表另存为副本。`--verify` 会指出清单中被修改或缺失的文件。查询按随包设计生成，不会将实测表的更改自动写回索引。

## 重建与验证

```sh
python -m engineering.bench_book
python -m engineering.bench_finder
python -m engineering.bench_release
python -m engineering.bench_test
```

- [合订册检查](Checks.json)覆盖 576 张原页，逐页比较正文、图像数和页眉下方渲染，回读全部 600 条书签及 8,023 个链接目标。厂商链接需联网，分册之间可离线跳转。
- [查号索引](Finder.json)对照 1,285 个接线编号和 519 个螺钉位号。同一采购号跨工位用量先加总，按 465 个料号、11 种配置复核。C6 使用其中 451 个料号。
- [交付包检查](Distribution.json)记录整包校验值。单独解压试跑，不使用附加模块。三套板各含原理图、PCB、工程入口、光绘及 IPC。保持各板的目录树完整。
- 合订册与离线包生成在 `build/release/Bench/`。STEP、PCB 原文件和实物试验具有不同用途。不要用动画插值、示例载荷或成品外观推断实测性能。

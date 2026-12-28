# 复现 MT4

在此目录运行 `python issue.py` 可直接复核随附交付包。无需启动 EDA。脚本检查原始工程摘要、压缩包、IPC 引脚位置、孔、铜区连通关系、阻焊、钢网、丝印退让及各网端点。此步骤不能代替重新运行嘉立创原生 ERC、DRC。使用 Python 3.14、Shapely 2 和 Pillow，保留默认断言。与 [FIO1](../../FIO/source/) 共用底层读写、格式校验和 CAM 解析程序，需保留两个 source 目录的相对位置。

- [board.py](board.py) 定义实物方位、焊盘、料号和尺寸，原点在元件面左上，Y 向下。所有坐标单位 mm。
- [sheets.py](sheets.py)、[routes.py](routes.py)、[legends.py](legends.py) 分别给出图纸、8 条独立连线和双面文字。X1、X2 只形成裸铜测试孔，不能采购或贴片。
- [v4.py](v4.py) 在新目录生成源文件。[verify.js](verify.js) 在独立会话中比较实体、网络、原理图与板图后才执行同步。[cam.py](cam.py) 读取原生记录再独立重建 Gerber 几何。

## 重新生成嘉立创工程

在 Windows 上给环境变量 LCEDA_PRO_CLI、EPRJ3_ENGINE、EASYEDA_FORMAT 分别指定嘉立创 EDA 专业版 4.1.128 原生 CLI、eprj3-v2.2.11 引擎目录和 easyeda-format 目录。另需 Node 和 Playwright Chromium。外部软件与授权不随工程分发。先用 CLI 的 doctor 确认连接可用、版本匹配。MT4_ROOT 指向专用空白构建目录，默认位于仓库 build/mt4。每次重建用新编号和新输出目录。

~~~sh
python routes.py
python v4.py m101
python run.py m101 preview
python run.py m101 final
python run.py m101 export
python cam.py m101
python issue.py m101 --out ../../../build/MT4-m101
python issue.py --out ../../../build/MT4-m101
node view.cjs m101 export ../../../build/MT4-m101/Documents/Circuit.pdf
~~~

逐行运行，有异常先停止。预览不得修改工程。final 需看到 saved 为 True，moved、netdiff 均为空。export 会重开已保存副本，要求前后摘要一致、ERC 和 DRC 均无异常、飞线为零。导出生产目录时先在临时目录核对，已有输出目录会拒绝覆盖。该目录只含工程、制板和装配表等电路资料。新工程内部 ID 可以不同，比较时看器件、引脚、网络、坐标和图形。

## 托座、测试表和图册

以下在仓库根目录的设计副本执行，会更新对应的设计输出。先保存自己另做的修改和实测表。使用随附版本的硬件目录，重设计时先在副本整合新的制板与装配文件。依赖 CadQuery、网格与 PDF 模块、Blender 5.0.1 以及中文字体。

~~~sh
python -m engineering.mt4
python -m engineering.mt4_test
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python blender/mt4_scene.py -- Face Contacts Bench Order
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python blender/mt4_check.py
python -m engineering.mt4_book
~~~

工装检查会重读四个 STEP 和一个 STL。图册核对书签、页数、端标、插图和必需字符串。仅生成一次测量记录可用 [loom-check](../Test/)，不涉及重新出图。

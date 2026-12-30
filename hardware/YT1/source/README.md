# 复现 A350 YT1

本目录运行 `python -B issue.py` 可离线核对现有制板包。保留断言，使用 Python 3.14、Shapely 和 Pillow。与 [FIO1](../../FIO/source/) 共用原生工程格式与器件工具，保留相对路径。验证报告位于 [Checks.json](../Documents/Checks.json)。附带的原生工程用独立副本打开。

* [board.py](board.py) 定义从左上向右向下的毫米坐标、元件、孔与引脚。[routes.py](routes.py) 定义 7 条路径、20 段铜线。[contract.py](contract.py) 核对电气契约。[sheets.py](sheets.py) 与 [legends.py](legends.py) 定义原理图和丝印。
* [v4.py](v4.py) 输出新工程。[run.py](run.py) 在独立 CLI 会话中执行 [verify.js](verify.js)。[cam.py](cam.py)、[testpoints.py](testpoints.py)、[panel.py](panel.py) 重建连通性与两视图。[issue.py](issue.py) 同时核对线路、图纸、元件表和制板包。
* 插座的六个无铜定位孔是独立板级对象。相对首末焊盘各向外 1.50，朝插口 2.10。保持每只插座两个孔和四角固定孔共 10 个独立落钻。不要再在封装中加同坐标孔。

## 从源文件重建

使用 Windows 嘉立创 EDA 专业版 CLI 4.1.128、eprj3-v2.2.11、easyeda-format、Node、Playwright Chromium。环境变量 `LCEDA_PRO_CLI`、`EPRJ3_ENGINE` 和 `EASYEDA_FORMAT` 分别指向 CLI、引擎目录与格式工具。`PLAYWRIGHT_EXECUTABLE_PATH` 可指定浏览器。保持原始工程不变。将 `YT1_ROOT` 指向独立构建目录，默认仓库 `build/yt1`。先检查原生 CLI doctor 和本地服务。在当前目录用未用过的字母数字编号及空白交付路径运行。

~~~sh
python -B routes.py
python -B v4.py y101
python -B run.py y101 preview
python -B run.py y101 final
python -B run.py y101 export
python -B cam.py y101
python -B issue.py y101 --out ../../../build/YT1-y101
python -B issue.py --out ../../../build/YT1-y101
~~~

预览、同步保存、重开均须通过。时间戳与工程标识可能不同，需对照源网表和实物检查后单独更新版本，不能直接替换 CLI 内的 IPC 校验值。回到仓库根后可用以下脚本核查针位与线束。

~~~sh
python -B -m engineering.q26_test
python -B -m engineering.q26_wire
python -B -m engineering.q26_card
~~~

后两条重建 Wiring 下的设计表、空白表和 A4 图册，依赖工程 CAD 环境、ReportLab、PyMuPDF、中文字体及已生成的 Q26 安装表。实际计量记录放在独立目录。

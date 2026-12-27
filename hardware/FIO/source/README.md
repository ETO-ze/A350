# FIO1 生成源

日常修改直接打开上级目录的 eprj3。先读 fio.py 的器件、极性、库编码，再看 board.py 的连接与放置、sheets.py 的原理图、routes.py 的逐段路径和 legends.py 的丝印。坐标以左上角为原点，Y 向下，单位 mm。

在本目录运行 `python routes.py` 可输出两面走线预检，依赖 Python 3.14、Pillow、Shapely 2。两块回流区要由编辑器填充。独立检查 Gerber 和 IPC 使用 `python check_package.py`，在临时目录里解析。

## 重建独立副本

使用 Windows 版嘉立创 EDA 专业版 4.1.128 原生 CLI、eprj3-v2.2.11 目录、easyeda-format、Node 和 Python。外部程序及其授权未附带。用 LCEDA_PRO_CLI、EPRJ3_ENGINE、EASYEDA_FORMAT 环境变量指向它们。EV_A350 指向新建的空白构建目录。每次给出新编号，不要把工作中的用户工程放进构建目录。

~~~sh
python v4.py p101
python run.py p101 final
python run.py p101 export
python cam.py p101
~~~

生成原始工程并校验格式，补齐 v4 元数据、铜区、丝印、NPTH 后再校验。未铺铜前两条回流网络存在 D004，原生 final 阶段在独立无窗口会话中同步、填充、检查，再按条件保存。只有输出 saved True，重开后两项检查通过且飞线为零才能刷新生产资料。

之后在仓库根目录运行 `python -m engineering.mask FIO 构建目录/tests/p101/Native.zip`。回到本目录运行 `python handoff.py p101` 更新交付文件。四页原理图可用已安装 Playwright Chromium 的 Node 环境运行 `node view.cjs p101 export ../Documents/FieldIO.pdf`。重建会产生新文件标识，请比较连接、坐标和图形。

# 复现 IO12 P1.1

在此目录运行 `python -B issue.py`，用现有制板数据重建铜区，检查 76 网、端点、IPC、通孔、阻焊、钢网、丝印和摘要。使用 Python 3.14、Shapely 2 与 Pillow，保留断言。它不连接 EDA。另开工程进行原生 ERC、DRC 时使用独立副本。与 [FIO1](../../FIO/source/) 共用底层格式、基础器件和 CAM 读取，保留两个 source 目录的相对位置。

* [board.py](board.py) 定义器件、引脚、采购规格与放置。板框左上原点，向右、向下为正，尺寸 mm。图册和贴装表按各自注明的观察面与坐标基准。
* [sheets.py](sheets.py)、[routes.py](routes.py)、[legends.py](legends.py) 分别定义原理图、逐段布线和双面丝印。[contract.py](contract.py) 独立校验连接关系、按键和光耦极性。
* [v4.py](v4.py) 创建新输出，[run.py](run.py) 在独立会话运行[检查与同步](verify.js)。[cam.py](cam.py) 与 [panel.py](panel.py) 复读生产图形。[issue.py](issue.py) 出制板包、四页原理图和装配表。

## 重建原生工程

开发环境使用 Windows 版嘉立创 EDA 专业版 4.1.128 原生 CLI、eprj3-v2.2.11、easyeda-format、Node 及 Playwright Chromium。用环境变量 LCEDA_PRO_CLI、EPRJ3_ENGINE、EASYEDA_FORMAT 指向前三者。需要指定浏览器时用 PLAYWRIGHT_EXECUTABLE_PATH。外部程序与许可证不随工程分发。把 IO12_ROOT 指到新建空白目录，默认在仓库 build/io12。先用 CLI 的 doctor 核对目标版本和本机服务。每次使用新的字母数字编号和空白交付路径。以下编号演示本版流程。

~~~sh
python -B routes.py
python -B v4.py i106
python -B run.py i106 preview
python -B run.py i106 final
python -B run.py i106 export
python -B cam.py i106
python -B issue.py i106 --out ../../../build/IO12-i106
python -B issue.py --out ../../../build/IO12-i106
~~~

逐步检查结果。预览在同步前，只读取工程和对照网络。final 的组件移动和网络差异均为空，保存成功。export 再次打开已保存的工程，原生 ERC、DRC、飞线为零，工程摘要不变。输出仅含独立电路资料。重建的内部 ID 和 PDF 元数据可能变化，应比较实际图形、器件、位号和网络。禁止向正在编辑的工程目录发布。

## 重建装配、固件测试及影片

下列命令在完整仓库的工作副本根执行，会重新写入对应设计输出。先归档自己的修改及现场原始记录。独立工装包只支持前面的制板复查和随附离线查询。依赖 CadQuery、OCP、NumPy、trimesh、Shapely、Pillow、reportlab、PyMuPDF、ezdxf、OpenCV、FFmpeg、中文字体、Blender 5.0.1、pyelftools 与 Unicorn 等。固件回放使用只读 BIN 和配套 ELF，无需板卡或串口。

~~~sh
python -m engineering.io12_links
python -m engineering.io12_budget
python -m engineering.io12_test
python -m firmware.tests.io12
python -m engineering.io12_export
python -m engineering.io12_park
python -m engineering.io12_blender
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python blender/io12_scene.py -- make pictures
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python blender/io12_verify.py -- report render
python -m engineering.io12_movie encode
python -m engineering.io12_print
python -m engineering.io12_book
python -m engineering.io12_movie check
python -m engineering.io12_release
~~~

`engineering.io12_test` 和 `firmware.tests.io12` 默认重新计算再比较随附数据。确需更新基准的设计副本才加 `--write`。改线时还要更新 `a350/io12.py` 中的源表摘要并重新验证端点和错误案例。`io12_export` 会重新加载 STEP 和 DXF，对照尺寸、实体和装配干涉。`io12_park` 核四根预放线及三板的直线入座。`io12_verify` 在独立进程重开打包的场景，检查主要元件自定义字段、镜头、焊脚、板位、按键、指示和 1,400 帧状态。`io12_movie` 按相同画面复用静态帧，编码后逐帧比对并检查章节与字幕。

脚本生成的工作包写到 `build/release/IO12`。脚本在独立临时目录解压，确认 SHA-256、相对路径、脱机查询、错线、空表及畸形记录的处理。所有合成数据只保存在测试临时目录，不写入实际记录。

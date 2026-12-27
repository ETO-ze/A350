# S2 离线检查

在整个 S2 工程根目录执行，基础检查使用 Python 3.10 以上标准库，既不连接开发板也不改写工程。下列命令在其他系统可将 py -3 换为 python3。

~~~powershell
py -3 -B Checks/verify.py
py -3 -B Checks/check_motion.py
py -3 -B Checks/compare_routes.py --check
~~~

若目录相邻，还可传入自己的 S1 源文件或可信的公开工作台 CLI。

~~~powershell
py -3 -B Checks/compare_routes.py --before ../RoboBridge-G4-S1/pcb/PCB1.epcb2 --check
py -3 -B Checks/verify.py --cli ../EasyEDA-Workbench-CLI-0.1.0/source/cli.py
~~~

返回值 0 表示给定快照检查通过，1 表示发现差异，2 表示无法完成检查。不得用重新计算摘要代替复核。

## 检查内容

- 读取 PCB1 源文件并与 [锁定的摘要](PCB1.sha256) 和 [引脚预期](S2-pins.json) 核对。引脚预期继承 S1 的电路连接。将保存后的器件位置与 [放置表](../Assembly/Placement.csv) 核对，再检查两个装配面的贴装表和底层锡膏开口。
- 逐脚读取 IPC-D-356 的网络名、接触面和位置。1009 个器件焊盘仅在顶面，56 个仅在底面，另有 79 个镀孔或镀槽焊盘贯通。比较时只取器件引脚，排除过孔、基准点和独立测点。
- 复查 37 个接口和 4 个安装孔的标称装配约束、16 个轴接口的脚位和相对方位、定时器与使能信号。单独运行 check_motion.py --fault gap、--fault timer、--fault polarity 分别注入三种测试错误，预期均返回 1。
- 复核 Gerber 摘要、底面 56 个开口和名义面积计算。全铜层几何分析及原生 DRC 在生成时完成。运行本脚本不会重新铺铜或打开 EDA。详见 [制造检查](../Documents/Check-results.json) 及 [布局说明](../Documents/Layout.md)。
- [固件检查](../Documents/Monitor-tests.json) 是模拟外设输入的 CPU 测试。真实板仍须按 [首板记录](../Documents/First-Article.csv) 验收。

## 可交给 Agent 的只读任务

> 执行 Checks/verify.py 并读取返回的 JSON。对每项失败指出来源文件和位号，区分引脚、装配面、坐标、钢网与工艺问题。保留验证基准，修改前另建工程副本。

> 对照 Assembly/Back-Checklist.csv、CPL-Bottom.csv 和 Documents/Pads.csv，以 USB-C 朝上、背面朝向操作者的方向列出各组电阻。把两面的采购数量按物料编号合并。不得重复镜像机器坐标。

> 在 Compare.html 中定位 DO1_B 至 DO8_B 和四轴反馈，结合 Documents/Route-by-net.csv 和 Reference-plane.json 报告换层点、相邻参考平面和需实测的风险。不要用几何数据推断已通过 EMI 或阻抗认证。

[工作台许可](LICENSE-workbench.txt) · [GitHub 工作台与 CLI](https://github.com/ETO-ze/easyeda-design-workbench) · [Agent 接入](https://github.com/ETO-ze/easyeda-design-workbench/blob/main/references/agents-cli.md)

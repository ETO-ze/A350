# Blender 工程

[独立双仓控制盒](A350-Control.blend) 与 [接线底板版](A350-Patch.blend) 由 Blender 5.0.1 保存。打开工程直接播放 1–230 帧，可以看罩壳与视窗拆合。板侧元件、线束、端子与紧固件分组保留。两块板的 12 张铜箔、表面与高度贴图由制造数据生成并装入工程，文件不需要开启 Python 自动运行。独立版有 [加载验证](A350-Control-Checks.json)，托盘版也有 [加载验证](A350-Patch-Checks.json)。

场景采用公制，1 Blender 单位对应 100 mm。为保证一致性，机械加工按仓库 STEP、孔表和工艺要求，PCB 使用原生工程和独立 Gerber 文件。Blender 中的元件外观、毛坯圆角、端子结构、护套变形和扎带是示意。镜头只显示一段出箱线尾。端子排视图展示的是控制盒一侧，外侧留给装台后接线。

## 重建

从仓库根目录运行。主机 Python 准备实体、贴图和动作数据，Blender 内置解释器只读取准备好的数据。主机依赖与机械工程一致，另需 OpenCV、SciPy、ezdxf、trimesh、python-fcl 和板面构建依赖。

~~~sh
python -m engineering.console_build
python -m engineering.harness
python -m engineering.loom_cad
python -m engineering.rack
python -m engineering.pinlist
python -m blender.prepare console patch
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P blender/console_scene.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P blender/patch_scene.py
blender -b --factory-startup --disable-autoexec blender/A350-Control.blend --python-exit-code 1 -P blender/readback.py
blender -b --factory-startup --disable-autoexec blender/A350-Patch.blend --python-exit-code 1 -P blender/readback.py
~~~

构建脚本在后台创建新场景。只打包可在渲染命令尾部加 `-- pack`，草图渲染用 `-- proof`。正式渲染使用 Cycles，检测到兼容显卡时优先启用，保存时恢复 CPU，以便其他机器打开。修改 Gerber 后需先用 `python -m engineering.mask` 更新贴图。色样见 [finish.py](finish.py)。

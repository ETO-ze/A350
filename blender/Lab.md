# A350　写实主片

[播放主片](../simulation/A350-Lab.mp4) · [中文字幕](../simulation/A350-Lab.zh.srt) · [Blender 场景](A350-Lab.blend)

时长 68.76 秒，共 1,719 帧。画面 1080 × 1440，25 帧每秒。MP4 带 19 个章节、可切换的中文字幕和立体声合成音效。成片取自 Q26.1 的 S48 肩部助力配置。片中展示的是数字样机。

开头 8 秒由相机绕拍红金外壳、关节和线束。随后展示定位、夹起六槽盒、送达、归还夹爪、换双吸头、搬运试片和还具。场景为干燥的夜间工作间，使用 Cycles 材质、窗外灯光、金属反射、景深和对焦。后期轻微调整亮部、画面边缘和颗粒。电机与阀门音效根据程序运动量和事件合成。

## 对应姿态

视频从 0 秒起，Blender 从第 1 帧起。视频内 t 秒对应 `floor(25 × t) + 1` 帧。短片在切镜处有跳段，用 [镜头表](../simulation/data/Lab.csv) 中的 tick 回到 [100 Hz 运动记录](../simulation/data/cycle.csv)。[场景回读](../mechanical/Interface/Q26/Station/Lab.json) 比较模型与程序姿态，[成片回读](../mechanical/Interface/Q26/Station/LabMovie.json) 记录解码、字幕、章节和音频检查。

## 本机重渲

可用 Blender 5.0 直接打开场景，工程内含打包贴图。建议在完整项目的独立副本里重渲。命令行合成还需 ffmpeg、ffprobe、Python、NumPy、SciPy 和 OpenCV。PowerShell 里从项目根目录运行，按本机安装位置与可用空间选择路径。

```powershell
$blenderPath = (Get-Command blender).Source
$env:A350_FRAME_CACHE = 'D:\A350Frames'
& $blenderPath --background --factory-startup --disable-autoexec --python-exit-code 1 --python blender/night_render.py -- Beauty
if ($LASTEXITCODE -eq 0) { python -m engineering.night_movie Lab }
```

缓存按场景文件摘要区分。中断后再次执行渲染命令可补帧。影片写入 `simulation`，声音和编码中间文件在 `build/blender/Lab`。修改镜头需重新生成对应帧表。场景仅供展示，不能用画面推断实机承重、制动或锁止性能。

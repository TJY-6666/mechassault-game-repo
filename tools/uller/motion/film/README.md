# Uller 动作样片

[39.5 秒有声视频](../../../../art/Uller/Motion/Uller-Motion.mp4) · [行进截图](../../../../art/Uller/Motion/Uller-Motion.png) · [腾空截图](../../../../art/Uller/Motion/Airborne.png)

按 [motion.json](../../../../art/Uller/Motion/motion.json) 的播放顺序采样 LOD0。18 个动作组成 20 段。第二次起步与向前行走接重刹，便于对比正常收步。片长 1185 帧，30 fps。输出为 H.264 1280 × 720 视频和 48 kHz 立体声 AAC，附两张 1440 × 810 渲染静帧。

| 时间 | 镜头 |
| --- | --- |
| 0–5.4 秒 | 启动和待机，查看臂舱解锁、上身扫视 |
| 5.4–13.5 秒 | 膝踝与液压杆特写、前进、减速、后退 |
| 13.5–22.3 秒 | 俯视左右转身、背面观察侧移 |
| 22.3–27.1 秒 | 第二次加速、前进，25.8 秒开始重刹 |
| 27.1–32.1 秒 | 瞄准、左右臂舱机械后坐 |
| 32.1–35.8 秒 | 蓄力、腾空、34.3 秒双足着地 |
| 35.8–39.5 秒 | 受击回稳、关机 |

`playback.py` 在固定场地累积每段根骨的位移和朝向，检查相邻片段的所有骨骼并去掉重复接缝帧。足底网格的最低点决定何时抬腿及扬尘。`camera.py` 设置 12 个跟拍和特写机位。`render.py` 复用行走样片的 PBR 材质与 Kit Fox 测试场地，使用本目录的后处理着色器。

`foley.py` 根据肩部和胸舱的角速度、后腿液压行程及双脚实际触地的时刻合成机械声。脚步声的左右声像随镜头调整。后坐、受击、起跳与泄压的音效配合本批动作时序。所有声音、尘土、场景和机位仅用于展示，未添加武器与喷口定位信息。

## 重建

在仓库根目录执行。需要 Python 3.11、NumPy、SciPy、Pillow、ModernGL、glcontext、支持 EGL 的 OpenGL 4.3 驱动，以及带 libx264 和 AAC 编码器的 FFmpeg。支持 Mesa llvmpipe 软件渲染。

```sh
python tools/uller/motion/film/render.py
```

完整渲染会替换样片和两张静帧。只检查构图或试听音轨可用下列命令。临时文件默认在 `tmp/uller-motion-film`，可用 `--scratch` 改变目录。修改测试场地后需刷新该目录的 terrain.npy。

```sh
python tools/uller/motion/film/render.py --width 960 --test 126 180 235 461 784 834 1011 1039
python tools/uller/motion/film/render.py --audio-only
```

调整动作片段的时长、顺序或关键冲击时刻时，同步复查机位、音效时间和两张静帧的选帧。渲染时的 8 倍几何缩放用于匹配场地尺寸，不代表机体的官方高度。

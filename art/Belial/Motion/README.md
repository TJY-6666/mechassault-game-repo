# Belial · 骨骼和动作

[有声样片](Belial-Motion.mp4) · [Blender 工程](Belial-Motion.blend) · [液压特写](Hydraulics.png) · [空中收腿](Airborne.png) · [动作表](motion.json) · [四级检查](checks.json)

[动画 LOD0](Belial-Motion-LOD0.glb) · [LOD1](Belial-Motion-LOD1.glb) · [LOD2](Belial-Motion-LOD2.glb) · [LOD3](Belial-Motion-LOD3.glb) · [碰撞体](../GameReady/Collision/Belial-Collision.glb) · [高模拆件](../Mechanical/README.md)

![Belial 前进](Belial-Motion.png)

## 预览

从动作库选择 19 段动作之一，或连播整套。按空格暂停或播放，左右方向键逐帧，B 显示骨骼，R 复位。手机点左上角的「动作库」。在「膝缸」和「踝缸」视角切换左右腿，读数显示相对于静止姿势的销间距变化。

| 连播时间 | 观察重点 |
| --- | --- |
| 0–5.4 秒 | 启动和待机 |
| 5.4–10.9 秒 | 起步、前进和收步，观察足底着地与膝、踝两级缓冲 |
| 10.9–17.9 秒 | 退步、左右转身 |
| 17.9–22.3 秒 | 两侧横移换脚 |
| 22.3–27.1 秒 | 再次起步、行走和重刹 |
| 27.1–32.1 秒 | 转腰瞄准，双高斯在 31 秒附近同步后坐 |
| 32.1–36.8 秒 | 预压起跳、空中收腿和双脚着地 |
| 36.8–40.5 秒 | 受击回稳和关机 |

## 骨架与复检

- 62 个关节，所有几何用刚性权重。双腿的髋、膝、踝沿横向依次外移，步态求解保留外张量。两膝和两踝各有一套缸杆，分别从两端跟踪对侧销轴。
- Blender 4.5.3 复开 19 个动作和 1,215 帧连播，最大连播偏差 0.00000239，GLB 变换最大偏差 0.00000792。四个动画 GLB 均检查层级、动作、权重与内嵌 PBR 图像。
- 每级检查所有动作共 1,189 帧，检测每帧的 404 组部件，含两对活动炮管与炮座，未发现相交。调整膝、踝销与轴套并提高远景炮座的面数后复测。轴承配合面不计入这项检查。
- 膝销距为静止值的 94.34%–104.73%，踝销距为 95.42%–104.79%。最小套接量分别为静止销距的 7.27% 和 8.21%。平地支撑期最大水平滑移 0.00000031，足底贴合误差小于 0.000253，均以模型单位计算。斜坡另测。
- 双臂俯仰幅度各为 9.216°。后坐动作以 0 起算，第 20 帧两臂同时闪光，第 21 帧炮管沿轴后退至 0.013 模型单位，第 29 帧回到静止位。起跳、腾空和落地分别为 30、66 和 45 帧。中央亮焰参考第五关，喷口数待核。网页与样片包含闪光和喷流，GLB 保留刚体运动和挂点。
- 样片为 1280 × 720、30 fps、48 kHz 双声道，音轨仅重排已有 Uller 样片中的机械声。逐帧解码画面与音轨，核查冲击与触地时刻。

## 复现

在仓库根目录运行。build、reopen、clearance 使用 bpy 4.5.3。verify 使用 NumPy、SciPy。样片使用 ModernGL、EGL、glcontext、Pillow、FFmpeg。网页测试需 Playwright 和 Chromium。

```bash
export MECH_ASSET=Belial
python tools/owens/motion/library.py
python tools/owens/motion/build.py
python tools/owens/motion/verify.py
python tools/owens/motion/reopen.py
python tools/owens/motion/clearance.py
node tools/mech-motion/validate.mjs Belial 62 12
python tools/owens/motion/film.py
node art/Belial/Motion/viewer.mjs
node art/Belial/Motion/viewer.mjs --offline
python tools/mech-motion/pack.py Belial
```

将 tmp/belial-motion/ 中的 index.html 和 motion-*.bin 部署到 /belial/motion/，运行 `python tools/mech-motion/webcheck.py Belial http://127.0.0.1:3000/belial/motion/`。离线版 Inspect.html 由上述命令生成并放进 tmp/Belial-Motion.zip，解压后可在包内用 `sha256sum -c SHA256SUMS` 核对。

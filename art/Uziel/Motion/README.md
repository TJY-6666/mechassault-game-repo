# Uziel · 骨骼和动作

[有声样片](Uziel-Motion.mp4) · [Blender 工程](Uziel-Motion.blend) · [液压特写](Hydraulics.png) · [空中收腿](Airborne.png) · [动作表](motion.json) · [四级检查](checks.json)

[动画 LOD0](Uziel-Motion-LOD0.glb) · [LOD1](Uziel-Motion-LOD1.glb) · [LOD2](Uziel-Motion-LOD2.glb) · [LOD3](Uziel-Motion-LOD3.glb) · [碰撞体](../GameReady/Collision/Uziel-Collision.glb) · [高模拆件](../Mechanical/README.md)

![Uziel 前进](Uziel-Motion.png)

## 预览

从动作库选择 19 段动作之一，或连播整套。按空格暂停或播放，左右方向键逐帧，B 显示骨骼，R 复位。手机点左上角的「动作库」。在「膝缸」和「踝缸」视角切换左右腿，读数显示相对于静止姿势的销间距变化。

| 连播时间 | 观察重点 |
| --- | --- |
| 0–5.4 秒 | 启动和待机 |
| 5.4–10.9 秒 | 起步、前进和收步，观察足底着地与膝、踝两级缓冲 |
| 10.9–17.9 秒 | 退步、左右转身 |
| 17.9–22.3 秒 | 两侧横移换脚 |
| 22.3–27.1 秒 | 再次起步、行走和重刹 |
| 27.1–32.1 秒 | 转腰瞄准，两臂共同蓄力，在 31 秒附近释放 |
| 32.1–36.83 秒 | 预压起跳、空中收腿和双脚着地 |
| 36.83–40.53 秒 | 受击回稳和关机 |

## 骨架与复检

- 58 个关节，所有几何用刚性权重。双腿的髋、膝、踝沿横向依次外移，步态求解保留外张量。两膝和两踝各有一套缸杆，分别从两端跟踪对侧销轴。
- Blender 4.5.3 复开 19 个动作和 1,216 帧连播，最大连播偏差 0.00000258，GLB 变换最大偏差 0.00000354。四个动画 GLB 均检查层级、动作、权重与内嵌 PBR 图像。
- 每级检查所有动作共 1,190 帧，检测每帧的 296 组非承接部件，未发现相交。初检脚背与胫甲接触液压件，移动上下销并更改缸杆长度后复测通过。轴承配合面不计入这项检查。
- 膝销距为静止值的 96.04%–104.05%，踝销距为 91.49%–107.11%。最小套接量分别为静止销距的 7.95% 和 5.89%。平地支撑期最大水平滑移 0.00000031，足底贴合误差小于 0.000052，均以模型单位计算。斜坡另测。
- 两臂响应峰值各约 9.81°。起跳、腾空和落地分别为 30、67 和 45 帧。网页与样片按炮口和喷口位置显示蓝白蓄能与跳喷，GLB 只存运动与挂点。下喷口按第四关机背蓝光补绘，具体布局待核。
- 样片为 1280 × 720、30 fps、48 kHz 双声道，音轨仅重排已有 Uller 样片中的机械声。逐帧解码画面与音轨，核查冲击与触地时刻。

## 复现

在仓库根目录运行。build、reopen、clearance 使用 bpy 4.5.3。verify 使用 NumPy、SciPy。样片使用 ModernGL、EGL、glcontext、Pillow、FFmpeg。网页测试需 Playwright 和 Chromium。

```bash
export MECH_ASSET=Uziel
python tools/owens/motion/library.py
python tools/owens/motion/build.py
python tools/owens/motion/verify.py
python tools/owens/motion/reopen.py
python tools/owens/motion/clearance.py
node tools/mech-motion/validate.mjs Uziel 58 12
python tools/owens/motion/film.py
node art/Uziel/Motion/viewer.mjs
node art/Uziel/Motion/viewer.mjs --offline
python tools/mech-motion/pack.py Uziel
```

将 tmp/uziel-motion/ 中的 index.html 和 motion-*.bin 部署到 /uziel/motion/，运行 `python tools/mech-motion/webcheck.py Uziel http://127.0.0.1:3000/uziel/motion/`。离线版 Inspect.html 由上述命令生成并放进 tmp/Uziel-Motion.zip，解压后可在包内用 `sha256sum -c SHA256SUMS` 核对。

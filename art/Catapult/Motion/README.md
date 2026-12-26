# Catapult · 骨骼和动作

[起跳与喷口](Airborne.png) · [运动中射线检查](paths.json) · [有声样片](Catapult-Motion.mp4) · [Blender 工程](Catapult-Motion.blend) · [膝部液压](Hydraulics.png) · [动作表](motion.json) · [导出检查](checks.json)

[动画 LOD0](Catapult-Motion-LOD0.glb) · [LOD1](Catapult-Motion-LOD1.glb) · [LOD2](Catapult-Motion-LOD2.glb) · [LOD3](Catapult-Motion-LOD3.glb) · [碰撞体](../GameReady/Collision/Catapult-Collision.glb)

![Catapult 迈步](Catapult-Motion.png)

## 预览

从动作库选择 19 个动作或连播整套。按空格播放或暂停，左右方向键逐帧，B 显示骨骼，R 复位。手机点左上角的「动作库」。液压视角可切换左右腿，读数为销间距相对于静止位置的变化。跳喷方向依据后部两只斜喷口设定，喷焰随骨盆转动。

| 连播时间 | 观察重点 |
| --- | --- |
| 0–5.4 秒 | 启动、待机、髋部承重 |
| 5.4–10.9 秒 | 加速、前进、收步与膝杆伸缩 |
| 10.9–17.9 秒 | 后退、左右转向 |
| 17.9–22.3 秒 | 侧移时交替换脚 |
| 22.3–27.1 秒 | 起步、行走与重刹 |
| 27.1–32.1 秒 | 躯干转向，两侧高位弹舱依次抬升 |
| 32.1–33.1 秒 | 屈膝蓄力和离地 |
| 33.1–35.27 秒 | 双膝收腿，后喷口持续跟随骨盆 |
| 35.27–36.77 秒 | 足底着地、膝部液压杆压缩和回弹 |
| 36.77–40.47 秒 | 受击、回稳与关机 |

## 骨架与复检

- 78 个关节，包括根节点、39 个刚性件、4 个管口、32 个弹舱孔和 2 个跳喷标记。逐姿态比对挂点与所属部件变换后的标记中心，最大坐标分量偏差为 0.0000000151 模型单位。弯曲由关节实现，装甲表面使用单一刚性权重。步幅 0.258 模型单位。两条腿的液压缸和杆从各自的销轴追踪对端。缸筒、活塞杆分别为静止销距的 60% 和 56%。为使活塞骨骼的旋转矩阵满足正交误差限制，将显示长度从销距的 70% 调为 67%，保留销轴与实际行程。
- 两侧支架和机首四管跟随机身，弹舱独立俯仰，限制在 −12° 至 +4°。Recoil 从第 0 帧起计，右舱第 12 帧、左舱第 29 帧达到峰值。此处演示机构响应，实际发射次序待核。
- 瞄准时髋部先分担 40% 的偏航，然后将上身相对髋部的转动控制在剩余需求的 94%。受击时减小扭转，避免机首下沿扫过前裙甲。利用减面后、轴件合并前的网格[逐姿态检查前后裙甲](waist.json)，排除转盘本身，机身和后部机匣未碰到骨盆。实测相对偏航角为 -9.38° 至 9.75°，原版转向极限待核。
- 逐姿态从 36 个开口沿各自的局部前轴检查另外 23 个部件组。四档合计 3,934,656 次射线与部件配对，先排除包围盒外的组合，其余检查网格表面，未发现遮挡。开口自身深度见[静态测量](../GameReady/README.md)。
- Blender 4.5.3 复开 19 个动作、1,214 帧连播，连播最大偏差约 0.000001702，动画 GLB 与工程最大偏差约 0.000003806。逐级检查动画 GLB 的骨架、权重、挂点、动作和内嵌 PBR 贴图。
- 每级复测 1,188 个采样姿态，每帧检测 251 对部件。排除直接父子轴承面与同一套液压机构内部的套接，未发现其他相交。膝销距为静止值的 91.62%–102.68%，最小套接量为静止销距的 13.32%。
- 足掌从脚跟滚到脚趾时，近景首次贴地误差达 0.00000936。将足底滚动角的分段从 2,050 增至 16,400，近景误差降至 0.000001272。平地支撑期水平滑移最大 0.000000258，足底贴合误差最大 0.000147003，均为模型单位。未验证引擎斜坡与地形自适应。
- 样片 1280 × 720、30 fps、48 kHz 双声道。复用 Uller 的机械音效，仅调整腾空段时长，保留落地冲击与脚掌触地的同步。封装时完整解码音视频并逐文件核对 ZIP。

## 复现

在仓库根目录运行。build、reopen、clearance 使用 bpy 4.5.3。verify 使用 NumPy、SciPy。样片使用 ModernGL、EGL、glcontext、Pillow、FFmpeg。网页测试需 Playwright 和 Chromium。

```bash
export MECH_ASSET=Catapult
python tools/owens/motion/library.py
python tools/owens/motion/build.py
python tools/owens/motion/verify.py
python tools/owens/motion/reopen.py
python tools/catapult/check_paths.py
python tools/catapult/check_waist.py
python tools/owens/motion/clearance.py
node tools/mech-motion/validate.mjs Catapult 78 38
python tools/owens/motion/film.py
node art/Catapult/Motion/viewer.mjs
node art/Catapult/Motion/viewer.mjs --offline
python tools/mech-motion/pack.py Catapult
```

将 tmp/catapult-motion/ 中的 index.html 和 motion-*.bin 部署到 /catapult/motion/，运行 `python tools/mech-motion/webcheck.py Catapult http://127.0.0.1:3000/catapult/motion/`。离线版 Inspect.html 由上述命令生成并放进 tmp/Catapult-Motion.zip，解压后可在包内用 `sha256sum -c SHA256SUMS` 核对。

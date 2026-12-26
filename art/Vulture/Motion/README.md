# Vulture · 骨骼和动作

[有声样片](Vulture-Motion.mp4) · [Blender 工程](Vulture-Motion.blend) · [膝部液压](Hydraulics.png) · [动作表](motion.json) · [导出检查](checks.json)

[动画 LOD0](Vulture-Motion-LOD0.glb) · [LOD1](Vulture-Motion-LOD1.glb) · [LOD2](Vulture-Motion-LOD2.glb) · [LOD3](Vulture-Motion-LOD3.glb) · [碰撞体](../GameReady/Collision/Vulture-Collision.glb)

![Vulture 迈步](Vulture-Motion.png)

## 预览

从动作库选择 16 个动作或连播整套。按空格播放或暂停，左右方向键逐帧，B 显示骨骼，R 复位。手机点左上角的「动作库」。液压视角可切换左右腿，读数为销间距相对于静止位置的变化。[攻略图卡](../Research/README.md)未列跳喷，动作库只做地面动作。

| 连播时间 | 观察重点 |
| --- | --- |
| 0–5.4 秒 | 启动、待机、髋部承重 |
| 5.4–10.9 秒 | 加速、前进、收步与膝杆伸缩 |
| 10.9–17.9 秒 | 后退、左右转向 |
| 17.9–22.3 秒 | 侧移时交替换脚 |
| 22.3–27.1 秒 | 起步、行走与重刹 |
| 27.1–32.1 秒 | 躯干转向，双臂依次抬起，肩部导弹架跟随上身 |
| 32.1–35.8 秒 | 受击、回稳与关机 |

## 骨架与复检

- 70 个关节，包括根节点、40 个刚性件和 29 个开口挂点。逐姿态比对挂点与所属部件变换后的开口中心，最大坐标分量偏差小于 0.00000001 模型单位。弯曲由关节实现，装甲表面使用单一刚性权重。步幅 0.304 模型单位。两条腿的液压缸和杆从各自的销轴追踪对端。
- 左右肩架固定在机身。最初大幅摆臂时炮座顶到肩架，随后把肩轴俯仰限制在 ±1°，由下方炮座完成其余动作。Recoil 的帧号从 0 开始，右臂在第 12 帧、左臂在第 29 帧达到约 5.434° 的响应峰值。此处演示机构响应，未指派武器或实际发射顺序。
- Blender 4.5.3 复开 16 个动作、1,074 帧连播，最大连播偏差约 0.00000174，GLB 变换最大偏差约 0.00000324。逐级检查动画 GLB 的骨架、权重、挂点、动作和内嵌 PBR 贴图。
- 每级复测 1,045 个采样姿态，每帧检测 274 对部件。排除直接父子轴承面与同一套液压机构内部的套接，未发现其他相交。膝销距为静止值的 86.75%–109.73%，最小套接量为静止销距的 6.27%。
- 平地支撑期水平滑移最大 0.000000328，足底贴合误差最大 0.000402510，均为模型单位。未验证引擎斜坡与地形自适应。
- 样片 1280 × 720、30 fps、48 kHz 双声道。使用已有 Owens 的地面机械音效，应用前校验连播顺序、帧数与帧率。封装时完整解码音视频并逐文件核对 ZIP。

## 复现

在仓库根目录运行。build、reopen、clearance 使用 bpy 4.5.3。verify 使用 NumPy、SciPy。样片使用 ModernGL、EGL、glcontext、Pillow、FFmpeg。网页测试需 Playwright 和 Chromium。

```bash
export MECH_ASSET=Vulture
python tools/owens/motion/library.py
python tools/owens/motion/build.py
python tools/owens/motion/verify.py
python tools/owens/motion/reopen.py
python tools/owens/motion/clearance.py
node tools/mech-motion/validate.mjs Vulture 70 29
python tools/owens/motion/film.py
node art/Vulture/Motion/viewer.mjs
node art/Vulture/Motion/viewer.mjs --offline
python tools/mech-motion/pack.py Vulture
```

将 tmp/vulture-motion/ 中的 index.html 和 motion-*.bin 部署到 /vulture/motion/，运行 `python tools/mech-motion/webcheck.py Vulture http://127.0.0.1:3000/vulture/motion/`。离线版 Inspect.html 由上述命令生成并放进 tmp/Vulture-Motion.zip，解压后可在包内用 `sha256sum -c SHA256SUMS` 核对。

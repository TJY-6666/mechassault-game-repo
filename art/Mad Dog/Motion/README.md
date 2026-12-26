# Mad Dog · 骨骼和动作

[有声样片](Mad%20Dog-Motion.mp4) · [Blender 工程](Mad%20Dog-Motion.blend) · [膝部液压](Hydraulics.png) · [动作表](motion.json) · [导出检查](checks.json)

[动画 LOD0](Mad%20Dog-Motion-LOD0.glb) · [LOD1](Mad%20Dog-Motion-LOD1.glb) · [LOD2](Mad%20Dog-Motion-LOD2.glb) · [LOD3](Mad%20Dog-Motion-LOD3.glb) · [碰撞体](../GameReady/Collision/Mad%20Dog-Collision.glb)

![Mad Dog 迈步](Mad%20Dog-Motion.png)

## 预览

从动作库选择 16 个动作或连播整套。按空格播放或暂停，左右方向键逐帧，B 显示骨骼，R 复位。手机点左上角的「动作库」。液压视角可切换左右腿，读数为销间距相对于静止位置的变化。[攻略图卡](../Research/README.md)未列跳喷，动作库只做地面动作。

| 连播时间 | 观察重点 |
| --- | --- |
| 0–5.4 秒 | 启动、待机、髋部承重 |
| 5.4–10.9 秒 | 加速、前进、收步与膝杆伸缩 |
| 10.9–17.9 秒 | 后退、左右转向 |
| 17.9–22.3 秒 | 侧移时交替换脚 |
| 22.3–27.1 秒 | 起步、行走与重刹 |
| 27.1–32.1 秒 | 躯干转向，双臂依次抬起，肩架跟随上身 |
| 32.1–35.8 秒 | 受击、回稳与关机 |

## 骨架与复检

- 46 个关节，包括根节点、38 个刚性件、3 个管口和 4 个封盖标记。逐姿态比对挂点与所属部件变换后的标记中心，最大坐标分量偏差为 0.0000000104 模型单位。弯曲由关节实现，装甲表面使用单一刚性权重。步幅 0.328 模型单位。两条腿的液压缸和杆从各自的销轴追踪对端。初版活塞骨骼矩阵超出正交误差限值，把显示长度从销距的 56% 改为 70%，保持销轴、目标与杆长不变。
- 左右肩架固定在机身。肩轴俯仰限制在 ±1°，由臂座完成其余动作。Recoil 帧号从 0 开始，右臂第 12 帧、左臂第 24 帧达到峰值，臂管跟随各自的臂座。此处演示机构响应，未指派武器或实际发射顺序。
- Blender 4.5.3 复开 16 个动作、1,074 帧连播，连播最大偏差约 0.00000215，动画 GLB 与工程最大偏差约 0.00000497。逐级检查动画 GLB 的骨架、权重、挂点、动作和内嵌 PBR 贴图。
- 每级复测 1,045 个采样姿态，每帧检测 229 对部件。排除直接父子轴承面与同一套液压机构内部的套接，未发现其他相交。膝销距为静止值的 85.38%–106.89%，最小套接量为静止销距的 9.11%。
- 平地支撑期水平滑移最大 0.000000229，足底贴合误差最大 0.000051840，均为模型单位。未验证引擎斜坡与地形自适应。
- 样片 1280 × 720、30 fps、48 kHz 双声道。使用已有 Owens 的地面机械音效，校验连播时长后将第二次机构音效提前 5 帧，导出后检查第 10、22 帧两个起音。封装时完整解码音视频并逐文件核对 ZIP。

## 复现

在仓库根目录运行。build、reopen、clearance 使用 bpy 4.5.3。verify 使用 NumPy、SciPy。样片使用 ModernGL、EGL、glcontext、Pillow、FFmpeg。网页测试需 Playwright 和 Chromium。

```bash
export MECH_ASSET="Mad Dog"
python tools/owens/motion/library.py
python tools/owens/motion/build.py
python tools/owens/motion/verify.py
python tools/owens/motion/reopen.py
python tools/owens/motion/clearance.py
node tools/mech-motion/validate.mjs "Mad Dog" 46 7
python tools/owens/motion/film.py
node art/"Mad Dog"/Motion/viewer.mjs
node art/"Mad Dog"/Motion/viewer.mjs --offline
python tools/mech-motion/pack.py "Mad Dog"
```

将 tmp/mad-dog-motion/ 中的 index.html 和 motion-*.bin 部署到 /mad-dog/motion/，运行 `python tools/mech-motion/webcheck.py "Mad Dog" http://127.0.0.1:3000/mad-dog/motion/`。离线版 Inspect.html 由上述命令生成并放进 tmp/Mad Dog-Motion.zip，解压后可在包内用 `sha256sum -c SHA256SUMS` 核对。

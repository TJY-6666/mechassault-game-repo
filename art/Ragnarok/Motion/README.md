# Ragnarok · 骨骼和动作

[运动中射线检查](paths.json) · [有声样片](Ragnarok-Motion.mp4) · [Blender 工程](Ragnarok-Motion.blend) · [膝部液压](Hydraulics.png) · [动作表](motion.json) · [导出检查](checks.json)

[动画 LOD0](Ragnarok-Motion-LOD0.glb) · [LOD1](Ragnarok-Motion-LOD1.glb) · [LOD2](Ragnarok-Motion-LOD2.glb) · [LOD3](Ragnarok-Motion-LOD3.glb) · [碰撞体](../GameReady/Collision/Ragnarok-Collision.glb)

![Ragnarok 迈步](Ragnarok-Motion.png)

## 预览

从动作库选择 16 个动作或连播整套。按空格播放或暂停，左右方向键逐帧，B 显示骨骼，R 复位。手机点左上角的「动作库」。液压视角可切换左右腿，读数为销间距相对于静止位置的变化。本机按图卡只编排地面动作。

| 连播时间 | 观察重点 |
| --- | --- |
| 0–5.4 秒 | 启动、待机、髋部承重 |
| 5.4–10.9 秒 | 加速、前进、收步与膝杆伸缩 |
| 10.9–17.9 秒 | 后退、左右转向 |
| 17.9–22.3 秒 | 侧移时交替换脚 |
| 22.3–27.1 秒 | 起步、行走与重刹 |
| 27.1–32.1 秒 | 躯干转向，右臂、右肩炮与左臂依次抬升 |
| 32.1–35.8 秒 | 受击、回稳与关机 |

## 骨架与复检

- 46 个关节，包括根节点、40 个刚性件、4 个前臂管口和 1 个右肩管口。逐姿态比对挂点与所属部件变换后的标记中心，最大坐标分量偏差为 0.0000000048 模型单位。弯曲由关节实现，装甲表面使用单一刚性权重。步幅 0.183 模型单位。两条腿的液压缸和杆从各自的销轴追踪对端。为避免 Blender 中活塞骨与父骨近乎反向时的浮点误差，活塞在工程中以局部负 Y 轴追踪，导出时对静止和动作矩阵应用相同的半转，恢复正 Y 轴指向对端。缸筒、活塞杆分别为静止销距的 58% 和 57%。
- 以第 0 帧为起点，Recoil 动作的右前臂、肩炮和左前臂分别在第 14、23、32 帧达到峰值。这段演示只验证连杆响应。原版发射顺序待核实。
- 利用减面后、轴件合并前的网格[逐姿态检查前后裙甲](waist.json)，排除转盘本身，机身和后部机匣未碰到骨盆。实测相对偏航角为 -25.98° 至 27.00°，原版转向极限待核。
- 逐姿态从 5 个开口沿各自的局部前轴（包括上仰的右肩炮）检查另外 23 个部件组。四档合计 480,700 次射线与部件配对，先排除包围盒外的组合，其余检查网格表面，未发现遮挡。开口自身深度见[静态测量](../GameReady/README.md)。
- Blender 4.5.3 复开 16 个动作、1,074 帧连播，连播最大偏差约 0.000001572，动画 GLB 与工程最大偏差约 0.000001838。逐级检查动画 GLB 的骨架、权重、挂点、动作和内嵌 PBR 贴图。
- 每级复测 1,045 个采样姿态，每帧检测 251 对部件。排除直接父子轴承面与同一套液压机构内部的套接，未发现其他相交。膝销距为静止值的 88.43%–110.44%，最小套接量为静止销距的 4.56%。
- 按 16,400 段采样足底滚动角，近景贴地误差为 0.000000148。平地支撑期水平滑移最大 0.000000157，足底贴合误差最大 0.000130354，均为模型单位。未验证引擎斜坡与地形自适应。
- 样片 1280 × 720、30 fps、48 kHz 双声道。沿用 Owens 的地面机械音效，校验双臂动作第 10 帧和第 27 帧的冲击声。封装时完整解码音视频并逐文件核对 ZIP。

## 复现

在仓库根目录运行。build、reopen、clearance 使用 bpy 4.5.3。verify 使用 NumPy、SciPy。样片使用 ModernGL、EGL、glcontext、Pillow、FFmpeg。网页测试需 Playwright 和 Chromium。

```bash
export MECH_ASSET='Ragnarok'
python tools/owens/motion/library.py
python tools/owens/motion/build.py
python tools/owens/motion/verify.py
python tools/owens/motion/reopen.py
python tools/catapult/check_paths.py
python tools/catapult/check_waist.py
python tools/owens/motion/clearance.py
node tools/mech-motion/validate.mjs 'Ragnarok' 46 5
python tools/owens/motion/film.py
node art/'Ragnarok'/Motion/viewer.mjs
node art/'Ragnarok'/Motion/viewer.mjs --offline
python tools/mech-motion/pack.py 'Ragnarok'
```

将 tmp/ragnarok-motion/ 中的 index.html 和 motion-*.bin 部署到 /ragnarok/motion/，运行 `python tools/mech-motion/webcheck.py 'Ragnarok' http://127.0.0.1:3000/ragnarok/motion/`。离线版 Inspect.html 由上述命令生成并放进 tmp/Ragnarok-Motion.zip，解压后可在包内用 `sha256sum -c SHA256SUMS` 核对。

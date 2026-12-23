# Uller 机械动作库

[39.5 秒有声样片](Uller-Motion.mp4) · [Blender 工程](Uller-Motion.blend) · [行进](Uller-Motion.png) · [腾空](Airborne.png) · [动作时序](motion.json)

[LOD0](Uller-Motion-LOD0.glb) · [LOD1](Uller-Motion-LOD1.glb) · [LOD2](Uller-Motion-LOD2.glb) · [LOD3](Uller-Motion-LOD3.glb)

从[已通过的机械绑定](../Rig/README.md)另存制作。四级模型使用同一套 18 个独立动作，原来的[双步循环和原地行走](../Walk/README.md)单独保留。平地预览使用模型坐标，未换算官方速度。动作幅度与时序依据关节几何设定。

## 直接检查

预览默认连播。选择单个动作后循环查看，选择「全套连播」返回完整时间线。手机点「动作库」打开列表。拖动旋转，滚轮或双指缩放。空格暂停，左右箭头逐帧，B 开关骨架，R 复位。臂部和腿部液压可选左右两侧，百分比表示销轴间距相对启动首帧的变化。样片含音效、切镜与扬尘，实时预览便于逐帧检查。

| 连播时间 | 动作 | 观察要点 |
| --- | --- | --- |
| 0–5.4 秒 | Startup、Idle | 悬挂起压、双肩依次解锁、躯干扫视 |
| 5.4–10.9 秒 | Accelerate、Walk Forward、Decelerate | 右脚先承重，左脚迈出，匹配原循环后用两步收稳 |
| 10.9–13.5 秒 | Walk Backward | 两次向后换脚，位移 −0.105 |
| 13.5–17.9 秒 | Turn Left、Turn Right | 双脚交替抬起，两段各转 24°，落地脚保持原位 |
| 17.9–22.3 秒 | Strafe Left、Strafe Right | 各移 0.084，双脚间距最大时骨盆向中间回收 |
| 22.3–27.1 秒 | Accelerate、Walk Forward、Heavy Stop | 复用起步和前进，25.8 秒切入单步重刹，观察机身前倾与回弹 |
| 27.1–32.1 秒 | Aim、Recoil | 腰部独立瞄准，四个活动口机械后坐，观察上臂缓冲 |
| 32.1–35.8 秒 | Jump Takeoff、Airborne、Heavy Landing | 下压、起跳、收腿和伸腿，34.3 秒双足触地，液压悬挂压缩回稳 |
| 35.8–39.5 秒 | Hit Reaction、Shutdown | 受击偏转、回稳，最后正常关机 |

**边界**　受击和关机各自独立。摧毁、装甲脱落与反应堆特效尚未制作。四个口的行程用于验证机械结构，未指派 Laser、Crossbow、跳喷或 AMS 的出口。详见[两本书的记录与差异](../../../docs/ULLER_EVIDENCE.md)。坡面、台阶、伤害和控制器留到后续接入时验证。

## 文件与接续

- Blender 4.5.3 中默认动作 `Uller Motion Review` 含 1,185 个播放帧，帧率 30 fps。时间线标记标出每段起点。动作编辑器可改选单段，查看单段时用普通视口并将播放范围设为第 1 帧到该段的 frames 值。相机按整套连播移动。行走工程保留带原地版本的独立动作。
- GLB 各自包含 18 段，无需再下载贴图。每段保存末尾接缝样本，时长为 frames / 30 秒。拼接时跳过重复端点，按 [motion.json](motion.json) 的 from、to 对齐。连续前进可重复 Walk Forward。在 idle 状态可切换瞄准、转身、后退和侧移。单独重播一次性动作会返回起始姿态。
- glTF 中 +Z 向前，+X 为驾驶员左侧，+Y 向上。上一段的根节点末帧矩阵乘以其首帧逆矩阵，得到需要累积的刚体变换。须保留旋转中心。仅相加位移会导致转身后脚底滑动。后腿支柱在 Blender 中仍有跟踪约束，GLB 使用烘焙结果。
- 母版与用户已通过的 LOD、绑定均保持原样。脚底按照近景鞋底轮廓求解。侧移、转身由世界空间落脚点反求髋、膝与踝角。普通收步和重刹共享入步姿势和初速，分别使用两步和一步制动。

## 校验记录

- 重新读取 18 段共 1,098 个采样姿态，逐帧复算根位移、落脚、循环、销轴、后坐及各级蒙皮。全掌支撑阶段最大滑移为 1.88 × 10⁻⁷ 模型单位。四级接地高度最大绝对误差分别约为机身高度的 0.00010%、0.035%、0.041% 和 0.094%。远景鞋底经过减面，可有微小间隙或穿地。
- 重新打开 Blender 工程，单段矩阵与连续播放矩阵最大分量误差低于 0.000002。按绑定工程的装配面规则检查 LOD0 的 37 个主要部件。修正起步、侧移与空中收腿后，各采样点均保留销轴接合与缸杆套接，未发现额外外壳交叠。检查只覆盖这些姿态。
- Khronos glTF Validator 检查四个 GLB，均为零错误、零警告。原有 Walk 工程的脚本重新导出后，四个 GLB 与原文件逐字节相同。

## 本地预览与重建

从仓库根目录运行。浏览器打开 3000 端口首页。单文件离线版本使用 `npm run motion -- --offline` 生成 Inspect.html，内含模型与交互界面。视频单独打开。

```sh
npm run motion
python3 -m http.server 3000 --bind 0.0.0.0 --directory tmp/uller-motion
```

修改[动作曲线](../../../tools/uller/motion/sequence.py)或时序后可重建。第一条会覆盖 Motion 工程和四个 GLB，手动编辑先另存。后两条只做复核。视频按[样片制作说明](../../../tools/uller/motion/film/README.md)在模型验证后重建，最后重新打包预览。

```sh
blender -b --factory-startup --python-exit-code 1 -P tools/uller/motion/build_library.py
blender -b --factory-startup --python-exit-code 1 -P tools/uller/motion/check.py
npm test
```

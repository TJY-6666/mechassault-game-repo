# Cougar · 骨骼和动作

[有声样片](Cougar-Motion.mp4) · [Blender 4.5.3 工程](Cougar-Motion.blend) · [液压特写](Hydraulics.png) · [空中收腿](Airborne.png) · [动作表](motion.json) · [四级检查](checks.json)

[动画 LOD0](Cougar-Motion-LOD0.glb) · [LOD1](Cougar-Motion-LOD1.glb) · [LOD2](Cougar-Motion-LOD2.glb) · [LOD3](Cougar-Motion-LOD3.glb) · [碰撞体](../GameReady/Collision/Cougar-Collision.glb) · [高模拆件](../Mechanical/README.md)

![Cougar 前进](Cougar-Motion.png)

## 看动作

网页提供 19 段独立动作，可连播或单独循环。手机点左上角的「动作库」。空格暂停或播放，方向键逐帧，B 显示骨骼，R 复位。「腿部液压」可切换左右腿。选「背面」和「空中收腿」可观察喷跳。

| 连播时间 | 观察重点 |
| --- | --- |
| 0–5.4 秒 | 启动，肘和腕逐段抬升，待机时腰转扫视 |
| 5.4–10.9 秒 | 重心先移进支撑腿，再加速、前进和减速收步。观察足底滚动与膝后连杆 |
| 10.9–13.5 秒 | 退步，检查后脚先落地 |
| 13.5–17.9 秒 | 左右转身各 24°，脚落地后支撑转动 |
| 17.9–22.3 秒 | 从机背观察左右侧移 |
| 22.3–27.1 秒 | 再次加速和重刹，躯干前倾回稳 |
| 27.1–32.1 秒 | 转腰瞄准、机械后坐，肩肘腕分担俯仰和回弹 |
| 32.1–35.5 秒 | 蓄力起跳、空中收腿，观察中央亮焰、两侧斜流和尾流衰减 |
| 35.5–37 秒 | 双脚触地，后折腿压缩后回弹 |
| 37–40.7 秒 | 受击回稳，卸压停机 |

原地行走供控制器使用，单独选择。其余 18 段组成 30 fps、1,221 帧的连播，包含重复的起步和前进。喷跳依据[攻略配装和第一关录像](../Research/README.md)。起跳 30 帧，空中 72 帧，落地 45 帧，根骨上升 0.335 个模型单位。亮焰与斜流仅在网页和样片中呈现，GLB 导出动作和喷口轴心。喷流位置、动作曲线和亮度是对照参考画面制作的近似值。后坐段只展示机构响应。两肩八孔和两臂四个短管未指定武器。样片使用仓库内 Uller 样片的既有机械声，单独调节腾空段时长，使落地声对齐双足接地。

## 复核结果

- 四级 GLB 各一套刚性蒙皮、55 个关节，含根骨、41 件机械结构和 13 个几何挂点。机械件逐顶点单骨权重。编辑工程保留双足 IK、膝极向控制与两对缸杆互指约束。逐级核对贴图字节、几何、绑定矩阵和动作轨道。前进双步循环沿根骨前移 0.321。
- 各级逐段检查 1,195 个含首尾的姿态。同时检查 Blender 连播与 GLB，最大蒙皮矩阵元素差小于 0.000002。四级各识别 21 次足部接地，包含第 1,065 帧双足同时触地。帧号从零起算。
- LOD0 足底高度最大误差小于 0.000002 模型单位，LOD3 小于 0.000639。排除原地走和脚掌滚动后，平放支撑时相邻帧位移小于 0.00000025。两端销距为静止值的 99.08% 至 102.52%，缸杆保持套接。
- 逐级检查 251 对非直接连接的活动件，未发现相交。直接连接的切面和缸杆互套不参与此项。范围限于本次动作和平地支撑，未测试引擎内坡地、战斗伤害和碰撞响应。

## 复现

在仓库根目录运行。build、reopen、clearance 使用 bpy 4.5.3。verify 使用 NumPy、SciPy。样片使用 ModernGL、EGL、glcontext、Pillow、FFmpeg。网页测试需 Playwright 和 Chromium。

```bash
export MECH_ASSET=Cougar
python tools/owens/motion/library.py
python tools/owens/motion/build.py
python tools/owens/motion/verify.py
python tools/owens/motion/reopen.py
python tools/owens/motion/clearance.py
node tools/mech-motion/validate.mjs Cougar 55 13
python tools/owens/motion/film.py
node art/Cougar/Motion/viewer.mjs
node art/Cougar/Motion/viewer.mjs --offline
python tools/mech-motion/pack.py Cougar
```

将 tmp/cougar-motion/ 中的 index.html 和 motion-*.bin 部署到 /cougar/motion/，运行 `python tools/mech-motion/webcheck.py Cougar http://127.0.0.1:3000/cougar/motion/`。离线版 Inspect.html 由上述命令生成并放进 tmp/Cougar-Motion.zip，解压后可在包内用 `sha256sum -c SHA256SUMS` 核对。

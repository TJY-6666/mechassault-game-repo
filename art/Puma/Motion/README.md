# Puma · 骨骼和动作

[有声样片](Puma-Motion.mp4) · [Blender 工程](Puma-Motion.blend) · [液压特写](Hydraulics.png) · [空中收腿](Airborne.png) · [动作表](motion.json) · [四级检查](checks.json)

[动画 LOD0](Puma-Motion-LOD0.glb) · [LOD1](Puma-Motion-LOD1.glb) · [LOD2](Puma-Motion-LOD2.glb) · [LOD3](Puma-Motion-LOD3.glb) · [碰撞体](../GameReady/Collision/Puma-Collision.glb) · [高模拆件](../Mechanical/README.md)

![Puma 前进](Puma-Motion.png)

## 预览

从动作库选择 19 段动作之一，或连播整套。按空格暂停或播放，左右方向键逐帧，B 显示骨骼，R 复位。手机点左上角的「动作库」。从「腿部液压」切到侧视、背面或跟随，可观察后折腿如何吸收冲击。

| 连播时间 | 观察重点 |
| --- | --- |
| 0–5.4 秒 | 启动、解除臂架锁定，腰盘在待机时转向 |
| 5.4–10.9 秒 | 重心移入支撑腿。前进时前掌与后跟依次滚动，减速后收步 |
| 10.9–17.9 秒 | 退步，向左、向右分别转身 24° |
| 17.9–22.3 秒 | 从后面检查侧移时的左右换脚 |
| 22.3–27.1 秒 | 加速、行走、重刹，观察膝部压缩与机身回稳 |
| 27.1–32.1 秒 | 转腰瞄准。驾驶员右臂蓄力，30.97 秒左右释放，肩肘腕和髋部回稳 |
| 32.1–35.43 秒 | 蓄力起跳、空中收腿，观察中央喷流和弯管末端的两道斜流 |
| 35.43–36.93 秒 | 双足同时落地，膝部下沉再回弹 |
| 36.93–40.63 秒 | 受击回稳、卸压停机 |

Null Signature 提供关闭、低热、高热三档。低热时较透明，蓄力时轮廓恢复，释放后逐步隐匿。依据[攻略第 12 页和第二关实机对照](../Research/README.md#第二关实机核对)制作视觉示意。透明度、后坐行程和喷流强度为本次标定值。网页演示隐匿与喷跳，样片展示喷跳，动画 GLB 保留机械动作和挂点。没有加入雷达、热量模拟或武器弹体。右臂响应未指定上管或下管。

## 绑定与复检

- 动画 GLB 含根骨、41 个机械部件和 17 个挂点，共 59 个关节。24 个活动组分别使用单骨刚性权重。Blender 工程另外保留左右脚 IK、膝极向控制和两套缸杆追踪。髋、膝、踝与双销位置见[轴心标定](../Mechanical/README.md#轴心标定)。
- 校正静置活塞骨骼的数值误差。仅将显示尾端沿销距从 0.56 调至 0.5599，支点、网格、追踪目标和缸杆长度不变。上限保持 0.00002，静置父子旋转矩阵正交误差从 0.00002488 降至 0.000002 以内。
- 四级每级逐段验证 1,193 个含端点的采样，检查刚性变换、接缝、液压行程、足底和两臂。右臂释放段转角 12.88°，左臂 1.87°。销距为静置值的 98.82% 至 103.03%。各级非直接连接的 251 对活动件均未检出相交。承接面和伸缩杆互套不参加该项测试。
- 原地循环单独使用。30 fps 连播 1,219 帧，复开 Blender 工程和导出 GLB 比对，最大矩阵元素差小于 0.0000025。前进循环根骨前移 0.324 模型单位。四级各有 21 次落脚。第 1,063 帧双足同时落地，帧号从 0 起算。平放支撑的相邻帧滑移小于 0.00000017 单位。LOD0 接地最大误差小于 0.0000011，LOD3 小于 0.000108。未测试坡面。
- 起跳、空中与落地分别为 30、70、45 帧，根骨最高抬升 0.331。网页与样片共用侧喷口坐标。音轨只对已有 Uller 样片中的机械声做剪辑和时序调整。释放时保留单次冲击，重落地对齐双足触地。
离线和网页在待机时切换低热、高热与关闭状态。低热与正常外观的像素差大于高热，关闭后恢复。右臂动作另在第 0、20、53 帧与各帧未隐匿画面对比，低热时平均 RGB 差约为 4.05、0.31、4.05。测试覆盖手机菜单。

## 复现

在仓库根目录运行。build、reopen、clearance 使用 bpy 4.5.3。verify 使用 NumPy、SciPy。样片使用 ModernGL、EGL、glcontext、Pillow、FFmpeg。网页测试需 Playwright 和 Chromium。

```bash
export MECH_ASSET=Puma
python tools/owens/motion/library.py
python tools/owens/motion/build.py
python tools/owens/motion/verify.py
python tools/owens/motion/reopen.py
python tools/owens/motion/clearance.py
node tools/mech-motion/validate.mjs Puma 59 17
python tools/owens/motion/film.py
node art/Puma/Motion/viewer.mjs
node art/Puma/Motion/viewer.mjs --offline
python tools/mech-motion/check_cloak.py art/Puma/Motion/Inspect.html
python tools/mech-motion/pack.py Puma
```

将 tmp/puma-motion/ 中的 index.html 和 motion-*.bin 部署到 /puma/motion/，运行 `python tools/mech-motion/webcheck.py Puma http://127.0.0.1:3000/puma/motion/`。离线版 Inspect.html 由上述命令生成并放进 tmp/Puma-Motion.zip，解压后可在包内用 `sha256sum -c SHA256SUMS` 核对。

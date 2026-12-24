# Hackman · 机械绑定和动作库

[35.8 秒有声样片](Hackman-Motion.mp4) · [离线预览](Inspect.html) · [Blender 4.5.3 工程](Hackman-Motion.blend) · [液压特写](Hydraulics.png) · [动作表](motion.json) · [导出测试](checks.json)

[动画 LOD0](Hackman-Motion-LOD0.glb) · [LOD1](Hackman-Motion-LOD1.glb) · [LOD2](Hackman-Motion-LOD2.glb) · [LOD3](Hackman-Motion-LOD3.glb) · [独立碰撞体](../GameReady/Collision/Hackman-Collision.glb) · [高模拆件](../Mechanical/README.md)

![Hackman 在测试场地行走](Hackman-Motion.png)

## 怎样检查动作

网页或离线文件默认全套连播，点单段可循环。手机点左上角的「动作库」打开选择器。空格播放或暂停，左右方向键逐帧，B 显示骨骼，R 复位。「腿部液压」可选左右，显示销轴间距相对启动第一帧的变化。在线版的「样片」带声音，离线包中另附相同 MP4。

| 时间 | 观察重点 |
| --- | --- |
| 0–5.4 秒 | 启动后两侧臂舱依次抬起，待机时腰部扫视 |
| 5.4–10.9 秒 | 先向支撑脚移重，再加速、向前走、两步收稳。观察鞋跟过渡到脚尖、膝盖后折和活塞伸缩 |
| 10.9–13.5 秒 | 向后退步，观察两脚交替承重 |
| 13.5–17.9 秒 | 向左和向右各转 24°，落脚后保持支点 |
| 17.9–22.3 秒 | 从背面观察向左和向右侧移，上身保持朝向 |
| 22.3–27.1 秒 | 再次加速前进，25.8 秒切入重刹，观察腰部前倾和回弹 |
| 27.1–32.1 秒 | 转腰瞄准，支撑腿先压低，臂舱、腰和双腿吸收一次高斯炮后坐 |
| 32.1–35.8 秒 | 受击回稳，两段卸压后停机 |

16 段独立动作，连播使用其中 15 段。另有 Walk In Place，保留前进的双步循环，移除根骨行进距离，供控制器接入。依据[攻略图卡与说明书](../Research/README.md)，本机不做跳喷动作。两侧共十个 Socket 仅记录圆口和六角端盖的轴线。Gauss Rifle 与 Crossbow SRM 的具体出口待核。单次高斯炮响应在本段第 14 帧（从零计）对齐声效和镜头，按机体中线分配冲量，避免指定射口。机体尺寸、步长、镜头与音效均为模型演示设定。

## 工程与验证

- 四个集合共用同一套骨架。27 个权重组，每个顶点只受一个关节驱动。51 个导出节点含 Root、40 个零件轴心与 10 个接口。Blender 另有两只脚的目标和两处膝盖方向控制器。姿态模式下使用 Drive 集合的 CTRL.Foot 与 CTRL.Knee，缸筒和活塞杆实时跟踪对端销。一次只显示一个 LOD 集合。
- 默认 Hackman Motion Review 在 30 fps 下播放 1,074 帧。单独动作保留额外一个末端采样，时长按动作表 frames / 30 计算。glTF 使用 +Y 朝上、+Z 朝前、+X 指向驾驶员左侧。拼接时累积根骨刚体变换。循环行走的根位移为 0.356 模型单位。动作表曾沿用 Owens 的 0.365，现从 Hackman 自身的步幅配置生成，并从四级 GLB 的 Root 通道读取首末帧复核。
- 复开工程检查 12 张嵌入图、刚性权重、足部 IK 和液压约束。逐段检查导出的四个 GLB 以及拼接后的 Blender 时间线。每级 1,045 个独立动作采样，另核对连播。GLB 与复开工程的蒙皮变换矩阵最大元素差小于 0.0000014。
- 按 Hackman 足底与关节位置校准各级支撑面、销轴和行程。复测每级均识别 19 次落脚，最远一级脚底误差小于 0.000353 模型单位。平放支撑帧间位移小于 0.000001。转动中的脚掌另按实际下缘评估接地。双销间距为静态值的 96.45% 至 102.05%，两端始终套接。
- 对每级 323 对非承接零件做逐帧三角形相交检查。直接连接的同轴件、切面和缸杆套接不计入这项检测。检查范围是平地样片与动作库，未测试游戏引擎的坡面和碰撞反应。

## 复现

仓库根目录下按以下顺序运行。build、reopen 和 clearance 使用含 bpy 4.5.3 的 Python，verify 使用 NumPy 与 SciPy。样片需要 ModernGL、glcontext、Pillow、NumPy、SciPy、EGL 和 FFmpeg。浏览器检查需 Playwright、Chromium 及已部署的预览。

```bash
export OWENS_VARIANT=Hackman
python tools/owens/motion/library.py
python tools/owens/motion/build.py
python tools/owens/motion/verify.py
python tools/owens/motion/reopen.py
python tools/owens/motion/clearance.py
node tools/mech-motion/validate.mjs Hackman 51 10
python tools/owens/motion/film.py
node art/Hackman/Motion/viewer.mjs
node art/Hackman/Motion/viewer.mjs --offline
python tools/mech-motion/pack.py Hackman
```

把 `tmp/hackman-motion/` 下的 index.html 和 motion-*.bin 部署到 /hackman/motion/。其他文件是构建缓存。运行 `python tools/mech-motion/webcheck.py Hackman http://127.0.0.1:3000/hackman/motion/` 检查在线和离线版本。压缩包默认输出到 tmp/Hackman-Motion.zip。解压后可用 `sha256sum -c SHA256SUMS` 核对文件。

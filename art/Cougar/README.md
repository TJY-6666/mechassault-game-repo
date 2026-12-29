# Cougar · 初代轻型机甲

[精修版与对比预览](Refined/README.md) · [修正版游戏模型](Refined/README.md#修正版游戏模型)

[动作与工程](Motion/README.md) · [有声样片](Motion/Cougar-Motion.mp4) · [四级游戏模型](GameReady/README.md) · [机械拆件](Mechanical/README.md) · [跳喷对照](Research/index.html)

![Cougar 跳喷](Motion/Airborne.png)

## 来源和范围

用户上传的 Prima 攻略 PDF 第 16 页右栏和说明书 PDF 第 5 页右下给出 35 吨、40 mph、Jump Jets，以及 Pulse Laser ×2、Autocannon ×1、Javelin LRM ×2。各组数量以攻略为准。[资料卡](Research/README.md)保留两种装甲值和第一关七帧实机参照。喷管形状、内构和悬臂遮挡部分有补绘。肩孔和臂端的武器对应缺少明确证据。机体预览包含机械响应和喷跳效果，武器单件及引擎联动另排。

| 环节 | 记录 |
| --- | --- |
| 图像 | [前斜图](concepts/README.md)、[四张独立图与对照](Hi3D/Review.html) |
| 重建 | [参数、报价与实扣](Hi3D/README.md#hi3d-重建与积分)。任务 `99a3e624198a4f3b95d40414ff101a6b` 成功取回，一次 45 积分，扣后余额 630。禁止重复提交 |
| 原件 | [Blender 工程](Hi3D/Cougar-Hi3D.blend)、[未压缩 GLB](Hi3D/Cougar-Hi3D.glb)、[同任务 Meshopt GLB](Hi3D/Cougar-Meshopt.glb)。工作副本移除两片游离壳 |
| 机构 | 41 件含可分离的机顶盖、背部喷射单元和双侧三轴悬臂。前向 12 个几何口与一个下喷口保留轴心。按轴盖标定后折腿，重制两套液压缸杆 |
| 游戏版 | 四级 PBR，24 组活动几何、24 个凸包。复核[八向轮廓](GameReady/stats.json)、[开口深度](GameReady/apertures.json) |
| 动作 | [可编辑工程](Motion/Cougar-Motion.blend)、四级单皮肤动画 GLB、19 段动作及连播。网页和样片附喷流，GLB 留出喷口定位 |
| 测试 | [实际导出数据](Motion/checks.json)、[复现步骤](Motion/README.md#复现)、[离线包内校验清单](Motion/SHA256SUMS) |

静态另存为 `Cougar-360.html` 和 `Cougar-Mechanical.html`。动作包为 `Cougar-Motion.zip`，解压可打开 Inspect.html 或单独播放 MP4。

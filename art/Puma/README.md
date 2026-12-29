# Puma · 初代轻型机甲

[精修版与对比预览](Refined/README.md) · [修正版游戏模型](Refined/README.md#修正版游戏模型)

[动作与工程](Motion/README.md) · [有声样片](Motion/Puma-Motion.mp4) · [四级游戏模型](GameReady/README.md) · [机械拆件](Mechanical/README.md) · [第二关实机对照](Research/index.html)

![Puma 跳喷](Motion/Airborne.png)

## 来源与范围

用户上传的 Prima 攻略 PDF 第 17 页左栏标为 35 吨、速度 40，配备 PPC ×1、Machine Gun ×2、Crossbow SRM ×2、Jump Jets 和 Null Signature。说明书没有单列 Puma。两处装甲数值和同底盘的 Cougar 对照见[资料卡](Research/README.md)。由第二关 13 张原帧核对双肩闪光和烟迹，右臂有蓄力与放电。具体孔位和上下筒分配仍无定论。背部弯管、关节内构和被遮挡的表面有补绘。网页演示隐匿随热量及右臂动作变化，武器、雷达和引擎逻辑另排。

| 环节 | 文件与记录 |
| --- | --- |
| 图像 | [前斜图](concepts/README.md)、[四张独立图与对照](Hi3D/Review.html) |
| 重建 | [参数与实时报价](Hi3D/README.md#hi3d-重建与积分)。唯一任务 `a5ebba9efe85442fb1946b427d4e67fb` 成功，扣除 45 积分，余额 585 |
| 原件 | [Blender](Hi3D/Puma-Hi3D.blend)、[未压缩 GLB](Hi3D/Puma-Hi3D.glb)、[同任务 Meshopt GLB](Hi3D/Puma-Meshopt.glb)。[复检](Hi3D/README.md#母版验收)记录 Blender 导入时去掉的独立反向重面 |
| 机构 | 41 个封闭件，含双臂三轴悬架、机顶圆盖、后背板、后折腿和双销液压机构。12 个肩孔、4 个臂管、1 个下喷口保留挂点 |
| 游戏版 | [四级 PBR](GameReady/README.md)从 97,890 面到 8,704 面。24 组可动几何和独立的[碰撞代理](GameReady/Collision/Puma-Collision.glb) |
| 动作 | [可编辑工程](Motion/Puma-Motion.blend)、四级动画 GLB、19 段动作、40.63 秒有声样片。网页与样片显示喷流，动画 GLB 带有喷口挂点 |
| 测试 | [动作检查](Motion/checks.json)、[复现步骤](Motion/README.md#复现)、[离线包校验清单](Motion/SHA256SUMS) |

静态预览另存为 `Puma-360.html` 和 `Puma-Mechanical.html`。解压 `Puma-Motion.zip` 后双击 Inspect.html 即可离线查看或单独播放 MP4。

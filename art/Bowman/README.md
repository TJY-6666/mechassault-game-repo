# Bowman · 初代中型机甲

[每舱 16 孔的精修版与对比预览](Refined/README.md) · [16 孔游戏版 LOD0–3](Refined/README.md#游戏版)

[动作与工程](Motion/README.md) · [有声样片](Motion/Bowman-Motion.mp4) · [原始四级游戏版](GameReady/README.md) · [机械拆件](Mechanical/README.md) · [图卡与说明书](Research/README.md)

![Bowman 行走](Motion/Bowman-Motion.png)

## 来源与范围

依据用户上传的 Prima PDF 第 3、19 页及说明书第 8 页 Hammer 条目。65 吨，25 mph，Laser ×2、Machine Gun ×2、Hammer Missile ×2、跳跃喷口与 AMS。两侧高位弹舱各 15 个开口和一处封盖，机首上下各一对短管。孔位分配、背部喷口与支架细节仍需实机核对。

| 环节 | 文件与记录 |
| --- | --- |
| 图像 | [前斜图](concepts/README.md) · [四张独立视图](Hi3D/Review.html) |
| 重建 | [参数和报价](Hi3D/README.md) · [积分记录](Hi3D/receipt.json)。唯一任务 064786ac650a4211aa270562878d9697 成功，实扣 45，余额 315 |
| 原件 | [Blender](Hi3D/Bowman-Hi3D.blend) · [原始 GLB](Hi3D/Bowman-Hi3D.glb) · [压缩 GLB](Hi3D/Bowman-Meshopt.glb) |
| 机构 | [39 个封闭件](Mechanical/README.md)，双膝液压、固定支架与活动弹舱分离，34 个开口、2 个封盖和 2 个跳喷挂点 |
| 游戏版 | [四级 PBR](GameReady/README.md)，97,120 至 9,594 面，24 个运动组和 24 个[碰撞凸包](GameReady/Collision/Bowman-Collision.glb) |
| 动作 | [可编辑工程](Motion/Bowman-Motion.blend)、四级动画 GLB、78 个关节、19 个动作和 40.40 秒有声样片 |
| 测试 | [导出检查](Motion/checks.json) · [复现步骤](Motion/README.md#复现) · [离线包校验清单](Motion/SHA256SUMS) |

原模和拆件的离线预览分别是 Bowman-360.html、Bowman-Mechanical.html。解压 Bowman-Motion.zip 后打开 Inspect.html 查看动作。MP4 可独立播放。

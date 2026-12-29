# Vulture · 初代中型机甲

[精修版与对比预览](Refined/README.md) · [修正版游戏模型](Refined/README.md#修正版游戏模型)

[动作与工程](Motion/README.md) · [有声样片](Motion/Vulture-Motion.mp4) · [原始四级游戏版](GameReady/README.md) · [机械拆件](Mechanical/README.md) · [图卡与说明书](Research/README.md)

![Vulture 行走](Motion/Vulture-Motion.png)

## 来源与范围

用户上传的 Prima PDF 第 18 页和第 70 页给出 Vulture 的外观与装备。60 吨，30 mph，Laser ×2、Machine Gun ×1、Javelin LRM ×4。攻略列 AMS，Xbox 说明书列 Chaff。按攻略采用地面动作，保留双肩架、双臂管组和机首开口。射口与武器的具体对应关系仍待核实。

| 环节 | 文件与记录 |
| --- | --- |
| 图像 | [前斜图](concepts/README.md) · [四张独立视图](Hi3D/Review.html) |
| 重建 | [参数和报价](Hi3D/README.md) · [积分记录](Hi3D/receipt.json)。唯一任务 d4d44bb7b6a442af93a3bac6878fde83 成功，实扣 45，余额 450 |
| 原件 | [Blender](Hi3D/Vulture-Hi3D.blend) · [原始 GLB](Hi3D/Vulture-Hi3D.glb) · [压缩 GLB](Hi3D/Vulture-Meshopt.glb) |
| 机构 | [40 个封闭件](Mechanical/README.md)，双膝液压、肩架与活动臂分离，29 个开口挂点 |
| 游戏版 | [四级 PBR](GameReady/README.md)，99,152 至 9,780 面，25 个运动组和 25 个[碰撞凸包](GameReady/Collision/Vulture-Collision.glb) |
| 动作 | [可编辑工程](Motion/Vulture-Motion.blend)、四级动画 GLB、70 个关节、16 个动作和 35.8 秒有声样片 |
| 测试 | [导出检查](Motion/checks.json) · [复现步骤](Motion/README.md#复现) · [离线包校验清单](Motion/SHA256SUMS) |

原模和拆件的离线预览分别是 Vulture-360.html、Vulture-Mechanical.html。解压 Vulture-Motion.zip 后打开 Inspect.html 查看动作。MP4 可独立播放。

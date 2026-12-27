# Ymir · 初代突击型机甲

[精修版与对比预览](Refined/README.md)

[动作与工程](Motion/README.md) · [有声样片](Motion/Ymir-Motion.mp4) · [四级游戏版](GameReady/README.md) · [机械拆件](Mechanical/README.md) · [图卡与说明书](Research/README.md)

![Ymir 行走](Motion/Ymir-Motion.png)

## 来源与范围

依据用户上传的 Prima 攻略第 104 页。突击型，100 吨，速度 20，装备 Lava Gun、PPC ×2、Autocannon ×4 和护盾。仅供多人模式使用，无跳喷。几何挂点只描述模型上的可见开口，具体武器挂位待实机核实。详见[资料核对](Research/README.md)。

[四视图校准](Research/measurements.json)记录了前臂管在参考图中的高度差，以及同一方向下与原模、拆件和 Ragnarok 的轮廓对比。参考图中下管侧视中心比正视约高 1.4% 机高。以本机实测孔心统一三维挂点，两管沿平行轴伸出，未将这处差异作为炮管仰角。

| 环节 | 文件与记录 |
| --- | --- |
| 图像 | [前斜图](concepts/README.md) · [四张独立视图](Hi3D/Review.html) |
| 重建 | [参数和报价](Hi3D/README.md) · [积分记录](Hi3D/billing-review.json)。唯一任务 cfb82d1a5948473d9f720b3cc7fb8d9f 成功，报价 45，实扣待核，余额由 60 变为 25 |
| 原件 | [Blender](Hi3D/Ymir-Hi3D.blend) · [原始 GLB](Hi3D/Ymir-Hi3D.glb) |
| 机构 | [40 个封闭件](Mechanical/README.md)，双膝液压、双臂肘轴、右肩炮和 5 个开口 |
| 游戏版 | [四级 PBR](GameReady/README.md)，95,166 至 9,090 面，24 个运动组和 24 个[碰撞凸包](GameReady/Collision/Ymir-Collision.glb) |
| 动作 | [可编辑工程](Motion/Ymir-Motion.blend)、四级动画 GLB、46 个关节、16 个动作和 35.8 秒有声样片 |
| 测试 | [导出检查](Motion/checks.json) · [复现步骤](Motion/README.md#复现) · [离线包校验清单](Motion/SHA256SUMS) |

原模和拆件的离线预览分别是 Ymir-360.html、Ymir-Mechanical.html。解压 Ymir-Motion.zip 后打开 Inspect.html 查看动作。MP4 可独立播放。

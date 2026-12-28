# Hackman · 初代轻型机甲

[精修版与对比预览](Refined/README.md)

[动作与工程](Motion/README.md) · [离线 3D 预览](Motion/Inspect.html) · [有声样片](Motion/Hackman-Motion.mp4) · [四级 LOD](GameReady/README.md) · [机械拆件](Mechanical/README.md)

## 来源与判断

用户上传的 Prima 攻略 PDF 第 16 页中栏和右上记载本机与 Owens 共用底盘，重 35 吨。采用一门 Gauss Rifle、两组 Crossbow SRM 和 Null Signature。说明书没有 Hackman 具名图卡。[资料卡](Research/README.md)记录两种装甲数据与口径。背面及不可见的细节按已有结构和图卡补绘。十个挂点保留轴向，武器与开口的对应仍待核。

## 生产记录

| 环节 | 材料与结论 |
| --- | --- |
| 图像 | [前斜图](concepts/README.md)和[四视图](Hi3D/Review.html)独立存档 |
| 重建 | [参数、报价与任务](Hi3D/README.md#hi3d-重建与积分)已归档。任务 `5d7a879cdc28489992de3253f89ee9d6` 成功取回，实扣 45 积分。不要重复生成 |
| 母版 | [GLB](Hi3D/Hackman-Hi3D.glb)和[Blender](Hi3D/Hackman-Hi3D.blend)保留未压缩网格和两张 8K 贴图。[同一任务的压缩版本](Hi3D/Hackman-Meshopt.glb)单独存档。修整使用副本 |
| 结构 | 用本机轴盖和销轴重新定位。修正肩舱顶盖误投影与液压杆粘连，装配 40 个封闭件 |
| 游戏版 | [四级模型](GameReady/README.md)各用一个 PBR 材质，27 组独立刚体，另有 27 个凸包 |
| 绑定与动画 | [同一 Blender 工程](Motion/Hackman-Motion.blend)保留编辑用足部控制和液压约束，导出四级单皮肤 GLB，含 16 个可选动作 |
| 复检 | [测试数值](Motion/checks.json)、[复现命令](Motion/README.md#复现)、[包内文件摘要](Motion/SHA256SUMS) |

后续建模按[生产队列](../../docs/MECH_GOAL.md)接续 Cougar。独立武器、出口补证和引擎集成另排。

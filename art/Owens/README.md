# Owens · 初代轻型机甲

[精修版与对比预览](Refined/README.md)

[动作与工程](Motion/README.md) · [离线 3D 预览](Motion/Inspect.html) · [有声样片](Motion/Owens-Motion.mp4) · [四级 LOD](GameReady/README.md) · [机械拆件](Mechanical/README.md)

## 来源与判断

用户上传的 Prima 攻略 PDF 第 16 页左栏和说明书 PDF 第 5 页右上均列为 35 吨。按攻略采用两挺 Machine Gun、两组 Crossbow SRM 与 Target Jamming。说明书设备条目有冲突，具体开口与武器的对应仍待核。[资料卡](Research/README.md)和[实机帧](concepts/Review.html#footage)保留出处。用户确认前斜图后，正背左右图、模型与动作由制作流程复检。背面为参考补绘。

## 生产记录

| 环节 | 材料与结论 |
| --- | --- |
| 图像 | [前斜图](concepts/README.md)和[四视图](Hi3D/Review.html)独立存档 |
| 重建 | [参数、报价与任务](Hi3D/README.md#hi3d-重建与积分)已归档。任务 `6e79d2f693e14a3299469a409995e08a` 成功取回，实扣 45 积分。不要重复生成 |
| 母版 | [GLB](Hi3D/Owens-Hi3D.glb)和[Blender](Hi3D/Owens-Hi3D.blend)保留原始网格和两张 8K 贴图。修整使用副本 |
| 结构 | [运动拟合](Fit/README.md)后用实际轴盖复测。修正肩舱顶盖误投影与液压杆粘连，装配 40 个封闭件 |
| 游戏版 | [四级模型](GameReady/README.md)各用一个 PBR 材质，27 组独立刚体，另有 27 个凸包 |
| 绑定与动画 | [同一 Blender 工程](Motion/Owens-Motion.blend)保留编辑用足部控制和液压约束，导出四级单皮肤 GLB，含 16 个可选动作 |
| 复检 | [测试数值](Motion/checks.json)、[复现命令](Motion/README.md#复现)、[包内文件摘要](Motion/SHA256SUMS) |

后续建模按[生产队列](../../docs/MECH_GOAL.md)接续 Hackman。独立武器、出口补证和引擎集成另排。

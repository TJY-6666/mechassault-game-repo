# Timber Wolf 近景精修

[下载带 16 个动作的 GLB](Timber%20Wolf-Refined.glb) · [原始动画](../Motion/README.md) · [构建记录](build.json) · [运动检查](clearance.json)

![精修后的 Timber Wolf](Timber%20Wolf-home.png)

按红色弧形舱框定位仪表窗，加装后部风道和带密封垫的侧面检修件。膝轴使用三片式压圈，把液压接口移到大腿护罩外，给活塞保留滑动空间。

## 4×4 导弹舱

左右舱各有 16 个开放孔。把底排内侧的两块封板改成凹入的发射管，在管口补齐阶梯衬圈。新增的 `Socket.BankL13` 和 `Socket.BankR13` 随各自肩舱运动。预览地址加 `?view=tower` 可查看右舱，加 `?view=left` 查看左舱。

| 驾驶员右舱 | 驾驶员左舱 |
|---|---|
| ![右舱 16 孔](Timber%20Wolf-tower.png) | ![左舱 16 孔](Timber%20Wolf-left.png) |

按 B 查看精修版，按 A 对照保留封盖的原始动画版。按空格切换播放，按 R 复位视角。下载键保存当前显示的版本。

## 游戏版

四个级别都保留动画和原贴图，采用相同的 32 个挂点。以下文件单独存放在 `Refined/LODs` 中。

| 下载 | 三角面 |
|---|---:|
| [LOD0](LODs/Timber%20Wolf-Motion-LOD0.glb) | 100,716 |
| [LOD1](LODs/Timber%20Wolf-Motion-LOD1.glb) | 51,370 |
| [LOD2](LODs/Timber%20Wolf-Motion-LOD2.glb) | 22,910 |
| [LOD3](LODs/Timber%20Wolf-Motion-LOD3.glb) | 10,482 |

![装甲近景](Timber%20Wolf-chassis.png)
![液压近景](Timber%20Wolf-leg.png)

## 结构和测试

开孔后的 LOD0 有 100,716 个三角面，精修件增加 45,108 个，共 145,824 个。精修件按材质合为 10 个绘制批次，使用 80 个关节。保留原始工程、游戏 LOD、贴图、碰撞体与动作。新表面沿用 UV，按曲率、涂装、磨耗和接触位置分别调整三张 4096 × 4096 贴图。

从原始动画版重建肩舱，逐字节核对开孔后的基础几何与原始动作缓冲区，并检查新件是否与所属刚体接触。绑定姿势和 1,045 个导出关键帧检查 688 对跨关节表面，无非预期相交。检查排除同关节安装面和活塞杆进入原封闭缸体的正常套接，未覆盖帧间插值。此页记录项目内的机械细化，挂点来源和待核实事项见[机体说明](../README.md)。

[复现构建与网页检查](../../../tools/refine/README.md)

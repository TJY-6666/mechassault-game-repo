# Catapult · 游戏版与碰撞

[Blender 工程](Catapult-LODs.blend) · [机械母版](../Mechanical/README.md) · [八向轮廓](stats.json) · [开口实测](apertures.json) · [机背](renders/back.png) · [弹舱近景](renders/pod.png)

![Catapult 近景模型](renders/LOD0.png)

| 文件 | 三角面 | 内嵌贴图 | 八向平均交并比 | 渲染 |
| --- | ---: | ---: | ---: | --- |
| [LOD0](LOD0/Catapult-LOD0.glb) | 97,120 | 3 × 4096² | 99.91% | [近景](renders/LOD0.png) |
| [LOD1](LOD1/Catapult-LOD1.glb) | 49,432 | 3 × 2048² | 99.86% | [中景](renders/LOD1.png) |
| [LOD2](LOD2/Catapult-LOD2.glb) | 20,844 | 3 × 1024² | 99.73% | [远景](renders/LOD2.png) |
| [LOD3](LOD3/Catapult-LOD3.glb) | 9,594 | 3 × 512² | 99.44% | [最远](renders/LOD3.png) |
| [碰撞](Collision/Catapult-Collision.glb) | 2,208 | 无 | — | 24 个独立凸包 |

四级模型均保留全部 39 个轴心，15 个固定轴件和销的表面并入父件，形成 24 个运动组。每组配独立凸包。四级重新展开 UV，从拆件母版烘焙基础色、环境遮蔽与粗糙度和金属度合图、切线空间法线。最远档首版 10,270 面超出近景面数 10% 的限制，二次简化大块装甲后降为 9,594 面。保留原来的脚掌、弹舱、管口和缸杆预算，这次降面前后三档近景至远景的网格和 UV 校验值相同。随后因机首与机匣修模，四级均已重烘。以近景足掌在 171 个角度的支撑高度校准其他三级。

## 复检

Blender 工程复开后核对五个集合和 12 张打包贴图。逐级核对 GLB 结构、封闭、体积、贴图、UV、法线、切线和碰撞凸包。八向轮廓与拆件母版共比较 32 次，最低交并比 99.43%。这个值只衡量减面的影响，攻略与四视图的差异见[建模记录](../Hi3D/README.md)。

检查拆件母版及四级导出的 36 个开口，每孔中心及上下左右五点，共 900 条射线。机首上管、下管和弹舱最小凹入深度分别为 0.03836、0.03230、0.03750 模型单位。导弹孔阵按两侧各 16 孔记录，无证据确认各组武器与孔位的对应关系。

## 复现

在仓库根目录运行。减面与烘焙使用 [Uller 的依赖](../../../tools/uller/lod/requirements.txt)、C++17 和 OpenMP。工程创建、复开和渲染使用 bpy 4.5.3。网页检查使用 Chromium 和 Playwright。

```sh
export MECH_ASSET=Catapult
python tools/owens/lod/prepare.py
python tools/owens/lod/bake_maps.py
python tools/owens/lod/export_models.py
python tools/owens/lod/studio.py
python tools/cougar/apertures.py
node tools/mech-lod/validate.mjs Catapult 39 24 24
node tools/mech-lod/viewer.mjs Catapult
python tools/mech-lod/check.py Catapult http://127.0.0.1:3000/catapult/lod/
```

将 tmp/catapult-game/ 部署至最后一行的地址再执行该行。已复测五种模型、下载字节、碰撞体、线框、联动分屏和手机布局。

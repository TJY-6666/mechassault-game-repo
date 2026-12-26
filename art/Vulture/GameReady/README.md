# Vulture · 游戏版与碰撞

[Blender 工程](Vulture-LODs.blend) · [机械母版](../Mechanical/README.md) · [八向轮廓](stats.json) · [开口实测](apertures.json) · [机背](renders/back.png) · [肩架近景](renders/pod.png)

![Vulture 近景模型](renders/LOD0.png)

| 文件 | 三角面 | 内嵌贴图 | 八向平均交并比 | 渲染 |
| --- | ---: | ---: | ---: | --- |
| [LOD0](LOD0/Vulture-LOD0.glb) | 99,152 | 3 × 4096² | 99.87% | [近景](renders/LOD0.png) |
| [LOD1](LOD1/Vulture-LOD1.glb) | 49,894 | 3 × 2048² | 99.79% | [中景](renders/LOD1.png) |
| [LOD2](LOD2/Vulture-LOD2.glb) | 21,752 | 3 × 1024² | 99.64% | [远景](renders/LOD2.png) |
| [LOD3](LOD3/Vulture-LOD3.glb) | 9,780 | 3 × 512² | 99.22% | [最远](renders/LOD3.png) |
| [碰撞](Collision/Vulture-Collision.glb) | 2,300 | 无 | — | 25 个独立凸包 |

四级模型均保留全部 40 个轴心，15 个固定轴件和销的表面并入父件，形成 25 个运动组。每组配独立凸包。四级重新展开 UV，从拆件母版烘焙基础色、环境遮蔽与粗糙度和金属度合图、切线空间法线。以近景足掌在 171 个角度的支撑高度校准其他三级。

## 复检

Blender 工程复开后核对五个集合和 12 张打包贴图。逐级核对 GLB 结构、封闭、体积、贴图、UV、法线、切线和碰撞凸包。八向轮廓与拆件母版共比较 32 次，最低交并比 99.15%。这个值只衡量减面的影响，攻略与四视图的差异见[建模记录](../Hi3D/README.md)。

最远档的右肩曾有一个孔边缘塌陷。每肩改为 1,490 面，左右肩架使用同一侧的简化结果镜像，分别烘焙两侧贴图。检查高模和全部四级导出的 29 个开口，每孔中心和上下左右五点，共 725 条射线。肩架、臂管和机首最浅分别为 0.04072、0.11822、0.02976 模型单位。

## 复现

在仓库根目录运行。减面与烘焙使用 [Uller 的依赖](../../../tools/uller/lod/requirements.txt)、C++17 和 OpenMP。工程创建、复开和渲染使用 bpy 4.5.3。网页检查使用 Chromium 和 Playwright。

```sh
export MECH_ASSET=Vulture
python tools/owens/lod/prepare.py
python tools/owens/lod/bake_maps.py
python tools/owens/lod/export_models.py
python tools/owens/lod/studio.py
python tools/cougar/apertures.py
node tools/mech-lod/validate.mjs Vulture 40 25 25
node tools/mech-lod/viewer.mjs Vulture
python tools/mech-lod/check.py Vulture http://127.0.0.1:3000/vulture/lod/
```

将 tmp/vulture-game/ 部署至最后一行的地址再执行该行。已复测五种模型、下载字节、碰撞体、线框、联动分屏和手机布局。

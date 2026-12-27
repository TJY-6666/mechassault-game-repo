# Timber Wolf · 游戏版与碰撞

[Blender 工程](Timber%20Wolf-LODs.blend) · [机械母版](../Mechanical/README.md) · [八向轮廓](stats.json) · [开口实测](apertures.json) · [机背](renders/back.png) · [肩舱近景](renders/pod.png)

![Timber Wolf 近景模型](renders/LOD0.png)

| 文件 | 三角面 | 内嵌贴图 | 八向平均交并比 | 渲染 |
| --- | ---: | ---: | ---: | --- |
| [LOD0](LOD0/Timber%20Wolf-LOD0.glb) | 99,806 | 3 × 4096² | 99.89% | [近景](renders/LOD0.png) |
| [LOD1](LOD1/Timber%20Wolf-LOD1.glb) | 50,640 | 3 × 2048² | 99.82% | [中景](renders/LOD1.png) |
| [LOD2](LOD2/Timber%20Wolf-LOD2.glb) | 22,422 | 3 × 1024² | 99.67% | [远景](renders/LOD2.png) |
| [LOD3](LOD3/Timber%20Wolf-LOD3.glb) | 9,978 | 3 × 512² | 99.23% | [最远](renders/LOD3.png) |
| [碰撞](Collision/Timber%20Wolf-Collision.glb) | 2,392 | 无 | — | 26 个独立凸包 |

四级模型均保留全部 41 个轴心，15 个固定轴件和销的表面并入父件，形成 26 个运动组。每组配独立凸包。四级重新展开 UV，从拆件母版烘焙基础色、环境遮蔽与粗糙度和金属度合图、切线空间法线。双肩舱、前臂管口、足掌和膝杆分别分配三角面预算。以近景足掌在 171 个角度的支撑高度校准其他三级。

## 复检

Blender 工程复开后核对五个集合和 12 张打包贴图。逐级核对 GLB 结构、封闭、体积、贴图、UV、法线、切线和碰撞凸包。八向轮廓与拆件母版共比较 32 次，最低交并比 99.06%。这个值只衡量减面的影响，攻略与四视图的差异见[建模记录](../Hi3D/README.md)。

检查拆件母版及四级导出的 36 个开口，每孔中心及上下左右各一点，共 900 条射线。臂上管、臂下管、面颊管和肩舱最小凹入深度分别为 0.03796、0.02827、0.02647、0.03651 模型单位。孔位按几何实测记录，攻略没有把具体武器逐一对应到开口。

## 复现

在仓库根目录运行。减面与烘焙使用 [Uller 的依赖](../../../tools/uller/lod/requirements.txt)、C++17 和 OpenMP。工程创建、复开和渲染使用 bpy 4.5.3。网页检查使用 Chromium 和 Playwright。

```sh
export MECH_ASSET='Timber Wolf'
python tools/owens/lod/prepare.py
python tools/owens/lod/bake_maps.py
python tools/owens/lod/export_models.py
python tools/owens/lod/studio.py
python tools/cougar/apertures.py
node tools/mech-lod/validate.mjs 'Timber Wolf' 41 26 26
node tools/mech-lod/viewer.mjs 'Timber Wolf'
python tools/mech-lod/check.py 'Timber Wolf' http://127.0.0.1:3000/timber-wolf/lod/
```

将 tmp/timber-wolf-game/ 部署至最后一行的地址再执行该行。已复测五种模型、下载字节、碰撞体、线框、联动分屏和手机布局。

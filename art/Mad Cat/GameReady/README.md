# Mad Cat · 游戏版与碰撞

[Blender 工程](Mad%20Cat-LODs.blend) · [机械母版](../Mechanical/README.md) · [八向轮廓](stats.json) · [开口实测](apertures.json) · [机背](renders/back.png) · [肩舱近景](renders/pod.png)

![Mad Cat 近景模型](renders/LOD0.png)

| 文件 | 三角面 | 内嵌贴图 | 八向平均交并比 | 渲染 |
| --- | ---: | ---: | ---: | --- |
| [LOD0](LOD0/Mad%20Cat-LOD0.glb) | 98,326 | 3 × 4096² | 99.88% | [近景](renders/LOD0.png) |
| [LOD1](LOD1/Mad%20Cat-LOD1.glb) | 49,788 | 3 × 2048² | 99.81% | [中景](renders/LOD1.png) |
| [LOD2](LOD2/Mad%20Cat-LOD2.glb) | 21,934 | 3 × 1024² | 99.68% | [远景](renders/LOD2.png) |
| [LOD3](LOD3/Mad%20Cat-LOD3.glb) | 9,718 | 3 × 512² | 99.02% | [最远](renders/LOD3.png) |
| [碰撞](Collision/Mad%20Cat-Collision.glb) | 2,208 | 无 | — | 24 个独立凸包 |

四级模型均保留全部 39 个轴心，15 个固定轴件和销的表面并入父件，形成 24 个运动组。每组配独立凸包。四级重新展开 UV，从拆件母版烘焙基础色、环境遮蔽与粗糙度和金属度合图、切线空间法线。双肩舱、前臂管口、足掌和膝杆分别分配三角面预算。以近景足掌在 171 个角度的支撑高度校准其他三级。

## 复检

Blender 工程复开后核对五个集合和 12 张打包贴图。逐级核对 GLB 结构、封闭、体积、贴图、UV、法线、切线和碰撞凸包。八向轮廓与拆件母版共比较 32 次，最低交并比 98.74%。这个值只衡量减面的影响，攻略与四视图的差异见[建模记录](../Hi3D/README.md)。

检查拆件母版及四级导出的 34 个开口，每孔中心及上下左右各一点，共 850 条射线。臂管、面颊管和肩舱最小凹入深度分别为 0.03715、0.07354、0.01084 模型单位。孔位按几何实测记录，攻略没有把具体武器逐一对应到开口。

## 复现

在仓库根目录运行。减面与烘焙使用 [Uller 的依赖](../../../tools/uller/lod/requirements.txt)、C++17 和 OpenMP。工程创建、复开和渲染使用 bpy 4.5.3。网页检查使用 Chromium 和 Playwright。

```sh
export MECH_ASSET='Mad Cat'
python tools/owens/lod/prepare.py
python tools/owens/lod/bake_maps.py
python tools/owens/lod/export_models.py
python tools/owens/lod/studio.py
python tools/cougar/apertures.py
node tools/mech-lod/validate.mjs 'Mad Cat' 39 24 24
node tools/mech-lod/viewer.mjs 'Mad Cat'
python tools/mech-lod/check.py 'Mad Cat' http://127.0.0.1:3000/mad-cat/lod/
```

将 tmp/mad-cat-game/ 部署至最后一行的地址再执行该行。已复测五种模型、下载字节、碰撞体、线框、联动分屏和手机布局。

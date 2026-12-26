# Belial · 四级游戏模型和碰撞

[Blender 工程](Belial-LODs.blend) · [机械母版](../Mechanical/README.md) · [八向轮廓](stats.json) · [开口测量](apertures.json) · [机背](renders/back.png) · [臂炮近景](renders/pod.png)

![近景模型](renders/LOD0.png)

| 文件 | 三角面 | 内嵌贴图 | 八向平均交并比 | 渲染 |
| --- | ---: | ---: | ---: | --- |
| [LOD0](LOD0/Belial-LOD0.glb) | 99,622 | 3 × 4096² | 99.82% | [近景](renders/LOD0.png) |
| [LOD1](LOD1/Belial-LOD1.glb) | 50,676 | 3 × 2048² | 99.73% | [中景](renders/LOD1.png) |
| [LOD2](LOD2/Belial-LOD2.glb) | 22,272 | 3 × 1024² | 99.51% | [远景](renders/LOD2.png) |
| [LOD3](LOD3/Belial-LOD3.glb) | 9,880 | 3 × 512² | 98.90% | [最远](renders/LOD3.png) |
| [碰撞体](Collision/Belial-Collision.glb) | 2,760 | 无 | — | 30 个独立凸包 |

每级保留 49 个轴心。将 19 个轴套与销的可见表面并入固定它们的父件，形成 30 个独立运动组。为四级分别展开 UV，使用同一高模烘焙基础色、遮蔽粗糙度金属度合图和切线空间法线。炮座在最远档减至 560 面时内孔碰到伸缩杆。重新分配外壳和炮座的面数，每个炮座增至 790 面，留出后坐空间。各档用近景双脚在 171 个角度上的支撑高度校准足底。碰撞文件给每个活动组保留一个凸包，质量、阻尼等引擎参数另排。

## 复检

复开 Blender 工程，核对五个集合和 12 张打包贴图。逐文件读取 GLB，检查层级、封闭、体积、法线、切线、UV、凸包和材质。用相同正交画幅比对四级与拆件高模，八方位共 32 组，最低轮廓交并比 98.85%。与建模输入图的差异单列于[静态母版](../Hi3D/README.md#原模复检)。

每个前向开口检查中心与上下左右四个偏移点。顶部六孔、三根短管和两臂炮口在高模及四级 GLB 上共检测 275 条射线，所有前向开口均保留。最浅的顶部孔深 0.03396，臂炮口深 0.07738，单位为模型坐标。孔数无法确定武器分配。

## 复现

在仓库根目录运行。减面与烘焙使用 [Uller 的依赖](../../../tools/uller/lod/requirements.txt)、C++17 和 OpenMP。工程创建、复开和渲染使用 bpy 4.5.3。网页检查使用 Chromium 和 Playwright。

```sh
export MECH_ASSET=Belial
python tools/owens/lod/prepare.py
python tools/owens/lod/bake_maps.py
python tools/owens/lod/export_models.py
python tools/owens/lod/studio.py
python tools/cougar/apertures.py
node tools/mech-lod/validate.mjs Belial 49 30 30
node tools/mech-lod/viewer.mjs Belial
python tools/mech-lod/check.py Belial http://127.0.0.1:3000/belial/lod/
```

将 tmp/belial-game/ 部署至最后一行的地址再执行该行。已复测五种模型、下载字节、碰撞体、线框、联动分屏和手机布局。

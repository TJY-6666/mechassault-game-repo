# Ragnarok · 游戏版与碰撞

[Blender 工程](Ragnarok-LODs.blend) · [机械母版](../Mechanical/README.md) · [八向轮廓](stats.json) · [开口实测](apertures.json) · [机背](renders/back.png) · [肩炮近景](renders/pod.png)

![Ragnarok 近景模型](renders/LOD0.png)

| 文件 | 三角面 | 内嵌贴图 | 八向平均交并比 | 渲染 |
| --- | ---: | ---: | ---: | --- |
| [LOD0](LOD0/Ragnarok-LOD0.glb) | 95,166 | 3 × 4096² | 99.87% | [近景](renders/LOD0.png) |
| [LOD1](LOD1/Ragnarok-LOD1.glb) | 47,660 | 3 × 2048² | 99.85% | [中景](renders/LOD1.png) |
| [LOD2](LOD2/Ragnarok-LOD2.glb) | 19,444 | 3 × 1024² | 99.74% | [远景](renders/LOD2.png) |
| [LOD3](LOD3/Ragnarok-LOD3.glb) | 9,090 | 3 × 512² | 99.49% | [最远](renders/LOD3.png) |
| [碰撞](Collision/Ragnarok-Collision.glb) | 2,208 | 无 | — | 24 个独立凸包 |

四级模型均保留全部 40 个轴心，16 个固定轴件和销的表面并入父件，形成 24 个运动组。每组配独立凸包。四级重新展开 UV，从拆件母版烘焙基础色、环境遮蔽与粗糙度和金属度合图、切线空间法线。右肩炮、前臂管口、足掌和膝杆分别分配三角面预算。LOD2 和 LOD3 的脚掌均从 LOD1 单独减面，在原有顶点中保留支撑位置。以近景足掌在 171 个角度的支撑高度校准其他三级。

## 复检

Blender 工程复开后核对五个集合和 12 张打包贴图。逐级核对 GLB 结构、封闭、体积、贴图、UV、法线、切线和碰撞凸包。八向轮廓与拆件母版共比较 32 次，最低交并比 99.46%。这个值只衡量减面的影响，攻略与四视图的差异见[建模记录](../Hi3D/README.md)。

检查拆件母版及四级导出的 5 个开口，每孔中心及上下左右各一点，共 125 条深度射线。管口件是独立的空心环，深度测至后方相连的管座。另以四点检查每个管口的外环，共 100 条射线。肩炮的测量平面垂直于其仰角约 17° 的轴线。臂上管、臂下管和右肩炮最小凹入深度分别为 0.08105、0.13939、0.10958 模型单位。孔位按几何实测记录，攻略没有把具体武器逐一对应到开口。

## 复现

在仓库根目录运行。减面与烘焙使用 [Uller 的依赖](../../../tools/uller/lod/requirements.txt)、C++17 和 OpenMP。工程创建、复开和渲染使用 bpy 4.5.3。网页检查使用 Chromium 和 Playwright。

```sh
export MECH_ASSET='Ragnarok'
python tools/owens/lod/prepare.py
python tools/owens/lod/bake_maps.py
python tools/owens/lod/export_models.py
python tools/owens/lod/studio.py
python tools/cougar/apertures.py
node tools/mech-lod/validate.mjs 'Ragnarok' 40 24 24
node tools/mech-lod/viewer.mjs 'Ragnarok'
python tools/mech-lod/check.py 'Ragnarok' http://127.0.0.1:3000/ragnarok/lod/
```

将 tmp/ragnarok-game/ 部署至最后一行的地址再执行该行。已复测五种模型、下载字节、碰撞体、线框、联动分屏和手机布局。

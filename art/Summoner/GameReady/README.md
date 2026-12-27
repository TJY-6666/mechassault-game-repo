# Summoner · 游戏版与碰撞

[Blender 工程](Summoner-LODs.blend) · [机械母版](../Mechanical/README.md) · [八向轮廓](stats.json) · [开口实测](apertures.json) · [机背](renders/back.png) · [左肩筒近景](renders/pod.png)

![Summoner 近景模型](renders/LOD0.png)

| 文件 | 三角面 | 内嵌贴图 | 八向平均交并比 | 渲染 |
| --- | ---: | ---: | ---: | --- |
| [LOD0](LOD0/Summoner-LOD0.glb) | 96,088 | 3 × 4096² | 99.88% | [近景](renders/LOD0.png) |
| [LOD1](LOD1/Summoner-LOD1.glb) | 48,256 | 3 × 2048² | 99.85% | [中景](renders/LOD1.png) |
| [LOD2](LOD2/Summoner-LOD2.glb) | 19,736 | 3 × 1024² | 99.71% | [远景](renders/LOD2.png) |
| [LOD3](LOD3/Summoner-LOD3.glb) | 8,496 | 3 × 512² | 99.25% | [最远](renders/LOD3.png) |
| [碰撞](Collision/Summoner-Collision.glb) | 2,208 | 无 | — | 24 个独立凸包 |

四级模型均保留全部 40 个轴心，16 个固定轴件和销的表面并入父件，形成 24 个运动组。每组配独立凸包。四级重新展开 UV，从拆件母版烘焙基础色、环境遮蔽与粗糙度和金属度合图、切线空间法线。九孔肩筒、前臂管口、足掌和膝杆分别分配三角面预算。以近景足掌在 171 个角度的支撑高度校准其他三级。

## 复检

Blender 工程复开后核对五个集合和 12 张打包贴图。逐级核对 GLB 结构、封闭、体积、贴图、UV、法线、切线和碰撞凸包。八向轮廓与拆件母版共比较 32 次，最低交并比 98.96%。这个值只衡量减面的影响，攻略与四视图的差异见[建模记录](../Hi3D/README.md)。

检查拆件母版及四级导出的 12 个开口，每孔中心及上下左右各一点，共 300 条射线。前臂上管、下管和肩筒最小凹入深度分别为 0.03158、0.01460、0.03177 模型单位。孔位按几何实测记录，攻略没有把具体武器逐一对应到开口。

## 复现

在仓库根目录运行。减面与烘焙使用 [Uller 的依赖](../../../tools/uller/lod/requirements.txt)、C++17 和 OpenMP。工程创建、复开和渲染使用 bpy 4.5.3。网页检查使用 Chromium 和 Playwright。

```sh
export MECH_ASSET=Summoner
python tools/owens/lod/prepare.py
python tools/owens/lod/bake_maps.py
python tools/owens/lod/export_models.py
python tools/owens/lod/studio.py
python tools/cougar/apertures.py
node tools/mech-lod/validate.mjs Summoner 40 24 24
node tools/mech-lod/viewer.mjs Summoner
python tools/mech-lod/check.py Summoner http://127.0.0.1:3000/summoner/lod/
```

将 tmp/summoner-game/ 部署至最后一行的地址再执行该行。已复测五种模型、下载字节、碰撞体、线框、联动分屏和手机布局。

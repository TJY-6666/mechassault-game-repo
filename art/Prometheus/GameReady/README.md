# Prometheus · 游戏版与碰撞

[Blender 工程](Prometheus-LODs.blend) · [机械母版](../Mechanical/README.md) · [八向轮廓](stats.json) · [开口实测](apertures.json) · [机背](renders/back.png) · [胸甲近景](renders/pod.png)

![Prometheus 近景模型](renders/LOD0.png)

| 文件 | 三角面 | 内嵌贴图 | 八向平均交并比 | 渲染 |
| --- | ---: | ---: | ---: | --- |
| [LOD0](LOD0/Prometheus-LOD0.glb) | 95,422 | 3 × 4096² | 99.83% | [近景](renders/LOD0.png) |
| [LOD1](LOD1/Prometheus-LOD1.glb) | 47,782 | 3 × 2048² | 99.80% | [中景](renders/LOD1.png) |
| [LOD2](LOD2/Prometheus-LOD2.glb) | 20,464 | 3 × 1024² | 99.68% | [远景](renders/LOD2.png) |
| [LOD3](LOD3/Prometheus-LOD3.glb) | 9,312 | 3 × 512² | 99.44% | [最远](renders/LOD3.png) |
| [碰撞](Collision/Prometheus-Collision.glb) | 2,392 | 无 | — | 26 个独立凸包 |

四级模型均保留全部 41 个轴心，15 个固定轴件和销的表面并入父件，形成 26 个运动组。每组配独立凸包。四级重新展开 UV，从拆件母版烘焙基础色、环境遮蔽与粗糙度和金属度合图、切线空间法线。双胸甲、前臂管口、足掌和膝杆分别分配三角面预算。以近景足掌在 171 个角度的支撑高度校准其他三级。

## 复检

Blender 工程复开后核对五个集合和 12 张打包贴图。逐级核对 GLB 结构、封闭、体积、贴图、UV、法线、切线和碰撞凸包。八向轮廓与拆件母版共比较 32 次，最低交并比 99.36%。这个值只衡量减面的影响，攻略与四视图的差异见[建模记录](../Hi3D/README.md)。

逐档核查胸甲的 [20 个凹槽](slots.json)。以每槽中心和上下边缘中点的深度差为准，最远档最浅处为 0.007419 模型单位。槽位只作为装甲造型细节。

检查拆件母版及四级导出的 6 个开口，每孔中心及上下左右各一点，共 150 条射线。拳上管、拳下管和胸前短管最小凹入深度分别为 0.03153、0.03189、0.02082 模型单位。孔位按几何实测记录，攻略没有把具体武器逐一对应到开口。

## 复现

在仓库根目录运行。减面与烘焙使用 [Uller 的依赖](../../../tools/uller/lod/requirements.txt)、C++17 和 OpenMP。工程创建、复开和渲染使用 bpy 4.5.3。网页检查使用 Chromium 和 Playwright。

```sh
export MECH_ASSET='Prometheus'
python tools/owens/lod/prepare.py
python tools/owens/lod/bake_maps.py
python tools/owens/lod/export_models.py
python tools/owens/lod/studio.py
python tools/cougar/apertures.py
python tools/prometheus/slots.py
node tools/mech-lod/validate.mjs 'Prometheus' 41 26 26
node tools/mech-lod/viewer.mjs 'Prometheus'
python tools/mech-lod/check.py 'Prometheus' http://127.0.0.1:3000/prometheus/lod/
```

将 tmp/prometheus-game/ 部署至最后一行的地址再执行该行。已复测五种模型、下载字节、碰撞体、线框、联动分屏和手机布局。

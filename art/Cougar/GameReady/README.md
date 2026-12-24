# Cougar · 四级游戏模型和碰撞

[Blender 工程](Cougar-LODs.blend) · [机械母版](../Mechanical/README.md) · [八向轮廓](stats.json) · [开口测量](apertures.json) · [机背](renders/back.png) · [短管近景](renders/pod.png)

![近景模型](renders/LOD0.png)

| 文件 | 三角面 | 内嵌贴图 | 八向平均交并比 | 渲染 |
| --- | ---: | ---: | ---: | --- |
| [LOD0](LOD0/Cougar-LOD0.glb) | 97,780 | 3 × 4096² | 99.84% | [近景](renders/LOD0.png) |
| [LOD1](LOD1/Cougar-LOD1.glb) | 49,166 | 3 × 2048² | 99.79% | [中景](renders/LOD1.png) |
| [LOD2](LOD2/Cougar-LOD2.glb) | 20,132 | 3 × 1024² | 99.61% | [远景](renders/LOD2.png) |
| [LOD3](LOD3/Cougar-LOD3.glb) | 8,698 | 3 × 512² | 99.12% | [最远](renders/LOD3.png) |
| [24 个碰撞凸包](Collision/Cougar-Collision.glb) | 2,208 | 无 | — | 网页查看碰撞体 |

41 个轴心全部保留，轴套和销等 17 个固定件的可见表面分别并入父件。每级 24 组可动几何，共用一个材质。由高模逐级烘焙基色、遮蔽粗糙度金属度合图和法线。给短管与缸杆保留较多几何。缸筒横向收小 10% 给胫甲留出间隙。以 LOD0 在 171 个角度上的支撑面校正各级脚底。碰撞文件按活动组分别输出凸包，未在引擎中设定物理参数。

## 复检

Blender 工程复开后检查五个集合和 12 张打包贴图。重新读取 GLB，检查层级与变换、闭合、正体积、法线、正交切线、UV、凸包和材质。原始左臂下口在 45° 方向的投影半宽 0.55099 超出旧检查画框的 0.55 边界。改为由高模确定一次取景比例 0.970977，全部层级共用，保留原来的边界与轮廓阈值。32 组轮廓中最低交并比 99.02%。

对实际 GLB 的八个肩孔和四个臂端开口从前向后发射检测射线。除中心外，还在上下左右偏移约机高 0.3% 各测一次。输出相对于入口平面的最小深度。高模与四级游戏版共 300 条射线，全部测得凹陷，最小深度为机高的 4.20%。此测试只验证孔口未被减面封平。

## 复现

在仓库根目录运行。减面与烘焙使用 [Uller 的依赖](../../../tools/uller/lod/requirements.txt)、C++17 和 OpenMP。工程创建、复开和渲染使用 bpy 4.5.3。网页检查使用 Chromium 和 Playwright。

```sh
export MECH_ASSET=Cougar
python tools/owens/lod/prepare.py
python tools/owens/lod/bake_maps.py
python tools/owens/lod/export_models.py
python tools/owens/lod/studio.py
python tools/cougar/apertures.py
node tools/mech-lod/validate.mjs Cougar 41 24 24
node tools/mech-lod/viewer.mjs Cougar
python tools/mech-lod/check.py Cougar http://127.0.0.1:3000/cougar/lod/
```

将 tmp/cougar-game/ 部署至最后一行的地址再执行该行。已复测五种模型、下载字节、碰撞体、线框、联动分屏和手机布局。

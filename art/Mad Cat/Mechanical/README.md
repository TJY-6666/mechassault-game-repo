# Mad Cat · 机械拆件

[Blender 工程](Mad%20Cat-Mechanical.blend) · [GLB](Mad%20Cat-Mechanical.glb) · [部件与轴心](parts.json) · [肩舱与管口挂点](sockets.json) · [安装检查](fit.json)

![Mad Cat 装配](renders/Mad%20Cat.png)

## 修模与拆分

[原模](../Hi3D/README.md#原模复检)完整保留。原模有 1,974,586 个三角面，保留 1,973,604 面主壳，剔除 8 个松散碎片。沿曲面切出肩舱、上臂、前臂、管口、顶盖、背部格栅和下肢，插值原始 UV 并对切口封边。左右成对的部件取左侧几何与贴图镜像。加入转盘、销轴与液压件后合计 2,084,832 面。

两侧[肩舱](renders/panel.png)各留 15 个红色孔，内下角暗色凹位抬为盲盖。图卡能辨认驾驶员右舱的暗格，左舱按对称推定。面颊两支短管固定在机身，切口退到孔底后方，[双臂的粗管](renders/link.png)跟随各自前臂。[背部格栅](renders/back.png)下移 0.0096，收窄格栅和顶盖，消除与肩舱及顶盖的相交。上身抬高 0.016，双臂各外移 0.010，延长髋轴以连接骨盆。

[安装检查](fit.json)验证 34 处连接。展开时 39 件包围盒互不相交。[液压缸与活塞杆](renders/hydraulic.png)通过上下销轴连接大腿和小腿。

| 同高对齐的轮廓交并比 | 正 | 背 | 左 | 右 |
| --- | ---: | ---: | ---: | ---: |
| 原模 | 94.62% | 94.32% | 91.05% | 90.64% |
| [修模后](comparison.json) | [91.46%](renders/front.png) | [90.51%](renders/back.png) | [88.66%](renders/left.png) | [87.13%](renders/right.png) |

同高对齐时，转盘和肩筒的间隙、液压装置和修平脚底均会影响轮廓。[排除脚底浅影的比较](shadow-check.json)使用三个阈值，175 档下正面 91.50%、背面 90.52%。

## 机械结构

以 Blender 世界坐标乘 1,000 表示。X 正向为驾驶员左侧，Y 负向朝前，Z 正向朝上。右腿的 X 取反。

| 轴心 | X | Y | Z |
| --- | ---: | ---: | ---: |
| 左肩 | 279.0 | 48.0 | 216.0 |
| 左肘 | 338.0 | 15.0 | 130.0 |
| 左臂管口 | 327.0 | -216.0 | 47.0 |
| 左肩舱 | 245.0 | 85.0 | 289.0 |
| 左面颊管 | 149.0 | -124.0 | 225.5 |
| 左髋 | 150.0 | 44.0 | -22.0 |
| 左膝 | 192.0 | 229.0 | -185.0 |
| 左踝 | 192.0 | 31.0 | -356.0 |
| 左上销 | 204.0 | 94.0 | -84.0 |
| 左下销 | 211.0 | 92.0 | -293.0 |

## 复现

已复开工程和 GLB，检查几何、层级、轴心、体积、面朝向和内嵌贴图。网页和单文件预览均测试展开、装配、试姿、旋转、缩放、参考图和触屏操作。

在仓库根目录执行。拆件使用 NumPy、SciPy、Shapely 与 Triangle。装配、复开与渲染使用 bpy 4.5.3。

```sh
export MECH_ASSET='Mad Cat'
python tools/mad-cat/separate.py
python tools/owens/mechanical/assemble.py
python tools/owens/mechanical/check.py
python tools/owens/mechanical/fit_check.py
python tools/owens/mechanical/render.py
python tools/owens/master/views.py --name 'Mad Cat' --mechanical
python tools/hi3d/compare_views.py art/'Mad Cat'/Hi3D --renders art/'Mad Cat'/Mechanical/renders > art/'Mad Cat'/Mechanical/comparison.json
python tools/catapult/foot_shadow.py art/'Mad Cat'/Mechanical > art/'Mad Cat'/Mechanical/shadow-check.json
node tools/owens/mechanical/viewer/build.mjs
python tools/owens/static/check.py --mechanical --name 'Mad Cat'
```

网页位于 tmp/mad-cat-assembly/。单文件预览为 tmp/Mad Cat-Mechanical.html。支持旋转、缩放、组装、拆解、试姿和按 R 切换四视图。

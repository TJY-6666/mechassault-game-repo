# Thor · 机械拆件

[Blender 工程](Thor-Mechanical.blend) · [GLB](Thor-Mechanical.glb) · [部件与轴心](parts.json) · [肩筒和跳喷挂点](sockets.json) · [安装检查](fit.json)

![Thor 装配](renders/Thor.png)

## 修模与拆分

[原模](../Hi3D/README.md#原模复检)完整保留。拆件取 1,974,068 面主壳，去除 4 块共 246 面的游离碎片。左右手臂各自取自原件，保留两侧涂装差异。双腿以左侧为准修整，校平脚跟和前掌，切面封口，沿原 UV 插值。

驾驶员左肩的[七孔筒](renders/link.png)沿底座拆出，可绕横轴俯仰。两支前臂各有上下两根短管，切面延伸到孔底后方。[后背格栅](renders/panel.png)和两个斜向下的喷口独立拆出，均随上身转动。上身抬高 0.022，肩筒额外上移 0.014，肩臂分别外移 0.007，单位与母版一致。髋部切线绕过腰环，保留整圈转盘。膝盖护板随小腿运动。

[安装检查](fit.json)验证 36 处连接。展开时 41 件包围盒互不相交。[液压缸与活塞杆](renders/hydraulic.png)沿膝关节外后侧布置，用销轴连接大腿和小腿。下表给出左臂和左腿的轴心。单独的肩筒轴心为 (164, 26, 375)，不镜像。

| 同高对齐的轮廓交并比 | 正 | 背 | 左 | 右 |
| --- | ---: | ---: | ---: | ---: |
| 原模 | 93.70% | 91.17% | 92.63% | 91.49% |
| [修模后](comparison.json) | [91.29%](renders/front.png) | [89.51%](renders/back.png) | [90.53%](renders/left.png) | [88.26%](renders/right.png) |

同高对齐时，转盘和肩筒的间隙、液压装置和修平脚底均会影响轮廓。[排除脚底浅影的比较](shadow-check.json)使用三个阈值，175 档下正面 91.28%、背面 89.51%。

## 机械结构

以 Blender 世界坐标乘 1,000 表示。X 正向为驾驶员左侧，Y 负向朝前，Z 正向朝上。右侧的 X 取反。

| 左侧轴心 | X | Y | Z |
| --- | ---: | ---: | ---: |
| 肩关节 | 206.0 | 33.0 | 285.0 |
| 肘关节 | 282.0 | 34.0 | 157.0 |
| 上管 | 271.0 | -191.8 | 112.7 |
| 下管 | 270.0 | -191.8 | 63.4 |
| 髋 | 122.0 | 22.0 | 7.0 |
| 膝 | 160.0 | -46.0 | -180.0 |
| 踝 | 170.0 | 37.0 | -397.0 |
| 上销 | 228.0 | 55.0 | -75.0 |
| 下销 | 268.0 | 65.0 | -315.0 |

## 复现

已复开工程和 GLB，检查几何、层级、轴心、体积、面朝向和内嵌贴图。网页和单文件预览均测试展开、装配、试姿、旋转、缩放、参考图和触屏操作。

在仓库根目录执行。拆件使用 NumPy、SciPy、Shapely 与 Triangle。装配、复开与渲染使用 bpy 4.5.3。

```sh
export MECH_ASSET=Thor
python tools/thor/separate.py
python tools/owens/mechanical/assemble.py
python tools/owens/mechanical/check.py
python tools/owens/mechanical/fit_check.py
python tools/owens/mechanical/render.py
python tools/owens/master/views.py --name Thor --mechanical
python tools/hi3d/compare_views.py art/Thor/Hi3D --renders art/Thor/Mechanical/renders > art/Thor/Mechanical/comparison.json
python tools/catapult/foot_shadow.py art/Thor/Mechanical > art/Thor/Mechanical/shadow-check.json
node tools/owens/mechanical/viewer/build.mjs
python tools/owens/static/check.py --mechanical --name Thor
```

网页位于 tmp/thor-assembly/。单文件预览为 tmp/Thor-Mechanical.html。支持旋转、缩放、组装、拆解、试姿和按 R 切换四视图。

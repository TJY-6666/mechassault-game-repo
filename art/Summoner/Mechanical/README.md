# Summoner · 机械拆件

[Blender 工程](Summoner-Mechanical.blend) · [GLB](Summoner-Mechanical.glb) · [部件与轴心](parts.json) · [肩筒和跳喷挂点](sockets.json) · [安装检查](fit.json)

![Summoner 装配](renders/Summoner.png)

## 修模与拆分

[原模](../Hi3D/README.md#原模复检)完整保留。原件是 1,975,150 面的连续壳，拆件封边并增加机械件后共 2,039,752 面。左右手臂各自取自原件，保留两侧涂装差异。双腿以左侧为准修整，校平脚跟和前掌，切面封口，沿原 UV 插值。

驾驶员左肩的[九孔筒](renders/link.png)沿底座拆出，可绕横轴俯仰。保留肩筒外圈的原贴图，重建中央孔板和孔壁。左臂保留单个八角管口，右臂保留上下两管。以小管凹槽中心校准右下挂点。[后背格栅](renders/panel.png)和两个斜向下的喷口独立拆出，均随上身转动。上身抬高 0.018，肩筒额外上移 0.012，肩臂分别外移 0.008，单位与母版一致。髋部切线绕过腰环，保留整圈转盘。膝盖护板随小腿运动。

[安装检查](fit.json)验证 35 处连接。展开时 40 件包围盒互不相交。[液压缸与活塞杆](renders/hydraulic.png)沿膝关节外后侧布置，用销轴连接大腿和小腿。下表给出双臂和左腿的轴心。单独的肩筒轴心为 (82, 65, 356)，不镜像。

| 同高对齐的轮廓交并比 | 正 | 背 | 左 | 右 |
| --- | ---: | ---: | ---: | ---: |
| 原模 | 85.20% | 85.06% | 91.08% | 89.97% |
| [修模后](comparison.json) | [82.18%](renders/front.png) | [82.09%](renders/back.png) | [88.53%](renders/left.png) | [87.37%](renders/right.png) |

同高对齐时，转盘和肩筒的间隙、液压装置和修平脚底均会影响轮廓。[排除脚底浅影的比较](shadow-check.json)使用三个阈值，175 档下正面 83.06%、背面 82.68%。

## 机械结构

以 Blender 世界坐标乘 1,000 表示。X 正向为驾驶员左侧，Y 负向朝前，Z 正向朝上。右腿的 X 取反。

| 轴心 | X | Y | Z |
| --- | ---: | ---: | ---: |
| 左肩 | 186.0 | 65.0 | 271.0 |
| 左肘 | 234.0 | 62.0 | 183.5 |
| 左臂管口 | 260.0 | -169.5 | 128.0 |
| 右臂上管 | -304.3 | -191.0 | 133.5 |
| 右臂下管 | -300.0 | -191.0 | 92.4 |
| 左髋 | 105.0 | 40.0 | 7.0 |
| 左膝 | 140.0 | -45.0 | -180.0 |
| 左踝 | 144.0 | 36.0 | -407.0 |
| 左上销 | 226.0 | 48.0 | -91.0 |
| 左下销 | 258.0 | 68.0 | -316.0 |

## 复现

已复开工程和 GLB，检查几何、层级、轴心、体积、面朝向和内嵌贴图。网页和单文件预览均测试展开、装配、试姿、旋转、缩放、参考图和触屏操作。

在仓库根目录执行。拆件使用 NumPy、SciPy、Shapely 与 Triangle。装配、复开与渲染使用 bpy 4.5.3。

```sh
export MECH_ASSET=Summoner
python tools/summoner/separate.py
python tools/owens/mechanical/assemble.py
python tools/owens/mechanical/check.py
python tools/owens/mechanical/fit_check.py
python tools/owens/mechanical/render.py
python tools/owens/master/views.py --name Summoner --mechanical
python tools/hi3d/compare_views.py art/Summoner/Hi3D --renders art/Summoner/Mechanical/renders > art/Summoner/Mechanical/comparison.json
python tools/catapult/foot_shadow.py art/Summoner/Mechanical > art/Summoner/Mechanical/shadow-check.json
node tools/owens/mechanical/viewer/build.mjs
python tools/owens/static/check.py --mechanical --name Summoner
```

网页位于 tmp/summoner-assembly/。单文件预览为 tmp/Summoner-Mechanical.html。支持旋转、缩放、组装、拆解、试姿和按 R 切换四视图。

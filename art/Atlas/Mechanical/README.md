# Atlas · 机械拆件

[Blender 工程](Atlas-Mechanical.blend) · [GLB](Atlas-Mechanical.glb) · [部件与轴心](parts.json) · [附加挂点](sockets.json) · [安装检查](fit.json)

![Atlas 装配](renders/Atlas.png)

## 修模与拆分

[原模](../Hi3D/README.md#原模复检)完整保留。拆件后共 2,141,818 面。原模的 [头甲与胸前模块](renders/panel.png)、肩甲、拳部和宽脚掌连为一体。在副本上分出头甲和背部格栅，按装甲交界线切分双腿、双臂和胸前结构，切面加盖并插值原 UV。保留中央结构，左右成对的部件由驾驶员左侧镜像。上身抬高 0.025，两臂各外移 0.034，为厚拳转向留出空间。

[拳外侧的上下管口](renders/link.png)各自使用带网格的曲面封口，保留手指装甲分块和孔底。两臂各有两个管口，两个胸前护板各有一个短管。胸管跟随护板，拳部各管跟随相应前臂。六个轴心用于跟踪可见开口，无法从攻略确定十件武器的独立挂位。

为了给支撑腿留出屈伸余量，金色膝环向前调整，最大位移为 0.044。脚踝横向各外移 0.015，修平脚底。用髋、膝、踝的三维轴心求解前屈姿态。膝后机构按参考图和关节活动空间设置。

[安装检查](fit.json)验证 36 处连接。展开时 41 件包围盒互不相交。[液压缸与活塞杆](renders/hydraulic.png)通过上下销轴连接大腿和小腿。

| 同高对齐的轮廓交并比 | 正 | 背 | 左 | 右 |
| --- | ---: | ---: | ---: | ---: |
| 原模 | 94.37% | 94.41% | 93.11% | 91.98% |
| [修模后](comparison.json) | [84.92%](renders/front.png) | [84.30%](renders/back.png) | [89.72%](renders/left.png) | [88.61%](renders/right.png) |

同高对齐时，转盘和胸甲的间隙、液压装置和修平脚底均会影响轮廓。[排除脚底浅影的比较](shadow-check.json)使用三个阈值，175 档下正面 84.97%、背面 84.36%。

## 机械结构

以 Blender 世界坐标乘 1,000 表示。X 正向为驾驶员左侧，Y 负向朝前，Z 正向朝上。右腿的 X 取反。

| 轴心 | X | Y | Z |
| --- | ---: | ---: | ---: |
| 左肩 | 198.0 | 80.0 | 372.0 |
| 左肘 | 298.0 | 47.0 | 236.0 |
| 左臂上管 | 349.5 | -119.0 | 179.0 |
| 左臂下管 | 349.5 | -119.0 | 123.5 |
| 左胸甲 | 108.0 | -39.0 | 290.0 |
| 左胸管 | 109.0 | -75.0 | 261.0 |
| 左髋 | 65.0 | 42.0 | 74.0 |
| 左膝 | 155.0 | -33.0 | -126.0 |
| 左踝 | 170.0 | 22.0 | -382.0 |
| 左上销 | 155.0 | 74.0 | -15.0 |
| 左下销 | 155.0 | 103.0 | -258.0 |

## 复现

已复开工程和 GLB，检查几何、层级、轴心、体积、面朝向和内嵌贴图。网页和单文件预览均测试展开、装配、试姿、旋转、缩放、参考图和触屏操作。

在仓库根目录执行。拆件使用 NumPy、SciPy、Shapely 与 Triangle。装配、复开与渲染使用 bpy 4.5.3。

```sh
export MECH_ASSET='Atlas'
python tools/atlas/separate.py
python tools/owens/mechanical/assemble.py
python tools/owens/mechanical/check.py
python tools/owens/mechanical/fit_check.py
python tools/owens/mechanical/render.py
python tools/owens/master/views.py --name 'Atlas' --mechanical
python tools/hi3d/compare_views.py art/'Atlas'/Hi3D --renders art/'Atlas'/Mechanical/renders > art/'Atlas'/Mechanical/comparison.json
python tools/catapult/foot_shadow.py art/'Atlas'/Mechanical > art/'Atlas'/Mechanical/shadow-check.json
node tools/owens/mechanical/viewer/build.mjs
python tools/owens/static/check.py --mechanical --name 'Atlas'
```

网页位于 tmp/atlas-assembly/。单文件预览为 tmp/Atlas-Mechanical.html。支持旋转、缩放、组装、拆解、试姿和按 R 切换四视图。

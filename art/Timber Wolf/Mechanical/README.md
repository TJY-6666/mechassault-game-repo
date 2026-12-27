# Timber Wolf · 机械拆件

[Blender 工程](Timber%20Wolf-Mechanical.blend) · [GLB](Timber%20Wolf-Mechanical.glb) · [部件与轴心](parts.json) · [肩舱与管口挂点](sockets.json) · [安装检查](fit.json)

![Timber Wolf 装配](renders/Timber%20Wolf.png)

## 修模与拆分

[原模](../Hi3D/README.md#原模复检)完整保留。拆件后共 2,000,326 面。原始单壳的肩架、手臂和腿甲连在一起。沿外壳分离组件，切面加盖并插值原 UV。左右成对的部分由驾驶员左侧镜像，中央座舱、腰部和背甲保留原件。收窄顶盖，调低格栅，抬高上身 0.019。左右手臂各外移 0.015，略收肩部上缘，给肩舱下方留出摆臂空间。

每边[肩舱](renders/panel.png)单独保留四行开孔和内下角暗盖，按实际孔心布置 15 个挂点。驾驶员右侧的暗盖部分在攻略图中被遮住，按四视图推定。两边[前臂](renders/link.png)分别切出上方粗管和下方小管，封口退至孔底之后，两管随前臂共同俯仰。面颊短管连在机身，独立于前臂。

原始膝后减振器与大腿、小腿焊在一起，保留两端支座，移除中段并沿原位置安装可变行程的缸筒和活塞杆。试走发现旧杆在小腿后方留下封边凸棱，因而下移分界线、微调销轴并渐进收窄凸棱。每只脚的四个支承端分别校平。

[安装检查](fit.json)验证 36 处连接。展开时 41 件包围盒互不相交。[液压缸与活塞杆](renders/hydraulic.png)通过上下销轴连接大腿和小腿。

| 同高对齐的轮廓交并比 | 正 | 背 | 左 | 右 |
| --- | ---: | ---: | ---: | ---: |
| 原模 | 88.82% | 91.70% | 91.77% | 91.24% |
| [修模后](comparison.json) | [84.44%](renders/front.png) | [86.89%](renders/back.png) | [89.26%](renders/left.png) | [89.17%](renders/right.png) |

同高对齐时，转盘和肩舱的间隙、液压装置和修平脚底均会影响轮廓。[排除脚底浅影的比较](shadow-check.json)使用三个阈值，175 档下正面 84.42%、背面 86.84%。

## 机械结构

以 Blender 世界坐标乘 1,000 表示。X 正向为驾驶员左侧，Y 负向朝前，Z 正向朝上。右腿的 X 取反。

| 轴心 | X | Y | Z |
| --- | ---: | ---: | ---: |
| 左肩 | 252.0 | 151.0 | 249.0 |
| 左肘 | 324.0 | 170.0 | 169.0 |
| 左臂上管 | 298.0 | -174.0 | 105.5 |
| 左臂下管 | 298.0 | -218.0 | 57.2 |
| 左肩舱 | 225.0 | 152.0 | 313.0 |
| 左面颊管 | 130.0 | -92.0 | 261.0 |
| 左髋 | 106.0 | 33.0 | 35.0 |
| 左膝 | 194.0 | 114.0 | -129.0 |
| 左踝 | 196.0 | -4.0 | -396.0 |
| 左上销 | 196.0 | 179.0 | -72.0 |
| 左下销 | 196.0 | 90.0 | -368.0 |

## 复现

已复开工程和 GLB，检查几何、层级、轴心、体积、面朝向和内嵌贴图。网页和单文件预览均测试展开、装配、试姿、旋转、缩放、参考图和触屏操作。

在仓库根目录执行。拆件使用 NumPy、SciPy、Shapely 与 Triangle。装配、复开与渲染使用 bpy 4.5.3。

```sh
export MECH_ASSET='Timber Wolf'
python tools/timber-wolf/separate.py
python tools/owens/mechanical/assemble.py
python tools/owens/mechanical/check.py
python tools/owens/mechanical/fit_check.py
python tools/owens/mechanical/render.py
python tools/owens/master/views.py --name 'Timber Wolf' --mechanical
python tools/hi3d/compare_views.py art/'Timber Wolf'/Hi3D --renders art/'Timber Wolf'/Mechanical/renders > art/'Timber Wolf'/Mechanical/comparison.json
python tools/catapult/foot_shadow.py art/'Timber Wolf'/Mechanical > art/'Timber Wolf'/Mechanical/shadow-check.json
node tools/owens/mechanical/viewer/build.mjs
python tools/owens/static/check.py --mechanical --name 'Timber Wolf'
```

网页位于 tmp/timber-wolf-assembly/。单文件预览为 tmp/Timber Wolf-Mechanical.html。支持旋转、缩放、组装、拆解、试姿和按 R 切换四视图。

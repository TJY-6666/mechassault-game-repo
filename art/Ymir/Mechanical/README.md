# Ymir · 机械拆件

[Blender 工程](Ymir-Mechanical.blend) · [GLB](Ymir-Mechanical.glb) · [部件与轴心](parts.json) · [附加挂点](sockets.json) · [安装检查](fit.json)

![Ymir 装配](renders/Ymir.png)

## 修模与拆分

[原模](../Hi3D/README.md#原模复检)完整保留。拆件后共 1,843,892 面。保留黄色炮管、膝上甲、双趾和银色关节。原件由一个主壳和五块位于后格栅的悬空碎片组成，拆件副本保留主壳。沿胸甲边缘分离座舱和背部散热格栅，右肩基座上保留一门[肩炮](renders/panel.png)。上身抬高 0.027，双臂各向外移动 0.025。采用驾驶员左侧的臂腿对称修整，沿用原 UV。

[前臂](renders/link.png)在管座前端切分，按两个独立壳的高度区分上下管。上管中心原先只比外圈凹入约 0.004，将内壁加深约 0.020，保留亮银边缘。下管保留原来的深孔。右肩炮外环拟合仰角约 16.2°，按该轴线放置挂点。原版武器与具体射口的对应关系尚待实机核实。

膝部向前调整最多 0.057，踝部各向外移 0.022。膝盖前缘随大腿，膝后液压连接上下销。清除脚底内侧带微孔的薄层，重新封底并恢复约 0.006 的底板厚度，保留双趾与滚动接触面。

[安装检查](fit.json)验证 35 处连接。展开时 40 件包围盒互不相交。[液压缸与活塞杆](renders/hydraulic.png)通过上下销轴连接大腿和小腿。

| 同高对齐的轮廓交并比 | 正 | 背 | 左 | 右 |
| --- | ---: | ---: | ---: | ---: |
| 原模 | 91.68% | 94.99% | 89.62% | 90.51% |
| [修模后](comparison.json) | [86.19%](renders/front.png) | [86.28%](renders/back.png) | [86.06%](renders/left.png) | [87.60%](renders/right.png) |

同高对齐时，转盘和胸甲的间隙、液压装置和修平脚底均会影响轮廓。[排除脚底浅影的比较](shadow-check.json)使用三个阈值，175 档下正面 86.17%、背面 86.27%。

## 机械结构

以 Blender 世界坐标乘 1,000 表示。X 正向为驾驶员左侧，Y 负向朝前，Z 正向朝上。右腿的 X 取反。

| 轴心 | X | Y | Z |
| --- | ---: | ---: | ---: |
| 左肩 | 217.0 | 73.0 | 228.0 |
| 左肘 | 296.0 | 80.0 | 127.0 |
| 左臂上管 | 281.0 | -172.5 | 101.0 |
| 左臂下管 | 281.0 | -172.5 | 23.0 |
| 右肩炮塔 | -181.0 | 129.0 | 317.0 |
| 右肩管口 | -176.0 | -61.0 | 457.0 |
| 左髋 | 70.0 | 54.0 | -59.0 |
| 左膝 | 149.0 | -7.0 | -227.0 |
| 左踝 | 160.0 | 58.0 | -405.0 |
| 左上销 | 157.0 | 112.0 | -99.0 |
| 左下销 | 157.0 | 130.0 | -340.0 |

## 复现

已复开工程和 GLB，检查几何、层级、轴心、体积、面朝向和内嵌贴图。网页和单文件预览均测试展开、装配、试姿、旋转、缩放、参考图和触屏操作。

在仓库根目录执行。拆件使用 NumPy、SciPy、Shapely 与 Triangle。装配、复开与渲染使用 bpy 4.5.3。

```sh
export MECH_ASSET='Ymir'
python tools/ymir/separate.py
python tools/owens/mechanical/assemble.py
python tools/owens/mechanical/check.py
python tools/owens/mechanical/fit_check.py
python tools/owens/mechanical/render.py
python tools/owens/master/views.py --name 'Ymir' --mechanical
python tools/hi3d/compare_views.py art/'Ymir'/Hi3D --renders art/'Ymir'/Mechanical/renders > art/'Ymir'/Mechanical/comparison.json
python tools/catapult/foot_shadow.py art/'Ymir'/Mechanical > art/'Ymir'/Mechanical/shadow-check.json
node tools/owens/mechanical/viewer/build.mjs
python tools/owens/static/check.py --mechanical --name 'Ymir'
```

网页位于 tmp/ymir-assembly/。单文件预览为 tmp/Ymir-Mechanical.html。支持旋转、缩放、组装、拆解、试姿和按 R 切换四视图。

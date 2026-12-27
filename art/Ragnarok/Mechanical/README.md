# Ragnarok · 机械拆件

[Blender 工程](Ragnarok-Mechanical.blend) · [GLB](Ragnarok-Mechanical.glb) · [部件与轴心](parts.json) · [附加挂点](sockets.json) · [安装检查](fit.json)

![Ragnarok 装配](renders/Ragnarok.png)

## 修模与拆分

[原模](../Hi3D/README.md#原模复检)完整保留。拆件后共 1,989,070 面。重建原件是一个连通壳。保留楔形胸甲、红色识别条、[右肩炮](renders/panel.png)、银色关节环和红色足趾。副本沿装甲边缘分出座舱、背部散热格栅、右肩基座上方的俯仰部件和炮管前段。按右肩原始几何保留单炮，上身抬高 0.027 腾出腰部转动空间。两臂各外移 0.025，双臂和腿以驾驶员左侧做对称修整，保留原 UV。

[前臂](renders/link.png)的上小下大两管由原模连成一体，横向切分后分别封口。肩炮以外环近似平面拟合仰角约 17°，沿实测轴线放置挂点。原版武器与出口的对应关系仍待实机核实。

膝部向前调整最多 0.057，踝部各向外移 0.022。小腿与大腿的交界绕开膝盖前缘，轴承伸入两段装甲。脚底用水平面截切并封口，保留分趾。膝后液压机构按实际空间设置。

[安装检查](fit.json)验证 35 处连接。展开时 40 件包围盒互不相交。[液压缸与活塞杆](renders/hydraulic.png)通过上下销轴连接大腿和小腿。

| 同高对齐的轮廓交并比 | 正 | 背 | 左 | 右 |
| --- | ---: | ---: | ---: | ---: |
| 原模 | 93.97% | 95.68% | 92.73% | 92.52% |
| [修模后](comparison.json) | [85.60%](renders/front.png) | [84.45%](renders/back.png) | [88.07%](renders/left.png) | [88.45%](renders/right.png) |

同高对齐时，转盘和胸甲的间隙、液压装置和修平脚底均会影响轮廓。[排除脚底浅影的比较](shadow-check.json)使用三个阈值，175 档下正面 85.59%、背面 84.43%。

## 机械结构

以 Blender 世界坐标乘 1,000 表示。X 正向为驾驶员左侧，Y 负向朝前，Z 正向朝上。右腿的 X 取反。

| 轴心 | X | Y | Z |
| --- | ---: | ---: | ---: |
| 左肩 | 217.0 | 73.0 | 228.0 |
| 左肘 | 296.0 | 80.0 | 127.0 |
| 左臂上管 | 284.0 | -154.6 | 102.0 |
| 左臂下管 | 284.0 | -154.6 | 27.0 |
| 右肩炮塔 | -185.0 | 129.0 | 317.0 |
| 右肩管口 | -183.0 | -61.0 | 476.0 |
| 左髋 | 70.0 | 54.0 | -59.0 |
| 左膝 | 149.0 | -7.0 | -227.0 |
| 左踝 | 160.0 | 58.0 | -405.0 |
| 左上销 | 157.0 | 112.0 | -99.0 |
| 左下销 | 157.0 | 130.0 | -340.0 |

## 复现

已复开工程和 GLB，检查几何、层级、轴心、体积、面朝向和内嵌贴图。网页和单文件预览均测试展开、装配、试姿、旋转、缩放、参考图和触屏操作。

在仓库根目录执行。拆件使用 NumPy、SciPy、Shapely 与 Triangle。装配、复开与渲染使用 bpy 4.5.3。

```sh
export MECH_ASSET='Ragnarok'
python tools/ragnarok/separate.py
python tools/owens/mechanical/assemble.py
python tools/owens/mechanical/check.py
python tools/owens/mechanical/fit_check.py
python tools/owens/mechanical/render.py
python tools/owens/master/views.py --name 'Ragnarok' --mechanical
python tools/hi3d/compare_views.py art/'Ragnarok'/Hi3D --renders art/'Ragnarok'/Mechanical/renders > art/'Ragnarok'/Mechanical/comparison.json
python tools/catapult/foot_shadow.py art/'Ragnarok'/Mechanical > art/'Ragnarok'/Mechanical/shadow-check.json
node tools/owens/mechanical/viewer/build.mjs
python tools/owens/static/check.py --mechanical --name 'Ragnarok'
```

网页位于 tmp/ragnarok-assembly/。单文件预览为 tmp/Ragnarok-Mechanical.html。支持旋转、缩放、组装、拆解、试姿和按 R 切换四视图。

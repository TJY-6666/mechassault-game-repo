# Mad Dog · 机械拆件

[Blender 工程](Mad%20Dog-Mechanical.blend) · [GLB](Mad%20Dog-Mechanical.glb) · [部件与轴心](parts.json) · [封盖标记](sockets.json) · [安装检查](fit.json)

![Mad Dog 装配](renders/Mad%20Dog.png)

## 修模与拆分

[原模](../Hi3D/README.md#原模复检)保留不动。在副本中剔除两根悬空的多余炮管和切面碎片。保留与臂座相连的长管、四枚红色封盖和机首短管。以完整一侧镜像两腿、肩架和臂座，保留原壳的 UV、钢边、闪电圆纹与涂装。沿短管根部绕开下方格栅切分，使凹孔的底部也属于炮管。四向脚趾各按支撑高度找平。

初版步态检查中左大腿碰到躯干。上身与骨盆切面间距调整至 0.028 模型单位，重设转盘厚度。两臂各向外移 0.007。沿球形护罩下缘分开固定肩架与活动臂，间隙向前逐渐增加，为[臂座俯仰](renders/link.png)和[肩架](renders/panel.png)留出空间。装配后检查 31 处承接面。膝前的[液压机构](renders/hydraulic.png)分别跟随大腿和胫甲的销轴伸缩。

| 同高对齐的轮廓交并比 | 正 | 背 | 左 | 右 |
| --- | ---: | ---: | ---: | ---: |
| 原模 | 87.22% | 87.29% | 89.55% | 89.92% |
| [修模后](comparison.json) | [81.96%](renders/front.png) | [81.76%](renders/back.png) | [83.17%](renders/left.png) | [83.54%](renders/right.png) |

## 机械结构

38 个封闭件，共 1,985,818 个三角面。19 件从原壳分离，另有 11 个轴件、4 个销、2 个缸筒和 2 根活塞杆。两根长管和机首短管为实测管口。四枚红色封盖按参考图单独记录坐标，未核实武器的实际发射位置。尺寸取 Blender 坐标乘 1000，负 Y 为前，正 X 为驾驶员左侧。

| 部位 | X 绝对值 | Y | Z |
| --- | ---: | ---: | ---: |
| 肩 | 254 | 261 | 278 |
| 臂座 | 280 | 187 | 280 |
| 臂管 | 279.5 | 42 | 280.75 |
| 髋 | 132 | 57 | 82 |
| 膝 | 161 | 185 | −98 |
| 踝 | 159 | 10 | −395 |
| 上销 | 166 | 96 | −37 |
| 下销 | 166 | 39 | −166 |

## 复现

已复开工程和 GLB，检查几何、层级、轴心、体积、面朝向和内嵌贴图。网页和单文件预览均测试展开、装配、试姿、旋转、缩放、参考图和触屏操作。

在仓库根目录执行。拆件使用 NumPy、SciPy、Shapely 与 Triangle。装配、复开与渲染使用 bpy 4.5.3。

```sh
export MECH_ASSET="Mad Dog"
python tools/mad-dog/separate.py
python tools/owens/mechanical/assemble.py
python tools/owens/mechanical/check.py
python tools/owens/mechanical/fit_check.py
python tools/owens/mechanical/render.py
python tools/owens/master/views.py --name "Mad Dog" --mechanical
python tools/hi3d/compare_views.py art/"Mad Dog"/Hi3D --renders art/"Mad Dog"/Mechanical/renders
node tools/owens/mechanical/viewer/build.mjs
python tools/owens/static/check.py --mechanical --name "Mad Dog"
```

网页位于 tmp/mad-dog-assembly/。单文件预览为 tmp/Mad Dog-Mechanical.html。支持旋转、缩放、组装、拆解、试姿和按 R 切换四视图。

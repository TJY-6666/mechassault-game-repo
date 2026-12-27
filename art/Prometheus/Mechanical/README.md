# Prometheus · 机械拆件

[Blender 工程](Prometheus-Mechanical.blend) · [GLB](Prometheus-Mechanical.glb) · [部件与轴心](parts.json) · [附加挂点](sockets.json) · [安装检查](fit.json)

![Prometheus 装配](renders/Prometheus.png)

## 修模与拆分

[原模](../Hi3D/README.md#原模复检)完整保留。拆件后共 2,061,628 面。保留右侧头部装置、面甲、肩部金边、指节、胸前阵列和膝甲 AA 标记。原始高模包含 1,983,962 面的主壳和右肩区域一块 248 面的孤立小壳。拆分使用主壳，在副本上切分头甲、[胸前装甲](renders/panel.png)、背部格栅、手臂和腿。切面加盖，保留原 UV，成对的部件按驾驶员左侧镜像，中央头甲单独保留。上身抬高 0.025，两臂各外移 0.024，预留抬臂间隙。

[每个拳外侧的上、下管口](renders/link.png)和胸甲下的两支短管各有一个几何挂点。胸前阵列的槽位按参考图补绘。不能用孔数确定 Laser、Gauss Rifle 和 Hammer Missile 的挂位。

膝部向前调整，最大位移 0.043，双踝各向外移 0.022，并修平脚底。髋、膝和踝使用三维轴心，膝后液压机构按参考图和运动空间设置。

[安装检查](fit.json)验证 36 处连接。展开时 41 件包围盒互不相交。[液压缸与活塞杆](renders/hydraulic.png)通过上下销轴连接大腿和小腿。

| 同高对齐的轮廓交并比 | 正 | 背 | 左 | 右 |
| --- | ---: | ---: | ---: | ---: |
| 原模 | 93.84% | 93.58% | 91.19% | 92.27% |
| [修模后](comparison.json) | [84.27%](renders/front.png) | [84.23%](renders/back.png) | [85.70%](renders/left.png) | [86.59%](renders/right.png) |

同高对齐时，转盘和胸甲的间隙、液压装置和修平脚底均会影响轮廓。[排除脚底浅影的比较](shadow-check.json)使用三个阈值，175 档下正面 84.33%、背面 84.32%。

## 机械结构

以 Blender 世界坐标乘 1,000 表示。X 正向为驾驶员左侧，Y 负向朝前，Z 正向朝上。右腿的 X 取反。

| 轴心 | X | Y | Z |
| --- | ---: | ---: | ---: |
| 左肩 | 160.0 | 67.0 | 330.0 |
| 左肘 | 276.0 | 73.0 | 193.0 |
| 左臂上管 | 308.5 | -141.0 | 159.0 |
| 左臂下管 | 308.5 | -141.0 | 107.0 |
| 左胸甲 | 95.0 | -13.0 | 289.0 |
| 左胸管 | 97.0 | -37.0 | 218.0 |
| 左髋 | 55.0 | 44.0 | 55.0 |
| 左膝 | 128.0 | -56.0 | -154.0 |
| 左踝 | 135.0 | 12.0 | -395.0 |
| 左上销 | 133.0 | 62.0 | -42.0 |
| 左下销 | 133.0 | 77.0 | -310.0 |

## 复现

已复开工程和 GLB，检查几何、层级、轴心、体积、面朝向和内嵌贴图。网页和单文件预览均测试展开、装配、试姿、旋转、缩放、参考图和触屏操作。

在仓库根目录执行。拆件使用 NumPy、SciPy、Shapely 与 Triangle。装配、复开与渲染使用 bpy 4.5.3。

```sh
export MECH_ASSET='Prometheus'
python tools/prometheus/separate.py
python tools/owens/mechanical/assemble.py
python tools/owens/mechanical/check.py
python tools/owens/mechanical/fit_check.py
python tools/owens/mechanical/render.py
python tools/owens/master/views.py --name 'Prometheus' --mechanical
python tools/hi3d/compare_views.py art/'Prometheus'/Hi3D --renders art/'Prometheus'/Mechanical/renders > art/'Prometheus'/Mechanical/comparison.json
python tools/catapult/foot_shadow.py art/'Prometheus'/Mechanical > art/'Prometheus'/Mechanical/shadow-check.json
node tools/owens/mechanical/viewer/build.mjs
python tools/owens/static/check.py --mechanical --name 'Prometheus'
```

网页位于 tmp/prometheus-assembly/。单文件预览为 tmp/Prometheus-Mechanical.html。支持旋转、缩放、组装、拆解、试姿和按 R 切换四视图。

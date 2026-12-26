# Vulture · 机械拆件

[Blender 工程](Vulture-Mechanical.blend) · [GLB](Vulture-Mechanical.glb) · [部件与轴心](parts.json) · [肩架开口](sockets.json) · [安装检查](fit.json)

![Vulture 装配](renders/Vulture.png)

## 修模与拆分

[原模](../Hi3D/README.md#原模复检)保留不动。拆件副本去掉肩侧和足边两片孤立薄片。腿、外臂和肩架选用完整一侧镜像，保留原始表面 UV、格纹和金属贴图。追加轴承、销轴、缸筒、活塞杆与新切面的材质。四向脚趾按各自的支撑面调整，使双脚底部齐平。

初次切分时肩架上方的格栅被切进活动臂，顶盖也有缝隙。沿斜撑重新切分，复查[双肩架](renders/panel.png)、顶盖、后舱与底座的接触。上身略抬高，左右臂各外移 0.011 模型单位，为转腰和[臂舱俯仰](renders/link.png)留出空间。安装检查覆盖 31 个承接面。双腿各安装一组[液压机构](renders/hydraulic.png)，销中心随大腿和胫甲移动，缸筒与活塞杆分别追踪对端。

| 同高对齐的轮廓交并比 | 正 | 背 | 左 | 右 |
| --- | ---: | ---: | ---: | ---: |
| 原模 | 88.38% | 88.58% | 92.33% | 91.52% |
| [修模后](comparison.json) | [84.08%](renders/front.png) | [84.20%](renders/back.png) | [88.28%](renders/left.png) | [87.76%](renders/right.png) |

## 机械结构

40 个封闭件，共 2,093,904 个三角面。21 件从原壳分离，另有 11 个轴件、4 个销、2 个缸筒和 2 根活塞杆。保留 24 个架孔、4 个臂管和 1 个机首短管。数量对应可见开口，武器的实际分配仍待核实。尺寸取 Blender 坐标乘 1000，负 Y 为前，正 X 为驾驶员左侧。

| 部位 | X 绝对值 | Y | Z |
| --- | ---: | ---: | ---: |
| 肩 | 266 | 191 | 228 |
| 炮座 | 343 | 84 | 209 |
| 上管和下管 | 340 | −148 | 217、174 |
| 髋 | 153 | 58 | 24 |
| 膝 | 257 | 235 | −123 |
| 踝 | 257 | 51 | −378 |
| 上销 | 257 | 80 | −74 |
| 下销 | 257 | 86 | −194 |

## 复现

已复开工程和 GLB，检查几何、层级、轴心、体积、面朝向和内嵌贴图。网页和单文件预览均测试展开、装配、试姿、旋转、缩放、参考图和触屏操作。

在仓库根目录执行。拆件使用 NumPy、SciPy、Shapely 与 Triangle。装配、复开与渲染使用 bpy 4.5.3。

```sh
export MECH_ASSET=Vulture
python tools/vulture/separate.py
python tools/owens/mechanical/assemble.py
python tools/owens/mechanical/check.py
python tools/owens/mechanical/fit_check.py
python tools/owens/mechanical/render.py
python tools/owens/master/views.py --name Vulture --mechanical
python tools/hi3d/compare_views.py art/Vulture/Hi3D --renders art/Vulture/Mechanical/renders
node tools/owens/mechanical/viewer/build.mjs
python tools/owens/static/check.py --mechanical --name Vulture
```

网页位于 tmp/vulture-assembly/。单文件预览为 tmp/Vulture-Mechanical.html。支持旋转、缩放、组装、拆解、试姿和按 R 切换四视图。

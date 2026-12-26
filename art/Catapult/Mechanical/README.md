# Catapult · 机械拆件

[Blender 工程](Catapult-Mechanical.blend) · [GLB](Catapult-Mechanical.glb) · [部件与轴心](parts.json) · [弹舱和跳喷挂点](sockets.json) · [安装检查](fit.json)

![Catapult 装配](renders/Catapult.png)

## 修模与拆分

[原模](../Hi3D/README.md#原模复检)保留不动。以左侧为基准，镜像弹舱、膝部、脚掌、管口和跳喷。保留原始 UV、舱面实孔、红白斜纹、金属护圈与旧漆磨损。脚掌在脚趾和脚跟区域分别找平。

沿 [V 形斜撑](renders/panel.png) 切出固定肩架和两只[活动弹舱](renders/link.png)。机首上方两管先沿共用座切下并保留凹孔底部，再从中间切开。下方两管沿根部分离。两对管口跟随驾驶舱。后下方的跳喷装在骨盆上。上身与骨盆之间留出 0.031 模型单位的转动空间，以半径 0.091 的转盘承接。切口沿机首下管红色基座后方转折，以保留整块护甲，避开红色髋轴外盖及机背两只格栅。

装配检查覆盖 34 个接触面。最初上销埋在大腿内部，重落地时销距缩短到静止时的 69.75%。改用[外置缸筒与活塞杆](renders/hydraulic.png)，上销位于大腿下缘，下销位于胫甲。调整肩轴位置使其同时接触支架与弹舱。转腰和行走时大腿曾碰到机腹和背喷，现已调整机腹、后裙板内侧与后部机匣下缘曲面并将两侧喷口向中心各收进 0.009。

| 同高对齐的轮廓交并比 | 正 | 背 | 左 | 右 |
| --- | ---: | ---: | ---: | ---: |
| 原模 | 79.50% | 79.69% | 93.69% | 93.36% |
| [修模后](comparison.json) | [76.32%](renders/front.png) | [76.13%](renders/back.png) | [88.65%](renders/left.png) | [89.00%](renders/right.png) |

常规计算保留[正背视图的阴影误差](../Hi3D/README.md#原模复检)。[排除脚底浅影的比较](shadow-check.json)使用三个阈值，175 档下正面 88.33%、背面 88.29%。

## 机械结构

以 Blender 世界坐标乘 1,000 表示。X 正向为驾驶员左侧，Y 负向朝前，Z 正向朝上。右侧的 X 取反。

| 左侧轴心 | X | Y | Z |
| --- | ---: | ---: | ---: |
| 肩架 | 162 | 136 | 177 |
| 弹舱 | 150 | 119 | 270 |
| 上管 | 18.9 | −307 | 131.6 |
| 下管 | 87.1 | −263 | 42.9 |
| 髋 | 172 | 50 | 19 |
| 膝 | 180 | 145 | −158.6 |
| 踝 | 180 | 7 | −373 |
| 上销 | 282.5 | 123 | −113 |
| 下销 | 282.5 | 54 | −254 |

## 复现

已复开工程和 GLB，检查几何、层级、轴心、体积、面朝向和内嵌贴图。网页和单文件预览均测试展开、装配、试姿、旋转、缩放、参考图和触屏操作。

在仓库根目录执行。拆件使用 NumPy、SciPy、Shapely 与 Triangle。装配、复开与渲染使用 bpy 4.5.3。

```sh
export MECH_ASSET=Catapult
python tools/catapult/separate.py
python tools/owens/mechanical/assemble.py
python tools/owens/mechanical/check.py
python tools/owens/mechanical/fit_check.py
python tools/owens/mechanical/render.py
python tools/owens/master/views.py --name Catapult --mechanical
python tools/hi3d/compare_views.py art/Catapult/Hi3D --renders art/Catapult/Mechanical/renders > art/Catapult/Mechanical/comparison.json
python tools/catapult/foot_shadow.py art/Catapult/Mechanical > art/Catapult/Mechanical/shadow-check.json
node tools/owens/mechanical/viewer/build.mjs
python tools/owens/static/check.py --mechanical --name Catapult
```

网页位于 tmp/catapult-assembly/。单文件预览为 tmp/Catapult-Mechanical.html。支持旋转、缩放、组装、拆解、试姿和按 R 切换四视图。

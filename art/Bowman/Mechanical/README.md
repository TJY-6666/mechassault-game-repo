# Bowman · 机械拆件

[Blender 工程](Bowman-Mechanical.blend) · [GLB](Bowman-Mechanical.glb) · [部件与轴心](parts.json) · [弹舱和跳喷挂点](sockets.json) · [安装检查](fit.json)

![Bowman 装配](renders/Bowman.png)

## 修模与拆分

[原模](../Hi3D/README.md#原模复检)保留不动。拆件副本只取含 1,979,742 面的主壳，清理另外 108 面碎片。以左侧为基准，镜像弹舱、膝部、脚掌、管口和跳喷。保留原始 UV、舱面实孔、绿白装甲、黄色条纹、金属护圈与旧漆磨损。脚掌在脚趾和脚跟区域分别找平。

沿 [V 形斜撑](renders/panel.png) 切出固定肩架和两只[活动弹舱](renders/link.png)。四个管口沿各自的根部截取，保留凹孔底部。两对管口跟随驾驶舱。后下方的跳喷装在骨盆上。上身与骨盆之间留出 0.031 模型单位的转动空间，以半径 0.074 的转盘承接。调整机腹内侧与髋盖前沿的间隙，并抬高后裙甲内缘，留出侧移时大腿的活动空间。

[装配检查](fit.json)覆盖 34 个接触面。展开时独立提高舱体，39 件的包围盒互不相交。[外置缸筒与活塞杆](renders/hydraulic.png)连接大腿下缘和胫甲，分别绕上下销轴转动。

| 同高对齐的轮廓交并比 | 正 | 背 | 左 | 右 |
| --- | ---: | ---: | ---: | ---: |
| 原模 | 93.54% | 95.36% | 92.16% | 93.25% |
| [修模后](comparison.json) | [89.33%](renders/front.png) | [90.55%](renders/back.png) | [85.44%](renders/left.png) | [86.78%](renders/right.png) |

同高对齐时，转盘、肩架间隙、外部液压和机首修形会改变相对比例，侧视差异最大。这组数据比较参考图和重建结果，和减面时的八向比较分别记录。[排除脚底浅影的比较](shadow-check.json)使用三个阈值，175 档下正面 89.31%、背面 90.51%。

## 机械结构

以 Blender 世界坐标乘 1,000 表示。X 正向为驾驶员左侧，Y 负向朝前，Z 正向朝上。右侧的 X 取反。

| 左侧轴心 | X | Y | Z |
| --- | ---: | ---: | ---: |
| 肩架 | 162.0 | 138.0 | 186.0 |
| 弹舱 | 181.0 | 127.0 | 263.0 |
| 上管 | 39.0 | -276.0 | 50.5 |
| 下管 | 147.7 | -243.0 | -29.1 |
| 髋 | 168.0 | 66.0 | 14.0 |
| 膝 | 176.0 | 174.0 | -169.0 |
| 踝 | 176.0 | -4.0 | -382.0 |
| 上销 | 238.0 | 124.0 | -96.0 |
| 下销 | 268.0 | 91.0 | -277.0 |

## 复现

已复开工程和 GLB，检查几何、层级、轴心、体积、面朝向和内嵌贴图。网页和单文件预览均测试展开、装配、试姿、旋转、缩放、参考图和触屏操作。

在仓库根目录执行。拆件使用 NumPy、SciPy、Shapely 与 Triangle。装配、复开与渲染使用 bpy 4.5.3。

```sh
export MECH_ASSET=Bowman
python tools/bowman/separate.py
python tools/owens/mechanical/assemble.py
python tools/owens/mechanical/check.py
python tools/owens/mechanical/fit_check.py
python tools/owens/mechanical/render.py
python tools/owens/master/views.py --name Bowman --mechanical
python tools/hi3d/compare_views.py art/Bowman/Hi3D --renders art/Bowman/Mechanical/renders > art/Bowman/Mechanical/comparison.json
python tools/catapult/foot_shadow.py art/Bowman/Mechanical > art/Bowman/Mechanical/shadow-check.json
node tools/owens/mechanical/viewer/build.mjs
python tools/owens/static/check.py --mechanical --name Bowman
```

网页位于 tmp/bowman-assembly/。单文件预览为 tmp/Bowman-Mechanical.html。支持旋转、缩放、组装、拆解、试姿和按 R 切换四视图。

# Belial · 机械拆件

[Blender 工程](Belial-Mechanical.blend) · [GLB](Belial-Mechanical.glb) · [部件与轴心](parts.json) · [开口位置](sockets.json) · [背部圆盘](renders/panel.png) · [液压机构](renders/hydraulic.png) · [横臂](renders/link.png)

![Belial 装配](renders/Belial.png)

## 修模与拆分

[原模](../Hi3D/README.md#原模复检)保持不动。按[第 59 页大图和第五关截图](../Research/README.md)在副本上恢复顶筒旁的两个短管、驾驶员右臂下的小管、背部双蓝灯和中央下喷口。保留原贴图与 UV，新增金属件、内腔和切面分别赋材质。双臂按配装各设一门 Gauss Rifle。顶筒六孔沿用四视图，孔数、脉冲激光和 Crossbow 的具体出口未获攻略证实。

从完整一侧的腿提取关节，去掉重复件。每足去掉多余的中趾，留下两只前爪和一只后跟。调整三个支承面的最低点，使脚掌能同时落地。调整后与四视图间的轮廓差异主要集中在新增短管、炮长和脚爪张角。

| 同高对齐的轮廓交并比 | 正 | 背 | 左 | 右 |
| --- | ---: | ---: | ---: | ---: |
| 原模 | 89.64% | 88.42% | 90.61% | 91.66% |
| [修模后](comparison.json) | [85.46%](renders/front.png) | [87.01%](renders/back.png) | [87.80%](renders/left.png) | [88.90%](renders/right.png) |

## 机械结构

共 49 个封闭件，1,893,302 个三角面。保留 17 个原壳切分件，另制三根短管、两盏尾灯、11 个轴件、8 个销、4 个缸筒和 4 根活塞杆。膝与踝均用两端销轴控制缸杆方向。两门主炮的伸缩套筒分别留出 13 单位后坐行程，静止时深入炮座 4 单位，完全后坐时离孔底还有 7 单位。以下用 Blender 坐标乘 1000，向前为负 Y，驾驶员左为正 X。

| 部位 | X 绝对值 | Y | Z |
| --- | ---: | ---: | ---: |
| 肩 | 310 | 56 | 253 |
| 炮座 | 359 | 56 | 253 |
| 炮管 | 426 | −152 | 249 |
| 髋 | 169 | 25 | 22 |
| 膝 | 288 | 190 | −64 |
| 踝 | 337 | −35 | −363 |
| 膝上销 | 277 | 134 | −72 |
| 膝下销 | 319 | 41 | −181 |
| 踝上销 | 330 | 14 | −231 |
| 踝下销 | 347 | −92 | −354 |

## 复检

Blender 4.5.3 复开高模工程并重新导入 GLB，核对几何、层级、轴心、体积、面朝向和打包贴图。检验 [35 处安装接触和炮管扫掠](fit.json)，两臂各测 53 个伸缩位置。第一轮发现膝缸碰到胫甲、踝活塞碰到轴套。移动销位，修整凹槽和轴承面后，再测两侧的动作。网页与离线版检查装配、拆解、试姿、旋转、缩放、四图和手机触屏。

在仓库根目录执行。拆件使用 NumPy、SciPy、Shapely 与 Triangle。装配、复开与渲染使用 bpy 4.5.3。

```sh
export MECH_ASSET=Belial
python tools/belial/test_sleeve.py
python tools/belial/separate.py
python tools/owens/mechanical/assemble.py
python tools/owens/mechanical/check.py
python tools/owens/mechanical/fit_check.py
python tools/owens/mechanical/render.py
python tools/owens/master/views.py --name Belial --mechanical
python tools/hi3d/compare_views.py art/Belial/Hi3D --renders art/Belial/Mechanical/renders
node tools/owens/mechanical/viewer/build.mjs
python tools/owens/static/check.py --mechanical --name Belial
```

网页位于 tmp/belial-assembly/。单文件预览为 tmp/Belial-Mechanical.html。支持旋转、缩放、组装、拆解、试姿和按 R 切换四视图。

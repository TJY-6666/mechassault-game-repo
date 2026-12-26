# Uziel · 机械拆件

[Blender 工程](Uziel-Mechanical.blend) · [GLB](Uziel-Mechanical.glb) · [部件与轴心](parts.json) · [开口位置](sockets.json) · [背部圆盘](renders/panel.png) · [液压机构](renders/hydraulic.png) · [横臂](renders/link.png)

![Uziel 装配](renders/Uziel.png)

## 修模与拆分

[原始重建](../Hi3D/README.md#原模复检)保留不动。在副本上按连通性剔除重复足掌和碎片。截出朝前的臂炮与完整侧壳，在机体中线重新焊接，清除后伸的第三臂和重叠圆筒。修正反向的腿，按完好的足掌重建另一侧，按攻略第 55 页将两爪朝前、单跟朝后。外表沿用原三角面的 UV 和两张 8K 图，合缝、轴销与背部补件另赋金属材质。

| 同高对齐的轮廓交并比 | 正 | 背 | 左 | 右 |
| --- | ---: | ---: | ---: | ---: |
| [原始重建](../Hi3D/comparison.json) | 81.93% | 89.94% | 33.17% | 33.09% |
| [修模结果](comparison.json) | [80.88%](renders/front.png) | [86.74%](renders/back.png) | [75.23%](renders/left.png) | [75.14%](renders/right.png) |

侧面仍有炮长、机背厚度和脚爪展开的差异。上方八孔只记录几何，机枪与 Crossbow 的具体孔位待核。背部圆盖与两侧蓝光参考[第四关原图](../Research/index.html)，喷口形状及双喷流为重建选择。保留两臂炮口、顶部八孔、顶筒两侧与左臂下方的三根短管、两个下喷口共 15 处挂点。

## 机械结构

15 个切分壳体、背部中心盘、两个喷口、三根短管、11 个轴件、8 个销、4 个缸筒及 4 根活塞杆共 48 件。两腿各有膝和踝两套液压，缸筒和活塞各绕自身销轴跟踪对端。胫甲与足背上的销位已按完整动作避让。[33 处安装接触检查](fit.json)通过。

Blender 坐标乘 1000。前方为负 Y，驾驶员左为正 X，左右轴心沿 X 镜像。尺寸从模型表面测得。

| 位置 | X 绝对值 | Y | Z |
| --- | ---: | ---: | ---: |
| 肩 | 263.4 | −59 | 233 |
| 臂炮 | 354.6 | −59 | 233 |
| 髋 | 161 | −45 | 18 |
| 膝 | 262 | 115 | −84 |
| 踝 | 363 | −90 | −327 |
| 膝上销 | 267 | 71 | −86 |
| 膝下销 | 312 | −26 | −186 |
| 踝上销 | 325 | −63 | −232 |
| 踝下销 | 371 | −135 | −309 |

## 复检

Blender 4.5.3 复开工程并导回 GLB。共 48 个封闭件，1,412,210 个三角面。检查边配对、体积、退化、顶点、轴心、层级和打包贴图。网页与单文件分别复检装配、拆解、试姿、缸杆联动、复位和触屏操作。

在仓库根目录执行。拆件使用 NumPy、SciPy、Shapely 与 Triangle。装配、复开与渲染使用 bpy 4.5.3。

```sh
export MECH_ASSET=Uziel
python tools/uziel/separate.py
python tools/owens/mechanical/assemble.py
python tools/owens/mechanical/check.py
python tools/owens/mechanical/fit_check.py
python tools/owens/mechanical/render.py
python tools/owens/master/views.py --name Uziel --mechanical
python tools/hi3d/compare_views.py art/Uziel/Hi3D --renders art/Uziel/Mechanical/renders
node tools/owens/mechanical/viewer/build.mjs
python tools/owens/static/check.py --mechanical --name Uziel
```

网页位于 tmp/uziel-assembly/。单文件预览为 tmp/Uziel-Mechanical.html。支持旋转、缩放、组装、拆解、试姿和按 R 切换四视图。

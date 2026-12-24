# Puma · 机械拆件

[Blender 工程](Puma-Mechanical.blend) · [GLB](Puma-Mechanical.glb) · [部件与轴心](parts.json) · [开口位置](sockets.json) · [背板](renders/panel.png) · [液压机构](renders/hydraulic.png) · [臂架](renders/link.png)

![Puma 装配](renders/Puma.png)

## 结构

从[原始 GLB](../Hi3D/README.md#母版验收)的独立副本分出主壳，剔除三片共 840 面的浮壳。保留外表逐角 UV、两张 8K 图和原有金属磨损。装配含 20 个切开封口的壳体、17 个轴套与固定销、2 个缸筒及 2 根活塞杆。

上身分出中央圆盖、带两根弯管的后背板、腰部转盘和两套三轴臂架。按每个管口的唇缘标定上下短管中心。两肩各六孔按上排至下排、由内至外编号，使用孔壁内侧截面校正坐标。加上中央下喷口共 17 处挂点。[第二关实机片段](../Research/README.md#第二关实机核对)可见右臂放电，不能据此把 PPC 指定到上下某一管。

膝盖下缘和踝盖上缘沿曲面切分，保留前导轨。清除与胫甲连死的液压件，按销距重做两套伸缩机构。上销与缸筒挂在大腿，下销与杆挂在胫甲，动作中分别跟踪另一端的销轴。

## 轴心标定

下表以 Blender 坐标乘 1000 记录。向前为负 Y，驾驶员左为正 X。按重建模型的轴盖和边缘测量，左右轴心沿 X 镜像，原书未标实际尺寸。

| 位置 | X 绝对值 | Y | Z |
| --- | ---: | ---: | ---: |
| 肩 | 369.2 | 24.1 | 258.75 |
| 肘 | 426.8 | −69.35 | 141.7 |
| 腕 | 426.8 | −128.5 | 64.7 |
| 髋 | 193 | 43.3 | 44.8 |
| 膝 | 193 | 132.9 | −115.6 |
| 踝 | 193 | −2.7 | −323.8 |
| 上销 | 193 | 150 | −121 |
| 下销 | 193 | 23 | −266 |

## 复检

Blender 4.5.3 复开工程并导回 GLB。共 41 个封闭件，2,026,956 个三角面。检查边配对、体积、退化、顶点、轴心、层级和打包贴图。网页与单文件分别复检装配、拆解、试姿、缸杆联动、复位和触屏操作。

在仓库根目录执行。拆件使用 NumPy、SciPy、Shapely 与 Triangle。装配、复开与渲染使用 bpy 4.5.3。

```sh
export MECH_ASSET=Puma
python tools/puma/separate.py
python tools/owens/mechanical/assemble.py
python tools/owens/mechanical/check.py
python tools/owens/mechanical/render.py
node tools/owens/mechanical/viewer/build.mjs
python tools/owens/static/check.py --mechanical --name Puma
```

网页位于 tmp/puma-assembly/。单文件预览为 tmp/Puma-Mechanical.html。支持旋转、缩放、组装、拆解、试姿和按 R 切换四视图。

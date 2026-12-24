# Cougar · 机械拆件

[机械工程](Cougar-Mechanical.blend) · [GLB](Cougar-Mechanical.glb) · [轴心与层级](parts.json) · [肩部和背部挂点](sockets.json) · [背部喷射单元](renders/panel.png) · [液压机构](renders/hydraulic.png) · [悬臂近景](renders/link.png)

![Cougar 装配](renders/Cougar.png)

## 结构和调整

使用[未压缩母版](../Hi3D/README.md#母版验收)的主壳，剔除脚旁和左臂下口边的两片浮壳。原有外表保留逐面 UV 和两张内嵌 8K 图。机顶圆盖、腰盘、背部双灯及喷射单元可分离，切面避开后下方喷管。两侧各有肩、肘、腕三轴和两个短管。两臂四个管口按各自唇缘的中心定位。两肩共八个孔按孔壁截面从内到外编号，中央下喷口在 Jet 上。以上十三处均为复建模型的几何位置，武器分配待核。

沿膝轴盖下缘和踝盖上缘分离后折腿。切除胫甲后方粘死的活塞，保留前导轨。上销与筒体在大腿上，下销与杆在胫甲上。转动时两个刚体分别追踪对面的销轴。活塞杆伸入筒内，两件长度保持恒定。

以 Blender 坐标的千分之一为单位，向前为负 Y，驾驶员左为正 X。单腿横向偏移为 189。根据两侧外露轴盖标定髋、膝、踝的 (Y, Z) 为 (44.75, 59.25)、(134.5, −109.1)、(−5.2, −324)。上销为 (147, −115)，下销为 (19, −265)。原书没有提供实际机械尺寸。

## 复检

全机 41 件共 2,011,676 个三角面。Blender 4.5.3 复开工程并重新导入 GLB，检查封闭、正体积、非退化、顶点、贴图摘要、层级与轴心。拆解模式检查全部包围盒。试姿模式检查关节角度、上下销、缸杆共轴、行程和复位。动画导出后另检动态净空。

在仓库根目录执行。拆件使用 NumPy、SciPy、Shapely 与 Triangle。装配、复开与渲染使用 bpy 4.5.3。

```sh
export MECH_ASSET=Cougar
python tools/cougar/separate.py
python tools/owens/mechanical/assemble.py
python tools/owens/mechanical/check.py
python tools/owens/mechanical/render.py
node tools/owens/mechanical/viewer/build.mjs
python tools/owens/static/check.py --mechanical --name Cougar
```

网页位于 tmp/cougar-assembly/。单文件预览为 tmp/Cougar-Mechanical.html。支持旋转、缩放、组装、拆解、试姿和按 R 切换四视图。

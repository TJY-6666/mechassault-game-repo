# Hackman · 机械拆件

[原模和图卡](../Hi3D/README.md) · [机械工程](Hackman-Mechanical.blend) · [GLB](Hackman-Mechanical.glb) · [40 件轴心、层级与网格检查](parts.json) · [肩舱顶盖](renders/panel.png) · [液压联动机构](renders/hydraulic.png)

![Hackman 装配图](renders/Hackman.png)

## 修整范围

- 从本机未压缩原模重新分件，保留原始 UV 接缝和两张内嵌 8K JPEG。每个侧舱各有三个圆环和两个六角口。十个开口仅作为几何定位点，不能凭外形判定哪一个属于 Gauss Rifle 或 Crossbow SRM。
- 原始顶盖各有三处黄环投影。初次整片修正会盖住边角螺钉。最终仅对三角面与六个圆形区域相交的部分重排 UV，机体左侧 182 面、右侧 414 面。填补区沿用原始图集中的两块无标记金属表面，颜色和材质贴图共用同一组面角坐标。取样检查顶面共 329,934 处，未检出黄色。六个前端圆环各有 42% 至 50% 的采样点符合相同的黄色判据。
- 髋、膝和踝以本机的两侧轴盖标定。肩轴切面避开贴近右侧的后盖。拆除粘在两腿前方的原始活塞和原轴套内部的两片残壳，重建销轴、筒体和杆。上销与大腿连接，下销与胫甲连接。转动时缸杆轴线追踪相对销轴，杆端伸入缸筒，零件不做拉伸。
- Blender 坐标以 X 正方向为驾驶员左侧，Y 负方向朝前。以母版单位的千分之一计，单腿横向偏移为 209。髋、膝、踝的纵深与高度分别为 (0.56, 74.42)、(195.73, −10.14)、(−76.4, −396.7)。上销和下销为 (133, −32.5) 与 (55.4, −176.5)。这些是建模测量值，原书未提供关节尺寸。

## 复建与复检

40 件共 2,028,336 个三角面。复开 Blender 4.5.3 工程和重新导入的 GLB，验证封闭、正体积、非退化、顶点位置、层级、局部包围盒、轴心和贴图摘要。展开时所有包围盒互不相交，试姿时检查缸杆共轴、销轴位置、行程和复位。实际动作净空另在四级动画上复测。

在仓库根目录运行。拆件依赖 NumPy、SciPy、Shapely 和 Triangle。检查顶板取色还需 Pillow 和母版构建提取的原始贴图。装配、复开工程和渲染需要 bpy 4.5.3。

```bash
export OWENS_VARIANT=Hackman
python tools/hackman/separate.py
python tools/hackman/check_paint.py
python tools/owens/mechanical/assemble.py
python tools/owens/mechanical/check.py
python tools/owens/mechanical/render.py
node tools/owens/mechanical/viewer/build.mjs
python tools/owens/static/check.py --mechanical --name Hackman
```

在线目录为 tmp/hackman-assembly/，单文件为 tmp/Hackman-Mechanical.html。打开后从组装切换至展开和试姿，按 R 对照四视图。已通过桌面与手机浏览器复测，离线和在线版本的模型和四张原图与归档文件逐字节一致。

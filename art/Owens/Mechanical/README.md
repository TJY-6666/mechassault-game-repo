# Owens · 机械拆件

[Blender 4.5.3](Owens-Mechanical.blend) · [GLB](Owens-Mechanical.glb) · [轴心、父件与尺寸](parts.json) · [肩舱顶板](renders/panel.png) · [液压特写](renders/hydraulic.png) · [静态原件](../Hi3D/README.md)

![复开工程后的装配状态](renders/Owens.png)

## 修整范围

从原件的副本移除三个悬空碎片，共 226 面。两侧肩舱顶板的六处黄圈误投影取同侧顶盖的干净漆面重新映射，保留正面金属圈、侧面的橙色斜纹和原始两张 8K JPEG。两侧各有三个圆口和两个六边形端盖。它们是几何件，具体武器与开口的对应关系[尚未核实](../Research/README.md)。

沿腰、双肩、膝和踝的结构分缝切开并封口。原壳分为 23 件。另做腰部转盘、两侧肩髋膝踝轴、上下销、缸筒与活塞杆共 17 件。反折膝保留两侧导轨，去除原来粘住的中央杆。每根新缸筒长为静态销距的 65.5%，杆长为 56%，轴线分别从两端销心求解。零件在装配状态下有意套接。尺寸均为模型单位，无官方实尺换算。Blender 的 +X 为驾驶员左方，−Y 朝前，+Z 朝上。GLB 对应 +X、+Z、+Y。

## 复检

40 件共 2,020,014 个三角面。重新打开工程和导回 GLB，复核每件闭合、正体积、轴心、层级、顶点与两张贴图摘要。浏览器展开状态检查 40 件的包围盒两两分开。试姿检查双侧杆件对准和套接。A 组装，E 拆开，P 试姿，R 对照原始四图。试姿仅供关节检查。

在仓库根目录按顺序运行。几何环境需要 NumPy、SciPy、Shapely 和 triangle。带 bpy 的步骤使用 Blender 4.5.3 的 Python 环境。

```bash
python tools/owens/mechanical/separate.py
python tools/owens/mechanical/assemble.py
python tools/owens/mechanical/check.py
python tools/owens/mechanical/render.py
node tools/owens/mechanical/viewer/build.mjs
python tools/owens/static/check.py --mechanical
```

发布目录为 `tmp/owens-assembly/`，离线单文件为 `tmp/Owens-Mechanical.html`。检查脚本用 Playwright 驱动 Chromium，对照源文件摘要、网页和离线版，并测试手机布局、缩放和触屏。

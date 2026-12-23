# Hackman · 游戏模型与碰撞体

[Blender 工程](Hackman-LODs.blend) · [机械高模](../Mechanical/README.md) · [八向轮廓数据](stats.json) · [背面](renders/back.png) · [臂舱近景](renders/pod.png)

![近景游戏模型](renders/LOD0.png)

| 文件 | 三角面 | 嵌入贴图 | 平均轮廓 IoU | 查看 |
| --- | ---: | ---: | ---: | --- |
| [LOD0](LOD0/Hackman-LOD0.glb) | 97,440 | 3 × 4096² | 99.87% | [近景](renders/LOD0.png) |
| [LOD1](LOD1/Hackman-LOD1.glb) | 49,212 | 3 × 2048² | 99.77% | [中景](renders/LOD1.png) |
| [LOD2](LOD2/Hackman-LOD2.glb) | 20,312 | 3 × 1024² | 99.63% | [远景](renders/LOD2.png) |
| [LOD3](LOD3/Hackman-LOD3.glb) | 8,820 | 3 × 512² | 99.24% | [最远](renders/LOD3.png) |
| [27 个凸包](Collision/Hackman-Collision.glb) | 2,484 | 无 | — | 预览中开启「碰撞体」 |

四级各用一个材质，颜色、遮蔽粗糙金属合图和切线法线分别烘焙。螺丝和漆面磨损主要靠贴图，给圆环、六边形端盖和液压缸杆留出更高的几何比例。保留 40 个轴心，将 13 个固定件的可见几何并入所属父件，共 27 个独立活动组。碰撞文件的 UCX 网格仅用于碰撞代理，未做引擎内物理调试。

为保留缸筒与胫甲的活动间隙，缸筒横向半径收小 10%，保留销心与杆长。各级低模脚掌按 LOD0 在 171 个俯仰角上的支撑面校正。

对六个前端环的可见涂色做了[逐级取样](rings.json)。按每个环的三角面面积加权，24 组测量的黄色占比在 32.88% 至 35.27% 之间。此比例包含内壁与边缘，用来查验减面和烘焙后是否丢色。顶盖修补区沿用机械高模的 UV 结果。

复开工程核对五个集合与 12 张打包图。读取实际 GLB 检查节点变换、闭合、凸性、单位法线、正交切线、UV 与面数。每 45° 取一张正交投影，计算与静止拆件高模的遮罩交并比。最低单向 99.19%。此值只衡量外轮廓，近景仍要核对舱口和液压细节。

## 重建与复测

在仓库根目录运行。减面与烘焙依赖见 [Uller 工具](../../../tools/uller/lod/requirements.txt)，还需 C++17 与 OpenMP。studio.py 在 bpy 4.5.3 中运行。检查页面需 Chromium 与 Python Playwright。

```bash
export OWENS_VARIANT=Hackman
python tools/owens/lod/prepare.py
python tools/owens/lod/bake_maps.py
python tools/owens/lod/export_models.py
python tools/owens/lod/studio.py
python tools/hackman/check_rims.py
node tools/mech-lod/validate.mjs Hackman 40 27 27
node tools/mech-lod/viewer.mjs Hackman
python tools/mech-lod/check.py Hackman http://127.0.0.1:3000/hackman/lod/
```

将 `tmp/hackman-game/` 部署到最后一行对应的目录后执行浏览器复检。验证四级与高模的实际下载字节、分屏、碰撞体、线框和手机布局。工程默认只打开 LOD0，切换时请逐个开启集合。

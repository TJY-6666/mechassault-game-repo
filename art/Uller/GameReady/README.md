# Uller · 游戏版与 LOD

[高模原图](../Mechanical/renders/Uller.png) · [近景](renders/LOD0.png) · [左臂双短口](renders/port.png) · [肩塔背板](renders/back.png) · [Blender 工程](Uller-LODs.blend) · [测量数据](stats.json)

源文件为通过拆件审核的 [49 件机械高模](../Mechanical/Uller-Mechanical.glb)。原件和原始 8K 贴图保持不变。以下每份 GLB 独立包含模型、材质和贴图。Blender 4.5 工程默认显示 LOD0，在大纲视图中按集合切换显示器与相机开关，每次启用一级。Collision 集合以线框显示。

| 模型 | 同机位渲染 | 三角面 | 渲染顶点 | GLB 大小 | 贴图 | 估算显存 | 平均轮廓重合率 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [拆件高模](../Mechanical/Uller-Mechanical.glb) | [原图](../Mechanical/renders/Uller.png) | 2,014,326 | 1,094,407 | 59.46 MiB | 2 × 8K | 682.7 MiB | 基准 |
| [LOD0](LOD0/Uller-LOD0.glb) | [近景](renders/LOD0.png) | 94,968 | 74,119 | 36.00 MiB | 3 × 4K | 256 MiB | 99.91% |
| [LOD1](LOD1/Uller-LOD1.glb) | [中景](renders/LOD1.png) | 47,558 | 41,120 | 12.63 MiB | 3 × 2K | 64 MiB | 99.84% |
| [LOD2](LOD2/Uller-LOD2.glb) | [远景](renders/LOD2.png) | 19,178 | 19,381 | 4.41 MiB | 3 × 1K | 16 MiB | 99.59% |
| [LOD3](LOD3/Uller-LOD3.glb) | [极远景](renders/LOD3.png) | 8,222 | 9,517 | 1.56 MiB | 3 × 512 | 4 MiB | 99.02% |

显存按各级单独加载、每像素 RGBA8 和完整 mip 链估算，仅计贴图。引擎压缩格式、缓存和重复纹理实例都会影响实测值。网页会缓存看过的等级，加载高模对照时占用更高。顶点数包含 UV 接缝。

## 查看与导入

从仓库根目录运行以下命令。网页默认显示 LOD0。选择精度后按「对比高模」同步旋转、缩放和平移。窄屏上方为高模，宽屏左侧为高模。可切换线框和青色碰撞体，下载按钮保存当前精度的 GLB。

```sh
npm ci
npm run lod
python3 -m http.server 3000 --bind 0.0.0.0 --directory tmp/uller-game
```

- 保留高模的中立姿势、尺寸、49 个局部坐标系和父子关系。glTF 以 +Y 为上、+Z 为前。各级共用相同节点名，导入时保留空节点。Blender 工程用集合名前缀区分各级。
- 依照零件分配减面预算，优先保留炮口内圈、肩塔、双臂武器口、膝踝和脚部边缘。固定轴套、连杆、螺栓等网格并入所附的刚性部件，保留原节点作定位。每级有 25 个可绘制网格、1 个材质。LOD2 起省略背板独立小螺栓，LOD3 的格栅、漆面划痕和圆口边缘在近看时会变软或显棱角。
- 各级重新展开 UV，分别从同名高模部件投射，避免把邻件烘到一起。BaseColor 使用 sRGB JPEG，切线空间法线使用 +Y PNG，ORM 使用线性 PNG，红通道为局部遮蔽、绿为粗糙度、蓝为金属度。只烘焙零件自身的遮蔽，强度 0.42。原件无独立发光材质。各级的贴图和切线应配套使用。
- [独立碰撞模型](Collision/Uller-Collision.glb) 含 23 个凸包，共 2,116 个三角面。网格名带 UCX_ 前缀。按节点对应到运动部件，使用引擎的凸体碰撞配置。凸包覆盖外形，内部轴件和螺栓省略，炮口等凹处会被填平。
- 此目录保留静态分层模型。另见[机械骨架与液压联动](../Rig/README.md)。引擎内按屏占比切换的阈值仍需结合实际镜头验证。

## 检查与复建

在 Chromium 中用 Three.js 对整机单独绘制，关闭线框和碰撞叠加。单次渲染的绘制调用数从 142 降至 25，材质从 7 减至 1。启用碰撞叠加另加 23 次。Khronos glTF Validator 检查四个等级和碰撞文件均无错误或警告，保留定位空节点的提示。

`npm test` 检查面数、嵌入贴图、材质和层级。下列 audit.py 还会从导出文件逐网格检查索引、缝合接缝后的封闭性、绕序、零面积面、切线、凸包体积和图片解码。以 1024 × 1024 正交投影每 45° 采样一次水平轮廓，逐视角计算与高模像素掩膜的交集面积除以并集面积，然后取平均。该指标只测外形及可见通孔，表面细节需看同角度渲染。

在副本中重建会覆盖游戏版产物。使用 Linux、Python 3.11 独立虚拟环境、支持 OpenMP 的 g++ 和 Blender 4.5.3。中间文件在 tmp/uller-lod。仅复核已提交的模型时，安装依赖、创建缓存目录、编译共享库后可直接运行 audit.py。

```sh
w=tools/uller/lod
python3 -m pip install -r "$w/requirements.txt"
mkdir -p tmp/uller-lod
g++ -O3 -ffast-math -fopenmp -std=c++17 -fPIC -shared "$w/transfer.cpp" -o tmp/uller-lod/bake.so
python3 "$w/reduce.py"
python3 "$w/charts.py"
OMP_NUM_THREADS=4 python3 "$w/bake.py" 0 1 2 3
python3 "$w/export.py"
python3 "$w/audit.py"
blender -b --factory-startup --python-exit-code 1 -P "$w/studio.py"
npm test
npm run lod
```

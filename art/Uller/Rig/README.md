# Uller · 机械骨骼与液压联动

[Blender 4.5.3 工程](Uller-Rig.blend) · [转腰抬臂](renders/aim.png) · [臂部销轴](renders/arm.png) · [腿部支柱](renders/leg.png) · [下蹲](renders/squat.png) · [抬脚](renders/step.png)

![Uller 转腰抬臂](renders/aim.png)

## 预览

网页载入 LOD0 后循环播放 12 秒的绑定检查。拖动旋转，滚轮缩放，右键平移。空格暂停，方向键逐帧前后移动，B 开关骨骼，R 复位。点击「臂部液压」或「腿部液压」跟踪选中一侧的销轴。播放中会跳到对应段落，暂停时保留当前帧。金色线段连接液压件两端的销轴，百分比为两点间距相对首帧的变化。

| 时间 | 检查重点 |
| --- | --- |
| 0–3 秒 | 腰部独立转向，左右肩交替抬升 |
| 3–6 秒 | 臂舱俯仰、两侧悬挂行程、四个口的独立后坐 |
| 6–9 秒 | 骨盆下沉，膝踝折叠，足底保持接地 |
| 9–12 秒 | 左脚抬起前送、落回原位、恢复中立姿势 |

从仓库根目录执行。只对外提供生成的预览目录。无服务器时可执行 `npm run rig -- --offline`，生成内嵌模型和贴图的 `art/Uller/Rig/Inspect.html`，使用支持 WebGL 2 和本地文件的浏览器。

```sh
npm ci
npm run rig
python3 -m http.server 3000 --bind 0.0.0.0 --directory tmp/uller-rig
```

## 模型与挂点

[已通过的四级静态 LOD](../GameReady/README.md)和高模保持原样。四级绑定模型使用相同的骨骼层级、逆绑定矩阵与采样动作。每级一个蒙皮网格、一个材质和三张原始游戏版贴图。每个顶点只有一个 100% 权重，单个三角形的三个顶点受同一根骨骼控制。动画只使用平移与旋转。

| 绑定模型 | 三角面 | 贴图分辨率 |
| --- | ---: | ---: |
| [LOD0](Uller-Rig-LOD0.glb) | 95,672 | 4096 |
| [LOD1](Uller-Rig-LOD1.glb) | 47,958 | 2048 |
| [LOD2](Uller-Rig-LOD2.glb) | 19,386 | 1024 |
| [LOD3](Uller-Rig-LOD3.glb) | 8,350 | 512 |

Blender 中共 48 根骨骼。导出的 42 个节点包含 Root、26 根带权重的骨骼和 15 个挂点。脚部 IK 控制器和四个跟踪目标保留在 Blender。GLB 烘焙了约束的结果。左右按驾驶员视角，GLB 的 +Y 朝上、+Z 朝前、+X 朝机体左侧。单位沿用源文件，没有设定实车高度。

- 四个 Socket.Mount 随臂舱，四个 Socket.Muzzle 随相应的上下口后坐。GLB 挂点局部 +Z 朝外。
- Socket.Camera、Socket.Exhaust 以及五个 Socket.Damage 分别用于镜头、散热口和受损特效定位。以机体几何确定位置。原版武器口对应关系待核，未擅自定义导弹或跳跃喷口。
- 绑定副本恢复了合批前两根臂杆的倾角，校正端面和横销，给膝踝接合面留出转动间隙并调整内轴座。肩部升降和臂舱俯仰驱动活塞平移。小腿上原有的铸件保留，复用轴杆和销钉网格在两腿后方各装一组可伸缩支柱。缸筒和活塞分别绕膝后、踝后支点相互跟踪，靠套接长度变化完成伸缩。新增支柱使近景模型增加 704 个三角面。

## Blender 操作

在副本中编辑。工程默认显示 LOD0。切换等级时，在大纲视图只启用一个 LOD 集合的显示器和渲染开关。空格播放第 1–360 帧，361 帧重复第一帧。按 Shift + Alt + Z 显示叠加层，在姿态模式选择彩色控制器。骨骼集合 Control、Mechanism、Sockets、Targets 分别用于操作、机械结构、挂点和跟踪目标。手动试姿时先复制动作或在动作编辑器解除当前动作，避免换帧时恢复原有关键帧。

| 控制器 | 操作 |
| --- | --- |
| Root / Pelvis | 整机移动和旋转，骨盆沿本地 Y、Z 调整前后与高度 |
| Chassis | 本地 Z 左右各 30°，本地 X 俯仰各 3° |
| Shoulder.L / R | 本地 X 为 −33° 到 9°。自定义属性 stroke 可附加悬挂行程，总行程上限 0.020 |
| Pod.L / R | 本地 X 为 ±12°，控制上下口一起俯仰 |
| Upper、Lower | 本地 Y 正向后坐。右下长管上限 0.013，另外三个上限 0.005 |
| CTRL.Foot.L / R | 本地 Y、Z 放置脚部，X 控制脚掌俯仰。位置范围随骨盆变化，双段 IK 禁止拉伸。髋部 −17° 到 19°，膝部 −16° 到 12°，踝部 −5° 到 16°，均相对中立姿势 |

限位来自这份模型的几何检查，用于制作动作。绑定母版保留关节检查动作。[行走工程](../Walk/README.md)另存于副本。引擎碰撞与 LOD 自动切换仍需单独实现。

## 复核与重建

- `npm test` 读取四份 GLB，校验原始贴图字节、顶点刚性权重、四级骨骼一致性、循环闭合、接地阶段脚掌位置、炮口朝向和液压轴线。Khronos glTF Validator 对四个文件均报告零错误和零警告。
- check.py 禁用脚本后重新打开工程，在两脚共 108 组骨盆与脚控输入组合下检查 IK，抽查五帧的所有顶点，逐帧比对踝关节和目标。检查片段中最大位置差低于模型高度的百万分之一。
- clearance.py 检查 LOD0 的 37 个主要外壳和活动零件，逐帧检测三角面交叠与支点接合，排除装配时互相套接的配合面。另以 0.5° 间隔扫描双侧膝、踝的限位范围。检查覆盖本片段和单轴扫描，不能保证任意多轴组合或未来动作都无干涉。

重建使用 Blender 4.5.3 的 Python、NumPy 和仓库中的高模与静态游戏版。下列命令会覆盖绑定产物，建议在副本执行。build.py 根据脚本重新生成动作，手工调整过的工程请单独保存。clearance.py 使用同次构建在 tmp/uller-rig-data 中生成的姿态缓存。

```sh
blender -b --factory-startup --python-exit-code 1 -P tools/uller/rig/build.py
blender -b --factory-startup --python-exit-code 1 -P tools/uller/rig/check.py
blender -b --factory-startup --python-exit-code 1 -P tools/uller/rig/clearance.py
npm test
npm run rig
```

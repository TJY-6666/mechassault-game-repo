# 初代机甲与武器项目交接

## 从这里继续

当前执行[初代 18 台机甲目标](docs/MECH_GOAL.md)，交付 0 台。Owens 的[前斜图](art/Owens/concepts/README.md)已通过，[四图和生成记录](art/Owens/Hi3D/README.md)已归档。[标定工程](art/Owens/Fit/README.md)完成四段动作测试。已取回原件并完成[拆件试姿](art/Owens/Mechanical/README.md)、[四级模型与碰撞体](art/Owens/GameReady/README.md)。下步用实模轴心做刚性绑定和动作。勿重复生成。

站点首页保留 Uller 动作库。Owens 原始资料、四图与关节标定分别运行 art/Owens/concepts/preview.py、art/Owens/Hi3D/preview.py 和 tools/owens/fit/preview.py，部署到 /owens/、/owens/views/ 和 /owens/fit/。静态原件、拆件、高低模对照分别部署到 /owens/360/、/owens/mechanical/ 与 /owens/lod/。交付索引使用[构建与复测说明](tools/mech-plan/README.md)。发布目录只放预览产物。

按[制作计划](docs/PRODUCTION_PLAN.md)自动复检前斜图、四视图与三维外形，逐台推进。用户已确认 Owens 45 积分及后续同价四图任务，合计上限 765，每台只提交一次，不重试、不充值。首次实扣 45 后可用预算 720。缺证据的射口继续标待核。独立武器库、完整损毁、DLC 和引擎接入另排。

## Uller · 保留的质量基准

[Uller 机械动作库](art/Uller/Motion/README.md)有四级 GLB、18 个独立动作和默认播放 1,185 帧的 Blender 工程。运行 `npm run motion` 生成 tmp/uller-motion。[武器出口、设备与损毁](docs/ULLER_EVIDENCE.md)待查。

用户确认 Kit Fox 已完成，保留原有工程和独立的 Pulse Laser。已有 **Uller** 依据用户上传的 Prima 攻略 PDF 第 15 页中栏。[前斜图](art/Uller/concepts/README.md)和[四视图](art/Uller/Hi3D/README.md)均已通过。武器挂位待核。用户授权的单次 45 积分任务已完成，禁止重复提交。

用户已确认 Uller 整体外形，要求先修左臂和肩塔、再拆件。在副本修好两处，清除碎片，完成[高模拆件](art/Uller/Mechanical/README.md)与试姿。保留原始母版。运行 `node art/Uller/Mechanical/viewer.mjs` 后在同目录打开 Inspect.html。A 组装、E 拆件、P 试姿、R 对照。预览服务休眠后若未启动，按动作库文档重新提供 3000 端口服务。只提供生成的预览目录。

用户已通过拆件。[游戏版](art/Uller/GameReady/README.md)已生成四级 LOD、独立凸包、烘焙贴图和对照预览。运行 `npm run lod` 后用 HTTP 服务提供 tmp/uller-game。LOD0 共 94,968 面，保留 49 个节点，其中 25 个带网格。用户已通过减面与 LOD。

用户已通过 [Uller 刚性绑定](art/Uller/Rig/README.md)。四级绑定副本共用 42 个导出骨骼节点，LOD0 增加后腿支柱后为 95,672 面。打开 Uller-Rig.blend 操作脚部 IK、肩与臂舱、腰部和后坐控制器。保留检查动作，制作正式动作时另存。运行 `npm run rig` 后只提供 tmp/uller-rig 目录。网页可跟踪左右臂、腿部销轴，B 开关骨骼。

独立的 [Uller 平地行走](art/Uller/Walk/README.md) 仍可使用。四级 GLB 和独立的 Uller-Walk.blend 都有 Walk Forward 与 Walk In Place。2 秒一个循环，左脚第 1 帧落地，右脚第 31 帧落地。已复检两段动作、全掌支撑、液压及外壳间隙。运行 `npm run walk`，通过 HTTP 提供 `tmp/uller-walk`。页面可播放 12 秒有声样片。修改脚本曲线后要重建动作和样片。引擎接入、坡面适配和损毁仍待做。

[资料与版本](docs/ASSET_PRODUCTION.md) · [机甲](docs/MECH_INVENTORY.md) · [武器](docs/WEAPON_INVENTORY.md) · [进度](docs/PROGRESS.md)

## 仓库已有工程

废土 Kit Fox 的高模拆件、刚性绑定和行走样片已完成，步态待审核。Pulse Laser 仍为独立的外观模型。以下工程仅作项目记录，不能证明原版武器位置。

1. 先看 [12 秒行走样片](art/KitFox/Walk/KitFox-Walk.mp4)。第 4–7 秒看侧面重心转移，第 7–9 秒看脚掌着地和液压杆伸缩。
2. 要调整动作，打开 [KitFox-Walk.blend](art/KitFox/Walk/KitFox-Walk.blend)。使用 Blender 4.5.3 LTS，按空格播放，按 Shift + Alt + Z 显示骨架叠加层。[操作说明](art/KitFox/Walk/使用说明.txt)介绍了动作切换与时间轴。
3. 要检查武器外观，打开 [PulseLaser.blend](art/PulseLaser/PulseLaser.blend) 或 [PulseLaser.glb](art/PulseLaser/PulseLaser.glb)。

## 区分三个 Kit Fox 版本

| 路径 | 用途 |
| --- | --- |
| [art/KitFox/Walk/](art/KitFox/Walk/) | **当前动画母版**。保留原件，改动步态或制作实时版本时另存副本。 |
| [art/KitFox/Hi3D/](art/KitFox/Hi3D/) | 四视图、提示词、原始静态 GLB 和带贴图的 Blender 文件。后两者是重建脚本的输入。文件名带 `-web` 的 GLB 仅供静态预览。 |
| [art/KitFox/KitFox.blend](art/KitFox/KitFox.blend) | 早期造型研究，可手动摆姿。此版本与废土版骨架不同。 |

保留已有[概念图](art/KitFox/concepts/KitFox-Wasteland-01.png)和[重建输入](art/KitFox/Hi3D/)。未授权新的付费任务。

## 动作与导出

- **结构**　12 个主体件、14 个关节与液压组件、17 根骨骼。每件刚性装甲由一根骨骼驱动。动作已烘焙，修改膝角时同步检查 `Ram` 和 `Slide` 两段液压骨。
- **节拍**　30 帧/秒，第 1 帧左脚落地，第 31 帧右脚落地，约 4 帧后机身下沉承重。第 1–60 帧组成两步，第 61 帧是下一轮的起点。
- **位移**　Blender 的 `Forward` 动作沿负 Y 前进，`In place` 保持根骨原地。导出的 [GLB](art/KitFox/Walk/KitFox-Walk.glb) 只包含 `KitFox_HeavyWalk` 刚性节点动作，沿正 Z 每 2 秒前进 4.26 米。将来交给控制器驱动时要抵消 `Travel` 的前移，避免重复移动。
- **精度**　当前模型含 2,026,310 个三角面和两张 8192 × 8192 贴图。减面、LOD 和碰撞体尚未制作。样片中的场景、扬尘和声音由独立脚本生成，Blender 工程使用跟拍摄影棚。

## 预览与重建

从新克隆的仓库根目录执行 `npm ci`、`npm run viewers`，再打开 `art/KitFox/Walk/Inspect.html`。空格暂停，方向键逐帧检查。六个预览入口见 [README](README.md)。`npm test` 校验 Uller 绑定、拆件、游戏版和碰撞 GLB、早期静态机甲和独立武器。

[行走制作脚本](tools/kf-walk/README.md)包含拆件、步态求解、骨架烘焙、导出和渲染流程。重建会覆盖同名文件，请在副本中执行。`glb.py` 读取上一次脚本烘焙的矩阵，手动编辑 Blender 关键帧后需先更新烘焙数据或直接从 Blender 导出。

## 新对话提示词

```text
请用中文继续工作，先说明使用的技能、MCP 和工具，核对 git status 与用户改动。
阅读 README.md、HANDOFF.md、docs/PROGRESS.md 和 art/KitFox/Walk/使用说明.txt。
Kit Fox 已完成，请勿重做。Uller 骨骼绑定已通过，已交付 18 个动作。先读 docs/MECH_GOAL.md、docs/PROGRESS.md 和当前机体记录，按计划成批推进，不要逐工序询问或重复提交 Hi3D。
攻略原图与已确认的前斜图在 art/Uller/concepts/。四张独立图与检查记录在 art/Uller/Hi3D/。
记录来源、版本、页码或时间码。数量与位置分开。排除二代与改版，另列 DLC。
不要自拟名称或设计。不恢复废弃原型，不修改已有母版。执行当前任务的[积分约定](docs/MECH_GOAL.md#续接与预算)。
```

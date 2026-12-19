# Kit Fox 与 Pulse Laser 项目交接

## 从这里继续

当前主线是 **Hi3D 废土版 Kit Fox**。第一阶段已经完成高模拆件、刚性绑定和行走样片，步态等待审核。Pulse Laser 是独立的外观模型，尚未装配到机甲上。仓库目前只包含模型、动画和配套工具，游戏引擎尚未选定。

1. 先看 [12 秒行走样片](art/KitFox/Walk/KitFox-Walk.mp4)。第 4–7 秒看侧面重心转移，第 7–9 秒看脚掌着地和液压杆伸缩。
2. 要调整动作，打开 [KitFox-Walk.blend](art/KitFox/Walk/KitFox-Walk.blend)。使用 Blender 4.5.3 LTS，按空格播放，按 Shift + Alt + Z 显示骨架叠加层。[操作说明](art/KitFox/Walk/使用说明.txt)介绍了动作切换与时间轴。
3. 要检查武器外观，打开 [PulseLaser.blend](art/PulseLaser/PulseLaser.blend) 或 [PulseLaser.glb](art/PulseLaser/PulseLaser.glb)。

## 区分三个 Kit Fox 版本

| 路径 | 用途 |
| --- | --- |
| [art/KitFox/Walk/](art/KitFox/Walk/) | **当前动画母版**。保留原件，改动步态或制作实时版本时另存副本。 |
| [art/KitFox/Hi3D/](art/KitFox/Hi3D/) | 四视图、提示词、原始静态 GLB 和带贴图的 Blender 文件。后两者是重建脚本的输入。文件名带 `-web` 的 GLB 仅供静态预览。 |
| [art/KitFox/KitFox.blend](art/KitFox/KitFox.blend) | 早期造型研究，可手动摆姿。此版本与废土版骨架不同。 |

视觉方向以[废土概念图](art/KitFox/concepts/KitFox-Wasteland-01.png)和[四视图](art/KitFox/Hi3D/)为准。保留磨损橙漆、厚重装甲、反关节、外露液压杆和不对称武器舱。后续新增机甲时，先审核概念图，再准备正、背、左、右四张独立全身图。已有文件可以直接使用，新的付费 Hi3D 任务需单独确认。

## 动作与导出

- **结构**　12 个主体件、14 个关节与液压组件、17 根骨骼。每件刚性装甲由一根骨骼驱动。动作已烘焙，修改膝角时同步检查 `Ram` 和 `Slide` 两段液压骨。
- **节拍**　30 帧/秒，第 1 帧左脚落地，第 31 帧右脚落地，约 4 帧后机身下沉承重。第 1–60 帧组成两步，第 61 帧是下一轮的起点。
- **位移**　Blender 的 `Forward` 动作沿负 Y 前进，`In place` 保持根骨原地。导出的 [GLB](art/KitFox/Walk/KitFox-Walk.glb) 只包含 `KitFox_HeavyWalk` 刚性节点动作，沿正 Z 每 2 秒前进 4.26 米。将来交给控制器驱动时要抵消 `Travel` 的前移，避免重复移动。
- **精度**　当前模型含 2,026,310 个三角面和两张 8192 × 8192 贴图。减面、LOD 和碰撞体尚未制作。样片中的场景、扬尘和声音由独立脚本生成，Blender 工程使用跟拍摄影棚。

## 预览与重建

从新克隆的仓库根目录执行 `npm ci`、`npm run viewers`，再打开 `art/KitFox/Walk/Inspect.html`。空格暂停，方向键逐帧检查。四个预览入口见 [README](README.md)。`npm test` 只校验早期静态机甲和独立武器。

[行走制作脚本](tools/kf-walk/README.md)包含拆件、步态求解、骨架烘焙、导出和渲染流程。重建会覆盖同名文件，请在副本中执行。`glb.py` 读取上一次脚本烘焙的矩阵，手动编辑 Blender 关键帧后需先更新烘焙数据或直接从 Blender 导出。

## 新对话提示词

```text
Continue the Kit Fox and Pulse Laser asset project at
https://github.com/TJY-6666/mechassault-game-repo.

Reply in Chinese. State which skills you will use, check git status, then read
README.md, HANDOFF.md and art/KitFox/Walk/使用说明.txt. Preserve existing edits.

The active master is art/KitFox/Walk/KitFox-Walk.blend. Review the walk video
and animated GLB in that folder. Keep the static Hi3D source, its four input
views and the independent Pulse Laser model intact. Preserve the weathered
orange armor, reverse knees, moving hydraulics and heavy foot contacts.
Use separate copies for experiments. Do not start paid generation jobs.

The first walk is awaiting review. Address any gait feedback first. If the
next task is engine selection, compare Unreal Engine 5 and Unity for a PC
third-person mech prototype using the actual assets. Cover Blender import,
rigid-node animation, root motion, independent torso aiming, destructible
scenery, performance and iteration time. Separate measured results from
estimates. Present a recommendation before starting engine-specific work.
```

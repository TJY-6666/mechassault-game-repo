# RIFTGUARD 与废土版 Kit Fox

## 当前进度

游戏和机甲动画是两条独立的工作线。下载仓库后用 Edge 或 Chrome 打开根目录的 `RIFTGUARD.html`，可以离线试玩现有游戏。机库中可选的是 Rook、Kite、Anvil 和 Vesper。废土版 Kit Fox 已完成第一阶段的拆件、绑定和行走样片，等待审核，尚未加入游戏。

## 先确认模型版本

| 文件 | 用途 |
| --- | --- |
| [行走审核视频](art/KitFox/Walk/KitFox-Walk.mp4) | 12 秒，含落脚声。第 4–7 秒是侧面，第 7–9 秒是腿部特写 |
| [动画母版](art/KitFox/Walk/KitFox-Walk.blend) | Blender 4.5.3 LTS，12 个主体件、14 个关节和液压组件、17 根骨骼，含前进和原地两套动作 |
| [行走动画 GLB](art/KitFox/Walk/KitFox-Walk.glb) | 以刚性节点记录单个前进循环，动画名为 `KitFox_HeavyWalk` |
| [动作与操作说明](art/KitFox/Walk/使用说明.txt) | 关键帧、骨骼、动作切换和预览快捷键 |
| [Hi3D 静态原模与四视图](art/KitFox/Hi3D/) | 拆件前的高模和建模输入，保留作源文件 |
| [早期造型研究](art/KitFox/KitFox.blend) | 与废土版不同的早期设计 |
| [脉冲激光外观研究](art/PulseLaser/) | 独立的武器模型，尚未装配 |
| [行走制作脚本](tools/kf-walk/README.md) | 从静态高模重建关节、步态、Blender 工程及样片 |

## 本地检查

使用 Node.js 24 和 npm。在全新克隆的仓库根目录运行以下命令。

```powershell
npm ci
npm run viewers
npm run build
node art/validate.mjs
node --test qa/nav.test.mjs
npm test
```

打开 `art/KitFox/Walk/Inspect.html` 检查动作。空格暂停，左右方向键逐帧，拖动旋转视角。预览文件由脚本生成，首次克隆时运行一次 `npm run viewers` 即可。浏览器测试需要本机有 Edge 或通过 `CHROME` 指定浏览器可执行文件。

## 接入时需要注意

- 第一阶段为高模审核版，约 203 万个三角面，两张 8K 贴图。建议把游戏用减面版另存，保留源文件。保留磨损橙漆、重型金属结构、反关节轮廓和膝外侧的液压杆。
- 30 fps，第 1–60 帧是两步，第 61 帧是下个循环起点。基准速度每秒 2.13 米，走完一轮前进 4.26 米。左右脚分别在第 1 和第 31 帧着地。第 5 和第 35 帧附近检查机身承重下沉。
- Blender 工程沿负 Y 前进，导出 GLB 沿正 Z 前进，游戏角色面向负 Z。处理模型朝向并校验左右侧。让控制器负责位移时，先移除或抵消 `Travel` 的前移，再按实际移动距离驱动步相，防止重复位移和循环回跳。
- `src/mech.js` 目前按固定顺序加载四台机甲和两种非玩家单位，使用自己的部件层级驱动动画。接入新模型时应保留 GLB 的动画数据并单独适配，避免影响旧机甲和敌人。底盘参数在 `src/data.js`，机库在 `src/hangar.js`，战斗在 `src/battle.js`。
- 上一步的武器、废土布景、扬尘和声音没有自动接入游戏。演示片的环境和声音由制作脚本生成，Blender 工程使用跟拍摄影棚。

## 新对话提示词

如有步态反馈，优先处理反馈。下面这段适用于希望继续做可驾驶测试的情况。

```text
请用中文继续我在 https://github.com/TJY-6666/mechassault-game-repo 的 RIFTGUARD 项目。先说明会使用哪些技能，检查当前工作区和 git status，阅读 HANDOFF.md、README.md 及 art/KitFox/Walk/使用说明.txt。保留我的本地修改，优先使用已有文件。

这次做第二阶段的可驾驶测试。以 art/KitFox/Walk/KitFox-Walk.blend 和同目录动画 GLB 为母版，另存一份适合实时运行的废土版 Kit Fox。保留磨损的橙色装甲、反关节、液压杆和沉重落脚感。沿用现有 Three.js 项目，先做可独立启动的第三人称试走场，支持 WASD 移动、转向、起步、停步和鼠标环绕。处理正负 Z 朝向、根位移和步频，避免滑步与循环回跳。保留现有四台机甲和玩法，保护高模原件，不重新付费生成模型。

请实际完成实现、构建和测试。交付可直接打开的试玩入口、演示视频、优化前后面数与贴图对比，以及实测性能和测试环境。没有测到的数据请明确说明。先让我审核试走效果，再扩展战斗。
```

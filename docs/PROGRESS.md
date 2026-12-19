# 资产进度 · 研究与母版复检

**下一步是恢复手册访问。** 研究基线为 GitHub main 的 `e744c22`，云端分支 work 开始时与其一致。Windows 本地工作区未挂载。未恢复废弃原型，未改动既有模型、图像、动画或依赖声明。

| 已有项目资产 | 证据 | 仍需处理 |
| --- | --- | --- |
| 废土 Kit Fox 静态源 | [原图](../art/KitFox/concepts/KitFox-Wasteland-01.png)与四张独立输入已核图。Hi3D Blender 文件有一个主体网格，GLB 有 1,977,718 个三角面，网页压缩版面数相同 | 留作源，不能把 web 文件当低模 |
| 废土 Kit Fox 动画 | [母版第 11 帧](review/KitFox-frame11.png)、[12 秒样片](../art/KitFox/Walk/KitFox-Walk.mp4)。12 个外壳、14 个连接与液压件、17 骨，26 件均单骨满权重 | 步态待用户评价。另做实时拓扑、UV 烘焙、关节限位、瞄准、挂点、LOD、碰撞和动作库 |
| 早期静态研究 | 静态 GLB 150,176 三角面，15 个组件 | 归档保留，不作废土质量基准 |
| PL-01 Pulse Laser | [母版检查图](review/PL-01.png)。Blender 424 个实体、一个接触组、未报告开边。导出 7 个网格节点、66 个图元、15 种材质、96,240 三角面 | 静态外观，无 UV 贴图、动作、独立挂点和发射点。为武器预算上限的约 2.41 倍，按[适配方案](WEAPON_INVENTORY.md)另做副本 |

## 可复查的验证结果

- Node 24、锁文件安装、四份离线 HTML 构建通过。执行 `npm test`，两个静态导出通过，不包含步行母版。云端 Chromium 策略阻止 file://，改用临时本机 HTTP 读取原样构建的行走 HTML，模型显示、暂停和前进一帧均通过。未测其它三个查看器的交互。
- 用 Blender Python 4.5.3 LTS 只读打开静态源、行走工程和 PL-01。运行 [audit.py](../tools/kf-walk/audit.py) 和 [PL-01 检查](../art/PulseLaser/check.py)。行走母版以 Cycles 渲染第 11 帧。PL-01 图使用系统 Blender 4.3.2 中的原场景和相机，未保存回旧版。
- 两个动作各采样 1–61 帧，30 fps。前进沿 −Y 共 4.260 m。去根后循环闭合，所有骨阵与原地动作一致，容差 0.0001。支撑期第 6–30、36–60 帧的踝骨锚点最大漂移分别约 0.0021、0.0015 mm。缸杆锚点间距约 0.889–1.367 m。锚点检查不涵盖所有外壳碰撞或任意地形。
- Walk GLB 共 2,026,310 个三角面、16 个网格、75 个图元、7 个材质。两张 8192² JPEG 分别为基础色、金属度与粗糙度合图，逐张 SHA-256 和原始 GLB 相同。未见法线贴图。按 RGBA8 全部解码估计仅两张基础层约 512 MiB，未计 mipmap，不是显存实测。
- 另用 Three.js 对 GLB 的 18 条刚性节点轨道采样 61 次。沿 +Z 前进 4.260 m，左右足最低点均高于 −0.0001 m，摆动最高离地约 0.489 m。首姿世界包围盒约 5.598 × 7.955 × 4.948 m。样片视频为 H.264、1920 × 1080、30 fps、360 帧，音轨为 AAC 双声道。抽看各镜头，不代表游戏运行帧率。
- 未重新切件、重烘焙或重拍影片。依赖未入库中间缓存的 `check.py`（行走版）、`testnative.py` 未运行。现有动作检查不要求重建。

在云端仓库根目录复检（需已安装依赖）。

```sh
npm run viewers
npm test
/workspace/.kf-blender/bin/python tools/kf-walk/audit.py
```

其它电脑用 Blender 4.5.3 在新进程中运行 `blender -b --factory-startup --python-exit-code 1 -P tools/kf-walk/audit.py`。脚本会打开母版替换进程内场景，不应在有未保存编辑的会话中执行。

## 研究与审批记录

- [x] 复查[视觉基准](ART_DIRECTION.md)、实际网格、贴图、动作和 PL-01。工具检查未发现可调用的 Hi3D MCP。
- [x] 初步建立[24 个机型的索引](MECH_INVENTORY.md)、[11 种武器的索引](WEAPON_INVENTORY.md)、设备缺项、[排期与 A–J 检查表](ASSET_PRODUCTION.md)。交叉核对社区表的机型、装备数量和三级武器数据。来源 F 发布包 SHA-256 为 `af62aef8df25810f08381f39eb7446c0ae61be59b615cca2842156ddcee6b320`。
- [ ] [手册](https://ogxbox.co.uk/media/com_eshop/attachments/Mech_Assault_Strategy_Guide_2004_Book.pdf)下载遇云网络 403。收到 PDF 或配置生效后先核对书名、版本、总页数，再通读和补页码。手册和原版实机录像均未核完，不能声称全书覆盖。
- [ ] [CP-01 简报](../art/Weapons/CinderPod/Research/BRIEF.md)仅供研究。完成 A 后生成一张完整独立概念图送审。概念、四视图、付费、模型四次审批分别记录。未生成新图或模型，未上传或消耗积分。
- [ ] 连接 Hi3D 后重新读取当前 schema、面数定义、私密选项和单次报价。未验证 4K、重拓扑和当前实际费用。

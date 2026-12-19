# 初代资料来源与核查清单

当前按用户指定的 [Uller](../art/Uller/concepts/README.md) 机型卡制作。[四视图](../art/Uller/Hi3D/README.md)待审核，侧背补绘仅作建模参考。保留已完成的 Kit Fox 和独立的 Pulse Laser。进度见[清单](PROGRESS.md)，页码与配装见[图鉴索引](PRIMA_INDEX.md)。

## 证据与适用范围

| 资料 | 当前核对结果 | 限制 |
| --- | --- | --- |
| [指定攻略 PDF](https://ogxbox.co.uk/media/com_eshop/attachments/Mech_Assault_Strategy_Guide_2004_Book.pdf#page=15) | 下载并核对 Prima 初代攻略，版权页为 2004。PDF 第 15 页（印刷第 12 页）右栏列出 Kit Fox 的 Hammer Missile 和 Pulse Laser 各一 | 插图没有挂位标注。书中存在镜像排版，游戏修订号未明 |
| [MAC Launcher Field Manual](https://github.com/asbestosx/mac-launcher-releases/releases/tag/macos-v0.1.6-beta) | 发布包校验值匹配。读取 Resources/Manual/catalog.js 的机甲统计，选择 game=MA1、ed=stock。manual.js 将该项标为 Vanilla，数量为 mounts，热量与伤害按单管 | 社区统计，不提供挂载侧别，也没有给出对应光盘修订号 |
| [2003 追加内容](https://github.com/CaiusCodes/MechAssault-Xbox-PC-Recomp/blob/3bab7520d2fd44a71aff5cad0197b2f1eb6ffa9e/docs/DLC_AND_GRINDER.md#L9-L16) | 查出 4 台后续追加机，见机甲表 | 作为拆分 DLC 的二手依据 |
| [改版变更日志](https://github.com/EliteHeroes/Mechassault-Mod-Pack/blob/b222af3a5442b1df078f9ec46aa413efb771fb17/Change%20Notes.txt) | 只对照改动前列出的数值。改版新增机、武器和配装未纳入 | 日志可能与其他版本混用，不能当作原版手册 |
| [武器组与节点说明](https://github.com/lowlevelmetal/OpenMA/blob/c736d0f08717ab27b3496c8ff233acb322378e06/docs/parity/G43-weapon-groups.md#L91-L96) | 有独立发射节点的记录 | 不是逐机挂位表 |
| [初代战役录像核对](KIT_FOX_WARHAMMER.md) | 四段 Twitch 速通和一段 Internet Archive 录像，复查第五关水道、桥下交火及船只爆炸 | 桥下敌机的绿色连射可见，未拍清 Hammer 从机身出射的过程。敌机名称未显示 |
| [初代录像链接](https://www.youtube.com/watch?v=eygrbj4DB-4) | [索引](https://github.com/xemu-project/xemu-website/issues/197#issuecomment-2781295580)将其列在初代名下，并另列二代 | 未能播放。未证实使用 Xbox 原机、初版或 Kit Fox |
| [社区录像频道](https://www.youtube.com/@MechAssaultCommunity) | [公开排期](https://github.com/asbestosx/asbestosx#game-nights)包括 MA1 Rebalance 和二代 | 需筛除改版与续作，不能直接作本体证据 |

## 可重查的对照结果

指定攻略 PDF 共 110 页、8,804,838 字节，SHA-256 为 `e334bcc6147f527d2549247d3861276f12f7e2ecd37df020f27472bbe4ab6c58`。已检索正文并复核相关图版。[Kit Fox 专页](KIT_FOX_WARHAMMER.md)列出图片方向、攻略表格和 GameFAQs 交叉检查结果。

1. 发布包 MACLauncher-0.1.6-macOS-arm64.zip 的 SHA-256 为 `af62aef8df25810f08381f39eb7446c0ae61be59b615cca2842156ddcee6b320`。发行页本次核验的版本标签为 macos-v0.1.6-beta。未执行下载包。
2. 对 24 台机甲，从变更日志按参考名查找五个字段变更前的数值，分别与 Field Manual 比较。Max health 对比 Front torso HP，Leg health 对比左腿 HP，另外比较速度、热容量和冷却率。去除 Corvus 热容的重复行后有 96 组数值可比，95 组相等，Timber Wolf 热容冲突。只是数值对照，不能推断正躯 HP 等于整机生命值。
3. 20 台本体候选合计 55 组机型与武器组合，数量相加为 120。4 台追加机合计 11 组、18 处。设备另计。所有组合目前均无合格的物理位置证据。

## 待办

- [x] 移除工作区中自拟命名、配装、尺寸、外观和动作设想。保留原有工程。
- [x] 区分本体候选、追加机、改版和二代。核对每项武器数据及对应机型。
- [x] 取得指定攻略，核对版权页、Kit Fox 机型卡及 Hammer 武器表。
- [x] 对照 20 款机甲与 Elemental 的图鉴、特殊设备及战役末尾的解锁条目，分开登记两书差异。
- [ ] 继续核实两书有差异的速度、装甲和设备字段，复查战役专属装备。
- [x] 记录第五关的桥下敌机、来源、时间码、视角及多处亮点。将射击方向与物理挂位分开登记。
- [ ] 继续找能识别 Kit Fox 和 Hammer 的近景开火录像。若原版画面无法分辨，仍记未知。
- [ ] 把未证实的物理挂位与图上可见开口分开记录。每次付费任务须单独确认。

## 附录 · 既有工具记录（当前不提交任务）

当前会话没有 Hi3D MCP。访问[官方价格页](https://docs.hi3d.ai/en/api/getting-started/pricing)受限。以下只核对了公开客户端的[参数定义](https://github.com/mathmagical-community/hi3d-cli/blob/632f9436cbef2fc215c397fc048479ed8b00c84d/packages/mcp/src/tools.ts#L76-L100)、[静态目录](https://github.com/mathmagical-community/hi3d-cli/blob/632f9436cbef2fc215c397fc048479ed8b00c84d/packages/core/src/catalog.ts#L1-L101)和[提交顺序](https://github.com/mathmagical-community/hi3d-cli/blob/632f9436cbef2fc215c397fc048479ed8b00c84d/packages/core/src/ops.ts#L95-L130)。未确认它与旧任务使用的服务端一致。目录按每积分 0.02 美元估算，**不构成当前报价**。客户端在提交后才给 estimated_credits，禁止用试提交查询费用。

| 目录模型 / 档位 | 每次积分 | 目录折算美元 | 适用判断 |
| --- | ---: | ---: | --- |
| hitem3dv2.1 / 1536fast | 25 | 0.50 | 有 PBR，孔边和小关节保真度未测 |
| hitem3dv2.1 / 1536pro | 45 | 0.90 | 结构较简单的外壳可评估 |
| hi3dv3.0 / 2048quality | 105 | 2.10 | 未核实实时价格及输出质量 |
| hi3dv3.0 / 2048master | 455 | 9.10 | 仅在明确需要高模烘焙且收益足够时另议 |

- 多视图参数仅作工具记录。输入上限四张 PNG，单张 ≤20 MiB。用 multi_images，先确认槽位顺序和 multi_images_bit，避免按文件名排序猜左右。建议 `request_type=all`、`format=glb`、`pbr=true`、`shading=0.5` 作为去光照起点。不得将私有原图放在公开 URL。
- 客户端的 face 为 100,000–5,000,000，单位只写 faces。两档 v3 目录建议分别 200 万、500 万。**未确定是否三角面，先不填数字。**

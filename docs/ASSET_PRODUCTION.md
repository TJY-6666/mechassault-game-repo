# 初代资料来源与核查清单

当前先按[机甲队列](MECH_GOAL.md)制作 [Owens](../art/Owens/concepts/README.md)，以第 16 页左栏为依据。下列 Hi3D 费用与工程记录仅对应既有 [Uller](../art/Uller/concepts/README.md) 机型卡。[四视图](../art/Uller/Hi3D/README.md)已通过，侧背补绘仅作建模参考。保留已完成的 Kit Fox 和独立的 Pulse Laser。进度见[清单](PROGRESS.md)，页码与配装见[图鉴索引](PRIMA_INDEX.md)。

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
- [ ] 把未证实的物理挂位与图上可见开口分开记录。本批重建按[确认的同价预算](MECH_GOAL.md#续接与预算)执行。

## Hi3D 四图重建

Uller 实际通过 [Hi3D OAuth MCP](https://agent.hi3d.ai/mcp) 登录后上传四张本地图片，用四个文件令牌取得 `quote_generation` 报价。v3.0 Quality、私密、PBR 和纹理、GLB 已完成一次，消耗 45 积分。[结果与实测](../art/Uller/Hi3D/README.md#检查记录)已归档，后续审阅无需调用付费接口。

### 早期未登录测试与 REST 备选方案

曾连接[官方 MCP](https://docs.hi3d.ai/zh/api/guides/mcp)并读取工具定义。服务端 `hitem3d-3d-generator` 1.0.0 在早期未登录连接中仅列出 `submit_3d_task_direct` 和 `query_3d_task`。前者只收一个 `image_url`，未提供四图上传字段。工具发现成功不能证明账户已登录。

[图生 3D API](https://docs.hi3d.ai/zh/api/api-reference/list/create-task)支持同一任务上传 2–4 张图，必须含正面，每张不超过 20 MB。按前、后、左、右依次传四个 `multi_images` 文件，位图为 `1111`。服务方未单独定义左右参照系，沿用项目机体自身的左右。[Uller 方案](../art/Uller/Hi3D/README.md#四图重建方案)采用直接上传。接口未列出独立的私密开关、自动游戏拓扑、4K 贴图或按部件分材质选项。[条款第 4.4 节](https://docs.hi3d.ai/zh/api/resources/terms-of-use)约定未经允许不公开用户作品，并包含改进模型和训练的使用许可。

[国际版 API 定价](https://docs.hi3d.ai/zh/api/getting-started/pricing)按 0.020 美元每积分计算。以下含几何、纹理及 PBR。[旧客户端静态表](https://github.com/mathmagical-community/hi3d-cli/blob/632f9436cbef2fc215c397fc048479ed8b00c84d/packages/core/src/catalog.ts#L1-L101)的 v3 价格已与官网不符。实际消耗按任务记录核对。

| 模型与档位 | 积分 | 美元 | 取舍 |
| --- | ---: | ---: | --- |
| hi3dv3.0 / 2048flash | 15 | 0.30 | 仅支持单图，无法提交已通过的四图 |
| hitem3dv2.1 / 1536fast | 25 | 0.50 | 可用四图，较低分辨率下小型机械件的保真度待测 |
| hitem3dv2.1 / 1536pro | 45 | 0.90 | 可用四图，与 v3 Quality 同价 |
| hi3dv3.0 / 2048quality | 45 | 0.90 | 本次选用，重点保留关节和两臂的结构差异 |
| hi3dv3.0 / 2048master | 145 | 2.90 | 推荐面数更高，尚无证据显示本机值得额外开销 |

- [模型说明](https://docs.hi3d.ai/zh/api/getting-started/introduction)中的 2048³ 指几何生成分辨率。参数 `face` 可取 100,000–5,000,000，Quality 推荐 200 万、Master 推荐 500 万，官方未明确是否按三角面计数。REST 方案省略该可选字段，后续另行优化。
- REST 接口鉴权需通过[令牌接口](https://docs.hi3d.ai/zh/api/api-reference/list/get-token)向 `api.hitem3d.ai` 发送 Basic 请求头。只在受限的云环境个人密钥中设置完整的 `HI3D_MCP_AUTH` 值。生成前先核对[余额](https://docs.hi3d.ai/zh/api/api-reference/list/query-balance)和本次用户授权。禁止在仓库和日志保存密钥、令牌或签名下载链接。
- [官方 FAQ](https://docs.hi3d.ai/zh/api/getting-started/faq)说明创建成功即扣费。保存任务 ID，使用[原任务查询](https://docs.hi3d.ai/zh/api/api-reference/list/query-task)跟踪状态并核对 `credits_consumed`。链接有效期一小时，过期后重新查询。同一任务不重复提交。

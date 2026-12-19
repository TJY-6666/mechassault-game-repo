# Kit Fox 及 Warhammer Missile

**结论**　初代社区资料列出 Warhammer Missile ×1。没有找到将这件武器明确对应到左臂、右臂、肩部或躯干的原版证据。此前的左臂判断已撤回。Pulse Laser 的位置同样待核。

## 攻略页码线索

[仓库原有说明](../art/KitFox/使用说明.txt)第 19–20 行指向[攻略 PDF 第 15 页右栏](https://ogxbox.co.uk/media/com_eshop/attachments/Mech_Assault_Strategy_Guide_2004_Book.pdf#page=15)，注明该处有 **Kit Fox 斜视图**。这是 PDF 阅读器页序，印刷页码待核。尚未直接读到该页，不能确定其图注是否标识 Warhammer Missile，也不能把它当作武器性能说明所在页。

[废土版概念提示词](../art/KitFox/concepts/KitFox-Wasteland-01-prompt.txt)第 3 行仅将攻略插图用于外轮廓与比例。项目模型的左右舱形状和行走样片不能证明原版的发射点。尚无可核验的原机开火截图或时间码。

## 参数

来源为 [MAC Launcher 的 Field Manual](https://github.com/asbestosx/mac-launcher-releases/releases/tag/macos-v0.1.6-beta)，筛选 MA1 → Vanilla → Kit Fox。该表来自玩家社区，尚未同 2002 年光盘、攻略页或原机画面逐项核对。保留源表数值，不补单位。

| 项目 | 记录 |
| --- | --- |
| 机型与分类 | Kit Fox，Light，File mass 30 |
| 最高速度 / 热容 / 冷却率 | 40 / 100 / 10 |
| 正躯 / 单臂 / 单腿 HP | 2750 / 743 / 859 |
| 武器 | Warhammer Missile ×1、Pulse Laser ×1 |
| 设备 | Jump Jets ×1，一级热量 15，二、三级无记录 |
| 未确定 | 两种武器的安装位置、可见开口数、跳喷口数量、其他特殊能力 |

| Warhammer Missile 字段 | 一级 | 二级 | 三级 |
| --- | ---: | ---: | ---: |
| 直接伤害 Direct damage | 5 | 5 | 5 |
| 开火热量 Firing heat | 25 | 25 | 25 |
| 射程 Range | 450 | 450 | 450 |
| 溅射伤害 Splash damage | 0 | 0 | 0 |
| 每串发数 Shots per burst | 1 | 1 | 1 |
| 引信直接伤害 Fused direct damage | 50 | 50 | 50 |

六项在三级间相同，不能据此断言升级无效。未核实引信时间、触发方式、再射间隔、爆炸半径、锁定方式或总伤。不能将 5 和 50 直接相加。表中溅射为 0 也不足以排除其他独立伤害事件。

同一资料中，Bowman 和 Prometheus 各列两处 Warhammer Missile，Summoner 列一处，三者的六项三级数据均与 Kit Fox 相同。**这是同源一致性检查**，不能代替独立证据。

## 版本排查

| Field Manual 中的 Kit Fox | Warhammer Missile 数量 | 一级直伤 | Pulse Laser 数量 | Autocannon 数量 |
| --- | ---: | ---: | ---: | --- |
| MA1 stock，目标资料 | 1 | 5 | 1 | 未列出 |
| MA1 Rebalance，排除 | 1 | 5 | 2 | 1 |
| MA2 stock，排除 | 1 | 35 | 2 | 未列出 |

[社区改版变更记录，第 526–535 行](https://github.com/EliteHeroes/Mechassault-Mod-Pack/blob/b222af3a5442b1df078f9ec46aa413efb771fb17/Change%20Notes.txt#L526-L535)也写明改版将脉冲激光从一处增至两处并添加 Autocannon。该段没有给 Warhammer 的左右位置。不能把改版参数填入初代栏。

## 如何判定位置

1. [Field Manual](ASSET_PRODUCTION.md) 的槽位只有 name、family、mounts。×1 仅代表一处挂载。每串 1 发是另一字段，二者都不能说明外观开口数或左右。
2. [OpenMA 的武器组说明](https://github.com/lowlevelmetal/OpenMA/blob/c736d0f08717ab27b3496c8ff233acb322378e06/docs/parity/G43-weapon-groups.md#L91-L96)将武器组和发射节点关联，但没有给出 Kit Fox 的具体分配。社区插图和本仓库的 Hi3D 四视图都不能证明原版位置。
3. [初代录像线索](https://www.youtube.com/watch?v=eygrbj4DB-4)来自 [xemu 社区通关索引](https://github.com/xemu-project/xemu-website/issues/197#issuecomment-2781295580)。目前仅核对了索引，未知是否包含 Kit Fox，不能当成原机实录或填入时间码。
4. 待取得能辨认版本、选机名称和 HUD 的连续录像。按驾驶员左右判定，正面镜头需反转画面侧别。对照同角度的 Warhammer 与 Pulse Laser，记录首次可见出射点、下一帧弹道、第二次发射和转体后的相对位置。仅见尾迹、准星或命中点时继续保留未知。

[机甲与挂载表](MECH_INVENTORY.md) · [武器参数表](WEAPON_INVENTORY.md) · [资料与核验进度](ASSET_PRODUCTION.md)

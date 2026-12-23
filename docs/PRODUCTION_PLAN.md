# 机甲与武器制作计划

[初代 18 台机甲目标](MECH_GOAL.md)已经启动，先完成轻型、中型、重型、突击型四批机体。保留 Kit Fox、Uller 和独立 Pulse Laser。独立武器、完整损毁、动力装甲、DLC 和引擎接入另排。

## 当前工作与保留项

| 状态 | 交付 | 完成条件与当前状态 |
| --- | --- | --- |
| 当前 | [Owens 四视图及重建](../art/Owens/Hi3D/README.md) | 前斜图已通过，四张独立视图已复检。Hi3D 已提交一次，实扣 45 积分。[拆件](../art/Owens/Mechanical/README.md)与[四级 LOD 和碰撞](../art/Owens/GameReady/README.md)已通过工程与导出复测。继续做正式绑定。 |
| 后续 | [其他 17 台机体](MECH_GOAL.md) | 按队列逐台完成建模、绑定、动作及交付验证。 |
| 已交付 | [Uller 机械动作库](../art/Uller/Motion/README.md) | 已制作 18 段动作、四级 GLB 和 Blender 连播工程。单段可检查关节，整套可比较平稳收步与急停。保留[行走专页](../art/Uller/Walk/README.md)。 |
| 另排 | [Uller 配装与损毁核查](ULLER_EVIDENCE.md) | 已复核用户提供的两本书。下一项是对照能辨认机型和武器选择的初代画面，保留发射前、首帧、出膛后及时间码。以驾驶员视角登记。没有证据的口位保持空缺。 |
| 另排 | Uller 重损与摧毁 | 将躯干漏光、反应堆爆炸与现有受击、正常关机分开处理。查证时序，在副本检查遮挡、残骸和原有绑定。暂不实现范围伤害或连锁战斗逻辑。 |
| 另排 | Laser、Crossbow SRM | 每次推进一个资产。先分清普通 Laser 与 Pulse Laser，核对发射方式、升级差异、可见结构和挂载空间。依次交付有来源的外形对照、机械动作、声画测试和导出文件。缺少出射证据时可继续做独立资产的资料整理与核对。 |

### 制作节奏

- 自行推进资料核对、拆件、减面、绑定、动作、回归测试与交付。发现穿插或滑步先修复再复测。每批集中提供可直接打开的预览、工程、检查结果和仍待确认的资料。
- 按更新后的目标自动推进前斜图、四张独立视图、360° 复检和后续工序。生成前列出参数、质量预期及报价。用户已确认 Owens 与后续同价任务，每台 45 积分、每台一次，合计上限 765 积分。每次查询现有任务、余额和积分记录后执行，禁止自动重试或充值。
- 用户没有叫停时，技术工序之间无需逐项询问。遇到缺少的资料，记录版本、页码、已排除项和欠缺的证据，先做不依赖该结论的任务。未经确认不覆盖母版，不把交付自动记为用户通过。

## 机体队列

按[攻略图卡](PRIMA_INDEX.md)安排，优先复用刚验证的制作流程。每行从左到右。已制作的资产单列，后续顺序可随新资料调整。

| 批次 | 机体 | PDF 页 | 制作重点 |
| --- | --- | --- | --- |
| 已有 | Kit Fox、Uller | 15 | Kit Fox 用户确认完成。Uller 已完成绑定和第一批动作，尚有挂位核查与损毁表现。 |
| 轻型 | Owens、Hackman、Cougar、Puma | 16–17 | 按机型重新核对腿型、臂舱和瞄准范围。区分高速机动、隐匿、干扰、跳跃能力。 |
| 中型 | Uziel、Belial、Vulture、Mad Dog、Catapult、Bowman | 17–19 | 比较 PPC、双高斯与导弹配置下的轮廓、转腰净空、承重和重刹。 |
| 重型 | Thor、Summoner、Mad Cat、Timber Wolf | 20–21 | 逐机核对肩部、侧背轮廓、前后重心与多武器开启空间。 |
| 突击型 | Atlas、Prometheus、Ragnarok、Ymir | 21、22、97、104 | 重装关节负载、碰撞包络、慢速换脚与护盾资料。 |
| 动力装甲 | Elemental | 15 | 单独核对尺寸、跳跃描述冲突与动作，独立于 20 款机甲计数。 |
| 追加内容 | Raven、Corvus、Hellbringer、Loki | 两本书均缺具名图卡 | 独立资料队列。补齐可识别的图源和版本后再制作。 |

## 武器和设备队列

| 批次 | 资产 | 关联任务 |
| --- | --- | --- |
| 已有 | Pulse Laser | 保留[独立工程](../art/PulseLaser/PulseLaser.blend)，不代替普通 Laser。 |
| Uller 优先 | Laser、Crossbow SRM | 先查 Uller。数量、齐射数、射口和挂载侧分开维护。 |
| 轻型配套 | Machine Gun、Gauss Rifle、Autocannon、Javelin LRM、PPC | 分别随 Owens、Hackman、Cougar、Puma 核对，逐件检查机构、射线或弹体、热量、特效和音效。 |
| 其余本体 | Hammer Missile、Lava Gun | Hammer 与社区 Warhammer 的名称及[挂位证据](KIT_FOX_WARHAMMER.md)单列。Lava Gun 随 Ragnarok 核查。 |
| 设备 | Jump Jets、AMS、Null Signature、Target Jamming、Shields | 分离设备能力与实体出口，先核 Uller 的 Jump Jets 和 AMS。 |
| 追加内容 | Flamer | 与 Hellbringer 一起核查。 |

每项以[机甲表](MECH_INVENTORY.md)、[武器表](WEAPON_INVENTORY.md)、[资料记录](ASSET_PRODUCTION.md)和[进度表](PROGRESS.md)交叉复核。后续引擎评估使用同一套已验证资产比较导入、机械 IK、碰撞、LOD、运行开销与维护成本，再提出选型建议。帧率目标须用目标硬件实测。

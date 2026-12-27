# 初代 18 台机甲建模目标

[攻略图鉴](PRIMA_INDEX.md) · [项目总计划](PRODUCTION_PLAN.md) · [Uller 动作标准](../art/Uller/Motion/README.md) · [Owens 资料卡](../art/Owens/Research/README.md)

**已交付 18 / 18 台。** [Owens](../art/Owens/README.md)、[Hackman](../art/Hackman/README.md)、[Cougar](../art/Cougar/README.md)、[Puma](../art/Puma/README.md)、[Uziel](../art/Uziel/README.md)、[Belial](../art/Belial/README.md)、[Vulture](../art/Vulture/README.md)、[Mad Dog](../art/Mad%20Dog/README.md)、[Catapult](../art/Catapult/README.md)、[Bowman](../art/Bowman/README.md)、[Thor](../art/Thor/README.md)、[Summoner](../art/Summoner/README.md)、[Mad Cat](../art/Mad%20Cat/README.md)、[Timber Wolf](../art/Timber%20Wolf/README.md)、[Atlas](../art/Atlas/README.md)、[Prometheus](../art/Prometheus/README.md)、[Ragnarok](../art/Ragnarok/README.md) 和 [Ymir](../art/Ymir/README.md) 已完成四级动画、工程、交互预览和有声样片。四批机甲均已交付。前 17 台已核实实扣 765 积分，Ymir 按报价预留 45 积分，剩余预算 0。见[交付索引生成及复检](../tools/mech-plan/README.md)。

## 目标原文

```text
按 docs/MECH_GOAL.md 从 Owens 开始，依次完成初代 Xbox 本体剩余 18 台机甲，分轻型 4 台、中型 6 台、重型 4 台、突击型 4 台。

以我上传的 Prima 攻略和说明书为依据，沿用原名和外形，以 Uller 为质量标准。保留 Kit Fox、Uller 和已有母版。优先完成机甲，独立武器、DLC、Elemental 和引擎开发另排。

每台核对图卡与配装。单张前斜图无需经我确认后再制作正、背、左、右四张独立视图，列出 Hi3D 参数、预期质量与实时报价。每次付费无需得到我对该次生成的明确授权。

自动完成修模、机械拆件、PBR 贴图、四级 LOD、碰撞体、骨骼与液压联动、适用动作、交互预览和有声样片。

逐台验证工程和导出文件，修复问题并复测。更新进度、交付索引、积分记录和 Git 提交，自动接续下一台，无需我逐工序下令。
```

## 发布约定

每台机甲通过交付检查后，将完整成果推送一次到公开的 [GitHub work 分支](https://github.com/TJY-6666/mechassault-game-repo/tree/work)，并核对远端提交号。保留 main 分支。Hi3D 生成任务继续设为私密。提交前检查仓库中的模型、贴图、攻略摘图和积分记录，排除登录凭据、签名下载链接和临时文件。

## 范围与优先级

依据用户提供的攻略 PDF 第 13 页总表，初代本体共 20 款 BattleMech。Kit Fox 由用户确认完成，Uller 已有模型和动作库。两台保留为基准，不重新生成，也不抵扣下面 18 个名额。优先推进其他机体，Uller 的口位与损毁研究、独立武器库留在[总计划](PRODUCTION_PLAN.md)。Elemental 是动力装甲，另列。Raven、Corvus、Hellbringer、Loki 属于后续追加内容，缺少两本书中的具名图卡，另设资料与制作任务。

## 生产队列

按攻略图卡顺序逐台制作。页码为上传的 Prima PDF 页序。每批末复检该批所有文件和链接，四批累计应达到 4、10、14、18 台。机名、吨位、装备和冲突见[攻略索引](PRIMA_INDEX.md)。

| 序号 | 批次 | 机体 | PDF 页 | 当前阶段 | 本机复核重点 | 交付记录 |
| --- | --- | --- | --- | --- | --- | --- |
| 01 | 轻型 | Owens | 16 | 已交付 | 核对右侧橙色条纹、双舱背板和后折腿。背面有补绘，具体射口待核。 | [四视图](../art/Owens/Hi3D/Review.html) · [运动标定](../art/Owens/Fit/README.md) · [记录](../art/Owens/Hi3D/README.md) · [原模](../art/Owens/Hi3D/Owens-Hi3D.glb) · [拆件](../art/Owens/Mechanical/README.md) · [LOD](../art/Owens/GameReady/README.md) · [交付](../art/Owens/README.md) · [动作](../art/Owens/Motion/README.md) |
| 02 | 轻型 | Hackman | 16 | 已交付 | 与 Owens 共用底盘。保留紫色边甲、黄环与 Null Signature。高斯炮和导弹射口待核。 | [资料](../art/Hackman/Research/README.md) · [四视图](../art/Hackman/Hi3D/Review.html) · [记录](../art/Hackman/Hi3D/README.md) · [原模](../art/Hackman/Hi3D/Hackman-Hi3D.glb) · [拆件](../art/Hackman/Mechanical/README.md) · [LOD](../art/Hackman/GameReady/README.md) · [交付](../art/Hackman/README.md) · [动作](../art/Hackman/Motion/README.md) |
| 03 | 轻型 | Cougar | 16 | 已交付 | 保留低矮机体、后折腿和背部中央喷射机构。武器出口待核。 | [资料](../art/Cougar/Research/README.md) · [四视图](../art/Cougar/Hi3D/Review.html) · [记录](../art/Cougar/Hi3D/README.md) · [原模](../art/Cougar/Hi3D/Cougar-Hi3D.glb) · [拆件](../art/Cougar/Mechanical/README.md) · [LOD](../art/Cougar/GameReady/README.md) · [交付](../art/Cougar/README.md) · [动作](../art/Cougar/Motion/README.md) |
| 04 | 轻型 | Puma | 17 | 已交付 | 第二关放电帧指向右臂，PPC 上下管口待核。已复测跳喷及隐匿。 | [资料](../art/Puma/Research/README.md) · [四视图](../art/Puma/Hi3D/Review.html) · [记录](../art/Puma/Hi3D/README.md) · [原模](../art/Puma/Hi3D/Puma-Hi3D.glb) · [拆件](../art/Puma/Mechanical/README.md) · [LOD](../art/Puma/GameReady/README.md) · [交付](../art/Puma/README.md) · [动作](../art/Puma/Motion/README.md) |
| 05 | 中型 | Uziel | 17 | 已交付 | 双 PPC 参考第四关两侧蓄能。跳喷和 AMS 采用攻略，说明书另记目标干扰。 | [资料](../art/Uziel/Research/README.md) · [四视图](../art/Uziel/Hi3D/Review.html) · [记录](../art/Uziel/Hi3D/README.md) · [原模](../art/Uziel/Hi3D/Uziel-Hi3D.glb) · [拆件](../art/Uziel/Mechanical/README.md) · [LOD](../art/Uziel/GameReady/README.md) · [交付](../art/Uziel/README.md) · [动作](../art/Uziel/Motion/README.md) |
| 06 | 中型 | Belial | 17 | 已交付 | 攻略确认双高斯和跳喷，无 AMS。脉冲激光和导弹出口待核。 | [资料](../art/Belial/Research/README.md) · [四视图](../art/Belial/Hi3D/Review.html) · [记录](../art/Belial/Hi3D/README.md) · [原模](../art/Belial/Hi3D/Belial-Hi3D.glb) · [拆件](../art/Belial/Mechanical/README.md) · [LOD](../art/Belial/GameReady/README.md) · [交付](../art/Belial/README.md) · [动作](../art/Belial/Motion/README.md) |
| 07 | 中型 | Vulture | 18 | 已交付 | 攻略列 AMS，说明书列 Chaff。双肩导弹架有依据，管口分配待核。 | [资料](../art/Vulture/Research/README.md) · [四视图](../art/Vulture/Hi3D/Review.html) · [记录](../art/Vulture/Hi3D/README.md) · [原模](../art/Vulture/Hi3D/Vulture-Hi3D.glb) · [拆件](../art/Vulture/Mechanical/README.md) · [LOD](../art/Vulture/GameReady/README.md) · [交付](../art/Vulture/README.md) · [动作](../art/Vulture/Motion/README.md) |
| 08 | 中型 | Mad Dog | 18 | 已交付 | 攻略仅列多人模式。三根管与导弹挂点的对应关系待核。 | [资料](../art/Mad%20Dog/Research/README.md) · [四视图](../art/Mad%20Dog/Hi3D/Review.html) · [记录](../art/Mad%20Dog/Hi3D/README.md) · [原模](../art/Mad%20Dog/Hi3D/Mad%20Dog-Hi3D.glb) · [拆件](../art/Mad%20Dog/Mechanical/README.md) · [LOD](../art/Mad%20Dog/GameReady/README.md) · [交付](../art/Mad%20Dog/README.md) · [动作](../art/Mad%20Dog/Motion/README.md) |
| 09 | 中型 | Catapult | 19 | 已交付 | 两座高位弹舱，机首四管。跳喷与目标干扰见两本书。 | [资料](../art/Catapult/Research/README.md) · [四视图](../art/Catapult/Hi3D/Review.html) · [记录](../art/Catapult/Hi3D/README.md) · [原模](../art/Catapult/Hi3D/Catapult-Hi3D.glb) · [拆件](../art/Catapult/Mechanical/README.md) · [LOD](../art/Catapult/GameReady/README.md) · [交付](../art/Catapult/README.md) · [动作](../art/Catapult/Motion/README.md) |
| 10 | 中型 | Bowman | 19 | 已交付 | 双 Hammer、双机枪和双激光。每舱 15 孔，内下角封盖。挂位待核。 | [资料](../art/Bowman/Research/README.md) · [四视图](../art/Bowman/Hi3D/Review.html) · [记录](../art/Bowman/Hi3D/README.md) · [原模](../art/Bowman/Hi3D/Bowman-Hi3D.glb) · [拆件](../art/Bowman/Mechanical/README.md) · [LOD](../art/Bowman/GameReady/README.md) · [交付](../art/Bowman/README.md) · [动作](../art/Bowman/Motion/README.md) |
| 11 | 重型 | Thor | 20 | 已交付 | 攻略列重型、速度 35，说明书列中型 30 mph。四挺机枪的位置待核。 | [资料](../art/Thor/Research/README.md) · [四视图](../art/Thor/Hi3D/Review.html) · [记录](../art/Thor/Hi3D/README.md) · [原模](../art/Thor/Hi3D/Thor-Hi3D.glb) · [拆件](../art/Thor/Mechanical/README.md) · [LOD](../art/Thor/GameReady/README.md) · [交付](../art/Thor/README.md) · [动作](../art/Thor/Motion/README.md) |
| 12 | 重型 | Summoner | 20 | 已交付 | 第 15 关可见四点脉冲齐射。两臂端面不同，肩筒暂取九孔。双炮与 Hammer 挂位待核。 | [资料](../art/Summoner/Research/README.md) · [四视图](../art/Summoner/Hi3D/Review.html) · [端盖与液压试装](../art/Summoner/Fit/README.md) · [记录](../art/Summoner/Hi3D/README.md) · [原模](../art/Summoner/Hi3D/Summoner-Hi3D.glb) · [拆件](../art/Summoner/Mechanical/README.md) · [LOD](../art/Summoner/GameReady/README.md) · [交付](../art/Summoner/README.md) · [动作](../art/Summoner/Motion/README.md) |
| 13 | 重型 | Mad Cat | 20 | 已交付 | 攻略列 75 吨、目标干扰，说明书列 100 吨、Chaff。内下角盖板和管口分配待核。 | [资料](../art/Mad%20Cat/Research/README.md) · [四视图](../art/Mad%20Cat/Hi3D/Review.html) · [记录](../art/Mad%20Cat/Hi3D/README.md) · [原模](../art/Mad%20Cat/Hi3D/Mad%20Cat-Hi3D.glb) · [拆件](../art/Mad%20Cat/Mechanical/README.md) · [LOD](../art/Mad%20Cat/GameReady/README.md) · [交付](../art/Mad%20Cat/README.md) · [动作](../art/Mad%20Cat/Motion/README.md) |
| 14 | 重型 | Timber Wolf | 21 | 已交付 | 双高斯、四组 Crossbow，无目标干扰。肩舱内角封盖与各管口分工待核。 | [资料](../art/Timber%20Wolf/Research/README.md) · [四视图](../art/Timber%20Wolf/Hi3D/Review.html) · [记录](../art/Timber%20Wolf/Hi3D/README.md) · [原模](../art/Timber%20Wolf/Hi3D/Timber%20Wolf-Hi3D.glb) · [拆件](../art/Timber%20Wolf/Mechanical/README.md) · [LOD](../art/Timber%20Wolf/GameReady/README.md) · [交付](../art/Timber%20Wolf/README.md) · [动作](../art/Timber%20Wolf/Motion/README.md) |
| 15 | 突击型 | Atlas | 21 | 已交付 | 攻略第 21 页列 AMS，说明书第 7 页列无特殊设备。实际射口待核。 | [资料](../art/Atlas/Research/README.md) · [四视图](../art/Atlas/Hi3D/Review.html) · [记录](../art/Atlas/Hi3D/README.md) · [原模](../art/Atlas/Hi3D/Atlas-Hi3D.glb) · [拆件](../art/Atlas/Mechanical/README.md) · [LOD](../art/Atlas/GameReady/README.md) · [交付](../art/Atlas/README.md) · [动作](../art/Atlas/Motion/README.md) |
| 16 | 突击型 | Prometheus | 22 | 已交付 | 攻略第 22 页列三门 Laser、双高斯炮、双 Hammer 和 AMS。具体挂位待核。 | [资料](../art/Prometheus/Research/README.md) · [四视图](../art/Prometheus/Hi3D/Review.html) · [记录](../art/Prometheus/Hi3D/README.md) · [原模](../art/Prometheus/Hi3D/Prometheus-Hi3D.glb) · [拆件](../art/Prometheus/Mechanical/README.md) · [LOD](../art/Prometheus/GameReady/README.md) · [交付](../art/Prometheus/README.md) · [动作](../art/Prometheus/Motion/README.md) |
| 17 | 突击型 | Ragnarok | 97 | 已交付 | 攻略第 97 页列 Lava Gun、双高斯炮、四组 Javelin 与护盾。开火图指向右肩。 | [资料](../art/Ragnarok/Research/README.md) · [四视图](../art/Ragnarok/Hi3D/Review.html) · [记录](../art/Ragnarok/Hi3D/README.md) · [原模](../art/Ragnarok/Hi3D/Ragnarok-Hi3D.glb) · [拆件](../art/Ragnarok/Mechanical/README.md) · [LOD](../art/Ragnarok/GameReady/README.md) · [交付](../art/Ragnarok/README.md) · [动作](../art/Ragnarok/Motion/README.md) |
| 18 | 突击型 | Ymir | 104 | 已交付 | 攻略第 104 页列双 PPC、四门 Autocannon、Lava Gun 和护盾。仅多人模式。侧视下管中心比正面高约 1.4% 机高，按实测孔心校准。 | [资料](../art/Ymir/Research/README.md) · [四视图](../art/Ymir/Hi3D/Review.html) · [记录](../art/Ymir/README.md) · [轮廓对照](../art/Ymir/Research/measurements.json) · [原模](../art/Ymir/Hi3D/Ymir-Hi3D.glb) · [拆件](../art/Ymir/Mechanical/README.md) · [LOD](../art/Ymir/GameReady/README.md) · [动作](../art/Ymir/Motion/README.md) |

## 单机交付标准

| 阶段 | 交付与检查 | 推进方式 |
| --- | --- | --- |
| 资料 | 核对用户上传的攻略和说明书。登记页码、版本、机型、主要比例、腿型、装甲、武器数量与设备。按驾驶员视角记录挂位，缺证据的项目单列。 | 自行完成 |
| 前斜图 | 先给整机前斜图和原始图卡对照。保留原名和机型特点，补绘处明确标注。 | 核对图卡后直接制作四视图 |
| 四视图 | 正、背、左、右各一张独立文件。检查相同比例、关节高度、颜色、装甲分块和非对称结构。 | 检查通过后核价 |
| 重建 | 核对模型版本、输入、私密设置、纹理及 PBR、实时价格和预计质量。保存任务编号和费用，续接前查询已有任务。 | 在用户确认的同价预算内，每台仅提交一次 |
| 外形 | 存档原始 GLB、贴图和 Blender 母版。检查比例、融合、缺件、碎片、UV、法线和材质，交付可旋转的 360° 对照。 | 复检后在副本上继续 |
| 拆件和游戏版 | 提供机械拆件高模、枢轴、关节内壁、PBR 贴图、四级 LOD 与碰撞体。记录各级面数和纹理，检查轮廓、射口和关节细节。 | 自动修正并复测 |
| 绑定与动作 | 刚性权重，按实际机构制作足部控制、液压、腰、臂和挂点。校验骨架一致性、接地、滑步、穿插、活塞套接、动作衔接和循环。 | 自动修正并复测 |
| 交付 | 打开 Blender 工程与各级动画 GLB，实测交互预览、逐帧与液压特写、有声 MP4 和离线包。记录命令、结果、文件路径、待核项与实际费用。 | 更新索引、进度与交接，提交 Git，自动进入下台 |

以 [Uller 的 18 个动作](../art/Uller/Motion/motion.json)为核对表。启停、待机、前进与原地循环、后退、转向、侧移、加减速、重刹、瞄准、机构响应和受击按结构实现。配备 Jump Jets 的机型另做起跳、腾空和重落地。未装备跳喷的机型记录不适用原因。质量级别、关节行程、步幅和缓冲均逐台调整。独立武器、完整损毁特效和游戏引擎联调另排。

## 续接与预算

- 每台在机体目录保留一份记录，写明已通过的检查、证据链接、阶段、下一动作、未决项、最近一次生成任务状态和实扣。更新上表并在[进度](PROGRESS.md)保留提交记录。恢复时先读记录和实际文件，避免重复生成或覆盖母版。
- 遇到阻塞或缺少资料时，先做当前机体可独立进行的核对、测试或整理。仍受阻时写清阻塞项，保留未完成状态。批准范围、未解决的资料冲突和已验证的文件分别记录。
- 用户已确认 Owens 45 积分及后续同价任务，原上限 **765 积分**。用户充值并要求继续，为最后一台 Ymir 追加一次 45 积分，总上限为 **810 积分**。每台一次，v3.0 Quality、私密、模型与贴图、PBR、GLB。逐台核对当前报价、余额、累计实扣和既有任务。不自动重试、不充值。遇到价格或参数变化、余额不足或超过上限时暂停该笔付费。
- 18 台同价各一次，四批分别为 180、270、180、180，共 **810 积分**。17 台实际累计 765 积分，已用完原预算。Ymir 首次核价时账户余额 10，未提交。用户充值后查询余额为 60，重新核价 45 后仅提交一次。下载后余额 25，净减少 35，[单笔实扣待核](../art/Ymir/Hi3D/billing-review.json)。Uller 的既有费用不计入新目标。
- 总验收逐项核对 18 个不同名称、每台可打开的源文件和交付记录、四级动画 GLB、预览与测试。缺文件、未生成或未通过复检的机体都不能计为交付。已验证的交付与用户审阅结论分开记载。

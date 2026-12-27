# 资产进度 · 初代机甲

## 第一批轻型机甲 · Owens

共 18 台，已交付 18 台。参见[逐机清单](MECH_GOAL.md)和[交付索引复检](../tools/mech-plan/README.md)。Kit Fox 和 Uller 不重复生成。

- [x] 核对攻略第 16 页左栏、说明书第 5 页右上和[配装差异](../art/Owens/Research/README.md)。两侧开口未对应到具体武器。
- [x] 制作单张 [Owens 前斜图](../art/Owens/concepts/Owens.png)并实测[双来源对照页](../art/Owens/concepts/Review.html)。前斜图保留原件。
- [x] 复核第二关基地和第三关西桥的 [9 张实机原帧](../art/Owens/concepts/Review.html#footage)。新增横移、瞄准和顶部闪光的时间码。机枪与导弹的具体出口仍待核。审阅图未修改。
- [x] 用户已确认前斜图。提交 `1d79f41` 保留正、背、左、右四张独立 PNG、[审阅页](../art/Owens/Hi3D/Review.html)和[复检结果](../art/Owens/Hi3D/README.md)。在线版、离线版与四图压缩包均已复检。
- [x] 提交 `c0bc729` 完成[关节与运动拟合](../art/Owens/Fit/README.md)，25 骨，四个动作，复开工程验证 940 个采样时刻。实模测试见下方交付记录。
- [x] 用户确认本机和后续同价任务共 765 积分上限。四图 v3.0 Quality，私密、贴图、PBR、GLB。[Owens 单次任务](../art/Owens/Hi3D/README.md#hi3d-重建与积分)实扣 45，余额 720。未另购拆件及贴图。
- [x] 提交 `94b0559` 取回原始 GLB、归档母版、两张 8K 贴图和 360° 对照。四方向与原图的轮廓交并比均超过 91%。
- [x] 提交 `b4888ae` 清理肩舱重复投影、分离 40 件并复查[装配、展开与试姿](../art/Owens/Mechanical/README.md)。
- [x] 完成[四级减面、PBR 与 27 个独立凸包](../art/Owens/GameReady/README.md)，复开 Blender 工程，检验导出文件和浏览器分屏。
- [x] 提交 `204251d` 按动作复测修正四级脚掌接地和胫甲间隙。四级各 1,045 个采样点，323 对非承接部件未检出三角形相交，连播均识别到 19 次落脚。
- [x] 提交 `235f33a` 完成[正式绑定与 16 段动作](../art/Owens/Motion/README.md)，逐段对比复开的 Blender 工程和导出 GLB，检查交互预览、离线包和 35.8 秒立体声样片。[单机交付记录](../art/Owens/README.md)保留待核射口。

## 第一批轻型机甲 · Hackman

- [x] 提交 `c157a31` 对照[攻略图卡与配装](../art/Hackman/Research/README.md)，完成[前斜图](../art/Hackman/concepts/README.md)与[四张独立视图](../art/Hackman/Hi3D/README.md)。在线及离线审阅、下载与四图表单已复检。
- [x] 已按同价预算提交一次私密 PBR 任务，生成成功，实扣 45，余额 675。见[任务记录](../art/Hackman/Hi3D/README.md#hi3d-重建与积分)，重连时仅查询原任务。
- [x] 提交 `4f6bdc1` 将同一任务的两份 GLB 和[原始母版](../art/Hackman/Hi3D/README.md#原始模型)归档。复开工程，验证四向投影、两张 8K 贴图、在线和离线 360°。仅压缩版本有 12 个零面积面。
- [x] 提交 `1c95c10` 在未压缩母版的副本上修复顶盖投影、重做液压机构并分离 [40 个封闭件](../art/Hackman/Mechanical/README.md)。核对顶盖与六个前端黄环，复开工程和 GLB，复测网页与离线版。
- [x] 提交 `4940c28` 完成[四级模型与 27 个凸包](../art/Hackman/GameReady/README.md)。复开 Blender 工程，核对 12 张烘焙贴图、24 组前端黄环取样、八向轮廓、网页下载和联动分屏。
- [x] 提交 `422a21b` 完成[绑定与 16 段动作](../art/Hackman/Motion/README.md)。逐级检查 1,045 个独立采样和 323 对非承接零件，校正动作表的步幅，四级导出均检出 19 次落脚。核验 35.8 秒双声道样片、网页和离线包。详见[单机交付记录](../art/Hackman/README.md)。

## 第一批轻型机甲 · Cougar

- [x] 复核[两本书和七张实机原帧](../art/Cougar/Research/README.md)，记录 35 吨、40 mph、Jump Jets 和三组武器。实机画面用于核对背部与落地姿态。
- [x] 提交 `c228303` 制作[前斜图](../art/Cougar/concepts/README.md)，去除侧甲的重复开孔并验证[四张独立视图](../art/Cougar/Hi3D/README.md)、网页与离线下载。
- [x] 核对账户与历史任务，在确认的 765 积分上限内提交[本机 45 积分私密任务](../art/Cougar/Hi3D/README.md#hi3d-重建与积分)，提交 `f4c1a2a` 已记录任务编号。生成成功，实扣 45，账户余额和剩余预算均为 630。
- [x] 原始文件与账本已归档于 `08c9ee5`。复开[母版](../art/Cougar/Hi3D/README.md#母版验收)，核对 8K 贴图、四面轮廓与网页和离线交互。
- [x] [机械拆件](../art/Cougar/Mechanical/README.md)清除两片浮壳，分出顶盖、背部喷口、双臂与后折腿，重建双侧液压杆。41 件通过工程、导回、展开与试姿检查。
- [x] [四级模型和碰撞体](../art/Cougar/GameReady/README.md)复开并核对了贴图、24 个活动组和凸包。修正斜看短管时的检查画框，32 组轮廓均达标。实测四级模型与母版的 12 个前向凹孔。

- [x] 提交 `8d2b506` 完成[绑定与 19 段动作](../art/Cougar/Motion/README.md)，回测 55 骨骼、跳喷和落地。四级分别通过 1,195 个采样、251 对非直接连接件的净空检查。复检 40.7 秒有声样片、交互、手机、离线和三个交付包。

## 第一批轻型机甲 · Puma

- [x] 核对[攻略第 17 页图卡与配装](../art/Puma/Research/README.md)。同页标明与 Cougar 共用底盘。保留 Jump Jets 与 Null Signature。
- [x] [第二关 13 帧实机对照](../art/Puma/Research/README.md#第二关实机核对)复查机背、肩部出烟和两次右臂放电。未辨出具体筒口。
- [x] 提交 `3de5064` 完成[前斜图](../art/Puma/concepts/README.md)、[四视图](../art/Puma/Hi3D/Review.html)和下载复检。核查报价、余额与上台任务，按同价授权提交[单次私密建模](../art/Puma/Hi3D/README.md#hi3d-重建与积分)。提交 `c49e7f7` 已记录唯一任务。生成成功，实扣 45，余额 585。
- [x] 提交 `465f053` 归档原始 GLB 和账本。[静态工程复检](../art/Puma/Hi3D/README.md#母版验收)核对两张 8K 图、全部顶点、逐角 UV、孤立的反向重面与四向渲染。
- [x] 完成[机械拆件](../art/Puma/Mechanical/README.md)，清除三片浮壳并重建两套液压机构。41 个独立封闭件、17 处开口和喷口定位，复检层级、轴心、贴图和拆件预览。
- [x] 交付[四级模型](../art/Puma/GameReady/README.md)与 24 个凸包。32 组轮廓最低交并比 98.91%，400 条射线确认双臂和肩部 16 处开口保留凹入。
- [x] 提交 `e1f55d7` 交付[骨架与 19 段动作](../art/Puma/Motion/README.md)。标定双销和 59 个关节，逐级复核 1,193 个姿态、251 对活动件与 21 次落脚。复测右臂释放、隐匿恢复、喷流和 40.63 秒立体声样片。

## 轻型批次复检

四台机体各提交一次，实扣共 180 积分，剩余预算 585。以 `npm test` 复检四级静态和动画 GLB。按[批次命令](../tools/mech-plan/README.md#批次复检)核对 4 个离线 ZIP 包中的 50 个文件、27 个预览页面和 329 个二进制分段。复开播放器，按实际帧数核对时间轴，按百分之一秒核对时钟显示。明确区分 1,219 帧除以 30 的精确时长与界面显示的 40.63 秒。

## 第二批中型机甲 · Uziel

- [x] 核对[攻略图卡、说明书与第四关六张实机原图](../art/Uziel/Research/README.md)。双 PPC 分别置于两臂，机枪和 Crossbow 出口待核。
- [x] 制作[前斜图](../art/Uziel/concepts/README.md)和[四张独立视图](../art/Uziel/Hi3D/Review.html)。校正侧面横臂投影，保留宽站距和双段小腿。
- [x] 提交 `35e360e` 存档四视图。已按 45 积分实时报价发起[唯一一次重建](../art/Uziel/Hi3D/README.md)。提交 `df381c6` 记录任务编号，下载成功后核实实扣 45 积分，余额 540。
- [x] 存档[原模与贴图](../art/Uziel/Hi3D/README.md#原模复检)，验证两种 GLB、Blender 母版和 360° 对照页。两腿反向、脚掌重复和机背多余支架均在副本处理。
- [x] 提交 `f4f75a1` [修模与拆件](../art/Uziel/Mechanical/README.md)完成，45 个封闭件，重新标定两膝与两踝的八个销轴。左右侧轮廓交并比从 33.17% 和 33.09% 提升至 76.44% 和 76.25%。
- [x] [四级模型与 26 个碰撞凸包](../art/Uziel/GameReady/README.md)复开通过。提高远景圆筒的面数后，250 条开口射线全部通过。网页复测拆解、试姿、分屏与手机布局。
- [x] [骨骼、液压和 19 段动作](../art/Uziel/Motion/README.md)完成。复开 1,216 帧连播，四级各测 1,190 个姿态和 296 组部件。膝、踝缸杆最小套接量分别为静止销距的 7.95% 与 5.89%。
- [x] 提交 `5dd47b6` [整机交付](../art/Uziel/README.md)。已复测双臂同步蓄力、喷流、手机布局、逐帧、离线与网页下载和 40.53 秒有声样片，打包 Uziel-Motion.zip。

- [x] 根据[第 55、91 页插图](../art/Uziel/Research/README.md#补充大图)恢复三根短管和足跟。重定踝下销，检查销轴与安装座接触。新版 48 件、29 个凸包、64 个关节与 15 个挂点。四级复测每帧 374 组部件，325 条开口射线通过。

## 第二批中型机甲 · Belial

- [x] 按[攻略第 17 页右栏和第五关六张实机图](../art/Belial/Research/README.md)核对高斯炮、跳喷和浅色环带。两臂各一门高斯为结合配装的判断，激光和导弹出口待核。
- [x] [前斜图](../art/Belial/concepts/README.md)和[四张独立视图](../art/Belial/Hi3D/Review.html)已完成。核对炮轴、腿型和足底高度，复测网页与离线文件。

- [x] 提交 `a1de8d5` 存档四张视图。已按 45 积分实时报价发起[唯一一次重建](../art/Belial/Hi3D/README.md)。提交 `281e516` 记录任务编号，下载成功后核实实扣 45 积分，余额 495。
- [x] 复开并核对[原始 GLB、压缩 GLB 和 Blender 母版](../art/Belial/Hi3D/README.md#原模复检)，网页与离线版 360° 预览通过。右腿多余关节和脚趾在副本修复。

- [x] 提交 `b077b8e` 存档原模。完成[49 件机械拆分](../art/Belial/Mechanical/README.md)，修正后跟和伸缩机构。35 处安装检查、双臂各 53 个伸缩位置与拆件预览复测通过。

- [x] 提交 `31673c7` 完成拆件。四级 [PBR 与碰撞](../art/Belial/GameReady/README.md)复开通过。最远景炮座增至 790 面，两臂各测 53 个滑动位置，高模与四级出口共 275 条射线。
- [x] 复开[动作工程和 19 段动作](../art/Belial/Motion/README.md)。加密足底支点采样，复测各级 1,189 个姿态、每帧 404 组部件。包括 62 个关节、12 个挂点和四组液压装置。
- [x] [整机交付](../art/Belial/README.md)。40.5 秒有声样片、双臂同步后坐、中央喷流、手机布局、网页和离线下载已复测，打包 Belial-Motion.zip。

## 第二批中型机甲 · Vulture

- [x] 核对[攻略第 18 页、第 70 页与说明书第 6 页](../art/Vulture/Research/README.md)的高肩、前伸机首、关节与配装。保留两本书的防御设备差异。
- [x] 完成[前斜图](../art/Vulture/concepts/README.md)和[四张独立视图](../art/Vulture/Hi3D/Review.html)。正背及左右侧轮廓对照、五种屏宽和原件下载检查通过。

- [x] 提交 `b47a8b5` 存档四张视图。已按 45 积分实时报价发起[唯一一次重建](../art/Vulture/Hi3D/README.md)。提交 `d3aa22e` 记录任务编号，下载成功后核实实扣 45 积分，余额 450。

- [x] [Hi3D 原模和 Blender 母版复开](../art/Vulture/Hi3D/README.md#原模复检)，四向轮廓、原贴图与网页、离线 360° 测试通过。保留母版中的两片碎片，在拆件时移除。

- [x] 提交 `aa053cd` 存档原模。完成 [40 件机械拆分](../art/Vulture/Mechanical/README.md)，肩架格栅与活动臂分开。31 处安装接触、装配展开与试姿通过。
- [x] [四级 PBR 和 25 个碰撞凸包](../art/Vulture/GameReady/README.md)复检通过。修复最远档的右肩孔，核对 725 条射线和 32 组轮廓。下载核验使用最终机械版重新打包。

- [x] 提交 `58ca4c6` 存档机械与 LOD。复开[动作工程与 16 段地面动作](../art/Vulture/Motion/README.md)。70 个关节含 29 个挂点，四级分别复测 1,045 个姿态、每帧 274 对部件，未见相交。
- [x] [整机交付](../art/Vulture/README.md)。限位、双臂交替动作、液压特写、35.8 秒有声样片及网页、离线预览通过，已核对 Vulture-Motion.zip。

## 第二批中型机甲 · Mad Dog

- [x] 核实[第 18 页图卡与第 81 页大图](../art/Mad%20Dog/Research/README.md)。多人模式，速度 35，三类武器，无特殊装置。
- [x] [前斜图](../art/Mad%20Dog/concepts/README.md)和[四视图](../art/Mad%20Dog/Hi3D/Review.html)检查通过。原始 PNG 为竖向构图，按实际像素尺寸逐张复核网页和离线下载。

- [x] 提交 `a8d7466` 存档四张视图。已按 45 积分实时报价发起[唯一一次重建](../art/Mad%20Dog/Hi3D/README.md)。提交 `b9eb95f` 记录任务编号，下载成功后核实实扣 45 积分，余额 405。

- [x] [高模工程及四向渲染](../art/Mad%20Dog/Hi3D/README.md#原模复检)已复开，存档 1,977,304 面，实测在线和离线交互。

- [x] 提交 `9312a97` 存档原模。[38 件机械拆分](../art/Mad%20Dog/Mechanical/README.md)去掉两处悬空炮管，调整肩部护罩的切口与腰部净空。31 处接触、展开与试姿通过。
- [x] [四级 PBR 和 23 个碰撞凸包](../art/Mad%20Dog/GameReady/README.md)复检通过。确认三根炮管保持凹孔，检查 75 条射线和 32 组轮廓。

- [x] 提交 `0fed930` 存档机械与 LOD。复开[动作工程与 16 段地面动作](../art/Mad%20Dog/Motion/README.md)。46 个关节含 7 个挂点，四级分别复测 1,045 个姿态、每帧 229 对部件，未见相交。
- [x] [整机交付](../art/Mad%20Dog/README.md)。双臂交替瞄准、液压、35.8 秒有声样片、在线与离线预览通过，已核对 Mad Dog-Motion.zip。

## 第二批中型机甲 · Catapult

- [x] 核对 [Prima 第 19 页与 Xbox 说明书](../art/Catapult/Research/README.md)，四门 Pulse Laser、四组 Javelin LRM、跳跃喷口与目标干扰。
- [x] [前斜图](../art/Catapult/concepts/README.md)和[四张独立视图](../art/Catapult/Hi3D/Review.html)通过在线与离线检查，存档 0bcc671。

- [x] 提交 `0bcc671` 存档四张视图。已按 45 积分实时报价发起[唯一一次重建](../art/Catapult/Hi3D/README.md)。提交 `23c60ca` 记录任务编号，下载成功后核实实扣 45 积分，余额 360。

- [x] [高模工程及四向渲染](../art/Catapult/Hi3D/README.md#原模复检)已复开，存档 1,979,226 面，实测在线和离线交互。

- [x] 提交 `9ac7f4d` 存档原模。[39 件机械拆分](../art/Catapult/Mechanical/README.md)分离机首双层管口、左右弹舱与后部喷口，修正髋盖、后格栅、转腰空间与膝销。34 处接触、展开与试姿通过。
- [x] [四级 PBR 和 24 个碰撞凸包](../art/Catapult/GameReady/README.md)复检通过。确认四个机首管口与 32 个弹舱孔保持凹入，检查 900 条射线和 32 组轮廓。

- [x] 提交 `1f2119a` 存档机械与 LOD。复开[动作工程与 19 段动作](../art/Catapult/Motion/README.md)。78 个关节含 38 个挂点，四级分别复测 1,188 个姿态、每帧 251 对部件，未见相交。
- [x] [整机交付](../art/Catapult/README.md)。双舱交替抬升、液压、起跳与重落地、40.47 秒有声样片、在线与离线预览通过，已核对 Catapult-Motion.zip。

## 第二批中型机甲 · Bowman

- [x] 核对[第 3 页、第 19 页右栏及 Xbox 说明书](../art/Bowman/Research/README.md)，双 Laser、双 Machine Gun、双 Hammer Missile、跳跃喷口和 AMS。实际发射孔待核。
- [x] 提交 `e1d215a` 存档[前斜图](../art/Bowman/concepts/README.md)和[四张独立视图](../art/Bowman/Hi3D/Review.html)。网页与离线预览通过五档屏宽、下载、拖动、触控和键盘检查。

- [x] 提交 `e1d215a` 存档四张视图。已按 45 积分实时报价发起[唯一一次重建](../art/Bowman/Hi3D/README.md)。提交 `b8df37f` 记录任务编号，下载成功后核实实扣 45 积分，余额 315。

- [x] 提交 `9f8a99d` 修正 Catapult 和 Bowman 四视图页的吨位至 65，复测在线与离线版，两份原图压缩包校验值均不变。交付索引增加页眉核对。

- [x] [高模工程及四向渲染](../art/Bowman/Hi3D/README.md#原模复检)已复开，存档 1,979,850 面，实测在线和离线交互。

- [x] 提交 `5c48d3e` 存档原模。[39 件机械拆分](../art/Bowman/Mechanical/README.md)分离机首双层管口、左右弹舱与后部喷口，修正髋盖、后格栅、转腰空间与膝销。34 处接触、展开与试姿通过。
- [x] [四级 PBR 和 24 个碰撞凸包](../art/Bowman/GameReady/README.md)复检通过。确认四个机首管口与 30 个弹舱孔保持凹入，检查 850 条射线和 32 组轮廓。

- [x] 提交 `7e2fd9e` 存档机械与 LOD。复开[动作工程与 19 段动作](../art/Bowman/Motion/README.md)。78 个关节含 38 个挂点，四级分别复测 1,186 个姿态、每帧 251 对部件，未见相交。
- [x] [整机交付](../art/Bowman/README.md)。双舱交替抬升、液压、起跳与重落地、40.40 秒有声样片、在线与离线预览通过，已核对 Bowman-Motion.zip。

## 第三批重型机甲 · Thor

- [x] [第 20、72 页图卡与说明书](../art/Thor/Research/README.md)均记 70 吨，分类与速度按攻略。正面以左肩单筒、右侧座舱和两个前臂为准。
- [x] 提交 `a9b3ca9` 存档[前斜图](../art/Thor/concepts/README.md)和[四张独立视图](../art/Thor/Hi3D/Review.html)。网页与离线预览通过五档屏宽、下载、拖动、触控和键盘检查。未提交付费任务。

- [x] 提交 `a9b3ca9` 存档四张视图。已按 45 积分实时报价发起[唯一一次重建](../art/Thor/Hi3D/README.md)。提交 `24f0109` 记录任务编号，下载成功后核实实扣 45 积分，余额 270。

- [x] [高模工程及四向渲染](../art/Thor/Hi3D/README.md#原模复检)已复开，存档 1,974,314 面，实测在线和离线交互。

- [x] 提交 `b7d5614` 存档原模。[41 件机械拆分](../art/Thor/Mechanical/README.md)单独分出七孔肩筒、两只前臂和后部喷口，修正转盘边界、下管孔底与膝部液压。36 处接触、展开与试姿通过。
- [x] [四级 PBR 和 25 个碰撞凸包](../art/Thor/GameReady/README.md)复检通过。确认四个前臂管口与 7 个肩筒孔保持凹入，检查 275 条射线和 32 组轮廓。

- [x] 提交 `82e9857` 存档机械与 LOD。复开[动作工程与 19 段动作](../art/Thor/Motion/README.md)。55 个关节含 13 个挂点，四级分别复测 1,183 个姿态、每帧 274 对部件，未见相交。
- [x] [整机交付](../art/Thor/README.md)。左右臂与肩筒独立响应、液压、起跳与重落地、40.30 秒有声样片、在线与离线预览通过，已核对 Thor-Motion.zip。

## 第三批重型机甲 · Summoner

- [x] [攻略第 20、79 页与说明书第 8 页](../art/Summoner/Research/README.md)核对四门 Pulse Laser、两门 Autocannon、一组 Hammer Missile 和跳跃喷口。
- [x] 提交 `e36b1c9` 存档[前斜图](../art/Summoner/concepts/README.md)和[四张独立视图](../art/Summoner/Hi3D/Review.html)。两侧背喷口修正后复测网页、离线和五张原图下载。

- [x] 提交 `14761c1` 记录任务编号。已按 45 积分实时报价发起[唯一一次重建](../art/Summoner/Hi3D/README.md)。Hi3D 已报告成功，按余额变化核对 45 积分，余额 225。
- [x] [四视图参考骨架预检](../tools/summoner/README.md)共 19 段、1,206 帧。复开后关节矩阵一致。已测[预检回放](../tools/summoner/README.md#直接预览参考骨架)的逐帧、控速和切换。尚待真实模型的贴合、绑定和动作验证。
- [x] [第 15 关机库交火](../art/Summoner/Research/README.md#第-15-关机库交火)确认四处同步脉冲亮点。暂未确认实际孔位。另核对[本体 20 台图卡和总表](PRIMA_STATS.md)。
- [x] [三个端盖试装](../art/Summoner/Fit/README.md)按四视图独立建模。核对 12 个管口、60 条射线和 1,207 个采样时刻，复测网页与离线版的联动和特写。未计为整机交付。
- [x] [端盖四级 LOD](../art/Summoner/Fit/README.md#端盖四级-lod)共 6,244 / 2,980 / 1,620 / 932 面。检查 48 组轮廓、240 条射线，修正肩筒特写的导杆穿底。此项仅测量试装端盖。
- [x] [双腿液压试装](../art/Summoner/Fit/README.md#膝部液压试装)含八件、高模与四级 LOD，复测 19 段动作和合成回放。重落地时左侧最小缸底余量 35.1%。临时骨架的剖视回放已通过网页与离线检查。
- [x] 已取回原任务的 GLB，核验[下载摘要](../art/Summoner/Hi3D/receipt.json)，未重复提交或扣款。

- [x] [高模工程及四向渲染](../art/Summoner/Hi3D/README.md#原模复检)已复开，存档 1,975,150 面，实测在线和离线交互。

- [x] 提交 `4a5701a` 存档原模。[40 件机械拆分](../art/Summoner/Mechanical/README.md)单独分出九孔肩筒、两只前臂和后部喷口，修正肩环切线、下管轴心和膝部液压销轴。35 处接触、展开与试姿通过。
- [x] [四级 PBR 和 24 个碰撞凸包](../art/Summoner/GameReady/README.md)复检通过。确认三个前臂管口与 9 个肩筒孔保持凹入，检查 300 条射线和 32 组轮廓。

- [x] 提交 `6a6b0ce` 存档机械与 LOD。复开[动作工程与 19 段动作](../art/Summoner/Motion/README.md)。55 个关节含 14 个挂点，四级分别复测 1,180 个姿态、每帧 251 对部件，未见相交。
- [x] [整机交付](../art/Summoner/README.md)。左右臂与肩筒独立响应、液压、起跳与重落地、40.20 秒有声样片、在线与离线预览通过，已核对 Summoner-Motion.zip。

## 第三批重型机甲 · Mad Cat

- [x] [攻略第 20、46 页与说明书第 7 页](../art/Mad%20Cat/Research/README.md)核对两门 PPC、两挺机枪与四组 Javelin LRM。保留分类、吨位、速度和特殊装备的差异。
- [x] 提交 `7549b72` 存档[前斜图](../art/Mad%20Cat/concepts/README.md)和[四张独立视图](../art/Mad%20Cat/Hi3D/Review.html)。修正左侧肩舱排数和腿部折向，复测五档屏宽和下载。已按 45 积分实时报价发起[唯一一次重建](../art/Mad%20Cat/Hi3D/README.md)。提交 `0ec6531` 记录任务，已核对原模与 45 积分实扣。

- [x] [高模工程及四向渲染](../art/Mad%20Cat/Hi3D/README.md#原模复检)已复开，存档 1,974,586 面，实测在线和离线交互。

- [x] 提交 `de7e7a0` 存档原模。[39 件机械拆分](../art/Mad%20Cat/Mechanical/README.md)保留两座肩舱、双臂炮管、座舱两侧短管，调整后格栅、顶盖和髋轴。复核 34 处连接、展开与试姿。
- [x] [四级 PBR 和 24 个碰撞凸包](../art/Mad%20Cat/GameReady/README.md)复检通过。确认 30 个肩舱孔、2 个面颊管和 2 个臂管保持凹入，检查 850 条射线和 32 组轮廓。

- [x] 提交 `0a51db3` 存档机械与 LOD。复开[动作工程与 16 段动作](../art/Mad%20Cat/Motion/README.md)。74 个关节含 34 个挂点，四级分别复测 1,045 个姿态、每帧 251 对部件，未见相交。
- [x] [整机交付](../art/Mad%20Cat/README.md)。双臂独立响应、肩舱跟随、膝部液压、脚掌落地、35.8 秒有声样片、在线与离线预览通过，已核对 Mad Cat-Motion.zip。

## 第三批重型机甲 · Timber Wolf

- [x] [攻略第 21、99 页与说明书第 8 页](../art/Timber%20Wolf/Research/README.md)核对双脉冲激光、双高斯炮与四组 Crossbow。无目标干扰或跳喷。
- [x] 提交 `49630be` 存档[前斜图](../art/Timber%20Wolf/concepts/README.md)和[四张独立视图](../art/Timber%20Wolf/Hi3D/Review.html)。正背与左右对齐后的轮廓交并比均为 98.97%。实测五档屏宽和下载。已按 45 积分实时报价发起[唯一一次重建](../art/Timber%20Wolf/Hi3D/README.md)。提交 `a607dd1` 记录任务，已核对原模与 45 积分实扣。

- [x] [高模工程及四向渲染](../art/Timber%20Wolf/Hi3D/README.md#原模复检)已复开，存档 1,973,380 面，实测在线和离线交互。

- [x] 提交 `219e42b` 存档原模。[41 件机械拆分](../art/Timber%20Wolf/Mechanical/README.md)保留两座肩舱、两对上下管口、座舱两侧短管，校准上下臂管、面颊管和肩舱孔位。复核 36 处连接、展开与试姿。
- [x] [四级 PBR 和 26 个碰撞凸包](../art/Timber%20Wolf/GameReady/README.md)复检通过。确认 30 个肩舱孔、2 个面颊管和 4 个臂管保持凹入，检查 900 条射线和 32 组轮廓。

- [x] 提交 `fd7642c` 存档机械与 LOD。复开[动作工程与 16 段动作](../art/Timber%20Wolf/Motion/README.md)。78 个关节含 36 个挂点，四级分别复测 1,045 个姿态、每帧 298 对部件，未见相交。
- [x] [整机交付](../art/Timber%20Wolf/README.md)。双臂独立响应、肩舱跟随、膝部液压、脚掌落地、35.8 秒有声样片、在线与离线预览通过，已核对 Timber Wolf-Motion.zip。

## 第四批突击型机甲 · Atlas

- [x] [核对图卡与配装](../art/Atlas/Research/README.md)。攻略第 21 页列 AMS，说明书第 7 页列无特殊设备。实际射口待核。
- [x] 提交 `921d8dc` 存档[前斜图](../art/Atlas/concepts/README.md)和[四张独立视图](../art/Atlas/Hi3D/Review.html)。正背与左右对齐后的轮廓交并比分别为 97.51%、97.86%。实测在线、离线、五档屏宽和下载。已按 45 积分实时报价发起[唯一一次重建](../art/Atlas/Hi3D/README.md)。提交 `5c95a65` 记录任务，已核对原模与 45 积分实扣。

- [x] [高模工程及四向渲染](../art/Atlas/Hi3D/README.md#原模复检)已复开，存档 1,980,814 面，实测在线和离线交互。

- [x] 提交 `4e02f63` 存档原模。[41 件机械拆分](../art/Atlas/Mechanical/README.md)分出头甲、胸前装甲和双拳，校准膝部液压、拳部双孔和胸前短管。复核 36 处连接、展开与试姿。
- [x] [四级 PBR 和 26 个碰撞凸包](../art/Atlas/GameReady/README.md)复检通过。确认 2 个胸前短管和 4 个拳部管口保持凹入，检查 150 条射线和 32 组轮廓。

- [x] 提交 `1a951c5` 存档机械与 LOD。复开[动作工程与 16 段动作](../art/Atlas/Motion/README.md)。48 个关节含 6 个挂点，四级分别复测 1,045 个姿态、每帧 298 对部件，未见相交。
- [x] [整机交付](../art/Atlas/README.md)。双臂独立响应、胸甲跟随、膝部液压、脚掌落地、35.8 秒有声样片、在线与离线预览通过，已核对 Atlas-Motion.zip。

## 第四批突击型机甲 · Prometheus

- [x] [核对图卡与配装](../art/Prometheus/Research/README.md)。攻略第 22 页列三门 Laser、双高斯炮、双 Hammer 和 AMS。具体挂位待核。
- [x] 提交 `6fe349d` 存档[前斜图](../art/Prometheus/concepts/README.md)和[四张独立视图](../art/Prometheus/Hi3D/Review.html)。正背与左右对齐后的轮廓交并比分别为 97.35%、98.01%。实测在线、离线、五档屏宽和下载。已按 45 积分实时报价发起[唯一一次重建](../art/Prometheus/Hi3D/README.md)。提交 `b7cd956` 记录任务，已核对原模与 45 积分实扣。

- [x] [高模工程及四向渲染](../art/Prometheus/Hi3D/README.md#原模复检)已复开，存档 1,984,210 面，实测在线和离线交互。

- [x] 提交 `c74bcbf` 存档原模。[41 件机械拆分](../art/Prometheus/Mechanical/README.md)分出头甲、胸前装甲和双拳，校准膝部液压、拳部双孔和胸前短管。复核 36 处连接、展开与试姿。
- [x] [四级 PBR 和 26 个碰撞凸包](../art/Prometheus/GameReady/README.md)复检通过。确认 2 个胸前短管和 4 个拳部管口保持凹入，检查 150 条射线和 32 组轮廓。

- [x] 提交 `f717fce` 存档机械与 LOD。复开[动作工程与 16 段动作](../art/Prometheus/Motion/README.md)。48 个关节含 6 个挂点，四级分别复测 1,045 个姿态、每帧 298 对部件，未见相交。
- [x] [整机交付](../art/Prometheus/README.md)。双臂独立响应、胸甲跟随、膝部液压、脚掌落地、35.8 秒有声样片、在线与离线预览通过，已核对 Prometheus-Motion.zip。

## 第四批突击型机甲 · Ragnarok

- [x] [核对图卡与配装](../art/Ragnarok/Research/README.md)。攻略第 97 页列 Lava Gun、双高斯炮、四组 Javelin 与护盾。开火图指向右肩。
- [x] 提交 `af3e185` 存档[前斜图](../art/Ragnarok/concepts/README.md)和[四张独立视图](../art/Ragnarok/Hi3D/Review.html)。正背与左右对齐后的轮廓交并比分别为 95.86%、98.49%。实测在线、离线、五档屏宽和下载。已按 45 积分实时报价发起[唯一一次重建](../art/Ragnarok/Hi3D/README.md)。提交 `bac6c08` 记录任务，已核对原模与 45 积分实扣。

- [x] [高模工程及四向渲染](../art/Ragnarok/Hi3D/README.md#原模复检)已复开，存档 1,978,446 面，实测在线和离线交互。

- [x] 提交 `da4c089` 存档原模。[40 件机械拆分](../art/Ragnarok/Mechanical/README.md)分出座舱、右肩炮和双臂，校准膝部液压与前臂双管。复核 35 处连接、展开与试姿。
- [x] [四级 PBR 和 24 个碰撞凸包](../art/Ragnarok/GameReady/README.md)复检通过。确认 1 个肩炮口和 4 个前臂管口保持凹入，检查 125 条深度射线、100 条管口外环射线和 32 组轮廓。

- [x] 提交 `b2999e4` 存档机械与 LOD。复开[动作工程与 16 段动作](../art/Ragnarok/Motion/README.md)。46 个关节含 5 个挂点，四级分别复测 1,045 个姿态、每帧 251 对部件，未见相交。
- [x] [整机交付](../art/Ragnarok/README.md)。肩炮和双臂独立响应、膝部液压、脚掌落地、35.8 秒有声样片、在线与离线预览通过，已核对 Ragnarok-Motion.zip。

## 第四批突击型机甲 · Ymir

- [x] [核对图卡与配装](../art/Ymir/Research/README.md)。攻略第 104 页列双 PPC、四门 Autocannon、Lava Gun 和护盾。仅多人模式。
- [x] 提交 `756df5e` 存档[前斜图](../art/Ymir/concepts/README.md)和[四张独立视图](../art/Ymir/Hi3D/Review.html)。正背与左右对齐后的轮廓交并比分别为 95.67%、97.61%。实测在线、离线、五档屏宽和下载。尚未提交重建。
- [x] 2026-12-27 UTC 用四图核价。Hi3D v3.0 Quality，私密，模型与贴图、PBR、GLB，以正面为主图。计划将近景控制在 6–10 万面，保留肩炮、黄色护板与分趾。报价 45 积分，余额 10，服务返回 `can_submit=false`。现有 17 笔扣费共 765 积分，授权余额为零。未创建任务，未充值。报价于当日 15 时 17 分 UTC 到期。
- [x] [对照 Ragnarok 参考图和拆件渲染](../art/Ymir/README.md)，测量 Ymir 双管中心高度。侧视下管约高 1.4% 机高。复核桌面和手机尺寸下的四方向、两组对照、拖动与链接。
- [x] 用户充值并要求继续后，核实余额为 60，核价 45，确认与上一台订单无重复，提交[单次重建](../art/Ymir/Hi3D/README.md)。

- [x] 提交 `61c5857` 记录订单，核对下载原件与哈希。余额 60 降至 25，净减少 35。
- [ ] [核对单笔实扣](../art/Ymir/Hi3D/billing-review.json)。Hi3D 任务详情、输出和列表均未返回单笔实扣。保留全部 45 积分报价额度，不重复提交。

- [x] [高模工程及四向渲染](../art/Ymir/Hi3D/README.md#原模复检)已复开，存档 1,977,486 面，实测在线和离线交互。

- [x] 提交 `dd2f4f0` 存档原模。[40 件机械拆分](../art/Ymir/Mechanical/README.md)分出座舱、右肩炮和双臂，校准膝部液压与前臂双管。复核 35 处连接、展开与试姿。
- [x] [四级 PBR 和 24 个碰撞凸包](../art/Ymir/GameReady/README.md)复检通过。确认 1 个肩炮口和 4 个前臂管口保持凹入，检查 125 条深度射线、100 条管口外环射线和 32 组轮廓。

- [x] 提交 `9b7bd8e` 存档机械与 LOD。复开[动作工程与 16 段动作](../art/Ymir/Motion/README.md)。46 个关节含 5 个挂点，四级分别复测 1,045 个姿态、每帧 251 对部件，未见相交。
- [x] [整机交付](../art/Ymir/README.md)。肩炮和双臂独立响应、膝部液压、脚掌落地、35.8 秒有声样片、在线与离线预览通过，已核对 Ymir-Motion.zip。

## 四批总验收

- [x] 轻型 4 台、中型 6 台、重型 4 台、突击型 4 台，18 台的四级静态与动画 GLB、PBR、刚性权重及碰撞体验证通过。Kit Fox 和 Uller 保留。
- [x] 重新构建全部 LOD 和动作预览，核对 18 份动作压缩包、每台工程与线上文件分段。在线和离线交付索引复检了四档屏宽、20 张图卡和 8 个生产阶段。
- [x] 核对 18 个不同任务编号及对应下载文件。前 17 台合计实扣 765，最后一台按报价预留 45。Ymir 的余额变化与报价差异见上方记录。

## Uller · 既有基准

- [x] 复核两份上传的 PDF，整理[机甲索引](PRIMA_INDEX.md)。
- [x] 按攻略第 15 页中栏制作 [Uller 前斜视图](../art/Uller/concepts/Uller.png)与[原图对照页](../art/Uller/concepts/Review.html)。
- [x] 用户确认前斜视图，分别制作正、背、左、右四张独立图。
- [x] 核对臂舱方向、关节高度、脚底与留白，记录[四视图偏差及资料缺口](../art/Uller/Hi3D/README.md)。
- [x] 用户已通过 [四视图](../art/Uller/Hi3D/Review.html)。保留提交 `8d13444` 的四张原图。
- [x] 核实[官方价格和多视图参数](ASSET_PRODUCTION.md#hi3d-四图重建)，完成[本地表单校验](../tools/hi3d/preflight.mjs)。
- [x] 核对 OAuth 鉴权和余额，按用户授权通过 Hi3D MCP 提交一次私密四图生成。消耗 45 积分，已下载并校验 [GLB](../art/Uller/Hi3D/Uller-Hi3D.glb)。
- [x] 导入 [Blender](../art/Uller/Hi3D/Uller-Hi3D.blend)，核对 1,978,990 个三角面与两张 8K 贴图。完成[模型检查、渲染和 360° 对照查看器](../art/Uller/Hi3D/README.md)。
- [x] 用户已通过整体外形。保留母版，在副本恢复左臂两个短口、封闭两座肩塔背板，清除两处碎片。
- [x] 完成 [Blender 拆件、分层 GLB 与预览](../art/Uller/Mechanical/README.md)。23 件主体和 26 件补建部件，共 2,014,326 个三角面。通过封闭性检查，实测组装、拆件、试姿和四视图对照。
- [x] 用户通过拆件。完成[四级 LOD、独立碰撞体与高模对照](../art/Uller/GameReady/README.md)。三角面依次为 94,968、47,558、19,178、8,222。每级烘焙一套 PBR 贴图，实测单次绘制 25 个批次。
- [x] 用户通过减面和 LOD。完成[四级刚性骨架、液压联动与 12 秒检查动作](../art/Uller/Rig/README.md)。校验接地、循环、膝踝范围和 361 个姿态样本。网页可慢放和逐帧查看臂腿联动。
- [x] 用户通过骨骼绑定。完成[平地行走工程与四级 GLB](../art/Uller/Walk/README.md)，含前进与原地循环。复查脚底支撑、重心移动、臂腿液压连杆、37 个主体的间隙和循环接缝。交互预览附[有声样片](../art/Uller/Walk/Uller-Walk.mp4)。
- [x] 按用户要求建立[后续制作计划](PRODUCTION_PLAN.md)。将技术步骤合并，保留图像、付费和外形确认。
- [x] 交付 [Uller 18 段机械动作及 39.5 秒样片](../art/Uller/Motion/README.md)。修正起步、侧移和腾空的外壳干涉。四级 GLB 复核 1,098 个姿态，Blender 连播 1,185 帧，回归检查原有行走输出。
- [x] 对照上传的两本书，记录 [Uller 武器、设备与损毁](ULLER_EVIDENCE.md)和 [Owens 资料卡](../art/Owens/Research/README.md)。
- [ ] 查证 Uller 发射口、跳喷和 AMS。摧毁与关机分开制作。上述事项在 18 台机甲目标之后另排。引擎接入后实测地形适配、碰撞、切换距离及性能。

## 既有工程

研究基线为 GitHub main 的 `e744c22`，云端分支 work 开始时与其一致。Windows 本地工作区未挂载。未恢复废弃原型，未改动既有模型、图像、动画或依赖声明。

| 已有项目资产 | 证据 | 仍需处理 |
| --- | --- | --- |
| 废土 Kit Fox 静态源 | [原图](../art/KitFox/concepts/KitFox-Wasteland-01.png)与四张独立输入已核图。Hi3D Blender 文件有一个主体网格，GLB 有 1,977,718 个三角面，网页压缩版面数相同 | 留作源，不能把 web 文件当低模 |
| 废土 Kit Fox 动画 | [母版第 11 帧](review/KitFox-frame11.png)、[12 秒样片](../art/KitFox/Walk/KitFox-Walk.mp4)。12 个外壳、14 个连接与液压件、17 骨，26 件均单骨满权重 | 用户确认已完成，不重做。尚无实时 LOD、碰撞或武器挂点 |
| 早期静态研究 | 静态 GLB 150,176 三角面，15 个组件 | 归档保留，不作废土质量基准 |
| PL-01 Pulse Laser | [母版检查图](review/PL-01.png)。Blender 424 个实体、一个接触组、未报告开边。导出 7 个网格节点、66 个图元、15 种材质、96,240 三角面 | 静态外观，无 UV 贴图、动作、独立挂点和发射点。为武器预算上限的约 2.41 倍，保留原件 |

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

## 原版资料进度

- [x] 复核[已有资产](ART_DIRECTION.md)，分开记录仓库模型与初代游戏资料。未修改既有母版。
- [x] 按社区统计整理[机甲数据](MECH_INVENTORY.md)和[武器清单](WEAPON_INVENTORY.md)。本体候选 20 台机甲、10 种机载武器，另列 4 台 DLC 及仅在追加机型中出现的 Flamer。两项设备分开计算。
- [x] 检查其他社区资料的版本差异，保留 Timber Wolf 热容冲突和四款机型的级别差异。详见[核验记录](ASSET_PRODUCTION.md)。
- [x] 下载 Prima 初代攻略，核对 PDF 第 15 页（印刷第 12 页）的 Kit Fox 及第 11 页（印刷第 8 页）的 Hammer 配图。第 25、34 页插图与机型卡方向相反。详见[证据记录](KIT_FOX_WARHAMMER.md)。
- [x] 对照四段 Twitch 速通和 Internet Archive 初代录像，登记[第五关桥下的开火时间码](KIT_FOX_WARHAMMER.md)。能追踪的绿色短束符合 Pulse Laser 的表现，成对黄光及贴身亮点没有可核实的导弹出射过程。
- [ ] 找到能同时确认 Kit Fox、Hammer 武器选择以及弹体脱离机身的画面，复核导弹的安装部位与侧别。
